uint8 CHARGE_NOT_CHARGING = 0
uint8 CHARGE_PRECHARGE = 1
uint8 CHARGE_CC = 2
uint8 CHARGE_CV = 3
uint8 CHARGE_DONE = 4
uint8 CHARGE_FAULT_TEMP = 5
uint8 CHARGE_FAULT_OTHER = 6
uint8 WAKE_POWER_ON = 0
uint8 WAKE_SCHEDULE = 1
uint8 WAKE_BUTTON = 2
uint8 WAKE_WIFI = 3
uint8 WAKE_CHARGE_DONE = 4
std_msgs/Header header
uint8 charge_state
bool pi_rail
bool nano_rail
bool motor_relay_on
bool estop_pressed
bool docked
bool wifi_up
uint8 wake_reason
uint8 pending_shutdown_s
bool charger_i2c_fault
bool monitor_i2c_fault
bool ntc_open
bool over_temp
bool under_voltage
