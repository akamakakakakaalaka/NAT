# MusyX GM: a General MIDI soundfont of the MusyX GBA sound driver

One General MIDI soundfont made of the sounds of Game Boy Advance games that use Factor 5's MusyX sound driver, with the method of the other fonts here (`port/gbass_sf/README.md` and those it names): for each of the 128 programs and the drum keys 27-87 the best sound of all games. The soundfont itself, and everything else that holds game data, is not in this repository.

* `cap.c`: runs a (mini)GSF on mGBA and writes what every voice plays after every video frame, read from the driver's memory. It is built next to `tools/gsf2wav.c`.
* `capture.py`: runs every song of a folder of GSF sets through `cap` and joins the frames into notes.
* `samples.py`: finds the MusyX projects of a ROM image and lists their samples.
* `gather.py`: joins the games to one body of songs, adds the samples that no song plays, and hands over to `port/gun_sf/gather.py`. Its output goes through `port/natq_sf/gm/` (sounds, soundbank).
* `gm/onefont_musyx.json`: the picks. Build: `python3 gax/gm/onefont.py <folder of soundbank.py> <out> port/musyx_sf/gm/onefont_musyx.json`.

## The driver

A game's sound data is a project: tables of sound macros, instruments and songs, and a directory of samples. A sample is 8 bit with its own rate, base key and loop. Up to 28 DirectSound voices are mixed in software, and the four sound channels of the Game Boy play beside them. There is no song reader here: the notes are what the running driver played, frame by frame, with the volume course of every voice.

## Games

75 games, 1,333 songs, about 1.50 million notes captured, about 321,000 of them on the four sound channels. The driver's state was found in every song. Regional versions of one game are counted as separate games. After copies of a recording are joined, 5,635 sounds remain: 5,234 recordings, 326 waves, 45 noise settings and 30 pulse settings. Well over half of the recordings are never played by a song: sound effects, speech and instruments left in the banks. They were taken in too, and gave the font many effects and drum keys.

| game | songs | notes | recordings played | picks in the font |
| --- | --- | --- | --- | --- |
| Ace Lightning [ALXP] | 22 | 59,836 | 22 | 4 |
| Adventures of Jimmy Neutron Boy Genius, The - Jet Fusion [BJNE] | 32 | 26,059 | 39 | 4 |
| Animaniacs - Hollywood Hypnotics (Prototype) [AGBJ] | 16 | 18,785 | 17 | 2 |
| BattleBots - Beyond the BattleBox [ABEE] | 19 | 19,913 | 70 | 2 |
| BattleBots - Design & Destroy [BBDE] | 18 | 19,919 | 68 | 0 |
| Carrera Power Slide [AEDP] | 9 | 11,153 | 12 | 0 |
| Cross Town Heroes [ARQE] | 4 | 7,203 | 30 | 1 |
| Dave Mirra Freestyle BMX 2 [AX2E] | 11 | 18,905 | 72 | 3 |
| Dinotopia - The Timestone Pirates [AD3E] | 9 | 8,846 | 19 | 3 |
| Dora the Explorer - Super Spies [BERE] | 7 | 21,954 | 18 | 6 |
| Dora the Explorer - The Search for the Pirate Pig's Treasure [AERE] | 9 | 20,615 | 20 | 8 |
| Dragon Tales - Dragon Adventures [BD9E] | 7 | 10,128 | 4 | 1 |
| Dragon's Rock [BJDP] | 8 | 11,286 | 18 | 4 |
| ESPN X-Games Skateboarding [AXSE] | 5 | 10,059 | 38 | 0 |
| Fairly OddParents!, The - Shadow Showdown [BF2E] | 77 | 71,225 | 42 | 10 |
| Flintstones, The - Big Trouble in Bedrock [AFSE] | 15 | 19,278 | 23 | 4 |
| Frogger's Adventures - Temple of the Frog [AFRE] | 21 | 19,558 | 34 | 1 |
| Frogger's Adventures 2 - The Lost Wand [AFBE] | 37 | 33,869 | 51 | 6 |
| Frogger's Journey - The Forgotten Relic [BFJE] | 48 | 62,262 | 78 | 6 |
| Go! Go! Beckham! - Adventure on Soccer Island [AGQP] | 29 | 29,096 | 13 | 2 |
| Green Eggs and Ham by Dr. Seuss [BUSE] | 22 | 9,772 | 17 | 3 |
| Heidi - The Game [BHJP] | 7 | 5,673 | 14 | 2 |
| Horsez [BHUE] | 3 | 4,815 | 17 | 0 |
| I Spy Challenger! (A4CE) | 27 | 27,039 | 21 | 4 |
| Island Xtreme Stunts [AXTE] | 11 | 46,710 | 3 | 2 |
| Jonny Moseley Mad Trix [AJME] | 5 | 14,051 | 40 | 1 |
| Jurassic Park III - The DNA Factor [ADNE] | 22 | 15,069 | 29 | 5 |
| Konami Collector's Series- Arcade Advanced [AKCE] | 86 | 25,931 | 52 | 2 |
| Konami Collector's Series- Arcade Advanced [AKCJ] | 86 | 25,931 | 52 | 0 |
| Konami Collector's Series- Arcade Advanced [AKCP] | 86 | 26,084 | 52 | 0 |
| LEGO Island 2 - The Brickster's Revenge [AL2E] | 17 | 18,461 | 20 | 3 |
| LEGO Racers 2 [ALRE] | 31 | 34,167 | 33 | 7 |
| Lady Sia [ALDE] | 12 | 33,096 | 43 | 3 |
| Land Before Time, The [ALAE] | 20 | 15,345 | 21 | 2 |
| Lea - Passion Veterinaire [BQTP] | 2 | 2,814 | 4 | 0 |
| Legends of Wrestling II [A2LE] | 4 | 16 | 3 | 2 |
| Let's Ride! - Sunshine Stables (B34E) | 3 | 5,524 | 10 | 0 |
| Little League Baseball 2002 [ALCE] | 10 | 7,701 | 11 | 4 |
| MLB SlugFest 2004 [A5ME] | 14 | 2,347 | 23 | 3 |
| MX 2002 Featuring Ricky Carmichael [A2XE] | 6 | 22,864 | 9 | 0 |
| Mary-Kate and Ashley - Girls Night Out [AKSE] | 36 | 36 | 1 | 0 |
| Mary-Kate and Ashley - Sweet 16 - Licensed to Drive [AAYE] | 5 | 9,056 | 27 | 2 |
| Monster Jam - Maximum Destruction [AJAE] | 11 | 4,527 | 25 | 0 |
| Motocross Maniacs Advance [AMRE] | 24 | 47,684 | 90 | 4 |
| Muppet Pinball Mayhem [AMWE] | 5 | 25,359 | 32 | 1 |
| Nancy Drew - Message in a Haunted Mansion [ANDE] | 8 | 4,390 | 4 | 0 |
| No Rules - Get Phat [AGPE] | 11 | 2,145 | 53 | 0 |
| Ottifanten Pinball [BOFD] | 2 | 3,406 | 8 | 1 |
| Paard & Pony - Mijn Manege [BPVP] | 3 | 5,532 | 10 | 0 |
| Paws & Claws - Pet Resort (BURE) | 1 | 2,178 | 3 | 0 |
| Paws & Claws - Pet Vet [BQVP] | 3 | 5,475 | 16 | 2 |
| Phil of the Future [BFXE] | 19 | 23,145 | 25 | 1 |
| Pink Panther - Pinkadelic Pursuit [APEE] | 6 | 13,005 | 19 | 3 |
| Ratatouille [BNLE] | 16 | 23,332 | 32 | 6 |
| Ready 2 Rumble Boxing - Round 2 [AR2E] | 6 | 7,485 | 15 | 2 |
| Rescue Heroes - Billy Blazes! [AQHE] | 18 | 23,113 | 40 | 1 |
| Rocket Power - Beach Bandits [AR4E] | 17 | 29,526 | 51 | 2 |
| Rocket Power - Dream Scheme [ARKE] | 9 | 20,908 | 39 | 0 |
| Rugrats - Castle Capers [ARGE] | 15 | 22,097 | 33 | 4 |
| Rugrats - Go Wild [A5WE] | 6 | 7,930 | 40 | 6 |
| Scooby-Doo and the Cyber Chase [ASDE] | 8 | 23,867 | 16 | 2 |
| Sea Trader - Rise of Taipan [ALJE] | 18 | 6,564 | 12 | 4 |
| Shrek - Swamp Kart Speedway [AS4E] | 5 | 10,594 | 19 | 3 |
| Soccer Mania [ALSE] | 13 | 14,247 | 16 | 4 |
| Spirit - Stallion of the Cimarron - Search for Homeland [AC6E] | 13 | 5,184 | 10 | 1 |
| Star Wars - The New Droid Army [A2WE] | 17 | 5,497 | 41 | 1 |
| Super Duper Sumos [BDPE] | 17 | 18,931 | 19 | 2 |
| Tiny Toon Adventures - Wacky Stackers [AWSE] | 18 | 27,885 | 28 | 3 |
| Tom and Jerry in Infurnal Escape [AIFE] | 12 | 7,215 | 10 | 3 |
| Trollz - Hair Affair! [BT6E] | 15 | 29,684 | 39 | 3 |
| Turok - Evolution [AT4E] | 28 | 86,917 | 56 | 4 |
| Urban Yeti! [AYIE] | 14 | 30,779 | 73 | 3 |
| Wild Thornberrys, The - Chimp Chase [AWTE] | 15 | 27,425 | 77 | 4 |
| WinX Club - Quest for the Codex [BWVE] | 21 | 42,995 | 76 | 7 |
| WinX Club - Quest for the Codex [BWVP] | 21 | 42,995 | 76 | 0 |

## Choice

Every sound was played as a finished preset and scored by a small classifier and by how near it is to reference notes of the same slot (from the earlier driver fonts of this repository and freely distributed soundfonts). The best ones of each slot were tried again with changes (pitch, made to loop, reversed) and then looked at beside three of the earlier fonts (Krawall, GAX, Rare). At the end the finished presets were checked for the octave that really sounds, against FluidR3 GM and MuseScore General, and for sounds that are really chords; that took out a bassoon that played thirds, a distortion guitar and a church organ that played fifths, and a bagpipe three octaves high.

The font draws on 58 of the 75 games. **10 programs and one drum key have no usable sound of their own, and the nearest one plays** (marked `*` in the sound list): reed organ, viola, cello, soprano sax, metal pad, shanai, tinkle bell, agogo, fret noise, breath noise and high Q. Many picks are thin: the games hold short samples at low rates, and several effects (bird, telephone, helicopter, applause, seashore, gun shot) are the nearest noise of their kind in the banks, named for the slot they fill, not for what the game called them. The names in the list are this work's own: the sets carry none.

Left out: recordings longer than 3 seconds that do not loop.

Drum keys 43 and 45 take their tom untrimmed from the game's preset bank (slot `[bank, preset, 60]`): I Spy Challenger! plays that recording only in short notes, which would otherwise cut it to about two thirds of its length.

**No vibrato is built in.** The modulation wheel (CC 1) adds it. What was recorded with a sound stays in it.

## Checks

| check | result |
| --- | --- |
| driver state found | 1,333 of 1,333 songs |
| file | no faults, 3.9 MB |
| silent programs or keys | none of 701 notes |
| tuning, notes with a clear pitch | 543; 96.7 % within 15 cents, 98.7 % within 30 |
| loudness against the reference fonts | 80 % within 1.6 dB |
| 24 test songs, all 128 programs and the drum keys | no clipping, no silence |

The notes furthest off are misreadings of the pitch meter (bells with uneven partials, high keys of a guitar and of the distortion guitar): their strongest partial is in tune. Some sounds measure an octave low because they carry a partial an octave under the key (organ drawbars, pads, the fifths lead), as the reference fonts do.
