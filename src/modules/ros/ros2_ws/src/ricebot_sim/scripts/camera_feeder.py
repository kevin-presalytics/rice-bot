#!/usr/bin/env python3
"""The sim's camera, as the edge detector sees it (ADR 0011 §2).

Hands out the newest Gazebo frame (JPEG), its stamp, and ground truth `hints` over a local socket.
It does no detection: that is `python3 -m ricebot_vision.edge` in the models module.

    python3 camera_feeder.py --objects worlds/kitchen_objects.json [--port 5801]

Needs the autonomous-mission sim topics (/sim/rice_taken, /sim/dynamic_pose) and its objects file.
"""
import argparse
import collections
import json
import math
import os
import sys

import cv2
import numpy as np
import rclpy
import yaml
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy, qos_profile_sensor_data
from sensor_msgs.msg import Image
from std_msgs.msg import String
from tf2_msgs.msg import TFMessage

SRC = os.environ.get("RICEBOT_SRC", "/workspace/src")
sys.path.insert(0, os.path.join(SRC, "modules", "models"))
from ricebot_vision.sources import FrameServer  # noqa: E402
from ricebot_vision.wire import Frame  # noqa: E402


def stamp_s(header):
    return header.stamp.sec + header.stamp.nanosec * 1e-9


class Feeder(Node):
    def __init__(self, a):
        super().__init__("camera_feeder")
        with open(a.objects) as f:
            world = json.load(f)
        self.objects, self.patches = world["objects"], world["rice_patches"]
        with open(a.robot_yaml) as f:
            cam = yaml.safe_load(f)["camera"]
        self.camera = {k: cam[k] for k in ("x", "z", "pitch", "hfov", "width", "height")}
        self.poses = collections.deque(maxlen=200)      # (stamp, [x, y, yaw])
        self.moved, self.taken = {}, set()
        self.seq, self.next_t, self.period = 0, 0.0, 1.0 / a.rate
        self.server = FrameServer(port=a.port)
        self.create_subscription(Odometry, "/sim/ground_truth", self.on_pose, 10)
        self.create_subscription(TFMessage, "/sim/dynamic_pose", self.on_dyn, 10)
        self.create_subscription(String, "/sim/rice_taken", lambda m: self.taken.add(m.data),
                                 QoSProfile(depth=500, reliability=ReliabilityPolicy.RELIABLE,
                                            durability=DurabilityPolicy.TRANSIENT_LOCAL))
        self.create_subscription(Image, "/camera/image_raw", self.on_img, qos_profile_sensor_data)
        self.get_logger().info("frames on 127.0.0.1:%d" % a.port)

    def on_pose(self, m):
        p, q = m.pose.pose.position, m.pose.pose.orientation
        yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
        self.poses.append((stamp_s(m.header), [p.x, p.y, yaw]))

    def on_dyn(self, m):
        for t in m.transforms:
            if "::" not in t.child_frame_id:
                self.moved[t.child_frame_id] = (t.transform.translation.x, t.transform.translation.y)

    def on_img(self, m):
        t = stamp_s(m.header)
        if not self.poses or (self.next_t - self.period <= t < self.next_t):
            return                                       # (a clock that jumps back starts over)
        self.next_t = t + self.period
        img = np.frombuffer(m.data, dtype=np.uint8).reshape(m.height, m.width, -1)
        if m.encoding == "rgb8":
            img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
        ok, jpeg = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 90])
        if not ok:
            return
        objects = []
        for o in self.objects:
            if o["id"] in self.moved and o.get("dynamic"):
                o = dict(o, x=self.moved[o["id"]][0], y=self.moved[o["id"]][1])
            objects.append(o)
        patches = [{"id": p["id"], "grains": [[g[1], g[2]] for g in p["grains"] if g[0] not in self.taken]}
                   for p in self.patches]
        robot = min(self.poses, key=lambda sp: abs(sp[0] - t))[1]    # pose when the image was taken
        self.seq += 1
        hints = {"camera": self.camera, "robot": robot, "objects": objects, "patches": patches}
        self.server.publish(Frame(self.seq, t, m.width, m.height, jpeg.tobytes(), hints))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--objects", required=True)
    ap.add_argument("--robot-yaml", default=os.path.join(
        SRC, "modules/ros/ros2_ws/src/ricebot_description/config/robot_single_level.yaml"))
    ap.add_argument("--port", type=int, default=5801)
    ap.add_argument("--rate", type=float, default=5.0, help="frames per sim second")
    a = ap.parse_args()
    rclpy.init()
    rclpy.spin(Feeder(a))


if __name__ == "__main__":
    main()
