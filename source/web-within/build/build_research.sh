#!/bin/bash
# Build The Web Within from the workspace into the repository's research branch, WITHOUT publishing anything.
#   build/build_research.sh            builds the page and the app and copies them into /home/claude/web-within (research)
# Unlike deploy_app.sh it keeps science/ (the evidence, checks and registers), never touches main and never pushes;
# commit and push the research branch by hand after the checks have run.
set -euo pipefail
cd /home/claude/zoom
B=$(git -C /home/claude/web-within rev-parse --abbrev-ref HEAD)
[ "$B" = "research" ] || { echo "the repository is on '$B', not research: stopping"; exit 1; }
python3 /home/claude/galaxy/build.py && python3 /home/claude/galaxy/build_embed.py
python3 build/build4.py
[ -f app_icons/icon-512.png ] || python3 build/appicon.py
BASE_URL=https://astrophysicist-abhi26.github.io/web-within/ python3 build/app5.py
find /home/claude/web-within -mindepth 1 -maxdepth 1 ! -name .git ! -name .gitignore ! -name science ! -name source -exec rm -rf {} +
cp -a /home/claude/zoom/app/. /home/claude/web-within/
/home/claude/zoom/build/source_snapshot.sh /home/claude/web-within/source
echo "built into the research worktree; run the checks, then commit"
