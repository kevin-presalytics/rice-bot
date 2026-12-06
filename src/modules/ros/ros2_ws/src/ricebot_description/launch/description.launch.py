"""robot_state_publisher for the Rice-Bot URDF (+ optional RViz).

    ros2 launch ricebot_description description.launch.py [rviz:=true] [use_sim_time:=true]
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import Command, LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    share = get_package_share_directory("ricebot_description")
    xacro_file = os.path.join(share, "urdf", "ricebot.urdf.xacro")
    use_sim_time = LaunchConfiguration("use_sim_time")
    robot_description = ParameterValue(
        Command(["xacro ", xacro_file, " sim_drive:=", LaunchConfiguration("sim_drive"),
                 " variant:=", LaunchConfiguration("variant"),
                 " camera:=", LaunchConfiguration("camera")]),
        value_type=str,
    )
    return LaunchDescription([
        DeclareLaunchArgument("use_sim_time", default_value="false"),
        DeclareLaunchArgument("rviz", default_value="false"),
        DeclareLaunchArgument("sim_drive", default_value="gz_diff_drive"),
        # master (robot.yaml) or single_level (robot_single_level.yaml)
        DeclareLaunchArgument("variant", default_value="master"),
        DeclareLaunchArgument("camera", default_value="true"),
        Node(
            package="robot_state_publisher",
            executable="robot_state_publisher",
            parameters=[{"robot_description": robot_description, "use_sim_time": use_sim_time}],
            output="screen",
        ),
        Node(
            package="rviz2",
            executable="rviz2",
            arguments=["-d", os.path.join(share, "rviz", "ricebot.rviz")],
            parameters=[{"use_sim_time": use_sim_time}],
            condition=IfCondition(LaunchConfiguration("rviz")),
            output="screen",
        ),
    ])
