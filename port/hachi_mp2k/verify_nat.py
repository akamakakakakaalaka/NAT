#!/usr/bin/env python3
"""Frame-level check of nat2mp2k.py's output against the original Natsume songs.

usage: verify_nat.py <Hachiemon GSF set> <dir from nat2mp2k.py> [-j N]

Both sets run in gsf2wav (--psg). Per song and PSG channel it counts the frames where:
- the sounding level agrees (exactly);
- the frequency register agrees, exactly or within 1 (MP2000 tunes in 1/64-semitone steps);
- for noise, the clock agrees (524288 / r / 2^(s+1), r = 0 counting as 0.5).
It also measures the PCM part (both FIFOs, --only pcm):
- the level of each;
- the correlation of their 10 ms loudness envelopes after alignment.
"""
import sys, os, glob, json, subprocess, tempfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np, soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import nat2mp2k as N


def pcm(src, secs):
    with tempfile.TemporaryDirectory() as td:
        w = os.path.join(td, 'x.wav')
        subprocess.run([N.GSF2WAV, src, w, '32768', str(secs), '0', '--only', 'pcm'],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return sf.read(w)[0].mean(1)


def job(a):
    orig, port = a
    rep = json.load(open(os.path.join(os.path.dirname(port), 'nat2mp2k.json')))
    end = next(s for s in rep['songs'] if s['file'] == os.path.basename(orig))['end']
    frames = min(end + 60, 6000)
    po, _ = N.capture(orig, frames); pp, _ = N.capture(port, frames)
    r = {'track': os.path.splitext(os.path.basename(orig))[0], 'frames': frames}
    for ch, name in enumerate(('square1', 'square2', 'wave', 'noise')):
        a = N.channel_frames(po, ch); b = N.channel_frames(pp, ch)
        n = min(len(a), len(b), frames)
        snd = [t for t in range(n) if a[t][0] and b[t][0]]
        lv = sum(a[t][0] == b[t][0] for t in range(n)) / n
        if ch == 3:
            hz = lambda x: N.noise_hz(x >> 4, x & 7)
            reg = sum(abs(hz(a[t][1]) / hz(b[t][1]) - 1) < 1e-6 for t in snd) / max(1, len(snd))
        else:
            reg = sum(abs(a[t][1] - b[t][1]) <= 1 for t in snd) / max(1, len(snd))
        r[name] = {'level_frames': round(lv, 4), 'pitch_frames': round(reg, 4), 'sounding': len(snd)}
    secs = min(90, frames / N.FPS)
    x, y = pcm(orig, secs), pcm(port, secs)
    sr = 32768
    if x.std() and y.std():
        e = lambda v: np.sqrt(np.convolve(v ** 2, np.ones(328) / 328, 'same'))[::164]
        ex, ey = e(x), e(y)
        r['pcm'] = {'orig_db': round(float(20 * np.log10(x.std())), 2), 'port_db': round(float(20 * np.log10(y.std())), 2),
                    'env_corr': round(max(float(np.corrcoef(ex[20:-20], np.roll(ey, -l)[20:-20])[0, 1]) for l in range(-4, 5)), 4)}
    return r


def main():
    a = [x for x in sys.argv[1:] if not x.startswith('-')]
    j = int(sys.argv[sys.argv.index('-j') + 1]) if '-j' in sys.argv else 3
    if '-j' in sys.argv: a.remove(str(j))
    hset, pdir = a[:2]
    jobs = [(m, os.path.join(pdir, os.path.basename(m))) for m in sorted(glob.glob(os.path.join(glob.escape(hset), '*.minigsf')))
            if os.path.exists(os.path.join(pdir, os.path.basename(m)))]
    with ProcessPoolExecutor(j) as ex: res = list(ex.map(job, jobs))
    json.dump(res, open(os.path.join(pdir, 'verify.json'), 'w'), indent=1)
    for r in res:
        psg = '  '.join('%s %.3f/%.3f' % (k[:2] if k != 'square2' else 's2', r[k]['level_frames'], r[k]['pitch_frames'])
                        for k in ('square1', 'square2', 'wave', 'noise'))
        p = r.get('pcm')
        print('%-14s %s | pcm %s' % (r['track'][:14], psg, '%.1f/%.1f dB env %.3f' % (p['orig_db'], p['port_db'], p['env_corr']) if p else '-'))


if __name__ == '__main__':
    main()
