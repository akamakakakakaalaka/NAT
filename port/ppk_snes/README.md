# Power Pro Kun Pocket 1-7 and Pawa Poke Dash on Konami's SNES driver (1994-96)

The 513 listed tracks of *Power Pro Kun Pocket 1&2, 3, 4, 5, 6, 7* and *Pawa Poke Dash* (GBA, KCEO), arranged for the SNES sound driver that KCEO's Game Boy driver goes back to.
Pocket 1 and 2 are taken from the GBA remake. The songs run in the copy of the driver in *Jikkyou Powerful Pro Yakyuu 3*, as real SPC files: 8 voices, 64 KB of sound memory.

Every track is modelled on songs of the SNES games with that driver. The Pocket song gives the tune and its other lines, the chords, key, form and tempo. The models give everything else, each in its own
sections: drum patterns hit for hit, bass figures, stabs, arpeggios and echo voices, instruments, drum kit, envelopes, vibrato, glides, panning, levels and echo.

## The games with this driver

Twenty SNES games share its set of commands and their arguments. In six of them the code of all 32 commands is the same; these are the main models:
*International Superstar Soccer* (1994), *Jikkyou Powerful Pro Yakyuu 2* (1995), *International Superstar Soccer Deluxe* (1995), *Chibi Maruko-chan: Mezase! Minami no Island!!* (1995),
*Jikkyou Powerful Pro Yakyuu 3* (1996), *Soreyuke Ebisumaru: Karakuri Meiro* (1996).
In the other fourteen at least one command is coded differently: NBA Give 'n Go, Jikkyou Oshaberi Parodius, Stable Star, Jikkyou Power Pro Wrestling '96, Biker Mice from Mars, Sparkster, Tiny Toon Adventures:
Wacky Sports Challenge, The Adventures of Batman & Robin, Gokujou Parodius, Tokimeki Memorial Taisen Puzzle-dama, Ganbare Goemon 3 and 4, Castlevania: Dracula X, Tokimeki Memorial.
A passage from one of these is used only where it fits clearly better than everything in the six.

## Files

| file | what it does |
|---|---|
| `clock.py`, `kon.py` | the SNES songs (read from SPC files) on bars, as notes with the driver's settings, chords and keys |
| `voice.py` | sample decoder and envelopes, for comparing sounds |
| `ppk.py`, `pocket.py` | the Pocket songs on bars (notes from `port/ppk_gbc`): which part has the tune in every bar, bass, chords; what their sounds are like |
| `world.py` | all reference songs cut into passages of four bars, as numbers |
| `plan.py` | how many SNES songs each track needs as models, which ones and where; later tracks avoid what earlier ones took |
| `arrange.py` | the arranger: lays the model's bars over the Pocket song, carries each voice from the model's chords to the song's, gives the tune to the model's lead voice; pickups, stops and endings of the Pocket song |
| `pack.py` | notes -> byte code of the driver, tables, samples, SPC file |
| `build.py` | builds the files; evens out the level where one model takes over from another; fits the sounds into the memory |
| `look.py`, `chk.py`, `gaps.py`, `like.py`, `audio.py` | the checks below, and MP3s |
| `zips.py` | one or more zips per game, with a list of every track's models |

No music, samples or driver code is in this directory; everything is read from your own rips (`$KON`, `$KCEO`, see `build.py`).

