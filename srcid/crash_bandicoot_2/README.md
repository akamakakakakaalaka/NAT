# Crash Bandicoot 2: N-Tranced (GBA): where its samples came from

*Crash Bandicoot 2: N-Tranced* (GBA, Vicarious Visions / Universal Interactive) was released in North America on
2003-01-07. Its music is by Manfred Linzner and uses his GAX engine. Each of the 24 samples in the game's GM SoundFont
has been traced to the earliest game that already holds the same recording. This used the same method as the SpongeBob
Movie and Madagascar studies.

1. **Fast scan.** Each sample was compared, pitch-aligned and cut to length, against every sample in the corpora: VGMRips,
   World of Game MODS, Zophar and JoshW (SPC/PSF/USF/GSF/PS2). The scan covered 10,767 archives dated up to the release.
   A match needs at least 0.875 similarity.
2. **GAX siblings.** The sample banks of 136 other GAX games were compared directly.
3. **Credited games.** 1,139 games that the VGM Sound Sources sheet credits with sample libraries were rescanned at a
   lower threshold, with matching from the middle of the sample. This pass covered the 14 samples that had no copy yet.
4. **Deep check.** Every hit went through the deep same-recording comparator: aligned waveform, high-pass detail,
   aperiodic part, per-band correlation and segment checks. The verdicts are *identical*, *same recording with
   differences*, *probably same (altered)* or *different*. 1,230 hits were checked.
5. **Source products.** The games holding each copy were looked up in the VGM Sound Sources sheet for credits that fit
   the instrument.

`PRESET_DESCRIPTIONS.json` describes every sample in Every Path Ever style. `COPIES.json` lists every confirmed copy.
`EFFECTS.json` lists what differs between CB2's version and its copies. The repository holds no samples, audio or
SoundFont.

The SoundFont's sample rates are the ripper's tuning rates; the drums are stored slowed down, at 87–215 kHz. The
matching does not depend on rate. *Snare 2* is a byte-identical duplicate of *Snare*, so there are 23 distinct samples.

## Results

| # | sample | earliest copy before CB2 | date | verdict (scan score) | source product (sheet credit on a copy) |
|---|---|---|---|---|---|
| 10 | Pizzicato | *Top Landing* (Taito Air System arcade) | 1988-09 | same recording, with differences (0.979) | **Roland S-50 library "S50 Strings Piz1"** (L-CD1 credit on *Star Fox*, identical copy, 1993-02-21) |
| 21 | Kick | *Snakes* (Amiga) mod | 1992 | probably same (covers 81%) | EastWest *Dance/Industrial* kicks (credit on *Pandemonium!*); first firm copy: *Sports Illustrated Championship Football & Baseball* (SNES, 1994-02), same with differences (0.991) |
| 13 | Synth Pad | *Total Carnage* (SNES) | 1993-11 | probably same (pure-tone evidence only) | none found; every copy is a plain sawtooth, so the match is weak |
| 11 | Pick Bass | *Angelique* (SNES, Koei) | 1994-09-23 | probably same (0.940) | **Roland SC-88 "035 Picked Bass"** (credit on *Super Puyo Puyo Tsuu*, identical copy); first firm copy: *Ryuuko no Ken 2* (SNES, 1994-12-21); identical in *Breath of Fire III* (1997) |
| 4 | Snare (and Snare 2) | *Lady Stalker* (SNES, Climax/Taito) | 1995-04-01 | probably same (0.885) | none found; first firm copy: *Ball Bullet Gun* (SNES, 1995-12-01) |
| 2 | Tom | *Sangokushi Eiketsuden* (SNES, Koei) | 1995-12-28 | same recording, with differences (0.995) | **Yamaha RX7 "H.Tom"** (1988; credit on *Street Fighter Alpha 3*, identical copy); identical in *Umi no Nushi Tsuri* (1996), *Lunar* (1998), *Mario Kart: Super Circuit* (2001) |
| 19 | Jaws Bass | *Dengeki PS Disc 02* (PS1) | 1997 | probably same (0.971) | none found; identical in *Chocobo's Dungeon 2* (1998-12-23), *Chocobo Racing*, *Persona 2*, *RPG Maker II* |
| 5 | Marimba | *Ape Escape* (PS1) | 1999-05-31 | probably same (0.890) | **E-mu Proteus/1 "045 Wide Marimba"** (credit on *Ape Escape*) |
| 3 | Ride Cymbal | *Ape Escape* (PS1) | 1999-05-31 | same recording, with differences (0.773, below 0.875) | none found; byte-identical in Linzner's *Powerpuff Girls: Him and Seek* (GBA, 2002-10-29), the earliest ≥0.875 copy |
| 0 | Phew Bass | *Custom Robo* (N64) | 1999-12-08 | same with differences, pure-tone evidence only | none; weak (that copy is duller than CB2's, so it is not CB2's source) |
| 9 | Arabian Flute | *Kisou Jidaigeki Sugoroku: Shinobi no Roku* (PS1) | 2000-10-05 | same recording, with differences (0.946) | none found; also *True Love Story 3* (PS2, 2001), *.hack Part 3* (2002) |
| 8 | Hi-Hat | *Tony Hawk's Pro Skater 4* (GBA, GAX) | 2002-10 | identical data (1.000) | none; CB2's copy is the first 3,639 of THPS4's 5,062 samples |
| 6, 14 | Arabian Piano 1 and 2 | none | | | |
| 7, 17 | Tio-b-wew Bass, Tiowew Bass | none | | | |
| 12 | Timpani | none | | | |
| 15, 20 | Crackle Bass, Tiew Bass | none | | | (#15 and #20 are two takes of one patch, 0.90 alike) |
| 16 | Powder Guitar | none | | | |
| 18 | Fargo | none | | | |
| 22 | Choir Organ | none | | | |
| 23 | Cymbal | none | | | |

The 11 samples with no earlier copy are mostly sustained synth and "ethnic" tones: the Arabian piano and flute
family, the Tio-b-wew / Tiowew / Phew vocal-formant synth basses, the crackle basses, Fargo and the guitar. Several of
these turn up only in Linzner's later GAX games (*Shrek 2*, *Finding Nemo*, *Crash Nitro Kart*). Kick, Snare, Pizzicato,
Jaws Bass, Fargo, Choir Organ, Pick Bass and Arabian Piano 2 all appear there byte-identical. These look like samples
Linzner made or edited for this game and then reused, rather than ones lifted from earlier games. None of them
matched SpongeBob Movie or Madagascar samples.

## What CB2 changed (from `EFFECTS.json`)

The same pattern shows up across all the samples. Every copy is 14–16-bit; CB2's are 8-bit, with quantisation noise
about 34–46 dB below the signal. CB2 also resampled them to fewer samples, which removes the top of the band:

- Pizzicato: kept to about 1.7 kHz (the *Top Landing* copy goes to about 2.5 kHz).
- Ride: kept to about 7.9 kHz (the *Ape Escape* copy goes to 20 kHz).
- Tom: kept to about 515 Hz (the *Lunar* copy goes to about 1.3 kHz).
- Flute: kept to about 4.2 kHz (the copies go to about 7 kHz).

Most samples are also truncated:

- Pizzicato: 273 ms of a 4.2 s file.
- Tom: 620 ms of 3.0 s.
- Pick Bass: 633 ms of 7.8 s.
- Jaws Bass: 105 ms of 176–455 ms.

Beyond resampling and cutting, some samples have edits of their own:

- **Ride:** the attack was softened (first 60 ms about 8 dB down) and the tail raised (+13 dB; decay −31 dB/s against
  −106 dB/s). The ride rings longer in CB2.
- **Marimba:** EQ with a +5 dB bump at 440 Hz and 3–4 dB less at 110–220 Hz; faded out about 24 dB by the end.
- **Arabian Flute:** lows cut by 6–9 dB (55–220 Hz), +2–3 dB at 440–1760 Hz, and a 23 dB fade-out. The breathy
  556 ms onset of the source phrase is gone; CB2's starts within 10 ms.
- **Pizzicato:** CB2's version swells in over about 139 ms; the source attacks in 30 ms. The two-hump envelope comes
  from that.
- **Kick:** highs cut by 4–5 dB at 3.5–7 kHz.

Copies flagged *pure-tone evidence only* (Synth Pad, Phew Bass) agree only on a plain waveform. They are listed for
completeness but are weak evidence.
