# Ice Age (GBA): where its samples came from

*Ice Age* (GBA, Artificial Mind and Movement / Ubi Soft) was released in North America on 2002-03-18. Sources
give dates from March 17 to 19. It uses the GAX engine. The SoundFont has 37 entries, which reduce to 16 distinct
samples (#0–15 in `PRESET_DESCRIPTIONS.json`). Each was traced to the earliest game that already holds the same
recording, with the method of the [Crash Bandicoot 2](../crash_bandicoot_2/README.md) and
[Iridion](../iridion/README.md) studies:

1. **Fast scan.** Each sample was compared, pitch-aligned and cut to length, against every sample in the corpora:
   VGMRips, World of Game MODS, Zophar and JoshW (SPC/PSF/USF/GSF/PS2). The scan covered 12,328 archives dated up
   to Ice Age's release. A match needs at least 0.875 similarity. The Timpani never reached that, so its hits were
   checked from 0.6.
2. **GAX siblings.** The sample banks of the other GAX games were compared directly.
3. **Credited games.** 1,170 games that the VGM Sound Sources sheet credits with sample libraries were rescanned
   at a lower threshold, at any date. This pass covered the 9 samples that had no copy, or only a weak one.
4. **Deep check.** Every hit went through the deep same-recording comparator, 1,041 checks in all. The verdicts
   are *identical*, *same recording with differences*, *probably same (altered)* or *different*.
5. **Source products.** The games holding each copy were looked up in the VGM Sound Sources sheet for credits
   that fit the instrument.

`PRESET_DESCRIPTIONS.json` describes every sample in Every Path Ever style. `COPIES.json` lists every confirmed
copy. `EFFECTS.json` lists what differs between Ice Age's version and its earliest and best-fidelity copies. The
repository holds no samples, audio or SoundFont.

All 16 samples are 8-bit. The SoundFont stores them at 8,363 Hz, a tracker rate the ripper chose. The matching does
not depend on rate. The sample names come from the ripper, so names like "Snare-like Noise" are guesses.

## Results

| # | sample | earliest copy before Ice Age | date | verdict (scan score) | source product (sheet credit on a copy) |
|---|---|---|---|---|---|
| 0 | Pizzicato | *Top Landing* (Taito Air System arcade) | 1988-09 | same recording, with differences (0.979) | **Roland S-50 library "S50 Strings Piz1"** (L-CD1 credit on *Star Fox*). Identical in *Super Smash T.V.* (SNES, 1992-02) and *Star Fox* (SNES, 1993-02-21) |
| 8 | Strings | *Aqua Jack* (Taito Z arcade) | 1990-08 | probably same, altered (0.893) | **Roland S-50 library strings** ("S50 Strings Mon", L-CD1 credit on *Star Fox*). Identical in *Star Fox* (1993-02-21) |
| 10 | Sustained Synth (single-cycle) | *Zelda: A Link to the Past* (SNES) | 1991-11-21 | same recording, with differences (0.968) | none certain. Also *Star Fox* (1993). Weak: it is a 51 ms single-cycle loop, and such loops look alike easily |
| 1 | Timpani | *Final Fantasy V* (SNES) | 1992-12-06 | probably same, altered (0.742) | **Roland S-50 library "S50 Timpani 2"** (L-CD1 credit on *Star Fox*; *Final Fantasy V* is credited with L-CD1 "P9 Timpani"). Same recording with differences in *Star Fox* (1993-02-21), *Romancing SaGa 2*, *Yoshi's Island* and the *Star Fox 2* prototype. Moderate: scan scores are only 0.70–0.78 |
| 2 | Synth Kick | *Shin Momotarou Densetsu* (SNES, Hudson) | 1993-12-24 | same recording, with differences (0.879) | none credited. A very common kick: 24 copies, mostly Japanese, including Neo Geo games from 1994. Identical in *Persona 2: Tsumi* (PS1, 1999) and *Tokimeki Memorial 3* (PS2, 2001) |
| 4 | Snare-like Noise (N0007; a crash or wash) | *Castlevania: Vampire's Kiss* (SNES, KCE Osaka) | 1995-07-21 | same recording, with differences (0.914) | unclear: the sheet credits that game with Alesis D4 snares plus uncredited "Orch Crash", "Open Hat" and "Snare". The copy covers only 68% of Ice Age's sound |
| 5 | Snare-like Noise (N0008) | *Castlevania: Vampire's Kiss* | 1995-07-21 | identical (1.000) | as #4: Alesis D4 "05 Classic" / "71 Pop Shot", or the uncredited "Snare" |
| 3 | Tom | *Sangokushi Eiketsuden* (SNES, Koei) | 1995-12-28 | same recording, with differences (0.985) | **Yamaha RX7 "H.Tom"** (credit on *Street Fighter Alpha 3*). 15 copies before Ice Age, including *Mario Kart: Super Circuit* (GBA, 2001) |
| 7 | Flute | *Final Fantasy VI* (PS1 port) | 1999-03-11 | probably same, altered (0.989) | none. Weak: this is 1 of 453 hits checked, all the others *different* |
| 9 | Sustained Synth (N0025) | none before | | | later: *Shrek 2* (GAX, 2004), probably same, altered |
| 15 | Snare-like Noise (N0035) | none before | | | later: identical in *Maya the Bee: Sweet Gold* (GAX, 2005-04) |
| 6, 11–14 | Sustained Synth (N0010), Brass, breathy Sustained Synth (N0032), Plucked Tones (N0033, N0034) | none | | | |

**Ice Age shares four samples with *Star Fox*.** Pizzicato and Strings are byte-for-byte identical to the
*Star Fox* (SNES, 1993) samples, and the Timpani and the single-cycle synth are the same recordings. The sheet
credits *Star Fox* with the Roland L-CD1 CD-ROM, which carries the Roland S-50 library, including "S50 Strings
Piz1" and "S50 Timpani 2". Ice Age most likely took these from that library, or from another game, rather than
from *Star Fox* itself. Older copies of the Pizzicato (*Top Landing*, 1988) and the Strings (*Aqua Jack*, 1990)
show the sounds were in use well before *Star Fox*.

**Ice Age passed samples on to later GAX games.** The Crash Bandicoot 2 trace found its Pizzicato and Tom in much
older games. Ice Age came out ten months before *Crash Bandicoot 2* (2003-01) and holds the same Pizzicato, Tom and
Timpani. So CB2 most likely got them from Ice Age's sound set. Later GAX games reuse more of Ice Age's samples:

- Pizzicato: identical in *Crash Bandicoot 2*, *Finding Nemo* (2003) and *Shrek 2* (2004).
- Strings: identical in *Powerpuff Girls: Him and Seek* (2002-10-29).
- N0008 snare: identical in *Finding Nemo*. The N0007 crash in the same game is the same recording, with differences.
- N0035 noise: identical in *Maya the Bee: Sweet Gold* (2005).
- Tom: the same recording, with differences, in *Codename: Kids Next Door* (2004) and *everGirl* (2005).

No copy was found anywhere for the Brass, the two Plucked Tones, or the N0010 and N0032 synths. The Flute and the
Plucked Tone (N0033) each had hundreds of scan hits, mostly from Amiga modules and SNES games. All of them came back
*different* or *uncertain* in the deep check except one Flute match (above), which counts as weak.

## What Ice Age changed (from `EFFECTS.json`)

Ice Age is 8-bit throughout; most copies are 15–16-bit.

- **Pizzicato:** downsampled 1.5× from the *Top Landing* copy and kept to ~4 kHz (that copy reaches ~6 kHz). It is
  cut to 115 ms of 1,750 ms and dies away much faster (−144 dB/s against −38 dB/s). It also swells in over 50 ms
  where the copy attacks in 10 ms.
- **Strings:** the same data as *Star Fox* at 8-bit, cut to 524 ms of 746 ms. Against *Aqua Jack* it is also
  downsampled 1.2×, with the upper harmonics 4–5 dB lower.
- **Timpani:** the same sample count as the *Star Fox* copy. It is cut to 512 ms of 633 ms, with a −26 dB fade-out
  added. There is a small low thump at 306 ms that no copy has.
- **Tom:** downsampled 2–3× and kept to ~1.2 kHz (the best copy reaches ~3 kHz), cut to 312 ms and faded out by
  about 16 dB.
- **N0007 crash:** about 400 ms is added after the point where the Castlevania copy ends (855–1,256 ms), and the
  sound fades out by 29 dB. Ice Age's sound is the longer one.
- **N0008 snare:** the same data as *Castlevania*; only the quantisation differs.
- **Synth Kick:** 11 dB less at 55 Hz and 3 dB more at 1.8 kHz than the best copy (*Nottori Daisakusen*, GBA), with
  a softer attack.
- **Single-cycle synth:** one 51 ms cycle of a longer note.

## Sources

- Release date: [Ice Age on Wikipedia](https://en.wikipedia.org/wiki/Ice_Age_(2002_video_game)) and
  [Metacritic](https://legacy.prod.metacritic.com/game/game-boy-advance/ice-age/details).
- Sample library credits: the VGM Sound Sources sheet (the community spreadsheet of game sample sources).
- Corpora: [VGMRips](https://vgmrips.net/), [World of Game MODS](https://www.mirsoft.info/gamemods-archive.php),
  [Zophar's Domain](https://www.zophar.net/music) and [JoshW](https://projects.joshw.info/).
