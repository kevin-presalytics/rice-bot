#!/usr/bin/env python3
"""Turn frames saved by the inference server into a YOLO dataset.

    python3 prepare.py ~/ricebot-frames /path/to/dataset

Consecutive frames are nearly identical, so a random split would test on copies of the training
images. Instead the floor is cut into position cells and whole cells go to train, val or test.
The objects are the SAME in all three splits (one sim world): the scores say nothing about new
objects, rooms, or real camera images.
"""
import argparse
import collections
import glob
import hashlib
import io
import json
import math
import os
import shutil

from PIL import Image

CLASSES = ["rice_patch", "dog_bowl", "chair", "table", "unlabelled"]
CELL_M = 0.35


def split_of(robot):
    cell = "%d,%d" % (math.floor(robot[0] / CELL_M), math.floor(robot[1] / CELL_M))
    k = int(hashlib.md5(cell.encode()).hexdigest(), 16) % 10
    return "test" if k < 2 else "val" if k < 4 else "train"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("frames")
    ap.add_argument("out")
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    for s in ("train", "val", "test"):
        os.makedirs(os.path.join(out, "images", s))
        os.makedirs(os.path.join(out, "labels", s))
    frames, boxes, seen = collections.Counter(), collections.Counter(), set()
    for path in sorted(glob.glob(os.path.join(a.frames, "**", "*.json"), recursive=True)):
        jpg = path[:-5] + ".jpg"
        with open(path) as f:
            m = json.load(f)
        with open(jpg, "rb") as f:
            data = f.read()
        try:
            Image.open(io.BytesIO(data)).load()
        except OSError:
            print("unreadable, skipped:", jpg)
            continue
        digest = hashlib.md5(data).hexdigest()
        if digest in seen or m.get("labels") is None or not m.get("hints"):
            continue                              # a parked robot sends the same picture again
        seen.add(digest)
        split = split_of(m["hints"]["robot"])
        stem = os.path.basename(path)[:-5]
        shutil.copy(jpg, os.path.join(out, "images", split, stem + ".jpg"))
        with open(os.path.join(out, "labels", split, stem + ".txt"), "w") as f:
            for l in m["labels"]:
                x0, y0, x1, y1 = l["box"]
                f.write("%d %.6f %.6f %.6f %.6f\n" % (
                    CLASSES.index(l["cls"]), (x0 + x1) / 2 / m["w"], (y0 + y1) / 2 / m["h"],
                    (x1 - x0) / m["w"], (y1 - y0) / m["h"]))
                boxes[split, l["cls"]] += 1
        frames[split] += 1
    with open(os.path.join(out, "data.yaml"), "w") as f:
        f.write("path: %s\ntrain: images/train\nval: images/val\ntest: images/test\nnames: %s\n"
                % (out, json.dumps(CLASSES)))
    print("frames", dict(frames))
    for k in sorted(boxes):
        print("boxes", k, boxes[k])


if __name__ == "__main__":
    main()
