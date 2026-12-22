"""Tuning by the partials of the sound, sample by sample. verify.py goes by a period detector, which vibrato, tremolo and
ringing bars can pull off by a third of a semitone, and belltune.py lines a whole preset up at once, which hides one
sample that is off. Here every zone plays notes of its own range and the strongest partials are measured against
whole multiples of the note.

  parttune.py <font.sf2> [min cents]     what is off, zone by zone"""
import sys, os, tempfile, shutil, collections
import numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'port', 'kceo_sf')]
SR = 48000; HOLD = 1.3; SLOT = 1.9; N_FFT = 1 << 18
SKIP = {14, 47, 55, 78, 96, 97, 99, 101, 102, 103} | set(range(112, 128))        # no one pitch, one that moves by design, or (tubular bells, timpani) one that no partial has


BARS = set(range(8, 16)) | {98, 108, 112, 114}


def play(sf, notes, work):
    """[(bank, program, key)] -> [mono, HOLD s]"""
    import mido, subprocess, wave
    m = mido.MidiFile(ticks_per_beat=480); t = mido.MidiTrack(); m.tracks.append(t); now = 0; last = None
    def at(s, msg):
        nonlocal now
        tk = int(round(s * 960)); msg.time = tk - now; now = tk; t.append(msg)
    for i, (b, p, k) in enumerate(notes):
        T = i * SLOT + .1; at(T - .05, mido.Message('control_change', control=120))
        if (b, p) != last: at(T - .04, mido.Message('control_change', control=0, value=b)); at(T - .03, mido.Message('program_change', program=p)); last = (b, p)
        at(T, mido.Message('note_on', note=k, velocity=100)); at(T + HOLD, mido.Message('note_off', note=k))
    at(len(notes) * SLOT + .2, mido.Message('control_change', control=1, value=0)); mid, wav = os.path.join(work, 't.mid'), os.path.join(work, 't.wav'); m.save(mid)
    subprocess.run(['fluidsynth', '-ni', '-o', 'synth.midi-bank-select=gs', '-R', '0', '-C', '0', '-g', '0.5', '-r', str(SR), '-F', wav, sf, mid], capture_output=True, check=True)
    w = wave.open(wav); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).mean(1).astype(np.float64); n = int(SLOT * SR); x = np.pad(x, (0, max(0, n * len(notes) - len(x))))
    return [x[int((i * SLOT + .13) * SR): int((i * SLOT + .1 + HOLD) * SR)] for i in range(len(notes))]


def cents(x, key, bar=False):
    """(cents the partials lie above the note, how much of them agree) or None. bar: bells and bars, whose upper partials are
    no multiples of the note, go by the lowest one"""
    f0 = 440 * 2 ** ((key - 69) / 12); e = np.sqrt(np.convolve(x ** 2, np.ones(480) / 480, 'same')); 
    if e.max() < 20: return None
    live = np.nonzero(e > e.max() * .03)[0]; x = x[: live[-1] + 1]
    if len(x) < .12 * SR: return None
    X = np.abs(np.fft.rfft(x * np.hanning(len(x)), N_FFT)); df = SR / N_FFT; top = X[int(40 / df):].max(); c = []; w = []
    for h in (1,) if bar else range(1, 7):
        a, b = (int(f0 * h * 2 ** (s / 1200) / df) for s in (-85, 85))
        if b >= len(X) - 1: break
        i = a + int(X[a:b + 1].argmax())
        if i in (a, b) or X[i] < .05 * top: continue
        q = np.log(X[i - 1:i + 2] + 1e-9); d = .5 * (q[0] - q[2]) / (q[0] - 2 * q[1] + q[2] - 1e-12)
        c.append(1200 * np.log2((i + d) * df / (f0 * h))); w.append(X[i])
    if not c or max(w) < .2 * top: return None
    c, w = np.array(c), np.array(w); o = np.argsort(c); v = float(c[o][np.searchsorted(np.cumsum(w[o]) / w.sum(), .5)]); same = float(w[np.abs(c - v) < 10].sum() / w.sum())
    return (v, same) if same >= .65 else None                          # detuned layers have no one pitch to go by


def survey(presets, sf, work, most=3):
    """presets: [(bank, program, [(lo, hi)] of the zones)] -> {(bank, program): [(lo, hi, cents, spread, notes)]}"""
    N = []; own = []
    for b, p, zs in presets:
        if p in SKIP or b == 128: continue
        for j, (lo, hi) in enumerate(zs):
            a, c = max(lo, 33), min(hi, 98)
            if a > c: continue
            for k in sorted({int(round(v)) for v in np.linspace(a, c, 2 + most)[1:-1]} if c - a > 3 else {(a + c) // 2}): N.append((b, p, k)); own.append((b, p, lo, hi))
    R = collections.defaultdict(list)
    for (b, p, k), o, x in zip(N, own, play(sf, N, work)):
        v = cents(x, k, p in BARS)
        if v: R[o].append(v[0])
    out = collections.defaultdict(list)
    for (b, p, lo, hi), v in R.items(): out[(b, p)].append((lo, hi, round(float(np.median(v)), 1), round(float(max(v) - min(v)), 1), len(v)))
    return dict(out)


def fix(presets, work, sf2, tol=8.0, wide=14.0):
    """retune the zones whose partials agree that they are off -> {(bank, program): [(lo, hi, cents)]}"""
    done = collections.defaultdict(list)
    for _ in range(2):
        f = os.path.join(work, 'pt.sf2'); sf2.write(f, presets, 'tune'); P = [(p.bank, p.program, sorted({(z.keylo, z.keyhi) for ins, *_ in p.layers for z in ins.zones})) for p in presets if p.bank != 128]; S = survey(P, f, work); n = 0
        for p in presets:
            for lo, hi, c, sp, k in S.get((p.bank, p.program), []) if p.bank != 128 else []:
                if abs(c) <= (tol if sp < 6 else wide) or sp > max(12, .5 * abs(c)): continue
                for ins, *_ in p.layers:
                    for z in ins.zones:
                        if (z.keylo, z.keyhi) != (lo, hi): continue
                        g = z.gens; t = g.get('coarseTune', 0) * 100 + g.get('fineTune', 0) - int(round(c)); q = int(np.trunc(t / 100)) if abs(t) > 99 else 0; g['fineTune'] = t - 100 * q; g['coarseTune'] = q
                        if not q: g.pop('coarseTune')
                done[(p.bank, p.program)].append((lo, hi, -int(round(c)))); n += 1
        if not n: break
    return dict(done)


if __name__ == '__main__':
    import sf2, gm
    R = sf2.Reader(sys.argv[1]); least = float(sys.argv[2]) if len(sys.argv) > 2 else 8.0; w = tempfile.mkdtemp()
    try:
        P = [(b, p, [(k, min(k + 4, 98)) for k in range(36, 97, 5)]) for n, b, p in R.presets() if b != 128]
        for (b, p), z in sorted(survey(P, sys.argv[1], w, 1).items(), key=lambda t: (t[0][1], t[0][0])):
            bad = [(lo + 2, c) for lo, hi, c, sp, k in z if abs(c) > least]
            if bad: print(f'{b}:{p}'.ljust(7), gm.GM[p][:24].ljust(24), 'key: cents', bad)
    finally: shutil.rmtree(w, ignore_errors=True)
