# Which MP2000 game is closest to Konami's GUN GBA sound driver, 2003–2006 family (KCE Japan)?

**J-League Pocket** (2001, KCE Osaka, Major A) is the closest of 764 MP2000 games, overall distance **0.95**. Next: Tekken Advance (2001) 0.96; Momotarou Dentetsu G - Gold Deck wo Tsukure! (2005) 0.99; Slime Mori Mori Dragon Quest - Shougeki no Shippo-dan (2003) 1.03; Lufia - The Ruins of Lore [Chinmoku no Iseki - Estpolis Gaiden] (2002) 1.03.

Distances are in units of "clearly different" (see *Method*): 0 is identical to the GUN 2003–2006 average, 1 is one clear step away, 5 is the cap. For reference, the GUN 2003–2006 games themselves sit at 0.57–2.46 from their own average.

Closest game per category:

| category | closest MP2000 game | distance | runner-up |
| --- | --- | --- | --- |
| Hardware handling | Batman - Vengeance (2001) | 0.43 | Star Wars Trilogy - Apprentice of the Force 0.43 |
| PSG channel use | Klonoa 2 - Dream Champ Tournament [Kaze no Klonoa G2 - Dream Champ Tournament] (2002) | 0.64 | Boktai 2 - Solar Boy Django [Zoku Bokura no Taiyou - Taiyou Shounen Django] 0.64 |
| PSG ADSR per channel | Croket! 4 - Bank no Mori no Mamorigami (2004) | 0.78 | Hot Wheels - World Race 0.81 |
| Wave-channel shape | Boulder Dash EX (2002) | 0.94 | Jurassic Park III - Park Builder [Jurassic Park III - Kyouryuu ni Ai ni Ikou!] 0.97 |
| PSG loudness | Kawa no Nushi Tsuri 5 - Fushigi no Mori kara (2002) | 0.27 | SD Gundam Force 0.32 |
| PCM recordings shared between games | Zone of the Enders - The Fist of Mars [Z.O.E 2173 - Testament] (2001) | 0.24 | Kappa no Kai-kata - Kaatan Daibouken! 0.26 |
| PCM loop patterns | Nakayoshi Youchien - Sukoyaka Enji Ikusei Game (2002) | 0.34 | Majokko Cream-chan no Gokko Series 2 - Kisekae Angel Charisma Tennin Ikusei Game 0.36 |
| PCM ADSR | Zoids Saga - Fuzors (2004) | 0.18 | Minna no Soft Series - Minna no Shougi 0.24 |
| PCM channel use | Licca-chan no Oshare Nikki (2004) | 0.17 | Aka-chan Doubutsuen 0.21 |
| PCM loudness | Cinnamon Game Series 2 - Yume no Daibouken (2004) | 0.07 | Final Fantasy IV Advance 0.11 |
| PCM sample rate | J.League Winning Eleven Advance 2002 (2002) | 0.43 | Meet the Robinsons 0.45 |

## Data

* **GUN 2003–2006 driver:** 15 games, 422 songs. Each game counts once in the average, whatever its number of songs: Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki, Gegege no Kitarou - Kikiippatsu! Youkai Rettou, Hunter X Hunter - Minna Tomodachi Daisakusen!!, Mermaid Melody - Pichi Pichi Pitch, Mermaid Melody - Pichi Pichi Pitch - Pichi Pichitto Live Start!, Minna no Ouji-sama, Shaman King - Master of Spirits, Shaman King - Master of Spirits 2, Tennis no Ouji-sama - Aim at the Victory!, Tennis no Ouji-sama 2003 - Passion Red, Tennis no Ouji-sama 2004 - Glorious Gold, Yu-Gi-Oh! 7 Trials to Glory - World Championship Tournament 2005 [Yu-Gi-Oh! Duel Monsters International 2], Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King], Yu-Gi-Oh! Ultimate Masters - World Championship 2006 [Yu-Gi-Oh! Duel Monsters Expert 2006], Yu-Gi-Oh! World Championship Tournament 2004 [Yu-Gi-Oh! Duel Monsters Expert 3].
* **MP2000:** 764 games, 8111 songs (up to 12 BGM tracks per game, spread over its track list; tracks of 25 s or more; the first 120 s of each).
* Every song was played on the mGBA core (`tools/gsf2wav`) twice: DirectSound only with a per-frame log (`--deep`: sound registers, PSG state, DMA source addresses, FIFO levels, MP2000 SoundInfo and all channel structs), then PSG only, plus a third run logging the GUN mixer's channel records every frame (`--probe`). Everything below is measured from those runs.

The GUN driver is split in two families by its code: the Thumb code each game executes while two songs play (execute-only coverage), with address-only operands masked, compared in 6-instruction windows. Anchors: Captain Tsubasa and the two Rave games (old), Animal Yokochou, Minna no Ouji-sama and the two Mermaid Melody games (new). This family: Tennis no Ouji-sama Aim at the Victory (December 2002, already on the new code), Tennis no Ouji-sama 2003 and 2004, Hunter X Hunter, both Mermaid Melody games, Minna no Ouji-sama, Gegege no Kitarou, Yu-Gi-Oh! WCT 2004, 7 Trials to Glory, GX Duel Academy and Ultimate Masters 2006, Shaman King 1 and 2, and Animal Yokochou: Doki Doki Kyuushutsu Daisakusen! no Maki (ripped here from the ROM, see gun/README.md; it has no JoshW set). They share 26–48 % of windows with the new anchors and 10–19 % with the old.

## Overall ranking (top 40)

| # | game | year | developer | songs | overall | Hardware handling | PSG channel use | PSG ADSR | Wave-channel shape | PSG loudness | Shared PCM recordings | PCM loop patterns | PCM ADSR | PCM channel use | PCM loudness | PCM sample rate | recordings shared with GUN 2003–2006 games |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | J-League Pocket | 2001 | KCE Osaka, Major A | 12 | **0.95** | 0.82 | 1.21 | 1.16 | 2.02 | 1.33 | 1.11 | 0.71 | 0.48 | 0.77 | 0.34 | 0.56 | 0 |
| 2 | Tekken Advance | 2001 | Eighting | 10 | **0.96** | 1.22 | 0.73 | 1.15 | 1.44 | 1.31 | 1.43 | 1.08 | 0.34 | 0.43 | 0.57 | 0.81 | 0 |
| 3 | Momotarou Dentetsu G - Gold Deck wo Tsukure! | 2005 | Hudson | 12 | **0.99** | 1.33 | 0.67 | 1.06 | 1.92 | 0.62 | 0.78 | 1.22 | 0.49 | 0.52 | 0.29 | 1.99 | 0 |
| 4 | Slime Mori Mori Dragon Quest - Shougeki no Shippo-dan | 2003 | Tose | 12 | **1.03** | 0.47 | 1.29 | 1.35 | 1.61 | 1.72 | 0.80 | 0.87 | 1.13 | 1.14 | 0.27 | 0.67 | 0 |
| 5 | Lufia - The Ruins of Lore [Chinmoku no Iseki - Estpolis Gaiden] | 2002 | Atelier Double | 12 | **1.03** | 0.44 | 0.70 | 0.99 | 1.49 | 1.00 | 1.97 | 1.14 | 1.25 | 0.66 | 0.42 | 1.32 | 0 |
| 6 | Power Pro Kun Pocket 3 | 2001 | Konami | 12 | **1.04** | 1.25 | 1.51 | 1.41 | 1.26 | 0.85 | 1.73 | 1.08 | 0.80 | 0.53 | 0.21 | 0.77 | 0 |
| 7 | J-League Pocket 2 | 2002 | KCE Osaka, Major A | 12 | **1.05** | 1.17 | 1.27 | 1.40 | 1.72 | 1.39 | 0.99 | 0.74 | 0.90 | 0.70 | 0.77 | 0.53 | 0 |
| 8 | Mermaid Melody - Pichi Pichi Pitch - Pichi Pichi Party | 2003 | KCE Japan, Atelier Double | 12 | **1.10** | 0.80 | 1.09 | 1.00 | 1.54 | 0.88 | 2.01 | 1.28 | 1.52 | 0.33 | 0.61 | 1.00 | 0 |
| 9 | Croket! 3 - Granyuu Oukoku no Nazo | 2003 | Will, KCE Studios | 12 | **1.13** | 0.83 | 1.05 | 1.26 | 1.56 | 0.77 | 1.40 | 1.34 | 0.71 | 1.26 | 0.50 | 1.69 | 0 |
| 10 | Youkaidou | 2002 | Fuuki | 12 | **1.13** | 1.27 | 0.82 | 1.25 | 1.41 | 0.37 | 1.73 | 0.92 | 0.99 | 1.24 | 0.40 | 2.04 | 0 |
| 11 | Yggdra Union - We'll Never Fight Alone [Yggdra Union] | 2006 | Sting | 12 | **1.14** | 1.41 | 1.02 | 1.33 | 1.46 | 0.70 | 0.82 | 1.19 | 0.46 | 1.15 | 0.59 | 2.35 | 0 |
| 12 | Croket! 2 - Yami no Bank to Banqueen | 2003 | KCE Studios | 12 | **1.14** | 0.80 | 0.85 | 1.05 | 1.63 | 0.73 | 1.10 | 1.77 | 0.88 | 0.68 | 0.79 | 2.19 | 0 |
| 13 | Mario Kart - Super Circuit [Mario Kart Advance] | 2001 | Intelligent Systems | 12 | **1.14** | 1.57 | 0.65 | 1.08 | 1.47 | 0.47 | 1.30 | 1.27 | 0.59 | 0.97 | 0.28 | 2.84 | 0 |
| 14 | Densetsu no Starfy 2 | 2003 | Tose | 12 | **1.15** | 0.63 | 1.23 | 1.40 | 1.70 | 1.05 | 1.45 | 1.39 | 0.38 | 0.39 | 0.93 | 2.06 | 0 |
| 15 | Tantei Gakuen Q - Meitantei wa Kimi da! | 2003 | KCE Japan, Intense | 12 | **1.15** | 1.32 | 1.29 | 1.02 | 1.65 | 1.61 | 0.36 | 0.74 | 0.54 | 0.88 | 0.68 | 2.58 | 0 |
| 16 | Pawa Poke Dash | 2006 | Konami | 12 | **1.16** | 1.16 | 1.75 | 1.41 | 1.02 | 1.11 | 2.83 | 1.10 | 0.59 | 0.68 | 0.22 | 0.85 | 0 |
| 17 | Croket! 4 - Bank no Mori no Mamorigami | 2004 | KCE Studios | 12 | **1.17** | 0.86 | 0.96 | 0.78 | 1.51 | 0.80 | 0.98 | 1.27 | 1.86 | 1.08 | 0.71 | 2.00 | 0 |
| 18 | Power Pro Kun Pocket 7 | 2004 | Konami | 12 | **1.18** | 1.16 | 1.66 | 1.41 | 1.34 | 0.88 | 2.64 | 1.13 | 0.69 | 0.78 | 0.39 | 0.85 | 0 |
| 19 | Power Pro Kun Pocket 5 | 2003 | Konami | 12 | **1.19** | 1.24 | 1.60 | 1.11 | 1.86 | 0.77 | 1.80 | 1.26 | 0.77 | 0.62 | 0.67 | 1.36 | 0 |
| 20 | Summon Night - Craft Sword Monogatari - Hajimari no Ishi | 2005 | Flight-Plan | 12 | **1.19** | 1.07 | 1.38 | 1.16 | 1.38 | 1.75 | 0.34 | 1.01 | 0.97 | 1.03 | 1.34 | 1.67 | 0 |
| 21 | Tantei Gakuen Q - Kyuukyoku Trick ni Idome! | 2004 | KCE Japan, Intense | 12 | **1.19** | 1.32 | 1.39 | 1.06 | 2.31 | 1.51 | 0.74 | 0.78 | 0.53 | 0.57 | 0.71 | 2.22 | 0 |
| 22 | Sonic Advance 3 | 2004 | Dimps | 12 | **1.19** | 1.29 | 1.25 | 1.49 | 2.04 | 1.77 | 1.22 | 0.77 | 0.32 | 0.28 | 0.93 | 1.76 | 0 |
| 23 | Reign of Fire | 2002 | Crawfish | 12 | **1.20** | 1.08 | 1.08 | 1.18 | 1.55 | 0.92 | 1.88 | 1.11 | 0.91 | 1.99 | 0.28 | 1.25 | 0 |
| 24 | Bomberman Max 2 - Red Advance [Bomberman Max 2 - Max Version] | 2002 | Hudson | 12 | **1.21** | 0.88 | 1.29 | 1.52 | 1.41 | 0.94 | 2.48 | 0.94 | 0.84 | 0.30 | 0.50 | 2.14 | 0 |
| 25 | Pokemon Emerald [Pocket Monsters Emerald] | 2004 | Game Freak | 12 | **1.21** | 1.30 | 1.09 | 1.31 | 1.31 | 0.42 | 1.94 | 1.22 | 1.54 | 1.06 | 1.09 | 1.04 | 0 |
| 26 | Shining Force - Resurrection of the Dark Dragon [Shining Force - Kuroki Ryuu no Fukkatsu] | 2004 | Amusement Vision, Climax | 12 | **1.21** | 1.32 | 1.32 | 1.58 | 1.54 | 1.14 | 1.63 | 1.13 | 0.55 | 0.59 | 0.65 | 1.88 | 0 |
| 27 | Sengoku Kakumei Gaiden | 2003 | KCE Studios | 12 | **1.22** | 0.47 | 1.16 | 0.97 | 1.73 | 1.00 | 1.91 | 1.91 | 0.86 | 0.84 | 0.82 | 1.75 | 0 |
| 28 | Power Pro Kun Pocket 6 | 2003 | Konami | 12 | **1.22** | 1.16 | 1.74 | 1.41 | 1.49 | 0.95 | 2.72 | 1.30 | 0.61 | 0.58 | 0.55 | 0.93 | 0 |
| 29 | Densetsu no Starfy | 2002 | Tose | 12 | **1.22** | 0.88 | 1.42 | 1.33 | 1.70 | 1.03 | 1.44 | 2.26 | 0.75 | 0.70 | 0.27 | 1.68 | 0 |
| 30 | Eyeshield 21 - Devilbats Devildays | 2006 | Eighting | 12 | **1.24** | 0.79 | 0.75 | 2.55 | 1.46 | 0.90 | 1.09 | 0.78 | 1.17 | 1.23 | 0.40 | 2.48 | 0 |
| 31 | Ed, Edd n Eddy - Jawbreakers! | 2002 | Climax Group | 10 | **1.24** | 0.95 | 0.77 | 1.05 | 1.55 | 1.46 | 2.48 | 1.01 | 1.34 | 0.68 | 0.51 | 1.87 | 0 |
| 32 | Power Pro Kun Pocket 1&2 | 2004 | Konami | 12 | **1.24** | 1.16 | 1.58 | 1.77 | 1.56 | 0.87 | 2.78 | 1.30 | 0.75 | 0.57 | 0.39 | 0.92 | 0 |
| 33 | Sonic Advance 2 | 2002 | Sonic Team, Dimps | 12 | **1.25** | 1.36 | 1.25 | 1.57 | 2.06 | 2.25 | 0.60 | 0.60 | 0.46 | 0.78 | 1.05 | 1.78 | 0 |
| 34 | Sonic Advance | 2001 | Sonic Team, Dimps | 12 | **1.27** | 1.70 | 1.17 | 1.74 | 1.66 | 2.06 | 1.20 | 0.72 | 0.63 | 0.41 | 0.95 | 1.72 | 0 |
| 35 | Mario Party Advance | 2005 | Hudson | 12 | **1.27** | 0.89 | 0.98 | 1.61 | 1.50 | 0.66 | 1.37 | 2.01 | 0.74 | 0.74 | 1.19 | 2.30 | 0 |
| 36 | Summon Night - Swordcraft Story 2 [Summon Night - Craft Sword Monogatari 2] | 2004 | Flight-Plan | 12 | **1.27** | 1.07 | 1.18 | 1.15 | 1.43 | 1.44 | 0.92 | 1.47 | 1.56 | 0.48 | 0.98 | 2.33 | 0 |
| 37 | Guru Logi Champ | 2001 | Champ Team | 11 | **1.28** | 1.17 | 0.88 | 1.65 | 1.55 | 1.09 | 1.29 | 2.58 | 1.19 | 0.45 | 0.83 | 1.38 | 0 |
| 38 | Granbo | 2001 | Capcom | 12 | **1.29** | 1.01 | 1.34 | 1.50 | 1.55 | 0.84 | 1.94 | 0.83 | 0.99 | 1.02 | 1.15 | 1.97 | 0 |
| 39 | Pia Carrot he Youkoso!! 3.3 | 2004 | F&C | 12 | **1.29** | 0.85 | 1.33 | 1.03 | 1.70 | 0.78 | 2.09 | 1.23 | 1.57 | 1.19 | 0.98 | 1.41 | 0 |
| 40 | W.I.T.C.H. | 2005 | Climax | 12 | **1.29** | 1.58 | 1.00 | 1.32 | 1.03 | 1.55 | 1.87 | 1.36 | 1.16 | 0.87 | 0.77 | 1.68 | 0 |

The full list is in `ranking.csv`.

## The GUN 2003–2006 games against their own average

Each GUN 2003–2006 game against the GUN 2003–2006 average it is part of: how far the driver's own games spread, category by category.

| game | overall | Hardware handling | PSG channel use | PSG ADSR | Wave-channel shape | PSG loudness | Shared PCM recordings | PCM loop patterns | PCM ADSR | PCM channel use | PCM loudness | PCM sample rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Yu-Gi-Oh! Ultimate Masters - World Championship 2006 [Yu-Gi-Oh! Duel Monsters Expert 2006] | 0.57 | 0.47 | 0.86 | 0.23 | 0.30 | 1.04 | 0.75 | 0.40 | 0.28 | 0.84 | 0.77 | 0.32 |
| Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] | 0.57 | 0.25 | 0.66 | 0.31 | 0.76 | 0.68 | 0.68 | 1.25 | 0.47 | 0.57 | 0.43 | 0.21 |
| Minna no Ouji-sama | 0.73 | 0.35 | 0.89 | 0.58 | 2.79 | 0.98 | 0.37 | 0.27 | 0.29 | 0.43 | 0.44 | 0.59 |
| Hunter X Hunter - Minna Tomodachi Daisakusen!! | 0.74 | 0.34 | 1.14 | 0.18 | 0.91 | 0.73 | 1.59 | 1.02 | 0.33 | 0.28 | 0.26 | 1.31 |
| Tennis no Ouji-sama 2004 - Glorious Gold | 0.86 | 0.59 | 1.28 | 0.24 | 0.32 | 0.98 | 0.48 | 1.84 | 0.23 | 0.69 | 1.50 | 1.25 |
| Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki | 0.86 | 0.25 | 2.02 | 2.50 | 0.51 | 1.64 | 0.66 | 0.57 | 0.22 | 0.59 | 0.24 | 0.25 |
| Yu-Gi-Oh! 7 Trials to Glory - World Championship Tournament 2005 [Yu-Gi-Oh! Duel Monsters International 2] | 1.04 | 0.43 | 2.13 | 2.56 | 1.44 | 1.78 | 0.53 | 0.71 | 0.16 | 0.40 | 0.35 | 1.00 |
| Shaman King - Master of Spirits 2 | 1.06 | 0.44 | 2.09 | 2.57 | 0.54 | 1.71 | 1.64 | 1.01 | 0.42 | 0.70 | 0.33 | 0.25 |
| Shaman King - Master of Spirits | 1.08 | 0.24 | 2.30 | 2.52 | 0.73 | 1.86 | 0.84 | 0.95 | 0.76 | 0.92 | 0.51 | 0.21 |
| Tennis no Ouji-sama - Aim at the Victory! | 1.09 | 0.27 | 2.07 | 2.53 | 0.74 | 1.86 | 1.47 | 0.67 | 0.43 | 1.11 | 0.35 | 0.50 |
| Gegege no Kitarou - Kikiippatsu! Youkai Rettou | 1.11 | 0.25 | 2.09 | 2.51 | 1.64 | 1.71 | 1.11 | 0.50 | 0.42 | 0.58 | 0.57 | 0.78 |
| Tennis no Ouji-sama 2003 - Passion Red | 1.32 | 0.48 | 2.17 | 2.53 | 1.12 | 1.96 | 1.27 | 1.08 | 0.48 | 1.20 | 0.94 | 1.28 |
| Yu-Gi-Oh! World Championship Tournament 2004 [Yu-Gi-Oh! Duel Monsters Expert 3] | 1.62 | 0.36 | 2.69 | 3.56 | 5.00 | 2.41 | 0.53 | 0.50 | 0.64 | 0.84 | 0.60 | 0.66 |
| Mermaid Melody - Pichi Pichi Pitch | 2.40 | 1.58 | 3.97 | 5.00 | 5.00 | 5.00 | 0.32 | 0.85 | 0.23 | 1.00 | 2.40 | 1.10 |
| Mermaid Melody - Pichi Pichi Pitch - Pichi Pichitto Live Start! | 2.46 | 1.61 | 3.97 | 5.00 | 5.00 | 5.00 | 1.26 | 0.88 | 0.17 | 0.91 | 2.27 | 1.04 |

Mermaid Melody - Pichi Pichi Pitch and Mermaid Melody - Pichi Pichi Pitch - Pichi Pichitto Live Start! play no PSG notes in any measured song, so their PSG ADSR, wave-shape and PSG-loudness categories sit at the cap (5) and PSG use near it. Over the 7 other categories they are at 1.07 and 1.16, against 0.39–0.96 for the other GUN 2003–2006 games. Most of the distance comes from leaving the PSG unused; of the rest, the largest parts are Mermaid Melody - Pichi Pichi Pitch: PCM loudness 2.40, Hardware handling 1.58; Mermaid Melody - Pichi Pichi Pitch - Pichi Pichitto Live Start!: PCM loudness 2.27, Hardware handling 1.61.

## The GUN 2001–2003 games against the GUN 2003–2006 profile

The same distances, for the 13 GUN 2001–2003 games (kept out of the GUN 2003–2006 average). Median overall **1.69**, against 0.57–2.46 for the GUN 2003–2006 games themselves and 0.95 for the closest MP2000 game. Rank = where each would place among the MP2000 games.

| game | year | overall | would rank | Hardware handling | PSG channel use | PSG ADSR | Wave-channel shape | PSG loudness | Shared PCM recordings | PCM loop patterns | PCM ADSR | PCM channel use | PCM loudness | PCM sample rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Kami no Kijutsu - Illusion of the Evil Eyes | 2002 | 0.64 | 1 | 0.83 | 0.71 | 0.35 | 0.68 | 0.90 | 0.68 | 0.77 | 0.26 | 0.58 | 0.44 | 0.78 |
| Rave Master - Special Attack Force! [Groove Adventure Rave - Hikari to Yami no Daikessen 2] | 2002 | 0.87 | 1 | 0.49 | 1.15 | 0.45 | 0.71 | 0.80 | 1.81 | 1.18 | 0.56 | 1.25 | 0.46 | 0.69 |
| Hikaru no Go 2 | 2002 | 0.96 | 3 | 0.36 | 1.03 | 0.61 | 4.08 | 1.18 | 0.94 | 0.63 | 0.31 | 0.25 | 0.44 | 0.76 |
| Tennis no Ouji-sama - Genius Boys Academy | 2002 | 1.12 | 9 | 0.81 | 0.73 | 0.40 | 4.22 | 1.06 | 1.45 | 0.88 | 0.39 | 1.34 | 0.34 | 0.66 |
| Groove Adventure Rave - Hikari to Yami no Daikessen | 2002 | 1.21 | 27 | 0.81 | 1.47 | 0.78 | 1.03 | 2.21 | 1.43 | 1.29 | 0.26 | 0.80 | 1.20 | 2.05 |
| Captain Tsubasa - Eikou no Kiseki | 2002 | 1.51 | 112 | 0.81 | 2.22 | 2.96 | 0.84 | 2.79 | 1.78 | 1.13 | 0.50 | 0.62 | 0.96 | 2.05 |
| Yu-Gi-Oh! The Eternal Duelist Soul | 2002 | 1.69 | 193 | 0.99 | 2.17 | 2.55 | 0.84 | 2.58 | 3.12 | 1.21 | 0.47 | 1.40 | 1.17 | 2.05 |
| Yu-Gi-Oh! Worldwide Edition - Stairway to the Destined Duel [Yu-Gi-Oh! Duel Monsters International] | 2003 | 1.69 | 193 | 0.99 | 2.17 | 2.56 | 0.84 | 2.58 | 3.12 | 1.23 | 0.47 | 1.40 | 1.18 | 2.05 |
| Yu-Gi-Oh! Duel Monsters 5 Expert 1 | 2001 | 1.70 | 195 | 1.86 | 1.24 | 0.86 | 1.47 | 2.69 | 2.13 | 1.35 | 0.36 | 2.63 | 1.94 | 2.18 |
| Yu-Gi-Oh! Duel Monsters 6 Expert 2 | 2001 | 1.88 | 248 | 0.99 | 2.93 | 3.56 | 0.84 | 3.04 | 3.12 | 1.21 | 0.47 | 1.36 | 1.13 | 2.05 |
| GetBackers Dakkanya - Jigoku no Scaramouche | 2001 | 1.89 | 250 | 1.85 | 1.12 | 1.10 | 1.40 | 2.82 | 1.75 | 1.45 | 0.71 | 3.78 | 2.54 | 2.25 |
| Yu-Gi-Oh! Dungeon Dice Monsters | 2001 | 1.90 | 253 | 1.85 | 1.14 | 1.15 | 1.44 | 2.78 | 2.29 | 1.50 | 0.79 | 3.77 | 1.99 | 2.16 |
| Hikaru no Go | 2001 | 2.06 | 305 | 1.02 | 1.12 | 1.29 | 4.34 | 2.89 | 1.76 | 1.81 | 0.54 | 3.68 | 2.10 | 2.05 |

## GUN 2003–2006 profile against MP2000, category by category

GUN 2003–2006 = mean of the 15 games (± their spread). MP2000 = median over all MP2000 games. Last column: J-League Pocket.

### Hardware handling

Closest: Batman - Vengeance 0.43, Star Wars Trilogy - Apprentice of the Force 0.43, Lufia - The Ruins of Lore [Chinmoku no Iseki - Estpolis Gaiden] 0.44, Shin Nihon Pro Wrestling Toukon Retsuden Advance 0.44, Teenage Mutant Ninja Turtles 0.44, Driven 0.44, Turbo Turtle Adventure 0.44, Boulder Dash EX 0.44, Adventure of Tokyo Disney Sea 0.44, Kidou Tenshi Angelic Layer - Misaki to Yume no Tenshi-tachi 0.44.

| measure | GUN 2003–2006 | ± | MP2000 median | J-League Pocket |
| --- | --- | --- | --- | --- |
| DirectSound voices available (log2) | 7.1 | 0.31 | 8.0 | 6.0 |
| FIFOs at 100 % volume | 100% | 0.00 | 100% | 100% |
| FIFOs in use | 200% | 0.00 | 200% | 200% |
| FIFOs routed to both speakers | 13% | 0.34 | 0% | 0% |
| PCM from a RAM mix buffer | 33% | 0.45 | 100% | 100% |
| PCM output rate (octaves) | 20.2 kHz | 0.14 | 15.8 kHz | 15.8 kHz |
| PCM streamed by DMA straight from ROM | 0% | 0.00 | 0% | 0% |
| PSG master volume (NR50) | 100% | 0.00 | 100% | 100% |
| PSG notes using the hardware envelope | 0% | 0.00 | 33% | 0% |
| PSG/DirectSound mix ratio | 100% | 0.00 | 100% | 100% |
| SOUNDBIAS resolution setting | 1.00 | 0.00 | 1.00 | 0.00 |
| timer retunes per second (log2 1+n) | 0.0 | 0.00 | 0.0 | 0.0 |
| timers driving the FIFOs | 100% | 0.00 | 100% | 100% |

### PSG channel use

Closest: Klonoa 2 - Dream Champ Tournament [Kaze no Klonoa G2 - Dream Champ Tournament] 0.64, Boktai 2 - Solar Boy Django [Zoku Bokura no Taiyou - Taiyou Shounen Django] 0.64, Mario Kart - Super Circuit [Mario Kart Advance] 0.65, Angel Collection 2 - Pichimo ni Narou 0.65, No No No Puzzle Chailien 0.65, Gensou Maden Saiyuuki - Hangyaku no Toushin Taishi 0.66, Momotarou Dentetsu G - Gold Deck wo Tsukure! 0.67, Ochaken no Yume Bouken 0.68, Airforce Delta Storm [Airforce Delta II] [Deadly Skies] 0.68, Lufia - The Ruins of Lore [Chinmoku no Iseki - Estpolis Gaiden] 0.70.

| measure | GUN 2003–2006 | ± | MP2000 median | J-League Pocket |
| --- | --- | --- | --- | --- |
| PSG channels sounding at once | 0.82 | 0.84 | 0.00 | 1.23 |
| PSG channels used | 1.77 | 1.47 | 0.00 | 2.00 |
| noise: 7-bit mode | 0% | 0.00 | 0% | 0% |
| noise: centred | 100% | 0.00 | 100% | 100% |
| noise: clock settings (log2) | 1.1 | 0.35 | 1.0 | 3.0 |
| noise: notes per second (log2 1+n) | 3.3 | 0.67 | 4.4 | 9.3 |
| noise: role | off 68%, perc 32% | 0.38 | – | perc 92%, off 8% |
| noise: time sounding | 5% | 0.08 | 0% | 33% |
| square 1: centred | 86% | 0.32 | 100% | 31% |
| square 1: duty | 25% 45%, 50% 36%, 12.5% 16% | 0.50 | – | 25% 100% |
| square 1: median pitch (octaves) | D#4 | 8.2 st | A4 | D5 |
| square 1: notes per second (log2 1+n) | 2.7 | 0.25 | 3.1 | 3.1 |
| square 1: role | off 43%, mid 27%, high 20%, bass 9% | 0.42 | – | off 83%, high 17% |
| square 1: sweep in use | 0% | 0.00 | 0% | 0% |
| square 1: time sounding | 31% | 0.29 | 0% | 0% |
| square 2: centred | 64% | 0.47 | 100% | 31% |
| square 2: duty | 25% 42%, 50% 35%, 12.5% 21% | 0.49 | – | 25% 100% |
| square 2: median pitch (octaves) | C#4 | 9.5 st | G4 | C5 |
| square 2: notes per second (log2 1+n) | 2.3 | 0.50 | 3.0 | 2.9 |
| square 2: role | off 58%, mid 26%, high 12% | 0.39 | – | off 83%, high 17% |
| square 2: time sounding | 22% | 0.29 | 0% | 0% |
| wave: centred | 89% | 0.29 | 100% | 100% |
| wave: median pitch (octaves) | B3 | 9.9 st | A2 | D4 |
| wave: notes per second (log2 1+n) | 2.3 | 0.59 | 2.8 | 3.9 |
| wave: role | off 57%, bass 21%, high 13%, mid 9% | 0.39 | – | high 42%, bass 33%, mid 17%, off 8% |
| wave: time sounding | 20% | 0.31 | 0% | 85% |

### PSG ADSR

Closest: Croket! 4 - Bank no Mori no Mamorigami 0.78, Hot Wheels - World Race 0.81, Teenage Mutant Ninja Turtles 2 - Battle Nexus 0.97, Sengoku Kakumei Gaiden 0.97, SD Gundam Force 0.98, Yuujou no Victory Goal - 4V4 Arashi Get the Goal!! 0.98, Sentouin Yamada Hajime 0.98, Ochaken no Heya 0.98, Kiss x Kiss - Seirei Gakuen 0.98, Zettai Zetsumei Dangerous Jiisan 3 - Hateshinaki Mamonogatari 0.99.

| measure | GUN 2003–2006 | ± | MP2000 median | J-League Pocket |
| --- | --- | --- | --- | --- |
| noise: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| noise: decay (frames) | 0.79 | 0.36 | 1.00 | 1.00 |
| noise: envelope type | flat 98% | 0.03 | – | flat 80%, decay-sustain 20% |
| noise: note length (log2 frames) | 3 | 0.79 | 3 | 2 |
| noise: peak level (of 15) | 0.12 | 0.04 | 0.13 | 0.10 |
| noise: release (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| noise: sustain (of peak) | 100% | 0.00 | 72% | 93% |
| square 1: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| square 1: decay (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| square 1: envelope type | flat 97% | 0.03 | – | flat 96% |
| square 1: note length (log2 frames) | 8 | 0.45 | 9 | 17 |
| square 1: peak level (of 15) | 0.17 | 0.06 | 0.18 | 0.15 |
| square 1: release (frames) | 0.13 | 0.30 | 0.28 | 2.09 |
| square 1: sustain (of peak) | 100% | 0.00 | 98% | 98% |
| square 2: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| square 2: decay (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| square 2: envelope type | flat 93%, decay-sustain 7% | 0.05 | – | flat 94%, decay-sustain 6% |
| square 2: note length (log2 frames) | 9 | 0.61 | 9 | 17 |
| square 2: peak level (of 15) | 0.15 | 0.03 | 0.17 | 0.15 |
| square 2: release (frames) | 0.54 | 0.88 | 0.41 | 2.62 |
| square 2: sustain (of peak) | 99% | 0.01 | 98% | 97% |
| wave: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| wave: decay (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| wave: envelope type | flat 100% | 0.00 | – | flat 92%, decay-sustain 8% |
| wave: note length (log2 frames) | 10 | 0.72 | 10 | 12 |
| wave: peak level (of 15) | 1.00 | 0.00 | 0.40 | 0.48 |
| wave: release (frames) | 0.00 | 0.00 | 0.00 | 1.61 |
| wave: sustain (of peak) | 100% | 0.00 | 100% | 99% |

### Wave-channel shape

Closest: Boulder Dash EX 0.94, Jurassic Park III - Park Builder [Jurassic Park III - Kyouryuu ni Ai ni Ikou!] 0.97, Pawa Poke Dash 1.02, W.I.T.C.H. 1.03, Shaman King - Chou Senjiryakketsu 3 1.04, Shaman King - Chou Senjiryakketsu 2 1.04, Batman - Vengeance 1.10, Puyo Pop [Minna de Puyo Puyo] 1.17, International Superstar Soccer Advance [Jikkyou World Soccer Pocket 2] 1.21, Nicktoons Unite! [SpongeBob SquarePants and Friends Unite!] 1.26.

| measure | GUN 2003–2006 | ± | MP2000 median | J-League Pocket |
| --- | --- | --- | --- | --- |
| distinct waveforms per song (log2) | 3.7 | 0.83 | 1.0 | 1.0 |

GUN 2003–2006's average wave-channel waveform (one period, phase-aligned, unit RMS) and its harmonics 1–8: 0.81, 0.18, 0.29, 0.07, 0.19, 0.06, 0.17, 0.05. `wave_shapes.png` plots it against the closest games.

### PSG loudness

Closest: Kawa no Nushi Tsuri 5 - Fushigi no Mori kara 0.27, SD Gundam Force 0.32, Youkaidou 0.37, Simple 2960 Tomodachi Series Vol. 1 - The Table Game Collection 0.40, Sentouin Yamada Hajime 0.41, Pokemon Emerald [Pocket Monsters Emerald] 0.42, Dogz - Fashion [Oshare Wanko] 0.45, Mini Moni. - Onegai Ohoshi-sama! 0.45, Mario Kart - Super Circuit [Mario Kart Advance] 0.47, Drill Dozer [Screw Breaker - Goushin Dorirurero] 0.48.

| measure | GUN 2003–2006 | ± | MP2000 median | J-League Pocket |
| --- | --- | --- | --- | --- |
| PSG output while playing (dBFS) | -35.9 | 2.70 | -34.3 | -34.8 |
| PSG total, model (dB) | -14.6 | 3.01 | -12.6 | -13.8 |
| noise: level while sounding (dB) | -19.0 | 3.68 | -17.3 | -19.6 |
| noise: share of PSG power | 2% | 0.03 | 0% | 8% |
| square 1: level while sounding (dB) | -15.6 | 2.70 | -14.4 | -16.1 |
| square 1: share of PSG power | 44% | 0.23 | 25% | 0% |
| square 2: level while sounding (dB) | -16.6 | 1.78 | -15.0 | -16.1 |
| square 2: share of PSG power | 30% | 0.20 | 21% | 0% |
| wave: level while sounding (dB) | -17.1 | 3.72 | -12.0 | -13.7 |
| wave: share of PSG power | 21% | 0.22 | 26% | 91% |

### Shared PCM recordings

Closest: Zone of the Enders - The Fist of Mars [Z.O.E 2173 - Testament] 0.24, Kappa no Kai-kata - Kaatan Daibouken! 0.26, Summon Night - Craft Sword Monogatari - Hajimari no Ishi 0.34, Pyuu to Fuku! Jaguar - Byoo to Deru! Megane-kun 0.35, Tantei Gakuen Q - Meitantei wa Kimi da! 0.36, Get Ride! Amdriver - Senkou no Hero Tanjou! 0.38, Final Fantasy VI Advance 0.42, Barbie Diaries, The - High School Mystery 0.46, Spyro - Season of Ice [Spyro Advance] 0.59, Sonic Advance 2 0.60.

| measure | GUN 2003–2006 | ± | MP2000 median | J-League Pocket |
| --- | --- | --- | --- | --- |
| distinct recordings heard (log2) | 102.2 | 0.76 | 27.0 | 49.0 |
| recordings shared with the same developer's other games | 30% | 0.19 | 0% | 43% |

### PCM loop patterns

Closest: Nakayoshi Youchien - Sukoyaka Enji Ikusei Game 0.34, Majokko Cream-chan no Gokko Series 2 - Kisekae Angel Charisma Tennin Ikusei Game 0.36, Card Captor Sakura - Sakura Card-hen - Sakura to Card to Otomodachi 0.37, Wagamama Fairy Mirumo de Pon! - Ougon Maracas no Densetsu 0.41, Disney Princess 0.43, Wanwan Meitantei 0.43, Astro Boy - Omega Factor [Tetsuwan Atom - Atom Heart no Himitsu] 0.44, Dogz 2 0.45, Black Black 0.48, Hobbit, The [Hobbit no Bouken - Lord of the Rings Hajimari no Monogatari] 0.49.

| measure | GUN 2003–2006 | ± | MP2000 median | J-League Pocket |
| --- | --- | --- | --- | --- |
| all notes on a looping sample | 42% | 0.17 | 59% | 54% |
| drum samples: notes on a looping sample | 0% | 0.00 | 0% | 0% |
| drum samples: sample length (log2 ms) | 234 ms | 0.43 | 185 ms | 244 ms |
| melodic samples: notes on a looping sample | 57% | 0.21 | 83% | 94% |
| melodic samples: sample length (log2 ms) | 732 ms | 0.52 | 548 ms | 671 ms |
| melodic: loop length (log2 ms) | 305 ms | 1.33 | 191 ms | 256 ms |
| melodic: loop start (of sample) | 50% | 0.21 | 60% | 56% |
| melodic: loops under 50 ms | 9% | 0.18 | 2% | 0% |

### PCM ADSR

Closest: Zoids Saga - Fuzors 0.18, Minna no Soft Series - Minna no Shougi 0.24, LEGO Bionicle 0.24, Konjiki no Gashbell!! - Makai no Bookmark 0.24, SpongeBob's Atlantis SquarePantis 0.24, Sylvanian Families - Yousei no Stick to Fushigi no Ki - Marron-inu no Onnanoko 0.25, Sylvanian Families - Fashion Designer ni Naritai! - Kurumi-risu no Onnanoko 0.25, Finding Nemo - The Continuing Adventures [Finding Nemo - Aratanaru Bouken] 0.25, Hot Wheels - Burnin' Rubber [Hot Wheels Advance] 0.26, Sugar Sugar Rune - Heart Ga Ippai! Moegi Gakuen 0.26.

| measure | GUN 2003–2006 | ± | MP2000 median | J-League Pocket |
| --- | --- | --- | --- | --- |
| drum samples: attack (frames) | 0.00 | 0.00 | 0.00 | 0.97 |
| drum samples: decay (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| drum samples: envelope type | flat 100% | 0.00 | – | flat 100% |
| drum samples: note length (log2 frames) | 9 | 0.34 | 8 | 10 |
| drum samples: release (frames) | 0.00 | 0.00 | 0.00 | 0.83 |
| drum samples: sustain (of peak) | 100% | 0.00 | 100% | 100% |
| melodic samples: attack (frames) | 0.57 | 0.87 | 0.00 | 0.89 |
| melodic samples: decay (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| melodic samples: envelope type | flat 97% | 0.03 | – | flat 100% |
| melodic samples: note length (log2 frames) | 12 | 0.31 | 15 | 16 |
| melodic samples: release (frames) | 0.85 | 0.89 | 4.74 | 1.68 |
| melodic samples: sustain (of peak) | 100% | 0.00 | 100% | 100% |

### PCM channel use

Closest: Licca-chan no Oshare Nikki 0.17, Aka-chan Doubutsuen 0.21, Nicktoons - Freeze Frame Frenzy [SpongeBob SquarePants and Friends in Freeze Frame Frenzy] 0.27, Azumanga Daioh Advance 0.28, Sonic Advance 3 0.28, Aleck Bordon Adventure - Tower & Shaft Advance 0.29, Animal Mania - Doki Doki Aishou Check 0.29, Bomberman Max 2 - Red Advance [Bomberman Max 2 - Max Version] 0.30, All Grown Up! - Express Yourself 0.30, Mangaka Debut Monogatari - Akogare! Mangaka Ikusei Game! 0.33.

| measure | GUN 2003–2006 | ± | MP2000 median | J-League Pocket |
| --- | --- | --- | --- | --- |
| PCM notes that are drums | 22% | 0.08 | 22% | 36% |
| PCM voices sounding at once | 3.66 | 0.91 | 4.15 | 3.77 |
| drum samples: notes per second (log2 1+n) | 3.2 | 0.51 | 3.7 | 5.2 |
| melodic samples: notes per second (log2 1+n) | 9.7 | 0.31 | 10.0 | 8.4 |
| time with 2+ PCM voices | 94% | 0.07 | 97% | 99% |
| time with 3+ PCM voices | 81% | 0.15 | 88% | 98% |
| time with any PCM | 99% | 0.02 | 100% | 100% |

### PCM loudness

Closest: Cinnamon Game Series 2 - Yume no Daibouken 0.07, Final Fantasy IV Advance 0.11, Atelier Marie, Elie & Anis - Soyokaze kara no Dengon 0.15, Shin Megami Tensei Devil Children - Puzzle de Call! 0.18, Jurassic Park Institute Tour - Dinosaur Rescue 0.21, Power Pro Kun Pocket 3 0.21, Pawa Poke Dash 0.22, Diadroids World - Evil Teikoku no Yabou 0.24, Teenage Mutant Ninja Turtles 0.25, Final Fantasy V Advance 0.25.

| measure | GUN 2003–2006 | ± | MP2000 median | J-League Pocket |
| --- | --- | --- | --- | --- |
| PCM loudness range (dB) | 7.5 | 1.64 | 7.7 | 8.5 |
| PCM output overall (dBFS) | -26.5 | 1.72 | -28.2 | -25.6 |
| PCM output while playing (dBFS) | -26.5 | 1.72 | -28.1 | -25.6 |
| PCM peak (dBFS) | -11.4 | 1.72 | -12.6 | -11.1 |
| PSG minus PCM level (dB) | -8.6 | 4.06 | -5.4 | -10.6 |

### PCM sample rate

Closest: J.League Winning Eleven Advance 2002 0.43, Meet the Robinsons 0.45, Winning Post 0.46, Dancing Sword - Senkou 0.46, Game & Watch Gallery 4 [Game & Watch Gallery Advance] 0.51, Monster Rancher Advance 2 [Monster Farm Advance 2] 0.53, Kirby & The Amazing Mirror [Hoshi no Kirby - Kagami no Daimeikyuu] 0.53, J-League Pocket 2 0.53, Uchuu Daisakusen Chocovader - Uchuu kara no Shinryakusha 0.54, Shin Megami Tensei Devil Children - Koori no Sho 0.54.

| measure | GUN 2003–2006 | ± | MP2000 median | J-League Pocket |
| --- | --- | --- | --- | --- |
| all notes: sample rate (octaves) | 15.5 kHz | 0.28 | 14.0 kHz | 15.8 kHz |
| all notes: spread of sample rates (IQR, octaves) | 0.07 | 0.14 | 0.21 | 0.00 |
| distinct recordings at 16 kHz or more | 56% | 0.35 | 20% | 0% |
| distinct recordings: median sample rate (octaves) | 15.7 kHz | 0.27 | 14.7 kHz | 15.8 kHz |
| drum samples: playback rate (octaves) | 16.6 kHz | 0.17 | 15.8 kHz | 15.8 kHz |
| drum samples: sample rate (octaves) | 16.0 kHz | 0.26 | 15.8 kHz | 15.8 kHz |
| drum samples: spread of sample rates (IQR, octaves) | 0.01 | 0.02 | 0.00 | 0.00 |
| melodic samples: playback rate (octaves) | 16.6 kHz | 0.23 | 15.8 kHz | 18.3 kHz |
| melodic samples: sample rate (octaves) | 15.5 kHz | 0.29 | 13.4 kHz | 15.8 kHz |
| melodic samples: spread of sample rates (IQR, octaves) | 0.07 | 0.10 | 0.07 | 0.00 |

## GUN 2003–2006: how the PCM channels are used

A software mixer in IWRAM mixes the voices into a RAM buffer that DMA streams to the FIFOs; each mixer channel record holds the read position in ROM, the bytes left, the resampling step and a volume byte; PCM ADSR is read from that volume byte frame by frame. Game averages: 3.66 PCM voices sounding at once (95th percentile 5.1, most 5.7); 7.3 mixer channels used per song; PCM sounding 99% of the time, two or more voices 94%, three or more 81%.

| notes on | notes/s | drum notes | notes on looping samples | sample rate | playback rate | time busy |
| --- | --- | --- | --- | --- | --- | --- |
| melodic samples | 10.0 | 0% | 57% | 15.8 kHz | 16.8 kHz | 315% |
| drum samples | 3.4 | 100% | 0% | 16.2 kHz | 16.7 kHz | 66% |
| all notes | 13.1 | 22% | 42% | 15.8 kHz | 16.8 kHz | 367% |

PSG roles per GUN 2003–2006 game (most common role of each channel over its songs):

| game | square 1 | square 2 | wave | noise |
| --- | --- | --- | --- | --- |
| Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki | mid (14/30) | off (15/30) | off (18/30) | off (30/30) |
| Gegege no Kitarou - Kikiippatsu! Youkai Rettou | mid (17/34) | mid (19/34) | off (11/34) | off (34/34) |
| Hunter X Hunter - Minna Tomodachi Daisakusen!! | high (36/60) | high (40/60) | off (59/60) | perc (56/60) |
| Mermaid Melody - Pichi Pichi Pitch | off (14/14) | off (14/14) | off (14/14) | off (14/14) |
| Mermaid Melody - Pichi Pichi Pitch - Pichi Pichitto Live Start! | off (43/43) | off (43/43) | off (43/43) | off (43/43) |
| Minna no Ouji-sama | off (22/32) | off (25/32) | off (27/32) | off (29/32) |
| Shaman King - Master of Spirits | mid (23/26) | mid (21/26) | bass (23/26) | off (26/26) |
| Shaman King - Master of Spirits 2 | off (14/26) | off (12/26) | off (14/26) | off (26/26) |
| Tennis no Ouji-sama - Aim at the Victory! | high (11/21) | off (21/21) | high (9/21) | perc (15/21) |
| Tennis no Ouji-sama 2003 - Passion Red | bass (10/17) | off (17/17) | high (11/17) | perc (16/17) |
| Tennis no Ouji-sama 2004 - Glorious Gold | high (13/20) | mid (12/20) | bass (11/20) | perc (20/20) |
| Yu-Gi-Oh! 7 Trials to Glory - World Championship Tournament 2005 [Yu-Gi-Oh! Duel Monsters International 2] | off (23/27) | off (22/27) | off (24/27) | off (27/27) |
| Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] | mid (15/40) | mid (19/40) | off (25/40) | off (30/40) |
| Yu-Gi-Oh! Ultimate Masters - World Championship 2006 [Yu-Gi-Oh! Duel Monsters Expert 2006] | mid (9/20) | mid (10/20) | bass (16/20) | perc (17/20) |
| Yu-Gi-Oh! World Championship Tournament 2004 [Yu-Gi-Oh! Duel Monsters Expert 3] | off (11/12) | off (11/12) | off (12/12) | off (12/12) |

## Shared PCM recordings

Across the GUN 2003–2006 games, **1415** distinct recordings were heard. **223** of them occur in two or more games (the most widely used one in 6 games). Identical sample data, or the same length within 0.5% with matching envelope and spectrum, counts as the same recording.

| GUN 2003–2006 game | recordings heard | shared with other GUN 2003–2006 games | share |
| --- | --- | --- | --- |
| Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki | 147 | 61 | 42% |
| Gegege no Kitarou - Kikiippatsu! Youkai Rettou | 139 | 4 | 3% |
| Hunter X Hunter - Minna Tomodachi Daisakusen!! | 45 | 0 | 0% |
| Mermaid Melody - Pichi Pichi Pitch | 129 | 41 | 32% |
| Mermaid Melody - Pichi Pichi Pitch - Pichi Pichitto Live Start! | 247 | 48 | 19% |
| Minna no Ouji-sama | 130 | 45 | 35% |
| Shaman King - Master of Spirits | 114 | 59 | 52% |
| Shaman King - Master of Spirits 2 | 114 | 83 | 73% |
| Tennis no Ouji-sama - Aim at the Victory! | 37 | 6 | 16% |
| Tennis no Ouji-sama 2003 - Passion Red | 41 | 9 | 22% |
| Tennis no Ouji-sama 2004 - Glorious Gold | 72 | 20 | 28% |
| Yu-Gi-Oh! 7 Trials to Glory - World Championship Tournament 2005 [Yu-Gi-Oh! Duel Monsters International 2] | 110 | 48 | 44% |
| Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] | 125 | 58 | 46% |
| Yu-Gi-Oh! Ultimate Masters - World Championship 2006 [Yu-Gi-Oh! Duel Monsters Expert 2006] | 170 | 38 | 22% |
| Yu-Gi-Oh! World Championship Tournament 2004 [Yu-Gi-Oh! Duel Monsters Expert 3] | 110 | 18 | 16% |

Most shared pairs: Shaman King - Master of Spirits + Shaman King - Master of Spirits 2 (53); Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki + Yu-Gi-Oh! Ultimate Masters - World Championship 2006 [Yu-Gi-Oh! Duel Monsters Expert 2006] (36); Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki + Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] (32); Mermaid Melody - Pichi Pichi Pitch - Pichi Pichitto Live Start! + Yu-Gi-Oh! 7 Trials to Glory - World Championship Tournament 2005 [Yu-Gi-Oh! Duel Monsters International 2] (30); Shaman King - Master of Spirits 2 + Yu-Gi-Oh! 7 Trials to Glory - World Championship Tournament 2005 [Yu-Gi-Oh! Duel Monsters International 2] (27); Mermaid Melody - Pichi Pichi Pitch + Minna no Ouji-sama (24); Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki + Shaman King - Master of Spirits (22); Shaman King - Master of Spirits + Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] (22); Shaman King - Master of Spirits 2 + Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] (22); Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki + Shaman King - Master of Spirits 2 (20); Tennis no Ouji-sama 2004 - Glorious Gold + Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] (19); Mermaid Melody - Pichi Pichi Pitch + Mermaid Melody - Pichi Pichi Pitch - Pichi Pichitto Live Start! (18); Mermaid Melody - Pichi Pichi Pitch - Pichi Pichitto Live Start! + Shaman King - Master of Spirits 2 (17); Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] + Yu-Gi-Oh! Ultimate Masters - World Championship 2006 [Yu-Gi-Oh! Duel Monsters Expert 2006] (14); Shaman King - Master of Spirits + Yu-Gi-Oh! Ultimate Masters - World Championship 2006 [Yu-Gi-Oh! Duel Monsters Expert 2006] (13).

For an MP2000 game the same measure is the share of its recordings that also occur in other games by the same developer. MP2000 games with recordings identical to ones in GUN 2003–2006 games: Yu-Gi-Oh! Destiny Board Traveler [Yu-Gi-Oh! - Sugoroku no Sugoroku] (7 of 102).

## Method

* **Per song:** PSG notes start when a channel starts sounding, its level jumps up (re-trigger) or its pitch moves by ¾ semitone or more. ADSR is read from the per-frame envelope level of each note: attack = frames to 95% of the peak; sustain = the longest flat stretch after the peak; decay = frames from peak to that stretch; release = frames after it (MP2000 PCM: frames after the key-off flag). Role: noise = percussion; tone channels by median pitch (bass below E3, mid to G4, high above).
* **Wave channel:** the 32 (or 64) nibbles playing each frame, reduced to one period (a buffer holding the waveform twice counts once, an octave up), rotated so the fundamental starts at a rising zero, unit RMS, averaged over every frame it sounds.
* **Loudness:** PSG per channel from the hardware state (envelope level × NR50 master × PSG ratio, wave scaled by its waveform RMS) as dB of one full-scale square; PSG and PCM output levels in dBFS from the two separate renders (DirectSound only, PSG only), "while playing" = 100 ms blocks above −60 dBFS.
* **PCM samples:** MP2000 from each DirectSound channel's WaveData (loop flag, loop start, size, rate = freq/1024, i.e. the rate at key 60); GUN from the mixer's channel records in IWRAM (read position, bytes left, step, volume; found per game) and the sample header before the data ([u32 step at the sample's own pitch][u32 length][u32 loop offset or -1]; the 2001 build with 12-byte channels uses [start][params][end] instrument entries and no loop flag, so a loop is read from the channel going back to an earlier position after running out of sample). GUN headers hold a mixer step, not a rate in Hz, so a GUN sample's own rate is the rate it plays at when the step equals that value. Drum = not looping and no clear period (autocorrelation peak after the first zero crossing below 0.5). Sample rate = the sample's own rate; playback rate = what it actually played at.
* **Per game:** median over its songs. **GUN 2003–2006 profile:** mean over the GUN 2003–2006 games; spread = their standard deviation.
* **Distance:** per measure |game − GUN 2003–2006| ÷ max(a fixed "clearly different" step, the GUN 2003–2006 spread), capped at 5. A measure GUN 2003–2006 has and the game lacks (a PSG channel it never uses) counts 5. Category = RMS of its measures; overall = mean of the 11 categories. Steps: 0.1–0.15 for shares of time/notes, ¼ octave for rates, ½ octave for pitch, 1–2 frames for envelope times, 0.12 for sustain levels, 3 dB for levels.
* GUN mixes in software like MP2000 (a RAM buffer DMA'd to the FIFOs), so its hardware handling is directly comparable.
* Nothing here contains ROM data, samples or audio; the scripts read GSF sets you supply.
