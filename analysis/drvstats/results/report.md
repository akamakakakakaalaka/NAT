# Which MP2000 game is closest to the Natsume GBA sound driver?

**Final Fight One** (2001, Capcom Production Studio 3) is the closest of 764 MP2000 games, overall distance **1.38**. Next: Mega Man Battle Network [Battle Network Rockman EXE] (2001) 1.41; Rockman EXE 4.5 - Real Operation (2004) 1.43; Gyakuten Saiban (2001) 1.45; Guilty Gear X - Advance Edition (2002) 1.47.

Distances are in units of "clearly different" (see *Method*): 0 is identical to the Natsume average, 1 is one clear step away, 5 is the cap. For reference, the Natsume games themselves sit at 0.43–1.49 from their own average.

Closest game per category:

| category | closest MP2000 game | distance | runner-up |
| --- | --- | --- | --- |
| Hardware handling | Get Ride! Amdriver Shuggeki! Battle Party (2004) | 2.67 | Pyuu to Fuku! Jaguar - Byoo to Deru! Megane-kun 2.67 |
| PSG channel use | Castlevania - Harmony of Dissonance [Castlevania - Byakuya no Concerto] (2002) | 0.99 | Summon Night - Craft Sword Monogatari - Hajimari no Ishi 1.03 |
| PSG ADSR per channel | Mr. Driller 2 (2001) | 0.68 | Serious Sam Advance 0.72 |
| Wave-channel shape | W.I.T.C.H. (2005) | 0.81 | Pokemon Emerald [Pocket Monsters Emerald] 0.88 |
| PSG loudness | World Advance Soccer - Shouri he no Michi (2001) | 0.58 | Game & Watch Gallery 4 [Game & Watch Gallery Advance] 0.61 |
| PCM recordings shared between games | Uchuu Daisakusen Chocovader - Uchuu kara no Shinryakusha (2002) | 0.10 | Aladdin 0.10 |
| PCM loop patterns | Ultimate Muscle - The Kinnikuman Legacy - The Path of the Superhero [Kinnikuman Nisei - Seigi Choujin he no Michi] (2002) | 0.32 | Sweet Cookie Pie 0.35 |
| PCM ADSR | SpongeBob's Atlantis SquarePantis (2007) | 0.05 | Finding Nemo - The Continuing Adventures [Finding Nemo - Aratanaru Bouken] 0.06 |
| PCM channel use | Goemon New Age Shutsudou! (2002) | 0.51 | Klonoa Heroes - Densetsu no Star Medal 0.61 |
| PCM loudness | Defender (2002) | 0.42 | Rockman EXE 4.5 - Real Operation 0.50 |
| PCM sample rate | Final Fantasy V Advance (2006) | 0.50 | Slime Mori Mori Dragon Quest - Shougeki no Shippo-dan 0.50 |

## Data

* **Natsume driver:** 20 games, 483 songs. Each game counts once in the average, whatever its number of songs: Angelique, Buffy the Vampire Slayer - Wrath of the Darkhul King, Family Tennis Advance, Hachiemon, Harukanaru Toki no Naka de, Keitai Denjuu Telefang 2, Kidou Senshi Gundam Seed Destiny, Medabots AX, Medarot G, Medarot Navi, Mobile Suit Gundam Seed Battle Assault, Monsters Inc., Power Rangers - Dino Thunder, Power Rangers Ninja Storm, Power Rangers SPD, Power Rangers Wild Force, Samurai Deeper Kyo, WWE - Road to WrestleMania X8, WWE - Survivor Series, WWF Road to Wrestlemania.
* **MP2000:** 764 games, 8111 songs (up to 12 BGM tracks per game, spread over its track list; tracks of 25 s or more; the first 120 s of each).
* Every song was played on the mGBA core (`tools/gsf2wav`) twice: DirectSound only with a per-frame log (`--deep`: sound registers, PSG state, DMA source addresses, FIFO levels, MP2000 SoundInfo and all channel structs), then PSG only. Everything below is measured from those runs.

## Overall ranking (top 40)

| # | game | year | developer | songs | overall | Hardware handling | PSG channel use | PSG ADSR | Wave-channel shape | PSG loudness | Shared PCM recordings | PCM loop patterns | PCM ADSR | PCM channel use | PCM loudness | PCM sample rate | recordings shared with Natsume games |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Final Fight One | 2001 | Capcom Production Studio 3 | 12 | **1.38** | 3.28 | 1.39 | 1.15 | 1.68 | 1.51 | 1.22 | 0.58 | 0.30 | 0.81 | 1.14 | 2.08 | 0 |
| 2 | Mega Man Battle Network [Battle Network Rockman EXE] | 2001 | Capcom Production Studio 2 | 12 | **1.41** | 3.07 | 1.52 | 1.24 | 1.43 | 0.66 | 0.63 | 1.86 | 0.35 | 1.01 | 0.96 | 2.79 | 0 |
| 3 | Rockman EXE 4.5 - Real Operation | 2004 | Capcom Production Studio 2 | 12 | **1.43** | 3.31 | 1.34 | 0.77 | 1.52 | 1.23 | 0.80 | 0.49 | 1.35 | 1.58 | 0.50 | 2.78 | 0 |
| 4 | Gyakuten Saiban | 2001 | Capcom Production Studio 4 | 12 | **1.45** | 3.32 | 1.92 | 1.07 | 1.48 | 2.24 | 1.04 | 0.71 | 0.09 | 1.08 | 1.56 | 1.41 | 0 |
| 5 | Guilty Gear X - Advance Edition | 2002 | Arc System Works | 12 | **1.47** | 3.25 | 1.33 | 1.23 | 1.40 | 0.82 | 1.85 | 0.42 | 0.32 | 0.67 | 0.72 | 4.20 | 0 |
| 6 | Serious Sam Advance | 2004 | Climax Group | 12 | **1.50** | 3.49 | 1.23 | 0.72 | 1.04 | 1.26 | 0.97 | 1.50 | 0.32 | 2.19 | 2.09 | 1.64 | 0 |
| 7 | No No No Puzzle Chailien | 2005 | Nintendo | 12 | **1.54** | 2.82 | 2.44 | 1.19 | 1.02 | 2.43 | 0.92 | 0.97 | 0.30 | 1.07 | 2.00 | 1.74 | 0 |
| 8 | Sonic Advance | 2001 | Sonic Team, Dimps | 12 | **1.54** | 3.34 | 1.43 | 1.02 | 1.29 | 1.17 | 1.01 | 0.66 | 0.74 | 2.86 | 0.80 | 2.65 | 0 |
| 9 | Oriental Blue - Ao no Tengai | 2003 | Hudson | 12 | **1.54** | 3.15 | 1.20 | 1.46 | 1.38 | 1.88 | 1.04 | 1.70 | 0.39 | 1.56 | 1.73 | 1.50 | 0 |
| 10 | Mega Man Battle Network 5 - Team Proto Man [Rockman EXE 5 - Team of Blues] | 2004 | Capcom Production Studio 2 | 12 | **1.55** | 3.21 | 1.44 | 1.05 | 1.16 | 1.03 | 0.76 | 2.00 | 0.42 | 1.74 | 1.46 | 2.77 | 0 |
| 11 | Summon Night - Swordcraft Story [Summon Night - Craft Sword Monogatari] | 2003 | Flight-Plan | 12 | **1.57** | 2.88 | 1.27 | 1.24 | 1.16 | 1.12 | 0.36 | 2.33 | 0.37 | 2.70 | 2.16 | 1.69 | 0 |
| 12 | Street Fighter Alpha 3 [Street Fighter Zero 3 Upper] | 2002 | Capcom Production Studio 1 | 12 | **1.60** | 3.12 | 1.44 | 1.65 | 1.15 | 2.01 | 1.19 | 2.27 | 0.40 | 1.13 | 1.83 | 1.42 | 0 |
| 13 | Mega Man Battle Network 4 - Red Sun [Rockman EXE 4 Tournament - Red Sun] | 2003 | Capcom Production Studio 2 | 12 | **1.61** | 3.19 | 1.51 | 0.89 | 2.26 | 1.15 | 0.47 | 0.78 | 1.28 | 2.74 | 0.62 | 2.81 | 0 |
| 14 | Vattroller X | 2004 | Ganbarion | 12 | **1.62** | 3.35 | 1.13 | 0.99 | 1.41 | 1.56 | 1.04 | 0.59 | 1.11 | 0.94 | 1.43 | 4.22 | 0 |
| 15 | Ultimate Muscle - The Kinnikuman Legacy - The Path of the Superhero [Kinnikuman Nisei - Seigi Choujin he no Michi] | 2002 | ShunDa | 12 | **1.62** | 3.09 | 2.19 | 1.66 | 1.33 | 2.66 | 1.25 | 0.32 | 0.10 | 1.01 | 2.43 | 1.77 | 0 |
| 16 | Hot Wheels - World Race | 2003 | Climax Group | 6 | **1.63** | 3.32 | 1.64 | 1.38 | 1.48 | 1.68 | 1.31 | 1.35 | 0.80 | 1.46 | 1.28 | 2.24 | 0 |
| 17 | Summon Night - Craft Sword Monogatari - Hajimari no Ishi | 2005 | Flight-Plan | 12 | **1.63** | 2.82 | 1.03 | 1.35 | 1.05 | 1.31 | 1.96 | 1.25 | 1.10 | 2.19 | 1.39 | 2.49 | 0 |
| 18 | Kinniku Banzuke - Kongou-kun no Daibouken! | 2001 | KCE Studios | 12 | **1.63** | 3.19 | 1.85 | 1.22 | 2.11 | 1.46 | 1.16 | 1.37 | 0.12 | 1.79 | 0.74 | 2.93 | 0 |
| 19 | Adventure of Tokyo Disney Sea | 2001 | KCE Studios | 12 | **1.64** | 3.08 | 2.17 | 2.87 | 1.41 | 1.83 | 1.15 | 1.31 | 0.45 | 1.38 | 1.21 | 1.21 | 0 |
| 20 | Reign of Fire | 2002 | Crawfish | 12 | **1.65** | 3.29 | 2.68 | 1.52 | 1.48 | 2.91 | 0.98 | 0.71 | 0.65 | 1.43 | 1.45 | 1.08 | 0 |
| 21 | Slime Mori Mori Dragon Quest - Shougeki no Shippo-dan | 2003 | Tose | 12 | **1.65** | 3.08 | 2.30 | 1.39 | 1.30 | 1.67 | 1.46 | 0.85 | 1.30 | 3.19 | 1.15 | 0.50 | 0 |
| 22 | Kouchu Ouja Mushiking - Greatest Champion he no Michi | 2005 | Mushiking Team, Intense | 12 | **1.66** | 2.96 | 1.55 | 1.08 | 2.10 | 1.34 | 1.25 | 0.45 | 1.81 | 2.50 | 0.65 | 2.56 | 0 |
| 23 | Scan Hunter - Sennen Kaigyo wo Oe! | 2002 | PCCW Japan | 12 | **1.67** | 3.47 | 1.95 | 1.25 | 1.31 | 2.59 | 1.39 | 1.37 | 0.25 | 1.19 | 1.34 | 2.23 | 0 |
| 24 | One Piece - Going Baseball Kaizoku Yakyuu | 2004 | Now Production | 12 | **1.67** | 3.29 | 1.58 | 0.99 | 1.25 | 2.09 | 1.11 | 1.89 | 0.28 | 1.99 | 1.36 | 2.56 | 0 |
| 25 | Mega Man Battle Network 6 - Cybeast Gregar [Rockman EXE 6 - Dennoujuu Gregar] | 2005 | Capcom Production Studio 2 | 12 | **1.69** | 3.09 | 1.55 | 1.37 | 1.42 | 1.20 | 1.07 | 1.85 | 1.78 | 0.95 | 1.47 | 2.82 | 0 |
| 26 | Mega Man Battle Network 3 White [Battle Network Rockman EXE 3] | 2002 | Capcom Production Studio 2 | 12 | **1.69** | 3.15 | 1.53 | 1.30 | 1.48 | 1.06 | 0.79 | 2.13 | 1.95 | 0.98 | 1.45 | 2.78 | 0 |
| 27 | Uchuu Daisakusen Chocovader - Uchuu kara no Shinryakusha | 2002 | Namco | 12 | **1.69** | 3.25 | 2.47 | 1.05 | 1.40 | 2.29 | 0.10 | 2.98 | 0.37 | 1.26 | 1.81 | 1.63 | 0 |
| 28 | Bomberman Max 2 - Red Advance [Bomberman Max 2 - Max Version] | 2002 | Hudson | 12 | **1.69** | 3.00 | 1.83 | 1.54 | 1.16 | 1.94 | 1.05 | 0.72 | 0.94 | 2.93 | 1.54 | 1.98 | 0 |
| 29 | Castlevania - Harmony of Dissonance [Castlevania - Byakuya no Concerto] | 2002 | KCE Tokyo | 12 | **1.70** | 3.02 | 0.99 | 0.97 | 1.36 | 1.73 | 1.19 | 3.23 | 1.39 | 1.19 | 1.79 | 1.86 | 0 |
| 30 | Batman - Vengeance | 2001 | Ubisoft Montreal | 12 | **1.70** | 3.05 | 3.21 | 2.83 | 1.01 | 2.08 | 1.10 | 1.78 | 0.18 | 0.83 | 1.51 | 1.16 | 0 |
| 31 | Superman - Countdown to Apokolips | 2003 | Mistic | 12 | **1.71** | 3.22 | 1.49 | 1.29 | 1.48 | 1.63 | 1.48 | 1.23 | 0.80 | 1.42 | 1.97 | 2.77 | 0 |
| 32 | Power Pro Kun Pocket 3 | 2001 | Konami | 12 | **1.71** | 3.15 | 1.65 | 1.47 | 1.17 | 2.14 | 0.41 | 1.73 | 0.98 | 2.71 | 1.45 | 1.89 | 0 |
| 33 | King of Fighters EX, The - Neo Blood | 2002 | Artoon | 11 | **1.71** | 3.24 | 1.34 | 0.93 | 1.15 | 1.70 | 1.05 | 1.87 | 0.70 | 1.06 | 1.03 | 4.71 | 0 |
| 34 | Mega Man Battle Network 2 [Battle Network Rockman EXE 2] | 2001 | Capcom Production Studio 2 | 12 | **1.72** | 3.09 | 1.57 | 1.32 | 1.36 | 1.14 | 0.71 | 1.81 | 2.33 | 1.60 | 1.21 | 2.73 | 0 |
| 35 | Sonic Advance 2 | 2002 | Sonic Team, Dimps | 12 | **1.72** | 3.18 | 1.38 | 1.24 | 1.62 | 1.68 | 2.51 | 0.49 | 0.61 | 2.69 | 0.79 | 2.71 | 0 |
| 36 | Goemon New Age Shutsudou! | 2002 | KCE Tokyo | 12 | **1.72** | 3.42 | 1.93 | 1.36 | 2.07 | 2.27 | 1.32 | 1.11 | 0.20 | 0.51 | 1.75 | 2.97 | 0 |
| 37 | Youkaidou | 2002 | Fuuki | 12 | **1.72** | 3.13 | 1.69 | 1.47 | 1.04 | 2.69 | 0.41 | 0.81 | 1.06 | 2.96 | 1.80 | 1.85 | 0 |
| 38 | Bomberman Tournament [Bomberman Story] | 2001 | A.I, Amble | 12 | **1.72** | 3.14 | 1.72 | 1.22 | 1.85 | 1.76 | 1.04 | 2.85 | 1.38 | 1.12 | 1.62 | 1.27 | 0 |
| 39 | Tekken Advance | 2001 | Eighting | 10 | **1.73** | 2.74 | 2.10 | 1.39 | 1.16 | 2.17 | 1.70 | 1.43 | 0.33 | 2.97 | 1.14 | 1.93 | 0 |
| 40 | Jurassic Park III - Park Builder [Jurassic Park III - Kyouryuu ni Ai ni Ikou!] | 2001 | KCE Studios | 10 | **1.74** | 3.25 | 1.67 | 1.56 | 0.90 | 0.99 | 1.19 | 2.52 | 0.35 | 3.12 | 0.74 | 2.87 | 0 |

The full list is in `ranking.csv`.

## The Natsume games against their own average

Each Natsume game against the Natsume average it is part of: how far the driver's own games spread, category by category.

| game | overall | Hardware handling | PSG channel use | PSG ADSR | Wave-channel shape | PSG loudness | Shared PCM recordings | PCM loop patterns | PCM ADSR | PCM channel use | PCM loudness | PCM sample rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hachiemon | 0.43 | 0.24 | 0.66 | 0.44 | 0.42 | 0.36 | 0.60 | 0.50 | 0.23 | 0.49 | 0.47 | 0.36 |
| Keitai Denjuu Telefang 2 | 0.51 | 0.68 | 0.44 | 0.37 | 0.37 | 0.42 | 0.78 | 0.49 | 0.15 | 0.78 | 0.62 | 0.48 |
| WWE - Survivor Series | 0.53 | 0.22 | 0.80 | 0.89 | 0.87 | 0.85 | 0.35 | 0.41 | 0.26 | 0.29 | 0.26 | 0.66 |
| Buffy the Vampire Slayer - Wrath of the Darkhul King | 0.53 | 0.68 | 0.66 | 0.47 | 0.32 | 0.33 | 0.58 | 0.38 | 0.58 | 0.81 | 0.53 | 0.52 |
| WWE - Road to WrestleMania X8 | 0.54 | 0.32 | 0.85 | 1.01 | 0.37 | 0.60 | 0.55 | 0.58 | 0.19 | 0.34 | 0.53 | 0.58 |
| Power Rangers - Dino Thunder | 0.55 | 0.40 | 0.73 | 0.65 | 1.07 | 0.64 | 0.42 | 0.56 | 0.18 | 0.46 | 0.33 | 0.56 |
| Family Tennis Advance | 0.57 | 0.42 | 0.68 | 0.45 | 0.87 | 0.49 | 0.76 | 0.77 | 0.33 | 0.69 | 0.39 | 0.44 |
| Medabots AX | 0.57 | 0.30 | 0.57 | 0.47 | 0.87 | 0.37 | 1.42 | 0.43 | 0.33 | 0.67 | 0.16 | 0.72 |
| Medarot G | 0.58 | 0.30 | 0.57 | 0.47 | 0.87 | 0.37 | 1.42 | 0.43 | 0.33 | 0.67 | 0.23 | 0.72 |
| Angelique | 0.60 | 0.24 | 0.88 | 0.66 | 0.87 | 0.79 | 0.69 | 0.43 | 0.28 | 0.71 | 0.74 | 0.29 |
| WWF Road to Wrestlemania | 0.63 | 0.60 | 0.64 | 0.86 | 0.37 | 0.46 | 0.25 | 0.66 | 0.31 | 0.81 | 1.16 | 0.82 |
| Medarot Navi | 0.65 | 0.66 | 1.13 | 0.67 | 0.87 | 0.53 | 0.37 | 0.64 | 0.29 | 0.73 | 1.01 | 0.22 |
| Power Rangers Ninja Storm | 0.66 | 0.26 | 0.76 | 0.62 | 0.43 | 0.75 | 0.80 | 1.91 | 0.33 | 0.46 | 0.54 | 0.42 |
| Monsters Inc. | 0.67 | 0.81 | 0.97 | 0.56 | 0.37 | 0.92 | 0.51 | 0.45 | 0.22 | 0.78 | 1.17 | 0.56 |
| Samurai Deeper Kyo | 0.68 | 0.47 | 0.69 | 0.55 | 0.37 | 0.68 | 1.10 | 0.73 | 0.40 | 0.97 | 0.72 | 0.77 |
| Harukanaru Toki no Naka de | 0.72 | 0.17 | 1.57 | 0.94 | 0.37 | 0.75 | 0.69 | 0.46 | 0.68 | 0.82 | 0.65 | 0.78 |
| Power Rangers SPD | 0.73 | 0.33 | 0.83 | 0.80 | 0.72 | 1.28 | 1.58 | 0.59 | 0.32 | 0.37 | 0.66 | 0.58 |
| Power Rangers Wild Force | 0.74 | 0.37 | 0.60 | 0.47 | 0.87 | 0.39 | 1.04 | 1.44 | 0.31 | 1.00 | 0.90 | 0.72 |
| Kidou Senshi Gundam Seed Destiny | 1.25 | 0.99 | 2.07 | 2.57 | 0.80 | 1.72 | 1.11 | 1.07 | 0.62 | 1.16 | 0.93 | 0.71 |
| Mobile Suit Gundam Seed Battle Assault | 1.49 | 0.91 | 2.07 | 2.60 | 1.52 | 1.84 | 2.31 | 1.21 | 0.91 | 1.22 | 1.01 | 0.73 |

## Natsume profile against MP2000, category by category

Natsume = mean of the 20 games (± their spread). MP2000 = median over all MP2000 games. Last column: Final Fight One.

### Hardware handling

Closest: Get Ride! Amdriver Shuggeki! Battle Party 2.67, Pyuu to Fuku! Jaguar - Byoo to Deru! Megane-kun 2.67, Kappa no Kai-kata - Kaatan Daibouken! 2.67, Shining Force - Resurrection of the Dark Dragon [Shining Force - Kuroki Ryuu no Fukkatsu] 2.71, Tantei Gakuen Q - Meitantei wa Kimi da! 2.71, Tantei Gakuen Q - Kyuukyoku Trick ni Idome! 2.71, GetBackers Dakkanya - Jagan Fuuin! 2.71, GetBackers Dakkanya - Metropolis Dakkan Sakusen! 2.71, Shin Megami Tensei Devil Children - Puzzle de Call! 2.74, Tekken Advance 2.74.

| measure | Natsume | ± | MP2000 median | Final Fight One |
| --- | --- | --- | --- | --- |
| DirectSound voices available (log2) | 2.0 | 0.00 | 8.0 | 8.0 |
| FIFOs at 100 % volume | 72% | 0.38 | 100% | 100% |
| FIFOs in use | 200% | 0.00 | 200% | 200% |
| FIFOs routed to both speakers | 88% | 0.09 | 0% | 0% |
| PCM from a RAM mix buffer | 0% | 0.00 | 100% | 100% |
| PCM output rate (octaves) | 18.6 kHz | 0.12 | 15.8 kHz | 13.4 kHz |
| PCM streamed by DMA straight from ROM | 95% | 0.15 | 0% | 0% |
| PSG master volume (NR50) | 100% | 0.00 | 100% | 100% |
| PSG notes using the hardware envelope | 0% | 0.00 | 33% | 54% |
| PSG/DirectSound mix ratio | 100% | 0.00 | 100% | 100% |
| SOUNDBIAS resolution setting | 0.00 | 0.00 | 1.00 | 1.00 |
| timer retunes per second (log2 1+n) | 5.9 | 0.57 | 0.0 | 0.0 |
| timers driving the FIFOs | 200% | 0.00 | 100% | 100% |

### PSG channel use

Closest: Castlevania - Harmony of Dissonance [Castlevania - Byakuya no Concerto] 0.99, Summon Night - Craft Sword Monogatari - Hajimari no Ishi 1.03, Digimon - Battle Spirit 2 1.10, Pro Yakyuu Team wo Tsukurou! Advance 1.12, Vattroller X 1.13, Momotarou Matsuri 1.17, Hatena Satena 1.17, Oriental Blue - Ao no Tengai 1.20, Serious Sam Advance 1.23, Summon Night - Swordcraft Story 2 [Summon Night - Craft Sword Monogatari 2] 1.24.

| measure | Natsume | ± | MP2000 median | Final Fight One |
| --- | --- | --- | --- | --- |
| PSG channels sounding at once | 2.73 | 0.26 | 0.00 | 2.72 |
| PSG channels used | 3.60 | 0.49 | 0.00 | 4.00 |
| noise: 7-bit mode | 5% | 0.15 | 0% | 0% |
| noise: centred | 95% | 0.20 | 100% | 100% |
| noise: clock settings (log2) | 3.0 | 0.34 | 1.0 | 1.0 |
| noise: notes per second (log2 1+n) | 8.1 | 0.58 | 4.4 | 6.9 |
| noise: role | perc 58%, off 42% | 0.38 | – | perc 100% |
| noise: time sounding | 29% | 0.27 | 0% | 64% |
| square 1: centred | 95% | 0.20 | 100% | 100% |
| square 1: duty | 25% 53%, 50% 27%, 12.5% 10%, 75% 10% | 0.21 | – | 75% 48%, 12.5% 33%, 50% 19% |
| square 1: median pitch (octaves) | E4 | 2.5 st | A4 | C5 |
| square 1: notes per second (log2 1+n) | 7.5 | 0.41 | 3.1 | 3.9 |
| square 1: role | mid 52%, high 40%, bass 6% | 0.12 | – | high 83%, mid 17% |
| square 1: sweep in use | 0% | 0.00 | 0% | 0% |
| square 1: time sounding | 83% | 0.05 | 0% | 72% |
| square 2: centred | 100% | 0.00 | 100% | 100% |
| square 2: duty | 50% 54%, 25% 33%, 75% 10% | 0.26 | – | 50% 50%, 75% 30%, 12.5% 20% |
| square 2: median pitch (octaves) | F#3 | 11.1 st | G4 | G4 |
| square 2: notes per second (log2 1+n) | 7.6 | 0.43 | 3.0 | 3.5 |
| square 2: role | bass 56%, high 30%, mid 12% | 0.26 | – | high 58%, mid 42% |
| square 2: time sounding | 82% | 0.08 | 0% | 66% |
| wave: centred | 98% | 0.10 | 100% | 100% |
| wave: median pitch (octaves) | D4 | 7.6 st | A2 | A2 |
| wave: notes per second (log2 1+n) | 3.8 | 0.51 | 2.8 | 6.2 |
| wave: role | high 39%, mid 37%, bass 21% | 0.26 | – | bass 100% |
| wave: time sounding | 83% | 0.05 | 0% | 71% |

### PSG ADSR

Closest: Mr. Driller 2 0.68, Serious Sam Advance 0.72, Rockman EXE 4.5 - Real Operation 0.77, Sonic Pinball Party 0.84, Momotarou Matsuri 0.88, Mega Man Battle Network 4 - Red Sun [Rockman EXE 4 Tournament - Red Sun] 0.89, Gensou Suikoden - Card Stories 0.89, Puku Puku Tennen Kairanban - Youkoso! Illusion Land he 0.90, Mr. Driller A - Fushigi na Pacteria 0.91, Yoshi - Topsy-Turvy [Yoshi no Banyuu Inryoku] [Yoshi's Universal Gravitation] 0.93.

| measure | Natsume | ± | MP2000 median | Final Fight One |
| --- | --- | --- | --- | --- |
| noise: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| noise: decay (frames) | 0.92 | 0.53 | 1.00 | 3.50 |
| noise: envelope type | decay-sustain 71%, flat 28% | 0.19 | – | decay-sustain 99% |
| noise: note length (log2 frames) | 3 | 1.16 | 3 | 4 |
| noise: peak level (of 15) | 0.24 | 0.05 | 0.13 | 0.24 |
| noise: release (frames) | 2.81 | 4.50 | 0.00 | 0.05 |
| noise: sustain (of peak) | 62% | 0.21 | 72% | 28% |
| square 1: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| square 1: decay (frames) | 2.25 | 0.60 | 0.00 | 0.00 |
| square 1: envelope type | decay-sustain 76%, flat 24% | 0.10 | – | flat 66%, decay-sustain 34% |
| square 1: note length (log2 frames) | 7 | 0.50 | 9 | 7 |
| square 1: peak level (of 15) | 0.35 | 0.06 | 0.18 | 0.33 |
| square 1: release (frames) | 1.06 | 0.64 | 0.28 | 2.17 |
| square 1: sustain (of peak) | 67% | 0.09 | 98% | 95% |
| square 2: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| square 2: decay (frames) | 2.33 | 0.71 | 0.00 | 0.00 |
| square 2: envelope type | decay-sustain 88%, flat 12% | 0.07 | – | flat 76%, decay-sustain 24% |
| square 2: note length (log2 frames) | 8 | 0.62 | 9 | 7 |
| square 2: peak level (of 15) | 0.51 | 0.15 | 0.17 | 0.29 |
| square 2: release (frames) | 1.26 | 0.62 | 0.41 | 2.07 |
| square 2: sustain (of peak) | 67% | 0.09 | 98% | 100% |
| wave: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| wave: decay (frames) | 0.05 | 0.22 | 0.00 | 0.00 |
| wave: envelope type | flat 92%, decay-sustain 8% | 0.11 | – | flat 100% |
| wave: note length (log2 frames) | 9 | 0.63 | 10 | 6 |
| wave: peak level (of 15) | 0.78 | 0.14 | 0.40 | 0.99 |
| wave: release (frames) | 0.41 | 0.66 | 0.00 | 0.00 |
| wave: sustain (of peak) | 98% | 0.06 | 100% | 100% |

### Wave-channel shape

Closest: W.I.T.C.H. 0.81, Pokemon Emerald [Pocket Monsters Emerald] 0.88, Jurassic Park III - Park Builder [Jurassic Park III - Kyouryuu ni Ai ni Ikou!] 0.90, Nicktoons Unite! [SpongeBob SquarePants and Friends Unite!] 0.92, Pawa Poke Dash 0.94, Mario Kart - Super Circuit [Mario Kart Advance] 0.98, Croket! - Yume no Banker Survival! 0.99, Hatena Satena 0.99, Kawa no Nushi Tsuri 5 - Fushigi no Mori kara 1.01, Natural 2 -Duo- 1.01.

| measure | Natsume | ± | MP2000 median | Final Fight One |
| --- | --- | --- | --- | --- |
| distinct waveforms per song (log2) | 1.7 | 0.53 | 1.0 | 1.0 |

Natsume's average wave-channel waveform (one period, phase-aligned, unit RMS) and its harmonics 1–8: 0.86, 0.23, 0.25, 0.17, 0.08, 0.06, 0.06, 0.03. `wave_shapes.png` plots it against the closest games.

### PSG loudness

Closest: World Advance Soccer - Shouri he no Michi 0.58, Game & Watch Gallery 4 [Game & Watch Gallery Advance] 0.61, Mega Man Battle Network [Battle Network Rockman EXE] 0.66, Guilty Gear X - Advance Edition 0.82, Digimon - Battle Spirit 0.93, Shiren Monsters Netsal 0.96, Jurassic Park III - Park Builder [Jurassic Park III - Kyouryuu ni Ai ni Ikou!] 0.99, Digimon - Battle Spirit 2 1.02, Mega Man Battle Network 5 - Team Proto Man [Rockman EXE 5 - Team of Blues] 1.03, Mega Man Battle Network 3 White [Battle Network Rockman EXE 3] 1.06.

| measure | Natsume | ± | MP2000 median | Final Fight One |
| --- | --- | --- | --- | --- |
| PSG output while playing (dBFS) | -23.9 | 1.64 | -34.3 | -23.5 |
| PSG total, model (dB) | -2.6 | 1.50 | -12.6 | -2.0 |
| noise: level while sounding (dB) | -11.7 | 1.92 | -17.3 | -11.4 |
| noise: share of PSG power | 3% | 0.03 | 0% | 8% |
| square 1: level while sounding (dB) | -8.9 | 1.64 | -14.4 | -9.4 |
| square 1: share of PSG power | 19% | 0.03 | 25% | 14% |
| square 2: level while sounding (dB) | -5.9 | 2.43 | -15.0 | -10.5 |
| square 2: share of PSG power | 40% | 0.10 | 21% | 10% |
| wave: level while sounding (dB) | -6.2 | 1.91 | -12.0 | -2.5 |
| wave: share of PSG power | 35% | 0.11 | 26% | 67% |

### Shared PCM recordings

Closest: Uchuu Daisakusen Chocovader - Uchuu kara no Shinryakusha 0.10, Aladdin 0.10, Simpsons, The - Road Rage 0.10, Puyo Pop [Minna de Puyo Puyo] 0.10, Fancy Pocket 0.10, Bomberman Jetters - Game Collection 0.15, Danny Phantom - Urban Jungle 0.19, Klonoa - Empire of Dreams [Kaze no Klonoa - Yumemiru Teikoku] 0.21, Hey Arnold! The Movie 0.22, Hi Hi Puffy AmiYumi - Kaznapped! [Hi Hi Puffy AmiYumi] 0.23.

| measure | Natsume | ± | MP2000 median | Final Fight One |
| --- | --- | --- | --- | --- |
| distinct recordings heard (log2) | 22.1 | 0.68 | 27.0 | 34.0 |
| recordings shared with the same developer's other games | 40% | 0.28 | 0% | 0% |

### PCM loop patterns

Closest: Ultimate Muscle - The Kinnikuman Legacy - The Path of the Superhero [Kinnikuman Nisei - Seigi Choujin he no Michi] 0.32, Sweet Cookie Pie 0.35, Card Captor Sakura - Sakura Card-hen - Sakura to Card to Otomodachi 0.38, Harobots - Robo Hero Battling!! 0.41, Famista Advance 0.42, Guilty Gear X - Advance Edition 0.42, Fantastic Maerchen - Cake-ya-san Monogatari + Doubutsu Chara Navi Uranai Kosei Shinrigaku 0.43, Kouchu Ouja Mushiking - Greatest Champion he no Michi 0.45, Wagamama Fairy Mirumo de Pon! - Ougon Maracas no Densetsu 0.46, Metal Max 2 Kai 0.47.

| measure | Natsume | ± | MP2000 median | Final Fight One |
| --- | --- | --- | --- | --- |
| all notes on a looping sample | 43% | 0.22 | 59% | 26% |
| drum samples: notes on a looping sample | 0% | 0.00 | 0% | 0% |
| drum samples: sample length (log2 ms) | 204 ms | 0.88 | 185 ms | 170 ms |
| melodic samples: notes on a looping sample | 82% | 0.26 | 83% | 74% |
| melodic samples: sample length (log2 ms) | 900 ms | 0.24 | 548 ms | 891 ms |
| melodic: loop length (log2 ms) | 446 ms | 0.66 | 191 ms | 527 ms |
| melodic: loop start (of sample) | 50% | 0.13 | 60% | 33% |
| melodic: loops under 50 ms | 0% | 0.01 | 2% | 0% |

### PCM ADSR

Closest: SpongeBob's Atlantis SquarePantis 0.05, Finding Nemo - The Continuing Adventures [Finding Nemo - Aratanaru Bouken] 0.06, LEGO Bionicle 0.07, Konjiki no Gashbell!! - Makai no Bookmark 0.07, Yu Yu Hakusho - Ghost Files - Spirit Detective 0.07, Yu Yu Hakusho — Ghost Files – Spirit Detective 0.07, Futari wa Pretty Cure - Arienaai! Yume no Sono wa Daimeikyuu 0.07, Hot Wheels - Burnin' Rubber [Hot Wheels Advance] 0.07, Advance Wars 0.08, Gyakuten Saiban 0.09.

| measure | Natsume | ± | MP2000 median | Final Fight One |
| --- | --- | --- | --- | --- |
| drum samples: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| drum samples: decay (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| drum samples: envelope type | flat 100% | 0.00 | – | flat 100% |
| drum samples: note length (log2 frames) | 8 | 0.71 | 8 | 7 |
| drum samples: release (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| drum samples: sustain (of peak) | 100% | 0.00 | 100% | 100% |
| melodic samples: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| melodic samples: decay (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| melodic samples: envelope type | flat 100% | 0.00 | – | flat 84%, decay-sustain 16% |
| melodic samples: note length (log2 frames) | 10 | 0.51 | 15 | 8 |
| melodic samples: release (frames) | 0.00 | 0.00 | 4.74 | 0.00 |
| melodic samples: sustain (of peak) | 100% | 0.00 | 100% | 100% |

### PCM channel use

Closest: Goemon New Age Shutsudou! 0.51, Klonoa Heroes - Densetsu no Star Medal 0.61, Shikakui Atama wo Marukusuru Advance - Kokugo, Sansuu, Shakai, Rika 0.61, Puku Puku Tennen Kairanban 0.63, Momotarou Matsuri 0.66, Simple 2960 Tomodachi Series Vol. 4 - Trump, The - Minna de Asoberu 12 Shurui no Trump Game 0.66, Guilty Gear X - Advance Edition 0.67, Famista Advance 0.78, Final Fight One 0.81, Batman - Vengeance 0.83.

| measure | Natsume | ± | MP2000 median | Final Fight One |
| --- | --- | --- | --- | --- |
| PCM notes that are drums | 38% | 0.23 | 22% | 66% |
| PCM voices sounding at once | 1.59 | 0.19 | 4.15 | 1.54 |
| drum samples: notes per second (log2 1+n) | 3.6 | 0.62 | 3.7 | 4.1 |
| melodic samples: notes per second (log2 1+n) | 3.9 | 0.31 | 10.0 | 2.2 |
| time with 2+ PCM voices | 64% | 0.14 | 97% | 53% |
| time with 3+ PCM voices | 0% | 0.00 | 88% | 3% |
| time with any PCM | 96% | 0.05 | 100% | 94% |

### PCM loudness

Closest: Defender 0.42, Rockman EXE 4.5 - Real Operation 0.50, Robot Wars - Advanced Destruction 0.51, Three Stooges, The 0.58, Mega Man Battle Network 4 - Red Sun [Rockman EXE 4 Tournament - Red Sun] 0.62, Kouchu Ouja Mushiking - Greatest Champion he no Michi 0.65, Guilty Gear X - Advance Edition 0.72, Kinniku Banzuke - Kongou-kun no Daibouken! 0.74, NiGHTS Into Dreams - Score Attack 0.74, Jurassic Park III - Park Builder [Jurassic Park III - Kyouryuu ni Ai ni Ikou!] 0.74.

| measure | Natsume | ± | MP2000 median | Final Fight One |
| --- | --- | --- | --- | --- |
| PCM loudness range (dB) | 10.1 | 1.94 | 7.7 | 13.6 |
| PCM output overall (dBFS) | -23.6 | 2.39 | -28.2 | -27.0 |
| PCM output while playing (dBFS) | -23.5 | 2.32 | -28.1 | -26.9 |
| PCM peak (dBFS) | -9.0 | 1.37 | -12.6 | -12.2 |
| PSG minus PCM level (dB) | -0.4 | 2.50 | -5.4 | 3.2 |

### PCM sample rate

Closest: Final Fantasy V Advance 0.50, Slime Mori Mori Dragon Quest - Shougeki no Shippo-dan 0.50, Water Looper Mutsu 0.61, Dan Doh!! Xi 0.62, International Superstar Soccer Advance [Jikkyou World Soccer Pocket 2] 0.62, Shrek - Reekin' Havoc 0.62, Kid's Cards 0.62, Texas Hold 'em Poker 0.62, Meet the Robinsons 0.64, Dragon Quest Monsters - Caravan Heart 0.69.

| measure | Natsume | ± | MP2000 median | Final Fight One |
| --- | --- | --- | --- | --- |
| all notes: sample rate (octaves) | 17.0 kHz | 0.10 | 14.0 kHz | 13.4 kHz |
| all notes: spread of sample rates (IQR, octaves) | 0.18 | 0.14 | 0.21 | 0.13 |
| distinct recordings at 16 kHz or more | 82% | 0.14 | 20% | 0% |
| distinct recordings: median sample rate (octaves) | 17.0 kHz | 0.10 | 14.7 kHz | 13.4 kHz |
| drum samples: playback rate (octaves) | 17.6 kHz | 0.20 | 15.8 kHz | 13.4 kHz |
| drum samples: sample rate (octaves) | 17.6 kHz | 0.20 | 15.8 kHz | 13.4 kHz |
| drum samples: spread of sample rates (IQR, octaves) | 0.21 | 0.14 | 0.00 | 0.00 |
| melodic samples: playback rate (octaves) | 18.9 kHz | 0.15 | 15.8 kHz | 13.4 kHz |
| melodic samples: sample rate (octaves) | 16.5 kHz | 0.05 | 13.4 kHz | 11.3 kHz |
| melodic samples: spread of sample rates (IQR, octaves) | 0.03 | 0.08 | 0.07 | 0.00 |

## Natsume: how the two PCM channels are used

Each FIFO is one voice: the driver points DMA 1 (FIFO A, timer 0) or DMA 2 (FIFO B, timer 1) at the sample in ROM and sets the timer to the pitch. Game averages:

| FIFO | notes/s | drum notes | notes on looping samples | sample rate | playback rate | time busy |
| --- | --- | --- | --- | --- | --- | --- |
| A | 3.5 | 0% | 86% | 16.4 kHz | 18.9 kHz | 88% |
| B | 4.3 | 79% | 2% | 17.7 kHz | 17.8 kHz | 75% |

PSG roles per Natsume game (most common role of each channel over its songs):

| game | square 1 | square 2 | wave | noise |
| --- | --- | --- | --- | --- |
| Angelique | mid (15/30) | high (17/30) | bass (20/30) | off (28/30) |
| Buffy the Vampire Slayer - Wrath of the Darkhul King | high (9/19) | high (11/19) | mid (8/19) | perc (12/19) |
| Family Tennis Advance | mid (8/13) | high (5/13) | bass (7/13) | perc (13/13) |
| Hachiemon | high (7/13) | bass (10/13) | high (10/13) | perc (13/13) |
| Harukanaru Toki no Naka de | mid (15/25) | bass (13/25) | mid (14/25) | off (19/25) |
| Keitai Denjuu Telefang 2 | mid (33/60) | bass (46/60) | high (27/60) | perc (49/60) |
| Kidou Senshi Gundam Seed Destiny | high (15/30) | high (15/30) | mid (16/30) | off (30/30) |
| Medabots AX | mid (10/21) | bass (13/21) | high (9/21) | off (17/21) |
| Medarot G | mid (10/21) | bass (13/21) | high (9/21) | off (17/21) |
| Medarot Navi | mid (28/54) | bass (36/54) | high (24/54) | off (53/54) |
| Mobile Suit Gundam Seed Battle Assault | mid (11/21) | high (11/21) | mid (12/21) | off (21/21) |
| Monsters Inc. | mid (11/15) | high (8/15) | bass (13/15) | off (13/15) |
| Power Rangers - Dino Thunder | mid (9/15) | bass (14/15) | mid (10/15) | perc (13/15) |
| Power Rangers Ninja Storm | mid (8/15) | bass (6/15) | high (9/15) | perc (15/15) |
| Power Rangers SPD | high (9/16) | high (12/16) | bass (11/16) | perc (14/16) |
| Power Rangers Wild Force | mid (7/14) | bass (7/14) | mid (7/14) | perc (14/14) |
| Samurai Deeper Kyo | high (8/15) | bass (12/15) | high (14/15) | perc (15/15) |
| WWE - Road to WrestleMania X8 | mid (15/26) | bass (21/26) | high (11/26) | perc (24/26) |
| WWE - Survivor Series | mid (22/29) | bass (27/29) | mid (19/29) | perc (27/29) |
| WWF Road to Wrestlemania | mid (14/31) | bass (27/31) | mid (15/31) | perc (23/31) |

## Shared PCM recordings

Across the Natsume games, **357** distinct recordings were heard. **60** of them occur in two or more games (the most widely used one in 13 games). Identical sample data, or the same length within 0.5% with matching envelope and spectrum, counts as the same recording.

| Natsume game | recordings heard | shared with other Natsume games | share |
| --- | --- | --- | --- |
| Angelique | 29 | 18 | 62% |
| Buffy the Vampire Slayer - Wrath of the Darkhul King | 29 | 7 | 24% |
| Family Tennis Advance | 35 | 10 | 29% |
| Hachiemon | 28 | 6 | 21% |
| Harukanaru Toki no Naka de | 31 | 7 | 23% |
| Keitai Denjuu Telefang 2 | 37 | 15 | 40% |
| Kidou Senshi Gundam Seed Destiny | 42 | 8 | 19% |
| Medabots AX | 24 | 23 | 96% |
| Medarot G | 24 | 23 | 96% |
| Medarot Navi | 24 | 13 | 54% |
| Mobile Suit Gundam Seed Battle Assault | 7 | 7 | 100% |
| Monsters Inc. | 17 | 9 | 53% |
| Power Rangers - Dino Thunder | 20 | 5 | 25% |
| Power Rangers Ninja Storm | 19 | 2 | 10% |
| Power Rangers SPD | 8 | 2 | 25% |
| Power Rangers Wild Force | 15 | 1 | 7% |
| Samurai Deeper Kyo | 12 | 2 | 17% |
| WWE - Road to WrestleMania X8 | 31 | 10 | 32% |
| WWE - Survivor Series | 27 | 9 | 33% |
| WWF Road to Wrestlemania | 26 | 11 | 42% |

Most shared pairs: Medabots AX + Medarot G (23); Angelique + Keitai Denjuu Telefang 2 (13); Medarot Navi + WWF Road to Wrestlemania (10); Angelique + Medarot Navi (9); Medarot Navi + Monsters Inc. (9); Angelique + WWF Road to Wrestlemania (8); Keitai Denjuu Telefang 2 + Medarot Navi (8); Keitai Denjuu Telefang 2 + WWF Road to Wrestlemania (8); Angelique + Medabots AX (7); Angelique + Medarot G (7); Kidou Senshi Gundam Seed Destiny + Mobile Suit Gundam Seed Battle Assault (7); Monsters Inc. + WWF Road to Wrestlemania (7); Angelique + Family Tennis Advance (6); Angelique + Monsters Inc. (6); Family Tennis Advance + Keitai Denjuu Telefang 2 (6).

For an MP2000 game the same measure is the share of its recordings that also occur in other games by the same developer. MP2000 games with recordings identical to ones in Natsume games: none.

## Driver catalog cross-check

1010 joshw sets with a GSF lib; 902 matched to a catalog entry by title. For 891 the catalog's driver agrees with the lib (MP2000 when MP2000's `Smsh` SoundInfo id is in the code, something else when it is not). 11 disagree:

| set | catalog says | `Smsh` in lib | MP2000 SoundInfo live in measured songs | also reported as MP2000 by you |
| --- | --- | --- | --- | --- |
| Dr. Seuss' The Cat in the Hat [The Cat in the Hat] | GAX Sound Engine | True | 100% | yes |
| Droopy's Tennis Open | Bit Managers | True | 100% | yes |
| Inspector Gadget Racing | Bit Managers | True | 100% | yes |
| Kim Possible - Revenge of Monkey Fist [Kim Possible] | GAX Sound Engine | True | 100% | yes |
| Legend of Spyro, The - The Eternal Night | Krawall | True | 0% |  |
| Mario & Luigi - Superstar Saga [Mario & Luigi RPG] | MP2000 screen | False | – |  |
| Metroid - Zero Mission | MP2000 screen | False | – |  |
| Metroid Fusion | MP2000 screen | False | – |  |
| Smurfs, The - The Revenge of the Smurfs | Bit Managers | True | 100% | yes |
| Spy Kids Challenger | GAX Sound Engine | True | 100% |  |
| Wario Ware - Twisted! [Mawaru Made in Wario] | MP2000 screen | False | – |  |

Reading the table: where `Smsh` is in the lib and MP2000 is live in the measured songs, the game plays its music through MP2000 whatever the catalog says. Where the catalog says "MP2000 screen" and `Smsh` is absent, the game uses a driver without the standard MP2000 SoundInfo id; those games are not in the comparison.

MP2000 code present but not playing the music in most measured songs (only songs where MP2000 is live are compared): Dungeons & Dragons - Eye of the Beholder (0% live); Legend of Spyro, The - The Eternal Night (0% live); Legend of Zelda, The - A Link to the Past [Zelda no Densetsu - Kamigami no Triforce + Yotsu no Tsurugi] (42% live).

## Method

* **Per song:** PSG notes start when a channel starts sounding, its level jumps up (re-trigger) or its pitch moves by ¾ semitone or more. ADSR is read from the per-frame envelope level of each note: attack = frames to 95% of the peak; sustain = the longest flat stretch after the peak; decay = frames from peak to that stretch; release = frames after it (MP2000 PCM: frames after the key-off flag). Role: noise = percussion; tone channels by median pitch (bass below E3, mid to G4, high above).
* **Wave channel:** the 32 (or 64) nibbles playing each frame, reduced to one period (a buffer holding the waveform twice counts once, an octave up), rotated so the fundamental starts at a rising zero, unit RMS, averaged over every frame it sounds.
* **Loudness:** PSG per channel from the hardware state (envelope level × NR50 master × PSG ratio, wave scaled by its waveform RMS) as dB of one full-scale square; PSG and PCM output levels in dBFS from the two separate renders (DirectSound only, PSG only), "while playing" = 100 ms blocks above −60 dBFS.
* **PCM samples:** MP2000 from each DirectSound channel's WaveData (loop flag, loop start, size, rate = freq/1024, i.e. the rate at key 60); Natsume from the 16-byte header before the data the DMA streams (size, rate, root, loop flag, loop start). Drum = not looping and no clear period (autocorrelation peak after the first zero crossing below 0.5). Sample rate = the sample's own rate; playback rate = what it actually played at.
* **Per game:** median over its songs. **Natsume profile:** mean over the Natsume games; spread = their standard deviation.
* **Distance:** per measure |game − Natsume| ÷ max(a fixed "clearly different" step, the Natsume spread), capped at 5. A measure Natsume has and the game lacks (a PSG channel it never uses) counts 5. Category = RMS of its measures; overall = mean of the 11 categories. Steps: 0.1–0.15 for shares of time/notes, ¼ octave for rates, ½ octave for pitch, 1–2 frames for envelope times, 0.12 for sustain levels, 3 dB for levels.
* Some Natsume traits no MP2000 game can share (each FIFO streamed straight from ROM on its own timer, retuned per note). They count the same for every MP2000 game, so they raise every hardware distance equally and do not change the order.
* Nothing here contains ROM data, samples or audio; the scripts read GSF sets you supply.
