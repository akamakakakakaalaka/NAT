#!/usr/bin/env python3
"""The 16 Lost Spatula songs, arranged for Natsume's 2001 Game Boy Color driver -> a GBS on Medarot 5's own driver.

usage: build.py palsum.pkl songs.py host.gbs out.gbs   (songs.py, the arrangements themselves, is not in the repository)
"""
import sys, os, importlib.util, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import arr, palette
from gbc_build import GBS, HOST, header

WAVE_IMM, KIT_IMM = 0x4439, 0x4C6A                       # the driver's pointers to its wave table and its drum table
KIT_MASK = 0x4C5E


def periods(w):
    x = np.array([v for b in w for v in (b >> 4, b & 15)], float); x -= x.mean()
    return 2 if np.allclose(x, np.roll(x, 16), atol=1.01) else 1


def load(pals, songs):
    P = palette.Palettes(pals)
    def pal(name):
        p = P(name)
        if p['wave'] and not isinstance(p['wave'], dict): p['wave'] = dict(w=p['wave'], per=periods(p['wave']))
        return p
    sp = importlib.util.spec_from_file_location('songs16', songs); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    SS = m.songs(lambda *a: arr.Song(*a, pal))
    if arr.ERR: sys.exit('\n'.join(arr.ERR))
    return SS


def build(SS, host, out, title='Lost Spatula / Natsume GBC'):
    g = GBS(host, head_room=0x2F70 - 0x400); W, K = [], []
    def wi(w):
        if w not in W: W.append(w)
        return W.index(w)
    def ki(st):
        if st not in K: K.append(st)
        return K.index(st)
    data = [[arr.emit(s, c, wi, ki) if s.ch[c] else None for c in range(4)] for s in SS]
    assert len(W) <= 64 and len(K) <= 128, (len(W), len(K))
    wa = [g.add_low(w) for w in W]; t = g.add_low(b''.join(struct.pack('<H', a) for a in wa)); assert g.img[WAVE_IMM - 1] == 0x21 and g.r16(WAVE_IMM) == HOST['waves']; g.w16(WAVE_IMM, t)
    ka = [g.add_low(palette.kit_script(st)) for st in K]; t = g.add_low(b''.join(struct.pack('<H', a) for a in ka)); assert g.img[KIT_IMM - 1] == 1 and g.r16(KIT_IMM) == HOST['kit']; g.w16(KIT_IMM, t)
    if len(K) > 64: assert g.img[KIT_MASK - 1] == 0xE6 and g.img[KIT_MASK] == 0x3F; g.img[KIT_MASK] = 0x7F
    sizes = []
    for i, (s, D) in enumerate(zip(SS, data)):
        n = sum(len(d[0]) + 3 for d in D if d); sizes.append(n)
        if not g.banks or g.bank_room() < n: g.new_bank()
        bank = len(g.img) // 0x4000 + len(g.banks) - 1; ptr = []; chs = []
        for c, d in enumerate(D):
            if not d: continue
            a = 0x4000 + len(g.banks[-1]); g.add_bank(d[0] + b'\xF4' + struct.pack('<H', a + d[1])); ptr.append(a); chs.append(c)
        g.set_song(i + 1, g.add_low(header(chs, 0xA0, bank, ptr)))
    g.write(out, len(SS), title, 'M. Linzner, Natsume style', '2001 THQ / Natsume driver')
    return dict(waves=len(W), kits=len(K), sizes=sizes, banks=len(g.banks), low=g.load - g.low)


if __name__ == '__main__':
    pals, songs, host, out = sys.argv[1:5]; SS = load(pals, songs); r = build(SS, host, out)
    print('waves %(waves)d, drum sounds %(kits)d, new banks %(banks)d, bank 0 bytes left %(low)d' % r)
    for s, n in zip(SS, r['sizes']): print('%2d %-12s %3d bars %5.1f s loop at %4.1f s %5d bytes | %s' % (s.k, s.title, s.nb, s.end() / 59.7275, s.loopf() / 59.7275, n, ', '.join('%s %d' % (x['model'], x['n']) for x in s.sec)))
