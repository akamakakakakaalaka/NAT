"""Demo MIDIs for the font: a short tune, a tour of all 128 programs and the GS kits, and the SFX kit key by key.
usage: demo.py <out dir>"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'dsgm'))
import mido, importlib.util
sp = importlib.util.spec_from_file_location('dsdemo', os.path.join(HERE, '..', 'dsgm', 'demo.py')); D = importlib.util.module_from_spec(sp); sp.loader.exec_module(D)


def effects(path):
    """keys 39-84 of the SFX kit (program 57 counted from 1), 1.5 s each"""
    mf = mido.MidiFile(ticks_per_beat=480); t = mido.MidiTrack(); mf.tracks.append(t); t.append(mido.MetaMessage('set_tempo', tempo=500000)); t.append(mido.Message('program_change', channel=9, program=56))
    for k in range(39, 85): t += [mido.Message('note_on', channel=9, note=k, velocity=100, time=240), mido.Message('note_off', channel=9, note=k, velocity=0, time=1200)]
    mf.save(path)


if __name__ == '__main__':
    os.makedirs(sys.argv[1], exist_ok=True); j = lambda f: os.path.join(sys.argv[1], f)
    D.demo(j('demo.mid')); D.tour(j('tour.mid')); effects(j('effects.mid'))
