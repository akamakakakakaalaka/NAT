"""Groups vs every sample of given module files (extracted with modsmp), wide stretch search + deep check.
usage: python3 mod_check.py <groups,comma> <module files...>"""
import os, sys, json, subprocess, numpy as np, warnings
warnings.filterwarnings('ignore'); sys.path.insert(0, '.'); sys.path.insert(0, '../ms')
import match, deep
from kit_check_lib import ncc_abs
gs = [int(x) for x in sys.argv[1].split(',')]; top = int(os.environ.get('TOP', 6))
cands = []
for f in sys.argv[2:]:
    b = subprocess.run(['./modsmp', f], capture_output=True, timeout=120).stdout; o = 0
    while o < len(b):
        e = b.index(b'\n', o); name, ln, c5, flg, lps, lpe = b[o:e].decode('latin1').split('\t'); ln = int(ln); o = e + 1
        x = np.frombuffer(b[o:o + 4 * ln], np.float32).astype(float); o += 4 * ln
        if len(x) >= 64: cands.append((os.path.basename(f)[13:], name.strip(), float(c5) or 8363, x - x.mean()))
print(len(cands), 'module samples', flush=True)
for T in [T for T in match.TARGETS if T.i in gs]:
    t = deep.highpass(T.x[:min(len(T.x), 4096)], 0.15); sc = []
    for ci, (mf, nm, r, x) in enumerate(cands):
        base = T.rate / r; best = (-1, base, 0)
        def at(c):
            s = base * 2 ** (c / 1200); y = match.stretch(x[:int((len(t) + 2048) / s) + 64], s)
            if len(y) < 64: return -1, s
            return ncc_abs(t, deep.highpass(y, 0.15), min(len(y), 2048)), s
        for c in range(-3600, 3601, 100):
            v, s = at(c)
            if v > best[0]: best = (v, s, c)
        c0 = best[2]
        for c in range(c0 - 75, c0 + 76, 25):
            v, s = at(c)
            if v > best[0]: best = (v, s, c)
        sc.append((best[0], best[1], ci))
    sc.sort(reverse=True)
    for v, s, ci in sc[:top]:
        mf, nm, r, x = cands[ci]
        try: o, _ = deep.compare(T, x, s, None)
        except Exception as e: print('ERR', repr(e)[:60]); continue
        print(T.i, T.name, '|', mf, '|', nm, '|', round(v, 3), round(s, 3), o['detail'], o['cover'], '|', o['verdict'][:55], flush=True)
