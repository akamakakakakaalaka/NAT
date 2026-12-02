# Sigma Star Saga in the style of Manfred Linzner (GAX 3 → GAX 3)

*Sigma Star Saga* (WayForward / Namco, 2005) has music credited to Martin Schioeler and uses Shin'en's GAX engine.
These tools keep every note of its 46 songs and re-voice them with **Manfred Linzner's own instruments and
samples**, taken from his GAX 3 games. His arranging habits come from the same games. The songs play on the
GAX 3.05A engine of *Herbie: Fully Loaded* (Linzner, 2005). Nothing is pre-rendered: every note is a GAX note.

Nothing here contains game data. You need GSF sets of *Sigma Star Saga* (JoshW) and *Herbie: Fully Loaded*,
plus Linzner's GAX 3 sets: Harry Potter and the Goblet of Fire, Shrek 2, Crash Bandicoot 2: N-Tranced,
Iridion II, Maya the Bee: Sweet Gold, Finding Nemo, Ford Racing 3, Tony Hawk's Underground and F1 2002.
You also need `tools/gsf2wav`.

```sh
python3 port/gax_restyle/mkpalette.py games.json palette.pkl          # games.json: {"Sigma Star Saga": "<gsflib>", "Shrek 2": "<gsflib>", ...}
# 2. measure every instrument's tuning and loudness on the engine
python3 port/gax_restyle/probe.py palette.pkl "<Herbie set>" probe
python3 port/gax_restyle/mkpalette.py games.json palette.pkl probe    # -> palette_t.pkl
# 3. arrange and write the set, then render
python3 port/gax_restyle/build.py palette_t.pkl "<Herbie set>" "<Sigma Star Saga set>" out
python3 port/gax_restyle/render.py out flac
```

| file | purpose |
| --- | --- |
| `mkpalette.py` | builds the palette, then applies the probe measurements |
| `palette.py` | reads every GAX 3 song and instrument of a set (struct, envelope, row table, sample data). It also records each instrument's sound (spectrum, envelope, looping, pitch macro) and how the composer played it (register, volume, note-offs, slides). |
| `probe.py` | plays each instrument once on the host engine, then measures its pitch (pYIN) and peak loudness |
| `restyle.py` | the arranger |
| `hostlib.py` | writes the set: one instrument and sample bank per song, relocated into a gsflib chained to the host's, with minigsfs built from the host's parameter block |
| `build.py`, `render.py` | the pipeline |

## Hosting other games' instruments

A GAX 3 song header points to its own instrument and sample tables. An instrument is a 0x18-byte struct plus
0x18 bytes per sample slot. Its sample indices are bytes 1–4, its envelope pointer is at +0x0C and its row-table
pointer is at +0x14. Copying the struct, envelope, rows and sample data, then fixing those pointers, makes any
GAX 3.01–3.05 instrument play on another 3.05 engine. **Check:** songs from Harry Potter, Iridion II, Shrek 2
and Sigma Star Saga were re-hosted unchanged on Herbie's engine. Aligned to the originals, they score
log-mel 0.987–1.000 and chroma 0.998–0.999. The JoshW Sigma Star Saga set starts its songs 0.348 s late.
A bank holds at most 256 samples and 255 instruments, because the indices are bytes.

## Tuning

A note *n* sounds at *n* + tune, where tune is per instrument. Estimating tune from the sample data (rel note
+ slot pitch / 128 + the sample's f0) works within one game: Sigma Star Saga's 171 pitched instruments all
agree. Across games it is off by whole octaves. So `probe.py` measures it instead: every instrument plays one
note on the engine, and pYIN reads the pitch. 476 instruments gave a steady pitch:
- all 90 of Sigma Star Saga's measured instruments land on the same value mod 12;
- Linzner's land within ±0.5 semitone of each other, except effect and chord samples in Harry Potter;
- for Sigma instruments the probe could not read, the sample estimate plus Sigma's measured offset is used.

## The arrangement

* **Instruments:** each Sigma instrument is replaced by the closest Linzner instrument. A pitched instrument
  spanning 19 semitones or more is split at its median note, so low and high parts can map to different
  instruments.
  * *Closeness:* sample spectrum, volume envelope, sustaining vs one-shot, pitched vs percussive, and the
    register Linzner played that instrument in.
  * *One kit per song:* the Linzner game whose instruments fit the song best overall. Another game is used
    only when it fits much better.
  * *Kits chosen:* Crash Bandicoot 2 for 33 songs, Harry Potter and the Goblet of Fire for 7, Iridion II for 4,
    Shrek 2 for 2.
* **Pitch:** a note becomes *n* + round(tune_Sigma − tune_Linzner), so it keeps its pitch. Percussion plays on
  the note Linzner used for that drum. A Sigma instrument's pitch macro (its octave flips) is written into the
  Linzner instrument's row table.
* **Levels:** every volume is scaled by the two instruments' measured peak loudness. This keeps Sigma's
  balance between parts; each channel lands within about 2 dB of the original. Overall, the songs are set
  4 dB quieter, the level of Linzner's own songs: median −21.7 dBFS over 48 songs from 8 games, against
  Sigma's −17.7.
* **Articulation:** Linzner ends notes with explicit note-offs, which Schioeler and Sigma Star Saga never do.
  Where Linzner cut a note on an instrument in his own songs, its notes are cut at his usual fraction of the
  note's length (median 0.5). 6,633 of 33,219 notes now end this way. His volume slides were not needed: none
  of the chosen instruments is one he slid on more than a quarter of its notes.

## Results

* **Closeness to the originals:** first 40 s, or the whole jingle, aligned.
  * Chroma similarity: mean 0.876, median 0.895, lowest BGM #08 at 0.59 (bright Iridion II lead).
  * Level: median −2.3 dB.
* **Style, using the five measures of the 133-game GAX similarity study** (composer left out):

| measure | Sigma → Linzner | Sigma → Schioeler | restyled → Linzner | restyled → Schioeler |
| --- | --- | --- | --- | --- |
| samples (shared and similar-sounding) | 0.335 | 0.440 | **0.491** | 0.434 |
| ADSR | 0.953 | 0.970 | **0.972** | 0.963 |
| GAX functions | 0.905 | 0.966 | 0.895 | 0.890 |
| composition | 0.518 | 0.833 | 0.706 | 0.707 |

  Values are the mean similarity to each composer's 5 closest games.

* **Closest games:**
  * Original: Kim Possible 3, Madagascar, Jimmy Neutron and That's So Raven 2, all Schioeler. The closest
    Linzner game ranks 62nd.
  * Restyled: **Iridion II, Shrek 2 and Crash Bandicoot 2**, all Linzner. The mean of the 5 closest Linzner
    games is 0.835, against 0.762 for Schioeler's.
* **About the composition measure:** melodies, harmony and rhythm are unchanged. That measure reads the
  written note numbers, which now follow each Linzner instrument's tuning, and the note lengths, which now
  include his note-offs. So its shift is in how the notes are written and articulated, not in what is played.
