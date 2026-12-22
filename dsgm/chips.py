"""The two GS lead variations that are a plain wave form by definition, from the shortlisted games themselves:
  1:80 Square     the DS sound chip's own square channel (PSG), 50 % duty, of the game that plays it most
  8:80 Sine Wave  the purest looped sine sample of the shortlist: least energy outside its one partial

  chips.py sines <out.json> <a/n> <shortlist> <inst> <cls> <sets> <human>      how pure every plain-sounding looped sample is"""
import sys, os, json
import numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'port', 'kceo_sf')]
PLAIN = {16, 17, 72, 73, 74, 75, 76, 77, 78, 79, 80, 82, 89, 98}       # programs a bare sine gets taken for


def impurity(s):
    """dB of everything but the strongest partial in the loop of a sample, or None"""
    if not s.loop or s.loop[1] - s.loop[0] < 8: return None
    y = np.asarray(s.pcm, float)[s.loop[0]:s.loop[1]]; y = np.tile(y, int(np.ceil(16384 / len(y))))[:max(16384, min(32768, len(y)))]; y = y - y.mean()
    X = np.abs(np.fft.rfft(y * np.blackman(len(y)))) ** 2
    if X.sum() <= 0: return None
    i = int(X.argmax()); t = X.sum(); X[max(0, i - 4):i + 5] = 0
    return float(10 * np.log10(X.sum() / t + 1e-12))


def holds(ins):
    """starts at once, stays level while the key is down and stops soon after it"""
    return all(z.gens.get('attackVolEnv', -12000) < -7000 and z.gens.get('sustainVolEnv', 0) < 20 for z in ins.zones)


def sines(out, shard, sl_p, inst_dir, cls_dir, sets_dir, human_p):
    import build, drumear
    a, n = map(int, shard.split('/')); mk = build.Maker(build.Sources(sets_dir), inst_dir); R = {}; seen = set()
    for gi, g in enumerate(drumear._games(sl_p, inst_dir, cls_dir)):
        for iid, r in g['I'].items() if gi % n == a else ():
            c = g['C'].get(iid); k = (gi, tuple(str(z.get('src')) for z in r.get('zones') or []))
            if r['kind'] == 'drum' or not c or not c.get('logp') or r['quality'].get('psg') or not r['quality'].get('looped') or k in seen: continue
            seen.add(k)
            if not set(np.argsort(-np.array(c['logp'], float))[:6].tolist()) & PLAIN: continue
            try: ins = mk.make(g['slug'], r, 'x')
            except Exception: continue
            v = [impurity(z.sample) for z in ins.zones] if ins is not None else [None]
            if None not in v and max(v) < -30 and holds(ins): R[f"{g['slug']}|{iid}"] = round(max(v), 1)
    json.dump(R, open(out, 'w'), indent=0); print(len(seen), 'looped instruments,', len(R), 'close to a sine, the purest', sorted(R.items(), key=lambda t: t[1])[:3])


def pinned(games, cand, make, cast_dir):
    """{(bank, program): index of the candidate}"""
    import glob
    out = {}; P = {}
    for f in glob.glob(os.path.join(cast_dir, 'sine_*.json')): P.update(json.load(open(f)))
    sq = [j for j, c in enumerate(cand) if len(c['r'].get('zones') or []) == 1 and tuple(c['r']['zones'][0].get('src') or ()) == ('sq', 3)]
    for j in sorted(sq, key=lambda j: -cand[j]['r']['notes']):
        ins = make(cand[j], 'Square')
        if ins is not None and holds(ins): out[(1, 80)] = j; break
    si = [(P[k], -c['r']['notes'], j) for j, c in enumerate(cand) for k in [f"{games[c['g']]['slug']}|{c['id']}"] if k in P]
    if si: out[(8, 80)] = min(si)[2]
    return out


if __name__ == '__main__': {'sines': sines}[sys.argv[1]](*sys.argv[2:])
