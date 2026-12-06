"""Engine probe of specific instruments at the notes an arrangement uses (long notes, low fmin, harmonic check)."""
import sys, os, json, pickle, glob, subprocess, collections, numpy as np, librosa
sys.path[:0] = ['.', '/home/user/NAT/port/gax_restyle', '/home/user/NAT/port/ghx_gax']
import hostlib, gaxwrite as W
P = pickle.load(open('pal_all.pkl', 'rb')); cg = {g[0]: g for g in json.load(open('composer_games.json'))}
def probe(game, items, work, host_file, rate=15769, volume=0x100):
    """items: [(key(iset,idx), [gax notes])] -> {idx: [(note, sounding midi)]}"""
    lib = cg[game][2]; mini = os.path.join(os.path.dirname(lib), host_file)
    S = W.Song(1, 32); bank = hostlib.Bank(); S.put(0, 0, None, 0, 15, 6); row = 1; plan = []
    for k, notes in items:
        x = P[game]['inst'][k]; i = bank.instrument(x['raw'], x['raw_env'], x['raw_rows'], x['blobs'])
        for n in notes:
            S.put(0, row, n, i, 12, 255); S.put(0, row + 14, 1); plan.append((k, n, row)); row += 16
    S.length = row + 2
    def tune_from(L):
        """median offset (sounding - note), folded to the reading most notes agree on"""
        d = [m - n for n, m in L if m is not None]
        if not d: return None
        med = np.median(d); d = [x - 12 * round((x - med) / 12) for x in d]
        return float(np.median(d))
    probe.tune_from = tune_from
    hostlib.write_set(work, lib, mini, [('p', S, dict(rate=rate, volume=volume, loop_pattern=0), {'title': 'p'}, bank)], lib_name='p.gsflib')
    F = 6 / 59.7275; subprocess.run(['/home/user/NAT/tools/gsf2wav', f'{work}/p.minigsf', f'{work}/p.wav', '32768', '%.1f' % (row * F + 1), '0'], check=True)
    y, sr = librosa.load(f'{work}/p.wav', sr=32768); out = collections.defaultdict(list)
    for k, n, r in plan:
        seg = y[int((r + 0.5) * F * sr):int((r + 12) * F * sr)]
        if np.sqrt(np.mean(seg ** 2)) < 1e-3: out[k[1]].append((n, None)); continue
        f0, vf, vp = librosa.pyin(seg, fmin=25, fmax=3000, sr=sr, frame_length=8192)
        g = f0[vf & (vp > 0.3)]
        m = float(np.median(69 + 12 * np.log2(g / 440))) if len(g) > 3 else None
        if m is None:                                   # fall back to the CMND estimate on the loudest steady part
            import gmclass
            a = len(seg) // 6; c = gmclass.f0_cps(seg[a:a + 16384])
            if c: m = 69 + 12 * np.log2(c * sr / 440)
        out[k[1]].append((n, m))
    return out
if __name__ == '__main__':
    game, host_file, work = sys.argv[1:4]; ids = [int(v) for v in sys.argv[4].split(',')]; iset = int(sys.argv[5], 16)
    res = probe(game, [((iset, i), [36, 48, 60]) for i in ids], work, host_file, int(sys.argv[6]) if len(sys.argv) > 6 else 15769, int(os.environ.get('PVOL', '256'), 0))
    for i, L in res.items(): print(i, [(n, None if m is None else round(m - n, 2)) for n, m in L])
