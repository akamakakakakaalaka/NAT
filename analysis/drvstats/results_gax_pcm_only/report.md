# Which MP2000 game is closest to Shin'en's GAX Sound Engine against the MP2000 games that play no PSG?

**Strawberry Shortcake - Sweet Dreams** (2006, Gorilla Systems) is the closest of 341 MP2000 games, overall distance **0.84**. Next: Inspector Gadget Racing (2003) 0.86; Shin Megami Tensei Devil Children - Koori no Sho (2003) 0.90; Spy Kids 3-D - Game Over (2003) 0.91; Fruits Mura no Doubutsu-tachi (2004) 0.92.

Distances are in units of "clearly different" (see *Method*): 0 is identical to the GAX average, 1 is one clear step away, 5 is the cap. For reference, the GAX games themselves sit at 0.42–2.01 from their own average.

Closest game per category:

| category | closest MP2000 game | distance | runner-up |
| --- | --- | --- | --- |
| Hardware handling | F-Zero Climax (2004) | 0.08 | Droopy's Tennis Open 0.18 |
| PCM recordings shared between games | Danny Phantom - Urban Jungle (2006) | 0.06 | Simpsons, The - Road Rage 0.07 |
| PCM loop patterns | Super Real Mahjong - Dousoukai (2004) | 0.32 | Combat Choro Q - Advance Daisakusen 0.40 |
| PCM ADSR | Droopy's Tennis Open (2002) | 0.43 | Yu-Gi-Oh! - The Sacred Cards [Yu-Gi-Oh! Duel Monsters 7 - Kettou Toshi Densetsu] 0.44 |
| PCM channel use | Mega Man Zero 2 [Rockman Zero 2] (2003) | 0.15 | Flushed Away 0.19 |
| PCM loudness | Boxing Fever (2001) | 0.74 | Golden Sun - The Lost Age [Ougon no Taiyou - Ushinawareshi Jidai] 0.84 |
| PCM sample rate | Jajamaru Jr. Denshouki - Jalecolle mo Arisourou (2004) | 0.34 | Moero!! Jaleco Collection 0.34 |

## Data

* **GAX driver:** 124 games, 1242 songs. Each game counts once in the average, whatever its number of songs: Action Man - Robot Atak, Adventures of Jimmy Neutron Boy Genius, The - Attack of the Twonkies, American Dragon - Jake Long - Rise of the Huntsclan, American Tail, An - Fievel's Gold Rush, Ant Bully, The, Barbie and the Magic of Pegasus, Barbie in the 12 Dancing Princesses, Batman Begins, Bibi Blocksberg - Der Magische Hexenkreis, Bibi und Tina - Ferien auf dem Martinshof, Brother Bear, Bruce Lee - Return of the Legend, CT Special Forces, CT Special Forces 2 - Back in the Trenches, Cabbage Patch Kids - The Patch Puppy Rescue, Caesars Palace Advance - Millennium Gold Edition, Camp Lazlo - Leaky Lake Games, Cars - Mater-National Championship, Catwoman, Chicken Little, Codename - Kids Next Door - Operation S.O.D.A., Comix Zone, Corvette, Crash Bandicoot - The Huge Adventure [Crash Bandicoot XS] [Crash Bandicoot Advance], Crash Bandicoot 2 - N-Tranced [Crash Bandicoot Advance 2 - Guruguru Saimin Dai Panic!], Crash Bandicoot Purple - Ripto's Rampage [Crash Bandicoot Fusion], Crash Nitro Kart [Crash Bandicoot Bakusou! Nitro Kart], Dark Arena, Dexter's Laboratory - Deesaster Strikes!, Disney's Extreme Skate Adventure, Downforce, Dr. Seuss' The Cat in the Hat [NewKidCo, 2005], Drake & Josh, Earthworm Jim, Ed, Edd n Eddy - The Mis-Edventures, Enchanted - Once Upon Andalasia, European Super League, F-14 Tomcat, FILA Decathlon, Finding Nemo, Ford Racing 3, Fortress, Foster's Home for Imaginary Friends, Frogger Advance - The Great Quest, Happy Feet, Harry Potter and the Goblet of Fire, Herbie - Fully Loaded, Home on the Range, Ice Age, Iridion 3D, Iridion II, Jackie Chan Adventures - Legend of the Dark Hand, Jazz Jackrabbit, Jet Grind Radio [Jet Set Radio], Justice League Heroes - The Flash, Kill Switch, Kim Possible 2 - Drakken's Demise, Kim Possible 3 - Team Possible, Kong - King of Atlantis, Lion King 1½, The, Lizzie McGuire 2 - Lizzie Diaries, Looney Tunes Double Pack, M&M's - Blast!, Madagascar, Madagascar - Operation Penguin, Maya the Bee - Sweet Gold, Maya the Bee - The Great Adventure, Mighty Beanz - Pocket Puzzles, Mike Tyson Boxing, Monster House, Monster Truck Madness, Mortal Kombat Advance, My Animal Centre in Africa, NBA Jam 2002, Next Generation Tennis, Over the Hedge, Over the Hedge - Hammy Goes Nuts, Pinky and the Brain - The Master Plan, Planet of the Apes, Polar Express, The, Power Rangers - Time Force, Powerpuff Girls, The - Him and Seek, Powerpuff Girls, The - Mojo Jojo A-Go-Go, Rayman Raving Rabbids [Rayman contre les Lapins Crétins], Salt Lake 2002, Santa Claus Junior, Scooby-Doo! - Mystery Mayhem, Scooby-Doo! - Unmasked, Shark Tale, Shrek 2, Shrek 2 - Beg for Mercy, Shrek the Third, Sigma Star Saga, Sims 2, The - Pets, Spider-Man - Mysterio's Menace, Spider-Man 3, SpongeBob SquarePants - Battle for Bikini Bottom, SpongeBob SquarePants - Creature from the Krusty Krab, SpongeBob SquarePants - Lights, Camera, Pants, SpongeBob SquarePants - Revenge of The Flying Dutchman, SpongeBob SquarePants Movie, The, Spyro Orange - The Cortex Conspiracy [Spyro Fusion], Tak - The Great Juju Challenge, Tang Tang, Teen Titans, Teen Titans 2, That's So Raven, That's So Raven 2 - Supernatural Style, The Suite Life of Zack & Cody - Tipton Caper, Tony Hawk's American Sk8land, Tony Hawk's Pro Skater 2, Tony Hawk's Pro Skater 3, Tony Hawk's Pro Skater 4, Tony Hawk's Underground, Top Gear Rally, Treasure Planet, Trick Star, Ultimate Spider-Man, Unfabulous, Wilden Fussball-Kerle, Die - Entscheidung im Teufelstopf, Wilden Fussball-Kerle, Die - Gefahr im Wilde Kerle Land, X-Men - The Official Game, X-Men 2 - Wolverine's Revenge, everGirl.
* **MP2000:** 341 games, 3364 songs (up to 12 BGM tracks per game, spread over its track list; tracks of 25 s or more; the first 120 s of each).
* Every song was played on the mGBA core (`tools/gsf2wav`) twice: DirectSound only with a per-frame log (`--deep`: sound registers, PSG state, DMA source addresses, FIFO levels, MP2000 SoundInfo and all channel structs), then PSG only, plus a third run logging the GAX song-channel records in the engine's work RAM every frame (`--probe`). Everything below is measured from those runs.

PCM-only comparison: GAX plays no PSG, so every measured GAX song counts (124 games, 1242 songs). Against them, only the MP2000 games in which no PSG channel plays a note in any measured song: 341 of the 764 MP2000 games. With no PSG on either side, the four PSG categories and the two PSG hardware settings (PSG/DirectSound mix ratio, NR50 master volume) are left out; the overall distance is the mean of the other 7 categories.

## Overall ranking (top 40)

| # | game | year | developer | songs | overall | Hardware handling | Shared PCM recordings | PCM loop patterns | PCM ADSR | PCM channel use | PCM loudness | PCM sample rate | recordings shared with GAX games |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Strawberry Shortcake - Sweet Dreams | 2006 | Gorilla Systems | 5 | **0.84** | 0.42 | 0.24 | 1.25 | 0.57 | 0.53 | 2.10 | 0.80 | 0 |
| 2 | Inspector Gadget Racing | 2003 | Bit Managers | 5 | **0.86** | 0.24 | 0.69 | 1.35 | 0.46 | 0.60 | 1.59 | 1.12 | 0 |
| 3 | Shin Megami Tensei Devil Children - Koori no Sho | 2003 | Multimedia Intelligence Transfer | 12 | **0.90** | 0.68 | 0.55 | 1.12 | 0.82 | 0.35 | 1.55 | 1.20 | 0 |
| 4 | Spy Kids 3-D - Game Over | 2003 | Digital Eclipse | 6 | **0.91** | 0.42 | 1.35 | 0.72 | 0.80 | 0.58 | 1.66 | 0.81 | 0 |
| 5 | Fruits Mura no Doubutsu-tachi | 2004 | TDK Core | 12 | **0.92** | 1.85 | 1.11 | 0.93 | 0.49 | 0.57 | 0.98 | 0.48 | 0 |
| 6 | Super Real Mahjong - Dousoukai | 2004 | Seta | 12 | **0.92** | 0.68 | 1.35 | 0.32 | 0.60 | 0.37 | 1.93 | 1.18 | 0 |
| 7 | Taiketsu! Ultra Hero | 2004 | Jorudan | 7 | **0.93** | 0.58 | 1.15 | 0.90 | 0.96 | 0.80 | 1.75 | 0.39 | 0 |
| 8 | Lilliput Oukoku - Lillimoni to Issho Puni! | 2004 | Alpha Unit | 12 | **0.94** | 0.86 | 0.72 | 0.98 | 0.71 | 0.80 | 1.92 | 0.58 | 0 |
| 9 | Little Mermaid, The - Magic in Two Kingdoms | 2006 | Gorilla Systems | 9 | **0.94** | 0.58 | 0.70 | 1.15 | 0.66 | 0.62 | 2.50 | 0.37 | 0 |
| 10 | Mega Man Zero 3 [Rockman Zero 3] | 2004 | Inti Creates | 12 | **0.94** | 0.72 | 0.88 | 1.20 | 0.66 | 0.37 | 1.70 | 1.07 | 0 |
| 11 | Mario Golf - Advance Tour [Mario Golf - GBA Tour] | 2004 | Camelot | 12 | **0.95** | 2.31 | 0.24 | 0.82 | 0.69 | 0.81 | 1.19 | 0.59 | 0 |
| 12 | Dragon Ball Z - Supersonic Warriors [Dragon Ball Z - Bukuu Tougeki] | 2004 | Arc System Works, cavia | 12 | **0.96** | 0.68 | 1.56 | 0.53 | 0.72 | 0.50 | 1.62 | 1.12 | 0 |
| 13 | Mugenborg | 2003 | KCE Tokyo | 12 | **0.97** | 0.54 | 1.12 | 1.29 | 0.69 | 0.53 | 1.72 | 0.89 | 0 |
| 14 | Golden Sun [Ougon no Taiyou – Hirakareshi Fuuin] | 2001 | Camelot | 12 | **0.97** | 1.75 | 0.58 | 0.90 | 0.76 | 0.63 | 1.21 | 0.98 | 0 |
| 15 | Flushed Away | 2006 | Altron | 12 | **0.97** | 0.94 | 0.41 | 1.15 | 0.92 | 0.19 | 1.61 | 1.59 | 0 |
| 16 | Shaun Palmer's Pro Snowboarder | 2001 | Natsume | 12 | **0.97** | 0.71 | 1.33 | 0.59 | 1.03 | 0.55 | 1.38 | 1.24 | 0 |
| 17 | Golden Sun - The Lost Age [Ougon no Taiyou - Ushinawareshi Jidai] | 2002 | Camelot | 12 | **0.98** | 2.37 | 0.49 | 0.94 | 0.71 | 0.45 | 0.84 | 1.05 | 0 |
| 18 | Combat Choro Q - Advance Daisakusen | 2002 | Access | 12 | **0.99** | 1.85 | 0.72 | 0.40 | 0.91 | 0.52 | 1.48 | 1.05 | 0 |
| 19 | Mega Man Zero 2 [Rockman Zero 2] | 2003 | Inti Creates | 12 | **0.99** | 0.72 | 1.04 | 1.21 | 0.66 | 0.15 | 2.15 | 1.00 | 0 |
| 20 | Danny Phantom - Urban Jungle | 2006 | Altron | 12 | **0.99** | 0.94 | 0.06 | 0.92 | 0.90 | 0.70 | 1.69 | 1.74 | 0 |
| 21 | Nicktoons - Freeze Frame Frenzy [SpongeBob SquarePants and Friends in Freeze Frame Frenzy] | 2004 | Altron | 12 | **0.99** | 0.94 | 0.30 | 0.89 | 0.91 | 0.71 | 1.59 | 1.62 | 0 |
| 22 | Droopy's Tennis Open | 2002 | Bit Managers | 5 | **1.00** | 0.18 | 0.56 | 1.70 | 0.43 | 0.75 | 2.18 | 1.17 | 0 |
| 23 | Shin Megami Tensei | 2003 | Atlus | 12 | **1.00** | 0.60 | 0.41 | 1.23 | 0.82 | 0.32 | 1.96 | 1.64 | 0 |
| 24 | Morning Adventure, The - Mañanitos Bollycao | 2003 | Bit Managers | 3 | **1.00** | 0.34 | 1.15 | 0.89 | 0.55 | 1.07 | 1.92 | 1.10 | 0 |
| 25 | Shin Megami Tensei II | 2003 | Atlus | 12 | **1.00** | 0.60 | 0.19 | 1.09 | 0.85 | 0.44 | 2.21 | 1.63 | 0 |
| 26 | Super Bust-A-Move [Super Puzzle Bobble Advance] | 2001 | Taito | 8 | **1.00** | 1.08 | 0.65 | 0.84 | 0.97 | 0.66 | 1.15 | 1.68 | 0 |
| 27 | Crayon Shin-chan - Densetsu wo Yobu Omake no Miyako Shockgaan! [Shin chan contra los Munecos de Shock Gahn] | 2006 | Inti Creates | 12 | **1.01** | 0.72 | 1.08 | 0.88 | 0.77 | 0.34 | 2.26 | 0.99 | 0 |
| 28 | Oshaberi Inko Club | 2002 | Alpha Unit | 10 | **1.01** | 1.85 | 0.97 | 0.65 | 0.63 | 0.43 | 1.53 | 1.03 | 0 |
| 29 | Duel Masters 3 | 2004 | A.I | 12 | **1.01** | 0.80 | 1.16 | 0.44 | 0.75 | 0.74 | 1.90 | 1.31 | 0 |
| 30 | Hi Hi Puffy Ami Yumi - Puffy Ami Yumi and the Manga Madman! (Beta) (200X-01-23)(Altron)(D3 Publisher)[GBA] |  | Hi Hi Puffy Ami Yumi - Puffy Ami Yumi and the Manga Madman! (Beta) (200X-01-23)(Altron)(D3 Publisher)[GBA] | 12 | **1.01** | 0.99 | 1.15 | 0.56 | 0.93 | 0.39 | 1.57 | 1.50 | 0 |
| 31 | Petz - Hamsterz Life 2 [Hamster Club 3] | 2002 | Nekogumi | 12 | **1.01** | 0.72 | 1.12 | 1.69 | 0.90 | 0.48 | 1.44 | 0.76 | 0 |
| 32 | ATV - Quad Power Racing | 2002 | Tantalus | 5 | **1.02** | 0.76 | 0.55 | 0.97 | 1.11 | 1.15 | 0.90 | 1.68 | 0 |
| 33 | Mega Man Zero [Rockman Zero] | 2002 | Inti Creates | 12 | **1.02** | 0.72 | 0.86 | 1.12 | 0.88 | 0.65 | 1.84 | 1.06 | 0 |
| 34 | Koukou Juken Advance Series - Eigo Koubun-hen 26 Units Shuuroku | 2001 | NdCUBE | 4 | **1.02** | 1.98 | 0.39 | 0.87 | 0.80 | 0.70 | 1.05 | 1.35 | 0 |
| 35 | Sylvanian Families - Fashion Designer ni Naritai! - Kurumi-risu no Onnanoko | 2004 | Epoch | 12 | **1.03** | 1.77 | 0.25 | 0.94 | 0.86 | 0.62 | 1.49 | 1.26 | 0 |
| 36 | Fancy Pocket | 2002 | Jorudan | 11 | **1.03** | 0.72 | 0.24 | 2.09 | 1.10 | 0.68 | 1.54 | 0.81 | 0 |
| 37 | Hamepane Tokyo Mew Mew | 2002 | Winkysoft | 8 | **1.04** | 1.86 | 0.83 | 0.47 | 0.45 | 0.79 | 2.28 | 0.58 | 0 |
| 38 | Ultra Keibitai - Monster Attack | 2004 | Rocket Company | 12 | **1.04** | 0.68 | 1.26 | 1.07 | 0.86 | 0.44 | 1.75 | 1.21 | 0 |
| 39 | Boukyaku no Senritsu | 2004 | Alpha Unit | 12 | **1.04** | 0.86 | 0.47 | 1.42 | 0.84 | 0.77 | 2.42 | 0.53 | 0 |
| 40 | Mario Tennis - Power Tour [Mario Tennis Advance] [Mario Power Tennis] | 2005 | Camelot | 12 | **1.04** | 2.35 | 0.37 | 0.91 | 0.80 | 0.81 | 1.25 | 0.82 | 0 |

The full list is in `ranking.csv`.

## The GAX games against their own average

Each GAX game against the GAX average it is part of: how far the driver's own games spread, category by category.

| game | overall | Hardware handling | Shared PCM recordings | PCM loop patterns | PCM ADSR | PCM channel use | PCM loudness | PCM sample rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Over the Hedge | 0.42 | 0.18 | 0.80 | 0.28 | 0.43 | 0.22 | 0.08 | 0.94 |
| Wilden Fussball-Kerle, Die - Gefahr im Wilde Kerle Land | 0.45 | 0.08 | 0.35 | 0.38 | 1.02 | 0.48 | 0.21 | 0.66 |
| Shark Tale | 0.46 | 0.08 | 0.36 | 0.48 | 0.40 | 0.46 | 0.74 | 0.68 |
| American Dragon - Jake Long - Rise of the Huntsclan | 0.46 | 0.31 | 0.95 | 0.33 | 0.43 | 0.25 | 0.33 | 0.63 |
| Codename - Kids Next Door - Operation S.O.D.A. | 0.48 | 0.34 | 0.25 | 0.56 | 0.45 | 0.70 | 0.32 | 0.76 |
| Crash Bandicoot Purple - Ripto's Rampage [Crash Bandicoot Fusion] | 0.48 | 0.18 | 0.78 | 0.40 | 0.50 | 0.33 | 0.31 | 0.89 |
| Disney's Extreme Skate Adventure | 0.49 | 0.08 | 1.11 | 0.24 | 0.33 | 0.63 | 0.48 | 0.53 |
| SpongeBob SquarePants - Lights, Camera, Pants | 0.49 | 0.18 | 1.02 | 0.34 | 0.31 | 0.46 | 0.43 | 0.68 |
| Action Man - Robot Atak | 0.49 | 0.35 | 0.69 | 0.42 | 0.46 | 0.57 | 0.34 | 0.62 |
| Unfabulous | 0.50 | 0.31 | 0.95 | 0.44 | 0.35 | 0.25 | 0.80 | 0.42 |
| Teen Titans 2 | 0.51 | 0.08 | 0.85 | 0.44 | 0.42 | 0.35 | 0.84 | 0.56 |
| Scooby-Doo! - Unmasked | 0.51 | 0.18 | 0.60 | 0.66 | 0.40 | 0.52 | 0.63 | 0.54 |
| Tak - The Great Juju Challenge | 0.51 | 0.18 | 0.42 | 0.53 | 0.55 | 0.72 | 0.24 | 0.95 |
| Happy Feet | 0.52 | 0.18 | 0.60 | 0.59 | 0.82 | 0.56 | 0.18 | 0.68 |
| Drake & Josh | 0.52 | 0.18 | 0.58 | 0.46 | 0.81 | 0.25 | 0.60 | 0.79 |
| Madagascar - Operation Penguin | 0.52 | 0.08 | 0.92 | 0.49 | 0.41 | 0.45 | 0.52 | 0.80 |
| Mighty Beanz - Pocket Puzzles | 0.53 | 0.42 | 0.35 | 0.39 | 0.52 | 0.62 | 0.56 | 0.82 |
| Sims 2, The - Pets | 0.53 | 0.39 | 0.89 | 0.30 | 0.45 | 0.78 | 0.45 | 0.47 |
| Wilden Fussball-Kerle, Die - Entscheidung im Teufelstopf | 0.54 | 0.08 | 0.58 | 0.40 | 0.38 | 0.26 | 1.31 | 0.76 |
| Home on the Range | 0.55 | 0.31 | 0.69 | 0.95 | 0.54 | 0.14 | 0.37 | 0.84 |
| Chicken Little | 0.55 | 0.29 | 0.73 | 0.61 | 0.83 | 0.77 | 0.08 | 0.56 |
| CT Special Forces 2 - Back in the Trenches | 0.56 | 0.18 | 0.33 | 0.60 | 0.73 | 0.53 | 0.86 | 0.69 |
| Catwoman | 0.56 | 0.23 | 0.42 | 0.63 | 0.65 | 0.24 | 1.24 | 0.49 |
| Ed, Edd n Eddy - The Mis-Edventures | 0.57 | 0.18 | 0.72 | 0.50 | 0.75 | 0.43 | 0.41 | 0.97 |
| Foster's Home for Imaginary Friends | 0.57 | 0.08 | 0.77 | 0.80 | 0.63 | 0.65 | 0.61 | 0.45 |
| SpongeBob SquarePants Movie, The | 0.58 | 0.18 | 0.84 | 0.32 | 0.60 | 0.26 | 0.64 | 1.22 |
| Batman Begins | 0.59 | 0.08 | 0.18 | 0.90 | 0.80 | 0.90 | 0.56 | 0.73 |
| Scooby-Doo! - Mystery Mayhem | 0.60 | 0.35 | 0.77 | 0.57 | 0.69 | 0.52 | 0.62 | 0.67 |
| Camp Lazlo - Leaky Lake Games | 0.60 | 0.24 | 0.56 | 0.99 | 0.77 | 0.59 | 0.42 | 0.63 |
| Ford Racing 3 | 0.60 | 0.18 | 0.24 | 0.37 | 0.60 | 0.29 | 1.67 | 0.89 |
| Spyro Orange - The Cortex Conspiracy [Spyro Fusion] | 0.60 | 0.18 | 0.84 | 0.45 | 0.81 | 0.30 | 0.83 | 0.83 |
| Ultimate Spider-Man | 0.61 | 0.08 | 0.99 | 0.65 | 0.39 | 0.48 | 1.04 | 0.63 |
| Lizzie McGuire 2 - Lizzie Diaries | 0.61 | 0.08 | 0.85 | 0.57 | 0.54 | 0.46 | 0.88 | 0.90 |
| Iridion II | 0.62 | 0.31 | 0.89 | 0.59 | 1.16 | 0.39 | 0.51 | 0.47 |
| SpongeBob SquarePants - Battle for Bikini Bottom | 0.62 | 0.18 | 1.00 | 0.36 | 0.62 | 0.34 | 0.64 | 1.20 |
| Monster Truck Madness | 0.63 | 0.18 | 1.07 | 0.48 | 0.44 | 0.21 | 0.88 | 1.13 |
| Spider-Man - Mysterio's Menace | 0.64 | 0.19 | 1.05 | 0.68 | 0.56 | 0.64 | 0.55 | 0.78 |
| Kim Possible 2 - Drakken's Demise | 0.64 | 0.31 | 0.83 | 0.61 | 0.87 | 0.47 | 0.57 | 0.84 |
| Madagascar | 0.64 | 0.42 | 0.59 | 0.47 | 1.33 | 0.78 | 0.14 | 0.79 |
| Ice Age | 0.65 | 0.18 | 1.09 | 0.64 | 0.95 | 0.52 | 0.28 | 0.88 |
| SpongeBob SquarePants - Creature from the Krusty Krab | 0.66 | 0.18 | 1.11 | 0.66 | 0.83 | 0.40 | 0.58 | 0.84 |
| Dr. Seuss' The Cat in the Hat [NewKidCo, 2005] | 0.66 | 0.08 | 1.06 | 0.46 | 0.82 | 0.17 | 1.01 | 1.05 |
| Bruce Lee - Return of the Legend | 0.66 | 0.88 | 0.97 | 0.76 | 0.46 | 0.45 | 0.66 | 0.47 |
| The Suite Life of Zack & Cody - Tipton Caper | 0.66 | 0.34 | 0.89 | 0.57 | 0.52 | 0.84 | 0.78 | 0.71 |
| Crash Bandicoot 2 - N-Tranced [Crash Bandicoot Advance 2 - Guruguru Saimin Dai Panic!] | 0.67 | 0.31 | 0.71 | 0.80 | 0.63 | 0.24 | 1.17 | 0.80 |
| Crash Nitro Kart [Crash Bandicoot Bakusou! Nitro Kart] | 0.67 | 1.08 | 0.78 | 0.23 | 0.57 | 0.34 | 1.13 | 0.53 |
| That's So Raven | 0.67 | 0.08 | 0.35 | 0.53 | 0.86 | 0.89 | 1.18 | 0.77 |
| Lion King 1½, The | 0.67 | 0.08 | 0.71 | 0.63 | 1.41 | 0.81 | 0.14 | 0.90 |
| Tony Hawk's Underground | 0.67 | 0.47 | 0.77 | 0.80 | 0.57 | 0.84 | 0.52 | 0.73 |
| Shrek the Third | 0.68 | 0.24 | 0.93 | 0.60 | 1.24 | 0.41 | 0.34 | 0.97 |
| Powerpuff Girls, The - Mojo Jojo A-Go-Go | 0.68 | 0.23 | 0.49 | 0.58 | 0.71 | 0.89 | 0.77 | 1.09 |
| X-Men - The Official Game | 0.69 | 0.08 | 0.68 | 0.78 | 1.67 | 0.49 | 0.68 | 0.43 |
| SpongeBob SquarePants - Revenge of The Flying Dutchman | 0.69 | 0.31 | 1.06 | 0.60 | 0.64 | 0.45 | 0.24 | 1.50 |
| Tony Hawk's American Sk8land | 0.69 | 0.99 | 0.88 | 0.47 | 0.47 | 0.50 | 0.98 | 0.52 |
| Jazz Jackrabbit | 0.69 | 0.35 | 1.13 | 0.81 | 0.61 | 0.41 | 0.71 | 0.81 |
| That's So Raven 2 - Supernatural Style | 0.69 | 0.29 | 1.17 | 0.55 | 0.64 | 0.55 | 0.36 | 1.28 |
| Over the Hedge - Hammy Goes Nuts | 0.69 | 0.18 | 0.94 | 0.47 | 1.02 | 0.36 | 1.10 | 0.80 |
| Corvette | 0.70 | 0.76 | 0.97 | 0.60 | 0.52 | 0.84 | 0.35 | 0.85 |
| everGirl | 0.70 | 0.18 | 0.95 | 0.52 | 0.54 | 0.48 | 0.99 | 1.24 |
| Kim Possible 3 - Team Possible | 0.70 | 0.29 | 1.19 | 0.59 | 0.90 | 0.81 | 0.32 | 0.81 |
| Adventures of Jimmy Neutron Boy Genius, The - Attack of the Twonkies | 0.70 | 0.42 | 0.39 | 0.55 | 0.72 | 0.83 | 1.07 | 0.93 |
| Caesars Palace Advance - Millennium Gold Edition | 0.70 | 0.35 | 1.38 | 0.61 | 0.57 | 0.56 | 0.89 | 0.56 |
| Power Rangers - Time Force | 0.71 | 0.26 | 0.57 | 0.68 | 0.86 | 0.71 | 0.55 | 1.31 |
| Brother Bear | 0.71 | 0.88 | 0.62 | 0.47 | 1.02 | 0.73 | 0.25 | 1.01 |
| American Tail, An - Fievel's Gold Rush | 0.72 | 0.23 | 0.89 | 1.07 | 0.60 | 0.45 | 0.87 | 0.91 |
| Treasure Planet | 0.72 | 0.91 | 0.99 | 0.48 | 0.41 | 0.45 | 0.64 | 1.13 |
| Tony Hawk's Pro Skater 3 | 0.72 | 0.35 | 1.10 | 0.81 | 0.69 | 0.73 | 0.73 | 0.65 |
| CT Special Forces | 0.73 | 0.74 | 0.78 | 0.53 | 0.87 | 0.37 | 1.06 | 0.75 |
| Kong - King of Atlantis | 0.73 | 0.08 | 0.73 | 0.64 | 1.75 | 0.74 | 0.65 | 0.51 |
| Trick Star | 0.73 | 0.42 | 0.91 | 0.71 | 0.80 | 0.98 | 0.50 | 0.79 |
| M&M's - Blast! | 0.73 | 0.76 | 1.11 | 0.57 | 0.60 | 0.92 | 0.67 | 0.50 |
| Cars - Mater-National Championship | 0.73 | 0.39 | 1.21 | 0.58 | 0.48 | 0.61 | 0.51 | 1.36 |
| Finding Nemo | 0.74 | 0.23 | 0.41 | 1.19 | 1.05 | 0.57 | 0.39 | 1.33 |
| Teen Titans | 0.74 | 0.18 | 0.96 | 1.08 | 0.42 | 0.67 | 0.89 | 0.98 |
| FILA Decathlon | 0.75 | 0.91 | 0.23 | 0.97 | 0.88 | 0.87 | 0.73 | 0.64 |
| X-Men 2 - Wolverine's Revenge | 0.76 | 0.31 | 0.59 | 1.17 | 0.85 | 0.82 | 0.84 | 0.71 |
| Comix Zone | 0.76 | 0.24 | 0.98 | 1.03 | 0.45 | 0.69 | 1.14 | 0.77 |
| Justice League Heroes - The Flash | 0.77 | 0.18 | 0.75 | 1.06 | 1.57 | 0.41 | 0.75 | 0.67 |
| Iridion 3D | 0.77 | 0.73 | 0.71 | 0.56 | 1.28 | 0.57 | 0.58 | 0.99 |
| Frogger Advance - The Great Quest | 0.78 | 0.12 | 1.74 | 0.53 | 0.63 | 0.56 | 0.88 | 1.01 |
| Bibi Blocksberg - Der Magische Hexenkreis | 0.79 | 0.29 | 0.95 | 0.96 | 0.65 | 0.84 | 1.09 | 0.72 |
| Ant Bully, The | 0.80 | 0.18 | 1.18 | 0.63 | 1.10 | 0.58 | 1.19 | 0.77 |
| Jackie Chan Adventures - Legend of the Dark Hand | 0.81 | 0.23 | 0.77 | 0.83 | 1.06 | 0.85 | 0.54 | 1.38 |
| Kill Switch | 0.82 | 0.39 | 0.14 | 1.13 | 1.51 | 1.40 | 0.46 | 0.69 |
| Spider-Man 3 | 0.82 | 0.31 | 0.51 | 0.55 | 1.01 | 0.40 | 2.25 | 0.69 |
| Next Generation Tennis | 0.82 | 0.42 | 0.11 | 1.46 | 0.83 | 1.80 | 0.42 | 0.68 |
| Cabbage Patch Kids - The Patch Puppy Rescue | 0.82 | 0.08 | 1.28 | 0.80 | 0.96 | 0.46 | 1.35 | 0.81 |
| Santa Claus Junior | 0.83 | 0.88 | 0.73 | 0.89 | 0.84 | 0.94 | 0.34 | 1.19 |
| Crash Bandicoot - The Huge Adventure [Crash Bandicoot XS] [Crash Bandicoot Advance] | 0.83 | 0.23 | 1.16 | 1.40 | 0.62 | 0.80 | 0.64 | 0.95 |
| Salt Lake 2002 | 0.84 | 0.72 | 1.55 | 0.69 | 0.65 | 0.94 | 0.81 | 0.51 |
| My Animal Centre in Africa | 0.84 | 0.24 | 1.28 | 0.47 | 1.15 | 0.36 | 1.28 | 1.11 |
| Bibi und Tina - Ferien auf dem Martinshof | 0.84 | 0.08 | 0.82 | 0.52 | 0.70 | 0.50 | 1.86 | 1.43 |
| Mortal Kombat Advance | 0.85 | 0.34 | 1.23 | 0.53 | 0.71 | 0.27 | 0.85 | 2.01 |
| Downforce | 0.87 | 0.60 | 0.76 | 1.57 | 0.80 | 0.75 | 0.57 | 1.03 |
| Dexter's Laboratory - Deesaster Strikes! | 0.87 | 0.24 | 1.34 | 0.99 | 0.58 | 0.80 | 0.54 | 1.59 |
| Monster House | 0.87 | 0.24 | 0.45 | 0.89 | 2.23 | 0.96 | 0.56 | 0.77 |
| Maya the Bee - The Great Adventure | 0.87 | 1.01 | 1.54 | 0.77 | 0.89 | 0.62 | 0.09 | 1.19 |
| Fortress | 0.89 | 0.76 | 0.78 | 1.30 | 1.09 | 0.82 | 0.89 | 0.58 |
| F-14 Tomcat | 0.91 | 0.39 | 1.27 | 1.07 | 0.73 | 0.55 | 0.53 | 1.79 |
| Earthworm Jim | 0.93 | 0.77 | 1.37 | 1.50 | 0.81 | 0.73 | 0.20 | 1.16 |
| Pinky and the Brain - The Master Plan | 0.94 | 1.02 | 2.00 | 0.69 | 0.91 | 0.96 | 0.48 | 0.53 |
| Shrek 2 | 0.95 | 0.34 | 0.90 | 0.73 | 0.62 | 0.85 | 1.95 | 1.26 |
| Sigma Star Saga | 0.97 | 0.34 | 0.18 | 0.89 | 2.15 | 1.23 | 0.43 | 1.55 |
| European Super League | 0.98 | 0.91 | 1.13 | 0.73 | 1.01 | 0.90 | 1.81 | 0.42 |
| Top Gear Rally | 1.02 | 0.49 | 1.09 | 1.21 | 1.06 | 1.72 | 0.68 | 0.92 |
| Mike Tyson Boxing | 1.03 | 0.34 | 1.12 | 1.71 | 1.03 | 1.16 | 0.86 | 1.02 |
| Jet Grind Radio [Jet Set Radio] | 1.06 | 0.61 | 1.03 | 1.55 | 0.84 | 2.21 | 0.44 | 0.77 |
| Herbie - Fully Loaded | 1.12 | 0.39 | 0.12 | 2.06 | 0.84 | 2.24 | 1.21 | 0.98 |
| Harry Potter and the Goblet of Fire | 1.12 | 0.39 | 2.23 | 1.17 | 0.93 | 1.36 | 0.58 | 1.21 |
| Tang Tang | 1.14 | 0.23 | 1.08 | 2.12 | 1.03 | 0.42 | 0.55 | 2.52 |
| Tony Hawk's Pro Skater 2 | 1.15 | 0.17 | 2.05 | 1.53 | 0.79 | 1.10 | 0.99 | 1.40 |
| Maya the Bee - Sweet Gold | 1.16 | 1.03 | 0.53 | 1.92 | 1.16 | 0.76 | 0.77 | 1.92 |
| Rayman Raving Rabbids [Rayman contre les Lapins Crétins] | 1.18 | 0.54 | 1.69 | 2.25 | 1.03 | 1.47 | 0.17 | 1.15 |
| NBA Jam 2002 | 1.52 | 0.93 | 1.76 | 1.11 | 0.89 | 3.05 | 0.80 | 2.10 |
| Powerpuff Girls, The - Him and Seek | 1.58 | 0.34 | 1.87 | 3.16 | 1.96 | 1.19 | 0.23 | 2.31 |
| Enchanted - Once Upon Andalasia | 1.76 | 0.08 | 0.83 | 2.55 | 3.65 | 1.96 | 0.52 | 2.78 |
| Tony Hawk's Pro Skater 4 | 1.78 | 0.47 | 2.00 | 3.72 | 1.95 | 2.30 | 0.40 | 1.61 |
| Looney Tunes Double Pack | 1.78 | 0.07 | 1.19 | 2.58 | 3.59 | 2.00 | 0.20 | 2.83 |
| Polar Express, The | 1.82 | 0.42 | 0.82 | 2.57 | 3.58 | 2.02 | 0.60 | 2.77 |
| Barbie in the 12 Dancing Princesses | 1.90 | 0.29 | 1.11 | 2.56 | 3.63 | 1.99 | 0.90 | 2.81 |
| Shrek 2 - Beg for Mercy | 1.90 | 0.18 | 0.64 | 2.55 | 3.66 | 1.94 | 1.54 | 2.79 |
| Planet of the Apes | 1.91 | 0.16 | 1.53 | 2.60 | 3.59 | 2.02 | 0.53 | 2.93 |
| Barbie and the Magic of Pegasus | 1.93 | 0.34 | 1.14 | 2.57 | 3.57 | 2.10 | 1.02 | 2.79 |
| Dark Arena | 2.01 | 0.16 | 1.94 | 2.56 | 3.58 | 1.95 | 1.06 | 2.80 |

## GAX profile against MP2000, category by category

GAX = mean of the 124 games (± their spread). MP2000 = median over the ranked MP2000 games (no PSG). Last column: Strawberry Shortcake - Sweet Dreams.

### Hardware handling

Closest: F-Zero Climax 0.08, Droopy's Tennis Open 0.18, Snap Kid's 0.18, Inspector Gadget Racing 0.24, Don-chan Puzzle - Hanabi de Dohn! Advance 0.29, Strawberry Shortcake - Ice Cream Island Riding Camp 0.31, Morning Adventure, The - Mañanitos Bollycao 0.34, TMNT [TMNT - Teenage Mutant Ninja Turtles] 0.35, Barbie Diaries, The - High School Mystery 0.35, J.League Winning Eleven Advance 2002 0.35.

| measure | GAX | ± | MP2000 median | Strawberry Shortcake - Sweet Dreams |
| --- | --- | --- | --- | --- |
| DirectSound voices available (log2) | 5.9 | 0.37 | 10.0 | 8.0 |
| FIFOs at 100 % volume | 100% | 0.00 | 100% | 100% |
| FIFOs in use | 102% | 0.15 | 200% | 100% |
| FIFOs routed to both speakers | 100% | 0.00 | 0% | 100% |
| PCM from a RAM mix buffer | 100% | 0.00 | 100% | 100% |
| PCM output rate (octaves) | 17.5 kHz | 0.27 | 18.2 kHz | 21.0 kHz |
| PCM streamed by DMA straight from ROM | 0% | 0.00 | 0% | 0% |
| SOUNDBIAS resolution setting | 1.00 | 0.00 | 1.00 | 1.00 |
| timer retunes per second (log2 1+n) | 0.0 | 0.01 | 0.0 | 0.0 |
| timers driving the FIFOs | 106% | 0.23 | 100% | 100% |

### Shared PCM recordings

Closest: Danny Phantom - Urban Jungle 0.06, Simpsons, The - Road Rage 0.07, Charlie and the Chocolate Factory 0.18, Shin Megami Tensei II 0.19, All Grown Up! - Express Yourself 0.20, Strawberry Shortcake - Sweet Dreams 0.24, Mario Golf - Advance Tour [Mario Golf - GBA Tour] 0.24, Fancy Pocket 0.24, Sylvanian Families - Fashion Designer ni Naritai! - Kurumi-risu no Onnanoko 0.25, Sylvanian Families - Yousei no Stick to Fushigi no Ki - Marron-inu no Onnanoko 0.25.

| measure | GAX | ± | MP2000 median | Strawberry Shortcake - Sweet Dreams |
| --- | --- | --- | --- | --- |
| distinct recordings heard (log2) | 23.0 | 0.79 | 27.0 | 26.0 |
| recordings shared with the same developer's other games | 46% | 0.30 | 1% | 54% |

### PCM loop patterns

Closest: Super Real Mahjong - Dousoukai 0.32, Combat Choro Q - Advance Daisakusen 0.40, Duel Masters 3 0.44, Hamepane Tokyo Mew Mew 0.47, One Piece 0.50, Hagane no Renkinjutsushi - Meisou no Rondo 0.52, Dragon Ball Z - Supersonic Warriors [Dragon Ball Z - Bukuu Tougeki] 0.53, Hi Hi Puffy Ami Yumi - Puffy Ami Yumi and the Manga Madman! (Beta) (200X-01-23)(Altron)(D3 Publisher)[GBA] 0.56, InuYasha - Naraku no Wana! Mayoi no Mori no Shoutaijou 0.59, Shaun Palmer's Pro Snowboarder 0.59.

| measure | GAX | ± | MP2000 median | Strawberry Shortcake - Sweet Dreams |
| --- | --- | --- | --- | --- |
| all notes on a looping sample | 73% | 0.23 | 52% | 41% |
| drum samples: notes on a looping sample | 0% | 0.00 | 0% | 0% |
| drum samples: sample length (log2 ms) | 163 ms | 1.62 | 175 ms | 104 ms |
| melodic samples: notes on a looping sample | 90% | 0.20 | 73% | 58% |
| melodic samples: sample length (log2 ms) | 250 ms | 0.71 | 652 ms | 695 ms |
| melodic: loop length (log2 ms) | 122 ms | 1.08 | 216 ms | 122 ms |
| melodic: loop start (of sample) | 41% | 0.22 | 60% | 78% |
| melodic: loops under 50 ms | 18% | 0.19 | 0% | 0% |

### PCM ADSR

Closest: Droopy's Tennis Open 0.43, Yu-Gi-Oh! - The Sacred Cards [Yu-Gi-Oh! Duel Monsters 7 - Kettou Toshi Densetsu] 0.44, Get! Boku no Mushi Tsukamaete 0.44, Get Ride! Amdriver - Senkou no Hero Tanjou! 0.44, Hamepane Tokyo Mew Mew 0.45, Dancing Sword - Senkou 0.45, Zone of the Enders - The Fist of Mars [Z.O.E 2173 - Testament] 0.46, Inspector Gadget Racing 0.46, Fire Emblem - The Sacred Stones [Fire Emblem - Seima no Kouseki] 0.48, Fruits Mura no Doubutsu-tachi 0.49.

| measure | GAX | ± | MP2000 median | Strawberry Shortcake - Sweet Dreams |
| --- | --- | --- | --- | --- |
| drum samples: attack (frames) | 5.72 | 41.79 | 0.00 | 0.00 |
| drum samples: decay (frames) | 1.06 | 4.28 | 0.00 | 0.00 |
| drum samples: envelope type | flat 84%, decay-sustain 15% | 0.18 | – | flat 100% |
| drum samples: note length (log2 frames) | 11 | 1.36 | 7 | 6 |
| drum samples: release (frames) | 32.29 | 329.23 | 0.00 | 0.00 |
| drum samples: sustain (of peak) | 93% | 0.17 | 100% | 100% |
| melodic samples: attack (frames) | 1.30 | 1.85 | 0.00 | 0.14 |
| melodic samples: decay (frames) | 2.72 | 4.12 | 0.00 | 1.00 |
| melodic samples: envelope type | flat 60%, decay-sustain 32%, perc 8% | 0.19 | – | decay-sustain 57%, flat 43% |
| melodic samples: note length (log2 frames) | 15 | 0.52 | 16 | 16 |
| melodic samples: release (frames) | 7.23 | 4.56 | 3.90 | 3.58 |
| melodic samples: sustain (of peak) | 74% | 0.17 | 100% | 88% |

### PCM channel use

Closest: Mega Man Zero 2 [Rockman Zero 2] 0.15, Flushed Away 0.19, Yu-Gi-Oh! - Reshef of Destruction [Yu-Gi-Oh! Duel Monsters 8 - Hametsu no Daijashin] 0.20, Open Season 0.21, King of Fighters EX2, The - Howling Blood 0.22, ESPN Winter X-Games Snowboarding 2002 [ESPN Winter X-Games Snowboarding 2] 0.24, Pocky & Rocky with Betty [Kiki KaiKai Advance] 0.26, Wagamama Fairy Mirumo de Pon! - Taisen Mahou-dama 0.31, Dr. Seuss' The Cat in the Hat [The Cat in the Hat] 0.31, Shin Megami Tensei 0.32.

| measure | GAX | ± | MP2000 median | Strawberry Shortcake - Sweet Dreams |
| --- | --- | --- | --- | --- |
| PCM notes that are drums | 18% | 0.17 | 22% | 25% |
| PCM voices sounding at once | 4.91 | 1.13 | 4.87 | 5.94 |
| drum samples: notes per second (log2 1+n) | 2.6 | 0.84 | 4.1 | 4.6 |
| melodic samples: notes per second (log2 1+n) | 10.2 | 0.66 | 11.3 | 12.7 |
| time with 2+ PCM voices | 98% | 0.06 | 98% | 100% |
| time with 3+ PCM voices | 94% | 0.12 | 91% | 100% |
| time with any PCM | 100% | 0.03 | 100% | 100% |

### PCM loudness

Closest: Boxing Fever 0.74, Golden Sun - The Lost Age [Ougon no Taiyou - Ushinawareshi Jidai] 0.84, ATV - Quad Power Racing 0.90, Koukou Juken Advance Series - Eijukugo-hen 650 Phrases Shuuroku 0.95, Kou Dai Yao Guai Zhi Hong Lan Dui(Bootleg)(200x)(Syntax)[GBA] 0.97, Fruits Mura no Doubutsu-tachi 0.98, Top Gear GT Championship [Zen-Nippon GT Senshuken] [GT Championship] 1.00, Koukou Juken Advance Series - Eigo Koubun-hen 26 Units Shuuroku 1.05, Bakuten Shoot Beyblade 2002 - Gekisen! Team Battle!! Seiryuu no Shou Takao-hen 1.06, Sangokushi Koumeiden 1.09.

| measure | GAX | ± | MP2000 median | Strawberry Shortcake - Sweet Dreams |
| --- | --- | --- | --- | --- |
| PCM loudness range (dB) | 10.9 | 3.38 | 7.3 | 6.3 |
| PCM output overall (dBFS) | -20.4 | 2.63 | -27.8 | -28.4 |
| PCM output while playing (dBFS) | -20.4 | 2.63 | -27.8 | -28.4 |
| PCM peak (dBFS) | -7.7 | 0.71 | -12.2 | -11.5 |

### PCM sample rate

Closest: Jajamaru Jr. Denshouki - Jalecolle mo Arisourou 0.34, Moero!! Jaleco Collection 0.34, Get! Boku no Mushi Tsukamaete 0.34, Konchuu Monster - Battle Master 0.36, Little Mermaid, The - Magic in Two Kingdoms 0.37, Koinu to Issho 2 - Aijou Monogatari 0.38, Konchuu Monster - Battle Stadium 0.39, Twin Series 3 - Konchuu Monster - Ouja Ketteisen + Super Chinese Labyrinth 0.39, Taiketsu! Ultra Hero 0.39, Twin Series 4 - Ham Ham Monster EX - Hamster Monogatari RPG + Fantasy Puzzle Hamster Monogatari - Mahou no Meikyuu 1.2.3 0.41.

| measure | GAX | ± | MP2000 median | Strawberry Shortcake - Sweet Dreams |
| --- | --- | --- | --- | --- |
| all notes: sample rate (octaves) | 19.2 kHz | 0.41 | 15.8 kHz | 26.5 kHz |
| all notes: spread of sample rates (IQR, octaves) | 0.92 | 0.50 | 0.00 | 0.58 |
| distinct recordings at 16 kHz or more | 64% | 0.26 | 40% | 89% |
| distinct recordings: median sample rate (octaves) | 18.3 kHz | 0.43 | 15.8 kHz | 21.0 kHz |
| drum samples: playback rate (octaves) | 18.0 kHz | 0.55 | 15.8 kHz | 21.0 kHz |
| drum samples: sample rate (octaves) | 18.1 kHz | 0.55 | 16.0 kHz | 21.0 kHz |
| drum samples: spread of sample rates (IQR, octaves) | 0.20 | 0.36 | 0.00 | 0.00 |
| melodic samples: playback rate (octaves) | 18.8 kHz | 0.54 | 16.2 kHz | 26.5 kHz |
| melodic samples: sample rate (octaves) | 19.0 kHz | 0.52 | 14.9 kHz | 31.5 kHz |
| melodic samples: spread of sample rates (IQR, octaves) | 0.95 | 0.51 | 0.00 | 1.17 |

## GAX: how the PCM channels are used

The engine mixes every song channel into a RAM buffer that DMA streams to FIFO A; one record per song channel in its work RAM holds the read position, the instrument, the pitch, the envelope level and the channel volume; PCM ADSR is read from envelope level × channel volume frame by frame, and a note starts where the record's tick counter falls back (in GAX 1.99, where its note countdown restarts). Game averages: 4.91 PCM voices sounding at once (95th percentile 6.0, most 6.0); 6.1 song channels used per song; PCM sounding 100% of the time, two or more voices 98%, three or more 94%.

| notes on | notes/s | drum notes | notes on looping samples | sample rate | playback rate | time busy |
| --- | --- | --- | --- | --- | --- | --- |
| melodic samples | 11.2 | 0% | 90% | 20.2 kHz | 20.0 kHz | 426% |
| drum samples | 3.2 | 100% | 0% | 19.4 kHz | 19.2 kHz | 68% |
| all notes | 14.2 | 18% | 73% | 20.0 kHz | 19.7 kHz | 489% |


## Shared PCM recordings

Across the GAX games, **2392** distinct recordings were heard. **409** of them occur in two or more games (the most widely used one in 25 games). Identical sample data, or the same length within 0.5% with matching envelope and spectrum, counts as the same recording.

| GAX game | recordings heard | shared with other GAX games | share |
| --- | --- | --- | --- |
| Action Man - Robot Atak | 14 | 5 | 36% |
| Adventures of Jimmy Neutron Boy Genius, The - Attack of the Twonkies | 17 | 8 | 47% |
| American Dragon - Jake Long - Rise of the Huntsclan | 27 | 23 | 85% |
| American Tail, An - Fievel's Gold Rush | 21 | 2 | 10% |
| Ant Bully, The | 23 | 22 | 96% |
| Barbie and the Magic of Pegasus | 14 | 12 | 86% |
| Barbie in the 12 Dancing Princesses | 15 | 13 | 87% |
| Batman Begins | 20 | 9 | 45% |
| Bibi Blocksberg - Der Magische Hexenkreis | 36 | 28 | 78% |
| Bibi und Tina - Ferien auf dem Martinshof | 17 | 13 | 76% |
| Brother Bear | 25 | 18 | 72% |
| Bruce Lee - Return of the Legend | 43 | 10 | 23% |
| CT Special Forces | 18 | 3 | 17% |
| CT Special Forces 2 - Back in the Trenches | 20 | 7 | 35% |
| Cabbage Patch Kids - The Patch Puppy Rescue | 14 | 13 | 93% |
| Caesars Palace Advance - Millennium Gold Edition | 8 | 3 | 38% |
| Camp Lazlo - Leaky Lake Games | 17 | 5 | 29% |
| Cars - Mater-National Championship | 34 | 0 | 0% |
| Catwoman | 22 | 14 | 64% |
| Chicken Little | 13 | 6 | 46% |
| Codename - Kids Next Door - Operation S.O.D.A. | 28 | 13 | 46% |
| Comix Zone | 12 | 3 | 25% |
| Corvette | 11 | 6 | 55% |
| Crash Bandicoot - The Huge Adventure [Crash Bandicoot XS] [Crash Bandicoot Advance] | 51 | 12 | 24% |
| Crash Bandicoot 2 - N-Tranced [Crash Bandicoot Advance 2 - Guruguru Saimin Dai Panic!] | 40 | 19 | 48% |
| Crash Bandicoot Purple - Ripto's Rampage [Crash Bandicoot Fusion] | 33 | 24 | 73% |
| Crash Nitro Kart [Crash Bandicoot Bakusou! Nitro Kart] | 35 | 8 | 23% |
| Dark Arena | 6 | 5 | 83% |
| Dexter's Laboratory - Deesaster Strikes! | 10 | 8 | 80% |
| Disney's Extreme Skate Adventure | 35 | 2 | 6% |
| Downforce | 26 | 4 | 15% |
| Dr. Seuss' The Cat in the Hat [NewKidCo, 2005] | 16 | 1 | 6% |
| Drake & Josh | 18 | 12 | 67% |
| Earthworm Jim | 43 | 0 | 0% |
| Ed, Edd n Eddy - The Mis-Edventures | 15 | 4 | 27% |
| Enchanted - Once Upon Andalasia | 21 | 17 | 81% |
| European Super League | 14 | 1 | 7% |
| F-14 Tomcat | 11 | 9 | 82% |
| FILA Decathlon | 21 | 8 | 38% |
| Finding Nemo | 30 | 11 | 37% |
| Ford Racing 3 | 26 | 14 | 54% |
| Fortress | 22 | 3 | 14% |
| Foster's Home for Imaginary Friends | 31 | 23 | 74% |
| Frogger Advance - The Great Quest | 68 | 2 | 3% |
| Happy Feet | 35 | 20 | 57% |
| Harry Potter and the Goblet of Fire | 104 | 0 | 0% |
| Herbie - Fully Loaded | 21 | 10 | 48% |
| Home on the Range | 14 | 5 | 36% |
| Ice Age | 16 | 14 | 88% |
| Iridion 3D | 24 | 4 | 17% |
| Iridion II | 20 | 2 | 10% |
| Jackie Chan Adventures - Legend of the Dark Hand | 14 | 4 | 29% |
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
| M&M's - Blast! | 24 | 0 | 0% |
| Madagascar | 24 | 17 | 71% |
| Madagascar - Operation Penguin | 29 | 24 | 83% |
| Maya the Bee - Sweet Gold | 27 | 7 | 26% |
| Maya the Bee - The Great Adventure | 69 | 14 | 20% |
| Mighty Beanz - Pocket Puzzles | 22 | 7 | 32% |
| Mike Tyson Boxing | 10 | 6 | 60% |
| Monster House | 25 | 7 | 28% |
| Monster Truck Madness | 10 | 5 | 50% |
| Mortal Kombat Advance | 12 | 1 | 8% |
| My Animal Centre in Africa | 14 | 0 | 0% |
| NBA Jam 2002 | 6 | 2 | 33% |
| Next Generation Tennis | 25 | 12 | 48% |
| Over the Hedge | 39 | 25 | 64% |
| Over the Hedge - Hammy Goes Nuts | 18 | 15 | 83% |
| Pinky and the Brain - The Master Plan | 84 | 0 | 0% |
| Planet of the Apes | 12 | 12 | 100% |
| Polar Express, The | 13 | 8 | 62% |
| Power Rangers - Time Force | 33 | 20 | 61% |
| Powerpuff Girls, The - Him and Seek | 8 | 8 | 100% |
| Powerpuff Girls, The - Mojo Jojo A-Go-Go | 24 | 16 | 67% |
| Rayman Raving Rabbids [Rayman contre les Lapins Crétins] | 62 | 0 | 0% |
| Salt Lake 2002 | 7 | 4 | 57% |
| Santa Claus Junior | 35 | 9 | 26% |
| Scooby-Doo! - Mystery Mayhem | 21 | 3 | 14% |
| Scooby-Doo! - Unmasked | 34 | 11 | 32% |
| Shark Tale | 28 | 16 | 57% |
| Shrek 2 | 45 | 16 | 36% |
| Shrek 2 - Beg for Mercy | 14 | 6 | 43% |
| Shrek the Third | 16 | 2 | 12% |
| Sigma Star Saga | 26 | 13 | 50% |
| Sims 2, The - Pets | 44 | 26 | 59% |
| Spider-Man - Mysterio's Menace | 42 | 7 | 17% |
| Spider-Man 3 | 32 | 11 | 34% |
| SpongeBob SquarePants - Battle for Bikini Bottom | 34 | 28 | 82% |
| SpongeBob SquarePants - Creature from the Krusty Krab | 24 | 0 | 0% |
| SpongeBob SquarePants - Lights, Camera, Pants | 41 | 31 | 76% |
| SpongeBob SquarePants - Revenge of The Flying Dutchman | 52 | 20 | 38% |
| SpongeBob SquarePants Movie, The | 37 | 26 | 70% |
| Spyro Orange - The Cortex Conspiracy [Spyro Fusion] | 33 | 25 | 76% |
| Tak - The Great Juju Challenge | 30 | 17 | 57% |
| Tang Tang | 12 | 9 | 75% |
| Teen Titans | 22 | 19 | 86% |
| Teen Titans 2 | 22 | 18 | 82% |
| That's So Raven | 23 | 14 | 61% |
| That's So Raven 2 - Supernatural Style | 30 | 28 | 93% |
| The Suite Life of Zack & Cody - Tipton Caper | 20 | 2 | 10% |
| Tony Hawk's American Sk8land | 38 | 8 | 21% |
| Tony Hawk's Pro Skater 2 | 100 | 13 | 13% |
| Tony Hawk's Pro Skater 3 | 48 | 11 | 23% |
| Tony Hawk's Pro Skater 4 | 7 | 7 | 100% |
| Tony Hawk's Underground | 19 | 3 | 16% |
| Top Gear Rally | 15 | 1 | 7% |
| Treasure Planet | 40 | 7 | 18% |
| Trick Star | 17 | 2 | 12% |
| Ultimate Spider-Man | 48 | 28 | 58% |
| Unfabulous | 48 | 24 | 50% |
| Wilden Fussball-Kerle, Die - Entscheidung im Teufelstopf | 19 | 13 | 68% |
| Wilden Fussball-Kerle, Die - Gefahr im Wilde Kerle Land | 30 | 13 | 43% |
| X-Men - The Official Game | 32 | 22 | 69% |
| X-Men 2 - Wolverine's Revenge | 23 | 5 | 22% |
| everGirl | 27 | 23 | 85% |

Most shared pairs: Crash Bandicoot Purple - Ripto's Rampage [Crash Bandicoot Fusion] + Spyro Orange - The Cortex Conspiracy [Spyro Fusion] (23); That's So Raven 2 - Supernatural Style + everGirl (20); SpongeBob SquarePants - Battle for Bikini Bottom + SpongeBob SquarePants - Lights, Camera, Pants (19); SpongeBob SquarePants - Lights, Camera, Pants + SpongeBob SquarePants Movie, The (19); SpongeBob SquarePants - Battle for Bikini Bottom + SpongeBob SquarePants Movie, The (18); Teen Titans + Teen Titans 2 (16); Bibi Blocksberg - Der Magische Hexenkreis + That's So Raven 2 - Supernatural Style (15); Brother Bear + Lion King 1½, The (15); SpongeBob SquarePants - Battle for Bikini Bottom + SpongeBob SquarePants - Revenge of The Flying Dutchman (14); Madagascar + Madagascar - Operation Penguin (13); SpongeBob SquarePants - Revenge of The Flying Dutchman + SpongeBob SquarePants Movie, The (13); Bibi Blocksberg - Der Magische Hexenkreis + Bibi und Tina - Ferien auf dem Martinshof (12); Bibi Blocksberg - Der Magische Hexenkreis + Cabbage Patch Kids - The Patch Puppy Rescue (12); Justice League Heroes - The Flash + X-Men - The Official Game (12); Barbie and the Magic of Pegasus + Barbie in the 12 Dancing Princesses (11).

For an MP2000 game the same measure is the share of its recordings that also occur in other games by the same developer. MP2000 games with recordings identical to ones in GAX games: none.

## Method

* **Per song:** PSG notes start when a channel starts sounding, its level jumps up (re-trigger) or its pitch moves by ¾ semitone or more. ADSR is read from the per-frame envelope level of each note: attack = frames to 95% of the peak; sustain = the longest flat stretch after the peak; decay = frames from peak to that stretch; release = frames after it (MP2000 PCM: frames after the key-off flag). Role: noise = percussion; tone channels by median pitch (bass below E3, mid to G4, high above).
* **Wave channel:** the 32 (or 64) nibbles playing each frame, reduced to one period (a buffer holding the waveform twice counts once, an octave up), rotated so the fundamental starts at a rising zero, unit RMS, averaged over every frame it sounds.
* **Loudness:** PSG per channel from the hardware state (envelope level × NR50 master × PSG ratio, wave scaled by its waveform RMS) as dB of one full-scale square; PSG and PCM output levels in dBFS from the two separate renders (DirectSound only, PSG only), "while playing" = 100 ms blocks above −60 dBFS.
* **PCM samples:** MP2000 from each DirectSound channel's WaveData (loop flag, loop start, size, rate = freq/1024, i.e. the rate at key 60); GAX from the song-channel records in the engine's work RAM (found again in every song: the instrument pointer, the read position with 11 fraction bits, the pitch, the envelope level and the channel volume) and the instrument the record points to: its first sounding row names a slot (tuning, loop start and end, ping-pong flag) and a sample, read from the sample table of the song whose instrument table lists the instrument. GAX stores no sample rate, and games tune a sample either in its slot (tuning in 1/32 semitone) or in the instrument rows (most Vicarious Visions games leave every slot at 0), so a GAX sample's rate is the rate it is played at (the median over its notes), as for MP2000 samples whose header holds no usable rate. GAX 3 samples are unsigned 8-bit and are compared as signed data. Drum = not looping and no clear period (autocorrelation peak after the first zero crossing below 0.5). Sample rate = the sample's own rate; playback rate = what it actually played at.
* **Per game:** median over its songs. **GAX profile:** mean over the GAX games; spread = their standard deviation.
* **Distance:** per measure |game − GAX| ÷ max(a fixed "clearly different" step, the GAX spread), capped at 5. A measure GAX has and the game lacks (a PSG channel it never uses) counts 5. Category = RMS of its measures; overall = mean of the 7 categories. Steps: 0.1–0.15 for shares of time/notes, ¼ octave for rates, ½ octave for pitch, 1–2 frames for envelope times, 0.12 for sustain levels, 3 dB for levels.
* GAX mixes in software like MP2000 (a RAM buffer DMA'd to FIFO A), so its hardware handling is directly comparable.
* Nothing here contains ROM data, samples or audio; the scripts read GSF sets you supply.
