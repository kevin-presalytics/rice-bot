//! `identify_hotspots` and `plan_hotspot` (ADR 0010 §2, §3).
use crate::cover::*;
use crate::geom::*;
use crate::moves::*;
use crate::steps::Step;
use crate::world::*;
use serde::{Deserialize, Serialize};
use std::collections::HashSet;

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Hotspot {
    pub id: u32,
    pub rect: Rect,
    /// Priority weight: how much a square metre of it is worth.
    pub weight: f64,
    /// How many objective detections it was made from.
    pub n_obs: usize,
}

/// A detected objective (rice patch) in the map frame.
#[derive(Clone, Copy, Debug, Serialize, Deserialize)]
pub struct Objective {
    pub at: P2,
    /// Half-size of the patch (m).
    pub radius: f64,
}

#[derive(Clone, Debug)]
pub struct IdentifyOptions {
    /// Objectives closer than this are one hotspot (m).
    pub link: f64,
    /// Padding around the objectives: detection error plus the capture width (m).
    pub pad: f64,
}

impl Default for IdentifyOptions {
    fn default() -> Self {
        IdentifyOptions { link: 0.25, pad: 0.06 }
    }
}

/// Cluster objective detections into rectangles to clean.
pub fn identify_hotspots(objs: &[Objective], bounds: &Rect, opt: &IdentifyOptions) -> Vec<Hotspot> {
    let n = objs.len();
    let mut label: Vec<usize> = (0..n).collect();
    fn find(l: &mut Vec<usize>, i: usize) -> usize {
        let mut r = i;
        while l[r] != r {
            r = l[r];
        }
        l[i] = r;
        r
    }
    for i in 0..n {
        for j in i + 1..n {
            if objs[i].at.dist(&objs[j].at) <= opt.link {
                let (a, b) = (find(&mut label, i), find(&mut label, j));
                label[a] = b;
            }
        }
    }
    let mut groups: Vec<(Rect, usize)> = vec![];
    let mut roots = vec![];
    for i in 0..n {
        let r = find(&mut label, i);
        let o = &objs[i];
        let rect = Rect::new(o.at.x - o.radius - opt.pad, o.at.y - o.radius - opt.pad, o.at.x + o.radius + opt.pad, o.at.y + o.radius + opt.pad);
        match roots.iter().position(|&x| x == r) {
            Some(k) => {
                groups[k].0 = groups[k].0.union(&rect);
                groups[k].1 += 1;
            }
            None => {
                roots.push(r);
                groups.push((rect, 1));
            }
        }
    }
    // Rectangles that now overlap are one hotspot.
    loop {
        let mut merged = false;
        'o: for i in 0..groups.len() {
            for j in i + 1..groups.len() {
                if groups[i].0.near(&groups[j].0, 0.02) {
                    let (r, c) = groups.remove(j);
                    groups[i].0 = groups[i].0.union(&r);
                    groups[i].1 += c;
                    merged = true;
                    break 'o;
                }
            }
        }
        if !merged {
            break;
        }
    }
    groups
        .into_iter()
        .enumerate()
        .map(|(id, (r, c))| {
            let rect = Rect::new(r.x0.max(bounds.x0), r.y0.max(bounds.y0), r.x1.min(bounds.x1), r.y1.min(bounds.y1));
            Hotspot { id: id as u32, rect, weight: 1.0, n_obs: c }
        })
        .collect()
}

#[derive(Clone, Debug)]
pub struct PlanOptions {
    pub allow_push: bool,
    /// A push must open at least this much extra floor (m²) to be worth doing.
    pub min_push_gain_m2: f64,
}

impl Default for PlanOptions {
    fn default() -> Self {
        PlanOptions { allow_push: true, min_push_gain_m2: 0.01 }
    }
}

#[derive(Clone, Debug, Default)]
pub struct HotspotPlan {
    pub steps: Vec<Step>,
    /// Floor the passes cover, and the floor the hotspot has outside obstacles (m²).
    pub covered_m2: f64,
    pub target_m2: f64,
    pub pushes: Vec<Push>,
    pub restore: Option<Push>,
}

fn strips_to_steps(c: &CoverPlan, out: &mut Vec<Step>) {
    for s in &c.strips {
        if let Some(st) = s.stage {
            out.push(Step::Nav(st));
        }
        out.push(Step::Plunge(s.start, (s.dist * 100.0).round() / 100.0));
    }
}

fn mark(mask: &mut [bool], c: &CoverPlan) -> usize {
    let mut n = 0;
    for s in &c.strips {
        for &k in &s.cells {
            if !mask[k as usize] {
                mask[k as usize] = true;
                n += 1;
            }
        }
    }
    n
}

/// Turn one hotspot into passes, and (if it helps) pushes that move objects out of the way
/// and back. Steps are in the planner's frame.
pub fn plan_hotspot(w: &World, fp: &Footprint, hot: &Rect, opt: &PlanOptions) -> HotspotPlan {
    let g0 = w.grids(fp, &HashSet::new(), &[]);
    let c0 = plan_cover(&g0, fp, hot);
    let n = g0.raw.w * g0.raw.h;
    let mut done = vec![false; n];
    mark(&mut done, &c0);
    let mut target = vec![false; n];
    for k in target_cells(&g0, hot, None) {
        target[k as usize] = true;
    }
    let mut plan = HotspotPlan::default();
    // Without a push every pass is made now. With one, only the floor a pushed object will be
    // dragged over or left on is cleaned first; the rest waits until the objects are clear.
    let pre_all = c0.clone(); // used when nothing is pushed

    if opt.allow_push {
        // Which push opens the most floor?
        let near = hot.expand(0.8);
        let mut best: Option<(usize, Push, Push, World)> = None;
        for (id, c, _) in movables(w).into_iter().filter(|(_, c, _)| near.contains(*c)) {
            let _ = c;
            for heading in [0, 90, 180, 270] {
                for step in 1..=12 {
                    let d = 0.1 * step as f64;
                    let Some(p) = plan_push(w, fp, &id, heading, d) else { continue };
                    let after = apply(w, &p);
                    let Some(back) = plan_restore(&after, fp, &p) else { continue };
                    let g1 = after.grids(fp, &HashSet::new(), &[]);
                    let extra = plan_cover_excl(&g1, fp, hot, Some(&done));
                    if best.as_ref().is_none_or(|(g, ..)| extra.covered_cells > *g) {
                        best = Some((extra.covered_cells, p, back, after));
                    }
                }
            }
        }
        if let Some((gain, p, back, after)) = best.filter(|(g, ..)| *g as f64 * RES * RES >= opt.min_push_gain_m2) {
            let _ = gain;
            let g1 = after.grids(fp, &HashSet::new(), &[]);
            // Floor swept or covered by the pushed objects.
            let mut keep = vec![true; n]; // true = skip this cell in the pre-clean
            for (id, from, to) in &p.moved {
                let r = movables(w).iter().find(|m| &m.0 == id).map(|m| m.2).unwrap_or(0.09) + 0.02;
                let len = from.dist(to);
                let m = (len / RES).ceil() as usize + 1;
                for k in 0..=m {
                    let t = (k as f64 / m as f64).min(1.0);
                    let c = P2::new(from.x + (to.x - from.x) * t, from.y + (to.y - from.y) * t);
                    g0.raw.stamp_mask(&mut keep, &Shape::Circle { c, r }, false);
                }
            }
            let pre = plan_cover_excl(&g0, fp, hot, Some(&keep));
            plan.steps.clear();
            strips_to_steps(&pre, &mut plan.steps);
            done = vec![false; n];
            mark(&mut done, &pre);
            let post = plan_cover_excl(&g1, fp, hot, Some(&done));
            for k in target_cells(&g1, hot, None) {
                target[k as usize] = true;
            }
            plan.steps.push(Step::Push(p.pose, (p.dist * 100.0).round() / 100.0));
            mark(&mut done, &post);
            strips_to_steps(&post, &mut plan.steps);
            plan.steps.push(Step::Push(back.pose, (back.dist * 100.0).round() / 100.0));
            plan.pushes.push(p);
            plan.restore = Some(back);
        }
    }
    if plan.pushes.is_empty() {
        strips_to_steps(&pre_all, &mut plan.steps);
    }
    plan.covered_m2 = done.iter().filter(|&&d| d).count() as f64 * RES * RES;
    plan.target_m2 = target.iter().filter(|&&t| t).count() as f64 * RES * RES;
    plan
}

/// Where to stand to look at a hotspot with the camera: facing it from a free pose 0.25-0.5 m
/// away (the camera sees floor from ~8 cm ahead and recognises rice within ~0.5 m).
pub fn inspect_pose(w: &World, fp: &Footprint, hot: &Rect) -> Option<Pose> {
    let g = w.grids(fp, &HashSet::new(), &[]);
    let ring = fp.ring(0.005);
    let c = hot.centre();
    let half = |axis: i32| if axis % 180 == 0 { (hot.x1 - hot.x0) / 2.0 } else { (hot.y1 - hot.y0) / 2.0 };
    let mut best: Option<(f64, Pose)> = None;
    for heading in [0, 90, 180, 270] {
        let t = (heading as f64).to_radians();
        let (dx, dy) = (t.cos(), t.sin());
        // Standing `back` short of the hotspot's near edge, looking along `heading`.
        for back in [0.30, 0.40, 0.22, 0.50] {
            let d = half(heading) + back;
            let p = Pose::new(c.x - dx * d, c.y - dy * d, heading as f64);
            if g.blocked(&ring, p.x, p.y, p.yaw_deg) == FREE && g.nav_ok(p.x, p.y) {
                let score = back + 0.2 * w.start.p().dist(&p.p());
                if best.as_ref().is_none_or(|(s, _)| score < *s) {
                    best = Some((score, p));
                }
                break;
            }
        }
    }
    best.map(|(_, p)| p)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::world::tests::kitchen;

    #[test]
    fn rice_clusters_into_hotspots() {
        let b = Rect::new(-2.0, -1.75, 2.0, 1.75);
        let o = |x, y| Objective { at: P2::new(x, y), radius: 0.03 };
        let hs = identify_hotspots(&[o(0.0, 0.0), o(0.1, 0.05), o(0.2, 0.0), o(1.5, -1.0)], &b, &IdentifyOptions::default());
        assert_eq!(hs.len(), 2);
        let big = hs.iter().find(|h| h.n_obs == 3).unwrap();
        assert!(big.rect.contains(P2::new(0.1, 0.0)) && big.rect.area() < 0.15);
    }

    #[test]
    fn overlapping_hotspots_merge() {
        let b = Rect::new(-2.0, -1.75, 2.0, 1.75);
        let o = |x, y| Objective { at: P2::new(x, y), radius: 0.2 };
        // 0.5 m apart (not linked) but the 0.2 + pad rectangles touch.
        let hs = identify_hotspots(&[o(0.0, 0.0), o(0.5, 0.0)], &b, &IdentifyOptions { link: 0.25, pad: 0.06 });
        assert_eq!(hs.len(), 1);
    }

    #[test]
    fn an_inspection_pose_looks_at_the_hotspot_from_free_floor() {
        let w = kitchen(&[(0.15, 0.99), (0.40, 0.99)]);
        let fp = Footprint::single_level();
        let hot = Rect::new(-0.5, 0.0, -0.3, 0.2);
        let p = inspect_pose(&w, &fp, &hot).expect("pose");
        let (dx, dy) = p.dir();
        let c = hot.centre();
        let ahead = (c.x - p.x) * dx + (c.y - p.y) * dy;
        assert!(ahead > 0.2 && ahead < 0.7, "{p:?} {ahead}");
    }

    #[test]
    fn open_hotspot_needs_no_push() {
        let w = kitchen(&[(0.15, 0.99), (0.40, 0.99)]);
        let p = plan_hotspot(&w, &Footprint::single_level(), &Rect::new(-1.0, -0.1, -0.4, 0.4), &PlanOptions::default());
        assert!(p.pushes.is_empty());
        assert!(p.steps.iter().filter(|s| matches!(s, Step::Plunge(..))).count() >= 5, "{:?}", p.steps);
        assert!(p.covered_m2 / p.target_m2 > 0.99, "{} / {}", p.covered_m2, p.target_m2);
    }

    #[test]
    fn a_hotspot_around_the_bowls_pushes_them_and_puts_them_back() {
        let w = kitchen(&[(0.15, 0.99), (0.40, 0.99)]);
        let hot = Rect::new(-0.3, 0.8, 0.6, 1.25);
        let no_push = plan_hotspot(&w, &Footprint::single_level(), &hot, &PlanOptions { allow_push: false, ..Default::default() });
        let p = plan_hotspot(&w, &Footprint::single_level(), &hot, &PlanOptions::default());
        assert_eq!(p.pushes.len(), 1, "{:?}", p.steps);
        assert!(p.restore.is_some());
        let pushes: Vec<_> = p.steps.iter().filter(|s| matches!(s, Step::Push(..))).collect();
        assert_eq!(pushes.len(), 2, "push out and back");
        assert!(p.covered_m2 > no_push.covered_m2 + 0.05, "{} vs {}", p.covered_m2, no_push.covered_m2);
        eprintln!("{}", crate::steps::to_text(Pose::new(-1.825, -1.0, 180.0), &p.steps));
        eprintln!("covered {:.3} of {:.3} m2 (without pushing: {:.3})", p.covered_m2, p.target_m2, no_push.covered_m2);
        // Push out comes before the second set of passes; restore is last.
        assert!(matches!(p.steps.last(), Some(Step::Push(..))));
    }
}
