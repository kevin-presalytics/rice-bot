//! The step vocabulary `mission-manager` executes, and the plan-file text for it.
use crate::geom::Pose;

#[derive(Clone, Debug, PartialEq)]
pub enum Step {
    Nav(Pose),
    /// Nav2 to the pose (vacuum on), then drive `dist` straight ahead until the bumper, a stall or `dist`.
    Plunge(Pose, f64),
    /// Nav2 to the pose (vacuum off), then push `dist` straight ahead (ADR 0008).
    Push(Pose, f64),
    /// Look at the hotspot from this pose with the vacuum off (ADR 0010 §4).
    Inspect(Pose),
    Dock,
}

/// The plan file text: `origin` first, then one step per line.
pub fn to_text(origin: Pose, steps: &[Step]) -> String {
    let mut s = format!("origin {:.3} {:.3} {:.0}\n", origin.x, origin.y, origin.yaw_deg);
    for st in steps {
        s += &match st {
            Step::Nav(p) => format!("nav {:.3} {:.3} {:.0}\n", p.x, p.y, p.yaw_deg),
            Step::Plunge(p, d) => format!("plunge {:.3} {:.3} {:.0} {:.2}\n", p.x, p.y, p.yaw_deg, d),
            Step::Push(p, d) => format!("push {:.3} {:.3} {:.0} {:.2}\n", p.x, p.y, p.yaw_deg, d),
            Step::Inspect(p) => format!("inspect {:.3} {:.3} {:.0}\n", p.x, p.y, p.yaw_deg),
            Step::Dock => "dock\n".to_string(),
        };
    }
    s
}
