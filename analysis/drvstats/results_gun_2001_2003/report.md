# Which MP2000 game is closest to Konami's GUN GBA sound driver, 2001–2003 family (KCE Japan)?

**Mega Man Battle Network [Battle Network Rockman EXE]** (2001, Capcom Production Studio 2) is the closest of 764 MP2000 games, overall distance **0.74**. Next: Tekken Advance (2001) 0.82; Sonic Advance (2001) 0.85; Rockman EXE 4.5 - Real Operation (2004) 0.88; Sonic Advance 3 (2004) 0.89.

Distances are in units of "clearly different" (see *Method*): 0 is identical to the GUN 2001–2003 average, 1 is one clear step away, 5 is the cap. For reference, the GUN 2001–2003 games themselves sit at 0.68–1.27 from their own average.

Closest game per category:

| category | closest MP2000 game | distance | runner-up |
| --- | --- | --- | --- |
| Hardware handling | Tales of Phantasia (USA) (2003) | 0.40 | Tales of Phantasia 0.40 |
| PSG channel use | One Piece - Mezase! King of Berry (2003) | 0.56 | Shikakui Atama wo Marukusuru Advance - Kokugo, Sansuu, Shakai, Rika 0.57 |
| PSG ADSR per channel | Hot Wheels - World Race (2003) | 0.56 | Croket! 4 - Bank no Mori no Mamorigami 0.79 |
| Wave-channel shape | Jurassic Park III - Park Builder [Jurassic Park III - Kyouryuu ni Ai ni Ikou!] (2001) | 0.86 | Boulder Dash EX 0.93 |
| PSG loudness | Road Trip - Shifting Gears [Choro Q Advance 2] [Gadget Racers] (2002) | 0.32 | Mega Man & Bass [Rockman & Forte] 0.37 |
| PCM recordings shared between games | Koro Koro Puzzle - Happy Panechu! (2002) | 0.02 | Puku Puku Tennen Kairanban - Youkoso! Illusion Land he 0.08 |
| PCM loop patterns | Klonoa Heroes - Densetsu no Star Medal (2002) | 0.33 | Hajime no Ippo - The Fighting! 0.36 |
| PCM ADSR | Elemix! (2003) | 0.14 | Super Bust-A-Move [Super Puzzle Bobble Advance] 0.18 |
| PCM channel use | Ultimate Muscle - The Kinnikuman Legacy - The Path of the Superhero [Kinnikuman Nisei - Seigi Choujin he no Michi] (2002) | 0.18 | Batman - Vengeance 0.28 |
| PCM loudness | Jurassic Park III - Park Builder [Jurassic Park III - Kyouryuu ni Ai ni Ikou!] (2001) | 0.25 | Kouchu Ouja Mushiking - Greatest Champion he no Michi 0.27 |
| PCM sample rate | Shin Megami Tensei (2003) | 0.10 | Atelier Marie, Elie & Anis - Soyokaze kara no Dengon 0.15 |

## Data

* **GUN 2001–2003 driver:** 13 games, 445 songs. Each game counts once in the average, whatever its number of songs: Captain Tsubasa - Eikou no Kiseki, GetBackers Dakkanya - Jigoku no Scaramouche, Groove Adventure Rave - Hikari to Yami no Daikessen, Hikaru no Go, Hikaru no Go 2, Kami no Kijutsu - Illusion of the Evil Eyes, Rave Master - Special Attack Force! [Groove Adventure Rave - Hikari to Yami no Daikessen 2], Tennis no Ouji-sama - Genius Boys Academy, Yu-Gi-Oh! Duel Monsters 5 Expert 1, Yu-Gi-Oh! Duel Monsters 6 Expert 2, Yu-Gi-Oh! Dungeon Dice Monsters, Yu-Gi-Oh! The Eternal Duelist Soul, Yu-Gi-Oh! Worldwide Edition - Stairway to the Destined Duel [Yu-Gi-Oh! Duel Monsters International].
* **MP2000:** 764 games, 8111 songs (up to 12 BGM tracks per game, spread over its track list; tracks of 25 s or more; the first 120 s of each).
* Every song was played on the mGBA core (`tools/gsf2wav`) twice: DirectSound only with a per-frame log (`--deep`: sound registers, PSG state, DMA source addresses, FIFO levels, MP2000 SoundInfo and all channel structs), then PSG only, plus a third run logging the GUN mixer's channel records every frame (`--probe`). Everything below is measured from those runs.

The GUN driver is split in two families by its code: the Thumb code each game executes while two songs play (execute-only coverage), with address-only operands masked, compared in 6-instruction windows. Anchors: Captain Tsubasa and the two Rave games (old), Animal Yokochou, Minna no Ouji-sama and the two Mermaid Melody games (new). This family: Hikaru no Go, Yu-Gi-Oh! Duel Monsters 6, Captain Tsubasa, Groove Adventure Rave, Kami no Kijutsu, Tennis no Ouji-sama Genius Boys Academy, Hikaru no Go 2, Rave Master, Yu-Gi-Oh! The Eternal Duelist Soul and Worldwide Edition (30–62 % of windows shared with the old anchors, 3–10 % with the new; Rave Master is a transitional build at 19 % / 20 % and goes with the Rave games), plus the three 2001 games on the earliest build (Dungeon Dice Monsters, GetBackers, Duel Monsters 5: 12-byte mixer channels, no resampling, sharing only 2–5 % of windows with either family). The ranking without those three is given at the end of the overall section.

## Overall ranking (top 40)

| # | game | year | developer | songs | overall | Hardware handling | PSG channel use | PSG ADSR | Wave-channel shape | PSG loudness | Shared PCM recordings | PCM loop patterns | PCM ADSR | PCM channel use | PCM loudness | PCM sample rate | recordings shared with GUN 2001–2003 games |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Mega Man Battle Network [Battle Network Rockman EXE] | 2001 | Capcom Production Studio 2 | 12 | **0.74** | 0.93 | 1.38 | 1.40 | 1.32 | 0.68 | 0.40 | 0.66 | 0.29 | 0.34 | 0.38 | 0.33 | 0 |
| 2 | Tekken Advance | 2001 | Eighting | 10 | **0.82** | 0.44 | 0.83 | 1.16 | 1.16 | 0.89 | 0.73 | 0.96 | 0.25 | 0.94 | 0.70 | 1.00 | 0 |
| 3 | Sonic Advance | 2001 | Sonic Team, Dimps | 12 | **0.85** | 1.52 | 0.81 | 1.63 | 1.31 | 0.81 | 0.16 | 0.86 | 0.69 | 0.75 | 0.45 | 0.41 | 0 |
| 4 | Rockman EXE 4.5 - Real Operation | 2004 | Capcom Production Studio 2 | 12 | **0.88** | 1.53 | 1.32 | 1.06 | 1.43 | 0.80 | 0.53 | 0.75 | 1.24 | 0.44 | 0.28 | 0.27 | 0 |
| 5 | Sonic Advance 3 | 2004 | Dimps | 12 | **0.89** | 1.08 | 1.01 | 1.40 | 1.68 | 0.93 | 1.12 | 0.38 | 0.38 | 0.85 | 0.67 | 0.27 | 0 |
| 6 | Mega Man Battle Network 5 - Team Proto Man [Rockman EXE 5 - Team of Blues] | 2004 | Capcom Production Studio 2 | 12 | **0.89** | 1.30 | 1.56 | 1.28 | 1.23 | 0.62 | 0.31 | 0.74 | 0.41 | 0.90 | 0.96 | 0.50 | 0 |
| 7 | Mega Man Battle Network 4 - Red Sun [Rockman EXE 4 Tournament - Red Sun] | 2003 | Capcom Production Studio 2 | 12 | **0.93** | 1.27 | 1.52 | 1.07 | 1.99 | 0.76 | 0.48 | 0.61 | 1.20 | 0.71 | 0.28 | 0.31 | 0 |
| 8 | Sonic Advance 2 | 2002 | Sonic Team, Dimps | 12 | **0.94** | 1.13 | 0.78 | 1.48 | 1.70 | 0.93 | 1.61 | 0.76 | 0.56 | 0.60 | 0.50 | 0.28 | 0 |
| 9 | Mega Man Battle Network 6 - Cybeast Gregar [Rockman EXE 6 - Dennoujuu Gregar] | 2005 | Capcom Production Studio 2 | 12 | **0.94** | 0.98 | 1.67 | 1.11 | 1.30 | 0.51 | 0.25 | 0.72 | 1.82 | 0.64 | 0.98 | 0.42 | 0 |
| 10 | Mega Man Battle Network 3 White [Battle Network Rockman EXE 3] | 2002 | Capcom Production Studio 2 | 12 | **0.96** | 1.14 | 1.79 | 0.82 | 1.35 | 0.91 | 0.27 | 0.69 | 1.91 | 0.45 | 0.90 | 0.27 | 0 |
| 11 | Summon Night - Craft Sword Monogatari - Hajimari no Ishi | 2005 | Flight-Plan | 12 | **0.96** | 0.46 | 1.03 | 1.07 | 1.05 | 0.64 | 1.09 | 0.82 | 1.09 | 0.62 | 0.90 | 1.76 | 0 |
| 12 | Final Fight One | 2001 | Capcom Production Studio 3 | 12 | **0.99** | 1.30 | 1.28 | 1.32 | 1.50 | 1.06 | 0.60 | 0.95 | 0.31 | 1.14 | 0.62 | 0.76 | 0 |
| 13 | No No No Puzzle Chailien | 2005 | Nintendo | 12 | **0.99** | 0.46 | 0.99 | 1.07 | 1.19 | 1.21 | 1.09 | 1.17 | 0.48 | 0.47 | 1.28 | 1.47 | 0 |
| 14 | One Piece - Going Baseball Kaizoku Yakyuu | 2004 | Now Production | 12 | **1.03** | 1.53 | 0.58 | 1.86 | 1.15 | 0.94 | 0.29 | 1.49 | 0.29 | 0.64 | 0.68 | 1.91 | 0 |
| 15 | Mega Man Battle Network 2 [Battle Network Rockman EXE 2] | 2001 | Capcom Production Studio 2 | 12 | **1.04** | 0.98 | 1.75 | 0.89 | 1.26 | 0.93 | 0.79 | 0.58 | 2.32 | 0.96 | 0.68 | 0.26 | 0 |
| 16 | Mario Kart - Super Circuit [Mario Kart Advance] | 2001 | Intelligent Systems | 12 | **1.06** | 0.86 | 1.00 | 1.12 | 1.25 | 1.21 | 0.93 | 0.95 | 0.54 | 0.61 | 0.89 | 2.28 | 0 |
| 17 | Power Pro Kun Pocket 3 | 2001 | Konami | 12 | **1.07** | 1.33 | 1.89 | 1.06 | 1.22 | 0.98 | 0.50 | 1.24 | 0.94 | 0.82 | 0.70 | 1.14 | 0 |
| 18 | One Piece - Nanatsu Shima no Daihihou | 2002 | cavia | 12 | **1.09** | 1.46 | 0.79 | 1.82 | 1.79 | 0.64 | 0.62 | 0.86 | 1.08 | 1.36 | 1.28 | 0.27 | 0 |
| 19 | Summon Night - Swordcraft Story 2 [Summon Night - Craft Sword Monogatari 2] | 2004 | Flight-Plan | 12 | **1.10** | 0.46 | 0.76 | 1.08 | 1.16 | 0.65 | 0.71 | 1.62 | 1.64 | 1.22 | 0.60 | 2.19 | 0 |
| 20 | Klonoa Heroes - Densetsu no Star Medal | 2002 | Namco | 12 | **1.10** | 1.71 | 1.28 | 1.70 | 1.28 | 0.79 | 0.79 | 0.33 | 1.30 | 0.43 | 1.12 | 1.38 | 0 |
| 21 | Sonic Pinball Party | 2003 | Sonic Team, Jupiter | 12 | **1.10** | 1.65 | 1.61 | 1.70 | 1.65 | 0.90 | 0.72 | 0.97 | 1.17 | 0.87 | 0.62 | 0.26 | 0 |
| 22 | Gyakuten Saiban | 2001 | Capcom Production Studio 4 | 12 | **1.10** | 1.59 | 1.28 | 1.64 | 1.45 | 0.92 | 0.96 | 0.99 | 0.28 | 0.56 | 0.62 | 1.85 | 0 |
| 23 | Pawa Poke Dash | 2006 | Konami | 12 | **1.13** | 1.29 | 2.16 | 1.00 | 1.03 | 1.17 | 1.11 | 1.06 | 0.68 | 1.36 | 0.71 | 0.88 | 0 |
| 24 | Mermaid Melody - Pichi Pichi Pitch - Pichi Pichi Party | 2003 | KCE Japan, Atelier Double | 12 | **1.13** | 0.80 | 1.20 | 1.03 | 1.35 | 0.81 | 0.70 | 1.47 | 1.60 | 1.13 | 0.74 | 1.62 | 0 |
| 25 | Hot Wheels - World Race | 2003 | Climax Group | 6 | **1.14** | 1.00 | 0.83 | 0.56 | 1.35 | 0.98 | 1.82 | 1.50 | 0.77 | 1.12 | 0.80 | 1.77 | 0 |
| 26 | NiGHTS Into Dreams - Score Attack | 2002 | Sonic Team | 1 | **1.14** | 1.65 | 1.02 | 2.38 | 1.74 | 0.65 | 2.03 | 0.51 | 1.15 | 0.57 | 0.58 | 0.26 | 0 |
| 27 | Sentouin Yamada Hajime | 2004 | Rokumendo | 12 | **1.15** | 0.78 | 0.75 | 1.06 | 1.98 | 1.35 | 0.81 | 0.62 | 1.51 | 1.31 | 1.65 | 0.81 | 0 |
| 28 | Ultimate Muscle - The Kinnikuman Legacy - The Path of the Superhero [Kinnikuman Nisei - Seigi Choujin he no Michi] | 2002 | ShunDa | 12 | **1.15** | 0.80 | 1.38 | 1.17 | 1.43 | 1.23 | 1.71 | 1.15 | 0.30 | 0.18 | 1.88 | 1.46 | 0 |
| 29 | Kouchu Ouja Mushiking - Greatest Champion he no Michi | 2005 | Mushiking Team, Intense | 12 | **1.18** | 1.31 | 1.12 | 1.57 | 1.73 | 0.63 | 0.59 | 1.12 | 1.77 | 0.92 | 0.27 | 1.91 | 0 |
| 30 | Scan Hunter - Sennen Kaigyo wo Oe! | 2002 | PCCW Japan | 12 | **1.18** | 1.37 | 1.02 | 1.35 | 1.42 | 1.08 | 1.94 | 0.95 | 0.37 | 0.31 | 0.70 | 2.42 | 0 |
| 31 | Summon Night - Swordcraft Story [Summon Night - Craft Sword Monogatari] | 2003 | Flight-Plan | 12 | **1.18** | 0.89 | 1.06 | 1.12 | 1.10 | 0.62 | 1.23 | 1.52 | 0.41 | 2.15 | 1.31 | 1.54 | 0 |
| 32 | Croket! 3 - Granyuu Oukoku no Nazo | 2003 | Will, KCE Studios | 12 | **1.19** | 0.99 | 1.01 | 1.28 | 1.28 | 0.83 | 0.77 | 1.47 | 0.55 | 1.48 | 0.90 | 2.46 | 0 |
| 33 | Granbo | 2001 | Capcom | 12 | **1.19** | 0.91 | 1.61 | 1.63 | 1.35 | 1.17 | 0.65 | 0.62 | 1.12 | 1.19 | 0.95 | 1.84 | 0 |
| 34 | Nicktoons Racing | 2002 | Crawfish | 10 | **1.19** | 1.04 | 0.86 | 1.07 | 1.35 | 0.77 | 1.09 | 2.38 | 0.39 | 1.39 | 1.99 | 0.74 | 0 |
| 35 | Power Pro Kun Pocket 7 | 2004 | Konami | 12 | **1.19** | 1.29 | 2.03 | 1.15 | 1.27 | 1.39 | 1.01 | 1.03 | 0.77 | 1.41 | 0.87 | 0.88 | 0 |
| 36 | Kuru Kuru Kururin | 2001 | Eighting | 12 | **1.20** | 1.30 | 1.32 | 1.48 | 1.41 | 0.63 | 0.81 | 0.80 | 2.02 | 1.36 | 0.52 | 1.52 | 0 |
| 37 | DK - King of Swing [Bura Bura Donkey] | 2005 | Paon | 12 | **1.20** | 1.13 | 1.96 | 1.28 | 1.28 | 1.14 | 0.74 | 1.34 | 0.60 | 0.64 | 1.02 | 2.08 | 0 |
| 38 | RPG Tsukuru Advance | 2003 | Enterbrain | 12 | **1.21** | 1.11 | 0.78 | 1.57 | 1.18 | 0.83 | 1.94 | 1.05 | 2.30 | 1.29 | 0.90 | 0.33 | 0 |
| 39 | J-League Pocket | 2001 | KCE Osaka, Major A | 12 | **1.21** | 0.87 | 1.95 | 1.22 | 2.01 | 1.68 | 0.38 | 0.85 | 0.67 | 1.16 | 0.83 | 1.67 | 0 |
| 40 | Shining Force - Resurrection of the Dark Dragon [Shining Force - Kuroki Ryuu no Fukkatsu] | 2004 | Amusement Vision, Climax | 12 | **1.21** | 0.85 | 1.63 | 1.60 | 1.22 | 0.78 | 0.57 | 1.12 | 0.58 | 1.31 | 0.76 | 2.87 | 0 |

The full list is in `ranking.csv`.

**Without the three 2001 games on the earliest build (Dungeon Dice Monsters, GetBackers, Duel Monsters 5):** closest Tekken Advance (2001) 0.91; Sonic Advance (2001) 0.97; Sonic Advance 3 (2004) 0.98; Mega Man Battle Network [Battle Network Rockman EXE] (2001) 1.01; Mega Man Battle Network 4 - Red Sun [Rockman EXE 4 Tournament - Red Sun] (2003) 1.03.

## The GUN 2001–2003 games against their own average

Each GUN 2001–2003 game against the GUN 2001–2003 average it is part of: how far the driver's own games spread, category by category.

| game | overall | Hardware handling | PSG channel use | PSG ADSR | Wave-channel shape | PSG loudness | Shared PCM recordings | PCM loop patterns | PCM ADSR | PCM channel use | PCM loudness | PCM sample rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Groove Adventure Rave - Hikari to Yami no Daikessen | 0.68 | 0.46 | 0.98 | 0.53 | 0.97 | 0.71 | 0.73 | 0.85 | 0.18 | 0.66 | 0.91 | 0.46 |
| Yu-Gi-Oh! Duel Monsters 5 Expert 1 | 0.72 | 1.04 | 0.64 | 0.49 | 1.26 | 0.78 | 0.81 | 0.74 | 0.30 | 0.66 | 0.64 | 0.59 |
| GetBackers Dakkanya - Jigoku no Scaramouche | 0.80 | 0.93 | 0.55 | 0.39 | 1.16 | 0.77 | 0.53 | 0.59 | 0.69 | 1.54 | 1.04 | 0.66 |
| Yu-Gi-Oh! Dungeon Dice Monsters | 0.85 | 0.95 | 0.69 | 0.44 | 1.22 | 0.69 | 1.03 | 0.73 | 0.77 | 1.48 | 0.76 | 0.56 |
| Rave Master - Special Attack Force! [Groove Adventure Rave - Hikari to Yami no Daikessen 2] | 0.86 | 0.79 | 1.32 | 0.49 | 0.88 | 1.15 | 0.58 | 0.98 | 0.41 | 0.57 | 0.80 | 1.54 |
| Kami no Kijutsu - Illusion of the Evil Eyes | 0.92 | 0.53 | 0.72 | 0.56 | 0.86 | 1.30 | 1.71 | 1.02 | 0.40 | 1.11 | 0.84 | 1.04 |
| Tennis no Ouji-sama - Genius Boys Academy | 0.92 | 0.46 | 0.71 | 0.35 | 4.13 | 0.83 | 0.19 | 1.11 | 0.37 | 0.29 | 0.54 | 1.16 |
| Yu-Gi-Oh! The Eternal Duelist Soul | 0.99 | 0.41 | 2.03 | 2.53 | 0.90 | 1.70 | 1.25 | 0.57 | 0.24 | 0.40 | 0.47 | 0.46 |
| Yu-Gi-Oh! Worldwide Edition - Stairway to the Destined Duel [Yu-Gi-Oh! Duel Monsters International] | 1.00 | 0.41 | 2.03 | 2.54 | 0.90 | 1.70 | 1.25 | 0.57 | 0.24 | 0.40 | 0.47 | 0.46 |
| Captain Tsubasa - Eikou no Kiseki | 1.02 | 0.46 | 2.09 | 2.77 | 0.90 | 1.67 | 0.48 | 0.56 | 0.29 | 1.12 | 0.38 | 0.46 |
| Hikaru no Go | 1.10 | 0.39 | 0.97 | 0.57 | 4.18 | 0.95 | 0.56 | 1.46 | 0.32 | 1.46 | 0.85 | 0.46 |
| Yu-Gi-Oh! Duel Monsters 6 Expert 2 | 1.22 | 0.41 | 2.83 | 3.54 | 0.90 | 2.29 | 1.25 | 0.56 | 0.25 | 0.46 | 0.46 | 0.46 |
| Hikaru no Go 2 | 1.27 | 0.81 | 1.24 | 0.63 | 4.08 | 1.75 | 1.37 | 0.98 | 0.15 | 1.01 | 0.94 | 1.00 |

## The GUN 2003–2006 games against the GUN 2001–2003 profile

The same distances, for the 15 GUN 2003–2006 games (kept out of the GUN 2001–2003 average). Median overall **1.42**, against 0.68–1.27 for the GUN 2001–2003 games themselves and 0.74 for the closest MP2000 game. Rank = where each would place among the MP2000 games.

| game | year | overall | would rank | Hardware handling | PSG channel use | PSG ADSR | Wave-channel shape | PSG loudness | Shared PCM recordings | PCM loop patterns | PCM ADSR | PCM channel use | PCM loudness | PCM sample rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Tennis no Ouji-sama 2004 - Glorious Gold | 2004 | 0.96 | 12 | 0.96 | 1.58 | 0.49 | 0.56 | 1.04 | 0.93 | 2.12 | 0.23 | 0.64 | 1.28 | 0.77 |
| Hunter X Hunter - Minna Tomodachi Daisakusen!! | 2003 | 0.97 | 12 | 0.94 | 1.61 | 0.47 | 0.97 | 1.65 | 0.59 | 1.09 | 0.45 | 0.79 | 0.81 | 1.31 |
| Tennis no Ouji-sama - Aim at the Victory! | 2002 | 1.15 | 28 | 0.98 | 2.16 | 2.54 | 0.87 | 2.08 | 0.29 | 0.90 | 0.46 | 0.38 | 0.68 | 1.34 |
| Yu-Gi-Oh! Ultimate Masters - World Championship 2006 [Yu-Gi-Oh! Duel Monsters Expert 2006] | 2006 | 1.17 | 29 | 0.84 | 0.96 | 0.50 | 0.51 | 1.76 | 2.27 | 0.85 | 0.32 | 1.31 | 1.24 | 2.25 |
| Tennis no Ouji-sama 2003 - Passion Red | 2003 | 1.24 | 46 | 0.97 | 2.21 | 2.52 | 1.01 | 2.05 | 0.18 | 1.25 | 0.27 | 1.24 | 0.75 | 1.17 |
| Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] | 2005 | 1.24 | 47 | 1.01 | 1.45 | 0.58 | 0.93 | 1.46 | 1.80 | 1.58 | 0.54 | 1.16 | 1.01 | 2.14 |
| Minna no Ouji-sama | 2003 | 1.42 | 114 | 0.78 | 1.87 | 0.71 | 2.85 | 2.01 | 1.85 | 0.73 | 0.21 | 1.15 | 0.86 | 2.60 |
| Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki | 2005 | 1.42 | 114 | 1.01 | 2.34 | 2.54 | 0.64 | 2.02 | 2.04 | 0.61 | 0.14 | 1.15 | 0.87 | 2.25 |
| Gegege no Kitarou - Kikiippatsu! Youkai Rettou | 2003 | 1.48 | 129 | 0.99 | 2.37 | 2.54 | 1.38 | 2.21 | 2.01 | 0.96 | 0.58 | 1.07 | 1.11 | 1.04 |
| Shaman King - Master of Spirits 2 | 2005 | 1.50 | 135 | 0.82 | 2.47 | 2.63 | 0.58 | 2.03 | 1.79 | 1.28 | 0.61 | 1.34 | 0.69 | 2.25 |
| Shaman King - Master of Spirits | 2004 | 1.51 | 140 | 1.00 | 2.69 | 2.58 | 0.79 | 1.94 | 1.68 | 1.01 | 0.97 | 1.10 | 0.59 | 2.25 |
| Yu-Gi-Oh! 7 Trials to Glory - World Championship Tournament 2005 [Yu-Gi-Oh! Duel Monsters International 2] | 2004 | 1.57 | 166 | 0.80 | 2.56 | 2.61 | 1.47 | 2.02 | 1.60 | 1.15 | 0.36 | 1.04 | 0.66 | 3.02 |
| Yu-Gi-Oh! World Championship Tournament 2004 [Yu-Gi-Oh! Duel Monsters Expert 3] | 2004 | 2.18 | 344 | 1.05 | 3.08 | 3.57 | 5.00 | 2.73 | 1.61 | 0.77 | 0.86 | 1.56 | 1.11 | 2.64 |
| Mermaid Melody - Pichi Pichi Pitch | 2003 | 2.84 | 561 | 1.60 | 4.16 | 5.00 | 5.00 | 5.00 | 1.83 | 1.22 | 0.32 | 1.61 | 2.38 | 3.08 |
| Mermaid Melody - Pichi Pichi Pitch - Pichi Pichitto Live Start! | 2004 | 2.90 | 595 | 1.48 | 4.16 | 5.00 | 5.00 | 5.00 | 2.85 | 1.21 | 0.29 | 1.55 | 2.29 | 3.02 |

## GUN 2001–2003 profile against MP2000, category by category

GUN 2001–2003 = mean of the 13 games (± their spread). MP2000 = median over all MP2000 games. Last column: Mega Man Battle Network [Battle Network Rockman EXE].

### Hardware handling

Closest: Tales of Phantasia (USA) 0.40, Tales of Phantasia 0.40, Shin Megami Tensei Devil Children - Puzzle de Call! 0.43, Tekken Advance 0.44, Shaman King - Chou Senjiryakketsu 2 0.46, Shaman King - Chou Senjiryakketsu 3 0.46, Jissen Pachi-Slot Hisshouhou! Juuou Advance 0.46, Summon Night - Craft Sword Monogatari - Hajimari no Ishi 0.46, No No No Puzzle Chailien 0.46, Summon Night - Swordcraft Story 2 [Summon Night - Craft Sword Monogatari 2] 0.46.

| measure | GUN 2001–2003 | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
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

Closest: One Piece - Mezase! King of Berry 0.56, Shikakui Atama wo Marukusuru Advance - Kokugo, Sansuu, Shakai, Rika 0.57, One Piece - Going Baseball Kaizoku Yakyuu 0.58, Zettai Zetsumei Dangerous Jiisan Tsuu - Ikari no Oshioki Blues 0.59, Zettai Zetsumei Dangerous Jiisan 3 - Hateshinaki Mamonogatari 0.59, Gakuen Alice - Dokidoki Fushigi Taiken 0.64, Shin Bokura no Taiyou - Gyakushuu no Sabata 0.69, Zero One SP 0.70, King of Fighters EX, The - Neo Blood 0.72, Kiss x Kiss - Seirei Gakuen 0.75.

| measure | GUN 2001–2003 | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
| --- | --- | --- | --- | --- |
| PSG channels sounding at once | 1.73 | 0.60 | 0.00 | 3.19 |
| PSG channels used | 2.81 | 0.91 | 0.00 | 4.00 |
| noise: 7-bit mode | 0% | 0.00 | 0% | 0% |
| noise: centred | 100% | 0.00 | 100% | 100% |
| noise: clock settings (log2) | 1.0 | 0.00 | 1.0 | 2.4 |
| noise: notes per second (log2 1+n) | 3.1 | 0.36 | 4.4 | 4.1 |
| noise: role | off 59%, perc 41% | 0.35 | – | perc 100% |
| noise: time sounding | 7% | 0.10 | 0% | 46% |
| square 1: centred | 92% | 0.19 | 100% | 23% |
| square 1: duty | 50% 98% | 0.03 | – | 50% 50%, 75% 50% |
| square 1: median pitch (octaves) | B4 | 9.1 st | A4 | D5 |
| square 1: notes per second (log2 1+n) | 3.7 | 0.28 | 3.1 | 3.8 |
| square 1: role | high 64%, mid 16%, bass 14%, off 5% | 0.28 | – | high 67%, bass 17%, mid 17% |
| square 1: sweep in use | 0% | 0.00 | 0% | 0% |
| square 1: time sounding | 70% | 0.22 | 0% | 88% |
| square 2: centred | 97% | 0.10 | 100% | 100% |
| square 2: duty | 50% 99% | 0.02 | – | 50% 96% |
| square 2: median pitch (octaves) | F4 | 7.1 st | G4 | D#5 |
| square 2: notes per second (log2 1+n) | 3.2 | 0.54 | 3.0 | 2.2 |
| square 2: role | off 44%, mid 25%, high 24%, bass 7% | 0.50 | – | high 100% |
| square 2: time sounding | 37% | 0.35 | 0% | 73% |
| wave: centred | 94% | 0.21 | 100% | 100% |
| wave: median pitch (octaves) | C3 | 10.1 st | A2 | G#2 |
| wave: notes per second (log2 1+n) | 2.8 | 0.52 | 2.8 | 3.5 |
| wave: role | bass 62%, off 17%, mid 13%, high 8% | 0.41 | – | bass 83%, high 17% |
| wave: time sounding | 56% | 0.28 | 0% | 92% |

### PSG ADSR

Closest: Hot Wheels - World Race 0.56, Croket! 4 - Bank no Mori no Mamorigami 0.79, Mega Man Battle Network 3 White [Battle Network Rockman EXE 3] 0.82, World Advance Soccer - Shouri he no Michi 0.83, Mega Man Battle Network 2 [Battle Network Rockman EXE 2] 0.89, Card e-Reader 0.95, Guilty Gear X - Advance Edition 0.95, Tantei Gakuen Q - Meitantei wa Kimi da! 0.97, e-Reader [Card e-Reader+] 0.98, Isseki Hacchou - Kore 1-pon de 8 Shurui! 0.99.

| measure | GUN 2001–2003 | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
| --- | --- | --- | --- | --- |
| noise: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| noise: decay (frames) | 0.68 | 0.39 | 1.00 | 2.00 |
| noise: envelope type | flat 96% | 0.06 | – | decay-sustain 51%, flat 49% |
| noise: note length (log2 frames) | 3 | 0.62 | 3 | 4 |
| noise: peak level (of 15) | 0.18 | 0.05 | 0.13 | 0.23 |
| noise: release (frames) | 0.21 | 0.67 | 0.00 | 1.28 |
| noise: sustain (of peak) | 99% | 0.03 | 72% | 67% |
| square 1: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| square 1: decay (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| square 1: envelope type | flat 93%, decay-sustain 7% | 0.07 | – | flat 88%, decay-sustain 11% |
| square 1: note length (log2 frames) | 7 | 0.39 | 9 | 10 |
| square 1: peak level (of 15) | 0.38 | 0.17 | 0.18 | 0.29 |
| square 1: release (frames) | 0.39 | 0.51 | 0.28 | 3.43 |
| square 1: sustain (of peak) | 99% | 0.02 | 98% | 96% |
| square 2: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| square 2: decay (frames) | 0.70 | 2.10 | 0.00 | 0.00 |
| square 2: envelope type | flat 89%, decay-sustain 11% | 0.16 | – | flat 58%, decay-sustain 42% |
| square 2: note length (log2 frames) | 8 | 0.72 | 9 | 14 |
| square 2: peak level (of 15) | 0.34 | 0.15 | 0.17 | 0.40 |
| square 2: release (frames) | 1.83 | 4.62 | 0.41 | 3.69 |
| square 2: sustain (of peak) | 98% | 0.07 | 98% | 86% |
| wave: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| wave: decay (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| wave: envelope type | flat 100% | 0.00 | – | flat 88%, decay-sustain 12% |
| wave: note length (log2 frames) | 10 | 0.43 | 10 | 12 |
| wave: peak level (of 15) | 0.97 | 0.07 | 0.40 | 0.40 |
| wave: release (frames) | 0.02 | 0.06 | 0.00 | 3.47 |
| wave: sustain (of peak) | 100% | 0.00 | 100% | 95% |

### Wave-channel shape

Closest: Jurassic Park III - Park Builder [Jurassic Park III - Kyouryuu ni Ai ni Ikou!] 0.86, Boulder Dash EX 0.93, Batman - Vengeance 1.02, Pawa Poke Dash 1.03, Puzzle League [Panel de Pon] [Multiboot] 1.04, Puyo Pop [Minna de Puyo Puyo] 1.05, Summon Night - Craft Sword Monogatari - Hajimari no Ishi 1.05, Shaman King - Chou Senjiryakketsu 3 1.09, Shaman King - Chou Senjiryakketsu 2 1.09, Summon Night - Swordcraft Story [Summon Night - Craft Sword Monogatari] 1.10.

| measure | GUN 2001–2003 | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
| --- | --- | --- | --- | --- |
| distinct waveforms per song (log2) | 4.0 | 1.26 | 1.0 | 1.0 |

GUN 2001–2003's average wave-channel waveform (one period, phase-aligned, unit RMS) and its harmonics 1–8: 0.71, 0.20, 0.26, 0.02, 0.18, 0.07, 0.16, 0.02. `wave_shapes.png` plots it against the closest games.

### PSG loudness

Closest: Road Trip - Shifting Gears [Choro Q Advance 2] [Gadget Racers] 0.32, Mega Man & Bass [Rockman & Forte] 0.37, Gadget Racers [Choro Q Advance] [Penny Racers] 0.45, Natural 2 -Duo- 0.50, Mega Man Battle Network 6 - Cybeast Gregar [Rockman EXE 6 - Dennoujuu Gregar] 0.51, King of Fighters EX, The - Neo Blood 0.52, Breath of Fire II [Breath of Fire II - Shimei no Ko] 0.56, Puyo Pop [Minna de Puyo Puyo] 0.56, Puku Puku Tennen Kairanban 0.56, e-Reader [Card e-Reader+] 0.56.

| measure | GUN 2001–2003 | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
| --- | --- | --- | --- | --- |
| PSG output while playing (dBFS) | -27.5 | 5.20 | -34.3 | -26.5 |
| PSG total, model (dB) | -6.7 | 5.28 | -12.6 | -4.5 |
| noise: level while sounding (dB) | -15.0 | 2.62 | -17.3 | -11.5 |
| noise: share of PSG power | 1% | 0.03 | 0% | 8% |
| square 1: level while sounding (dB) | -9.0 | 4.64 | -14.4 | -10.2 |
| square 1: share of PSG power | 39% | 0.13 | 25% | 21% |
| square 2: level while sounding (dB) | -10.1 | 4.40 | -15.0 | -7.5 |
| square 2: share of PSG power | 20% | 0.23 | 21% | 27% |
| wave: level while sounding (dB) | -8.8 | 4.52 | -12.0 | -7.6 |
| wave: share of PSG power | 36% | 0.22 | 26% | 39% |

### Shared PCM recordings

Closest: Koro Koro Puzzle - Happy Panechu! 0.02, Puku Puku Tennen Kairanban - Youkoso! Illusion Land he 0.08, Kirby - Nightmare in Dream Land [Hoshi no Kirby - Yume no Izumi Deluxe] 0.10, TMNT [TMNT - Teenage Mutant Ninja Turtles] 0.10, Mega Man Zero 3 [Rockman Zero 3] 0.11, Jurassic Park III - Island Attack [Jurassic Park III - Advanced Action] [Jurassic Park III - Dino Attack] 0.12, Sonic Advance 0.16, Zatch Bell! - Electric Arena [Konjiki no Gashbell!! - Unare! Yuujou no Zakeru] 0.17, Yuurei Yashiki no Nijuuyon Jikan 0.19, Gambler Densetsu Tetsuya - Yomigaeru Densetsu 0.20.

| measure | GUN 2001–2003 | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
| --- | --- | --- | --- | --- |
| distinct recordings heard (log2) | 39.6 | 0.66 | 27.0 | 31.0 |
| recordings shared with the same developer's other games | 32% | 0.40 | 0% | 26% |

### PCM loop patterns

Closest: Klonoa Heroes - Densetsu no Star Medal 0.33, Hajime no Ippo - The Fighting! 0.36, Sonic Advance 3 0.38, Lilliput Oukoku - Lillimoni to Issho Puni! 0.43, Dogz [Kawaii Koinu Wonderful] 0.50, Zettai Zetsumei Dangerous Jiisan Tsuu - Ikari no Oshioki Blues 0.50, NiGHTS Into Dreams - Score Attack 0.51, Wild, The 0.53, Zettai Zetsumei Dangerous Jiisan - Shijou Saikyou no Dogeza 0.54, Advance Guardian Heroes 0.54.

| measure | GUN 2001–2003 | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
| --- | --- | --- | --- | --- |
| all notes on a looping sample | 38% | 0.17 | 59% | 40% |
| drum samples: notes on a looping sample | 0% | 0.00 | 0% | 0% |
| drum samples: sample length (log2 ms) | 227 ms | 0.27 | 185 ms | 210 ms |
| melodic samples: notes on a looping sample | 61% | 0.22 | 83% | 92% |
| melodic samples: sample length (log2 ms) | 360 ms | 0.71 | 548 ms | 283 ms |
| melodic: loop length (log2 ms) | 211 ms | 0.90 | 191 ms | 243 ms |
| melodic: loop start (of sample) | 31% | 0.31 | 60% | 2% |
| melodic: loops under 50 ms | 5% | 0.10 | 2% | 0% |

### PCM ADSR

Closest: Elemix! 0.14, Super Bust-A-Move [Super Puzzle Bobble Advance] 0.18, Futari wa Pretty Cure Max Heart - Maji Maji! Fight de IN Janai 0.18, Kinniku Banzuke - Kongou-kun no Daibouken! 0.18, Pinobee - Wings of Adventure [Pinobee no Daibouken - Quest of Heart] 0.18, Advance Wars 2 - Black Hole Rising 0.18, Advance Wars 0.18, Yu Yu Hakusho - Ghost Files - Spirit Detective 0.18, Yu Yu Hakusho — Ghost Files – Spirit Detective 0.18, Futari wa Pretty Cure - Arienaai! Yume no Sono wa Daimeikyuu 0.18.

| measure | GUN 2001–2003 | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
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
| melodic samples: note length (log2 frames) | 9 | 0.40 | 15 | 11 |
| melodic samples: release (frames) | 0.59 | 0.86 | 4.74 | 0.84 |
| melodic samples: sustain (of peak) | 99% | 0.02 | 100% | 100% |

### PCM channel use

Closest: Ultimate Muscle - The Kinnikuman Legacy - The Path of the Superhero [Kinnikuman Nisei - Seigi Choujin he no Michi] 0.18, Batman - Vengeance 0.28, Scan Hunter - Sennen Kaigyo wo Oe! 0.31, Mega Man Battle Network [Battle Network Rockman EXE] 0.34, Initial D - Another Stage 0.35, Zatch Bell! - Electric Arena [Konjiki no Gashbell!! - Unare! Yuujou no Zakeru] 0.39, Monster Rancher Advance [Monster Farm Advance] 0.39, Klonoa Heroes - Densetsu no Star Medal 0.43, Street Jam Basketball 0.43, Rockman EXE 4.5 - Real Operation 0.44.

| measure | GUN 2001–2003 | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
| --- | --- | --- | --- | --- |
| PCM notes that are drums | 37% | 0.13 | 22% | 45% |
| PCM voices sounding at once | 2.23 | 1.02 | 4.15 | 2.14 |
| drum samples: notes per second (log2 1+n) | 3.2 | 0.34 | 3.7 | 3.5 |
| melodic samples: notes per second (log2 1+n) | 5.8 | 0.80 | 10.0 | 4.4 |
| time with 2+ PCM voices | 67% | 0.30 | 97% | 71% |
| time with 3+ PCM voices | 40% | 0.32 | 88% | 27% |
| time with any PCM | 91% | 0.13 | 100% | 95% |

### PCM loudness

Closest: Jurassic Park III - Park Builder [Jurassic Park III - Kyouryuu ni Ai ni Ikou!] 0.25, Kouchu Ouja Mushiking - Greatest Champion he no Michi 0.27, Rockman EXE 4.5 - Real Operation 0.28, Mega Man Battle Network 4 - Red Sun [Rockman EXE 4 Tournament - Red Sun] 0.28, Minna no Soft Series - Shanghai 0.34, Legend of Zelda, The - The Minish Cap [Zelda no Densetsu - Fushigi no Boushi] 0.36, Zooo [Minna no Soft Series - Zooo] 0.36, Tantei Gakuen Q - Meitantei wa Kimi da! 0.37, Mega Man Battle Network [Battle Network Rockman EXE] 0.38, Silk to Cotton 0.39.

| measure | GUN 2001–2003 | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
| --- | --- | --- | --- | --- |
| PCM loudness range (dB) | 11.6 | 5.51 | 7.7 | 14.1 |
| PCM output overall (dBFS) | -25.6 | 1.37 | -28.2 | -26.6 |
| PCM output while playing (dBFS) | -25.3 | 1.47 | -28.1 | -26.6 |
| PCM peak (dBFS) | -11.6 | 1.38 | -12.6 | -11.5 |
| PSG minus PCM level (dB) | -2.2 | 4.83 | -5.4 | -0.1 |

### PCM sample rate

Closest: Shin Megami Tensei 0.10, Atelier Marie, Elie & Anis - Soyokaze kara no Dengon 0.15, Demon Driver - Time to Burn Rubber! 0.15, Hanafuda, Trump, Mahjong - Depachika Wayouchuu 0.15, Toy Robo Force 0.15, Fushigi no Kuni no Alice 0.15, Wild Thornberrys Movie, The 0.15, Daisenryaku 0.15, Stadium Games 0.15, Don-chan Puzzle - Hanabi de Dohn! Advance 0.15.

| measure | GUN 2001–2003 | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
| --- | --- | --- | --- | --- |
| all notes: sample rate (octaves) | 11.2 kHz | 0.27 | 14.0 kHz | 10.5 kHz |
| all notes: spread of sample rates (IQR, octaves) | 0.05 | 0.08 | 0.21 | 0.00 |
| distinct recordings at 16 kHz or more | 4% | 0.09 | 20% | 0% |
| distinct recordings: median sample rate (octaves) | 11.0 kHz | 0.22 | 14.7 kHz | 10.5 kHz |
| drum samples: playback rate (octaves) | 11.1 kHz | 0.26 | 15.8 kHz | 10.5 kHz |
| drum samples: sample rate (octaves) | 11.1 kHz | 0.26 | 15.8 kHz | 10.5 kHz |
| drum samples: spread of sample rates (IQR, octaves) | 0.02 | 0.03 | 0.00 | 0.00 |
| melodic samples: playback rate (octaves) | 11.1 kHz | 0.23 | 15.8 kHz | 10.5 kHz |
| melodic samples: sample rate (octaves) | 11.1 kHz | 0.23 | 13.4 kHz | 10.5 kHz |
| melodic samples: spread of sample rates (IQR, octaves) | 0.05 | 0.08 | 0.07 | 0.21 |

## GUN 2001–2003: how the PCM channels are used

A software mixer in IWRAM mixes the voices into a RAM buffer that DMA streams to the FIFOs; each mixer channel record holds the read position in ROM, the bytes left, the resampling step and a volume byte; PCM ADSR is read from that volume byte frame by frame. Game averages: 2.23 PCM voices sounding at once (95th percentile 3.5, most 4.4); 5.5 mixer channels used per song; PCM sounding 91% of the time, two or more voices 67%, three or more 40%.

| notes on | notes/s | drum notes | notes on looping samples | sample rate | playback rate | time busy |
| --- | --- | --- | --- | --- | --- | --- |
| melodic samples | 6.8 | 0% | 61% | 11.2 kHz | 11.2 kHz | 159% |
| drum samples | 3.3 | 100% | 0% | 11.3 kHz | 11.3 kHz | 62% |
| all notes | 10.2 | 37% | 38% | 11.4 kHz | 11.3 kHz | 225% |

PSG roles per GUN 2001–2003 game (most common role of each channel over its songs):

| game | square 1 | square 2 | wave | noise |
| --- | --- | --- | --- | --- |
| Captain Tsubasa - Eikou no Kiseki | high (15/21) | off (20/21) | bass (21/21) | off (21/21) |
| GetBackers Dakkanya - Jigoku no Scaramouche | high (21/27) | mid (18/27) | bass (23/27) | perc (22/27) |
| Groove Adventure Rave - Hikari to Yami no Daikessen | high (24/25) | high (19/25) | bass (21/25) | perc (25/25) |
| Hikaru no Go | bass (27/32) | mid (22/32) | mid (22/32) | perc (16/32) |
| Hikaru no Go 2 | high (11/24) | bass (17/24) | off (22/24) | off (19/24) |
| Kami no Kijutsu - Illusion of the Evil Eyes | high (16/37) | off (35/37) | bass (18/37) | off (32/37) |
| Rave Master - Special Attack Force! [Groove Adventure Rave - Hikari to Yami no Daikessen 2] | high (27/43) | high (23/43) | off (39/43) | perc (39/43) |
| Tennis no Ouji-sama - Genius Boys Academy | high (6/13) | off (7/13) | mid (8/13) | off (10/13) |
| Yu-Gi-Oh! Duel Monsters 5 Expert 1 | high (40/42) | mid (22/42) | bass (39/42) | perc (25/42) |
| Yu-Gi-Oh! Duel Monsters 6 Expert 2 | high (38/46) | off (46/46) | bass (45/46) | off (46/46) |
| Yu-Gi-Oh! Dungeon Dice Monsters | bass (11/28) | mid (20/28) | bass (16/28) | perc (26/28) |
| Yu-Gi-Oh! The Eternal Duelist Soul | high (46/54) | off (54/54) | bass (52/54) | off (52/54) |
| Yu-Gi-Oh! Worldwide Edition - Stairway to the Destined Duel [Yu-Gi-Oh! Duel Monsters International] | high (45/53) | off (53/53) | bass (51/53) | off (51/53) |

## Shared PCM recordings

Across the GUN 2001–2003 games, **485** distinct recordings were heard. **47** of them occur in two or more games (the most widely used one in 4 games). Identical sample data, or the same length within 0.5% with matching envelope and spectrum, counts as the same recording.

| GUN 2001–2003 game | recordings heard | shared with other GUN 2001–2003 games | share |
| --- | --- | --- | --- |
| Captain Tsubasa - Eikou no Kiseki | 34 | 19 | 56% |
| GetBackers Dakkanya - Jigoku no Scaramouche | 36 | 1 | 3% |
| Groove Adventure Rave - Hikari to Yami no Daikessen | 54 | 0 | 0% |
| Hikaru no Go | 38 | 0 | 0% |
| Hikaru no Go 2 | 91 | 5 | 6% |
| Kami no Kijutsu - Illusion of the Evil Eyes | 117 | 15 | 13% |
| Rave Master - Special Attack Force! [Groove Adventure Rave - Hikari to Yami no Daikessen 2] | 36 | 0 | 0% |
| Tennis no Ouji-sama - Genius Boys Academy | 35 | 11 | 31% |
| Yu-Gi-Oh! Duel Monsters 5 Expert 1 | 27 | 0 | 0% |
| Yu-Gi-Oh! Duel Monsters 6 Expert 2 | 31 | 31 | 100% |
| Yu-Gi-Oh! Dungeon Dice Monsters | 22 | 1 | 4% |
| Yu-Gi-Oh! The Eternal Duelist Soul | 31 | 31 | 100% |
| Yu-Gi-Oh! Worldwide Edition - Stairway to the Destined Duel [Yu-Gi-Oh! Duel Monsters International] | 31 | 31 | 100% |

Most shared pairs: Yu-Gi-Oh! Duel Monsters 6 Expert 2 + Yu-Gi-Oh! The Eternal Duelist Soul (31); Yu-Gi-Oh! Duel Monsters 6 Expert 2 + Yu-Gi-Oh! Worldwide Edition - Stairway to the Destined Duel [Yu-Gi-Oh! Duel Monsters International] (31); Yu-Gi-Oh! The Eternal Duelist Soul + Yu-Gi-Oh! Worldwide Edition - Stairway to the Destined Duel [Yu-Gi-Oh! Duel Monsters International] (31); Captain Tsubasa - Eikou no Kiseki + Yu-Gi-Oh! Duel Monsters 6 Expert 2 (19); Captain Tsubasa - Eikou no Kiseki + Yu-Gi-Oh! The Eternal Duelist Soul (19); Captain Tsubasa - Eikou no Kiseki + Yu-Gi-Oh! Worldwide Edition - Stairway to the Destined Duel [Yu-Gi-Oh! Duel Monsters International] (19); Kami no Kijutsu - Illusion of the Evil Eyes + Tennis no Ouji-sama - Genius Boys Academy (11); Hikaru no Go 2 + Kami no Kijutsu - Illusion of the Evil Eyes (5); GetBackers Dakkanya - Jigoku no Scaramouche + Yu-Gi-Oh! Dungeon Dice Monsters (1); Hikaru no Go 2 + Tennis no Ouji-sama - Genius Boys Academy (1).

For an MP2000 game the same measure is the share of its recordings that also occur in other games by the same developer. MP2000 games with recordings identical to ones in GUN 2001–2003 games: none.

## Method

* **Per song:** PSG notes start when a channel starts sounding, its level jumps up (re-trigger) or its pitch moves by ¾ semitone or more. ADSR is read from the per-frame envelope level of each note: attack = frames to 95% of the peak; sustain = the longest flat stretch after the peak; decay = frames from peak to that stretch; release = frames after it (MP2000 PCM: frames after the key-off flag). Role: noise = percussion; tone channels by median pitch (bass below E3, mid to G4, high above).
* **Wave channel:** the 32 (or 64) nibbles playing each frame, reduced to one period (a buffer holding the waveform twice counts once, an octave up), rotated so the fundamental starts at a rising zero, unit RMS, averaged over every frame it sounds.
* **Loudness:** PSG per channel from the hardware state (envelope level × NR50 master × PSG ratio, wave scaled by its waveform RMS) as dB of one full-scale square; PSG and PCM output levels in dBFS from the two separate renders (DirectSound only, PSG only), "while playing" = 100 ms blocks above −60 dBFS.
* **PCM samples:** MP2000 from each DirectSound channel's WaveData (loop flag, loop start, size, rate = freq/1024, i.e. the rate at key 60); GUN from the mixer's channel records in IWRAM (read position, bytes left, step, volume; found per game) and the sample header before the data ([u32 step at the sample's own pitch][u32 length][u32 loop offset or -1]; the 2001 build with 12-byte channels uses [start][params][end] instrument entries and no loop flag, so a loop is read from the channel going back to an earlier position after running out of sample). GUN headers hold a mixer step, not a rate in Hz, so a GUN sample's own rate is the rate it plays at when the step equals that value. Drum = not looping and no clear period (autocorrelation peak after the first zero crossing below 0.5). Sample rate = the sample's own rate; playback rate = what it actually played at.
* **Per game:** median over its songs. **GUN 2001–2003 profile:** mean over the GUN 2001–2003 games; spread = their standard deviation.
* **Distance:** per measure |game − GUN 2001–2003| ÷ max(a fixed "clearly different" step, the GUN 2001–2003 spread), capped at 5. A measure GUN 2001–2003 has and the game lacks (a PSG channel it never uses) counts 5. Category = RMS of its measures; overall = mean of the 11 categories. Steps: 0.1–0.15 for shares of time/notes, ¼ octave for rates, ½ octave for pitch, 1–2 frames for envelope times, 0.12 for sustain levels, 3 dB for levels.
* GUN mixes in software like MP2000 (a RAM buffer DMA'd to the FIFOs), so its hardware handling is directly comparable.
* Nothing here contains ROM data, samples or audio; the scripts read GSF sets you supply.
