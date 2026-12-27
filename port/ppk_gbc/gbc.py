"""Decoder for the KCE Osaka GBC sound driver of Power Pro Kun Pocket 1/2 (own reading of the driver code)."""
import glob, struct
TICK = 4096/41                      # play calls per second (TAC 04, TMA D7)
class Rom:
    def __init__(s, path, table=None):
        b = open(path,'rb').read(); s.img = bytes(0x70)+b[0x70:]; s.n = b[4]
        s.b1 = s.img[0x4000:0x8000]
        # ld de,table after 'add hl,hl x3; add hl,de'
        i = s.b1.index(bytes.fromhex('29292919 11'.replace(' ',''))) ; s.table = s.b1[i+5]|s.b1[i+6]<<8
        s.map = s.img[0x100:0x100+s.n]
    def rd(s, bank, a): return s.img[a] if a < 0x4000 else s.img[s.bk(bank)*0x4000 + a-0x4000]
    def bk(s, b): return 3 if b >= 0x2E else b-5 if b > 3 else b
    def song(s, sid):
        o = s.table-0x4000+(sid-0x10)*9; e = s.b1[o:o+9]
        return e[0], [e[1+2*i]|e[2+2*i]<<8 for i in range(4)]
NAME = {0x94:'noise15',0x95:'noise7',0xAE:'panL',0xAF:'panR',0xB0:'panC',0xC1:'L1',0xC2:'L2',0xC3:'MARK',0xC4:'ALT0',0xC5:'ALT',0xC6:'GOMARK',
        0xD0:'tempo',0xD1:'duty',0xD2:'att',0xD3:'pan',0xD4:'transp',0xD5:'detune',0xD6:'dec',0xD7:'nop',0xD8:'nop',0xD9:'rest',0xDA:'henv',0xDB:'sweep',
        0xE0:'attduty',0xE1:'slide',0xE2:'slidespd',0xE3:'restg',0xE4:'GOTO',0xF0:'inst',0xF1:'vib',0xF2:'rnd',0xF3:'E1',0xF4:'E2'}
def events(rom, bank, a, maxn=20000):
    """raw listing: (addr, kind, args)"""
    out = []
    while len(out) < maxn:
        a0 = a; b = rom.rd(bank,a); a += 1
        if b < 0x80:
            g = l = n = None
            if not b & 0x10: g = rom.rd(bank,a); a += 1
            if not b & 0x20: l = rom.rd(bank,a); a += 1
            if not b & 0x40: n = rom.rd(bank,a); a += 1
            out.append((a0,'note',(b&15,g,l,n))); continue
        k = (b>>4)&3 if b >= 0xD0 else 0
        args = tuple(rom.rd(bank,a+i) for i in range(k)); a += k
        nm = NAME.get(b)
        if nm is None:
            if b < 0x84: nm = 'duty%d'%(b&3)
            elif b < 0x94: nm = 'wave%d'%(b-0x84)
            elif 0x96 <= b <= 0xA5: nm = 'att%d'%(b-0x96)
            elif 0xA6 <= b <= 0xAD: nm = 'dec%d'%(b-0xA6)
            else: nm = 'END%02x'%b
        out.append((a0,nm,args))
        if nm.startswith('END') or nm in ('GOTO','GOMARK'): break
    return out
if __name__ == '__main__':
    import sys
    g = int(sys.argv[1]); r = Rom(glob.glob('gbs%d/*.gbs'%g)[0]); print('table %04x'%r.table, 'map', r.map.hex())
    from collections import Counter
    C = Counter()
    for i,sid in enumerate(r.map):
        if sid < 0x10 or sid >= 0x50: print(i, hex(sid)); continue
        bk, p = r.song(sid); L = [events(r,bk,x) for x in p]
        for l in L: C.update(e[1] for e in l)
        print(i, hex(sid), bk, ['%04x'%x for x in p], [len(l) for l in L], [l[-1][1] for l in L])
    print(C)
