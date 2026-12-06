# ADR 0005 — Node Microcontrollers: ESP32-C6 on All Four Nodes

| | |
|---|---|
| **Status** | Accepted |
| **Date** | 2026-11-29 |
| **Affects** | [Component Selection](../../hardware/component-selection.md) §3; [Rust Software Architecture](../../software-architecture/rust.md) §4, §10–11 |

## Context

Rice-Bot has four CAN nodes: drive, sensor, vacuum and power. Only the power node needs Wi-Fi (remote wake, [ADR 0003](0003-power-system.md)). The owner asked whether non-ESP32 chips would be cheaper or smaller for the other three. One of the project's learning goals is **working with ESP32s**.

## Options

| Option | Notes |
|---|---|
| **All ESP32-C6** ✅ | One chip, Rust target, shared firmware crate and debug path. Has a pulse counter (encoders), 2× TWAI (CAN), Wi-Fi 6, and a low-power core. |
| ESP32-C3 for the simpler nodes | No pulse counter; few pins on small boards. Saves ~$1 per node. |
| **STM32G4** for drive/sensor/vacuum, ESP32-C6 for power | Better ADC; hardware encoder timers; mature `embassy-stm32` FDCAN driver; Nucleo boards have a debugger on board. But two ecosystems, spares of two types, and less ESP32 practice. Cost about the same (±$15 over three nodes). |
| RP2040/RP2350, CH32V203, STM32F103 | No real CAN controller (RP2040), immature Rust support (CH32), or old with counterfeit-chip risk (F103) |

## Decision

**ESP32-C6 on all four nodes.**
- **Drive, sensor and power:** ESP32-C6-DevKitC-1.
- **Vacuum (~6 pins):** a small ESP32-C6 board (~22 × 18 mm), which answers the footprint wish where pins allow.
- **Buy:** 5× DevKitC-1 (3 nodes + a bench node + a spare) and 2× C6 mini (vacuum + a spare).

## Rationale

- It directly serves the "working with ESP32s" goal.
- **Wi-Fi isn't what drives cost or size:** the boards differ by a few dollars, and the robot's volume is dominated by the battery, Nano, Pi and vacuum.
- One toolchain and one shared node crate keep the firmware simple.

## Consequences

- **ESP32 ADC weakness:** if motor-current sensing on the drive node is too noisy, add an ADS1115 I²C ADC (~$3).
- **Rust maturity:** the esp-hal TWAI (CAN) and PCNT drivers are `unstable` in 1.x. Pin versions and keep that code in small modules (rust.md R4).
- **The bus stays classic CAN 2.0B** (the TWAI controller doesn't support CAN FD).
- **STM32 stays a possible later learning experiment:** add a fifth node on the same bus to practice multi-vendor CAN.
