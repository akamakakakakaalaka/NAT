#!/bin/sh
# Download and extract every GSF set listed in sources.tsv into $1 (default ./gsf).
set -e
dest=${1:-gsf}; root=$(dirname "$0")/..
mkdir -p "$dest"
tail -n +2 "$root/sources.tsv" | while IFS='	' read -r game arc code n cov; do
  case "$arc" in *.7z) ;; *) continue ;; esac   # rows ripped locally have no archive
  [ -d "$dest/$game" ] && continue
  url="https://gsf.joshw.info/$(python3 -c 'import sys,urllib.parse;print(urllib.parse.quote(sys.argv[1]))' "$arc")"
  tmp=$(mktemp -d); curl -fsS -o "$tmp/a.7z" "$url"
  mkdir -p "$dest/$game"; 7z x -y -o"$dest/$game" "$tmp/a.7z" >/dev/null; rm -rf "$tmp"
  echo "fetched $game"
done
