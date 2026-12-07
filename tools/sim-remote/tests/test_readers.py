import numpy as np
import math

import pytest

from ricebot_sim_remote import bags, canlogs


def make_bag(path):
    from rosbags.rosbag2 import StoragePlugin, Writer
    from rosbags.typesys import Stores, get_typestore
    ts = get_typestore(Stores.ROS2_JAZZY)
    Odom = ts.types["nav_msgs/msg/Odometry"]
    Hdr, Time = ts.types["std_msgs/msg/Header"], ts.types["builtin_interfaces/msg/Time"]
    with Writer(path, version=Writer.VERSION_LATEST, storage_plugin=StoragePlugin.MCAP) as w:
        c = w.add_connection("/odom", Odom.__msgtype__, typestore=ts)
        for i in range(100):
            m = ts.types["nav_msgs/msg/Odometry"](
                header=Hdr(stamp=Time(sec=0, nanosec=0), frame_id="odom"), child_frame_id="base",
                pose=ts.types["geometry_msgs/msg/PoseWithCovariance"](
                    pose=ts.types["geometry_msgs/msg/Pose"](
                        position=ts.types["geometry_msgs/msg/Point"](x=i * 0.1, y=0.0, z=0.0),
                        orientation=ts.types["geometry_msgs/msg/Quaternion"](x=0.0, y=0.0, z=0.0, w=1.0)),
                    covariance=np.zeros(36)),
                twist=ts.types["geometry_msgs/msg/TwistWithCovariance"](
                    twist=ts.types["geometry_msgs/msg/Twist"](
                        linear=ts.types["geometry_msgs/msg/Vector3"](x=0.1, y=0.0, z=0.0),
                        angular=ts.types["geometry_msgs/msg/Vector3"](x=0.0, y=0.0, z=0.0)),
                    covariance=np.zeros(36)))
            w.write(c, 1_000_000_000 + i * 100_000_000, ts.serialize_cdr(m, Odom.__msgtype__))


def test_bag(tmp_path):
    p = tmp_path / "bag"
    make_bag(p)
    i = bags.info(p)
    assert i["topics"][0]["topic"] == "/odom" and i["topics"][0]["count"] == 100
    assert i["duration_s"] == pytest.approx(9.9)
    s = bags.topic_series(p, "/odom", "pose.pose.position.x", max_samples=10)
    assert s["returned"] <= 10 and s["stats"]["last"] == pytest.approx(9.9) and s["stats"]["first"] == 0
    w = bags.topic_series(p, "/odom", "pose.pose.position.x", start_s=5, end_s=6)
    assert 9 <= w["matched"] <= 11
    m = bags.topic_series(p, "/odom", max_samples=2)
    assert m["samples"][0]["msg"]["pose"]["pose"]["position"]["x"] == 0
    with pytest.raises(KeyError):
        bags.topic_series(p, "/nope")
    with pytest.raises(TypeError):
        bags.topic_series(p, "/odom", "pose.pose.position")


def test_can(tmp_path):
    d = canlogs.db()
    wo = d.get_message_by_name("WHEEL_ODOM")
    sig = [s.name for s in wo.signals][0]
    log = tmp_path / "can.log"
    lines = []
    for i in range(50):
        data = wo.encode({s.name: 0 for s in wo.signals} | {sig: i}, strict=False)
        lines.append(f"({1700000000 + i * 0.02:.6f}) vcan0 {wo.frame_id:03X}#{data.hex().upper()}")
    lines += ["(1700000002.000000) vcan0 7FF#00", "garbage line"]
    log.write_text("\n".join(lines) + "\n")
    s = canlogs.summary(log)
    assert s["frames"] == 51 and s["unknown_ids"] == {"0x7ff": 1}
    e = next(m for m in s["messages"] if m["message"] == "WHEEL_ODOM")
    assert e["count"] == 50 and e["hz"] == pytest.approx(50, rel=0.01)
    r = canlogs.signal_series(log, "WHEEL_ODOM", [sig], max_samples=5)
    assert r["returned"] <= 5 and r["stats"][sig]["last"] == 49
    with pytest.raises(KeyError):
        canlogs.signal_series(log, "NOPE")
