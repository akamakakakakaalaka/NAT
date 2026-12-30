"""What every GBA sound is: features for the recogniser, onsets and notes inside recordings -> ten/heard/<game>.pkl
usage: heard.py <work dir> [part of a game name]
Per instrument: x (features at its usual key, held a second), rec (hash of its recording), sec, on (onsets of the bare recording: s, strength, low, mid, high),
bp (notes the transcriber hears in the bare recording at its usual speed), steps in sounding pitch for macros."""
import os; os.environ['OPENBLAS_NUM_THREADS'] = '1'
import sys, glob, pickle, hashlib, math, numpy as np
R0 = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path[:0] = [R0 + '/gax/gm', R0 + '/gax', os.path.dirname(os.path.abspath(__file__))]
import feats as F, render as RD, gax2xm as X, pitch as P, bp, xm
from multiprocessing import Pool
SR = 22050; FPS = 59.7275


def onsets(y, sr=SR):
    """attacks in a recording: time, strength against the loudest, energy rise below 150 Hz, 250-2500 Hz, above 4 kHz"""
    hop = 110; w = 512; z = np.concatenate([np.zeros(w), y, np.zeros(w)]); n = (len(z) - w) // hop; A = np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(z, w)[::hop][:n] * np.hanning(w), axis=1)); f = np.fft.rfftfreq(w, 1 / sr)
    L = np.log1p(30 * A / (A.max() + 1e-9)); d = np.maximum(0, L[3:] - L[:-3]).sum(1); d = np.concatenate([np.zeros(3), d]); d /= d.max() + 1e-9; e = np.sqrt((A ** 2).sum(1)); e /= e.max() + 1e-9; B = [A[:, (f >= a) & (f < b)].sum(1) for a, b in ((0, 150), (250, 2500), (4000, 11000))]; B = [b / (b.max() + 1e-9) for b in B]; o = []
    for i in range(n):
        if d[i] >= .16 and d[i] == d[max(0, i - 7):i + 8].max():
            j = min(n, i + 9); a = max(0, i - 6); rise = e[i:j].max() - e[a:i + 1].min()
            if rise < .06: continue
            o.append((max(0., (i * hop - w * .5) / sr), float(e[i:j].max()), *[float(max(0, b[i:j].max() - b[a:i + 1].min())) for b in B]))
    return o


def bare(u):
    """the recording by itself at the speed of the usual key: once through (looped ones: up to the loop end)"""
    d = np.asarray(u['data'], float); d = d / 128 if abs(d).max() > 2 else d; s = u['slot']; st = min(s['start'], len(d) - 1); e = s['le'] if s['le'] > s['ls'] else len(d); d = d[st:max(st + 1, e)]; r = u['fs'] / SR
    if r > 1: k = max(1, int(round(r * 2))); h = np.hanning(k + 2)[1:-1]; d = np.convolve(d, h / h.sum(), 'same')
    return np.interp(np.arange(int(len(d) / r)) * r, np.arange(len(d)), d).astype(np.float32) if len(d) > 8 else np.zeros(8, np.float32)


def slots(u):
    """sounding pitch of each sample slot of a GAX instrument when read at pitch 0, or None -> (semitones, clearness)"""
    o = []
    for sl in u['ins']['slots']:
        if sl['data'] is None or len(sl['data']) < 24 or not np.any(sl['data']): o.append(None); continue
        fs = 16000.; f = P.fundamental(sl['data'], sl, fs); o.append((69 + 12 * math.log2(fs / f['P'] / 440) - 12 * math.log2(fs / X.rate_of(0)), f['clear']) if f['P'] else None)
    return o


def one(a):
    p, W = a; r = pickle.load(open(p, 'rb')); out = {}; seen = {}
    for k, u in r['inst'].items():
        if u['h'] in seen: out[k] = out[seen[u['h']]]; continue
        seen[u['h']] = k; f0 = u['hz'] if u['clear'] > .6 and u['hz'] and 25 < u['hz'] < 6000 else 0
        if u['ins'] is not None: y = RD.play(u['ins'], u['med'], 96, 60, SR)
        else: y = np.asarray(u['clip'], np.float32)
        if len(y) < 200 or abs(y).max() < 1e-4: continue
        b = bare(u); sec = len(b) / SR; s = u['slot']; d = np.asarray(u['data']); rec = hashlib.sha1(d.tobytes() + repr((s['ls'], s['le'], s['start'])).encode()).hexdigest()[:12]
        q = dict(x=F.feats(y, f0), rec=rec, sec=sec, loop=s['le'] > s['ls'], on=onsets(b) if sec > .12 else [], bp=[], sl=slots(u) if u['ins'] is not None else None, peak=float(abs(b).max()))
        if sec > .22 and abs(b).max() > 1e-3: q['bp'] = [tuple(float(z) for z in n) for n in bp.notes(np.concatenate([b, np.zeros(4000, np.float32)]) / abs(b).max() * .7, SR, on=.45)]
        out[k] = q
    pickle.dump(out, open(W + '/ten/heard/' + os.path.basename(p), 'wb'), 4); return os.path.basename(p), len(out)


if __name__ == '__main__':
    W = sys.argv[1]; os.makedirs(W + '/ten/heard', exist_ok=True); L = sorted(glob.glob(W + '/gba/*.pkl')); L = [p for p in L if len(sys.argv) < 3 or sys.argv[2] in p]; L = [p for p in L if len(sys.argv) > 2 or not os.path.exists(W + '/ten/heard/' + os.path.basename(p))]
    with Pool(3) as q:
        for x in q.imap_unordered(one, [(p, W) for p in L]): print(*x, flush=True)
