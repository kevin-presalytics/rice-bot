# AGENTS.md — Rice-Bot

Orientation for coding agents. This file is a map: it says what is here and which file to open for a given task. Don't read everything up front; load the linked file when the task needs it.

This file is for any coding agent (Claude Code, OpenCode, …). `CLAUDE.md` is a one-line import of it; OpenCode reads `AGENTS.md` directly. Edit this file, not `CLAUDE.md`. Subagent and MCP definitions are also harness-neutral: see "Agent configuration" below.

Start with [`README.md`](README.md) and [`docs/high-level-design.md`](docs/high-level-design.md). Decisions are in [`docs/decisions/`](docs/decisions/).

## What this is

An autonomous robot that vacuums up the rice the dog leaves on the floor. It is a personal **learning project**: CAN, ROS 2, SLAM, embedded control, computer vision, CAD. The owner wants to understand each piece, so explain choices, keep things readable, and don't silently decide design questions (see "Working agreements").

- **Rust-first.** Firmware and custom ROS 2 nodes are Rust. Python is used for ROS launch/tools, the Jetson (Python 3.6), CAD scripts and dev tooling.
- **Software before hardware.** Parts are not ordered yet. Every hardware number the code depends on is an *assumption* with an `A-…` ID in [`docs/hardware-assumptions.md`](docs/hardware-assumptions.md), mirrored in `src/lib/ricebot-params`. Take dimensions and constants from docs, datasheets or vendor models; never estimate one, and mark placeholders as approximate.
- **Simulation is the main development loop** (Gazebo + the real firmware logic on a virtual CAN bus + the Pi's ROS stack).
- **Units and frame:** millimetres in CAD; ROS uses SI. Origin on the floor under the drive-axle midpoint, +X forward, +Y left, +Z up (`base_footprint`).

### The computers (don't confuse them)
| Computer | Role | Code |
|---|---|---|
| Raspberry Pi 4B | Runs ROS 2 Jazzy: `can_bridge`, EKF, slam_toolbox, Nav2, mission nodes | `src/modules/ros` |
| Jetson Nano 2 GB | On the robot; camera + detector only, no ROS, Python 3.6 | `src/modules/models` |
| 4× ESP32-C6 nodes | drive, sensor, vacuum, power; real-time loops, talk CAN | `src/modules/firmware` |
| **Jetson Orin 64 GB** | **Not on the robot.** A dev machine with a GPU that runs heavy simulations remotely | `tools/sim-remote` |

## Working agreements

1. **Develop in git worktrees** (see the next section), not in the main checkout.
2. **Decisions go through ADRs.** Don't mark a design choice decided on your own: walk the owner through the options and get confirmation first. Write it up in `docs/decisions/` (new record; accepted records aren't rewritten, a changed decision gets a new one).
3. **Never estimate a dimension or constant.** Take it from the docs, a datasheet or a vendor model, and mark placeholders as approximate. Hardware values live in `docs/hardware-assumptions.md` + `ricebot-params`; `cargo test` in `src/lib` fails if the doc, the crate and `robot.yaml` disagree.
4. **Firmware has no ROS** (ADR 0006): sim nodes reach Gazebo through per-node Unix sockets to one Rust plant node.
5. **The CAN DBC is the single source of truth** for messages: `can-network/ricebot.dbc`. The `ricebot-can` crate is generated from it.
6. Tests before "done": `cargo test` in the module you touched (and `src/lib` if you changed a shared crate). For sim-visible changes, run a mission (`scripts/sim.sh`) or use the `sim-runner` agent.

## Code rules

- All source lives in `src/`: shared crates in `src/lib` (no_std, used by several modules), and one module per computer in `src/modules/`: `ros` (Pi), `models` (Jetson), `firmware` (ESP32-C6 nodes). See [`src/README.md`](src/README.md).
- Each module has its own Dockerfile with the module folder as the build context; `src/lib` comes in as the named context `lib` (`compose.yaml` `additional_contexts`). **Keep relative path deps (`../../lib/...`) valid both on the host and in `/workspace/src/...` inside images.**

## FreeCAD / CAD rules

- CAD is FreeCAD 1.1.3, driven through the FreeCAD MCP server (`tools/freecad-mcp`) or `tools/fc.py`. **Delegate modeling to the `cad-modeler` subagent**; its conventions are in [`.agents/agents/cad-modeler.md`](.agents/agents/cad-modeler.md) and the current spec is [`cad/design-brief.md`](cad/design-brief.md).
- **Before any scripting operation, save a timestamped backup** of the `.FCStd` to `cad/backup/` in case the file gets corrupted.
- **Remove backups only after the file is saved and the owner confirms the goal was achieved.** Never delete them earlier.
- **Never create or modify documents from `execute_code_async`** (it runs off the GUI thread and crashes FreeCAD). Keep `execute_code` calls short (~90 s limit).
- When unsure of a FreeCAD script, command or API call, check the FreeCAD source at `/home/kevin/projects/house/FreeCAD` rather than guessing.
- Millimetres everywhere; origin on the floor under the drive-axle midpoint, +X forward, +Y left, +Z up.

## Generated pictures stay out of git

**Never commit generated images, PDFs or SVG sheets** (renders, drawing sheets, subsystem packages, sim snapshots). They bloat the repo and go stale.

- Everything generated goes to the gitignored `cad/out/` (CAD) or `run/` (sim), inside the worktree, and is deleted with it.
- Rebuild CAD pictures from the model as it is *now*: `python3 cad/scripts/regen.py carriers|single-level|main` (`--only data|views|sheets`; see its docstring).
- **PR pictures are attached to the PR itself**, not committed. Regenerate them first, so they match the branch. GitHub has no CLI upload for a PR description, so tell the owner which files in `cad/out/` to attach.
- The only committed generated pictures are the four in `docs/assets/` that the root README shows: `design-iso.png`, `design-exploded-drawing.png`, `sim-kitchen-overhead.png`, `sim-robot-camera.png`. **When a PR changes the design** (a `cad/*.FCStd` model, its parameters or layout) **or the sim** (world, robot model, `ricebot_sim`, plant or anything visible in Gazebo), regenerate them in that PR and commit them:

```bash
scripts/update-readme-assets.py design    # FreeCAD GUI + MCP server running; ~10-15 min
scripts/update-readme-assets.py sim       # starts the sim from this worktree (singleton: nothing else may be using it)
scripts/update-readme-assets.py           # both
```
  Look at the result before committing, and keep each file small (the script downsizes). Other PRs leave them alone.

## Development happens in git worktrees

One worktree per task, each on its own branch from `main`. The main checkout stays clean (it is where `main` is pulled and merged).

```bash
# create (from the main checkout); keep worktrees OUTSIDE the repo so builds and docker contexts never see them
git worktree add ../rice-bot.worktrees/<topic> -b <topic> main
cd ../rice-bot.worktrees/<topic>

# when merged
git worktree remove ../rice-bot.worktrees/<topic> && git branch -d <topic>
git worktree list
```

Things that are shared or don't follow a worktree, so they bite:

- **The sim stack is a singleton.** `compose.yaml` fixes the project name `ricebot`, containers use the host network, `vcan0` is the host's, and `./src` is bind-mounted from *the worktree that ran `docker compose up`*. Run the sim from one worktree at a time. After switching worktrees, check that the containers were recreated against the new path (`docker compose up -d --force-recreate`); otherwise they keep editing and building the old tree. Two worktrees running sims at once will collide.
- **Gitignored files stay behind:** `run/` (sim sockets, recorded artifacts), `.env`, `.claude/settings.local.json`, `cad/backup/`, `target/` dirs. Each worktree starts without them. Cargo `target/` lives in named docker volumes shared across worktrees, so a first build after switching may be slow.
- **Uncommitted work doesn't move.** Commit or stash before creating a worktree from work in progress.
- **CAD files are binary (`.FCStd`) and don't merge.** Only one worktree should change `cad/*.FCStd` at a time. FreeCAD (via the MCP server) edits whichever file is open in the live session, so open the copy in *your* worktree, and check the document path before saving. Take the timestamped backup first (see "FreeCAD / CAD rules").
- **Remote sims see only GitHub.** Commit and push your worktree's branch, then submit the run (or delegate to `sim-runner`) with `ref: <branch>`; check that the run's `commit` is yours. Without `ref` it runs whatever is checked out on the Orin.
- MCP servers start from the repository root with paths relative to it, so each worktree uses its own `tools/` copy.

## Repository map

```
AGENTS.md  CLAUDE.md  README.md  compose.yaml  .mcp.json
docs/                  system design docs, ADRs, sim and mission guides; docs/assets = the README pictures
hardware/              component selection, BOM, power, wiring (draw.io), datasheets
cad/                   FreeCAD model and its generated reports/exports
can-network/           CAN protocol, DBC, per-node message lists
software-architecture/ language allocation, ROS node design, firmware requirements
planning-stack/        SLAM, navigation, mission logic design
src/                   ALL source code (lib/ + modules/)
scripts/               host scripts: run the sim, create vcan0, smoke test
tools/                 dev tooling: FreeCAD MCP, ROS MCP, remote-sim MCP
run/                   (gitignored) sim sockets and recorded run artifacts
.agents/               SOURCE of subagent + MCP definitions (harness-neutral)
.claude/ .opencode/    generated per-harness copies (agents) — don't edit; .mcp.json, opencode.jsonc likewise
```

### `docs/`
- [`high-level-design.md`](docs/high-level-design.md): the system overview. **Start here.**
- [`decisions/`](docs/decisions/README.md): ADR index (0001 ROS 2/Jazzy … 0010 mission planning). Key ones: 0002 compute split, 0004 chassis, 0006/0007 simulation, 0010 mission planning.
- [`hardware-assumptions.md`](docs/hardware-assumptions.md): every `A-…` assumption, its source and how to verify it.
- [`running-the-sim.md`](docs/running-the-sim.md): running the simulated robot (`scripts/sim.sh`).
- [`missions-and-scenarios.md`](docs/missions-and-scenarios.md): mission plan format, the kitchen world, how far results can be trusted.

### `hardware/`
[`README.md`](hardware/README.md) · [`component-selection.md`](hardware/component-selection.md) (trade studies; §13 = component envelopes used by CAD) · [`bom.md`](hardware/bom.md) · [`battery-and-charging.md`](hardware/battery-and-charging.md) · `wiring/` (draw.io diagrams + pin map) · `datasheets/`.

### `cad/`
FreeCAD 1.1.3 model, built through the `cad-modeler` agent. [`README.md`](cad/README.md) · [`design-brief.md`](cad/design-brief.md) (the current spec) · [`layout-notes.md`](cad/layout-notes.md) · `rice-bot.FCStd` (main model; parameters in its `Params` spreadsheet) · `alt-single-level/` (alternative body variant with its own model and reports) · `vendor/` (vendor part models; BREP caches in `vendor/brep/`) · `exports/` (STEP/STL, tracked) · `drawings/` · `macros/`, `scripts/` · `backup/` (gitignored, timestamped pre-script backups) · generated `*-report.*`.

### `can-network/`
[`README.md`](can-network/README.md) · [`can-protocol.md`](can-network/can-protocol.md) (readable message catalogue) · [`nodes.md`](can-network/nodes.md) · [`ricebot.dbc`](can-network/ricebot.dbc) (**source of truth**).

### `software-architecture/` and `planning-stack/`
[`software-architecture/rust.md`](software-architecture/rust.md) (language allocation, workspace layout) · [`ros2-architecture.md`](software-architecture/ros2-architecture.md) (every ROS node, topics, `can_bridge`) · [`firmware-requirements.md`](software-architecture/firmware-requirements.md) · [`planning-stack/README.md`](planning-stack/README.md) · [`slam.md`](planning-stack/slam.md).

### `src/` — all code ([`src/README.md`](src/README.md) first)
- `lib/` (no_std shared crates, one Cargo workspace): `ricebot-can` (codec generated from the DBC), `ricebot-sim-wire` (node-sim ⇄ plant messages), `ricebot-params` (hardware constants + assumptions).
- `modules/ros/` ([README](src/modules/ros/README.md)): Pi. Rust crates in `crates/` — `can-bridge`, `mission-manager`, `mission-planner` (pure Rust, ADR 0010), `semantic-map`, `ricebot-plant` (sim only), `ricebot-tools` (`canmon`). Colcon workspace in `ros2_ws/src/` — `ricebot_description` (URDF; numbers in `config/robot.yaml`), `ricebot_sim` (Gazebo world, bridge, launch, run recorder/analyzer), `ricebot_bringup` (EKF, SLAM, Nav2, launch), `ricebot_msgs`. Build with `scripts/build.sh` inside the container.
- `modules/firmware/`: Cargo workspace, `node-common` (no_std core; the `sim` feature builds a Linux runtime) and `drive-node`, `sensor-node`, `vacuum-node`, `power-node`.
- `modules/models/` ([README](src/modules/models/README.md)): Jetson Nano detector. Python 3.6; mostly unwritten.
- Each module has its own `Dockerfile`; `lib` is passed as the named build context. Dev containers are defined in the root `compose.yaml`.

### `scripts/` (run on the host)
`sim.sh` (run a mission end to end; `--help` for options, `--record NAME` keeps a rosbag and CAN log) · `sim-e2e.sh` (older wrapper) · `vcan-up.sh` (create `vcan0`, once per boot, needs sudo) · `smoke-test.sh` (every container works) · `sync-agents.py` (generate per-harness agent and MCP config from `.agents/`).

### `tools/` ([`README.md`](tools/README.md))
- `freecad-mcp/`: vendored FreeCAD MCP server; `fc.py` is a fallback runner; `fc_restart.sh` recovers FreeCAD after a crash.
- `ros-mcp/`: rosbridge + ROS MCP in a container, for topics, services and Nav2 goals in the running sim (`ros` server, `127.0.0.1:9000`).
- `sim-remote/` ([README](tools/sim-remote/README.md)): the `ricebot-sim` MCP server, run **on the Orin**, that queues simulation runs and reads the rosbag and CAN log back as summaries.

## Agent configuration (harness-neutral)

Subagents and MCP servers are defined **once**, in `.agents/`, and generated into each harness's native files. Edit the source, never the generated copies.

| Source (edit this) | Generates |
|---|---|
| `.agents/agents/<name>.md` (neutral frontmatter + prompt) | `.claude/agents/<name>.md`, `.opencode/agents/<name>.md` |
| `.agents/mcp.json` (servers; `${VAR:-default}` allowed) | `.mcp.json` (Claude Code), `opencode.jsonc` (OpenCode) |

```bash
scripts/sync-agents.py            # regenerate (needs uv; PyYAML is fetched automatically)
scripts/sync-agents.py --check    # fails if generated files are stale: run it before committing
```

Neutral agent frontmatter: `name`, `description`, and `tools` as capabilities: `builtin: [read, write, edit, shell, glob, grep]` plus `mcp: {<server>: [<tool>, …] | all}` using the server's own tool names (no `mcp__` prefix). The script maps them per harness (Claude: `Bash`, `mcp__<server>__<tool>`; OpenCode: an ordered `permissions` list that denies everything, then allows the listed `shell`/`edit`/`<server>_<tool>` actions). Keep prompts free of harness-specific tool names and absolute paths: say "the `freecad` MCP tools", and use paths relative to the repository root.

| Agent | Use for | Source |
|---|---|---|
| `cad-modeler` | any FreeCAD work: envelopes, mounts, layout checks, STEP/STL export | [`.agents/agents/cad-modeler.md`](.agents/agents/cad-modeler.md) |
| `sim-runner` | running simulations on the remote GPU machine and reporting results | [`.agents/agents/sim-runner.md`](.agents/agents/sim-runner.md) |

MCP servers: `freecad` (needs FreeCAD running with its RPC server started), `ros` (needs `docker compose up -d ros-mcp`), `ricebot-sim` (URL from `RICEBOT_SIM_URL`, default `http://127.0.0.1:9100/mcp`; token from `RICEBOT_SIM_TOKEN`; usually an SSH forward to the Orin). If a server isn't connected, say so rather than working around it.

Harness notes:
- **Claude Code** reads `CLAUDE.md` (→ this file), `.claude/agents/`, `.mcp.json`, and asks you to approve project MCP servers once.
- **OpenCode** reads `AGENTS.md`, `.opencode/agents/` and `opencode.jsonc`. It has **no env-var defaults** (`{env:VAR}` is empty when unset), so export `RICEBOT_SIM_URL` (e.g. `http://127.0.0.1:9100/mcp`) and `RICEBOT_SIM_TOKEN` before starting it. The OpenCode output follows its current (V2) docs and sets `codemode: false` so MCP tools appear as `<server>_<tool>`; if your OpenCode version differs, adjust the OpenCode writer in `scripts/sync-agents.py` (that is the only place the format lives).
- Another harness: add a writer to `scripts/sync-agents.py`; the neutral sources don't change.

## Which file to load for which task

| Task | Load |
|---|---|
| Understand the system | `docs/high-level-design.md`, `docs/decisions/README.md` |
| Change firmware or a CAN message | `can-network/ricebot.dbc`, `can-network/can-protocol.md`, `software-architecture/firmware-requirements.md`, `src/README.md` |
| Add or change a ROS node | `software-architecture/ros2-architecture.md`, `software-architecture/rust.md`, `src/modules/ros/README.md` |
| Touch the simulation | ADR 0006 and 0007, `docs/running-the-sim.md`, `src/modules/ros/ros2_ws/src/ricebot_sim/` |
| Mission or planning logic | ADR 0010, `docs/missions-and-scenarios.md`, `planning-stack/README.md` |
| A hardware constant | `docs/hardware-assumptions.md`, `src/lib/ricebot-params` |
| CAD | "FreeCAD / CAD rules" above, `cad/README.md`, `cad/design-brief.md`, then delegate to `cad-modeler` |
| Add or change a subagent or MCP server | "Agent configuration" above, `.agents/`, `scripts/sync-agents.py` |
| Run or analyze a sim on the Orin | `tools/sim-remote/README.md`, then delegate to `sim-runner` |
| Pick or compare parts | `hardware/component-selection.md`, `hardware/bom.md` |

## Common commands

```bash
scripts/vcan-up.sh                       # once per boot
docker compose up -d                     # dev containers (sim, pi, jetson, four node sims)
scripts/sim.sh --fast                    # a mission at 10x, release builds, no camera
scripts/smoke-test.sh                    # check every container
scripts/sync-agents.py --check           # generated agent/MCP config is current
cargo test                               # in src/lib, or in a module's workspace (inside its container)
cd tools/sim-remote && uv sync && uv run pytest   # remote-sim server tests
```

Container build and run details differ per module; see each module's README and `src/README.md` rather than guessing.
