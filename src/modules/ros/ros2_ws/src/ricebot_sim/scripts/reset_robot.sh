#!/usr/bin/env bash
# Put the robot back at a start pose without Gazebo's World → Reset.
#
# Don't use Gazebo's Reset button: it deletes the spawned robot, and
# re-spawning it crashes gz-sim 8 (Harmonic): the camera sensor's render
# object name is still registered, so Ogre throws on the duplicate.
#
#   reset_robot.sh [x y yaw]     default: in front of the dog bowls, facing them
command -v gz >/dev/null || source /opt/ros/jazzy/setup.bash   # gz comes from the ROS vendor packages
set -euo pipefail
X="${1:-0.28}"; Y="${2:-0.35}"; YAW="${3:-1.5708}"
QZ=$(python3 -c "import math; print(math.sin($YAW/2))")
QW=$(python3 -c "import math; print(math.cos($YAW/2))")
gz service -s /world/kitchen/set_pose --reqtype gz.msgs.Pose --reptype gz.msgs.Boolean --timeout 3000 \
  --req "name: \"ricebot\", position: {x: $X, y: $Y, z: 0.005}, orientation: {x: 0, y: 0, z: $QZ, w: $QW}"
