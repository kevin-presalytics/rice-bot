"""Keep frames for training: <root>/<YYYYMMDD>/<ms>_<seq>.jpg + .json.

Stops saving at the size cap rather than deleting old data.
"""
import json
import os
import threading
import time


class FrameStore(object):
    def __init__(self, root, max_bytes):
        self.root, self.max_bytes = root, max_bytes
        os.makedirs(root, exist_ok=True)
        self.bytes = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(root) for f in fs)
        self.saved = 0
        self.lock = threading.Lock()

    @property
    def full(self):
        return self.bytes >= self.max_bytes

    def save(self, frame, result):
        meta = json.dumps({
            "seq": frame.seq, "capture_t": frame.capture_t, "w": frame.w, "h": frame.h,
            "hints": frame.hints, "model": result.model, "dets": result.dets, "labels": result.labels,
        }).encode("utf-8")
        with self.lock:
            if self.full:
                return False
            now = time.time()
            day = os.path.join(self.root, time.strftime("%Y%m%d", time.localtime(now)))
            os.makedirs(day, exist_ok=True)
            stem = os.path.join(day, "%013d_%06d" % (int(now * 1000), frame.seq))
            for suffix, data in ((".jpg", frame.jpeg), (".json", meta)):
                with open(stem + suffix, "wb") as f:
                    f.write(data)
                self.bytes += len(data)
            self.saved += 1
        return True
