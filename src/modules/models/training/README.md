# Detector training (on the Orin)

```bash
python3 prepare.py ~/ricebot-frames ~/ricebot-train/dataset
python3 train.py ~/ricebot-train/dataset/data.yaml --model yolo11n.pt --imgsz 1280 --batch 8 --name pretrained1280
```

Environment: a venv with `torch==2.8.0 torchvision==0.23.0` from
`https://pypi.jetson-ai-lab.io/jp6/cu126/+simple/`, plus `ultralytics` (8.4.229, installed `--no-deps`).
Run `yolo settings sync=False` to turn off its usage reporting. Keep it off the SD card (very slow installs).

## First results (2026-12-07)

1,323 train / 277 val / 394 test frames from one sim world, split by robot position. 60 epochs max.

| | pretrained 640 | scratch 640 | pretrained 1280 |
|---|---|---|---|
| mAP50 | 0.86 | 0.79 | 0.92 |
| mAP50-95 | 0.72 | 0.54 | 0.75 |
| rice recall, < 12 px | 0.00 | 0.00 | 0.52 |
| rice recall, 12-24 px | 0.58 | 0.07 | 0.86 |
| rice recall, >= 24 px | 0.77 | 0.58 | 0.88 |
| false alarms per image | 0.24 | 0.21 | 0.31 |
| inference on the Orin, ms | 7 | 7 | 18 |

Recall and false alarms are at confidence 0.25, IoU 0.5 (px = sqrt of box area in the 1280x720 frame).

**Limits:** the same objects appear in every split, so this says nothing about new objects, rooms or
real camera images. Labels ignore occlusion, and objects less than 60 % in frame are not labelled.
Table (25 test boxes, one instance) and the other single-instance classes are not meaningful scores.
