#!/usr/bin/env python3
"""audio.py <dir with built.pkl> <out dir> [-measure] [game ...]: every SPC file played (twice through and a fade, or once and the last sounds left to ring), measured, and written as MP3 (-q:a 2, 32 kHz) in <out>/<game>/MP3.

Measured: peak; clip = share of the samples at the limit; rms; hole = longest silence in the middle of the song, in seconds (not counting the stops of the original); end = level of the last 50 ms.
$SPCEMU names the program that renders ('render file - seconds' writes 16-bit stereo, 32 kHz)."""
import json, os, pickle, subprocess, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
EMU = os.environ.get('SPCEMU', os.path.join(os.path.dirname(H), 'gax_snes/emu/spc')); FS = 32000; FADE = 8.


def play(r):
    loop = r['loop'] is not None; t = r['one'] + r['rep'] + (FADE if loop else 4.); y = np.frombuffer(subprocess.run([EMU, 'render', r['file'], '-', '%.2f' % t], capture_output=True).stdout, '<i2').reshape(-1, 2).astype(np.float32); return y, loop
def measure(a):
    x, r = a; y, loop = play(r); m = np.abs(y).max(1); n = int((r['one'] + r['rep']) * FS); b = m[:n // 1600 * 1600].reshape(-1, 1600).max(1); q = b < 60; hole = z = 0; q = q if loop or q.all() else q[:int(np.flatnonzero(~q)[-1]) + 1]
    for i, v in enumerate(q):
        z = z + 1 if v and i > 4 else 0; hole = max(hole, z)
    k = np.flatnonzero(m > 40); return x, dict(peak=float(m.max() / 32768), clip=float((m >= 32767).mean()), rms=float(20 * np.log10(np.sqrt((y[:n] ** 2).mean()) / 32768 + 1e-9)), hole=hole * .05, ring=float((k[-1] - n) / FS) if len(k) else 0., secs=len(y) / FS)
def encode(a):
    x, r, gain, o, tg = a; y, loop = play(r); y = y * gain
    if loop: k = min(len(y), int(FADE * FS)); y[-k:] *= np.linspace(1, 0, k)[:, None] ** 1.5
    else:
        e = np.flatnonzero(np.abs(y).max(1) > 30); y = y[:min(len(y), (e[-1] if len(e) else 0) + 9600)]; k = min(len(y), 9600); y[-k:] *= np.linspace(1, 0, k)[:, None]
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(FS), '-ac', '2', '-i', '-', '-q:a', '2', *sum((['-metadata', '%s=%s' % kv] for kv in tg.items()), []), o], input=np.clip(np.round(y), -32768, 32767).astype('<i2').tobytes(), check=True); return x, len(y) / FS, os.path.getsize(o)


def main():
    from multiprocessing import Pool
    import ppk, ref
    a = [x for x in sys.argv[1:] if x[0] != '-']; d, out = a[:2]; R = {x: r for x, r in pickle.load(open(d + '/built.pkl', 'rb')).items() if 'file' in r and (len(a) < 3 or x[0] in a[2:])}
    with Pool(4) as p:
        M = dict(p.imap_unordered(measure, list(R.items()), chunksize=4)); G = {}
        for g in dict.fromkeys(x[0] for x in R):
            v = [M[x] for x in M if x[0] == g]; G[g] = min(1.6, .97 / max(m['peak'] for m in v)); f = lambda k: [round(float(t), 3) for t in np.percentile([m[k] for m in v], (0, 50, 100))]; print(g, len(v), 'peak', f('peak'), 'rms', f('rms'), 'clip > 0.1 %', sum(m['clip'] > .001 for m in v), 'worst', f('clip')[2], 'holes > 1 s', [x[1] for x in M if x[0] == g and M[x]['hole'] > 1], 'quiet', [x[1] for x in M if x[0] == g and M[x]['rms'] < -38], 'minutes', round(sum(m['secs'] for m in v) / 60), 'gain', round(G[g], 2), flush=True)
        pickle.dump(M, open(d + '/measured.pkl', 'wb'))
        if '-measure' in sys.argv: return
        J = []
        for x, r in R.items(): k, n = x; o = os.path.join(out, k, 'MP3'); os.makedirs(o, exist_ok=True); lab = ref.L[k][n - 1]['label']; J.append((x, r, G[k], '%s/%02d %s.mp3' % (o, n, lab), dict(title='%02d %s' % (n, lab), album=ppk.NAME[k] + ' (Konami SNES driver)', track=n)))
        S = list(p.imap_unordered(encode, J, chunksize=2)); print('MP3', len(S), 'files', round(sum(s[1] for s in S) / 3600, 2), 'hours', round(sum(s[2] for s in S) / 1e6), 'MB')


if __name__ == '__main__': main()
