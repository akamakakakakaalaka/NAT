# Which MP2000 game is closest to Shin'en's GAX Sound Engine 3?

**Shin Megami Tensei Devil Children - Puzzle de Call!** (2003, Suzak) is the closest of 764 MP2000 games, overall distance **0.88**. Next: Fruits Mura no Doubutsu-tachi (2004) 0.94; Strawberry Shortcake - Sweet Dreams (2006) 0.96; Golden Sun - The Lost Age [Ougon no Taiyou - Ushinawareshi Jidai] (2002) 0.97; Mario Golf - Advance Tour [Mario Golf - GBA Tour] (2004) 0.98.

Distances are in units of "clearly different" (see *Method*): 0 is identical to the GAX 3 average, 1 is one clear step away, 5 is the cap. For reference, the GAX 3 games themselves sit at 0.36–1.68 from their own average.

Closest game per category:

| category | closest MP2000 game | distance | runner-up |
| --- | --- | --- | --- |
| Hardware handling | International Superstar Soccer Advance [Jikkyou World Soccer Pocket 2] (2002) | 1.65 | F-Zero Climax 2.04 |
| PSG channel use | Matchbox Missions - Air, Land and Sea Rescue (2006) | 0.00 | Taiketsu! Ultra Hero 0.00 |
| PCM recordings shared between games | Nakayoshi Youchien - Sukoyaka Enji Ikusei Game (2002) | 0.08 | Danny Phantom - Urban Jungle 0.09 |
| PCM loop patterns | Duel Masters 2 - Invincible Advance (2004) | 0.35 | Dokapon [Dokapon Q - Monster Hunter!] 0.42 |
| PCM ADSR | Kuru Kuru Kururin (2001) | 0.41 | Castlevania - Harmony of Dissonance [Castlevania - Byakuya no Concerto] 0.46 |
| PCM channel use | Sengoku Kakumei Gaiden (2003) | 0.07 | Yu-Gi-Oh! - Reshef of Destruction [Yu-Gi-Oh! Duel Monsters 8 - Hametsu no Daijashin] 0.09 |
| PCM loudness | Woody Woodpecker in Crazy Castle 5 (2002) | 0.69 | Boxing Fever 0.70 |
| PCM sample rate | Youkaidou (2002) | 0.26 | Zero One 0.26 |

## Data

* **GAX 3 driver:** 88 games, 922 songs. Each game counts once in the average, whatever its number of songs: Action Man - Robot Atak, Adventures of Jimmy Neutron Boy Genius, The - Attack of the Twonkies, American Dragon - Jake Long - Rise of the Huntsclan, Ant Bully, The, Barbie and the Magic of Pegasus, Barbie in the 12 Dancing Princesses, Batman Begins, Bibi Blocksberg - Der Magische Hexenkreis, Bibi und Tina - Ferien auf dem Martinshof, Brother Bear, CT Special Forces 2 - Back in the Trenches, Cabbage Patch Kids - The Patch Puppy Rescue, Camp Lazlo - Leaky Lake Games, Cars - Mater-National Championship, Catwoman, Chicken Little, Codename - Kids Next Door - Operation S.O.D.A., Corvette, Crash Bandicoot 2 - N-Tranced [Crash Bandicoot Advance 2 - Guruguru Saimin Dai Panic!], Crash Bandicoot Purple - Ripto's Rampage [Crash Bandicoot Fusion], Crash Nitro Kart [Crash Bandicoot Bakusou! Nitro Kart], Disney's Extreme Skate Adventure, Dr. Seuss' The Cat in the Hat [NewKidCo, 2005], Drake & Josh, Ed, Edd n Eddy - The Mis-Edventures, Enchanted - Once Upon Andalasia, Finding Nemo, Ford Racing 3, Foster's Home for Imaginary Friends, Happy Feet, Harry Potter and the Goblet of Fire, Herbie - Fully Loaded, Home on the Range, Iridion II, Jazz Jackrabbit, Jet Grind Radio [Jet Set Radio], Justice League Heroes - The Flash, Kill Switch, Kim Possible 2 - Drakken's Demise, Kim Possible 3 - Team Possible, Kong - King of Atlantis, Lion King 1½, The, Lizzie McGuire 2 - Lizzie Diaries, Looney Tunes Double Pack, Madagascar, Madagascar - Operation Penguin, Maya the Bee - Sweet Gold, Mighty Beanz - Pocket Puzzles, Monster House, Monster Truck Madness, My Animal Centre in Africa, Over the Hedge, Over the Hedge - Hammy Goes Nuts, Polar Express, The, Powerpuff Girls, The - Him and Seek, Rayman Raving Rabbids [Rayman contre les Lapins Crétins], Scooby-Doo! - Mystery Mayhem, Scooby-Doo! - Unmasked, Shark Tale, Shrek 2, Shrek 2 - Beg for Mercy, Shrek the Third, Sigma Star Saga, Sims 2, The - Pets, Spider-Man 3, SpongeBob SquarePants - Battle for Bikini Bottom, SpongeBob SquarePants - Creature from the Krusty Krab, SpongeBob SquarePants - Lights, Camera, Pants, SpongeBob SquarePants Movie, The, Spyro Orange - The Cortex Conspiracy [Spyro Fusion], Tak - The Great Juju Challenge, Teen Titans, Teen Titans 2, That's So Raven, That's So Raven 2 - Supernatural Style, The Suite Life of Zack & Cody - Tipton Caper, Tony Hawk's American Sk8land, Tony Hawk's Pro Skater 4, Tony Hawk's Underground, Top Gear Rally, Trick Star, Ultimate Spider-Man, Unfabulous, Wilden Fussball-Kerle, Die - Entscheidung im Teufelstopf, Wilden Fussball-Kerle, Die - Gefahr im Wilde Kerle Land, X-Men - The Official Game, X-Men 2 - Wolverine's Revenge, everGirl.
* **MP2000:** 764 games, 8111 songs (up to 12 BGM tracks per game, spread over its track list; tracks of 25 s or more; the first 120 s of each).
* Every song was played on the mGBA core (`tools/gsf2wav`) twice: DirectSound only with a per-frame log (`--deep`: sound registers, PSG state, DMA source addresses, FIFO levels, MP2000 SoundInfo and all channel structs), then PSG only, plus a third run logging the GAX song-channel records in the engine's work RAM every frame (`--probe`). Everything below is measured from those runs.

88 GAX 3 games, 922 songs: 33 from JoshW's GSF sets and 55 from GSF rips of the ROMs (`gax/gaxrip.py`; `gaxrip_v1.py` for GAX 1.99), whose songs are measured for the length `songlen.py` finds where the rip has no length tag. GAX 3 (0x48-byte records): Action Man - Robot Atak (3.05), Adventures of Jimmy Neutron Boy Genius, The - Attack of the Twonkies (3.05), American Dragon - Jake Long - Rise of the Huntsclan (3.05A), Ant Bully, The (3.05A), Barbie and the Magic of Pegasus (3.05A), Barbie in the 12 Dancing Princesses (3.05A), Batman Begins, Bibi Blocksberg - Der Magische Hexenkreis (3.05A), Bibi und Tina - Ferien auf dem Martinshof (3.05A), Brother Bear, Cabbage Patch Kids - The Patch Puppy Rescue (3.05A-ND), Camp Lazlo - Leaky Lake Games (3.05A), Cars - Mater-National Championship (3.05B), Catwoman (3.05), Chicken Little (3.05A), Codename - Kids Next Door - Operation S.O.D.A., Corvette (3.03A), Crash Bandicoot 2 - N-Tranced [Crash Bandicoot Advance 2 - Guruguru Saimin Dai Panic!], Crash Bandicoot Purple - Ripto's Rampage [Crash Bandicoot Fusion], Crash Nitro Kart [Crash Bandicoot Bakusou! Nitro Kart], CT Special Forces 2 - Back in the Trenches (3.03A), Disney's Extreme Skate Adventure, Dr. Seuss' The Cat in the Hat [NewKidCo, 2005] (3.05), Drake & Josh (3.05A), Ed, Edd n Eddy - The Mis-Edventures (3.05A), Enchanted - Once Upon Andalasia (3.05A), everGirl (3.05A), Finding Nemo, Ford Racing 3 (3.05), Foster's Home for Imaginary Friends (3.05A), Happy Feet (3.05B), Harry Potter and the Goblet of Fire (3.05A), Herbie - Fully Loaded (3.05A), Home on the Range (3.05), Iridion II, Jazz Jackrabbit, Jet Grind Radio [Jet Set Radio], Justice League Heroes - The Flash (3.05A), Kill Switch (3.05), Kim Possible 2 - Drakken's Demise (3.05), Kim Possible 3 - Team Possible (3.05A), Kong - King of Atlantis (3.05A), Lion King 1½, The, Lizzie McGuire 2 - Lizzie Diaries (3.05), Looney Tunes Double Pack (3.05A), Madagascar, Madagascar - Operation Penguin, Maya the Bee - Sweet Gold, Mighty Beanz - Pocket Puzzles (3.05), Monster House (3.05A), Monster Truck Madness (3.03A), My Animal Centre in Africa (3.05A), Over the Hedge, Over the Hedge - Hammy Goes Nuts, Polar Express, The (3.05), Powerpuff Girls, The - Him and Seek (3.0), Rayman Raving Rabbids [Rayman contre les Lapins Crétins], Scooby-Doo! - Mystery Mayhem (3.03A), Scooby-Doo! - Unmasked (3.05A), Shark Tale, Shrek 2, Shrek 2 - Beg for Mercy, Shrek the Third, Sigma Star Saga, Sims 2, The - Pets (3.05A), Spider-Man 3, SpongeBob SquarePants - Battle for Bikini Bottom, SpongeBob SquarePants - Creature from the Krusty Krab, SpongeBob SquarePants - Lights, Camera, Pants, SpongeBob SquarePants Movie, The, Spyro Orange - The Cortex Conspiracy [Spyro Fusion], Tak - The Great Juju Challenge (3.05A), Teen Titans (3.05A), Teen Titans 2 (3.05A), That's So Raven, That's So Raven 2 - Supernatural Style (3.05A), The Suite Life of Zack & Cody - Tipton Caper (3.05A), Tony Hawk's American Sk8land, Tony Hawk's Pro Skater 4 (3.0), Tony Hawk's Underground (3.03A), Top Gear Rally (3.01), Trick Star (3.05), Ultimate Spider-Man, Unfabulous (3.05A), Wilden Fussball-Kerle, Die - Entscheidung im Teufelstopf (3.05A), Wilden Fussball-Kerle, Die - Gefahr im Wilde Kerle Land (3.05B), X-Men - The Official Game (3.05A), X-Men 2 - Wolverine's Revenge. GAX 3 plays no PSG note, so PSG ADSR, wave-channel shape and PSG loudness have nothing to compare and are left out; PSG channel use and the hardware settings still count against games that use the PSG, and the overall distance is the mean of the other 8 categories.

## Overall ranking (top 40)

| # | game | year | developer | songs | overall | Hardware handling | PSG channel use | Shared PCM recordings | PCM loop patterns | PCM ADSR | PCM channel use | PCM loudness | PCM sample rate | recordings shared with GAX 3 games |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Shin Megami Tensei Devil Children - Puzzle de Call! | 2003 | Suzak | 12 | **0.88** | 2.06 | 0.09 | 0.35 | 0.55 | 0.62 | 0.50 | 1.66 | 1.21 | 0 |
| 2 | Fruits Mura no Doubutsu-tachi | 2004 | TDK Core | 12 | **0.94** | 2.65 | 0.00 | 1.22 | 1.20 | 0.52 | 0.72 | 0.88 | 0.36 | 0 |
| 3 | Strawberry Shortcake - Sweet Dreams | 2006 | Gorilla Systems | 5 | **0.96** | 2.08 | 0.00 | 0.22 | 1.43 | 0.70 | 0.56 | 2.03 | 0.70 | 0 |
| 4 | Golden Sun - The Lost Age [Ougon no Taiyou - Ushinawareshi Jidai] | 2002 | Camelot | 12 | **0.97** | 2.97 | 0.00 | 0.45 | 1.11 | 0.88 | 0.46 | 0.90 | 1.01 | 0 |
| 5 | Mario Golf - Advance Tour [Mario Golf - GBA Tour] | 2004 | Camelot | 12 | **0.98** | 2.99 | 0.00 | 0.19 | 0.98 | 0.87 | 0.83 | 1.23 | 0.74 | 0 |
| 6 | Lilliput Oukoku - Lillimoni to Issho Puni! | 2004 | Alpha Unit | 12 | **0.99** | 2.18 | 0.00 | 0.84 | 1.10 | 0.71 | 0.78 | 1.86 | 0.44 | 0 |
| 7 | Golden Sun [Ougon no Taiyou – Hirakareshi Fuuin] | 2001 | Camelot | 12 | **0.99** | 2.59 | 0.00 | 0.60 | 1.15 | 0.88 | 0.58 | 1.22 | 0.92 | 0 |
| 8 | Shin Megami Tensei Devil Children - Koori no Sho | 2003 | Multimedia Intelligence Transfer | 12 | **0.99** | 2.13 | 0.00 | 0.52 | 1.29 | 0.81 | 0.26 | 1.51 | 1.45 | 0 |
| 9 | Combat Choro Q - Advance Daisakusen | 2002 | Access | 12 | **1.00** | 2.65 | 0.00 | 0.83 | 0.46 | 1.09 | 0.48 | 1.41 | 1.08 | 0 |
| 10 | Oshaberi Inko Club | 2002 | Alpha Unit | 10 | **1.03** | 2.65 | 0.00 | 1.08 | 0.77 | 0.75 | 0.57 | 1.44 | 0.97 | 0 |
| 11 | Hamepane Tokyo Mew Mew | 2002 | Winkysoft | 8 | **1.03** | 2.67 | 0.00 | 0.85 | 0.66 | 0.57 | 0.81 | 2.20 | 0.51 | 0 |
| 12 | Little Mermaid, The - Magic in Two Kingdoms | 2006 | Gorilla Systems | 9 | **1.04** | 2.10 | 0.00 | 0.84 | 1.32 | 0.73 | 0.57 | 2.43 | 0.36 | 0 |
| 13 | Minna no Soft Series - Tetris Advance | 2003 | Access | 5 | **1.04** | 2.65 | 0.47 | 0.88 | 0.70 | 1.16 | 1.02 | 0.81 | 0.67 | 0 |
| 14 | Mario Tennis - Power Tour [Mario Tennis Advance] [Mario Power Tennis] | 2005 | Camelot | 12 | **1.07** | 3.02 | 0.00 | 0.37 | 1.15 | 0.98 | 0.88 | 1.30 | 0.90 | 0 |
| 15 | Minna no Soft Series - Shanghai | 2003 | Access | 8 | **1.08** | 2.65 | 0.23 | 0.88 | 0.97 | 0.82 | 0.51 | 1.37 | 1.21 | 0 |
| 16 | Spy Kids 3-D - Game Over | 2003 | Digital Eclipse | 6 | **1.08** | 2.08 | 0.00 | 1.63 | 0.91 | 0.86 | 0.66 | 1.57 | 0.93 | 0 |
| 17 | Super Real Mahjong - Dousoukai | 2004 | Seta | 12 | **1.08** | 2.13 | 0.00 | 1.54 | 0.44 | 0.76 | 0.44 | 1.86 | 1.48 | 0 |
| 18 | Mega Man Zero 3 [Rockman Zero 3] | 2004 | Inti Creates | 12 | **1.08** | 2.14 | 0.00 | 1.07 | 1.39 | 0.82 | 0.52 | 1.63 | 1.08 | 0 |
| 19 | Sylvanian Families - Fashion Designer ni Naritai! - Kurumi-risu no Onnanoko | 2004 | Epoch | 12 | **1.08** | 2.61 | 0.00 | 0.33 | 1.09 | 1.05 | 0.60 | 1.41 | 1.58 | 0 |
| 20 | Mega Man Zero [Rockman Zero] | 2002 | Inti Creates | 12 | **1.09** | 2.14 | 0.00 | 0.97 | 1.20 | 0.94 | 0.59 | 1.76 | 1.09 | 0 |
| 21 | Inspector Gadget Racing | 2003 | Bit Managers | 5 | **1.09** | 2.05 | 0.00 | 0.88 | 1.70 | 0.57 | 0.62 | 1.52 | 1.36 | 0 |
| 22 | Fancy Pocket | 2002 | Jorudan | 11 | **1.09** | 2.14 | 0.00 | 0.32 | 2.20 | 1.18 | 0.63 | 1.51 | 0.75 | 0 |
| 23 | Pinball of the Dead, The | 2002 | WOW | 10 | **1.09** | 2.11 | 0.18 | 1.38 | 0.62 | 1.22 | 0.62 | 1.64 | 0.98 | 0 |
| 24 | Hello Kitty Collection - Miracle Fashion Maker | 2001 | Access | 12 | **1.10** | 2.64 | 0.00 | 0.91 | 1.11 | 0.91 | 0.87 | 1.63 | 0.71 | 0 |
| 25 | Mega Man Zero 2 [Rockman Zero 2] | 2003 | Inti Creates | 12 | **1.10** | 2.14 | 0.00 | 1.24 | 1.37 | 0.77 | 0.17 | 2.07 | 1.01 | 0 |
| 26 | Matchbox Missions - Air, Land and Sea Rescue | 2006 | Gravity-I | 7 | **1.10** | 2.64 | 0.00 | 0.69 | 1.10 | 1.28 | 1.05 | 1.69 | 0.34 | 0 |
| 27 | Koinu to Issho 2 - Aijou Monogatari | 2004 | Yumenosuke Project | 3 | **1.10** | 2.65 | 0.00 | 1.27 | 0.85 | 1.42 | 0.69 | 1.61 | 0.29 | 0 |
| 28 | Lord of the Rings, The - The Fellowship of the Ring | 2002 | Pocket Studios | 12 | **1.10** | 2.64 | 0.00 | 1.05 | 1.03 | 1.08 | 0.53 | 1.29 | 1.18 | 0 |
| 29 | Taiketsu! Ultra Hero | 2004 | Jorudan | 7 | **1.10** | 2.10 | 0.00 | 1.27 | 1.07 | 1.14 | 1.00 | 1.71 | 0.52 | 0 |
| 30 | Koukou Juken Advance Series - Eigo Koubun-hen 26 Units Shuuroku | 2001 | NdCUBE | 4 | **1.10** | 2.73 | 0.00 | 0.50 | 1.14 | 0.97 | 0.79 | 1.04 | 1.65 | 0 |
| 31 | Shaun Palmer's Pro Snowboarder | 2001 | Natsume | 12 | **1.10** | 2.14 | 0.00 | 1.53 | 0.69 | 1.11 | 0.68 | 1.38 | 1.29 | 0 |
| 32 | Boukyaku no Senritsu | 2004 | Alpha Unit | 12 | **1.10** | 2.18 | 0.00 | 0.57 | 1.55 | 0.91 | 0.81 | 2.36 | 0.47 | 0 |
| 33 | Crayon Shin-chan - Densetsu wo Yobu Omake no Miyako Shockgaan! [Shin chan contra los Munecos de Shock Gahn] | 2006 | Inti Creates | 12 | **1.11** | 2.14 | 0.00 | 1.23 | 1.02 | 0.93 | 0.39 | 2.17 | 0.95 | 0 |
| 34 | Petz - Hamsterz Life 2 [Hamster Club 3] | 2002 | Nekogumi | 12 | **1.11** | 2.14 | 0.00 | 1.23 | 1.83 | 1.04 | 0.46 | 1.41 | 0.73 | 0 |
| 35 | Samurai Evolution - Oukoku Geist | 2002 | TamTam | 12 | **1.11** | 2.07 | 0.21 | 1.28 | 0.92 | 0.84 | 0.36 | 2.32 | 0.91 | 0 |
| 36 | Majokko Cream-chan no Gokko Series 2 - Kisekae Angel Charisma Tennin Ikusei Game | 2004 | Yumenosuke Project | 3 | **1.12** | 2.65 | 0.00 | 1.13 | 1.33 | 1.16 | 0.54 | 1.26 | 0.92 | 0 |
| 37 | Yu-Gi-Oh! - The Sacred Cards [Yu-Gi-Oh! Duel Monsters 7 - Kettou Toshi Densetsu] | 2002 | KCE Japan | 12 | **1.13** | 2.65 | 0.00 | 1.02 | 2.44 | 0.51 | 0.36 | 1.67 | 0.34 | 0 |
| 38 | Get! Boku no Mushi Tsukamaete | 2003 | Wizard | 12 | **1.13** | 2.59 | 0.00 | 1.43 | 2.06 | 0.57 | 0.37 | 1.70 | 0.31 | 0 |
| 39 | Dragon Ball Z - Supersonic Warriors [Dragon Ball Z - Bukuu Tougeki] | 2004 | Arc System Works, cavia | 12 | **1.13** | 2.13 | 0.00 | 1.82 | 0.65 | 0.90 | 0.57 | 1.57 | 1.40 | 0 |
| 40 | Shin Megami Tensei II | 2003 | Atlus | 12 | **1.13** | 2.11 | 0.00 | 0.19 | 1.23 | 0.84 | 0.46 | 2.17 | 2.05 | 0 |

The full list is in `ranking.csv`.

## The GAX 3 games against their own average

Each GAX 3 game against the GAX 3 average it is part of: how far the driver's own games spread, category by category.

| game | overall | Hardware handling | PSG channel use | Shared PCM recordings | PCM loop patterns | PCM ADSR | PCM channel use | PCM loudness | PCM sample rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Wilden Fussball-Kerle, Die - Gefahr im Wilde Kerle Land | 0.36 | 0.05 | 0.00 | 0.43 | 0.47 | 0.88 | 0.37 | 0.08 | 0.63 |
| Shark Tale | 0.37 | 0.05 | 0.00 | 0.36 | 0.41 | 0.41 | 0.57 | 0.61 | 0.54 |
| Codename - Kids Next Door - Operation S.O.D.A. | 0.38 | 0.30 | 0.00 | 0.30 | 0.51 | 0.48 | 0.67 | 0.18 | 0.60 |
| American Dragon - Jake Long - Rise of the Huntsclan | 0.39 | 0.29 | 0.00 | 0.94 | 0.29 | 0.48 | 0.20 | 0.39 | 0.53 |
| Scooby-Doo! - Unmasked | 0.40 | 0.15 | 0.00 | 0.73 | 0.61 | 0.33 | 0.42 | 0.54 | 0.38 |
| Over the Hedge | 0.40 | 0.19 | 0.00 | 0.91 | 0.19 | 0.57 | 0.20 | 0.15 | 1.01 |
| Happy Feet | 0.40 | 0.19 | 0.00 | 0.69 | 0.56 | 0.77 | 0.46 | 0.05 | 0.51 |
| Crash Bandicoot Purple - Ripto's Rampage [Crash Bandicoot Fusion] | 0.41 | 0.19 | 0.00 | 0.82 | 0.38 | 0.51 | 0.30 | 0.28 | 0.77 |
| Action Man - Robot Atak | 0.41 | 0.32 | 0.00 | 0.88 | 0.33 | 0.59 | 0.50 | 0.22 | 0.48 |
| Disney's Extreme Skate Adventure | 0.43 | 0.05 | 0.00 | 1.26 | 0.23 | 0.32 | 0.53 | 0.60 | 0.44 |
| Tak - The Great Juju Challenge | 0.43 | 0.19 | 0.00 | 0.45 | 0.47 | 0.50 | 0.63 | 0.34 | 0.86 |
| Mighty Beanz - Pocket Puzzles | 0.44 | 0.38 | 0.00 | 0.43 | 0.34 | 0.57 | 0.64 | 0.47 | 0.69 |
| Teen Titans 2 | 0.44 | 0.05 | 0.00 | 0.83 | 0.47 | 0.48 | 0.32 | 0.98 | 0.41 |
| Madagascar - Operation Penguin | 0.45 | 0.05 | 0.00 | 0.92 | 0.50 | 0.38 | 0.40 | 0.66 | 0.66 |
| Chicken Little | 0.46 | 0.24 | 0.00 | 0.93 | 0.59 | 0.72 | 0.72 | 0.09 | 0.39 |
| Sims 2, The - Pets | 0.47 | 0.39 | 0.00 | 1.05 | 0.32 | 0.51 | 0.83 | 0.34 | 0.33 |
| Spyro Orange - The Cortex Conspiracy [Spyro Fusion] | 0.47 | 0.19 | 0.00 | 0.87 | 0.37 | 0.71 | 0.20 | 0.74 | 0.68 |
| Unfabulous | 0.47 | 0.29 | 0.00 | 1.16 | 0.40 | 0.42 | 0.24 | 0.94 | 0.34 |
| Catwoman | 0.48 | 0.24 | 0.00 | 0.38 | 0.65 | 0.57 | 0.34 | 1.12 | 0.51 |
| Batman Begins | 0.48 | 0.05 | 0.00 | 0.26 | 0.79 | 0.71 | 0.83 | 0.63 | 0.57 |
| Drake & Josh | 0.48 | 0.19 | 0.00 | 0.60 | 0.54 | 0.72 | 0.29 | 0.53 | 0.98 |
| Home on the Range | 0.48 | 0.29 | 0.00 | 0.88 | 0.83 | 0.58 | 0.14 | 0.46 | 0.70 |
| Scooby-Doo! - Mystery Mayhem | 0.48 | 0.32 | 0.00 | 0.88 | 0.56 | 0.67 | 0.45 | 0.51 | 0.50 |
| SpongeBob SquarePants - Lights, Camera, Pants | 0.49 | 0.19 | 0.00 | 1.13 | 0.29 | 0.31 | 0.44 | 0.56 | 0.99 |
| Foster's Home for Imaginary Friends | 0.50 | 0.05 | 0.00 | 0.78 | 0.89 | 0.57 | 0.57 | 0.73 | 0.39 |
| Wilden Fussball-Kerle, Die - Entscheidung im Teufelstopf | 0.50 | 0.05 | 0.00 | 0.58 | 0.53 | 0.41 | 0.16 | 1.46 | 0.81 |
| Ed, Edd n Eddy - The Mis-Edventures | 0.50 | 0.19 | 0.00 | 0.89 | 0.49 | 0.68 | 0.35 | 0.55 | 0.86 |
| CT Special Forces 2 - Back in the Trenches | 0.50 | 0.19 | 0.00 | 0.42 | 0.56 | 0.78 | 0.43 | 0.98 | 0.65 |
| Lizzie McGuire 2 - Lizzie Diaries | 0.52 | 0.05 | 0.00 | 0.93 | 0.50 | 0.49 | 0.62 | 0.76 | 0.78 |
| Camp Lazlo - Leaky Lake Games | 0.53 | 0.23 | 0.00 | 0.70 | 0.86 | 0.73 | 0.66 | 0.56 | 0.48 |
| Kim Possible 2 - Drakken's Demise | 0.55 | 0.29 | 0.00 | 0.89 | 0.61 | 0.82 | 0.59 | 0.45 | 0.71 |
| That's So Raven | 0.55 | 0.05 | 0.00 | 0.30 | 0.50 | 0.75 | 1.06 | 1.07 | 0.64 |
| Over the Hedge - Hammy Goes Nuts | 0.55 | 0.19 | 0.00 | 0.95 | 0.50 | 0.88 | 0.24 | 0.97 | 0.65 |
| Lion King 1½, The | 0.55 | 0.05 | 0.00 | 0.69 | 0.62 | 1.32 | 0.73 | 0.21 | 0.77 |
| Ultimate Spider-Man | 0.55 | 0.05 | 0.00 | 1.16 | 0.67 | 0.36 | 0.37 | 1.19 | 0.59 |
| Madagascar | 0.55 | 0.38 | 0.00 | 0.55 | 0.53 | 1.17 | 0.86 | 0.27 | 0.65 |
| That's So Raven 2 - Supernatural Style | 0.57 | 0.24 | 0.00 | 1.18 | 0.49 | 0.58 | 0.54 | 0.33 | 1.18 |
| Ford Racing 3 | 0.57 | 0.19 | 0.00 | 0.22 | 0.41 | 0.69 | 0.16 | 1.82 | 1.06 |
| SpongeBob SquarePants Movie, The | 0.57 | 0.19 | 0.00 | 0.79 | 0.31 | 0.56 | 0.41 | 0.68 | 1.61 |
| Kim Possible 3 - Team Possible | 0.57 | 0.24 | 0.00 | 1.21 | 0.59 | 0.79 | 0.85 | 0.22 | 0.67 |
| SpongeBob SquarePants - Battle for Bikini Bottom | 0.57 | 0.19 | 0.00 | 0.72 | 0.29 | 0.60 | 0.46 | 0.70 | 1.62 |
| Iridion II | 0.58 | 0.29 | 0.00 | 1.12 | 0.66 | 1.05 | 0.41 | 0.61 | 0.47 |
| Crash Nitro Kart [Crash Bandicoot Bakusou! Nitro Kart] | 0.58 | 1.06 | 0.00 | 0.92 | 0.35 | 0.66 | 0.28 | 1.01 | 0.38 |
| Adventures of Jimmy Neutron Boy Genius, The - Attack of the Twonkies | 0.59 | 0.38 | 0.00 | 0.50 | 0.45 | 0.71 | 0.81 | 0.98 | 0.90 |
| X-Men - The Official Game | 0.59 | 0.05 | 0.00 | 0.71 | 0.83 | 1.55 | 0.43 | 0.81 | 0.36 |
| Kong - King of Atlantis | 0.60 | 0.05 | 0.00 | 0.83 | 0.56 | 1.55 | 0.65 | 0.78 | 0.34 |
| Brother Bear | 0.60 | 0.86 | 0.00 | 0.59 | 0.41 | 0.98 | 0.65 | 0.38 | 0.91 |
| Dr. Seuss' The Cat in the Hat [NewKidCo, 2005] | 0.60 | 0.05 | 0.00 | 1.22 | 0.42 | 0.86 | 0.29 | 0.99 | 1.01 |
| everGirl | 0.61 | 0.19 | 0.00 | 0.94 | 0.46 | 0.48 | 0.58 | 0.95 | 1.24 |
| Jazz Jackrabbit | 0.61 | 0.32 | 0.00 | 1.25 | 0.77 | 0.68 | 0.34 | 0.58 | 0.96 |
| Shrek the Third | 0.62 | 0.23 | 0.00 | 1.09 | 0.70 | 1.11 | 0.36 | 0.23 | 1.21 |
| The Suite Life of Zack & Cody - Tipton Caper | 0.63 | 0.30 | 0.00 | 1.00 | 0.62 | 0.46 | 0.79 | 0.93 | 0.94 |
| Ant Bully, The | 0.64 | 0.19 | 0.00 | 1.17 | 0.56 | 0.99 | 0.48 | 1.06 | 0.64 |
| Trick Star | 0.64 | 0.38 | 0.00 | 1.05 | 0.75 | 0.80 | 1.08 | 0.38 | 0.66 |
| Monster Truck Madness | 0.64 | 0.19 | 0.00 | 1.35 | 0.51 | 0.51 | 0.26 | 0.77 | 1.52 |
| Bibi Blocksberg - Der Magische Hexenkreis | 0.64 | 0.24 | 0.00 | 1.00 | 0.95 | 0.56 | 0.82 | 0.97 | 0.57 |
| SpongeBob SquarePants - Creature from the Krusty Krab | 0.64 | 0.19 | 0.00 | 1.22 | 0.77 | 0.79 | 0.38 | 0.72 | 1.06 |
| Teen Titans | 0.64 | 0.19 | 0.00 | 0.94 | 0.95 | 0.52 | 0.58 | 1.04 | 0.93 |
| Tony Hawk's American Sk8land | 0.65 | 0.96 | 0.00 | 1.05 | 0.43 | 0.62 | 0.46 | 1.12 | 0.59 |
| Tony Hawk's Underground | 0.67 | 0.45 | 0.00 | 0.89 | 1.00 | 0.65 | 1.02 | 0.65 | 0.67 |
| Cabbage Patch Kids - The Patch Puppy Rescue | 0.67 | 0.05 | 0.00 | 1.36 | 0.77 | 0.87 | 0.37 | 1.23 | 0.70 |
| Spider-Man 3 | 0.67 | 0.29 | 0.00 | 0.62 | 0.55 | 0.89 | 0.29 | 2.15 | 0.58 |
| Crash Bandicoot 2 - N-Tranced [Crash Bandicoot Advance 2 - Guruguru Saimin Dai Panic!] | 0.69 | 0.29 | 0.00 | 0.96 | 1.04 | 0.69 | 0.33 | 1.07 | 1.11 |
| X-Men 2 - Wolverine's Revenge | 0.69 | 0.29 | 0.00 | 0.68 | 1.27 | 0.92 | 0.73 | 0.99 | 0.64 |
| Bibi und Tina - Ferien auf dem Martinshof | 0.72 | 0.05 | 0.00 | 0.85 | 0.46 | 0.66 | 0.60 | 1.73 | 1.38 |
| Justice League Heroes - The Flash | 0.72 | 0.19 | 0.00 | 0.83 | 1.22 | 1.65 | 0.31 | 0.90 | 0.65 |
| Corvette | 0.72 | 0.74 | 0.00 | 1.21 | 0.64 | 0.69 | 1.03 | 0.41 | 1.08 |
| Kill Switch | 0.74 | 0.39 | 0.00 | 0.22 | 1.15 | 1.33 | 1.41 | 0.38 | 1.03 |
| Cars - Mater-National Championship | 0.75 | 0.39 | 0.00 | 1.36 | 0.60 | 0.49 | 0.64 | 0.65 | 1.85 |
| Finding Nemo | 0.78 | 0.24 | 0.00 | 0.69 | 1.47 | 1.01 | 0.59 | 0.39 | 1.82 |
| Monster House | 0.81 | 0.23 | 0.00 | 0.53 | 1.01 | 2.31 | 0.85 | 0.48 | 1.04 |
| Sigma Star Saga | 0.82 | 0.30 | 0.00 | 0.18 | 0.76 | 2.05 | 1.19 | 0.57 | 1.52 |
| My Animal Centre in Africa | 0.84 | 0.23 | 0.00 | 1.46 | 0.61 | 1.07 | 0.47 | 1.22 | 1.62 |
| Shrek 2 | 0.94 | 0.30 | 0.00 | 1.15 | 0.96 | 0.58 | 1.00 | 1.83 | 1.73 |
| Top Gear Rally | 0.95 | 0.47 | 0.00 | 1.26 | 1.26 | 1.09 | 1.93 | 0.72 | 0.86 |
| Jet Grind Radio [Jet Set Radio] | 1.01 | 0.58 | 0.00 | 1.14 | 1.60 | 1.01 | 2.35 | 0.37 | 1.01 |
| Harry Potter and the Goblet of Fire | 1.08 | 0.39 | 0.00 | 2.69 | 1.30 | 0.98 | 1.31 | 0.45 | 1.55 |
| Herbie - Fully Loaded | 1.09 | 0.39 | 0.00 | 0.17 | 2.43 | 1.03 | 2.28 | 1.36 | 1.08 |
| Maya the Bee - Sweet Gold | 1.13 | 0.99 | 0.00 | 1.24 | 1.99 | 1.17 | 0.90 | 0.64 | 2.08 |
| Rayman Raving Rabbids [Rayman contre les Lapins Crétins] | 1.14 | 0.52 | 0.00 | 1.99 | 2.39 | 1.13 | 1.44 | 0.26 | 1.36 |
| Powerpuff Girls, The - Him and Seek | 1.37 | 0.33 | 0.00 | 1.74 | 3.33 | 1.85 | 1.14 | 0.16 | 2.42 |
| Enchanted - Once Upon Andalasia | 1.51 | 0.05 | 0.00 | 0.82 | 2.54 | 3.63 | 1.94 | 0.38 | 2.76 |
| Looney Tunes Double Pack | 1.57 | 0.07 | 0.00 | 1.21 | 2.57 | 3.59 | 1.99 | 0.32 | 2.80 |
| Polar Express, The | 1.59 | 0.38 | 0.00 | 0.98 | 2.55 | 3.56 | 2.00 | 0.52 | 2.75 |
| Tony Hawk's Pro Skater 4 | 1.63 | 0.45 | 0.00 | 1.93 | 3.72 | 2.05 | 2.33 | 0.54 | 2.01 |
| Barbie in the 12 Dancing Princesses | 1.64 | 0.26 | 0.00 | 1.18 | 2.55 | 3.61 | 1.97 | 0.78 | 2.78 |
| Shrek 2 - Beg for Mercy | 1.66 | 0.19 | 0.00 | 0.83 | 2.54 | 3.62 | 1.93 | 1.43 | 2.76 |
| Barbie and the Magic of Pegasus | 1.68 | 0.30 | 0.00 | 1.23 | 2.56 | 3.56 | 2.08 | 0.96 | 2.77 |

## The GAX 1.99 and 2 games against the GAX 3 profile

The same distances, for the 36 GAX 1.99 and 2 games (kept out of the GAX 3 average). Median overall **0.85**, against 0.36–1.68 for the GAX 3 games themselves and 0.88 for the closest MP2000 game. Rank = where each would place among the MP2000 games.

| game | year | overall | would rank | Hardware handling | PSG channel use | Shared PCM recordings | PCM loop patterns | PCM ADSR | PCM channel use | PCM loudness | PCM sample rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Ice Age | 2002 | 0.65 | 1 | 0.19 | 0.00 | 1.13 | 0.68 | 0.95 | 0.57 | 0.42 | 1.29 |
| Powerpuff Girls, The - Mojo Jojo A-Go-Go |  | 0.70 | 1 | 0.24 | 0.00 | 0.34 | 0.69 | 0.93 | 1.07 | 0.77 | 1.51 |
| Caesars Palace Advance - Millennium Gold Edition |  | 0.70 | 1 | 0.32 | 0.00 | 1.73 | 0.71 | 0.74 | 0.57 | 0.77 | 0.77 |
| Treasure Planet | 2002 | 0.71 | 1 | 0.86 | 0.00 | 1.17 | 0.54 | 0.41 | 0.33 | 0.78 | 1.58 |
| M&M's - Blast! |  | 0.71 | 1 | 0.74 | 0.00 | 1.22 | 0.62 | 0.84 | 1.11 | 0.79 | 0.38 |
| Comix Zone | 2002 | 0.72 | 1 | 0.23 | 0.00 | 1.22 | 1.18 | 0.57 | 0.65 | 1.29 | 0.65 |
| Bruce Lee - Return of the Legend | 2003 | 0.73 | 1 | 0.83 | 0.00 | 1.52 | 0.99 | 0.57 | 0.55 | 0.80 | 0.56 |
| FILA Decathlon |  | 0.73 | 1 | 0.81 | 0.00 | 0.32 | 1.11 | 1.01 | 0.84 | 0.87 | 0.91 |
| Spider-Man - Mysterio's Menace | 2001 | 0.73 | 1 | 0.20 | 0.00 | 1.28 | 0.87 | 0.76 | 0.84 | 0.68 | 1.24 |
| Power Rangers - Time Force |  | 0.76 | 1 | 0.25 | 0.00 | 0.63 | 0.84 | 1.02 | 0.89 | 0.57 | 1.84 |
| Next Generation Tennis |  | 0.77 | 1 | 0.38 | 0.00 | 0.12 | 1.54 | 1.02 | 1.95 | 0.47 | 0.68 |
| CT Special Forces |  | 0.78 | 1 | 0.71 | 0.00 | 1.16 | 0.59 | 0.93 | 0.51 | 1.21 | 1.10 |
| Tony Hawk's Pro Skater 3 |  | 0.78 | 1 | 0.34 | 0.00 | 1.35 | 0.89 | 0.88 | 0.95 | 0.88 | 0.92 |
| Santa Claus Junior | 2002 | 0.79 | 1 | 0.83 | 0.00 | 0.87 | 1.10 | 0.79 | 0.86 | 0.20 | 1.69 |
| SpongeBob SquarePants - Revenge of The Flying Dutchman | 2002 | 0.80 | 1 | 0.29 | 0.00 | 1.74 | 0.72 | 0.79 | 0.63 | 0.23 | 1.98 |
| American Tail, An - Fievel's Gold Rush |  | 0.80 | 1 | 0.24 | 0.00 | 0.99 | 1.36 | 0.81 | 0.63 | 1.01 | 1.36 |
| Iridion 3D | 2001 | 0.84 | 1 | 0.71 | 0.00 | 0.80 | 0.63 | 1.67 | 0.70 | 0.69 | 1.49 |
| Frogger Advance - The Great Quest |  | 0.85 | 1 | 0.08 | 0.00 | 2.06 | 0.61 | 0.79 | 0.75 | 1.02 | 1.46 |
| Mortal Kombat Advance |  | 0.86 | 1 | 0.33 | 0.00 | 1.46 | 0.65 | 0.73 | 0.36 | 0.99 | 2.36 |
| Salt Lake 2002 |  | 0.87 | 1 | 0.69 | 0.00 | 1.93 | 0.77 | 0.89 | 1.04 | 0.94 | 0.67 |
| Fortress |  | 0.88 | 1 | 0.74 | 0.00 | 0.88 | 1.55 | 1.47 | 1.00 | 0.81 | 0.56 |
| Jackie Chan Adventures - Legend of the Dark Hand | 2001 | 0.88 | 1 | 0.24 | 0.00 | 0.96 | 0.99 | 1.20 | 1.04 | 0.68 | 1.93 |
| F-14 Tomcat |  | 0.91 | 2 | 0.39 | 0.00 | 1.45 | 1.22 | 0.93 | 0.73 | 0.48 | 2.04 |
| Downforce |  | 0.92 | 2 | 0.57 | 0.00 | 0.85 | 1.95 | 0.98 | 0.94 | 0.71 | 1.34 |
| Dexter's Laboratory - Deesaster Strikes! |  | 0.92 | 2 | 0.23 | 0.00 | 1.56 | 1.23 | 0.82 | 0.72 | 0.67 | 2.15 |
| Crash Bandicoot - The Huge Adventure [Crash Bandicoot XS] [Crash Bandicoot Advance] | 2002 | 0.92 | 2 | 0.24 | 0.00 | 1.56 | 1.74 | 0.83 | 1.00 | 0.56 | 1.44 |
| Maya the Bee - The Great Adventure | 2002 | 0.95 | 3 | 0.97 | 0.00 | 1.97 | 0.94 | 1.21 | 0.71 | 0.18 | 1.66 |
| Pinky and the Brain - The Master Plan |  | 0.96 | 4 | 1.01 | 0.00 | 2.39 | 0.76 | 1.24 | 1.15 | 0.42 | 0.74 |
| European Super League |  | 0.98 | 5 | 0.90 | 0.00 | 1.32 | 0.80 | 1.37 | 0.94 | 1.96 | 0.52 |
| Earthworm Jim | 2001 | 1.00 | 9 | 0.76 | 0.00 | 1.56 | 1.87 | 1.00 | 0.79 | 0.34 | 1.64 |
| Mike Tyson Boxing |  | 1.04 | 12 | 0.33 | 0.00 | 1.38 | 1.90 | 1.22 | 1.39 | 0.97 | 1.13 |
| Tang Tang |  | 1.19 | 74 | 0.24 | 0.00 | 1.24 | 2.41 | 1.32 | 0.50 | 0.55 | 3.28 |
| Tony Hawk's Pro Skater 2 |  | 1.25 | 122 | 0.17 | 0.00 | 2.54 | 1.85 | 0.98 | 1.32 | 1.12 | 2.00 |
| NBA Jam 2002 |  | 1.50 | 358 | 0.87 | 0.00 | 2.20 | 1.29 | 0.99 | 3.27 | 0.72 | 2.61 |
| Planet of the Apes |  | 1.75 | 541 | 0.17 | 0.00 | 1.66 | 2.66 | 3.65 | 2.06 | 0.65 | 3.14 |
| Dark Arena |  | 1.84 | 577 | 0.16 | 0.00 | 2.33 | 2.57 | 3.62 | 1.96 | 1.19 | 2.89 |

## GAX 3 profile against MP2000, category by category

GAX 3 = mean of the 88 games (± their spread). MP2000 = median over all MP2000 games. Last column: Shin Megami Tensei Devil Children - Puzzle de Call!.

### Hardware handling

Closest: International Superstar Soccer Advance [Jikkyou World Soccer Pocket 2] 1.65, F-Zero Climax 2.04, Futari wa Pretty Cure - Arienaai! Yume no Sono wa Daimeikyuu 2.05, Droopy's Tennis Open 2.05, Snap Kid's 2.05, Tales of Phantasia (USA) 2.05, Tales of Phantasia 2.05, Tactics Ogre - The Knight of Lodis [Tactics Ogre Gaiden - The Knight of Lodis] 2.05, Inspector Gadget Racing 2.05, Battle B-Daman [B-Densetsu! Battle B-Daman - Moero! B-Damashii!!] 2.06.

| measure | GAX 3 | ± | MP2000 median | Shin Megami Tensei Devil Children - Puzzle de Call! |
| --- | --- | --- | --- | --- |
| DirectSound voices available (log2) | 6.0 | 0.31 | 8.0 | 6.0 |
| FIFOs at 100 % volume | 100% | 0.00 | 100% | 100% |
| FIFOs in use | 100% | 0.00 | 200% | 100% |
| FIFOs routed to both speakers | 100% | 0.00 | 0% | 100% |
| PCM from a RAM mix buffer | 100% | 0.00 | 100% | 100% |
| PCM output rate (octaves) | 17.7 kHz | 0.24 | 15.8 kHz | 21.0 kHz |
| PCM streamed by DMA straight from ROM | 0% | 0.00 | 0% | 0% |
| PSG master volume (NR50) | 0% | 0.00 | 100% | 100% |
| PSG/DirectSound mix ratio | 25% | 0.00 | 100% | 100% |
| SOUNDBIAS resolution setting | 1.00 | 0.00 | 1.00 | 1.00 |
| timer retunes per second (log2 1+n) | 0.0 | 0.00 | 0.0 | 0.0 |
| timers driving the FIFOs | 102% | 0.15 | 100% | 100% |

### PSG channel use

Closest: Matchbox Missions - Air, Land and Sea Rescue 0.00, Taiketsu! Ultra Hero 0.00, Defender of the Crown 0.00, Kerplunk! + Toss Across + Tip It 0.00, Jajamaru Jr. Denshouki - Jalecolle mo Arisourou 0.00, Moero!! Jaleco Collection 0.00, Peter Pan - The Motion Picture Event 0.00, Calciobit 0.00, Marble Madness, Klax 0.00, Pinball Tycoon - Trigger Finger Challenge 0.00.

| measure | GAX 3 | ± | MP2000 median | Shin Megami Tensei Devil Children - Puzzle de Call! |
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

Closest: Nakayoshi Youchien - Sukoyaka Enji Ikusei Game 0.08, Danny Phantom - Urban Jungle 0.09, Simpsons, The - Road Rage 0.14, Aladdin 0.14, Uchuu Daisakusen Chocovader - Uchuu kara no Shinryakusha 0.14, Power Pro Kun Pocket 4 0.14, All Grown Up! - Express Yourself 0.17, Klonoa - Empire of Dreams [Kaze no Klonoa - Yumemiru Teikoku] 0.17, Charlie and the Chocolate Factory 0.18, Shin Megami Tensei II 0.19.

| measure | GAX 3 | ± | MP2000 median | Shin Megami Tensei Devil Children - Puzzle de Call! |
| --- | --- | --- | --- | --- |
| distinct recordings heard (log2) | 23.3 | 0.64 | 27.0 | 29.0 |
| recordings shared with the same developer's other games | 49% | 0.28 | 0% | 48% |

### PCM loop patterns

Closest: Duel Masters 2 - Invincible Advance 0.35, Dokapon [Dokapon Q - Monster Hunter!] 0.42, Super Real Mahjong - Dousoukai 0.44, Combat Choro Q - Advance Daisakusen 0.46, Ashita no Joe - Makka ni Moeagare! 0.49, Duel Masters 3 0.55, WTA Tour Tennis [WTA Tour Tennis Pocket] [Pro Tennis WTA Tour] 0.55, Shin Megami Tensei Devil Children - Puzzle de Call! 0.55, Wario Land 4 [Wario Land Advance - Yooki no Otakara] 0.55, Pokemon Emerald [Pocket Monsters Emerald] 0.58.

| measure | GAX 3 | ± | MP2000 median | Shin Megami Tensei Devil Children - Puzzle de Call! |
| --- | --- | --- | --- | --- |
| all notes on a looping sample | 76% | 0.23 | 59% | 78% |
| drum samples: notes on a looping sample | 0% | 0.00 | 0% | 0% |
| drum samples: sample length (log2 ms) | 164 ms | 1.88 | 185 ms | 150 ms |
| melodic samples: notes on a looping sample | 91% | 0.21 | 83% | 95% |
| melodic samples: sample length (log2 ms) | 224 ms | 0.67 | 548 ms | 337 ms |
| melodic: loop length (log2 ms) | 122 ms | 0.90 | 191 ms | 174 ms |
| melodic: loop start (of sample) | 39% | 0.18 | 60% | 58% |
| melodic: loops under 50 ms | 13% | 0.17 | 2% | 19% |

### PCM ADSR

Closest: Kuru Kuru Kururin 0.41, Castlevania - Harmony of Dissonance [Castlevania - Byakuya no Concerto] 0.46, Kawaii Pet Shop Monogatari 3 0.46, ESPN Final Round Golf 2002 [JGTO Kounin Golf Master - Japan Golf Tour Game] [ESPN Final Round Golf] 0.48, InuYasha - Naraku no Wana! Mayoi no Mori no Shoutaijou 0.51, Britney's Dance Beat 0.51, Konjiki no Gashbell!! - Unare! Yuujou no Zakeru 2 0.51, Yu-Gi-Oh! - The Sacred Cards [Yu-Gi-Oh! Duel Monsters 7 - Kettou Toshi Densetsu] 0.51, Shantae Advance - Risky Revolution 0.51, Ashita no Joe - Makka ni Moeagare! 0.52.

| measure | GAX 3 | ± | MP2000 median | Shin Megami Tensei Devil Children - Puzzle de Call! |
| --- | --- | --- | --- | --- |
| drum samples: attack (frames) | 7.75 | 49.55 | 0.00 | 0.00 |
| drum samples: decay (frames) | 1.43 | 5.04 | 0.00 | 0.00 |
| drum samples: envelope type | flat 80%, decay-sustain 18% | 0.20 | – | flat 100% |
| drum samples: note length (log2 frames) | 13 | 1.46 | 8 | 8 |
| drum samples: release (frames) | 45.50 | 390.82 | 0.00 | 0.00 |
| drum samples: sustain (of peak) | 91% | 0.20 | 100% | 100% |
| melodic samples: attack (frames) | 0.86 | 1.46 | 0.00 | 0.00 |
| melodic samples: decay (frames) | 3.47 | 4.54 | 0.00 | 1.00 |
| melodic samples: envelope type | flat 56%, decay-sustain 34%, perc 10% | 0.18 | – | flat 54%, decay-sustain 46% |
| melodic samples: note length (log2 frames) | 16 | 0.49 | 15 | 14 |
| melodic samples: release (frames) | 8.72 | 4.29 | 4.74 | 5.74 |
| melodic samples: sustain (of peak) | 69% | 0.15 | 100% | 89% |

### PCM channel use

Closest: Sengoku Kakumei Gaiden 0.07, Yu-Gi-Oh! - Reshef of Destruction [Yu-Gi-Oh! Duel Monsters 8 - Hametsu no Daijashin] 0.09, Mega Man Zero 2 [Rockman Zero 2] 0.17, Wagamama Fairy Mirumo de Pon! - 8 Nin no Toki no Yousei 0.19, Hime Kishi Monogatari - Princess Blue 0.19, Densetsu no Starfy 3 0.20, Rebelstar - Tactical Command 0.22, Dr. Seuss' The Cat in the Hat [The Cat in the Hat] 0.23, Wagamama Fairy Mirumo de Pon! - Nazo no Kagi to Shinjitsu no Tobira 0.25, Twin Series 7 - Twin Puzzle - Kisekae Wanko EX + Nyaa to Chuu no Rainbow Magic 2 0.25.

| measure | GAX 3 | ± | MP2000 median | Shin Megami Tensei Devil Children - Puzzle de Call! |
| --- | --- | --- | --- | --- |
| PCM notes that are drums | 16% | 0.16 | 22% | 11% |
| PCM voices sounding at once | 5.19 | 1.00 | 4.15 | 5.10 |
| drum samples: notes per second (log2 1+n) | 2.2 | 0.80 | 3.7 | 5.1 |
| melodic samples: notes per second (log2 1+n) | 9.9 | 0.72 | 10.0 | 13.6 |
| time with 2+ PCM voices | 99% | 0.04 | 97% | 100% |
| time with 3+ PCM voices | 96% | 0.09 | 88% | 98% |
| time with any PCM | 100% | 0.01 | 100% | 100% |

### PCM loudness

Closest: Woody Woodpecker in Crazy Castle 5 0.69, Boxing Fever 0.70, Minna no Soft Series - Tetris Advance 0.81, Robot Wars - Advanced Destruction 0.84, Fruits Mura no Doubutsu-tachi 0.88, Golden Sun - The Lost Age [Ougon no Taiyou - Ushinawareshi Jidai] 0.90, Koukou Juken Advance Series - Eijukugo-hen 650 Phrases Shuuroku 0.91, Gachinko Pro Yakyuu 0.91, Defender 0.92, ATV - Quad Power Racing 0.96.

| measure | GAX 3 | ± | MP2000 median | Shin Megami Tensei Devil Children - Puzzle de Call! |
| --- | --- | --- | --- | --- |
| PCM loudness range (dB) | 11.4 | 3.30 | 7.7 | 8.1 |
| PCM output overall (dBFS) | -20.9 | 2.72 | -28.2 | -27.0 |
| PCM output while playing (dBFS) | -20.8 | 2.72 | -28.1 | -27.0 |
| PCM peak (dBFS) | -7.9 | 0.70 | -12.6 | -11.6 |

### PCM sample rate

Closest: Youkaidou 0.26, Zero One 0.26, Konchuu Monster - Battle Stadium 0.27, Twin Series 3 - Konchuu Monster - Ouja Ketteisen + Super Chinese Labyrinth 0.27, Hamster Monogatari Collection 0.27, Dokapon [Dokapon Q - Monster Hunter!] 0.27, Shin Bokura no Taiyou - Gyakushuu no Sabata 0.27, Twin Series 7 - Twin Puzzle - Kisekae Wanko EX + Nyaa to Chuu no Rainbow Magic 2 0.27, Koinu to Issho 2 - Aijou Monogatari 0.29, Ochaken no Yume Bouken 0.29.

| measure | GAX 3 | ± | MP2000 median | Shin Megami Tensei Devil Children - Puzzle de Call! |
| --- | --- | --- | --- | --- |
| all notes: sample rate (octaves) | 21.2 kHz | 0.36 | 14.0 kHz | 16.8 kHz |
| all notes: spread of sample rates (IQR, octaves) | 0.87 | 0.45 | 0.21 | 1.00 |
| distinct recordings at 16 kHz or more | 71% | 0.24 | 20% | 45% |
| distinct recordings: median sample rate (octaves) | 20.2 kHz | 0.36 | 14.7 kHz | 13.7 kHz |
| drum samples: playback rate (octaves) | 18.4 kHz | 0.56 | 15.8 kHz | 21.0 kHz |
| drum samples: sample rate (octaves) | 18.5 kHz | 0.55 | 15.8 kHz | 21.0 kHz |
| drum samples: spread of sample rates (IQR, octaves) | 0.15 | 0.31 | 0.00 | 0.00 |
| melodic samples: playback rate (octaves) | 21.7 kHz | 0.39 | 15.8 kHz | 19.3 kHz |
| melodic samples: sample rate (octaves) | 21.8 kHz | 0.39 | 13.4 kHz | 10.5 kHz |
| melodic samples: spread of sample rates (IQR, octaves) | 0.88 | 0.48 | 0.07 | 1.63 |

## GAX 3: how the PCM channels are used

The engine mixes every song channel into a RAM buffer that DMA streams to FIFO A; one record per song channel in its work RAM holds the read position, the instrument, the pitch, the envelope level and the channel volume; PCM ADSR is read from envelope level × channel volume frame by frame, and a note starts where the record's tick counter falls back (in GAX 1.99, where its note countdown restarts). Game averages: 5.19 PCM voices sounding at once (95th percentile 6.1, most 6.1); 6.1 song channels used per song; PCM sounding 100% of the time, two or more voices 99%, three or more 96%.

| notes on | notes/s | drum notes | notes on looping samples | sample rate | playback rate | time busy |
| --- | --- | --- | --- | --- | --- | --- |
| melodic samples | 11.0 | 0% | 91% | 22.5 kHz | 22.4 kHz | 454% |
| drum samples | 2.7 | 100% | 0% | 19.8 kHz | 19.6 kHz | 71% |
| all notes | 13.6 | 16% | 76% | 21.8 kHz | 21.6 kHz | 519% |

PSG roles per GAX 3 game (most common role of each channel over its songs):

| game | square 1 | square 2 | wave | noise |
| --- | --- | --- | --- | --- |
| Action Man - Robot Atak | off (10/10) | off (10/10) | off (10/10) | off (10/10) |
| Adventures of Jimmy Neutron Boy Genius, The - Attack of the Twonkies | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| American Dragon - Jake Long - Rise of the Huntsclan | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Ant Bully, The | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Barbie and the Magic of Pegasus | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Barbie in the 12 Dancing Princesses | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Batman Begins | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Bibi Blocksberg - Der Magische Hexenkreis | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Bibi und Tina - Ferien auf dem Martinshof | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Brother Bear | off (10/10) | off (10/10) | off (10/10) | off (10/10) |
| CT Special Forces 2 - Back in the Trenches | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Cabbage Patch Kids - The Patch Puppy Rescue | off (6/6) | off (6/6) | off (6/6) | off (6/6) |
| Camp Lazlo - Leaky Lake Games | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Cars - Mater-National Championship | off (8/8) | off (8/8) | off (8/8) | off (8/8) |
| Catwoman | off (8/8) | off (8/8) | off (8/8) | off (8/8) |
| Chicken Little | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Codename - Kids Next Door - Operation S.O.D.A. | off (8/8) | off (8/8) | off (8/8) | off (8/8) |
| Corvette | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Crash Bandicoot 2 - N-Tranced [Crash Bandicoot Advance 2 - Guruguru Saimin Dai Panic!] | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Crash Bandicoot Purple - Ripto's Rampage [Crash Bandicoot Fusion] | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Crash Nitro Kart [Crash Bandicoot Bakusou! Nitro Kart] | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Disney's Extreme Skate Adventure | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Dr. Seuss' The Cat in the Hat [NewKidCo, 2005] | off (6/6) | off (6/6) | off (6/6) | off (6/6) |
| Drake & Josh | off (8/8) | off (8/8) | off (8/8) | off (8/8) |
| Ed, Edd n Eddy - The Mis-Edventures | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Enchanted - Once Upon Andalasia | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Finding Nemo | off (10/10) | off (10/10) | off (10/10) | off (10/10) |
| Ford Racing 3 | off (8/8) | off (8/8) | off (8/8) | off (8/8) |
| Foster's Home for Imaginary Friends | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Happy Feet | off (11/11) | off (11/11) | off (11/11) | off (11/11) |
| Harry Potter and the Goblet of Fire | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Herbie - Fully Loaded | off (7/7) | off (7/7) | off (7/7) | off (7/7) |
| Home on the Range | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Iridion II | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Jazz Jackrabbit | off (9/9) | off (9/9) | off (9/9) | off (9/9) |
| Jet Grind Radio [Jet Set Radio] | off (5/5) | off (5/5) | off (5/5) | off (5/5) |
| Justice League Heroes - The Flash | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Kill Switch | off (11/11) | off (11/11) | off (11/11) | off (11/11) |
| Kim Possible 2 - Drakken's Demise | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Kim Possible 3 - Team Possible | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Kong - King of Atlantis | off (4/4) | off (4/4) | off (4/4) | off (4/4) |
| Lion King 1½, The | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Lizzie McGuire 2 - Lizzie Diaries | off (6/6) | off (6/6) | off (6/6) | off (6/6) |
| Looney Tunes Double Pack | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Madagascar | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Madagascar - Operation Penguin | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Maya the Bee - Sweet Gold | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Mighty Beanz - Pocket Puzzles | off (8/8) | off (8/8) | off (8/8) | off (8/8) |
| Monster House | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Monster Truck Madness | off (2/2) | off (2/2) | off (2/2) | off (2/2) |
| My Animal Centre in Africa | off (5/5) | off (5/5) | off (5/5) | off (5/5) |
| Over the Hedge | off (10/10) | off (10/10) | off (10/10) | off (10/10) |
| Over the Hedge - Hammy Goes Nuts | off (8/8) | off (8/8) | off (8/8) | off (8/8) |
| Polar Express, The | off (9/9) | off (9/9) | off (9/9) | off (9/9) |
| Powerpuff Girls, The - Him and Seek | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Rayman Raving Rabbids [Rayman contre les Lapins Crétins] | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Scooby-Doo! - Mystery Mayhem | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Scooby-Doo! - Unmasked | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Shark Tale | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Shrek 2 | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Shrek 2 - Beg for Mercy | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Shrek the Third | off (11/11) | off (11/11) | off (11/11) | off (11/11) |
| Sigma Star Saga | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Sims 2, The - Pets | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Spider-Man 3 | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| SpongeBob SquarePants - Battle for Bikini Bottom | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| SpongeBob SquarePants - Creature from the Krusty Krab | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| SpongeBob SquarePants - Lights, Camera, Pants | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| SpongeBob SquarePants Movie, The | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Spyro Orange - The Cortex Conspiracy [Spyro Fusion] | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Tak - The Great Juju Challenge | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Teen Titans | off (11/11) | off (11/11) | off (11/11) | off (11/11) |
| Teen Titans 2 | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| That's So Raven | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| That's So Raven 2 - Supernatural Style | off (10/10) | off (10/10) | off (10/10) | off (10/10) |
| The Suite Life of Zack & Cody - Tipton Caper | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Tony Hawk's American Sk8land | off (9/9) | off (9/9) | off (9/9) | off (9/9) |
| Tony Hawk's Pro Skater 4 | off (10/10) | off (10/10) | off (10/10) | off (10/10) |
| Tony Hawk's Underground | off (7/7) | off (7/7) | off (7/7) | off (7/7) |
| Top Gear Rally | off (2/2) | off (2/2) | off (2/2) | off (2/2) |
| Trick Star | off (3/3) | off (3/3) | off (3/3) | off (3/3) |
| Ultimate Spider-Man | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Unfabulous | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Wilden Fussball-Kerle, Die - Entscheidung im Teufelstopf | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| Wilden Fussball-Kerle, Die - Gefahr im Wilde Kerle Land | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| X-Men - The Official Game | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| X-Men 2 - Wolverine's Revenge | off (12/12) | off (12/12) | off (12/12) | off (12/12) |
| everGirl | off (10/10) | off (10/10) | off (10/10) | off (10/10) |

## Shared PCM recordings

Across the GAX 3 games, **1525** distinct recordings were heard. **308** of them occur in two or more games (the most widely used one in 25 games). Identical sample data, or the same length within 0.5% with matching envelope and spectrum, counts as the same recording.

| GAX 3 game | recordings heard | shared with other GAX 3 games | share |
| --- | --- | --- | --- |
| Action Man - Robot Atak | 14 | 5 | 36% |
| Adventures of Jimmy Neutron Boy Genius, The - Attack of the Twonkies | 17 | 8 | 47% |
| American Dragon - Jake Long - Rise of the Huntsclan | 27 | 23 | 85% |
| Ant Bully, The | 23 | 22 | 96% |
| Barbie and the Magic of Pegasus | 14 | 12 | 86% |
| Barbie in the 12 Dancing Princesses | 15 | 13 | 87% |
| Batman Begins | 20 | 9 | 45% |
| Bibi Blocksberg - Der Magische Hexenkreis | 36 | 28 | 78% |
| Bibi und Tina - Ferien auf dem Martinshof | 17 | 13 | 76% |
| Brother Bear | 25 | 18 | 72% |
| CT Special Forces 2 - Back in the Trenches | 20 | 7 | 35% |
| Cabbage Patch Kids - The Patch Puppy Rescue | 14 | 13 | 93% |
| Camp Lazlo - Leaky Lake Games | 17 | 5 | 29% |
| Cars - Mater-National Championship | 34 | 0 | 0% |
| Catwoman | 22 | 14 | 64% |
| Chicken Little | 13 | 6 | 46% |
| Codename - Kids Next Door - Operation S.O.D.A. | 28 | 13 | 46% |
| Corvette | 11 | 6 | 55% |
| Crash Bandicoot 2 - N-Tranced [Crash Bandicoot Advance 2 - Guruguru Saimin Dai Panic!] | 40 | 13 | 32% |
| Crash Bandicoot Purple - Ripto's Rampage [Crash Bandicoot Fusion] | 33 | 24 | 73% |
| Crash Nitro Kart [Crash Bandicoot Bakusou! Nitro Kart] | 35 | 8 | 23% |
| Disney's Extreme Skate Adventure | 35 | 2 | 6% |
| Dr. Seuss' The Cat in the Hat [NewKidCo, 2005] | 16 | 1 | 6% |
| Drake & Josh | 18 | 12 | 67% |
| Ed, Edd n Eddy - The Mis-Edventures | 15 | 4 | 27% |
| Enchanted - Once Upon Andalasia | 21 | 17 | 81% |
| Finding Nemo | 30 | 8 | 27% |
| Ford Racing 3 | 26 | 14 | 54% |
| Foster's Home for Imaginary Friends | 31 | 23 | 74% |
| Happy Feet | 35 | 20 | 57% |
| Harry Potter and the Goblet of Fire | 104 | 0 | 0% |
| Herbie - Fully Loaded | 21 | 10 | 48% |
| Home on the Range | 14 | 5 | 36% |
| Iridion II | 20 | 1 | 5% |
| Jazz Jackrabbit | 28 | 0 | 0% |
| Jet Grind Radio [Jet Set Radio] | 26 | 1 | 4% |
| Justice League Heroes - The Flash | 36 | 24 | 67% |
| Kill Switch | 22 | 9 | 41% |
| Kim Possible 2 - Drakken's Demise | 16 | 12 | 75% |
| Kim Possible 3 - Team Possible | 18 | 17 | 94% |
| Kong - King of Atlantis | 15 | 10 | 67% |
| Lion King 1½, The | 20 | 15 | 75% |
| Lizzie McGuire 2 - Lizzie Diaries | 15 | 11 | 73% |
| Looney Tunes Double Pack | 18 | 17 | 94% |
| Madagascar | 24 | 17 | 71% |
| Madagascar - Operation Penguin | 29 | 24 | 83% |
| Maya the Bee - Sweet Gold | 27 | 0 | 0% |
| Mighty Beanz - Pocket Puzzles | 22 | 7 | 32% |
| Monster House | 25 | 7 | 28% |
| Monster Truck Madness | 10 | 5 | 50% |
| My Animal Centre in Africa | 14 | 0 | 0% |
| Over the Hedge | 39 | 25 | 64% |
| Over the Hedge - Hammy Goes Nuts | 18 | 15 | 83% |
| Polar Express, The | 13 | 8 | 62% |
| Powerpuff Girls, The - Him and Seek | 8 | 5 | 62% |
| Rayman Raving Rabbids [Rayman contre les Lapins Crétins] | 62 | 0 | 0% |
| Scooby-Doo! - Mystery Mayhem | 21 | 3 | 14% |
| Scooby-Doo! - Unmasked | 34 | 11 | 32% |
| Shark Tale | 28 | 16 | 57% |
| Shrek 2 | 45 | 14 | 31% |
| Shrek 2 - Beg for Mercy | 14 | 6 | 43% |
| Shrek the Third | 16 | 2 | 12% |
| Sigma Star Saga | 26 | 13 | 50% |
| Sims 2, The - Pets | 44 | 26 | 59% |
| Spider-Man 3 | 32 | 11 | 34% |
| SpongeBob SquarePants - Battle for Bikini Bottom | 34 | 22 | 65% |
| SpongeBob SquarePants - Creature from the Krusty Krab | 24 | 0 | 0% |
| SpongeBob SquarePants - Lights, Camera, Pants | 41 | 31 | 76% |
| SpongeBob SquarePants Movie, The | 37 | 22 | 60% |
| Spyro Orange - The Cortex Conspiracy [Spyro Fusion] | 33 | 25 | 76% |
| Tak - The Great Juju Challenge | 30 | 17 | 57% |
| Teen Titans | 22 | 19 | 86% |
| Teen Titans 2 | 22 | 18 | 82% |
| That's So Raven | 23 | 14 | 61% |
| That's So Raven 2 - Supernatural Style | 30 | 28 | 93% |
| The Suite Life of Zack & Cody - Tipton Caper | 20 | 2 | 10% |
| Tony Hawk's American Sk8land | 38 | 8 | 21% |
| Tony Hawk's Pro Skater 4 | 7 | 3 | 43% |
| Tony Hawk's Underground | 19 | 3 | 16% |
| Top Gear Rally | 15 | 1 | 7% |
| Trick Star | 17 | 2 | 12% |
| Ultimate Spider-Man | 48 | 25 | 52% |
| Unfabulous | 48 | 24 | 50% |
| Wilden Fussball-Kerle, Die - Entscheidung im Teufelstopf | 19 | 13 | 68% |
| Wilden Fussball-Kerle, Die - Gefahr im Wilde Kerle Land | 30 | 13 | 43% |
| X-Men - The Official Game | 32 | 22 | 69% |
| X-Men 2 - Wolverine's Revenge | 23 | 5 | 22% |
| everGirl | 27 | 23 | 85% |

Most shared pairs: Crash Bandicoot Purple - Ripto's Rampage [Crash Bandicoot Fusion] + Spyro Orange - The Cortex Conspiracy [Spyro Fusion] (23); That's So Raven 2 - Supernatural Style + everGirl (20); SpongeBob SquarePants - Battle for Bikini Bottom + SpongeBob SquarePants - Lights, Camera, Pants (19); SpongeBob SquarePants - Lights, Camera, Pants + SpongeBob SquarePants Movie, The (19); SpongeBob SquarePants - Battle for Bikini Bottom + SpongeBob SquarePants Movie, The (18); Teen Titans + Teen Titans 2 (16); Bibi Blocksberg - Der Magische Hexenkreis + That's So Raven 2 - Supernatural Style (15); Brother Bear + Lion King 1½, The (15); Madagascar + Madagascar - Operation Penguin (13); Bibi Blocksberg - Der Magische Hexenkreis + Bibi und Tina - Ferien auf dem Martinshof (12); Bibi Blocksberg - Der Magische Hexenkreis + Cabbage Patch Kids - The Patch Puppy Rescue (12); Justice League Heroes - The Flash + X-Men - The Official Game (12); Barbie and the Magic of Pegasus + Barbie in the 12 Dancing Princesses (11); Bibi Blocksberg - Der Magische Hexenkreis + everGirl (11); Happy Feet + Sims 2, The - Pets (11).

For an MP2000 game the same measure is the share of its recordings that also occur in other games by the same developer. MP2000 games with recordings identical to ones in GAX 3 games: none.

## Method

* **Per song:** PSG notes start when a channel starts sounding, its level jumps up (re-trigger) or its pitch moves by ¾ semitone or more. ADSR is read from the per-frame envelope level of each note: attack = frames to 95% of the peak; sustain = the longest flat stretch after the peak; decay = frames from peak to that stretch; release = frames after it (MP2000 PCM: frames after the key-off flag). Role: noise = percussion; tone channels by median pitch (bass below E3, mid to G4, high above).
* **Wave channel:** the 32 (or 64) nibbles playing each frame, reduced to one period (a buffer holding the waveform twice counts once, an octave up), rotated so the fundamental starts at a rising zero, unit RMS, averaged over every frame it sounds.
* **Loudness:** PSG per channel from the hardware state (envelope level × NR50 master × PSG ratio, wave scaled by its waveform RMS) as dB of one full-scale square; PSG and PCM output levels in dBFS from the two separate renders (DirectSound only, PSG only), "while playing" = 100 ms blocks above −60 dBFS.
* **PCM samples:** MP2000 from each DirectSound channel's WaveData (loop flag, loop start, size, rate = freq/1024, i.e. the rate at key 60); GAX from the song-channel records in the engine's work RAM (found again in every song: the instrument pointer, the read position with 11 fraction bits, the pitch, the envelope level and the channel volume) and the instrument the record points to: its first sounding row names a slot (tuning, loop start and end, ping-pong flag) and a sample, read from the sample table of the song whose instrument table lists the instrument. GAX stores no sample rate, and games tune a sample either in its slot (tuning in 1/32 semitone) or in the instrument rows (most Vicarious Visions games leave every slot at 0), so a GAX sample's rate is the rate it is played at (the median over its notes), as for MP2000 samples whose header holds no usable rate. GAX 3 samples are unsigned 8-bit and are compared as signed data. Drum = not looping and no clear period (autocorrelation peak after the first zero crossing below 0.5). Sample rate = the sample's own rate; playback rate = what it actually played at.
* **Per game:** median over its songs. **GAX 3 profile:** mean over the GAX 3 games; spread = their standard deviation.
* **Distance:** per measure |game − GAX 3| ÷ max(a fixed "clearly different" step, the GAX 3 spread), capped at 5. A measure GAX 3 has and the game lacks (a PSG channel it never uses) counts 5. Category = RMS of its measures; overall = mean of the 8 categories. Steps: 0.1–0.15 for shares of time/notes, ¼ octave for rates, ½ octave for pitch, 1–2 frames for envelope times, 0.12 for sustain levels, 3 dB for levels.
* GAX mixes in software like MP2000 (a RAM buffer DMA'd to FIFO A), so its hardware handling is directly comparable.
* Nothing here contains ROM data, samples or audio; the scripts read GSF sets you supply.
