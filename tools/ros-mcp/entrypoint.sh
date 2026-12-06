#!/usr/bin/env bash
# Start rosbridge (+ rosapi) and the ros-mcp HTTP server; exit if either dies.
set -eo pipefail
source /opt/ros/jazzy/setup.bash

MCP_PORT="${MCP_PORT:-9000}"

# Both listen on localhost only (host network): no auth on either.
# ros-mcp 3.1.2 hard-codes rosbridge at 127.0.0.1:9090.
ros2 launch rosbridge_server rosbridge_websocket_launch.xml \
    address:=127.0.0.1 port:=9090 &
bridge=$!

ros-mcp --transport streamable-http --host 127.0.0.1 --port "$MCP_PORT" &
mcp=$!

trap 'kill $bridge $mcp 2>/dev/null' TERM INT
wait -n $bridge $mcp
status=$?
kill $bridge $mcp 2>/dev/null || true
exit $status
