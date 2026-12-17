"""Print sample / instrument names from MOD, XM and IT files (text only)."""
import sys, os, struct
def mod(b):
    t = b[:20].split(b'\0')[0].decode('latin1')
    return t, [b[20+i*30:20+i*30+22].split(b'\0')[0].decode('latin1').strip() for i in range(31)]
def xm(b):
    t = b[17:37].decode('latin1').strip(); hs = struct.unpack('<I', b[60:64])[0]
    npat, nins = struct.unpack('<HH', b[70:74]); o = 60 + hs; names = []
    for _ in range(npat):
        ph, = struct.unpack('<I', b[o:o+4]); ps, = struct.unpack('<H', b[o+7:o+9]); o += ph + ps
    for _ in range(nins):
        isz, = struct.unpack('<I', b[o:o+4]); nm = b[o+4:o+26].split(b'\0')[0].decode('latin1').strip()
        ns, = struct.unpack('<H', b[o+27:o+29]); names.append(nm); sh = struct.unpack('<I', b[o+29:o+33])[0] if ns else 0
        p = o + isz; tot = 0; sn = []
        for _ in range(ns):
            ln, = struct.unpack('<I', b[p:p+4]); sn.append(b[p+18:p+40].split(b'\0')[0].decode('latin1').strip()); tot += ln; p += sh
        names += ['  ' + x for x in sn if x]
        o = p + tot
    return t, names
def it(b):
    t = b[4:30].split(b'\0')[0].decode('latin1'); ordn, insn, smpn = struct.unpack('<HHH', b[32:38])
    base = 0xC0 + ordn; names = []
    for i in range(insn):
        off, = struct.unpack('<I', b[base+4*i:base+4*i+4]); names.append(b[off+0x20:off+0x3A].split(b'\0')[0].decode('latin1').strip())
    for i in range(smpn):
        off, = struct.unpack('<I', b[base+4*insn+4*i:base+4*insn+4*i+4]); names.append('  ' + b[off+0x14:off+0x2E].split(b'\0')[0].decode('latin1').strip())
    return t, names
for f in sorted(sys.argv[1:]):
    b = open(f, 'rb').read()
    try:
        if b[:17] == b'Extended Module: ': t, n = xm(b)
        elif b[:4] == b'IMPM': t, n = it(b)
        else: t, n = mod(b)
    except Exception as e: print(os.path.basename(f), 'ERR', e); continue
    n = [x for x in n if x.strip()]
    print('==', os.path.basename(f)[13:], '|', t, '|', ' / '.join(n))
