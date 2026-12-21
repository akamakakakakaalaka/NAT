"""An independent listener for choosing and checking instruments.

classify.py learned what GM presets measure like (72 timbre features) and can take a chip wave for a trumpet. This
module asks audio models that never saw this project instead, on a short phrase played in the register the program is
written for:
  - CLAP (laion/clap-htsat-unfused): is this phrase like the same phrase on good GM soundfonts, and like the words
    "a trumpet"?
  - Audiobox Aesthetics (facebook/audiobox-aesthetics): trained on people's ratings of how good audio sounds
Needs torch + transformers + audiobox_aesthetics and the two checkpoints in $EAR_MODELS (clap/, aes/).

usage: ear.py calibrate <gm.sf2> <gm.sf2> [...]       how well it tells programs apart on fonts known to be good
       ear.py refs <out.npz> <gm.sf2> [...]           reference embeddings per GM program
       
"""
import os, sys, json, subprocess, tempfile, shutil, wave
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import gm, mido

SR = 48000; SLOT = 5.0                                    # seconds per phrase
MODELS = os.environ.get('EAR_MODELS', '/home/user/work/models')
CENTRE = {4: 36, 0: 60, 1: 76, 2: 60, 3: 55, 5: 60, 6: 60, 7: 58, 8: 60, 9: 74, 10: 67, 11: 60, 12: 60, 13: 60, 14: 60, 15: 60}
SPECIAL = {42: 48, 43: 38, 47: 43, 57: 52, 58: 38, 60: 55, 56: 67, 64: 72, 66: 55, 67: 46, 70: 48, 40: 72, 41: 64, 12: 64,
           11: 65, 14: 62, 15: 64, 46: 64, 45: 60, 87: 43, 71: 67, 68: 70, 69: 62}
HUMAN = {80: 'square wave synthesizer lead', 81: 'sawtooth synthesizer lead'}


def centre(p): return SPECIAL.get(p, CENTRE[p // 8])


def phrase(p):
    """[(start s, length s, key, velocity)]: a rising figure, a repeated note, then a held chord (or a held note)"""
    c = centre(p)
    ev = [(0.0, 0.28, c, 96), (0.3, 0.28, c + 4, 88), (0.6, 0.28, c + 7, 96), (0.9, 0.55, c + 12, 108), (1.5, 0.14, c + 7, 84),
          (1.65, 0.14, c + 7, 90), (1.8, 0.45, c + 5, 96), (2.3, 0.45, c - 5, 92)]
    mono = p // 8 in (4,) or 56 <= p <= 60 or 64 <= p <= 79
    ev += [(2.8, 1.5, k, 96) for k in ((c,) if mono else (c, c + 4, c + 7))]
    return ev


def render(sf, slots, work=None, gain=0.5):
    """slots: [(bank, preset program, GM program whose phrase to play)] -> [mono float32 at SR, each SLOT s long]"""
    own = work is None; work = work or tempfile.mkdtemp()
    try:
        m = mido.MidiFile(ticks_per_beat=480); t = mido.MidiTrack(); m.tracks.append(t)       # 120 bpm: 960 ticks a second
        ev = []
        for i, (b, q, p) in enumerate(slots):
            T = i * SLOT + 0.2
            ev += [(T - 0.15, 0, mido.Message('control_change', control=120)), (T - 0.12, 1, mido.Message('control_change', control=121)),
                   (T - 0.1, 2, mido.Message('control_change', control=0, value=b)), (T - 0.09, 3, mido.Message('program_change', program=q))]
            for s, d, k, v in phrase(p):
                ev += [(T + s, 5, mido.Message('note_on', note=k, velocity=v)), (T + s + d, 4, mido.Message('note_off', note=k))]
        ev.append((len(slots) * SLOT + 0.5, 9, mido.Message('control_change', control=1, value=0))); ev.sort(key=lambda e: (e[0], e[1]))
        now = 0
        for s, _, msg in ev:
            tk = int(round(s * 960)); msg.time = tk - now; now = tk; t.append(msg)
        mid, wav = os.path.join(work, 'e.mid'), os.path.join(work, 'e.wav'); m.save(mid)
        subprocess.run(['fluidsynth', '-ni', '-o', 'synth.midi-bank-select=mma' if any(b > 127 for b, *_ in slots) else 'synth.midi-bank-select=gs',
                        '-R', '0', '-C', '0', '-g', str(gain), '-r', str(SR), '-F', wav, sf, mid], capture_output=True, check=True)
        w = wave.open(wav); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).mean(1).astype(np.float32) / 32768
        n = int(SLOT * SR); x = np.pad(x, (0, max(0, n * len(slots) + SR - len(x))))
        return [x[int((i * SLOT + 0.19) * SR): int((i * SLOT + 0.19) * SR) + int((SLOT - 0.25) * SR)] for i in range(len(slots))]
    finally:
        if own: shutil.rmtree(work, ignore_errors=True)


GROOVE = ([(b * .5, k, v) for b, k, v in ((0, 36, 112), (2, 36, 100), (3, 36, 92), (1, 38, 112), (3.5, 38, 80), (4, 36, 112), (6, 36, 104), (5, 38, 114))]
          + [(i * .25, 46 if i == 7 else 42, 92 if i % 2 == 0 else 72) for i in range(8)] + [(2 + i * .25, 51, 88) for i in range(4)]
          + [(3 + i * .125, k, 100) for i, k in enumerate((50, 50, 48, 47, 45, 43, 41))] + [(4.0, 49, 112), (4.0, 36, 112)])


def render_kits(sf, progs, work=None, gain=0.5):
    """the same groove (hats, kick, snare, ride, a tom fill, a crash) on each bank-128 program, SLOT s each"""
    own = work is None; work = work or tempfile.mkdtemp()
    try:
        m = mido.MidiFile(ticks_per_beat=480); t = mido.MidiTrack(); m.tracks.append(t); ev = []
        for i, q in enumerate(progs):
            T = i * SLOT + 0.2; ev += [(T - .15, 0, mido.Message('control_change', channel=9, control=120)), (T - .1, 1, mido.Message('program_change', channel=9, program=q))]
            for s, k, v in GROOVE: ev += [(T + s, 5, mido.Message('note_on', channel=9, note=k, velocity=v)), (T + s + .08, 4, mido.Message('note_off', channel=9, note=k))]
        ev.append((len(progs) * SLOT + .5, 9, mido.Message('control_change', control=1, value=0))); ev.sort(key=lambda x: (x[0], x[1])); now = 0
        for s, _, msg in ev: tk = int(round(s * 960)); msg.time = tk - now; now = tk; t.append(msg)
        mid, wav = os.path.join(work, 'k.mid'), os.path.join(work, 'k.wav'); m.save(mid)
        subprocess.run(['fluidsynth', '-ni', '-R', '0', '-C', '0', '-g', str(gain), '-r', str(SR), '-F', wav, sf, mid], capture_output=True, check=True)
        w = wave.open(wav); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).mean(1).astype(np.float32) / 32768
        n = int(SLOT * SR); x = np.pad(x, (0, max(0, n * len(progs) + SR - len(x))))
        return [x[int((i * SLOT + .19) * SR): int((i * SLOT + .19) * SR) + int((SLOT - .25) * SR)] for i in range(len(progs))]
    finally:
        if own: shutil.rmtree(work, ignore_errors=True)


def level(x, db=-20.0):
    r = float(np.sqrt((x ** 2).mean())); return x if r < 1e-5 else np.clip(x * (10 ** (db / 20) / r), -1, 1)


class Clap:
    def __init__(self, threads=4):
        import torch
        from transformers import ClapModel, ClapProcessor
        torch.set_num_threads(threads); self.t = torch
        d = os.path.join(MODELS, 'clap'); self.m = ClapModel.from_pretrained(d).eval(); self.p = ClapProcessor.from_pretrained(d)

    @staticmethod
    def _out(e):
        e = e if hasattr(e, 'norm') else e.pooler_output
        return (e / e.norm(dim=-1, keepdim=True)).numpy()

    def audio(self, clips, bs=16):
        out = []
        with self.t.inference_mode():
            for i in range(0, len(clips), bs):
                f = self.p.feature_extractor([level(c) for c in clips[i:i + bs]], sampling_rate=SR, return_tensors='pt')
                out.append(self._out(self.m.get_audio_features(**f)))
        return np.concatenate(out)

    def text(self, words):
        with self.t.inference_mode():
            f = self.p.tokenizer(words, padding=True, return_tensors='pt'); return self._out(self.m.get_text_features(**f))


class Aesthetics:
    """predicted human ratings 1-10: PQ production quality, CE content enjoyment (PC complexity, CU usefulness)"""
    def __init__(self, threads=4):
        import torch
        from audiobox_aesthetics.infer import initialize_predictor
        torch.set_num_threads(threads); self.t = torch; self.m = initialize_predictor(os.path.join(MODELS, 'aes', 'checkpoint.pt'))

    def __call__(self, clips, bs=8):
        out = []
        for i in range(0, len(clips), bs):
            out += self.m.forward([dict(path=self.t.from_numpy(level(c)).float()[None], sample_rate=SR) for c in clips[i:i + bs]])
        return out


def words(p): return 'the sound of a ' + HUMAN.get(p, gm.GM[p].split(' (')[0].lower().rstrip(' 12345678')) + ' playing a melody'


def calibrate(fonts):
    C = Clap(); S = [(0, p, p) for p in range(112)]
    E = [C.audio(render(f, S)) for f in fonts]; T = C.text([words(p) for p in range(112)])
    for i, f in enumerate(fonts):
        R = np.mean([E[j] for j in range(len(fonts)) if j != i], 0); R /= np.linalg.norm(R, axis=1, keepdims=True)
        for nm, M in (('other fonts', E[i] @ R.T), ('words', E[i] @ T.T)):
            M = M - M.mean(0)                              # some programs are close to everything
            rk = np.array([(M[p] > M[p, p]).sum() for p in range(112)]); fam = np.mean([M[p].argmax() // 8 == p // 8 for p in range(112)])
            print(f'{os.path.basename(f)[:24]:24s} vs {nm:12s} exact {np.mean(rk == 0):.2f}  top5 {np.mean(rk < 5):.2f}  family {fam:.2f}  (chance 0.01 / 0.04 / 0.07)', flush=True)


def refs(out, fonts):
    C = Clap(); S = [(0, p, p) for p in range(128)]; E = np.stack([C.audio(render(f, S)) for f in fonts])
    np.savez(out, E=E, T=C.text([words(p) for p in range(128)]), fonts=np.array([os.path.basename(f) for f in fonts])); print(E.shape)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'calibrate': calibrate(a[1:])
    elif a[0] == 'refs': refs(a[1], a[2:])
