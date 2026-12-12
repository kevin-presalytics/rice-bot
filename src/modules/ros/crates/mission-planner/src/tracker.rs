//! Detections -> tracks (ADR 0009 §2-4). Plain Rust: no ROS, no sockets.
use crate::assign::hungarian;
use crate::kalman;
use crate::objects::*;
use crate::world::Category;
use serde::Deserialize;

/// One datagram from the Nano (or its sim): ADR 0002's packet, as JSON.
#[derive(Debug, Deserialize)]
pub struct Packet {
    pub t: f64,
    pub w: f64,
    pub h: f64,
    pub dets: Vec<Det>,
}

#[derive(Debug, Clone, Deserialize)]
pub struct Det {
    pub cls: String,
    pub conf: f64,
    pub boxp: Option<[f64; 4]>,
    #[serde(rename = "box")]
    pub bx: Option<[f64; 4]>,
}

/// Where the camera is on the robot (`robot*.yaml` `camera:`).
#[derive(Clone, Debug)]
pub struct Camera {
    pub x: f64,
    pub z: f64,
    pub pitch: f64,
    pub hfov: f64,
    pub w: f64,
    pub h: f64,
}

impl Camera {
    pub fn single_level() -> Self {
        Camera { x: 0.034, z: 0.058, pitch: 0.1745, hfov: 2.0944, w: 1280.0, h: 720.0 }
    }
    fn f(&self) -> f64 {
        (self.w / 2.0) / (self.hfov / 2.0).tan()
    }
    /// The floor point (robot frame) under a pixel, if the pixel looks at the floor.
    pub fn floor_point(&self, u: f64, v: f64) -> Option<(f64, f64)> {
        let (xo, yo) = ((u - self.w / 2.0) / self.f(), (v - self.h / 2.0) / self.f());
        let (sp, cp) = self.pitch.sin_cos();
        let d = (cp - yo * sp, -xo, -sp - yo * cp);
        if d.2 >= -1e-6 {
            return None;
        }
        let t = self.z / -d.2;
        Some((self.x + t * d.0, t * d.1))
    }
}

#[derive(Clone, Copy, Debug, Default)]
pub struct RobotPose {
    pub x: f64,
    pub y: f64,
    pub th: f64,
}

struct Class {
    category: Category,
    /// Footprint: circle radius, or half-extents.
    r: f64,
    hw: f64,
    hd: f64,
    /// From the near floor edge the camera sees to the object's centre.
    offset: f64,
    /// Farthest range at which a missing detection counts as evidence (m).
    reliable: f64,
}

fn class_of(cls: &str) -> Class {
    match cls {
        "rice_patch" => Class { category: Category::Objective, r: 0.045, hw: 0.0, hd: 0.0, offset: 0.03, reliable: 0.38 },
        "dog_bowl" => Class { category: Category::Movable, r: 0.09, hw: 0.0, hd: 0.0, offset: 0.09, reliable: 0.7 },
        "chair" => Class { category: Category::SemiStatic, r: 0.0, hw: 0.21, hd: 0.21, offset: 0.21, reliable: 0.7 },
        "table" => Class { category: Category::SemiStatic, r: 0.0, hw: 0.6, hd: 0.4, offset: 0.4, reliable: 0.7 },
        _ => Class { category: Category::Unknown, r: 0.08, hw: 0.0, hd: 0.0, offset: 0.08, reliable: 0.7 },
    }
}

#[derive(Clone, Debug)]
pub struct Params {
    /// At or above: the detector's class is believed.
    pub accept: f64,
    /// Same, for rice: a wrong guess costs one pass over empty floor, so believe it sooner (ADR 0009 §2, ASSUMED).
    pub accept_objective: f64,
    /// Observations needed before the planner may rely on a track.
    pub confirm_obs: u32,
    /// Frames in a row a track is expected in view and missing before it is dropped.
    pub drop_after_misses: u32,
    /// Nearest and widest the camera usefully sees the floor (m, deg half-angle).
    pub near: f64,
    pub half_angle_deg: f64,
}

impl Default for Params {
    fn default() -> Self {
        Params { accept: 0.60, accept_objective: 0.20, confirm_obs: 3, drop_after_misses: 5, near: 0.15, half_angle_deg: 40.0 }
    }
}

#[derive(Debug)]
struct Entry {
    t: Track,
    misses: u32,
    unconfirmed_since: f64,
    /// Loaded from an earlier run and not yet seen in this one.
    prior: bool,
}

#[derive(Default)]
pub struct Tracker {
    pub p: Params,
    entries: Vec<Entry>,
    next_id: u32,
    pub weak_seen: u32,
    /// Movable objects no longer where they were: waiting to be recognised somewhere else.
    lost: Vec<Entry>,
    /// Pairs of ids detected in the same frame: certainly two different things.
    together: std::collections::HashSet<(u32, u32)>,
    next_reconcile: f64,
    vision_t: f64,
}

/// Recent robot poses, so a detection is projected from where the robot was when the frame was
/// captured, not from where it is when the answer arrives (ADR 0011 §4).
#[derive(Default)]
pub struct PoseHistory {
    poses: std::collections::VecDeque<(f64, RobotPose)>,
}

impl PoseHistory {
    const SPAN_S: f64 = 10.0;
    /// A frame stamped this far past the newest pose still uses the newest pose.
    const AHEAD_S: f64 = 0.2;

    pub fn push(&mut self, t: f64, p: RobotPose) {
        if self.poses.back().is_some_and(|(last, _)| t < *last) {
            self.poses.clear(); // the clock restarted
        }
        self.poses.push_back((t, p));
        while self.poses.front().is_some_and(|(old, _)| t - old > Self::SPAN_S) {
            self.poses.pop_front();
        }
    }

    /// The pose at `t`, interpolated; `None` if `t` is outside what is remembered.
    pub fn at(&self, t: f64) -> Option<RobotPose> {
        let i = self.poses.partition_point(|(s, _)| *s < t);
        if i == self.poses.len() {
            let (s, p) = self.poses.back()?;
            return (t - s <= Self::AHEAD_S).then_some(*p);
        }
        let (t1, b) = self.poses[i];
        if i == 0 {
            return (t1 == t).then_some(b);
        }
        let (t0, a) = self.poses[i - 1];
        let f = (t - t0) / (t1 - t0).max(1e-9);
        let turn = (b.th - a.th).sin().atan2((b.th - a.th).cos());
        Some(RobotPose { x: a.x + f * (b.x - a.x), y: a.y + f * (b.y - a.y), th: a.th + f * turn })
    }
}

/// Squared Mahalanobis distance above which a sighting is not that track (χ², 2 dof, 99 %).
const GATE_D2: f64 = 9.21;
const NEVER: f64 = 1e9;
/// Farthest a vanished object is believed to have gone (m).
const MAX_MOVE: f64 = 1.5;

fn pair(a: u32, b: u32) -> (u32, u32) {
    (a.min(b), a.max(b))
}

/// How much an object may drift, m² per second: bowls get pushed, the rest stay.
fn process_noise(c: Category) -> f64 {
    match c {
        Category::Movable => 5e-4,
        Category::Objective => 1e-6,
        _ => 1e-5,
    }
}

struct Sighting<'a> {
    cls: &'a str,
    conf: f64,
    category: Category,
    known: bool,
    class: Class,
    z: [f64; 2],
    r: kalman::Cov,
}

impl Sighting<'_> {
    fn cost(&self, t: &Track) -> f64 {
        // Which tracks this could be, and a handicap for the less likely kind.
        let handicap = if self.known {
            if t.category != self.category {
                return NEVER;
            }
            0.0
        } else if t.category == Category::Unknown {
            1.0
        } else if t.class == self.cls {
            0.0
        } else {
            return NEVER;
        };
        // A very uncertain sighting must not reach across the room.
        let reach = match t.category {
            Category::Objective => 0.25,
            Category::SemiStatic => 0.6,
            _ => 0.45,
        };
        if (t.x - self.z[0]).hypot(t.y - self.z[1]) > reach {
            return NEVER;
        }
        let d2 = kalman::distance2([t.x, t.y], t.cov, self.z, self.r);
        if d2 < GATE_D2 { (d2 + handicap).min(GATE_D2 - 1e-3) } else { NEVER }
    }
}

fn to_map(p: &RobotPose, r: (f64, f64)) -> (f64, f64) {
    let (s, c) = p.th.sin_cos();
    (p.x + c * r.0 - s * r.1, p.y + s * r.0 + c * r.1)
}

impl Tracker {
    pub fn new(p: Params) -> Self {
        Tracker { p, ..Default::default() }
    }

    pub fn map(&self, t: f64) -> ObjectMap {
        ObjectMap { t, vision_t: self.vision_t, tracks: self.entries.iter().map(|e| e.t.clone()).collect() }
    }

    /// Objects saved by an earlier run: believed, but loosely, until seen again (or seen to be gone).
    pub fn load(&mut self, tracks: Vec<Track>) {
        for mut t in tracks {
            self.next_id = self.next_id.max(t.id + 1);
            t.confirmed = true;
            let slack: f64 = match t.category {
                Category::Movable => 0.20,
                Category::Fixture => 0.03,
                _ => 0.12,
            };
            t.cov = [t.cov[0] + slack * slack, t.cov[1], t.cov[2] + slack * slack];
            // This run's clock starts again.
            (t.first_seen, t.last_seen) = (-1.0, -1.0);
            self.entries.push(Entry { t, misses: 0, unconfirmed_since: 0.0, prior: true });
        }
    }

    /// The slower layer above per-frame matching (ADR 0009 §4): the same thing under two ids.
    fn reconcile(&mut self) {
        // 1. Duplicates: tracks that cannot be told apart and were never seen at the same time.
        let mut i = 0;
        while i < self.entries.len() {
            let mut j = i + 1;
            while j < self.entries.len() {
                let (a, b) = (&self.entries[i].t, &self.entries[j].t);
                let same_kind = a.confirmed && b.confirmed && a.category == b.category && a.class == b.class;
                // Closer than two such things could physically sit.
                let near = match a.category {
                    Category::Objective => 0.08,
                    Category::SemiStatic => 0.35,
                    _ => 0.14,
                };
                if same_kind
                    && !self.together.contains(&pair(a.id, b.id))
                    && (a.x - b.x).hypot(a.y - b.y) < near
                    && kalman::distance2([a.x, a.y], a.cov, [b.x, b.y], b.cov) < GATE_D2
                {
                    let dup = self.entries.remove(j);
                    // Keep the older identity.
                    if dup.t.id < self.entries[i].t.id {
                        self.entries[i].t.id = dup.t.id;
                        self.entries[i].t.home = dup.t.home;
                    }
                    let k = &mut self.entries[i];
                    let mut x = [k.t.x, k.t.y];
                    kalman::update(&mut x, &mut k.t.cov, [dup.t.x, dup.t.y], dup.t.cov, 0.0);
                    (k.t.x, k.t.y) = (x[0], x[1]);
                    k.t.n_obs += dup.t.n_obs;
                    k.t.last_seen = k.t.last_seen.max(dup.t.last_seen);
                    k.prior &= dup.prior;
                } else {
                    j += 1;
                }
            }
            i += 1;
        }
        // 2. Moves: something that vanished, and the same class turning up where it was not before.
        if self.lost.is_empty() {
            return;
        }
        let m = self.entries.len();
        let cost: Vec<Vec<f64>> = self
            .lost
            .iter()
            .enumerate()
            .map(|(i, l)| {
                let mut row: Vec<f64> = self
                    .entries
                    .iter()
                    .map(|e| {
                        let dist = (e.t.x - l.t.x).hypot(e.t.y - l.t.y);
                        let new_here = e.t.confirmed && !e.prior && e.t.first_seen > l.t.last_seen;
                        if new_here && e.t.class == l.t.class && !self.together.contains(&pair(e.t.id, l.t.id)) && dist <= MAX_MOVE {
                            dist
                        } else {
                            NEVER
                        }
                    })
                    .collect();
                row.extend((0..self.lost.len()).map(|k| if k == i { MAX_MOVE + 1.0 } else { NEVER }));
                row
            })
            .collect();
        let assigned = hungarian(&cost);
        let mut found = vec![false; self.lost.len()];
        for (i, l) in self.lost.iter().enumerate() {
            let j = assigned[i];
            if j < m && cost[i][j] <= MAX_MOVE {
                let e = &mut self.entries[j];
                e.t.id = l.t.id;
                // Moved during this run (a push): home is where it was. Moved between runs: home is here.
                if !l.prior {
                    e.t.home = l.t.home;
                }
                found[i] = true;
            }
        }
        let mut k = 0;
        self.lost.retain(|_| {
            k += 1;
            !found[k - 1]
        });
    }

    pub fn update(&mut self, pkt: &Packet, pose: &RobotPose, cam: &Camera, now: f64) {
        self.vision_t = pkt.t;
        let mut hit = vec![false; self.entries.len()];
        // 1. Every detection as a sighting on the map, with its uncertainty.
        let mut seen = vec![];
        for d in &pkt.dets {
            let Some(b) = d.bx.or(d.boxp) else { continue };
            let Some(g) = cam.floor_point((b[0] + b[2]) / 2.0, b[3]) else { continue };
            let cl = class_of(&d.cls);
            let need = if cl.category == Category::Objective { self.p.accept_objective } else { self.p.accept };
            let known = d.conf >= need && cl.category != Category::Unknown;
            let (category, cl) = if known { (cl.category, cl) } else { (Category::Unknown, class_of("unlabelled")) };
            // Ground point -> centre of the object: `offset` further along the line of sight, in the map frame.
            let (gx, gy) = to_map(pose, g);
            let (cx0, cy0) = to_map(pose, (cam.x, 0.0));
            let range = (gx - cx0).hypot(gy - cy0).max(1e-6);
            let bearing = (gy - cy0).atan2(gx - cx0);
            let z = [gx + bearing.cos() * cl.offset, gy + bearing.sin() * cl.offset];
            let r = kalman::measurement(range, cam.z, cam.f(), bearing, cl.offset);
            if !known {
                self.weak_seen += 1;
            }
            seen.push(Sighting { cls: &d.cls, conf: d.conf, category, known, class: cl, z, r });
        }
        // 2. Assign sightings to tracks, all at once: each track takes at most one per frame. The extra
        //    columns are "none of them", at the price of the gate, so a poor match starts a new track.
        let (n, m) = (seen.len(), self.entries.len());
        let cost: Vec<Vec<f64>> = seen
            .iter()
            .enumerate()
            .map(|(i, s)| {
                let mut row: Vec<f64> = self.entries.iter().map(|e| s.cost(&e.t)).collect();
                row.extend((0..n).map(|k| if k == i { GATE_D2 } else { NEVER }));
                row
            })
            .collect();
        let assigned = hungarian(&cost);
        // 3. Update the matched tracks; the rest are new.
        for (i, s) in seen.iter().enumerate() {
            let j = assigned[i];
            if j < m && cost[i][j] < GATE_D2 {
                let e = &mut self.entries[j];
                e.misses = 0;
                hit[j] = true;
                if e.prior {
                    e.prior = false;
                    e.t.first_seen = -1.0;
                    if e.t.home.is_some() {
                        e.t.home = Some(s.z);
                    }
                }
                // A weak look at something already identified keeps it alive, nothing more.
                if !s.known && e.t.category != Category::Unknown {
                    e.t.last_seen = now;
                    continue;
                }
                let q = process_noise(e.t.category) * (now - e.t.last_seen).max(0.0);
                let mut x = [e.t.x, e.t.y];
                kalman::update(&mut x, &mut e.t.cov, s.z, s.r, q);
                (e.t.x, e.t.y) = (x[0], x[1]);
                e.t.conf = 0.7 * e.t.conf + 0.3 * s.conf;
                e.t.n_obs += 1;
                e.t.last_seen = now;
                if s.known {
                    e.t.class = s.cls.to_string();
                }
            } else {
                let id = self.next_id;
                self.next_id += 1;
                let t = Track {
                    id,
                    class: s.cls.to_string(),
                    category: s.category,
                    x: s.z[0],
                    y: s.z[1],
                    cov: s.r,
                    r: s.class.r,
                    hw: s.class.hw,
                    hd: s.class.hd,
                    conf: s.conf,
                    n_obs: 1,
                    first_seen: now,
                    last_seen: now,
                    home: (s.category == Category::Movable).then_some(s.z),
                    confirmed: false,
                };
                self.entries.push(Entry { t, misses: 0, unconfirmed_since: now, prior: false });
                hit.push(true);
            }
        }
        let ids: Vec<u32> = self.entries.iter().zip(&hit).filter(|(_, h)| **h).map(|(e, _)| e.t.id).collect();
        for (k, a) in ids.iter().enumerate() {
            for b in &ids[k + 1..] {
                self.together.insert(pair(*a, *b));
            }
        }
        // Evidence of absence: in view, close enough to be sure, and not detected.
        for (i, e) in self.entries.iter_mut().enumerate() {
            let cl = class_of(&e.t.class);
            if hit.get(i).copied().unwrap_or(false) {
                continue;
            }
            let reliable = if e.t.category == Category::Unknown { 0.7 } else { cl.reliable };
            let (dx, dy) = (e.t.x - pose.x, e.t.y - pose.y);
            let (s, c) = pose.th.sin_cos();
            let (fwd, lat) = (c * dx + s * dy, -s * dx + c * dy);
            let in_view = fwd >= self.p.near && fwd <= reliable && lat.abs() <= fwd * self.p.half_angle_deg.to_radians().tan();
            // Things remembered from an earlier run must show up again, whatever they are.
            if in_view && e.t.confirmed && (e.prior || matches!(e.t.category, Category::Objective | Category::Movable)) {
                e.misses += 1;
            }
        }
        let drop = self.p.drop_after_misses;
        let confirm = self.p.confirm_obs;
        for e in self.entries.iter_mut() {
            if !e.t.confirmed && e.t.n_obs >= confirm && (e.t.conf >= self.p.accept_objective.min(self.p.accept) || e.t.category == Category::Unknown) {
                e.t.confirmed = true;
                if e.t.home.is_some() {
                    e.t.home = Some([e.t.x, e.t.y]);
                }
            }
        }
        // Confirmed tracks that were expected in view and missed for `drop` frames are gone; unconfirmed
        // ones that were seen once and never again (false alarms) are dropped after a few seconds.
        let (gone, kept): (Vec<Entry>, Vec<Entry>) = std::mem::take(&mut self.entries)
            .into_iter()
            .partition(|e| e.misses >= drop || (!e.t.confirmed && now - e.unconfirmed_since >= 4.0));
        self.entries = kept;
        self.lost.extend(gone.into_iter().filter(|e| e.t.confirmed && e.t.category == Category::Movable));
        // Ghosts: an "unknown" guess at a class that has since been identified right there.
        let identified: Vec<(String, f64, f64)> = self
            .entries
            .iter()
            .filter(|e| e.t.confirmed && e.t.category != Category::Unknown)
            .map(|e| (e.t.class.clone(), e.t.x, e.t.y))
            .collect();
        self.entries.retain(|e| {
            e.t.category != Category::Unknown || !identified.iter().any(|(c, x, y)| *c == e.t.class && (x - e.t.x).hypot(y - e.t.y) < 0.5)
        });
        if now >= self.next_reconcile {
            self.next_reconcile = now + 1.0;
            self.reconcile();
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn cam() -> Camera {
        Camera::single_level()
    }

    /// A box whose bottom centre is the pixel for floor point (x, y) ahead of the axle.
    fn pixel_for(cam: &Camera, x: f64, y: f64) -> (f64, f64) {
        let (fwd, left) = (x - cam.x, y);
        let (sp, cp) = cam.pitch.sin_cos();
        // camera frame: forward axis (cp,0,-sp), floor point at height -z
        let (vx, vz) = (fwd, -cam.z);
        let zo = vx * cp - vz * sp;
        let yo = -(vx * sp + vz * cp);
        let f = cam.f();
        (cam.w / 2.0 + f * (-left) / zo, cam.h / 2.0 + f * yo / zo)
    }

    fn det(cam: &Camera, cls: &str, conf: f64, x: f64, y: f64) -> Det {
        let (u, v) = pixel_for(cam, x, y);
        Det { cls: cls.into(), conf, boxp: None, bx: Some([u - 20.0, v - 10.0, u + 20.0, v]) }
    }

    fn pkt(dets: Vec<Det>) -> Packet {
        Packet { t: 0.0, w: 1280.0, h: 720.0, dets }
    }

    #[test]
    fn a_frame_is_projected_from_the_pose_at_its_capture_time() {
        let mut h = PoseHistory::default();
        h.push(1.0, RobotPose { x: 0.0, y: 0.0, th: 3.1 });
        h.push(2.0, RobotPose { x: 1.0, y: 0.0, th: -3.1 });
        let p = h.at(1.5).unwrap();
        assert!((p.x - 0.5).abs() < 1e-9);
        assert!(p.th.abs() > 3.1, "turns the short way through 180°, got {}", p.th);
        assert!(h.at(0.5).is_none(), "older than the history");
        assert!(h.at(2.1).is_some() && h.at(3.0).is_none());
    }

    #[test]
    fn two_rice_patches_in_one_frame_stay_two_tracks() {
        let cam = cam();
        let mut tr = Tracker::new(Params::default());
        let pose = RobotPose::default();
        for k in 0..6 {
            let p = pkt(vec![det(&cam, "rice_patch", 0.8, 0.35, 0.05), det(&cam, "rice_patch", 0.8, 0.35, -0.05)]);
            tr.update(&p, &pose, &cam, k as f64 * 0.2);
        }
        let m = tr.map(1.2);
        assert_eq!(m.tracks.len(), 2, "{:?}", m.tracks);
        assert!(m.tracks.iter().all(|t| t.n_obs == 6));
    }

    fn look(tr: &mut Tracker, dets: &[(&str, f64, f64)], pose: RobotPose, from: usize, frames: usize) {
        let cam = cam();
        for k in from..from + frames {
            let p = pkt(dets.iter().map(|(c, x, y)| det(&cam, c, 0.9, *x, *y)).collect());
            tr.update(&p, &pose, &cam, k as f64 * 0.2);
        }
    }

    #[test]
    fn a_bowl_that_moves_keeps_its_name_and_home() {
        let mut tr = Tracker::new(Params::default());
        let here = RobotPose::default();
        look(&mut tr, &[("dog_bowl", 0.45, 0.0)], here, 0, 6);
        let before = tr.map(1.0).tracks[0].clone();
        // Gone from there (while we look), then found well beyond the matching reach.
        look(&mut tr, &[], here, 6, 8);
        assert!(tr.map(3.0).tracks.is_empty(), "no longer an obstacle at the old spot");
        let turned = RobotPose { x: 0.0, y: 0.0, th: 1.57 };
        look(&mut tr, &[("dog_bowl", 0.45, 0.0)], turned, 20, 12);
        let m = tr.map(7.0);
        assert_eq!(m.tracks.len(), 1);
        assert_eq!(m.tracks[0].id, before.id);
        assert_eq!(m.tracks[0].home, before.home);
        assert!(m.tracks[0].y > 0.4, "{:?}", m.tracks[0]);
    }

    #[test]
    fn two_names_for_one_thing_are_merged_but_two_seen_together_are_not() {
        let mut tr = Tracker::new(Params::default());
        let here = RobotPose::default();
        look(&mut tr, &[("rice_patch", 0.35, 0.0)], here, 0, 6);
        let mut dup = tr.map(1.0).tracks[0].clone();
        dup.id = 99;
        dup.x += 0.02;
        tr.entries.push(Entry { t: dup, misses: 0, unconfirmed_since: 0.0, prior: false });
        tr.reconcile();
        assert_eq!(tr.map(1.0).tracks.len(), 1);
        let mut tr = Tracker::new(Params::default());
        look(&mut tr, &[("rice_patch", 0.35, 0.03), ("rice_patch", 0.35, -0.03)], here, 0, 12);
        assert_eq!(tr.map(3.0).tracks.len(), 2);
    }

    #[test]
    fn objects_from_the_last_run_are_found_again_or_retired() {
        let mut first = Tracker::new(Params::default());
        let here = RobotPose::default();
        look(&mut first, &[("chair", 0.5, 0.15), ("dog_bowl", 0.45, -0.1)], here, 0, 6);
        let saved = first.map(1.0).tracks;
        let bowl = saved.iter().find(|t| t.class == "dog_bowl").unwrap().id;
        let mut next = Tracker::new(Params::default());
        next.load(saved);
        // The bowl is 10 cm further on; the chair has been taken away.
        look(&mut next, &[("dog_bowl", 0.55, -0.1)], here, 0, 20);
        let m = next.map(4.0);
        assert_eq!(m.tracks.len(), 1, "{:?}", m.tracks);
        assert_eq!(m.tracks[0].id, bowl);
        let home = m.tracks[0].home.unwrap();
        assert!((home[0] - m.tracks[0].x).abs() < 0.05, "home is where it is this run: {home:?} {:?}", m.tracks[0]);
    }

    #[test]
    fn a_pixel_goes_back_to_the_floor_point_it_came_from() {
        let c = cam();
        for (x, y) in [(0.3, 0.0), (0.5, 0.2), (0.25, -0.15)] {
            let (u, v) = pixel_for(&c, x, y);
            let (rx, ry) = c.floor_point(u, v).unwrap();
            assert!((rx - x).abs() < 1e-6 && (ry - y).abs() < 1e-6, "{rx},{ry}");
        }
    }

    #[test]
    fn a_bowl_seen_three_times_becomes_a_movable_track_with_a_home() {
        let c = cam();
        let mut t = Tracker::new(Params::default());
        let pose = RobotPose { x: 0.0, y: 0.0, th: 0.0 };
        for k in 0..3 {
            t.update(&pkt(vec![det(&c, "dog_bowl", 0.9, 0.4, 0.0)]), &pose, &c, k as f64 * 0.2);
        }
        let m = t.map(1.0);
        assert_eq!(m.tracks.len(), 1);
        let b = &m.tracks[0];
        assert!(b.confirmed && b.category == Category::Movable);
        // Centre is one bowl radius beyond the nearest floor point.
        assert!((b.x - 0.49).abs() < 0.02 && b.y.abs() < 0.02, "{b:?}");
        assert_eq!(b.home.map(|h| (h[0] * 100.0).round()), Some((b.x * 100.0).round()));
        assert_eq!(m.obstacles().len(), 1);
    }

    #[test]
    fn rice_that_vanishes_while_in_view_is_dropped() {
        let c = cam();
        let mut t = Tracker::new(Params::default());
        let pose = RobotPose { x: 0.0, y: 0.0, th: 0.0 };
        for k in 0..3 {
            t.update(&pkt(vec![det(&c, "rice_patch", 0.8, 0.30, 0.0)]), &pose, &c, k as f64 * 0.2);
        }
        assert_eq!(t.map(1.0).objectives().len(), 1);
        for k in 0..5 {
            t.update(&pkt(vec![]), &pose, &c, 1.0 + k as f64 * 0.2);
        }
        assert_eq!(t.map(2.0).tracks.len(), 0);
    }

    #[test]
    fn rice_out_of_view_is_not_forgotten() {
        let c = cam();
        let mut t = Tracker::new(Params::default());
        for k in 0..3 {
            t.update(&pkt(vec![det(&c, "rice_patch", 0.8, 0.30, 0.0)]), &RobotPose::default(), &c, k as f64 * 0.2);
        }
        // Robot turned away: nothing detected, nothing dropped.
        for k in 0..20 {
            t.update(&pkt(vec![]), &RobotPose { x: 0.0, y: 0.0, th: 3.0 }, &c, 1.0 + k as f64 * 0.2);
        }
        assert_eq!(t.map(2.0).objectives().len(), 1);
    }

    #[test]
    fn a_weak_detection_is_an_unknown_object_and_a_false_alarm_disappears() {
        let c = cam();
        let mut t = Tracker::new(Params::default());
        let pose = RobotPose::default();
        // A toy the model has no class for: low confidence, three times at the same place.
        for k in 0..3 {
            t.update(&pkt(vec![det(&c, "unlabelled", 0.38, 0.5, 0.2)]), &pose, &c, k as f64 * 0.2);
        }
        let m = t.map(1.0);
        assert_eq!(m.tracks.len(), 1);
        assert_eq!(m.tracks[0].category, Category::Unknown);
        assert!(m.tracks[0].confirmed);
        assert_eq!(m.obstacles().len(), 1);
        // One false "rice" at low confidence: never confirmed, gone after a few seconds.
        t.update(&pkt(vec![det(&c, "rice_patch", 0.4, 0.3, -0.3)]), &pose, &c, 1.2);
        assert_eq!(t.map(1.3).tracks.len(), 2);
        t.update(&pkt(vec![]), &pose, &c, 6.0);
        assert_eq!(t.map(6.0).tracks.len(), 1);
        assert!(t.map(6.0).objectives().is_empty());
    }
}
