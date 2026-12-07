"""Rice-Bot in the Gazebo kitchen.

    ros2 launch ricebot_sim sim.launch.py                # GUI
    ros2 launch ricebot_sim sim.launch.py gui:=false     # headless (sensors still render)
    ros2 launch ricebot_sim sim.launch.py rviz:=true
    ros2 launch ricebot_sim sim.launch.py sim_drive:=plant gui:=false   # full chain (ADR 0007)

sim_drive:=gz_diff_drive (default): Gazebo stand-ins (DiffDrive, gz IMU on /imu).
sim_drive:=plant: the ricebot_plant node plays the four ESP32 nodes' hardware;
start the node sims (`docker compose up drive-node sensor-node vacuum-node
power-node`) and can_bridge (ricebot_bringup) separately.

Starts: Gazebo Harmonic with the world, the ROS<->Gazebo bridge, the robot
spawn, the cmd_vel watchdog, and (rsp:=true) robot_state_publisher. On the real robot the Pi runs
robot_state_publisher itself; set rsp:=false when the pi container does.
"""
import os

import re
import tempfile

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, IncludeLaunchDescription, OpaqueFunction
from launch.conditions import IfCondition, LaunchConfigurationEquals
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def _world_path(context):
    """The world SDF, with the target real-time factor written in when rtf != 1.

    Set in the file, not at run time: a gz set_physics call (even with the same
    values) disturbed the physics and made the robot tumble at undock."""
    world = LaunchConfiguration("world").perform(context)
    if not os.path.isabs(world):
        world = os.path.join(get_package_share_directory("ricebot_sim"), "worlds", world)
    rtf = float(LaunchConfiguration("rtf").perform(context))
    if rtf == 1.0:
        return world
    with open(world) as f:
        text = f.read()
    text, n = re.subn(r"<real_time_factor>[^<]*</real_time_factor>", f"<real_time_factor>{rtf}</real_time_factor>", text)
    assert n == 1, "world has no <real_time_factor> to replace"
    out = os.path.join(tempfile.gettempdir(), f"{os.path.splitext(os.path.basename(world))[0]}_rtf{rtf:g}.sdf")
    with open(out, "w") as f:
        f.write(text)
    return out


def _world_name(context):
    """The `<world name=...>` of the SDF (not the file name: kitchen_legacy.sdf is still world "kitchen")."""
    world = LaunchConfiguration("world").perform(context)
    if not os.path.isabs(world):
        world = os.path.join(get_package_share_directory("ricebot_sim"), "worlds", world)
    with open(world) as f:
        m = re.search(r"<world\s+name=[\"']([^\"']+)[\"']", f.read())
    return m.group(1) if m else os.path.splitext(os.path.basename(world))[0]


def _gazebo(context):
    world = _world_path(context)
    gui = LaunchConfiguration("gui").perform(context).lower() == "true"
    # Plant mode starts paused: the plant runs the world in bounded lockstep
    # (run-to-sim-time requests, ADR 0007 §3).
    run = "" if LaunchConfiguration("sim_drive").perform(context) == "plant" else "-r "
    gz_args = f"{run}{world}" if gui else f"{run}-s --headless-rendering {world}"
    return [IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(
            get_package_share_directory("ros_gz_sim"), "launch", "gz_sim.launch.py")),
        launch_arguments={"gz_args": gz_args, "on_exit_shutdown": "true"}.items(),
    )]


def _bridges(context):
    """Common topics + the drive-mode-specific set."""
    cfg = os.path.join(get_package_share_directory("ricebot_sim"), "config")
    mode = LaunchConfiguration("sim_drive").perform(context)
    extra = {"plant": "bridge_plant.yaml", "gz_diff_drive": "bridge_diff_drive.yaml"}.get(mode)
    out = []
    if mode == "plant":
        world = _world_name(context)
        out.append(Node(package="ros_gz_bridge", executable="parameter_bridge", name="gz_control_bridge",
                        arguments=[f"/world/{world}/control@ros_gz_interfaces/srv/ControlWorld"],
                        output="screen"))
    for name, f in [("gz_bridge", "bridge.yaml"), (f"gz_bridge_{mode}", extra)]:
        if f:
            out.append(Node(package="ros_gz_bridge", executable="parameter_bridge", name=name,
                            parameters=[{"config_file": os.path.join(cfg, f), "use_sim_time": True}],
                            output="screen"))
    return out


def _plant(context):
    """ricebot_plant (Rust, built by scripts/build.sh into $CARGO_TARGET_DIR)."""
    world = _world_path(context)
    target = os.environ.get("CARGO_TARGET_DIR", os.path.expanduser("~/target"))
    exe = os.path.join(target, LaunchConfiguration("cargo_profile").perform(context), "ricebot-plant")
    return [ExecuteProcess(
        cmd=[exe, "--ros-args", "-p", "use_sim_time:=true", "-p", f"world_sdf:={world}",
             "-p", "world_name:=" + _world_name(context),
             "-p", "battery_soc:=" + LaunchConfiguration("battery_soc").perform(context),
             "-p", "pickup_probability:=" + LaunchConfiguration("pickup_p").perform(context),
             "-p", "rice_seed:=" + LaunchConfiguration("rice_seed").perform(context),
             "-p", "lockstep_horizon_ms:=" + LaunchConfiguration("lockstep_ms").perform(context)],
        output="screen", name="ricebot_plant")]


def generate_launch_description():
    sim_share = get_package_share_directory("ricebot_sim")
    desc_share = get_package_share_directory("ricebot_description")
    lc = LaunchConfiguration

    return LaunchDescription([
        DeclareLaunchArgument("world", default_value="kitchen.sdf"),
        DeclareLaunchArgument("gui", default_value="true"),
        DeclareLaunchArgument("rviz", default_value="false"),
        DeclareLaunchArgument("rsp", default_value="true"),
        DeclareLaunchArgument("sim_drive", default_value="gz_diff_drive"),
        DeclareLaunchArgument("variant", default_value="master"),   # or single_level
        DeclareLaunchArgument("camera", default_value="true"),      # false: no camera render (faster)
        DeclareLaunchArgument("x", default_value="-1.0"),
        DeclareLaunchArgument("y", default_value="0.3"),
        DeclareLaunchArgument("yaw", default_value="0.0"),
        DeclareLaunchArgument("battery_soc", default_value="0.8"),
        # ADR 0010 §5: probability that a grain in the capture box is lifted, per pass.
        DeclareLaunchArgument("pickup_p", default_value="1.0"),
        DeclareLaunchArgument("rice_seed", default_value="7"),
        # Plant mode: Gazebo's target real-time factor (sim s per wall s).
        # 1 = wall clock; >1 faster (as fast as the host allows); 0 = no limit.
        DeclareLaunchArgument("rtf", default_value="1.0"),
        # How far Gazebo may run ahead of the plant (ms of sim time). Longer =
        # fewer world-control round trips (faster above 1x), but a ROS-side
        # stall lets the robot coast on its last wheel torque for up to this long.
        DeclareLaunchArgument("lockstep_ms", default_value="20"),
        DeclareLaunchArgument("cargo_profile", default_value="debug"),

        OpaqueFunction(function=_gazebo),

        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(desc_share, "launch", "description.launch.py")),
            launch_arguments={"use_sim_time": "true", "rviz": lc("rviz"),
                              "sim_drive": lc("sim_drive"), "variant": lc("variant"),
                              "camera": lc("camera")}.items(),
            condition=IfCondition(lc("rsp")),
        ),

        Node(
            package="ros_gz_sim",
            executable="create",
            arguments=["-name", "ricebot", "-topic", "/robot_description",
                       "-x", lc("x"), "-y", lc("y"), "-z", "0.005", "-Y", lc("yaw")],
            output="screen",
        ),

        # Re-send / time out /cmd_vel like can_bridge does (gz DiffDrive never times out).
        Node(
            package="ricebot_sim",
            executable="cmd_vel_watchdog",
            parameters=[{"use_sim_time": True}],
            output="screen",
            condition=LaunchConfigurationEquals("sim_drive", "gz_diff_drive"),
        ),

        OpaqueFunction(function=_bridges),
        OpaqueFunction(function=_plant, condition=LaunchConfigurationEquals("sim_drive", "plant")),
    ])
