"""Make a small, playable copy of a remote SoundFont 2 file with HTTP range requests: the preset data (pdta) is
copied unchanged and only the samples that sound at the keys the reference analysis plays (melodic presets:
36/60/84 at velocity 100; drum kits: 27-87) are fetched. Every other sample points at a short silent stub.
usage: sf2slim.py <url> <out.sf2> [--max-banks N]"""
import sys, struct, urllib.request, urllib.parse, concurrent.futures as cf, time

MEL_KEYS = (36, 60, 84)
DRUM_KEYS = range(27, 88)
VEL = 100


def fetch(url, a, b, tries=5):
    """bytes a..b-1 of url (or of a local file)"""
    if url.startswith('/'):
        with open(url, 'rb') as f: f.seek(a); return f.read(b - a)
    for k in range(tries):
        try:
            rq = urllib.request.Request(url, headers={'Range': f'bytes={a}-{b - 1}', 'User-Agent': 'sf2slim/1.0'})
            with urllib.request.urlopen(rq, timeout=60) as r:
                if r.status != 206: raise IOError(f'no range support ({r.status})')
                # an overall deadline too: the socket timeout restarts with every packet of a server that trickles
                t_end = time.time() + 120 + (b - a) / 50e3; parts = []
                while True:
                    c = r.read(1 << 20)
                    if not c: break
                    parts.append(c)
                    if time.time() > t_end: raise IOError('too slow')
                d = b''.join(parts)
                if len(d) != b - a: raise IOError('short read')
                return d
        except IOError as e:
            if 'no range' in str(e): raise
            time.sleep(2 * (k + 1))
    raise IOError(f'failed {url} {a}-{b}')


def chunks(b, o, end):
    while o + 8 <= end:
        cid = b[o:o + 4]; n = struct.unpack_from('<I', b, o + 4)[0]
        yield cid, o + 8, n
        o += 8 + n + (n & 1)


def read_layout(url):
    h = fetch(url, 0, 12)
    assert h[:4] == b'RIFF' and h[8:12] == b'sfbk', h[:12]
    total = struct.unpack_from('<I', h, 4)[0] + 8
    o = 12; lists = {}
    while o < total:
        hd = fetch(url, o, o + 12)
        n = struct.unpack_from('<I', hd, 4)[0]
        lists[hd[8:12]] = (o + 12, n - 4)
        o += 8 + n + (n & 1)
    return lists


def parse_pdta(p):
    sub = {cid: p[o:o + n] for cid, o, n in chunks(p, 0, len(p))}
    rec = lambda tag, fmt, size: [struct.unpack_from(fmt, sub[tag], i * size) for i in range(len(sub[tag]) // size)]
    return sub, dict(phdr=rec(b'phdr', '<20sHHHIII', 38), pbag=rec(b'pbag', '<HH', 4), pgen=rec(b'pgen', '<HH', 4),
                     inst=rec(b'inst', '<20sH', 22), ibag=rec(b'ibag', '<HH', 4), igen=rec(b'igen', '<HH', 4),
                     shdr=rec(b'shdr', '<20sIIIIIBbHH', 46))


def zones(bags, gens, first, last):
    """[(dict gen->raw u16, ...)] for bag indices first..last-1"""
    out = []
    for z in range(first, last):
        g0, g1 = bags[z][0], bags[z + 1][0]
        out.append({gens[i][0]: gens[i][1] for i in range(g0, g1)})
    return out


def rng(g, gid):
    v = g.get(gid)
    return (0, 127) if v is None else (v & 0xFF, v >> 8)


def needed_samples(P, max_banks=None):
    need = set(); banks_seen = set()
    for i, h in enumerate(P['phdr'][:-1]):
        bank = h[2]
        if bank > 128: continue
        if bank < 128:
            banks_seen.add(bank)
            if max_banks and len(banks_seen) > max_banks and bank not in sorted(banks_seen)[:max_banks]: continue
        keys = DRUM_KEYS if bank == 128 else MEL_KEYS
        for pz in zones(P['pbag'], P['pgen'], h[3], P['phdr'][i + 1][3]):
            if 41 not in pz: continue
            klo, khi = rng(pz, 43); vlo, vhi = rng(pz, 44)
            if not vlo <= VEL <= vhi: continue
            ks = [k for k in keys if klo <= k <= khi]
            if not ks: continue
            ii = pz[41]
            if ii >= len(P['inst']) - 1: continue
            for iz in zones(P['ibag'], P['igen'], P['inst'][ii][1], P['inst'][ii + 1][1]):
                if 53 not in iz: continue
                a, b = rng(iz, 43); va, vb = rng(iz, 44)
                if not va <= VEL <= vb: continue
                if any(a <= k <= b for k in ks):
                    s = iz[53]; need.add(s)
                    if s < len(P['shdr']) - 1 and P['shdr'][s][9] & 0x6: need.add(P['shdr'][s][8])   # stereo partner
    return sorted(s for s in need if s < len(P['shdr']) - 1)


def slim(url, out, max_banks=None):
    L = read_layout(url)
    po, pn = L[b'pdta']; pdta = fetch(url, po, po + pn)
    sub, P = parse_pdta(pdta)
    so, sn = L[b'sdta']
    sd = fetch(url, so, so + min(sn, 4096))
    smpl_off = None
    for cid, o, n in chunks(sd, 0, len(sd)):
        if cid == b'smpl': smpl_off = so + o; break
    need = needed_samples(P, max_banks)
    # byte ranges (sample data + the 46 guard points), merged when close together
    rs = sorted((P['shdr'][s][1], P['shdr'][s][2] + 46) for s in need)
    merged = []
    for a, b in rs:
        if merged and a - merged[-1][1] < 65536: merged[-1][1] = max(merged[-1][1], b)
        else: merged.append([a, b])
    with cf.ThreadPoolExecutor(6) as ex:
        datas = list(ex.map(lambda ab: fetch(url, smpl_off + 2 * ab[0], smpl_off + 2 * ab[1]), merged))
    smpl = bytearray(b'\0' * 2 * 64)                 # silent stub at 0..16 (+ guard)
    newpos = {}
    for (a, b), d in zip(merged, datas):
        base = len(smpl) // 2
        smpl += d
        newpos[(a, b)] = base
    shdr = bytearray()
    for i, r in enumerate(P['shdr']):
        name, st, en, ls, le, rate, key, corr, link, typ = r
        if i in set(need):
            for (a, b), base in newpos.items():
                if a <= st and en <= b:
                    d = base - a; st, en, ls, le = st + d, en + d, ls + d, le + d; break
        elif i < len(P['shdr']) - 1:
            st, en, ls, le = 0, 16, 2, 14
        shdr += struct.pack('<20sIIIIIBbHH', name, st, en, ls, le, rate, key, corr, link, typ)
    def ck(cid, data): return cid + struct.pack('<I', len(data)) + data + (b'\0' if len(data) & 1 else b'')
    pd = b''.join(ck(t, bytes(shdr) if t == b'shdr' else sub[t]) for t in
                  (b'phdr', b'pbag', b'pmod', b'pgen', b'inst', b'ibag', b'imod', b'igen', b'shdr'))
    name = urllib.parse.unquote(url.rsplit('/', 1)[-1])[:60]
    nb = name.encode('latin-1', 'replace')[:250] + b'\0'
    nb += b'\0' * (len(nb) & 1)                       # FluidSynth rejects an INFO string of odd size
    info = ck(b'ifil', struct.pack('<HH', 2, 1)) + ck(b'isng', b'EMU8000\0') + ck(b'INAM', nb)
    body = b'sfbk' + ck(b'LIST', b'INFO' + info) + ck(b'LIST', b'sdta' + ck(b'smpl', bytes(smpl))) + ck(b'LIST', b'pdta' + pd)
    open(out, 'wb').write(b'RIFF' + struct.pack('<I', len(body)) + body)
    return dict(presets=len(P['phdr']) - 1, samples=len(P['shdr']) - 1, fetched=len(need), ranges=len(merged),
                bytes=sum(b - a for a, b in merged) * 2)


if __name__ == '__main__':
    mb = int(sys.argv[sys.argv.index('--max-banks') + 1]) if '--max-banks' in sys.argv else None
    print(slim(sys.argv[1], sys.argv[2], mb))
