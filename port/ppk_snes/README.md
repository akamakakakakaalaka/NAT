# Power Pro Kun Pocket 1-7 and Pawa Poke Dash on Konami's SNES driver (1994-96)

The 513 listed tracks of *Power Pro Kun Pocket 1&2, 3, 4, 5, 6, 7* and *Pawa Poke Dash* (GBA, KCEO), arranged for the SNES sound driver that KCEO's Game Boy driver goes back to.
Pocket 1 and 2 are taken from the GBA remake. The songs run in the copy of the driver in *Jikkyou Powerful Pro Yakyuu 3*, as real SPC files: 8 voices, 64 KB of sound memory.

Every track is its own arrangement. Tune, second lines, chords, bass, drums, form, tempo and glides are the Pocket song's own notes; no track follows a particular SNES song.
The SNES games with that driver are examples for the sound only:

- **Sounds**: one game gives a track all its instruments and its drum kit, chosen by likeness to the song's own sounds and by what each sound is used for in that game. The set stays the same from the first bar to the last.
- **Habits**: levels of the parts beside the tune, places in the stereo picture, an echo voice behind the tune when a voice is free, vibrato on long notes, echoes in the rests: the usual values over all 719 songs of the 20 games.

## The games with this driver

Twenty SNES games share its set of commands and their arguments. In six of them the code of all 32 commands is the same:
*International Superstar Soccer* (1994), *Jikkyou Powerful Pro Yakyuu 2* (1995), *International Superstar Soccer Deluxe* (1995), *Chibi Maruko-chan: Mezase! Minami no Island!!* (1995),
*Jikkyou Powerful Pro Yakyuu 3* (1996), *Soreyuke Ebisumaru: Karakuri Meiro* (1996).
In the other fourteen at least one command is coded differently: NBA Give 'n Go, Jikkyou Oshaberi Parodius, Stable Star, Jikkyou Power Pro Wrestling '96, Biker Mice from Mars, Sparkster, Tiny Toon Adventures:
Wacky Sports Challenge, The Adventures of Batman & Robin, Gokujou Parodius, Tokimeki Memorial Taisen Puzzle-dama, Ganbare Goemon 3 and 4, Castlevania: Dracula X, Tokimeki Memorial.

## Files

| file | what it does |
|---|---|
| `clock.py`, `kon.py` | the SNES songs (read from SPC files) on bars, as notes with the driver's settings, chords and keys |
| `voice.py` | sample decoder and envelopes, for comparing sounds |
| `ppk.py`, `pocket.py` | the Pocket songs on bars (notes from `port/ppk_gbc`): which part has the tune in every bar, bass, chords; what their sounds are like |
| `world.py`, `block.py` | all reference songs, and who does what in a few bars of one (tune, bass, echo, parallel line, figure, drums) |
| `habits.py` | the usual levels, places, echoes and vibrato over all those songs |
| `shelf.py` | the sounds of each SNES game: what each one is used for, in which range, with which settings |
| `own.py` | the arranger |
| `pack.py` | notes -> byte code of the driver, tables, samples, SPC file |
| `build.py` | `-sets` chooses the SNES game for every track's sounds; then builds the files and fits the sounds into the memory |
| `chk.py`, `gaps.py`, `same.py`, `balance.py`, `audio.py` | the checks below, and MP3s |
| `zips.py` | one or more zips per game, with a list of the SNES game every track has its sounds from |

No music, samples or driver code is in this directory; everything is read from your own rips (`$KON`, `$KCEO`, see `build.py`).

Order: `world.py`, `habits.py`, `shelf.py`, `build.py -sets`, `build.py <out dir>`, the checks, `audio.py`, `zips.py`.

## Whose sounds

Tokimeki Memorial 105 tracks, Gokujou Parodius 93, Sparkster 73, International Superstar Soccer 58, Jikkyou Oshaberi Parodius 34, Biker Mice from Mars 28, ISS Deluxe 26, Ganbare Goemon 4 20, Castlevania: Dracula X 15,
Chibi Maruko-chan 14, Stable Star 12, Batman & Robin 11, Power Pro 3 8, five others 1 to 4 each.

## Checks

- **Hardware against plan** (`chk.py`): every file played on an SNES sound emulator, every key-on compared with the plan: 949,936 notes, the repeats included. None missing, none extra; sample, pitch, level, panning and envelope
  right (100.00 %) in every game.
- **Against the GBA song** (`same.py`): tune 100 % of its notes, bass 100 %, backing 98.6 %, drum hits 99.8 % (99.5 % of them on a drum of the same kind); 4.1 % of the notes are added (the echo voice). Chords 0.985 (cosine).
  Semitone clashes 6.8 % of the time (GBA songs 6.4 %). 3.75 voices on average (GBA songs 3.98).
- **Echo voice** behind the tune in 40 % of the passages (47 % in the SNES songs), 246 ms (middle value).
- **Silence** (`gaps.py`): half bars where the Pocket song sounds and the SPC does not: 0 of 12,264.
- **Against real SNES songs** (`balance.py`, 120 tracks and 136 songs): the middle value of every octave band is within 2 dB; side against mid -14.3 dB (SNES -14.7).
- **Level** (`audio.py`): no clipping, no hole over a second.
