import os
import stat
import textwrap
from pathlib import Path

import pytest


@pytest.fixture
def fake_sim(tmp_path):
    """A stand-in for scripts/sim.sh: records its args, writes a candump + bag-less artifacts, exits per $FAKE_RC."""
    s = tmp_path / "sim.sh"
    s.write_text(textwrap.dedent("""\
        #!/usr/bin/env bash
        if [[ "$1" == stop ]]; then echo stopped >> "$(dirname "$0")/stop.log"; exit 0; fi
        echo "$@" > "$(dirname "$0")/args.txt"
        while (($#)); do [[ "$1" == --record ]] && NAME="$2"; shift; done
        trap 'echo "== cancelled"; exit 143' TERM
        echo "== Gazebo + plant"
        echo "  state → Cleaning (step 2/5)"
        [[ -n "$FAKE_SLEEP" ]] && { sleep "$FAKE_SLEEP" & wait; }
        echo "  MISSION COMPLETE in 12 s"
        echo "== result"
        echo "rice collected: 42"
        exit ${FAKE_RC:-0}
    """))
    s.chmod(s.stat().st_mode | stat.S_IEXEC)
    return s
