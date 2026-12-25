# GUN GM: a General MIDI soundfont of Konami's GUN sound driver

One General MIDI soundfont made of the sounds of 28 Game Boy Advance games that use Konami's GUN driver, with the method of the other fonts here (`gax/README.md`, last part, `port/natq_sf/README.md`, `port/adream_sf/README.md` and `port/bbrown_sf/README.md`): for each of the 128 programs and the drum keys 27-87 the best sound of all games. The soundfont itself, and every sample, stays out of this repository.

* `capture.py`: plays every song once and reads the notes where the builds of 2001 to 2006 agree: recordings from the mixer's channel records, the sound chips from their registers.
* `check.py`: compares those notes with the bytecode of the 2002 builds (`port/gun_arr/gun.py`).
* `gather.py`: joins the games to one body of songs; copies of a recording count as one. Its output goes through `port/natq_sf/gm/` (sounds, soundbank).
* `gm/onefont_gun.json`: the picks. Build: `python3 gax/gm/onefont.py <folder of soundbank.py> <out> port/gun_sf/gm/onefont_gun.json`.

## Games

| game | songs | notes | recordings | notes on PSG channels |
| --- | --- | --- | --- | --- |
| Animal Yokochou | 37 | 56,021 | 158 | 23 % |
| Captain Tsubasa | 28 | 46,296 | 35 | 28 % |
| Gegege no Kitarou | 39 | 40,655 | 136 | 30 % |
| GetBackers | 30 | 42,629 | 37 | 81 % |
| Groove Adventure Rave | 29 | 56,342 | 52 | 70 % |
| Groove Adventure Rave 2 | 48 | 101,928 | 33 | 48 % |
| Hikaru no Go | 44 | 46,399 | 39 | 72 % |
| Hikaru no Go 2 | 33 | 37,792 | 105 | 28 % |
| Hunter x Hunter | 121 | 115,596 | 59 | 44 % |
| Kami no Kijutsu | 38 | 40,015 | 115 | 33 % |
| Mermaid Melody | 19 | 22,974 | 128 | 0 % |
| Mermaid Melody Live Start | 51 | 50,201 | 242 | 0 % |
| Minna no Ouji-sama | 40 | 40,897 | 132 | 16 % |
| Prince of Tennis 2003 Passion Red | 27 | 30,533 | 41 | 50 % |
| Prince of Tennis 2004 Glorious Gold | 28 | 47,014 | 72 | 65 % |
| Prince of Tennis Aim at the Victory | 27 | 25,531 | 37 | 39 % |
| Prince of Tennis Genius Boys Academy | 25 | 18,265 | 37 | 38 % |
| Shaman King | 29 | 36,260 | 115 | 46 % |
| Shaman King 2 | 32 | 31,946 | 114 | 24 % |
| Yu-Gi-Oh! 7 Trials to Glory | 31 | 36,121 | 109 | 10 % |
| Yu-Gi-Oh! Duel Monsters 5 | 44 | 57,853 | 25 | 63 % |
| Yu-Gi-Oh! Duel Monsters 6 | 51 | 70,552 | 31 | 33 % |
| Yu-Gi-Oh! Dungeon Dice Monsters | 32 | 42,580 | 24 | 80 % |
| Yu-Gi-Oh! Eternal Duelist Soul | 58 | 78,816 | 31 | 34 % |
| Yu-Gi-Oh! GX Duel Academy | 45 | 69,013 | 127 | 23 % |
| Yu-Gi-Oh! Ultimate Masters 2006 | 23 | 53,652 | 168 | 41 % |
| Yu-Gi-Oh! World Championship 2004 | 17 | 15,503 | 114 | 5 % |
| Yu-Gi-Oh! Worldwide Edition | 58 | 74,258 | 31 | 33 % |

Together 1,084 songs with 1,385,642 notes. The 28 games hold 2,415 recordings; 1,696 are left when copies are joined. With 18 pulse, 46 wave and 54 noise sounds that makes 1,814 different sounds. The font uses sounds of 26 of the 28 games.

The builds differ in the rate of the mixer (10,005 to 21,024 Hz) and in the layout of their channel records. The builds of 2001 and 2002 store a melody instrument as one recording per note, so the font uses the most complete one of each.

## How the games use the PSG channels

| channel | use |
| --- | --- |
| square 1 | lead 27 %, arpeggio 22 %, chords 16 %, harmony 13 %, bass 11 % |
| square 2 | arpeggio 23 %, chords 22 %, harmony 20 %, lead 13 %, echo 7 % |
| wave | bass 46 %, harmony 8 %, arpeggio 8 %, lead 6 %, doubling 6 % |
| noise | 103,863 notes, 90 % of them short closed hats on eighths and sixteenths |

Square 1 is in 77 % of the songs, square 2 in 51 %, wave in 56 %, noise in 38 %, recordings in all. The duty is 50 % nearly everywhere; only the chords use 25 % as often.

What that decided: the 50 % pulse is the Square Lead, the saw-shaped wave the Saw Lead, and a noise burst the closed hat, since noise plays 79 % of all closed hats in these games. The wave channel's bass lost against the recorded synth basses (likeness 0.4 against 1.5), so those play the bass programs.

## Choice

Every sound was played at several keys and compared with 243 freely distributed General MIDI soundfonts, and then looked at. 31 programs and 6 drum keys have no usable sound of their own in any game, so the nearest one plays (marked `*` in the sound list): most synth pads, tuba, muted trumpet, viola, banjo, both cuicas and both surdos among them.

Left out: 75 recordings of music longer than 3 seconds, recordings of whole beats, and chords. Two presets are the exception: Fifths Lead and Soundtrack use a recorded fifth of Hunter x Hunter, since a fifth is what those presets play.

**No vibrato is built in.** No preset has vibrato, tremolo or a pitch envelope of its own. The modulation wheel (CC 1) adds vibrato, some 40 cents deep at full wheel.

## Checks on the finished font

| check | result |
| --- | --- |
| notes heard against the bytecode, 8 games of 2001 and 2002 | recordings: 88-100 % of the written notes heard, 97-100 % of the heard ones written; square 1: 88-99 % heard; wave: 67-96 % heard |
| file | no faults, 4.7 MB |
| silent programs or keys | none |
| tuning, notes with a clear pitch | 953, median error 1.5 cents, 95 % within 15 cents |
| loudness within 1.5 dB of the reference fonts | 100 % of the programs, 95 % of the drum keys |
| 24 test songs | no clipping, no silence |

The larger readings among the notes outside 15 cents (glockenspiel, xylophone, tubular bells, kalimba) come from bar and bell overtones, which mislead the test's period method. A spectrum shows the main tone of these within 5 cents on most keys, 8 at worst. The timpani read up to 23 cents flat on the high keys: their tone falls while it rings.
