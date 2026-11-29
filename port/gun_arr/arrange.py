"""Arrange a transcribed MP2000-mixer song (capture.py notes) for the 2002 GUN driver, with the host's
own instruments:
  PSG notes (sq1 / sq2 / wave)  -> GUN PSG tracks 0 / 1 / 2 (D events; GUN note n sounds at MIDI 36 + n)
  PCM drums, noise drums         -> the host's drum samples (nearest by spectrum), tracks 4-5 first
  PCM pitched parts              -> the host's melodic samples (nearest by timbre and range), tracks 6-9 first,
                                    transposed with the B note form; overflow may borrow a free DS track or,
                                    for a sustained line, a free pulse track
Every GUN track is monophonic, so voices are allocated note by note."""
import math, collections
import numpy as np
import gun

C4 = 261.6256


def pcm_features(rom, wave, midi=60.0, maxlen=16384):
    """timbre features of an MP2000 sample played at `midi` (from its PCM and header)"""
    import struct
    o = wave - 0x08000000
    typ, st, freq, loop, size = struct.unpack_from('<HHIII', rom, o)
    d = np.frombuffer(rom[o + 16:o + 16 + min(size, maxlen)], np.int8).astype(float)
    if len(d) < 64: return None
    rate = freq / 1024.0 * 2 ** ((midi - 60) / 12.0)
    f0 = C4 * 2 ** ((midi - 60) / 12.0)
    looped = bool(st & 0x4000) or bool(typ & 0x4000)
    if looped and loop < len(d) and len(d) < rate * 0.6:       # short looped sample: extend with its loop
        body = d[loop:] if len(d) - loop > 8 else d
        reps = int(rate * 0.6 / max(1, len(body))) + 1
        d = np.concatenate([d] + [body] * reps)
    n = min(len(d), 8192); x = d[:n] * np.hanning(n)
    S = np.abs(np.fft.rfft(x)); f = np.fft.rfftfreq(n, 1 / rate); P = S ** 2
    hp = []
    for h in range(1, 9):
        band = (f > h * f0 * 0.97) & (f < h * f0 * 1.03)
        hp.append(float(20 * np.log10(S[band].max() + 1e-9)) if band.any() and h * f0 < rate / 2 else -60.0)
    m = max(hp); hp = [max(-60.0, v - m) for v in hp]
    q = max(1, len(d) // 4)
    harm = sum(P[(f > h * f0 * 0.97) & (f < h * f0 * 1.03)].sum() for h in range(1, 9))
    tot = P.sum() + 1e-9
    return dict(hp=hp, centroid_ratio=float((P * f).sum() / tot / f0), decay=float(np.sqrt((d[3 * q:] ** 2).mean()) / (np.sqrt((d[:q] ** 2).mean()) + 1e-9)),
                harmonicity=float(harm / tot), looped=looped, rms=float(np.sqrt((d[:min(len(d), int(rate * 0.3))] ** 2).mean())),
                low=float(P[f < 150].sum() / tot), mid=float(P[(f >= 150) & (f < 2000)].sum() / tot),
                high=float(P[f >= 5000].sum() / tot), centroid=float((P * f).sum() / tot), length_s=len(d) / rate)


def timbre_dist(a, b):
    hp = np.mean((np.array(a['hp']) / 20.0 - np.array(b['hp']) / 20.0) ** 2)
    cr = (math.log((a['centroid_ratio'] or 1) + 0.5) - math.log((b['centroid_ratio'] or 1) + 0.5)) ** 2
    dc = (min(a['decay'], 1.5) - min(b['decay'], 1.5)) ** 2
    hm = (a['harmonicity'] - b['harmonicity']) ** 2
    return hp + 0.6 * cr + 0.8 * dc + 0.5 * hm


def drum_dist(a, b):
    return (2 * (a['low'] - b['low']) ** 2 + (a['mid'] - b['mid']) ** 2 + 2 * (a['high'] - b['high']) ** 2
            + 0.5 * (math.log(a['centroid'] + 50) - math.log(b['centroid'] + 50)) ** 2
            + 0.3 * (min(a['decay'], 1.5) - min(b['decay'], 1.5)) ** 2)


def drum_role(feat):
    if feat['low'] > 0.5: return 'kick'
    if feat['high'] > 0.12 or feat['centroid'] > 2400: return 'cymbal' if feat['decay'] > 0.3 else 'hat'
    return 'snare'


class Arranger:
    def __init__(self, host_rom, host_inst, src_rom, opts=None):
        self.hrom = host_rom; self.H = host_inst; self.srom = src_rom
        self.opts = dict(ds_tracks=[4, 5, 6, 7, 8, 9], drum_pref=[4, 5], mel_pref=[6, 7, 8, 9],
                         tr_lo=-30, tr_hi=26, psg_max_vol=12)
        self.opts.update(opts or {})
        U = host_inst['usage']
        self.mel = {int(i): v for i, v in host_inst['mel'].items() if v.get('midi') and v.get('hp')}
        # reliable pitched samples: periodic, used with transposes by the host
        self.mel = {i: v for i, v in self.mel.items() if v.get('pc_consistent') and not v.get('chord')
                    and (U[str(i)]['tr_max'] - U[str(i)]['tr_min'] >= 2)}
        self.drum = {int(i): v for i, v in host_inst['drum'].items()}
        self.usage = {int(i): v for i, v in U.items()}
        for i, v in self.mel.items():                 # register the host plays each sample in
            b = v['base']; u = self.usage[i]
            v['lo'], v['hi'] = b + u['tr_min'], b + u['tr_max']

    # ------------------------------------------------------------ sample mapping
    def classify_sources(self, notes):
        groups = collections.defaultdict(list)
        for n in notes:
            k = n['wave'] if n['kind'] == 'pcm' else n['kind']
            groups[k].append(n)
        info = {}
        for k, ns in groups.items():
            ms = [round(n['midi']) for n in ns if n['midi'] is not None]
            if k in ('sq1', 'sq2', 'wave'): info[k] = dict(kind='psg', n=len(ns)); continue
            if k == 'noise': info[k] = dict(kind='drum', role='hat', feat=dict(low=0.0, mid=0.2, high=0.4, centroid=6000.0, decay=0.1), n=len(ns)); continue
            distinct = len(set(ms))
            med = sorted(ms)[len(ms) // 2] if ms else 60
            feat = pcm_features(self.srom, k, med)
            if feat is None: continue
            pitched = distinct >= 3 or (distinct == 2 and abs(max(ms) - min(ms)) not in (0,) and feat['harmonicity'] > 0.5 and feat['looped'])
            if not pitched and feat['harmonicity'] > 0.6 and feat['looped'] and feat['length_s'] > 0.2: pitched = True
            info[k] = dict(kind='mel' if pitched else 'drum', feat=feat, n=len(ns), lo=min(ms) if ms else 60, hi=max(ms) if ms else 60,
                           med=med, role=None if pitched else drum_role(feat))
        return info

    def choose(self, info):
        """source sample -> host instrument (+ octave shift for melodic)"""
        m = {}
        for k, s in info.items():
            if s['kind'] == 'psg': continue
            if s['kind'] == 'drum':
                best = min(self.drum, key=lambda i: drum_dist(s['feat'], self.drum[i]))
                m[k] = dict(inst=best, base=None, role=s['role'])
                continue
            cands = []
            for i, h in self.mel.items():
                d = timbre_dist(s['feat'], h)
                # range: how far the source line sits outside the register the host plays this sample in
                out = max(0, h['lo'] - 3 - s['lo']) + max(0, s['hi'] - (h['hi'] + 3))
                d += 0.02 * out
                # transposes the driver must reach
                b = h['base']
                if s['lo'] - b < self.opts['tr_lo'] - 12 or s['hi'] - b > self.opts['tr_hi'] + 12: d += 5
                if s['feat']['looped'] and h['decay'] < 0.15: d += 0.3       # sustained part on a dying sample
                cands.append((d, i))
            cands.sort()
            i = cands[0][1]
            m[k] = dict(inst=i, base=self.mel[i]['base'], alts=[c[1] for c in cands[1:4]])
        return m

    # ------------------------------------------------------------ levels
    def host_pcm_rms(self, inst):
        import struct
        if not hasattr(self, '_hrms'): self._hrms = {}
        if inst not in self._hrms:
            t = gun.locate(self.hrom)['insts'] - 0x08000000
            p = struct.unpack_from('<I', self.hrom, t + 4 * inst)[0] - 0x08000000
            n = struct.unpack_from('<I', self.hrom, p + 4)[0]
            d = np.frombuffer(self.hrom[p + 12:p + 12 + min(n, 4096)], np.int8).astype(float)
            self._hrms[inst] = float(np.sqrt((d ** 2).mean())) if len(d) else 30.0
        return self._hrms[inst]

    def src_pcm_rms(self, wave):
        import struct
        if not hasattr(self, '_srms'): self._srms = {}
        if wave not in self._srms:
            o = wave - 0x08000000
            n = struct.unpack_from('<I', self.srom, o + 12)[0]
            d = np.frombuffer(self.srom[o + 16:o + 16 + min(n, 4096)], np.int8).astype(float)
            self._srms[wave] = float(np.sqrt((d ** 2).mean())) if len(d) else 30.0
        return self._srms[wave]

    def raw_level(self, n, k, mapping):
        h = mapping[k]['inst']
        return self.opts.get('ds_gain', 1.0) * 15.0 * n['level'] / 255.0 * self.src_pcm_rms(k) / max(4.0, self.host_pcm_rms(h))

    def vol_curve(self, n, k, info, mapping):
        """[(frame offset, nibble)] for a note: PSG follows the source's CGB envelope value (both drivers
        write the Game Boy envelope volume, 0-15); PCM follows level x envelope x sample loudness, matched
        by the host sample's loudness (both 8-bit PCM, linear volume)"""
        env = n['env'] or [255]
        sc = getattr(self, 'scale', 1.0)
        q = lambda x: max(1, min(15, int(round(x * sc))))
        if n['kind'] in ('sq1', 'sq2', 'wave'):
            vals = [q(e) for e in env]
        else:
            if k == 'noise':
                vals = [q(e * 0.8) for e in env]
            else:
                vals = [q(self.raw_level(n, k, mapping) * e / 255.0) for e in env]
        out = [(0, vals[1] if len(vals) > 1 else vals[0])]
        for t, v in enumerate(vals[2:], 2):
            if v != out[-1][1]: out.append((t, v))
        return out

    # ------------------------------------------------------------ allocation and writing
    def arrange(self, notes, t0, loop, end, jingle=False):
        info = self.classify_sources(notes)
        mapping = self.choose(info)
        raw = [self.raw_level(n, n['wave'], mapping) * (max(n['env']) if n['env'] else 255) / 255.0
               for n in notes if n['kind'] == 'pcm' and n['wave'] in mapping]
        p = float(np.percentile(raw, 97)) if raw else 15.0
        self.scale = min(1.0, 15.0 / max(p, 1e-6))
        T = [gun.Track() for _ in range(10)]
        busy = [-1] * 10              # frame until which a track is taken
        last_src = {}                 # source key -> track it used last (keeps lines on one track)
        stats = collections.Counter()
        order = sorted(range(len(notes)), key=lambda i: (notes[i]['f0'], 0 if notes[i]['kind'] != 'pcm' else 1))
        S = loop[0] if loop else None
        def rel(f): return f - t0
        placed = []
        for idx in order:
            n = notes[idx]
            f0, f1 = n['f0'], n['f1']
            if f0 < t0 or f0 >= end: continue
            f1 = min(f1, end)
            if S is not None and f0 < S < f1: f1 = S          # the loop restarts from the loop point
            k = n['wave'] if n['kind'] == 'pcm' else n['kind']
            if k not in info: stats['unmapped'] += 1; continue
            s = info[k]
            curve = self.vol_curve(n, k, info, mapping); v = curve[0][1]
            if s['kind'] == 'psg':
                tr = {'sq1': 0, 'sq2': 1, 'wave': 2}[k]
                if n['midi'] is None: continue
                pn = int(round(n['midi'])) - 36
                while pn < 0: pn += 12
                while pn > 63: pn -= 12
                placed.append((tr, f0, f1, ('psg', v, pn), curve)); busy[tr] = max(busy[tr], f1); stats['psg'] += 1
                continue
            mp = mapping[k]
            if s['kind'] == 'drum':
                pref = self.opts['drum_pref'] + self.opts['mel_pref']
                tr_ = 0; inst = mp['inst']
                dur = max(f1, f0 + 2)
            else:
                pref = self.opts['mel_pref'] + self.opts['drum_pref']
                inst = mp['inst']; b = mp['base']
                m = int(round(n['midi']))
                tr_ = m - b
                while tr_ < self.opts['tr_lo']: tr_ += 12
                while tr_ > self.opts['tr_hi']: tr_ -= 12
                dur = f1
            lt = last_src.get(k)
            cand = ([lt] if lt is not None else []) + [t for t in pref if t != lt]
            tr = next((t for t in cand if busy[t] <= f0), None)
            if tr is None and s['kind'] == 'mel' and (f1 - f0) >= 8:
                tr = next((t for t in (1, 0) if busy[t] <= f0), None)      # a free pulse track takes a sustained line
                if tr is not None:
                    pn = int(round(n['midi'])) - 36
                    while pn < 0: pn += 12
                    while pn > 63: pn -= 12
                    placed.append((tr, f0, f1, ('psg', max(1, min(15, v // 3)), pn), [(0, max(1, v // 3))])); busy[tr] = f1; stats['to_pulse'] += 1
                    continue
            if tr is None:
                # steal: the track whose note is a drum (if this is melodic) or ends soonest
                victims = sorted((t for t in self.opts['ds_tracks']), key=lambda t: busy[t])
                tr = victims[0] if s['kind'] == 'mel' else None
                if tr is None: stats['dropped'] += 1; continue
                stats['stolen'] += 1
            last_src[k] = tr
            placed.append((tr, f0, dur, ('ds', v, inst, tr_), curve)); busy[tr] = dur; stats['ds'] += 1
        # write: per track, notes in time order; key off when the next note starts later than the end
        bytr = collections.defaultdict(list)
        for tr, a, b, ev, cv in placed: bytr[tr].append((a, b, ev, cv))
        for tr, lst in bytr.items():
            lst.sort(key=lambda x: x[0])
            first = True
            for j, (a, b, ev, cv) in enumerate(lst):
                nxt = lst[j + 1][0] if j + 1 < len(lst) else None
                if nxt is not None and nxt < b: b = nxt                   # cut by the next note on this track
                if ev[0] == 'psg': T[tr].psg(rel(a), ev[1], ev[2])
                else: T[tr].note(rel(a), ev[1], ev[2], ev[3])
                for dt, vv in cv[1:]:                                    # envelope -> volume changes
                    if a + dt >= b: break
                    T[tr].vol(rel(a + dt), vv)
                if nxt is None or nxt > b:
                    T[tr].off(rel(b))
        endr = rel(end)
        tails = {}
        used = [i for i in range(10) if T[i].ev]
        for i in range(10):
            if S is not None and T[i].ev: T[i].loop(rel(S))
        for i in range(10):
            tails[i] = 0xFD
        if used:
            tails[min(used)] = 0xFF if (jingle or S is None) else 0xFE
        # the loop point must come before same-frame notes: F3 sorts first among events at that frame
        for i in range(10):
            T[i].ev.sort(key=lambda e: (e[0], 0 if e[1] == b'\xF3' else 1))
        return T, endr, tails, dict(info=info, mapping=mapping, stats=dict(stats))
