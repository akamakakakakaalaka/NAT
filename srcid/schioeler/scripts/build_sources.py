"""Final per-group source table for the 81 most-shared samples of Schiøler's GAX games.
Merges: COPIES.json (dated copies in game rips), the SoundFont deep checks (sf_evidence.json + kit_gs.jsonl),
the earlier single-game studies, and the curated reading below.  Writes SOURCES.json and SOURCES.md.
usage: python3 build_sources.py <out_dir>"""
import json, re, sys, os, collections
OUT = sys.argv[1]
C = json.load(open(os.path.join(os.environ.get('SCHIOELER_DIR', 'schioeler'), 'COPIES.json')))
E = json.load(open('sf_evidence.json'))
CL = json.load(open('../ms/clusters.json'))
MA = {str(a['id']): a['name'].strip() for a in json.load(open('../sf/meta/all_sf2.json'))}
POS = ('identical', 'same', 'probably')

def font_name(f):
    if f.startswith('ma:'): return f"musical-artifacts #{f[3:]} \u201c{MA.get(f[3:], '?')}\u201d"
    if f.startswith('hf:'): return 'Hugging Face ' + f[3:]
    if f.startswith('ia:'):
        p = f[3:].split('/'); return f"Internet Archive {p[0]} / {p[-1]}"
    return {"Bill90's SoundFont.sf2": "Bill90's SoundFont", 'ColomboGMGS2.sf2': 'ColomboGMGS2 v11.6'}.get(f, f)

# SoundFonts ripped from Schiøler's own games hold his samples, so they are not sources (Crash Fusion is Crash Purple's European title;
# the Madagascar DS rip holds the GBA game's samples identically: the DS version, also Vicarious Visions, 2005)
OWN = ('/[GBA] Crash Bandicoot Fusion/', '/[GBA] Crash Nitro Kart/', '/Madagascar ds sf2 and midi/')
def own(f, smp=''): return any(x in f for x in OWN) or smp.startswith('MDGSC')   # Sarukh's DS GM font names its Madagascar DS samples MDGSC_n

# kit pass (every drum-kit sample of the two GS reference fonts)
KIT = collections.defaultdict(list)
if os.path.exists('deep/kit_gs.jsonl'):
    for l in open('deep/kit_gs.jsonl'):
        r = json.loads(l)
        if r['verdict'].startswith(POS) and not (r['verdict'].startswith('probably') and (r.get('detail') or 0) < 0.75):   # weak 'probably' kit hits are look-alikes
            KIT[r['target']].append(dict(font=font_name(r['font']), sample=r['cand'], verdict=r['verdict'], presets=r['uses'][:3], via='kit pass'))

OKMOD = re.compile(r'\((PC∕DOS|Amiga|Windows|Mac|Windows∕Mac∕etc\.|Atari ST|Acorn|PC|DOS|Pocket PC)')
FMT = {'xm': 1994, 's3m': 1994, 'it': 1995, 'mptm': 2007}
def dropped(c):
    a = c['archive']
    if not a.startswith('Game Mods/'): return None
    if not OKMOD.search(a): return 'fan remake of a console game'
    ext = a.rsplit('.', 1)[-1].lower(); y = c['date'][:4]
    if ext in FMT and y.isdigit() and int(y) < FMT[ext]: return f'.{ext} module dated before its format existed'
    return None
def game_of(a):
    s = a.split('/')
    if a.startswith('Game Mods/'): return s[-2]
    n = re.sub(r'\.7z$', '', s[-1]); plat = re.findall(r'\[([A-Za-z0-9 ]+)\]$', n)
    base = re.split(r' \((?:\d{4}|-|conv|Prototype|ut|v\d)', n)[0].strip()
    base = re.sub(r' \[ut\]$', '', base)
    if s[0] in ('vgm',) or len(s) < 3: return base
    return base + (f' ({plat[0]})' if plat else '')
FIRM = ('identical', 'same recording')

SBM = 'SpongeBob Movie study (`../DEEP_ANALYSIS.md`, `../SOURCES_FOUND.json`)'
BARBIE = 'Barbie study (`../barbie_princess_pauper/README.md`)'
# status: product | family | earliest-copy | gax-only | synthetic | none
CUR = {
 0: dict(status='earliest-copy', summary='No product. Four copies predate Schiøler (earliest *Fire Emblem: Seisen no Keifu*, SNES, 1996-05-14) and all agree with each other, but no copy game is credited with a snare, and no SoundFont or GS kit sample matched.'),
 1: dict(status='gax-only', summary='Only copy: *Jimmy Neutron: Attack of the Twonkies* (GBA, GAX, 2002), identical. No GS kit kick matched (best fine detail 0.12).'),
 3: dict(status='synthetic', summary='A plain sine wave. Its only copy is in a later DS game. A sine has no source product.'),
 4: dict(status='product', product='Roland SR-JV80-02 Orchestral (1993)', preset='186 Harp 1', confidence='probable',
    summary='A Roland harp. The Barbie study found identical copies in *Sonic Advance* and *Vagrant Story*, both credited with SR-JV80-02 "186 Harp 1" at the copy. SoundFonts agree that it is a Roland harp: ColomboGMGS2 names the sample "Roland Cel Harp". The *Paper Mario* and *Rhythm Heaven* (DS) game fonts hold the same recording, and the sheet credits those games with "SC-88 Map 047 Harp" (SC-88 Pro / SC-8850). So Roland used the same harp recording in the SC-88 map, and the earliest credited product is the SR-JV80-02. Earliest copy: *TwinBee Yahho!* (Konami GX, 1995-04-19).'),
 6: dict(status='product', product='Roland GS standard drum set (SOUND Canvas SC-55, 1991, and later GS modules)', preset='Open High Conga (note 63), main recording', confidence='strong',
    summary='bongo3 holds two recordings (see *Groups that hold more than one recording*). The main one, in 13 of the group\'s games (*Crash Bandicoot Purple*, *Madagascar*, *Over the Hedge*, *Brother Bear* and others), is identical to "D#4 Open High Conga" in Bill90\'s SoundFont (GS STANDARD kit, note 63): three of its copies were compared directly, fine detail 0.961-0.967. The GM Bank 8.22 font calls it "OHICONGA", and the *Mother 3* rip, credited with SK-88 Pro STANDARD 1 / ETHNIC, holds it too. The group\'s longest member, used in *Mighty Beanz* and (with *Jimmy Neutron* and *Foster\'s Home*) a second recording, is a different drum (fine detail 0.41 against the GS conga); the first version of this report traced that member and called it only *probably same*. Earliest copy: *J.League Super Soccer* (SNES, 1994-03-18), probably same; first firm copy *Tower Dream 2* (PS1, 1998-12-23); *The King of Fighters \'97* (Neo Geo, 1997) also holds the main recording (fine detail 0.93). The sheet credits two of Schiøler\'s own games that use this recording, *Crash Bandicoot Purple* and *Spyro Orange* (GBA, 2004), with the SC-8850\'s "SC-88 Map" drum sets (001 STANDARD 1, 049 ORCHESTRA).'),
 8: dict(status='none', summary='No copy in any game rip, SoundFont or GS kit.'),
 9: dict(status='none', summary='The same recording as the SpongeBob Movie marimba (SBM #20; fine detail 0.87-0.92), which the SpongeBob study could not trace either: a hard-mallet bar with 3:1 partials, a xylophone-like tone. It is not the E-MU Proteus/1 marimba that the sheet credits on the home-console *Crash Nitro Kart* (2003), whose GBA version uses this group: the Proteus marimba in the *Super Mario Kart* rips is a different recording. No other copy: the only SoundFont that holds it (an edit with a shorter tail) is ripped from Schiøler\'s own *Crash Bandicoot Fusion* (*Crash Purple*, 2004).'),
 10: dict(status='product', product='Roland GS standard drum set (SOUND Canvas SC-55, 1991, and later GS modules)', preset='Low Conga (note 64)', confidence='strong',
    summary='Identical to the low conga in Bill90\'s SoundFont (its SC-88 ETHNIC kit), GM Bank 8.22 MB ("LOWCONGA", Standard kit note 64), Advent GM 7 and Chaos Bank V1.9 (SC-88 Pro Room kit and its CM-64/MT-32 kit, note 64). It is the same recording as ColomboGMGS2\'s "Open Low Conga" in its SC-55 Standard kit. Copies reach back to *Art of Fighting 2* (Neo Geo, 1994-02-03, same recording 0.989), before the SC-88, so the SC-55 generation is the earliest fit. 211 copies. The sheet credits two of Schiøler\'s own games that use this group, *Crash Bandicoot Purple* and *Spyro Orange* (GBA, 2004), with the SC-8850\'s "SC-88 Map" drum sets, but those games (and *Tak*, *That\'s So Raven 2*, *everGirl*) hold a **different** low conga under this group: its closest GS kit sample is the Open Low Conga, and the fine detail does not line up (0.07-0.11). Two more recordings sit in the group (*Brother Bear* / *Lion King 1½*, and *The Cat in the Hat*). The SC-55 Low Conga trace holds for the main recording (7 games: *Madagascar*, *Over the Hedge*, *The Ant Bully*, *Bruce Lee* and others).'),
 12: dict(status='product', product='Roland GS standard drum set (SOUND Canvas SC-55, 1991, and later GS modules)', preset='Side Stick (note 37)', confidence='strong',
    summary='The same recording as ColomboGMGS2\'s Side Stick (SC-55 Standard kit, note 37), "SIDE_60" in the gm.sf2 conversion of the Roland-made GS Wavetable set, and Chaos Bank\'s Side Stick. DooM.sf2 names a copy "Rim Shot [St1] -SC88". Earliest dated copy: *Yuujin no Furi Furi Girls* (SNES, 1994-07-01). The 1988 *Super Mario Bros. 3* entry in the scan was a fan-made module, not a 1988 copy. The sheet credits two of Schiøler\'s own games that use this group, *Crash Bandicoot Purple* and *Spyro Orange* (GBA, 2004), with the SC-8850\'s "SC-88 Map" drum sets (001 STANDARD 1, 049 ORCHESTRA). Those two games use six of the 81 groups, all conga, side-stick and tabla hits; five are the GS recordings named in this report, and the low conga is another recording.'),
 16: dict(status='gax-only', summary='Only copy: *Jimmy Neutron: Attack of the Twonkies* (GBA, GAX, 2002), probably same.'),
 17: dict(status='earliest-copy', confidence='weak', summary='Copies mostly disagree with each other (25%), so they are look-alikes of a near-pure tone. No product.'),
 19: dict(status='earliest-copy', early=dict(date='1998-02-26', game="''Butagee'' de Iin Janai (PS1)", verdict='same recording, with differences (SpongeBob study)'), summary='SpongeBob Movie sample #7. Earliest firm copy: *Butagee de Iin Janai* (PS1, 1998-02-26). A partial copy is in *Puyo Puyo Sun 64* (1997), and *Seireiki Rayblade* (PS1, 2000) is ear-to-ear identical. syn Sophia\'s DS bank, which also holds the SC-88 kick, snare and flute, has it, so it probably comes from the same SC-88-derived set. A SoundFont of *Paper Mario*\'s (N64, 2000) instruments holds it too (same recording, fine detail 0.95), in the presets the font names Rock Organ (GM program 19). The sheet credits *Paper Mario* with three SC-88 Pro organs, among them "SC-88 Map 019 008 Rotary Org.", a variation on that same program. That is the only credit that comes near it, and it is a lead rather than a product: the rotary and rock organ samples in Bill90\'s font (including "Rotary Org -SC88P") and in ColomboGMGS2 are different recordings.'),
 28: dict(status='product', product='Roland GS standard drum set (SOUND Canvas SC-55, 1991, and later GS modules)', preset='Mute High Conga (note 62)', confidence='strong',
    summary='The same recording as Bill90\'s Mute High Conga (GS STANDARD and ROOM kits, note 62), ColomboGMGS2\'s "Mute High Conga" (SC-55 Standard) and "Conga High Muted" (its MT-32 kit), Chaos Bank, Advent GM 7 "CONGA1" and 16bit_Soundfont "62_conga1". The *Mother 3* and *Metal Slug* rips hold it too. Earliest copy: *J.League Super Soccer* (SNES, 1994-03-18).'),
 31: dict(status='family', product='Roland clavinet wave (pre-1996 Roland ROM; later in the Fantom-X)', preset='Clav.', confidence='probable',
    summary='Identical to Bill90\'s "007 Clav." (used by its "Phase Clav" variation), to the clav in the *New Super Mario Bros. Wii* rip, and to the bass in a *Chocobo Racing* rip. The sheet credits *New Super Mario Bros. Wii* with Roland Fantom-X "040 FS Clavi" and "042 Phase Clavi". But *Chocobo Racing* (PS1, 1999-03-18) holds it identical, and *probably same* copies go back to *Mahou Shoujo Fancy CoCo* (PS1, 1996-09-13). So the recording is older than the Fantom-X (2004). It is an older Roland ROM clav: the SC-55 or SC-88 "008 Clav." or the JV-1080 clavs. Which one first carried it is not settled.'),
 32: dict(status='earliest-copy', confidence='weak', summary='Earliest copy: *Pokémon Stadium 2* (N64, 2000-12-14), probably same. Copies agree only 50%. No credit.'),
 59: dict(status='earliest-copy', confidence='weak', summary='One copy: *Summon Night* (PS1, 2000-01-06), probably same. The Barbie study called it weak. No credit.'),
 72: dict(status='earliest-copy', confidence='weak', summary='Two copies: *Toys Dream* (PS1, 1998-11-26), probably same, and *Kira Kira Pop Princess* (DS, 2006), same recording. No credit.'),
 34: dict(status='product', product='Roland SOUND Canvas SC-88 (1994), ETHNIC drum set', preset='Tabla Na (note 58)', confidence='strong',
    summary='Identical to "Tabla Na" in ColomboGMGS2 (Ethnic kit, SC-88 Pro) and Touhou.sf2 (ETHNIC kit), and the same recording as Bill90\'s ETHNIC(88) Tabla Na. The *Final Fantasy X* rip, which the sheet credits with "SC-8820 Drum Set 050 ETHNIC: Tablas", holds it identical, and so does the *Shin Megami Tensei* PS1 rip (credited with the SC-88 Pro). Firm copies start in 1997. The 1992 *Street Fighter II CE* copy is only "probably same" and stands alone. The sheet credits two of Schiøler\'s own games that use this group, *Crash Bandicoot Purple* and *Spyro Orange* (GBA, 2004), with the SC-8850\'s "SC-88 Map" drum sets (001 STANDARD 1, 049 ORCHESTRA). Those two games use six of the 81 groups, all conga, side-stick and tabla hits; five are the GS recordings named in this report, and the low conga is another recording.'),
 43: dict(status='product', product='Roland SOUND Canvas SC-88 (1994)', preset='Jazz Kick 1 (GS JAZZ drum set, note 36)', confidence='probable',
    summary='SpongeBob Movie sample #16. The SpongeBob study found it identical in *Ganbaru Watashi no Kakei Diary* (DS), whose drums the sheet credits to the SC-88 map drum sets. It is also the same recording as ColomboGMGS2\'s "JazzK1" in its GS kick set and as "B2 Jazz Kick1" in the GM2 Map SoundFont, and ChoriumRevA holds it identical (fine detail 0.93) as "[88] Jazz Kick1", the tag that font gives its SC-88 kit samples (its "[88] Brush Slap1" is G0053\'s brush slap; its "[88] Standard2 Kick1" is a different kick). The GM2 Map font plays it at note 36 of its GS JAZZ kit. So the fonts agree it is the SC-88\'s Jazz Kick 1. The SpongeBob study named the SC-88 map\'s STANDARD 1 kick from the DS game\'s kit-level credit; the sample itself is the JAZZ kit kick. All seven members (SpongeBob, *Cat in the Hat* at twice the rate, *M&M\'s Blast!*, *Frogger*) are this one recording. Firm copies from *Tokimeki Memorial* (PS1, 1995-10-13). Three earlier copies (1990–1993) are only "probably same".'),
 45: dict(status='product', product='Roland GS sound set (SOUND Canvas line)', preset='Vibraphone', confidence='weak',
    summary='Probably the same recording as "VIBE_64A", the vibraphone sample in Bill90\'s SoundFont and in the gm.sf2 conversion of the Roland-made GS Wavetable set (fine detail 0.62). The recording is a vibraphone, not a glockenspiel. A control check compared the group with all 176 bell, chime, vibraphone, celesta, glockenspiel, xylophone and marimba samples in Bill90\'s and ColomboGMGS2\'s fonts: VIBE_64A came first, but only just ahead of ColomboGMGS2\'s celesta (0.51) and the same set\'s other vibraphone sample, "VIBE_A0A" (0.44), so the match is weak. Earliest copy: *Butagee de Iin Janai* (PS1, 1998-02-26), probably same.'),
 48: dict(status='product', product='Roland SOUND Canvas SC-88 (1994)', preset='SC-88 Map 074 000 Flute', confidence='probable',
    summary='The 2,644-sample version (*SpongeBob: Revenge of the Flying Dutchman*, *The Sims 2 Pets*) is the same recording as the SpongeBob Movie flute (fine detail 0.988 and 0.992), which the SpongeBob study traced to the SC-88 Map flute: *Summon Night X* (DS), credited with SC-8850 "SC-88 Map 000 074 Flute", holds it identical, and the study ruled out the SC-55 and SC-88 Pro flutes. This group\'s copies are the games that study used (*Kabuki Klash* 1995, *Wizardry Gaiden IV* 1996 identical, *Hot Shots Golf 2* identical). The longer 6,112-sample version (*Madagascar*, *Bibi Blocksberg*, *Enchanted*) is only probably the same take, so the group as a whole is *probable*.'),
 49: dict(status='product', product='Roland SOUND Canvas SC-55 (1991)', preset='014 Xylophone', confidence='probable',
    summary='A xylophone. It is the same recording as "XYLO_72" in Bill90\'s SoundFont, Moss Alpha and the gm.sf2 GS set, and as a game font\'s Xylophone. Credit enrichment favours SC-55 "014 Xylophone": the copy games *RoboTrek* (1994-07-08) and *Bonkers* (1994-10) are both credited with it, p = 1.1e-4. Earliest dated copy: *DragonGun* (1992), probably same. The 1992 *Monkey Island 2* .xm is a later fan-made module.'),
 50: dict(status='product', product='Roland SOUND Canvas SC-88 Pro (1996), ETHNIC drum set', preset='Mute Low Conga (note 75)', confidence='probable',
    summary='The same recording as "Mute Low Conga" in ColomboGMGS2\'s Ethnic kit (labelled SC-88 Pro) and Touhou.sf2\'s ETHNIC kit, note 75. Firm copies start in 1998. The 1993 *SegaSonic* copy is only "probably same" and stands alone. The sheet credits two of Schiøler\'s own games that use this group, *Crash Bandicoot Purple* and *Spyro Orange* (GBA, 2004), with the SC-8850\'s "SC-88 Map" drum sets (001 STANDARD 1, 049 ORCHESTRA). Those two games use six of the 81 groups, all conga, side-stick and tabla hits; five are the GS recordings named in this report, and the low conga is another recording.'),
 53: dict(status='product', product='Roland GS drum sets (SOUND Canvas SC-55, 1991, and later GS modules), BRUSH set', preset='Brush Slap (note 39)', confidence='strong',
    summary='All four recordings in this group are the GS Brush Slap: both Frogger samples and the SpongeBob snares, including SpongeBob Movie sample #17. They are identical or the same recording as Bill90\'s "D6 Brush Slap1" (BRUSH kit, note 39), Chaos Bank\'s Brush kit note 39, Aspirin 160 and ColomboGMGS2\'s Brush kit. They match none of the GS STANDARD snares. **This corrects the SpongeBob study**, which named the SC-88 STANDARD 1 snare (note 38) from a kit-level credit on *Ganbaru Watashi no Kakei Diary*; that game\'s copy is the brush slap. Earliest firm copy: *Turf Hero* (SNES, 1995-03-21).'),
 57: dict(status='product', product='Roland SOUND Canvas SC-88 (1994), ETHNIC drum set', preset='High Kotsuzumi (note 42; ASIA set note 57 on the SC-88 Pro)', confidence='strong',
    summary='Identical to "High Kotsuzumi" in ColomboGMGS2 (Ethnic kit, SC-88 Pro), Touhou.sf2 (ETHNIC) and Bill90\'s SoundFont (ETHNIC(88) note 42, ASIA(88pro) note 57). Earliest copy: *Samurai Shodown II* (1994-10-28).'),
 60: dict(status='earliest-copy', confidence='weak', summary='A near-pure tone. Matches (ColomboGMGS2 "Recorder98", DooM.sf2 "Piccol-7") rest on pure-tone evidence only, and copies agree only 17%. No product.'),
 65: dict(status='product', product='Roland SOUND Canvas SC-88 (1994)', preset='French Horns', confidence='weak',
    summary='Probably the same recording as Bill90\'s "SC88 FrHorns" (French Horns, note range 53–58; fine detail 0.67). A control check compared the group with all 156 horn, brass, tuba, trombone and trumpet samples in Bill90\'s and ColomboGMGS2\'s fonts: this sample stands far above every other one (alignment 0.94; every other sample has fine detail 0.06 or less, the font\'s other SC-88 horn sample included), so the font match is specific. Game copies agree only 27%, so this still rests on that one font.'),
 66: dict(status='earliest-copy', summary='Earliest copy: *Earthworm Jim 2* (SNES, 1995-11), probably same. No credit. The Game Boy Advance.sf2 "Banjo 1" match is uncertain.'),
 67: dict(status='earliest-copy', summary='SpongeBob Movie sample #3 (Choir Organ 2). Earliest copy: *Seireiki Rayblade* (PS1, 2000-03-23), probably same; that game also holds the Choir Organ (G0019). No credit.'),
 70: dict(status='product', product='Roland GS standard drum set (SOUND Canvas SC-55, 1991, and later GS modules)', preset='Mute High Conga (note 62)', confidence='strong',
    summary='The same source sample as G0028, edited differently. It is identical to Advent GM 7 "CONGA1" (note 62) and the same recording as ColomboGMGS2\'s "Conga High Muted" and the *Mother 3* bongo. The sheet credits two of Schiøler\'s own games that use this group, *Crash Bandicoot Purple* and *Spyro Orange* (GBA, 2004), with the SC-8850\'s "SC-88 Map" drum sets (001 STANDARD 1, 049 ORCHESTRA). Those two games use six of the 81 groups, all conga, side-stick and tabla hits; five are the GS recordings named in this report, and the low conga is another recording.'),
 71: dict(status='none', summary='Three different recordings share this group. The main one, in the three SpongeBob games, is SpongeBob Movie sample #22 (Banjo), with no copy anywhere; the home-console *Lights, Camera, Pants!* is credited with Northstar Global Instruments "Banjo 1S", but that version is not in the rips. The longest member, *Disney\'s Extreme Skate Adventure* "?Noise Percuss", is the GS **Brush Slap** (BRUSH set, note 39): the same recording as G0053\'s snares (fine detail 0.84-0.94) and as Bill90\'s "D6 Brush Slap1" and ColomboGMGS2\'s "Brush Slap" (0.87-0.91). The *Crash Nitro Kart* member is a third sound, untraced.'),
 22: dict(status='none', summary='Four recordings share this group. The main one, Barbie\'s "ice1" (in *Barbie as the Princess and the Pauper*, *Barbie and the Magic of Pegasus*, *Barbie in the 12 Dancing Princesses*, *The Polar Express* and two *Scooby-Doo! Unmasked* samples), had no copy in the Barbie study either (its nine fast-scan hits and two credited hits, best *Live A Live*, were all different recordings). The longest member (*Mighty Beanz*) and the *Kong* / *Ant Bully* and *Jimmy Neutron* samples are three other pads. No copy of any of them.'),
 36: dict(status='none', summary='Not a shared recording: eleven different sounds from seven games (a *Jazz Jackrabbit* tone, synth tones and noise hits in *Brother Bear*, *Lion King 1½*, *X2*, *Codename: Kids Next Door*, *Madagascar*, *Shrek the Third*) were put in one group by the first clustering. Checked pairwise, no two are the same recording. Two of the noise hits are Roland kit sounds: the *X2* one is the SC-88 ETHNIC Wadaiko Rim (same recording as Bill90\'s "51=Wadaiko Rim", fine detail 0.97) and the *Kids Next Door* one is the GS Mute High Conga of G0028 / G0070 (0.88-0.91). The rest have no copy.'),
 78: dict(status='earliest-copy', early=dict(date='1994-11', game='Newman Haas IndyCar featuring Nigel Mansell (SNES)', verdict='same recording (SpongeBob study)'), summary='SpongeBob Movie sample #14, a vibraphone. Earliest copy: *Newman Haas IndyCar* (SNES, 1994-11). It is not a Roland SOUND Canvas, JV or XV vibraphone (checked). The only credit on a copy is IK Multimedia SampleTank 2 XL "Vibes 2" (2003), which is younger than the 1994 copy, so SampleTank carried an older recording.'),
 79: dict(status='product', product='Roland SOUND Canvas SC-88 (1994)', preset='SC-88 Map 022 Accordion Fr', confidence='strong', early=dict(date='1998-08-27', game='The King of Fighters Kyo (PS1)', verdict='same recording (SpongeBob study)'),
    summary='SpongeBob Movie sample #8. The sheet credits *nintendogs* with "SC-88 Map 022 Accordion Fr", and its accordion is the same recording. Hi-fi copies in *King of Fighters Kyo* (PS1, 1998) and *Thousand Arms* confirm it; the SC-88 Pro\'s own accordion is a different recording.'),
 80: dict(status='product', product='Roland GS drum sets (SOUND Canvas SC-55, 1991, and later GS modules), BRUSH set', preset='Brush Tap (note 38)', confidence='strong',
    summary='Identical to Bill90\'s "C6 Brush Tap1" (BRUSH kit, note 38), and the same recording as ColomboGMGS2\'s "Brush Tab" and General MIDI 64\'s "G_BRUSHTAP" (BRUSH, note 38). The *Final Fantasy X* drum-kit rip holds it at keys 37–38, and the sheet credits FFX with SC-8820 drum sets. Earliest copy: *Quiz King of Fighters* (1995-02-25).'),
}
GAXSIB = {54: 'American Dragon: Jake Long DS prototype (2005), identical', 55: "Tony Hawk's Underground (GBA, 2003), identical",
          56: "Tony Hawk's Underground (GBA, 2003), identical", 73: 'Monster House (DS, 2006), identical', 74: 'Monster House (DS, 2006), identical'}
for g, t in GAXSIB.items(): CUR[g] = dict(status='gax-only', summary=f'Only copy: {t}. A game by another GAX studio, so it shares the bank rather than being a source.')

def short_list(sfm, reading, n=10):
    """the first n matches, plus any font sample the reading names in quotes that falls further down"""
    top = sfm[:n]; have = {m['sample'] for m in top}
    named = lambda m: os.path.splitext(m['font'].split('/')[-1])[0][:10] in reading   # the reading names this font too
    for m in sorted(sfm[n:], key=lambda m: not named(m)):
        if m['sample'] in set(re.findall(r'"([^"]+)"', reading)) - have: top.append(m); have.add(m['sample'])
    return top

rows = {}
for g in range(81):
    k = f'G{g:04d}'; c = C.get(k, {}); cps = c.get('copies', [])
    val = [x for x in cps if not dropped(x)]
    e = val[0] if val else None
    f = next((x for x in val if x['verdict'].startswith(FIRM)), None)
    cur = CUR.get(g) or dict(status='none', summary='No copy in any game rip or SoundFont.')
    sfm = [dict(font=font_name(m['font']), sample=m['sample'], verdict=m['verdict'], presets=m.get('presets', [])[:3]) for m in E.get(k, {}).get('matches', []) if not own(m['font'], m['sample'])]
    seen = {(m['font'], m['sample']) for m in sfm}
    sfm += [m for m in KIT.get(g, []) if (m['font'], m['sample']) not in seen]
    REF = ("Bill90's SoundFont", 'ColomboGMGS2 v11.6')   # the two GS reference fonts stay in the short list
    sfm.sort(key=lambda m: (not m['verdict'].startswith(FIRM), m['font'] not in REF))   # firm matches first, the reference fonts first among equals
    rows[k] = dict(label=CL[g]['label'], schioeler_games=len(CL[g]['games']), first_use=c.get('first_use'),
                   status=cur['status'], product=cur.get('product'), preset=cur.get('preset'), confidence=cur.get('confidence'),
                   reading=cur['summary'],
                   earliest_copy=dict(date=e['date'], game=game_of(e['archive']), verdict=e['verdict']) if e else cur.get('early'),
                   earliest_firm_copy=dict(date=f['date'], game=game_of(f['archive']), verdict=f['verdict']) if f else cur.get('early'),
                   copies=len(val), dropped_copies=[dict(date=x['date'], archive=x['archive'], reason=dropped(x)) for x in cps if dropped(x)],
                   soundfont_matches=short_list(sfm, cur['summary']))

# ---------- product check (v2) ----------
# trace_v2.py re-tests the 17 named products (version table per drum group, tests A-E) and writes product_check.json;
# its product and tier replace the first reading's, which stays under first_report
PC_PATH = os.path.join(OUT, 'product_check.json')
PC = json.load(open(PC_PATH)) if os.path.exists(PC_PATH) else {}
# the other 64 groups (trace_v2b.py, part 'others'): a product is named only where the check finds one
for k, pc in PC.items():
    r = rows[k]
    r['first_report'] = dict(status=r['status'], product=r['product'], confidence=r['confidence'])
    if pc.get('part') == 'others' and not pc['product']:
        r['product_check'] = pc['check']; r['product_check_tier'] = pc['confidence']
    else:
        if pc.get('part') == 'others': r['status'] = 'product'
        r['product'] = pc['product']; r['confidence'] = pc['confidence']; r['product_check'] = pc['check']; r['product_check_tier'] = pc['confidence']
    r['product_check_part'] = pc.get('part', 'named')
    if pc.get('subs'): r['product_check_subs'] = pc['subs']

# ---------- groups that hold more than one recording ----------
# every distinct member recording was compared with every other (deep comparator, started at octave stretches as well,
# because the high-passed alignment misses low, thumpy sounds); only identical / same-recording links join recordings
PAIRS = {}
for f in ('deep/subgroups.jsonl', 'deep/subgroups_recheck.jsonl'):
    if os.path.exists(f):
        for l in open(f):
            r = json.loads(l); PAIRS[(r['g'], frozenset((r['a'], r['b'])))] = r
MIXNOTE = {(6, '506c68'): 'GS Open High Conga (note 63), identical (Bill90\u2019s "D#4 Open High Conga", fine detail 0.961-0.967)',
           (6, '25e963'): 'a different drum, untraced (fine detail 0.41 against the GS Open High Conga)',
           (10, '35e24a'): 'GS Low Conga (note 64), identical (the group\u2019s trace)',
           (10, 'd7abaf'): 'a different low conga, untraced: closest GS kit sample is the Open Low Conga, fine detail 0.07-0.11',
           (22, 'cebe84'): 'Barbie\u2019s "ice1": no copy (Barbie study)',
           (43, 'a0bf5f'): 'SpongeBob Movie kick (#16): SC-88 Jazz Kick 1',
           (71, 'a7c0d7'): 'SpongeBob Movie banjo (#22): no copy',
           (71, 'ec383d'): 'GS Brush Slap (note 39), same recording as G0053 (fine detail 0.84-0.94)',
           (36, 'a13371'): 'SC-88 ETHNIC kit Wadaiko Rim (note 37; SC-88 Pro ASIA kit note 51): same recording as Bill90\u2019s "51=Wadaiko Rim", fine detail 0.97',
           (40, '8f8b6b'): 'a near-pure tone, untraced: a Doom.sf2 calliope ("MUS082_6") scored *same recording* at fine detail 0.83, but in a control check four plain '
                           'sine waves scored 0.81-0.85 and two unrelated samples of the same font (choir, bass) 0.93, so it is a look-alike; so is FM-PCM GM\u2019s '
                           '"Organ1" (0.81, with odd harmonics 20-39 dB stronger; it is also an FM render)',
           (36, 'a74ad2'): 'GS Mute High Conga (note 62), the recording of G0028 / G0070: same recording as Bill90\u2019s and ColomboGMGS2\u2019s, fine detail 0.88-0.91'}
MIX = {}
NEWT = collections.defaultdict(list)
for _x in json.load(open('sbm/info.json'))[1433:]:
    NEWT[_x['hash']].append(_x['i'])
for g in sorted({k[0] for k in PAIRS}):
    M = {}
    for game, name, h, n in CL[g]['members']: M.setdefault(h, dict(games=[], n=n))['games'].append(game)
    par = {h: h for h in M}
    def root(h):
        while par[h] != h: h = par[h]
        return h
    for (gg, pr), r in PAIRS.items():
        if gg == g and r['verdict'].startswith(('identical', 'same')):
            a, b = tuple(pr); par[root(b)] = root(a)
    sub = collections.defaultdict(list)
    for h in M: sub[root(h)].append(h)
    if len(sub) < 2: continue
    rep = max(M, key=lambda h: M[h]['n'])
    subs = []
    for hs in sorted(sub.values(), key=lambda v: -sum(len(M[h]['games']) for h in v)):
        note = next((MIXNOTE[(g, h[:6])] for h in hs if (g, h[:6]) in MIXNOTE), None)
        sfx = [m for h in hs for i in NEWT.get(h, []) for m in E.get(f'G{i}', {}).get('matches', [])
               if m['verdict'].startswith(('identical', 'same')) and not own(m['font'], m['sample'])]
        if sfx:
            seen_s = set(); lab = []
            for m in sfx:
                kk = (font_name(m['font']), m['sample'])
                if kk in seen_s: continue
                seen_s.add(kk); lab.append(f"{kk[0]} \u201c{kk[1]}\u201d ({m['verdict'].split(',')[0]})")
            extra = f"SoundFonts: {'; '.join(lab[:4])}" + (f" and {len(lab) - 4} more" if len(lab) > 4 else '')
            note = f"{note}. {extra}" if note else extra
        subs.append(dict(recordings=len(hs), uses=sum(len(M[h]['games']) for h in hs), longest_member=rep in hs,
                         games=sorted({x for h in hs for x in M[h]['games']}), trace=note))
    MIX[f'G{g:04d}'] = subs
for k, v in MIX.items():
    if k in rows: rows[k]['recordings'] = v
json.dump(dict(_note='Source products for the 81 most-shared sample groups of Martin Schiøler\'s GAX games. No audio, samples or SoundFonts are stored here; '
                     'SoundFont matches name the public font and its sample/preset labels only.', groups=rows),
          open(os.path.join(OUT, 'SOURCES.json'), 'w'), ensure_ascii=False, indent=1)
print('wrote', len(rows), 'groups;', collections.Counter(r['status'] for r in rows.values()))

# ---------- SOURCES.md ----------
ST = {'product': 'Product identified', 'family': 'Product family identified', 'earliest-copy': 'Older copies, no product',
      'gax-only': 'Only in other GAX games', 'synthetic': 'Synthetic', 'none': 'No copy found'}
def esc(s): return (s or '').replace('|', '/')
PINK = (' The same check on the 199 ProTracker and FastTracker 2 modules of Manfred Linzner (Pink) of Shin\u2019en, '
        'the studio behind the GAX engine, for the 45 untraced and 7 GAX-only groups found nothing either (33 deep checks, '
        'best fine detail 0.50).')
L = ['# Source products for the 81 shared sample groups', '',
     'This report reads the evidence gathered in [`COPIES.json`](COPIES.json) together with a SoundFont pass and earlier '
     'per-game studies, and names a source product wherever the evidence allows. Machine-readable version: '
     '[`SOURCES.json`](SOURCES.json). The repository holds no audio, samples or SoundFonts; SoundFont matches are cited by '
     'the public font\u2019s name and its own sample and preset labels.', '',
     '## How a product is named', '',
     '1. **Dated copies** in game rips ([`README.md`](README.md)) set how old a recording is. Two kinds of copy are dropped '
     'here: modules made by fans for console games (for example the "1988" *Super Mario Bros. 3* `.it`), and modules whose '
     'tracker format is younger than the date given to them.',
     '2. **SoundFonts** carry the sample and preset names their makers gave each sound. Every font sample that scored 0.70 '
     'or more against a group went through the same deep same-recording check as the game copies. Fonts checked: '
     "Bill90's SoundFont and ColomboGMGS2 (both built from GS sound sets), then freely distributed fonts from Hugging "
     'Face, musical-artifacts.com and the Internet Archive (game rips and free banks; dumps of commercial instruments and '
     'sample libraries were left out). Fonts ripped from Schiøler\u2019s own games (*Crash Bandicoot Fusion*, which is '
     '*Crash Purple*, and *Crash Nitro Kart*) hold his own samples, so they are not listed; nor are the *Madagascar* DS rip and the "MDGSC" '
     'samples taken from it into a DS GM font: that game (also by Vicarious Visions, 2005) holds his GBA *Madagascar* samples identically. Fonts built from FM synth renders count only through their PCM samples: a render is not a recording, so it cannot be a source. *fm_check.py* compares each sample with itself one cycle later; FM-PCM GM (whose info text says its waves were generated by a synth program) has 66 samples that repeat to within -35 dB, as only a render does, against -4 to -21 dB for its recorded harmonica, voices, strings and pianos, so its matches count only for recorded samples (this removed from G0017 its two soft electric pianos, which the font itself uses in a preset named "FM-EP 1"). A second pass compared every drum-kit sample of the two GS fonts with the drum '
     'groups at a wider pitch range, because the regular scan misses short, noisy hits (Wave 20, below, fell under its 0.70 gate). '
     'Font samples that scored only *probably same* with fine detail under 0.75 are look-alikes and are not listed, except the two '
     'that a control check singled out (G0045 and G0065, see their readings). A control check also removed one *same recording* '
     'match: G0040\u2019s second recording is a near-pure tone, and plain sine waves scored as high as the Doom.sf2 calliope it had matched '
     '(and higher than a later FM-PCM GM organ match, which is also an FM render and is left out).',
     '3. **Sheet credits**: where a game whose rip holds the same recording is credited in the VGM Sound Sources sheet with '
     'a fitting preset, that preset is named, and the credit has to agree with the SoundFont labels and with the dates.',
     '4. **Scene music**: ExoticA lists Martin Schiøler as the Amiga musician Julius (earlier Mad Freak), '
     'and Modland\u2019s Julius folder also holds *Jazz Jackrabbit Advance*, one of his GBA games. Its 53 ProTracker, '
     'FastTracker 2 and Impulse Tracker modules (1990\u20132001) were scanned for all 81 groups at gate 0.60 and the hits '
     'deep-checked (114 checks): none holds any of the groups (best fine detail 0.54). His GAX samples did not come from his '
     'own earlier tracker music.' + PINK,
     '5. **Confidence**: *strong* means identical or same-recording copies under the product\u2019s own preset name in '
     'several independent fonts or credits; *probable* means one firm line of evidence, or several *probably same* '
     'matches; *weak* means one font, or copies that disagree with each other.' + (
     ' The 17 named products were then tested again ([`PRODUCT_CHECK.md`](PRODUCT_CHECK.md))' + (
     ', and the other 64 groups searched the same way ([`PRODUCT_CHECK_OTHERS.md`](PRODUCT_CHECK_OTHERS.md))'
     if os.path.exists(os.path.join(OUT, 'PRODUCT_CHECK_OTHERS.md')) else '') + ': a version table per drum group '
     '(every kit sample that the two GS fonts label by module, at the group\u2019s note), and five stated tests (identity in two '
     'independent fonts, a module label, earlier modules ruled out, dates, credits). Their product and confidence in the table '
     'come from that check; *confirmed* means all tests pass with no caution.' if PC else ''), '',
     '## Results', '',
     '| group | label | his games | first use | status | source product | preset / kit note | confidence | earliest firm copy (identical or same recording) |',
     '|---|---|---|---|---|---|---|---|---|']
order = {'product': 0, 'family': 1, 'earliest-copy': 2, 'gax-only': 3, 'synthetic': 4, 'none': 5}
for k, r in sorted(rows.items(), key=lambda kv: (order[kv[1]['status']], kv[0])):
    e = r['earliest_firm_copy']
    ec = f"*{esc(e['game'])}* ({e['date']})" if e else '—'
    L.append(f"| {k} | {r['label']} | {r['schioeler_games']} | {r['first_use']} | {ST[r['status']]} | {esc(r['product']) or '—'} | "
             f"{esc(r['preset']) or '—'} | {r['confidence'] or '—'} | {ec} |")
L += ['', '## Credits on Schiøler\u2019s own games', '',
      'The VGM Sound Sources sheet credits two of his GBA games directly: *Crash Bandicoot Purple: Ripto\u2019s Rampage* and '
      '*Spyro Orange: The Cortex Conspiracy* (2004), both with the Roland SOUND Canvas SC-8850, "SC-88 Map -> Drum Set" '
      '001 STANDARD 1 and 049 ORCHESTRA. Of the 81 groups, those two games use exactly six, all percussion. Five are GS kit '
      'recordings: bongo3 (G0006, Open High Conga, identical), Side Stick (G0012), tabla3 (G0034, Tabla Na), '
      'bongo2 (G0050, Mute Low Conga) and bongo4 (G0070, Mute High Conga). The sixth, their bongo1 (G0010), is not the GS Low Conga '
      'that the rest of that group is: it is a different low-conga recording that neither GS font holds. The recordings are older than the SC-8850 (copies '
      'from 1994), so the module that carried them into his games and the product that first had them are not the same; '
      'the table names the first. The sheet\u2019s other matches by name are the home-console versions of *Crash Nitro Kart* '
      'and *Kill Switch*; their credits (E-MU Proteus/1, PrimeSounds) did not match the GBA samples where checked '
      '(marimba1, snaredrum7).']
L += ['', '## Groups that hold more than one recording', '',
      'The 81 groups come from a first clustering of the 1,433 recordings. Every distinct recording inside each group was '
      'later compared with every other one; only *identical* and *same recording* links join them here. Eleven groups were '
      'flagged. G0003 (Sine Wave) is sixteen plain sine waves of different lengths, which is expected for a synthetic tone. '
      'A second pass that also starts the comparison at octave steps (the first one high-passed the sound and missed low '
      'thumps) showed that the kick (G0043) and bongo2 (G0050) are single recordings after all. The eight below hold more '
      'than one. In G0066 and G0068 some parts are linked only by *probably same* verdicts, so they may be edits of one take. Each group\u2019s fast scan used its longest member, so a trace from the scan covers only the '
      'sub-group marked *longest*.', '']
for k, subs in MIX.items():
    L.append(f"### {k} {rows[k]['label']}"); L.append('')
    L.append('| recordings | uses | games | longest member | what it is |'); L.append('|---|---|---|---|---|')
    for x in subs:
        L.append(f"| {x['recordings']} | {x['uses']} | {esc('; '.join(x['games']))} | {'yes' if x['longest_member'] else ''} | {esc(x['trace']) or 'untraced'} |")
    L.append('')
L += ['', '## Reading per group', '']
for k, r in sorted(rows.items(), key=lambda kv: (order[kv[1]['status']], kv[0])):
    if r['status'] == 'none' and not r['soundfont_matches'] and r['reading'].startswith('No copy in any'): continue
    L.append(f"### {k} {r['label']}")
    L.append(''); L.append(r['reading'])
    if r.get('product_check'):
        fr = r['first_report']; doc = 'PRODUCT_CHECK.md' if r['product_check_part'] == 'named' else 'PRODUCT_CHECK_OTHERS.md'
        L.append(''); L.append(f"Product check (v2): **{r['product_check_tier']}**" + (f", {r['product']}" if r['product'] else '')
                               + f". {r['product_check'][0].upper() + r['product_check'][1:]}."
                               + (f" (First report: {fr['confidence']}.)" if fr['confidence'] and fr['confidence'] != r['confidence'] else '')
                               + ''.join(f" Recording {t}: **{x['confidence']}**" + (f", {x['product']}" if x['product'] else '') + f"; {x['check']}."
                                         for t, x in (r.get('product_check_subs') or {}).items())
                               + f' Details in [`{doc}`]({doc}).')
    if r['soundfont_matches']:
        L.append(''); L.append('SoundFont matches of the group\u2019s longest member:' if k in MIX else 'SoundFont matches:')
        cited = set(re.findall(r'"([^"]+)"', r['reading']))
        for i, m in enumerate(r['soundfont_matches']):
            if i >= 6 and m['sample'] not in cited: continue   # six, plus any sample the reading names
            pr = '; '.join(m['presets'][:2])
            L.append(f"- {m['font']}: \u201c{m['sample']}\u201d, {m['verdict']}" + (f" (used in {pr})" if pr else ''))
    L.append('')
L += ['## Groups with no copy', '',
      ', '.join(f"{k} {r['label']}" for k, r in rows.items() if r['status'] == 'none') + '.', '',
      'No game rip, SoundFont or GS drum-kit sample holds these. Most are synth basses, pads, short single-cycle '
      '"Wave N" loops and effects that were probably made for these games or their GAX bank.', '',
      '## What changed against earlier studies', '',
      '- **SpongeBob Movie snare (#17)**: the SpongeBob study named Roland SC-88 STANDARD 1 snare (note 38) from a '
      'kit-level credit. Direct comparison with GS fonts shows it is the **GS Brush Slap** (BRUSH set, note 39): identical '
      "to Bill90\u2019s \u201cD6 Brush Slap1\u201d and different from every STANDARD snare. The same holds for the other "
      'SpongeBob snare (N0038) and both Frogger samples in G0053.',
      '- **Side Stick (G0012)**: the earliest copy is *Yuujin no Furi Furi Girls* (SNES, 1994-07-01), not *Super Mario Bros. 3* '
      '(1988); that entry was a fan-made `.it` module.',
      '- **Wave 7 (G0049)**: the 1992 *Monkey Island 2* `.xm` is a later fan module; the earliest dated copy is *DragonGun* (1992).',
      '- **Flute (G0048)** is the SpongeBob Movie flute (SBM #18, Roland SC-88 Map "074 000 Flute"); the clustering kept the two apart because the SBM version is a separate edit.',
      '- **marimba1 (G0009)** is the SpongeBob Movie marimba (SBM #20), untraced in both studies.',
      '- **Groups with more than one recording** (section above): the first version traced each group\u2019s longest member. '
      'For bongo3 (G0006) that member is the odd one out; the recording in 13 of the group\u2019s games, including *Crash Bandicoot Purple*, '
      'is identical to the GS Open High Conga, so the product stands and is now firm. bongo1 (G0010) in *Crash Bandicoot Purple* and '
      '*Spyro Orange* is a different low conga from the GS one. Clean Guitar (G0071) is three sounds; its longest member is the GS Brush Slap.',
      '- **synthbass1 (G0015) and Choir Organ (G0019)** were left out of the first fast scan and SoundFont passes by a duplicate rule '
      'carried over from the SpongeBob study, where those two numbers were duplicate SBM samples. They are now in the SoundFont scans and '
      'in a scan of the credited-game bank; the full 14,181-archive game-rip scan has not been rerun for them. G0019\u2019s reading comes '
      'from the SpongeBob study, which did scan it (SBM #7).',
      '- **Weak kit matches dropped**: drum-kit samples that scored only *probably same* with fine detail under 0.75 (for example a Hand '
      'Clap and an 808 snare against the Kick Drum) are look-alikes and are no longer listed. The same rule now applies to all '
      'SoundFont matches; the two weak font matches that readings rest on were checked against every sample of that instrument '
      'family in the two GS fonts. The French Horn (G0065) match is specific. The Glockenspiel (G0045) match is only just ahead of a celesta, '
      'so it is now *weak*, not *probable*.',
      '- **Fonts ripped from Schiøler\u2019s own games** (*Crash Bandicoot Fusion*, *Crash Nitro Kart*) are not listed as matches, nor is the *Madagascar* DS rip, which holds the GBA game\u2019s samples.', '']
open(os.path.join(OUT, 'SOURCES.md'), 'w').write('\n'.join(L) + '\n')
print('wrote SOURCES.md', len(L), 'lines')
