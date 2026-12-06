#!/usr/bin/env python3
"""Save the latest image from each topic as a PNG.

    python3 scripts/snapshot.py [outdir] [topic ...]
    default topics: /overhead/image /camera/image_raw
"""
import sys

import cv2
import rclpy
from cv_bridge import CvBridge
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image


def main():
    outdir = sys.argv[1] if len(sys.argv) > 1 else "."
    topics = sys.argv[2:] or ["/overhead/image", "/camera/image_raw"]
    rclpy.init()
    node = Node("snapshot", parameter_overrides=[])
    node.set_parameters([rclpy.parameter.Parameter("use_sim_time", value=True)])
    bridge, pending = CvBridge(), set(topics)

    def cb(topic):
        def f(msg):
            if topic in pending:
                path = f"{outdir}/{topic.strip('/').replace('/', '_')}.png"
                cv2.imwrite(path, bridge.imgmsg_to_cv2(msg, "bgr8"))
                print(f"{topic} -> {path} ({msg.width}x{msg.height}, frame {msg.header.frame_id})")
                pending.discard(topic)
        return f

    subs = [node.create_subscription(Image, t, cb(t), qos_profile_sensor_data) for t in topics]
    end = node.get_clock().now().nanoseconds + 30e9
    while pending and rclpy.ok():
        rclpy.spin_once(node, timeout_sec=0.5)
    del subs
    rclpy.shutdown()


if __name__ == "__main__":
    main()
