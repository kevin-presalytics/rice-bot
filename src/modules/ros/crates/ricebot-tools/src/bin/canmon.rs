//! canmon — print every frame on a SocketCAN interface, decoded with ricebot-can.
//!
//!     canmon [IFACE]        (default: $CAN_IFACE or vcan0)
use anyhow::Context;
use embedded_can::{Frame as _, Id};
use ricebot_can::{Frame, Message, decode};
use socketcan::{CanSocket, Socket};

fn main() -> anyhow::Result<()> {
    let iface = std::env::args()
        .nth(1)
        .or_else(|| std::env::var("CAN_IFACE").ok())
        .unwrap_or_else(|| "vcan0".into());
    let sock = CanSocket::open(&iface).with_context(|| format!("opening {iface}"))?;
    eprintln!("canmon: listening on {iface}");

    loop {
        let raw = sock.read_frame()?;
        let Id::Standard(sid) = raw.id() else {
            println!("(extended id, ignored)");
            continue;
        };
        let Some(frame) = Frame::new(sid.as_raw(), raw.data()) else { continue };
        match decode(&frame) {
            Ok(m) => println!("{:03X}  {:<13} {}", frame.id, m.name(), describe(&m)),
            Err(e) => println!("{:03X}  {:02X?}  ({e:?})", frame.id, frame.payload()),
        }
    }
}

/// One line of decoded signals per message (units as on the wire).
fn describe(m: &Message) -> String {
    let b = |v: bool, s: &'static str| if v { s } else { "" };
    match m {
        Message::Estop(m) => format!("source={} reason={:?} active={} seq={}", m.source(), m.reason(), m.active(), m.seq()),
        Message::SystemState(m) => format!(
            "mode={:?} armed={} docking={} toe_kick={} seq={}",
            m.mode(), m.armed(), m.docking(), m.toe_kick_approach(), m.seq()
        ),
        Message::DriveCmd(m) => format!(
            "L={} R={} mm/s brake0={} seq={}",
            m.left_mm_s(), m.right_mm_s(), m.brake_on_zero(), m.seq()
        ),
        Message::VacuumCmd(m) => format!("run={:?} fan={}% light={}% seq={}", m.run(), m.fan_pct(), m.light_pct(), m.seq()),
        Message::PowerCmd(m) => format!("request={:?} wake_in={} min seq={}", m.request(), m.wake_in_min(), m.seq()),
        Message::IndicatorCmd(m) => format!(
            "led={:?}/{:?} buzzer={:?} seq={}",
            m.led_pattern(), m.led_color(), m.buzzer(), m.seq()
        ),
        Message::WheelOdom(m) => format!("ticks L={} R={}", m.ticks_l(), m.ticks_r()),
        Message::DriveStatus(m) => format!(
            "L={} R={} mm/s I={}/{} mA faults=[{}{}{}{}{}{}{}{}] seq={}",
            m.meas_l_mm_s(), m.meas_r_mm_s(), m.cur_l(), m.cur_r(),
            b(m.driver_l_fault(), " DRV_L"), b(m.driver_r_fault(), " DRV_R"),
            b(m.stall_l(), " STALL_L"), b(m.stall_r(), " STALL_R"),
            b(m.cmd_timeout(), " CMD_TIMEOUT"), b(m.estop_latched(), " ESTOP"),
            b(m.cliff_block(), " CLIFF"), b(m.not_armed(), " NOT_ARMED"), m.seq()
        ),
        Message::ImuGyro(m) => format!(
            "g=({}, {}, {}) LSB sample={} sat={} ovr={}",
            m.gx(), m.gy(), m.gz(), m.sample_seq(), m.saturated(), m.fifo_overrun()
        ),
        Message::ImuAccel(m) => format!(
            "a=({}, {}, {}) LSB sample={} temp={}°C",
            m.ax(), m.ay(), m.az(), m.sample_seq(), m.temp_c()
        ),
        Message::BumpCliff(m) => format!(
            "[{}{}{}{}{}{}{}{}] floor L={} R={} mm seq={}",
            b(m.bumper_l(), " BUMP_L"), b(m.bumper_r(), " BUMP_R"),
            b(m.wheel_drop_l(), " DROP_L"), b(m.wheel_drop_r(), " DROP_R"),
            b(m.cliff_l(), " CLIFF_L"), b(m.cliff_r(), " CLIFF_R"),
            b(m.tof_l_err(), " TOF_L_ERR"), b(m.tof_r_err(), " TOF_R_ERR"),
            m.cliff_l_mm(), m.cliff_r_mm(), m.seq()
        ),
        Message::Battery(m) => format!(
            "{} mV {} mA soc={}% {}°C [{}{}{}] seq={}",
            m.voltage_mv(), m.current_ma(), m.soc(), m.pack_temp_c(),
            b(m.soc_valid(), " SOC_VALID"), b(m.temp_valid(), " TEMP_VALID"), b(m.low(), " LOW"), m.seq()
        ),
        Message::VacuumStatus(m) => format!(
            "state={:?} {} mA {} rpm fan={}% ack={} faults=[{}{}{}{}{}{}] seq={}",
            m.state(), m.current(), m.rpm(), m.fan_pct(), m.cmd_seq_ack(),
            b(m.overcurrent(), " OVERCURRENT"), b(m.jam(), " JAM"), b(m.no_tach(), " NO_TACH"),
            b(m.cmd_timeout(), " CMD_TIMEOUT"), b(m.estop_latched(), " ESTOP"), b(m.not_armed(), " NOT_ARMED"), m.seq()
        ),
        Message::PowerStatus(m) => format!(
            "charge={:?} rails=[{}{}{}{}{}{}] wake={:?} shutdown_in={}s faults=[{}{}{}{}{}] seq={}",
            m.charge_state(),
            b(m.pi_en(), " PI"), b(m.nano_en(), " NANO"), b(m.motor_relay_on(), " MOTOR_RELAY"),
            b(m.estop_pressed(), " ESTOP"), b(m.docked(), " DOCKED"), b(m.wifi_up(), " WIFI"),
            m.wake_reason(), m.pending_shutdown_s(),
            b(m.charger_i2c_fault(), " CHARGER_I2C"), b(m.monitor_i2c_fault(), " MONITOR_I2C"),
            b(m.ntc_open(), " NTC_OPEN"), b(m.over_temp(), " OVER_TEMP"), b(m.under_voltage(), " UNDER_V"), m.seq()
        ),
        Message::Heartbeat { node, hb } => format!(
            "{:<6} state={:?} uptime={:.1}s seq={} err(tx/rx)={}/{}",
            node.name(), hb.state, hb.uptime_ms as f64 / 1000.0, hb.seq, hb.tx_err, hb.rx_err
        ),
        Message::BootInfo { node, info } => format!(
            "{:<6} fw {}.{}.{} ({:08x}) reset={:?}",
            node.name(), info.fw_major, info.fw_minor, info.fw_patch, info.git_hash, info.reset_reason
        ),
    }
}
