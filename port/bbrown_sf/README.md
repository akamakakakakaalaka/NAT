# Brownie Brown GM: a General MIDI soundfont of Brownie Brown's own GBA sound driver

One General MIDI soundfont made of the sounds of the two Game Boy Advance games that use Brownie Brown's own driver, with the method of the other fonts here (`gax/README.md`, last part, `port/natq_sf/README.md` and `port/adream_sf/README.md`): for each of the 128 programs and the drum keys 27-87 the best sound of either game. The soundfont itself, and every sample, stays out of this repository.

* `seqs.py`: reads the songs as notes, straight from their bytecode. The format is described at the top of the file.
* `capture.py`: plays every song once, compares the notes with the driver's own channel records and logs what the sound channels do during each note. Its output goes through `port/natq_sf/gm/` (roles, sounds, soundbank).
* `gm/onefont_bbrown.json`: the picks. Build: `python3 gax/gm/onefont.py <folder of soundbank.py> <out> port/bbrown_sf/gm/onefont_bbrown.json`.

## Games

| game | songs | recordings |
| --- | --- | --- |
| Magical Vacation (2001) | 40 | 9, one or two direct streams, each at the rate of its note |
| Sword of Mana (2003) | 43 | 26, five voices mixed at 16384 Hz |

Together 83 songs with 59,395 notes and 111 different sounds: 35 recordings, 16 pulse, 20 wave and 40 noise. Mother 3 plays its music with MP2000 according to the driver catalogue, so it is not in here.

Every song decodes without an unknown command, and the note counts of all of them agree with the running driver. The driver has no vibrato command: its songs have none. An instrument of Sword of Mana is up to 12 recordings, one per semitone; the font uses the most complete one of each.

## How the games use the PSG channels

| channel | use |
| --- | --- |
| square 1 | chords 40 %, echo 16 %, harmony 13 %, arpeggio 11 %, doubling 11 %, bass 4 % |
| square 2 | chords 41 %, arpeggio 18 %, harmony 12 %, counter-melody 9 %, lead 8 %, doubling 8 % |
| wave | bass 79 %, arpeggio 19 %; always a square-shaped wave that keeps its level |
| noise | 6,606 notes: snares on beats 2 and 4, closed hats on eighths and sixteenths |

The squares are in 66 % of the songs, wave in 64 %, noise in 35 %, recordings in 95 %. The duties are 50 % and 25 %, rarely 12.5 %.

What that decided: the wave is the Synth Bass 1 and 2, the 50 % pulse is the Square Lead, and Snare 2 and the hats, crashes and shakers are the noise drums, since the games have one recorded snare, one kick and one cymbal.

## Choice

Every sound was played at several keys and compared with 243 freely distributed General MIDI soundfonts, and then looked at. 89 programs and 44 drum keys have no sound of their own in either game, so the nearest one plays (marked `*` in the sound list): two games with 35 recordings have no voices, saxophones, guitars beyond one, pads, toms or hand drums. All toms are the timpani, all saxes the oboe.

Three recordings are left out on purpose. They hold several notes at once (B-C-E, A-B-D, and a cluster of neighbouring semitones), so they would sound wrong in any piece that is not written for them.

**No vibrato is built in.** No preset has vibrato, tremolo or a pitch envelope of its own. The modulation wheel (CC 1) adds vibrato, some 40 cents deep at full wheel.

**Cymbals.** The noise drums last at most half a second. For the crashes, rides, splash and open hat the noise rings on in a loop and dies away as the reference fonts do (`ring` and `decay` in the picks).

## Checks on the finished font

| check | result |
| --- | --- |
| file | no faults, 4.3 MB |
| silent programs or keys | none |
| tuning, notes with a clear pitch | 1,004, median error 1.2 cents, 98.1 % within 15 cents |
| loudness within 1.5 dB of the reference fonts | 100 % of the programs, 98 % of the drum keys |
| 24 test songs | no clipping, no silence |

The notes outside 15 cents are the glockenspiel's: its bar overtone at 5.33 times the pitch misleads the test's period method. Its fundamental is within 2 cents.

These checks also found a fault in the shared builder: one cycle of a chip tone on the lowest notes (C1, D1) lasts longer than 30 ms, where `gax/gm/onefont.py` cross-fades loops, and the loop end landed beside the cycle, which made them buzz. `port/natq_sf/gm/sounds.py` now loops four cycles there. The AlphaDream, Natsume and Quintet fonts were rebuilt with it; nothing else in them changed.
