"""FastTracker 2 XM modules (GoPets: Vacation Island's music) -> alt set (alt.py).

An XM carries its instruments whole: per instrument a 96-note sample map, the samples (8/16-bit delta PCM, loop
start / length / type), each sample's relative note and finetune (its tuning), the volume envelope with sustain
point, and the fadeout. With FT2's linear frequency table a sample plays note C-4 at 8363 * 2^((relnote + fine/128)/12)
Hz, so that is kept as its rate; its root key is the pitch measured at that rate (alt.measure_pitch, XM's C-4 = MIDI 60
as the prior), so MIDI key 60 sounds middle C whatever the module's tuning. The patterns give the notes for listening.
"""
import struct, glob, os, math, collections
import numpy as np

C4_RATE = 8363.0


def parse(path):
    b = open(path, 'rb').read()
    assert b[:17] == b'Extended Module: ', 'not an XM'
    name = b[17:37].split(b'\0')[0].decode('latin-1').strip()
    hsize = struct.unpack_from('<I', b, 60)[0]
    songlen, restart, nch, npat, nins, flags, speed, bpm = struct.unpack_from('<8H', b, 64)
    order = list(b[80:80 + songlen])
    o = 60 + hsize; pats = []
    for _ in range(npat):
        plen, pack, rows, psz = struct.unpack_from('<IBHH', b, o); o += plen
        data = b[o:o + psz]; o += psz; cells = []; i = 0
        for r in range(rows):
            row = []
            for c in range(nch):
                if not psz: row.append((0, 0, 0, 0, 0)); continue
                x = data[i]; i += 1
                if x & 0x80:
                    note = data[i] if x & 1 else 0; i += bool(x & 1)
                    ins = data[i] if x & 2 else 0; i += bool(x & 2)
                    vol = data[i] if x & 4 else 0; i += bool(x & 4)
                    fx = data[i] if x & 8 else 0; i += bool(x & 8)
                    par = data[i] if x & 16 else 0; i += bool(x & 16)
                else:
                    note = x; ins, vol, fx, par = data[i:i + 4]; i += 4
                row.append((note, ins, vol, fx, par))
            cells.append(row)
        pats.append(cells)
    insts = []
    for _ in range(nins):
        isz = struct.unpack_from('<I', b, o)[0]
        iname = b[o + 4:o + 26].split(b'\0')[0].decode('latin-1').strip()
        ns = struct.unpack_from('<H', b, o + 27)[0]
        ins = dict(name=iname, samples=[], keymap=[0] * 96, env=None, fadeout=0)
        if ns:
            shsz = struct.unpack_from('<I', b, o + 29)[0]
            ins['keymap'] = list(b[o + 33:o + 129])
            pts = struct.unpack_from('<24H', b, o + 129)
            nvol = b[o + 225]; vsus, vls, vle = b[o + 227], b[o + 228], b[o + 229]; vtype = b[o + 233]
            ins['fadeout'] = struct.unpack_from('<H', b, o + 239)[0]
            if vtype & 1 and nvol:
                ins['env'] = dict(points=[(pts[2 * k], pts[2 * k + 1]) for k in range(min(12, nvol))],
                                  sustain=vsus if vtype & 2 else None, loop=(vls, vle) if vtype & 4 else None)
            o += isz; hdrs = []
            for s in range(ns):
                ln, ls, ll = struct.unpack_from('<III', b, o)
                vol, fine, typ, pan, rel = b[o + 12], struct.unpack_from('<b', b, o + 13)[0], b[o + 14], b[o + 15], struct.unpack_from('<b', b, o + 16)[0]
                sname = b[o + 18:o + 40].split(b'\0')[0].decode('latin-1').strip()
                hdrs.append(dict(len=ln, ls=ls, ll=ll, vol=vol, fine=fine, typ=typ, pan=pan, rel=rel, name=sname)); o += shsz
            for h in hdrs:
                raw = b[o:o + h['len']]; o += h['len']
                if h['typ'] & 16:
                    x = np.cumsum(np.frombuffer(raw[:len(raw) // 2 * 2], '<i2').astype(np.int64)).astype(np.int16)
                    ls, ll = h['ls'] // 2, h['ll'] // 2
                else:
                    x = (np.cumsum(np.frombuffer(raw, np.int8).astype(np.int64)).astype(np.int8).astype(np.int16) << 8)
                    ls, ll = h['ls'], h['ll']
                # a loop starting past the sample's end is switched off by XM players (some converters write one)
                loop = (ls, min(ls + ll, len(x))) if (h['typ'] & 3) and ll > 2 and 0 <= ls < len(x) - 2 else None
                if loop and (h['typ'] & 3) == 2:              # ping-pong loop: unfold it so a forward loop sounds the same
                    seg = x[ls:ls + ll]; x = np.concatenate([x[:ls + ll], seg[::-1][1:-1]]); loop = (ls, len(x))
                elif loop: x = x[:ls + ll]
                ins['samples'].append(dict(pcm=x, loop=loop, vol=h['vol'], fine=h['fine'], rel=h['rel'], pan=h['pan'], name=h['name']))
        else:
            o += isz
        insts.append(ins)
    return dict(name=name, nch=nch, order=order, restart=restart, speed=speed, bpm=bpm, patterns=pats, instruments=insts)


def env_of(ins, bpm=125):
    """XM volume envelope -> attack / decay / sustain / release (seconds, cB)"""
    tick = 2.5 / max(32, bpm)
    e = ins.get('env')
    rel = (65536 / ins['fadeout'] * tick) if ins.get('fadeout') else 0.08
    if not e or not e['points']:
        return dict(attack=0.002, decay=20.0, sustain_cb=0, release=min(5.0, max(0.02, rel)))
    pts = e['points']; ys = [max(1e-3, y / 64.0) for _, y in pts]
    pk = int(np.argmax(ys)); attack = pts[pk][0] * tick
    si = e['sustain'] if e['sustain'] is not None and e['sustain'] < len(pts) else len(pts) - 1
    sus = ys[si] / ys[pk]
    decay = max(0.01, (pts[si][0] - pts[pk][0]) * tick) if si > pk else 20.0
    if e['sustain'] is None:                                   # no sustain: the envelope runs out; to silence at its end
        if ys[-1] < 0.05: sus = 1e-3; decay = max(0.01, (pts[-1][0] - pts[pk][0]) * tick) * 2
    if e['sustain'] is not None and si < len(pts) - 1:
        rel = max(rel if ins.get('fadeout') else 0, (pts[-1][0] - pts[si][0]) * tick)
    return dict(attack=max(0.001, attack), decay=decay, sustain_cb=min(1440, -200 * math.log10(max(1e-3, sus))),
                release=min(8.0, max(0.02, rel)))


def song_notes(m):
    """note events of a module's song order: (t, channel, xm note 1-96, instrument, volume 0-64, duration)"""
    speed, bpm = m['speed'] or 6, m['bpm'] or 125; t = 0.0; ev = []; live = {}
    seen = set()
    for oi, pi in enumerate(m['order']):
        if pi >= len(m['patterns']) or (oi, pi) in seen: continue
        seen.add((oi, pi))
        for row in m['patterns'][pi]:
            for c, (note, ins, vol, fx, par) in enumerate(row):
                if fx == 0x0F and par:
                    if par < 32: speed = par
                    else: bpm = par
            rowdur = speed * 2.5 / bpm
            for c, (note, ins, vol, fx, par) in enumerate(row):
                if note == 97 or (note and note < 97):
                    if c in live:
                        e = live.pop(c); e[5] = t - e[0]
                if note and note < 97:
                    insn = ins or (ev[-1][3] if ev else 1)
                    v = vol - 0x10 if 0x10 <= vol <= 0x50 else 64
                    e = [t, c, note, insn, v, None]; ev.append(e); live[c] = e
                elif ins and c in live and 0x10 <= vol <= 0x50: pass
            t += rowdur
    for e in live.values(): e[5] = t - e[0]
    bpm = 6.0 / max(1, m['speed'] or 6) * (m['bpm'] or 125)          # 4 rows a beat at speed 6
    while bpm > 190: bpm /= 2
    while bpm < 70: bpm *= 2
    return ev, t, bpm


def alt_from_xm(set_dir):
    """every .xm of a set -> (alt meta, samples). Instruments are shared between modules when their samples are equal."""
    import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import alt
    files = sorted(glob.glob(os.path.join(set_dir, '**', '*.xm'), recursive=True))
    samples = {}; smeta = {}; sig = {}; instruments = []; tracks = []; isig = {}
    for f in files:
        m = parse(f); local = {}
        for ii, ins in enumerate(m['instruments']):
            if not ins['samples']: continue
            zones = []; unp = 0
            for si, s in enumerate(ins['samples']):
                if len(s['pcm']) < 16: continue
                k = (len(s['pcm']), int(np.abs(s['pcm'][:4096].astype(np.int64)).sum()), s['rel'], s['fine'])
                if k not in sig:
                    rate = C4_RATE * 2 ** ((s['rel'] + s['fine'] / 128.0) / 12)
                    root, inf = alt.measure_pitch(s['pcm'], rate, s['loop'][0] if s['loop'] else None, prior=60.0)
                    sid = len(samples); samples[sid] = s['pcm']
                    smeta[str(sid)] = dict(rate=int(round(rate)), loop=s['loop'][0] if s['loop'] else None, fmt='pcm16' if s['pcm'].dtype == np.int16 else 'pcm8',
                                           root=root, pitch=inf, name=s['name'])
                    sig[k] = sid
                sid = sig[k]; root = smeta[str(sid)]['root']
                keys = [n for n in range(96) if ins['keymap'][n] == si]
                if not keys: continue
                unp += root is None
                # XM note n (0-based, C-4 = 48) plays this sample at rate * 2^((n-48)/12): sounding MIDI key = root + n - 48
                off = (root if root is not None else 60.0) - 48
                zones.append(dict(s=sid, lo=max(0, int(round(min(keys) + off))), hi=min(127, int(round(max(keys) + off))),
                                  root=root if root is not None else 60.0, pan=round(s['pan'] / 2), off=off))
            if not zones: continue
            kind = 'drum' if unp == len(zones) else 'mel'
            env = env_of(ins, 125)          # one tick rate for all modules: the same instrument everywhere
            k = (kind, tuple((z['s'], z['lo'], z['hi']) for z in zones), tuple(sorted(env.items())))
            if k in isig: local[ii + 1] = isig[k]; continue           # the same instrument in another module
            if kind == 'drum':
                for zi, z in enumerate(zones): z['key'] = 60 + zi; z['root'] = 60.0 + zi
            local[ii + 1] = isig[k] = len(instruments)
            instruments.append(dict(id=len(instruments), name=(ins['name'] or f'xm{ii}')[:20], kind=kind, zones=zones, env=env))
        ev, total, bpm = song_notes(m)
        notes = []
        for t, c, note, insn, v, dur in ev:
            if insn not in local: continue
            I = instruments[local[insn]]; n0 = note - 1
            if I['kind'] == 'drum':
                key = I['zones'][0]['key']
                for z in I['zones']:
                    if z.get('lo', 0) <= n0 + z['off'] <= z.get('hi', 127): key = z['key']; break
            else:
                z = next((z for z in I['zones'] if z['lo'] <= n0 + z['off'] <= z['hi']), I['zones'][0])
                key = n0 + z['off']
            notes.append(dict(t=round(t, 4), dur=round(max(0.03, dur or 0.25), 4), key=float(key), vel=int(round(127 * (v / 64) ** 0.6)) if v else 1,
                              inst=I['id'], ch=c))
        bt, ph = alt.estimate_beat([n['t'] for n in notes]) if notes else (bpm, 0.0)
        tracks.append(dict(title=m['name'] or os.path.splitext(os.path.basename(f))[0], file=os.path.relpath(f, set_dir),
                           length=round(total, 1), bpm=round(bpm, 1), beat0=0.0, notes=notes))
    return dict(source='xm', title='', samples=smeta, instruments=instruments, tracks=tracks), samples
