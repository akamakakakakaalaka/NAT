"""The PSG bank of the hypothetical GAX engine, written as real GHX data and played by the real GHX driver.

The bank is GHX Ver.01206t (Spider-Man 2: The Sinister Six's driver bank). Every moved GAX instrument
becomes a native GHX instrument and every moved note a GHX pattern row, so all GHX tracker settings are
used as GHX uses them:

  instrument header   step count, step speed, NR12/NR42 envelope (initial volume, direction, period),
                      vibrato (delay, depth row of the driver's vibrato table, speed)
  macro steps         note offset (relative or absolute), volume-retrigger, duty, step speed, loop back
  pattern rows        note, instrument + 2-bit attenuation (x1, 1/2, 1/4, 1/16), speed effect yF
  sequence            pattern + transpose per channel, start list and loop list
  noise               absolute steps through the driver's NR43 table, NR42 envelope

What the bank gets per GAX era (each era keeps the earlier ones):
  A  GAX 1.99-2.0x  GHX as of 2001: one-step instruments with a fitted hardware envelope, duty, vibrato;
                    octave-blip lead attack, the lead's echo on the idle square at 1/4, chord arpeggios
                    when three pulse parts meet, note volume as attenuation
  B  GAX 2.1x-2.3   volume macros: the GAX volume envelope as timed volume-retrigger steps, sustain loops
  C  GAX 3.0x       duty macros (12.5 % attack) and multi-step noise drums (NR43 sweeps following the
                    sample's brightness)
  D  GAX 3.05       stereo: the second square to the right (NR51), the lead square centred
"""
import os, sys, struct, subprocess, collections
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get('NAT_ROOT', os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT + '/port/iridion_ghx')
import ghx

SET_TABLE = 0x54AB
# music area of the host bank plus its instrument records (this bank writes its own instruments);
# 0x54ED-0x54EE stay: the driver reads an idle channel's "frequency" there
FREE = [(0x54B9, 0x54ED), (0x54EF, 0x647B), (0x647B, 0x7358), (0x79A1, 0x8000)]
GB_FPS = 4194304 / 70224
ROWS = 16
SPEED, VOL, LOOP, DUTY = 0x00, 0x40, 0x80, 0xC0
DUTY_CODE = {0.125: 0, 0.25: 1, 0.5: 2, 0.75: 1}           # 75 % sounds as 25 %; the macro cannot set duty 3


def host_tables(bank):
    noise = [bank.u8(0x5381 + i) for i in range(30)]
    return noise


# ---------------------------------------------------------------- envelope simulation and fitting
def sim_env(v0, period, n):
    """GB envelope, decreasing: one step every period/64 s"""
    out = np.empty(n)
    for t in range(n):
        steps = int(t / GB_FPS * 64 / period) if period else 0
        out[t] = max(0, v0 - steps)
    return out


def fit_nr12(target):
    """best (v0, period) of a single decreasing hardware envelope for a 0-15 target curve"""
    best = None
    for v0 in range(1, 16):
        for p in range(8):
            e = ((sim_env(v0, p, len(target)) - target) ** 2).sum()
            if best is None or e < best[0]: best = (e, v0, p)
    return best[1], best[2]


def volume_macro(target, v0, p, max_steps=10, tol=1.6):
    """timed volume retriggers that keep the hardware envelope on the target: [(frame, volume)]"""
    steps = []; cur = sim_env(v0, p, len(target)); last = 0
    for t in range(1, len(target)):
        if len(steps) >= max_steps: break
        if abs(cur[t] - target[t]) >= tol and t - last >= 2:
            v = int(round(target[t])); steps.append((t, v)); last = t
            cur[t:] = sim_env(v, p, len(target) - t)
    return steps


# ---------------------------------------------------------------- instrument encoder
class Inst:
    """a GHX instrument built from per-frame changes: {frame: dict(note=byte, vol=v, duty=d)}"""
    def __init__(self, v0, env_p, vib=None, env_up=False):
        self.v0, self.p, self.vib, self.up = v0, env_p, vib, env_up
        self.ch = collections.defaultdict(dict); self.loop = None

    def at(self, t, **kw): self.ch[t].update(kw); return self

    def encode(self):
        ts = sorted(self.ch) or [0]
        if ts[0] != 0: ts = [0] + ts
        steps = []; cur_speed = None; speed0 = None
        for k, t in enumerate(ts):
            c = self.ch.get(t, {})
            gap = (ts[k + 1] - t) if k + 1 < len(ts) else 1
            note = c.get('note', 0x01 if k == 0 else 0)
            cmds = []
            if 'vol' in c: cmds.append(VOL | max(0, min(15, c['vol'])))
            if 'duty' in c: cmds.append(DUTY | c['duty'])
            if k == 0: speed0 = gap
            elif gap != cur_speed: cmds.append(SPEED | min(63, gap))
            cur_speed = gap if k else speed0
            while len(cmds) > 2:                                          # 2 commands per step
                cmds.pop(0)
            if k == len(ts) - 1 and self.loop and len(cmds) < 2: cmds.append(LOOP | self.loop)
            steps.append((note, *(cmds + [0, 0])[:2]))
        hdr = [len(steps) & 0x3F, (min(127, speed0) & 0x7F) | (0x80 if self.vib else 0),
               (self.v0 << 4) | (0x08 if self.up else 0) | self.p]
        if self.vib: hdr += [self.vib[0] & 0xFF, ((self.vib[1] & 0x0F) << 4) | (self.vib[2] & 0x0F)]
        return bytes(hdr) + b''.join(bytes(s) for s in steps)


# ---------------------------------------------------------------- song encoder
def att_of(g):
    """note volume (0-1) to the 2-bit row attenuation: x1, 1/2, 1/4, 1/16"""
    lv = [1, .5, .25, 1 / 16]
    return int(np.argmin([abs(np.log2(max(g, 1e-3)) - np.log2(x)) for x in lv]))


def encode_song(chan_events, n_frames, speed0):
    """chan_events: 4 lists of (frame, note 1-63 or 0, ins 0-63 or None, att) -> (pattern rows per channel, row frames)
    A row lasts its speed; rows sit on every event frame, with filler rows at the song speed between."""
    grid = sorted({0, n_frames} | {e[0] for ch in chan_events for e in ch if e[0] < n_frames})
    rows = []
    for a, b in zip(grid, grid[1:]):
        t = a
        while t < b:
            d = min(b - t, speed0 if b - t >= speed0 else b - t, 15)
            rows.append((t, d)); t += d
    idx = {t: i for i, (t, d) in enumerate(rows)}
    pats = [[(0, None, None) for _ in rows] for _ in range(4)]
    for c, ev in enumerate(chan_events):
        for f, note, ins, att in ev:
            if f not in idx: continue
            i = idx[f]
            insb = None if ins is None else (ins | (att << 6))
            pats[c][i] = (note, insb, None)
    sp = None
    for i, (t, d) in enumerate(rows):                                  # speed effect yF on pulse 1
        if d != sp:
            n, ins, _ = pats[0][i]; pats[0][i] = (n, ins, (d << 4) | 0x0F); sp = d
    pad = (-len(rows)) % ROWS
    for c in range(4): pats[c] += [(0, None, None)] * pad
    return pats, rows


def build_gbs(host_gbs, out, insts, variants, nr51=None):
    """variants: list of 4-channel pattern-row lists (one GBS song each, same instruments)"""
    bank, g = ghx.from_gbs(host_gbs)
    b = ghx.Bank(bytes(bank.b))
    for a, e in FREE: b.put(a, bytes(e - a))
    al = ghx.Alloc(FREE)
    pats, cache, songs = [], {}, []
    for chans in variants:
        n = len(chans[0]) // ROWS; steps = []
        for k in range(n):
            ids = []
            for c in range(4):
                key = tuple(chans[c][k * ROWS:(k + 1) * ROWS])
                if key not in cache: cache[key] = len(pats); pats.append(list(key))
                ids.append(cache[key])
            steps.append((ids[0], 0, ids[1], 0, ids[2], 0, ids[3]))
        silent = tuple([(0, None, None)] * ROWS)
        if silent not in cache: cache[silent] = len(pats); pats.append(list(silent))
        s = cache[silent]
        songs.append(dict(start=steps, loop=[(s, 0, s, 0, s, 0, s)]))
    ghx.write_set(b, al, SET_TABLE, songs, pats, [], ROWS, new_insts=insts)
    # GBS with a stub that (optionally) sets NR51 after the driver's init
    n = len(songs); STUB = 0x3F00; tab = STUB + 0x40
    stub = bytes([0x5F, 0x16, 0x00, 0x21, tab & 0xFF, tab >> 8, 0x19, 0x19,
                  0x2A, 0xEA, 0x00, 0x20, 0x7E, 0xF5, 0x0E, 0x00, 0xCD, 0x06, 0x40, 0xF1, 0x0E, 0x00, 0xCD, 0x00, 0x40])
    if nr51 is not None: stub += bytes([0x3E, nr51, 0xE0, 0x25])
    stub += bytes([0xC9])
    img = bytearray(0x8000)
    img[STUB:STUB + len(stub)] = stub
    for i in range(n): img[tab + 2 * i] = 1; img[tab + 2 * i + 1] = i
    img[0x4000:0x8000] = b.b
    data = bytes(img[STUB:])
    t = lambda s: s.encode('latin-1')[:32].ljust(32, b'\0')
    hdr = b'GBS' + bytes([1, n, 1]) + struct.pack('<HHHH', STUB, STUB, 0x4003, 0xC8FE) + bytes([0, 0]) + t('GAX PSG bank') + t('') + t('')
    open(out, 'wb').write(hdr + data)
    return al.room()
