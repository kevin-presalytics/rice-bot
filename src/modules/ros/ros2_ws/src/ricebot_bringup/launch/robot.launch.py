"""The Pi's software stack (ros2-architecture.md §1–2).

    ros2 launch ricebot_bringup robot.launch.py                       # real robot
    ros2 launch ricebot_bringup robot.launch.py use_sim_time:=true    # against the sim (sim_drive:=plant)
    ... variant:=single_level   # the single-level design (cad/alt-single-level): its Nav2
                                # footprint and kitchen plan

Starts: can_bridge (N1), ekf (N2), slam_toolbox (N4), Nav2 (N5) and
mission_manager (N10, mission:=false to leave it out). robot_state_publisher
comes from ricebot_sim's launch in the sim (rsp:=true there).
Nav2 runs as separate processes for now (one container later, §2), only the
servers we use (launch/nav2.launch.py).

The Rust nodes are cargo binaries (scripts/build.sh); `cargo_profile` picks
debug or release from $CARGO_TARGET_DIR.
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, IncludeLaunchDescription, OpaqueFunction
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PythonExpression
from launch_ros.actions import Node


def _rust_nodes(context):
    lc = lambda n: LaunchConfiguration(n).perform(context)
    target = os.environ.get("CARGO_TARGET_DIR", os.path.expanduser("~/target"))
    bindir = os.path.join(target, lc("cargo_profile"))
    sim = f"use_sim_time:={lc('use_sim_time')}"
    out = [ExecuteProcess(cmd=[os.path.join(bindir, "can-bridge"), "--ros-args", "-p", sim,
                               "-p", f"can_iface:={lc('can_iface')}"],
                          output="screen", name="can_bridge")]
    auto = lc("autonomous").lower() == "true"
    if lc("mission").lower() == "true":
        out.append(ExecuteProcess(
            cmd=[os.path.join(bindir, "mission-manager"), "--ros-args", "-p", sim,
                 "-p", f"mission_file:={lc('mission_file')}", "-p", f"map_dir:={lc('map_dir')}",
                 "-p", f"power_down:={lc('power_down')}", "-p", f"autonomous:={lc('autonomous')}"],
            output="screen", name="mission_manager"))
    if auto or lc("semantic_map").lower() == "true":
        # ADR 0009: the object layer. Detections arrive from the Nano (the sim's sim_detector.py) over UDP.
        out.append(ExecuteProcess(
            cmd=[os.path.join(bindir, "semantic-map"), "--ros-args", "-p", sim,
                 "-p", f"map_dir:={lc('map_dir')}", "-p", f"udp_port:={lc('detections_port')}",
                 "-p", f"load_saved:={lc('load_objects')}"],
            output="screen", name="semantic_map"))
    return out


def generate_launch_description():
    share = get_package_share_directory("ricebot_bringup")
    cfg = lambda f: os.path.join(share, "config", f)
    lc = LaunchConfiguration
    sim = {"use_sim_time": lc("use_sim_time")}
    # Per-variant files: nav2.yaml / nav2_single_level.yaml, kitchen_mission[_single_level].txt
    suffix = PythonExpression(["'' if '", lc("variant"), "' == 'master' else '_", lc("variant"), "'"])
    per_variant = lambda stem, ext: [os.path.join(share, "config", stem), suffix, ext]

    return LaunchDescription([
        DeclareLaunchArgument("use_sim_time", default_value="false"),
        DeclareLaunchArgument("variant", default_value="master"),
        DeclareLaunchArgument("can_iface", default_value=os.environ.get("CAN_IFACE", "can0")),
        DeclareLaunchArgument("cargo_profile", default_value="debug"),
        DeclareLaunchArgument("mission", default_value="true"),
        DeclareLaunchArgument("mission_file", default_value=per_variant("kitchen_mission", ".txt")),
        DeclareLaunchArgument("map_dir", default_value=os.path.expanduser("~/ricebot_maps")),
        DeclareLaunchArgument("power_down", default_value="false"),
        # ADR 0010: plan the mission from the map and the object layer instead of reading mission_file.
        DeclareLaunchArgument("autonomous", default_value="false"),
        DeclareLaunchArgument("semantic_map", default_value="false"),
        DeclareLaunchArgument("detections_port", default_value="5800"),
        DeclareLaunchArgument("load_objects", default_value="false"),   # start from the saved object layer
        DeclareLaunchArgument("nav2", default_value="true"),
        DeclareLaunchArgument("bond_timeout", default_value="4.0"),

        OpaqueFunction(function=_rust_nodes),

        Node(package="robot_localization", executable="ekf_node", name="ekf_filter_node",
             parameters=[cfg("ekf.yaml"), sim], output="screen"),

        # slam_toolbox is a lifecycle node in Jazzy: its own launch configures + activates it.
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(
                get_package_share_directory("slam_toolbox"), "launch", "online_async_launch.py")),
            launch_arguments={"use_sim_time": lc("use_sim_time"), "slam_params_file": cfg("slam.yaml"),
                              "autostart": "true"}.items(),
        ),

        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(share, "launch", "nav2.launch.py")),
            launch_arguments={"use_sim_time": lc("use_sim_time"), "params_file": per_variant("nav2", ".yaml"),
                              "bond_timeout": lc("bond_timeout")}.items(),
            condition=IfCondition(lc("nav2")),
        ),
    ])
