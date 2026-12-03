#!/bin/bash
# Pilot B downloads (decision D6, 3 Dec 2026; science/pilot_B/PREREGISTRATION.md). Run after get_everything.sh, which
# fetches the Globe at Night files listed in datasets.tsv. Safe to run again: finished files are skipped.
# Run it from any folder, in Terminal:
#   bash ~/Desktop/Cosmic_Web/scripts/get_pilot_b.sh          TESS-W files from Zenodo, then the VIIRS yearly tiles
#   bash ~/Desktop/Cosmic_Web/scripts/get_pilot_b.sh viirs    only the VIIRS tiles
#   bash ~/Desktop/Cosmic_Web/scripts/get_pilot_b.sh --new-token   replace a saved token that has expired
# VIIRS: the tiles within 300 km of the 211 stations, 2016-2025 (about 90 GB to transfer, a few GB kept), are each
# downloaded, trimmed to science/pilot_B/VIIRS_PLAN.md's zones, read back and compared, then deleted. It runs with three
# tiles at a time and keeps the Mac awake (keep it plugged in, lid open); stop it with Ctrl-C and run it again to go on.
# At the end pilot_b_manifest.sh records the SHA-256 of every file.
# The first time, it asks for your NASA Earthdata token (hidden while you paste) and keeps it in ~/.earthdata_token,
# readable only by you.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(dirname "$HERE")"; DATA="$ROOT/data/pilot_B"
PY="$(command -v python3 || true)"
[ -n "$PY" ] || { echo "python3 not found: install Python 3 and run again"; exit 1; }
mkdir -p "$DATA" "$HERE/logs"

ONLY=""
TOKFILE="$HOME/.earthdata_token"
for a in "$@"; do
  case "$a" in
    viirs) ONLY=viirs ;;
    --new-token) mv -f "$TOKFILE" "$TOKFILE.old" 2>/dev/null ;;
  esac
done
if [ -z "${EARTHDATA_TOKEN:-}" ] && [ ! -s "$TOKFILE" ] && [ -t 0 ]; then
  echo "NASA Earthdata token (for the VIIRS night-light tiles):"
  echo "  open https://urs.earthdata.nasa.gov/profile, tab Generate Token, and press the copy icon beside SHOW TOKEN."
  printf "  Paste it here and press Return (nothing shows while you paste; press Return alone to skip VIIRS for now): "
  IFS= read -r -s TOKEN; echo
  TOKEN="$(printf '%s' "$TOKEN" | tr -d '[:space:]')"
  if [ -n "$TOKEN" ]; then
    ( umask 077; printf '%s\n' "$TOKEN" > "$TOKFILE" ); chmod 600 "$TOKFILE"
    echo "  saved in ~/.earthdata_token (readable only by you); it expires after 60 days, then run this script with --new-token"
  fi
  unset TOKEN
fi

# the VIIRS trim needs numpy and h5py: the first Python found that has both (set PILOTB_PYTHON to choose one)
OKPY='import sys, numpy, h5py; sys.exit(0 if sys.version_info >= (3, 8) and tuple(int(x) for x in numpy.__version__.split(".")[:2]) >= (1, 17) else 1)'
PYV=""
for p in "${PILOTB_PYTHON:-}" "$PY" "$HOME"/miniforge3/envs/*/bin/python3 "$HOME"/miniforge3/bin/python3 \
         "$HOME"/mambaforge/envs/*/bin/python3 "$HOME"/miniconda3/envs/*/bin/python3 "$HOME"/miniconda3/bin/python3 \
         "$HOME"/anaconda3/envs/*/bin/python3 "$HOME"/anaconda3/bin/python3 /opt/homebrew/bin/python3 /usr/local/bin/python3; do
  [ -n "$p" ] && [ -x "$p" ] && "$p" -c "$OKPY" >/dev/null 2>&1 && { PYV="$p"; break; }
done

# keep the Mac awake while this script runs (macOS); the lid must stay open on battery
command -v caffeinate >/dev/null 2>&1 && { caffeinate -i -w $$ & }

LOG="$HERE/logs/get_pilot_b_$(date +%Y%m%d_%H%M%S).log"
{
  [ "$ONLY" = viirs ] || "$PY" "$HERE/pilot_b_fetch.py" tessw "$DATA"
  if [ -n "$PYV" ]; then
    "$PYV" "$HERE/pilot_b_fetch.py" viirs "$DATA"
  else
    echo "VIIRS skipped: no Python with numpy (1.17 or later) and h5py was found. Set PILOTB_PYTHON to one and run again."
  fi
  echo "checksums of everything in data/pilot_B (pilot_b_manifest.sh) ..."
  bash "$HERE/pilot_b_manifest.sh"
} 2>&1 | tee "$LOG"
echo "log: $LOG"
