"""Arrange a General MIDI / GS / XG file the way the KCE Osaka-variant games arrange their music, for KCEO_GM.sf2.
The rules come from analyze.py's measurements of the games (pooled):
  - voices: the games mix at most 6 PCM voices plus the PSG (2 pulse, wave, noise); notes are given voices by role
    priority (drums > bass > lead > harmony), with the PSG taking the roles the games give it (e.g. bass on the
    wave channel when the games put bass there), and what has no voice is dropped;
  - time: every event on the engines' 59.73 Hz frame grid;
  - mix: no reverb or chorus (the games are dry), pan width and velocity range scaled to the games' measurements;
  - sounds: GS/XG bank selects resolve on the soundfont's GM/GS/XG slots (mapped from ColomboGMGS2 / Bill90's); PSG
    roles use the games' own PSG presets; drum parts use the soundfont's kits.
usage: arrange_midi.py <in.mid> <out.mid> <analysis.json> <KCEO_GM.json> [--report]"""
import sys, os, json, math, collections
import numpy as np, mido
FPS = 59.7275


def style(analysis, meta):
    """pooled KCEO patterns -> arrangement parameters"""
    role = collections.defaultdict(lambda: collections.defaultdict(float)); n = 0
    pcm_v = []; stereo = []; pan = []
    for g, r in analysis.items():
        if r['songs'] < 3: continue
        for rr, d in r['role_by_channel'].items():
            for c, v in d.items(): role[rr][c] += v * r['songs']
        n += r['songs']; pcm_v.append(r['pcm_voices_med']); stereo.append(r['stereo_notes']); pan.append(r['pan_spread'])
    share = {rr: {c: v / sum(d.values()) for c, v in d.items()} for rr, d in role.items()}
    # the most used PSG presets of the games (per-game banks)
    psg = collections.Counter()
    for i, x in enumerate(meta['instruments']):
        if x['kind'] in ('pulse', 'wave') and x['slot']: psg[(x['kind'], i)] += x['notes']
    best = {}
    for (k, i), c in psg.most_common():
        best.setdefault(k, meta['instruments'][i]['slot'])
    return dict(share=share, pcm_voices=6,
                pan_scale=float(min(1.0, (np.mean(pan) if pan else 0.3) / 0.35)), psg_slot=best)


def load(path):
    mf = mido.MidiFile(path, clip=True)
    tpq = mf.ticks_per_beat; events = []
    for ti, tr in enumerate(mf.tracks):
        t = 0
        for m in tr:
            t += m.time; events.append((t, ti, m))
    events.sort(key=lambda e: (e[0], e[1]))
    tempo = 500000; last_t = 0; sec = 0.0; out = []
    for t, ti, m in events:
        sec += (t - last_t) * tempo / 1e6 / tpq; last_t = t
        if m.type == 'set_tempo': tempo = m.tempo
        out.append((sec, m))
    return out


def parse(events):
    ch = collections.defaultdict(lambda: dict(msb=0, lsb=0, prog=0, vol=100, expr=127, pan=64, sus=False, drum=False))
    for c in range(16): ch[c]['drum'] = c == 9
    notes = []; on = {}; other = []; held = collections.defaultdict(list)
    for t, m in events:
        if m.type == 'sysex':
            d = m.data
            if len(d) >= 8 and d[:4] == (0x41, 0x10, 0x42, 0x12) and d[4] == 0x40 and (d[5] & 0xF0) == 0x10 and d[6] == 0x15:
                part = d[5] & 0x0F; c = 9 if part == 0 else (part - 1 if part <= 9 else part)
                ch[c]['drum'] = d[7] != 0                       # GS "use for rhythm part"
            continue
        if not hasattr(m, 'channel'): continue
        c = m.channel; s = ch[c]
        if m.type == 'control_change':
            if m.control == 0:
                s['msb'] = m.value
                if m.value in (126, 127): s['drum'] = True            # XG drum / SFX kits
                elif c != 9: s['drum'] = False
            elif m.control == 32: s['lsb'] = m.value
            elif m.control == 7: s['vol'] = m.value
            elif m.control == 11: s['expr'] = m.value
            elif m.control == 10: s['pan'] = m.value
            elif m.control == 64:
                s['sus'] = m.value >= 64
                if not s['sus']:
                    for k in held[c]: k['end'] = max(k['end'], t)
                    held[c] = []
            elif m.control in (1, 100, 101, 6, 38): other.append((t, m))
        elif m.type == 'program_change': s['prog'] = m.program
        elif m.type == 'pitchwheel': other.append((t, m))
        elif m.type == 'note_on' and m.velocity > 0:
            k = dict(start=t, end=None, ch=c, note=m.note, vel=m.velocity, msb=s['msb'], lsb=s['lsb'], prog=s['prog'],
                     gain=s['vol'] / 127 * s['expr'] / 127, pan=s['pan'], drum=s['drum'])
            notes.append(k); on.setdefault((c, m.note), []).append(k)
        elif m.type in ('note_off', 'note_on'):
            lst = on.get((c, m.note))
            if lst:
                k = lst.pop(0); k['end'] = t
                if s['sus']: held[c].append(k)
    for lst in on.values():
        for k in lst: k['end'] = k['start'] + 1.0
    return [k for k in notes if k['end'] is not None and k['end'] > k['start']], other


def roles(notes):
    """per channel: drums / bass / lead / harmony from pitch and polyphony"""
    by = collections.defaultdict(list)
    for k in notes: by[k['ch']].append(k)
    stats = {}
    for c, ks in by.items():
        if all(k['drum'] for k in ks): stats[c] = 'drums'; continue
        pitch = np.median([k['note'] for k in ks])
        ev = sorted([(k['start'], 1) for k in ks] + [(k['end'], -1) for k in ks]); cur = mx = 0; poly = []
        for t, d in ev: cur += d; poly.append(cur)
        stats[c] = (pitch, float(np.mean(poly)))
    mel = {c: v for c, v in stats.items() if v != 'drums'}
    out = {c: 'drums' for c, v in stats.items() if v == 'drums'}
    if mel:
        bass = min(mel, key=lambda c: mel[c][0])
        if mel[bass][0] < 55: out[bass] = 'bass'
        rest = [c for c in mel if c not in out]
        if rest:
            lead = max(rest, key=lambda c: (mel[c][1] < 1.6, mel[c][0]))
            out[lead] = 'lead'
        for c in mel:
            out.setdefault(c, 'bass' if mel[c][0] < 48 else 'harmony')
    return out


def slot_for(k, meta_slots):
    """GS/XG bank select -> the soundfont's slot (the soundfont has every slot the reference soundfonts have)"""
    for b in (k['msb'], k['lsb'], 0):
        if (b, k['prog']) in meta_slots: return b, k['prog']
    return 0, k['prog']


def arrange(inp, outp, analysis, meta, report=False):
    st = style(analysis, meta)
    meta_slots = {tuple(map(int, s.split(':'))) for s in meta['mapping']}
    ev = load(inp); notes, other = parse(ev)
    if not notes: return None
    R = roles(notes)
    share = st['share']
    # PSG plan from the games: the lead is a pulse part when the games mostly give leads to the pulse channels;
    # harmony overflows to pulse 2, then the wave channel; bass overflows to the wave channel
    lead_pulse = share.get('lead', {}).get('pulse', 0) >= 0.4
    q = lambda t: round(t * FPS) / FPS
    for k in notes:
        k['start'] = q(k['start']); k['end'] = max(q(k['end']), k['start'] + 1 / FPS)
        k['role'] = R.get(k['ch'], 'harmony')
    prio = {'drums': 0, 'bass': 1, 'lead': 2, 'harmony': 3}
    pcm_free = [0.0] * st['pcm_voices']; psg_free = collections.defaultdict(float)
    kept = []; dropped = collections.Counter()
    overflow = {'harmony': ['pulse2', 'wave'], 'bass': ['wave'], 'lead': ['pulse2']}
    for k in sorted(notes, key=lambda k: (k['start'], prio[k['role']], -k['vel'])):
        if not k['drum'] and k['role'] == 'lead' and lead_pulse:
            k['psg'] = 'pulse1'; kept.append(k); continue      # mono: overlaps are cut below
        j = min(range(len(pcm_free)), key=lambda j: pcm_free[j])
        if pcm_free[j] <= k['start'] + 1e-6:
            pcm_free[j] = k['end']; kept.append(k); continue
        placed = False
        for ch in ([] if k['drum'] else overflow.get(k['role'], [])):
            if psg_free[ch] <= k['start'] + 1e-6:
                psg_free[ch] = k['end']; k['psg'] = ch; kept.append(k); placed = True; dropped['to_' + ch] += 1; break
        if placed: continue
        victims = [x for x in kept if not x.get('psg') and x['end'] > k['start'] and prio[x['role']] > prio[k['role']]]
        if victims:
            v = max(victims, key=lambda x: (prio[x['role']], x['start'])); v['end'] = k['start']
            kept.append(k); dropped['stolen'] += 1
        else:
            dropped[k['role']] += 1
    psg_role = {'lead': 'pulse1'} if lead_pulse else {}
    for pr in set(k.get('psg') for k in kept if k.get('psg')):
        ks = sorted([k for k in kept if k.get('psg') == pr], key=lambda k: k['start'])
        for a, b in zip(ks, ks[1:]):
            if b['start'] < a['end']: a['end'] = b['start']
    kept = [k for k in kept if k['end'] > k['start']]
    # write
    vels = np.array([k['vel'] * k['gain'] for k in kept]) if kept else np.array([1.0])
    top = np.percentile(vels, 98) or 1.0
    mf = mido.MidiFile(type=1, ticks_per_beat=480); tempo_us = 500000
    head = mido.MidiTrack(); mf.tracks.append(head)
    head.append(mido.MetaMessage('set_tempo', tempo=tempo_us))
    head.append(mido.MetaMessage('track_name', name=os.path.splitext(os.path.basename(inp))[0] + ' (KCEO arrangement)'))
    tick = lambda s: int(round(s * 1e6 / tempo_us * 480))
    out = collections.defaultdict(list)
    chmap = {}; free = [c for c in range(16) if c != 9]
    def chan(key):
        if key not in chmap: chmap[key] = 9 if key == 'drums' else (free.pop(0) if free else 15)
        return chmap[key]
    for k in kept:
        if k['drum']: key = 'drums'
        elif k.get('psg'): key = ('psg', k['psg'])
        else: key = ('ch', k['ch'])
        c = chan(key)
        if c == 9: bank, prog = 128, 0
        elif k.get('psg'): bank, prog = st['psg_slot'].get('wave' if k['psg'] == 'wave' else 'pulse', (0, 80))
        else: bank, prog = slot_for(k, meta_slots)
        v = int(np.clip(round(127 * min(1.0, k['vel'] * k['gain'] / top) ** 0.8), 24, 127))
        pan = int(np.clip(round(64 + (k['pan'] - 64) * st['pan_scale']), 0, 127))
        out[c].append((k['start'], 0, ('prog', bank, prog, pan)))
        out[c].append((k['start'], 2, ('on', k['note'], v)))
        out[c].append((k['end'], 1, ('off', k['note'])))
    for t, m in other:
        c = m.channel
        for key, cc in chmap.items():
            if key == ('ch', c) and cc != 9: out[cc].append((q(t), 1, ('raw', m)))
    for c, lst in sorted(out.items()):
        tr = mido.MidiTrack(); mf.tracks.append(tr)
        tr.append(mido.Message('control_change', channel=c, control=91, value=0))
        tr.append(mido.Message('control_change', channel=c, control=93, value=0))
        tr.append(mido.Message('control_change', channel=c, control=7, value=100))
        last = 0; cur = None
        for t, o, x in sorted(lst, key=lambda e: (e[0], e[1])):
            tk = tick(t)
            if x[0] == 'prog':
                if cur != x[1:3]:
                    if c != 9: tr.append(mido.Message('control_change', channel=c, control=0, value=x[1], time=tk - last)); last = tk
                    tr.append(mido.Message('program_change', channel=c, program=x[2], time=tk - last)); last = tk
                    cur = x[1:3]
                tr.append(mido.Message('control_change', channel=c, control=10, value=x[3], time=tk - last)); last = tk
            elif x[0] == 'on': tr.append(mido.Message('note_on', channel=c, note=x[1], velocity=x[2], time=tk - last)); last = tk
            elif x[0] == 'off': tr.append(mido.Message('note_off', channel=c, note=x[1], velocity=0, time=tk - last)); last = tk
            else: tr.append(x[1].copy(channel=c, time=tk - last)); last = tk
    mf.save(outp)
    info = dict(notes_in=len(notes), notes_out=len(kept), dropped=dict(dropped), roles={str(c): r for c, r in R.items()},
                psg_roles=psg_role, pcm_voices=st['pcm_voices'])
    if report: print(json.dumps(info))
    return info


if __name__ == '__main__':
    a = sys.argv[1:]
    arrange(a[0], a[1], json.load(open(a[2])), json.load(open(a[3])), '--report' in a)
