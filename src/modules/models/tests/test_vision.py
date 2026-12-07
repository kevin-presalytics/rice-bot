import json
import random
import shutil
import tempfile
import threading
import time
import unittest

from ricebot_vision import edge, wire
from ricebot_vision.backends import Unavailable
from ricebot_vision.oracle import Oracle, true_boxes
from ricebot_vision.remote import Remote
from ricebot_vision.server import Server
from ricebot_vision.sources import FrameServer, ReplaySource, SocketSource
from ricebot_vision.store import FrameStore

# Single-level camera (robot_single_level.yaml); one rice patch 0.3 m ahead, one bowl behind.
HINTS = {
    "camera": {"x": 0.034, "z": 0.058, "pitch": 0.1745, "hfov": 2.0944, "width": 1280, "height": 720},
    "robot": [0.0, 0.0, 0.0],
    "objects": [{"id": "behind", "class": "dog_bowl", "shape": "circle", "x": -1.0, "y": 0.0, "r": 0.09, "h": 0.06}],
    "patches": [{"id": "p0", "grains": [[0.30, -0.02], [0.33, 0.02]]}],
}


def frame(seq=1, hints=HINTS):
    return wire.Frame(seq, 12.5, 1280, 720, b"\xff\xd8not-really-a-jpeg", hints)


class Wire(unittest.TestCase):
    def test_round_trip_and_garbage(self):
        f = wire.decode(wire.encode(frame()))
        self.assertEqual((f.seq, f.capture_t, f.jpeg, f.hints), (1, 12.5, frame().jpeg, HINTS))
        for bad in (b"", b"\x00\x00\xff\xff{}", b"\x00\x00\x00\x02{}"):
            self.assertRaises(ValueError, wire.decode, bad)


class OracleTest(unittest.TestCase):
    def test_sees_what_is_in_view_only(self):
        labels = true_boxes(HINTS)
        self.assertEqual([t["id"] for t in labels], ["p0"])
        x0, _, x1, _ = labels[0]["box"]
        self.assertLess(x0, 640)
        self.assertGreater(x1, 640)

    def test_no_hints_is_unavailable_not_empty(self):
        self.assertRaises(Unavailable, Oracle().infer, frame(hints=None))


class EdgeTest(unittest.TestCase):
    def test_failure_and_stale_send_nothing(self):
        sent = []
        self.assertEqual(edge.step(frame(hints=None), Oracle(), sent.append, 1.0), "unavailable")
        ticks = iter([0.0, 5.0])
        self.assertEqual(edge.step(frame(), Oracle(), sent.append, 1.0, lambda: next(ticks)), "stale")
        self.assertEqual(sent, [])
        self.assertEqual(edge.step(frame(), Oracle(), sent.append, 1.0), "sent")
        packet = json.loads(sent[0].decode())
        self.assertEqual((packet["v"], packet["t"], packet["model"]), (1, 12.5, "oracle"))


class RemoteTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.store = FrameStore(self.dir, 10 ** 6)
        self.srv = Server(("127.0.0.1", 0), Oracle(), token="secret", store=self.store)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.url = "http://127.0.0.1:%d" % self.srv.server_address[1]

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        shutil.rmtree(self.dir)

    def test_infers_and_saves_frames_with_labels(self):
        r = Remote(self.url, token="secret")
        for seq in (1, 2):                      # same connection reused
            f = frame(seq)
            f.jpeg += b"%d" % seq               # exact repeats are not kept
            self.assertEqual(r.infer(f).model, "oracle")
        r.close()
        replay = ReplaySource(self.dir)
        self.assertEqual(len(replay.stems), 2)
        self.assertEqual(replay.next().jpeg, frame().jpeg + b"1")
        with open(replay.stems[0] + ".json") as f:
            self.assertEqual(json.load(f)["labels"][0]["cls"], "rice_patch")

    def test_wrong_token_and_dead_server_are_unavailable(self):
        self.assertRaises(Unavailable, Remote(self.url, token="nope").infer, frame())
        self.assertRaises(Unavailable, Remote("http://127.0.0.1:1", timeout=0.2).infer, frame())
        self.assertEqual(self.store.saved, 0)

    def test_slow_server_times_out(self):
        self.srv.delay_ms = 500
        self.assertRaises(Unavailable, Remote(self.url, token="secret", timeout=0.1).infer, frame())
        time.sleep(0.6)

    def test_full_store_still_answers(self):
        self.store.max_bytes = 0
        self.assertEqual(Remote(self.url, token="secret").infer(frame()).model, "oracle")
        self.assertEqual(self.store.saved, 0)


class SamplingTest(unittest.TestCase):
    def test_keeps_a_random_share_and_no_repeats(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root)
        store = FrameStore(root, 10 ** 7, keep=0.1, rng=random.Random(1))
        result = Oracle().infer(frame())
        for i in range(1000):
            f = frame(i)
            f.jpeg += b"%d" % i
            store.save(f, result)
        self.assertTrue(60 < store.saved < 140, store.saved)
        store.keep, before = 1.0, store.saved
        store.save(frame(), result)
        store.save(frame(), result)
        self.assertEqual(store.saved, before + 1)


class Safety(unittest.TestCase):
    def test_no_lan_listening_without_a_token(self):
        self.assertRaises(ValueError, Server, ("0.0.0.0", 0), Oracle())

    def test_no_plain_http_to_public_addresses(self):
        self.assertRaises(Unavailable, Remote("http://8.8.8.8:80").infer, frame())


class SocketTest(unittest.TestCase):
    def test_each_frame_is_delivered_once(self):
        server = FrameServer(port=0)
        src = SocketSource(port=server.port)
        self.assertIsNone(src.next())
        server.publish(frame(7))
        self.assertEqual(src.next().seq, 7)
        self.assertIsNone(src.next())


if __name__ == "__main__":
    unittest.main()
