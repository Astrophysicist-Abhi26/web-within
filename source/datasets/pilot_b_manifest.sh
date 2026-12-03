#!/bin/bash
# Pilot B, week 1 (pre-registration section 7, step 1): checksums of every downloaded file, the Zenodo md5 check of the
# TESS-W monthly files, and the station list the VIIRS download needs. Run it from any folder:
#   bash ~/Desktop/Cosmic_Web/scripts/pilot_b_manifest.sh
# Writes, in data/pilot_B:
#   SHA256SUMS.txt                      SHA-256 of every file as stored (the TESS-W files are kept gzipped; the VIIRS
#                                       tiles as trimmed, their sources' SHA-256 being in viirs/index.csv)
#   tess_w/md5_uncompressed.tsv         md5 of each decompressed TESS-W file against the md5 Zenodo publishes
#   stations.csv                        one row per photometer position; a move of more than 1 km starts a new station
#   stations_without_coordinates.csv    names that never carry coordinates in the Zenodo files
# Reads the compressed files as streams; nothing is unpacked on disk. Takes about a minute.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(dirname "$HERE")"; P="$ROOT/data/pilot_B"
[ -d "$P/tess_w" ] || { echo "no $P/tess_w: run get_pilot_b.sh first"; exit 1; }
W="$(mktemp -d)"; mkdir -p "$W/c" "$W/n"; export W
md5of() { if command -v md5sum >/dev/null 2>&1; then md5sum | cut -d' ' -f1; else md5 -q; fi; }
sha() { if command -v sha256sum >/dev/null 2>&1; then sha256sum "$@"; else shasum -a 256 "$@"; fi; }
one() {   # per file: md5 of the decompressed stream; reading counts per name; every (name, latitude, longitude) seen
  b="$(basename "$1")"
  printf '%s\t%s\n' "${b%.gz}" "$(gzip -dc "$1" | md5of)" > "$W/m_$b.tsv"
  gzip -dc "$1" | awk -F, -v f="$b" 'NR>1 {c[$1]++} END {for (k in c) print k "\t" c[k] "\t" f}' > "$W/n/$b.tsv"
  if gzip -dc "$1" | head -1 | grep -q latitude; then
    gzip -dc "$1" | awk -F, -v f="$b" 'NR==1 {for (i = 1; i <= NF; i++) h[$i] = i; next}
      !s[$h["name"] FS $h["latitude"] FS $h["longitude"]]++ {print $h["name"] "\t" $h["latitude"] "\t" $h["longitude"] "\t" substr($h["tstamp"], 1, 10) "\t" f "\t" NF}' > "$W/c/$b.tsv"
  fi
}
export -f md5of one
cd "$P" || exit 1
ls tess_w/*.csv.gz | xargs -P 4 -I{} bash -c 'one "$1"' _ {}
cat "$W"/m_*.tsv > "$W/md5.tsv"; cat "$W"/c/*.tsv > "$W/coords.tsv" 2>/dev/null; cat "$W"/n/*.tsv > "$W/names.tsv"
find tess_w globe_at_night viirs -type f ! -name .DS_Store ! -name md5_uncompressed.tsv ! -name '*.part' ! -path 'viirs/_*' 2>/dev/null \
  | sort | while IFS= read -r f; do sha "$f"; done > "$W/sha256.txt"
python3 "$HERE/pilot_b_stations.py" "$P" "$W"
rm -rf "$W"
