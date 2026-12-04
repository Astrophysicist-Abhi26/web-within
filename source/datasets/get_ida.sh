#!/bin/bash
# Download the TESS-W monthly IDA files pilot B needs (NOV-03): the pre-registered stations, August 2020 to December 2025,
# from the UCM share whose private address is in Cosmic_Web/.private/ida_url (never printed). One file at a time; each is
# checked against the listed size, its SHA-256 recorded in data/pilot_B/tess_ida/index.tsv, then gzipped. About 7 GB to
# transfer, under 2 GB kept. Safe to stop (Ctrl-C) and run again. Run get_ida_list.sh first (done on 4 Dec).
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(dirname "$HERE")"
mkdir -p "$HERE/logs"
command -v caffeinate >/dev/null 2>&1 && { caffeinate -i -w $$ & }
python3 "$HERE/pilot_b_fetch.py" ida-get "$ROOT/data/pilot_B" 2>&1 | tee "$HERE/logs/ida_get_$(date +%Y%m%d_%H%M%S).log"
