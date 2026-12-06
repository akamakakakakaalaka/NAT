"""Faithful arrangement of a GM/GS MIDI for GAX 3, with the instruments built from an SF2 (WDS.sf2).

Every MIDI note is one GAX note. Each SF2 zone the song uses becomes a GAX instrument (8-bit sample,
loop, tuning, SF2 attack/hold/decay/sustain as the volume envelope, the release after the sustain point).
Rows sit on the frames where something happens (note-ons, note-offs, slide steps); each row's length is
set with the speed effect, so timing is exact to the frame (1/59.73 s). Velocity, CC7 and the zone's
level become the set-volume effect; pitch bends become 1xx/2xx slides; releases of decaying sounds
(piano, guitar) become volume slides started at the note-off, then a cut.

usage: faithful.py <mid> <sf2> <host set dir> <out dir> [max voices]
"""
import sys, os, glob, json, math, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, '/home/user/NAT/port/gax_restyle', '/home/user/NAT/port/ghx_gax']
import hostlib, gaxwrite as W, mkins, wdszones, midi_notes

FR = 59.7275
REL_FLOOR = 50          # dB below the note's level where a released / decaying voice counts as silent


def tc2s(tc): return 2 ** (tc / 1200)


class Zone:
    """SF2 zone -> GAX instrument data and the envelope model used for the voice simulation"""
    def __init__(self, z, pcm, drum):
        self.z = z; self.drum = drum
        x = pcm.astype(float) / 32768
        self.looped = z['mode'] in (1, 3) and z['le'] - z['ls'] >= 8
        if self.looped:
            ls, le = z['ls'] - z['start'], z['le'] - z['start']; x = x[:le]; self.loop = (ls, le)
        else: self.loop = None
        pk = float(np.abs(x).max()) or 1.0
        self.x = x / pk * 0.995; self.rate = z['rate']; self.gain = pk * 10 ** (-max(0, z['atten']) / 200)
        self.len_s = len(x) / z['rate']
        self.tune = z['coarse'] + (z['fine'] + z['corr']) / 100
        self.Td = tc2s(z['decay']); self.Tr = tc2s(z['release']); self.Ta = tc2s(z['attack']); self.Th = tc2s(z['hold'])
        self.sus_db = min(96.0, 0.96 * z['sustain'] / 10)
        self.decaying = self.sus_db >= 60
        self.keys = []

    def env_db(self, t):
        """SF2 volume envelope while held (dB), fluidsynth model: decay 96 dB per decay time, to the sustain level"""
        if t < self.Ta: return 20 * math.log10(max(t / self.Ta, 1e-5))
        t -= self.Ta + self.Th
        if t <= 0: return 0.0
        return -min(self.sus_db, 96 * t / self.Td)

    def audible(self, on, off, rate=1.0):
        """time the voice stays above -REL_FLOOR dB, from note-on"""
        one = self.len_s / rate if not self.looped else 1e9
        t_dec = (self.Ta + self.Th + REL_FLOOR / 96 * self.Td) if self.sus_db >= REL_FLOOR else 1e9
        if self.drum: return min(one, t_dec)
        held = off - on
        lvl = self.env_db(held)
        t_rel = held + max(0.0, (REL_FLOOR + lvl) / 96 * self.Tr)
        return min(one, t_dec, t_rel)

    def resample(self, mix):
        """store the sample at the rate where its most played note steps one sample per mixer output sample
        (band-limited here instead of aliasing in the mixer); never upsample"""
        from fractions import Fraction
        from scipy.signal import resample_poly
        kmed = float(np.median(self.keys)); ratio = 2 ** ((kmed - self.z['root'] + self.tune) / 12)
        f = mix / (self.rate * ratio)
        if f >= 0.97: return
        x = self.x
        if self.loop:
            ls, le = self.loop; L = le - ls; L2 = max(8, round(L * f)); f = L2 / L
            ext = np.concatenate([x[:le]] + [x[ls:le]] * (1 + 64 // max(1, L)))
            fr = Fraction(f).limit_denominator(2000); y = resample_poly(ext, fr.numerator, fr.denominator)
            f = fr.numerator / fr.denominator
            ls2 = int(round(ls * f)); le2 = ls2 + max(8, int(round(L * f))); y = y[:le2]; self.loop = (ls2, le2)
        else:
            fr = Fraction(f).limit_denominator(2000); y = resample_poly(x, fr.numerator, fr.denominator); f = fr.numerator / fr.denominator
        pk = float(np.abs(y).max()) or 1.0
        self.x = y / pk * 0.995; self.gain *= pk / 0.995; self.rate = self.rate * f

    def instrument(self):
        z = self.z; gmin, gmax = min(self.keys), max(self.keys)
        if os.environ.get('PRERES', '0') == '1': self.resample(int(os.environ.get('MIXRATE', 15769)))
        self.data = mkins.to8(self.x)
        total = self.tune - z['root'] + 1 + 12 * math.log2(self.rate / 440)
        rel = int(min(max(round(total), 1, 20 - gmin), 96 - gmax)); rel = max(rel, 1)
        pitch = (total - rel) * 32
        # envelope points
        pts = []; sus = 255
        f_dec = (REL_FLOOR if self.decaying else self.sus_db) / 96 * self.Td * FR
        f0 = (self.Ta + self.Th) * FR
        if self.Ta * FR >= 1: pts.append((0, 0))
        n = 14 if self.decaying else max(2, min(8, int(f_dec / 3) + 2))
        for k in range(n):
            f = f0 + f_dec * k / (n - 1)
            db = self.env_db(f / FR)
            pts.append((int(round(f)), int(round(255 * 10 ** (db / 20)))))
        if self.drum and not self.looped and self.sus_db < 1: pts = [(0, 255)]
        elif self.decaying or self.drum: pts[-1] = (pts[-1][0], 0)
        else:                                  # sustain point, then the release down to -REL_FLOOR dB
            sus = len(pts) - 1; lv = pts[-1][1]; fr = REL_FLOOR / 96 * self.Tr * FR; fs = pts[-1][0]
            for k in range(1, 6):
                f = fs + max(k, fr * k / 5); pts.append((int(round(f)), int(round(lv * 10 ** (-REL_FLOOR * k / 5 / 20)))))
            pts[-1] = (pts[-1][0], 0)
        clean = []
        for f, l in pts:                          # strictly increasing frames
            if clean and f <= clean[-1][0]: f = clean[-1][0] + 1
            clean.append((f, max(0, min(255, l))))
        raw = mkins.ins_raw(pitch, self.loop)
        return raw, mkins.env_bytes(clean, sustain=sus), mkins.rows_raw(rel), [self.data], dict(rel=rel, pitch=round(pitch), env=clean, sus=sus)


def load(mid, sf2):
    M = midi_notes.load(mid); S = wdszones.SF(sf2)
    spb = 0.342857                                   # seconds per beat (single tempo, 175 BPM)
    import mido
    for e in mido.MidiFile(mid).tracks[0]:
        if e.type == 'set_tempo': spb = e.tempo / 1e6; break
    sec = lambda t: t / M['tpq'] * spb
    cc7 = {c: [v for (t, k, v) in L if k == 7][-1] if any(k == 7 for (_, k, _) in L) else 100 for c, L in M['ctl'].items()}
    zones = {}; notes = []
    for n in M['notes']:
        c = n['ch']; drum = c == 9
        zs = S.find(M['banks'].get(c, {}).get(0, 0), M['progs'].get(c, 0), n['note'], n['vel'], drum=drum)
        if not zs: continue
        z = zs[0]; key = (drum, z['sample'], z['kr'], z['root'], z['decay'], z['release'], z['sustain'], z['atten'])
        if key not in zones: zones[key] = Zone(z, S.pcm(z), drum)
        Z = zones[key]; Z.keys.append(n['note'])
        on, off = sec(n['t']), sec(n['t'] + n['dur'])
        rate = 2 ** ((n['note'] - z['root'] + Z.tune) / 12)
        gv = (n['vel'] / 127) ** 2 * (cc7.get(c, 100) / 127) ** 2
        notes.append(dict(ch=c, note=n['note'], on=on, off=off, zone=key, gv=gv, end=on + Z.audible(on, off, rate), drum=drum))
    bends = {c: [(sec(t), v / 8192 * 2) for t, v in L] for c, L in M['bends'].items()}
    return M, S, zones, notes, bends


def allocate(notes, K):
    """notes of one MIDI channel -> voice index per note; returns (assignment, stolen seconds)"""
    busy = [(-1.0, -1.0, -1)] * K                  # (audible end, note-off, note index)
    asg = []; lost = 0.0
    for i, n in enumerate(notes):
        free = [v for v in range(K) if busy[v][0] <= n['on'] + 1e-6]
        if free: v = min(free, key=lambda v: busy[v][0])
        else:
            rel = [v for v in range(K) if busy[v][1] <= n['on']]
            v = min(rel or range(K), key=lambda v: busy[v][1])
            lost += busy[v][0] - n['on']
        busy[v] = (n['end'], n['off'] if not n['drum'] else n['on'], i); asg.append(v)
    return asg, lost


def plan_voices(notes, budget):
    by = collections.defaultdict(list)
    for n in notes: by[n['ch']].append(n)
    K = {}
    for c, L in by.items():                         # start from the note-on/off polyphony
        ev = sorted([(n['on'], 1) for n in L] + [((n['off'] if not n['drum'] else n['on'] + 0.03), -1) for n in L])
        cur = mx = 0
        for _, d in ev: cur += d; mx = max(mx, cur)
        K[c] = max(1, mx)
    while sum(K.values()) > budget:                 # too many: trim where it costs least
        c = min((c for c in K if K[c] > 1), key=lambda c: allocate(by[c], K[c] - 1)[1] - allocate(by[c], K[c])[1]); K[c] -= 1
    while sum(K.values()) < budget:                 # spare channels: give them to the worst steals
        gains = {c: allocate(by[c], K[c])[1] - allocate(by[c], K[c] + 1)[1] for c in K}
        c = max(gains, key=gains.get)
        if gains[c] < 0.05: break
        K[c] += 1
    return K, by


def arrange(mid, sf2, host, out, budget=31):
    M, S, zones, notes, bends = load(mid, sf2)
    K, by = plan_voices(notes, budget)
    order = sorted(K); chan0 = {}; nxt = 1                      # channel 0 carries the speed effects
    for c in order: chan0[c] = nxt; nxt += K[c]
    nch = nxt
    # instruments
    bank = hostlib.Bank(); inst = {}; info = {}
    for key, Z in sorted(zones.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        raw, env, rows, blobs, inf = Z.instrument(); inst[key] = bank.instrument(raw, env, rows, blobs); info[key] = inf
    trim = json.loads(os.environ.get('TRIM', '{}'))
    for n in notes: n['g'] = zones[n['zone']].gain * n['gv'] * 10 ** (trim.get(str(n['ch']), 0) / 20)
    gmax = float(os.environ.get('GMAX') or max(n['g'] for n in notes))
    # voice events in frames
    ev = collections.defaultdict(list)        # gax channel -> [(frame, kind, data)]
    for c, L in by.items():
        asg, lost = allocate(L, K[c])
        for n, v in zip(L, asg): n['gch'] = chan0[c] + v
        for i, n in enumerate(L):
            Z = zones[n['zone']]
            nxt_on = min([m['on'] for m in L[i + 1:] if m['gch'] == n['gch']] or [1e9])
            n['next'] = nxt_on
    for n in notes:
        Z = zones[n['zone']]; vol = max(1, int(round(255 * n['g'] / gmax)))
        n['vol'] = vol
        ev[n['gch']].append((n['on'] * FR, 'on', n))
        if n['drum']: continue
        if n['next'] <= n['off'] + 1e-6: continue             # the next note on this voice takes over
        if not Z.decaying: ev[n['gch']].append((n['off'] * FR, 'off', n)); continue
        # decaying sound: volume slide release from the note-off, then a cut
        t_end = min(n['next'], n['off'] + REL_FLOOR / 96 * Z.Tr)
        ev[n['gch']].append((n['off'] * FR, 'rel', n))
        ev[n['gch']].append((t_end * FR, 'cut', n))
    # bends: per MIDI channel, as breakpoints
    bend_ev = {c: [(t * FR, s) for t, s in L] for c, L in bends.items() if any(abs(s) > 1e-3 for _, s in L)}
    # ---------------- row grid
    pts = set()
    for c, L in ev.items():
        for f, k, n in L: pts.add(int(round(f)))
    for c, L in bend_ev.items():
        for f, s in L: pts.add(int(round(f)))
    pts = sorted(pts); grid = []
    for f in pts:
        if not grid or f - grid[-1] >= 2: grid.append(f)
    # slides need short rows: subdivide while a release or bend is active
    active = []
    for c, L in ev.items():
        for f, k, n in L:
            if k == 'rel': active.append((f, (n['next'] if n['next'] < 1e8 else n['off'] + 3) * FR))
    for c, L in bend_ev.items():
        for a, b in zip(L, L[1:]):
            if abs(a[1]) > 1e-3 or abs(b[1]) > 1e-3: active.append((a[0], b[0] + 1))
    def in_slide(f): return any(a - 1 <= f <= b for a, b in active)
    end_f = int(max(n['end'] for n in notes) * FR) + 30
    g2 = []
    allp = grid + [end_f]
    for a, b in zip(allp, allp[1:]):
        g2.append(a); step = 4 if in_slide(a) else 60
        f = a + step
        while b - f >= 2: g2.append(f); f += step
    grid = g2
    row_of = lambda f: max(0, int(np.searchsorted(grid, int(round(f)), 'right') - 1))
    rows = len(grid)
    R = 64
    while (rows + R - 1) // R > 250: R *= 2
    Sg = W.Song(nch, R)
    # speed: row lengths
    lens = [b - a for a, b in zip(grid, grid[1:])] + [30]
    prev = None
    for r, L in enumerate(lens):
        L = min(255, L)
        if L != prev: Sg.put(0, r, None, 0, 15, L); prev = L
    # voice cells
    state = {}                                 # gch -> dict(n, pitch_units offset, vol, rel)
    cells = collections.defaultdict(dict)      # (gch, row) -> cell
    for gch, L in ev.items():
        for f, k, n in sorted(L, key=lambda e: (e[0], {'cut': 0, 'off': 0, 'rel': 1, 'on': 2}[e[1]])):
            r = row_of(f)
            if k == 'on':
                cells[(gch, r)] = [n['note'], inst[n['zone']], 12, n['vol']]
            elif k == 'off':
                if (gch, r) not in cells: cells[(gch, r)] = [1, 0, 0, 0]
            elif k == 'cut':
                if (gch, r) not in cells: cells[(gch, r)] = [1, 0, 0, 0]
    # release volume slides (rows from the note-off row to the cut row)
    for n in notes:
        Z = zones[n['zone']]
        if n['drum'] or not Z.decaying or n['next'] <= n['off'] + 1e-6: continue
        r0 = row_of(n['off'] * FR); r_cut = row_of(min(n['next'], n['off'] + REL_FLOOR / 96 * Z.Tr) * FR)
        lvl_off = Z.env_db(n['off'] - n['on'])
        cur = float(n['vol'])
        for r in range(r0, r_cut):
            if (n['gch'], r) in cells and cells[(n['gch'], r)][0] is not None and cells[(n['gch'], r)][0] != 1: break
            t1 = grid[r + 1] / FR if r + 1 < len(grid) else grid[r] / FR + 0.1
            # wanted amplitude: SF2 release from the level at note-off, over the GAX envelope still decaying
            want_db = lvl_off - 96 * (t1 - n['off']) / Z.Tr - Z.env_db(t1 - n['on'])
            target = n['vol'] * 10 ** (min(0, want_db) / 20)
            ticks = max(1, grid[r + 1] - grid[r]) if r + 1 < len(grid) else 1
            p = int(round((cur - target) / ticks))
            p = max(0, min(255, p))
            if p == 0: continue
            cells.setdefault((n['gch'], r), [None, 0, 0, 0])
            c = cells[(n['gch'], r)]
            if c[2] in (0, None): c[2], c[3] = 11, p; cur = max(0.0, cur - p * ticks)
    # pitch bends: slides on every voice of the channel that is sounding
    for c, L in bend_ev.items():
        def bend_at(f):
            if f <= L[0][0]: return L[0][1] if f >= L[0][0] else 0.0
            i = int(np.searchsorted([x[0] for x in L], f, 'right')) - 1
            return L[i][1]
        for n in by[c]:
            r_on = row_of(n['on'] * FR)
            r_end = row_of(min(n['next'], n['end']) * FR)
            base = bend_at(n['on'] * FR)
            if abs(base) > 0.5:                                  # note starts bent: nearest semitone
                cells[(n['gch'], r_on)][0] = int(n['note'] + round(base)); cur = round(base) * 32.0
            else: cur = 0.0
            for r in range(r_on, r_end + 1):
                if r + 1 >= len(grid): break
                want = bend_at(grid[r + 1] - 0.5) * 32
                ticks = grid[r + 1] - grid[r]
                d = want - cur
                p = int(round(abs(d) / ticks))
                if p == 0: continue
                cell = cells.setdefault((n['gch'], r), [None, 0, 0, 0])
                if cell[0] is not None and cell[0] != 1 and r != r_on: break       # next note
                if cell[2] not in (0, None): continue
                cell[2], cell[3] = (1 if d > 0 else 2), min(255, p); cur += (p if d > 0 else -p) * ticks
    for (gch, r), (note, ins, fx, par) in cells.items():
        if note is None: Sg.put(gch, r, None, 0, fx, par)
        else: Sg.put(gch, r, note, ins, fx or 0, par or 0)
    Sg.length = max(Sg.length, rows + 4)
    host_lib = glob.glob(glob.escape(host) + '/*.gsflib')[0]; host_mini = sorted(glob.glob(glob.escape(host) + '/*.minigsf'))[0]
    return Sg, bank, dict(channels=nch, voices={str(c): K[c] for c in K}, rows=rows, rows_per_pattern=R, instruments=len(bank.instruments),
                         samples=len(bank.samples), sample_bytes=sum(len(b) for b in bank.samples), seconds=grid[-1] / FR, gmax=gmax), host_lib, host_mini


if __name__ == '__main__':
    mid, sf2, host, out = sys.argv[1:5]; budget = int(sys.argv[5]) if len(sys.argv) > 5 else 31
    Sg, bank, info, host_lib, host_mini = arrange(mid, sf2, host, out, budget)
    vol = int(sys.argv[6], 0) if len(sys.argv) > 6 else 0x100
    n = hostlib.write_set(out, host_lib, host_mini, [('passport_faithful', Sg, dict(rate=int(os.environ.get('MIXRATE', 15769)), volume=vol, loop_pattern=0), {'title': 'Passport (faithful, WDS samples)'}, bank)], lib_name='passport_wds.gsflib')
    info['bytes'] = n; print(json.dumps(info))
