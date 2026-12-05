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

## Same-recording checks (`deep.py` and friends)

* `deep.py` - the per-candidate comparison against SBM's sample (fine detail, time-resolved agreement,
  EQ/volume fit, leftover events). Its verdict has a **harmonics guard**: a pitched copy that keeps fewer
  than 2.8 harmonics in the band it shares with SBM is "inconclusive". `puretone_ctrl.py` is the control
  behind it: two different flutes, both low-passed to their fundamental, score "same recording"; with 3 or
  more harmonics they are told apart. `reverdict.py` applies the guard to stored results.
* `xcheck2.py` - pairwise check of the copies of one sample found in several games, at their own fidelity
  (16-bit, common pitch-normalised frame). `xmatrix.py` prints the matrices, `xtime.py` the agreement per
  tenth of the sample (shows copies that are the same recording up to a different loop point).
* `harmprof.py` - harmonic profile of each copy over the stretch that corresponds to SBM's sample.
* `deep_hits.py` / `deep_early.py` / `probe.py` - deep-check unchecked scan hits, hits older than the
  current earliest copy, or every sample of one archive (games the sound-sources sheet credits with a
  candidate preset). `src_trace.py` lists the sheet credits of the games that hold a copy.
* `hatscan.py` - targeted re-scan for unpitched samples (hi-hats, cymbals, snares, claps). The corpus scan only
  searched alignments where the copy starts at or before SBM's sample and scored one sub-sample phase; a bright,
  noise-like copy that starts a few ms late, or sits half a sample off, can fall from 0.91 to 0.6. This scan
  zero-pads every candidate in front, keeps the middle window on, scores 4 sub-sample phases and uses a lower
  gate (0.5; unrelated cymbals reach 0.48, white noise 0.36), over the games the sound-sources sheet credits
  with a kit or the instrument. It found SBM's hi-hat in 12 games and its clap in 5 that the regular scan had missed
  (`PERC_PRODUCT` limits it to the credits of given products; `deep_hits.py` takes extra hit files via `SRCID_HITS`).
* `cred_deep.py` - deep-checks every scan hit in a game the sound-sources sheet credits with the sample's kind of
  instrument, at any release date (a copy made after SBM still names a product through its credits), grouped by
  archive and split over workers. Used for the 11 samples with no source: 2927 checks, no new copy.
* `modland_scan.py` + `ml_deep.py` - scan and deep-check scene modules (FT2/MOD/IT/S3M) from Modland artist
  folders, read through its public `allmods.txt` index (`MODLAND_INDEX`); `modsmp2.c` is `modsmp.c` that falls back
  to instrument names, so a MOD's sample names (often sample-disk prefixes) are kept. Only hit scores are stored.
  Found the Moog Bass in DRAX's (Maniacs of Noise) 1997 module "ZARATHUSTRA", its earliest copy.
* Results: `DEEP_ANALYSIS.md` (per-sample report), `SOURCES_FOUND.json` (source products and evidence),
  `PRESET_DESCRIPTIONS.json`, `CROSSCHECKS.json` (pairwise matrices and the control runs; numbers only).
