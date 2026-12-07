import pytest
from pydantic import ValidationError

from ricebot_sim_remote.config import RunConfig


def test_defaults_map_to_sim_args():
    a = RunConfig().sim_args("20260101-000000-abcd")
    assert a[:2] == ["--variant", "single_level"] and "--no-camera" in a and "--release" in a
    assert a[a.index("--record") + 1] == "20260101-000000-abcd"


def test_options():
    a = RunConfig(rtf=10, lockstep_ms=100, camera=True, release=False, bag_topics=["/odom", "/sim/drive/pwm"]).sim_args("x")
    assert "--no-camera" not in a and "--release" not in a
    assert a[a.index("--bag-topics") + 1] == "/odom /sim/drive/pwm"


@pytest.mark.parametrize("bad", [
    {"variant": "x"}, {"rtf": -1}, {"rtf": 1000}, {"soc": 2}, {"timeout_s": 1},
    {"mission_file": "/a/../etc/passwd"}, {"mission_file": "a; rm -rf /"},
    {"bag_topics": ["/odom; reboot"]}, {"bag_topics": ["odom"]}, {"bag_topics": []},
    {"label": "$(whoami)"},
])
def test_rejects_injection_and_range(bad):
    with pytest.raises(ValidationError):
        RunConfig(**bad)
