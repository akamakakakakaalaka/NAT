"""Brownie Brown's GBA sound driver (Magical Vacation, Sword of Mana): songs, instruments and recordings, read out of the program image.

Song: entries of (u32 channel, u32 data, u32 table of phrases), ended by FF. Channels 0-3 are the squares, the wave and the noise, 4-7 the same for effects, the rest play recordings (Magical Vacation: 8 left and 9 right, straight to the two sound streams, each at the rate of its note; Sword of Mana: 8-12, mixed at 16 kHz). One tick a frame, no tempo: the note lengths are the tempo.
  00-7F  note (0 = C2 on the squares), the envelope starts again     80-DF  length in frames, from a table
  F0 envelope   F1 duty (squares) / length register   F2 volume (squares, wave, noise: what is taken off the envelope byte)   F3 transpose   F4 n .. F5 repeat n times   F6 call a phrase, F7 return   F8 jump   F9 fine tuning   FC wave   FD pan
  E1 recording (Magical Vacation) or set of recordings (Sword of Mana)   EC cut the note, EA pan of a recording, EE row of the length table, E0 change the envelope under the sounding note (Sword of Mana)   ED silence   FE hold   FF end
Envelope: steps of (frames until the next step, 0 = stay; value). For the squares and the noise the value is the hardware's own envelope byte, for the wave its level register. For recordings a step holds its slope too: Magical Vacation (frames, frames per change << 4 | down << 3 | change, level), Sword of Mana (frames, down << 7 | change a frame, level).
Recording: u32 start, end, loop start (= end: none), signed 8-bit. Magical Vacation gives it a timer value for every note and twelfth of one. Sword of Mana's sets hold twelve recordings, one for each semitone, played at 16384 Hz in the octave of note 36 and at a half, a quarter and an eighth of that in the octaves below."""
import struct
GAMES = {'AMVJ': dict(name='Magical Vacation', songs=0x5d2dc, lens=0x5ce80, env=0x5cee0, pcm=0x6c988, timer=0x5b6b4, rec=0x2000ef0, som=False), 'AVSE': dict(name='Sword of Mana', songs=0xa2ffc, lens=0xa2800, env=0xa2980, pcm=0xc2ee8, rec=0x3002acc, mix=0x3002e0c, som=True)}
u32 = lambda d, o: struct.unpack_from('<I', d, o)[0]
at = lambda d, o: u32(d, o) - 0x08000000


def envelope(d, G, i, c, tail=None):
    """the steps of envelope i as channel c reads them"""
    p = at(d, G['env'] + 4 * i); out = []; w = 3 if c >= 8 else 2
    if not 0 < p < len(d) - 64: return ()
    while len(out) < 64:
        s = tuple(d[p:p + w]); out.append(s); p += w
        if not s[0]: break
    return tuple(out)


def recording(d, G, i, semi=0):
    """(start, end, loop start) of recording i, or of the one for a semitone of set i"""
    a = at(d, G['pcm'] + 4 * i)
    if G['som']: a = at(d, a + 4 * semi) if 0 < a < len(d) - 64 else 0
    if not 0 < a < len(d) - 12: return None
    s, e, l = (x - 0x08000000 for x in struct.unpack_from('<3I', d, a)); return (s, e, l) if 0 < s < e <= len(d) and s <= l <= e else None


def track(d, G, c, p, calls, limit):
    """(notes, end frame, frame of the loop's start or None)"""
    f = 0; N = []; live = None; seen = {}; L = 1; S = dict(env=0, duty=0, vol=0, tr=0, fine=0, pan=None, rec=None, wave=None); row = 0; ls = 0; cnt = 0; ret = 0; steps = 0; som = G['som']
    def stop(why=None):
        nonlocal live
        if live is not None: live['len'] = f - live['f']; live['cut'] = why; live = None
    while f < limit and steps < 200000:
        steps += 1; seen.setdefault((p, ret), f); b = d[p]; p += 1
        if b < 0x80:
            stop(); k = b + S['tr'] & 127; live = dict(f=f, key=k, L0=L, len=0, rel=None, cut=None, **S); N.append(live); f += L
        elif b < 0xe0: L = d[G['lens'] + (b & 127) + 16 * row]
        elif b == 0xff: stop('end'); return N, f, None
        elif b == 0xfe: f += L
        elif b in (0xec, 0xed): stop('cut'); f += L
        elif b == 0xf0: S['env'] = d[p]; p += 1
        elif b == 0xf1: S['duty'] = d[p]; p += 1
        elif b == 0xf2: S['vol'] = d[p]; p += 1
        elif b == 0xf3: S['tr'] = d[p] - 256 * (d[p] > 127); p += 1
        elif b == 0xf4: cnt = d[p]; p += 1; ls = p
        elif b == 0xf5:
            cnt = cnt - 1 & 255
            if cnt: p = ls
        elif b == 0xf6: ret = p + 1; p = at(d, calls + 4 * d[p])
        elif b == 0xf7: p = ret; ret = 0
        elif b == 0xf8:
            p = at(d, calls + 4 * d[p])
            if (p, ret) in seen and seen[p, ret] < f: stop('loop'); return N, f, seen[p, ret]
        elif b == 0xf9: S['fine'] = d[p]; p += 1
        elif b == 0xfa and not som: p += 1
        elif b == 0xfb and not som: pass
        elif b == 0xfc: S['wave'] = d[p]; p += 1
        elif b in (0xfd, 0xea): S['pan'] = d[p]; p += 1
        elif b == 0xe1: S['rec'] = d[p]; p += 1
        elif b == 0xe0 and som:
            if live is not None and live['rel'] is None: live['rel'] = (f - live['f'], d[p])
            p += 1; f += L
        elif b == 0xe2 and som: p += 1
        elif b == 0xe3 and som: stop('end'); return N, f, None
        elif b == 0xee and som: row = d[p]; p += 1
        else: raise ValueError('command %02x at %x' % (b, p - 1))
    stop('end'); return N, f, None


def song(d, G, n, limit=60 * 150):
    """{channel: notes}, end frame, loop frame of song n"""
    a = at(d, G['songs'] + 4 * n)
    if not 0 < a < len(d) - 64: return None
    E = {}; end = 0; loop = None
    while u32(d, a) != 255 and u32(d, a) < 16:
        c = u32(d, a); q, e, l = track(d, G, c, at(d, a + 4), at(d, a + 8), limit); E[c] = q; a += 12
        if q: end = max(end, e); loop = l if l is not None and loop is None else loop
    return E, end, loop
