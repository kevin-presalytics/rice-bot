//! `semantic_map` (ADR 0009): the object layer.
//!
//! Detections arrive from the Nano (in the sim, `sim_detector.py`) as JSON datagrams on a UDP port,
//! are projected onto the floor with the robot's map pose at the time the picture was taken (the
//! packet's `t`, on the same clock as the odometry stamps; ADR 0011 §4), tracked, and published as JSON on
//! `/semantic_map/objects` (transient-local, 2 Hz). Tracks other than rice are saved to
//! `<map_dir>/objects.json` every 10 s so a later run can load them (`load_saved:=true`).
//!
//! Parameters: `udp_port` (5800), `map_dir`, `load_saved` (false), `use_sim_time`,
//! `camera_*` (x, z, pitch, hfov, width, height; default: single-level design).


use std::cell::RefCell;
use std::net::UdpSocket;
use std::rc::Rc;
use std::time::Duration;

use anyhow::Result;
use futures::{StreamExt, executor::LocalPool, task::LocalSpawnExt};
use mission_planner::history::PoseHistory;
use mission_planner::objects::ObjectMap;
use mission_planner::world::Category;
use r2r::{QosProfile, nav_msgs::msg::Odometry, std_msgs::msg as std_msg, tf2_msgs::msg::TFMessage};
use mission_planner::tracker::*;

fn yaw_of(q: &r2r::geometry_msgs::msg::Quaternion) -> f64 {
    (2.0 * (q.w * q.z + q.x * q.y)).atan2(1.0 - 2.0 * (q.y * q.y + q.z * q.z))
}

fn compose(a: &RobotPose, b: &RobotPose) -> RobotPose {
    let (s, c) = a.th.sin_cos();
    RobotPose { x: a.x + c * b.x - s * b.y, y: a.y + s * b.x + c * b.y, th: a.th + b.th }
}

fn main() -> Result<()> {
    let ctx = r2r::Context::create()?;
    let mut node = r2r::Node::create(ctx, "semantic_map", "")?;
    if node.get_parameter::<bool>("use_sim_time").unwrap_or(false) {
        node.get_time_source().enable_sim_time(&mut node)?;
    }
    let log = "semantic_map";
    let port: i64 = node.get_parameter("udp_port").unwrap_or(5800);
    let map_dir: String = node.get_parameter("map_dir").unwrap_or_else(|_| "/tmp/ricebot_maps".into());
    let load_saved: bool = node.get_parameter("load_saved").unwrap_or(false);
    let d = Camera::single_level();
    let g = |n: &str, v: f64| node.get_parameter::<f64>(n).unwrap_or(v);
    let cam = Camera { x: g("camera_x", d.x), z: g("camera_z", d.z), pitch: g("camera_pitch", d.pitch), hfov: g("camera_hfov", d.hfov), w: g("camera_width", d.w), h: g("camera_height", d.h) };

    let sock = UdpSocket::bind(("127.0.0.1", port as u16))?;
    sock.set_nonblocking(true)?;
    let mut tracker = Tracker::new(Params::default());
    let saved_path = format!("{map_dir}/objects.json");
    if load_saved {
        if let Ok(text) = std::fs::read_to_string(&saved_path) {
            if let Ok(m) = serde_json::from_str::<ObjectMap>(&text) {
                r2r::log_info!(log, "loaded {} tracks from {saved_path}", m.tracks.len());
                tracker.load(m.tracks);
            }
        }
    }

    let mut pool = LocalPool::new();
    let sp = pool.spawner();
    // map->odom (latest correction) and a short history of odom->base.
    let pose: Rc<RefCell<(Option<RobotPose>, PoseHistory)>> = Rc::default();
    {
        let (p, s) = (pose.clone(), node.subscribe::<TFMessage>("/tf", QosProfile::default())?);
        sp.spawn_local(s.for_each(move |m| {
            for t in m.transforms {
                if t.header.frame_id == "map" && t.child_frame_id == "odom" {
                    p.borrow_mut().0 = Some(RobotPose { x: t.transform.translation.x, y: t.transform.translation.y, th: yaw_of(&t.transform.rotation) });
                }
            }
            futures::future::ready(())
        }))?;
        let (p, s) = (pose.clone(), node.subscribe::<Odometry>("/odometry/filtered", QosProfile::default())?);
        sp.spawn_local(s.for_each(move |m| {
            let q = &m.pose.pose;
            let t = m.header.stamp.sec as f64 + m.header.stamp.nanosec as f64 * 1e-9;
            p.borrow_mut().1.push(t, RobotPose { x: q.position.x, y: q.position.y, th: yaw_of(&q.orientation) });
            futures::future::ready(())
        }))?;
    }
    let pubr = node.create_publisher::<std_msg::String>("/semantic_map/objects", QosProfile::default().reliable().transient_local().keep_last(1))?;
    // Things below the lidar's scan height (bowls, toys) are invisible to Nav2's costmaps: hand them over
    // as a keepout mask (ADR 0009 §4). Lethal on the object, graded cost around it so routes keep clear
    // without making the pose beside a bowl (a push stage) unreachable.
    let latched = QosProfile::default().reliable().transient_local().keep_last(1);
    let pub_mask = node.create_publisher::<r2r::nav_msgs::msg::OccupancyGrid>("/semantic_map/keepout_mask", latched.clone())?;
    let pub_info = node.create_publisher::<r2r::nav2_msgs::msg::CostmapFilterInfo>("/costmap_filter_info", latched)?;
    let clock = node.get_ros_clock();
    let now = |c: &std::sync::Arc<std::sync::Mutex<r2r::Clock>>| c.lock().unwrap().get_now().map(|d| d.as_secs_f64()).unwrap_or(0.0);

    let mut next_mask = 0.0;
    let (mut next_pub, mut next_save, mut frames, mut buf) = (0.0, 10.0, 0u64, vec![0u8; 65536]);
    let mut unplaced = 0u64;
    r2r::log_info!(log, "listening for detections on udp 127.0.0.1:{port}");
    loop {
        node.spin_once(Duration::from_millis(5));
        pool.run_until_stalled();
        let t = now(&clock);
        while let Ok(n) = sock.recv(&mut buf) {
            let Ok(pkt) = serde_json::from_slice::<Packet>(&buf[..n]) else { continue };
            let p = pose.borrow();
            match (p.0, p.1.at(pkt.t)) {
                (Some(mo), Some(ob)) => {
                    tracker.update(&pkt, &compose(&mo, &ob), &cam, t);
                    frames += 1;
                }
                // Not placed rather than placed wrongly: no pose yet, too old, or clocks disagree.
                _ => unplaced += 1,
            }
        }
        if t >= next_pub {
            next_pub = t + 0.5;
            let m = tracker.map(t);
            let _ = pubr.publish(&std_msg::String { data: serde_json::to_string(&m)? });
        }
        if t >= next_mask {
            next_mask = t + 1.0;
            let m = tracker.map(t);
            let _ = pub_info.publish(&r2r::nav2_msgs::msg::CostmapFilterInfo {
                header: r2r::std_msgs::msg::Header { frame_id: "map".into(), ..Default::default() },
                type_: 0,
                filter_mask_topic: "/semantic_map/keepout_mask".into(),
                base: 0.0,
                multiplier: 1.0,
            });
            let _ = pub_mask.publish(&keepout_mask(&m));
        }
        if t >= next_save {
            next_save = t + 10.0;
            let mut m = tracker.map(t);
            m.tracks.retain(|k| k.confirmed && k.category != Category::Objective);
            std::fs::create_dir_all(&map_dir).ok();
            let tmp = format!("{saved_path}.tmp");
            if std::fs::write(&tmp, serde_json::to_string(&m)?).is_ok() {
                let _ = std::fs::rename(&tmp, &saved_path);
            }
            let all = tracker.map(t);
            r2r::log_info!(log, "{} frames ({} not placed), {} tracks ({} confirmed), {} weak detections", frames, unplaced, all.tracks.len(), all.tracks.iter().filter(|k| k.confirmed).count(), tracker.weak_seen);
        }
    }
}

/// The keepout mask: 100 on an object, falling to 0 over 0.22 m. Map frame, 5 cm cells.
fn keepout_mask(m: &ObjectMap) -> r2r::nav_msgs::msg::OccupancyGrid {
    use mission_planner::geom::Shape;
    const RES: f64 = 0.05;
    const OX: f64 = -4.5;
    const OY: f64 = -3.5;
    const W: usize = 110;
    const H: usize = 90;
    let obs = m.obstacles();
    let mut data = vec![0i8; W * H];
    for j in 0..H {
        for i in 0..W {
            let (x, y) = (OX + (i as f64 + 0.5) * RES, OY + (j as f64 + 0.5) * RES);
            let mut d = f64::MAX;
            for o in &obs {
                let e = match &o.shape {
                    Shape::Circle { c, r } => ((c.x - x).hypot(c.y - y) - r).max(0.0),
                    Shape::Rect(r) => (r.x0 - x).max(x - r.x1).max(0.0).hypot((r.y0 - y).max(y - r.y1).max(0.0)),
                };
                d = d.min(e);
            }
            data[j * W + i] = if d <= 0.02 { 100 } else if d <= 0.12 { 70 } else if d <= 0.22 { 30 } else { 0 };
        }
    }
    let mut g = r2r::nav_msgs::msg::OccupancyGrid::default();
    g.header.frame_id = "map".into();
    g.info.resolution = RES as f32;
    g.info.width = W as u32;
    g.info.height = H as u32;
    g.info.origin.position.x = OX;
    g.info.origin.position.y = OY;
    g.info.origin.orientation.w = 1.0;
    g.data = data;
    g
}
