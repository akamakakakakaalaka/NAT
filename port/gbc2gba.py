#!/usr/bin/env python3
"""Arrange 2001 Natsume GBC-driver songs for the 2001 Natsume GBA driver (Medarot Navi, Monsters, Inc.,
WWF Road to WrestleMania), the way those three games are arranged.

usage: gbc2gba.py <plan.json> <out_dir>

The two drivers share one bytecode, so each GBC channel is translated instruction for instruction
(addresses 16 -> 32 bit, keys +36, wave levels and envelope on/off remapped), keeping its loops and
calls. Then the PCM is added the way the three GBA games use it:
  slot 9  the drum part on the shared drum kit: GBC noise drum k is GBA kit key 35+k, so every
          hit keeps its noise sound and gains the kit's PCM kick/snare/hat underneath
  slot 8  one melodic PCM voice doubling a PSG line: the melody (Monsters, Inc. / Medarot Navi
          style) or the bass line an octave or two up on a rock guitar (WWF style)
The host is Monsters, Inc. (its GSF-set stub plays song N from the byte at 0x080002C4); instruments
can be copied in from the other two games.

plan.json:
{ "gbs": ..., "gbc_table": "0x4d72", "host_rom": ..., "host_lib": ..., "title": ..., "author": ...,
  "donors": {"WWF": <rom or gsflib>, ...},
  "instruments": {"lead": ["Monsters", 15], "guitar": ["WWF", 5], ...},
  "songs": [ {"gbs_song": 1, "title": "Title", "style": "lead", "instrument": "lead"}, ... ] }
"""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'tools')); sys.path.insert(0, os.path.join(HERE, '..', 'tools', 'trace'))
import natsume_seq as NS
from psf import load

B = 0x08000000
HOST = dict(stub=0x080002C4, bgm=0x080691B0, n_bgm=20, instr=0x0806A1E0, n_instr=64, wave_shared=1)
PCM_HEAD = bytes([0xFB, 0x00, 0x00, 0x00, 0x01, 0xD1])     # the three games' melodic PCM set-up (after E3 n)
GBC_WAVE_TO_GBA = {0: 0, 1: 3, 2: 7, 3: 15}                 # GBC wave level (low 2 bits) -> GBA level (>>2 step)


def read_bin(p):
    return load(p)[2] if p.endswith('lib') else open(p, 'rb').read()


class Img:
    def __init__(self, rom):
        self.d = bytearray(rom)
    def add(self, blob, align=4):
        while len(self.d) % align: self.d.append(0)
        a = B + len(self.d); self.d.extend(blob); return a
    def u32(self, a): return struct.unpack('<I', self.d[a - B:a - B + 4])[0]
    def patch_word(self, old, new, hi=0x80000):
        n = 0
        for o in range(0, hi, 4):
            if struct.unpack('<I', self.d[o:o + 4])[0] == old:
                self.d[o:o + 4] = struct.pack('<I', new); n += 1
        return n


def copy_sample(img, donor, table, idx, trim_zero_tail=True):
    """copy a donor instrument (16-byte header + data) into the image; returns its new address."""
    p = struct.unpack('<I', donor[table + 4 * idx - B:table + 4 * idx - B + 4])[0]
    sz, rate, fine, root, lf, ls = struct.unpack('<IHBBII', donor[p - B:p - B + 16])
    data = bytearray(donor[p - B + 16:p - B + 16 + sz])
    if trim_zero_tail:                        # optimized GSF libraries zero what the game never played
        end = len(data)
        while end > 1 and data[end - 1] == 0: end -= 1
        if lf and end <= ls + 64: end = len(data)
        data = data[:end]
        if not lf:                            # fade the last few samples so a cut tail doesn't click
            for i in range(min(64, len(data))):
                v = struct.unpack('b', bytes([data[-1 - i]]))[0]
                data[-1 - i] = struct.pack('b', int(v * i / 64))[0]
    hdr = struct.pack('<IHBBII', len(data), rate, fine, root, lf, ls if lf else 0)
    pad = bytes(data[ls:ls + 64]) if lf else bytes(64)
    return img.add(hdr + bytes(data) + pad)


def walk(read, start, args):
    """reachable instructions of one track: {addr: bytes}, following jumps and calls."""
    code, todo = {}, [start]
    while todo:
        pc = todo.pop()
        while pc not in code:
            b = read(pc)
            if b < 0x90: n = 2
            elif b < 0xE0: n = 1
            else: n = 1 + args.get(b, 0)
            ins = bytes(read(pc + i) for i in range(n))
            code[pc] = ins
            if b in (0xF4, 0xF5):
                tgt = ins[1] | ins[2] << 8
                todo.append(tgt)
                if b == 0xF4: break
            if b in (0xFF, 0xF6): break
            pc += n
    return code


def translate(read, start, kind):
    """GBC track -> GBA bytecode. kind: square / wave / drums. Returns (bytes, entry offset, relocations)."""
    code = walk(read, start, NS.ARGS_GBC)
    order = sorted(code)
    out = []                                   # (gbc addr, gba bytes or ('jump', op, target))
    for a in order:
        ins = code[a]; b = ins[0]
        if b < 0x80:
            k = b + 36 if kind != 'drums' else 35 + b
            out.append((a, bytes([k & 0x7F, ins[1]])))
        elif b < 0x90:
            out.append((a, ins))
        elif b < 0xD0:
            out.append((a, ins))
        elif b < 0xE0:
            if kind == 'drums': out.append((a, b''))
            elif kind == 'wave': out.append((a, bytes([0xD0 | GBC_WAVE_TO_GBA[b & 3]])))
            else: out.append((a, ins))
        elif b == 0xE3 and kind == 'wave':
            out.append((a, bytes([0xE3, HOST['wave_shared']])))
        elif b == 0xFC: out.append((a, b'\xFD'))          # GBC FC = envelope off = GBA FD
        elif b == 0xFD: out.append((a, b'\xFC'))
        elif b in (0xF4, 0xF5):
            out.append((a, ('jump', b, ins[1] | ins[2] << 8)))
        else:
            out.append((a, ins))
    pre = bytes([0xFE, 0x02, 0xD7]) if kind == 'drums' else b''
    size = lambda x: 5 if isinstance(x, tuple) else len(x)
    off, pos = {}, len(pre)
    for a, x in out:
        off[a] = pos; pos += size(x)
    return pre, out, off


def assemble(pre, out, off, base):
    blob = bytearray(pre)
    for a, x in out:
        if isinstance(x, tuple):
            _, op, tgt = x
            blob += bytes([op]) + struct.pack('<I', base + off[tgt])
        else:
            blob += x
    return bytes(blob)


def pcm_double(read, start, src_kind, ins, target_median, vib, level=1):
    """slot 8: one PCM voice doubling a GBC channel note for note, an octave choice away."""
    q = NS.Seq(read, start, addr_size=2)
    notes = [e for e in q.events if e[0] == 'note']
    if not notes: return None
    def midi(e):                                  # sounding pitch of the GBC note
        k = e[3] + e[4]['transpose'] + 36
        return k - 12 if src_kind == 'wave' else k
    ks = sorted(midi(e) for e in notes); med = ks[len(ks) // 2]
    best = None
    for j in (-2, -1, 0, 1, 2):
        m = med + 12 * j
        if ks[0] + 12 * j < 24 or ks[-1] + 12 * j > 100: continue
        cost = abs(m - target_median) + (3 if j == 0 and src_kind != 'wave' else 0)   # the games double in octaves
        if best is None or cost < best[0]: best = (cost, 12 * j)
    shift = best[1] if best else 0
    head = bytes([0xE3, ins]) + PCM_HEAD[:-1] + bytes([0xD0 | level]) + (bytes([0xF9, *vib]) if vib else b'')
    body = bytearray(head)
    loop, end = q.loop_frame, q.end_frame
    pos, loop_off = 0, None
    def rest(f):
        nonlocal body
        while f > 0:
            c = min(256, f); body += bytes([0x80, c - 1]); f -= c
    evs = [(e[1], e[2], midi(e) + shift) for e in notes]
    for f0, ln, k in evs:
        if loop is not None and loop_off is None and f0 >= loop:
            rest(loop - pos); pos = loop; loop_off = len(body)
        rest(f0 - pos)
        f1 = f0 + ln
        if loop is not None and loop_off is None and f0 < loop < f1: f1 = loop
        n = f1 - f0
        while n > 0:
            c = min(256, n); body += bytes([max(0, min(127, k)), c - 1]); n -= c
        pos = f1
    if loop is not None:
        if loop_off is None: rest(loop - pos); pos = loop; loop_off = len(body)
        rest(end - pos)
        return bytes(body), loop_off, shift
    rest(end - pos); body += b'\xFF'
    return bytes(body), None, shift


def main():
    plan = json.load(open(sys.argv[1])); out_dir = sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)
    img_gbc = NS.gbs_image(plan['gbs']); table = int(plan['gbc_table'], 0)
    host = bytearray(open(plan['host_rom'], 'rb').read())
    lib = load(plan['host_lib'])[2]                  # GSF-set stub: the few bytes that differ from the ROM
    for i in range(0x200, 0x400):
        if lib[i] != host[i] and lib[i] != 0: host[i] = lib[i]
    img = Img(host)
    donors = {k: read_bin(v['file']) for k, v in plan['donors'].items()}
    # instrument table: host's own entries, then the donor samples
    old = [img.u32(HOST['instr'] + 4 * i) for i in range(HOST['n_instr'])]
    new_ins, ins_index = list(old), {}
    for name, (donor, idx) in plan['instruments'].items():
        if donor == 'host':
            ins_index[name] = idx; continue
        a = copy_sample(img, donors[donor], int(plan['donors'][donor]['instr'], 0), idx)
        ins_index[name] = len(new_ins); new_ins.append(a)
    itab = img.add(b''.join(struct.pack('<I', p) for p in new_ins))
    report = dict(instruments={k: v for k, v in ins_index.items()}, songs=[])
    headers = []
    for sp in plan['songs']:
        s = NS.gbc_song(img_gbc, table, sp['gbs_song'] + 1)
        r = s['reader']
        tracks = {}
        for ch, slot, kind in ((0, 0, 'square'), (1, 1, 'square'), (2, 2, 'wave'), (3, 9, 'drums')):
            if ch not in s['ptrs']: continue
            pre, out, off = translate(r, s['ptrs'][ch], kind)
            tracks[slot] = ('code', pre, out, off, s['ptrs'][ch])
        info = dict(gbs_song=sp['gbs_song'], title=sp['title'], style=sp['style'], instrument=sp.get('instrument'))
        if sp.get('instrument'):
            src = 1 if sp['style'] == 'lead' else 2
            src = sp.get('source_channel', src)
            kind = 'wave' if src == 2 else 'square'
            tm = sp.get('target_median', 50 if sp['style'] == 'rock' else 66)
            vib = tuple(sp['vibrato']) if sp.get('vibrato') else None
            res = pcm_double(r, s['ptrs'][src], kind, ins_index[sp['instrument']], tm, vib, sp.get('pcm_level', 1))
            if res:
                body, loff, shift = res
                tracks[8] = ('pcm', body, loff)
                info.update(pcm_source=f'GBC channel {src}', pcm_shift=shift)
        slots = sorted(tracks)
        ptrs = []
        for sl in slots:
            t = tracks[sl]
            base = B + len(img.d) + ((4 - len(img.d) % 4) % 4)
            if t[0] == 'code':
                _, pre, out, off, entry = t
                blob = assemble(pre, out, off, base)
                a = img.add(blob); assert a == base
                ptrs.append(base if pre else base + off[entry])
            else:
                _, body, loff = t
                blob = body + (b'\xF4' + struct.pack('<I', base + loff) if loff is not None else b'')
                a = img.add(blob); assert a == base
                ptrs.append(base)
        fl = sum(0x800 >> sl for sl in slots)
        headers.append(img.add(struct.pack('<HBB', fl, 0xA0, 0) + b''.join(struct.pack('<I', p) for p in ptrs)))
        info['slots'] = slots; info['header'] = hex(headers[-1]); info['ptrs'] = [hex(p) for p in ptrs]
        report['songs'].append(info)
    old_bgm = [img.u32(HOST['bgm'] + 4 * i) for i in range(HOST['n_bgm'])]
    btab = img.add(b''.join(struct.pack('<I', p) for p in old_bgm + headers))
    report['patched'] = dict(bgm=img.patch_word(HOST['bgm'], btab), instr=img.patch_word(HOST['instr'], itab))
    report['first_song'] = HOST['n_bgm']
    # GSF set: the whole image as the gsflib, one byte per minigsf (the stub's song number)
    from rip_natsume import psf
    psf(os.path.join(out_dir, 'port.gsflib'), B, bytes(img.d), {})
    for i, sp in enumerate(plan['songs']):
        nm = f"{i + 1:02d} {sp['title']}.minigsf"
        tags = {'_lib': 'port.gsflib', 'title': sp['title'], 'game': plan['title'], 'artist': plan.get('author', ''),
                'year': plan.get('year', ''), 'comment': plan.get('comment', '')}
        tags.update({k: v for k, v in sp.get('tags', {}).items()})
        psf(os.path.join(out_dir, nm), HOST['stub'], bytes([HOST['n_bgm'] + i]), tags)
        report['songs'][i]['file'] = nm
    open(os.path.join(out_dir, '!playlist.m3u'), 'w').write('\n'.join(s['file'] for s in report['songs']) + '\n')
    json.dump(report, open(os.path.join(out_dir, 'port.json'), 'w'), indent=1)
    print(json.dumps(report['patched']), len(img.d))


if __name__ == '__main__':
    main()
