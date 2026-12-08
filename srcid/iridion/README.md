# Iridion 3D and Iridion II (GBA): where their samples came from

*Iridion 3D* (GBA, Shin'en / Majesco) was released in North America on 2001-05-29, and *Iridion II* (Shin'en /
Majesco) on 2003-05-29. Both use Manfred Linzner's GAX engine. Each of the 41 samples in the two GM SoundFonts
(`Iridion_3D.sf2`: #0–23, `Iridion_2__GBA_.sf2`: #24–40) has been traced to the earliest game that already holds
the same recording. This used the same method as the Crash Bandicoot 2 study.

1. **Fast scan.** Each sample was compared, pitch-aligned and cut to length, against every sample in the corpora:
   VGMRips, World of Game MODS, Zophar and JoshW (SPC/PSF/USF/GSF/PS2). The scan covered 12,916 archives dated up
   to Iridion II's release. A match needs at least 0.875 similarity.
2. **GAX siblings.** The sample banks of the other GAX games were compared directly.
3. **Credited games.** 1,154 games that the VGM Sound Sources sheet credits with sample libraries were rescanned at
   a lower threshold, with matching from the middle of the sample. This pass covered the 37 samples that had no
   copy yet.
4. **Deep check.** Every hit went through the deep same-recording comparator. The verdicts are *identical*,
   *same recording with differences*, *probably same (altered)* or *different*. 4,292 hits were checked.
5. **Source products.** The games holding each copy were looked up in the VGM Sound Sources sheet for credits
   that fit the instrument.

`PRESET_DESCRIPTIONS.json` describes every sample in Every Path Ever style. `COPIES.json` lists every confirmed
copy. `EFFECTS.json` lists what differs between Iridion's version and its copies. The repository holds no samples,
audio or SoundFont.

Most Iridion 3D instruments are tuned at 3,516 Hz, so their 1.76 kHz band edge is a tuning artifact. The drums
are stored slowed down, which is why some band limits in `EFFECTS.json` read above 20 kHz. The matching does not
depend on rate. *Short Bass* (#12), *Bass* (#35) and *Synth Bass F#2* (#38) are duplicates of other samples in
their games, so 38 samples are distinct.

## Results

| # | game | sample | earliest copy before the game | date | verdict (scan score) | source product (sheet credit on a copy) |
|---|---|---|---|---|---|---|
| 13 | 3D | Cymbal 2 | *Final Fight* (Amiga) mod | 1991 | probably same, altered (weak: 0.68) | none (the Amiga game is not credited) |
| 17 | 3D | Cymbal 1 | *Final Fight* (Amiga) mod, the same sample as #13 | 1991 | probably same, altered (weak: 0.65) | none |
| 15 | 3D | Tom | *TaleSpin* (Genesis) | 1992 | probably same, altered (0.890) | none found; also *Greendog* (Genesis, 1992-12-07), *Burning Rubber* (Amiga, 1993) |
| 14 | 3D | Snare | *Chuck Rock 2* (Amiga) `chuck2end.mod` | 1993 | same recording, with differences (0.938) | none found; also *Sports Illustrated Championship Football & Baseball* (SNES, 1994-02) and 36 more copies, mostly SNES and PS1 |
| 21 | 3D | Kick | *Fantastic Voyage* (Amiga) `FANTASTIC_V_BRAIN.MOD` | 1994 | identical (1.000) | none |
| 4 | 3D | Orchestra Hit | *X-Men vs. Street Fighter* (CPS-2 arcade) | 1996 | same recording, with differences (0.898) | none fits; Capcom copies carry only other hit credits (Roland JV-1080 "Tekno Hit 1", SR-JV80-06 "Movin'Hit"). Also *Street Fighter Alpha 2* (1996-03-25), *FIFA: Road to World Cup 98* (SNES), *Vagrant Story* (PS1, 2000; best-fidelity copy) |
| 37 | II | Ride Cymbal | *X-Men vs. Street Fighter* (CPS-2 arcade) | 1996 | probably same, altered (0.80) | none found; firmer copy *Deus Ex* (PC, 2000-06-23) `MJ12.it`, same with differences (0.85); then *Crash Bandicoot 2: N-Tranced* (GBA GAX, 2003-01), same with differences (0.915) |
| 11 | 3D | Piano | none before | | | byte-identical in Linzner's later *Finding Nemo* (GBA GAX, 2003) |
| 36 | II | Hi-Hat | none before | | | later: *Metroid Prime Hunters* (DS, 2006-03-20), probably same (0.69, 30 ms only); that game is credited with the Microsoft GS Wavetable Synth "Standard Kit" open hi-hat (`OHH`), so this may be the Roland GS hi-hat. Weak |
| all others | | | none | | | |

No copy before release was found for the other 32 distinct samples:

- Iridion 3D: Iridion Pad, Genesis Piano, Genesis Bass, Choir, Prawl Piano, Strings, Tizien Bass, Pwa Bass,
  Synth Pad, Synth Strings, Shin'en Guitar, Pew Bass, Hi-Hat, Tiew Bass, Bass, Ride Cymbal.
- Iridion II: Guitar, Snare, Synth Bass 2, Piano, Kick, Galactic, Strings, Overdrive Guitar, Synth Strings,
  Snare 2, Timpani, Hi-Hat, Synth Bass A1, Reed.

Most of these are synth basses, pads and strings, the kind Shin'en built themselves. Some hit hard in the fast scan
(Choir, Synth Strings, Tizien Bass, Synth Bass A1) but every such hit came back *different recording* in the deep
check. That includes the closest later GAX sounds: the Choir against *Harry Potter and the Goblet of Fire* (0.908),
Synth Strings against *Barbie*, *The Polar Express* and *Kill Switch* (0.88–0.90), and Tizien Bass against
*Monster House*. *Synth Bass A1* (#39) is close to a pure tone, so it matched about 15,000 samples and none of those
matches means anything.

**The two games share nothing.** The best Iridion II vs Iridion 3D score is 0.855 (Iridion II Piano vs Iridion 3D
Synth Strings), and that is a different recording. Iridion II's sound set was made anew.

**Iridion II and Crash Bandicoot 2 share a ride.** Iridion II's ROM contains CB2's ride sample (`a3099e16ccc2`)
byte for byte, beside the ride its SoundFont uses. CB2's ride was traced to *Ape Escape* (1999-05-31) and is
byte-identical in Linzner's *Powerpuff Girls: Him and Seek* (2002-10-29). Iridion II's ride is an edited version
of that sound (below). Its earliest copy found here is the Capcom CPS-2 ride from 1996, so the ride is older than
*Ape Escape*.

## What Iridion changed (from `EFFECTS.json`)

All the copies are downsampled in Iridion, and most are 8-bit where the copy is 14–16-bit.

- **Orchestra Hit:** kept to ~1.76 kHz (the *X-Men vs. Street Fighter* copy goes to ~2.8 kHz, *Vagrant Story* to
  ~5.7 kHz). It is cut at 1,917 ms of 3,902 ms and faded out by about 25 dB (decay −21 dB/s against −5 dB/s).
- **Snare:** downsampled 1.5×, and it rings longer than the *Chuck Rock 2* copy, which covers only 52% of it.
- **Ride (Iridion II):** cut to 65 ms (98 ms in the CPS-2 copy, 218 ms in *Deus Ex*). It is brighter than every
  copy: +4/+5 dB at 3.5/7 kHz against the CPS-2 copy, +7/+10 dB against *Deus Ex*, and +14/+21 dB against
  CB2's. The highs were boosted before it went into the game.
- **Cymbals 1 and 2 (Iridion 3D):** 11 dB less at 55 Hz than the *Final Fight* sample, and they ring much longer
  (−9 dB/s against −39 dB/s). The two agree only loosely, so this pair is weak evidence.
- **Kick:** identical data to the *Fantastic Voyage* sample.
- **Tom:** matches only about half its length in each copy.

## Sources

- Release dates: [Iridion 3D on Wikipedia](https://en.wikipedia.org/wiki/Iridion_3D) and [Iridion II on
  Wikipedia](https://en.wikipedia.org/wiki/Iridion_II).
- Sample library credits: the VGM Sound Sources sheet (the community spreadsheet of game sample sources).
- Corpora: [VGMRips](https://vgmrips.net/), [World of Game MODS](https://www.mirsoft.info/gamemods-archive.php),
  [Zophar's Domain](https://www.zophar.net/music) and [JoshW](https://projects.joshw.info/).
