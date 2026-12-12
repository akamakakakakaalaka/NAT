#!/bin/bash
cd "$(dirname "$0")"
while pgrep -f '^/bin/bash ./run3.sh' >/dev/null || pgrep -f 'run3.sh' >/dev/null; do sleep 20; done
P=../../gpsg/games
run() { find . -maxdepth 1 -name "r$4" -type d -exec rm -rf {} +; timeout 1800 python3 ../engine/showcase3.py "$P/$1" "$2" "$3" "r$4" 60 > "log_$4.txt" 2>&1; echo "$4 done $?"; }
run Iridion_3D.pkl "18 Reactor Core [Stage 6 Boss]" 1.0 10
run Powerpuff_Girls_The_Mojo_Jojo_A_Go_Go.pkl "ingame 3" 1.1 11
run Powerpuff_Girls_The_Him_and_Seek.pkl "main" 2.0 20
run Scooby_Doo_Mystery_Mayhem.pkl "Newlibrary1" 2.1 21
run Cat_in_the_Hat_The.pkl "ingame1" 2.2 22
