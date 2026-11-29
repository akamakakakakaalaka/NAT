# Lost Spatula (GHX, Game Boy) arranged for GAX (the SpongeBob GBA games)

*SpongeBob SquarePants: Legend of the Lost Spatula* (GBC, Manfred Linzner) uses Shin'en's Game Boy driver
GHX. The SpongeBob GBA games (*Revenge of the Flying Dutchman*, *Battle for Bikini Bottom*, *The SpongeBob
Movie*) use Shin'en's GBA engine GAX. These tools arrange all 16 GHX songs as GAX songs. The songs play on
*Battle for Bikini Bottom*'s own GAX 3 engine, with its own instruments, drum kit and mixer. Nothing is
pre-rendered: every note is a GAX note.

Nothing here contains game data or audio. You need:
- the Lost Spatula GBS (Zophar's Domain);
- JoshW's *Battle for Bikini Bottom* GSF set, which provides `AGB-BSQE-USA.gsflib` (the host) and the game's
  own songs (the style models);
- `tools/gbs2wav` and `tools/gsf2wav` (`make -C tools`).

```sh
python3 port/ghx_gax/prepare.py CGB-BQPE-USA.gbs work          # transcribe the 16 songs, find exact loops
python3 port/ghx_gax/build.py work "<BfBB GSF set dir>" out    # arrange, calibrate the mix, write the GSF set
python3 port/ghx_gax/render.py out flac --compare CGB-BQPE-USA.gbs   # FLACs (intro + 2 loops + fade) and scores
```

The set is `lost_spatula_gax.gsflib`, which holds only the arranged song data at `0x08800000`. It is chained
to `AGB-BSQE-USA.gsflib`, and one minigsf per song writes the song header address at `0x08024B48`, which is
where JoshW's own minigsfs write theirs.

| file | purpose |
| --- | --- |
| `extract.py`, `gbregs.py` | note-level GHX transcription from `gbs2wav --regs` sound-register logs and `--probe` RAM reads |
| `ghxloop.py` | exact row-level loop of each song |
| `gax3.py`, `gaxwrite.py` | GAX 3 song reader / writer |
| `ghx2gax.py` | the arranger |
| `mixcal.py` | mix calibration against the BfBB model songs (solo renders of channel groups on the engine) |
| `build.py`, `render.py`, `prepare.py` | the pipeline |
| `instfeat.py`, `evalchroma.py`, `specpic.py` | instrument analysis, chroma scoring, spectrogram pictures |
| `data/` | measured tables: per-song templates, loops, instrument tuning and in-range loudness, model mix levels, the BfBB instrument / sample table addresses |

## Reading GHX

GHX has two pulse channels and noise; the wave channel is unused. The driver's global row countdown is at
WRAM `0xDEBD`. It reloads at every row, and the reload value is the row's length in frames, so grooves like
9-9-9-…-4-5-4-5-2-4-3 come out exactly. `0xDEC1` counts pattern rows.

A note starts where a channel triggers, or changes pitch audibly, on a row start; triggers between row
starts are the instrument's own macro. Each note keeps its frame-by-frame pitch offsets and envelope.
That separates the kinds of note:

* **Arpeggio chords** (three or more pitches cycling over a held note). In this game every one is a major
  triad, in some inversion: 0-3-8, 0-5-9, −3-0-5, −5-0-4.
* **One-shot pitch drops** of 4 frames (0, −3, −5, −8; one frame each, then cut). These are a percussive bass
  articulation, not chords. The boss songs' octave ostinato is made of them.
* **Single pitches**, including grace notes (0, then +1 held, so the note is the +1) and octave flicker
  (the note is the octave the flicker starts on).

The channel envelope tells GHX's instruments apart: f2/f1 is the bass, c1 the arpeggios, 87/91/94 the
leads, 71 the ghost notes. So roles are given per voice (channel + envelope + note kind), not per channel.
GHX often plays bass and chords, or bass and a counter-melody, on one channel.

`gbs2wav` now clears WRAM and HRAM before init, as GBS players do. GHX's play routine runs a fade-out from a
counter at `0xDEED`; with garbage there it switched the APU off after one frame.

## The arrangement

Six GAX channels: drums, bass, lead, harmony / counter-melody, chord sample, chord voice.

* **Arpeggio chords → the games' chord samples.** A major arpeggio becomes BfBB's major-chord sample: 138, the
  stab, or 27, the sustained chord, for chords of 3+ rows. It plays at the chord's root, in the register the
  games use it. A note outside the triad, as in a C6 strum, goes to a single-pitch voice beside it. A chord
  with no matching sample is played as single-pitch voices sounding together. Nothing is arpeggiated.
* **Pitch drops → short bass notes** at the attack pitch, staccato like the original. Ghost blips on the same
  channel as the accent blips stay in the bass.
* **Melody doubled as the model song does it.** BfBB doubles its melodies with the same instrument on a
  second channel. Measured from the game's songs: Park, Sandy, Goo, Night, the boss levels and SB Block
  double every note in thirds (±3/±4, sometimes a tritone or sixth). Mermalair voices block chords on three
  channels; Opening doubles in octaves; Dutchman doubles only in places. Chum Bucket and Downtown never
  double at the same moment: their two channels trade phrases. Each song follows its model.
* **Drums**: BfBB's kit (kick 2, snare 3, hat 11, toms 63/65/66). GHX noise macros are classified by where
  they fall in the bar and their noise setting; GHX's tonal noise becomes toms.
* **Tempo**: one GAX row per GHX row. GAX speed effects (`F`, and `7xy` for alternating grooves) reproduce
  every row length. The loop is exact.
* **Instruments**: a per-song template (`data/templates.json`) names the model BfBB song and the bass, lead
  and chord voice taken from it.
  - **Octave:** each instrument keeps its measured pitch class. It is moved at most one octave from the
    original line, and only when the line would leave the range the game itself plays that instrument in.
    Bell-like samples whose strongest partial isn't the fundamental (8, 145, 68) may move two.
  - **Level:** every instrument plays at the level the game gives it. Most play at full level with no
    volume effect; 96, 122 and 68 have fixed set-volumes. The GHX envelope is a relative accent within a role.
* **Mix**: BfBB songs are bass-heavy. The bass is 8–20 dB above all pitched parts together, and the drums
  sit in between.
  - `mixcal.py` renders each model song's drums, bass and pitched parts solo on the engine, then turns down
    whichever of our bass and pitched parts is louder than the model's balance (at most 6 dB).
  - The drums are only turned down when they stand out more than the model's. A sparse GHX drum part is no
    reason to cut the rest.
  - The header volume, a per-song field in the games too, sets an overall level like BfBB's (about −15 dB RMS).

## GAX 3 details learned on the way

* A song header is a fixed 0xC8 bytes: 0x20 bytes of fields, 32 channel pointers, 0x28 reserved bytes. The
  engine reads past the channel pointers, so the unused ones must be zero. A header followed directly by
  other data plays silence.
* Data goes as the games store it: pattern data, then the channel tables, then the header.
* The games never use pattern breaks (`D`), and on the engine they derail playback. Instead the loop target
  moves to the next pattern boundary: the loop body repeats, so its first rows are copied to the end. Rows
  per pattern is chosen to divide the loop length.
* Set-volume (`C`) is linear (0–255; 32 measured −18.9 dB against the −18.0 dB that 32/255 predicts) and
  lasts for one note: the next note without it plays at full level.
* Speed 1 misbehaves; speed 2 and up are exact (1 tick = 1 frame).

## Results

Aligned chroma similarity with the GBS original over the first 58 s, against a shuffled baseline that only
measures key agreement. The BfBB bank sits a quarter tone sharp, so the scoring uses +0.25 semitone tuning
for the GAX renders. Every loop repeats sample-exactly: the correlation between pass 1 and pass 2 is ≥ 0.993
at zero lag.

| # | song | BfBB model | bass | lead | chord voice | similarity | baseline |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Main Menu | park | 6 | 144 | 122 | 0.911 | 0.738 |
| 2 | Cutscenes | shady | 123 | 122 | 122 | 0.901 | 0.641 |
| 3 | Subscreens | sandy | 123 | 96 | 96 | 0.927 | 0.686 |
| 4 | Action 1 | bosslevels | 139 | 122 | 122 | 0.914 | 0.821 |
| 5 | Creepy 1 | dutchman | 88 | 126 | 125 | 0.933 | 0.779 |
| 6 | Safe 1 | downtown | 106 | 96 | 102 | 0.944 | 0.770 |
| 7 | Safe 2 | night2 | 146 | 145 | 24 | 0.924 | 0.829 |
| 8 | Safe 3 | park | 6 | 24 | 97 | 0.909 | 0.734 |
| 9 | Creepy 2 | mermalair | 88 | 122 | 130 | 0.879 | 0.591 |
| 10 | Action 2 | sbblock | 143 | 122 | 130 | 0.929 | 0.738 |
| 11 | Safe 4 | park | 6 | 144 | 122 | 0.937 | 0.703 |
| 12 | Action 3 | chum | 123 | 133 | 136 | 0.953 | 0.817 |
| 13 | Action 4 | goo | 6 | 68 | 8 | 0.896 | 0.666 |
| 14 | Action 5 | opening | 6 | 8 | 122 | 0.958 | 0.794 |
| 15 | Boss 1 | bosslevels | 139 | 140 | 122 | 0.859 | 0.844 |
| 16 | Boss 2 | bosslevels | 139 | 140 | 122 | 0.863 | 0.824 |

The boss songs score lowest by design. Their GBS chroma is nearly flat (pitch-drop blips plus noise), while
the arrangement plays clean bass notes with the lead an octave up, in BfBB's boss register.

*Revenge of the Flying Dutchman* is a GAX 2 game. Its instruments are stored in GAX 2's format, which the
GAX 3 engine can't load, so the host is *Battle for Bikini Bottom*. *The SpongeBob Movie* plays the same
instrument numbers in the same note ranges (bass 6, 123, 88, 106; chord samples 27 and 138; leads 96, 122
and 144).
