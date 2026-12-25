"""What every sample is: melodic program, drum key, voice or effect.
usage: identify.py hits  <alt dirs> <out.npz> [threads] [labels/ids json]     every sample that may be a drum, hit once at each pitch it is hit at
       identify.py words <out.npz>
       identify.py table <alt dir>[=<ids json>] <ear.npz> <hits.npz> <cls dir> <labels.json> <teach.joblib> <drum judge.joblib> <kit styles.npz> <words.npz> <out.json>
table: one record per different sample: p (128 program probabilities), drum (is it one, which), names people gave it, use in the games"""
import sys, os, json, glob, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'dsgm'), os.path.join(HERE, '..', 'port', 'kceo_sf'), os.path.join(HERE, '..', 'port', 'gun_arr')]
import gm


def pitches(s):
    """the semitones a sample is hit at often enough to count, most used first"""
    c = {int(k): v for k, v in s['semis'].items()}; n = sum(c.values()); return [k for k, v in sorted(c.items(), key=lambda t: -t[1])[:4] if v >= .12 * n]


def hits(dirs, out, threads='4', only=''):
    import ear, hear
    ok = {tuple(x) for x in json.load(open(only))} if only else None; T = hear.table(dirs.split(','), only=ok); J = []
    for g, k, d, s, i, sem, env in T:
        if ok is not None and (g, k) not in ok: continue
        wide = len([v for v in s['semis'].values() if v >= 2])
        if s['root'] is not None and wide > 9: continue                # played as an instrument
        J += [(g, k, d, s, env, p) for p in pitches(s)]
    C = ear.Clap(int(threads)); E = []; ids = []; Z = (None, None); buf = []
    for n, (g, k, d, s, env, p) in enumerate(J):
        if Z[0] != g: Z = (g, np.load(d + '/samples.npz'))
        x = Z[1]['s%d' % k].astype(np.float32) / 32768; y = np.zeros(int(1.75 * 48000), np.float32); h = hear.note(x, s['loop'], 2 / 3 * 2 ** (p / 12), .7 if s['loop'] is None else min(.35, max(.1, .3)), env)[:len(y) - 480]; y[480:480 + len(h)] = h
        ids.append((g, k, p)); buf.append(y)
        if len(buf) == 64 or n == len(J) - 1: E.append(C.audio(buf).astype(np.float16)); buf = []; np.savez(out, ids=json.dumps(ids), E=np.concatenate(E)); print(n + 1, 'of', len(J), flush=True)


WORDS = dict(speech=['a person speaking a word', 'a man shouting', 'a woman talking', 'a sports commentator shouting'], drum=['a drum hit', 'a snare drum', 'a cymbal', 'a hand percussion hit'],
             note=['a musical instrument playing a melody', 'a synthesizer melody', 'a string orchestra', 'a guitar'], noise=['white noise', 'an explosion', 'wind noise'], blip=['a video game sound effect', 'a cartoon sound effect', 'an electronic beep'],
             crowd=['a crowd cheering', 'applause'], animal=['an animal', 'a cat meowing', 'a dog barking', 'a bird'])


def words(out):
    import ear
    C = ear.Clap(2); np.savez(out, **{k: C.text(v) for k, v in WORDS.items()})


def table(alt_dir, earp, hitp, cls_dir, labp, teachp, judgep, stylep, wordp, out):
    import joblib, hear, teach, drumear, ear, root
    alt_dir, _, only = alt_dir.partition('='); only = {tuple(x) for x in json.load(open(only))} if only else None
    T = hear.table([alt_dir], only=only); q = np.load(earp); ids = {tuple(i): n for n, i in enumerate(json.loads(str(q['ids'])))}; P = q['P'].astype(np.float32); H = q['H'].astype(np.float32)
    for v in (P, H): v /= np.linalg.norm(v, axis=1, keepdims=True)
    M = joblib.load(teachp); NW = teach.network(alt_dir, cls_dir); nan = np.full(128, np.nan); PR = np.exp(teach.programs(M, P.astype(np.float64), np.array([NW.get(tuple(i), nan) for i in json.loads(str(q['ids']))]))); W = np.load(wordp); WS = {k: (H @ W[k].T).max(1) for k in W.files}; WS = {k: (v - v.mean()) / v.std() for k, v in WS.items()}
    h = np.load(hitp); hid = collections.defaultdict(list); hids = json.loads(str(h['ids']))
    for n, (g, k, p) in enumerate(hids): hid[(g, k)].append((p, n))
    J = drumear.judge(joblib.load(judgep), h['E']); S = np.load(stylep); R = sorted(set(gm.ROLE.values())); st = drumear._fit(np.hstack([S['E'], np.array([[2. * (x == r) for r in R] for x in S['role']])]), S['y']); top = [max(r, key=r.get) for _, r in J]
    Q = st.predict_proba(np.hstack([h['E'].astype(float), np.array([[2. * (x == r) for r in R] for x in top])])); cl = list(st.classes_)
    LAB = json.load(open(labp)); CL = {}; res = []; tau = {}; use = collections.defaultdict(list); CE = np.array([ear.centre(p) for p in range(128)], float)
    for f in glob.glob(os.path.join(alt_dir, '*', 'alt.json')):          # where else the same sample is used
        m = json.load(open(f)); g = os.path.basename(os.path.dirname(f)); tau[os.path.normpath(os.path.dirname(f))] = m.get('tau', 0.)
        for k, s in m['samples'].items(): use[(s['crc'], s['brr'])].append((g, int(k), sum(s['semis'].values())))
    Z = {}
    def wave(d, k):
        if d not in Z: Z.clear(); Z[d] = np.load(d + '/samples.npz')
        return Z[d][f's{k}'].astype(float)
    for g, k, d, s, i, sem, env in T:
        if (g, k) not in ids: continue
        if g not in CL: CL[g] = json.load(open(d + '/alt.json'))['path']
        path = CL[g]; n = ids[(g, k)]; e = PR[n]; lab = None; names = []; own = None
        for gg, kk, _ in use[(s['crc'], s['brr'])]:
            L = (LAB.get(gg) or {}).get(str(kk), [])
            for x in L:
                b, p_, nm, lo, hi = x['uses'][0]; r = round(x['root'] - x['corr'] / 100 + 12 * np.log2(32000 / x['rate']), 2); names.append([x['font'][:24], nm, x['sample'], b, p_, lo, hi, r])
                if 'OSNES' in x['font']: own = dict(bank=b, prog=p_, name=nm, root=r, keys=[u[3:5] for u in x['uses']])
            lab = lab if lab is not None else teach.label(L)
        p = e / e.sum(); r = s['root']
        if lab is not None: p *= .2; p[lab] += .8
        c_ = {int(a): v for a, v in s['semis'].items()}; km = sum(a * b for a, b in c_.items()) / sum(c_.values())
        if r is not None and s['cand']:                                 # the octave: by what the instrument is and where the game plays it
            O = [x for x in s['cand'] if abs((x[0] - r + 6) % 12 - 6) < .5 and x[1] >= .78] or [[r, 1., 0.]]; low = min(O, key=lambda x: x[2])[2]; O = [x for x in O if x[2] < low + .5 or root.odd(wave(d, k), s['loop'], x[0]) > -24]; r2 = root.choose(O, None, 0, False, km, float((p * CE).sum()), 9.)
            r = r + 12 * round((r2 - r) / 12) if r2 is not None else r
        if r is not None: r = root.settle(wave(d, k), s['loop'], r, s.get('frac'), tau.get(os.path.normpath(d), 0.), km)
        if own and own['bank'] == 0: d_ = own['root'] - (r if r is not None else 99); r = own['root'] if abs(d_ - 12 * round(d_ / 12)) > 1.5 else r + 12 * round(d_ / 12)   # the people's octave, the wave's own pitch
        dr = [dict(semi=pt, mel=round(J[x][0], 3), roles=sorted(((round(v, 3), r_) for r_, v in ((a, b / max(1e-9, 1 - J[x][0])) for a, b in J[x][1].items())), reverse=True)[:5], style={a: round(float(b), 3) for a, b in zip(cl, Q[x])}) for pt, x in sorted(hid.get((g, k), []), key=lambda t: -s['semis'].get(str(t[0]), 0))]
        res.append(dict(game=g, s=k, dir=d, path=path, crc=s['crc'], brr=s['brr'], root=r, like=s.get('like'), frac=s.get('frac'), loop=s['loop'], played_loop=s['played_loop'], env=env, inst=i['id'] if i else None, notes=sum(s['semis'].values()), semis=s['semis'], semi=round(km, 2),
                        key_lo=r + min(c_) if r is not None else None, key_hi=r + max(c_) if r is not None else None, held=i['held'] if i else None, p=[round(float(v), 4) for v in p], label=lab, own=own, names=names, drum=dr, words={a: round(float(v[n]), 2) for a, v in WS.items()}, use=use[(s['crc'], s['brr'])]))
    json.dump(res, open(out, 'w')); print(len(res), 'samples')


if __name__ == '__main__': dict(hits=hits, table=table, words=words)[sys.argv[1]](*sys.argv[2:])
