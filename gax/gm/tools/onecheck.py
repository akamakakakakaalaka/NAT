"""plays every program and drum key of the one-for-all soundfont and measures tuning, loudness against the reference and clean loops: onecheck.py <font.sf2> <k>/<n> <work folder> | show <work folder>"""
import os, sys; os.environ['OPENBLAS_NUM_THREADS'] = '1'; GM = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [GM, os.path.dirname(GM)]
import json, glob, subprocess, numpy as np, mido, soundfile as sf, pitch as P, build as BD
SR = 22050; KEYS = (36, 48, 60, 72, 84); HOLD, LEN = 2.0, 2.6; REF = BD.REF; NOPITCH = set(range(112, 128)) | {47, 55}


def play(font, J, tag):
    """J: [(drum?, program, key)] -> clips"""
    m = mido.MidiFile(type=0, ticks_per_beat=500); t = mido.MidiTrack(); m.tracks.append(t); t.append(mido.MetaMessage('set_tempo', tempo=500000)); now = 0; x = 100; at = []
    for dr, p, k in J:
        ch = 9 if dr else 0; at.append(x)
        for a, msg in ((x - 20, mido.Message('program_change', channel=ch, program=p)), (x, mido.Message('note_on', channel=ch, note=k, velocity=127)), (x + int(HOLD * 1000), mido.Message('note_off', channel=ch, note=k)), (x + int(LEN * 1000), mido.Message('control_change', channel=ch, control=120))): t.append(msg.copy(time=a - now)); now = a
        x += int(LEN * 1000) + 60
    m.save(tag + '.mid'); subprocess.run(['fluidsynth', '-ni', '-q', '-g', '1', '-R', '0', '-C', '0', '-r', str(SR), '-O', 'float', '-F', tag + '.wav', font, tag + '.mid'], capture_output=True); y = sf.read(tag + '.wav', dtype='float32', always_2d=True)[0].mean(1); os.remove(tag + '.wav'); os.remove(tag + '.mid'); y = np.pad(y, (0, 3 * SR)); return [y[int(a * SR / 1000):][:int(LEN * SR)] for a in at]


def run(font, part, work):
    a, b = map(int, part.split('/')); J = ([(0, c, k) for c in range(128) for k in KEYS] + [(1, 0, k) for k in range(27, 88)])[a::b]; out = []
    for (dr, c, k), y in zip(J, play(font, J, '%s/one%d' % (work, a))):
        r = dict(drum=dr, prog=c, key=k, peak=float(np.abs(y).max()), level=BD.loud(y[:SR])); w = REF['drum'][str(k)] if dr else REF['level'][str(c)][str(k)]; r['want'] = BD.BASE + w
        if not dr and r['peak'] > 1e-4:
            s = y[int(.25 * SR):int(.75 * SR)]; s = s if np.abs(s).max() > .02 * r['peak'] else y[int(.03 * SR):int(.2 * SR)]; per, q = P.periods(s, SR); r['clear'] = float(q); r['cents'] = None if per is None else float(100 * (69 + 12 * np.log2(SR / per / 440) - k)); d = np.abs(np.diff(y[int(.4 * SR):int(HOLD * SR) - 200], 3)); r['tick'] = float(d.max() / (np.percentile(d, 99) + 1e-6))
        out.append(r)
    json.dump(out, open('%s/one_%d.json' % (work, a), 'w'))


if __name__ == '__main__':
    if sys.argv[1] != 'show': run(*sys.argv[1:4]); sys.exit()
    R = [r for p in glob.glob(sys.argv[2] + '/one_*.json') for r in json.load(open(p))]; print(len(R), 'notes,', sum(r['peak'] < 1e-3 for r in R), 'silent')
    d = np.array([r['level'] - r['want'] for r in R if r['peak'] > 1e-3 and (r['drum'] or 48 <= r['key'] <= 72)]); m = float(np.median(d)); print('loudness against the reference: median %.1f dB, 80 %% within %.1f dB of it' % (m, np.percentile(np.abs(d - m), 80)))
    for r in sorted((r for r in R if r['drum'] or 48 <= r['key'] <= 72), key=lambda r: -abs(r['level'] - r['want'] - m))[:22]: print('   %s %d key %d: %+.1f dB' % ('drum' if r['drum'] else 'program', r['prog'] + 1, r['key'], r['level'] - r['want'] - m))
    T = [r for r in R if not r['drum'] and r['prog'] not in NOPITCH and r.get('cents') is not None and r['clear'] > .8]; c = np.array([r['cents'] - 1200 * round(r['cents'] / 1200) for r in T]); print('tuning: %d notes with a clear pitch, %.1f %% within 15 cents, %.1f %% within 30' % (len(T), 100 * (np.abs(c) < 15).mean(), 100 * (np.abs(c) < 30).mean()))
    for r, x in sorted(zip(T, c), key=lambda z: -abs(z[1]))[:30]: print('   program %d %s key %d: %+.0f cents (%+.0f octaves)' % (r['prog'] + 1, BD.SHORT[r['prog']], r['key'], x, round(r['cents'] / 1200)))
    o = [r for r in T if round(r['cents'] / 1200)]; print('octave off:', [(r['prog'] + 1, r['key'], round(r['cents'] / 1200)) for r in o]); print('ticks:', [(r['prog'] + 1, r['key'], round(r['tick'])) for r in sorted(R, key=lambda r: -r.get('tick', 0))[:30] if r.get('tick', 0) > 5])
