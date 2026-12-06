# Component Selection

| | |
|---|---|
| **Status** | Draft v0.3. ✅ = confirmed by the owner. On 2026-11-29 the owner accepted **all remaining recommendations**. Still open: the vacuum (bench test) and specific product picks. The BOM is in [bom.md](bom.md). |
| **Date** | 2026-11-29 |
| **Parent** | [High-Level Design](../docs/high-level-design.md) §3 |
| **Feeds** | `cad/` (envelopes in §13), `bom.md`, `power-budget.md`, `electrical.md` |

The aim is to pick every part that has a physical envelope the CAD model must hold, so chassis design can start. Prices are rough, in USD, for late 2026. **SBC prices have risen sharply through 2026 because of DRAM shortages**, so check before buying.

---

## 1. Summary of recommendations

| # | Area | Recommendation | Alternative |
|---|---|---|---|
| 1 | Main computer ✅ | **Raspberry Pi 4B (4 GB+)** running Ubuntu 24.04 + ROS 2 Jazzy natively. CAD reserves room for a **Pi 5**. | Pi 5 8 GB |
| 2 | Inference ✅ | **Jetson Nano 2 GB** (owned) as a dedicated camera + detector appliance, with **no ROS**. Linked to the Pi over Ethernet. | Pi 5 + Hailo AI HAT+ (no Nano) |
| 3 | CAN nodes ✅ | **ESP32-C6 on all four nodes** ([ADR 0005](../docs/decisions/0005-node-microcontrollers.md)): DevKitC-1 for drive, sensor and power; a small C6 board for vacuum | none (the C3 lacks a pulse counter) |
| 4 | CAN transceivers ✅ | **TI SN65HVD230** breakouts on each ESP32 (e.g. Waveshare SN65HVD230 CAN Board). The Pi uses a USB **CANable 2.0** with candleLight firmware (transceiver built in). | TJA1051T/3 or TCAN1051 on a future carrier PCB |
| 5 | Drive motors ✅ | **JGB37-520 12 V, ~178 RPM, with Hall quadrature encoders** ×2 | Pololu 37D/25D with encoders; Roomba 600 wheel modules |
| 6 | Wheels ✅ | **65–70 mm rubber wheels** on 6 mm D-shaft hubs, in a **3D-printed sprung mount** | Roomba wheel modules (sprung, with wheel-drop switch) |
| 7 | Caster | **Metal ball caster** (Pololu ¾″ or 1″) | Small swivel caster |
| 8 | Motor driver | **Pololu DRV8874** single-channel carrier ×2 (current-sense output) | Cytron MDD3A (dual, no current sense) |
| 9 | IMU | **ICM-42688-P** 6-DoF breakout (SPI) | BNO085 (fusion on the chip) |
| 10 | Camera | **IMX219 CSI color camera, ~100–120° FOV** (e.g. Waveshare IMX219-120), on the Nano | Pi Camera Module 3 Wide (if the Pi 5 + Hailo path is chosen) |
| 11 | Lidar ✅ | **Slamtec RPLIDAR C1** | LDROBOT LD19 |
| 12 | Battery ✅ | **Ready-made 4S LiFePO4 pack with BMS** (12.8 V, ~6 Ah, ~77 Wh, BMS rated above the measured peak, ≥ 15 A target), charged from a **Qi pad** at the home station ([ADR 0003](../docs/decisions/0003-power-system.md)) | Fallback charging: a higher-power inductive module pair |
| 13 | Vacuum | **Cheap, narrow nozzle, no brush roll, no side brush** (owner); nozzle just ahead of the front axle (§10.1). **Fan ✅ (2026-11-30): Wonsmart WS7040-12V brushless blower with its driver board** (§10.2); printed bin, filter frame, duct and nozzle; bench-test nozzle sizes. | WS9290-12V (more flow, but ~180 W and 0.5 kg) |
| 14 | Cliff sensors ✅ | **VL53L4CD (or VL6180X) ToF** ×2 (front corners; no stairs or drops) | TCRT5000 IR (unreliable on dark carpet) |
| 15 | Other | Microswitch bumpers, INA226 battery monitor, e-stop + relay, fuse block, 5 V buck converters, LED floor light, JST-GH bus cables | — |

---

## 2. Compute architecture

The original design ran everything on a Nano 4 GB. The owned board is a **Nano 2 GB**, which changes things:

- 2 GB of RAM **shared between CPU and GPU**
- JetPack 4.6 (Ubuntu 18.04, Python 3.6, CUDA 10.2), so ROS 2 only runs in Docker
- USB-C 5 V/3 A power, one CSI camera port, Gigabit Ethernet, no M.2 Wi-Fi slot

ROS 2 in Docker, slam_toolbox, Nav2 and a TensorRT detector together will not fit in 2 GB. **Running everything on the Nano is ruled out.**

### 2.1 Options

| Option | Main ROS 2 computer | Detection | Pros | Cons |
|---|---|---|---|---|
| A | Nano 2 GB | Nano 2 GB | One board | Not enough RAM; ROS 2 in Docker on JetPack 4.6 |
| **B ✅** | **Pi 4B** | **Nano 2 GB** | ROS 2 Jazzy **native** on Ubuntu 24.04, the same as the dev machine. Nano runs `jetson-inference` natively with no ROS. Uses hardware you own. | Pi 4B is tight for SLAM + Nav2 (see 2.2). Two boards, more power and wiring. |
| C | Pi 5 8 GB | Nano 2 GB | 2–3× the Pi 4B's CPU, lots of headroom | Pi 5 8 GB costs ~$130–175 now; needs 5 V/5 A and active cooling |
| D | Pi 5 | Hailo-8L AI HAT+ or Pi AI Camera | One computer, modern tools, less power | Nano unused; Hailo software is aimed at Raspberry Pi OS (Ubuntu is weaker); model conversion needs Hailo's x86 compiler |
| E | Jetson Orin (if still available) | Orin | One board with GPU and native CAN | Uses the Orin, which was earmarked for builds/upgrade; JetPack 6 is Ubuntu 22.04, so Jazzy needs Docker |

### 2.2 Is a Pi 4B enough?

There's good evidence it is, with care. **TurtleBot 4 runs ROS 2 Jazzy on a Pi 4B** (Ubuntu 24.04) with slam_toolbox and Nav2. Its documentation:
- recommends **asynchronous** slam_toolbox mode on the Pi 4
- notes that running SLAM and Nav2 on a PC improves performance a lot

Mitigations for Rice-Bot:
1. **Mapping** happens once, in MAPPING mode. slam_toolbox can run on the **dev machine** over Wi-Fi, and the map is then saved to the Pi.
2. **Patrol** only needs localization on a saved map (slam_toolbox localization mode or AMCL), which is much lighter than mapping.
3. Detection is off the Pi completely (on the Nano).
4. **Upgrading to a Pi 5 is drop-in:** same footprint and hole pattern. CAD reserves the Pi 5 + Active Cooler height.

### 2.3 Link between Nano and Pi

| Option | Notes |
|---|---|
| **Ethernet + UDP ✅** | A short direct cable. The Nano sends small detection packets (class, confidence, box in pixels) at 5–10 Hz. A small Rust `vision_bridge` node on the Pi publishes `/detections`. The Nano can also stream debug video and record images for training data. |
| Nano runs ROS 2 in Docker | Humble on the Nano wouldn't reliably talk to Jazzy on the Pi. Not recommended. |
| Nano as a **CAN node** (second CANable) | Detections fit in 8-byte frames, and it would make "everything below the Pi is CAN". A nice learning option, but you'd still want Ethernet for debug images. Possible v2. |

Floor projection (pixel → floor coordinates) stays on the Pi, which has the TF tree.

**Decision (2026-11-29):** option B with Ethernet + UDP. See [ADR 0002](../docs/decisions/0002-compute-architecture.md).

---

## 3. CAN nodes: ESP32-C6

| Chip | Pulse counter (encoders) | Motor PWM (MCPWM) | TWAI (CAN) | GPIO | Rust |
|---|---|---|---|---|---|
| ESP32-C3 | **No** | No (LEDC only) | 1 | 22 | Stock RISC-V target |
| **ESP32-C6 ✅** | **Yes (4 units)** | Yes | 2 | 30 | Stock RISC-V target |
| ESP32-S3 / classic | Yes | Yes | 1 | 45 / 34 | Xtensa: needs `espup` |

The drive node needs **hardware quadrature decoding for two encoders**: ~2,500 counts per wheel turn, ~7,000 edges/s per wheel at full speed. The C3 has no pulse counter (PCNT), so it's out.

**Decision (owner, 2026-11-29): ESP32-C6 on all four nodes** ([ADR 0005](../docs/decisions/0005-node-microcontrollers.md)). This matches the "working with ESP32s" goal and keeps one chip, one Rust target (`riscv32imac-unknown-none-elf`), one shared firmware crate, and one debug path (built-in USB-JTAG + `probe-rs`). Non-ESP32 chips for the nodes that don't need Wi-Fi were considered (STM32G4 was the serious alternative) and rejected; see the ADR.

| Node | Board | Why |
|---|---|---|
| Drive | **ESP32-C6-DevKitC-1 (N8)** | ~14 pins; pulse counter for both encoders |
| Sensor | **ESP32-C6-DevKitC-1** | ~17 pins |
| Power | **ESP32-C6-DevKitC-1** | ~12 pins + Wi-Fi; antenna kept clear of metal |
| Vacuum | **Small ESP32-C6 board** ("SuperMini" / "Zero" style, ~22 × 18 mm, ~$4–6) | Only ~6 pins. **Check the board's usable pin count** (and that GPIO for CAN TX/RX and one ADC are free) before buying. |

- **Pin budget (rough):**
  - **Drive:** encoders 4, motor control 4, current-sense ADC 2, fault/sleep 2, CAN 2 = **14**
  - **Sensor:** IMU SPI 5, I²C 2, ToF XSHUT 2, bumpers 2, wheel-drop 2, buzzer/LED 2, CAN 2 = **~17**
  - **Power:** I²C 2 (INA226 battery monitor + charger), charger status 1, pack NTC ADC 1, load switches 2 (Pi, Nano), e-stop/relay sense 2, wake button 1, status LED 1, CAN 2 = **~12**, plus Wi-Fi for remote wake ([battery-and-charging.md](battery-and-charging.md) §2.4)
  - **Vacuum:** fan PWM 1, tachometer 1, current ADC 1, LED light 1, CAN 2 = **~6**
  - Some C6 pins are reserved for USB (GPIO12/13), boot-mode strapping, and flash memory; allocate around them in `firmware-design.md`.
- **Buy:** 5× DevKitC-1 (3 nodes + a bench node + a spare) and 2× C6 mini (vacuum + a spare).
- **Known weakness: the ESP32 ADC** is noisy and non-linear. If motor-current readings on the drive node are too poor for stall detection, add a ~$3 **ADS1115** I²C ADC. The battery is measured by the INA226 anyway.
- **Rust driver maturity:** in `esp-hal` 1.x the **TWAI (CAN) and PCNT drivers are behind the `unstable` feature** (working, but the API may change). Pin exact versions. See [rust.md](../software-architecture/rust.md) §11.


---

## 4. CAN physical layer

| Where | Part | Notes |
|---|---|---|
| ESP32 nodes ✅ | **TI SN65HVD230** breakout ×6 (e.g. Waveshare SN65HVD230 CAN Board) | **Decided (owner asked for the best pick, 2026-11-29).** Why: runs from a single **3.3 V** supply, the same as the ESP32 logic, so there's no level shifting and no 5 V needed; the most widely proven pairing with ESP32 TWAI at 500 kbit/s; bus pins tolerate −4 to +16 V, which covers an accidental short to the 14.6 V battery; ±16 kV ESD protection on the bus pins; tiny and ~$2–5. Wire **Rs to GND** (high-speed mode). **Most breakouts have a 120 Ω resistor fitted: remove it on every node that isn't at the end of the bus.** Avoid the 5 V TJA1050 boards. |
| Pi (robot) | **CANable 2.0** (USB, candleLight firmware → `gs_usb`, shows up as `can0`) | Transceiver built in. Many clones ship with slcan firmware, so flash candleLight. |
| Bench / dev machine | A **second CANable** | For sniffing the bus with `candump` or SavvyCAN, and for HIL tests from the laptop |
| Nano | None (unless the CAN vision-node option is chosen) | |
| Later: carrier PCB | TJA1051T/3 or TCAN1051HGV + an ESD diode (e.g. PESD2CAN) | Better EMC and protection. Fits a later KiCad carrier board. |

**Bus cable: JST-GH 4-pin with the DroneCAN/Pixhawk pinout** (1 = +5 V, 2 = CAN_H, 3 = CAN_L, 4 = GND). Each node has two connectors so the bus daisy-chains. CAN_H and CAN_L are twisted. One cable carries both the bus and 5 V logic power to each node. Using an existing standard means off-the-shelf cables work.

**Termination:** 120 Ω at the CANable (one end) and at the farthest node (the other end). No other node is terminated.

---

## 5. Drive: motors, wheels, caster, driver

### 5.1 Sizing

Assumptions: robot mass ~3 kg, top speed 0.3 m/s (design target 0.5 m/s for headroom), wheel Ø65 mm.

- **Speed:** 0.5 m/s ÷ (π × 0.065 m) ≈ 2.4 rev/s ≈ **147 RPM under load**
- **Torque:** carpet rolling resistance ~0.1 mg ≈ 3 N, plus 0.5 m/s² acceleration ≈ 1.5 N, gives ~4.5 N total. That's ~2.3 N per wheel × 0.0325 m ≈ 0.07 N·m, so **~0.2 N·m (2 kg·cm) per wheel** with a 3× margin. Thresholds and rug edges need the margin.

### 5.2 Options

| Option | Encoder | Suspension | Cost (pair) | Notes |
|---|---|---|---|---|
| **JGB37-520, 12 V, 178 RPM ✅** | Hall **quadrature** on the motor shaft (~11 PPR × gear ratio, ×4 decoding = high resolution) | Design your own (CAD) | ~$30 | Well documented. Ø37 mm × ~75 mm long, so check it fits across the chassis. Stall torque is far beyond what's needed. |
| Pololu 37D / 25D with encoder | Quadrature, 48–64 CPR | Your own | ~$80–100 | Better quality and datasheets; costs more |
| Roomba 500/600 wheel module | **Single-channel** (~509 edges/wheel rev, no direction signal) | **Built-in spring + wheel-drop switch** | ~$30–50 | Made for this job and low-profile. But the single-channel encoder is worse for odometry, the pinout is reverse-engineered, and there's less to design in CAD. |

**Recommendation: JGB37-520 at 178 RPM** with 65–70 mm rubber wheels on 6 mm D-shaft hubs, mounted in a **3D-printed swing-arm with a spring**. Suspension matters for a vacuum robot: it keeps both drive wheels on the floor over thresholds while the nozzle and caster ride low. The sprung mount is also a contained, valuable CAD exercise.

Pick the gear ratio and wheel diameter together. With the 4S LiFePO4 pack the motors see ~12–14.6 V (mostly ~13 V on its flat curve). Rated 178 RPM at 12 V gives about 0.6 m/s at Ø65 mm; the drive node caps PWM duty so the motors never see more than their rating.

### 5.3 Caster

**A metal ball caster** (Pololu ¾″ or 1″ ball) at the rear. It's low-profile and turns in every direction. A small swivel caster is the fallback if dog hair jams the ball. The drive axle is at the front, with the nozzle just ahead of it ([ADR 0004](../docs/decisions/0004-chassis-layout.md)). The caster's height sets the body's level and the nozzle gap.

### 5.4 Motor driver

| Driver | Supply | Current | Current sense | Verdict |
|---|---|---|---|---|
| TB6612FNG | ≤ 13.5 V recommended (15 V max) | 1.2 A continuous / 3.2 A peak | No | Marginal at 12.6 V full charge, and too weak for stalls. ❌ |
| **Pololu DRV8874 carrier ×2 ✅** | 4.5–37 V | ~2.1 A continuous / 6 A peak | **Yes (IPROPI → ADC)** | Current feedback enables stall and jam detection (e.g. a cable wrapped around a wheel). |
| Cytron MDD3A | 4–16 V | 3 A continuous / 5 A peak | No | Simple dual board; fallback |

---

## 6. IMU

The EKF (robot_localization) mainly needs a **good, low-drift yaw-rate gyro**. A magnetometer is useless indoors next to motors and steel, so 6-DoF is enough.

| Part | Type | Notes |
|---|---|---|
| **ICM-42688-P ✅** | 6-DoF, raw data, SPI/I²C | Modern, low-noise gyro, cheap breakouts. Fusion happens in the EKF, which is the learning goal. Community Rust drivers exist; writing your own is a good ESP32 exercise. |
| BNO085 | 9-DoF with fusion on the chip | Gives orientation directly. Its I²C relies on clock stretching, which causes trouble on ESPs (use SPI or UART-RVC mode). Hides the interesting part. |
| BNO055 / MPU-6050 | Older | MPU-6050 is end of life (mostly clones now); BNO055 is dated. ❌ |

Mount it **close to the robot's center of rotation**, rigidly, away from the motors and vacuum (vibration). It sits on the sensor node, so put that node near the center.

---

## 7. Camera

With option B the camera plugs into the **Nano** (one CSI port), so raw images never cross the network.

| Requirement | Value |
|---|---|
| Field of view | Must cover the robot's width (~33 cm) at the near edge of the view (~20 cm ahead, camera ~10 cm up): **≥ ~75° horizontal**. Fisheye lenses (160°) waste pixels and need heavy undistortion. |
| Color | **Yes.** Hazard classes (poop vs. floor) need color. |
| Shutter | Rolling shutter is fine. At 0.3 m/s with a 5 ms exposure, blur is ~1.5 mm, smaller than a rice grain (~6 mm). This **needs good lighting**: see the LED floor light in §11. |
| Driver | IMX219 is supported natively by JetPack 4.6 (`nvarguscamerasrc`). Pi Camera Module 3 (IMX708) is not. |

**Recommendation: IMX219 color module with a ~100–120° (diagonal) lens**, such as the Waveshare IMX219-120. The board is ~25 × 24 mm, connected with a 15-pin CSI ribbon. Check the ribbon length against where the Nano sits in the chassis. Mount it rigidly at a fixed tilt, because the homography calibration depends on it.

---

## 8. Lidar

| | **RPLIDAR C1 ✅** | LDROBOT LD19 |
|---|---|---|
| Technology | DTOF | DTOF |
| Range | 12 m | 0.02–12 m |
| Scan rate / samples | 10 Hz / 5 kHz (0.72° resolution) | 10 Hz / ~4.5 kHz (verify) |
| Size / mass | **55.6 × 55.6 × 41.3 mm, 110 g** | Smaller (verify from the datasheet) |
| Interface | UART, **USB adapter included** | UART (230400 baud); USB adapter often included |
| Enclosure | **IP54** (dust: dog hair) | Exposed rotating top |
| ROS 2 driver | `sllidar_ros2` (Slamtec, mature) | `ldlidar_stl_ros2` (LDROBOT) |
| Price | ~$69–80 | ~$70 |

**Decision (owner, 2026-11-29): RPLIDAR C1.** The deciding factors are the sealed IP54 housing (dog hair at floor level), the mature `sllidar_ros2` driver, and a fully dimensioned datasheet for CAD and Gazebo. It's powered and connected over USB from the Pi. The LD19 was runner-up; its simple streaming protocol would make a good Rust-driver exercise, but it has an exposed spinning head.

**Placement (D-shaped body, [ADR 0004](../docs/decisions/0004-chassis-layout.md)):**
- On top of the body, **centered ~60 mm behind the drive axle**, so its front edge clears the low toe-kick section (front ~75 mm).
- The offset from the rotation center is handled in TF. Turn slowly while mapping to limit scan blur.
- **The scan plane is the highest point:** nothing (e-stop, camera, handles) may rise into it. Expected total height ~135–140 mm, scan plane ~120–130 mm.
- **No requirement to fit under sofas or beds** (owner, 2026-11-29).

**CAD constraint:** the scan plane needs a clear 360° view above every other component, including the e-stop button and the camera mast.

---

## 9. Power

### 9.0 Decision

**A ready-made 4S LiFePO4 pack with BMS**, charged wirelessly from an off-the-shelf Qi pad at the home station, with a dedicated power node. The requirements, purchase checks (P1–P7) and reliability requirements (E1–E5) are in [battery-and-charging.md](battery-and-charging.md), and the rationale is in [ADR 0003](../docs/decisions/0003-power-system.md). The options table below is kept for history.

### 9.1 Battery options considered

| Option | Notes |
|---|---|
| **4S LiFePO4, ready-made pack with BMS ✅** | 12.8 V nominal, 10–14.6 V. Most resistant to thermal runaway, 2000+ cycles, tolerates sitting fully charged. ~600 g for ~77 Wh. |
| 3S Li-ion 18650 pack with BMS | 11.1 V nominal. ~300 g for ~65 Wh, but a higher fire risk when charging unattended and a shorter life when held at full charge |
| LiPo 3S | Fragile and puffs. A worse fire risk in a house robot that runs semi-unattended. ❌ |
| 12 V power-tool battery + adapter | Made to be charged in the tool brand's own charger, and many packs leave low-voltage cutoff to the tool ❌ |
| 24 V (8S LFP) | Half the current, but needs a large boost stage after the Qi receiver ❌ |

### 9.2 Distribution (details in `electrical.md`)

| Item | Recommendation |
|---|---|
| Main connector | XT60 |
| Main switch | DC-rated rocker or key switch, ≥ 20 A |
| E-stop | 22 mm latching mushroom button. It drives the **coil of a 12 V automotive relay** that switches the motor + vacuum rail. A second contact goes to a power-node GPIO so it also sends `ESTOP` on the bus. |
| Fuses | Mini blade fuse block: drive 5 A, vacuum 10–15 A, compute 5 A, logic 3 A |
| Fan breaker | **5 A resettable breaker on the fan branch** (owner, 2026-12-05), after the vacuum-rail fuse and before the fan's current sense; the floor light stays on the rail side. A hardware backstop behind the vacuum node's JAM cutoff (5.0 A for 0.5 s). Type open: an eFuse (defined, fast trip; reset by FAN_EN) or a blade-style thermal breaker (slow near the trip point). A-V15/A-V16 |
| 5 V for the Pi | 5 V 5 A buck (e.g. Pololu D36V50F5 or similar). The lidar is powered from Pi USB. |
| 5 V for the Nano | Separate 5 V 5 A buck → USB-C (the Nano 2 GB needs 5 V/3 A) |
| 5 V for logic | 5 V 3 A buck → JST-GH bus cable → nodes (each DevKit regulates its own 3.3 V) |
| Charging | Qi receiver (9–12 V) → buck-boost CC/CV LFP charger (14.6 V) → pack; controlled by the power node |
| Battery monitoring | **INA226** (or INA228) on the power node's I²C: pack voltage and current, for state of charge and energy logging |

### 9.3 Rough power budget

| Load | Typical | Peak |
|---|---|---|
| Pi 4B (Pi 5) | 4–6 W (5–8 W) | 7 W (12 W) |
| Nano 2 GB | 5–7 W | 10 W |
| Lidar | ~1 W | ~1.5 W |
| ESP32 nodes + sensors + LEDs | ~2 W | 3 W |
| Drive motors | 3–8 W | 30 W (stall) |
| Vacuum (on ~20% of the time) | ~20–40 W while on (throttled WS7040) | 58 W (full speed) |
| **Average** | **~30–40 W** | |

That gives **~1.5 h** of runtime on 65 Wh, which is plenty for patrols. `power-budget.md` will refine this.

---

## 10. Vacuum (prototype first)

**Owner direction (2026-11-29):** keep it **cheap**. Use a **narrow nozzle, not full width**, because most scraps are small and a smaller opening gives more air speed. **No brush roll**: it works like a vacuum-cleaner attachment (fan, filter and bin in the body, a short duct, a shaped nozzle). **No side brush** (decided).

**Why a narrow nozzle helps:** what picks up rice is **air speed at the inlet** (v = Q / A). Grains (~25 mg, ~6 × 2 mm) need roughly 10–20 m/s at the inlet, and kibble needs more. For the same speed:

| Nozzle opening | Area | Airflow needed at 15 m/s |
|---|---|---|
| Full width, 150 × 5 mm | 750 mm² | ~11 L/s (~24 CFM) |
| **Narrow, ~60 × 8 mm** | 480 mm² | **~7 L/s (~15 CFM)** |

So a narrow nozzle needs ~35–50% less airflow, which means a cheaper, smaller fan. The figures above are first estimates for the bench test to confirm.

**Limits that size the nozzle:**
- **Opening height ≥ the largest debris to collect** (~10–15 mm for kibble). Otherwise the front lip **pushes debris ahead** instead of sucking it up ("snowplowing").
- **Too small an opening chokes the fan:** flow falls as restriction rises, so there's an optimum, found on the bench.
- **Narrow means precise:** the nozzle must pass over the detected patch. That relies on floor projection plus odometry being accurate to about ±1–2 cm. Spot-clean approaches drive slowly and straight over the patch (HLD §8.1).

**Fan: an off-the-shelf 12 V brushless blower** (owner, 2026-11-30): see §10.2. The bin, filter frame, duct and nozzle are 3D-printed (good first CAD parts). The fan stays clean: **bin and filter come before the fan**.

**Bench test (Phase 4, pulled early):** try 2–3 printed nozzle sizes against rice and kibble on your actual floors. Measure pickup, snowplowing and motor current.


### 10.1 Nozzle position ✅

**Decided ([ADR 0004](../docs/decisions/0004-chassis-layout.md)):** a D-shaped body with the drive axle at the front, and the nozzle on the centerline **just ahead of the axle**, ~25–40 mm behind the flat front face. Head-on to a cabinet, the nozzle ends up ~25–40 mm from the kick-plate, under the toe-kick. Nothing protrudes. Rejected: a nozzle protruding ~100 mm, and the round, center-axle layouts.

**CAD envelope:** see §10.2 for the fan. Reserve the fan + a printed bin/filter behind the axle, and a **~60 mm wide nozzle** on the centerline just ahead of the axle. Finalize the nozzle after the bench test.

### 10.2 Fan selection ✅

**Decided (owner, 2026-11-30): Wonsmart WS7040-12V** (same blower sold as Weicheng **WM7040-12V**), a brushless centrifugal blower sold with an **external driver board** that takes **0–5 V or PWM** speed input. Bought as a module: motor, impeller and housing come assembled and balanced.

| Spec (manufacturer listing) | WS7040-12V | WS9290-12V (rejected) |
|---|---|---|
| Rated | 12 V, 4.8 A, ~58 W | 12 V, 15.5 A, ~186 W |
| Max pressure | 7.5 kPa | 12 kPa |
| Max flow | ~293 L/min (~4.9 L/s) | ~520 L/min (~8.7 L/s) |
| Size / mass | ~70 mm class, *verify* / ~0.2 kg *approx.* | Ø90 × 114 mm / 0.5 kg |

**Why the 7040:**
- **Power fits the pack.** ≤ 58 W (~4.5 A) at full speed, and much less when throttled. The 9290 would need ~90–140 W at our flow, use most of a 10–15 A BMS rating on its own, and weigh 0.5 kg.
- **Plenty of pressure.** It's a high-pressure fan, so the bin, filter and a small nozzle won't choke it.
- **PWM speed + current sense** let the vacuum node soft-start, throttle and detect clogs. Ventilator-grade blowers are also relatively quiet (good for the dog).

**What it changes — the nozzle is sized to the fan's flow:** design for **~3.5–4 L/s** instead of 7 L/s. A **60 × 5 mm** opening (300 mm²) gives **~12–13 m/s**, inside the 10–20 m/s range for rice. The trade-off is **kibble** (a stretch goal), which needs a 10–15 mm tall opening and so far more flow than either fan gives without snowplowing. Kibble pickup would need a bigger fan later.

**Purchase checks:**
- **Driver input voltage:** the pack runs **12.8 V nominal, up to 14.6 V** when full. Confirm the driver board is rated to ≥ 15 V. If it's 12 V only, power it from a 12 V buck-boost regulator (~5 A, ~$15).
- **Speed (FG/tach) output** on the driver: wanted for the vacuum node's tachometer pin. If missing, rely on current sensing.
- Buy the **listing with the driver board included**, and get the datasheet with the pressure/flow curve and the wiring diagram.

---

## 11. Other sensors and parts

| Part | Qty | Notes |
|---|---|---|
| **Cliff sensors: VL53L4CD (or VL6180X) ToF** ✅ | **2 (front-left, front-right corners).** The home has no stairs or small drops (owner, 2026-11-29), so these are cheap insurance and also catch the robot being lifted at the front. | Measures floor distance directly. TCRT5000 IR reflectance sensors read dark carpet as a cliff. They share an I²C bus with XSHUT lines for addressing. |
| Bumper microswitches (lever type) | 2–4 | Behind a floating front bumper (a CAD part) |
| Wheel-drop switches | 2 | Part of the sprung wheel mount; detect when the robot is lifted |
| **LED floor light** | 1 strip | White LEDs angled low across the camera's view. Even lighting matters a lot for detection, and a low angle makes grains cast shadows. PWM-dimmed from the vacuum node. |
| Buzzer + RGB status LED | 1 each | On the sensor node (the power node has its own status LED) |
| Cooling | 40 mm 5 V fan (Nano); heatsink or Active Cooler (Pi) | Leave airflow paths in the CAD |
| Storage | A2 microSD (Pi), microSD (Nano) | Optionally a USB SSD on the Pi |
| Gamepad | 1 | Any USB/Bluetooth pad (8BitDo, Xbox) for teleop and MAPPING mode |

---

## 12. Bench tools (they support the learning goals)

| Tool | Why |
|---|---|
| **Bench power supply with current limit** | Bring up motors and nodes without letting out magic smoke |
| **Logic analyzer** (a cheap 8-channel unit with sigrok/PulseView, or a Saleae) | Decodes CAN, SPI, I²C and UART. Seeing the CAN bits is central to the CAN goal. |
| Oscilloscope (optional, e.g. a cheap 2-channel) | Shows CAN_H/CAN_L differential signals, ringing, and the effect of termination |
| Multimeter, soldering station, crimpers for JST-GH and XT60 | — |
| Second CANable | §4 |
| Calipers | To check every envelope in §13 against the real parts |

---

## 13. CAD envelopes

Download **vendor STEP files** into `cad/vendor/` where they exist: the Raspberry Pi mechanical drawings, the NVIDIA Jetson Nano 2 GB 3D model, and the Slamtec C1 drawing. **Measure every part with calipers when it arrives.** Values marked *approx.* are placeholders.

| Component | Envelope (L × W × H) | Mass | Status | Placement constraints |
|---|---|---|---|---|
| Jetson Nano 2 GB dev kit | 100 × 80 × 29 mm | ~150 g *approx.* | Verify | Near the front (short CSI ribbon to the camera); fan airflow; Ethernet to the Pi |
| Pi 4B / **Pi 5 + Active Cooler** (design for the Pi 5) | 85 × 56 mm board, holes 58 × 49 mm M2.5; ~25 mm high with cooler *approx.* | ~50 g | Board known; height to verify | USB to the lidar and CANable; Ethernet to the Nano |
| RPLIDAR C1 | 55.6 × 55.6 × 41.3 mm | 110 g | **Verified (datasheet)** | On top, centered ~60 mm behind the axle; clear 360° scan plane; highest point of the robot |
| IMX219-120 camera | ~25 × 24 mm board + lens | ~5 g | Verify | Front, rigid, fixed tilt, sees the floor 20–60 cm ahead |
| ESP32-C6-DevKitC-1 ×3 + C6 mini ×1 | DevKitC-1 ~52 × 26 mm; mini ~22 × 18 mm *approx.* | ~8 g / ~3 g | Verify | Drive node near the motors; sensor node near the center (IMU); vacuum node near the fan; power node in the power bay. The power node needs Wi-Fi reception, so keep its antenna away from metal. |
| SN65HVD230 breakout ×4 | ~20 × 15 mm *approx.* | — | Verify | Next to each ESP32 |
| CANable 2.0 | USB-stick size *approx.* | — | Verify | Pi USB port; one end of the bus |
| ICM-42688-P breakout | ~20 × 15 mm *approx.* | — | Verify | Near the center of rotation, rigid mount |
| JGB37-520 motor + encoder ×2 | Ø37 × ~75 mm + 6 mm D-shaft *approx.* | ~170 g each *approx.* | Verify | Coaxial on the **front axle**, ~40–60 mm behind the flat front; leave a ≥ 65 mm gap between the inner motor ends for the duct |
| Drive wheels ×2 | Ø65–70 × ~26 mm | ~40 g each | Choose a product | At the front corners of the D, inside the body outline |
| Ball caster | Pololu ¾″ / 1″ (height depends on the model) | ~20–40 g | Choose height | Rear; height sets the chassis level |
| DRV8874 carrier ×2 | ~15 × 20 mm *approx.* | — | Verify | Near the motors; heat dissipation |
| Battery: 4S LFP, ready-made | 1×4 row ~130 × 70 × 35 mm, or 2×2 block ~70 × 70 × 70 mm *approx.* | ~600 g | Choose the pack shape before CAD | Low, **just behind the axle** (puts ~60–70% of the weight on the drive wheels); accessible for service |
| Qi receiver coil + charger board | Coil ~Ø50 × few mm; charger ~40 × 30 mm *approx.* | ~30 g | Verify | Coil on the underside, thin plastic skin, no metal within ~10 mm |
| Buck converters ×3 + fuse block + relay | Reserve ~80 × 60 × 30 mm total | ~100 g | Verify | Power bay, away from the IMU |
| E-stop (22 mm mushroom) | ~40 mm head; ~50 mm depth below the panel *approx.* | — | Verify | Top, reachable; **must stay below the lidar scan plane** |
| Vacuum fan + bin + nozzle | **WS7040-12V** blower (~70 mm class, *verify*) + its driver board; printed bin/filter; nozzle ~60 × 5 mm | ~300 g with bin *approx.* | Fan ✅; nozzle after the bench test | Just ahead of the axle (§10.1); at the front-center, ahead of the axle; bin removable |
| ToF cliff sensors ×2 | ~13 × 18 mm breakouts *approx.* | — | Verify | Facing down at the front/side edges, ~10–20 mm above the floor |
| Bumper switches ×2–4 | Microswitch ~20 × 10 × 6 mm *approx.* | — | Verify | Behind the floating bumper |

**Overall targets:**
- **D-shaped footprint**, starting at ~225 mm long × ~340 mm wide (nothing protrudes; [ADR 0004](../docs/decisions/0004-chassis-layout.md))
- **Front section low enough to reach under a cabinet toe-kick** (height and depth to be measured; typical US toe-kick ~100 mm high × 75 mm deep)
- Total mass ≤ 3 kg
- Height ~135–140 mm to the top of the lidar; no under-sofa requirement

---

## 14. Rough cost (excluding the owned Nano)

> **Superseded by [bom.md](bom.md) (~$985, or ~$910 if the Pi is owned)**, which adds the power system chosen later (Qi pad, receiver, charger board, power node, Pololu converters).

| Group | Approx. |
|---|---|
| Pi 4B 4 GB (if not owned) | ~$75 |
| RPLIDAR C1 | ~$70–80 |
| Camera | ~$20–30 |
| CANable 2.0 ×2 | ~$40–70 |
| ESP32-C6-DevKitC-1 ×5 + C6 mini ×2 + SN65HVD230 ×6 | ~$65–85 |
| Motors + wheels + caster + drivers | ~$70–90 |
| IMU + ToF ×4 + INA226 + switches | ~$50–70 |
| Battery + charger + power parts | ~$80–120 |
| Vacuum prototype parts | ~$30–60 |
| Cables, connectors, fasteners, filament | ~$40–60 |
| **Total** | **~$535–710** (plus tools) |

That's above the original HLD estimate of $200–350, mainly because of the Pi and current prices.
- **Biggest savings:** a Pi you already own, one CANable instead of two, and cheaper wheels.
- **Biggest overrun risk:** going to a Pi 5 8 GB (~$130–175).

---

## 15. Open decisions

- [x] **Compute:** Pi 4B + Nano 2 GB ([ADR 0002](../docs/decisions/0002-compute-architecture.md))
- [x] **Drive:** JGB37-520 + custom sprung mount
- [x] **Battery and charging:** ready-made 4S LiFePO4 + Qi pad + power node ([ADR 0003](../docs/decisions/0003-power-system.md))
- [ ] **Home station:** build in v1, or design in now and build later
- [x] **Vacuum fan:** Wonsmart WS7040-12V with driver board (§10.2)
- [ ] **Nozzle size:** bench test (Phase 4)
- [x] **Nano link:** Ethernet/UDP
- [x] HLD updated for the Pi + Nano 2 GB split (v0.4)

## Sources

- Pi pricing in 2026: [Tom's Hardware](https://www.tomshardware.com/raspberry-pi/component-shortages-drive-raspberry-pi-prices-up-by-up-to-23-percent-escalating-lpddr4-lpddr5-costs-trigger-the-third-price-hike-of-the-year), [BGR](https://bgr.com/2150106/raspberry-pi-cost-ram-crisis/), [Raspberry Pi news](https://raspberrypi.com/news/more-memory-driven-price-rises)
- RPLIDAR C1: [Slamtec C1 spec](https://www.slamtec.com/en/C1/Spec), [datasheet](https://files.waveshare.com/wiki/RPLIDAR-C1/SLAMTEC_rplidar_datasheet_C1_v1.0_en.pdf), [DFRobot](https://www.dfrobot.com/product-2803.html); LD19: [Waveshare](https://www.waveshare.com/product/dtof-lidar-ld19.htm)
- ESP32-C6 peripherals: [ESP32-C6 datasheet](https://www.espressif.com/sites/default/files/documentation/esp32-c6_datasheet_en.pdf), [esp-hal](https://docs.rs/crate/esp-hal/latest)
- Roomba wheel modules: [Arduino forum pinout thread](https://forum.arduino.cc/t/tips-and-schematic-pinout-for-hacking-roomba-wheels/636799)
- TurtleBot 4 on the Pi 4B: [Generating a map (async SLAM on the Pi 4)](https://turtlebot.github.io/turtlebot4-user-manual/tutorials/generate_map.html), [TurtleBot 4 Jazzy](https://turtlebot.github.io/turtlebot4-user-manual/changelogs/jazzy.html), [Navigation](https://turtlebot.github.io/turtlebot4-user-manual/tutorials/navigation.html)
