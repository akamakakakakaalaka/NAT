"""Note-level transcription of any game that mixes with MP2000's engine (`Smsh` SoundInfo at *0x03007FF0),
read from the mixer's channel structs every frame (gsf2wav --probe). Works whether the game sequences
with MP2000 itself (Battle B-Daman) or with its own sequencer writing the channels (J-League Pocket).

PCM channel (0x40 bytes): status +0, volumes R/L +2/+3, key +8, envelope +9, midi key +0x11, velocity +0x12,
  frequency +0x20 (playback rate), wave +0x24, track +0x2C.   status: 0x80 start, 0x40 stop, 0x03 phase.
CGB channel: same layout; frequency +0x20 is the CGB register value, wave/duty +0x24, type +1.
"""
import os, sys, struct, subprocess, math, collections
HERE = os.path.dirname(os.path.abspath(__file__))
G2W = os.path.join(HERE, '..', '..', 'tools', 'gsf2wav')
sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools', 'trace'))
from psf import load


def probe(minigsf, frames, addr, count, tmp):
    subprocess.run([G2W, '--probe', minigsf, tmp, str(frames), '0', hex(addr), '4', str(count)],
                   check=True, stdout=subprocess.DEVNULL)
    d = open(tmp, 'rb').read(); os.remove(tmp)
    return [d[i * count * 4:(i + 1) * count * 4] for i in range(len(d) // (count * 4))]


def sound_info(minigsf, tmp):
    for fr in (60, 240, 600):
        w = probe(minigsf, fr, 0x03007FF0, 1, tmp)[-1]; p = struct.unpack('<I', w)[0]
        if 0x03000000 <= p < 0x03008000 or 0x02000000 <= p < 0x02040000:
            si = probe(minigsf, fr, p, 0x14, tmp)[-1]
            if si[:4] == b'Smsh':
                return dict(addr=p, maxchans=si[6], cgb=struct.unpack_from('<I', si, 0x1C)[0])
    raise RuntimeError('no MP2000 SoundInfo')


def capture(minigsf, frames, tmp):
    si = sound_info(minigsf, tmp)
    pcm = probe(minigsf, frames, si['addr'] + 0x50, 16 * si['maxchans'], tmp)
    cgb = probe(minigsf, frames, si['cgb'], 64, tmp) if (0x03000000 <= si['cgb'] < 0x03008000 or 0x02000000 <= si['cgb'] < 0x02040000) else []
    return si, pcm, cgb


def wave_info(rom, w):
    o = w - 0x08000000
    if not 0 <= o < len(rom) - 16: return None
    typ, st, freq, loop, size = struct.unpack_from('<HHIII', rom, o)
    return dict(type=typ, loop=bool(st & 0x4000) or bool(typ & 0x4000), freq=freq, loopstart=loop, size=size)


_OFFS = {}


def sample_offset(rom, w):
    """semitones between the sample's own pitch when played at its header rate and C (pitch class only,
    -6..+6): samples are not always tuned to C at that rate (J-League Pocket's sequencer sets frequencies
    directly from its own note numbers, and each sample sounds at its recorded pitch)"""
    if w in _OFFS: return _OFFS[w]
    import numpy as np
    from audition import yin
    o = w - 0x08000000; off = 0.0
    try:
        typ, st, freq, loop, size = struct.unpack_from('<HHIII', rom, o)
        d = np.frombuffer(rom[o + 16:o + 16 + min(size, 16384)], np.int8).astype(float)
        if (st & 0x4000) and loop < len(d) - 32:
            body = d[loop:]; d = np.concatenate([d] + [body] * (8192 // max(1, len(body)) + 1))
        if freq and len(d) > 2048:
            f0, ap = yin(d[:6000], freq / 1024.0, fmin=30, fmax=3000)
            if f0 and ap < 0.2:
                m = 69 + 12 * math.log2(f0 / 440.0) - 60
                off = ((m + 6) % 12) - 6
    except Exception:
        pass
    _OFFS[w] = off
    return off


CGB_KEY0 = 36    # CGB frequency register -> MIDI: f = 131072 / (2048 - x) Hz (pulse), 65536/(2048-x) (wave)


def transcribe(si, pcm, cgb, rom):
    """-> notes: dict(f0, f1, ch, kind, wave, midi, level, track, freq) ; frames are video frames after power-on"""
    notes = []
    nch = si['maxchans']
    def chans(frame, n):
        return [frame[64 * c:64 * c + 64] for c in range(n)]
    # PCM
    open_ = {}
    for f, fr in enumerate(pcm):
        for c, b in enumerate(chans(fr, nch)):
            st = b[0]; wav = struct.unpack_from('<I', b, 0x24)[0]; freq = struct.unpack_from('<I', b, 0x20)[0]
            lvl = b[2] + b[3]; env = b[9]
            cur = open_.get(c)
            active = st & 0x83 and not st & 0x40
            start = st & 0x80 or (active and (cur is None or cur['wave'] != wav))
            if cur is not None and (start or not active):
                cur['f1'] = f; notes.append(cur); open_.pop(c)
                cur = None
            if start:
                open_[c] = cur = dict(f0=f, ch=c, kind='pcm', wave=wav, freqs=[freq], level=lvl, env=[env], lr=(b[3], b[2]),
                                      key=b[8], mk=b[0x11], vel=b[0x12], track=struct.unpack_from('<I', b, 0x2C)[0])
            elif cur is not None:
                cur['freqs'].append(freq)
                cur['env'].append(env); cur['level'] = max(cur['level'], lvl)
    for c, cur in open_.items(): cur['f1'] = len(pcm); notes.append(cur)
    # CGB
    open_ = {}
    for f, fr in enumerate(cgb):
        for c, b in enumerate(chans(fr, 4)):
            st = b[0]; freq = struct.unpack_from('<I', b, 0x20)[0]
            cur = open_.get(c)
            active = st & 0x83 and not st & 0x40
            start = st & 0x80 or (active and cur is None)
            if cur is not None and (start or not active):
                cur['f1'] = f; notes.append(cur); open_.pop(c); cur = None
            if start:
                open_[c] = cur = dict(f0=f, ch=c, kind=['sq1', 'sq2', 'wave', 'noise'][c], wave=struct.unpack_from('<I', b, 0x24)[0],
                                      freqs=[freq], level=b[2] + b[3], env=[b[9]], key=b[8], mk=b[0x11], vel=b[0x12],
                                      track=struct.unpack_from('<I', b, 0x2C)[0])
            elif cur is not None:
                if len(cur['freqs']) < 12: cur['freqs'].append(freq)
                cur['env'].append(b[9]); cur['level'] = max(cur['level'], b[2] + b[3])
    for c, cur in open_.items(): cur['f1'] = len(cgb); notes.append(cur)
    # pitch
    for n in notes:
        head = n['freqs'][1:12] or n['freqs']
        fq = sorted(head)[len(head) // 2]
        n['freq'] = fq
        if n['kind'] == 'pcm':
            wi = wave_info(rom, n['wave'])
            n['midi'] = 60 + 12 * math.log2(fq * 1024.0 / wi['freq']) + sample_offset(rom, n['wave']) if wi and wi['freq'] and fq else None
            n['wloop'] = bool(wi and wi['loop'])
        elif n['kind'] in ('sq1', 'sq2', 'wave'):
            x = fq & 0x7FF
            hz = (131072 if n['kind'] != 'wave' else 65536) / max(1, 2048 - x)
            n['midi'] = float(n['mk']) if n['mk'] else (69 + 12 * math.log2(hz / 440.0) if hz > 0 else None)
        else:
            n['midi'] = None
        n['peak_env'] = max(n['env']) if n['env'] else 0
    notes.sort(key=lambda n: (n['f0'], n['ch']))
    return notes


def find_loop(notes, total, min_len=240, tol=2):
    """repeat of the onset sequence (sample + pitch, +-tol frames): the loop length with the fewest
    mismatches, and the earliest start from which onsets repeat. -> (start, length, mismatch rate)"""
    ev = collections.defaultdict(set)
    for n in notes:
        ev[n['f0']].add((n['wave'] if n['kind'] == 'pcm' else n['kind'], round(n['midi'] or 0)))
    on = sorted(ev)
    if len(on) < 8: return None
    def flags(L, S):
        out = []
        for f in on:
            if f < S or f + L >= total - 2: continue
            for k in ev[f]:
                out.append((f, any(k in ev.get(f + L + d, ()) for d in range(-tol, tol + 1))))
        return out
    S0 = on[0] + (on[-1] - on[0]) // 4
    best = None
    for L in range(min_len, (total - on[0]) // 2 + 1):
        fl = flags(L, S0)
        if len(fl) < 16: continue
        r = 1 - sum(x for _, x in fl) / len(fl)
        if best is None or r < best[0] - 0.005: best = (r, L)
    if best is None or best[0] > 0.08: return None
    L = best[1]
    fl = flags(L, 0)
    # earliest start: scanning back from the end, the last onset that fails to repeat (beyond jitter) ends the intro
    S = on[0]
    run_bad = [f for f, x in fl if not x]
    for f in run_bad:
        # an isolated miss inside a matching stretch is jitter; a miss followed by misses is the intro
        near = [x for g, x in fl if f - 60 <= g <= f + 60]
        if near and sum(1 for x in near if not x) / len(near) > 0.3: S = max(S, f + 1)
    S = min([f for f in on if f >= S], default=S)
    return S, L, round(best[0], 4)


if __name__ == '__main__':
    import json
    mg, frames = sys.argv[1], int(sys.argv[2])
    lib = None
    si, pcm, cgb = capture(mg, frames, '/tmp/_cap.bin' if len(sys.argv) < 4 else sys.argv[3])


# ---------------------------------------------------------------- KCE Osaka (J-League Pocket) PSG
# J-League Pocket's own sequencer writes the PSG registers itself (not through MP2000's CGB channels).
# Its voice structs (0x6C bytes, in IWRAM) start with the channel's SOUNDCNT bit mask and the two
# register addresses it writes; +0x33 is the note (pulse sounds at note + 36, wave at note + 24, via the
# table at 0x080626BC), +0x2A the channel volume (0 = silent).
KCEO_REGS = {0x04000064: 'sq1', 0x0400006C: 'sq2', 0x04000074: 'wave', 0x0400007C: 'noise'}
KCEO_GAIN = {'sq1': 1, 'sq2': 1, 'wave': 3, 'noise': 4}


def kceo_structs(minigsf, tmp, frame=300):
    w = probe(minigsf, frame, 0x03000000, 0x2000, tmp)[-1]
    W = struct.unpack('<%dI' % (len(w) // 4), w)
    found = {}
    for i in range(2, len(W)):
        k = KCEO_REGS.get(W[i])
        if k and k not in found and W[i - 1] == W[i] - (4 if k in ('sq2', 'noise') else 2) and W[i - 2] & 0xFF == 0:
            found[k] = 0x03000000 + 4 * i - 8
    return found


def kceo_psg(minigsf, frames, tmp):
    S = kceo_structs(minigsf, tmp)
    if not S: return []
    lo = min(S.values()); hi = max(S.values()) + 0x6C
    rows = probe(minigsf, frames, lo, (hi - lo) // 4, tmp)
    notes = []
    for kind, base in S.items():
        o = base - lo; cur = None; pv = 0; pn = None
        for f, r in enumerate(rows):
            v = r[o + 0x2A]; n = r[o + 0x33]
            start = v > 0 and (pv == 0 or v > pv or (n != pn and kind != 'noise'))
            if cur is not None and (start or v == 0):
                cur['f1'] = f; notes.append(cur); cur = None
            if start:
                midi = None if kind == 'noise' else float(n + (24 if kind == 'wave' else 36))
                cur = dict(f0=f, ch=kind, kind=kind, wave=0, freqs=[n], level=v, env=[v * KCEO_GAIN[kind]], key=n, mk=0, vel=0,
                           track=0, midi=midi, freq=n, peak_env=v * KCEO_GAIN[kind], timbre=r[o + 0x1F],
                           pitch=[r[o + 0x32] | r[o + 0x33] << 8])
            elif cur is not None:
                cur['env'].append(v * KCEO_GAIN[kind]); cur['peak_env'] = max(cur['peak_env'], v * KCEO_GAIN[kind])
                cur['pitch'].append(r[o + 0x32] | r[o + 0x33] << 8)
            pv, pn = v, n
        if cur is not None: cur['f1'] = len(rows); notes.append(cur)
    return notes


def kceo_layout(minigsf, tmp, frames=1800):
    """field offsets of the KCE Osaka PSG voice struct (four layouts exist: 0x6C, 0x74, 0x7C, 0x84 bytes), found from
    behaviour on the melodic voices: the note byte is mirrored two bytes earlier and changes at note starts; the
    volume byte (0-15) rises at those starts and decays in between."""
    S = kceo_structs(minigsf, tmp)
    mel = [S[k] for k in ('sq1', 'sq2', 'wave') if k in S]
    if not mel: return None
    size = (S['sq2'] - S['sq1']) if 'sq1' in S and 'sq2' in S else 0x6C
    lo = min(S.values()); hi = max(S.values()) + size
    rows = probe(minigsf, frames, lo, (hi - lo) // 4, tmp)
    A = [np.array([[r[b - lo + o] for o in range(size)] for r in rows], int) for b in mel]
    best_note = None
    for o in range(0x20, size):
        sc = 0
        for X in A:
            v = X[:, o]; pair = (X[:, o] == X[:, o - 2]).mean()
            ch = int((np.diff(v) != 0).sum())
            if pair > 0.9 and 8 <= np.median(v) <= 90 and ch >= 4: sc += ch
        if sc and (best_note is None or sc > best_note[0]): best_note = (sc, o)
    if not best_note: return None
    no = best_note[1]; best_vol = None
    for o in range(0x10, size):
        sc = 0
        for X in A:
            v = X[:, o]
            if v.max() > 15 or v.max() == 0: sc -= 50; continue
            nc = np.where(np.diff(X[:, no]) != 0)[0] + 1
            rises = np.where(np.diff(v) > 0)[0] + 1; falls = int((np.diff(v) < 0).sum())
            at = sum(1 for r in rises if np.any(np.abs(nc - r) <= 1))
            sc += 2 * at - (len(rises) - at) + 0.2 * falls
        if best_vol is None or sc > best_vol[0]: best_vol = (sc, o)
    return dict(size=size, note=no, pitch=no - 1, vol=best_vol[1])


import numpy as np


# ---------------------------------------------------------------- PSG from the registers (any layout)
TIMBRE_OFF = {0x6C: 0x1F, 0x74: 0x1F, 0x7C: 0x1F, 0x84: 0x23}     # wave-pattern number in the voice struct, per layout
WAVE_LEVEL = {0: 0, 1: 15, 2: 7.5, 3: 3.75, 4: 11.25, 5: 11.25, 6: 11.25, 7: 11.25}


def psg_from_registers(minigsf, frames, tmp):
    """PSG notes from the sound registers, read every frame (mGBA reads back the frequency registers too):
    pulse 1/2 (SOUND1CNT_H/X, SOUND2CNT_L/H), wave (SOUND3CNT_L/H/X), noise (SOUND4CNT_L/H), on bits in SOUNDCNT_X.
    A note starts when a channel turns on, its pitch moves by half a semitone or more, or its volume rises."""
    rows = [struct.unpack('<10I', r) for r in probe(minigsf, frames, 0x04000060, 10, tmp)]
    S = kceo_structs(minigsf, tmp)
    timbre = [0] * len(rows)
    if 'wave' in S and 'sq1' in S and 'sq2' in S:
        off = TIMBRE_OFF.get(S['sq2'] - S['sq1'])
        if off is not None:
            a = S['wave'] + off; al = a & ~3
            timbre = [r[a - al] for r in probe(minigsf, frames, al, 1, tmp)]
    h = lambda r, a: (r[(a - 0x60) // 4] >> (16 * (((a - 0x60) % 4) // 2))) & 0xFFFF
    notes = []
    chans = (('sq1', 0x62, 0x64, 0), ('sq2', 0x68, 0x6C, 1), ('wave', 0x72, 0x74, 2), ('noise', 0x78, 0x7C, 3))
    for kind, ra, rf, bit in chans:
        cur = None; pv = 0; pm = None; pn = None
        for f, r in enumerate(rows):
            on = (h(r, 0x84) >> bit) & 1
            if kind == 'wave':
                on = on and (h(r, 0x70) & 0x80); code = (h(r, 0x72) >> 13) & 7; v = WAVE_LEVEL[code]
            else:
                v = h(r, ra) >> 12
            x = h(r, rf) & 0x7FF
            if kind == 'noise':
                m = None; key = h(r, 0x7C) & 0xFF
            else:
                hz = (131072 if kind != 'wave' else 65536) / max(1, 2048 - x); m = 69 + 12 * math.log2(hz / 440.0); key = None
            active = bool(on) and v > 0
            start = active and (cur is None or v > pv or (m is not None and pm is not None and abs(m - pm) >= 0.5 and abs(m - cur['midi']) >= 0.5)
                                or (kind == 'noise' and key != pn))
            if cur is not None and (start or not active):
                cur['f1'] = f; notes.append(cur); cur = None
            if start:
                cur = dict(f0=f, ch=kind, kind=kind, wave=0, level=v, env=[v], key=key, mk=0, vel=0, track=0,
                           midi=round(m * 4) / 4 if m is not None else None, freq=x, peak_env=v,
                           pitch=[int(round((m or 0) * 256))], freqs=[x])
                if kind in ('sq1', 'sq2'): cur['duty'] = (h(r, ra) >> 6) & 3; cur['nrenv'] = h(r, ra) >> 8
                elif kind == 'wave': cur['timbre'] = timbre[f] if timbre[f] < 16 else 0; cur['wavevol'] = code
                else: cur['nr43'] = key; cur['nrenv'] = h(r, ra) >> 8
            elif cur is not None:
                cur['env'].append(v); cur['peak_env'] = max(cur['peak_env'], v); cur['pitch'].append(int(round((m or 0) * 256)))
            pv, pm, pn = (v if active else 0), m, key
        if cur is not None: cur['f1'] = len(rows); notes.append(cur)
    for n in notes:                         # a note's pitch: its median over the first frames (vibrato averages out)
        if n['midi'] is not None:
            p = sorted(n['pitch'][:12]); n['midi'] = round(p[len(p) // 2] / 256.0 * 4) / 4
    return notes
