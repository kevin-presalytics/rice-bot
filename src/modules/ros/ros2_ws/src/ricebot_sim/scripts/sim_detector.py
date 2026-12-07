#!/usr/bin/env python3
"""Nano sim: the sim's stand-in for the Jetson's object detector (ADR 0009 §6, stage A).

Outside the robot's ROS graph in spirit: it only emits what the real Nano emits, small UDP
datagrams of detections (class, confidence, pixel box, timestamp). The Pi side projects them
onto the floor. It cheats in one way: it knows the world (ground truth), projects every object
through the real camera model to a pixel box, and then degrades that the way a detector would:
confidence falls with apparent size, boxes jitter, some are missed, a few are false.

Low-confidence detections are saved as frames + crops (+ metadata) under --snapshots, for later
retraining (ADR 0009 §5).

    python3 sim_detector.py --objects worlds/kitchen_objects.json [--port 5800] [--snapshots DIR]
"""
import argparse
import json
import math
import os
import random
import socket
import time

import numpy as np
import rclpy
import yaml
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy, qos_profile_sensor_data
from sensor_msgs.msg import Image
from std_msgs.msg import String
from tf2_msgs.msg import TFMessage

# Apparent-size scale (px, geometric mean of box width and height) at which a class reaches 63 % of its
# base confidence, and that base confidence. ASSUMED: replaced by the real model's behaviour.
CLASSES = {
    "rice_patch": (0.90, 15.0),
    "dog_bowl": (0.92, 22.0),
    "chair": (0.90, 35.0),
    "table": (0.90, 35.0),
    "unlabelled": (0.38, 25.0),   # the detector has no class for it: always low confidence
}
SNAPSHOT_BELOW = 0.60            # frames with detections under this are kept for retraining
MIN_BOX_PX = 8                   # smaller than this is not reported


def yaw_of(q):
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


class Det(Node):
    def __init__(self, a):
        super().__init__("sim_detector", parameter_overrides=[])
        self.set_parameters([rclpy.parameter.Parameter("use_sim_time", value=True)])
        self.a = a
        self.rng = random.Random(a.seed)
        w = json.load(open(a.objects))
        self.objects = w["objects"]
        self.patches = {p["id"]: p for p in w["rice_patches"]}
        self.taken = set()
        self.bowl_pose = {}
        cam = yaml.safe_load(open(a.robot_yaml))["camera"]
        self.W, self.H = cam["width"], cam["height"]
        self.f = (self.W / 2) / math.tan(cam["hfov"] / 2)
        self.cam_x, self.cam_z, self.pitch = cam["x"], cam["z"], cam["pitch"]
        self.pose = None
        self.pose_t = 0.0
        self.last_img = None
        self.seq = 0
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        os.makedirs(a.snapshots, exist_ok=True)
        self.saved = {}   # object id -> last save time
        self.create_subscription(Odometry, "/sim/ground_truth", self.on_pose, 10)
        self.create_subscription(TFMessage, "/sim/dynamic_pose", self.on_dyn, 10)
        self.create_subscription(String, "/sim/rice_taken", lambda m: self.taken.add(m.data),
                                 QoSProfile(depth=500, reliability=ReliabilityPolicy.RELIABLE,
                                            durability=DurabilityPolicy.TRANSIENT_LOCAL))
        self.create_subscription(Image, "/camera/image_raw", self.on_img, qos_profile_sensor_data)
        self.create_timer(1.0 / a.rate, self.tick)
        self.get_logger().info(f"{len(self.objects)} objects, {len(self.patches)} rice patches; UDP :{a.port}")

    def on_pose(self, m):
        p = m.pose.pose
        self.pose = (p.position.x, p.position.y, yaw_of(p.orientation))
        self.pose_t = m.header.stamp.sec + m.header.stamp.nanosec * 1e-9

    def on_dyn(self, m):
        for t in m.transforms:
            if t.child_frame_id.startswith("dog_bowl") and "::" not in t.child_frame_id:
                self.bowl_pose[t.child_frame_id] = (t.transform.translation.x, t.transform.translation.y)

    def on_img(self, m):
        self.last_img = m

    # ---------------------------------------------------------------- projection
    def project(self, pts_world):
        """World points -> pixel coordinates (u, v, depth). None if any point is behind the camera."""
        x, y, yaw = self.pose
        c, s = math.cos(yaw), math.sin(yaw)
        cp, sp = math.cos(self.pitch), math.sin(self.pitch)
        out = []
        for (px, py, pz) in pts_world:
            dx, dy = px - x, py - y
            rx, ry, rz = c * dx + s * dy - self.cam_x, -s * dx + c * dy, pz - self.cam_z   # robot frame, camera origin
            zo = rx * cp - rz * sp               # along the optical axis (camera x, pitched down)
            xo = -ry                             # right
            yo = -(rx * sp + rz * cp)            # down
            if zo <= 0.03:
                return None
            out.append((self.W / 2 + self.f * xo / zo, self.H / 2 + self.f * yo / zo, zo))
        return out

    def box_of(self, pts_world):
        pr = self.project(pts_world)
        if pr is None:
            return None
        us, vs = [p[0] for p in pr], [p[1] for p in pr]
        x0, y0, x1, y1 = min(us), min(vs), max(us), max(vs)
        area = max((x1 - x0) * (y1 - y0), 1e-6)
        cx0, cy0, cx1, cy1 = max(x0, 0), max(y0, 0), min(x1, self.W), min(y1, self.H)
        if cx1 <= cx0 or cy1 <= cy0:
            return None
        if (cx1 - cx0) * (cy1 - cy0) / area < 0.6:        # mostly out of frame
            return None
        return cx0, cy0, cx1, cy1

    @staticmethod
    def corners(cx, cy, w, d, h):
        return [(cx + sx * w / 2, cy + sy * d / 2, z) for sx in (-1, 1) for sy in (-1, 1) for z in (0.0, h)]

    # ---------------------------------------------------------------- one frame
    def tick(self):
        if self.pose is None:
            return
        dets = []
        for o in self.objects:
            cx, cy = o["x"], o["y"]
            if o["id"] in self.bowl_pose:
                cx, cy = self.bowl_pose[o["id"]]
            if o["shape"] == "circle":
                pts = self.corners(cx, cy, 2 * o["r"], 2 * o["r"], o["h"])
            else:
                pts = self.corners(cx, cy, o["w"], o["d"], o["h"])
            dets.append((o["class"], o["id"], pts))
        for pid, p in self.patches.items():
            left = [g for g in p["grains"] if g[0] not in self.taken]
            if not left:
                continue
            xs, ys = [g[1] for g in left], [g[2] for g in left]
            pad = 0.006
            pts = [(x, y, z) for x in (min(xs) - pad, max(xs) + pad) for y in (min(ys) - pad, max(ys) + pad) for z in (0.0, 0.004)]
            dets.append(("rice_patch", pid, pts))
        out, weak = [], []
        for cls, oid, pts in dets:
            box = self.box_of(pts)
            if box is None:
                continue
            x0, y0, x1, y1 = box
            w, h = x1 - x0, y1 - y0
            if min(w, h) < 2 or max(w, h) < MIN_BOX_PX:
                continue
            base, s0 = CLASSES[cls]
            conf = base * (1 - math.exp(-math.sqrt(w * h) / s0)) + self.rng.gauss(0, 0.04)
            if conf < 0.15 or self.rng.random() < self.a.p_miss:
                continue
            jit = lambda v: v + self.rng.gauss(0, 1.5)
            d = {"cls": cls, "conf": round(max(min(conf, 0.99), 0.0), 3), "box": [round(jit(x0), 1), round(jit(y0), 1), round(jit(x1), 1), round(jit(y1), 1)]}
            out.append(d)
            if d["conf"] < SNAPSHOT_BELOW:
                weak.append((oid, d))
        # A false rice patch now and then, low confidence, somewhere on the floor in view.
        if self.rng.random() < self.a.p_false:
            u, v = self.rng.uniform(100, self.W - 100), self.rng.uniform(self.H * 0.7, self.H * 0.95)
            out.append({"cls": "rice_patch", "conf": round(self.rng.uniform(0.25, 0.5), 3), "box": [u - 20, v - 6, u + 20, v + 6]})
            weak.append(("false", out[-1]))
        self.seq += 1
        t = self.pose_t     # when the "picture" was taken, not when it is sent (ADR 0011 §4)
        msg = {"v": 1, "t": t, "seq": self.seq, "w": self.W, "h": self.H, "dets": out}
        self.sock.sendto(json.dumps(msg).encode(), ("127.0.0.1", self.a.port))
        for oid, d in weak:
            self.snapshot(oid, d, t)

    def snapshot(self, oid, d, t):
        """Keep a frame and a crop of a weak detection (at most one per object every 3 s)."""
        if self.last_img is None or t - self.saved.get(oid, -1e9) < 3.0:
            return
        self.saved[oid] = t
        import cv2
        m = self.last_img
        img = np.frombuffer(m.data, dtype=np.uint8).reshape(m.height, m.width, -1)
        img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR) if m.encoding == "rgb8" else img
        x0, y0, x1, y1 = [int(v) for v in d["box"]]
        pad = 10
        crop = img[max(y0 - pad, 0):min(y1 + pad, m.height), max(x0 - pad, 0):min(x1 + pad, m.width)]
        stem = os.path.join(self.a.snapshots, f"{int(t * 1000):010d}_{oid}")
        cv2.imwrite(stem + "_frame.png", img)
        cv2.imwrite(stem + "_crop.png", crop)
        json.dump({"t": t, "object": oid, "det": d, "robot_pose_world": self.pose}, open(stem + ".json", "w"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--objects", required=True)
    ap.add_argument("--robot-yaml", default="/workspace/src/modules/ros/ros2_ws/src/ricebot_description/config/robot_single_level.yaml")
    ap.add_argument("--port", type=int, default=5800)
    ap.add_argument("--rate", type=float, default=5.0)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--p-miss", type=float, default=0.1)
    ap.add_argument("--p-false", type=float, default=0.02)
    ap.add_argument("--snapshots", default="/tmp/ricebot_snapshots")
    a = ap.parse_args()
    rclpy.init()
    rclpy.spin(Det(a))


if __name__ == "__main__":
    main()
