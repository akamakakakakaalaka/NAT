# Which MP2000 game is closest to Konami's GUN GBA sound driver, in the songs it plays with both PSG and PCM?

**Tekken Advance** (2001, Eighting) is the closest of 347 MP2000 games, overall distance **0.71**. Next: Sonic Advance 3 (2004) 0.84; Summon Night - Craft Sword Monogatari - Hajimari no Ishi (2005) 0.85; Power Pro Kun Pocket 3 (2001) 0.86; Sonic Advance (2001) 0.87.

Distances are in units of "clearly different" (see *Method*): 0 is identical to the GUN PSG+PCM average, 1 is one clear step away, 5 is the cap. For reference, the GUN PSG+PCM games themselves sit at 0.64–1.34 from their own average.

Closest game per category:

| category | closest MP2000 game | distance | runner-up |
| --- | --- | --- | --- |
| Hardware handling | Narikiri Jockey Game - Yuushun Rhapsody (2001) | 0.44 | Shikakui Atama wo Marukusuru Advance - Kokugo, Sansuu, Shakai, Rika 0.45 |
| PSG channel use | One Piece - Going Baseball Kaizoku Yakyuu (2004) | 0.47 | One Piece - Mezase! King of Berry 0.52 |
| PSG ADSR per channel | Hot Wheels - World Race (2003) | 0.62 | Croket! 4 - Bank no Mori no Mamorigami 0.76 |
| Wave-channel shape | Jurassic Park III - Park Builder [Jurassic Park III - Kyouryuu ni Ai ni Ikou!] (2001) | 0.83 | Boulder Dash EX 0.88 |
| PSG loudness | King of Fighters EX, The - Neo Blood (2002) | 0.29 | Mega Man & Bass [Rockman & Forte] 0.30 |
| PCM recordings shared between games | Final Fantasy VI Advance (2006) | 0.05 | Summon Night - Craft Sword Monogatari - Hajimari no Ishi 0.10 |
| PCM loop patterns | Klonoa Heroes - Densetsu no Star Medal (2002) | 0.36 | Sonic Advance 3 0.36 |
| PCM ADSR | Futari wa Pretty Cure - Arienaai! Yume no Sono wa Daimeikyuu (2004) | 0.16 | Goemon New Age Shutsudou! 0.17 |
| PCM channel use | Shin Bokura no Taiyou - Gyakushuu no Sabata (2005) | 0.30 | Ganbare! Dodge Fighters 0.33 |
| PCM loudness | Zooo [Minna no Soft Series - Zooo] (2003) | 0.15 | Erementar Gerad - Tozasareshi Uta 0.15 |
| PCM sample rate | Koro Koro Puzzle - Happy Panechu! (2002) | 0.25 | Pawa Poke Dash 0.27 |

## Data

* **GUN PSG+PCM driver:** 25 games, 701 songs. Each game counts once in the average, whatever its number of songs: Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki, Captain Tsubasa - Eikou no Kiseki, Gegege no Kitarou - Kikiippatsu! Youkai Rettou, GetBackers Dakkanya - Jigoku no Scaramouche, Groove Adventure Rave - Hikari to Yami no Daikessen, Hikaru no Go, Hikaru no Go 2, Hunter X Hunter - Minna Tomodachi Daisakusen!!, Kami no Kijutsu - Illusion of the Evil Eyes, Minna no Ouji-sama, Rave Master - Special Attack Force! [Groove Adventure Rave - Hikari to Yami no Daikessen 2], Shaman King - Master of Spirits, Shaman King - Master of Spirits 2, Tennis no Ouji-sama - Aim at the Victory!, Tennis no Ouji-sama - Genius Boys Academy, Tennis no Ouji-sama 2003 - Passion Red, Tennis no Ouji-sama 2004 - Glorious Gold, Yu-Gi-Oh! 7 Trials to Glory - World Championship Tournament 2005 [Yu-Gi-Oh! Duel Monsters International 2], Yu-Gi-Oh! Duel Monsters 5 Expert 1, Yu-Gi-Oh! Duel Monsters 6 Expert 2, Yu-Gi-Oh! Dungeon Dice Monsters, Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King], Yu-Gi-Oh! The Eternal Duelist Soul, Yu-Gi-Oh! Ultimate Masters - World Championship 2006 [Yu-Gi-Oh! Duel Monsters Expert 2006], Yu-Gi-Oh! Worldwide Edition - Stairway to the Destined Duel [Yu-Gi-Oh! Duel Monsters International].
* **MP2000:** 347 games, 3400 songs (up to 12 BGM tracks per game, spread over its track list; tracks of 25 s or more; the first 120 s of each).
* Every song was played on the mGBA core (`tools/gsf2wav`) twice: DirectSound only with a per-frame log (`--deep`: sound registers, PSG state, DMA source addresses, FIFO levels, MP2000 SoundInfo and all channel structs), then PSG only, plus a third run logging the GUN mixer's channel records every frame (`--probe`). Everything below is measured from those runs.

PSG+PCM comparison: on both sides only the songs in which a PSG channel plays a note and PCM plays too. GUN PSG+PCM: the 25 games with at least 3 such songs (Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki 19 of 30, Captain Tsubasa - Eikou no Kiseki 21 of 21, Gegege no Kitarou - Kikiippatsu! Youkai Rettou 26 of 34, GetBackers Dakkanya - Jigoku no Scaramouche 26 of 27, Groove Adventure Rave - Hikari to Yami no Daikessen 25 of 25, Hikaru no Go 32 of 32, Hikaru no Go 2 23 of 24, Hunter X Hunter - Minna Tomodachi Daisakusen!! 60 of 60, Kami no Kijutsu - Illusion of the Evil Eyes 30 of 37, Minna no Ouji-sama 10 of 32, Rave Master - Special Attack Force! [Groove Adventure Rave - Hikari to Yami no Daikessen 2] 43 of 43, Shaman King - Master of Spirits 25 of 26, Shaman King - Master of Spirits 2 14 of 26, Tennis no Ouji-sama - Aim at the Victory! 19 of 21, Tennis no Ouji-sama - Genius Boys Academy 12 of 13, Tennis no Ouji-sama 2003 - Passion Red 17 of 17, Tennis no Ouji-sama 2004 - Glorious Gold 20 of 20, Yu-Gi-Oh! 7 Trials to Glory - World Championship Tournament 2005 [Yu-Gi-Oh! Duel Monsters International 2] 5 of 27, Yu-Gi-Oh! Duel Monsters 5 Expert 1 42 of 42, Yu-Gi-Oh! Duel Monsters 6 Expert 2 46 of 46, Yu-Gi-Oh! Dungeon Dice Monsters 28 of 28, Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] 32 of 40, Yu-Gi-Oh! The Eternal Duelist Soul 54 of 54, Yu-Gi-Oh! Ultimate Masters - World Championship 2006 [Yu-Gi-Oh! Duel Monsters Expert 2006] 19 of 20, Yu-Gi-Oh! Worldwide Edition - Stairway to the Destined Duel [Yu-Gi-Oh! Duel Monsters International] 53 of 53). Left out: Mermaid Melody - Pichi Pichi Pitch (0 of 14), Mermaid Melody - Pichi Pichi Pitch - Pichi Pichitto Live Start! (0 of 43), Yu-Gi-Oh! World Championship Tournament 2004 [Yu-Gi-Oh! Duel Monsters Expert 3] (1 of 12). MP2000: the 347 of the 764 MP2000 games with at least 3 such songs, 3400 of their 3996 measured songs; every game's profile, on both sides, is built from those songs alone. All 11 categories count.

## Overall ranking (top 40)

| # | game | year | developer | songs | overall | Hardware handling | PSG channel use | PSG ADSR | Wave-channel shape | PSG loudness | Shared PCM recordings | PCM loop patterns | PCM ADSR | PCM channel use | PCM loudness | PCM sample rate | recordings shared with GUN PSG+PCM games |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Tekken Advance | 2001 | Eighting | 9 | **0.71** | 0.70 | 0.66 | 1.13 | 1.22 | 0.69 | 0.67 | 0.83 | 0.21 | 0.57 | 0.64 | 0.53 | 0 |
| 2 | Sonic Advance 3 | 2004 | Dimps | 12 | **0.84** | 0.99 | 0.98 | 1.43 | 1.79 | 0.89 | 0.74 | 0.36 | 0.34 | 0.50 | 0.58 | 0.67 | 0 |
| 3 | Summon Night - Craft Sword Monogatari - Hajimari no Ishi | 2005 | Flight-Plan | 11 | **0.85** | 0.65 | 1.11 | 1.09 | 1.13 | 0.64 | 0.10 | 0.73 | 1.00 | 0.56 | 0.97 | 1.33 | 0 |
| 4 | Power Pro Kun Pocket 3 | 2001 | Konami | 11 | **0.86** | 1.20 | 1.49 | 1.14 | 1.15 | 0.49 | 0.81 | 0.97 | 0.90 | 0.48 | 0.39 | 0.49 | 0 |
| 5 | Sonic Advance | 2001 | Sonic Team, Dimps | 12 | **0.87** | 1.46 | 0.85 | 1.65 | 1.41 | 0.89 | 0.35 | 0.67 | 0.68 | 0.40 | 0.47 | 0.68 | 0 |
| 6 | Mega Man Battle Network [Battle Network Rockman EXE] | 2001 | Capcom Production Studio 2 | 12 | **0.88** | 0.85 | 1.31 | 1.41 | 1.34 | 0.89 | 0.72 | 0.83 | 0.29 | 0.71 | 0.61 | 0.76 | 0 |
| 7 | Sonic Advance 2 | 2002 | Sonic Team, Dimps | 12 | **0.90** | 1.05 | 0.87 | 1.51 | 1.81 | 1.04 | 0.87 | 0.57 | 0.51 | 0.39 | 0.54 | 0.70 | 0 |
| 8 | Mermaid Melody - Pichi Pichi Pitch - Pichi Pichi Party | 2003 | KCE Japan, Atelier Double | 9 | **0.92** | 0.56 | 1.05 | 0.99 | 1.37 | 0.45 | 1.10 | 0.99 | 1.57 | 0.68 | 0.50 | 0.87 | 0 |
| 9 | Mario Kart - Super Circuit [Mario Kart Advance] | 2001 | Intelligent Systems | 12 | **0.93** | 1.07 | 0.68 | 1.08 | 1.27 | 0.66 | 0.69 | 0.88 | 0.53 | 0.47 | 0.55 | 2.33 | 0 |
| 10 | Pawa Poke Dash | 2006 | Konami | 12 | **0.94** | 1.14 | 1.70 | 1.06 | 0.97 | 0.73 | 1.52 | 0.90 | 0.66 | 1.01 | 0.43 | 0.27 | 0 |
| 11 | Mega Man Battle Network 4 - Red Sun [Rockman EXE 4 Tournament - Red Sun] | 2003 | Capcom Production Studio 2 | 12 | **0.96** | 1.21 | 1.29 | 1.09 | 2.14 | 0.82 | 0.80 | 0.49 | 1.17 | 0.37 | 0.38 | 0.77 | 0 |
| 12 | Summon Night - Swordcraft Story 2 [Summon Night - Craft Sword Monogatari 2] | 2004 | Flight-Plan | 10 | **0.96** | 0.65 | 0.92 | 1.10 | 1.20 | 0.49 | 0.26 | 1.16 | 1.49 | 0.66 | 0.57 | 2.06 | 0 |
| 13 | J-League Pocket | 2001 | KCE Osaka, Major A | 11 | **0.97** | 0.66 | 1.52 | 1.17 | 1.93 | 1.25 | 0.56 | 0.78 | 0.49 | 0.96 | 0.53 | 0.83 | 0 |
| 14 | One Piece - Going Baseball Kaizoku Yakyuu | 2004 | Now Production | 10 | **0.98** | 1.62 | 0.47 | 2.02 | 1.18 | 0.86 | 0.56 | 1.33 | 0.30 | 0.42 | 0.43 | 1.66 | 0 |
| 15 | Mega Man Battle Network 5 - Team Proto Man [Rockman EXE 5 - Team of Blues] | 2004 | Capcom Production Studio 2 | 12 | **0.99** | 1.24 | 1.47 | 1.31 | 1.29 | 0.83 | 0.65 | 0.90 | 0.42 | 1.00 | 0.94 | 0.82 | 0 |
| 16 | Power Pro Kun Pocket 7 | 2004 | Konami | 12 | **0.99** | 1.14 | 1.56 | 1.17 | 1.23 | 0.84 | 1.40 | 0.86 | 0.76 | 1.08 | 0.58 | 0.27 | 0 |
| 17 | Rockman EXE 4.5 - Real Operation | 2004 | Capcom Production Studio 2 | 12 | **1.00** | 1.49 | 1.20 | 1.09 | 1.54 | 1.02 | 0.87 | 0.61 | 1.24 | 0.65 | 0.58 | 0.75 | 0 |
| 18 | No No No Puzzle Chailien | 2005 | Nintendo | 9 | **1.01** | 0.65 | 0.95 | 1.13 | 1.22 | 1.19 | 1.41 | 1.24 | 0.40 | 0.80 | 1.34 | 0.77 | 0 |
| 19 | Momotarou Dentetsu G - Gold Deck wo Tsukure! | 2005 | Hudson | 11 | **1.01** | 1.30 | 0.76 | 1.01 | 1.75 | 0.56 | 0.69 | 0.99 | 0.50 | 0.94 | 0.54 | 2.08 | 0 |
| 20 | Croket! 3 - Granyuu Oukoku no Nazo | 2003 | Will, KCE Studios | 10 | **1.02** | 0.75 | 0.74 | 1.36 | 1.36 | 0.54 | 0.67 | 1.17 | 0.59 | 1.55 | 0.61 | 1.86 | 0 |
| 21 | Croket! 2 - Yami no Bank to Banqueen | 2003 | KCE Studios | 11 | **1.02** | 0.73 | 0.65 | 1.11 | 1.43 | 0.60 | 0.52 | 1.66 | 0.75 | 0.91 | 0.68 | 2.17 | 0 |
| 22 | Gyakuten Saiban | 2001 | Capcom Production Studio 4 | 12 | **1.02** | 1.46 | 1.16 | 1.62 | 1.53 | 0.60 | 1.22 | 0.81 | 0.23 | 0.91 | 0.76 | 0.94 | 0 |
| 23 | Final Fight One | 2001 | Capcom Production Studio 3 | 12 | **1.03** | 1.17 | 1.24 | 1.32 | 1.62 | 1.23 | 0.90 | 0.78 | 0.31 | 1.57 | 0.81 | 0.34 | 0 |
| 24 | Ultimate Muscle - The Kinnikuman Legacy - The Path of the Superhero [Kinnikuman Nisei - Seigi Choujin he no Michi] | 2002 | ShunDa | 12 | **1.03** | 0.50 | 1.35 | 1.10 | 1.51 | 0.85 | 1.79 | 0.92 | 0.24 | 0.57 | 1.75 | 0.72 | 0 |
| 25 | Power Pro Kun Pocket 6 | 2003 | Konami | 12 | **1.03** | 1.14 | 1.74 | 1.14 | 1.29 | 0.75 | 1.45 | 1.18 | 0.67 | 0.90 | 0.73 | 0.31 | 0 |
| 26 | J-League Pocket 2 | 2002 | KCE Osaka, Major A | 12 | **1.04** | 1.13 | 1.26 | 1.41 | 1.58 | 1.48 | 0.24 | 0.81 | 1.02 | 0.80 | 0.88 | 0.78 | 0 |
| 27 | Shining Force - Resurrection of the Dark Dragon [Shining Force - Kuroki Ryuu no Fukkatsu] | 2004 | Amusement Vision, Climax | 12 | **1.05** | 0.99 | 1.19 | 1.58 | 1.30 | 0.54 | 0.74 | 0.96 | 0.56 | 1.02 | 0.57 | 2.07 | 0 |
| 28 | Sonic Pinball Party | 2003 | Sonic Team, Jupiter | 12 | **1.05** | 1.59 | 1.16 | 1.71 | 1.77 | 0.84 | 0.67 | 0.81 | 1.14 | 0.56 | 0.55 | 0.73 | 0 |
| 29 | Mega Man Battle Network 6 - Cybeast Gregar [Rockman EXE 6 - Dennoujuu Gregar] | 2005 | Capcom Production Studio 2 | 12 | **1.05** | 0.91 | 1.53 | 1.10 | 1.33 | 0.75 | 0.49 | 0.90 | 1.79 | 1.03 | 0.94 | 0.81 | 0 |
| 30 | Granbo | 2001 | Capcom | 12 | **1.05** | 0.74 | 1.16 | 1.55 | 1.37 | 0.70 | 0.95 | 0.58 | 1.09 | 0.92 | 0.84 | 1.69 | 0 |
| 31 | Power Pro Kun Pocket 1&2 | 2004 | Konami | 12 | **1.06** | 1.14 | 1.57 | 1.41 | 1.38 | 0.82 | 1.49 | 1.13 | 0.84 | 0.90 | 0.61 | 0.32 | 0 |
| 32 | Densetsu no Starfy 2 | 2003 | Tose | 12 | **1.06** | 0.49 | 1.04 | 1.40 | 1.52 | 0.84 | 0.64 | 1.20 | 0.44 | 0.78 | 0.87 | 2.50 | 0 |
| 33 | Tantei Gakuen Q - Meitantei wa Kimi da! | 2003 | KCE Japan, Intense | 10 | **1.07** | 0.99 | 1.04 | 0.98 | 1.67 | 0.78 | 0.96 | 0.68 | 0.58 | 1.10 | 0.26 | 2.73 | 0 |
| 34 | Tantei Gakuen Q - Kyuukyoku Trick ni Idome! | 2004 | KCE Japan, Intense | 12 | **1.07** | 0.99 | 1.16 | 1.04 | 2.04 | 0.89 | 0.72 | 0.65 | 0.52 | 1.01 | 0.48 | 2.33 | 0 |
| 35 | Scan Hunter - Sennen Kaigyo wo Oe! | 2002 | PCCW Japan | 12 | **1.08** | 1.38 | 0.80 | 1.33 | 1.49 | 0.80 | 1.96 | 0.87 | 0.34 | 0.49 | 0.56 | 1.85 | 0 |
| 36 | One Piece - Nanatsu Shima no Daihihou | 2002 | cavia | 12 | **1.08** | 1.40 | 0.62 | 1.79 | 1.92 | 0.52 | 0.92 | 0.63 | 1.03 | 1.09 | 1.21 | 0.75 | 0 |
| 37 | Bomberman Max 2 - Red Advance [Bomberman Max 2 - Max Version] | 2002 | Hudson | 12 | **1.09** | 0.79 | 1.13 | 1.49 | 1.18 | 0.55 | 1.40 | 0.91 | 0.86 | 0.42 | 0.67 | 2.54 | 0 |
| 38 | Ed, Edd n Eddy - Jawbreakers! | 2002 | Climax Group | 10 | **1.09** | 0.90 | 0.77 | 1.02 | 1.37 | 0.93 | 1.40 | 0.86 | 1.29 | 0.53 | 0.60 | 2.36 | 0 |
| 39 | Mega Man Battle Network 3 White [Battle Network Rockman EXE 3] | 2002 | Capcom Production Studio 2 | 12 | **1.10** | 1.08 | 1.64 | 0.88 | 1.37 | 1.16 | 0.61 | 0.91 | 1.94 | 0.82 | 0.98 | 0.75 | 0 |
| 40 | Youkaidou | 2002 | Fuuki | 12 | **1.11** | 1.21 | 0.69 | 1.27 | 1.19 | 0.70 | 0.81 | 0.82 | 1.10 | 1.28 | 0.63 | 2.46 | 0 |

The full list is in `ranking.csv`.

## The GUN PSG+PCM games against their own average

Each GUN PSG+PCM game against the GUN PSG+PCM average it is part of: how far the driver's own games spread, category by category.

| game | overall | Hardware handling | PSG channel use | PSG ADSR | Wave-channel shape | PSG loudness | Shared PCM recordings | PCM loop patterns | PCM ADSR | PCM channel use | PCM loudness | PCM sample rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Kami no Kijutsu - Illusion of the Evil Eyes | 0.64 | 0.54 | 0.69 | 0.43 | 0.75 | 0.92 | 0.91 | 0.75 | 0.27 | 0.73 | 0.61 | 0.41 |
| Tennis no Ouji-sama 2004 - Glorious Gold | 0.66 | 0.51 | 1.07 | 0.34 | 0.41 | 0.62 | 0.31 | 1.73 | 0.21 | 0.33 | 1.19 | 0.50 |
| Rave Master - Special Attack Force! [Groove Adventure Rave - Hikari to Yami no Daikessen 2] | 0.66 | 0.40 | 1.07 | 0.42 | 0.77 | 0.71 | 0.85 | 0.84 | 0.41 | 0.53 | 0.56 | 0.69 |
| Hunter X Hunter - Minna Tomodachi Daisakusen!! | 0.68 | 0.45 | 1.13 | 0.30 | 0.90 | 0.95 | 0.72 | 0.85 | 0.38 | 0.44 | 0.51 | 0.85 |
| Groove Adventure Rave - Hikari to Yami no Daikessen | 0.72 | 0.48 | 1.10 | 0.58 | 0.94 | 0.94 | 0.67 | 0.80 | 0.17 | 0.38 | 1.02 | 0.90 |
| Yu-Gi-Oh! Ultimate Masters - World Championship 2006 [Yu-Gi-Oh! Duel Monsters Expert 2006] | 0.77 | 0.53 | 0.77 | 0.35 | 0.37 | 1.18 | 1.33 | 0.59 | 0.26 | 1.12 | 0.92 | 1.03 |
| Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] | 0.79 | 0.52 | 1.00 | 0.41 | 0.78 | 0.88 | 0.94 | 1.23 | 0.54 | 0.91 | 0.68 | 0.82 |
| Tennis no Ouji-sama - Genius Boys Academy | 0.81 | 0.48 | 0.64 | 0.29 | 4.16 | 0.51 | 0.60 | 0.92 | 0.32 | 0.28 | 0.31 | 0.44 |
| Minna no Ouji-sama | 0.84 | 0.37 | 1.03 | 0.62 | 2.79 | 1.24 | 0.33 | 0.73 | 0.35 | 0.70 | 0.40 | 0.71 |
| Yu-Gi-Oh! Duel Monsters 5 Expert 1 | 0.94 | 1.24 | 0.81 | 0.56 | 1.28 | 1.08 | 1.10 | 0.86 | 0.33 | 1.07 | 1.01 | 1.00 |
| Tennis no Ouji-sama - Aim at the Victory! | 0.96 | 0.48 | 2.12 | 2.52 | 0.77 | 1.82 | 0.59 | 0.71 | 0.43 | 0.15 | 0.39 | 0.56 |
| Hikaru no Go 2 | 0.98 | 0.47 | 1.09 | 0.59 | 4.08 | 1.28 | 0.79 | 0.67 | 0.18 | 0.69 | 0.59 | 0.34 |
| Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki | 1.04 | 0.52 | 2.09 | 2.51 | 0.52 | 1.73 | 1.03 | 0.47 | 0.12 | 0.90 | 0.55 | 0.96 |
| GetBackers Dakkanya - Jigoku no Scaramouche | 1.06 | 1.21 | 0.69 | 0.57 | 1.19 | 1.15 | 0.81 | 0.81 | 0.71 | 2.02 | 1.50 | 1.06 |
| Yu-Gi-Oh! Dungeon Dice Monsters | 1.09 | 1.21 | 0.75 | 0.60 | 1.25 | 1.09 | 1.25 | 0.90 | 0.80 | 2.01 | 1.14 | 0.98 |
| Tennis no Ouji-sama 2003 - Passion Red | 1.09 | 0.49 | 2.14 | 2.51 | 0.99 | 1.78 | 0.42 | 1.03 | 0.31 | 0.96 | 0.65 | 0.72 |
| Captain Tsubasa - Eikou no Kiseki | 1.11 | 0.48 | 2.12 | 2.85 | 0.82 | 1.82 | 0.82 | 0.65 | 0.34 | 0.88 | 0.50 | 0.90 |
| Yu-Gi-Oh! The Eternal Duelist Soul | 1.12 | 0.59 | 2.08 | 2.52 | 0.82 | 1.78 | 1.70 | 0.68 | 0.30 | 0.41 | 0.56 | 0.90 |
| Yu-Gi-Oh! Worldwide Edition - Stairway to the Destined Duel [Yu-Gi-Oh! Duel Monsters International] | 1.12 | 0.59 | 2.08 | 2.53 | 0.82 | 1.78 | 1.70 | 0.69 | 0.30 | 0.41 | 0.56 | 0.90 |
| Gegege no Kitarou - Kikiippatsu! Youkai Rettou | 1.14 | 0.48 | 2.17 | 2.52 | 1.43 | 1.82 | 1.21 | 0.69 | 0.30 | 0.57 | 0.75 | 0.64 |
| Shaman King - Master of Spirits | 1.14 | 0.49 | 2.29 | 2.54 | 0.71 | 1.75 | 0.94 | 0.92 | 0.82 | 0.83 | 0.37 | 0.92 |
| Yu-Gi-Oh! 7 Trials to Glory - World Championship Tournament 2005 [Yu-Gi-Oh! Duel Monsters International 2] | 1.16 | 0.49 | 2.16 | 2.58 | 1.40 | 1.79 | 0.34 | 0.92 | 0.27 | 0.84 | 0.34 | 1.64 |
| Shaman King - Master of Spirits 2 | 1.17 | 0.49 | 2.18 | 2.59 | 0.52 | 1.76 | 1.07 | 1.41 | 0.70 | 0.88 | 0.39 | 0.94 |
| Hikaru no Go | 1.29 | 0.59 | 0.89 | 0.71 | 4.23 | 1.22 | 0.81 | 1.44 | 0.37 | 1.96 | 1.13 | 0.90 |
| Yu-Gi-Oh! Duel Monsters 6 Expert 2 | 1.34 | 0.59 | 2.86 | 3.54 | 0.82 | 2.38 | 1.70 | 0.68 | 0.30 | 0.46 | 0.55 | 0.90 |

## GUN PSG+PCM profile against MP2000, category by category

GUN PSG+PCM = mean of the 25 games (± their spread). MP2000 = median over the ranked MP2000 games (their PSG+PCM songs). Last column: Tekken Advance.

### Hardware handling

Closest: Narikiri Jockey Game - Yuushun Rhapsody 0.44, Shikakui Atama wo Marukusuru Advance - Kokugo, Sansuu, Shakai, Rika 0.45, Batman - Vengeance 0.46, Star Wars Trilogy - Apprentice of the Force 0.46, Sengoku Kakumei Gaiden 0.47, Slime Mori Mori Dragon Quest - Shougeki no Shippo-dan 0.47, Dan Doh!! Xi 0.47, Dragon Quest Monsters - Caravan Heart 0.47, Dan Doh!! - Tobase! Shouri no Smile Shot!! 0.47, Naruto RPG - Uketsugareshi Hi no Ishi 0.47.

| measure | GUN PSG+PCM | ± | MP2000 median | Tekken Advance |
| --- | --- | --- | --- | --- |
| DirectSound voices available (log2) | 5.7 | 0.63 | 8.0 | 5.0 |
| FIFOs at 100 % volume | 100% | 0.00 | 100% | 100% |
| FIFOs in use | 172% | 0.45 | 200% | 100% |
| FIFOs routed to both speakers | 44% | 0.50 | 0% | 100% |
| PCM from a RAM mix buffer | 54% | 0.44 | 100% | 100% |
| PCM output rate (octaves) | 18.5 kHz | 0.34 | 15.8 kHz | 13.4 kHz |
| PCM streamed by DMA straight from ROM | 0% | 0.00 | 0% | 0% |
| PSG master volume (NR50) | 100% | 0.00 | 100% | 100% |
| PSG notes using the hardware envelope | 0% | 0.00 | 33% | 0% |
| PSG/DirectSound mix ratio | 100% | 0.00 | 100% | 100% |
| SOUNDBIAS resolution setting | 0.88 | 0.32 | 1.00 | 1.00 |
| timer retunes per second (log2 1+n) | 0.0 | 0.00 | 0.0 | 0.0 |
| timers driving the FIFOs | 100% | 0.00 | 100% | 100% |

### PSG channel use

Closest: One Piece - Going Baseball Kaizoku Yakyuu 0.47, One Piece - Mezase! King of Berry 0.52, Zero One SP 0.53, Shikakui Atama wo Marukusuru Advance - Kokugo, Sansuu, Shakai, Rika 0.56, Zettai Zetsumei Dangerous Jiisan Tsuu - Ikari no Oshioki Blues 0.57, King of Fighters EX, The - Neo Blood 0.58, One Piece - Nanatsu Shima no Daihihou 0.62, Airforce Delta Storm [Airforce Delta II] [Deadly Skies] 0.64, Zettai Zetsumei Dangerous Jiisan 3 - Hateshinaki Mamonogatari 0.64, Croket! 2 - Yami no Bank to Banqueen 0.65.

| measure | GUN PSG+PCM | ± | MP2000 median | Tekken Advance |
| --- | --- | --- | --- | --- |
| PSG channels sounding at once | 1.60 | 0.62 | 1.47 | 0.74 |
| PSG channels used | 2.92 | 0.76 | 3.00 | 3.00 |
| noise: 7-bit mode | 0% | 0.00 | 0% | 0% |
| noise: centred | 100% | 0.00 | 100% | 100% |
| noise: clock settings (log2) | 1.0 | 0.23 | 1.0 | 1.0 |
| noise: notes per second (log2 1+n) | 3.2 | 0.51 | 4.5 | 4.2 |
| noise: role | off 57%, perc 43% | 0.37 | – | off 89%, perc 11% |
| noise: time sounding | 7% | 0.09 | 0% | 0% |
| square 1: centred | 89% | 0.27 | 100% | 100% |
| square 1: duty | 50% 70%, 25% 20%, 12.5% 8% | 0.41 | – | 50% 70%, 25% 28% |
| square 1: median pitch (octaves) | G4 | 9.8 st | A4 | A#3 |
| square 1: notes per second (log2 1+n) | 3.2 | 0.33 | 3.1 | 2.7 |
| square 1: role | high 48%, mid 29%, bass 16%, off 6% | 0.35 | – | mid 33%, bass 33%, high 22%, off 11% |
| square 1: sweep in use | 0% | 0.00 | 0% | 0% |
| square 1: time sounding | 63% | 0.20 | 56% | 46% |
| square 2: centred | 79% | 0.39 | 100% | 100% |
| square 2: duty | 50% 69%, 25% 18%, 12.5% 12% | 0.40 | – | 50% 72%, 25% 20%, 12.5% 7% |
| square 2: median pitch (octaves) | D#4 | 8.9 st | G4 | E5 |
| square 2: notes per second (log2 1+n) | 2.6 | 0.56 | 3.0 | 2.4 |
| square 2: role | off 36%, mid 32%, high 22%, bass 11% | 0.50 | – | high 56%, off 22%, mid 11%, bass 11% |
| square 2: time sounding | 40% | 0.32 | 57% | 16% |
| wave: centred | 91% | 0.25 | 100% | 100% |
| wave: median pitch (octaves) | F3 | 11.3 st | A2 | E2 |
| wave: notes per second (log2 1+n) | 2.5 | 0.57 | 2.7 | 3.7 |
| wave: role | bass 48%, off 22%, mid 17%, high 14% | 0.45 | – | bass 67%, mid 22%, off 11% |
| wave: time sounding | 46% | 0.31 | 48% | 45% |

### PSG ADSR

Closest: Hot Wheels - World Race 0.62, Croket! 4 - Bank no Mori no Mamorigami 0.76, Mega Man Battle Network 3 White [Battle Network Rockman EXE 3] 0.88, World Advance Soccer - Shouri he no Michi 0.89, Mega Man Battle Network 2 [Battle Network Rockman EXE 2] 0.93, Card e-Reader 0.97, Tantei Gakuen Q - Meitantei wa Kimi da! 0.98, Teenage Mutant Ninja Turtles 2 - Battle Nexus 0.98, Mermaid Melody - Pichi Pichi Pitch - Pichi Pichi Party 0.99, SD Gundam Force 1.00.

| measure | GUN PSG+PCM | ± | MP2000 median | Tekken Advance |
| --- | --- | --- | --- | --- |
| noise: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| noise: decay (frames) | 0.72 | 0.38 | 1.00 | 0.00 |
| noise: envelope type | flat 97% | 0.05 | – | flat 53%, decay-sustain 47% |
| noise: note length (log2 frames) | 3 | 0.69 | 3 | 3 |
| noise: peak level (of 15) | 0.16 | 0.06 | 0.13 | 0.15 |
| noise: release (frames) | 0.13 | 0.54 | 0.00 | 0.00 |
| noise: sustain (of peak) | 99% | 0.02 | 71% | 83% |
| square 1: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| square 1: decay (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| square 1: envelope type | flat 95%, decay-sustain 5% | 0.05 | – | flat 86%, decay-sustain 14% |
| square 1: note length (log2 frames) | 7 | 0.45 | 9 | 7 |
| square 1: peak level (of 15) | 0.28 | 0.17 | 0.18 | 0.24 |
| square 1: release (frames) | 0.27 | 0.44 | 0.27 | 0.00 |
| square 1: sustain (of peak) | 99% | 0.01 | 98% | 100% |
| square 2: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| square 2: decay (frames) | 0.35 | 1.53 | 0.00 | 0.00 |
| square 2: envelope type | flat 91%, decay-sustain 9% | 0.10 | – | flat 86%, decay-sustain 14% |
| square 2: note length (log2 frames) | 9 | 0.68 | 9 | 4 |
| square 2: peak level (of 15) | 0.24 | 0.14 | 0.17 | 0.17 |
| square 2: release (frames) | 1.22 | 3.39 | 0.34 | 0.00 |
| square 2: sustain (of peak) | 98% | 0.05 | 98% | 100% |
| wave: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| wave: decay (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| wave: envelope type | flat 100% | 0.00 | – | flat 96% |
| wave: note length (log2 frames) | 10 | 0.59 | 10 | 5 |
| wave: peak level (of 15) | 0.98 | 0.05 | 0.40 | 0.47 |
| wave: release (frames) | 0.01 | 0.04 | 0.00 | 0.00 |
| wave: sustain (of peak) | 100% | 0.00 | 100% | 100% |

### Wave-channel shape

Closest: Jurassic Park III - Park Builder [Jurassic Park III - Kyouryuu ni Ai ni Ikou!] 0.83, Boulder Dash EX 0.88, Pawa Poke Dash 0.97, Batman - Vengeance 1.00, Shaman King - Chou Senjiryakketsu 3 1.02, Shaman King - Chou Senjiryakketsu 2 1.02, Puyo Pop [Minna de Puyo Puyo] 1.03, W.I.T.C.H. 1.05, Puzzle League [Panel de Pon] [Multiboot] 1.12, Summon Night - Craft Sword Monogatari - Hajimari no Ishi 1.13.

| measure | GUN PSG+PCM | ± | MP2000 median | Tekken Advance |
| --- | --- | --- | --- | --- |
| distinct waveforms per song (log2) | 3.9 | 1.07 | 1.0 | 1.0 |

GUN PSG+PCM's average wave-channel waveform (one period, phase-aligned, unit RMS) and its harmonics 1–8: 0.76, 0.19, 0.28, 0.04, 0.19, 0.07, 0.16, 0.04. `wave_shapes.png` plots it against the closest games.

### PSG loudness

Closest: King of Fighters EX, The - Neo Blood 0.29, Mega Man & Bass [Rockman & Forte] 0.30, Puyo Pop Fever [Puyo Puyo Fever] 0.30, Breath of Fire II [Breath of Fire II - Shimei no Ko] 0.32, Breath of Fire [Breath of Fire - Ryuu no Senshi] 0.36, Ninja Five-O [Ninja Cop] 0.39, Uchuu no Stellvia 0.39, Little Buster Q 0.40, Zero One 0.41, Street Fighter Alpha 3 [Street Fighter Zero 3 Upper] 0.43.

| measure | GUN PSG+PCM | ± | MP2000 median | Tekken Advance |
| --- | --- | --- | --- | --- |
| PSG output while playing (dBFS) | -31.3 | 5.78 | -34.2 | -31.1 |
| PSG total, model (dB) | -10.3 | 5.70 | -12.5 | -11.7 |
| noise: level while sounding (dB) | -16.5 | 3.63 | -17.5 | -16.4 |
| noise: share of PSG power | 2% | 0.03 | 0% | 0% |
| square 1: level while sounding (dB) | -12.0 | 4.96 | -14.6 | -11.9 |
| square 1: share of PSG power | 41% | 0.19 | 23% | 17% |
| square 2: level while sounding (dB) | -13.2 | 4.62 | -15.1 | -15.4 |
| square 2: share of PSG power | 23% | 0.21 | 23% | 6% |
| wave: level while sounding (dB) | -12.8 | 5.85 | -12.0 | -8.3 |
| wave: share of PSG power | 30% | 0.23 | 29% | 60% |

### Shared PCM recordings

Closest: Final Fantasy VI Advance 0.05, Summon Night - Craft Sword Monogatari - Hajimari no Ishi 0.10, Dragon Quest Monsters - Caravan Heart 0.10, Slime Mori Mori Dragon Quest - Shougeki no Shippo-dan 0.11, Little Buster Q 0.19, Mr. Driller A - Fushigi na Pacteria 0.23, J-League Pocket 2 0.24, Summon Night - Swordcraft Story 2 [Summon Night - Craft Sword Monogatari 2] 0.26, Dragon Ball - Advance Adventure 0.32, Riviera - The Promised Land [Riviera - Yakusoku no Chi Riviera] 0.34.

| measure | GUN PSG+PCM | ± | MP2000 median | Tekken Advance |
| --- | --- | --- | --- | --- |
| distinct recordings heard (log2) | 56.2 | 0.86 | 23.0 | 54.0 |
| recordings shared with the same developer's other games | 30% | 0.32 | 0% | 0% |

### PCM loop patterns

Closest: Klonoa Heroes - Densetsu no Star Medal 0.36, Sonic Advance 3 0.36, Zettai Zetsumei Dangerous Jiisan - Shijou Saikyou no Dogeza 0.48, Black Black 0.49, Mega Man Battle Network 4 - Red Sun [Rockman EXE 4 Tournament - Red Sun] 0.49, Croket! Great - Toki no Boukensha 0.51, Sentouin Yamada Hajime 0.52, Wild, The 0.54, Sonic Battle 0.54, Sonic Advance 2 0.57.

| measure | GUN PSG+PCM | ± | MP2000 median | Tekken Advance |
| --- | --- | --- | --- | --- |
| all notes on a looping sample | 41% | 0.19 | 62% | 60% |
| drum samples: notes on a looping sample | 0% | 0.00 | 0% | 0% |
| drum samples: sample length (log2 ms) | 234 ms | 0.45 | 184 ms | 229 ms |
| melodic samples: notes on a looping sample | 60% | 0.23 | 87% | 91% |
| melodic samples: sample length (log2 ms) | 478 ms | 0.73 | 472 ms | 689 ms |
| melodic: loop length (log2 ms) | 230 ms | 1.15 | 171 ms | 224 ms |
| melodic: loop start (of sample) | 45% | 0.30 | 60% | 1% |
| melodic: loops under 50 ms | 8% | 0.16 | 7% | 10% |

### PCM ADSR

Closest: Futari wa Pretty Cure - Arienaai! Yume no Sono wa Daimeikyuu 0.16, Goemon New Age Shutsudou! 0.17, Kinniku Banzuke - Kongou-kun no Daibouken! 0.17, Pinobee - Wings of Adventure [Pinobee no Daibouken - Quest of Heart] 0.17, Formation Soccer 2002 0.17, Elemix! 0.18, Konjiki no Gashbell!! - Makai no Bookmark 0.20, Minna no Soft Series - Minna no Shougi 0.20, Tekken Advance 0.21, Wild, The 0.22.

| measure | GUN PSG+PCM | ± | MP2000 median | Tekken Advance |
| --- | --- | --- | --- | --- |
| drum samples: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| drum samples: decay (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| drum samples: envelope type | flat 99% | 0.02 | – | flat 94%, decay-sustain 6% |
| drum samples: note length (log2 frames) | 8 | 0.38 | 8 | 8 |
| drum samples: release (frames) | 0.24 | 0.70 | 0.00 | 0.00 |
| drum samples: sustain (of peak) | 100% | 0.02 | 100% | 100% |
| melodic samples: attack (frames) | 0.26 | 0.63 | 0.00 | 0.00 |
| melodic samples: decay (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| melodic samples: envelope type | flat 97% | 0.03 | – | flat 87%, decay-sustain 12% |
| melodic samples: note length (log2 frames) | 10 | 0.38 | 14 | 9 |
| melodic samples: release (frames) | 0.66 | 0.84 | 4.82 | 0.00 |
| melodic samples: sustain (of peak) | 99% | 0.01 | 100% | 100% |

### PCM channel use

Closest: Shin Bokura no Taiyou - Gyakushuu no Sabata 0.30, Ganbare! Dodge Fighters 0.33, Mega Man Battle Network 4 - Red Sun [Rockman EXE 4 Tournament - Red Sun] 0.37, Kinniku Banzuke - Kongou-kun no Daibouken! 0.38, Contra Advance - The Alien Wars EX [Contra - Hard Spirits] 0.38, Sonic Advance 2 0.39, Zatch Bell! - Electric Arena [Konjiki no Gashbell!! - Unare! Yuujou no Zakeru] 0.39, Nakayoshi Youchien - Sukoyaka Enji Ikusei Game 0.40, Sonic Advance 0.40, Gyakuten Saiban 2 0.41.

| measure | GUN PSG+PCM | ± | MP2000 median | Tekken Advance |
| --- | --- | --- | --- | --- |
| PCM notes that are drums | 30% | 0.14 | 22% | 30% |
| PCM voices sounding at once | 2.70 | 0.95 | 3.61 | 3.42 |
| drum samples: notes per second (log2 1+n) | 3.0 | 0.43 | 3.2 | 3.5 |
| melodic samples: notes per second (log2 1+n) | 7.3 | 0.67 | 8.8 | 9.2 |
| time with 2+ PCM voices | 79% | 0.26 | 95% | 96% |
| time with 3+ PCM voices | 57% | 0.31 | 83% | 85% |
| time with any PCM | 95% | 0.10 | 100% | 100% |

### PCM loudness

Closest: Zooo [Minna no Soft Series - Zooo] 0.15, Erementar Gerad - Tozasareshi Uta 0.15, Dragon Quest Characters - Torneko no Daibouken 2 Advance - Fushigi no Dungeon 0.18, Jurassic Park III - Park Builder [Jurassic Park III - Kyouryuu ni Ai ni Ikou!] 0.23, Dragon Quest Monsters - Caravan Heart 0.23, Tantei Gakuen Q - Meitantei wa Kimi da! 0.26, Dragon Quest Characters - Torneko no Daibouken 3 Advance  - Fushigi no Dungeon 0.27, Kappa no Kai-kata - Kaatan Daibouken! 0.27, Kuru Kuru Kururin 0.28, Slime Mori Mori Dragon Quest - Shougeki no Shippo-dan 0.28.

| measure | GUN PSG+PCM | ± | MP2000 median | Tekken Advance |
| --- | --- | --- | --- | --- |
| PCM loudness range (dB) | 9.8 | 4.49 | 8.3 | 6.9 |
| PCM output overall (dBFS) | -26.3 | 1.59 | -28.9 | -24.0 |
| PCM output while playing (dBFS) | -26.1 | 1.70 | -28.8 | -24.0 |
| PCM peak (dBFS) | -11.7 | 1.44 | -13.2 | -9.8 |
| PSG minus PCM level (dB) | -5.1 | 5.38 | -4.8 | -7.1 |

### PCM sample rate

Closest: Koro Koro Puzzle - Happy Panechu! 0.25, Pawa Poke Dash 0.27, Power Pro Kun Pocket 7 0.27, Power Pro Kun Pocket 6 0.31, ESPN Final Round Golf 2002 [JGTO Kounin Golf Master - Japan Golf Tour Game] [ESPN Final Round Golf] 0.31, Gradius Galaxies [Gradius Generation] [Gradius Advance] 0.32, Power Pro Kun Pocket 1&2 0.32, Nakayoshi Youchien - Sukoyaka Enji Ikusei Game 0.33, Final Fight One 0.34, Naruto - Ninja Council [Naruto - Ninjutsu Zenkai! Saikyou Ninja Daikesshuu] 0.46.

| measure | GUN PSG+PCM | ± | MP2000 median | Tekken Advance |
| --- | --- | --- | --- | --- |
| all notes: sample rate (octaves) | 12.7 kHz | 0.32 | 13.4 kHz | 13.4 kHz |
| all notes: spread of sample rates (IQR, octaves) | 0.06 | 0.12 | 0.42 | 0.00 |
| distinct recordings at 16 kHz or more | 22% | 0.30 | 17% | 0% |
| distinct recordings: median sample rate (octaves) | 12.6 kHz | 0.31 | 13.4 kHz | 13.4 kHz |
| drum samples: playback rate (octaves) | 13.2 kHz | 0.33 | 15.8 kHz | 16.9 kHz |
| drum samples: sample rate (octaves) | 12.9 kHz | 0.33 | 15.8 kHz | 13.4 kHz |
| drum samples: spread of sample rates (IQR, octaves) | 0.02 | 0.04 | 0.00 | 0.00 |
| melodic samples: playback rate (octaves) | 13.1 kHz | 0.33 | 15.7 kHz | 15.9 kHz |
| melodic samples: sample rate (octaves) | 12.6 kHz | 0.31 | 12.6 kHz | 13.4 kHz |
| melodic samples: spread of sample rates (IQR, octaves) | 0.07 | 0.12 | 0.29 | 0.00 |

## GUN PSG+PCM: how the PCM channels are used

A software mixer in IWRAM mixes the voices into a RAM buffer that DMA streams to the FIFOs; each mixer channel record holds the read position in ROM, the bytes left, the resampling step and a volume byte; PCM ADSR is read from that volume byte frame by frame. Game averages: 2.70 PCM voices sounding at once (95th percentile 4.0, most 4.7); 6.1 mixer channels used per song; PCM sounding 95% of the time, two or more voices 79%, three or more 57%.

| notes on | notes/s | drum notes | notes on looping samples | sample rate | playback rate | time busy |
| --- | --- | --- | --- | --- | --- | --- |
| melodic samples | 8.0 | 0% | 60% | 12.9 kHz | 13.5 kHz | 215% |
| drum samples | 3.2 | 100% | 0% | 13.2 kHz | 13.5 kHz | 56% |
| all notes | 11.3 | 30% | 41% | 13.0 kHz | 13.5 kHz | 271% |

PSG roles per GUN PSG+PCM game (most common role of each channel over its songs):

| game | square 1 | square 2 | wave | noise |
| --- | --- | --- | --- | --- |
| Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki | mid (14/19) | mid (13/19) | off (7/19) | off (19/19) |
| Captain Tsubasa - Eikou no Kiseki | high (15/21) | off (20/21) | bass (21/21) | off (21/21) |
| Gegege no Kitarou - Kikiippatsu! Youkai Rettou | mid (17/26) | mid (19/26) | high (8/26) | off (26/26) |
| GetBackers Dakkanya - Jigoku no Scaramouche | high (20/26) | mid (18/26) | bass (22/26) | perc (22/26) |
| Groove Adventure Rave - Hikari to Yami no Daikessen | high (24/25) | high (19/25) | bass (21/25) | perc (25/25) |
| Hikaru no Go | bass (27/32) | mid (22/32) | mid (22/32) | perc (16/32) |
| Hikaru no Go 2 | high (11/23) | bass (17/23) | off (21/23) | off (18/23) |
| Hunter X Hunter - Minna Tomodachi Daisakusen!! | high (36/60) | high (40/60) | off (59/60) | perc (56/60) |
| Kami no Kijutsu - Illusion of the Evil Eyes | high (16/30) | off (28/30) | bass (18/30) | off (25/30) |
| Minna no Ouji-sama | bass (5/10) | high (6/10) | off (5/10) | off (7/10) |
| Rave Master - Special Attack Force! [Groove Adventure Rave - Hikari to Yami no Daikessen 2] | high (27/43) | high (23/43) | off (39/43) | perc (39/43) |
| Shaman King - Master of Spirits | mid (23/25) | mid (21/25) | bass (23/25) | off (25/25) |
| Shaman King - Master of Spirits 2 | mid (11/14) | bass (11/14) | mid (8/14) | off (14/14) |
| Tennis no Ouji-sama - Aim at the Victory! | high (11/19) | off (19/19) | high (9/19) | perc (15/19) |
| Tennis no Ouji-sama - Genius Boys Academy | high (6/12) | off (6/12) | mid (8/12) | off (9/12) |
| Tennis no Ouji-sama 2003 - Passion Red | bass (10/17) | off (17/17) | high (11/17) | perc (16/17) |
| Tennis no Ouji-sama 2004 - Glorious Gold | high (13/20) | mid (12/20) | bass (11/20) | perc (20/20) |
| Yu-Gi-Oh! 7 Trials to Glory - World Championship Tournament 2005 [Yu-Gi-Oh! Duel Monsters International 2] | bass (2/5) | bass (4/5) | mid (3/5) | off (5/5) |
| Yu-Gi-Oh! Duel Monsters 5 Expert 1 | high (40/42) | mid (22/42) | bass (39/42) | perc (25/42) |
| Yu-Gi-Oh! Duel Monsters 6 Expert 2 | high (38/46) | off (46/46) | bass (45/46) | off (46/46) |
| Yu-Gi-Oh! Dungeon Dice Monsters | bass (11/28) | mid (20/28) | bass (16/28) | perc (26/28) |
| Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] | mid (15/32) | mid (19/32) | off (17/32) | off (22/32) |
| Yu-Gi-Oh! The Eternal Duelist Soul | high (46/54) | off (54/54) | bass (52/54) | off (52/54) |
| Yu-Gi-Oh! Ultimate Masters - World Championship 2006 [Yu-Gi-Oh! Duel Monsters Expert 2006] | mid (9/19) | mid (10/19) | bass (16/19) | perc (17/19) |
| Yu-Gi-Oh! Worldwide Edition - Stairway to the Destined Duel [Yu-Gi-Oh! Duel Monsters International] | high (45/53) | off (53/53) | bass (51/53) | off (51/53) |

## Shared PCM recordings

Across the GUN PSG+PCM games, **1377** distinct recordings were heard. **182** of them occur in two or more games (the most widely used one in 5 games). Identical sample data, or the same length within 0.5% with matching envelope and spectrum, counts as the same recording.

| GUN PSG+PCM game | recordings heard | shared with other GUN PSG+PCM games | share |
| --- | --- | --- | --- |
| Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki | 128 | 56 | 44% |
| Captain Tsubasa - Eikou no Kiseki | 34 | 19 | 56% |
| Gegege no Kitarou - Kikiippatsu! Youkai Rettou | 135 | 3 | 2% |
| GetBackers Dakkanya - Jigoku no Scaramouche | 36 | 1 | 3% |
| Groove Adventure Rave - Hikari to Yami no Daikessen | 54 | 0 | 0% |
| Hikaru no Go | 38 | 0 | 0% |
| Hikaru no Go 2 | 91 | 5 | 6% |
| Hunter X Hunter - Minna Tomodachi Daisakusen!! | 45 | 0 | 0% |
| Kami no Kijutsu - Illusion of the Evil Eyes | 113 | 15 | 13% |
| Minna no Ouji-sama | 72 | 17 | 24% |
| Rave Master - Special Attack Force! [Groove Adventure Rave - Hikari to Yami no Daikessen 2] | 36 | 0 | 0% |
| Shaman King - Master of Spirits | 113 | 57 | 50% |
| Shaman King - Master of Spirits 2 | 99 | 67 | 68% |
| Tennis no Ouji-sama - Aim at the Victory! | 37 | 6 | 16% |
| Tennis no Ouji-sama - Genius Boys Academy | 34 | 11 | 32% |
| Tennis no Ouji-sama 2003 - Passion Red | 41 | 9 | 22% |
| Tennis no Ouji-sama 2004 - Glorious Gold | 72 | 19 | 26% |
| Yu-Gi-Oh! 7 Trials to Glory - World Championship Tournament 2005 [Yu-Gi-Oh! Duel Monsters International 2] | 72 | 16 | 22% |
| Yu-Gi-Oh! Duel Monsters 5 Expert 1 | 27 | 0 | 0% |
| Yu-Gi-Oh! Duel Monsters 6 Expert 2 | 31 | 31 | 100% |
| Yu-Gi-Oh! Dungeon Dice Monsters | 22 | 1 | 4% |
| Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] | 118 | 52 | 44% |
| Yu-Gi-Oh! The Eternal Duelist Soul | 31 | 31 | 100% |
| Yu-Gi-Oh! Ultimate Masters - World Championship 2006 [Yu-Gi-Oh! Duel Monsters Expert 2006] | 170 | 38 | 22% |
| Yu-Gi-Oh! Worldwide Edition - Stairway to the Destined Duel [Yu-Gi-Oh! Duel Monsters International] | 31 | 31 | 100% |

Most shared pairs: Shaman King - Master of Spirits + Shaman King - Master of Spirits 2 (51); Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki + Yu-Gi-Oh! Ultimate Masters - World Championship 2006 [Yu-Gi-Oh! Duel Monsters Expert 2006] (36); Yu-Gi-Oh! Duel Monsters 6 Expert 2 + Yu-Gi-Oh! The Eternal Duelist Soul (31); Yu-Gi-Oh! Duel Monsters 6 Expert 2 + Yu-Gi-Oh! Worldwide Edition - Stairway to the Destined Duel [Yu-Gi-Oh! Duel Monsters International] (31); Yu-Gi-Oh! The Eternal Duelist Soul + Yu-Gi-Oh! Worldwide Edition - Stairway to the Destined Duel [Yu-Gi-Oh! Duel Monsters International] (31); Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki + Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] (28); Shaman King - Master of Spirits + Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] (22); Shaman King - Master of Spirits 2 + Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] (21); Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki + Shaman King - Master of Spirits (20); Captain Tsubasa - Eikou no Kiseki + Yu-Gi-Oh! Duel Monsters 6 Expert 2 (19); Captain Tsubasa - Eikou no Kiseki + Yu-Gi-Oh! The Eternal Duelist Soul (19); Captain Tsubasa - Eikou no Kiseki + Yu-Gi-Oh! Worldwide Edition - Stairway to the Destined Duel [Yu-Gi-Oh! Duel Monsters International] (19); Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki + Shaman King - Master of Spirits 2 (18); Tennis no Ouji-sama 2004 - Glorious Gold + Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] (18); Shaman King - Master of Spirits 2 + Yu-Gi-Oh! 7 Trials to Glory - World Championship Tournament 2005 [Yu-Gi-Oh! Duel Monsters International 2] (14).

For an MP2000 game the same measure is the share of its recordings that also occur in other games by the same developer. MP2000 games with recordings identical to ones in GUN PSG+PCM games: none.

## Method

* **Per song:** PSG notes start when a channel starts sounding, its level jumps up (re-trigger) or its pitch moves by ¾ semitone or more. ADSR is read from the per-frame envelope level of each note: attack = frames to 95% of the peak; sustain = the longest flat stretch after the peak; decay = frames from peak to that stretch; release = frames after it (MP2000 PCM: frames after the key-off flag). Role: noise = percussion; tone channels by median pitch (bass below E3, mid to G4, high above).
* **Wave channel:** the 32 (or 64) nibbles playing each frame, reduced to one period (a buffer holding the waveform twice counts once, an octave up), rotated so the fundamental starts at a rising zero, unit RMS, averaged over every frame it sounds.
* **Loudness:** PSG per channel from the hardware state (envelope level × NR50 master × PSG ratio, wave scaled by its waveform RMS) as dB of one full-scale square; PSG and PCM output levels in dBFS from the two separate renders (DirectSound only, PSG only), "while playing" = 100 ms blocks above −60 dBFS.
* **PCM samples:** MP2000 from each DirectSound channel's WaveData (loop flag, loop start, size, rate = freq/1024, i.e. the rate at key 60); GUN from the mixer's channel records in IWRAM (read position, bytes left, step, volume; found per game) and the sample header before the data ([u32 step at the sample's own pitch][u32 length][u32 loop offset or -1]; the 2001 build with 12-byte channels uses [start][params][end] instrument entries and no loop flag, so a loop is read from the channel going back to an earlier position after running out of sample). GUN headers hold a mixer step, not a rate in Hz, so a GUN sample's own rate is the rate it plays at when the step equals that value. Drum = not looping and no clear period (autocorrelation peak after the first zero crossing below 0.5). Sample rate = the sample's own rate; playback rate = what it actually played at.
* **Per game:** median over its songs. **GUN PSG+PCM profile:** mean over the GUN PSG+PCM games; spread = their standard deviation.
* **Distance:** per measure |game − GUN PSG+PCM| ÷ max(a fixed "clearly different" step, the GUN PSG+PCM spread), capped at 5. A measure GUN PSG+PCM has and the game lacks (a PSG channel it never uses) counts 5. Category = RMS of its measures; overall = mean of the 11 categories. Steps: 0.1–0.15 for shares of time/notes, ¼ octave for rates, ½ octave for pitch, 1–2 frames for envelope times, 0.12 for sustain levels, 3 dB for levels.
* GUN mixes in software like MP2000 (a RAM buffer DMA'd to the FIFOs), so its hardware handling is directly comparable.
* Nothing here contains ROM data, samples or audio; the scripts read GSF sets you supply.
