#!/usr/bin/env bash
# Create the virtual CAN bus shared by all containers (run once per boot, on the host).
# Containers use the host network namespace, so they all see this interface.
set -euo pipefail
IFACE="${1:-vcan0}"

sudo modprobe vcan
if ! ip link show "$IFACE" &>/dev/null; then
    sudo ip link add dev "$IFACE" type vcan
fi
sudo ip link set "$IFACE" txqueuelen 1000
sudo ip link set up "$IFACE"
ip -details link show "$IFACE"
