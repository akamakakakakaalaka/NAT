# AlphaDream GM: a General MIDI soundfont of AlphaDream's GBA games

One General MIDI soundfont made of the sounds of five Game Boy Advance games by AlphaDream, with the method of the other fonts here (`gax/README.md`, last part, and `port/natq_sf/README.md`): for each of the 128 programs and the drum keys 27-87 the best sound of any game. The soundfont itself, and every sample, stays out of this repository.

* `seqs.py`: reads the songs of AlphaDream's own driver as notes, straight from their bytecode. The format is described at the top of the file.
* `capture.py`: plays every song once, records what the mixer and the sound channels do during each note, and repairs the recordings that a rip left incomplete. Its output goes through `port/natq_sf/gm/` (roles, sounds, soundbank).
* `gm/onefont_alphadream.json`: the picks. Build: `python3 gax/gm/onefont.py <folder of soundbank.py> <out> port/adream_sf/gm/onefont_alphadream.json`.

## Games

| game | driver | songs |
| --- | --- | --- |
| Hamtaro - Ham-Ham Games | AlphaDream | 58 |
| Mario & Luigi - Superstar Saga | AlphaDream | 51 |
| Hamtaro - Rainbow Rescue | AlphaDream | 40 |
| Tomato Adventure | MP2000 | 40 |
| Happy Trump 20 | AlphaDream | 22 |

Together 211 songs with 175,810 notes and 295 different sounds: 275 recordings, 6 pulse, 4 wave and 10 noise.

The notes read from the bytecode were compared with what the emulated mixer plays: in the median song of every game all notes are in place. The lowest is a jingle of Ham-Ham Games with 83 %, every other song with recordings has at least 97.5 %.

The rips have single blanked bytes in 65 recordings (at most 12 in a row). They are filled from the same recording in another game, or else with the smoothest course between their neighbours.

## How the games use the PSG channels

| channel | songs with it | use |
| --- | --- | --- |
| square 1 | 22 % | chords 42 %, doubling 22 %, harmony 14 %, echo 9 %, lead 8 %; mostly 25 % and 50 % duty |
| square 2 | 29 % | chords 31 %, doubling 30 %, lead 11 %, arpeggio 10 %, harmony 9 %; its leads are 86 % the 50 % duty |
| wave | 12 % | bass 95 %, all in Happy Trump 20, with a square-shaped wave; a sawtooth wave has a small lead part in Rainbow Rescue |
| noise | 1 % | 49 notes in all |

Recordings are in 98 % of the songs. The squares are mostly Mario & Luigi's (41 of its 51 songs); Happy Trump 20 has square 2 and wave in every song; Tomato Adventure has no PSG at all.

What that decided: the drums are recordings, not noise, except the shaker (82). Square Lead is the 50 % pulse, the driver's lead sound; Saw Lead is the sawtooth wave.

## Choice

Every sound was played at several keys and compared with 243 freely distributed General MIDI soundfonts, and then looked at; octaves, and semitones for drums, were tried around the pitch the games use. An instrument's own sound goes before a stand-in unless the stand-in is clearly closer. 33 programs and 18 drum keys have no usable sound of their own in any game, so the nearest one plays (marked `*` in the sound list). Recordings over 3 seconds without a ping-pong loop are left out.

**No vibrato is built in.** No preset has vibrato, tremolo or a pitch envelope of its own. The modulation wheel (CC 1) adds vibrato, some 40 cents deep at full wheel.

**Drums.** No song bends the pitch of a drum as a rule, so no bend had to go into a sample. The Synth Drum's fall is in the recording.

**Effects made of game sounds.** Telephone, helicopter, vibraslap and bell tree are one hit of a game repeated (`repeat` in the picks: seconds between hits, then the semitones). The reverse cymbal is a cymbal played backwards: the games' real one lasts only a quarter of a second.

## Checks on the finished font

| check | result |
| --- | --- |
| file | no faults, 3.5 MB |
| silent programs or keys | none |
| tuning, notes with a clear pitch | 954, median error 1.3 cents, 94.9 % within 15 cents |
| loudness within 1.5 dB of the reference fonts | 100 % of the programs, 98 % of the drum keys |
| 24 test songs | no clipping, no silence |

Most of the notes outside 15 cents are low notes of near-sine sounds (celesta, glockenspiel, kalimba, pan flute), where the test's period method reads sharp. The strongest partial of these is within 5 cents.

Known limits: the clavinet, muted guitar, harp, shamisen, koto, bagpipe, shanai, agogo, bird, guitar harmonics, scratches, cuicas, jingle bell and open surdo are only roughly like the real ones. The three lower saxes are one recording.
