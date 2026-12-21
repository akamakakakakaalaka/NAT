"""Tuning of bars and bells. Their partials are not harmonics, so a period detector (verify.py) hears a strong upper partial
as the pitch or finds none. Here the partials of a note are laid over the same note of GM soundfonts on a log-frequency axis:
the shift that makes them line up is how far the preset is out of tune.
usage: belltune.py refs <out.npz> <gm.sf2>...
       belltune.py <sf2> [<sf2> ...]    offsets in cents per program against the reference fonts in $GM_REFS (':'-separated)"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
BELLS = (8, 9, 10, 11, 12, 13, 14, 98, 108, 112, 114); KEYS = (60, 67, 72, 79); SR = 44100; BIN = 5; MAX = 250
LF = np.arange(0, 1200 * np.log2(16000 / 150), BIN)


def spectrum(x):
    i = int(np.argmax(np.abs(x) > 0.1 * (np.abs(x).max() + 1e-9))); s = x[i + 600:i + 600 + 16384]
    if len(s) < 16384: s = np.pad(s, (0, 16384 - len(s)))
    S = np.abs(np.fft.rfft(s * np.hanning(len(s)), 131072)); f = 150 * 2 ** (LF / 1200) * 131072 / SR
    y = np.sqrt(np.interp(f, np.arange(len(S)), S)); k = np.exp(-0.5 * (np.arange(-12, 13) * BIN / 18.0) ** 2); y = np.convolve(y, k / k.sum(), 'same'); y -= y.mean()
    return y / (np.linalg.norm(y) + 1e-9)


def notes(sf, slots, work):
    """{(bank, program): [spectrum per key]}"""
    import mido, subprocess, wave
    m = mido.MidiFile(ticks_per_beat=480); t = mido.MidiTrack(); m.tracks.append(t); t.append(mido.Message('note_on', note=0, velocity=0, time=0))
    for b, p in slots:
        t += [mido.Message('control_change', control=0, value=b, time=0), mido.Message('program_change', program=p, time=48)]
        for k in KEYS: t += [mido.Message('note_on', note=k, velocity=100, time=48), mido.Message('note_off', note=k, time=432), mido.Message('control_change', control=120, time=96)]
    mid, wav = os.path.join(work, 'b.mid'), os.path.join(work, 'b.wav'); m.save(mid)
    subprocess.run(['fluidsynth', '-ni', '-R', '0', '-C', '0', '-g', '0.5', '-r', str(SR), '-F', wav, sf, mid], capture_output=True, check=True)
    w = wave.open(wav); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).mean(1) / 32768.0; out = {}; T = 0.0
    for s in slots:
        T += 0.05; out[s] = []                              # 960 ticks a second
        for k in KEYS: out[s].append(spectrum(x[int((T + 0.05) * SR):int((T + 0.6) * SR)])); T += 0.6
    return out


def offset(ours, refs):
    """(cents ours is sharp of the references, how well the partials line up there, how well as it is)"""
    n = MAX // BIN; C = np.zeros((len(refs), len(KEYS), 2 * n + 1))
    for a, r in enumerate(refs):
        for k in range(len(KEYS)):
            for j, d in enumerate(range(-n, n + 1)): C[a, k, j] = float(np.dot(np.roll(ours[k], -d), r[k]))
    m = C.mean((0, 1)); j = int(m.argmax()); per = [(int(c.argmax()) - n) * BIN for c in C.mean(0)]
    return (j - n) * BIN, float(m[j]), float(m[n]), per


def save_refs(out, fonts):
    import tempfile
    w = tempfile.mkdtemp(); S = [(0, p) for p in BELLS]; R = [notes(f, S, w) for f in fonts]
    np.savez(out, **{str(p): np.array([r[(0, p)] for r in R]).astype(np.float32) for p in BELLS})


def fix(presets, work, sf2, ref_p):
    """re-tune the bells of a font being built where the partials say so clearly: every key by the same amount and a much
    better match there. -> {(bank, program): cents}"""
    if not os.path.exists(ref_p): return {}
    R = np.load(ref_p); P = [p for p in presets if p.bank != 128 and p.program in BELLS]; tmp = os.path.join(work, 'bell.sf2'); sf2.write(tmp, P, 'b')
    N = notes(tmp, [(p.bank, p.program) for p in P], work); done = {}
    for p in P:
        o, a, z, per = offset(N[(p.bank, p.program)], list(R[str(p.program)]))
        if abs(o) < 15 or a < 0.55 or a - z < 0.04 or max(per) - min(per) > 25: continue
        for ins, *_ in p.layers:
            for zn in ins.zones:
                t = zn.gens.get('fineTune', 0) - o; k = int(np.floor((t + 50) / 100))
                zn.gens['overridingRootKey'] = zn.gens.get('overridingRootKey', zn.sample.root) - k; t -= 100 * k
                if t: zn.gens['fineTune'] = int(t)
                else: zn.gens.pop('fineTune', None)
        done[(p.bank, p.program)] = -o
    return done


if __name__ == '__main__':
    import tempfile
    if sys.argv[1] == 'refs': save_refs(sys.argv[2], sys.argv[3:]); sys.exit()
    F = os.environ['GM_REFS'].split(':'); w = tempfile.mkdtemp(); S = [(0, p) for p in BELLS]; R = {f: notes(f, S, w) for f in F}
    for sf in sys.argv[1:]:
        N = R.get(sf) or notes(sf, S, w); print(sf.split('/')[-1], sf.split('/')[-2])
        for s in S:
            o, a, z, per = offset(N[s], [R[f][s] for f in F if f != sf]); print(f'   {s[1]:3d}: {o:+4d} cents  match {a:.2f} (now {z:.2f})  per key {per}')
