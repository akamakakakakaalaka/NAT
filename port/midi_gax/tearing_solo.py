"""Rebuild a decoded GAX song through gaxwrite + a copied bank, render each channel solo: the composer's own channel balance."""
import sys, os, json, pickle, glob, subprocess, numpy as np, soundfile as sf
sys.path[:0] = ['.', '/home/user/NAT/port/gax_restyle', '/home/user/NAT/port/ghx_gax']
import hostlib, gaxwrite as W
game, fname, work = sys.argv[1], sys.argv[2], sys.argv[3]
P = pickle.load(open('pal_all.pkl', 'rb')); cg = {g[0]: g for g in json.load(open('composer_games.json'))}
G = P[game]; s0 = next(s for s in G['songs'] if s['file'] == fname); iset = s0['instruments']
d = next(pickle.load(open(f, 'rb')) for f in glob.glob('../gaxsim/data/*.pkl') if pickle.load(open(f, 'rb'))['name'] == game)
s = next(x for x in d['songs'] if x['file'] == fname)
lib = cg[game][2]; mini = os.path.join(os.path.dirname(lib), fname)
R = s['rows']; nch = len(s['chans'])
def build(solo):
    S = W.Song(nch, R); bank = hostlib.Bank(); idx = {}
    for c, pats in enumerate(s['chans']):
        last = None
        for pi, p in enumerate(pats):
            for r in (p['rows'] or []):
                row, kind, note, ins, fx, par = r
                keep = solo is None or c == solo or fx in (7, 15)
                if not keep: continue
                if solo is not None and c != solo: S.put(c, pi * R + row, None, 0, fx, par); continue
                if kind == 'note' and note and note > 1:
                    if ins == 0: ins = last
                    last = ins
                    if ins not in idx:
                        x = G['inst'][(iset, ins)]; idx[ins] = bank.instrument(x['raw'], x['raw_env'], x['raw_rows'], x['blobs'])
                    S.put(c, pi * R + row, note + p['transpose'], idx[ins], fx, par)
                elif kind == 'note' and note == 1: S.put(c, pi * R + row, 1, 0, fx, par)
                else: S.put(c, pi * R + row, None, 0, fx, par)
    S.length = R * s['patterns']; return S, bank
secs = float(sys.argv[4]) if len(sys.argv) > 4 else 40
for solo in [None] + list(range(nch)):
    S, bank = build(solo); w = f'{work}/{"all" if solo is None else solo}'
    hostlib.write_set(w, lib, mini, [('p', S, dict(rate=s0['rate'], volume=s0['volume'], loop_pattern=0), {'title': 'p'}, bank)], lib_name='p.gsflib')
    subprocess.run(['/home/user/NAT/tools/gsf2wav', f'{w}/p.minigsf', f'{w}.wav', '32768', str(secs), '0'], check=True, capture_output=True)
    y, sr = sf.read(f'{w}.wav'); y = y.mean(1) if y.ndim > 1 else y
    print('all' if solo is None else solo, 'rms dB %.1f' % (10 * np.log10(np.mean(y ** 2) + 1e-12)), 'peak %.2f' % np.abs(y).max(), flush=True)
