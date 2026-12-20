//! The object layer's wire format (ADR 0009 §3): what `semantic-map` publishes and the planner reads.
use crate::geom::*;
use crate::hotspot::Objective;
use crate::world::*;
use serde::{Deserialize, Serialize};

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Track {
    pub id: u32,
    pub class: String,
    pub category: Category,
    pub x: f64,
    pub y: f64,
    /// Position uncertainty `[xx, xy, yy]` (m²) from the Kalman filter.
    #[serde(default = "default_cov")]
    pub cov: [f64; 3],
    /// Circle radius, or the half-extents of a rectangle (`hw`, `hd`) when `hw > 0`.
    pub r: f64,
    #[serde(default)]
    pub hw: f64,
    #[serde(default)]
    pub hd: f64,
    pub conf: f64,
    pub n_obs: u32,
    pub first_seen: f64,
    pub last_seen: f64,
    /// Where a movable object was first confirmed (so it can be put back).
    #[serde(default)]
    pub home: Option<[f64; 2]>,
    /// Seen often enough, and surely enough, for the planner to rely on.
    pub confirmed: bool,
}

/// For tracks saved without one: 10 cm either way.
fn default_cov() -> [f64; 3] {
    [0.01, 0.0, 0.01]
}

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct ObjectMap {
    pub t: f64,
    /// Capture time of the newest camera frame the tracker has used. Silence is not a clean floor.
    #[serde(default)]
    pub vision_t: f64,
    pub tracks: Vec<Track>,
}

impl Track {
    pub fn shape(&self) -> Shape {
        if self.hw > 0.0 {
            Shape::Rect(Rect::new(self.x - self.hw, self.y - self.hd, self.x + self.hw, self.y + self.hd))
        } else {
            Shape::Circle { c: P2::new(self.x, self.y), r: self.r }
        }
    }
    pub fn id_str(&self) -> String {
        format!("t{}", self.id)
    }
}

impl ObjectMap {
    /// Confirmed rice patches.
    pub fn objectives(&self) -> Vec<Objective> {
        self.tracks
            .iter()
            .filter(|t| t.confirmed && t.category == Category::Objective)
            .map(|t| Objective { at: P2::new(t.x, t.y), radius: t.r })
            .collect()
    }

    /// Obstacles the lidar map cannot show: things below the scan height (bowls, toys) and
    /// anything unclassified or hazardous. Chairs and tables are in the lidar map as legs.
    pub fn obstacles(&self) -> Vec<Obstacle> {
        self.tracks
            .iter()
            .filter(|t| t.confirmed && matches!(t.category, Category::Movable | Category::Unknown | Category::Hazard))
            // A doubtful sighting of rice is no reason to keep away from the spot.
            .filter(|t| t.class != "rice_patch")
            .map(|t| Obstacle { id: t.id_str(), shape: t.shape(), category: t.category })
            .collect()
    }
}
