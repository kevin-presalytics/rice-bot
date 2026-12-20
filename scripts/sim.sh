#!/usr/bin/env bash
# Run the Rice-Bot simulation end to end, from the host (see docs/running-the-sim.md).
#
#   scripts/sim.sh [options]      start everything, follow the mission, print the result
#   scripts/sim.sh gui            open a Gazebo window on the running sim
#   scripts/sim.sh status         mission state, plant line, rice count
#   scripts/sim.sh stop           stop the sim and the Pi stack (containers keep running)
#
# Options (start):
#   --variant V     single_level (default; whole body under the toe-kick) or master
#   --rtf N         target sim seconds per wall second (default 1; 0 = no limit)
#   --fast          shorthand: --rtf 10 --lockstep-ms 100 --no-camera --release
#   --lockstep-ms N how far Gazebo may run ahead of the plant (default 20)
#   --no-camera     don't render the robot camera (nothing uses it in the sim yet)
#   --release       run the release builds of the Rust nodes (faster plant)
#   --gui           also open a Gazebo window
#   --no-mission    bring the stack up without mission_manager (drive it yourself)
#   --mission FILE  plan file (path inside the containers; default: the variant's kitchen plan)
#   --soc X         starting battery state of charge, 0..1 (default 0.8)
#   --auto          autonomous mission (ADR 0009/0010): no plan file. The robot builds its own map,
#                   finds rice with the (sim) detector, and plans and replans hotspot cleaning
#   --vision B      with --auto: where detection runs (ADR 0011). oracle (default; in the jetson
#                   container) or remote (an inference server; token from RICEBOT_VISION_TOKEN in .env)
#   --vision-url U  with --vision remote: e.g. http://192.168.0.182:9200 (default $RICEBOT_VISION_URL)
#   --keep-objects  with --auto: start from the objects saved by the last run instead of from nothing
#   --pickup-p P    chance that a grain under the nozzle is lifted, per pass (default 1; ADR 0010 §5)
#   --rice-seed N   seed of that random draw (default 7)
#   --world FILE    world in ricebot_sim/worlds (default kitchen.sdf; kitchen_legacy.sdf = the
#                   original rice layout the scripted plans were written for)
#   --timeout S     wall-clock seconds to wait for the mission (default 1800)
#   --record NAME   keep artifacts in run/artifacts/NAME/ on the host: bag/ (rosbag2, mcap),
#                   can.log (candump -L vcan0), run.csv, sim.log, pi.log
#   --bag-topics "T1 T2 …"  with --record: record only these topics (default: all except
#                   image/pointcloud topics)
#   --no-wait       start everything and return; check later with `status`
#
# Needs vcan0 on the host (scripts/vcan-up.sh, once per boot). Each start
# restarts the sim and pi containers, so leftovers from a previous run can't
# interfere. The four firmware node containers keep running and reconnect.
# Logs: /tmp/sim.log (sim container), /tmp/pi.log (pi container); run CSV:
# /tmp/run.csv (sim container). Exit status: 0 = MISSION COMPLETE, 1 = FAULT,
# timeout or error, 2 = setup problem.
set -uo pipefail
cd "$(dirname "$0")/.."

dc() { docker compose "$@"; }
SRC=/workspace/src/modules/ros
in_sim() { dc exec -T sim bash -lc "source /opt/ros/jazzy/setup.bash; cd $SRC && source ros2_ws/install/setup.bash 2>/dev/null; $*"; }
in_pi() { dc exec -T pi bash -lc "source /opt/ros/jazzy/setup.bash; cd $SRC && source ros2_ws/install/setup.bash 2>/dev/null; $*"; }

open_gui() {
  # The container gets DISPLAY and the X socket from compose.yaml.
  [[ -n "${DISPLAY:-}" ]] && xhost +local: >/dev/null 2>&1
  dc exec -d sim bash -lc "source /opt/ros/jazzy/setup.bash; gz sim -g >/tmp/gui.log 2>&1"
  echo "Gazebo window opening (log: /tmp/gui.log in the sim container)"
}

status() {
  in_pi 'grep -aoE "state → [A-Za-z]+[^(]*\(step [0-9]+/[0-9]+\)|MISSION COMPLETE.*|FAULT: .*" /tmp/pi.log 2>/dev/null | tail -1'
  in_sim 'grep -a "ticks/s" /tmp/sim.log 2>/dev/null | tail -1 | sed "s/.*\]: //"'
}

stop() {
  # A container restart is the only reliable way to clear a launch tree.
  dc restart sim pi >/dev/null && echo "stopped (sim and pi containers restarted)"
}

case "${1:-}" in
  gui) open_gui; exit ;;
  status) status; exit ;;
  stop) stop; exit ;;
esac

VARIANT=single_level RTF=1.0 LOCKSTEP=20 CAMERA=true PROFILE=debug GUI=0 MISSION=true
MISSION_FILE="" SOC=0.8 TIMEOUT=1800 WAIT=1 RECORD="" BAG_TOPICS=""
AUTO=false PICKUP_P=1.0 RICE_SEED=7 WORLD=kitchen.sdf
KEEP_OBJECTS=false
VISION=oracle VISION_URL="${RICEBOT_VISION_URL:-}"
while (($#)); do
  case "$1" in
    --variant) VARIANT="$2"; shift ;;
    --rtf) RTF="$2"; shift ;;
    --fast) RTF=10.0 LOCKSTEP=100 CAMERA=false PROFILE=release ;;
    --lockstep-ms) LOCKSTEP="$2"; shift ;;
    --no-camera) CAMERA=false ;;
    --release) PROFILE=release ;;
    --gui) GUI=1 ;;
    --no-mission) MISSION=false ;;
    --mission) MISSION_FILE="$2"; shift ;;
    --soc) SOC="$2"; shift ;;
    --auto) AUTO=true ;;
    --keep-objects) KEEP_OBJECTS=true ;;
    --vision) VISION="$2"; shift ;;
    --vision-url) VISION_URL="$2"; shift ;;
    --pickup-p) PICKUP_P="$2"; shift ;;
    --rice-seed) RICE_SEED="$2"; shift ;;
    --world) WORLD="$2"; shift ;;
    --timeout) TIMEOUT="$2"; shift ;;
    --no-wait) WAIT=0 ;;
    --record) RECORD="$2"; shift ;;
    --bag-topics) BAG_TOPICS="$2"; shift ;;
    -h|--help) sed -n '2,/^set -/{/^#/p}' "$0"; exit 0 ;;
    *) echo "unknown option $1 (try --help)"; exit 2 ;;
  esac
  shift
done
[[ -z "$RECORD" || "$RECORD" =~ ^[A-Za-z0-9._-]+$ ]] || { echo "--record: letters, digits, . _ - only"; exit 2; }
[[ "$VARIANT" == master || "$VARIANT" == single_level ]] || { echo "--variant: master or single_level"; exit 2; }
[[ "$VISION" == oracle || "$VISION" == remote ]] || { echo "--vision: oracle or remote"; exit 2; }
[[ "$VISION" != remote || -n "$VISION_URL" ]] || { echo "--vision remote needs --vision-url"; exit 2; }

ip link show vcan0 >/dev/null 2>&1 || { echo "vcan0 missing: run scripts/vcan-up.sh first"; exit 2; }
mkdir -p run/artifacts run/sim-wires   # bind-mounted into containers; must exist and be ours (docker makes them root's)
dc up -d sim pi drive-node sensor-node vacuum-node power-node >/dev/null || exit 2

echo "== clean start (restarting the sim and pi containers)"
dc restart sim pi >/dev/null

echo "== building ($PROFILE)"
BUILD_ARGS=""; [[ $PROFILE == release ]] && BUILD_ARGS="--release"
# sim and pi share the source tree and the cargo target volume: one build serves both.
dc exec -T sim bash -lc "cd $SRC && scripts/build.sh $BUILD_ARGS >/tmp/build.log 2>&1" \
  || { echo "build failed: see /tmp/build.log in the sim container"; exit 1; }

echo "== Gazebo + plant: variant $VARIANT, rtf $RTF, lockstep ${LOCKSTEP} ms, camera $CAMERA"
in_sim "(nohup ros2 launch ricebot_sim sim.launch.py sim_drive:=plant gui:=false \
  variant:=$VARIANT camera:=$CAMERA rtf:=$RTF lockstep_ms:=$LOCKSTEP cargo_profile:=$PROFILE \
  world:=$WORLD pickup_p:=$PICKUP_P rice_seed:=$RICE_SEED \
  battery_soc:=$SOC x:=-1.825 y:=-1.0 yaw:=3.14159 > /tmp/sim.log 2>&1 &)"
ok=0
for _ in $(seq 90); do
  in_sim 'grep -q "nodes \[\"drive\", \"sensor\", \"vacuum\", \"power\"\]" /tmp/sim.log' && { ok=1; break; }
  sleep 2
done
((ok)) || { echo "the four node sims never connected: check the *-node containers and /tmp/sim.log"; exit 1; }
((GUI)) && open_gui

ARTDIR=/run/ricebot/artifacts/$RECORD   # inside the containers; host: run/artifacts/$RECORD
finish_record() {
  [[ -n "$RECORD" ]] || return 0
  in_sim "pkill -INT -f '[r]os2 bag record'; sleep 3; pkill candump; \
    cp /tmp/run.csv /tmp/sim.log $ARTDIR/ 2>/dev/null; true" >/dev/null 2>&1
  in_pi "cp /tmp/pi.log $ARTDIR/ 2>/dev/null; true" >/dev/null 2>&1
  RECORD=""
}
if [[ -n "$RECORD" ]]; then
  trap finish_record EXIT
  trap 'exit 143' TERM INT
  if [[ -n "$BAG_TOPICS" ]]; then BAG_SEL="$BAG_TOPICS"
  else BAG_SEL="-a --exclude-regex '.*(image|points|compressed|depth).*'"; fi
  in_sim "mkdir -p $ARTDIR; (nohup ros2 bag record -s mcap -o $ARTDIR/bag --use-sim-time $BAG_SEL \
    > $ARTDIR/bag.log 2>&1 &); (nohup candump -L vcan0 > $ARTDIR/can.log 2>&1 &)"
  echo "== recording to run/artifacts/$RECORD"
fi

echo "== recorder + Pi stack (mission: $MISSION, autonomous: $AUTO)"
in_sim "(nohup python3 ros2_ws/src/ricebot_sim/scripts/record_run.py /tmp/run.csv > /tmp/rec.log 2>&1 &)"
if $AUTO; then
  # A first run: no map, no objects. (The detector stands in for the Jetson Nano: ADR 0009 §6.)
  $KEEP_OBJECTS || in_pi 'rm -rf /tmp/ricebot_maps'
  in_sim "(nohup python3 ros2_ws/src/ricebot_sim/scripts/camera_feeder.py \
    --objects $SRC/ros2_ws/src/ricebot_sim/worlds/kitchen_objects.json > /tmp/feeder.log 2>&1 &)"
  # The edge detector, in the Jetson Nano's role. The token reaches it through compose (.env).
  dc up -d jetson >/dev/null && dc restart jetson >/dev/null || exit 2
  dc exec -d -e RICEBOT_VISION_BACKEND="$VISION" -e RICEBOT_VISION_URL="$VISION_URL" jetson \
    bash -c 'exec python3 -m ricebot_vision.edge > /tmp/edge.log 2>&1'

fi
MF=""; [[ -n "$MISSION_FILE" ]] && MF="mission_file:=$MISSION_FILE"
# bond_timeout 0: Nav2's bonds run on wall time, which means nothing to a sim
# running at rtf != 1 (ADR 0007 §12).
in_pi "(nohup ros2 launch ricebot_bringup robot.launch.py use_sim_time:=true can_iface:=vcan0 \
  variant:=$VARIANT mission:=$MISSION autonomous:=$AUTO load_objects:=$KEEP_OBJECTS $MF cargo_profile:=$PROFILE map_dir:=/tmp/ricebot_maps \
  bond_timeout:=0.0 > /tmp/pi.log 2>&1 &)"

if ((!WAIT)) || [[ $MISSION == false ]]; then
  echo "running. scripts/sim.sh status | gui | stop"
  exit 0
fi

echo "== mission (wall-clock timeout ${TIMEOUT} s)"
end=$((SECONDS + TIMEOUT)); last=""; result=1
while ((SECONDS < end)); do
  s=$(in_pi 'grep -aoE "state → [A-Za-z]+[^(]*\(step [0-9]+/[0-9]+\)|FAULT: .*" /tmp/pi.log | tail -1')
  [[ -n "$s" && "$s" != "$last" ]] && { echo "  $s"; last="$s"; }
  done_line=$(in_pi 'grep -aoE "MISSION COMPLETE.*" /tmp/pi.log | tail -1')
  [[ -n "$done_line" ]] && { echo "  $done_line"; result=0; break; }
  [[ "$s" == FAULT* ]] && break
  sleep 3
done
((SECONDS >= end)) && echo "  timed out"

echo "== result"
in_sim 'echo "rice collected: $(grep -c "picked up" /tmp/sim.log) of $(grep -aoE "[0-9]+ rice grains" /tmp/sim.log | head -1 | cut -d" " -f1), passes that missed: $(grep -c "missed rice" /tmp/sim.log)"; grep -a "ticks/s" /tmp/sim.log | tail -1 | sed "s/.*\]: /plant: /"'
in_sim 'python3 ros2_ws/src/ricebot_sim/scripts/analyze_run.py /tmp/run.csv -1.825 -1.0 180 100000 2>/dev/null | tail -1'
if $AUTO; then
  echo "== autonomous run"
  in_pi 'grep -aE "HOTSPOT|EXPLORE|SWEEP|DONE:|AUTO SUMMARY" /tmp/pi.log | sed "s/^.*\[mission_manager\]: //" | cut -c1-330'
  # Stop-and-wait events, and a history across runs (the Pi log is overwritten by the next one).
  stops=$(in_pi 'grep -aE "\[mission_manager\]: VISION (lost|restored|unavailable)" /tmp/pi.log | sed "s/^.*\[WARN\] \|^.*\[INFO\] \|^.*\[ERROR\] //; s/\[mission_manager\]: //"')
  echo "vision stops: $(grep -c "VISION lost" <<<"$stops")"
  mkdir -p run && { echo "== $(date -Is) vision=$VISION ${VISION_URL}"; echo "$stops"; } >> run/vision-stops.log
  dc exec -T jetson bash -c 'echo "vision: $(grep -E "round trip" /tmp/edge.log | tail -1 | cut -d" " -f4-)"; echo "vision warnings: $(grep -c WARNING /tmp/edge.log)"'
fi
in_pi 'grep -aE "WARN|ERROR" /tmp/pi.log | grep -aE "mission_manager|can_bridge" | tail -5'
exit $result
