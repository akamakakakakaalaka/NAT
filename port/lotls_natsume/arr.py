#!/usr/bin/env python3
"""Arranging tools for the 2001 Natsume GBC driver: bars written as text -> four channels -> driver bytecode.

A song is a list of sections; each section is modelled on one Natsume game and takes its instruments, echo time, bass wave
and drum sounds from that game's palette (palette.py). Time is counted in steps (12 or 16 to a bar).

Melody bars, separated by '|':   a4 = one step, a4-- = three steps, . = rest, bb4 / f#5, (c5 d5) = two notes in one step,
                                 ' after a note = softer, % = the bar before.  Every bar must add up.
harm    'auto' second voice under the lead in the same rhythm (the house texture), 'oct' an octave below, 'uni' slightly detuned unison,
        'arp:PATTERNS:lo' chord tones counted up from lo, 'echo:n' the lead again n steps later, or bars written out
bass    patterns, one character per step: r root, R root + octave, 5 3 6 7 2 4 chord degree above, f fifth below, b flat seventh below,
        a half step below / A half step above the next root, - hold, . rest;  or '=' + bars written out
drums   K S h H O T, . = nothing
"""
import re, struct
import numpy as np

PC = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
QUAL = {'': (0, 4, 7), 'm': (0, 3, 7), '7': (0, 4, 7, 10), 'M7': (0, 4, 7, 11), 'm7': (0, 3, 7, 10), '6': (0, 4, 7, 9), 'm6': (0, 3, 7, 9), 'dim': (0, 3, 6),
        'dim7': (0, 3, 6, 9), 'm7b5': (0, 3, 6, 10), '+': (0, 4, 8), 'sus4': (0, 5, 7), '7sus4': (0, 5, 7, 10), '5': (0, 7), '9': (0, 4, 7, 10, 2), 'mM7': (0, 3, 7, 11)}
MODES = {'': (0, 2, 4, 5, 7, 9, 11), 'm': (0, 2, 3, 5, 7, 8, 10), 'dor': (0, 2, 3, 5, 7, 9, 10), 'mix': (0, 2, 4, 5, 7, 9, 10), 'blues': (0, 2, 3, 4, 5, 6, 7, 9, 10), 'phr': (0, 1, 3, 5, 7, 8, 10)}


def pcof(n): return (PC[n[0].upper()] + (n[1:] == '#') - (n[1:] == 'b')) % 12
def midi(t): return 12 * (int(t[-1]) + 1) + PC[t[0].upper()] + (t[1:-1] == '#') - (t[1:-1] == 'b')


class Chord:
    def __init__(self, t):
        m = re.match(r'([A-G][#b]?)([^/]*)(?:/([A-G][#b]?))?$', t); assert m and m[2] in QUAL, t
        self.t, self.root, self.iv = t, pcof(m[1]), QUAL[m[2]]; self.bass = pcof(m[3]) if m[3] else self.root
        self.pcs = [(self.root + i) % 12 for i in self.iv]
    def deg(self, d):
        c = list(self.iv); pick = lambda o, x: next((i for i in o if i in c), x)
        return {'3': pick((3, 4, 5), 4), '5': pick((7, 6, 8), 7), '7': pick((10, 11, 9), 10), '6': 9, '2': 2, '4': 5}[d]


ERR = []                 # bars that do not add up (all of them are listed before the build stops)
TOK = re.compile(r"\s*(?:([a-g](?:#|b)?\d)|(\.)|(\()|(\)))(')?(-*)")


def bars(text, steps):
    """'|'-separated bars -> per bar [(start, length, midi, softer)]"""
    out = []
    for b in text.split('|'):
        b = b.strip()
        if b == '%': out.append(list(out[-1])); continue
        i = 0; t = 0; o = []; half = 1
        while i < len(b):
            m = TOK.match(b, i); assert m, 'cannot read %r in %r' % (b[i:], b); i = m.end()
            if m[3]: half = .5; continue
            if m[4]: half = 1; continue
            n = half * (1 + len(m[6]))
            if m[1]: o.append((t, n, midi(m[1]), bool(m[5])))
            t += n
        if abs(t - steps) > 1e-6: ERR.append('%g steps, not %d: %r' % (t, steps, b)); o = [x for x in o if x[0] < steps]
        out.append(o)
    return out


class Song:
    def __init__(self, k, title, bar, fps, key, pal):
        """bar: steps per bar; fps: frames per step; key: 'A blues', 'C' ... for second voices"""
        self.k, self.title, self.bar, self.fps, self.pal = k, title, bar, fps, pal
        n, _, m = key.partition(' '); self.scale = {(pcof(n) + i) % 12 for i in MODES[m]}
        self.sec, self.nb, self.loop = [], 0, 0; self.ch = [[], [], [], []]      # notes: [step0, step1, pitch or drum letter, level offset, section]
        self.chords = []; self.log = []

    def chord(self, t):
        b = min(self.nb - 1, int(t // self.bar + 1e-9)); q = t - b * self.bar
        return [c for s, c in self.chords[b] if s <= q + 1e-6][-1]
    def next_bass(self, t):
        c = self.chord(t)
        for i in range(1, 2 * self.bar):
            u = t + i
            if u >= self.nb * self.bar: u = self.loop * self.bar + u - self.nb * self.bar
            d = self.chord(min(u, self.nb * self.bar - .5))
            if d.bass != c.bass: return d.bass
        return c.bass

    # ------------------------------------------------------------ second voices
    def second(self, ns, want, lo):
        """a voice under the melody: chord or scale tones, mostly a fourth or third below, moving with it"""
        K = (3, 4, 5, 7, 8, 9, 12) if want != 'wide' else (7, 8, 9, 5, 12, 4, 3, 16); pref = {3: .15, 4: .15, 5: 0, 7: .7, 8: .6, 9: .8, 12: 1.4} if want != 'wide' else {9: 0, 8: 0, 7: .3, 5: .5, 12: .5, 4: .9, 3: .9, 16: .3}
        if want == 'fifth': K, pref = (7, 5, 8, 12), {7: 0, 5: .3, 8: .5, 12: .6}
        if want == 'third': pref = {3: 0, 4: 0, 5: .35, 7: .9, 8: .7, 9: .8, 12: 1.4}
        T = []
        for n in ns:
            ch = self.chord(n[0]); L = n[1] - n[0]; w = 1.6 if L >= 3 or n[0] % 4 == 0 else .7; row = {}
            for d in K:
                p = n[2] - d
                if p < lo: continue
                pc = p % 12; row[p] = pref[d] + (0 if pc in ch.pcs else w * .9 if pc in self.scale else w * 3 + 1) + (1.2 if (n[2] % 12 in ch.pcs) and d in (1, 2, 6) else 0)
            if not row: row = {n[2]: 0}
            T.append(row)
        D = [{p: (c, None) for p, c in T[0].items()}] if T else []
        for i in range(1, len(T)):
            r = {}; mv = ns[i][2] - ns[i - 1][2]
            for p, c in T[i].items():
                r[p] = min((D[i - 1][q][0] + c + (.25 if mv and p == q else 0) + (.2 if (p - q) * mv < 0 else 0) + max(0, abs(p - q) - abs(mv) - 3) * .12, q) for q in D[i - 1])
            D.append(r)
        o = []
        if D:
            p = min(D[-1], key=lambda x: D[-1][x][0])
            for i in range(len(D) - 1, -1, -1): o.append(p); p = D[i][p][1]
        return [[n[0], n[1], p, n[3], n[4]] for n, p in zip(ns, o[::-1])]
    def tones(self, t, lo):
        pcs = set(self.chord(t).pcs); return [p for p in range(lo, 108) if p % 12 in pcs]

    # ------------------------------------------------------------ sections
    def add(self, model, chords, lead=None, harm='auto', bass=None, drums=None, fill=None, loop=False, lv=0, hv=0, wl=3, up=0, hup=0, d1=None, d2=None, gate=None, blo=None, swap=False, echo=None,
            lo=47, arpl=1, want='', tail=True, wave=None, reg=True, note=''):
        """append a section; fill = drum pattern(s) for its last bar; lv / hv = level offsets of lead and second voice; blo = lowest bass note; reg = move the lead to the octave its model game uses"""
        S = self.bar; p = self.pal(model); w = self.pal(wave)['wave'] if wave else p['wave'] or self.pal('Medarot 5')['wave']; b0 = self.nb; i = len(self.sec); cs = []; last = None
        for c in chords.split('|'):
            c = c.split()
            if c == ['%']: cs.append(cs[-1]); continue
            cell = []
            for j, x in enumerate(c):
                if x != '.': last = Chord(x)
                cell.append((j * S / len(c), last))
            cs.append(cell)
        n = len(cs); self.chords += cs; self.nb += n
        if loop: self.loop = b0
        self.sec.append(dict(model=model, p=p, b0=b0, n=n, wave=w, wl=wl, d1=d1, d2=d2, echo=p['echo'] if echo is None else echo, gate=gate if gate is not None else p['bg'], swap=swap, tail=tail, lv=lv, hv=hv, note=note))
        def melody(text, up=0):
            B = bars(text, S); assert n % len(B) == 0 or len(B) == n, '%s sec %d: %d bars for %d chord bars' % (self.title, i, len(B), n)
            return [[(b0 + k) * S + a, (b0 + k) * S + a + l, q + up, -3 if s else 0, i] for k in range(n) for a, l, q, s in B[k % len(B)]]
        L = melody(lead, up) if lead else []; H = []; o = 0
        if L and reg:                                                  # the octave that is nearest to the model game's usual lead
            m = float(np.median(np.repeat([x[2] for x in L], [max(1, round(2 * (x[1] - x[0]))) for x in L]))); o = min((0, -12), key=lambda d: abs(m + d - p['lead']))
            for x in L: x[2] += o
        if harm in ('auto', 'third', 'fifth', 'wide'): H = self.second(L, harm if harm != 'auto' else want, lo)
        elif harm == 'oct': H = [[a, b, q - 12, l, s] for a, b, q, l, s in L]
        elif harm == 'uni': H = [list(x) for x in L]; self.sec[-1]['fine'] = 1
        elif harm and harm.startswith('echo:'):
            e = float(harm[5:]); H = [[a + e, b + e, q, l, s] for a, b, q, l, s in L if a + e < (b0 + n) * S]
            for x in H: x[1] = min(x[1], (b0 + n) * S)
        elif harm and harm.startswith('arp:'):
            _, pt, alo = harm.split(':'); pt = [x.replace(' ', '') for x in pt.split('|')]
            for k in range(n):
                q = pt[k % len(pt)]; w_ = S / len(q)
                for j, c in enumerate(q):
                    t = (b0 + k) * S + j * w_
                    if c == '-' and H: H[-1][1] = t + w_
                    if c in '-.': continue
                    H.append([t, t + w_ * arpl, self.tones(t, int(alo))[int(c, 16)], 0, i])
        elif harm:
            H = melody(harm, hup)
            if o and np.median([x[2] for x in H]) + o >= 55:
                for x in H: x[2] += o
        self.ch[1] += L; self.ch[0] += H
        if bass and bass.startswith('='): self.ch[2] += melody(bass[1:])
        elif bass:
            P = [x.replace(' ', '') for x in bass.split('|')]; lo_ = blo if blo is not None else p['blo']
            for k in range(n):
                q = P[k % len(P)]; w_ = S / len(q)
                for j, c in enumerate(q):
                    t = (b0 + k) * S + j * w_
                    if c == '-': 
                        if self.ch[2]: self.ch[2][-1][1] = t + w_
                        continue
                    if c == '.': continue
                    h = self.chord(t); r = lo_ + (h.bass - lo_) % 12
                    if c in 'aA':
                        x = lo_ + (self.next_bass(t) - lo_) % 12; v = x + (-1 if c == 'a' else 1); v += -12 if v - r > 7 else 12 if v < lo_ else 0
                    elif c == 'r': v = r
                    elif c == 'R': v = r + 12
                    elif c == 'f': v = r + h.deg('5') - 12 if r + h.deg('5') - 12 >= lo_ - 3 else r + h.deg('5')
                    elif c == 'b': v = r - 2 if r - 2 >= lo_ - 2 else r + 10
                    elif h.bass != h.root and c in '357': v = r + ((h.root + h.deg(c) - r) % 12 or 12)
                    else: v = r + h.deg(c)
                    self.ch[2].append([t, t + w_, v, 0, i])
        if drums:
            P = [x.replace(' ', '') for x in drums.split('|')]; F = [x.replace(' ', '') for x in fill.split('|')] if fill else []
            for k in range(n):
                q = F[k - (n - len(F))] if k >= n - len(F) else P[k % len(P)]; assert len(q) in (S, S // 2, 2 * S), '%s sec %d: drum bar %r has %d steps' % (self.title, i, q, len(q)); w_ = S / len(q)
                for j, c in enumerate(q):
                    if c in '.-': continue
                    t = (b0 + k) * S + j * w_; self.ch[3].append([t, t + w_, c, 0, i])
        return self

    # ------------------------------------------------------------ frames and bytecode
    def F(self, t): return int(round(t * self.fps))
    def frames(self, c):
        """[f0, f1, key or kit, level offset, section] with gates and tails applied"""
        o = []; N = sorted((x for x in self.ch[c]), key=lambda x: x[0]); end = self.nb * self.bar
        for x, y in zip(N, N[1:] + [[end]]):
            s = self.sec[x[4]]; a, b = self.F(x[0]), self.F(min(x[1], y[0]) if y[0] > x[0] else x[1]); L = (b - a) / self.fps; room = self.F(y[0]) - b
            if b <= a: continue
            if c < 2 and s['tail'] and room < 1:                        # the house habit: a note stops early and the echo speaks in the gap
                if L >= 2.6: b -= int(self.fps)
                elif L >= 1.9: b -= int(self.fps * .8) if s['echo'] else 2
                elif not s['echo'] and L >= .9: b -= 1
            if c == 2:
                g = s['gate']; b = a + max(3, int((b - a) * (g if room < 1 else 1)))
            if c == 3: b = self.F(y[0])
            o.append([a, b, x[2], x[3], x[4]])
        return o
    def end(self): return self.F(self.nb * self.bar)
    def loopf(self): return self.F(self.loop * self.bar)


class Track:
    def __init__(self): self.b = bytearray(); self.st = {}
    def set(self, k, *blob):
        if self.st.get(k) != blob: self.b += bytes(blob); self.st[k] = blob
    def len(self, op, f):
        while f > 0:
            c = min(f, 0xF00)
            if c > 256: self.b += bytes([0xFA, (c - 1) >> 8])
            self.b += bytes([op, (c - 1) & 255]); f -= c; op = 0x80


def emit(song, c, waves, kits):
    """one channel -> (bytecode, loop offset); waves: bytes -> index, kits: steps -> index"""
    tk = Track(); N = song.frames(c); pos = 0; lp = song.loopf(); end = song.end(); off = None; hist = 0; echo = 0
    def rest(to):
        nonlocal pos, echo
        n = to - pos
        if n <= 0: return
        if c < 2 and echo and pos > 0:
            k = min(n, echo + hist)                                    # after the echo has said everything it would drone on
            if n > k + 2: tk.set('echo', 0xE9, echo); tk.len(0x80, k); tk.set('echo', 0xE9, 0); tk.len(0x80, n - k); pos = to; return
        tk.len(0x80, n); pos = to
    def mark():
        nonlocal off
        rest(lp); off = len(tk.b); tk.st = {}
    prev = -99
    for a, b, k, l, i in N:
        if off is None and a >= lp: mark()
        if off is None and a < lp < b: b = lp
        rest(a); s = song.sec[i]; p = s['p']
        if c < 2:
            lead = (c == 1) != s['swap']; q = p['S2' if lead else 'S1']; du = s['d2'] if lead else s['d1']
            tk.set('duty', 0xE4 + (du if du is not None else q['duty'][0])); tk.set('env', 0xFB, *q['env'])
            v, e = q['vib']; cents = 1731 / (131072 / (440 * 2 ** ((k - 69) / 12)))      # the depth counts period units, so the same depth swings wider the higher the note
            tk.set('vib', 0xF9, v, (e & 0xF0) | (max(1, min(e & 15, round((e & 15) * 7 / cents))) if e & 15 else 0))
            tk.set('lvl', 0xD0 | max(4, min(15, q['level'] + (s['lv'] if lead else s['hv']) + l)))
            echo = min(47, int(round(s['echo'] * song.fps))) if s['echo'] else 0; tk.set('echo', 0xE9, echo); tk.set('fine', 0xF8, 2 if s.get('fine') and not lead else 0)
            hist = b - a if a - prev > 3 else hist + b - a; key = k - 36
        elif c == 2:
            w, per = s['wave']['w'], s['wave']['per']; tk.set('wave', 0xE3, waves(w)); tk.set('env', 0xFB, 0, 0, 0, 0x11); tk.set('lvl', 0xD0 | s['wl']); key = k - (36 if per == 2 else 24)
            while key < 0: key += 12
        else:
            st = p['kit'].get(k) or p['kit'].get({'H': 'h', 'O': 'H', 'T': 'K'}.get(k, k)); assert st, '%s has no drum %s' % (p['name'], k); key = kits(st)
        assert 0 <= key <= 71 or c == 3, (song.title, c, k); tk.len(key, b - a); pos = b; prev = b
    if off is None: mark()
    rest(end)
    return bytes(tk.b), off
