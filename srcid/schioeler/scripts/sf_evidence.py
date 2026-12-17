"""Merge SoundFont deep-check positives per target group, with the presets/kits that use each matching sample, product hints
read from sample/preset names, and (for game-rip fonts) the products the VGM Sound Sources sheet credits that game with.
usage: python3 sf_evidence.py  -> sf_evidence.json"""
import json, glob, re, os, sys, collections, urllib.parse, numpy as np
sys.path.insert(0, '.'); sys.path.insert(0, '../ms')
POS = ('identical', 'same', 'probably')
# weak matches kept because a control check (name_check.py against every sample of that instrument family in the two GS fonts) put them first
CONTROLLED = {(45, 'VIBE_64A'), (65, 'SC88 FrHorns F#2m')}
# matches that a control check showed to be look-alikes: G0040b is a near-pure tone, and plain sine waves and unrelated samples of
# the same Doom.sf2 (choir, bass) scored as high or higher (control_1436.jsonl). FM-PCM GM's "Organ1" scored 0.81, below those
# sines, and its odd harmonics are 20-39 dB stronger than the target's, so it is one too
REJECTED = {(1436, 'MUS082_6'), (1436, 'Organ1')}
# fonts built from FM (synth) renders count only through their PCM samples: fm_check.py measures each sample, and a match
# is kept only if its sample is a 'recording' or 'aperiodic' (drum, noise); synthetic, borderline and unmeasurably short ones are left out
FM = json.load(open('fm_fonts.json')) if os.path.exists('fm_fonts.json') else {}
def fm_render(fname, smp):
    f = FM.get(urllib.parse.unquote(fname))
    return f is not None and f['samples'].get(smp, {}).get('cls') not in ('recording', 'aperiodic')
LABELS = {int(os.path.basename(f).split('_')[0]): os.path.basename(f).split('_', 1)[1][:-4] for f in glob.glob('sbm/[0-7][0-9]_*.wav') + glob.glob('sbm/80_*.wav') + glob.glob('sbm/143[3-9]_*.wav')}
HINT = [(r'(?i)sc-?8850|8850', 'Roland SC-8850'), (r'(?i)sc-?8820|8820', 'Roland SC-8820'), (r'(?i)sc-?88 ?pro|88 ?pro', 'Roland SC-88 Pro'),
        (r'(?i)sc-?88(?!\d)|\(88\)', 'Roland SC-88'), (r'(?i)sc-?55|\bgs\b', 'Roland SC-55 / GS'), (r'(?i)mt-?32|cm-?32|cm-?64', 'Roland MT-32/CM-32L'),
        (r'(?i)jv-?\d+|sr-?jv', 'Roland JV/SR-JV'), (r'(?i)xv-?\d+', 'Roland XV'), (r'(?i)roland', 'Roland (unspecified)'),
        (r'(?i)proteus|e-?mu', 'E-mu'), (r'(?i)korg|triton|trinity|\bm1\b|01/?w', 'Korg'), (r'(?i)yamaha|\bxg\b|mu\d+|motif', 'Yamaha'),
        (r'(?i)orpheus', 'Orpheus (freeware compilation)'), (r'(?i)sgm', 'SGM (freeware compilation)')]
def hints(strs):
    out = []
    for s in strs:
        for rx, h in HINT:
            if re.search(rx, s) and h not in out: out.append(h); break
    return out
# preset usage for the two local reference fonts
LOCAL = {'deep/sf2_bill90s.jsonl': "../refs/x_Bill90s_SoundFont/Bill90's SoundFont.sf2", 'deep/sf2_colombo.jsonl': '../refs/x_ColomboGMGS2/ColomboGMGS2.sf2'}
def local_uses(path):
    import sf2
    d = sf2.read(path); sid = {i: s['name'].strip() for i, s in enumerate(d['shdr'])}; use = collections.defaultdict(list)
    for p in sf2.presets(d):
        for ins in p['insts']:
            for z in ins['zones']:
                u = use[sid.get(z['sample'])]
                if len(u) < 6: u.append(f"{p['bank']}:{p['prog']} {p['name'].strip()} / {ins['inst'].strip()} {z['kr'][0]}-{z['kr'][1]}")
    return use
uses = {}
for f in glob.glob('../sf/run_*/smp/*.npz'):
    m = json.loads(str(np.load(f)['meta']))
    for k, v in (m.get('uses') or {}).items(): uses[(m['aid'], m['file'], k)] = v
carr = json.load(open('../sf/carriers.json')) if os.path.exists('../sf/carriers.json') else {}
cred = collections.defaultdict(list)   # font name -> [(product, programs, game)]
for prod, L in carr.items():
    for x in L: cred[x['font']].append((prod, x['programs'], x['game']))
E = collections.defaultdict(list)
for f in glob.glob('deep/sf2_*.jsonl'):
    lu = local_uses(LOCAL[f]) if f in LOCAL else None
    for l in open(f):
        r = json.loads(l)
        if r['verdict'].split()[0] not in POS: continue
        if (r['target'], r['sample']) in REJECTED: continue
        if r['verdict'].startswith('probably') and (r.get('detail') or 0) < 0.75 and (r['target'], r['sample']) not in CONTROLLED: continue   # weak 'probably' matches are look-alikes (same rule as the kit pass)
        aid = r.get('aid'); font = (aid or os.path.basename(LOCAL.get(f, f))); fname = font.split('/')[-1]
        if fm_render(fname, r['sample']) or fm_render(os.path.basename(r.get('file') or ''), r['sample']): continue
        u = lu.get(r['sample'], []) if lu is not None else uses.get((aid, r['file'], r['sample']), [])
        c = [x for k, v in cred.items() if k in (fname, re.sub(r'\.sf[23]$', '', fname)) for x in v]
        E[r['target']].append(dict(font=font, sample=r['sample'], verdict=r['verdict'], scan=r.get('scan_score'), presets=u,
                                   hints=hints([r['sample']] + u), sheet_credits=[(p, pr[:6], g) for p, pr, g in c][:20]))
out = {}
for t in sorted(E):
    v = sorted(E[t], key=lambda x: (x['verdict'].split()[0] != 'identical', x['verdict'].split()[0] != 'same', -(x['scan'] or 0)))
    out[f'G{t:04d}'] = dict(label=LABELS.get(t), n_fonts=len({x['font'] for x in v}), hints=collections.Counter(h for x in v for h in x['hints']).most_common(), matches=v)
json.dump(out, open('sf_evidence.json', 'w'), indent=1)
for g, o in out.items(): print(g, o['label'], o['n_fonts'], 'fonts |', o['hints'][:4], '|', o['matches'][0]['sample'], '|', (o['matches'][0]['presets'] or [''])[0][:60])
