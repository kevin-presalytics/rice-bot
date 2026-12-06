# DRIVE_STATUS: measured wheel speeds (m/s), motor currents (A), faults.
std_msgs/Header header
float32 left_speed
float32 right_speed
float32 left_current
float32 right_current
bool driver_left_fault
bool driver_right_fault
bool stall_left
bool stall_right
bool cmd_timeout
bool estop_latched
bool cliff_block
bool not_armed
