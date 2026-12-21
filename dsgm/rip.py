"""Read 2SF and NCSF sets: the SDAT each track plays and its sequence number.

A 2SF lib holds an NDS ROM image and each mini2sf patches a song number into it; an NCSF lib holds the SDAT
itself and each minincsf stores its sequence number in the reserved area.
"""
import glob, hashlib, os, re, struct, zlib
NOSDAT = {}   # set dir -> why no SDAT was found (custom sound driver etc.)

def psf(path):
    b = open(path, 'rb').read()
    if b[:3] != b'PSF': return None
    ver = b[3]; rs, ps, _ = struct.unpack_from('<III', b, 4)
    res = b[16:16 + rs]; prog = zlib.decompress(b[16 + rs:16 + rs + ps]) if ps else b''
    tag = b[16 + rs + ps:]; tags = {}
    if tag[:5] == b'[TAG]':
        for l in tag[5:].decode('utf-8', 'replace').split('\n'):
            if '=' in l:
                k, v = l.split('=', 1); k = k.strip().lower()
                tags[k] = (tags[k] + '\n' + v.strip()) if k in tags else v.strip()
    return dict(ver=ver, res=res, prog=prog, tags=tags)

def secs(s):
    if not s: return None
    try:
        p = s.replace(',', '.').split(':'); v = 0.0
        for x in p: v = v * 60 + float(x)
        return v
    except ValueError: return None

def _libs(d, p, seen=None):
    """lib chain of a PSF, deepest first"""
    seen = seen or set(); out = []
    for k in sorted([k for k in p['tags'] if k.startswith('_lib')], key=lambda k: (len(k), k)):
        f = os.path.join(d, p['tags'][k])
        if f in seen or not os.path.exists(f): continue
        seen.add(f); q = psf(f)
        if q: out += _libs(d, q, seen) + [q]
    return out

def find_sdats(rom):
    out = []; p = rom.find(b'SDAT\xff\xfe')
    while p >= 0:
        size = struct.unpack_from('<I', rom, p + 8)[0]
        if 0x40 < size <= len(rom) - p: out.append(bytes(rom[p:p + size]))
        p = rom.find(b'SDAT\xff\xfe', p + 4)
    return out

def lz_decompress(b):
    """Nintendo LZ10 / LZ11 (the BIOS formats DS games compress files with) -> bytes or None"""
    if len(b) < 4 or b[0] not in (0x10, 0x11): return None
    n = int.from_bytes(b[1:4], 'little'); p = 4
    if n == 0 and len(b) >= 8: n = int.from_bytes(b[4:8], 'little'); p = 8
    if not 0x40 < n <= 64 << 20: return None
    out = bytearray(); lz11 = b[0] == 0x11
    try:
        while len(out) < n:
            flags = b[p]; p += 1
            for i in range(8):
                if len(out) >= n: break
                if not flags & (0x80 >> i): out.append(b[p]); p += 1; continue
                if lz11:
                    hi = b[p] >> 4
                    if hi == 0: cnt = (((b[p] & 15) << 4) | (b[p + 1] >> 4)) + 0x11; disp = ((b[p + 1] & 15) << 8) | b[p + 2]; p += 3
                    elif hi == 1:
                        cnt = (((b[p] & 15) << 12) | (b[p + 1] << 4) | (b[p + 2] >> 4)) + 0x111
                        disp = ((b[p + 2] & 15) << 8) | b[p + 3]; p += 4
                    else: cnt = hi + 1; disp = ((b[p] & 15) << 8) | b[p + 1]; p += 2
                else:
                    cnt = (b[p] >> 4) + 3; disp = ((b[p] & 15) << 8) | b[p + 1]; p += 2
                s = len(out) - disp - 1
                if s < 0: return None
                for k in range(cnt): out.append(out[s + k])
    except IndexError: return None
    return bytes(out[:n])

def rom_files(rom):
    """(name, bytes) of every non-empty file in an NDS ROM image's FNT/FAT"""
    try:
        fnt, _, fat, fsz = struct.unpack_from('<IIII', rom, 0x40)
        names = {}
        def walk(did, path, depth=0):
            if depth > 16: return
            sub, first, _ = struct.unpack_from('<IHH', rom, fnt + (did & 0xfff) * 8)
            p = fnt + sub; fid = first
            while True:
                l = rom[p]; p += 1
                if l == 0: break
                nm = bytes(rom[p:p + (l & 0x7f)]).decode('latin1'); p += l & 0x7f
                if l & 0x80: sd = struct.unpack_from('<H', rom, p)[0]; p += 2; walk(sd, path + nm + '/', depth + 1)
                else: names[fid] = path + nm; fid += 1
        walk(0xf000, '')
    except Exception: return []
    out = []
    for fid in range(fsz // 8):
        a, b = struct.unpack_from('<II', rom, fat + fid * 8)
        if 0 < b - a and b <= len(rom) and any(rom[a:a + 32]): out.append((names.get(fid, f'#{fid}'), bytes(rom[a:b])))
    return out

def sound_format(rom):
    """what a ROM without a plain SDAT keeps its sound in: (sdat candidates from compressed files, description)"""
    cands = []; desc = []
    for nm, dat in rom_files(rom):
        low = nm.lower()
        if dat[:1] in (b'\x10', b'\x11') and len(dat) > 0x100:
            u = lz_decompress(dat[:8 << 20])
            if u and b'SDAT\xff\xfe' in u[:16]:
                cands += find_sdats(u); desc.append('LZ-compressed SDAT ' + nm); continue
        if any(k in low for k in ('sound', '.sdat', 'snd', 'music', 'bgm', '.mas', '.sadl', '.sbin', 'audio')):
            desc.append(f'{nm} [{dat[:8].hex()}]')
    return cands, '; '.join(desc[:6]) or 'no SDAT and no sound-named file'

def seq_names(sdat):
    import ndspy.soundArchive as sa
    try: return [n for n, _ in sa.SDAT(sdat).sequences]
    except Exception: return []

def load_set(d):
    """-> list of dict(file, title, seq, length, fade, sdat_key); sdats: {key: bytes}"""
    files = sorted(f for f in glob.glob(os.path.join(d, '**', '*'), recursive=True)
                   if f.lower().endswith(('.mini2sf', '.minincsf', '.2sf', '.ncsf')))
    tracks = []; sdats = {}; romcache = {}
    for f in files:
        p = psf(f)
        if not p or p['ver'] not in (0x24, 0x25): continue
        fd = os.path.dirname(f); libs = _libs(fd, p)
        t = p['tags']
        ent = dict(file=os.path.relpath(f, d), title=t.get('title') or os.path.splitext(os.path.basename(f))[0],
                   length=secs(t.get('length')), fade=secs(t.get('fade')), game=t.get('game', ''))
        if p['ver'] == 0x25:                                   # NCSF
            sd = None
            for q in libs + [p]:
                if q['prog'][:4] == b'SDAT': sd = q['prog']
            if sd is None or len(p['res']) < 4: continue
            key = 'ncsf:' + hashlib.sha1(sd).hexdigest()[:12]
            sdats.setdefault(key, sd); ent['seq'] = struct.unpack_from('<I', p['res'], 0)[0]; ent['sdat'] = key
        else:                                                   # 2SF
            lk = '|'.join(sorted(q for q in [t.get(k) for k in t if k.startswith('_lib')] if q))
            if lk not in romcache:
                rom = bytearray()
                for q in libs:
                    pr = q['prog']
                    if len(pr) >= 8:
                        off, sz = struct.unpack_from('<II', pr, 0); dat = pr[8:8 + sz]
                        if len(rom) < off + len(dat): rom.extend(bytes(off + len(dat) - len(rom)))
                        rom[off:off + len(dat)] = dat
                cands = find_sdats(rom)
                if not cands and rom:
                    cands, why = sound_format(rom)
                    if not cands: NOSDAT.setdefault(d, why)
                romcache[lk] = cands
            cands = romcache[lk]
            if not cands: continue
            pr = p['prog']
            if len(pr) < 8: val = 0
            else:
                off, sz = struct.unpack_from('<II', pr, 0); dat = pr[8:8 + sz]
                val = int.from_bytes(dat[:4], 'little') if sz <= 4 else int.from_bytes(dat[:2], 'little')
            sd = max(cands, key=len)
            if len(cands) > 1:                                  # the SDAT whose sequence names match the titles
                for c in cands:
                    if any(n and n in ent['title'] for n in seq_names(c)): sd = c; break
            key = '2sf:' + lk + ':' + str(len(sd))
            sdats.setdefault(key, sd); ent['seq'] = val; ent['sdat'] = key
            names = seq_names(sd)                               # a title naming a sequence wins over the patched value
            m = [i for i, n in enumerate(names) if n and re.search(r'(?<![A-Za-z0-9_])' + re.escape(n) + r'(?![A-Za-z0-9_])', ent['title'])]
            if m: ent['seq'] = m[0]
        tracks.append(ent)
    return tracks, sdats

if __name__ == '__main__':
    import sys
    tr, sd = load_set(sys.argv[1])
    print(len(tr), 'tracks', len(sd), 'sdat'); [print(x) for x in tr[:5]]
