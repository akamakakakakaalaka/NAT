"""Arrange a General MIDI / GS / XG file the way the KCE Osaka-variant games arrange their music, for KCEO_GM_v2.sf2.
The rules are patterns.py's measurements of the games (pooled; true pitches, labelled instruments):
  - voices: 6 PCM voices plus the PSG (pulse 1, pulse 2, wave, noise); bass and lead first, then harmony;
  - bass on a PCM voice (82 % of the games' bass), the wave channel taking it when PCM is full (15 %);
  - lead on its PCM instrument, doubled by the 50 % pulse an octave up (the games' most common PSG layer: pulse over
    PCM/wave at 12 semitones) with the PSG's light delayed vibrato (~10 cents, ~3 Hz, after ~8 frames);
  - harmony on PCM; voices beyond the PCM budget go to the PSG (the games give 37 % of harmony to the pulse
    channels and 23 % to the wave channel); a chord that still does not fit is played as the games' fast arpeggio on
    the 50 % pulse (1-2 frame steps);
  - echo: when pulse 1 is free, the lead is echoed on it 10 frames later and quieter (the games echo PCM brass /
    strings on a pulse channel 7-16 frames later);
  - gates: lead and harmony legato, bass at ~0.85 of the time to its next note;
  - drums on the soundfont's description-matched kits; time on the engines' 59.73 Hz frame grid; dry (no reverb or
    chorus); pan narrowed to the games' spread.
usage: arrange_v2.py <in.mid> <out.mid> <patterns.json> <map_v2.json> <KCEO_GM_v2.json> [--report]"""
import sys, os, json, math, collections
import numpy as np, mido
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from arrange_midi import load, parse, roles
FPS = 59.7275
PCM_VOICES = 6


def psg_presets(gmeta, cat_notes):
    """the games' most used pulse (50 % and 25 % duty) and wave presets, as (bank, program)"""
    best = {}
    for key, v in gmeta.items():
        if v.get('label') not in ('pulse_psg', 'wave_psg') or 'bank' not in v or v['bank'] == 128: continue
        k = key.split(':', 1)[1]
        kind = ('pulse' + k[0]) if v['label'] == 'pulse_psg' else 'wave'
        n = cat_notes.get(key, 0)
        if kind not in best or n > best[kind][0]: best[kind] = (n, (v['bank'], v['program']))
    return {k: v[1] for k, v in best.items()}


def arrange(inp, outp, P, M, GM, cat_notes, report=False):
    pooled = P['_pooled']
    slots = {tuple(map(int, k.split(':'))) for k, v in M['melodic'].items() if v.get('zones')}
    kits = {int(k.split(':')[1]) for k in M['kits'] if k.startswith('128:')}
    psg = psg_presets(GM['game'], cat_notes)
    pulse_lead = psg.get('pulse2', (0, 80)); pulse_harm = psg.get('pulse1', pulse_lead); wave_p = psg.get('wave', (0, 81))
    ev = load(inp); notes, other = parse(ev)
    if not notes: return None
    R = roles(notes)
    q = lambda t: round(t * FPS) / FPS
    for k in notes:
        k['start'] = q(k['start']); k['end'] = max(q(k['end']), k['start'] + 1 / FPS); k['role'] = R.get(k['ch'], 'harmony')
    # gates: bass at ~0.85 of the time to its next note (lead / harmony stay legato)
    gate_bass = pooled.get('gate|bass', {}).get('median', 0.85)
    byc = collections.defaultdict(list)
    for k in notes:
        if k['role'] == 'bass' and not k['drum']: byc[k['ch']].append(k)
    for ks in byc.values():
        ks.sort(key=lambda k: k['start'])
        for a, b in zip(ks, ks[1:]):
            ioi = b['start'] - a['start']
            if ioi > 0 and a['end'] - a['start'] > gate_bass * ioi: a['end'] = max(a['start'] + 1 / FPS, q(a['start'] + gate_bass * ioi))
    prio = {'drums': 0, 'bass': 1, 'lead': 2, 'harmony': 3}
    pcm_free = [0.0] * PCM_VOICES; psg_free = collections.defaultdict(float)
    kept = []; arps = []; stat = collections.Counter()
    for k in sorted(notes, key=lambda k: (k['start'], prio[k['role']], -k['note'] if k['role'] != 'bass' else k['note'])):
        if k['drum']: kept.append(k); continue
        j = min(range(PCM_VOICES), key=lambda j: pcm_free[j])
        if pcm_free[j] <= k['start'] + 1e-6:
            pcm_free[j] = k['end']; kept.append(k); stat['pcm'] += 1; continue
        order = {'bass': ['wave'], 'lead': ['pulse2'], 'harmony': ['pulse1', 'wave', 'pulse2']}[k['role']]
        placed = False
        for ch in order:
            if psg_free[ch] <= k['start'] + 1e-6:
                psg_free[ch] = k['end']; k['psg'] = ch; kept.append(k); stat['to_' + ch] += 1; placed = True; break
        if placed: continue
        if k['role'] == 'harmony': arps.append(k); stat['arpeggio'] += 1
        else:
            victims = [x for x in kept if not x.get('psg') and not x['drum'] and x['end'] > k['start'] and prio[x['role']] > prio[k['role']]]
            if victims:
                v = max(victims, key=lambda x: (prio[x['role']], x['start'])); v['end'] = k['start']; kept.append(k); stat['stolen'] += 1
            else: stat['dropped'] += 1
    # PSG channels are monophonic
    for ch in ('pulse1', 'pulse2', 'wave'):
        ks = sorted([k for k in kept if k.get('psg') == ch], key=lambda k: k['start'])
        for a, b in zip(ks, ks[1:]):
            if b['start'] < a['end']: a['end'] = b['start']
    kept = [k for k in kept if k['end'] > k['start']]
    busy = lambda ch, a, b: any(k.get('psg') == ch and k['start'] < b and k['end'] > a for k in kept)
    extra = []
    # chords that did not fit: the games' fast arpeggio on the 50 % pulse (1-frame steps through the chord's notes)
    groups = collections.defaultdict(list)
    for k in arps: groups[round(k['start'] * FPS)].append(k)
    step = max(1, int(round(pooled.get('arpeggio_step', {}).get('median', 1.0))))
    for f0, ks in groups.items():
        a, b = ks[0]['start'], max(k['end'] for k in ks)
        if busy('pulse2', a, b): continue
        pitches = sorted({k['note'] for k in ks}); t = a; i = 0
        while t < b - 1e-6 and len(pitches) > 1:
            e = min(b, t + step / FPS)
            extra.append(dict(start=t, end=e, note=pitches[i % len(pitches)], vel=int(ks[0]['vel'] * 0.8), gain=ks[0]['gain'], pan=64,
                              drum=False, role='harmony', psg='pulse2', ch=-1, msb=0, lsb=0, prog=80, arp=True))
            t = e; i += 1
    # lead: doubled by the 50 % pulse an octave up where pulse 2 is free; echoed on pulse 1 10 frames later where free
    leads = sorted([k for k in kept if k['role'] == 'lead' and not k.get('psg') and not k['drum']], key=lambda k: k['start'])
    edel = (pooled.get('echo_delay_frames', {}).get('median') or 10) / FPS
    for k in leads:
        if k['note'] + 12 <= 108 and not busy('pulse2', k['start'], k['end']) and not any(x.get('psg') == 'pulse2' and x['start'] < k['end'] and x['end'] > k['start'] for x in extra):
            extra.append(dict(k, note=k['note'] + 12, vel=int(k['vel'] * 0.55), psg='pulse2', double=True)); stat['lead_double'] += 1
        a, b = k['start'] + edel, k['end'] + edel
        if not busy('pulse1', a, b) and not any(x.get('psg') == 'pulse1' and x['start'] < b and x['end'] > a for x in extra):
            extra.append(dict(k, start=q(a), end=q(b), vel=int(k['vel'] * 0.35), psg='pulse1', echo=True)); stat['echo'] += 1
    allk = kept + extra
    for ch in ('pulse1', 'pulse2'):
        ks = sorted([k for k in allk if k.get('psg') == ch], key=lambda k: k['start'])
        for a, b in zip(ks, ks[1:]):
            if b['start'] < a['end']: a['end'] = b['start']
    allk = [k for k in allk if k['end'] > k['start']]
    # write
    vels = np.array([k['vel'] * k['gain'] for k in allk]) if allk else np.array([1.0])
    top = np.percentile(vels, 98) or 1.0
    mf = mido.MidiFile(type=1, ticks_per_beat=480); tempo_us = 500000
    head = mido.MidiTrack(); mf.tracks.append(head)
    head.append(mido.MetaMessage('set_tempo', tempo=tempo_us))
    head.append(mido.MetaMessage('track_name', name=os.path.splitext(os.path.basename(inp))[0] + ' (KCEO arrangement)'))
    tick = lambda s: int(round(s * 1e6 / tempo_us * 480))
    pan_scale = float(np.clip((pooled.get('pan|lead', {}).get('p75', 0.2) or 0.2) / 0.35 + 0.3, 0.3, 1.0))
    out = collections.defaultdict(list); chmap = {}; free = [c for c in range(16) if c != 9]
    def chan(key):
        if key not in chmap: chmap[key] = 9 if key == 'drums' else (free.pop(0) if free else 15)
        return chmap[key]
    vib_delay = int(pooled.get('vib_delay|lead', {}).get('median', 8)); vib_rate = pooled.get('vib_rate_hz|lead', {}).get('median', 3.0) or 3.0
    for k in allk:
        if k['drum']: key = 'drums'
        elif k.get('psg'): key = ('psg', k['psg'])
        else: key = ('ch', k['ch'])
        c = chan(key)
        if c == 9:
            kp = k['prog'] if k['prog'] in kits else 0; bank, prog = 128, kp
        elif k.get('psg') == 'wave': bank, prog = wave_p
        elif k.get('psg') == 'pulse2': bank, prog = pulse_lead
        elif k.get('psg') == 'pulse1': bank, prog = pulse_harm
        else:
            bank, prog = next(((b, k['prog']) for b in (k['msb'], k['lsb'], 0) if (b, k['prog']) in slots), (0, k['prog']))
        v = int(np.clip(round(127 * min(1.0, k['vel'] * k['gain'] / top) ** 0.8), 16, 127))
        pan = int(np.clip(round(64 + (k['pan'] - 64) * pan_scale), 0, 127))
        out[c].append((k['start'], 0, ('prog', bank, prog, pan)))
        out[c].append((k['start'], 2, ('on', k['note'], v)))
        out[c].append((k['end'], 1, ('off', k['note'])))
        # the PSG lead's vibrato: ~10 cents, ~3 Hz, after ~8 frames (bend range 2 semitones)
        if k.get('double') and k['end'] - k['start'] > (vib_delay + 12) / FPS:
            t = k['start'] + vib_delay / FPS
            while t < k['end'] - 1 / FPS:
                ph = 2 * math.pi * vib_rate * (t - k['start'] - vib_delay / FPS)
                out[c].append((q(t), 3, ('bend', int(8192 * 0.10 / 2 * math.sin(ph)))))
                t += 2 / FPS
            out[c].append((k['end'], 1, ('bend', 0)))
    for t, m in other:
        for key, cc in chmap.items():
            if key == ('ch', m.channel) and cc != 9: out[cc].append((q(t), 1, ('raw', m)))
    for c, lst in sorted(out.items()):
        tr = mido.MidiTrack(); mf.tracks.append(tr)
        for cc, v in ((91, 0), (93, 0), (7, 100), (101, 0), (100, 0), (6, 2)):
            tr.append(mido.Message('control_change', channel=c, control=cc, value=v))
        last = 0; cur = None
        for t, o, x in sorted(lst, key=lambda e: (e[0], e[1])):
            tk = tick(t)
            if x[0] == 'prog':
                if cur != x[1:3]:
                    if c != 9: tr.append(mido.Message('control_change', channel=c, control=0, value=x[1], time=tk - last)); last = tk
                    tr.append(mido.Message('program_change', channel=c, program=x[2], time=tk - last)); last = tk; cur = x[1:3]
                tr.append(mido.Message('control_change', channel=c, control=10, value=x[3], time=tk - last)); last = tk
            elif x[0] == 'on': tr.append(mido.Message('note_on', channel=c, note=x[1], velocity=x[2], time=tk - last)); last = tk
            elif x[0] == 'off': tr.append(mido.Message('note_off', channel=c, note=x[1], velocity=0, time=tk - last)); last = tk
            elif x[0] == 'bend': tr.append(mido.Message('pitchwheel', channel=c, pitch=int(np.clip(x[1], -8192, 8191)), time=tk - last)); last = tk
            else:
                m = x[1]
                if m.type == 'control_change' and m.control in (100, 101, 6, 38): continue      # keep the bend range at 2
                tr.append(m.copy(channel=c, time=tk - last)); last = tk
    mf.save(outp)
    info = dict(notes_in=len(notes), notes_out=len(allk), stats=dict(stat), roles={str(c): r for c, r in R.items()})
    if report: print(json.dumps(info))
    return info


if __name__ == '__main__':
    a = sys.argv[1:]
    W = os.path.dirname(os.path.abspath(a[3]))
    cat = json.load(open(os.path.join(W, 'cat', 'catalogue.json')))
    cn = {k: v['notes'] for kind in ('pulse', 'wave') for k, v in cat[kind].items()}
    arrange(a[0], a[1], json.load(open(a[2])), json.load(open(a[3])), json.load(open(a[4])), cn, '--report' in a)
