//! Battery cost of a step list (ADR 0010 §6). Energy over pack energy.
//!
//! Every number here is ASSUMED or taken from the assumptions table (A-… ids) and is to be
//! calibrated: `mission-manager` logs predicted against actual battery % per hotspot.
use crate::geom::*;
use crate::steps::Step;
use ricebot_params::{power, vacuum};

#[derive(Clone, Debug)]
pub struct CostModel {
    /// A-P01 × A-P02.
    pub pack_wh: f64,
    /// Pi + Nano + lidar + nodes (A-P14…A-P17): paid every second the robot is awake.
    pub base_w: f64,
    /// Extra draw of the drive while moving. ASSUMED; the plant's motor model is the check.
    pub drive_w: f64,
    /// Fan at the default speed: A-V03 × (A-V10)³ (the plant's fan model is cubic).
    pub fan_w: f64,
    /// Average Nav2 speed over a leg (limit 0.30 m/s with 0.5 m/s² accel). ASSUMED.
    pub v_travel: f64,
    /// Path length over straight-line distance for a Nav2 leg. ASSUMED.
    pub detour: f64,
    /// Turning on the spot, goal settling, and the like, per Nav2 goal (s). ASSUMED.
    pub nav_overhead_s: f64,
    /// mission-manager's PLUNGE_SPEED, PUSH_SPEED, BackOff speed, dock speed.
    pub v_plunge: f64,
    pub v_push: f64,
    pub v_back: f64,
    pub v_dock: f64,
    pub spinup_s: f64,
    pub inspect_s: f64,
}

impl CostModel {
    pub fn single_level() -> Self {
        let fan_frac = vacuum::DEFAULT_FAN_PCT as f64 / 100.0;
        CostModel {
            pack_wh: power::PACK_NOMINAL_V as f64 * power::PACK_CAPACITY_AH as f64,
            base_w: (power::PI_LOAD_W + power::NANO_LOAD_W + power::LIDAR_LOAD_W + power::NODES_LOAD_W) as f64,
            drive_w: 8.0,
            fan_w: vacuum::FAN_FULL_POWER_W as f64 * fan_frac.powi(3),
            v_travel: 0.22,
            detour: 1.25,
            nav_overhead_s: 4.0,
            v_plunge: 0.06,
            v_push: 0.05,
            v_back: 0.08,
            v_dock: 0.06,
            spinup_s: 1.5,
            inspect_s: 8.0,
        }
    }

    pub fn pct(&self, wh: f64) -> f64 {
        100.0 * wh / self.pack_wh
    }

    /// (seconds, Wh) for a Nav2 leg, vacuum off.
    fn leg(&self, a: P2, b: P2) -> (f64, f64) {
        let s = a.dist(&b) * self.detour / self.v_travel + self.nav_overhead_s;
        (s, s * (self.base_w + self.drive_w) * 0.9 / 3600.0 + s * 0.1 * self.base_w / 3600.0)
    }

    pub fn estimate(&self, from: Pose, steps: &[Step]) -> Estimate {
        let mut acc = Acc { t: 0.0, wh: 0.0 };
        let mut at = from;
        for st in steps {
            match st {
                Step::Nav(p) | Step::Inspect(p) => {
                    acc.leg(self, at.p(), p.p());
                    if matches!(st, Step::Inspect(_)) {
                        acc.add(self.inspect_s, self.base_w);
                    }
                    at = *p;
                }
                Step::Plunge(p, d) => {
                    acc.leg(self, at.p(), p.p());
                    acc.add(self.spinup_s, self.base_w + self.fan_w);
                    // In at plunge speed, out at the same speed, fan on throughout.
                    acc.add(2.0 * d / self.v_plunge, self.base_w + self.drive_w + self.fan_w);
                    at = *p;
                }
                Step::Push(p, d) => {
                    acc.leg(self, at.p(), p.p());
                    acc.add(d / self.v_push, self.base_w + self.drive_w);
                    acc.add(crate::moves::PUSH_BACKOFF / self.v_back, self.base_w + self.drive_w);
                    let (dx, dy) = p.dir();
                    let back = d - crate::moves::PUSH_BACKOFF;
                    at = Pose::new(p.x + dx * back, p.y + dy * back, p.yaw_deg);
                }
                Step::Dock => {}
            }
        }
        Estimate { seconds: acc.t, wh: acc.wh, pct: self.pct(acc.wh), end: at }
    }

    /// Getting from `from` to the dock: a Nav2 leg to the pre-dock pose, then the approach.
    pub fn return_home(&self, from: Pose, pre_dock: Pose) -> Estimate {
        let (s, e) = self.leg(from.p(), pre_dock.p());
        let a = 0.40 / self.v_dock;
        let wh = e + a * (self.base_w + self.drive_w) / 3600.0;
        Estimate { seconds: s + a, wh, pct: self.pct(wh), end: pre_dock }
    }
}

struct Acc {
    t: f64,
    wh: f64,
}

impl Acc {
    fn add(&mut self, secs: f64, watts: f64) {
        self.t += secs;
        self.wh += secs * watts / 3600.0;
    }
    fn leg(&mut self, m: &CostModel, a: P2, b: P2) {
        let (s, e) = m.leg(a, b);
        self.t += s;
        self.wh += e;
    }
}

#[derive(Clone, Copy, Debug)]
pub struct Estimate {
    pub seconds: f64,
    pub wh: f64,
    pub pct: f64,
    pub end: Pose,
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn pack_and_loads_come_from_the_assumptions() {
        let m = CostModel::single_level();
        assert!((m.pack_wh - 76.8).abs() < 1e-3);
        assert!((m.base_w - 14.0).abs() < 1e-3);
        assert!((m.fan_w - 58.0 * 0.343).abs() < 0.01);
    }

    #[test]
    fn a_plunge_costs_more_than_a_drive_of_the_same_length() {
        let m = CostModel::single_level();
        let o = Pose::new(0.0, 0.0, 90.0);
        let drive = m.estimate(o, &[Step::Nav(Pose::new(0.0, 0.5, 90.0))]);
        let plunge = m.estimate(o, &[Step::Plunge(Pose::new(0.0, 0.0, 90.0), 0.5)]);
        assert!(plunge.pct > drive.pct, "{plunge:?} {drive:?}");
        // 0.5 m in and out at 0.06 m/s is ~17 s with the fan on: a fraction of a percent.
        assert!(plunge.pct > 0.1 && plunge.pct < 1.0, "{}", plunge.pct);
    }
}
