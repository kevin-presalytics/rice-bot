//! Checks that `docs/hardware-assumptions.md`, this crate and `robot.yaml`
//! agree. Runs on the host from the repo checkout; inside a module's Docker
//! build only `src/lib` exists, so the files are missing and the test skips.

use ricebot_params::{MODULES, Param};
use std::path::PathBuf;

fn repo() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../..")
}

fn close(a: f64, b: f64) -> bool {
    (a - b).abs() <= 1e-6 * b.abs().max(1e-9)
}

fn all() -> impl Iterator<Item = (&'static str, &'static Param)> {
    MODULES.iter().flat_map(|(m, ps)| ps.iter().map(move |p| (*m, p)))
}

/// Rows look like: | A-W01 | `drive::WHEEL_RADIUS_M` | 0.034 | m | ASSUMED | ... |
#[test]
fn doc_matches_code() {
    let path = repo().join("docs/hardware-assumptions.md");
    let Ok(doc) = std::fs::read_to_string(&path) else {
        eprintln!("skip: {} not found (Docker build context)", path.display());
        return;
    };
    let mut rows = std::collections::HashMap::new();
    for line in doc.lines() {
        let cells: Vec<&str> = line.split('|').map(str::trim).collect();
        if cells.len() > 6 && cells[1].starts_with("A-") {
            rows.insert(cells[1].to_string(), (cells[2].trim_matches('`').to_string(), cells[3].replace(['_', ','], ""), cells[5].to_string()));
        }
    }
    let mut errors = Vec::new();
    for (m, p) in all() {
        let Some((name, value, status)) = rows.remove(p.id) else {
            errors.push(format!("{}: in code but not in the doc", p.id));
            continue;
        };
        let want = format!("{m}::{}", p.name);
        if name != want {
            errors.push(format!("{}: doc names `{name}`, code is `{want}`", p.id));
        }
        match value.parse::<f64>() {
            Ok(v) if close(v, p.value) => {}
            _ => errors.push(format!("{}: doc value {value}, code {}", p.id, p.value)),
        }
        if !status.eq_ignore_ascii_case(&format!("{:?}", p.status)) {
            errors.push(format!("{}: doc status {status}, code {:?}", p.id, p.status));
        }
    }
    for id in rows.keys() {
        errors.push(format!("{id}: in the doc but not in code"));
    }
    assert!(errors.is_empty(), "hardware-assumptions.md and ricebot-params disagree:\n{}", errors.join("\n"));
}

/// Values mirrored in robot.yaml (URDF / Gazebo) must match too.
#[test]
fn robot_yaml_matches_code() {
    let path = repo().join("src/modules/ros/ros2_ws/src/ricebot_description/config/robot.yaml");
    let Ok(yaml) = std::fs::read_to_string(&path) else {
        eprintln!("skip: {} not found (Docker build context)", path.display());
        return;
    };
    // Minimal reader for `section:` / `  key: value  # comment` lines.
    let mut section = String::new();
    let mut map = std::collections::HashMap::new();
    for line in yaml.lines() {
        let body = line.split('#').next().unwrap_or("").trim_end();
        if body.trim().is_empty() {
            continue;
        }
        if !body.starts_with(' ') {
            section = body.trim_end_matches(':').trim().to_string();
        } else if let Some((k, v)) = body.trim().split_once(':') {
            map.insert(format!("{section}.{}", k.trim()), v.trim().to_string());
        }
    }
    use ricebot_params::*;
    let mirrored: &[(&str, f64)] = &[
        ("wheels.radius", drive::WHEEL_RADIUS_M as f64),
        ("wheels.y", drive::TRACK_M as f64 / 2.0),
        ("wheels.mu", drive::WHEEL_MU as f64),
        ("imu.x", imu::MOUNT_X_M as f64),
        ("imu.z", imu::MOUNT_Z_M as f64),
        ("imu.rate", imu::RATE_HZ as f64),
        ("imu.gyro_stddev", imu::GYRO_NOISE_STDDEV_RAD_S as f64),
        ("imu.accel_stddev", imu::ACCEL_NOISE_STDDEV_MPS2 as f64),
        ("motor.rated_voltage", motor::RATED_VOLTAGE_V as f64),
        ("motor.gear_ratio", motor::GEAR_RATIO as f64),
        ("motor.no_load_speed", motor::NO_LOAD_SPEED_RAD_S as f64),
        ("motor.no_load_current", motor::NO_LOAD_CURRENT_A as f64),
        ("motor.stall_torque", motor::STALL_TORQUE_NM as f64),
        ("motor.stall_current", motor::STALL_CURRENT_A as f64),
        ("motor.resistance", motor::RESISTANCE_OHM as f64),
        ("motor.kt", motor::KT_NM_PER_A as f64),
        ("motor.ke", motor::KE_V_S_PER_RAD as f64),
        ("motor.rotor_inertia", motor::ROTOR_INERTIA_KG_M2 as f64),
        ("motor.encoder_ppr", encoder::PPR as f64),
    ];
    let mut errors = Vec::new();
    for (key, want) in mirrored {
        match map.get(*key).and_then(|v| v.parse::<f64>().ok()) {
            Some(v) if (v - want).abs() <= 1e-5 * want.abs().max(1e-6) => {}
            got => errors.push(format!("robot.yaml {key} = {got:?}, ricebot-params = {want}")),
        }
    }
    assert!(errors.is_empty(), "{}", errors.join("\n"));
}
