# Which MP2000 game is closest to Shin'en's GAX Sound Engine 2?

**Shin Megami Tensei Devil Children - Puzzle de Call!** (2003, Suzak) is the closest of 764 MP2000 games, overall distance **0.83**. Next: Super Bust-A-Move [Super Puzzle Bobble Advance] (2001) 0.88; Koukou Juken Advance Series - Eigo Koubun-hen 26 Units Shuuroku (2001) 0.93; ATV - Quad Power Racing (2002) 0.93; Hi Hi Puffy Ami Yumi - Puffy Ami Yumi and the Manga Madman! (Beta) (200X-01-23)(Altron)(D3 Publisher)[GBA] () 0.94.

Distances are in units of "clearly different" (see *Method*): 0 is identical to the GAX 2 average, 1 is one clear step away, 5 is the cap. For reference, the GAX 2 games themselves sit at 0.39–1.71 from their own average.

Closest game per category:

| category | closest MP2000 game | distance | runner-up |
| --- | --- | --- | --- |
| Hardware handling | International Superstar Soccer Advance [Jikkyou World Soccer Pocket 2] (2002) | 1.66 | F-Zero Climax 2.05 |
| PSG channel use | Taiketsu! Ultra Hero (2004) | 0.00 | Defender of the Crown 0.00 |
| PCM recordings shared between games | Fancy Pocket (2002) | 0.06 | Hey Arnold! The Movie 0.07 |
| PCM loop patterns | Hamepane Tokyo Mew Mew (2002) | 0.18 | Dokapon [Dokapon Q - Monster Hunter!] 0.30 |
| PCM ADSR | Super Robot Taisen Original Generation (2002) | 0.43 | Atelier Marie, Elie & Anis - Soyokaze kara no Dengon 0.45 |
| PCM channel use | Keroro Gunsou Taiketsu! Keroro Cart de Arimasu!! (2004) | 0.10 | Tales of Phantasia (USA) 0.13 |
| PCM loudness | Golden Sun - The Lost Age [Ougon no Taiyou - Ushinawareshi Jidai] (2002) | 0.85 | Boxing Fever 0.89 |
| PCM sample rate | Aozora to Nakama-tachi - Yume no Bouken (2002) | 0.40 | Disney Princess 0.45 |

## Data

* **GAX 2 driver:** 31 games, 278 songs. Each game counts once in the average, whatever its number of songs: American Tail, An - Fievel's Gold Rush, Bruce Lee - Return of the Legend, CT Special Forces, Caesars Palace Advance - Millennium Gold Edition, Comix Zone, Crash Bandicoot - The Huge Adventure [Crash Bandicoot XS] [Crash Bandicoot Advance], Dark Arena, Dexter's Laboratory - Deesaster Strikes!, Downforce, F-14 Tomcat, FILA Decathlon, Frogger Advance - The Great Quest, Ice Age, Jackie Chan Adventures - Legend of the Dark Hand, M&M's - Blast!, Maya the Bee - The Great Adventure, Mike Tyson Boxing, Mortal Kombat Advance, NBA Jam 2002, Next Generation Tennis, Pinky and the Brain - The Master Plan, Planet of the Apes, Power Rangers - Time Force, Powerpuff Girls, The - Mojo Jojo A-Go-Go, Salt Lake 2002, Santa Claus Junior, Spider-Man - Mysterio's Menace, SpongeBob SquarePants - Revenge of The Flying Dutchman, Tang Tang, Tony Hawk's Pro Skater 3, Treasure Planet.
* **MP2000:** 764 games, 8111 songs (up to 12 BGM tracks per game, spread over its track list; tracks of 25 s or more; the first 120 s of each).
* Every song was played on the mGBA core (`tools/gsf2wav`) twice: DirectSound only with a per-frame log (`--deep`: sound registers, PSG state, DMA source addresses, FIFO levels, MP2000 SoundInfo and all channel structs), then PSG only, plus a third run logging the GAX song-channel records in the engine's work RAM every frame (`--probe`). Everything below is measured from those runs.

31 GAX 2 games, 278 songs: 10 from JoshW's GSF sets and 21 from GSF rips of the ROMs (`gax/gaxrip.py`; `gaxrip_v1.py` for GAX 1.99), whose songs are measured for the length `songlen.py` finds where the rip has no length tag. GAX 2 (0x58- or 0x5C-byte records): American Tail, An - Fievel's Gold Rush (2.02B), Bruce Lee - Return of the Legend, Caesars Palace Advance - Millennium Gold Edition (2.01a), Comix Zone, Crash Bandicoot - The Huge Adventure [Crash Bandicoot XS] [Crash Bandicoot Advance], CT Special Forces (2.3B), Dark Arena (2.01b), Dexter's Laboratory - Deesaster Strikes! (2.01b), Downforce (2.01b), F-14 Tomcat (1.99f), FILA Decathlon (2.02), Frogger Advance - The Great Quest (2.11), Ice Age, Jackie Chan Adventures - Legend of the Dark Hand, M&M's - Blast! (2.01b), Maya the Bee - The Great Adventure, Mike Tyson Boxing (2.02C), Mortal Kombat Advance (2.01b), NBA Jam 2002 (2.11), Next Generation Tennis (2.11), Pinky and the Brain - The Master Plan (2.2), Planet of the Apes (2.01b), Power Rangers - Time Force (2.01b), Powerpuff Girls, The - Mojo Jojo A-Go-Go (2.01C), Salt Lake 2002 (2.11), Santa Claus Junior, Spider-Man - Mysterio's Menace, SpongeBob SquarePants - Revenge of The Flying Dutchman, Tang Tang (2.01a), Tony Hawk's Pro Skater 3, Treasure Planet. Most GAX 2 builds mark notes with a countdown byte; four games (Bruce Lee, Treasure Planet, Santa Claus Junior, CT Special Forces) are read from the tick counter. GAX 2 plays no PSG note, so PSG ADSR, wave-channel shape and PSG loudness have nothing to compare and are left out; PSG channel use and the hardware settings still count against games that use the PSG, and the overall distance is the mean of the other 8 categories.

## Overall ranking (top 40)

| # | game | year | developer | songs | overall | Hardware handling | PSG channel use | Shared PCM recordings | PCM loop patterns | PCM ADSR | PCM channel use | PCM loudness | PCM sample rate | recordings shared with GAX 2 games |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Shin Megami Tensei Devil Children - Puzzle de Call! | 2003 | Suzak | 12 | **0.83** | 2.06 | 0.09 | 0.44 | 0.34 | 0.52 | 0.61 | 1.93 | 0.62 | 0 |
| 2 | Super Bust-A-Move [Super Puzzle Bobble Advance] | 2001 | Taito | 8 | **0.88** | 2.26 | 0.00 | 0.33 | 0.57 | 0.83 | 0.38 | 1.34 | 1.32 | 0 |
| 3 | Koukou Juken Advance Series - Eigo Koubun-hen 26 Units Shuuroku | 2001 | NdCUBE | 4 | **0.93** | 2.73 | 0.00 | 0.37 | 0.58 | 0.68 | 0.78 | 1.16 | 1.15 | 0 |
| 4 | ATV - Quad Power Racing | 2002 | Tantalus | 5 | **0.93** | 2.16 | 0.00 | 0.44 | 0.83 | 0.95 | 0.84 | 0.90 | 1.32 | 0 |
| 5 | Hi Hi Puffy Ami Yumi - Puffy Ami Yumi and the Manga Madman! (Beta) (200X-01-23)(Altron)(D3 Publisher)[GBA] |  | Hi Hi Puffy Ami Yumi - Puffy Ami Yumi and the Manga Madman! (Beta) (200X-01-23)(Altron)(D3 Publisher)[GBA] | 12 | **0.94** | 2.22 | 0.00 | 0.82 | 0.66 | 0.79 | 0.13 | 1.71 | 1.17 | 0 |
| 6 | Fruits Mura no Doubutsu-tachi | 2004 | TDK Core | 12 | **0.96** | 2.65 | 0.00 | 0.82 | 0.65 | 0.74 | 0.46 | 1.23 | 1.14 | 0 |
| 7 | Flushed Away | 2006 | Altron | 12 | **0.96** | 2.20 | 0.00 | 0.27 | 1.09 | 0.79 | 0.41 | 1.72 | 1.24 | 0 |
| 8 | Danny Phantom - Urban Jungle | 2006 | Altron | 12 | **0.97** | 2.20 | 0.00 | 0.30 | 0.86 | 0.78 | 0.41 | 1.83 | 1.39 | 0 |
| 9 | Nicktoons - Freeze Frame Frenzy [SpongeBob SquarePants and Friends in Freeze Frame Frenzy] | 2004 | Altron | 12 | **0.97** | 2.20 | 0.00 | 0.55 | 0.82 | 0.77 | 0.42 | 1.74 | 1.27 | 0 |
| 10 | Super Real Mahjong - Dousoukai | 2004 | Seta | 12 | **0.97** | 2.15 | 0.00 | 1.03 | 0.44 | 0.54 | 0.53 | 2.11 | 1.00 | 0 |
| 11 | Inspector Gadget Racing | 2003 | Bit Managers | 5 | **0.97** | 2.06 | 0.00 | 0.39 | 1.12 | 0.63 | 0.84 | 1.77 | 0.98 | 0 |
| 12 | Open Season | 2006 | Ubisoft Montreal | 12 | **0.98** | 2.58 | 0.00 | 0.42 | 1.16 | 0.79 | 0.45 | 1.88 | 0.59 | 0 |
| 13 | Mario Golf - Advance Tour [Mario Golf - GBA Tour] | 2004 | Camelot | 12 | **0.99** | 2.88 | 0.00 | 0.53 | 0.71 | 0.62 | 1.09 | 1.26 | 0.80 | 0 |
| 14 | Ultra Keibitai - Monster Attack | 2004 | Rocket Company | 12 | **1.00** | 2.15 | 0.00 | 0.96 | 0.93 | 0.70 | 0.20 | 1.94 | 1.08 | 0 |
| 15 | Dragon Ball Z - Supersonic Warriors [Dragon Ball Z - Bukuu Tougeki] | 2004 | Arc System Works, cavia | 12 | **1.00** | 2.15 | 0.00 | 1.20 | 0.68 | 0.60 | 0.62 | 1.79 | 0.98 | 0 |
| 16 | Taiketsu! Ultra Hero | 2004 | Jorudan | 7 | **1.00** | 2.12 | 0.00 | 0.86 | 0.97 | 0.85 | 0.46 | 1.92 | 0.85 | 0 |
| 17 | Pinball of the Dead, The | 2002 | WOW | 10 | **1.01** | 2.10 | 0.18 | 0.94 | 0.49 | 0.88 | 0.71 | 1.82 | 0.94 | 0 |
| 18 | Sylvanian Families - Fashion Designer ni Naritai! - Kurumi-risu no Onnanoko | 2004 | Epoch | 12 | **1.01** | 2.61 | 0.00 | 0.33 | 0.78 | 0.71 | 0.90 | 1.69 | 1.06 | 0 |
| 19 | Gachasuta! Dino Device 2 - Dragon | 2003 | A.I | 12 | **1.01** | 2.64 | 0.09 | 0.81 | 0.53 | 0.54 | 0.56 | 1.79 | 1.11 | 0 |
| 20 | Cinnamoroll - Koko ni Iru yo | 2003 | A.I | 10 | **1.01** | 2.64 | 0.00 | 0.77 | 0.42 | 0.50 | 0.64 | 2.02 | 1.11 | 0 |
| 21 | Simpsons, The - Road Rage | 2003 | Altron | 12 | **1.01** | 2.20 | 0.00 | 0.23 | 0.93 | 0.80 | 0.55 | 2.10 | 1.30 | 0 |
| 22 | Koukou Juken Advance Series - Eitango-hen 2000 Words Shuuroku | 2001 | NdCUBE | 4 | **1.02** | 2.73 | 0.00 | 0.46 | 0.70 | 0.76 | 1.07 | 1.25 | 1.18 | 0 |
| 23 | Minna no Soft Series - Shanghai | 2003 | Access | 8 | **1.02** | 2.65 | 0.23 | 0.47 | 0.86 | 0.69 | 0.89 | 1.63 | 0.76 | 0 |
| 24 | Golden Sun - The Lost Age [Ougon no Taiyou - Ushinawareshi Jidai] | 2002 | Camelot | 12 | **1.03** | 2.98 | 0.00 | 0.77 | 0.84 | 0.64 | 0.67 | 0.85 | 1.48 | 0 |
| 25 | Mega Man Zero 3 [Rockman Zero 3] | 2004 | Inti Creates | 12 | **1.04** | 2.16 | 0.00 | 0.66 | 1.28 | 0.61 | 0.33 | 1.88 | 1.43 | 0 |
| 26 | Minna no Soft Series - Tetris Advance | 2003 | Access | 5 | **1.04** | 2.65 | 0.47 | 0.47 | 0.93 | 0.82 | 0.72 | 1.01 | 1.29 | 0 |
| 27 | Oshaberi Inko Club | 2002 | Alpha Unit | 10 | **1.05** | 2.65 | 0.00 | 0.69 | 0.73 | 0.69 | 0.35 | 1.76 | 1.51 | 0 |
| 28 | Virtua Tennis | 2002 | Altron | 12 | **1.05** | 2.19 | 0.00 | 0.36 | 1.53 | 0.90 | 0.56 | 1.63 | 1.24 | 0 |
| 29 | Fairly OddParents!, The - Enter the Cleft | 2002 | Altron | 12 | **1.05** | 2.22 | 0.00 | 0.17 | 1.32 | 0.86 | 0.62 | 1.82 | 1.38 | 0 |
| 30 | Pocky & Rocky with Betty [Kiki KaiKai Advance] | 2001 | Taito | 12 | **1.05** | 2.26 | 0.00 | 0.57 | 1.16 | 0.81 | 0.49 | 1.73 | 1.39 | 0 |
| 31 | Mario Tennis - Power Tour [Mario Tennis Advance] [Mario Power Tennis] | 2005 | Camelot | 12 | **1.05** | 2.91 | 0.00 | 0.61 | 0.70 | 0.82 | 0.99 | 1.30 | 1.08 | 0 |
| 32 | Sylvanian Families - Yousei no Stick to Fushigi no Ki - Marron-inu no Onnanoko | 2003 | Epoch | 12 | **1.06** | 2.61 | 0.00 | 0.33 | 0.80 | 0.74 | 0.81 | 2.14 | 1.04 | 0 |
| 33 | Duel Masters 3 | 2004 | A.I | 12 | **1.06** | 2.18 | 0.00 | 0.87 | 0.59 | 0.65 | 1.06 | 2.08 | 1.07 | 0 |
| 34 | Danny Phantom - The Ultimate Enemy | 2005 | Altron | 12 | **1.07** | 2.20 | 0.00 | 0.73 | 1.12 | 0.80 | 0.52 | 1.77 | 1.41 | 0 |
| 35 | Zoids Saga - Fuzors | 2004 | Amedio | 12 | **1.07** | 2.61 | 0.00 | 0.81 | 0.72 | 0.73 | 0.69 | 1.88 | 1.10 | 0 |
| 36 | Shaun Palmer's Pro Snowboarder | 2001 | Natsume | 12 | **1.07** | 2.14 | 0.00 | 0.93 | 0.67 | 1.20 | 0.54 | 1.48 | 1.58 | 0 |
| 37 | Morning Adventure, The - Mañanitos Bollycao | 2003 | Bit Managers | 3 | **1.07** | 2.07 | 0.00 | 0.82 | 0.73 | 0.59 | 1.36 | 2.09 | 0.88 | 0 |
| 38 | Nakayoshi Mahjong - Kabu Richi | 2001 | KCE Tokyo | 8 | **1.07** | 2.18 | 0.19 | 0.97 | 1.18 | 0.72 | 0.69 | 1.69 | 0.96 | 0 |
| 39 | SpongeBob's Atlantis SquarePantis | 2007 | Altron | 12 | **1.07** | 2.12 | 0.00 | 0.87 | 0.79 | 0.78 | 0.57 | 2.08 | 1.38 | 0 |
| 40 | TMNT [TMNT - Teenage Mutant Ninja Turtles] | 2007 | Ubisoft Montreal | 12 | **1.07** | 2.07 | 0.00 | 0.61 | 1.55 | 0.80 | 0.52 | 2.16 | 0.89 | 0 |

The full list is in `ranking.csv`.

## The GAX 2 games against their own average

Each GAX 2 game against the GAX 2 average it is part of: how far the driver's own games spread, category by category.

| game | overall | Hardware handling | PSG channel use | Shared PCM recordings | PCM loop patterns | PCM ADSR | PCM channel use | PCM loudness | PCM sample rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Spider-Man - Mysterio's Menace | 0.39 | 0.18 | 0.00 | 0.80 | 0.73 | 0.39 | 0.38 | 0.35 | 0.32 |
| American Tail, An - Fievel's Gold Rush | 0.45 | 0.19 | 0.00 | 0.70 | 0.95 | 0.42 | 0.27 | 0.59 | 0.50 |
| Tony Hawk's Pro Skater 3 | 0.50 | 0.29 | 0.00 | 0.90 | 0.80 | 0.54 | 0.42 | 0.44 | 0.63 |
| Frogger Advance - The Great Quest | 0.52 | 0.18 | 0.00 | 1.33 | 0.53 | 0.58 | 0.31 | 0.61 | 0.65 |
| Powerpuff Girls, The - Mojo Jojo A-Go-Go | 0.54 | 0.19 | 0.00 | 0.68 | 0.48 | 0.57 | 0.63 | 1.00 | 0.77 |
| Power Rangers - Time Force | 0.54 | 0.21 | 0.00 | 0.54 | 0.72 | 0.84 | 0.51 | 0.62 | 0.88 |
| Jackie Chan Adventures - Legend of the Dark Hand | 0.54 | 0.19 | 0.00 | 0.49 | 0.71 | 1.04 | 0.62 | 0.31 | 0.97 |
| Downforce | 0.56 | 0.56 | 0.00 | 0.48 | 1.35 | 0.60 | 0.43 | 0.28 | 0.80 |
| Crash Bandicoot - The Huge Adventure [Crash Bandicoot XS] [Crash Bandicoot Advance] | 0.57 | 0.19 | 0.00 | 0.99 | 1.16 | 0.37 | 0.53 | 0.86 | 0.42 |
| SpongeBob SquarePants - Revenge of The Flying Dutchman | 0.58 | 0.29 | 0.00 | 1.14 | 0.67 | 0.65 | 0.20 | 0.52 | 1.15 |
| Bruce Lee - Return of the Legend | 0.58 | 0.73 | 0.00 | 1.01 | 0.55 | 0.53 | 0.50 | 0.38 | 0.95 |
| Caesars Palace Advance - Millennium Gold Edition | 0.61 | 0.35 | 0.00 | 0.93 | 0.52 | 0.46 | 0.72 | 1.25 | 0.68 |
| CT Special Forces | 0.63 | 0.59 | 0.00 | 0.69 | 0.64 | 1.35 | 0.41 | 0.83 | 0.49 |
| M&M's - Blast! | 0.63 | 0.64 | 0.00 | 0.82 | 0.81 | 0.39 | 0.71 | 0.51 | 1.14 |
| Treasure Planet | 0.63 | 0.76 | 0.00 | 0.72 | 0.74 | 0.90 | 0.79 | 0.37 | 0.73 |
| Ice Age | 0.65 | 0.19 | 0.00 | 1.28 | 0.92 | 1.55 | 0.63 | 0.05 | 0.57 |
| Salt Lake 2002 | 0.69 | 0.62 | 0.00 | 1.18 | 0.76 | 0.51 | 0.98 | 0.67 | 0.77 |
| Maya the Bee - The Great Adventure | 0.69 | 0.86 | 0.00 | 1.25 | 0.81 | 0.83 | 0.70 | 0.31 | 0.75 |
| FILA Decathlon | 0.70 | 0.88 | 0.00 | 0.09 | 1.18 | 1.27 | 1.06 | 0.47 | 0.60 |
| Mortal Kombat Advance | 0.70 | 0.29 | 0.00 | 0.81 | 0.76 | 1.02 | 0.41 | 0.65 | 1.64 |
| Dexter's Laboratory - Deesaster Strikes! | 0.73 | 0.27 | 0.00 | 1.29 | 0.92 | 0.76 | 1.10 | 0.39 | 1.15 |
| Comix Zone | 0.75 | 0.27 | 0.00 | 0.58 | 1.10 | 0.67 | 1.06 | 0.91 | 1.39 |
| Pinky and the Brain - The Master Plan | 0.76 | 0.84 | 0.00 | 1.53 | 0.69 | 0.79 | 0.70 | 0.79 | 0.70 |
| F-14 Tomcat | 0.77 | 0.32 | 0.00 | 1.28 | 1.08 | 0.71 | 0.43 | 0.72 | 1.59 |
| Next Generation Tennis | 0.78 | 0.42 | 0.00 | 0.28 | 1.38 | 0.64 | 1.80 | 0.53 | 1.15 |
| Mike Tyson Boxing | 0.80 | 0.29 | 0.00 | 0.94 | 1.55 | 0.90 | 0.81 | 0.67 | 1.22 |
| Santa Claus Junior | 0.81 | 0.73 | 0.00 | 0.52 | 0.79 | 1.77 | 1.24 | 0.68 | 0.76 |
| Tang Tang | 0.86 | 0.19 | 0.00 | 0.94 | 1.75 | 0.89 | 0.53 | 0.66 | 1.93 |
| NBA Jam 2002 | 1.19 | 0.80 | 0.00 | 1.19 | 0.99 | 0.95 | 2.79 | 1.15 | 1.68 |
| Planet of the Apes | 1.64 | 0.14 | 0.00 | 1.64 | 2.57 | 3.57 | 1.98 | 0.38 | 2.80 |
| Dark Arena | 1.71 | 0.15 | 0.00 | 1.66 | 2.58 | 3.56 | 1.97 | 0.95 | 2.78 |

## The GAX 1.99 and 3 games against the GAX 2 profile

The same distances, for the 93 GAX 1.99 and 3 games (kept out of the GAX 2 average). Median overall **0.78**, against 0.39–1.71 for the GAX 2 games themselves and 0.83 for the closest MP2000 game. Rank = where each would place among the MP2000 games.

| game | year | overall | would rank | Hardware handling | PSG channel use | Shared PCM recordings | PCM loop patterns | PCM ADSR | PCM channel use | PCM loudness | PCM sample rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SpongeBob SquarePants - Lights, Camera, Pants | 2005 | 0.53 | 1 | 0.19 | 0.00 | 1.16 | 0.65 | 0.77 | 0.74 | 0.20 | 0.53 |
| Corvette |  | 0.56 | 1 | 0.64 | 0.00 | 0.78 | 0.79 | 0.42 | 0.68 | 0.41 | 0.77 |
| Over the Hedge | 2006 | 0.57 | 1 | 0.19 | 0.00 | 0.91 | 0.62 | 0.68 | 0.55 | 0.34 | 1.30 |
| Tony Hawk's Underground |  | 0.58 | 1 | 0.39 | 0.00 | 0.45 | 0.68 | 0.84 | 0.65 | 0.34 | 1.28 |
| Unfabulous |  | 0.59 | 1 | 0.29 | 0.00 | 0.86 | 0.75 | 0.68 | 0.55 | 0.58 | 0.99 |
| Iridion 3D | 2001 | 0.59 | 1 | 0.61 | 0.00 | 0.82 | 0.63 | 1.18 | 0.55 | 0.45 | 0.48 |
| SpongeBob SquarePants Movie, The | 2004 | 0.59 | 1 | 0.19 | 0.00 | 0.80 | 0.62 | 1.22 | 0.26 | 0.76 | 0.91 |
| Action Man - Robot Atak |  | 0.61 | 1 | 0.35 | 0.00 | 0.39 | 0.83 | 0.46 | 0.91 | 0.65 | 1.26 |
| Disney's Extreme Skate Adventure | 2003 | 0.61 | 1 | 0.14 | 0.00 | 0.82 | 0.58 | 0.77 | 0.98 | 0.35 | 1.22 |
| Wilden Fussball-Kerle, Die - Entscheidung im Teufelstopf |  | 0.61 | 1 | 0.14 | 0.00 | 0.81 | 0.44 | 0.70 | 0.62 | 1.04 | 1.13 |
| Cars - Mater-National Championship |  | 0.62 | 1 | 0.32 | 0.00 | 0.92 | 0.86 | 0.86 | 0.75 | 0.24 | 0.97 |
| SpongeBob SquarePants - Battle for Bikini Bottom | 2003 | 0.62 | 1 | 0.19 | 0.00 | 0.85 | 0.73 | 1.22 | 0.40 | 0.70 | 0.86 |
| Teen Titans 2 |  | 0.62 | 1 | 0.14 | 0.00 | 1.12 | 0.59 | 0.71 | 0.67 | 0.56 | 1.20 |
| Tony Hawk's American Sk8land | 2005 | 0.63 | 1 | 0.84 | 0.00 | 0.64 | 0.77 | 0.49 | 0.76 | 0.70 | 0.89 |
| Monster Truck Madness |  | 0.65 | 1 | 0.19 | 0.00 | 0.80 | 0.96 | 0.69 | 0.48 | 1.26 | 0.79 |
| Mighty Beanz - Pocket Puzzles |  | 0.65 | 1 | 0.42 | 0.00 | 0.07 | 0.71 | 0.81 | 0.86 | 0.81 | 1.51 |
| CT Special Forces 2 - Back in the Trenches |  | 0.65 | 1 | 0.19 | 0.00 | 0.06 | 1.17 | 1.14 | 0.86 | 0.61 | 1.18 |
| SpongeBob SquarePants - Creature from the Krusty Krab | 2006 | 0.65 | 1 | 0.19 | 0.00 | 0.82 | 0.71 | 1.63 | 0.70 | 0.35 | 0.82 |
| American Dragon - Jake Long - Rise of the Huntsclan |  | 0.66 | 1 | 0.29 | 0.00 | 1.22 | 0.63 | 0.81 | 0.59 | 0.47 | 1.23 |
| Wilden Fussball-Kerle, Die - Gefahr im Wilde Kerle Land |  | 0.66 | 1 | 0.14 | 0.00 | 0.39 | 0.46 | 1.78 | 0.83 | 0.53 | 1.13 |
| Ford Racing 3 |  | 0.66 | 1 | 0.19 | 0.00 | 0.50 | 0.48 | 1.01 | 0.66 | 1.43 | 1.00 |
| Shark Tale | 2004 | 0.66 | 1 | 0.14 | 0.00 | 0.60 | 0.81 | 0.76 | 0.47 | 1.10 | 1.39 |
| Crash Bandicoot 2 - N-Tranced [Crash Bandicoot Advance 2 - Guruguru Saimin Dai Panic!] | 2003 | 0.66 | 1 | 0.29 | 0.00 | 0.60 | 0.74 | 1.08 | 0.41 | 1.39 | 0.80 |
| Earthworm Jim | 2001 | 0.68 | 1 | 0.67 | 0.00 | 1.05 | 1.30 | 0.73 | 0.88 | 0.11 | 0.66 |
| The Suite Life of Zack & Cody - Tipton Caper |  | 0.68 | 1 | 0.36 | 0.00 | 0.57 | 0.73 | 1.32 | 1.24 | 0.51 | 0.67 |
| Iridion II | 2003 | 0.68 | 1 | 0.29 | 0.00 | 0.69 | 0.62 | 1.75 | 0.64 | 0.43 | 1.00 |
| Madagascar - Operation Penguin | 2005 | 0.69 | 1 | 0.14 | 0.00 | 1.18 | 0.76 | 0.90 | 0.74 | 0.26 | 1.56 |
| Sims 2, The - Pets |  | 0.69 | 1 | 0.32 | 0.00 | 0.91 | 0.66 | 0.83 | 0.92 | 0.80 | 1.11 |
| Ultimate Spider-Man | 2005 | 0.69 | 1 | 0.14 | 0.00 | 0.88 | 0.85 | 0.85 | 0.84 | 0.78 | 1.20 |
| Crash Bandicoot Purple - Ripto's Rampage [Crash Bandicoot Fusion] | 2004 | 0.70 | 1 | 0.19 | 0.00 | 1.00 | 0.73 | 0.89 | 0.61 | 0.52 | 1.66 |
| Ed, Edd n Eddy - The Mis-Edventures |  | 0.70 | 1 | 0.19 | 0.00 | 0.37 | 0.83 | 1.53 | 0.77 | 0.15 | 1.76 |
| Drake & Josh |  | 0.70 | 1 | 0.19 | 0.00 | 0.78 | 0.61 | 1.72 | 0.50 | 0.94 | 0.91 |
| Foster's Home for Imaginary Friends |  | 0.71 | 1 | 0.14 | 0.00 | 1.01 | 0.89 | 1.21 | 0.94 | 0.46 | 1.04 |
| Scooby-Doo! - Unmasked |  | 0.71 | 1 | 0.23 | 0.00 | 0.45 | 1.03 | 1.02 | 0.89 | 0.88 | 1.19 |
| Finding Nemo | 2003 | 0.72 | 1 | 0.19 | 0.00 | 0.38 | 1.04 | 1.95 | 0.73 | 0.52 | 0.95 |
| Codename - Kids Next Door - Operation S.O.D.A. | 2004 | 0.72 | 1 | 0.36 | 0.00 | 0.39 | 0.89 | 0.95 | 1.02 | 0.66 | 1.50 |
| Tak - The Great Juju Challenge |  | 0.72 | 1 | 0.19 | 0.00 | 0.62 | 0.89 | 1.00 | 1.04 | 0.29 | 1.73 |
| Shrek the Third | 2007 | 0.73 | 1 | 0.27 | 0.00 | 0.58 | 0.71 | 1.91 | 0.75 | 0.69 | 0.94 |
| Home on the Range |  | 0.74 | 1 | 0.29 | 0.00 | 0.39 | 1.91 | 0.95 | 0.48 | 0.36 | 1.51 |
| Catwoman |  | 0.74 | 1 | 0.19 | 0.00 | 0.69 | 0.82 | 1.27 | 0.40 | 1.56 | 1.01 |
| Camp Lazlo - Leaky Lake Games |  | 0.75 | 1 | 0.27 | 0.00 | 0.24 | 1.96 | 1.33 | 0.72 | 0.21 | 1.28 |
| Crash Nitro Kart [Crash Bandicoot Bakusou! Nitro Kart] | 2003 | 0.76 | 1 | 0.89 | 0.00 | 0.55 | 0.43 | 0.91 | 0.67 | 1.39 | 1.22 |
| Tony Hawk's Pro Skater 2 |  | 0.76 | 1 | 0.16 | 0.00 | 1.58 | 1.30 | 0.64 | 0.76 | 0.72 | 0.93 |
| Jazz Jackrabbit | 2003 | 0.78 | 1 | 0.35 | 0.00 | 0.85 | 1.38 | 0.91 | 0.74 | 1.03 | 0.97 |
| Scooby-Doo! - Mystery Mayhem |  | 0.78 | 1 | 0.35 | 0.00 | 0.47 | 0.89 | 1.26 | 0.87 | 0.98 | 1.40 |
| Lizzie McGuire 2 - Lizzie Diaries |  | 0.78 | 1 | 0.14 | 0.00 | 0.98 | 0.98 | 1.03 | 0.29 | 1.19 | 1.63 |
| X-Men - The Official Game |  | 0.78 | 1 | 0.14 | 0.00 | 0.90 | 0.86 | 2.17 | 0.77 | 0.41 | 1.01 |
| Happy Feet |  | 0.79 | 1 | 0.19 | 0.00 | 0.72 | 0.83 | 1.73 | 0.91 | 0.51 | 1.40 |
| Chicken Little |  | 0.79 | 1 | 0.34 | 0.00 | 0.54 | 0.92 | 1.77 | 1.16 | 0.38 | 1.24 |
| Kim Possible 2 - Drakken's Demise |  | 0.80 | 1 | 0.29 | 0.00 | 1.00 | 0.88 | 1.37 | 0.49 | 0.85 | 1.54 |
| Dr. Seuss' The Cat in the Hat [NewKidCo, 2005] |  | 0.81 | 1 | 0.14 | 0.00 | 0.71 | 0.77 | 1.35 | 0.33 | 1.30 | 1.84 |
| Justice League Heroes - The Flash |  | 0.81 | 1 | 0.19 | 0.00 | 0.91 | 0.98 | 1.97 | 0.77 | 0.49 | 1.13 |
| My Animal Centre in Africa |  | 0.81 | 1 | 0.27 | 0.00 | 0.90 | 0.58 | 1.93 | 0.42 | 1.70 | 0.69 |
| Madagascar | 2005 | 0.82 | 1 | 0.42 | 0.00 | 0.87 | 0.65 | 2.11 | 0.87 | 0.21 | 1.46 |
| Trick Star |  | 0.84 | 2 | 0.42 | 0.00 | 0.57 | 0.94 | 1.40 | 1.02 | 0.85 | 1.51 |
| Shrek 2 | 2004 | 0.85 | 2 | 0.36 | 0.00 | 0.72 | 0.57 | 1.10 | 0.72 | 2.24 | 1.11 |
| That's So Raven | 2004 | 0.85 | 2 | 0.14 | 0.00 | 0.63 | 0.79 | 1.54 | 0.68 | 1.59 | 1.46 |
| Monster House |  | 0.87 | 2 | 0.27 | 0.00 | 0.21 | 0.92 | 2.62 | 1.37 | 0.90 | 0.66 |
| Fortress |  | 0.87 | 2 | 0.64 | 0.00 | 0.81 | 1.51 | 0.98 | 0.70 | 1.27 | 1.08 |
| European Super League |  | 0.88 | 2 | 0.78 | 0.00 | 0.90 | 0.96 | 0.85 | 1.16 | 1.55 | 0.82 |
| everGirl |  | 0.88 | 3 | 0.19 | 0.00 | 1.22 | 0.88 | 1.19 | 0.53 | 1.31 | 1.73 |
| Kong - King of Atlantis |  | 0.88 | 3 | 0.14 | 0.00 | 0.83 | 1.20 | 2.25 | 1.07 | 0.39 | 1.19 |
| Spyro Orange - The Cortex Conspiracy [Spyro Fusion] | 2004 | 0.89 | 3 | 0.19 | 0.00 | 1.06 | 0.79 | 1.69 | 0.64 | 1.20 | 1.55 |
| X-Men 2 - Wolverine's Revenge | 2003 | 0.90 | 3 | 0.29 | 0.00 | 0.30 | 1.71 | 1.88 | 1.17 | 0.57 | 1.24 |
| Adventures of Jimmy Neutron Boy Genius, The - Attack of the Twonkies |  | 0.91 | 3 | 0.42 | 0.00 | 0.37 | 0.98 | 1.38 | 1.20 | 1.30 | 1.64 |
| That's So Raven 2 - Supernatural Style |  | 0.92 | 3 | 0.34 | 0.00 | 1.43 | 0.95 | 1.29 | 0.85 | 0.65 | 1.83 |
| Kim Possible 3 - Team Possible |  | 0.93 | 5 | 0.34 | 0.00 | 1.43 | 0.85 | 1.62 | 1.06 | 0.59 | 1.55 |
| Teen Titans |  | 0.94 | 6 | 0.19 | 0.00 | 1.23 | 2.05 | 0.66 | 1.01 | 0.62 | 1.75 |
| Batman Begins | 2005 | 0.94 | 6 | 0.14 | 0.00 | 0.26 | 1.79 | 2.13 | 1.19 | 0.58 | 1.47 |
| Top Gear Rally |  | 0.96 | 6 | 0.41 | 0.00 | 0.73 | 1.26 | 1.46 | 1.47 | 0.76 | 1.57 |
| Over the Hedge - Hammy Goes Nuts | 2006 | 0.96 | 6 | 0.19 | 0.00 | 1.17 | 0.76 | 1.90 | 0.72 | 1.45 | 1.48 |
| Herbie - Fully Loaded |  | 0.97 | 9 | 0.32 | 0.00 | 0.32 | 2.00 | 0.72 | 2.22 | 0.98 | 1.21 |
| Lion King 1½, The | 2003 | 0.97 | 12 | 0.14 | 0.00 | 0.96 | 1.01 | 2.56 | 1.10 | 0.35 | 1.67 |
| Brother Bear | 2003 | 0.98 | 12 | 0.72 | 0.00 | 0.90 | 0.92 | 2.33 | 1.02 | 0.12 | 1.81 |
| Jet Grind Radio [Jet Set Radio] | 2003 | 0.99 | 13 | 0.52 | 0.00 | 0.74 | 1.68 | 1.28 | 2.10 | 0.76 | 0.80 |
| Spider-Man 3 | 2007 | 0.99 | 13 | 0.29 | 0.00 | 0.39 | 0.74 | 1.85 | 0.76 | 2.46 | 1.41 |
| Kill Switch |  | 0.99 | 14 | 0.32 | 0.00 | 0.16 | 1.93 | 2.72 | 1.63 | 0.70 | 0.45 |
| Bibi und Tina - Ferien auf dem Martinshof |  | 1.00 | 15 | 0.14 | 0.00 | 1.02 | 0.93 | 1.19 | 0.53 | 2.23 | 1.97 |
| Bibi Blocksberg - Der Magische Hexenkreis |  | 1.02 | 24 | 0.34 | 0.00 | 1.14 | 1.33 | 1.40 | 1.18 | 1.41 | 1.39 |
| Ant Bully, The |  | 1.07 | 39 | 0.19 | 0.00 | 1.45 | 0.96 | 2.00 | 0.90 | 1.54 | 1.52 |
| Harry Potter and the Goblet of Fire |  | 1.08 | 41 | 0.32 | 0.00 | 1.71 | 1.76 | 1.27 | 1.73 | 0.90 | 0.92 |
| Rayman Raving Rabbids [Rayman contre les Lapins Crétins] | 2006 | 1.08 | 41 | 0.45 | 0.00 | 1.30 | 2.32 | 1.33 | 1.83 | 0.28 | 1.12 |
| Cabbage Patch Kids - The Patch Puppy Rescue |  | 1.10 | 55 | 0.14 | 0.00 | 1.44 | 1.23 | 1.90 | 0.78 | 1.72 | 1.57 |
| Maya the Bee - Sweet Gold | 2005 | 1.10 | 56 | 0.89 | 0.00 | 0.84 | 1.84 | 1.56 | 0.62 | 1.10 | 1.92 |
| Sigma Star Saga | 2005 | 1.15 | 84 | 0.36 | 0.00 | 0.42 | 1.98 | 2.79 | 1.60 | 0.20 | 1.82 |
| Powerpuff Girls, The - Him and Seek |  | 1.48 | 388 | 0.29 | 0.00 | 1.14 | 3.16 | 2.86 | 1.52 | 0.56 | 2.28 |
| Tony Hawk's Pro Skater 4 |  | 1.56 | 470 | 0.39 | 0.00 | 1.60 | 3.85 | 2.84 | 2.35 | 0.14 | 1.32 |
| Looney Tunes Double Pack |  | 1.68 | 560 | 0.14 | 0.00 | 1.43 | 2.69 | 3.73 | 2.12 | 0.24 | 3.12 |
| Polar Express, The |  | 1.71 | 578 | 0.42 | 0.00 | 0.79 | 2.67 | 3.76 | 2.16 | 0.95 | 2.95 |
| Enchanted - Once Upon Andalasia |  | 1.72 | 580 | 0.14 | 0.00 | 1.10 | 2.61 | 3.97 | 2.06 | 0.86 | 3.01 |
| Shrek 2 - Beg for Mercy | 2004 | 1.79 | 606 | 0.19 | 0.00 | 0.44 | 2.62 | 4.06 | 2.02 | 1.98 | 3.03 |
| Barbie in the 12 Dancing Princesses |  | 1.81 | 615 | 0.31 | 0.00 | 1.28 | 2.60 | 3.85 | 2.12 | 1.28 | 3.07 |
| Barbie and the Magic of Pegasus |  | 1.84 | 622 | 0.36 | 0.00 | 1.27 | 2.64 | 3.74 | 2.27 | 1.39 | 3.03 |

## GAX 2 profile against MP2000, category by category

GAX 2 = mean of the 31 games (± their spread). MP2000 = median over all MP2000 games. Last column: Shin Megami Tensei Devil Children - Puzzle de Call!.

### Hardware handling

Closest: International Superstar Soccer Advance [Jikkyou World Soccer Pocket 2] 1.66, F-Zero Climax 2.05, Droopy's Tennis Open 2.05, Tales of Phantasia 2.05, Tales of Phantasia (USA) 2.05, Snap Kid's 2.05, Tactics Ogre - The Knight of Lodis [Tactics Ogre Gaiden - The Knight of Lodis] 2.05, Futari wa Pretty Cure - Arienaai! Yume no Sono wa Daimeikyuu 2.06, Inspector Gadget Racing 2.06, Shiren Monsters Netsal 2.06.

| measure | GAX 2 | ± | MP2000 median | Shin Megami Tensei Devil Children - Puzzle de Call! |
| --- | --- | --- | --- | --- |
| DirectSound voices available (log2) | 5.5 | 0.48 | 8.0 | 6.0 |
| FIFOs at 100 % volume | 100% | 0.00 | 100% | 100% |
| FIFOs in use | 110% | 0.30 | 200% | 100% |
| FIFOs routed to both speakers | 100% | 0.00 | 0% | 100% |
| PCM from a RAM mix buffer | 100% | 0.00 | 100% | 100% |
| PCM output rate (octaves) | 17.4 kHz | 0.30 | 15.8 kHz | 21.0 kHz |
| PCM streamed by DMA straight from ROM | 0% | 0.00 | 0% | 0% |
| PSG master volume (NR50) | 0% | 0.00 | 100% | 100% |
| PSG/DirectSound mix ratio | 25% | 0.00 | 100% | 100% |
| SOUNDBIAS resolution setting | 1.00 | 0.00 | 1.00 | 1.00 |
| timer retunes per second (log2 1+n) | 0.0 | 0.00 | 0.0 | 0.0 |
| timers driving the FIFOs | 116% | 0.37 | 100% | 100% |

### PSG channel use

Closest: Taiketsu! Ultra Hero 0.00, Defender of the Crown 0.00, Matchbox Missions - Air, Land and Sea Rescue 0.00, Kerplunk! + Toss Across + Tip It 0.00, Marble Madness, Klax 0.00, Peter Pan - The Motion Picture Event 0.00, Ace Combat Advance 0.00, Calciobit 0.00, Atlantis - The Lost Empire 0.00, Jajamaru Jr. Denshouki - Jalecolle mo Arisourou 0.00.

| measure | GAX 2 | ± | MP2000 median | Shin Megami Tensei Devil Children - Puzzle de Call! |
| --- | --- | --- | --- | --- |
| PSG channels sounding at once | 0.00 | 0.00 | 0.00 | 0.00 |
| PSG channels used | 0.00 | 0.00 | 0.00 | 0.00 |
| noise: role | off 100% | 0.00 | – | off 100% |
| noise: time sounding | 0% | 0.00 | 0% | 0% |
| square 1: role | off 100% | 0.00 | – | off 92%, high 8% |
| square 1: time sounding | 0% | 0.00 | 0% | 0% |
| square 2: role | off 100% | 0.00 | – | off 100% |
| square 2: time sounding | 0% | 0.00 | 0% | 0% |
| wave: role | off 100% | 0.00 | – | off 100% |
| wave: time sounding | 0% | 0.00 | 0% | 0% |

### Shared PCM recordings

Closest: Fancy Pocket 0.06, Hey Arnold! The Movie 0.07, Mobile Pro Yakyuu - Kantoku no Saihai 0.12, Driven 0.13, Bomberman Jetters - Game Collection 0.15, Summon Night - Swordcraft Story [Summon Night - Craft Sword Monogatari] 0.16, Fairly OddParents!, The - Enter the Cleft 0.17, Futari wa Pretty Cure Max Heart - Maji Maji! Fight de IN Janai 0.19, Puyo Pop [Minna de Puyo Puyo] 0.20, Hi Hi Puffy AmiYumi - Kaznapped! [Hi Hi Puffy AmiYumi] 0.21.

| measure | GAX 2 | ± | MP2000 median | Shin Megami Tensei Devil Children - Puzzle de Call! |
| --- | --- | --- | --- | --- |
| distinct recordings heard (log2) | 21.2 | 1.08 | 27.0 | 29.0 |
| recordings shared with the same developer's other games | 34% | 0.30 | 0% | 48% |

### PCM loop patterns

Closest: Hamepane Tokyo Mew Mew 0.18, Dokapon [Dokapon Q - Monster Hunter!] 0.30, Shin Megami Tensei Devil Children - Puzzle de Call! 0.34, Silent Scope 0.34, Get Ride! Amdriver - Senkou no Hero Tanjou! 0.40, GetBackers Dakkanya - Metropolis Dakkan Sakusen! 0.40, Cinnamoroll - Koko ni Iru yo 0.42, Ochaken no Yume Bouken 0.42, Genseishin Justirisers - Souchaku! Chikyuu no Senshi-tachi 0.43, Super Real Mahjong - Dousoukai 0.44.

| measure | GAX 2 | ± | MP2000 median | Shin Megami Tensei Devil Children - Puzzle de Call! |
| --- | --- | --- | --- | --- |
| all notes on a looping sample | 65% | 0.24 | 59% | 78% |
| drum samples: notes on a looping sample | 0% | 0.00 | 0% | 0% |
| drum samples: sample length (log2 ms) | 155 ms | 0.66 | 185 ms | 150 ms |
| melodic samples: notes on a looping sample | 87% | 0.18 | 83% | 95% |
| melodic samples: sample length (log2 ms) | 347 ms | 0.64 | 548 ms | 337 ms |
| melodic: loop length (log2 ms) | 143 ms | 1.36 | 191 ms | 174 ms |
| melodic: loop start (of sample) | 45% | 0.29 | 60% | 58% |
| melodic: loops under 50 ms | 26% | 0.17 | 2% | 19% |

### PCM ADSR

Closest: Super Robot Taisen Original Generation 0.43, Atelier Marie, Elie & Anis - Soyokaze kara no Dengon 0.45, Gyakuten Saiban 3 0.46, Metal Slug Advance 0.46, GetBackers Dakkanya - Metropolis Dakkan Sakusen! 0.48, Shaman King - Chou Senjiryakketsu 2 0.48, Cinnamoroll - Koko ni Iru yo 0.50, Deal or No Deal 0.50, Tales of Phantasia (USA) 0.51, Get! Boku no Mushi Tsukamaete 0.51.

| measure | GAX 2 | ± | MP2000 median | Shin Megami Tensei Devil Children - Puzzle de Call! |
| --- | --- | --- | --- | --- |
| drum samples: attack (frames) | 0.93 | 1.36 | 0.00 | 0.00 |
| drum samples: decay (frames) | 0.17 | 0.35 | 0.00 | 0.00 |
| drum samples: envelope type | flat 92%, decay-sustain 8% | 0.10 | – | flat 100% |
| drum samples: note length (log2 frames) | 7 | 0.93 | 8 | 8 |
| drum samples: release (frames) | 0.50 | 0.99 | 0.00 | 0.00 |
| drum samples: sustain (of peak) | 98% | 0.06 | 100% | 100% |
| melodic samples: attack (frames) | 2.08 | 1.73 | 0.00 | 0.00 |
| melodic samples: decay (frames) | 0.95 | 1.98 | 0.00 | 1.00 |
| melodic samples: envelope type | flat 68%, decay-sustain 28% | 0.17 | – | flat 54%, decay-sustain 46% |
| melodic samples: note length (log2 frames) | 13 | 0.53 | 15 | 14 |
| melodic samples: release (frames) | 3.88 | 2.82 | 4.74 | 5.74 |
| melodic samples: sustain (of peak) | 86% | 0.13 | 100% | 89% |

### PCM channel use

Closest: Keroro Gunsou Taiketsu! Keroro Cart de Arimasu!! 0.10, Tales of Phantasia (USA) 0.13, Hi Hi Puffy Ami Yumi - Puffy Ami Yumi and the Manga Madman! (Beta) (200X-01-23)(Altron)(D3 Publisher)[GBA] 0.13, Wagamama Fairy Mirumo de Pon! - Taisen Mahou-dama 0.18, F-Zero - Maximum Velocity [F-Zero] 0.19, Klonoa 2 - Dream Champ Tournament [Kaze no Klonoa G2 - Dream Champ Tournament] 0.19, Ultra Keibitai - Monster Attack 0.20, Splinter Cell - Pandora Tomorrow 0.21, Guru Logi Champ 0.21, Guru Logic Champ 0.21.

| measure | GAX 2 | ± | MP2000 median | Shin Megami Tensei Devil Children - Puzzle de Call! |
| --- | --- | --- | --- | --- |
| PCM notes that are drums | 24% | 0.19 | 22% | 11% |
| PCM voices sounding at once | 4.17 | 1.06 | 4.15 | 5.10 |
| drum samples: notes per second (log2 1+n) | 3.5 | 0.83 | 3.7 | 5.1 |
| melodic samples: notes per second (log2 1+n) | 10.6 | 0.51 | 10.0 | 13.6 |
| time with 2+ PCM voices | 96% | 0.10 | 97% | 100% |
| time with 3+ PCM voices | 87% | 0.14 | 88% | 98% |
| time with any PCM | 99% | 0.06 | 100% | 100% |

### PCM loudness

Closest: Golden Sun - The Lost Age [Ougon no Taiyou - Ushinawareshi Jidai] 0.85, Boxing Fever 0.89, ATV - Quad Power Racing 0.90, Top Gear GT Championship [Zen-Nippon GT Senshuken] [GT Championship] 0.94, Minna no Soft Series - Tetris Advance 1.01, Kou Dai Yao Guai Zhi Hong Lan Dui(Bootleg)(200x)(Syntax)[GBA] 1.08, Robot Wars - Advanced Destruction 1.08, GT Advance 3 - Pro Concept Racing [Advance GT2] 1.09, Defender 1.09, Koukou Juken Advance Series - Eijukugo-hen 650 Phrases Shuuroku 1.11.

| measure | GAX 2 | ± | MP2000 median | Shin Megami Tensei Devil Children - Puzzle de Call! |
| --- | --- | --- | --- | --- |
| PCM loudness range (dB) | 9.5 | 3.02 | 7.7 | 8.1 |
| PCM output overall (dBFS) | -19.5 | 1.82 | -28.2 | -27.0 |
| PCM output while playing (dBFS) | -19.4 | 1.83 | -28.1 | -27.0 |
| PCM peak (dBFS) | -7.3 | 0.48 | -12.6 | -11.6 |

### PCM sample rate

Closest: Aozora to Nakama-tachi - Yume no Bouken 0.40, Disney Princess 0.45, Magical Quest 3 Starring Mickey and Donald [Mickey to Donald no Magical Quest 3] 0.45, V-Master Cross 0.46, Glucoboy 0.46, Croket! 4 - Bank no Mori no Mamorigami 0.49, Rayman 3 0.52, Fire Emblem [Fire Emblem - Rekka no Ken] 0.53, Croket! 2 - Yami no Bank to Banqueen 0.53, Splinter Cell - Pandora Tomorrow 0.55.

| measure | GAX 2 | ± | MP2000 median | Shin Megami Tensei Devil Children - Puzzle de Call! |
| --- | --- | --- | --- | --- |
| all notes: sample rate (octaves) | 15.0 kHz | 0.34 | 14.0 kHz | 16.8 kHz |
| all notes: spread of sample rates (IQR, octaves) | 1.02 | 0.60 | 0.21 | 1.00 |
| distinct recordings at 16 kHz or more | 47% | 0.23 | 20% | 45% |
| distinct recordings: median sample rate (octaves) | 14.5 kHz | 0.37 | 14.7 kHz | 13.7 kHz |
| drum samples: playback rate (octaves) | 17.4 kHz | 0.56 | 15.8 kHz | 21.0 kHz |
| drum samples: sample rate (octaves) | 17.4 kHz | 0.56 | 15.8 kHz | 21.0 kHz |
| drum samples: spread of sample rates (IQR, octaves) | 0.30 | 0.46 | 0.00 | 0.00 |
| melodic samples: playback rate (octaves) | 13.1 kHz | 0.52 | 15.8 kHz | 19.3 kHz |
| melodic samples: sample rate (octaves) | 13.5 kHz | 0.46 | 13.4 kHz | 10.5 kHz |
| melodic samples: spread of sample rates (IQR, octaves) | 1.08 | 0.57 | 0.07 | 1.63 |

## GAX 2: how the PCM channels are used

The engine mixes every song channel into a RAM buffer that DMA streams to FIFO A; one record per song channel in its work RAM holds the read position, the instrument, the pitch, the envelope level and the channel volume; PCM ADSR is read from envelope level × channel volume frame by frame, and a note starts where the record's tick counter falls back (in GAX 1.99, where its note countdown restarts). Game averages: 4.17 PCM voices sounding at once (95th percentile 5.6, most 5.8); 5.9 song channels used per song; PCM sounding 99% of the time, two or more voices 96%, three or more 87%.

| notes on | notes/s | drum notes | notes on looping samples | sample rate | playback rate | time busy |
| --- | --- | --- | --- | --- | --- | --- |
| melodic samples | 11.2 | 0% | 87% | 14.1 kHz | 13.8 kHz | 354% |
| drum samples | 4.2 | 100% | 0% | 18.8 kHz | 18.8 kHz | 60% |
| all notes | 15.1 | 24% | 65% | 15.4 kHz | 15.0 kHz | 409% |

PSG roles per GAX 2 game (most common role of each channel over its songs):

| game | square 1 | square 2 | wave | noise |
| --- | --- | --- | --- | --- |
| American Tail, An - Fievel's Gold Rush | off (9/9) | off (9/9) | off (9/9) | off (9/9) |
| Bruce Lee - Return of the Legend | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| CT Special Forces | off (9/9) | off (9/9) | off (9/9) | off (9/9) |
| Caesars Palace Advance - Millennium Gold Edition | off (1/1) | off (1/1) | off (1/1) | off (1/1) |
| Comix Zone | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Crash Bandicoot - The Huge Adventure [Crash Bandicoot XS] [Crash Bandicoot Advance] | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Dark Arena | off (7/7) | off (7/7) | off (7/7) | off (7/7) |
| Dexter's Laboratory - Deesaster Strikes! | off (9/9) | off (9/9) | off (9/9) | off (9/9) |
| Downforce | off (9/9) | off (9/9) | off (9/9) | off (9/9) |
| F-14 Tomcat | off (5/5) | off (5/5) | off (5/5) | off (5/5) |
| FILA Decathlon | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Frogger Advance - The Great Quest | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Ice Age | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Jackie Chan Adventures - Legend of the Dark Hand | off (9/9) | off (9/9) | off (9/9) | off (9/9) |
| M&M's - Blast! | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Maya the Bee - The Great Adventure | off (11/11) | off (11/11) | off (11/11) | off (11/11) |
| Mike Tyson Boxing | off (3/3) | off (3/3) | off (3/3) | off (3/3) |
| Mortal Kombat Advance | off (7/7) | off (7/7) | off (7/7) | off (7/7) |
| NBA Jam 2002 | off (2/2) | off (2/2) | off (2/2) | off (2/2) |
| Next Generation Tennis | off (3/3) | off (3/3) | off (3/3) | off (3/3) |
| Pinky and the Brain - The Master Plan | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Planet of the Apes | off (4/4) | off (4/4) | off (4/4) | off (4/4) |
| Power Rangers - Time Force | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Powerpuff Girls, The - Mojo Jojo A-Go-Go | off (11/11) | off (11/11) | off (11/11) | off (11/11) |
| Salt Lake 2002 | off (4/4) | off (4/4) | off (4/4) | off (4/4) |
| Santa Claus Junior | off (11/11) | off (11/11) | off (11/11) | off (11/11) |
| Spider-Man - Mysterio's Menace | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| SpongeBob SquarePants - Revenge of The Flying Dutchman | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Tang Tang | off (8/8) | off (8/8) | off (8/8) | off (8/8) |
| Tony Hawk's Pro Skater 3 | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Treasure Planet | off (12/12) | off (12/12) | off (12/12) | off (12/12) |

## Shared PCM recordings

Across the GAX 2 games, **747** distinct recordings were heard. **67** of them occur in two or more games (the most widely used one in 10 games). Identical sample data, or the same length within 0.5% with matching envelope and spectrum, counts as the same recording.

| GAX 2 game | recordings heard | shared with other GAX 2 games | share |
| --- | --- | --- | --- |
| American Tail, An - Fievel's Gold Rush | 21 | 1 | 5% |
| Bruce Lee - Return of the Legend | 43 | 1 | 2% |
| CT Special Forces | 18 | 1 | 6% |
| Caesars Palace Advance - Millennium Gold Edition | 8 | 3 | 38% |
| Comix Zone | 12 | 3 | 25% |
| Crash Bandicoot - The Huge Adventure [Crash Bandicoot XS] [Crash Bandicoot Advance] | 51 | 6 | 12% |
| Dark Arena | 6 | 5 | 83% |
| Dexter's Laboratory - Deesaster Strikes! | 10 | 8 | 80% |
| Downforce | 26 | 4 | 15% |
| F-14 Tomcat | 11 | 9 | 82% |
| FILA Decathlon | 21 | 8 | 38% |
| Frogger Advance - The Great Quest | 68 | 2 | 3% |
| Ice Age | 16 | 14 | 88% |
| Jackie Chan Adventures - Legend of the Dark Hand | 14 | 3 | 21% |
| M&M's - Blast! | 24 | 0 | 0% |
| Maya the Bee - The Great Adventure | 69 | 7 | 10% |
| Mike Tyson Boxing | 10 | 6 | 60% |
| Mortal Kombat Advance | 12 | 1 | 8% |
| NBA Jam 2002 | 6 | 2 | 33% |
| Next Generation Tennis | 25 | 11 | 44% |
| Pinky and the Brain - The Master Plan | 84 | 0 | 0% |
| Planet of the Apes | 12 | 12 | 100% |
| Power Rangers - Time Force | 33 | 16 | 48% |
| Powerpuff Girls, The - Mojo Jojo A-Go-Go | 24 | 15 | 62% |
| Salt Lake 2002 | 7 | 4 | 57% |
| Santa Claus Junior | 35 | 9 | 26% |
| Spider-Man - Mysterio's Menace | 42 | 6 | 14% |
| SpongeBob SquarePants - Revenge of The Flying Dutchman | 52 | 1 | 2% |
| Tang Tang | 12 | 8 | 67% |
| Tony Hawk's Pro Skater 3 | 48 | 7 | 15% |
| Treasure Planet | 40 | 7 | 18% |

Most shared pairs: Dexter's Laboratory - Deesaster Strikes! + Planet of the Apes (7); Ice Age + Planet of the Apes (7); Ice Age + Santa Claus Junior (7); Dark Arena + Dexter's Laboratory - Deesaster Strikes! (5); Dexter's Laboratory - Deesaster Strikes! + Ice Age (5); F-14 Tomcat + Power Rangers - Time Force (5); Maya the Bee - The Great Adventure + Powerpuff Girls, The - Mojo Jojo A-Go-Go (5); Next Generation Tennis + Tony Hawk's Pro Skater 3 (5); Santa Claus Junior + Treasure Planet (5); Dark Arena + Ice Age (4); Dark Arena + Planet of the Apes (4); Dark Arena + Santa Claus Junior (4); Dexter's Laboratory - Deesaster Strikes! + Santa Claus Junior (4); Downforce + FILA Decathlon (4); FILA Decathlon + Spider-Man - Mysterio's Menace (4).

For an MP2000 game the same measure is the share of its recordings that also occur in other games by the same developer. MP2000 games with recordings identical to ones in GAX 2 games: none.

## Method

* **Per song:** PSG notes start when a channel starts sounding, its level jumps up (re-trigger) or its pitch moves by ¾ semitone or more. ADSR is read from the per-frame envelope level of each note: attack = frames to 95% of the peak; sustain = the longest flat stretch after the peak; decay = frames from peak to that stretch; release = frames after it (MP2000 PCM: frames after the key-off flag). Role: noise = percussion; tone channels by median pitch (bass below E3, mid to G4, high above).
* **Wave channel:** the 32 (or 64) nibbles playing each frame, reduced to one period (a buffer holding the waveform twice counts once, an octave up), rotated so the fundamental starts at a rising zero, unit RMS, averaged over every frame it sounds.
* **Loudness:** PSG per channel from the hardware state (envelope level × NR50 master × PSG ratio, wave scaled by its waveform RMS) as dB of one full-scale square; PSG and PCM output levels in dBFS from the two separate renders (DirectSound only, PSG only), "while playing" = 100 ms blocks above −60 dBFS.
* **PCM samples:** MP2000 from each DirectSound channel's WaveData (loop flag, loop start, size, rate = freq/1024, i.e. the rate at key 60); GAX from the song-channel records in the engine's work RAM (found again in every song: the instrument pointer, the read position with 11 fraction bits, the pitch, the envelope level and the channel volume) and the instrument the record points to: its first sounding row names a slot (tuning, loop start and end, ping-pong flag) and a sample, read from the sample table of the song whose instrument table lists the instrument. GAX stores no sample rate, and games tune a sample either in its slot (tuning in 1/32 semitone) or in the instrument rows (most Vicarious Visions games leave every slot at 0), so a GAX sample's rate is the rate it is played at (the median over its notes), as for MP2000 samples whose header holds no usable rate. GAX 3 samples are unsigned 8-bit and are compared as signed data. Drum = not looping and no clear period (autocorrelation peak after the first zero crossing below 0.5). Sample rate = the sample's own rate; playback rate = what it actually played at.
* **Per game:** median over its songs. **GAX 2 profile:** mean over the GAX 2 games; spread = their standard deviation.
* **Distance:** per measure |game − GAX 2| ÷ max(a fixed "clearly different" step, the GAX 2 spread), capped at 5. A measure GAX 2 has and the game lacks (a PSG channel it never uses) counts 5. Category = RMS of its measures; overall = mean of the 8 categories. Steps: 0.1–0.15 for shares of time/notes, ¼ octave for rates, ½ octave for pitch, 1–2 frames for envelope times, 0.12 for sustain levels, 3 dB for levels.
* GAX mixes in software like MP2000 (a RAM buffer DMA'd to FIFO A), so its hardware handling is directly comparable.
* Nothing here contains ROM data, samples or audio; the scripts read GSF sets you supply.
