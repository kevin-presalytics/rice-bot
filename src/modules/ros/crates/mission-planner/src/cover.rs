//! Floor passes: which straight strips (a staging pose, then a `plunge` along a line)
//! cover a hotspot, given the obstacles and the body.
use crate::geom::*;
use crate::world::*;

/// One floor pass: Nav2 to `stage` (optional), then Nav2 to `start`, then drive `dist`
/// straight ahead with the vacuum on.
#[derive(Clone, Debug)]
pub struct Strip {
    pub start: Pose,
    pub stage: Option<Pose>,
    pub dist: f64,
    /// Target cells this strip is credited with.
    pub cells: Vec<u32>,
}

#[derive(Clone, Debug, Default)]
pub struct CoverPlan {
    pub strips: Vec<Strip>,
    pub target_cells: usize,
    pub covered_cells: usize,
}

impl CoverPlan {
    pub fn covered_m2(&self) -> f64 {
        self.covered_cells as f64 * RES * RES
    }
    pub fn target_m2(&self) -> f64 {
        self.target_cells as f64 * RES * RES
    }
}

#[derive(Clone)]
struct Cand {
    heading: i32, // 0 / 90 / 180 / 270
    lat: f64,
    a: f64,
    dist: f64,
    stage_back: Option<f64>,
    cells: Vec<u32>,
}

fn axis(heading: i32) -> (f64, f64) {
    match heading {
        0 => (1.0, 0.0),
        90 => (0.0, 1.0),
        180 => (-1.0, 0.0),
        _ => (0.0, -1.0),
    }
}

/// Pose at lateral `l`, along `s` for a heading.
fn at(heading: i32, l: f64, s: f64) -> Pose {
    let (dx, dy) = axis(heading);
    Pose::new(s * dx - l * dy, s * dy + l * dx, heading as f64)
}

/// Cells of the hotspot that are not under an obstacle: the floor worth covering.
pub fn target_cells(g: &Grids, hot: &Rect, done: Option<&[bool]>) -> Vec<u32> {
    let mut v = vec![];
    let (i0, j0) = g.raw.ij(hot.x0, hot.y0).unwrap_or((0, 0));
    let (i1, j1) = g.raw.ij(hot.x1 - 1e-6, hot.y1 - 1e-6).unwrap_or((g.raw.w - 1, g.raw.h - 1));
    for j in j0..=j1 {
        for i in i0..=i1 {
            let k = j * g.raw.w + i;
            if g.raw.c[k] == FREE && !done.is_some_and(|d| d[k]) {
                v.push(k as u32);
            }
        }
    }
    v
}

fn candidates(g: &Grids, fp: &Footprint, hot: &Rect, targets: &[u32], headings: &[i32], ring: &[(f64, f64)]) -> Vec<Cand> {
    let mut out = vec![];
    let tol = 0.008;
    let half_w = fp.capture / 2.0 - 0.005;
    let pts: Vec<(u32, P2)> = targets
        .iter()
        .map(|&k| (k, g.raw.centre(k as usize % g.raw.w, k as usize / g.raw.w)))
        .collect();
    for &h in headings {
        let (dx, dy) = axis(h);
        let (s_of, l_of) = (|p: P2| p.x * dx + p.y * dy, |p: P2| -p.x * dy + p.y * dx);
        let corners = [P2::new(hot.x0, hot.y0), P2::new(hot.x1, hot.y0), P2::new(hot.x0, hot.y1), P2::new(hot.x1, hot.y1)];
        let (a0, a1) = (corners.iter().map(|&c| s_of(c)).fold(f64::MAX, f64::min), corners.iter().map(|&c| s_of(c)).fold(f64::MIN, f64::max));
        let (l0, l1) = (corners.iter().map(|&c| l_of(c)).fold(f64::MAX, f64::min), corners.iter().map(|&c| l_of(c)).fold(f64::MIN, f64::max));
        let (s_lo, s_hi) = (a0 - fp.nozzle_x - 0.01, a1 - fp.nozzle_x + 0.01);
        let n_s = ((s_hi - s_lo) / RES).ceil() as usize + 1;
        let mut l = (((l0 - fp.capture / 2.0) / RES).floor()) * RES;
        while l <= l1 + fp.capture / 2.0 {
            // Free runs along this line.
            let free: Vec<bool> = (0..n_s)
                .map(|k| {
                    let p = at(h, l, s_lo + k as f64 * RES);
                    g.blocked(ring, p.x, p.y, h as f64) == FREE
                })
                .collect();
            let mut k = 0;
            while k < n_s {
                if !free[k] {
                    k += 1;
                    continue;
                }
                let k0 = k;
                while k < n_s && free[k] {
                    k += 1;
                }
                let (a, b) = (s_lo + k0 as f64 * RES, s_lo + (k - 1) as f64 * RES);
                if b - a < 0.03 {
                    continue;
                }
                // Contact: a fixture just past the end stops the plunge on the bumper.
                let past = at(h, l, b + 2.0 * RES);
                let contact = g.blocked(ring, past.x, past.y, h as f64) == FIXTURE;
                let reach_b = if contact { b + 0.015 } else { b };
                let cells: Vec<u32> = pts
                    .iter()
                    .filter(|(_, p)| {
                        let (s, lat) = (s_of(*p), l_of(*p) - l);
                        lat.abs() <= half_w && s >= a + fp.nozzle_x - tol && s <= reach_b + fp.nozzle_x + tol
                    })
                    .map(|(c, _)| *c)
                    .collect();
                if cells.is_empty() {
                    continue;
                }
                // Staging: free, joined to the dock side by a turning disc, with a clear run to `a`.
                let mut stage_back = None;
                for back in [0.20, 0.12, 0.06] {
                    let sp = at(h, l, a - back);
                    let clear = (0..=(back / RES).round() as usize).all(|n| {
                        let q = at(h, l, a - n as f64 * RES);
                        g.blocked(ring, q.x, q.y, h as f64) == FREE
                    });
                    if clear && g.nav_ok(sp.x, sp.y) {
                        stage_back = Some(back);
                        break;
                    }
                }
                // Without a staging pose the strip is only usable if Nav2 can reach the start itself.
                let start = at(h, l, a);
                if stage_back.is_none() && !g.nav_ok(start.x, start.y) {
                    continue;
                }
                out.push(Cand { heading: h, lat: l, a, dist: (b - a) + if contact { 0.03 } else { 0.0 }, stage_back, cells });
            }
            l += RES;
        }
    }
    out
}

/// Greedy set cover over the candidates. Returns the chosen candidates with the cells each is credited with.
fn greedy(cands: &[Cand], covered: &mut Vec<bool>, min_gain: usize, prefer: Option<i32>) -> Vec<(usize, Vec<u32>)> {
    let mut chosen = vec![];
    loop {
        let mut best: Option<(usize, usize)> = None;
        for (i, c) in cands.iter().enumerate() {
            let gain = c.cells.iter().filter(|&&k| !covered[k as usize]).count();
            let score = gain * 2 + usize::from(prefer == Some(c.heading));
            if gain >= min_gain && best.is_none_or(|(_, s)| score > s) {
                best = Some((i, score));
            }
        }
        let Some((i, _)) = best else { break };
        let new: Vec<u32> = cands[i].cells.iter().copied().filter(|&k| !covered[k as usize]).collect();
        for &k in &new {
            covered[k as usize] = true;
        }
        chosen.push((i, new));
    }
    chosen
}

/// Plan the floor passes for `hot`. Strips run along one axis (whichever covers more), then
/// a few cross passes pick up what that axis could not reach.
pub fn plan_cover(g: &Grids, fp: &Footprint, hot: &Rect) -> CoverPlan {
    plan_cover_excl(g, fp, hot, None)
}

/// As `plan_cover`, skipping cells already `done` (cleaned earlier in the same hotspot).
pub fn plan_cover_excl(g: &Grids, fp: &Footprint, hot: &Rect, done: Option<&[bool]>) -> CoverPlan {
    let ring = fp.ring(0.005);
    let targets = target_cells(g, hot, done);
    let n = g.raw.w * g.raw.h;
    // Each pass costs a staging move, a spin-up and a back-out: about this many cells' worth of
    // cleaning (m² x 1e4). A pass has to cover more than that to be worth making.
    const PASS_COST_CELLS: usize = 35;
    let mut best: Option<(i64, Vec<(Cand, Vec<u32>)>, Vec<bool>, i32)> = None;
    for axis_pair in [[90, 270], [0, 180]] {
        let cands = candidates(g, fp, hot, &targets, &axis_pair, &ring);
        let mut cov = vec![false; n];
        let ch = greedy(&cands, &mut cov, PASS_COST_CELLS, None);
        let mut picked: Vec<(Cand, Vec<u32>)> = ch.into_iter().map(|(i, c)| (cands[i].clone(), c)).collect();
        let primary = picked.first().map(|(c, _)| c.heading).unwrap_or(axis_pair[0]);
        // Cross passes pick up what this axis could not reach.
        let cross: [i32; 2] = if axis_pair[0] == 90 { [0, 180] } else { [90, 270] };
        let cands2 = candidates(g, fp, hot, &targets, &cross, &ring);
        for (i, cells) in greedy(&cands2, &mut cov, 2 * PASS_COST_CELLS, None) {
            picked.push((cands2[i].clone(), cells));
        }
        let covered = cov.iter().filter(|&&c| c).count() as i64;
        let score = covered - (PASS_COST_CELLS * picked.len()) as i64;
        if best.as_ref().is_none_or(|(sc, ..)| score > *sc) {
            best = Some((score, picked, cov, primary));
        }
    }
    let (_, picked, cov, primary) = best.unwrap();
    let (mut a, mut b): (Vec<_>, Vec<_>) = picked.into_iter().partition(|(c, _)| (c.heading % 180 == 90) == (primary % 180 == 90));
    let key = |c: &Cand| (c.heading, (c.lat * 1000.0) as i64);
    a.sort_by_key(|(c, _)| key(c));
    b.sort_by_key(|(c, _)| key(c));
    let covered_cells = cov.iter().filter(|&&c| c).count();
    let strips = a
        .into_iter()
        .chain(b)
        .map(|(c, cells)| Strip {
            start: at(c.heading, c.lat, c.a),
            stage: c.stage_back.map(|back| at(c.heading, c.lat, c.a - back)),
            dist: c.dist,
            cells,
        })
        .collect();
    CoverPlan { strips, target_cells: targets.len(), covered_cells }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::world::tests::kitchen;
    use std::collections::HashSet;

    fn plan(bowls: &[(f64, f64)], hot: Rect) -> CoverPlan {
        let w = kitchen(bowls);
        let fp = Footprint::single_level();
        let g = w.grids(&fp, &HashSet::new(), &[]);
        plan_cover(&g, &fp, &hot)
    }

    #[test]
    fn open_floor_is_fully_covered_with_close_strips() {
        let p = plan(&[], Rect::new(-0.5, 0.0, 0.3, 0.5));
        assert_eq!(p.covered_cells, p.target_cells, "{} of {}", p.covered_cells, p.target_cells);
        // 0.8 x 0.5 m: the short side across the strips needs 8 (0.5 / 0.07 = 7.1); a few extra is fine.
        let lines = p.strips.len();
        assert!((8..=10).contains(&lines), "{lines} strips");
        assert!(p.strips.iter().all(|s| s.start.yaw_deg == 0.0 || s.start.yaw_deg == 180.0));
        assert!(p.strips.iter().all(|s| s.stage.is_some()));
    }

    #[test]
    fn strips_run_under_the_toe_kick_and_stop_on_the_plinth() {
        let p = plan(&[], Rect::new(-0.1, 1.0, 0.1, 1.27));
        // The nozzle line ends 3 cm short of the plinth when the bumper meets it, so the last
        // 2 cm of the 27 cm hotspot cannot be reached by any pass.
        let frac = p.covered_cells as f64 / p.target_cells as f64;
        assert!(frac > 0.85 && frac < 0.95, "{frac}");
        let s = &p.strips[0];
        assert_eq!(s.start.yaw_deg, 90.0);
        // Ends with the fixture 3 cm past the last free pose: the bumper stops it.
        let end_y = s.start.y + s.dist;
        assert!(end_y > 1.18 && end_y < 1.23, "{end_y}");
    }

    #[test]
    fn bowls_leave_cells_unreachable() {
        // The shipped kitchen: only part of the band beside the bowls can be reached.
        let hot = Rect::new(-0.3, 0.8, 0.6, 1.25);
        let p = plan(&[(0.15, 0.99), (0.40, 0.99)], hot);
        let frac = p.covered_cells as f64 / p.target_cells as f64;
        assert!(frac < 0.85, "{frac}");
        assert!(p.covered_cells > 0);
    }
}

