//! Sensor node firmware logic (firmware-requirements.md §3). `no_std`.
//!
//! - IMU: forwards each new FIFO sample as `IMU_GYRO` + `IMU_ACCEL` with a
//!   shared `sample_seq` (S1, S2).
//! - Cliff ToF: threshold + hysteresis over consecutive samples; a sensor that
//!   stops ranging or reports invalid is `TOF_x_ERR` (S3, S4).
//! - Bumpers / wheel-drop: debounced (S5).
//! - `BUMP_CLIFF` at 50 Hz **and** immediately on any bit change (S6).
//!   Reported only, never `ESTOP` (S7, owner 2026-12-05).
//! - RGB LED + buzzer from `INDICATOR_CMD`, with local overrides for e-stop
//!   and Pi-heartbeat loss (S8).
#![no_std]

use node_common::{Core, Every, NodeLogic};
use ricebot_can::{BumpCliff, Frame, ImuAccel, ImuGyro, Message, NodeId, NodeState};
use ricebot_params::{cliff, switches};
pub use ricebot_sim_wire::{SensorInputs, SensorOutputs, TofReading};

/// A ToF with no new reading for this long is an error (fail safe).
pub const TOF_TIMEOUT_US: u64 = 100_000;

/// One debounced switch: the output follows the raw level once it has been
/// stable for `DEBOUNCE_MS`.
#[derive(Default, Clone, Copy)]
pub struct Debounce {
    state: bool,
    raw: bool,
    since_us: u64,
}

impl Debounce {
    pub fn update(&mut self, raw: bool, now_us: u64) -> bool {
        if raw != self.raw {
            self.raw = raw;
            self.since_us = now_us;
        }
        if self.state != self.raw && now_us - self.since_us >= switches::DEBOUNCE_MS as u64 * 1000 {
            self.state = self.raw;
        }
        self.state
    }
}

/// One cliff sensor's decision (S4).
#[derive(Default, Clone, Copy)]
pub struct CliffDetector {
    pub cliff: bool,
    pub err: bool,
    pub last_mm: u16,
    over: u8,
    under: u8,
    last_rx_us: Option<u64>,
}

impl CliffDetector {
    pub fn update(&mut self, r: Option<TofReading>, now_us: u64) {
        if let Some(r) = r {
            self.last_rx_us = Some(now_us);
            self.err = !r.valid;
            if r.valid {
                self.last_mm = r.distance_mm;
                if r.distance_mm > cliff::THRESHOLD_MM {
                    self.over = self.over.saturating_add(1);
                    self.under = 0;
                } else if r.distance_mm < cliff::THRESHOLD_MM - cliff::HYSTERESIS_MM {
                    self.under = self.under.saturating_add(1);
                    self.over = 0;
                }
                if self.over >= cliff::CONSECUTIVE_SAMPLES {
                    self.cliff = true;
                }
                if self.under >= cliff::CONSECUTIVE_SAMPLES {
                    self.cliff = false;
                }
            }
        }
        if self.last_rx_us.is_none_or(|t| now_us.saturating_sub(t) > TOF_TIMEOUT_US) {
            self.err = true;
        }
    }
}

#[derive(Default, Clone, Copy, PartialEq, Eq, Debug)]
pub struct Bits {
    pub bumper_l: bool,
    pub bumper_r: bool,
    pub drop_l: bool,
    pub drop_r: bool,
    pub cliff_l: bool,
    pub cliff_r: bool,
    pub tof_l_err: bool,
    pub tof_r_err: bool,
}

pub struct Sensor {
    sample_seq: u8,
    bump_seq: u8,
    bump_l: Debounce,
    bump_r: Debounce,
    drop_l: Debounce,
    drop_r: Debounce,
    cliff_l: CliffDetector,
    cliff_r: CliffDetector,
    pub bits: Bits,
    bump_every: Every,
    started_us: Option<u64>,
    // INDICATOR_CMD
    led_pattern: u8,
    led_color: u8,
    buzzer: u8,
    buzzer_start_us: u64,
}

impl Default for Sensor {
    fn default() -> Self {
        Self {
            sample_seq: 0,
            bump_seq: 0,
            bump_l: Debounce::default(),
            bump_r: Debounce::default(),
            drop_l: Debounce::default(),
            drop_r: Debounce::default(),
            cliff_l: CliffDetector::default(),
            cliff_r: CliffDetector::default(),
            bits: Bits::default(),
            bump_every: Every::new(20_000),
            started_us: None,
            led_pattern: 0,
            led_color: 0,
            buzzer: 0,
            buzzer_start_us: 0,
        }
    }
}

/// `INDICATOR_CMD` colours (can-protocol §2) as RGB.
fn color_rgb(c: u8) -> [u8; 3] {
    match c {
        0 => [255, 255, 255],
        1 => [0, 255, 0],
        2 => [0, 0, 255],
        3 => [255, 160, 0],
        4 => [255, 0, 0],
        5 => [160, 0, 255],
        _ => [0, 0, 0],
    }
}

/// LED pattern brightness 0..=255 at time `t_ms`.
fn pattern_level(p: u8, t_ms: u64) -> u8 {
    match p {
        1 => 255,                                       // SOLID
        2 => if t_ms % 1000 < 500 { 255 } else { 0 },  // SLOW_BLINK 1 Hz
        3 => if t_ms % 200 < 100 { 255 } else { 0 },   // FAST_BLINK 5 Hz
        4 => {
            // PULSE: 2 s triangle
            let ph = (t_ms % 2000) as u32;
            (if ph < 1000 { ph } else { 2000 - ph } * 255 / 1000) as u8
        }
        _ => 0,
    }
}

impl NodeLogic for Sensor {
    type In = SensorInputs;
    type Out = SensorOutputs;
    const ID: NodeId = NodeId::Sensor;

    fn on_message(&mut self, msg: &Message, now_us: u64, _core: &mut Core) {
        if let Message::IndicatorCmd(m) = msg {
            if m.buzzer_raw_val() != self.buzzer || m.buzzer_raw_val() == 0 {
                self.buzzer_start_us = now_us;
            }
            self.led_pattern = m.led_pattern_raw_val();
            self.led_color = m.led_color_raw_val();
            self.buzzer = m.buzzer_raw_val();
        }
    }

    fn step(&mut self, now_us: u64, i: &SensorInputs, core: &mut Core) -> SensorOutputs {
        let start = *self.started_us.get_or_insert(now_us);
        core.state = NodeState::Ok;

        // IMU (S2).
        if let Some(s) = i.imu {
            let sat = s.gyro.iter().chain(s.accel.iter()).any(|&v| v == i16::MAX || v == i16::MIN);
            let g = ImuGyro::new(s.gyro[0], s.gyro[1], s.gyro[2], self.sample_seq, sat, false).expect("full range");
            let a = ImuAccel::new(s.accel[0], s.accel[1], s.accel[2], self.sample_seq, s.temp_c).expect("full range");
            core.send(Frame::from_msg(&g));
            core.send(Frame::from_msg(&a));
            self.sample_seq = self.sample_seq.wrapping_add(1);
        }

        // Cliffs + switches (S3-S5). Give the ToFs one timeout after boot
        // before a missing reading counts as an error.
        let booting = now_us - start < TOF_TIMEOUT_US;
        self.cliff_l.update(i.tof_l, now_us);
        self.cliff_r.update(i.tof_r, now_us);
        let bits = Bits {
            bumper_l: self.bump_l.update(i.bumper_l, now_us),
            bumper_r: self.bump_r.update(i.bumper_r, now_us),
            drop_l: self.drop_l.update(i.wheel_drop_l, now_us),
            drop_r: self.drop_r.update(i.wheel_drop_r, now_us),
            cliff_l: self.cliff_l.cliff,
            cliff_r: self.cliff_r.cliff,
            tof_l_err: self.cliff_l.err && !booting,
            tof_r_err: self.cliff_r.err && !booting,
        };
        if bits != self.bits {
            self.bump_every.trigger(); // S6: immediately on change
            self.bits = bits;
        }
        if self.bump_every.due(now_us) {
            let b = self.bits;
            let m = BumpCliff::new(
                b.bumper_l,
                b.bumper_r,
                b.drop_l,
                b.drop_r,
                b.cliff_l,
                b.cliff_r,
                b.tof_l_err,
                b.tof_r_err,
                self.cliff_l.last_mm,
                self.cliff_r.last_mm,
                self.bump_seq,
            )
            .expect("full range");
            self.bump_seq = self.bump_seq.wrapping_add(1);
            core.send(Frame::from_msg(&m));
        }

        // Indicator (S8): local overrides first.
        let t_ms = now_us / 1000;
        let (pattern, color) = if core.estop_latched() {
            (3, 4) // RED FAST_BLINK
        } else if core.pi_lost(now_us) {
            (4, 3) // amber PULSE
        } else {
            (self.led_pattern, self.led_color)
        };
        let lvl = pattern_level(pattern, t_ms) as u16;
        let rgb = color_rgb(color).map(|c| (c as u16 * lvl / 255) as u8);
        let since = (now_us - self.buzzer_start_us) / 1000;
        let buzzer_hz = match self.buzzer {
            1 if since < 80 => 2700,                                    // CHIRP
            2 if since < 80 || (160..240).contains(&since) => 2700,     // DOUBLE_CHIRP
            3 => if t_ms % 500 < 250 { 2000 } else { 2700 },            // ALARM
            4 if since < 600 => 400,                                    // ERROR
            _ => 0,
        };
        SensorOutputs { led_rgb: rgb, buzzer_hz }
    }
}

#[cfg(feature = "sim")]
impl node_common::sim::SimIo for Sensor {
    fn inputs(i: ricebot_sim_wire::Inputs) -> Option<SensorInputs> {
        match i {
            ricebot_sim_wire::Inputs::Sensor(s) => Some(s),
            _ => None,
        }
    }
    fn outputs(o: SensorOutputs) -> ricebot_sim_wire::Outputs {
        ricebot_sim_wire::Outputs::Sensor(o)
    }
}

#[cfg(test)]
mod tests {
    extern crate std;
    use super::*;
    use node_common::Runner;
    use ricebot_can::decode;
    use ricebot_sim_wire::ImuSample;

    fn tof(mm: u16) -> Option<TofReading> {
        Some(TofReading { distance_mm: mm, valid: true })
    }

    #[test]
    fn imu_pairs_share_sample_seq() {
        let mut r = Runner::new(Sensor::default());
        let inp = SensorInputs { imu: Some(ImuSample { gyro: [1, 2, 3], accel: [4, 5, 8192], temp_c: 30 }), ..Default::default() };
        r.step(0, &inp);
        let (mut g, mut a) = (None, None);
        while let Some(f) = r.pop_tx() {
            match decode(&f).unwrap() {
                Message::ImuGyro(m) => g = Some((m.gz(), m.sample_seq())),
                Message::ImuAccel(m) => a = Some((m.az(), m.sample_seq())),
                _ => {}
            }
        }
        assert_eq!(g, Some((3, 0)));
        assert_eq!(a, Some((8192, 0)));
    }

    #[test]
    fn cliff_needs_consecutive_samples_and_hysteresis() {
        let mut c = CliffDetector::default();
        c.update(tof(80), 0);
        assert!(!c.cliff);
        c.update(tof(80), 20_000);
        assert!(c.cliff);
        c.update(tof(cliff::THRESHOLD_MM - 2), 40_000); // inside hysteresis band
        c.update(tof(cliff::THRESHOLD_MM - 2), 60_000);
        assert!(c.cliff);
        c.update(tof(16), 80_000);
        c.update(tof(16), 100_000);
        assert!(!c.cliff);
        c.update(None, 250_000);
        assert!(c.err, "no reading for > 100 ms is an error");
    }

    #[test]
    fn bump_cliff_sent_immediately_on_change() {
        let mut r = Runner::new(Sensor::default());
        let mut t = 0;
        let mut inp = SensorInputs { tof_l: tof(16), tof_r: tof(16), ..Default::default() };
        for _ in 0..200 {
            r.step(t, &inp);
            t += 1000;
            while r.pop_tx().is_some() {}
        }
        inp.bumper_l = true;
        let mut sent_at = None;
        for k in 0..20 {
            r.step(t, &inp);
            while let Some(f) = r.pop_tx() {
                if let Ok(Message::BumpCliff(m)) = decode(&f) {
                    if m.bumper_l() && sent_at.is_none() {
                        sent_at = Some(k);
                    }
                }
            }
            t += 1000;
        }
        // Debounce (5 ms) then immediate, not on the next 20 ms slot.
        assert!(sent_at.is_some_and(|k| k <= switches::DEBOUNCE_MS as i32 + 1), "{sent_at:?}");
    }
}
