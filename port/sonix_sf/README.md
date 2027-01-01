# Sonix GM: a General MIDI soundfont of the Sonix GBA sound driver

One General MIDI soundfont made of the sounds of the three Game Boy Advance games whose music runs on the Sonix driver, with the method of the other fonts here (`port/gbass_sf/README.md` and those it names): for each of the 128 programs and the drum keys 27-87 the best sound of all games. The soundfont itself, and everything else that holds game data, is not in this repository.

* `bank.py`: finds and reads the music bank of a ROM. Its text describes the format.
* `capture.py`: plays the songs by the driver's rules and returns the notes; `capture.py check` compares them with the running driver, voice by voice and frame by frame.
* `gather.py`: joins the games to one body of songs; copies of a recording count as one. Its output goes through `port/natq_sf/gm/` (sounds, soundbank).
* `gm/onefont_sonix.json`: the picks. Build: `python3 gax/gm/onefont.py <folder of soundbank.py> <out> port/sonix_sf/gm/onefont_sonix.json`.

## The driver

Songs are standard MIDI files behind a list of 16 instruments. The driver reads notes, volume (CC 7) and tempo, and skips program changes and pitch bends. An instrument is one recording or a drum map. Recordings are unsigned 8 bit; they have no envelope but a release in a straight line. Up to 24 voices exist, 8 (Tron 2.0) or 10 of them are mixed, at about 21,024 Hz in mono. The square, wave and noise channels of the GBA are not used at all.

## Games

| game | driver | songs | notes | recordings played | picks in the font |
| --- | --- | --- | --- | --- | --- |
| Tron 2.0 - Killer App | 1.16 | 14 | 16,005 | 104 | 88 |
| Ultimate Brain Games | 1.09c | 10 | 19,546 | 39 | 67 |
| Ultimate Card Games | 1.096 | 14 | 67,845 | 13 | 34 |

Together 38 songs with about 103,400 notes. When copies are joined, 377 different recordings remain. Most are sound effects that no song plays (240 of them in Tron 2.0); they gave the font its telephone, seashore, gun shot and scratches.

Left out: Static Shock. Its files hold MP3 recordings split into parts, streamed through the driver, so there are no instruments to take.

## Choice

Every sound was played at several keys as a finished preset, looped and unlooped, and for the drum keys at 22 pitches each. The results were compared with the earlier driver fonts of this repository and freely distributed soundfonts, and then looked at beside three of those fonts (Krawall, GAX, Rare).

Three games are very few, and their music is jazz trio, synths and drums: there is no brass, no reed and hardly a guitar. **90 programs and 24 drum keys have no usable sound of their own, and the nearest one plays** (marked `*` in the sound list). Programs with a sound of their own: piano 1, electric piano 1, vibraphone, drawbar organ, rock organ, muted guitar, acoustic bass, finger bass, both synth basses, strings 1 and 2, both synth strings, synth voice, synth brass 1, pan flute, shakuhachi, ocarina, square lead, saw lead, bass & lead, fantasia, warm pad, space voice, sweep pad, ice rain, crystal, brightness, echo drops, woodblock, taiko, melodic tom, synth drum, reverse cymbal, seashore, telephone, gun shot.

Left out: recordings longer than 3 seconds that do not loop (among them Ultimate Brain Games' conga loop, which is why the congas are stand-ins), and recordings that hold a chord or a riff, except for the orchestra hit.

The songs decided several picks: the acoustic bass, piano and vibraphone are the trio of Ultimate Card Games; the toms are one recording that Ultimate Brain Games plays at many pitches, and the font does the same.

**No vibrato is built in.** The modulation wheel (CC 1) adds it. What was recorded with a sound stays in it, such as the beating of the pads.

## Checks

| check | result |
| --- | --- |
| song reader against the running driver | the same voices sound in 78-99 % of the frames, by song; average level error 0.000-0.056 of full level. The rest is tempo drift of a few frames and crowded voices |
| file | no faults, 3.2 MB |
| silent programs or keys | none of 701 notes |
| tuning, notes with a clear pitch | 549; 98.4 % within 15 cents, 99.6 % within 30 |
| loudness against the reference fonts | 80 % within 2.3 dB |
| 24 test songs, all 128 programs and the drum keys | no clipping, no silence |

The organs measure an octave low because their lowest drawbar sounds an octave under the key, as in the reference fonts. The shakuhachi slides into its note, which shows at low keys.
