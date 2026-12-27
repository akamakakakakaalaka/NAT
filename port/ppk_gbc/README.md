# Power Pro Kun Pocket 3-7 and Pawa Poke Dash (GBA) on the Power Pro Kun Pocket 1/2 GBC driver

424 songs from six Konami games for the Game Boy Advance (Power Pro Kun Pocket 3, 4, 5, 6, 7 and Pawa Poke Dash), arranged for the
four channels of the Game Boy Color and played by the sound driver of Power Pro Kun Pocket 1 and 2. One GBS per game.

The rules come from pairs of versions of the same tune:
- 42 songs of Power Pro Kun Pocket 1&2 (GBA) against their Game Boy Color originals;
- Pocket 3, tracks 33 and 34, and Pocket 6, tracks 9 and 10 and tracks 12 and 13: a full version and one that uses only the PSG channels.

No game data is in this directory. You need the two GBS files, the seven GSF sets and `tools/gbs2wav`, `tools/gsf2wav`.

| file | what it does |
|---|---|
| `gbc.py`, `gba.py`, `flat.py` | read the songs. Both generations of the driver use the same byte language |
| `rom3.py`, `listed.py`, `verid.py`, `ref.py` | unpack the ROM images, list the tracks, find the table entry that each listed track plays |
| `inst.py`, `inst2.py`, `voices.py` | what each sample is, its true pitch, drums split off, all tracks on one clock |
| `pair.py`, `align2.py`, `pairs3.py`, `lib.py` | pair and align the versions; how each GBC part is played |
| `model.py`, `assign.py`, `hand.py` | which line goes to which channel: learned from the pairs and from melodies read by hand in the later games |
| `arr.py` | the arranger |
| `build.py` | writes the driver's byte code and the GBS |
| `decode.py`, `hw.py`, `gchk.py` | read the GBS back; compare the sound registers with the plan; the same for the original GBC songs |
| `held.py`, `style.py`, `clash.py`, `cover2.py` | held-out test on the pairs; style numbers; semitone clashes; what is left out |
| `roots.py`, `rootall.py` | is each sample read at its true pitch? |
| `audio.py`, `tempo.py`, `tshort.py`, `rate3.json` | GBA and GBC version compared as audio: harmony, key, tempo; Pocket 3's speed per song |
| `render.py` | FLACs, playlists, zips |

Order: `rom3`, `listed`, `verid`, `inst2`, `pair`, `pairs3`, `lib`, `model`, `arr`, `build`, then the checks and `render`.

## What the arrangers did

- **Square 2** has the tune, loud (12 of 15), with vibrato on 90 % of the notes. **Square 1** is half as loud: parallel harmony in 48 % of the
  bars, a line of its own in 39 %, an echo in about 15 %. **Wave** has the bass. **Noise** has drums and hi-hats.
- Repeated quieter notes on the GBA become one note with a hardware fade.
- A lead or backing that lies very high goes down an octave; a bass under F2 goes up an octave.
- PSG-only versions: quieter lead (7 to 11), no vibrato, the bass held. In the jingles of Pocket 6 the main note lies an octave under the
  square that doubles the line and its echo stays at that square's pitch; the first beat is a crash, the snares use sound 5E, the quiet hats go.

In the later games the tune is on a sampled voice and the squares play chord figures, unlike in Pocket 1&2. A choice learned only from the
pairs therefore took the wrong line as the lead in half of the bars. `hand.py` holds the melody track of 36 passages used for training and 26 for testing.

## Checks

| check | result |
|---|---|
| Songs read back from the GBS against the arrangement | 424 songs, 224,702 notes, no difference |
| Sound registers against the arrangement | pitch, level, drum hits and second pass 100 % |
| Notes read from the 69 original GBC songs against the sound registers | 18,609 of 18,609 |
| The 42 pairs, each arranged without its own GBC version in the training data | note match with the real version (F1), median: squares 0.90, wave 0.97, drums 0.85 |
| Pocket 3, 33 to 34 | squares 0.80, wave 0.98, drums 0.79 |
| Pocket 6, 9 to 10 and 12 to 13 | squares 0.87 and 0.60, wave 0.95 and 0.95, drums 0.50 and 0.57 (the drum rules were taken from these two pairs) |
| Tune on the lead, test passages | 48 of 52 bars (27 of 52 before the hand-read training) |
| Harmony over time as audio, 36 songs drawn at random | 0.72 with its own GBA version, 0.05 with another song; key right in 36 |
| Tempo as audio | 277 songs over 9 s in five games: 11 more than 1.2 % from 1, seven of them under 17 s long; Pocket 3 within 1.1 % for all 33 |
| Two squares a semitone apart | median 2 % of the time, 90th percentile 8 % (real GBC songs: 0 % and 27 %) |

## Findings

- The GBC driver runs at 4096/41 = 99.9 calls per second, the GBA one at 62.45. Tempo is a whole number, so slow songs are up to 1.3 % off.
- Pocket 3 slows down when many voices play: 0.90 to 1.04 of 61.02 calls per second, close to steady within a song. Its songs have their
  measured speed here.
- Every pitched sample whose root could be tested is tuned to a C. Two recordings had been read at a wrong root, three between two semitones.
- The GBS needs three small changes to the driver: a direct bank select, a start that keeps the song number, and a table lookup by the full number.
