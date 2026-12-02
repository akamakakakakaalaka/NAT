"""Build a GSF set whose songs play on a host game's own GAX 3 engine, with instruments and samples
gathered from any GAX 3 games.

The data block (songs, an instrument table, a sample table, the instruments' envelopes and row tables,
and the sample data) goes into one gsflib at `base`, chained to the host's gsflib. Each minigsf is the
host's 16-byte parameter block with the song header address in its first word (gaxrip sets).
"""
import struct, hashlib, os, sys, zlib
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ghx_gax'))
import gaxwrite as W

ROM = 0x08000000


def read_psf(path):
    b = open(path, 'rb').read(); rl, pl = struct.unpack('<II', b[4:12])
    x = zlib.decompress(b[16 + rl:16 + rl + pl]); off, n = struct.unpack('<II', x[4:12])
    tags = {}
    t = b[16 + rl + pl:]
    if t.startswith(b'[TAG]'):
        for l in t[5:].decode('utf-8', 'replace').splitlines():
            if '=' in l: k, v = l.split('=', 1); tags[k] = v
    return off | ROM, x[12:12 + n], tags


class Bank:
    """instruments and samples copied from other games, relocated into one table pair"""
    def __init__(self):
        self.samples = []; self._shash = {}
        self.instruments = []; self._ihash = {}

    def fits(self, blobs, n_new_instruments=1):
        new = {hashlib.md5(b).hexdigest() for b in blobs} - set(self._shash)
        return len(self.samples) + len(new) <= 256 and len(self.instruments) + n_new_instruments <= 255

    def sample(self, blob):
        h = hashlib.md5(blob).hexdigest()
        if h not in self._shash: self._shash[h] = len(self.samples); self.samples.append(blob)
        return self._shash[h]

    def instrument(self, raw, raw_env, raw_rows, blobs):
        """raw: instrument struct (0x18 bytes + 0x18 per sample slot); raw_rows: 8 bytes per row;
        blobs: sample data per slot. Returns the instrument index (1-based, as notes use it)."""
        sidx = [self.sample(b) for b in blobs]
        if any(i > 255 for i in sidx): raise ValueError('more than 256 samples')
        key = hashlib.md5(bytes(raw[:1]) + bytes(raw[5:0xC]) + bytes(raw[0x10:0x14]) + bytes(raw[0x18:]) + raw_env + raw_rows + bytes(sidx)).hexdigest()
        if key not in self._ihash:
            self.instruments.append((bytearray(raw), raw_env, raw_rows, sidx)); self._ihash[key] = len(self.instruments)
        return self._ihash[key]

    def build(self, base):
        """returns (bytes, instrument table address, sample table address)"""
        out = bytearray()
        def align(): out.extend(bytes(-len(out) % 4))
        sptr = []
        for b in self.samples:
            sptr.append(base + len(out)); out += b; align()
        stab = base + len(out)
        for p, b in zip(sptr, self.samples): out += struct.pack('<II', p, len(b))
        iptr = []
        for raw, env, rows, sidx in self.instruments:
            e = base + len(out); out += env; align()
            r = base + len(out); out += rows; align()
            raw = bytearray(raw)
            raw[1:5] = bytes((sidx + [0, 0, 0, 0])[:4])
            struct.pack_into('<I', raw, 0xC, e); struct.pack_into('<I', raw, 0x14, r if rows else 0)
            iptr.append(base + len(out)); out += raw; align()
        itab = base + len(out)
        out += struct.pack('<I', iptr[0] if iptr else 0)          # index 0 is never played
        for p in iptr: out += struct.pack('<I', p)
        return bytes(out), itab, stab


def write_set(outdir, host_lib, host_mini, songs, bank=None, lib_name='restyle.gsflib', base=0x08800000, tags_common=None):
    """songs: list of (file stem, gaxwrite.Song, dict(rate, volume, loop_pattern), tags[, bank]); a song without
    its own bank uses `bank`. A bank holds at most 256 samples and 255 instruments (byte indices)."""
    os.makedirs(outdir, exist_ok=True)
    hl = os.path.basename(host_lib)
    if not os.path.exists(os.path.join(outdir, hl)): os.symlink(os.path.abspath(host_lib), os.path.join(outdir, hl))
    poff, pdata, _ = read_psf(host_mini)
    blob = bytearray(); heads = []; built = {}
    for item in songs:
        stem, S, opt, tags = item[:4]; bk = item[4] if len(item) > 4 else bank
        if id(bk) not in built:
            bdata, itab, stab = bk.build(base + len(blob)); blob += bdata; built[id(bk)] = (itab, stab)
        itab, stab = built[id(bk)]
        b, h = S.build(base + len(blob), itab, stab, rate=opt.get('rate', 15769), volume=opt.get('volume', 0x100),
                       loop_pattern=opt.get('loop_pattern', 0))
        blob += b; heads.append((stem, h, tags))
    W.psf(os.path.join(outdir, lib_name), base, bytes(blob), {'_lib': hl})
    for stem, h, tags in heads:
        t = dict(tags_common or {}); t.update(tags); t['_lib'] = lib_name
        W.psf(os.path.join(outdir, stem + '.minigsf'), poff, struct.pack('<I', h) + pdata[4:], t)
    return len(blob)
