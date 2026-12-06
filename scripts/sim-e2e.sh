#!/usr/bin/env bash
# End-to-end kitchen run, kept for existing habits: same as
#   scripts/sim.sh --timeout <timeout_s> [more sim.sh options]
# (default timeout 600 s). See scripts/sim.sh --help and docs/running-the-sim.md.
cd "$(dirname "$0")/.."
TIMEOUT="${1:-600}"; shift || true
exec scripts/sim.sh --timeout "$TIMEOUT" "$@"
