"""Natsume sound-driver sequence reader (GBA and the 2001 GBC driver share one bytecode).

GBA (Monsters, Inc. / Medarot Ni Core): 32-bit addresses, keys are MIDI numbers.
GBC 2001 driver (Medarot 4/5, Action Man, Power Rangers Time Force): 16-bit addresses and a ROM
bank per song; keys are MIDI - 36 (both index the same C2-based frequency table).

    00-7F key, len         note, len+1 frames (+256 * FA high byte)
    80-8F len              rest, len+1 frames
    90-CF                  no-op (GBA)
    D0-DF                  level 0-15
    E0 n                   rest n+1 frames
    E1 n / E2 n            fixed length / noise NR43 (GBA)
    E3 n                   instrument (PCM) or wave
    E4-E7                  duty 12.5/25/50/75 %
    E8 n                   transpose            E9 n   channel option
    EA n                   PSG pan (GBA only)   EB     per-track counter (GBA 2002+)
    F0 n / F1              loop A count / end   F2 n / F3  loop B count / end
    F4 addr                jump                 F5 addr / F6  call / return
    F7 n, F8 n             parameters (F8 = fine tune added to the frequency register)
    F9 d, rd               vibrato: delay, depth<<4 | rate
    FA n                   high byte of the next length
    FB a d c r             envelope              FC / FD  envelope on / off
    FE n                   mode (02 = drum kit)  FF       end
"""
import struct

ARGS_GBA = {0xE0: 1, 0xE1: 1, 0xE2: 1, 0xE3: 1, 0xE8: 1, 0xE9: 1, 0xEA: 1, 0xF0: 1, 0xF2: 1, 0xF4: 4, 0xF5: 4,
            0xF7: 1, 0xF8: 1, 0xF9: 2, 0xFA: 1, 0xFB: 4, 0xFE: 1}
ARGS_GBC = {0xE0: 1, 0xE1: 1, 0xE2: 1, 0xE3: 1, 0xE8: 1, 0xE9: 1, 0xF0: 1, 0xF2: 1, 0xF4: 2, 0xF5: 2,
            0xF7: 1, 0xF8: 1, 0xF9: 2, 0xFA: 1, 0xFB: 4, 0xFE: 1}


class Seq:
    """events of one track in frames: ('note', f, len, key, state) / ('rest', f, len) and the loop."""
    def __init__(self, read, start, addr_size=4, max_frames=60 * 60 * 20):
        self.read, self.addr_size = read, addr_size
        args = ARGS_GBA if addr_size == 4 else ARGS_GBC
        st = dict(level=15, duty=2, env=None, ins=0, transpose=0, opt=0, pan=3, p7=0, fine=0, vib=(0, 0),
                  mode=0, fixed=0, noise=0, envon=True)
        ev, f, pc, hi = [], 0, start, 0
        loops = {}
        stack = []
        visits = {}            # (pc, loop state) -> frame, to detect the jump-back loop
        self.loop_frame = None
        self.end_frame = None
        guard = 0
        while f < max_frames and guard < 200000:
            guard += 1
            if not stack and pc not in visits:
                visits[pc] = f
            b = read(pc)
            if b < 0x80 or 0x80 <= b <= 0x8F:
                ln = read(pc + 1) + 1 + 256 * hi
                hi = 0
                if b < 0x80:
                    ev.append(('note', f, ln, b, dict(st)))
                else:
                    ev.append(('rest', f, ln))
                f += ln; pc += 2; continue
            if b < 0xD0:
                pc += 1; continue
            if b < 0xE0:
                st['level'] = b & 15; pc += 1; continue
            n = args.get(b, 0)
            a = [read(pc + 1 + i) for i in range(n)]
            nxt = pc + 1 + n
            if b == 0xE0:
                ev.append(('rest', f, a[0] + 1 + 256 * hi)); f += a[0] + 1 + 256 * hi; hi = 0
            elif b == 0xE1: st['fixed'] = a[0]
            elif b == 0xE2: st['noise'] = a[0]
            elif b == 0xE3: st['ins'] = a[0]
            elif 0xE4 <= b <= 0xE7: st['duty'] = b - 0xE4
            elif b == 0xE8: st['transpose'] = a[0] - 256 if a[0] > 127 else a[0]
            elif b == 0xE9: st['opt'] = a[0]
            elif b == 0xEA: st['pan'] = a[0]
            elif b in (0xF0, 0xF2):
                loops[b] = [a[0], nxt]
            elif b in (0xF1, 0xF3):
                k = b - 1
                if k in loops:
                    loops[k][0] -= 1
                    if loops[k][0] > 0:
                        nxt = loops[k][1]
            elif b == 0xF4:
                dst = self._addr(a)
                if dst in visits:
                    self.loop_frame = visits[dst]; self.end_frame = f; break
                nxt = dst
            elif b == 0xF5:
                stack.append(nxt); nxt = self._addr(a)
            elif b == 0xF6:
                nxt = stack.pop() if stack else nxt
            elif b == 0xF7: st['p7'] = a[0]
            elif b == 0xF8: st['fine'] = a[0]
            elif b == 0xF9: st['vib'] = (a[0], a[1])
            elif b == 0xFA: hi = a[0]
            elif b == 0xFB: st['env'] = tuple(a)
            elif b == 0xFC: st['envon'] = True
            elif b == 0xFD: st['envon'] = False
            elif b == 0xFE: st['mode'] = a[0]
            elif b == 0xFF:
                self.end_frame = f; break
            pc = nxt
        if self.end_frame is None: self.end_frame = f
        self.events = ev

    def _addr(self, a):
        return a[0] | a[1] << 8 | ((a[2] | a[3] << 8) << 16 if self.addr_size == 4 else 0)


def gba_reader(rom, base=0x08000000):
    return lambda a: rom[a - base] if 0 <= a - base < len(rom) else 0xFF


def gba_song(rom, table, n, base=0x08000000):
    u32 = lambda a: struct.unpack('<I', rom[a - base:a - base + 4])[0]
    h = u32(table + 4 * n)
    fl = struct.unpack('<H', rom[h - base:h - base + 2])[0]
    slots = [s for s in range(12) if fl & (0x800 >> s)]
    return dict(header=h, flags=fl, prio=rom[h - base + 2], slots=slots,
                ptrs={s: u32(h + 4 + 4 * i) for i, s in enumerate(slots)})


def gbc_song(img, table, idx):
    """2001 GBC driver song (img: GBS image laid out by address, bank n at n*0x4000).
    Header: u8 channel flags (0x80 >> ch), u8 priority, u8 bank, u16 track pointers."""
    def r(a, bank=1):
        o = a if a < 0x4000 else bank * 0x4000 + a - 0x4000
        return img[o] if o < len(img) else 0xFF
    p = r(table + 2 * idx) | r(table + 2 * idx + 1) << 8
    fl, pr, bank = r(p), r(p + 1), r(p + 2)
    chans = [c for c in range(8) if fl & (0x80 >> c)]
    ptrs = {c: r(p + 3 + 2 * i) | r(p + 4 + 2 * i) << 8 for i, c in enumerate(chans)}
    return dict(header=p, flags=fl, prio=pr, bank=bank, chans=chans, ptrs=ptrs,
                reader=lambda a, bank=bank: r(a, bank))


def gbs_image(path):
    b = open(path, 'rb').read()
    load = struct.unpack('<H', b[6:8])[0]
    return bytearray(load) + bytearray(b[0x70:])
