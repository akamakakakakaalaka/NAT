"""Showcase render of the hypothetical GAX + PSG bank engine for one song.

import os; ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
The PCM half is the game's own GAX engine on the mGBA core, with the samples the PSG bank takes over
silenced in the ROM. The PSG half (2 squares + noise) is a Game Boy APU model driven frame by frame with
GHX-style instrument settings:
  * pitch: the GAX note + the instrument's measured tuning, quantised to the 11-bit GB frequency register;
  * volume: the GAX instrument envelope and note volume, quantised to 4-bit levels;
  * duty: the duty of the pulse sample the part used; noise: an NR43 clock picked from the sample's spectrum.
GHX additions on top (by GAX era):
  * A, 2.0x:  GHX Ver.01206t core: NR12-style linear decay, octave-blip lead attack, delayed vibrato,
              echo of the lead on the free square at attenuation 1/4;
  * B, 2.1x+: PSG volume follows GAX envelope points (sustain/loop) instead of the NR12 decay;
  * C, 3.0x:  per-row instrument tables: duty macro (12.5 % attack, then the part's duty);
  * D, 3.05:  per-channel stereo (echo square right, lead centre), fine volume.
The PSG level is fitted so the moved parts are as loud as they were on PCM.

usage: showcase.py <game pkl> <song name> <era A-D> <out dir> [seconds]
"""
import sys, os, json, pickle, hashlib, struct, subprocess, tempfile, shutil, glob, collections
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
from scipy.optimize import nnls
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT + '/port/hachi_mp2k')
import classify as C
from build import read_psf, write_psf

G = ROOT + '/tools/gsf2wav'
SR = 48000; OS = 4; FPS = 16777216 / 280896


def mute_lib(lib, blobs, fill, out):
    d, tags = read_psf(lib)
    rom = bytearray(d)
    n = 0
    for b in blobs:
        if not b or len(b) < 64: continue
        i = rom.find(b, 12)
        while i >= 0:
            rom[i:i + len(b)] = bytes([fill]) * len(b); n += 1
            i = rom.find(b, i + len(b))
    write_psf(out, bytes(rom), tags)
    return n


def render(mini, secs, wav):
    subprocess.run([G, mini, wav, str(SR), '%.2f' % secs, '0'], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    x, _ = sf.read(wav)
    return x


def f0(x):
    x = x - x.mean()
    if len(x) < 512 or not x.any(): return None
    c = np.fft.irfft(np.abs(np.fft.rfft(x, 2 * len(x))) ** 2)[:len(x)]
    lo, hi = int(SR / 2000), int(SR / 30)
    k = lo + int(np.argmax(c[lo:hi]))
    return SR / k if c[k] > 0.5 * c[0] else None


def env_at(ins, t, ver):
    e = ins.get('envelope') or {}
    pts = e.get('points') or []
    if not pts: return 1.0
    P = [(p[0], (p[2] if ver == 2 and len(p) > 2 else p[1])) for p in pts]
    if t <= P[0][0]: return P[0][1] / 255
    for (t0, v0), (t1, v1) in zip(P, P[1:]):
        if t0 <= t < t1: return (v0 + (v1 - v0) * (t - t0) / max(1, t1 - t0)) / 255
    return P[-1][1] / 255


def noise_setting(blob, signed):
    x = (np.frombuffer(bytes(blob), np.int8).astype(float) if signed else np.frombuffer(bytes(blob), np.uint8).astype(float) - 128)[:4096]
    S = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
    fr = np.fft.rfftfreq(len(x), 1 / 16000)
    cen = float((S * fr).sum() / (S.sum() + 1e-9))
    want = min(262144, max(2000, 2.5 * cen * 4))
    best = min(((s, r) for s in range(14) for r in range(8)), key=lambda sr: abs(np.log((524288 / (0.5 if sr[1] == 0 else sr[1]) / 2 ** (sr[0] + 1)) / want)))
    rms = np.sqrt(np.convolve(x ** 2, np.ones(267) / 267, 'same'))[::267]      # one value per frame at 16 kHz
    rms = rms / (rms.max() + 1e-9)
    return best, rms


def synth(frames, n, chans):
    """frames: per channel list of per-frame (kind, hz or nr43, vol 0-15, duty, pan) -> stereo float at SR"""
    rate = SR * OS; spf = rate / FPS
    out = np.zeros((int(n * spf) + 1, 2))
    for ch in chans:
        phase = 0.0; lfsr = 0x7FFF; acc = 0.0; nv = 0.0
        for f in range(n):
            st = ch.get(f)
            a, b = int(f * spf), int((f + 1) * spf)
            if not st or st[2] <= 0: continue
            kind, val, vol, duty, pan = st
            L = b - a
            if kind == 'sq':
                t = phase + np.arange(L) * val / rate
                w = np.where((t % 1) < duty, 1.0, -1.0); phase = (phase + L * val / rate) % 1
            else:
                s, r = val; clk = 524288 / (0.5 if r == 0 else r) / 2 ** (s + 1)
                w = np.empty(L)
                for i in range(L):
                    acc += clk / rate
                    while acc >= 1:
                        acc -= 1; bit = (lfsr ^ (lfsr >> 1)) & 1; lfsr = (lfsr >> 1) | (bit << 14)
                    w[i] = 1.0 if not (lfsr & 1) else -1.0
            g = vol / 15
            out[a:b, 0] += w * g * (pan in ('C', 'L')); out[a:b, 1] += w * g * (pan in ('C', 'R'))
    return resample_poly(out, 1, OS, axis=0)


def main():
    pkl, name, era, outdir = sys.argv[1:5]
    secs_cap = float(sys.argv[5]) if len(sys.argv) > 5 else 75
    os.makedirs(outdir, exist_ok=True)
    g = pickle.load(open(pkl, 'rb'))
    s = next(x for x in g['songs'] if x['name'] == name)
    signed = s['ver'] == 2; fill = 0 if signed else 0x80
    kinds = {}; blobs = {}
    for u, x in s['inst'].items():
        b = (x.get('blobs') or [None])[0]
        if not b: kinds[u] = 'pcm'; continue
        sm = (x.get('samples') or [{}])[0]; ls, le = sm.get('loop_start', 0), sm.get('loop_end', 0)
        lp = (ls, le) if 0 <= ls < le <= len(b) and le - ls < len(b) else None
        k = C.classify(b, lp, signed=signed); kinds[u] = k['kind']; blobs[u] = (b, k, lp)
    moved = [u for u in kinds if kinds[u] != 'pcm']
    keep = [u for u in kinds if kinds[u] == 'pcm' and u in blobs]
    moved_b = {bytes(blobs[u][0]) for u in moved}
    keep_b = [blobs[u][0] for u in keep if bytes(blobs[u][0]) not in moved_b]
    secs = min(secs_cap, s['frames'] / FPS + 1)
    mini_src = os.path.join(os.path.dirname(g['lib']), name + '.minigsf')
    libname = os.path.basename(g['lib'])
    with tempfile.TemporaryDirectory() as td:
        res = {}
        for tag, mute in (('orig', []), ('pcm', [blobs[u][0] for u in moved]), ('solo', keep_b)):
            d = os.path.join(td, tag); os.makedirs(d)
            shutil.copy(mini_src, os.path.join(d, 'x.minigsf'))
            for extra in glob.glob(glob.escape(os.path.dirname(g['lib'])) + '/*.gsflib'):
                if os.path.basename(extra) != libname: shutil.copy(extra, d)
            mute_lib(g['lib'], mute, fill, os.path.join(d, libname))
            res[tag] = render(os.path.join(d, 'x.minigsf'), secs, os.path.join(d, 'x.wav'))
    n = int(secs * FPS)
    # ---- notes of the moved parts (same timing rules as the analysis)
    notes = []
    cur = [None] * len(s['events'])
    for c, ev in enumerate(s['events']):
        ev = [e for e in ev if e['note'] is not None]
        vol = 1.0
        for k, e in enumerate(ev):
            if e['fx'] == 12: vol = e['par'] / 255
            if e['note'] == 1: continue
            if e['ins']: cur[c] = e['ins']
            u = cur[c]
            if u not in moved: continue
            b, kk, lp = blobs[u]
            end = ev[k + 1]['frame'] if k + 1 < len(ev) else n
            if not lp: end = min(end, e['frame'] + max(2, min(90, int(len(b) / 16000 * FPS) + 1)))
            if e['frame'] >= n: continue
            notes.append(dict(c=c, u=u, kind=kinds[u], start=e['frame'], end=min(end, n), note=e['note'] + e['tr'], vol=vol))
    # ---- tuning. Per instrument from its sample: rel note + slot pitch / 128 - 12 log2(loop period);
    # the song-wide constant is fitted to the original's chroma (moved parts solo), and its octave to pYIN.
    import librosa
    solo = res['solo'].mean(1); spf = SR / FPS
    base = {}
    for u in moved:
        if kinds[u] != 'pulse': continue
        ins = s['inst'][u]; k = blobs[u][1]
        rel = (ins.get('rows') or [{}])[0].get('rel', 0) or 0
        pit = ((ins.get('samples') or [{}])[0].get('pitch', 0) or 0) / 128
        base[u] = rel + pit - 12 * np.log2(k.get('period') or 64)
    hop = 2048
    ch = librosa.feature.chroma_cqt(y=solo, sr=SR, hop_length=hop)
    T = ch.shape[1]

    def expect(K):
        M = np.zeros((12, T))
        for x in notes:
            if x['u'] not in base: continue
            pc = int(round(x['note'] + base[x['u']] + K)) % 12
            M[pc, int(x['start'] * spf / hop):int(x['end'] * spf / hop) + 1] += 1
        return M

    def score(K):
        M = expect(K)[:, :T]; m = (M.sum(0) > 0) & (ch.sum(0) > 0.5)
        if not m.any(): return 0
        A, B = M[:, m], ch[:, m]
        return float(np.mean((A * B).sum(0) / (np.linalg.norm(A, axis=0) * np.linalg.norm(B, axis=0) + 1e-9)))
    Ks = np.arange(0, 12, 0.25)
    sc = [score(K) for K in Ks]
    K = float(Ks[int(np.argmax(sc))]); chroma_fit = float(max(sc))
    # octave: compare predicted pitches with pYIN on frames where one moved pulse note sounds alone
    act = collections.Counter()
    for x in notes:
        for f in range(x['start'], x['end']): act[f] += 1
    d = []
    for x in notes[:400]:
        if x['u'] not in base or x['end'] - x['start'] < 6: continue
        fr = [f for f in range(x['start'] + 1, x['start'] + 6) if act[f] == 1]
        if len(fr) < 4: continue
        seg = solo[int(fr[0] * spf):int((fr[-1] + 1) * spf)]
        f0s, vf, _ = librosa.pyin(seg, fmin=50, fmax=2500, sr=SR, frame_length=2048)
        f0s = f0s[vf] if vf is not None else []
        if len(f0s): d.append(69 + 12 * np.log2(np.median(f0s) / 440) - (x['note'] + base[x['u']] + K))
        if len(d) >= 40: break
    octv = 12 * round(float(np.median(d)) / 12) if d else 0
    tune = {u: base[u] + K + octv for u in base}
    # ---- frame streams: 2 squares (oldest stolen), 1 noise (newest cuts)
    sqs = [dict(), dict()]; nz = dict(); busy = [-1, -1]; owner = [None, None]
    lead_u = collections.Counter(x['u'] for x in notes if x['kind'] == 'pulse').most_common(1)
    lead_u = lead_u[0][0] if lead_u else None
    sp = [e['par'] for ev in s['events'] for e in ev if e['fx'] == 15 and 0 < e['par'] < 32]
    row = sp[0] if sp else 6                                              # frames per row: the song's speed
    echo_delay = 3 * row
    pan_lead = 'C'; pan_echo = 'R' if era == 'D' else 'C'

    def level(x, t):
        u = x['u']; ins = s['inst'][u]
        e = env_at(ins, t, s['ver']) if era != 'A' else max(0.0, 1 - t / max(8, (x['end'] - x['start']) * 1.5))
        return e * x['vol']

    def hz_of(midi):
        f = 440 * 2 ** ((midi - 69) / 12)
        reg = int(round(2048 - 131072 / f)); reg = max(0, min(2047, reg))
        return 131072 / (2048 - reg)

    raw = []
    for x in sorted(notes, key=lambda x: x['start']):
        if x['kind'] == 'pulse':
            free = [i for i in range(2) if busy[i] <= x['start']]
            i = free[0] if free else min(range(2), key=lambda i: busy[i])
            busy[i] = x['end']; owner[i] = x['u']
            duty = blobs[x['u']][1].get('duty') or 0.5
            midi0 = x['note'] + tune[x['u']]
            L = x['end'] - x['start']
            for t in range(L):
                f = x['start'] + t; midi = midi0
                if x['u'] == lead_u and L >= 16:
                    if t == 0: midi += 12                                       # GHX octave-blip attack
                    if t >= 10: midi += 0.15 * np.sin(2 * np.pi * (t - 10) / 8)  # delayed vibrato
                du = 0.125 if (era in 'CD' and t < 2) else duty
                raw.append((('sq', i), f, ('sq', hz_of(midi), level(x, t), du, pan_lead)))
            if x['u'] == lead_u:                                               # echo on the free square, 1/4
                j = 1 - i
                for t in range(L):
                    f = x['start'] + echo_delay + t
                    if f < n and busy[j] <= x['start'] + echo_delay:
                        raw.append((('echo', j), f, ('sq', hz_of(midi0), level(x, t) * 0.25, duty, pan_echo)))
        else:
            b, kk, lp = blobs[x['u']]
            ns, rms = noise_setting(b, signed)
            for t in range(x['end'] - x['start']):
                r = rms[min(t, len(rms) - 1)] if t < len(rms) else 0.0
                raw.append((('nz', 0), x['start'] + t, ('nz', ns, level(x, t) * r, 0, 'C')))
    # later events on a channel overwrite earlier ones; echo only where the square is idle
    for key, f, st in raw:
        if key[0] == 'sq': sqs[key[1]][f] = st
        elif key[0] == 'nz': nz[f] = st
    for key, f, st in raw:
        if key[0] == 'echo' and f not in sqs[key[1]]: sqs[key[1]][f] = st
    # 4-bit levels, normalised per kind
    def q(chs):
        m = max([st[2] for ch in chs for st in ch.values()] + [1e-9])
        return [{f: (st[0], st[1], int(round(15 * st[2] / m)), st[3], st[4]) for f, st in ch.items()} for ch in chs]
    sqq = q(sqs); nzq = q([nz])
    A = synth(None, n, sqq); B = synth(None, n, nzq)
    L = min(len(A), len(res['solo']), len(res['pcm']), len(res['orig']))
    A, B = A[:L], B[:L]
    # align: the engine starts a note a few frames after its row; shift the PSG part to match (within 8 frames)
    h = 480; ev = lambda y: np.sqrt(np.convolve((y ** 2).mean(1), np.ones(h) / h, 'same'))[::h]
    es, ep = ev(res['solo'][:L]), ev(A + B)
    lag = max(range(-8 * 100 // 60, 8 * 100 // 60 + 1), key=lambda l: np.corrcoef(es[20:-20], np.roll(ep, l)[20:-20])[0, 1])
    A, B = np.roll(A, lag * h, 0), np.roll(B, lag * h, 0)
    w = 2048
    eng = lambda y: (y[:L // w * w].reshape(-1, w, y.shape[1]) ** 2).mean((1, 2))
    coef, _ = nnls(np.stack([eng(A), eng(B)], 1), eng(res['solo'][:L]))
    ga, gb = np.sqrt(coef)
    psg = ga * A + gb * B
    hyb = res['pcm'][:L] + psg
    pk = max(1.0, np.abs(hyb).max() / 0.99)
    base = os.path.join(outdir, '%s - %s' % (g['game'], name))
    sf.write(base + ' (original).flac', res['orig'][:L], SR)
    sf.write(base + ' (GAX+PSG, era %s).flac' % era, hyb / pk, SR)
    sf.write(base + ' (PSG bank only).flac', psg / pk, SR)
    sf.write(os.path.join(outdir, '_solo.flac'), res['solo'][:L], SR)
    e = lambda y: 20 * np.log10(y.std() + 1e-9)
    rep = dict(game=g['game'], song=name, era=era, seconds=L / SR, moved=sorted(moved), kinds={str(u): kinds[u] for u in moved},
               tune={str(u): round(v, 2) for u, v in tune.items()}, chroma_fit=chroma_fit, pyin_notes=len(d), lead=lead_u, echo_delay_frames=echo_delay,
               gains=[float(ga), float(gb)], align_ms=lag * 10, orig_db=e(res['orig'][:L]), hybrid_db=e(hyb), pcm_db=e(res['pcm'][:L]),
               solo_db=e(res['solo'][:L]), psg_db=e(psg), notes=len(notes))
    json.dump(rep, open(base + '.json', 'w'), indent=1)
    print(json.dumps({k: v for k, v in rep.items() if k not in ('kinds',)}))


if __name__ == '__main__':
    main()
