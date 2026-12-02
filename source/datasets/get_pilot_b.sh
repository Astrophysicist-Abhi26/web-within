#!/bin/bash
# Pilot B downloads (decision D6, 3 Dec 2026; science/pilot_B/PREREGISTRATION.md). Run after get_everything.sh, which
# fetches the Globe at Night files listed in datasets.tsv. Safe to run again: finished files are skipped.
#   bash scripts/get_pilot_b.sh             TESS-W network files from Zenodo; VIIRS yearly tiles if an Earthdata token is saved
#   bash scripts/get_pilot_b.sh --monthly   also the VIIRS monthly tiles (several times larger)
# The total size is printed, and checked against the free disk space, before anything large is downloaded.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(dirname "$HERE")"; DATA="$ROOT/data/pilot_B"
PY="$(command -v python3 || true)"
[ -n "$PY" ] || { echo "python3 not found: install Python 3 and run again"; exit 1; }
mkdir -p "$DATA" "$HERE/logs"
LOG="$HERE/logs/get_pilot_b_$(date +%Y%m%d_%H%M%S).log"
{ "$PY" "$HERE/pilot_b_fetch.py" tessw "$DATA"; "$PY" "$HERE/pilot_b_fetch.py" viirs "$DATA" "$@"; } 2>&1 | tee "$LOG"
echo "log: $LOG"
