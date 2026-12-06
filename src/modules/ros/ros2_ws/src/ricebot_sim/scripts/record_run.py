#!/usr/bin/env python3
"""Record a plant-mode run for evaluation: ground truth vs the robot's own
map pose, bumper contacts, mission state, rice count, battery.

    python3 record_run.py /tmp/run.csv      # Ctrl-C to stop

One row per 0.1 s of sim time (plus one per mission state change).
"""
import csv
import math
import sys

import rclpy
from rclpy.node import Node
from nav_msgs.msg import Odometry
from ricebot_msgs.msg import Bumpers
from ros_gz_interfaces.msg import Contacts
from sensor_msgs.msg import BatteryState
from std_msgs.msg import Int32, String
from tf2_ros import Buffer, TransformListener


def yaw(q):
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


class Rec(Node):
    def __init__(self, path):
        super().__init__("run_recorder", parameter_overrides=[
            rclpy.parameter.Parameter("use_sim_time", rclpy.Parameter.Type.BOOL, True)])
        self.f = open(path, "w", newline="")
        self.w = csv.writer(self.f)
        self.w.writerow(["t", "gt_x", "gt_y", "gt_yaw", "map_x", "map_y", "map_yaw",
                         "contact_l", "contact_r", "bumper_l", "bumper_r", "rice", "soc", "mission"])
        self.gt = None
        self.contact = [0, 0]
        self.bump = (False, False)
        self.rice = 0
        self.soc = float("nan")
        self.mission = ""
        self.tf = Buffer()
        TransformListener(self.tf, self)
        self.create_subscription(Odometry, "/sim/ground_truth", self.on_gt, 10)
        self.create_subscription(Contacts, "/sim/bumper_l", lambda m: self.on_contact(0, m), 10)
        self.create_subscription(Contacts, "/sim/bumper_r", lambda m: self.on_contact(1, m), 10)
        self.create_subscription(Bumpers, "/bumpers", self.on_bump, 10)
        self.create_subscription(Int32, "/sim/rice_collected", lambda m: setattr(self, "rice", m.data), 10)
        self.create_subscription(BatteryState, "/sim/battery", lambda m: setattr(self, "soc", m.percentage), 10)
        self.create_subscription(String, "/mission/state", self.on_mission, 10)
        self.create_timer(0.1, self.row)

    def on_gt(self, m):
        p = m.pose.pose
        self.gt = (p.position.x, p.position.y, yaw(p.orientation))

    def on_contact(self, i, m):
        if m.contacts:
            self.contact[i] += 1

    def on_bump(self, m):
        self.bump = (m.bumper_left, m.bumper_right)

    def on_mission(self, m):
        if m.data != self.mission:
            self.mission = m.data
            self.row()

    def row(self):
        if self.gt is None:
            return
        try:
            t = self.tf.lookup_transform("map", "base_footprint", rclpy.time.Time())
            tr = t.transform
            mp = (tr.translation.x, tr.translation.y, yaw(tr.rotation))
        except Exception:
            mp = (float("nan"),) * 3
        now = self.get_clock().now().nanoseconds * 1e-9
        self.w.writerow([f"{now:.2f}", *(f"{v:.4f}" for v in self.gt), *(f"{v:.4f}" for v in mp),
                         *self.contact, int(self.bump[0]), int(self.bump[1]), self.rice,
                         f"{self.soc:.4f}", self.mission])
        self.contact = [0, 0]
        self.f.flush()


def main():
    rclpy.init()
    n = Rec(sys.argv[1] if len(sys.argv) > 1 else "/tmp/run.csv")
    try:
        rclpy.spin(n)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
