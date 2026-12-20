# Which MP2000 game is closest to Shin'en's GAX Sound Engine 1.99?

**Backyard Baseball 2007** (2006, Game Brains) is the closest of 764 MP2000 games, overall distance **1.01**. Next: Pinball of the Dead, The (2002) 1.01; Fruits Mura no Doubutsu-tachi (2004) 1.02; Dragon Ball Z - Supersonic Warriors [Dragon Ball Z - Bukuu Tougeki] (2004) 1.03; Super Real Mahjong - Dousoukai (2004) 1.04.

Distances are in units of "clearly different" (see *Method*): 0 is identical to the GAX 1.99 average, 1 is one clear step away, 5 is the cap. For reference, the GAX 1.99 games themselves sit at 0.46–0.71 from their own average.

Closest game per category:

| category | closest MP2000 game | distance | runner-up |
| --- | --- | --- | --- |
| Hardware handling | International Superstar Soccer Advance [Jikkyou World Soccer Pocket 2] (2002) | 1.66 | Droopy's Tennis Open 2.04 |
| PSG channel use | Boxing Fever (2001) | 0.00 | Kingdom Hearts - Chain of Memories 0.00 |
| PCM recordings shared between games | Lunar Legend (2002) | 0.01 | Granbo 0.01 |
| PCM loop patterns | Spy Kids 3-D - Game Over (2003) | 0.32 | Mario Party Advance 0.37 |
| PCM ADSR | Gachasuta! Dino Device 2 - Dragon (2003) | 0.39 | Dragon Ball Z - Supersonic Warriors [Dragon Ball Z - Bukuu Tougeki] 0.44 |
| PCM channel use | Strawberry Shortcake - Ice Cream Island Riding Camp (2006) | 0.17 | Koro Koro Puzzle - Happy Panechu! 0.18 |
| PCM loudness | Top Gear GT Championship [Zen-Nippon GT Senshuken] [GT Championship] (2001) | 0.86 | Golden Sun - The Lost Age [Ougon no Taiyou - Ushinawareshi Jidai] 0.94 |
| PCM sample rate | Croket! 4 - Bank no Mori no Mamorigami (2004) | 0.76 | V-Master Cross 0.77 |

## Data

* **GAX 1.99 driver:** 5 games, 42 songs. Each game counts once in the average, whatever its number of songs: Earthworm Jim, European Super League, Fortress, Iridion 3D, Tony Hawk's Pro Skater 2.
* **MP2000:** 764 games, 8111 songs (up to 12 BGM tracks per game, spread over its track list; tracks of 25 s or more; the first 120 s of each).
* Every song was played on the mGBA core (`tools/gsf2wav`) twice: DirectSound only with a per-frame log (`--deep`: sound registers, PSG state, DMA source addresses, FIFO levels, MP2000 SoundInfo and all channel structs), then PSG only, plus a third run logging the GAX song-channel records in the engine's work RAM every frame (`--probe`). Everything below is measured from those runs.

5 GAX 1.99 games, 42 songs: 2 from JoshW's GSF sets and 3 from GSF rips of the ROMs (`gax/gaxrip.py`; `gaxrip_v1.py` for GAX 1.99), whose songs are measured for the length `songlen.py` finds where the rip has no length tag. GAX 1.99 (0x58-byte records): Earthworm Jim, European Super League (1.99d), Fortress (1.99d), Iridion 3D, Tony Hawk's Pro Skater 2 (1.99d). GAX 1.99 marks a note with a countdown byte instead of a tick counter, and the earliest GAX games (Iridion 3D, Earthworm Jim) use the same record. GAX 1.99 plays no PSG note, so PSG ADSR, wave-channel shape and PSG loudness have nothing to compare and are left out; PSG channel use and the hardware settings still count against games that use the PSG, and the overall distance is the mean of the other 8 categories.

## Overall ranking (top 40)

| # | game | year | developer | songs | overall | Hardware handling | PSG channel use | Shared PCM recordings | PCM loop patterns | PCM ADSR | PCM channel use | PCM loudness | PCM sample rate | recordings shared with GAX 1.99 games |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Backyard Baseball 2007 | 2006 | Game Brains | 12 | **1.01** | 2.66 | 0.00 | 0.04 | 1.21 | 0.50 | 0.81 | 1.57 | 1.28 | 0 |
| 2 | Pinball of the Dead, The | 2002 | WOW | 10 | **1.01** | 2.07 | 0.18 | 0.10 | 0.81 | 0.69 | 0.60 | 2.00 | 1.61 | 0 |
| 3 | Fruits Mura no Doubutsu-tachi | 2004 | TDK Core | 12 | **1.02** | 2.66 | 0.00 | 0.29 | 0.90 | 1.14 | 0.19 | 1.48 | 1.52 | 0 |
| 4 | Dragon Ball Z - Supersonic Warriors [Dragon Ball Z - Bukuu Tougeki] | 2004 | Arc System Works, cavia | 12 | **1.03** | 2.13 | 0.00 | 0.56 | 1.02 | 0.44 | 0.32 | 2.02 | 1.77 | 0 |
| 5 | Super Real Mahjong - Dousoukai | 2004 | Seta | 12 | **1.04** | 2.13 | 0.00 | 0.29 | 0.81 | 0.58 | 0.38 | 2.34 | 1.80 | 0 |
| 6 | Get! Boku no Mushi Tsukamaete | 2003 | Wizard | 12 | **1.07** | 2.60 | 0.00 | 0.16 | 1.06 | 0.78 | 0.51 | 2.15 | 1.30 | 0 |
| 7 | Tringo | 2006 | Crave | 5 | **1.07** | 2.62 | 0.00 | 0.16 | 0.88 | 0.66 | 0.74 | 1.85 | 1.68 | 0 |
| 8 | Morning Adventure, The - Mañanitos Bollycao | 2003 | Bit Managers | 3 | **1.08** | 2.06 | 0.00 | 0.59 | 0.64 | 0.92 | 0.93 | 2.30 | 1.18 | 0 |
| 9 | Duel Masters 3 | 2004 | A.I | 12 | **1.08** | 2.14 | 0.00 | 0.06 | 0.86 | 0.54 | 0.76 | 2.30 | 2.02 | 0 |
| 10 | Metal Slug Advance | 2004 | Noise Factory | 12 | **1.10** | 2.21 | 0.00 | 0.73 | 1.19 | 0.64 | 0.79 | 2.05 | 1.15 | 0 |
| 11 | Hi Hi Puffy Ami Yumi - Puffy Ami Yumi and the Manga Madman! (Beta) (200X-01-23)(Altron)(D3 Publisher)[GBA] |  | Hi Hi Puffy Ami Yumi - Puffy Ami Yumi and the Manga Madman! (Beta) (200X-01-23)(Altron)(D3 Publisher)[GBA] | 12 | **1.10** | 2.12 | 0.00 | 0.59 | 1.31 | 0.65 | 0.40 | 1.88 | 1.87 | 0 |
| 12 | Taiketsu! Ultra Hero | 2004 | Jorudan | 7 | **1.11** | 2.12 | 0.00 | 0.09 | 1.61 | 1.03 | 0.68 | 2.12 | 1.28 | 0 |
| 13 | Splinter Cell - Pandora Tomorrow | 2004 | Ubisoft | 12 | **1.14** | 2.59 | 0.00 | 0.56 | 1.73 | 0.64 | 0.32 | 2.11 | 1.15 | 0 |
| 14 | Dokapon [Dokapon Q - Monster Hunter!] | 2001 | Tycoon | 12 | **1.15** | 2.08 | 0.20 | 0.72 | 0.69 | 0.69 | 0.76 | 2.71 | 1.33 | 0 |
| 15 | Mugenborg | 2003 | KCE Tokyo | 12 | **1.16** | 2.07 | 0.00 | 0.17 | 2.04 | 1.45 | 0.69 | 2.10 | 0.79 | 0 |
| 16 | Spy Kids 3-D - Game Over | 2003 | Digital Eclipse | 6 | **1.17** | 2.08 | 0.00 | 1.20 | 0.32 | 1.57 | 0.88 | 2.11 | 1.19 | 0 |
| 17 | Ultra Keibitai - Monster Attack | 2004 | Rocket Company | 12 | **1.18** | 2.13 | 0.00 | 0.16 | 1.72 | 0.50 | 0.61 | 2.19 | 2.09 | 0 |
| 18 | Advance Guardian Heroes | 2004 | Treasure | 12 | **1.19** | 2.64 | 0.00 | 0.91 | 1.50 | 0.77 | 0.39 | 2.17 | 1.12 | 0 |
| 19 | Zoids Saga - Fuzors | 2004 | Amedio | 12 | **1.19** | 2.61 | 0.00 | 0.48 | 1.50 | 0.51 | 0.30 | 2.08 | 2.04 | 0 |
| 20 | Dr. Sudoku [Minna no Soft Series - Numpla Advance] | 2006 | Success | 6 | **1.20** | 2.64 | 0.18 | 0.48 | 0.38 | 0.91 | 0.63 | 2.31 | 2.08 | 0 |
| 21 | Boboboubo Boubobo - Maji de!! Shinken Shoubu | 2003 | Rokumendo | 12 | **1.20** | 2.63 | 0.09 | 0.20 | 1.39 | 0.59 | 0.62 | 1.70 | 2.40 | 0 |
| 22 | Minna no Soft Series - Tetris Advance | 2003 | Access | 5 | **1.21** | 2.66 | 0.47 | 0.94 | 1.32 | 0.62 | 0.69 | 1.25 | 1.70 | 0 |
| 23 | Backyard Baseball 2006 | 2005 | Game Brains | 3 | **1.21** | 2.66 | 0.00 | 0.13 | 1.95 | 0.47 | 0.55 | 2.17 | 1.76 | 0 |
| 24 | Super Bust-A-Move [Super Puzzle Bobble Advance] | 2001 | Taito | 8 | **1.22** | 2.16 | 0.00 | 1.35 | 1.30 | 0.62 | 0.37 | 1.59 | 2.33 | 0 |
| 25 | Nakayoshi Mahjong - Kabu Richi | 2001 | KCE Tokyo | 8 | **1.22** | 2.14 | 0.19 | 1.01 | 1.51 | 0.67 | 0.69 | 1.89 | 1.63 | 0 |
| 26 | Turbo Turtle Adventure | 2002 | Iridion | 12 | **1.22** | 2.60 | 0.66 | 0.29 | 1.20 | 0.68 | 0.52 | 2.30 | 1.51 | 0 |
| 27 | Gunstar Super Heroes [Gunstar Future Heroes] | 2005 | Treasure | 12 | **1.23** | 2.60 | 0.18 | 1.18 | 1.34 | 0.71 | 0.41 | 1.84 | 1.55 | 0 |
| 28 | Boboboubo Boubobo - 9 Kyoku Senshi Gag Yuugou | 2004 | Rokumendo | 12 | **1.23** | 2.66 | 0.00 | 0.80 | 1.29 | 0.70 | 0.65 | 1.34 | 2.39 | 0 |
| 29 | Animal Yokochou - Doki Doki Shinkyuu Shiken! no Maki | 2006 | Konami | 12 | **1.23** | 2.64 | 0.00 | 0.92 | 0.73 | 0.84 | 0.31 | 3.19 | 1.22 | 0 |
| 30 | One Piece | 2005 | Dimps | 12 | **1.23** | 2.64 | 0.00 | 0.54 | 1.06 | 0.64 | 0.71 | 2.17 | 2.09 | 0 |
| 31 | Lode Runner | 2003 | Success | 12 | **1.24** | 2.61 | 0.35 | 0.21 | 1.15 | 1.21 | 0.98 | 2.17 | 1.23 | 0 |
| 32 | Rebelstar - Tactical Command | 2005 | Codo Technologies | 10 | **1.24** | 2.12 | 0.21 | 0.13 | 0.97 | 1.53 | 0.51 | 1.81 | 2.64 | 0 |
| 33 | Zidane Football Generation 2002 | 2002 | Aqua Pacific | 1 | **1.24** | 2.60 | 0.00 | 0.78 | 0.56 | 0.80 | 0.51 | 3.02 | 1.65 | 0 |
| 34 | Robot Wars - Advanced Destruction | 2001 | Crawfish | 7 | **1.25** | 2.60 | 0.45 | 0.25 | 1.15 | 0.54 | 1.74 | 1.34 | 1.90 | 0 |
| 35 | Altered Beast - Guardian of the Realms | 2002 | 3d6 | 12 | **1.25** | 2.60 | 0.00 | 0.45 | 1.85 | 1.59 | 0.65 | 1.66 | 1.19 | 0 |
| 36 | SpongeBob's Atlantis SquarePantis | 2007 | Altron | 12 | **1.25** | 2.08 | 0.00 | 0.78 | 1.22 | 0.57 | 0.62 | 2.32 | 2.39 | 0 |
| 37 | Boxing Fever | 2001 | digital Fiction | 9 | **1.25** | 2.19 | 0.00 | 0.16 | 2.31 | 0.96 | 0.88 | 1.14 | 2.35 | 0 |
| 38 | Grand Theft Auto III (Prototype) | 2002 | Crawfish | 1 | **1.25** | 2.60 | 0.00 | 0.78 | 0.59 | 0.81 | 0.58 | 3.01 | 1.65 | 0 |
| 39 | Shaun Palmer's Pro Snowboarder | 2001 | Natsume | 12 | **1.25** | 2.14 | 0.00 | 0.93 | 1.28 | 1.29 | 0.24 | 1.60 | 2.55 | 0 |
| 40 | Kurohige no Golf Shiyouyo | 2002 | Inti Creates | 12 | **1.25** | 2.59 | 0.00 | 0.78 | 0.82 | 0.95 | 0.59 | 2.22 | 2.09 | 0 |

The full list is in `ranking.csv`.

## The GAX 1.99 games against their own average

Each GAX 1.99 game against the GAX 1.99 average it is part of: how far the driver's own games spread, category by category.

| game | overall | Hardware handling | PSG channel use | Shared PCM recordings | PCM loop patterns | PCM ADSR | PCM channel use | PCM loudness | PCM sample rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Earthworm Jim | 0.46 | 0.38 | 0.00 | 0.32 | 0.68 | 0.56 | 0.49 | 0.35 | 0.94 |
| Iridion 3D | 0.53 | 0.49 | 0.00 | 0.29 | 1.08 | 0.89 | 0.29 | 0.53 | 0.64 |
| Tony Hawk's Pro Skater 2 | 0.66 | 0.18 | 0.00 | 1.20 | 1.11 | 0.43 | 0.86 | 0.45 | 1.02 |
| European Super League | 0.68 | 0.43 | 0.00 | 0.85 | 0.80 | 0.60 | 0.65 | 1.22 | 0.86 |
| Fortress | 0.71 | 0.48 | 0.00 | 0.38 | 0.94 | 0.49 | 1.04 | 1.15 | 1.23 |

## The GAX 2 and 3 games against the GAX 1.99 profile

The same distances, for the 119 GAX 2 and 3 games (kept out of the GAX 1.99 average). Median overall **1.19**, against 0.46–0.71 for the GAX 1.99 games themselves and 1.01 for the closest MP2000 game. Rank = where each would place among the MP2000 games.

| game | year | overall | would rank | Hardware handling | PSG channel use | Shared PCM recordings | PCM loop patterns | PCM ADSR | PCM channel use | PCM loudness | PCM sample rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| American Tail, An - Fievel's Gold Rush |  | 0.36 | 1 | 0.08 | 0.00 | 0.51 | 0.42 | 0.61 | 0.28 | 0.32 | 0.63 |
| Spider-Man - Mysterio's Menace | 2001 | 0.43 | 1 | 0.04 | 0.00 | 1.03 | 0.31 | 0.43 | 0.81 | 0.13 | 0.73 |
| M&M's - Blast! |  | 0.64 | 1 | 0.48 | 0.00 | 0.29 | 0.78 | 0.55 | 1.10 | 0.26 | 1.69 |
| Tony Hawk's Pro Skater 3 |  | 0.67 | 1 | 0.29 | 0.00 | 1.42 | 1.33 | 0.49 | 0.42 | 0.21 | 1.16 |
| Frogger Advance - The Great Quest |  | 0.67 | 1 | 0.21 | 0.00 | 0.82 | 0.99 | 0.95 | 0.57 | 0.34 | 1.46 |
| Downforce |  | 0.68 | 1 | 0.41 | 0.00 | 0.93 | 1.13 | 0.80 | 0.66 | 0.16 | 1.32 |
| Crash Bandicoot - The Huge Adventure [Crash Bandicoot XS] [Crash Bandicoot Advance] | 2002 | 0.68 | 1 | 0.08 | 0.00 | 1.47 | 1.08 | 0.48 | 0.64 | 1.12 | 0.58 |
| SpongeBob SquarePants - Creature from the Krusty Krab | 2006 | 0.71 | 1 | 0.09 | 0.00 | 0.29 | 1.20 | 1.91 | 0.55 | 0.30 | 1.33 |
| Maya the Bee - The Great Adventure | 2002 | 0.73 | 1 | 0.65 | 0.00 | 1.38 | 0.85 | 0.70 | 0.39 | 0.55 | 1.34 |
| Bruce Lee - Return of the Legend | 2003 | 0.73 | 1 | 0.82 | 0.00 | 1.41 | 0.79 | 0.96 | 0.23 | 0.12 | 1.56 |
| Disney's Extreme Skate Adventure | 2003 | 0.74 | 1 | 0.17 | 0.00 | 0.35 | 0.77 | 1.33 | 1.38 | 0.47 | 1.45 |
| Cars - Mater-National Championship |  | 0.75 | 1 | 0.25 | 0.00 | 0.07 | 1.16 | 1.47 | 1.29 | 0.14 | 1.63 |
| Pinky and the Brain - The Master Plan |  | 0.80 | 1 | 0.65 | 0.00 | 1.02 | 1.17 | 0.42 | 1.06 | 0.76 | 1.33 |
| CT Special Forces |  | 0.81 | 1 | 0.63 | 0.00 | 1.15 | 1.06 | 1.61 | 0.74 | 0.55 | 0.74 |
| Jackie Chan Adventures - Legend of the Dark Hand | 2001 | 0.81 | 1 | 0.08 | 0.00 | 1.52 | 1.14 | 1.11 | 0.54 | 0.32 | 1.77 |
| Tony Hawk's American Sk8land | 2005 | 0.83 | 1 | 0.63 | 0.00 | 1.25 | 1.10 | 0.83 | 1.08 | 0.42 | 1.29 |
| Iridion II | 2003 | 0.83 | 1 | 0.29 | 0.00 | 0.76 | 1.18 | 1.94 | 0.54 | 0.58 | 1.38 |
| The Suite Life of Zack & Cody - Tipton Caper |  | 0.86 | 1 | 0.31 | 0.00 | 0.76 | 1.20 | 1.87 | 1.28 | 0.29 | 1.14 |
| Jazz Jackrabbit | 2003 | 0.90 | 1 | 0.34 | 0.00 | 0.13 | 1.89 | 1.49 | 0.78 | 1.23 | 1.31 |
| Treasure Planet | 2002 | 0.90 | 1 | 0.87 | 0.00 | 1.06 | 1.05 | 1.73 | 1.19 | 0.10 | 1.21 |
| SpongeBob SquarePants - Lights, Camera, Pants | 2005 | 0.91 | 1 | 0.09 | 0.00 | 3.55 | 0.80 | 1.29 | 0.50 | 0.12 | 0.95 |
| Tony Hawk's Underground |  | 0.92 | 1 | 0.37 | 0.00 | 1.07 | 1.25 | 1.11 | 1.14 | 0.40 | 1.98 |
| Dr. Seuss' The Cat in the Hat [NewKidCo, 2005] |  | 0.93 | 1 | 0.17 | 0.00 | 0.80 | 0.98 | 1.57 | 0.72 | 1.00 | 2.22 |
| SpongeBob SquarePants - Revenge of The Flying Dutchman | 2002 | 0.94 | 1 | 0.29 | 0.00 | 2.33 | 0.90 | 1.15 | 0.30 | 0.58 | 1.93 |
| My Animal Centre in Africa |  | 0.96 | 1 | 0.20 | 0.00 | 0.85 | 0.60 | 2.23 | 0.99 | 1.43 | 1.42 |
| Scooby-Doo! - Mystery Mayhem |  | 0.97 | 1 | 0.34 | 0.00 | 0.94 | 0.94 | 1.76 | 0.85 | 1.03 | 1.86 |
| Shrek the Third | 2007 | 0.97 | 1 | 0.20 | 0.00 | 1.02 | 1.23 | 2.30 | 0.88 | 0.79 | 1.33 |
| Caesars Palace Advance - Millennium Gold Edition |  | 1.00 | 1 | 0.34 | 0.00 | 2.64 | 0.98 | 0.41 | 0.99 | 1.36 | 1.27 |
| Corvette |  | 1.02 | 4 | 0.48 | 0.00 | 3.40 | 0.85 | 0.74 | 0.96 | 0.66 | 1.11 |
| Mighty Beanz - Pocket Puzzles |  | 1.03 | 5 | 0.41 | 0.00 | 1.91 | 1.04 | 1.26 | 0.47 | 1.07 | 2.12 |
| CT Special Forces 2 - Back in the Trenches |  | 1.03 | 5 | 0.09 | 0.00 | 2.12 | 1.28 | 1.78 | 1.24 | 0.34 | 1.43 |
| Crash Nitro Kart [Crash Bandicoot Bakusou! Nitro Kart] | 2003 | 1.04 | 5 | 0.67 | 0.00 | 1.35 | 0.64 | 1.68 | 0.70 | 1.64 | 1.63 |
| Ed, Edd n Eddy - The Mis-Edventures |  | 1.04 | 5 | 0.09 | 0.00 | 1.75 | 1.24 | 1.90 | 0.86 | 0.26 | 2.23 |
| Trick Star |  | 1.04 | 6 | 0.41 | 0.00 | 0.95 | 1.55 | 1.78 | 0.80 | 0.95 | 1.91 |
| Action Man - Robot Atak |  | 1.05 | 6 | 0.34 | 0.00 | 2.27 | 1.25 | 0.90 | 0.88 | 0.86 | 1.89 |
| Comix Zone | 2002 | 1.05 | 6 | 0.20 | 0.00 | 1.79 | 1.66 | 1.18 | 0.84 | 0.60 | 2.16 |
| Mortal Kombat Advance |  | 1.06 | 6 | 0.29 | 0.00 | 1.13 | 1.26 | 1.81 | 0.90 | 0.48 | 2.63 |
| Camp Lazlo - Leaky Lake Games |  | 1.06 | 6 | 0.20 | 0.00 | 1.85 | 2.04 | 1.79 | 0.51 | 0.32 | 1.79 |
| Power Rangers - Time Force |  | 1.07 | 6 | 0.22 | 0.00 | 2.86 | 1.00 | 1.02 | 0.81 | 0.86 | 1.78 |
| Jet Grind Radio [Jet Set Radio] | 2003 | 1.08 | 8 | 0.50 | 0.00 | 0.31 | 1.89 | 1.45 | 2.61 | 0.77 | 1.09 |
| Crash Bandicoot 2 - N-Tranced [Crash Bandicoot Advance 2 - Guruguru Saimin Dai Panic!] | 2003 | 1.08 | 9 | 0.29 | 0.00 | 2.81 | 0.34 | 1.52 | 0.68 | 1.66 | 1.32 |
| Unfabulous |  | 1.09 | 10 | 0.29 | 0.00 | 2.98 | 1.21 | 1.29 | 0.93 | 0.42 | 1.58 |
| Powerpuff Girls, The - Mojo Jojo A-Go-Go |  | 1.09 | 10 | 0.08 | 0.00 | 3.55 | 1.14 | 0.84 | 0.88 | 0.81 | 1.43 |
| Wilden Fussball-Kerle, Die - Entscheidung im Teufelstopf |  | 1.09 | 10 | 0.17 | 0.00 | 3.58 | 0.77 | 1.35 | 0.73 | 0.73 | 1.41 |
| SpongeBob SquarePants Movie, The | 2004 | 1.10 | 12 | 0.09 | 0.00 | 3.54 | 0.75 | 1.66 | 0.63 | 0.55 | 1.61 |
| Teen Titans 2 |  | 1.11 | 12 | 0.17 | 0.00 | 3.56 | 1.12 | 1.39 | 0.55 | 0.29 | 1.78 |
| Over the Hedge | 2006 | 1.11 | 12 | 0.09 | 0.00 | 3.54 | 0.92 | 1.45 | 0.69 | 0.57 | 1.62 |
| SpongeBob SquarePants - Battle for Bikini Bottom | 2003 | 1.12 | 13 | 0.09 | 0.00 | 3.54 | 1.09 | 1.63 | 0.57 | 0.49 | 1.54 |
| Finding Nemo | 2003 | 1.12 | 13 | 0.08 | 0.00 | 2.16 | 0.98 | 2.26 | 1.33 | 0.79 | 1.36 |
| Monster Truck Madness |  | 1.13 | 13 | 0.09 | 0.00 | 3.18 | 1.40 | 1.22 | 0.66 | 1.27 | 1.21 |
| Scooby-Doo! - Unmasked |  | 1.13 | 13 | 0.22 | 0.00 | 1.91 | 1.21 | 1.71 | 1.08 | 1.14 | 1.77 |
| Shark Tale | 2004 | 1.16 | 15 | 0.17 | 0.00 | 3.37 | 1.06 | 1.37 | 0.26 | 1.21 | 1.80 |
| Madagascar - Operation Penguin | 2005 | 1.16 | 15 | 0.17 | 0.00 | 3.54 | 0.93 | 1.66 | 0.89 | 0.10 | 1.98 |
| Ultimate Spider-Man | 2005 | 1.17 | 16 | 0.17 | 0.00 | 3.46 | 1.21 | 1.61 | 1.11 | 0.49 | 1.27 |
| American Dragon - Jake Long - Rise of the Huntsclan |  | 1.17 | 17 | 0.29 | 0.00 | 3.54 | 1.04 | 1.54 | 0.63 | 0.44 | 1.86 |
| Wilden Fussball-Kerle, Die - Gefahr im Wilde Kerle Land |  | 1.18 | 18 | 0.17 | 0.00 | 2.55 | 0.91 | 2.27 | 1.32 | 0.73 | 1.46 |
| FILA Decathlon |  | 1.18 | 18 | 0.83 | 0.00 | 2.29 | 1.68 | 2.02 | 1.62 | 0.32 | 0.68 |
| Ford Racing 3 |  | 1.18 | 18 | 0.09 | 0.00 | 3.18 | 1.07 | 1.79 | 0.89 | 1.06 | 1.34 |
| Drake & Josh |  | 1.18 | 18 | 0.09 | 0.00 | 3.58 | 1.04 | 1.97 | 0.47 | 0.89 | 1.40 |
| Codename - Kids Next Door - Operation S.O.D.A. | 2004 | 1.19 | 20 | 0.31 | 0.00 | 2.74 | 1.18 | 1.57 | 0.91 | 0.82 | 2.01 |
| Home on the Range |  | 1.20 | 22 | 0.29 | 0.00 | 2.27 | 2.04 | 1.54 | 0.70 | 0.58 | 2.19 |
| Salt Lake 2002 |  | 1.21 | 22 | 0.50 | 0.00 | 3.72 | 1.41 | 1.00 | 0.78 | 0.59 | 1.64 |
| Ice Age | 2002 | 1.21 | 22 | 0.09 | 0.00 | 3.61 | 1.49 | 1.98 | 0.81 | 0.31 | 1.38 |
| Top Gear Rally |  | 1.21 | 24 | 0.39 | 0.00 | 0.87 | 1.78 | 2.00 | 2.06 | 0.55 | 2.05 |
| X-Men 2 - Wolverine's Revenge | 2003 | 1.22 | 26 | 0.29 | 0.00 | 1.32 | 2.26 | 2.52 | 1.44 | 0.32 | 1.59 |
| Chicken Little |  | 1.24 | 31 | 0.34 | 0.00 | 2.87 | 1.10 | 2.15 | 1.01 | 0.61 | 1.79 |
| Crash Bandicoot Purple - Ripto's Rampage [Crash Bandicoot Fusion] | 2004 | 1.24 | 31 | 0.09 | 0.00 | 3.54 | 0.95 | 1.62 | 0.81 | 0.78 | 2.11 |
| Santa Claus Junior | 2002 | 1.25 | 41 | 0.82 | 0.00 | 1.52 | 1.09 | 2.69 | 1.86 | 0.84 | 1.21 |
| Monster House |  | 1.26 | 41 | 0.20 | 0.00 | 1.67 | 1.50 | 2.66 | 2.01 | 0.87 | 1.14 |
| Justice League Heroes - The Flash |  | 1.26 | 41 | 0.09 | 0.00 | 3.54 | 1.65 | 1.83 | 1.20 | 0.28 | 1.48 |
| Kim Possible 2 - Drakken's Demise |  | 1.26 | 42 | 0.29 | 0.00 | 3.61 | 1.08 | 1.76 | 0.15 | 1.09 | 2.13 |
| Tak - The Great Juju Challenge |  | 1.28 | 47 | 0.09 | 0.00 | 3.34 | 1.08 | 1.73 | 1.46 | 0.36 | 2.16 |
| Maya the Bee - Sweet Gold | 2005 | 1.28 | 51 | 0.69 | 0.00 | 1.54 | 2.04 | 1.89 | 0.60 | 1.27 | 2.21 |
| Dexter's Laboratory - Deesaster Strikes! |  | 1.28 | 51 | 0.20 | 0.00 | 3.73 | 1.26 | 1.26 | 1.50 | 0.46 | 1.84 |
| Madagascar | 2005 | 1.28 | 52 | 0.41 | 0.00 | 3.55 | 0.76 | 2.47 | 0.61 | 0.41 | 2.05 |
| Shrek 2 | 2004 | 1.28 | 53 | 0.31 | 0.00 | 2.13 | 0.90 | 1.41 | 0.91 | 2.46 | 2.15 |
| Next Generation Tennis |  | 1.29 | 54 | 0.41 | 0.00 | 2.60 | 1.94 | 0.71 | 2.24 | 0.45 | 1.93 |
| Sims 2, The - Pets |  | 1.29 | 54 | 0.25 | 0.00 | 3.50 | 0.81 | 1.59 | 1.60 | 0.88 | 1.66 |
| Mike Tyson Boxing |  | 1.29 | 58 | 0.29 | 0.00 | 3.73 | 2.18 | 0.89 | 0.89 | 0.41 | 1.97 |
| Catwoman |  | 1.30 | 63 | 0.08 | 0.00 | 3.56 | 1.21 | 1.72 | 0.72 | 1.75 | 1.39 |
| X-Men - The Official Game |  | 1.31 | 63 | 0.17 | 0.00 | 3.54 | 1.50 | 2.43 | 1.05 | 0.15 | 1.61 |
| Herbie - Fully Loaded |  | 1.32 | 68 | 0.25 | 0.00 | 2.84 | 1.47 | 0.72 | 2.55 | 0.66 | 2.09 |
| Lizzie McGuire 2 - Lizzie Diaries |  | 1.32 | 69 | 0.17 | 0.00 | 3.62 | 1.26 | 1.59 | 0.34 | 1.40 | 2.19 |
| Foster's Home for Imaginary Friends |  | 1.33 | 73 | 0.17 | 0.00 | 3.54 | 1.58 | 1.99 | 1.43 | 0.49 | 1.43 |
| Harry Potter and the Goblet of Fire |  | 1.33 | 75 | 0.25 | 0.00 | 1.24 | 2.30 | 1.83 | 2.42 | 1.09 | 1.52 |
| Kim Possible 3 - Team Possible |  | 1.33 | 76 | 0.34 | 0.00 | 3.58 | 1.15 | 2.10 | 0.58 | 0.83 | 2.06 |
| Rayman Raving Rabbids [Rayman contre les Lapins Crétins] | 2006 | 1.34 | 78 | 0.41 | 0.00 | 0.70 | 2.71 | 1.58 | 2.40 | 0.54 | 2.36 |
| Adventures of Jimmy Neutron Boy Genius, The - Attack of the Twonkies |  | 1.34 | 81 | 0.41 | 0.00 | 2.85 | 1.35 | 1.79 | 0.87 | 1.56 | 1.93 |
| Happy Feet |  | 1.36 | 86 | 0.09 | 0.00 | 3.37 | 1.30 | 2.13 | 1.38 | 0.71 | 1.92 |
| Teen Titans |  | 1.36 | 87 | 0.09 | 0.00 | 3.56 | 2.15 | 1.41 | 1.26 | 0.35 | 2.08 |
| That's So Raven 2 - Supernatural Style |  | 1.37 | 94 | 0.34 | 0.00 | 3.54 | 1.23 | 1.85 | 0.53 | 0.65 | 2.82 |
| everGirl |  | 1.37 | 95 | 0.09 | 0.00 | 3.54 | 1.16 | 1.75 | 0.71 | 1.04 | 2.69 |
| Spyro Orange - The Cortex Conspiracy [Spyro Fusion] | 2004 | 1.38 | 97 | 0.09 | 0.00 | 3.54 | 1.09 | 2.24 | 0.82 | 1.10 | 2.14 |
| F-14 Tomcat |  | 1.40 | 109 | 0.25 | 0.00 | 3.70 | 1.81 | 0.78 | 0.86 | 0.99 | 2.77 |
| That's So Raven | 2004 | 1.41 | 118 | 0.17 | 0.00 | 3.55 | 1.11 | 2.07 | 0.81 | 1.54 | 1.99 |
| Spider-Man 3 | 2007 | 1.42 | 128 | 0.29 | 0.00 | 2.03 | 1.27 | 2.36 | 0.99 | 2.71 | 1.75 |
| Batman Begins | 2005 | 1.44 | 134 | 0.17 | 0.00 | 2.69 | 1.99 | 2.56 | 1.69 | 0.40 | 1.97 |
| Kong - King of Atlantis |  | 1.45 | 141 | 0.17 | 0.00 | 3.62 | 1.89 | 2.62 | 1.42 | 0.14 | 1.71 |
| Over the Hedge - Hammy Goes Nuts | 2006 | 1.45 | 150 | 0.09 | 0.00 | 3.58 | 0.84 | 2.42 | 0.99 | 1.60 | 2.11 |
| Lion King 1½, The | 2003 | 1.49 | 181 | 0.17 | 0.00 | 3.57 | 0.98 | 2.96 | 1.60 | 0.48 | 2.16 |
| NBA Jam 2002 |  | 1.50 | 183 | 0.76 | 0.00 | 2.62 | 1.23 | 1.03 | 3.35 | 1.07 | 1.92 |
| Tang Tang |  | 1.50 | 185 | 0.08 | 0.00 | 3.68 | 2.65 | 1.22 | 0.73 | 0.91 | 2.76 |
| Brother Bear | 2003 | 1.51 | 198 | 0.61 | 0.00 | 3.54 | 1.02 | 2.82 | 1.52 | 0.34 | 2.25 |
| Kill Switch |  | 1.53 | 205 | 0.25 | 0.00 | 2.44 | 2.31 | 2.99 | 2.58 | 0.96 | 0.68 |
| Bibi Blocksberg - Der Magische Hexenkreis |  | 1.53 | 209 | 0.34 | 0.00 | 3.54 | 1.60 | 2.10 | 1.05 | 1.60 | 2.02 |
| Ant Bully, The |  | 1.54 | 218 | 0.09 | 0.00 | 3.55 | 1.30 | 2.46 | 1.39 | 1.67 | 1.91 |
| Bibi und Tina - Ferien auf dem Martinshof |  | 1.58 | 243 | 0.17 | 0.00 | 3.60 | 1.23 | 1.78 | 0.60 | 2.31 | 2.93 |
| Cabbage Patch Kids - The Patch Puppy Rescue |  | 1.59 | 256 | 0.17 | 0.00 | 3.64 | 1.59 | 2.50 | 1.12 | 1.82 | 1.90 |
| Sigma Star Saga | 2005 | 1.64 | 292 | 0.31 | 0.00 | 2.95 | 2.09 | 3.03 | 1.89 | 0.13 | 2.70 |
| Planet of the Apes |  | 1.88 | 472 | 0.12 | 0.00 | 3.68 | 2.56 | 3.56 | 2.10 | 0.18 | 2.82 |
| Powerpuff Girls, The - Him and Seek |  | 1.97 | 526 | 0.29 | 0.00 | 3.82 | 2.96 | 3.18 | 2.37 | 0.67 | 2.50 |
| Looney Tunes Double Pack |  | 2.00 | 541 | 0.12 | 0.00 | 3.58 | 2.75 | 3.86 | 2.13 | 0.37 | 3.20 |
| Dark Arena |  | 2.01 | 542 | 0.17 | 0.00 | 3.94 | 2.69 | 3.60 | 2.10 | 0.77 | 2.79 |
| Tony Hawk's Pro Skater 4 |  | 2.03 | 550 | 0.37 | 0.00 | 3.87 | 3.95 | 2.90 | 2.87 | 0.15 | 2.13 |
| Polar Express, The |  | 2.10 | 594 | 0.41 | 0.00 | 3.66 | 2.75 | 3.99 | 2.13 | 0.92 | 2.95 |
| Shrek 2 - Beg for Mercy | 2004 | 2.11 | 598 | 0.09 | 0.00 | 2.67 | 2.75 | 4.28 | 2.15 | 1.88 | 3.08 |
| Enchanted - Once Upon Andalasia |  | 2.11 | 600 | 0.17 | 0.00 | 3.56 | 2.73 | 4.22 | 2.12 | 1.00 | 3.07 |
| Barbie and the Magic of Pegasus |  | 2.15 | 620 | 0.31 | 0.00 | 3.64 | 2.80 | 4.02 | 2.17 | 1.17 | 3.10 |
| Barbie in the 12 Dancing Princesses |  | 2.16 | 623 | 0.25 | 0.00 | 3.62 | 2.77 | 3.97 | 2.14 | 1.35 | 3.14 |

## GAX 1.99 profile against MP2000, category by category

GAX 1.99 = mean of the 5 games (± their spread). MP2000 = median over all MP2000 games. Last column: Backyard Baseball 2007.

### Hardware handling

Closest: International Superstar Soccer Advance [Jikkyou World Soccer Pocket 2] 1.66, Droopy's Tennis Open 2.04, Snap Kid's 2.04, Tales of Phantasia 2.04, Tales of Phantasia (USA) 2.04, Tactics Ogre - The Knight of Lodis [Tactics Ogre Gaiden - The Knight of Lodis] 2.04, Tekken Advance 2.04, Shaman King - Chou Senjiryakketsu 3 2.04, Shaman King - Chou Senjiryakketsu 2 2.04, Uchuu no Stellvia 2.04.

| measure | GAX 1.99 | ± | MP2000 median | Backyard Baseball 2007 |
| --- | --- | --- | --- | --- |
| DirectSound voices available (log2) | 5.4 | 0.53 | 8.0 | 12.0 |
| FIFOs at 100 % volume | 100% | 0.00 | 100% | 100% |
| FIFOs in use | 100% | 0.00 | 200% | 200% |
| FIFOs routed to both speakers | 100% | 0.00 | 0% | 0% |
| PCM from a RAM mix buffer | 100% | 0.00 | 100% | 100% |
| PCM output rate (octaves) | 15.1 kHz | 0.49 | 15.8 kHz | 21.0 kHz |
| PCM streamed by DMA straight from ROM | 0% | 0.00 | 0% | 0% |
| PSG master volume (NR50) | 0% | 0.00 | 100% | 100% |
| PSG/DirectSound mix ratio | 25% | 0.00 | 100% | 100% |
| SOUNDBIAS resolution setting | 1.00 | 0.00 | 1.00 | 1.00 |
| timer retunes per second (log2 1+n) | 0.0 | 0.04 | 0.0 | 0.0 |
| timers driving the FIFOs | 100% | 0.00 | 100% | 100% |

### PSG channel use

Closest: Boxing Fever 0.00, Kingdom Hearts - Chain of Memories 0.00, Yu Yu Hakusho — Ghost Files – Spirit Detective 0.00, Slot! Pro Advance - Takarabune & Ooedo Sakura Fubuki 2 0.00, Yu Yu Hakusho - Ghost Files - Spirit Detective 0.00, Top Gun - Combat Zones 0.00, Dual Blades 0.00, Tom and Jerry Tales 0.00, Proud Family, The 0.00, Fairly OddParents!, The - Clash with the Anti-World 0.00.

| measure | GAX 1.99 | ± | MP2000 median | Backyard Baseball 2007 |
| --- | --- | --- | --- | --- |
| PSG channels sounding at once | 0.00 | 0.00 | 0.00 | 0.00 |
| PSG channels used | 0.00 | 0.00 | 0.00 | 0.00 |
| noise: role | off 100% | 0.00 | – | off 100% |
| noise: time sounding | 0% | 0.00 | 0% | 0% |
| square 1: role | off 100% | 0.00 | – | off 100% |
| square 1: time sounding | 0% | 0.00 | 0% | 0% |
| square 2: role | off 100% | 0.00 | – | off 100% |
| square 2: time sounding | 0% | 0.00 | 0% | 0% |
| wave: role | off 100% | 0.00 | – | off 100% |
| wave: time sounding | 0% | 0.00 | 0% | 0% |

### Shared PCM recordings

Closest: Lunar Legend 0.01, Granbo 0.01, Kaeru B Back 0.01, Dragon Drive - World D Break 0.02, Gekitou Densetsu Pro Wrestling Noah - Dream Management 0.02, Custom Robo GX 0.02, Lufia - The Ruins of Lore [Chinmoku no Iseki - Estpolis Gaiden] 0.02, Kinniku Banzuke - Kongou-kun no Daibouken! 0.02, Spy Hunter 0.02, Backyard Baseball 2007 0.04.

| measure | GAX 1.99 | ± | MP2000 median | Backyard Baseball 2007 |
| --- | --- | --- | --- | --- |
| distinct recordings heard (log2) | 31.7 | 0.98 | 27.0 | 33.0 |
| recordings shared with the same developer's other games | 0% | 0.00 | 0% | 0% |

### PCM loop patterns

Closest: Spy Kids 3-D - Game Over 0.32, Mario Party Advance 0.37, Dr. Sudoku [Minna no Soft Series - Numpla Advance] 0.38, Kirby - Nightmare in Dream Land [Hoshi no Kirby - Yume no Izumi Deluxe] 0.40, Castlevania - Circle of the Moon [Akumajou Dracula - Circle of the Moon] [Castlevania] 0.42, F-Zero - Maximum Velocity [F-Zero] 0.46, Wagamama Fairy Mirumo de Pon! - Yume no Kakera 0.47, Water Looper Mutsu 0.47, Wagamama Fairy Mirumo de Pon! - 8 Nin no Toki no Yousei 0.47, Koukou Juken Advance Series - Eitango-hen 2000 Words Shuuroku 0.51.

| measure | GAX 1.99 | ± | MP2000 median | Backyard Baseball 2007 |
| --- | --- | --- | --- | --- |
| all notes on a looping sample | 64% | 0.16 | 59% | 50% |
| drum samples: notes on a looping sample | 0% | 0.00 | 0% | 0% |
| drum samples: sample length (log2 ms) | 208 ms | 0.52 | 185 ms | 110 ms |
| melodic samples: notes on a looping sample | 90% | 0.16 | 83% | 72% |
| melodic samples: sample length (log2 ms) | 237 ms | 0.54 | 548 ms | 233 ms |
| melodic: loop length (log2 ms) | 53 ms | 1.18 | 191 ms | 11 ms |
| melodic: loop start (of sample) | 62% | 0.31 | 60% | 96% |
| melodic: loops under 50 ms | 50% | 0.23 | 2% | 80% |

### PCM ADSR

Closest: Gachasuta! Dino Device 2 - Dragon 0.39, Dragon Ball Z - Supersonic Warriors [Dragon Ball Z - Bukuu Tougeki] 0.44, Serious Sam Advance 0.44, Momotarou Dentetsu G - Gold Deck wo Tsukure! 0.44, Mahjong Keiji 0.45, Sonic Advance 3 0.45, Gyakuten Saiban 3 0.47, Shining Force - Resurrection of the Dark Dragon [Shining Force - Kuroki Ryuu no Fukkatsu] 0.47, Tekken Advance 0.47, F-Zero Climax 0.47.

| measure | GAX 1.99 | ± | MP2000 median | Backyard Baseball 2007 |
| --- | --- | --- | --- | --- |
| drum samples: attack (frames) | 0.22 | 0.39 | 0.00 | 0.00 |
| drum samples: decay (frames) | 0.20 | 0.40 | 0.00 | 0.00 |
| drum samples: envelope type | flat 95% | 0.08 | – | flat 100% |
| drum samples: note length (log2 frames) | 8 | 0.45 | 8 | 6 |
| drum samples: release (frames) | 0.11 | 0.11 | 0.00 | 0.00 |
| drum samples: sustain (of peak) | 99% | 0.02 | 100% | 100% |
| melodic samples: attack (frames) | 4.34 | 3.53 | 0.00 | 0.00 |
| melodic samples: decay (frames) | 0.40 | 0.49 | 0.00 | 0.00 |
| melodic samples: envelope type | flat 77%, decay-sustain 20% | 0.10 | – | flat 82%, decay-sustain 18% |
| melodic samples: note length (log2 frames) | 12 | 0.39 | 15 | 9 |
| melodic samples: release (frames) | 1.65 | 1.64 | 4.74 | 2.18 |
| melodic samples: sustain (of peak) | 93% | 0.08 | 100% | 97% |

### PCM channel use

Closest: Strawberry Shortcake - Ice Cream Island Riding Camp 0.17, Koro Koro Puzzle - Happy Panechu! 0.18, Fruits Mura no Doubutsu-tachi 0.19, Croket! Great - Toki no Boukensha 0.22, Kim Possible - Revenge of Monkey Fist [Kim Possible] 0.23, Bakuten Shoot Beyblade 2002 - Ikuze! Gekitou! Chou Jiryoku Battle! 0.24, Shaun Palmer's Pro Snowboarder 0.24, Bakuten Shoot Beyblade - Gekitou! Saikyou Blade 0.27, Duel Masters 0.28, Boboboubo Boubobo - Ougi 87.5 Bakuretsu Hanage Shinken 0.28.

| measure | GAX 1.99 | ± | MP2000 median | Backyard Baseball 2007 |
| --- | --- | --- | --- | --- |
| PCM notes that are drums | 27% | 0.09 | 22% | 32% |
| PCM voices sounding at once | 4.65 | 1.54 | 4.15 | 5.96 |
| drum samples: notes per second (log2 1+n) | 4.9 | 0.62 | 3.7 | 8.9 |
| melodic samples: notes per second (log2 1+n) | 14.0 | 0.24 | 10.0 | 21.5 |
| time with 2+ PCM voices | 100% | 0.00 | 97% | 98% |
| time with 3+ PCM voices | 90% | 0.12 | 88% | 94% |
| time with any PCM | 100% | 0.00 | 100% | 100% |

### PCM loudness

Closest: Top Gear GT Championship [Zen-Nippon GT Senshuken] [GT Championship] 0.86, Golden Sun - The Lost Age [Ougon no Taiyou - Ushinawareshi Jidai] 0.94, ATV - Quad Power Racing 0.97, Woody Woodpecker in Crazy Castle 5 1.11, Boxing Fever 1.14, Minna no Soft Series - Tetris Advance 1.25, Kou Dai Yao Guai Zhi Hong Lan Dui(Bootleg)(200x)(Syntax)[GBA] 1.27, GT Advance 3 - Pro Concept Racing [Advance GT2] 1.29, Mario Tennis - Power Tour [Mario Tennis Advance] [Mario Power Tennis] 1.31, Sangokushi Koumeiden 1.32.

| measure | GAX 1.99 | ± | MP2000 median | Backyard Baseball 2007 |
| --- | --- | --- | --- | --- |
| PCM loudness range (dB) | 9.4 | 4.04 | 7.7 | 6.9 |
| PCM output overall (dBFS) | -18.3 | 2.74 | -28.2 | -24.6 |
| PCM output while playing (dBFS) | -18.3 | 2.72 | -28.1 | -24.6 |
| PCM peak (dBFS) | -7.2 | 0.80 | -12.6 | -9.8 |

### PCM sample rate

Closest: Croket! 4 - Bank no Mori no Mamorigami 0.76, V-Master Cross 0.77, Mugenborg 0.79, Croket! 2 - Yami no Bank to Banqueen 0.80, Yggdra Union - We'll Never Fight Alone [Yggdra Union] 0.82, Croket! 3 - Granyuu Oukoku no Nazo 0.86, Momotarou Dentetsu G - Gold Deck wo Tsukure! 0.87, Fire Emblem [Fire Emblem - Rekka no Ken] 0.89, Rayman 3 0.90, Bleach Advance - Kurenai ni Somaru Soul Society 0.91.

| measure | GAX 1.99 | ± | MP2000 median | Backyard Baseball 2007 |
| --- | --- | --- | --- | --- |
| all notes: sample rate (octaves) | 15.8 kHz | 0.29 | 14.0 kHz | 21.0 kHz |
| all notes: spread of sample rates (IQR, octaves) | 1.21 | 0.38 | 0.21 | 1.00 |
| distinct recordings at 16 kHz or more | 44% | 0.16 | 20% | 68% |
| distinct recordings: median sample rate (octaves) | 13.6 kHz | 0.47 | 14.7 kHz | 21.0 kHz |
| drum samples: playback rate (octaves) | 15.5 kHz | 0.23 | 15.8 kHz | 21.0 kHz |
| drum samples: sample rate (octaves) | 15.5 kHz | 0.23 | 15.8 kHz | 21.0 kHz |
| drum samples: spread of sample rates (IQR, octaves) | 0.42 | 0.17 | 0.00 | 0.00 |
| melodic samples: playback rate (octaves) | 14.6 kHz | 0.51 | 15.8 kHz | 17.4 kHz |
| melodic samples: sample rate (octaves) | 15.0 kHz | 0.49 | 13.4 kHz | 11.3 kHz |
| melodic samples: spread of sample rates (IQR, octaves) | 1.25 | 0.27 | 0.07 | 1.17 |

## GAX 1.99: how the PCM channels are used

The engine mixes every song channel into a RAM buffer that DMA streams to FIFO A; one record per song channel in its work RAM holds the read position, the instrument, the pitch, the envelope level and the channel volume; PCM ADSR is read from envelope level × channel volume frame by frame, and a note starts where the record's tick counter falls back (in GAX 1.99, where its note countdown restarts). Game averages: 4.65 PCM voices sounding at once (95th percentile 5.8, most 5.8); 5.8 song channels used per song; PCM sounding 100% of the time, two or more voices 100%, three or more 90%.

| notes on | notes/s | drum notes | notes on looping samples | sample rate | playback rate | time busy |
| --- | --- | --- | --- | --- | --- | --- |
| melodic samples | 14.2 | 0% | 90% | 15.9 kHz | 15.6 kHz | 399% |
| drum samples | 5.4 | 100% | 0% | 15.7 kHz | 15.7 kHz | 70% |
| all notes | 20.3 | 27% | 64% | 16.2 kHz | 15.8 kHz | 462% |

PSG roles per GAX 1.99 game (most common role of each channel over its songs):

| game | square 1 | square 2 | wave | noise |
| --- | --- | --- | --- | --- |
| Earthworm Jim | off (9/9) | off (9/9) | off (9/9) | off (9/9) |
| European Super League | off (1/1) | off (1/1) | off (1/1) | off (1/1) |
| Fortress | off (9/9) | off (9/9) | off (9/9) | off (9/9) |
| Iridion 3D | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Tony Hawk's Pro Skater 2 | off (11/11) | off (11/11) | off (11/11) | off (11/11) |

## Shared PCM recordings

Across the GAX 1.99 games, **203** distinct recordings were heard. **0** of them occur in two or more games (the most widely used one in 1 games). Identical sample data, or the same length within 0.5% with matching envelope and spectrum, counts as the same recording.

| GAX 1.99 game | recordings heard | shared with other GAX 1.99 games | share |
| --- | --- | --- | --- |
| Earthworm Jim | 43 | 0 | 0% |
| European Super League | 14 | 0 | 0% |
| Fortress | 22 | 0 | 0% |
| Iridion 3D | 24 | 0 | 0% |
| Tony Hawk's Pro Skater 2 | 100 | 0 | 0% |

Most shared pairs: .

For an MP2000 game the same measure is the share of its recordings that also occur in other games by the same developer. MP2000 games with recordings identical to ones in GAX 1.99 games: none.

## Method

* **Per song:** PSG notes start when a channel starts sounding, its level jumps up (re-trigger) or its pitch moves by ¾ semitone or more. ADSR is read from the per-frame envelope level of each note: attack = frames to 95% of the peak; sustain = the longest flat stretch after the peak; decay = frames from peak to that stretch; release = frames after it (MP2000 PCM: frames after the key-off flag). Role: noise = percussion; tone channels by median pitch (bass below E3, mid to G4, high above).
* **Wave channel:** the 32 (or 64) nibbles playing each frame, reduced to one period (a buffer holding the waveform twice counts once, an octave up), rotated so the fundamental starts at a rising zero, unit RMS, averaged over every frame it sounds.
* **Loudness:** PSG per channel from the hardware state (envelope level × NR50 master × PSG ratio, wave scaled by its waveform RMS) as dB of one full-scale square; PSG and PCM output levels in dBFS from the two separate renders (DirectSound only, PSG only), "while playing" = 100 ms blocks above −60 dBFS.
* **PCM samples:** MP2000 from each DirectSound channel's WaveData (loop flag, loop start, size, rate = freq/1024, i.e. the rate at key 60); GAX from the song-channel records in the engine's work RAM (found again in every song: the instrument pointer, the read position with 11 fraction bits, the pitch, the envelope level and the channel volume) and the instrument the record points to: its first sounding row names a slot (tuning, loop start and end, ping-pong flag) and a sample, read from the sample table of the song whose instrument table lists the instrument. GAX stores no sample rate, and games tune a sample either in its slot (tuning in 1/32 semitone) or in the instrument rows (most Vicarious Visions games leave every slot at 0), so a GAX sample's rate is the rate it is played at (the median over its notes), as for MP2000 samples whose header holds no usable rate. GAX 3 samples are unsigned 8-bit and are compared as signed data. Drum = not looping and no clear period (autocorrelation peak after the first zero crossing below 0.5). Sample rate = the sample's own rate; playback rate = what it actually played at.
* **Per game:** median over its songs. **GAX 1.99 profile:** mean over the GAX 1.99 games; spread = their standard deviation.
* **Distance:** per measure |game − GAX 1.99| ÷ max(a fixed "clearly different" step, the GAX 1.99 spread), capped at 5. A measure GAX 1.99 has and the game lacks (a PSG channel it never uses) counts 5. Category = RMS of its measures; overall = mean of the 8 categories. Steps: 0.1–0.15 for shares of time/notes, ¼ octave for rates, ½ octave for pitch, 1–2 frames for envelope times, 0.12 for sustain levels, 3 dB for levels.
* GAX mixes in software like MP2000 (a RAM buffer DMA'd to FIFO A), so its hardware handling is directly comparable.
* Nothing here contains ROM data, samples or audio; the scripts read GSF sets you supply.
