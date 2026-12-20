# Which MP2000 game is closest to Konami's GUN GBA sound driver, 2003–2006 family, in the songs it plays with both PSG and PCM?

**Power Pro Kun Pocket 3** (2001, Konami) is the closest of 347 MP2000 games, overall distance **0.98**. Next: Tekken Advance (2001) 0.98; Momotarou Dentetsu G - Gold Deck wo Tsukure! (2005) 1.00; J-League Pocket (2001) 1.01; J-League Pocket 2 (2002) 1.04.

Distances are in units of "clearly different" (see *Method*): 0 is identical to the GUN 2003–2006 PSG+PCM average, 1 is one clear step away, 5 is the cap. For reference, the GUN 2003–2006 PSG+PCM games themselves sit at 0.63–1.24 from their own average.

Closest game per category:

| category | closest MP2000 game | distance | runner-up |
| --- | --- | --- | --- |
| Hardware handling | Batman - Vengeance (2001) | 0.43 | Star Wars Trilogy - Apprentice of the Force 0.43 |
| PSG channel use | Mario Kart - Super Circuit [Mario Kart Advance] (2001) | 0.51 | Zero One SP 0.57 |
| PSG ADSR per channel | Croket! 4 - Bank no Mori no Mamorigami (2004) | 0.80 | Hot Wheels - World Race 0.82 |
| Wave-channel shape | Boulder Dash EX (2002) | 0.94 | Jurassic Park III - Park Builder [Jurassic Park III - Kyouryuu ni Ai ni Ikou!] 0.94 |
| PSG loudness | SD Gundam Force (2004) | 0.29 | Kawa no Nushi Tsuri 5 - Fushigi no Mori kara 0.30 |
| PCM recordings shared between games | Kappa no Kai-kata - Kaatan Daibouken! (2005) | 0.24 | Summon Night - Craft Sword Monogatari - Hajimari no Ishi 0.54 |
| PCM loop patterns | Silk to Cotton (2002) | 0.48 | Black Black 0.49 |
| PCM ADSR | Goemon New Age Shutsudou! (2002) | 0.20 | Konjiki no Gashbell!! - Makai no Bookmark 0.21 |
| PCM channel use | Wanko de Kururin! Wancle (2004) | 0.19 | Bomberman Max 2 - Red Advance [Bomberman Max 2 - Max Version] 0.20 |
| PCM loudness | Cinnamon Game Series 2 - Yume no Daibouken (2004) | 0.12 | Densetsu no Starfy 0.16 |
| PCM sample rate | Mother 3 (2006) | 0.35 | Mother 3 (HQ Sound Mixing Hack) 0.47 |

## Data

* **GUN 2003–2006 PSG+PCM driver:** 12 games, 266 songs. Each game counts once in the average, whatever its number of songs: Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki, Gegege no Kitarou - Kikiippatsu! Youkai Rettou, Hunter X Hunter - Minna Tomodachi Daisakusen!!, Minna no Ouji-sama, Shaman King - Master of Spirits, Shaman King - Master of Spirits 2, Tennis no Ouji-sama - Aim at the Victory!, Tennis no Ouji-sama 2003 - Passion Red, Tennis no Ouji-sama 2004 - Glorious Gold, Yu-Gi-Oh! 7 Trials to Glory - World Championship Tournament 2005 [Yu-Gi-Oh! Duel Monsters International 2], Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King], Yu-Gi-Oh! Ultimate Masters - World Championship 2006 [Yu-Gi-Oh! Duel Monsters Expert 2006].
* **MP2000:** 347 games, 3400 songs (up to 12 BGM tracks per game, spread over its track list; tracks of 25 s or more; the first 120 s of each).
* Every song was played on the mGBA core (`tools/gsf2wav`) twice: DirectSound only with a per-frame log (`--deep`: sound registers, PSG state, DMA source addresses, FIFO levels, MP2000 SoundInfo and all channel structs), then PSG only, plus a third run logging the GUN mixer's channel records every frame (`--probe`). Everything below is measured from those runs.

PSG+PCM comparison: on both sides only the songs in which a PSG channel plays a note and PCM plays too. GUN 2003–2006 PSG+PCM: the 12 games with at least 3 such songs (Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki 19 of 30, Gegege no Kitarou - Kikiippatsu! Youkai Rettou 26 of 34, Hunter X Hunter - Minna Tomodachi Daisakusen!! 60 of 60, Minna no Ouji-sama 10 of 32, Shaman King - Master of Spirits 25 of 26, Shaman King - Master of Spirits 2 14 of 26, Tennis no Ouji-sama - Aim at the Victory! 19 of 21, Tennis no Ouji-sama 2003 - Passion Red 17 of 17, Tennis no Ouji-sama 2004 - Glorious Gold 20 of 20, Yu-Gi-Oh! 7 Trials to Glory - World Championship Tournament 2005 [Yu-Gi-Oh! Duel Monsters International 2] 5 of 27, Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] 32 of 40, Yu-Gi-Oh! Ultimate Masters - World Championship 2006 [Yu-Gi-Oh! Duel Monsters Expert 2006] 19 of 20). Left out: Mermaid Melody - Pichi Pichi Pitch (0 of 14), Mermaid Melody - Pichi Pichi Pitch - Pichi Pichitto Live Start! (0 of 43), Yu-Gi-Oh! World Championship Tournament 2004 [Yu-Gi-Oh! Duel Monsters Expert 3] (1 of 12). MP2000: the 347 of the 764 MP2000 games with at least 3 such songs, 3400 of their 3996 measured songs; every game's profile, on both sides, is built from those songs alone. All 11 categories count. The GUN driver is split in two families by its code: the Thumb code each game executes while two songs play (execute-only coverage), with address-only operands masked, compared in 6-instruction windows. Anchors: Captain Tsubasa and the two Rave games (old), Animal Yokochou, Minna no Ouji-sama and the two Mermaid Melody games (new). This family: Tennis no Ouji-sama Aim at the Victory (December 2002, already on the new code), Tennis no Ouji-sama 2003 and 2004, Hunter X Hunter, both Mermaid Melody games, Minna no Ouji-sama, Gegege no Kitarou, Yu-Gi-Oh! WCT 2004, 7 Trials to Glory, GX Duel Academy and Ultimate Masters 2006, Shaman King 1 and 2, and Animal Yokochou: Doki Doki Kyuushutsu Daisakusen! no Maki (ripped here from the ROM, see gun/README.md; it has no JoshW set). They share 26–48 % of windows with the new anchors and 10–19 % with the old.

## Overall ranking (top 40)

| # | game | year | developer | songs | overall | Hardware handling | PSG channel use | PSG ADSR | Wave-channel shape | PSG loudness | Shared PCM recordings | PCM loop patterns | PCM ADSR | PCM channel use | PCM loudness | PCM sample rate | recordings shared with GUN 2003–2006 PSG+PCM games |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Power Pro Kun Pocket 3 | 2001 | Konami | 11 | **0.98** | 1.25 | 1.45 | 1.45 | 1.18 | 0.77 | 1.58 | 0.88 | 0.87 | 0.43 | 0.30 | 0.58 | 0 |
| 2 | Tekken Advance | 2001 | Eighting | 9 | **0.98** | 1.70 | 0.74 | 1.17 | 1.44 | 1.26 | 1.22 | 1.24 | 0.28 | 0.43 | 0.72 | 0.57 | 0 |
| 3 | Momotarou Dentetsu G - Gold Deck wo Tsukure! | 2005 | Hudson | 11 | **1.00** | 1.33 | 0.65 | 1.06 | 1.92 | 0.62 | 0.68 | 0.95 | 0.49 | 0.97 | 0.35 | 1.99 | 0 |
| 4 | J-League Pocket | 2001 | KCE Osaka, Major A | 11 | **1.01** | 0.80 | 1.47 | 1.15 | 2.02 | 1.29 | 1.28 | 0.70 | 0.44 | 0.97 | 0.48 | 0.55 | 0 |
| 5 | J-League Pocket 2 | 2002 | KCE Osaka, Major A | 12 | **1.04** | 1.16 | 1.18 | 1.39 | 1.72 | 1.39 | 0.82 | 0.63 | 1.00 | 0.81 | 0.88 | 0.51 | 0 |
| 6 | Mermaid Melody - Pichi Pichi Pitch - Pichi Pichi Party | 2003 | KCE Japan, Atelier Double | 9 | **1.06** | 0.78 | 1.17 | 1.00 | 1.54 | 0.83 | 1.95 | 0.97 | 1.54 | 0.50 | 0.47 | 0.97 | 0 |
| 7 | Croket! 2 - Yami no Bank to Banqueen | 2003 | KCE Studios | 11 | **1.07** | 0.80 | 0.61 | 1.10 | 1.69 | 0.68 | 0.96 | 1.51 | 0.82 | 0.74 | 0.67 | 2.15 | 0 |
| 8 | Mario Kart - Super Circuit [Mario Kart Advance] | 2001 | Intelligent Systems | 12 | **1.10** | 1.96 | 0.51 | 1.08 | 1.47 | 0.49 | 1.11 | 1.08 | 0.55 | 0.92 | 0.22 | 2.73 | 0 |
| 9 | Youkaidou | 2002 | Fuuki | 12 | **1.11** | 1.25 | 0.67 | 1.25 | 1.41 | 0.38 | 1.58 | 0.79 | 1.09 | 1.18 | 0.34 | 2.25 | 0 |
| 10 | Croket! 3 - Granyuu Oukoku no Nazo | 2003 | Will, KCE Studios | 10 | **1.11** | 0.81 | 0.78 | 1.35 | 1.57 | 0.65 | 1.19 | 1.09 | 0.67 | 2.06 | 0.40 | 1.69 | 0 |
| 11 | Pawa Poke Dash | 2006 | Konami | 12 | **1.14** | 1.16 | 1.67 | 1.40 | 1.02 | 1.07 | 2.75 | 0.90 | 0.67 | 0.94 | 0.29 | 0.62 | 0 |
| 12 | Densetsu no Starfy 2 | 2003 | Tose | 12 | **1.14** | 0.59 | 1.12 | 1.41 | 1.70 | 1.03 | 1.34 | 1.16 | 0.43 | 0.62 | 0.80 | 2.32 | 0 |
| 13 | Power Pro Kun Pocket 7 | 2004 | Konami | 12 | **1.14** | 1.16 | 1.56 | 1.40 | 1.34 | 0.86 | 2.56 | 0.90 | 0.76 | 1.02 | 0.36 | 0.63 | 0 |
| 14 | Sonic Advance 3 | 2004 | Dimps | 12 | **1.14** | 1.28 | 1.18 | 1.51 | 2.04 | 1.72 | 1.06 | 0.79 | 0.35 | 0.24 | 0.85 | 1.58 | 0 |
| 15 | Croket! 4 - Bank no Mori no Mamorigami | 2004 | KCE Studios | 12 | **1.16** | 0.87 | 0.93 | 0.80 | 1.51 | 0.84 | 0.89 | 1.02 | 1.85 | 1.44 | 0.60 | 1.96 | 0 |
| 16 | Pokemon Emerald [Pocket Monsters Emerald] | 2004 | Game Freak | 12 | **1.17** | 1.28 | 0.91 | 1.31 | 1.31 | 0.44 | 1.86 | 1.04 | 1.57 | 1.26 | 0.97 | 0.91 | 0 |
| 17 | Bomberman Max 2 - Red Advance [Bomberman Max 2 - Max Version] | 2002 | Hudson | 12 | **1.18** | 0.85 | 1.14 | 1.53 | 1.41 | 0.91 | 2.33 | 0.80 | 0.84 | 0.20 | 0.63 | 2.33 | 0 |
| 18 | Power Pro Kun Pocket 5 | 2003 | Konami | 12 | **1.19** | 1.25 | 1.50 | 1.10 | 1.86 | 0.78 | 1.67 | 1.03 | 0.84 | 0.92 | 0.77 | 1.36 | 0 |
| 19 | Power Pro Kun Pocket 6 | 2003 | Konami | 12 | **1.20** | 1.16 | 1.65 | 1.39 | 1.49 | 0.92 | 2.64 | 1.04 | 0.68 | 0.82 | 0.68 | 0.71 | 0 |
| 20 | Sonic Advance | 2001 | Sonic Team, Dimps | 12 | **1.20** | 1.68 | 1.07 | 1.73 | 1.66 | 2.00 | 1.01 | 0.59 | 0.69 | 0.32 | 0.92 | 1.54 | 0 |
| 21 | Sonic Advance 2 | 2002 | Sonic Team, Dimps | 12 | **1.20** | 1.34 | 1.12 | 1.58 | 2.06 | 2.19 | 0.66 | 0.53 | 0.49 | 0.66 | 1.01 | 1.60 | 0 |
| 22 | Yggdra Union - We'll Never Fight Alone [Yggdra Union] | 2006 | Sting | 11 | **1.21** | 1.85 | 0.97 | 1.34 | 1.46 | 0.74 | 0.72 | 0.99 | 0.39 | 1.84 | 0.63 | 2.33 | 0 |
| 23 | Densetsu no Starfy | 2002 | Tose | 11 | **1.21** | 0.85 | 1.37 | 1.33 | 1.70 | 0.99 | 1.32 | 2.04 | 0.80 | 0.74 | 0.16 | 1.99 | 0 |
| 24 | Power Pro Kun Pocket 1&2 | 2004 | Konami | 12 | **1.22** | 1.16 | 1.50 | 1.76 | 1.56 | 0.85 | 2.71 | 1.05 | 0.83 | 0.78 | 0.51 | 0.70 | 0 |
| 25 | One Piece - Going Baseball Kaizoku Yakyuu | 2004 | Now Production | 10 | **1.23** | 2.23 | 0.65 | 2.03 | 1.41 | 1.24 | 1.21 | 1.22 | 0.37 | 0.72 | 0.35 | 2.06 | 0 |
| 26 | Granbo | 2001 | Capcom | 12 | **1.23** | 0.97 | 1.21 | 1.50 | 1.55 | 0.79 | 1.74 | 0.92 | 1.08 | 0.87 | 1.03 | 1.84 | 0 |
| 27 | Mario Party Advance | 2005 | Hudson | 12 | **1.23** | 0.90 | 0.93 | 1.63 | 1.50 | 0.69 | 1.16 | 1.78 | 0.66 | 0.95 | 1.07 | 2.29 | 0 |
| 28 | Ultimate Muscle - The Kinnikuman Legacy - The Path of the Superhero [Kinnikuman Nisei - Seigi Choujin he no Michi] | 2002 | ShunDa | 12 | **1.25** | 0.59 | 1.41 | 1.07 | 1.75 | 0.97 | 2.81 | 0.82 | 0.23 | 1.77 | 1.75 | 0.55 | 0 |
| 29 | Summon Night - Swordcraft Story 2 [Summon Night - Craft Sword Monogatari 2] | 2004 | Flight-Plan | 10 | **1.25** | 1.61 | 1.17 | 1.17 | 1.43 | 1.38 | 0.78 | 1.04 | 1.45 | 0.52 | 0.91 | 2.35 | 0 |
| 30 | Shining Force - Resurrection of the Dark Dragon [Shining Force - Kuroki Ryuu no Fukkatsu] | 2004 | Amusement Vision, Climax | 12 | **1.25** | 1.78 | 1.19 | 1.59 | 1.54 | 1.09 | 1.42 | 0.93 | 0.58 | 1.18 | 0.57 | 1.94 | 0 |
| 31 | Ed, Edd n Eddy - Jawbreakers! | 2002 | Climax Group | 10 | **1.26** | 0.96 | 0.94 | 1.05 | 1.55 | 1.40 | 2.33 | 0.78 | 1.37 | 0.60 | 0.63 | 2.21 | 0 |
| 32 | W.I.T.C.H. | 2005 | Climax | 12 | **1.26** | 1.56 | 1.32 | 1.31 | 1.03 | 1.53 | 1.67 | 1.08 | 1.22 | 0.78 | 0.68 | 1.64 | 0 |
| 33 | Tantei Gakuen Q - Meitantei wa Kimi da! | 2003 | KCE Japan, Intense | 10 | **1.26** | 1.78 | 1.18 | 1.03 | 1.93 | 1.50 | 0.68 | 0.71 | 0.55 | 1.20 | 0.64 | 2.69 | 0 |
| 34 | Tantei Gakuen Q - Kyuukyoku Trick ni Idome! | 2004 | KCE Japan, Intense | 12 | **1.27** | 1.78 | 1.26 | 1.08 | 2.31 | 1.46 | 0.79 | 0.69 | 0.57 | 1.09 | 0.63 | 2.27 | 0 |
| 35 | Eyeshield 21 - Devilbats Devildays | 2006 | Eighting | 11 | **1.28** | 0.79 | 0.91 | 2.54 | 1.46 | 0.94 | 1.12 | 0.61 | 1.13 | 2.09 | 0.40 | 2.08 | 0 |
| 36 | Summon Night - Craft Sword Monogatari - Hajimari no Ishi | 2005 | Flight-Plan | 11 | **1.28** | 1.61 | 1.34 | 1.17 | 1.38 | 1.69 | 0.54 | 0.85 | 0.95 | 1.60 | 1.35 | 1.64 | 0 |
| 37 | Gyakuten Saiban | 2001 | Capcom Production Studio 4 | 12 | **1.29** | 1.50 | 1.19 | 1.63 | 1.76 | 0.95 | 2.10 | 0.68 | 0.22 | 2.05 | 1.45 | 0.61 | 0 |
| 38 | Lufia - The Ruins of Lore [Chinmoku no Iseki - Estpolis Gaiden] | 2002 | Atelier Double | 7 | **1.30** | 0.46 | 1.22 | 1.00 | 1.50 | 1.33 | 2.40 | 1.40 | 1.35 | 1.36 | 0.56 | 1.69 | 0 |
| 39 | Sengoku Kakumei Gaiden | 2003 | KCE Studios | 11 | **1.30** | 0.47 | 1.35 | 0.97 | 1.73 | 0.99 | 1.75 | 1.87 | 0.91 | 1.50 | 0.92 | 1.84 | 0 |
| 40 | Miracle! Panzou - 7-tsu no Hoshi no Uchuu Kaizoku | 2005 | Atlus | 11 | **1.30** | 1.51 | 0.74 | 1.91 | 1.57 | 0.71 | 1.86 | 0.93 | 1.57 | 0.71 | 0.72 | 2.12 | 0 |

The full list is in `ranking.csv`.

## The GUN 2003–2006 PSG+PCM games against their own average

Each GUN 2003–2006 PSG+PCM game against the GUN 2003–2006 PSG+PCM average it is part of: how far the driver's own games spread, category by category.

| game | overall | Hardware handling | PSG channel use | PSG ADSR | Wave-channel shape | PSG loudness | Shared PCM recordings | PCM loop patterns | PCM ADSR | PCM channel use | PCM loudness | PCM sample rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] | 0.63 | 0.26 | 0.82 | 0.30 | 0.76 | 0.74 | 0.79 | 1.10 | 0.48 | 0.85 | 0.48 | 0.34 |
| Yu-Gi-Oh! Ultimate Masters - World Championship 2006 [Yu-Gi-Oh! Duel Monsters Expert 2006] | 0.67 | 0.49 | 0.81 | 0.27 | 0.30 | 1.04 | 1.09 | 0.53 | 0.27 | 1.12 | 0.88 | 0.56 |
| Hunter X Hunter - Minna Tomodachi Daisakusen!! | 0.67 | 0.29 | 1.05 | 0.17 | 0.91 | 0.74 | 1.38 | 0.83 | 0.32 | 0.19 | 0.34 | 1.17 |
| Minna no Ouji-sama | 0.71 | 0.31 | 0.85 | 0.61 | 2.79 | 0.97 | 0.34 | 0.58 | 0.38 | 0.53 | 0.15 | 0.35 |
| Tennis no Ouji-sama 2004 - Glorious Gold | 0.75 | 0.54 | 1.13 | 0.24 | 0.32 | 0.94 | 0.21 | 1.56 | 0.27 | 0.60 | 1.38 | 1.08 |
| Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki | 0.91 | 0.26 | 2.04 | 2.50 | 0.51 | 1.66 | 0.87 | 0.48 | 0.22 | 0.68 | 0.37 | 0.48 |
| Tennis no Ouji-sama - Aim at the Victory! | 1.03 | 0.23 | 2.16 | 2.53 | 0.74 | 1.85 | 1.26 | 0.58 | 0.38 | 0.91 | 0.34 | 0.35 |
| Shaman King - Master of Spirits | 1.08 | 0.22 | 2.24 | 2.52 | 0.73 | 1.84 | 0.95 | 0.97 | 0.74 | 0.83 | 0.43 | 0.43 |
| Yu-Gi-Oh! 7 Trials to Glory - World Championship Tournament 2005 [Yu-Gi-Oh! Duel Monsters International 2] | 1.09 | 0.46 | 2.11 | 2.56 | 1.44 | 1.79 | 0.30 | 0.80 | 0.14 | 0.80 | 0.32 | 1.32 |
| Gegege no Kitarou - Kikiippatsu! Youkai Rettou | 1.10 | 0.23 | 2.09 | 2.52 | 1.64 | 1.74 | 1.21 | 0.63 | 0.31 | 0.33 | 0.65 | 0.72 |
| Shaman King - Master of Spirits 2 | 1.12 | 0.46 | 2.15 | 2.57 | 0.54 | 1.72 | 1.50 | 1.30 | 0.64 | 0.71 | 0.28 | 0.46 |
| Tennis no Ouji-sama 2003 - Passion Red | 1.24 | 0.44 | 2.16 | 2.53 | 1.12 | 1.93 | 1.05 | 0.95 | 0.41 | 1.06 | 0.84 | 1.14 |

## The GUN 2001–2003 PSG+PCM games against the GUN 2003–2006 PSG+PCM profile

The same distances, for the 13 GUN 2001–2003 PSG+PCM games (kept out of the GUN 2003–2006 PSG+PCM average). Median overall **1.70**, against 0.63–1.24 for the GUN 2003–2006 PSG+PCM games themselves and 0.98 for the closest MP2000 game. Rank = where each would place among the MP2000 games.

| game | year | overall | would rank | Hardware handling | PSG channel use | PSG ADSR | Wave-channel shape | PSG loudness | Shared PCM recordings | PCM loop patterns | PCM ADSR | PCM channel use | PCM loudness | PCM sample rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Kami no Kijutsu - Illusion of the Evil Eyes | 2002 | 0.72 | 1 | 1.47 | 0.85 | 0.40 | 0.68 | 0.96 | 0.72 | 0.63 | 0.24 | 0.78 | 0.56 | 0.56 |
| Rave Master - Special Attack Force! [Groove Adventure Rave - Hikari to Yami no Daikessen 2] | 2002 | 0.80 | 1 | 0.43 | 1.06 | 0.49 | 0.71 | 0.79 | 1.61 | 1.01 | 0.46 | 1.21 | 0.48 | 0.57 |
| Hikaru no Go 2 | 2002 | 0.99 | 3 | 0.38 | 1.23 | 0.63 | 4.08 | 1.25 | 0.86 | 0.50 | 0.28 | 0.58 | 0.49 | 0.57 |
| Tennis no Ouji-sama - Genius Boys Academy | 2002 | 1.13 | 11 | 1.45 | 0.78 | 0.42 | 4.22 | 1.01 | 1.31 | 0.87 | 0.31 | 1.18 | 0.41 | 0.45 |
| Groove Adventure Rave - Hikari to Yami no Daikessen | 2002 | 1.21 | 23 | 1.45 | 1.39 | 0.80 | 1.03 | 2.15 | 1.22 | 1.17 | 0.25 | 0.66 | 1.28 | 1.88 |
| Captain Tsubasa - Eikou no Kiseki | 2002 | 1.56 | 128 | 1.45 | 2.24 | 2.96 | 0.84 | 2.75 | 1.66 | 1.26 | 0.44 | 0.73 | 0.96 | 1.88 |
| Yu-Gi-Oh! Duel Monsters 5 Expert 1 | 2001 | 1.70 | 176 | 2.17 | 1.15 | 0.86 | 1.47 | 2.64 | 1.95 | 1.42 | 0.41 | 2.72 | 1.90 | 2.01 |
| Yu-Gi-Oh! The Eternal Duelist Soul | 2002 | 1.71 | 179 | 1.55 | 2.21 | 2.55 | 0.84 | 2.54 | 3.04 | 1.34 | 0.41 | 1.36 | 1.11 | 1.88 |
| Yu-Gi-Oh! Worldwide Edition - Stairway to the Destined Duel [Yu-Gi-Oh! Duel Monsters International] | 2003 | 1.71 | 179 | 1.55 | 2.20 | 2.56 | 0.84 | 2.54 | 3.04 | 1.36 | 0.41 | 1.35 | 1.11 | 1.88 |
| GetBackers Dakkanya - Jigoku no Scaramouche | 2001 | 1.89 | 225 | 2.17 | 0.97 | 1.11 | 1.40 | 2.78 | 1.54 | 1.52 | 0.77 | 3.92 | 2.55 | 2.09 |
| Yu-Gi-Oh! Dungeon Dice Monsters | 2001 | 1.90 | 227 | 2.17 | 0.99 | 1.15 | 1.44 | 2.73 | 2.13 | 1.56 | 0.84 | 3.93 | 1.96 | 1.98 |
| Yu-Gi-Oh! Duel Monsters 6 Expert 2 | 2001 | 1.91 | 227 | 1.55 | 2.96 | 3.56 | 0.84 | 3.00 | 3.04 | 1.34 | 0.39 | 1.32 | 1.07 | 1.88 |
| Hikaru no Go | 2001 | 2.06 | 270 | 1.56 | 1.00 | 1.29 | 4.34 | 2.84 | 1.55 | 1.80 | 0.46 | 3.85 | 2.04 | 1.88 |

## GUN 2003–2006 PSG+PCM profile against MP2000, category by category

GUN 2003–2006 PSG+PCM = mean of the 12 games (± their spread). MP2000 = median over the ranked MP2000 games (their PSG+PCM songs). Last column: Power Pro Kun Pocket 3.

### Hardware handling

Closest: Batman - Vengeance 0.43, Star Wars Trilogy - Apprentice of the Force 0.43, Narikiri Jockey Game - Yuushun Rhapsody 0.44, Lufia - The Ruins of Lore [Chinmoku no Iseki - Estpolis Gaiden] 0.46, Turbo Turtle Adventure 0.46, Adventure of Tokyo Disney Sea 0.46, Teenage Mutant Ninja Turtles 0.46, Boulder Dash EX 0.46, Driven 0.46, Kidou Tenshi Angelic Layer - Misaki to Yume no Tenshi-tachi 0.46.

| measure | GUN 2003–2006 PSG+PCM | ± | MP2000 median | Power Pro Kun Pocket 3 |
| --- | --- | --- | --- | --- |
| DirectSound voices available (log2) | 6.6 | 0.30 | 8.0 | 6.0 |
| FIFOs at 100 % volume | 100% | 0.00 | 100% | 100% |
| FIFOs in use | 200% | 0.00 | 200% | 200% |
| FIFOs routed to both speakers | 0% | 0.00 | 0% | 0% |
| PCM from a RAM mix buffer | 32% | 0.45 | 100% | 100% |
| PCM output rate (octaves) | 20.0 kHz | 0.15 | 15.8 kHz | 26.8 kHz |
| PCM streamed by DMA straight from ROM | 0% | 0.00 | 0% | 0% |
| PSG master volume (NR50) | 100% | 0.00 | 100% | 100% |
| PSG notes using the hardware envelope | 0% | 0.00 | 33% | 0% |
| PSG/DirectSound mix ratio | 100% | 0.00 | 100% | 50% |
| SOUNDBIAS resolution setting | 1.00 | 0.00 | 1.00 | 0.00 |
| timer retunes per second (log2 1+n) | 0.0 | 0.00 | 0.0 | 0.0 |
| timers driving the FIFOs | 100% | 0.00 | 100% | 100% |

### PSG channel use

Closest: Mario Kart - Super Circuit [Mario Kart Advance] 0.51, Zero One SP 0.57, Mini Moni. - Onegai Ohoshi-sama! 0.61, Croket! 2 - Yami no Bank to Banqueen 0.61, Momotarou Dentetsu G - Gold Deck wo Tsukure! 0.65, One Piece - Going Baseball Kaizoku Yakyuu 0.65, One Piece - Mezase! King of Berry 0.67, Youkaidou 0.67, Airforce Delta Storm [Airforce Delta II] [Deadly Skies] 0.69, Shikakui Atama wo Marukusuru Advance - Kokugo, Sansuu, Shakai, Rika 0.74.

| measure | GUN 2003–2006 PSG+PCM | ± | MP2000 median | Power Pro Kun Pocket 3 |
| --- | --- | --- | --- | --- |
| PSG channels sounding at once | 1.45 | 0.61 | 1.47 | 3.05 |
| PSG channels used | 3.00 | 0.58 | 3.00 | 4.00 |
| noise: 7-bit mode | 0% | 0.00 | 0% | 0% |
| noise: centred | 100% | 0.00 | 100% | 100% |
| noise: clock settings (log2) | 1.1 | 0.35 | 1.0 | 3.0 |
| noise: notes per second (log2 1+n) | 3.3 | 0.67 | 4.5 | 8.9 |
| noise: role | off 57%, perc 43% | 0.40 | – | perc 100% |
| noise: time sounding | 7% | 0.09 | 0% | 27% |
| square 1: centred | 85% | 0.33 | 100% | 39% |
| square 1: duty | 25% 40%, 50% 39%, 12.5% 17% | 0.50 | – | 25% 75%, 50% 14%, 12.5% 11% |
| square 1: median pitch (octaves) | D4 | 8.5 st | A4 | E4 |
| square 1: notes per second (log2 1+n) | 2.7 | 0.26 | 3.1 | 2.8 |
| square 1: role | mid 43%, high 30%, bass 18%, off 8% | 0.33 | – | mid 55%, high 45% |
| square 1: sweep in use | 0% | 0.00 | 0% | 0% |
| square 1: time sounding | 55% | 0.15 | 56% | 99% |
| square 2: centred | 61% | 0.48 | 100% | 38% |
| square 2: duty | 50% 39%, 25% 36%, 12.5% 23% | 0.49 | – | 25% 82%, 12.5% 12%, 50% 5% |
| square 2: median pitch (octaves) | C#4 | 10.0 st | G4 | E4 |
| square 2: notes per second (log2 1+n) | 2.1 | 0.49 | 3.0 | 2.0 |
| square 2: role | mid 38%, off 27%, high 20%, bass 14% | 0.46 | – | mid 64%, high 27%, off 9% |
| square 2: time sounding | 43% | 0.28 | 57% | 99% |
| wave: centred | 89% | 0.29 | 100% | 30% |
| wave: median pitch (octaves) | B3 | 9.9 st | A2 | B4 |
| wave: notes per second (log2 1+n) | 2.3 | 0.59 | 2.7 | 2.1 |
| wave: role | bass 31%, off 30%, mid 20%, high 19% | 0.40 | – | high 82%, mid 9%, bass 9% |
| wave: time sounding | 35% | 0.30 | 48% | 96% |

### PSG ADSR

Closest: Croket! 4 - Bank no Mori no Mamorigami 0.80, Hot Wheels - World Race 0.82, Sengoku Kakumei Gaiden 0.97, Yuujou no Victory Goal - 4V4 Arashi Get the Goal!! 0.98, Teenage Mutant Ninja Turtles 2 - Battle Nexus 0.98, SD Gundam Force 0.98, Kiss x Kiss - Seirei Gakuen 0.98, Sentouin Yamada Hajime 0.99, Airforce Delta Storm [Airforce Delta II] [Deadly Skies] 0.99, Street Fighter Alpha 3 [Street Fighter Zero 3 Upper] 0.99.

| measure | GUN 2003–2006 PSG+PCM | ± | MP2000 median | Power Pro Kun Pocket 3 |
| --- | --- | --- | --- | --- |
| noise: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| noise: decay (frames) | 0.79 | 0.36 | 1.00 | 1.00 |
| noise: envelope type | flat 98% | 0.03 | – | flat 86%, decay-sustain 14% |
| noise: note length (log2 frames) | 3 | 0.79 | 3 | 2 |
| noise: peak level (of 15) | 0.12 | 0.04 | 0.13 | 0.16 |
| noise: release (frames) | 0.00 | 0.00 | 0.00 | 0.67 |
| noise: sustain (of peak) | 100% | 0.00 | 71% | 97% |
| square 1: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| square 1: decay (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| square 1: envelope type | flat 96% | 0.03 | – | flat 77%, decay-sustain 23% |
| square 1: note length (log2 frames) | 9 | 0.42 | 9 | 14 |
| square 1: peak level (of 15) | 0.17 | 0.06 | 0.18 | 0.41 |
| square 1: release (frames) | 0.14 | 0.31 | 0.27 | 4.47 |
| square 1: sustain (of peak) | 100% | 0.00 | 98% | 93% |
| square 2: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| square 2: decay (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| square 2: envelope type | flat 92%, decay-sustain 8% | 0.05 | – | flat 80%, decay-sustain 20% |
| square 2: note length (log2 frames) | 10 | 0.57 | 9 | 20 |
| square 2: peak level (of 15) | 0.15 | 0.03 | 0.17 | 0.44 |
| square 2: release (frames) | 0.60 | 0.91 | 0.34 | 6.26 |
| square 2: sustain (of peak) | 99% | 0.01 | 98% | 94% |
| wave: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| wave: decay (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| wave: envelope type | flat 100% | 0.00 | – | flat 86%, decay-sustain 14% |
| wave: note length (log2 frames) | 10 | 0.72 | 10 | 21 |
| wave: peak level (of 15) | 1.00 | 0.00 | 0.40 | 0.68 |
| wave: release (frames) | 0.00 | 0.00 | 0.00 | 2.35 |
| wave: sustain (of peak) | 100% | 0.00 | 100% | 96% |

### Wave-channel shape

Closest: Boulder Dash EX 0.94, Jurassic Park III - Park Builder [Jurassic Park III - Kyouryuu ni Ai ni Ikou!] 0.94, Pawa Poke Dash 1.02, W.I.T.C.H. 1.03, Shaman King - Chou Senjiryakketsu 3 1.04, Shaman King - Chou Senjiryakketsu 2 1.04, Batman - Vengeance 1.10, Puyo Pop [Minna de Puyo Puyo] 1.14, Power Pro Kun Pocket 3 1.18, International Superstar Soccer Advance [Jikkyou World Soccer Pocket 2] 1.21.

| measure | GUN 2003–2006 PSG+PCM | ± | MP2000 median | Power Pro Kun Pocket 3 |
| --- | --- | --- | --- | --- |
| distinct waveforms per song (log2) | 3.7 | 0.83 | 1.0 | 2.0 |

GUN 2003–2006 PSG+PCM's average wave-channel waveform (one period, phase-aligned, unit RMS) and its harmonics 1–8: 0.81, 0.18, 0.29, 0.07, 0.19, 0.06, 0.17, 0.05. `wave_shapes.png` plots it against the closest games.

### PSG loudness

Closest: SD Gundam Force 0.29, Kawa no Nushi Tsuri 5 - Fushigi no Mori kara 0.30, Youkaidou 0.38, Sentouin Yamada Hajime 0.43, Pokemon Emerald [Pocket Monsters Emerald] 0.44, One Piece - Mezase! King of Berry 0.46, Dogz - Fashion [Oshare Wanko] 0.47, Zero One 0.47, Mario Kart - Super Circuit [Mario Kart Advance] 0.49, Drill Dozer [Screw Breaker - Goushin Dorirurero] 0.50.

| measure | GUN 2003–2006 PSG+PCM | ± | MP2000 median | Power Pro Kun Pocket 3 |
| --- | --- | --- | --- | --- |
| PSG output while playing (dBFS) | -35.5 | 2.55 | -34.2 | -33.6 |
| PSG total, model (dB) | -14.2 | 2.83 | -12.5 | -9.4 |
| noise: level while sounding (dB) | -19.0 | 3.68 | -17.5 | -21.2 |
| noise: share of PSG power | 2% | 0.03 | 0% | 2% |
| square 1: level while sounding (dB) | -15.3 | 2.65 | -14.6 | -13.3 |
| square 1: share of PSG power | 44% | 0.24 | 23% | 36% |
| square 2: level while sounding (dB) | -16.4 | 1.76 | -15.1 | -13.0 |
| square 2: share of PSG power | 27% | 0.19 | 23% | 36% |
| wave: level while sounding (dB) | -17.1 | 3.72 | -12.0 | -14.6 |
| wave: share of PSG power | 22% | 0.22 | 29% | 25% |

### Shared PCM recordings

Closest: Kappa no Kai-kata - Kaatan Daibouken! 0.24, Summon Night - Craft Sword Monogatari - Hajimari no Ishi 0.54, Dragon Quest Monsters - Caravan Heart 0.54, Final Fantasy VI Advance 0.54, Mr. Driller A - Fushigi na Pacteria 0.57, Pyuu to Fuku! Jaguar - Byoo to Deru! Megane-kun 0.63, Sonic Advance 2 0.66, Momotarou Dentetsu G - Gold Deck wo Tsukure! 0.68, Tantei Gakuen Q - Meitantei wa Kimi da! 0.68, Slime Mori Mori Dragon Quest - Shougeki no Shippo-dan 0.69.

| measure | GUN 2003–2006 PSG+PCM | ± | MP2000 median | Power Pro Kun Pocket 3 |
| --- | --- | --- | --- | --- |
| distinct recordings heard (log2) | 82.5 | 0.69 | 23.0 | 29.0 |
| recordings shared with the same developer's other games | 28% | 0.19 | 0% | 38% |

### PCM loop patterns

Closest: Silk to Cotton 0.48, Black Black 0.49, One Piece - Nanatsu Shima no Daihihou 0.50, Sonic Advance 2 0.53, SD Gundam Force 0.53, Wagamama Fairy Mirumo de Pon! - Ougon Maracas no Densetsu 0.53, Battle B-Daman [B-Densetsu! Battle B-Daman - Moero! B-Damashii!!] 0.54, Mega Man Battle Network 4 - Red Sun [Rockman EXE 4 Tournament - Red Sun] 0.55, Zettai Zetsumei Dangerous Jiisan - Naki no 1-kai - Zettaifukujuu Violence Kouchou - Wagahai ga 1-ban Erainjai!! 0.57, Sentouin Yamada Hajime 0.58.

| measure | GUN 2003–2006 PSG+PCM | ± | MP2000 median | Power Pro Kun Pocket 3 |
| --- | --- | --- | --- | --- |
| all notes on a looping sample | 44% | 0.20 | 62% | 64% |
| drum samples: notes on a looping sample | 0% | 0.00 | 0% | 0% |
| drum samples: sample length (log2 ms) | 244 ms | 0.58 | 184 ms | 201 ms |
| melodic samples: notes on a looping sample | 59% | 0.24 | 87% | 87% |
| melodic samples: sample length (log2 ms) | 652 ms | 0.43 | 472 ms | 628 ms |
| melodic: loop length (log2 ms) | 254 ms | 1.36 | 171 ms | 109 ms |
| melodic: loop start (of sample) | 60% | 0.19 | 60% | 88% |
| melodic: loops under 50 ms | 11% | 0.19 | 7% | 24% |

### PCM ADSR

Closest: Goemon New Age Shutsudou! 0.20, Konjiki no Gashbell!! - Makai no Bookmark 0.21, Gyakuten Saiban 0.22, Ultimate Muscle - The Kinnikuman Legacy - The Path of the Superhero [Kinnikuman Nisei - Seigi Choujin he no Michi] 0.23, Futari wa Pretty Cure - Arienaai! Yume no Sono wa Daimeikyuu 0.23, Formation Soccer 2002 0.24, Minna no Soft Series - Minna no Shougi 0.25, Kinniku Banzuke - Kongou-kun no Daibouken! 0.25, Pinobee - Wings of Adventure [Pinobee no Daibouken - Quest of Heart] 0.25, Wild, The 0.26.

| measure | GUN 2003–2006 PSG+PCM | ± | MP2000 median | Power Pro Kun Pocket 3 |
| --- | --- | --- | --- | --- |
| drum samples: attack (frames) | 0.00 | 0.00 | 0.00 | 0.14 |
| drum samples: decay (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| drum samples: envelope type | flat 100% | 0.00 | – | flat 100% |
| drum samples: note length (log2 frames) | 8 | 0.40 | 8 | 12 |
| drum samples: release (frames) | 0.00 | 0.00 | 0.00 | 0.41 |
| drum samples: sustain (of peak) | 100% | 0.00 | 100% | 100% |
| melodic samples: attack (frames) | 0.52 | 0.84 | 0.00 | 0.87 |
| melodic samples: decay (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| melodic samples: envelope type | flat 97% | 0.02 | – | flat 100% |
| melodic samples: note length (log2 frames) | 11 | 0.32 | 14 | 15 |
| melodic samples: release (frames) | 0.73 | 0.82 | 4.82 | 4.50 |
| melodic samples: sustain (of peak) | 100% | 0.00 | 100% | 100% |

### PCM channel use

Closest: Wanko de Kururin! Wancle 0.19, Bomberman Max 2 - Red Advance [Bomberman Max 2 - Max Version] 0.20, Dogz - Fashion [Oshare Wanko] 0.22, Sonic Advance 3 0.24, Angel Collection - Mezase! Gakuen no Fashion Leader 0.30, Sonic Advance 0.32, Azumanga Daioh Advance 0.33, Steel Empire [Koutetsu Teikoku from HOT-B] 0.37, Mega Man Battle Network 4 - Red Sun [Rockman EXE 4 Tournament - Red Sun] 0.42, Tekken Advance 0.43.

| measure | GUN 2003–2006 PSG+PCM | ± | MP2000 median | Power Pro Kun Pocket 3 |
| --- | --- | --- | --- | --- |
| PCM notes that are drums | 22% | 0.09 | 22% | 25% |
| PCM voices sounding at once | 3.19 | 0.52 | 3.61 | 2.78 |
| drum samples: notes per second (log2 1+n) | 2.8 | 0.52 | 3.2 | 2.6 |
| melodic samples: notes per second (log2 1+n) | 9.1 | 0.29 | 8.8 | 7.7 |
| time with 2+ PCM voices | 92% | 0.07 | 95% | 100% |
| time with 3+ PCM voices | 76% | 0.13 | 83% | 79% |
| time with any PCM | 99% | 0.02 | 100% | 100% |

### PCM loudness

Closest: Cinnamon Game Series 2 - Yume no Daibouken 0.12, Densetsu no Starfy 0.16, Dan Doh!! Xi 0.18, Reign of Fire 0.21, Ninja Five-O [Ninja Cop] 0.21, Teenage Mutant Ninja Turtles 0.22, Slime Mori Mori Dragon Quest - Shougeki no Shippo-dan 0.22, Mario Kart - Super Circuit [Mario Kart Advance] 0.22, Pawa Poke Dash 0.29, Atelier Marie, Elie & Anis - Soyokaze kara no Dengon 0.29.

| measure | GUN 2003–2006 PSG+PCM | ± | MP2000 median | Power Pro Kun Pocket 3 |
| --- | --- | --- | --- | --- |
| PCM loudness range (dB) | 7.9 | 1.47 | 8.3 | 8.1 |
| PCM output overall (dBFS) | -27.0 | 1.50 | -28.9 | -25.6 |
| PCM output while playing (dBFS) | -27.0 | 1.51 | -28.8 | -25.6 |
| PCM peak (dBFS) | -11.9 | 1.48 | -13.2 | -11.5 |
| PSG minus PCM level (dB) | -8.2 | 4.01 | -4.8 | -9.1 |

### PCM sample rate

Closest: Mother 3 0.35, Mother 3 (HQ Sound Mixing Hack) 0.47, Uchuu Daisakusen Chocovader - Uchuu kara no Shinryakusha 0.50, No No No Puzzle Chailien 0.51, Summon Night - Swordcraft Story [Summon Night - Craft Sword Monogatari] 0.51, J-League Pocket 2 0.51, Tactics Ogre - The Knight of Lodis [Tactics Ogre Gaiden - The Knight of Lodis] 0.53, J-League Pocket 0.55, Ultimate Muscle - The Kinnikuman Legacy - The Path of the Superhero [Kinnikuman Nisei - Seigi Choujin he no Michi] 0.55, Game & Watch Gallery 4 [Game & Watch Gallery Advance] 0.55.

| measure | GUN 2003–2006 PSG+PCM | ± | MP2000 median | Power Pro Kun Pocket 3 |
| --- | --- | --- | --- | --- |
| all notes: sample rate (octaves) | 14.6 kHz | 0.25 | 13.4 kHz | 13.4 kHz |
| all notes: spread of sample rates (IQR, octaves) | 0.07 | 0.15 | 0.42 | 0.00 |
| distinct recordings at 16 kHz or more | 42% | 0.32 | 17% | 0% |
| distinct recordings: median sample rate (octaves) | 14.7 kHz | 0.24 | 13.4 kHz | 13.4 kHz |
| drum samples: playback rate (octaves) | 15.9 kHz | 0.12 | 15.8 kHz | 16.9 kHz |
| drum samples: sample rate (octaves) | 15.1 kHz | 0.22 | 15.8 kHz | 13.4 kHz |
| drum samples: spread of sample rates (IQR, octaves) | 0.02 | 0.05 | 0.00 | 0.00 |
| melodic samples: playback rate (octaves) | 15.8 kHz | 0.19 | 15.7 kHz | 15.0 kHz |
| melodic samples: sample rate (octaves) | 14.5 kHz | 0.25 | 12.6 kHz | 13.4 kHz |
| melodic samples: spread of sample rates (IQR, octaves) | 0.09 | 0.14 | 0.29 | 0.00 |

## GUN 2003–2006 PSG+PCM: how the PCM channels are used

A software mixer in IWRAM mixes the voices into a RAM buffer that DMA streams to the FIFOs; each mixer channel record holds the read position in ROM, the bytes left, the resampling step and a volume byte; PCM ADSR is read from that volume byte frame by frame. Game averages: 3.19 PCM voices sounding at once (95th percentile 4.5, most 5.0); 6.8 mixer channels used per song; PCM sounding 99% of the time, two or more voices 92%, three or more 76%.

| notes on | notes/s | drum notes | notes on looping samples | sample rate | playback rate | time busy |
| --- | --- | --- | --- | --- | --- | --- |
| melodic samples | 9.3 | 0% | 59% | 14.7 kHz | 15.9 kHz | 277% |
| drum samples | 3.1 | 100% | 0% | 15.3 kHz | 15.9 kHz | 49% |
| all notes | 12.3 | 22% | 44% | 14.8 kHz | 15.9 kHz | 320% |

PSG roles per GUN 2003–2006 PSG+PCM game (most common role of each channel over its songs):

| game | square 1 | square 2 | wave | noise |
| --- | --- | --- | --- | --- |
| Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki | mid (14/19) | mid (13/19) | off (7/19) | off (19/19) |
| Gegege no Kitarou - Kikiippatsu! Youkai Rettou | mid (17/26) | mid (19/26) | high (8/26) | off (26/26) |
| Hunter X Hunter - Minna Tomodachi Daisakusen!! | high (36/60) | high (40/60) | off (59/60) | perc (56/60) |
| Minna no Ouji-sama | bass (5/10) | high (6/10) | off (5/10) | off (7/10) |
| Shaman King - Master of Spirits | mid (23/25) | mid (21/25) | bass (23/25) | off (25/25) |
| Shaman King - Master of Spirits 2 | mid (11/14) | bass (11/14) | mid (8/14) | off (14/14) |
| Tennis no Ouji-sama - Aim at the Victory! | high (11/19) | off (19/19) | high (9/19) | perc (15/19) |
| Tennis no Ouji-sama 2003 - Passion Red | bass (10/17) | off (17/17) | high (11/17) | perc (16/17) |
| Tennis no Ouji-sama 2004 - Glorious Gold | high (13/20) | mid (12/20) | bass (11/20) | perc (20/20) |
| Yu-Gi-Oh! 7 Trials to Glory - World Championship Tournament 2005 [Yu-Gi-Oh! Duel Monsters International 2] | bass (2/5) | bass (4/5) | mid (3/5) | off (5/5) |
| Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] | mid (15/32) | mid (19/32) | off (17/32) | off (22/32) |
| Yu-Gi-Oh! Ultimate Masters - World Championship 2006 [Yu-Gi-Oh! Duel Monsters Expert 2006] | mid (9/19) | mid (10/19) | bass (16/19) | perc (17/19) |

## Shared PCM recordings

Across the GUN 2003–2006 PSG+PCM games, **900** distinct recordings were heard. **136** of them occur in two or more games (the most widely used one in 5 games). Identical sample data, or the same length within 0.5% with matching envelope and spectrum, counts as the same recording.

| GUN 2003–2006 PSG+PCM game | recordings heard | shared with other GUN 2003–2006 PSG+PCM games | share |
| --- | --- | --- | --- |
| Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki | 128 | 56 | 44% |
| Gegege no Kitarou - Kikiippatsu! Youkai Rettou | 135 | 3 | 2% |
| Hunter X Hunter - Minna Tomodachi Daisakusen!! | 45 | 0 | 0% |
| Minna no Ouji-sama | 72 | 15 | 21% |
| Shaman King - Master of Spirits | 113 | 57 | 50% |
| Shaman King - Master of Spirits 2 | 99 | 67 | 68% |
| Tennis no Ouji-sama - Aim at the Victory! | 37 | 6 | 16% |
| Tennis no Ouji-sama 2003 - Passion Red | 41 | 9 | 22% |
| Tennis no Ouji-sama 2004 - Glorious Gold | 72 | 19 | 26% |
| Yu-Gi-Oh! 7 Trials to Glory - World Championship Tournament 2005 [Yu-Gi-Oh! Duel Monsters International 2] | 72 | 16 | 22% |
| Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] | 118 | 52 | 44% |
| Yu-Gi-Oh! Ultimate Masters - World Championship 2006 [Yu-Gi-Oh! Duel Monsters Expert 2006] | 170 | 38 | 22% |

Most shared pairs: Shaman King - Master of Spirits + Shaman King - Master of Spirits 2 (51); Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki + Yu-Gi-Oh! Ultimate Masters - World Championship 2006 [Yu-Gi-Oh! Duel Monsters Expert 2006] (36); Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki + Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] (28); Shaman King - Master of Spirits + Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] (22); Shaman King - Master of Spirits 2 + Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] (21); Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki + Shaman King - Master of Spirits (20); Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki + Shaman King - Master of Spirits 2 (18); Tennis no Ouji-sama 2004 - Glorious Gold + Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] (18); Shaman King - Master of Spirits 2 + Yu-Gi-Oh! 7 Trials to Glory - World Championship Tournament 2005 [Yu-Gi-Oh! Duel Monsters International 2] (14); Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] + Yu-Gi-Oh! Ultimate Masters - World Championship 2006 [Yu-Gi-Oh! Duel Monsters Expert 2006] (14); Shaman King - Master of Spirits + Yu-Gi-Oh! Ultimate Masters - World Championship 2006 [Yu-Gi-Oh! Duel Monsters Expert 2006] (13); Shaman King - Master of Spirits 2 + Yu-Gi-Oh! Ultimate Masters - World Championship 2006 [Yu-Gi-Oh! Duel Monsters Expert 2006] (13); Minna no Ouji-sama + Tennis no Ouji-sama 2003 - Passion Red (7); Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki + Tennis no Ouji-sama 2004 - Glorious Gold (5); Minna no Ouji-sama + Tennis no Ouji-sama - Aim at the Victory! (4).

For an MP2000 game the same measure is the share of its recordings that also occur in other games by the same developer. MP2000 games with recordings identical to ones in GUN 2003–2006 PSG+PCM games: none.

## Method

* **Per song:** PSG notes start when a channel starts sounding, its level jumps up (re-trigger) or its pitch moves by ¾ semitone or more. ADSR is read from the per-frame envelope level of each note: attack = frames to 95% of the peak; sustain = the longest flat stretch after the peak; decay = frames from peak to that stretch; release = frames after it (MP2000 PCM: frames after the key-off flag). Role: noise = percussion; tone channels by median pitch (bass below E3, mid to G4, high above).
* **Wave channel:** the 32 (or 64) nibbles playing each frame, reduced to one period (a buffer holding the waveform twice counts once, an octave up), rotated so the fundamental starts at a rising zero, unit RMS, averaged over every frame it sounds.
* **Loudness:** PSG per channel from the hardware state (envelope level × NR50 master × PSG ratio, wave scaled by its waveform RMS) as dB of one full-scale square; PSG and PCM output levels in dBFS from the two separate renders (DirectSound only, PSG only), "while playing" = 100 ms blocks above −60 dBFS.
* **PCM samples:** MP2000 from each DirectSound channel's WaveData (loop flag, loop start, size, rate = freq/1024, i.e. the rate at key 60); GUN from the mixer's channel records in IWRAM (read position, bytes left, step, volume; found per game) and the sample header before the data ([u32 step at the sample's own pitch][u32 length][u32 loop offset or -1]; the 2001 build with 12-byte channels uses [start][params][end] instrument entries and no loop flag, so a loop is read from the channel going back to an earlier position after running out of sample). GUN headers hold a mixer step, not a rate in Hz, so a GUN sample's own rate is the rate it plays at when the step equals that value. Drum = not looping and no clear period (autocorrelation peak after the first zero crossing below 0.5). Sample rate = the sample's own rate; playback rate = what it actually played at.
* **Per game:** median over its songs. **GUN 2003–2006 PSG+PCM profile:** mean over the GUN 2003–2006 PSG+PCM games; spread = their standard deviation.
* **Distance:** per measure |game − GUN 2003–2006 PSG+PCM| ÷ max(a fixed "clearly different" step, the GUN 2003–2006 PSG+PCM spread), capped at 5. A measure GUN 2003–2006 PSG+PCM has and the game lacks (a PSG channel it never uses) counts 5. Category = RMS of its measures; overall = mean of the 11 categories. Steps: 0.1–0.15 for shares of time/notes, ¼ octave for rates, ½ octave for pitch, 1–2 frames for envelope times, 0.12 for sustain levels, 3 dB for levels.
* GUN mixes in software like MP2000 (a RAM buffer DMA'd to the FIFOs), so its hardware handling is directly comparable.
* Nothing here contains ROM data, samples or audio; the scripts read GSF sets you supply.
