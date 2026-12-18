"""Product check v2 for the groups that the first trace named no source product for (64 groups; G0003 is a synthetic
sine and is not compared). Same tests as trace_v2.py, built from v2_search.py's rows (every sample of the two GS fonts,
v2 pitch search, deep comparator, version table at the holders' notes and programs) and the SoundFont evidence:
  A identity  two independent font samples hold the recording (identical / same recording); not for near-pure tones,
              pure-tone look-alike names, or pitched groups where three or more differently named samples match part of it
  B label     a kit (at the note where the holder is played) or preset labelled with a module version, or a version tag in
              the sample's name; "(GS)" kits date a set to the SC-55 era if the SC-55 has that set
  C first     the SC-55 is the first GS module; the SC-55 lacks the set; or a kit / preset of the same note or program with
              an earlier label plays a different recording (version table)
  D dates     the module is not later than the first firm game copy; older "probably same" copies are a caution
  E credits   sheet credits among games holding the recording (trace_v2.credit_test)
Tiers: confirmed / strong / probable as in trace_v2.py; weak = only "probably same" holders or look-alikes; untraced = no
holder; synthetic.
usage: python3 trace_v2b.py <out.json> <out.md>   (cwd srcid_ms; reads v2s/s*.jsonl)"""
import json, re, os, sys, glob, collections
import numpy as np, soundfile as sf
import trace_v2 as V

I = json.load(open('sbm/info.json'))
SUBS = {'G0022': [1435], 'G0040': [1436], 'G0071': [1438]}
SUBNAME = {1435: "Barbie's ice1 (second recording)", 1436: 'second recording (near-pure tone)', 1438: 'SpongeBob Movie banjo (#22)'}
GROUPS = [g for g in V.SOURCES if g not in V.GR]
REJ = {(1436, 'MUS082_6'), (1436, 'Organ1')}
# sine control (sine_control.py): targets for which a synthetic sine at their own pitch scores as the same recording
SC = json.load(open('v2s/sine_control.json')) if os.path.exists('v2s/sine_control.json') else {}
KT = [('ethnic', r'ethnic'), ('asia', r'asia'), ('dance', r'dance'), ('std2', r'standard ?2|std ?2'), ('ks', r'kick ?& ?snare'),
      ('rfx', r'rhythm ?fx'), ('jazz', r'jazz'), ('brush', r'brush'), ('orch', r'orch'), ('sfx', r'sfx'), ('808', r'808'),
      ('elec', r'electr'), ('power', r'power'), ('room', r'room'), ('mt32', r'mt-?32|cm-?64|cm-?32'), ('std', r'standard|std')]
KNAME = dict(ethnic='ETHNIC', asia='ASIA', dance='DANCE', std2='STANDARD 2', ks='KICK & SNARE', rfx='RHYTHM FX', jazz='JAZZ',
             brush='BRUSH', orch='ORCHESTRA', sfx='SFX', **{'808': 'TR-808'}, elec='ELECTRONIC', power='POWER', room='ROOM',
             mt32='MT-32', std='STANDARD', other='drum')
# the sheet's drum set lists: the SC-55's sets, and those the SC-88 added
KFIRST = dict(std='SC-55', room='SC-55', power='SC-55', elec='SC-55', **{'808': 'SC-55'}, jazz='SC-55', brush='SC-55',
              orch='SC-55', sfx='SC-55', mt32='SC-55', ethnic='SC-88', dance='SC-88', std2='SC-88', ks='SC-88', rfx='SC-88')
INST = [(r'string|violin|viola|cello|pizz', r'string|violin|viola|cello|pizz'), (r'choir|voice|aah|ooh|vox', r'choir|voice|aah|ooh|vox'),
        (r'brass|trumpet|trombone|horn', r'brass|trumpet|trombone|horn'), (r'flute|piccolo|recorder', r'flute|piccolo|recorder'),
        (r'oboe|clarinet|bassoon|sax', r'oboe|clarinet|bassoon|sax'), (r'piano', r'piano'), (r'organ', r'organ'),
        (r'guitar|gtr|banjo', r'guitar|gtr|banjo'), (r'bass', r'bass'), (r'harp(?!s)', r'harp(?!s)'), (r'harpsi', r'harpsi'),
        (r'marimba|xylo|vibe|glock|bell|celest', r'marimba|xylo|vibe|glock|bell|celest'), (r'timp', r'timp'), (r'clav', r'clav'),
        (r'pad|sweep|warm', r'pad|sweep|warm'), (r'saw|lead|synth', r'saw|lead|synth')]


def kittype(name):
    n = name.lower()
    return next((k for k, rx in KT if re.search(rx, n)), 'other')


def rows():
    VS = {}
    for f in sorted(glob.glob('v2s/s*.jsonl')):
        for l in open(f):
            r = json.loads(l)
            if r.get('stage') not in (2, 3): continue
            k = (r['target'], r['font'], r['cand'])
            if k not in VS or r['detail'] > VS[k]['detail']: VS[k] = r
    done = set()
    for f in sorted(glob.glob('v2s/s*.jsonl')):
        for l in open(f):
            r = json.loads(l)
            if r.get('stage') == 'end': done.add(r['target'])
    return VS, done


def purity(t):
    """share of the energy at the fundamental and its octave below: near 1 for a sine-like tone"""
    f = sorted(glob.glob(f'sbm/{t:02d}_*.wav'))[0]; x, r = sf.read(f); x = x - x.mean()
    f0 = I[t].get('f0')
    if not f0 or I[t]['voiced'] < 0.6 or len(x) < 1024: return 0.0
    a = len(x) // 6; seg = x[a:a + min(len(x) - a, 16384)] * np.hanning(min(len(x) - a, 16384))
    S = np.abs(np.fft.rfft(seg, 1 << 16)) ** 2; fr = np.fft.rfftfreq(1 << 16, 1 / r)
    band = (np.abs(fr - f0) < 0.04 * f0)
    return float(S[band].sum() / max(S[fr > 20].sum(), 1e-12))


def uses_of(u):
    out = []
    for s in u:
        m = re.match(r'(\d+):(\d+) (.*?) / (.*) (\d+)-(\d+)$', s)
        if m: out.append((int(m.group(1)), int(m.group(2)), m.group(3), int(m.group(5)), int(m.group(6))))
    return out


def check(t, g, VS):
    drumish = I[t]['voiced'] < 0.6 or not I[t].get('f0')
    sc = (SC.get(str(t)) or {})
    pure = 1.0 if any(v and v['verdict'].split()[0] in ('identical', 'same', 'probably') for v in sc.values()) else 0.0
    H = {}
    for m in V.SFE.get(f'G{t:04d}', {}).get('matches', []):
        s = V.verdict_ok(m['verdict'], None)
        if s and not V.own(m['font'], m['sample']) and (t, m['sample']) not in REJ:
            H[(os.path.basename(m['font']), m['sample'])] = dict(font=os.path.basename(m['font']), sample=m['sample'], verdict=m['verdict'],
                                                                 strength=s, uses=m['presets'], detail=None, src='scan')
    for (tt, font, cand), r in VS.items():
        if tt != t: continue
        s = V.verdict_ok(r['verdict'], r['detail'])
        if not s or (t, cand) in REJ: continue
        k = (font, cand)
        if k not in H or H[k]['strength'] != 'firm' or s == 'firm':
            H[k] = dict(font=font, sample=cand, verdict=r['verdict'], strength=s, uses=r['uses'], detail=r['detail'], cover=r['cover'], src='v2')
    look = [h for h in H.values() if V.LOOKALIKE.search(h['sample'])]
    H = {k: h for k, h in H.items() if not V.LOOKALIKE.search(h['sample'])}
    firm = [h for h in H.values() if h['strength'] == 'firm']
    for h in H.values(): h['family'] = h['font'] if V.GENERIC.search(h['sample'].strip()) else V.norm(h['sample'])
    fams = sorted({h['family'] for h in firm})
    part = sorted({V.norm(r['cand']) for (tt, f, c), r in VS.items() if tt == t and not drumish and r['cover'] < 0.8
                   and V.verdict_ok(r['verdict'], r['detail'])})
    nonspec = len(part) >= 3
    # version claims
    explicit = collections.defaultdict(set); era = set(); where = collections.defaultdict(list); notes = set(); progs = set(); ktypes = set()
    for h in firm:
        st = V.tag(h['sample'])
        if st:
            explicit[st[0]].add(h['family']); where[st[0]].append(f'{h["font"]}: "{h["sample"]}" (sample name)')
        for b, pg, pname, lo, hi in uses_of(h['uses']):
            if b >= 120 and hi - lo <= 3:
                notes |= set(range(lo, hi + 1)); kt = kittype(pname); ktypes.add(kt)
                if st: continue
                tv = V.tag(pname)
                if tv: explicit[tv[0]].add(h['family']); where[tv[0]].append(f'{h["font"]}: "{h["sample"]}" (kit "{pname}", note {lo})')
                elif re.search(V.ERA[2], pname.lower()) and KFIRST.get(kt) == 'SC-55':
                    era.add(h['family']); where[V.ERA[0]].append(f'{h["font"]}: "{h["sample"]}" (kit "{pname}", note {lo})')
            elif b < 120:
                progs.add(pg)
                if st: continue
                tv = V.tag(pname)
                if tv: explicit[tv[0]].add(h['family']); where[tv[0]].append(f'{h["font"]}: "{h["sample"]}" (preset "{pname}")')
    prod = None
    if explicit:
        y = min(V.DATE[v] for v in explicit); prod = sorted((v for v in explicit if V.DATE[v] == y), key=lambda v: (v != 'SC-55', v))[0]
    era_first = bool(era) and (not prod or V.DATE[prod] > '1991')
    first_mod = 'SC-55' if era_first else prod
    # version table: kits at the holders' notes and presets with their programs, labelled with a version
    table = []
    for (tt, font, cand), r in VS.items():
        if tt != t: continue
        for b, pg, pname, lo, hi in uses_of(r['uses']):
            kitrow = b >= 120 and hi - lo <= 3 and notes and any(lo <= k <= hi for k in notes) and kittype(pname) in ktypes | {'other'}
            prow = b < 120 and pg in progs
            if not (kitrow or prow): continue
            v = (V.tag(cand) or V.tag(pname) or ([V.ERA[0]] if re.search(V.ERA[2], pname.lower()) else []))
            if v: table.append(dict(font=font.split('.')[0], where=f'{"kit" if kitrow else "preset"} "{pname}"' + (f' note {lo}' if kitrow else ''),
                                    version=v[0], sample=cand, verdict=r['verdict'].split(' (')[0], detail=r['detail'],
                                    holds=V.verdict_ok(r['verdict'], r['detail']) == 'firm'))
    byv = collections.defaultdict(list)
    for x in table: byv[(x['font'], x['where'], x['version'])].append(x)
    Cwhy = []
    if first_mod == 'SC-55':
        Cwhy.append('the SC-55 (1991) is the first GS module' + (f', and its drum sets include {KNAME[min(ktypes)]}' if era_first and ktypes - {'other'} else ''))
    elif first_mod == 'JV line (JV-80)': Cwhy.append('the JV-80 (1991) is the first JV module')
    elif first_mod == 'SC-88' and ktypes and all(KFIRST.get(k) == 'SC-88' for k in ktypes):
        Cwhy.append(f'the SC-55 has no {KNAME[min(ktypes)]} drum set (sheet drum set list)')
    if first_mod and not Cwhy:
        earlier = [k for k, xs in byv.items() if V.DATE.get(k[2], '1991' if k[2] == V.ERA[0] else '9999') < V.DATE[first_mod]
                   and not any(x['holds'] for x in xs) and all(x['verdict'].startswith('different') for x in xs)]
        if earlier: Cwhy.append(f'{earlier[0][0]}\'s {earlier[0][1]} ({earlier[0][2]}) plays a different recording there')
    mine = {first_mod} | ({V.ERA[0]} if first_mod == 'SC-55' else set())
    conflict = [f'{k[0]} {k[1]} ({k[2]}): "{xs[0]["sample"]}", fine detail {xs[0]["detail"]:.2f}' for k, xs in byv.items()
                if first_mod and k[2] in mine and not any(x['holds'] for x in xs) and all(x['verdict'].startswith('different') for x in xs)]
    # dates (main recording only; a sub-recording has no copy list of its own)
    S = V.SOURCES[g]; ff = S.get('earliest_firm_copy') if t == int(g[1:]) else None
    drop = {d['archive'] for d in S.get('dropped_copies') or []}
    cps = [c for c in V.COPIES.get(g, {}).get('copies', []) if c['archive'] not in drop] if t == int(g[1:]) else []
    pdate = '1991' if era_first else (V.DATE.get(prod) if prod else None)
    D = not pdate or not ff or V.ydate(pdate) <= V.ydate(ff.get('date'))
    early = [c for c in cps if pdate and V.ydate(c['date']) < V.ydate(pdate) and c['verdict'].startswith(('probably', 'same', 'identical'))]
    if any(not c['verdict'].startswith('probably') for c in early): D = False
    # credits
    lab = I[t]['name']; words = ' '.join([lab] + [u for h in firm for u in h['uses'][:3]])
    rx = '|'.join(r for w, r in INST if re.search(w, words, re.I)) or None
    if notes: rx = r'(?i)' + V.DRUMSET + (('|' + rx) if rx else '')
    elif rx: rx = '(?i)' + rx
    n, cred = V.credit_test(t if cps and rx else None, rx or 'x')
    sig = [c for c in (cred or []) if c['p'] < 0.01]
    Bcred = [c for c in sig if prod and V.VNAME.get(prod, prod).split(' (')[0].replace('Roland ', '') in c['product']]
    support = len(explicit.get(first_mod, set())) + (len(era) if first_mod == 'SC-55' else 0) if first_mod else 0
    later = [v for v in explicit if prod and V.DATE[v] > V.ydate(pdate)]
    later_ruled = bool(later) and ff is not None and all(V.ydate(ff.get('date')) < V.DATE[v] for v in later)
    tie = sorted(v for v in explicit if first_mod and v != first_mod and V.DATE.get(v) == V.ydate(pdate))
    A = len(fams) >= 2 and not nonspec and pure < 0.9
    Blabel = bool(first_mod) and first_mod in explicit
    B = Blabel or bool(Bcred)
    C = bool(Cwhy)
    if g == 'G0003': tier = 'synthetic'
    elif not H: tier = 'untraced'
    elif not firm or pure >= 0.9 or nonspec: tier = 'weak'
    elif A and Blabel and C and D and not early and not tie and not conflict and (support >= 2 or later_ruled): tier = 'confirmed'
    elif A and (B or era_first) and D: tier = 'strong'
    else: tier = 'probable'
    return dict(target=t, label=lab, tier=tier, purity=round(pure, 3), drumish=drumish, families=fams, holders_firm=len(firm),
                holders_probable=len(H) - len(firm), lookalikes=[h['sample'] for h in look][:4], nonspecific=part if nonspec else [],
                explicit={v: sorted(f) for v, f in explicit.items()}, era=sorted(era), where={v: w[:6] for v, w in where.items()},
                notes=sorted(notes), kit_types=sorted(ktypes), programs=sorted(progs), product=first_mod, era_first=era_first,
                product_date=pdate, A=A, B=B, B_label=Blabel, B_credit=Bcred, C=C, C_why=Cwhy, D=D, conflict=conflict[:4],
                support=support, tie=tie, early_copies=[(c['date'], c['verdict'][:32]) for c in early][:6],
                table=sorted(table, key=lambda x: -x['detail'])[:12], E=dict(n=n, top=cred),
                top=[dict(font=h['font'], sample=h['sample'], verdict=h['verdict'], detail=h['detail'], strength=h['strength'],
                          uses=h['uses'][:3]) for h in sorted(H.values(), key=lambda h: (h['strength'] != 'firm', -(h['detail'] or 0)))[:6]],
                first_firm=ff)


def product_text(r):
    if not r['product']: return None
    kt = sorted(set(r['kit_types']) - {'other'})
    if r['era_first']:
        return f'Roland GS {KNAME[kt[0]] if kt else "drum"} drum set, first on the SOUND Canvas SC-55 (1991) by kit label' + (
            f'; this recording verified on the {sorted(r["explicit"], key=lambda v: V.DATE[v])[0]}' if r['explicit'] else '')
    t = V.VNAME.get(r['product'], r['product'])
    if kt: t += f', GS {KNAME[kt[0]]} drum set'
    return t


def summary(r):
    if r['tier'] == 'synthetic': return 'a synthetic sine; not compared'
    if r['tier'] == 'untraced': return 'no sample of the two GS fonts, and no other scanned font, holds it'
    b = []
    if r['purity'] >= 0.9: b.append('a synthetic sine at its pitch also scores as the same recording, so a match does not identify it')
    if r['nonspecific']: b.append(f'not specific: {len(r["nonspecific"])} differently named samples match part of it')
    if not r['holders_firm']: b.append(f'only "probably same" matches ({r["holders_probable"]})')
    elif r['A']: b.append(f'{len(r["families"])} independent font samples hold it')
    elif len(r['families']) == 1: b.append('one font sample holds it')
    elif not (r['purity'] >= 0.9 or r['nonspecific']): b.append('fewer than two independent font samples hold it')
    else: b.append(f'{len(r["families"])} font samples match')
    if r['B_label']: b.append(f'labelled {r["product"]}')
    elif r['era_first']: b.append('only "(GS)" kit labels date it to the SC-55 era')
    elif r['holders_firm'] and not r['product']: b.append('no module label on the holders')
    if r['C_why']: b.append(r['C_why'][0])
    if r['conflict']: b.append('a kit or preset with the same label plays another sound there')
    if r['early_copies']: b.append(f'"probably same" copies from {r["early_copies"][0][0]} predate it')
    return '; '.join(b)


TIERS = ['confirmed', 'strong', 'probable', 'weak', 'untraced', 'synthetic']


def write_md(R, path):
    L = ['# Product check (v2): the other 64 groups', '',
         'The first trace named no source product for 64 of the 81 groups. This check runs the v2 method on them, as',
         '[`PRODUCT_CHECK.md`](PRODUCT_CHECK.md) did for the 17 named ones, without a product to start from: every sample of the',
         'two local GS fonts (Bill90\'s SoundFont, 1,662 samples, and ColomboGMGS2, 2,833) was compared with each group, not only',
         'those the fast scan had kept. No audio is stored here.', '',
         '## Method', '',
         '- **Search.** Pitched groups: each pitched font sample is set to the group\'s fundamental (both measured), then',
         '  searched at the octave below, the same octave and the octave above, ±60 cents in 20-cent steps, on the first',
         '  2,048 samples. Drums, noises and badly pitched sounds (23 of the 66 recordings): every drum-kit sample, every',
         '  unpitched sample and every sample named like the group\'s instrument, over ±2,400 cents in 20-cent steps, on the',
         '  attack (first 1,024 samples). The 50 best candidates per recording are refined to 4 cents at their two best peaks',
         '  and judged by the deep same-recording comparator.',
         '- **Version table.** For each font sample that holds the recording, every sample that any kit of the two fonts',
         '  plays at the same note, or any preset with the same program number plays, is compared too (attack search in',
         '  10-cent steps, five peaks refined to 2 cents). This is how the modules the fonts label are tested directly.',
         '- **Tests A–E and tiers** as in [`PRODUCT_CHECK.md`](PRODUCT_CHECK.md). Extra rules here. A sine control: each',
         '  pitched recording is also compared with a synthetic sine at its own pitch and envelope; where the comparator calls',
         '  that sine the same recording (G0048 Flute, G0067 Wave 12, G0079 Accordion), a font match cannot identify the sound.',
         '  Those verdicts all carry the comparator\'s "pure-tone evidence only" tag, so a verdict with that tag now counts',
         '  as "probably same" at most, here and in the check of the 17. A pitched sound that three or more differently named',
         '  samples each match in part is not identified either. *weak*: only "probably same" matches, or look-alikes.',
         '  *untraced*: nothing holds it. The fast scan\'s matches in other freely distributed fonts (Hugging Face,',
         '  musical-artifacts.com, Internet Archive) count as holders too.', '',
         '## Result', '',
         '| group | recording | v2 | source product | holders (firm / probably) | why |', '|---|---|---|---|---|---|']
    for g, rs in sorted(R.items(), key=lambda x: (min(TIERS.index(r['tier']) for r in x[1]), x[0])):
        for r in rs:
            sub = '' if r['target'] == int(g[1:]) else f' ({SUBNAME.get(r["target"], "second recording")})'
            L.append(f"| {g} | {r['label'].split(' ', 1)[1]}{sub} | **{r['tier']}** | {product_text(r) or '—'} | {r['holders_firm']} / {r['holders_probable']} | {summary(r)} |")
    cnt = collections.Counter(r['tier'] for rs in R.values() for r in rs[:1])
    L += ['', 'Tiers by group (main recording): ' + ', '.join(f'{cnt[t]} {t}' for t in TIERS if cnt[t]) + '.', '', '## Per group', '']
    for g, rs in sorted(R.items()):
        for r in rs:
            if r['tier'] in ('untraced', 'synthetic'): continue
            sub = '' if r['target'] == int(g[1:]) else f', {SUBNAME.get(r["target"], "second recording")}'
            L += [f"### {g} {r['label'].split(' ', 1)[1]}{sub}: {r['tier']}", '']
            if product_text(r): L += [f'**{product_text(r)}**.', '']
            for h in r['top']:
                L.append(f"- Holder: {h['font'].split('.sf2')[0]} \"{h['sample']}\", {h['verdict'].split(' (')[0]}" + (f", fine detail {h['detail']:.2f}" if h['detail'] else '')
                         + (f" (used in {'; '.join(h['uses'][:2])})" if h['uses'] else '') + '.')
            for v, w in r['where'].items(): L.append(f"- Labelled {v}: {V.ex(w)}.")
            for x in r['table'][:6]:
                if not x['holds']: L.append(f"- Version table: {x['font']} {x['where']} ({x['version']}) plays \"{x['sample']}\": {x['verdict']}, fine detail {x['detail']:.2f}.")
            if r['C_why']: L.append(f"- First: {'; '.join(r['C_why'])}.")
            ff = r['first_firm'] or {}
            L.append(f"- Dates: product {r['product_date'] or '—'}; first firm copy {ff.get('date', 'none')}" + (f" *{ff['game']}*" if ff.get('game') else '')
                     + (f"; older \"probably same\" copies: {', '.join(d for d, _ in r['early_copies'])}" if r['early_copies'] else '') + '.')
            top = (r['E'] or {}).get('top') or []
            if top: L.append(f"- Credits ({r['E']['n']} developers hold it): " + '; '.join(f"{c['product']} {c['k']}/{c['n']} (p = {c['p']:.1g})" for c in top[:3]) + '.')
            if r['lookalikes']: L.append(f"- Not counted (pure-tone look-alikes): {', '.join(r['lookalikes'])}.")
            if r['conflict']: L.append(f"- Conflict: {V.ex(r['conflict'], 2)}.")
            L.append('')
    un = [f"{g} {rs[0]['label'].split(' ', 1)[1]}" for g, rs in sorted(R.items()) if rs[0]['tier'] == 'untraced']
    L += ['## Untraced', '', f'No sample of the two GS fonts and no scanned font holds these {len(un)} groups: ' + ', '.join(un) + '.', '']
    open(path, 'w').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    VS, done = rows()
    R = {}
    for g in GROUPS:
        ts = [int(g[1:])] + SUBS.get(g, [])
        R[g] = [check(t, g, VS) for t in ts]
        if g == 'G0003': R[g][0]['tier'] = 'synthetic'
    missing = sorted({t for rs in R.values() for r in rs for t in [r['target']]} - done - {3})
    print('targets without a finished search:', missing)
    json.dump(R, open(sys.argv[1], 'w'), indent=1, default=str)
    if len(sys.argv) > 2:
        write_md(R, sys.argv[2])
        pj = os.path.join(os.path.dirname(sys.argv[2]), 'product_check.json')
        P = json.load(open(pj)) if os.path.exists(pj) else {}
        for g, rs in R.items():
            r = rs[0]
            P[g] = dict(product=product_text(r), confidence=r['tier'], check=summary(r), part='others',
                        subs={str(x['target']): dict(product=product_text(x), confidence=x['tier'], check=summary(x)) for x in rs[1:]})
        json.dump(dict(sorted(P.items())), open(pj, 'w'), indent=1, ensure_ascii=False)
    for g, rs in sorted(R.items()):
        for r in rs:
            if r['tier'] != 'untraced': print(g, r['target'], r['label'][:18].ljust(18), r['tier'].ljust(9), product_text(r), '|', summary(r)[:120])
