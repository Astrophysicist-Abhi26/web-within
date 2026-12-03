#!/bin/bash
# get_everything.sh - bring every public dataset and code repository of The Web Within into this folder (Cosmic_Web).
#
#   bash ~/Desktop/Cosmic_Web/scripts/get_everything.sh            download everything that is not here yet
#   bash ~/Desktop/Cosmic_Web/scripts/get_everything.sh --check    only list what is here and what is missing
#
# Safe to run again at any time: finished files are skipped, interrupted ones resume where they stopped.
# What it fetches is listed in scripts/datasets.tsv (destination, URL, mode); data/DATASETS.md says what each one is.
# About 9 GB the first time. A log is kept in scripts/logs/.
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT" || exit 1
LIST="$ROOT/scripts/datasets.tsv"
mkdir -p "$ROOT/scripts/logs"
LOG="$ROOT/scripts/logs/get_everything_$(date +%Y%m%d_%H%M%S).log"
export UA="Mozilla/5.0 (Macintosh; The Web Within data fetch; Cosmic_Web)"
CHECK=0; [ "${1:-}" = "--check" ] && CHECK=1

fsize() { if [ -f "$1" ]; then wc -c < "$1" | tr -d ' '; else echo 0; fi; }
export -f fsize

# ---------- 1. code from GitHub ----------
if [ $CHECK = 0 ]; then
  echo "== Code"
  if [ -d web-within/.git ]; then
    git -C web-within pull --ff-only 2>&1 | tail -1 | sed 's/^/   web-within: /'
  else
    git clone https://github.com/Astrophysicist-Abhi26/web-within.git web-within 2>&1 | tail -1 | sed 's/^/   web-within: /'
  fi
  if [ -d iisc-world/.git ]; then   # private repository: works when this Mac is signed in to GitHub
    git -C iisc-world pull --ff-only >/dev/null 2>&1 && echo "   iisc-world: up to date" || echo "   iisc-world: not updated (private repo; sign in to GitHub on this Mac to pull)"
  fi
  mkdir -p references/refs
  for r in CASL-IISc/LabWebsite MLLabIISc/mllabiisc arpith20/IISc_CASL; do
    d="references/refs/$(echo "$r" | tr '/' '_')"
    [ -d "$d/.git" ] && { echo "   have $d"; continue; }
    git clone --depth 1 "https://github.com/$r.git" "$d" >/dev/null 2>&1 && echo "   cloned $d" || echo "   could not clone $r"
  done
fi

# ---------- 2. data files ----------
# JPL Horizons answers a refused request with HTTP 200 and a text message, so its files must hold a $$SOE data block
horizons_ok() { case "$2" in *horizons.api*) grep -q '\$\$SOE' "$1" 2>/dev/null;; *) return 0;; esac; }
export -f horizons_ok
# one file in one stream, resumable; URL may list alternatives separated by |
get() {
  local dest="$1" urls="$2" url code rc resume try
  if [ -s "$dest" ]; then
    horizons_ok "$dest" "$urls" && { echo "have    $dest"; return 0; }
    mv -f "$dest" "$dest.err"; echo "redo    $dest (the file held a Horizons message, not data)"
  fi
  mkdir -p "$(dirname "$dest")"
  while read -r url; do
    [ -z "$url" ] && continue
    resume="-C -"; case "$url" in *ssd-api*|*horizons.api*|*wms.cgi*|*hips2fits*) resume="";; esac
    for try in 1 2 3 4 5; do
      [ -z "$resume" ] && rm -f "$dest.part"
      code=$(curl -L --fail -sS -A "$UA" --connect-timeout 30 --speed-limit 500 --speed-time 120 $resume -o "$dest.part" -w "%{http_code}" "$url" 2>>"$dest.err"); rc=$?
      if [ $rc -eq 33 ]; then rm -f "$dest.part"; resume=""; continue; fi   # server cannot resume: start again in one stream
      if { [ $rc -eq 0 ] || [ "$code" = "416" ]; } && ! horizons_ok "$dest.part" "$url"; then
        mv -f "$dest.part" "$dest.err"; echo "FAILED  $dest (Horizons: $(grep -v -e '^API' -e '^ *$' "$dest.err" | head -2 | tr -s ' ' | cut -c1-150))"; return 1
      fi
      if [ $rc -eq 0 ] || [ "$code" = "416" ]; then mv "$dest.part" "$dest"; rm -f "$dest.err"; printf "done    %-70s %6s\n" "$dest" "$(du -h "$dest" | cut -f1)"; return 0; fi
      case "$code" in 404|403|400) break;; esac          # this URL will not work; try the next one
      sleep $((try * 5))
    done
  done <<EOF
$(echo "$urls" | tr '|' '\n')
EOF
  rm -f "$dest.part"; echo "FAILED  $dest (http $code) - see $dest.err"; return 1
}
# one big file in 6 parallel byte ranges, each resumable
big() {
  local dest="$1" url="${2%%|*}" size n=6 chunk i s e want have ok=1 rcode
  [ -s "$dest" ] && { echo "have    $dest"; return 0; }
  mkdir -p "$(dirname "$dest")"
  size=$(curl -sIL -A "$UA" --connect-timeout 30 "$url" | tr -d '\r' | awk 'tolower($1)=="content-length:"{v=$2} END{print v+0}')
  # parallel byte ranges only when the server really serves them (HTTP 206); some (e.g. sci.esa.int) send the whole file
  rcode=$(curl -sL -A "$UA" --connect-timeout 30 -r 0-0 -o /dev/null -w "%{http_code}" "$url" 2>/dev/null)
  if [ "${size:-0}" -lt 50000000 ] || [ "$rcode" != "206" ]; then rm -f "$dest".p? "$dest".norange; get "$dest" "$2"; return $?; fi
  chunk=$(( (size + n - 1) / n ))
  for i in 0 1 2 3 4 5; do
    s=$(( i * chunk )); e=$(( s + chunk - 1 )); [ $e -ge $size ] && e=$(( size - 1 )); want=$(( e - s + 1 ))
    ( for try in 1 2 3 4 5 6 7 8; do
        have=$(fsize "$dest.p$i"); [ "$have" -eq "$want" ] && exit 0
        [ "$have" -gt "$want" ] && { rm -f "$dest.p$i"; touch "$dest.norange"; exit 1; }   # range ignored
        curl -L --fail -sS -A "$UA" --connect-timeout 30 --speed-limit 500 --speed-time 120 -r "$(( s + have ))-$e" "$url" >> "$dest.p$i" 2>/dev/null
        have=$(fsize "$dest.p$i"); [ "$have" -eq "$want" ] && exit 0
        sleep $(( try * 5 ))
      done; exit 1 ) &
  done
  wait
  for i in 0 1 2 3 4 5; do
    s=$(( i * chunk )); e=$(( s + chunk - 1 )); [ $e -ge $size ] && e=$(( size - 1 ))
    [ "$(fsize "$dest.p$i")" -eq $(( e - s + 1 )) ] || ok=0
  done
  if [ $ok = 1 ]; then cat "$dest.p0" "$dest.p1" "$dest.p2" "$dest.p3" "$dest.p4" "$dest.p5" > "$dest" && rm -f "$dest".p?
    printf "done    %-70s %6s\n" "$dest" "$(du -h "$dest" | cut -f1)"
  elif [ -f "$dest.norange" ]; then rm -f "$dest".p? "$dest.norange"; get "$dest" "$2"; return $?
  else echo "FAILED  $dest - run the script again to resume"; return 1; fi
}
fetch() { case "$3" in big) big "$1" "$2";; *) get "$1" "$2";; esac; }
export -f get big fetch

rows=$(grep -v '^#' "$LIST" | grep -c .)
if [ $CHECK = 1 ]; then
  have=0; miss=0
  while IFS="$(printf '\t')" read -r dest url mode note; do
    case "$dest" in '#'*|'') continue;; esac
    if [ -s "$dest" ] && horizons_ok "$dest" "$url"; then have=$((have + 1)); else miss=$((miss + 1)); echo "missing  $dest"; fi
  done < "$LIST"
  echo; echo "$have of $rows files are here, $miss missing."; exit 0
fi

avail=$(df -k "$ROOT" | awk 'NR==2{print int($4/1048576)}')
echo; echo "== Data: $rows files listed in scripts/datasets.tsv (about 9 GB the first time; $avail GB free here)"
[ "$avail" -lt 15 ] && echo "   Warning: less than 15 GB free on this disk."
echo "   You can leave this running. If it stops, run the same command again: it picks up where it left off."
( while sleep 60; do echo "   ... $(du -sh data papers 2>/dev/null | awk '{s=s" "$2" "$1} END{print s}') ($(date +%H:%M))"; done ) & ticker=$!
grep -v '^#' "$LIST" | grep . | awk -F'\t' '{print $1"\t"$2"\t"$3}' | tr '\t' '\n' | xargs -P 4 -n 3 bash -c 'fetch "$0" "$1" "$2"' 2>&1 | tee -a "$LOG"
kill $ticker 2>/dev/null

# ---------- 3. summary ----------
miss=0
while IFS="$(printf '\t')" read -r dest url mode note; do
  case "$dest" in '#'*|'') continue;; esac
  { [ -s "$dest" ] && horizons_ok "$dest" "$url"; } || { echo "still missing: $dest" | tee -a "$LOG"; miss=$((miss + 1)); }
done < "$LIST"
echo
if [ $miss -eq 0 ]; then
  date > "$ROOT/data/ALL_DOWNLOADED.txt"
  echo "ALL DONE. data/ now holds $(du -sh data | cut -f1). Log: $LOG"
else
  echo "$miss files still missing (a server may be down or a file may have moved). Run the command again later; the log is $LOG"
fi
