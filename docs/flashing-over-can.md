# Flashing the nodes over CAN (UDS): procedure

Status: **PROPOSED** with [ADR 0014](decisions/0014-firmware-update-over-can.md). Nothing here is built. Steps marked *verify* depend on parts or crates not yet checked. Numbers marked ASSUMED are placeholders.

Applies to the four ESP32-C6 nodes (drive, sensor, vacuum, power). The Pi runs the host tool; the nodes run a UDS server inside the normal firmware.

## 0. What flashing over CAN does and does not cover

| Situation | Method |
|---|---|
| Routine update of an installed node | **CAN (UDS)**, from the Pi, no tools, robot closed |
| First flash of a new board; replacing a node; a node that no longer boots or no longer answers CAN | **USB on the bench**: lift the DevKit out of its sockets (it is on female headers on the carrier), flash it, put it back |
| The Pi, the Nano, the CANable | not covered (Pi: its own SD card; Nano: its own SD card; CANable: candleLight, USB) |

The CAD does not need a USB cable reach to the DevKits. It does need each DevKit (and the SuperMini) to be **lifted straight out of its sockets** (about 10 mm lift clearance above the module, ASSUMED).

## 1. Layout of a node's flash (proposed)

| Partition | Purpose |
|---|---|
| bootloader | ESP-IDF second-stage bootloader, built with **app rollback enabled** (see risk 1) |
| partition table, nvs | as usual (nvs also holds the persisted SoC on the power node) |
| otadata | which slot is active, and whether it is *new / pending verify / valid* |
| ota_0, ota_1 | two app slots of equal size. Updates always write the **inactive** slot |

Sizes: the DevKitC-1 variant used (N8) has 8 MB flash (component-selection §3), so slots of about 3 MB fit. The SuperMini's flash size is not stated in the pages I read (typically 4 MB): *verify*. **An image must fit one slot**; check the release image size against the slot in CI.

## 2. CAN identifiers and framing (proposed; goes in the DBC)

- Classic CAN 2.0B, 11-bit IDs, 500 kbit/s (the C6 has no CAN FD): UDS (ISO 14229) over ISO-TP (ISO 15765-2), 8-byte frames, 7 data bytes per consecutive frame.
- IDs inside the range the protocol already reserves (`0x600-0x6FF`, "parameter get/set, later"): **request `0x640 + node_id`**, **response `0x650 + node_id`**, node ids as in `can-protocol.md` (drive 2, sensor 3, vacuum 4, power 5). Add both as raw 8-byte messages to `ricebot.dbc` so `canmon` and the sim know them.
- Priority: these IDs sit below the safety, command and telemetry ranges, so control and ESTOP frames always win arbitration against a transfer.
- ISO-TP parameters: block size and minimum separation time (STmin) are set by the node in its flow-control frames: start at block size 8, STmin 1 ms (ASSUMED), then measure.

Throughput, as arithmetic only (not measured): 7 data bytes per ~125-135 bit frame (the repo's worst-case figure is 135 bits, `can-protocol.md` §3) is about 26-28 kB/s on an empty bus. A 600 kB image is about 25-30 s of pure bus time, more with flow-control gaps, flash erase and write (one 4 kB sector erase takes tens of ms). **Plan for about a minute to two minutes per node. Measure it.**

## 3. UDS services used

| Service | Use |
|---|---|
| `0x10` DiagnosticSessionControl | `01` default, `02` programming session (the node then stops its normal control outputs and enters its safe state) |
| `0x3E` TesterPresent | keepalive every 2 s during programming; the node leaves the session after 5 s of silence (ASSUMED) |
| `0x27` SecurityAccess | seed/key to enter programming. Purpose is only to stop an accidental update, not to resist an attacker: a fixed shared key built into the node and the host tool (ASSUMED sufficient for a robot on a home network; revisit if it ever leaves the house) |
| `0x34` RequestDownload | host announces length (and the target slot is implied: always the inactive one) |
| `0x36` TransferData | blocks of 4 kB (the flash sector), each with a block counter |
| `0x37` RequestTransferExit | end of data |
| `0x31` RoutineControl | `check image` (node computes the SHA-256 of the written slot and compares it with the hash the host sent; also lets the ESP-IDF image check run), then `activate` (set otadata so the new slot boots once, as *pending verify*) |
| `0x11` ECUReset | hard reset into the new image |
| `0x22` ReadDataByIdentifier | version, git hash, active slot, otadata state (the same data as `BOOT_INFO`, on request) |

Negative responses (`0x7F`) carry the standard codes: the host tool stops on any of them and reports the node and the code.

## 4. Preconditions (the host tool checks all of them and refuses otherwise)

1. No mission running; drive and vacuum **commanded off**; the **motor and vacuum rail relay is open** (the 12 V rails are dead). Programming session on the drive or vacuum node must never leave an output driven.
2. Pack SoC at or above a threshold (30 %, ASSUMED) or the robot is docked and charging. A brown-out in the middle of a write is survivable (the active slot is untouched) but wastes the update.
3. Every node answers `HEARTBEAT` and `BOOT_INFO`; the bus error counters are low.
4. The image file passes its own checks on the Pi: it is the right node's image (a node id and name are built into the image header), it fits the slot, and its SHA-256 matches the release manifest.
5. The e-stop button is **not** pressed (the e-stop path is hardwired through the relay coil, not firmware; it must stay that way).

## 5. Routine update: one node at a time

Order: **sensor, vacuum, drive, power last** (the power node drives the Pi and Nano enable lines and the e-stop report; update it when nothing else is changing, with the robot docked or on the bench).

Host tool (proposed name `ricebot-flash`, Rust, in `ricebot-tools` next to `canmon`; SocketCAN with the kernel ISO-TP socket, which I believe is in mainline Linux since 5.10, *verify on the Pi's kernel*):

1. Read `BOOT_INFO` and the active slot of the target. Log the current version.
2. `0x10 02` (programming session), then `0x27` seed/key.
3. `0x34` with the image length. Stream the image with `0x36`, blocks of 4 kB, honouring ISO-TP flow control. `0x3E` every 2 s.
4. `0x37`, then `0x31 check image`. The node must answer *positive*. On any failure: do **nothing else**; the active slot has not changed; report and stop.
5. `0x31 activate`, then `0x11 ECUReset`.
6. The node boots the new slot as **pending verify**. It must now do three things within 20 s (ASSUMED): bring up TWAI, send `BOOT_INFO` with the **new** version and hash, and receive **three consecutive Pi heartbeats**. Only then does it mark the slot **valid** (the rollback "confirm" call). The host tool waits for the new `BOOT_INFO`, reads the slot state with `0x22`, and reports success only if the new version is active **and** valid.
7. If the node resets or stays silent before it confirms, the bootloader boots the **old** slot again (rollback). The host tool then sees the old version in `BOOT_INFO` and reports `ROLLED BACK`. Look at the node's log, fix, retry.
8. Next node.

## 6. First flash and recovery (USB, on the bench)

First flash, or any node that is dead (no `BOOT_INFO`, no heartbeat, not answering `0x10`):

1. Power the robot down. Pull the DevKit (or SuperMini) out of the carrier's sockets. **Do not connect USB while it is plugged into the carrier** (the board's 5 V pin and its USB 5 V are the same rail, or may be, *verify*, and the carrier feeds that pin from the hub).
2. Connect USB. `espflash` (or `probe-rs` through the C6's built-in USB-JTAG) writes bootloader, partition table, otadata and the app to `ota_0`: `just flash <node>` (see `software-architecture/rust.md`).
3. If the chip does not answer: hold BOOT (GPIO9 low), tap RESET, and flash again (ROM download mode). Nothing on the carrier connects to GPIO9.
4. Put it back in the sockets, power up, and check `BOOT_INFO` and the heartbeat from the Pi.

## 7. What can still go wrong (risks)

1. **Rollback needs a bootloader built with app rollback enabled.** The prebuilt bootloader that ships with `espflash` or the `esp-hal` templates may not have it: *verify*. If not, build the ESP-IDF bootloader once with `CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE`, or write the confirm logic ourselves and accept a gap. Until it is checked, treat the rollback in step 7 as **unproven**.
2. **The Rust OTA API.** `esp-hal` has a bootloader companion crate that reads the partition table and otadata, but I have not checked what it supports for writing the inactive slot and setting *pending verify*: *verify against the version the workspace pins*.
3. **ISO-TP in `no_std`.** Either find a maintained crate or write a small segmenter (single frame, first frame, consecutive frame, flow control). Cover it with host tests, and test the whole procedure in the sim on `vcan0` before any real node.
4. **A bad bootloader or partition table cannot be fixed over CAN.** Only USB recovers it. Do not update them over CAN.
5. **A node that boots, confirms, and then misbehaves** is not caught by rollback (it is a valid image). Keep the previous release image so the host tool can flash it back the same way.
6. **The hub is on the critical path.** If the hub or a node's 5 V is dead, no CAN update is possible: that node needs the bench.

## 8. Test plan (before it touches hardware)

1. Sim: the firmware sims (`node-common` with the `sim` feature) get the same UDS server, writing to a file instead of flash; `ricebot-flash` runs against `vcan0`. Cases: normal update, corrupted block, wrong hash, node reset before confirm (rollback), host tool killed mid-transfer, TesterPresent timeout, bus busy with the normal control traffic, preconditions refused.
2. Bench: one DevKit and one SuperMini on a CANable and a USB cable. Measure the real transfer time and confirm the rollback (risk 1) by flashing an image that never confirms.
3. Robot: update a node with the e-stop in reach and the wheels off the floor.
