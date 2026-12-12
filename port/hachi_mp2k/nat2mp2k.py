#!/usr/bin/env python3
"""Hachiemon's own songs as MP2000 songs, played by the native MP2000 player inside Hachiemon.

usage: nat2mp2k.py <Hachiemon GSF set> <out dir> [--freq N] [-j N]

For every song of the set, this writes MP2000 song data (tracks, one shared voicegroup, DirectSound samples,
wave-channel waveforms) into a block at 0x09000000 of Hachiemon's image, builds the player (build.py), and
writes minigsfs that play song 0x100 + n. The Natsume driver doesn't play these; the MP2000 player does.

How the parts are converted:
* Timing: one MP2000 tick per frame (TEMPO 75). Loop points come from the Natsume tracks (natsume_seq.py).
* PSG (square 1, square 2, wave, noise): the Natsume driver is run (gsf2wav --psg) and its per-frame output
  is cut into notes at each Natsume note start, at each sounding/silent edge and at pitch jumps and
  timbre changes. That catches its echoes (E9 n replays a note n frames later at level 3).
  Each note gets:
  - the key, TUNE and BEND that reproduce the exact frequency register, frame by frame for vibrato;
  - a velocity that gives the Natsume level as MP2000's envelope goal;
  - an attack/decay/sustain/release (XCMD 04-07) and gate fitted to the measured levels.
  Noise settings MP2000's table lacks use the setting with the same clock (r * 2^s is what counts).
* PCM (the two FIFO parts): each Natsume note plays its sample from the instrument (E3) or drum-kit table at
  rate * 2^((key - root)/12), as the driver does (kit drums too: the note's key against the sample's root),
  and stops at the note's end. Each part is two hard-panned tracks so both speakers get the full level, as
  with Natsume's centred FIFOs. The driver sets a FIFO to full volume for notes of level 8 and up and to
  half volume below that; each note gets track volume 127 or 64 to match.

Nothing from the game is stored in this repo; everything is read from the GSF set you supply.
"""
import json, os, struct, subprocess, sys, tempfile, glob, math, collections
from concurrent.futures import ProcessPoolExecutor
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..'))
import build
import natsume_seq as ns

# Hachiemon (A8EJ) driver tables
SONGS, INSTR, DRUMS, KIT, WAVES = 0x0807EC8C, 0x0807F840, 0x0807F978, 0x0807F9E4, 0x0807EF0C
BASE = 0x09000000
FPS = 16777216 / 280896
GSF2WAV = build.GSF2WAV

# ---------------------------------------------------------------- MP2000 tables (formulas, as drv/gen_tables.py)
CLOCK = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24,
         28, 30, 32, 36, 40, 42, 44, 48, 52, 54, 56, 60, 64, 66, 68, 72, 76, 78, 80, 84, 88, 90, 92, 96]
CGBFREQ = [-round(131072 / (440 * 2 ** ((36 + i - 69) / 12))) for i in range(12)]
NOISE = [((13 - i // 4) << 4) | (7 - i % 4) if i < 52 else 59 - i for i in range(60)]


def cgb_reg(key, fine):
    """MP2000's frequency register for square/wave channels (key_to_cgb)."""
    if key <= 35: fine, key = 0, 0
    else:
        key -= 36
        if key > 130: key, fine = 130, 255
    v = lambda k: CGBFREQ[k % 12] >> (k // 12)
    v1, v2 = v(key), v(key + 1)
    return v1 + ((fine * (v2 - v1)) >> 8) + 2048


def pitch_of_reg(reg):
    """(key, fine) whose register is nearest to reg, fine in steps of 4 (the TUNE/BEND resolution)."""
    best = None
    for key in range(36, 167):
        lo, hi = cgb_reg(key, 0), cgb_reg(key, 252)
        if reg < lo - 40 or reg > hi + 40: continue
        for fine in range(0, 256, 4):
            e = abs(cgb_reg(key, fine) - reg)
            if best is None or e < best[0]: best = (e, key, fine)
    return best[1], best[2]


def noise_hz(s, r): return 524288 / (0.5 if r == 0 else r) / 2 ** (s + 1)


def noise_key(nr43):
    """MP2000 key whose noise setting has the clock of nr43 (shift<<4 | ratio)."""
    want = noise_hz(nr43 >> 4, nr43 & 7)
    i = min(range(60), key=lambda i: abs(math.log(noise_hz(NOISE[i] >> 4, NOISE[i] & 7) / want)))
    return 21 + i


def goal_vel(goal):
    """velocity that makes MP2000's CGB envelope goal = goal (track VOL 127, PAN centre)."""
    mr, ml = (128 * 254) >> 8, (127 * 254) >> 8
    for vel in range(1, 128):
        r = (128 * vel * mr) >> 14; l = (127 * vel * ml) >> 14
        if min(15, (r + l) >> 4) >= goal: return vel
    return 127


# ---------------------------------------------------------------- MP2000 CGB envelope (as the player runs it)
def env_sim(g, d, s, r, gate, n):
    """per-frame level of a CGB note with attack 0: goal g, decay d, sustain s, release r, gate in frames."""
    out = []
    sus = (g * s + 15) >> 4
    if d: lvl, ph, ctr = g, 'D', d - 1
    elif s: lvl, ph, ctr = sus, 'S', 6
    else: return [0] * n
    for t in range(n):
        if t == 0: out.append(lvl); continue
        if ph != 'R' and t >= gate:
            ph = 'R'; ctr = r
            if not r: out.extend([0] * (n - t)); return out
            ctr -= 1; out.append(lvl); continue
        if ctr == 0:
            if ph == 'R':
                lvl -= 1
                if lvl <= 0: out.extend([0] * (n - t)); return out
                ctr = r
            elif ph == 'S': lvl, ctr = sus, 7
            elif ph == 'D':
                lvl -= 1
                if lvl <= sus:
                    if not s: out.extend([0] * (n - t)); return out
                    lvl, ph, ctr = sus, 'S', 7
                else: ctr = d
        ctr -= 1
        out.append(lvl)
    return out


_fit_cache = {}


def fit_env(levels, tail):
    """attack/decay/sustain/release, goal and gate for a note whose measured levels are `levels`,
    followed by `tail` silent frames before the channel's next note."""
    key = (tuple(levels), min(tail, 16))
    if key in _fit_cache: return _fit_cache[key]
    v = list(levels) + [0] * min(tail, 16)
    n = len(levels)
    goals = sorted({max(levels), levels[0]})
    best = None
    for g in goals:
        if g == 0: continue
        for d in range(0, 8):
            for s in range(0, 16):
                if d == 0 and s == 0: continue
                for gate in range(max(1, n - 8), n + 1):
                    for r in range(0, 8):
                        sim = env_sim(g, d, s, r, gate, len(v))
                        e = sum((a - b) ** 2 for a, b in zip(sim, v))
                        if best is None or e < best[0]: best = (e, g, d, s, r, gate)
                        if r == 0 and sim[gate:] == [0] * (len(v) - gate): break
    res = dict(err=best[0], goal=best[1], decay=best[2], sustain=best[3], release=best[4], gate=best[5])
    _fit_cache[key] = res
    return res


# ---------------------------------------------------------------- reading the Natsume song
def u32(img, a): return struct.unpack_from('<I', img, a - 0x08000000)[0]


def sample_hdr(img, p):
    size, rate, fine, root, loop, ls = struct.unpack_from('<IHBBII', img, p - 0x08000000)
    data = bytes(img[p - 0x08000000 + 16:p - 0x08000000 + 16 + size])
    return dict(size=size, rate=rate, root=root, loop=bool(loop), loop_start=ls, data=data)


WAVE_LEVEL = {0: 0, 1: 15, 2: 8, 3: 4}


def capture(mini, frames):
    with tempfile.TemporaryDirectory() as td:
        subprocess.run([GSF2WAV, mini, os.path.join(td, 'x.wav'), '8000', '%.3f' % (frames / FPS + 0.5), '0',
                        '--psg', os.path.join(td, 'p'), '--hw', os.path.join(td, 'h')],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        p = np.fromfile(os.path.join(td, 'p'), '<u2').reshape(-1, 32).astype(int)
        h = np.fromfile(os.path.join(td, 'h'), '<u2').reshape(-1, 24).astype(int)
    return p, h


def channel_frames(p, ch):
    """per frame: (sounding level 0-15, pitch register or NR43, timbre) for PSG channel ch (0-3)."""
    out = []
    for r in p:
        if ch == 0: lvl, reg, tim = (r[2] if r[30] & 1 else 0), r[0], ('duty', r[31] & 3)
        elif ch == 1: lvl, reg, tim = (r[6] if r[30] & 2 else 0), r[4], ('duty', (r[31] >> 2) & 3)
        elif ch == 2:
            code = r[8]
            lvl = 0 if not (r[30] & 4 and r[9] & 1) else (12 if code > 3 else WAVE_LEVEL[code])
            reg, tim = r[7], ('wave',)
        else:
            lvl, reg, tim = (r[12] if r[30] & 8 else 0), (((r[10] >> 4) & 15) << 4) | (r[10] & 7), ('noise', (r[10] >> 8) & 1)
        out.append((int(lvl), int(reg), tim))
    return out


def find_offset(p, seqs):
    """frames between a Natsume note's sequence frame and the frame its sound starts (squares)."""
    best = (0, 2)
    for off in range(0, 6):
        hit = 0
        for ch in (0, 1):
            if ch not in seqs: continue
            fr = channel_frames(p, ch)
            for e in seqs[ch].events[:60]:
                t = e[1] + off
                if e[0] != 'note' or t >= len(fr) or not fr[t][0]: continue
                hit += t == 0 or fr[t - 1][0] != fr[t][0] or fr[t - 1][1] != fr[t][1]
        if hit > best[0]: best = (hit, off)
    return best[1]


def psg_notes(fr, starts, lo, hi):
    """cut channel frames [lo, hi) into notes: (start, levels, regs, timbre)."""
    notes, cur = [], None
    for t in range(lo, hi):
        lvl, reg, tim = fr[t]
        if lvl == 0:
            if cur: notes.append(cur); cur = None
            continue
        new = cur is None or t in starts or tim != cur['tim'] or t == lo
        if cur and not new:
            if tim[0] == 'noise': new = reg != cur['regs'][-1]
            elif reg and cur['regs'][-1]:
                hz = lambda x: 1.0 / max(1, 2048 - x)
                new = abs(12 * math.log2(hz(reg) / hz(cur['regs'][-1]))) > 0.4
        if new:
            if cur: notes.append(cur)
            cur = dict(t=t, levels=[], regs=[], tim=tim)
        cur['levels'].append(lvl); cur['regs'].append(reg)
    if cur: notes.append(cur)
    return notes


# ---------------------------------------------------------------- MP2000 encoding
class Track:
    def __init__(self):
        self.ev = []                     # (frame, order, bytes)

    def at(self, f, b, order=1): self.ev.append((f, order, bytes(b)))

    def note(self, f, key, vel, gate):
        if gate <= 223:
            i = max(j for j in range(1, 49) if CLOCK[j] <= gate)
            add = gate - CLOCK[i]
            self.at(f, [0xCF + i, key, vel] + ([add] if add else []), 2)
        else:
            self.at(f, [0xCF, key, vel], 2)
            self.at(f + gate, [0xCE, key], 0)

    def encode(self, addr, loop, end, init):
        """bytecode at addr; events in [0, end); GOTO back to frame `loop` (None: FINE at end)."""
        ev = sorted(e for e in self.ev if e[0] < end)
        out = bytearray(init); f = 0; label = None
        def wait(n):
            nonlocal f
            while n > 0:
                i = max(j for j in range(1, 49) if CLOCK[j] <= n)
                out.append(0x80 + i); n -= CLOCK[i]
        pts = sorted({e[0] for e in ev} | ({loop} if loop is not None else set()) | {end})
        k = 0
        for p in pts:
            wait(p - f); f = p
            if loop is not None and p == loop: label = addr + len(out)
            while k < len(ev) and ev[k][0] == p:
                out += ev[k][2]; k += 1
        if loop is not None: out += bytes([0xB2]) + struct.pack('<I', label)
        else: out.append(0xB1)
        return bytes(out)


VOICE_SQ1, VOICE_SQ2, VOICE_WAVE, VOICE_NOISE = 0, 4, 8, 16     # + duty / wave index / width
VOICE_DS = 20


def convert_song(args):
    mini, img_path, n, opts = args
    img = np.fromfile(img_path, np.uint8).tobytes()
    rd = ns.gba_reader(img)
    s = ns.gba_song(img, SONGS, n)
    seqs = {sl: ns.Seq(rd, p) for sl, p in s['ptrs'].items()}
    loop = min((q.loop_frame for q in seqs.values() if q.loop_frame is not None), default=None)
    end = max(q.end_frame for q in seqs.values())
    p, h = capture(mini, end + 80)
    off = find_offset(p, seqs)
    rep = dict(song=n, loop=loop, end=end, offset=off, notes={}, fit_err={}, dropped=0)
    tracks, waves_used, samples_used = {}, set(), set()

    # ---- PSG parts
    for ch in range(4):
        tr = Track(); tracks[ch] = tr
        fr = channel_frames(p, ch)
        q = seqs.get(ch)
        starts = {e[1] + off for e in q.events if e[0] == 'note'} if q else set()
        cuts = [(0, end)] if loop is None else [(0, loop), (loop, end)]
        ins_at = {}
        if q and ch == 2:
            for e in q.events:
                if e[0] == 'note': ins_at[e[1] + off] = e[4]['ins']
        cur_ins = None
        allnotes = []
        for lo, hi in cuts:
            allnotes += psg_notes(fr, starts | {lo + off}, lo + off, hi + off)
        state = {}
        errs = []
        pieces = []
        for i, nt in enumerate(allnotes):
            nxt = allnotes[i + 1]['t'] if i + 1 < len(allnotes) else end + off
            seg_end = (loop + off) if (loop is not None and nt['t'] < loop + off <= nxt) else nxt
            tail = max(0, seg_end - (nt['t'] + len(nt['levels'])))
            fit = fit_env(nt['levels'], tail)
            if fit['err'] == 0:
                pieces.append((nt, fit)); continue
            # MP2000's envelope can't make this shape: the Natsume driver retriggers every frame anyway,
            # so play each run of one level and one register as its own note
            j = 0; L = nt['levels']; R = nt['regs']
            while j < len(L):
                k = j
                while k < len(L) and L[k] == L[j] and R[k] == R[j]: k += 1
                pieces.append((dict(t=nt['t'] + j, levels=L[j:k], regs=R[j:k], tim=nt['tim']),
                               dict(err=0, goal=L[j], decay=0, sustain=15, release=0, gate=k - j)))
                j = k
        rep['split'] = rep.get('split', 0) + len(pieces) - len(allnotes)
        restated = False
        for nt, fit in pieces:
            t0 = nt['t'] - off
            errs.append(fit['err'] / max(1, len(nt['levels'])))
            # voice
            if ch in (0, 1): voice = (VOICE_SQ1 if ch == 0 else VOICE_SQ2) + nt['tim'][1]
            elif ch == 2:
                for tt in sorted(ins_at):
                    if tt <= nt['t']: cur_ins = ins_at[tt]
                voice = VOICE_WAVE + (cur_ins or 0); waves_used.add(cur_ins or 0)
            else: voice = VOICE_NOISE + nt['tim'][1]
            if loop is not None and t0 >= loop and not restated:    # first note after the loop label: restate everything
                state = {}; restated = True
            def put(k, b):
                if state.get(k) != b: tr.at(t0, b); state[k] = b
            put('voice', [0xBD, voice])
            put('adsr', [0xCD, 4, 0, 0xCD, 5, fit['decay'], 0xCD, 6, fit['sustain'], 0xCD, 7, fit['release']])
            vel = goal_vel(fit['goal'])
            if ch == 3:
                key = noise_key(nt['regs'][0])
                put('tune', [0xC8, 0x40]); put('bend', [0xC0, 0x40])
            else:
                key, fine = pitch_of_reg(nt['regs'][0])
                tune = fine // 4
                if tune > 63: key += 1; tune -= 64
                put('tune', [0xC8, 0x40 + tune]); put('bend', [0xC0, 0x40])
                base = 256 * key + 4 * tune
                for j, reg in enumerate(nt['regs'][1:], 1):
                    if reg == nt['regs'][j - 1]: continue
                    k2, f2 = pitch_of_reg(reg)
                    b = max(-64, min(63, round((256 * k2 + f2 - base) / 4)))
                    if state.get('bend') != [0xC0, 0x40 + b]:
                        tr.at(t0 + j, [0xC0, 0x40 + b], 0); state['bend'] = [0xC0, 0x40 + b]
            tr.note(t0, key, vel, fit['gate'])
        rep['notes'][ch] = len(allnotes)
        rep['fit_err'][ch] = float(np.mean(errs)) if errs else 0.0

    # ---- PCM parts: slot 8 -> FIFO A, slot 9 -> FIFO B
    for sl in (8, 9):
        q = seqs.get(sl)
        trR, trL = Track(), Track(); tracks[(sl, 'R')] = trR; tracks[(sl, 'L')] = trL
        if not q or str(sl) in os.environ.get('NAT2MP2K_MUTE', ''): continue      # (muting: for diagnostics)
        ev = [e for e in q.events if e[0] == 'note']
        for i, e in enumerate(ev):
            st = e[4]
            if st['mode'] == 2:
                k = e[3] - u16(img, KIT + 2)
                if not 0 <= k < u16(img, KIT): rep['dropped'] += 1; continue
                ptr = u32(img, DRUMS + 4 * k)
                if not ptr: rep['dropped'] += 1; continue
                key = e[3]                                 # kit drums play at key vs. root as well
            else:
                ptr = u32(img, INSTR + 4 * st['ins'])
                if not ptr: rep['dropped'] += 1; continue
                key = e[3] + st['transpose']
            hd = sample_hdr(img, ptr)
            samples_used.add(ptr)
            t0 = e[1]
            gate = e[2]                                    # the driver stops the sample at the note's end
            if loop is not None and t0 < loop < t0 + gate: gate = loop - t0
            if not hd['loop']:
                natural = math.ceil(hd['size'] / (hd['rate'] * 2 ** ((key - hd['root']) / 12)) * FPS) + 1
                gate = min(gate, natural)
            # the note's level picks the FIFO's volume: full from level 8 up, half below
            vol = 127 if st['level'] >= 8 else 64
            # the driver's timer rounds the rate; TUNE (1/64 semitone) follows the rate it really plays at
            want = hd['rate'] * 2 ** ((key - hd['root']) / 12)
            real = 16777216 / max(1, round(16777216 / want))
            tune = max(-64, min(63, round(12 * math.log2(real / want) * 64)))
            for tr in (trR, trL):
                tr.ev.append((t0, 1, ('ds', ptr)))         # voice: the sample's DirectSound voice, set at assembly
                tr.at(t0, [0xBE, vol, 0xC8, 0x40 + tune])
                tr.note(t0, key, 127, gate)
    return dict(rep=rep, tracks={str(k): v.ev for k, v in tracks.items()}, waves=sorted(waves_used),
                samples=sorted(samples_used), loop=loop, end=end, prio=s['prio'])


def u16(img, a): return struct.unpack_from('<H', img, a - 0x08000000)[0]


# ---------------------------------------------------------------- assembling the MP2000 block
def assemble_block(img, songs):
    blob = bytearray()
    def add(b, align=4):
        while len(blob) % align: blob.append(0)
        a = BASE + len(blob); blob.extend(b); return a
    # wave-channel waveforms and DirectSound samples
    waves = sorted({w for s in songs for w in s['waves']})
    wave_at = {w: add(bytes(img[WAVES + 16 * w - 0x08000000:WAVES + 16 * w + 16 - 0x08000000])) for w in waves}
    samples = sorted({x for s in songs for x in s['samples']})
    smp_at = {}
    for ptr in samples:
        hd = sample_hdr(img, ptr)
        data = hd['data']
        pad = data[hd['loop_start']:hd['loop_start'] + 1] if hd['loop'] else b'\x00'
        freq = round(hd['rate'] * 2 ** ((60 - hd['root']) / 12) * 1024)
        smp_at[ptr] = add(struct.pack('<HHIII', 0, 0x4000 if hd['loop'] else 0, freq,
                                      hd['loop_start'] if hd['loop'] else 0, len(data)) + data + pad)
    # voicegroup: squares by duty, waves, noise widths, then one DirectSound voice per sample
    vg = bytearray()
    def cgb(typ, wav): return struct.pack('<BBBBIBBBB', typ, 60, 0, 0, wav, 0, 0, 15, 0)
    for d in range(4): vg += cgb(1, d)
    for d in range(4): vg += cgb(2, d)
    for w in range(8): vg += cgb(3, wave_at.get(w, wave_at[waves[0]] if waves else 0))
    for wd in range(4): vg += cgb(4, wd & 1)
    ds_voice = {}
    for i, ptr in enumerate(samples):
        ds_voice[ptr] = VOICE_DS + i
        vg += struct.pack('<BBBBIBBBB', 0, 60, 0, 0, smp_at[ptr], 255, 0, 255, 0)
    assert len(vg) // 12 <= 128, len(vg) // 12
    vg_at = add(bytes(vg))
    # songs
    headers = []
    for s in songs:
        tps = []
        order = ['0', '1', '2', '3', "(8, 'R')", "(8, 'L')", "(9, 'R')", "(9, 'L')"]
        for k in order:
            ev = []
            for e in s['tracks'][k]:
                if isinstance(e[2], tuple): ev.append((e[0], e[1], bytes([0xBD, ds_voice[e[2][1]]])))
                else: ev.append(e)
            tr = Track(); tr.ev = ev
            init = []
            if k == '0': init += [0xBB, 75]                          # TEMPO 75: one tick per frame
            if k.startswith('('):
                sl = int(k[1]); side = k[-3]
                init += [0xBE, 127, 0xBF, 0x7F if side == 'R' else 0x00, 0xC1, 1]
            else:
                init += [0xBE, 127, 0xBF, 0x40, 0xC1, 1]
            tps.append(tr)
            tr.init = bytes(init)
        ptrs = []
        for tr in tps:
            a = BASE + ((len(blob) + 3) & ~3)
            code = tr.encode(a, s['loop'], s['end'], tr.init)
            ptrs.append(add(code))
        headers.append(add(struct.pack('<BBBBI', len(ptrs), 0, s['prio'], 0, vg_at) + b''.join(struct.pack('<I', x) for x in ptrs)))
    table = add(b''.join(struct.pack('<II', h, 0) for h in headers))
    return bytes(blob), table


def main():
    a = [x for x in sys.argv[1:] if not x.startswith('-')]
    hset, out = a[:2]
    j = int(sys.argv[sys.argv.index('-j') + 1]) if '-j' in sys.argv else 3
    freq = int(sys.argv[sys.argv.index('--freq') + 1]) if '--freq' in sys.argv else 12
    os.makedirs(out, exist_ok=True)
    hlib = glob.glob(os.path.join(glob.escape(hset), '*.gsflib'))[0]
    himg = build.flatten_lib(hlib)
    minis = sorted(glob.glob(os.path.join(glob.escape(hset), '*.minigsf')))
    if os.environ.get('ONLY'): minis = [m for m in minis if os.path.basename(m)[:2] in os.environ['ONLY'].split(',')]
    with tempfile.TemporaryDirectory() as td:
        ip = os.path.join(td, 'img.bin'); open(ip, 'wb').write(himg)
        jobs = [(m, ip, build.song_number(m)[0], {}) for m in minis]
        with ProcessPoolExecutor(j) as ex: songs = list(ex.map(convert_song, jobs))
    blob, table = assemble_block(himg, songs)
    img, syms, drv_len = build.assemble(himg, blob, BASE, table, len(songs), 0, freq, 4, 15, 0, 0)
    libname = 'hachiemon_mp2000.gsflib'
    build.write_psf(os.path.join(out, libname), struct.pack('<III', 0x08000000, 0x08000000, len(img)) + img, {})
    report = dict(table=hex(table), block_bytes=len(blob), driver_bytes=drv_len, engine_rate=freq,
                  samples=len({x for s in songs for x in s['samples']}), waves=len({w for s in songs for w in s['waves']}), songs=[])
    for i, (m, s) in enumerate(zip(minis, songs)):
        d, tags = build.read_psf(m)
        tags = {k: v for k, v in tags.items() if not k.startswith('_lib')}
        tags = dict({'_lib': libname}, **tags)
        tags['comment'] = 'Hachiemon song %d converted to MP2000 song data, played by the native MP2000 player' % s['rep']['song']
        build.write_psf(os.path.join(out, os.path.basename(m)),
                        struct.pack('<III', 0x08000000, build.SONG_LIT, 4) + struct.pack('<I', build.FIRST + i), tags)
        report['songs'].append(dict(file=os.path.basename(m), mp2000_song=i, **s['rep']))
    json.dump(report, open(os.path.join(out, 'nat2mp2k.json'), 'w'), indent=1, default=str)
    for r in report['songs']:
        print('%-22s song %2d  offset %d  loop %s end %d  notes %s  fit err %s  split %s' % (
            r['file'][:22], r['song'], r['offset'], r['loop'], r['end'], r['notes'],
            {k: round(v, 2) for k, v in r['fit_err'].items()}, r.get('split')))


if __name__ == '__main__':
    main()
