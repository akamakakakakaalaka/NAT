"""GM/GS preset and drum-key classifier, trained on the reference soundfonts' timbre features (timbre.py).

Training data, one sample per rendered note:
  melodic  every (bank, program) slot at C2 / C4 / C6. The label is the GM program of the slot: bank 0 is the GM
           tone and banks 1-127 are its GS / XG variations, which keep the program's role. A preset whose name points
           to a different GM family than its slot is dropped (bad label). Soundfonts whose bank 0 does not follow the
           GM order (the uploaded PMD EoS set) are labelled from their preset names instead.
  drums    every key 27-87 of the GS kits that keep the GM drum map (Standard, Room, Power, Electronic, TR-808, Jazz,
           Brush); the label is the key's role (kick, snare, closed hat, tom...) and, separately, the kit.
Models: a multilayer perceptron for the 128 programs, one for the drum roles and one for the kit style.
The "aggregated average" of the GS / XG soundfonts: the mean (standardised) feature vector of every GS/XG slot
(bank, program, note) over all GS/XG soundfonts, kept as class centroids. They back up the network (nearest-centroid
vote) and later pick which DS instrument best fills each GS variation tone.
usage: classify.py train <feat dir> <model dir> [--eval]
       classify.py ds <dsinstr dir> <model dir>/classifier.joblib <out dir>
"""
import sys, os, json, glob, re, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import gm

NOTES = {36: 0, 60: 1, 84: 2}
GSXG = re.compile(r'(\bgs\b|gs\d|\bxg\b|xg\d|xgm|sc-?55|sc-?88|sc-?8850|tyroland|mu-?\d+|yamaha|roland|gm2|natdr|'
                  r'sgm|charm|uber|bill90|hyper-?vsc|28mb|realistic|stain|risetriad|lightsolaris|wave ?paradise)', re.I)


def load(featdir):
    mel = collections.defaultdict(list); drm = collections.defaultdict(list); fonts = []
    for fi, f in enumerate(sorted(glob.glob(os.path.join(featdir, '*.json')))):
        d = json.load(open(f))
        if 'features' not in d: continue
        names = d.get('names') or {}
        b0 = [(k, n) for k, n in names.items() if k.startswith('0:')]
        agree = np.mean([gm.name_agrees(n, int(k.split(':')[1])) for k, n in b0]) if b0 else 1.0
        named = [k for k, n in b0 if gm.name_families(n)]
        gm_order = agree >= 0.6 or len(named) < 10
        nb = len({k.split(':')[0] for k in names if not k.startswith('128:')})
        gsxg = bool(GSXG.search(d['name'])) or nb >= 8
        fid = len(fonts)
        fonts.append(dict(name=d['name'], coll=d['coll'], gm_order=bool(gm_order), agree=float(agree), gsxg=gsxg, file=f))
        for k, x in d['features'].items():
            kind, bank, prog, note = k.split(':'); bank, prog, note = int(bank), int(prog), int(note)
            v = np.asarray(x['v'], np.float32)
            if kind == 'mel':
                nm = names.get(f'{bank}:{prog}', '')
                if gm_order:
                    if not gm.name_agrees(nm, prog): continue
                    lab = prog
                else:
                    lab = gm.name_program(nm)
                    if lab is None: continue
                if note not in NOTES: continue
                mel['X'].append(v); mel['note'].append(NOTES[note]); mel['y'].append(lab); mel['font'].append(fid)
                mel['bank'].append(bank); mel['slot'].append(prog)
            else:
                if prog not in gm.ROLE_KITS + (48, 56) or note not in gm.ROLE: continue
                drm['X'].append(v); drm['key'].append(note); drm['kit'].append(prog); drm['font'].append(fid)
    mel = {k: np.asarray(v) for k, v in mel.items()}; drm = {k: np.asarray(v) for k, v in drm.items()}
    return mel, drm, fonts


def design(X, note):
    oh = np.zeros((len(X), 3), np.float32); oh[np.arange(len(X)), note] = 1
    return np.hstack([X, oh])


def _mlp(seed=0, hidden=(384, 192)):
    from sklearn.neural_network import MLPClassifier
    return MLPClassifier(hidden_layer_sizes=hidden, alpha=1e-4, batch_size=512, learning_rate_init=1e-3,
                         max_iter=80, early_stopping=True, validation_fraction=0.08, n_iter_no_change=6, random_state=seed)


def train(featdir, mdir, evaluate=False):
    from sklearn.preprocessing import StandardScaler
    import joblib
    os.makedirs(mdir, exist_ok=True)
    mel, drm, fonts = load(featdir)
    nf = len(fonts)
    print(f'{nf} soundfonts ({sum(f["gsxg"] for f in fonts)} GS/XG, {sum(not f["gm_order"] for f in fonts)} named-only);'
          f' {len(mel["y"])} melodic notes, {len(drm["key"])} drum hits')
    sc = StandardScaler().fit(mel['X'])
    Xm = design(sc.transform(mel['X']), mel['note']); ym = mel['y']
    rep = {}
    if evaluate:                                           # generalisation to unseen soundfonts
        rng = np.random.default_rng(1)
        test_f = set(rng.choice([i for i, f in enumerate(fonts) if f['coll'] != 'ds_upload'], max(5, nf // 7), replace=False))
        test_f |= {i for i, f in enumerate(fonts) if f['coll'] == 'ds_upload'}
        tr = ~np.isin(mel['font'], list(test_f))
        m = _mlp().fit(Xm[tr], ym[tr])
        for nm, sel in (('held-out soundfonts', np.isin(mel['font'], [i for i in test_f if fonts[i]['coll'] != 'ds_upload'])),
                        ('DS soundfonts (uploads)', np.isin(mel['font'], [i for i in test_f if fonts[i]['coll'] == 'ds_upload']))):
            P = _instrument_probs(m, Xm[sel], mel['font'][sel], mel['bank'][sel], mel['slot'][sel])
            rep[nm] = _scores(P)
            print(nm, rep[nm])
    m = _mlp().fit(Xm, ym)
    # GS/XG aggregate: mean standardised vector per (bank, program, note) over the GS/XG soundfonts
    cent = collections.defaultdict(list)
    for i in np.where(np.isin(mel['font'], [i for i, f in enumerate(fonts) if f['gsxg'] and f['gm_order']]))[0]:
        cent[(int(mel['bank'][i]), int(mel['slot'][i]), int(mel['note'][i]))].append(i)
    C = {k: (Xm[v, :-3].mean(0).astype(np.float32), len(v)) for k, v in cent.items() if len(v) >= 3}
    # drums
    from sklearn.preprocessing import StandardScaler as SS
    dsel = np.isin(drm['kit'], gm.ROLE_KITS)
    sd = SS().fit(drm['X'])
    Xd = sd.transform(drm['X'])
    roles = np.array([gm.ROLE[k] for k in drm['key']])
    if evaluate:
        rng = np.random.default_rng(2)
        fs = np.unique(drm['font']); tf = set(rng.choice(fs, max(5, len(fs) // 7), replace=False))
        te = np.isin(drm['font'], list(tf)) & dsel; trd = ~np.isin(drm['font'], list(tf)) & dsel
        md = _mlp(1, (256, 128)).fit(Xd[trd], roles[trd])
        rep['drum roles (held-out)'] = dict(top1=float((md.predict(Xd[te]) == roles[te]).mean()), n=int(te.sum()))
        print('drum roles', rep['drum roles (held-out)'])
    md = _mlp(1, (256, 128)).fit(Xd[dsel], roles[dsel])
    kit_sel = np.isin(drm['kit'], (0, 8, 16, 24, 25, 32, 40, 48))
    mk = _mlp(2, (192, 96)).fit(Xd[kit_sel], drm['kit'][kit_sel])
    # drum centroids per (kit, key) for the GS kits, the drum side of the GS/XG aggregate
    dc = collections.defaultdict(list)
    for i in np.where(np.isin(drm['font'], [i for i, f in enumerate(fonts) if f['gsxg']]))[0]:
        dc[(int(drm['kit'][i]), int(drm['key'][i]))].append(i)
    DC = {k: (Xd[v].mean(0).astype(np.float32), len(v)) for k, v in dc.items() if len(v) >= 3}
    joblib.dump(dict(scaler=sc, mel=m, centroids=C, dscaler=sd, drum=md, kit=mk, dcentroids=DC, fonts=fonts, report=rep),
                os.path.join(mdir, 'classifier.joblib'), compress=3)
    json.dump(dict(fonts=fonts, report=rep, n_mel=int(len(ym)), n_drum=int(len(drm['key'])), centroids=len(C),
                   drum_centroids=len(DC)), open(os.path.join(mdir, 'classifier.json'), 'w'), indent=1)
    print('saved;', len(C), 'GS/XG slot centroids,', len(DC), 'drum centroids')


def _instrument_probs(m, X, font, bank, slot):
    """sum note log-probabilities per instrument (font, bank, slot) -> list of (true program, log-prob vector)"""
    lp = np.log(np.clip(m.predict_proba(X), 1e-6, 1))
    full = np.full((len(X), 128), np.log(1e-6), np.float32); full[:, m.classes_] = lp
    g = collections.defaultdict(list)
    for i, k in enumerate(zip(font, bank, slot)): g[k].append(i)
    return [(k[2], full[v].sum(0)) for k, v in g.items()]


def _scores(P):
    t1 = np.mean([np.argmax(p) == y for y, p in P]); t3 = np.mean([y in np.argsort(-p)[:3] for y, p in P])
    fam = np.mean([gm.family(int(np.argmax(p))) == gm.family(y) for y, p in P])
    return dict(instruments=len(P), top1=round(float(t1), 3), top3=round(float(t3), 3), family=round(float(fam), 3))


class Classifier:
    def __init__(self, path):
        import joblib
        d = joblib.load(path); self.__dict__.update(d)
        self._ck = [k for k in self.centroids if k[0] == 0]
        self._cm = {}
        for (b, p, n), (v, c) in self.centroids.items():
            if b == 0: self._cm.setdefault(n, {})[p] = v

    def programs(self, feats):
        """feats: {note: 72-vector} -> 128 log-probabilities (network + GS/XG-centroid vote)"""
        X = []; notes = []
        for n, v in feats.items():
            if n in NOTES and v is not None: X.append(v); notes.append(NOTES[n])
        if not X: return None
        Z = self.scaler.transform(np.asarray(X, np.float32))
        lp = np.log(np.clip(self.mel.predict_proba(design(Z, np.asarray(notes))), 1e-6, 1))
        out = np.full(128, np.log(1e-6) * len(X), np.float32)
        out[self.mel.classes_] = lp.sum(0)
        cv = np.zeros(128, np.float32)                       # nearest GS/XG average, softmax over distances
        for z, n in zip(Z, notes):
            cm = self._cm.get(n, {})
            if not cm: continue
            ps = np.array(list(cm)); D = np.array([np.linalg.norm(z - cm[p]) for p in ps])
            s = -D / max(1e-3, np.median(D) * 0.15); s -= s.max(); pr = np.exp(s); pr /= pr.sum()
            cv[ps] += np.log(np.clip(pr, 1e-6, 1))
            cv[np.setdiff1d(np.arange(128), ps)] += np.log(1e-6)
        return out + 0.35 * cv

    def gs_distance(self, feats, bank, prog):
        """mean distance of an instrument's notes to the GS/XG average of slot (bank, prog)"""
        ds = []
        for n, v in feats.items():
            c = self.centroids.get((bank, prog, NOTES.get(n, -1)))
            if c is None or v is None: continue
            z = self.scaler.transform(np.asarray([v], np.float32))[0]; ds.append(float(np.linalg.norm(z - c[0])))
        return float(np.mean(ds)) if ds else None

    def drum_hit(self, v):
        """one drum hit's 72-vector -> ({role: prob}, {kit: prob})"""
        z = self.dscaler.transform(np.asarray([v], np.float32))
        r = dict(zip(self.drum.classes_, self.drum.predict_proba(z)[0]))
        k = dict(zip(self.kit.classes_, self.kit.predict_proba(z)[0]))
        return r, k


def classify_ds(inst_dir, model, out_dir):
    """dsinstr.py outputs -> per set: GM program probabilities of every melodic instrument, drum role / kit style
    probabilities of every used drum-set key"""
    C = Classifier(model); os.makedirs(out_dir, exist_ok=True)
    for f in sorted(glob.glob(os.path.join(inst_dir, '*.json'))):
        o = os.path.join(out_dir, os.path.basename(f))
        if os.path.exists(o) and os.path.getmtime(o) > os.path.getmtime(f): continue
        d = json.load(open(f)); res = []
        for r in d['instruments']:
            e = dict(id=r['id'], sdat=r['sdat'], bank=r['bank'], prg=r['prg'], kind=r['kind'])
            if r['kind'] == 'drum':
                keys = {}
                for k, x in (r.get('features') or {}).items():
                    if not x: continue
                    ro, ki = C.drum_hit(x['v'])
                    keys[k] = dict(role=sorted(((float(v), str(n)) for n, v in ro.items()), reverse=True)[:3],
                                   kit={str(n): round(float(v), 3) for n, v in ki.items()}, f0=x.get('f0'))
                e['keys'] = keys
            else:
                fe = {int(n): (x['v'] if x else None) for n, x in (r.get('features') or {}).items()}
                lp = C.programs(fe)
                if lp is None: continue
                p = np.exp(lp - lp.max()); p /= p.sum()
                top = np.argsort(-p)[:5]
                e['top'] = [(int(i), round(float(p[i]), 4)) for i in top]
                fam = np.zeros(16); np.add.at(fam, np.arange(128) // 8, p); e['fam'] = [round(float(x), 4) for x in fam]
                e['logp'] = [round(float(x), 2) for x in lp]
            res.append(e)
        json.dump(dict(path=d.get('path'), title=d.get('title'), instruments=res), open(o, 'w'))
        print(os.path.basename(f)[:60], len(res), flush=True)


if __name__ == '__main__':
    a = sys.argv
    if a[1] == 'train': train(a[2], a[3], '--eval' in a)
    elif a[1] == 'ds': classify_ds(a[2], a[3], a[4])
