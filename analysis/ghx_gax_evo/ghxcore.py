"""GHX Ver.01206t music player in Python: one call to play() = one VBlank of the Z80 driver.

Written from the driver's behaviour (Spider-Man 2: The Sinister Six bank): the sequencer, the row triggers,
the per-frame macro steps of the four channels, vibrato, the wave channel's sliding-window synth and the
noise table. It emits the same sound-register writes, in the same order, as the driver does; checked
against gbs2wav --regs logs of the real driver (verify_core.py).

Memory: a 64 KB image `mem` holding the bank at 0x4000-0x7FFF (and whatever else the GBS loads).
Register writes are (reg_low_byte, value) with reg 0x10-0x3F (0xFF10-0xFF3F).
"""

FREQ = 0x52EF          # 16-bit frequency table, entry i = MIDI 35 + i (pulse) / 23 + i (wave)
NOISE = 0x5381         # NR43 table
VIB = 0x539F           # vibrato table: 16 signed bytes per depth row
SET_TABLE = 0x54AB


def s8(v): return v - 256 if v & 0x80 else v


class Chan:
    def __init__(self):
        self.tr = 0          # transpose (sequence)
        self.pat = 0         # pattern pointer
        self.note = 0        # row note (DE05)
        self.att = 0         # row attenuation 0-3 (DE06)
        self.speed = 0       # step speed (DE12; bit 7 = vibrato on the header byte)
        self.count = 0       # step countdown (DE13)
        self.left = 0        # steps left (DE14)
        self.ptr = 0         # step pointer
        self.env = 0         # instrument NRx2 (DE18)
        self.snote = 0       # step note byte (DE0E)
        self.soff = 0        # last non-zero step note offset (DE0F)
        self.vdelay = self.vdepth = self.vspeed = self.vphase = 0
        self.row = (0, 0, 0)  # row note byte, instrument byte, fx byte (DE15-17)
        self.duty_nib = 0


class GHX:
    def __init__(self, mem, song, set_index=0, set_table=SET_TABLE):
        self.m = mem
        self.w = []
        self.ch = [Chan() for _ in range(4)]
        # wave synth state
        self.wv = dict(step=0, on=0, pos=0, lo=0, hi=0, rate=0, cnt=0, off=0, upl=0, nr1c_att=0)
        hp = self.u16(set_table + 2 * set_index)
        self.rows = self.m[hp + 4]
        self.pattab, self.insttab, self.songtab = self.u16(hp + 6), self.u16(hp + 8), self.u16(hp + 10)
        self.song = song
        self.speed = 6; self.tick = 0; self.rows_left = 0; self.seq_left = 0; self.list = 0; self.seq_ptr = 0
        self.regs = {}
        self.writes_init = []
        for r, v in ((0x26, 0x80), (0x24, 0x77), (0x25, 0xFF), (0x10, 0), (0x12, 0), (0x17, 0), (0x1C, 0), (0x21, 0)):
            self.out(r, v)
        self.read_rows()
        for r, v in self.w: self.regs[r] = v
        self.writes_init, self.w = self.w, []

    # ------------------------------------------------------------------ helpers
    def u16(self, a): return self.m[a] | self.m[a + 1] << 8
    def out(self, r, v): self.w.append((r, v & 0xFF))

    @staticmethod
    def attn(v, att):
        """the driver's attenuation of an NRx2 byte: x1, >>1, >>2, >>4, then the high nibble"""
        return (v >> (0, 1, 2, 4)[att]) & 0xF0

    def inst(self, n):
        return self.u16(self.u16(self.insttab + 2 * n))

    # ------------------------------------------------------------------ sequencer (end of a frame, 4D7E)
    def read_rows(self):
        if self.rows_left == 0:
            self.rows_left = self.rows
            if self.seq_left == 0:
                e = self.songtab + 3 * (2 * self.song + self.list)
                self.list = 1
                self.seq_left = self.m[e]; self.seq_ptr = self.u16(e + 1)      # a list of count n plays n + 1 steps
            else:
                self.seq_left -= 1
            p = self.seq_ptr; b = self.m[p:p + 7]; self.seq_ptr = p + 7
            pats = [b[0], b[2], b[4], b[6]]
            self.ch[0].tr, self.ch[1].tr, self.ch[2].tr = b[1], b[3], b[5]
            for c in range(4): self.ch[c].pat = self.u16(self.pattab + 2 * pats[c])
        for c in range(4):
            ch = self.ch[c]; p = ch.pat
            e = self.m[p]; p += 1; ins = fx = ch.row[1] if False else 0
            ins = ch.row[1]; fx = ch.row[2]
            if e & 0x40: ins = self.m[p]; p += 1
            if e & 0x80: fx = self.m[p]; p += 1
            ch.row = (e, ins, fx); ch.pat = p
            if e & 0x80:
                if fx & 0x0F == 0x08: self.jump = fx >> 4
                elif fx & 0x0F == 0x0F: self.speed = fx >> 4

    # ------------------------------------------------------------------ row triggers (4331-4719)
    def trig_pulse(self, c):
        ch = self.ch[c]; base = 0x10 if c == 0 else 0x15
        e, insb, _ = ch.row
        if e & 0x3F: ch.note = e & 0x3F
        if not e & 0x40: return
        n = insb & 0x3F
        if n == 0:
            if insb & 0xC0:
                ch.att = insb >> 6
                self.out(base + 2, self.attn(self.reg(base + 2), ch.att) | (ch.env & 0x0F))
            self.out(base + 4, self.trg(base + 4))
            return
        ch.att = insb >> 6
        a = self.inst(0) if False else self.u16(self.insttab + 2 * (n - 1))
        d = self.m[a]; ch.speed = self.m[a + 1]; ch.count = 0
        self.out(base + 1, 0x80)
        ch.env = self.m[a + 2]
        self.out(base + 2, self.attn(ch.env, ch.att) | (ch.env & 0x0F))
        a += 3
        if ch.speed & 0x80:
            ch.vdelay = self.m[a]; v = self.m[a + 1]; ch.vspeed = v & 0x0F; ch.vdepth = v & 0xF0; a += 2
        else:
            ch.vdelay = ch.vdepth = ch.vspeed = 0
        ch.vphase = 0
        ch.left = d & 0x3F; ch.ptr = a; ch.duty_nib = 0xFF
        self.out(base + 4, self.trg(base + 4))

    def trig_wave(self):
        ch = self.ch[2]; W = self.wv
        e, insb, _ = ch.row
        if e & 0x3F: ch.note = e & 0x3F
        if not e & 0x40: return
        n = insb & 0x3F
        if n == 0:
            a = (insb >> 1 | insb << 7) & 0xFF if False else ((insb & 0xC0) >> 1)   # rrc of the C0 bits
            if a and a != 0x40: a ^= 0x40
            self.out(0x1C, a)
            return
        a = insb & 0xC0
        if a:
            a >>= 1
            if a != 0x40: a ^= 0x40
        W['nr1c_att'] = a
        p = self.u16(self.insttab + 2 * (n - 1))
        d = self.m[p]; p += 1
        if d & 0xE0:
            raise NotImplementedError('PCM wave instrument')
        ch.speed = self.m[p]; p += 1; ch.count = 0
        if W['nr1c_att']: p += 1; self.out(0x1C, W['nr1c_att'])
        else: self.out(0x1C, self.m[p]); p += 1
        W['nr1c_att'] = 0
        if ch.speed & 0x80:
            ch.vdelay = self.m[p]; v = self.m[p + 1]; ch.vspeed = v & 0x0F; ch.vdepth = v & 0xF0; p += 2
        else:
            ch.vdelay = ch.vdepth = ch.vspeed = 0
        ch.vphase = 0
        W['step'] = self.m[p]; p += 1; W['on'] = 0
        p += 1                                                           # flag byte (DE81/DE82, not used by music)
        W['pos'] = self.u16(p); W['lo'] = self.u16(p + 2); W['hi'] = self.u16(p + 4)
        W['rate'] = W['cnt'] = self.m[p + 6]; W['off'] = self.m[p + 7] | self.m[p + 8] << 8   # DE79 lo, DE78 hi
        p += 9
        ch.left = d & 0x3F; ch.ptr = p; W['upl'] = 0xFF

    def trig_noise(self):
        ch = self.ch[3]
        e, insb, _ = ch.row
        if e & 0x3F: ch.note = e & 0x3F
        if not e & 0x40: return
        n = insb & 0x3F
        if n == 0:
            if insb & 0xC0:
                ch.att = insb >> 6
                self.out(0x21, self.attn(self.reg(0x21), ch.att) | (ch.env & 0x0F))
            self.out(0x23, self.trg(0x23))
            return
        ch.att = insb >> 6
        a = self.u16(self.insttab + 2 * (n - 1))
        d = self.m[a]; ch.speed = self.m[a + 1]; ch.count = 0
        self.out(0x20, 0)
        ch.env = self.m[a + 2]
        self.out(0x21, self.attn(ch.env, ch.att) | (ch.env & 0x0F))
        ch.left = d & 0x3F; ch.ptr = a + 3
        self.out(0x23, self.trg(0x23))

    def trg(self, r):
        """set 7,[NRx4]: the register reads back as 0xBF | length-enable bit"""
        return 0xBF | (self.reg(r) & 0x40)

    # register read-back (NRx2 reads back what was written)
    def reg(self, r):
        for rr, v in reversed(self.w):
            if rr == r: return v
        return self.regs.get(r, 0)

    # ------------------------------------------------------------------ per-frame macro steps
    def steps(self, c, kind):
        ch = self.ch[c]
        if ch.count == 0 and ch.left:
            ch.left -= 1
            p = ch.ptr; ch.snote = self.m[p]; p += 1
            if ch.snote & 0x3F: ch.soff = ch.snote & 0x3F
            for k in range(2):
                cmd = self.m[p]; p += 1
                if cmd & 0x80:
                    if cmd & 0x40:                                            # duty / wave synth toggle
                        if kind == 'pulse':
                            d = ((cmd >> 2) | (cmd << 6)) & 0xFF
                            if d & 0xC0 != 0xC0: self.out(0x11 if c == 0 else 0x16, d & 0xC0)
                            if d & 0x0F: ch.duty_nib = d & 0x0F
                        elif kind == 'wave':
                            # 0xC0 toggles the synth sweep; with a parameter nibble only if bits 0-1 are set
                            if not (cmd >> 2) & 0x0F or cmd & 0x03: self.wv['on'] ^= 0xFF
                    else:                                                     # loop back n steps
                        n = cmd & 0x3F; p -= 3 * n; ch.left += n
                else:
                    if cmd & 0x40:                                            # volume (retrigger)
                        if kind == 'wave':
                            v = cmd & 0x3F
                            if v:
                                a = ((v * 2) << 4 | (v * 2) >> 4) & 0xFF
                                if a != 0x40: a ^= 0x40
                            else: a = 0
                            self.out(0x1C, a)
                        else:
                            r = {0: 0x12, 1: 0x17, 3: 0x21}[c]
                            a = ((cmd << 4) | (cmd >> 4)) & 0xFF
                            self.out(r, self.attn(a, ch.att) | (ch.env & 0x0F))
                            self.out(r + 2, self.trg(r + 2))
                    else:
                        if cmd & 0x3F: ch.speed = cmd & 0x3F
            ch.ptr = p
        if ch.count == 0:
            ch.count = ch.speed & 0x7F
        ch.count = (ch.count - 1) & 0xFF

    def pitch(self, c):
        ch = self.ch[c]
        if ch.snote & 0x40: i = ch.soff
        else: i = (ch.tr + ch.note + ch.soff - 1) & 0xFF
        f = self.u16(FREQ + 2 * i)
        if ch.vdepth:
            if ch.vdelay: ch.vdelay -= 1
            else:
                ch.vphase = (ch.vphase + ch.vspeed) & 0x3F
                f = (f + s8(self.m[VIB + (ch.vdepth | ch.vphase >> 2)])) & 0xFFFF
        return f

    def wave_synth(self):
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
                W['pos'] = pos
                W['upl'] = (W['upl'] - 1) & 0xFF
                W['cnt'] = W['rate']
            W['cnt'] = (W['cnt'] - 1) & 0xFF
        if W['upl'] == 0xFF:
            W['upl'] = 0
            src = (W['pos'] + W['off']) & 0xFFFF
            self.out(0x1A, 0)
            for k in range(16): self.out(0x30 + k, self.m[(src + k) & 0xFFFF])
            self.out(0x1A, 0x80)
            self.out(0x1E, self.trg(0x1E))
            self.out(0x25, 0xFF)
            self.out(0x1B, 0)
        self.out(0x1B, 0)

    # ------------------------------------------------------------------ one VBlank
    def play(self):
        self.w = []
        if self.tick == 0:
            self.rows_left -= 1
            self.trig_pulse(0); self.trig_pulse(1); self.trig_wave(); self.trig_noise()
            self.tick = self.speed
        self.tick -= 1
        for c in (0, 1):
            self.steps(c, 'pulse')
            f = self.pitch(c); b = 0x13 if c == 0 else 0x18
            self.out(b, f & 0xFF); self.out(b + 1, f >> 8)
        self.steps(2, 'wave')
        self.wave_synth()
        f = self.pitch(2); self.out(0x1D, f & 0xFF); self.out(0x1E, f >> 8); self.out(0x1B, 0)
        self.steps(3, 'noise')
        ch = self.ch[3]
        i = ch.soff - 1 if ch.snote & 0x40 else ch.note + ch.soff - 2
        self.out(0x22, self.m[NOISE + ((i & 0xFF) >> 1)])
        if self.tick == 0: self.read_rows()
        for r, v in self.w: self.regs[r] = v
        return self.w

