"""Inference on another machine (ADR 0011 §3): HTTP keep-alive, one request at a time."""
import ipaddress
import json
import socket
from http.client import HTTPConnection, HTTPException, HTTPSConnection
from urllib.parse import urlsplit

from . import wire
from .backends import Backend, Result, Unavailable


class Remote(Backend):
    def __init__(self, url, token=None, timeout=1.0):
        u = urlsplit(url)
        if u.scheme not in ("http", "https") or not u.hostname:
            raise ValueError("URL must be http(s)://host[:port], got %r" % url)
        self.https, self.host = u.scheme == "https", u.hostname
        self.port = u.port or (443 if self.https else 80)
        self.token, self.timeout = token, timeout
        self.conn = None

    def _connect(self):
        if not self.https:
            # Plain HTTP carries camera images and the token: only on private networks.
            for info in socket.getaddrinfo(self.host, self.port):
                if ipaddress.ip_address(info[4][0].split("%")[0]).is_global:
                    raise Unavailable("refusing plain http to a public address: use https")
        cls = HTTPSConnection if self.https else HTTPConnection
        return cls(self.host, self.port, timeout=self.timeout)

    def infer(self, frame):
        headers = {"Content-Type": wire.CONTENT_TYPE}
        if self.token:
            headers["Authorization"] = "Bearer " + self.token
        try:
            if self.conn is None:
                self.conn = self._connect()
            self.conn.request("POST", "/v1/infer", body=wire.encode(frame), headers=headers)
            resp = self.conn.getresponse()
            body = resp.read()
            if resp.status != 200:
                raise Unavailable("server said %d %s" % (resp.status, resp.reason))
            r = json.loads(body.decode("utf-8"))
            if r["seq"] != frame.seq:
                raise Unavailable("reply for the wrong frame")
            return Result(r["dets"], r["model"])
        except Unavailable:
            self.close()
            raise
        except (OSError, HTTPException, ValueError, KeyError, TypeError) as e:
            self.close()
            raise Unavailable("%s: %s" % (type(e).__name__, e))

    def close(self):
        if self.conn is not None:
            self.conn.close()
            self.conn = None
