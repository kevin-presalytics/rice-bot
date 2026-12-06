"""Nav2 servers Rice-Bot uses (N5), one lifecycle manager.

The stock navigation_launch.py also starts route_server, waypoint_follower and
docking_server. mission_manager does its own docking and doesn't use the
others, and docking_server's configure step sometimes failed at startup (a
race in Jazzy), which aborted the whole Nav2 bringup (ADR 0007 §6).

cmd_vel chain (same remaps as stock): controller/behaviors → cmd_vel_nav →
velocity_smoother → cmd_vel_smoothed → collision_monitor → /cmd_vel → can_bridge.
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

NODES = [
    # (package, executable, extra remaps)
    ("nav2_controller", "controller_server", [("cmd_vel", "cmd_vel_nav")]),
    ("nav2_smoother", "smoother_server", []),
    ("nav2_planner", "planner_server", []),
    ("nav2_behaviors", "behavior_server", [("cmd_vel", "cmd_vel_nav")]),
    ("nav2_velocity_smoother", "velocity_smoother", [("cmd_vel", "cmd_vel_nav")]),
    ("nav2_collision_monitor", "collision_monitor", []),
    ("nav2_bt_navigator", "bt_navigator", []),
]


def generate_launch_description():
    share = get_package_share_directory("ricebot_bringup")
    params = LaunchConfiguration("params_file")
    sim = {"use_sim_time": LaunchConfiguration("use_sim_time")}
    tf = [("/tf", "tf"), ("/tf_static", "tf_static")]

    nodes = [
        Node(package=pkg, executable=exe, name=exe, output="screen",
             parameters=[params, sim], remappings=tf + extra, respawn=False)
        for pkg, exe, extra in NODES
    ]
    nodes.append(Node(
        package="nav2_lifecycle_manager", executable="lifecycle_manager",
        name="lifecycle_manager_navigation", output="screen",
        parameters=[sim, {"autostart": True, "node_names": [exe for _, exe, _ in NODES],
                          "bond_timeout": LaunchConfiguration("bond_timeout")}]))

    return LaunchDescription([
        DeclareLaunchArgument("use_sim_time", default_value="false"),
        # Seconds without a heartbeat before the lifecycle manager takes Nav2
        # down; 0 disables bonds. Bonds run on wall time, and a loaded sim host
        # (Gazebo + the whole stack at RTF ~0.9) stalled collision_monitor past
        # 4 s, which shut all of Nav2 down mid-run (ADR 0007 §6).
        DeclareLaunchArgument("bond_timeout", default_value="4.0"),
        DeclareLaunchArgument("params_file", default_value=os.path.join(share, "config", "nav2.yaml")),
        *nodes,
    ])
