"""The edge detector: the process in the Jetson Nano's role (ADR 0011 §1).

    python3 -m ricebot_vision.edge --backend remote --url http://orin.local:9200

Frame source -> backend -> UDP detection packet to the Pi. If the backend is unavailable, or its answer
is too old, NO packet is sent: an empty packet means "looked, and the floor is clean".
"""
import argparse
import json
import logging
import os
import socket
import time

from .backends import Unavailable, make_backend
from .sources import ReplaySource, SocketSource

log = logging.getLogger("ricebot_vision.edge")


def step(frame, backend, send, max_age, clock=time.monotonic):
    """One frame. Returns "sent", "stale" or "unavailable"."""
    t0 = clock()
    try:
        r = backend.infer(frame)
    except Unavailable as e:
        log.warning("inference unavailable: %s", e)
        return "unavailable"
    if clock() - t0 > max_age:
        return "stale"
    send(json.dumps({"v": 1, "t": frame.capture_t, "seq": frame.seq, "w": frame.w, "h": frame.h,
                     "model": r.model, "dets": r.dets}).encode("utf-8"))
    return "sent"


def main():
    env = os.environ.get
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--backend", default=env("RICEBOT_VISION_BACKEND") or "oracle", choices=["oracle", "remote"])
    ap.add_argument("--url", default=env("RICEBOT_VISION_URL"))
    ap.add_argument("--dest", default=env("DETECTION_DEST") or "127.0.0.1:5800", help="the Pi, host:port")
    ap.add_argument("--source", default="127.0.0.1:5801", help="camera feeder host:port, or a saved-frames dir")
    ap.add_argument("--rate", type=float, default=5.0, help="most frames per second")
    ap.add_argument("--max-age", type=float, default=1.0, help="drop answers slower than this (s, wall)")
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    backend = make_backend(a.backend, a.url, env("RICEBOT_VISION_TOKEN"), timeout=a.max_age)
    if os.path.isdir(a.source):
        source = ReplaySource(a.source)
    else:
        host, port = a.source.rsplit(":", 1)
        source = SocketSource(host, int(port))
    dest_host, dest_port = a.dest.rsplit(":", 1)
    udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    def send(data):
        try:
            udp.sendto(data, (dest_host, int(dest_port)))
        except OSError as e:
            log.warning("could not send to %s: %s", a.dest, e)

    counts, trips, report = {"sent": 0, "stale": 0, "unavailable": 0}, [], time.monotonic() + 10
    log.info("backend %s, detections to %s", a.backend, a.dest)
    while not getattr(source, "done", False):
        start = time.monotonic()
        frame = source.next()
        if frame is None:
            time.sleep(0.05)
        else:
            counts[step(frame, backend, send, a.max_age)] += 1
            trips.append(time.monotonic() - start)
        if time.monotonic() >= report:
            trips.sort()
            log.info("%s; round trip median %.0f ms", counts, 1000 * trips[len(trips) // 2] if trips else 0)
            trips, report = [], time.monotonic() + 10
        time.sleep(max(0.0, 1.0 / a.rate - (time.monotonic() - start)))
    log.info("done: %s", counts)


if __name__ == "__main__":
    main()
