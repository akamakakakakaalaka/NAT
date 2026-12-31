# Three Nicktoons DS soundtracks on Natsume's GBA driver

*Nicktoons: Battle for Volcano Island* (34 tracks), *Nicktoons: Attack of the Toybots* (21) and *SpongeBob SquarePants featuring Nicktoons: Globs of Doom* (18),
all with DS music by Natsume, arranged for the sound driver of Natsume's GBA games. The songs run in Harukanaru Toki no Naka de's own copy of the driver.

Every track is modelled on one song of a Natsume GBA driver game. The DS track gives the tune, the chords, the form and the tempo. The model gives everything else:
its drum pattern hit for hit, its bass figure, its stabs, arpeggios and echo voices, its instruments, drum kit, noise scripts, envelopes, duties, panning and levels.

| file | what it does |
|---|---|
| `sdat.py`, `ds.py` | the DS sequences and sound banks as notes; tune, bass, chords and drums of every bar |
| `titles.py` | the three title screens are recordings: written down as notes from their stems, on the song's exact grid |
| `pool.py`, `music.py`, `survey.py` | the songs of the Natsume games as notes with the driver's settings, on bars, with chords and voice roles |
| `donor.py` | instruments, drum kits, noise scripts and wave shapes out of each game's image |
| `host.py` | host image: adds sounds and songs of any of the games; notes -> driver bytecode |
| `replay.py` | the games' own songs written back through `host.py` and compared with their rips on the sound registers |
| `arr.py` | the arranger: lays 4 bars of the model over 4 bars of the DS song, carries every voice from the model's chords to the DS chords, gives the tune to the model's lead voice |
| `songs.py` | which song each track is modelled on, with settings |
| `build.py` | builds the sets: `build.py config.json <out dir>` |
| `check.py`, `verify.py`, `listen.py` | the checks below |

No game data is in this directory. `config.json` points to your own rips (its fields are listed in `build.py`).
Track names are KHInsider's, matched to the 2SF files by length and use.

## Checks

- **The driver.** The songs used as models, written back through the host and compared with their own rips on the sound registers (65 of 72; four are too short to test, three were at hand as images only):
  59 agree in level, pitch, duty, noise, wave shape, sample, sample volume and rate throughout, within two frames. In five, one voice differs in 1-4 % of the frames. Ninja Storm #2 differs
  in one square's level from its tenth bar on; only its first eight bars are used here.
- **Notes.** Every note of the DS tune is in the arrangement. 98 % of the bars have a tune; the others are intros and breaks. Pitch classes against the DS song: 0.80 (cosine per beat).
  Semitone clashes: 1.4 % of the time (DS originals 9.7 %, models 3.9 %).
- **The model.** 74 % of all notes and hits are the model's own, in place, length and sound.
- **Hardware against plan.** `verify.py` plays every track past its loop: every sample address and rate is right, every loop closes. In seven tracks one voice is on pitch 93-97 % of the time, the rest is the model's echo.
- **Sound.** No clipping, no holes. Level against the model: -0.5 dB on average. Long-term spectrum against the model 0.99 (models of other tracks 0.97), pattern of attacks in the bar 0.78 (others 0.46).
- **Titles.** Harmony over time against the recordings: 0.47 / 0.57 / 0.67, against at most 0.36 / 0.41 / 0.37 when shifted by whole bars or transposed.

The comparison of sound leaves out the three tracks whose models were at hand as images only (Angelique, WWE Road to WrestleMania X8).

## Nicktoons: Battle for Volcano Island

| # | track | modelled on |
|---|---|---|
| 1 | Title Screen | Power Rangers: Ninja Storm #9 |
| 2 | Main Menu | Power Rangers: Dino Thunder #12 "Main Menu" |
| 3 | Minigame Menu | Medarot Navi #56 "NAVI SYSTEM" |
| 4 | Minigame | Hachiemon BGM #08 |
| 5 | Island Map | Medarot Navi #6 "CLUSTER -map-" |
| 6 | The Chosen Ones Arrive | Power Rangers S.P.D. #16 "Episode 0 Prologue" |
| 7 | Danger | Samurai Deeper Kyo #6 |
| 8 | The Wise Old Crab | Angelique #33 |
| 9 | Green Hill, Act 1 | Hachiemon BGM #06 |
| 10 | Green Hill, Act 2 (Creepy Cave) | Power Rangers Wild Force #8 "Ghost Town" |
| 11 | Tropical Jungle, Act 1 | Power Rangers Wild Force #14 "Jungle" |
| 12 | Tropical Jungle, Act 2 (Deep Jungle) | Power Rangers: Ninja Storm #5 "Forest (attract-demo stage)" |
| 13 | Jimmy Drops In | WWF Road to WrestleMania #11 "Congratulations" |
| 14 | Jimmy's Theme | Keitai Denjuu Telefang 2 #96 |
| 15 | Sandbar, Act 1 | Medarot Navi #27 "Let's swim" |
| 16 | Sandbar, Act 2 (Separated Ocean) | Medarot Navi #12 "Over Rough Waves" |
| 17 | Tucker's Theme | Power Rangers Wild Force #10 "Factory" |
| 18 | Riverbank, Act 1 | Power Rangers: Dino Thunder #2 "Downtown Reefside (Stage 1)" |
| 19 | Riverbank, Act 2 (Waterfall Caverns) | Power Rangers Wild Force #15 "Temple Ruins" |
| 20 | Vortex Volcano, Act 1 | Medarot Navi #51 "VOLCANIC ASH" |
| 21 | Vortex Volcano, Act 2 (Inside the Volcano) | Power Rangers: Dino Thunder #19 |
| 22 | Boss Battle | Keitai Denjuu Telefang 2 #7 "Battle! T-Fanger!" |
| 23 | Final Battle; Mawgu Battle | Medabots AX #10 "Fight one Shot" |
| 24 | Dramatic Cutscene | Power Rangers: Dino Thunder #21 |
| 25 | Normal Cutscene | Monsters, Inc. #13 |
| 26 | Creepy Cutscene | Monsters, Inc. #15 |
| 27 | Level Complete! | Keitai Denjuu Telefang 2 #13 "Phone number get!" |
| 28 | Level Results | Medarot Navi #31 "Clear Air" |
| 29 | Powerful SpongeBob | Hachiemon BGM #12 |
| 30 | Powerful Danny | Samurai Deeper Kyo #5 |
| 31 | Powerful Timmy | Medabots AX #17 "Glorious" |
| 32 | Credits | Power Rangers Wild Force #6 "Credits" |
| 33 | Game Over | Medarot Navi #20 "Everyday" |
| 34 | Jingle #01 | Medarot Navi #16 "WIN" |

## Nicktoons: Attack of the Toybots

| # | track | modelled on |
|---|---|---|
| 1 | Opening | Power Rangers: Ninja Storm #4 "City Street (Stage 1)" |
| 2 | Amity Park | Power Rangers Wild Force #7 "Turtle Cove" |
| 3 | Main Menu | Samurai Deeper Kyo #13 |
| 4 | Stage Select | Keitai Denjuu Telefang 2 #34 "D-Shot store" |
| 5 | Bikini Bottom | Hachiemon BGM #09 |
| 6 | Retroville | Power Rangers: Dino Thunder #6 |
| 7 | Fairy World | Medarot Navi #22 "DEPOT" |
| 8 | Pupununu Village | Medabots AX #14 "Who is TARZAN" |
| 9 | Riding Stage | Keitai Denjuu Telefang 2 #21 "Mountain" |
| 10 | Boss | Keitai Denjuu Telefang 2 #8 "Battle! Boss!" |
| 11 | Final Boss | Power Rangers S.P.D. #7 |
| 12 | Boss Defeated | Keitai Denjuu Telefang 2 #10 "Battle won!" |
| 13 | Cutscene 1 | Family Tennis Advance BGM #07 |
| 14 | Cutscene 2 | Medarot Navi #30 "Fashionable" |
| 15 | Cutscene 3 | Power Rangers Wild Force #9 "Turtle Cove Park" |
| 16 | Cutscene 4 | Keitai Denjuu Telefang 2 #18 "Field" |
| 17 | Cutscene 5 | Samurai Deeper Kyo #9 |
| 18 | Cutscene 6 | Medabots AX #13 "Axel Jump" |
| 19 | Riding Stage Completed | Keitai Denjuu Telefang 2 #72 |
| 20 | Credits | Keitai Denjuu Telefang 2 #4 "Credits" |
| 21 | Game Over | Medabots AX #20 "LOSER" |

## SpongeBob SquarePants featuring Nicktoons: Globs of Doom

| # | track | modelled on |
|---|---|---|
| 1 | Title Screen | Power Rangers: Ninja Storm #2 "Title Screen" |
| 2 | Main Menu | WWF Road to WrestleMania #4 "Superstar Select" |
| 3 | World Selection | WWE Road to WrestleMania X8 #10 |
| 4 | Cutscene 1 | WWE Road to WrestleMania X8 #5 "Select Superstar" |
| 5 | Cutscene 2 | Medabots AX #9 "Mystic Battle" |
| 6 | Cutscene 3 | Medarot Navi #45 "Hide Eyes" |
| 7 | Cutscene 4 | Monsters, Inc. #16 |
| 8 | Boss Cutscene | Medabots AX #18 "Bring it on Down" |
| 9 | Tutorial | Medarot Navi #44 "VICTIMS" |
| 10 | World 1 - Bikini Bottom | Power Rangers: Dino Thunder #18 |
| 11 | World 2 - Amity Park | Power Rangers: Dino Thunder #3 "City Block Storefronts (attract-demo stage)" |
| 12 | World 3 - Pupununu Village | Samurai Deeper Kyo #11 |
| 13 | World 4 - Retroville | Power Rangers: Ninja Storm #14 |
| 14 | World 5 - Planet Irk | Power Rangers Wild Force #17 "Org Fight" |
| 15 | Boss Battle | Power Rangers Wild Force #18 "Megazord Fight" |
| 16 | Final Boss - Globulous Maximus | Keitai Denjuu Telefang 2 #9 "Battle! Diabolos!" |
| 17 | Credits | WWF Road to WrestleMania #12 "End Credits" |
| 18 | Game Over! | Medabots AX #20 "LOSER" |
