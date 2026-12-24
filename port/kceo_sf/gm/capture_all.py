"""capture_all.py <out dir> <extras dir> <set dir> ...: the transcripts of transcribe_all.py + repsg.py + adsr_pass.py from a single run of the emulator per song (mixer channels, sound registers and the wave-pattern byte read together).
The functions are theirs; only their reads of the console's memory are answered from the one capture."""
import sys, os, glob, json, pickle, re, struct, subprocess
from concurrent.futures import ProcessPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(os.path.dirname(H)); sys.path[:0] = [os.path.dirname(H), P + '/kceo_rip', P + '/gun_arr', os.path.dirname(P) + '/tools/trace']
import capture, probe, render, transcribe_all as TA, adsr_pass as AD
from psf import load
G2W = os.environ.get('GSF2WAV', capture.G2W); real = capture.probe


def one(a):
    d, s, tmp, S = a; os.makedirs(tmp, exist_ok=True); lib = os.path.basename(glob.glob(glob.escape(d) + '/*.gsflib')[0]); rom = load(os.path.join(d, lib))[2]; mg = s['minigsf']; me = '%s/p%d' % (tmp, s['song_id'])
    if mg is None:
        link = os.path.join(tmp, lib)
        if not os.path.exists(link): os.symlink(os.path.realpath(os.path.join(d, lib)), link)
        mg = me + '.minigsf'; probe.write_psf(mg, lib, s['patch'], s['song_id'].to_bytes(2, 'little') + b'\0' * (s['width'] - 2))
    capture.probe = real; frames = int((s['seconds'] + 2) * TA.FPS); si = capture.sound_info(mg, me + '.bin'); st = capture.kceo_structs(mg, me + '.bin') or S; G = [(si['addr'] + 0x50, 16 * si['maxchans']), (0x04000060, 10)]
    if 'wave' in st and 'sq1' in st and 'sq2' in st and st['sq2'] - st['sq1'] in capture.TIMBRE_OFF: G.append((st['wave'] + capture.TIMBRE_OFF[st['sq2'] - st['sq1']] & ~3, 1))
    subprocess.run([G2W, '--probe', mg, me + '.bin', str(frames)] + [str(x) for o, n in G for x in ('0', hex(o), '4', n)], check=True, stdout=subprocess.DEVNULL); raw = open(me + '.bin', 'rb').read(); os.remove(me + '.bin'); w = 4 * sum(n for _, n in G); at = {}; k = 0
    for o, n in G: at[o] = (k, 4 * n); k += 4 * n
    rows = {o: [raw[f * w + a:f * w + a + n] for f in range(len(raw) // w)] for o, (a, n) in at.items()}
    capture.probe = lambda m, n, o, c, t: rows[o][:n]; capture.sound_info = lambda m, t, q=si: q; keep = capture.kceo_structs; capture.kceo_structs = lambda m, t, frame=300: st
    try:
        notes = [n for n in capture.transcribe(si, rows[G[0][0]], [], rom)] + capture.psg_from_registers(mg, frames, me); notes.sort(key=lambda n: (n['f0'], str(n['ch']))); r = dict(s, frames=frames, notes=notes, loop=None)
        for x in notes: x.pop('freqs_head', None)
        A = AD.one((d, lib, dict(r, minigsf=mg if s['minigsf'] else None), tmp)) if any(n['kind'] == 'pcm' for n in notes) else {}
        for x in notes:
            if x['kind'] == 'pcm' and (x['f0'], x['ch']) in A: x['adsr'], x['echo'], x['vtrace'] = A[x['f0'], x['ch']]
    finally: capture.probe = real; capture.kceo_structs = keep; capture.sound_info = info
    return r


info = capture.sound_info
if __name__ == '__main__':
    out, ex = sys.argv[1:3]; os.makedirs(out, exist_ok=True); X = {}
    for f in glob.glob(ex + '/extras_*.json'): q = json.load(open(f)); X[q['set']] = q
    for d in sys.argv[3:]:
        g = render.game_name(d); dst = '%s/%s.pkl' % (out, g)
        if os.path.exists(dst): print('have', g); continue
        S = TA.songs_of(d, X.get(os.path.basename(d.rstrip('/')))); st = capture.kceo_structs([s for s in S if s['minigsf']][0]['minigsf'], out + '/_s.bin'); tmp = '%s/_tmp/%s' % (out, re.sub(r'\W+', '_', g))
        with ProcessPoolExecutor(4) as pool: res = list(pool.map(one, [(d, s, tmp, st) for s in S]))
        pickle.dump(dict(game=g, set_dir=os.path.abspath(d), lib=os.path.basename(glob.glob(glob.escape(d) + '/*.gsflib')[0]), songs=res, psg_registers=True, psg_annotated=True, adsr=True, adsr2=True), open(dst, 'wb')); print(g, len(res), 'songs', sum(len(r['notes']) for r in res), 'notes', flush=True)
