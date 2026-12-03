#!/bin/bash
# Pilot B downloads (decision D6, 3 Dec 2026; science/pilot_B/PREREGISTRATION.md). Run after get_everything.sh, which
# fetches the Globe at Night files listed in datasets.tsv. Safe to run again: finished files are skipped.
# Run it from any folder, in Terminal:
#   bash ~/Desktop/Cosmic_Web/scripts/get_pilot_b.sh             TESS-W files from Zenodo; VIIRS yearly tiles
#   bash ~/Desktop/Cosmic_Web/scripts/get_pilot_b.sh --monthly   also the VIIRS monthly tiles (several times larger)
# The first time, it asks for your NASA Earthdata token (hidden while you paste) and keeps it in ~/.earthdata_token,
# readable only by you. The space needed is printed, and checked against the free disk space, before anything large.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(dirname "$HERE")"; DATA="$ROOT/data/pilot_B"
PY="$(command -v python3 || true)"
[ -n "$PY" ] || { echo "python3 not found: install Python 3 and run again"; exit 1; }
mkdir -p "$DATA" "$HERE/logs"

TOKFILE="$HOME/.earthdata_token"
if [ "${1:-}" = "--new-token" ]; then shift; mv -f "$TOKFILE" "$TOKFILE.old" 2>/dev/null; fi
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
LOG="$HERE/logs/get_pilot_b_$(date +%Y%m%d_%H%M%S).log"
{ "$PY" "$HERE/pilot_b_fetch.py" tessw "$DATA"; "$PY" "$HERE/pilot_b_fetch.py" viirs "$DATA" "$@"; } 2>&1 | tee "$LOG"
echo "log: $LOG"
