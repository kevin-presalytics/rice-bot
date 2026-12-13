#!/usr/bin/env python3
"""Train one detector and score it on the held-out test split.

    python3 train.py data.yaml --model yolo11n.pt  --imgsz 640 --name pretrained640
    python3 train.py data.yaml --model yolo11n.yaml --imgsz 640 --name scratch640     # random weights
"""
import argparse
import json
import os

from ultralytics import YOLO


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("--model", default="yolo11n.pt")
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--epochs", type=int, default=60)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--name", required=True)
    ap.add_argument("--project", default="runs")
    a = ap.parse_args()
    project = os.path.abspath(a.project)
    model = YOLO(a.model)
    model.train(data=a.data, imgsz=a.imgsz, epochs=a.epochs, batch=a.batch, project=project,
                name=a.name, rect=False, seed=0, patience=20, workers=6)
    best = YOLO(os.path.join(str(model.trainer.save_dir), "weights", "best.pt"))
    m = best.val(data=a.data, split="test", imgsz=a.imgsz, project=project, name=a.name + "_test")
    res = {"mAP50": float(m.box.map50), "mAP50_95": float(m.box.map), "ms_per_image": m.speed["inference"],
           "classes": {m.names[c]: dict(zip(("P", "R", "AP50", "AP50_95"), map(float, m.box.class_result(i))))
                       for i, c in enumerate(m.box.ap_class_index)}}
    with open(os.path.join(project, a.name + ".json"), "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
