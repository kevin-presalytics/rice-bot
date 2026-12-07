//! The SLAM occupancy grid as the planner sees it, and exploring (ADR 0009 §8, ADR 0010 §6).
use crate::geom::*;
use crate::world::*;

/// `nav_msgs/OccupancyGrid`, without ROS: row-major, `-1` unknown, 0..100 occupancy.
#[derive(Clone, Debug)]
pub struct MapGrid {
    pub res: f64,
    pub ox: f64,
    pub oy: f64,
    pub w: usize,
    pub h: usize,
    pub data: Vec<i8>,
}

impl MapGrid {
    pub fn bounds(&self) -> Rect {
        Rect::new(self.ox, self.oy, self.ox + self.w as f64 * self.res, self.oy + self.h as f64 * self.res)
    }
    pub fn cell(&self, x: f64, y: f64) -> Option<(usize, usize)> {
        let (fx, fy) = ((x - self.ox) / self.res, (y - self.oy) / self.res);
        if fx < 0.0 || fy < 0.0 {
            return None;
        }
        let (i, j) = (fx as usize, fy as usize);
        (i < self.w && j < self.h).then_some((i, j))
    }
    pub fn at(&self, i: usize, j: usize) -> i8 {
        self.data[j * self.w + i]
    }
    pub fn centre(&self, i: usize, j: usize) -> P2 {
        P2::new(self.ox + (i as f64 + 0.5) * self.res, self.oy + (j as f64 + 0.5) * self.res)
    }
    pub fn free(&self, i: usize, j: usize) -> bool {
        (0..50).contains(&self.at(i, j))
    }

    /// Occupied and unknown cells as rectangles (runs along rows, merged down when the runs
    /// line up). Unknown counts as blocked: the robot only plans through floor it has seen.
    pub fn blocked_rects(&self) -> Vec<Rect> {
        let blocked = |i: usize, j: usize| !self.free(i, j);
        let mut open: Vec<(usize, usize, usize)> = vec![]; // (i0, i1, j0) runs still growing
        let mut out: Vec<Rect> = vec![];
        let rect = |i0: usize, i1: usize, j0: usize, j1: usize, g: &MapGrid| {
            Rect::new(g.ox + i0 as f64 * g.res, g.oy + j0 as f64 * g.res, g.ox + i1 as f64 * g.res, g.oy + j1 as f64 * g.res)
        };
        for j in 0..self.h {
            let mut runs = vec![];
            let mut i = 0;
            while i < self.w {
                if blocked(i, j) {
                    let i0 = i;
                    while i < self.w && blocked(i, j) {
                        i += 1;
                    }
                    runs.push((i0, i));
                } else {
                    i += 1;
                }
            }
            let mut next = vec![];
            for &(i0, i1) in &runs {
                match open.iter().position(|&(a, b, _)| a == i0 && b == i1) {
                    Some(k) => next.push(open.remove(k)),
                    None => next.push((i0, i1, j)),
                }
            }
            for (i0, i1, j0) in open.drain(..) {
                out.push(rect(i0, i1, j0, j, self));
            }
            open = next;
        }
        for (i0, i1, j0) in open {
            out.push(rect(i0, i1, j0, self.h, self));
        }
        out
    }

    /// The planner's room: the map's extent, with blocked cells as fixtures, plus `extra` obstacles.
    pub fn to_world(&self, extra: Vec<Obstacle>, start: Pose) -> World {
        let mut obstacles: Vec<Obstacle> = self
            .blocked_rects()
            .into_iter()
            .enumerate()
            .map(|(k, r)| Obstacle { id: format!("map{k}"), shape: Shape::Rect(r), category: Category::Fixture })
            .collect();
        obstacles.extend(extra);
        World { bounds: self.bounds(), obstacles, start }
    }
}

/// Where the robot has looked: the floor the camera has seen at a useful range (see
/// `mark_seen`), on the planner's 1 cm grid.
pub struct Seen {
    pub grid: Grid,
    pub seen: Vec<bool>,
}

impl Seen {
    pub fn is_seen(&self, p: P2) -> bool {
        self.grid.ij(p.x, p.y).is_some_and(|(i, j)| self.seen[j * self.grid.w + i])
    }
}

/// Camera view on the floor (single-level design): the nearest floor in view is ~8 cm ahead,
/// and a grain patch is only recognisable within ~0.5 m (ADR 0009, sim detector).
pub const VIEW_NEAR: f64 = 0.08;
pub const VIEW_FAR: f64 = 0.50;
pub const VIEW_HALF_ANGLE_DEG: f64 = 50.0;

impl Seen {
    pub fn new(bounds: &Rect) -> Self {
        let grid = Grid::new(bounds);
        let n = grid.w * grid.h;
        Seen { grid, seen: vec![false; n] }
    }
    /// Mark the floor in the camera's view from a pose.
    pub fn mark(&mut self, pose: Pose) {
        let (dx, dy) = pose.dir();
        let half = VIEW_HALF_ANGLE_DEG.to_radians();
        let bb = Rect::new(pose.x - VIEW_FAR, pose.y - VIEW_FAR, pose.x + VIEW_FAR, pose.y + VIEW_FAR);
        let (i0, j0) = (((bb.x0 - self.grid.x0) / RES).floor().max(0.0) as usize, ((bb.y0 - self.grid.y0) / RES).floor().max(0.0) as usize);
        let (i1, j1) = (((bb.x1 - self.grid.x0) / RES).ceil().max(0.0) as usize, ((bb.y1 - self.grid.y0) / RES).ceil().max(0.0) as usize);
        for j in j0..j1.min(self.grid.h) {
            for i in i0..i1.min(self.grid.w) {
                let c = self.grid.centre(i, j);
                let (vx, vy) = (c.x - pose.x, c.y - pose.y);
                let fwd = vx * dx + vy * dy;
                if fwd < VIEW_NEAR || fwd > VIEW_FAR {
                    continue;
                }
                let lat = (-vx * dy + vy * dx).abs();
                if lat <= fwd * half.tan() {
                    self.seen[j * self.grid.w + i] = true;
                }
            }
        }
    }
}

/// A place to drive to to see more of the map: the nearest reachable spot beside a frontier
/// (known free floor next to unknown). A frontier cell itself is within a body radius of
/// unknown space, which counts as blocked, so the goal is the nearest point toward the robot
/// where the body fits. `None` when the map is closed.
pub fn frontier_goal(map: &MapGrid, g: &Grids, from: P2, avoid: &[P2]) -> Option<Pose> {
    let mut best: Option<(f64, Pose)> = None;
    for j in 1..map.h - 1 {
        for i in 1..map.w - 1 {
            if !map.free(i, j) {
                continue;
            }
            let unknown_next = [(1i64, 0i64), (-1, 0), (0, 1), (0, -1)].iter().any(|(di, dj)| map.at((i as i64 + di) as usize, (j as i64 + dj) as usize) == -1);
            if !unknown_next {
                continue;
            }
            let f = map.centre(i, j);
            // Walk from the frontier toward the robot until the body fits.
            let (dx, dy) = (from.x - f.x, from.y - f.y);
            let len = dx.hypot(dy).max(1e-6);
            let goal = (0..=14).map(|k| P2::new(f.x + dx / len * 0.05 * k as f64, f.y + dy / len * 0.05 * k as f64)).find(|p| g.nav_ok(p.x, p.y));
            let Some(c) = goal else { continue };
            if avoid.iter().any(|a| a.dist(&c) < 0.6) {
                continue;
            }
            let d = from.dist(&c);
            if d < 0.35 {
                continue; // already there: it is what the sensors just saw
            }
            if best.as_ref().is_none_or(|(bd, _)| d < *bd) {
                let yaw = (f.y - c.y).atan2(f.x - c.x).to_degrees();
                best = Some((d, Pose::new(c.x, c.y, yaw)));
            }
        }
    }
    best.map(|(_, p)| p)
}

/// The next sweep to make: an east-west or north-south lane along the known floor that shows
/// the most floor not yet seen. Returns the two ends (the robot drives a → b with the
/// vacuum off).
pub fn next_sweep(g: &Grids, seen: &Seen, from: P2) -> Option<(Pose, Pose)> {
    let b = &g.raw;
    let mut best: Option<(f64, Pose, Pose)> = None;
    let step = 0.05;
    for vertical in [false, true] {
        let (lo, hi) = if vertical { (b.x0, b.x0 + b.w as f64 * RES) } else { (b.y0, b.y0 + b.h as f64 * RES) };
        let mut lane = lo + 0.25;
        while lane < hi {
            let (a0, a1) = if vertical { (b.y0, b.y0 + b.h as f64 * RES) } else { (b.x0, b.x0 + b.w as f64 * RES) };
            let mut s = a0;
            while s < a1 {
                let p = |s: f64| if vertical { P2::new(lane, s) } else { P2::new(s, lane) };
                if !g.nav_ok(p(s).x, p(s).y) {
                    s += step;
                    continue;
                }
                let s0 = s;
                while s < a1 && g.nav_ok(p(s).x, p(s).y) {
                    s += step;
                }
                let s1 = s - step;
                if s1 - s0 < 0.5 {
                    continue;
                }
                // Floor in the band the camera would see (forward along the lane), not seen yet.
                let mut gain = 0usize;
                let mut t = s0;
                while t <= s1 {
                    for &sign in &[1.0f64] {
                        let _ = sign;
                        let c0 = p(t);
                        for k in 0..=10 {
                            let f = VIEW_NEAR + (VIEW_FAR - VIEW_NEAR) * k as f64 / 10.0;
                            let lat_max = f * VIEW_HALF_ANGLE_DEG.to_radians().tan();
                            for m in -4..=4 {
                                let lat = lat_max * m as f64 / 4.0;
                                let q = if vertical { P2::new(c0.x - lat, c0.y + f) } else { P2::new(c0.x + f, c0.y + lat) };
                                if b.at(q.x, q.y) == FREE && !seen.is_seen(q) {
                                    gain += 1;
                                }
                            }
                        }
                    }
                    t += 0.1;
                }
                let len = s1 - s0;
                let (a, e) = (p(s0), p(s1));
                let travel = from.dist(&a);
                let score = gain as f64 / (len + travel + 0.5);
                if gain >= 40 && best.as_ref().is_none_or(|(bs, ..)| score > *bs) {
                    let yaw = if vertical { 90.0 } else { 0.0 };
                    best = Some((score, Pose::new(a.x, a.y, yaw), Pose::new(e.x, e.y, yaw)));
                }
            }
            lane += 0.4;
        }
    }
    best.map(|(_, a, b)| (a, b))
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A 2 x 2 m room (walls one cell thick), unknown outside, with the left half known.
    fn room() -> MapGrid {
        let (w, h) = (100usize, 100usize); // 5 cm cells = 5 m
        let mut data = vec![-1i8; w * h];
        for j in 20..60 {
            for i in 20..60 {
                data[j * w + i] = 0;
            }
        }
        for k in 20..60 {
            for (i, j) in [(k, 20), (k, 59), (20, k), (59, k)] {
                data[j * w + i] = 100;
            }
        }
        MapGrid { res: 0.05, ox: -2.5, oy: -2.5, w, h, data }
    }

    #[test]
    fn walls_and_unknown_become_a_few_rectangles() {
        let m = room();
        let rects = m.blocked_rects();
        assert!(rects.len() < 20, "{}", rects.len());
        let w = m.to_world(vec![], Pose::new(-1.0, -1.0, 0.0));
        let g = w.grids(&Footprint::single_level(), &Default::default(), &[]);
        assert_eq!(g.raw.at(-1.0, -1.0), FREE);
        assert_eq!(g.raw.at(-2.0, -1.0), FIXTURE); // the wall column
        assert_eq!(g.raw.at(0.0, -2.2), FIXTURE); // unknown beyond the wall
    }

    #[test]
    fn a_sweep_is_found_in_unseen_floor_and_none_once_seen() {
        let m = room();
        let fp = Footprint::single_level();
        let w = m.to_world(vec![], Pose::new(-0.3, -0.3, 0.0));
        let g = w.grids(&fp, &Default::default(), &[]);
        let mut seen = Seen::new(&w.bounds);
        let s = next_sweep(&g, &seen, P2::new(-0.3, -0.3));
        assert!(s.is_some());
        // Sweep the whole floor in lanes: afterwards nothing is left to look at.
        for _ in 0..40 {
            let Some((a, b)) = next_sweep(&g, &seen, P2::new(-0.3, -0.3)) else { break };
            let n = (a.p().dist(&b.p()) / 0.05) as usize + 1;
            for k in 0..=n {
                let t = k as f64 / n as f64;
                seen.mark(Pose::new(a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t, a.yaw_deg));
            }
        }
        assert!(next_sweep(&g, &seen, P2::new(-0.3, -0.3)).is_none());
    }

    #[test]
    fn no_frontier_when_the_room_is_closed() {
        let m = room();
        let w = m.to_world(vec![], Pose::new(-0.3, -0.3, 0.0));
        let g = w.grids(&Footprint::single_level(), &Default::default(), &[]);
        assert!(frontier_goal(&m, &g, P2::new(-0.3, -0.3), &[]).is_none());
    }
}
