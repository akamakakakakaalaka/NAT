"""Presets and fonts tried out in music. A sound can be right and pleasant alone and still sit badly in a song, and on many
programs several sounds are tied on everything else.

Usage: tryout.py font <font.sf2> <out.json> [first seed]                                       24 random songs, rated for how good they sound
       tryout.py lead <program> <font.sf2> <shortlist.json> <inst dir> <cls dir> <sets dir> <human.json> <finalists.json> <out.json>
                                                                                               build.py's finalists of one program as the lead of ten
                                                                                               songs, the rest from the font, all equally loud
build.py reads build/cast/music_*.json. The songs that compare whole fonts (seeds 0 and 100 up) are never used to choose a sound (900 up)."""
import sys, os, json, shutil, subprocess, tempfile, wave
import numpy as np, mido
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
TPB = 480


def song(seed, f):
    """a random eight-bar song: line-up, key, tempo, chords, patterns and kit all drawn from the seed"""
    r = np.random.default_rng(1000 + seed); bpm = int(r.integers(84, 160)); key = int(r.integers(-5, 6)); minor = r.random() < .45
    sc = [0, 2, 3, 5, 7, 8, 10] if minor else [0, 2, 4, 5, 7, 9, 11]; deg = lambda d: 12 * (d // 7) + sc[d % 7]
    prog = [0] + [int(x) for x in r.choice([1, 3, 4, 5], 3)]
    P = dict(lead=int(r.choice(list(range(56, 88)) + [11, 12, 13, 21, 22, 40, 26, 29])), bass=int(r.integers(32, 40)), comp=int(r.integers(0, 32)), pad=int(r.choice(list(range(48, 53)) + list(range(88, 96)) + [16, 19])),
             arp=int(r.choice(list(range(8, 16)) + [24, 25, 45, 46, 104, 107, 108, 98])), kit=int(r.choice([0, 0, 0, 8, 16, 24, 25, 32, 40, 48])))
    ev = {k: [] for k in ('lead', 'bass', 'comp', 'pad', 'arp', 'drums')}; rh = [sorted(r.choice(8, int(r.integers(3, 6)), replace=False)) for _ in range(2)]; m = 4; br = sorted(set([0] + list(r.choice(8, 3))))
    for bar in range(8):
        c = prog[bar % 4]; ch = [c, c + 2, c + 4]; T = bar * 4
        for o in br: ev['bass'].append((T + o / 2, .45, 36 + key + deg(c) - (12 if deg(c) > 6 else 0) + int(r.choice([0, 0, 0, 7, 12])), 102))
        for o in (.5, 1.5, 2.5, 3.5) if seed % 2 else (0, 1.5, 3):
            for d in ch: ev['comp'].append((T + o, .45, 60 + key + deg(d) - (12 if deg(d) > 9 else 0), 78))
        for d in ch: ev['pad'].append((T, 3.95, 60 + key + deg(d) - (12 if deg(d) > 11 else 0), 66))
        for o in range(8): ev['arp'].append((T + o / 2, .4, 72 + key + deg(ch[o % 3]) - (12 if deg(ch[o % 3]) > 9 else 0), 74))
        for o in rh[bar % 2]:
            m = int(np.clip(m + r.integers(-2, 3), 0, 9)); d = m if o % 2 else min(ch, key=lambda q: abs(q - m)); ev['lead'].append((T + o / 2, float(r.choice([.45, .9])), 67 + key + deg(d), 106))
        for o in range(8): ev['drums'].append((T + o / 2, .2, 46 if o == 7 and bar % 2 else 42, 84 if o % 2 == 0 else 66))
        for o in ((0, 2, 2.5) if seed % 3 else (0, 1, 2, 3)): ev['drums'].append((T + o, .2, 36, 112))
        for o in (1, 3): ev['drums'].append((T + o, .2, 38, 106))
        if bar % 4 == 0: ev['drums'].append((T, .5, 49, 104))
        if bar % 4 == 3: ev['drums'] += [(T + 3 + i / 4, .2, k, 100) for i, k in enumerate((50, 48, 47, 43))]
    mf = mido.MidiFile(ticks_per_beat=TPB); t = mido.MidiTrack(); mf.tracks.append(t); t.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(bpm)))
    vol = dict(lead=108, bass=100, comp=84, pad=72, arp=78, drums=100)
    for i, k in enumerate(ev):
        c = 9 if k == 'drums' else i; t = mido.MidiTrack(); mf.tracks.append(t); t.append(mido.Message('program_change', channel=c, program=P['kit'] if c == 9 else P[k])); t.append(mido.Message('control_change', channel=c, control=7, value=vol[k])); q = []
        for a, l, n, v in ev[k]: q += [(int(a * TPB), 1, n, v), (int((a + l) * TPB), 0, n, 0)]
        now = 0
        for a, on, n, v in sorted(q): t.append(mido.Message('note_on' if on else 'note_off', channel=c, note=int(n), velocity=int(v), time=a - now)); now = a
    mf.save(f); return f, P


def play(sf, f, work, keep=None, preset=None):
    """a song out of a soundfont; keep: only these channels, preset: (bank, program) for them"""
    mf = mido.MidiFile(f)
    if keep: mf.tracks = [t for t in mf.tracks if not any(hasattr(x, 'channel') for x in t) or keep(next(x.channel for x in t if hasattr(x, 'channel')))]
    for t in mf.tracks if preset else ():
        for k, x in enumerate(t):
            if x.type == 'program_change': x.program = preset[1]; t.insert(k, mido.Message('control_change', channel=x.channel, control=0, value=preset[0])); break
    g, w = os.path.join(work, 'p.mid'), os.path.join(work, 'p.wav'); mf.save(g); subprocess.run(['fluidsynth', '-ni', '-g', '0.5', '-r', '48000', '-F', w, sf, g], capture_output=True, check=True); q = wave.open(w)
    return (np.frombuffer(q.readframes(q.getnframes()), np.int16).reshape(-1, 2).mean(1).astype(np.float32) / 32768)[48000:48000 * 9]


def font(sf, out, first='0', n=24):
    import ear
    w = tempfile.mkdtemp(); S = [song(int(first) + s, os.path.join(w, f'{s}.mid')) for s in range(n)]
    try: r = ear.Aesthetics(1)([play(sf, f, w) for f, _ in S])
    finally: shutil.rmtree(w, ignore_errors=True)
    json.dump([dict(P, CE=float(q['CE']), PQ=float(q['PQ'])) for q, (_, P) in zip(r, S)], open(out, 'w'))


def lead(prog, sf, sl_p, inst_dir, cls_dir, sets_dir, human_p, fin_p, out, seeds=range(900, 910)):
    import ear, casting, build, sf2
    prog = int(prog); w = tempfile.mkdtemp(); meta = {(x['s'], int(x['i'])): x for _, x in casting.pool(sl_p, inst_dir, cls_dir, human_p, 60, range(128))}; X = []
    try:
        ps, m = casting.instruments(build.Maker(build.Sources(sets_dir), inst_dir), [(p, meta[(s, i)]) for p, s, i in json.load(open(fin_p)) if p == prog and (s, i) in meta], w)
        mini = os.path.join(w, 'mini.sf2'); sf2.write(mini, ps, 'a')
        for s in seeds:
            f, _ = song(s, os.path.join(w, 's.mid')); rest = play(sf, f, w, lambda c: c != 0); now = play(sf, f, w, lambda c: c == 0, (0, prog)); r0 = np.sqrt((now ** 2).mean())
            for q in ps: x = play(mini, f, w, lambda c: c == 0, (q.bank, q.program)); n = min(len(x), len(rest)); X.append(x[:n] * r0 / (np.sqrt((x ** 2).mean()) + 1e-9) + rest[:n])
    finally: shutil.rmtree(w, ignore_errors=True)
    T = np.array([float(q['CE']) for q in ear.Aesthetics(1)(X)]).reshape(len(seeds), -1); T -= T.mean(1, keepdims=True); R = {}
    for k, (p, c) in enumerate(m): R[f"{p}|{c['s']}|{c['i']}"] = round(float(T[:, k].mean()), 3); print(c['s'][:40].ljust(41), c['i'], '%+.3f +- %.3f' % (T[:, k].mean(), T[:, k].std() / len(seeds) ** .5), flush=True)
    json.dump(R, open(out, 'w'))


if __name__ == '__main__': {'font': font, 'lead': lead}[sys.argv[1]](*sys.argv[2:])
