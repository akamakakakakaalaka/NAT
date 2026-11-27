#!/bin/sh
# pick.sh tag : one screenshot per distinct song seen in tag_{mash,idle,long}
t=$1
ls ${t}_mash_s*.ppm ${t}_idle_s*.ppm ${t}_long_s*.ppm 2>/dev/null | python3 -I -c "
import sys,re
seen={}
for f in sys.stdin.read().split():
    k=re.match(r'.*?_s(.*)_\d+\.ppm',f).group(1)
    seen.setdefault(k,f)
print(' '.join(seen[k] for k in sorted(seen)))"
