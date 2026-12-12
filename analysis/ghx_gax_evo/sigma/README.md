# Sigma Star Saga, arranged for GAX 3.05A + GHX-A 2.3

Sigma Star Saga (WayForward, August 2005) shipped on GAX alone. This arrangement gives every track the
PSG part it would have had if GHX had stayed inside GAX. Sigma came out in 2005, so it uses GHX-A
revision 2.3 (GAX 3.05A).

## How the arrangement works

`roles.py` picks the parts for each track. The choices are in `roles.json`.

| Part | Goes to |
|---|---|
| Bass (the lowest pitched, one-note-at-a-time instrument) | Wave channel. Its wave table is a cycle taken from the game's own sample |
| Up to two melody or counter-melody lines | The squares |
| Short, high, unpitched samples | Noise (hats and cymbals) |
| Samples that were already square-like or noise-like | Move as they are |
| Everything else | Stays on GAX samples |

`run_all.sh` renders every track with GAX playing its samples, and GHX-A playing its part on the
GBA's PSG through `tools/gsf2wav --inject`.

Seven tracks have nothing suited to the PSG and are not arranged: BGM #13, BGM #26 and Jingles
#02, #03 and #06.

## Timing

Sigma's GAX output sounds 23–24 frames after each note event. This was measured on test tracks
and the search settled there even with a ±60-frame range. The PSG stream is therefore delayed by
the same amount: `LAT=23`, and `ALIGN=23` for the five tracks (BGM #02, #11, #16, #20, #35) where
the automatic search locked onto a wrong beat.

## Results

All 41 tracks are in `results.json`.

| Measure | Result |
|---|---|
| Median pitch match (chroma) vs the original parts | 0.91 |
| Median loudness-curve match | 0.65 |
| Part levels | Mostly within 2 dB |

Exceptions:
- On BGM #24, #25, #31, #33 and #35 the wave part plays 2–6 dB loud. These are bass parts quieter
  than the wave channel's lowest step.
- On BGM #20 and #33 some notes found no free channel (52 and 157).

No audio or game data is in this repository.
