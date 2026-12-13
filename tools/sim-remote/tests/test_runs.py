import time

import pytest

from ricebot_sim_remote.config import RunConfig
from ricebot_sim_remote.runs import RunManager


def wait(m, rid, states, t=20):
    end = time.time() + t
    while time.time() < end:
        s = m.describe(rid)
        if s["status"] in states:
            return s
        time.sleep(0.1)
    raise AssertionError(m.describe(rid))


def test_success_and_results(tmp_path, fake_sim, monkeypatch):
    m = RunManager(tmp_path / "art", fake_sim, tmp_path)
    r = m.submit(RunConfig(label="smoke"))
    s = wait(m, r["id"], {"succeeded", "failed", "error"})
    assert s["status"] == "succeeded" and s["exit_code"] == 0 and s["label"] == "smoke"
    assert "rice collected: 42" in m.result_section(r["id"])
    assert "--record " + r["id"] in (tmp_path / "args.txt").read_text()


def test_failure_and_timeout(tmp_path, fake_sim, monkeypatch):
    monkeypatch.setenv("FAKE_RC", "1")
    m = RunManager(tmp_path / "art", fake_sim, tmp_path)
    assert wait(m, m.submit(RunConfig())["id"], {"failed", "succeeded"})["status"] == "failed"
    monkeypatch.setenv("FAKE_RC", "2")
    assert wait(m, m.submit(RunConfig())["id"], {"error", "failed"})["status"] == "error"


def test_queue_is_serial_and_cancel(tmp_path, fake_sim, monkeypatch):
    monkeypatch.setenv("FAKE_SLEEP", "30")
    m = RunManager(tmp_path / "art", fake_sim, tmp_path)
    a, b = m.submit(RunConfig())["id"], m.submit(RunConfig())["id"]
    wait(m, a, {"running"})
    assert m.describe(b)["status"] == "queued" and m.describe(b)["queue_position"] == 1
    assert m.cancel(b)["status"] == "cancelled"
    m.cancel(a)
    assert wait(m, a, {"cancelled", "succeeded"})["status"] == "cancelled"
    assert (tmp_path / "stop.log").exists()      # cancel finishes with `sim.sh stop`


def test_run_id_validation(tmp_path, fake_sim):
    m = RunManager(tmp_path / "art", fake_sim, tmp_path)
    for bad in ("../etc", "x", "20260101-000000-zzzz"):
        with pytest.raises(KeyError):
            m.run_dir(bad)


def test_restart_marks_orphans(tmp_path, fake_sim):
    m = RunManager(tmp_path / "art", fake_sim, tmp_path)
    rid = "20260101-000000-abcd"
    (tmp_path / "art" / rid).mkdir()
    m._save(rid, id=rid, status="running")
    m2 = RunManager(tmp_path / "art", fake_sim, tmp_path)
    assert m2.describe(rid)["status"] == "error"


def test_queued_runs_survive_a_restart(tmp_path, fake_sim):
    art = tmp_path / "art"
    art.mkdir()
    rid = "20260101-000000-abcd"
    (art / rid).mkdir()
    (art / rid / "meta.json").write_text(
        '{"id": "%s", "status": "queued", "submitted": 1, "args": ["--record", "%s"], "config": {"timeout_s": 60}}'
        % (rid, rid))
    m = RunManager(art, fake_sim, tmp_path)
    assert wait(m, rid, {"succeeded", "failed", "error"})["status"] == "succeeded"
