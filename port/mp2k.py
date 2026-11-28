"""Minimal MusicPlayer2000 (Sappy/m4a) reader: songs, tracks, voicegroups, samples."""
import struct

B = 0x08000000
LEN = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24,
       28, 30, 32, 36, 40, 42, 44, 48, 52, 54, 56, 60, 64, 66, 68, 72, 76, 78, 80, 84, 88, 90, 92, 96]
ARGS = {0xB9: 3, 0xBA: 1, 0xBB: 1, 0xBC: 1, 0xBD: 1, 0xBE: 1, 0xBF: 1, 0xC0: 1, 0xC1: 1, 0xC2: 1, 0xC3: 1,
        0xC4: 1, 0xC5: 1, 0xC8: 1, 0xCD: 2}


class Rom:
    def __init__(self, data):
        self.d = data

    def u8(self, a): return self.d[a - B]
    def u32(self, a): return struct.unpack('<I', self.d[a - B:a - B + 4])[0]
    def ok(self, a): return B <= a < B + len(self.d)


def song_header(rom, table, n):
    h = rom.u32(table + 8 * n)
    nt = rom.u8(h)
    return {'addr': h, 'ntracks': nt, 'priority': rom.u8(h + 2), 'reverb': rom.u8(h + 3),
            'voicegroup': rom.u32(h + 4), 'tracks': [rom.u32(h + 8 + 4 * i) for i in range(nt)]}


def parse_track(rom, start, max_ticks=96 * 400):
    """Return dict(events, loop_tick, end_tick, looped). events: (tick, kind, data...)."""
    ev = []
    pc = start
    tick = 0
    ret = None
    last_cmd = None
    key, vel = 60, 100
    seen = {}            # address -> tick, to find the GOTO loop point
    loop_tick = None
    looped = False
    ties = {}
    while tick < max_ticks:
        if pc not in seen and ret is None:
            seen[pc] = tick
        b = rom.u8(pc)
        if b < 0x80:                      # running status
            if last_cmd is None:
                pc += 1; continue
            cmd = last_cmd
        else:
            cmd = b; pc += 1
        if 0x80 <= cmd <= 0xB0:
            tick += LEN[cmd - 0x80]
            continue
        if cmd == 0xB1:
            break
        if cmd == 0xB2:
            dst = rom.u32(pc)
            if dst in seen:
                loop_tick = seen[dst]; looped = True
                break
            pc = dst; continue
        if cmd == 0xB3:
            ret = pc + 4; pc = rom.u32(pc); continue
        if cmd == 0xB4:
            if ret is not None: pc = ret; ret = None
            continue
        if cmd == 0xB5:                    # REPT count addr (rare)
            pc += 5; continue
        if cmd in ARGS:
            n = ARGS[cmd]
            args = [rom.u8(pc + i) for i in range(n)]
            pc += n
            if cmd != 0xB9: last_cmd = cmd if cmd >= 0xBD else last_cmd
            name = {0xBB: 'tempo', 0xBC: 'keysh', 0xBD: 'voice', 0xBE: 'vol', 0xBF: 'pan', 0xC0: 'bend',
                    0xC1: 'bendr', 0xC2: 'lfos', 0xC3: 'lfodl', 0xC4: 'mod', 0xC5: 'modt', 0xC8: 'tune'}.get(cmd)
            if name: ev.append((tick, name, args[0]))
            continue
        if cmd in (0xCE, 0xCF) or cmd >= 0xD0:
            last_cmd = cmd
            # optional args: key, vel, gate
            if rom.u8(pc) < 0x80:
                key = rom.u8(pc); pc += 1
                if rom.u8(pc) < 0x80:
                    vel = rom.u8(pc); pc += 1
                    if cmd >= 0xD0 and rom.u8(pc) < 0x80:
                        gt = rom.u8(pc); pc += 1
                    else:
                        gt = 0
                else:
                    gt = 0
            else:
                gt = 0
            if cmd == 0xCF:
                ties[key] = (tick, vel)
            elif cmd == 0xCE:
                k = key if key in ties else (next(iter(ties)) if ties else None)
                if k is not None:
                    t0, v0 = ties.pop(k)
                    ev.append((t0, 'note', k, v0, tick - t0))
            else:
                ev.append((tick, 'note', key, vel, LEN[cmd - 0xD0 + 1] + gt))
            continue
        # unknown byte: skip
    for k, (t0, v0) in ties.items():   # TIE never closed: held through the loop when the track loops
        ev.append((t0, 'note', k, v0, max(1, tick - t0), looped))
    ev.sort(key=lambda e: e[0])
    return {'events': ev, 'loop_tick': loop_tick, 'end_tick': tick, 'looped': looped}


def voice(rom, vg, prog):
    a = vg + 12 * prog
    raw = rom.d[a - B:a - B + 12]
    t = raw[0]
    v = {'type': t, 'key': raw[1], 'b2': raw[2], 'pan': raw[3], 'ptr': struct.unpack('<I', raw[4:8])[0],
         'adsr': tuple(raw[8:12]), 'raw': raw}
    return v


def resolve(rom, vg, prog, key):
    """Follow keysplit/drumkit to the concrete voice for this key."""
    v = voice(rom, vg, prog)
    if v['type'] & 0x80:                     # drumkit: sub-voicegroup indexed by key
        vv = voice(rom, v['ptr'], key); vv['drum'] = True; vv['drumkey'] = key
        return vv
    if v['type'] & 0x40:                     # keysplit
        table = struct.unpack('<I', v['raw'][8:12])[0]
        idx = rom.u8(table + key)
        return voice(rom, v['ptr'], idx)
    return v


def sample(rom, ptr):
    flags, freq, loop, size = struct.unpack('<IIII', rom.d[ptr - B:ptr - B + 16])
    data = rom.d[ptr - B + 16:ptr - B + 16 + size]
    return {'loop': bool(flags & 0x40000000), 'rate': freq / 1024.0, 'loop_start': loop, 'size': size, 'data': data}
