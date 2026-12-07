//! Detections -> tracks (ADR 0009 §2-4). Plain Rust: no ROS, no sockets.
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
}

#[derive(Default)]
pub struct Tracker {
    pub p: Params,
    entries: Vec<Entry>,
    next_id: u32,
    pub weak_seen: u32,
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
        ObjectMap { t, tracks: self.entries.iter().map(|e| e.t.clone()).collect() }
    }

    pub fn load(&mut self, tracks: Vec<Track>) {
        for mut t in tracks {
            self.next_id = self.next_id.max(t.id + 1);
            t.confirmed = true;
            self.entries.push(Entry { t, misses: 0, unconfirmed_since: 0.0 });
        }
    }

    pub fn update(&mut self, pkt: &Packet, pose: &RobotPose, cam: &Camera, now: f64) {
        let mut hit = vec![false; self.entries.len()];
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
            let len = ((gx - cx0).powi(2) + (gy - cy0).powi(2)).sqrt().max(1e-6);
            let (px, py) = (gx + (gx - cx0) / len * cl.offset, gy + (gy - cy0) / len * cl.offset);
            if !known {
                self.weak_seen += 1;
            }
            // Range makes the floor point jump by several cm per pixel row: gates must cover it, or one object becomes many tracks.
            let gate = match category {
                Category::Objective => 0.15,
                Category::SemiStatic => 0.45,
                _ => 0.30,
            };
            // A weak look at something already identified is that thing again, not a new unknown.
            let same = (!known)
                .then(|| {
                    self.entries
                        .iter()
                        .enumerate()
                        .filter(|(_, e)| e.t.category != Category::Unknown && e.t.class == d.cls)
                        .map(|(i, e)| (i, (e.t.x - px).hypot(e.t.y - py)))
                        .filter(|(_, dist)| *dist < 0.35)
                        .min_by(|a, b| a.1.partial_cmp(&b.1).unwrap())
                })
                .flatten();
            if let Some((i, _)) = same {
                self.entries[i].misses = 0;
                self.entries[i].t.last_seen = now;
                hit[i] = true;
                continue;
            }
            let m = self
                .entries
                .iter()
                .enumerate()
                .filter(|(_, e)| e.t.category == category && (known || e.t.class == d.cls || category == Category::Unknown))
                .map(|(i, e)| (i, ((e.t.x - px).powi(2) + (e.t.y - py).powi(2)).sqrt()))
                .filter(|(_, dist)| *dist < gate)
                .min_by(|a, b| a.1.partial_cmp(&b.1).unwrap());
            match m {
                Some((i, _)) => {
                    let e = &mut self.entries[i];
                    let alpha = (1.0 / (e.t.n_obs as f64 + 1.0)).max(if category == Category::Movable { 0.3 } else { 0.15 });
                    e.t.x += alpha * (px - e.t.x);
                    e.t.y += alpha * (py - e.t.y);
                    e.t.conf = 0.7 * e.t.conf + 0.3 * d.conf;
                    e.t.n_obs += 1;
                    e.t.last_seen = now;
                    e.misses = 0;
                    if known {
                        e.t.class = d.cls.clone();
                    }
                    hit[i] = true;
                }
                None => {
                    let id = self.next_id;
                    self.next_id += 1;
                    let t = Track {
                        id,
                        class: d.cls.clone(),
                        category,
                        x: px,
                        y: py,
                        r: cl.r,
                        hw: cl.hw,
                        hd: cl.hd,
                        conf: d.conf,
                        n_obs: 1,
                        first_seen: now,
                        last_seen: now,
                        home: (category == Category::Movable).then_some([px, py]),
                        confirmed: false,
                    };
                    self.entries.push(Entry { t, misses: 0, unconfirmed_since: now });
                    hit.push(true);
                }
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
            if in_view && e.t.confirmed && matches!(e.t.category, Category::Objective | Category::Movable) {
                e.misses += 1;
            }
        }
        let drop = self.p.drop_after_misses;
        let confirm = self.p.confirm_obs;
        for e in self.entries.iter_mut() {
            if !e.t.confirmed && e.t.n_obs >= confirm && (e.t.conf >= self.p.accept_objective.min(self.p.accept) || e.t.category == Category::Unknown) {
                e.t.confirmed = true;
            }
        }
        // Confirmed tracks that were expected in view and missed for `drop` frames are gone; unconfirmed
        // ones that were seen once and never again (false alarms) are dropped after a few seconds.
        self.entries.retain(|e| e.misses < drop && (e.t.confirmed || now - e.unconfirmed_since < 4.0));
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
