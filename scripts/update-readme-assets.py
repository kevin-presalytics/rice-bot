#!/usr/bin/env python3
"""Regenerate the few pictures the root README shows (docs/assets/*.png) from the CURRENT design and sim.

These four files are the only generated pictures that are committed. Keep them small. Everything else generated
(cad/out/, PR pictures) stays out of git.

    scripts/update-readme-assets.py design     # drawing package: robot iso render + exploded drawing sheet  (FreeCAD)
    scripts/update-readme-assets.py sim        # Gazebo: kitchen seen from above + the robot's camera         (docker)
    scripts/update-readme-assets.py            # both
    options: --skip-regen   design: reuse what is already in cad/out/ instead of rebuilding it (fast, may be stale)

design  needs FreeCAD (GUI with the MCP RPC server, for the views and sheets) and the AppImage (see cad/scripts/regen.py). It
        rebuilds the carriers model's iso view and the exploded sheet, so it takes ~10-15 minutes (hidden-line projection).
sim     needs docker, vcan0 (scripts/vcan-up.sh) and the sim containers built. It starts the sim from THIS worktree
        (recreating the containers if they were started from another checkout), puts the robot in front of the dog bowls,
        saves /overhead/image and /camera/image_raw with ricebot_sim/scripts/snapshot.py, and stops the sim.
        The sim stack is a singleton: do not run it while another run is using it.
"""
import argparse, json, os, subprocess, sys, time
from pathlib import Path

WT = Path(__file__).resolve().parents[1]
ASSETS = WT / "docs/assets"
OUT = WT / "cad/out/alt-carriers"
SNAP = "/workspace/src/modules/ros/ros2_ws/src/ricebot_sim/scripts"
POSE = ("0.28", "0.35", "1.5708")           # robot in front of the dog bowls, facing them (reset_robot.sh default)


def sh(*cmd, **kw):
    print("  $", " ".join(str(c) for c in cmd), flush=True)
    return subprocess.run([str(c) for c in cmd], cwd=WT, check=kw.pop("check", True), **kw)


def save(src, name, width, crop=False, colors=0):
    """Downscale to `width` px wide and write docs/assets/<name> as an optimised PNG (crop: trim the white border first)."""
    from PIL import Image, ImageChops
    im = Image.open(src).convert("RGB")
    if crop:
        box = ImageChops.difference(im, Image.new("RGB", im.size, (255, 255, 255))).getbbox()
        if box: im = im.crop((max(box[0] - 30, 0), max(box[1] - 30, 0), min(box[2] + 30, im.width), min(box[3] + 30, im.height)))
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    if colors: im = im.quantize(colors)                  # line art: a small palette keeps the PNG tiny
    ASSETS.mkdir(parents=True, exist_ok=True)
    dst = ASSETS / name
    im.save(dst, optimize=True)
    print("  wrote %s (%d x %d, %d KB)" % (dst.relative_to(WT), im.width, im.height, dst.stat().st_size // 1024))


def design(a):
    regen = WT / "cad/scripts/regen.py"
    if not a.skip_regen:
        sh(sys.executable, regen, "carriers", "--only", "data", "--sub", "none")
        sh(sys.executable, regen, "carriers", "--only", "views", "--sub", "none")
        sh(sys.executable, regen, "carriers", "--only", "sheets", "--sub", "none", "--pages", "exploded")
    save(OUT / "images/all/iso-top-plate-hidden.png", "design-iso.png", 1200, crop=True)   # interior visible, top plate lifted off
    save(OUT / "drawings/exploded-drawing.png", "design-exploded-drawing.png", 1600, colors=32)


def compose(*args, **kw):
    return sh("docker", "compose", *args, **kw)


def in_sim(cmd, **kw):
    return compose("exec", "-T", "sim", "bash", "-lc",
                   "source /opt/ros/jazzy/setup.bash; cd /workspace/src/modules/ros && source ros2_ws/install/setup.bash 2>/dev/null; " + cmd, **kw)


def sim(a):
    mounts = subprocess.run(["docker", "inspect", "ricebot-sim-1", "--format", "{{json .Mounts}}"], capture_output=True, text=True).stdout
    try: src = [m["Source"] for m in json.loads(mounts) if m["Destination"] == "/workspace/src"]
    except ValueError: src = []                        # no such container (stack down)
    for d in ("sim-wires", "artifacts"):             # run/ is gitignored, so a new worktree has none; if docker creates it, it is root's and the plant cannot bind its sockets
        (WT / "run" / d).mkdir(parents=True, exist_ok=True)
        if not os.access(WT / "run" / d, os.W_OK): sys.exit("run/%s is not writable (docker made it as root). Fix: docker run --rm --user root --entrypoint chown -v $PWD/run:/w ricebot/ros:jazzy -R %d:%d /w" % (d, os.getuid(), os.getgid()))
    if src != [str(WT / "src")]:
        print("  sim containers are not bound to this worktree (%s): recreating" % (src or "not running"))
        compose("up", "-d", "--force-recreate")
        # the node sims compile first (cold build after a recreate); sim.sh only waits a short while for them
        for n in ("drive", "sensor", "vacuum", "power"):
            for _ in range(180):
                if "plant socket" in subprocess.run(["docker", "compose", "logs", n + "-node"], cwd=WT, capture_output=True, text=True).stdout: break
                time.sleep(5)
            else: sys.exit("%s-node never came up" % n)
    try:
        sh(WT / "scripts/sim.sh", "--no-mission", timeout=1500)
        in_sim("src=ros2_ws/src/ricebot_sim/scripts; bash $src/reset_robot.sh %s %s %s" % POSE)
        time.sleep(8)                                    # let the pose settle and a fresh frame arrive
        in_sim("rm -rf /tmp/shots && mkdir -p /tmp/shots && python3 %s/snapshot.py /tmp/shots" % SNAP)
        tmp = WT / "run/readme-shots"; tmp.mkdir(parents=True, exist_ok=True)
        sh("docker", "cp", "ricebot-sim-1:/tmp/shots/.", tmp)
    finally:
        sh(WT / "scripts/sim.sh", "stop", check=False)
    save(tmp / "overhead_image.png", "sim-kitchen-overhead.png", 1120)
    save(tmp / "camera_image_raw.png", "sim-robot-camera.png", 1280)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", nargs="?", default="all", choices=["all", "design", "sim"])
    ap.add_argument("--skip-regen", action="store_true")
    a = ap.parse_args()
    if a.what in ("all", "design"): design(a)
    if a.what in ("all", "sim"): sim(a)
