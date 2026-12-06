//! Power node firmware logic (firmware-requirements.md §5). `no_std`.
//!
//! - INA226 pack voltage/current → coulomb-counted SoC, reset to 100 % at
//!   charge termination (P1). Boot estimate from the OCV curve until then
//!   (`soc_valid` = false).
//! - Charger supervision: charging only with a valid NTC between 0 and 45 °C
//!   (P2, P3).
//! - Rails and the shutdown handshake: after `OK_TO_POWER_DOWN` and the Pi's
//!   heartbeat stopping, wait `SHUTDOWN_DELAY_S`, then cut the Pi and Nano
//!   rails (deep standby). Heartbeat lost without the handshake (crash): wait
//!   `CRASH_SHUTDOWN_S` (P4, P5).
//! - Wake on schedule or the button (P7).
//! - E-stop button → `ESTOP (BUTTON)` 3 × 10 ms apart, then 1 Hz (P9).
//! - `BATTERY` 1 Hz, `POWER_STATUS` 1 Hz + on change (P10).
#![no_std]

use node_common::{Core, Every, HEARTBEAT_TIMEOUT_US, NodeLogic, num};
use ricebot_can::{
    Battery, EstopReason, Frame, Message, NodeId, NodeState, PowerStatus, PowerStatusChargeState,
    PowerStatusWakeReason, SeqCounter,
};
use ricebot_params::power as p;
pub use ricebot_sim_wire::{PowerInputs, PowerOutputs};

/// Pack open-circuit voltage → SoC (inverse of `OCV_PER_CELL`).
pub fn soc_from_ocv(pack_v: f32) -> f32 {
    let cell = pack_v / p::CELLS as f32;
    let t = &p::OCV_PER_CELL;
    if cell <= t[0].1 {
        return 0.0;
    }
    for w in t.windows(2) {
        let ((s0, v0), (s1, v1)) = (w[0], w[1]);
        if cell <= v1 {
            return s0 + (s1 - s0) * (cell - v0) / (v1 - v0);
        }
    }
    1.0
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Wake {
    PowerOn,
    Schedule,
    Button,
}

pub struct Power {
    started: bool,
    last_us: u64,
    pub soc: f32,
    pub soc_valid: bool,
    pub pi_en: bool,
    pub nano_en: bool,
    pub standby: bool,
    // Shutdown handshake.
    ok_to_power_down: bool,
    pi_hb_us: Option<u64>,
    cut_at_us: Option<u64>,
    wake_at_us: Option<u64>,
    wake: Wake,
    button_prev: bool,
    // E-stop.
    estop_prev: bool,
    estop_burst: u8,
    estop_next_us: u64,
    estop_seq: SeqCounter,
    // Telemetry.
    battery_every: Every,
    status_every: Every,
    batt_seq: u8,
    status_seq: u8,
    last_status: [u8; 6],
}

impl Default for Power {
    fn default() -> Self {
        Self {
            started: false,
            last_us: 0,
            soc: 0.0,
            soc_valid: false,
            pi_en: true, // power-on: the Pi boots
            nano_en: true,
            standby: false,
            ok_to_power_down: false,
            pi_hb_us: None,
            cut_at_us: None,
            wake_at_us: None,
            wake: Wake::PowerOn,
            button_prev: false,
            estop_prev: false,
            estop_burst: 0,
            estop_next_us: 0,
            estop_seq: SeqCounter::new(),
            battery_every: Every::new(1_000_000),
            status_every: Every::new(1_000_000),
            batt_seq: 0,
            status_seq: 0,
            last_status: [0; 6],
        }
    }
}

impl Power {
    fn wake_up(&mut self, why: Wake) {
        self.pi_en = true;
        self.nano_en = true;
        self.standby = false;
        self.wake = why;
        self.wake_at_us = None;
        self.cut_at_us = None;
        self.ok_to_power_down = false;
        self.pi_hb_us = None; // give the Pi its boot time before "lost" counts
    }

    /// Seconds until the Pi rail is cut, 0 = none.
    pub fn pending_shutdown_s(&self, now_us: u64) -> u8 {
        self.cut_at_us.map_or(0, |t| (t.saturating_sub(now_us).div_ceil(1_000_000)).min(255) as u8)
    }
}

impl NodeLogic for Power {
    type In = PowerInputs;
    type Out = PowerOutputs;
    const ID: NodeId = NodeId::Power;

    fn on_message(&mut self, msg: &Message, now_us: u64, _core: &mut Core) {
        match msg {
            Message::Heartbeat { node: NodeId::Pi, .. } => {
                self.pi_hb_us = Some(now_us);
                if !self.ok_to_power_down {
                    self.cut_at_us = None; // the Pi came back: cancel a crash countdown
                }
            }
            Message::PowerCmd(m) => {
                let wake_min = m.wake_in_min() as u64;
                match m.request_raw_val() {
                    1 => {
                        // OK_TO_POWER_DOWN (map saved, Pi shutting down)
                        self.ok_to_power_down = true;
                        if wake_min > 0 {
                            self.wake_at_us = Some(now_us + wake_min * 60_000_000);
                        }
                    }
                    2 => {
                        self.ok_to_power_down = false;
                        self.cut_at_us = None;
                    }
                    3 => self.nano_en = true,
                    4 => self.nano_en = false,
                    5 => {
                        self.wake_at_us = (wake_min > 0).then(|| now_us + wake_min * 60_000_000);
                    }
                    _ => {}
                }
            }
            _ => {}
        }
    }

    fn step(&mut self, now_us: u64, i: &PowerInputs, core: &mut Core) -> PowerOutputs {
        let pack_v = i.pack_mv as f32 / 1000.0;
        // µV / Ω = µA.
        let current_a = i.shunt_uv as f32 / p::SHUNT_OHM / 1e6;
        if !self.started {
            self.started = true;
            self.soc = soc_from_ocv(pack_v);
            self.last_us = now_us;
        }
        let dt_s = (now_us - self.last_us) as f32 * 1e-6;
        self.last_us = now_us;
        core.state = NodeState::Ok;

        // Coulomb counting (P1).
        self.soc = num::clamp(self.soc + current_a * dt_s / 3600.0 / p::PACK_CAPACITY_AH, 0.0, 1.0);
        if i.charger_stat == 7 {
            self.soc = 1.0;
            self.soc_valid = true;
        }

        // Charger supervision (P3).
        let temp_c = i.pack_temp_dc.map(|d| d as f32 / 10.0);
        let ntc_open = temp_c.is_none();
        let temp_ok = temp_c.is_some_and(|t| (p::CHARGE_TEMP_MIN_C..=p::CHARGE_TEMP_MAX_C).contains(&t));
        let charge_en = temp_ok;

        // Shutdown handshake (P5).
        let pi_lost = self.pi_hb_us.is_some_and(|t| now_us - t > HEARTBEAT_TIMEOUT_US);
        if !self.standby && pi_lost && self.cut_at_us.is_none() {
            let wait = if self.ok_to_power_down { p::SHUTDOWN_DELAY_S } else { p::CRASH_SHUTDOWN_S };
            self.cut_at_us = Some(now_us + (wait * 1e6) as u64);
        }
        if let Some(t) = self.cut_at_us {
            if now_us >= t {
                self.pi_en = false;
                self.nano_en = false;
                self.standby = true;
                self.cut_at_us = None;
                self.pi_hb_us = None;
            }
        }
        // Wake (P7).
        let button_edge = i.wake_button && !self.button_prev;
        self.button_prev = i.wake_button;
        if self.standby {
            if button_edge {
                self.wake_up(Wake::Button);
            } else if self.wake_at_us.is_some_and(|t| now_us >= t) {
                self.wake_up(Wake::Schedule);
            }
        }

        // E-stop (P9): 3 frames 10 ms apart on press, then 1 Hz; one
        // `active = 0` on release.
        if i.estop_pressed && !self.estop_prev {
            self.estop_burst = 3;
            self.estop_next_us = now_us;
        }
        if !i.estop_pressed && self.estop_prev {
            let f = core.estop_frame(EstopReason::Button, false, &mut self.estop_seq);
            core.send(f);
        }
        self.estop_prev = i.estop_pressed;
        if i.estop_pressed && now_us >= self.estop_next_us {
            let f = core.estop_frame(EstopReason::Button, true, &mut self.estop_seq);
            core.send(f);
            if self.estop_burst > 1 {
                self.estop_burst -= 1;
                self.estop_next_us = now_us + 10_000;
            } else {
                self.estop_burst = 0;
                self.estop_next_us = now_us + 1_000_000;
            }
        }

        // Telemetry (P10).
        if self.battery_every.due(now_us) {
            let soc_pct = (self.soc * 200.0) as u32 as f32 / 2.0; // 0.5 % steps
            let ma = num::clamp(current_a * 1000.0, -32768.0, 32767.0) as i16;
            let tc = temp_c.map_or(0, |t| num::clamp(t, -128.0, 127.0) as i8);
            let low = soc_pct <= p::LOW_SOC_PCT;
            let m = Battery::new(i.pack_mv, ma, soc_pct, tc, self.soc_valid, !ntc_open, low, self.batt_seq)
                .expect("clamped");
            self.batt_seq = self.batt_seq.wrapping_add(1);
            core.send(Frame::from_msg(&m));
        }
        let charge_state = if i.charger_power_good && !temp_ok {
            PowerStatusChargeState::FaultTemp
        } else {
            match i.charger_stat {
                1 | 2 => PowerStatusChargeState::Precharge,
                3 => PowerStatusChargeState::Cc,
                4 | 6 => PowerStatusChargeState::Cv,
                7 => PowerStatusChargeState::Done,
                _ => PowerStatusChargeState::NotCharging,
            }
        };
        let wake = match self.wake {
            Wake::PowerOn => PowerStatusWakeReason::PowerOn,
            Wake::Schedule => PowerStatusWakeReason::Schedule,
            Wake::Button => PowerStatusWakeReason::Button,
        };
        let over_temp = temp_c.is_some_and(|t| t > p::CHARGE_TEMP_MAX_C);
        let under_v = pack_v < p::PACK_EMPTY_V;
        let m = PowerStatus::new(
            charge_state,
            self.pi_en,
            self.nano_en,
            i.motor_relay_on,
            i.estop_pressed,
            i.charger_power_good,
            false, // Wi-Fi: not simulated
            wake,
            self.pending_shutdown_s(now_us),
            false,
            false,
            ntc_open,
            over_temp,
            under_v,
            self.status_seq,
        )
        .expect("in range");
        // Compare everything except the seq byte for "on change".
        let mut key = *m.raw();
        key[5] = 0;
        if key != self.last_status {
            self.last_status = key;
            self.status_every.trigger();
        }
        if self.status_every.due(now_us) {
            self.status_seq = self.status_seq.wrapping_add(1);
            core.send(Frame::from_msg(&m));
        }

        PowerOutputs { pi_rail_en: self.pi_en, nano_rail_en: self.nano_en, charge_en, status_led: self.pi_en }
    }
}

#[cfg(feature = "sim")]
impl node_common::sim::SimIo for Power {
    fn inputs(i: ricebot_sim_wire::Inputs) -> Option<PowerInputs> {
        match i {
            ricebot_sim_wire::Inputs::Power(x) => Some(x),
            _ => None,
        }
    }
    fn outputs(o: PowerOutputs) -> ricebot_sim_wire::Outputs {
        ricebot_sim_wire::Outputs::Power(o)
    }
}

#[cfg(test)]
mod tests {
    extern crate std;
    use super::*;
    use node_common::Runner;
    use ricebot_can::{Heartbeat, PowerCmd, PowerCmdRequest, decode};

    fn inputs() -> PowerInputs {
        PowerInputs { pack_mv: 13_200, shunt_uv: 0, pack_temp_dc: Some(250), ..Default::default() }
    }

    fn pi_hb(r: &mut Runner<Power>, t: u64) {
        let hb = Heartbeat { state: ricebot_can::NodeState::Ok, uptime_ms: 0, tx_err: 0, rx_err: 0, seq: (t / 100_000) as u8 };
        r.rx(&hb.encode(NodeId::Pi), t);
    }

    #[test]
    fn ocv_lookup_is_monotonic_and_bounded() {
        assert_eq!(soc_from_ocv(9.0), 0.0);
        assert_eq!(soc_from_ocv(15.0), 1.0);
        assert!((soc_from_ocv(4.0 * 3.30) - 0.5).abs() < 0.01);
    }

    #[test]
    fn coulomb_counts_discharge() {
        let mut r = Runner::new(Power::default());
        let mut i = inputs();
        r.step(0, &i);
        let soc0 = r.logic.soc;
        // -3 A for 360 s = 0.3 Ah = 5 % of 6 Ah. shunt µV = A × Ω × 1e6.
        i.shunt_uv = (-3.0 * p::SHUNT_OHM * 1e6) as i32;
        for k in 1..=3600u64 {
            r.step(k * 100_000, &i);
        }
        assert!((soc0 - r.logic.soc - 0.05).abs() < 0.002, "{} -> {}", soc0, r.logic.soc);
    }

    #[test]
    fn handshake_then_heartbeat_loss_cuts_rails_after_delay() {
        let mut r = Runner::new(Power::default());
        let i = inputs();
        let mut t = 0;
        for _ in 0..10 {
            pi_hb(&mut r, t);
            r.step(t, &i);
            t += 100_000;
        }
        let m = PowerCmd::new(PowerCmdRequest::OkToPowerDown, 30, 1).unwrap();
        r.rx(&Frame::from_msg(&m), t);
        // Pi stops; rails stay on for heartbeat timeout + SHUTDOWN_DELAY.
        let cut_by = t + 300_000 + (p::SHUTDOWN_DELAY_S * 1e6) as u64 + 200_000;
        while t < cut_by {
            r.step(t, &i);
            t += 100_000;
        }
        assert!(!r.logic.pi_en && r.logic.standby);
        // Scheduled wake after 30 min.
        while t < 31 * 60_000_000 {
            r.step(t, &i);
            t += 1_000_000;
        }
        assert!(r.logic.pi_en && !r.logic.standby);
    }

    #[test]
    fn estop_burst_then_1hz() {
        let mut r = Runner::new(Power::default());
        let mut i = inputs();
        i.estop_pressed = true;
        let mut times = std::vec::Vec::new();
        for ms in 0..2100u64 {
            r.step(ms * 1000, &i);
            while let Some(f) = r.pop_tx() {
                if let Ok(Message::Estop(m)) = decode(&f) {
                    assert_eq!(m.active(), 1);
                    times.push(ms);
                }
            }
        }
        assert_eq!(times, [0, 10, 20, 1020, 2020]);
    }

    #[test]
    fn no_charging_when_hot_or_ntc_open() {
        let mut r = Runner::new(Power::default());
        let mut i = inputs();
        i.charger_power_good = true;
        assert!(r.step(0, &i).charge_en);
        i.pack_temp_dc = Some(500);
        assert!(!r.step(1000, &i).charge_en);
        i.pack_temp_dc = None;
        assert!(!r.step(2000, &i).charge_en);
    }
}
