"""Put every PCM note at the pitch it is heard at.
transcribe_all.py gives a PCM note midi = 60 + 12 log2(channel freq / header rate) + tuning_offset: the MP2000
convention that a sample sounds at C4 (+ its pitch class) at its header rate. The pitch class is corrected by
tune_all.py (sample_shift.json, against the original audio) and the octave by octave.py (sample_octave.json, from the
sample's own spectrum, with hand corrections in sample_octave_review.json; the playback ratio itself was checked against the original audio per game and per sample).
This writes, per catalogue entry, root (the MIDI pitch the sample has at its header rate) and note_shift (what to add
to the transcript's midi), fixes midi_lo/hi/med, and moves the transcripts' PCM notes (the old value stays in
midi_cat). Idempotent.
usage: pitchfix.py <trans dir> <catalogue dir> [skip game ...]"""
import sys, os, glob, json, pickle, hashlib
import numpy as np


def main(tdir, cdir, skip):
    cp = os.path.join(cdir, 'catalogue.json'); cat = json.load(open(cp))
    rd = lambda n: json.load(open(os.path.join(cdir, n))) if os.path.exists(os.path.join(cdir, n)) else {}
    shifts, octs = rd('sample_shift.json'), rd('sample_octave.json')
    review = rd('sample_octave_review.json')          # {sound id (md5 of the PCM, 10 hex): octave} by hand
    for key, e in cat['pcm'].items():
        e['octave'] = octs.get(key, 0); e['shift'] = shifts.get(key, 0)
        if review:
            sid = hashlib.md5(np.load(os.path.join(cdir, 'pcm', e['file'])).tobytes()).hexdigest()[:10]
            if sid in review: e['octave'] = review[sid]
        e['note_shift'] = e['shift'] + 12 * e['octave']
        e['root'] = 60 + e['tuning_offset'] + e['note_shift']
        if e.get('midi_lo_cat') is None:
            e['midi_lo_cat'], e['midi_hi_cat'], e['midi_med_cat'] = e['midi_lo'], e['midi_hi'], e['midi_med']
        for a in ('lo', 'hi', 'med'):
            v = e[f'midi_{a}_cat']; e[f'midi_{a}'] = v + e['note_shift'] if v is not None else None
    json.dump(cat, open(cp, 'w'), indent=1)
    for pk in sorted(glob.glob(os.path.join(tdir, '*.pkl'))):
        G = pickle.load(open(pk, 'rb')); game = G['game']
        if game in skip: continue
        moved = 0
        for s in G['songs']:
            for n in s['notes']:
                if n['kind'] != 'pcm': continue
                if 'midi_cat' not in n: n['midi_cat'] = n.get('midi')
                e = cat['pcm'].get(f"{game}:{n['wave']:08x}")
                n['midi'] = n['midi_cat'] + e['note_shift'] if (e and n['midi_cat'] is not None) else n['midi_cat']
                moved += bool(e and e['note_shift'])
        G['pitch_v2'] = True; pickle.dump(G, open(pk, 'wb'))
        print(game, 'PCM notes moved', moved, flush=True)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], set(sys.argv[3:]))
