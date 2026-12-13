import shutil
import stat
import subprocess
import time

import pytest
from pydantic import ValidationError

from ricebot_sim_remote.config import RunConfig
from ricebot_sim_remote.runs import RunManager


def git(cwd, *a):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=cwd, check=True,
                          capture_output=True, text=True).stdout.strip()


def exe(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("#!/usr/bin/env bash\n" + text)
    path.chmod(path.stat().st_mode | stat.S_IEXEC)


@pytest.fixture
def setup(tmp_path):
    """A repo cloned from an `origin` that has a branch the clone has never checked out, and a fake docker."""
    origin = tmp_path / "origin"
    origin.mkdir()
    git(origin, "init", "-q", "-b", "main")
    exe(origin / "scripts" / "sim.sh", 'echo "main code"\n')
    (origin / "src").mkdir()
    (origin / "src" / "a.rs").write_text("a")
    (origin / ".gitignore").write_text(".env\nrun/\n")
    git(origin, "add", "-A")
    git(origin, "commit", "-qm", "main")
    repo = tmp_path / "repo"
    git(tmp_path, "clone", "-q", str(origin), str(repo))
    git(origin, "switch", "-qc", "feature/x")
    exe(origin / "scripts" / "sim.sh", 'echo "feature code in $COMPOSE_PROJECT_NAME"; cat .env\n')
    git(origin, "commit", "-qam", "feature")
    (repo / ".env").write_text("ROS_BASE=ros:jazzy\nRICEBOT_SIM_TOKEN=secret\n")
    docker = tmp_path / "docker"
    exe(docker, f'echo "$COMPOSE_PROJECT_NAME $*" >> {tmp_path}/docker.log\n'
                '[[ $2 == logs ]] && printf "\\033[1m\\033[92m     Running\\033[0m /target/release/%s\\n" $3\n[[ $2 == ps ]] && echo id\nexit 0\n')
    m = RunManager(repo / "run" / "artifacts", repo / "scripts" / "sim.sh", repo, docker=str(docker))
    return tmp_path, origin, repo, m


def finish(m, cfg):
    rid = m.submit(cfg)["id"]
    end = time.time() + 30
    while time.time() < end:
        s = m.describe(rid)
        if s["status"] not in ("queued", "running"):
            return s, "\n".join(m.log_tail(rid, 200))
        time.sleep(0.1)
    raise AssertionError(m.describe(rid))


def test_runs_the_pushed_branch_without_touching_the_checkout(setup):
    tmp, origin, repo, m = setup
    before = git(repo, "rev-parse", "HEAD")
    s, log = finish(m, RunConfig(ref="feature/x"))
    assert s["status"] == "succeeded", log
    assert s["commit"] == git(origin, "rev-parse", "feature/x") and "feature code in ricebot-ref" in log
    assert "ROS_BASE=ros:jazzy" in log and "secret" not in log          # only the settings the sim needs
    assert git(repo, "rev-parse", "HEAD") == before and not git(repo, "status", "--porcelain")
    calls = (tmp / "docker.log").read_text()
    assert "ricebot compose stop" in calls and "ricebot-ref compose up -d --force-recreate" in calls
    assert "compose build" not in calls

    exe(origin / "scripts" / "sim.sh", 'echo "second push"\n')          # the next push is picked up
    (origin / "compose.yaml").write_text("changed")                      # and new image inputs are built
    git(origin, "add", "-A")
    git(origin, "commit", "-qm", "again")
    s, log = finish(m, RunConfig(ref="feature/x"))
    assert "second push" in log and "ricebot-ref compose build" in (tmp / "docker.log").read_text()


def test_unpushed_branch_is_refused_at_submit(setup):
    with pytest.raises(ValueError, match="push it first"):
        setup[3].submit(RunConfig(ref="never-pushed"))
    assert setup[3].list() == []


def test_a_queued_run_tests_the_commit_that_was_pushed_when_it_was_submitted(setup, monkeypatch):
    tmp, origin, repo, m = setup
    exe(repo / "scripts" / "sim.sh", "sleep 2\n")
    git(origin, "switch", "-q", "feature/x")
    first = m.submit(RunConfig())["id"]                     # keeps the queue busy
    queued = m.submit(RunConfig(ref="feature/x"))["id"]
    pushed = git(origin, "rev-parse", "feature/x")
    exe(origin / "scripts" / "sim.sh", 'echo "later push"\n')
    git(origin, "commit", "-qam", "later")
    assert [r["id"] for r in m.queue()["queued"]][-1] == queued
    end = time.time() + 30
    while m.split_finished([first, queued])[1] and time.time() < end:
        time.sleep(0.1)
    log = "\n".join(m.log_tail(queued, 200))
    assert m.describe(queued)["commit"] == pushed and "feature code" in log and "later push" not in log


@pytest.mark.parametrize("bad", ["-x", "a..b", "a b", "a;rm", "x/", "--upload-pack=evil"])
def test_rejects_bad_refs(bad):
    with pytest.raises(ValidationError):
        RunConfig(ref=bad)


def test_auto_and_vision_options():
    a = RunConfig(auto=True, vision="remote").sim_args("x")
    assert "--auto" in a and "--no-camera" not in a and a[a.index("--vision-url") + 1].endswith(":9200")
    with pytest.raises(ValidationError):
        RunConfig(vision="remote")


@pytest.mark.parametrize("crashes, status", [(1, "succeeded"), (2, "error")])
def test_a_node_that_crashes_while_building_is_started_once_more(setup, crashes, status):
    tmp, origin, repo, m = setup
    exe(tmp / "docker", f"""cd {tmp}
if [[ $2 == up && $4 == power-node ]]; then echo x >> retries; fi
started=$(cat retries 2>/dev/null | wc -l)
if [[ $2 == logs ]]; then
  [[ $3 == power-node && $started -lt {crashes} ]] || printf '\\033[1m\\033[92m     Running\\033[0m `/home/dev/target/release/%s`\\n' $3
fi
[[ $2 == ps ]] && ! [[ $6 == power-node && $started -lt {crashes} ]] && echo id
exit 0
""")
    s, log = finish(m, RunConfig())
    assert s["status"] == status, log
