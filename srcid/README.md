# Sample source identification tooling

Code used to find where the SpongeBob SquarePants Movie (GBA, GAX) samples came from:
sample extractors for VGM (NES DPCM, arcade/Neo Geo/MSX OPL4/Sega PCM, 32X PWM), tracker modules,
SPC, GSF, PSF/PSF2, USF (N64), GameCube, DS/3DS, 3DO and HES rips, plus the pitch-aligned,
length-cut normalized cross-correlation matcher (0.875 threshold with a generic-waveform guard).

No audio, ROM data, rips or extracted samples are stored here. Scripts read and write their
working files under `$SRCID_DIR` (default: current directory). Build the native decoders with
`gcc -O2 -shared -fPIC -o libadpcm.so adpcm.c -lm`.

N64 USF sample-bank layouts are documented in `N64_LAYOUTS.md`.

## Fast matcher (`match_fast.py`)

Drop-in replacement for `match.score`, about 2× faster on real candidates and with higher recall:

* **Stretch candidates from log-frequency spectra** (`logspec.py`): on a log-frequency axis a resampling
  stretch is a shift, so one vectorised correlation of the candidate's and each target's log spectra
  (0.65 ms for all targets) gives the likely stretches. The coarse stage tests the top spectral peaks
  (±2 quarter-semitone steps) plus a narrow pitch or centroid window, instead of a ±7-semitone centroid
  sweep that missed about a third of unpitched true stretches.
* **Batched coarse stage**: only the wanted (stretch, target) pairs, in one float32 FFT batch per FFT size.
* **Fine stage**: the same stretch grid as before (±0.5 then ±0.05 semitone) evaluated with cheap band-limited
  interpolation at the exact rational stretch the final resampler uses, searching only ±64 samples around
  the coarse alignment; the reported score is then computed exactly as before (`resample_poly`, full offset
  range) at the chosen stretch, with the anti-alias filters cached.

Validation on 132 synthetic positives (every target pitched 0.3–2.5×, offset, bit-crushed, low-passed,
noised): recall at 0.875 rose from 0.72 to 0.79 (10 gained, 1 lost).
