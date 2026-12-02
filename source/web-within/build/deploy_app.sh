#!/bin/bash
# Rebuild the standalone app from the page build and publish it on GitHub Pages:
#   https://astrophysicist-abhi26.github.io/web-within/   (repo Astrophysicist-Abhi26/web-within, branch main, root)
# Usage: build/deploy_app.sh "what changed"   (also refreshes source/: the build code, dataset list and reading list)
# Installed copies update themselves: the page is fetched network-first, and the service worker re-downloads only the
# data files whose content hash changed.
set -euo pipefail
# main is the live site: the science charter (rule 8) allows updating it only from work Abhishek has reviewed
[ "${APPROVED_BY_ABHISHEK:-}" = "yes" ] || { echo "deploying to main needs Abhishek's review: set APPROVED_BY_ABHISHEK=yes once he has approved"; exit 1; }
MSG="${1:-Update The Web Within}"
cd /home/claude/zoom
python3 build/build4.py
[ -f app_icons/icon-512.png ] || python3 build/appicon.py
BASE_URL=https://astrophysicist-abhi26.github.io/web-within/ python3 build/app5.py
cd /home/claude/web-within
find . -mindepth 1 -maxdepth 1 ! -name .git ! -name science -exec rm -rf {} +       # science/ (evidence, checks, registers) is kept
cp -a /home/claude/zoom/app/. .
/home/claude/zoom/build/source_snapshot.sh /home/claude/web-within/source
git add -A
if git diff --cached --quiet; then echo "nothing changed"; exit 0; fi
git commit -q -F - << EOF
$MSG

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01XGYNfZU7mub48wB69EAc8z
EOF
git -c push.negotiate=true push origin main 2>&1 | grep -v "push negotiation\|expected 'acknowledgments'" || true
echo "pushed; GitHub Pages redeploys in about a minute"
