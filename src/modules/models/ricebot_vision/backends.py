"""The inference interface (ADR 0011 §1)."""


class Unavailable(Exception):
    """The backend could not look at the frame. NOT the same as "saw nothing"."""


class Result(object):
    def __init__(self, dets, model, labels=None):
        self.dets = dets          # [{"cls", "conf", "box": [x0, y0, x1, y1]}]
        self.model = model
        self.labels = labels      # sim only: true boxes, kept as training labels


class Backend(object):
    def infer(self, frame):
        """wire.Frame -> Result, or raise Unavailable."""
        raise NotImplementedError


def make_backend(name, url=None, token=None, timeout=1.0, seed=1):
    if name == "oracle":
        from .oracle import Oracle
        return Oracle(seed=seed)
    if name == "remote":
        from .remote import Remote
        if not url:
            raise ValueError("the remote backend needs a URL")
        return Remote(url, token=token, timeout=timeout)
    raise ValueError("unknown backend %r" % name)
