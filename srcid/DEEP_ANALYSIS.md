# SpongeBob Movie (GBA) samples - deep same-recording analysis

Method, per candidate: pitch/offset aligned to 0.1 cent, both copies cut to the band they share and the candidate re-quantised to SBM's 8-bit step, then compared on the fine detail two different recordings never share (high-passed waveform for drums; the breath/bow/noise part for tones), with time-resolved agreement (attack vs tail), an EQ + volume-curve fit, and a search for leftover events (thumps, clicks) present in only one copy. "Firm" = agreement holds through the whole sound (attack >= 0.90 and tail >= 0.85).

Harmonics guard: for a pitched sample, a copy that keeps fewer than 2.8 harmonics in the band it shares with SBM is reported as "inconclusive" whatever its scores - control runs (deep/puretone_ctrl*.json) showed two different flute recordings, both low-passed to their fundamental, scoring "same recording" (breath part 0.89-0.91), while with 3 or more harmonics they are told apart (0.22-0.44). Copies of one sample found in several games are also cross-checked against each other at their own fidelity (16-bit, common pitch-normalised frame; deep/xcheck2_<n>.json).

Blind spot of the corpus scan for unpitched samples (found with the hi-hat): the scan only tried alignments where a copy starts at or before SBM's sample, ran without its middle window, and scored one sub-sample phase at a stretch rounded to a small fraction. For bright, noise-like drums that is fragile: the 12 copies of the hi-hat all start ~5 ms after SBM's sample, and a half-sample shift alone dropped a true copy from 0.91 to 0.61-0.68. Targeted re-scans with those three things fixed (hatscan.py: front zero-padding, middle window, best of 4 phases) were run over every game the VGM Sound Sources sheet credits with a fitting drum kit or instrument - for the hi-hat / ride (880 archives + every Tecmo game: 12 games found) and for the clap, snare #11, tom and snare #17 (833 archives scanned; the copies it surfaced were deep-checked and are listed under each sample). The same padded scan was then run for the 12 pitched samples whose source was not yet traced (moog / boing bass, pizzicato, both choir organs, the synth basses, acoustic bass, synth moog, glockenspiel, marimba, banjo, synth pad) over every game the sheet credits with a candidate preset for them (1004 archives, gate 0.75; the 114 best hits up to SBM's release, about the top 10% per sample, deep-checked: all different recordings). Pitched copies are less exposed to the blind spot: a sustained tone still lines up one period later, which is how the steel-drum and glockenspiel copies that start late were found by the first scan anyway. Copies outside those games that start late or sit at an unlucky phase can still have been missed by the first scan.

Coverage gap: JoshW rip sets above a per-format size cap were not downloaded or scanned - psf 934 of 1790 sets (133 GB, over 40 MB each); psf2 1012 of 1264 sets (236 GB, over 40 MB each); 2sf 41 of 3319 sets (3 GB, over 40 MB each); 3sf 537 of 1158 sets (82 GB, over 40 MB each); hes 376 of 755 sets (60 GB, over 40 MB each); gcn 270 of 305 sets (46 GB, over 40 MB each); 3do 68 of 116 sets (8 GB, over 40 MB each). These are mostly sets that carry long streamed / CD audio next to the sequenced music; a copy of an SBM sample inside one of them would not have been found.

## 0 Moog Bass
SBM: 8-bit, 3516 Hz, 478 ms, pitched (f0 41.7 Hz).
- **Preset (Every Path Ever style): Bass -> Synth Bass -> Analog (resonant low-pass) | Moog Bass** - the SoundFont maps the same sample twice: 'Moog Bass' (prog 36) and 'Boing Bass' (#19, prog 34)
  - Low analog-style synth bass, stored at E1 +22 cents (41.7 Hz), 478 ms, 3516 Hz, 8-bit. It swells in rather than strikes: the level peaks only at 127 ms and then barely falls (-3.5 dB/s), so the sample is cut while still sounding (-8 dB at the end). The harmonic profile is the signature of a resonant low-pass filter: the fundamental sits 19 dB below the strongest partial, harmonics 2-4 are at -9 to -12 dB, the 5th harmonic (~210 Hz) is the peak (0 dB) and everything above falls to -20...-27 dB - a filter-resonance bump around 210 Hz on a saw/pulse-like source. Exactly harmonic (partials within 9 cents), no noise (0.8%), a slow 3 Hz level wobble of ~9 dB (filter/envelope movement).
Corpus candidates checked: 426 (different recording 424, identical 2); GAX-engine games checked: 18.
- **Same file, byte for byte, in earlier GBA games** (SBM re-uses this audio team's sample library; the GSF rips zero-fill sample tails the game never plays, so only the surviving bytes can be compared, and every one is equal): SpongeBob SquarePants - Battle for Bikini Bottom (2003-10-31)
- Same file re-used later in: Sims 2, The - Pets (2006-10)
- Source lead checked: Earliest copy found: "ZARATHUSTRA" by DRAX (Thomas Mogensen, Maniacs of Noise), FastTracker 2 XM finished 13 August 1997 (dated in its instrument text), instrument 7 sample 1 - the same file later shipped in BreakQuest (2005, zarathus.xm). Deep check: identical (fine detail 0.98, breath/attack-noise detail 0.84, attack 0.99, tail 0.98); every other bass compared scores 0.0-0.36 on that noise detail, so this is the same recording, not a look-alike. The sample predates SBM by 7 years.
- Source lead checked: Searched for an earlier or credited copy: all 350 FT2/MOD/IT/S3M modules by the Maniacs of Noise members on Modland (DRAX, Jeroen Tel, Laxity, Wave) - only ZARATHUSTRA has it; all 53 modules by SBM's composer Martin Schioeler (scene name Julius / Mad Freak) - not there; 261+ games credited with a bass/synth-bass/Moog program in the VGM Sound Sources sheet, at any date - none is the same recording (their waveform detail often reaches 0.95 because only ~5 harmonics of this 42 Hz note survive SBM's 3.5 kHz rate, but the noise detail stays <= 0.36). The sheet has no Composer Equipment entry for DRAX / Maniacs of Noise, so the product it was sampled from cannot be credited: the origin is traced to DRAX's 1997 module, not to a named synth.
- Source lead checked: Checked every sample of the SC-88-based banks of Ganbaru Watashi no Kakei Diary and SpongeBob's Atlantis SquarePantis (which hold SBM's kick, snare and flute) against this sample: no copy (all different recordings), so it is not one of those SC-88 tones.
- Earliest firm copy outside the GAX games: **"zarathustra.xm" by Drax** (Fasttracker 2 module (Modland), 1997-08-13) - `#7         Members:` - identical; fine detail 0.840 (high-pass 0.984, noise/breath part 0.840), fit 22.3 dB, attack 0.99, tail 0.98
- Ear-to-ear closest copy: **BreakQuest (Mac∕Windows, 2005)/zarathus.xm** (Mac∕Windows, 2005) - identical; fine detail 0.840 (high-pass 0.984, noise/breath part 0.840), fit 22.3 dB, attack 0.99, tail 0.98
- Highest-fidelity copy (closest to the unaltered original): **BreakQuest (Mac∕Windows, 2005)/zarathus.xm** (Mac∕Windows, 2005) - identical; fine detail 0.840 (high-pass 0.984, noise/breath part 0.840), fit 22.3 dB, attack 0.99, tail 0.98; content to ~1066 Hz
  - What SBM's version has that this copy does not (the effects / edits):
    - resampled: SBM stores the sound with 0.280x the samples of this copy (downsampled, 3.6x fewer samples)
    - bit depth: this copy has ~15-bit resolution; SBM is 8-bit (quantisation noise ~44 dB below the signal)
    - length: SBM is cut at 478 ms; this copy runs 1163 ms (SBM truncated)
    - leftover is tonal around 206 Hz: harmonic balance / interpolation differences
    - time-resolved agreement: attack 0.99, tail 0.98, weakest 0.94 at 438 ms

## 1 Pizzicatto
SBM: 8-bit, 3516 Hz, 765 ms, pitched (f0 42.0 Hz).
- **Preset (Every Path Ever style): Strings -> Pizzicato -> Low Section (double bass / cello) | Pizzicato Strings**
  - Low pizzicato, stored at E1 +32 cents (42 Hz), 765 ms. Soft-edged pluck (peak at 79 ms at this sample rate), decaying -20 dB/s. Very dark: the fundamental and 2nd harmonic dominate (0 / -8 dB), the 3rd is down at -33 dB and the spectrum stops near 900 Hz, far below the 1758 Hz the sample rate allows - it was low-passed before or during the downsampling. 17% of the energy is between the harmonics (string buzz / finger noise), with a slight 5 Hz pitch movement of ~30 cents.
Corpus candidates checked: 470 (different recording 470); GAX-engine games checked: 11.
- **Same file, byte for byte, in earlier GBA games** (SBM re-uses this audio team's sample library; the GSF rips zero-fill sample tails the game never plays, so only the surviving bytes can be compared, and every one is equal): SpongeBob SquarePants - Battle for Bikini Bottom (2003-10-31)
- Same file re-used later in: SpongeBob SquarePants - Lights, Camera, Pants! (2005-10)
- Source lead checked: Checked every sample of the SC-88-based banks of Ganbaru Watashi no Kakei Diary and SpongeBob's Atlantis SquarePantis (which hold SBM's kick, snare and flute) against this sample: no copy (all different recordings), so it is not one of those SC-88 tones.
- Source lead checked: Low-gate (0.5) padded re-scan of the 917 credited games for targets 1,4,5,6,12,13,20,22,23 (hits_low9): the top 25 unchecked archives per target (200 deep checks) are all different recordings; target 22 had no hit.
- **No copy of the same recording found** in any corpus.
- Closest waveform among the candidates: **Ganbaru Watashi no Kakei Diary** (NDS, 2007-07-12) - `swar@1c0a3c#3` - different recording; fine detail 0.388 (high-pass 0.438, noise/breath part 0.388), fit 10.9 dB, attack 0.49, tail 0.42
- The top 7 closest-sounding candidates were also run through the full comparison: none is the same recording (fine detail does not line up), so they are different recordings that sound alike.
- Closest-sounding recording, full breakdown: **Meitantei Conan - Kieta Hakase to Machigai Sagashi no Tou** (NDS, 2008-04-03) - `swar@1747bc#13` - different recording; fine detail 0.270 (high-pass -0.097, noise/breath part 0.270), fit 8.5 dB, attack -0.17, tail -0.0; sounds-alike distance 7.28
    - resampled: SBM stores the sound with 1.239x the samples of this copy (upsampled)
    - band limit: SBM keeps only up to ~460 Hz; this copy has content up to ~645 Hz (everything above 460 Hz removed by the downsampling / low-pass)
    - bit depth: this copy has ~16-bit resolution; SBM is 8-bit (quantisation noise ~44 dB below the signal)
    - EQ (SBM relative to this copy, per octave band): 55 Hz -1 dB, 110 Hz -3 dB, 220 Hz +1 dB, 440 Hz +3 dB
    - volume: first ~60 ms of SBM is -8 dB quieter (softened attack / fade-in)
    - length: SBM is cut at 765 ms; this copy runs 2762 ms (SBM truncated)
    - event at 12-48 ms: only in SBM sample (leftover 283% of the sound there, centred ~330 Hz)
    - event at 72-72 ms: differs in both (leftover 46% of the sound there, centred ~422 Hz)
- Closest-sounding recordings (spectral shape + volume envelope, any playback rate):
    - SpongeBob SquarePants - Battle for Bikini Bottom `ebab3818311e` (earliest 2003-10-31, in 2 rips) - spectrum off by 0.0 dB, envelope off by 9.87 dB, at x1.00 of its stored rate
    - m/Meitantei Conan - Kieta Hakase to Machigai Sagashi no Tou (2008-04-0 `swar@1747bc#13` (earliest 2008-04-03) - spectrum off by 5.74 dB, envelope off by 3.09 dB, at x0.82 of its stored rate
    - 0-9/64 Oozumou [ut] (1997-11-28)(Bottom Up)(Bottom Up)[N64].7z `libultra-ram@f0fb10` (earliest 1997-11-28) - spectrum off by 5.38 dB, envelope off by 3.92 dB, at x0.89 of its stored rate
    - s/Super Tokusatsu Taisen 2001 (2001-09-06)(Japan Art Media)(Banpresto) `SP_tokusatsu_2001_014.psf@4a1d0` (earliest 2001-09-06) - spectrum off by 5.44 dB, envelope off by 3.99 dB, at x0.73 of its stored rate
    - s/Sengoku Mugen (2001-05-31)(Alpha Unit)(Banpresto)[PS1].7z `SengokuMugen_06.PSF@a9820` (earliest 2001-05-31) - spectrum off by 5.3 dB, envelope off by 4.41 dB, at x0.77 of its stored rate

## 2 Ride Cymbal
SBM: 8-bit, 3516 Hz, 606 ms, unpitched.
- **Preset (Every Path Ever style): Drums -> Cymbals -> Ride (decay portion of an open hi-hat) | Ride Cymbal (GM key 51); source: KORG TRINITY !{Mega-Mix}! Kit open hi-hat, from ~202 ms**
  - Not a separate recording: it is the Hi-Hat sample (#9) played from byte 710 (~202 ms) on - the decay of the KORG TRINITY open hi-hat, with no attack of its own, so it sounds like a soft, washy ride. Noise-like (spectral flatness 0.29), centroid 1.2 kHz, filling the whole band to the 1758 Hz Nyquist limit; decays -25.5 dB/s to -36 dB over 606 ms. Mapped to D#3 (GM Ride Cymbal 1) in the 'Standard' drum kit.
Corpus candidates checked: 25 (different recording 12, probably same recording, altered 7, same recording, with differences 6); GAX-engine games checked: 0.
- Same file re-used later in: SpongeBob SquarePants - Lights, Camera, Pants! (2005-10) [SBM sample = their bytes from 710]
- Within SBM, the Ride Cymbal is not its own recording: its bytes are the Hi-Hat sample's (#9) from sample 710 (~202 ms) on, i.e. the cymbal's tail used as a ride.
- **Source product: KORG TRINITY (1995) - drum kit "004 !{Mega-Mix}! Kit" (Program A040 !{Mega-Mix}! Kit), its open hi-hat (one of the TRINITY drumsamples "H.Hat 1/2-Open 1/2") - Drum Kits -> 004 !{Mega-Mix}! Kit / Programs -> Bank A -> A040 !{Mega-Mix}! Kit**
  - Confidence: firm on the recording (12 games, 6 platforms, all the same recording as SBM's and as each other at 16 bits); the product rests on the sheet's credits of three Korg instruments that share the TRINITY drum ROM - which of the kit's open-hat drumsamples it is cannot be told without the instrument itself.
  - Not its own recording: SBM's Ride Cymbal is its Hi-Hat sample (#9) played from sample 710 (~202 ms) on - the decay of the KORG TRINITY open hi-hat (see #9). Every copy that holds the hat's decay matches it there: Gallop Racer 0.93, Click Medic 0.89, Puzzle Bobble DS 0.89, Kirby & The Amazing Mirror 0.83, DS Yamamura Misa Suspense 0.82, Final Fantasy X-2 0.81 (high-pass detail).
  - Gallop Racer (September 1996) is the earliest copy; the product evidence and the ruled-out older Korg kits are the same as for #9.
  - Every Path Ever lists KORG TRINITY (released 1995) "Drum Kits -> 004 !{Mega-Mix}! Kit" and "Programs -> Bank A -> A040 !{Mega-Mix}! Kit" (the same kit also in TR-Rack 1997 and the 2025 KORG Collection TRINITY), with the acoustic open hats in "Drumsamples" (069 H.Hat 1-Open 1, 070 H.Hat 1-Open 2, 075 H.Hat 2-Open 1, 076 H.Hat 2-Open 2). Released before the earliest copy found, Gallop Racer (arcade, September 1996).
  - Effects SBM added relative to the source product's own copy (Gallop Racer (Arcade)(1996)(-)(Tecmo)[PS1], 7212 Hz content, 16-bit):
    - resampled: SBM stores the sound with 0.244x the samples of this copy (downsampled, 4.1x fewer samples), polarity inverted
    - band limit: SBM keeps only up to ~1758 Hz; this copy has content up to ~7212 Hz (everything above 1758 Hz removed by the downsampling / low-pass)
    - bit depth: this copy has ~16-bit resolution; SBM is 8-bit (quantisation noise ~40 dB below the signal)
    - EQ (SBM relative to this copy, per octave band): 55 Hz -16 dB, 110 Hz -13 dB, 220 Hz +0 dB, 440 Hz +2 dB, 880 Hz +1 dB
    - volume: first ~60 ms of SBM is -3 dB quieter (softened attack / fade-in)
    - volume: SBM fades out by -5 dB towards the end (fade-out added or faster decay)
    - length: SBM is cut at 606 ms; this copy runs 1572 ms (SBM truncated)
    - leftover is noise-like (flat spectrum): added noise, dither or heavier quantisation
    - small blip at 400 ms, only in SBM: +9 dB jump in 50-100 Hz, 34 dB below the main sound (click / splice / thump)
    - small blip at 91 ms, only in SBM: +9 dB jump in 50-100 Hz, 30 dB below the main sound (click / splice / thump)
    - small blip at 291 ms, only in SBM: +8 dB jump in 50-100 Hz, 29 dB below the main sound (click / splice / thump)
    - small blip at 391 ms, only in this copy: +8 dB jump in 100-200 Hz, 21 dB below the main sound (click / splice / thump)
    - time-resolved agreement: attack 0.94, tail 0.94, weakest 0.86 at 518 ms
- Source lead checked: Checked every sample of the SC-88-based banks of Ganbaru Watashi no Kakei Diary and SpongeBob's Atlantis SquarePantis (which hold SBM's kick, snare and flute) against this sample: no copy (all different recordings), so it is not one of those SC-88 tones.
- Source lead checked: The regular corpus scan could not see this recording: it only searched alignments where a copy starts at or before SBM's sample (every copy starts ~5 ms later), with the middle window off it missed copies shorter than ~0.6 s, and for a cymbal whose energy reaches SBM's Nyquist a half-sample misalignment alone dropped a true copy from 0.91 to 0.61-0.68. hatscan.py fixes all three (front zero-padding, middle window, best of 4 sub-sample phases, gate 0.5 - unrelated cymbals reach 0.48, noise 0.36) and was run over the 880 archives the sheet credits with a kit / hi-hat / cymbal plus every Tecmo game.
- Earliest firm copy outside the GAX games: **Gallop Racer (Arcade)(1996)(-)(Tecmo)[PS1]** (PS1, 1996) - `00_Vab.psflib@6a020` - same recording, with differences; fine detail 0.933 (high-pass 0.933), fit 9.8 dB, attack 0.94, tail 0.94
- Ear-to-ear closest copy: **Gallop Racer (Arcade)(1996)(-)(Tecmo)[PS1]** (PS1, 1996) - `00_Vab.psflib@6a020` - same recording, with differences; fine detail 0.933 (high-pass 0.933), fit 9.8 dB, attack 0.94, tail 0.94
- Highest-fidelity copy (closest to the unaltered original): **Gallop Racer (Arcade)(1996)(-)(Tecmo)[PS1]** (PS1, 1996) - `00_Vab.psflib@6a020` - same recording, with differences; fine detail 0.933 (high-pass 0.933), fit 9.8 dB, attack 0.94, tail 0.94; content to ~7212 Hz
  - What SBM's version has that this copy does not (the effects / edits):
    - resampled: SBM stores the sound with 0.244x the samples of this copy (downsampled, 4.1x fewer samples), polarity inverted
    - band limit: SBM keeps only up to ~1758 Hz; this copy has content up to ~7212 Hz (everything above 1758 Hz removed by the downsampling / low-pass)
    - bit depth: this copy has ~16-bit resolution; SBM is 8-bit (quantisation noise ~40 dB below the signal)
    - EQ (SBM relative to this copy, per octave band): 55 Hz -16 dB, 110 Hz -13 dB, 220 Hz +0 dB, 440 Hz +2 dB, 880 Hz +1 dB
    - volume: first ~60 ms of SBM is -3 dB quieter (softened attack / fade-in)
    - volume: SBM fades out by -5 dB towards the end (fade-out added or faster decay)
    - length: SBM is cut at 606 ms; this copy runs 1572 ms (SBM truncated)
    - leftover is noise-like (flat spectrum): added noise, dither or heavier quantisation
    - small blip at 400 ms, only in SBM: +9 dB jump in 50-100 Hz, 34 dB below the main sound (click / splice / thump)
    - small blip at 91 ms, only in SBM: +9 dB jump in 50-100 Hz, 30 dB below the main sound (click / splice / thump)
    - small blip at 291 ms, only in SBM: +8 dB jump in 50-100 Hz, 29 dB below the main sound (click / splice / thump)
    - small blip at 391 ms, only in this copy: +8 dB jump in 100-200 Hz, 21 dB below the main sound (click / splice / thump)
    - time-resolved agreement: attack 0.94, tail 0.94, weakest 0.86 at 518 ms

## 3 Choir Organ 2
SBM: 8-bit, 3516 Hz, 1591 ms, pitched (f0 167.9 Hz).
- **Preset (Every Path Ever style): Organ -> Voice / Choir Organ -> Pad-like | Choir Organ 2**
  - Sustained organ-voice tone, stored at E3 +32 cents (168 Hz), 1.59 s. Slow fade-in: the level keeps rising until 571 ms, then hardly decays (-1.8 dB/s) and is cut while sounding (-10 dB at the end). Fundamental and octave are equally strong (0 / -1 dB), the 3rd harmonic is a deep notch (-23 dB), the 4th comes back (-10 dB): an octave-heavy, hollow, flute-and-voice organ colour. Light 6.6 Hz vibrato (+-10 cents), little noise (3.5%).
Corpus candidates checked: 263 (different recording 263); GAX-engine games checked: 1.
- **Same file, byte for byte, in earlier GBA games** (SBM re-uses this audio team's sample library; the GSF rips zero-fill sample tails the game never plays, so only the surviving bytes can be compared, and every one is equal): SpongeBob SquarePants - Battle for Bikini Bottom (2003-10-31)
- Same file re-used later in: SpongeBob SquarePants - Lights, Camera, Pants! (2005-10)
- Source lead checked: Low-gate search (after a true Choir Organ copy was found scoring only 0.56-0.62 in the scan): all 700 games the VGM Sound Sources sheet credits with any choir/voice/organ program, plus every syn Sophia/Suzak game, re-scanned at gate 0.5 for this sample; the best 111 candidates and every syn Sophia/Suzak sample were deep-checked - all different recordings. No copy of Choir Organ 2 exists in the corpora searched, even though its sibling Choir Organ (#7) is in the syn Sophia/Suzak bank.
- Source lead checked: Same JD-990 "Choir Organ" / "Org Vox" lead as #7: no Wave Race 64 sample is the same recording (best fine detail 0.28).
- Source lead checked: Checked every sample of the SC-88-based banks of Ganbaru Watashi no Kakei Diary and SpongeBob's Atlantis SquarePantis (which hold SBM's kick, snare and flute) against this sample: no copy (all different recordings), so it is not one of those SC-88 tones.
- **No copy of the same recording found** in any corpus.
- Closest waveform among the candidates: **Devil Summoner - Soul Hackers** (PS1, 1999-04-08) - `235a Urabe Battle [SOUND_0052].psf@13b3d0` - different recording; fine detail 0.017 (high-pass 0.523, noise/breath part 0.017), fit 3.6 dB, attack 0.25, tail 0.6
- The top 6 closest-sounding candidates were also run through the full comparison: none is the same recording (fine detail does not line up), so they are different recordings that sound alike.
- Closest-sounding recording, full breakdown: **Fossil Fighters - Champions [Super Kaseki Horider]** (NDS, 2010-11-18) - `swar@d3339c#12` - different recording; fine detail -0.006 (high-pass 0.317, noise/breath part -0.006), fit 2.9 dB, attack 0.0, tail 0.38; sounds-alike distance 7.87
    - resampled: SBM stores the sound with 0.250x the samples of this copy (downsampled, 4.0x fewer samples), polarity inverted
    - band limit: SBM keeps only up to ~1682 Hz; this copy has content up to ~2376 Hz (everything above 1682 Hz removed by the downsampling / low-pass)
    - bit depth: this copy has ~16-bit resolution; SBM is 8-bit (quantisation noise ~42 dB below the signal)
    - EQ (SBM relative to this copy, per octave band): 55 Hz -2 dB, 110 Hz +0 dB, 220 Hz +13 dB, 440 Hz +10 dB, 880 Hz -4 dB
    - volume: first ~60 ms of SBM is -24 dB quieter (softened attack / fade-in)
    - volume: SBM fades out by -24 dB towards the end (fade-out added or faster decay)
    - attack time: SBM 548 ms vs this copy 80 ms
    - decay: SBM -2 dB/s vs this copy -403 dB/s
- Closest-sounding recordings (spectral shape + volume envelope, any playback rate):
    - SpongeBob SquarePants - Battle for Bikini Bottom `5b6ae48f791b` (earliest 2003-10-31, in 2 rips) - spectrum off by 0.01 dB, envelope off by 0.29 dB, at x1.00 of its stored rate
    - Madagascar `a6ed53f42782` (earliest 9999, in 4 rips) - spectrum off by 6.53 dB, envelope off by 2.2 dB, at x2.00 of its stored rate
    - f/Fossil Fighters - Champions [Super Kaseki Horider] (2010-11-18)(Red) `swar@d3339c#12` (earliest 2010-11-18) - spectrum off by 6.94 dB, envelope off by 1.87 dB, at x4.00 of its stored rate
    - d/Dengeki PS Disc 04 (1997)(-)(Media Works)[PS1].7z `PD2bgm8.psf@45030` (earliest 1997) - spectrum off by 7.05 dB, envelope off by 2.07 dB, at x1.59 of its stored rate
    - f/Final Fantasy X-2 (2003-03-13)(Square)[PS2].7z `104a Yuna's Theme.psf2@96fb0` (earliest 2003-03-13) - spectrum off by 6.88 dB, envelope off by 2.44 dB, at x1.59 of its stored rate

## 4 Synth Bass
SBM: 8-bit, 3516 Hz, 687 ms, pitched (f0 226.8 Hz).
- **Preset (Every Path Ever style): Bass -> Synth Bass -> FX / pitch-drop | Synth Bass**
  - A synth bass with a strong downward pitch glide: the measured pitch falls by ~8.4 semitones from the first to the last quarter of its 687 ms, so it reads as a 'drop'/zap bass rather than a steady note (the stored root, A#3 -48 cents by median, is not meaningful for such a sweep). Fast 37 ms attack, near-constant level (-1.5 dB/s), centroid 124 Hz, and a strong 9.7 Hz amplitude modulation (~12 dB) on top - a pulsing, sweeping electronic bass.
Corpus candidates checked: 649 (different recording 649); GAX-engine games checked: 1.
- **Same file, byte for byte, in earlier GBA games** (SBM re-uses this audio team's sample library; the GSF rips zero-fill sample tails the game never plays, so only the surviving bytes can be compared, and every one is equal): SpongeBob SquarePants - Battle for Bikini Bottom (2003-10-31)
- Same file re-used later in: SpongeBob SquarePants - Lights, Camera, Pants! (2005-10)
- Source lead checked: Checked every sample of the SC-88-based banks of Ganbaru Watashi no Kakei Diary and SpongeBob's Atlantis SquarePantis (which hold SBM's kick, snare and flute) against this sample: no copy (all different recordings), so it is not one of those SC-88 tones.
- Source lead checked: Low-gate (0.5) padded re-scan of the 917 credited games for targets 1,4,5,6,12,13,20,22,23 (hits_low9): the top 25 unchecked archives per target (200 deep checks) are all different recordings; target 22 had no hit.
- **No copy of the same recording found** in any corpus.
- Closest waveform among the candidates: **Legend of Zelda, The - Phantom Hourglass [Zelda no Densetsu - Mugen no Sunadokei]** (NDS, 2007-06-23) - `swar@154ef0#369` - different recording; fine detail 0.103 (high-pass 0.288, noise/breath part 0.103), fit 6.7 dB, attack 0.44, tail 0.36
- The top 7 closest-sounding candidates were also run through the full comparison: none is the same recording (fine detail does not line up), so they are different recordings that sound alike.
- Closest-sounding recording, full breakdown: **Persona 2 - Eternal Punishment [Persona 2 - Batsu]** (PS1, 2000-06-29) - `110 Boss Battle.psf@124cb0` - different recording; fine detail -0.005 (high-pass 0.075, noise/breath part -0.005), fit 3.8 dB, attack 0.04, tail 0.11; sounds-alike distance 9.23
    - resampled: SBM stores the sound with 1.004x the samples of this copy (same sample count)
    - bit depth: this copy has ~16-bit resolution; SBM is 8-bit (quantisation noise ~40 dB below the signal)
    - EQ (SBM relative to this copy, per octave band): 55 Hz +13 dB, 110 Hz +0 dB, 220 Hz +5 dB, 440 Hz -1 dB, 880 Hz -2 dB
    - volume: first ~60 ms of SBM is +4 dB louder than the rest relative to this copy (attack boosted / compressed tail)
    - length: SBM is cut at 687 ms; this copy runs 2943 ms (SBM truncated)
    - event at 0-0 ms: only in SBM sample (leftover 64% of the sound there, centred ~775 Hz)
    - event at 30-36 ms: only in SBM sample (leftover 62% of the sound there, centred ~641 Hz)
    - event at 78-78 ms: only in SBM sample (leftover 90% of the sound there, centred ~519 Hz)
- Closest-sounding recordings (spectral shape + volume envelope, any playback rate):
    - Extreme Skate Adventure `1217027cd055` (earliest 2003-08) - spectrum off by 2.86 dB, envelope off by 0.36 dB, at x1.00 of its stored rate
    - p/Persona 2 - Eternal Punishment [Persona 2 - Batsu] (2000-06-29)(Atlu `110 Boss Battle.psf@124cb0` (earliest 2000-06-29) - spectrum off by 6.78 dB, envelope off by 4.89 dB, at x1.00 of its stored rate
    - m/Miami Law [Miami Crisis] (2009-06-09)(-)(Hudson)[NDS].7z `swar@86f19c#7` (earliest 2009-06-09) - spectrum off by 8.0 dB, envelope off by 3.51 dB, at x0.97 of its stored rate
    - n/Nakayoshi All Stars - Mezase Gakuen Idol (2008-12-18)(-)(Creative Co `swar@111d88#23` (earliest 2008-12-18) - spectrum off by 8.37 dB, envelope off by 2.8 dB, at x0.59 of its stored rate
    - p/Persona 2 - Eternal Punishment [Persona 2 - Batsu] (2000-06-29)(Atlu `229d Others Mix 3-4 - Kashihara.psf@1296` (earliest 1999-06-24, in 2 rips) - spectrum off by 7.93 dB, envelope off by 3.74 dB, at x1.00 of its stored rate

## 5 Synth Bass 2
SBM: 8-bit, 3516 Hz, 1522 ms, pitched (f0 41.7 Hz).
- **Preset (Every Path Ever style): Bass -> Synth Bass -> Analog (saw, slightly filtered) | Synth Bass 2**
  - Low saw-type synth bass, stored at E1 +22 cents (41.7 Hz), 1.52 s. Quick 20 ms attack, slow decay (-4.5 dB/s). Harmonics fall steadily (0, -8, -14, -18, -17, -24 dB ...), the classic sawtooth slope with a gentle low-pass, slightly odd-heavy (+4.8 dB). A deep 7.5 Hz pulsing of ~19 dB runs through the sustain - the beating of detuned oscillators or a fast LFO on the amplifier.
Corpus candidates checked: 662 (different recording 662); GAX-engine games checked: 0.
- **Same file, byte for byte, in earlier GBA games** (SBM re-uses this audio team's sample library; the GSF rips zero-fill sample tails the game never plays, so only the surviving bytes can be compared, and every one is equal): SpongeBob SquarePants - Battle for Bikini Bottom (2003-10-31)
- Same file re-used later in: SpongeBob SquarePants - Lights, Camera, Pants! (2005-10)
- Source lead checked: Checked every sample of the SC-88-based banks of Ganbaru Watashi no Kakei Diary and SpongeBob's Atlantis SquarePantis (which hold SBM's kick, snare and flute) against this sample: no copy (all different recordings), so it is not one of those SC-88 tones.
- Source lead checked: Low-gate (0.5) padded re-scan of the 917 credited games for targets 1,4,5,6,12,13,20,22,23 (hits_low9): the top 25 unchecked archives per target (200 deep checks) are all different recordings; target 22 had no hit.
- **No copy of the same recording found** in any corpus.
- Closest waveform among the candidates: **BB Ball** (GBA, 2004-06-24) - `mp@78cbc` - different recording; fine detail 0.179 (high-pass 0.781, noise/breath part 0.179), fit 6.2 dB, attack 0.64, tail 0.81
- The top 8 closest-sounding candidates were also run through the full comparison: none is the same recording (fine detail does not line up), so they are different recordings that sound alike.
- Closest-sounding recording, full breakdown: **Trace Memory [Another Code - Futatsu no Kioku] [Another Code - Two Memories]** (NDS, 2005-02-24) - `swar@2d315c#22` - different recording; fine detail 0.270 (high-pass -0.010, noise/breath part 0.270), fit 3.7 dB, attack 0.14, tail -0.0; sounds-alike distance 9.45
    - resampled: SBM stores the sound with 0.866x the samples of this copy (downsampled, 1.2x fewer samples), polarity inverted
    - this copy is duller than SBM (content only to ~1419 Hz vs SBM ~1740 Hz) - it is a more degraded copy, not the source of SBM's version
    - bit depth: this copy has ~16-bit resolution; SBM is 8-bit (quantisation noise ~42 dB below the signal)
    - EQ (SBM relative to this copy, per octave band): 55 Hz +0 dB, 110 Hz +2 dB, 220 Hz -6 dB, 440 Hz -2 dB, 880 Hz +11 dB
    - volume: first ~60 ms of SBM is -16 dB quieter (softened attack / fade-in)
    - attack time: SBM 10 ms vs this copy 40 ms
    - length: SBM is cut at 1522 ms; this copy runs 7805 ms (SBM truncated)
    - event at 0-18 ms: differs in both (leftover 257% of the sound there, centred ~387 Hz)
- Closest-sounding recordings (spectral shape + volume envelope, any playback rate):
    - SpongeBob SquarePants - Lights, Camera, Pants! `de05136af4e1` (earliest 2005-10) - spectrum off by 0.0 dB, envelope off by 0.32 dB, at x1.00 of its stored rate
    - t/Trace Memory [Another Code - Futatsu no Kioku] [Another Code - Two M `swar@2d315c#22` (earliest 2005-02-24) - spectrum off by 7.02 dB, envelope off by 4.87 dB, at x1.16 of its stored rate
    - h/Hot Shots Golf 2 [Minna no Golf 2] [Everybody's Golf 2] (1999-07-29) `F0024.psf@2c930` (earliest 1999-07-29) - spectrum off by 7.06 dB, envelope off by 5.06 dB, at x1.16 of its stored rate
    - m/Magician's Quest - Mysterious Times [Tongari Boushi to Mahou no 365  `swar@48359c#105` (earliest 2008-11-13) - spectrum off by 7.89 dB, envelope off by 3.88 dB, at x0.69 of its stored rate
    - d/Digimon World Championship [Digimon Championship] (2008-02-14)(Epics `swar@5268dc#19` (earliest 2008-02-14) - spectrum off by 7.63 dB, envelope off by 4.5 dB, at x0.56 of its stored rate

## 6 Acoustic Bass
SBM: 8-bit, 3516 Hz, 1650 ms, pitched (f0 83.5 Hz).
- **Preset (Every Path Ever style): Bass -> Acoustic Bass -> Upright, finger | Acoustic Bass**
  - Upright/acoustic bass pluck, stored at E2 +22 cents (83.5 Hz), 1.65 s. Finger pluck peaking at 66 ms, ringing down at -9.3 dB/s. Round and fundamental-heavy: 2nd harmonic at -3 dB, 3rd at -14, 4th at -42 dB (odd harmonics +16 dB over even), perfectly harmonic (partials within 3 cents), no measurable noise; a faint 5.6 Hz pitch movement (+-10 cents).
Corpus candidates checked: 784 (different recording 781, inconclusive 2, same recording, with differences 1); GAX-engine games checked: 5.
- **Same file, byte for byte, in earlier GBA games** (SBM re-uses this audio team's sample library; the GSF rips zero-fill sample tails the game never plays, so only the surviving bytes can be compared, and every one is equal): SpongeBob SquarePants - Battle for Bikini Bottom (2003-10-31)
- Same file re-used later in: SpongeBob SquarePants - Lights, Camera, Pants! (2005-10)
- Source lead checked: Checked every sample of the SC-88-based banks of Ganbaru Watashi no Kakei Diary and SpongeBob's Atlantis SquarePantis (which hold SBM's kick, snare and flute) against this sample: no copy (all different recordings), so it is not one of those SC-88 tones.
- Source lead checked: The finished corpus re-scan surfaced two older candidates, Koukidou Gensou GPM - Gunparade March (PS1, 2000-09-28; noise part 0.78, high-pass 0.77, attack 0.92 / tail 0.86) and Metal Slader Glory: Director's Cut (SNES, 2000-11-29; scan 0.983, high-pass 0.90, noise part 0.71). Not counted as copies: the 16-bit cross-check (deep/xcheck2_6_bass.json) finds them different recordings of each other (-0.09 / -0.08) and of the Yellow Avenger copy, so at least one reaches 0.78 on a different recording. SBM's Acoustic Bass is nearly a pure tone (2nd harmonic -3 dB, 3rd -14 dB, 4th -42 dB), so different plucked basses line up with it; the only reading consistent with all pairs leaves Yellow Avenger (0.83) as the one candidate above this control floor (0.80), and even it agrees with SBM only weakly (high-pass 0.72). No copy of this bass from before SBM's release is established.
- Source lead checked: Low-gate (0.5) padded re-scan of the 917 credited games for targets 1,4,5,6,12,13,20,22,23 (hits_low9): the top 25 unchecked archives per target (200 deep checks) are all different recordings; target 22 had no hit.
- Earliest firm copy outside the GAX games: **SpongeBob SquarePants - The Yellow Avenger** (NDS, 2005-11-07) - `swar@f5a9c#21` - same recording, with differences; fine detail 0.827 (high-pass 0.721, noise/breath part 0.827), fit 13.8 dB, attack 0.93, tail 0.86
- Ear-to-ear closest copy: **SpongeBob SquarePants - The Yellow Avenger** (NDS, 2005-11-07) - `swar@f5a9c#21` - same recording, with differences; fine detail 0.827 (high-pass 0.721, noise/breath part 0.827), fit 13.8 dB, attack 0.93, tail 0.86
- Highest-fidelity copy (closest to the unaltered original): **SpongeBob SquarePants - The Yellow Avenger** (NDS, 2005-11-07) - `swar@f5a9c#21` - same recording, with differences; fine detail 0.827 (high-pass 0.721, noise/breath part 0.827), fit 13.8 dB, attack 0.93, tail 0.86; content to ~2552 Hz
  - What SBM's version has that this copy does not (the effects / edits):
    - resampled: SBM stores the sound with 0.250x the samples of this copy (downsampled, 4.0x fewer samples)
    - band limit: SBM keeps only up to ~1174 Hz; this copy has content up to ~2552 Hz (everything above 1174 Hz removed by the downsampling / low-pass)
    - bit depth: this copy has ~16-bit resolution; SBM is 8-bit (quantisation noise ~40 dB below the signal)
    - EQ (SBM relative to this copy, per octave band): 55 Hz +3 dB, 110 Hz +0 dB, 220 Hz +2 dB, 440 Hz -4 dB, 880 Hz -6 dB
    - volume: SBM fades out by -11 dB towards the end (fade-out added or faster decay)
    - length: SBM is cut at 1650 ms; this copy runs 2207 ms (SBM truncated)
    - leftover is tonal around 164 Hz: harmonic balance / interpolation differences
    - harmonics (SBM minus copy, dB): +0 +0 -2 -7 -11 -14 -14 -10
    - time-resolved agreement: attack 0.93, tail 0.86, weakest 0.75 at 518 ms

## 7 Choir Organ
SBM: 8-bit, 3516 Hz, 1012 ms, pitched (f0 167.0 Hz).
- **Preset (Every Path Ever style): Organ -> Choir Organ / Voice Organ | Choir Organ**
  - Organ-plus-voice tone, stored at E3 +22 cents (167 Hz), 1.01 s. 143 ms swell, then -5.9 dB/s. Harmonics 1-4 are all within 5 dB of each other (even ones strongest) and the 5th drops to -42 dB, a full but band-limited 'aah'-like body. The lower partials are spread +20...+31 cents sharp of exact harmonics and there is a 4.4 Hz, +-30 cent vibrato - an ensemble/chorused voice layer, not a single pipe. Low noise (4.4%).
Corpus candidates checked: 116 (different recording 107, same recording, with differences 4, probably same recording, altered 4, identical 1); GAX-engine games checked: 5.
- **Same file, byte for byte, in earlier GBA games** (SBM re-uses this audio team's sample library; the GSF rips zero-fill sample tails the game never plays, so only the surviving bytes can be compared, and every one is equal): SpongeBob SquarePants - Battle for Bikini Bottom (2003-10-31)
- Same file re-used later in: Scooby-Doo! - Unmasked (2005-09); Chicken Little (2005-10); SpongeBob SquarePants - Lights, Camera, Pants! (2005-10); Wilden Fussball-Kerle, Die - Entscheidung im Teufelstopf (Germany) (2006); Over the Hedge (2006-05); Over the Hedge - Hammy Goes Nuts! (2006-10); Unfabulous (?); Wilden Fussball-Kerle, Die - Gefahr im Wilde Kerle Land (Germany) (?)
- Source lead checked: New copies found (all after SBM; the earliest copy remains ''Butagee'' de Iin Janai, PS1, 1998-02-26, which has no sheet credits): Style Savvy / Style Boutique (NDS, syn Sophia, 2008-10-23; WAVE_BGM sample 74), Umihara Kawase Shun ~second edition~ Kanzenban (NDS, Suzak, 2009-10-29; WAVE_BGM sample 70 - the identical file, waveform 0.97 / noise 0.95 between the two) and Cross Treasures (NDS, syn Sophia, 2009-12-03; closest to SBM: same recording with differences, breath/noise detail 0.90). The copies are 16-bit at about twice SBM's rate (deep/xcheck2_7_choir.json). The scan scored them only 0.56-0.62, below the 0.7 gate used before, which is why they were missed before.
- Source lead checked: Reading: syn Sophia/Suzak's DS bank also holds SBM's SC-88 kick, snare and flute (Ganbaru Watashi no Kakei Diary), so SBM and that bank draw on the same SC-88-derived sample set, and the Choir Organ most likely belongs to it too. The only voice credit on these games is Style Savvy's Roland JV-1080 "Waveform INT-A 238 Syn Vox 2" (no track notes), too weak to name as the source.
- Source lead checked: Not in the originals: Umihara Kawase (SNES, 1994) and Umihara Kawase Shun Second Edition (PS1, 2000) were probed sample by sample - no copy, so the Kanzenban took it from the shared DS bank. The five Suzak GBA games before SBM (Domo-kun no Fushigi TV 2002, SMT Devil Children Puzzle de Call! 2003, F-Zero GP Legend 2003, Kaiketsu Zorori 2004, F-Zero Climax 2004-10-21) hold none of the 13 untraced samples. Not checked: five Domo DSiWare sets (NCSF format) and Tengai Makyou II (no extractable bank).
- Source lead checked: Low-gate re-scan of all 700 choir/voice/organ-credited games found no further copy.
- Earliest firm copy outside the GAX games: **''Butagee'' de Iin Janai** (PS1, 1998-02-26) - `ButageDeIinjyanai_39.psf@70170` - same recording, with differences; fine detail 0.975 (high-pass 0.984, noise/breath part 0.975), fit 17.0 dB, attack 0.98, tail 0.99
  - Earlier, but only partly agreeing (likely the same recording, degraded or edited): **Puyo Puyo Sun 64 [ut]** (N64, 1997-10-31) - `libultra-ram@5fb170` - same recording, with differences (candidate covers 74% of the sample); fine detail 0.887 (high-pass 0.844, noise/breath part 0.887), fit 6.2 dB, attack 0.96, tail 0.76
- Ear-to-ear closest copy: **Seireiki Rayblade** (PS1, 2000-03-23) - `203 Bao atelier.psf@15f740` - identical; fine detail 0.993 (high-pass 0.995, noise/breath part 0.993), fit 23.3 dB, attack 1.0, tail 1.0
- Highest-fidelity copy (closest to the unaltered original): **Captain Tsubasa - Aratanaru Densetsu Joshou** (PS1, 2002-05-16) - `D_BGM_014.psf@2ddf0` - same recording, with differences; fine detail 0.970 (high-pass 0.966, noise/breath part 0.970), fit 15.0 dB, attack 0.96, tail 0.97; content to ~1673 Hz
  - What SBM's version has that this copy does not (the effects / edits):
    - resampled: SBM stores the sound with 0.390x the samples of this copy (downsampled, 2.6x fewer samples), polarity inverted
    - band limit: SBM keeps only up to ~1365 Hz; this copy has content up to ~1673 Hz (everything above 1365 Hz removed by the downsampling / low-pass)
    - bit depth: this copy has ~16-bit resolution; SBM is 8-bit (quantisation noise ~41 dB below the signal)
    - leftover is tonal around 679 Hz: harmonic balance / interpolation differences
    - harmonics (SBM minus copy, dB): +0 +0 +1 +0 -4 -5 -4 -9
    - small blip at 263 ms, only in SBM: +12 dB jump in 50-100 Hz, 29 dB below the main sound (click / splice / thump)
    - time-resolved agreement: attack 0.96, tail 0.97, weakest 0.9 at 597 ms

## 8 Tango Accordion
SBM: 8-bit, 15769 Hz, 317 ms, pitched (f0 749.6 Hz).
- **Preset (Every Path Ever style): Keyboards -> Accordion -> Musette / Tango (bellows reed) | Tango Accordion** - 'Accordion' (#15) is the same sample mapped an octave higher (root 78 instead of 66)
  - Reed accordion, the only high-rate sample in the set: 15,769 Hz, 317 ms, stored at F#5 +22 cents (750 Hz), content up to ~7.5 kHz. Bellows swell of ~100 ms, then a flat sustain (-0.2 dB/s) that is cut while still at full level (-3.8 dB). Bright reed spectrum with harmonics falling slowly and odd ones stronger (+9.6 dB) - the buzzy free-reed sound - and the partials alternate +9 / -16 cents around exact harmonic positions, the trace of two slightly detuned reeds (musette/tango beating). No measurable noise. Source traced: Roland SOUND Canvas SC-88 'SC-88 Map 022 000 Accordion Fr' - a French musette accordion (GM program 22), which is what the detuned-reed beating is; SBM's SoundFont files it under the GM name 'Tango Accordion' (program 24).
Corpus candidates checked: 24 (different recording 14, probably same recording, altered 7, same recording, with differences 3); GAX-engine games checked: 1.
- **Same file, byte for byte, in earlier GBA games** (SBM re-uses this audio team's sample library; the GSF rips zero-fill sample tails the game never plays, so only the surviving bytes can be compared, and every one is equal): SpongeBob SquarePants - Battle for Bikini Bottom (2003-10-31)
- Same file re-used later in: SpongeBob SquarePants - Lights, Camera, Pants! (2005-10); Bibi und Tina - Ferien auf dem Martinshof (Germany) (2005-11); Bibi Blocksberg - Der Magische Hexenkreis (Germany) (2006-09); Sims 2, The - Pets (2006-10); Foster's Home for Imaginary Friends (?)
- **Source product: Roland SOUND Canvas SC-88 (1994) - SC-88 Map -> 022 000 Accordion Fr (SBM's SoundFont calls it "Tango Accordion", the GM name of program 24; the recording is the SC-88's French accordion, program 22)**
  - The VGM Sound Sources sheet credits nintendogs (NDS, 2005-04-21; from Waffles' nintendogs samples sheet) with Roland SOUND Canvas SC-88 "SC-88 Map | 022 000 Accordion Fr" (Shopping theme, Finals Class, Walking The Dog). Its accordion (swar@3b19dc #0, 16-bit) is the same recording as SBM's (fine detail 0.86-0.99 depending on direction; it is a shorter loop, so it covers 76% of SBM's sample).
  - Hi-fi cross-check at 16 bits in a common pitch-normalised frame (xcheck2.py), read over time (xtime.py, agreement per tenth of SBM's sample): SBM, The King of Fighters Kyo (PS1, 1998-08-27), Thousand Arms (PS1, 1998-12-17) and Dokapon DX (PS2, 2004) hold the whole length of SBM's sample - SBM vs Thousand Arms agrees on the reed-beating/noise part at 0.70-0.89 in every tenth and on the waveform at 0.86-0.99. nintendogs, First Kiss Monogatari (PS1, 1998) and Glory of Heracles (NDS, 2008) hold the same recording but their stored sample ends (loops) at 70-80 % of SBM's length: up to that point their waveform agrees with SBM and with Thousand Arms at 0.97-1.00 and the beating/noise part at 0.5-0.9; past it there is nothing to compare, which is what pulled their whole-sample scores down (0.10-0.53). (An earlier cross-check that reported 0.98-0.99 'identical' for these pairs used a wrong comparison window and is superseded.)
  - The SC-88 Pro accordion in Ganbaru Watashi no Kakei Diary is a different recording, so (as with the flute) the source is the SC-88 map tone specifically, not the SC-88 Pro's own accordion.
  - Every Path Ever: Roland SOUND Canvas SC-88 (1994), "SC-88 Map | 022 000 Accordion Fr" (also reproduced on the SC-88 Pro / SC-8820 / SC-8850 / SOUND Canvas VA under "SC-88 Map"). Released before the earliest game copy found (The King of Fighters Kyo, 1998-08-27). The SC-55 (1991) has a tone of the same name; whether its sample is this recording is not verified here.
  - Effects SBM added relative to the source product's own copy (Thousand Arms, 18676 Hz content, 16-bit):
    - resampled: SBM stores the sound with 0.420x the samples of this copy (downsampled, 2.4x fewer samples)
    - band limit: SBM keeps only up to ~7577 Hz; this copy has content up to ~18676 Hz (everything above 7577 Hz removed by the downsampling / low-pass)
    - bit depth: this copy has ~16-bit resolution; SBM is 8-bit (quantisation noise ~43 dB below the signal)
    - EQ (SBM relative to this copy, per octave band): 55 Hz -1 dB, 110 Hz -1 dB, 220 Hz +0 dB, 440 Hz +1 dB, 880 Hz +7 dB, 1760 Hz +0 dB, 3520 Hz +6 dB, 7040 Hz -1 dB
    - attack time: SBM 90 ms vs this copy 10 ms
    - length: SBM is cut at 317 ms; this copy runs 901 ms (SBM truncated)
    - leftover is tonal around 5205 Hz: harmonic balance / interpolation differences
    - small blip at 146 ms, only in SBM: +10 dB jump in 50-100 Hz, 48 dB below the main sound (click / splice / thump)
    - small blip at 24 ms, only in SBM: +9 dB jump in 100-200 Hz, 200-400 Hz, 53 dB below the main sound (click / splice / thump)
    - time-resolved agreement: attack 0.99, tail 0.96, weakest 0.88 at 280 ms
- Source lead checked: The home-console Lights, Camera, Pants! is credited with Northstar Productions Global Instruments Vol. 1 "ETH:Accordion -> ACC:Accord.OutM*" for its own accordion (not in the corpora, not compared); that is a different game version and does not affect the SC-88 attribution of this GBA sample.
- Earliest firm copy outside the GAX games: **King of Fighters Kyo, The** (PS1, 1998-08-27) - `034 Korea Team Theme.psf@58f60` - same recording, with differences; fine detail 0.834 (high-pass 0.897, noise/breath part 0.834), fit 12.5 dB, attack 0.94, tail 0.87
- Ear-to-ear closest copy: **Thousand Arms** (PS1, 1998-12-17) - `34 Kyleen's Theme - Rondo of Deception.psf@4ca70` - same recording, with differences; fine detail 0.886 (high-pass 0.967, noise/breath part 0.886), fit 14.5 dB, attack 0.99, tail 0.96
- Highest-fidelity copy (closest to the unaltered original): **Thousand Arms** (PS1, 1998-12-17) - `34 Kyleen's Theme - Rondo of Deception.psf@4ca70` - same recording, with differences; fine detail 0.886 (high-pass 0.967, noise/breath part 0.886), fit 14.5 dB, attack 0.99, tail 0.96; content to ~18676 Hz
  - What SBM's version has that this copy does not (the effects / edits):
    - resampled: SBM stores the sound with 0.420x the samples of this copy (downsampled, 2.4x fewer samples)
    - band limit: SBM keeps only up to ~7577 Hz; this copy has content up to ~18676 Hz (everything above 7577 Hz removed by the downsampling / low-pass)
    - bit depth: this copy has ~16-bit resolution; SBM is 8-bit (quantisation noise ~43 dB below the signal)
    - EQ (SBM relative to this copy, per octave band): 55 Hz -1 dB, 110 Hz -1 dB, 220 Hz +0 dB, 440 Hz +1 dB, 880 Hz +7 dB, 1760 Hz +0 dB, 3520 Hz +6 dB, 7040 Hz -1 dB
    - attack time: SBM 90 ms vs this copy 10 ms
    - length: SBM is cut at 317 ms; this copy runs 901 ms (SBM truncated)
    - leftover is tonal around 5205 Hz: harmonic balance / interpolation differences
    - small blip at 146 ms, only in SBM: +10 dB jump in 50-100 Hz, 48 dB below the main sound (click / splice / thump)
    - small blip at 24 ms, only in SBM: +9 dB jump in 100-200 Hz, 200-400 Hz, 53 dB below the main sound (click / splice / thump)
    - time-resolved agreement: attack 0.99, tail 0.96, weakest 0.88 at 280 ms

## 9 Hi-Hat
SBM: 8-bit, 3516 Hz, 808 ms, unpitched.
- **Preset (Every Path Ever style): Drums -> Hi-Hats -> Open Hi-Hat (acoustic) | mapped as Closed Hi-Hat (GM key 42); source: KORG TRINITY Drum Kits -> 004 !{Mega-Mix}! Kit (Program A040), open hi-hat**
  - An acoustic open hi-hat, not a closed one: the 16-bit copies hold it at 1.4-1.6 s and Tecmo's Gallop Racer kit plays it on GM key 46 (Open Hi-Hat). SBM keeps 808 ms of it: a stick attack, a level peak at ~90 ms, then a smooth noise decay of about -21 dB/s to -36 dB, cut with a short fade. Noise-like (flatness 0.35), centroid 1.16 kHz, filling the band to SBM's 1758 Hz limit; the 16-bit copies show the full cymbal wash up to their own band (to ~7 kHz in SBM's pitch frame), with the energy above ~250 Hz and a cluster of metallic peaks at 500 Hz-1.3 kHz in SBM's frame. SBM maps it to F#2 (GM Closed Hi-Hat), so in SBM's kit it plays a long open hat where a closed one is usual; its tail is re-used as the Ride Cymbal (#2). Source: the open hi-hat of the KORG TRINITY (1995) !{Mega-Mix}! Kit - see the source section.
Corpus candidates checked: 24 (different recording 11, probably same recording, altered 11, same recording, with differences 2); GAX-engine games checked: 0.
- Same file re-used later in: SpongeBob SquarePants - Lights, Camera, Pants! (2005-10)
- The Ride Cymbal (#2) is this same sample played from ~202 ms. No copy reaches the 'firm' attack line only because of SBM's own ~5.5 ms lead-in (a Nyquist-rate ring before the hit that none of the 12 copies has; see the source section): every copy's attack score sits at 0.86-0.87 for that reason, and past it they agree through the whole sound (tail 0.92-0.93).
- **Source product: KORG TRINITY (1995) - drum kit "004 !{Mega-Mix}! Kit" (Program A040 !{Mega-Mix}! Kit), its open hi-hat (one of the TRINITY drumsamples "H.Hat 1/2-Open 1/2") - Drum Kits -> 004 !{Mega-Mix}! Kit / Programs -> Bank A -> A040 !{Mega-Mix}! Kit**
  - Confidence: firm on the recording (12 games, 6 platforms, all the same recording as SBM's and as each other at 16 bits); the product rests on the sheet's credits of three Korg instruments that share the TRINITY drum ROM - which of the kit's open-hat drumsamples it is cannot be told without the instrument itself.
  - Found by a targeted re-scan (hatscan.py) after the regular scan turned out to be blind to it: Gallop Racer (Tecmo, arcade on Sony's PlayStation-based board, September 1996) holds a 16-bit, 1.57 s copy - same recording as SBM's Hi-Hat (high-pass detail 0.90) and, from ~202 ms on, as SBM's Ride (0.93). Tecmo's drum program maps it to GM key 46, Open Hi-Hat, next to a kick (36), snare (38), closed hat (42) and crash (49) - so SBM's 'Hi-Hat' is an open hi-hat and its 'Ride' is that open hat's decay.
  - The same recording in 11 more games, all deep-checked: Click Medic (PS1, 1999), Final Fantasy X-2 (PS2, 2003; two samples), Sonic Battle (GBA, 2003) and Sonic Advance 3 (GBA, 2004; byte-identical to Sonic Battle's), Kirby & The Amazing Mirror (GBA, 2004), Puzzle Bobble DS (2005), Bomberman Land Touch! (2006), Contra 4 (2007), Tecmo's DS Yamamura Misa Suspense (2008) and Sonic & Sega All-Stars Racing (DS, 2010). Pairwise at 16 bits in a common frame (deep/xcheck2_9_hat.json) the hi-fi copies agree with each other at 0.67-0.92 on the high-passed waveform over shared bands up to 6.9 kHz.
  - Contributor technique: the VGM Sound Sources sheet credits Click Medic with KORG TRINITY Pro "A040 !{Mega-Mix}! Kit" (on its sequenced tracks; the other credited kit, B072 Orch/Ethnic, is only on the opening FMV), Sonic Advance 3 with KORG TR-Rack (the TRINITY's rack version) "A072 Percussion Kit", and Final Fantasy X-2 with KORG TRITON "A116 Orchestra&Ethnic" (cymbals) - three Korg instruments that share the TRINITY drum samples. Sonic Advance (2001) is credited with the same Mega-Mix kit; its rip has no copy the scan can detect (it likely does not use the open hat).
  - Not an older Korg hat: games the sheet credits with earlier Korg kits hold no copy - M1 '88 DRUM KIT' (Super Godzilla), 01/W 'A09 Total Kit' / 'A29 Dance Kit' (Mega Man X, Yoshi's Cookie, Yoshi's Safari, Cosmo Gang the Puzzle, Super Ghouls'n Ghosts, Knuckles' Chaotix, Sonic 3 & Knuckles), 01R/W 'B29 Percussion' (Front Mission, Live A Live, Bahamut Lagoon), T2 'Drum Kit 2' (Mega Man X2), X3 'Total Kit' / 'ProducrKit' / 'GM Kit' (Super Smash Bros.) and X5D kits (Sugoi Hebereke); nor TRINITY 'A008 Standard Kit' (ChuChu Rocket!).
  - Not taken from any of the games: SBM's sample has ~5.5 ms before the hit that none of the 12 copies has - in every copy the sound starts at 5.6-7.3 ms of SBM's time, so the instruments' sample starts there. That lead-in alternates sign every sample (a ring at SBM's Nyquist frequency): its shape is what a brick-wall low-pass puts in front of a sharp attack (correlation 0.89 with one applied to Gallop Racer's copy), but ~22 dB louder than such a filter alone leaves - consistent with the heavy compression / make-up gain SBM also shows as a softened attack and a slower decay. SBM is also longer than the 8-bit GBA copies (Sonic Battle / Sonic Advance 3 stop at 82%).
  - Every Path Ever lists KORG TRINITY (released 1995) "Drum Kits -> 004 !{Mega-Mix}! Kit" and "Programs -> Bank A -> A040 !{Mega-Mix}! Kit" (the same kit also in TR-Rack 1997 and the 2025 KORG Collection TRINITY), with the acoustic open hats in "Drumsamples" (069 H.Hat 1-Open 1, 070 H.Hat 1-Open 2, 075 H.Hat 2-Open 1, 076 H.Hat 2-Open 2). Released before the earliest copy found, Gallop Racer (arcade, September 1996).
  - Effects SBM added relative to the source product's own copy (Gallop Racer (Arcade)(1996)(-)(Tecmo)[PS1], 7212 Hz content, 16-bit):
    - resampled: SBM stores the sound with 0.244x the samples of this copy (downsampled, 4.1x fewer samples), polarity inverted
    - band limit: SBM keeps only up to ~1758 Hz; this copy has content up to ~7212 Hz (everything above 1758 Hz removed by the downsampling / low-pass)
    - bit depth: this copy has ~16-bit resolution; SBM is 8-bit (quantisation noise ~39 dB below the signal)
    - EQ (SBM relative to this copy, per octave band): 55 Hz -12 dB, 110 Hz -12 dB, 220 Hz +0 dB, 440 Hz +2 dB, 880 Hz +1 dB
    - volume: first ~60 ms of SBM is -5 dB quieter (softened attack / fade-in)
    - volume: SBM fades out by -4 dB towards the end (fade-out added or faster decay)
    - length: SBM is cut at 808 ms; this copy runs 1572 ms (SBM truncated)
    - event at 0-0 ms: only in SBM sample (leftover 95% of the sound there, centred ~1275 Hz)
    - event at 36-36 ms: differs in both (leftover 60% of the sound there, centred ~1147 Hz)
    - event at 72-72 ms: differs in both (leftover 64% of the sound there, centred ~1110 Hz)
    - leftover is noise-like (flat spectrum): added noise, dither or heavier quantisation
    - small blip at 664 ms, only in this copy: +9 dB jump in 50-100 Hz, 26 dB below the main sound (click / splice / thump)
    - small blip at 127 ms, only in this copy: +8 dB jump in 100-200 Hz, 50-100 Hz, 21 dB below the main sound (click / splice / thump)
    - small blip at 491 ms, only in SBM: +8 dB jump in 50-100 Hz, 31 dB below the main sound (click / splice / thump)
    - time-resolved agreement: attack 0.87, tail 0.93, weakest 0.85 at 0 ms
- Source lead checked: Checked every sample of the SC-88-based banks of Ganbaru Watashi no Kakei Diary and SpongeBob's Atlantis SquarePantis (which hold SBM's kick, snare and flute) against this sample: no copy (all different recordings), so it is not one of those SC-88 tones.
- Source lead checked: The regular corpus scan could not see this recording: it only searched alignments where a copy starts at or before SBM's sample (every copy starts ~5 ms later), with the middle window off it missed copies shorter than ~0.6 s, and for a cymbal whose energy reaches SBM's Nyquist a half-sample misalignment alone dropped a true copy from 0.91 to 0.61-0.68. hatscan.py fixes all three (front zero-padding, middle window, best of 4 sub-sample phases, gate 0.5 - unrelated cymbals reach 0.48, noise 0.36) and was run over the 880 archives the sheet credits with a kit / hi-hat / cymbal plus every Tecmo game.
- Only partial agreement found (no copy agrees through the whole sound): **Gallop Racer (Arcade)(1996)(-)(Tecmo)[PS1]** (PS1, 1996) - `00_Vab.psflib@6a020` - same recording, with differences; fine detail 0.899 (high-pass 0.899), fit 8.6 dB, attack 0.87, tail 0.93
    - resampled: SBM stores the sound with 0.244x the samples of this copy (downsampled, 4.1x fewer samples), polarity inverted
    - band limit: SBM keeps only up to ~1758 Hz; this copy has content up to ~7212 Hz (everything above 1758 Hz removed by the downsampling / low-pass)
    - bit depth: this copy has ~16-bit resolution; SBM is 8-bit (quantisation noise ~39 dB below the signal)
    - EQ (SBM relative to this copy, per octave band): 55 Hz -12 dB, 110 Hz -12 dB, 220 Hz +0 dB, 440 Hz +2 dB, 880 Hz +1 dB
    - volume: first ~60 ms of SBM is -5 dB quieter (softened attack / fade-in)
    - volume: SBM fades out by -4 dB towards the end (fade-out added or faster decay)
    - length: SBM is cut at 808 ms; this copy runs 1572 ms (SBM truncated)
    - event at 0-0 ms: only in SBM sample (leftover 95% of the sound there, centred ~1275 Hz)
    - event at 36-36 ms: differs in both (leftover 60% of the sound there, centred ~1147 Hz)
    - event at 72-72 ms: differs in both (leftover 64% of the sound there, centred ~1110 Hz)
    - leftover is noise-like (flat spectrum): added noise, dither or heavier quantisation
    - small blip at 664 ms, only in this copy: +9 dB jump in 50-100 Hz, 26 dB below the main sound (click / splice / thump)
    - small blip at 127 ms, only in this copy: +8 dB jump in 100-200 Hz, 50-100 Hz, 21 dB below the main sound (click / splice / thump)
    - small blip at 491 ms, only in SBM: +8 dB jump in 50-100 Hz, 31 dB below the main sound (click / splice / thump)
    - time-resolved agreement: attack 0.87, tail 0.93, weakest 0.85 at 0 ms
- Closest waveform among the candidates: **Gallop Racer (Arcade)(1996)(-)(Tecmo)[PS1]** (PS1, 1996) - `00_Vab.psflib@6a020` - same recording, with differences; fine detail 0.899 (high-pass 0.899), fit 8.6 dB, attack 0.87, tail 0.93
- The top 7 closest-sounding candidates were also run through the full comparison: none is the same recording (fine detail does not line up), so they are different recordings that sound alike.
- Closest-sounding recording, full breakdown: **Sonic Advance 3** (GBA, 2004-06-07) - `mp@19321c` - different recording; fine detail 0.204 (high-pass 0.204), fit 0.4 dB, attack 0.41, tail 0.16; sounds-alike distance 6.94
    - resampled: SBM stores the sound with 3.575x the samples of this copy (upsampled)
    - this copy is duller than SBM (content only to ~491 Hz vs SBM ~1758 Hz) - it is a more degraded copy, not the source of SBM's version
    - EQ (SBM relative to this copy, per octave band): 55 Hz -3 dB, 110 Hz +3 dB, 220 Hz -5 dB, 440 Hz +11 dB
    - volume: first ~60 ms of SBM is +9 dB louder than the rest relative to this copy (attack boosted / compressed tail)
    - volume: SBM fades out by -22 dB towards the end (fade-out added or faster decay)
    - attack time: SBM 30 ms vs this copy 0 ms
    - decay: SBM -24 dB/s vs this copy -2 dB/s
    - length: SBM is cut at 808 ms; this copy runs 20822 ms (SBM truncated)
- Closest-sounding recordings (spectral shape + volume envelope, any playback rate):
    - SpongeBob SquarePants - Lights, Camera, Pants! `b32c7ab30739` (earliest 2005-10) - spectrum off by 0.01 dB, envelope off by 4.09 dB, at x1.00 of its stored rate
    - s/Sonic Advance 3 (2004-06-07)(Dimps)(THQ)[GBA].7z `mp@19321c` (earliest 2004-06-07) - spectrum off by 5.73 dB, envelope off by 2.41 dB, at x0.27 of its stored rate
    - b/Blue Dragon - Awakened Shadow [Blue Dragon - Ikai no Kyoujuu] (2009- `swar@6b305c#14` (earliest 2009-10-08) - spectrum off by 5.3 dB, envelope off by 3.64 dB, at x0.26 of its stored rate
    - s/Super Robot Taisen F Kanketsu-hen (1999-04-15)(Winkysoft)(Banpresto) `srwf003.PSF@128340` (earliest 1999-04-15) - spectrum off by 6.13 dB, envelope off by 2.59 dB, at x0.27 of its stored rate
    - l/Love Plus+ (2010-06-24)(-)(Konami)[NDS].7z `swar@80a69c#426` (earliest 2010-06-24) - spectrum off by 6.33 dB, envelope off by 2.35 dB, at x4.00 of its stored rate

## 10 Clap
SBM: 8-bit, 3516 Hz, 774 ms, unpitched.
- **Preset (Every Path Ever style): Drums -> Claps -> Hand Clap | Hand Clap (GM key 39); source: Roland SOUND Canvas SC-88 "SC-88 Map -> Drum Set -> 001 STANDARD 1", note 39 Hand Clap (possibly already in the SC-55 STANDARD kit)**
  - Hand clap, 774 ms, noise-like (flatness 0.31) but dark for a clap (centroid 268 Hz, 85% of the energy below 550 Hz) - it has been low-passed. Peak at 35 ms, fast -38 dB/s decay; a ~10 Hz ripple in the level points to the several hits that make up a clap. Mapped to D#2.
Corpus candidates checked: 124 (different recording 119, same recording, with differences 5); GAX-engine games checked: 1.
- Same file re-used later in: SpongeBob SquarePants - Lights, Camera, Pants! (2005-10)
- **Source product: Roland SOUND Canvas SC-88 (1994) - the Hand Clap (note 39, D#2) of the drum set "001 STANDARD 1" in the SC-88 Map (the same kit SBM's kick and snare come from); the clap may be unchanged from the SC-55 (1991) STANDARD kit - SC-88 Map -> Drum Set -> 001 STANDARD 1, note 39 Hand Clap**
  - Confidence: firm on the recording (5 games, 16-bit copies, all pairwise the same recording); product from the sheet credits of those games: two credit exactly this kit, two others a Roland STANDARD kit
  - The regular scan missed every copy of this clap (true copies score only 0.55-0.61 there: SBM's clap is a dark, re-filtered version and the score is dominated by those changes). The targeted scans (hatscan.py) over every game the VGM Sound Sources sheet credits with a drum kit, followed by the deep same-recording check, found it in 5 games: Robot Alchemic Drive [Gigantic Drive] (PS2, 2002-08-29, Sandlot/Enix; 16-bit, fine detail 0.930, attack 0.92 / tail 0.95), Fire Emblem [Rekka no Ken] (GBA, 2003-04-25, 0.954, 0.95 / 0.96), Fire Emblem: The Sacred Stones (GBA, 2004-10-07, the same bytes as Rekka no Ken), Mario & Sonic at the Olympic Games (DS, 2008-01-17, Tose; 16-bit, 0.857 - its copy starts ~12 ms into the clap, attack 0.75 / tail 0.93) and Drawn to Life: The Next Chapter (DS, 2009-10-16, 5TH Cell; 16-bit with content to ~5.1 kHz in SBM's pitch frame, 0.919, 0.91 / 0.93). Earliest: Gigantic Drive, before SBM (2004-10-27).
  - Pairwise 16-bit cross-check (xcheck2, deep/xcheck2_10_clap.json): the copies agree with each other at 0.77-0.96 (Fire Emblem x2 0.999, Fire Emblem = Drawn to Life 0.93-0.94, Gigantic Drive = Fire Emblem 0.92-0.96, Gigantic Drive = Drawn to Life 0.86-0.88); SBM agrees with them at 0.73-0.83 - one recording, with SBM's version the most altered (its own filtering and 8-bit quantisation). Different-recording drums never pass 0.51 in this study.
  - Contributor credits (the sheet's technique: a game credited with a product that holds the recording points to that product): Gigantic Drive is credited with "SOUND Canvas SC-88 Pro - SC-88 Map -> Drum Set - 001 STANDARD 1" (tracks 18, 47-51; also its DANCE, TR-808/909 and ORCHESTRA kits); Mario & Sonic at the Olympic Games with the same "SC-88 Map -> Drum Set - 001 STANDARD 1"; The Sacred Stones with "SOUND Canvas SC-88Pro - Native Map -> Drum Set - 001 STANDARD"; Rekka no Ken with "SOUND Canvas SC-55 - Drum Set - 001 STANDARD". Drawn to Life: The Next Chapter has no Roland kit credit (its credits are KORG TRITON kits and the SGM-180 GM soundfont, which reuses Sound Canvas drums). Every credited game names a Roland Sound Canvas STANDARD kit; the hand clap of a GS STANDARD kit is note 39.
  - Consistency with SBM's other drums: SBM's kick (#16) and snare (#17) were traced to the same "SC-88 Map -> Drum Set 001 STANDARD 1" kit; the clap from that kit completes the set. On the SC-88 Pro the "SC-88 Map" reproduces the 1994 SC-88, so the SC-88 is the first product with this path.
  - Open point - SC-55 vs SC-88: Rekka no Ken's credit names the SC-55 STANDARD kit and The Sacred Stones (same bytes) the SC-88Pro native STANDARD kit, so the clap is probably shared by the SC-55, SC-88 and SC-88 Pro STANDARD kits (Roland renewed the kick and snare between models, not every sound). A copy of the clap in a game from before 1994 would settle it for the SC-55; a low-gate re-scan (0.42) of the 313 games credited with a Sound Canvas kit, with every hit older than Gigantic Drive deep-checked, found none: 313 games scanned, the best 62 hits from before Gigantic Drive (1990-2002) all deep-checked as different recordings (fine detail 0.21 at most), so no dated copy decides between the SC-55 and the SC-88. The SC-88-based DS banks of Ganbaru Watashi no Kakei Diary and SpongeBob's Atlantis SquarePantis, which hold SBM's kick and snare, do not hold this clap - those banks are cut down to what their songs play, so they may not include the kit's clap at all.
  - Every Path Ever: Roland SOUND Canvas SC-88 (released 1994), "SC-88 Map -> Drum Set | 001 STANDARD 1" (also on the SC-88 Pro, 1996, as "SC-88 Map -> Drum Set | 001 'STANDARD 1"). Released before the earliest game copy, Robot Alchemic Drive [Gigantic Drive] (PS2, 2002-08-29). If the clap is the one already in the SC-55 STANDARD kit (Fire Emblem's credit), the first product to carry it is the SOUND Canvas SC-55 (1991), "Drum Set | 001 STANDARD".
  - Effects SBM added relative to the source product's own copy (Drawn to Life - The Next Chapter, 5089 Hz content, 16-bit):
    - resampled: SBM stores the sound with 0.345x the samples of this copy (downsampled, 2.9x fewer samples), polarity inverted
    - band limit: SBM keeps only up to ~1758 Hz; this copy has content up to ~5089 Hz (everything above 1758 Hz removed by the downsampling / low-pass)
    - bit depth: this copy has ~16-bit resolution; SBM is 8-bit (quantisation noise ~35 dB below the signal)
    - EQ (SBM relative to this copy, per octave band): 55 Hz +8 dB, 110 Hz +3 dB, 220 Hz +0 dB, 440 Hz -4 dB, 880 Hz -5 dB
    - volume: SBM fades out by -14 dB towards the end (fade-out added or faster decay)
    - length: SBM is cut at 774 ms; this copy runs 1396 ms (SBM truncated)
    - event at 0-125 ms: differs in both (leftover 114% of the sound there, centred ~696 Hz)
    - event at 137-143 ms: differs in both (leftover 36% of the sound there, centred ~392 Hz)
    - event at 173-173 ms: differs in both (leftover 43% of the sound there, centred ~524 Hz)
    - leftover is tonal around 61 Hz: harmonic balance / interpolation differences
    - small blip at 81 ms, only in this copy: +9 dB jump in 100-200 Hz, 50-100 Hz, 16 dB below the main sound (click / splice / thump)
    - small blip at 464 ms, only in this copy: +8 dB jump in 50-100 Hz, 16 dB below the main sound (click / splice / thump)
    - time-resolved agreement: attack 0.91, tail 0.93, weakest 0.81 at 279 ms
- Source lead checked: Checked every sample of the SC-88-based banks of Ganbaru Watashi no Kakei Diary and SpongeBob's Atlantis SquarePantis (which hold SBM's kick, snare and flute) against this sample: no copy. Before the clap's copies were found this was read as 'not one of those SC-88 tones'; with the copies and credits below it more likely means those two banks do not carry the kit's clap.
- Source lead checked: The two DS games with the clap were looked up for an instrument name in their SDAT symbol tables (Mario & Sonic: wave archive WAVE_E_BGM43; Drawn to Life: WAV_MUS_TITLE) - the banks are named per song, not per instrument.
- Earliest firm copy outside the GAX games: **Robot Alchemic Drive [Gigantic Drive]** (PS2, 2002-08-29) - `SLUS_204.45.psf2lib@2f2e0` - same recording, with differences; fine detail 0.930 (high-pass 0.930), fit 2.1 dB, attack 0.92, tail 0.95
- Ear-to-ear closest copy: **Fire Emblem [Fire Emblem - Rekka no Ken]** (GBA, 2003-04-25) - `mp@a8e554` - same recording, with differences; fine detail 0.954 (high-pass 0.954), fit 2.2 dB, attack 0.95, tail 0.96
- Highest-fidelity copy (closest to the unaltered original): **Drawn to Life - The Next Chapter** (NDS, 2009-10-16) - `swar@1c18dc#12` - same recording, with differences; fine detail 0.919 (high-pass 0.919), fit 2.2 dB, attack 0.91, tail 0.93; content to ~5089 Hz
  - What SBM's version has that this copy does not (the effects / edits):
    - resampled: SBM stores the sound with 0.345x the samples of this copy (downsampled, 2.9x fewer samples), polarity inverted
    - band limit: SBM keeps only up to ~1758 Hz; this copy has content up to ~5089 Hz (everything above 1758 Hz removed by the downsampling / low-pass)
    - bit depth: this copy has ~16-bit resolution; SBM is 8-bit (quantisation noise ~35 dB below the signal)
    - EQ (SBM relative to this copy, per octave band): 55 Hz +8 dB, 110 Hz +3 dB, 220 Hz +0 dB, 440 Hz -4 dB, 880 Hz -5 dB
    - volume: SBM fades out by -14 dB towards the end (fade-out added or faster decay)
    - length: SBM is cut at 774 ms; this copy runs 1396 ms (SBM truncated)
    - event at 0-125 ms: differs in both (leftover 114% of the sound there, centred ~696 Hz)
    - event at 137-143 ms: differs in both (leftover 36% of the sound there, centred ~392 Hz)
    - event at 173-173 ms: differs in both (leftover 43% of the sound there, centred ~524 Hz)
    - leftover is tonal around 61 Hz: harmonic balance / interpolation differences
    - small blip at 81 ms, only in this copy: +9 dB jump in 100-200 Hz, 50-100 Hz, 16 dB below the main sound (click / splice / thump)
    - small blip at 464 ms, only in this copy: +8 dB jump in 50-100 Hz, 16 dB below the main sound (click / splice / thump)
    - time-resolved agreement: attack 0.91, tail 0.93, weakest 0.81 at 279 ms

## 11 Snare 2
SBM: 8-bit, 3516 Hz, 1264 ms, unpitched (the pitch tracker only reaches its 32 Hz floor, so it is judged as a drum).
- **Preset (Every Path Ever style): Drums -> Snares -> Deep / Room snare | Electric Snare (GM key 40)**
  - Deep, boomy snare/thud, 1.26 s. Unpitched (99.5% noise) with most energy at very low frequencies (centroid 46 Hz) and a late peak at 212 ms - a swelling body / room-reverb bloom rather than a dry crack - then -12 dB/s down to -25 dB. Mapped to E2 (GM Electric Snare).
Corpus candidates checked: 408 (different recording 406, inconclusive 2); GAX-engine games checked: 1.
- Same file re-used later in: SpongeBob SquarePants - Lights, Camera, Pants! (2005-10)
- Source lead checked: Checked every sample of the SC-88-based banks of Ganbaru Watashi no Kakei Diary and SpongeBob's Atlantis SquarePantis (which hold SBM's kick, snare and flute) against this sample: no copy (all different recordings), so it is not one of those SC-88 tones.
- Source lead checked: Targeted re-scan of the 833 games credited with a fitting drum kit (hatscan, gate 0.55; 198 games above this sample's 0.65 noise floor, every hit up to SBM's release deep-checked): two outliers, Heisei Inu Monogatari Bow - Pop'n Smash!! (SNES, 1994-04-28) and Chameleon Twist (N64, 1998-12-06; credited with the SOUND Canvas SC-55 STANDARD kit), reach fine detail 0.60 / 0.63 (the other 161 checked 0.15 or less). They are not counted as copies: SBM's Snare 2 has almost no energy above ~250 Hz (centroid 46 Hz), where recordings are told apart, both share only ~830 Hz of band with it, their FIR fits do not cross-validate (3 dB), and they are different recordings of each other (0.05 / 0.47) - so 0.6 is what unrelated low booms reach against this sample after the stretch search tunes their frequency to it. This became the sample's control floor (0.66) in the report. The sample is also reported 'voiced' only because the pitch tracker returned its 32 Hz floor; its candidates are now judged on the waveform detail, as unpitched drums are.
- **No copy of the same recording found** in any corpus.
- Closest waveform among the candidates: **Heisei Inu Monogatari Bow - Pop'n Smash!!** (SNES, 1994-04-28) - `02 Sayaka's Theme.spc:src15` - inconclusive: fine detail 0.60 is within this sample's control floor 0.66; fine detail 0.802 (high-pass 0.599, noise/breath part 0.802), fit 4.4 dB, attack 0.74, tail 0.33
- The top 8 closest-sounding candidates were also run through the full comparison: none is the same recording (fine detail does not line up), so they are different recordings that sound alike.
- Closest-sounding recording, full breakdown: **Pro Yakyuu Team o Tsukurou! 2** (NDS, 2009-05-21) - `swar@797e14#60` - different recording; fine detail 0.150 (high-pass -0.004, noise/breath part 0.150), fit 4.0 dB, attack 0.02, tail -0.1; sounds-alike distance 7.3
    - resampled: SBM stores the sound with 1.146x the samples of this copy (upsampled)
    - this copy is duller than SBM (content only to ~1383 Hz vs SBM ~1758 Hz) - it is a more degraded copy, not the source of SBM's version
    - bit depth: this copy has ~16-bit resolution; SBM is 8-bit (quantisation noise ~41 dB below the signal)
    - EQ (SBM relative to this copy, per octave band): 55 Hz -5 dB, 110 Hz +0 dB, 220 Hz +13 dB, 440 Hz +12 dB, 880 Hz -12 dB
    - volume: first ~60 ms of SBM is -9 dB quieter (softened attack / fade-in)
    - volume: SBM fades out by -26 dB towards the end (fade-out added or faster decay)
    - attack time: SBM 60 ms vs this copy 10 ms
    - decay: SBM -12 dB/s vs this copy -68 dB/s
- Closest-sounding recordings (spectral shape + volume envelope, any playback rate):
    - SpongeBob SquarePants - Lights, Camera, Pants! `c2f12c1bf420` (earliest 2005-10) - spectrum off by 0.0 dB, envelope off by 0.0 dB, at x1.00 of its stored rate
    - p/Pro Yakyuu Team o Tsukurou! 2 (2009-05-21)(-)(Sega)[NDS].7z `swar@797e14#60` (earliest 2009-05-21) - spectrum off by 5.14 dB, envelope off by 4.32 dB, at x0.84 of its stored rate
    - t/True Swing Golf [Otona no DS Golf] [Nintendo Touch Golf - Birdie Cha `swar@71a11c#15` (earliest 2005-11-10) - spectrum off by 5.65 dB, envelope off by 3.59 dB, at x1.54 of its stored rate
    - p/Pro Yakyuu Team o Tsukurou! 2 (2009-05-21)(-)(Sega)[NDS].7z `swar@75354c#36` (earliest 2009-05-21) - spectrum off by 5.46 dB, envelope off by 4.02 dB, at x1.19 of its stored rate
    - m/Metal Fight Beyblade - Choujou Kessen Big Bang Bladers (2010-12-02)( `swar@23b23c#26` (earliest 2010-12-02) - spectrum off by 5.42 dB, envelope off by 4.33 dB, at x0.94 of its stored rate

## 12 Synth Moog
SBM: 8-bit, 3516 Hz, 1208 ms, pitched (f0 41.7 Hz).
- **Preset (Every Path Ever style): Synth Lead -> Analog (filtered) | Synth Moog**
  - Dark filtered analog tone, stored at E1 +22 cents (41.7 Hz), 1.21 s. 54 ms attack and a flat sustain (-0.4 dB/s). The band stops at ~630 Hz: fundamental and octave equal, 3rd -17 dB, 4th -53 dB, then a resonance bump at the 6th harmonic (-10 dB) - a heavily low-passed oscillator with filter resonance. Odd-heavy (+10.6 dB), 4.9 Hz vibrato of +-37 cents. Mapped to GM 82 (Lead 2, sawtooth).
Corpus candidates checked: 275 (different recording 275); GAX-engine games checked: 0.
- **Same file, byte for byte, in earlier GBA games** (SBM re-uses this audio team's sample library; the GSF rips zero-fill sample tails the game never plays, so only the surviving bytes can be compared, and every one is equal): SpongeBob SquarePants - Battle for Bikini Bottom (2003-10-31)
- Source lead checked: Checked every sample of the SC-88-based banks of Ganbaru Watashi no Kakei Diary and SpongeBob's Atlantis SquarePantis (which hold SBM's kick, snare and flute) against this sample: no copy (all different recordings), so it is not one of those SC-88 tones.
- Source lead checked: Low-gate (0.5) padded re-scan of the 917 credited games for targets 1,4,5,6,12,13,20,22,23 (hits_low9): the top 25 unchecked archives per target (200 deep checks) are all different recordings; target 22 had no hit.
- **No copy of the same recording found** in any corpus.
- Closest waveform among the candidates: **Mobile Pro Yakyuu - Kantoku no Saihai** (GBA, 2001-07-26) - `mp@3597cc` - different recording; fine detail 0.042 (high-pass 0.371, noise/breath part 0.042), fit 6.1 dB, attack 0.62, tail 0.46, same file in 2 rips
- The top 8 closest-sounding candidates were also run through the full comparison: none is the same recording (fine detail does not line up), so they are different recordings that sound alike.
- Closest-sounding recording, full breakdown: **Summon Night X - Tears Crown** (NDS, 2009-11-05) - `swar@93563c#10` - different recording; fine detail 0.075 (high-pass -0.041, noise/breath part 0.075), fit 6.9 dB, attack 0.05, tail -0.06; sounds-alike distance 8.71
    - resampled: SBM stores the sound with 1.003x the samples of this copy (same sample count)
    - band limit: SBM keeps only up to ~597 Hz; this copy has content up to ~1684 Hz (everything above 597 Hz removed by the downsampling / low-pass)
    - bit depth: this copy has ~16-bit resolution; SBM is 8-bit (quantisation noise ~42 dB below the signal)
    - EQ (SBM relative to this copy, per octave band): 55 Hz -5 dB, 110 Hz -3 dB, 220 Hz +5 dB, 440 Hz +3 dB
    - length: SBM is cut at 1208 ms; this copy runs 19805 ms (SBM truncated)
    - event at 6-6 ms: only in candidate (leftover 382% of the sound there, centred ~183 Hz)
    - event at 18-54 ms: only in SBM sample (leftover 103% of the sound there, centred ~400 Hz)
    - leftover is tonal around 82 Hz: harmonic balance / interpolation differences
- Closest-sounding recordings (spectral shape + volume envelope, any playback rate):
    - s/Summon Night X - Tears Crown (2009-11-05)(Flight-Plan, Think & Feel) `swar@93563c#10` (earliest 2009-11-05) - spectrum off by 7.08 dB, envelope off by 3.26 dB, at x1.00 of its stored rate
    - p/Persona 2 - Eternal Punishment [Persona 2 - Batsu] (2000-06-29)(Atlu `206 etheria.psf@133060` (earliest 1999-06-24, in 2 rips) - spectrum off by 7.04 dB, envelope off by 3.78 dB, at x1.00 of its stored rate
    - f/Fire Woman Matoigumi (1998-03-26)(HuneX)(Tokuma Shoten)[PS1].7z `fwm_04.psf@52ca0` (earliest 1998-03-26) - spectrum off by 7.09 dB, envelope off by 3.77 dB, at x1.00 of its stored rate
    - b/Black Matrix II (2002-03-28)(Flight-Plan)(NEC Interchannel)[PS2].7z `11.psf2@7b160` (earliest 2002-03-28) - spectrum off by 7.47 dB, envelope off by 3.01 dB, at x0.25 of its stored rate
    - s/SuperLite 2500 - Tokyo Odaiba Casino (2008-02-21)(-)(Success)[NDS].7 `swar@13f6dc#15` (earliest 2008-02-21) - spectrum off by 6.45 dB, envelope off by 5.11 dB, at x0.77 of its stored rate

## 13 Tom
SBM: 8-bit, 3516 Hz, 786 ms, pitched (f0 62.4 Hz).
- **Preset (Every Path Ever style): Drums -> Toms -> Low / Floor tom | High Tom (GM key 50)**
  - Low, boomy tom, 786 ms. Dark (centroid 63 Hz) with a tonal body near 62 Hz under mostly noise-like energy, peak at 108 ms, decaying -30 dB/s to -30 dB; the body pitch is unstable over the decay (a few semitones), as a struck membrane is. Mapped to D3 (GM High Tom).
Corpus candidates checked: 282 (different recording 282); GAX-engine games checked: 0.
- **Same file, byte for byte, in earlier GBA games** (SBM re-uses this audio team's sample library; the GSF rips zero-fill sample tails the game never plays, so only the surviving bytes can be compared, and every one is equal): SpongeBob SquarePants - Battle for Bikini Bottom (2003-10-31)
- Same file re-used later in: SpongeBob SquarePants - Lights, Camera, Pants! (2005-10)
- Source lead checked: Checked every sample of the SC-88-based banks of Ganbaru Watashi no Kakei Diary and SpongeBob's Atlantis SquarePantis (which hold SBM's kick, snare and flute) against this sample: no copy (all different recordings), so it is not one of those SC-88 tones.
- Source lead checked: Low-gate (0.5) padded re-scan of the 917 credited games for targets 1,4,5,6,12,13,20,22,23 (hits_low9): the top 25 unchecked archives per target (200 deep checks) are all different recordings; target 22 had no hit.
- **No copy of the same recording found** in any corpus.
- Closest waveform among the candidates: **Sega Genesis/Ninja Burai Densetsu** (Sega Genesis, 1991) - `ym2612:25.vgz` - different recording; fine detail 0.232 (high-pass 0.232), fit 5.5 dB, attack 0.23, tail 0.02
- The top 7 closest-sounding candidates were also run through the full comparison: none is the same recording (fine detail does not line up), so they are different recordings that sound alike.
- Closest-sounding recording, full breakdown: **Tomodachi Tsukurou! Mahou no Koukan Nikki** (NDS, 2007-12-06) - `swar@35199c#13` - different recording; fine detail 0.042 (high-pass 0.042), fit 2.6 dB, attack 0.09, tail 0.01; sounds-alike distance 6.87
    - resampled: SBM stores the sound with 2.539x the samples of this copy (upsampled)
    - bit depth: this copy has ~15-bit resolution; SBM is 8-bit (quantisation noise ~41 dB below the signal)
    - EQ (SBM relative to this copy, per octave band): 55 Hz +6 dB, 110 Hz +2 dB, 220 Hz -2 dB, 440 Hz -3 dB
    - volume: first ~60 ms of SBM is +10 dB louder than the rest relative to this copy (attack boosted / compressed tail)
    - volume: SBM fades out by -16 dB towards the end (fade-out added or faster decay)
    - attack time: SBM 90 ms vs this copy 139 ms
    - decay: SBM -31 dB/s vs this copy -7 dB/s
    - length: SBM is cut at 786 ms; this copy runs 9169 ms (SBM truncated)
- Closest-sounding recordings (spectral shape + volume envelope, any playback rate):
    - SpongeBob SquarePants - Battle for Bikini Bottom `89ecab3bd7bc` (earliest 2003-10-31, in 2 rips) - spectrum off by 0.01 dB, envelope off by 4.08 dB, at x1.00 of its stored rate
    - t/Tomodachi Tsukurou! Mahou no Koukan Nikki (2007-12-06)(-)(Ertain)[ND `swar@35199c#13` (earliest 2007-12-06) - spectrum off by 4.84 dB, envelope off by 4.05 dB, at x0.41 of its stored rate
    - o/Otona no Onnaryoku Kentei (2007-06-28)(-)(Konami)[NDS].7z `swar@7bb53c#11` (earliest 2007-06-28) - spectrum off by 5.35 dB, envelope off by 4.38 dB, at x0.42 of its stored rate
    - s/Summon Night (2008-04-24)(Flight-Plan)(Bandai Namco)[NDS].7z `swar@269e9c#22` (earliest 2008-04-24) - spectrum off by 5.86 dB, envelope off by 3.69 dB, at x2.38 of its stored rate
    - s/Summon Night X - Tears Crown (2009-11-05)(Flight-Plan, Think & Feel) `swar@32a69c#16` (earliest 2009-11-05) - spectrum off by 6.04 dB, envelope off by 3.37 dB, at x0.69 of its stored rate

## 14 Glockpensiel
SBM: 8-bit, 3516 Hz, 1261 ms, pitched (f0 83.5 Hz).
- **Preset (Every Path Ever style): Mallets -> Vibraphone (motor off / slow) | Glockenspiel (named 'Vibraphone' in other games' copies)**
  - Struck metal bar, stored at E2 +22 cents (83.5 Hz), 1.26 s. Instant 6 ms attack and a very long ring (-0.6 dB/s), cut while still ringing (-4 dB). The overtone structure identifies the bar tuning: fundamental 0 dB, 2nd harmonic absent (-42 dB), 3rd -24 dB and a strong partial at exactly 4x the fundamental (-9 dB) - the 1:4 tuning of vibraphone bars (a glockenspiel's bars ring at 2.76x and 5.4x). A gentle 9.8 Hz, 2 dB level shimmer. The copies of this recording in Mario vs. Donkey Kong (GBA) and A Bug's Drive are named 'Vibraphone'.
Corpus candidates checked: 543 (different recording 524, probably same recording, altered 14, same recording, with differences 3, uncertain 2); GAX-engine games checked: 2.
- **Same file, byte for byte, in earlier GBA games** (SBM re-uses this audio team's sample library; the GSF rips zero-fill sample tails the game never plays, so only the surviving bytes can be compared, and every one is equal): SpongeBob SquarePants - Battle for Bikini Bottom (2003-10-31)
- Same file re-used later in: SpongeBob SquarePants - Lights, Camera, Pants! (2005-10); Over the Hedge (2006-05); Ant Bully, The (2006-07); Sims 2, The - Pets (2006-10); Over the Hedge - Hammy Goes Nuts! (2006-10); X-Men - The Official Game (?); Tony Hawk's American Sk8land (?); Teen Titans (?) and 2 more
- Source lead checked: The sample is named "Vibraphone" in its copies inside Mario vs. Donkey Kong (GBA, 2004, 00 BGM_1A.xm) and A Bug's Drive (2008, Breeze.it): the recording is a vibraphone-type mallet, not a glockenspiel.
- Source lead checked: Earliest copy: Newman Haas IndyCar featuring Nigel Mansell (SNES, Gremlin, November 1994; music by Neil Biggin). Pairwise cross-check at the copies' own fidelity (deep/xcheck2_14_mvc.json) puts SBM, Newman Haas IndyCar (1994), Prism Land Story (PS1, 1998), Gangway Monsters (PS1, 1998) and Ace Attorney Investigations (NDS, 2009) in one family (waveform detail 0.72-0.95, breath/strike-noise detail 0.65-0.94 between them).
- Source lead checked: Correction to the earlier Roland lead: Professor Layton and the Curious Village (credited Roland XV-5080 "GM 012 Vibraphone") and Marvel vs. Capcom (CPS2, 1998; credited Roland JV-1080 "PR-A 092 Warm Vibes") hold a different vibraphone recording - they match each other (noise detail 0.91) but not SBM or the family above (waveform detail -0.5 to 0.05). So the Roland JV/XV vibes are excluded as SBM's source.
- Source lead checked: Not a Roland SOUND Canvas tone either: deep-checked against games the sheet credits with SC-55/SC-88 Vibraphone, Glockenspiel and Celesta (Super Mario 64 - SC-55 Map Glockenspl; Pokemon Stadium 2 - SC-88 012 Vibraphone / 010 Glockenspiel; Mario Kart: Super Circuit - SC-88 Map 012 Vibraphone; Super Mario 64 DS; and every other SC-55/SC-88/SC-8820/SC-8850 mallet credit in the corpora - 390 checks): all different recordings.
- Source lead checked: The only credit on a same-recording copy is Ace Attorney Investigations' IK Multimedia SampleTank 2 XL (2003-10) "Percussion | Vibes 2", which postdates the 1994 copy, so SampleTank must have carried an older recording; the pre-1994 product it came from is not in the VGM Sound Sources sheet or Every Path Ever. Neil Biggin's two Amiga modules on Modland, Martin Schioeler's 53 and the Maniacs of Noise members' 350 do not hold it; a sweep of all ~80,000 Amiga Protracker modules on Modland for this sample (with their sample names, which often carry sample-disk prefixes) is recorded in hits_modland_pt.jsonl.
- Source lead checked: Amiga sample disk ST-03 "vibes" (found as 'st-03:vibes' in 4-Mat's blade-runner.mod during the Protracker sweep, scan 0.935) excluded: deep check different (noise detail 0.10, attack 0.64), and against the family's higher-fidelity copies waveform/noise detail -0.01..0.01 / -0.09..0.06 (deep/xcheck2_14_st03.json).
- Source lead checked: Checked every sample of the SC-88-based banks of Ganbaru Watashi no Kakei Diary and SpongeBob's Atlantis SquarePantis (which hold SBM's kick, snare and flute) against this sample: no copy.
- Earliest firm copy outside the GAX games: **Newman Haas IndyCar featuring Nigel Mansell** (SNES, 1994-11) - `02 Racing.spc:src06` - probably same recording, altered; fine detail 0.665 (high-pass 0.929, noise/breath part 0.665), fit 11.2 dB, attack 0.93, tail 0.94, same file in 2 rips
- Ear-to-ear closest copy: **Ace Attorney Investigations - Miles Edgeworth [Gyakuten Kenji]** (NDS, 2009-05-28) - `swar@1fe85c#160` - same recording, with differences; fine detail 0.844 (high-pass 0.885, noise/breath part 0.844), fit 9.9 dB, attack 0.94, tail 0.88
- Highest-fidelity copy (closest to the unaltered original): **Ace Attorney Investigations - Miles Edgeworth [Gyakuten Kenji]** (NDS, 2009-05-28) - `swar@1fe85c#160` - same recording, with differences; fine detail 0.844 (high-pass 0.885, noise/breath part 0.844), fit 9.9 dB, attack 0.94, tail 0.88; content to ~1333 Hz
  - What SBM's version has that this copy does not (the effects / edits):
    - resampled: SBM stores the sound with 0.594x the samples of this copy (downsampled, 1.7x fewer samples)
    - bit depth: this copy has ~16-bit resolution; SBM is 8-bit (quantisation noise ~42 dB below the signal)
    - volume: first ~60 ms of SBM is -3 dB quieter (softened attack / fade-in)
    - volume: SBM fades out by -5 dB towards the end (fade-out added or faster decay)
    - length: SBM is cut at 1261 ms; this copy runs 2161 ms (SBM truncated)
    - leftover is tonal around 82 Hz: harmonic balance / interpolation differences
    - harmonics (SBM minus copy, dB): +0 +2 +2 -0 +2 +6 +3 +4
    - small blip at 800 ms, only in SBM: +10 dB jump in 400-800 Hz, 44 dB below the main sound (click / splice / thump)
    - time-resolved agreement: attack 0.94, tail 0.88, weakest 0.56 at 757 ms

## 16 Kick
SBM: 8-bit, 3516 Hz, 540 ms, unpitched (the pitch tracker only reaches its 32 Hz floor, so it is judged as a drum).
- **Preset (Every Path Ever style): Drums -> Kicks -> Acoustic (GM standard kit) | Bass Drum 1 / Acoustic Bass Drum (GM keys 35-36)**
  - Acoustic kick, 540 ms: a low thump (centroid 48 Hz) with a 30 ms peak and a fast -60 dB/s decay to -42 dB. Source traced: Roland SOUND Canvas SC-88 'SC-88 Map' STANDARD drum set (see Source product). Mapped to B1 and C2.
Corpus candidates checked: 101 (different recording 72, identical 22, same recording, with differences 5, uncertain 1, probably same recording, altered 1); GAX-engine games checked: 4.
- **Same file, byte for byte, in earlier GBA games** (SBM re-uses this audio team's sample library; the GSF rips zero-fill sample tails the game never plays, so only the surviving bytes can be compared, and every one is equal): SpongeBob SquarePants - Battle for Bikini Bottom (2003-10-31)
- Same file re-used later in: SpongeBob SquarePants - Lights, Camera, Pants! (2005-10)
- Stored at 2x SBM's rate in GAX/Cat in the Hat, The (2003-11): identical; but holds nothing above SBM's band (upsampled copy)
- **Source product: Roland SOUND Canvas SC-88 (1994) - SC-88 Map -> Drum Set -> 001 STANDARD 1 (the sheet's credit for that game's drum kit: "SC-88 Map -> Drum Set 001 STANDARD")**
  - Ganbaru Watashi no Kakei Diary (NDS, 2007) - whose Main Menu wave archive (WAVE_BGM_INPUT) the sheet credits to the Roland SOUND Canvas SC-8850 "SC-88 Map" instruments and drum sets - holds this kick as sample #3 as a clean 16-bit copy: identical to SBM's (fine detail 0.948, attack 0.96 / tail 0.95).
  - The same kick is in the SC-88-based banks of Altron's SpongeBob's Atlantis SquarePantis, Drawn to Life SpongeBob Edition and SpongeBob's Truth or Square (DS; the sheet credits Truth or Square to the SOUND Canvas SC-8820).
  - Tokimeki Memorial: Forever With You (PS1, 1995-10-13) holds this kick: same recording, fine detail 0.976, attack 0.98 / tail 0.96 - the earliest firm copy found (before Kuro no Juusan, 1996). The 28 other kick-like hits before 1996 (scan 0.85-0.90: SNES, Genesis, Neo Geo, arcade) are all different recordings (fine detail at most 0.33).
  - Every Path Ever: Roland SOUND Canvas SC-88 (1994), "SC-88 Map -> Drum Set | 001 STANDARD 1" (the same map also has "051 KICK&SNARE"). Released before the earliest game copy (Tokimeki Memorial: Forever With You, 1995-10-13).
  - Effects SBM added relative to the source product's own copy (Ganbaru Watashi no Kakei Diary, 2022 Hz content, 16-bit):
    - resampled: SBM stores the sound with 0.336x the samples of this copy (downsampled, 3.0x fewer samples)
    - band limit: SBM keeps only up to ~1501 Hz; this copy has content up to ~2022 Hz (everything above 1501 Hz removed by the downsampling / low-pass)
    - bit depth: this copy has ~16-bit resolution; SBM is 8-bit (quantisation noise ~42 dB below the signal)
    - length: SBM is cut at 540 ms; this copy runs 636 ms (SBM truncated)
    - leftover is tonal around 13 Hz: harmonic balance / interpolation differences
    - time-resolved agreement: attack 0.96, tail 0.95, weakest 0.95 at 0 ms
- Earliest firm copy outside the GAX games: **Tokimeki Memorial - Forever With You** (PS1, 1995-10-13) - `020 Hitomi no Yuuwaku.psf@cba0` - same recording, with differences (candidate covers 47% of the sample); fine detail 0.976 (high-pass 0.976), fit 17.5 dB, attack 0.98, tail 0.96
- Ear-to-ear closest copy: **Dokapon DX - Wataru Sekai wa Oni Darake** (PS2, 2004-07-08) - `BGM16.psf2@577f0` - same recording, with differences; fine detail 0.982 (high-pass 0.982), fit 17.1 dB, attack 0.99, tail 0.98
- Highest-fidelity copy (closest to the unaltered original): **Summon Night 2** (PS1, 2001-08-02) - `sn2_08.psf@bee60` - identical; fine detail 0.958 (high-pass 0.958), fit 21.6 dB, attack 0.97, tail 0.97; content to ~2854 Hz
  - What SBM's version has that this copy does not (the effects / edits):
    - resampled: SBM stores the sound with 0.500x the samples of this copy (downsampled, 2.0x fewer samples)
    - band limit: SBM keeps only up to ~1501 Hz; this copy has content up to ~2854 Hz (everything above 1501 Hz removed by the downsampling / low-pass)
    - bit depth: this copy has ~16-bit resolution; SBM is 8-bit (quantisation noise ~42 dB below the signal)
    - length: SBM is cut at 540 ms; this copy runs 697 ms (SBM truncated)
    - leftover is tonal around 20 Hz: harmonic balance / interpolation differences
    - time-resolved agreement: attack 0.97, tail 0.97, weakest 0.96 at 0 ms
  - Re-check against the Cat in the Hat, The copy (7032 Hz, band to 1751 Hz): same recording, with differences, high-pass 0.941

## 17 Snare
SBM: 8-bit, 3516 Hz, 592 ms, pitched (f0 42.3 Hz).
- **Preset (Every Path Ever style): Drums -> Snares -> Acoustic (GM standard kit) | Acoustic Snare (GM key 38)**
  - Acoustic snare, 592 ms: 15 ms peak, -45 dB/s decay to -35 dB, centroid 208 Hz, a body tone plus wire noise (flatness 0.22). Source traced: Roland SOUND Canvas SC-88 'SC-88 Map' STANDARD drum set (probable; the gated SC-55 POWER snare is ruled out). Mapped to D2.
Corpus candidates checked: 51 (same recording, with differences 37, identical 7, different recording 6, probably same recording, altered 1); GAX-engine games checked: 3.
- **Same file, byte for byte, in earlier GBA games** (SBM re-uses this audio team's sample library; the GSF rips zero-fill sample tails the game never plays, so only the surviving bytes can be compared, and every one is equal): SpongeBob SquarePants - Battle for Bikini Bottom (2003-10-31)
- Same file re-used later in: SpongeBob SquarePants - Lights, Camera, Pants! (2005-10)
- Stored at 2x SBM's rate in GAX/Cat in the Hat, The (2003-11): same recording, with differences (candidate covers 89% of the sample); it carries real content above SBM's band
- **Source product: Roland SOUND Canvas SC-88 (1994) - SC-88 Map -> Drum Set -> 001 STANDARD 1 (snare, note 38)**
  - Confidence: probable: one open question (a copy in an Amiga mod listed as 1992, see below)
  - Ganbaru Watashi no Kakei Diary (NDS, 2007), WAVE_BGM_INPUT sample #22, a 16-bit copy: same recording as SBM's snare (fine detail 0.964, attack 0.98 / tail 0.96); the sheet credits that wave archive's drums to the SC-88-map drum sets of the SOUND Canvas SC-8850. Its kick (#3) is SBM's kick: the two drums travel together.
  - The pair also turns up together in Tokimeki Memorial: Forever With You (PS1, 1995-10-13; kick firm 0.976, snare 0.83/0.94), Tower Dream 2, Shinseiki Evangelion Typing E-Keikaku, SuperLite 2500, Lupin the Third (1997) and Altron's SC-88-based SpongeBob DS banks.
  - Hi-fi cross-check (xcheck.py): Ganbaru = Thousand Arms 0.87-0.90, = Zoku Mikagura Shoujo Tanteidan 0.85-0.91, = Tokimeki Memorial PS1 0.85-0.87, Tokimeki = Zoku 0.83-0.86 - all one recording, none ear-to-ear (each game resampled it differently). Different-recording drums never pass 0.51 in this study, so these agreements are far outside chance.
  - Ruled out - the SC-55 (1991) POWER kit snare: Tokimeki Memorial (PC Engine, 1994) is credited with SC-55 "017 POWER" Snare for one track, but the POWER snare is a gated snare (Clock Tower's credit calls it "Gated SD"; Wario Land 4 names its copy w_d_SD_Gate_01), every hi-fi copy of SBM's snare decays naturally with no gate, and the games credited with the POWER snare (Metal Max 2, ABC Monday Night Football, Mario Kart: Super Circuit, Wario Land 4) do not hold SBM's snare (scan 0.70-0.74). The SC-55 STANDARD snare is also ruled out (28 credited games, best 0.77).
  - Open question: snake-music-2.mod ('music by hein'), listed by World of Game MODs as Snakes (Amiga, 1992), holds this snare as sample #6 (8-bit): same recording as SBM's (0.80 / 0.85) and 'probably same recording' against the hi-fi copies (0.72-0.81). Its flute is a different flute take from SBM's (breath noise 0.46), so the mod is not simply built from SC-88 tones. If the 1992 date is right, the SC-88 reused an older recording whose first product is not identified here; the date could not be confirmed online.
  - Every Path Ever: Roland SOUND Canvas SC-88 (1994), "SC-88 Map -> Drum Set | 001 STANDARD 1" (the same map also has "051 KICK&SNARE"). Released before the earliest dated game copy (Turf Hero, 1995-03-21), the Amiga mod aside.
  - Effects SBM added relative to the source product's own copy (Ganbaru Watashi no Kakei Diary, 5222 Hz content, 16-bit):
    - resampled: SBM stores the sound with 0.337x the samples of this copy (downsampled, 3.0x fewer samples)
    - band limit: SBM keeps only up to ~1758 Hz; this copy has content up to ~5222 Hz (everything above 1758 Hz removed by the downsampling / low-pass)
    - bit depth: this copy has ~16-bit resolution; SBM is 8-bit (quantisation noise ~35 dB below the signal)
    - volume: SBM fades out by -4 dB towards the end (fade-out added or faster decay)
    - length: SBM is cut at 592 ms; this copy runs 1077 ms (SBM truncated)
    - leftover is noise-like (flat spectrum): added noise, dither or heavier quantisation
    - time-resolved agreement: attack 0.98, tail 0.96, weakest 0.95 at 199 ms
- Earliest firm copy outside the GAX games: **Turf Hero** (SNES, 1995-03-21) - `thero-00.spc:src0b` - same recording, with differences (candidate covers 74% of the sample); fine detail 0.969 (high-pass 0.969), fit 14.6 dB, attack 0.98, tail 0.98
  - Earlier, but only partly agreeing (likely the same recording, degraded or edited): **Snakes (Amiga, 1992)/snake-music-2.mod** (Amiga, 1992) - same recording, with differences; fine detail 0.801 (high-pass 0.801), fit 9.1 dB, attack 0.88, tail 0.53
- Ear-to-ear closest copy: **Persona 2 - Eternal Punishment [Persona 2 - Batsu]** (PS1, 2000-06-29) - `105 Parabellum II.psf@124b20` - identical; fine detail 0.972 (high-pass 0.972), fit 22.2 dB, attack 0.98, tail 0.98
- Highest-fidelity copy (closest to the unaltered original): **Arc the Lad II** (PS1, 1996-11-01) - `210 Prodias.minipsf@40d10` - same recording, with differences; fine detail 0.946 (high-pass 0.946), fit 17.1 dB, attack 0.96, tail 0.96; content to ~7634 Hz
  - What SBM's version has that this copy does not (the effects / edits):
    - resampled: SBM stores the sound with 0.230x the samples of this copy (downsampled, 4.4x fewer samples)
    - band limit: SBM keeps only up to ~1758 Hz; this copy has content up to ~7634 Hz (everything above 1758 Hz removed by the downsampling / low-pass)
    - bit depth: this copy has ~16-bit resolution; SBM is 8-bit (quantisation noise ~35 dB below the signal)
    - length: SBM is cut at 592 ms; this copy runs 738 ms (SBM truncated)
    - leftover is noise-like (flat spectrum): added noise, dither or heavier quantisation
    - time-resolved agreement: attack 0.96, tail 0.96, weakest 0.93 at 0 ms
  - Re-check against the Cat in the Hat, The copy (7024 Hz, band to 3441 Hz): probably same recording, altered, high-pass 0.721

## 18 Flute
SBM: 8-bit, 3516 Hz, 739 ms, pitched (f0 333.9 Hz).
- **Preset (Every Path Ever style): Woodwinds -> Flute -> Solo, vibrato | Flute**
  - Solo flute, stored at E4 +22 cents (334 Hz), 739 ms. Breathy 172 ms onset, then a level sustain cut mid-note (-0.7 dB at the end). Nearly pure tone: 2nd harmonic -20 dB, 3rd -41 dB (higher ones removed by the 1758 Hz band limit). 8 Hz vibrato of +-36 cents with a slight downward drift (-24 cents). Source traced: Roland SOUND Canvas SC-88 'SC-88 Map 074 Flute'.
Corpus candidates checked: 518 (different recording 458, uncertain 38, inconclusive 11, identical 7, same recording, with differences 4); GAX-engine games checked: 36.
- **Same file, byte for byte, in earlier GBA games** (SBM re-uses this audio team's sample library; the GSF rips zero-fill sample tails the game never plays, so only the surviving bytes can be compared, and every one is equal): SpongeBob SquarePants - Battle for Bikini Bottom (2003-10-31)
- Same file re-used later in: SpongeBob SquarePants - Lights, Camera, Pants! (2005-10); Sims 2, The - Pets (2006-10)
- Stored at 2x SBM's rate in GAX/Bibi Blocksberg - Der Magische Hexenkreis (Germany) (2006-09): identical; but holds nothing above SBM's band (upsampled copy)
- **Source product: Roland SOUND Canvas SC-88 (1994) - SC-88 Map -> 074 000 Flute**
  - Confidence: firm: identical to the credited SC-88-map flute; every older Roland flute credited in the sheet is a different recording
  - Summon Night X: Tears Crown (NDS, 2009) is credited with Roland SOUND Canvas SC-8850 "SC-88 Map | 000 074 Flute"; its 16-bit flute is identical to SBM's (high-pass detail 0.997, breath noise 0.97).
  - Pairwise cross-check at 16 bits in a common pitch-normalised frame (deep/xcheck2_18*.json): SBM, Summon Night X, Hot Shots Golf 2 (PS1, 1999), Far East of Eden: Kabuki Klash (Neo Geo, 1995) and Wizardry Gaiden IV (SNES, 1996) agree with each other on the breath noise at 0.67-0.99, with 1.3-2 kHz of shared band (4-6 harmonics). Their harmonic profiles match too: harmonics 2-4 at -20.3/-41.3/-45.1 dB in SBM, -20.4/-41.8/-45.1 in Hot Shots Golf 2, -20.7/-41.9/-45.2 in Kabuki Klash.
  - Read over time (xtime.py, agreement per tenth of SBM's 739 ms): the breathy onset and early sustain (first ~220 ms) agree at 0.93-0.99 on the breath noise between SBM, Kabuki Klash and Summon Night X in every direction; after that each game keeps a different stretch of the sustain (its own loop), so the copies stop lining up with each other (0.1-0.4) while staying the same tone - the onset breath is what identifies the take.
  - Not the SC-55 flute: games credited with SC-55 "074 Flute" or the SC-88's SC-55 map flute hold a different take (Robotrek 0.33, Brandish 2 0.34, Golden Sun: Dark Dawn 0.40 on the breath noise, with 4 harmonics shared). Not the SC-88 Pro "Flute 2" (Ganbaru Watashi no Kakei Diary, breath 0.35).
  - Not an earlier Roland flute either - every credited one is a different recording: JV-1080 PR-D "074 Flute" (Goemon N64 0.36-0.39, Mario Golf 0.33), JV-1080 PR-B "095 Flute" (Bomberman Land), JV-2080 PR-D "074 Flute" (Chocobo's Dungeon 2), SR-JV80-02 "087 Flute" (Final Fantasy Tactics, Parasite Eve II), SR-JV80-09 "Touch Flute" (Kuru Kuru Kururin 0.18), JV-880 "B44 FlutePiccolo" (Super Mario RPG 0.00), U-110 "P-46 Flute" (Cadillacs and Dinosaurs 0.22-0.44), L-CD1 "Woodwinds #1 Flute 1" (ActRaiser, Romancing SaGa 1/2, An American Tail: Fievel Goes West <= 0.07), L-CD1 / S-550 "Flute & Piccolo" (FF V 0.22, A Link to the Past 0.09, Super Ghouls'n Ghosts 0.14), L-CD1 "20th Century Orchestra FluteCH" (Star Fox 0.10), S-50 "RSB-501 Woodwinds Flute 1" (The Magical Quest 0.19, Breath of Fire 0.08). The ones the 8-bit comparison left 'uncertain' (0.45-0.52: Final Fantasy Tactics, Chocobo's Dungeon 2, Chrono Cross, Bomberman Land, Angelique Special, Idol Promotion) score 0.00-0.08 against the hi-fi copies at 16 bits.
  - The 1994 SNES flutes that first looked like copies (Majin Tensei 1994-01-28, Saturday Night Slam Masters / Muscle Bomber 1994-03-30 and Mega Man 7 1995-03-24 - one Capcom sample -, Live A Live 1994-09-02) are nearly pure sines (harmonic 2 at -51 to -57 dB vs SBM's -20 dB), so they share only ~1.2 harmonics with SBM. A control showed two different flutes cut to that band scoring 'same recording', so these copies prove nothing - and at 16 bits they do not agree with the hi-fi copies (0.07-0.41) or, for Live A Live, with anything (~0).
  - Not Capcom's CPS2 flute either: Darkstalkers - The Night Warrior (1994) and Night Warriors - Darkstalkers' Revenge (1995) share one 8-bit flute that scored 0.93-0.95 in the scan and 'uncertain' against SBM (high-pass detail 0.96, breath noise 0.53, 4 harmonics shared), but against the hi-fi copies at 16 bits (deep/xcheck2_18_cps2.json) its breath noise agrees at only -0.04 to 0.06, while Summon Night X, Hot Shots Golf 2, Kabuki Klash and Wizardry Gaiden IV agree with each other at 0.79-0.98 - a different take of a similar flute, so it does not move the earliest copy.
  - Every Path Ever: Roland SOUND Canvas SC-88 (1994), "SC-88 Map | 074 000 Flute" (GM program 74, the SC-88's own new flute; also in the SC-88 Pro / SC-8820 / SC-8850 "SC-88 Map"). Released before the earliest firm game copy (Far East of Eden: Kabuki Klash, Neo Geo, 1995-07-28) and long before SBM (2004-10-27).
  - Effects SBM added relative to the source product's own copy (Summon Night X - Tears Crown, 2073 Hz content, 16-bit):
    - resampled: SBM stores the sound with 0.129x the samples of this copy (downsampled, 7.8x fewer samples)
    - band limit: SBM keeps only up to ~1343 Hz; this copy has content up to ~2073 Hz (everything above 1343 Hz removed by the downsampling / low-pass)
    - bit depth: this copy has ~16-bit resolution; SBM is 8-bit (quantisation noise ~48 dB below the signal)
    - EQ (SBM relative to this copy, per octave band): 55 Hz +0 dB, 110 Hz -1 dB, 220 Hz +2 dB, 440 Hz +0 dB, 880 Hz -4 dB
    - attack time: SBM 110 ms vs this copy 139 ms
    - length: SBM is cut at 739 ms; this copy runs 1066 ms (SBM truncated)
    - leftover is tonal around 336 Hz: harmonic balance / interpolation differences
    - harmonics (SBM minus copy, dB): +0 -1 -14 -1 -112
    - time-resolved agreement: attack 0.99, tail 1.0, weakest 1.0 at 40 ms
- Earliest firm copy outside the GAX games: **SNK Neo Geo/Far East Of Eden - Kabuki Klash** (SNK Neo Geo, 1995-07-28) - `deltat:06%20Rain%20Flute%20(Ziria%20Stage).vgz` - same recording, with differences; fine detail 0.891 (high-pass 0.980, noise/breath part 0.891), fit 18.8 dB, attack 0.97, tail 1.0
- Ear-to-ear closest copy: **Hot Shots Golf 2 [Minna no Golf 2] [Everybody's Golf 2]** (PS1, 1999-07-29) - `F0034.psf@33650` - identical; fine detail 0.989 (high-pass 0.999, noise/breath part 0.989), fit 32.6 dB, attack 0.99, tail 1.0
- Highest-fidelity copy (closest to the unaltered original): **Higurashi no Naku Koro ni Kizuna - Dai-2-Kan - Sou** (NDS, 2008-11-27) - `swar@41d7bc#8` - identical; fine detail 0.977 (high-pass 0.998, noise/breath part 0.977), fit 24.1 dB, attack 0.99, tail 1.0, same file in 4 rips; content to ~2021 Hz
  - What SBM's version has that this copy does not (the effects / edits):
    - resampled: SBM stores the sound with 0.258x the samples of this copy (downsampled, 3.9x fewer samples)
    - band limit: SBM keeps only up to ~1343 Hz; this copy has content up to ~2021 Hz (everything above 1343 Hz removed by the downsampling / low-pass)
    - bit depth: this copy has ~16-bit resolution; SBM is 8-bit (quantisation noise ~48 dB below the signal)
    - EQ (SBM relative to this copy, per octave band): 55 Hz +0 dB, 110 Hz +0 dB, 220 Hz +4 dB, 440 Hz -0 dB, 880 Hz -1 dB
    - attack time: SBM 110 ms vs this copy 139 ms
    - length: SBM is cut at 739 ms; this copy runs 5015 ms (SBM truncated)
    - leftover is tonal around 336 Hz: harmonic balance / interpolation differences
    - harmonics (SBM minus copy, dB): +0 -0 -9 +0 -114
    - small blip at 655 ms, only in this copy: +10 dB jump in 50-100 Hz, 54 dB below the main sound (click / splice / thump)
    - time-resolved agreement: attack 0.99, tail 1.0, weakest 0.99 at 677 ms
  - Re-check against the Bibi Blocksberg - Der Magische Hexenkreis (Germany) copy (7032 Hz, band to 2018 Hz): identical, high-pass 0.716

## 20 Marimba
SBM: 8-bit, 3516 Hz, 616 ms, pitched (f0 166.0 Hz).
- **Preset (Every Path Ever style): Mallets -> Xylophone (hard mallet) | Marimba (the SoundFont maps it to GM 14, Xylophone)**
  - Hard-mallet wooden bar, stored at E3 +12 cents, 616 ms. 49 ms peak and a very fast decay (-92 dB/s, fully gone at -76 dB). The strongest components are at 332 Hz and 996 Hz, exactly 3:1 - the twelfth-tuned bars of a xylophone (a marimba's bars are tuned 1:4) - plus a weaker component an octave below. Mapped by the SoundFont to program 14, which in its 1-based numbering is GM Xylophone.
Corpus candidates checked: 369 (different recording 367, inconclusive 2); GAX-engine games checked: 1.
- **Same file, byte for byte, in earlier GBA games** (SBM re-uses this audio team's sample library; the GSF rips zero-fill sample tails the game never plays, so only the surviving bytes can be compared, and every one is equal): SpongeBob SquarePants - Battle for Bikini Bottom (2003-10-31)
- Same file re-used later in: SpongeBob SquarePants - Lights, Camera, Pants! (2005-10); Harry Potter and the Goblet of Fire (2005-11) [SBM sample = their bytes from 5933]; Harry Potter and the Goblet of Fire (2005-11) [SBM sample = their bytes from 48953]; Harry Potter and the Goblet of Fire (2005-11) [SBM sample = their bytes from 4829]; Harry Potter and the Goblet of Fire (2005-11) [SBM sample = their bytes from 4166]; Harry Potter and the Goblet of Fire (2005-11) [SBM sample = their bytes from 4240]; Harry Potter and the Goblet of Fire (2005-11) [SBM sample = their bytes from 4285]; Harry Potter and the Goblet of Fire (2005-11) [SBM sample = their bytes from 4255] and 31 more
- Source lead checked: Checked every sample of the SC-88-based banks of Ganbaru Watashi no Kakei Diary and SpongeBob's Atlantis SquarePantis (which hold SBM's kick, snare and flute) against this sample: no copy (all different recordings), so it is not one of those SC-88 tones.
- Source lead checked: Low-gate (0.5) padded re-scan of the 917 credited games for targets 1,4,5,6,12,13,20,22,23 (hits_low9): the top 25 unchecked archives per target (200 deep checks) are all different recordings; target 22 had no hit.
- **No copy of the same recording found** in any corpus.
- Closest waveform among the candidates: **Rebel Runner - Operation – Digital Code (PC∕DOS, 1996)/12-DCAREA11.MOD** (PC∕DOS, 1996) - different recording; fine detail 0.064 (high-pass 0.972, noise/breath part 0.064), fit 9.9 dB, attack 0.97, tail 0.99
- The top 8 closest-sounding candidates were also run through the full comparison: none is the same recording (fine detail does not line up), so they are different recordings that sound alike.
- Closest-sounding recording, full breakdown: **Medarot DS** (NDS, 2010-05-27) - `swar@1f33bc#11` - different recording; fine detail 0.130 (high-pass 0.129, noise/breath part 0.130), fit 0.0 dB, attack 0.09, tail 0.0; sounds-alike distance 9.34
    - resampled: SBM stores the sound with 0.431x the samples of this copy (downsampled, 2.3x fewer samples), polarity inverted
    - band limit: SBM keeps only up to ~1750 Hz; this copy has content up to ~4080 Hz (everything above 1750 Hz removed by the downsampling / low-pass)
    - bit depth: this copy has ~16-bit resolution; SBM is 8-bit (quantisation noise ~40 dB below the signal)
    - EQ (SBM relative to this copy, per octave band): 55 Hz -9 dB, 110 Hz -7 dB, 220 Hz +0 dB, 440 Hz +10 dB, 880 Hz +14 dB
    - attack time: SBM 40 ms vs this copy 0 ms
    - decay: SBM -137 dB/s vs this copy -16 dB/s
    - length: this copy is shorter - it covers only 5% of SBM's 616 ms
    - event at 6-227 ms: only in SBM sample (leftover 100% of the sound there, centred ~681 Hz)
- Closest-sounding recordings (spectral shape + volume envelope, any playback rate):
    - SpongeBob SquarePants - Lights, Camera, Pants! `6b97f0a3f42e` (earliest 2005-10) - spectrum off by 0.02 dB, envelope off by 0.21 dB, at x1.00 of its stored rate
    - m/Medarot DS (2010-05-27)(-)(Rocket Company)[NDS].7z `swar@1f33bc#11` (earliest 2010-05-27) - spectrum off by 7.67 dB, envelope off by 3.32 dB, at x2.38 of its stored rate
    - d/Disney's Tarzan (1999-06-29)(Eurocom)(Disney Interactive)[PS1].7z `03. Welcome To The Jungle.psf@15c660` (earliest 1999-06-29) - spectrum off by 5.24 dB, envelope off by 9.18 dB, at x0.50 of its stored rate
    - e/EarthBound [Mother 2 - Gyiyg no Gyakushuu] (1994-08-27)(HAL Laborato `015a Onett Night 1.spc:src26` (earliest 1994-08-27) - spectrum off by 8.02 dB, envelope off by 3.71 dB, at x1.30 of its stored rate
    - o/Otona no Onnaryoku Kentei (2007-06-28)(-)(Konami)[NDS].7z `swar@5a09dc#5` (earliest 2007-06-28) - spectrum off by 7.75 dB, envelope off by 4.42 dB, at x0.36 of its stored rate

## 21 Steel Drums
SBM: 8-bit, 3516 Hz, 292 ms, pitched (f0 167.0 Hz).
- **Preset (Every Path Ever style): Ethnic / Percussion -> Steel Drum (single pan note) | Steel Drums**
  - Steel pan note, stored at E3 +22 cents, 292 ms - the shortest tone in the set, cut while still sounding (-7 dB at the end). The note's partials at 334 Hz and 668 Hz are equally strong (octave-tuned pan note) with the sub-octave at -8 dB; decay -28 dB/s. Source traced: Roland L-CD1 'Latin Percussion #3 / P1 Steel Drum 1'.
Corpus candidates checked: 43 (same recording, with differences 20, identical 13, probably same recording, altered 5, different recording 4, uncertain 1); GAX-engine games checked: 0.
- **Same file, byte for byte, in earlier GBA games** (SBM re-uses this audio team's sample library; the GSF rips zero-fill sample tails the game never plays, so only the surviving bytes can be compared, and every one is equal): SpongeBob SquarePants - Battle for Bikini Bottom (2003-10-31)
- Same file re-used later in: SpongeBob SquarePants - Lights, Camera, Pants! (2005-10); Codename - Kids Next Door - Operation S.O.D.A. (?)
- **Source product: Roland L-CD1 (CD-ROM sample library for the S-550 / S-330 / W-30 samplers; shipped with the CD-5 CD-ROM drive, reviewed May 1989) - Latin Percussion #3 -> P1 Steel Drum 1**
  - The VGM Sound Sources sheet credits Super Mario World (1990-11-21, sample sn_g_steeldr), Heisei Inu Monogatari Bow: Pop'n Smash!! (1994) and J.League Super Soccer '95 (1995) with Roland L-CD1 "Latin Percussion #3 / P1 Steel Drum 1" ("part of the SNES SDK").
  - All three games hold SBM's steel drum recording (SMW verified sample by sample: same recording, attack 0.98 / tail 0.97 agreement).
  - Mario Artist: Paint Studio (N64), credited with Roland JV-1080 "PR-A 099 Steel Drums", also holds the same recording (verified: same recording, attack 0.90 / tail 0.91), so Roland carried this recording into its later ROM products.
  - Super Mario RPG (SNES, 1996-03-09) and Resident Evil (1996) are credited with Roland SOUND Canvas SC-88 "SC-55 Map | 115 000 Steel Drums" (the SC-55's own steel drum, 1991); both hold this same recording (0.94 / 0.92). So the L-CD1 steel drum went into the SC-55 (1991), the SC-88's SC-55 map (1994) and the JV-1080 (1994): one recording across Roland's whole line.
  - 16-bit pairwise cross-check (deep/xcheck2_21.json): Super Mario World (L-CD1 credit, 1990), Resident Evil (SC-88 "SC-55 Map 115 Steel Drums" credit, 1996), Kosodate Quiz My Angel (PS1, 1997), Secret Files 2 (NDS, 2009) and SBM agree with each other on the noise/attack part at 0.97-0.99; Mario Artist Paint Studio (JV-1080 "099 Steel Drums" credit) at 0.85-0.91; Super Mario RPG's SNES copy at 0.66-0.80 (degraded) - one recording from the L-CD1 through the SC-55/SC-88 to the JV-1080.
  - Every Path Ever does not list the L-CD1 yet (its own to-do note: "add l-cd1"). The same recording appears in EPE as Roland JV-1080 (1994) "Patch -> PR-A | 099 Steel Drums"; no EPE entry of this recording predates Super Mario World.
  - Effects SBM added relative to the source product's own copy (Super Mario World [Super Mario World - Super Mario Bros. 4], 3739 Hz content, 15-bit):
    - resampled: SBM stores the sound with 0.441x the samples of this copy (downsampled, 2.3x fewer samples)
    - band limit: SBM keeps only up to ~1692 Hz; this copy has content up to ~3739 Hz (everything above 1692 Hz removed by the downsampling / low-pass)
    - bit depth: this copy has ~15-bit resolution; SBM is 8-bit (quantisation noise ~44 dB below the signal)
    - EQ (SBM relative to this copy, per octave band): 55 Hz -8 dB, 110 Hz -2 dB, 220 Hz +1 dB, 440 Hz +0 dB, 880 Hz +2 dB
    - attack time: SBM 110 ms vs this copy 40 ms
    - decay: SBM -30 dB/s vs this copy -49 dB/s
    - length: SBM is cut at 292 ms; this copy runs 701 ms (SBM truncated)
    - leftover is tonal around 666 Hz: harmonic balance / interpolation differences
    - small blip at 209 ms, only in this copy: +9 dB jump in 50-100 Hz, 39 dB below the main sound (click / splice / thump)
    - time-resolved agreement: attack 0.98, tail 0.97, weakest 0.96 at 239 ms
- Earliest firm copy outside the GAX games: **Super Mario World [Super Mario World - Super Mario Bros. 4]** (SNES, 1990-11-21) - `01 Nintendo Logo.spc:src09` - same recording, with differences; fine detail 0.967 (high-pass 0.958, noise/breath part 0.967), fit 14.1 dB, attack 0.98, tail 0.97, same file in 6 rips
- Ear-to-ear closest copy: **''Butagee'' de Iin Janai** (PS1, 1998-02-26) - `ButageDeIinjyanai_36.psf@59f30` - identical; fine detail 0.991 (high-pass 0.996, noise/breath part 0.991), fit 29.8 dB, attack 1.0, tail 1.0
- Highest-fidelity copy (closest to the unaltered original): **Hudson x GReeeeN Live! DeeeeS!** (NDS, 2010-04-01) - `swar@28fb1c#1021` - identical; fine detail 0.983 (high-pass 0.996, noise/breath part 0.983), fit 26.2 dB, attack 1.0, tail 1.0; content to ~5208 Hz
  - What SBM's version has that this copy does not (the effects / edits):
    - resampled: SBM stores the sound with 0.318x the samples of this copy (downsampled, 3.1x fewer samples)
    - band limit: SBM keeps only up to ~1692 Hz; this copy has content up to ~5208 Hz (everything above 1692 Hz removed by the downsampling / low-pass)
    - bit depth: this copy has ~16-bit resolution; SBM is 8-bit (quantisation noise ~44 dB below the signal)
    - EQ (SBM relative to this copy, per octave band): 55 Hz -5 dB, 110 Hz -0 dB, 220 Hz +3 dB, 440 Hz +0 dB, 880 Hz +0 dB
    - length: SBM is cut at 292 ms; this copy runs 808 ms (SBM truncated)
    - leftover is tonal around 336 Hz: harmonic balance / interpolation differences
    - time-resolved agreement: attack 1.0, tail 1.0, weakest 0.99 at 0 ms

## 22 Banjo
SBM: 8-bit, 3516 Hz, 865 ms, pitched (f0 84.0 Hz).
- **Preset (Every Path Ever style): Plucked -> Banjo -> 5-string, picked | Banjo**
  - Picked banjo, stored at E2 +32 cents (84 Hz), 865 ms. 44 ms pluck peak, -8.3 dB/s decay. The brightest tonal sample in the set (centroid 620 Hz): the first ten harmonics all sit within 12 dB of each other - the twangy, head-resonated banjo spectrum - with a high noise floor between them (flatness 0.42: pick and head noise). 7.7 Hz flutter of ~10 cents.
Corpus candidates checked: 93 (different recording 93); GAX-engine games checked: 2.
- **Same file, byte for byte, in earlier GBA games** (SBM re-uses this audio team's sample library; the GSF rips zero-fill sample tails the game never plays, so only the surviving bytes can be compared, and every one is equal): SpongeBob SquarePants - Battle for Bikini Bottom (2003-10-31)
- Same file re-used later in: SpongeBob SquarePants - Lights, Camera, Pants! (2005-10); Camp Lazlo - Leaky Lake Games (2006-10); American Dragon - Jake Long - Rise of the Huntsclan (2006-10)
- Source lead checked: The home-console Lights, Camera, Pants! is credited with Northstar Productions Global Instruments Vol. 1 "PLK:WesternBanjo -> PLK:Banjo 1S*"; that version is not in the rip corpora, so it could not be compared.
- Source lead checked: Checked every sample of the SC-88-based banks of Ganbaru Watashi no Kakei Diary and SpongeBob's Atlantis SquarePantis (which hold SBM's kick, snare and flute) against this sample: no copy (all different recordings), so it is not one of those SC-88 tones.
- Source lead checked: Low-gate (0.5) padded re-scan of the 917 credited games for targets 1,4,5,6,12,13,20,22,23 (hits_low9): the top 25 unchecked archives per target (200 deep checks) are all different recordings; target 22 had no hit.
- **No copy of the same recording found** in any corpus.
- Closest waveform among the candidates: **Mezase! Shoujo Mangaka! Ciao Manga School** (NDS, 2006-11-09) - `swar@1722fc#20` - different recording; fine detail 0.342 (high-pass 0.648, noise/breath part 0.342), fit 2.2 dB, attack 0.66, tail 0.61
- The top 5 closest-sounding candidates were also run through the full comparison: none is the same recording (fine detail does not line up), so they are different recordings that sound alike.
- Closest-sounding recording, full breakdown: **Super Robot Taisen Alpha** (PS1, 2000-05-25) - `60 Time Diver.psf@13c9a0` - different recording; fine detail 0.072 (high-pass 0.372, noise/breath part 0.072), fit 0.8 dB, attack 0.5, tail 0.05, same file in 2 rips; sounds-alike distance 9.19
    - resampled: SBM stores the sound with 0.494x the samples of this copy (downsampled, 2.0x fewer samples), polarity inverted
    - band limit: SBM keeps only up to ~1758 Hz; this copy has content up to ~3556 Hz (everything above 1758 Hz removed by the downsampling / low-pass)
    - bit depth: this copy has ~16-bit resolution; SBM is 8-bit (quantisation noise ~34 dB below the signal)
    - EQ (SBM relative to this copy, per octave band): 55 Hz +0 dB, 110 Hz -0 dB, 220 Hz +4 dB, 440 Hz +2 dB, 880 Hz -3 dB
    - volume: first ~60 ms of SBM is +23 dB louder than the rest relative to this copy (attack boosted / compressed tail)
    - attack time: SBM 30 ms vs this copy 0 ms
    - decay: SBM -10 dB/s vs this copy -104 dB/s
    - length: this copy is shorter - it covers only 19% of SBM's 865 ms
- Closest-sounding recordings (spectral shape + volume envelope, any playback rate):
    - SpongeBob SquarePants - Battle for Bikini Bottom `ea8ae1d01c33` (earliest 2003-10-31, in 2 rips) - spectrum off by 0.02 dB, envelope off by 11.28 dB, at x1.00 of its stored rate
    - American Dragon - Jake Long - Rise of the Huntsclan `edde6b9add74` (earliest 2006-10) - spectrum off by 0.02 dB, envelope off by 16.0 dB, at x1.00 of its stored rate
    - Camp Lazlo - Leaky Lake Games `92be49e91e99` (earliest 2006-10) - spectrum off by 0.02 dB, envelope off by 16.18 dB, at x1.00 of its stored rate
    - s/Super Robot Taisen Alpha (2000-05-25)(Banpresto)[PS1].7z `60 Time Diver.psf@13c9a0` (earliest 2000-05-25, in 2 rips) - spectrum off by 6.63 dB, envelope off by 5.13 dB, at x2.00 of its stored rate
    - m/Mezase! Shoujo Mangaka! Ciao Manga School (2006-11-09)(-)(TDK Core)[ `swar@1722fc#20` (earliest 2006-11-09) - spectrum off by 7.82 dB, envelope off by 3.09 dB, at x1.73 of its stored rate

## 23 Synth Pad
SBM: 8-bit, 3516 Hz, 1370 ms, pitched (f0 84.0 Hz).
- **Preset (Every Path Ever style): Synth Pad -> Analog / Saw pad, chorused | Synth Pad (New Age)**
  - Sustained saw-type pad, stored at E2 +32 cents (84 Hz), 1.37 s; SBM's instrument starts 256 samples (~73 ms) into the stored sample. 36 ms attack, flat sustain (-0.6 dB/s). Broad harmonic series (0, -5, -14, -9, -30, -16, -18 ...) with a notch at the 5th harmonic, a slow 4 Hz pitch movement of +-50 cents and a 7 Hz, 2.6 dB level shimmer - detuned / chorused oscillators.
Corpus candidates checked: 147 (different recording 147); GAX-engine games checked: 0.
- Same file re-used later in: SpongeBob SquarePants - Lights, Camera, Pants! (2005-10) [SBM sample = their bytes from 256]
- SBM's instrument starts 256 samples (~73 ms) into the stored sample.
- Source lead checked: Checked every sample of the SC-88-based banks of Ganbaru Watashi no Kakei Diary and SpongeBob's Atlantis SquarePantis (which hold SBM's kick, snare and flute) against this sample: no copy (all different recordings), so it is not one of those SC-88 tones.
- Source lead checked: Low-gate (0.5) padded re-scan of the 917 credited games for targets 1,4,5,6,12,13,20,22,23 (hits_low9): the top 25 unchecked archives per target (200 deep checks) are all different recordings; target 22 had no hit.
- **No copy of the same recording found** in any corpus.
- Closest waveform among the candidates: **One Piece Gigant Battle** (NDS, 2010-09-09) - `swar@3938fc#12` - different recording; fine detail 0.045 (high-pass 0.307, noise/breath part 0.045), fit 5.4 dB, attack -0.03, tail 0.32
- The top 8 closest-sounding candidates were also run through the full comparison: none is the same recording (fine detail does not line up), so they are different recordings that sound alike.
- Closest-sounding recording, full breakdown: **Medarot DS** (NDS, 2010-05-27) - `swar@ae077c#4` - different recording; fine detail 0.019 (high-pass 0.069, noise/breath part 0.019), fit 1.8 dB, attack 0.17, tail 0.06; sounds-alike distance 6.75
    - resampled: SBM stores the sound with 1.461x the samples of this copy (upsampled), polarity inverted
    - this copy is duller than SBM (content only to ~1200 Hz vs SBM ~1758 Hz) - it is a more degraded copy, not the source of SBM's version
    - bit depth: this copy has ~16-bit resolution; SBM is 8-bit (quantisation noise ~44 dB below the signal)
    - EQ (SBM relative to this copy, per octave band): 55 Hz +4 dB, 110 Hz +0 dB, 220 Hz -1 dB, 440 Hz -12 dB, 880 Hz +5 dB
    - attack time: SBM 0 ms vs this copy 40 ms
    - length: SBM is cut at 1370 ms; this copy runs 4741 ms (SBM truncated)
    - leftover is tonal around 82 Hz: harmonic balance / interpolation differences
    - harmonics (SBM minus copy, dB): +0 +20 -4 +7 -20 +5 +0 +10
- Closest-sounding recordings (spectral shape + volume envelope, any playback rate):
    - m/Medarot DS (2010-05-27)(-)(Rocket Company)[NDS].7z `swar@ae077c#4` (earliest 2010-05-27) - spectrum off by 6.16 dB, envelope off by 1.18 dB, at x0.69 of its stored rate
    - p/Professor Layton and the Curious Village [Layton Kyouju to Fushigi n `swar@5baa9c#97` (earliest 2007-02-15) - spectrum off by 6.25 dB, envelope off by 1.5 dB, at x0.75 of its stored rate
    - f/Final Fantasy Crystal Chronicles - Echoes of Time (2009-01-29)(Squar `swar@5e019c#9` (earliest 2009-01-29) - spectrum off by 6.26 dB, envelope off by 1.68 dB, at x0.77 of its stored rate
    - f/Final Fantasy IV (2007-12-20)(Square)(Matrix)(Square Enix)[NDS].7z `swar@bc177c#4` (earliest 2007-12-20) - spectrum off by 6.43 dB, envelope off by 1.38 dB, at x0.42 of its stored rate
    - m/Mahou Shoujo Fancy CoCo (1996-09-13)(-)(Planning Office Wada)[PS1].7 `M36.psf@fc1c0` (earliest 1996-09-13) - spectrum off by 6.63 dB, envelope off by 1.07 dB, at x0.36 of its stored rate
