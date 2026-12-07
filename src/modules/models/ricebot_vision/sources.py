"""Frame sources (ADR 0011 §1). `next()` returns a new wire.Frame, or None if there is none yet.

The socket pair carries frames from the sim's camera feeder (a ROS node) to the edge detector, which
has no ROS. The edge asks; the feeder answers with its newest frame, so nothing queues up.
"""
import glob
import json
import os
import socket
import struct
import threading

from . import wire

MAX_FRAME = 8 * 1024 * 1024


def _read(sock, n):
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("closed")
        buf.extend(chunk)
    return bytes(buf)


class FrameServer(object):
    def __init__(self, port=5801, host="127.0.0.1"):
        self.sock = socket.socket()
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind((host, port))
        self.sock.listen(1)
        self.port = self.sock.getsockname()[1]
        self.latest = None
        threading.Thread(target=self._serve, daemon=True).start()

    def publish(self, frame):
        self.latest = frame

    def _serve(self):
        while True:
            conn, _ = self.sock.accept()
            threading.Thread(target=self._client, args=(conn,), daemon=True).start()

    def _client(self, conn):
        sent = None
        try:
            while True:
                _read(conn, 1)
                f = self.latest
                data = b""
                if f is not None and f.seq != sent:
                    sent, data = f.seq, wire.encode(f)
                conn.sendall(struct.pack(">I", len(data)) + data)
        except OSError:
            conn.close()


class SocketSource(object):
    def __init__(self, host="127.0.0.1", port=5801):
        self.addr, self.sock = (host, port), None

    def next(self):
        try:
            if self.sock is None:
                self.sock = socket.create_connection(self.addr, timeout=2.0)
            self.sock.sendall(b"n")
            n = struct.unpack(">I", _read(self.sock, 4))[0]
            if n > MAX_FRAME:
                raise ValueError("frame too large")
            return wire.decode(_read(self.sock, n)) if n else None
        except (OSError, ValueError):
            if self.sock is not None:
                self.sock.close()
                self.sock = None
            return None


class ReplaySource(object):
    """Frames saved by the server (store.py), in order."""

    def __init__(self, root):
        self.stems = sorted(p[:-5] for p in glob.glob(os.path.join(root, "**", "*.json"), recursive=True))
        self.i = 0

    @property
    def done(self):
        return self.i >= len(self.stems)

    def next(self):
        if self.done:
            return None
        stem, self.i = self.stems[self.i], self.i + 1
        with open(stem + ".json") as f:
            m = json.load(f)
        with open(stem + ".jpg", "rb") as f:
            return wire.Frame(m["seq"], m["capture_t"], m["w"], m["h"], f.read(), m.get("hints"))
