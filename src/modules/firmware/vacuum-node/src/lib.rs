//! Vacuum node firmware logic (firmware-requirements.md §4). `no_std`.
//!
//! Explicit on/off from `VACUUM_CMD.run` (owner, 2026-12-05): OFF → STARTING
//! (soft-start ramp) → RUNNING → STOPPING (ramp down) → OFF. JAM (current out
//! of band) stops the fan until the Pi sends OFF. `VACUUM_STATUS` at 10 Hz and
//! immediately on a state change, with `cmd_seq_ack` (V1–V8).
#![no_std]

use node_common::{Core, Every, NodeLogic, num};
use ricebot_can::{Freshness, Frame, Message, NodeId, NodeState, VacuumStatus, VacuumStatusState};
use ricebot_params::vacuum as p;
pub use ricebot_sim_wire::{VacuumInputs, VacuumOutputs};

/// No fresh `VACUUM_CMD` for this long → fan off (V6).
pub const CMD_TIMEOUT_US: u64 = 200_000;
/// Only judge the current band at or above this applied speed (below it the
/// fan draws too little to tell a clog from normal running).
pub const JAM_CHECK_MIN_PCT: f32 = 60.0;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum State {
    Off,
    Starting,
    Running,
    Stopping,
    Jam,
    Fault,
}

impl State {
    fn wire(self) -> VacuumStatusState {
        match self {
            State::Off => VacuumStatusState::Off,
            State::Starting => VacuumStatusState::Starting,
            State::Running => VacuumStatusState::Running,
            State::Stopping => VacuumStatusState::Stopping,
            State::Jam => VacuumStatusState::Jam,
            State::Fault => VacuumStatusState::Fault,
        }
    }
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Faults {
    pub overcurrent: bool,
    pub jam: bool,
    pub cmd_timeout: bool,
    pub estop_latched: bool,
    pub not_armed: bool,
}

pub struct Vacuum {
    pub state: State,
    cmd_fresh: Freshness,
    cmd_rx_us: Option<u64>,
    run: bool,
    target_pct: f32,
    light_pct: f32,
    ack: u8,
    applied_pct: f32,
    current_a: f32,
    out_of_band_since: Option<u64>,
    tach_last: u32,
    tach_t_us: u64,
    rpm: u16,
    last_us: Option<u64>,
    pub faults: Faults,
    status_every: Every,
    status_seq: u8,
}

impl Default for Vacuum {
    fn default() -> Self {
        Self {
            state: State::Off,
            cmd_fresh: Freshness::new(),
            cmd_rx_us: None,
            run: false,
            target_pct: 0.0,
            light_pct: 0.0,
            ack: 0,
            applied_pct: 0.0,
            current_a: 0.0,
            out_of_band_since: None,
            tach_last: 0,
            tach_t_us: 0,
            rpm: 0,
            last_us: None,
            faults: Faults::default(),
            status_every: Every::new(100_000),
            status_seq: 0,
        }
    }
}

impl NodeLogic for Vacuum {
    type In = VacuumInputs;
    type Out = VacuumOutputs;
    const ID: NodeId = NodeId::Vacuum;

    fn on_message(&mut self, msg: &Message, now_us: u64, _core: &mut Core) {
        if let Message::VacuumCmd(m) = msg {
            if !self.cmd_fresh.accept(m.seq()) {
                return;
            }
            self.cmd_rx_us = Some(now_us);
            self.run = m.run_raw_val() == 1;
            self.target_pct = m.fan_pct() as f32;
            self.light_pct = m.light_pct() as f32;
            self.ack = m.seq();
        }
    }

    fn step(&mut self, now_us: u64, i: &VacuumInputs, core: &mut Core) -> VacuumOutputs {
        let dt_s = self.last_us.map_or(0.0, |t| (now_us - t) as f32 * 1e-6);
        self.last_us = Some(now_us);
        core.state = NodeState::Ok;

        self.current_a = i.isense_mv as f32 / 1000.0 / p::CURRENT_SENSE_V_PER_A;
        if p::TACH_PULSES_PER_REV > 0 && now_us - self.tach_t_us >= 100_000 {
            let pulses = i.tach_pulses.wrapping_sub(self.tach_last) as f32;
            let s = (now_us - self.tach_t_us) as f32 * 1e-6;
            self.rpm = (pulses / p::TACH_PULSES_PER_REV as f32 / s * 60.0) as u16;
            self.tach_last = i.tach_pulses;
            self.tach_t_us = now_us;
        }

        let armed = core.armed(now_us);
        let f = &mut self.faults;
        f.estop_latched = core.estop_latched();
        f.cmd_timeout = self.cmd_rx_us.is_none_or(|t| now_us - t > CMD_TIMEOUT_US);
        // NOT_ARMED: an ON command was refused (V1).
        f.not_armed = self.run && !armed;
        let want_run = self.run && armed && !f.cmd_timeout;

        let prev = self.state;
        let ramp = 100.0 / p::SOFT_START_S * dt_s;
        let hard_off = f.estop_latched || !armed;
        match self.state {
            State::Jam | State::Fault => {
                self.applied_pct = 0.0;
                if !self.run {
                    self.state = State::Off; // cleared by the Pi sending OFF
                }
            }
            _ => {
                let target = if want_run { self.target_pct } else { 0.0 };
                self.applied_pct = if hard_off { 0.0 } else { num::approach(self.applied_pct, target, ramp) };
                self.state = if want_run {
                    if self.applied_pct == target { State::Running } else { State::Starting }
                } else if self.applied_pct > 0.0 {
                    State::Stopping
                } else {
                    State::Off
                };
            }
        }

        // Jam / clog (V4): current out of band while running at speed.
        if self.state == State::Running && self.applied_pct >= JAM_CHECK_MIN_PCT {
            let over = self.current_a > p::RUN_CURRENT_MAX_A;
            let under = self.current_a < p::RUN_CURRENT_MIN_A;
            if over || under {
                let t0 = *self.out_of_band_since.get_or_insert(now_us);
                if now_us - t0 > (p::JAM_TIME_S * 1e6) as u64 {
                    self.state = State::Jam;
                    self.applied_pct = 0.0;
                    f.overcurrent = over;
                    f.jam = true;
                }
            } else {
                self.out_of_band_since = None;
            }
        } else {
            self.out_of_band_since = None;
        }
        if self.state == State::Off {
            f.jam = false;
            f.overcurrent = false;
        }

        if self.state != prev {
            self.status_every.trigger(); // V7: immediately on a state change
        }
        if self.status_every.due(now_us) {
            let ma = num::clamp(self.current_a * 1000.0, 0.0, 6375.0) as u16 / 25 * 25;
            let f = self.faults;
            let m = VacuumStatus::new(
                self.state.wire(),
                ma,
                self.rpm,
                self.applied_pct as u8,
                self.ack,
                f.overcurrent,
                f.jam,
                false,
                f.cmd_timeout,
                f.estop_latched,
                f.not_armed,
                self.status_seq,
            )
            .expect("clamped");
            self.status_seq = self.status_seq.wrapping_add(1);
            core.send(Frame::from_msg(&m));
        }

        let light = if armed && !self.faults.cmd_timeout { self.light_pct / 100.0 } else { 0.0 };
        VacuumOutputs {
            fan_duty: self.applied_pct / 100.0,
            fan_supply_en: self.applied_pct > 0.0, // V2
            light_duty: light,
        }
    }
}

#[cfg(feature = "sim")]
impl node_common::sim::SimIo for Vacuum {
    fn inputs(i: ricebot_sim_wire::Inputs) -> Option<VacuumInputs> {
        match i {
            ricebot_sim_wire::Inputs::Vacuum(v) => Some(v),
            _ => None,
        }
    }
    fn outputs(o: VacuumOutputs) -> ricebot_sim_wire::Outputs {
        ricebot_sim_wire::Outputs::Vacuum(o)
    }
}

#[cfg(test)]
mod tests {
    extern crate std;
    use super::*;
    use node_common::Runner;
    use ricebot_can::{SystemState, SystemStateMode, VacuumCmd, VacuumCmdRun, decode};

    struct B {
        r: Runner<Vacuum>,
        t: u64,
        seq: u8,
    }

    impl B {
        fn new() -> Self {
            Self { r: Runner::new(Vacuum::default()), t: 0, seq: 0 }
        }
        /// Run `ms` with the Pi sending VACUUM_CMD + SYSTEM_STATE at 10 Hz.
        fn run(&mut self, ms: u64, on: bool, armed: bool, amps: f32) -> std::vec::Vec<(State, u8)> {
            let mut status = std::vec::Vec::new();
            for _ in 0..ms {
                if self.t % 100_000 == 0 {
                    self.seq = self.seq.wrapping_add(1);
                    let run = if on { VacuumCmdRun::On } else { VacuumCmdRun::Off };
                    let c = VacuumCmd::new(run, 70, 40, self.seq).unwrap();
                    let s = SystemState::new(SystemStateMode::SpotClean, armed as u8, false, false, self.seq).unwrap();
                    self.r.rx(&Frame::from_msg(&s), self.t);
                    self.r.rx(&Frame::from_msg(&c), self.t);
                }
                let mv = (amps * p::CURRENT_SENSE_V_PER_A * 1000.0) as u16;
                self.r.step(self.t, &VacuumInputs { isense_mv: mv, tach_pulses: 0 });
                while let Some(f) = self.r.pop_tx() {
                    if let Ok(Message::VacuumStatus(m)) = decode(&f) {
                        status.push((self_state(m.state_raw_val()), m.cmd_seq_ack()));
                    }
                }
                self.t += 1000;
            }
            status
        }
    }

    fn self_state(v: u8) -> State {
        [State::Off, State::Starting, State::Running, State::Stopping, State::Jam, State::Fault][v as usize]
    }

    #[test]
    fn on_ramps_to_running_then_off_ramps_down() {
        let mut b = B::new();
        b.run(300, true, true, 1.5);
        assert_eq!(b.r.logic.state, State::Starting);
        b.run(1000, true, true, 1.5);
        assert_eq!(b.r.logic.state, State::Running);
        assert!((b.r.logic.applied_pct - 70.0).abs() < 0.01);
        let st = b.run(1200, false, true, 1.5);
        assert_eq!(b.r.logic.state, State::Off);
        assert!(st.iter().any(|s| s.0 == State::Stopping));
    }

    #[test]
    fn refused_when_not_armed() {
        let mut b = B::new();
        b.run(500, true, false, 0.0);
        assert_eq!(b.r.logic.state, State::Off);
        assert!(b.r.logic.faults.not_armed);
    }

    #[test]
    fn jam_on_low_current_then_cleared_by_off() {
        let mut b = B::new();
        b.run(1500, true, true, 1.5);
        assert_eq!(b.r.logic.state, State::Running);
        b.run(700, true, true, 0.1); // clogged inlet: fan unloads
        assert_eq!(b.r.logic.state, State::Jam);
        b.run(200, false, true, 0.0);
        assert_eq!(b.r.logic.state, State::Off);
    }

    #[test]
    fn status_on_change_and_ack() {
        let mut b = B::new();
        let st = b.run(150, true, true, 1.5);
        // 10 Hz status plus an immediate one when OFF -> STARTING.
        assert!(st.iter().any(|s| s.0 == State::Starting && s.1 == b.seq));
    }

    #[test]
    fn command_timeout_stops_fan() {
        let mut b = B::new();
        b.run(1500, true, true, 1.5);
        for _ in 0..300 {
            b.r.step(b.t, &VacuumInputs { isense_mv: 600, tach_pulses: 0 });
            b.t += 1000;
        }
        assert!(b.r.logic.faults.cmd_timeout);
        assert_eq!(b.r.logic.applied_pct, 0.0);
    }
}
