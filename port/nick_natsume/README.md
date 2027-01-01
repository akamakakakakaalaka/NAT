# Three Nicktoons DS soundtracks on Natsume's GBA driver

*Nicktoons: Battle for Volcano Island* (34 tracks), *Nicktoons: Attack of the Toybots* (21) and *SpongeBob SquarePants featuring Nicktoons: Globs of Doom* (18),
all with DS music by Natsume, arranged for the sound driver of Natsume's GBA games. The songs run in Harukanaru Toki no Naka de's own copy of the driver.

Every track is modelled on several songs of the Natsume GBA driver games, as many as the track needs (one to five). The DS track gives the tune, the chords, the form and the tempo. The models give
everything else, each in its own sections: the drum pattern hit for hit, the bass figure, stabs, arpeggios and echo voices, instruments, drum kit, noise scripts, envelopes, duties, panning and levels.

## How many songs, and which

`fit.py` compares every passage of a DS song (4 bars) with every 4-bar passage of every reference song, about 500 songs of 17 games: hits of the drums and the kind of their sounds, rhythm of the bass and of
the backing, chord progression in any key, notes a bar, voices at once, speed and sound of the lead, tempo and swing. A plan names a model passage for every passage of the track. What counts for a plan:

- how well its passages fit, and that a model goes on for as long as it can instead of being cut up
- that the form stays audible: where the DS song changes its backing the models have to change as well, where it repeats they have to repeat
- that models meet at the seams of the song, and that a tune keeps its sound
- a price for every further song and every further game

A further song is taken only where it brings more than its price, so the number follows from the track: a two-bar jingle needs one song, most tracks need two, stages and bosses with many sections three to five.
The best plans of every track were then really arranged, and the drums, bass, backing, chords, clashes and voices that came out, against the DS song, decided between them.
Where no model's bass rhythm comes near the DS song's own, the bass voice plays the DS bass line in the model's sound.
When models come from different games, the drums go to the kit of the game with the most bars, drum by drum to the nearest sound; a drum without a counterpart keeps its own.

| file | what it does |
|---|---|
| `sdat.py`, `ds.py` | the DS sequences and sound banks as notes; tune, bass, chords and drums of every bar |
| `titles.py` | the three title screens are recordings: written down as notes from their stems, on the song's exact grid |
| `pool.py`, `music.py`, `survey.py` | the songs of the Natsume games as notes with the driver's settings, on bars, with chords and voice roles |
| `donor.py` | instruments, drum kits, noise scripts and wave shapes out of each game's image |
| `host.py` | host image: adds sounds and songs of any of the games; notes -> driver bytecode |
| `replay.py` | the games' own songs written back through `host.py` and compared with their rips on the sound registers |
| `arr.py` | the arranger: lays 4 bars of the model over 4 bars of the DS song, carries every voice from the model's chords to the DS chords, gives the tune to the model's lead voice |
| `sound.py` | how instruments and drums sound: overtones, decay, kind of drum, and how alike two of them are |
| `fit.py` | how many songs each track needs as models, which ones, and where: `fit.py config.json -o plan.json -v` |
| `songs.py` | the songs each track is modelled on, passage by passage, with settings |
| `build.py` | builds the sets: `build.py config.json <out dir>` |
| `check.py`, `verify.py`, `listen.py` | the checks below |

No game data is in this directory. `config.json` points to your own rips (its fields are listed in `build.py`).
Track names are KHInsider's, matched to the 2SF files by length and use.

## Checks

- **The driver.** 114 of the songs used as models, written back through the host and compared with their own rips on the sound registers: 94 agree in level, pitch, duty, noise, wave shape, sample,
  sample volume and rate throughout, within two frames. In the others one voice differs for a part of the song. The six that differ most were looked at one by one: five differ only in bars that are not
  used here or after the song's own loop, in the sixth the comparison takes data inside a sample for its header, while the bytes that play are the same.
- **Notes.** Every note of the DS tune is in the arrangement. 98 % of the bars have a tune; the others are intros and breaks. Pitch classes against the DS song: 0.81 (cosine per beat).
  Semitone clashes: 1.3 % of the time (DS originals 9.7 %, models 3.7 %).
- **Close to the DS song.** Likeness of the rhythm, bar by bar, against the earlier version with one model song a track: drums 0.54 (0.37), bass 0.75 (0.52), backing 0.64 (0.49), notes a bar 0.70 (0.63).
- **The models.** 75 % of all notes and hits are the models' own, in place, length and sound.
- **Hardware against plan.** `verify.py` plays every track past its loop: every sample address and rate is right, every loop closes. One wave voice is on pitch 96.8 % of the time, all others 97 % or more.
- **Sound.** No clipping, no holes. Every stretch against the song it is modelled on: long-term spectrum 0.98 (models of other tracks 0.95), pattern of attacks in the bar 0.73 (others 0.46).
  Where one model song takes over from another the level may not jump more than the DS song's does: `listen.py --balance` measures it and sets the volume of the stretch (`v` in `songs.py`).
- **Titles.** Harmony over time against the recordings: 0.47 / 0.57 / 0.67, against at most 0.36 / 0.41 / 0.37 when shifted by whole bars or transposed.

## Nicktoons: Battle for Volcano Island

| # | track | songs | modelled on (bars of the track) |
|---|---|---|---|
| 1 | Title Screen | 2 | Keitai Denjuu Telefang 2 #39 "Gymnos" (1-20); Keitai Denjuu Telefang 2 #8 "Battle! Boss!" (21-24) |
| 2 | Main Menu | 2 | Keitai Denjuu Telefang 2 #18 "Field" (1-12, 17-20); Keitai Denjuu Telefang 2 #68 (13-16) |
| 3 | Minigame Menu | 3 | Medarot Navi #50 "Secret Base" (1-2); Medarot Navi #46 "Class Clown" (3-6); Medarot Navi #51 "VOLCANIC ASH" (7-10) |
| 4 | Minigame | 3 | Medabots AX #9 "Mystic Battle" (1-8); Medabots AX #15 "LimeLight" (9-12); Hachiemon BGM #09 (13-20) |
| 5 | Island Map | 2 | Power Rangers Wild Force #16 "Animarium" (1-8); Power Rangers Wild Force #6 "Credits" (9-12) |
| 6 | The Chosen Ones Arrive | 2 | Angelique #16 (1); Angelique #29 (2-18) |
| 7 | Danger | 2 | Buffy the Vampire Slayer: Wrath of the Darkhul King #3 "Menus & Story Dialogue" (1); Medarot Navi #57 "navi・commune" (2-9) |
| 8 | The Wise Old Crab | 2 | Angelique #4 (1-4, 9-10); Angelique #29 (5-8) |
| 9 | Green Hill, Act 1 | 3 | WWE Survivor Series #12 (1-4, 9-12, 25-28); WWE Road to WrestleMania X8 #21 (5-8, 13-24); Medarot Navi #11 "FOG ALERT" (29-32) |
| 10 | Green Hill, Act 2 (Creepy Cave) | 4 | WWF Road to WrestleMania #27 "If You Dare - Tazz" (1-4); WWE Survivor Series #12 (5-12); Keitai Denjuu Telefang 2 #73 (13-36); WWE Survivor Series #13 (37-40) |
| 11 | Tropical Jungle, Act 1 | 2 | Power Rangers Wild Force #7 "Turtle Cove" (1-6); Power Rangers Wild Force #12 "Turtle Cove Harbor" (7-34) |
| 12 | Tropical Jungle, Act 2 (Deep Jungle) | 2 | Keitai Denjuu Telefang 2 #14 "Item get!" (1-28); Keitai Denjuu Telefang 2 #18 "Field" (29-37) |
| 13 | Jimmy Drops In | 2 | Angelique #9 (1-8); Angelique #19 (9-16) |
| 14 | Jimmy's Theme | 2 | Samurai Deeper Kyo #6 (1-8); Keitai Denjuu Telefang 2 #7 "Battle! T-Fanger!" (9-16) |
| 15 | Sandbar, Act 1 | 2 | Family Tennis Advance #3 "Match Type Select" (1-8, 17-32); Family Tennis Advance BGM #09 (9-16) |
| 16 | Sandbar, Act 2 (Separated Ocean) | 4 | Power Rangers: Dino Thunder #9 (1-12); Keitai Denjuu Telefang 2 #39 "Gymnos" (13-28); Medarot Navi #34 "Slap Stick" (29-32, 37-44); Medarot Navi #61 "M・R・R" (33-36, 45-48) |
| 17 | Tucker's Theme | 2 | Keitai Denjuu Telefang 2 #59 (1-8); Keitai Denjuu Telefang 2 #6 "Battle! Denjuu!" (9-12) |
| 18 | Riverbank, Act 1 | 2 | Buffy the Vampire Slayer: Wrath of the Darkhul King #9 (1-24); WWF Road to WrestleMania #7 "Raw is War" (25-30) |
| 19 | Riverbank, Act 2 (Waterfall Caverns) | 5 | WWE Survivor Series #11 (1-8); Family Tennis Advance #9 "Match (Court)" (9-16); Harukanaru Toki no Naka de #7 (17-24); Family Tennis Advance BGM #03 (25-32); Family Tennis Advance BGM #08 (33-40) |
| 20 | Vortex Volcano, Act 1 | 2 | Medabots AX #20 "LOSER" (1-12); Keitai Denjuu Telefang 2 #33 "Laboratory" (13-28) |
| 21 | Vortex Volcano, Act 2 (Inside the Volcano) | 3 | WWE Survivor Series #32 (1-8); Harukanaru Toki no Naka de #7 (9-12); Keitai Denjuu Telefang 2 #28 "Holy Land Iasuka" (13-52) |
| 22 | Boss Battle | 2 | Keitai Denjuu Telefang 2 #96 (1-2); Keitai Denjuu Telefang 2 #7 "Battle! T-Fanger!" (3-42) |
| 23 | Final Battle; Mawgu Battle | 2 | WWF Road to WrestleMania #31 "Whiplash - Vince McMahon" (1-8); WWF Road to WrestleMania #16 "Medal - Kurt Angle" (9-22) |
| 24 | Dramatic Cutscene | 2 | WWE Survivor Series #11 (1-6); WWE Survivor Series #10 (7-8) |
| 25 | Normal Cutscene | 2 | Monsters, Inc. #15 (1-8); Family Tennis Advance BGM #07 (9-16) |
| 26 | Creepy Cutscene | 2 | Harukanaru Toki no Naka de #16 "Prologue - Cherry Blossom Grove" (1-2); Angelique #12 (3-18) |
| 27 | Level Complete! | 2 | Power Rangers: Ninja Storm #14 (1-2); Power Rangers S.P.D. #7 (3-4) |
| 28 | Level Results | 2 | Samurai Deeper Kyo #11 (1-2); Samurai Deeper Kyo #5 (3-8) |
| 29 | Powerful SpongeBob | 2 | Samurai Deeper Kyo #8 (1-6); Samurai Deeper Kyo #10 (7-8) |
| 30 | Powerful Danny | 2 | Power Rangers S.P.D. #2 "Red Ranger Stage Theme" (1-12); Power Rangers S.P.D. #3 "Blue Ranger Stage Theme" (13-14) |
| 31 | Powerful Timmy | 2 | WWE Road to WrestleMania X8 #3 "Mode Select Menu" (1-4); Hachiemon BGM #09 (5-12) |
| 32 | Credits | 2 | Power Rangers Wild Force #6 "Credits" (1-16, 21-28, 33-48); Power Rangers Wild Force #16 "Animarium" (17-20, 29-32) |
| 33 | Game Over | 2 | Medarot Navi #57 "navi・commune" (1-2); Medarot Navi #13 "Days of Typhoon" (3-14) |
| 34 | Jingle #01 | 1 | Buffy the Vampire Slayer: Wrath of the Darkhul King #2 "Title Screen" (1-2) |

## Nicktoons: Attack of the Toybots

| # | track | songs | modelled on (bars of the track) |
|---|---|---|---|
| 1 | Opening | 3 | Medarot Navi #22 "DEPOT" (1-4); Keitai Denjuu Telefang 2 #18 "Field" (5-24); Medarot Navi #14 "GALAXY COMBAT" (25) |
| 2 | Amity Park | 2 | Power Rangers Wild Force #16 "Animarium" (1-8); Power Rangers S.P.D. #4 "Green Ranger Stage Theme" (9-44) |
| 3 | Main Menu | 2 | Family Tennis Advance #2 "Title Screen" (1-16); Family Tennis Advance #9 "Match (Court)" (17-22) |
| 4 | Stage Select | 2 | Family Tennis Advance BGM #03 (1-14); Keitai Denjuu Telefang 2 #9 "Battle! Diabolos!" (15-26) |
| 5 | Bikini Bottom | 5 | WWE Survivor Series #18 (1-4, 37-40); Hachiemon BGM #06 (5-8); Power Rangers Wild Force #14 "Jungle" (9-20); Power Rangers Wild Force #15 "Temple Ruins" (21-28); Power Rangers Wild Force #16 "Animarium" (29-36) |
| 6 | Retroville | 3 | Family Tennis Advance BGM #06 (1-8); Keitai Denjuu Telefang 2 #7 "Battle! T-Fanger!" (9-20, 41-48); Keitai Denjuu Telefang 2 #18 "Field" (21-40, 49-52) |
| 7 | Fairy World | 2 | WWE Road to WrestleMania X8 #29 (1-8, 21-35); WWE Road to WrestleMania X8 #8 (9-20) |
| 8 | Pupununu Village | 3 | Power Rangers Wild Force #7 "Turtle Cove" (1-20); Power Rangers Wild Force #9 "Turtle Cove Park" (21-28); Keitai Denjuu Telefang 2 #59 (29-36) |
| 9 | Riding Stage | 2 | Keitai Denjuu Telefang 2 #7 "Battle! T-Fanger!" (1-8, 25-50); Family Tennis Advance BGM #06 (9-24) |
| 10 | Boss | 3 | Keitai Denjuu Telefang 2 #8 "Battle! Boss!" (1-18); Power Rangers: Dino Thunder #3 "City Block Storefronts (attract-demo stage)" (19-34); Keitai Denjuu Telefang 2 #18 "Field" (35-43) |
| 11 | Final Boss | 3 | Power Rangers S.P.D. #7 (1-16); Keitai Denjuu Telefang 2 #57 (17-24); Medarot Navi #50 "Secret Base" (25-26) |
| 12 | Boss Defeated | 2 | Power Rangers: Ninja Storm #2 "Title Screen" (1-2); Angelique #12 (3-4) |
| 13 | Cutscene 1 | 2 | Monsters, Inc. #13 (1-12); Medarot Navi #48 "SPACE ROBOROBO DAN" (13-20) |
| 14 | Cutscene 2 | 2 | Keitai Denjuu Telefang 2 #9 "Battle! Diabolos!" (1-4); Keitai Denjuu Telefang 2 #72 (5-28) |
| 15 | Cutscene 3 | 2 | Keitai Denjuu Telefang 2 #35 "Matsukiyo's lab" (1-12); WWF Road to WrestleMania #5 "Versus Screen" (13-20) |
| 16 | Cutscene 4 | 2 | Keitai Denjuu Telefang 2 #18 "Field" (1-12); Medarot Navi #12 "Over Rough Waves" (13-20) |
| 17 | Cutscene 5 | 2 | WWE Survivor Series #16 (1-16); Power Rangers: Ninja Storm #13 (17-22) |
| 18 | Cutscene 6 | 2 | WWE Road to WrestleMania X8 #22 (1-2, 15-16); WWE Road to WrestleMania X8 #10 (3-14) |
| 19 | Riding Stage Completed | 2 | Keitai Denjuu Telefang 2 #72 (1-5); Keitai Denjuu Telefang 2 #39 "Gymnos" (6-9) |
| 20 | Credits | 4 | Power Rangers: Ninja Storm #14 (1-2); Power Rangers: Ninja Storm #13 (3-10); Power Rangers: Ninja Storm #12 (11-26, 31-50); Power Rangers: Ninja Storm #8 (27-30) |
| 21 | Game Over | 3 | Family Tennis Advance BGM #08 (1-2); WWE Survivor Series #16 (3-6); Harukanaru Toki no Naka de #29 (7) |

## SpongeBob SquarePants featuring Nicktoons: Globs of Doom

| # | track | songs | modelled on (bars of the track) |
|---|---|---|---|
| 1 | Title Screen | 2 | Medarot Navi #29 "Thirsty" (1-8); Keitai Denjuu Telefang 2 #27 "Barusuta Forest" (9-14) |
| 2 | Main Menu | 2 | Power Rangers: Ninja Storm #17 (1-8); Power Rangers: Ninja Storm #7 (9-12) |
| 3 | World Selection | 2 | Family Tennis Advance BGM #08 (1-8); WWE Road to WrestleMania X8 #8 (9-16) |
| 4 | Cutscene 1 | 2 | Harukanaru Toki no Naka de #8 (1-8, 13-16); Medabots AX #25 "Good Luck!" (9-12) |
| 5 | Cutscene 2 | 2 | Power Rangers: Ninja Storm #13 (1-28); Harukanaru Toki no Naka de #29 (29) |
| 6 | Cutscene 3 | 2 | Buffy the Vampire Slayer: Wrath of the Darkhul King #10 "Apartment Block Fire Escapes (attract-demo stage)" (1-8); WWF Road to WrestleMania #23 "The One - Billy Gunn" (9-14) |
| 7 | Cutscene 4 | 2 | Medarot Navi #50 "Secret Base" (1-4); Keitai Denjuu Telefang 2 #33 "Laboratory" (5-16) |
| 8 | Boss Cutscene | 2 | WWE Road to WrestleMania X8 #11 "In-Match - The Rock vs. Christian (attract demo)" (1-12, 21-36); WWE Road to WrestleMania X8 #27 (13-20) |
| 9 | Tutorial | 2 | Keitai Denjuu Telefang 2 #43 "Diabolos" (1-6, 11-14); Keitai Denjuu Telefang 2 #4 "Credits" (7-10, 15-18) |
| 10 | World 1 - Bikini Bottom | 4 | Keitai Denjuu Telefang 2 #9 "Battle! Diabolos!" (1-8); WWF Road to WrestleMania #6 "Create a Pay-Per View" (9-16); WWE Road to WrestleMania X8 #8 (17-28); Power Rangers: Ninja Storm #13 (29-37) |
| 11 | World 2 - Amity Park | 4 | WWE Survivor Series #12 (1-19); Keitai Denjuu Telefang 2 #9 "Battle! Diabolos!" (20-27, 36-51); Keitai Denjuu Telefang 2 #101 (28-35); WWE Survivor Series #6 (52-55) |
| 12 | World 3 - Pupununu Village | 5 | WWE Road to WrestleMania X8 #20 (1-8); Angelique #24 (9-12); WWE Road to WrestleMania X8 #8 (13-20); Medarot Navi #34 "Slap Stick" (21-28); Medarot Navi #14 "GALAXY COMBAT" (29-37) |
| 13 | World 4 - Retroville | 2 | Power Rangers Wild Force #11 "Laboratory" (1-16); Power Rangers Wild Force #15 "Temple Ruins" (17-42) |
| 14 | World 5 - Planet Irk | 4 | Power Rangers: Dino Thunder #5 "Rocky Cavern (attract-demo stage)" (1-7, 48-51); Power Rangers: Dino Thunder #6 (8-15, 32-39); Power Rangers: Dino Thunder #7 (16-27); Power Rangers: Dino Thunder #3 "City Block Storefronts (attract-demo stage)" (28-31, 40-47) |
| 15 | Boss Battle | 2 | Power Rangers: Dino Thunder #6 (1-32); Power Rangers: Dino Thunder #20 (33-66) |
| 16 | Final Boss - Globulous Maximus | 4 | WWE Road to WrestleMania X8 #14 (1-4); WWE Road to WrestleMania X8 #11 "In-Match - The Rock vs. Christian (attract demo)" (5-8, 49-56); Power Rangers: Dino Thunder #6 (9-40); Hachiemon BGM #13 (41-48) |
| 17 | Credits | 4 | WWF Road to WrestleMania #4 "Superstar Select" (1-4); WWF Road to WrestleMania #28 "Latino Heat - Eddie Guerrero" (5-8); WWF Road to WrestleMania #31 "Whiplash - Vince McMahon" (9-16); Power Rangers S.P.D. #7 (17-36) |
| 18 | Game Over! | 2 | Keitai Denjuu Telefang 2 #4 "Credits" (1-2); Power Rangers S.P.D. #22 (3-10) |
