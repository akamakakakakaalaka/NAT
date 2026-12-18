"""Control: compare each pitched target with a synthetic sine at its own fundamental, carrying its own amplitude envelope
(and with a plain sine). If the deep comparator calls such a tone the same recording, a font match on this target cannot
identify it (the G0040b problem). usage: SBM_ONLY=<targets> python3 sine_control.py <out.json>"""
import sys, json, numpy as np, warnings
warnings.filterwarnings('ignore'); sys.path.insert(0, '.'); sys.path.insert(0, '../ms')
import match, deep
out = {}
for T in match.TARGETS:
    if not T.p: continue
    n = len(T.x); ph = 2 * np.pi * T.p * np.arange(n)
    fr = 64; env = np.sqrt(np.convolve(T.x ** 2, np.ones(fr) / fr, 'same')) * np.sqrt(2)
    res = {}
    for name, x in (('sine_env', np.sin(ph) * env), ('sine', np.sin(ph) * 0.5)):
        best = None
        for c in (-10, 0, 10):
            try: o, _ = deep.compare(T, x, 2 ** (c / 1200), None)
            except Exception as e: continue
            if best is None or o['detail'] > best['detail']: best = o
        res[name] = dict(detail=best['detail'], verdict=best['verdict'], cover=best['cover']) if best else None
    out[T.i] = res; print(T.i, T.name, {k: (v['verdict'][:22], round(v['detail'], 3)) for k, v in res.items() if v}, flush=True)
json.dump(out, open(sys.argv[1], 'w'), indent=1, default=float)
