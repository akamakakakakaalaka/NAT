#!/bin/bash
# GHX-A 2.3 (GAX 3.05A) arrangement of every Sigma Star Saga song that has parts to arrange
cd "$(dirname "$0")"
export ROLES=$PWD/roles.json NO_ORIG=1 LAT=23   # Sigma's GAX 3.05A output delay, measured: 23-24 frames
python3 -c "import json;[print(k) for k,v in json.load(open('roles.json'))['roles'].items() if v]" | while read -r s; do
  d="out/$(echo "$s" | cut -c1-2)"
  [ -f "$d/done" ] && continue
  rm -rf "$d"; mkdir -p "$d"
  timeout 3000 python3 ../ghxevo/engine/showcase3.py ../gpsg/games/Sigma_Star_Saga.pkl "$s" 2.3 "$d" 130 > "$d/log.txt" 2>&1 && touch "$d/done"
  echo "$s $?"
done
