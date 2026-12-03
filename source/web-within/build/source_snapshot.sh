#!/bin/bash
# Copy the code that builds the app into a repository's source/ folder (used by deploy_app.sh).
# Usage: build/source_snapshot.sh DEST   (DEST = .../web-within/source)
set -euo pipefail
S="$1"; rm -rf "$S"; mkdir -p "$S/web-within/build" "$S/web-within/test" "$S/web-within/kit" "$S/milky-way/prep" "$S/milky-way/test" "$S/solar-system"
Z=/home/claude/zoom; G=/home/claude/galaxy; L=/home/claude/solar
cp -a $Z/src4 "$S/web-within/src"
cp $Z/build/*.py $Z/build/*.sh "$S/web-within/build/"; cp $Z/test/*.js "$S/web-within/test/"; cp $Z/kit/*.py "$S/web-within/kit/"
cp -a $G/src "$S/milky-way/src"; cp $G/prep/*.py "$S/milky-way/prep/"; cp $G/build.py $G/build_embed.py $G/physics.py $G/model.json $G/arms.json $G/docs/make_sources.py "$S/milky-way/"
cp $G/test/*.js "$S/milky-way/test/" 2>/dev/null || true
cp -a $L/src $L/prep $L/fetch $L/tools $L/test "$S/solar-system/"; cp $L/build.py $L/build_embed.py $L/moon_fit.py $L/usgs_mosaic_list.txt "$S/solar-system/"
find "$S" \( -name __pycache__ -o -name node_modules \) -prune -exec rm -rf {} + 2>/dev/null || true
find "$S" \( -name "*_backup*" -o -name "*_v1.*" -o -name "*_v1_*" -o -name "*.pyc" -o -name main.js -path "*milky-way/src*" \) -delete
cp $Z/build/repo_extra/README_source.md "$S/README.md"; cp -a $Z/build/repo_extra/datasets "$S/datasets"
mkdir -p "$S/constants"; cp /home/claude/constants/galactic.json "$S/constants/"                 # the one frame-constants file (D3)
cp $G/fit_halo.py $G/halo_fit.json "$S/milky-way/"
if grep -rnIiE "api[_-]?key|access[_-]?token|secret|passw|bearer |github_pat_|ghp_[A-Za-z0-9]{20}|BEGIN (RSA|OPENSSH) PRIVATE" "$S" | grep -v "datasets/" ; then echo "possible secret above: stopping"; exit 1; fi
echo "source snapshot: $(find "$S" -type f | wc -l) files, $(du -sh "$S" | cut -f1)"
