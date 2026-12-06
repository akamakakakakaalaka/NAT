"""Resolve SF2 zones (instrument global zone + preset generators added) for (bank, prog, key, vel)."""
import struct, sys
sys.path.insert(0, '/tmp/claude-0/-home-user-NAT/7606c49b-838b-53d9-9dd6-3d4a2ccbd4cf/scratchpad/srcid')
import sf2
ADD = {5, 6, 7, 8, 9, 10, 11, 13, 15, 16, 17, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 48, 51, 52, 56}
DEF = {8: 13500, 21: -12000, 22: -12000, 23: -12000, 24: -12000, 25: -12000, 26: -12000, 27: -12000, 28: -12000, 29: 0,
       30: -12000, 33: -12000, 34: -12000, 35: -12000, 36: -12000, 37: 0, 38: -12000, 56: 100, 58: -1}
def s16(v): return v - 65536 if v >= 32768 else v
def rng(g, k): v = g.get(k); return (0, 127) if v is None else (v & 0xFF, v >> 8)
class SF:
    def __init__(s, path):
        s.d = d = sf2.read(path)
        s.zones = {}                                         # (bank, prog) -> list of resolved zones
        P = d['phdr']
        for i in range(len(P) - 1):
            name, prog, bank, bi = P[i]; bj = P[i + 1][3]
            pz = [{op: amt for op, amt in d['pgen'][d['pbag'][z][0]:d['pbag'][z + 1][0]]} for z in range(bi, bj)]
            pglob = pz[0] if pz and 41 not in pz[0] else {}
            out = []
            for pg in pz:
                if 41 not in pg: continue
                pgen = dict(pglob); pgen.update(pg)
                ii = pg[41]; ib = d['inst'][ii][1]; ie = d['inst'][ii + 1][1]
                iz = [{op: amt for op, amt in d['igen'][d['ibag'][z][0]:d['ibag'][z + 1][0]]} for z in range(ib, ie)]
                iglob = iz[0] if iz and 53 not in iz[0] else {}
                for ig in iz:
                    if 53 not in ig: continue
                    g = dict(DEF); g.update({k: (v if k in (43, 44, 53, 54, 57, 58) else s16(v)) for k, v in iglob.items()})
                    g.update({k: (v if k in (43, 44, 53, 54, 57, 58) else s16(v)) for k, v in ig.items()})
                    for k, v in pgen.items():
                        if k in ADD: g[k] = g.get(k, 0) + s16(v)
                    kr = rng(ig, 43) if 43 in ig else rng(iglob, 43); pk = rng(pgen, 43)
                    vr = rng(ig, 44) if 44 in ig else rng(iglob, 44); pv = rng(pgen, 44)
                    kr = (max(kr[0], pk[0]), min(kr[1], pk[1])); vr = (max(vr[0], pv[0]), min(vr[1], pv[1]))
                    if kr[0] > kr[1] or vr[0] > vr[1]: continue
                    sh = d['shdr'][g[53]]
                    st = sh['start'] + g.get(0, 0) + 32768 * g.get(4, 0); en = sh['end'] + g.get(1, 0) + 32768 * g.get(12, 0)
                    ls = sh['ls'] + g.get(2, 0) + 32768 * g.get(45, 0); le = sh['le'] + g.get(3, 0) + 32768 * g.get(50, 0)
                    root = g[58] if g[58] >= 0 else sh['root']
                    out.append(dict(preset=name, inst=d['inst'][ii][0], sample=g[53], sname=sh['name'], kr=kr, vr=vr, rate=sh['rate'],
                                    start=st, end=en, ls=ls, le=le, root=root, corr=sh['corr'], coarse=g.get(51, 0), fine=g.get(52, 0),
                                    scale=g[56], mode=g.get(54, 0) & 3, atten=g.get(48, 0), pan=g.get(17, 0), excl=g.get(57, 0),
                                    delay=g[33], attack=g[34], hold=g[35], decay=g[36], sustain=g[37], release=g[38],
                                    k2hold=g.get(39, 0), k2decay=g.get(40, 0), fc=g[8], q=g.get(9, 0)))
            s.zones[(bank, prog)] = out
    def find(s, bank, prog, key, vel=100, drum=False):
        b = 128 if drum else bank
        zs = s.zones.get((b, prog)) or s.zones.get((b, 0) if drum else (0, prog)) or []
        return [z for z in zs if z['kr'][0] <= key <= z['kr'][1] and z['vr'][0] <= vel <= z['vr'][1]]
    def pcm(s, z):
        return s.d['smpl'][z['start']:z['end']]
