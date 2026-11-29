"""Classify the unlisted song ids probe.py found audible in a game, and time the musical ones from their own audio.
A song id is *music* when, over a 32 s render, it keeps sounding (>= 20 s of it above the noise floor), is tonal
(spectral flatness < 0.5, the stray reads past a game's song table sound like noise) and is not a copy of another id.
usage: extras.py <set dir> <probe.json> <out.json>"""
import sys, os, glob, json, subprocess, wave, tempfile, hashlib
from concurrent.futures import ThreadPoolExecutor
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools')); sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools', 'trace'))
import probe
from psf import load
import audioloop


def render(tmp, lib, off, n, i, secs, rate):
    mg = f'{tmp}/{i}.minigsf'; wav = f'{tmp}/{i}_{secs}.wav'
    probe.write_psf(mg, lib, off, i.to_bytes(2, 'little') + b'\0' * (n - 2))
    subprocess.run([probe.G2W, mg, wav, str(rate), str(secs), '0'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    os.remove(mg)
    return wav


def tone(wav):
    w = wave.open(wav); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).mean(1).astype(float)
    sr = w.getframerate(); a = a[sr * 2:]
    if len(a) < sr * 5 or np.abs(a).max() < 200: return None
    N = 2048; S = np.array([np.abs(np.fft.rfft(a[i:i + N] * np.hanning(N))) + 1e-6 for i in range(0, len(a) - N, N)])
    flat = float(np.mean(np.exp(np.log(S).mean(1)) / S.mean(1)))
    t = len(a) // sr
    active = int((np.abs(a[:t * sr]).reshape(t, sr).max(1) > 300).sum())
    return dict(flat=round(flat, 3), active=active, sig=hashlib.md5(np.round(np.abs(a[:sr * 8]).reshape(-1, 441).mean(1)).astype(np.int32).tobytes()).hexdigest())


def main(d, probe_json, outp):
    P = json.load(open(probe_json)); known = set(P['known'])
    lib = os.path.basename(glob.glob(glob.escape(d) + '/*.gsflib')[0])
    off = int(P['patch'], 16); n = P['width']
    tmp = tempfile.mkdtemp(prefix='kex'); os.symlink(os.path.realpath(os.path.join(d, lib)), os.path.join(tmp, lib))
    cand = sorted(int(i) for i, r in P['probes'].items() if max(r) > 40)
    def one(i):
        wav = render(tmp, lib, off, n, i, 32, 22050); f = tone(wav) if os.path.exists(wav) else None
        if os.path.exists(wav): os.remove(wav)
        return i, f
    with ThreadPoolExecutor(4) as ex: F = dict(ex.map(one, cand))
    music = []; seen = {}
    for i in cand:
        f = F[i]
        if not f or f['active'] < 20 or f['flat'] >= 0.5: continue
        if f['sig'] in seen: f['dup_of'] = seen[f['sig']]; continue
        seen[f['sig']] = i; music.append(i)
    # time each musical id from its own audio (6 min render): loop length / intro / end
    def timing(i):
        wav = render(tmp, lib, off, n, i, 360, 22050)
        try: r = audioloop.analyse(wav)
        except Exception as e: r = dict(kind='error', msg=str(e))
        if os.path.exists(wav): os.remove(wav)
        return i, r
    with ThreadPoolExecutor(4) as ex: T = dict(ex.map(timing, music))
    json.dump(dict(set=os.path.basename(d), patch=P['patch'], width=n, candidates={str(i): F[i] for i in cand}, music=music,
                   timing={str(i): T[i] for i in music}), open(outp, 'w'), indent=1)
    print(os.path.basename(d)[:44], 'audible unlisted', len(cand), 'music', len(music), 'kinds', {k: sum(1 for t in T.values() if t['kind'] == k) for k in set(t['kind'] for t in T.values())}, flush=True)


if __name__ == '__main__':
    main(*sys.argv[1:4])
