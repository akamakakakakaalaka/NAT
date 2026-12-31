#!/usr/bin/env python3
"""listen.py <config.json> <sets dir (build.py)> <wav dir> [gsf2wav] [-j N]: renders the three sets and the songs they are modelled on, and compares the sound.

  peak, rms    of the emulated GBA's output (dBFS), clipped samples
  quiet        longest silence inside the track, in seconds
  tone         likeness of the long-term spectrum (24 bands, 60 Hz-12 kHz, dB, cosine of the centred values) to the track's model, and the mean likeness to the models of the other tracks
  beat         likeness of the pattern of onsets within the bar (low / middle / high band, 48 steps) to the model, and to the other models"""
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
    """(render job, frames a quarter, first bar in frames)"""
    j, q, t0 = job; x = render(j); m = x.mean(1); pk = float(np.abs(x).max()); n = int(SR * .05); f = np.sqrt((m[:len(m) // n * n].reshape(-1, n) ** 2).mean(1)); loud = f > 10 ** (-60 / 20); on = np.flatnonzero(loud); r = 0; best = 0
    if len(on):
        for v in loud[on[0]:on[-1] + 1]: r = 0 if v else r + 1; best = max(best, r)
    N, hop = 2048, 512; W = np.hanning(N); k = np.arange(0, max(1, len(m) - N), hop); P = np.array([np.abs(np.fft.rfft(m[i:i + N] * W)) ** 2 for i in k]); fr = np.fft.rfftfreq(N, 1 / SR); ed = np.geomspace(60, 12000, 25)
    B = np.array([P[:, (fr >= a) & (fr < b)].mean(1) if ((fr >= a) & (fr < b)).any() else P[:, np.argmin(abs(fr - (a + b) / 2))] for a, b in zip(ed, ed[1:])]).T; tone = 10 * np.log10(B.mean(0) + 1e-12); tone -= tone.mean()
    L = np.log10(1e-6 + np.array([P[:, (fr >= a) & (fr < b)].sum(1) for a, b in ((30, 180), (180, 2000), (4000, 16000))]).T); fl = np.maximum(0, np.diff(L, axis=0)); t = (k[1:] + N / 2) / SR; pos = ((t * 16777216 / 280896 - t0) / (q * 4) % 1 * 48).astype(int) % 48; beat = np.array([[fl[pos == p, c].mean() if (pos == p).any() else 0 for p in range(48)] for c in range(3)]); beat -= beat.mean(1, keepdims=True)
    return dict(peak=20 * np.log10(pk + 1e-9), clip=int((np.abs(x) >= 32767 / 32768).sum()), rms=float(20 * np.log10(np.sqrt((m ** 2).mean()) + 1e-9)), quiet=best * .05, sec=len(m) / SR, tone=tone, beat=beat.ravel(), dc=float(m.mean()))


def model(d, m, tmp):
    """a minigsf for song m.n of a reference game, made from the first one of its set"""
    import build; f = sorted(glob.glob(glob.escape(d) + '/*.minigsf'))[0]; t = os.path.join(tmp, m.game); os.makedirs(t, exist_ok=True); b = open(f, 'rb').read(); lib = b[b.index(b'_lib=') + 5:].split(b'\n')[0].decode('latin1').strip()
    if not os.path.exists(os.path.join(t, lib)): os.symlink(os.path.join(d, lib), os.path.join(t, lib))
    p = os.path.join(t, '%d.minigsf' % m.n); r, c = struct.unpack_from('<II', b, 4); x = bytearray(zlib.decompress(b[16 + r:16 + r + c])); x[12] = m.num; build.psf(p, bytes(x), {'_lib': lib, 'length': '1:00', 'fade': '0'}); return p


def main():
    import build, songs
    cfg = json.load(open(sys.argv[1])); a = [x for x in sys.argv[2:] if x[0] != '-']; out, wav = a[0], a[1]; exe = a[2] if len(a) > 2 else os.path.join(H, '../../tools/gsf2wav'); W = build.World(cfg); jobs = []; names = []; os.makedirs(wav, exist_ok=True); sets = {k: v['set'] for k, v in pickle.load(open(cfg['pool'], 'rb')).items()}; M = {}
    for k in W.T:
        if k not in W.ds: continue
        t = W.T[k]; f = glob.glob(glob.escape(os.path.join(out, k[:2])) + '/%02d *.minigsf' % t['no'])[0]; d = os.path.join(wav, k[:2]); os.makedirs(d, exist_ok=True); A = W.plan(k); names.append(('song', k)); jobs.append(((exe, f, os.path.join(d, os.path.basename(f)[:-8] + '.wav'), 0, 0), A.q, A.r.lead / 48 * A.q if hasattr(A, 'r') else 0))
        for m in t['models']:
            if m in M: continue
            x = songs.model(W.MS, m)
            if not glob.glob(glob.escape(sets[x.game]) + '/*.minigsf'): continue                                        # a game at hand as an image only
            M[m] = x; names.append(('model', m)); jobs.append(((exe, model(sets[x.game], x, os.path.join(wav, 'models')), os.path.join(wav, 'models', m + '.wav'), 60, 0), x.fq, 0))
    with ProcessPoolExecutor(4) as ex: R = dict(zip(names, ex.map(look, jobs)))
    cos = lambda a, b: float((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum() + 1e-12)); turn = lambda a, b: max(cos(np.roll(a.reshape(3, 48), i, 1), b.reshape(3, 48)) for i in range(48)); Z = []      # games start their music after different delays, so the bars are laid over each other first
    for (c, k), r in R.items():
        if c != 'song': continue
        own = [R[('model', m)] for m in W.T[k]['models'] if m in M] or [dict(tone=r['tone'] * np.nan, beat=r['beat'] * np.nan, rms=np.nan)]; oth = [R[('model', m)] for m in M if m not in W.T[k]['models']]; z = dict(tone=np.mean([cos(r['tone'], o['tone']) for o in own]), tone0=np.mean([cos(r['tone'], o['tone']) for o in oth]), beat=np.mean([turn(r['beat'], o['beat']) for o in own]), beat0=np.mean([turn(r['beat'], o['beat']) for o in oth]), d=r['rms'] - np.mean([o['rms'] for o in own])); Z.append(z)
        print('%-10s %-34s %-6s %5.0f s peak %5.1f clip %d rms %5.1f (model %+5.1f) quiet %.2f  tone %.2f (others %.2f)  beat %.2f (others %.2f)' % (k, W.T[k]['title'][:34], ' '.join(W.T[k]['models']), r['sec'], r['peak'], r['clip'], r['rms'], z['d'], r['quiet'], z['tone'], z['tone0'], z['beat'], z['beat0']))
    print('mean ' + '  '.join('%s %.3f' % (k, np.nanmean([z[k] for z in Z])) for k in Z[0]))


if __name__ == '__main__': main()
