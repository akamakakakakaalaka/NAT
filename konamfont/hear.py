"""Plays every different sample the way its game uses it (its own register, loop and envelope) and embeds what is heard with
CLAP: a short phrase, and as a single hit at the pitch it is hit at most.
       hear.py fonts <out.npz> <threads> <gm.sf2>...
usage: hear.py <alt dir>[,<alt dir>...] <out.npz> [shard/shards] [threads] [labels.json,... : only samples that have a name there]
out: ids [[slug, sample id]], P (phrase embeddings), H (hit embeddings)"""
import sys, os, json, glob
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'dsgm'), os.path.join(HERE, '..', 'port', 'kceo_sf')]
SR = 48000


def note(x, loop, step, secs, env, vel=1.0):
    """one note: x read at `step` samples of x per output sample, held for secs, then released"""
    rel = min(env.get('release', .15), .4); n = int((secs + rel) * SR); p = np.arange(n) * step; L = len(x)
    if loop is None: p = p[p < L - 1]
    else: ov = p >= L; p[ov] = loop + (p[ov] - loop) % (L - loop); x = np.append(x, x[loop])
    i = p.astype(np.int64); f = p - i; y = x[i] * (1 - f) + x[np.minimum(i + 1, len(x) - 1)] * f if len(p) else np.zeros(0)
    t = np.arange(len(p)) / SR; a = max(env.get('attack', .001), .001); dB = -np.minimum(100 / max(env.get('decay', 20), 1e-3) * np.maximum(t - a, 0), env.get('sustain_cb', 0) / 10)
    dB -= np.maximum(t - secs, 0) * 100 / max(rel, .02); return (y * np.minimum(t / a, 1) * 10 ** (dB / 20) * vel).astype(np.float32)


def play(x, loop, root, env, key, hit_semi=None, rate=32000):
    """(phrase, hit)"""
    x = x.astype(np.float32) / 32768; base = rate / SR
    if hit_semi is not None:
        y = np.zeros(int(2.4 * SR), np.float32)
        for t in (0., .8): h = note(x, loop, base * 2 ** (hit_semi / 12), .7, env); a = int(t * SR); h = h[:len(y) - a]; y[a:a + len(h)] += h
        return y
    y = np.zeros(int(4.2 * SR), np.float32)
    for t, d, k in PHRASE:
        h = note(x, loop, base * 2 ** ((key + k - root) / 12), d, env, .55 if t == 2.5 else .8); a = int(t * SR); h = h[:len(y) - a]; y[a:a + len(h)] += h
    return y


def table(alt_dirs, shard=(0, 1), only=None):
    """every different sample once: (slug, sample id, dir, sample record, instrument record, most used semitone)"""
    seen = set(); out = []
    for d in alt_dirs:
        for f in sorted(glob.glob(os.path.join(d, '*', 'alt.json'))):
            m = json.load(open(f)); mel = {i['zones'][0]['s']: i for i in m['instruments'] if i['kind'] != 'drum'}; dr = {}
            for i in m['instruments']:
                if i['kind'] == 'drum':
                    for z in i['zones']: dr.setdefault(z['s'], []).append(z)
            for k, s in m['samples'].items():
                if (s['crc'], s['brr']) in seen or only is not None and (os.path.basename(os.path.dirname(f)), int(k)) not in only: continue
                seen.add((s['crc'], s['brr']))
                if s['crc'] % shard[1] != shard[0]: continue
                sem = max(s['semis'].items(), key=lambda t: t[1])[0]; i = mel.get(int(k)); z = dr.get(int(k))
                out.append((os.path.basename(os.path.dirname(f)), int(k), os.path.dirname(f), s, i, int(sem), (i or {}).get('zones', z)[0]['env'] if (i or z) else {}))
    return out


PHRASE = ((0, .28, 0), (.3, .28, 4), (.6, .28, 7), (.9, .28, 12), (1.25, 1.1, 0), (2.5, 1.3, 0), (2.5, 1.3, 4), (2.5, 1.3, 7))


def fonts(out, threads, paths, progs=range(120)):
    """the same phrase on every GM program of good fonts, in the register the program is written for: labelled examples"""
    import ear, mido, subprocess, tempfile, shutil, wave
    C = ear.Clap(threads); E, Y, F = [], [], []; S = 4.6
    for f in paths:
        w = tempfile.mkdtemp()
        try:
            m = mido.MidiFile(ticks_per_beat=480); t = mido.MidiTrack(); m.tracks.append(t); ev = []
            for i, p in enumerate(progs):
                T = i * S + .2; c = ear.centre(p); ev += [(T - .15, 0, mido.Message('control_change', control=120)), (T - .1, 1, mido.Message('program_change', program=p))]
                for a, d, k in PHRASE: ev += [(T + a, 5, mido.Message('note_on', note=c + k, velocity=70 if a == 2.5 else 100)), (T + a + d, 4, mido.Message('note_off', note=c + k))]
            ev.sort(key=lambda e: (e[0], e[1])); now = 0
            for s, _, q in ev: k = int(round(s * 960)); q.time = k - now; now = k; t.append(q)
            m.save(w + '/a.mid'); subprocess.run(['fluidsynth', '-ni', '-R', '0', '-C', '0', '-g', '.5', '-r', str(SR), '-F', w + '/a.wav', f, w + '/a.mid'], capture_output=True, check=True)
            v = wave.open(w + '/a.wav'); x = np.frombuffer(v.readframes(v.getnframes()), np.int16).reshape(-1, 2).mean(1).astype(np.float32) / 32768; x = np.pad(x, (0, int(S * SR)))
        finally: shutil.rmtree(w, ignore_errors=True)
        c = [x[int((i * S + .195) * SR):][:int(4.2 * SR)] for i in range(len(progs))]; ok = [i for i in range(len(c)) if np.abs(c[i]).max() > 1e-3]; E.append(C.audio([c[i] for i in ok])); Y += [progs[i] for i in ok]; F += [os.path.basename(f)] * len(ok)
        print(os.path.basename(f), len(ok), flush=True); np.savez(out, E=np.concatenate(E), y=Y, font=F)


def main(dirs, out, shard, threads, only=''):
    import ear
    ok = {(g, int(k)) for f in only.split(',') for g, r in json.load(open(f)).items() for k in r} if only else None; T = table(dirs.split(','), shard, ok)
    C = ear.Clap(threads); ids, P, H, buf = [], [], [], []; Z = {}; done = set()
    if os.path.exists(out): q = np.load(out); ids = json.loads(str(q['ids'])); P, H = [q['P']], [q['H']]; done = {tuple(i) for i in ids}
    def flush():
        if buf: e = C.audio(buf); P.append(e[0::2].astype(np.float16)); H.append(e[1::2].astype(np.float16)); buf.clear()
        np.savez(out + '.part.npz', ids=json.dumps(ids[:sum(map(len, P))]), P=np.concatenate(P), H=np.concatenate(H)); os.replace(out + '.part.npz', out)
    for n, (g, k, d, s, i, sem, env) in enumerate(T):
        if (g, k) in done: continue
        if g not in Z: Z = {g: np.load(d + '/samples.npz')}
        x = Z[g]['s%d' % k]; root = s['root'] if s['root'] is not None else 60.; key = i['key_mean'] if i else root + sem; key = min(max(key, 24), 96)
        if s['root'] is not None: key = min(key, root + 24)
        ids.append((g, k)); buf += [play(x, s['loop'], root, env, key), play(x, s['loop'], root, env, 0, sem)]
        if len(buf) >= 64:
            flush()
            if n % 320 < 32: print(n + 1, 'of', len(T), flush=True)
    flush(); print('done', len(ids))


if __name__ == '__main__':
    a = sys.argv
    if a[1] == 'fonts': fonts(a[2], int(a[3]), a[4:]); sys.exit()
    main(a[1], a[2], tuple(map(int, a[3].split('/'))) if len(a) > 3 else (0, 1), int(a[4]) if len(a) > 4 else 4, a[5] if len(a) > 5 else '')
