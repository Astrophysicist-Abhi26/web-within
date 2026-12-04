#!/bin/bash
# List the TESS-W monthly IDA files on the UCM NextCloud share (NOV-03). Reads the private address from ~/.ida_url,
# or from <Cosmic_Web>/.private/ida_url. Saves the file list in data/pilot_B/tess_ida/listing.tsv; downloads nothing.
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(dirname "$HERE")"
mkdir -p "$HERE/logs"
python3 "$HERE/pilot_b_fetch.py" ida "$ROOT/data/pilot_B" 2>&1 | tee "$HERE/logs/ida_list_$(date +%Y%m%d_%H%M%S).log"
