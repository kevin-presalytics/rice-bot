uint8 STATE_OFF = 0
uint8 STATE_STARTING = 1
uint8 STATE_RUNNING = 2
uint8 STATE_STOPPING = 3
uint8 STATE_JAM = 4
uint8 STATE_FAULT = 5
std_msgs/Header header
uint8 state
float32 current
uint16 rpm
uint8 fan_percent
uint8 cmd_seq_ack
bool overcurrent
bool jam
bool no_tach
bool cmd_timeout
bool estop_latched
bool not_armed
