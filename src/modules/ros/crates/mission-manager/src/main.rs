//! N10 `mission_manager` (ros2-architecture.md §1, high-level-design §6).
//!
//! A 10 Hz state machine:
//!
//! ```text
//! WAIT_READY → ARM → UNDOCK → STEPS (nav / clean / plunge …) → RETURN → DOCK → DOCKED
//!                  └──────────── any state: e-stop → FAULT; low battery → RETURN
//! ```
//!
//! * Republishes `/system/state` (mode, armed, docking, toe-kick) and
//!   `/vacuum/cmd` every tick; can_bridge forwards them on CAN.
//! * Navigation through the Nav2 `navigate_to_pose` action. Short moves that
//!   Nav2 can't make (undock, toe-kick plunge, final dock approach) are driven
//!   directly on `/cmd_vel` while Nav2 is idle.
//! * Pose = `map→odom` (slam_toolbox, `/tf`) ∘ `odom→base_footprint`
//!   (`/odometry/filtered`).
//! * On the dock: wait for charging, then save the pose graph and the
//!   occupancy grid (planning-stack/slam.md) and, if `power_down`, send
//!   `OK_TO_POWER_DOWN`.
//!
//! Parameters: `mission_file` (see ricebot_bringup/config/kitchen_mission.txt),
//! `map_dir` (default `/tmp/ricebot_maps`), `power_down` (default false),
//! `low_battery` (fraction, default 0.20), `use_sim_time`.
use std::cell::RefCell;
use std::f64::consts::PI;
use std::rc::Rc;
use std::time::Duration;

use std::collections::{HashMap, HashSet};
use std::sync::{Arc, Mutex};

use anyhow::{Context, Result, bail};
use mission_planner::cost::CostModel;
use mission_planner::decide::{Decision, Input, decide};
use mission_planner::geom::{P2, Pose};
use mission_planner::mapgrid::{MapGrid, Seen};
use mission_planner::moves::{Push, replan_restore};
use mission_planner::objects::ObjectMap;
use mission_planner::sched::Scheduler;
use mission_planner::steps::Step as PStep;
use mission_planner::world::Footprint;
use futures::{StreamExt, executor::LocalPool, task::LocalSpawnExt};
use r2r::nav2_msgs::action::{FollowPath, NavigateToPose};
use r2r::{QosProfile, geometry_msgs::msg as geo, nav_msgs::msg::Odometry, ricebot_msgs::msg as rb};
use r2r::{sensor_msgs::msg::BatteryState, std_msgs::msg as std_msg, tf2_msgs::msg::TFMessage};

// ------------------------------------------------------------------ geometry

#[derive(Clone, Copy, Debug, Default, PartialEq)]
struct Pose2 {
    x: f64,
    y: f64,
    th: f64,
}

fn wrap(a: f64) -> f64 {
    (a + PI).rem_euclid(2.0 * PI) - PI
}

impl Pose2 {
    fn compose(&self, o: &Pose2) -> Pose2 {
        let (c, s) = (self.th.cos(), self.th.sin());
        Pose2 { x: self.x + c * o.x - s * o.y, y: self.y + s * o.x + c * o.y, th: wrap(self.th + o.th) }
    }
    fn inverse(&self) -> Pose2 {
        let (c, s) = (self.th.cos(), self.th.sin());
        Pose2 { x: -(c * self.x + s * self.y), y: -(-s * self.x + c * self.y), th: wrap(-self.th) }
    }
    /// `o` expressed in this pose's frame.
    fn relative(&self, o: &Pose2) -> Pose2 {
        self.inverse().compose(o)
    }
    fn dist(&self, o: &Pose2) -> f64 {
        (self.x - o.x).hypot(self.y - o.y)
    }
}

fn yaw_of(q: &geo::Quaternion) -> f64 {
    (2.0 * (q.w * q.z + q.x * q.y)).atan2(1.0 - 2.0 * (q.y * q.y + q.z * q.z))
}

// ------------------------------------------------------------------ plan

#[derive(Clone, Debug)]
enum Step {
    Nav(Pose2),
    Clean(Pose2),
    Plunge(Pose2, f64),
    /// Straight cleaning lane from → to (Nav2 controller follows the exact line).
    Lane(Pose2, Pose2),
    /// Push an object (a dog bowl) out of the way: Nav2 to the pose with the
    /// vacuum off, then drive straight `dist` m pushing, and back off.
    Push(Pose2, f64),
    /// Look at a hotspot from here, vacuum off, stationary (ADR 0010 §4).
    Inspect(Pose2),
    /// Drive a straight line with the vacuum off, to see floor (ADR 0010 §6).
    Sweep(Pose2, Pose2),
    Dock,
}

/// Parse the mission file; poses are converted world → map with `origin`.
fn load_plan(text: &str) -> Result<Vec<Step>> {
    let mut origin: Option<Pose2> = None;
    let mut steps = vec![];
    for (n, line) in text.lines().enumerate() {
        let line = line.split('#').next().unwrap().trim();
        if line.is_empty() {
            continue;
        }
        let w: Vec<&str> = line.split_whitespace().collect();
        let num = |i: usize| -> Result<f64> {
            w.get(i).with_context(|| format!("line {}: missing field", n + 1))?.parse::<f64>().with_context(|| format!("line {}", n + 1))
        };
        let pose = || -> Result<Pose2> {
            let p = Pose2 { x: num(1)?, y: num(2)?, th: num(3)?.to_radians() };
            let o = origin.with_context(|| format!("line {}: `origin` must come first", n + 1))?;
            Ok(o.relative(&p))
        };
        steps.push(match w[0] {
            "origin" => {
                origin = Some(Pose2 { x: num(1)?, y: num(2)?, th: num(3)?.to_radians() });
                continue;
            }
            "nav" => Step::Nav(pose()?),
            "clean" => Step::Clean(pose()?),
            "plunge" => Step::Plunge(pose()?, num(4)?),
            "push" => Step::Push(pose()?, num(4)?),
            "poke" => {
                // Nozzle head-on onto a point: start `back` m behind the
                // nozzle-over-target pose, then plunge through it.
                let o = origin.with_context(|| format!("line {}: `origin` must come first", n + 1))?;
                let (gx, gy, h, back) = (num(1)?, num(2)?, num(3)?.to_radians(), num(4)?);
                let d = NOZZLE_X + back;
                let start = Pose2 { x: gx - d * h.cos(), y: gy - d * h.sin(), th: h };
                Step::Plunge(o.relative(&start), back + 0.03)
            }
            "lane" => {
                let o = origin.with_context(|| format!("line {}: `origin` must come first", n + 1))?;
                let (x1, y1, x2, y2) = (num(1)?, num(2)?, num(3)?, num(4)?);
                let h = (y2 - y1).atan2(x2 - x1);
                Step::Lane(o.relative(&Pose2 { x: x1, y: y1, th: h }), o.relative(&Pose2 { x: x2, y: y2, th: h }))
            }
            "inspect" => Step::Inspect(pose()?),
            "sweep" => {
                let o = origin.with_context(|| format!("line {}: `origin` must come first", n + 1))?;
                let (x1, y1, x2, y2) = (num(1)?, num(2)?, num(3)?, num(4)?);
                let h = (y2 - y1).atan2(x2 - x1);
                Step::Sweep(o.relative(&Pose2 { x: x1, y: y1, th: h }), o.relative(&Pose2 { x: x2, y: y2, th: h }))
            }
            "dock" => Step::Dock,
            other => bail!("line {}: unknown step `{other}`", n + 1),
        });
    }
    Ok(steps)
}

// ------------------------------------------------------------------ inputs

#[derive(Default)]
struct Inputs {
    map_odom: Option<Pose2>,
    odom_base: Option<Pose2>,
    estop: Option<rb::Estop>,
    power: Option<rb::PowerStatus>,
    battery: Option<BatteryState>,
    vacuum: Option<rb::VacuumStatus>,
    drive: Option<rb::DriveStatus>,
    bumpers: Option<rb::Bumpers>,
    map: Option<MapGrid>,
    objects: Option<ObjectMap>,
}

impl Inputs {
    fn pose(&self) -> Option<Pose2> {
        Some(self.map_odom?.compose(&self.odom_base?))
    }
    fn bumped(&self) -> bool {
        self.bumpers.as_ref().is_some_and(|b| b.bumper_left || b.bumper_right)
    }
    fn docked(&self) -> bool {
        self.power.as_ref().is_some_and(|p| p.docked)
    }
}

/// Outcome of a Nav2 goal, written by the spawned future.
#[derive(Clone, Copy, Debug, PartialEq)]
enum NavResult {
    Pending,
    Succeeded,
    Failed,
    /// Nav2 refused the goal (e.g. still activating): retried after a pause.
    Rejected,
}

// ------------------------------------------------------------------ Nav2

#[derive(Clone, Debug, PartialEq)]
enum Goal {
    /// `navigate_to_pose` (planner + controller).
    Pose(Pose2),
    /// `follow_path` on a straight line (controller only).
    Line(Pose2, Pose2),
}

/// What to do after a successful navigation.
#[derive(Clone, Debug, PartialEq)]
enum Then {
    Next,
    Plunge(f64),
    Push(f64),
    Follow(Pose2, Pose2),
    Inspect,
    Sweep(Pose2, Pose2),
}

/// One Nav2 goal at a time. Results are tagged with a generation number so a
/// cancelled goal's late result is never taken for the next goal's.
struct Nav {
    to_pose: r2r::ActionClient<NavigateToPose::Action>,
    follow: r2r::ActionClient<FollowPath::Action>,
    sp: futures::executor::LocalSpawner,
    epoch: u32,
    sent: bool,
    retries: u32,
    retry_at: f64,
    sent_at: f64,
    result: Rc<RefCell<(u32, NavResult)>>,
    cancel: Rc<RefCell<Option<Box<dyn FnOnce()>>>>,
}

fn pose_stamped(p: &Pose2) -> geo::PoseStamped {
    let mut ps = geo::PoseStamped::default();
    ps.header.frame_id = "map".into();
    ps.pose.position.x = p.x;
    ps.pose.position.y = p.y;
    ps.pose.orientation.z = (p.th / 2.0).sin();
    ps.pose.orientation.w = (p.th / 2.0).cos();
    ps
}

impl Nav {
    /// Send `goal` on the first call, then report its result.
    /// A rejected goal is re-sent after `RETRY_S`, up to `MAX_RETRIES` times.
    fn poll(&mut self, goal: &Goal, now: f64) -> NavResult {
        if self.sent && self.cancel.borrow().is_none() && now - self.sent_at > ACCEPT_TIMEOUT_S {
            // No answer to the goal request (server gone or inactive): give up
            // on it and treat it as rejected.
            let stale = self.epoch;
            self.epoch += 1;
            *self.result.borrow_mut() = (self.epoch, NavResult::Rejected);
            r2r::log_warn!("mission_manager", "Nav2 didn't answer goal {stale} within {ACCEPT_TIMEOUT_S} s");
        }
        if self.sent {
            let (g, r) = *self.result.borrow();
            if g == self.epoch && r != NavResult::Pending {
                self.sent = false;
                *self.cancel.borrow_mut() = None;
                if r == NavResult::Rejected && self.retries < MAX_RETRIES {
                    self.retries += 1;
                    self.retry_at = now + RETRY_S;
                    r2r::log_warn!("mission_manager", "Nav2 rejected the goal; retry {} in {RETRY_S} s", self.retries);
                    return NavResult::Pending;
                }
                self.retries = 0;
                return if r == NavResult::Rejected { NavResult::Failed } else { r };
            }
            return NavResult::Pending;
        }
        if now < self.retry_at {
            return NavResult::Pending;
        }
        self.epoch += 1;
        self.sent = true;
        self.sent_at = now;
        let (epoch, result, cancel) = (self.epoch, self.result.clone(), self.cancel.clone());
        *result.borrow_mut() = (epoch, NavResult::Pending);
        let spawned = match goal {
            Goal::Pose(p) => {
                r2r::log_info!("mission_manager", "Nav2 goal ({:.2}, {:.2}, {:.0}°) [map]", p.x, p.y, p.th.to_degrees());
                match self.to_pose.send_goal_request(NavigateToPose::Goal { pose: pose_stamped(p), behavior_tree: String::new() }) {
                    Ok(fut) => self.sp.spawn_local(async move {
                        let out = match fut.await {
                            Ok((g, res, _fb)) => {
                                *cancel.borrow_mut() = Some(Box::new(move || drop(g.cancel())));
                                status(res.await.map(|r| r.0))
                            }
                            Err(_) => NavResult::Rejected,
                        };
                        set_result(&result, epoch, out);
                    }),
                    Err(_) => Ok(set_result(&result, epoch, NavResult::Rejected)),
                }
            }
            Goal::Line(a, b) => {
                r2r::log_info!("mission_manager", "lane ({:.2}, {:.2}) → ({:.2}, {:.2}) [map]", a.x, a.y, b.x, b.y);
                let n = ((a.dist(b) / 0.02).ceil() as usize).max(2);
                let mut path = r2r::nav_msgs::msg::Path::default();
                path.header.frame_id = "map".into();
                path.poses = (0..=n)
                    .map(|k| {
                        let f = k as f64 / n as f64;
                        pose_stamped(&Pose2 { x: a.x + f * (b.x - a.x), y: a.y + f * (b.y - a.y), th: a.th })
                    })
                    .collect();
                let g = FollowPath::Goal { path, ..Default::default() };
                match self.follow.send_goal_request(g) {
                    Ok(fut) => self.sp.spawn_local(async move {
                        let out = match fut.await {
                            Ok((g, res, _fb)) => {
                                *cancel.borrow_mut() = Some(Box::new(move || drop(g.cancel())));
                                status(res.await.map(|r| r.0))
                            }
                            Err(_) => NavResult::Rejected,
                        };
                        set_result(&result, epoch, out);
                    }),
                    Err(_) => Ok(set_result(&result, epoch, NavResult::Rejected)),
                }
            }
        };
        if spawned.is_err() {
            set_result(&self.result, epoch, NavResult::Failed);
        }
        NavResult::Pending
    }

    fn cancel(&mut self) {
        if let Some(c) = self.cancel.borrow_mut().take() {
            c();
        }
        self.sent = false;
        self.retries = 0;
        self.retry_at = 0.0;
        self.epoch += 1; // ignore whatever the cancelled goal reports
    }

    fn active(&self) -> bool {
        self.sent
    }
}

fn status(r: r2r::Result<r2r::GoalStatus>) -> NavResult {
    match r {
        Ok(r2r::GoalStatus::Succeeded) => NavResult::Succeeded,
        _ => NavResult::Failed,
    }
}

fn set_result(r: &Rc<RefCell<(u32, NavResult)>>, epoch: u32, v: NavResult) {
    let mut b = r.borrow_mut();
    if b.0 == epoch {
        b.1 = v;
    }
}

// ------------------------------------------------------------------ states

#[derive(Clone, Debug, PartialEq)]
enum State {
    WaitReady,
    Arm { since: f64 },
    Undock { start: Pose2 },
    NextStep,
    Navigating { goal: Goal, vacuum: bool, then: Then },
    VacuumSpinUp { until: f64, next: Box<State> },
    /// Drive along `line` (the step's pose: a point and a heading) from `start`.
    Plunge { line: Pose2, start: Pose2, dist: f64, out: bool, until: f64 },
    /// Pushing a bowl along `line` (ADR 0008): ignores the bumper (it's pressed
    /// by the bowl); stops on distance, a wheel stall or time.
    Push { line: Pose2, start: Pose2, dist: f64, until: f64 },
    Return { attempt: u32 },
    DockApproach { attempt: u32, since: f64, bumped_at: Option<f64> },
    BackOff { start: Pose2, dist: f64, then: Box<State> },
    /// Autonomous mode (ADR 0010): choose the next hotspot, exploration or sweep.
    Decide,
    /// The planner is working on a decision in its own thread.
    Planning(Slot),
    Inspecting { until: f64 },
    Docked { since: f64, saved: bool },
    Done,
    Fault(String),
}

/// The planner's answer, handed from its thread to the state machine.
#[derive(Clone, Default)]
struct Slot(Arc<Mutex<Option<Decision>>>);

impl std::fmt::Debug for Slot {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "Slot")
    }
}

impl PartialEq for Slot {
    fn eq(&self, o: &Self) -> bool {
        Arc::ptr_eq(&self.0, &o.0)
    }
}

fn pose_of(p: &Pose2) -> Pose {
    Pose::new(p.x, p.y, p.th.to_degrees())
}

fn pose2(p: &Pose) -> Pose2 {
    Pose2 { x: p.x, y: p.y, th: p.yaw_deg.to_radians() }
}

fn convert(s: &PStep) -> Step {
    match s {
        PStep::Nav(p) => Step::Nav(pose2(p)),
        PStep::Plunge(p, d) => Step::Plunge(pose2(p), *d),
        PStep::Push(p, d) => Step::Push(pose2(p), *d),
        PStep::Inspect(p) => Step::Inspect(pose2(p)),
        PStep::Dock => Step::Dock,
    }
}

/// One hotspot being worked: what the planner predicted, for comparing with what happened.
struct Run {
    key: (i32, i32),
    id: u32,
    rect: mission_planner::geom::Rect,
    start_t: f64,
    start_soc: f64,
    pred_pct: f64,
    covered_m2: f64,
}

/// Autonomous-mode bookkeeping (ADR 0010).
struct Auto {
    on: bool,
    seen: Seen,
    sched: Scheduler,
    fp: Footprint,
    attempts: HashMap<(i32, i32), u32>,
    blacklist: HashSet<(i32, i32)>,
    active: Option<Run>,
    /// (index in the plan of the restore push, the push as planned)
    restore: Option<(usize, Push)>,
    failed_frontiers: Vec<P2>,
    last_explore: Option<P2>,
    sweep_tries: HashMap<(i32, i32), u32>,
    done: u32,
    incomplete: u32,
    area_m2: f64,
    pred_pct: f64,
    actual_pct: f64,
}

const MAX_ATTEMPTS: u32 = 3;
const INSPECT_S: f64 = 4.0;
/// Camera answers older than this: stop and wait; still missing after the second: go home (ADR 0011 §5, ASSUMED).
const VISION_STALE_S: f64 = 3.0;
const VISION_GIVE_UP_S: f64 = 30.0;
/// A navigation goal with no result after this long is abandoned (ASSUMED; the longest sweep takes about 40 s).
const NAV_TIMEOUT_S: f64 = 120.0;

fn world_of(map: &MapGrid, objects: &ObjectMap, pre_dock: Pose) -> mission_planner::world::World {
    map.to_world(objects.obstacles(), pre_dock)
}

const MODE_PATROL: u8 = 2;
const MODE_RETURN: u8 = 4;
const MODE_DOCKED: u8 = 5;
const MODE_FAULT: u8 = 6;
const MODE_IDLE: u8 = 0;

const UNDOCK_DIST: f64 = 0.35;
const MAX_RETRIES: u32 = 10;
const RETRY_S: f64 = 1.0;
const ACCEPT_TIMEOUT_S: f64 = 5.0;
/// Nozzle line ahead of the axle (A-V14).
const NOZZLE_X: f64 = ricebot_params::vacuum::NOZZLE_X_M as f64;
const PRE_DOCK_DIST: f64 = 0.40;
const DOCK_SPEED: f64 = 0.06;
const PLUNGE_SPEED: f64 = 0.06;
/// Slow, so a full water bowl slides instead of sloshing or tipping.
const PUSH_SPEED: f64 = 0.05;
const PUSH_BACKOFF: f64 = 0.30;

fn main() -> Result<()> {
    let ctx = r2r::Context::create()?;
    let mut node = r2r::Node::create(ctx, "mission_manager", "")?;
    if node.get_parameter::<bool>("use_sim_time").unwrap_or(false) {
        node.get_time_source().enable_sim_time(&mut node)?;
    }
    let log = "mission_manager";
    let autonomous: bool = node.get_parameter("autonomous").unwrap_or(false);
    let mission_file: String = node.get_parameter("mission_file").unwrap_or_default();
    let map_dir: String = node.get_parameter("map_dir").unwrap_or_else(|_| "/tmp/ricebot_maps".into());
    let power_down: bool = node.get_parameter("power_down").unwrap_or(false);
    let low_battery: f64 = node.get_parameter("low_battery").unwrap_or(0.20);
    let mut plan = if autonomous {
        vec![]
    } else {
        load_plan(&std::fs::read_to_string(&mission_file).with_context(|| format!("reading {mission_file}"))?)?
    };
    if autonomous {
        r2r::log_info!(log, "autonomous: the plan is made from the map and the object layer (ADR 0010)");
    } else {
        r2r::log_info!(log, "{} steps from {mission_file}", plan.len());
    }

    // ------------------------------------------------------------ ROS I/O
    let inp = Rc::new(RefCell::new(Inputs::default()));
    let mut pool = LocalPool::new();
    let sp = pool.spawner();
    let qos = QosProfile::default();
    macro_rules! sub {
        ($t:ty, $topic:expr, |$i:ident, $m:ident| $body:expr) => {{
            let inp = inp.clone();
            let s = node.subscribe::<$t>($topic, qos.clone())?;
            sp.spawn_local(s.for_each(move |$m: $t| {
                let mut $i = inp.borrow_mut();
                $body;
                futures::future::ready(())
            }))?;
        }};
    }
    sub!(TFMessage, "/tf", |i, m| for t in m.transforms {
        if t.header.frame_id == "map" && t.child_frame_id == "odom" {
            let r = &t.transform;
            i.map_odom = Some(Pose2 { x: r.translation.x, y: r.translation.y, th: yaw_of(&r.rotation) });
        }
    });
    sub!(Odometry, "/odometry/filtered", |i, m| {
        let p = &m.pose.pose;
        i.odom_base = Some(Pose2 { x: p.position.x, y: p.position.y, th: yaw_of(&p.orientation) });
    });
    sub!(rb::Estop, "/estop", |i, m| i.estop = Some(m));
    sub!(rb::PowerStatus, "/power/status", |i, m| i.power = Some(m));
    sub!(BatteryState, "/battery", |i, m| i.battery = Some(m));
    sub!(rb::VacuumStatus, "/vacuum/status", |i, m| i.vacuum = Some(m));
    sub!(rb::DriveStatus, "/drive/status", |i, m| i.drive = Some(m));
    sub!(rb::Bumpers, "/bumpers", |i, m| i.bumpers = Some(m));

    {
        let inp_map = inp.clone();
        let s = node.subscribe::<r2r::nav_msgs::msg::OccupancyGrid>("/map", QosProfile::default().reliable().transient_local().keep_last(1))?;
        sp.spawn_local(s.for_each(move |m| {
            inp_map.borrow_mut().map = Some(MapGrid {
                res: m.info.resolution as f64,
                ox: m.info.origin.position.x,
                oy: m.info.origin.position.y,
                w: m.info.width as usize,
                h: m.info.height as usize,
                data: m.data,
            });
            futures::future::ready(())
        }))?;
        let inp_obj = inp.clone();
        let s = node.subscribe::<std_msg::String>("/semantic_map/objects", QosProfile::default().reliable().transient_local().keep_last(1))?;
        sp.spawn_local(s.for_each(move |m| {
            if let Ok(o) = serde_json::from_str::<ObjectMap>(&m.data) {
                inp_obj.borrow_mut().objects = Some(o);
            }
            futures::future::ready(())
        }))?;
    }

    let p_sys = node.create_publisher::<rb::SystemState>("/system/state", qos.clone())?;
    let p_vac = node.create_publisher::<rb::VacuumCmd>("/vacuum/cmd", qos.clone())?;
    let p_ind = node.create_publisher::<rb::IndicatorCmd>("/indicator/cmd", qos.clone())?;
    let p_pwr = node.create_publisher::<rb::PowerCmd>("/power/cmd", qos.clone())?;
    let p_cmd = node.create_publisher::<geo::Twist>("/cmd_vel", qos.clone())?;
    let p_state = node.create_publisher::<std_msg::String>("/mission/state", qos.clone())?;

    let to_pose = node.create_action_client::<NavigateToPose::Action>("/navigate_to_pose")?;
    let follow = node.create_action_client::<FollowPath::Action>("/follow_path")?;
    let nav_ready = Rc::new(RefCell::new(false));
    {
        let ready = nav_ready.clone();
        let avail = r2r::Node::is_available(&to_pose)?;
        sp.spawn_local(async move {
            if avail.await.is_ok() {
                *ready.borrow_mut() = true;
            }
        })?;
    }
    let serialize = node.create_client::<r2r::slam_toolbox::srv::SerializePoseGraph::Service>(
        "/slam_toolbox/serialize_map",
        QosProfile::services_default(),
    )?;
    let save_map = node.create_client::<r2r::slam_toolbox::srv::SaveMap::Service>("/slam_toolbox/save_map", QosProfile::services_default())?;
    let save_done: Rc<RefCell<Option<bool>>> = Rc::new(RefCell::new(None));

    let mut nav = Nav {
        to_pose,
        follow,
        sp: sp.clone(),
        epoch: 0,
        sent: false,
        retries: 0,
        retry_at: 0.0,
        sent_at: 0.0,
        result: Rc::new(RefCell::new((0, NavResult::Pending))),
        cancel: Rc::new(RefCell::new(None)),
    };

    let clock = node.get_ros_clock();
    let now_s = |c: &std::sync::Arc<std::sync::Mutex<r2r::Clock>>| c.lock().unwrap().get_now().map(|d| d.as_secs_f64()).unwrap_or(0.0);

    // ------------------------------------------------------------ state
    let mut state = State::WaitReady;
    let mut step_idx = 0usize;
    let (mut armed, mut docking, mut toe_kick, mut vacuum_on) = (false, false, false, false);
    let mut mode = MODE_IDLE;
    let mut last_state_txt = String::new();
    let mut next_tick = 0.0;
    let mut stats_bumps = 0u32;
    let dock_pose = Pose2::default(); // map origin = the dock (slam.md)
    let pre_dock = dock_pose.compose(&Pose2 { x: -PRE_DOCK_DIST, y: 0.0, th: 0.0 });
    let mut auto = Auto {
        on: autonomous,
        seen: Seen::new(&mission_planner::geom::Rect::new(-6.0, -6.0, 6.0, 6.0)),
        sched: Scheduler::new(CostModel::single_level()),
        fp: Footprint::single_level(),
        attempts: HashMap::new(),
        blacklist: HashSet::new(),
        active: None,
        restore: None,
        failed_frontiers: vec![],
        last_explore: None,
        sweep_tries: HashMap::new(),
        done: 0,
        incomplete: 0,
        area_m2: 0.0,
        pred_pct: 0.0,
        actual_pct: 0.0,
    };
    let mut next_seen = 0.0;
    let mut blind_since: Option<f64> = None;
    let (mut vision_stops, mut vision_stopped_s, mut vision_gave_up) = (0u32, 0.0f64, false);

    loop {
        node.spin_once(Duration::from_millis(5));
        pool.run_until_stalled();
        let t = now_s(&clock);
        if t < next_tick {
            continue;
        }
        next_tick = t + 0.1;

        let i = inp.borrow();
        let pose = i.pose();
        let mut cmd: Option<(f64, f64)> = None; // direct /cmd_vel this tick
        if auto.on && t >= next_seen && !matches!(state, State::WaitReady | State::Arm { .. } | State::Docked { .. } | State::Done | State::Fault(_)) {
            next_seen = t + 0.2;
            if let Some(p) = pose {
                auto.seen.mark(pose_of(&p));
            }
        }

        // ---------------------------------------------------- global rules
        let estop_active = i.estop.as_ref().is_some_and(|e| e.active || e.latched);
        if estop_active && !matches!(state, State::Fault(_) | State::WaitReady) {
            state = State::Fault("e-stop".into());
        }
        let soc = i.battery.as_ref().map(|b| b.percentage as f64);
        if soc.is_some_and(|s| s < low_battery)
            && matches!(state, State::NextStep | State::Navigating { .. } | State::Plunge { .. } | State::VacuumSpinUp { .. })
        {
            r2r::log_warn!(log, "battery {:.0} %: returning", soc.unwrap() * 100.0);
            nav.cancel();
            state = State::Return { attempt: 0 };
        }

        // Blind: the robot neither drives nor concludes anything until the camera is back.
        let needs_eyes = auto.on
            && matches!(
                state,
                State::NextStep | State::Navigating { .. } | State::VacuumSpinUp { .. } | State::Plunge { .. } | State::Push { .. } | State::Inspecting { .. } | State::Decide | State::Planning(_)
            );
        let stale = needs_eyes && i.objects.as_ref().is_none_or(|o| t - o.vision_t > VISION_STALE_S);
        let mut holding = false;
        if stale {
            let since = *blind_since.get_or_insert_with(|| {
                vision_stops += 1;
                r2r::log_warn!(log, "VISION lost (stop #{vision_stops}, step {step_idx}): stopping until the camera answers again");
                nav.cancel();
                t
            });
            if t - since > VISION_GIVE_UP_S {
                vision_stopped_s += t - since;
                vision_gave_up = true;
                r2r::log_error!(log, "VISION unavailable (stop #{vision_stops}) for {:.1} s: ending the mission", t - since);
                blind_since = None;
                auto.active = None;
                state = State::Return { attempt: 0 };
            } else {
                holding = true;
            }
        } else if needs_eyes {
            if let Some(since) = blind_since.take() {
                vision_stopped_s += t - since;
                r2r::log_info!(log, "VISION restored (stop #{vision_stops}) after {:.1} s: carrying on", t - since);
            }
        }
        if nav.active() && t - nav.sent_at > NAV_TIMEOUT_S {
            r2r::log_warn!(log, "NAV timeout: no result after {NAV_TIMEOUT_S} s on step {step_idx}");
            nav.cancel();
            if matches!(state, State::Navigating { .. }) {
                state = State::NextStep;
            }
        }

        // ---------------------------------------------------- transitions
        let next: Option<State> = if holding {
            vacuum_on = false;
            cmd = Some((0.0, 0.0));
            None
        } else {
        match &state {
            State::WaitReady => {
                let ready = pose.is_some() && *nav_ready.borrow() && i.power.is_some() && i.drive.is_some() && i.vacuum.is_some();
                if ready && !estop_active {
                    r2r::log_info!(log, "stack ready (docked: {}), arming", i.docked());
                    Some(State::Arm { since: t })
                } else {
                    None
                }
            }
            State::Arm { since } => {
                armed = true;
                mode = MODE_PATROL;
                let drive_ok = i.drive.as_ref().is_some_and(|d| !d.not_armed && !d.estop_latched);
                if drive_ok {
                    Some(State::Undock { start: pose.unwrap() })
                } else if t - since > 5.0 {
                    Some(State::Fault("drive node did not arm".into()))
                } else {
                    None
                }
            }
            State::Undock { start } => {
                docking = true;
                let p = pose.unwrap_or(*start);
                if p.dist(start) >= UNDOCK_DIST {
                    docking = false;
                    Some(State::NextStep)
                } else {
                    cmd = Some((-0.10, 0.0));
                    None
                }
            }
            State::NextStep => {
                toe_kick = false;
                let step = plan.get(step_idx).cloned();
                if step.is_some() {
                    step_idx += 1;
                }
                match step {
                    None if auto.on => {
                        vacuum_on = false;
                        Some(State::Decide)
                    }
                    None | Some(Step::Dock) => {
                        vacuum_on = false;
                        Some(State::Return { attempt: 0 })
                    }
                    Some(Step::Inspect(g)) => {
                        vacuum_on = false;
                        Some(State::Navigating { goal: Goal::Pose(g), vacuum: false, then: Then::Inspect })
                    }
                    Some(Step::Sweep(a, b)) => {
                        vacuum_on = false;
                        Some(State::Navigating { goal: Goal::Pose(a), vacuum: false, then: Then::Sweep(a, b) })
                    }
                    Some(Step::Nav(g)) => {
                        vacuum_on = false;
                        Some(State::Navigating { goal: Goal::Pose(g), vacuum: false, then: Then::Next })
                    }
                    Some(Step::Clean(g)) => Some(spin_up(vacuum_on, t, State::Navigating { goal: Goal::Pose(g), vacuum: true, then: Then::Next })),
                    Some(Step::Plunge(g, d)) => {
                        Some(spin_up(vacuum_on, t, State::Navigating { goal: Goal::Pose(g), vacuum: true, then: Then::Plunge(d) }))
                    }
                    Some(Step::Push(g, d)) => {
                        vacuum_on = false;
                        let (mut g, mut d) = (g, d);
                        // The put-back push is re-planned from where the bowls actually are.
                        if let (Some((idx, planned)), Some(map)) = (&auto.restore, &i.map) {
                            if *idx == step_idx - 1 {
                                let world = world_of(map, i.objects.as_ref().unwrap_or(&ObjectMap::default()), pose_of(&pre_dock));
                                match replan_restore(&world, &auto.fp, planned) {
                                    Some(p) => {
                                        r2r::log_info!(log, "restore re-planned from the camera: push ({:.2}, {:.2}) {:.2} m (was {:.2} m)", p.pose.x, p.pose.y, p.dist, d);
                                        g = pose2(&p.pose);
                                        d = p.dist;
                                    }
                                    None => r2r::log_warn!(log, "restore: could not match the bowls to the camera's objects; using the planned push"),
                                }
                            }
                        }
                        Some(State::Navigating { goal: Goal::Pose(g), vacuum: false, then: Then::Push(d) })
                    }
                    Some(Step::Lane(a, b)) => {
                        // Get onto the lane start with the vacuum off, then clean along it.
                        vacuum_on = false;
                        Some(State::Navigating { goal: Goal::Pose(a), vacuum: false, then: Then::Follow(a, b) })
                    }
                }
            }
            State::VacuumSpinUp { until, next } => {
                vacuum_on = true;
                let running = i.vacuum.as_ref().is_some_and(|v| v.state == 2);
                if running || t > *until {
                    if !running {
                        r2r::log_warn!(log, "vacuum not RUNNING after spin-up: {:?}", i.vacuum.as_ref().map(|v| v.state));
                    }
                    Some((**next).clone())
                } else {
                    None
                }
            }
            State::Navigating { goal, vacuum, then } => {
                vacuum_on = *vacuum;
                match nav.poll(goal, t) {
                    NavResult::Pending => {
                        if i.bumped() {
                            stats_bumps += 1;
                            r2r::log_warn!(log, "bumper hit while navigating: backing off, skipping step");
                            nav.cancel();
                            Some(State::BackOff { start: pose.unwrap_or_default(), dist: 0.08, then: Box::new(State::NextStep) })
                        } else {
                            None
                        }
                    }
                    r => {
                        if r == NavResult::Failed {
                            r2r::log_warn!(log, "Nav2 failed on step {step_idx} ({goal:?}), skipping");
                        }
                        match (r, then) {
                            (NavResult::Succeeded, Then::Plunge(d)) => Some(State::Plunge {
                                line: match goal {
                                    Goal::Pose(g) => *g,
                                    Goal::Line(a, _) => *a,
                                },
                                start: pose.unwrap_or_default(),
                                dist: *d,
                                out: false,
                                until: t + d / PLUNGE_SPEED + 5.0,
                            }),
                            (NavResult::Succeeded, Then::Push(d)) => Some(State::Push {
                                line: match goal {
                                    Goal::Pose(g) => *g,
                                    Goal::Line(a, _) => *a,
                                },
                                start: pose.unwrap_or_default(),
                                dist: *d,
                                until: t + d / PUSH_SPEED + 10.0,
                            }),
                            (NavResult::Succeeded, Then::Inspect) => Some(State::Inspecting { until: t + INSPECT_S }),
                            (NavResult::Succeeded, Then::Sweep(a, b)) => {
                                Some(State::Navigating { goal: Goal::Line(*a, *b), vacuum: false, then: Then::Next })
                            }
                            (NavResult::Succeeded, Then::Follow(a, b)) => Some(spin_up(
                                vacuum_on,
                                t,
                                State::Navigating { goal: Goal::Line(*a, *b), vacuum: true, then: Then::Next },
                            )),
                            _ => Some(State::NextStep),
                        }
                    }
                }
            }
            State::Plunge { line, start, dist, out, until } => {
                toe_kick = true;
                vacuum_on = true;
                let p = pose.unwrap_or(*start);
                let travelled = p.dist(start);
                // A stalled wheel means we're pushing against something the
                // bumper doesn't cover (e.g. the cabinet face above the toe-kick).
                let stalled = i.drive.as_ref().is_some_and(|d| d.stall_left || d.stall_right);
                if !out {
                    if i.bumped() || stalled || travelled >= *dist || t > *until {
                        let why = if i.bumped() { " (bumper)" } else if stalled { " (stall)" } else { "" };
                        r2r::log_info!(log, "plunge: {travelled:.2} m in{why}");
                        Some(State::Plunge { line: *line, start: *start, dist: *dist, out: true, until: t + travelled / PLUNGE_SPEED + 5.0 })
                    } else {
                        // Steer onto the step's line: Nav2 only gets within its
                        // goal tolerance (a few cm, ~0.1 rad) of the start pose.
                        let r = line.relative(&p);
                        cmd = Some((PLUNGE_SPEED, (-4.0 * r.y - 2.0 * r.th).clamp(-0.5, 0.5)));
                        None
                    }
                } else if travelled < 0.03 || t > *until {
                    toe_kick = false;
                    Some(State::NextStep)
                } else {
                    cmd = Some((-PLUNGE_SPEED, 0.0));
                    None
                }
            }
            State::Push { line, start, dist, until } => {
                vacuum_on = false;
                let p = pose.unwrap_or(*start);
                let travelled = p.dist(start);
                let stalled = i.drive.as_ref().is_some_and(|d| d.stall_left || d.stall_right);
                if travelled >= *dist || stalled || t > *until {
                    let why = if stalled { " (stall: bowl stuck?)" } else if t > *until { " (timeout)" } else { "" };
                    r2r::log_info!(log, "push: {travelled:.2} m{why}");
                    Some(State::BackOff { start: p, dist: PUSH_BACKOFF, then: Box::new(State::NextStep) })
                } else {
                    let r = line.relative(&p);
                    cmd = Some((PUSH_SPEED, (-4.0 * r.y - 2.0 * r.th).clamp(-0.5, 0.5)));
                    None
                }
            }
            State::Inspecting { until } => {
                vacuum_on = false;
                // Only frames taken here count as having looked.
                let looked = i.objects.as_ref().is_some_and(|o| o.vision_t > *until - INSPECT_S + 1.0);
                (t > *until && looked).then_some(State::NextStep)
            }
            State::Decide => {
                vacuum_on = false;
                let soc_pct = soc.map(|s| s * 100.0);
                // Close the books on the hotspot that just finished.
                if let Some(run) = auto.active.take() {
                    let used = (run.start_soc - soc_pct.unwrap_or(run.start_soc)).max(0.0);
                    let left = i.objects.as_ref().map(|o| o.objectives().iter().filter(|b| run.rect.expand(0.1).contains(P2::new(b.at.x, b.at.y))).count()).unwrap_or(0);
                    auto.done += 1;
                    auto.area_m2 += run.covered_m2;
                    auto.pred_pct += run.pred_pct;
                    auto.actual_pct += used;
                    r2r::log_info!(
                        log,
                        "HOTSPOT done id={} area={:.3} m2 predicted={:.2} % actual={:.2} % time={:.0} s rice_left={}",
                        run.id, run.covered_m2, run.pred_pct, used, t - run.start_t, left
                    );
                    if left == 0 {
                        auto.attempts.remove(&run.key);
                    }
                }
                if let Some(g) = auto.last_explore.take() {
                    if pose.is_none_or(|p| p.dist(&Pose2 { x: g.x, y: g.y, th: 0.0 }) > 0.5) {
                        auto.failed_frontiers.push(g);
                    }
                }
                match (&i.map, pose, soc_pct) {
                    (Some(map), Some(p), Some(soc_pct)) => {
                        let slot = Slot::default();
                        let out = slot.0.clone();
                        let (map, objects) = (map.clone(), i.objects.clone().unwrap_or_default());
                        let (seen, blacklist, sched, fp, avoid) = (
                            Seen { grid: auto.seen.grid.clone(), seen: auto.seen.seen.clone() },
                            auto.blacklist.clone(),
                            auto.sched.clone(),
                            auto.fp.clone(),
                            auto.failed_frontiers.clone(),
                        );
                        let (here, pd) = (pose_of(&p), pose_of(&pre_dock));
                        std::thread::spawn(move || {
                            let d = decide(&Input { map: &map, objects: &objects, pose: here, soc_pct, seen: &seen, blacklist: &blacklist, sched: &sched, fp: &fp, pre_dock: pd, avoid: &avoid });
                            *out.lock().unwrap() = Some(d);
                        });
                        Some(State::Planning(slot))
                    }
                    _ => None, // waiting for the first map
                }
            }
            State::Planning(slot) => {
                let d = slot.0.lock().unwrap().take();
                match d {
                None => None,
                Some(d) => match d {
                    Decision::Hotspot(c) => {
                        let n = auto.attempts.entry(c.key).or_insert(0);
                        *n += 1;
                        if *n > MAX_ATTEMPTS {
                            r2r::log_warn!(log, "HOTSPOT incomplete id={}: rice is still there after {MAX_ATTEMPTS} tries; leaving it", c.hotspot.id);
                            auto.blacklist.insert(c.key);
                            auto.incomplete += 1;
                            Some(State::Decide)
                        } else {
                            let rank: Vec<String> = c.ranking.iter().map(|(id, v, cost, ratio)| format!("#{id}: {v:.3} m2 / {cost:.2} % = {ratio:.3}")).collect();
                            r2r::log_info!(
                                log,
                                "HOTSPOT start id={} attempt={} rect=({:.2},{:.2})-({:.2},{:.2}) area={:.3} m2 predicted={:.2} % (+{:.2} % home) ratio={:.3} m2/% steps={} pushes={} | ranking: {}",
                                c.hotspot.id, *n, c.hotspot.rect.x0, c.hotspot.rect.y0, c.hotspot.rect.x1, c.hotspot.rect.y1,
                                c.plan.covered_m2, c.scored.cost_pct, c.scored.return_pct, c.scored.ratio, c.plan.steps.len(), c.plan.pushes.len(), rank.join("; ")
                            );
                            let base = plan.len();
                            auto.restore = None;
                            for (k, st) in c.plan.steps.iter().enumerate() {
                                plan.push(convert(st));
                                if c.plan.restore.is_some() && matches!(st, PStep::Push(..)) && c.plan.steps[k + 1..].iter().all(|s| !matches!(s, PStep::Push(..))) {
                                    auto.restore = c.plan.restore.clone().map(|r| (base + k, r));
                                }
                            }
                            auto.active = Some(Run {
                                key: c.key,
                                id: c.hotspot.id,
                                rect: c.hotspot.rect,
                                start_t: t,
                                start_soc: soc.unwrap_or(0.0) * 100.0,
                                pred_pct: c.scored.cost_pct,
                                covered_m2: c.plan.covered_m2,
                            });
                            Some(State::NextStep)
                        }
                    }
                    Decision::Explore(g) => {
                        r2r::log_info!(log, "EXPLORE to ({:.2}, {:.2}) [map]", g.x, g.y);
                        auto.last_explore = Some(g.p());
                        plan.push(Step::Nav(pose2(&g)));
                        Some(State::NextStep)
                    }
                    Decision::Sweep(a, b) => {
                        let key = ((a.x / 0.25).round() as i32, (a.y / 0.25).round() as i32);
                        let tries = auto.sweep_tries.entry(key).or_insert(0);
                        *tries += 1;
                        if *tries > 2 {
                            // Could not drive it twice: stop asking for this lane.
                            let n = (a.p().dist(&b.p()) / 0.05) as usize + 1;
                            for k in 0..=n {
                                let f = k as f64 / n as f64;
                                auto.seen.mark(Pose::new(a.x + (b.x - a.x) * f, a.y + (b.y - a.y) * f, a.yaw_deg));
                            }
                            r2r::log_warn!(log, "SWEEP ({:.2}, {:.2}) → ({:.2}, {:.2}) failed twice: treating it as seen", a.x, a.y, b.x, b.y);
                            Some(State::Decide)
                        } else {
                            r2r::log_info!(log, "SWEEP ({:.2}, {:.2}) → ({:.2}, {:.2}) [map]", a.x, a.y, b.x, b.y);
                            plan.push(Step::Sweep(pose2(&a), pose2(&b)));
                            Some(State::NextStep)
                        }
                    }
                    Decision::Done(why) => {
                        r2r::log_info!(log, "DONE: {why}");
                        plan.push(Step::Dock);
                        Some(State::NextStep)
                    }
                }
                }
            }
            State::BackOff { start, dist, then } => {
                let p = pose.unwrap_or(*start);
                if p.dist(start) >= *dist || i.drive.as_ref().is_some_and(|d| d.cliff_block) {
                    Some((**then).clone())
                } else {
                    cmd = Some((-0.08, 0.0));
                    None
                }
            }
            State::Return { attempt } => {
                mode = MODE_RETURN;
                vacuum_on = false;
                toe_kick = false;
                match nav.poll(&Goal::Pose(pre_dock), t) {
                    NavResult::Pending => None,
                    r => {
                        if r == NavResult::Succeeded || *attempt >= 2 {
                            Some(State::DockApproach { attempt: *attempt, since: t, bumped_at: None })
                        } else {
                            Some(State::Return { attempt: attempt + 1 })
                        }
                    }
                }
            }
            State::DockApproach { attempt, since, bumped_at } => {
                docking = true;
                if i.docked() {
                    r2r::log_info!(log, "docked (attempt {})", attempt + 1);
                    Some(State::Docked { since: t, saved: false })
                } else if bumped_at.is_some_and(|b| t - b > 2.0) || t - since > 20.0 {
                    if *attempt >= 3 {
                        Some(State::Fault("could not dock".into()))
                    } else {
                        r2r::log_warn!(log, "dock attempt {} missed, retrying", attempt + 1);
                        docking = false;
                        Some(State::BackOff {
                            start: pose.unwrap_or_default(),
                            dist: 0.25,
                            then: Box::new(State::Return { attempt: attempt + 1 }),
                        })
                    }
                } else if i.bumped() || bumped_at.is_some() {
                    // Pushed against the dock: hold still and wait for the charger.
                    Some(State::DockApproach { attempt: *attempt, since: *since, bumped_at: bumped_at.or(Some(t)) })
                        .filter(|_| bumped_at.is_none())
                } else if let Some(p) = pose {
                    // Follow the dock's centre line: lateral + heading error in the dock frame.
                    let r = dock_pose.relative(&p);
                    let w = (-3.0 * r.y - 2.0 * r.th).clamp(-0.6, 0.6);
                    cmd = Some((DOCK_SPEED, w));
                    None
                } else {
                    None
                }
            }
            State::Docked { since, saved } => {
                mode = MODE_DOCKED;
                docking = true;
                vacuum_on = false;
                armed = false;
                let charging = i.power.as_ref().is_some_and(|p| p.charge_state == 1 || p.charge_state == 2 || p.charge_state == 3);
                if !*saved && t - since < 0.15 {
                    // The 10 W Qi charger (A-P18) can't carry the Pi + Nano +
                    // lidar (~14 W): drop the Nano rail while docked.
                    let _ = p_pwr.publish(&rb::PowerCmd { request: 4, wake_in_min: 0 });
                }
                if !*saved && (charging || t - since > 5.0) {
                    std::fs::create_dir_all(&map_dir).ok();
                    let base = format!("{map_dir}/home");
                    let done = save_done.clone();
                    let (f1, f2) = (
                        serialize.request(&r2r::slam_toolbox::srv::SerializePoseGraph::Request { filename: base.clone() }),
                        save_map.request(&r2r::slam_toolbox::srv::SaveMap::Request { name: std_msg::String { data: base.clone() } }),
                    );
                    match (f1, f2) {
                        (Ok(f1), Ok(f2)) => {
                            sp.spawn_local(async move {
                                let a = f1.await.map(|r| r.result == 0).unwrap_or(false);
                                let b = f2.await.map(|r| r.result == 0).unwrap_or(false);
                                *done.borrow_mut() = Some(a && b);
                            })?;
                        }
                        _ => *save_done.borrow_mut() = Some(false),
                    }
                    r2r::log_info!(log, "charging: {charging}; saving map to {base}.*");
                    Some(State::Docked { since: *since, saved: true })
                } else if *saved && save_done.borrow().is_some() {
                    let ok = save_done.borrow().unwrap();
                    r2r::log_info!(log, "map saved: {ok}");
                    if ok && power_down {
                        let _ = p_pwr.publish(&rb::PowerCmd { request: 1, wake_in_min: 0 });
                    }
                    let soc = soc.unwrap_or(f64::NAN) * 100.0;
                    if auto.on {
                        r2r::log_info!(
                            log,
                            "VISION SUMMARY stops={vision_stops} stopped={vision_stopped_s:.1} s gave_up={vision_gave_up}"
                        );
                        r2r::log_info!(
                            log,
                            "AUTO SUMMARY hotspots_done={} incomplete={} area={:.3} m2 predicted={:.2} % actual={:.2} % ratio={:.3} m2/%",
                            auto.done, auto.incomplete, auto.area_m2, auto.pred_pct, auto.actual_pct, auto.area_m2 / auto.actual_pct.max(1e-6)
                        );
                    }
                    r2r::log_info!(log, "MISSION COMPLETE: docked, battery {soc:.0} %, bumper backoffs {stats_bumps}");
                    Some(State::Done)
                } else {
                    None
                }
            }
            State::Done => {
                mode = MODE_DOCKED;
                armed = false;
                vacuum_on = false;
                None
            }
            State::Fault(why) => {
                mode = MODE_FAULT;
                armed = false;
                vacuum_on = false;
                if nav.active() {
                    r2r::log_error!(log, "FAULT: {why}");
                    nav.cancel();
                }
                None
            }
        }
        };
        drop(i);
        if let Some(n) = next {
            state = n;
        }

        // ---------------------------------------------------- outputs
        if let Some((v, w)) = cmd {
            let mut tw = geo::Twist::default();
            tw.linear.x = v;
            tw.angular.z = w;
            let _ = p_cmd.publish(&tw);
        }
        let _ = p_sys.publish(&rb::SystemState { mode, armed, docking, toe_kick_approach: toe_kick });
        let _ = p_vac.publish(&rb::VacuumCmd { run: vacuum_on, fan_percent: 100, light_percent: if vacuum_on { 50 } else { 0 } });
        let (pattern, color) = match &state {
            State::Fault(_) => (3, 4),
            State::Docked { .. } | State::Done => (4, 1),
            State::Return { .. } | State::DockApproach { .. } => (2, 2),
            _ if vacuum_on => (1, 5),
            _ => (1, 0),
        };
        let _ = p_ind.publish(&rb::IndicatorCmd { led_pattern: pattern, led_color: color, buzzer: 0 });
        let txt = match &state {
            State::Fault(w) => format!("FAULT: {w}"),
            s => format!("{}", format!("{s:?}").split([' ', '{', '(']).next().unwrap_or("")),
        };
        if txt != last_state_txt {
            r2r::log_info!(log, "state → {txt} (step {step_idx}/{})", plan.len());
            last_state_txt = txt.clone();
        }
        let _ = p_state.publish(&std_msg::String { data: format!("{txt} step={step_idx}/{} vacuum={vacuum_on}", plan.len()) });
    }
}

/// Spin the fan up before a cleaning move (unless already running).
fn spin_up(vacuum_on: bool, t: f64, next: State) -> State {
    if vacuum_on { next } else { State::VacuumSpinUp { until: t + 3.0, next: Box::new(next) } }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn plan_converts_world_to_map() {
        let p = load_plan("origin -1.825 -1.0 180\nnav -1.425 -1.0 180\nclean 0 0 90\ndock\n").unwrap();
        match p[0] {
            // 0.4 m out from the dock along its heading = 0.4 m "behind" in the map frame.
            Step::Nav(g) => assert!((g.x + 0.4).abs() < 1e-9 && g.y.abs() < 1e-9 && g.th.abs() < 1e-9, "{g:?}"),
            _ => panic!(),
        }
        match p[1] {
            Step::Clean(g) => {
                assert!((g.x + 1.825).abs() < 1e-9 && (g.y + 1.0).abs() < 1e-9);
                assert!((g.th + PI / 2.0).abs() < 1e-9);
            }
            _ => panic!(),
        }
        assert!(matches!(p[2], Step::Dock));
    }

    /// Every shipped plan file parses (catches typos in the kitchen plans).
    #[test]
    fn shipped_plans_parse() {
        let dir = concat!(env!("CARGO_MANIFEST_DIR"), "/../../ros2_ws/src/ricebot_bringup/config");
        let mut n = 0;
        for e in std::fs::read_dir(dir).unwrap() {
            let path = e.unwrap().path();
            if path.extension().is_some_and(|x| x == "txt") {
                let steps = load_plan(&std::fs::read_to_string(&path).unwrap())
                    .unwrap_or_else(|err| panic!("{}: {err}", path.display()));
                assert!(matches!(steps.last(), Some(Step::Dock)), "{} must end with dock", path.display());
                n += 1;
            }
        }
        assert!(n >= 2, "found {n} plans");
    }

    #[test]
    fn pose_algebra() {
        let a = Pose2 { x: 1.0, y: 2.0, th: 0.5 };
        let b = Pose2 { x: -0.3, y: 0.7, th: -1.2 };
        let r = a.relative(&a.compose(&b));
        assert!((r.x - b.x).abs() < 1e-9 && (r.y - b.y).abs() < 1e-9 && (r.th - b.th).abs() < 1e-9);
    }
}
