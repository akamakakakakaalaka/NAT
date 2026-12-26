# Engine Software GM: a General MIDI soundfont of the Engine Software GBA sound driver

One General MIDI soundfont made of the sounds of 75 Game Boy Advance games that use Engine Software's sound driver, with the method of the other fonts here (`gax/README.md`, last part, and the `README.md` of `port/natq_sf`, `port/adream_sf`, `port/bbrown_sf`, `port/gun_sf` and `port/rare_sf`): for each of the 128 programs and the drum keys 27-87 the best sound of all games. The soundfont itself, and every sample, stays out of this repository.

* `bank.py`: finds and reads the music banks in a ROM. The format was worked out from the games themselves; its text describes it.
* `host.py`: puts the music of every game on one running driver, so that ROMs without a rip can be read like the others.
* `capture.py`: plays every song once and reads the notes from the voice records of the running mixer.
* `gather.py`: joins the games (from one or several files of `capture.py`) to one body of songs; copies of a recording count as one. Its output goes through `port/natq_sf/gm/` (sounds, soundbank).
* `gm/onefont_engsw.json`: the picks. Build: `python3 gax/gm/onefont.py <folder of soundbank.py> <out> port/engsw_sf/gm/onefont_engsw.json`.

## The driver

It plays modules that are close to FastTracker 2's XM: patterns with note, instrument, volume, effect and parameter, instruments with volume and pan envelopes, fade-out, relative note and fine tuning. Everything is a recording, mixed at 13,378 Hz on up to 18 voices. It never writes to the PSG: a check of 77 songs from 8 rips found no square, wave or noise channel. So there is no use of the PSG to measure, and the square and saw leads of the font are recordings of such tones.

A bank holds no absolute address, so a bank of one game plays on the driver of another. `host.py` uses that: 77 banks of 75 games play on the driver of Ty the Tasmanian Tiger 2. Compared with rips of the games' own drivers, Ty 2 and Ty 3 sound the same (0.99-1.00). Some games with an older build of the driver (Bionicle, James Pond, Spirits & Spells) run about 2 % off in tempo there; their notes are the same. Kong - The Animated Series has a build of its own that mixes at only 5,734 Hz, and its bank holds a leftover song with speed 0; on Ty 2 its music plays at the same pitch and speed, only clearer.

## Games

| game | songs | notes | recordings | picks in the font |
| --- | --- | --- | --- | --- |
| Activision Anthology | 4 | 8,875 | 60 | 1 |
| Agassi Tennis Generation | 1 | 733 | 7 | 0 |
| American Idol | 8 | 5,001 | 48 | 0 |
| Animaniacs - Lights, Camera, Action! | 8 | 6,598 | 35 | 5 |
| Army Men - Turf Wars | 4 | 1,701 | 13 | 1 |
| Avatar - The Last Airbender | 17 | 27,314 | 47 | 5 |
| Avatar - The Last Airbender - The Burning Earth | 14 | 15,021 | 21 | 3 |
| Backyard Basketball | 4 | 1,458 | 30 | 0 |
| Backyard Hockey | 11 | 3,539 | 37 | 1 |
| Backyard Sports - Basketball 2007 | 4 | 2,808 | 28 | 2 |
| Barbie Horse Adventures - Blue Ribbon Race | 3 | 1,374 | 3 | 0 |
| Barnyard | 13 | 15,357 | 35 | 4 |
| Bionicle | 7 | 7,178 | 23 | 0 |
| Black Sigil | 35 | 36,964 | 103 | 14 |
| BMX Trick Racer | 6 | 3,764 | 12 | 1 |
| Bookworm | 1 | 4,722 | 23 | 3 |
| Bratz | 15 | 30,960 | 67 | 1 |
| Butt-Ugly Martians - B.K.M. Battles | 12 | 24,258 | 98 | 3 |
| Cartoon Network Block Party | 16 | 17,334 | 42 | 3 |
| Cartoon Network Speedway | 13 | 12,459 | 35 | 1 |
| Cinderella - Magical Dreams | 16 | 1,554 | 59 | 0 |
| CT Special Forces 3 | 12 | 4,869 | 66 | 0 |
| Dr. Muto | 9 | 11,223 | 49 | 1 |
| Dragon Ball Z - Taiketsu | 9 | 36,086 | 66 | 4 |
| Duel Masters - Sempai Legends | 16 | 7,337 | 37 | 0 |
| Fear Factor - Unleashed | 8 | 2,624 | 19 | 1 |
| FightBox | 2 | 2,657 | 30 | 0 |
| Flashback Legends | 1 | 1,943 | 6 | 2 |
| Gauntlet + Rampart | 2 | 1,063 | 31 | 2 |
| The Haunted Mansion | 7 | 2,220 | 29 | 2 |
| High School Musical - Livin' the Dream | 18 | 17,049 | 40 | 0 |
| Hot Wheels - All Out | 2 | 3,528 | 29 | 1 |
| James Pond | 7 | 5,668 | 21 | 1 |
| Kong - The Animated Series | 15 | 11,443 | 32 | 2 |
| The Legend of Spyro - A New Beginning | 7 | 4,081 | 90 | 4 |
| Looney Tunes - Back in Action | 11 | 10,663 | 57 | 6 |
| Math Patrol - The Kleptoid Threat | 5 | 4,188 | 14 | 1 |
| Max Payne | 4 | 1,733 | 18 | 1 |
| Mazes of Fate | 35 | 39,006 | 82 | 20 |
| Mission Impossible - Operation Surma | 7 | 7,133 | 10 | 0 |
| Moto Racer Advance | 8 | 7,081 | 24 | 1 |
| Mr Nutz | 18 | 11,336 | 22 | 1 |
| Mucha Lucha! - Mascaritas of the Lost Code | 10 | 9,518 | 33 | 0 |
| The Muppets - On with the Show! | 15 | 9,347 | 25 | 2 |
| Nicktoons - Attack of the Toybots | 7 | 9,249 | 51 | 3 |
| Nicktoons - Battle for Volcano Island | 12 | 21,150 | 37 | 3 |
| Piglet's Big Game | 15 | 4,751 | 18 | 1 |
| Pirates of the Caribbean - The Curse of the Black Pearl | 12 | 6,334 | 33 | 1 |
| Premier Manager 2003-04 | 3 | 2,227 | 18 | 2 |
| Robot Wars - Extreme Destruction | 7 | 5,336 | 29 | 1 |
| Rocky | 4 | 3,962 | 21 | 1 |
| The Santa Clause 3 - The Escape Clause | 12 | 7,793 | 18 | 1 |
| SEGA Arcade Gallery | 26 | 31,937 | 70 | 7 |
| Sitting Ducks | 7 | 3,323 | 33 | 0 |
| A Sound of Thunder | 3 | 1,088 | 11 | 0 |
| Spirits & Spells | 3 | 3,647 | 10 | 0 |
| Spy Muppets - License to Croak | 15 | 12,604 | 22 | 4 |
| Star Wars - Flight of the Falcon | 12 | 9,565 | 44 | 5 |
| Super Bubble Pop | 9 | 37,318 | 92 | 4 |
| Super Collapse! II | 3 | 288 | 17 | 0 |
| Terminator 3 - Rise of the Machines | 16 | 14,531 | 32 | 2 |
| Three Tribes | 2 | 5,848 | 39 | 12 |
| Titeuf - Mega Compet | 19 | 10,844 | 22 | 1 |
| Titeuf - Ze Gag Machine | 12 | 10,617 | 28 | 0 |
| Ty the Tasmanian Tiger 2 - Bush Rescue | 10 | 30,120 | 82 | 13 |
| Ty the Tasmanian Tiger 3 - Night of the Quinkan | 9 | 11,746 | 50 | 3 |
| VeggieTales - LarryBoy and the Bad Apple | 10 | 7,115 | 74 | 4 |
| Wade Hixton's Counter Punch | 14 | 11,716 | 21 | 2 |
| Wakeboarding Unleashed Featuring Shaun Murray | 4 | 153 | 65 | 0 |
| Whac-A-Mole | 8 | 10,634 | 150 | 6 |
| Winnie the Pooh's Rumbly Tumbly Adventure | 10 | 2,413 | 10 | 0 |
| WinX Club | 15 | 11,283 | 98 | 10 |
| XS Moto | 4 | 1,963 | 9 | 0 |
| xXx | 14 | 12,392 | 30 | 0 |
| Yars' Revenge + Asteroids + Pong | 3 | 4,792 | 27 | 3 |

Together 740 songs with 747,507 notes. When copies are joined, 2,667 different sounds remain. The font uses sounds of 54 games.

Left out: 22 songs that are streamed recordings with little or nothing played over them (13 in American Idol, 4 in Cinderella, 2 in Super Collapse! II, one each in High School Musical, Max Payne and Rocky) and 4 songs that repeat another one of the same game. The file read for CT Special Forces 3 is cut off at 7.48 of 8 MB, but its music bank is complete.

Known to use the driver, but with no file to read: Drome Racers, FIFA 2005, Madden NFL 2005, Scrabble. FIFA 2004 has streamed music only.

Strawberry Shortcake - Summertime Adventure (special edition) carries the driver, but no music for it. The code belongs to the video player of the episode on the cartridge; the game itself has another sound system. No bank was found at any byte of the ROM, and the driver's bank pointer stayed empty through the menu, the video and the game.

## Choice

Every sound was played at several keys and compared with 243 freely distributed General MIDI soundfonts, and then looked at. 10 programs and 2 drum keys have no usable sound of their own in any game, so the nearest one plays (marked `*` in the sound list): synth brass 2, soprano sax, bowed glass, metal pad, ice rain, soundtrack, brightness, star theme, shanai, fret noise, high Q and long whistle.

Many modules store whole chords as one recording to save voices. Such a recording can score well on a single key and is still wrong as an instrument, because every note played becomes a chord. So all sounds were searched for several notes at once. Eight sounds of Kong and Spyro that look like pads are such chords, or two notes a fifth apart, and are left out. Fifths Lead is a recording with a true fifth and no third.

Also left out: recordings longer than 3 seconds that do not loop, and recordings of whole beats.

### Kong and Spyro against the first font

The first version of the font was made without Kong - The Animated Series and The Legend of Spyro - A New Beginning. Each of their sounds that suits a program or key was then tested against the sound the first font had there. Both were played by the same synth and compared with every reference font that has the slot. A new sound went in only if it is the right kind of sound, has the better score, and is nearer to the majority of the reference fonts. The untouched programs measured beside them came out identical.

| slot | first font | now | score | reference fonts nearer to the new one | distance to two reference recordings |
| --- | --- | --- | --- | --- | --- |
| 50 Strings 2 | CT Special Forces 3 | Kong | 1.08 → 1.25 | 65 % | 8.2 → 7.1 dB |
| 55 Synth Voice | Cartoon Network Block Party | Spyro | 0.84 → 1.17 | 61 % | 9.9 → 8.3 dB |
| 64 Synth Brass 2 `*` | Bookworm | Spyro (a French horn) | 0.61 → 0.81 | 90 % | 8.2 → 6.1 dB |
| 92 Space Voice | Flashback Legends | Spyro | 1.01 → 1.06 | 64 % | 8.1 → 7.2 dB |
| 109 Kalimba | Three Tribes | Spyro | 0.77 → 1.62 | 90 % | 2.7 → 1.4 dB |
| key 33 Metronome | Cartoon Network Block Party | Kong | 0.76 → 1.04 | 75 % | 0.7 → 0.6 dB |

Synth Brass 2 is the exception to "right kind of sound": the first one had an audible loop fault, so a horn stands in. Of the finalists, these lost and the first font's sounds stay: Kong's strings as Viola (a group, not a solo), and Spyro choirs or Kong's marimba as Voice Lead, Warm Pad, Halo Pad and Open Surdo (another kind of sound). On notes held for five seconds the new sounds are in tune within 3 cents.

**No vibrato is built in.** No preset has vibrato, tremolo or a pitch envelope of its own. The modulation wheel (CC 1) adds vibrato, some 40 cents deep at full wheel. What was recorded with a sound stays in it: the rotary speaker of the rock organ, the bowing of the tremolo strings, the beating of the choirs.

## Checks on the finished font

| check | result |
| --- | --- |
| notes heard against the patterns, all 75 games | the same, apart from written notes that name an empty instrument |
| file | no faults, 3.8 MB |
| silent programs or keys | none |
| tuning, notes with a clear pitch | 975, median error 1.3 cents, 96.2 % within 15 cents |
| loudness within 1.5 dB of the reference fonts | 100 % of the programs, 98 % of the drum keys |
| 24 test songs | no clipping, no silence |

Most of the larger readings are bells and bars (glockenspiel, xylophone, tubular bells, tinkle bell), where overtones mislead the test's period method; a spectrum shows their main tones within 7 cents. The whistle is up to 21 cents flat on its low keys and 10 sharp on its high ones. The side stick is a very short click and stays 4 dB below the other drums, because its peak is already at the limit.
