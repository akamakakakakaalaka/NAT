"""Product check v2 for the groups that the first trace named a source product for.

Five tests per group, each from data already gathered (no audio is read here):
  A  identity   - at least two independent font samples hold the recording (same recording or identical); copies of one
                  font sample in other fonts count once (family = the sample's name; generic rip names = the font)
  B  label      - an independent source names the module version for this recording: a font that plays it in a kit
                  labelled with the version at the group's key, or tags the sample itself (a sample tag overrides its
                  kit's label); for pitched groups also a sheet credit for the same instrument at two or more
                  independent games that hold the recording
  C  first      - earlier modules of the line are ruled out: they lack the drum set (sheet's drum set lists), or a kit
                  labelled with that earlier version plays a different recording at the key, or an earlier sound was
                  checked and is a different recording
  D  dates      - the module's release (sheet) is not later than the first firm game copy; "probably same" copies older
                  than the module are listed as a caution
  E  credits    - sheet credits for the same kind of instrument (drum sets for drums, the instrument for pitched sounds)
                  among the games that hold the recording, by independent developer units, against the base rate
Tier: confirmed = A, B, C and D with no caution; strong = A, B (or a "(GS)"-era kit label) and D; probable = the product
rests on credits or names, or holders are only "probably same"; weak = a control-checked look-alike only.
usage: python3 trace_v2.py <out.json> <out.md>"""
import json, glob, re, os, sys, collections
from scipy.stats import binom
import attrib

SOURCES = json.load(open(os.environ.get('SOURCES_JSON', '/home/user/NAT/srcid/schioeler/SOURCES.json')))['groups']
# once build_sources.py has taken in this check, the first report's product and confidence sit under 'first_report'
SOURCES = {g: {**S, **(S.get('first_report') or {})} for g, S in SOURCES.items()}
COPIES = json.load(open(os.environ.get('COPIES_JSON', '/home/user/NAT/srcid/schioeler/COPIES.json')))
SFE = json.load(open('sf_evidence.json'))

# module versions and release dates as the VGM Sound Sources sheet gives them
VERS = [('SC-55', '1991', r'sc-?55(?!\d)'), ('JV line (JV-80)', '1991', r'(^|[^a-z])jv(?![a-z])|jvcong'),
        ('SC-88', '1994', r'sc-?88(?!\s?pro|p|\d)|\(88\)|\[88\]'), ('SC-88 Pro', '1996', r'sc-?88\s?pro|\(88pro\)|88pro|sc88p'),
        ('SC-8820/8850', '1999', r'88[25]0')]
AMBIG = ('MT-32 set', r'mt-?32|cm-?64|cm-?32l')   # the SC-55 has an MT-32 set of its own (sheet: "MT-32 Set"), so no version
ERA = ('GS kit (SC-55 era)', '1991', r'\(gs\)')
# drum sets per module (sheet, "Drum Set" rows): the SC-55 has STANDARD ROOM POWER ELECTRONIC TR-808 JAZZ BRUSH ORCHESTRA
# SFX CM-64/32L; the SC-88 adds STANDARD 2, DANCE, ETHNIC, KICK&SNARE, RHYTHM FX
KITFIRST = {'std': 'SC-55', 'jazz': 'SC-55', 'brush': 'SC-55', 'ethnic': 'SC-88'}
DATE = {v: d for v, d, _ in VERS}

DRUMSET = r'STANDARD|ROOM|POWER|ELECTRONIC|ORCHESTRA|JAZZ|BRUSH|Drum ?Set|Rhythm|KIT|Kit'
GR = {
    'G0004': dict(t=4, inst='harp', cr=r'(?i)harp'),
    'G0006': dict(t=1433, ct=None, key=[63], kit='std', cr=r'(?i)conga|cga|' + DRUMSET),
    'G0010': dict(t=10, key=[64], kit='std', cr=r'(?i)conga|cga|ethnic|' + DRUMSET),
    'G0012': dict(t=12, key=[37], kit='std', cr=r'(?i)side ?stick|rim|' + DRUMSET),
    'G0028': dict(t=28, key=[62], kit='std', cr=r'(?i)conga|cga|' + DRUMSET),
    'G0034': dict(t=34, key=[58], kit='ethnic', cr=r'(?i)tabla|ETHNIC|' + DRUMSET),
    'G0043': dict(t=1437, ct=43, key=[36], kit='jazz', cr=r'(?i)kick|bd\b|JAZZ|' + DRUMSET),
    'G0045': dict(t=45, inst='vibraphone', cr=r'(?i)vib|glock|celest|mallet'),
    'G0048': dict(t=48, inst='flute', cr=r'(?i)flute'),
    'G0049': dict(t=49, inst='xylophone', cr=r'(?i)xylo|marimba|mallet'),
    'G0050': dict(t=50, key=[75], kit='ethnic', cr=r'(?i)conga|cga|ETHNIC|' + DRUMSET),
    'G0053': dict(t=53, key=[39], kit='brush', cr=r'(?i)brush|JAZZ|' + DRUMSET),
    'G0057': dict(t=57, key=[42, 57], kit='ethnic', kitrx=r'ethnic|asia', cr=r'(?i)kotsu|tsuzumi|ETHNIC|ASIA|' + DRUMSET),
    'G0065': dict(t=65, inst='french horn', cr=r'(?i)horn'),
    'G0070': dict(t=70, key=[62], kit='std', cr=r'(?i)conga|cga|' + DRUMSET),
    'G0079': dict(t=79, ct=None, inst='accordion', cr=r'(?i)accord'),
    'G0080': dict(t=80, key=[38], kit='brush', cr=r'(?i)brush|JAZZ|' + DRUMSET),
}
# copies of a split-off recording that the game-copy scan did not cover (G0006's main recording): the credited-game
# bank scan found it in The King of Fighters '97 (Neo Geo, 1997; deep/bank_newtargets.jsonl, fine detail 0.93)
SUBCOPIES = {1433: [dict(date='1997', game="The King of Fighters '97 (Neo Geo)", verdict='same recording, with differences')]}
# earlier sounds already checked and found to be other recordings (C), from the SpongeBob Movie study and the controls
CHECKED = {'G0048': 'the SC-55 and SC-88 Pro flutes are different recordings (SpongeBob Movie study)'}
LEADS = {
    'G0004': 'the JV-80 (1991) has a "017 Harp 1" wave; whether it is this recording is not known',
    'G0006': 'the rkhive "Jv_drums" font ("CONGA_HI") and a Fanon Park font ("JVCongHiORev2") hold it too: the JV-80 (1991, wave "110 Conga Hi") may share it',
    'G0010': 'the JV-80 (1991) has a "111 Conga Lo" wave; the rkhive "Jv_drums" CONGA_LO scored fine detail 0.91 but "different recording"',
    'G0012': 'the D-70 (1990) has a "SIDE STICK" tone; not checked',
    'G0028': 'ColomboGMGS2\'s "Standard MT-32" kit holds it as "Conga High Muted"; the SC-55 has an MT-32 set of its own, so this does not date it',
    'G0034': 'the SR-JV80-01 Pop card (1992-02) has five "Tabla" waves; not checked',
    'G0053': 'the SR-JV80-01 Pop card (1992-02) has a "Brush Slap" wave; not checked',
}
# near-pure tones match any pitched sound with a similar spectrum (the G0040 look-alike problem): not identity evidence
LOOKALIKE = re.compile(r'(?i)^\s*(sine|sin wave|square|saw(tooth)?|triangle)\b')
NOTES = {
    'G0004': 'other credits at games holding it name the SC-55, SC-88 Pro and SC-8850 "047 Harp" (Metal Max 2 Kai, Paper Mario, '
             'Fullmetal Alchemist Dual Sympathy) and InVision Lightware "CONCERT HARP" (only at copies with fine detail 0.37 and 0.44); '
             'ColomboGMGS2\'s "Roland Cel Harp C#6" also matches (same recording, 0.92) but carries no module label',
    'G0010': 'Bill90 plays its "D#4 Open High Conga" at several conga notes of its (GS) kits, so its rows may be font substitution, not the module\'s own sample',
    'G0050': 'Bill90 plays its "D#4 Open High Conga" at several conga notes of its (GS) kits, so its rows may be font substitution, not the module\'s own sample',
    'G0057': 'Sound On Sound reviewed the SC-88 in September 1994; the first firm copy (Samurai Shodown II) is from 1994-10-28',
    'G0048': 'Bill90\'s "Sine.c7" also scored as the same recording but is a pure-tone look-alike and is not counted',
}
# direct credits found by the earlier studies (a game that holds the recording, credited with the instrument)
CARRIED = {'G0004': (2, 'Barbie study: identical copies in Sonic Advance and Vagrant Story, both credited with SR-JV80-02 "186 Harp 1"'),
           'G0048': (1, 'SpongeBob Movie study: Summon Night X (DS) holds it identical and is credited with "SC-88 Map 000 074 Flute"'),
           'G0079': (1, 'SpongeBob Movie study: nintendogs holds the same recording and is credited with "SC-88 Map 022 Accordion Fr"'),
           'G0043': (1, 'SpongeBob Movie study: Ganbaru Watashi no Kakei Diary (DS) holds it identical; its drums are credited to the SC-88 map drum sets')}
OWN = ('/[GBA] Crash Bandicoot Fusion/', '/[GBA] Crash Nitro Kart/', '/Madagascar ds sf2 and midi/')   # his own samples
own = lambda f, smp: any(x in f for x in OWN) or smp.startswith('MDGSC')
# kits of the group's own type (a TR-808 or SFX kit has other sounds at these keys by design)
KITRX = {'std': r'standard|room|power|electr|jazz|brush|orchestra', 'jazz': r'jazz|brush', 'brush': r'brush', 'ethnic': r'ethnic'}
POSV = ('identical', 'same')
# copies of one font sample keep its exact name; independent samplings of a Roland sound differ in spelling
norm = lambda s: re.sub(r'\s*\((l|r)\)$|\s+[lr]$', '', s.lower().strip())
GENERIC = re.compile(r'^(sample|instr|smp|instrument|\d+$|[a-z]?\d+$)', re.I)


def verdict_ok(v, detail):
    w = v.split()[0]
    # the comparator falls back to the waveform when the aperiodic part is buried in the 8-bit floor and tags the
    # verdict; a plain sine at the target's pitch then scores "same recording" too (v2s/sine_control.json), so such a
    # verdict counts as "probably same" at most
    if w in POSV and 'pure-tone evidence only' in v: w = 'probably'
    return 'firm' if w in POSV else ('probable' if w == 'probably' and (detail is None or detail >= 0.75) else None)


def parse_use(u):
    m = re.match(r'(\d+):(\d+) (.*?) / (.*) (\d+)-(\d+)$', u)
    return (int(m.group(1)), m.group(3), m.group(4), int(m.group(5)), int(m.group(6))) if m else None


def tag(s):
    s = s.lower(); out = [v for v, d, rx in VERS if re.search(rx, s)]
    return out[:1]


def claims(sample, uses, font, keys, drum):
    """version claims of one holder: (version, where)"""
    t = tag(sample)
    if t: return [(t[0], 'sample name')]
    out = []
    for u in uses:
        p = parse_use(u)
        if not p: continue
        bank, preset, inst, lo, hi = p
        if drum and not (bank >= 120 and hi - lo <= 3 and any(lo <= k <= hi for k in keys)): continue
        tt = tag(preset)
        if tt: out.append((tt[0], f'kit "{preset}"' if drum else f'preset "{preset}"'))
        elif drum and re.search(ERA[2], preset.lower()): out.append((ERA[0], f'kit "{preset}"'))
        elif re.search(AMBIG[1], preset.lower()): out.append((AMBIG[0], f'kit "{preset}"'))
    ft = tag(os.path.basename(font))
    if ft: out.append((ft[0], 'font name'))
    return sorted(set(out))


def version_rows():
    best = {}
    for f in glob.glob('deep/version_*.jsonl') + glob.glob('deep/vrefine_*.jsonl') + glob.glob('deep/vdec_*.jsonl') + glob.glob('deep/mel_*.jsonl'):
        for l in open(f):
            r = json.loads(l); k = (r['target'], r['font'], r['cand'])
            if k not in best or r['detail'] > best[k]['detail']: best[k] = r
    return best


VR = version_rows()


def holders(t, keys, drum):
    H = {}
    for m in SFE.get(f'G{t:04d}', {}).get('matches', []):
        s = verdict_ok(m['verdict'], None)
        if s and not own(m['font'], m['sample']) and (drum or not LOOKALIKE.search(m['sample'])): H[(os.path.basename(m['font']), m['sample'])] = dict(font=m['font'], sample=m['sample'], verdict=m['verdict'], strength=s, uses=m['presets'])
    for (tt, font, cand), r in VR.items():
        if tt != t: continue
        s = verdict_ok(r['verdict'], r['detail'])
        if own(font, cand) or (not drum and LOOKALIKE.search(cand)): continue
        if s and ((font, cand) not in H or H[(font, cand)]['strength'] != 'firm'):
            H[(font, cand)] = dict(font=font, sample=cand, verdict=r['verdict'], strength=s, uses=r['uses'], detail=r['detail'])
        elif s and (font, cand) in H:
            H[(font, cand)]['uses'] = sorted(set(H[(font, cand)]['uses']) | set(r['uses'])); H[(font, cand)]['detail'] = r['detail']
    for h in H.values():
        h['family'] = h['font'] if GENERIC.search(h['sample'].strip()) else norm(h['sample'])
        h['claims'] = claims(h['sample'], h['uses'], h['font'], keys or [], bool(keys))
    return list(H.values())


def kit_table(t, keys, kit):
    """every version-labelled kit of the group's type that plays something at the key: does any of its samples there
    hold the recording? (best of the three version passes)"""
    K = collections.defaultdict(list)
    for (tt, font, cand), r in VR.items():
        if tt != t: continue
        for u in r['uses']:
            p = parse_use(u)
            if not p or p[0] < 120 or p[4] - p[3] > 3 or not re.search(KITRX.get(kit, kit), p[1], re.I): continue
            for k in keys:
                if p[3] <= k <= p[4]:
                    v = tag(p[1]) or ([ERA[0]] if re.search(ERA[2], p[1].lower()) else [])
                    if v: K[(font.split('.')[0], p[1], v[0], k)].append((r['verdict'], r['detail'], cand))
    out = []
    for (font, kit_, v, k), rows in sorted(K.items()):
        rows = sorted(set(rows), key=lambda x: -x[1]); best = rows[0]
        out.append(dict(font=font, kit=kit_, version=v, key=k, holds=verdict_ok(best[0], best[1]) == 'firm',
                        sample=best[2], verdict=best[0].split(' (')[0], detail=best[1]))
    return out


def credit_test(t, rx):
    if t is None: return None, []
    H = attrib.holders(t); hs = [g for g in H if g in attrib.GC]
    unit = {}
    for g in hs:
        d = attrib.dev(H[g][0][2], g); f = attrib.FAM(g)
        u = next((u for u in set(unit.values()) if d in u[0] or f in u[1]), None) or (frozenset([d]), frozenset([f]))
        unit[g] = u
    units = set(unit.values()); n = len(units)
    fit = lambda c: re.search(rx, c.split(' · ', 2)[-1]) is not None
    prod = lambda c: ' · '.join(c.split(' · ')[:2])
    baseP = collections.Counter(p for g in attrib.GC for p in {prod(c) for c in attrib.GC[g] if fit(c)})
    cnt = collections.Counter(p for u in units for p in {prod(c) for g in hs if unit[g] == u for c in attrib.GC[g] if fit(c)})
    out = []
    for p, k in cnt.items():
        if k < 2: continue
        progs = sorted({c.split(' · ', 2)[-1] for g in hs for c in attrib.GC[g] if fit(c) and prod(c) == p})[:4]
        out.append(dict(product=p, k=k, n=n, base=baseP[p], p=float(binom.sf(k - 1, n, baseP[p] / attrib.NG)), programs=progs))
    out.sort(key=lambda x: x['p']); return n, out[:5]


def ydate(d): return (d or '9999')[:4]


def run():
    res = {}
    for g, spec in GR.items():
        S = SOURCES[g]; t = spec['t']; keys = spec.get('key'); drum = bool(keys)
        H = holders(t, keys, drum)
        firm = [h for h in H if h['strength'] == 'firm']
        fams = sorted({h['family'] for h in firm})
        explicit = collections.defaultdict(set); era = set(); ambig = set(); where = collections.defaultdict(list)
        for h in firm:
            for v, w in h['claims']:
                if v == ERA[0]: era.add(h['family'])
                elif v == AMBIG[0]: ambig.add(h['family'])
                else: explicit[v].add(h['family'])
                where[v].append(f'{os.path.basename(h["font"])}: "{h["sample"]}" ({w})')
        # D: dates
        ct = spec.get('ct', t)
        if t in SUBCOPIES: cps = SUBCOPIES[t]; first_firm = cps[0]
        else:
            drop = {d['archive'] for d in S.get('dropped_copies') or []}
            cps = [c for c in COPIES[g]['copies'] if c['archive'] not in drop] if g in COPIES else []
            first_firm = S.get('earliest_firm_copy')
        # product: the earliest version that a font labels; a "(GS)" kit label alone points to the SC-55 era
        prod = None; basis = None
        if explicit:
            y = min(DATE[v] for v in explicit); prod = sorted((v for v in explicit if DATE[v] == y), key=lambda v: (v != 'SC-55', v)); basis = 'label'
        era_first = bool(era) and drum and KITFIRST.get(spec.get('kit')) == 'SC-55' and (not prod or DATE[prod[0]] > '1991')
        n, cred = credit_test(ct if ct != 1433 else None, spec['cr'])
        sig = [c for c in (cred or []) if c['p'] < 0.01]
        carried = CARRIED.get(g)
        if not prod and not era_first:
            prod = [S['product']]; basis = 'carried'
        pdate = '1991' if era_first else (DATE.get(prod[0]) if prod[0] in DATE else None)
        if not pdate:
            pdate = '1992-11' if 'SR-JV80-02' in (S['product'] or '') else (re.search(r'\((\d{4})\)', S['product'] or '') or [None, None])[1]
        # credits that name the same product (instrument-matched, two or more independent units, p < 0.01)
        key = re.sub(r'^Roland ', '', S['product'] or '').split(' (')[0]
        Bcred = [c for c in sig if key and key.split(',')[0] in c['product']] or ([carried[1]] if carried and carried[0] >= 2 else [])
        # D: dates
        D = first_firm is None or ydate(pdate) <= ydate(first_firm.get('date'))
        early = [c for c in cps if pdate and ydate(c['date']) < ydate(pdate) and c['verdict'].startswith(('probably', 'same', 'identical'))]
        if any(not c['verdict'].startswith('probably') for c in early): D = False
        # C: earlier modules of the line ruled out
        Cwhy = []
        first_mod = 'SC-55' if era_first else prod[0]
        if first_mod == 'SC-55':
            Cwhy.append('the SC-55 (1991) is the first GS module' + (f', and its drum sets include {KITNAME[spec["kit"]]}' if era_first and spec.get('kit') in ('jazz', 'brush') else ''))
        elif first_mod == 'JV line (JV-80)': Cwhy.append('the JV-80 (1991) is the first JV module')
        elif first_mod == 'SC-88' and spec.get('kit') == 'ethnic': Cwhy.append('the SC-55 has no ETHNIC drum set (sheet drum set list)')
        if g in CHECKED: Cwhy.append(CHECKED[g])
        C = bool(Cwhy)
        # version table and conflicts: a kit of the group's type with the product's label (for the SC-55, also a "(GS)"
        # kit) none of whose samples at the key holds the recording
        KT = kit_table(t, keys, spec.get('kitrx', spec['kit'])) if keys else []
        mine = {first_mod} | ({ERA[0]} if first_mod == 'SC-55' else set())
        byfv = collections.defaultdict(list)
        for k in KT: byfv[(k['font'], k['version'])].append(k)
        conflict = [f'{fv[0]} "{ks[0]["kit"]}" note {ks[0]["key"]}: "{ks[0]["sample"]}" (fine detail {ks[0]["detail"]:.2f})'
                    for fv, ks in byfv.items() if fv[1] in mine and not any(k['holds'] for k in ks)
                    and all(k['verdict'].startswith('different') for k in ks)]
        if first_mod == 'SC-88 Pro' and keys:
            ex = [k for k in KT if k['version'] == 'SC-88' and not k['holds']]
            if ex and spec.get('kit') == 'ethnic':
                Cwhy = [f'the SC-88\'s ETHNIC set plays another sound at note {ex[0]["key"]} ({ex[0]["font"]} "{ex[0]["sample"]}", fine detail {ex[0]["detail"]:.2f})',
                        'the SC-55 has no ETHNIC drum set (sheet drum set list)']; C = True
        support = len(explicit.get(first_mod, set())) + (len(era) if first_mod == 'SC-55' else 0)
        later = [v for v in explicit if DATE[v] > ydate(pdate)]
        later_ruled = bool(later) and first_firm is not None and all(ydate(first_firm.get('date')) < DATE[v] for v in later)
        tie = sorted(v for v in explicit if v != first_mod and DATE.get(v) == ydate(pdate))
        # pitched groups: if three or more differently named font samples match only part of the sound, the comparator
        # cannot tell recordings of this instrument apart, and font identity does not count
        part = sorted({norm(r['cand']) for (tt, f, c), r in VR.items() if tt == t and not drum and r['cover'] < 0.8
                       and verdict_ok(r['verdict'], r['detail'])})
        nonspec = len(part) >= 3
        A = len(fams) >= 2 and not nonspec
        Blabel = first_mod in explicit
        B = Blabel or bool(Bcred)
        if g in ('G0045', 'G0065'): tier = 'weak'
        elif A and Blabel and C and D and not early and not tie and not conflict and (support >= 2 or later_ruled): tier = 'confirmed'
        elif A and (B or era_first) and D: tier = 'strong'
        elif (firm or H or carried) and D: tier = 'probable'
        else: tier = 'weak'
        res[g] = dict(label=S['label'], target=t, v1=dict(product=S['product'], preset=S['preset'], confidence=S['confidence'],
                      earliest_firm_copy=first_firm),
                      families=fams, holders_firm=len(firm), holders_probable=len(H) - len(firm),
                      explicit={v: sorted(f) for v, f in explicit.items()}, era=sorted(era), ambiguous=sorted(ambig),
                      where={v: w[:6] for v, w in where.items()}, product=prod, basis=basis, era_first=era_first, product_date=pdate,
                      A=A, B=B, B_label=Blabel, B_credit=Bcred, C=C, C_why=Cwhy, D=D, conflict=conflict[:4], support=support, kit_table=KT, nonspecific=part if nonspec else [],
                      later_versions_postdate_first_copy=later_ruled, carried=carried, early_copies=[(c['date'], c['verdict'][:32]) for c in early][:6],
                      E=dict(n=n, top=cred), tie=sorted(tie), lead=LEADS.get(g), note=NOTES.get(g), tier=tier)
    return res


KITNAME = {'std': 'standard', 'jazz': 'JAZZ', 'brush': 'BRUSH', 'ethnic': 'ETHNIC'}
VNAME = {'SC-55': 'Roland SOUND Canvas SC-55 (1991)', 'SC-88': 'Roland SOUND Canvas SC-88 (1994)',
         'SC-88 Pro': 'Roland SOUND Canvas SC-88 Pro (1996)', 'JV line (JV-80)': 'Roland JV-80 (1991)'}
TIERS = ['confirmed', 'strong', 'probable', 'weak']


def product_text(g, r):
    kit = GR[g].get('kit'); first = (r['product'] or [None])[0]
    if r['era_first']:
        t = f'Roland GS {KITNAME[kit]} drum set, first on the SOUND Canvas SC-55 (1991) by kit label'
        ver = sorted(r['explicit'], key=lambda v: DATE[v])
        return t + (f'; this recording verified on the {ver[0]} ({DATE[ver[0]]})' if ver else '')
    if first in VNAME:
        t = VNAME[first] + (f', GS {KITNAME[kit]} drum set' if kit else '') + (' (and later GS modules)' if first == 'SC-55' else '')
        if r['tie']: t += '; the same recording is in two fonts of Roland JV drum waves (JV-80, 1991)'
        return t
    return (first or '').replace('(1993)', '(1992-11)')


def ex(xs, n=3): return '; '.join(xs[:n]) + (f' and {len(xs) - n} more' if len(xs) > n else '')


def kit_lines(KT):
    by = collections.OrderedDict()
    for k in KT: by.setdefault((k['font'], k['version'], k['holds'], k['sample'], k['verdict'], k['detail']), []).append(f"{k['kit']}@{k['key']}")
    out = []
    for (font, v, holds, smp, verd, det), kits in by.items():
        out.append(f'{font}, {v}: {", ".join(kits[:4])}{" …" if len(kits) > 4 else ""} play "{smp}" — {verd}, fine detail {det:.2f}' + ('' if holds else (' (probable only)' if verd.startswith('probably') else ' (does not hold it)')))
    return out


def summary(g, r):
    bits = []
    if r['nonspecific']: bits.append(f'font matches are not specific ({len(r["nonspecific"])} different {GR[g].get("inst", "")} samples match part of it)')
    elif r['A']: bits.append(f'{len(r["families"])} independent font samples hold it')
    else: bits.append('fewer than two independent font samples hold it' if r['families'] else 'no font sample holds it')
    if r['B_label']: bits.append('labelled ' + (r['product'] or [''])[0] + ' at the key' if GR[g].get('key') else 'labelled ' + (r['product'] or [''])[0])
    elif r['era_first']: bits.append('only "(GS)" kit labels date it to the SC-55 era')
    elif r['B_credit']: bits.append('credited at two independent games that hold it')
    if r['C']: bits.append(r['C_why'][0])
    if r['conflict']: bits.append('a kit with the same label plays another sound there')
    if r['early_copies']: bits.append(f'"probably same" copies from {r["early_copies"][0][0]} predate it')
    if r['tie']: bits.append('the JV-80 (1991) is as old')
    return '; '.join(bits)


def write_md(R, path):
    L = ['# Product check (v2)', '',
         'The first trace named a source product for 17 of the 81 groups. This check tests each of those again, with a',
         'version table per drum group and five tests, so that each product is the *first* module that had the recording',
         'and each confidence rests on stated criteria. Data: the same-recording comparisons with Bill90\'s SoundFont and',
         'ColomboGMGS2 (both built from GS sound sets), the freely distributed SoundFonts already scanned, the game copies,',
         'and the VGM Sound Sources sheet (release dates, drum set lists, game credits). No audio is stored here.', '',
         '## Method', '',
         '- **Version table.** For each drum group, every sample that a kit of the two GS fonts plays at the group\'s note was',
         '  compared with the group, kit by kit. The fonts label their kits by module: Bill90\'s "(GS)", "(88)" and "(88pro)"',
         '  kits; ColomboGMGS2\'s "Standard SC55", "Standard MT-32", "Ethnic (SC-88Pro)" and "Asia (SC-8820)". The pitch',
         '  search ran three times: 100-cent steps; then 10-cent and 2-cent steps around the best six peaks (a narrow peak',
         '  between grid points had made ColomboGMGS2\'s SC-55 "Mute High Conga" look like a different recording of G0070);',
         '  then on the attack only, because a shorter font sample dilutes a whole-sample correlation (ColomboGMGS2\'s SC-55',
         '  "Open High Conga" covers 86% of G0006\'s recording: 0.41 on the whole sample, same recording at 0.978 in the deep',
         '  comparator). The deep same-recording comparator judges every pair; the best of the three passes counts.',
         '- **A, identity.** At least two independent font samples hold the recording (same recording or identical). Copies',
         '  of one font sample in other fonts keep its exact name and count once. Fonts ripped from Schiøler\'s own games',
         '  are left out. For pitched groups, every sample of the two GS fonts named like the instrument was also compared;',
         '  if three or more differently named samples match only part of the sound, the match is not specific and does not count.',
         '- **B, label.** A font names the module version for this recording: a kit with that label plays it at the group\'s',
         '  note, or the sample\'s own name carries a tag ("SC88 …", "[88] …", "… -SC88P"); a sample tag overrides its',
         '  kit\'s label. A "(GS)" kit label only dates the kit to the SC-55 era. For pitched sounds, a sheet credit for the',
         '  same instrument at two or more independent games holding the recording also counts.',
         '- **C, first.** Earlier modules of the line are ruled out: the SC-55 (1991) is the first GS module; the SC-55 has no',
         '  ETHNIC drum set (sheet drum set lists); a kit labelled with the earlier version plays another sound at the note;',
         '  or the earlier module\'s sound was compared and is a different recording.',
         '- **D, dates.** The module\'s release year (sheet) is not later than the first firm game copy. "Probably same"',
         '  copies older than the module are listed as a caution.',
         '- **E, credits.** Sheet credits for the same kind of sound (drum sets for drums, the instrument for pitched',
         '  sounds) among the games holding the recording, counted once per developer, against the base rate.',
         '- **Conflict.** A kit with the product\'s own label (for the SC-55, also a "(GS)" kit) none of whose samples at the',
         '  note holds the recording.', '',
         '**Tiers.** *confirmed*: A, B (a font label), C and D, with no caution, no conflict, no equally old product, and',
         'either two independent labels or a first firm copy older than every later version that a font names. *strong*:',
         'A, B (or a "(GS)"-era label) and D. *probable*: the product rests on credits or names, or font matches are not',
         'specific. *weak*: a control-checked look-alike only.', '',
         '## Result', '',
         '| group | sound | source product (v2) | first report | v2 | A | B | C | D | first firm copy | why |',
         '|---|---|---|---|---|---|---|---|---|---|---|']
    yn = lambda b: 'yes' if b else '—'
    for g, r in sorted(R.items(), key=lambda x: (TIERS.index(x[1]['tier']), x[0])):
        ff = r['v1']['earliest_firm_copy'] or {}
        L.append(f"| {g} | {r['label']} | {product_text(g, r)} | {r['v1']['confidence']} | **{r['tier']}** | {yn(r['A'])} | "
                 f"{'label' if r['B_label'] else ('credits' if r['B_credit'] else ('(GS) era' if r['era_first'] else '—'))} | {yn(r['C'])} | {yn(r['D'])} | "
                 f"{ff.get('date', '—')} {('*' + ff.get('game', '') + '*') if ff.get('game') else ''} | {summary(g, r)} |")
    cnt = collections.Counter(r['tier'] for r in R.values()); c1 = collections.Counter(r['v1']['confidence'] for r in R.values())
    L += ['', f"Tiers: {', '.join(f'{cnt[t]} {t}' for t in TIERS if cnt[t])} (first report: {', '.join(f'{c1[t]} {t}' for t in TIERS if c1[t])}).", '']
    L += ['## Per group', '']
    for g, r in sorted(R.items()):
        L += [f"### {g} {r['label']}: {r['tier']}", '', f"**{product_text(g, r)}**" + (f" — {r['v1']['preset']}" if r['v1']['preset'] else '') + '.', '']
        L.append(f"- Identity: {len(r['families'])} independent font sample(s) hold it ({r['holders_firm']} firm holders, {r['holders_probable']} probable)"
                 + (f"; not specific: {', '.join(r['nonspecific'][:5])} all match part of it" if r['nonspecific'] else '') + '.')
        for v, w in r['where'].items(): L.append(f"- Labelled {v}: {ex(w)}.")
        for kl in kit_lines(r['kit_table'] or [])[:8]: L.append(f"- Kit: {kl}.")
        if r['C_why']: L.append(f"- First: {'; '.join(r['C_why'])}.")
        ff = r['v1']['earliest_firm_copy'] or {}
        L.append(f"- Dates: product {r['product_date'] or 'date unknown'}; first firm copy {ff.get('date', 'none')}{(' *' + ff.get('game', '') + '*') if ff.get('game') else ''}"
                 + (f"; older \"probably same\" copies: {', '.join(d for d, _ in r['early_copies'])}" if r['early_copies'] else '') + '.')
        top = (r['E'] or {}).get('top') or []
        if top: L.append(f"- Credits ({r['E']['n']} developers hold it): " + '; '.join(f"{c['product']} {c['k']}/{c['n']} (p = {c['p']:.1g}; {', '.join(c['programs'][:2])})" for c in top[:3]) + '.')
        if r['carried']: L.append(f"- Earlier study: {r['carried'][1]}.")
        if r['conflict']: L.append(f"- Conflict: {ex(r['conflict'], 2)}.")
        if r['lead']: L.append(f"- Lead: {r['lead']}.")
        if g in NOTES: L.append(f"- Note: {NOTES[g]}.")
        L.append('')
    open(path, 'w').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    R = run(); json.dump(R, open(sys.argv[1], 'w'), indent=1, default=str)
    if len(sys.argv) > 2:
        write_md(R, sys.argv[2])
        pj = os.path.join(os.path.dirname(sys.argv[2]), 'product_check.json')
        P = json.load(open(pj)) if os.path.exists(pj) else {}   # trace_v2b.py adds the other groups to the same file
        P.update({g: dict(product=product_text(g, r), confidence=r['tier'], check=summary(g, r)) for g, r in R.items()})
        json.dump(dict(sorted(P.items())), open(pj, 'w'), indent=1, ensure_ascii=False)
    for g, r in R.items():
        print(f"{g} {r['label']:<13} {r['tier']:<9} (v1 {r['v1']['confidence']}) A{int(r['A'])} B{int(r['B'])}{'L' if r['B_label'] else ''} C{int(r['C'])} D{int(r['D'])} | {product_text(g, r)[:90]}")
