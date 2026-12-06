"""MIDI -> note list with durations (ticks), per channel; pitch bends kept as events"""
import mido, collections
def load(path):
    m = mido.MidiFile(path); tpq = m.ticks_per_beat
    notes = []; on = {}; bends = collections.defaultdict(list); progs = {}; banks = collections.defaultdict(dict); ctl = collections.defaultdict(list)
    for tr in m.tracks:
        t = 0
        for e in tr:
            t += e.time
            if not hasattr(e, 'channel'): continue
            c = e.channel
            if e.type == 'note_on' and e.velocity > 0:
                if (c, e.note) in on: s, v = on.pop((c, e.note)); notes.append(dict(ch=c, note=e.note, t=s, dur=t - s, vel=v))
                on[(c, e.note)] = (t, e.velocity)
            elif e.type in ('note_off', 'note_on'):
                if (c, e.note) in on: s, v = on.pop((c, e.note)); notes.append(dict(ch=c, note=e.note, t=s, dur=max(1, t - s), vel=v))
            elif e.type == 'pitchwheel': bends[c].append((t, e.pitch))
            elif e.type == 'program_change': progs[c] = e.program
            elif e.type == 'control_change':
                if e.control in (0, 32): banks[c][e.control] = e.value
                else: ctl[c].append((t, e.control, e.value))
    notes.sort(key=lambda n: (n['t'], n['ch'], n['note']))
    return dict(tpq=tpq, notes=notes, bends=dict(bends), progs=progs, banks=dict(banks), ctl=dict(ctl), length=max(n['t'] + n['dur'] for n in notes))
