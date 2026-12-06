#!/usr/bin/env python3
"""Port MusicPlayer2000 songs into the Natsume GBA sound driver (Medarot Ni Core revision).

usage: natsume_port.py <host.gba> <mp2k.gsflib> <song_table> <songs> <out.gba> <out.json> [opts.json]
  songs: comma list of MP2000 song numbers, e.g. 0,1,2
Writes an enlarged host ROM whose driver tables point at newly built ones:
  song table   (host songs kept, ported songs appended)   init literal 0x080B1C94
  instruments  (ported melodic samples)                    init literal 0x080B3250
  drum samples (kit sample table)                          init literal 0x080B33F8
  drum kit     (count/base/params/noise defs)              init literal 0x080B3468
  wave table   (host waves + MP2000 waves, 16 bytes each)  driver literal 0x080B2388

Conversion (details in port/README.md):
  * timing: MP2000 ticks -> frames from the tempo (ticks/frame = tempo/75); the loop body is unrolled
    once so notes that ring over the GOTO are exact the first time round; a TIE held through the loop
    becomes one very long note.
  * squares / wave / noise: one MP2000 CGB track per channel (overlaps resolved by priority); levels use
    m4a's envelope-goal maths; envelopes use the driver's FB command (a decay to silence is played as
    a release that starts at once, since FB decays are 1 level/frame at best); the wave level is mapped
    onto the 4 hardware steps; vibrato (F9), fine tune (F8) and hard pan (EA) follow MOD/LFOS/LFODL,
    TUNE and PAN; noise drums are per-hit scripts built from the CGB envelope and the note's level.
  * PCM: every PCM/drum note shares the two DirectSound FIFOs (slots 8/9, FE 00 melodic / FE 02 kit),
    stealing from the quietest note; sustained looping notes come back after a short interruption.
    Per-note level is baked into sample copies (1.5 dB steps); DirectSound attack/decay envelopes are
    baked into the samples (the loop is unrolled while it decays); rates above 65535 Hz move the root.
  * re-voicing: a PCM part that keeps losing both FIFOs moves, whole, to a PSG channel when the song
    keeps more that way (the channel's own part keeps priority); a drum hit with no FIFO free can fall
    back to the noise channel, shaped from the sample's envelope.
opts (json): psg_boost, wave_boost, gain0, gain1, gain2, noise_gain, pcm_gain, drum_gain (calibrate.py
  writes these), sub_gain_square, sub_gain_wave, revoice, revoice_weight, revoice_gain, force_revoice
  {track: slot}, drum_noise, vibrato, pcm_vibrato, tune, band, resume_min, only_tracks, solos.
"""
import json, math, struct, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mp2k

B = 0x08000000
FPS = 16777216 / 280896
HOST = dict(songs=0x080B1C94, n_songs=54, instr=0x080B3250, drums=0x080B33F8, kit=0x080B3468, waves=0x080B2388, n_waves=4,
            silent_def=0x080B34DE, freq=0x083A8A90)
SLOT_BIT = lambda s: 0x800 >> s
NOISE_TABLE = [0xD7, 0xD6, 0xD5, 0xD4, 0xC7, 0xC6, 0xC5, 0xC4, 0xB7, 0xB6, 0xB5, 0xB4, 0xA7, 0xA6, 0xA5, 0xA4,
               0x97, 0x96, 0x95, 0x94, 0x87, 0x86, 0x85, 0x84, 0x77, 0x76, 0x75, 0x74, 0x67, 0x66, 0x65, 0x64,
               0x57, 0x56, 0x55, 0x54, 0x47, 0x46, 0x45, 0x44, 0x37, 0x36, 0x35, 0x34, 0x27, 0x26, 0x25, 0x24,
               0x17, 0x16, 0x15, 0x14, 0x07, 0x06, 0x05, 0x04, 0x03, 0x02, 0x01, 0x00]


class Image:
    """Host ROM grown at the end; returns addresses for appended blobs."""
    def __init__(self, host):
        self.d = bytearray(host)
        self.base = 0x00800000 if len(self.d) <= 0x00800000 else len(self.d)
        self.d.extend(b'\xff' * (self.base - len(self.d)))
    def add(self, blob, align=4):
        while len(self.d) % align: self.d.append(0)
        a = B + len(self.d); self.d.extend(blob); return a
    def u32(self, a): return struct.unpack('<I', self.d[a - B:a - B + 4])[0]
    def patch_literal(self, old, new, lo=0x000000, hi=0x0080000):
        n = 0
        for o in range(lo, hi, 4):
            if struct.unpack('<I', self.d[o:o + 4])[0] == old:
                self.d[o:o + 4] = struct.pack('<I', new); n += 1
        return n


def kind_of(v):
    t = v['type']
    if t & 0x07 == 0 and not (t & 0xC0): return 'pcm'
    return {1: 'sq1', 2: 'sq2', 3: 'wave', 4: 'noise'}.get(t & 0x07, 'pcm')


def frames_map(tempo_events, end_tick):
    """continuous frame position F(tick) from MP2000 tempo (ticks/frame = tempo/75)."""
    pts = sorted(tempo_events)
    def F(t):
        f, last_t, tempo = 0.0, 0, 150
        for tt, v in pts:
            if tt >= t: break
            f += (tt - last_t) * 75.0 / tempo; last_t, tempo = tt, max(1, v)
        return f + (t - last_t) * 75.0 / tempo
    return F


def collect(rom, hdr):
    """notes per MP2000 track with resolved voice, volume, keyshift."""
    tracks = []
    tempos = []
    for ti, tp in enumerate(hdr['tracks']):
        tr = mp2k.parse_track(rom, tp)
        vol, voice_n, ksh = 100, 0, 0
        ex = dict(pan=64, tune=0, mod=0, lfos=22, lfodl=0)      # m4a defaults
        notes = []
        for e in tr['events']:
            if e[1] == 'vol': vol = e[2]
            elif e[1] == 'voice': voice_n = e[2]
            elif e[1] in ('pan', 'mod', 'lfos', 'lfodl'): ex[e[1]] = e[2]
            elif e[1] == 'tune': ex['tune'] = e[2] - 64
            elif e[1] == 'keysh': ksh = e[2] - 256 if e[2] > 127 else e[2]
            elif e[1] == 'tempo': tempos.append((e[0], e[2]))
            elif e[1] == 'note':
                v = mp2k.resolve(rom, hdr['voicegroup'], voice_n, e[2])
                k = 'drum' if v.get('drum') else kind_of(v)
                if v.get('drum') and kind_of(v) == 'noise': k = 'drumnoise'
                notes.append(dict(t=e[0], key=e[2] + (0 if v.get('drum') else ksh), vel=e[3], len=e[4], vol=vol,
                                  voice=v, kind=k, track=ti, held=len(e) > 5 and e[5], **ex))
        tracks.append(dict(notes=notes, loop=tr['loop_tick'], end=tr['end_tick'], looped=tr['looped']))
    return tracks, tempos


ROUTE = {'sq1': 0, 'sq2': 1, 'wave': 2, 'noise': 3, 'drumnoise': 3, 'drum': 9, 'pcm': 8}


# Natsume vibrato (F9 delay, depth<<4|rate): triangle LFO, period 2*(rate+1) frames; peak deviation
# in cents measured on the driver for each depth/rate (rate 1 barely moves)
VIB_PEAK = {(1, 2): 20.2, (1, 3): 26.1, (1, 4): 14.5, (1, 5): 17.4, (1, 6): 14.5,
            (2, 2): 37.4, (2, 3): 48.7, (2, 4): 31.9, (2, 5): 37.6, (2, 6): 29.1,
            (3, 2): 54.6, (3, 3): 71.7, (3, 4): 46.2, (3, 5): 54.8, (3, 6): 43.5}


def vibrato(m, F):
    """MP2000 LFO (mod, lfos, lfodl in ticks; modT 0 = pitch, +-mod*6.25 cents) -> F9 bytes."""
    if not m['mod'] or not m['lfos']: return b'\xF9\x00\x00'
    t = m['t']
    period = F(t + 256.0 / m['lfos']) - F(t)
    rate = max(2, min(6, int(round(period / 2.0 - 1))))
    cents = m['mod'] * 6.25
    depth = min((1, 2, 3), key=lambda d: abs(VIB_PEAK[(d, rate)] - cents))
    delay = max(0, min(255, int(round(F(t + m['lfodl']) - F(t)))))
    return bytes([0xF9, delay, (depth << 4) | rate])


def cgb_pan(m):
    """m4a CgbPan: one side only when it is at least twice the other -> Natsume EA (3 both, 2 left, 1 right)."""
    p = m['pan']
    return 1 if p >= 85 else (2 if p <= 42 else 3)


def fine_tune(key, cents, freq):
    """MP2000 TUNE as a Natsume F8 offset (added to the 11-bit frequency register; raise only)."""
    k = key + int(math.floor(cents / 100.0)); rem = cents - 100 * math.floor(cents / 100.0)
    k = max(36, min(107, k))
    x = freq(k)
    d = int(round((2048 - x) * (1 - 2 ** (-rem / 1200.0))))
    return k, max(0, min(255, d))


def cgb_goal(n):
    """MP2000 CGB envelope goal (0-15) for a centred note: (right + left volume) >> 4."""
    vol, vel = n['vol'], n['vel']
    mr, ml = (128 * 2 * vol) >> 8, (127 * 2 * vol) >> 8
    r, l = (vel * 128 * mr) >> 14, (vel * 128 * ml) >> 14
    return min(15, (r + l) >> 4)


def psg_level(n, boost):
    return max(1, min(15, int(round(cgb_goal(n) * boost))))


# wave channel output steps: MP2000 maps its 0-15 level to NR32 with gCgb3Vol, the Natsume driver
# uses level >> 2 (1-3 25 %, 4-7 50 %, 8-11 75 %, 12-15 100 %)
MP2K_WAVE_STEP = [0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4]       # 0 mute, 1 25 %, 2 50 %, 3 75 %, 4 100 %
NATSUME_WAVE_LEVEL = [0, 2, 5, 9, 13]


def wave_level(goal):
    return NATSUME_WAVE_LEVEL[MP2K_WAVE_STEP[max(0, min(15, goal))]]


def psg_env(v, level, frames):
    """Natsume envelope (FB a d c r) for one MP2000 CGB note -> (FB bytes, start level, frames to play).
    Natsume: attack/decay = N frames of +/-step per frame; c = sustain hold / release lead (release starts
    when <= c frames remain, and c = 0 releases at once); release = -1 level every r>>4 frames for r&15
    steps, then the channel is cut. MP2000 decays 1 level every d frames, so a decay to silence is played
    as a release that starts on the first frame; a decay to a sustain level uses the 1/frame decay."""
    a, d, s, r = v['adsr'][0] & 7, v['adsr'][1] & 7, v['adsr'][2] & 15, v['adsr'][3] & 7
    sg = (level * s + 15) >> 4
    if d == 0:
        return bytes([0xFB, 0, 0, 1, 0]), max(1, sg), frames
    if sg >= level:
        return bytes([0xFB, 0, 0, 1, 0]), level, frames
    if sg == 0:
        n = min(frames, level * d + 2, 255)
        return bytes([0xFB, 0, 0, 255, (d << 4) | level]), level, n
    return bytes([0xFB, 0, ((level - sg) << 4) | 1, 1, 0]), level, frames


def cgb_levels(adsr, goal, gate_f, cap=64):
    """MP2000 CGB envelope as per-frame levels: attack to goal, decay to the sustain goal,
    hold while the gate is open, then release (0 = cut)."""
    a, d, s, r = adsr[0] & 7, adsr[1] & 7, adsr[2] & 15, adsr[3] & 7
    sg = (goal * s + 15) >> 4
    out, env, f = [], (0 if a else goal), 0
    while env < goal and a and f < gate_f:
        out.append(env); env = min(goal, env + 1)
        for _ in range(a - 1):
            if len(out) < gate_f: out.append(env)
        f = len(out)
    while len(out) < gate_f and len(out) < cap:
        if d and env > sg:
            out.extend([env] * d); env -= 1
        else:
            env = sg if not d else env
            if env == 0: break
            out.append(env)
    out = out[:max(gate_f, 1)]
    while r and env > 0 and len(out) < cap:
        out.extend([env] * r); env -= 1
    return out[:cap]


def noise_def(v, key, level, gate_f, gain=1.0):
    """noise drum script: e1 n (frames per step), e2 NR43, then one D level per step."""
    period = v['ptr'] & 1
    k = key if not (v['type'] & 0x08) else v['key']
    idx = 0 if k <= 20 else min(59, k - 21)
    nr43 = NOISE_TABLE[idx] | (0x08 if period else 0)
    goal = max(1, min(15, int(round(level * gain))))
    lv = cgb_levels(v['adsr'], goal, gate_f) or [goal]
    out = [0xE2, nr43]
    i = 0
    while i < len(lv):
        j = i
        while j < len(lv) and lv[j] == lv[i] and j - i < 255: j += 1
        out += [0xE1, j - i, 0xD0 | lv[i]]
        i = j
    out += [0xE1, 0x01, 0xD0, 0xFF]
    return bytes(out)


class Track:
    def __init__(self): self.b = bytearray(); self.state = {}
    def set(self, key, blob):
        if self.state.get(key) != blob: self.b += blob; self.state[key] = blob
    def wait(self, f):
        while f > 0:
            c = min(256, f); self.b += bytes([0xE0, c - 1]); f -= c
    def note(self, key, f):
        while f > 0:
            c = min(0xF000, f)
            if c - 1 >= 256: self.b += bytes([0xFA, (c - 1) >> 8])
            self.b += bytes([key & 0x7F, (c - 1) & 0xFF]); f -= c
            if f > 0:          # extremely long note: continue as a rest (keeps sync)
                self.wait(f); f = 0


INF = float('inf')
GROUPS = {'0': [0], '1': [1], '2': [2], '3': [3], 'pcm': [8, 9]}   # solo renders for calibration


def mp2k_env(adsr, maxf=2400):
    """MP2000 DirectSound envelope per frame (integer maths as in m4a); stops when it decays to 0."""
    a, d, s, _ = adsr
    env, ph, out = 0, 0, []
    for _ in range(maxf):
        if ph == 0:
            env += a
            if env >= 255: env, ph = 255, 1
        elif ph == 1:
            env = (env * d) >> 8
            if env <= s:
                env, ph = s, 2
        out.append(env)
        if ph == 2:
            break
    return out, (out[-1] if ph == 2 else 255)     # frames until steady, steady level (0 = channel stops)


def bucket(a, step=1.5):
    return int(round(20 * math.log10(max(a, 1e-4)) / step))


class Ctx:
    """instrument / kit / wave / noise allocation shared by all ported songs.
    PCM data is built in finish(), once every note using it is known (decay baked up to the longest note)."""
    def __init__(self, host_img, rom, opts):
        self.img, self.rom, self.opts = host_img, rom, opts
        self.waves = [bytes(host_img.d[HOST['waves'] - B + 16 * i: HOST['waves'] - B + 16 * i + 16]) for i in range(HOST['n_waves'])]
        self.wave_index = {}
        self.var = {}            # variant key -> dict(index or kit key, spec, maxf)
        self.n_instr = 0
        self.kit = {}            # kit key -> dict(var=variant key) | dict(noise=def ptr)
        self.noise_index = {}
        self.next_drum_key, self.next_noise_key = 36, 127
        self.smp_cache = {}
    def smp(self, ptr):
        if ptr not in self.smp_cache: self.smp_cache[ptr] = mp2k.sample(self.rom, ptr)
        return self.smp_cache[ptr]
    # ---- timing helpers
    def play_rate(self, v, key, drum=False):
        s = self.smp(v['ptr'])
        if v['type'] & 0x08: return s['rate']
        k = v['key'] if drum else key
        return s['rate'] * 2 ** ((k - 60) / 12.0)
    def natural_frames(self, v, key, drum=False):
        """how long the MP2000 voice keeps sounding with the gate held (frames)."""
        s = self.smp(v['ptr'])
        env, steady = mp2k_env(v['adsr'])
        envf = len(env) if steady == 0 else INF
        smpf = INF if s['loop'] else s['size'] / self.play_rate(v, key, drum) * FPS
        return min(envf, smpf)
    def shaped(self, v):
        a, d, s, _ = v['adsr']
        return a < 255 or s < 255
    # ---- variants
    def _variant(self, kind, v, key, amp, offset_f=0):
        drum = kind == 'drum'
        fixed = bool(v['type'] & 0x08)
        gain = self.opts.get('drum_gain' if drum else 'pcm_gain', 1.0)
        b = bucket(amp, self.opts.get('drum_step', 1.5) if drum else 1.5)
        shaped = self.shaped(v)
        band = None
        if shaped and not fixed and not drum:
            band = int(round((key - 60) / self.opts.get('band', 6.0)))
        okey = key if (offset_f not in (0, 'L') and not fixed and not drum) else None   # offsets depend on pitch
        k = (kind, v['ptr'], v['type'], v['key'] if drum else 0, tuple(v['adsr']) if shaped else None, b, band, offset_f, okey)
        return k, dict(drum=drum, fixed=fixed, v=v, gain=gain * 10 ** (b * (self.opts.get('drum_step', 1.5) if drum else 1.5) / 20), band=band, offset_f=offset_f, okey=okey)
    def instrument(self, v, key, amp, dur_f, offset_f=0):
        if offset_f:
            s = self.smp(v['ptr'])
            o = offset_f * self.play_rate(v, key) / FPS
            if s['loop'] and not self.shaped(v) and o >= s['loop_start']:
                offset_f = 'L'                    # anywhere in the loop: start at the loop point
            else:
                offset_f = 2 * int(round(offset_f / 2.0))
        k, spec = self._variant('pcm', v, key, amp, offset_f)
        e = self.var.get(k)
        if e is None:
            e = self.var[k] = dict(index=self.n_instr, spec=spec, maxf=0); self.n_instr += 1
        e['maxf'] = max(e['maxf'], dur_f if dur_f != INF else 0)
        return e['index'], (60 if spec['fixed'] else key)
    def drum_key(self, v, key, amp, dur_f):
        k, spec = self._variant('drum', v, key, amp)
        e = self.var.get(k)
        if e is None:
            dk = self.next_drum_key; self.next_drum_key += 1
            assert dk < self.next_noise_key, 'drum kit full'
            e = self.var[k] = dict(kit=dk, spec=spec, maxf=0)
            self.kit[dk] = dict(var=k)
        e['maxf'] = max(e['maxf'], dur_f if dur_f != INF else 0)
        return e['kit']
    def noise_key(self, v, key, level, gate_f):
        a, d, s, r = v['adsr'][0] & 7, v['adsr'][1] & 7, v['adsr'][2] & 15, v['adsr'][3] & 7
        if s == 0 and d:                       # decays to silence: the gate no longer matters
            gate_f = 64
        gate_f = min(64, max(1, 2 * int(round(gate_f / 2.0))))
        k = (v['ptr'] & 0xFF, v['type'], v['key'], key if not v['type'] & 0x08 else 0, v['adsr'], level, gate_f)
        if k not in self.noise_index:
            nk = self.next_noise_key; self.next_noise_key -= 1
            assert nk >= self.next_drum_key, 'drum kit full'
            self.kit[nk] = dict(noise=self.img.add(noise_def(v, key, level, gate_f, self.opts.get('noise_gain', 1.0)), 1))
            self.noise_index[k] = nk
        return self.noise_index[k]
    def drum_noise_key(self, v, amp):
        """a drum sample played as a noise hit: NR43 from the sample's spectral centroid, one level
        per frame from its amplitude envelope."""
        import numpy as np
        lvl = max(1, min(15, int(round(15 * amp * self.opts.get('drum_noise_gain', 1.0)))))
        k = ('dn', v['ptr'], v['key'], v['type'], lvl)
        if k not in self.noise_index:
            s = self.smp(v['ptr'])
            rate = self.play_rate(v, 0, drum=True)
            x = np.frombuffer(s['data'], dtype=np.int8).astype(np.float32)
            spf = rate / FPS
            env = [float(np.sqrt(np.mean(x[int(i * spf):int((i + 1) * spf)] ** 2) + 1e-9)) for i in range(min(32, int(len(x) / spf)))]
            seg = x[:int(min(len(x), rate * 0.05))]
            sp = np.abs(np.fft.rfft(seg)); fr = np.fft.rfftfreq(len(seg), 1.0 / rate)
            cen = float((sp * fr).sum() / (sp.sum() + 1e-9))
            best = min(((abs(math.log2(524288.0 / (r if r else 0.5) / 2 ** (sh + 1) / (4 * cen))), (sh << 4) | r)
                        for sh in range(14) for r in range(8)))[1]
            top = max(env) if env else 1
            lv = [max(0, min(15, int(round(lvl * e / top)))) for e in env]
            while lv and lv[-1] == 0: lv.pop()
            out = [0xE2, best]
            i = 0
            while i < len(lv):
                j = i
                while j < len(lv) and lv[j] == lv[i]: j += 1
                out += [0xE1, j - i, 0xD0 | lv[i]]; i = j
            out += [0xE1, 0x01, 0xD0, 0xFF]
            nk = self.next_noise_key; self.next_noise_key -= 1
            assert nk >= self.next_drum_key, 'drum kit full'
            self.kit[nk] = dict(noise=self.img.add(bytes(out), 1))
            self.noise_index[k] = nk
        return self.noise_index[k]
    def sample_rms(self, ptr):
        """RMS of a sample in 8-bit units: the louder of its first 0.1 s and its loop."""
        import numpy as np
        if ('rms', ptr) not in self.smp_cache:
            s = self.smp(ptr)
            x = np.frombuffer(s['data'], dtype=np.int8).astype(np.float32)
            head = x[:max(32, int(s['rate'] * 0.1))]
            loop = x[s['loop_start']:] if s['loop'] and len(x) - s['loop_start'] > 32 else head
            r = lambda a: float(np.sqrt(np.mean(a ** 2))) if len(a) else 0.0
            self.smp_cache[('rms', ptr)] = max(r(head), r(loop)) or 64.0
        return self.smp_cache[('rms', ptr)]
    def psg_freq(self, key):
        a = HOST['freq'] + 2 * (key - 36)
        return struct.unpack('<H', self.img.d[a - B:a - B + 2])[0]
    def soft_wave(self):
        if 'soft' not in self.wave_index:
            self.wave_index['soft'] = len(self.waves); self.waves.append(SOFT_WAVE)
        return self.wave_index['soft']
    def wave(self, ptr):
        if ptr not in self.wave_index:
            w = bytes(self.rom.d[ptr - B:ptr - B + 16])
            self.wave_index[ptr] = len(self.waves); self.waves.append(w)
        return self.wave_index[ptr]
    # ---- PCM data
    def build_sample(self, spec, maxf, root):
        import numpy as np
        v = spec['v']; s = self.smp(v['ptr'])
        x = np.frombuffer(s['data'], dtype=np.int8).astype(np.float32)
        loop, ls = s['loop'], s['loop_start']
        if spec['drum']:
            rate = self.play_rate(v, 0, drum=True)
            center = rate
        else:
            rate = s['rate']
            center = rate if (spec['fixed'] or spec['band'] is None) else rate * 2 ** (spec['band'] * self.opts.get('band', 6.0) / 12.0)
            if spec.get('okey') is not None: center = rate * 2 ** ((spec['okey'] - 60) / 12.0)
        if self.shaped(v):
            env, steady = mp2k_env(v['adsr'])
            nf = len(env) if steady == 0 else max(len(env), 1)
            nf = min(nf, int(maxf) + 3 + (int(spec['offset_f']) if spec['offset_f'] != 'L' else 0)) if maxf else nf
            nf = max(nf, 1)
            spf = center / FPS
            n = int(math.ceil(nf * spf))
            if loop and n > len(x):
                body = x[ls:]
                reps = int(math.ceil((n - len(x)) / max(1, len(body))))
                x = np.concatenate([x] + [body] * reps)
            n = min(n, len(x))
            fr_env = np.array([env[min(i, len(env) - 1)] for i in range(nf)] + [env[min(nf, len(env) - 1)]], dtype=np.float32) / 255.0
            pos = np.arange(n) / spf
            e = np.interp(pos, np.arange(len(fr_env)), fr_env)
            y = x[:n] * e
            last = float(fr_env[-1])
            if loop and last > 1.0 / 512:
                body = x[ls:len(s['data'])] if len(s['data']) > ls else x[-64:]
                ls2 = len(y); y = np.concatenate([y, body * last]); loop = True
            else:
                loop, ls2 = False, 0
            x, ls = y, ls2
        if spec['offset_f'] == 'L':
            x = x[ls:]; ls = 0
        elif spec['offset_f']:
            o = int(spec['offset_f'] * (center / FPS))
            if loop and o >= ls:
                o = ls + (o - ls) % max(1, len(x) - ls)
                head = x[o:]
                x = np.concatenate([head, x[ls:]]); ls = len(head)
            else:
                x = x[o:]; ls = max(0, ls - o)
        data = np.clip(np.round(x * spec['gain']), -128, 127).astype(np.int8).tobytes()
        if not data: data = b'\x00'
        while rate > 65535:
            rate /= 2.0; root -= 12
        r = max(1000, int(round(rate)))
        hdr = struct.pack('<IHBBII', len(data), r, 0, root, 1 if loop else 0, ls if loop else 0)
        pad = data[ls:ls + 64] if loop else b'\x00' * 64
        if len(pad) < 64: pad = (pad * (64 // max(1, len(pad)) + 1))[:64]
        return self.img.add(hdr + data + pad, 4)
    def finish(self):
        img = self.img
        silent = img.add(struct.pack('<IHBBII', 16, 8000, 0, 60, 0, 0) + b'\x00' * 80)
        instr = [silent] * max(1, self.n_instr)
        for k, e in self.var.items():
            if 'index' in e:
                instr[e['index']] = self.build_sample(e['spec'], e['maxf'], 60)
            else:
                self.kit[e['kit']]['sample'] = self.build_sample(e['spec'], e['maxf'], e['kit'])
        keys = sorted(self.kit) or [36]
        base, top = keys[0], keys[-1]
        cnt = top - base + 1
        params = img.add(bytes([3] * cnt), 4)
        defs, samples = [], []
        for k in range(base, top + 1):
            e = self.kit.get(k, {})
            defs.append(e.get('noise', HOST['silent_def'])); samples.append(e.get('sample', silent))
        kit = img.add(struct.pack('<HHI', cnt, base, params) + b''.join(struct.pack('<I', d) for d in defs))
        dtab = img.add(b''.join(struct.pack('<I', s) for s in samples))      # indexed by key - base
        itab = img.add(b''.join(struct.pack('<I', s) for s in instr))
        wtab = img.add(b''.join(self.waves), 16)
        return dict(kit=kit, drums=dtab, instr=itab, waves=wtab, kit_base=base, kit_count=cnt)


def note_amp(n):
    return (n['vel'] / 127.0) * (n['vol'] / 127.0)


def mono_f(notes, prio):
    """one PSG channel: overlapping notes resolved by track priority (later note of the same track wins).
    A re-voiced PCM note cut by the channel's own part comes back once that note ends."""
    import heapq
    q = [(n['f0'], -prio[n['track']], -n['key'], i, n) for i, n in enumerate(notes)]
    heapq.heapify(q); seq = len(q)
    out = []
    while q:
        *_, n = heapq.heappop(q)
        if n['f1'] <= n['f0']: continue
        if out and out[-1]['f1'] > n['f0']:
            cur = out[-1]
            if cur['track'] == n['track']:
                better = n['f0'] > cur['f0']
            else:
                better = (prio[n['track']], n['key']) >= (prio[cur['track']], cur['key'])
            if n['f0'] == cur['f0'] and not better:
                continue
            if better:
                end = cur['f1']
                cur['f1'] = n['f0']
                if cur['f1'] <= cur['f0']: out.pop()
                if 'sub' in cur and cur['track'] != n['track'] and n['f1'] != INF and end - n['f1'] >= 4:
                    r = dict(cur); r['onset'] = cur.get('onset', cur['f0']); r['f0'] = n['f1']; r['f1'] = end
                    heapq.heappush(q, (r['f0'], -prio[r['track']], -r['key'], seq, r)); seq += 1
                out.append(dict(n))
            elif 'sub' in n and n['track'] != cur['track'] and n['f1'] - cur['f1'] >= 4:
                r = dict(n); r['onset'] = n.get('onset', n['f0']); r['f0'] = cur['f1']
                heapq.heappush(q, (r['f0'], -prio[r['track']], -r['key'], seq, r)); seq += 1
        else:
            out.append(dict(n))
    return out


SOFT_WAVE = bytes([0x01, 0x23, 0x45, 0x67, 0x89, 0xAB, 0xCD, 0xEF, 0xFE, 0xDC, 0xBA, 0x98, 0x76, 0x54, 0x32, 0x10])   # triangle


def sub_voice(m, slot, frames, opts, off=0, srms=64.0):
    """a PCM note re-voiced on a PSG channel: level from velocity*volume, envelope from the
    DirectSound ADSR (decay to silence -> release ramp, sustained -> hold), key folded into range."""
    a, d, s, r = m['voice']['adsr']
    g = opts.get('sub_gain_wave', 1.53) if slot == 2 else opts.get('sub_gain_square', 1.22)   # matched to MP2000 solos
    lvl = max(1, min(15, int(round(15 * note_amp(m) * (srms / 64.0) * g))))
    key = m['key']
    while key < 36: key += 12
    while key > 107: key -= 12
    if d == 0 or s >= 250:
        lvl = max(1, int(round(lvl * (s / 255.0 if d else 1.0))))
        return lvl, bytes([0xFB, 0, 0, 1, 0]), frames, key
    t = math.log(max(s, 8) / 255.0) / math.log(d / 256.0)          # frames to decay to sustain (or -30 dB)
    if s < 8:
        fps = max(1, min(15, int(round(t / lvl))))
        lvl -= off // fps                                     # resumed part of a decaying note
        if lvl <= 0: return 0, None, 0, key
        n = min(frames, max(0, int(t) + 2 - off), 255)
        return lvl, bytes([0xFB, 0, 0, 255, (fps << 4) | lvl]), n, key
    ls = max(1, int(round(lvl * s / 255.0)))
    steps = max(1, min(15, lvl - ls))
    return lvl, bytes([0xFB, 0, (steps << 4) | 1, 1, 0]), frames, key


def revoice(notes, prio, ctx, opts):
    """Move whole PCM parts onto PSG channels when that keeps more of the song: the score is the
    sounding time x level kept in the two FIFOs plus, for re-voiced parts, the time left free by the
    PSG channel's own part (which keeps priority), weighted by `revoice_weight` for the change of
    timbre. Greedy, up to 4 moves. Returns {track: slot}."""
    forced = {int(t): sl for t, sl in opts.get('force_revoice', {}).items()}
    for t, sl in forced.items():
        for m in notes:
            if m['track'] == t and m['kind'] == 'pcm': m['sub'] = sl
        prio[t] = -1
    if forced or not opts.get('revoice', True): return forced
    wsub, need = opts.get('revoice_weight', 0.7), opts.get('revoice_gain', 0.05)
    done = {}
    def occ(slot, extra=()):
        o = []
        for m in notes:
            if m['f1'] == INF: continue
            if m.get('sub') == slot or ('sub' not in m and m['kind'] not in ('pcm', 'drum') and ROUTE[m['kind']] == slot):
                o.append((m['f0'], m['f1']))
        return sorted(o)
    def fifo_score(skip):
        pool = [m for m in notes if m['kind'] in ('pcm', 'drum') and 'sub' not in m and m['track'] not in skip]
        out, _, _ = alloc_pcm(pool, ctx, opts)
        return sum((m['f1'] - m['f0']) * note_amp(m) for sl in (8, 9) for m in out[sl] if m['f1'] != INF)
    def psg_keep(t, slot):
        import bisect
        o = occ(slot)
        starts = [c for c, _ in o]
        maxlen = max((d - c for c, d in o), default=0)
        kept = 0.0
        for m in notes:
            if m['track'] != t or m['kind'] != 'pcm' or m['f1'] == INF: continue
            a, b = m['f0'], m['f1']; ov = 0
            k = bisect.bisect_left(starts, a - maxlen)
            while k < len(o) and o[k][0] < b:
                c, d = o[k]
                if d > a: ov += min(b, d) - max(a, c)
                k += 1
            kept += max(0, b - a - ov) * note_amp(m)
        return kept
    base = fifo_score(())
    sub_score = 0.0
    for _ in range(4):
        held = set(m['track'] for m in notes if m['f1'] == INF)
        tracks = sorted(set(m['track'] for m in notes if m['kind'] == 'pcm' and 'sub' not in m) - held)
        best = None
        for t in tracks:
            fs = fifo_score({t})
            for sl in (2, 1, 0):
                sc = fs + sub_score + wsub * psg_keep(t, sl)
                if best is None or sc > best[0]: best = (sc, t, sl, fs)
        if best is None or best[0] <= (base + sub_score) * (1 + need) or best[0] <= 0: break
        sc, t, sl, fs = best
        sub_score += wsub * psg_keep(t, sl)
        base = fs
        for m in notes:
            if m['track'] == t and m['kind'] == 'pcm': m['sub'] = sl
        prio[t] = -1
        done[t] = sl
    return done


def alloc_pcm(notes, ctx, opts, noise_busy=None):
    """two DirectSound FIFOs (slots 8, 9) shared by every MP2000 PCM/drum note.
    A new note takes a free FIFO (same track first, drums prefer 9, melodic 8); with none free it
    steals the FIFO whose note is currently quietest (decay included) if the new onset is louder.
    A sustained looping note that loses its FIFO to a short note comes back when that note ends."""
    import heapq
    def onset(n): return n.get('onset', n['f0'])
    def level(n, t):
        env, steady = n['env']
        age = int(t - onset(n))
        e = env[age] if age < len(env) else steady
        return note_amp(n) * e / 255.0
    def resumable(n):
        return n['kind'] == 'pcm' and not ctx.shaped(n['voice']) and ctx.smp(n['voice']['ptr'])['loop']
    min_res = opts.get('resume_min', 6)
    q = [(n['f0'], -note_amp(n), i, n) for i, n in enumerate(notes)]
    heapq.heapify(q); seq = len(q)
    cur = {8: None, 9: None}
    out = {8: [], 9: []}
    noise_out = []
    dropped = resumed = 0
    while q:
        _, _, _, n = heapq.heappop(q)
        if n['f1'] <= n['f0']: continue
        free = [s for s in (8, 9) if cur[s] is None or cur[s]['f1'] <= n['f0']]
        if free:
            same = [s for s in free if out[s] and out[s][-1]['track'] == n['track']]
            pref = 9 if n['kind'] == 'drum' else 8
            s = same[0] if same else (pref if pref in free else free[0])
        else:
            same = [s for s in (8, 9) if cur[s]['track'] == n['track'] and cur[s]['f0'] < n['f0']]
            if n['kind'] == 'drum' and noise_busy is not None and not same and opts.get('drum_noise', True):
                e = n['f0'] + min(n['f1'] - n['f0'], 24)
                if all(b <= n['f0'] or a >= e for a, b in noise_busy):
                    m = dict(n); m['sub'] = 3; m['f1'] = e; noise_out.append(m); noise_busy.append((n['f0'], e))
                    continue
            if same:
                s = same[0]
            else:
                s = min((8, 9), key=lambda q_: level(cur[q_], n['f0']))
                if n.get('resume') or level(cur[s], n['f0']) >= 1.4 * note_amp(n) or cur[s]['f0'] >= n['f0']:
                    if not n.get('resume'): dropped += 1
                    continue
            c = cur[s]
            if c['track'] != n['track'] and resumable(c) and n['f1'] != INF and c['f1'] - n['f1'] >= min_res:
                r = dict(c); r['onset'] = onset(c); r['f0'] = n['f1']; r['resume'] = True
                heapq.heappush(q, (r['f0'], -note_amp(r), seq, r)); seq += 1; resumed += 1
            c['f1'] = n['f0']
            if c['f1'] <= c['f0']: out[s].remove(c)
        m = dict(n); out[s].append(m); cur[s] = m
    if noise_busy is not None: out[3] = noise_out
    return out, dropped, resumed


def build_song(rom, hdr, img, ctx, opts):
    tracks, tempos = collect(rom, hdr)
    loops = [t['loop'] for t in tracks if t['looped'] and t['loop'] is not None]
    end = max(t['end'] for t in tracks)
    loop = max(set(loops), key=loops.count) if loops else None
    F = frames_map(tempos, end)
    fi = lambda t: int(round(F(t)))
    EPo = fi(end)
    LPo = fi(loop) if loop is not None else None
    LfI = (EPo - LPo) if loop is not None else 0
    def fwrap(t):           # tick past the end of a looping song -> wraps into the loop body
        if loop is None: return fi(min(t, end))
        k = 0
        while t > end and end > loop:
            t -= end - loop; k += 1
        return fi(t) + k * LfI
    # notes in frames; one unrolled pass so ring-over across the GOTO is exact the first time round
    prio = {}
    for i, t in enumerate(tracks):
        ns = t['notes']
        prio[i] = (len(ns) * (sum(n['vel'] * n['vol'] for n in ns) / max(1, len(ns)))) if ns else 0
    for i in opts.get('force_prio', {}):
        prio[int(i)] = 1e12
    notes = []
    only = opts.get('only_tracks')
    for ti, t in enumerate(tracks):
        if only is not None and ti not in only: continue
        for n in t['notes']:
            if n['t'] >= end: continue
            m = dict(n)
            m['f0'] = fi(n['t'])
            forever = n.get('held') and loop is not None and n['t'] < loop
            m['f1'] = INF if forever else fwrap(n['t'] + n['len'])
            if n['kind'] in ('pcm', 'drum'):
                nat = ctx.natural_frames(n['voice'], n['key'], n['kind'] == 'drum')
                if nat != INF: m['f1'] = min(m['f1'], m['f0'] + int(math.ceil(nat)))
                m['env'] = mp2k_env(n['voice']['adsr'])
            if m['f1'] <= m['f0']: continue
            notes.append(m)
            if loop is not None and n['t'] >= loop:
                c = dict(m); c['f0'] += LfI; c['f1'] += LfI; notes.append(c)
    LP, EP = (LPo + LfI, EPo + LfI) if loop is not None else (None, EPo)
    for m in notes:
        if m['f1'] != INF: m['f1'] = min(m['f1'], EP)
    revoiced = revoice(notes, prio, ctx, opts)
    per_slot = {}
    for m in notes:
        if m['kind'] in ('pcm', 'drum') and 'sub' not in m: continue
        per_slot.setdefault(m['sub'] if 'sub' in m else ROUTE[m['kind']], []).append(m)
    for s in list(per_slot): per_slot[s] = mono_f(per_slot[s], prio)
    nb = [(m['f0'], m['f1']) for m in per_slot.get(3, [])]
    pcm, dropped, resumed = alloc_pcm([m for m in notes if m['kind'] in ('pcm', 'drum') and 'sub' not in m], ctx, opts, nb)
    for s in (8, 9):
        if pcm[s]: per_slot[s] = pcm[s]
    if pcm[3]:
        per_slot[3] = sorted(per_slot.get(3, []) + pcm[3], key=lambda m: m['f0'])
    out_tracks = {}
    for slot, seq in per_slot.items():
        seq = [m for m in sorted(seq, key=lambda m: m['f0']) if m['f1'] > m['f0']]
        if not seq: continue
        tk = Track()
        if slot == 3: tk.b += bytes([0xFE, 0x02])
        elif slot in (0, 1, 2): tk.b += bytes([0xFE, 0x00])
        pos, loop_off, ended = 0, None, False
        def mark():
            nonlocal pos, loop_off
            tk.wait(LP - pos); pos = LP; loop_off = len(tk.b); tk.state = {}
        def expr(m, key):
            """pan, fine tune and vibrato state for a PSG note; leaves the key to play in tk.key_out."""
            tk.set('pan', bytes([0xEA, cgb_pan(m)]))
            k, d = (key, 0)
            if m['tune'] and opts.get('tune', True):
                k, d = fine_tune(key, m['tune'] * 100.0 / 64, ctx.psg_freq)
            tk.set('fine', bytes([0xF8, d]))
            if opts.get('vibrato', True): tk.set('vib', vibrato(m, F))
            tk.key_out = k
        def emit(m, f0, f1, cont=False):
            v = m['voice']
            off = f0 - m.get('onset', m['f0'])
            cont = off > 0
            if 'sub' in m and slot == 3:
                if cont: tk.wait(f1 - f0); return
                tk.note(ctx.drum_noise_key(v, note_amp(m)), f1 - f0)
            elif 'sub' in m:
                lvl, env, n, key = sub_voice(m, slot, f1 - f0, opts, off, ctx.sample_rms(v['ptr']))
                if lvl <= 0 or n <= 0: tk.wait(f1 - f0); return
                if slot == 2:                         # the wave channel sounds an octave below the squares
                    tk.set('wave', bytes([0xE3, ctx.soft_wave()]))
                    lvl = wave_level(lvl)
                    if lvl == 0: tk.wait(f1 - f0); return
                    key = key + 12 if key + 12 <= 107 else key
                else:
                    tk.set('duty', bytes([0xE6 if m['key'] < 72 else 0xE5]))
                tk.set('env', env)
                tk.set('lvl', bytes([0xD0 | lvl]))
                expr(m, key)
                tk.note(tk.key_out, n)
                tk.wait(f1 - f0 - n)
            elif slot in (0, 1, 2):
                if slot == 2:
                    tk.set('wave', bytes([0xE3, ctx.wave(v['ptr'])]))
                    lvl = psg_level(m, opts['wave_boost'] * opts.get('gain2', 1.0))
                    sg = (lvl * (v['adsr'][2] & 15) + 15) >> 4 if (v['adsr'][1] & 7) == 0 else lvl
                    if wave_level(sg) == 0:
                        tk.wait(f1 - f0); return
                    lvl = max(wave_level(lvl), 1)
                else:
                    tk.set('duty', bytes([0xE4 + (v['ptr'] & 3)]))
                    lvl = psg_level(m, opts['psg_boost'] * opts.get(f'gain{slot}', 1.0))
                env, lvl, n = psg_env(v, lvl, f1 - f0)
                tk.set('env', env)
                tk.set('lvl', bytes([0xD0 | lvl]))
                key = m['key'] + (opts.get('wave_transpose', 0) if slot == 2 else 0)
                expr(m, key)
                tk.note(tk.key_out, n)
                tk.wait(f1 - f0 - n)
            elif slot == 3:
                if cont: tk.wait(f1 - f0); return
                tk.note(ctx.noise_key(v, m['key'], psg_level(m, 1.0), f1 - f0), f1 - f0)
            elif m['kind'] == 'drum':
                if cont: tk.wait(f1 - f0); return
                tk.set('mode', b'\xFE\x02')
                tk.note(ctx.drum_key(v, m['key'], note_amp(m), f1 - f0), f1 - f0)
            else:
                ins, key = ctx.instrument(v, m['key'], note_amp(m), (f1 - f0) if f1 != INF else 0, offset_f=off)
                tk.set('mode', b'\xFE\x00')
                tk.set('ins', bytes([0xE3, ins]))
                tk.set('lvl', b'\xDF')
                if opts.get('pcm_vibrato', False): tk.set('vib', vibrato(m, F))   # off: the driver's PCM vibrato is far deeper
                tk.note(key, (f1 - f0) if f1 != INF else 0xF000)
        for m in seq:
            f0, f1 = max(m['f0'], pos), m['f1']
            if f1 <= f0: continue
            if loop is not None and loop_off is None and f0 >= LP: mark()
            tk.wait(f0 - pos)
            if f1 == INF:
                emit(m, f0, INF); ended = True; break
            if loop is not None and loop_off is None and f0 < LP < f1:
                emit(m, f0, LP); pos = LP; mark()
                emit(m, LP, f1, cont=True)
            else:
                emit(m, f0, f1)
            pos = f1
        if ended:
            tk.b += b'\xFF'; out_tracks[slot] = (tk.b, None)
        elif loop is not None:
            if loop_off is None: mark()
            tk.wait(EP - pos)
            out_tracks[slot] = (tk.b, loop_off)
        else:
            tk.wait(EP - pos); tk.b += b'\xFF'
            out_tracks[slot] = (tk.b, None)
    flags, ptrs = 0, {}
    for slot in sorted(out_tracks, key=lambda s: SLOT_BIT(s), reverse=True):
        data, loff = out_tracks[slot]
        a0 = B + len(img.d) + ((4 - len(img.d) % 4) % 4)
        if loff is not None:
            data = bytes(data) + b'\xF4' + struct.pack('<I', a0 + loff)
        a = img.add(bytes(data))
        assert a == a0
        flags |= SLOT_BIT(slot); ptrs[slot] = a
    def header(slots):
        order = sorted(slots, key=lambda s: SLOT_BIT(s), reverse=True)
        return struct.pack('<HBB', sum(SLOT_BIT(s) for s in order), 0xC0, 0) + b''.join(struct.pack('<I', ptrs[s]) for s in order)
    solos = {}
    if opts.get('solos'):
        for g, sl in GROUPS.items():
            sl = [s for s in sl if s in ptrs]
            if sl: solos[g] = img.add(header(sl))
    return img.add(header(ptrs)), dict(slots=sorted(out_tracks), loop_frames=LfI if loop is not None else None,
                                       intro_frames=LPo if loop is not None else EPo, pcm_dropped=dropped, pcm_resumed=resumed, revoiced=revoiced,
                                       pcm_notes=len(pcm[8]) + len(pcm[9]), drum_noise=len(pcm[3]), solo_headers=solos)


def main():
    host, lib, table, songs, outp, outj = sys.argv[1:7]
    opts = dict(psg_boost=1.0, wave_boost=1.0, pcm_gain=1.0, drum_gain=1.0, noise_gain=1.0)
    if len(sys.argv) > 7: opts.update(json.loads(sys.argv[7]))
    table = int(table, 0)
    songs = [int(x, 0) for x in songs.split(',')]
    img = Image(open(host, 'rb').read())
    from importlib import import_module
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools', 'trace'))
    rom = mp2k.Rom(open(lib, 'rb').read() if not lib.endswith('.gsflib') else import_module('psf').load(lib)[2])
    ctx = Ctx(img, rom, opts)
    headers, info, solo_list = [], [], []
    for n in songs:
        a, meta = build_song(rom, mp2k.song_header(rom, table, n), img, ctx, opts)
        solo_list.append(meta.pop('solo_headers'))
        headers.append(a); info.append(dict(mp2k_song=n, header=hex(a), **meta))
    t = ctx.finish()
    old = [img.u32(HOST['songs'] + 4 * i) for i in range(HOST['n_songs'])]
    solo_idx, extra = [], []
    for sh in solo_list:
        d = {}
        for g, p in sh.items():
            d[g] = HOST['n_songs'] + len(headers) + len(extra); extra.append(p)
        solo_idx.append(d)
    stab = img.add(b''.join(struct.pack('<I', p) for p in old + headers + extra))
    patched = {k: img.patch_literal(HOST[k], t[k] if k != 'songs' else stab) for k in ('songs', 'instr', 'drums', 'kit', 'waves')}
    open(outp, 'wb').write(bytes(img.d))
    for i, d in enumerate(info):
        d['natsume_song'] = HOST['n_songs'] + i
        d['solo_songs'] = solo_idx[i]
    json.dump(dict(songs=info, tables={k: hex(v) if isinstance(v, int) and v > 0xffff else v for k, v in t.items()},
                   song_table=hex(stab), literals_patched=patched, rom_size=len(img.d),
                   instruments=ctx.n_instr, waves=len(ctx.waves), opts=opts), open(outj, 'w'), indent=1)
    print(json.dumps(dict(literals_patched=patched, instruments=ctx.n_instr, waves=len(ctx.waves),
                          kit=(t['kit_base'], t['kit_count']), rom_size=hex(len(img.d)),
                          dropped={d['mp2k_song']: f"{d['pcm_dropped']}/{d['pcm_notes'] + d['pcm_dropped']} r{d['pcm_resumed']} v{d['revoiced']}" for d in info})))


if __name__ == '__main__':
    main()
