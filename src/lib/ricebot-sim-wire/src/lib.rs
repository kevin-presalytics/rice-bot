//! Node IO snapshots and the plant <-> node-sim wire protocol.
//!
//! **IO snapshots** (`*Inputs` / `*Outputs`) are what one node's firmware
//! reads from and writes to its hardware in one control step, in the units
//! the ESP32 driver layer delivers (counts, mV, µV, levels). The firmware
//! logic is written against these structs (ADR 0007 §2):
//!
//! - on the **ESP32**, the HAL samples the peripherals (PCNT, ADC, SPI/I²C
//!   drivers, GPIO) into `*Inputs`, calls the node's `step`, and applies the
//!   returned `*Outputs` (MCPWM, LEDC, GPIO);
//! - in the **simulation**, the plant fills `*Inputs` from its models and
//!   Gazebo and sends them over the node's Unix socket each tick (ADR 0006).
//!
//! **Wire protocol** ([`ToNode`] / [`FromNode`]): one postcard-encoded value
//! per `SOCK_SEQPACKET` message. The node sends `FromNode::Hello` first; then
//! for every tick the plant sends `ToNode::Tick` and waits for
//! `FromNode::Outputs`. `serde` derives exist only with the `serde` feature,
//! so the flashed firmware never compiles them.
#![no_std]
#![forbid(unsafe_code)]

#[cfg(feature = "serde")]
use serde::{Deserialize, Serialize};

/// Bump on any change to the types below; the plant rejects a mismatch.
pub const SCHEMA_VERSION: u16 = 1;

/// Socket file name for a node (in `$SIM_WIRE_DIR`, default
/// `/run/ricebot/sim-wires`).
pub const fn socket_name(node_id: u8) -> &'static str {
    match node_id {
        0x02 => "drive.sock",
        0x03 => "sensor.sock",
        0x04 => "vacuum.sock",
        0x05 => "power.sock",
        _ => "unknown.sock",
    }
}

pub const DEFAULT_DIR: &str = "/run/ricebot/sim-wires";

macro_rules! io_struct {
    ($(#[$m:meta])* pub struct $name:ident { $($(#[$fm:meta])* pub $f:ident : $t:ty,)* }) => {
        $(#[$m])*
        #[derive(Clone, Copy, Debug, Default, PartialEq)]
        #[cfg_attr(feature = "serde", derive(Serialize, Deserialize))]
        pub struct $name { $($(#[$fm])* pub $f: $t,)* }
    };
}

// ---------------------------------------------------------------- drive ----
io_struct! {
    /// Drive node inputs: 2 × encoder (PCNT), 2 × DRV8874 IPROPI (ADC), nFAULT.
    pub struct DriveInputs {
        /// PCNT counters, **16-bit, wrapping** like the hardware; the firmware
        /// extends them to i32. + = wheel turning the robot forward.
        pub pcnt_l: i16,
        pub pcnt_r: i16,
        /// IPROPI voltage, mV (A-DR03 V/A). Magnitude only.
        pub isense_l_mv: u16,
        pub isense_r_mv: u16,
        /// nFAULT asserted (driver over-current / over-temp / UVLO).
        pub fault_l: bool,
        pub fault_r: bool,
    }
}

io_struct! {
    /// Drive node outputs to the two DRV8874 (PH/EN mode).
    pub struct DriveOutputs {
        /// Signed PWM duty, -1..1; + = forward. Ignored while braking.
        pub duty_l: f32,
        pub duty_r: f32,
        /// Brake: both low-side switches on (motor terminals shorted).
        pub brake_l: bool,
        pub brake_r: bool,
        /// nSLEEP low: driver off, outputs Hi-Z (coast).
        pub sleep: bool,
    }
}

// --------------------------------------------------------------- sensor ----
io_struct! {
    /// One ICM-42688-P FIFO sample, raw counts in the chip frame.
    pub struct ImuSample {
        pub gyro: [i16; 3],
        pub accel: [i16; 3],
        pub temp_c: i8,
    }
}

io_struct! {
    /// One completed VL53L4CD ranging.
    pub struct TofReading {
        pub distance_mm: u16,
        /// Range status 0 (valid) on the real sensor.
        pub valid: bool,
    }
}

io_struct! {
    /// Sensor node inputs.
    pub struct SensorInputs {
        /// A new IMU sample became available this step (FIFO watermark).
        pub imu: Option<ImuSample>,
        /// New ToF results this step (each sensor ranges at ~50 Hz).
        pub tof_l: Option<TofReading>,
        pub tof_r: Option<TofReading>,
        /// Raw switch levels, true = pressed / wheel dropped (before debounce).
        pub bumper_l: bool,
        pub bumper_r: bool,
        pub wheel_drop_l: bool,
        pub wheel_drop_r: bool,
    }
}

io_struct! {
    /// Sensor node outputs: RGB status LED and buzzer.
    pub struct SensorOutputs {
        pub led_rgb: [u8; 3],
        /// Buzzer tone, Hz; 0 = silent.
        pub buzzer_hz: u16,
    }
}

// --------------------------------------------------------------- vacuum ----
io_struct! {
    /// Vacuum node inputs.
    pub struct VacuumInputs {
        /// Fan current-sense voltage, mV (A-V09 V/A).
        pub isense_mv: u16,
        /// Tach (FG) pulses, cumulative, wrapping. Stays 0 without a tach.
        pub tach_pulses: u32,
    }
}

io_struct! {
    /// Vacuum node outputs.
    pub struct VacuumOutputs {
        /// Fan driver PWM speed input, 0..1.
        pub fan_duty: f32,
        /// MOSFET feeding the fan driver board.
        pub fan_supply_en: bool,
        /// Floor light PWM, 0..1.
        pub light_duty: f32,
    }
}

// ---------------------------------------------------------------- power ----
io_struct! {
    /// Power node inputs.
    pub struct PowerInputs {
        /// INA226 bus voltage = pack voltage, mV.
        pub pack_mv: u16,
        /// INA226 shunt voltage, µV; + = charging (A-P07 shunt Ω).
        pub shunt_uv: i32,
        /// Pack temperature from the NTC, 0.1 °C. `None` = NTC open/shorted.
        pub pack_temp_dc: Option<i16>,
        /// BQ25792 VBUS power good (Qi receiver output present = docked).
        pub charger_power_good: bool,
        /// BQ25792 CHG_STAT: 0 not charging, 1 trickle, 2 pre-charge, 3 CC,
        /// 4 CV, 6 top-off, 7 done.
        pub charger_stat: u8,
        /// E-stop button pressed (NO contact closed).
        pub estop_pressed: bool,
        /// Motor relay coil energised (sense line).
        pub motor_relay_on: bool,
        pub wake_button: bool,
    }
}

io_struct! {
    /// Power node outputs.
    pub struct PowerOutputs {
        pub pi_rail_en: bool,
        pub nano_rail_en: bool,
        /// BQ25792 charge enable (CE / register).
        pub charge_en: bool,
        pub status_led: bool,
    }
}

// ----------------------------------------------------------------- wire ----

/// One node's inputs for a tick.
#[derive(Clone, Copy, Debug, PartialEq)]
#[cfg_attr(feature = "serde", derive(Serialize, Deserialize))]
pub enum Inputs {
    Drive(DriveInputs),
    Sensor(SensorInputs),
    Vacuum(VacuumInputs),
    Power(PowerInputs),
}

/// One node's outputs after a tick.
#[derive(Clone, Copy, Debug, PartialEq)]
#[cfg_attr(feature = "serde", derive(Serialize, Deserialize))]
pub enum Outputs {
    Drive(DriveOutputs),
    Sensor(SensorOutputs),
    Vacuum(VacuumOutputs),
    Power(PowerOutputs),
}

/// Plant -> node sim.
#[derive(Clone, Copy, Debug, PartialEq)]
#[cfg_attr(feature = "serde", derive(Serialize, Deserialize))]
pub enum ToNode {
    /// Advance the node to sim time `t_us` with these inputs.
    Tick { t_us: u64, inputs: Inputs },
}

/// Node sim -> plant.
#[derive(Clone, Copy, Debug, PartialEq)]
#[cfg_attr(feature = "serde", derive(Serialize, Deserialize))]
pub enum FromNode {
    /// First message on a connection.
    Hello { node_id: u8, schema_version: u16 },
    Outputs(Outputs),
}

/// Upper bound for one encoded message (postcard), for receive buffers.
pub const MAX_MSG_LEN: usize = 128;
