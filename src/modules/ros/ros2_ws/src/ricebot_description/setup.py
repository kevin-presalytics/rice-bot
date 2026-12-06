"""ament_python package with data only (no CMake; ADR 0001)."""
import os
from glob import glob

from setuptools import setup

NAME = "ricebot_description"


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
    packages=[],
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + NAME]),
        ("share/" + NAME, ["package.xml"]),
    ] + tree("config", "urdf", "meshes", "launch", "rviz", "scripts"),
    zip_safe=True,
    description="Rice-Bot URDF, meshes and physical parameters.",
    license="MIT",
)
