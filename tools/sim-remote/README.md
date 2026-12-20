# sim-remote: run simulations on the GPU machine

An MCP server (`ricebot-sim`) that **runs on the Jetson Orin, next to a checkout of this repo**. An agent harness (Claude Code, OpenCode; and the `sim-runner` subagent, `.agents/agents/sim-runner.md`) connects to it over HTTP. The agent stays on your machine; only the simulation and its recordings live on the Orin.

```
laptop: Claude Code ──HTTP /mcp──►  Orin: ricebot-sim-remote ──► scripts/sim.sh --record <id>
        (RICEBOT_SIM_URL)                   │                      docker compose: sim, pi, 4 node sims
                                            └─ run/artifacts/<id>/  bag/ (mcap)  can.log  run.csv  sim.log  pi.log  run.log
```

## Tools
| Tool | Purpose |
|---|---|
| `runner_info` | git commit, docker, vcan0, free disk, active run |
| `submit_run(config)` | queue a run, returns an id at once. Runs go one at a time (the sim stack is a singleton); the queue survives a restart of the server |
| `wait_run(run_ids)`, `queue_status` | block until one of the runs finishes (at most 280 s per call); what is running and waiting |
| `get_run`, `list_runs`, `get_log`, `cancel_run`, `delete_run` | status, tail of the console log, cancel (recordings are saved first), delete |
| `get_results` | outcome and the result block `sim.sh` prints (rice collected, run analysis, warnings) + file list |
| `bag_info`, `bag_topic` | rosbag2 summary; a topic's samples or a numeric `field` series with min/max/mean, downsampled |
| `can_summary`, `can_signal` | CAN log decoded with `can-network/ricebot.dbc`: per-message rate; one message's signals over time |

Bags and CAN logs are read **on the Orin** (pure Python: `rosbags`, `cantools`; no ROS needed), so only small summaries cross the network. Whole files: `GET /runs/<id>/files/<path>` on the same host and port (same token), e.g. `curl -H "Authorization: Bearer $RICEBOT_SIM_TOKEN" -O $BASE/runs/<id>/files/bag/bag_0.mcap`.

`RunConfig` (see `src/ricebot_sim_remote/config.py`) is a closed set of validated knobs mapped onto `sim.sh` options: `variant`, `rtf`, `lockstep_ms`, `camera`, `release`, `soc`, `no_mission`, `mission_file`, `timeout_s`, `bag_topics`, `label`. `ref`, `auto` and `vision` are options too.

## Testing a branch from another machine
Commit, `git push -u origin <branch>`, then `submit_run` with `ref: <branch>`. The server pins the branch's commit at submit time, checks it out in `../rice-bot.worktrees/sim-runner` (its own checkout is never switched) and runs it under a separate compose project (`ricebot-ref`) with its own build volumes, so the first such run builds everything. Images are rebuilt when `compose.yaml`, a Dockerfile or a toolchain file differs. Settings it needs (`ROS_BASE`, `RENDER_GID`, `NVIDIA_VISIBLE_DEVICES`, `RICEBOT_VISION_TOKEN`) are copied from the main checkout's `.env`. The branch changes the simulated code, not this server.

**This runs code from the pushed branch on the Orin**, with access to Docker: anyone who has the token and can push to the repository can run code on that machine.

## Orin setup (once)
```bash
git clone <repo> ~/rice-bot && cd ~/rice-bot
scripts/vcan-up.sh                      # once per boot
docker compose build sim pi drive-node sensor-node vacuum-node power-node
cd tools/sim-remote && uv sync          # Python >= 3.10
export RICEBOT_SIM_TOKEN=$(openssl rand -hex 16)      # needed for LAN binding; optional on loopback
uv run ricebot-sim-remote               # 127.0.0.1:9100
```
Server environment: `RICEBOT_SIM_HOST` (default `127.0.0.1`), `RICEBOT_SIM_PORT` (`9100`), `RICEBOT_SIM_TOKEN`, `RICEBOT_SIM_ALLOWED_HOSTS` (Host headers accepted when not on loopback, e.g. `orin.local:9100`), `RICEBOT_REPO`. **It refuses to listen on a non-loopback address without a token.**

Without `ref` the server runs whatever commit is checked out on the Orin.

## Client setup (your machine)
`.agents/mcp.json` registers `ricebot-sim` (generated into `.mcp.json` and `opencode.jsonc`; OpenCode has no env defaults, so export `RICEBOT_SIM_URL` there) with `url: ${RICEBOT_SIM_URL:-http://127.0.0.1:9100/mcp}` and a bearer header from `RICEBOT_SIM_TOKEN`. Pick one:
```bash
# A. SSH local port forward (server bound to 127.0.0.1 on the Orin; no token strictly needed)
ssh -N -L 9100:127.0.0.1:9100 orin         # then the default URL just works
# B. LAN (server started with RICEBOT_SIM_HOST=0.0.0.0, RICEBOT_SIM_TOKEN and RICEBOT_SIM_ALLOWED_HOSTS)
export RICEBOT_SIM_URL=http://orin.local:9100/mcp RICEBOT_SIM_TOKEN=<same token>
```
Then start Claude Code from the project root and approve `ricebot-sim`.

## Develop / test
`uv sync && uv run pytest` (config validation, queue and cancel against a fake `sim.sh`, rosbag and CAN readers on synthetic data).
