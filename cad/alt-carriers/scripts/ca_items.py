# Carriers variant: inventory of the base-plate and top-plate features (positions from Params) for the tiled plates.
# Loaded by ca_plan.py, ca_base.py and ca_top.py (after sl_lib.py and ca_lib.py). Items are (name, kind, exprs) with numeric bounding boxes.
import math
def X(e): return ev(E(str(e)))
def cbox(x, y, d): return (X(x) - X(d) / 2, X(x) + X(d) / 2, X(y) - X(d) / 2, X(y) + X(d) / 2)
def rbox(xa, xb, ya, yb): return tuple(X(v) for v in (xa, xb, ya, yb))
def grow(b, m): return (b[0] - m, b[1] + m, b[2] - m, b[3] + m)

M3_CLEAR = [  # screws from below into inserts in parts standing on the plate (positions as in the R 218 model unless they follow a moved part)
    ("-27", "90"), ("-44", "97"), ("-27", "-90"), ("-44", "-97"),
    ("28.1", "84.7"), ("28.1", "95.3"), ("28.1", "-84.7"), ("28.1", "-95.3"),
    ("30.6", "54.6"), ("30.6", "67.4"), ("30.6", "-54.6"), ("30.6", "-67.4"),
    ("26.4", "155.5"), ("37.6", "155.5"), ("26.4", "-155.5"), ("37.6", "-155.5"),
    ("34", "22"), ("34", "-22"),
    ("-49.3", "duct_c_w / 2 + 3"), ("-49.3", "-(duct_c_w / 2 + 3)"),
    ("fan_x + 41", "fan_y + 6"), ("fan_x - 34.6", "fan_y + 20"), ("fan_x + 33", "fan_y - 22"),
    ("estop_x - estop_foot_dx", "estop_panel_y - estop_panel_t - 4"), ("estop_x + estop_foot_dx", "estop_panel_y - estop_panel_t - 4")]
NANO = [("nano_org_x", "nano_org_y"), ("nano_org_x + nano_hole_dy", "nano_org_y"),
        ("nano_org_x", "nano_org_y - nano_hole_dx"), ("nano_org_x + nano_hole_dy", "nano_org_y - nano_hole_dx")]
CASTER = [("caster_x", "caster_hole_pitch / 2"), ("caster_x", "-caster_hole_pitch / 2")]
CRADLES = {"relay": "x", "fuse": "y"}     # charger moved to the top plate; drive_can/power_can removed with the node boards
# stack carrier bosses: 4 M2 pilots at the corners of the lower carrier (world = stk_x0 - v, stk_y0 + ub)
STK = [("stk_x0 - (%s)" % v, "stk_y0 + (%s)" % u) for u in ("stk_lo_L - 12.7", "stk_lo_L - 109.22") for v in ("2.54 - stk_lo_W / 2", "83.82 - stk_lo_W / 2")]   # perfboard grid holes of carrier A (JSON x 12.7 / 109.22, y 2.54 / 83.82), ASSUMED
HUBP = [("hub_x %s 16.5" % a, "hub_y") for a in "+-"]       # hub mounting posts: 2 on the centre line (the hub is also held by foam tape)
def cradle_box(k):
    cx, cy, L, W = X(k + "_x"), X(k + "_y"), X(k + "_L"), X(k + "_W"); m = 0.3 + 1.6 + 0.5
    return (cx - L / 2 - m, cx + L / 2 + m, cy - W / 2 - m, cy + W / 2 + m)
PORT_X = lambda yv: "-sqrt(shell_in_r ^ 2 - (%s) ^ 2)" % yv

def base_static():
    """name -> list of (bbox, must_avoid_seam)"""
    I = {}
    I["Nano"] = [(cbox(x, y, "m25_standoff_dia"), 1) for x, y in NANO]
    I["BatteryRibs"] = [(rbox("battery_x - battery_L / 2 - fit_clear - batt_rib_t", "battery_x - battery_L / 2 - fit_clear", "battery_y - battery_W / 2 + 5", "battery_y + battery_W / 2 - 5"), 1),
                        (rbox("battery_x - battery_L / 2 + 5", "battery_x + battery_L / 2 - 5", "battery_y - battery_W / 2 - fit_clear - batt_rib_t", "battery_y - battery_W / 2 - fit_clear"), 1),
                        (rbox("-85", "-65", "battery_y + battery_W / 2 + fit_clear", "battery_y + battery_W / 2 + fit_clear + batt_rib_t"), 1)]
    I["Cradles"] = [(cradle_box(k), 1) for k in CRADLES]
    I["Caster"] = [(cbox(x, y, "m2_standoff_dia"), 1) for x, y in CASTER]
    I["StackBosses"] = [(cbox(x, y, 8), 1) for x, y in STK]
    I["StackPocket"] = [(rbox("stk_x0 - stk_lo_W / 2", "stk_x0 + stk_lo_W / 2", "stk_y0", "stk_y0 + stk_lo_L"), 1)]
    I["HubPosts"] = [(cbox(x, y, "m2_standoff_dia"), 1) for x, y in HUBP]
    I["Adapter"] = [(rbox("lidar_adapter_x - lidar_adapter_L / 2 - fit_clear - cradle_wall", "lidar_adapter_x + lidar_adapter_L / 2 + fit_clear + cradle_wall", "lidar_adapter_y - lidar_adapter_W / 2", "lidar_adapter_y + lidar_adapter_W / 2"), 1)]
    I["Screws"] = [(cbox(x, y, "m3_clear"), 1) for x, y in M3_CLEAR]
    I["Qi"] = [(cbox("qi_coil_x", "qi_coil_y", "qi_coil_L + 2 * fit_clear"), 1)]
    yo = X("fan_outlet_y"); I["ExhaustHole"] = [(rbox("-turn_radius", "fan_x", "fan_outlet_y - fan_outlet_W / 2 - fit_clear", "fan_outlet_y + fan_outlet_W / 2 + fit_clear"), 1)]
    I["EStopWindow"] = [(rbox("estop_x - estop_head_L / 2 - 1", "estop_x + estop_head_L / 2 + 1", "estop_face_y - estop_head_H", "turn_radius + 2"), 1)]
    px = lambda yv: "-sqrt(shell_in_r ^ 2 - (%s) ^ 2) + 20" % yv       # port holes: drilled along X from 20 mm inside the wall
    I["Ports"] = [(rbox("-turn_radius", px("pwr_sw_y"), "pwr_sw_y - pwr_sw_w / 2", "pwr_sw_y + pwr_sw_w / 2"), 1), (rbox("-turn_radius", px("chg_y"), "chg_y - chg_dia / 2", "chg_y + chg_dia / 2"), 1)]
    return I

def top_static():
    I = {}
    I["Pi"] = [(cbox(x, y, "m25_standoff_dia"), 1) for x, y in PI_ROT]
    I["Pololu"] = [(cbox(x, y, "m2_standoff_dia"), 1) for x, y in POLOLU_ROT]
    I["Hang"] = [(hang_box(v), 1) for v in HANG.values()]
    I["CANable"] = [(rbox("canable_x - canable_H / 2 - fit_clear - cradle_wall", "canable_x + canable_H / 2 + fit_clear + cradle_wall", "canable_y - canable_W / 2", "canable_y + canable_W / 2"), 1)]
    I["CarVac"] = [(cbox(x, y, "m2_standoff_dia"), 1) for x, y in CV_HOLES]
    I["CupEars"] = [(cbox(x, y, "cbore_d"), 1) for x, y in (("cup_ear_x0", "cup_ear_y"), ("cup_ear_x0", "-cup_ear_y"), ("cup_ear_x1", "cup_ear_y"), ("cup_ear_x1", "-cup_ear_y"))]
    I["Hatch"] = [(rbox("bin_x1_sl - hatch_lip", "bin_x0_sl + hatch_lip", "bin_y0_sl - hatch_lip", "bin_y1_sl + hatch_lip"), 1),
                  (rbox("bin_lobe_x1 - hatch_lip", "bin_lobe_x0 + hatch_lip", "bin_y1_sl", "bin_lobe_y1 + hatch_lip"), 1)]
    I["NanoGrille"] = [(rbox("nano_grille_x0", "nano_grille_x0 + 4 * grille_slot + 3 * grille_rib", "nano_grille_y0", "nano_grille_y1"), 1)]
    I["StackRelief"] = [(rbox("stk_rel_xa", "stk_rel_xb", "stk_rel_ya", "stk_rel_yb"), 0)]     # relief in the plate underside over the power DevKit
    I["Lidar"] = [(rbox("lidar_x - lidar_cup_r", "lidar_x + lidar_cup_r", "-lidar_cup_r", "lidar_cup_r"), 1)]
    I["WheelPockets"] = [(rbox("-(wheel_dia / 2 + wheel_top_clear)", "wheel_dia / 2 + wheel_top_clear", "wheel_inner_y - 2", "wheel_inner_y + wheel_width + 2"), 1),
                         (rbox("-(wheel_dia / 2 + wheel_top_clear)", "wheel_dia / 2 + wheel_top_clear", "-(wheel_inner_y + wheel_width + 2)", "-(wheel_inner_y - 2)"), 1)]
    return I

PI_ROT = [("pi_org_x - pi_hole_edge", "pi_org_y - pi_hole_edge"), ("pi_org_x - pi_hole_edge", "pi_org_y - pi_hole_edge - pi_hole_dy"),
          ("pi_org_x - pi_hole_edge - pi_hole_dx", "pi_org_y - pi_hole_edge"), ("pi_org_x - pi_hole_edge - pi_hole_dx", "pi_org_y - pi_hole_edge - pi_hole_dy")]
POLOLU_ROT = [("dcdc50_a_x + d36_hole_d / 2", "dcdc50_a_y - d36_hole_d / 2"), ("dcdc50_a_x - d36_hole_d / 2", "dcdc50_a_y - d36_hole_d / 2"), ("dcdc50_a_x + d36_hole_d / 2", "dcdc50_a_y + d36_hole_d / 2"),
              ("dcdc50_b_x - d36_hole_d / 2", "dcdc50_b_y - d36_hole_d / 2"), ("dcdc50_b_x - d36_hole_d / 2", "dcdc50_b_y + d36_hole_d / 2"), ("dcdc50_b_x + d36_hole_d / 2", "dcdc50_b_y - d36_hole_d / 2"),
              ("dcdc28_x - d28_hole_dy / 2", "dcdc28_y - d28_hole_dx / 2"), ("dcdc28_x + d28_hole_dy / 2", "dcdc28_y + d28_hole_dx / 2")]
CV_HOLES = [("cv_x0 + %s" % a, "cv_y0 + %s" % b) for a in ("2.54", "cv_L - 2.54") for b in ("2.54", "cv_W - 2.54")]   # corner grid holes of carrier C (ASSUMED)
HANG = {"IMU": ("imu_x", "imu_y", "imu_L", "imu_W", "imu_z", "x"), "INA226": ("ina226_x", "ina226_y", "ina226_L", "ina226_W", "ina226_z", "x"),
        "QiBoard": ("qi_board_x", "qi_board_y", "qi_board_L", "qi_board_W", "qi_board_z", "x"),
        "FanDriver": ("fan_driver_x", "fan_driver_y", "fan_driver_L", "fan_driver_W", "fan_driver_z", "x"),
        "Charger": ("charger_x", "charger_y", "charger_L", "charger_W", "charger_z", "y"),
        "FanFET": ("fanfet_x", "fanfet_y", "fanfet_L", "fanfet_W", "fanfet_z", "x"), "INA180": ("ina180_x", "ina180_y", "ina180_L", "ina180_W", "ina180_z", "x"),
        "DRV_L": ("drv_l_x", "drv_l_y", "drv_L", "drv_W", "drv_l_z - drv_pcb_t", "x"), "DRV_R": ("drv_r_x", "drv_r_y", "drv_L", "drv_W", "drv_r_z - drv_pcb_t", "x")}
def hang_box(v):
    cx, cy, L, W = X(v[0]), X(v[1]), X(v[2]), X(v[3]); m = 0.3 + 1.6 + 0.5
    return (cx - L / 2 - m, cx + L / 2 + m, cy - W / 2 - m, cy + W / 2 + m)
