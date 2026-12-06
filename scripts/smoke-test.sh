#!/usr/bin/env bash
# Check that every dev container works and the shared CAN crate links everywhere.
# Run on the host after `docker compose up -d` and scripts/vcan-up.sh.
set -euo pipefail
cd "$(dirname "$0")/.."
dc() { docker compose exec -T "$@"; }

echo "== pi: ROS 2 + Rust =="
dc pi bash -ic 'ros2 --help >/dev/null && echo "ros2 OK ($ROS_DISTRO)"; rustc --version'
dc pi bash -ic 'ros2 pkg prefix nav2_bringup && ros2 pkg prefix slam_toolbox && ros2 pkg prefix ros_gz_sim'
echo "== pi: src/lib tests (host) + no_std build for ESP32-C6 =="
dc -w /workspace/src/lib pi cargo test -q
dc -w /workspace/src/lib pi cargo build -q --target riscv32imac-unknown-none-elf && echo "riscv32 no_std build OK"
echo "== pi: ros module build =="
dc pi cargo build -q

echo "== sim: Gazebo =="
dc sim bash -ic 'gz sim --versions'

echo "== firmware: tests + build all four nodes =="
dc drive-node cargo test -q
dc drive-node cargo build -q
dc drive-node bash -c 'espflash --version'

echo "== jetson: Python 3.6 + OpenCV + GStreamer =="
dc jetson python3 -c 'import sys, cv2, gi; gi.require_version("Gst","1.0"); from gi.repository import Gst; Gst.init(None); print("python", sys.version.split()[0], "| cv2", cv2.__version__, "|", Gst.version_string())'
dc jetson gst-launch-1.0 -q videotestsrc num-buffers=30 ! videoconvert ! fakesink && echo "gstreamer pipeline OK"

echo "== CAN: four sim nodes -> vcan0 -> canmon on the pi =="
for n in drive sensor vacuum power; do
    docker compose exec -d "$n-node" cargo run -q -p "$n-node"
done
sleep 3
dc pi timeout 2 /home/dev/target/debug/canmon | sort -u -k3,3 | head -n 4 || true
for n in drive sensor vacuum power; do docker compose exec -T "$n-node" pkill -f "target/debug/$n-node" || true; done
echo "== done =="
