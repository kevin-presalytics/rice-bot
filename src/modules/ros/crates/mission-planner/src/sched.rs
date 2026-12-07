//! Which hotspot next (ADR 0010 §6): the most floor per % of battery, within the battery budget.
use crate::cost::*;
use crate::geom::*;
use crate::hotspot::*;

#[derive(Clone, Debug)]
pub struct Scheduler {
    pub model: CostModel,
    /// Battery to keep in hand (A-P08).
    pub reserve_pct: f64,
    /// Expected fraction of a covered area that ends up clean after a pass (the sim's pickup
    /// probability, then measured).
    pub p_clean: f64,
}

impl Scheduler {
    pub fn new(model: CostModel) -> Self {
        Scheduler { model, reserve_pct: ricebot_params::power::LOW_SOC_PCT as f64, p_clean: 0.9 }
    }
}

#[derive(Clone, Debug)]
pub struct Scored {
    pub index: usize,
    /// Expected clean floor (m²), priority-weighted.
    pub value: f64,
    /// Battery for the plan, from where the robot is.
    pub cost_pct: f64,
    /// Battery to get home afterwards.
    pub return_pct: f64,
    /// m² per % of battery.
    pub ratio: f64,
}

impl Scheduler {
    /// Score every candidate; those that fit the budget come back best-first.
    pub fn rank(&self, cands: &[(Hotspot, HotspotPlan)], from: Pose, pre_dock: Pose, soc_pct: f64) -> Vec<Scored> {
        let budget = soc_pct - self.reserve_pct;
        let mut out: Vec<Scored> = cands
            .iter()
            .enumerate()
            .filter(|(_, (_, p))| !p.steps.is_empty() && p.covered_m2 > 0.0)
            .filter_map(|(i, (h, p))| {
                let est = self.model.estimate(from, &p.steps);
                let home = self.model.return_home(est.end, pre_dock);
                let value = p.covered_m2 * h.weight * self.p_clean;
                (est.pct + home.pct <= budget).then(|| Scored { index: i, value, cost_pct: est.pct, return_pct: home.pct, ratio: value / est.pct.max(1e-6) })
            })
            .collect();
        out.sort_by(|a, b| b.ratio.partial_cmp(&a.ratio).unwrap());
        out
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::steps::Step;

    fn cand(id: u32, m2: f64, steps: Vec<Step>) -> (Hotspot, HotspotPlan) {
        (
            Hotspot { id, rect: Rect::new(0.0, 0.0, 1.0, 1.0), weight: 1.0, n_obs: 1 },
            HotspotPlan { steps, covered_m2: m2, target_m2: m2, ..Default::default() },
        )
    }

    #[test]
    fn the_denser_nearer_hotspot_goes_first() {
        let s = Scheduler::new(CostModel::single_level());
        let near = cand(0, 0.20, vec![Step::Plunge(Pose::new(-1.0, 0.0, 90.0), 0.4)]);
        let far = cand(1, 0.20, vec![Step::Plunge(Pose::new(1.5, 1.0, 90.0), 0.4)]);
        let r = s.rank(&[far, near], Pose::new(-1.4, -1.0, 90.0), Pose::new(-1.4, -1.0, 180.0), 80.0);
        assert_eq!(r.len(), 2);
        assert_eq!(r[0].index, 1, "{r:?}"); // `near` was passed second
        assert!(r[0].ratio > r[1].ratio);
    }

    #[test]
    fn a_hotspot_that_does_not_fit_the_battery_is_not_offered() {
        let s = Scheduler::new(CostModel::single_level());
        let big: Vec<Step> = (0..40).map(|k| Step::Plunge(Pose::new(0.0, 0.01 * k as f64, 90.0), 0.5)).collect();
        let c = cand(0, 1.0, big);
        // Plenty of battery: offered. Just above the reserve: not.
        assert_eq!(s.rank(&[c.clone()], Pose::default(), Pose::default(), 90.0).len(), 1);
        assert!(s.rank(&[c], Pose::default(), Pose::default(), 26.0).is_empty());
    }
}
