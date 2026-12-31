# GBASS GM: a General MIDI soundfont of the GBASS GBA sound driver

One General MIDI soundfont made of the sounds of 10 Game Boy Advance games that use GBASS, Paragon Five's sound driver, with the method of the other fonts here (`gax/README.md`, last part, and the `README.md` of `port/natq_sf`, `port/adream_sf`, `port/bbrown_sf`, `port/gun_sf`, `port/rare_sf`, `port/engsw_sf` and `port/krawall_sf`): for each of the 128 programs and the drum keys 27-87 the best sound of all games. The soundfont itself, and everything else that holds game data, is not in this repository.

* `bank.py`: finds and reads the music bank of a ROM. Its text describes the format.
* `capture.py`: plays every song once and reads the notes from the running driver, its mixer and the sound registers.
* `mend.py`: repairs recordings of rips that blank every byte their songs never read.
* `gather.py`: joins the games to one body of songs; copies of a recording count as one. Its output goes through `port/natq_sf/gm/` (sounds, soundbank).
* `gm/onefont_gbass.json`: the picks. Build: `python3 gax/gm/onefont.py <folder of soundbank.py> <out> port/gbass_sf/gm/onefont_gbass.json`.

## The driver

A song is a set of byte streams. Each channel has an order list, patterns, instruments and effect instruments, all written in one small language of waits, notes, jumps, repeats and effects. An instrument is a short script, so it can switch pulse width, wave or noise kind while a note sounds.

The four PSG channels play together with recordings of 8 bit. Seven of the ten games mix them at 7,661 Hz; Magi Nation, David Beckham Soccer and X-Bladez mix at 15,350 Hz. Where the same recording exists at both rates, the font uses the better copy.

## Games

| game | songs | notes | recordings | picks in the font |
| --- | --- | --- | --- | --- |
| Dark Eden | 3 | 3,190 | 31 | 9 |
| David Beckham Soccer | 7 | 3,745 | 37 | 14 |
| Godzilla - Domination! | 20 | 29,054 | 105 | 45 |
| Hardcore Pinball | 6 | 16,328 | 117 | 21 |
| Karnaaj Rally | 16 | 27,708 | 37 | 15 |
| Magi Nation | 27 | 35,884 | 46 | 26 |
| Micro Machines | 11 | 16,080 | 34 | 16 |
| Rugrats - I Gotta Go Party | 10 | 6,137 | 28 | 7 |
| The Scorpion King - Sword of Osiris | 21 | 19,771 | 23 | 20 |
| X-Bladez - Inline Skater | 6 | 11,448 | 45 | 16 |

Together 127 songs with 169,345 notes. When copies are joined, 573 different sounds remain: 480 recordings, 29 pulse sounds, 14 waves and 50 noise sounds. 136 of the recordings are in a game's bank but in none of its songs; most of them are sound effects, and they gave the font its telephone, helicopter, applause and gun shot.

Left out: the Shantae demo. Its 20 songs are Godzilla's, and its rip holds the same bank. It served to repair the recordings of the Godzilla rip.

Five rips (David Beckham Soccer, Godzilla, Karnaaj Rally, Rugrats, The Scorpion King) blank every byte their songs do not read, which leaves holes in the recordings. 390 of the recordings were whole, 92 were completed from another game's copy, and short gaps in 96 were drawn from their neighbours.

## How the games use the PSG channels

Measured on the 127 songs. All of them use recordings as well.

| channel | use |
| --- | --- |
| square 1 | in 71 % of the songs, 16,608 notes; harmony 26 %, arpeggio 20 %, chords 18 %, lead 12 % |
| square 2 | in 58 %, 15,045 notes; arpeggio 39 %, lead 26 %, harmony 13 % |
| wave | in 52 %, 12,283 notes; bass 49 %, doubling another part 18 %, arpeggio 12 % |
| noise | in 72 %, 23,658 hits; 20,855 of them short hi-hats on eighths and sixteenths |

Vibrato is practically absent: 2 % of the notes of square 2's leads, none elsewhere.

What that decided:

* The closed hi-hat (42) is the driver's own noise hat, with 12,120 hits in 46 songs of six games. The pedal hat (44) is Magi Nation's noise hat.
* Square Lead is the most used short 50 % pulse (4,090 notes). The most used 25 % pulse (4,640 notes) stands in for a harmonica.
* The seashore is the driver's longest noise, an octave lower.
* The wave channel is mostly a plain soft bass. The recorded synth basses are closer to the reference fonts and are used by the songs in the same place, so they are the synth basses here.

## Choice

Every sound was played at several keys as a finished preset, looped and unlooped, and for the drum keys at 22 pitches each. The results were compared with the ten earlier driver fonts of this repository and 898 freely distributed soundfonts, and then looked at beside three of those fonts.

Ten games are few, and their music is mostly guitars, basses, synths and drums. 49 programs and 20 drum keys therefore have no usable sound of their own, and the nearest one plays (marked `*` in the sound list). They are:

* programs: honky-tonk, harpsichord, music box, vibraphone, dulcimer, church organ, reed organ, harmonica, steel guitar, fretless bass, violin, viola, cello, tremolo strings, synth strings 1, trombone, tuba, muted trumpet, french horn, soprano sax, baritone sax, bassoon, piccolo, recorder, calliope, chiffer lead, all of 89-96, 97-104, koto, kalimba, bagpipe, fiddle, shanai, tinkle bell, woodblock;
* drum keys: high Q, scratch pull, sticks, metronome bell, china, ride bell, tambourine, low bongo, both agogos, cabasa, long whistle, short guiro, claves, both woodblocks, open cuica, both triangles, jingle bell.

Several recordings hold a whole chord or two notes at once. They are not used as instruments, except where that is the point (fifths lead, soundtrack, orchestra hit).

Also left out: recordings longer than 3 seconds that do not loop.

Octaves were checked against the spectrum of the other driver fonts. The tubular bells, steel drums and agogo had their main tones an octave or a semitone away from where a General MIDI file expects them, and are corrected.

**No vibrato is built in.** No preset has vibrato, tremolo or a pitch envelope of its own. The modulation wheel (CC 1) adds vibrato. What was recorded with a sound stays in it, such as the beating of the choir and pads.

## Checks on the finished font

| check | result |
| --- | --- |
| notes heard against the patterns, all songs | 98.5 % of the 101,720 compared notes are at the written key |
| file | no faults, 2.0 MB |
| silent programs or keys | none |
| tuning, notes with a clear pitch | 530, median error 0.7 cents, 99.2 % within 15 cents |
| loudness within 1.5 dB of the reference fonts | 96 % of the programs, 95 % of the drum keys |
| loops | 157; none jumps at its seam |
| 24 test songs, all 128 programs and the drum keys | no clipping, no silence |

The larger tuning readings are the tubular bells, where overtones mislead the test's period method, and single keys of the xylophone and pan flute, whose main tones are right in the spectrum. The bell tree is 5 dB below its reference because it swells slowly.
