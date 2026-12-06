"""Classify a game's percussion instruments (kick / snare / hat / cymbal / tom / perc) from the sound at the rate the
composer plays it and from where the composer puts it in the bar."""
import sys, pickle, json, collections, numpy as np
sys.path.insert(0, '.'); import style
def centroid(x, fs):
    x = x - x.mean(); n = min(len(x), 8192); S = np.abs(np.fft.rfft(x[:n] * np.hanning(n))) ** 2; f = np.fft.rfftfreq(n, 1 / fs)
    return float((S * f).sum() / max(S.sum(), 1e-12))
def classify_game(P, T, PT, game):
    G = P[game]; pos = collections.defaultdict(collections.Counter); cnt = collections.Counter(); rows_used = collections.Counter()
    for s in G['songs']:
        R = s['rows']; seen = set()
        for c, pats in enumerate(s['chans']):
            for pi, p in enumerate(pats):
                for r in (p['rows'] or []):
                    if r[1] == 'note' and r[2] and r[2] > 1 and r[3]:
                        k = (s['instruments'], r[3]); pos[k][(pi * R + r[0]) % 16] += 1; cnt[k] += 1; seen.add(k)
        for k in seen: rows_used[k] += R * s['patterns']
    out = {}
    for k, x in G['inst'].items():
        if cnt[k] < 4: continue
        if style.tune_of(P, T, PT, game, k) is not None and not x.get('perc'): continue
        note = int(x.get('rawnote') or 48); fs, slot = style.fs_eff(x, note)
        smp = (np.frombuffer(x['blobs'][slot], np.uint8).astype(float) - 128) / 128
        if len(smp) < 32: continue
        e = np.sqrt(np.convolve((smp - smp.mean()) ** 2, np.ones(64) / 64, 'same')) + 1e-9; edb = 20 * np.log10(e / e.max()); pk = int(np.argmax(e))
        below = np.where(edb[pk:] < -30)[0]; dur = (below[0] if len(below) else len(smp) - pk) / fs
        looped = x['samples'][slot]['loop_end'] > 0
        h = pos[k]; tot = sum(h.values())
        sk = (h[0] + h[8]) / tot; ss = (h[4] + h[12]) / tot; dens = cnt[k] / max(rows_used[k], 1)
        cen = centroid(smp, fs)
        if cen > 3500 and (dur > 0.45 or looped and dur > 0.3) and dens < 0.15: cat = 'cymbal'
        elif cen > 3500 and dens >= 0.1: cat = 'hat'
        elif cen < 900 and sk >= 0.3: cat = 'kick'
        elif ss >= 0.35 and cen >= 700: cat = 'snare'
        elif cen < 900: cat = 'kick' if sk >= 0.2 else 'tom'
        elif cen > 3500: cat = 'hat'
        elif sk + ss < 0.3 and dens < 0.1: cat = 'tom' if cen < 2500 else 'perc'
        else: cat = 'snare' if cen < 4000 else 'hat'
        out[k] = dict(cat=cat, cent=round(cen), dur=round(dur, 3), sk=round(sk, 2), ss=round(ss, 2), dens=round(dens, 3), notes=cnt[k], note=note, fs=round(fs))
    return out
GS_CAT = {35: 'kick', 36: 'kick', 37: 'snare', 38: 'snare', 39: 'snare', 40: 'snare', 41: 'tom', 43: 'tom', 45: 'tom', 47: 'tom', 48: 'tom', 50: 'tom',
          42: 'hat', 44: 'hat', 46: 'hat', 49: 'cymbal', 51: 'cymbal', 52: 'cymbal', 53: 'cymbal', 55: 'cymbal', 57: 'cymbal', 59: 'cymbal',
          54: 'hat', 69: 'hat', 70: 'hat', 82: 'hat', 56: 'perc', 58: 'perc', 60: 'perc', 61: 'perc', 62: 'perc', 63: 'perc', 64: 'perc',
          65: 'perc', 66: 'perc', 67: 'perc', 68: 'perc', 71: 'perc', 72: 'perc', 73: 'perc', 74: 'perc', 75: 'perc', 76: 'perc', 77: 'perc',
          78: 'perc', 79: 'perc', 80: 'perc', 81: 'perc'}
FALLBACK = {'perc': ['perc', 'hat', 'snare'], 'tom': ['tom', 'kick', 'snare'], 'cymbal': ['cymbal', 'hat'], 'hat': ['hat', 'cymbal'], 'kick': ['kick', 'tom'], 'snare': ['snare', 'tom']}
if __name__ == '__main__':
    P = pickle.load(open('pal_all.pkl', 'rb')); T = json.load(open('probe/tune.json')); PT = pickle.load(open('pal_tune_fixed.pkl', 'rb'))
    for g in sys.argv[1:]:
        r = classify_game(P, T, PT, g)
        for k, v in sorted(r.items(), key=lambda kv: (kv[1]['cat'], -kv[1]['notes'])): print(g[:8], k[1], v)
