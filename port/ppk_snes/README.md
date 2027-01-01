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


## Numbers

Share of the bars modelled on each game, in %: Chibi Maruko-chan 29.7, International Superstar Soccer 18.4, Power Pro 3 12.4, ISS Deluxe 8.8, Power Pro 2 7.6, Ebisumaru 5.2 (the six main models: 82.1);
Tokimeki Memorial 5.8, Gokujou Parodius 3.2, Stable Star 1.9, Biker Mice 1.4, Sparkster 1.2, the other nine under 1 each.

| game | tracks | bars from the six main models |
|---|---|---|
| Power Pro Kun Pocket 1&2 | 89 | 87.2 % |
| Power Pro Kun Pocket 3 | 46 | 88.2 % |
| Power Pro Kun Pocket 4 | 71 | 71.9 % |
| Power Pro Kun Pocket 5 | 81 | 81.1 % |
| Power Pro Kun Pocket 6 | 77 | 85.4 % |
| Power Pro Kun Pocket 7 | 88 | 77.2 % |
| Pawa Poke Dash | 61 | 90.0 % |

194 different songs serve as models, none for more than 24 tracks. 150 tracks have one model, 304 two, 55 three, 4 four.

## Checks

- **Hardware against plan** (`chk.py`): every file played on an SNES sound emulator, every key-on compared with the plan. 793,900 notes: none missing, none extra; sample, pitch, level, panning and envelope right
  (100.00 %) in every game.
- **Loops**: 361 tracks loop, each with exactly the GBA song's length. A note that hangs over the loop point moves the point on by up to two bars, and that stretch is written again at the end.
- **Silence** (`gaps.py`): half bars where the Pocket song sounds and the SPC does not: 1 of 15,344.
- **Against the GBA song**: the whole tune is there; chords 0.85 (cosine); rhythm of drums 0.48, bass 0.79, backing 0.66 - where these are not 1 the SNES model's own pattern is heard. Semitone clashes 2.1 % of the
  time (GBA originals 5.3 %).
- **Against the models** (`like.py`, 1654 passages): long-term spectrum 0.986 with the passage's own model, 0.944 with other models; without what all songs share 0.78 against -0.01; pattern of attacks in the bar 0.75 against 0.26.
- **Level** (`audio.py`): no clipping, no hole over a second. Median level of the games within 1.1 dB of each other.
- **Second player**: libgme agrees with the emulator as well on these files (median 0.92) as on Konami's own (0.88 to 0.92).
