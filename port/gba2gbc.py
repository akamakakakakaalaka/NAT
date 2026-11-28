#!/usr/bin/env python3
"""Arrange Natsume GBA-driver songs for the 2001 Natsume GBC driver (Medarot 4/5, Action Man, Time Force).

usage: gba2gbc.py <gba rom> <bgm table> <songs> <host.gbs> <out.gbs> [--title T] [--json out.json]

The two drivers share one bytecode, so PSG parts carry over note for note (keys -36, 16-bit
addresses, same envelopes, vibrato, duty and channel options). What the Game Boy lacks is the GBA's
two PCM channels, so each song is reduced the way Natsume's own GBC songs are laid out:
  square 1, square 2  the two GBA square parts; a melodic PCM part (usually the lead) takes over one
                      square (the one it costs least), and that square's own part plays in its gaps
  wave                the GBA wave part (wave levels remapped to the GBC driver's 3 steps)
  noise               every drum-kit part, played on the host game's own GBC noise kit
"""
import argparse, json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import natsume_seq as NS
from gbc_build import GBS, header

# GM drum key (GBA kit) -> Medarot 5 GBC noise kit entry (None = silent on the GBA too)
KIT = {35: 0, 36: 0, 37: None, 38: 3, 39: None, 40: 5, 41: 1, 42: 9, 43: 1, 44: 7, 45: 1, 46: 12,
       47: 1, 48: 1, 49: None, 50: 1}
KIT_LEN = {0: 9, 1: 11, 3: 13, 5: 15, 7: 4, 9: 7, 12: 26}       # measured script lengths (frames)
KIT_PRIO = {0: 3, 3: 3, 5: 3, 1: 2, 12: 1, 9: 1, 7: 1}
# GBA wave level -> step (L>>2: 25/50/75/100 %) -> GBC wave level (1 25 %, 2 50 %, 3 100 %)
WAVE_STEP_TO_GBC = [1, 2, 3, 3]
LEAD_ENV = (0x11, 0x13, 0x03, 0x12)                                 # the house envelope (Medarot 5 leads)
DECAY_ENV = (0x00, 0x00, 0xFF, 0x5F)                                # whole-note release: piano / bell instruments


def instrument_style(rom, ins_table, ins, cache={}):
    """duty and envelope for a GBA PCM instrument re-voiced on a square: bright (spectral centroid
    above 2.5 kHz) -> 25 % duty, else 50 %; a sample that decays (no loop, or a loop well below its
    attack level) gets a whole-note release."""
    import numpy as np
    if (ins_table, ins) in cache: return cache[(ins_table, ins)]
    B = 0x08000000
    p = struct.unpack('<I', rom[ins_table + 4 * ins - B:ins_table + 4 * ins - B + 4])[0]
    sz, rate, fine, root, lf, ls = struct.unpack('<IHBBII', rom[p - B:p - B + 16])
    x = np.frombuffer(rom[p - B + 16:p - B + 16 + sz], dtype=np.int8).astype(float)
    seg = x[:4096]
    F = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))); fr = np.fft.rfftfreq(len(seg), 1.0 / rate)
    cen = float((F * fr).sum() / (F.sum() + 1e-9))
    head = np.sqrt(np.mean(x[:rate // 10] ** 2) + 1e-9)
    tail = np.sqrt(np.mean(x[ls:] ** 2) + 1e-9) if lf and len(x) > ls else 0.0
    decays = (not lf) or tail < 0.5 * head
    st = dict(duty=1 if cen > 2500 else 2, env=DECAY_ENV if decays else LEAD_ENV)
    cache[(ins_table, ins)] = st
    return st


def notes_of(seq, start, stop):
    """notes in [start, stop); a track that loops sooner than the song repeats its own loop body."""
    out = []
    body = [e for e in seq.events if e[0] == 'note']
    shift, period = 0, None
    if seq.loop_frame is not None and seq.end_frame > seq.loop_frame:
        period = seq.end_frame - seq.loop_frame
    while True:
        for e in body:
            if shift and e[1] < seq.loop_frame: continue
            f0 = e[1] + shift
            if f0 >= stop: break
            if f0 < start: continue
            out.append(dict(f0=f0, f1=min(f0 + e[2], stop), key=e[3], st=e[4]))
        if period is None or seq.end_frame + shift >= stop: break
        shift += period
    return out


def merge(lead, back, resume=4):
    """one channel: `lead` notes win; `back` notes are cut by them and come back afterwards."""
    import heapq
    q = [(n['f0'], 0, i, n) for i, n in enumerate(lead)] + [(n['f0'], 1, len(lead) + i, n) for i, n in enumerate(back)]
    heapq.heapify(q); seq = len(q)
    out = []
    while q:
        f0, pri, _, n = heapq.heappop(q)
        if n['f1'] <= n['f0']: continue
        if out and out[-1]['f1'] > n['f0']:
            cur = out[-1]
            if pri == 0 or cur['pri'] == 1 and n['f0'] > cur['f0']:     # lead wins; a newer back note replaces an older one
                end = cur['f1']; cur['f1'] = n['f0']
                if cur['f1'] <= cur['f0']: out.pop()
                if cur['pri'] == 1 and pri == 0 and end - n['f1'] >= resume:
                    r = dict(cur); r['f0'] = n['f1']; r['f1'] = end
                    heapq.heappush(q, (r['f0'], 1, seq, r)); seq += 1
                m = dict(n); m['pri'] = pri; out.append(m)
            elif pri == 1 and n['f1'] - cur['f1'] >= resume:
                r = dict(n); r['f0'] = cur['f1']
                heapq.heappush(q, (r['f0'], 1, seq, r)); seq += 1
        else:
            m = dict(n); m['pri'] = pri; out.append(m)
    return out


def drums(parts):
    """all drum notes on the noise channel: kick/snare beat toms beat hats while their sound lasts."""
    ev = []
    for p in parts:
        for n in p:
            k = KIT.get(n['key'] + n['st']['transpose'])
            if k is None: continue
            ev.append(dict(n, kit=k))
    ev.sort(key=lambda n: (n['f0'], -KIT_PRIO[n['kit']]))
    out = []
    for n in ev:
        if out and out[-1]['f0'] == n['f0']: continue          # same frame: the higher priority is already in
        if out and out[-1]['f0'] + KIT_LEN[out[-1]['kit']] > n['f0'] and KIT_PRIO[out[-1]['kit']] > KIT_PRIO[n['kit']]:
            continue
        if out and out[-1]['f1'] > n['f0']: out[-1]['f1'] = n['f0']
        out.append(n)
    return out


class Track:
    def __init__(self): self.b = bytearray(); self.state = {}
    def set(self, k, blob):
        if self.state.get(k) != blob: self.b += blob; self.state[k] = blob
    def rest(self, f):
        while f > 0:
            c = min(256, f); self.b += bytes([0x80, c - 1]); f -= c
    def note(self, key, f):
        while f > 0:
            c = min(256, f); self.b += bytes([max(0, min(0x7F, key)), c - 1]); f -= c
            if f > 0: self.rest(f); f = 0


def emit(notes, kind, loop, end, lead_style=None):
    """GBC bytecode for one channel; returns (bytes, loop offset or None)."""
    tk = Track()
    pos, loop_off = 0, None
    def mark():
        nonlocal pos, loop_off
        tk.rest(loop - pos); pos = loop; loop_off = len(tk.b); tk.state = {}
    for n in sorted(notes, key=lambda n: n['f0']):
        f0, f1 = max(n['f0'], pos), n['f1']
        if f1 <= f0: continue
        if loop is not None and loop_off is None and f0 >= loop: mark()
        if loop is not None and loop_off is None and f0 < loop < f1: f1 = loop
        tk.rest(f0 - pos)
        st = n['st']
        key = n['key'] + st['transpose']
        if kind == 'noise':
            tk.note(n['kit'], f1 - f0)
        else:
            if n.get('pri') == 0 and lead_style:                  # PCM lead re-voiced on a square
                ist = lead_style['ins'](st['ins'])
                tk.set('duty', bytes([0xE4 + ist['duty']]))
                tk.set('env', bytes([0xFB, *ist['env']])); tk.set('envon', b'')
                tk.set('opt', bytes([0xE9, lead_style['opt']]))
                v = st['vib'] if st['vib'] != (0, 0) else lead_style['vib']
                tk.set('vib', bytes([0xF9, *v]))
                tk.set('fine', bytes([0xF8, 0]))
                tk.set('lvl', bytes([0xD0 | lead_style['level']]))
            else:
                if kind == 'square':
                    tk.set('duty', bytes([0xE4 + st['duty']]))
                    tk.set('lvl', bytes([0xD0 | st['level']]))
                else:
                    tk.set('wave', b'\xE3\x00')
                    tk.set('lvl', bytes([0xD0 | WAVE_STEP_TO_GBC[st['level'] >> 2]]))
                if st['env']:
                    env = st['env']
                    if kind == 'wave':   # GBA wave volume ignores the level's low bits, so its release never sounds
                        env = (env[0], env[1], 1, 0)
                    tk.set('env', bytes([0xFB, *env]))
                tk.set('envon', b'' if st['envon'] else b'\xFC')      # GBA FD (off) = GBC FC
                if st['envon'] and tk.state.get('envon') == b'\xFC': tk.set('envon', b'\xFD')
                tk.set('opt', bytes([0xE9, st['opt']]))
                tk.set('vib', bytes([0xF9, *st['vib']]))
                tk.set('fine', bytes([0xF8, st['fine']]))
            tk.note(key - 36, f1 - f0)
        pos = f1
    if loop is not None:
        if loop_off is None: mark()
        tk.rest(end - pos)
        return bytes(tk.b), loop_off
    tk.rest(end - pos); tk.b += b'\xFF'
    return bytes(tk.b), None


def arrange(rom, table, n, ins_table=None):
    R = NS.gba_reader(rom)
    s = NS.gba_song(rom, table, n)
    seqs = {sl: NS.Seq(R, p) for sl, p in s['ptrs'].items()}
    # the song's loop: the most common (loop, end) among tracks with notes
    le = [(q.loop_frame, q.end_frame) for q in seqs.values() if any(e[0] == 'note' for e in q.events)]
    loop, end = max(set(le), key=le.count)
    def part(sl, mode):
        q = seqs.get(sl)
        if not q: return []
        return [x for x in notes_of(q, 0, end) if (x['st']['mode'] == 2) == (mode == 'drum')]
    sq = {0: part(0, 'mel'), 1: part(1, 'mel')}
    wave = part(2, 'mel')
    drum_parts = [part(sl, 'drum') for sl in seqs]
    pcm = [part(sl, 'mel') for sl in seqs if sl >= 8]
    pcm = sorted([p for p in pcm if p], key=lambda p: -sum(x['f1'] - x['f0'] for x in p))
    info = dict(song=n, loop=loop, end=end, pcm_parts=len(pcm))
    def overlap(a, b):
        t = 0; j = 0; b = sorted(b, key=lambda x: x['f0'])
        for x in a:
            for y in b:
                if y['f0'] >= x['f1']: break
                if y['f1'] > x['f0']: t += min(x['f1'], y['f1']) - max(x['f0'], y['f0'])
        return t
    lead_on = {}
    if len(pcm) >= 1:
        cost = {c: overlap(sq[c], pcm[0]) for c in (0, 1)}
        c = min(cost, key=cost.get) if sq[0] or sq[1] else 0
        lead_on[c] = pcm[0]
        if len(pcm) >= 2: lead_on[1 - c] = pcm[1]
    out = {}
    levels = [x['st']['level'] for c in (0, 1) for x in sq[c]] or [10]
    for c in (0, 1):
        if c in lead_on:
            back = sq[c]
            ref = back or sq[1 - c]
            style = dict(duty=2, opt=(ref[0]['st']['opt'] if ref else 0x0F),
                         vib=(ref[0]['st']['vib'] if ref else (0x13, 0x42)),
                         level=min(15, max(levels) + 2),
                         ins=(lambda i: instrument_style(rom, ins_table, i)) if ins_table else (lambda i: dict(duty=2, env=LEAD_ENV)))
            notes = merge(lead_on[c], back)
            out[c] = emit(notes, 'square', loop, end, style)
            info[f'square{c + 1}'] = f'PCM lead + GBA square {c + 1}'
        elif sq[c]:
            out[c] = emit(sq[c], 'square', loop, end)
            info[f'square{c + 1}'] = f'GBA square {c + 1}'
    if wave: out[2] = emit(wave, 'wave', loop, end)
    dn = drums(drum_parts)
    if dn: out[3] = emit(dn, 'noise', loop, end)
    return out, info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('rom'); ap.add_argument('table'); ap.add_argument('songs'); ap.add_argument('host'); ap.add_argument('out')
    ap.add_argument('--title', default='GBC arrangement'); ap.add_argument('--author', default='')
    ap.add_argument('--copyright', default=''); ap.add_argument('--json')
    ap.add_argument('--instruments', help='GBA PCM instrument table (for duty/envelope of re-voiced parts)')
    a = ap.parse_args()
    rom = open(a.rom, 'rb').read()
    table = int(a.table, 0); songs = [int(x, 0) for x in a.songs.split(',')]
    g = GBS(a.host)
    g.new_bank(); infos = []
    for k, n in enumerate(songs, 1):
        tracks, info = arrange(rom, table, n, int(a.instruments, 0) if a.instruments else None)
        size = sum(len(b) + 3 for b, _ in tracks.values())
        if size > g.bank_room(): g.new_bank()
        bank = len(g.img) // 0x4000 + len(g.banks) - 1
        ptrs = []
        for c in sorted(tracks):
            data, loff = tracks[c]
            a0 = 0x4000 + len(g.banks[-1])
            if loff is not None: data = data + b'\xF4' + struct.pack('<H', a0 + loff)
            ptrs.append(g.add_bank(data))
        h = g.add_low(header(sorted(tracks), 0xA0, bank, ptrs))
        g.set_song(k, h)
        info.update(gbs_song=k, bank=bank, bytes=size, channels=sorted(tracks)); infos.append(info)
        print(json.dumps(info))
    g.write(a.out, len(songs), a.title, a.author, a.copyright)
    if a.json: json.dump(infos, open(a.json, 'w'), indent=1)


if __name__ == '__main__':
    main()
