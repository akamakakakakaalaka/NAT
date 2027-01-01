#!/usr/bin/env python3
"""shelf.py: the sounds of the reference games, one shelf per game -> $KON/shelf/<set>.pkl. No notes or patterns of any song are kept, only what each sound is and how it is used.

  P   pitched sounds (sample + envelope): what they are used for (tune, bass, backing), in how many songs, in which range, with which vibrato and release, and their tone at several pitches
  D   drum hits (sample + pitch + envelope): kind, numbers, loudness, place in the stereo picture
  V   the sample player (voice.Sounds)      echo   the usual setting of the sound chip's echo, and which parts go through it"""
import collections, os, pickle, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import block, kon, world
from habits import adsr, pitch, loud, pan, eon
ROLE = dict(lead='lead', echo='lead', double='lead', par='lead', bass='bass', arp='back', pad='back', stab='back', own='back')
STEP = 4


def one(i):
    W = world.World((i,)); G = W.G[i]; P = collections.defaultdict(lambda: dict(n=0, role=collections.Counter(), songs=collections.Counter(), key=[], rel=collections.Counter(), vib=collections.Counter(), eon=[], x=[])); D = collections.defaultdict(lambda: dict(n=0, songs=collections.Counter(), x=[])); Ls = []; E = collections.Counter(); Ev = collections.Counter(); ns = len(W.M)
    for m in W.M.values():
        e = m.echo; on = bool(e['edl'] and (e['evl'] or e['evr']) and e['eon']); E[(min(e['edl'], 5), e['efb'], e['evl'], e['evr']) if on else None] += 1
        for b in range(0, max(1, m.nb - 3), 4):
            B = block.Block(m, b, min(4, m.nb))
            for s, v in B.v.items():
                j = 'lead' if s == B.lead else ROLE[B.job[s][0]]
                for x in v:
                    if B.soft(s, x): continue
                    q = P[(x['h'], adsr(x))]; q['n'] += 1; q['role'][j] += 1; q['songs'][m.n] += 1; q['key'].append(x['key']); q['rel'][x['n']['rel'] or 0] += 1; q['x'].append(x); q['eon'].append(eon(x))
                    if on: Ev[(j, eon(x))] += 1
                    if x['e'] - x['t'] >= 44: q['vib'][tuple(x['n']['vib']) if x['n']['vib'] and x['n']['vib'][2] else None] += 1
                if s == B.lead: Ls.append(float(np.median([loud(G, x) for x in v])))
            for s, v in B.dr.items():
                for x in v:
                    if not x['hit']: continue
                    q = D[block.dkey(x) + (x['drum'],)]; q['n'] += 1; q['songs'][m.n] += 1; q['x'].append(x)
    O = []; tot = collections.Counter(); [tot.update({h: q['n']}) for (h, a), q in P.items()]; drop = lambda x: {k: v for k, v in x.items() if k not in ('m',)}
    for (h, a), q in P.items():
        f = G.info(h); s = f['s']
        if q['n'] < 12 or q['n'] < .04 * tot[h] or not f['pitched'] or f['isdrum'] and f['pd'] > .8: continue
        k = np.array(q['key']); md = np.median(k); t = collections.Counter(round(x['snd']['tune'], 3) for x in q['x']).most_common(1)[0][0]; x = min((x for x in q['x'] if round(x['snd']['tune'], 3) == t), key=lambda x: abs(x['key'] - md)); lo, hi = np.percentile(k, (3, 97)); cap = f['root'] + block.TOP; r = dict(h=h, adsr=a, n=q['n'], role={j: c / q['n'] for j, c in q['role'].items()}, songs=set(q['songs']), share=len(q['songs']) / ns, lo=float(lo), hi=float(hi), med=float(md), root=f['root'], cap=cap, tune=t, rel=q['rel'].most_common(1)[0][0], vib=q['vib'], eon=float(np.mean(q['eon'])), src=dict(drop(x), g=i), size=len(x['snd']['brr'][0]), P=np.array(s['P'][:128]), own=s.get('own', 1.), bad=s.get('bad', ''), tone={})
        for key in range(int(max(24, lo - 12)) // STEP * STEP, int(min(cap, hi + 14, 108)) + 1, STEP): r['tone'][key] = G.V.tone(h, f['root'], key, a)
        O.append(r)
    R = []
    for (h, p, e, k), q in D.items():
        if q['n'] < 4: continue
        x = max(q['x'], key=lambda x: x['lev']); R.append(dict(h=h, pitch=p, env=e, k=k, n=q['n'], songs=set(q['songs']), share=len(q['songs']) / ns, hit=x['hit'], pan=float(np.median([pan(x) for x in q['x']])), full=G.V.loud(h, round(pitch(x)), adsr(x)), src=dict(drop(x), g=i), size=len(x['snd']['brr'][0])))
    vb = {j: collections.Counter() for j in ('lead', 'bass', 'back')}
    for r in O:
        for v, c in r['vib'].items():
            if v: vb[max(r['role'], key=r['role'].get)][v] += c
    ec = max(((c, e) for e, c in E.items() if e), default=None); ec = ec and ec[0] >= .25 * ns and dict(zip(('edl', 'efb', 'l', 'r'), ec[1])) or None
    o = dict(i=i, title=world.TITLE[i], songs=ns, P=O, D=R, V=G.V, lead=float(np.median(Ls)) if Ls else None, vib={j: c.most_common(3) for j, c in vb.items()}, echo=ec, eon={j: Ev[(j, 1)] / max(1, Ev[(j, 0)] + Ev[(j, 1)]) for j in ('lead', 'bass', 'back')}); os.makedirs(kon.W + '/shelf', exist_ok=True)
    for c in (G.V.tone, G.V.drum, G.V.loud): c.cache_clear()
    pickle.dump(o, open('%s/shelf/%d.pkl' % (kon.W, i), 'wb')); return i, ns, len(O), len({r['h'] for r in O}), len(R), dict(collections.Counter(r['k'] for r in R)), o['lead'] and round(o['lead'], 1), ec, {j: round(v, 2) for j, v in o['eon'].items()}


def load(sets=world.MAIN + world.OTHER): return {i: pickle.load(open('%s/shelf/%d.pkl' % (kon.W, i), 'rb')) for i in sets}


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    import shelf
    S = [int(x) for x in sys.argv[1:]] or sorted(world.MAIN + world.OTHER, key=lambda i: -os.path.getsize('%s/models/%d.pkl' % (kon.W, i)))
    with ProcessPoolExecutor(4) as e:
        for r in e.map(shelf.one, S): print(*r, flush=True)
