#!/usr/bin/env python3
"""Generate worlds/kitchen.sdf: the Rice-Bot test kitchen.

Everything about the room is PLACEHOLDER until the real floor plan is measured
(cabinet toe-kicks especially: design-brief toe_kick_height / toe_kick_depth).
Edit the constants below and re-run; the .sdf is generated, don't hand-edit it.

    python3 scripts/generate_world.py

Layout (metres, world frame, origin = room centre, +X east, +Y north):
  - 4.0 x 3.5 m room, wood floor
  - cabinet run along the north wall and a short run on the east wall, each with
    a recessed toe-kick (the thing the D-shaped front has to reach under)
  - a table with four legs (thin lidar targets) and the dog's bowls
  - rice: patches of grains (ADR 0009 §7): around the bowls, in the open, by the east cabinet,
    and one under the toe-kick
  - a chair (semi-static) and a small unlabelled object (a toy the detector will not know)
  - worlds/kitchen_objects.json: ground truth for the sim detector and for scoring
  - a placeholder dock on the west wall
  - an overhead camera (1 Hz) for bird's-eye debug images on /overhead/image
"""
import argparse
import json
import math
import pathlib
import random

OUT = pathlib.Path(__file__).resolve().parents[1] / "worlds" / "kitchen.sdf"
OBJECTS_OUT = OUT.with_name("kitchen_objects.json")

ROOM_X, ROOM_Y = 4.0, 3.5
WALL_T, WALL_H = 0.10, 0.60          # walls only need to be taller than the lidar

TOE_KICK_H = 0.1016                  # measured 4 in (owner, design-brief 2026-12-01)
TOE_KICK_D = 0.1016                  # measured 4 in (owner, design-brief 2026-12-01)
CAB_DEPTH, CAB_H, TOP_T, TOP_OVERHANG = 0.60, 0.90, 0.03, 0.02

FLOOR_RGB = (0.55, 0.40, 0.26)
CAB_RGB = (0.85, 0.85, 0.80)
PLINTH_RGB = (0.25, 0.25, 0.25)
TOP_RGB = (0.30, 0.30, 0.32)
WALL_RGB = (0.90, 0.88, 0.82)
RICE_RGB = (0.97, 0.96, 0.92)

# Dog bowls are dynamic so the robot can push them (ADR 0008). ASSUMED: a
# steel bowl with food/water ≈ 1 kg; bowl–floor friction 0.6 (a rubber rim on
# vinyl/wood is 0.5–0.8). Measure the real bowls.
BOWL_R, BOWL_H, BOWL_MASS, BOWL_MU = 0.09, 0.06, 1.0, 0.6

RICE_SIZE = (0.007, 0.0025, 0.0025)  # one grain of long-grain rice
PATCH_GRAINS = 6                     # grains per patch (ADR 0009 §7: the detector sees patches)
PATCH_RADIUS = 0.035                 # grains scatter within this of the patch centre
PATCHES_AROUND_BOWLS = 3
PATCHES_OPEN = 2
PATCHES_EAST = 1
PATCHES_UNDER_TOE_KICK = 1
SEED = 7

ROBOT_SPAWN = (-1.0, 0.3, 0.0)       # for reference; set in sim.launch.py


def material(rgb):
    r, g, b = rgb
    return (f"<material><ambient>{r} {g} {b} 1</ambient>"
            f"<diffuse>{r} {g} {b} 1</diffuse><specular>0.1 0.1 0.1 1</specular></material>")


def box(name, center, size, rgb, yaw=0.0, collide=True):
    """A static box model. center is the box centre."""
    x, y, z = center
    sx, sy, sz = size
    geom = f"<geometry><box><size>{sx:.4f} {sy:.4f} {sz:.4f}</size></box></geometry>"
    col = f"<collision name='c'>{geom}</collision>" if collide else ""
    return (f"<model name='{name}'><static>true</static>"
            f"<pose>{x:.4f} {y:.4f} {z:.4f} 0 0 {yaw:.4f}</pose>"
            f"<link name='link'>{col}<visual name='v'>{geom}{material(rgb)}</visual></link></model>")


def cylinder(name, center, radius, length, rgb):
    x, y, z = center
    geom = f"<geometry><cylinder><radius>{radius}</radius><length>{length}</length></cylinder></geometry>"
    return (f"<model name='{name}'><static>true</static><pose>{x} {y} {z} 0 0 0</pose>"
            f"<link name='link'><collision name='c'>{geom}</collision>"
            f"<visual name='v'>{geom}{material(rgb)}</visual></link></model>")


def bowl(name, x, y, rgb):
    """A movable bowl: solid-cylinder inertia, rim friction BOWL_MU."""
    r, h, m = BOWL_R, BOWL_H, BOWL_MASS
    ixx = m * (3 * r * r + h * h) / 12
    geom = f"<geometry><cylinder><radius>{r}</radius><length>{h}</length></cylinder></geometry>"
    fr = f"<surface><friction><ode><mu>{BOWL_MU}</mu><mu2>{BOWL_MU}</mu2></ode></friction></surface>"
    return (f"<model name='{name}'><pose>{x} {y} {h / 2} 0 0 0</pose>"
            f"<link name='link'><inertial><mass>{m}</mass><inertia><ixx>{ixx:.6f}</ixx><iyy>{ixx:.6f}</iyy>"
            f"<izz>{m * r * r / 2:.6f}</izz><ixy>0</ixy><ixz>0</ixz><iyz>0</iyz></inertia></inertial>"
            f"<collision name='c'>{geom}{fr}</collision>"
            f"<visual name='v'>{geom}{material(rgb)}</visual></link></model>")


def chair(x, y):
    """Four legs, a seat at 0.45 m and a back: static, semi-static in the object map."""
    parts = [box(f"chair_leg_{i}", (x + sx * 0.18, y + sy * 0.18, 0.225), (0.03, 0.03, 0.45), (0.35, 0.22, 0.12))
             for i, (sx, sy) in enumerate([(1, 1), (1, -1), (-1, 1), (-1, -1)])]
    parts.append(box("chair_seat", (x, y, 0.47), (0.42, 0.42, 0.04), (0.40, 0.26, 0.15)))
    parts.append(box("chair_back", (x - 0.19, y, 0.72), (0.03, 0.42, 0.45), (0.40, 0.26, 0.15)))
    return parts


def cabinet_run(name, x0, x1, y0, y1, front):
    """Cabinets filling the rectangle x0..x1, y0..y1 (wall side included).
    front is 'north'/'south'/'east'/'west': the side facing the room."""
    parts = []
    # Carcass: full footprint, from toe-kick height up to the counter.
    parts.append(box(f"{name}_carcass", ((x0 + x1) / 2, (y0 + y1) / 2, (TOE_KICK_H + CAB_H) / 2),
                     (x1 - x0, y1 - y0, CAB_H - TOE_KICK_H), CAB_RGB))
    # Plinth: recessed by TOE_KICK_D on the room side.
    px0, px1, py0, py1 = x0, x1, y0, y1
    if front == "south":
        py0 += TOE_KICK_D
    elif front == "north":
        py1 -= TOE_KICK_D
    elif front == "west":
        px0 += TOE_KICK_D
    elif front == "east":
        px1 -= TOE_KICK_D
    parts.append(box(f"{name}_plinth", ((px0 + px1) / 2, (py0 + py1) / 2, TOE_KICK_H / 2),
                     (px1 - px0, py1 - py0, TOE_KICK_H), PLINTH_RGB))
    # Counter top with a small overhang on the room side.
    tx0, tx1, ty0, ty1 = x0, x1, y0, y1
    if front == "south":
        ty0 -= TOP_OVERHANG
    elif front == "west":
        tx0 -= TOP_OVERHANG
    parts.append(box(f"{name}_top", ((tx0 + tx1) / 2, (ty0 + ty1) / 2, CAB_H + TOP_T / 2),
                     (tx1 - tx0, ty1 - ty0, TOP_T), TOP_RGB))
    return parts


def rice(name, x, y, yaw):
    # Visual only: tiny dynamic bodies make the physics unstable, and the
    # vacuum will "collect" grains by removing them (gz /world/.../remove).
    return box(name, (x, y, RICE_SIZE[2] / 2), RICE_SIZE, RICE_RGB, yaw=yaw, collide=False)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, default=SEED, help="rice layout seed")
    args = ap.parse_args()
    rng = random.Random(args.seed)
    hx, hy = ROOM_X / 2, ROOM_Y / 2
    m = []

    # Walls (inner faces on the room rectangle).
    m.append(box("wall_n", (0, hy + WALL_T / 2, WALL_H / 2), (ROOM_X + 2 * WALL_T, WALL_T, WALL_H), WALL_RGB))
    m.append(box("wall_s", (0, -hy - WALL_T / 2, WALL_H / 2), (ROOM_X + 2 * WALL_T, WALL_T, WALL_H), WALL_RGB))
    m.append(box("wall_e", (hx + WALL_T / 2, 0, WALL_H / 2), (WALL_T, ROOM_Y, WALL_H), WALL_RGB))
    m.append(box("wall_w", (-hx - WALL_T / 2, 0, WALL_H / 2), (WALL_T, ROOM_Y, WALL_H), WALL_RGB))

    # Cabinets: north run (front faces south) and east run (front faces west).
    north_front_y = hy - CAB_DEPTH
    m += cabinet_run("cab_north", -hx, 0.6, north_front_y, hy, "south")
    m += cabinet_run("cab_east", hx - CAB_DEPTH, hx, -0.7, north_front_y, "west")

    # Table: 1.2 x 0.8 top at 0.75 m on four 50 mm legs.
    tx, ty, tw, td, th = -0.5, -0.6, 1.2, 0.8, 0.75
    m.append(box("table_top", (tx, ty, th - 0.015), (tw, td, 0.03), (0.45, 0.30, 0.18)))
    for i, (sx, sy) in enumerate([(1, 1), (1, -1), (-1, 1), (-1, -1)]):
        m.append(box(f"table_leg_{i}", (tx + sx * (tw / 2 - 0.05), ty + sy * (td / 2 - 0.05), (th - 0.03) / 2),
                     (0.05, 0.05, th - 0.03), (0.40, 0.27, 0.16)))

    # Dog bowls in front of the north cabinets.
    bowls = [(0.15, north_front_y - 0.16), (0.40, north_front_y - 0.16)]
    for i, (bx, by) in enumerate(bowls):
        m.append(bowl(f"dog_bowl_{i}", bx, by, (0.75, 0.15, 0.12)))

    # Placeholder dock against the west wall (Qi pad + guide; not designed yet).
    m.append(box("dock", (-hx + 0.06, -1.0, 0.04), (0.12, 0.26, 0.08), (0.2, 0.2, 0.2)))

    # Chair, and a small object the detector has no class for (a toy).
    chair_xy = (-1.2, 0.55)
    m += chair(*chair_xy)
    toy_xy = (0.9, 0.2)
    m.append(box("toy_0", (toy_xy[0], toy_xy[1], 0.03), (0.12, 0.08, 0.06), (0.1, 0.5, 0.9), yaw=0.4))

    # Rice, in patches (ADR 0009 §7): centres first, then grains scattered around each.
    def clear(x, y):
        return (all(math.hypot(x - bx, y - by) > BOWL_R + 0.07 for bx, by in bowls)
                and math.hypot(x - chair_xy[0], y - chair_xy[1]) > 0.35
                and math.hypot(x - toy_xy[0], y - toy_xy[1]) > 0.20)

    centres = []
    def pick(kind, sample, count):
        while sum(1 for c in centres if c[2] == kind) < count:
            x, y = sample()
            if clear(x, y) and all(math.hypot(x - cx, y - cy) > 0.25 for cx, cy, _ in centres):
                centres.append((x, y, kind))

    def around_bowl():
        cx, cy = rng.choice(bowls)
        r, a = rng.uniform(0.18, 0.40), rng.uniform(0, 2 * math.pi)
        return cx + r * math.cos(a), min(cy + r * math.sin(a), north_front_y - 0.12)
    pick("bowls", around_bowl, PATCHES_AROUND_BOWLS)
    pick("open", lambda: (rng.uniform(-0.9, 0.9), rng.uniform(-0.05, 0.6)), PATCHES_OPEN)
    pick("east", lambda: (rng.uniform(1.05, 1.25), rng.uniform(-0.3, 0.5)), PATCHES_EAST)
    pick("toe_kick", lambda: (rng.uniform(-0.2, 0.5), north_front_y + 0.05), PATCHES_UNDER_TOE_KICK)

    n = 0
    patches = []
    for pi, (cx, cy, kind) in enumerate(centres):
        names = []
        for _ in range(PATCH_GRAINS):
            r, a = PATCH_RADIUS * math.sqrt(rng.random()), rng.uniform(0, 2 * math.pi)
            x, y = cx + r * math.cos(a), cy + r * math.sin(a)
            if kind == "toe_kick":
                y = min(max(y, north_front_y + 0.015), north_front_y + TOE_KICK_D - 0.015)
            name = f"rice_{n:03d}"
            m.append(rice(name, x, y, rng.uniform(0, math.pi)))
            names.append([name, round(x, 4), round(y, 4)])
            n += 1
        patches.append({"id": f"patch_{pi}", "kind": kind, "x": round(cx, 4), "y": round(cy, 4), "grains": names})
    n_grains = n

    # Ground truth for the sim detector (Nano sim) and for scoring. Never read by the robot.
    objects = [
        {"id": f"dog_bowl_{i}", "class": "dog_bowl", "truth": "movable", "shape": "circle", "x": bx, "y": by,
         "r": BOWL_R, "h": BOWL_H, "dynamic": True} for i, (bx, by) in enumerate(bowls)
    ] + [
        {"id": "chair", "class": "chair", "truth": "semi_static", "shape": "rect", "x": chair_xy[0], "y": chair_xy[1],
         "w": 0.42, "d": 0.42, "h": 0.95},
        {"id": "table", "class": "table", "truth": "semi_static", "shape": "rect", "x": tx, "y": ty, "w": tw, "d": td, "h": th},
        {"id": "toy_0", "class": "unlabelled", "truth": "unknown", "shape": "rect", "x": toy_xy[0], "y": toy_xy[1],
         "w": 0.12, "d": 0.08, "h": 0.06},
    ]
    OBJECTS_OUT.write_text(json.dumps({"seed": args.seed, "objects": objects, "rice_patches": patches}, indent=1))

    fr, fg, fb = FLOOR_RGB
    world = f"""<?xml version="1.0"?>
<!-- GENERATED by scripts/generate_world.py; edit that, not this. -->
<sdf version="1.9">
  <world name="kitchen">
    <physics name="1ms" type="ignored">
      <max_step_size>0.001</max_step_size>
      <real_time_factor>1.0</real_time_factor>
    </physics>
    <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
    <plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>
    <plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>
    <plugin filename="gz-sim-sensors-system" name="gz::sim::systems::Sensors">
      <render_engine>ogre2</render_engine>
    </plugin>
    <plugin filename="gz-sim-imu-system" name="gz::sim::systems::Imu"/>
    <plugin filename="gz-sim-contact-system" name="gz::sim::systems::Contact"/>

    <scene>
      <ambient>0.5 0.5 0.5 1</ambient>
      <background>0.7 0.75 0.8 1</background>
      <shadows>true</shadows>
    </scene>

    <light type="directional" name="sun">
      <cast_shadows>true</cast_shadows>
      <pose>0 0 10 0 0 0</pose>
      <diffuse>0.85 0.85 0.85 1</diffuse>
      <specular>0.2 0.2 0.2 1</specular>
      <direction>-0.3 0.2 -0.9</direction>
    </light>
    <light type="point" name="ceiling">
      <pose>0 0 2.4 0 0 0</pose>
      <diffuse>0.5 0.5 0.5 1</diffuse>
      <attenuation><range>8</range><constant>0.5</constant><linear>0.05</linear><quadratic>0.01</quadratic></attenuation>
      <cast_shadows>false</cast_shadows>
    </light>

    <model name="floor">
      <static>true</static>
      <link name="link">
        <collision name="c">
          <geometry><plane><normal>0 0 1</normal><size>{ROOM_X + 1} {ROOM_Y + 1}</size></plane></geometry>
          <surface><friction><ode><mu>1.0</mu><mu2>1.0</mu2></ode></friction></surface>
        </collision>
        <visual name="v">
          <geometry><plane><normal>0 0 1</normal><size>{ROOM_X + 1} {ROOM_Y + 1}</size></plane></geometry>
          <material><ambient>{fr} {fg} {fb} 1</ambient><diffuse>{fr} {fg} {fb} 1</diffuse><specular>0.05 0.05 0.05 1</specular></material>
        </visual>
      </link>
    </model>

    <!-- Bird's-eye debug camera (not part of the robot). -->
    <model name="overhead_camera">
      <static>true</static>
      <pose>0 0 4.6 0 {math.pi / 2:.6f} {math.pi / 2:.6f}</pose>  <!-- north up, east right -->
      <link name="link">
        <sensor name="overhead" type="camera">
          <always_on>true</always_on>
          <update_rate>1</update_rate>
          <topic>overhead/image</topic>
          <camera>
            <horizontal_fov>0.95</horizontal_fov>
            <image><width>1120</width><height>980</height><format>R8G8B8</format></image>
            <clip><near>0.1</near><far>10</far></clip>
          </camera>
        </sensor>
      </link>
    </model>

    {chr(10).join('    ' + s for s in m).lstrip()}
  </world>
</sdf>
"""
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(world)
    print(f"wrote {OUT} ({len(m)} models, {len(patches)} rice patches, {n_grains} grains) and {OBJECTS_OUT.name}")


if __name__ == "__main__":
    main()
