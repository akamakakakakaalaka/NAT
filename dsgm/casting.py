"""Audition the shortlist's instruments for every GM program: the best-looking distinct candidates are tuned (verify.py),
play the program's phrase (ear.py) and are embedded by the independent listener. build.py picks from the result.
usage: casting.py drums <shortlist.json> <inst dir> <cls dir> <sets dir> <human.json> <ref_profile.json> <out.json> <gm.sf2>...
       casting.py rate <shortlist.json> <inst dir> <cls dir> <sets dir> <human.json> <cast dir> [shard/shards] [number of the first shard]
       casting.py solo <shortlist.json> <inst dir> <cls dir> <sets dir> <human.json> <cast dir> <gm.sf2>...      one player or a section?
       casting.py <shortlist.json> <inst dir> <cls dir> <sets dir> <human.json> <out prefix> [shard/shards] [per program] [programs, 0-111] [number of the first shard] [cast dir: skip what it holds]"""
import os, sys, json, hashlib, tempfile, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'port', 'kceo_sf'))
import build, gm, ear, sf2, verify
ALSO = {110: (40, 41), 84: (29, 30, 81, 80), 111: (68, 69, 109)}      # programs DS games hardly have: hear their neighbours' too
CHIP = {80, 81, 38, 39, 87, 103}                          # programs a bare wave cycle is right for


def distinct(r):
    f = r.get('features') or {}
    return hashlib.md5(json.dumps([[k, [round(x, 1) for x in (v['v'] if v else [])][:24]] for k, v in sorted(f.items())]).encode()).hexdigest()


def pool(sl_p, inst_dir, cls_dir, human_p, per=45, progs=range(112)):
    """[(program, game index, slug, instrument id, record)], best first within a program"""
    SL = json.load(open(sl_p)); HU = json.load(open(human_p)) if os.path.exists(human_p) else {}; rows = {}
    for gi, e in enumerate(SL):
        g = build.load_game(e, inst_dir, cls_dir)
        if not g: continue
        s, I, C = g
        for i, r in I.items():
            c = C.get(i)
            if r['kind'] == 'drum' or not c or 'logp' not in c: continue
            lp = np.asarray(c['logp'], float); post = np.exp(lp - lp.max()); post /= post.sum(); hu = np.zeros(128)
            for k, n in ((HU.get(s, {}).get(str(i), {}) or {}).get('mel') or {}).items(): hu[int(k)] += n
            if hu.sum(): hu /= hu.sum()
            key = (s, distinct(r))
            if key in rows: rows[key]['hu'] = np.maximum(rows[key]['hu'], hu); continue
            fam = post.reshape(16, 8).sum(1); rows[key] = dict(gi=gi, s=s, i=i, r=r, post=post, fam=fam, hu=hu)
    R = list(rows.values()); out = []
    for p in progs:
        sc = []
        for x in R:
            if x['post'][p] < 0.02 and x['hu'][p] == 0 and x['fam'][p // 8] < 0.25: continue
            rec, cyc = build.recording(x['r'], ear.centre(p))
            if cyc and p not in CHIP: continue
            sc.append((0.6 * x['post'][p] + 0.2 * x['fam'][p // 8] + 0.6 * rec + 0.8 * x['hu'][p], x))
        sc.sort(key=lambda t: -t[0]); n = {}
        for v, x in sc:                                    # no more than 6 from one game
            if n.get(x['gi'], 0) >= 6: continue
            n[x['gi']] = n.get(x['gi'], 0) + 1; out.append((p, x))
            if sum(n.values()) >= per: break
    return out


def scores(cast_dir):
    """{(program, slug, instrument id): how well the listener takes it for that program}. 0 = no more like it than the
    average other program on the reference fonts, 1 = as alike as good GM fonts are to each other; minus a little for every
    program it sounds more like"""
    import glob
    fs = sorted(f for f in glob.glob(os.path.join(cast_dir, 'm_*.npz')) if '.tmp.' not in f); rp = os.path.join(cast_dir, 'ear_refs.npz')
    if not fs or not os.path.exists(rp): return {}
    R = np.load(rp); E = R['E'].astype(np.float64); T = R['T'].astype(np.float64); n = len(E); out = {}
    P = np.mean([E[a] @ E[b].T for a in range(n) for b in range(n) if a != b], 0)      # reference fonts against each other
    bg = P.mean(0); agree = np.diag(P); tb = np.mean([e @ T.T for e in E], 0); tself, tbg = np.diag(tb), tb.mean(0)
    for f in fs:
        z_ = np.load(f); ids = json.loads(str(z_['ids'])); X = z_['E'].astype(np.float64); X /= np.linalg.norm(X, axis=1, keepdims=True)
        M = np.mean([X @ e.T for e in E], 0) - bg; W = X @ T.T - tbg
        jobs = [(p, s, i, m, w, 0.0) for (p, s, i), m, w in zip(ids, M, W)]
        jobs += [(q, s, i, m, w, 0.05) for (p, s, i), m, w in zip(ids, M, W) for q, src in ALSO.items() if p in src]
        for p, s, i, m, w, less in jobs:
            if less and (p, s, i) in out: continue
            rank = int((m > m[p]).sum()); t = float(np.clip(w[p] / max(0.03, tself[p] - tbg[p]), -1, 1.5))
            sim = float(m[p] / max(0.05, agree[p] - bg[p])); sat = min(sim, 1.05) + 0.15 * max(0.0, sim - 1.05)     # alike enough
            out[(p, s, i)] = dict(sim=sim, rank=rank, words=t, score=float(sat + 0.1 * t - 0.4 * min(1.0, rank / 30) - less))
    return out


def heard(cast_dir):
    """what earlier runs auditioned already: {(program, slug, instrument id)}"""
    import glob
    return {(int(p), s, int(i)) for f in glob.glob(os.path.join(cast_dir, 'm_*.npz')) if '.tmp.' not in f for p, s, i in json.loads(str(np.load(f)['ids']))}


def finalists(S, meta, n=8):
    """the best n of each program by the listener and by how much of a recording they are"""
    by = {}
    for (p, s, i), v in S.items():
        if (s, i) in meta: by.setdefault(p, []).append((1.2 * v['score'] + 0.45 * build.recording(meta[(s, i)]['r'], ear.centre(p))[0], s, i))
    return [(p, meta[(s, i)]) for p in sorted(by) for _, s, i in sorted(by[p], key=lambda t: -t[0])[:n]]


def rate(sl_p, inst_dir, cls_dir, sets_dir, human_p, cast_dir, shard='0/1', first='0', also=''):
    """the finalists rated for how good they sound (Audiobox Aesthetics: content enjoyment, production quality); the ones
    rated by an earlier run are skipped. `also`: build.py's ..._finalists.json, the sounds it was choosing between"""
    import glob
    a, n = map(int, shard.split('/')); meta = {(x['s'], int(x['i'])): x for _, x in pool(sl_p, inst_dir, cls_dir, human_p, 60, range(128))}
    done = {k for f in glob.glob(os.path.join(cast_dir, 'rate_*.json')) for k in json.load(open(f))}
    F = [(p, x) for p, x in finalists(scores(cast_dir), meta) if f"{p}|{x['s']}|{x['i']}" not in done]
    if also: F += [(p, meta[(s, i)]) for p, s, i in json.load(open(also)) if (s, i) in meta and f"{p}|{s}|{i}" not in done | {f"{q}|{x['s']}|{x['i']}" for q, x in F}]
    F = [x for k, x in enumerate(F) if (k // 32) % n == a]; mk = build.Maker(build.Sources(sets_dir), inst_dir); A = ear.Aesthetics(1); out = {}; w = tempfile.mkdtemp()
    try:
        for x in range(0, len(F), 32):
            ps, m = instruments(mk, F[x:x + 32], w); f = os.path.join(w, 'a.sf2'); sf2.write(f, ps, 'a')
            for (p, c), r in zip(m, A(ear.render(f, [(q.bank, q.program, q.program) for q in ps], w))): out[f"{p}|{c['s']}|{c['i']}"] = [round(float(r['CE']), 3), round(float(r['PQ']), 3)]
            print(len(out), 'of', len(F), flush=True); json.dump(out, open(os.path.join(cast_dir, f'rate_{a + int(first)}.part'), 'w'))
        if F: os.replace(os.path.join(cast_dir, f'rate_{a + int(first)}.part'), os.path.join(cast_dir, f'rate_{a + int(first)}.json'))
    finally: shutil.rmtree(w, ignore_errors=True)


def gm_ratings(cast_dir, *fonts):
    """how the same phrases rate on good GM fonts: {program: enjoyment}, kept as gm_ratings.json"""
    A = ear.Aesthetics(1); n = range(120); r = [[float(x['CE']) for x in A(ear.render(f, [(0, p, p) for p in n]))] for f in fonts]
    json.dump({str(p): round(float(np.mean([q[p] for q in r])), 3) for p in n}, open(os.path.join(cast_dir, 'gm_ratings.json'), 'w'))


def ratings(cast_dir, over=0.3):
    """{(program, slug, id): enjoyment relative to the program's finalists' median}. Enjoyment counts up to what good GM
    fonts reach on that program (+ `over`): guitar harmonics or a goblin pad are not meant to please, and past that level
    being the right instrument matters more"""
    import glob
    R = {}; gp = os.path.join(cast_dir, 'gm_ratings.json'); G = json.load(open(gp)) if os.path.exists(gp) else {}
    for f in sorted(glob.glob(os.path.join(cast_dir, 'rate_*.json'))):
        for k, v in json.load(open(f)).items(): p, s, i = k.split('|'); R[(int(p), s, int(i))] = min(v[0], G.get(p, 99) + over)
    med = {p: float(np.median([v for k, v in R.items() if k[0] == p])) for p in {k[0] for k in R}}
    R = {k: v - med[k[0]] for k, v in R.items()}; by = {}
    for f in sorted(f for f in glob.glob(os.path.join(cast_dir, 'm_*.npz')) if '.tmp.' not in f):
        z_ = np.load(f); X = z_['E'].astype(np.float32); X /= np.linalg.norm(X, axis=1, keepdims=True)
        for (p, s, i), x in zip(json.loads(str(z_['ids'])), X): by.setdefault(int(p), {})[(int(p), s, int(i))] = x
    for p, L in by.items():                                            # the same sound out of another game's bank rates the same
        ok = [k for k in L if k in R]; no = [k for k in L if k not in R]
        if not ok or not no: continue
        M = np.array([L[k] for k in no]) @ np.array([L[k] for k in ok]).T
        for k, m in zip(no, M):
            if m.max() > 0.99: R[k] = R[ok[int(m.argmax())]]
    return R


RIVAL = {6: range(0, 6), 22: (21, 23)}                                 # a harpsichord must not pass for a piano, nor a harmonica for an accordion


def rivals(cast_dir):
    """{(program, slug, id): bonus or malus} for the programs of RIVAL: how much more a sound is like its own program than like
    the nearest rival, against the same margin of good GM fonts"""
    import glob
    rp = os.path.join(cast_dir, 'ear_refs.npz')
    if not os.path.exists(rp): return {}
    E = np.load(rp)['E'].astype(np.float64); n = len(E); G = {}; out = {}
    m = lambda x, p, R: float(np.mean([x @ e[p] for e in R]) - max(np.mean([x @ e[q] for e in R]) for q in RIVAL[p]))
    for p in RIVAL: G[p] = np.percentile([m(E[a][p], p, [E[b] for b in range(n) if b != a]) for a in range(n)], (10, 50))
    for f in glob.glob(os.path.join(cast_dir, 'm_*.npz')):
        if '.tmp.' in f: continue
        z_ = np.load(f); X = z_['E'].astype(np.float64); X /= np.linalg.norm(X, axis=1, keepdims=True)
        for (p, s, i), x in zip(json.loads(str(z_['ids'])), X):
            if p in RIVAL: v = m(x, p, E); out[(int(p), s, int(i))] = 2 * float(np.clip(v - G[p][1], -0.05, 0.1)) - 0.2 * float(np.clip((G[p][0] - v) / 0.01, 0, 1))
    return out


SOLO = (40, 41, 42, 43, 56, 57, 58, 59, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73)


def beating(x, key):
    """how much the strength of each partial wavers while the note is held: one player hardly does (about 0.005 for a GM
    trumpet), two or more a little apart beat against each other (about 0.4 for a GM brass section)"""
    from scipy.signal import butter, sosfiltfilt, hilbert
    SR = ear.SR; f0 = 440 * 2 ** ((key - 69) / 12); x = x[int(.35 * SR):int(1.45 * SR)].astype(float); out = []; w = []
    for h in range(1, 9):
        if f0 * h * 1.05 > SR / 2: break
        bw = min(f0 * .4, 40); y = sosfiltfilt(butter(2, [f0 * h - bw, f0 * h + bw], 'band', fs=SR, output='sos'), x)
        e = np.abs(hilbert(y))[2000:-2000]; t = np.arange(len(e)); out.append(np.std(e / (np.polyval(np.polyfit(t, e, 2), t) + 1e-9))); w.append(np.sqrt(np.mean(y ** 2)))
    return float(np.average(out, weights=np.array(w) + 1e-9))


def solo(sl_p, inst_dir, cls_dir, sets_dir, human_p, cast_dir, *fonts):
    """solo.json: the beating of the candidates of the solo instruments, and what GM fonts have on each program"""
    import drumear
    w = tempfile.mkdtemp(); K = (60, 67, 74); ref = {p: [] for p in SOLO}; S = scores(cast_dir); out = {}
    meta = {(x['s'], int(x['i'])): x for _, x in pool(sl_p, inst_dir, cls_dir, human_p, 60, SOLO)}; mk = build.Maker(build.Sources(sets_dir), inst_dir)
    try:
        for f in fonts:
            N = [(0, p, k, 1.6) for p in SOLO for k in K]; X = drumear.render(f, N, w)
            for i, p in enumerate(SOLO): ref[p].append(float(np.median([beating(x, k) for x, k in zip(X[3 * i:3 * i + 3], K)])))
        J = [(p, s, i) for p in SOLO for _, s, i in sorted(((v['score'], s, i) for (q, s, i), v in S.items() if q == p and (s, i) in meta), key=lambda t: -t[0])[:60]]
        for x in range(0, len(J), 100):
            ps = []; own = []
            for p, s, i in J[x:x + 100]:
                try: ins = mk.make(s, meta[(s, i)]['r'], 'x')
                except Exception: ins = None
                if ins is not None: ps.append(sf2.Preset('x', 0, len(ps), [(ins, 0, 127, {})])); own.append((p, s, i))
            build.normalise_samples(ps); f = os.path.join(w, 's.sf2'); sf2.write(f, ps, 's'); X = drumear.render(f, [(0, q, k, 1.6) for q in range(len(ps)) for k in K], w)
            for n, (p, s, i) in enumerate(own): out[f'{p}|{s}|{i}'] = round(float(np.median([beating(x_, k) for x_, k in zip(X[3 * n:3 * n + 3], K)])), 4)
            print(len(out), 'of', len(J), flush=True)
    finally: shutil.rmtree(w, ignore_errors=True)
    json.dump(dict(ref={p: [round(float(v), 4) for v in np.percentile(r, (25, 50, 75))] for p, r in ref.items()}, beat=out), open(os.path.join(cast_dir, 'solo.json'), 'w'))


def instruments(mk, cands, work):
    """tuned presets of the candidates: ([Preset], [(program, candidate)])"""
    ps, meta = [], []
    for p, c in cands:
        try: ins = mk.make(c['s'], c['r'], 'x')
        except Exception as ex: print('skip', c['s'], c['i'], repr(ex)[:80]); continue
        if ins is None: continue
        for zn in ins.zones: zn.gens.pop('pan', None)
        ps.append(sf2.Preset('x', len(ps), p, [(ins, 0, 127, {})])); meta.append((p, c))
    build.normalise_samples(ps); verify.repair(ps, work, sf2); return ps, meta


def main(sl_p, inst_dir, cls_dir, sets_dir, human_p, out, shard='0/1', per='45', progs='0-111', first='0', cast_dir=None):
    a, n = map(int, shard.split('/')); lo, hi = map(int, progs.split('-')); P = pool(sl_p, inst_dir, cls_dir, human_p, int(per), range(lo, hi + 1))
    old = heard(cast_dir) if cast_dir else set(); P = [(p, x) for p, x in P if (p, x['s'], int(x['i'])) not in old]
    if out == 'count': print(len(P), 'to audition,', len(old), 'heard before'); return
    P = [x for k, x in enumerate(P) if (k // 32) % n == a]; mk = build.Maker(build.Sources(sets_dir), inst_dir); C = ear.Clap(1); a += int(first)
    ids, E = [], []; w = tempfile.mkdtemp()
    try:
        for x in range(0, len(P), 32):
            ps, meta = instruments(mk, P[x:x + 32], w); f = os.path.join(w, 'a.sf2'); sf2.write(f, ps, 'a')
            E.append(C.audio(ear.render(f, [(q.bank, q.program, q.program) for q in ps], w)).astype(np.float16)); ids += [[p, c['s'], int(c['i'])] for p, c in meta]
            print(len(ids), 'of', len(P), flush=True)
            np.savez(f'{out}_{a}.tmp.npz', E=np.concatenate(E), ids=np.array(json.dumps(ids)))
        os.replace(f'{out}_{a}.tmp.npz', f'{out}_{a}.npz')
    finally: shutil.rmtree(w, ignore_errors=True)


def drums(sl_p, inst_dir, cls_dir, sets_dir, human_p, prof_p, out, *fonts):
    """every DS drum set that holds the core of a kit plays the groove; similarity to each GS kit of the GM fonts"""
    SL = json.load(open(sl_p)); HU = json.load(open(human_p)) if os.path.exists(human_p) else {}; RP = json.load(open(prof_p)); G = []
    for e in SL:
        g = build.load_game(e, inst_dir, cls_dir)
        if g: G.append(dict(entry=e, slug=g[0], I=g[1], C=g[2], w=1.0))
    sets = {}
    for c in build.drum_candidates(G, HU): sets.setdefault((c['g'], c['id']), []).append(c)
    rows = []; seen = set(); mk = build.Maker(build.Sources(sets_dir), inst_dir)
    for (g, i), en in sets.items():
        mp, direct = build.kit_map(en); roles = {gm.ROLE[k] for k in mp}; cov = sum(v for r, v in build.CORE.items() if r in roles)
        if not {'kick', 'snare', 'hat_closed'} <= roles or cov < 11: continue
        sig = (g, tuple(sorted((k, round(c['f0'] or 0, 1), round(max(c['role'].values()), 2)) for k, c in mp.items())))
        if sig in seen: continue
        seen.add(sig); rows.append(dict(g=g, slug=G[g]['slug'], game=G[g]['entry']['game'], id=i, cov=round(cov, 1), rate=en[0]['r']['quality']['rate'], n=len(mp), mp=mp, direct=direct))
    ps = []; w = tempfile.mkdtemp(); C = ear.Clap(2)
    try:
        for n, r in enumerate(rows):
            z = [zn for key, c in r['mp'].items() for zn in mk.drum_zones(r['slug'], c['r'], c['key'], key, RP, key in r['direct'])]
            ps.append(sf2.Preset('k', 128, n % 128, [(sf2.Instrument('k', z), 0, 127, {})]))
        build.normalise_samples(ps); E = []
        for x in range(0, len(ps), 128):
            f = os.path.join(w, 'k.sf2'); sf2.write(f, ps[x:x + 128], 'k'); E.append(C.audio(ear.render_kits(f, [q.program for q in ps[x:x + 128]], w)))
        KS = (0, 8, 16, 24, 25, 32, 40, 48); R = np.stack([C.audio(ear.render_kits(f, KS, w)) for f in fonts]); E = np.concatenate(E); S = np.mean([E @ q.T for q in R], 0)
        base = [np.round([np.mean([R[a][k] @ R[b][k] for a in range(len(R)) for b in range(len(R)) if a != b]) for k in range(len(KS))], 3).tolist()]
    finally: shutil.rmtree(w, ignore_errors=True)
    for r, s in zip(rows, S): r['sim'] = {str(k): round(float(v), 4) for k, v in zip(KS, s)}; r['keys'] = {str(k): c['key'] for k, c in r['mp'].items()}; r['direct'] = sorted(r['direct']); del r['mp'], r['g']
    json.dump(dict(kits=rows, fonts_agree=base[0]), open(out, 'w'), indent=0); print(len(rows), 'complete drum sets; GM fonts agree with each other', dict(zip(KS, base[0])))
    for k in KS: print('kit', k, [(r['game'][:26], r['cov'], round(r['sim'][str(k)], 3)) for r in sorted(rows, key=lambda r: -r['sim'][str(k)])[:5]])


if __name__ == '__main__': {'drums': drums, 'rate': rate, 'gmrate': gm_ratings, 'solo': solo}[sys.argv[1]](*sys.argv[2:]) if sys.argv[1] in ('drums', 'rate', 'gmrate', 'solo') else main(*sys.argv[1:])
