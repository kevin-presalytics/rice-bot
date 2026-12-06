//! Electrical / mechanical models the plant adds on top of Gazebo (ADR 0006
//! "sensor coverage"). Every constant comes from `ricebot-params`
//! (docs/hardware-assumptions.md); nothing here is tuned to make a test pass.
use ricebot_params::{motor, power as pw, vacuum as vac};

/// What the DRV8874 does to one motor this tick.
#[derive(Clone, Copy, Debug)]
pub enum Bridge {
    /// PWM, signed duty -1..1, average terminal voltage = duty × Vsupply.
    Drive(f64),
    /// Both low-side switches on: terminals shorted.
    Brake,
    /// Outputs Hi-Z (nSLEEP low or motor relay open).
    Coast,
}

/// Level-2 DC gear motor at the output shaft (A-M01…A-M10), no inductance.
#[derive(Default, Clone, Copy, Debug)]
pub struct Motor {
    /// Winding current, A (+ = forward torque).
    pub current: f64,
    /// Output torque on the wheel joint, N·m.
    pub torque: f64,
    /// Current drawn from the supply (PWM average), A. Regen is not returned.
    pub supply_current: f64,
}

impl Motor {
    /// `omega`: wheel speed, rad/s. `vsupply`: motor rail voltage.
    pub fn step(&mut self, bridge: Bridge, omega: f64, vsupply: f64) {
        let (r, ke, kt) = (motor::RESISTANCE_OHM as f64, motor::KE_V_S_PER_RAD as f64, motor::KT_NM_PER_A as f64);
        let back_emf = ke * omega;
        let (i, duty) = match bridge {
            Bridge::Drive(d) => ((d * vsupply - back_emf) / r, d.abs()),
            Bridge::Brake => (-back_emf / r, 0.0),
            // Hi-Z: current only flows through the body diodes when the
            // back-EMF exceeds the supply; ignored (robot speeds give < 6 V).
            Bridge::Coast => (0.0, 0.0),
        };
        // Gearbox friction (Coulomb, from the no-load current), smoothed
        // around zero speed so the delayed torque loop doesn't chatter.
        let friction = kt * motor::NO_LOAD_CURRENT_A as f64 * (omega / 0.2).tanh();
        self.current = i;
        self.torque = kt * i - friction;
        self.supply_current = (i * duty).max(0.0);
    }
}

/// WS7040 blower + driver board, as seen electrically.
#[derive(Default, Clone, Copy, Debug)]
pub struct Fan {
    /// Speed as a fraction of full speed.
    pub speed: f64,
    pub current: f64,
    pub tach_pulses: u32,
    tach_acc: f64,
}

/// Full-speed rotor rpm used for the tach model (only matters if A-V08 > 0).
pub const FAN_FULL_RPM: f64 = 20_000.0;

impl Fan {
    /// `clog`: inlet blocked (flow and power drop). `jam`: impeller blocked
    /// (driver pushes its limit current).
    pub fn step(&mut self, duty: f64, enabled: bool, vsupply: f64, clog: bool, jam: bool, dt: f64) {
        let target = if enabled { duty.clamp(0.0, 1.0) } else { 0.0 };
        let target = if jam { 0.0 } else { target };
        let tau = vac::FAN_TIME_CONSTANT_S as f64;
        self.speed += (target - self.speed) * (dt / tau).min(1.0);
        // Fan power ∝ speed³ (fan laws), full speed = A-V03.
        let mut p = vac::FAN_FULL_POWER_W as f64 * self.speed.powi(3);
        if clog {
            p *= 0.15; // a blocked inlet unloads a centrifugal fan
        }
        self.current = if !enabled {
            0.0
        } else if jam && duty > 0.05 {
            vac::FAN_MAX_CURRENT_A as f64 * 1.2
        } else {
            p / vsupply.max(1.0) + 0.05 // + driver board quiescent
        };
        if vac::TACH_PULSES_PER_REV > 0 {
            self.tach_acc += self.speed * FAN_FULL_RPM / 60.0 * vac::TACH_PULSES_PER_REV as f64 * dt;
            let whole = self.tach_acc.floor();
            self.tach_pulses = self.tach_pulses.wrapping_add(whole as u32);
            self.tach_acc -= whole;
        }
    }
}

/// LiFePO4 pack + BQ25792 charger behaviour.
#[derive(Clone, Copy, Debug)]
pub struct Battery {
    pub soc: f64,
    /// Net pack current, A (+ = charging).
    pub current: f64,
    pub voltage: f64,
    /// BQ25792 CHG_STAT.
    pub charger_stat: u8,
    pub charge_current: f64,
}

/// Pack open-circuit voltage at `soc` (A-P OCV table).
pub fn ocv(soc: f64) -> f64 {
    let t = &pw::OCV_PER_CELL;
    let s = soc.clamp(0.0, 1.0) as f32;
    for w in t.windows(2) {
        let ((s0, v0), (s1, v1)) = (w[0], w[1]);
        if s <= s1 {
            return ((v0 + (v1 - v0) * (s - s0) / (s1 - s0)) * pw::CELLS as f32) as f64;
        }
    }
    (t[t.len() - 1].1 * pw::CELLS as f32) as f64
}

impl Battery {
    pub fn new(soc: f64) -> Self {
        Battery { soc, current: 0.0, voltage: ocv(soc), charger_stat: 0, charge_current: 0.0 }
    }

    /// `load`: total current drawn by the robot, A. `vbus`: Qi power present.
    pub fn step(&mut self, load: f64, vbus: bool, charge_en: bool, dt: f64) {
        let r = pw::PACK_INTERNAL_RESISTANCE_OHM as f64;
        let cv = pw::CHARGE_V as f64;
        let v_ocv = ocv(self.soc);
        // Charger: CC from the available power until the pack reaches the CV
        // setpoint, then taper; DONE below the termination current (latched
        // until Qi power goes away or the pack drops 0.2 V).
        if !(vbus && charge_en) {
            self.charge_current = 0.0;
            if !vbus {
                self.charger_stat = 0;
            }
        } else if self.charger_stat == 7 && v_ocv > cv - 0.2 - 0.6 {
            self.charge_current = 0.0;
        } else {
            let i_cc = pw::CHARGE_POWER_W as f64 / cv;
            let i_cv = ((cv - v_ocv) / r).max(0.0);
            self.charge_current = i_cc.min(i_cv);
            self.charger_stat = if self.charge_current < pw::TERMINATION_CURRENT_A as f64 {
                7
            } else if i_cv < i_cc {
                4
            } else {
                3
            };
        }
        self.current = self.charge_current - load;
        self.voltage = (v_ocv + self.current * r).max(0.0);
        let cap = pw::PACK_CAPACITY_AH as f64;
        self.soc = (self.soc + self.current * dt / 3600.0 / cap).clamp(0.0, 1.0);
    }
}

/// Tiny deterministic RNG for sensor noise (xorshift64* + Box-Muller).
pub struct Rng(u64);

impl Rng {
    pub fn new(seed: u64) -> Self {
        Rng(seed.max(1))
    }

    pub fn uniform(&mut self) -> f64 {
        self.0 ^= self.0 >> 12;
        self.0 ^= self.0 << 25;
        self.0 ^= self.0 >> 27;
        (self.0.wrapping_mul(0x2545_F491_4F6C_DD1D) >> 11) as f64 / (1u64 << 53) as f64
    }

    pub fn gauss(&mut self, sd: f64) -> f64 {
        let u1 = self.uniform().max(1e-12);
        let u2 = self.uniform();
        sd * (-2.0 * u1.ln()).sqrt() * (2.0 * std::f64::consts::PI * u2).cos()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn motor_matches_datasheet_points() {
        let mut m = Motor::default();
        let v = motor::RATED_VOLTAGE_V as f64;
        m.step(Bridge::Drive(1.0), 0.0, v);
        assert!((m.current - motor::STALL_CURRENT_A as f64).abs() < 0.01);
        // No load: torque ≈ 0 at the no-load speed.
        m.step(Bridge::Drive(1.0), motor::NO_LOAD_SPEED_RAD_S as f64, v);
        assert!(m.torque.abs() < 0.01, "{}", m.torque);
        m.step(Bridge::Brake, 5.0, v);
        assert!(m.torque < 0.0 && m.supply_current == 0.0);
    }

    #[test]
    fn fan_power_law() {
        let mut f = Fan::default();
        for _ in 0..5000 {
            f.step(1.0, true, 13.0, false, false, 0.001);
        }
        let full = f.current;
        assert!((full - (58.0 / 13.0 + 0.05)).abs() < 0.05);
        for _ in 0..5000 {
            f.step(0.7, true, 13.0, false, false, 0.001);
        }
        assert!(f.current < full * 0.4);
    }

    #[test]
    fn battery_charges_to_done() {
        let mut b = Battery::new(0.9);
        let mut t = 0.0;
        while b.charger_stat != 7 && t < 4.0 * 3600.0 {
            b.step(0.1, true, true, 1.0);
            t += 1.0;
        }
        assert_eq!(b.charger_stat, 7, "soc {}", b.soc);
        assert!(b.soc > 0.95);
    }
}
