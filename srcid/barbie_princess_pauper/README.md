# Barbie as The Princess and the Pauper (GBA): where its samples came from

*Barbie as The Princess and the Pauper* (GBA, Vivendi Universal Games) shipped in North America on 2004-09-09.
Some listings give September 12 or 28. It uses the GAX engine. The SoundFont has 90 entries, which reduce to 14
distinct samples (#0–13 in `PRESET_DESCRIPTIONS.json`). Each was traced to the earliest game that already holds the
same recording, with the method of the [Ice Age](../ice_age/README.md) study:

1. **Fast scan.** Each sample was compared, pitch-aligned and cut to length, against every sample in the corpora:
   VGMRips, World of Game MODS, Zophar and JoshW (SPC/PSF/USF/GSF/PS2). The scan covered 11,326 archives dated up
   to Barbie's release. A match needs at least 0.875 similarity. The crash and timpani were checked from 0.6, the
   snare from 0.8.
2. **GAX siblings.** The sample banks of the other GAX games were compared directly.
3. **Credited games.** 1,109 games that the VGM Sound Sources sheet credits with sample libraries were rescanned
   at a lower threshold, at any date. This pass covered the 8 samples that had no copy yet.
4. **Deep check.** Every hit went through the deep same-recording comparator, 685 checks in all. The verdicts are
   *identical*, *same recording with differences*, *probably same (altered)* or *different*. Where a sample had
   thousands of hits (the harp had 17,415), the 150 earliest and the 150 best-scoring were checked.
5. **Source products.** The games holding each copy were looked up in the VGM Sound Sources sheet for credits
   that fit the instrument.

`PRESET_DESCRIPTIONS.json` describes every sample in Every Path Ever style. `COPIES.json` lists every confirmed
copy. A GAX entry holding the same data in several games is listed once per game, with its `sample_hash`.
`EFFECTS.json` lists what differs between Barbie's version and its earliest and best-fidelity copies. The
repository holds no samples, audio or SoundFont.

All 14 samples are 8-bit. The SoundFont stores them at 8,363 Hz, a tracker rate the ripper chose. The matching does
not depend on rate. The sample names (pizz1, harp1 …) come from the game's own GAX instrument names.

## Results

| # | sample | earliest copy before Barbie | date | verdict (scan score) | source product (sheet credit on a copy) |
|---|---|---|---|---|---|
| 10 | piano2 | *S.O.S.* (SNES, Human) | 1993-05-28 | probably same, altered (0.902) | **a Roland piano, probably**. *Sonic Advance* (GBA, 2001) credits Roland JV-2080 "PR-D 002 Piano 2" at the address of its copy, but that copy is only *probably same*. Other copies credit a Korg T1 piano (*Tales of Phantasia*) or a JV-2080 piano (*Chocobo's Dungeon 2*), so the product is not settled. Same recording with differences in *Kunio-kun* baseball (SNES, 1993-12-17); identical in *A-Train 4 Evolution* (PS1, 1994-12-03). 99 copies before Barbie |
| 4 | harp1 | *TwinBee Yahho!* (Konami GX arcade) | 1995-04-19 | identical (0.995) | **Roland SR-JV80-02 Orchestral "186 Harp 1"**. *Sonic Advance* credits it at the address of its identical copy, and *Vagrant Story* (PS1, 2000, also identical) credits the same preset. 100 copies before Barbie, about 60 identical. Two GAX games had it first: *Scooby-Doo! Mystery Mayhem* (2003-09-10) and *Spyro Orange* (2004-06-03), both identical |
| 8 | snaredrum7 | *Fire Emblem: Genealogy of the Holy War* (SNES) | 1996-05-14 | same recording, with differences (0.939) | none credited. Identical in two earlier GAX games: *Crash Nitro Kart* (2003-11-11) and *Catwoman* (2004-07-20). 28 GAX games hold the same data |
| 5 | piccolo1 | *Fantastic Dizzy* (Amiga) | 1993 | probably same, altered (0.880) | none. Weak: all 6 pre-release copies are *probably same* on pure-tone evidence only |
| 2 | oboe1 | *Machi* (PS1, Chunsoft) | 1999-01-28 | probably same, altered (0.888) | none. Weak, as for the piccolo |
| 3 | harpsichord1 | *Summon Night* (PS1) | 2000-01-06 | probably same, altered (0.887) | none. Weak: 1 hit |
| 13 | tubular1 | none before | | | later: identical in *Barbie and the Magic of Pegasus* (GAX, 2005) |
| 0, 1, 6, 7, 9, 11, 12 | pizz1, string1, crash1, timpani1, ice1, choir2, orch1 | none | | | |

**Barbie passed its sound set on to later GAX games.** The same data turns up in the next two Barbie games and in
other GAX games from late 2004 on:

- Oboe, harpsichord, harp, piccolo and snare: identical in *Barbie in the 12 Dancing Princesses* (2006).
- Harp, harpsichord, snare and tubular bell: identical in *Barbie and the Magic of Pegasus* (2005). Its piano is
  the same recording with differences.
- Oboe, harpsichord, harp and piccolo: identical in *The Polar Express* (2004-11).
- Many of the same samples are in *Looney Tunes Double Pack*, *The Sims 2: Pets*, *The Ant Bully*, *Enchanted* and
  others. The oboe match counts for less: it is close to a pure tone.

The harp and the snare were already in the GAX library before Barbie, as the table shows. The snare is the most
widespread sample: 28 GAX games from 2003 to 2007 hold it.

No copy was found anywhere for pizz1, string1, crash1, timpani1, ice1, choir2 or orch1. In the credited pass the
best scores were 0.72 (pizz1), 0.67 (string1), 0.80 (orch1) and under 0.6 for the crash and timpani. The ice1 had
nine fast-scan hits and two credited hits (best *Live A Live*, SNES, 1994, 0.887). The deep check called all of them
*different*.

## What Barbie changed (from `EFFECTS.json`)

Barbie is 8-bit throughout; most copies are 15–16-bit.

- **Harp:** downsampled 1.7× from the best copy (*Vandal Hearts II*, PS1) and kept to ~2.9 kHz (that copy reaches
  ~4.9 kHz). It is cut to 357 ms of 552 ms. The upper harmonics are 2–4 dB lower. The *TwinBee Yahho!* copy is
  duller than Barbie's, so it is not Barbie's direct source.
- **Piano:** downsampled 2.7× from the best copy (*Doko Demo Issho: Watashi na Ehon*, PS2, 2003) and kept to
  ~3.4 kHz (that copy reaches ~5.6 kHz). It is cut to 1,763 ms of 6,518 ms, with an 11 dB fade-out added and the
  attack 4 dB louder than the tail.
- **Snare:** the same data as the GAX copies. Against *Fire Emblem* it is cut to 172 ms of 450 ms and decays more
  slowly (−64 dB/s against −94 dB/s).
- **Oboe:** cut to 903 ms of 6,264 ms and kept to ~1.5 kHz, with the 440–880 Hz bands 5–7 dB lower and a much faster
  attack (79 ms against 734 ms).
- **Harpsichord:** cut to 787 ms of 1,748 ms and kept to ~4.2 kHz. The bass is 3–7 dB lower and the top 3–8 dB
  higher, with a faster attack (10 ms against 149 ms).
- **Piccolo, harpsichord, oboe, tubular bell:** the same sample count as the later GAX copies; only quantisation or
  interpolation differs.

## Sources

- Release date: [Nintendo World Report](https://www.nintendoworldreport.com/news/9883/vivendi-universal-releases-barbie-game)
  and [VGCollect](https://vgcollect.com/item/2919).
- GAX sibling dates: [Crash Nitro Kart (GBA) on Wikipedia](https://en.wikipedia.org/wiki/Crash_Nitro_Kart_(Game_Boy_Advance_video_game))
  and [Metacritic](https://legacy.prod.metacritic.com/game/game-boy-advance/crash-nitro-kart/details);
  [Catwoman on Wikipedia](https://en.wikipedia.org/wiki/Catwoman_(video_game)) and
  [VGTimes](https://vgtimes.com/games/catwoman-2004/release-dates/);
  [Spyro Orange on Wikiwand](https://wikiwand.com/en/Crash_Bandicoot_Purple_and_Spyro_Orange);
  [Scooby-Doo! Mystery Mayhem on Wikipedia](https://en.wikipedia.com/wiki/Scooby-Doo!_Mystery_Mayhem);
  [Action Man: Robot Atak on Grouvee](https://www.grouvee.com/games/154981-action-man-robot-atak/);
  [Kim Possible series on Wikipedia](https://en.wikipedia.org/wiki/Kim_Possible_(video_game_series)).
  Later GAX games are dated by year only.
- *Jimmy Neutron: Attack of the Twonkies* (GBA) holds an identical snare. The rip collection dates it 2002-09-13,
  but the game came out on 2004-09-13 ([Metacritic](https://legacy.prod.metacritic.com/game/game-boy-advance/the-adventures-of-jimmy-neutron-boy-genius-attack-of-the-twonkies/details)),
  four days after Barbie, so it is not counted as earlier.
- Fan tracker covers of console games (*Super Mario Bros. 3*, *Super Mario World 2*) matched the piano. They are
  dated by the game, not by when the file was made, so they are marked `fan_cover` and not counted as earliest.
- Sample library credits: the VGM Sound Sources sheet (the community spreadsheet of game sample sources).
- Corpora: [VGMRips](https://vgmrips.net/), [World of Game MODS](https://www.mirsoft.info/gamemods-archive.php),
  [Zophar's Domain](https://www.zophar.net/music) and [JoshW](https://projects.joshw.info/).
