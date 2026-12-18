# Product check (v2)

The first trace named a source product for 17 of the 81 groups. This check tests each of those again, with a
version table per drum group and five tests, so that each product is the *first* module that had the recording
and each confidence rests on stated criteria. Data: the same-recording comparisons with Bill90's SoundFont and
ColomboGMGS2 (both built from GS sound sets), the freely distributed SoundFonts already scanned, the game copies,
and the VGM Sound Sources sheet (release dates, drum set lists, game credits). No audio is stored here.

## Method

- **Version table.** For each drum group, every sample that a kit of the two GS fonts plays at the group's note was
  compared with the group, kit by kit. The fonts label their kits by module: Bill90's "(GS)", "(88)" and "(88pro)"
  kits; ColomboGMGS2's "Standard SC55", "Standard MT-32", "Ethnic (SC-88Pro)" and "Asia (SC-8820)". The pitch
  search ran three times: 100-cent steps; then 10-cent and 2-cent steps around the best six peaks (a narrow peak
  between grid points had made ColomboGMGS2's SC-55 "Mute High Conga" look like a different recording of G0070);
  then on the attack only, because a shorter font sample dilutes a whole-sample correlation (ColomboGMGS2's SC-55
  "Open High Conga" covers 86% of G0006's recording: 0.41 on the whole sample, same recording at 0.978 in the deep
  comparator). The deep same-recording comparator judges every pair; the best of the three passes counts.
- **A, identity.** At least two independent font samples hold the recording (same recording or identical). Copies
  of one font sample in other fonts keep its exact name and count once. Fonts ripped from Schiøler's own games
  are left out. For pitched groups, every sample of the two GS fonts named like the instrument was also compared;
  if three or more differently named samples match only part of the sound, the match is not specific and does not count.
- **B, label.** A font names the module version for this recording: a kit with that label plays it at the group's
  note, or the sample's own name carries a tag ("SC88 …", "[88] …", "… -SC88P"); a sample tag overrides its
  kit's label. A "(GS)" kit label only dates the kit to the SC-55 era. For pitched sounds, a sheet credit for the
  same instrument at two or more independent games holding the recording also counts.
- **C, first.** Earlier modules of the line are ruled out: the SC-55 (1991) is the first GS module; the SC-55 has no
  ETHNIC drum set (sheet drum set lists); a kit labelled with the earlier version plays another sound at the note;
  or the earlier module's sound was compared and is a different recording.
- **D, dates.** The module's release year (sheet) is not later than the first firm game copy. "Probably same"
  copies older than the module are listed as a caution.
- **E, credits.** Sheet credits for the same kind of sound (drum sets for drums, the instrument for pitched
  sounds) among the games holding the recording, counted once per developer, against the base rate.
- **Conflict.** A kit with the product's own label (for the SC-55, also a "(GS)" kit) none of whose samples at the
  note holds the recording.

**Tiers.** *confirmed*: A, B (a font label), C and D, with no caution, no conflict, no equally old product, and
either two independent labels or a first firm copy older than every later version that a font names. *strong*:
A, B (or a "(GS)"-era label) and D. *probable*: the product rests on credits or names, or font matches are not
specific. *weak*: a control-checked look-alike only.

## Result

| group | sound | source product (v2) | first report | v2 | A | B | C | D | first firm copy | why |
|---|---|---|---|---|---|---|---|---|---|---|
| G0012 | Side Stick | Roland SOUND Canvas SC-55 (1991), GS standard drum set (and later GS modules) | strong | **confirmed** | yes | label | yes | yes | 1994-07-01 *Yuujin no Furi Furi Girls (SNES)* | 16 independent font samples hold it; labelled SC-55 at the key; the SC-55 (1991) is the first GS module |
| G0028 | Bongo | Roland SOUND Canvas SC-55 (1991), GS standard drum set (and later GS modules) | strong | **confirmed** | yes | label | yes | yes | 1994-03-18 *Virtual Soccer [J.League Super Soccer] (SNES)* | 29 independent font samples hold it; labelled SC-55 at the key; the SC-55 (1991) is the first GS module |
| G0057 | chinesedrum4 | Roland SOUND Canvas SC-88 (1994), GS ETHNIC drum set | strong | **confirmed** | yes | label | yes | yes | 1994-10-28 *Samurai Shodown II* | 3 independent font samples hold it; labelled SC-88 at the key; the SC-55 has no ETHNIC drum set (sheet drum set list) |
| G0070 | bongo4 | Roland SOUND Canvas SC-55 (1991), GS standard drum set (and later GS modules) | strong | **confirmed** | yes | label | yes | yes | 1994-03-18 *Virtual Soccer [J.League Super Soccer] (SNES)* | 14 independent font samples hold it; labelled SC-55 at the key; the SC-55 (1991) is the first GS module |
| G0004 | harp1 | Roland SR-JV80-02 Orchestral (1992-11) | probable | **strong** | yes | credits | — | yes | 1995-04-19 *TwinBee Yahho! - Fushigi no Kuni de Ooabare!! (Konami GX)* | 16 independent font samples hold it; credited at two independent games that hold it |
| G0006 | bongo3 | Roland SOUND Canvas SC-55 (1991), GS standard drum set (and later GS modules); the same recording is in two fonts of Roland JV drum waves (JV-80, 1991) | strong | **strong** | yes | label | yes | yes | 1997 *The King of Fighters '97 (Neo Geo)* | 42 independent font samples hold it; labelled SC-55 at the key; the SC-55 (1991) is the first GS module; the JV-80 (1991) is as old |
| G0010 | bongo1 | Roland SOUND Canvas SC-55 (1991), GS standard drum set (and later GS modules) | strong | **strong** | yes | label | yes | yes | 1994 *V Goal Soccer* | 32 independent font samples hold it; labelled SC-55 at the key; the SC-55 (1991) is the first GS module; a kit with the same label plays another sound there |
| G0034 | tabla3 | Roland SOUND Canvas SC-88 (1994), GS ETHNIC drum set | strong | **strong** | yes | label | yes | yes | 1997-01-31 *Pikiinya! (SNES)* | 8 independent font samples hold it; labelled SC-88 at the key; the SC-55 has no ETHNIC drum set (sheet drum set list); "probably same" copies from 1992-04 predate it |
| G0043 | Kick Drum | Roland GS JAZZ drum set, first on the SOUND Canvas SC-55 (1991) by kit label; this recording verified on the SC-88 (1994) | probable | **strong** | yes | (GS) era | yes | yes | 1995-10-13 *Tokimeki Memorial - Forever With You (PS1)* | 9 independent font samples hold it; only "(GS)" kit labels date it to the SC-55 era; the SC-55 (1991) is the first GS module, and its drum sets include JAZZ; "probably same" copies from 1990 predate it |
| G0053 | Snare | Roland GS BRUSH drum set, first on the SOUND Canvas SC-55 (1991) by kit label; this recording verified on the SC-88 (1994) | strong | **strong** | yes | (GS) era | yes | yes | 1995-03-21 *Turf Hero (SNES)* | 15 independent font samples hold it; only "(GS)" kit labels date it to the SC-55 era; the SC-55 (1991) is the first GS module, and its drum sets include BRUSH |
| G0080 | Wave 20 | Roland GS BRUSH drum set, first on the SOUND Canvas SC-55 (1991) by kit label | strong | **strong** | yes | (GS) era | yes | yes | 1995-02-25 *Quiz King of Fighters* | 5 independent font samples hold it; only "(GS)" kit labels date it to the SC-55 era; the SC-55 (1991) is the first GS module, and its drum sets include BRUSH |
| G0048 | Flute | Roland SOUND Canvas SC-88 (1994) | probable | **probable** | — | — | yes | yes | 1996-09-20 *Wizardry Gaiden IV - Throb of the Demon's Heart (SNES)* | no font sample holds it; the SC-55 and SC-88 Pro flutes are different recordings (SpongeBob Movie study) |
| G0049 | Wave 7 | Roland SOUND Canvas SC-55 (1991) | probable | **probable** | — | credits | — | yes | 1994-07-08 *RoboTrek [SlapStick] (SNES)* | font matches are not specific (6 different xylophone samples match part of it); credited at two independent games that hold it |
| G0050 | bongo2 | Roland SOUND Canvas SC-88 Pro (1996), GS ETHNIC drum set | probable | **probable** | — | label | yes | yes | 1998-12-23 *Chocobo's Dungeon 2 [Chocobo no Fushigi na Dungeon 2] (PS1)* | fewer than two independent font samples hold it; labelled SC-88 Pro at the key; the SC-88's ETHNIC set plays another sound at note 75 (Bill90's SoundFont "D#4 Open High Conga", fine detail 0.09); "probably same" copies from 1993-06 predate it |
| G0079 | Accordion | Roland SOUND Canvas SC-88 (1994) | strong | **probable** | — | — | — | yes | 1998-08-27 *The King of Fighters Kyo (PS1)* | no font sample holds it |
| G0045 | Glockenspiel | Roland GS sound set (SOUND Canvas line) | weak | **weak** | — | — | — | yes | —  | no font sample holds it |
| G0065 | French Horn | Roland SOUND Canvas SC-88 (1994) | weak | **weak** | — | — | — | yes | 2003-08-07 *Summon Night 3 (PS2)* | no font sample holds it |

Tiers: 4 confirmed, 7 strong, 4 probable, 2 weak (first report: 10 strong, 5 probable, 2 weak).

## Per group

### G0004 harp1: strong

**Roland SR-JV80-02 Orchestral (1992-11)** — 186 Harp 1.

- Identity: 16 independent font sample(s) hold it (30 firm holders, 0 probable).
- Dates: product 1992-11; first firm copy 1995-04-19 *TwinBee Yahho! - Fushigi no Kuni de Ooabare!! (Konami GX)*.
- Credits (9 developers hold it): InVision · Lightware 1 Stratus 2/9 (p = 0.002; CONCERT HARP).
- Earlier study: Barbie study: identical copies in Sonic Advance and Vagrant Story, both credited with SR-JV80-02 "186 Harp 1".
- Lead: the JV-80 (1991) has a "017 Harp 1" wave; whether it is this recording is not known.
- Note: other credits at games holding it name the SC-55, SC-88 Pro and SC-8850 "047 Harp" (Metal Max 2 Kai, Paper Mario, Fullmetal Alchemist Dual Sympathy) and InVision Lightware "CONCERT HARP" (only at copies with fine detail 0.37 and 0.44); ColomboGMGS2's "Roland Cel Harp C#6" also matches (same recording, 0.92) but carries no module label.

### G0006 bongo3: strong

**Roland SOUND Canvas SC-55 (1991), GS standard drum set (and later GS modules); the same recording is in two fonts of Roland JV drum waves (JV-80, 1991)** — Open High Conga (note 63), main recording.

- Identity: 42 independent font sample(s) hold it (58 firm holders, 1 probable).
- Labelled GS kit (SC-55 era): Bill90's SoundFont.sf2: "D#4 Open High Conga" (kit "BRUSH(GS)"); Bill90's SoundFont.sf2: "D#4 Open High Conga" (kit "ELECTRIC(GS)"); Bill90's SoundFont.sf2: "D#4 Open High Conga" (kit "JAZZ(GS)") and 3 more.
- Labelled SC-88: Bill90's SoundFont.sf2: "D#4 Open High Conga" (kit "DANCE(88)"); Bill90's SoundFont.sf2: "D#4 Open High Conga" (kit "STANDARD2(88)"); 64_Trump_Collection_Soundfont.sf2: "Instr_0D_Smp_0D" (kit "SC-88 Kit").
- Labelled JV line (JV-80): Silverspring15.sf2: "JVCongHiORev2(L)" (sample name); Jv_drums.sf2: "CONGA_HI" (font name).
- Labelled SC-55: ColomboGMGS2.sf2: "Open High Conga" (kit "GS Standard SC55"); ColomboGMGS2.sf2: "Open High Conga" (kit "Standard SC55"); ColomboGMGS2.sf2: "Open High Conga" (kit "XG Standard SC55").
- Kit: Bill90's SoundFont, GS kit (SC-55 era): BRUSH(GS)@63, ELECTRIC(GS)@63, JAZZ(GS)@63, ORCHESTRA(GS)@63 … play "D#4 Open High Conga" — identical, fine detail 0.98.
- Kit: Bill90's SoundFont, SC-88: STANDARD2(88)@63 play "D#4 Open High Conga" — identical, fine detail 0.98.
- Kit: ColomboGMGS2, SC-55: GS Standard SC55@63, Standard SC55@63, XG Standard SC55@63 play "Open High Conga" — same recording, with differences, fine detail 0.98.
- First: the SC-55 (1991) is the first GS module.
- Dates: product 1991; first firm copy 1997 *The King of Fighters '97 (Neo Geo)*.
- Lead: the rkhive "Jv_drums" font ("CONGA_HI") and a Fanon Park font ("JVCongHiORev2") hold it too: the JV-80 (1991, wave "110 Conga Hi") may share it.

### G0010 bongo1: strong

**Roland SOUND Canvas SC-55 (1991), GS standard drum set (and later GS modules)** — Low Conga (note 64).

- Identity: 32 independent font sample(s) hold it (40 firm holders, 1 probable).
- Labelled MT-32 set: Chaos Bank V1.9 (12Mb).sf2: "Low Conga" (kit "CM-64/32 (MT-32)"); Chaos Bank V1.9.sf2: "Low Conga" (kit "CM-64/32 (MT-32)").
- Labelled SC-88 Pro: Chaos Bank V1.9 (12Mb).sf2: "Low Conga" (kit "Drum [Brush] -SC88P"); Chaos Bank V1.9 (12Mb).sf2: "Low Conga" (kit "Drum [Orch] -SC88P"); Chaos Bank V1.9 (12Mb).sf2: "Low Conga" (kit "Drum [TR909] -SC88P") and 3 more.
- Labelled SC-88: 64_Trump_Collection_Soundfont.sf2: "Instr_0D_Smp_0E" (kit "SC-88 Kit").
- Labelled SC-55: ColomboGMGS2.sf2: "Open Low Conga" (kit "GS Standard SC55"); ColomboGMGS2.sf2: "Open Low Conga" (kit "Standard SC55"); ColomboGMGS2.sf2: "Open Low Conga" (kit "XG Standard SC55").
- Kit: Bill90's SoundFont, GS kit (SC-55 era): BRUSH(GS)@64, ELECTRIC(GS)@64, JAZZ(GS)@64, ORCHESTRA(GS)@64 … play "D#4 Open High Conga" — different recording, fine detail 0.14 (does not hold it).
- Kit: Bill90's SoundFont, SC-88: STANDARD2(88)@64 play "D#4 Open High Conga" — different recording, fine detail 0.14 (does not hold it).
- Kit: ColomboGMGS2, SC-55: GS Standard SC55@64, Standard SC55@64, XG Standard SC55@64 play "Open Low Conga" — same recording, with differences, fine detail 0.99.
- First: the SC-55 (1991) is the first GS module.
- Dates: product 1991; first firm copy 1994 *V Goal Soccer*.
- Credits (9 developers hold it): Yamaha · MU2000EX 2/9 (p = 0.0007; 127 001 StndKit#, 127 002 StndKit2); Roland · SOUND Canvas SC-8850 3/9 (p = 0.01; 000 027 Jazz Gt, 001 STANDARD 1).
- Conflict: Bill90's SoundFont "BRUSH(GS)" note 64: "D#4 Open High Conga" (fine detail 0.14).
- Lead: the JV-80 (1991) has a "111 Conga Lo" wave; the rkhive "Jv_drums" CONGA_LO scored fine detail 0.91 but "different recording".
- Note: Bill90 plays its "D#4 Open High Conga" at several conga notes of its (GS) kits, so its rows may be font substitution, not the module's own sample.

### G0012 Side Stick: confirmed

**Roland SOUND Canvas SC-55 (1991), GS standard drum set (and later GS modules)** — Side Stick (note 37).

- Identity: 16 independent font sample(s) hold it (28 firm holders, 17 probable).
- Labelled SC-55: ColomboGMGS2.sf2: "Side Stick" (kit "GS Standard SC55"); ColomboGMGS2.sf2: "Side Stick" (kit "Standard SC55"); ColomboGMGS2.sf2: "Side Stick" (kit "XG Standard SC55").
- Labelled MT-32 set: Chaos Bank V1.9 (12Mb).sf2: "Side Stick" (kit "CM-64/32 (MT-32)"); Chaos Bank V1.9.sf2: "Side Stick" (kit "CM-64/32 (MT-32)").
- Labelled SC-88 Pro: Chaos Bank V1.9 (12Mb).sf2: "Side Stick" (kit "Drum [Brush] -SC88P"); Chaos Bank V1.9 (12Mb).sf2: "Side Stick" (kit "Drum [Orch] -SC88P"); Chaos Bank V1.9 (12Mb).sf2: "Side Stick" (kit "Drum [TR909] -SC88P") and 3 more.
- Kit: Bill90's SoundFont, GS kit (SC-55 era): BRUSH(GS)@37, ELECTRIC(GS)@37, JAZZ(GS)@37, ORCHESTRA(GS)@37 … play "C#2 Side Stick" — probably same recording, altered, fine detail 0.79 (probable only).
- Kit: Bill90's SoundFont, SC-88: STANDARD2(88)@37 play "C#2 Side Stick" — probably same recording, altered, fine detail 0.79 (probable only).
- Kit: ColomboGMGS2, SC-55: GS Standard SC55@37, Standard SC55@37, XG Standard SC55@37 play "Side Stick" — same recording, with differences, fine detail 0.92.
- First: the SC-55 (1991) is the first GS module.
- Dates: product 1991; first firm copy 1994-07-01 *Yuujin no Furi Furi Girls (SNES)*.
- Lead: the D-70 (1990) has a "SIDE STICK" tone; not checked.

### G0028 Bongo: confirmed

**Roland SOUND Canvas SC-55 (1991), GS standard drum set (and later GS modules)** — Mute High Conga (note 62).

- Identity: 29 independent font sample(s) hold it (44 firm holders, 4 probable).
- Labelled GS kit (SC-55 era): Bill90's SoundFont.sf2: "D4 Mute High Conga" (kit "BRUSH(GS)"); Bill90's SoundFont.sf2: "D4 Mute High Conga" (kit "ELECTRIC(GS)"); Bill90's SoundFont.sf2: "D4 Mute High Conga" (kit "JAZZ(GS)") and 3 more.
- Labelled SC-88: Bill90's SoundFont.sf2: "D4 Mute High Conga" (kit "DANCE(88)"); Bill90's SoundFont.sf2: "D4 Mute High Conga" (kit "STANDARD2(88)"); ma:850: "Conga High Muted" (kit "Rhythm FX (SC-88)") and 2 more.
- Labelled MT-32 set: ColomboGMGS2.sf2: "Conga High Muted" (kit "GS Standard MT-32"); ColomboGMGS2.sf2: "Conga High Muted" (kit "Standard MT-32"); ColomboGMGS2.sf2: "Conga High Muted" (kit "XG Standard MT-32") and 2 more.
- Labelled SC-88 Pro: Chaos Bank V1.9 (12Mb).sf2: "Mute High Conga" (kit "Drum [Brush] -SC88P"); Chaos Bank V1.9 (12Mb).sf2: "Mute High Conga" (kit "Drum [Orch] -SC88P"); Chaos Bank V1.9 (12Mb).sf2: "Mute High Conga" (kit "Drum [TR909] -SC88P") and 3 more.
- Labelled SC-55: ColomboGMGS2.sf2: "Mute High Conga" (kit "GS Standard SC55"); ColomboGMGS2.sf2: "Mute High Conga" (kit "Standard SC55"); ColomboGMGS2.sf2: "Mute High Conga" (kit "XG Standard SC55").
- Kit: Bill90's SoundFont, GS kit (SC-55 era): BRUSH(GS)@62, ELECTRIC(GS)@62, JAZZ(GS)@62, ORCHESTRA(GS)@62 … play "D4 Mute High Conga" — same recording, with differences, fine detail 0.94.
- Kit: Bill90's SoundFont, SC-88: STANDARD2(88)@62 play "D4 Mute High Conga" — same recording, with differences, fine detail 0.94.
- Kit: ColomboGMGS2, SC-55: GS Standard SC55@62, Standard SC55@62, XG Standard SC55@62 play "Mute High Conga" — same recording, with differences, fine detail 0.97.
- First: the SC-55 (1991) is the first GS module.
- Dates: product 1991; first firm copy 1994-03-18 *Virtual Soccer [J.League Super Soccer] (SNES)*.
- Credits (16 developers hold it): Roland · SOUND Canvas SC-8850 6/16 (p = 0.0002; 000 027 Jazz Gt, 001 STANDARD); Roland · SOUND Canvas SC-88 3/16 (p = 0.04; 001 STANDARD, 009 ROOM); Roland · JV-1080 2/16 (p = 0.08; 001 HouseDrumSet, 002 JazzDrumSet1).
- Lead: ColomboGMGS2's "Standard MT-32" kit holds it as "Conga High Muted"; the SC-55 has an MT-32 set of its own, so this does not date it.

### G0034 tabla3: strong

**Roland SOUND Canvas SC-88 (1994), GS ETHNIC drum set** — Tabla Na (note 58).

- Identity: 8 independent font sample(s) hold it (13 firm holders, 0 probable).
- Labelled SC-88 Pro: ColomboGMGS2.sf2: "Tabla Na" (kit "Ethnic (SC-88Pro)").
- Labelled SC-88: Bill90's SoundFont.sf2: "58=Tabla Na" (kit "ETHNIC(88)").
- Kit: Bill90's SoundFont, SC-88: ETHNIC(88)@58 play "58=Tabla Na" — same recording, with differences, fine detail 0.98.
- Kit: ColomboGMGS2, SC-88 Pro: Ethnic (SC-88Pro)@58 play "Tabla Na" — identical, fine detail 0.99.
- First: the SC-55 has no ETHNIC drum set (sheet drum set list).
- Dates: product 1994; first firm copy 1997-01-31 *Pikiinya! (SNES)*; older "probably same" copies: 1992-04.
- Lead: the SR-JV80-01 Pop card (1992-02) has five "Tabla" waves; not checked.

### G0043 Kick Drum: strong

**Roland GS JAZZ drum set, first on the SOUND Canvas SC-55 (1991) by kit label; this recording verified on the SC-88 (1994)** — Jazz Kick 1 (GS JAZZ drum set, note 36).

- Identity: 9 independent font sample(s) hold it (11 firm holders, 1 probable).
- Labelled SC-88: ChoriumRevA.sf2: "[88] Jazz Kick1" (sample name).
- Labelled GS kit (SC-55 era): Bill90's SoundFont.sf2: "B2 Jazz Kick1" (kit "BRUSH(GS)"); Bill90's SoundFont.sf2: "B2 Jazz Kick1" (kit "JAZZ(GS)").
- Kit: Bill90's SoundFont, GS kit (SC-55 era): BRUSH(GS)@36, JAZZ(GS)@36 play "B2 Jazz Kick1" — same recording, with differences, fine detail 0.88.
- First: the SC-55 (1991) is the first GS module, and its drum sets include JAZZ.
- Dates: product 1991; first firm copy 1995-10-13 *Tokimeki Memorial - Forever With You (PS1)*; older "probably same" copies: 1990.
- Earlier study: SpongeBob Movie study: Ganbaru Watashi no Kakei Diary (DS) holds it identical; its drums are credited to the SC-88 map drum sets.

### G0045 Glockenspiel: weak

**Roland GS sound set (SOUND Canvas line)** — Vibraphone.

- Identity: 0 independent font sample(s) hold it (0 firm holders, 7 probable).
- Dates: product date unknown; first firm copy none.

### G0048 Flute: probable

**Roland SOUND Canvas SC-88 (1994)** — SC-88 Map 074 000 Flute.

- Identity: 0 independent font sample(s) hold it (0 firm holders, 0 probable).
- First: the SC-55 and SC-88 Pro flutes are different recordings (SpongeBob Movie study).
- Dates: product 1994; first firm copy 1996-09-20 *Wizardry Gaiden IV - Throb of the Demon's Heart (SNES)*.
- Earlier study: SpongeBob Movie study: Summon Night X (DS) holds it identical and is credited with "SC-88 Map 000 074 Flute".
- Note: Bill90's "Sine.c7" also scored as the same recording but is a pure-tone look-alike and is not counted.

### G0049 Wave 7: probable

**Roland SOUND Canvas SC-55 (1991)** — 014 Xylophone.

- Identity: 4 independent font sample(s) hold it (9 firm holders, 5 probable); not specific: cams wood xylo c8, cams wood xylo f8, sc88 xylophone c7, xylo looped e4, xylo_72 all match part of it.
- Dates: product 1991; first firm copy 1994-07-08 *RoboTrek [SlapStick] (SNES)*.
- Credits (3 developers hold it): Roland · SOUND Canvas SC-55 2/3 (p = 0.0002; 014 Xylophone).

### G0050 bongo2: probable

**Roland SOUND Canvas SC-88 Pro (1996), GS ETHNIC drum set** — Mute Low Conga (note 75).

- Identity: 1 independent font sample(s) hold it (3 firm holders, 3 probable).
- Labelled SC-88 Pro: ColomboGMGS2.sf2: "Mute Low Conga" (kit "Ethnic (SC-88Pro)").
- Kit: Bill90's SoundFont, SC-88: ETHNIC(88)@75 play "D#4 Open High Conga" — different recording, fine detail 0.09 (does not hold it).
- Kit: ColomboGMGS2, SC-88 Pro: Ethnic (SC-88Pro)@75 play "Mute Low Conga" — same recording, with differences, fine detail 0.88.
- First: the SC-88's ETHNIC set plays another sound at note 75 (Bill90's SoundFont "D#4 Open High Conga", fine detail 0.09); the SC-55 has no ETHNIC drum set (sheet drum set list).
- Dates: product 1996; first firm copy 1998-12-23 *Chocobo's Dungeon 2 [Chocobo no Fushigi na Dungeon 2] (PS1)*; older "probably same" copies: 1993-06.
- Note: Bill90 plays its "D#4 Open High Conga" at several conga notes of its (GS) kits, so its rows may be font substitution, not the module's own sample.

### G0053 Snare: strong

**Roland GS BRUSH drum set, first on the SOUND Canvas SC-55 (1991) by kit label; this recording verified on the SC-88 (1994)** — Brush Slap (note 39).

- Identity: 15 independent font sample(s) hold it (25 firm holders, 4 probable).
- Labelled GS kit (SC-55 era): Bill90's SoundFont.sf2: "D6 Brush Slap1" (kit "BRUSH(GS)").
- Labelled SC-88 Pro: Chaos Bank V1.9 (12Mb).sf2: "Brush Slap" (kit "Drum [Brush] -SC88P"); Chaos Bank V1.9.sf2: "Brush Slap" (kit "Drum [Brush] -SC88P").
- Labelled SC-88: ChoriumRevA.sf2: "[88] Brush Slap1" (sample name); Musica_Theoria_v2_(GM).sf2: "BrushSlap [Br] -SC88" (sample name); Musica Theoria.sf2: "BrushSlap [Br] -SC88" (sample name) and 1 more.
- Kit: Bill90's SoundFont, GS kit (SC-55 era): BRUSH(GS)@39 play "D6 Brush Slap1" — identical, fine detail 0.98.
- First: the SC-55 (1991) is the first GS module, and its drum sets include BRUSH.
- Dates: product 1991; first firm copy 1995-03-21 *Turf Hero (SNES)*.
- Lead: the SR-JV80-01 Pop card (1992-02) has a "Brush Slap" wave; not checked.

### G0057 chinesedrum4: confirmed

**Roland SOUND Canvas SC-88 (1994), GS ETHNIC drum set** — High Kotsuzumi (note 42; ASIA set note 57 on the SC-88 Pro).

- Identity: 3 independent font sample(s) hold it (5 firm holders, 0 probable).
- Labelled SC-88 Pro: ColomboGMGS2.sf2: "High Kotsuzumi" (kit "Ethnic (SC-88Pro)"); Bill90's SoundFont.sf2: "57=High Kotsuzumi" (kit "ASIA(88pro)").
- Labelled SC-8820/8850: ColomboGMGS2.sf2: "High Kotsuzumi" (kit "Asia (SC-8820)").
- Labelled SC-88: Bill90's SoundFont.sf2: "57=High Kotsuzumi" (kit "ETHNIC(88)").
- Kit: Bill90's SoundFont, SC-88 Pro: ASIA(88pro)@42 play "42=Bonang 3" — different recording, fine detail 0.28 (does not hold it).
- Kit: Bill90's SoundFont, SC-88 Pro: ASIA(88pro)@57 play "57=High Kotsuzumi" — identical, fine detail 0.99.
- Kit: Bill90's SoundFont, SC-88: ETHNIC(88)@42 play "57=High Kotsuzumi" — identical, fine detail 0.99.
- Kit: Bill90's SoundFont, SC-88: ETHNIC(88)@57 play "57=Tabla Te" — different recording, fine detail 0.36 (does not hold it).
- Kit: ColomboGMGS2, SC-8820/8850: Asia (SC-8820)@42 play "BonangActuaL" — different recording, fine detail 0.52 (does not hold it).
- Kit: ColomboGMGS2, SC-8820/8850: Asia (SC-8820)@57 play "High Kotsuzumi" — identical, fine detail 1.00.
- Kit: ColomboGMGS2, SC-88 Pro: Ethnic (SC-88Pro)@42 play "High Kotsuzumi" — identical, fine detail 1.00.
- Kit: ColomboGMGS2, SC-88 Pro: Ethnic (SC-88Pro)@57 play "Tabla Te" — different recording, fine detail 0.25 (does not hold it).
- First: the SC-55 has no ETHNIC drum set (sheet drum set list).
- Dates: product 1994; first firm copy 1994-10-28 *Samurai Shodown II*.
- Note: Sound On Sound reviewed the SC-88 in September 1994; the first firm copy (Samurai Shodown II) is from 1994-10-28.

### G0065 French Horn: weak

**Roland SOUND Canvas SC-88 (1994)** — French Horns.

- Identity: 0 independent font sample(s) hold it (0 firm holders, 3 probable).
- Dates: product 1994; first firm copy 2003-08-07 *Summon Night 3 (PS2)*.

### G0070 bongo4: confirmed

**Roland SOUND Canvas SC-55 (1991), GS standard drum set (and later GS modules)** — Mute High Conga (note 62).

- Identity: 14 independent font sample(s) hold it (20 firm holders, 5 probable).
- Labelled MT-32 set: ColomboGMGS2.sf2: "Conga High Muted" (kit "GS Standard MT-32"); ColomboGMGS2.sf2: "Conga High Muted" (kit "Standard MT-32"); ColomboGMGS2.sf2: "Conga High Muted" (kit "XG Standard MT-32").
- Labelled SC-88: ma:850: "Conga High Muted" (kit "Rhythm FX (SC-88)"); Bill90's SoundFont.sf2: "D4 Mute High Conga" (kit "DANCE(88)"); Bill90's SoundFont.sf2: "D4 Mute High Conga" (kit "STANDARD2(88)").
- Labelled GS kit (SC-55 era): Bill90's SoundFont.sf2: "D4 Mute High Conga" (kit "BRUSH(GS)"); Bill90's SoundFont.sf2: "D4 Mute High Conga" (kit "ELECTRIC(GS)"); Bill90's SoundFont.sf2: "D4 Mute High Conga" (kit "JAZZ(GS)") and 3 more.
- Labelled SC-55: ColomboGMGS2.sf2: "Mute High Conga" (kit "GS Standard SC55"); ColomboGMGS2.sf2: "Mute High Conga" (kit "Standard SC55"); ColomboGMGS2.sf2: "Mute High Conga" (kit "XG Standard SC55").
- Kit: Bill90's SoundFont, GS kit (SC-55 era): BRUSH(GS)@62, ELECTRIC(GS)@62, JAZZ(GS)@62, ORCHESTRA(GS)@62 … play "D4 Mute High Conga" — identical, fine detail 0.90.
- Kit: Bill90's SoundFont, SC-88: STANDARD2(88)@62 play "D4 Mute High Conga" — identical, fine detail 0.90.
- Kit: ColomboGMGS2, SC-55: GS Standard SC55@62, Standard SC55@62, XG Standard SC55@62 play "Mute High Conga" — same recording, with differences, fine detail 0.93.
- First: the SC-55 (1991) is the first GS module.
- Dates: product 1991; first firm copy 1994-03-18 *Virtual Soccer [J.League Super Soccer] (SNES)*.
- Credits (7 developers hold it): Roland · SOUND Canvas SC-8850 3/7 (p = 0.006; 001 STANDARD 1, 009 ROOM); Roland · JV-1080 2/7 (p = 0.02; 001 HouseDrumSet, 002 JazzDrumSet1); Roland · SOUND Canvas SC-88 2/7 (p = 0.04; 001 STANDARD, 009 ROOM).

### G0079 Accordion: probable

**Roland SOUND Canvas SC-88 (1994)** — SC-88 Map 022 Accordion Fr.

- Identity: 0 independent font sample(s) hold it (0 firm holders, 0 probable).
- Dates: product 1994; first firm copy 1998-08-27 *The King of Fighters Kyo (PS1)*.
- Earlier study: SpongeBob Movie study: nintendogs holds the same recording and is credited with "SC-88 Map 022 Accordion Fr".

### G0080 Wave 20: strong

**Roland GS BRUSH drum set, first on the SOUND Canvas SC-55 (1991) by kit label** — Brush Tap (note 38).

- Identity: 5 independent font sample(s) hold it (6 firm holders, 0 probable).
- Labelled GS kit (SC-55 era): Bill90's SoundFont.sf2: "C6 Brush Tap1" (kit "BRUSH(GS)").
- Kit: Bill90's SoundFont, GS kit (SC-55 era): BRUSH(GS)@38 play "C6 Brush Tap1" — identical, fine detail 0.89.
- First: the SC-55 (1991) is the first GS module, and its drum sets include BRUSH.
- Dates: product 1991; first firm copy 1995-02-25 *Quiz King of Fighters*.

