# Natsume GM and Quintet GM: General MIDI soundfonts of two GBA sound drivers

Two General MIDI soundfonts, one for the games with the Natsume driver (20 rips) and one for those with the Quintet driver (13 rips), made with the method of the GAX GM Soundfont (`gax/README.md`, last part): for each of the 128 programs and the drum keys 27-87 the best sound of any game. The soundfonts themselves, and every sample, stay out of this repository.

* `seqs.py`: reads the songs of both drivers as notes, straight from their bytecode.
* `capture.py`: plays every song once and records what the sound hardware does during each note.
* `gm/roles.py`: gives every note its sound, true pitch, place in the bar and part in the arrangement (bass, lead, harmony, chords, arpeggio, double, echo, counter, pad).
* `gm/psguse.py`: how the pulse, wave and noise channels are used (below).
* `gm/sounds.py`: the different sounds of the games (Natsume 537: 456 recordings, 21 pulse, 27 wave, 33 noise; Quintet 704: 438 recordings, 206 pulse, 52 wave, 8 noise), with their envelopes and pitches from the songs.
* `gm/soundbank.py`: one soundfont per game from them, the source of the picks. A PSG instrument has a band-limited recording every few keys, so that its duty switch and pitch slide take the same time on every note.
* `gm/onefont_natsume.json`, `gm/onefont_quintet.json`: the picks. Build: `python3 gax/gm/onefont.py <folder of soundbank.py> <out> port/natq_sf/gm/onefont_natsume.json` (or `…_quintet.json`).

## How the games use the PSG channels

Measured on every song: 586 Natsume songs with 393,738 notes and 479 Quintet songs with 477,405 notes.

| channel | Natsume | Quintet |
| --- | --- | --- |
| square 1 | in 94 % of the songs; harmony 32 %, chords 19 %, arpeggio 16 %, lead 14 %; mostly 25 % duty | in 99 %; chords 22 %, harmony 21 %, echo 16 %, lead 14 %; often a duty switch after 2-5 frames |
| square 2 | in 96 %; bass 49 % (50 % duty), lead 15 % (25 % duty) | in 96 %; lead 29 %, chords 24 %, harmony 20 % |
| wave | in 93 %; harmony 24 %, lead 20 %, arpeggio 15 %, chords 14 %, bass 14 %; one wave shape is 83-91 % of it | in 94 %; bass 80 %; one wave shape is 76 % of it |
| noise | in 54 %; 96 % of the hits are hi-hats | in 6 %; hi-hats, and a snare on beats 2 and 4, mostly in Dino Device |

What that decided:
* Natsume's closed, pedal and open hi-hats (42, 44, 46) are noise sounds. The noise closed hat has 27,947 hits in 238 songs, all recorded ones together under 8,000. Some recorded hats are closer to the reference fonts, but they are not what the games play.
* Quintet's open hi-hat is a noise sound too. The Quintet recordings that sound like a tambourine or shaker are played as closed hats (steady eighths and sixteenths around the snare), so they are the closed and pedal hats.
* Square Lead is each driver's most used 50 % pulse, Saw Lead a wave. Quintet's Synth Bass 2 is the driver's main wave bass (21,912 notes).

## Choice

Every sound was played at several keys and compared with 243 freely distributed General MIDI soundfonts, and then looked at; octaves, and semitones for drums, were tried around the pitch the games use. An instrument's own sound goes before a stand-in unless the stand-in is clearly closer. Without a usable sound of their own in any game, and so with the nearest one (marked `*` in the sound list): Natsume 33 programs and 24 drum keys, Quintet 52 programs and 24 drum keys. Recordings over 3 seconds without a ping-pong loop are left out.

**No vibrato is built in.** No preset has vibrato, tremolo or a pitch envelope of its own. The modulation wheel (CC 1) adds vibrato, some 40 cents deep at full wheel.

**Drums.** Neither driver bends the pitch of a recorded drum, so no bend had to go into a sample.

**Effects made of game sounds.** Bird, telephone (Natsume), helicopter, applause (Quintet), vibraslap (Natsume), mute cuica (Quintet) and bell tree are one hit of a game repeated at different pitches (`repeat` in the picks: seconds between hits, then the semitones). Quintet's reverse cymbal is a cymbal played backwards.

## Checks on the finished fonts

| | Natsume GM | Quintet GM |
| --- | --- | --- |
| file | no faults, 5.3 MB | no faults, 2.2 MB |
| silent programs or keys | none | none |
| tuning, notes with a clear pitch | 946, median error 1.0 cent, 98.3 % within 15 cents | 962, median error 1.3 cents, 99.6 % within 15 cents |
| loudness within 1.5 dB of the reference fonts | 99 % of the programs, 92 % of the drum keys | 100 %, 98 % |
| 24 test songs | no clipping, no silence | no clipping, no silence |

Known limits: the attack of Natsume's pianos is up to 20 cents sharp in the lowest octaves, as in the recordings. The clavinet, tuba, shamisen, shanai, bagpipe, cuicas and scratches are only roughly like the real ones in both fonts, and in Quintet GM the tubular bells too. No Quintet game has a usable recording of a sax, clarinet, cello, or nylon, steel or jazz guitar.
