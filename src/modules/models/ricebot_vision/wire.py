"""One frame on the wire: 4-byte big-endian header length, JSON header, JPEG bytes.

Used both from the camera feeder to the edge detector and from the edge to the inference server.
Header keys: seq, capture_t (the image's stamp, seconds), w, h, and optionally hints (sim only).
"""
import json
import struct

CONTENT_TYPE = "application/x-ricebot-frame"


class Frame(object):
    def __init__(self, seq, capture_t, w, h, jpeg, hints=None):
        self.seq, self.capture_t, self.w, self.h = seq, capture_t, w, h
        self.jpeg, self.hints = jpeg, hints


def encode(frame):
    head = {"seq": frame.seq, "capture_t": frame.capture_t, "w": frame.w, "h": frame.h}
    if frame.hints is not None:
        head["hints"] = frame.hints
    h = json.dumps(head).encode("utf-8")
    return struct.pack(">I", len(h)) + h + frame.jpeg


def decode(data):
    """Raises ValueError on anything that is not a frame."""
    if len(data) < 4:
        raise ValueError("short frame")
    n = struct.unpack(">I", data[:4])[0]
    if n > len(data) - 4:
        raise ValueError("header longer than the body")
    try:
        head = json.loads(data[4:4 + n].decode("utf-8"))
        return Frame(int(head["seq"]), float(head["capture_t"]), int(head["w"]), int(head["h"]),
                     data[4 + n:], head.get("hints"))
    except (KeyError, TypeError, UnicodeDecodeError) as e:
        raise ValueError("bad header: %r" % e)
