# Which MP2000 game is closest to Konami's GUN GBA sound driver, 2001–2003 family, in the songs it plays with both PSG and PCM?

**Mega Man Battle Network [Battle Network Rockman EXE]** (2001, Capcom Production Studio 2) is the closest of 347 MP2000 games, overall distance **0.74**. Next: Tekken Advance (2001) 0.83; Sonic Advance (2001) 0.85; Rockman EXE 4.5 - Real Operation (2004) 0.88; Sonic Advance 3 (2004) 0.89.

Distances are in units of "clearly different" (see *Method*): 0 is identical to the GUN 2001–2003 PSG+PCM average, 1 is one clear step away, 5 is the cap. For reference, the GUN 2001–2003 PSG+PCM games themselves sit at 0.68–1.27 from their own average.

Closest game per category:

| category | closest MP2000 game | distance | runner-up |
| --- | --- | --- | --- |
| Hardware handling | Tales of Phantasia (2003) | 0.40 | Tales of Phantasia (USA) 0.40 |
| PSG channel use | One Piece - Going Baseball Kaizoku Yakyuu (2004) | 0.55 | One Piece - Mezase! King of Berry 0.57 |
| PSG ADSR per channel | Hot Wheels - World Race (2003) | 0.56 | Croket! 4 - Bank no Mori no Mamorigami 0.79 |
| Wave-channel shape | Jurassic Park III - Park Builder [Jurassic Park III - Kyouryuu ni Ai ni Ikou!] (2001) | 0.83 | Boulder Dash EX 0.93 |
| PSG loudness | Road Trip - Shifting Gears [Choro Q Advance 2] [Gadget Racers] (2002) | 0.32 | Mega Man & Bass [Rockman & Forte] 0.36 |
| PCM recordings shared between games | Puku Puku Tennen Kairanban - Youkoso! Illusion Land he (2004) | 0.03 | Dragon Ball - Advance Adventure 0.14 |
| PCM loop patterns | Klonoa Heroes - Densetsu no Star Medal (2002) | 0.34 | Sonic Advance 3 0.38 |
| PCM ADSR | Elemix! (2003) | 0.16 | Pinobee - Wings of Adventure [Pinobee no Daibouken - Quest of Heart] 0.18 |
| PCM channel use | Ultimate Muscle - The Kinnikuman Legacy - The Path of the Superhero [Kinnikuman Nisei - Seigi Choujin he no Michi] (2002) | 0.19 | Scan Hunter - Sennen Kaigyo wo Oe! 0.33 |
| PCM loudness | Jurassic Park III - Park Builder [Jurassic Park III - Kyouryuu ni Ai ni Ikou!] (2001) | 0.25 | Kouchu Ouja Mushiking - Greatest Champion he no Michi 0.27 |
| PCM sample rate | Atelier Marie, Elie & Anis - Soyokaze kara no Dengon (2003) | 0.15 | Konjiki no Gashbell!! - Makai no Bookmark 0.26 |

## Data

* **GUN 2001–2003 PSG+PCM driver:** 13 games, 435 songs. Each game counts once in the average, whatever its number of songs: Captain Tsubasa - Eikou no Kiseki, GetBackers Dakkanya - Jigoku no Scaramouche, Groove Adventure Rave - Hikari to Yami no Daikessen, Hikaru no Go, Hikaru no Go 2, Kami no Kijutsu - Illusion of the Evil Eyes, Rave Master - Special Attack Force! [Groove Adventure Rave - Hikari to Yami no Daikessen 2], Tennis no Ouji-sama - Genius Boys Academy, Yu-Gi-Oh! Duel Monsters 5 Expert 1, Yu-Gi-Oh! Duel Monsters 6 Expert 2, Yu-Gi-Oh! Dungeon Dice Monsters, Yu-Gi-Oh! The Eternal Duelist Soul, Yu-Gi-Oh! Worldwide Edition - Stairway to the Destined Duel [Yu-Gi-Oh! Duel Monsters International].
* **MP2000:** 347 games, 3400 songs (up to 12 BGM tracks per game, spread over its track list; tracks of 25 s or more; the first 120 s of each).
* Every song was played on the mGBA core (`tools/gsf2wav`) twice: DirectSound only with a per-frame log (`--deep`: sound registers, PSG state, DMA source addresses, FIFO levels, MP2000 SoundInfo and all channel structs), then PSG only, plus a third run logging the GUN mixer's channel records every frame (`--probe`). Everything below is measured from those runs.

PSG+PCM comparison: on both sides only the songs in which a PSG channel plays a note and PCM plays too. GUN 2001–2003 PSG+PCM: the 13 games with at least 3 such songs (Captain Tsubasa - Eikou no Kiseki 21 of 21, GetBackers Dakkanya - Jigoku no Scaramouche 26 of 27, Groove Adventure Rave - Hikari to Yami no Daikessen 25 of 25, Hikaru no Go 32 of 32, Hikaru no Go 2 23 of 24, Kami no Kijutsu - Illusion of the Evil Eyes 30 of 37, Rave Master - Special Attack Force! [Groove Adventure Rave - Hikari to Yami no Daikessen 2] 43 of 43, Tennis no Ouji-sama - Genius Boys Academy 12 of 13, Yu-Gi-Oh! Duel Monsters 5 Expert 1 42 of 42, Yu-Gi-Oh! Duel Monsters 6 Expert 2 46 of 46, Yu-Gi-Oh! Dungeon Dice Monsters 28 of 28, Yu-Gi-Oh! The Eternal Duelist Soul 54 of 54, Yu-Gi-Oh! Worldwide Edition - Stairway to the Destined Duel [Yu-Gi-Oh! Duel Monsters International] 53 of 53). MP2000: the 347 of the 764 MP2000 games with at least 3 such songs, 3400 of their 3996 measured songs; every game's profile, on both sides, is built from those songs alone. All 11 categories count. The GUN driver is split in two families by its code: the Thumb code each game executes while two songs play (execute-only coverage), with address-only operands masked, compared in 6-instruction windows. Anchors: Captain Tsubasa and the two Rave games (old), Animal Yokochou, Minna no Ouji-sama and the two Mermaid Melody games (new). This family: Hikaru no Go, Yu-Gi-Oh! Duel Monsters 6, Captain Tsubasa, Groove Adventure Rave, Kami no Kijutsu, Tennis no Ouji-sama Genius Boys Academy, Hikaru no Go 2, Rave Master, Yu-Gi-Oh! The Eternal Duelist Soul and Worldwide Edition (30–62 % of windows shared with the old anchors, 3–10 % with the new; Rave Master is a transitional build at 19 % / 20 % and goes with the Rave games), plus the three 2001 games on the earliest build (Dungeon Dice Monsters, GetBackers, Duel Monsters 5: 12-byte mixer channels, no resampling, sharing only 2–5 % of windows with either family). The ranking without those three is given at the end of the overall section.

## Overall ranking (top 40)

| # | game | year | developer | songs | overall | Hardware handling | PSG channel use | PSG ADSR | Wave-channel shape | PSG loudness | Shared PCM recordings | PCM loop patterns | PCM ADSR | PCM channel use | PCM loudness | PCM sample rate | recordings shared with GUN 2001–2003 PSG+PCM games |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Mega Man Battle Network [Battle Network Rockman EXE] | 2001 | Capcom Production Studio 2 | 12 | **0.74** | 0.93 | 1.38 | 1.40 | 1.32 | 0.68 | 0.39 | 0.65 | 0.30 | 0.34 | 0.38 | 0.33 | 0 |
| 2 | Tekken Advance | 2001 | Eighting | 9 | **0.83** | 0.44 | 0.81 | 1.16 | 1.16 | 0.88 | 0.74 | 0.89 | 0.22 | 0.88 | 0.72 | 1.20 | 0 |
| 3 | Sonic Advance | 2001 | Sonic Team, Dimps | 12 | **0.85** | 1.52 | 0.82 | 1.63 | 1.31 | 0.79 | 0.17 | 0.86 | 0.69 | 0.76 | 0.45 | 0.42 | 0 |
| 4 | Rockman EXE 4.5 - Real Operation | 2004 | Capcom Production Studio 2 | 12 | **0.88** | 1.53 | 1.32 | 1.06 | 1.43 | 0.79 | 0.53 | 0.76 | 1.24 | 0.43 | 0.28 | 0.27 | 0 |
| 5 | Sonic Advance 3 | 2004 | Dimps | 12 | **0.89** | 1.08 | 1.01 | 1.40 | 1.68 | 0.91 | 1.14 | 0.38 | 0.38 | 0.85 | 0.67 | 0.27 | 0 |
| 6 | Mega Man Battle Network 5 - Team Proto Man [Rockman EXE 5 - Team of Blues] | 2004 | Capcom Production Studio 2 | 12 | **0.89** | 1.30 | 1.56 | 1.28 | 1.23 | 0.61 | 0.30 | 0.73 | 0.42 | 0.89 | 0.96 | 0.50 | 0 |
| 7 | Summon Night - Craft Sword Monogatari - Hajimari no Ishi | 2005 | Flight-Plan | 11 | **0.91** | 0.46 | 1.05 | 1.07 | 1.05 | 0.64 | 0.63 | 0.81 | 1.06 | 0.50 | 0.98 | 1.73 | 0 |
| 8 | Mega Man Battle Network 4 - Red Sun [Rockman EXE 4 Tournament - Red Sun] | 2003 | Capcom Production Studio 2 | 12 | **0.93** | 1.27 | 1.52 | 1.07 | 1.99 | 0.75 | 0.47 | 0.61 | 1.20 | 0.71 | 0.28 | 0.31 | 0 |
| 9 | Sonic Advance 2 | 2002 | Sonic Team, Dimps | 12 | **0.94** | 1.13 | 0.78 | 1.48 | 1.70 | 0.92 | 1.64 | 0.76 | 0.56 | 0.59 | 0.50 | 0.28 | 0 |
| 10 | Mega Man Battle Network 6 - Cybeast Gregar [Rockman EXE 6 - Dennoujuu Gregar] | 2005 | Capcom Production Studio 2 | 12 | **0.94** | 0.98 | 1.67 | 1.11 | 1.30 | 0.50 | 0.25 | 0.72 | 1.82 | 0.64 | 0.98 | 0.42 | 0 |
| 11 | Mega Man Battle Network 3 White [Battle Network Rockman EXE 3] | 2002 | Capcom Production Studio 2 | 12 | **0.96** | 1.14 | 1.79 | 0.82 | 1.35 | 0.91 | 0.27 | 0.70 | 1.91 | 0.45 | 0.90 | 0.27 | 0 |
| 12 | Final Fight One | 2001 | Capcom Production Studio 3 | 12 | **0.99** | 1.31 | 1.28 | 1.32 | 1.50 | 1.05 | 0.60 | 0.96 | 0.31 | 1.14 | 0.62 | 0.76 | 0 |
| 13 | Mega Man Battle Network 2 [Battle Network Rockman EXE 2] | 2001 | Capcom Production Studio 2 | 12 | **1.04** | 0.98 | 1.75 | 0.89 | 1.26 | 0.92 | 0.78 | 0.58 | 2.32 | 0.96 | 0.68 | 0.27 | 0 |
| 14 | Summon Night - Swordcraft Story 2 [Summon Night - Craft Sword Monogatari 2] | 2004 | Flight-Plan | 10 | **1.05** | 0.46 | 0.83 | 1.08 | 1.16 | 0.65 | 0.55 | 1.42 | 1.54 | 0.95 | 0.63 | 2.27 | 0 |
| 15 | Mario Kart - Super Circuit [Mario Kart Advance] | 2001 | Intelligent Systems | 12 | **1.06** | 0.86 | 1.01 | 1.12 | 1.25 | 1.21 | 0.94 | 0.94 | 0.54 | 0.60 | 0.89 | 2.28 | 0 |
| 16 | No No No Puzzle Chailien | 2005 | Nintendo | 9 | **1.07** | 0.46 | 0.98 | 1.08 | 1.19 | 1.36 | 1.24 | 1.57 | 0.48 | 0.45 | 1.38 | 1.54 | 0 |
| 17 | One Piece - Going Baseball Kaizoku Yakyuu | 2004 | Now Production | 10 | **1.07** | 1.53 | 0.55 | 2.02 | 1.12 | 1.14 | 0.34 | 1.48 | 0.29 | 0.70 | 0.69 | 1.91 | 0 |
| 18 | Power Pro Kun Pocket 3 | 2001 | Konami | 11 | **1.08** | 1.33 | 1.94 | 1.12 | 1.22 | 0.98 | 0.49 | 1.23 | 0.94 | 0.83 | 0.70 | 1.15 | 0 |
| 19 | Mermaid Melody - Pichi Pichi Pitch - Pichi Pichi Party | 2003 | KCE Japan, Atelier Double | 9 | **1.09** | 0.80 | 1.19 | 1.03 | 1.35 | 0.81 | 0.82 | 1.26 | 1.60 | 1.04 | 0.76 | 1.32 | 0 |
| 20 | One Piece - Nanatsu Shima no Daihihou | 2002 | cavia | 12 | **1.09** | 1.46 | 0.79 | 1.82 | 1.79 | 0.63 | 0.62 | 0.87 | 1.09 | 1.39 | 1.28 | 0.27 | 0 |
| 21 | Sonic Pinball Party | 2003 | Sonic Team, Jupiter | 12 | **1.10** | 1.65 | 1.61 | 1.70 | 1.65 | 0.89 | 0.73 | 0.96 | 1.17 | 0.87 | 0.62 | 0.26 | 0 |
| 22 | Klonoa Heroes - Densetsu no Star Medal | 2002 | Namco | 12 | **1.10** | 1.71 | 1.28 | 1.70 | 1.27 | 0.79 | 0.81 | 0.34 | 1.30 | 0.42 | 1.12 | 1.38 | 0 |
| 23 | Gyakuten Saiban | 2001 | Capcom Production Studio 4 | 12 | **1.11** | 1.59 | 1.29 | 1.64 | 1.45 | 0.91 | 0.96 | 1.00 | 0.29 | 0.56 | 0.62 | 1.86 | 0 |
| 24 | Pawa Poke Dash | 2006 | Konami | 12 | **1.13** | 1.29 | 2.17 | 1.00 | 1.03 | 1.17 | 1.10 | 1.05 | 0.68 | 1.36 | 0.72 | 0.89 | 0 |
| 25 | Hot Wheels - World Race | 2003 | Climax Group | 6 | **1.14** | 1.00 | 0.82 | 0.56 | 1.35 | 0.96 | 1.83 | 1.51 | 0.77 | 1.13 | 0.80 | 1.77 | 0 |
| 26 | Ultimate Muscle - The Kinnikuman Legacy - The Path of the Superhero [Kinnikuman Nisei - Seigi Choujin he no Michi] | 2002 | ShunDa | 12 | **1.16** | 0.80 | 1.38 | 1.17 | 1.43 | 1.22 | 1.72 | 1.16 | 0.31 | 0.19 | 1.88 | 1.46 | 0 |
| 27 | Scan Hunter - Sennen Kaigyo wo Oe! | 2002 | PCCW Japan | 12 | **1.18** | 1.37 | 1.02 | 1.35 | 1.42 | 1.07 | 1.95 | 0.95 | 0.38 | 0.33 | 0.70 | 2.42 | 0 |
| 28 | Kuru Kuru Kururin | 2001 | Eighting | 9 | **1.18** | 1.30 | 1.31 | 1.48 | 1.41 | 0.63 | 0.71 | 0.74 | 1.96 | 1.14 | 0.47 | 1.84 | 0 |
| 29 | Summon Night - Swordcraft Story [Summon Night - Craft Sword Monogatari] | 2003 | Flight-Plan | 10 | **1.19** | 0.89 | 1.03 | 1.15 | 1.14 | 0.66 | 1.23 | 1.52 | 0.41 | 2.14 | 1.31 | 1.54 | 0 |
| 30 | Granbo | 2001 | Capcom | 12 | **1.19** | 0.91 | 1.60 | 1.63 | 1.35 | 1.17 | 0.65 | 0.62 | 1.12 | 1.21 | 0.95 | 1.84 | 0 |
| 31 | Power Pro Kun Pocket 7 | 2004 | Konami | 12 | **1.19** | 1.29 | 2.03 | 1.15 | 1.27 | 1.39 | 1.01 | 1.02 | 0.77 | 1.42 | 0.87 | 0.88 | 0 |
| 32 | Nicktoons Racing | 2002 | Crawfish | 10 | **1.19** | 1.04 | 0.87 | 1.07 | 1.35 | 0.77 | 1.10 | 2.38 | 0.39 | 1.41 | 2.00 | 0.75 | 0 |
| 33 | J-League Pocket | 2001 | KCE Osaka, Major A | 11 | **1.20** | 0.87 | 1.98 | 1.22 | 2.01 | 1.66 | 0.33 | 0.96 | 0.56 | 1.19 | 0.83 | 1.64 | 0 |
| 34 | Shining Force - Resurrection of the Dark Dragon [Shining Force - Kuroki Ryuu no Fukkatsu] | 2004 | Amusement Vision, Climax | 12 | **1.21** | 0.85 | 1.63 | 1.60 | 1.22 | 0.78 | 0.57 | 1.12 | 0.58 | 1.31 | 0.77 | 2.87 | 0 |
| 35 | Pinobee & Phoebee | 2002 | Artoon | 11 | **1.21** | 0.92 | 1.68 | 1.53 | 1.51 | 0.58 | 0.92 | 2.21 | 1.47 | 0.69 | 0.52 | 1.29 | 0 |
| 36 | RPG Tsukuru Advance | 2003 | Enterbrain | 11 | **1.21** | 1.11 | 0.77 | 1.61 | 1.17 | 0.80 | 1.95 | 1.04 | 2.30 | 1.35 | 0.90 | 0.33 | 0 |
| 37 | Sentouin Yamada Hajime | 2004 | Rokumendo | 10 | **1.22** | 0.83 | 0.80 | 1.06 | 1.98 | 1.35 | 0.87 | 0.66 | 1.49 | 1.31 | 1.66 | 1.36 | 0 |
| 38 | Licca-chan no Oshare Nikki | 2004 | Marvelous | 11 | **1.22** | 1.65 | 1.50 | 2.16 | 1.74 | 1.13 | 0.86 | 0.96 | 0.95 | 1.08 | 1.09 | 0.28 | 0 |
| 39 | DK - King of Swing [Bura Bura Donkey] | 2005 | Paon | 10 | **1.22** | 1.13 | 1.99 | 1.31 | 1.28 | 1.21 | 0.74 | 1.34 | 0.61 | 0.72 | 1.02 | 2.08 | 0 |
| 40 | Power Pro Kun Pocket 6 | 2003 | Konami | 12 | **1.23** | 1.29 | 2.29 | 1.10 | 1.28 | 1.26 | 1.06 | 1.50 | 0.69 | 1.25 | 0.96 | 0.83 | 0 |

The full list is in `ranking.csv`.

## The GUN 2001–2003 PSG+PCM games against their own average

Each GUN 2001–2003 PSG+PCM game against the GUN 2001–2003 PSG+PCM average it is part of: how far the driver's own games spread, category by category.

| game | overall | Hardware handling | PSG channel use | PSG ADSR | Wave-channel shape | PSG loudness | Shared PCM recordings | PCM loop patterns | PCM ADSR | PCM channel use | PCM loudness | PCM sample rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Groove Adventure Rave - Hikari to Yami no Daikessen | 0.68 | 0.46 | 0.98 | 0.53 | 0.97 | 0.71 | 0.74 | 0.85 | 0.18 | 0.66 | 0.90 | 0.46 |
| Yu-Gi-Oh! Duel Monsters 5 Expert 1 | 0.72 | 1.04 | 0.63 | 0.49 | 1.26 | 0.77 | 0.82 | 0.74 | 0.30 | 0.67 | 0.64 | 0.59 |
| GetBackers Dakkanya - Jigoku no Scaramouche | 0.81 | 0.93 | 0.56 | 0.40 | 1.16 | 0.77 | 0.53 | 0.58 | 0.69 | 1.54 | 1.04 | 0.66 |
| Yu-Gi-Oh! Dungeon Dice Monsters | 0.85 | 0.95 | 0.69 | 0.44 | 1.22 | 0.69 | 1.04 | 0.73 | 0.77 | 1.49 | 0.76 | 0.56 |
| Rave Master - Special Attack Force! [Groove Adventure Rave - Hikari to Yami no Daikessen 2] | 0.86 | 0.79 | 1.32 | 0.49 | 0.88 | 1.15 | 0.58 | 0.98 | 0.41 | 0.56 | 0.80 | 1.54 |
| Kami no Kijutsu - Illusion of the Evil Eyes | 0.90 | 0.53 | 0.69 | 0.56 | 0.86 | 1.32 | 1.69 | 0.96 | 0.34 | 1.03 | 0.83 | 1.04 |
| Tennis no Ouji-sama - Genius Boys Academy | 0.94 | 0.46 | 0.69 | 0.35 | 4.13 | 0.84 | 0.23 | 1.16 | 0.37 | 0.38 | 0.54 | 1.17 |
| Yu-Gi-Oh! The Eternal Duelist Soul | 0.99 | 0.41 | 2.04 | 2.53 | 0.90 | 1.70 | 1.25 | 0.57 | 0.23 | 0.39 | 0.47 | 0.46 |
| Yu-Gi-Oh! Worldwide Edition - Stairway to the Destined Duel [Yu-Gi-Oh! Duel Monsters International] | 0.99 | 0.41 | 2.03 | 2.54 | 0.90 | 1.70 | 1.25 | 0.57 | 0.23 | 0.39 | 0.47 | 0.46 |
| Captain Tsubasa - Eikou no Kiseki | 1.01 | 0.46 | 2.09 | 2.77 | 0.90 | 1.66 | 0.48 | 0.56 | 0.29 | 1.11 | 0.38 | 0.46 |
| Hikaru no Go | 1.10 | 0.39 | 0.97 | 0.56 | 4.18 | 0.95 | 0.56 | 1.45 | 0.31 | 1.46 | 0.85 | 0.46 |
| Yu-Gi-Oh! Duel Monsters 6 Expert 2 | 1.22 | 0.41 | 2.83 | 3.54 | 0.90 | 2.29 | 1.25 | 0.56 | 0.25 | 0.45 | 0.46 | 0.46 |
| Hikaru no Go 2 | 1.27 | 0.81 | 1.26 | 0.63 | 4.08 | 1.74 | 1.39 | 1.00 | 0.15 | 1.01 | 0.94 | 0.99 |

## The GUN 2003–2006 PSG+PCM games against the GUN 2001–2003 PSG+PCM profile

The same distances, for the 12 GUN 2003–2006 PSG+PCM games (kept out of the GUN 2001–2003 PSG+PCM average). Median overall **1.24**, against 0.68–1.27 for the GUN 2001–2003 PSG+PCM games themselves and 0.74 for the closest MP2000 game. Rank = where each would place among the MP2000 games.

| game | year | overall | would rank | Hardware handling | PSG channel use | PSG ADSR | Wave-channel shape | PSG loudness | Shared PCM recordings | PCM loop patterns | PCM ADSR | PCM channel use | PCM loudness | PCM sample rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Tennis no Ouji-sama 2004 - Glorious Gold | 2004 | 0.97 | 12 | 0.96 | 1.57 | 0.49 | 0.56 | 1.04 | 0.95 | 2.12 | 0.23 | 0.64 | 1.28 | 0.78 |
| Hunter X Hunter - Minna Tomodachi Daisakusen!! | 2003 | 0.97 | 12 | 0.94 | 1.62 | 0.47 | 0.98 | 1.65 | 0.59 | 1.09 | 0.46 | 0.79 | 0.81 | 1.31 |
| Yu-Gi-Oh! Ultimate Masters - World Championship 2006 [Yu-Gi-Oh! Duel Monsters Expert 2006] | 2006 | 1.16 | 27 | 0.84 | 0.95 | 0.50 | 0.51 | 1.75 | 2.30 | 0.84 | 0.30 | 1.31 | 1.24 | 2.25 |
| Tennis no Ouji-sama - Aim at the Victory! | 2002 | 1.16 | 27 | 0.98 | 2.17 | 2.54 | 0.87 | 2.08 | 0.29 | 0.92 | 0.50 | 0.41 | 0.70 | 1.35 |
| Minna no Ouji-sama | 2003 | 1.23 | 41 | 0.76 | 1.52 | 0.71 | 2.85 | 2.02 | 0.97 | 0.97 | 0.37 | 1.04 | 0.76 | 1.56 |
| Tennis no Ouji-sama 2003 - Passion Red | 2003 | 1.24 | 43 | 0.97 | 2.21 | 2.52 | 1.01 | 2.05 | 0.18 | 1.25 | 0.26 | 1.26 | 0.75 | 1.17 |
| Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] | 2005 | 1.24 | 45 | 1.01 | 1.43 | 0.58 | 0.93 | 1.45 | 1.74 | 1.64 | 0.61 | 1.15 | 1.02 | 2.12 |
| Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki | 2005 | 1.40 | 98 | 1.01 | 2.24 | 2.54 | 0.64 | 2.02 | 1.86 | 0.61 | 0.12 | 1.26 | 0.87 | 2.25 |
| Gegege no Kitarou - Kikiippatsu! Youkai Rettou | 2003 | 1.45 | 108 | 0.98 | 2.35 | 2.53 | 1.38 | 2.21 | 2.00 | 0.94 | 0.34 | 0.94 | 1.11 | 1.16 |
| Shaman King - Master of Spirits 2 | 2005 | 1.50 | 126 | 0.82 | 2.33 | 2.63 | 0.58 | 2.03 | 1.58 | 1.58 | 0.78 | 1.22 | 0.66 | 2.25 |
| Yu-Gi-Oh! 7 Trials to Glory - World Championship Tournament 2005 [Yu-Gi-Oh! Duel Monsters International 2] | 2004 | 1.50 | 127 | 0.82 | 2.31 | 2.61 | 1.47 | 2.02 | 0.96 | 1.23 | 0.39 | 1.09 | 0.62 | 3.02 |
| Shaman King - Master of Spirits | 2004 | 1.51 | 135 | 1.00 | 2.70 | 2.58 | 0.79 | 1.94 | 1.69 | 1.04 | 0.90 | 1.15 | 0.61 | 2.25 |

## GUN 2001–2003 PSG+PCM profile against MP2000, category by category

GUN 2001–2003 PSG+PCM = mean of the 13 games (± their spread). MP2000 = median over the ranked MP2000 games (their PSG+PCM songs). Last column: Mega Man Battle Network [Battle Network Rockman EXE].

### Hardware handling

Closest: Tales of Phantasia 0.40, Tales of Phantasia (USA) 0.40, Tekken Advance 0.44, Shaman King - Chou Senjiryakketsu 2 0.46, Shaman King - Chou Senjiryakketsu 3 0.46, Jissen Pachi-Slot Hisshouhou! Juuou Advance 0.46, Summon Night - Craft Sword Monogatari - Hajimari no Ishi 0.46, Summon Night - Swordcraft Story 2 [Summon Night - Craft Sword Monogatari 2] 0.46, No No No Puzzle Chailien 0.46, Gakkou wo Tsukurou!! Advance 0.46.

| measure | GUN 2001–2003 PSG+PCM | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
| --- | --- | --- | --- | --- |
| DirectSound voices available (log2) | 4.9 | 0.77 | 8.0 | 4.0 |
| FIFOs at 100 % volume | 100% | 0.00 | 100% | 100% |
| FIFOs in use | 146% | 0.50 | 200% | 200% |
| FIFOs routed to both speakers | 85% | 0.36 | 0% | 0% |
| PCM from a RAM mix buffer | 75% | 0.33 | 100% | 100% |
| PCM output rate (octaves) | 17.2 kHz | 0.43 | 15.8 kHz | 10.5 kHz |
| PCM streamed by DMA straight from ROM | 0% | 0.00 | 0% | 0% |
| PSG master volume (NR50) | 100% | 0.00 | 100% | 100% |
| PSG notes using the hardware envelope | 0% | 0.00 | 33% | 14% |
| PSG/DirectSound mix ratio | 100% | 0.00 | 100% | 100% |
| SOUNDBIAS resolution setting | 0.77 | 0.42 | 1.00 | 1.00 |
| timer retunes per second (log2 1+n) | 0.0 | 0.00 | 0.0 | 0.0 |
| timers driving the FIFOs | 100% | 0.00 | 100% | 100% |

### PSG channel use

Closest: One Piece - Going Baseball Kaizoku Yakyuu 0.55, One Piece - Mezase! King of Berry 0.57, Zettai Zetsumei Dangerous Jiisan Tsuu - Ikari no Oshioki Blues 0.57, Zettai Zetsumei Dangerous Jiisan 3 - Hateshinaki Mamonogatari 0.58, Shikakui Atama wo Marukusuru Advance - Kokugo, Sansuu, Shakai, Rika 0.58, Gakuen Alice - Dokidoki Fushigi Taiken 0.67, Zero One SP 0.71, King of Fighters EX, The - Neo Blood 0.71, Airforce Delta Storm [Airforce Delta II] [Deadly Skies] 0.73, Kiss x Kiss - Seirei Gakuen 0.75.

| measure | GUN 2001–2003 PSG+PCM | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
| --- | --- | --- | --- | --- |
| PSG channels sounding at once | 1.74 | 0.59 | 1.47 | 3.19 |
| PSG channels used | 2.85 | 0.89 | 3.00 | 4.00 |
| noise: 7-bit mode | 0% | 0.00 | 0% | 0% |
| noise: centred | 100% | 0.00 | 100% | 100% |
| noise: clock settings (log2) | 1.0 | 0.00 | 1.0 | 2.4 |
| noise: notes per second (log2 1+n) | 3.1 | 0.36 | 4.5 | 4.1 |
| noise: role | off 58%, perc 42% | 0.35 | – | perc 100% |
| noise: time sounding | 7% | 0.10 | 0% | 46% |
| square 1: centred | 92% | 0.19 | 100% | 23% |
| square 1: duty | 50% 98% | 0.03 | – | 50% 50%, 75% 50% |
| square 1: median pitch (octaves) | B4 | 9.1 st | A4 | D5 |
| square 1: notes per second (log2 1+n) | 3.7 | 0.28 | 3.1 | 3.8 |
| square 1: role | high 65%, mid 17%, bass 15% | 0.26 | – | high 67%, bass 17%, mid 17% |
| square 1: sweep in use | 0% | 0.00 | 0% | 0% |
| square 1: time sounding | 71% | 0.21 | 56% | 88% |
| square 2: centred | 97% | 0.10 | 100% | 100% |
| square 2: duty | 50% 99% | 0.02 | – | 50% 96% |
| square 2: median pitch (octaves) | F4 | 7.1 st | G4 | D#5 |
| square 2: notes per second (log2 1+n) | 3.2 | 0.54 | 3.0 | 2.2 |
| square 2: role | off 44%, mid 25%, high 24%, bass 7% | 0.50 | – | high 100% |
| square 2: time sounding | 37% | 0.34 | 57% | 73% |
| wave: centred | 94% | 0.21 | 100% | 100% |
| wave: median pitch (octaves) | C3 | 10.1 st | A2 | G#2 |
| wave: notes per second (log2 1+n) | 2.8 | 0.52 | 2.7 | 3.5 |
| wave: role | bass 63%, off 15%, mid 13%, high 8% | 0.40 | – | bass 83%, high 17% |
| wave: time sounding | 57% | 0.28 | 48% | 92% |

### PSG ADSR

Closest: Hot Wheels - World Race 0.56, Croket! 4 - Bank no Mori no Mamorigami 0.79, Mega Man Battle Network 3 White [Battle Network Rockman EXE 3] 0.82, World Advance Soccer - Shouri he no Michi 0.83, Mega Man Battle Network 2 [Battle Network Rockman EXE 2] 0.89, Card e-Reader 0.94, Guilty Gear X - Advance Edition 0.95, Tantei Gakuen Q - Meitantei wa Kimi da! 0.98, Pawa Poke Dash 1.00, Momotarou Dentetsu G - Gold Deck wo Tsukure! 1.00.

| measure | GUN 2001–2003 PSG+PCM | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
| --- | --- | --- | --- | --- |
| noise: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| noise: decay (frames) | 0.68 | 0.39 | 1.00 | 2.00 |
| noise: envelope type | flat 96% | 0.06 | – | decay-sustain 51%, flat 49% |
| noise: note length (log2 frames) | 3 | 0.62 | 3 | 4 |
| noise: peak level (of 15) | 0.18 | 0.05 | 0.13 | 0.23 |
| noise: release (frames) | 0.21 | 0.67 | 0.00 | 1.28 |
| noise: sustain (of peak) | 99% | 0.03 | 71% | 67% |
| square 1: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| square 1: decay (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| square 1: envelope type | flat 93%, decay-sustain 7% | 0.07 | – | flat 88%, decay-sustain 11% |
| square 1: note length (log2 frames) | 7 | 0.39 | 9 | 10 |
| square 1: peak level (of 15) | 0.38 | 0.17 | 0.18 | 0.29 |
| square 1: release (frames) | 0.39 | 0.51 | 0.27 | 3.43 |
| square 1: sustain (of peak) | 99% | 0.02 | 98% | 96% |
| square 2: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| square 2: decay (frames) | 0.70 | 2.10 | 0.00 | 0.00 |
| square 2: envelope type | flat 89%, decay-sustain 11% | 0.16 | – | flat 58%, decay-sustain 42% |
| square 2: note length (log2 frames) | 8 | 0.72 | 9 | 14 |
| square 2: peak level (of 15) | 0.34 | 0.15 | 0.17 | 0.40 |
| square 2: release (frames) | 1.83 | 4.62 | 0.34 | 3.69 |
| square 2: sustain (of peak) | 98% | 0.07 | 98% | 86% |
| wave: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| wave: decay (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| wave: envelope type | flat 100% | 0.00 | – | flat 88%, decay-sustain 12% |
| wave: note length (log2 frames) | 10 | 0.43 | 10 | 12 |
| wave: peak level (of 15) | 0.97 | 0.07 | 0.40 | 0.40 |
| wave: release (frames) | 0.02 | 0.06 | 0.00 | 3.47 |
| wave: sustain (of peak) | 100% | 0.00 | 100% | 95% |

### Wave-channel shape

Closest: Jurassic Park III - Park Builder [Jurassic Park III - Kyouryuu ni Ai ni Ikou!] 0.83, Boulder Dash EX 0.93, Batman - Vengeance 1.02, Puyo Pop [Minna de Puyo Puyo] 1.03, Pawa Poke Dash 1.03, Puzzle League [Panel de Pon] [Multiboot] 1.04, Summon Night - Craft Sword Monogatari - Hajimari no Ishi 1.05, Shaman King - Chou Senjiryakketsu 3 1.09, Shaman King - Chou Senjiryakketsu 2 1.09, Shin Bokura no Taiyou - Gyakushuu no Sabata 1.11.

| measure | GUN 2001–2003 PSG+PCM | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
| --- | --- | --- | --- | --- |
| distinct waveforms per song (log2) | 4.0 | 1.26 | 1.0 | 1.0 |

GUN 2001–2003 PSG+PCM's average wave-channel waveform (one period, phase-aligned, unit RMS) and its harmonics 1–8: 0.71, 0.20, 0.26, 0.02, 0.18, 0.07, 0.16, 0.02. `wave_shapes.png` plots it against the closest games.

### PSG loudness

Closest: Road Trip - Shifting Gears [Choro Q Advance 2] [Gadget Racers] 0.32, Mega Man & Bass [Rockman & Forte] 0.36, Mega Man Battle Network 6 - Cybeast Gregar [Rockman EXE 6 - Dennoujuu Gregar] 0.50, King of Fighters EX, The - Neo Blood 0.52, Jurassic Park III - Park Builder [Jurassic Park III - Kyouryuu ni Ai ni Ikou!] 0.52, Breath of Fire II [Breath of Fire II - Shimei no Ko] 0.56, Puku Puku Tennen Kairanban 0.56, Pinobee & Phoebee 0.58, Game & Watch Gallery 4 [Game & Watch Gallery Advance] 0.59, Puyo Pop [Minna de Puyo Puyo] 0.59.

| measure | GUN 2001–2003 PSG+PCM | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
| --- | --- | --- | --- | --- |
| PSG output while playing (dBFS) | -27.5 | 5.20 | -34.2 | -26.5 |
| PSG total, model (dB) | -6.7 | 5.27 | -12.5 | -4.5 |
| noise: level while sounding (dB) | -15.0 | 2.62 | -17.5 | -11.5 |
| noise: share of PSG power | 1% | 0.03 | 0% | 8% |
| square 1: level while sounding (dB) | -9.0 | 4.65 | -14.6 | -10.2 |
| square 1: share of PSG power | 39% | 0.13 | 23% | 21% |
| square 2: level while sounding (dB) | -10.1 | 4.41 | -15.1 | -7.5 |
| square 2: share of PSG power | 20% | 0.23 | 23% | 27% |
| wave: level while sounding (dB) | -8.8 | 4.52 | -12.0 | -7.6 |
| wave: share of PSG power | 36% | 0.22 | 29% | 39% |

### Shared PCM recordings

Closest: Puku Puku Tennen Kairanban - Youkoso! Illusion Land he 0.03, Dragon Ball - Advance Adventure 0.14, Zatch Bell! - Electric Arena [Konjiki no Gashbell!! - Unare! Yuujou no Zakeru] 0.16, Sonic Advance 0.17, Mega Man Battle Network 6 - Cybeast Gregar [Rockman EXE 6 - Dennoujuu Gregar] 0.25, Mega Man Battle Network 3 White [Battle Network Rockman EXE 3] 0.27, Dragon Quest Characters - Torneko no Daibouken 3 Advance  - Fushigi no Dungeon 0.28, Mega Man Battle Network 5 - Team Proto Man [Rockman EXE 5 - Team of Blues] 0.30, Klonoa 2 - Dream Champ Tournament [Kaze no Klonoa G2 - Dream Champ Tournament] 0.31, J-League Pocket 0.33.

| measure | GUN 2001–2003 PSG+PCM | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
| --- | --- | --- | --- | --- |
| distinct recordings heard (log2) | 39.4 | 0.65 | 23.0 | 31.0 |
| recordings shared with the same developer's other games | 32% | 0.40 | 0% | 26% |

### PCM loop patterns

Closest: Klonoa Heroes - Densetsu no Star Medal 0.34, Sonic Advance 3 0.38, Zettai Zetsumei Dangerous Jiisan Tsuu - Ikari no Oshioki Blues 0.50, Zettai Zetsumei Dangerous Jiisan - Shijou Saikyou no Dogeza 0.53, Croket! Great - Toki no Boukensha 0.55, Wild, The 0.57, Mega Man Battle Network 2 [Battle Network Rockman EXE 2] 0.58, Mega Man Battle Network 4 - Red Sun [Rockman EXE 4 Tournament - Red Sun] 0.61, Granbo 0.62, Sonic Battle 0.64.

| measure | GUN 2001–2003 PSG+PCM | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
| --- | --- | --- | --- | --- |
| all notes on a looping sample | 38% | 0.17 | 62% | 40% |
| drum samples: notes on a looping sample | 0% | 0.00 | 0% | 0% |
| drum samples: sample length (log2 ms) | 226 ms | 0.27 | 184 ms | 210 ms |
| melodic samples: notes on a looping sample | 61% | 0.22 | 87% | 92% |
| melodic samples: sample length (log2 ms) | 358 ms | 0.70 | 472 ms | 283 ms |
| melodic: loop length (log2 ms) | 210 ms | 0.90 | 171 ms | 243 ms |
| melodic: loop start (of sample) | 31% | 0.31 | 60% | 2% |
| melodic: loops under 50 ms | 5% | 0.10 | 7% | 0% |

### PCM ADSR

Closest: Elemix! 0.16, Pinobee - Wings of Adventure [Pinobee no Daibouken - Quest of Heart] 0.18, Kinniku Banzuke - Kongou-kun no Daibouken! 0.18, Futari wa Pretty Cure - Arienaai! Yume no Sono wa Daimeikyuu 0.19, Formation Soccer 2002 0.20, Tekken Advance 0.22, Goemon New Age Shutsudou! 0.23, Kappa no Kai-kata - Kaatan Daibouken! 0.23, Minna no Soft Series - Minna no Shougi 0.24, Wild, The 0.25.

| measure | GUN 2001–2003 PSG+PCM | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
| --- | --- | --- | --- | --- |
| drum samples: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| drum samples: decay (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| drum samples: envelope type | flat 98% | 0.03 | – | flat 100% |
| drum samples: note length (log2 frames) | 9 | 0.33 | 8 | 8 |
| drum samples: release (frames) | 0.47 | 0.92 | 0.00 | 1.50 |
| drum samples: sustain (of peak) | 99% | 0.02 | 100% | 100% |
| melodic samples: attack (frames) | 0.02 | 0.07 | 0.00 | 0.00 |
| melodic samples: decay (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| melodic samples: envelope type | flat 97% | 0.03 | – | flat 92%, decay-sustain 8% |
| melodic samples: note length (log2 frames) | 9 | 0.38 | 14 | 11 |
| melodic samples: release (frames) | 0.60 | 0.86 | 4.82 | 0.84 |
| melodic samples: sustain (of peak) | 99% | 0.02 | 100% | 100% |

### PCM channel use

Closest: Ultimate Muscle - The Kinnikuman Legacy - The Path of the Superhero [Kinnikuman Nisei - Seigi Choujin he no Michi] 0.19, Scan Hunter - Sennen Kaigyo wo Oe! 0.33, Mega Man Battle Network [Battle Network Rockman EXE] 0.34, Initial D - Another Stage 0.35, Zatch Bell! - Electric Arena [Konjiki no Gashbell!! - Unare! Yuujou no Zakeru] 0.39, Klonoa Heroes - Densetsu no Star Medal 0.42, CIMA - The Enemy [Frontier Stories] 0.43, Rockman EXE 4.5 - Real Operation 0.43, Batman - Vengeance 0.44, No No No Puzzle Chailien 0.45.

| measure | GUN 2001–2003 PSG+PCM | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
| --- | --- | --- | --- | --- |
| PCM notes that are drums | 37% | 0.13 | 22% | 45% |
| PCM voices sounding at once | 2.24 | 1.02 | 3.61 | 2.14 |
| drum samples: notes per second (log2 1+n) | 3.2 | 0.32 | 3.2 | 3.5 |
| melodic samples: notes per second (log2 1+n) | 5.9 | 0.81 | 8.8 | 4.4 |
| time with 2+ PCM voices | 67% | 0.30 | 95% | 71% |
| time with 3+ PCM voices | 40% | 0.32 | 83% | 27% |
| time with any PCM | 91% | 0.13 | 100% | 95% |

### PCM loudness

Closest: Jurassic Park III - Park Builder [Jurassic Park III - Kyouryuu ni Ai ni Ikou!] 0.25, Kouchu Ouja Mushiking - Greatest Champion he no Michi 0.27, Rockman EXE 4.5 - Real Operation 0.28, Mega Man Battle Network 4 - Red Sun [Rockman EXE 4 Tournament - Red Sun] 0.28, Tantei Gakuen Q - Meitantei wa Kimi da! 0.37, Mega Man Battle Network [Battle Network Rockman EXE] 0.38, Zooo [Minna no Soft Series - Zooo] 0.38, Robot Wars - Advanced Destruction 0.39, Silk to Cotton 0.40, Kappa no Kai-kata - Kaatan Daibouken! 0.41.

| measure | GUN 2001–2003 PSG+PCM | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
| --- | --- | --- | --- | --- |
| PCM loudness range (dB) | 11.6 | 5.50 | 8.3 | 14.1 |
| PCM output overall (dBFS) | -25.6 | 1.37 | -28.9 | -26.6 |
| PCM output while playing (dBFS) | -25.3 | 1.47 | -28.8 | -26.6 |
| PCM peak (dBFS) | -11.6 | 1.38 | -13.2 | -11.5 |
| PSG minus PCM level (dB) | -2.2 | 4.83 | -4.8 | -0.1 |

### PCM sample rate

Closest: Atelier Marie, Elie & Anis - Soyokaze kara no Dengon 0.15, Konjiki no Gashbell!! - Makai no Bookmark 0.26, Sonic Pinball Party 0.26, Sonic Battle 0.26, Mega Man Battle Network 2 [Battle Network Rockman EXE 2] 0.27, Rockman EXE 4.5 - Real Operation 0.27, Mega Man Battle Network 3 White [Battle Network Rockman EXE 3] 0.27, One Piece - Nanatsu Shima no Daihihou 0.27, Card e-Reader 0.27, Yoshi - Topsy-Turvy [Yoshi no Banyuu Inryoku] [Yoshi's Universal Gravitation] 0.27.

| measure | GUN 2001–2003 PSG+PCM | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
| --- | --- | --- | --- | --- |
| all notes: sample rate (octaves) | 11.2 kHz | 0.27 | 13.4 kHz | 10.5 kHz |
| all notes: spread of sample rates (IQR, octaves) | 0.05 | 0.08 | 0.42 | 0.00 |
| distinct recordings at 16 kHz or more | 4% | 0.09 | 17% | 0% |
| distinct recordings: median sample rate (octaves) | 11.0 kHz | 0.22 | 13.4 kHz | 10.5 kHz |
| drum samples: playback rate (octaves) | 11.1 kHz | 0.26 | 15.8 kHz | 10.5 kHz |
| drum samples: sample rate (octaves) | 11.1 kHz | 0.26 | 15.8 kHz | 10.5 kHz |
| drum samples: spread of sample rates (IQR, octaves) | 0.02 | 0.03 | 0.00 | 0.00 |
| melodic samples: playback rate (octaves) | 11.0 kHz | 0.22 | 15.7 kHz | 10.5 kHz |
| melodic samples: sample rate (octaves) | 11.1 kHz | 0.23 | 12.6 kHz | 10.5 kHz |
| melodic samples: spread of sample rates (IQR, octaves) | 0.05 | 0.08 | 0.29 | 0.21 |

## GUN 2001–2003 PSG+PCM: how the PCM channels are used

A software mixer in IWRAM mixes the voices into a RAM buffer that DMA streams to the FIFOs; each mixer channel record holds the read position in ROM, the bytes left, the resampling step and a volume byte; PCM ADSR is read from that volume byte frame by frame. Game averages: 2.24 PCM voices sounding at once (95th percentile 3.5, most 4.4); 5.5 mixer channels used per song; PCM sounding 91% of the time, two or more voices 67%, three or more 40%.

| notes on | notes/s | drum notes | notes on looping samples | sample rate | playback rate | time busy |
| --- | --- | --- | --- | --- | --- | --- |
| melodic samples | 6.9 | 0% | 61% | 11.2 kHz | 11.2 kHz | 158% |
| drum samples | 3.3 | 100% | 0% | 11.3 kHz | 11.3 kHz | 62% |
| all notes | 10.4 | 37% | 38% | 11.4 kHz | 11.3 kHz | 225% |

PSG roles per GUN 2001–2003 PSG+PCM game (most common role of each channel over its songs):

| game | square 1 | square 2 | wave | noise |
| --- | --- | --- | --- | --- |
| Captain Tsubasa - Eikou no Kiseki | high (15/21) | off (20/21) | bass (21/21) | off (21/21) |
| GetBackers Dakkanya - Jigoku no Scaramouche | high (20/26) | mid (18/26) | bass (22/26) | perc (22/26) |
| Groove Adventure Rave - Hikari to Yami no Daikessen | high (24/25) | high (19/25) | bass (21/25) | perc (25/25) |
| Hikaru no Go | bass (27/32) | mid (22/32) | mid (22/32) | perc (16/32) |
| Hikaru no Go 2 | high (11/23) | bass (17/23) | off (21/23) | off (18/23) |
| Kami no Kijutsu - Illusion of the Evil Eyes | high (16/30) | off (28/30) | bass (18/30) | off (25/30) |
| Rave Master - Special Attack Force! [Groove Adventure Rave - Hikari to Yami no Daikessen 2] | high (27/43) | high (23/43) | off (39/43) | perc (39/43) |
| Tennis no Ouji-sama - Genius Boys Academy | high (6/12) | off (6/12) | mid (8/12) | off (9/12) |
| Yu-Gi-Oh! Duel Monsters 5 Expert 1 | high (40/42) | mid (22/42) | bass (39/42) | perc (25/42) |
| Yu-Gi-Oh! Duel Monsters 6 Expert 2 | high (38/46) | off (46/46) | bass (45/46) | off (46/46) |
| Yu-Gi-Oh! Dungeon Dice Monsters | bass (11/28) | mid (20/28) | bass (16/28) | perc (26/28) |
| Yu-Gi-Oh! The Eternal Duelist Soul | high (46/54) | off (54/54) | bass (52/54) | off (52/54) |
| Yu-Gi-Oh! Worldwide Edition - Stairway to the Destined Duel [Yu-Gi-Oh! Duel Monsters International] | high (45/53) | off (53/53) | bass (51/53) | off (51/53) |

## Shared PCM recordings

Across the GUN 2001–2003 PSG+PCM games, **480** distinct recordings were heard. **47** of them occur in two or more games (the most widely used one in 4 games). Identical sample data, or the same length within 0.5% with matching envelope and spectrum, counts as the same recording.

| GUN 2001–2003 PSG+PCM game | recordings heard | shared with other GUN 2001–2003 PSG+PCM games | share |
| --- | --- | --- | --- |
| Captain Tsubasa - Eikou no Kiseki | 34 | 19 | 56% |
| GetBackers Dakkanya - Jigoku no Scaramouche | 36 | 1 | 3% |
| Groove Adventure Rave - Hikari to Yami no Daikessen | 54 | 0 | 0% |
| Hikaru no Go | 38 | 0 | 0% |
| Hikaru no Go 2 | 91 | 5 | 6% |
| Kami no Kijutsu - Illusion of the Evil Eyes | 113 | 15 | 13% |
| Rave Master - Special Attack Force! [Groove Adventure Rave - Hikari to Yami no Daikessen 2] | 36 | 0 | 0% |
| Tennis no Ouji-sama - Genius Boys Academy | 34 | 11 | 32% |
| Yu-Gi-Oh! Duel Monsters 5 Expert 1 | 27 | 0 | 0% |
| Yu-Gi-Oh! Duel Monsters 6 Expert 2 | 31 | 31 | 100% |
| Yu-Gi-Oh! Dungeon Dice Monsters | 22 | 1 | 4% |
| Yu-Gi-Oh! The Eternal Duelist Soul | 31 | 31 | 100% |
| Yu-Gi-Oh! Worldwide Edition - Stairway to the Destined Duel [Yu-Gi-Oh! Duel Monsters International] | 31 | 31 | 100% |

Most shared pairs: Yu-Gi-Oh! Duel Monsters 6 Expert 2 + Yu-Gi-Oh! The Eternal Duelist Soul (31); Yu-Gi-Oh! Duel Monsters 6 Expert 2 + Yu-Gi-Oh! Worldwide Edition - Stairway to the Destined Duel [Yu-Gi-Oh! Duel Monsters International] (31); Yu-Gi-Oh! The Eternal Duelist Soul + Yu-Gi-Oh! Worldwide Edition - Stairway to the Destined Duel [Yu-Gi-Oh! Duel Monsters International] (31); Captain Tsubasa - Eikou no Kiseki + Yu-Gi-Oh! Duel Monsters 6 Expert 2 (19); Captain Tsubasa - Eikou no Kiseki + Yu-Gi-Oh! The Eternal Duelist Soul (19); Captain Tsubasa - Eikou no Kiseki + Yu-Gi-Oh! Worldwide Edition - Stairway to the Destined Duel [Yu-Gi-Oh! Duel Monsters International] (19); Kami no Kijutsu - Illusion of the Evil Eyes + Tennis no Ouji-sama - Genius Boys Academy (11); Hikaru no Go 2 + Kami no Kijutsu - Illusion of the Evil Eyes (5); GetBackers Dakkanya - Jigoku no Scaramouche + Yu-Gi-Oh! Dungeon Dice Monsters (1); Hikaru no Go 2 + Tennis no Ouji-sama - Genius Boys Academy (1).

For an MP2000 game the same measure is the share of its recordings that also occur in other games by the same developer. MP2000 games with recordings identical to ones in GUN 2001–2003 PSG+PCM games: none.

## Method

* **Per song:** PSG notes start when a channel starts sounding, its level jumps up (re-trigger) or its pitch moves by ¾ semitone or more. ADSR is read from the per-frame envelope level of each note: attack = frames to 95% of the peak; sustain = the longest flat stretch after the peak; decay = frames from peak to that stretch; release = frames after it (MP2000 PCM: frames after the key-off flag). Role: noise = percussion; tone channels by median pitch (bass below E3, mid to G4, high above).
* **Wave channel:** the 32 (or 64) nibbles playing each frame, reduced to one period (a buffer holding the waveform twice counts once, an octave up), rotated so the fundamental starts at a rising zero, unit RMS, averaged over every frame it sounds.
* **Loudness:** PSG per channel from the hardware state (envelope level × NR50 master × PSG ratio, wave scaled by its waveform RMS) as dB of one full-scale square; PSG and PCM output levels in dBFS from the two separate renders (DirectSound only, PSG only), "while playing" = 100 ms blocks above −60 dBFS.
* **PCM samples:** MP2000 from each DirectSound channel's WaveData (loop flag, loop start, size, rate = freq/1024, i.e. the rate at key 60); GUN from the mixer's channel records in IWRAM (read position, bytes left, step, volume; found per game) and the sample header before the data ([u32 step at the sample's own pitch][u32 length][u32 loop offset or -1]; the 2001 build with 12-byte channels uses [start][params][end] instrument entries and no loop flag, so a loop is read from the channel going back to an earlier position after running out of sample). GUN headers hold a mixer step, not a rate in Hz, so a GUN sample's own rate is the rate it plays at when the step equals that value. Drum = not looping and no clear period (autocorrelation peak after the first zero crossing below 0.5). Sample rate = the sample's own rate; playback rate = what it actually played at.
* **Per game:** median over its songs. **GUN 2001–2003 PSG+PCM profile:** mean over the GUN 2001–2003 PSG+PCM games; spread = their standard deviation.
* **Distance:** per measure |game − GUN 2001–2003 PSG+PCM| ÷ max(a fixed "clearly different" step, the GUN 2001–2003 PSG+PCM spread), capped at 5. A measure GUN 2001–2003 PSG+PCM has and the game lacks (a PSG channel it never uses) counts 5. Category = RMS of its measures; overall = mean of the 11 categories. Steps: 0.1–0.15 for shares of time/notes, ¼ octave for rates, ½ octave for pitch, 1–2 frames for envelope times, 0.12 for sustain levels, 3 dB for levels.
* GUN mixes in software like MP2000 (a RAM buffer DMA'd to the FIFOs), so its hardware handling is directly comparable.
* Nothing here contains ROM data, samples or audio; the scripts read GSF sets you supply.
