# Source products for the 81 shared sample groups

This report reads the evidence gathered in [`COPIES.json`](COPIES.json) together with a SoundFont pass and earlier per-game studies, and names a source product wherever the evidence allows. Machine-readable version: [`SOURCES.json`](SOURCES.json). The repository holds no audio, samples or SoundFonts; SoundFont matches are cited by the public font’s name and its own sample and preset labels.

## How a product is named

1. **Dated copies** in game rips ([`README.md`](README.md)) set how old a recording is. Two kinds of copy are dropped here: modules made by fans for console games (for example the "1988" *Super Mario Bros. 3* `.it`), and modules whose tracker format is younger than the date given to them.
2. **SoundFonts** carry the sample and preset names their makers gave each sound. Every font sample that scored 0.70 or more against a group went through the same deep same-recording check as the game copies. Fonts checked: Bill90's SoundFont and ColomboGMGS2 (both built from GS sound sets), then freely distributed fonts from Hugging Face, musical-artifacts.com and the Internet Archive (game rips and free banks; dumps of commercial instruments and sample libraries were left out). Fonts ripped from Schiøler’s own games (*Crash Bandicoot Fusion*, which is *Crash Purple*, and *Crash Nitro Kart*) hold his own samples, so they are not listed; nor are the *Madagascar* DS rip and the "MDGSC" samples taken from it into a DS GM font: that game (also by Vicarious Visions, 2005) holds his GBA *Madagascar* samples identically. A second pass compared every drum-kit sample of the two GS fonts with the drum groups at a wider pitch range, because the regular scan misses short, noisy hits (Wave 20, below, fell under its 0.70 gate). Font samples that scored only *probably same* with fine detail under 0.75 are look-alikes and are not listed, except the two that a control check singled out (G0045 and G0065, see their readings). A control check also removed one *same recording* match: G0040’s second recording is a near-pure tone, and plain sine waves scored as high as the Doom.sf2 calliope it had matched (and higher than a later FM-PCM GM organ match, also left out).
3. **Sheet credits**: where a game whose rip holds the same recording is credited in the VGM Sound Sources sheet with a fitting preset, that preset is named, and the credit has to agree with the SoundFont labels and with the dates.
4. **Scene music**: ExoticA lists Martin Schiøler as the Amiga musician Julius (earlier Mad Freak), and Modland’s Julius folder also holds *Jazz Jackrabbit Advance*, one of his GBA games. Its 53 ProTracker, FastTracker 2 and Impulse Tracker modules (1990–2001) were scanned for all 81 groups at gate 0.60 and the hits deep-checked (114 checks): none holds any of the groups (best fine detail 0.54). His GAX samples did not come from his own earlier tracker music. The same check on the 199 ProTracker and FastTracker 2 modules of Manfred Linzner (Pink) of Shin’en, the studio behind the GAX engine, for the 45 untraced and 7 GAX-only groups found nothing either (33 deep checks, best fine detail 0.50).
5. **Confidence**: *strong* means identical or same-recording copies under the product’s own preset name in several independent fonts or credits; *probable* means one firm line of evidence, or several *probably same* matches; *weak* means one font, or copies that disagree with each other.

## Results

| group | label | his games | first use | status | source product | preset / kit note | confidence | earliest firm copy (identical or same recording) |
|---|---|---|---|---|---|---|---|---|
| G0004 | harp1 | 23 | 2002 | Product identified | Roland SR-JV80-02 Orchestral (1993) | 186 Harp 1 | probable | *TwinBee Yahho! - Fushigi no Kuni de Ooabare!! (Konami GX)* (1995-04-19) |
| G0006 | bongo3 | 22 | 2003 | Product identified | Roland GS standard drum set (SOUND Canvas SC-55, 1991, and later GS modules) | Open High Conga (note 63), main recording | strong | *Tower Dream 2 (PS1)* (1998-12-23) |
| G0010 | bongo1 | 15 | 2003 | Product identified | Roland GS standard drum set (SOUND Canvas SC-55, 1991, and later GS modules) | Low Conga (note 64) | strong | *V Goal Soccer* (1994) |
| G0012 | Side Stick | 13 | 2004 | Product identified | Roland GS standard drum set (SOUND Canvas SC-55, 1991, and later GS modules) | Side Stick (note 37) | strong | *Yuujin no Furi Furi Girls (SNES)* (1994-07-01) |
| G0028 | Bongo | 9 | 2003 | Product identified | Roland GS standard drum set (SOUND Canvas SC-55, 1991, and later GS modules) | Mute High Conga (note 62) | strong | *Virtual Soccer [J.League Super Soccer] (SNES)* (1994-03-18) |
| G0034 | tabla3 | 8 | 2002 | Product identified | Roland SOUND Canvas SC-88 (1994), ETHNIC drum set | Tabla Na (note 58) | strong | *Pikiinya! (SNES)* (1997-01-31) |
| G0043 | Kick Drum | 7 | 2001 | Product identified | Roland SOUND Canvas SC-88 (1994) | Jazz Kick 1 (GS JAZZ drum set, note 36) | probable | *Tokimeki Memorial - Forever With You (PS1)* (1995-10-13) |
| G0045 | Glockenspiel | 7 | 2002 | Product identified | Roland GS sound set (SOUND Canvas line) | Vibraphone | weak | — |
| G0048 | Flute | 6 | 2002 | Product identified | Roland SOUND Canvas SC-88 (1994) | SC-88 Map 074 000 Flute | probable | *Wizardry Gaiden IV - Throb of the Demon's Heart (SNES)* (1996-09-20) |
| G0049 | Wave 7 | 6 | 2003 | Product identified | Roland SOUND Canvas SC-55 (1991) | 014 Xylophone | probable | *RoboTrek [SlapStick] (SNES)* (1994-07-08) |
| G0050 | bongo2 | 6 | 2003 | Product identified | Roland SOUND Canvas SC-88 Pro (1996), ETHNIC drum set | Mute Low Conga (note 75) | probable | *Chocobo's Dungeon 2 [Chocobo no Fushigi na Dungeon 2] (PS1)* (1998-12-23) |
| G0053 | Snare | 5 | 2002 | Product identified | Roland GS drum sets (SOUND Canvas SC-55, 1991, and later GS modules), BRUSH set | Brush Slap (note 39) | strong | *Turf Hero (SNES)* (1995-03-21) |
| G0057 | chinesedrum4 | 5 | 2002 | Product identified | Roland SOUND Canvas SC-88 (1994), ETHNIC drum set | High Kotsuzumi (note 42; ASIA set note 57 on the SC-88 Pro) | strong | *Samurai Shodown II* (1994-10-28) |
| G0065 | French Horn | 5 | 2003 | Product identified | Roland SOUND Canvas SC-88 (1994) | French Horns | weak | *Summon Night 3 (PS2)* (2003-08-07) |
| G0070 | bongo4 | 5 | 2004 | Product identified | Roland GS standard drum set (SOUND Canvas SC-55, 1991, and later GS modules) | Mute High Conga (note 62) | strong | *Virtual Soccer [J.League Super Soccer] (SNES)* (1994-03-18) |
| G0079 | Accordion | 5 | 2002 | Product identified | Roland SOUND Canvas SC-88 (1994) | SC-88 Map 022 Accordion Fr | strong | *The King of Fighters Kyo (PS1)* (1998-08-27) |
| G0080 | Wave 20 | 5 | 2002 | Product identified | Roland GS drum sets (SOUND Canvas SC-55, 1991, and later GS modules), BRUSH set | Brush Tap (note 38) | strong | *Quiz King of Fighters* (1995-02-25) |
| G0031 | clav1 | 8 | 2004 | Product family identified | Roland clavinet wave (pre-1996 Roland ROM; later in the Fantom-X) | Clav. | probable | *Chocobo Racing [Chocobo Racing - Genkai he no Road] (PS1)* (1999-03-18) |
| G0000 | snaredrum7 | 28 | 2003 | Older copies, no product | — | — | — | *Fire Emblem - Seisen no Keifu (SNES)* (1996-05-14) |
| G0017 | oboe1 | 11 | 2004 | Older copies, no product | — | — | weak | — |
| G0019 | Choir Organ | 11 | 2002 | Older copies, no product | — | — | — | *''Butagee'' de Iin Janai (PS1)* (1998-02-26) |
| G0032 | Pad Strings | 8 | 2005 | Older copies, no product | — | — | weak | — |
| G0059 | harpsichord1 | 5 | 2004 | Older copies, no product | — | — | weak | — |
| G0060 | piccolo1 | 5 | 2004 | Older copies, no product | — | — | weak | — |
| G0066 | Banjo | 5 | 2002 | Older copies, no product | — | — | — | — |
| G0067 | Wave 12 | 5 | 2002 | Older copies, no product | — | — | — | — |
| G0072 | Wave 14 | 5 | 2002 | Older copies, no product | — | — | weak | *Kira Kira - Pop Princess [Pinky Street - Kira Kira Music Hour] (NDS)* (2006-10-26) |
| G0078 | Glockenspiel | 5 | 2003 | Older copies, no product | — | — | — | *Newman Haas IndyCar featuring Nigel Mansell (SNES)* (1994-11) |
| G0001 | bassdrum1 | 26 | 2003 | Only in other GAX games | — | — | — | *Adventures of Jimmy Neutron Boy Genius, The - Attack of the Twonkies (GBA)* (2002-09-13) |
| G0016 | crash1 | 11 | 2005 | Only in other GAX games | — | — | — | — |
| G0054 | flute_01 | 5 | 2005 | Only in other GAX games | — | — | — | *American Dragon Jake Long - Attack of the Dark Dragon (NDS)* (2005-12-21) |
| G0055 | 1_chuckb | 5 | 2003 | Only in other GAX games | — | — | — | *Tony Hawk's Underground (GBA)* (2003-10-27) |
| G0056 | 1_chuckd | 5 | 2003 | Only in other GAX games | — | — | — | *Tony Hawk's Underground (GBA)* (2003-10-27) |
| G0073 | Wave 15 | 5 | 2006 | Only in other GAX games | — | — | — | *Monster House (NDS)* (2006-07-18) |
| G0074 | Wave 16 | 5 | 2006 | Only in other GAX games | — | — | — | *Monster House (NDS)* (2006-07-18) |
| G0003 | Sine Wave | 24 | 2001 | Synthetic | — | — | — | *My Animal Centre in Africa (NDS)* (2006-12-24) |
| G0002 | string1 | 26 | 2004 | No copy found | — | — | — | — |
| G0005 | orch1 | 22 | 2004 | No copy found | — | — | — | — |
| G0007 | Phew Bass | 19 | 2003 | No copy found | — | — | — | — |
| G0008 | Hi-Hat | 16 | 2004 | No copy found | — | — | — | — |
| G0009 | marimba1 | 15 | 2003 | No copy found | — | — | — | — |
| G0011 | syguitar5 | 13 | 2004 | No copy found | — | — | — | — |
| G0013 | hiphophihat1 | 11 | 2004 | No copy found | — | — | — | — |
| G0014 | pizz1 | 11 | 2004 | No copy found | — | — | — | — |
| G0015 | synthbass1 | 11 | 2004 | No copy found | — | — | — | — |
| G0018 | Timpani | 11 | 2004 | No copy found | — | — | — | — |
| G0020 | Wave 1 | 10 | 2004 | No copy found | — | — | — | — |
| G0021 | Synth Kick | 10 | 2004 | No copy found | — | — | — | — |
| G0022 | ice1 | 9 | 2004 | No copy found | — | — | — | — |
| G0023 | Rock Saw | 9 | 2003 | No copy found | — | — | — | — |
| G0024 | bd01 | 9 | 2005 | No copy found | — | — | — | — |
| G0025 | disty1 | 9 | 2003 | No copy found | — | — | — | — |
| G0026 | hiphopsnare1 | 9 | 2004 | No copy found | — | — | — | — |
| G0027 | Female Choir | 9 | 2005 | No copy found | — | — | — | — |
| G0029 | Snare | 9 | 2005 | No copy found | — | — | — | — |
| G0030 | Wave 2 | 9 | 2005 | No copy found | — | — | — | — |
| G0033 | Synth Strings | 8 | 2004 | No copy found | — | — | — | — |
| G0035 | Low Strings | 8 | 2005 | No copy found | — | — | — | — |
| G0036 | Wave 3 | 7 | 2002 | No copy found | — | — | — | — |
| G0037 | crashbass1 | 7 | 2004 | No copy found | — | — | — | — |
| G0038 | synth3 | 7 | 2004 | No copy found | — | — | — | — |
| G0039 | trumpet1 | 7 | 2003 | No copy found | — | — | — | — |
| G0040 | Wave 4 | 7 | 2004 | No copy found | — | — | — | — |
| G0041 | Harp | 7 | 2004 | No copy found | — | — | — | — |
| G0042 | Wave 5 | 7 | 2003 | No copy found | — | — | — | — |
| G0044 | Wave 6 | 7 | 2006 | No copy found | — | — | — | — |
| G0046 | suspence1 | 6 | 2004 | No copy found | — | — | — | — |
| G0047 | Brass | 6 | 2005 | No copy found | — | — | — | — |
| G0051 | string1 | 6 | 2005 | No copy found | — | — | — | — |
| G0052 | Wave 8 | 6 | 2005 | No copy found | — | — | — | — |
| G0058 | choir2 | 5 | 2004 | No copy found | — | — | — | — |
| G0061 | Wave 9 | 5 | 2006 | No copy found | — | — | — | — |
| G0062 | Timpani | 5 | 2005 | No copy found | — | — | — | — |
| G0063 | Wave 10 | 5 | 2005 | No copy found | — | — | — | — |
| G0064 | Wave 11 | 5 | 2005 | No copy found | — | — | — | — |
| G0068 | Wave 13 | 5 | 2002 | No copy found | — | — | — | — |
| G0069 | Clean Guitar | 5 | 2004 | No copy found | — | — | — | — |
| G0071 | Clean Guitar | 5 | 2003 | No copy found | — | — | — | — |
| G0075 | Wave 17 | 5 | 2006 | No copy found | — | — | — | — |
| G0076 | Wave 18 | 5 | 2005 | No copy found | — | — | — | — |
| G0077 | Wave 19 | 5 | 2004 | No copy found | — | — | — | — |

## Credits on Schiøler’s own games

The VGM Sound Sources sheet credits two of his GBA games directly: *Crash Bandicoot Purple: Ripto’s Rampage* and *Spyro Orange: The Cortex Conspiracy* (2004), both with the Roland SOUND Canvas SC-8850, "SC-88 Map -> Drum Set" 001 STANDARD 1 and 049 ORCHESTRA. Of the 81 groups, those two games use exactly six, all percussion. Five are GS kit recordings: bongo3 (G0006, Open High Conga, identical), Side Stick (G0012), tabla3 (G0034, Tabla Na), bongo2 (G0050, Mute Low Conga) and bongo4 (G0070, Mute High Conga). The sixth, their bongo1 (G0010), is not the GS Low Conga that the rest of that group is: it is a different low-conga recording that neither GS font holds. The recordings are older than the SC-8850 (copies from 1994), so the module that carried them into his games and the product that first had them are not the same; the table names the first. The sheet’s other matches by name are the home-console versions of *Crash Nitro Kart* and *Kill Switch*; their credits (E-MU Proteus/1, PrimeSounds) did not match the GBA samples where checked (marimba1, snaredrum7).

## Groups that hold more than one recording

The 81 groups come from a first clustering of the 1,433 recordings. Every distinct recording inside each group was later compared with every other one; only *identical* and *same recording* links join them here. Eleven groups were flagged. G0003 (Sine Wave) is sixteen plain sine waves of different lengths, which is expected for a synthetic tone. A second pass that also starts the comparison at octave steps (the first one high-passed the sound and missed low thumps) showed that the kick (G0043) and bongo2 (G0050) are single recordings after all. The eight below hold more than one. In G0066 and G0068 some parts are linked only by *probably same* verdicts, so they may be edits of one take. Each group’s fast scan used its longest member, so a trace from the scan covers only the sub-group marked *longest*.

### G0006 bongo3

| recordings | uses | games | longest member | what it is |
|---|---|---|---|---|
| 9 | 19 | Bruce Lee- Return of the Legend; CT Special Forces 2- Back in the Trenches; Crash Bandicoot Purple- Ripto's Rampage; Crash Nitro Kart; Disney's Brother Bear; Disney's The Lion King 1½; Dr. Seuss' The Cat in the Hat; Looney Tunes- Double Pack; Madagascar; Madagascar- Operation Penguin; Over the Hedge; Over the Hedge- Hammy Goes Nuts; Scooby-Doo! Mystery Mayhem; SpongeBob SquarePants- Creature from the Krusty Krab; Spyro Orange- The Cortex Conspiracy; Tak- The Great Juju Challenge; That's So Raven 2- Supernatural Style; The Ant Bully; everGirl |  | GS Open High Conga (note 63), identical (Bill90’s "D#4 Open High Conga", fine detail 0.961-0.967). SoundFonts: Internet Archive smt-midi-and-soundfont-bullshit / bgm02.sf2 “Sample 14” (identical); musical-artifacts #1592 “RPG Maker DS+ SF2 and MIDI” “Sample 14” (identical); Bill90's SoundFont “D#4 Open High Conga” (identical); Internet Archive fanonpark-midnight-getaway-gba-demos / GM2 Map Soundfont.sf2 “D#4 Open High Conga” (identical) and 54 more |
| 2 | 3 | Foster's Home for Imaginary Friends; Mighty Beanz- Pocket Puzzles; The Adventures of Jimmy Neutron Boy Genius- Attack of the Twonkies | yes | a different drum, untraced (fine detail 0.41 against the GS Open High Conga) |

### G0010 bongo1

| recordings | uses | games | longest member | what it is |
|---|---|---|---|---|
| 3 | 7 | Bruce Lee- Return of the Legend; Looney Tunes- Double Pack; Madagascar; Madagascar- Operation Penguin; Over the Hedge- Hammy Goes Nuts; Scooby-Doo! Mystery Mayhem; The Ant Bully | yes | GS Low Conga (note 64), identical (the group’s trace) |
| 1 | 5 | Crash Bandicoot Purple- Ripto's Rampage; Spyro Orange- The Cortex Conspiracy; Tak- The Great Juju Challenge; That's So Raven 2- Supernatural Style; everGirl |  | a different low conga, untraced: closest GS kit sample is the Open Low Conga, fine detail 0.07-0.11 |
| 1 | 2 | Disney's Brother Bear; Disney's The Lion King 1½ |  | untraced |
| 1 | 1 | Dr. Seuss' The Cat in the Hat |  | untraced |

### G0022 ice1

| recordings | uses | games | longest member | what it is |
|---|---|---|---|---|
| 3 | 6 | Barbie and the Magic of Pegasus; Barbie as The Princess and The Pauper; Barbie in the 12 Dancing Princesses; Scooby-Doo! Unmasked; The Polar Express |  | Barbie’s "ice1": no copy (Barbie study) |
| 1 | 2 | Kong- King of Atlantis; The Ant Bully |  | untraced |
| 1 | 1 | Mighty Beanz- Pocket Puzzles | yes | untraced |
| 1 | 1 | The Adventures of Jimmy Neutron Boy Genius- Attack of the Twonkies |  | untraced |

### G0036 Wave 3

| recordings | uses | games | longest member | what it is |
|---|---|---|---|---|
| 1 | 1 | Jazz Jackrabbit | yes | untraced |
| 1 | 1 | Disney's Brother Bear |  | untraced |
| 1 | 1 | Disney's The Lion King 1½ |  | untraced |
| 1 | 1 | X2- Wolverine's Revenge |  | untraced |
| 1 | 1 | X2- Wolverine's Revenge |  | SC-88 ETHNIC kit Wadaiko Rim (note 37; SC-88 Pro ASIA kit note 51): same recording as Bill90’s "51=Wadaiko Rim", fine detail 0.97 |
| 1 | 1 | Codename- Kids Next Door – Operation- S.O.D.A. |  | untraced |
| 1 | 1 | Codename- Kids Next Door – Operation- S.O.D.A. |  | untraced |
| 1 | 1 | Codename- Kids Next Door – Operation- S.O.D.A. |  | untraced |
| 1 | 1 | Codename- Kids Next Door – Operation- S.O.D.A. |  | GS Mute High Conga (note 62), the recording of G0028 / G0070: same recording as Bill90’s and ColomboGMGS2’s, fine detail 0.88-0.91 |
| 1 | 1 | Madagascar |  | untraced |
| 1 | 1 | Shrek the Third |  | untraced |

### G0040 Wave 4

| recordings | uses | games | longest member | what it is |
|---|---|---|---|---|
| 2 | 6 | Barbie in the 12 Dancing Princesses; Bibi Blocksberg- Der magische Hexenkreis; Scooby-Doo! Unmasked; Teen Titans; Teen Titans 2- The Brotherhood's Revenge; X-Men- The Official Game |  | a near-pure tone, untraced: a Doom.sf2 calliope ("MUS082_6") scored *same recording* at fine detail 0.83, but in a control check four plain sine waves scored 0.81-0.85 and two unrelated samples of the same font (choir, bass) 0.93, so it is a look-alike; so is FM-PCM GM’s "Organ1" (0.81, with odd harmonics 20-39 dB stronger) |
| 1 | 1 | Lizzie McGuire 2- Lizzie Diaries | yes | untraced |

### G0066 Banjo

| recordings | uses | games | longest member | what it is |
|---|---|---|---|---|
| 2 | 3 | Camp Lazlo- Leaky Lake Games; Foster's Home for Imaginary Friends; Home on the Range | yes | untraced |
| 2 | 2 | Ed, Edd n Eddy- The Mis-Edventures; Frogger Advance- The Great Quest |  | untraced |

### G0068 Wave 13

| recordings | uses | games | longest member | what it is |
|---|---|---|---|---|
| 1 | 2 | Die Wilden Fussball Kerle- Entscheidung im Teufelstopf; Die Wilden Fussball Kerle- Gefahr im Wilde Kerle Land | yes | untraced |
| 1 | 1 | Frogger Advance- The Great Quest |  | untraced |
| 1 | 1 | Home on the Range |  | untraced |
| 1 | 1 | Camp Lazlo- Leaky Lake Games |  | untraced |

### G0071 Clean Guitar

| recordings | uses | games | longest member | what it is |
|---|---|---|---|---|
| 1 | 3 | SpongeBob SquarePants- Battle for Bikini Bottom; SpongeBob SquarePants- Lights, Camera, Pants!; The SpongeBob SquarePants Movie |  | SpongeBob Movie banjo (#22): no copy |
| 1 | 1 | Crash Nitro Kart |  | untraced |
| 1 | 1 | Disney's Extreme Skate Adventure | yes | GS Brush Slap (note 39), same recording as G0053 (fine detail 0.84-0.94) |


## Reading per group

### G0004 harp1

A Roland harp. The Barbie study found identical copies in *Sonic Advance* and *Vagrant Story*, both credited with SR-JV80-02 "186 Harp 1" at the copy. SoundFonts agree that it is a Roland harp: ColomboGMGS2 names the sample "Roland Cel Harp". The *Paper Mario* and *Rhythm Heaven* (DS) game fonts hold the same recording, and the sheet credits those games with "SC-88 Map 047 Harp" (SC-88 Pro / SC-8850). So Roland used the same harp recording in the SC-88 map, and the earliest credited product is the SR-JV80-02. Earliest copy: *TwinBee Yahho!* (Konami GX, 1995-04-19).

SoundFont matches:
- ColomboGMGS2 v11.6: “Roland Cel Harp C#6”, same recording, with differences (used in 0:46 Orchestral Harp / Orchestral Harp8 72-75; 0:46 Orchestral Harp / Orchestral Harp9 72-75)
- musical-artifacts #2046 “The Mario Kart Super Circuit Soundfont + Midi Rips”: “222R”, same recording, with differences (used in 0:5 Harp / Harp 0-127)
- Internet Archive smt-midi-and-soundfont-bullshit / Paper_Mario_SF_1_1.sf2: “Instr_09_Smp_00”, same recording, with differences (used in 17:46 Orchestral Harp / MarioHome-Harp 0-127; 36:46 Orchestral Harp / MarioHome-Harp 0-127)
- Internet Archive the-ultimate-earthbound-soundfont / The_Finished_Paper_Mario_Soundfont_V3.3.sf2: “Instr_09_Smp_00”, same recording, with differences (used in 17:46 Mario's Harp / MarioHome-Harp 0-127)
- Hugging Face NewTab/soundfonts/Fairy Tale.sf2: “Harp A4L”, same recording, with differences (used in 0:46 Orchestral Harp / Orchestral Harp 68-73)
- musical-artifacts #1131 “Final Fantasy X 2.0 [PS2]”: “Sample 2”, same recording, with differences (used in 0:0 Instrument 0 / layer 1 65-76)

### G0006 bongo3

bongo3 holds two recordings (see *Groups that hold more than one recording*). The main one, in 13 of the group's games (*Crash Bandicoot Purple*, *Madagascar*, *Over the Hedge*, *Brother Bear* and others), is identical to "D#4 Open High Conga" in Bill90's SoundFont (GS STANDARD kit, note 63): three of its copies were compared directly, fine detail 0.961-0.967. The GM Bank 8.22 font calls it "OHICONGA", and the *Mother 3* rip, credited with SK-88 Pro STANDARD 1 / ETHNIC, holds it too. The group's longest member, used in *Mighty Beanz* and (with *Jimmy Neutron* and *Foster's Home*) a second recording, is a different drum (fine detail 0.41 against the GS conga); the first version of this report traced that member and called it only *probably same*. Earliest copy: *J.League Super Soccer* (SNES, 1994-03-18), probably same; first firm copy *Tower Dream 2* (PS1, 1998-12-23); *The King of Fighters '97* (Neo Geo, 1997) also holds the main recording (fine detail 0.93). The sheet credits two of Schiøler's own games that use this recording, *Crash Bandicoot Purple* and *Spyro Orange* (GBA, 2004), with the SC-8850's "SC-88 Map" drum sets (001 STANDARD 1, 049 ORCHESTRA).

SoundFont matches of the group’s longest member:
- Internet Archive soundfonts-collection / DOOM (MS-DOS).sf2: “D#4”, same recording, with differences (used in 128:48 Orchestra / Orchestra 63-63; 128:0 Standard / Standard 63-63)
- Bill90's SoundFont: “D#4 Open High Conga”, probably same recording, altered (candidate covers 76% of the sample) (used in 128:0 STANDARD(GS) / GM_GS-0 A 63-63; 128:0 STANDARD(GS) / GM_GS-0 A 64-64)
- musical-artifacts #1131 “Final Fantasy X 2.0 [PS2]”: “Sample 12”, probably same recording, altered (candidate covers 76% of the sample) (used in 0:4 Instrument 4 / layer 1 0-63)
- musical-artifacts #188 “MOTHER 3 Soundfont”: “zzBongo2”, probably same recording, altered (candidate covers 77% of the sample) (used in 0:26 Bongo 2 / zzBongo2 0-127)
- Internet Archive fluidvoltclaymemoryflac / Mother 3 Drumkit.sf2: “zzBongo2”, probably same recording, altered (candidate covers 77% of the sample) (used in 0:26 Bongo 2 / zzBongo2 0-127)
- Hugging Face Mechai1230/Soundfont-Pack/Mother 3.sf2: “Sample @0x4c985c”, probably same recording, altered (candidate covers 77% of the sample)
- Internet Archive fanonpark-midnight-getaway-gba-demos / GM2 Map Soundfont.sf2: “D#4 Open High Conga”, probably same recording, altered (candidate covers 76% of the sample) (used in 120:8 GM2 Room / GS_Stand_000 B C B 63-63; 120:8 GM2 Room / GS_Stand_000 B C B 64-64)
- Hugging Face NewTab/soundfonts/GM Bank 8.22 MB.sf2: “OHICONGA”, probably same recording, altered (used in 128:0 Standard / Open High Conga 63-63)

### G0010 bongo1

Identical to the low conga in Bill90's SoundFont (its SC-88 ETHNIC kit), GM Bank 8.22 MB ("LOWCONGA", Standard kit note 64), Advent GM 7 and Chaos Bank V1.9 (SC-88 Pro Room kit and its CM-64/MT-32 kit, note 64). It is the same recording as ColomboGMGS2's "Open Low Conga" in its SC-55 Standard kit. Copies reach back to *Art of Fighting 2* (Neo Geo, 1994-02-03, same recording 0.989), before the SC-88, so the SC-55 generation is the earliest fit. 211 copies. The sheet credits two of Schiøler's own games that use this group, *Crash Bandicoot Purple* and *Spyro Orange* (GBA, 2004), with the SC-8850's "SC-88 Map" drum sets, but those games (and *Tak*, *That's So Raven 2*, *everGirl*) hold a **different** low conga under this group: its closest GS kit sample is the Open Low Conga, and the fine detail does not line up (0.07-0.11). Two more recordings sit in the group (*Brother Bear* / *Lion King 1½*, and *The Cat in the Hat*). The SC-55 Low Conga trace holds for the main recording (7 games: *Madagascar*, *Over the Hedge*, *The Ant Bully*, *Bruce Lee* and others).

SoundFont matches of the group’s longest member:
- Bill90's SoundFont: “77=Open Low Conga”, identical (used in 128:49 ETHNIC(88) / ETHNIC A 77-77)
- ColomboGMGS2 v11.6: “Open Low Conga”, same recording, with differences (candidate covers 89% of the sample) (used in 126:2 GS Standard SC55 / DK-StanSC55 64-64; 128:2 Standard SC55 / DK-StanSC55 64-64)
- musical-artifacts #1131 “Final Fantasy X 2.0 [PS2]”: “Sample 5”, identical (used in 0:0 Instrument 0 / layer 1 77-127)
- musical-artifacts #1592 “RPG Maker DS+ SF2 and MIDI”: “Sample 11”, identical (used in 0:0 Instr bnk0 num0 / Instr bnk0 num0 64-64; 0:0 Instr bnk0 num0 / Instr bnk0 num0 65-65)
- Internet Archive smt-midi-and-soundfont-bullshit / bgm17.sf2: “Sample 11”, identical (used in 0:0 Instr bnk0 num0 / Instr bnk0 num0 64-64; 0:0 Instr bnk0 num0 / Instr bnk0 num0 65-65)
- Hugging Face NewTab/soundfonts/GM Bank 8.22 MB.sf2: “LOWCONGA”, identical (used in 128:0 Standard / Low Conga 64-64)

### G0012 Side Stick

The same recording as ColomboGMGS2's Side Stick (SC-55 Standard kit, note 37), "SIDE_60" in the gm.sf2 conversion of the Roland-made GS Wavetable set, and Chaos Bank's Side Stick. DooM.sf2 names a copy "Rim Shot [St1] -SC88". Earliest dated copy: *Yuujin no Furi Furi Girls* (SNES, 1994-07-01). The 1988 *Super Mario Bros. 3* entry in the scan was a fan-made module, not a 1988 copy. The sheet credits two of Schiøler's own games that use this group, *Crash Bandicoot Purple* and *Spyro Orange* (GBA, 2004), with the SC-8850's "SC-88 Map" drum sets (001 STANDARD 1, 049 ORCHESTRA). Those two games use six of the 81 groups, all conga, side-stick and tabla hits; five are the GS recordings named in this report, and the low conga is another recording.

SoundFont matches:
- ColomboGMGS2 v11.6: “Side Stick”, same recording, with differences (used in 126:2 GS Standard SC55 / DK-StanSC55 37-37; 128:2 Standard SC55 / DK-StanSC55 37-37)
- Internet Archive the-ultimate-earthbound-soundfont / The_Finished_Paper_Mario_Soundfont_V3.3.sf2: “BANK_03_INSTR_000C_S”, same recording, with differences (used in 128:1 General Percussion / General Percussion 37-37; 128:2 Powerful Percussion / Powerful Percussion 37-37)
- Hugging Face NewTab/soundfonts/ChoriumRevA.sf2: “Side Stick”, same recording, with differences (used in 127:10 Jungle_127 / 35-50 Jungle_s 37-37; 127:10 Jungle_127 / 35-50 Jungle_s 37-37)
- musical-artifacts #3225 “Classroom Of The Elite Intruments”: “{S} Metronome Click”, same recording, with differences (candidate covers 79% of the sample) (used in 128:8 Room Drum Kit / Room Drum Kit0 33-33)
- musical-artifacts #4147 “Falcosoft soundfonts”: “Met Click 1”, same recording, with differences (candidate covers 79% of the sample) (used in 128:48 Orchestra / Standard7 33-33; 128:48 Orchestra / Standard7 33-33)
- Internet Archive fanon-park-magical-mayhem-soundfont-demos / Mario_and_Sonic_At_The_Olympic_Winter_Games__10_UPDATED.sf2: “-Met Click”, same recording, with differences (candidate covers 73% of the sample) (used in 128:0 Drums / -A 33-33)
- Internet Archive midimusicbackup04132023file / Namco_Arcade_WSG_REMAKE.sf2: “SIDE_60”, same recording, with differences (candidate covers 75% of the sample) (used in 128:0 Power / Power 33-33; 128:0 Power / Power 37-37)
- Internet Archive scc1t2 / Scc1t2.sf2: “SIDE_60”, same recording, with differences (candidate covers 79% of the sample) (used in 128:0 Standard / Standard 33-33; 128:0 Standard / Standard 37-37)
- Hugging Face NewTab/soundfonts/DooM.sf2: “Rim Shot [St1] -SC88”, probably same recording, altered

### G0028 Bongo

The same recording as Bill90's Mute High Conga (GS STANDARD and ROOM kits, note 62), ColomboGMGS2's "Mute High Conga" (SC-55 Standard) and "Conga High Muted" (its MT-32 kit), Chaos Bank, Advent GM 7 "CONGA1" and 16bit_Soundfont "62_conga1". The *Mother 3* and *Metal Slug* rips hold it too. Earliest copy: *J.League Super Soccer* (SNES, 1994-03-18).

SoundFont matches:
- Bill90's SoundFont: “D4 Mute High Conga”, same recording, with differences (candidate covers 81% of the sample) (used in 128:0 STANDARD(GS) / GM_GS-0 A 62-62; 128:8 ROOM(GS) / GM_GS-8 62-62)
- ColomboGMGS2 v11.6: “Conga High Muted”, same recording, with differences (candidate covers 86% of the sample) (used in 126:3 GS Standard MT-32 / DK-StanMT32 62-62; 128:3 Standard MT-32 / DK-StanMT32 62-62)
- ColomboGMGS2 v11.6: “Mute High Conga”, same recording, with differences (candidate covers 34% of the sample) (used in 126:2 GS Standard SC55 / DK-StanSC55 62-62; 128:2 Standard SC55 / DK-StanSC55 62-62)
- musical-artifacts #1592 “RPG Maker DS+ SF2 and MIDI”: “Sample 9”, same recording, with differences (candidate covers 82% of the sample) (used in 0:0 Instr bnk0 num0 / Instr bnk0 num0 62-62)
- Internet Archive smt-midi-and-soundfont-bullshit / bgm17.sf2: “Sample 9”, same recording, with differences (candidate covers 82% of the sample) (used in 0:0 Instr bnk0 num0 / Instr bnk0 num0 62-62)
- Internet Archive fanonpark-midnight-getaway-gba-demos / GM2 Map Soundfont.sf2: “D4 Mute High Conga”, same recording, with differences (candidate covers 81% of the sample) (used in 120:8 GM2 Room / GS_Stand_000 B C B 62-62; 120:0 GM2 Standard / GS_Stand_000 B C D 62-62)
- Hugging Face NewTab/soundfonts/Advent GM 7.sf2: “CONGA1”, same recording, with differences (candidate covers 74% of the sample) (used in 128:0 Standard / CONGA1 62-62)
- Hugging Face jbilcke/soundfonts/16bit_Soundfont.sf2: “62_conga1”, same recording, with differences (candidate covers 55% of the sample) (used in 128:34 Conga 1 / d62_conga1 0-127; 128:0 Standard Drum Kit / Drum Kit Global 62-62)

### G0034 tabla3

Identical to "Tabla Na" in ColomboGMGS2 (Ethnic kit, SC-88 Pro) and Touhou.sf2 (ETHNIC kit), and the same recording as Bill90's ETHNIC(88) Tabla Na. The *Final Fantasy X* rip, which the sheet credits with "SC-8820 Drum Set 050 ETHNIC: Tablas", holds it identical, and so does the *Shin Megami Tensei* PS1 rip (credited with the SC-88 Pro). Firm copies start in 1997. The 1992 *Street Fighter II CE* copy is only "probably same" and stands alone. The sheet credits two of Schiøler's own games that use this group, *Crash Bandicoot Purple* and *Spyro Orange* (GBA, 2004), with the SC-8850's "SC-88 Map" drum sets (001 STANDARD 1, 049 ORCHESTRA). Those two games use six of the 81 groups, all conga, side-stick and tabla hits; five are the GS recordings named in this report, and the low conga is another recording.

SoundFont matches:
- ColomboGMGS2 v11.6: “Tabla Na”, identical (used in 126:49 Ethnic (SC-88Pro) / DK-TAL-Ethnic 58-58; 127:49 Ethnic (SC-88Pro) / DK-TAL-Ethnic 58-58)
- Bill90's SoundFont: “58=Tabla Na”, same recording, with differences (used in 128:49 ETHNIC(88) / ETHNIC A 58-58)
- musical-artifacts #10297 “Shin Megami Tensei (I, II, If...) Soundfont (PS1) (WIP)”: “SMT1_Dream2”, identical (used in 128:49 Ethnic Drumkit / 128 Ethnic 39-39; 128:49 Ethnic Drumkit / 128 Ethnic 54-54)
- Internet Archive soundfont_202105 / Glover_64.sf2: “BANK_00_INSTR_0051_S”, identical (used in 0:18 Kalimba / Kalimba 0-127)
- musical-artifacts #850 “TrianGMGS Soundfont”: “Tabla Na”, identical (used in 128:49 Ethnic / Ethnic 58-58; 128:49 Ethnic / Ethnic 58-58)
- Internet Archive smt-midi-and-soundfont-bullshit / Touhou.sf2: “Tabla Na”, identical (used in 128:49 ETHNIC / ETHNIC by ThomashLe 58-58)
- Hugging Face Mechai1230/Soundfont-Pack/Touhou.sf2: “Tabla Na”, identical (used in 128:49 ETHNIC / ETHNIC by ThomashLe 58-58)

### G0043 Kick Drum

SpongeBob Movie sample #16. The SpongeBob study found it identical in *Ganbaru Watashi no Kakei Diary* (DS), whose drums the sheet credits to the SC-88 map drum sets. It is also the same recording as ColomboGMGS2's "JazzK1" in its GS kick set and as "B2 Jazz Kick1" in the GM2 Map SoundFont, and ChoriumRevA holds it identical (fine detail 0.93) as "[88] Jazz Kick1", the tag that font gives its SC-88 kit samples (its "[88] Brush Slap1" is G0053's brush slap; its "[88] Standard2 Kick1" is a different kick). The GM2 Map font plays it at note 36 of its GS JAZZ kit. So the fonts agree it is the SC-88's Jazz Kick 1. The SpongeBob study named the SC-88 map's STANDARD 1 kick from the DS game's kit-level credit; the sample itself is the JAZZ kit kick. All seven members (SpongeBob, *Cat in the Hat* at twice the rate, *M&M's Blast!*, *Frogger*) are this one recording. Firm copies from *Tokimeki Memorial* (PS1, 1995-10-13). Three earlier copies (1990–1993) are only "probably same".

SoundFont matches:
- ColomboGMGS2 v11.6: “JazzK1”, same recording, with differences (used in 126:4 GS Standard 1 / DK-GSKickSet-ACO 6-6; 126:6 GS Ambient / DK-GSKickSet-ACO 6-6)
- musical-artifacts #7671 “Dora Puppy DS SoundFonts Collection (Including Prototype)”: “Sample 6”, same recording, with differences (used in 0:127 Instr bnk 0 num 127 / Instr bnk 0 num 127 48-48)

### G0045 Glockenspiel

Probably the same recording as "VIBE_64A", the vibraphone sample in Bill90's SoundFont and in the gm.sf2 conversion of the Roland-made GS Wavetable set (fine detail 0.62). The recording is a vibraphone, not a glockenspiel. A control check compared the group with all 176 bell, chime, vibraphone, celesta, glockenspiel, xylophone and marimba samples in Bill90's and ColomboGMGS2's fonts: VIBE_64A came first, but only just ahead of ColomboGMGS2's celesta (0.51) and the same set's other vibraphone sample, "VIBE_A0A" (0.44), so the match is weak. Earliest copy: *Butagee de Iin Janai* (PS1, 1998-02-26), probably same.

SoundFont matches:
- Bill90's SoundFont: “VIBE_64A”, probably same recording, altered (candidate covers 73% of the sample) (used in 9:11 Vibraphones / Vibraphone A A A 58-70; 9:11 Vibraphones / Vibraphone A A A B 58-70)
- Internet Archive scc1t2 / Scc1t2.sf2: “VIBE_64A”, probably same recording, altered (candidate covers 73% of the sample) (used in 0:11 Vibraphone / Vibraphone 58-70; 8:11 Wibraphone / Wibraphone 58-70)
- Hugging Face NewTab/soundfonts/Bank48.sf2: “VIBE_64A”, probably same recording, altered (candidate covers 73% of the sample) (used in 0:11 Vibraphone / Vibraphone 58-70; 0:11 Vibraphone / Vibraphone 58-70)
- musical-artifacts #850 “TrianGMGS Soundfont”: “VIBE_64A”, probably same recording, altered (candidate covers 73% of the sample) (used in 5:98 GlockenChime / Vibraphone A A 58-70)
- Internet Archive strawberry-shortcake-soundfont-collection / Strawberry Shortcake (2003 TV Show) GM Soundfont .sf2: “VIBE_64A”, probably same recording, altered (candidate covers 73% of the sample) (used in 0:11 Vibraphone / Vibraphone 58-70)
- Internet Archive smt-midi-and-soundfont-bullshit / gm (2).sf2: “VIBE_64A”, probably same recording, altered (candidate covers 73% of the sample) (used in 0:11 Vibraphone / Vibraphone 58-70; 1:11 Vibraphone / Vibraphone 58-70)
- Hugging Face Mechai1230/Soundfont-Pack/gm.sf2: “VIBE_64A”, probably same recording, altered (candidate covers 73% of the sample) (used in 0:11 Vibraphone / Vibraphone 58-70; 1:11 Vibraphone / Vibraphone 58-70)

### G0048 Flute

The 2,644-sample version (*SpongeBob: Revenge of the Flying Dutchman*, *The Sims 2 Pets*) is the same recording as the SpongeBob Movie flute (fine detail 0.988 and 0.992), which the SpongeBob study traced to the SC-88 Map flute: *Summon Night X* (DS), credited with SC-8850 "SC-88 Map 000 074 Flute", holds it identical, and the study ruled out the SC-55 and SC-88 Pro flutes. This group's copies are the games that study used (*Kabuki Klash* 1995, *Wizardry Gaiden IV* 1996 identical, *Hot Shots Golf 2* identical). The longer 6,112-sample version (*Madagascar*, *Bibi Blocksberg*, *Enchanted*) is only probably the same take, so the group as a whole is *probable*.

### G0049 Wave 7

A xylophone. It is the same recording as "XYLO_72" in Bill90's SoundFont, Moss Alpha and the gm.sf2 GS set, and as a game font's Xylophone. Credit enrichment favours SC-55 "014 Xylophone": the copy games *RoboTrek* (1994-07-08) and *Bonkers* (1994-10) are both credited with it, p = 1.1e-4. Earliest dated copy: *DragonGun* (1992), probably same. The 1992 *Monkey Island 2* .xm is a later fan-made module.

SoundFont matches:
- Bill90's SoundFont: “XYLO_72”, same recording, with differences (candidate covers 42% of the sample) (used in 1:11 Hard Vibe / Xylophone A A 0-88; 1:106 Tsugaru / Xylophone A A A A 0-88)
- musical-artifacts #544 “Every Video Game Soundfont i made!”: “046”, same recording, with differences (used in 0:13 Xylophone / Xylophone 0-127)
- Internet Archive strawberry-shortcake-soundfont-collection / Strawberry Shortcake (2003 TV Show) GM Soundfont .sf2: “XYLO_72”, same recording, with differences (candidate covers 42% of the sample)
- Internet Archive scc1t2 / Scc1t2.sf2: “XYLO_72”, same recording, with differences (candidate covers 43% of the sample) (used in 0:13 Xylophone / Xylophone 0-88)
- Hugging Face NewTab/soundfonts/Moss Alpha.sf2: “XYLO_72”, same recording, with differences (candidate covers 43% of the sample) (used in 0:13 Xylophone / Xylophone 0-88)
- Internet Archive smt-midi-and-soundfont-bullshit / gm (2).sf2: “XYLO_72”, same recording, with differences (candidate covers 42% of the sample) (used in 0:13 Xylophone / Xylophone 0-88)
- Hugging Face Mechai1230/Soundfont-Pack/gm.sf2: “XYLO_72”, same recording, with differences (candidate covers 42% of the sample) (used in 0:13 Xylophone / Xylophone 0-88)

### G0050 bongo2

The same recording as "Mute Low Conga" in ColomboGMGS2's Ethnic kit (labelled SC-88 Pro) and Touhou.sf2's ETHNIC kit, note 75. Firm copies start in 1998. The 1993 *SegaSonic* copy is only "probably same" and stands alone. The sheet credits two of Schiøler's own games that use this group, *Crash Bandicoot Purple* and *Spyro Orange* (GBA, 2004), with the SC-8850's "SC-88 Map" drum sets (001 STANDARD 1, 049 ORCHESTRA). Those two games use six of the 81 groups, all conga, side-stick and tabla hits; five are the GS recordings named in this report, and the low conga is another recording.

SoundFont matches:
- ColomboGMGS2 v11.6: “Mute Low Conga”, same recording, with differences (used in 126:49 Ethnic (SC-88Pro) / DK-TAL-Ethnic 75-75; 127:49 Ethnic (SC-88Pro) / DK-TAL-Ethnic 75-75)
- musical-artifacts #850 “TrianGMGS Soundfont”: “Mute Low Conga”, same recording, with differences (used in 128:49 Ethnic / Ethnic 75-75; 128:49 Ethnic / Ethnic 75-75)
- Internet Archive smt-midi-and-soundfont-bullshit / Touhou.sf2: “Mute Low Conga”, same recording, with differences (used in 128:49 ETHNIC / ETHNIC by ThomashLe 75-75)
- Hugging Face Mechai1230/Soundfont-Pack/Touhou.sf2: “Mute Low Conga”, same recording, with differences (used in 128:49 ETHNIC / ETHNIC by ThomashLe 75-75)
- musical-artifacts #6004 “Mario Artist: Paint Studio SoundFonts”: “Instr_24_Smp_00”, probably same recording, altered (used in 0:36 Instr_24 / Instr_24 0-127)
- musical-artifacts #1525 “102 Dalmatians: Puppies to the Rescue (PS1/DC/PC) Soundfonts”: “Sample 39”, probably same recording, altered (used in 0:2 Instr bnk0 num2 / Instr bnk0 num2 64-64)

### G0053 Snare

All four recordings in this group are the GS Brush Slap: both Frogger samples and the SpongeBob snares, including SpongeBob Movie sample #17. They are identical or the same recording as Bill90's "D6 Brush Slap1" (BRUSH kit, note 39), Chaos Bank's Brush kit note 39, Aspirin 160 and ColomboGMGS2's Brush kit. They match none of the GS STANDARD snares. **This corrects the SpongeBob study**, which named the SC-88 STANDARD 1 snare (note 38) from a kit-level credit on *Ganbaru Watashi no Kakei Diary*; that game's copy is the brush slap. Earliest firm copy: *Turf Hero* (SNES, 1995-03-21).

SoundFont matches:
- Bill90's SoundFont: “D6 Brush Slap1”, identical (used in 128:32 JAZZ(GS) / Full Drm GS3 A A B A 102-102; 128:40 BRUSH(GS) / GM_GS-40 A 39-39)
- ColomboGMGS2 v11.6: “Brush Slap(R)”, same recording, with differences (used in 126:53 Dholki 126 / DK-XGTech 25-25; 127:53 Dholki 127 / DK-XGTech 25-25)
- Internet Archive fanonpark-midnight-getaway-gba-demos / GM2 Map Soundfont.sf2: “D6 Brush Slap1”, identical (used in 120:40 GM2 Brush / GS_Stand_000 B C G 39-39; 128:40 GS Brush / GS_Stand_000 B 39-39)
- Hugging Face NewTab/soundfonts/GM2_Map_Soundfont.sf2: “D6 Brush Slap1”, identical (used in 120:40 GM2 Brush / GS_Stand_000 B C G 39-39; 128:40 GS Brush / GS_Stand_000 B 39-39)
- Internet Archive families-soundfont-demos / Aspirin_2014_GMGS.sf2: “Brush Slap-Asp”, identical (used in 127:40 BrushXG / Brush 39-39; 127:40 BrushXG / Brush 39-39)
- Internet Archive rkhive / Chaos Bank V1.9 (12Mb).sf2: “Brush Slap”, identical (used in 128:40 Drum [Brush] -SC88P / Drum [Brush] -SC88P 39-39)

### G0057 chinesedrum4

Identical to "High Kotsuzumi" in ColomboGMGS2 (Ethnic kit, SC-88 Pro), Touhou.sf2 (ETHNIC) and Bill90's SoundFont (ETHNIC(88) note 42, ASIA(88pro) note 57). Earliest copy: *Samurai Shodown II* (1994-10-28).

SoundFont matches:
- ColomboGMGS2 v11.6: “High Kotsuzumi”, identical (used in 126:49 Ethnic (SC-88Pro) / DK-TAL-Ethnic 42-42; 127:49 Ethnic (SC-88Pro) / DK-TAL-Ethnic 42-42)
- Bill90's SoundFont: “57=High Kotsuzumi”, identical (used in 128:52 ASIA(88pro) / ASIA D 57-57; 128:49 ETHNIC(88) / ETHNIC A 42-42)
- musical-artifacts #850 “TrianGMGS Soundfont”: “High Kotsuzumi”, identical (used in 128:49 Ethnic / Ethnic 42-42; 128:49 Ethnic / Ethnic 42-42)
- Internet Archive smt-midi-and-soundfont-bullshit / Touhou.sf2: “High Kotsuzumi”, identical (used in 128:49 ETHNIC / ETHNIC by ThomashLe 42-42)
- Hugging Face Mechai1230/Soundfont-Pack/Touhou.sf2: “High Kotsuzumi”, identical (used in 128:49 ETHNIC / ETHNIC by ThomashLe 42-42)
- Internet Archive fanonpark-midnight-getaway-gba-demos / BBP.sf2: “6-36”, same recording, with differences (used in 128:49 Kit: Jpn Perc / Kit: Jpn Perc 42-42)

### G0065 French Horn

Probably the same recording as Bill90's "SC88 FrHorns" (French Horns, note range 53–58; fine detail 0.67). A control check compared the group with all 156 horn, brass, tuba, trombone and trumpet samples in Bill90's and ColomboGMGS2's fonts: this sample stands far above every other one (alignment 0.94; every other sample has fine detail 0.06 or less, the font's other SC-88 horn sample included), so the font match is specific. Game copies agree only 27%, so this still rests on that one font.

SoundFont matches:
- Bill90's SoundFont: “SC88 FrHorns F#2m”, probably same recording, altered (used in 0:60 French Horns / SC88 FrHorns 1 A A A 53-58)
- Internet Archive fanonpark-midnight-getaway-gba-demos / GM2 Map Soundfont.sf2: “SC88 FrHorns F#2m”, probably same recording, altered (used in 0:60 French Horns / SC88 FrHorns 1 A A B 53-58)
- Hugging Face NewTab/soundfonts/GM2_Map_Soundfont.sf2: “SC88 FrHorns F#2m”, probably same recording, altered (used in 0:60 French Horns / SC88 FrHorns 1 A A B 53-58)

### G0070 bongo4

The same source sample as G0028, edited differently. It is identical to Advent GM 7 "CONGA1" (note 62) and the same recording as ColomboGMGS2's "Conga High Muted" and the *Mother 3* bongo. The sheet credits two of Schiøler's own games that use this group, *Crash Bandicoot Purple* and *Spyro Orange* (GBA, 2004), with the SC-8850's "SC-88 Map" drum sets (001 STANDARD 1, 049 ORCHESTRA). Those two games use six of the 81 groups, all conga, side-stick and tabla hits; five are the GS recordings named in this report, and the low conga is another recording.

SoundFont matches:
- ColomboGMGS2 v11.6: “Conga High Muted”, same recording, with differences (used in 126:3 GS Standard MT-32 / DK-StanMT32 62-62; 128:3 Standard MT-32 / DK-StanMT32 62-62)
- Hugging Face NewTab/soundfonts/Advent GM 7.sf2: “CONGA1”, identical (used in 128:0 Standard / CONGA1 62-62)
- musical-artifacts #1592 “RPG Maker DS+ SF2 and MIDI”: “Sample 9”, same recording, with differences (used in 0:0 Instr bnk0 num0 / Instr bnk0 num0 62-62)
- Internet Archive smt-midi-and-soundfont-bullshit / bgm17.sf2: “Sample 9”, same recording, with differences (used in 0:0 Instr bnk0 num0 / Instr bnk0 num0 62-62)
- musical-artifacts #8245 “Nicktoons: Battle for Volcano Island DS Soundfont”: “Sample 2”, same recording, with differences (used in 0:127 Instr bnk0 num127 / Instr bnk0 num127 62-62)
- Internet Archive smt-midi-and-soundfont-bullshit / Onegai_Monsters.sf2: “Instr_54_Smp_00”, same recording, with differences (used in 0:84 drumkit 4 / drumkit 4 28-28)
- musical-artifacts #850 “TrianGMGS Soundfont”: “Conga High Muted”, same recording, with differences (used in 128:57 Rhythm FX (SC-88) / *Standard Drums 62-62; 128:57 Rhythm FX (SC-88) / *Standard Drums 62-62)
- Internet Archive dope-soundfonts / Drumset - Orchestra.sf2: “Conga High Muted”, same recording, with differences (used in 0:0 *Orchestra Drums / *Standart Drums 62-62; 0:0 *Orchestra Drums / *Standart Drums 62-62)

### G0079 Accordion

SpongeBob Movie sample #8. The sheet credits *nintendogs* with "SC-88 Map 022 Accordion Fr", and its accordion is the same recording. Hi-fi copies in *King of Fighters Kyo* (PS1, 1998) and *Thousand Arms* confirm it; the SC-88 Pro's own accordion is a different recording.

### G0080 Wave 20

Identical to Bill90's "C6 Brush Tap1" (BRUSH kit, note 38), and the same recording as ColomboGMGS2's "Brush Tab" and General MIDI 64's "G_BRUSHTAP" (BRUSH, note 38). The *Final Fantasy X* drum-kit rip holds it at keys 37–38, and the sheet credits FFX with SC-8820 drum sets. Earliest copy: *Quiz King of Fighters* (1995-02-25).

SoundFont matches:
- ColomboGMGS2 v11.6: “Brush Tab(R)”, same recording, with differences (used in 128:32 Jazz 1 / DK-GSSnarePB 101-101; 128:33 Jazz 2 / DK-GSSnarePB 101-101)
- ColomboGMGS2 v11.6: “Brush Tab(L)”, same recording, with differences (used in 128:32 Jazz 1 / DK-GSSnarePB 100-100; 128:33 Jazz 2 / DK-GSSnarePB 100-100)
- Bill90's SoundFont: “C6 Brush Tap1”, identical (used in 128:32 JAZZ(GS) / Full Drm GS3 A A B A 100-100; 128:40 BRUSH(GS) / Full Drm GS3 A 100-100)
- musical-artifacts #1131 “Final Fantasy X 2.0 [PS2]”: “Sample 1”, same recording, with differences (used in 0:0 Instrument 0 / layer 1 37-38)
- musical-artifacts #6004 “Mario Artist: Paint Studio SoundFonts”: “Instr_00_Smp_00”, same recording, with differences (used in 0:0 Instr_00 / Instr_00 0-127)
- Internet Archive fanon-park-magical-mayhem-soundfont-demos / General_MIDI_64_1.6.sf2: “G_BRUSHTAP”, same recording, with differences (used in 128:40 BRUSH / BRUSH 38-38)
- Hugging Face NewTab/soundfonts/General_MIDI_64_1.6.sf2: “G_BRUSHTAP”, same recording, with differences (used in 128:40 BRUSH / BRUSH 38-38)

### G0031 clav1

Identical to Bill90's "007 Clav." (used by its "Phase Clav" variation), to the clav in the *New Super Mario Bros. Wii* rip, and to the bass in a *Chocobo Racing* rip. The sheet credits *New Super Mario Bros. Wii* with Roland Fantom-X "040 FS Clavi" and "042 Phase Clavi". But *Chocobo Racing* (PS1, 1999-03-18) holds it identical, and *probably same* copies go back to *Mahou Shoujo Fancy CoCo* (PS1, 1996-09-13). So the recording is older than the Fantom-X (2004). It is an older Roland ROM clav: the SC-55 or SC-88 "008 Clav." or the JV-1080 clavs. Which one first carried it is not settled.

SoundFont matches:
- Bill90's SoundFont: “007 Clav. 63e”, identical (used in 19:84 5th DecaSync / 007 Clav. A A A A AD 58-68; 17:7 Phase Clav / 007 Clav. A A A A AA 58-68)
- musical-artifacts #2882 “New Super Mario Bros. Wii - Athletic & Overworld SoundFont”: “003137”, identical (used in 1:1 000:007 Clav. / 000312 63-66)
- musical-artifacts #850 “TrianGMGS Soundfont”: “007 Clav. 63e”, identical (used in 8:104 Tambra / 007 Clav. A A A A 58-68; 16:104 Tamboura / 007 Clav. A A 58-68)
- Internet Archive fanonpark-midnight-getaway-gba-demos / GM2 Map Soundfont.sf2: “007 Clav. 63e”, identical (used in 3:38 Clav.Bass / 007 Clav. A A A A 58-68; 1:7 Phase Clav. / 007 Clav. A A A 58-68)
- Hugging Face NewTab/soundfonts/GM2_Map_Soundfont.sf2: “007 Clav. 63e”, identical (used in 3:38 Clav.Bass / 007 Clav. A A A A 58-68; 1:7 Phase Clav. / 007 Clav. A A A 58-68)
- musical-artifacts #4027 “My Scrapped Soundfonts”: “picked bass”, identical (used in 0:34 Picked Bass / picked bass 0-127)

### G0000 snaredrum7

No product. Four copies predate Schiøler (earliest *Fire Emblem: Seisen no Keifu*, SNES, 1996-05-14) and all agree with each other, but no copy game is credited with a snare, and no SoundFont or GS kit sample matched.

### G0017 oboe1

Copies mostly disagree with each other (25%), so they are look-alikes of a near-pure tone. No product.

SoundFont matches:
- Hugging Face NewTab/soundfonts/FM-PCM GM 0.74r102.sf2: “SoftEPHigh”, same recording, with differences [pure-tone evidence only] (used in 127:3 Elec Piano1 / ST.SoftEP 89-110; 0:4 FM-EP 1 / ST.SoftEP 89-110)
- Hugging Face NewTab/soundfonts/FM-PCM GM 0.74r102.sf2: “SoftEPMH”, same recording, with differences [pure-tone evidence only] (used in 127:3 Elec Piano1 / ST.SoftEP 66-88; 0:4 FM-EP 1 / ST.SoftEP 66-88)

### G0019 Choir Organ

SpongeBob Movie sample #7. Earliest firm copy: *Butagee de Iin Janai* (PS1, 1998-02-26). A partial copy is in *Puyo Puyo Sun 64* (1997), and *Seireiki Rayblade* (PS1, 2000) is ear-to-ear identical. syn Sophia's DS bank, which also holds the SC-88 kick, snare and flute, has it, so it probably comes from the same SC-88-derived set. A SoundFont of *Paper Mario*'s (N64, 2000) instruments holds it too (same recording, fine detail 0.95), in the presets the font names Rock Organ (GM program 19). The sheet credits *Paper Mario* with three SC-88 Pro organs, among them "SC-88 Map 019 008 Rotary Org.", a variation on that same program. That is the only credit that comes near it, and it is a lead rather than a product: the rotary and rock organ samples in Bill90's font (including "Rotary Org -SC88P") and in ColomboGMGS2 are different recordings.

SoundFont matches:
- Internet Archive the-ultimate-earthbound-soundfont / The_Finished_Paper_Mario_Soundfont_V3.3.sf2: “Instr_06_Smp_04”, same recording, with differences (used in 19:18 Goomba Rock Organ / GmbVilg-RkOrg 0-127)
- Internet Archive smt-midi-and-soundfont-bullshit / Paper_Mario_SF_1_1.sf2: “Instr_06_Smp_04”, same recording, with differences (used in 19:18 Rock Organ / GmbVilg-RkOrg 0-127; 25:19 Rock Organ 2 / GmbVilg-RkOrg 0-127)

### G0032 Pad Strings

Earliest copy: *Pokémon Stadium 2* (N64, 2000-12-14), probably same. Copies agree only 50%. No credit.

### G0059 harpsichord1

One copy: *Summon Night* (PS1, 2000-01-06), probably same. The Barbie study called it weak. No credit.

### G0060 piccolo1

A near-pure tone. Matches (ColomboGMGS2 "Recorder98", DooM.sf2 "Piccol-7") rest on pure-tone evidence only, and copies agree only 17%. No product.

SoundFont matches:
- ColomboGMGS2 v11.6: “Recorder98L”, same recording, with differences [pure-tone evidence only] (used in 0:74 Recorder / RecorderOrpheus1 97-127)
- musical-artifacts #4027 “My Scrapped Soundfonts”: “Sine Wave”, same recording, with differences [pure-tone evidence only] (used in 0:82 Sine Wave / Sine Wave 0-127)

### G0066 Banjo

Earliest copy: *Earthworm Jim 2* (SNES, 1995-11), probably same. No credit. The Game Boy Advance.sf2 "Banjo 1" match is uncertain.

### G0067 Wave 12

SpongeBob Movie sample #3 (Choir Organ 2). Earliest copy: *Seireiki Rayblade* (PS1, 2000-03-23), probably same; that game also holds the Choir Organ (G0019). No credit.

### G0072 Wave 14

Two copies: *Toys Dream* (PS1, 1998-11-26), probably same, and *Kira Kira Pop Princess* (DS, 2006), same recording. No credit.

### G0078 Glockenspiel

SpongeBob Movie sample #14, a vibraphone. Earliest copy: *Newman Haas IndyCar* (SNES, 1994-11). It is not a Roland SOUND Canvas, JV or XV vibraphone (checked). The only credit on a copy is IK Multimedia SampleTank 2 XL "Vibes 2" (2003), which is younger than the 1994 copy, so SampleTank carried an older recording.

### G0001 bassdrum1

Only copy: *Jimmy Neutron: Attack of the Twonkies* (GBA, GAX, 2002), identical. No GS kit kick matched (best fine detail 0.12).

### G0016 crash1

Only copy: *Jimmy Neutron: Attack of the Twonkies* (GBA, GAX, 2002), probably same.

### G0054 flute_01

Only copy: American Dragon: Jake Long DS prototype (2005), identical. A game by another GAX studio, so it shares the bank rather than being a source.

### G0055 1_chuckb

Only copy: Tony Hawk's Underground (GBA, 2003), identical. A game by another GAX studio, so it shares the bank rather than being a source.

### G0056 1_chuckd

Only copy: Tony Hawk's Underground (GBA, 2003), identical. A game by another GAX studio, so it shares the bank rather than being a source.

### G0073 Wave 15

Only copy: Monster House (DS, 2006), identical. A game by another GAX studio, so it shares the bank rather than being a source.

### G0074 Wave 16

Only copy: Monster House (DS, 2006), identical. A game by another GAX studio, so it shares the bank rather than being a source.

### G0003 Sine Wave

A plain sine wave. Its only copy is in a later DS game. A sine has no source product.

### G0009 marimba1

The same recording as the SpongeBob Movie marimba (SBM #20; fine detail 0.87-0.92), which the SpongeBob study could not trace either: a hard-mallet bar with 3:1 partials, a xylophone-like tone. It is not the E-MU Proteus/1 marimba that the sheet credits on the home-console *Crash Nitro Kart* (2003), whose GBA version uses this group: the Proteus marimba in the *Super Mario Kart* rips is a different recording. No other copy: the only SoundFont that holds it (an edit with a shorter tail) is ripped from Schiøler's own *Crash Bandicoot Fusion* (*Crash Purple*, 2004).

### G0022 ice1

Four recordings share this group. The main one, Barbie's "ice1" (in *Barbie as the Princess and the Pauper*, *Barbie and the Magic of Pegasus*, *Barbie in the 12 Dancing Princesses*, *The Polar Express* and two *Scooby-Doo! Unmasked* samples), had no copy in the Barbie study either (its nine fast-scan hits and two credited hits, best *Live A Live*, were all different recordings). The longest member (*Mighty Beanz*) and the *Kong* / *Ant Bully* and *Jimmy Neutron* samples are three other pads. No copy of any of them.

### G0036 Wave 3

Not a shared recording: eleven different sounds from seven games (a *Jazz Jackrabbit* tone, synth tones and noise hits in *Brother Bear*, *Lion King 1½*, *X2*, *Codename: Kids Next Door*, *Madagascar*, *Shrek the Third*) were put in one group by the first clustering. Checked pairwise, no two are the same recording. Two of the noise hits are Roland kit sounds: the *X2* one is the SC-88 ETHNIC Wadaiko Rim (same recording as Bill90's "51=Wadaiko Rim", fine detail 0.97) and the *Kids Next Door* one is the GS Mute High Conga of G0028 / G0070 (0.88-0.91). The rest have no copy.

### G0071 Clean Guitar

Three different recordings share this group. The main one, in the three SpongeBob games, is SpongeBob Movie sample #22 (Banjo), with no copy anywhere; the home-console *Lights, Camera, Pants!* is credited with Northstar Global Instruments "Banjo 1S", but that version is not in the rips. The longest member, *Disney's Extreme Skate Adventure* "?Noise Percuss", is the GS **Brush Slap** (BRUSH set, note 39): the same recording as G0053's snares (fine detail 0.84-0.94) and as Bill90's "D6 Brush Slap1" and ColomboGMGS2's "Brush Slap" (0.87-0.91). The *Crash Nitro Kart* member is a third sound, untraced.

SoundFont matches of the group’s longest member:
- Bill90's SoundFont: “D6 Brush Slap1”, same recording, with differences (used in 128:32 JAZZ(GS) / Full Drm GS3 A A B A 102-102; 128:40 BRUSH(GS) / Full Drm GS3 A 102-102)
- ColomboGMGS2 v11.6: “Brush Slap(R)”, same recording, with differences (used in 128:40 Brush / DK-Brush01 39-39; 128:41 Swirls / DK-Brush10 39-39)
- ColomboGMGS2 v11.6: “Brush Slap(L)”, same recording, with differences (used in 128:32 Jazz 1 / DK-GSSnarePB 102-102; 128:32 Jazz 1 / DK-GSSnarePB 103-103)
- Bill90's SoundFont: “E6 Brush Slap3”, probably same recording, altered (candidate covers 46% of the sample) (used in 128:32 JAZZ(GS) / Full Drm GS3 A A B A 104-104; 128:40 BRUSH(GS) / Full Drm GS3 A 104-104)

## Groups with no copy

G0002 string1, G0005 orch1, G0007 Phew Bass, G0008 Hi-Hat, G0009 marimba1, G0011 syguitar5, G0013 hiphophihat1, G0014 pizz1, G0015 synthbass1, G0018 Timpani, G0020 Wave 1, G0021 Synth Kick, G0022 ice1, G0023 Rock Saw, G0024 bd01, G0025 disty1, G0026 hiphopsnare1, G0027 Female Choir, G0029 Snare, G0030 Wave 2, G0033 Synth Strings, G0035 Low Strings, G0036 Wave 3, G0037 crashbass1, G0038 synth3, G0039 trumpet1, G0040 Wave 4, G0041 Harp, G0042 Wave 5, G0044 Wave 6, G0046 suspence1, G0047 Brass, G0051 string1, G0052 Wave 8, G0058 choir2, G0061 Wave 9, G0062 Timpani, G0063 Wave 10, G0064 Wave 11, G0068 Wave 13, G0069 Clean Guitar, G0071 Clean Guitar, G0075 Wave 17, G0076 Wave 18, G0077 Wave 19.

No game rip, SoundFont or GS drum-kit sample holds these. Most are synth basses, pads, short single-cycle "Wave N" loops and effects that were probably made for these games or their GAX bank.

## What changed against earlier studies

- **SpongeBob Movie snare (#17)**: the SpongeBob study named Roland SC-88 STANDARD 1 snare (note 38) from a kit-level credit. Direct comparison with GS fonts shows it is the **GS Brush Slap** (BRUSH set, note 39): identical to Bill90’s “D6 Brush Slap1” and different from every STANDARD snare. The same holds for the other SpongeBob snare (N0038) and both Frogger samples in G0053.
- **Side Stick (G0012)**: the earliest copy is *Yuujin no Furi Furi Girls* (SNES, 1994-07-01), not *Super Mario Bros. 3* (1988); that entry was a fan-made `.it` module.
- **Wave 7 (G0049)**: the 1992 *Monkey Island 2* `.xm` is a later fan module; the earliest dated copy is *DragonGun* (1992).
- **Flute (G0048)** is the SpongeBob Movie flute (SBM #18, Roland SC-88 Map "074 000 Flute"); the clustering kept the two apart because the SBM version is a separate edit.
- **marimba1 (G0009)** is the SpongeBob Movie marimba (SBM #20), untraced in both studies.
- **Groups with more than one recording** (section above): the first version traced each group’s longest member. For bongo3 (G0006) that member is the odd one out; the recording in 13 of the group’s games, including *Crash Bandicoot Purple*, is identical to the GS Open High Conga, so the product stands and is now firm. bongo1 (G0010) in *Crash Bandicoot Purple* and *Spyro Orange* is a different low conga from the GS one. Clean Guitar (G0071) is three sounds; its longest member is the GS Brush Slap.
- **synthbass1 (G0015) and Choir Organ (G0019)** were left out of the first fast scan and SoundFont passes by a duplicate rule carried over from the SpongeBob study, where those two numbers were duplicate SBM samples. They are now in the SoundFont scans and in a scan of the credited-game bank; the full 14,181-archive game-rip scan has not been rerun for them. G0019’s reading comes from the SpongeBob study, which did scan it (SBM #7).
- **Weak kit matches dropped**: drum-kit samples that scored only *probably same* with fine detail under 0.75 (for example a Hand Clap and an 808 snare against the Kick Drum) are look-alikes and are no longer listed. The same rule now applies to all SoundFont matches; the two weak font matches that readings rest on were checked against every sample of that instrument family in the two GS fonts. The French Horn (G0065) match is specific. The Glockenspiel (G0045) match is only just ahead of a celesta, so it is now *weak*, not *probable*.
- **Fonts ripped from Schiøler’s own games** (*Crash Bandicoot Fusion*, *Crash Nitro Kart*) are not listed as matches, nor is the *Madagascar* DS rip, which holds the GBA game’s samples.

