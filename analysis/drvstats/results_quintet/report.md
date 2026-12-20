# Which MP2000 game is closest to the Quintet ("Ochiai") GBA sound driver?

**Mega Man Battle Network [Battle Network Rockman EXE]** (2001, Capcom Production Studio 2) is the closest of 764 MP2000 games, overall distance **1.08**. Next: Mega Man Battle Network 5 - Team Proto Man [Rockman EXE 5 - Team of Blues] (2004) 1.22; Mega Man Battle Network 3 White [Battle Network Rockman EXE 3] (2002) 1.32; Mega Man Battle Network 6 - Cybeast Gregar [Rockman EXE 6 - Dennoujuu Gregar] (2005) 1.39; Klonoa Heroes - Densetsu no Star Medal (2002) 1.40.

Distances are in units of "clearly different" (see *Method*): 0 is identical to the Quintet average, 1 is one clear step away, 5 is the cap. For reference, the Quintet games themselves sit at 0.34–0.95 from their own average.

Closest game per category:

| category | closest MP2000 game | distance | runner-up |
| --- | --- | --- | --- |
| Hardware handling | Ochaken no Heya (2003) | 2.65 | Onmyou Taisenki - Zeroshiki 2.73 |
| PSG channel use | Gadget Racers [Choro Q Advance] [Penny Racers] (2001) | 0.91 | Rockman EXE 4.5 - Real Operation 0.93 |
| PSG ADSR per channel | Mega Man Battle Network [Battle Network Rockman EXE] (2001) | 0.93 | Puku Puku Tennen Kairanban - Youkoso! Illusion Land he 0.96 |
| Wave-channel shape | Duel Masters (2003) | 0.30 | Legendz - Yomigaeru Shiren no Shima 1.31 |
| PSG loudness | Game & Watch Gallery 4 [Game & Watch Gallery Advance] (2002) | 0.45 | Mega Man Battle Network [Battle Network Rockman EXE] 0.46 |
| PCM recordings shared between games | Klonoa 2 - Dream Champ Tournament [Kaze no Klonoa G2 - Dream Champ Tournament] (2002) | 0.09 | Mega Man Battle Network 4 - Red Sun [Rockman EXE 4 Tournament - Red Sun] 0.16 |
| PCM loop patterns | Mega Man Battle Network 2 [Battle Network Rockman EXE 2] (2001) | 0.45 | Mega Man Battle Network [Battle Network Rockman EXE] 0.50 |
| PCM ADSR | Whistle! - Dai-37-kai Tokyo-to Chuugakkou Sougou Taiiku Soccer Taikai (2003) | 0.05 | Sanrio Puroland - All Characters 0.07 |
| PCM channel use | Guilty Gear X - Advance Edition (2002) | 0.29 | Mr. Driller A - Fushigi na Pacteria 0.53 |
| PCM loudness | Hot Wheels - World Race (2003) | 0.26 | Final Fight One 0.38 |
| PCM sample rate | Super Street Fighter II Turbo Revival [Super Street Fighter II X Revival] (2001) | 0.71 | Klonoa Heroes - Densetsu no Star Medal 0.78 |

## Data

* **Quintet driver:** 13 games, 381 songs. Each game counts once in the average, whatever its number of songs: Blender Bros., Bouken Yuuki Pluster World - Densetsu no Plust Gate EX, Bouken Yuuki Pluster World - Pluston GP, Doubutsu-jima no Chobigurumi, Gachasute! Dino Device - Red, Legend of Dynamic Goushouden - Houkai no Rondo, Magical Houshin, Robopon 2 [Robot Poncots 2], Super Robot Taisen A, Super Robot Taisen D, Super Robot Taisen J, Super Robot Taisen R, SutaKomi - Star Communicator.
* **MP2000:** 764 games, 8111 songs (up to 12 BGM tracks per game, spread over its track list; tracks of 25 s or more; the first 120 s of each).
* Every song was played on the mGBA core (`tools/gsf2wav`) twice: DirectSound only with a per-frame log (`--deep`: sound registers, PSG state, DMA source addresses, FIFO levels, MP2000 SoundInfo and all channel structs), then PSG only. Everything below is measured from those runs.

The Quintet games are the 13 JoshW sets of games the driver catalog lists as Quintet (Robopon 2 under its Japanese title, Robot Poncots 2; Super Robot Taisen D's [tagged] duplicate set dropped). A fingerprint of the executed driver code finds the same driver in all 13 and in none of the other JoshW sets that do not use MP2000.

## Overall ranking (top 40)

| # | game | year | developer | songs | overall | Hardware handling | PSG channel use | PSG ADSR | Wave-channel shape | PSG loudness | Shared PCM recordings | PCM loop patterns | PCM ADSR | PCM channel use | PCM loudness | PCM sample rate | recordings shared with Quintet games |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Mega Man Battle Network [Battle Network Rockman EXE] | 2001 | Capcom Production Studio 2 | 12 | **1.08** | 2.93 | 1.12 | 0.93 | 1.90 | 0.46 | 0.50 | 0.50 | 0.47 | 1.43 | 0.52 | 1.12 | 0 |
| 2 | Mega Man Battle Network 5 - Team Proto Man [Rockman EXE 5 - Team of Blues] | 2004 | Capcom Production Studio 2 | 12 | **1.22** | 3.04 | 0.94 | 1.04 | 1.76 | 1.11 | 0.28 | 0.64 | 0.50 | 2.16 | 0.82 | 1.10 | 0 |
| 3 | Mega Man Battle Network 3 White [Battle Network Rockman EXE 3] | 2002 | Capcom Production Studio 2 | 12 | **1.32** | 2.98 | 1.07 | 1.14 | 1.93 | 1.29 | 0.27 | 0.60 | 2.03 | 1.52 | 0.55 | 1.13 | 0 |
| 4 | Mega Man Battle Network 6 - Cybeast Gregar [Rockman EXE 6 - Dennoujuu Gregar] | 2005 | Capcom Production Studio 2 | 12 | **1.39** | 2.94 | 1.13 | 1.18 | 1.89 | 1.19 | 0.83 | 0.62 | 1.88 | 1.64 | 0.81 | 1.12 | 0 |
| 5 | Klonoa Heroes - Densetsu no Star Medal | 2002 | Namco | 12 | **1.40** | 3.48 | 1.55 | 1.12 | 1.62 | 1.32 | 1.51 | 0.97 | 1.40 | 1.07 | 0.63 | 0.78 | 0 |
| 6 | Rockman EXE 4.5 - Real Operation | 2004 | Capcom Production Studio 2 | 12 | **1.45** | 3.13 | 0.93 | 1.00 | 1.83 | 1.50 | 0.65 | 1.54 | 1.45 | 1.94 | 0.85 | 1.13 | 0 |
| 7 | Mega Man Battle Network 2 [Battle Network Rockman EXE 2] | 2001 | Capcom Production Studio 2 | 12 | **1.46** | 2.94 | 1.13 | 1.12 | 1.82 | 1.37 | 0.86 | 0.45 | 2.46 | 2.33 | 0.45 | 1.14 | 0 |
| 8 | Sonic Advance | 2001 | Sonic Team, Dimps | 12 | **1.49** | 3.16 | 1.68 | 1.05 | 1.54 | 1.39 | 0.39 | 1.63 | 0.91 | 2.76 | 0.72 | 1.20 | 0 |
| 9 | Final Fight One | 2001 | Capcom Production Studio 3 | 12 | **1.52** | 3.24 | 1.45 | 1.30 | 1.70 | 1.83 | 1.39 | 1.63 | 0.20 | 1.77 | 0.38 | 1.86 | 0 |
| 10 | Guilty Gear X - Advance Edition | 2002 | Arc System Works | 12 | **1.53** | 3.14 | 1.55 | 1.21 | 1.87 | 1.05 | 2.36 | 2.21 | 0.19 | 0.29 | 0.96 | 2.04 | 0 |
| 11 | Mega Man Battle Network 4 - Red Sun [Rockman EXE 4 Tournament - Red Sun] | 2003 | Capcom Production Studio 2 | 12 | **1.54** | 3.03 | 1.17 | 1.29 | 2.10 | 1.17 | 0.16 | 1.74 | 1.39 | 2.71 | 1.02 | 1.14 | 0 |
| 12 | Summon Night - Craft Sword Monogatari - Hajimari no Ishi | 2005 | Flight-Plan | 12 | **1.63** | 2.92 | 1.21 | 1.27 | 1.71 | 1.30 | 1.26 | 1.82 | 1.19 | 2.22 | 0.64 | 2.36 | 0 |
| 13 | Summon Night - Swordcraft Story [Summon Night - Craft Sword Monogatari] | 2003 | Flight-Plan | 12 | **1.66** | 2.97 | 1.39 | 1.25 | 1.68 | 1.13 | 0.84 | 2.10 | 0.10 | 2.95 | 1.26 | 2.52 | 0 |
| 14 | Sonic Advance 2 | 2002 | Sonic Team, Dimps | 12 | **1.67** | 3.02 | 1.43 | 1.23 | 1.96 | 2.02 | 1.88 | 1.65 | 0.71 | 2.66 | 0.63 | 1.15 | 0 |
| 15 | King of Fighters EX, The - Neo Blood | 2002 | Artoon | 11 | **1.67** | 3.16 | 1.64 | 0.97 | 1.92 | 1.40 | 1.43 | 2.10 | 0.81 | 1.13 | 0.87 | 2.94 | 0 |
| 16 | Hot Wheels - World Race | 2003 | Climax Group | 6 | **1.67** | 3.19 | 1.75 | 1.44 | 1.93 | 2.02 | 1.87 | 1.97 | 0.70 | 0.94 | 0.26 | 2.34 | 0 |
| 17 | Sonic Advance 3 | 2004 | Dimps | 12 | **1.68** | 3.04 | 1.71 | 1.32 | 2.05 | 2.21 | 1.78 | 0.93 | 0.57 | 2.76 | 0.91 | 1.15 | 0 |
| 18 | One Piece - Going Baseball Kaizoku Yakyuu | 2004 | Now Production | 12 | **1.68** | 3.28 | 1.82 | 0.97 | 1.75 | 2.06 | 0.91 | 2.41 | 0.08 | 1.84 | 1.54 | 1.78 | 0 |
| 19 | Vattroller X | 2004 | Ganbarion | 12 | **1.68** | 3.08 | 1.40 | 1.51 | 2.25 | 1.45 | 1.45 | 1.99 | 1.30 | 1.48 | 0.59 | 1.98 | 0 |
| 20 | Serious Sam Advance | 2004 | Climax Group | 12 | **1.70** | 3.22 | 1.32 | 1.04 | 2.35 | 1.29 | 1.48 | 1.09 | 0.47 | 2.25 | 1.15 | 3.01 | 0 |
| 21 | One Piece - Nanatsu Shima no Daihihou | 2002 | cavia | 12 | **1.73** | 3.14 | 1.96 | 1.19 | 1.61 | 1.75 | 1.39 | 1.72 | 1.29 | 2.92 | 0.92 | 1.13 | 0 |
| 22 | Nicktoons Racing | 2002 | Crawfish | 10 | **1.74** | 3.15 | 1.81 | 1.39 | 1.93 | 1.79 | 1.36 | 3.16 | 0.37 | 1.03 | 1.68 | 1.49 | 0 |
| 23 | Superman - Countdown to Apokolips | 2003 | Mistic | 12 | **1.75** | 3.27 | 1.78 | 1.13 | 1.93 | 1.86 | 2.03 | 2.00 | 1.14 | 1.01 | 1.61 | 1.44 | 0 |
| 24 | Sonic Pinball Party | 2003 | Sonic Team, Jupiter | 12 | **1.75** | 3.31 | 2.06 | 1.03 | 1.67 | 2.00 | 1.54 | 1.65 | 1.36 | 2.78 | 0.68 | 1.13 | 0 |
| 25 | Oriental Blue - Ao no Tengai | 2003 | Hudson | 12 | **1.76** | 3.35 | 1.31 | 1.16 | 1.38 | 1.65 | 1.17 | 2.14 | 0.63 | 2.05 | 1.15 | 3.33 | 0 |
| 26 | Billy Hatcher - Hyper Shoot | 2003 | Sonic Team | 1 | **1.77** | 3.04 | 2.02 | 1.41 | 1.98 | 2.20 | 2.90 | 1.69 | 0.24 | 2.15 | 0.70 | 1.13 | 0 |
| 27 | RPG Tsukuru Advance | 2003 | Enterbrain | 12 | **1.77** | 3.12 | 1.49 | 1.14 | 1.58 | 2.03 | 1.94 | 1.19 | 2.33 | 2.87 | 0.75 | 1.09 | 0 |
| 28 | Mr. Driller A - Fushigi na Pacteria | 2002 | Namco | 12 | **1.78** | 3.38 | 2.40 | 1.27 | 1.54 | 2.04 | 1.06 | 3.35 | 0.40 | 0.53 | 0.73 | 2.85 | 0 |
| 29 | No No No Puzzle Chailien | 2005 | Nintendo | 12 | **1.78** | 2.92 | 2.67 | 1.30 | 1.67 | 2.61 | 1.36 | 2.25 | 0.47 | 0.80 | 1.13 | 2.47 | 0 |
| 30 | NiGHTS Into Dreams - Score Attack | 2002 | Sonic Team | 1 | **1.79** | 3.27 | 1.90 | 1.79 | 2.24 | 1.58 | 1.83 | 1.57 | 1.31 | 2.55 | 0.55 | 1.13 | 0 |
| 31 | Kinniku Banzuke - Kongou-kun no Daibouken! | 2001 | KCE Studios | 12 | **1.79** | 3.41 | 1.83 | 0.98 | 3.34 | 1.60 | 1.39 | 2.31 | 0.20 | 1.65 | 1.17 | 1.85 | 0 |
| 32 | Street Fighter Alpha 3 [Street Fighter Zero 3 Upper] | 2002 | Capcom Production Studio 1 | 12 | **1.80** | 3.12 | 1.68 | 1.57 | 1.75 | 1.84 | 1.74 | 2.14 | 0.19 | 0.70 | 1.21 | 3.81 | 0 |
| 33 | Pinobee - Wings of Adventure [Pinobee no Daibouken - Quest of Heart] | 2001 | Artoon | 12 | **1.81** | 3.12 | 1.47 | 1.27 | 2.14 | 1.20 | 2.65 | 2.00 | 0.20 | 2.42 | 1.52 | 1.92 | 0 |
| 34 | Super Street Fighter II Turbo Revival [Super Street Fighter II X Revival] | 2001 | Capcom Production Studio 3 | 12 | **1.82** | 3.32 | 1.65 | 1.19 | 2.98 | 0.86 | 1.65 | 3.30 | 1.36 | 1.64 | 1.35 | 0.71 | 0 |
| 35 | Scan Hunter - Sennen Kaigyo wo Oe! | 2002 | PCCW Japan | 12 | **1.82** | 3.18 | 1.93 | 1.18 | 1.97 | 2.60 | 1.94 | 2.01 | 0.27 | 1.23 | 1.07 | 2.67 | 0 |
| 36 | Digimon - Battle Spirit 2 | 2003 | Dimps | 12 | **1.83** | 3.07 | 2.14 | 1.52 | 2.23 | 1.22 | 1.69 | 3.25 | 0.49 | 2.61 | 0.74 | 1.13 | 0 |
| 37 | Zatch Bell! - Electric Arena [Konjiki no Gashbell!! - Unare! Yuujou no Zakeru] | 2003 | Dimps | 12 | **1.83** | 3.12 | 3.07 | 1.32 | 1.92 | 3.34 | 0.20 | 1.78 | 0.38 | 1.43 | 2.33 | 1.23 | 0 |
| 38 | Granbo | 2001 | Capcom | 12 | **1.83** | 2.98 | 1.76 | 1.50 | 1.93 | 2.26 | 1.39 | 0.88 | 1.33 | 2.89 | 0.99 | 2.21 | 0 |
| 39 | Summon Night - Swordcraft Story 2 [Summon Night - Craft Sword Monogatari 2] | 2004 | Flight-Plan | 12 | **1.83** | 2.92 | 1.68 | 1.32 | 1.94 | 1.36 | 0.88 | 2.40 | 1.65 | 2.81 | 0.72 | 2.46 | 0 |
| 40 | Castlevania - Harmony of Dissonance [Castlevania - Byakuya no Concerto] | 2002 | KCE Tokyo | 12 | **1.83** | 3.12 | 1.15 | 1.08 | 1.91 | 1.72 | 1.74 | 3.13 | 1.55 | 1.36 | 1.10 | 2.30 | 0 |

The full list is in `ranking.csv`.

## The Quintet games against their own average

Each Quintet game against the Quintet average it is part of: how far the driver's own games spread, category by category.

| game | overall | Hardware handling | PSG channel use | PSG ADSR | Wave-channel shape | PSG loudness | Shared PCM recordings | PCM loop patterns | PCM ADSR | PCM channel use | PCM loudness | PCM sample rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Robopon 2 [Robot Poncots 2] | 0.34 | 0.27 | 0.26 | 0.37 | 0.25 | 0.42 | 0.43 | 0.39 | 0.27 | 0.23 | 0.14 | 0.73 |
| Blender Bros. | 0.35 | 0.14 | 0.30 | 0.55 | 0.14 | 0.41 | 0.38 | 0.34 | 0.14 | 0.58 | 0.24 | 0.64 |
| Doubutsu-jima no Chobigurumi | 0.38 | 0.29 | 0.40 | 0.63 | 0.21 | 0.35 | 0.15 | 0.59 | 0.12 | 0.53 | 0.32 | 0.59 |
| Super Robot Taisen R | 0.44 | 0.27 | 0.28 | 0.47 | 0.37 | 0.37 | 1.65 | 0.10 | 0.16 | 0.31 | 0.38 | 0.50 |
| Super Robot Taisen A | 0.47 | 0.38 | 0.29 | 0.61 | 0.35 | 0.40 | 1.28 | 0.13 | 0.10 | 0.62 | 0.53 | 0.54 |
| Super Robot Taisen J | 0.51 | 0.16 | 0.43 | 0.41 | 0.44 | 0.48 | 1.32 | 0.99 | 0.55 | 0.20 | 0.20 | 0.46 |
| Super Robot Taisen D | 0.55 | 0.47 | 0.55 | 0.70 | 0.96 | 0.27 | 0.78 | 1.06 | 0.36 | 0.22 | 0.19 | 0.54 |
| Magical Houshin | 0.58 | 0.42 | 0.51 | 0.58 | 0.25 | 0.46 | 0.48 | 0.99 | 0.56 | 1.01 | 0.26 | 0.89 |
| Bouken Yuuki Pluster World - Pluston GP | 0.60 | 0.78 | 0.40 | 0.62 | 0.25 | 0.52 | 0.96 | 0.60 | 0.23 | 0.97 | 0.51 | 0.78 |
| Bouken Yuuki Pluster World - Densetsu no Plust Gate EX | 0.75 | 0.45 | 0.62 | 0.91 | 0.10 | 1.03 | 0.61 | 0.97 | 0.41 | 1.09 | 1.34 | 0.74 |
| Gachasute! Dino Device - Red | 0.82 | 0.56 | 0.93 | 0.79 | 0.22 | 0.57 | 1.08 | 1.05 | 0.10 | 0.66 | 1.68 | 1.41 |
| SutaKomi - Star Communicator | 0.85 | 1.13 | 0.57 | 0.81 | 0.60 | 0.42 | 1.39 | 1.11 | 0.10 | 0.68 | 1.04 | 1.55 |
| Legend of Dynamic Goushouden - Houkai no Rondo | 0.95 | 0.52 | 0.97 | 1.21 | 0.66 | 1.36 | 1.16 | 0.69 | 0.49 | 1.02 | 1.52 | 0.86 |

## Quintet profile against MP2000, category by category

Quintet = mean of the 13 games (± their spread). MP2000 = median over all MP2000 games. Last column: Mega Man Battle Network [Battle Network Rockman EXE].

### Hardware handling

Closest: Ochaken no Heya 2.65, Onmyou Taisenki - Zeroshiki 2.73, Tekken Advance 2.73, Zettai Zetsumei Dangerous Jiisan - Shijou Saikyou no Dogeza 2.73, Zettai Zetsumei Dangerous Jiisan - Naki no 1-kai - Zettaifukujuu Violence Kouchou - Wagahai ga 1-ban Erainjai!! 2.73, SD Gundam Force 2.73, Steel Empire [Koutetsu Teikoku from HOT-B] 2.73, CIMA - The Enemy [Frontier Stories] 2.73, Pyuu to Fuku! Jaguar - Byoo to Deru! Megane-kun 2.76, Get Ride! Amdriver Shuggeki! Battle Party 2.76.

| measure | Quintet | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
| --- | --- | --- | --- | --- |
| DirectSound voices available (log2) | 2.0 | 0.00 | 8.0 | 4.0 |
| FIFOs at 100 % volume | 72% | 0.09 | 100% | 100% |
| FIFOs in use | 192% | 0.27 | 200% | 200% |
| FIFOs routed to both speakers | 82% | 0.10 | 0% | 0% |
| PCM from a RAM mix buffer | 0% | 0.00 | 100% | 100% |
| PCM output rate (octaves) | 9.8 kHz | 0.19 | 15.8 kHz | 10.5 kHz |
| PCM streamed by DMA straight from ROM | 100% | 0.00 | 0% | 0% |
| PSG master volume (NR50) | 100% | 0.00 | 100% | 100% |
| PSG notes using the hardware envelope | 7% | 0.07 | 33% | 14% |
| PSG/DirectSound mix ratio | 100% | 0.00 | 100% | 100% |
| SOUNDBIAS resolution setting | 1.15 | 0.53 | 1.00 | 1.00 |
| timer retunes per second (log2 1+n) | 8.2 | 0.27 | 0.0 | 0.0 |
| timers driving the FIFOs | 192% | 0.27 | 100% | 100% |

### PSG channel use

Closest: Gadget Racers [Choro Q Advance] [Penny Racers] 0.91, Rockman EXE 4.5 - Real Operation 0.93, Mega Man Battle Network 5 - Team Proto Man [Rockman EXE 5 - Team of Blues] 0.94, Pro Yakyuu Team wo Tsukurou! Advance 0.98, Mega Man Battle Network 3 White [Battle Network Rockman EXE 3] 1.07, Mega Man Battle Network [Battle Network Rockman EXE] 1.12, Mega Man Battle Network 6 - Cybeast Gregar [Rockman EXE 6 - Dennoujuu Gregar] 1.13, Mega Man Battle Network 2 [Battle Network Rockman EXE 2] 1.13, Castlevania - Harmony of Dissonance [Castlevania - Byakuya no Concerto] 1.15, Mega Man Battle Network 4 - Red Sun [Rockman EXE 4 Tournament - Red Sun] 1.17.

| measure | Quintet | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
| --- | --- | --- | --- | --- |
| PSG channels sounding at once | 3.12 | 0.13 | 0.00 | 3.19 |
| PSG channels used | 4.00 | 0.00 | 0.00 | 4.00 |
| noise: 7-bit mode | 10% | 0.08 | 0% | 0% |
| noise: centred | 100% | 0.01 | 100% | 100% |
| noise: clock settings (log2) | 6.6 | 0.17 | 1.0 | 2.4 |
| noise: notes per second (log2 1+n) | 11.1 | 0.26 | 4.4 | 4.1 |
| noise: role | perc 95% | 0.06 | – | perc 100% |
| noise: time sounding | 35% | 0.09 | 0% | 46% |
| square 1: centred | 63% | 0.19 | 100% | 23% |
| square 1: duty | 50% 41%, 25% 35%, 12.5% 16%, 75% 8% | 0.14 | – | 50% 50%, 75% 50% |
| square 1: median pitch (octaves) | C5 | 1.8 st | A4 | D5 |
| square 1: notes per second (log2 1+n) | 4.5 | 0.38 | 3.1 | 3.8 |
| square 1: role | high 81%, mid 19% | 0.08 | – | high 67%, bass 17%, mid 17% |
| square 1: sweep in use | 0% | 0.00 | 0% | 0% |
| square 1: time sounding | 94% | 0.03 | 0% | 88% |
| square 2: centred | 87% | 0.14 | 100% | 100% |
| square 2: duty | 50% 39%, 25% 39%, 12.5% 16%, 75% 7% | 0.16 | – | 50% 96% |
| square 2: median pitch (octaves) | C#5 | 3.4 st | G4 | D#5 |
| square 2: notes per second (log2 1+n) | 4.3 | 0.40 | 3.0 | 2.2 |
| square 2: role | high 81%, mid 19% | 0.16 | – | high 100% |
| square 2: time sounding | 94% | 0.03 | 0% | 73% |
| wave: centred | 100% | 0.00 | 100% | 100% |
| wave: median pitch (octaves) | E2 | 6.3 st | A2 | G#2 |
| wave: notes per second (log2 1+n) | 3.4 | 0.33 | 2.8 | 3.5 |
| wave: role | bass 86%, mid 8%, high 5% | 0.15 | – | bass 83%, high 17% |
| wave: time sounding | 94% | 0.06 | 0% | 92% |

### PSG ADSR

Closest: Mega Man Battle Network [Battle Network Rockman EXE] 0.93, Puku Puku Tennen Kairanban - Youkoso! Illusion Land he 0.96, Atelier Marie, Elie & Anis - Soyokaze kara no Dengon 0.96, One Piece - Going Baseball Kaizoku Yakyuu 0.97, King of Fighters EX, The - Neo Blood 0.97, Kinniku Banzuke - Kongou-kun no Daibouken! 0.98, Rockman EXE 4.5 - Real Operation 1.00, Wanko Mix - Chiwanko World 1.02, Sonic Pinball Party 1.03, Mr. Driller 2 1.03.

| measure | Quintet | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
| --- | --- | --- | --- | --- |
| noise: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| noise: decay (frames) | 2.42 | 1.09 | 1.00 | 2.00 |
| noise: envelope type | decay-sustain 64%, flat 36% | 0.11 | – | decay-sustain 51%, flat 49% |
| noise: note length (log2 frames) | 8 | 0.54 | 3 | 4 |
| noise: peak level (of 15) | 0.27 | 0.06 | 0.13 | 0.23 |
| noise: release (frames) | 0.64 | 0.43 | 0.00 | 1.28 |
| noise: sustain (of peak) | 64% | 0.11 | 72% | 67% |
| square 1: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| square 1: decay (frames) | 1.35 | 1.63 | 0.00 | 0.00 |
| square 1: envelope type | decay-sustain 51%, flat 48% | 0.18 | – | flat 88%, decay-sustain 11% |
| square 1: note length (log2 frames) | 10 | 0.40 | 9 | 10 |
| square 1: peak level (of 15) | 0.34 | 0.12 | 0.18 | 0.29 |
| square 1: release (frames) | 1.68 | 1.28 | 0.28 | 3.43 |
| square 1: sustain (of peak) | 83% | 0.09 | 98% | 96% |
| square 2: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| square 2: decay (frames) | 0.81 | 0.77 | 0.00 | 0.00 |
| square 2: envelope type | decay-sustain 51%, flat 49% | 0.18 | – | flat 58%, decay-sustain 42% |
| square 2: note length (log2 frames) | 10 | 0.40 | 9 | 14 |
| square 2: peak level (of 15) | 0.40 | 0.05 | 0.17 | 0.40 |
| square 2: release (frames) | 2.00 | 1.48 | 0.41 | 3.69 |
| square 2: sustain (of peak) | 85% | 0.08 | 98% | 86% |
| wave: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| wave: decay (frames) | 0.54 | 0.50 | 0.00 | 0.00 |
| wave: envelope type | decay-sustain 50%, flat 50% | 0.16 | – | flat 88%, decay-sustain 12% |
| wave: note length (log2 frames) | 14 | 0.42 | 10 | 12 |
| wave: peak level (of 15) | 0.65 | 0.10 | 0.40 | 0.40 |
| wave: release (frames) | 1.83 | 0.67 | 0.00 | 3.47 |
| wave: sustain (of peak) | 78% | 0.13 | 100% | 95% |

### Wave-channel shape

Closest: Duel Masters 0.30, Legendz - Yomigaeru Shiren no Shima 1.31, Croket! 3 - Granyuu Oukoku no Nazo 1.35, Oriental Blue - Ao no Tengai 1.38, Puyo Pop Fever [Puyo Puyo Fever] 1.43, Gyakuten Saiban 1.45, Puzzle League [Panel de Pon] [Multiboot] 1.51, Legendz - Sign of Necrom 1.51, GT Advance 2 - Rally Racing [Advance Rally] 1.53, Mr. Driller A - Fushigi na Pacteria 1.54.

| measure | Quintet | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
| --- | --- | --- | --- | --- |
| distinct waveforms per song (log2) | 1.0 | 0.00 | 1.0 | 1.0 |

Quintet's average wave-channel waveform (one period, phase-aligned, unit RMS) and its harmonics 1–8: 0.69, 0.23, 0.12, 0.15, 0.35, 0.11, 0.21, 0.12. `wave_shapes.png` plots it against the closest games.

### PSG loudness

Closest: Game & Watch Gallery 4 [Game & Watch Gallery Advance] 0.45, Mega Man Battle Network [Battle Network Rockman EXE] 0.46, Puku Puku Tennen Kairanban 0.85, Super Street Fighter II Turbo Revival [Super Street Fighter II X Revival] 0.86, World Advance Soccer - Shouri he no Michi 0.88, Road Trip - Shifting Gears [Choro Q Advance 2] [Gadget Racers] 0.91, Jurassic Park III - Park Builder [Jurassic Park III - Kyouryuu ni Ai ni Ikou!] 0.97, Gensou Suikoden - Card Stories 0.98, Naruto - Ninja Council [Naruto - Ninjutsu Zenkai! Saikyou Ninja Daikesshuu] 1.02, Shiren Monsters Netsal 1.03.

| measure | Quintet | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
| --- | --- | --- | --- | --- |
| PSG output while playing (dBFS) | -25.5 | 1.46 | -34.3 | -26.5 |
| PSG total, model (dB) | -3.3 | 1.41 | -12.6 | -4.5 |
| noise: level while sounding (dB) | -10.6 | 1.95 | -17.3 | -11.5 |
| noise: share of PSG power | 7% | 0.03 | 0% | 8% |
| square 1: level while sounding (dB) | -9.3 | 2.45 | -14.4 | -10.2 |
| square 1: share of PSG power | 25% | 0.09 | 25% | 21% |
| square 2: level while sounding (dB) | -7.6 | 0.95 | -15.0 | -7.5 |
| square 2: share of PSG power | 35% | 0.05 | 21% | 27% |
| wave: level while sounding (dB) | -7.8 | 0.99 | -12.0 | -7.6 |
| wave: share of PSG power | 33% | 0.06 | 26% | 39% |

### Shared PCM recordings

Closest: Klonoa 2 - Dream Champ Tournament [Kaze no Klonoa G2 - Dream Champ Tournament] 0.09, Mega Man Battle Network 4 - Red Sun [Rockman EXE 4 Tournament - Red Sun] 0.16, Shin Megami Tensei 0.16, Power Pro Kun Pocket 3 0.17, Youkaidou 0.17, Zatch Bell! - Electric Arena [Konjiki no Gashbell!! - Unare! Yuujou no Zakeru] 0.20, Open Season 0.23, Mega Man Battle Network 3 White [Battle Network Rockman EXE 3] 0.27, Domo-kun no Fushigi TV 0.28, Cinnamon Game Series 3 - Fuwafuwa Daibouken 0.28.

| measure | Quintet | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
| --- | --- | --- | --- | --- |
| distinct recordings heard (log2) | 32.5 | 0.75 | 27.0 | 31.0 |
| recordings shared with the same developer's other games | 40% | 0.20 | 0% | 26% |

### PCM loop patterns

Closest: Mega Man Battle Network 2 [Battle Network Rockman EXE 2] 0.45, Mega Man Battle Network [Battle Network Rockman EXE] 0.50, Mega Man Battle Network 3 White [Battle Network Rockman EXE 3] 0.60, Mega Man Battle Network 6 - Cybeast Gregar [Rockman EXE 6 - Dennoujuu Gregar] 0.62, Mega Man Battle Network 5 - Team Proto Man [Rockman EXE 5 - Team of Blues] 0.64, Granbo 0.88, Tweety and the Magic Gems [Tweety to Hearty Party] 0.92, Sonic Advance 3 0.93, Advance Guardian Heroes 0.95, Klonoa Heroes - Densetsu no Star Medal 0.97.

| measure | Quintet | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
| --- | --- | --- | --- | --- |
| all notes on a looping sample | 37% | 0.20 | 59% | 40% |
| drum samples: notes on a looping sample | 0% | 0.00 | 0% | 0% |
| drum samples: sample length (log2 ms) | 233 ms | 0.51 | 185 ms | 210 ms |
| melodic samples: notes on a looping sample | 58% | 0.27 | 83% | 92% |
| melodic samples: sample length (log2 ms) | 316 ms | 0.42 | 548 ms | 283 ms |
| melodic: loop length (log2 ms) | 225 ms | 0.36 | 191 ms | 243 ms |
| melodic: loop start (of sample) | 6% | 0.09 | 60% | 2% |
| melodic: loops under 50 ms | 0% | 0.00 | 2% | 0% |

### PCM ADSR

Closest: Whistle! - Dai-37-kai Tokyo-to Chuugakkou Sougou Taiiku Soccer Taikai 0.05, Sanrio Puroland - All Characters 0.07, Ojarumaru - Gekkou Machi Sanpo de Ojaru 0.07, Gunstar Super Heroes [Gunstar Future Heroes] 0.08, One Piece - Going Baseball Kaizoku Yakyuu 0.08, Star Wars Trilogy - Apprentice of the Force 0.09, Paperboy, Rampage 0.10, Amazing Virtual Sea Monkeys, The [Prototype] 0.10, Hajime no Ippo - The Fighting! 0.10, Matchbox Missions - Air, Land and Sea Rescue 0.10.

| measure | Quintet | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
| --- | --- | --- | --- | --- |
| drum samples: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| drum samples: decay (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| drum samples: envelope type | flat 100% | 0.00 | – | flat 100% |
| drum samples: note length (log2 frames) | 6 | 0.57 | 8 | 8 |
| drum samples: release (frames) | 0.00 | 0.00 | 0.00 | 1.50 |
| drum samples: sustain (of peak) | 100% | 0.00 | 100% | 100% |
| melodic samples: attack (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| melodic samples: decay (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| melodic samples: envelope type | flat 100% | 0.00 | – | flat 92%, decay-sustain 8% |
| melodic samples: note length (log2 frames) | 8 | 0.25 | 15 | 11 |
| melodic samples: release (frames) | 0.00 | 0.00 | 4.74 | 0.84 |
| melodic samples: sustain (of peak) | 100% | 0.00 | 100% | 100% |

### PCM channel use

Closest: Guilty Gear X - Advance Edition 0.29, Mr. Driller A - Fushigi na Pacteria 0.53, Momotarou Matsuri 0.57, Tweety and the Magic Gems [Tweety to Hearty Party] 0.66, Street Fighter Alpha 3 [Street Fighter Zero 3 Upper] 0.70, Goemon New Age Shutsudou! 0.79, No No No Puzzle Chailien 0.80, Kotoba no Puzzle - Mojipittan Advance 0.82, Amazing Virtual Sea Monkeys, The [Prototype] 0.85, Shikakui Atama wo Marukusuru Advance - Kokugo, Sansuu, Shakai, Rika 0.89.

| measure | Quintet | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
| --- | --- | --- | --- | --- |
| PCM notes that are drums | 21% | 0.13 | 22% | 45% |
| PCM voices sounding at once | 1.44 | 0.26 | 4.15 | 2.14 |
| drum samples: notes per second (log2 1+n) | 3.0 | 0.22 | 3.7 | 3.5 |
| melodic samples: notes per second (log2 1+n) | 6.6 | 0.20 | 10.0 | 4.4 |
| time with 2+ PCM voices | 50% | 0.24 | 97% | 71% |
| time with 3+ PCM voices | 0% | 0.00 | 88% | 27% |
| time with any PCM | 95% | 0.05 | 100% | 95% |

### PCM loudness

Closest: Hot Wheels - World Race 0.26, Final Fight One 0.38, Mega Man Battle Network 2 [Battle Network Rockman EXE 2] 0.45, Mega Man Battle Network [Battle Network Rockman EXE] 0.52, Mega Man Battle Network 3 White [Battle Network Rockman EXE 3] 0.55, NiGHTS Into Dreams - Score Attack 0.55, Shiren Monsters Netsal 0.56, Tiny Chao Garden 0.58, Vattroller X 0.59, Black Black 0.59.

| measure | Quintet | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
| --- | --- | --- | --- | --- |
| PCM loudness range (dB) | 12.7 | 3.18 | 7.7 | 14.1 |
| PCM output overall (dBFS) | -28.2 | 2.77 | -28.2 | -26.6 |
| PCM output while playing (dBFS) | -28.0 | 2.65 | -28.1 | -26.6 |
| PCM peak (dBFS) | -10.7 | 1.71 | -12.6 | -11.5 |
| PSG minus PCM level (dB) | 2.3 | 2.15 | -5.4 | -0.1 |

### PCM sample rate

Closest: Super Street Fighter II Turbo Revival [Super Street Fighter II X Revival] 0.71, Klonoa Heroes - Densetsu no Star Medal 0.78, Lunar Legend 0.91, Woody Woodpecker in Crazy Castle 5 0.91, Pac-Man Pinball Advance 0.93, Slot! Pro Advance - Takarabune & Ooedo Sakura Fubuki 2 0.93, Double Dragon Advance 0.96, Around the World in 80 Days 0.97, Mr. Driller 2 1.05, Revenge of Shinobi, The 1.05.

| measure | Quintet | ± | MP2000 median | Mega Man Battle Network [Battle Network Rockman EXE] |
| --- | --- | --- | --- | --- |
| all notes: sample rate (octaves) | 9.1 kHz | 0.30 | 14.0 kHz | 10.5 kHz |
| all notes: spread of sample rates (IQR, octaves) | 0.35 | 0.21 | 0.21 | 0.00 |
| distinct recordings at 16 kHz or more | 2% | 0.08 | 20% | 0% |
| distinct recordings: median sample rate (octaves) | 9.1 kHz | 0.20 | 14.7 kHz | 10.5 kHz |
| drum samples: playback rate (octaves) | 7.2 kHz | 0.21 | 15.8 kHz | 10.5 kHz |
| drum samples: sample rate (octaves) | 7.7 kHz | 0.28 | 15.8 kHz | 10.5 kHz |
| drum samples: spread of sample rates (IQR, octaves) | 0.34 | 0.20 | 0.00 | 0.00 |
| melodic samples: playback rate (octaves) | 10.7 kHz | 0.22 | 15.8 kHz | 10.5 kHz |
| melodic samples: sample rate (octaves) | 9.6 kHz | 0.45 | 13.4 kHz | 10.5 kHz |
| melodic samples: spread of sample rates (IQR, octaves) | 0.14 | 0.16 | 0.07 | 0.21 |

## Quintet: how the two PCM channels are used

Each FIFO is one voice: the driver points DMA 1 (FIFO A) or DMA 2 (FIFO B) at the sample in ROM and sets that FIFO's timer to the pitch. There is no software mixer and no PCM volume envelope beyond the 50 %/100 % FIFO setting. Game averages:

| FIFO | notes/s | drum notes | notes on looping samples | sample rate | playback rate | time busy |
| --- | --- | --- | --- | --- | --- | --- |
| A | 4.2 | 48% | 17% | 8.6 kHz | 8.8 kHz | 70% |
| B | 5.0 | 2% | 48% | 10.1 kHz | 10.4 kHz | 85% |

PSG roles per Quintet game (most common role of each channel over its songs):

| game | square 1 | square 2 | wave | noise |
| --- | --- | --- | --- | --- |
| Blender Bros. | high (17/18) | high (18/18) | bass (16/18) | perc (18/18) |
| Bouken Yuuki Pluster World - Densetsu no Plust Gate EX | high (33/46) | mid (26/46) | bass (36/46) | perc (45/46) |
| Bouken Yuuki Pluster World - Pluston GP | high (18/20) | high (19/20) | bass (20/20) | perc (20/20) |
| Doubutsu-jima no Chobigurumi | high (11/15) | high (15/15) | bass (15/15) | perc (15/15) |
| Gachasute! Dino Device - Red | high (18/20) | high (16/20) | bass (15/20) | perc (18/20) |
| Legend of Dynamic Goushouden - Houkai no Rondo | high (19/25) | mid (15/25) | bass (11/25) | perc (25/25) |
| Magical Houshin | high (15/24) | high (18/24) | bass (21/24) | perc (18/24) |
| Robopon 2 [Robot Poncots 2] | high (26/32) | high (28/32) | bass (25/32) | perc (28/32) |
| Super Robot Taisen A | high (28/34) | high (33/34) | bass (34/34) | perc (34/34) |
| Super Robot Taisen D | high (35/43) | high (30/43) | bass (43/43) | perc (43/43) |
| Super Robot Taisen J | high (39/48) | high (41/48) | bass (47/48) | perc (47/48) |
| Super Robot Taisen R | high (27/38) | high (30/38) | bass (38/38) | perc (38/38) |
| SutaKomi - Star Communicator | high (17/18) | high (18/18) | bass (13/18) | perc (16/18) |

## Shared PCM recordings

Across the Quintet games, **340** distinct recordings were heard. **59** of them occur in two or more games (the most widely used one in 11 games). Identical sample data, or the same length within 0.5% with matching envelope and spectrum, counts as the same recording.

| Quintet game | recordings heard | shared with other Quintet games | share |
| --- | --- | --- | --- |
| Blender Bros. | 25 | 11 | 44% |
| Bouken Yuuki Pluster World - Densetsu no Plust Gate EX | 22 | 7 | 32% |
| Bouken Yuuki Pluster World - Pluston GP | 19 | 11 | 58% |
| Doubutsu-jima no Chobigurumi | 36 | 15 | 42% |
| Gachasute! Dino Device - Red | 15 | 5 | 33% |
| Legend of Dynamic Goushouden - Houkai no Rondo | 14 | 5 | 36% |
| Magical Houshin | 34 | 9 | 26% |
| Robopon 2 [Robot Poncots 2] | 44 | 16 | 36% |
| Super Robot Taisen A | 51 | 37 | 72% |
| Super Robot Taisen D | 53 | 15 | 28% |
| Super Robot Taisen J | 83 | 25 | 30% |
| Super Robot Taisen R | 54 | 45 | 83% |
| SutaKomi - Star Communicator | 32 | 0 | 0% |

Most shared pairs: Super Robot Taisen A + Super Robot Taisen R (35); Super Robot Taisen J + Super Robot Taisen R (23); Super Robot Taisen A + Super Robot Taisen J (18); Super Robot Taisen D + Super Robot Taisen R (14); Super Robot Taisen D + Super Robot Taisen J (12); Super Robot Taisen A + Super Robot Taisen D (11); Bouken Yuuki Pluster World - Pluston GP + Robopon 2 [Robot Poncots 2] (8); Doubutsu-jima no Chobigurumi + Robopon 2 [Robot Poncots 2] (8); Robopon 2 [Robot Poncots 2] + Super Robot Taisen R (8); Blender Bros. + Bouken Yuuki Pluster World - Pluston GP (7); Blender Bros. + Robopon 2 [Robot Poncots 2] (7); Bouken Yuuki Pluster World - Pluston GP + Magical Houshin (7); Doubutsu-jima no Chobigurumi + Super Robot Taisen R (7); Blender Bros. + Super Robot Taisen A (6); Blender Bros. + Super Robot Taisen R (6).

For an MP2000 game the same measure is the share of its recordings that also occur in other games by the same developer. MP2000 games with recordings identical to ones in Quintet games: none.

## Method

* **Per song:** PSG notes start when a channel starts sounding, its level jumps up (re-trigger) or its pitch moves by ¾ semitone or more. ADSR is read from the per-frame envelope level of each note: attack = frames to 95% of the peak; sustain = the longest flat stretch after the peak; decay = frames from peak to that stretch; release = frames after it (MP2000 PCM: frames after the key-off flag). Role: noise = percussion; tone channels by median pitch (bass below E3, mid to G4, high above).
* **Wave channel:** the 32 (or 64) nibbles playing each frame, reduced to one period (a buffer holding the waveform twice counts once, an octave up), rotated so the fundamental starts at a rising zero, unit RMS, averaged over every frame it sounds.
* **Loudness:** PSG per channel from the hardware state (envelope level × NR50 master × PSG ratio, wave scaled by its waveform RMS) as dB of one full-scale square; PSG and PCM output levels in dBFS from the two separate renders (DirectSound only, PSG only), "while playing" = 100 ms blocks above −60 dBFS.
* **PCM samples:** MP2000 from each DirectSound channel's WaveData (loop flag, loop start, size, rate = freq/1024, i.e. the rate at key 60); Quintet from the sample record the DMA streams ([u32 size][u16 rate][data], the DMA starting 32 bytes into the note's window); its samples carry no loop flag (the song's E7 command sets a start/end/loop window in percent), so a sample counts as looping when a note in the song re-armed it at the same rate after reaching the end of the window. Drum = not looping and no clear period (autocorrelation peak after the first zero crossing below 0.5). Sample rate = the sample's own rate; playback rate = what it actually played at.
* **Per game:** median over its songs. **Quintet profile:** mean over the Quintet games; spread = their standard deviation.
* **Distance:** per measure |game − Quintet| ÷ max(a fixed "clearly different" step, the Quintet spread), capped at 5. A measure Quintet has and the game lacks (a PSG channel it never uses) counts 5. Category = RMS of its measures; overall = mean of the 11 categories. Steps: 0.1–0.15 for shares of time/notes, ¼ octave for rates, ½ octave for pitch, 1–2 frames for envelope times, 0.12 for sustain levels, 3 dB for levels.
* Some Quintet traits no MP2000 game can share (each FIFO streamed straight from ROM on its own timer, retuned per note; PCM volume only through the 50 %/100 % FIFO setting). They count the same for every MP2000 game, so they raise every hardware distance equally and do not change the order.
* Nothing here contains ROM data, samples or audio; the scripts read GSF sets you supply.
