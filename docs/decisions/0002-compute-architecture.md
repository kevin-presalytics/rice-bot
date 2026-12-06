# ADR 0002 — Compute Architecture: Pi 4B (ROS 2) + Jetson Nano 2 GB (detection only)

| | |
|---|---|
| **Status** | Accepted |
| **Date** | 2026-11-29 |
| **Affects** | [High-Level Design](../high-level-design.md) §2, §3, §5; [Component Selection](../../hardware/component-selection.md) §2; resolves the distro question in [ADR 0001](0001-robotics-framework.md) |

## Context

The design assumed a Jetson Nano **4 GB** as the only robot computer. The owned board is a **Nano 2 GB**, which has 2 GB of RAM shared between CPU and GPU and is stuck on JetPack 4.6 (Ubuntu 18.04, Python 3.6). ROS 2 in Docker, slam_toolbox, Nav2 and a TensorRT detector cannot all fit in 2 GB.

## Options

The full table is in [component-selection.md §2](../../hardware/component-selection.md#2-compute-architecture).

1. Nano 2 GB alone
2. **Pi 4B + Nano 2 GB**
3. Pi 5 8 GB + Nano
4. Pi 5 + Hailo AI HAT+
5. Orin

## Decision

- **Raspberry Pi 4B (4 GB+) is the main robot computer.**
  - Ubuntu 24.04, with **ROS 2 Jazzy installed natively** (no Docker).
  - Runs slam_toolbox, robot_localization, Nav2, `can_bridge` and all the custom Rust nodes.
- **The Jetson Nano 2 GB is a detection appliance.**
  - JetPack 4.6, with the camera (IMX219 over CSI) and the detector (`jetson-inference`) running natively. **It runs no ROS.**
- **The link between them is a short direct Ethernet cable carrying UDP.**
  - The Nano sends small detection packets (class, confidence, box in pixels, timestamp) at 5–10 Hz.
  - A Rust `vision_bridge` node on the Pi publishes them as `/detections`.
  - The Nano can also stream debug video and record images for the training dataset.
- **The CAD reserves the envelope of a Pi 5 + Active Cooler**, so upgrading is a drop-in swap.

## Rationale

- ROS 2 Jazzy runs natively on the robot, on the dev machine and in the Gazebo simulation: **one distro everywhere**.
  - This removes the biggest software risk (ROS 2 in Docker on JetPack 4.6).
  - It also answers ADR 0001's question about whether Jazzy runs on the Nano: it no longer needs to.
- There is evidence a Pi 4B is enough: TurtleBot 4 runs Jazzy with slam_toolbox and Nav2 on one, using asynchronous SLAM.
- It uses hardware already owned, and the camera's raw images never cross the network.

## Consequences

- Two computers mean more power, a second 5 V converter, and an Ethernet cable inside the chassis.
- The UDP detection packet format is a small, versioned interface to specify, in `software-architecture/interfaces.md`.
- **Mitigations for limited Pi 4B CPU:**
  - Asynchronous slam_toolbox.
  - Build the map with SLAM running on the dev machine over Wi-Fi.
  - Run localization only (no mapping) during patrol.
  - A Pi 5 is the upgrade path.
- **Time sync:** detections need timestamps the Pi can trust. Run chrony on the Pi with the Nano syncing to it.
- **Possible v2:** put the Nano on the CAN bus as a "vision node" (detections fit in 8-byte frames).
