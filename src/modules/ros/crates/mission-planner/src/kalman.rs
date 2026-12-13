//! A Kalman filter for the position of an object that is (nearly) still, seen by one low camera
//! (ADR 0009 §4). How uncertain one sighting is depends strongly on range, mostly along the line of
//! sight, so the covariance is a full 2×2.

/// Symmetric 2×2 covariance `[xx, xy, yy]` (m²).
pub type Cov = [f64; 3];

/// Box-edge noise (px), unknown camera tilt (rad) and heading (rad). ASSUMED; calibrate on hardware.
const PIXEL_SIGMA: f64 = 3.0;
const PITCH_SIGMA: f64 = 0.0087;
const YAW_SIGMA: f64 = 0.02;
/// No estimate is trusted closer than this (m): calibration errors do not average out.
const MIN_SIGMA: f64 = 0.012;

/// Covariance in the map frame of one sighting: `range` m from a camera `height` m up with focal
/// length `f` px, along a ray at angle `bearing` (map frame). `offset` is how far the assumed object
/// centre is beyond the floor point that was measured.
pub fn measurement(range: f64, height: f64, f: f64, bearing: f64, offset: f64) -> Cov {
    // A floor point moves by (d² + h²) / h per radian of ray elevation.
    let per_rad = (range * range + height * height) / height;
    let along = (PIXEL_SIGMA / f * per_rad).powi(2) + (PITCH_SIGMA * per_rad).powi(2) + (0.3 * offset).powi(2) + 0.01f64.powi(2);
    let cross = (PIXEL_SIGMA / f * range).powi(2) + (YAW_SIGMA * range).powi(2) + 0.01f64.powi(2);
    let (s, c) = bearing.sin_cos();
    [along * c * c + cross * s * s, (along - cross) * s * c, along * s * s + cross * c * c]
}

fn inverse(a: Cov) -> Cov {
    let det = (a[0] * a[2] - a[1] * a[1]).max(1e-18);
    [a[2] / det, -a[1] / det, a[0] / det]
}

/// Squared Mahalanobis distance between a track and a sighting.
pub fn distance2(x: [f64; 2], p: Cov, z: [f64; 2], r: Cov) -> f64 {
    let i = inverse([p[0] + r[0], p[1] + r[1], p[2] + r[2]]);
    let (dx, dy) = (z[0] - x[0], z[1] - x[1]);
    i[0] * dx * dx + 2.0 * i[1] * dx * dy + i[2] * dy * dy
}

/// Predict (the object may have drifted: `q` m² added per axis) then correct with sighting `z`.
pub fn update(x: &mut [f64; 2], p: &mut Cov, z: [f64; 2], r: Cov, q: f64) {
    let (a, b, c) = (p[0] + q, p[1], p[2] + q);
    let i = inverse([a + r[0], b + r[1], c + r[2]]);
    // K = P S⁻¹
    let k = [[a * i[0] + b * i[1], a * i[1] + b * i[2]], [b * i[0] + c * i[1], b * i[1] + c * i[2]]];
    let (dx, dy) = (z[0] - x[0], z[1] - x[1]);
    x[0] += k[0][0] * dx + k[0][1] * dy;
    x[1] += k[1][0] * dx + k[1][1] * dy;
    let floor = MIN_SIGMA * MIN_SIGMA;
    *p = [
        ((1.0 - k[0][0]) * a - k[0][1] * b).max(floor),
        (1.0 - k[0][0]) * b - k[0][1] * c,
        ((1.0 - k[1][1]) * c - k[1][0] * b).max(floor),
    ];
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_far_sighting_barely_moves_a_close_one() {
        let near = measurement(0.3, 0.058, 369.5, 0.0, 0.03);
        let far = measurement(1.0, 0.058, 369.5, 0.0, 0.03);
        assert!(far[0] > 25.0 * near[0], "range error grows fast along the ray");
        assert!(far[0] > far[2] * 10.0, "and mostly along it");
        let (mut x, mut p) = ([0.30, 0.0], near);
        update(&mut x, &mut p, [0.50, 0.0], far, 0.0);
        assert!(x[0] > 0.30 && x[0] < 0.32, "moved to {}", x[0]);
        assert!(p[0] < near[0]);
    }

    #[test]
    fn a_close_sighting_corrects_a_far_first_guess() {
        let (mut x, mut p) = ([1.2, 0.0], measurement(1.0, 0.058, 369.5, 0.0, 0.09));
        update(&mut x, &mut p, [0.99, 0.0], measurement(0.3, 0.058, 369.5, 0.0, 0.09), 0.0);
        assert!((x[0] - 0.99).abs() < 0.02, "got {}", x[0]);
    }
}
