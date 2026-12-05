"""Source-product search the way the VGM Sound Sources contributors work: a game the sheet credits with product P / preset Y
for an instrument holds P/Y's recording; if that game's sample is the same recording as an SBM sample, SBM's sample is P/Y.
1) collect every sheet row (game section -> product, path, program) whose program fits the SBM sample's instrument type
2) find those games in the scanned corpora (JoshW / N64 / VGM / Game Mods)
3) report the best scan score for that SBM sample inside each credited game, and write the (target, archive) list for a
   targeted exhaustive deep check (src_check.py).
Output: deep/credit_hits.json"""
import json, re, sys, os, collections
sys.path.insert(0, '.')
INFO = json.load(open('sbm/info.json'))
SBM = '2004-10-27'
KW = {0: r'moog|mini ?moog|synth ?bass|bass', 1: r'pizz', 2: r'ride|cymbal', 3: r'choir|organ|voice|vox|aah|ooh', 4: r'synth ?bass|bass', 5: r'synth ?bass|bass',
      6: r'bass', 7: r'choir|organ|voice|vox|aah|ooh', 8: r'accord|musette|bandone', 9: r'hat|hh\b|cymbal', 10: r'clap',
      11: r'snare|\bsd\b|snr', 12: r'moog|lead|synth|saw', 13: r'\btom', 14: r'glock|bell|celest|mallet|vib', 16: r'kick|bass ?drum|\bbd\b|kik',
      17: r'snare|\bsd\b|snr', 18: r'flute|fl\.|recorder|pan ?pipe|piccolo', 20: r'marimba|mallet', 21: r'steel', 22: r'banjo', 23: r'pad|string|choir|synth'}
KIT = r'kit|drum ?set|drums|rhythm set|percussion|\bset\b'
DRUMS = {2, 9, 10, 11, 13, 16, 17}
MON = {m: i + 1 for i, m in enumerate(['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december'])}
def reldate(s):
    m = re.search(r'([A-Za-z]+)\s+(\d{1,2}),\s*(\d{4})', s)
    if m and m.group(1).lower() in MON: return f"{m.group(3)}-{MON[m.group(1).lower()]:02d}-{int(m.group(2)):02d}"
    m = re.search(r'([A-Za-z]+)\s+(\d{4})', s)
    if m and m.group(1).lower() in MON: return f"{m.group(2)}-{MON[m.group(1).lower()]:02d}"
    m = re.search(r'(\d{4})', s); return m.group(1) if m else '?'
STOP = {'the', 'of', 'a', 'no', 'de', 'and', 'to', 'in', 'ver', 'version', 'edition', 'ps1', 'snes', 'sfc', 'n64', 'gba', 'nds', 'ds', 'pc', 'psp'}
def toks(s): return set(re.sub(r'[^a-z0-9 ]', ' ', s.lower().replace("'", '')).split()) - STOP
def sheet_sections():
    d = json.load(open('sources.json')); out = []
    for sh, rows in d.items():
        if sh in ('Rules & Info', 'Template (DONT EDIT)', 'Composer Equipment', 'Server Equipment'): continue
        cur = None
        for r in rows:
            if len(r) >= 3 and '(Released' in str(r[2]): cur = dict(sheet=sh, game=str(r[0]).replace('★', '').strip(), date=reldate(str(r[2])), rows=[]); out.append(cur); continue
            if cur and len(r) >= 4 and str(r[1]).strip() and str(r[3]).strip(): cur['rows'].append([str(c) for c in r[:7]])
    return out
def corpus_index():
    import scan_fix
    items = scan_fix.item_list('9999')
    idx = collections.defaultdict(list)
    for d, kind, i in items:
        p = i['path']; key = ('usf/' + p) if kind == 'n64' else p
        name = p.split('/')[1] if p.startswith('Game Mods/') else (p.split('/')[-1] if kind != 'vgm' else p.split('/')[-1])
        name = re.sub(r'\.7z$', '', name); name = re.sub(r'\s*[\(\[].*$', '', name)
        alt = re.findall(r'\[([^\]]+)\]', p.split('/')[-1])
        for nm in [name] + [a for a in alt if not re.match(r'^(PS1|PS2|SNES|N64|GBA|NDS|GC|3DS|HES|3DO|Wii)$', a)]:
            t = frozenset(toks(nm))
            if t: idx[t].append((d, kind, key, nm))
    return idx
def best_hits():
    B = collections.defaultdict(dict)    # path -> target -> (score, n, sample, stretch, file)
    for f in ('hits_joshw.jsonl', 'hits_vgm.jsonl', 'hits_mods.jsonl', 'hits_n64.jsonl', 'hits_fix.jsonl'):
        if not os.path.exists(f): continue
        for l in open(f):
            r = json.loads(l)
            for h in r.get('hits', []):
                o = B[r['_path']].get(h['target'])
                if not o or h['score'] > o[0]: B[r['_path']][h['target']] = (round(h['score'], 3), h['n'], h.get('sample', ''), h['stretch'], f)
    return B
if __name__ == '__main__':
    secs = sheet_sections(); idx = corpus_index(); B = best_hits()
    print(len(secs), 'sheet game sections;', sum(len(v) for v in idx.values()), 'corpus entries', flush=True)
    res = collections.defaultdict(list); checks = set()
    for s in secs:
        tg = toks(s['game'])
        if not tg: continue
        arcs = []
        for t, lst in idx.items():
            if t == tg or (len(tg) >= 2 and tg <= t and len(t - tg) <= 2) or (len(t) >= 2 and t <= tg and len(tg - t) <= 1):
                arcs += lst
        if not arcs: continue
        for r in s['rows']:
            prog = ' '.join(r[2:5])
            for tgt, kw in KW.items():
                if not (re.search(kw, prog, re.I) or (tgt in DRUMS and re.search(KIT, prog, re.I))): continue
                for d, kind, key, nm in arcs:
                    h = B.get(key, {}).get(tgt)
                    res[tgt].append(dict(game=s['game'], game_date=s['date'], sheet=s['sheet'], product=f"{r[0]} | {r[1]}", path=r[2], program=r[3],
                                         notes=r[4], tracks=r[5] if len(r) > 5 else '', archive=key, kind=kind, arc_date=d,
                                         best=h[0] if h else None, n=h[1] if h else None, sample=h[2] if h else None, stretch=h[3] if h else None))
                    checks.add((tgt, kind, key))
    for tgt in sorted(res):
        rows = sorted(res[tgt], key=lambda x: -(x['best'] or 0))
        print(f"\n## {tgt} {INFO[tgt]['name']}: {len(rows)} credited (game, preset) pairs in corpus; {len({x['archive'] for x in rows})} archives")
        seen = set()
        for x in rows:
            k = (x['archive'], x['product'], x['program'])
            if k in seen: continue
            seen.add(k)
            if (x['best'] or 0) >= 0.8 or len(seen) <= 6:
                print(f"   {x['best']}  {x['game'][:40]:40s} {x['game_date']:10s} {x['product'][:38]:38s} {x['program'][:28]:28s} {x['archive'][-45:]}")
    json.dump(dict(rows={k: v for k, v in res.items()}, checks=sorted(checks)), open('deep/credit_hits.json', 'w'))
    print('\n', len(checks), '(target, archive) pairs to check exhaustively')
