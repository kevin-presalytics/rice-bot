//! Drive node firmware logic (firmware-requirements.md §2). `no_std`.
//!
//! Inputs: 2 × 16-bit PCNT encoder counters, 2 × IPROPI current sense,
//! nFAULT. Outputs: signed PWM duty or brake per wheel, nSLEEP.
//!
//! Per step (1 kHz on the robot; one plant tick in the sim):
//! 1. extend the encoder counts to i32 (D1) and estimate wheel speeds;
//! 2. gate: e-stop latch, armed, command watchdog, cliff reflex, driver fault,
//!    stall (D6–D10);
//! 3. acceleration-limit the setpoints (D4) and run one PI step per wheel
//!    with back-EMF feed-forward (D3);
//! 4. queue `WHEEL_ODOM` (50 Hz) and `DRIVE_STATUS` (10 Hz).
//!
//! Safe state = **brake** (D12, owner 2026-12-05).
#![no_std]

use node_common::{Core, Every, NodeLogic, num};
use ricebot_can::{DriveStatus, Freshness, Frame, Message, NodeId, NodeState, WheelOdom};
use ricebot_params::{drive, driver, encoder, motor, power};
pub use ricebot_sim_wire::{DriveInputs, DriveOutputs};

/// No fresh `DRIVE_CMD` for this long → stop (D8).
pub const CMD_TIMEOUT_US: u64 = 200_000;
/// No `BUMP_CLIFF` for this long → treat as cliff (D9).
pub const BUMP_CLIFF_TIMEOUT_US: u64 = 100_000;
/// Speed estimate window: counts over this interval → mm/s.
pub const SPEED_WINDOW_US: u64 = 10_000;
/// "Not moving" for stall detection.
pub const STALL_SPEED_MM_S: f32 = 20.0;

/// Encoder counts per mm of wheel travel (A-E02, A-W01).
pub fn counts_per_mm() -> f32 {
    encoder::COUNTS_PER_WHEEL_REV as f32 / (2.0 * core::f32::consts::PI * drive::WHEEL_RADIUS_M * 1000.0)
}

/// One wheel's control state.
#[derive(Default, Clone, Copy)]
struct Wheel {
    pcnt_last: i16,
    ticks: i32,
    win_ticks: i32,
    win_t_us: u64,
    speed_mm_s: f32,
    target_mm_s: f32,
    setpoint_mm_s: f32,
    integ: f32,
    current_a: f32,
    stall_since_us: Option<u64>,
    stalled: bool,
}

impl Wheel {
    fn encoder(&mut self, pcnt: i16, now_us: u64, first: bool) {
        if first {
            self.pcnt_last = pcnt;
            self.win_t_us = now_us;
        }
        self.ticks = self.ticks.wrapping_add(pcnt.wrapping_sub(self.pcnt_last) as i32);
        self.pcnt_last = pcnt;
        let dt = now_us.saturating_sub(self.win_t_us);
        if dt >= SPEED_WINDOW_US {
            let d = self.ticks.wrapping_sub(self.win_ticks) as f32;
            self.speed_mm_s = d / counts_per_mm() / (dt as f32 * 1e-6);
            self.win_ticks = self.ticks;
            self.win_t_us = now_us;
        }
    }

    fn reset_control(&mut self) {
        self.integ = 0.0;
        self.setpoint_mm_s = 0.0;
    }

    /// One PI step; returns duty.
    fn control(&mut self, dt_s: f32, vbat: f32) -> f32 {
        let max_step = drive::MAX_ACCEL_MPS2 * 1000.0 * dt_s;
        self.setpoint_mm_s = num::approach(self.setpoint_mm_s, self.target_mm_s, max_step);
        // Back-EMF feed-forward: V = ke·ω, duty = V / Vbat.
        let omega = self.setpoint_mm_s / (drive::WHEEL_RADIUS_M * 1000.0);
        let ff = motor::KE_V_S_PER_RAD * omega / vbat;
        let err = self.setpoint_mm_s - self.speed_mm_s;
        let unsat = ff + driver::SPEED_KP * err + driver::SPEED_KI * self.integ;
        let duty = num::clamp(unsat, -driver::MAX_DUTY, driver::MAX_DUTY);
        // Anti-windup: integrate only while not pushing further into saturation.
        if duty == unsat || (unsat > duty) != (err > 0.0) {
            self.integ += err * dt_s;
        }
        duty
    }
}

/// Drive node state.
pub struct Drive {
    l: Wheel,
    r: Wheel,
    started: bool,
    last_step_us: u64,
    // DRIVE_CMD
    cmd_fresh: Freshness,
    cmd_rx_us: Option<u64>,
    cmd_l: f32,
    cmd_r: f32,
    brake_on_zero: bool,
    /// A fresh command arrived since the cliff bits cleared.
    cmd_since_clear: bool,
    // BUMP_CLIFF
    bump_rx_us: Option<u64>,
    cliff_bits: bool,
    cliff_block: bool,
    // BATTERY
    vbat: f32,
    odom_every: Every,
    status_every: Every,
    status_seq: u8,
    pub faults: Faults,
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Faults {
    pub driver_l: bool,
    pub driver_r: bool,
    pub stall_l: bool,
    pub stall_r: bool,
    pub cmd_timeout: bool,
    pub estop_latched: bool,
    pub cliff_block: bool,
    pub not_armed: bool,
}

impl Default for Drive {
    fn default() -> Self {
        Self {
            l: Wheel::default(),
            r: Wheel::default(),
            started: false,
            last_step_us: 0,
            cmd_fresh: Freshness::new(),
            cmd_rx_us: None,
            cmd_l: 0.0,
            cmd_r: 0.0,
            brake_on_zero: true,
            cmd_since_clear: false,
            bump_rx_us: None,
            cliff_bits: false,
            cliff_block: false,
            vbat: power::PACK_NOMINAL_V,
            odom_every: Every::new(20_000),
            status_every: Every::new(100_000),
            status_seq: 0,
            faults: Faults::default(),
        }
    }
}

impl Drive {
    pub fn ticks(&self) -> (i32, i32) {
        (self.l.ticks, self.r.ticks)
    }

    pub fn speeds_mm_s(&self) -> (f32, f32) {
        (self.l.speed_mm_s, self.r.speed_mm_s)
    }

    fn safe(out: &mut DriveOutputs) {
        *out = DriveOutputs { duty_l: 0.0, duty_r: 0.0, brake_l: true, brake_r: true, sleep: false };
    }
}

impl NodeLogic for Drive {
    type In = DriveInputs;
    type Out = DriveOutputs;
    const ID: NodeId = NodeId::Drive;

    fn on_message(&mut self, msg: &Message, now_us: u64, core: &mut Core) {
        match msg {
            Message::DriveCmd(m) => {
                if !self.cmd_fresh.accept(m.seq()) {
                    return; // repeated seq: a stuck sender doesn't feed the watchdog
                }
                let max = drive::MAX_SPEED_MPS * 1000.0;
                self.cmd_l = num::clamp(m.left_mm_s() as f32, -max, max);
                self.cmd_r = num::clamp(m.right_mm_s() as f32, -max, max);
                self.brake_on_zero = m.brake_on_zero();
                self.cmd_rx_us = Some(now_us);
                if !self.cliff_bits {
                    self.cmd_since_clear = true;
                }
            }
            Message::BumpCliff(m) => {
                let docking = core.system(now_us).is_some_and(|s| s.docking);
                let cliff = !docking
                    && (m.cliff_l() || m.cliff_r() || m.tof_l_err() || m.tof_r_err());
                let bits = cliff || m.wheel_drop_l() || m.wheel_drop_r();
                if bits && !self.cliff_bits {
                    self.cmd_since_clear = false;
                }
                self.cliff_bits = bits;
                self.bump_rx_us = Some(now_us);
            }
            Message::Battery(m) => {
                let v = m.voltage_mv() as f32 / 1000.0;
                if v > power::PACK_EMPTY_V * 0.8 {
                    self.vbat = v;
                }
            }
            _ => {}
        }
    }

    fn step(&mut self, now_us: u64, i: &DriveInputs, core: &mut Core) -> DriveOutputs {
        let first = !self.started;
        self.started = true;
        let dt_s = if first { 0.001 } else { (now_us.saturating_sub(self.last_step_us)) as f32 * 1e-6 };
        self.last_step_us = now_us;
        core.state = NodeState::Ok;

        // 1. Sensors.
        self.l.encoder(i.pcnt_l, now_us, first);
        self.r.encoder(i.pcnt_r, now_us, first);
        self.l.current_a = i.isense_l_mv as f32 / 1000.0 / driver::CURRENT_SENSE_V_PER_A;
        self.r.current_a = i.isense_r_mv as f32 / 1000.0 / driver::CURRENT_SENSE_V_PER_A;

        // 2. Gates.
        let f = &mut self.faults;
        f.driver_l = i.fault_l;
        f.driver_r = i.fault_r;
        f.estop_latched = core.estop_latched();
        f.not_armed = !core.armed(now_us);
        f.cmd_timeout = self.cmd_rx_us.is_none_or(|t| now_us.saturating_sub(t) > CMD_TIMEOUT_US);
        let bump_stale = self.bump_rx_us.is_none_or(|t| now_us.saturating_sub(t) > BUMP_CLIFF_TIMEOUT_US);
        let docking = core.system(now_us).is_some_and(|s| s.docking);
        let cliff_now = self.cliff_bits || (bump_stale && !docking);
        // Block forward motion on a cliff; it stays until the bits clear AND a
        // new command arrives (D9).
        if cliff_now {
            self.cliff_block = true;
        } else if self.cliff_block && self.cmd_since_clear {
            self.cliff_block = false;
        }
        f.cliff_block = self.cliff_block;

        let mut out = DriveOutputs::default();
        let stop_all = f.estop_latched || f.not_armed || f.cmd_timeout || f.driver_l || f.driver_r;
        if stop_all {
            self.l.reset_control();
            self.r.reset_control();
            self.l.target_mm_s = 0.0;
            self.r.target_mm_s = 0.0;
            Drive::safe(&mut out);
        } else {
            let (mut tl, mut tr) = (self.cmd_l, self.cmd_r);
            if self.cliff_block {
                // Reverse only (D9). A wheel told to go forward is braked now
                // (stop within 20 ms), not ramped.
                if tl > 0.0 {
                    tl = 0.0;
                    self.l.setpoint_mm_s = self.l.setpoint_mm_s.min(0.0);
                }
                if tr > 0.0 {
                    tr = 0.0;
                    self.r.setpoint_mm_s = self.r.setpoint_mm_s.min(0.0);
                }
            }
            self.l.target_mm_s = tl;
            self.r.target_mm_s = tr;

            let vbat = self.vbat;
            let wheel = |w: &mut Wheel, stall_flag: &mut bool| -> (f32, bool) {
                // Stall (D6): high current + not moving for STALL_TIME.
                if w.target_mm_s == 0.0 {
                    w.stalled = false;
                }
                let stalling = w.current_a > driver::STALL_CURRENT_A && num::abs(w.speed_mm_s) < STALL_SPEED_MM_S;
                match (stalling, w.stall_since_us) {
                    (true, None) => w.stall_since_us = Some(now_us),
                    (true, Some(t0)) if now_us - t0 > (driver::STALL_TIME_S * 1e6) as u64 => w.stalled = true,
                    (false, _) => w.stall_since_us = None,
                    _ => {}
                }
                *stall_flag = w.stalled;
                if w.stalled {
                    w.reset_control();
                    return (0.0, true);
                }
                let duty = w.control(dt_s, vbat);
                let idle = w.target_mm_s == 0.0 && w.setpoint_mm_s == 0.0;
                if idle && self.brake_on_zero {
                    w.integ = 0.0;
                    (0.0, true)
                } else {
                    (duty, false)
                }
            };
            let (dl, bl) = wheel(&mut self.l, &mut f.stall_l);
            let (dr, br) = wheel(&mut self.r, &mut f.stall_r);
            out = DriveOutputs { duty_l: dl, duty_r: dr, brake_l: bl, brake_r: br, sleep: false };
        }

        // 4. Telemetry.
        if self.odom_every.due(now_us) {
            let m = WheelOdom::new(self.l.ticks, self.r.ticks).expect("full range");
            core.send(Frame::from_msg(&m));
        }
        if self.status_every.due(now_us) {
            let ma = |a: f32| num::clamp(a * 1000.0, 0.0, 6375.0) as u16;
            let mm = |v: f32| num::clamp(v, -32768.0, 32767.0) as i16;
            let f = self.faults;
            let m = DriveStatus::new(
                mm(self.l.speed_mm_s),
                mm(self.r.speed_mm_s),
                ma(self.l.current_a) / 25 * 25,
                ma(self.r.current_a) / 25 * 25,
                f.driver_l,
                f.driver_r,
                f.stall_l,
                f.stall_r,
                f.cmd_timeout,
                f.estop_latched,
                f.cliff_block,
                f.not_armed,
                self.status_seq,
            )
            .expect("clamped");
            self.status_seq = self.status_seq.wrapping_add(1);
            core.send(Frame::from_msg(&m));
        }
        out
    }
}

#[cfg(test)]
mod tests;

#[cfg(feature = "sim")]
impl node_common::sim::SimIo for Drive {
    fn inputs(i: ricebot_sim_wire::Inputs) -> Option<DriveInputs> {
        match i {
            ricebot_sim_wire::Inputs::Drive(d) => Some(d),
            _ => None,
        }
    }
    fn outputs(o: DriveOutputs) -> ricebot_sim_wire::Outputs {
        ricebot_sim_wire::Outputs::Drive(o)
    }
}
