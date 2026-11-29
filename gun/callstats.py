import struct, collections, sys
def bl_target(b, o):
    h, l = struct.unpack_from('<HH', b, o)
    if h & 0xF800 != 0xF000 or l & 0xF800 != 0xF800: return None
    off = ((h & 0x7FF) << 12) | ((l & 0x7FF) << 1)
    if off & 0x400000: off -= 0x800000
    return o + 4 + off
def stats(b, lo=0, hi=None):
    hi = hi or len(b); calls = collections.defaultdict(list)
    for o in range(lo, hi - 6, 2):
        w = struct.unpack_from('<H', b, o)[0]
        if w & 0xFF00 == 0x2000:                 # movs r0, #imm
            t = bl_target(b, o + 2)
            if t is not None and 0 <= t < len(b): calls[t].append(w & 0xFF)
    return calls
if __name__ == '__main__':
    b = open(sys.argv[1], 'rb').read()[int(sys.argv[2], 0) if len(sys.argv) > 2 else 0:]
    c = stats(b)
    for t, imms in sorted(c.items(), key=lambda kv: -len(set(kv[1])))[:12]:
        print('%08x calls %4d distinct imm %3d range %d-%d' % (0x08000000 + t, len(imms), len(set(imms)), min(imms), max(imms)))
