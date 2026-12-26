# Rare GM: a General MIDI soundfont of Rare's own GBA sound driver

One General MIDI soundfont made of the sounds of 8 Game Boy Advance games that use Rare's own sound driver, with the method of the other fonts here (`gax/README.md`, last part, `port/natq_sf/README.md`, `port/adream_sf/README.md`, `port/bbrown_sf/README.md` and `port/gun_sf/README.md`): for each of the 128 programs and the drum keys 27-87 the best sound of all games. The soundfont itself, and every sample, stays out of this repository.

* `rip.py`: makes a GSF set from a ROM that uses the driver: finds the driver, its song table and its start-up code, and takes the lengths from the loops in the sequences. Sabre Wulf had no rip; this one was made from the user's own ROM.
* `capture.py`: plays every song once and reads the notes from the voice records of the running mixer.
* `check.py`: compares those notes with the sequences in the ROM.
* `gather.py`: joins the games to one body of songs; copies of a recording count as one, an instrument made of several recordings stays one instrument. Its output goes through `port/natq_sf/gm/` (sounds, soundbank).
* `gm/onefont_rare.json`: the picks. Build: `python3 gax/gm/onefont.py <folder of soundbank.py> <out> port/rare_sf/gm/onefont_rare.json`.

## Games

| game | songs | notes | recordings | cut-up pieces left out |
| --- | --- | --- | --- | --- |
| Banjo-Kazooie: Grunty's Revenge | 18 | 28,013 | 77 | 0 |
| Banjo-Pilot | 34 | 42,115 | 116 | 0 |
| Battletoads (unreleased prototype) | 3 | 3,873 | 56 | 28 |
| Donkey Kong Country | 39 | 61,689 | 120 | 0 |
| Donkey Kong Country 2 | 47 | 76,440 | 124 | 0 |
| Donkey Kong Country 3 | 30 | 54,879 | 1,168 | 989 |
| It's Mr. Pants | 28 | 35,086 | 46 | 13 |
| Sabre Wulf | 38 | 26,176 | 98 | 0 |

Together 237 songs with 328,271 notes and 1,805 recordings. When copies are joined and cut-up pieces left out, 571 different sounds remain. The font uses sounds of all 8 games.

Sabre Wulf shares five recordings with the other games. It has no drum kits: three of its instruments spread different drums over the keyboard like the parts of one instrument, so each of those recordings counts as a sound of its own.

Donkey Kong Country 3 plays much of its music as loops cut into short pieces that sound one after the other. Such a piece is a part of a finished recording of several instruments, not an instrument, so 24 instruments made of 1,030 pieces are left out (22 of them in Donkey Kong Country 3).

## The driver

It never touches the PSG: no song sounds a square, wave or noise channel. Everything is a recording, mixed to one channel at 13,379 Hz, with 8 to 18 voices at the busiest moment of a game. So there is no use of the PSG to measure here, and the square and saw leads of the font are recordings of such tones.

The sequences are close to MIDI: notes, volume, modulation wheel, pitch bend, program changes. An instrument is one recording, a set of recordings split over the keys, or a drum kit, each with an envelope, a root key, a fine tuning and a depth for the modulation wheel. 60 instruments of the 571 have 2 to 9 recordings over the keys; the font keeps all of them.

## Choice

Every sound was played at several keys and compared with 243 freely distributed General MIDI soundfonts, and then looked at. 37 programs and 10 drum keys have no usable sound of their own in any game, so the nearest one plays (marked `*` in the sound list): honky-tonk piano, music box, church organ, soprano sax, piccolo, most synth pads and effects, both agogos and both surdos among them.

The orchestra hit is a recording of Sabre Wulf that goes on into two voices; the game always ends the note before them, so the font cuts it there (0.39 s of the recording). In the game it stands on the root of the chord, which gives its pitch.

Left out besides the cut-up pieces: 7 recordings longer than 3 seconds, and recordings of chords and of whole beats. No game has a held fifth, so Fifths Lead and Soundtrack play stand-ins.

**No vibrato is built in.** No preset has vibrato, tremolo or a pitch envelope of its own. The modulation wheel (CC 1) adds vibrato, some 40 cents deep at full wheel. What was recorded with a sound stays in it: the rotary speaker of the rock organ, the bowing of the tremolo strings, the beating of the choirs.

## Checks on the finished font

| check | result |
| --- | --- |
| notes heard against the sequences, all 8 games | 99.99-100 % of the heard notes written, 99.98-100 % of the written ones heard |
| file | no faults, 4.1 MB |
| silent programs or keys | none |
| tuning, notes with a clear pitch | 969, median error 1.2 cents, 98.5 % within 15 cents |
| loudness within 1.5 dB of the reference fonts | 100 % of the programs, 100 % of the drum keys |
| 24 test songs | no clipping, no silence |

The larger readings outside 15 cents are the celesta on its low keys, where overtones mislead the test's period method (a spectrum shows its main tone within 1 cent), the low keys of the tinkle bell, a bell with uneven overtones (its main tone is within 6 cents on four of the five keys measured by spectrum), and the timpani, whose tone moves while it rings: up to 20 cents flat by the spectrum.
