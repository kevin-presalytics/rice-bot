//! 2-D geometry in one frame (the map frame in the robot; the world frame in tests).
use serde::{Deserialize, Serialize};

#[derive(Clone, Copy, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct P2 {
    pub x: f64,
    pub y: f64,
}

impl P2 {
    pub fn new(x: f64, y: f64) -> Self {
        P2 { x, y }
    }
    pub fn dist(&self, o: &P2) -> f64 {
        (self.x - o.x).hypot(self.y - o.y)
    }
}

/// Axis-aligned rectangle.
#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub struct Rect {
    pub x0: f64,
    pub y0: f64,
    pub x1: f64,
    pub y1: f64,
}

impl Rect {
    pub fn new(x0: f64, y0: f64, x1: f64, y1: f64) -> Self {
        Rect { x0: x0.min(x1), y0: y0.min(y1), x1: x0.max(x1), y1: y0.max(y1) }
    }
    pub fn area(&self) -> f64 {
        (self.x1 - self.x0) * (self.y1 - self.y0)
    }
    pub fn centre(&self) -> P2 {
        P2::new((self.x0 + self.x1) / 2.0, (self.y0 + self.y1) / 2.0)
    }
    pub fn contains(&self, p: P2) -> bool {
        p.x >= self.x0 && p.x <= self.x1 && p.y >= self.y0 && p.y <= self.y1
    }
    pub fn expand(&self, m: f64) -> Rect {
        Rect { x0: self.x0 - m, y0: self.y0 - m, x1: self.x1 + m, y1: self.y1 + m }
    }
    pub fn union(&self, o: &Rect) -> Rect {
        Rect { x0: self.x0.min(o.x0), y0: self.y0.min(o.y0), x1: self.x1.max(o.x1), y1: self.y1.max(o.y1) }
    }
    /// True when the rectangles overlap or are closer than `gap`.
    pub fn near(&self, o: &Rect, gap: f64) -> bool {
        self.x0 - gap <= o.x1 && o.x0 - gap <= self.x1 && self.y0 - gap <= o.y1 && o.y0 - gap <= self.y1
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub enum Shape {
    Circle { c: P2, r: f64 },
    Rect(Rect),
}

impl Shape {
    pub fn bbox(&self) -> Rect {
        match self {
            Shape::Circle { c, r } => Rect::new(c.x - r, c.y - r, c.x + r, c.y + r),
            Shape::Rect(r) => *r,
        }
    }
    pub fn contains(&self, p: P2) -> bool {
        match self {
            Shape::Circle { c, r } => c.dist(&p) <= *r,
            Shape::Rect(r) => r.contains(p),
        }
    }
    pub fn translated(&self, dx: f64, dy: f64) -> Shape {
        match self {
            Shape::Circle { c, r } => Shape::Circle { c: P2::new(c.x + dx, c.y + dy), r: *r },
            Shape::Rect(r) => Shape::Rect(Rect { x0: r.x0 + dx, y0: r.y0 + dy, x1: r.x1 + dx, y1: r.y1 + dy }),
        }
    }
}

/// A pose in the planner's frame; yaw in degrees (the plan-file convention).
#[derive(Clone, Copy, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct Pose {
    pub x: f64,
    pub y: f64,
    pub yaw_deg: f64,
}

impl Pose {
    pub fn new(x: f64, y: f64, yaw_deg: f64) -> Self {
        Pose { x, y, yaw_deg }
    }
    pub fn p(&self) -> P2 {
        P2::new(self.x, self.y)
    }
    pub fn dir(&self) -> (f64, f64) {
        let t = self.yaw_deg.to_radians();
        (t.cos(), t.sin())
    }
}
