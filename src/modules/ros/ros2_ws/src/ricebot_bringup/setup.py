import os
from setuptools import setup

NAME = "ricebot_bringup"


def tree(*dirs):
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
    ] + tree("launch", "config", "scripts"),
    zip_safe=True,
    description="Rice-Bot Pi software stack bringup.",
    license="MIT",
)
