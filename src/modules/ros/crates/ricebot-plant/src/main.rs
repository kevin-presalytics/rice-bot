//! `ricebot_plant`: the simulated hardware of the four ESP32 nodes
//! (ADR 0006, as amended by ADR 0007).
//!
//! **Timing.** Gazebo free-runs with a 1 ms physics step and publishes
//! `/joint_states` every step. Each `/joint_states` message is one plant
//! **tick** at its sim-time stamp: the plant builds every node's inputs, sends
//! them over the node's Unix socket, runs the node firmware one step (in the
//! node container), takes the outputs back, steps its models, and publishes
//! the wheel torques. Firmware and plant are lockstepped on sim time; Gazebo
//! runs ahead by the ROS round trip (about one step), see ADR 0007 §3.
//!
//! **Gazebo in:** `/joint_states` (wheel angle + speed, bumper travel), `/sim/imu`, `/sim/cliff_l|r` (1-ray lidars),
//! `/sim/ground_truth` (robot pose: dock contacts and rice pickup).
//! **Gazebo out:** `/sim/wheel_left|right/cmd_force` (joint torque, N·m).
//! **Fault injection:** `/sim/inject/estop`, `/sim/inject/wake_button`,
//! `/sim/inject/clog`, `/sim/inject/jam`, `/sim/inject/ntc_open` (std_msgs/Bool).
//! **Telemetry:** `/sim/battery`, `/sim/rice_collected`, `/sim/fan_speed`,
//! `/sim/motor_current`, `/sim/indicator`, `/sim/rtf`.
mod models;
mod wire;

use std::cell::RefCell;
use std::collections::VecDeque;
use std::f64::consts::PI;
use std::path::PathBuf;
use std::rc::Rc;
use std::time::{Duration, Instant};

use anyhow::{Context, Result};
use futures::{Stream, StreamExt, executor::LocalPool, task::LocalSpawnExt};
use models::{Battery, Bridge, Fan, Motor, Rng};
use r2r::{QosProfile, nav_msgs::msg::Odometry};
use r2r::{sensor_msgs::msg as sensor, std_msgs::msg as std_msg};
use ricebot_params::{cliff, driver, encoder, imu, power as pw, switches, vacuum as vac};
use ricebot_sim_wire::*;
use wire::NodeLink;

/// Latest values from Gazebo and the injection topics.
#[derive(Default)]
struct World {
    /// (stamp, wheel angle L/R, wheel speed L/R, bumper travel L/R)
    joints: VecDeque<(u64, [f64; 2], [f64; 2], [f64; 2])>,
    imu: Option<sensor::Imu>,
    /// Stamp of the latest /scan that reached the ROS side (µs); 0 = none yet.
    scan_us: u64,
    cliff_l: Option<f32>,
    cliff_r: Option<f32>,
    /// x, y, yaw in the world frame.
    pose: Option<(f64, f64, f64)>,
    estop: bool,
    wake: bool,
    clog: bool,
    jam: bool,
    ntc_open: bool,
}

/// A grain of rice from the world file.
struct Grain {
    name: String,
    x: f64,
    y: f64,
    taken: bool,
    /// In the capture box now: one pickup draw per pass, not one per tick.
    inside: bool,
}

/// Rice grains: `<model name='rice_NNN'>…<pose>x y z …` in the generated SDF.
fn load_rice(sdf: &str) -> Vec<Grain> {
    let mut out = Vec::new();
    for chunk in sdf.split("<model name='").skip(1) {
        let Some(name) = chunk.split('\'').next() else { continue };
        if !name.starts_with("rice_") {
            continue;
        }
        let Some(pose) = chunk.split("<pose>").nth(1).and_then(|p| p.split("</pose>").next()) else { continue };
        let v: Vec<f64> = pose.split_whitespace().filter_map(|s| s.parse().ok()).collect();
        if v.len() >= 2 {
            out.push(Grain { name: name.to_string(), x: v[0], y: v[1], taken: false, inside: false });
        }
    }
    out
}

fn stamp_us(h: &std_msg::Header) -> u64 {
    h.stamp.sec as u64 * 1_000_000 + h.stamp.nanosec as u64 / 1000
}

fn spawn_sub<T, F>(sp: &futures::executor::LocalSpawner, s: impl Stream<Item = T> + Unpin + 'static, mut f: F) -> Result<()>
where
    T: 'static,
    F: FnMut(T) + 'static,
{
    sp.spawn_local(s.for_each(move |m| {
        f(m);
        futures::future::ready(())
    }))?;
    Ok(())
}

fn param<T>(node: &r2r::Node, name: &str) -> Option<T>
where
    r2r::ParameterValue: TryInto<T, Error = r2r::WrongParameterType>,
{
    node.get_parameter::<T>(name).ok()
}

fn main() -> Result<()> {
    let ctx = r2r::Context::create()?;
    let mut node = r2r::Node::create(ctx, "ricebot_plant", "")?;
    let log = "ricebot_plant";

    let wire_dir = PathBuf::from(
        param::<String>(&node, "sim_wire_dir")
            .or_else(|| std::env::var("SIM_WIRE_DIR").ok())
            .unwrap_or_else(|| DEFAULT_DIR.into()),
    );
    let world_sdf = param::<String>(&node, "world_sdf").unwrap_or_default();
    let world_name = param::<String>(&node, "world_name").unwrap_or_else(|| "kitchen".into());
    let dock_x = param::<f64>(&node, "dock_x").unwrap_or(-1.825);
    let dock_y = param::<f64>(&node, "dock_y").unwrap_or(-1.0);
    let dock_tol = param::<f64>(&node, "dock_tolerance").unwrap_or(pw::DOCK_ALIGN_TOLERANCE_M as f64);
    let soc0 = param::<f64>(&node, "battery_soc").unwrap_or(0.8);
    // ADR 0010 §5: chance that a grain under the nozzle is lifted, drawn once per pass. 1 = always (old behaviour).
    let pickup_p = param::<f64>(&node, "pickup_probability").unwrap_or(1.0).clamp(0.0, 1.0);
    let rice_seed = param::<i64>(&node, "rice_seed").unwrap_or(7) as u64;

    let mut rice = if world_sdf.is_empty() {
        vec![]
    } else {
        load_rice(&std::fs::read_to_string(&world_sdf).with_context(|| format!("reading {world_sdf}"))?)
    };
    r2r::log_info!(log, "{} rice grains in {}; node sockets in {}", rice.len(), world_sdf, wire_dir.display());

    let mut links = vec![
        NodeLink::listen(&wire_dir, 0x02, "drive")?,
        NodeLink::listen(&wire_dir, 0x03, "sensor")?,
        NodeLink::listen(&wire_dir, 0x04, "vacuum")?,
        NodeLink::listen(&wire_dir, 0x05, "power")?,
    ];

    // ---------------------------------------------------------------- ROS
    let world = Rc::new(RefCell::new(World::default()));
    let mut pool = LocalPool::new();
    let sp = pool.spawner();
    let qos = QosProfile::default();
    let sq = QosProfile::sensor_data();
    {
        let w = world.clone();
        let s = node.subscribe::<sensor::JointState>("/joint_states", qos.clone().keep_last(1000))?;
        spawn_sub(&sp, s, move |m| {
            let idx = |n: &str| m.name.iter().position(|x| x == n);
            if let (Some(l), Some(r)) = (idx("left_wheel_joint"), idx("right_wheel_joint")) {
                let pos = [m.position[l], m.position[r]];
                let vel = [m.velocity.get(l).copied().unwrap_or(0.0), m.velocity.get(r).copied().unwrap_or(0.0)];
                // Bumper halves: prismatic, 0 at rest, negative when pushed in.
                let travel = |n: &str| idx(n).map_or(0.0, |i| -m.position[i]);
                let bump = [travel("bumper_left_joint"), travel("bumper_right_joint")];
                w.borrow_mut().joints.push_back((stamp_us(&m.header), pos, vel, bump));
            }
        })?;
        let w = world.clone();
        spawn_sub(&sp, node.subscribe::<sensor::LaserScan>("/scan", sq.clone())?, move |m: sensor::LaserScan| {
            let s = stamp_us(&m.header);
            let mut w = w.borrow_mut();
            w.scan_us = w.scan_us.max(s);
        })?;
        let w = world.clone();
        spawn_sub(&sp, node.subscribe::<sensor::Imu>("/sim/imu", sq.clone())?, move |m| w.borrow_mut().imu = Some(m))?;
        for (topic, left) in [("/sim/cliff_l", true), ("/sim/cliff_r", false)] {
            let w = world.clone();
            spawn_sub(&sp, node.subscribe::<sensor::LaserScan>(topic, sq.clone())?, move |m: sensor::LaserScan| {
                let r = m.ranges.first().copied().filter(|r| r.is_finite());
                let mut w = w.borrow_mut();
                if left { w.cliff_l = r } else { w.cliff_r = r }
            })?;
        }
        let w = world.clone();
        spawn_sub(&sp, node.subscribe::<Odometry>("/sim/ground_truth", qos.clone())?, move |m: Odometry| {
            let q = &m.pose.pose.orientation;
            let yaw = (2.0 * (q.w * q.z + q.x * q.y)).atan2(1.0 - 2.0 * (q.y * q.y + q.z * q.z));
            w.borrow_mut().pose = Some((m.pose.pose.position.x, m.pose.pose.position.y, yaw));
        })?;
        for name in ["estop", "wake_button", "clog", "jam", "ntc_open"] {
            let w = world.clone();
            let s = node.subscribe::<std_msg::Bool>(&format!("/sim/inject/{name}"), qos.clone())?;
            spawn_sub(&sp, s, move |m: std_msg::Bool| {
                let mut w = w.borrow_mut();
                match name {
                    "estop" => w.estop = m.data,
                    "wake_button" => w.wake = m.data,
                    "clog" => w.clog = m.data,
                    "jam" => w.jam = m.data,
                    _ => w.ntc_open = m.data,
                }
                r2r::log_warn!("ricebot_plant", "inject {name} = {}", m.data);
            })?;
        }
    }
    let p_tl = node.create_publisher::<std_msg::Float64>("/sim/wheel_left/cmd_force", qos.clone())?;
    let p_tr = node.create_publisher::<std_msg::Float64>("/sim/wheel_right/cmd_force", qos.clone())?;
    let p_batt = node.create_publisher::<sensor::BatteryState>("/sim/battery", qos.clone())?;
    let p_rice = node.create_publisher::<std_msg::Int32>("/sim/rice_collected", qos.clone())?;
    // One message per grain picked up, for the sim detector (it must stop seeing taken grains).
    let p_taken = node.create_publisher::<std_msg::String>("/sim/rice_taken", QosProfile::default().reliable().transient_local().keep_last(500))?;
    let p_fan = node.create_publisher::<std_msg::Float64>("/sim/fan_speed", qos.clone())?;
    let p_cur = node.create_publisher::<r2r::geometry_msgs::msg::Vector3>("/sim/motor_current", qos.clone())?;
    let p_led = node.create_publisher::<std_msg::ColorRGBA>("/sim/indicator", qos.clone())?;
    let p_rtf = node.create_publisher::<std_msg::Float64>("/sim/rtf", qos.clone())?;

    // Bounded lockstep (ADR 0007 §3): Gazebo starts paused; the plant keeps
    // asking it to run to (latest tick + horizon) and pause there. A stall
    // anywhere on the ROS side (bridge, plant, node sims) stops the world
    // within `horizon` of sim time instead of letting Gazebo drive on with the
    // last wheel torque. 0 = free-run (Gazebo started with -r).
    let horizon_us = (param::<i64>(&node, "lockstep_horizon_ms").unwrap_or(20).max(0) as u64) * 1000;
    let wait_for_nodes = param::<bool>(&node, "wait_for_nodes").unwrap_or(true);
    // Gazebo may also not run more than this far past the latest lidar scan
    // that reached ROS. The lidar goes through a different bridge than the
    // joint states; when it stalled (every ~25 s) Gazebo kept running while
    // Nav2 repeated its last command on stale data, and the robot drove 0.7 m
    // into the kick plate (ADR 0007 §15). 0 = don't gate on the lidar.
    let sensor_lag_us = (param::<i64>(&node, "lockstep_sensor_lag_ms").unwrap_or(500).max(0) as u64) * 1000;
    let control = node.create_client::<r2r::ros_gz_interfaces::srv::ControlWorld::Service>(
        &format!("/world/{world_name}/control"),
        QosProfile::services_default(),
    )?;
    let run_to = |t_us: u64| {
        let mut req = r2r::ros_gz_interfaces::srv::ControlWorld::Request::default();
        req.world_control.run_to_sim_time.sec = (t_us / 1_000_000) as i32;
        req.world_control.run_to_sim_time.nanosec = ((t_us % 1_000_000) * 1000) as u32;
        if let Ok(f) = control.request(&req) {
            let _ = sp.spawn_local(async move {
                let _ = f.await;
            });
        }
    };
    let sensors_ok = |t_us: u64, scan_us: u64| sensor_lag_us == 0 || scan_us == 0 || t_us <= scan_us + sensor_lag_us;
    let mut requested_us = 0u64;
    let mut next_kick = Instant::now();
    let mut kicked_at: Option<u64> = Some(u64::MAX); // forces the first kick
    if horizon_us > 0 {
        r2r::log_info!(log, "lockstep: Gazebo runs at most {} ms ahead of the plant", horizon_us / 1000);
    }

    // ---------------------------------------------------------------- state
    let counts_per_rad = encoder::COUNTS_PER_WHEEL_REV as f64 / (2.0 * PI);
    let mut motors = [Motor::default(); 2];
    let mut fan = Fan::default();
    // Fan-branch breaker CB1 (A-V15/A-V16): opens after the fan has drawn more
    // than the trip current for the trip time; resets when FAN_EN drops.
    let mut breaker = (false, 0.0f64); // (open, seconds over the trip current)
    let mut batt = Battery::new(soc0);
    let mut rng = Rng::new(42);
    let mut pickup_rng = Rng::new(rice_seed.wrapping_mul(0x9E37_79B9_7F4A_7C15));
    let mut missed = 0i32;
    let mut outs = (DriveOutputs::default(), SensorOutputs::default(), VacuumOutputs::default(), PowerOutputs {
        pi_rail_en: true,
        nano_rail_en: true,
        charge_en: true,
        status_led: true,
    });
    let mut last_t: Option<u64> = None;
    let mut last_imu_stamp = 0u64;
    let mut next_tof_us = 0u64;
    let mut next_pub_us = 0u64;
    let mut collected = 0i32;
    let mut stats = (Instant::now(), 0u64, 0u64); // wall, ticks, sim_us at window start
    let mut first_sim_us = None;

    r2r::log_info!(log, "waiting for /joint_states from Gazebo");
    loop {
        node.spin_once(Duration::from_millis(1));
        pool.run_until_stalled();
        for l in links.iter_mut() {
            if let Some(m) = l.poll_accept() {
                r2r::log_info!(log, "{m}");
            }
        }
        // Start (or restart) the world once the node sims are attached.
        let all_nodes = links.iter().all(|l| l.connected());
        // Re-send whenever no tick has arrived since the last kick: a request
        // sent before the bridge's service was matched is simply lost.
        if horizon_us > 0 && (all_nodes || !wait_for_nodes) && Instant::now() >= next_kick {
            if last_t == kicked_at && sensors_ok(last_t.unwrap_or(0), world.borrow().scan_us) {
                requested_us = last_t.unwrap_or(0) + horizon_us;
                run_to(requested_us);
            }
            kicked_at = last_t;
            next_kick = Instant::now() + Duration::from_millis(500);
        }

        // Gazebo is paused at `requested_us` while the lidar catches up: resume
        // as soon as a scan brings the gate open again.
        if let Some(lt) = last_t {
            if horizon_us > 0 && lt + horizon_us / 2 >= requested_us && sensors_ok(lt, world.borrow().scan_us)
                && (links.iter().all(|l| l.connected()) || !wait_for_nodes)
            {
                requested_us = lt + horizon_us;
                run_to(requested_us);
            }
        }

        loop {
            let Some((t_us, pos, vel, bump)) = world.borrow_mut().joints.pop_front() else { break };
            if last_t.is_some_and(|lt| t_us <= lt) {
                continue; // duplicate / out of order
            }
            let dt = last_t.map_or(0.001, |lt| ((t_us - lt) as f64 * 1e-6).min(0.02));
            last_t = Some(t_us);
            first_sim_us.get_or_insert(t_us);
            if horizon_us > 0 && t_us + horizon_us / 2 >= requested_us && sensors_ok(t_us, world.borrow().scan_us)
                && (links.iter().all(|l| l.connected()) || !wait_for_nodes)
            {
                requested_us = t_us + horizon_us;
                run_to(requested_us);
            }
            let w = world.borrow_mut();

            // ------------------------------------------------ build inputs
            let vbat = batt.voltage;
            let ipropi_mv = |m: &Motor| ((m.current.abs() * driver::CURRENT_SENSE_V_PER_A as f64 * 1000.0).min(3300.0)) as u16;
            let drive_in = DriveInputs {
                pcnt_l: (pos[0] * counts_per_rad).floor() as i64 as i16,
                pcnt_r: (pos[1] * counts_per_rad).floor() as i64 as i16,
                isense_l_mv: ipropi_mv(&motors[0]),
                isense_r_mv: ipropi_mv(&motors[1]),
                fault_l: false,
                fault_r: false,
            };
            let imu_sample = w.imu.as_ref().filter(|m| stamp_us(&m.header) > last_imu_stamp).map(|m| {
                last_imu_stamp = stamp_us(&m.header);
                let g = |v: f64| (v.to_degrees() * imu::GYRO_LSB_PER_DPS as f64).round().clamp(-32768.0, 32767.0) as i16;
                let a = |v: f64| (v / 9.80665 * imu::ACCEL_LSB_PER_G as f64).round().clamp(-32768.0, 32767.0) as i16;
                let (av, la) = (&m.angular_velocity, &m.linear_acceleration);
                ImuSample { gyro: [g(av.x), g(av.y), g(av.z)], accel: [a(la.x), a(la.y), a(la.z)], temp_c: 30 }
            });
            let (tof_l, tof_r) = if t_us >= next_tof_us {
                next_tof_us = t_us + (1e6 / cliff::RATE_HZ as f64) as u64;
                let mut tof = |r: Option<f32>| {
                    Some(match r {
                        Some(r) => TofReading {
                            distance_mm: ((r as f64 * 1000.0 + rng.gauss(cliff::NOISE_STDDEV_MM as f64)).max(0.0)) as u16,
                            valid: true,
                        },
                        None => TofReading { distance_mm: 0, valid: false }, // no return: out of range
                    })
                };
                (tof(w.cliff_l), tof(w.cliff_r))
            } else {
                (None, None)
            };
            let sensor_in = SensorInputs {
                imu: imu_sample,
                tof_l,
                tof_r,
                // Microswitch closes at A-B03 of bumper travel.
                bumper_l: bump[0] >= switches::BUMPER_ACTUATION_M as f64,
                bumper_r: bump[1] >= switches::BUMPER_ACTUATION_M as f64,
                wheel_drop_l: false,
                wheel_drop_r: false,
            };
            let vac_in = VacuumInputs {
                isense_mv: ((fan.current * vac::CURRENT_SENSE_V_PER_A as f64 * 1000.0).min(3300.0)) as u16,
                tach_pulses: fan.tach_pulses,
            };
            let docked = w.pose.is_some_and(|(x, y, _)| (x - dock_x).abs() < dock_tol && (y - dock_y).abs() < dock_tol);
            let power_in = PowerInputs {
                pack_mv: (batt.voltage * 1000.0) as u16,
                shunt_uv: (batt.current * pw::SHUNT_OHM as f64 * 1e6) as i32,
                pack_temp_dc: if w.ntc_open { None } else { Some(250) },
                charger_power_good: docked,
                charger_stat: batt.charger_stat,
                estop_pressed: w.estop,
                motor_relay_on: !w.estop,
                wake_button: w.wake,
            };

            // ------------------------------------------------ run the nodes
            for l in links.iter_mut() {
                let inputs = match l.node_id {
                    0x02 => Inputs::Drive(drive_in),
                    0x03 => Inputs::Sensor(sensor_in),
                    0x04 => Inputs::Vacuum(vac_in),
                    _ => Inputs::Power(power_in),
                };
                match l.exchange(t_us, inputs) {
                    Some(Outputs::Drive(o)) => outs.0 = o,
                    Some(Outputs::Sensor(o)) => outs.1 = o,
                    Some(Outputs::Vacuum(o)) => outs.2 = o,
                    Some(Outputs::Power(o)) => outs.3 = o,
                    // Node absent: its hardware is unpowered / idle.
                    None => match l.node_id {
                        0x02 => outs.0 = DriveOutputs { sleep: true, ..Default::default() },
                        0x04 => outs.2 = VacuumOutputs::default(),
                        _ => {}
                    },
                }
            }

            // ------------------------------------------------ models
            let relay = !w.estop; // the e-stop cuts the motor rail in hardware
            let d = &outs.0;
            let bridge = |duty: f32, brake: bool| {
                if !relay || d.sleep {
                    Bridge::Coast
                } else if brake {
                    Bridge::Brake
                } else {
                    Bridge::Drive((duty as f64).clamp(-1.0, 1.0))
                }
            };
            motors[0].step(bridge(d.duty_l, d.brake_l), vel[0], vbat);
            motors[1].step(bridge(d.duty_r, d.brake_r), vel[1], vbat);
            let v = &outs.2;
            fan.step(v.fan_duty as f64, v.fan_supply_en && !breaker.0, vbat, w.clog, w.jam, dt);
            if !v.fan_supply_en {
                breaker = (false, 0.0);
            } else if fan.current > vac::FAN_BREAKER_TRIP_A as f64 {
                breaker.1 += dt;
                if !breaker.0 && breaker.1 > vac::FAN_BREAKER_TRIP_TIME_S as f64 {
                    breaker.0 = true;
                    r2r::log_warn!(log, "fan breaker tripped at {:.2} A", fan.current);
                }
            } else {
                breaker.1 = 0.0;
            }
            let p = &outs.3;
            let mut load_w = pw::NODES_LOAD_W as f64;
            if p.pi_rail_en {
                load_w += (pw::PI_LOAD_W + pw::LIDAR_LOAD_W) as f64;
            }
            if p.nano_rail_en {
                load_w += pw::NANO_LOAD_W as f64;
            }
            let load = load_w / vbat.max(1.0) + motors[0].supply_current + motors[1].supply_current + fan.current;
            batt.step(load, docked, p.charge_en, dt);

            let _ = p_tl.publish(&std_msg::Float64 { data: motors[0].torque });
            let _ = p_tr.publish(&std_msg::Float64 { data: motors[1].torque });

            // ------------------------------------------------ rice pickup
            let pickup = fan.speed * 100.0 >= vac::PICKUP_MIN_FAN_PCT as f64;
            if let (true, Some((rx, ry, yaw))) = (pickup, w.pose) {
                let (c, s) = (yaw.cos(), yaw.sin());
                for g in rice.iter_mut().filter(|g| !g.taken) {
                    let (dx, dy) = (g.x - rx, g.y - ry);
                    let (fx, fy) = (c * dx + s * dy, -s * dx + c * dy); // robot frame
                    let in_box = (fx - vac::NOZZLE_X_M as f64).abs() < 0.012 && fy.abs() < vac::CAPTURE_WIDTH_M as f64 / 2.0;
                    if !in_box {
                        g.inside = false;
                        continue;
                    }
                    if g.inside {
                        continue; // already drawn for this pass
                    }
                    g.inside = true;
                    if pickup_rng.uniform() >= pickup_p {
                        missed += 1;
                        r2r::log_info!(log, "missed {} ({missed} misses so far)", g.name);
                        continue;
                    }
                    g.taken = true;
                    collected += 1;
                    r2r::log_info!(log, "picked up {} ({collected} so far)", g.name);
                    let _ = p_taken.publish(&std_msg::String { data: g.name.clone() });
                    let req = format!("name: \"{}\" type: MODEL", g.name);
                    let _ = std::process::Command::new("gz")
                        .args(["service", "-s", &format!("/world/{world_name}/remove"), "--reqtype", "gz.msgs.Entity",
                               "--reptype", "gz.msgs.Boolean", "--timeout", "2000", "--req", &req])
                        .stdout(std::process::Stdio::null())
                        .stderr(std::process::Stdio::null())
                        .spawn();
                }
            }

            // ------------------------------------------------ telemetry
            stats.1 += 1;
            if t_us >= next_pub_us {
                next_pub_us = t_us + 50_000;
                let _ = p_batt.publish(&sensor::BatteryState {
                    voltage: batt.voltage as f32,
                    current: batt.current as f32,
                    percentage: batt.soc as f32,
                    charge: f32::NAN,
                    capacity: f32::NAN,
                    design_capacity: pw::PACK_CAPACITY_AH,
                    temperature: 25.0,
                    power_supply_status: if batt.current > 0.0 { 1 } else { 2 },
                    present: true,
                    ..Default::default()
                });
                let _ = p_rice.publish(&std_msg::Int32 { data: collected });
                let _ = p_fan.publish(&std_msg::Float64 { data: fan.speed });
                let _ = p_cur.publish(&r2r::geometry_msgs::msg::Vector3 { x: motors[0].current, y: motors[1].current, z: fan.current });
                let c = outs.1.led_rgb;
                let _ = p_led.publish(&std_msg::ColorRGBA { r: c[0] as f32 / 255.0, g: c[1] as f32 / 255.0, b: c[2] as f32 / 255.0, a: 1.0 });
            }
            drop(w);
            let wall = stats.0.elapsed();
            if wall >= Duration::from_secs(5) {
                let sim_s = (t_us - stats.2.max(first_sim_us.unwrap_or(t_us))) as f64 * 1e-6;
                let rtf = if stats.2 == 0 { 0.0 } else { sim_s / wall.as_secs_f64() };
                let conn: Vec<&str> = links.iter().filter(|l| l.connected()).map(|l| l.name).collect();
                r2r::log_info!(
                    log,
                    "{:.0} ticks/s, rtf {:.2}, nodes {:?}, batt {:.2} V {:+.2} A soc {:.1} %, fan {:.0} %, rice {collected}/{}",
                    stats.1 as f64 / wall.as_secs_f64(), rtf, conn, batt.voltage, batt.current, batt.soc * 100.0,
                    fan.speed * 100.0, rice.len()
                );
                let _ = p_rtf.publish(&std_msg::Float64 { data: rtf });
                stats = (Instant::now(), 0, t_us);
            }
        }
    }
}
