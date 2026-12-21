"""Human GM labels for DS instruments whose samples also sit in a human-made DS soundfont.

The uploaded DS soundfonts and DSoundfont Ultimate were assembled by people from DS games' own samples and put into
GM slots by ear. When an instrument extracted from one of our games plays the very same sample (length within 2 %,
waveform correlation >= MIN_CORR over its first frames, any small offset), the preset that sample sits in tells
its GM role: the slot's program when that soundfont keeps the GM order, else the program its preset name points to;
in a drum kit (bank 128), the GM drum key the sample is mapped to.

usage: samplematch.py index <index.npz> <sf2>...
       samplematch.py match <index.npz> <sets dir> <inst dir> <out.json> [workers]
"""
import sys, os, json, glob, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'port', 'kceo_sf'))
import gm

FP = 1024            # frames compared
LAG = 8              # +- offset searched (decoders differ in whether the ADPCM header sample is kept)
MIN_LEN = 256
MIN_CORR = 0.98


def _norm(x):
    x = np.asarray(x, np.float32); x = x - x.mean(); n = np.linalg.norm(x)
    return x / n if n > 1e-3 else None


def preset_samples(R):
    """{sample index: [(bank, program, preset name, key lo, key hi)]} through preset and instrument zones"""
    out = collections.defaultdict(list)
    ph = R.phdr
    for i in range(len(ph) - 1):
        name = R.nm(ph[i][0]); prog, bank = ph[i][1], ph[i][2]
        for b in range(ph[i][3], ph[i + 1][3]):
            g0, g1 = R.pbag[b][0], R.pbag[b + 1][0]
            pk = (0, 127); inst = None
            for op, amt in R.pgen[g0:g1]:
                if op == 43: pk = (amt & 0xff, amt >> 8)
                if op == 41: inst = amt
            if inst is None or inst >= len(R.inst) - 1: continue
            for ib in range(R.inst[inst][1], R.inst[inst + 1][1]):
                h0, h1 = R.ibag[ib][0], R.ibag[ib + 1][0]
                ik = (0, 127); smp = None
                for op, amt in R.igen[h0:h1]:
                    if op == 43: ik = (amt & 0xff, amt >> 8)
                    if op == 53: smp = amt
                if smp is None: continue
                lo, hi = max(pk[0], ik[0]), min(pk[1], ik[1])
                if lo <= hi: out[smp].append((bank, prog, name, lo, hi))
    return out


def font_labeller(R):
    """name -> GM program for this soundfont: slot order if its bank 0 follows GM, else the preset name"""
    b0 = [(n, p) for n, b, p in R.presets() if b == 0]
    agree = np.mean([gm.name_agrees(n, p) for n, p in b0]) if b0 else 0.0
    gm_order = agree >= 0.6
    def lab(bank, prog, name):
        if bank == 128: return None
        if gm_order and bank < 128 and gm.name_agrees(name, prog) and not gm._SKIP.search(name): return prog
        return gm.name_program(name)
    return lab, gm_order


def index(outp, paths):
    import sf2
    L = []; V = []; meta = []
    for fi, p in enumerate(paths):
        R = sf2.Reader(p); ps = preset_samples(R); lab, gm_order = font_labeller(R)
        n0 = len(L)
        for si, uses in ps.items():
            if si >= len(R.shdr) - 1: continue
            x = R.sample_pcm(si)[0]
            if len(x) < MIN_LEN: continue
            v = _norm(x[:FP + 2 * LAG]) if len(x) >= FP + 2 * LAG else _norm(np.pad(x.astype(np.float32), (0, FP + 2 * LAG - len(x))))
            if v is None: continue
            labels = []
            for bank, prog, name, lo, hi in uses:
                if bank == 128:
                    keys = [k for k in range(lo, hi + 1) if k in gm.ROLE]
                    if keys and hi - lo <= 12: labels.append(['drum', prog, keys, name])
                else:
                    p_ = lab(bank, prog, name)
                    if p_ is not None: labels.append(['mel', int(p_), bank, prog, name])
            if not labels: continue
            L.append(len(x)); V.append(v.astype(np.float16)); meta.append(dict(font=os.path.basename(p), sample=R.nm(R.shdr[si][0]), labels=labels))
        print(os.path.basename(p), 'GM order' if gm_order else 'named', len(L) - n0, 'labelled samples', flush=True)
        del R
    o = np.argsort(L)
    np.savez_compressed(outp, L=np.asarray(L)[o], V=np.asarray(V)[o])
    json.dump([meta[i] for i in o], open(outp + '.meta.json', 'w'))


class Index:
    def __init__(self, p):
        z = np.load(p); self.L = z['L']; self.V = z['V'].astype(np.float32); self.meta = json.load(open(p + '.meta.json'))

    def find(self, x):
        n = len(x)
        if n < MIN_LEN: return []
        tol = max(8, int(0.02 * n))
        a, b = np.searchsorted(self.L, n - tol), np.searchsorted(self.L, n + tol, 'right')
        if a == b: return []
        q = _norm(x[LAG:LAG + FP] if n >= FP + 2 * LAG else np.pad(x.astype(np.float32), (0, FP + 2 * LAG - n))[LAG:LAG + FP])
        if q is None: return []
        C = self.V[a:b]
        best = np.full(b - a, -1.0, np.float32)
        for lag in range(0, 2 * LAG + 1):                 # ref window [lag, lag+FP) against the query's [LAG, LAG+FP)
            seg = C[:, lag:lag + FP]; nn = np.linalg.norm(seg, axis=1) + 1e-9
            best = np.maximum(best, (seg @ q) / nn)
        return [(a + i, float(best[i])) for i in np.where(best >= MIN_CORR)[0]]


def match_set(args):
    d, ip, idx_path = args
    import sdatplay as sp
    global _IDX
    if '_IDX' not in globals() or _IDX is None: _IDX = Index(idx_path)
    rec = json.load(open(ip)); res = {}
    sdats = {}; banks = {}
    alts = {}
    for r in rec['instruments']:
        fn = r['sdat']
        if fn == 'alt':                                                # XM / emulator-trace source: its own PCM
            import alt as alt_
            ad = r['alt'] if os.path.isabs(r['alt']) or os.path.exists(r['alt']) else \
                os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(ip))), r['alt'])
            if ad not in alts: alts[ad] = alt_.Alt(ad)
            A = alts[ad]
            class _B:
                def wave(self, _k, s): return (A.pcm(s),)
            bank = _B()
            r = dict(r, zones=[dict(z, src=['pcm', None, z['src'][1]]) for z in r.get('zones', []) if z.get('src')])
        else:
            bank = None
        if bank is None and fn not in sdats:
            try: sdats[fn] = sp.load_sdat(open(os.path.join(d, fn), 'rb').read())
            except Exception: sdats[fn] = None
        if bank is None:
            if sdats[fn] is None: continue
            key = (fn, r['bank'])
            if key not in banks:
                try: banks[key] = sp.Bank(sdats[fn], r['bank'])
                except Exception: banks[key] = None
            bank = banks[key]
            if bank is None: continue
        mel = collections.Counter(); drum = collections.defaultdict(collections.Counter); hits = []
        for z in r.get('zones', []):
            src = z.get('src')
            if not src or src[0] != 'pcm': continue
            w = bank.wave(src[1], src[2])
            if w is None: continue
            for j, c in _IDX.find(w[0]):
                m = _IDX.meta[j]; hits.append((m['font'], m['sample'], round(c, 3)))
                for lab in m['labels']:
                    if lab[0] == 'mel': mel[lab[1]] += 1
                    else:
                        roles = collections.Counter(gm.ROLE[k] for k in lab[2])
                        role = roles.most_common(1)[0][0]
                        dk = str(z.get('key', 'mel'))
                        drum[dk][role] += 1
                        if r['kind'] != 'drum': mel[('drum', role)] += 0
        if mel or drum:
            res[str(r['id'])] = dict(mel={str(k): v for k, v in mel.items() if not isinstance(k, tuple)},
                                     drum={k: dict(v) for k, v in drum.items()}, hits=sorted(set(hits))[:12])
    return os.path.basename(ip)[:-5], res


def match(idx_path, setsdir, instdir, outp, workers=2):
    import concurrent.futures as cf
    jobs = []
    for ip in sorted(glob.glob(os.path.join(instdir, '*.json'))):
        d = os.path.join(setsdir, os.path.basename(ip)[:-5])
        if os.path.isdir(d) or json.load(open(ip)).get('source') == 'alt': jobs.append((d, ip, idx_path))
    out = {}
    with cf.ProcessPoolExecutor(workers) as ex:
        for i, (name, res) in enumerate(ex.map(match_set, jobs, chunksize=2)):
            out[name] = res
            if res: print(i + 1, '/', len(jobs), name[:50], len(res), 'instruments matched', flush=True)
    json.dump(out, open(outp, 'w'))
    n = sum(len(v) for v in out.values())
    print('matched instruments:', n, 'in', sum(1 for v in out.values() if v), 'sets')


if __name__ == '__main__':
    if sys.argv[1] == 'index': index(sys.argv[2], sys.argv[3:])
    else: match(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], int(sys.argv[6]) if len(sys.argv) > 6 else 2)
