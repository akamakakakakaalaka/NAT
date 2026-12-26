# Krawall GM: a General MIDI soundfont of the Krawall GBA sound driver

One General MIDI soundfont made of the sounds of 57 Game Boy Advance games that use Krawall, Sebastian Kienzl's XM and S3M player, with the method of the other fonts here (`gax/README.md`, last part, and the `README.md` of `port/natq_sf`, `port/adream_sf`, `port/bbrown_sf`, `port/gun_sf`, `port/rare_sf` and `port/engsw_sf`): for each of the 128 programs and the drum keys 27-87 the best sound of all games. The soundfont itself, and everything else that holds game data, is not in this repository.

* `bank.py`: finds and reads the modules, instruments and samples in a ROM. Its text describes the format.
* `capture.py`: plays every song once and reads the notes from the running player and its mixer.
* `unreached.py`: finds recordings in parts of a module that no song ever plays, and makes those parts playable for `capture.py`.
* `gather.py`: joins the games to one body of songs; copies of a recording count as one. Its output goes through `port/natq_sf/gm/` (sounds, soundbank).
* `gm/onefont_krawall.json`: the picks. Build: `python3 gax/gm/onefont.py <folder of soundbank.py> <out> port/krawall_sf/gm/onefont_krawall.json`.

## The driver

Everything is a recording, 8 bit, mixed at 16,384 Hz in all 57 games, on up to 32 voices. The player does not use the PSG for music, so there are no chip instruments to study. A module keeps the note, instrument, volume and effect columns of the tracker file it was made from, and can use XM instruments with volume and pan envelopes, fade-out and vibrato.

Three pattern formats exist. The first releases (Digimon Racing, Harry Potter and the Prisoner of Azkaban, Lemony Snicket, The Third Age, Robots, The Urbz) differ from the later published version in the row count and in the note bytes, and keep the player's state in another order. `bank.py` and `capture.py` read all of them.

## Games

| game | songs | notes | recordings | picks in the font |
| --- | --- | --- | --- | --- |
| 007 - Everything or Nothing | 26 | 26,528 | 102 | 3 |
| Agent Hugo - Roborumble | 5 | 5,875 | 71 | 19 |
| Babar to the Rescue | 5 | 2,693 | 61 | 7 |
| Bee Game | 10 | 9,588 | 17 | 2 |
| Best Friends - My Horse | 2 | 1,117 | 4 | 0 |
| Big Mutha Truckers | 14 | 27,663 | 52 | 3 |
| Bionicle Heroes | 28 | 54,174 | 51 | 1 |
| Bratz - Babyz | 3 | 1,642 | 6 | 0 |
| Bratz - Forever Diamondz | 5 | 2,053 | 10 | 1 |
| Bratz - The Movie | 8 | 1,461 | 12 | 4 |
| Care Bears - The Care Quest | 10 | 12,033 | 31 | 3 |
| Cocoto - Kart Racer | 16 | 35,187 | 82 | 4 |
| Cocoto - Platform Jumper | 13 | 16,764 | 50 | 2 |
| Crash of the Titans | 37 | 40,594 | 135 | 16 |
| Digimon Racing | 20 | 33,480 | 68 | 1 |
| Dora the Explorer - Dora's World Adventure! | 5 | 6,086 | 54 | 5 |
| Eragon | 27 | 18,011 | 40 | 3 |
| Franklin the Turtle | 15 | 8,613 | 28 | 2 |
| Franklin's Great Adventures | 15 | 11,269 | 46 | 3 |
| Harry Potter and the Order of the Phoenix | 21 | 12,950 | 53 | 2 |
| Harry Potter and the Prisoner of Azkaban | 52 | 26,290 | 69 | 3 |
| Hugo - Bukkazoom! | 4 | 3,752 | 44 | 2 |
| Ice Age 2 - The Meltdown | 14 | 10,486 | 27 | 1 |
| Juka and the Monophonic Menace | 24 | 17,110 | 99 | 10 |
| Koala Brothers - Outback Adventures | 2 | 6,730 | 38 | 1 |
| LEGO Star Wars - The Video Game | 11 | 8,875 | 38 | 1 |
| LEGO Star Wars II - The Original Trilogy | 26 | 9,776 | 81 | 3 |
| Lemony Snicket's A Series of Unfortunate Events | 21 | 12,898 | 40 | 6 |
| Let's Ride! - Dreamer | 3 | 12,033 | 12 | 3 |
| Let's Ride! - Friends Forever | 2 | 1,117 | 4 | 0 |
| M&M's - Break' Em | 22 | 22,999 | 17 | 0 |
| Marvel - Ultimate Alliance | 6 | 2,183 | 18 | 0 |
| Pippa Funnell 2 | 3 | 12,033 | 13 | 0 |
| Pirates of the Caribbean - Dead Man's Chest | 19 | 13,362 | 34 | 2 |
| Pixeline i Pixieland | 1 | 872 | 16 | 1 |
| Postman Pat and the Greendale Rocket | 18 | 11,288 | 28 | 0 |
| Premier Action Soccer | 7 | 4,614 | 41 | 0 |
| Princess Natasha - Student, Secret Agent, Princess | 11 | 10,143 | 51 | 0 |
| Puppy Luv - Spa and Resort | 7 | 5,551 | 132 | 21 |
| Racing Fever | 1 | 1,745 | 8 | 0 |
| Robots | 24 | 25,028 | 31 | 2 |
| Scurge - Hive | 40 | 33,707 | 63 | 7 |
| Shamu's Deep Sea Adventures | 14 | 26,364 | 100 | 2 |
| Shrek - Super Slam | 24 | 28,775 | 74 | 0 |
| Street Racing Syndicate | 10 | 31,846 | 52 | 3 |
| The Chronicles of Narnia - The Lion, the Witch and the Wardrobe | 39 | 22,473 | 71 | 4 |
| The Land Before Time - Into the Mysterious Beyond | 15 | 20,411 | 42 | 2 |
| The Legend of Spyro - The Eternal Night | 31 | 39,670 | 41 | 2 |
| The Lord of the Rings - The Third Age | 23 | 21,546 | 43 | 4 |
| The Sims | 37 | 43,273 | 126 | 1 |
| The Sims - Bustin' Out | 81 | 28,813 | 130 | 0 |
| The Sims 2 | 32 | 31,298 | 162 | 9 |
| The Urbz - Sims in the City | 51 | 51,071 | 158 | 9 |
| Uno - Free Fall | 6 | 13,899 | 40 | 3 |
| Uno 52 | 6 | 13,899 | 40 | 0 |
| Word Safari - The Friendship Totems | 26 | 11,938 | 205 | 4 |
| Zoey 101 | 6 | 1,922 | 21 | 2 |

Together 1,004 songs with 967,571 notes. When copies are joined, 2,646 different sounds remain. The font uses sounds of 44 games.

Left out:

* The set named The Lord of the Rings - The Return of the King. Its rip holds the ROM of The Third Age, which is in the list.
* 83 songs that repeat another one of the same game, and 2 streamed recordings (Premier Action Soccer, Scurge).

Some games share all or most of their music: Uno - Free Fall and Uno 52, Best Friends - My Horse and Let's Ride! - Friends Forever, Pippa Funnell 2 and Let's Ride! - Dreamer. A sound they share is listed under one of them.

44 recordings in 5 games are in parts of modules that no song reaches. 28 such parts were made playable, and 17 of them added something, mostly in The Sims - Bustin' Out. The one of The Urbz did not start.

## Choice

Every sound was played at several keys and compared with 243 freely distributed General MIDI soundfonts, and then looked at. 14 programs and 2 drum keys have no usable sound of their own in any game, so the nearest one plays (marked `*` in the sound list): reed organ, strings 2, alto sax, chiffer lead, bowed glass, metal pad, soundtrack, atmosphere, star theme, sitar, shanai, woodblock, fret noise, telephone, high Q and metronome bell.

Many modules store a whole chord as one recording. Such a recording can score well and is still wrong as an instrument, because every note played becomes a chord. All sounds were searched for several notes at once. Fifths Lead and Soundtrack are recordings with a true fifth, as they should be; two better-scoring candidates for Fifths Lead were major chords and are not used.

Also left out: recordings longer than 3 seconds that do not loop.

Roots were checked against the spectrum: the main tone of Crystal lies seven semitones above the root measured first, and is corrected. The one sound that could be a bowed glass starts every note 2.5 semitones flat and wavers in pitch, so a soft pad stands in for it.

**No vibrato is built in.** No preset has vibrato, tremolo or a pitch envelope of its own. The modulation wheel (CC 1) adds vibrato, some 40 cents deep at full wheel. What was recorded with a sound stays in it: the rotary speaker of the rock organ, the bowing of the tremolo strings, the beating of the choirs and pads.

## Checks on the finished font

| check | result |
| --- | --- |
| notes heard against the patterns, up to 3 songs of each game | every heard note is a written one; 95-100 % of the written notes are heard in nearly all songs (the others jump back early, or their module holds several songs) |
| file | no faults, 3.4 MB |
| silent programs or keys | none |
| tuning, notes with a clear pitch | 957, median error 1.2 cents, 95.3 % within 15 cents |
| loudness within 1.5 dB of the reference fonts | 99 % of the programs, 93 % of the drum keys |
| loops | 113; two hold no whole number of waves, both as in the game (44 and 59 waves long) |
| 24 test songs | no clipping, no silence |

Most of the larger tuning readings are bells and pads (glockenspiel, tinkle bell, crystal, fantasia), where overtones mislead the test's period method; a spectrum shows their main tones within 10 cents. The recorder is up to 19 cents sharp on its lowest keys, and the goblin pad wavers by some 25 cents, which is in the recording. The square click is 7 dB below the other drums and the castanets are 4 dB below, because their peaks are already at the limit.
