"""The inference server (ADR 0011). Runs on the GPU machine.

    RICEBOT_VISION_TOKEN=... python3 -m ricebot_vision.server --host 0.0.0.0 --save ~/ricebot-frames

POST /v1/infer  body: ricebot_vision.wire frame      -> {seq, capture_t, model, infer_ms, dets}
GET  /v1/health                                      -> {model, saved, saved_bytes, store_full}
Both need `Authorization: Bearer <token>` when a token is set; it must be set beyond loopback.
"""
import argparse
import hmac
import json
import logging
import os
import random
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn

from . import wire
from .backends import Unavailable, make_backend
from .store import FrameStore

MAX_BODY = 8 * 1024 * 1024
log = logging.getLogger("ricebot_vision.server")


class Server(ThreadingMixIn, HTTPServer):
    daemon_threads = True

    def __init__(self, address, backend, token=None, store=None, delay_ms=0, drop=0.0):
        if not token and address[0] not in ("127.0.0.1", "localhost"):
            raise ValueError("refusing to listen on %r without RICEBOT_VISION_TOKEN" % address[0])
        HTTPServer.__init__(self, address, Handler)
        self.backend, self.token, self.store = backend, token, store
        self.delay_ms, self.drop = delay_ms, drop        # network emulation
        self.lock = threading.Lock()                      # one inference at a time (one GPU)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 30

    def log_message(self, fmt, *args):
        log.debug(fmt, *args)

    def _reply(self, code, obj, close=False):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        if close:
            self.send_header("Connection", "close")
            self.close_connection = True
        try:
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True          # the client gave up waiting

    def _authorised(self):
        want = self.server.token
        got = self.headers.get("Authorization", "")
        return not want or hmac.compare_digest(got.encode("utf-8"), ("Bearer " + want).encode("utf-8"))

    def do_GET(self):
        if not self._authorised():
            return self._reply(401, {"error": "bad token"}, close=True)
        if self.path != "/v1/health":
            return self._reply(404, {"error": "not found"})
        s = self.server.store
        self._reply(200, {"model": type(self.server.backend).__name__.lower(),
                          "saved": s.saved if s else 0, "saved_bytes": s.bytes if s else 0,
                          "store_full": bool(s and s.full)})

    def do_POST(self):
        # Rejections close the connection: the body has not been read.
        if not self._authorised():
            return self._reply(401, {"error": "bad token"}, close=True)
        if self.path != "/v1/infer":
            return self._reply(404, {"error": "not found"}, close=True)
        try:
            n = int(self.headers.get("Content-Length", ""))
        except ValueError:
            return self._reply(411, {"error": "need Content-Length"}, close=True)
        if not 0 < n <= MAX_BODY:
            return self._reply(413, {"error": "bad body size"}, close=True)
        try:
            frame = wire.decode(self.rfile.read(n))
        except ValueError as e:
            return self._reply(400, {"error": str(e)})
        if random.random() < self.server.drop:
            self.close_connection = True
            return
        time.sleep(self.server.delay_ms / 1000.0)
        t0 = time.time()
        try:
            with self.server.lock:
                result = self.server.backend.infer(frame)
        except Unavailable as e:
            return self._reply(503, {"error": str(e)})
        ms = (time.time() - t0) * 1000.0
        if self.server.store:
            try:
                if not self.server.store.save(frame, result):
                    log.warning("frame store is full: not saving")
            except OSError as e:
                log.error("could not save frame: %s", e)
        self._reply(200, {"seq": frame.seq, "capture_t": frame.capture_t, "model": result.model,
                          "infer_ms": round(ms, 2), "dets": result.dets})


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=9200)
    ap.add_argument("--backend", default="oracle", choices=["oracle"])
    ap.add_argument("--save", help="directory to keep received frames in, for training")
    ap.add_argument("--save-max-gb", type=float, default=20.0)
    ap.add_argument("--save-fraction", type=float, default=0.1,
                    help="chance that a received frame is kept, 0..1")
    ap.add_argument("--delay-ms", type=float, default=0.0, help="emulate network delay")
    ap.add_argument("--drop", type=float, default=0.0, help="emulate loss: fraction of requests dropped")
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    store = FrameStore(os.path.expanduser(a.save), int(a.save_max_gb * 1e9), a.save_fraction) if a.save else None
    srv = Server((a.host, a.port), make_backend(a.backend), os.environ.get("RICEBOT_VISION_TOKEN"),
                 store, a.delay_ms, a.drop)
    log.info("%s backend on %s:%d, saving to %s", a.backend, a.host, a.port, a.save or "nowhere")
    srv.serve_forever()


if __name__ == "__main__":
    main()
