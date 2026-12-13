//! Where the robot was when a picture was taken (ADR 0011 §4).
use crate::tracker::RobotPose;
use std::collections::VecDeque;
use std::f64::consts::{PI, TAU};

/// How far back a picture can be placed (s). ASSUMED; the edge drops answers older than 1 s.
const KEEP_S: f64 = 3.0;
/// A picture this much newer than the newest odometry gets that newest pose (s). ASSUMED.
const AHEAD_S: f64 = 0.1;

/// Recent odometry poses, oldest first, with their header stamps.
#[derive(Default)]
pub struct PoseHistory {
    samples: VecDeque<(f64, RobotPose)>,
}

impl PoseHistory {
    pub fn push(&mut self, t: f64, p: RobotPose) {
        if self.samples.back().is_some_and(|&(last, _)| t < last) {
            self.samples.clear(); // the clock jumped back (sim restart)
        }
        self.samples.push_back((t, p));
        while self.samples.front().is_some_and(|&(first, _)| t - first > KEEP_S) {
            self.samples.pop_front();
        }
    }

    /// The pose at `t`, interpolated. `None` if `t` is not covered.
    pub fn at(&self, t: f64) -> Option<RobotPose> {
        let &(newest, last) = self.samples.back()?;
        if t >= newest {
            return (t - newest <= AHEAD_S).then_some(last);
        }
        let i = self.samples.partition_point(|&(s, _)| s <= t);
        if i == 0 {
            return None;
        }
        let ((t0, a), (t1, b)) = (self.samples[i - 1], self.samples[i]);
        let k = (t - t0) / (t1 - t0);
        let turn = (b.th - a.th + PI).rem_euclid(TAU) - PI; // the short way round
        Some(RobotPose { x: a.x + k * (b.x - a.x), y: a.y + k * (b.y - a.y), th: a.th + k * turn })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn pose(x: f64, th: f64) -> RobotPose {
        RobotPose { x, y: 0.0, th }
    }

    #[test]
    fn interpolates_between_samples() {
        let mut h = PoseHistory::default();
        h.push(10.0, pose(1.0, 0.0));
        h.push(10.2, pose(1.2, 0.4));
        let p = h.at(10.05).unwrap();
        assert!((p.x - 1.05).abs() < 1e-9 && (p.th - 0.1).abs() < 1e-9);
        assert_eq!(h.at(10.0).unwrap().x, 1.0);
    }

    #[test]
    fn turns_the_short_way_across_pi() {
        let mut h = PoseHistory::default();
        h.push(0.0, pose(0.0, PI - 0.1));
        h.push(1.0, pose(0.0, -PI + 0.1));
        assert!((h.at(0.5).unwrap().th.abs() - PI).abs() < 1e-9);
    }

    #[test]
    fn refuses_times_it_does_not_cover() {
        let mut h = PoseHistory::default();
        assert!(h.at(0.0).is_none());
        for i in 0..=50 {
            h.push(i as f64 * 0.1, pose(i as f64, 0.0));
        }
        assert!(h.at(1.0).is_none(), "older than the history");
        assert!(h.at(5.05).is_some(), "just ahead of odometry");
        assert!(h.at(5.5).is_none(), "far ahead: odometry has stopped, or clocks disagree");
    }

    #[test]
    fn a_clock_jump_starts_over() {
        let mut h = PoseHistory::default();
        h.push(100.0, pose(1.0, 0.0));
        h.push(1.0, pose(2.0, 0.0));
        assert_eq!(h.at(1.0).unwrap().x, 2.0);
        assert!(h.at(100.0).is_none());
    }
}
