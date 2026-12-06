# ESTOP as last seen on the bus. `active` = the source still asserts it;
# `latched` = nodes stay stopped until SYSTEM_STATE.armed goes 0 -> 1.
uint8 REASON_BUTTON = 1
uint8 REASON_NODE_FAULT = 4
uint8 REASON_PI_REQUEST = 5
uint8 REASON_COMMS_LOSS = 6
std_msgs/Header header
bool active
bool latched
uint8 source
uint8 reason
