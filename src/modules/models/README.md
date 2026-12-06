# models module — Jetson Nano (camera + detector)

Runs on the Nano 2 GB natively (JetPack 4.6, **Python 3.6**, no ROS) and in the
`jetson` service (built from this module) (Ubuntu 18.04, same Python/GStreamer, inference mocked).
See [ADR 0002](../docs/decisions/0002-compute-architecture.md).

```
camera (GStreamer) ──► detector ──► UDP detections ──► Pi vision_bridge (/detections)
 real: nvarguscamerasrc     real: jetson-inference (TensorRT)
 sim:  udpsrc ← Gazebo cam  sim:  mock (OpenCV / scripted)
```

Not written yet: the camera source, mock detector, and the UDP packet format
(`software-architecture/interfaces.md`). Keep code Python 3.6-compatible
(no walrus operator, no `dataclasses` without the backport, etc.).
