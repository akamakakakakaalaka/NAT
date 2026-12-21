"""Minimal SoundFont 2 reader (preset / instrument / sample listing) and writer.

Writer model:
  Sample(name, pcm16 (numpy int16), rate, root, correction cents, loop (start, end) or None)
  Zone(sample, keylo, keyhi, vello=0, velhi=127, gens={generator: value})
  Instrument(name, zones, global_gens)
  Preset(name, bank, program, [(instrument, keylo, keyhi, gens)])
"""
import struct
import numpy as np

GEN = dict(startAddrsOffset=0, endAddrsOffset=1, startloopAddrsOffset=2, endloopAddrsOffset=3, startAddrsCoarseOffset=4,
           modLfoToPitch=5, vibLfoToPitch=6, modEnvToPitch=7, initialFilterFc=8, initialFilterQ=9, modLfoToFilterFc=10,
           modEnvToFilterFc=11, endAddrsCoarseOffset=12, modLfoToVolume=13, chorusEffectsSend=15, reverbEffectsSend=16,
           pan=17, delayModLFO=21, freqModLFO=22, delayVibLFO=23, freqVibLFO=24, delayModEnv=25, attackModEnv=26,
           holdModEnv=27, decayModEnv=28, sustainModEnv=29, releaseModEnv=30, keynumToModEnvHold=31,
           keynumToModEnvDecay=32, delayVolEnv=33, attackVolEnv=34, holdVolEnv=35, decayVolEnv=36, sustainVolEnv=37,
           releaseVolEnv=38, keynumToVolEnvHold=39, keynumToVolEnvDecay=40, instrument=41, keyRange=43, velRange=44,
           startloopAddrsCoarseOffset=45, keynum=46, velocity=47, initialAttenuation=48, endloopAddrsCoarseOffset=50,
           coarseTune=51, fineTune=52, sampleID=53, sampleModes=54, scaleTuning=56, exclusiveClass=57,
           overridingRootKey=58)
GEN_NAME = {v: k for k, v in GEN.items()}


def timecents(sec):
    return int(round(1200 * np.log2(max(sec, 0.001))))


# ---------------------------------------------------------------- reader
def _chunks(b, o, end):
    while o < end:
        cid = b[o:o + 4]; n = struct.unpack_from('<I', b, o + 4)[0]
        yield cid, o + 8, n
        o += 8 + n + (n & 1)


class Reader:
    def __init__(self, path):
        b = open(path, 'rb').read(); self.b = b
        assert b[:4] == b'RIFF' and b[8:12] == b'sfbk'
        self.lists = {}
        for cid, o, n in _chunks(b, 12, len(b)):
            if cid == b'LIST':
                kind = b[o:o + 4]; self.lists[kind] = {c: (oo, nn) for c, oo, nn in _chunks(b, o + 4, o + n)}
        p = self.lists[b'pdta']
        def recs(tag, fmt, size):
            o, n = p[tag]; return [struct.unpack_from(fmt, b, o + i * size) for i in range(n // size)]
        self.phdr = recs(b'phdr', '<20sHHHIII', 38); self.pbag = recs(b'pbag', '<HH', 4); self.pgen = recs(b'pgen', '<HH', 4)
        self.inst = recs(b'inst', '<20sH', 22); self.ibag = recs(b'ibag', '<HH', 4); self.igen = recs(b'igen', '<HH', 4)
        self.shdr = recs(b'shdr', '<20sIIIIIBbHH', 46)
        so, sn = self.lists[b'sdta'][b'smpl']; self.smpl_off = so

    @staticmethod
    def nm(x): return x.split(b'\0')[0].decode('latin-1')

    def presets(self):
        return [(self.nm(h[0]), h[2], h[1]) for h in self.phdr[:-1]]     # name, bank, program

    def sample_pcm(self, i):
        name, start, end, ls, le, rate, key, corr, link, typ = self.shdr[i]
        return np.frombuffer(self.b, '<i2', end - start, self.smpl_off + 2 * start), rate, key, corr, (ls - start, le - start)


# ---------------------------------------------------------------- writer
class Sample:
    def __init__(self, name, pcm, rate, root=60, corr=0, loop=None):
        self.name = name[:20]; self.pcm = np.asarray(pcm, np.int16); self.rate = int(rate); self.root = int(root)
        self.corr = int(corr)
        if loop is not None:                     # a loop outside the sample: none (players would sanitise it anyway)
            ls, le = int(loop[0]), min(int(loop[1]), len(self.pcm))
            loop = (ls, le) if 0 <= ls < le - 1 else None
        self.loop = loop


class Zone:
    def __init__(self, sample, keylo=0, keyhi=127, gens=None, vello=0, velhi=127):
        self.sample = sample; self.keylo = keylo; self.keyhi = keyhi; self.vello = vello; self.velhi = velhi
        self.gens = dict(gens or {})


class Instrument:
    def __init__(self, name, zones, gens=None):
        self.name = name[:20]; self.zones = zones; self.gens = dict(gens or {})


class Preset:
    def __init__(self, name, bank, program, layers):
        self.name = name[:20]; self.bank = bank; self.program = program; self.layers = layers   # [(Instrument, keylo, keyhi, gens)]


def _gen_bytes(gens):
    """ordered generator list: keyRange, velRange first, sampleID / instrument last (SF2 rules)"""
    items = []
    for k, v in gens.items():
        g = GEN[k] if isinstance(k, str) else k
        items.append((g, v))
    def order(gv):
        g = gv[0]
        return 0 if g == 43 else 1 if g == 44 else 3 if g in (41, 53) else 2
    out = b''
    for g, v in sorted(items, key=order):
        if g in (43, 44): out += struct.pack('<HBB', g, v[0], v[1])
        elif isinstance(v, int) and v < 0: out += struct.pack('<Hh', g, v)
        else: out += struct.pack('<HH', g, v & 0xFFFF)
    return out


def write(path, presets, name='KCEO GM', info=None):
    insts = []; samples = []
    for p in presets:
        for inst, *_ in p.layers:
            if inst not in insts: insts.append(inst)
    for inst in insts:
        for z in inst.zones:
            if z.sample not in samples: samples.append(z.sample)
    # sdta
    smpl = bytearray(); sh = b''
    for s in samples:
        start = len(smpl) // 2; smpl += s.pcm.astype('<i2').tobytes(); end = len(smpl) // 2
        smpl += b'\0' * 92                       # 46 zero samples after each sample (spec)
        if s.loop: ls, le = start + s.loop[0], start + s.loop[1]
        else: ls, le = max(start, end - 8), max(start + 1, end - 1)
        sh += struct.pack('<20sIIIIIBbHH', s.name.encode('latin-1', 'replace'), start, end, ls, le, s.rate, s.root, s.corr, 0, 1)
    sh += struct.pack('<20sIIIIIBbHH', b'EOS', 0, 0, 0, 0, 0, 0, 0, 0, 0)
    sid = {id(s): i for i, s in enumerate(samples)}
    # instruments
    inst_b = b''; ibag = b''; igen = b''; gi = 0; bi = 0
    for inst in insts:
        inst_b += struct.pack('<20sH', inst.name.encode('latin-1', 'replace'), bi)
        if inst.gens:
            ibag += struct.pack('<HH', gi, 0); g = _gen_bytes(inst.gens); igen += g; gi += len(g) // 4; bi += 1
        for z in inst.zones:
            gens = dict(z.gens); gens['keyRange'] = (z.keylo, z.keyhi)
            if (z.vello, z.velhi) != (0, 127): gens['velRange'] = (z.vello, z.velhi)
            if z.sample.loop and 'sampleModes' not in gens: gens['sampleModes'] = 1
            gens['sampleID'] = sid[id(z.sample)]
            ibag += struct.pack('<HH', gi, 0); g = _gen_bytes(gens); igen += g; gi += len(g) // 4; bi += 1
    inst_b += struct.pack('<20sH', b'EOI', bi); ibag += struct.pack('<HH', gi, 0); igen += struct.pack('<HH', 0, 0)
    iid = {id(x): i for i, x in enumerate(insts)}
    # presets (sorted by bank/program as many players expect)
    ph = b''; pbag = b''; pgen = b''; gi = 0; bi = 0
    for p in sorted(presets, key=lambda p: (p.bank, p.program)):
        ph += struct.pack('<20sHHHIII', p.name.encode('latin-1', 'replace'), p.program, p.bank, bi, 0, 0, 0)
        for inst, lo, hi, gens in p.layers:
            gens = dict(gens or {}); gens['keyRange'] = (lo, hi); gens['instrument'] = iid[id(inst)]
            pbag += struct.pack('<HH', gi, 0); g = _gen_bytes(gens); pgen += g; gi += len(g) // 4; bi += 1
    ph += struct.pack('<20sHHHIII', b'EOP', 0, 0, bi, 0, 0, 0); pbag += struct.pack('<HH', gi, 0); pgen += struct.pack('<HH', 0, 0)
    pmod = b'\0' * 10; imod = b'\0' * 10
    def ck(cid, data): return cid + struct.pack('<I', len(data)) + data + (b'\0' if len(data) & 1 else b'')
    def lst(kind, body): return ck(b'LIST', kind + body)
    def zstr(v):                                 # INFO strings: zero-terminated, padded to an even size
        b = v.encode('latin-1', 'replace') + b'\0'
        return b + (b'\0' if len(b) & 1 else b'')
    inf = ck(b'ifil', struct.pack('<HH', 2, 1)) + ck(b'isng', zstr('EMU8000')) + ck(b'INAM', zstr(name))
    IDS = {'comment': 'ICMT', 'copyright': 'ICOP', 'software': 'ISFT', 'engineer': 'IENG', 'date': 'ICRD', 'product': 'IPRD'}
    for k, v in (info or {}).items():
        cid = IDS.get(k, k)
        if len(cid) != 4: raise ValueError(f'INFO chunk id must be 4 characters: {k!r}')
        inf += ck(cid.encode(), zstr(v))
    pdta = (ck(b'phdr', ph) + ck(b'pbag', pbag) + ck(b'pmod', pmod) + ck(b'pgen', pgen) + ck(b'inst', inst_b) +
            ck(b'ibag', ibag) + ck(b'imod', imod) + ck(b'igen', igen) + ck(b'shdr', sh))
    body = b'sfbk' + lst(b'INFO', inf) + lst(b'sdta', ck(b'smpl', bytes(smpl))) + lst(b'pdta', pdta)
    open(path, 'wb').write(b'RIFF' + struct.pack('<I', len(body)) + body)
    return len(samples), len(insts), len(presets)
