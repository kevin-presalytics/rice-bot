//! One decision of the supervisor (ADR 0010): from the maps and the battery, what next?
//! A hotspot to clean, somewhere to explore, a sweep to look for rice, or home.
use crate::geom::*;
use crate::hotspot::*;
use crate::mapgrid::*;
use crate::objects::*;
use crate::sched::*;
use crate::steps::Step;
use crate::world::*;
use std::collections::{HashMap, HashSet};

pub struct Input<'a> {
    pub map: &'a MapGrid,
    pub objects: &'a ObjectMap,
    pub pose: Pose,
    pub soc_pct: f64,
    pub seen: &'a Seen,
    /// Hotspots given up on, by `hotspot_key`.
    pub blacklist: &'a HashSet<(i32, i32)>,
    pub sched: &'a Scheduler,
    pub fp: &'a Footprint,
    /// Pre-dock pose in the planner's frame.
    pub pre_dock: Pose,
    /// Frontier goals that have already failed.
    pub avoid: &'a [P2],
}

#[derive(Clone, Debug)]
pub struct Chosen {
    pub hotspot: Hotspot,
    pub plan: HotspotPlan,
    pub scored: Scored,
    pub key: (i32, i32),
    pub inspect: Option<Pose>,
    /// Hotspots and plans considered, with their m²/% (for the log).
    pub ranking: Vec<(u32, f64, f64, f64)>,
}

#[derive(Clone, Debug)]
pub enum Decision {
    Hotspot(Box<Chosen>),
    Explore(Pose),
    Sweep(Pose, Pose),
    Done(String),
}

pub fn hotspot_key(r: &Rect) -> (i32, i32) {
    let c = r.centre();
    ((c.x / 0.25).round() as i32, (c.y / 0.25).round() as i32)
}

pub fn decide(inp: &Input) -> Decision {
    let extra = inp.objects.obstacles();
    let world = inp.map.to_world(extra, inp.pre_dock);
    let hots: Vec<Hotspot> = identify_hotspots(&inp.objects.objectives(), &world.bounds, &IdentifyOptions::default())
        .into_iter()
        .filter(|h| !inp.blacklist.contains(&hotspot_key(&h.rect)))
        .collect();
    let mut cands: Vec<(Hotspot, HotspotPlan)> = vec![];
    for h in hots {
        let mut plan = plan_hotspot(&world, inp.fp, &h.rect, &PlanOptions::default());
        if plan.steps.is_empty() {
            continue;
        }
        if let Some(p) = inspect_pose(&world, inp.fp, &h.rect) {
            plan.steps.push(Step::Inspect(p));
        }
        cands.push((h, plan));
    }
    let ranked = inp.sched.rank(&cands, inp.pose, inp.pre_dock, inp.soc_pct);
    if let Some(best) = ranked.first() {
        let (h, plan) = cands[best.index].clone();
        let inspect = plan.steps.iter().rev().find_map(|s| if let Step::Inspect(p) = s { Some(*p) } else { None });
        let ranking = ranked.iter().map(|s| (cands[s.index].0.id, s.value, s.cost_pct, s.ratio)).collect();
        let key = hotspot_key(&h.rect);
        return Decision::Hotspot(Box::new(Chosen { hotspot: h, plan, scored: best.clone(), key, inspect, ranking }));
    }
    // Nothing worth cleaning that fits the battery. Look for more rice while there is battery to spare.
    let budget = inp.soc_pct - inp.sched.reserve_pct;
    if budget > 8.0 {
        let g = world.grids(inp.fp, &HashSet::new(), &[]);
        if let Some(p) = frontier_goal(inp.map, &g, inp.pose.p(), inp.avoid) {
            return Decision::Explore(p);
        }
        if let Some((a, b)) = next_sweep(&g, inp.seen, inp.pose.p()) {
            return Decision::Sweep(a, b);
        }
    }
    let why = if cands.is_empty() { "no hotspots left and the floor has been seen" } else { "the remaining hotspots do not fit the battery" };
    Decision::Done(why.to_string())
}

/// Hotspot bookkeeping across decisions: how many times each was tried.
#[derive(Default)]
pub struct Attempts(pub HashMap<(i32, i32), u32>);

#[cfg(test)]
mod tests {
    use super::*;
    use crate::cost::CostModel;
    use crate::world::tests::kitchen;

    /// The kitchen as a SLAM map (fixtures only), in world coordinates, 5 cm cells.
    fn slam_map(known: bool) -> MapGrid {
        let w = kitchen(&[]);
        let fp = Footprint::single_level();
        let g = w.grids(&fp, &Default::default(), &[]);
        let (res, ox, oy) = (0.05, -2.2, -2.0);
        let (nw, nh) = (88usize, 80usize);
        let mut data = vec![-1i8; nw * nh];
        for j in 0..nh {
            for i in 0..nw {
                let (x, y) = (ox + (i as f64 + 0.5) * res, oy + (j as f64 + 0.5) * res);
                if !known && x > -1.0 {
                    continue; // only the strip by the dock is known
                }
                // The room, one wall cell thick, and nothing known beyond it (as slam_toolbox draws it).
                let out = (x < -2.0 || x > 2.0 || y < -1.75 || y > 1.75) as i32;
                let far = (x < -2.06 || x > 2.06 || y < -1.81 || y > 1.81) as i32;
                data[j * nw + i] = if far == 1 { -1 } else if out == 1 { 100 } else if g.raw.at(x, y) == FREE { 0 } else { 100 };
            }
        }
        MapGrid { res, ox, oy, w: nw, h: nh, data }
    }

    fn bowls() -> Vec<Track> {
        [(0.15, 0.99), (0.40, 0.99)]
            .iter()
            .enumerate()
            .map(|(k, (x, y))| Track { id: k as u32, class: "dog_bowl".into(), category: Category::Movable, x: *x, y: *y, cov: [1e-4, 0.0, 1e-4], r: 0.09, hw: 0.0, hd: 0.0, conf: 0.9, n_obs: 9, first_seen: 0.0, last_seen: 1.0, home: Some([*x, *y]), confirmed: true })
            .collect()
    }

    fn rice(id: u32, x: f64, y: f64) -> Track {
        Track { id, class: "rice_patch".into(), category: Category::Objective, x, y, cov: [1e-4, 0.0, 1e-4], r: 0.045, hw: 0.0, hd: 0.0, conf: 0.8, n_obs: 9, first_seen: 0.0, last_seen: 1.0, home: None, confirmed: true }
    }

    fn inp<'a>(map: &'a MapGrid, o: &'a ObjectMap, seen: &'a Seen, bl: &'a HashSet<(i32, i32)>, s: &'a Scheduler, fp: &'a Footprint) -> Input<'a> {
        Input { map, objects: o, pose: Pose::new(-1.4, -1.0, 0.0), soc_pct: 80.0, seen, blacklist: bl, sched: s, fp, pre_dock: Pose::new(-1.425, -1.0, 180.0), avoid: &[] }
    }

    #[test]
    fn rice_in_the_open_is_chosen_and_ends_in_an_inspection() {
        let (map, fp) = (slam_map(true), Footprint::single_level());
        let objs = ObjectMap { vision_t: 0.0, t: 0.0, tracks: vec![rice(10, -0.6, 0.2), rice(11, -0.55, 0.25)] };
        let seen = Seen::new(&map.bounds());
        let (bl, s) = (HashSet::new(), Scheduler::new(CostModel::single_level()));
        match decide(&inp(&map, &objs, &seen, &bl, &s, &fp)) {
            Decision::Hotspot(c) => {
                assert!(c.plan.covered_m2 > 0.02, "{:?}", c.plan.covered_m2);
                assert!(matches!(c.plan.steps.last(), Some(Step::Inspect(_))));
                assert!(c.scored.ratio > 0.0);
            }
            d => panic!("{d:?}"),
        }
    }

    #[test]
    fn rice_between_the_bowls_pushes_them() {
        let (map, fp) = (slam_map(true), Footprint::single_level());
        let objs = ObjectMap { vision_t: 0.0, t: 0.0, tracks: [bowls(), vec![rice(10, 0.27, 0.99)]].concat() };
        let seen = Seen::new(&map.bounds());
        let (bl, s) = (HashSet::new(), Scheduler::new(CostModel::single_level()));
        match decide(&inp(&map, &objs, &seen, &bl, &s, &fp)) {
            Decision::Hotspot(c) => assert_eq!(c.plan.pushes.len(), 1, "{:?}", c.plan.steps),
            d => panic!("{d:?}"),
        }
    }

    #[test]
    fn with_no_rice_it_explores_then_sweeps_then_finishes() {
        let fp = Footprint::single_level();
        let (bl, s) = (HashSet::new(), Scheduler::new(CostModel::single_level()));
        let objs = ObjectMap::default();
        // Half-known map: a frontier to go to.
        let m1 = slam_map(false);
        let seen = Seen::new(&m1.bounds());
        assert!(matches!(decide(&inp(&m1, &objs, &seen, &bl, &s, &fp)), Decision::Explore(_)));
        // Known map, nothing seen yet: sweep.
        let m2 = slam_map(true);
        let mut seen = Seen::new(&m2.bounds());
        assert!(matches!(decide(&inp(&m2, &objs, &seen, &bl, &s, &fp)), Decision::Sweep(..)));
        // Everything seen: done.
        seen.seen.iter_mut().for_each(|v| *v = true);
        assert!(matches!(decide(&inp(&m2, &objs, &seen, &bl, &s, &fp)), Decision::Done(_)));
    }

    #[test]
    fn a_blacklisted_hotspot_is_left_alone() {
        let (map, fp) = (slam_map(true), Footprint::single_level());
        let objs = ObjectMap { vision_t: 0.0, t: 0.0, tracks: vec![rice(10, -0.6, 0.2)] };
        let mut seen = Seen::new(&map.bounds());
        seen.seen.iter_mut().for_each(|v| *v = true);
        let s = Scheduler::new(CostModel::single_level());
        let first = decide(&inp(&map, &objs, &seen, &HashSet::new(), &s, &fp));
        let Decision::Hotspot(c) = first else { panic!() };
        let bl: HashSet<_> = [c.key].into_iter().collect();
        assert!(matches!(decide(&inp(&map, &objs, &seen, &bl, &s, &fp)), Decision::Done(_)));
    }
}
