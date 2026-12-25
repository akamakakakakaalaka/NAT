"""Every different sound effect of the Konami games as audio: the lists swept by spcrip's sfxnotes say which sounds a game has;
each one is played by the game's own sound driver and written once.
usage: effects.py <dir with one folder per ROM (base_*.spc, bases.txt, notes.bin)> <out dir> <sfxnotes tool> [shard/shards]
out: <out dir>/<n>.npz (x: int16 stereo at 32 kHz) and list_<shard>.json"""
import sys, os, json, glob, hashlib, subprocess, tempfile, shutil, wave, re
import numpy as np
N = np.dtype([('t', '<f4'), ('voice', '<u2'), ('pitch', '<u2'), ('src', '<u2'), ('vol', '<u2')])


def load(d):
    """{base file: {id: (notes, loudness per 0.1 s)}}"""
    B = [x.strip() for x in open(d + '/bases.txt')]; b = open(d + '/notes.bin', 'rb').read(); p = 0; out = {}
    for q in B:
        o = out[os.path.join(d, os.path.basename(q))] = {}
        for i in range(1, 256):
            h, n, m = np.frombuffer(b, '<u4', 3, p); p += 12; x = np.frombuffer(b, N, n, p); p += 12 * n; r = np.frombuffer(b, '<f4', m, p); p += 4 * m; o[i] = (x, r)
    return out


def brr_hash(ram, dir_, src, memo):
    if src not in memo:
        e = dir_ * 256 + src * 4; a = ram[e & 65535] | ram[(e + 1) & 65535] << 8; memo[src] = hashlib.md5(ram[a:a + 900]).hexdigest()[:8]
    return memo[src]


def choose(d):
    """{base: [ids]}: every different sound once, from bases that are silent when no sound is asked for"""
    S = load(d); q = [b for b in S if not any(len(S[b][i][0]) for i in (0xef, 0xf0, 0xf5, 0xfa)) and np.median([len(r) for x, r in S[b].values() if len(x)] or [0]) < 115]
    seen = set(); out = {}
    for b in sorted(q, key=lambda b: -sum(len(x) > 0 for x, _ in S[b].values())):
        f = open(b, 'rb').read(); ram = f[0x100:0x10100]; memo = {}
        for i, (x, r) in S[b].items():
            if i >= 0xe8 or not len(x) or not len(r) or r.max() < 60: continue
            k = tuple((brr_hash(ram, f[0x1015d], int(v['src']), memo), int(v['pitch']) >> 4, round(float(v['t']) * 12)) for v in x[:24])
            if k in seen: continue
            seen.add(k); out.setdefault(b, []).append(i)
    return out


def main(root, out, tool, shard='0/1'):
    a, n = map(int, shard.split('/')); os.makedirs(out, exist_ok=True); L = []
    for gi, d in enumerate(sorted(glob.glob(os.path.join(root, '*/')))):
        if gi % n != a: continue
        d = d.rstrip('/'); stop = '0' if 'Madara 2' in d else '0xef'; game = re.sub(r' \((USA|Japan|Europe|Rev|Beta|En|USA, Europe|Switch|Sample|1994|Rev \d).*', '', os.path.basename(d)); have = set(); c0 = len(L)
        for b, ids in choose(d).items():
            w = tempfile.mkdtemp(dir=out)
            try:
                subprocess.run([tool, '6.5', w + '/n.bin', '1', '231', stop, '-w', w], input=b + '\n', text=True, check=True); st = os.path.basename(b)[:-4]
                for i in ids:
                    p = f'{w}/{st}_{i:02x}.wav'
                    if not os.path.exists(p): continue
                    v = wave.open(p); x = np.frombuffer(v.readframes(v.getnframes()), np.int16).reshape(-1, 2); e = np.abs(x.astype(int)).max(1); on = np.flatnonzero(e > max(40, .004 * e.max()))
                    if not len(on) or e.max() < 300: continue
                    ends = on[-1] < len(x) - 8000; x = x[max(0, on[0] - 16): on[-1] + 320]; h = hashlib.md5(np.abs(np.fft.rfft(x[:16384].mean(1), 16384))[:4000:8].round(-3).tobytes() + bytes([len(x) // 6400])).hexdigest()
                    if h in have: continue
                    have.add(h); nm = f'{gi:02d}_{len(L) - c0:04d}'; np.savez_compressed(f'{out}/{nm}.npz', x=x); L.append(dict(name=nm, game=game, rom=os.path.basename(d), base=st, id=i, secs=round(len(x) / 32000, 2), ends=bool(ends), peak=int(e.max())))
            finally: shutil.rmtree(w, ignore_errors=True)
        print(gi, game, len(L) - c0, flush=True); json.dump(L, open(f'{out}/list_{a}.json', 'w'))


if __name__ == '__main__': main(*sys.argv[1:])
