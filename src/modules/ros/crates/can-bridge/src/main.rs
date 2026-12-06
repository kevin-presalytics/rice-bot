//! N1 `can_bridge`: the Pi's only CAN user (ros2-architecture.md §4).
//!
//! **Bus → ROS** (decode with `ricebot-can`, convert to SI):
//! `WHEEL_ODOM` → `/odom` (integrated, no TF: the EKF owns odom→base),
//! `IMU_GYRO`+`IMU_ACCEL` → `/imu` (paired by `sample_seq`),
//! `BUMP_CLIFF` → `/bumpers` + `/cliff`, `BATTERY` → `/battery`,
//! `POWER_STATUS` → `/power/status`, `VACUUM_STATUS` → `/vacuum/status`,
//! `DRIVE_STATUS` → `/drive/status`, `ESTOP` → `/estop`,
//! `HEARTBEAT`/`BOOT_INFO` → `/diagnostics` (1 Hz).
//!
//! **ROS → bus**, re-sent at fixed rates so the nodes' watchdogs see a live
//! Pi: `/cmd_vel` → `DRIVE_CMD` 50 Hz (zero if `/cmd_vel` is older than
//! 200 ms), `/vacuum/cmd` → `VACUUM_CMD` 10 Hz, `/system/state` →
//! `SYSTEM_STATE` 10 Hz, `/indicator/cmd` → `INDICATOR_CMD` on change + 1 Hz,
//! `/power/cmd` → `POWER_CMD` on each message, and the Pi's own `HEARTBEAT`.
//!
//! Parameters: `can_iface` (default `$CAN_IFACE` or `vcan0`), `use_sim_time`.
use std::cell::RefCell;
use std::collections::HashMap;
use std::io::ErrorKind;
use std::rc::Rc;
use std::time::Duration;

use anyhow::{Context, Result};
use embedded_can::{Frame as _, Id, StandardId};
use futures::{StreamExt, executor::LocalPool, task::LocalSpawnExt};
use r2r::{Clock, QosProfile};
use r2r::{builtin_interfaces::msg::Time, std_msgs::msg::Header};
use r2r::{diagnostic_msgs::msg as diag, geometry_msgs::msg as geo, nav_msgs::msg::Odometry};
use r2r::{ricebot_msgs::msg as rb, sensor_msgs::msg as sensor};
use ricebot_can::{
    DriveCmd, Frame, Heartbeat, IndicatorCmd, IndicatorCmdBuzzer, IndicatorCmdLedColor,
    IndicatorCmdLedPattern, Message, NodeId, NodeState, PowerCmd, PowerCmdRequest, SeqCounter,
    SystemState, SystemStateMode, VacuumCmd, VacuumCmdRun, decode,
};
use ricebot_params::{drive, encoder, imu};
use socketcan::{CanFrame, CanSocket, Socket};

const CMD_VEL_TIMEOUT: Duration = Duration::from_millis(200);
const NODE_TIMEOUT: Duration = Duration::from_millis(300);
const G: f64 = 9.80665;

/// Everything the ROS callbacks write and the main loop reads.
#[derive(Default)]
struct Inbox {
    /// Latest /cmd_vel and when the main loop saw it (ROS time).
    cmd_vel: Option<(f64, f64, Duration)>,
    cmd_vel_pending: Option<(f64, f64)>,
    vacuum: Option<rb::VacuumCmd>,
    system: Option<rb::SystemState>,
    indicator: Option<rb::IndicatorCmd>,
    indicator_changed: bool,
    power_cmds: Vec<rb::PowerCmd>,
}

/// Wheel-odometry integrator (diff_drive_controller conventions).
#[derive(Default)]
struct OdomState {
    last: Option<(i32, i32, f64)>,
    x: f64,
    y: f64,
    th: f64,
}

#[derive(Default)]
struct NodeHealth {
    last_hb: Option<(Duration, Heartbeat)>,
    boot: Option<ricebot_can::BootInfo>,
}

/// ROS time (sim time under use_sim_time) as a Duration. All send rates and
/// timeouts run on it, so they stay right in sim time at any real-time factor
/// (the firmware sims time out on sim time); on the robot it is wall time.
fn ros_now(clock: &std::sync::Arc<std::sync::Mutex<Clock>>) -> Duration {
    clock.lock().unwrap().get_now().unwrap_or_default()
}

fn stamp(clock: &mut Clock) -> Time {
    Clock::to_builtin_time(&clock.get_now().unwrap_or_default())
}

fn header(t: &Time, frame: &str) -> Header {
    Header { stamp: t.clone(), frame_id: frame.into() }
}

fn secs(t: &Time) -> f64 {
    t.sec as f64 + t.nanosec as f64 * 1e-9
}

fn to_socketcan(f: &Frame) -> Option<CanFrame> {
    CanFrame::new(StandardId::new(f.id)?, f.payload())
}

fn main() -> Result<()> {
    let ctx = r2r::Context::create()?;
    let mut node = r2r::Node::create(ctx, "can_bridge", "")?;
    if node.get_parameter::<bool>("use_sim_time").unwrap_or(false) {
        node.get_time_source().enable_sim_time(&mut node)?;
    }
    let iface = node
        .get_parameter::<String>("can_iface")
        .ok()
        .or_else(|| std::env::var("CAN_IFACE").ok())
        .unwrap_or_else(|| "vcan0".into());
    let can = CanSocket::open(&iface).with_context(|| format!("opening {iface} (scripts/vcan-up.sh)"))?;
    can.set_nonblocking(true)?;
    r2r::log_info!(node.logger(), "can_bridge on {iface}");

    let qos = QosProfile::default();
    let sensor_qos = QosProfile::sensor_data();
    let p_odom = node.create_publisher::<Odometry>("/odom", qos.clone())?;
    let p_imu = node.create_publisher::<sensor::Imu>("/imu", sensor_qos.clone())?;
    let p_bump = node.create_publisher::<rb::Bumpers>("/bumpers", qos.clone())?;
    let p_cliff = node.create_publisher::<rb::Cliff>("/cliff", qos.clone())?;
    let p_batt = node.create_publisher::<sensor::BatteryState>("/battery", qos.clone())?;
    let p_power = node.create_publisher::<rb::PowerStatus>("/power/status", qos.clone())?;
    let p_vac = node.create_publisher::<rb::VacuumStatus>("/vacuum/status", qos.clone())?;
    let p_drive = node.create_publisher::<rb::DriveStatus>("/drive/status", qos.clone())?;
    let p_estop = node.create_publisher::<rb::Estop>("/estop", qos.clone())?;
    let p_diag = node.create_publisher::<diag::DiagnosticArray>("/diagnostics", qos.clone())?;

    let inbox = Rc::new(RefCell::new(Inbox::default()));
    let mut pool = LocalPool::new();
    let sp = pool.spawner();
    {
        let ib = inbox.clone();
        let s = node.subscribe::<geo::Twist>("/cmd_vel", qos.clone())?;
        sp.spawn_local(s.for_each(move |m| {
            ib.borrow_mut().cmd_vel_pending = Some((m.linear.x, m.angular.z));
            futures::future::ready(())
        }))?;
        let ib = inbox.clone();
        let s = node.subscribe::<rb::VacuumCmd>("/vacuum/cmd", qos.clone())?;
        sp.spawn_local(s.for_each(move |m| {
            ib.borrow_mut().vacuum = Some(m);
            futures::future::ready(())
        }))?;
        let ib = inbox.clone();
        let s = node.subscribe::<rb::SystemState>("/system/state", qos.clone())?;
        sp.spawn_local(s.for_each(move |m| {
            ib.borrow_mut().system = Some(m);
            futures::future::ready(())
        }))?;
        let ib = inbox.clone();
        let s = node.subscribe::<rb::IndicatorCmd>("/indicator/cmd", qos.clone())?;
        sp.spawn_local(s.for_each(move |m| {
            let mut b = ib.borrow_mut();
            b.indicator_changed = b.indicator.as_ref() != Some(&m);
            b.indicator = Some(m);
            futures::future::ready(())
        }))?;
        let ib = inbox.clone();
        let s = node.subscribe::<rb::PowerCmd>("/power/cmd", qos.clone())?;
        sp.spawn_local(s.for_each(move |m| {
            ib.borrow_mut().power_cmds.push(m);
            futures::future::ready(())
        }))?;
    }

    let clock = node.get_ros_clock();
    let track = drive::TRACK_M as f64;
    let m_per_count = 2.0 * std::f64::consts::PI * drive::WHEEL_RADIUS_M as f64 / encoder::COUNTS_PER_WHEEL_REV as f64;
    let max_mm_s = drive::MAX_SPEED_MPS as f64 * 1000.0;

    let mut odom = OdomState::default();
    let mut gyro: HashMap<u8, [i16; 3]> = HashMap::new();
    let mut health: HashMap<u8, NodeHealth> = HashMap::new();
    let mut estop_latched = false;
    let mut saw_disarm = false;
    let mut last_estop = rb::Estop::default();

    let (mut s_drive, mut s_vac, mut s_sys, mut s_ind, mut s_pwr) =
        (SeqCounter::new(), SeqCounter::new(), SeqCounter::new(), SeqCounter::new(), SeqCounter::new());
    let mut hb_seq = 0u8;
    let start = ros_now(&clock);
    let mut next = [start; 5]; // drive 50 Hz, vacuum/system/hb 10 Hz, indicator 1 Hz, diag 1 Hz
    let mut next_diag = start;
    let mut write_err = 0u64;

    loop {
        node.spin_once(Duration::from_millis(2));
        pool.run_until_stalled();
        let now = ros_now(&clock);
        {
            let mut ib = inbox.borrow_mut();
            if let Some((v, w)) = ib.cmd_vel_pending.take() {
                ib.cmd_vel = Some((v, w, now));
            }
        }

        // ---------------------------------------------------- bus -> ROS
        loop {
            let raw = match can.read_frame() {
                Ok(f) => f,
                Err(e) if e.kind() == ErrorKind::WouldBlock => break,
                Err(e) => return Err(e).context("CAN read"),
            };
            let Id::Standard(sid) = raw.id() else { continue };
            let Some(frame) = Frame::new(sid.as_raw(), raw.data()) else { continue };
            let Ok(msg) = decode(&frame) else { continue };
            let t = stamp(&mut clock.lock().unwrap());
            match msg {
                Message::WheelOdom(m) => {
                    let (tl, tr, ts) = (m.ticks_l(), m.ticks_r(), secs(&t));
                    if let Some((pl, pr, pt)) = odom.last {
                        let dl = tl.wrapping_sub(pl) as f64 * m_per_count;
                        let dr = tr.wrapping_sub(pr) as f64 * m_per_count;
                        let ds = (dl + dr) / 2.0;
                        let dth = (dr - dl) / track;
                        // Midpoint integration.
                        let mid = odom.th + dth / 2.0;
                        odom.x += ds * mid.cos();
                        odom.y += ds * mid.sin();
                        odom.th += dth;
                        let dt = ts - pt;
                        let (v, w) = if dt > 1e-4 { (ds / dt, dth / dt) } else { (0.0, 0.0) };
                        let mut o = Odometry { header: header(&t, "odom"), child_frame_id: "base_footprint".into(), ..Default::default() };
                        o.pose.pose.position.x = odom.x;
                        o.pose.pose.position.y = odom.y;
                        o.pose.pose.orientation.z = (odom.th / 2.0).sin();
                        o.pose.pose.orientation.w = (odom.th / 2.0).cos();
                        o.twist.twist.linear.x = v;
                        o.twist.twist.angular.z = w;
                        let mut pc = vec![0.0; 36];
                        let mut tc = vec![0.0; 36];
                        for (i, (p, tw)) in [(1e-3, 1e-3), (1e-3, 1e6), (1e6, 1e6), (1e6, 1e6), (1e6, 1e6), (1e-2, 4e-3)].iter().enumerate() {
                            pc[i * 7] = *p;
                            tc[i * 7] = *tw;
                        }
                        o.pose.covariance = pc;
                        o.twist.covariance = tc;
                        let _ = p_odom.publish(&o);
                    }
                    odom.last = Some((tl, tr, ts));
                }
                Message::ImuGyro(m) => {
                    gyro.clear();
                    gyro.insert(m.sample_seq(), [m.gx(), m.gy(), m.gz()]);
                }
                Message::ImuAccel(m) => {
                    if let Some(g) = gyro.remove(&m.sample_seq()) {
                        let rad = |c: i16| (c as f64 / imu::GYRO_LSB_PER_DPS as f64).to_radians();
                        let acc = |c: i16| c as f64 / imu::ACCEL_LSB_PER_G as f64 * G;
                        let mut msg = sensor::Imu { header: header(&t, "imu_link"), ..Default::default() };
                        msg.orientation_covariance = vec![-1.0, 0., 0., 0., 0., 0., 0., 0., 0.];
                        msg.angular_velocity = geo::Vector3 { x: rad(g[0]), y: rad(g[1]), z: rad(g[2]) };
                        msg.linear_acceleration = geo::Vector3 { x: acc(m.ax()), y: acc(m.ay()), z: acc(m.az()) };
                        let gv = (imu::GYRO_NOISE_STDDEV_RAD_S as f64).powi(2);
                        let av = (imu::ACCEL_NOISE_STDDEV_MPS2 as f64).powi(2);
                        msg.angular_velocity_covariance = vec![gv, 0., 0., 0., gv, 0., 0., 0., gv];
                        msg.linear_acceleration_covariance = vec![av, 0., 0., 0., av, 0., 0., 0., av];
                        let _ = p_imu.publish(&msg);
                    }
                }
                Message::BumpCliff(m) => {
                    let _ = p_bump.publish(&rb::Bumpers {
                        header: header(&t, "base_link"),
                        bumper_left: m.bumper_l(),
                        bumper_right: m.bumper_r(),
                        wheel_drop_left: m.wheel_drop_l(),
                        wheel_drop_right: m.wheel_drop_r(),
                    });
                    let _ = p_cliff.publish(&rb::Cliff {
                        header: header(&t, "base_link"),
                        left_distance: m.cliff_l_mm() as f32 / 1000.0,
                        right_distance: m.cliff_r_mm() as f32 / 1000.0,
                        cliff_left: m.cliff_l(),
                        cliff_right: m.cliff_r(),
                        tof_left_error: m.tof_l_err(),
                        tof_right_error: m.tof_r_err(),
                    });
                }
                Message::Battery(m) => {
                    let current = m.current_ma() as f32 / 1000.0;
                    let _ = p_batt.publish(&sensor::BatteryState {
                        header: header(&t, "base_link"),
                        voltage: m.voltage_mv() as f32 / 1000.0,
                        current,
                        temperature: if m.temp_valid() { m.pack_temp_c() as f32 } else { f32::NAN },
                        percentage: m.soc() / 100.0,
                        charge: f32::NAN,
                        capacity: f32::NAN,
                        design_capacity: ricebot_params::power::PACK_CAPACITY_AH,
                        power_supply_status: if current > 0.05 { 1 } else { 2 }, // CHARGING / DISCHARGING
                        power_supply_technology: 4, // LIFE (LiFePO4)
                        present: true,
                        location: "pack".into(),
                        ..Default::default()
                    });
                }
                Message::PowerStatus(m) => {
                    let _ = p_power.publish(&rb::PowerStatus {
                        header: header(&t, "base_link"),
                        charge_state: m.charge_state_raw_val(),
                        pi_rail: m.pi_en(),
                        nano_rail: m.nano_en(),
                        motor_relay_on: m.motor_relay_on(),
                        estop_pressed: m.estop_pressed(),
                        docked: m.docked(),
                        wifi_up: m.wifi_up(),
                        wake_reason: m.wake_reason_raw_val(),
                        pending_shutdown_s: m.pending_shutdown_s(),
                        charger_i2c_fault: m.charger_i2c_fault(),
                        monitor_i2c_fault: m.monitor_i2c_fault(),
                        ntc_open: m.ntc_open(),
                        over_temp: m.over_temp(),
                        under_voltage: m.under_voltage(),
                    });
                }
                Message::VacuumStatus(m) => {
                    let _ = p_vac.publish(&rb::VacuumStatus {
                        header: header(&t, "base_link"),
                        state: m.state_raw_val(),
                        current: m.current() as f32 / 1000.0,
                        rpm: m.rpm(),
                        fan_percent: m.fan_pct(),
                        cmd_seq_ack: m.cmd_seq_ack(),
                        overcurrent: m.overcurrent(),
                        jam: m.jam(),
                        no_tach: m.no_tach(),
                        cmd_timeout: m.cmd_timeout(),
                        estop_latched: m.estop_latched(),
                        not_armed: m.not_armed(),
                    });
                }
                Message::DriveStatus(m) => {
                    let _ = p_drive.publish(&rb::DriveStatus {
                        header: header(&t, "base_link"),
                        left_speed: m.meas_l_mm_s() as f32 / 1000.0,
                        right_speed: m.meas_r_mm_s() as f32 / 1000.0,
                        left_current: m.cur_l() as f32 / 1000.0,
                        right_current: m.cur_r() as f32 / 1000.0,
                        driver_left_fault: m.driver_l_fault(),
                        driver_right_fault: m.driver_r_fault(),
                        stall_left: m.stall_l(),
                        stall_right: m.stall_r(),
                        cmd_timeout: m.cmd_timeout(),
                        estop_latched: m.estop_latched(),
                        cliff_block: m.cliff_block(),
                        not_armed: m.not_armed(),
                    });
                }
                Message::Estop(m) => {
                    if m.active() != 0 {
                        estop_latched = true;
                        saw_disarm = false;
                    }
                    last_estop = rb::Estop {
                        header: header(&t, "base_link"),
                        active: m.active() != 0,
                        latched: estop_latched,
                        source: m.source(),
                        reason: m.reason_raw_val(),
                    };
                    let _ = p_estop.publish(&last_estop);
                }
                Message::Heartbeat { node, hb } => {
                    health.entry(node as u8).or_default().last_hb = Some((now, hb));
                }
                Message::BootInfo { node, info } => {
                    r2r::log_info!(
                        "can_bridge",
                        "{} node: fw {}.{}.{} ({:08x}), reset {:?}",
                        node.name(), info.fw_major, info.fw_minor, info.fw_patch, info.git_hash, info.reset_reason
                    );
                    health.entry(node as u8).or_default().boot = Some(info);
                }
                // Our own commands, echoed by other bridges (not by SocketCAN).
                _ => {}
            }
        }

        // ---------------------------------------------------- ROS -> bus
        let mut out: Vec<Frame> = Vec::new();
        let mut ib = inbox.borrow_mut();
        if now >= next[0] {
            next[0] = now.max(next[0]) + Duration::from_millis(20);
            let (v, w) = match ib.cmd_vel {
                Some((v, w, t)) if now.saturating_sub(t) <= CMD_VEL_TIMEOUT => (v, w),
                _ => (0.0, 0.0),
            };
            let l = ((v - w * track / 2.0) * 1000.0).clamp(-max_mm_s, max_mm_s);
            let r = ((v + w * track / 2.0) * 1000.0).clamp(-max_mm_s, max_mm_s);
            if let Ok(m) = DriveCmd::new(l.round() as i16, r.round() as i16, true, s_drive.next()) {
                out.push(Frame::from_msg(&m));
            }
        }
        if now >= next[1] {
            next[1] = now.max(next[1]) + Duration::from_millis(100);
            let v = ib.vacuum.clone().unwrap_or_default();
            let run = if v.run { VacuumCmdRun::On } else { VacuumCmdRun::Off };
            if let Ok(m) = VacuumCmd::new(run, v.fan_percent.min(100), v.light_percent.min(100), s_vac.next()) {
                out.push(Frame::from_msg(&m));
            }
            let s = ib.system.clone().unwrap_or_default();
            if estop_latched {
                if !s.armed {
                    saw_disarm = true;
                } else if saw_disarm {
                    estop_latched = false;
                    last_estop.latched = false;
                    let _ = p_estop.publish(&last_estop);
                }
            }
            let mode = mode_from(s.mode);
            if let Ok(m) = SystemState::new(mode, s.armed as u8, s.docking, s.toe_kick_approach, s_sys.next()) {
                out.push(Frame::from_msg(&m));
            }
            let hb = Heartbeat {
                state: NodeState::Ok,
                uptime_ms: now.saturating_sub(start).as_millis() as u32,
                tx_err: write_err.min(255) as u8,
                rx_err: 0,
                seq: hb_seq,
            };
            hb_seq = hb_seq.wrapping_add(1);
            out.push(hb.encode(NodeId::Pi));
        }
        if ib.indicator.is_some() && (ib.indicator_changed || now >= next[2]) {
            next[2] = now + Duration::from_secs(1);
            ib.indicator_changed = false;
            let i = ib.indicator.clone().unwrap();
            if let Ok(m) = IndicatorCmd::new(
                IndicatorCmdLedPattern::from_raw(i.led_pattern),
                IndicatorCmdLedColor::from_raw(i.led_color),
                IndicatorCmdBuzzer::from_raw(i.buzzer),
                s_ind.next(),
            ) {
                out.push(Frame::from_msg(&m));
            }
        }
        for p in ib.power_cmds.drain(..) {
            if let Ok(m) = PowerCmd::new(PowerCmdRequest::from_raw(p.request), p.wake_in_min, s_pwr.next()) {
                out.push(Frame::from_msg(&m));
            }
        }
        drop(ib);
        for f in out {
            if let Some(cf) = to_socketcan(&f) {
                if can.write_frame(&cf).is_err() {
                    write_err += 1;
                }
            }
        }

        // ---------------------------------------------------- diagnostics
        if now >= next_diag {
            next_diag = now + Duration::from_secs(1);
            let t = stamp(&mut clock.lock().unwrap());
            let mut arr = diag::DiagnosticArray { header: header(&t, ""), status: vec![] };
            for n in [NodeId::Drive, NodeId::Sensor, NodeId::Vacuum, NodeId::Power] {
                let h = health.get(&(n as u8));
                let (level, msg, mut values) = match h.and_then(|h| h.last_hb) {
                    None => (2u8, "no heartbeat".to_string(), vec![]),
                    Some((at, _)) if now.saturating_sub(at) > NODE_TIMEOUT => (2, format!("silent for {:.1} s", now.saturating_sub(at).as_secs_f32()), vec![]),
                    Some((_, hb)) => {
                        let lvl = match hb.state {
                            NodeState::Ok | NodeState::Standby => 0,
                            NodeState::Boot | NodeState::Degraded => 1,
                            NodeState::Fault => 2,
                        };
                        (lvl, format!("{:?}", hb.state), vec![
                            kv("uptime_s", format!("{:.1}", hb.uptime_ms as f64 / 1000.0)),
                            kv("tx_err", hb.tx_err.to_string()),
                            kv("rx_err", hb.rx_err.to_string()),
                        ])
                    }
                };
                if let Some(b) = h.and_then(|h| h.boot) {
                    values.push(kv("firmware", format!("{}.{}.{} ({:08x})", b.fw_major, b.fw_minor, b.fw_patch, b.git_hash)));
                    values.push(kv("reset_reason", format!("{:?}", b.reset_reason)));
                }
                arr.status.push(diag::DiagnosticStatus {
                    level,
                    name: format!("can/{}_node", n.name()),
                    message: msg,
                    hardware_id: format!("0x{:02x}", n as u8),
                    values,
                });
            }
            let _ = p_diag.publish(&arr);
        }
    }
}

fn kv(k: &str, v: String) -> diag::KeyValue {
    diag::KeyValue { key: k.into(), value: v }
}

fn mode_from(m: u8) -> SystemStateMode {
    match m {
        1 => SystemStateMode::Mapping,
        2 => SystemStateMode::Patrol,
        3 => SystemStateMode::SpotClean,
        4 => SystemStateMode::XReturn,
        5 => SystemStateMode::Docked,
        6 => SystemStateMode::Fault,
        _ => SystemStateMode::Idle,
    }
}

/// Raw-value constructors for the generated enums (they only have `From<Enum> for u8`).
trait FromRaw {
    fn from_raw(v: u8) -> Self;
}

macro_rules! from_raw {
    ($t:ty { $($v:literal => $e:ident),* $(,)? }) => {
        impl FromRaw for $t {
            fn from_raw(v: u8) -> Self {
                match v { $($v => <$t>::$e,)* x => <$t>::_Other(x) }
            }
        }
    };
}
from_raw!(IndicatorCmdLedPattern { 0 => Off, 1 => Solid, 2 => SlowBlink, 3 => FastBlink, 4 => Pulse });
from_raw!(IndicatorCmdLedColor { 0 => White, 1 => Green, 2 => Blue, 3 => Yellow, 4 => Red, 5 => Purple });
from_raw!(IndicatorCmdBuzzer { 0 => None, 1 => Chirp, 2 => DoubleChirp, 3 => Alarm, 4 => Error });
from_raw!(PowerCmdRequest { 0 => None, 1 => OkToPowerDown, 2 => CancelPowerDown, 3 => NanoRailOn, 4 => NanoRailOff, 5 => SetWake });
