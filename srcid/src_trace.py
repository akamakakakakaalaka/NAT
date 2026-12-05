"""Reverse of src_credit.py: start from the games that hold an SBM sample's recording (deep verdict 'same' or
'probably same'), find each game's section in the VGM Sound Sources sheet (looser title match: any section whose
distinctive title words are all in the archive name, or vice versa), and list its credits whose program/path fits
the sample's instrument type. Output: deep/src_trace.json"""
import json, re, os, sys, collections
sys.path.insert(0, '.')
from src_credit import KW, KIT, DRUMS, sheet_sections, toks, INFO
POOLS = ['deep/results.jsonl', 'deep/ganbaru.jsonl', 'deep/probe.jsonl', 'deep/results_fix.jsonl', 'deep/results_modland.jsonl'] + ['deep/results_cred%d.jsonl' % i for i in range(5)]
def copies():
    C = collections.defaultdict(dict)
    for f in POOLS:
        if not os.path.exists(f): continue
        for l in open(f):
            r = json.loads(l); v = r.get('verdict', '')
            if r.get('target') is None or not (v.startswith('identical') or v.startswith('same') or v.startswith('probably')): continue
            k = r['path']; o = C[r['target']].get(k)
            if not o or r['detail_hp'] > o['detail_hp']: C[r['target']][k] = r
    return C
def title(path):
    n = path.split('/')[-1] if not path.startswith('Game Mods/') else path.split('/')[1]
    if path.startswith('GAX/'): n = path[4:]
    n = re.sub(r'\.7z$', '', n)
    alt = re.findall(r'\[([^\]]+)\]', n)
    base = re.sub(r'\s*[\(\[].*$', '', n)
    return [base] + [a for a in alt if not re.match(r'^(PS1|PS2|SNES|N64|GBA|NDS|GC|3DS|ut|Wii)$', a)]
if __name__ == '__main__':
    secs = sheet_sections(); C = copies(); out = {}
    for s in secs: s['t'] = toks(s['game']); s['alts'] = [toks(a) for a in re.split(r'\s*/\s*', s['game'])]
    for t in sorted(C):
        rows = []
        for path, r in sorted(C[t].items(), key=lambda kv: kv[1].get('date') or '9999'):
            names = [toks(n) for n in title(path)]
            for s in secs:
                hit = False
                for a in s['alts']:
                    for nm in names:
                        if not a or not nm: continue
                        if a == nm or (a <= nm and len(a) >= 1 and len(nm - a) <= 3) or (nm <= a and len(nm) >= 2 and len(a - nm) <= 2): hit = True
                if not hit: continue
                for row in s['rows']:
                    prog = ' '.join(row[2:5])
                    if re.search(KW.get(t, '^$'), prog, re.I) or (t in DRUMS and re.search(KIT, prog, re.I)):
                        rows.append(dict(copy=path, copy_date=r.get('date'), verdict=r['verdict'], hp=r['detail_hp'], sample=r.get('sample'),
                                         section=s['game'], sheet=s['sheet'], product=f"{row[0].strip()} | {row[1].strip()}", path=row[2], program=row[3],
                                         notes=row[4], tracks=row[5] if len(row) > 5 else ''))
        out[t] = rows
        print(f"\n## {t} {INFO[t]['name']}: {len(C[t])} same-recording copies; {len(rows)} fitting credits")
        seen = set()
        for x in rows:
            k = (x['section'], x['product'], x['program'])
            if k in seen: continue
            seen.add(k)
            print(f"   {x['copy_date'] or '?':10s} {x['hp']:.3f} {x['verdict'][:22]:22s} [{x['section'][:34]}] {x['product'][:40]} | {x['path'][:26]} | {x['program'][:30]} | {x['notes'][:30]}")
    json.dump(out, open('deep/src_trace.json', 'w'), indent=1, ensure_ascii=False)
