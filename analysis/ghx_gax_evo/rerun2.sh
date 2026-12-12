#!/bin/bash
cd "$(dirname "$0")"
P=../../gpsg/games
run() { find . -maxdepth 1 -name "r$4" -type d -exec rm -rf {} +; timeout 1800 python3 ../engine/showcase3.py "$P/$1" "$2" "$3" "r$4" 60 > "log_$4.txt" 2>&1; echo "$4 done $?"; }
run Powerpuff_Girls_The_Mojo_Jojo_A_Go_Go.pkl "ingame 3" 1.1 11
run NBA_Jam_2002.pkl "hiphop" 1.2 12
run Scooby_Doo_Mystery_Mayhem.pkl "Newlibrary1" 2.1 21
run Happy_Feet.pkl "Emperor Colony" 2.4 24
