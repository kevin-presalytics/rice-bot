#!/usr/bin/env bash
# Build the ros module inside the sim/pi container:
#   1. colcon workspace (ricebot_msgs, description, sim, bringup)
#   2. Rust crates (r2r nodes, plant, tools) against that workspace
# Usage: scripts/build.sh [cargo args...]   e.g. scripts/build.sh --release
set -eo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
source /opt/ros/jazzy/setup.bash
cd "$here/ros2_ws"
colcon build --symlink-install --event-handlers console_cohesion- 2>&1 | grep -vE "^\s*$" | tail -n 5
source install/setup.bash
cd "$here"
# r2r generates Rust bindings only for these packages (keeps builds short).
export IDL_PACKAGE_FILTER="std_msgs;geometry_msgs;sensor_msgs;nav_msgs;nav2_msgs;diagnostic_msgs;action_msgs;builtin_interfaces;unique_identifier_msgs;rosgraph_msgs;tf2_msgs;geographic_msgs;ros_gz_interfaces;visualization_msgs;slam_toolbox;ricebot_msgs"
cargo build "$@"
