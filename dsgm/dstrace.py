"""Instruments of DS games whose music runs on a custom sound driver (no SDAT): play each 2SF in DeSmuME
(py-desmume) and trace the ARM7's writes to the sound channel registers.

The hook gives only the address written, so the value is recovered from the ARM7 itself: the store instruction
next to the hook's PC is decoded (ARM / Thumb STR, STRH, STRB, STM; the candidate whose computed address equals
the written one is taken) and its source register read. The ARM7 code usually runs from WRAM (copied there by
crt0), so its image is located inside the ROM's ARM7 binary first by matching store instructions at the hook PCs.
A shadow copy of the 16 channels' registers turns the writes into note events:
  key-on (SOUNDxCNT bit 31 set): sample address, format (PCM8 / PCM16 / IMA-ADPCM / PSG), loop start and length,
  timer (-> playback rate = 16756991 / (65536 - timer)), volume and pan; then the volume steps until the channel
  is keyed off or reused (-> the envelope).
Each distinct sample is read from main RAM (decoded like an SWAV) and becomes an instrument: a single zone whose
root key is the pitch measured at a reference rate (dsbank.true_pitch), so every traced timer maps to a MIDI key.
usage: dstrace.py <2SF set dir> <out dir> [seconds per track]
"""
import sys, os, json, glob, struct, collections, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'port', 'kceo_sf'))
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy'); os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
import rip

CLK = 16756991.0
FPS = 59.8261


def rom_of(mini):
    p = rip.psf(mini); libs = rip._libs(os.path.dirname(mini), p)
    rom = bytearray()
    for q in libs + [p]:
        pr = q['prog']
        if len(pr) >= 8:
            off, sz = struct.unpack_from('<II', pr, 0); dat = pr[8:8 + sz]
            if len(rom) < off + len(dat): rom.extend(bytes(off + len(dat) - len(rom)))
            rom[off:off + len(dat)] = dat
    return bytes(rom), p['tags']


# ---------------------------------------------------------------- store decoding
def _sh(v, typ, amt):
    v &= 0xffffffff
    if typ == 0: return (v << amt) & 0xffffffff
    if typ == 1: return v >> amt if amt else 0
    if typ == 2: return ((v - (1 << 32) if v >> 31 else v) >> (amt or 32)) & 0xffffffff
    return ((v >> amt) | (v << (32 - amt))) & 0xffffffff if amt else v


def arm_store(w, R, addr):
    """value written to addr by ARM instruction w (None if w is not that store)"""
    if w >> 28 == 0xF: return None
    if (w >> 26) & 3 == 1 and not (w >> 20) & 1:                       # STR / STRB
        rn, rd = (w >> 16) & 15, (w >> 12) & 15
        off = (w & 0xfff) if not (w >> 25) & 1 else _sh(R[w & 15], (w >> 5) & 3, (w >> 7) & 31)
        p, u = (w >> 24) & 1, (w >> 23) & 1
        a0 = R[rn]; a1 = (a0 + off if u else a0 - off) & 0xffffffff
        if addr & ~3 in ((a1 if p else a0) & ~3, a0 & ~3): return R[rd]
        return None
    if (w >> 25) & 7 == 0 and (w & 0xf0) == 0xb0 and not (w >> 20) & 1:  # STRH
        rn, rd = (w >> 16) & 15, (w >> 12) & 15
        off = (((w >> 8) & 15) << 4 | (w & 15)) if (w >> 22) & 1 else R[w & 15]
        p, u = (w >> 24) & 1, (w >> 23) & 1
        a0 = R[rn]; a1 = (a0 + off if u else a0 - off) & 0xffffffff
        if addr & ~1 in ((a1 if p else a0) & ~1, a0 & ~1): return R[rd]
        return None
    if (w >> 25) & 7 == 4 and not (w >> 20) & 1:                        # STM
        regs = [i for i in range(16) if (w >> i) & 1]
        if not regs: return None
        rn = (w >> 16) & 15; p, u = (w >> 24) & 1, (w >> 23) & 1; n = len(regs)
        for base in (R[rn], (R[rn] - 4 * n) & 0xffffffff if u else (R[rn] + 4 * n) & 0xffffffff):
            start = (base + 4 if p else base) if u else (base - 4 * n + (0 if p else 4))
            i = (addr - start) // 4
            if 0 <= i < n and (addr - start) % 4 == 0: return R[regs[i]]
    return None


def thumb_store(h, R, addr):
    op = h >> 11
    if op in (0b01100, 0b01110, 0b10000):                               # STR/STRB/STRH imm
        imm = (h >> 6) & 31; rn = (h >> 3) & 7; rd = h & 7
        a = R[rn] + imm * {0b01100: 4, 0b01110: 1, 0b10000: 2}[op]
        return R[rd] if (addr & ~3) == (a & ~3) else None
    if (h >> 9) in (0b0101000, 0b0101001, 0b0101010):                   # STR/STRH/STRB reg
        rm, rn, rd = (h >> 6) & 7, (h >> 3) & 7, h & 7
        return R[rd] if (addr & ~3) == ((R[rn] + R[rm]) & ~3) else None
    if op == 0b11000:                                                   # STMIA
        rn = (h >> 8) & 7; regs = [i for i in range(8) if (h >> i) & 1]
        for base in (R[rn], R[rn] - 4 * len(regs)):
            i = (addr - base) // 4
            if 0 <= i < len(regs) and (addr - base) % 4 == 0: return R[regs[i]]
    return None


class Code:
    """the ARM7's code as the ARM7 sees it: its binary at the load address, plus the part copied into WRAM"""
    def __init__(self, rom):
        self.off, _, self.ram, self.size = struct.unpack_from('<IIII', rom, 0x30)
        self.img = rom[self.off:self.off + self.size]; self.wram = None

    def word(self, a, thumb):
        n = 2 if thumb else 4
        for lo, base in ((self.ram, 0), ) + (((0x037f8000, self.wram),) if self.wram is not None else ()):
            o = a - lo + base
            if lo <= a and 0 <= o <= len(self.img) - n:
                return struct.unpack_from('<H' if thumb else '<I', self.img, o)[0]
        return None

    def locate_wram(self, pcs):
        """the image offset that holds WRAM 0x037f8000: the one where every hook PC sits next to a store"""
        pcs = [(p, t) for p, t in pcs if p >= 0x037f8000]
        if not pcs: return
        best = (0, None)
        for base in range(0, len(self.img) - 4, 2):
            ok = 0
            for p, t in pcs:
                hit = False
                for back in ((4, 2, 6) if t else (8, 4, 12)):
                    o = p - back - 0x037f8000 + base
                    if 0 <= o <= len(self.img) - 4:
                        w = struct.unpack_from('<H' if t else '<I', self.img, o)[0]
                        if (t and (w >> 11 in (0b01100, 0b01110, 0b10000, 0b11000) or (w >> 9) in (0b0101000, 0b0101001, 0b0101010))) or \
                           (not t and w >> 28 != 0xF and (((w >> 26) & 3 == 1 or (w >> 25) & 7 == 4) and not (w >> 20) & 1 or
                                                          ((w >> 25) & 7 == 0 and (w & 0xf0) == 0xb0 and not (w >> 20) & 1))):
                            hit = True; break
                ok += hit
            if ok > best[0]: best = (ok, base)
        if best[0] >= 0.9 * len(pcs): self.wram = best[1]


# ---------------------------------------------------------------- tracing
class Tracer:
    def __init__(self, emu, code):
        self.emu = emu; self.M = emu.memory; self.A7 = emu.memory.register_arm7; self.code = code
        self.shadow = bytearray(0x100); self.frame = 0; self.events = []; self.miss = 0; self.ok = 0; self.dirty = [True] * 16
        self.pcs = collections.Counter(); self.vol = collections.defaultdict(list)

    def regs(self):
        a = self.A7; return [getattr(a, 'r%d' % i) for i in range(15)] + [a.pc]

    def hook(self, addr, size):
        a = self.A7; th = bool(a.cpsr & 0x20); pc = a.pc
        self.pcs[(pc, th)] += 1
        R = self.regs(); v = None
        for back in ((4, 2, 6, 0) if th else (8, 4, 12, 0)):
            w = self.code.word(pc - back, th)
            if w is None: continue
            v = thumb_store(w, R, addr) if th else arm_store(w, R, addr)
            if v is not None: break
        if v is None: self.miss += 1; return
        self.ok += 1
        o = addr - 0x04000400
        if not 0 <= o < 0x100: return
        size = size if size in (1, 2, 4) else 4
        sh = (addr & 3) * 8 if size < 4 else 0
        val = (v >> sh if size == 4 else v) & ((1 << (8 * size)) - 1)
        ch, reg = o >> 4, o & 15
        prev = int.from_bytes(self.shadow[ch * 16:ch * 16 + 4], 'little') if ch < 16 else 0
        self.shadow[o:o + size] = val.to_bytes(size, 'little')
        if ch < 16 and reg >= 4: self.dirty[ch] = True
        if ch < 16 and reg <= 3:
            cnt = int.from_bytes(self.shadow[ch * 16:ch * 16 + 4], 'little')
            if cnt >> 31 and (reg + size > 3) and (not (prev >> 31) or self.dirty[ch]):
                self.dirty[ch] = False
                self.key_on(ch, cnt)
            elif cnt >> 31:
                self.vol[ch].append((self.frame, cnt & 0x7f, (cnt >> 8) & 3))
            elif reg + size > 3:
                self.vol[ch].append((self.frame, -1, 0))

    def key_on(self, ch, cnt):
        r = self.shadow[ch * 16:ch * 16 + 16]
        sad = int.from_bytes(r[4:8], 'little') & 0x07fffffc; tmr = int.from_bytes(r[8:10], 'little')
        pnt = int.from_bytes(r[10:12], 'little'); ln = int.from_bytes(r[12:16], 'little') & 0x3fffff
        fmt = (cnt >> 29) & 3; rep = (cnt >> 27) & 3
        self.vol[ch] = [(self.frame, cnt & 0x7f, (cnt >> 8) & 3)]
        self.events.append(dict(f=self.frame, ch=ch, sad=sad, tmr=tmr, pnt=pnt, len=ln, fmt=fmt, rep=rep,
                                vol=cnt & 0x7f, shift=(cnt >> 8) & 3, pan=(cnt >> 16) & 0x7f, duty=(cnt >> 24) & 7,
                                env=self.vol[ch]))

    probe = False

    def run(self, frames):
        self.M.register_write(0x04000400, self.hook, 0x100)
        for i in range(frames):
            self.frame = i; self.emu.cycle()
            if i == 120 and self.code.wram is None and self.probe:   # find where the WRAM code came from
                self.code.locate_wram(list(self.pcs)); return


def read_sample(M, ev):
    """PCM of a traced sample from main RAM, decoded like an SWAV -> (int16 array, loop start or None)"""
    import sdatplay as sp
    words = ev['pnt'] + ev['len']
    if not 0x02000000 <= ev['sad'] < 0x02400000 or words <= 0 or words > 0x40000: return None, None
    raw = struct.pack('<%dI' % words, *M.read(ev['sad'], ev['sad'] + 4 * words, 4, False))
    class W: pass
    w = W(); w.data = raw; w.waveType = ev['fmt']; w.loopOffset = ev['pnt']; w.isLooped = ev['rep'] == 1
    w.sampleRate = 32728
    x, _, loop = sp.decode_swav(w)
    return x, loop


_EMU = None
def new_emu(path):
    global _EMU
    from desmume.emulator import DeSmuME
    if _EMU is None: _EMU = DeSmuME()
    _EMU.open(os.path.abspath(path)); return _EMU


def trace_set(d, outd, seconds=75.0, max_tracks=None):
    os.makedirs(outd, exist_ok=True)
    minis = sorted(glob.glob(os.path.join(d, '**', '*.mini2sf'), recursive=True))[:max_tracks]
    samples = {}; tracks = []; wram = None; import time
    for mi in minis:
        rom, tags = rom_of(mi)
        p = os.path.join(outd, '_t.nds'); open(p, 'wb').write(rom)
        code = Code(rom)
        if wram is None:                                         # probe: where the driver's WRAM code comes from
            emu = new_emu(p); T = Tracer(emu, code); T.probe = True; T.run(121)
            emu.memory.register_write(0x04000400, None, 0x100); wram = code.wram if code.wram is not None else -1
        code.wram = wram if wram >= 0 else None
        length = rip.secs(tags.get('length')) or seconds
        t0 = time.time(); emu = new_emu(p); T = Tracer(emu, code)
        T.run(int(min(seconds, length + 2) * FPS))
        notes = []; DIV = {0: 1.0, 1: 0.5, 2: 0.25, 3: 1 / 16}
        for ev in T.events:
            env = ev['env']; f0 = ev['f']
            stop = next((f for f, v, sh in env if v < 0), None)
            dur = ((stop if stop is not None else (env[-1][0] if len(env) > 1 else f0 + 6)) - f0) / FPS
            amp = max([v / 127 * DIV[sh] for f, v, sh in env[:6] if v >= 0] or [ev['vol'] / 127 * DIV[ev['shift']]])
            base = dict(t=round(f0 / FPS, 3), dur=round(max(1 / FPS, dur), 3), tmr=ev['tmr'], amp=round(amp, 4), pan=ev['pan'], ch=ev['ch'])
            if ev['fmt'] == 3:
                notes.append(dict(base, psg='noise' if ev['ch'] >= 14 else int(ev['duty']))); continue
            key = (ev['sad'], ev['fmt'], ev['pnt'], ev['len'])
            if key not in samples:
                x, loop = read_sample(emu.memory, ev)
                if x is None or len(x) < 16: continue
                samples[key] = dict(id=len(samples), pcm=x, loop=loop, fmt=ev['fmt'], timers=collections.Counter(), n=0, tracks=set(), env=[])
            sm = samples[key]; sm['timers'][ev['tmr']] += 1; sm['n'] += 1; sm['tracks'].add(tags.get('title', os.path.basename(mi)))
            if len(sm['env']) < 24: sm['env'].append([(f - f0, v, sh) for f, v, sh in env[:120]])
            notes.append(dict(base, sample=sm['id']))
        tracks.append(dict(file=os.path.relpath(mi, d), title=tags.get('title'), length=rip.secs(tags.get('length')), notes=notes,
                           decoded=T.ok, missed=T.miss))
        print(os.path.basename(mi)[:50], len(T.events), 'key-ons', T.ok, 'decoded', T.miss, 'missed', len(samples),
              'samples so far', 'wram@%s' % (hex(code.wram) if code.wram is not None else '-'), '%.0fs' % (time.time() - t0), flush=True)
        emu.memory.register_write(0x04000400, None, 0x100)
    os.remove(os.path.join(outd, '_t.nds'))
    np.savez_compressed(os.path.join(outd, 'samples.npz'), **{f's{s["id"]}': s['pcm'] for s in samples.values()})
    meta = [dict(id=s['id'], fmt=s['fmt'], loop=s['loop'], length=len(s['pcm']), n=s['n'], tracks=sorted(s['tracks']),
                 timers=dict(s['timers'].most_common(40)), env=s['env']) for s in samples.values()]
    with open(os.path.join(outd, 'trace.json.tmp'), 'w') as f:
        json.dump(dict(set=d, samples=meta, tracks=tracks), f)
    os.replace(os.path.join(outd, 'trace.json.tmp'), os.path.join(outd, 'trace.json'))
    return len(samples), len(tracks)


if __name__ == '__main__':
    print(trace_set(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 75.0))


def _env(seqs):
    """median envelope of a sample's traced key-ons -> attack / decay / sustain / release"""
    DIV = {0: 1.0, 1: 0.5, 2: 0.25, 3: 1 / 16}
    A = []; D = []; S = []; R = []
    for seq in seqs:
        pts = [(f, v / 127 * DIV[sh]) for f, v, sh in seq if v >= 0]
        if len(pts) < 2: continue
        amps = [a for _, a in pts]; pk = int(np.argmax(amps)); peak = amps[pk] or 1e-6
        A.append(pts[pk][0] / FPS)
        stop = next((f for f, v, sh in seq if v < 0), None)
        body = [(f, a) for f, a in pts[pk:] if stop is None or f < stop]
        if len(body) >= 3:
            tail = [a for f, a in body if f >= body[-1][0] - 10] or [body[-1][1]]
            sus = max(1e-3, np.median(tail) / peak); S.append(sus)
            reach = next((f for f, a in body if a <= peak * (sus + 0.1 * (1 - sus))), body[-1][0])
            D.append(max(0.01, (reach - pts[pk][0]) / FPS))
        if stop is not None:
            pre = [(f, a) for f, a in pts if f < stop]
            fall = [f for f, a in pre if a < 0.5 * peak and f > pts[pk][0]]
            R.append(max(0.02, (stop - (fall[0] if fall else stop - 2)) / FPS))
    med = lambda v, d: float(np.median(v)) if v else d
    sus = med(S, 1.0)
    return dict(attack=max(0.001, med(A, 0.0)), decay=med(D, 1.0) if sus < 0.97 else 20.0,
                sustain_cb=min(1440, -200 * math.log10(max(1e-3, sus))), release=min(4.0, med(R, 0.15)))


def alt_from_trace(outd):
    """dstrace output -> (alt meta, samples): one instrument per pitched sample (root measured at its usual playback
    rate), the unpitched samples as one drum instrument, the PSG squares (by duty) and noise as instruments too"""
    import alt, dsbank
    T = json.load(open(os.path.join(outd, 'trace.json'))); Z = np.load(os.path.join(outd, 'samples.npz'))
    samples = {}; smeta = {}; instruments = []; by_sample = {}; kits = []
    rate_of = lambda tmr: CLK / max(1, 65536 - tmr)
    def drum_slot(env):
        """the next free key of the newest trace kit (a new kit every 48 sounds)"""
        if not kits or len(kits[-1]['zones']) >= 48:
            kits.append(dict(id=len(instruments), name=f'trace kit {len(kits)}', kind='drum', zones=[], env=env)); instruments.append(kits[-1])
        return kits[-1], 36 + len(kits[-1]['zones'])
    import hashlib
    groups = {}                                       # the driver reloads a sample to a new address per track: merge copies
    for s in T['samples']:
        h = (hashlib.md5(Z['s%d' % s['id']].tobytes()).hexdigest(), s['loop'])
        if h not in groups: groups[h] = dict(s, ids=[s['id']], timers=collections.Counter(), env=[])
        g = groups[h]
        if s['id'] not in g['ids']: g['ids'].append(s['id'])
        g['timers'].update({int(k): v for k, v in s['timers'].items()}); g['env'] = (g['env'] + s['env'])[:24]
    for s in groups.values():
        x = Z['s%d' % s['id']]
        tm = collections.Counter({int(k): v for k, v in s['timers'].items()})
        r0 = rate_of(tm.most_common(1)[0][0]) if tm else 16000.0
        semis = {round(12 * math.log2(rate_of(t) / r0)) for t in tm}
        one_shot = len(semis) <= 1 and s['loop'] is None              # always played at one pitch, never held
        root, inf = alt.measure_pitch(x, r0, s['loop'])
        if one_shot: inf = dict(inf, one_shot=True); root = None
        sid = len(samples); samples[sid] = x
        smeta[str(sid)] = dict(rate=int(round(r0)), loop=s['loop'], fmt={0: 'pcm8', 1: 'pcm16', 2: 'adpcm'}.get(s['fmt'], 'pcm16'),
                               root=root, pitch=inf)
        env = _env(s['env'])
        if root is None:
            drum, k = drum_slot(env)
            drum['zones'].append(dict(s=sid, key=k, root=float(k), env=env, r0=r0))
            for i in s['ids']: by_sample[i] = (drum['id'], k, r0, None)
        else:
            ins = dict(id=len(instruments), name=f'trace s{s["id"]}', kind='mel', env=env,
                       zones=[dict(s=sid, lo=0, hi=127, root=root, env=env)])
            instruments.append(ins)
            for i in s['ids']: by_sample[i] = (ins['id'], None, r0, root)
    psg = {}
    def psg_inst(kind):
        if kind in psg: return psg[kind]
        sid = len(samples)
        if kind == 'noise':
            x = dsbank.psg_noise(); samples[sid] = x; smeta[str(sid)] = dict(rate=dsbank.PSG_RATE, loop=0, fmt='psg', root=None)
            drum, k = drum_slot(dict(attack=0.001, decay=0.3, sustain_cb=1440, release=0.05))
            drum['zones'].append(dict(s=sid, key=k, root=float(k), env=dict(attack=0.001, decay=0.3, sustain_cb=1440, release=0.05)))
            psg[kind] = (drum['id'], k); return psg[kind]
        x = np.tile(dsbank.psg_square(int(kind)), 4); samples[sid] = x
        smeta[str(sid)] = dict(rate=dsbank.PSG_RATE, loop=0, fmt='psg', root=69.0)
        ins = dict(id=len(instruments), name=f'psg duty {kind}', kind='mel', env=dict(attack=0.001, decay=20, sustain_cb=0, release=0.05),
                   zones=[dict(s=sid, lo=0, hi=127, root=69.0)])
        instruments.append(ins); psg[kind] = (ins['id'], None); return psg[kind]
    tracks = []
    for tr in T['tracks']:
        notes = []
        for n in tr['notes']:
            vel = int(round(127 * math.sqrt(max(1e-4, min(1.0, n.get('amp', 0.5))))))
            if 'psg' in n:
                pi = psg_inst(str(n['psg']) if n['psg'] != 'noise' else 'noise')
                if pi is None: continue
                if pi[1] is not None: key = pi[1]
                else: key = 69 + 12 * math.log2(max(1e-3, rate_of(n['tmr']) / 8) / 440.0)
                notes.append(dict(t=n['t'], dur=n['dur'], key=round(key, 2), vel=vel, inst=pi[0], ch=n['ch'], psg='noise' if pi[1] is not None else 'sq'))
                continue
            if n['sample'] not in by_sample: continue
            iid, dkey, r0, root = by_sample[n['sample']]
            key = dkey if dkey is not None else root + 12 * math.log2(rate_of(n['tmr']) / r0)
            notes.append(dict(t=n['t'], dur=n['dur'], key=round(key, 2), vel=vel, inst=iid, ch=n['ch']))
        import alt as A_
        bpm, ph = A_.estimate_beat([n['t'] for n in notes]) if notes else (120.0, 0.0)
        tracks.append(dict(title=tr['title'] or tr['file'], file=tr['file'], length=tr.get('length'), bpm=bpm, beat0=ph, notes=notes))
    return dict(source='trace', title='', samples=smeta, instruments=instruments, tracks=tracks), samples
