# Martin Schiøler's GAX games: where the shared samples came from

[`SAMPLE_USAGE.md`](SAMPLE_USAGE.md) groups the samples of Martin Schiøler's 86 GAX games (from the uploaded
SoundFonts) into 1,433 distinct recordings. This study traces the 81 most-shared groups (G0000–G0080, each used
in 5 to 28 of his games) to other games that hold the same recording, with the method of the
[Ice Age](../ice_age/README.md) and [Crash Bandicoot 2](../crash_bandicoot_2/README.md) studies, made more thorough:

1. **Fast scan.** Each group's longest member was compared, pitch-aligned and cut to length, against every
   sample in 14,181 archives dated up to 2006-12-31: VGMRips (3,078), World of Game MODS (6,170), JoshW
   SPC/PSF/PSF2/USF/GSF/2SF/GCN/HES/3DO (4,684) and the N64 USF sets (249). A hit needs a scan score of at least
   **0.80** (earlier studies used 0.85–0.875). 7,689 archives had at least one hit.
2. **Deep check of every candidate.** Every hit of 0.80 or more was run through the deep same-recording
   comparator, up to **3 samples per archive and target**, not just the earliest and best: 27,146 checks.
   1,145 copies came out *identical*, *same recording with differences* or *probably same (altered)*.
3. **Pairwise cross-check.** For every group with copies, every confirmed copy was compared with every other
   copy, and with Schiøler's sample, at the copies' own fidelity (145,174 copy-to-copy pairs). A copy
   that agrees with few of the others is listed in `COPIES.json` under `low_agreement_copies`; it is more
   likely a look-alike than the same recording.
4. **Source products.** The games holding each copy were looked up in the VGM Sound Sources sheet for credits
   whose program fits the instrument. Counts are distinct credited games.

`COPIES.json` lists every confirmed copy per group, with dates, verdicts, scan scores, the pairwise result
and the credits. The repository holds no samples, audio or SoundFonts.

## Results: groups with a copy older than Schiøler's first use

Source products for these groups, from SoundFonts, sheet credits and the earlier studies, are in
[`SOURCES.md`](SOURCES.md); the 17 named products were tested again in [`PRODUCT_CHECK.md`](PRODUCT_CHECK.md)
(4 confirmed, 7 strong, 4 probable, 2 weak). The best-quality version of each group's sound (same recording, a clean recreation of a
synthetic wave, or the closest GS-font sound) and its GM program / GS bank or GS drum kit and note are in
[`BEST_MATCH.md`](BEST_MATCH.md). Two dates in the table below were corrected after the first version: the Side Stick's
"1988 *Super Mario Bros. 3*" copy is a fan-made `.it` module, and Wave 7's "1992 *Monkey Island 2*" copy is an `.xm`
module, a format from 1994. Both are dropped. The copy counts and agreement figures still include them.

"First use" is the earliest year of the group's games in `SAMPLE_USAGE.csv`. "Agreement" is the share of
copy-to-copy pairs that the cross-check also judged the same recording.

| group | label | his games | first use | earliest older copy | date | verdict (scan) | older / all copies | agreement | sheet credits on copies (games) |
|---|---|---|---|---|---|---|---|---|---|
| G0043 | Kick Drum | 7 | 2001 | *Dynamite League (Taito H System)* | 1990 | probably same recording, altered (0.841) | 8 / 11 | 78% of 110 | Roland | SOUND Canvas SC-55 · 017 POWER (1) |
| G0060 | piccolo1 | 5 | 2004 | *Magicland Dizzy (Amiga, 1991)* | 1991 | probably same recording, altered (0.851) | 20 / 20 | 17% of 380 | Roland | SOUND Canvas SC-8850 · 000 074 Flute (1); Roland | SOUND Canvas SC-8850 · 001 074 Flute 2 : (1) |
| G0049 | Wave 7 | 6 | 2003 | *DragonGun* (Data East arcade) | 1992 | probably same recording, altered (0.818) | 17 / 24 | 99% of 650 | — |
| G0053 | Snare | 5 | 2002 | *Snakes (Amiga, 1992)* | 1992 | probably same recording, altered (0.850) | 52 / 65 | 99% of 4,160 | Roland | SOUND Canvas SC-55 · 017 POWER (1); KORG | M1 · 09 Drums #1 (1) |
| G0034 | tabla3 | 8 | 2002 | *Street Fighter II - Champion Edition (CP System)* | 1992-04 | probably same recording, altered (0.861) | 22 / 33 | 98% of 1,056 | Roland | SOUND Canvas SC-88 · 115 000 Steel Drums (1); Roland | SOUND Canvas SC-88 · 001 STANDARD (1) |
| G0050 | bongo2 | 6 | 2003 | *SegaSonic the Hedgehog (Sega System 32)* | 1993-06 | probably same recording, altered (0.870) | 18 / 20 | 86% of 380 | Kurzweil | Orchestral ROM · 978 Orch Percussion1 (1); Roland | L-CD1 · Sanza 1 (1) |
| G0010 | bongo1 | 15 | 2003 | *V Goal Soccer* | 1994 | same recording, with differences (0.967) | 164 / 211 | 88% of 44,310 | Digidesign | SampleCell II CD-ROM Library #1 · Tablas (2); KORG | 01R/W · A09 Total Kit (2) |
| G0006 | bongo3 | 22 | 2003 | *Virtual Soccer [J.League Super Soccer] (1994-03-18)(Probe)(Hudson)[SNES]* | 1994-03-18 | probably same recording, altered (0.933) | 80 / 114 | 94% of 12,656 | Roland | SOUND Canvas SC-88 · 009 ROOM (2); Roland | SOUND Canvas SC-88 · 050 ETHNIC (2) |
| G0028 | Bongo | 9 | 2003 | *Virtual Soccer [J.League Super Soccer] (1994-03-18)(Probe)(Hudson)[SNES]* | 1994-03-18 | same recording, with differences (0.925) | 167 / 215 | 99% of 46,010 | Roland | SOUND Canvas SC-8850 · 049 ORCHESTRA (3); Digidesign | SampleCell II CD-ROM Library #1 · Tablas (2) |
| G0070 | bongo4 | 5 | 2004 | *Virtual Soccer [J.League Super Soccer] (1994-03-18)(Probe)(Hudson)[SNES]* | 1994-03-18 | same recording, with differences (0.878) | 87 / 109 | 99% of 11,772 | Roland | SOUND Canvas SC-88 Pro · 001 STANDARD 1 (2); Roland | SOUND Canvas SC-8850 · 001 STANDARD 1 (2) |
| G0012 | Side Stick | 13 | 2004 | *Yuujin no Furi Furi Girls (SNES)* | 1994-07-01 | same recording, with differences (0.902) | 95 / 129 | 100% of 16,770 | Ensoniq | Mirage DSK-8 · Latin Percussion (1); Ensoniq | Mirage DSK-8 · Orchestral Percussion (1) |
| G0057 | chinesedrum4 | 5 | 2002 | *Samurai Shodown II* | 1994-10-28 | same recording, with differences (0.924) | 19 / 41 | 92% of 1,640 | Apple | Logic Pro · Carribean Steel Drums (1); EastWest | Symphonic Orchestra · Orch chimes (1) |
| G0080 | Wave 20 | 5 | 2002 | *Quiz King of Fighters* | 1995-02-25 | same recording, with differences (0.809) | 6 / 6 | 93% of 30 | — |
| G0004 | harp1 | 23 | 2002 | *TwinBee Yahho! - Fushigi no Kuni de Ooabare!! (Konami GX)* | 1995-04-19 | same recording, with differences (0.946) | 45 / 69 | 67% of 4,692 | InVision | Lightware 1 Stratus · CONCERT HARP (2); Roland | SOUND Canvas SC-88 Pro · 007 000 Harpsichord (1) |
| G0048 | Flute | 6 | 2002 | *Far East Of Eden - Kabuki Klash* | 1995-07-28 | probably same recording, altered (0.975) | 9 / 16 | 68% of 240 | — |
| G0066 | Banjo | 5 | 2002 | *Earthworm Jim 2 (1995-11)(Shiny)(Playmates)[SNES]* | 1995-11 | probably same recording, altered (0.857) | 5 / 7 | 79% of 42 | — |
| G0000 | snaredrum7 | 28 | 2003 | *Fire Emblem - Seisen no Keifu (1996-05-14)(Intelligent Systems)(Nintendo)[SNES]* | 1996-05-14 | same recording, with differences (0.885) | 4 / 5 | 100% of 20 | — |
| G0031 | clav1 | 8 | 2004 | *Mahou Shoujo Fancy CoCo (1996-09-13)(-)(Planning Office Wada)[PS1]* | 1996-09-13 | probably same recording, altered (0.972) | 10 / 11 | 78% of 110 | — |
| G0017 | oboe1 | 11 | 2004 | *Neo Atlas (1998-02-26)(Artdink)[PS1]* | 1998-02-26 | probably same recording, altered (0.855) | 4 / 4 | 25% of 12 | — |
| G0045 | Glockenspiel | 7 | 2002 | *''Butagee'' de Iin Janai (1998-02-26)(-)(Shangri-La)[PS1]* | 1998-02-26 | probably same recording, altered (0.913) | 6 / 10 | 67% of 90 | Apple | Logic Pro · Celesta (1) |
| G0072 | Wave 14 | 5 | 2002 | *Toys Dream (1998-11-26)(Mediamuse)(KSS)[PS1]* | 1998-11-26 | probably same recording, altered (0.864) | 1 / 2 | 100% of 2 | — |
| G0065 | French Horn | 5 | 2003 | *Light Fantasy Gaiden - Nyanyan ga Nyan (1999-10-21)(Will)(Tonkin House)[PS1]* | 1999-10-21 | probably same recording, altered (0.919) | 3 / 6 | 27% of 30 | — |
| G0059 | harpsichord1 | 5 | 2004 | *Summon Night (2000-01-06)(Flight-Plan)(Banpresto)[PS1]* | 2000-01-06 | probably same recording, altered (0.887) | 1 / 1 | — | — |
| G0067 | Wave 12 | 5 | 2002 | *Seireiki Rayblade (2000-03-23)(Winkysoft)[PS1]* | 2000-03-23 | probably same recording, altered (0.939) | 1 / 1 | — | — |
| G0032 | Pad Strings | 8 | 2005 | *Pokemon Stadium 2 [Pocket Monsters Stadium Kin Gin] [ut] (2000-12-14)(Nintendo EAD)(Nintendo)[N64]* | 2000-12-14 | probably same recording, altered (0.835) | 4 / 4 | 50% of 12 | — |

## Groups whose only copies are in other GAX-library games

Every copy of these groups is in a game that shares the GAX sample library: GBA games by other GAX licensees
(Tantalus, Vicarious Visions) and DS games by studios that also made GAX games (WayForward, Artificial Mind and
Movement, Braingame). *Attack of the Twonkies* (2002) is older than Schiøler's first use of bassdrum1 and crash1, but
it is a GAX game too. These copies show where the bank travelled. They do not point to a source outside it.

| group | label | first use | copy | date | verdict (scan) |
|---|---|---|---|---|---|
| G0001 | bassdrum1 | 2003 | *Jimmy Neutron: Attack of the Twonkies (GBA)* | 2002-09-13 | identical (1.000) |
| G0016 | crash1 | 2005 | *Jimmy Neutron: Attack of the Twonkies (GBA)* | 2002-09-13 | probably same recording, altered (0.801) |
| G0003 | Sine Wave | 2001 | *My Animal Centre in Africa (2006-12-24)(Braingame)(Europress)[NDS]* | 2006-12-24 | same recording, with differences (0.990) |
| G0054 | flute_01 | 2005 | *American Dragon Jake Long - Attack of the Dark Dragon (Prototype) (2005-12-21)(WayForward)(Buena Vista)[NDS]* | 2005-12-21 | identical (0.954) |
| G0055 | 1_chuckb | 2003 | *Tony Hawk's Underground (conv) (2003-10-27)(Vicarious Visions)(Activision)[GBA]* | 2003-10-27 | identical (1.000) |
| G0056 | 1_chuckd | 2003 | *Tony Hawk's Underground (conv) (2003-10-27)(Vicarious Visions)(Activision)[GBA]* | 2003-10-27 | identical (1.000) |
| G0073 | Wave 15 | 2006 | *Monster House (2006-07-18)(Artificial Mind and Movement)(THQ)[NDS]* | 2006-07-18 | identical (0.990) |
| G0074 | Wave 16 | 2006 | *Monster House (2006-07-18)(Artificial Mind and Movement)(THQ)[NDS]* | 2006-07-18 | identical (0.998) |

## Groups with no copy found

48 of the 81 groups have no confirmed copy in the corpora: string1, orch1, Phew Bass, Hi-Hat, marimba1, syguitar5, hiphophihat1, pizz1, synthbass1, Timpani, Choir Organ, Wave 1, Synth Kick, ice1, Rock Saw, bd01, disty1, hiphopsnare1, Female Choir, Snare, Wave 2, Synth Strings, Low Strings, Wave 3, crashbass1, synth3, trumpet1, Wave 4, Harp, Wave 5, Wave 6, suspence1, Brass, string1, Wave 8, choir2, Wave 9, Timpani, Wave 10, Wave 11, Wave 13, Clean Guitar, Clean Guitar, Wave 17, Wave 18, Wave 19, Glockenspiel, Accordion.
A few (Harp, choir2, Wave 13) had only *uncertain* verdicts. Many "Wave N" groups are short single-cycle
or synthetic waves that may have been made for these games.

## How far to trust this

- **Short percussion is the weak spot.** The bongos (G0006, G0010, G0028, G0050, G0070), the Side Stick and the
  Snare each have 20–215 copies, mostly from 1992–1995 Japanese games. Pairwise agreement is high (86–100%),
  so these are one widespread recording each. But a short hit has little detail, and the earliest copy is only
  the earliest one *in these corpora*. The sheet credits on copy games are scattered (General MIDI modules,
  SampleCell, KORG). The products in [`SOURCES.md`](SOURCES.md) come from SoundFonts that label these hits with
  their Roland GS kit and note, not from these credits.
- **Low agreement means look-alikes.** piccolo1 (17%), oboe1 (25%) and French Horn (27%) have copies that
  mostly disagree with each other. Treat their earliest copy as a candidate, not a finding.
- **Credits are weak throughout.** No group has a product credited on more than three of its copy games.
  On their own the credits are leads, not attributions; [`SOURCES.md`](SOURCES.md) names a product only where
  they agree with SoundFont labels and dates.
- The 0.80 gate and 3 samples per archive found far more candidates than before. The deep check rejected
  about 95% of them.
- **Some groups mix recordings.** The scan used each group's longest member. A later member-by-member check
  found that eight groups hold more than one recording: bongo3, bongo1, ice1, Wave 3, Wave 4, Banjo, Wave 13
  and Clean Guitar. In bongo3, ice1, Wave 3, Wave 4 and Clean Guitar the longest member is not the main recording.
  The copies and dates above belong to the longest member. [`SOURCES.md`](SOURCES.md) lists the recordings in
  each mixed group and what each one is.
- **synthbass1 (G0015) and Choir Organ (G0019) were not in this scan.** A duplicate rule carried over from the
  SpongeBob study removed them. Choir Organ was scanned there (SpongeBob Movie sample #7); synthbass1 had only
  the later SoundFont and credited-bank passes. Both were later scanned against every SoundFont the other
  groups were (the two GS reference fonts included); that found Choir Organ in a *Paper Mario* font and nothing
  for synthbass1.
