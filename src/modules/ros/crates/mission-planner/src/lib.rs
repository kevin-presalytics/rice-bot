//! ADR 0010 mission planning, as plain Rust (no ROS): the planner is unit-tested
//! against synthetic rooms, and `mission-manager` calls it in-process.
pub mod assign;
pub mod kalman;
pub mod geom;
pub mod world;
pub mod cover;
pub mod moves;
pub mod hotspot;
pub mod steps;
pub mod cost;
pub mod sched;
pub mod mapgrid;
pub mod objects;
pub mod tracker;
pub mod history;
pub mod decide;
