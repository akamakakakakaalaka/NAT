# GAX Sound Engine (Shin'en) coverage

The catalog lists 139 GBA games on GAX. JoshW's GSF archive (all 1,087 GBA sets checked) has a hardware rip for 51 of them, XM conversions only for 9, and nothing for 79. Matching uses each catalog game's cartridge codes against the sets' gsflib names (`AGB-XXXX-...`), then names. JoshW trims its libs, so searching for GAX strings misses most of them.

Renders: every minigsf in each chosen set (the `[tagged]` set when JoshW has two) is run on the mGBA core with `tools/gsf2wav` at 48 kHz, using the set's own `length`/`fade` tags, and saved as FLAC with tags. Nothing is resampled, filtered or remixed. 1,170 tracks (24.5 h) from 50 games; F1 2002 (no length tags, looped with `looptime`) was done before.

Render and package: `python3 gax/gax_render.py <sets dir> <out dir>` (see the script).

## Hardware rips rendered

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
| F1 2002 | F1 2002 (2003-01)(Magic Pockets SAS)(Electronic Arts)[GBA] | rendered earlier | |

## Held back

* **Tony Hawk's Pro Skater 3** (GAX 2.11, Gaxtapper set): plays about 38 dB too quietly. Its DirectSound timer runs at about 87.8 kHz (reload 0xFF41) instead of a GAX mixing rate, and putting a real rate in the parameter block's mixing-rate field (offset 0x0C) either changes nothing or silences it. Gaxtapper's own README says GAX 2.x support is unstable (issue #25: GAX 2.1 extracts but is broken), so the rip itself is at fault.
* **Ed, Edd n Eddy - Jawbreakers!** was matched by name but is an MP2000 game, so it is not part of this.

## XM conversions only (no GSF, not rendered as GBA audio)

* Adventures of Jimmy Neutron Boy Genius, The - Attack of the Twonkies
* Cars - Mater-National Championship
* Downforce
* Drake & Josh
* Ed, Edd n Eddy - The Mis-Edventures
* Monster Truck Madness
* NBA Jam 2002
* Tony Hawk's Underground
* Top Gear Rally

## Not on JoshW (need a ROM dump to rip)

| Game | Codes |
|---|---|
| Action Man - Robot Atak | BACP |
| American Dragon - Jake Long - Rise of the Huntsclan | BAPE |
| American Tail, An - Fievel's Gold Rush | AFGE; AFGP |
| Ant Bully, The | BUYE; BUYP |
| Baldur's Gate - Dark Alliance | BGDE; BGDP |
| Barbie - The Princess and the Pauper | BAUE; BAUP |
| Barbie and the Magic of Pegasus | BE5E; BE5P |
| Barbie in the 12 Dancing Princesses | BB3E; BB3P |
| Bibi Blocksberg - Der Magische Hexenkreis | BBXD |
| Bibi und Tina - Ferien auf dem Martinshof | BUXD |
| Cabbage Patch Kids - The Patch Puppy Rescue | BCGE; BCGP |
| Caesars Palace Advance - Millennium Gold Edition | ACPE |
| Camp Lazlo - Leaky Lake Games | BLCE; BLCP |
| Catwoman | BCWE |
| Chicken Little | BCHE; BCHJ |
| Corvette | AVCE |
| Crash Bandicoot Advance | ACUJ |
| Crash Bandicoot Advance - Wakuwaku Tomodachi Daisakusen! | BKDJ |
| CT Special Forces | AC7E; AC7P |
| CT Special Forces 2 - Back in the Trenches | A9CE; A9CP |
| Dark Arena | ADAE |
| Dexter's Laboratory - Deesaster Strikes! | ADLE; ADLP |
| Enchanted - Once Upon Andalasia | BZRE |
| European Super League | AELP |
| everGirl | BEVE |
| F-14 Tomcat | AFTE |
| FILA Decathlon | AFLP |
| Ford Racing 3 | BF3E; BF3P |
| Fortress | AFOE |
| Foster's Home for Imaginary Friends | BFYE; BFYP |
| Frogger Advance - The Great Quest | AFQE; AFQP |
| Ghost Rider | BR8E |
| Golden Nugget Casino | BGGE |
| Happy Feet | BH3E; BH3P |
| Harry Potter - Quidditch World Cup | BHPE; BHPJ |
| Harry Potter and the Goblet of Fire | BH8E |
| Herbie - Fully Loaded | B8FE; B8FP |
| Home on the Range | BHME; BHMP |
| Justice League Heroes - The Flash | BJHE; BJHP |
| Kill Switch | BKHE; BKHP |
| Kim Possible 3 - Team Possible | BQPE |
| Kong - King of Atlantis | BK7E; BK7P |
| Lizzie McGuire 2 - Lizzie Diaries | BL2E |
| M&M's - Blast! | AMLE |
| Mighty Beanz - Pocket Puzzles | BMBE |
| Mike Tyson Boxing | AM6E; AM9P |
| Monster House | BQ7E; BQ7P; BQ7X |
| Mortal Kombat Advance | AM5E; AM5P |
| My Animal Centre in Africa | BFRP |
| Next Generation Tennis | ATXP |
| Pinky and the Brain - The Master Plan | APIP |
| Planet of the Apes | AYNE; AYNP |
| Polar Express, The | BPXE |
| Power Rangers - Time Force | APRD; APRE; APRF |
| Powerpuff Girls, The - Him and Seek | AP5E; AP5P |
| Powerpuff Girls, The - Mojo Jojo A-Go-Go | APTE; APTP |
| Road Rash - Jailbreak | A9RE; A9RP |
| Salt Lake 2002 | AS5E; AWGP |
| Scooby-Doo! - Mystery Mayhem | BMME; BMMP |
| Scooby-Doo! - Unmasked | B25E; B25X; B25Y |
| Sims 2, The - Pets | B4OE; B4OX |
| Spyro Advance - Wakuwaku Tomodachi Daisakusen! | BS8J |
| SSX 3 | BSXE |
| Suite Life of Zack & Cody, The - Tipton Caper | BZCE |
| Super Hornet FA 18F | BF8E |
| Tak - The Great Juju Challenge | BJWE; BJWX |
| Tang Tang | ATAE; ATAP |
| Teen Titans | BBLE |
| Teen Titans 2 | BZUE |
| That's So Raven 2 - Supernatural Style | BZSE |
| Tony Hawk's Downhill Jam | BXSE; BXSP |
| Tony Hawk's Pro Skater 2 | ATHD; ATHE; ATHF; ATHJ |
| Tony Hawk's Pro Skater 4 | AT6E |
| Top Spin 2 | B27E; B27P |
| Trick Star | B9SP |
| Unfabulous | BU4E |
| Wilden Fussball-Kerle, Die - Entscheidung im Teufelstopf | BWUD |
| Wilden Fussball-Kerle, Die - Gefahr im Wilde Kerle Land | BXWD |
| X-Men - The Official Game | B3XE; B3XP |

Crash Bandicoot Advance (ACUJ) is the Japanese release of The Huge Adventure, so its music is covered by that set.
