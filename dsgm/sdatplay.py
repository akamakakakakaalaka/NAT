"""A Nintendo DS SDAT sequence player: SSEQ interpreter, SBNK instruments, SWAR samples, the DS envelope and
volume curves, rendered with numpy.

The timing, envelope and volume rules follow the DS sound driver (as documented by the NitroSDK-compatible
players, e.g. SSEQPlayer): the sequencer and envelopes update every 64*2728 ARM7 cycles (~192 Hz), the tempo
counter adds the tempo each update and steps one tick per 240 (48 ticks per quarter note), envelope levels are
kept in 1/128 of a centibel-ish unit (0.1 dB * 128) from -92544 (silent) to 0.

render(sdat, seq_index, seconds) -> (stereo float32 array, notes list, info)
"""
import ctypes, os, math
import numpy as np
import ndspy.soundArchive as sa
import ndspy.soundSequence as ss
import ndspy.soundBank as sb


def _e0_fix():
    """ndspy reads 0xE0 (modulation delay) with a 1-byte argument; the Nitro format gives it 16 bits, so a track that
    uses it (Retro Game Challenge's do, at every track start) went out of step and failed on a bogus event"""
    C = ss._EVENT_TYPES[0xE0]
    C.dataLength = 3
    C.fromData = classmethod(lambda cls, type, data, startOffset=0: cls(int.from_bytes(data[startOffset + 1:startOffset + 3], 'little')))
    C.save = lambda self, eventsToOffsets=None: bytes([0xE0]) + int(self.value).to_bytes(2, 'little')
_e0_fix()

SR = 32728                                   # DS mixer output rate
FRAME = 64 * 2728 / 33513982                 # seconds per sound-driver update (~5.2 ms)
AMPL_MIN = -92544

_lib = ctypes.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'libdsadpcm.so'))
_lib.ds_ima_decode.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p]

# ---------------------------------------------------------------- DS conversion tables
def _db_square(i):                           # SNDi_DecibelSquareTable: volume^2 in 0.1 dB, floor -72.3 dB
    if i <= 0: return -723
    return max(-723, int(round(400 * math.log10(i / 127.0))))
DB_SQ = [_db_square(i) for i in range(128)]
_ATK = [0x00, 0x01, 0x05, 0x0E, 0x1A, 0x26, 0x33, 0x3F, 0x49, 0x54, 0x5C, 0x64, 0x6D, 0x74, 0x7B, 0x7F, 0x84, 0x89, 0x8F]
def cnv_attack(a): return _ATK[0x7F - a] if a >= 0x6D else 0xFF - a
def cnv_fall(f):
    if f == 0x7F: return 0xFFFF
    if f == 0x7E: return 0x3C00
    if f < 0x32: return f * 2 + 1
    return 0x1E00 // (0x7E - f)
def cnv_sust(s): return DB_SQ[s] << 7

def envelope(atk, dec, sus, rel, held_frames, max_frames=4000):
    """per-frame level (0.1 dB units) for a note held for held_frames updates, then released; ends at silence"""
    a = cnv_attack(atk); d = cnv_fall(dec); sl = cnv_sust(sus); r = cnv_fall(rel)
    amp = AMPL_MIN; out = []; phase = 0 if a else 1
    if a == 0: amp = 0
    n = 0
    while n < max_frames:
        if n >= held_frames: phase = 3
        if phase == 0:
            amp = (a * amp) // 255
            if amp == 0: phase = 1
        elif phase == 1:
            amp -= d
            if amp <= sl: amp = sl; phase = 2
        elif phase == 3:
            amp -= r
            if amp <= AMPL_MIN: break
        out.append(amp); n += 1
    return np.array(out, np.float64) / 128.0

# ---------------------------------------------------------------- waves
def decode_swav(w):
    """-> (int16 samples, rate, loop_start or None)"""
    data = bytes(w.data)
    if w.waveType == 0:
        x = (np.frombuffer(data, np.int8).astype(np.int16) << 8)
        ls = w.loopOffset * 4
    elif w.waveType == 1:
        x = np.frombuffer(data[:len(data) // 2 * 2], '<i2').copy()
        ls = w.loopOffset * 2
    else:
        buf = np.frombuffer(data, np.uint8).copy(); out = np.empty(2 * len(buf), np.int16)
        k = _lib.ds_ima_decode(buf.ctypes.data, len(buf), out.ctypes.data); x = out[:k]
        ls = max(0, (w.loopOffset * 4 - 4) * 2)
    return x, w.sampleRate, (ls if w.isLooped and ls < len(x) - 4 else None)

class Bank:
    def __init__(self, sdat, bank_id):
        name, self.sbnk = sdat.banks[bank_id]
        self.name = name; self.swars = []
        for wa in self.sbnk.waveArchiveIDs:
            self.swars.append(sdat.waveArchives[wa][1] if wa is not None and 0 <= wa < len(sdat.waveArchives) and sdat.waveArchives[wa][1] else None)
        self.cache = {}

    def wave(self, archive_slot, wave_id):
        k = (archive_slot, wave_id)
        if k not in self.cache:
            try:
                swar = self.swars[archive_slot]; self.cache[k] = decode_swav(swar.waves[wave_id])
            except Exception:
                self.cache[k] = None
        return self.cache[k]

    def notedef(self, prg, key):
        """the NoteDefinition that plays key on program prg (None if empty)"""
        ins = self.sbnk.instruments
        if prg >= len(ins) or ins[prg] is None: return None, None
        i = ins[prg]
        if isinstance(i, sb.SingleNoteInstrument): return i.noteDefinition, 'single'
        if isinstance(i, sb.RangeInstrument):
            j = key - i.firstPitch
            if 0 <= j < len(i.noteDefinitions): return i.noteDefinitions[j], 'drum'
            return None, None
        if isinstance(i, sb.RegionalInstrument):
            for r in i.regions:
                if key <= r.lastPitch: return r.noteDefinition, 'split'
            return None, None
        return None, None

# ---------------------------------------------------------------- PSG
def psg_wave(nd, n, freq):
    if nd.type == sb.NoteType.PSG_SQUARE_WAVE:
        duty = (nd.dutyCycle if hasattr(nd, 'dutyCycle') else nd.waveID) & 7
        ph = (np.arange(n) * freq / SR) % 1.0
        return np.where(ph < (duty + 1) / 8.0, 1.0, -1.0).astype(np.float32) * 0.5
    # white noise: 15-bit LFSR stepped at the note's rate
    rng = np.random.default_rng(1234)
    steps = np.floor(np.arange(n) * max(freq, 1.0) / SR).astype(np.int64)
    vals = rng.choice([-0.5, 0.5], size=int(steps[-1]) + 2 if n else 1).astype(np.float32)
    return vals[steps]

# ---------------------------------------------------------------- sequencer
# ndspy names some commands after older docs: 0xC4 "Portamento" is pitch bend, 0xC5 "PortamentoRange" is the
# bend range, 0xC9 "PortamentoFrom" is the portamento key.
class Track:
    def __init__(self, num, pc):
        self.num = num; self.pc = pc; self.wait = 0; self.prg = 0; self.vol = 127; self.expr = 127; self.pan = 64
        self.bend = 0; self.brange = 2; self.transpose = 0; self.notewait = True; self.tie = False
        self.porta = False; self.porta_key = 60; self.porta_time = 0
        self.mod_depth = 0; self.mod_speed = 16; self.mod_type = 0; self.mod_range = 1; self.mod_delay = 0
        self.atk = self.dec = self.sus = self.rel = None; self.sweep = 0
        self.loops = []; self.calls = []; self.alive = True; self.cmp = True; self.skip = False; self.tie_note = None

_CMP = {'VariableEqualSequenceEvent': lambda a, b: a == b, 'VariableNotEqualSequenceEvent': lambda a, b: a != b,
        'VariableGreaterThanSequenceEvent': lambda a, b: a > b, 'VariableGreaterThanOrEqualSequenceEvent': lambda a, b: a >= b,
        'VariableLessThanSequenceEvent': lambda a, b: a < b, 'VariableLessThanOrEqualSequenceEvent': lambda a, b: a <= b}

def sequence(sdat, seq_index, seconds=30.0, seed=7):
    """run the sequence; -> list of note dicts (times in seconds, sound-frame accurate), info"""
    name, seq = sdat.sequences[seq_index]
    if not seq.parsed: seq.parse()
    ev = seq.events; idx = {id(e): i for i, e in enumerate(ev)}
    rng = np.random.default_rng(seed)
    tracks = [Track(0, 0)]; tempo = 120; var = [-1] * 32
    notes = []; tick = 0; frame = 0; tcount = 0; tempos = [(0.0, 120)]
    maxf = int(seconds / FRAME) + 1; loop_at = None

    def note(t, key, vel, dur):
        key += t.transpose
        if not 0 <= key < 128: return
        if t.tie and t.tie_note is not None:
            tn = t.tie_note; tn['glide_to'] = key; t.porta_key = key; return
        n = dict(t=frame * FRAME, tick=tick, track=t.num, prg=t.prg, key=key, vel=vel, dur_ticks=dur, vol=t.vol,
                 expr=t.expr, pan=t.pan, bend=t.bend, brange=t.brange,
                 porta_from=(t.porta_key if t.porta else None), porta_time=t.porta_time,
                 mod=(t.mod_depth, t.mod_speed, t.mod_type, t.mod_range, t.mod_delay),
                 adsr=(t.atk, t.dec, t.sus, t.rel), tempo=tempo, sweep=t.sweep, tie=t.tie)
        notes.append(n); t.porta_key = key
        if t.tie: t.tie_note = n

    while frame < maxf and any(t.alive for t in tracks):
        tcount += tempo
        while tcount >= 240:
            tcount -= 240
            for t in list(tracks):
                if not t.alive: continue
                if t.wait > 0:
                    t.wait -= 1
                    if t.wait > 0: continue
                steps = 0
                while t.alive and t.wait == 0 and steps < 20000:
                    steps += 1
                    if t.pc >= len(ev): t.alive = False; break
                    e = ev[t.pc]; t.pc += 1; T = type(e); tn = T.__name__
                    if t.skip:
                        t.skip = False; continue
                    if T is ss.NoteSequenceEvent:
                        note(t, e.pitch, e.velocity, e.duration)
                        if t.notewait: t.wait = e.duration
                    elif T is ss.RestSequenceEvent: t.wait = e.duration
                    elif T is ss.InstrumentSwitchSequenceEvent: t.prg = e.instrumentID
                    elif T is ss.BeginTrackSequenceEvent:
                        j = idx.get(id(e.firstEvent))
                        if j is not None: tracks.append(Track(e.trackNumber, j))
                    elif T is ss.JumpSequenceEvent:
                        j = idx.get(id(e.destination))
                        if j is None: t.alive = False
                        else:
                            if j < t.pc and loop_at is None: loop_at = frame * FRAME
                            t.pc = j
                    elif T is ss.CallSequenceEvent:
                        j = idx.get(id(e.destination))
                        if j is not None and len(t.calls) < 3: t.calls.append(t.pc); t.pc = j
                    elif T is ss.ReturnSequenceEvent:
                        if t.calls: t.pc = t.calls.pop()
                    elif T is ss.EndTrackSequenceEvent: t.alive = False
                    elif T is ss.TempoSequenceEvent:
                        tempo = max(1, e.value); tempos.append((frame * FRAME, tempo))
                    elif T is ss.TrackVolumeSequenceEvent: t.vol = e.value
                    elif T is ss.ExpressionSequenceEvent: t.expr = e.value
                    elif T is ss.PanSequenceEvent: t.pan = e.value
                    elif T is ss.PortamentoSequenceEvent: t.bend = e.value if e.value < 128 else e.value - 256
                    elif T is ss.PortamentoRangeSequenceEvent: t.brange = e.value
                    elif T is ss.TransposeSequenceEvent: t.transpose = e.value if e.value < 128 else e.value - 256
                    elif T is ss.MonoPolySequenceEvent: t.notewait = (int(e.value) == 1)
                    elif T is ss.TieSequenceEvent:
                        t.tie = bool(e.value); t.tie_note = None
                    elif T is ss.PortamentoFromSequenceEvent: t.porta_key = e.value + t.transpose; t.porta = True
                    elif T is ss.PortamentoOnOffSequenceEvent: t.porta = bool(e.value)
                    elif T is ss.PortamentoDurationSequenceEvent: t.porta_time = e.value
                    elif T is ss.VibratoDepthSequenceEvent: t.mod_depth = e.value
                    elif T is ss.VibratoSpeedSequenceEvent: t.mod_speed = e.value
                    elif T is ss.VibratoTypeSequenceEvent: t.mod_type = e.value
                    elif T is ss.VibratoRangeSequenceEvent: t.mod_range = e.value
                    elif T is ss.VibratoDelaySequenceEvent: t.mod_delay = e.value
                    elif T is ss.AttackRateSequenceEvent: t.atk = e.value
                    elif T is ss.DecayRateSequenceEvent: t.dec = e.value
                    elif T is ss.SustainRateSequenceEvent: t.sus = e.value
                    elif T is ss.ReleaseRateSequenceEvent: t.rel = e.value
                    elif T is ss.SweepPitchSequenceEvent: t.sweep = e.value
                    elif T is ss.BeginLoopSequenceEvent: t.loops.append([t.pc, e.loopCount])
                    elif T is ss.EndLoopSequenceEvent:
                        if t.loops:
                            lp = t.loops[-1]
                            if lp[1] == 0:
                                if loop_at is None: loop_at = frame * FRAME
                                t.pc = lp[0]
                            else:
                                lp[1] -= 1
                                if lp[1] > 0: t.pc = lp[0]
                                else: t.loops.pop()
                    elif T is ss.IfSequenceEvent:
                        if not t.cmp: t.skip = True
                    elif T is ss.RandomSequenceEvent:
                        r = int(rng.integers(min(e.randMin, e.randMax), max(e.randMin, e.randMax) + 1))
                        if e.subType <= 0x7F:
                            note(t, e.subType, e.args[0] if e.args else 100, r)
                            if t.notewait: t.wait = r
                        elif e.subType == 0x80: t.wait = r
                    elif T is ss.FromVariableSequenceEvent:
                        if e.subType == 0x80: t.wait = max(0, var[e.variableID % 32])
                    elif tn.startswith('Variable'):
                        try:
                            vid = e.variableID % 32; v = e.value
                            if tn in _CMP: t.cmp = _CMP[tn](var[vid], v)
                            elif 'Assignment' in tn: var[vid] = v
                            elif 'Addition' in tn: var[vid] += v
                            elif 'Subtraction' in tn: var[vid] -= v
                            elif 'Multiplication' in tn: var[vid] *= v
                            elif 'Division' in tn and v: var[vid] = int(var[vid] / v)
                            elif 'Shift' in tn: var[vid] = var[vid] << v if v >= 0 else var[vid] >> -v
                            elif 'Rand' in tn: var[vid] = int(rng.integers(0, abs(v) + 1)) * (1 if v >= 0 else -1)
                        except Exception: pass
            tick += 1
        frame += 1
    tps = lambda tm: 240.0 / tm * FRAME          # seconds per tick at tempo tm
    for n in notes:
        n['dur'] = n['dur_ticks'] * tps(max(n['tempo'], 1))
    info = dict(name=name, bank=seq.bankID, volume=seq.volume, tempos=tempos, loop_at=loop_at, frames=frame,
                ended=not any(t.alive for t in tracks), seconds=frame * FRAME)
    return notes, info

# ---------------------------------------------------------------- synthesis
def _resample(x, ratio, n, loop):
    """x played at ratio (output samples advance ratio input samples), n output samples, looping from loop"""
    pos = np.arange(n, dtype=np.float64) * ratio
    L = len(x)
    if loop is not None and L - loop > 1:
        over = pos >= L
        pos[over] = loop + np.mod(pos[over] - loop, L - loop)
    else:
        n2 = int(np.searchsorted(pos, L - 1))
        pos = pos[:n2]
    i = pos.astype(np.int64); f = (pos - i).astype(np.float32)
    i1 = np.minimum(i + 1, L - 1)
    if loop is not None: i1 = np.where(i + 1 >= L, loop, i + 1)
    xf = x.astype(np.float32) / 32768.0
    return xf[i] * (1 - f) + xf[i1] * f

def render(sdat, seq_index, seconds=30.0, sr=SR, banks=None, return_notes=True):
    notes, info = sequence(sdat, seq_index, seconds)
    seq_name, seq = sdat.sequences[seq_index]
    banks = banks if banks is not None else {}
    bid = seq.bankID
    if bid not in banks:
        try: banks[bid] = Bank(sdat, bid)
        except Exception: banks[bid] = None
    bank = banks[bid]
    n_out = int(seconds * sr) + 1
    out = np.zeros((n_out, 2), np.float32)
    seqvol = DB_SQ[min(127, seq.volume)]
    if bank is None: return out, notes, info
    for nt in notes:
        nd, kind = bank.notedef(nt['prg'] % 128, nt['key'])
        nt['kind'] = kind
        if nd is None: nt['wave'] = None; continue
        nt['wave'] = (nd.waveArchiveIDID, nd.waveID, int(nd.type)) if nd.type == sb.NoteType.PCM else (None, nd.waveID, int(nd.type))
        nt['root'] = nd.pitch; nt['def_pan'] = nd.pan
        nt['nd_adsr'] = (nd.attack, nd.decay, nd.sustain, nd.release)
        start = int(nt['t'] * sr)
        if start >= n_out: continue
        a = [ov if ov is not None and ov != 255 else d for ov, d in zip(nt['adsr'], nt['nd_adsr'])]
        held = max(1, int(round(nt['dur'] / FRAME)))
        env = envelope(a[0], a[1], a[2], a[3], held)                # per frame, 0.1 dB
        if len(env) == 0: continue
        nframes = len(env); n = min(int(nframes * FRAME * sr) + 1, n_out - start)
        if n <= 0: continue
        semis = nt['key'] - nd.pitch + nt['bend'] * nt['brange'] / 128.0
        if nd.type == sb.NoteType.PCM:
            w = bank.wave(nd.waveArchiveIDID, nd.waveID)
            if w is None: continue
            x, rate, loop = w
            if len(x) < 2: continue
            base_ratio = rate / sr
            # portamento: glide from porta_from over the note (or porta_time)
            if nt['porta_from'] is not None and nt['porta_from'] != nt['key']:
                diff = nt['porta_from'] - nt['key']
                gl = (nt['porta_time'] ** 2 * abs(diff)) >> 11 if nt['porta_time'] else held
                glide_s = max(1, gl) * FRAME
                tt = np.arange(n) / sr
                semi_t = semis + diff * np.clip(1 - tt / glide_s, 0, 1)
                ratio_t = base_ratio * 2 ** (semi_t / 12)
                pos = np.concatenate([[0.0], np.cumsum(ratio_t[:-1])])
                L = len(x)
                if loop is not None and L - loop > 1:
                    over = pos >= L; pos[over] = loop + np.mod(pos[over] - loop, L - loop)
                else:
                    pos = pos[pos < L - 1]
                i = pos.astype(np.int64); f = (pos - i).astype(np.float32); xf = x.astype(np.float32) / 32768
                sig = xf[i] * (1 - f) + xf[np.minimum(i + 1, L - 1)] * f
            else:
                sig = _resample(x, base_ratio * 2 ** (semis / 12), n, loop)
        else:
            freq = 440.0 * 2 ** (semis / 12)                      # PSG timer is 440*8 Hz at the root key
            if nd.type != sb.NoteType.PSG_SQUARE_WAVE: freq *= 8
            sig = psg_wave(nd, n, freq)
        n = min(n, len(sig))
        if n <= 0: continue
        sig = sig[:n]
        # volume in 0.1 dB: velocity, track volume, expression, sequence volume, envelope; mod LFO on volume/pitch ignored
        base = DB_SQ[nt['vel']] + DB_SQ[nt['vol']] + DB_SQ[nt['expr']] + seqvol
        fr = np.minimum((np.arange(n) / sr / FRAME).astype(np.int64), len(env) - 1)
        g = 10 ** ((base + env[fr]) / 200.0)
        # vibrato (pitch LFO) is approximated by leaving pitch steady; tremolo likewise
        pan = min(127, max(0, nt['pan'] + nd.pan - 64))
        gl_, gr_ = (127 - pan) / 127.0, pan / 127.0
        y = sig * g.astype(np.float32)
        out[start:start + n, 0] += y * gl_
        out[start:start + n, 1] += y * gr_
    return out * 0.6, notes, info

def _make_tolerant():
    """ripped SDATs often have unused files zeroed out; let those load as empty objects instead of failing"""
    import ndspy.soundSequenceArchive as ssar_m, ndspy.soundWaveArchive as swar_m, ndspy.soundStream as strm_m
    for mod, cname in ((ss, 'SSEQ'), (ssar_m, 'SSAR'), (sb, 'SBNK'), (swar_m, 'SWAR'), (strm_m, 'STRM')):
        C = getattr(mod, cname)
        if getattr(C, '_tolerant', False): continue
        def init(self, file=None, *a, _C=C, **k):
            try:
                _C.__init__(self, file, *a, **k); self.bad = False
            except Exception:
                _C.__init__(self, None, *a, **k); self.bad = True
        T = type(cname, (C,), {'__init__': init, '_tolerant': True})
        setattr(mod, cname, T)
_make_tolerant()

def load_sdat(b):
    return sa.SDAT(b)
