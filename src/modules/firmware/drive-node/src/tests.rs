//! Host tests with a crude motor model in the loop (T3).
extern crate std;
use super::*;
use node_common::Runner;
use ricebot_can::{BumpCliff, DriveCmd, Estop, EstopReason, SystemState, SystemStateMode, decode};

struct Bench {
    r: Runner<Drive>,
    t: u64,
    pos_l: f32, // counts, float
    pos_r: f32,
    vel_l: f32, // mm/s
    vel_r: f32,
    seq: u8,
}

impl Bench {
    fn new() -> Self {
        Self { r: Runner::new(Drive::default()), t: 0, pos_l: 0.0, pos_r: 0.0, vel_l: 0.0, vel_r: 0.0, seq: 0 }
    }

    fn send(&mut self, f: Frame) {
        self.r.rx(&f, self.t);
    }

    fn arm(&mut self, armed: bool) {
        self.seq = self.seq.wrapping_add(1);
        let m = SystemState::new(SystemStateMode::Patrol, armed as u8, false, false, self.seq).unwrap();
        self.send(Frame::from_msg(&m));
    }

    fn cmd(&mut self, l: i16, r: i16) {
        self.seq = self.seq.wrapping_add(1);
        let m = DriveCmd::new(l, r, true, self.seq).unwrap();
        self.send(Frame::from_msg(&m));
    }

    fn bump(&mut self, cliff: bool) {
        self.seq = self.seq.wrapping_add(1);
        let m = BumpCliff::new(false, false, false, false, cliff, false, false, false, 16, 16, self.seq).unwrap();
        self.send(Frame::from_msg(&m));
    }

    /// Run `ms` milliseconds; the Pi side re-sends commands at 50 Hz and
    /// SYSTEM_STATE / BUMP_CLIFF on their rates. Wheel model: first-order
    /// speed response to duty (τ = 50 ms, 1.0 duty ≈ 800 mm/s).
    fn run(&mut self, ms: u64, l: i16, r: i16, cliff: bool) -> DriveOutputs {
        let mut out = DriveOutputs::default();
        for _ in 0..ms {
            if self.t % 20_000 == 0 {
                self.cmd(l, r);
                self.bump(cliff);
            }
            if self.t % 100_000 == 0 {
                self.arm(true);
            }
            let inp = DriveInputs {
                pcnt_l: self.pos_l as i64 as i16,
                pcnt_r: self.pos_r as i64 as i16,
                ..Default::default()
            };
            out = self.r.step(self.t, &inp);
            let target = |d: f32, b: bool| if b { 0.0 } else { d * 800.0 };
            let a = 0.001 / 0.05;
            self.vel_l += (target(out.duty_l, out.brake_l) - self.vel_l) * a;
            self.vel_r += (target(out.duty_r, out.brake_r) - self.vel_r) * a;
            self.pos_l += self.vel_l * 0.001 * counts_per_mm();
            self.pos_r += self.vel_r * 0.001 * counts_per_mm();
            self.t += 1000;
            while self.r.pop_tx().is_some() {}
        }
        out
    }
}

#[test]
fn tracks_speed_setpoint() {
    let mut b = Bench::new();
    b.run(2000, 200, -150, false);
    let (l, r) = b.r.logic.speeds_mm_s();
    assert!((l - 200.0).abs() < 15.0, "left {l}");
    assert!((r + 150.0).abs() < 15.0, "right {r}");
}

#[test]
fn not_armed_brakes() {
    let mut b = Bench::new();
    let mut out = DriveOutputs::default();
    for _ in 0..50 {
        b.t += 1000;
        b.cmd(200, 200);
        out = b.r.step(b.t, &DriveInputs::default());
    }
    assert!(out.brake_l && out.brake_r && b.r.logic.faults.not_armed);
}

#[test]
fn command_timeout_brakes() {
    let mut b = Bench::new();
    b.run(500, 200, 200, false);
    // Stop sending commands: keep SYSTEM_STATE + BUMP_CLIFF alive by hand.
    let mut out = DriveOutputs::default();
    for k in 0..300u64 {
        if k % 20 == 0 {
            b.arm(true);
            b.bump(false);
        }
        out = b.r.step(b.t, &DriveInputs { pcnt_l: b.pos_l as i64 as i16, pcnt_r: b.pos_r as i64 as i16, ..Default::default() });
        b.t += 1000;
    }
    assert!(b.r.logic.faults.cmd_timeout && out.brake_l && out.brake_r);
}

#[test]
fn cliff_blocks_forward_within_20ms_but_allows_reverse() {
    let mut b = Bench::new();
    b.run(500, 200, 200, false);
    b.bump(true);
    let out = b.run(20, 200, 200, true);
    assert!(out.brake_l && out.brake_r, "forward must be braked");
    let out = b.run(300, -100, -100, true);
    assert!(!out.brake_l && out.duty_l < 0.0, "reverse allowed");
    // Bits clear + new command → forward again.
    b.run(500, 150, 150, false);
    assert!(b.r.logic.speeds_mm_s().0 > 100.0);
}

#[test]
fn estop_latches_until_rearm() {
    let mut b = Bench::new();
    b.run(300, 200, 200, false);
    let m = Estop::new(5, EstopReason::Button, 1, 0).unwrap();
    b.send(Frame::from_msg(&m));
    let out = b.run(100, 200, 200, false); // arm(true) keeps coming: no re-arm
    assert!(out.brake_l && b.r.logic.faults.estop_latched);
    b.arm(false);
    b.arm(true);
    let out = b.run(200, 200, 200, false);
    assert!(!out.brake_l && !b.r.logic.faults.estop_latched);
}

#[test]
fn encoder_extension_survives_pcnt_wrap() {
    let mut b = Bench::new();
    b.run(30_000, 300, 300, false); // ~9 m: PCNT wraps several times
    let (tl, _) = b.r.logic.ticks();
    // One step of travel (~3.5 counts at 300 mm/s) lags: inputs are sampled before the bench moves.
    assert!((tl as f32 - b.pos_l).abs() < 5.0, "{tl} vs {}", b.pos_l);
}

#[test]
fn telemetry_rates() {
    let mut b = Bench::new();
    let (mut odom, mut status) = (0, 0);
    for _ in 0..1000 {
        b.r.step(b.t, &DriveInputs::default());
        b.t += 1000;
        while let Some(f) = b.r.pop_tx() {
            match decode(&f).unwrap() {
                Message::WheelOdom(_) => odom += 1,
                Message::DriveStatus(_) => status += 1,
                _ => {}
            }
        }
    }
    assert_eq!((odom, status), (50, 10));
}
