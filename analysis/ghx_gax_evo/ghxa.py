"""GHX-A: the GHX PSG part as it might have evolved inside GAX, one revision per GAX version, 2001-2006.

Revision 1.0 is the Ver.01206t player (ghxcore, verified against the real driver) ported to the GBA's
PSG. Each later revision keeps the data format of the ones before it (a 1.0 song plays unchanged on 2.4)
and adds what the 1999-2001 GHX builds were already moving towards:

  rev  GAX version            year     added
  1.0  1.99                   2001     ARM port of Ver.01206t; GBA wave RAM addressed through the bank select
  1.1  2.01-2.02              2001-02  stereo: instrument pan + pan step command (the duty command's spare
                                       nibble, read by no GBC build); the engine owns NR51
  1.2  2.11                   2002     7-bit noise (metallic hats/snares) per noise instrument
  1.3  2.2-2.3                2002-03  GBA wave RAM: the synth writes the idle bank and flips (click-free,
                                       no retrigger); attenuation reaches the GBA's 75 % wave volume;
                                       per-song PSG master (NR50) and PSG/DMA ratio
  2.0  3.0-3.01               2003     square 1 hardware sweep per instrument (kicks, toms, zaps);
                                       pitch slide per instrument (portamento in register units/frame)
  2.1  3.03                   2003-04  64-sample waves (both wave banks): wave instruments taken from the
                                       game's own looped GAX samples
  2.2  3.05                   2004     engine echo: a channel's output repeated on an idle channel,
                                       delayed and attenuated
  2.3  3.05A                  2004-05  wave volume macro gains the 75 % level (volume 4)
  2.4  3.05B                  2006     stereo echo (the echo answers from the other side)

Extensions live next to the GHX data (an instrument extension record per instrument and a song record):
  ext['inst'][n] = dict(pan=0|1|2 (centre, right, left), lfsr7=bool, sweep=NR10 byte, slide=int,
                        wave64=32 bytes)
  ext['song']    = dict(nr50=0x77, ratio=2, echo=(src, dst, delay_frames, att 0-3))
Output: GBA sound-register writes [(offset from 0x04000000, value)] per frame (gba.stream turns them
into a gsf2wav --inject file).
"""
import ghxcore, gba

REVS = ['1.0', '1.1', '1.2', '1.3', '2.0', '2.1', '2.2', '2.3', '2.4']
GAX = {'1.0': 'GAX 1.99', '1.1': 'GAX 2.01-2.02', '1.2': 'GAX 2.11', '1.3': 'GAX 2.2-2.3', '2.0': 'GAX 3.0-3.01',
       '2.1': 'GAX 3.03', '2.2': 'GAX 3.05', '2.3': 'GAX 3.05A', '2.4': 'GAX 3.05B'}
YEAR = {'1.0': 2001, '1.1': 2001, '1.2': 2002, '1.3': 2002, '2.0': 2003, '2.1': 2003, '2.2': 2004, '2.3': 2005, '2.4': 2006}
G = 0x100                       # marks a write already addressed to the GBA (offset | G)
NR51_BITS = [(0x01, 0x10), (0x02, 0x20), (0x04, 0x40), (0x08, 0x80)]


class GHXA(ghxcore.GHX):
    def __init__(self, mem, song, rev='1.0', ext=None, mute=()):
        self.rev = REVS.index(rev); self.ext = ext or {}
        self.ie = self.ext.get('inst', {}); self.se = self.ext.get('song', {})
        self.mute = set(mute)
        self.pan = [0, 0, 0, 0]; self.nr51 = None
        self.slide = [0, 0, 0, 0]; self.slide_acc = [0, 0, 0, 0]
        self.sweep_on = False; self.wbank = 0; self.w64 = False; self.wtrig = False
        self.cur_inst = [0, 0, 0, 0]
        self.hist = []                      # per-frame channel state, for the echo
        super().__init__(mem, song)
        # the port's init: NR50 per song (GHX keeps a master byte since v00218), PSG/DMA ratio
        extra = [(0x80 | G, self.se.get('nr50', 0x77)), (0x82 | G, (self.se.get('ratio', 2) if self.rev >= 3 else 2) | (4 if self.se.get('dma_half') else 0))]
        if self.rev >= 1: extra.append((0x81 | G, self.nr51_val()))
        self.writes_init = gba.port(self.writes_init) + [(a & 0xFF, v) for a, v in extra]

    # ------------------------------------------------------------------ helpers
    def ext_of(self, c):
        n = self.cur_inst[c]
        return self.ie.get(n, {}) if n else {}

    def nr51_val(self):
        v = 0
        for c in range(4):
            r, l = NR51_BITS[c]
            if c in self.mute: continue
            v |= {0: r | l, 1: r, 2: l}[self.pan[c]]
        return v

    def set_pan(self, c, p):
        if self.rev < 1: return
        self.pan[c] = p

    # ------------------------------------------------------------------ triggers: record the instrument, apply extensions
    def _row_inst(self, c):
        e, insb, _ = self.ch[c].row
        return (insb & 0x3F) if e & 0x40 else None

    def trig_pulse(self, c):
        n = self._row_inst(c)
        if n: self.cur_inst[c] = n; self.slide_acc[c] = 0
        if n and c == 0 and self.rev >= 4:                                     # 2.0: hardware sweep
            sw = self.ie.get(n, {}).get('sweep', 0)
            if sw or self.sweep_on:
                self.out(0x10, sw if sw else 0x08); self.sweep_on = bool(sw)
        if n: self.set_pan(c, self.ie.get(n, {}).get('pan', 0))
        super().trig_pulse(c)

    def trig_noise(self):
        n = self._row_inst(3)
        if n: self.cur_inst[3] = n; self.set_pan(3, self.ie.get(n, {}).get('pan', 0))
        super().trig_noise()

    def trig_wave(self):
        n = self._row_inst(2)
        if n:
            self.cur_inst[2] = n; self.slide_acc[2] = 0; self.set_pan(2, self.ie.get(n, {}).get('pan', 0))
            self.w64 = self.rev >= 5 and bool(self.ie.get(n, {}).get('wave64'))
            self.wtrig = True
        if n == 0 and self.rev >= 3:           # attenuation-only row on wave
            insb = self.ch[2].row[1]
            self.out(0x1C, (0x20, 0x80, 0x40, 0x60)[insb >> 6] if insb & 0xC0 else 0)
            return
        super().trig_wave()
        if n and self.rev >= 3 and self.ch[2].row[1] & 0xC0:                   # 1.3: x1, 75 %, 50 %, 25 %
            self.out(0x1C, (0x20, 0x80, 0x40, 0x60)[self.ch[2].row[1] >> 6])

    # ------------------------------------------------------------------ steps: pan command, five-level wave volume
    def steps(self, c, kind):
        ch = self.ch[c]
        if self.rev >= 1 and ch.count == 0 and ch.left:
            p = ch.ptr
            for k in (1, 2):
                cmd = self.m[p + k]
                if cmd & 0xC0 == 0xC0 and kind != 'wave':
                    pc = (cmd >> 2) & 3
                    if pc: self.set_pan(c, {1: 1, 2: 2, 3: 0}[pc])
        if self.rev >= 7 and kind == 'wave' and ch.count == 0 and ch.left:
            p = ch.ptr; seen = []
            for k in (1, 2):
                cmd = self.m[p + k]
                if cmd & 0xC0 == 0x40: seen.append(cmd & 0x3F)
            n0 = len(self.w)
            super().steps(c, kind)
            if seen:                                                          # 2.3: 0, 25, 50, 75, 100 %
                v = seen[-1]
                code = {0: 0, 1: 0x60, 2: 0x40, 3: 0x20, 4: 0x80}.get(min(v, 4), 0x20)   # 1.0 codes kept; 4 = 75 %
                self.w = [w for i, w in enumerate(self.w) if i < n0 or w[0] != 0x1C] + [(0x1C, code)]
            return
        super().steps(c, kind)

    def pitch(self, c):
        f = super().pitch(c)
        if self.rev >= 4 and c in (0, 1, 2) and self.cur_inst[c]:
            sl = self.ie.get(self.cur_inst[c], {}).get('slide', 0)
            if sl:
                self.slide_acc[c] += sl
                f = max(0, min(2047, (f & 0x7FF) + self.slide_acc[c])) | (f & 0xF800)
        if c == 2 and self.w64:                                                # 64 samples: an octave down; the note is
            pass                                                              # placed an octave up by the arranger
        return f

    # ------------------------------------------------------------------ wave RAM
    def wave_synth(self):
        if self.rev < 3:
            return super().wave_synth()
        W = self.wv
        if W['on']:
            if W['cnt'] == 0:
                c = W['step']; pos = W['pos']
                if c & 0x80:
                    pos = (pos + c - 256) & 0xFFFF
                    if pos == W['lo']: W['step'] = (-c) & 0xFF
                else:
                    pos = (pos + c) & 0xFFFF
                    if pos == W['hi']: W['step'] = (-c) & 0xFF
                W['pos'] = pos; W['upl'] = (W['upl'] - 1) & 0xFF; W['cnt'] = W['rate']
            W['cnt'] = (W['cnt'] - 1) & 0xFF
        if W['upl'] == 0xFF:
            W['upl'] = 0
            if self.w64:
                data = bytes(self.ie[self.cur_inst[2]]['wave64'])
                self.out(0x70 | G, 0x40)                                       # CPU sees bank 0
                for k in range(16): self.out((0x90 + k) | G, data[k])
                self.out(0x70 | G, 0x00)                                       # CPU sees bank 1
                for k in range(16): self.out((0x90 + k) | G, data[16 + k])
                self.out(0x70 | G, 0xA0)                                       # play both banks from bank 0
                self.wbank = 0
                self.out(0x1E, self.trg(0x1E)); self.wtrig = False
            else:
                src = (W['pos'] + W['off']) & 0xFFFF
                b = self.wbank
                if self.wtrig:                                                 # new note: write, select, trigger
                    self.out(0x70 | G, 0x40)
                    for k in range(16): self.out((0x90 + k) | G, self.m[(src + k) & 0xFFFF])
                    self.out(0x70 | G, 0x80); self.wbank = 0
                    self.out(0x1E, self.trg(0x1E)); self.wtrig = False
                else:                                                          # synth move: idle bank, then flip
                    self.out(0x70 | G, 0x80 | (b << 6))
                    for k in range(16): self.out((0x90 + k) | G, self.m[(src + k) & 0xFFFF])
                    self.wbank = 1 - b; self.out(0x70 | G, 0x80 | (self.wbank << 6))
            self.out(0x1B, 0)
        self.out(0x1B, 0)

    # ------------------------------------------------------------------ one frame
    def play(self):
        w = super().play()
        out = []
        for r, v in w:
            if self.rev >= 1 and r == 0x25: continue                          # 1.1: NR51 belongs to the engine
            if r == 0x22 and self.rev >= 2 and self.ext_of(3).get('lfsr7'): v |= 0x08
            if r < G and self.mute:
                ch = 0 if 0x10 <= r <= 0x14 else 1 if 0x16 <= r <= 0x19 else 2 if 0x1A <= r <= 0x1E or 0x30 <= r <= 0x3F else 3 if 0x20 <= r <= 0x23 else None
                if ch in self.mute: continue
            out.append((r, v))
        res = []
        for r, v in out:
            if r & G: res.append((r & 0xFF, v))
            else: res += gba.port([(r, v)])
        if self.rev >= 1:
            v = self.nr51_val()
            if v != self.nr51: res.append((0x81, v)); self.nr51 = v
        res = self.echo(res)
        return res

    # ------------------------------------------------------------------ 2.2 / 2.4: engine echo
    SQ = [{0x62: 0x68, 0x63: 0x69, 0x64: 0x6C, 0x65: 0x6D}, {0x68: 0x62, 0x69: 0x63, 0x6C: 0x64, 0x6D: 0x65}]

    def echo(self, res):
        """square src's writes, delay frames later, on square dst while dst has no note of its own"""
        if self.rev < 6 or 'echo' not in self.se: return res
        src, dst, d, att = self.se['echo']
        M = self.SQ[src]; env = 0x63 if dst == 0 else 0x69
        self.hist.append([(a, v) for a, v in res if a in M])
        # dst's own note: sounding until its envelope has run down (or a rest)
        own = [(a, v) for a, v in res if a in self.SQ[dst]]
        st = getattr(self, 'own', None)
        for a, v in own:
            if a == env: st = [v >> 4, v & 7, v & 8, 0]
            if a == (0x65 if dst == 0 else 0x6D) and v & 0x80 and st: st[3] = 0
        if st:
            st[3] += 1
            v0, p, up, t = st
            self.own = st
            busy = v0 > 0 and (up or p == 0 or v0 - int(t / 59.73 * 64 / p) > 0)
        else:
            busy = False
        if busy or len(self.hist) <= d: return res
        for a, v in self.hist[-1 - d]:
            aa = M[a]
            if aa == env: v = ((v >> (0, 1, 2, 4)[att]) & 0xF0) | (v & 0x0F)
            res.append((aa, v))
        if self.rev >= 8:                                                       # 2.4: the echo answers from the other side
            want = {0: 2, 1: 2, 2: 1}[self.pan[src]]
            if self.pan[dst] != want:
                self.pan[dst] = want; v = self.nr51_val(); res.append((0x81, v)); self.nr51 = v
        return res
