"""AlphaDream's own GBA sound driver (Mario & Luigi: Superstar Saga, Hamtaro: Ham-Ham Games, Hamtaro: Rainbow Rescue, Happy Trump 20): songs, voices and recordings, read out of the program image.

Song: u16 of 12 track bits (0-7 recordings, 8-9 squares, 10 wave, 11 noise), a u16 offset per track. A track counts ticks: every frame it adds its tempo and takes 75 off per tick, 48 ticks to the quarter.
  00-DF, E6, E7  note: length in ticks, key (+80: a rest follows), volume (not in Superstar Saga); length 0 ties it to the next note, which then only changes the pitch
  E0 a b c  vibrato depth, frames between turns, delay; E1/E2 on/off     E3 a b c  tremolo; E4/E5 on/off     E8-EB n o  jump o back until n times; EC-EF n o  leave the loop
  F0 voice   F1 volume (Superstar Saga)   F2 pan   F3 detune in 1/256 semitone   F4 bend range   F5 bend   F6 rest   F8 jump   F9 tempo   FA priority   FF end
Voice: entries of 8 bytes (lowest key, highest key, u16 recording [+8000: fixed pitch, a drum], attack, decay, sustain, release). A recording's level goes up by attack, down by decay to sustain, and by release after the key, every frame, in straight lines.
Recording: u32 40000000 when looped, u32 rate x 1024 at key 60, u32 loop start, u32 length, unsigned 8-bit data."""
import struct
GAMES = {'A88E': dict(name='Mario & Luigi - Superstar Saga', songs=0x21cb70, voices=0x21d1cc, pcm=0xa806b8, rec=0x3001b50, vel=False), 'B85A': dict(name='Hamtaro - Ham-Ham Games', songs=0xded20, voices=0xdf10c, pcm=0x100000, rec=0x200ccf0, vel=True),
         'A84J': dict(name='Hamtaro - Rainbow Rescue', songs=0x4dde20, voices=0x4de078, pcm=0x742ffc, rec=0x3004ac0, vel=True), 'BTLJ': dict(name='Happy Trump 20', songs=0x5a040, voices=0x5a134, pcm=0x14b188, rec=0x30076c0, vel=True)}
u16 = lambda d, o: struct.unpack_from('<H', d, o)[0]


def voice(d, G, v, key):
    """(recording, fixed pitch?, envelope) a voice plays at a key, or None"""
    a, b = u16(d, G['voices'] + 2 * v), u16(d, G['voices'] + 2 * v + 2)
    for o in range(G['voices'] + a, G['voices'] + b, 8):
        if d[o] <= key <= d[o + 1]: s = u16(d, o + 2); return s & 0x7fff, bool(s >> 15), tuple(d[o + 4:o + 8])
    return None


def track(d, G, base, off, limit):
    """events of one track, every one with the frame the driver reaches it in; plays until the end, the jump back or the limit in frames -> (notes, end frame, frame of the loop's start or None)"""
    p = off; acc = 0; tempo = 120; wait = 1; f = -1; tick = -1; N = []; live = None; tie = False; rest = False; S = dict(voice=0, vol=200, pan=127, range=2, bend=0, det=0, vib=None, vibon=False, trem=None, tremon=False); cnt = [0] * 4; seen = {}; loop = None
    def byte():
        nonlocal p
        p += 1; return d[base + p - 1]
    while f < limit:
        f += 1; acc += tempo; n = 0
        while acc > 75: n += 1; acc -= 75
        tick += n
        while n:
            n -= wait
            if n < 0: wait = -n; break
            if live is not None and not tie:                                     # the key goes up; a rest of its own may follow
                live['len'] = f - live['f']; live = None
                if rest: rest = False; wait = byte(); continue
            while True:
                seen.setdefault(p, f); c = byte()
                if 0xe0 <= c and c not in (0xe6, 0xe7):
                    if c == 0xe0: S['vib'] = (byte(), byte(), byte())
                    elif c in (0xe1, 0xe2): S['vibon'] = c == 0xe1
                    elif c == 0xe3: S['trem'] = (byte(), byte(), byte())
                    elif c in (0xe4, 0xe5): S['tremon'] = c == 0xe4
                    elif 0xe8 <= c <= 0xef:
                        m = byte(); o = u16(d, base + p); p += 2; o -= (o & 0x8000) * 2; cnt[c & 3] += 1
                        if c < 0xec:
                            if m < cnt[c & 3]: cnt[c & 3] = 0
                            else: p += o
                        elif m >= cnt[c & 3]: p += o; cnt[c & 3] = 0
                    elif c == 0xf0: S['voice'] = byte()
                    elif c == 0xf1 and not G['vel']: S['vol'] = byte()
                    elif c == 0xf2: S['pan'] = byte()
                    elif c == 0xf3: S['det'] = byte()
                    elif c == 0xf4: S['range'] = byte()
                    elif c == 0xf5: b = byte(); S['bend'] = b - 256 if b > 127 else b
                    elif c == 0xf6: wait = byte(); break
                    elif c == 0xf8:
                        o = u16(d, base + p); p = p + 2 + o - (o & 0x8000) * 2
                        if live is not None: live['len'] = f - live['f']
                        return N, f, seen.get(p)
                    elif c == 0xf9: tempo = byte()
                    elif c == 0xfa: byte()
                    elif c == 0xff:
                        if live is not None: live['len'] = f - live['f']
                        return N, f, None
                    else: raise ValueError('command %02x at %x' % (c, base + p - 1))
                    continue
                k = byte()
                if G['vel']: S['vol'] = byte()
                if live is not None: live['len'] = f - live['f']                 # tied: only the pitch changes
                live = dict(f=f, tick=tick - n, key=k & 127, slur=tie, tempo=tempo, len=0, **S); N.append(live); tie = c == 0; rest = bool(k & 128)
                if tie:
                    if not rest: continue
                    rest = False; wait = byte(); break
                wait = c; break
    if live is not None: live['len'] = f - live['f']
    return N, f, None


def song(d, G, n, limit=60 * 150):
    """{channel: notes}, end frame, loop frame of song n"""
    a = struct.unpack_from('<I', d, G['songs'] + 4 * n)[0] - 0x08000000
    if not 0 < a < len(d) - 64: return None
    m = u16(d, a); q = a + 2; E = {}; end = 0; loop = None
    for c in range(12):
        if m >> c & 1: E[c], e, l = track(d, G, a, u16(d, q), limit); q += 2; end = max(end, e if l is not None or E[c] else 0); loop = l if l is not None and loop is None else loop
    return E, end, loop


def recording(d, G, i):
    """(rate at key 60, looped?, loop start, length, unsigned data)"""
    a = G['pcm'] + struct.unpack_from('<I', d, G['pcm'] + 4 * i)[0]; fl, r, ls, ln = struct.unpack_from('<4I', d, a); return r / 1024, bool(fl & 0x40000000), ls, ln, d[a + 16:a + 16 + ln]
