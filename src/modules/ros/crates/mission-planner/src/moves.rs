//! Pushing movable objects (dog bowls, balls) out of the way and putting them back (ADR 0008, 0010 §3).
//!
//! The model is kinematic: the robot's flat front pushes along one axis; objects it touches
//! slide straight ahead and push the objects they touch. Sideways deflection is ignored, so the
//! sim (real contact physics) is where each push is verified, and the object map after the
//! push is what the planner trusts for the next step.
use crate::geom::*;
use crate::world::*;
use std::collections::HashSet;

/// Distance the robot starts short of the object's near edge (Nav2 stops within ~4 cm).
pub const APPROACH: f64 = 0.15;
pub const PUSH_BACKOFF: f64 = 0.30;

#[derive(Clone, Debug)]
pub struct Push {
    /// Axle pose to reach before pushing, heading along the push.
    pub pose: Pose,
    /// Travel from `pose` (approach + push).
    pub dist: f64,
    /// (object id, from, to) for every object that moves.
    pub moved: Vec<(String, P2, P2)>,
}

fn axis(heading: i32) -> (f64, f64) {
    match heading {
        0 => (1.0, 0.0),
        90 => (0.0, 1.0),
        180 => (-1.0, 0.0),
        _ => (0.0, -1.0),
    }
}

/// Circles in the world that can be pushed.
pub fn movables(w: &World) -> Vec<(String, P2, f64)> {
    w.obstacles
        .iter()
        .filter_map(|o| match (&o.shape, o.category) {
            (Shape::Circle { c, r }, Category::Movable) => Some((o.id.clone(), *c, *r)),
            _ => None,
        })
        .collect()
}

/// Displacements (along the push) when the face travels `d` past first touching `lead`.
/// `objs`: (id, centre, radius). Returns one displacement per object (0 = not moved).
pub fn slide(objs: &[(String, P2, f64)], lead: usize, heading: i32, d: f64, face_half: f64) -> Vec<f64> {
    let (dx, dy) = axis(heading);
    let s = |p: P2| p.x * dx + p.y * dy;
    let l = |p: P2| -p.x * dy + p.y * dx;
    let l_face = l(objs[lead].1);
    let near_lead = s(objs[lead].1) - objs[lead].2;
    let face_end = near_lead + d;
    let mut disp = vec![0.0; objs.len()];
    let mut order: Vec<usize> = (0..objs.len()).filter(|&i| s(objs[i].1) >= s(objs[lead].1) - 1e-9).collect();
    order.sort_by(|&a, &b| s(objs[a].1).partial_cmp(&s(objs[b].1)).unwrap());
    for (n, &j) in order.iter().enumerate() {
        let (cj, rj) = (objs[j].1, objs[j].2);
        let mut new_s = s(cj);
        // The face itself.
        if (l(cj) - l_face).abs() < face_half + rj * 0.0 && face_end > s(cj) - rj {
            new_s = new_s.max(face_end + rj);
        }
        // Objects already pushed ahead of the face.
        for &i in &order[..n] {
            let (ci, ri) = (objs[i].1, objs[i].2);
            let lat = (l(cj) - l(ci)).abs();
            if lat < ri + rj && disp[i] > 0.0 {
                let gap = ((ri + rj).powi(2) - lat * lat).sqrt();
                new_s = new_s.max(s(ci) + disp[i] + gap);
            }
        }
        disp[j] = (new_s - s(cj)).max(0.0);
    }
    disp
}

fn ring16(c: P2, r: f64) -> Vec<P2> {
    (0..16).map(|k| {
        let t = k as f64 * std::f64::consts::PI / 8.0;
        P2::new(c.x + r * t.cos(), c.y + r * t.sin())
    }).collect()
}

/// A push of `lead` along `heading` by `d`, checked against the room. `None` if it can't be done.
pub fn plan_push(w: &World, fp: &Footprint, lead_id: &str, heading: i32, d: f64) -> Option<Push> {
    let objs = movables(w);
    let lead = objs.iter().position(|o| o.0 == lead_id)?;
    let (dx, dy) = axis(heading);
    let s = |p: P2| p.x * dx + p.y * dy;
    let l = |p: P2| -p.x * dy + p.y * dx;
    let face_half = (fp.radius.powi(2) - fp.front.powi(2)).sqrt();
    let disp = slide(&objs, lead, heading, d, face_half);
    let moved_idx: Vec<usize> = (0..objs.len()).filter(|&i| disp[i] > 1e-6).collect();
    let skip: HashSet<String> = moved_idx.iter().map(|&i| objs[i].0.clone()).collect();
    // Robot start: front face `APPROACH` short of the lead's near edge, aimed at its centre.
    let axle_s = s(objs[lead].1) - objs[lead].2 - fp.front - APPROACH;
    let lat = l(objs[lead].1);
    let start = Pose::new(axle_s * dx - lat * dy, axle_s * dy + lat * dx, heading as f64);
    let dist = APPROACH + d;
    let ring = fp.ring(0.005);
    // Where the robot can go with the pushed objects out of its way.
    let g_clear = w.grids(fp, &skip, &[]);
    let n = (dist / RES).ceil() as usize;
    for k in 0..=n {
        let t = (k as f64 * RES).min(dist);
        let (x, y) = (start.x + dx * t, start.y + dy * t);
        if g_clear.blocked(&ring, x, y, heading as f64) != FREE {
            return None;
        }
    }
    // Nav2 brings the robot to the start with everything where it is now.
    let g_now = w.grids(fp, &HashSet::new(), &[]);
    if !g_now.nav_ok(start.x, start.y) && g_now.blocked(&ring, start.x, start.y, heading as f64) != FREE {
        return None;
    }
    // The pushed objects' paths and final places are clear of everything that stays.
    let mut moved = vec![];
    for &i in &moved_idx {
        let (c, r) = (objs[i].1, objs[i].2);
        let m = (disp[i] / RES).ceil() as usize;
        for k in 0..=m {
            let t = (k as f64 * RES).min(disp[i]);
            let cc = P2::new(c.x + dx * t, c.y + dy * t);
            if g_clear.infl.at(cc.x, cc.y) != FREE || ring16(cc, r).iter().any(|q| g_clear.infl.at(q.x, q.y) != FREE) {
                return None;
            }
        }
        moved.push((objs[i].0.clone(), c, P2::new(c.x + dx * disp[i], c.y + dy * disp[i])));
    }
    Some(Push { pose: start, dist, moved })
}

/// The world with a push applied.
pub fn apply(w: &World, p: &Push) -> World {
    let mut out = w.clone();
    for (id, _, to) in &p.moved {
        if let Some(o) = out.obstacles.iter_mut().find(|o| &o.id == id) {
            if let Shape::Circle { r, .. } = o.shape {
                o.shape = Shape::Circle { c: *to, r };
            }
        }
    }
    out
}

/// The push that undoes `p` as far as pushing can: from the far side, until the first object
/// reaches its old place. (A push closes gaps between objects but cannot reopen them: ADR 0008.)
pub fn plan_restore(after: &World, fp: &Footprint, p: &Push) -> Option<Push> {
    let heading = {
        let (a, b) = (&p.moved[0].1, &p.moved[0].2);
        let (vx, vy) = (a.x - b.x, a.y - b.y);
        if vx.abs() > vy.abs() { if vx > 0.0 { 0 } else { 180 } } else if vy > 0.0 { 90 } else { 270 }
    };
    let (dx, dy) = axis(heading);
    let s = |q: P2| q.x * dx + q.y * dy;
    // The first object reached from the far side is the one with the smallest `s` now.
    let (id, now, home) = p.moved.iter().map(|(id, from, to)| (id, *to, *from)).min_by(|a, b| s(a.1).partial_cmp(&s(b.1)).unwrap())?;
    let d = s(home) - s(now);
    if d <= 0.01 {
        return None;
    }
    plan_push(after, fp, id, heading, d)
}

/// The restore push for what the camera now shows: match each planned object to the observed
/// movable nearest its predicted place (within 0.35 m), then push back from where it really is.
pub fn replan_restore(observed: &World, fp: &Footprint, planned: &Push) -> Option<Push> {
    let obs = movables(observed);
    let mut moved = vec![];
    for (_, home, predicted) in &planned.moved {
        let (id, c, _) = obs.iter().filter(|(_, c, _)| c.dist(predicted) < 0.35).min_by(|a, b| a.1.dist(predicted).partial_cmp(&b.1.dist(predicted)).unwrap())?;
        moved.push((id.clone(), *home, *c));
    }
    plan_restore(observed, fp, &Push { pose: planned.pose, dist: planned.dist, moved })
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::world::tests::kitchen;

    #[test]
    fn pushing_one_bowl_into_the_other_moves_both() {
        let objs = vec![("b0".to_string(), P2::new(0.15, 0.99), 0.09), ("b1".to_string(), P2::new(0.40, 0.99), 0.09)];
        // Face aimed at b1 pushing west (heading 180): b0 is ahead, 7 cm gap.
        let d = slide(&objs, 1, 180, 0.70, 0.21);
        assert!((d[1] - 0.70).abs() < 1e-9);
        assert!((d[0] - (0.70 - 0.07)).abs() < 1e-9, "{:?}", d);
    }

    #[test]
    fn a_push_west_is_planned_and_restored() {
        let w = kitchen(&[(0.15, 0.99), (0.40, 0.99)]);
        let fp = Footprint::single_level();
        let p = plan_push(&w, &fp, "bowl1", 180, 0.82).expect("push west is possible");
        assert_eq!(p.moved.len(), 2);
        assert!(p.pose.x > 0.5 && (p.pose.y - 0.99).abs() < 1e-9, "{:?}", p.pose);
        let after = apply(&w, &p);
        let back = plan_restore(&after, &fp, &p).expect("restore");
        let end = apply(&after, &back);
        let b0 = movables(&end).into_iter().find(|o| o.0 == "bowl0").unwrap().1;
        assert!((b0.x - 0.15).abs() < 0.01, "{b0:?}");
        // The pair stays touching: bowl 1 ends 7 cm short of home, as in the shipped plan.
        let b1 = movables(&end).into_iter().find(|o| o.0 == "bowl1").unwrap().1;
        assert!((b1.x - 0.33).abs() < 0.01, "{b1:?}");
    }

    #[test]
    fn the_restore_follows_where_the_bowls_really_ended_up() {
        let w = kitchen(&[(0.15, 0.99), (0.40, 0.99)]);
        let fp = Footprint::single_level();
        let p = plan_push(&w, &fp, "bowl1", 180, 0.82).unwrap();
        // The sim pushed them 6 cm less far than planned, under other ids.
        let mut seen = apply(&w, &p);
        for o in seen.obstacles.iter_mut() {
            if let Shape::Circle { c, r } = o.shape {
                if o.category == Category::Movable {
                    o.shape = Shape::Circle { c: P2::new(c.x + 0.06, c.y), r };
                    o.id = format!("t{}", o.id);
                }
            }
        }
        let back = replan_restore(&seen, &fp, &p).expect("restore");
        let planned_back = plan_restore(&apply(&w, &p), &fp, &p).unwrap();
        assert!((planned_back.dist - back.dist - 0.06).abs() < 0.011, "{} vs {}", planned_back.dist, back.dist);
    }

    #[test]
    fn a_push_into_the_wall_is_refused() {
        let w = kitchen(&[(0.15, 0.99), (0.40, 0.99)]);
        assert!(plan_push(&w, &Footprint::single_level(), "bowl1", 90, 0.3).is_none());
    }
}
