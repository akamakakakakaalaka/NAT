"""Two General MIDI files to hear a GM soundfont with:
  demo.mid   an original, upbeat 2D-platformer style tune (lead, bass, comping, brass stabs, strings, drums)
  tour.mid   every GM program plays a short phrase in its own register, then every GS kit plays a groove
usage: demo.py <out dir>"""
import sys, os
import mido

TPB = 480


def _track(mf, name):
    t = mido.MidiTrack(); mf.tracks.append(t); t.append(mido.MetaMessage('track_name', name=name)); return t


def _notes(track, ch, events):
    """events: (start_beat, dur_beats, note, vel) -> messages with delta times"""
    msgs = []
    for st, du, n, v in events:
        msgs.append((int(st * TPB), 1, mido.Message('note_on', channel=ch, note=n, velocity=v)))
        msgs.append((int((st + du) * TPB) - 1, 0, mido.Message('note_off', channel=ch, note=n, velocity=0)))
    msgs.sort(key=lambda x: (x[0], x[1]))
    now = 0
    for t, _, m in msgs:
        m.time = t - now; now = t; track.append(m)


def demo(path):
    mf = mido.MidiFile(ticks_per_beat=TPB)
    meta = _track(mf, 'tempo'); meta.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(132)))
    # chords (C - Am - F - G, then Dm - G - Em - A7 for the B part), 2 beats per chord in the A part
    A = [(60, 64, 67), (57, 60, 64), (53, 57, 60), (55, 59, 62)]
    B = [(50, 53, 57), (55, 59, 62), (52, 55, 59), (57, 61, 64)]
    bars = []
    for rep in range(2): bars += A
    for rep in range(2): bars += B
    bars += A
    lead = []; bass = []; comp = []; brass = []; strings = []; drums = []
    mel_a = [72, 74, 76, 79, 76, 74, 72, 67, 69, 72, 74, 72, 71, 67, 71, 74]
    mel_b = [74, 77, 81, 77, 79, 77, 76, 74, 76, 79, 83, 79, 81, 79, 76, 73]
    for i, ch in enumerate(bars):
        b0 = i * 4; part_b = 8 <= i < 16
        root = ch[0] - 24
        for k, off in enumerate((0, 1, 1.5, 2, 3, 3.5)):                       # bouncy bass
            bass.append((b0 + off, 0.45, root + (12 if k in (2, 5) else 0) + (7 if k == 3 else 0), 100))
        for off in (0.5, 1.5, 2.5, 3.5):                                       # off-beat comping
            for n in ch: comp.append((b0 + off, 0.4, n, 72))
        mel = mel_b if part_b else mel_a
        for k in range(4):
            n = mel[(i % 4) * 4 + k] if i >= 2 else None
            if n: lead.append((b0 + k, 0.9 if k % 2 else 0.45, n, 104))
            if n and k % 2 == 0: lead.append((b0 + k + 0.5, 0.45, n + 2, 96))
        if part_b:
            for off in (0, 1.5, 3):
                for n in ch: brass.append((b0 + off, 0.35, n + 12, 100))
        for n in ch: strings.append((b0, 3.9, n, 60))
        for off in (0, 1, 2, 3):                                              # drums: kick, snare, hats
            drums.append((b0 + off, 0.2, 36 if off in (0, 2) else 38, 110 if off in (0, 2) else 100))
            drums.append((b0 + off, 0.2, 42, 80)); drums.append((b0 + off + 0.5, 0.2, 42 if (i + off) % 4 else 46, 70))
        if i % 4 == 3:
            for k, t_ in enumerate((50, 48, 47, 45)): drums.append((b0 + 3 + k * 0.25, 0.2, t_, 100))
        if i % 4 == 0: drums.append((b0, 0.5, 49, 110))
    end = len(bars) * 4
    for n in (48, 60, 64, 67, 72): strings.append((end, 4, n, 80))
    drums.append((end, 1, 49, 120)); drums.append((end, 1, 36, 120)); lead.append((end, 3, 84, 110))
    bass.append((end, 3, 36, 110))
    for ch, prog, name, ev in ((0, 80, 'lead (square)', lead), (1, 38, 'synth bass', bass), (2, 4, 'electric piano', comp),
                               (3, 61, 'brass section', brass), (4, 48, 'strings', strings)):
        t = _track(mf, name); t.append(mido.Message('program_change', channel=ch, program=prog, time=0))
        t.append(mido.Message('control_change', channel=ch, control=7, value=100 if ch else 110, time=0))
        _notes(t, ch, ev)
    t = _track(mf, 'drums'); t.append(mido.Message('program_change', channel=9, program=0, time=0)); _notes(t, 9, drums)
    mf.save(path)


def tour(path, programs=range(128), kits=(0, 8, 16, 24, 25, 32, 40, 48)):
    import gm
    mf = mido.MidiFile(ticks_per_beat=TPB); t = _track(mf, 'tour')
    t.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(120)))
    ev = []; beat = 0
    for p in programs:
        fam = p // 8
        base = {4: 36, 0: 60, 1: 72, 9: 72, 13: 60, 14: 60, 15: 60}.get(fam, 60)
        if p in (32, 33, 34, 35, 36, 37, 38, 39): base = 36
        ev.append(('pc', beat, 0, p))
        for k, (o, d) in enumerate(((0, 0.5), (4, 0.5), (7, 0.5), (12, 1.5))):
            ev.append(('n', beat + k * 0.5, 0, base + o, d))
        beat += 4
    for K in kits:
        ev.append(('pc', beat, 9, K))
        for b in range(4):
            for k, n in enumerate((36, 42, 38, 42, 36, 36, 38, 46)):
                ev.append(('n', beat + b + k * 0.5 / 2 * 1, 9, n, 0.2))
        for k, n in enumerate((49, 50, 48, 47, 45, 43, 41, 51, 54, 56, 60, 61, 62, 63, 64, 69, 70, 75, 76, 81)):
            ev.append(('n', beat + 4 + k * 0.25, 9, n, 0.2))
        beat += 10
    msgs = []
    for e in ev:
        if e[0] == 'pc': msgs.append((int(e[1] * TPB), 0, mido.Message('program_change', channel=e[2], program=e[3])))
        else:
            msgs.append((int(e[1] * TPB), 1, mido.Message('note_on', channel=e[2], note=e[3], velocity=100)))
            msgs.append((int((e[1] + e[4]) * TPB) - 1, 0, mido.Message('note_off', channel=e[2], note=e[3], velocity=0)))
    msgs.sort(key=lambda x: (x[0], x[1])); now = 0
    for tt, _, m in msgs: m.time = tt - now; now = tt; t.append(m)
    mf.save(path)


if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    os.makedirs(sys.argv[1], exist_ok=True)
    demo(os.path.join(sys.argv[1], 'demo.mid')); tour(os.path.join(sys.argv[1], 'tour.mid'))
