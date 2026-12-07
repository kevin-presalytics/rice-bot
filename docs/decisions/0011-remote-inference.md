# ADR 0011 — Pluggable and Remote Inference

| | |
|---|---|
| **Status** | Proposed. Owner answered the open questions 2026-12-06; the models-module part is implemented (see *Build state*) |
| **Date** | 2026-12-06 |
| **Affects** | `src/modules/models` (new code), `semantic_map`, `mission_manager`, the sim camera path, `compose.yaml`. Amends one point of [ADR 0002](0002-compute-architecture.md) ("raw images never cross the network"). Builds on [ADR 0009](0009-perception-and-object-map.md) |

## Context

Inference should be able to run somewhere other than the Nano: a GPU machine on the local network, or in the cloud. That needs the "turn a frame into detections" step to be an interface with several implementations. The first use is in the sim, with inference on a GPU dev machine on the same network.

Today:
- `src/modules/models` has a Dockerfile (Ubuntu 18.04, Python 3.6) and no code.
- The sim's detector is `sim_detector.py`, a ROS node inside `ricebot_sim`. It mixes three jobs: getting the scene, "detecting" (ground truth plus noise), and sending UDP.
- It sends JSON datagrams `{v, t, seq, w, h, dets:[{cls, conf, box}]}`, which `semantic_map` consumes.
- `semantic_map` projects detections with the robot's **latest** pose, not the pose when the frame was captured.

The last two items are part of the autonomous-mission work, which is not committed yet.

## Decision (proposed)

### 1. One edge process, with a swappable frame source and backend

The process in the Nano's role is the only thing that talks to the Pi. It is the same program in the sim (`jetson` container) and on the robot.

```
 FrameSource ──► edge detector ──► InferenceBackend ──► edge detector ──► UDP packet ──► semantic_map (Pi)
  gazebo            (Nano role)      oracle  (local)       saves weak
  csi (later)                        remote ──HTTP──► inference server ──► oracle | cnn (GPU)
  replay                             jetson  (later)
```

| Interface | Contract | Implementations |
|---|---|---|
| `FrameSource` | Newest frame, its **capture time**, optional sim hints | `gazebo` (v1), `replay` a folder of saved frames (v1, for tests), `csi` (hardware) |
| `InferenceBackend` | `infer(frame) -> detections, model id` or raise `Unavailable` | `oracle` (v1), `remote` (v1), `cnn` (server, next), `jetson` (hardware) |

- `remote` is itself a backend. The server runs any other backend behind it, so `oracle` runs locally or remotely with no code change.
- **`Unavailable` is not "saw nothing".** On a failure or timeout the edge sends **no** packet. An empty packet means "I looked and the floor is clean", and the tracker deletes rice on that evidence.
- The Pi's packet format does not change. `model` is added as an optional field.

### 2. Where the code lives

```
src/modules/models/
  ricebot_vision/     # Python 3.6, standard library only: interfaces, wire format, edge loop,
                      # oracle, remote client, server, frame store
  deploy/             # systemd user unit for the server on the Orin
  Dockerfile          # Nano stand-in (as today)
```

A separate server image and modern-Python backends wait for the `cnn` backend.

- The projection and noise code moves from `sim_detector.py` into the `oracle` backend.
- `ricebot_sim` keeps only a small **camera feeder**: a ROS node that hands the edge process the latest image, its stamp, and ground truth as `hints`. The edge process stays free of ROS (ADR 0002).
- The **server keeps every frame it is sent**, with ground truth and true boxes, as training data. Weak-detection snapshots on the edge (ADR 0009 §5) are still to be moved over from `sim_detector.py`.

### 3. Edge to server: HTTP with JPEG

`POST /v1/infer`: a 4-byte header length, a JSON header (`seq`, `capture_t`, `w`, `h`, `hints`), then the JPEG. The reply is `{seq, capture_t, model, infer_ms, dets}`. `GET /v1/health` returns the loaded model.

| Option | For | Against |
|---|---|---|
| **HTTP/1.1 keep-alive (recommended)** | Standard library on 3.6; works through TLS proxies and clouds; easy to debug | Per-frame overhead |
| gRPC | Typed, streaming | Awkward to install for Python 3.6 on aarch64 (not tested) |
| WebSocket | Streaming | Extra dependency on both ends |
| RTP/H.264 video | Much less bandwidth | Tying a result to its capture time and hints is fiddly |
| UDP datagrams | Matches the Pi link | Frames must be fragmented; no TLS |

- **One request in flight; newest frame wins.** A slow server lowers the detection rate instead of building a queue.
- The edge drops replies older than the last one sent, or older than a maximum age (initially 1 s, ASSUMED).
- **Bandwidth:** raw 1280×720 RGB at 5 Hz is about 13.8 MB/s, so frames are compressed. JPEG size and its effect on small rice patches are to be measured.

### 4. The Pi must project at capture time

This is required, and is the one non-obvious change outside the models module.
- `semantic_map` keeps a short pose history and uses the pose at the packet's `t`, interpolated. This covers both projection and the "expected in view but missed" check.
- A packet older than the history is dropped.
- `t` must be the image's stamp. `sim_detector.py` currently stamps the time it sends.
- Without this, a 200 ms round trip at 0.22 m/s shifts a detection by about 4 cm, and more while turning.

### 5. Losing the link

A remote backend can disappear. Silence must not look like a clean floor.
- `semantic_map` publishes the capture time of the newest packet it used.
- `mission_manager` counts an `inspect` or sweep only if frames captured **after the robot arrived** have come back.
- If vision is stale for more than a few seconds (ASSUMED 3 s): stop and wait; after a longer limit (ASSUMED 30 s) end the mission as "vision unavailable" and dock.
- **On the real robot, remote-only inference also means no hazard detection while the link is down.** This design does not settle that; see open question 4.

### 6. Configuration and security

| Setting | Example |
|---|---|
| `RICEBOT_VISION_BACKEND` | `oracle` (default, no GPU machine needed) or `remote` |
| `RICEBOT_VISION_URL` | `http://orin.local:9200` or `https://…` |
| `RICEBOT_VISION_TOKEN` | Bearer token |
| `DETECTION_DEST` | Pi address. `compose.yaml` says port 5600, the code uses 5800: pick one |

- Same rule as `tools/sim-remote`: **the server refuses to listen beyond loopback without a token.** It limits request size. It stores frames only with `--save` (on in the Orin's unit), and stops at a size cap rather than deleting.
- Plain HTTP is acceptable on the home LAN only. Off the LAN, TLS is required.
- `scripts/sim.sh --auto --vision oracle|remote [--vision-url URL]`.

### 7. Sim specifics
- **Run remote inference at `rtf` 1.** Network time is wall time: at 10×, a 100 ms round trip is 1 s of sim time.
- **Network emulation:** `--delay-ms` and `--drop` on the server, so latency and outages are tested without a bad network.

## Build order

| Step | Delivers | Verified by |
|---|---|---|
| 1 | `ricebot_vision` with interfaces, `oracle`, edge loop; camera feeder; `sim_detector.py` retired | Autonomous run matches the current detector's behaviour |
| 2 | Pose history in `semantic_map`; capture-time stamps | Unit tests; track error against ground truth with injected delay |
| 3 | Server and `remote` backend, running `oracle` | Sim with inference on the GPU machine; round-trip times logged |
| 4 | Vision-stale handling | Kill the server mid-mission: the robot waits, docks, and reports no false "clean" |
| 5 | `cnn` backend trained on auto-labelled Gazebo frames (ADR 0009 stage B) | Precision and recall by class and range against ground truth |

Steps 1–4 prove the plumbing but **do not use the GPU**: the oracle is arithmetic. The GPU starts working at step 5.

## Owner decisions (2026-12-06)

1. **Oracle first** over the network, then a CNN. **The server saves the frames it receives** for later training.
2. **The GPU machine is the Jetson Orin** that runs `sim-remote`.
3. **Cloud inference is acceptable, but not yet.** Nothing here sends frames off the home network.
4. **On the real robot, remote is a second opinion**; the Nano detects locally.

What decision 4 changes:
- It needs a `cascade` backend (local primary; remote asked about weak detections), not built yet.
- The §5 stale-vision stop then applies to the **primary** backend only. Losing the Orin does not stop the real robot. In the sim, where `remote` is the only detector, it does.

Still open: the real robot's network path from the Nano to a server (ADR 0002 puts it on a direct cable to the Pi).

## Build state

| Step | State |
|---|---|
| 1 | `ricebot_vision`, oracle, edge loop, camera feeder written. Feeder not run against the sim; `sim_detector.py` not retired; not in `sim.sh` |
| 2 | Not started: needs the committed `semantic-map` |
| 3 | Server and `remote` written and tested on one machine. Not yet installed on the Orin |
| 4 | Not started: needs the committed `mission_manager` |
| 5 | Not started |

## Consequences
- The `jetson` container finally runs real code, and the same code runs on the board.
- Replacing the model, or moving it, no longer touches the Pi.
- Camera frames may now cross the network when `remote` is selected, which ADR 0002 ruled out. Local backends keep the old behaviour.
- There is a new component to run and secure: the inference server.
- **Dependency:** implementation needs the uncommitted autonomous-mission work (`semantic-map`, `mission-planner`, `sim_detector.py`) committed first.
