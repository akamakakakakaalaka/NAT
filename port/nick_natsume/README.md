# Three Nicktoons DS soundtracks on Natsume's GBA driver

*Nicktoons: Battle for Volcano Island* (34 tracks), *Nicktoons: Attack of the Toybots* (21) and *SpongeBob SquarePants featuring Nicktoons: Globs of Doom* (18),
all with DS music by Natsume, arranged for the sound driver of Natsume's GBA games. The songs run in Harukanaru Toki no Naka de's own copy of the driver.

Every track is its own arrangement. Tune, second lines, chords, bass line, drums, form and tempo are the DS song's. The songs of the Natsume GBA games are examples for the rest, and no track follows
one particular song:

- **Sounds.** One game gives a track its samples, wave shapes and drum kit, the same from the first bar to the last. The game is chosen by how close its sounds come to the DS song's own, and by what
  each sound is used for in that game's songs (a sound that always plays the bass there is a good bass, a poor lead).
- **Habits.** Which voice has the tune and which the bass, how loud every job is beside the tune, envelopes, the driver's echo, vibrato: the usual values over all songs of 19 games.

(An earlier version laid every DS song over the bars of one to four Natsume songs and took their drum patterns, bass figures and stabs. The tracks then sounded like two songs at once.)

## Six voices

The driver has two square waves, one wave voice, one noise voice and two sampled voices, and each plays one note at a time. The DS songs have 5.8 voices going at once on average.

- The DS parts are split into single lines. Every two bars the tune and the bass are set first, then the lines that carry the most or have just come in. A line stays on its voice as long as it can.
- The tune mostly has a sampled voice and the bass a square wave, as in the games. A square wave with nothing to do echoes the tune softly.
- Notes of the DS ring on after their end and notes of this driver don't, so the ring time is written into the note, and a tap is at least 6 frames long where the next note leaves the room.
- The loop is as long as the DS song's to within one tick, also where it is not a whole number of bars.

**Drums** share one sampled voice and the noise voice. What the games do when two drums fall together was counted over about 84,100 sampled hits in 19 games:

- 36 % have a noise drum in the same frame, in 18 of the 19 games. So hats and cymbals go to the noise voice when a kick, snare or tom needs the sampled one.
- Two sampled drums at once never happen. In two games one sample holds two drums: a snare with a hat (Harukanaru Toki no Naka de) and a kick with a snare (Telefang 2). So a pair gets one fixed
  merged sample only when it comes back at least 8 times in a track, with at most three such pairs. Otherwise the main drum plays alone.

| file | what it does |
|---|---|
| `sdat.py`, `ds.py` | the DS sequences and sound banks as notes; tune, bass, chords and drums of every bar |
| `titles.py` | the three title screens are recordings: written down as notes from their stems, on the song's exact grid |
| `pool.py`, `music.py`, `survey.py` | the songs of the Natsume games as notes with the driver's settings, on bars, with chords |
| `donor.py` | instruments, drum kits, noise scripts and wave shapes out of each game's image |
| `arr.py` | who does what in a few bars of a Natsume song: tune, bass, echo, second line, chords |
| `sound.py` | how instruments and drums sound: overtones, decay, kind of drum, and how alike two of them are |
| `sounds.py` | the sounds of every game with what they are used for, and the habits of all songs |
| `own.py` | the arranger |
| `songs.py` | track names, and where the tune is for the few songs in which the program can't tell |
| `host.py` | host image: adds sounds and songs of any of the games; notes -> driver bytecode |
| `replay.py` | the games' own songs written back through `host.py` and compared with their rips on the sound registers |
| `build.py` | builds the sets: `build.py config.json <out dir>` |
| `check.py`, `verify.py`, `listen.py` | the checks below |
| `pack.py` | MP3s and one zip a game |

No game data is in this directory. `config.json` points to your own rips (its fields are listed in `build.py`).
Track names are KHInsider's, matched to the 2SF files by length and use.

## Checks

- **Against the DS song** (`check.py`, mean of the 73 tracks). Tune 100 % of the notes, bass 99.6 %, other lines 73 %, drum hits 97 %, of those 95 % on the same kind of drum. 0.8 % of the notes are not in the DS song
  (the echo voice). Part of what is left out doubles another line: for 84 % of the other lines' notes the same pitch class sounds in some voice at that moment. Chords agree 0.93. Semitone clashes last 6.6 % of the time (DS songs 14.5 %). 3.0 voices sound at once (DS 5.8).
- **Hardware against plan** (`verify.py`). All 73 tracks were played past their loop in the emulator and every voice read from the sound registers: pitch, sample, rate, drums and loop are right (each figure above 97 % in every track).
- **Sound** (`listen.py`). No clipping. The middle value of every octave band is within 1 dB of that of 168 real Natsume songs, loudness within 1 dB. The only silences over 0.6 s are pauses of the DS songs themselves.
  The tracks rise and fall more than the games' songs do (4.6 dB against 2.6), as the DS songs have breaks.
- **The driver** (`replay.py`, from the earlier version). 109 of the games' own songs written back through the host: 90 agree with their rips in every setting throughout, the others differ for a part of the song.
- **Titles.** Harmony over time against the recordings: 0.47 / 0.57 / 0.67, against at most 0.36 / 0.41 / 0.37 when shifted by whole bars or transposed (notes read from the recordings, not rechecked).

Nobody has listened to the set for these checks: they are measurements.

## Nicktoons: Battle for Volcano Island

| # | track | sounds from |
|---|---|---|
| 1 | Title Screen | Power Rangers Ninja Storm |
| 2 | Main Menu | Samurai Deeper Kyo |
| 3 | Minigame Menu | Angelique |
| 4 | Minigame | Angelique |
| 5 | Island Map | Hachiemon |
| 6 | The Chosen Ones Arrive | Harukanaru Toki no Naka de |
| 7 | Danger | Harukanaru Toki no Naka de |
| 8 | The Wise Old Crab | Power Rangers - Dino Thunder |
| 9 | Green Hill, Act 1 | Monsters Inc. |
| 10 | Green Hill, Act 2 (Creepy Cave) | Samurai Deeper Kyo |
| 11 | Tropical Jungle, Act 1 | Keitai Denjuu Telefang 2 |
| 12 | Tropical Jungle, Act 2 (Deep Jungle) | Hachiemon |
| 13 | Jimmy Drops In | Harukanaru Toki no Naka de |
| 14 | Jimmy's Theme | Power Rangers Ninja Storm |
| 15 | Sandbar, Act 1 | Monsters Inc. |
| 16 | Sandbar, Act 2 (Separated Ocean) | Keitai Denjuu Telefang 2 |
| 17 | Tucker's Theme | Power Rangers Ninja Storm |
| 18 | Riverbank, Act 1 | Harukanaru Toki no Naka de |
| 19 | Riverbank, Act 2 (Waterfall Caverns) | Monsters Inc. |
| 20 | Vortex Volcano, Act 1 | Medabots AX |
| 21 | Vortex Volcano, Act 2 (Inside the Volcano) | Power Rangers Wild Force |
| 22 | Boss Battle | Samurai Deeper Kyo |
| 23 | Final Battle; Mawgu Battle | Keitai Denjuu Telefang 2 |
| 24 | Dramatic Cutscene | Hachiemon |
| 25 | Normal Cutscene | Power Rangers Wild Force |
| 26 | Creepy Cutscene | Medarot Navi |
| 27 | Level Complete! | Samurai Deeper Kyo |
| 28 | Level Results | WWE - Survivor Series |
| 29 | Powerful SpongeBob | Keitai Denjuu Telefang 2 |
| 30 | Powerful Danny | Samurai Deeper Kyo |
| 31 | Powerful Timmy | WWE - Road to WrestleMania X8 |
| 32 | Credits | Samurai Deeper Kyo |
| 33 | Game Over | Power Rangers Ninja Storm |
| 34 | Jingle #01 | Angelique |

## Nicktoons: Attack of the Toybots

| # | track | sounds from |
|---|---|---|
| 1 | Opening | Power Rangers Ninja Storm |
| 2 | Amity Park | Power Rangers - Dino Thunder |
| 3 | Main Menu | Power Rangers - Dino Thunder |
| 4 | Stage Select | Keitai Denjuu Telefang 2 |
| 5 | Bikini Bottom | Harukanaru Toki no Naka de |
| 6 | Retroville | Keitai Denjuu Telefang 2 |
| 7 | Fairy World | Family Tennis Advance |
| 8 | Pupununu Village | Samurai Deeper Kyo |
| 9 | Riding Stage | Family Tennis Advance |
| 10 | Boss | Power Rangers - Dino Thunder |
| 11 | Final Boss | Keitai Denjuu Telefang 2 |
| 12 | Boss Defeated | Power Rangers - Dino Thunder |
| 13 | Cutscene 1 | Power Rangers - Dino Thunder |
| 14 | Cutscene 2 | Power Rangers - Dino Thunder |
| 15 | Cutscene 3 | Power Rangers - Dino Thunder |
| 16 | Cutscene 4 | Keitai Denjuu Telefang 2 |
| 17 | Cutscene 5 | Power Rangers - Dino Thunder |
| 18 | Cutscene 6 | Keitai Denjuu Telefang 2 |
| 19 | Riding Stage Completed | Power Rangers - Dino Thunder |
| 20 | Credits | Keitai Denjuu Telefang 2 |
| 21 | Game Over | Keitai Denjuu Telefang 2 |

## SpongeBob SquarePants featuring Nicktoons: Globs of Doom

| # | track | sounds from |
|---|---|---|
| 1 | Title Screen | Power Rangers Ninja Storm |
| 2 | Main Menu | Power Rangers - Dino Thunder |
| 3 | World Selection | Keitai Denjuu Telefang 2 |
| 4 | Cutscene 1 | Angelique |
| 5 | Cutscene 2 | Hachiemon |
| 6 | Cutscene 3 | Samurai Deeper Kyo |
| 7 | Cutscene 4 | Medarot Navi |
| 8 | Boss Cutscene | Power Rangers - Dino Thunder |
| 9 | Tutorial | Power Rangers Wild Force |
| 10 | World 1 - Bikini Bottom | Monsters Inc. |
| 11 | World 2 - Amity Park | Keitai Denjuu Telefang 2 |
| 12 | World 3 - Pupununu Village | Keitai Denjuu Telefang 2 |
| 13 | World 4 - Retroville | Family Tennis Advance |
| 14 | World 5 - Planet Irk | Monsters Inc. |
| 15 | Boss Battle | Power Rangers - Dino Thunder |
| 16 | Final Boss - Globulous Maximus | Keitai Denjuu Telefang 2 |
| 17 | Credits | Keitai Denjuu Telefang 2 |
| 18 | Game Over! | Hachiemon |
