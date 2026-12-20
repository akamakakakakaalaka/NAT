# Which MP2000 game is closest to Konami's GUN GBA sound driver, in the songs it plays without the PSG?

**Barbie Diaries, The - High School Mystery** (2006, Gorilla Systems) is the closest of 341 MP2000 games, overall distance **0.81**. Next: Yu-Gi-Oh! Destiny Board Traveler [Yu-Gi-Oh! - Sugoroku no Sugoroku] (2004) 0.84; Splinter Cell - Pandora Tomorrow (2004) 0.92; Ultra Keibitai - Monster Attack (2004) 0.92; Dragon Ball Z - Supersonic Warriors [Dragon Ball Z - Bukuu Tougeki] (2004) 0.92.

Distances are in units of "clearly different" (see *Method*): 0 is identical to the GUN PCM-only average, 1 is one clear step away, 5 is the cap. For reference, the GUN PCM-only games themselves sit at 0.43–0.99 from their own average.

Closest game per category:

| category | closest MP2000 game | distance | runner-up |
| --- | --- | --- | --- |
| Hardware handling | Yu-Gi-Oh! Destiny Board Traveler [Yu-Gi-Oh! - Sugoroku no Sugoroku] (2004) | 0.39 | Pinball Tycoon - Trigger Finger Challenge 0.39 |
| PCM recordings shared between games | Zone of the Enders - The Fist of Mars [Z.O.E 2173 - Testament] (2001) | 0.09 | Barbie Diaries, The - High School Mystery 0.28 |
| PCM loop patterns | Disney Princess (2003) | 0.36 | Hobbit, The [Hobbit no Bouken - Lord of the Rings Hajimari no Monogatari] 0.37 |
| PCM ADSR | Sylvanian Families - Yousei no Stick to Fushigi no Ki - Marron-inu no Onnanoko (2003) | 0.17 | Yu-Gi-Oh! Destiny Board Traveler [Yu-Gi-Oh! - Sugoroku no Sugoroku] 0.23 |
| PCM channel use | Mega Man Zero 3 [Rockman Zero 3] (2004) | 0.28 | Wagamama Fairy Mirumo de Pon! - Taisen Mahou-dama 0.29 |
| PCM loudness | Mega Man Battle Chip Challenge [Rockman EXE Battle Chip GP] (2003) | 0.09 | Sabrina the Teenage Witch - Potion Commotion 0.10 |
| PCM sample rate | Shrek - Reekin' Havoc (2003) | 0.42 | Texas Hold 'em Poker 0.42 |

## Data

* **GUN PCM-only driver:** 10 games, 158 songs. Each game counts once in the average, whatever its number of songs: Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki, Gegege no Kitarou - Kikiippatsu! Youkai Rettou, Kami no Kijutsu - Illusion of the Evil Eyes, Mermaid Melody - Pichi Pichi Pitch, Mermaid Melody - Pichi Pichi Pitch - Pichi Pichitto Live Start!, Minna no Ouji-sama, Shaman King - Master of Spirits 2, Yu-Gi-Oh! 7 Trials to Glory - World Championship Tournament 2005 [Yu-Gi-Oh! Duel Monsters International 2], Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King], Yu-Gi-Oh! World Championship Tournament 2004 [Yu-Gi-Oh! Duel Monsters Expert 3].
* **MP2000:** 341 games, 3364 songs (up to 12 BGM tracks per game, spread over its track list; tracks of 25 s or more; the first 120 s of each).
* Every song was played on the mGBA core (`tools/gsf2wav`) twice: DirectSound only with a per-frame log (`--deep`: sound registers, PSG state, DMA source addresses, FIFO levels, MP2000 SoundInfo and all channel structs), then PSG only, plus a third run logging the GUN mixer's channel records every frame (`--probe`). Everything below is measured from those runs.

PCM-only comparison: only the GUN songs in which no PSG channel plays a note, from every game with at least 3 such songs (10 games: Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki 11 of 30, Gegege no Kitarou - Kikiippatsu! Youkai Rettou 8 of 34, Kami no Kijutsu - Illusion of the Evil Eyes 7 of 37, Mermaid Melody - Pichi Pichi Pitch 14 of 14, Mermaid Melody - Pichi Pichi Pitch - Pichi Pichitto Live Start! 43 of 43, Minna no Ouji-sama 22 of 32, Shaman King - Master of Spirits 2 12 of 26, Yu-Gi-Oh! 7 Trials to Glory - World Championship Tournament 2005 [Yu-Gi-Oh! Duel Monsters International 2] 22 of 27, Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] 8 of 40, Yu-Gi-Oh! World Championship Tournament 2004 [Yu-Gi-Oh! Duel Monsters Expert 3] 11 of 12). Against them, only the MP2000 games in which no PSG channel plays a note in any measured song: 341 of the 764 MP2000 games. Both sides are DirectSound only, so the four PSG categories and the two PSG hardware settings (PSG/DirectSound mix ratio, NR50 master volume) are left out; the overall distance is the mean of the other 7 categories. Left out with fewer such songs: Hikaru no Go 2 1 of 24, Shaman King - Master of Spirits 1 of 26, Tennis no Ouji-sama - Aim at the Victory! 2 of 21, Tennis no Ouji-sama - Genius Boys Academy 1 of 13, Yu-Gi-Oh! Ultimate Masters - World Championship 2006 [Yu-Gi-Oh! Duel Monsters Expert 2006] 1 of 20. The other 13 GUN games use the PSG in every measured song.

## Overall ranking (top 40)

| # | game | year | developer | songs | overall | Hardware handling | Shared PCM recordings | PCM loop patterns | PCM ADSR | PCM channel use | PCM loudness | PCM sample rate | recordings shared with GUN PCM-only games |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Barbie Diaries, The - High School Mystery | 2006 | Gorilla Systems | 8 | **0.81** | 0.87 | 0.28 | 1.91 | 0.38 | 0.99 | 0.23 | 1.01 | 0 |
| 2 | Yu-Gi-Oh! Destiny Board Traveler [Yu-Gi-Oh! - Sugoroku no Sugoroku] | 2004 | KCE Japan | 12 | **0.84** | 0.39 | 1.19 | 0.75 | 0.23 | 0.80 | 0.80 | 1.76 | 7 |
| 3 | Splinter Cell - Pandora Tomorrow | 2004 | Ubisoft | 12 | **0.92** | 0.41 | 1.41 | 2.36 | 0.48 | 0.33 | 0.23 | 1.22 | 0 |
| 4 | Ultra Keibitai - Monster Attack | 2004 | Rocket Company | 12 | **0.92** | 1.07 | 1.74 | 1.75 | 0.34 | 0.36 | 0.38 | 0.82 | 0 |
| 5 | Dragon Ball Z - Supersonic Warriors [Dragon Ball Z - Bukuu Tougeki] | 2004 | Arc System Works, cavia | 12 | **0.92** | 1.07 | 1.41 | 1.60 | 0.34 | 0.82 | 0.20 | 1.02 | 0 |
| 6 | Zoids Saga - Fuzors | 2004 | Amedio | 12 | **0.93** | 0.68 | 2.40 | 1.09 | 0.26 | 0.94 | 0.24 | 0.88 | 0 |
| 7 | Mega Man Zero 3 [Rockman Zero 3] | 2004 | Inti Creates | 12 | **0.94** | 0.93 | 1.12 | 1.92 | 0.88 | 0.28 | 0.26 | 1.16 | 0 |
| 8 | ESPN Winter X-Games Snowboarding 2002 [ESPN Winter X-Games Snowboarding 2] | 2001 | KCE Osaka | 8 | **0.94** | 0.92 | 1.32 | 1.37 | 1.06 | 0.35 | 0.26 | 1.31 | 0 |
| 9 | Smashing Drive | 2004 | Raylight | 6 | **0.98** | 0.91 | 1.52 | 0.64 | 1.06 | 0.70 | 0.41 | 1.63 | 0 |
| 10 | Sylvanian Families - Fashion Designer ni Naritai! - Kurumi-risu no Onnanoko | 2004 | Epoch | 12 | **1.01** | 0.68 | 2.44 | 1.26 | 0.29 | 1.08 | 0.32 | 1.00 | 0 |
| 11 | SD Gundam G Generation Advance | 2003 | Vanguard Works | 12 | **1.01** | 0.74 | 1.33 | 1.99 | 0.90 | 0.97 | 0.34 | 0.81 | 0 |
| 12 | Open Season | 2006 | Ubisoft Montreal | 12 | **1.02** | 0.41 | 1.49 | 1.23 | 0.32 | 0.48 | 0.53 | 2.67 | 0 |
| 13 | Shin-chan - Aventura en Cineland [Crayon Shin-chan - Arashi wo Yobu Cinema-Land no Daibouken!] | 2004 | Inti Creates | 12 | **1.02** | 0.93 | 1.37 | 1.32 | 1.01 | 0.82 | 0.80 | 0.89 | 0 |
| 14 | Naruto - Konoha Senki | 2003 | Tomy | 12 | **1.03** | 0.68 | 2.29 | 1.30 | 0.34 | 0.97 | 0.44 | 1.20 | 0 |
| 15 | Backyard Baseball 2006 | 2005 | Game Brains | 3 | **1.03** | 0.53 | 2.02 | 1.84 | 0.36 | 1.15 | 0.30 | 1.01 | 0 |
| 16 | Space Channel 5 - Ulula's Cosmic Attack | 2003 | Art | 12 | **1.04** | 0.70 | 0.91 | 1.00 | 2.05 | 0.98 | 0.28 | 1.38 | 0 |
| 17 | Advance Guardian Heroes | 2004 | Treasure | 12 | **1.05** | 1.63 | 0.91 | 0.92 | 0.68 | 0.57 | 0.32 | 2.34 | 0 |
| 18 | Sylvanian Families - Yousei no Stick to Fushigi no Ki - Marron-inu no Onnanoko | 2003 | Epoch | 12 | **1.06** | 0.68 | 2.44 | 1.53 | 0.17 | 1.01 | 0.50 | 1.07 | 0 |
| 19 | Hajime no Ippo - The Fighting! | 2002 | Treasure | 12 | **1.06** | 0.40 | 1.16 | 0.84 | 0.70 | 0.88 | 1.08 | 2.32 | 0 |
| 20 | Mega Man Zero 2 [Rockman Zero 2] | 2003 | Inti Creates | 12 | **1.06** | 0.93 | 1.10 | 2.05 | 1.32 | 0.41 | 0.75 | 0.84 | 0 |
| 21 | Whistle! - Dai-37-kai Tokyo-to Chuugakkou Sougou Taiiku Soccer Taikai | 2003 | KCE Japan, Intense | 12 | **1.06** | 0.53 | 1.40 | 1.65 | 0.62 | 1.14 | 1.12 | 0.97 | 0 |
| 22 | Sega Rally Championship | 2002 | Sega Rosso, Dice | 12 | **1.06** | 1.31 | 1.38 | 1.27 | 0.38 | 0.42 | 0.45 | 2.22 | 0 |
| 23 | Kirby & The Amazing Mirror [Hoshi no Kirby - Kagami no Daimeikyuu] | 2004 | Flagship, HAL Laboratory | 12 | **1.07** | 0.68 | 0.60 | 2.66 | 0.78 | 1.15 | 0.88 | 0.77 | 0 |
| 24 | Brick Em' All [Simple 2960 Tomodachi Series Vol. 2 - The Block Kuzushi] | 2003 | Access | 6 | **1.08** | 0.53 | 2.78 | 1.61 | 0.50 | 0.70 | 0.33 | 1.08 | 0 |
| 25 | Wizardry Summoner | 2001 | Fupac | 12 | **1.08** | 0.59 | 2.67 | 1.30 | 0.93 | 0.58 | 0.41 | 1.07 | 0 |
| 26 | TMNT [TMNT - Teenage Mutant Ninja Turtles] | 2007 | Ubisoft Montreal | 12 | **1.08** | 0.87 | 1.34 | 0.77 | 0.36 | 0.69 | 0.53 | 3.01 | 0 |
| 27 | One Piece | 2005 | Dimps | 12 | **1.09** | 0.97 | 1.42 | 1.64 | 0.68 | 1.39 | 0.28 | 1.23 | 0 |
| 28 | Boboboubo Boubobo - Ougi 87.5 Bakuretsu Hanage Shinken | 2002 | Rokumendo | 12 | **1.09** | 0.92 | 1.66 | 1.19 | 0.99 | 0.76 | 0.81 | 1.31 | 0 |
| 29 | Cinnamoroll - Koko ni Iru yo | 2003 | A.I | 10 | **1.10** | 0.74 | 0.97 | 2.12 | 0.84 | 0.76 | 0.93 | 1.31 | 0 |
| 30 | Monster Rancher Advance 2 [Monster Farm Advance 2] | 2002 | Tecmo, Graphic Research | 12 | **1.11** | 0.65 | 2.06 | 1.43 | 1.51 | 1.22 | 0.16 | 0.77 | 0 |
| 31 | Combat Choro Q - Advance Daisakusen | 2002 | Access | 12 | **1.12** | 0.53 | 1.67 | 2.43 | 0.92 | 0.97 | 0.22 | 1.13 | 0 |
| 32 | Tomato Adventure | 2002 | Graphic Research, AlphaDream | 12 | **1.12** | 0.66 | 2.06 | 1.15 | 1.80 | 0.86 | 0.55 | 0.79 | 0 |
| 33 | Daisuki Teddy | 2002 | Future Creates | 12 | **1.14** | 0.92 | 1.66 | 1.82 | 0.52 | 0.91 | 0.79 | 1.32 | 0 |
| 34 | Pinball Tycoon - Trigger Finger Challenge | 2003 | Ignition | 7 | **1.14** | 0.39 | 2.29 | 1.90 | 0.89 | 1.22 | 0.32 | 0.97 | 0 |
| 35 | Oshaberi Inko Club | 2002 | Alpha Unit | 10 | **1.14** | 0.53 | 1.84 | 1.87 | 1.35 | 0.63 | 0.62 | 1.17 | 0 |
| 36 | Kong - The 8th Wonder of the World [King Kong - The Official Game of the Movie] | 2005 | Ubisoft Montreal | 12 | **1.15** | 0.41 | 1.23 | 1.22 | 0.43 | 0.80 | 0.57 | 3.36 | 0 |
| 37 | Mario Pinball Land [Super Mario Ball] | 2004 | Fuse | 12 | **1.15** | 0.39 | 1.48 | 1.25 | 0.48 | 0.93 | 0.88 | 2.63 | 0 |
| 38 | Boboboubo Boubobo - Bakutou Hajike Taisen | 2004 | Rokumendo | 12 | **1.15** | 1.34 | 1.07 | 0.81 | 0.61 | 1.35 | 0.56 | 2.30 | 0 |
| 39 | Super Real Mahjong - Dousoukai | 2004 | Seta | 12 | **1.15** | 1.07 | 1.62 | 2.37 | 0.71 | 0.67 | 0.45 | 1.17 | 0 |
| 40 | Mega Man Battle Chip Challenge [Rockman EXE Battle Chip GP] | 2003 | Inti Creates | 12 | **1.15** | 0.68 | 2.67 | 1.66 | 0.57 | 1.18 | 0.09 | 1.23 | 0 |

The full list is in `ranking.csv`.

## The GUN PCM-only games against their own average

Each GUN PCM-only game against the GUN PCM-only average it is part of: how far the driver's own games spread, category by category.

| game | overall | Hardware handling | Shared PCM recordings | PCM loop patterns | PCM ADSR | PCM channel use | PCM loudness | PCM sample rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki | 0.43 | 0.38 | 0.49 | 0.71 | 0.30 | 0.57 | 0.25 | 0.33 |
| Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] | 0.48 | 0.38 | 0.18 | 1.25 | 0.49 | 0.41 | 0.29 | 0.35 |
| Yu-Gi-Oh! World Championship Tournament 2004 [Yu-Gi-Oh! Duel Monsters Expert 3] | 0.49 | 0.42 | 0.40 | 0.62 | 0.56 | 0.63 | 0.18 | 0.61 |
| Yu-Gi-Oh! 7 Trials to Glory - World Championship Tournament 2005 [Yu-Gi-Oh! Duel Monsters International 2] | 0.51 | 0.41 | 0.94 | 0.56 | 0.19 | 0.35 | 0.39 | 0.72 |
| Shaman King - Master of Spirits 2 | 0.52 | 0.41 | 1.27 | 0.59 | 0.37 | 0.48 | 0.17 | 0.34 |
| Minna no Ouji-sama | 0.58 | 0.36 | 0.46 | 0.65 | 0.36 | 0.63 | 1.02 | 0.62 |
| Mermaid Melody - Pichi Pichi Pitch | 0.64 | 0.58 | 0.55 | 0.72 | 0.23 | 0.79 | 0.78 | 0.83 |
| Mermaid Melody - Pichi Pichi Pitch - Pichi Pichitto Live Start! | 0.65 | 0.57 | 1.31 | 0.68 | 0.23 | 0.70 | 0.32 | 0.76 |
| Gegege no Kitarou - Kikiippatsu! Youkai Rettou | 0.80 | 0.39 | 1.00 | 0.82 | 0.70 | 1.38 | 0.23 | 1.11 |
| Kami no Kijutsu - Illusion of the Evil Eyes | 0.99 | 0.59 | 1.96 | 1.45 | 0.52 | 0.92 | 0.35 | 1.16 |

## GUN PCM-only profile against MP2000, category by category

GUN PCM-only = mean of the 10 games (± their spread). MP2000 = median over the ranked MP2000 games (no PSG). Last column: Barbie Diaries, The - High School Mystery.

### Hardware handling

Closest: Yu-Gi-Oh! Destiny Board Traveler [Yu-Gi-Oh! - Sugoroku no Sugoroku] 0.39, Pinball Tycoon - Trigger Finger Challenge 0.39, Mario Pinball Land [Super Mario Ball] 0.39, Altered Beast - Guardian of the Realms 0.39, Nihon Pro Mahjong Renmei Kounin - Tetsuman Advance - Menkyo Kaiden Series 0.39, Ecks vs. Sever 0.39, Shimura Ken no Baka Tonosama - Bakushou Tenka Touitsu Game 0.39, Get! Boku no Mushi Tsukamaete 0.39, Golden Sun [Ougon no Taiyou – Hirakareshi Fuuin] 0.39, Santa Claus Saves the Earth 0.39.

| measure | GUN PCM-only | ± | MP2000 median | Barbie Diaries, The - High School Mystery |
| --- | --- | --- | --- | --- |
| DirectSound voices available (log2) | 8.1 | 0.16 | 10.0 | 7.0 |
| FIFOs at 100 % volume | 100% | 0.00 | 100% | 100% |
| FIFOs in use | 200% | 0.00 | 200% | 100% |
| FIFOs routed to both speakers | 30% | 0.46 | 0% | 100% |
| PCM from a RAM mix buffer | 49% | 0.49 | 100% | 100% |
| PCM output rate (octaves) | 20.9 kHz | 0.02 | 18.2 kHz | 21.0 kHz |
| PCM streamed by DMA straight from ROM | 0% | 0.00 | 0% | 0% |
| SOUNDBIAS resolution setting | 1.00 | 0.00 | 1.00 | 1.00 |
| timer retunes per second (log2 1+n) | 0.0 | 0.00 | 0.0 | 0.0 |
| timers driving the FIFOs | 100% | 0.00 | 100% | 100% |

### Shared PCM recordings

Closest: Zone of the Enders - The Fist of Mars [Z.O.E 2173 - Testament] 0.09, Barbie Diaries, The - High School Mystery 0.28, Cheetah Girls, The 0.58, Kirby & The Amazing Mirror [Hoshi no Kirby - Kagami no Daimeikyuu] 0.60, Fire Emblem - The Sacred Stones [Fire Emblem - Seima no Kouseki] 0.63, Get Ride! Amdriver - Senkou no Hero Tanjou! 0.73, Spy Kids 3-D - Game Over 0.76, Kiwame Mahjong Deluxe - Mirai Senshi 21 0.82, Spyro - Season of Ice [Spyro Advance] 0.85, Tarzan - Return to the Jungle 0.87.

| measure | GUN PCM-only | ± | MP2000 median | Barbie Diaries, The - High School Mystery |
| --- | --- | --- | --- | --- |
| distinct recordings heard (log2) | 95.8 | 0.76 | 27.0 | 91.0 |
| recordings shared with the same developer's other games | 24% | 0.14 | 1% | 19% |

### PCM loop patterns

Closest: Disney Princess 0.36, Hobbit, The [Hobbit no Bouken - Lord of the Rings Hajimari no Monogatari] 0.37, Wanwan Meitantei 0.52, Peter Pan - The Motion Picture Event 0.52, Star Wars Episode III - Revenge of the Sith 0.53, Card Captor Sakura - Sakura Card-hen - Sakura to Card to Otomodachi 0.59, Aka-chan Doubutsuen 0.62, Majokko Cream-chan no Gokko Series 2 - Kisekae Angel Charisma Tennin Ikusei Game 0.63, Smashing Drive 0.64, Yu-Gi-Oh! Destiny Board Traveler [Yu-Gi-Oh! - Sugoroku no Sugoroku] 0.75.

| measure | GUN PCM-only | ± | MP2000 median | Barbie Diaries, The - High School Mystery |
| --- | --- | --- | --- | --- |
| all notes on a looping sample | 39% | 0.09 | 52% | 14% |
| drum samples: notes on a looping sample | 0% | 0.00 | 0% | 0% |
| drum samples: sample length (log2 ms) | 225 ms | 0.49 | 175 ms | 173 ms |
| melodic samples: notes on a looping sample | 53% | 0.15 | 73% | 24% |
| melodic samples: sample length (log2 ms) | 908 ms | 0.40 | 652 ms | 352 ms |
| melodic: loop length (log2 ms) | 515 ms | 0.66 | 216 ms | 154 ms |
| melodic: loop start (of sample) | 43% | 0.15 | 60% | 80% |
| melodic: loops under 50 ms | 3% | 0.10 | 0% | 0% |

### PCM ADSR

Closest: Sylvanian Families - Yousei no Stick to Fushigi no Ki - Marron-inu no Onnanoko 0.17, Yu-Gi-Oh! Destiny Board Traveler [Yu-Gi-Oh! - Sugoroku no Sugoroku] 0.23, Zoids Saga - Fuzors 0.26, Sylvanian Families - Fashion Designer ni Naritai! - Kurumi-risu no Onnanoko 0.29, Peter Pan - The Motion Picture Event 0.31, LEGO Bionicle 0.31, Open Season 0.32, Prince of Persia - The Sands of Time 0.33, SpongeBob's Atlantis SquarePantis 0.33, Dragon Ball Z - Supersonic Warriors [Dragon Ball Z - Bukuu Tougeki] 0.34.

| measure | GUN PCM-only | ± | MP2000 median | Barbie Diaries, The - High School Mystery |
| --- | --- | --- | --- | --- |
| drum samples: attack (frames) | 0.00 | 0.00 | 0.00 | 0.12 |
| drum samples: decay (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| drum samples: envelope type | flat 100% | 0.00 | – | flat 100% |
| drum samples: note length (log2 frames) | 9 | 0.44 | 7 | 10 |
| drum samples: release (frames) | 0.00 | 0.00 | 0.00 | 0.27 |
| drum samples: sustain (of peak) | 100% | 0.00 | 100% | 100% |
| melodic samples: attack (frames) | 0.46 | 0.63 | 0.00 | 0.00 |
| melodic samples: decay (frames) | 0.00 | 0.00 | 0.00 | 0.00 |
| melodic samples: envelope type | flat 96% | 0.03 | – | flat 75%, decay-sustain 25% |
| melodic samples: note length (log2 frames) | 14 | 0.39 | 16 | 16 |
| melodic samples: release (frames) | 1.06 | 0.93 | 3.90 | 2.09 |
| melodic samples: sustain (of peak) | 100% | 0.00 | 100% | 99% |

### PCM channel use

Closest: Mega Man Zero 3 [Rockman Zero 3] 0.28, Wagamama Fairy Mirumo de Pon! - Taisen Mahou-dama 0.29, Hi Hi Puffy Ami Yumi - Puffy Ami Yumi and the Manga Madman! (Beta) (200X-01-23)(Altron)(D3 Publisher)[GBA] 0.29, Splinter Cell - Pandora Tomorrow 0.33, All Grown Up! - Express Yourself 0.34, ESPN Winter X-Games Snowboarding 2002 [ESPN Winter X-Games Snowboarding 2] 0.35, Flushed Away 0.35, Ultra Keibitai - Monster Attack 0.36, Prince of Persia - The Sands of Time 0.38, Snap Kid's 0.40.

| measure | GUN PCM-only | ± | MP2000 median | Barbie Diaries, The - High School Mystery |
| --- | --- | --- | --- | --- |
| PCM notes that are drums | 19% | 0.08 | 22% | 41% |
| PCM voices sounding at once | 4.20 | 0.77 | 4.87 | 4.89 |
| drum samples: notes per second (log2 1+n) | 2.9 | 0.64 | 4.1 | 6.2 |
| melodic samples: notes per second (log2 1+n) | 9.7 | 0.48 | 11.3 | 7.0 |
| time with 2+ PCM voices | 98% | 0.02 | 98% | 100% |
| time with 3+ PCM voices | 92% | 0.09 | 91% | 94% |
| time with any PCM | 100% | 0.00 | 100% | 100% |

### PCM loudness

Closest: Mega Man Battle Chip Challenge [Rockman EXE Battle Chip GP] 0.09, Sabrina the Teenage Witch - Potion Commotion 0.10, All Grown Up! - Express Yourself 0.11, Shin Megami Tensei Devil Children - Koori no Sho 0.12, Virtua Tennis 0.13, Inspector Gadget Racing 0.13, Minami no Umi no Odyssey 0.14, Splinter Cell 0.14, Monster Rancher Advance 2 [Monster Farm Advance 2] 0.16, Higanbana 0.16.

| measure | GUN PCM-only | ± | MP2000 median | Barbie Diaries, The - High School Mystery |
| --- | --- | --- | --- | --- |
| PCM loudness range (dB) | 6.7 | 1.56 | 7.3 | 7.1 |
| PCM output overall (dBFS) | -25.8 | 1.33 | -27.8 | -26.8 |
| PCM output while playing (dBFS) | -25.8 | 1.33 | -27.8 | -26.7 |
| PCM peak (dBFS) | -10.9 | 1.50 | -12.2 | -10.9 |

### PCM sample rate

Closest: Shrek - Reekin' Havoc 0.42, Texas Hold 'em Poker 0.42, Kid's Cards 0.42, Meet the Robinsons 0.45, Water Looper Mutsu 0.46, J.League Winning Eleven Advance 2002 0.46, Dancing Sword - Senkou 0.69, Shin Megami Tensei Devil Children - Koori no Sho 0.77, Kirby & The Amazing Mirror [Hoshi no Kirby - Kagami no Daimeikyuu] 0.77, Monster Rancher Advance 2 [Monster Farm Advance 2] 0.77.

| measure | GUN PCM-only | ± | MP2000 median | Barbie Diaries, The - High School Mystery |
| --- | --- | --- | --- | --- |
| all notes: sample rate (octaves) | 17.4 kHz | 0.21 | 15.8 kHz | 21.0 kHz |
| all notes: spread of sample rates (IQR, octaves) | 0.03 | 0.06 | 0.00 | 0.00 |
| distinct recordings at 16 kHz or more | 67% | 0.31 | 40% | 94% |
| distinct recordings: median sample rate (octaves) | 17.4 kHz | 0.21 | 15.8 kHz | 21.0 kHz |
| drum samples: playback rate (octaves) | 17.0 kHz | 0.20 | 15.8 kHz | 21.0 kHz |
| drum samples: sample rate (octaves) | 17.0 kHz | 0.20 | 16.0 kHz | 21.0 kHz |
| drum samples: spread of sample rates (IQR, octaves) | 0.00 | 0.00 | 0.00 | 0.00 |
| melodic samples: playback rate (octaves) | 17.2 kHz | 0.24 | 16.2 kHz | 21.0 kHz |
| melodic samples: sample rate (octaves) | 16.9 kHz | 0.21 | 14.9 kHz | 21.0 kHz |
| melodic samples: spread of sample rates (IQR, octaves) | 0.03 | 0.06 | 0.00 | 0.31 |

## GUN PCM-only: how the PCM channels are used

A software mixer in IWRAM mixes the voices into a RAM buffer that DMA streams to the FIFOs; each mixer channel record holds the read position in ROM, the bytes left, the resampling step and a volume byte; PCM ADSR is read from that volume byte frame by frame. Game averages: 4.20 PCM voices sounding at once (95th percentile 6.2, most 6.8); 8.2 mixer channels used per song; PCM sounding 100% of the time, two or more voices 98%, three or more 92%.

| notes on | notes/s | drum notes | notes on looping samples | sample rate | playback rate | time busy |
| --- | --- | --- | --- | --- | --- | --- |
| melodic samples | 10.3 | 0% | 53% | 17.1 kHz | 17.4 kHz | 358% |
| drum samples | 3.3 | 100% | 0% | 17.2 kHz | 17.2 kHz | 72% |
| all notes | 13.2 | 19% | 39% | 17.6 kHz | 17.5 kHz | 421% |


## Shared PCM recordings

Across the GUN PCM-only games, **934** distinct recordings were heard. **118** of them occur in two or more games (the most widely used one in 4 games). Identical sample data, or the same length within 0.5% with matching envelope and spectrum, counts as the same recording.

| GUN PCM-only game | recordings heard | shared with other GUN PCM-only games | share |
| --- | --- | --- | --- |
| Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki | 119 | 19 | 16% |
| Gegege no Kitarou - Kikiippatsu! Youkai Rettou | 70 | 4 | 6% |
| Kami no Kijutsu - Illusion of the Evil Eyes | 27 | 1 | 4% |
| Mermaid Melody - Pichi Pichi Pitch | 129 | 41 | 32% |
| Mermaid Melody - Pichi Pichi Pitch - Pichi Pichitto Live Start! | 247 | 43 | 17% |
| Minna no Ouji-sama | 117 | 37 | 32% |
| Shaman King - Master of Spirits 2 | 90 | 45 | 50% |
| Yu-Gi-Oh! 7 Trials to Glory - World Championship Tournament 2005 [Yu-Gi-Oh! Duel Monsters International 2] | 95 | 41 | 43% |
| Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] | 84 | 21 | 25% |
| Yu-Gi-Oh! World Championship Tournament 2004 [Yu-Gi-Oh! Duel Monsters Expert 3] | 108 | 18 | 17% |

Most shared pairs: Mermaid Melody - Pichi Pichi Pitch - Pichi Pichitto Live Start! + Yu-Gi-Oh! 7 Trials to Glory - World Championship Tournament 2005 [Yu-Gi-Oh! Duel Monsters International 2] (25); Shaman King - Master of Spirits 2 + Yu-Gi-Oh! 7 Trials to Glory - World Championship Tournament 2005 [Yu-Gi-Oh! Duel Monsters International 2] (25); Mermaid Melody - Pichi Pichi Pitch + Minna no Ouji-sama (24); Mermaid Melody - Pichi Pichi Pitch + Mermaid Melody - Pichi Pichi Pitch - Pichi Pichitto Live Start! (18); Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki + Shaman King - Master of Spirits 2 (16); Mermaid Melody - Pichi Pichi Pitch - Pichi Pichitto Live Start! + Shaman King - Master of Spirits 2 (16); Shaman King - Master of Spirits 2 + Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] (15); Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki + Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] (14); Minna no Ouji-sama + Yu-Gi-Oh! World Championship Tournament 2004 [Yu-Gi-Oh! Duel Monsters Expert 3] (8); Yu-Gi-Oh! 7 Trials to Glory - World Championship Tournament 2005 [Yu-Gi-Oh! Duel Monsters International 2] + Yu-Gi-Oh! World Championship Tournament 2004 [Yu-Gi-Oh! Duel Monsters Expert 3] (8); Gegege no Kitarou - Kikiippatsu! Youkai Rettou + Minna no Ouji-sama (4); Minna no Ouji-sama + Yu-Gi-Oh! 7 Trials to Glory - World Championship Tournament 2005 [Yu-Gi-Oh! Duel Monsters International 2] (3); Shaman King - Master of Spirits 2 + Yu-Gi-Oh! World Championship Tournament 2004 [Yu-Gi-Oh! Duel Monsters Expert 3] (3); Yu-Gi-Oh! GX Duel Academy [Yu-Gi-Oh! Duel Monsters GX - Mezase Duel King] + Yu-Gi-Oh! World Championship Tournament 2004 [Yu-Gi-Oh! Duel Monsters Expert 3] (3); Minna no Ouji-sama + Shaman King - Master of Spirits 2 (2).

For an MP2000 game the same measure is the share of its recordings that also occur in other games by the same developer. MP2000 games with recordings identical to ones in GUN PCM-only games: Yu-Gi-Oh! Destiny Board Traveler [Yu-Gi-Oh! - Sugoroku no Sugoroku] (7 of 102).

## Method

* **Per song:** PSG notes start when a channel starts sounding, its level jumps up (re-trigger) or its pitch moves by ¾ semitone or more. ADSR is read from the per-frame envelope level of each note: attack = frames to 95% of the peak; sustain = the longest flat stretch after the peak; decay = frames from peak to that stretch; release = frames after it (MP2000 PCM: frames after the key-off flag). Role: noise = percussion; tone channels by median pitch (bass below E3, mid to G4, high above).
* **Wave channel:** the 32 (or 64) nibbles playing each frame, reduced to one period (a buffer holding the waveform twice counts once, an octave up), rotated so the fundamental starts at a rising zero, unit RMS, averaged over every frame it sounds.
* **Loudness:** PSG per channel from the hardware state (envelope level × NR50 master × PSG ratio, wave scaled by its waveform RMS) as dB of one full-scale square; PSG and PCM output levels in dBFS from the two separate renders (DirectSound only, PSG only), "while playing" = 100 ms blocks above −60 dBFS.
* **PCM samples:** MP2000 from each DirectSound channel's WaveData (loop flag, loop start, size, rate = freq/1024, i.e. the rate at key 60); GUN from the mixer's channel records in IWRAM (read position, bytes left, step, volume; found per game) and the sample header before the data ([u32 step at the sample's own pitch][u32 length][u32 loop offset or -1]; the 2001 build with 12-byte channels uses [start][params][end] instrument entries and no loop flag, so a loop is read from the channel going back to an earlier position after running out of sample). GUN headers hold a mixer step, not a rate in Hz, so a GUN sample's own rate is the rate it plays at when the step equals that value. Drum = not looping and no clear period (autocorrelation peak after the first zero crossing below 0.5). Sample rate = the sample's own rate; playback rate = what it actually played at.
* **Per game:** median over its songs. **GUN PCM-only profile:** mean over the GUN PCM-only games; spread = their standard deviation.
* **Distance:** per measure |game − GUN PCM-only| ÷ max(a fixed "clearly different" step, the GUN PCM-only spread), capped at 5. A measure GUN PCM-only has and the game lacks (a PSG channel it never uses) counts 5. Category = RMS of its measures; overall = mean of the 7 categories. Steps: 0.1–0.15 for shares of time/notes, ¼ octave for rates, ½ octave for pitch, 1–2 frames for envelope times, 0.12 for sustain levels, 3 dB for levels.
* GUN mixes in software like MP2000 (a RAM buffer DMA'd to the FIFOs), so its hardware handling is directly comparable.
* Nothing here contains ROM data, samples or audio; the scripts read GSF sets you supply.
