# Legend of the Lost Spatula (GBC) on the Natsume GBC driver

The 16 songs of *SpongeBob SquarePants: Legend of the Lost Spatula* (Vicarious Visions/THQ 2001, music by Manfred Linzner,
Shin'en's GHX driver), arranged for the driver that Natsume used in Medarot 5 (2001), in the style of Natsume's NES, Game Boy and
Game Boy Color games. The result is a GBS that runs on Medarot 5's own copy of the driver.

It is an arrangement, not a port. The original has one tune over an arpeggiated chord and noise drums. The new versions have the
layout Natsume used: tune on square 2, a second voice under it on square 1 (mostly a fourth or a third below), bass on the wave
channel, short scripted drum sounds, late vibrato and quiet echoes in the gaps. New sections, fills and intros were written for every song.

| file | what it does |
|---|---|
| `chipstate.c` | plays an NSF (own 6502 and 2A03 model) or reads a `gbs2wav --regs` log, and writes the sound chip's state for every frame |
| `palette.py` | turns the measurements of a game into driver settings: envelopes, duty, vibrato, echo, wave, lead and bass register, drum scripts |
| `arr.py` | arranging tools: bars as text -> four channels -> driver bytecode |
| `build.py` | puts the songs, waves and drum sounds into the host: `build.py palsum.pkl songs.py host.gbs out.gbs` |
| `verify.py` | plays the GBS past its loop and compares the sound registers with the arrangement |

No game data is in this directory: `palsum.pkl` (the measurements), `songs.py` (the arrangements) and the host GBS are not included.

## What was measured

1,038 songs from 33 Game Boy sets and 24 NES sets, read back from the sound chips' registers. Every section of an arrangement
takes its sounds and its register from one of those games, and all 57 sets are used at least once.

| # | song | modelled on |
|---|---|---|
| 1 | Main Menu | Palamedes (GB), Tail 'Gator, Don Doko Don 2, Amazing Penguin, Jaguar Mishin Mario Family |
| 2 | Cutscenes | Idol Hakkenden, Tokoro-san no Setagaya C.C., Hole in One Golf, Sewing Machine OS |
| 3 | Subscreens | Medarot 2 Parts Collection, Bass Masters Classic, Medarot 2, Sylvanian Melodies |
| 4 | Action 1 | Croc 2, The Jetsons, Mitsume ga Tooru, Spanky's Quest |
| 5 | Creepy 1 | Casper, Dungeon Magic, Medarot Card Robottle, Touhou Kenbun Roku |
| 6 | Safe 1 | Palamedes (NES), Keitai Denjuu Telefang, Medarot, Medarot 3 |
| 7 | Safe 2 | Koufuku wo Yobu Game, Tetris Plus, Real Pro Yakyuu!, Quarter Back Scramble |
| 8 | Safe 3 | Palamedes II, Dragon Dance, Trick Boarder, Ultimate Surfing |
| 9 | Creepy 2 | Casper, Abadox, Chaos World, Touhou Kenbun Roku |
| 10 | Action 2 | World Boxing, Medarot 4, Power Rangers Lightspeed Rescue, Chaos World |
| 11 | Safe 4 | Sylvanian Melodies, Medarot 3, Croc 2, Medarot 4 |
| 12 | Action 3 | Keitai Denjuu Telefang, Medarot 5, Choujin Sentai Jetman, Power Rangers Time Force |
| 13 | Action 4 | WWF WrestleMania 2000, Toukon Club, Power Blade (US and JP) |
| 14 | Action 5 | Tony Hawk's Pro Skater 1 and 2, Jeff Gordon XS Racing, Power Blade 2 (US and JP) |
| 15 | Boss 1 | Shatterhand (US and JP), Shadow of the Ninja, Ninja Gaiden Shadow, Dragon Fighter |
| 16 | Boss 2 | Abadox, S.C.A.T., Action Man, Choujin Sentai Jetman |

## Checks

- **Hardware against plan.** Every square and wave note on pitch and sounding, every drum hit with its first noise setting and level: 16 of 16 songs.
- **Loops.** The second pass repeats the first in at least 99.7 % of frames in every song.
- **Style.** 28 numbers per song (register, note length, steps, echo share, vibrato, levels, bass movement, drum density ...) against Natsume's
  own songs. 0 would be the exact middle of their range and 0.5 a Natsume song drawn at random; the arrangements average 0.39.
- **Tune.** Between 52 % and 100 % of the original's six-note phrases are in each arrangement, 79 % on average.
- **Clashes.** Semitone clashes stay below Natsume's 95th percentile, except in Creepy 1 and 2, whose tunes are chromatic.

## Driver notes

- A song header entry needs priority `A0`; with `00` the song is silent.
- On the wave channel a release setting (`FB a d c r`, c > 0) cuts a note c + 1 frames early, so notes of up to 4 frames vanish. `FB 00 00 00 11` avoids it.
- `E9 n` (echo) plays the pitch of n frames ago at level 2, only in rests. After a long rest it drones on, so it is switched off once it has said everything.
- The noise channel always reads its drum table; `FE 02` in a noise track silences it.
- The vibrato depth in `F9` counts period units, so the same depth swings wider the higher the note.
