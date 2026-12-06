#!/usr/bin/env python3
"""Generate config/nav2.yaml from the stock Jazzy nav2_bringup params.

Run inside the ros image after a Nav2 upgrade or a geometry change:
    python3 scripts/make_nav2_params.py > config/nav2.yaml
    python3 scripts/make_nav2_params.py single_level > config/nav2_single_level.yaml
Values come from ricebot_description/config/robot.yaml (geometry) and
ricebot-params (speeds/accels, A-D rows); keep them in sync.
"""
import math
import sys

import yaml
from ament_index_python.packages import get_package_share_directory as share

src = yaml.safe_load(open(share("nav2_bringup") + "/params/nav2_params.yaml"))
VARIANT = sys.argv[1] if len(sys.argv) > 1 else "master"
cfg = "robot.yaml" if VARIANT == "master" else f"robot_{VARIANT}.yaml"
robot = yaml.safe_load(open(share("ricebot_description") + "/config/" + cfg))
o = robot["outline"]

# D-shape footprint (ADR 0004): flat front at front_offset, rear arc of
# turn_radius about the axle (base_footprint origin).
R, F = o["turn_radius"], o["front_offset"]
a0 = math.atan2(math.sqrt(R * R - F * F), F)
pts = [[F, -math.sqrt(R * R - F * F)], [F, math.sqrt(R * R - F * F)]]
for i in range(1, 12):
    a = a0 + (2 * math.pi - 2 * a0) * i / 12
    pts.append([R * math.cos(a), R * math.sin(a)])
footprint = "[" + ", ".join(f"[{x:.3f}, {y:.3f}]" for x, y in pts) + "]"

MAX_V, MAX_A = 0.30, 0.50      # A-D: MAX_SPEED_MPS, MAX_ACCEL_MPS2
MAX_W = 2 * MAX_V / robot["wheels"]["y"] / 2 * 0.8   # rad/s with margin

p = lambda node: src[node]["ros__parameters"]
for node in src:
    rp = src[node].get("ros__parameters")
    if rp is None:          # costmaps are nested one level deeper
        rp = src[node][node]["ros__parameters"]
    for k in ("robot_base_frame", "base_frame", "base_frame_id"):
        if k in rp:
            rp[k] = "base_footprint"

p("bt_navigator")["odom_topic"] = "/odometry/filtered"
p("velocity_smoother")["odom_topic"] = "/odometry/filtered"

c = p("controller_server")
c["general_goal_checker"].update(xy_goal_tolerance=0.04, yaw_goal_tolerance=0.10)
c["progress_checker"].update(required_movement_radius=0.15, movement_time_allowance=15.0)
c["FollowPath"] = {
    "plugin": "nav2_regulated_pure_pursuit_controller::RegulatedPurePursuitController",
    "desired_linear_vel": 0.22,
    "lookahead_dist": 0.30,
    "min_lookahead_dist": 0.15,
    "max_lookahead_dist": 0.6,
    "lookahead_time": 1.5,
    "rotate_to_heading_angular_vel": 1.2,
    "transform_tolerance": 0.2,
    "use_velocity_scaled_lookahead_dist": False,
    "min_approach_linear_velocity": 0.05,
    "approach_velocity_scaling_dist": 0.4,
    "use_collision_detection": True,
    "max_allowed_time_to_collision_up_to_carrot": 1.0,
    "use_regulated_linear_velocity_scaling": True,
    "use_cost_regulated_linear_velocity_scaling": False,
    "regulated_linear_scaling_min_radius": 0.5,
    "regulated_linear_scaling_min_speed": 0.08,
    "use_fixed_curvature_lookahead": False,
    "use_rotate_to_heading": True,
    "allow_reversing": False,
    "rotate_to_heading_min_angle": 0.6,
    "max_angular_accel": 2.5,
    "max_robot_pose_search_dist": 10.0,
    "interpolate_curvature_after_goal": False,
}

for name in ("local_costmap", "global_costmap"):
    cm = src[name][name]["ros__parameters"]
    cm.pop("robot_radius", None)
    cm["footprint"] = footprint
    if VARIANT == "single_level":
        # The whole body clears the toe-kick, so Nav2 may bring it to within
        # 0.5 cm of the kick plate (owner, 2026-12-05). The local costmap is
        # 1 cm so the controller's collision check can resolve that gap.
        cm["footprint_padding"] = 0.005
        cm["resolution"] = 0.01 if name == "local_costmap" else 0.025
    else:
        cm["footprint_padding"] = 0.01
        cm["resolution"] = 0.025
    cm["inflation_layer"].update(inflation_radius=0.30, cost_scaling_factor=8.0)
    for layer in ("voxel_layer", "obstacle_layer"):
        if layer in cm:
            cm[layer]["scan"].update(min_obstacle_height=0.0, max_obstacle_height=0.5)
src["local_costmap"]["local_costmap"]["ros__parameters"].update(width=2, height=2)
src["planner_server"]["ros__parameters"]["GridBased"].update(tolerance=0.1, allow_unknown=True)

v = p("velocity_smoother")
v.update(max_velocity=[MAX_V, 0.0, round(MAX_W, 2)], min_velocity=[-MAX_V, 0.0, -round(MAX_W, 2)],
         max_accel=[MAX_A, 0.0, 2.5], max_decel=[-MAX_A, 0.0, -2.5])

cmon = p("collision_monitor")
cmon["scan"].update(min_height=0.0)      # lidar scans at 83.5 mm (single-level design)

# Servers launch/nav2.launch.py doesn't start (mission_manager docks itself).
for unused in ("docking_server", "route_server", "waypoint_follower", "loopback_simulator", "amcl", "map_saver"):
    src.pop(unused, None)

yaml.safe_dump(src, sys.stdout, sort_keys=False, default_flow_style=None)
