# models module — Jetson Nano (camera + detector) and the inference server

Design: [ADR 0011](../../../docs/decisions/0011-remote-inference.md). The Nano side runs natively on the
Nano 2 GB (JetPack 4.6, **Python 3.6**, no ROS) and in the `jetson` service. All of `ricebot_vision`
is standard library only and must stay 3.6-compatible.

```
frame source ──► edge detector ──► backend: oracle (here) | remote ──HTTP──► server on the GPU machine
 sim: camera_feeder.py     │
 hardware: CSI (later)     └──UDP detections──► Pi (semantic_map)
```

## Inference server on the Orin (once)

Needs only `python3`. With this branch checked out at `~/rice-bot` on the Orin:

```bash
mkdir -p ~/.config/systemd/user
(umask 077; echo "RICEBOT_VISION_TOKEN=$(openssl rand -hex 16)" >> ~/rice-bot/.env)   # gitignored
cp ~/rice-bot/src/modules/models/deploy/ricebot-vision.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now ricebot-vision
sudo loginctl enable-linger "$USER"      # keep it running when logged out
grep RICEBOT_VISION_TOKEN ~/rice-bot/.env   # copy this line into .env on the dev machine
```

It listens on port 9200 and **keeps a random 10 % of the frames it is sent** (`--save-fraction`; exact repeats are skipped) in `~/ricebot-frames/<date>/`: a `.jpg`
and a `.json` with the sim ground truth, true boxes (`labels`) and what was reported (`dets`).
Saving stops at 2 GB (`--save-max-gb`); nothing is deleted. Occlusion is not checked in `labels`,
so review them before training.

Check from the dev machine:

```bash
curl -H "Authorization: Bearer $RICEBOT_VISION_TOKEN" http://<orin>:9200/v1/health
```

Plain HTTP is for the home network only; the client refuses it to public addresses.

## Run in the sim

Not yet wired into `scripts/sim.sh`. By hand, with the sim running:

```bash
# sim container
python3 ros2_ws/src/ricebot_sim/scripts/camera_feeder.py --objects ros2_ws/src/ricebot_sim/worlds/kitchen_objects.json
# jetson container
RICEBOT_VISION_BACKEND=remote RICEBOT_VISION_URL=http://<orin>:9200 python3 -m ricebot_vision.edge
```

`docker compose` reads `RICEBOT_VISION_TOKEN` from `.env` in the checkout (each worktree needs its own). Run at `rtf` 1.
Stop `sim_detector.py` first, or the Pi gets every detection twice.

## Tests

```bash
docker compose run --rm jetson python3 -m unittest discover -s tests     # Python 3.6
```
