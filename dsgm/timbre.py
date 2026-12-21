"""Timbre features shared by the reference soundfonts and the DS instruments.
Every preset is rendered by FluidSynth (midi_for: melodic presets play C4, C2, C6 for 1 s at velocity 100, 0.5 s
apart; drum kits play every key 27-87 for 0.6 s; every note starts from silence, all-sound-off first).
FEAT_V 2: version 1 used the KCEO reffeat.midi_for, which left out the gap between a slot's three notes, so the
C4 / C2 / C6 windows caught the following note (fixed; drum windows were right and are kept). The audio is band-limited to 7 kHz first, so the hi-fi reference sets
and the DS's 8-32 kHz samples are compared on the same footing.
features(seg) -> fixed-length float vector (+ a few named scalars)"""
import sys, os, subprocess, wave, tempfile
import numpy as np, mido
from scipy.signal import butter, sosfilt
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'port', 'kceo_sf')); sys.path.insert(0, os.path.join(HERE, '..', 'port', 'gun_arr'))
import reffeat
from audition import yin

SR = reffeat.SR
FEAT_V = 2


def midi_for(slots, drums, path, tpq=480, bpm=60):
    """the render plan as one MIDI file; returns [(kind, bank, prog, note, t)], the note sounding from t + 0.05 s"""
    ev = []; plan = []; t = 0.0
    for bank, prog in slots:
        for note in (60, 36, 84):
            plan.append(('mel', bank, prog, note, t))
            ev += [(t, 0, mido.Message('control_change', channel=0, control=120, value=0)),
                   (t, 1, mido.Message('control_change', channel=0, control=0, value=bank)),
                   (t, 2, mido.Message('program_change', channel=0, program=prog)),
                   (t + 0.05, 3, mido.Message('note_on', channel=0, note=note, velocity=100)),
                   (t + 0.05 + reffeat.NOTE_S, 4, mido.Message('note_off', channel=0, note=note, velocity=0))]
            t += 0.05 + reffeat.NOTE_S + reffeat.GAP_S
    for prog in drums:
        for note in range(27, 88):
            plan.append(('drum', 128, prog, note, t))
            ev += [(t, 0, mido.Message('control_change', channel=9, control=120, value=0)),
                   (t, 2, mido.Message('program_change', channel=9, program=prog)),
                   (t + 0.05, 3, mido.Message('note_on', channel=9, note=note, velocity=100)),
                   (t + 0.05 + reffeat.DRUM_S, 4, mido.Message('note_off', channel=9, note=note, velocity=0))]
            t += 0.05 + reffeat.DRUM_S
    ev.append((t + 1.0, 5, mido.Message('control_change', channel=0, control=121, value=0)))
    mf = mido.MidiFile(ticks_per_beat=tpq); tr = mido.MidiTrack(); mf.tracks.append(tr)
    tr.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(bpm)))
    last = 0
    for tm, _, msg in sorted(ev, key=lambda e: (e[0], e[1])):
        tick = int(round(tm * tpq * bpm / 60)); tr.append(msg.copy(time=tick - last)); last = tick
    mf.save(path)
    return plan
_SOS = butter(8, 7000, 'low', fs=SR, output='sos')
NMEL = 24


def _mel_fb(n_fft, sr=SR, n=NMEL, fmin=40, fmax=7000):
    mel = lambda f: 2595 * np.log10(1 + f / 700); imel = lambda m: 700 * (10 ** (m / 2595) - 1)
    pts = imel(np.linspace(mel(fmin), mel(fmax), n + 2)); f = np.fft.rfftfreq(n_fft, 1 / sr)
    fb = np.zeros((n, len(f)))
    for i in range(n):
        a, b, c = pts[i], pts[i + 1], pts[i + 2]
        fb[i] = np.clip(np.minimum((f - a) / (b - a), (c - f) / (c - b)), 0, None)
    return fb
_FB = {}


def mel(x, n_fft=2048):
    if n_fft not in _FB: _FB[n_fft] = _mel_fb(n_fft)
    x = np.asarray(x, float)
    if len(x) < n_fft: x = np.pad(x, (0, n_fft - len(x)))
    fr = [x[i:i + n_fft] * np.hanning(n_fft) for i in range(0, len(x) - n_fft + 1, n_fft // 2)][:16]
    P = np.mean([np.abs(np.fft.rfft(f)) ** 2 for f in fr], 0)
    m = 10 * np.log10(_FB[n_fft] @ P + 1e-9)
    return np.maximum(m - m.max(), -60) / 60.0


def features(seg, f0_hint=None):
    """-> (vector, info) or (None, None) for silence"""
    seg = sosfilt(_SOS, np.asarray(seg, float))
    if len(seg) < 1024 or np.abs(seg).max() < 30: return None, None
    env = np.sqrt(np.convolve(seg ** 2, np.ones(160) / 160, 'same')) + 1e-6
    pk = int(env.argmax()); peak = env[pk]
    edb = 20 * np.log10(env / peak)
    on = int(np.argmax(env > peak * 0.05))
    att = seg[on:on + int(0.06 * SR)]; std = seg[pk + int(0.05 * SR):pk + int(0.45 * SR)]
    if len(std) < 2048: std = seg[pk:]
    times = [0.02, 0.05, 0.1, 0.2, 0.35, 0.5, 0.7, 0.9]                      # envelope (dB re peak) after onset
    envc = [max(-60.0, float(edb[min(len(edb) - 1, on + int(t * SR))])) / 60.0 for t in times]
    attack = (pk - on) / SR
    x = std[:8192]; n = len(x)
    S = np.abs(np.fft.rfft(x * np.hanning(n))) + 1e-9; f = np.fft.rfftfreq(n, 1 / SR); P = S ** 2; tot = P.sum()
    f0, ap = yin(x[:4096], SR, fmin=30, fmax=2500) if n >= 4096 else (None, 1.0)
    hp = []
    for h in range(1, 9):
        if not f0 or h * f0 > 6800: hp.append(-60.0); continue
        band = (f > h * f0 * 0.97) & (f < h * f0 * 1.03)
        hp.append(float(20 * np.log10(S[band].max())) if band.any() else -60.0)
    m = max(hp); hp = [max(-60.0, v - m) / 60.0 for v in hp]
    harm = (sum(P[(f > h * f0 * 0.97) & (f < h * f0 * 1.03)].sum() for h in range(1, 9)) / tot) if f0 else 0.0
    cen = float((P * f).sum() / tot); flat = float(np.exp(np.log(S).mean()) / S.mean())
    zcr = float(np.mean(np.abs(np.diff(np.sign(std))) > 0)) if len(std) > 10 else 0.0
    oddeven = 0.0
    if f0:
        a = lambda hh: S[(f > hh * f0 * 0.97) & (f < hh * f0 * 1.03)].max() if ((f > hh * f0 * 0.97) & (f < hh * f0 * 1.03)).any() and hh * f0 < 6800 else 1e-9
        odd = sum(a(h) for h in (3, 5, 7)); even = sum(a(h) for h in (2, 4, 6)); oddeven = float(np.log10((odd + 1e-9) / (even + 1e-9)))
    inharm = float(1 - ap) if ap is not None else 0.0
    vec = np.concatenate([mel(att, 512), mel(std, 2048), envc, hp,
                          [np.log10(attack + 1e-3) / 3, np.log10(cen + 1) / 4, flat, harm, zcr * 10, np.clip(oddeven, -2, 2) / 2,
                           inharm, float(f0 is not None)]]).astype(np.float32)
    return vec, dict(f0=float(f0) if f0 else None, attack=attack, centroid=cen)


def analyse(sf_path, slots, drums, work, chunk=100):
    """features of every melodic slot (bank, program) at C4/C2/C6 and every drum key of the given kits"""
    if not reffeat.loads(sf_path):                    # else FluidSynth would measure its default font instead
        raise RuntimeError('FluidSynth cannot load ' + os.path.basename(sf_path))
    out = {}
    for i in range(0, len(slots), chunk):
        out.update(_run(sf_path, slots[i:i + chunk], [], work))
    for i in range(0, len(drums), 6):
        out.update(_run(sf_path, [], drums[i:i + 6], work))
    return out


def _run(sf_path, slots, drums, work):
    mid = os.path.join(work, 'r.mid'); wav = os.path.join(work, 'r.wav')
    plan = midi_for(slots, drums, mid)
    a = reffeat.render(sf_path, mid, wav); os.remove(wav)
    out = {}
    for kind, bank, prog, note, t in plan:
        s = int((t + 0.05) * SR)
        L = reffeat.NOTE_S + reffeat.GAP_S - 0.05 if kind == 'mel' else reffeat.DRUM_S
        v, inf = features(a[s:s + int(L * SR)])
        if v is not None:
            out[f'{kind}:{bank}:{prog}:{note}'] = dict(v=v.round(4).tolist(), f0=inf['f0'])
    return out
