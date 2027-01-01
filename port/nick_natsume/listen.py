#!/usr/bin/env python3
"""listen.py <config.json> <sets dir (build.py)> <wav dir> [gsf2wav] [-j N]: renders the three sets and the songs they are modelled on, and compares the sound.

  peak, rms    of the emulated GBA's output (dBFS), clipped samples
  quiet        longest silence inside the track, in seconds
  tone         likeness of the long-term spectrum (24 bands, 60 Hz-12 kHz, dB, cosine of the centred values) to the track's model, and the mean likeness to the models of the other tracks
  beat         likeness of the pattern of onsets within the bar (low / middle / high band, 48 steps) to the model, and to the other models
  tone and beat are taken stretch by stretch, every stretch against the song it is modelled on, and averaged by length
  step         largest change of level (dB) where one model song takes over from another; -v prints every stretch
  --balance F  writes the volume settings (songs.py: v<bars>=<dB>) that keep every stretch within 1.5 dB of the DS song's own rise and fall"""
import glob, json, os, pickle, struct, subprocess, sys, warnings, wave, zlib
from concurrent.futures import ProcessPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); os.environ['OPENBLAS_NUM_THREADS'] = '1'
import numpy as np
warnings.filterwarnings('ignore')
SR = 48000


def render(job):
    exe, src, dst, sec, fade = job
    if not os.path.exists(dst): subprocess.run([exe, src, dst, str(SR)] + ([str(sec), str(fade)] if sec else []), check=True, capture_output=True)
    w = wave.open(dst); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, w.getnchannels()).astype(np.float32) / 32768; return x


def look(job):
    """(render job, frames a quarter, first bar in frames, [(start, end) of the stretches, frames]) -> the whole file's figures, and tone, beat and level of every stretch"""
    j, q, t0, cut = job; x = render(j); m = x.mean(1); pk = float(np.abs(x).max()); n = int(SR * .05); f = np.sqrt((m[:len(m) // n * n].reshape(-1, n) ** 2).mean(1)); loud = f > 10 ** (-60 / 20); on = np.flatnonzero(loud); r = 0; best = 0
    if len(on):
        for v in loud[on[0]:on[-1] + 1]: r = 0 if v else r + 1; best = max(best, r)
    N, hop = 2048, 512; W = np.hanning(N); k = np.arange(0, max(1, len(m) - N), hop); P = np.array([np.abs(np.fft.rfft(m[i:i + N] * W)) ** 2 for i in k]); fr = np.fft.rfftfreq(N, 1 / SR); ed = np.geomspace(60, 12000, 25)
    B = np.array([P[:, (fr >= a) & (fr < b)].mean(1) if ((fr >= a) & (fr < b)).any() else P[:, np.argmin(abs(fr - (a + b) / 2))] for a, b in zip(ed, ed[1:])]).T; L = np.log10(1e-6 + np.array([P[:, (fr >= a) & (fr < b)].sum(1) for a, b in ((30, 180), (180, 2000), (4000, 16000))]).T); fl = np.maximum(0, np.diff(L, axis=0)); t = (k[1:] + N / 2) / SR * 16777216 / 280896; pos = ((t - t0) / (q * 4) % 1 * 48).astype(int) % 48; G = []
    for a, b in cut or [(0, 1e9)]:
        s = (t >= a) & (t < b); s = s if s.sum() > 4 else np.ones(len(t), bool); tone = 10 * np.log10(B[1:][s].mean(0) + 1e-12); beat = np.array([[fl[s & (pos == p), c].mean() if (s & (pos == p)).any() else 0 for p in range(48)] for c in range(3)]); e = P[1:][s].sum(1); G.append(dict(tone=tone - tone.mean(), beat=(beat - beat.mean(1, keepdims=True)).ravel(), db=float(10 * np.log10(np.mean(e[e >= np.quantile(e, .2)]) + 1e-12)), n=int(s.sum())))
    return dict(peak=20 * np.log10(pk + 1e-9), clip=int((np.abs(x) >= 32767 / 32768).sum()), rms=float(20 * np.log10(np.sqrt((m ** 2).mean()) + 1e-9)), quiet=best * .05, sec=len(m) / SR, dc=float(m.mean()), cut=G)


def model(d, m, tmp):
    """a minigsf for song m.n of a reference game, made from the first one of its set"""
    import build; f = sorted(glob.glob(glob.escape(d) + '/*.minigsf'))[0]; t = os.path.join(tmp, m.game); os.makedirs(t, exist_ok=True); b = open(f, 'rb').read(); tag = lambda k: b[b.index(k) + len(k):].split(b'\n')[0].decode('latin1').strip() if k in b else None; lib = tag(b'_lib='); sk = tag(b'skip=')
    if not os.path.exists(os.path.join(t, lib)): os.symlink(os.path.join(d, lib), os.path.join(t, lib))
    p = os.path.join(t, '%d.minigsf' % m.n); r, c = struct.unpack_from('<II', b, 4); x = bytearray(zlib.decompress(b[16 + r:16 + r + c])); x[12] = m.num; build.psf(p, bytes(x), {'_lib': lib, 'length': '1:00', 'fade': '0', **({'skip': sk} if sk else {})}); return p, 60 + float(sk or 0)


def dyn(r, C):
    """the DS song's own rise and fall over the stretches (dB), from the strength of its notes"""
    ev = [(x['t'], x['e'], x['vel'] * x['vol']) for p in r.P.values() for x in p] + [(x['t'], x['t'] + 12, x['vel'] * x['vol'] * 1.2) for x in r.D]; o = []
    for _, a, b in C:
        e = np.zeros(max(1, (b - a) * 64))
        for t, u, g in ev:
            i, j = int((t - a * 192) // 3), int(-(-(u - a * 192) // 3))
            if j > 0 and i < len(e): e[max(0, i):j] += g * g
        o.append(10 * np.log10(e[e >= np.quantile(e, .2)].mean() + 1e-6))
    w = [b - a for _, a, b in C]; return np.array(o) - np.average(o, weights=w)


def main():
    import build, songs
    cfg = json.load(open(sys.argv[1])); bal = sys.argv[sys.argv.index('--balance') + 1] if '--balance' in sys.argv else None; a = [x for x in sys.argv[2:] if x[0] != '-' and x != bal]; Bal = {}; DY = {}; VO = {}; out, wav = a[0], a[1]; exe = a[2] if len(a) > 2 else os.path.join(H, '../../tools/gsf2wav'); W = build.World(cfg); jobs = []; names = []; own = {}; os.makedirs(wav, exist_ok=True); sets = {k: v['set'] for k, v in pickle.load(open(cfg['pool'], 'rb')).items()}; M = {}
    for k in W.T:
        if k not in W.ds: continue
        t = W.T[k]; f = glob.glob(glob.escape(os.path.join(out, k[:2])) + '/%02d *.minigsf' % t['no'])[0]; d = os.path.join(wav, k[:2]); os.makedirs(d, exist_ok=True); A = W.plan(k); C = []
        for x in A.sp['sec']:
            m = x['m'].game, x['m'].n
            if C and C[-1][0] == m: C[-1][2] = x['b1']
            else: C.append([m, x['b0'], x['b1']])
        own[k] = [c[0] for c in C]; ids = {(songs.model(W.MS, m).game, songs.model(W.MS, m).n): m for m in t['models']}; own[k] = [(ids[c[0]], c[1], c[2]) for c in C]; DY[k] = dyn(A.r, own[k]); VO[k] = [next(x.get('vol', 0) for x in A.sp['sec'] if x['b0'] == c[1]) for c in C]; names.append(('song', k)); bar = lambda b: (b * 192 + A.r.lead) / 48 * A.q + 3; jobs.append(((exe, f, os.path.join(d, os.path.basename(f)[:-8] + '.wav'), 0, 0), A.q, A.r.lead / 48 * A.q if hasattr(A, 'r') else 0, [(bar(c[1]), bar(c[2])) for c in C]))
        for m in t['models']:
            if m in M: continue
            x = songs.model(W.MS, m)
            if not glob.glob(glob.escape(sets[x.game]) + '/*.minigsf'): continue                                        # a game at hand as an image only: tools/rip_natsume.py makes a set of it
            M[m] = x; names.append(('model', m)); p, sec = model(sets[x.game], x, os.path.join(wav, 'models')); jobs.append(((exe, p, os.path.join(wav, 'models', m + '.wav'), sec, 0), x.fq, 0, None))
    with ProcessPoolExecutor(4) as ex: R = dict(zip(names, ex.map(look, jobs)))
    cos = lambda a, b: float((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum() + 1e-12)); turn = lambda a, b: max(cos(np.roll(a.reshape(3, 48), i, 1), b.reshape(3, 48)) for i in range(48)); Z = []      # games start their music after different delays, so the bars are laid over each other first
    for (c, k), r in R.items():
        if c != 'song': continue
        O = own[k]; G = r['cut']; w = np.array([g['n'] for g in G], float); f = lambda key, fn: float(np.nansum([a * (fn(g[key], R[('model', o[0])]['cut'][0][key]) if o[0] in M else np.nan) for a, g, o in zip(w, G, O)]) / w.sum()); oth = [R[('model', m)]['cut'][0] for m in M if m not in W.T[k]['models']]; h = lambda key, fn: float(np.average([np.mean([fn(g[key], o[key]) for o in oth]) for g in G], weights=w)); mine = [R[('model', m)]['rms'] for m in W.T[k]['models'] if m in M]; st = [b['db'] - a['db'] for a, b in zip(G, G[1:])]
        z = dict(tone=f('tone', cos), tone0=h('tone', cos), beat=f('beat', turn), beat0=h('beat', turn), d=r['rms'] - np.mean(mine), step=max((abs(x) for x in st), default=0)); Z.append(z)
        print('%-10s %-34s %-22s %5.0f s peak %5.1f clip %d rms %5.1f (models %+5.1f) quiet %.2f  tone %.2f (others %.2f)  beat %.2f (others %.2f)  step %.1f' % (k, W.T[k]['title'][:34], ' '.join(W.T[k]['models']), r['sec'], r['peak'], r['clip'], r['rms'], z['d'], r['quiet'], z['tone'], z['tone0'], z['beat'], z['beat0'], z['step']))
        lv = np.array([g['db'] for g in G]); lv -= np.average(lv, weights=w); new = [v + int(np.round(np.clip(l, min(0, d) - 1.5, max(0, d) + 1.5) - l)) for v, l, d in zip(VO[k], lv, DY[k])]; Bal[k] = ['v%d-%d=%d' % (o[1] + 1, o[2], max(-9, min(6, v))) for o, v in zip(O, new) if v]
        if '-v' in sys.argv: [print('      bars %3d-%-3d %-5s level %+5.1f dB (DS %+5.1f)  tone %.2f beat %.2f' % (o[1] + 1, o[2], o[0], l, d, cos(g['tone'], R[('model', o[0])]['cut'][0]['tone']), turn(g['beat'], R[('model', o[0])]['cut'][0]['beat']))) for o, g, l, d in zip(O, G, lv, DY[k])]
    if bal: json.dump(Bal, open(bal, 'w'))
    print('mean ' + '  '.join('%s %.3f' % (k, np.nanmean([z[k] for z in Z])) for k in Z[0]))


if __name__ == '__main__': main()
