# Forwarded as SYSTEM_STATE (10 Hz). armed 0 -> 1 clears an e-stop latch.
uint8 MODE_IDLE = 0
uint8 MODE_MAPPING = 1
uint8 MODE_PATROL = 2
uint8 MODE_SPOT_CLEAN = 3
uint8 MODE_RETURN = 4
uint8 MODE_DOCKED = 5
uint8 MODE_FAULT = 6
uint8 mode
bool armed
bool docking
bool toe_kick_approach
