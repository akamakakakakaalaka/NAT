"""GUN (2002) set builder with extra instruments: the host's instrument table is copied, new samples are
appended, and the driver's song-table and instrument-table literals are repointed.

Chain: host lib <- <prefix>_ptr.gsflib (one block covering the literals) <- <prefix>.gsflib (songs, table,
samples at 0x08800000) <- one minigsf per song (writes the song index where JoshW's minigsfs do).
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'gun_arr'))
import gun

BASE = 0x08800000


class Bank:
    def __init__(self, host_rom):
        self.rom = host_rom
        self.t = gun.locate(host_rom)
        R = gun.Rom(host_rom)                # host instrument count: the highest index its songs use, + 1
        top = max(e[3] for s in range(R.nsongs()) for tr in R.song(s) for e in tr if e[1] == 'note')
        o = self.t['insts'] - 0x08000000
        self.host_ptrs = list(struct.unpack_from(f'<{top + 1}I', host_rom, o))
        self.new = []                      # (rate field, pcm int8 bytes, loop start or None)
    def add(self, pcm, loop=None, rate=2048):
        assert len(self.host_ptrs) + len(self.new) < 256
        self.new.append((rate, bytes(pcm), loop))
        return len(self.host_ptrs) + len(self.new) - 1


def build_set(code, lib_dir, outdir, songs, bank, prefix, tags_for):
    H = gun.HOSTS[code]; os.makedirs(outdir, exist_ok=True)
    dst = os.path.join(outdir, H['lib'])
    if not os.path.exists(dst): os.symlink(os.path.realpath(os.path.join(lib_dir, H['lib'])), dst)
    rom = bank.rom
    table_size = 24 * len(songs)
    data = bytearray(); entries = b''
    for tracks, end, tails in songs:
        sbase = BASE + table_size + len(data)
        offs = []; blob = bytearray()
        for i, tr in enumerate(tracks):
            offs.append(len(blob))
            if tr is None or not tr.ev: blob.extend(b'\x00\xFD')
            else: blob.extend(tr.bytes(end, (tails or {}).get(i, 0xFE)))
        assert len(blob) < 0x10000, len(blob)
        entries += struct.pack('<I10H', sbase, *offs); data.extend(blob)
        while len(data) % 4: data.append(0)
    blob = bytearray(entries + bytes(data))
    while len(blob) % 4: blob.append(0)
    ptrs = list(bank.host_ptrs)
    sm = bytearray()
    smp_base = BASE + len(blob) + 4 * (len(bank.host_ptrs) + len(bank.new))
    for rate, pcm, loop in bank.new:
        ptrs.append(smp_base + len(sm))
        n = len(pcm)
        sm += struct.pack('<III', rate, n, loop if loop is not None else 0xFFFFFFFF) + pcm
        while len(sm) % 4: sm.append(0)
    itab = BASE + len(blob)
    blob += b''.join(struct.pack('<I', p) for p in ptrs) + sm
    # literals: song table (H['literal']) and every literal holding the instrument table address
    lits = [H['literal']] + [0x08000000 + o for o in gun.find_literal(rom, bank.t['insts'])]
    lo, hi = min(lits) - 0x08000000, max(lits) - 0x08000000 + 4
    span = bytearray(rom[lo:hi])
    struct.pack_into('<I', span, H['literal'] - 0x08000000 - lo, BASE)
    for a in lits[1:]: struct.pack_into('<I', span, a - 0x08000000 - lo, itab)
    gun.psf(os.path.join(outdir, prefix + '_ptr.gsflib'), 0x08000000 + lo, bytes(span), {'_lib': H['lib']})
    gun.psf(os.path.join(outdir, prefix + '.gsflib'), BASE, bytes(blob), {'_lib': prefix + '_ptr.gsflib'})
    names = []
    for i in range(len(songs)):
        tg = dict(tags_for(i)); tg['_lib'] = prefix + '.gsflib'
        fn = f"{i + 1:02d} {tg.get('title', 'song')}.minigsf".replace('/', '-')
        gun.psf(os.path.join(outdir, fn), H['stub'], bytes([i]), tg); names.append(fn)
    return names, dict(instrument_table=hex(itab), literals=[hex(a) for a in lits], new_instruments=len(bank.new),
                       sample_bytes=len(sm))
