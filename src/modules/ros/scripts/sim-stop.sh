#!/usr/bin/env bash
# Stop everything the plant-mode simulation started inside the sim container.
pkill -INT -f "ros2 launch" 2>/dev/null
sleep 2
for p in "ros2 launch" ricebot-plant can-bridge mission-manager parameter_bridge robot_state_publisher "gz sim" ekf_node slam_toolbox nav2 record_run; do
  pkill -f -- "$p" 2>/dev/null
done
exit 0
