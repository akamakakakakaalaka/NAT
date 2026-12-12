#!/bin/bash
# one showcase per GHX-A revision
cd "$(dirname "$0")"
P=../../gpsg/games
run() { timeout 1800 python3 ../engine/showcase3.py "$P/$1" "$2" "$3" "r$4" 60 > "log_$4.txt" 2>&1; echo "$4 done $?"; }
run Iridion_3D.pkl "18 Reactor Core [Stage 6 Boss]" 1.0 10
run Powerpuff_Girls_The_Mojo_Jojo_A_Go_Go.pkl "ingame 3" 1.1 11
run NBA_Jam_2002.pkl "hiphop" 1.2 12
run Pinky_and_the_Brain_The_Master_Plan.pkl "Electro" 1.3 13
run Powerpuff_Girls_The_Him_and_Seek.pkl "main" 2.0 20
run Scooby_Doo_Mystery_Mayhem.pkl "Newlibrary1" 2.1 21
run Cat_in_the_Hat_The.pkl "ingame1" 2.2 22
run Harry_Potter_and_the_Goblet_of_Fire.pkl "CC_GBA_COMC_Wander_03" 2.3 23
run Happy_Feet.pkl "Emperor Colony" 2.4 24
