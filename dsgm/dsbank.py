"""DS SBNK instruments -> SoundFont 2 instruments with General MIDI pitch.

An SBNK instrument is a single note definition, a key-range table (drum sets) or key regions (multi-sampled
melodic instruments). Each note definition names a SWAV (or a PSG square / noise channel), the key at which the
SWAV plays at its own rate (DS "root"), ADSR and pan.

Pitch normalisation: on the DS, key K plays the SWAV at rate * 2^((K - root) / 12), so the note sounds
p_sample + K - root, where p_sample is the pitch the recording has at its own rate. Sequences compensate for roots
that are an octave or a few semitones off; a GM soundfont cannot, so here the SF2 root key and fine tune are set from
p_sample itself (YIN for the pitch, the harmonic series for the octave) and key K then sounds K. Unpitched
samples (noise, drums) keep the DS root. PSG squares are a 440 Hz cycle (the DS plays A4 at the root's timer).

Envelope: the DS envelope runs in dB (attack: exponential approach to 0 dB; decay and release: fixed dB per
5.2 ms update; sustain: a level from the dB-square table), which maps onto the SF2 volume envelope directly.
"""
import sys, os, math, json, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'port', 'kceo_sf')); sys.path.insert(0, os.path.join(HERE, '..', 'port', 'gun_arr'))
import sdatplay as sp
import ndspy.soundBank as sb
import sf2
from audition import yin
import octave as octv

PSG_RATE = 28160                                    # 64 samples per 440 Hz cycle


# ---------------------------------------------------------------- envelope
def _tc(sec):
    return sf2.timecents(max(0.001, sec))


def env_gens(atk, dec, sus, rel):
    """DS ADSR (0-127 each) -> SF2 volume-envelope generators"""
    g = {}
    a = sp.cnv_attack(atk)
    if a == 0: t = 0.001
    else:
        amp = sp.AMPL_MIN; n = 0
        while amp < -6 * 10 * 128 and n < 5000: amp = (a * amp) // 255; n += 1          # frames to reach -6 dB
        t = 2 * n * sp.FRAME                                    # a linear amplitude ramp is at -6 dB half way
    g['attackVolEnv'] = _tc(t)
    def fall(v):
        d = sp.cnv_fall(v)
        if d >= 0xFFFF: return 0.001
        dbs = d / 1280.0 / sp.FRAME                             # dB per second
        return min(100.0, 100.0 / dbs)
    sl = sp.DB_SQ[sus]                                          # 0.1 dB = 1 cB
    g['sustainVolEnv'] = int(min(1440, -sl))
    g['decayVolEnv'] = _tc(fall(dec)) if sl < 0 else _tc(fall(dec))
    g['releaseVolEnv'] = _tc(fall(rel))
    return g


# ---------------------------------------------------------------- samples
def psg_square(duty):
    ph = np.arange(64) / 64.0
    return (np.where(ph < (duty + 1) / 8.0, 1.0, -1.0) * 9000).astype(np.int16)


def psg_noise(steps=4096):
    lfsr = 0x7FFF; out = np.empty(steps, np.int16)
    for i in range(steps):                                      # the DS noise channel's 15-bit LFSR
        bit = lfsr & 1; lfsr >>= 1
        if bit: lfsr ^= 0x6000
        out[i] = 9000 if bit else -9000
    return np.repeat(out, 8)                                    # 8 samples per step at PSG_RATE = 3520 steps/s


def true_pitch(x, rate, loop, ds_root):
    """(midi pitch of the recording at its own rate, info); None when unpitched"""
    seg = octv.steady(x.astype(np.float64), rate, loop if loop is not None else 0, loop is not None)
    if len(seg) < 1024: return None, dict(how='short')
    f0, ap = yin(seg[:4096] if len(seg) >= 4096 else np.tile(seg, 4096 // len(seg) + 1)[:4096], rate, fmin=25,
                 fmax=min(4000, rate / 4))
    if not f0 or ap > 0.35: return None, dict(how='unpitched', ap=round(float(ap), 3))
    p = 69 + 12 * math.log2(f0 / 440.0)
    d = p - ds_root; d12 = d - 12 * round(d / 12)
    if abs(d12) <= 0.5 or ap > 0.12:                            # the DS root's pitch class, fine-tuned
        base = ds_root + 12 * round(d / 12) + (d12 if abs(d12) <= 0.5 else 0.0)
        how = 'ds-class'
    else:
        base = p; how = 'yin-class'
    k, inf = octv.octave_of(x.astype(np.float64), rate, loop if loop is not None else 0, loop is not None, round(base))
    if inf.get('how') in ('peak', 'peak-octave-up'):
        if abs(k) > 2:                                          # a partial 3+ octaves away: noise, not the pitch;
            return None, dict(how='octave-unclear', f0=round(float(f0), 2), ap=round(float(ap), 3), k=k)  # the DS root stands
        base += 12 * k
    return float(base), dict(how=how, f0=round(float(f0), 2), ap=round(float(ap), 3), octave=inf.get('how'), k=k)


# ---------------------------------------------------------------- instruments
class DSInstrument:
    """zones: [dict(lo, hi, src, ds_root, adsr, pan, key)] where src = ('pcm', slot, wave) | ('sq', duty) | ('noise',)"""
    def __init__(self, kind, zones):
        self.kind = kind; self.zones = zones


def _src(nd):
    if nd.type == sb.NoteType.PCM: return ('pcm', nd.waveArchiveIDID, nd.waveID)
    if nd.type == sb.NoteType.PSG_SQUARE_WAVE: return ('sq', (getattr(nd, 'dutyCycle', None) or nd.waveID) & 7)
    return ('noise',)


def _zone(nd, lo, hi, key=None):
    return dict(lo=lo, hi=hi, src=_src(nd), ds_root=int(nd.pitch), adsr=(nd.attack, nd.decay, nd.sustain, nd.release),
                pan=int(nd.pan), key=key)


def read_instrument(sbnk, prg):
    ins = sbnk.instruments
    if prg >= len(ins) or ins[prg] is None: return None
    i = ins[prg]
    if isinstance(i, sb.SingleNoteInstrument):
        return DSInstrument('single', [_zone(i.noteDefinition, 0, 127)])
    if isinstance(i, sb.RegionalInstrument):
        zs = []; lo = 0
        for r in i.regions:
            if r.noteDefinition is not None: zs.append(_zone(r.noteDefinition, lo, min(127, r.lastPitch)))
            lo = r.lastPitch + 1
            if lo > 127: break
        return DSInstrument('split', zs) if zs else None
    if isinstance(i, sb.RangeInstrument):
        zs = []
        for j, nd in enumerate(i.noteDefinitions):
            k = i.firstPitch + j
            if nd is not None and 0 <= k <= 127: zs.append(_zone(nd, k, k, key=k))
        if not zs: return None
        waves = {z['src'] for z in zs}; roots = {z['ds_root'] for z in zs}
        # the DS drum-set type: melodic only when every key plays one wave from one root (a stretched single sample)
        kind = 'range' if len(waves) == 1 and len(roots) == 1 and len(zs) > 2 else 'drum'
        return DSInstrument(kind, zs)
    return None


class SampleCache:
    """decoded waves and their measured pitch, per SDAT bank"""
    def __init__(self, bank):
        self.bank = bank; self.s = {}; self.p = {}

    def sample(self, src, name):
        if src in self.s: return self.s[src]
        if src[0] == 'pcm':
            w = self.bank.wave(src[1], src[2])
            if w is None or len(w[0]) < 16: self.s[src] = None; return None
            x, rate, loop = w
            if loop is not None and loop >= len(x) - 2: loop = None
            smp = sf2.Sample(name, x, rate, 60, 0, (loop, len(x)) if loop is not None else None)
        elif src[0] == 'sq':
            smp = sf2.Sample(name, np.tile(psg_square(src[1]), 4), PSG_RATE, 69, 0, (0, 256))
        else:
            n = psg_noise(); smp = sf2.Sample(name, n, PSG_RATE, 60, 0, (0, len(n)))
        smp.src = src
        self.s[src] = smp
        return smp

    def pitch(self, src, ds_root):
        """GM root (float midi) of a source, or None for unpitched"""
        if src[0] == 'sq': return 69.0, dict(how='psg')
        if src[0] == 'noise': return None, dict(how='noise')
        k = (src, ds_root)
        if k not in self.p:
            s = self.s.get(src)
            if s is None: self.p[k] = (None, dict(how='missing'))
            else: self.p[k] = true_pitch(s.pcm, s.rate, s.loop[0] if s.loop else None, ds_root)
        return self.p[k]


def sf2_instrument(ds, cache, name, drum_map=None, normalise=True):
    """-> (sf2.Instrument, info). drum_map: {DS key: GM key} places drum-set keys on new keys (same sound)."""
    zones = []; info = []
    for zi, z in enumerate(ds.zones):
        smp = cache.sample(z['src'], f'{name[:14]}_{zi}')
        if smp is None: continue
        gens = env_gens(*z['adsr'])
        pan = round((z['pan'] - 64) / 64 * 500)
        if pan: gens['pan'] = max(-500, min(500, pan))
        if ds.kind == 'drum' or drum_map is not None:
            K = z['key'] if z['key'] is not None else z['lo']
            G = drum_map.get(K) if drum_map else K
            if G is None: continue
            # same sound as DS key K, now on key G: root' = ds_root + (G - K) (PCM and PSG alike)
            root = z['ds_root'] + (G - K)
            gens['overridingRootKey'] = max(0, min(127, root))
            zones.append(sf2.Zone(smp, G, G, gens)); info.append(dict(key=K, gm_key=G, src=list(z['src']), how='drum'))
            continue
        if normalise:
            p, inf = cache.pitch(z['src'], z['ds_root'])
        else:
            p, inf = (69.0 if z['src'][0] == 'sq' else float(z['ds_root'])), dict(how='ds')
        if p is None:                                          # unpitched: keep the DS mapping
            p = float(z['ds_root']) if z['src'][0] != 'sq' else 69.0
        r = int(round(p)); corr = int(round((r - p) * 100))
        if not 0 <= r <= 127: r = max(0, min(127, r)); corr = 0
        gens['overridingRootKey'] = r
        if corr: gens['fineTune'] = corr
        zones.append(sf2.Zone(smp, z['lo'], z['hi'], gens))
        info.append(dict(lo=z['lo'], hi=z['hi'], src=list(z['src']), ds_root=z['ds_root'], root=round(p, 2), **inf))
    return (sf2.Instrument(name, zones) if zones else None), info
