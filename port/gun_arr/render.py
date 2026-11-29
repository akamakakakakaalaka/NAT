"""Render the arrangement (FLAC: intro + 2 loops + fade, from the tags) and score it against the original:
aligned chroma similarity over the first 60 s and a shuffled baseline (key agreement only).
usage: render.py <out dir> <src set dir> [--no-flac] [only indexes]"""
import sys, os, json, subprocess, wave
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
G2W = os.path.join(HERE, '..', '..', 'tools', 'gsf2wav')
SR = 32768; FPS = 59.7275


def rd(p):
    w = wave.open(p); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(float)
    return a.mean(1)


def chroma(y, sr=SR, n=8192, hop=2048):
    win = np.hanning(n); f = np.fft.rfftfreq(n, 1 / sr)
    ok = (f > 55) & (f < 4200)
    pc = np.round(12 * np.log2(f[ok] / 440.0) + 69).astype(int) % 12
    M = np.zeros((12, ok.sum())); M[pc, np.arange(ok.sum())] = 1
    frames = []
    for i in range(0, max(1, len(y) - n), hop):
        S = np.abs(np.fft.rfft(y[i:i + n] * win))[ok]
        frames.append(M @ (S ** 2))
    C = np.sqrt(np.array(frames).T)
    C = C / (C.sum(0, keepdims=True) + 1e-9)
    C = C - C.mean(0, keepdims=True)              # centred: cosine measures the pitch-class shape only
    return C / (np.linalg.norm(C, axis=0, keepdims=True) + 1e-9)


def onset(y):
    """first audible sample"""
    e = np.abs(y); thr = max(e.max() * 0.02, 50)
    return int(np.argmax(e > thr))


def score(orig, arr, seconds=60, hop=2048):
    a0, b0 = onset(orig), onset(arr)
    x = orig[a0:a0 + seconds * SR]; y = arr[b0:b0 + seconds * SR]
    A, B = chroma(x), chroma(y); n = min(A.shape[1], B.shape[1])
    best = None
    for lag in range(-6, 7):
        if lag >= 0: p, q = A[:, lag:n], B[:, :n - lag]
        else: p, q = A[:, :n + lag], B[:, -lag:n]
        s = float((p * q).sum(0).mean())
        if best is None or s > best[0]: best = (s, lag, p, q)
    s, lag, p, q = best
    base = float(np.mean([(np.roll(p, k, 1) * q).sum(0).mean() for k in (37, 91, 173)]))
    rms = lambda z: 20 * np.log10(np.sqrt((z ** 2).mean()) + 1e-9)
    return dict(sim=round(s, 3), baseline=round(base, 3), lag_ms=round(lag * hop / SR * 1000),
                rms_orig_db=round(rms(x), 1), rms_arr_db=round(rms(y), 1))


def main():
    out, src = sys.argv[1], sys.argv[2]
    flac = '--no-flac' not in sys.argv
    only = [int(x) for x in sys.argv[3:] if x.isdigit()]
    meta = json.load(open(os.path.join(out, 'arrangement.json')))
    wd = os.path.join(out, 'wav'); fd = os.path.join(out, 'flac'); os.makedirs(wd, exist_ok=True); os.makedirs(fd, exist_ok=True)
    res = []
    for i, m in enumerate(meta):
        if only and i not in only: continue
        g = os.path.join(out, 'gsf', m['minigsf'])
        aw = os.path.join(wd, f'{i:02d}_arr.wav'); ow = os.path.join(wd, f'{i:02d}_orig.wav')
        subprocess.run([G2W, g, aw, str(SR)], check=True, stdout=subprocess.DEVNULL)
        cmp_s = min(60, m['length'])
        subprocess.run([G2W, os.path.join(src, m['file']), ow, str(SR), f"{m['t0'] / FPS + cmp_s + 2:.2f}", '0'], check=True, stdout=subprocess.DEVNULL)
        r = score(rd(ow), rd(aw), int(cmp_s)); r['title'] = m['title']; res.append(r)
        print(i, r, flush=True)
        if flac:
            fn = os.path.join(fd, os.path.splitext(m['minigsf'])[0] + '.flac')
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', aw, '-metadata', f"title={m['title']}",
                            '-metadata', f"track={i + 1}", fn], check=True)
        os.remove(ow)
    json.dump(res, open(os.path.join(out, 'scores.json'), 'w'), indent=1)
    if res:
        print('mean sim', round(np.mean([r['sim'] for r in res]), 3), 'baseline', round(np.mean([r['baseline'] for r in res]), 3))


if __name__ == '__main__':
    main()
