#!/usr/bin/env python3
"""The KCE Osaka MP2000-variant song closest to a MIDI file, on every MIDI statistic.

usage: kceo_nearest.py <mid> <sf2> <kceo work dir (trans/, labels*.json)> <out.json>

Voices. MIDI: one per channel (program -> GM family). KCE Osaka song: one per PCM sample (family from the
sound labels of port/kceo_sf), one per PSG channel (pulse = synth lead, wave = bass or synth by register),
and one drum voice (drum-family PCM + the noise channel). Per voice: notes, register (median, 10th / 90th
percentile pitch), density (onsets per second), note length, polyphony, sustained or not, where in the song
it plays. Song level: tempo (16ths per second), length, voice count, key (pitch-class correlation).
Distance: Hungarian match of MIDI voices to song voices (family, register, density, length, polyphony,
sustain, span; drums only to drums) plus the song-level terms, as midi_gax/songstats.py does for GAX.
"""
import sys, os, json, pickle, glob, math, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'midi_gax'))
import songstats, midi_notes

FR = 59.7275
GM_FAM = [(0, 'keys'), (8, 'mallets'), (16, 'organ'), (24, 'plucked'), (32, 'bass'), (40, 'strings'), (52, 'choir'),
          (55, 'strings'), (56, 'brass'), (64, 'reeds'), (72, 'pipes'), (80, 'synth'), (88, 'synth'), (96, 'voice_sfx'),
          (104, 'plucked'), (112, 'drum'), (120, 'voice_sfx')]
NEAR = {frozenset(p) for p in [('keys', 'mallets'), ('keys', 'organ'), ('strings', 'choir'), ('brass', 'reeds'), ('reeds', 'pipes'),
                               ('synth', 'organ'), ('synth', 'keys'), ('plucked', 'keys'), ('brass', 'synth'), ('strings', 'synth')]}


def gm_family(p): return [f for lo, f in GM_FAM if p >= lo][-1]


def fam_cost(a, b):
    if a == b: return 0.0
    if frozenset((a, b)) in NEAR: return 0.6
    return 1.5


def voice_cost(a, b):
    if a['drum'] != b['drum']: return 10.0, {}
    if a['drum']: return songstats.voice_cost(a, b)
    a2, b2 = dict(a, vec=None), dict(b, vec=None)
    c, parts = songstats.voice_cost(a2, b2)
    W = dict(timbre=1.0, register=1.5, density=1.0, length=0.7, poly=0.7, sustain=0.5, span=0.5)
    parts['timbre'] = fam_cost(a['family'], b['family'])
    return sum(W[k] * v for k, v in parts.items()) / sum(W.values()) * 3, parts


def midi_side(mid, sf2):
    m = songstats.midi_voices(mid, sf2)
    for v in m['voices']: v['family'] = 'drum' if v['drum'] else gm_family(v['prog'])
    return m


def kceo_songs(work, labels):
    idx = json.load(open(os.path.join(work, 'midi', 'index.json')))
    auto = json.load(open(os.path.join(work, 'labels_auto.json')))
    key2sound = {k: s for s, v in auto.items() for k in v['keys']}
    usage = json.load(open(os.path.join(work, 'usage.json')))
    out = []
    for p in sorted(glob.glob(os.path.join(work, 'trans', '*.pkl'))):
        d = pickle.load(open(p, 'rb')); g = d['game']
        bpm = {e['label']: e['bpm'] for e in idx.get(g, [])}
        for s in d['songs']:
            N = [n for n in s['notes'] if n['f1'] > n['f0']]
            if not N: continue
            loop = s.get('loop')
            end = (loop[0] + loop[1]) if loop else max(n['f1'] for n in N)
            N = [n for n in N if n['f0'] < end]
            secs = (end - min(n['f0'] for n in N)) / FR
            if secs < 20 or not s.get('listed', True) and secs < 30: continue
            t0 = min(n['f0'] for n in N)
            groups = collections.defaultdict(list); drums = []
            for n in N:
                if n['kind'] == 'noise': drums.append(n); continue
                if n['kind'] == 'pcm':
                    snd = key2sound.get(f"{g}:{n['wave']:08x}")
                    lab = labels.get(snd, {})
                    fam = lab.get('family', 'voice_sfx')
                    if fam == 'drum' or n.get('midi') is None: drums.append(n); continue
                    groups[('pcm', n['wave'], fam)].append(n)
                else:
                    if n.get('midi') is None: continue
                    groups[(n['kind'], None, None)].append(n)
            V = []; pcs = np.zeros(12)
            for (kind, wave, fam), L in groups.items():
                pitches = [float(n['midi']) for n in L]
                for q in pitches: pcs[int(round(q)) % 12] += 1
                med = float(np.median(pitches))
                if kind != 'pcm': fam = 'bass' if (kind == 'wave' and med < 52) else 'synth'
                on = collections.Counter(n['f0'] for n in L)
                ev = sorted([(n['f0'], 1) for n in L] + [(n['f1'], -1) for n in L]); cur = mx = 0
                for _, dd in ev: cur += dd; mx = max(mx, cur)
                u = usage.get(f"{g}:{wave:08x}" if wave is not None else '', {})
                env = u.get('envelope') or {}
                sustained = (env.get('sustain', 0) or 0) > 0.3 if kind == 'pcm' else True
                V.append(dict(name=f"{kind} {wave:08x} {fam}" if wave else kind, drum=False, family=fam, notes=len(L), med=med,
                              p10=float(np.percentile(pitches, 10)), p90=float(np.percentile(pitches, 90)), density=len(on) / secs,
                              dur=float(np.mean([min((n['f1'] - n['f0']) / FR, 2.0) for n in L])), poly=mx, vec=None, sustained=sustained,
                              first=(L[0]['f0'] - t0) / FR / secs, last=(L[-1]['f0'] - t0) / FR / secs))
            if drums:
                on = collections.Counter(n['f0'] for n in drums)
                V.append(dict(name='drums', drum=True, family='drum', notes=len(drums), density=len(on) / secs, poly=max(on.values()), med=0, p10=0, p90=0,
                              dur=0.1, vec=None, sustained=None, first=(drums[0]['f0'] - t0) / FR / secs, last=(drums[-1]['f0'] - t0) / FR / secs))
            if not V: continue
            b = bpm.get(s['label'], 120.0)
            out.append(dict(game=g, label=s['label'], song_id=s.get('song_id'), listed=s.get('listed', True), voices=V, seconds=secs,
                            rows_per_s=b / 60 * 4, bpm=b, pcs=(pcs / max(1, pcs.sum())).tolist(), nvoices=len(V),
                            drum_density=next((v['density'] for v in V if v['drum']), 0), channels=None))
    return out


def main():
    mid, sf2, work, outp = sys.argv[1:5]
    labels = json.load(open(os.path.join(work, 'labels.json')))
    rev = json.load(open(os.path.join(work, 'labels_review.json')))
    for k, v in rev.items():
        labels.setdefault(k, {}).update(label=v['label'])
    m = midi_side(mid, sf2)
    res = []
    for s in kceo_songs(work, labels):
        d, parts, match = songstats.song_distance(m, s)
        # family-aware voice match (replaces the timbre-vector term)
        A, B = m['voices'], s['voices']
        from scipy.optimize import linear_sum_assignment
        w = np.array([math.sqrt(v['notes'] / sum(x['notes'] for x in A)) for v in A]); w = w / w.sum() * len(A)
        C = np.zeros((len(A), len(B) + len(A)))
        for i, a in enumerate(A):
            for j, b in enumerate(B): C[i, j] = voice_cost(a, b)[0] * w[i]
            C[i, len(B):] = 2.5 * w[i]
        r, c = linear_sum_assignment(C)
        vcost = float(C[r, c].sum()) / len(A)
        match = [(A[i]['name'], B[j]['name'] if j < len(B) else None, round(float(C[i, j]), 2)) for i, j in zip(r, c)]
        glob_ = {k: v for k, v in parts.items() if k != 'voices'}
        dist = vcost + sum(glob_.values())
        res.append(dict(game=s['game'], label=s['label'], song_id=s['song_id'], listed=s['listed'], dist=round(dist, 3),
                        parts=dict(voices=round(vcost, 3), **glob_), match=match, seconds=round(s['seconds'], 1), bpm=s['bpm'],
                        voices=s['nvoices']))
    res.sort(key=lambda x: x['dist'])
    json.dump(dict(midi={k: v for k, v in m.items() if k != 'voices'} | {'voices': [{k: v for k, v in x.items() if k != 'vec'} for x in m['voices']]},
                   ranked=res[:40], n_songs=len(res)), open(outp, 'w'), indent=1)
    print(len(res), 'KCE Osaka songs')
    for x in res[:10]: print(' %.3f %-28s %-22s %5.1fs %5.1f bpm %s' % (x['dist'], x['game'][:28], x['label'], x['seconds'], x['bpm'], x['parts']))


if __name__ == '__main__':
    main()
