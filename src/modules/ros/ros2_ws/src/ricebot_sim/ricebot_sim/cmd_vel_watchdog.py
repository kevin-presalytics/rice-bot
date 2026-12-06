"""Sim-only stand-in for can_bridge's drive-command behaviour (rust.md §6.1).

gz DiffDrive keeps executing the last Twist forever. The real chain doesn't:
can_bridge re-sends DRIVE_CMD at a fixed rate and sends zero when /cmd_vel
goes quiet, and the drive node has its own 200 ms watchdog. This node gives
the sim the same behaviour:

    /cmd_vel  ──►  [re-send at `rate` Hz, zero after `timeout` s]  ──►  /sim/diff_drive/cmd_vel

Retired when the simulated drive node (CAN → wheel joints) replaces DiffDrive.
"""
import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node


class CmdVelWatchdog(Node):
    def __init__(self):
        super().__init__("cmd_vel_watchdog")
        self.timeout = self.declare_parameter("timeout", 0.5).value
        rate = self.declare_parameter("rate", 20.0).value
        self.pub = self.create_publisher(Twist, "/sim/diff_drive/cmd_vel", 10)
        self.create_subscription(Twist, "/cmd_vel", self.on_cmd, 10)
        self.last = Twist()
        self.last_time = None
        self.timed_out = True
        self.create_timer(1.0 / rate, self.tick)

    def on_cmd(self, msg):
        self.last, self.last_time = msg, self.get_clock().now()
        if self.timed_out:
            self.timed_out = False
            self.get_logger().info("cmd_vel active")

    def tick(self):
        now = self.get_clock().now()
        stale = self.last_time is None or (now - self.last_time).nanoseconds * 1e-9 > self.timeout
        if stale and not self.timed_out:
            self.timed_out = True
            self.get_logger().warn(f"no /cmd_vel for {self.timeout}s: stopping")
        self.pub.publish(Twist() if stale else self.last)


def main():
    rclpy.init()
    rclpy.spin(CmdVelWatchdog())


if __name__ == "__main__":
    main()
