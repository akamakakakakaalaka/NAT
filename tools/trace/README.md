# Trace helpers (track identification)

Scripts used to find where each song plays. They expect, in the working directory:

* `gsf/<Game>/`: the GSF sets
* `roms/`: your own ROM dumps (`gamemap.py` maps set folder → ROM file glob)
* `trace/`: scratch output

Pipeline:

1. `songprint.py "<Game>"` finds the driver's per-track sequence pointers (stride 0x74, or 0x64 on
   the 2001 driver). It then records every sequence address each GSF song visits. This is the song's
   "fingerprint".
2. `tracegame.py "<Game>" <frames> <tag> [gbarun options]` runs the real ROM in `tools/gbarun`. Each
   frame, it reads the same pointers and maps them back to a song, then logs every song change and
   takes a screenshot 100 frames after it. Inputs: `--mash` (Start/A), `--keys file`, or empty keys
   (attract-mode demos). `--hold F1 F2 addr value` pins a RAM byte, e.g. a character or stage index.
3. `montage.sh` / `pick.sh` tile the screenshots for review.

`callsites.py`, `xref.py`, `tdis.py` and `fulldis.py` are small Thumb disassembly and cross-reference
helpers (capstone), used to find play-BGM call sites and song-selection tables.

Tempo verification:

* `tempo_all.py "<Game>"` runs the real ROM (no input, so attract demos play without pausing), picks the GSF song with the most shared sequence addresses, and compares the frame at which each address is first reached, game vs. rip. A constant offset with zero spread means the rip plays at exactly the game's tempo.
* `tempocheck.py` is the same check with an explicit track-table address, for the sets ripped here.
* Don't use `--mash` for tempo checks: Start pauses most games in-stage, and the pause stops the music too.
