# GAX Sound Engine (Shin'en)

The driver catalog lists 139 GBA games on GAX. 134 of them are rendered on the mGBA core, and the other 5 share their music with rendered games. Looney Tunes Double Pack, which the catalog does not list as GAX, is rendered too:

| Source | Games |
|---|---|
| ripped from the ROMs here (`gaxrip.py`) | 82 |
| GAX 1.99 games ripped with `gaxrip_v1.py` | 4 |
| JoshW GSF sets only | 47 |
| Tony Hawk's Pro Skater 3: JoshW's library, re-ripped with `gaxrip.py` (`gaxrip.py AGB-AT3E-USA.gsflib out --gaxtapper ...`) | 1 |
| same soundtrack as a rendered game (below) | 5 |
| not covered | 0 |

Nothing is resampled, filtered or remixed: each song is run on the mGBA core (`tools/gsf2wav`) at 48 kHz and saved as FLAC. Three catalog rows are matched by both: That's So Raven is the same game ripped twice. The other two rows hold codes of two different games each, so the ROM rip and the JoshW set are different games. The Kim Possible row has AEYE (Revenge of Monkey Fist, on JoshW) and BKME (Kim Possible 2: Drakken's Demise, ripped here). The Cat in the Hat row has AQTE (on JoshW) and BCTE (ripped here; different song list).

## Ripping from ROMs: `gaxrip.py`

`gaxrip.py` is a Python port of Gaxtapper (loveemu, GPL-3.0; this file is GPL-3.0 too). It reads Gaxtapper's GSF driver blocks from a Gaxtapper source checkout instead of copying them. On top of the port it fixes the cases where a Gaxtapper-style rip is silent or wrong:

* **Driver placement.** Gaxtapper writes its driver over the game's entry point. Some games keep library routines there that the engine calls (Vicarious Visions' divide veneer at 0x0800024C), so those rips crash. The driver goes into padding at the end of the ROM instead.
* **The game's RAM image.** Most of these games copy code (the divide routine, GAX's IWRAM mixer) and data into IWRAM/EWRAM at start-up. A GSF driver never runs that code, so the engine jumps into empty RAM. `gaxrip.py` boots the real ROM on the mGBA core (`tools/gbarun`), dumps RAM after frames 0, 10 and 60, finds each block in the ROM, and adds a short ARM prelude that copies those blocks back before the driver starts.
* **GAX 2.1x.** Its init parameters have no flags field: the game sets `+0x08` = mixing rate and `+0x0E` = 4 FX voices. Gaxtapper's v2 driver writes the 2.2/2.3 layout, which leaves no FX voices and an invalid rate, so output is about 38 dB too quiet. This is why JoshW's THPS3 set was broken. The driver's Thumb code is patched for 2.1x and the song's own rate is passed. Checked against the real game: the DirectSound timer reload is now 0xFCE1 (21.0 kHz) instead of 0xFF41 (87.8 kHz).
* **GAX 2.0x** (2.01a–2.02C), which Gaxtapper does not identify. The entry points were first found by matching code shape against the 2.11 functions (table below); for Downforce they agree with the calls the game itself makes. `gaxrip.py` now finds them by itself: byte signatures derived from these twelve games, with wildcards over the literal-pool offsets. It finds all twelve at the same addresses, and every re-ripped song renders sample-identical. These engines use the 2.1x parameter layout.
* **GAX 2.x work area.** 0x3000 bytes instead of 0x2000. Songs with many channels at 21 kHz need about 0x2800, and with less the engine's init fails silently.
* **GAX 2.x: what the game itself passes to the engine.** A small symbolic tracker follows the game's Thumb code from the start of the function that calls `gax2_new`. It reads the shared FX/sample set (`+0x2C`), the FX voice count (`+0x0E`), and the work area and its size (`+0x00`, `+0x04`), even when the block sits at a fixed RAM address (Downforce), inside a bigger structure (Time Force at `+0x2C`, Frogger Advance at `+0x58`), or is written through computed registers. The rip then uses the game's FX set and voice count (2 in An American Tail and Time Force, 3 in FILA Decathlon and Frogger, 6 in Mike Tyson Boxing), and the game's work area, with at least 0x3000 bytes unless that would reach the IWRAM stacks. Snapshot blocks inside that work area are engine state the game copies in at run time, not start-up data, so they are never restored. In Mortal Kombat Advance restoring them corrupted the engine. Checked against each game's own playback of its intro: Next Generation Tennis chroma match 0.999 (0.915 before), Dark Arena 0.999 (0.993 before).
* **Gaxtapper-made `.gsflib` as input.** The installed driver is recognised and removed, and the header branch is restored, so a broken set can be re-ripped straight from its library. That is how Tony Hawk's Pro Skater 3 is done; the result matches the earlier hand repair sample for sample.
* **Full 32 MB ROMs** (Happy Feet, My Animal Centre in Africa) get the driver inside their own padding.

Checked against JoshW's That's So Raven set, a custom rip that runs the game's own code: waveform correlation 0.99 at zero offset. The ROM rips play about 2 dB louder because they use each song's authored volume, while that game applies its own music-volume setting on top.

Lengths: each song is rendered for 8 minutes and its loop measured, by RMS envelope and by log-spectrogram self-similarity for the songs the envelope could not settle. Songs get the intro plus two loops and a 10 s fade, or the intro plus one loop when that would pass 7 minutes. Jingles, which these rips repeat, get one pass and a 1 s fade, and one-shots end with the music. One song with no loop found (CT Special Forces World1) gets 5:00 plus the fade.

GAX 2.0x entry points:

| Game | gax2_new | gax2_init | gax_irq | gax_play |
|---|---|---|---|---|
| American Tail, An - Fievel's Gold Rush (USA) (En,Es) | 0x80010c4 | 0x8001400 | 0x8001a6c | 0x8001b8c |
| Caesars Palace Advance - Millennium Gold Edition (USA, Europe) | 0x80229ac | 0x8022ca4 | 0x8023260 | 0x8023350 |
| Dark Arena (USA, Europe) | 0x8015530 | 0x8015828 | 0x8015dfc | 0x8015eec |
| Dexter's Laboratory - Deesaster Strikes! (USA) (En,Fr,De,Es,It) (Rev 1) | 0x8018ca8 | 0x8018fa0 | 0x8019574 | 0x8019664 |
| Downforce (Europe) (En,Fr,De,Es,It) | 0x800e6ec | 0x800e9e4 | 0x800efb8 | 0x800f0a8 |
| FILA Decathlon (Europe) (En,Fr,De,Es,It,Sv) | 0x8030ff0 | 0x803132c | 0x8031998 | 0x8031ab8 |
| M&M's - Blast! (USA) | 0x801680c | 0x8016b04 | 0x80170d8 | 0x80171c8 |
| Mike Tyson Boxing (USA) (En,Fr,De,Es,It) | 0x801c8c4 | 0x801cc00 | 0x801d26c | 0x801d3ac |
| Planet of the Apes (USA) (En,Fr,De,Es,It,Nl) | 0x800ec24 | 0x800ef1c | 0x800f4f0 | 0x800f5e0 |
| Power Rangers - Time Force (USA, Europe) | 0x801e4dc | 0x801e7d4 | 0x801eda0 | 0x801ee90 |
| Powerpuff Girls, The - Mojo Jojo A-Go-Go (USA) (En,Fr,De,Es,It,Nl) | 0x8050808 | 0x8050b14 | 0x8051144 | 0x8051264 |
| Tang Tang (USA) | 0x8023c20 | 0x8023f18 | 0x80244d4 | 0x80245c4 |

## Ripped from ROMs

| ROM | GAX | Songs | Minutes |
|---|---|---|---|
| American Dragon - Jake Long - Rise of the Huntsclan (USA, Europe) | 3.05A | 28 | |
| Barbie and the Magic of Pegasus (USA) | 3.05A | 19 | |
| Salt Lake 2002 (USA) | 2.11 | 6 | |
| Tak - The Great Juju Challenge (USA, Europe) | 3.05A | 30 | |
| Action Man - Robot Atak (Europe) (En,Fr,De,Es,It) | 3.05 | 10 | 32.5 |
| Adventures of Jimmy Neutron Boy Genius, The - Attack of the Twonkies (USA, Europe) | 3.05 | 18 | 86.2 |
| American Tail, An - Fievel's Gold Rush (USA) (En,Es) | 2.02B | 12 | 51.6 |
| Ant Bully, The (USA) (En,Fr) | 3.05A | 15 | 46.8 |
| Baldur's Gate - Dark Alliance (USA) | 3.05 | 7 | 1.8 |
| Barbie in the 12 Dancing Princesses (USA) | 3.05A | 18 | 59.2 |
| Bibi Blocksberg - Der Magische Hexenkreis (Germany) | 3.05A | 12 | 46.7 |
| Bibi und Tina - Ferien auf dem Martinshof (Germany) (Rev 1) | 3.05A | 19 | 79.2 |
| CT Special Forces (USA) (En,Fr,De,Es,It,Nl) | 2.3B | 11 | 43.4 |
| CT Special Forces 2 - Back in the Trenches (USA) (En,Fr,De,Es,It,Nl) | 3.03A | 23 | 75.5 |
| Cabbage Patch Kids - The Patch Puppy Rescue (USA) | 3.05A-ND | 10 | 22.0 |
| Caesars Palace Advance - Millennium Gold Edition (USA, Europe) | v2.01a | 2 | 0.8 |
| Camp Lazlo - Leaky Lake Games (USA) | 3.05A | 25 | 55.6 |
| Cars - Mater-National Championship (USA) (En,Fr) | 3.05B | 10 | 30.7 |
| Cat in the Hat, The (USA) | 3.05 | 8 | 23.2 |
| Catwoman (USA, Europe) (En,Fr,De,Es,It,Nl) | 3.05 | 8 | 24.4 |
| Chicken Little (USA, Europe) (En,Fr,De,Es,It,Nl) | 3.05A | 26 | 82.1 |
| Dark Arena (USA, Europe) | v2.01b | 7 | 30.3 |
| Dexter's Laboratory - Deesaster Strikes! (USA) (En,Fr,De,Es,It) (Rev 1) | v2.01b | 11 | 33.5 |
| Downforce (Europe) (En,Fr,De,Es,It) | v2.01b | 9 | 44.8 |
| Drake & Josh (USA) (En,Fr) | 3.05A | 14 | 32.8 |
| Ed, Edd n Eddy - The Mis-Edventures (USA) (En,Fr) | 3.05A | 13 | 38.6 |
| Enchanted - Once Upon Andalasia (USA) (En,Fr) | 3.05A | 20 | 37.1 |
| FILA Decathlon (Europe) (En,Fr,De,Es,It,Sv) | 2.02 | 23 | 40.0 |
| Ford Racing 3 (USA) | 3.05 | 8 | 29.5 |
| Foster's Home for Imaginary Friends (USA) | 3.05A | 13 | 36.8 |
| Ghost Rider (USA, Europe) (En,Fr,De,Es,It,Nl) | 3.05A | 7 | 21.8 |
| Happy Feet (USA) (En,Fr) | 3.05B | 11 | 53.3 |
| Harry Potter - Quidditch World Cup (USA, Europe) (En,Fr,De,Es,It,Nl,Da) | 3.03A | 1 | 0.4 |
| Harry Potter and the Goblet of Fire (USA, Europe) (En,Fr,De,Es,It,Nl,Da) | 3.05A | 35 | 93.5 |
| Herbie - Fully Loaded (USA) | 3.05A | 7 | 30.8 |
| Justice League Heroes - The Flash (USA) | 3.05A | 25 | 73.6 |
| Kill Switch (USA) | 3.05 | 11 | 41.7 |
| Kim Possible 2 - Drakken's Demise (USA) (En,Fr) | 3.05 | 19 | 49.9 |
| Kim Possible 3 - Team Possible (USA) (En,Fr) | 3.05A | 23 | 67.7 |
| Kong - King of Atlantis (USA) | 3.05A | 5 | 17.3 |
| Lizzie McGuire 2 - Lizzie Diaries (USA) (En,Fr) | 3.05 | 6 | 26.6 |
| Looney Tunes Double Pack (USA) | 3.05A | 18 | 57.8 |
| M&M's - Blast! (USA) | v2.01b | 21 | 53.7 |
| Mighty Beanz - Pocket Puzzles (USA) | 3.05 | 8 | 38.8 |
| Mike Tyson Boxing (USA) (En,Fr,De,Es,It) | 2.02C | 3 | 9.5 |
| Monster House (USA) (En,Fr) | 3.05A | 19 | 59.7 |
| Monster Truck Madness (USA, Europe) | 3.03A | 6 | 8.5 |
| My Animal Centre in Africa (Europe) (En,Fr,De,Es,It) | 3.05A | 6 | 16.8 |
| NBA Jam 2002 (USA, Europe) | 2.11 | 2 | 5.7 |
| Next Generation Tennis (Europe) (En,Fr,De,Es,It,Pt) | 2.11 | 7 | 11.9 |
| Pinky and the Brain - The Master Plan (Europe) (En,Fr,De,Es,It) | 2.2 | 22 | 70.9 |
| Planet of the Apes (USA) (En,Fr,De,Es,It,Nl) | v2.01b | 5 | 16.2 |
| Polar Express, The (USA, Europe) (En,Fr,De,Es,It) | 3.05 | 25 | 25.7 |
| Power Rangers - Time Force (USA, Europe) | v2.01b | 13 | 36.5 |
| Powerpuff Girls, The - Him and Seek (USA) | 3.0 | 16 | 53.6 |
| Powerpuff Girls, The - Mojo Jojo A-Go-Go (USA) (En,Fr,De,Es,It,Nl) | 2.01C | 11 | 43.4 |
| Road Rash - Jailbreak (USA) | 3.03A | 1 | 0.3 |
| Scooby-Doo! - Mystery Mayhem (USA) (En,Fr) | 3.03A | 15 | 50.9 |
| Scooby-Doo! - Unmasked (USA) (En,Fr) | 3.05A | 22 | 61.3 |
| Sims 2, The - Pets (USA, Europe) | 3.05A | 38 | 137.6 |
| Tang Tang (USA) | v2.01a | 10 | 25.6 |
| Teen Titans (USA) (En,Fr) | 3.05A | 13 | 36.1 |
| Teen Titans 2 (USA) (En,Fr) | 3.05A | 13 | 55.9 |
| That's So Raven (USA) | 3.05 | 19 | 55.8 |
| That's So Raven 2 - Supernatural Style (USA) (En,Fr) | 3.05A | 12 | 30.8 |
| Tony Hawk's Pro Skater 3 (USA) | 2.11 | 14 | 53.0 |
| Tony Hawk's Underground (USA, Europe) | 3.03A | 7 | 25.0 |
| Top Gear Rally (USA) | 3.01 | 6 | 7.1 |
| Top Spin 2 (USA) (En,Fr,De,Es,It) | 3.05A | 4 | 8.2 |
| Trick Star (Europe) (En,Fr,De,Es,It) | 3.05 | 11 | 11.9 |
| Wilden Fussball-Kerle, Die - Entscheidung im Teufelstopf (Germany) | 3.05A | 14 | 39.0 |
| Wilden Fussball-Kerle, Die - Gefahr im Wilde Kerle Land (Germany) | 3.05B | 24 | 81.4 |
| X-Men - The Official Game (USA) | 3.05A | 27 | 68.7 |
| everGirl (USA) | 3.05A | 12 | 46.9 |

## From JoshW GSF sets

| Game | Set | Tracks | Minutes |
|---|---|---|---|
| Batman Begins | Batman Begins (2005-06-14)(Vicarious Visions)(Electronic Arts)[GBA][tagged] | 13 | 22.5 |
| Brother Bear | Brother Bear (2003-11-04)(Vicarious Visions)(THQ)[GBA][tagged] | 13 | 16.2 |
| Bruce Lee - Return of the Legend | Bruce Lee - Return of the Legend (2003-03-21)(Vicarious Visions)(Universal Interactive)[GBA][tagged] | 12 | 16.3 |
| Cat in the Hat, The | Dr. Seuss' The Cat in the Hat [The Cat in the Hat] (2003-11-05)(Digital Eclipse)(Vivendi Universal)[GBA] | 11 | 25.4 |
| Codename - Kids Next Door - Operation S.O.D.A. | Codename - Kids Next Door - Operation S.O.D.A. (2004-11-02)(Vicarious Visions)(Global Star)[GBA][tagged] | 10 | 10.1 |
| Comix Zone | Comix Zone (2002-09-11)(Sega Technical Institute, Virtuacraft)(Sega)[GBA] | 24 | 50.5 |
| Crash Bandicoot - The Huge Adventure | Crash Bandicoot - The Huge Adventure [Crash Bandicoot XS] [Crash Bandicoot Advance] (2002-02-25)(Vicarious Visions)(Universal)[GBA] | 19 | 28.2 |
| Crash Bandicoot 2 - N-Tranced | Crash Bandicoot 2 - N-Tranced [Crash Bandicoot Advance 2 - Guruguru Saimin Dai Panic!] (2003-01-07)(Vicarious Visions)(Universal)[GBA] | 19 | 25.4 |
| Crash Bandicoot Purple - Ripto's Rampage | Crash Bandicoot Purple - Ripto's Rampage [Crash Bandicoot Fusion] (2004-06-03)(Vicarious Visions)(Vivendi Universal)[GBA] | 21 | 30.2 |
| Crash Nitro Kart | Crash Nitro Kart [Crash Bandicoot Bakusou! Nitro Kart] (2003-11-11)(Vicarious Visions)(Universal)[GBA] | 25 | 32.6 |
| Earthworm Jim | Earthworm Jim (2001-06-10)(Shiny)(Game Titan)(Majesco)[GBA] | 11 | 24.6 |
| Extreme Skate Adventure | Disney's Extreme Skate Adventure (2003-09-03)(Vicarious Visions)(Activision)[GBA][tagged] | 15 | 23.4 |
| Finding Nemo | Finding Nemo (2003-05-10)(Vicarious Visions)(THQ)[GBA] | 14 | 22.4 |
| Ice Age | Ice Age (2002-03-18)(Artificial Mind and Movement)(Ubisoft)[GBA] | 18 | 25.0 |
| Iridion 3D | Iridion 3D (2001-05-29)(Shin'en)(Majesco)[GBA] | 22 | 36.6 |
| Iridion II | Iridion II (2003-05-29)(Shin'en)(Majesco)[GBA][tagged] | 282 | 267.6 |
| Jackie Chan Adventures - Legend of the Dark Hand | Jackie Chan Adventures - Legend of the Dark Hand (2001-11-06)(Torus)(Activision)[GBA] | 10 | 14.9 |
| Jazz Jackrabbit | Jazz Jackrabbit (2003-01-03)(Game Titan)(Jaleco)[GBA] | 9 | 16.8 |
| Jet Grind Radio | Jet Grind Radio [Jet Set Radio] (2003-06-26)(Vicarious Visions)(THQ)[GBA] | 8 | 11.8 |
| Kim Possible - Revenge of Monkey Fist | Kim Possible - Revenge of Monkey Fist [Kim Possible] (2002-11-13)(Digital Eclipse)(Disney Interactive)[GBA] | 20 | 30.9 |
| Lion King 1 1-2, The | Lion King 1½, The (2003-09-30)(Vicarious Visions)(Disney Interactive, THQ)[GBA][tagged] | 14 | 18.4 |
| Madagascar | Madagascar (2005-05-23)(Vicarious Visions)(Activision)[GBA][tagged] | 16 | 26.9 |
| Madagascar - Operation Penguin | Madagascar - Operation Penguin (2005-11-07)(Vicarious Visions)(Activision)[GBA] | 15 | 17.3 |
| Maya the Bee - Sweet Gold | Maya the Bee - Sweet Gold (2005-03-18)(Shin'en)(Midway)[GBA][tagged] | 19 | 28.9 |
| Maya the Bee - The Great Adventure | Maya the Bee - The Great Adventure (2002-03-27)(Shin'en)(Acclaim)[GBA] | 23 | 37.6 |
| Over the Hedge | Over the Hedge (2006-05-05)(Vicarious Visions)(Activision)[GBA] | 13 | 19.2 |
| Over the Hedge - Hammy Goes Nuts! | Over the Hedge - Hammy Goes Nuts (2006-10-10)(Vicarious Visions)(Activision)[GBA] | 10 | 15.0 |
| Rayman - Raving Rabbids | Rayman Raving Rabbids [Rayman contre les Lapins Crétins] (2006-11-14)(Visual Impact Productions)(Ubisoft)[GBA][tagged] | 94 | 61.8 |
| Santa Claus Jr. Advance | Santa Claus Junior (2002-11-01)(Neon)(JoWood)[GBA] | 22 | 21.6 |
| Shark Tale | Shark Tale (2004-09-27)(Vicarious Visions)(Activision)[GBA][tagged] | 15 | 18.4 |
| Shrek 2 | Shrek 2 (2004-04-28)(Vicarious Visions)(Activision)[GBA][tagged] | 17 | 26.0 |
| Shrek 2 - Beg for Mercy | Shrek 2 - Beg for Mercy (2004-10-27)(Vicarious Visions)(Activision)[GBA] | 14 | 16.2 |
| Shrek the Third | Shrek the Third (2007-05-15)(Vicarious Visions)(Activision)[GBA] | 11 | 17.1 |
| Sigma Star Saga | Sigma Star Saga (2005-08-16)(WayForward)(Namco)[GBA] | 46 | 61.9 |
| Spider-Man - Mysterio's Menace | Spider-Man - Mysterio's Menace (2001-09-19)(Vicarious Visions)(Activision)[GBA] | 22 | 25.6 |
| Spider-Man 3 | Spider-Man 3 (2007-05-04)(Vicarious Visions)(Activision)[GBA] | 16 | 23.6 |
| SpongeBob SquarePants - Battle for Bikini Bottom | SpongeBob SquarePants - Battle for Bikini Bottom (2003-10-31)(Vicarious Visions)(THQ)[GBA] | 14 | 22.9 |
| SpongeBob SquarePants - Creature from the Krusty Krab | SpongeBob SquarePants - Creature from the Krusty Krab (2006-10-16)(WayForward)(THQ)[GBA] | 26 | 30.1 |
| SpongeBob SquarePants - Lights, Camera, Pants! | SpongeBob SquarePants - Lights, Camera, Pants (2005-10-21)(WayForward)(THQ)[GBA] | 22 | 21.0 |
| SpongeBob SquarePants - Revenge of the Flying Dutchman | SpongeBob SquarePants - Revenge of The Flying Dutchman (2002-09-10)(Vicarious Visions)(THQ)[GBA] | 18 | 25.7 |
| SpongeBob SquarePants Movie, The | SpongeBob SquarePants Movie, The (2004-10-27)(WayForward)(THQ)[GBA] | 32 | 31.0 |
| Spy Kids Challenger | Spy Kids Challenger (2002-08-21)(Game Titan)(Disney)[GBA] | 1 | 2.3 |
| Spyro Orange - The Cortex Conspiracy | Spyro Orange - The Cortex Conspiracy [Spyro Fusion] (2004-06-03)(Vicarious Visions)(Vivendi Universal)[GBA][tagged] | 24 | 33.8 |
| That's So Raven | That's So Raven (2004-10-12)(Vicarious Visions)(Disney Interactive)[GBA] | 19 | 20.4 |
| Tony Hawk's American Sk8land | Tony Hawk's American Sk8land (2005-10-18)(Vicarious Visions)(Activision)[GBA][tagged] | 9 | 16.2 |
| Tony Hawk's Underground 2 | Tony Hawk's Underground 2 (2004-10-04)(Vicarious Visions)(Activision)[GBA] | 6 | 10.8 |
| Treasure Planet | Treasure Planet (2002-10-31)(Bizzare Creations)(Disney Interactive, Ubisoft)[GBA] | 14 | 32.4 |
| Ultimate Spider-Man | Ultimate Spider-Man (2005-09-22)(Vicarious Visions)(Activision)[GBA] | 22 | 30.3 |
| X2 - Wolverine's Revenge | X-Men 2 - Wolverine's Revenge (2003-04-15)(Vicarious Visions)(Activision)[GBA][tagged] | 20 | 28.0 |
| F1 2002 | F1 2002 (2003-01)(Magic Pockets SAS)(Electronic Arts)[GBA] | 1 (rendered earlier) | |

## GAX 1.99: `gaxrip_v1.py`

GAX 1.99d (Fortress, European Super League, Tony Hawk's Pro Skater 2) and 1.99f (F-14 Tomcat) predate the engine API that Gaxtapper's driver calls, and no existing ripper drives them. GaXM (byvar) reads every GAX version but converts to XM, which is not a hardware render. `gaxrip_v1.py` rips the way JoshW's Iridion 3D and Earthworm Jim sets do: the game itself runs and is made to play the chosen song.

* **Songs** are GAX 2.x-style music entries. The 1.99d song header has no volume field, so its pointers start at `+0x08`; the layout comes from GaXM's BinarySerializer.Audio.GBA. 1.99f already has the 2.x layout.
* **Redirection.** Every word in the ROM that holds a song entry's address (song tables, literal pools) is pointed at one proxy slot in the padding. Each minigsf writes its own song's entry into that slot, so whatever song the game starts first is that song. An entry is only absolute handler pointers, so a copy works anywhere.
* **Music start.** The game boots with no input. The first sample where the renders of two different songs differ is the music start, written as `skip`. It is 0.39 s for F-14, 5.88 s for THPS2 and 8.86 s for Fortress; for European Super League (one song) it is the first sound.
* **Lengths.** Fortress, F-14 and European Super League are measured as for the other games. THPS2's tracks never loop within 15 minutes; the only repeat is the game's 326.8 s attract cycle, which starts 33.75 s after the music. So THPS2 tracks get a fixed 3:00 from the music start plus a 10 s fade. Game sound effects from the attract demo could be mixed in after the first 34 s; this was not ruled out.

## Same soundtrack as a rendered game

Per the requester, these five carry the same music as a game rendered here, so they are not ripped separately:

* Golden Nugget Casino: Caesars Palace Advance - Millennium Gold Edition
* Super Hornet FA 18F: F-14 Tomcat
* Crash Bandicoot Advance (Japan, ACUJ): Crash Bandicoot - The Huge Adventure
* Crash Bandicoot Advance - Wakuwaku Tomodachi Daisakusen! (Japan): Crash Bandicoot Purple - Ripto's Rampage
* Spyro Advance - Wakuwaku Tomodachi Daisakusen! (Japan): Spyro Orange - The Cortex Conspiracy

## GAX to XM: `gax2xm.py`

`gax2xm.py <GSF set folder> <out folder> [--donors <GSF set folder>...]` writes every song of a set as a FastTracker II module. It reads the song data itself, not a recording, and covers GAX 1.99, 2.x and 3.x. The struct layouts come from byvar's BinarySerializer.Audio.GBA (MIT), the library behind GaXM; what each effect does was then checked against the engine's own channel records, frame by frame (`gaxsim.py`).

**What stays as the game has it:** order of positions, rows, channels, restart position, and for every instrument that holds one sample at one pitch and volume the 8-bit sample, its loop and its volume envelope.

**What is folded into samples:** an instrument whose own macro switches samples, moves pitch, changes volume or walks its loop window through the sample (Iridion II does this a lot) has no XM counterpart. It is played tick by tick at the song's mixing rate into a 16-bit sample, one per note it is used on.

**How the engine behaves**, where it differs from FastTracker II:

* One tick is one GBA frame (59.7275 Hz). XM tempo 149 gives 59.6, so modules run 0.2 % slow. The default speed is 6.
* Pitch slides count in 1/32 semitone, volume slides in 1/255, and both also run on the first tick of a row.
* A sample at pitch p (1/32 semitone) is read at 440 * 2^((p/32 - 1)/12) samples a second.
* A note without an instrument number is legato: only the pitch jumps, sample position and envelope go on. In the XM it is a tone portamento at full speed, one tick late.
* A tone portamento (`3`) with an instrument number glides without restarting the note, but after a note-off the note starts again and glides from the old pitch.
* Volume set by `C` lasts until the next note with an instrument.
* A note-off cuts the sound at once when the envelope has no sustain point.
* `D` ends a pattern, and the bytes after it are leftovers, not music.
* GAX 1.99 and 2.x songs can have an echo in the mixer: the first n channels, a delay in ms and a strength in sixteenths. The XM gets extra channels that repeat those notes later and quieter.
* The first GAX 3 builds (Tony Hawk's Pro Skater 4, Powerpuff Girls: Him and Seek) still use GAX 2's instrument records.
* A sample whose start lies at or past its loop end jumps straight into the loop.

**Channels.** Channels in which a song never plays a note are left out. Speed changes go into free effect columns; only where a row has none does the module get a channel of its own for them, without sound. A channel may also be added to keep the number even, as FastTracker II wants.

**Optimised GSF sets** (`gaxmend.py`): in most sets found online every ROM byte the emulator did not read while playing is zero, 83 to 99 % of the library. The rip itself sounds right, since the engine never touches those bytes, but a converter reads all of a sample. The engine steps over bytes on high notes, so single bytes inside samples are missing, and so is everything past the longest note. GAX 3 samples are unsigned, so a zero there is not silence but a full-scale spike. 42 of 48 sets had audible damage: 288 samples in 373 songs. The repair, in order:

1. The same recording in another set, if every byte known in both agrees (`--donors <set folder>...`). With all sets as donors this gave back 83 % of the bytes missing inside samples.
2. Gaps up to 24 bytes are interpolated from their neighbours, longer ones fade out.
3. The blank tail is cut off.

Two more things are blank in these sets. Envelope points later than the longest note are dropped. Pattern rows that the rip never played cannot be recovered: 28 songs, nearly all jingles or unused tunes, miss notes near the end of one or more channels, mostly for less than two seconds.

**Finding the songs** (`gaxsong.py`): a minigsf holds a pointer to its song, or a header of its own (the 1.99 rips), or only a song number. For the last kind the file is run, and the song is the one whose patterns the pointers in RAM walk through. Plain `.gsf` files with a whole ROM work too.

**Check** (`xmcheck.py`): the XM, played by libopenmpt, against the real engine. The first 12 to 14 seconds of 2,025 songs from 134 sets: median correlation of the mel spectrum 0.980 and of the pitch classes 0.996; 81 songs are below 0.9 on the first (98 before the optimised GSF sets were repaired). 43 of those are jingles shorter than 13 seconds. The longer ones looked at include songs whose rip restarts or changes volume partway, and songs where the engine's low mixing rate adds brightness that a clean player does not.

## General MIDI soundfonts and MIDIs: `gm/`

One soundfont per game that has no streamed music, holding every sample and every macro of the game under its General MIDI program, GS variation or drum key, and every song as a MIDI file written for that font. No fonts, MIDIs or samples are in this repository.

**What counts as a sample.** A plain recording longer than 3 seconds is a piece of music and stays out, unless its loop is ping-pong or it is ambience (rain, crowd, thunder). 81 recordings are longer than 3 seconds; 67 stay out.

**What each sound is** (2,970 used sounds, and some 375 more that no song plays): composers' instrument names where a game has them, nearest named sounds in freely distributed soundfonts, a classifier trained on those, the pitch range and part the sound has in the songs, and a look at every one. On 124 recordings whose identity is known from their names, 122 were right (98.4 %).

**Presets**
* Bank 0 has all 128 programs. A sound whose program is taken goes to a variation bank of the same program (`Strings 1 b2` = bank 2), not to a neighbouring instrument; only pairs such as Strings 1 and 2 share. Programs the game has nothing for are filled with its nearest sound and marked in the list.
* Root keys are set from the measured pitch, corrected by the tuning of the whole game, by the harmony of the songs, and an octave habit of General MIDI organs.
* Macros (arpeggios, walking loop windows, sample switches) are played out by the engine's rules for keys over the whole keyboard, so their rhythm is the same on every key, with loops of whole macro turns.
* Volume envelopes are fitted to the engine's own over the note lengths in the songs. Sounds without a decay or release of their own get those of the same program in common General MIDI fonts. Sines have vibrato: the game's own or 5.5 Hz, 18 cents.
* Drums are one sample per distinct hit, with envelope, volume moves and pitch bends baked in. Pitch variants of a tom, conga or hat take the low and high keys of its family. Songs whose drums cannot share keys get kits of their own.

**MIDIs**: the timing of the engine at 480 ticks a beat, notes, pitch slides as bends, volume moves as expression, echo as reverb send, loop points as markers and CC 111.

**Checks on the 127 fonts and 1,979 MIDIs built** (SSX 3 was then left out, because long recorded loops carry its songs):
* Files: no faults in any font; no hanging or stray note in any MIDI.
* Every instrument alone against the engine's rules (9,359): median likeness 0.948; 94 % within 2 dB of the right loudness, 99 % within 4 dB.
* Tuning (16,037 notes with a clear pitch): 97.3 % within 25 cents, median error 2 cents; no silent note.
* The first 24 seconds of every song against the game: median likeness 0.901. 62 songs are under 0.7. In 28 of them the long recordings are missing. In F-14 Tomcat and Tony Hawk's Pro Skater 2 the rip restarts the song about every 10 seconds; the music itself matches.
* Known differences: the opening drone of "GAX Jukebox 2" (Maya the Bee - The Great Adventure) sweeps its sample out of step with the game, and the unused "Abyss" of Finding Nemo is too loud.

**One soundfont of all games** (`gm/onefont.py`, picks in `gm/onefont.json`): for each of the 128 General MIDI programs and the drum keys 27-87 the best sample or macro of the 127 games, taken out of their finished soundfonts; 84 games end up in it (two drum hits come from SSX 3, whose own soundfont was left out).

* Choice: every sound was played at five keys and compared with 243 freely distributed General MIDI soundfonts, by its share among the 128 programs (is it nearer to this program than to any other?) and its closeness to the program. A sound that is the instrument itself goes before a stand-in unless the stand-in is clearly closer. 32 programs and 6 drum keys have no usable sound of their own in any game and use the nearest one (marked `*` in the sound list). Octaves, and for drums and unpitched programs semitones, were tried around the pitch the game uses.
* Loops: a loop that runs back and forth turns the wave round twice a pass, which beats on long notes; its forward half, cross-faded where the wave matches best, becomes the loop. Recordings that end by themselves get a loop where the program needs one, and short cymbals, triangle and surdo ring on.
* Envelopes: the game's own, unless General MIDI soundfonts behave differently (`gm/course.json`: how their notes rise, fall and are released, per program and key); then it moves to the edge of their range.
* Picks can also be played backwards (`reverse`), repeated as a pattern (`repeat`), given a faster decay (`fall`) or retuned (`tune`). The GAX font uses none of these; the KCE Osaka one (`port/kceo_sf/gm/onefont.json`) does.
* Loudness: each program and drum key has the A-weighted level it has in the reference soundfonts. Hats, whistles, guiros, cuicas, triangles, surdos and scratches cut each other off.
* `gm/tools/onecheck.py` plays all programs and keys: tuning, loudness, loop clicks. 98 % of the notes with a clear pitch are within 30 cents.

**Tools** (`gm/tools/`, work folder in `GM_WORK`): `make.py` builds, `solo.py` plays every instrument alone by the engine's rules and with the font, `compare.py` compares the first 24 seconds of every song with the game in an emulator, `fontcheck.py` checks the files, `pack.py` zips.

## Notes on single games

* Mortal Kombat Advance (GAX 2.01b): its work area is IWRAM from 0x03000000, where the RAM snapshot also caught engine state; that state is now left out (see above). `gaxrip.py` still test-renders the first song and rebuilds without the start-up image if it is silent, as a last resort. The songs are named only "03", "04" and so on inside the ROM.

## Files

* `gaxrip.py`: the ripper (above).
* `gax2xm.py`: songs to FastTracker II modules (above); `gaxsong.py` reads the song data, `gaxmend.py` repairs optimised sets, `gaxsim.py` models the player, `xmcheck.py` compares a module with the engine.
* `gm/`: General MIDI soundfonts and MIDIs (above).
* `gax_render.py`: renders GSF sets to tagged FLAC, flags near-silent tracks and packs zips under 100 MB.

