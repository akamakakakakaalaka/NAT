"""Measure every instrument's tuning on the engine: each instrument plays one note in a probe song, the
render is cut per note and its pitch tracked (pYIN). tune = sounding MIDI pitch - note number.

usage: probe.py <palette.pkl> <host set dir> <work dir>   -> writes <work dir>/tune.json {"game|iset|idx": tune or null}
"""
import sys, os, glob, json, pickle, subprocess
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'ghx_gax'))
import hostlib, gaxwrite as W

GSF2WAV = os.path.join(HERE, '..', '..', 'tools', 'gsf2wav')
ROWS = 16; SPEED = 6; PER_SONG = 60; SR = 32768
FRAME = 1 / 59.7275


def key(x): return f"{x['game']}|{x['iset']:x}|{x['idx']}"


def probe_note(x):
    n = x.get('rawnote')
    return int(min(84, max(25, round(n)))) if n is not None else 49


def build(P, host, work, games=None, max_bytes=20_000_000):
    items = [x for g, h in P.items() if not games or g in games for x in h['inst'].values() if x.get('notes', 0) > 0 or g == 'Sigma Star Saga']
    host_lib = glob.glob(glob.escape(host) + '/*.gsflib')[0]; host_mini = sorted(glob.glob(glob.escape(host) + '/*.minigsf'))[0]
    sets = []; cur = []; size = 0
    for x in items:
        b = sum(len(z) for z in x['blobs'])
        if cur and (size + b > max_bytes): sets.append(cur); cur = []; size = 0
        cur.append(x); size += b
    if cur: sets.append(cur)
    manifest = []
    for si, xs in enumerate(sets):
        songs = []
        for c in range(0, len(xs), PER_SONG):
            chunk = xs[c:c + PER_SONG]; S = W.Song(1, 64); bank = hostlib.Bank()
            S.put(0, 0, None, 0, 15, SPEED)
            for k, x in enumerate(chunk):
                idx = bank.instrument(x['raw'], x['raw_env'], x['raw_rows'], x['blobs'])
                r = k * ROWS + 1
                S.put(0, r, probe_note(x), idx, 12, 0xFF)
                S.put(0, r + ROWS - 3, 1, 0, 0, 0)
            S.length = len(chunk) * ROWS + 2
            stem = f'p{si:02d}_{c // PER_SONG:02d}'
            songs.append((stem, S, dict(rate=15769, volume=0x100, loop_pattern=0), {'title': stem}, bank))
            manifest.append(dict(stem=stem, set=si, items=[(key(x), probe_note(x)) for x in chunk]))
        hostlib.write_set(os.path.join(work, f'set{si:02d}'), host_lib, host_mini, songs, lib_name='probe.gsflib')
    json.dump(manifest, open(os.path.join(work, 'manifest.json'), 'w'))
    return manifest


def analyse(work):
    import librosa
    man = json.load(open(os.path.join(work, 'manifest.json'))); out = {}; loud = {}
    procs = []
    for m in man:
        mini = os.path.join(work, f"set{m['set']:02d}", m['stem'] + '.minigsf'); wav = os.path.join(work, m['stem'] + '.wav')
        secs = (len(m['items']) * ROWS + 4) * SPEED * FRAME
        if not os.path.exists(wav): procs.append(subprocess.Popen([GSF2WAV, mini, wav, str(SR), '%.2f' % secs, '0'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        if len(procs) >= 8: [p.wait() for p in procs]; procs = []
    [p.wait() for p in procs]
    for m in man:
        y, _ = librosa.load(os.path.join(work, m['stem'] + '.wav'), sr=SR, mono=True)
        for k, (name, note) in enumerate(m['items']):
            t0 = (k * ROWS + 1) * SPEED * FRAME
            seg = y[int((t0 + 0.04) * SR):int((t0 + (ROWS - 4) * SPEED * FRAME) * SR)]
            w = seg[:int(0.6 * SR)]; win = int(0.05 * SR)          # peak loudness: loudest 50 ms in the first 0.6 s
            loud[name] = round(float(20 * np.log10(max(np.sqrt(np.mean(w[i:i + win] ** 2)) for i in range(0, max(1, len(w) - win), win // 2)) + 1e-9)), 2) if len(w) > win else None
            if len(seg) < SR // 10 or np.sqrt(np.mean(seg ** 2)) < 1e-3: out[name] = None; continue
            f0, vf, vp = librosa.pyin(seg, fmin=40, fmax=2400, sr=SR, frame_length=4096)
            good = f0[vf & (vp > 0.5)]
            if len(good) < 4 or len(good) < 0.3 * len(f0): out[name] = None; continue
            midi = 69 + 12 * np.log2(good / 440)
            mm = float(np.median(midi))
            out[name] = round(mm - note, 2)
    json.dump(out, open(os.path.join(work, 'tune.json'), 'w'), indent=0)
    json.dump(loud, open(os.path.join(work, 'loud.json'), 'w'), indent=0)
    return out


if __name__ == '__main__':
    P = pickle.load(open(sys.argv[1], 'rb'))
    if not os.path.exists(os.path.join(sys.argv[3], 'manifest.json')): build(P, sys.argv[2], sys.argv[3])
    r = analyse(sys.argv[3])
    print(len(r), 'instruments,', sum(v is not None for v in r.values()), 'pitched')
