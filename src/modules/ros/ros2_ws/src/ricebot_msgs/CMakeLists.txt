cmake_minimum_required(VERSION 3.8)
project(ricebot_msgs)
find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)
find_package(std_msgs REQUIRED)
rosidl_generate_interfaces(${PROJECT_NAME}
  msg/Bumpers.msg
  msg/Cliff.msg
  msg/DriveStatus.msg
  msg/Estop.msg
  msg/IndicatorCmd.msg
  msg/PowerCmd.msg
  msg/PowerStatus.msg
  msg/SystemState.msg
  msg/VacuumCmd.msg
  msg/VacuumStatus.msg
  DEPENDENCIES std_msgs
)
ament_export_dependencies(rosidl_default_runtime)
ament_package()
