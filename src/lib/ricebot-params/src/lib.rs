//! Hardware constants and assumptions for Rice-Bot.
//!
//! **Mirror of [`docs/hardware-assumptions.md`](../../../../docs/hardware-assumptions.md).**
//! Every constant has an assumption ID (`A-…`) and a [`Status`]. The firmware,
//! `can_bridge` and the sim plant all read these, so the simulation runs on
//! exactly the numbers the firmware assumes. When hardware arrives, measure,
//! update the value here **and** in the doc (and in `robot.yaml` if mirrored),
//! set the status to `Measured`, and run `cargo test` in `src/lib`: the
//! `doc_sync` test fails if the doc, this crate and `robot.yaml` disagree.
//!
//! Units are in the constant name (`_M`, `_MM`, `_A`, `_V`, `_HZ`, `_S`, ...).
#![no_std]

/// Where a value comes from, and so how much to trust it.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Status {
    /// Vendor datasheet or listing. Still bench-check where the doc says so.
    Datasheet,
    /// Read from the CAD model.
    Cad,
    /// Computed from other constants (the formula is in the doc).
    Derived,
    /// Our choice (a decision or a tunable). Change it freely; tune on hardware.
    Design,
    /// Engineering assumption with a stated basis. Must be measured.
    Assumed,
    /// Unknown; the value is a stand-in so code can run. Must be measured.
    Placeholder,
    /// Measured on the real hardware (the doc gives the date and method).
    Measured,
}

/// One registered constant, for the doc-sync test and for logging at startup.
#[derive(Debug, Clone, Copy)]
pub struct Param {
    pub id: &'static str,
    pub name: &'static str,
    pub status: Status,
    pub value: f64,
}

/// Defines the constants of one module plus its `ALL` registry.
macro_rules! params {
    ($( $(#[$m:meta])* $id:literal $status:ident $name:ident : $ty:ty = $val:expr ; )*) => {
        $( $(#[$m])* pub const $name: $ty = $val; )*
        /// Every constant in this module, for the doc-sync test.
        pub const ALL: &[crate::Param] = &[
            $( crate::Param { id: $id, name: stringify!($name), status: crate::Status::$status, value: $name as f64 }, )*
        ];
    };
}

/// Wheels and drive geometry.
pub mod drive {
    params! {
        /// Wheel radius. Wheel product not chosen yet.
        "A-W01" Assumed WHEEL_RADIUS_M: f32 = 0.034;
        /// Distance between the wheel contact centres (2 × 131.7 mm).
        "A-W02" Cad TRACK_M: f32 = 0.2634;
        /// Speed clamp in normal operation (HLD §9).
        "A-W03" Design MAX_SPEED_MPS: f32 = 0.3;
        /// Setpoint acceleration limit (firmware D4).
        "A-W04" Design MAX_ACCEL_MPS2: f32 = 0.5;
        /// Tyre/floor friction coefficient (sim only).
        "A-W05" Assumed WHEEL_MU: f32 = 1.0;
    }
}

/// JGB37-520 12 V 56:1 gear motor, values at the gearbox output shaft.
pub mod motor {
    params! {
        "A-M01" Datasheet RATED_VOLTAGE_V: f32 = 12.0;
        "A-M02" Datasheet GEAR_RATIO: f32 = 56.0;
        /// 178 rpm.
        "A-M03" Datasheet NO_LOAD_SPEED_RAD_S: f32 = 18.64;
        "A-M04" Datasheet NO_LOAD_CURRENT_A: f32 = 0.120;
        /// 10 kg·cm.
        "A-M05" Datasheet STALL_TORQUE_NM: f32 = 0.981;
        "A-M06" Datasheet STALL_CURRENT_A: f32 = 2.3;
        /// V / I_stall.
        "A-M07" Derived RESISTANCE_OHM: f32 = 5.217;
        /// T_stall / (I_stall − I_noload).
        "A-M08" Derived KT_NM_PER_A: f32 = 0.4498;
        /// (V − I_noload·R) / ω_noload.
        "A-M09" Derived KE_V_S_PER_RAD: f32 = 0.6102;
        /// Rotor inertia reflected to the output shaft (× gear ratio²). Not on the
        /// sheet: ~6.4e-7 kg·m² rotor (520-size can, solid-cylinder estimate) × 56².
        "A-M10" Placeholder ROTOR_INERTIA_KG_M2: f32 = 2.0e-3;
    }
}

/// Hall quadrature encoders on the motor shaft.
pub mod encoder {
    params! {
        /// Pulses per motor revolution per channel. Typical for JGB37-520 Hall encoders; not on the sheet.
        "A-E01" Assumed PPR: u32 = 11;
        /// PPR × 4 (quadrature) × gear ratio.
        "A-E02" Derived COUNTS_PER_WHEEL_REV: u32 = 2464;
    }
}

/// Pololu DRV8874 carrier and the drive node's control loop.
pub mod driver {
    params! {
        /// Inaudible PWM (firmware D5).
        "A-DR01" Design PWM_FREQ_HZ: u32 = 20_000;
        /// Duty cap so the motor sees ≤ 12 V at a 14.6 V full pack (A-M01 / A-P04).
        "A-DR02" Derived MAX_DUTY: f32 = 0.822;
        /// IPROPI output, volts per motor amp.
        "A-DR03" Assumed CURRENT_SENSE_V_PER_A: f32 = 1.12;
        /// Stall detection: current above this ...
        "A-DR04" Assumed STALL_CURRENT_A: f32 = 1.5;
        /// ... with low speed for this long (firmware D6).
        "A-DR05" Design STALL_TIME_S: f32 = 0.3;
        /// Wheel-speed PI gains, duty per (mm/s) and duty per mm. Tune in sim, then on the robot.
        "A-DR06" Placeholder SPEED_KP: f32 = 0.002;
        "A-DR07" Placeholder SPEED_KI: f32 = 0.02;
        /// Control-loop rate (firmware D3).
        "A-DR08" Design SPEED_LOOP_HZ: u32 = 1000;
    }
}

/// ICM-42688-P IMU on the sensor node.
pub mod imu {
    params! {
        "A-I01" Design GYRO_RANGE_DPS: f32 = 500.0;
        "A-I02" Design ACCEL_RANGE_G: f32 = 4.0;
        /// Sensitivity at ±500 °/s.
        "A-I03" Datasheet GYRO_LSB_PER_DPS: f32 = 65.5;
        /// Sensitivity at ±4 g.
        "A-I04" Datasheet ACCEL_LSB_PER_G: f32 = 8192.0;
        "A-I05" Design RATE_HZ: f32 = 100.0;
        /// 2.8 mdps/√Hz × √50 Hz.
        "A-I06" Derived GYRO_NOISE_STDDEV_RAD_S: f32 = 3.5e-4;
        /// 70 µg/√Hz × √50 Hz.
        "A-I07" Derived ACCEL_NOISE_STDDEV_MPS2: f32 = 4.9e-3;
        "A-I08" Cad MOUNT_X_M: f32 = 0.0;
        "A-I09" Cad MOUNT_Z_M: f32 = 0.074;
    }
}

/// VL53L4CD cliff ToF sensors (×2, front corners).
pub mod cliff {
    params! {
        /// Sensor-to-floor distance on a flat floor (CAD: ToF at Z 15–18).
        "A-C01" Cad FLOOR_DISTANCE_MM: u16 = 16;
        /// Report a cliff above this distance (floor + 20 mm).
        "A-C02" Assumed THRESHOLD_MM: u16 = 36;
        "A-C03" Assumed HYSTERESIS_MM: u16 = 5;
        /// Consecutive samples over the threshold before reporting (firmware S4).
        "A-C04" Design CONSECUTIVE_SAMPLES: u8 = 2;
        "A-C05" Design RATE_HZ: f32 = 50.0;
        /// Ranging noise used by the sim model.
        "A-C06" Placeholder NOISE_STDDEV_MM: f32 = 3.0;
        /// Mount position (CAD layout-notes: (33, ±156) mm).
        "A-C07" Cad MOUNT_X_M: f32 = 0.033;
        "A-C08" Cad MOUNT_Y_M: f32 = 0.156;
    }
}

/// Bumper and wheel-drop microswitches.
pub mod switches {
    params! {
        "A-B01" Design DEBOUNCE_MS: u32 = 5;
        /// Floating-bumper travel from rest to the hard stop (bumper not designed yet).
        "A-B02" Placeholder BUMPER_TRAVEL_M: f32 = 0.004;
        /// Travel at which a bumper microswitch closes (typical lever microswitch pre-travel).
        "A-B03" Placeholder BUMPER_ACTUATION_M: f32 = 0.0015;
        /// Return-spring rate per bumper half (≈0.5 N at the switch point incl. preload).
        "A-B04" Placeholder BUMPER_SPRING_N_PER_M: f32 = 300.0;
    }
}

/// WS7040-12V blower, its driver board, and the floor light.
pub mod vacuum {
    params! {
        /// PWM frequency the driver board's speed input expects. Not in the listing.
        "A-V01" Placeholder FAN_PWM_FREQ_HZ: u32 = 1_000;
        "A-V02" Datasheet FAN_MAX_CURRENT_A: f32 = 4.8;
        /// Full-speed electrical power (58 W per the listing).
        "A-V03" Datasheet FAN_FULL_POWER_W: f32 = 58.0;
        /// Jam/clog band: running current at the default speed should stay between these.
        "A-V04" Placeholder RUN_CURRENT_MIN_A: f32 = 0.5;
        /// Above normal full-speed running at a low pack (58 W / 12.0 V ≈ 4.9 A),
        /// at the breaker's trip point so the firmware JAM acts first (owner, 2026-12-05).
        "A-V05" Design RUN_CURRENT_MAX_A: f32 = 5.0;
        /// Out of band for this long → JAM (firmware V4).
        "A-V06" Design JAM_TIME_S: f32 = 0.5;
        /// Soft-start ramp 0 → target (firmware V1).
        "A-V07" Design SOFT_START_S: f32 = 1.0;
        /// Tach (FG) pulses per rev; 0 = the driver has no tach output.
        "A-V08" Placeholder TACH_PULSES_PER_REV: u32 = 0;
        /// Fan current sense, volts per amp. Part not chosen (INA180 or ACS724).
        "A-V09" Placeholder CURRENT_SENSE_V_PER_A: f32 = 0.4;
        /// Default fan speed while running.
        "A-V10" Design DEFAULT_FAN_PCT: u8 = 70;
        /// Fan speed first-order time constant (sim model).
        "A-V11" Assumed FAN_TIME_CONSTANT_S: f32 = 0.3;
        /// Width over which grains are picked up: 60 mm inlet + 5 mm each side.
        "A-V12" Assumed CAPTURE_WIDTH_M: f32 = 0.070;
        /// Minimum fan speed that lifts a grain of rice.
        "A-V13" Assumed PICKUP_MIN_FAN_PCT: u8 = 50;
        /// Nozzle inlet centre X (CAD design-brief nozzle_x).
        "A-V14" Cad NOZZLE_X_M: f32 = 0.020;
        /// Resettable breaker on the vacuum rail, trips above this (owner, 2026-12-05).
        "A-V15" Design FAN_BREAKER_TRIP_A: f32 = 5.0;
        /// Time over the trip current before it opens. Part not chosen: an eFuse
        /// trips in ms, a thermal blade breaker at ~115 % can take far longer.
        "A-V16" Placeholder FAN_BREAKER_TRIP_TIME_S: f32 = 1.0;
    }
}

/// 4S LiFePO4 pack, INA226 monitor and the power node.
pub mod power {
    params! {
        "A-P01" Assumed PACK_NOMINAL_V: f32 = 12.8;
        /// Pack not bought; ≥ 6 Ah is requirement P1.
        "A-P02" Assumed PACK_CAPACITY_AH: f32 = 6.0;
        "A-P03" Design CHARGE_V: f32 = 14.4;
        /// Highest pack voltage the motors can see (sets A-DR02).
        "A-P04" Datasheet PACK_FULL_V: f32 = 14.6;
        /// Treated as empty (2.5 V/cell). The BMS cut-off may differ.
        "A-P05" Assumed PACK_EMPTY_V: f32 = 10.0;
        "A-P06" Placeholder PACK_INTERNAL_RESISTANCE_OHM: f32 = 0.05;
        /// INA226 shunt; sized for the ≥ 15 A peak. Module not chosen.
        "A-P07" Placeholder SHUNT_OHM: f32 = 0.002;
        /// LOW flag → return to dock (B4 reserve).
        "A-P08" Design LOW_SOC_PCT: f32 = 25.0;
        "A-P09" Design CHARGE_TEMP_MIN_C: f32 = 0.0;
        "A-P10" Design CHARGE_TEMP_MAX_C: f32 = 45.0;
        /// After OK_TO_POWER_DOWN and the Pi heartbeat stopping (firmware P5).
        "A-P11" Design SHUTDOWN_DELAY_S: f32 = 10.0;
        /// Heartbeat lost without the handshake (crash).
        "A-P12" Design CRASH_SHUTDOWN_S: f32 = 120.0;
        "A-P13" Design STANDBY_BUDGET_W: f32 = 1.0;
        /// Typical always-on loads for the sim battery model (component-selection §9).
        "A-P14" Assumed PI_LOAD_W: f32 = 5.0;
        "A-P15" Assumed NANO_LOAD_W: f32 = 6.0;
        "A-P16" Assumed LIDAR_LOAD_W: f32 = 1.0;
        "A-P17" Assumed NODES_LOAD_W: f32 = 2.0;
        /// Power reaching the pack from the 15 W Qi pad through receiver + charger.
        "A-P18" Assumed CHARGE_POWER_W: f32 = 10.0;
        /// Charge current below which the charger reports DONE (CV taper end).
        "A-P19" Assumed TERMINATION_CURRENT_A: f32 = 0.15;
        /// Qi coil misalignment (robot axle vs the dock's charge position, x and y)
        /// at which the receiver still reports power-good.
        "A-P20" Placeholder DOCK_ALIGN_TOLERANCE_M: f32 = 0.04;
    }

    /// LFP open-circuit voltage per cell vs state of charge (0..1), typical
    /// LiFePO4 curve. ASSUMED until bench test HV-11 (listed in
    /// docs/hardware-assumptions.md §1, "LFP OCV curve").
    pub const OCV_PER_CELL: [(f32, f32); 9] = [
        (0.00, 2.50),
        (0.05, 3.00),
        (0.10, 3.20),
        (0.20, 3.25),
        (0.40, 3.29),
        (0.60, 3.31),
        (0.80, 3.33),
        (0.95, 3.40),
        (1.00, 3.60),
    ];
    pub const CELLS: u8 = 4;
}

/// Every module's registry, in doc order.
pub const MODULES: &[(&str, &[Param])] = &[
    ("drive", drive::ALL),
    ("motor", motor::ALL),
    ("encoder", encoder::ALL),
    ("driver", driver::ALL),
    ("imu", imu::ALL),
    ("cliff", cliff::ALL),
    ("switches", switches::ALL),
    ("vacuum", vacuum::ALL),
    ("power", power::ALL),
];

#[cfg(test)]
mod tests {
    use super::*;

    fn close(a: f64, b: f64, rel: f64) -> bool {
        (a - b).abs() <= rel * b.abs().max(1e-12)
    }

    /// Derived values must follow from their inputs (rounded as in the doc).
    #[test]
    fn derived_values_are_consistent() {
        assert_eq!(encoder::COUNTS_PER_WHEEL_REV, encoder::PPR * 4 * motor::GEAR_RATIO as u32);
        let r = motor::RATED_VOLTAGE_V / motor::STALL_CURRENT_A;
        assert!(close(motor::RESISTANCE_OHM as f64, r as f64, 1e-3));
        let kt = motor::STALL_TORQUE_NM / (motor::STALL_CURRENT_A - motor::NO_LOAD_CURRENT_A);
        assert!(close(motor::KT_NM_PER_A as f64, kt as f64, 1e-3));
        let ke = (motor::RATED_VOLTAGE_V - motor::NO_LOAD_CURRENT_A * motor::RESISTANCE_OHM)
            / motor::NO_LOAD_SPEED_RAD_S;
        assert!(close(motor::KE_V_S_PER_RAD as f64, ke as f64, 1e-3));
        let duty = motor::RATED_VOLTAGE_V / power::PACK_FULL_V;
        assert!(close(driver::MAX_DUTY as f64, duty as f64, 1e-3));
        assert!(cliff::THRESHOLD_MM > cliff::FLOOR_DISTANCE_MM + cliff::HYSTERESIS_MM);
    }

    #[test]
    fn ids_are_unique() {
        let all = MODULES.iter().flat_map(|(_, p)| p.iter());
        for (i, a) in all.clone().enumerate() {
            for b in all.clone().skip(i + 1) {
                assert_ne!(a.id, b.id, "duplicate assumption ID");
            }
        }
    }
}
