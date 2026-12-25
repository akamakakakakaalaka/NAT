"""Reader for the Ochiai GBA sound driver (Magical Houshin, Robot Poncots 2, Super Robot Taisen A/R/D/J,
Blender Bros., Doubutsu-jima no Chobigurumi).

Sound archive: chunks of [u32 size][data], in order BGM, SE, waves, macros 0, macros 1, samples 0, samples 1.
BGM/SE: songs back to back, each [u16 size][6 x u16 track offset][track data], ended by u16 0.
Tracks: 0 square 1, 1 square 2, 2 wave, 3 noise, 4 PCM A (FIFO A), 5 PCM B (FIFO B).
Samples: [u32 size incl. header][u16 rate Hz][signed 8-bit data], ended by u32 0.

Track bytes (low nibble n, high nibble L):
  L<=C, n<=B   note: pitch class n in the current octave, length 384/LEN[L] ticks
  L<=C, n=C    same note again (re-attack)      L<=C, n=D   rest
  then D1 = dotted (+half), D4 + note of the same pitch = tie
  frames = ticks * 37 / tempo (accumulated)
Commands (argument bytes in brackets):
  2F[1] square duty (0-3; cancels DE)     4F[1] octave        6F / 7E octave up / down
  5E[1] volume: squares/noise 0-15, wave 1-4 (25-100 %, 5+ mutes), PCM 0/1 (50 / 100 %)
  5F / 6E volume +1 / -1                  F1[1] volume += signed (the echo idiom: F1 FE ... F1 02)
  7F[1] tempo (all tracks; frames = ticks * 37 / tempo)
  BF loop point (FF at the end jumps back; FF with no loop point stops the track)
  D0[2] pan: high byte of SOUNDCNT_L (PSG, masks EE/DD/BB/77) or SOUNDCNT_H (FIFO, masks FC/CF)
        &= m, |= v
  D2[5] volume envelope a b c d e (percent levels, frames): a% -> b% over d frames, -> c% over e,
        then holds c%. d must not be 0 (the driver divides by it). D3 off
  D4 slur (no re-attack; a following note of the same pitch is a tie)
  D5[1] detune: signed, added to the frequency register (PSG) or in 1 % steps (PCM)
  D6 repeat start / D7[1] repeat end (count), nestable
  DA[1] wave select (16-byte waves from the wave chunk; bit 7 = wave RAM bank)
  DB[1] macro select (noise: per-frame NR43 bytes, FE xx = NR42 + trigger, FD n hold, FF end)
  DC[1] / DD[1] PCM sample select (bank of the channel; PCM note index 24 = the sample's own rate,
        rate * (1000 + table[k]) / 1000, k 0-49 usable)
  DE[3] duty switch: start duty b, after a frames duty c (Magical Houshin's "pluck": 02 02 01)
  DF[3] vibrato: delay frames, depth, speed (DF 14 0E 03 subtle/delayed, DF 00 07 0D wide/fast). E0 off
  E2[5] pitch envelope, same shape as D2 with signed register offsets (E2 E8 00 00 18 00 = scoop). E3 off
  E4[1] / E9[1] transpose (signed semitones)   E5[1] E9 per-channel parameters
  E7[3] PCM window in percent of the sample: start, end, loop-back (all 0 = play once)
  9F[1] AE[1] EC[1] per-channel parameters (always 00 in Magical Houshin)
  E1 (no argument) used only by Super Robot Taisen A/R/J and Dino Device; 2E[1] and EA[1] by Super Robot Taisen R/D/J
  EE / EF transpose +1 / -1 (added to E4: a figure repeated with EE EE in the loop climbs by two semitones a pass)
  0E[1] 1F[1] 3E[1] 8E[1] 8F[1] 9E[1] sweep and other rare channel parameters, E6[2] PCM detune (signed 16 bit), EB (no argument) before a new wave
  The octave stops at 0: octave down below it changes nothing. Of two tempo commands on one tick the last one counts.
PSG pitch: square note index i sounds at MIDI 36 + i, the wave channel an octave lower.
"""
import struct

LEN = [1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64, 128]
ARGS = {0x0E: 1, 0x1F: 1, 0x3E: 1, 0x8E: 1, 0x8F: 1, 0x9E: 1, 0xE6: 2, 0xEB: 0, 0xEE: 0, 0xEF: 0,
        0x2E: 1, 0x2F: 1, 0x4F: 1, 0x5E: 1, 0x5F: 0, 0x6E: 0, 0x6F: 0, 0x7E: 0, 0x7F: 1, 0x9F: 1, 0xAE: 1, 0xBF: 0,
        0xD0: 2, 0xD1: 0, 0xD2: 5, 0xD3: 0, 0xD4: 0, 0xD5: 1, 0xD6: 0, 0xD7: 1, 0xDA: 1, 0xDB: 1, 0xDC: 1,
        0xDD: 1, 0xDE: 3, 0xDF: 3, 0xE0: 0, 0xE1: 0, 0xE2: 5, 0xE3: 0, 0xE4: 1, 0xE5: 1, 0xE7: 3, 0xE8: 1, 0xE9: 1,
        0xEA: 1, 0xEC: 1, 0xF1: 1, 0xFF: 0}
NAMES = {0x4F: 'oct', 0x5E: 'vol', 0x5F: 'vol+', 0x6E: 'vol-', 0x6F: 'oct+', 0x7E: 'oct-', 0x7F: 'tempo',
         0xBF: 'loop', 0xD0: 'pan', 0xD2: 'env', 0xD3: 'env_off', 0xD4: 'slur', 0xD5: 'detune', 0xD6: 'rep',
         0xD7: 'rep_end', 0xDA: 'wave', 0xDB: 'macro', 0xDC: 'sample', 0xDD: 'sample', 0xDE: 'vib',
         0xF1: 'vol_rel', 0xFF: 'end'}


def is_note(b):
    return (b >> 4) <= 0xC and (b & 15) <= 0xD


def archive(rom, base, addr):
    """chunks of the sound archive at addr (GBA address)."""
    o = addr - base; out = []
    for _ in range(7):
        sz = struct.unpack('<I', rom[o:o + 4])[0]
        out.append((o + 4, sz)); o += 4 + (sz & ~3)
    return out


def songs(rom, off):
    out = []
    while True:
        sz = struct.unpack('<H', rom[off:off + 2])[0]
        if sz == 0: return out
        out.append(off); off += sz & ~1


def tokens(data, start, end=None):
    """linear token list of one track: (pos, byte, args)."""
    p = start; out = []
    while p < len(data) and (end is None or p < end):
        b = data[p]
        if is_note(b):
            out.append((p, b, ())); p += 1; continue
        n = ARGS.get(b)
        if n is None:
            out.append((p, b, ('?',))); p += 1; continue
        out.append((p, b, tuple(data[p + 1:p + 1 + n]))); p += 1 + n
        if b == 0xFF: break
    return out


def song_tracks(rom, off):
    sz = struct.unpack('<H', rom[off:off + 2])[0]
    offs = struct.unpack('<6H', rom[off + 2:off + 14])
    ends = list(offs[1:]) + [sz]
    return [tokens(rom, off + a, off + b) for a, b in zip(offs, ends)]
