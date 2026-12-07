# Tools

| Tool | What it is |
|---|---|
| `freecad-mcp/` | Vendored copy of [neka-nat/freecad-mcp](https://github.com/neka-nat/freecad-mcp) v0.1.21 (commit `6de952a`), MIT. An MCP server that drives a running FreeCAD over XML-RPC. Registered as `freecad` in `.agents/mcp.json` (generated into `.mcp.json` and `opencode.jsonc`); used by the `cad-modeler` subagent (`.agents/agents/cad-modeler.md`). |
| `sim-remote/` | MCP server (`ricebot-sim`) that runs on the Jetson Orin next to a repo checkout and runs simulations there: submit runs, poll them, read the rosbag and CAN log back as small summaries. Used by the `sim-runner` subagent. See [sim-remote/README.md](sim-remote/README.md). |

## FreeCAD MCP setup
1. FreeCAD 1.1.3 AppImage: `~/Apps/FreeCAD_1.1.3-Linux-x86_64-py311.AppImage`.
2. The FreeCAD-side addon (`freecad-mcp/addon/FreeCADMCP`) must be in `~/.local/share/FreeCAD/v1-1/Mod/` (already installed).
3. In FreeCAD, switch to the **MCP Addon** workbench and click **Start RPC Server** (or tick **Auto-Start Server**).
4. Start Claude Code from the project root; approve the `freecad` server when asked. Python deps install with `uv sync` inside `freecad-mcp/`.
- tools/fc_restart.sh: restarts FreeCAD with no Document Recovery dialog (moves crash-recovery folders to ~/.cache/FreeCAD/recovery-hold/, never deletes); use after a crash when nobody can click the dialog.

## ROS MCP setup (`ros-mcp/`)
[robotmcp/ros-mcp-server](https://github.com/robotmcp/ros-mcp-server) (PyPI `ros-mcp`, pinned to 3.1.2 in the Dockerfile) in its own container: compose service `ros-mcp`, image `ricebot/ros-mcp`. Registered in `.mcp.json` as `ros` (streamable HTTP, `http://127.0.0.1:9000/mcp`).

- The container runs `rosbridge_server` + `rosapi` (`ws://127.0.0.1:9090`) and `ros-mcp` (`:9000`). It uses the host network with `ROS_DOMAIN_ID` 42 and LOCALHOST discovery, so it joins the same DDS graph as `sim` and `pi`. Both ports bind to 127.0.0.1 because neither has authentication.
- Start it with `docker compose up -d ros-mcp` (it restarts on its own after that), then start Claude Code from the project root and approve `ros`. Logs: `docker compose logs -f ros-mcp`.
- Tools: list topics, services, actions and parameters; subscribe and publish; call services; send and cancel action goals (e.g. Nav2); get and set parameters. Camera frames come back as images (`expects_image`).
- Gazebo is reachable only through the topics `ricebot_sim/config/bridge.yaml` bridges. There is no pause, step, reset or set-pose; use `ricebot_sim/scripts/reset_robot.sh`.
- Message types: rosbridge can only handle types installed in this image (ros-base common_interfaces + `nav2_msgs` + `ros_gz_interfaces`). Add custom packages (e.g. a future `ricebot_msgs`) to the Dockerfile.
- Safety: publishing has no velocity limit and no deadman timer. In the sim, `cmd_vel_watchdog` stops the robot 0.5 s after the last command. Don't point this at the real robot's drive without a limiter in between.
