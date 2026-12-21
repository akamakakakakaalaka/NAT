"""Timbre features of every preset of a reference soundfont (ColomboGMGS2, Bill90's SoundFont), rendered with
FluidSynth: melodic presets play C4 (and C2/C6 for range), drum kits play every note 27-87.
usage: reffeat.py <soundfont.sf2> <out.json>"""
import sys, os, json, subprocess, tempfile, wave
import numpy as np, mido
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'gun_arr'))
import sf2
from audition import yin
SR = 32000
NOTE_S, GAP_S = 1.0, 0.5
DRUM_S = 0.6


def midi_for(slots, drums, path, tpq=480, bpm=60):
    """one long MIDI: melodic slots on channel 0 (CC0 bank, program, C4 then C2, C6), kits on channel 9"""
    mf = mido.MidiFile(ticks_per_beat=tpq); tr = mido.MidiTrack(); mf.tracks.append(tr)
    tr.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(bpm)))
    sec = lambda s: int(round(s * tpq * bpm / 60))
    plan = []; t = 0.0; pending = 0
    def at(dt): nonlocal pending; v = pending + sec(dt); pending = 0; return v
    for bank, prog in slots:
        tr.append(mido.Message('control_change', channel=0, control=0, value=bank, time=at(0)))
        tr.append(mido.Message('program_change', channel=0, program=prog, time=0))
        for note in (60, 36, 84):
            plan.append(('mel', bank, prog, note, t))
            tr.append(mido.Message('note_on', channel=0, note=note, velocity=100, time=sec(0.05)))
            tr.append(mido.Message('note_off', channel=0, note=note, velocity=0, time=sec(NOTE_S)))
            pending += sec(GAP_S); t += 0.05 + NOTE_S + GAP_S
    for prog in drums:
        tr.append(mido.Message('program_change', channel=9, program=prog, time=at(0)))
        for note in range(27, 88):
            plan.append(('drum', 128, prog, note, t))
            tr.append(mido.Message('note_on', channel=9, note=note, velocity=100, time=sec(0.05)))
            tr.append(mido.Message('note_off', channel=9, note=note, velocity=0, time=sec(DRUM_S)))
            t += 0.05 + DRUM_S
    tr.append(mido.Message('note_off', channel=0, note=0, velocity=0, time=sec(1)))
    mf.save(path)
    return plan


def render(sf, mid, wav):
    subprocess.run(['fluidsynth', '-ni', '-q', '-R', '0', '-C', '0', '-g', '0.6', '-r', str(SR), '-F', wav,
                    '-o', 'synth.polyphony=256', sf, mid], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    w = wave.open(wav); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, w.getnchannels()).astype(float)
    return a.mean(1) if a.ndim > 1 else a


def features(seg, f0_hint=None):
    """the same feature set for reference presets and KCEO instruments"""
    seg = np.asarray(seg, float)
    if len(seg) < 512 or np.abs(seg).max() < 30: return None
    env = np.sqrt(np.convolve(seg ** 2, np.ones(256) / 256, 'same'))
    pk = int(env.argmax()); peak = env[pk] + 1e-9
    attack = pk / SR
    tail = env[pk:]
    d = int(np.argmax(tail < peak * 0.25)) if (tail < peak * 0.25).any() else len(tail)
    decay = d / SR                                            # time to fall 12 dB after the peak
    sustain = float(np.median(env[min(len(env) - 1, int(0.6 * SR)):]) / peak) if len(env) > 0.7 * SR else 0.0
    n = min(len(seg), 8192); x = seg[pk:pk + n] if len(seg) - pk > 4096 else seg[:n]
    n = len(x); S = np.abs(np.fft.rfft(x * np.hanning(n))) + 1e-9; f = np.fft.rfftfreq(n, 1 / SR); P = S ** 2
    f0, ap = yin(x[:4096], SR, fmin=30, fmax=2500) if n >= 4096 else (None, 1.0)
    if not f0: f0 = f0_hint
    hp = []
    for h in range(1, 9):
        if not f0 or h * f0 > SR / 2 - 100: hp.append(-60.0); continue
        band = (f > h * f0 * 0.97) & (f < h * f0 * 1.03)
        hp.append(float(20 * np.log10(S[band].max())) if band.any() else -60.0)
    m = max(hp); hp = [max(-60.0, v - m) for v in hp]
    tot = P.sum()
    harm = sum(P[(f > h * f0 * 0.97) & (f < h * f0 * 1.03)].sum() for h in range(1, 9)) / tot if f0 else 0.0
    cen = float((P * f).sum() / tot)
    flat = float(np.exp(np.log(S).mean()) / S.mean())
    return dict(f0=float(f0) if f0 else None, aperiodic=float(ap), hp=hp, centroid=cen,
                centroid_ratio=float(cen / f0) if f0 else None, harmonicity=float(harm), flatness=flat,
                attack=float(attack), decay=float(decay), sustain=sustain,
                low=float(P[f < 150].sum() / tot), mid=float(P[(f >= 150) & (f < 2000)].sum() / tot),
                high=float(P[f >= 5000].sum() / tot), rms_db=float(20 * np.log10(np.sqrt((seg ** 2).mean()) + 1e-9)))


def analyse(sf_path, plan_slots, drums, work):
    mid = os.path.join(work, 'ref.mid'); wav = os.path.join(work, 'ref.wav')
    plan = midi_for(plan_slots, drums, mid)
    a = render(sf_path, mid, wav); os.remove(wav)
    out = {}
    for kind, bank, prog, note, t in plan:
        s = int((t + 0.05) * SR)
        L = NOTE_S + GAP_S - 0.05 if kind == 'mel' else DRUM_S
        f = features(a[s:s + int(L * SR)], 261.63 * 2 ** ((note - 60) / 12))
        out[f'{kind}:{bank}:{prog}:{note}'] = f
    return out


def main(sf_path, outp):
    R = sf2.Reader(sf_path)
    P = R.presets()
    slots = sorted({(b, p) for n, b, p in P if b < 128})
    drums = sorted({p for n, b, p in P if b == 128})
    names = {f'{b}:{p}': n for n, b, p in P}
    work = tempfile.mkdtemp(prefix='ref')
    res = {}
    for i in range(0, len(slots), 120):                 # chunks keep the renders a manageable size
        res.update(analyse(sf_path, slots[i:i + 120], [], work))
    for i in range(0, len(drums), 8):
        res.update(analyse(sf_path, [], drums[i:i + 8], work))
    json.dump(dict(soundfont=os.path.basename(sf_path), names=names, slots=[list(s) for s in slots], drums=drums, features=res),
              open(outp, 'w'))
    print(os.path.basename(sf_path), len(slots), 'melodic slots', len(drums), 'kits', sum(1 for v in res.values() if v), 'features')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])


def loads(sf):
    """True when FluidSynth loads the soundfont itself; on a failed load it plays its default font instead, silently"""
    import tempfile, os, mido
    w = tempfile.mkdtemp(prefix='ld')
    try:
        mf = mido.MidiFile(); tr = mido.MidiTrack(); mf.tracks.append(tr)
        tr.append(mido.Message('note_on', note=60, velocity=1, time=0)); tr.append(mido.Message('note_off', note=60, time=10))
        mf.save(os.path.join(w, 'l.mid'))
        r = subprocess.run(['fluidsynth', '-ni', '-r', str(SR), '-F', os.path.join(w, 'l.wav'), sf, os.path.join(w, 'l.mid')],
                           capture_output=True, text=True)
        return 'Failed to load' not in (r.stdout + r.stderr)
    finally:
        import shutil; shutil.rmtree(w, ignore_errors=True)
