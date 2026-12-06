"""ament_python package (no CMake; ADR 0001)."""
import os
from glob import glob

from setuptools import setup

NAME = "ricebot_sim"


def tree(*dirs):
    """data_files entries that install each dir recursively under share/NAME."""
    out = []
    for d in dirs:
        for root, _, files in os.walk(d):
            if files:
                out.append((os.path.join("share", NAME, root), [os.path.join(root, f) for f in files]))
    return out


setup(
    name=NAME,
    version="0.1.0",
    packages=[NAME],
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + NAME]),
        ("share/" + NAME, ["package.xml"]),
    ] + tree("worlds", "launch", "config", "scripts"),
    zip_safe=True,
    entry_points={"console_scripts": ["cmd_vel_watchdog = ricebot_sim.cmd_vel_watchdog:main"]},
    description="Rice-Bot Gazebo Harmonic worlds, spawn and ROS-Gazebo bridge.",
    license="MIT",
)
