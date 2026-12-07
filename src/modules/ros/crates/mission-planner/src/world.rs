//! The planner's view of the room: obstacles by category, rasterised at 1 cm.
use crate::geom::*;
use serde::{Deserialize, Serialize};
use std::collections::HashSet;

/// ADR 0009 §2.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Category {
    Fixture,
    SemiStatic,
    Movable,
    Objective,
    Hazard,
    Unknown,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Obstacle {
    pub id: String,
    pub shape: Shape,
    pub category: Category,
}

/// What the robot is and how it moves (single-level variant, `robot_single_level.yaml`).
/// The body is a disc of `radius` about the axle, cut flat `front` ahead of it (ADR 0004).
#[derive(Clone, Debug)]
pub struct Footprint {
    pub radius: f64,
    pub front: f64,
    /// Nozzle line ahead of the axle (A-V14).
    pub nozzle_x: f64,
    /// Capture width (A-V12).
    pub capture: f64,
    /// Clearance kept from every obstacle.
    pub margin: f64,
}

impl Footprint {
    pub fn single_level() -> Self {
        Footprint {
            radius: 0.218,
            front: 0.050,
            nozzle_x: ricebot_params::vacuum::NOZZLE_X_M as f64,
            capture: ricebot_params::vacuum::CAPTURE_WIDTH_M as f64,
            margin: 0.015,
        }
    }

    /// Points on the body outline in the robot frame, `step` apart.
    pub fn ring(&self, step: f64) -> Vec<(f64, f64)> {
        let (r, f) = (self.radius, self.front);
        let t0 = (f / r).acos();
        let mut v = vec![];
        let n_arc = (((2.0 * std::f64::consts::PI - 2.0 * t0) * r) / step).ceil() as usize;
        for i in 0..=n_arc {
            let t = t0 + (2.0 * std::f64::consts::PI - 2.0 * t0) * i as f64 / n_arc as f64;
            v.push((r * t.cos(), r * t.sin()));
        }
        let yh = r * t0.sin();
        let n_f = ((2.0 * yh) / step).ceil() as usize;
        for i in 0..=n_f {
            v.push((f, yh - 2.0 * yh * i as f64 / n_f as f64));
        }
        v
    }
}

pub const RES: f64 = 0.01;
pub const FREE: u8 = 0;
pub const FIXTURE: u8 = 1;
pub const MOVABLE: u8 = 2;
pub const OTHER: u8 = 3;

pub fn cell_value(c: Category) -> u8 {
    match c {
        Category::Fixture => FIXTURE,
        Category::Movable => MOVABLE,
        _ => OTHER,
    }
}

#[derive(Clone)]
pub struct Grid {
    pub x0: f64,
    pub y0: f64,
    pub w: usize,
    pub h: usize,
    pub c: Vec<u8>,
}

impl Grid {
    pub fn new(b: &Rect) -> Grid {
        let w = ((b.x1 - b.x0) / RES).ceil() as usize;
        let h = ((b.y1 - b.y0) / RES).ceil() as usize;
        Grid { x0: b.x0, y0: b.y0, w, h, c: vec![FREE; w * h] }
    }
    pub fn ij(&self, x: f64, y: f64) -> Option<(usize, usize)> {
        let (fx, fy) = ((x - self.x0) / RES, (y - self.y0) / RES);
        if fx < 0.0 || fy < 0.0 {
            return None;
        }
        let (i, j) = (fx as usize, fy as usize);
        (i < self.w && j < self.h).then_some((i, j))
    }
    pub fn centre(&self, i: usize, j: usize) -> P2 {
        P2::new(self.x0 + (i as f64 + 0.5) * RES, self.y0 + (j as f64 + 0.5) * RES)
    }
    pub fn at(&self, x: f64, y: f64) -> u8 {
        self.ij(x, y).map(|(i, j)| self.c[j * self.w + i]).unwrap_or(FIXTURE)
    }
    /// Set `mask[cell] = val` for every cell under the shape.
    pub fn stamp_mask(&self, mask: &mut [bool], s: &Shape, val: bool) {
        let bb = s.bbox();
        let (i0, j0) = (((bb.x0 - self.x0) / RES).floor().max(0.0) as usize, ((bb.y0 - self.y0) / RES).floor().max(0.0) as usize);
        let (i1, j1) = (((bb.x1 - self.x0) / RES).ceil().max(0.0) as usize, ((bb.y1 - self.y0) / RES).ceil().max(0.0) as usize);
        for j in j0..j1.min(self.h) {
            for i in i0..i1.min(self.w) {
                if s.contains(self.centre(i, j)) {
                    mask[j * self.w + i] = val;
                }
            }
        }
    }
    /// Mark every cell whose centre is within `grow` of the shape (`max` with `val`).
    pub fn stamp(&mut self, s: &Shape, grow: f64, val: u8) {
        let bb = s.bbox().expand(grow + RES);
        let (i0, j0) = (((bb.x0 - self.x0) / RES).floor().max(0.0) as usize, ((bb.y0 - self.y0) / RES).floor().max(0.0) as usize);
        let (i1, j1) = (((bb.x1 - self.x0) / RES).ceil().max(0.0) as usize, ((bb.y1 - self.y0) / RES).ceil().max(0.0) as usize);
        for j in j0..j1.min(self.h) {
            for i in i0..i1.min(self.w) {
                let p = self.centre(i, j);
                let d = match s {
                    Shape::Circle { c, r } => (c.dist(&p) - r).max(0.0),
                    Shape::Rect(r) => (r.x0 - p.x).max(0.0).max(p.x - r.x1).hypot((r.y0 - p.y).max(0.0).max(p.y - r.y1)),
                };
                if d <= grow {
                    let k = &mut self.c[j * self.w + i];
                    *k = (*k).max(val);
                }
            }
        }
    }
}

#[derive(Clone, Debug)]
pub struct World {
    pub bounds: Rect,
    pub obstacles: Vec<Obstacle>,
    /// Where Nav2 can be assumed to start from: in front of the dock.
    pub start: Pose,
}

/// A rasterised world: raw obstacles, obstacles grown by the clearance (for the body
/// outline), obstacles grown by the clearance + body radius (a disc that can turn on
/// the spot: where Nav2 can bring the robot), and the cells the dock side can reach.
pub struct Grids {
    pub raw: Grid,
    pub infl: Grid,
    pub disc: Grid,
    pub reach: Vec<bool>,
}

impl World {
    /// `skip`: obstacle ids left out (objects the plan moves); `extra`: obstacles added.
    pub fn grids(&self, fp: &Footprint, skip: &HashSet<String>, extra: &[Obstacle]) -> Grids {
        let (mut raw, mut infl, mut disc) = (Grid::new(&self.bounds), Grid::new(&self.bounds), Grid::new(&self.bounds));
        for o in self.obstacles.iter().filter(|o| !skip.contains(&o.id) && o.category != Category::Objective).chain(extra) {
            let v = cell_value(o.category);
            raw.stamp(&o.shape, 0.0, v);
            infl.stamp(&o.shape, fp.margin, v);
            disc.stamp(&o.shape, fp.margin + fp.radius, v);
        }
        // Outside the room is a wall.
        let b = self.bounds;
        for wall in [
            Rect::new(b.x0 - 1.0, b.y0 - 1.0, b.x0, b.y1 + 1.0),
            Rect::new(b.x1, b.y0 - 1.0, b.x1 + 1.0, b.y1 + 1.0),
            Rect::new(b.x0 - 1.0, b.y0 - 1.0, b.x1 + 1.0, b.y0),
            Rect::new(b.x0 - 1.0, b.y1, b.x1 + 1.0, b.y1 + 1.0),
        ] {
            let s = Shape::Rect(wall);
            raw.stamp(&s, 0.0, FIXTURE);
            infl.stamp(&s, fp.margin, FIXTURE);
            disc.stamp(&s, fp.margin + fp.radius, FIXTURE);
        }
        let reach = flood(&disc, self.start.p());
        Grids { raw, infl, disc, reach }
    }
}

/// Cells of `g` reachable from `seed` through free cells (4-connected).
fn flood(g: &Grid, seed: P2) -> Vec<bool> {
    let mut seen = vec![false; g.w * g.h];
    let Some((si, sj)) = g.ij(seed.x, seed.y) else { return seen };
    let mut st = vec![(si, sj)];
    if g.c[sj * g.w + si] != FREE {
        return seen;
    }
    seen[sj * g.w + si] = true;
    while let Some((i, j)) = st.pop() {
        for (di, dj) in [(1i64, 0i64), (-1, 0), (0, 1), (0, -1)] {
            let (ni, nj) = (i as i64 + di, j as i64 + dj);
            if ni < 0 || nj < 0 || ni >= g.w as i64 || nj >= g.h as i64 {
                continue;
            }
            let k = nj as usize * g.w + ni as usize;
            if !seen[k] && g.c[k] == FREE {
                seen[k] = true;
                st.push((ni as usize, nj as usize));
            }
        }
    }
    seen
}

impl Grids {
    /// Worst obstacle category under the body outline at a pose (`FREE` = clear).
    pub fn blocked(&self, ring: &[(f64, f64)], x: f64, y: f64, yaw_deg: f64) -> u8 {
        let (s, c) = yaw_deg.to_radians().sin_cos();
        let mut worst = FREE;
        for &(px, py) in ring {
            let v = self.infl.at(x + c * px - s * py, y + s * px + c * py);
            if v > worst {
                worst = v;
                if worst == OTHER {
                    break;
                }
            }
        }
        worst
    }
    /// Can Nav2 bring the robot to this position (a turning disc fits and joins the dock side)?
    pub fn nav_ok(&self, x: f64, y: f64) -> bool {
        self.disc.ij(x, y).is_some_and(|(i, j)| self.reach[j * self.disc.w + i])
    }
}

#[cfg(test)]
pub mod tests {
    use super::*;

    /// The sim kitchen (generate_world.py), floor-level obstacles only.
    pub fn kitchen(bowls: &[(f64, f64)]) -> World {
        let mut obs = vec![];
        let mut add = |id: &str, s: Shape, c: Category| obs.push(Obstacle { id: id.into(), shape: s, category: c });
        let r = |x0, y0, x1, y1| Shape::Rect(Rect::new(x0, y0, x1, y1));
        // North cabinet plinth (kick plate), east cabinet plinth, table legs.
        add("plinth_n", r(-2.0, 1.2516, 0.6, 1.75), Category::Fixture);
        add("plinth_e", r(1.5016, -0.7, 2.0, 1.15), Category::Fixture);
        for (i, (sx, sy)) in [(1.0, 1.0), (1.0, -1.0), (-1.0, 1.0), (-1.0, -1.0)].iter().enumerate() {
            let (cx, cy) = (-0.5 + sx * 0.55, -0.6 + sy * 0.35);
            add(&format!("leg{i}"), r(cx - 0.025, cy - 0.025, cx + 0.025, cy + 0.025), Category::SemiStatic);
        }
        add("dock", r(-2.0, -1.13, -1.88, -0.87), Category::Fixture);
        for (i, (x, y)) in bowls.iter().enumerate() {
            add(&format!("bowl{i}"), Shape::Circle { c: P2::new(*x, *y), r: 0.09 }, Category::Movable);
        }
        World { bounds: Rect::new(-2.0, -1.75, 2.0, 1.75), obstacles: obs, start: Pose::new(-1.425, -1.0, 180.0) }
    }

    #[test]
    fn ring_is_the_d_shape() {
        let fp = Footprint::single_level();
        let ring = fp.ring(0.005);
        assert!(ring.iter().all(|&(x, y)| x <= 0.0501 && (x * x + y * y).sqrt() <= 0.2181));
        assert!(ring.iter().any(|&(x, _)| (x - 0.05).abs() < 1e-9));
        assert!(ring.iter().any(|&(x, _)| x < -0.21));
    }

    #[test]
    fn plinth_stops_the_body() {
        let w = kitchen(&[]);
        let fp = Footprint::single_level();
        let g = w.grids(&fp, &HashSet::new(), &[]);
        let ring = fp.ring(0.005);
        // Front face at axle + 0.05; plinth at 1.2516, margin 0.015.
        assert_eq!(g.blocked(&ring, 0.0, 1.18, 90.0), FREE);
        assert_eq!(g.blocked(&ring, 0.0, 1.20, 90.0), FIXTURE);
        assert!(g.nav_ok(-1.0, 0.6));
        assert!(!g.nav_ok(0.0, 1.20));
    }
}
