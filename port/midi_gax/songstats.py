"""Per-song statistics for GAX 3 songs and a MIDI file, and the closest song to the MIDI per composer.

Voices: a GAX song's voices are its instruments (pitched ones; all drum instruments together are one drum
voice); a MIDI file's voices are its channels. Per voice: notes, register (median / 10th / 90th
percentile sounding pitch; GAX pitch = note + pattern transpose + the engine-probed tuning), density
(notes per second), mean note length, polyphony (how many notes of the voice sound together; on GAX the
channels it is doubled or chorded on), sustained or decaying sound, and the timbre fingerprint
(gmclass.vec). Song-level: voices, length, row / 16th-note rate, pitch-class histogram, drum density.

Distance: Hungarian match of MIDI voices to song voices (timbre, register, density, length, polyphony,
sustain; drums only match drums), plus the global terms. Output: songstats.json, nearest.json
"""
import sys, os, json, pickle, glob, math, collections
import numpy as np
from scipy.optimize import linear_sum_assignment
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gmclass, midi_notes, wdszones

FR = 59.7275
PT = {}


def gax_song_events(s):
    """-> (events [(time s, ch, note, instr)], noteoffs per ch, row times, seconds)"""
    R = s['rows']; npat = s['patterns']; nch = len(s['chans'])
    cells = collections.defaultdict(list)          # abs row -> [(ch, kind, note, instr, fx, param, transpose)]
    for c, pats in enumerate(s['chans']):
        for pi, p in enumerate(pats):
            for r in (p['rows'] or []):
                cells[pi * R + r[0]].append((c,) + tuple(r[1:]) + (p['transpose'],))
    total = R * npat; t = 0.0; speed = [6]; alt = 0; times = []
    for row in range(total):
        for c, kind, note, ins, fx, par, tr in cells.get(row, []):
            if fx == 15 and par >= 1: speed = [par]; alt = 0
            elif fx == 7 and par: speed = [par >> 4 or 1, par & 15 or 1]; alt = 0
        times.append(t)
        t += speed[alt % len(speed)] / FR; alt += 1
    ev = []
    for row in range(total):
        for c, kind, note, ins, fx, par, tr in cells.get(row, []):
            if kind == 'note' and note: ev.append((times[row], c, note, ins, tr, fx, par))
    return ev, times, t


def midi_voices(mid, sf2):
    M = midi_notes.load(mid); S = wdszones.SF(sf2); spb = 0.342857
    sec = lambda t: t / M['tpq'] * spb
    length = sec(M['length'])
    by = collections.defaultdict(list)
    for n in M['notes']: by[n['ch']].append(n)
    V = []
    for c, L in sorted(by.items()):
        drum = c == 9
        pitches = [n['note'] for n in L]
        med = float(np.median(pitches))
        z = S.find(M['banks'].get(c, {}).get(0, 0), M['progs'].get(c, 0), int(round(med)) if not drum else 36, 100, drum=drum)
        vec = None; sustained = None
        if z and not drum:
            z = z[0]; x = S.pcm(z).astype(float) / 32768
            fp = gmclass.fingerprint(x, z['ls'] - z['start'], z['le'] - z['start']) ; vec = gmclass.vec(fp).tolist() if fp and fp['pitched'] else None
            sustained = 0.96 * z['sustain'] / 10 < 20
        ev = sorted([(sec(n['t']), 1) for n in L] + [(sec(n['t'] + n['dur']), -1) for n in L]); cur = mx = 0
        for _, d in ev: cur += d; mx = max(mx, cur)
        on = sorted(set(round(sec(n['t']), 2) for n in L))
        V.append(dict(name=f"ch{c + 1} prog {M['progs'].get(c, 0)}" + (' drums' if drum else ''), ch=c, prog=M['progs'].get(c, 0), bank=M['banks'].get(c, {}),
                      drum=drum, notes=len(L), med=med, p10=float(np.percentile(pitches, 10)), p90=float(np.percentile(pitches, 90)),
                      density=len(on) / length, dur=float(np.mean([min(sec(n['dur']), 2.0) for n in L])), poly=mx, vec=vec, sustained=sustained,
                      first=sec(L[0]['t']) / length, last=sec(L[-1]['t']) / length))
    pcs = np.zeros(12)
    for n in M['notes']:
        if n['ch'] != 9: pcs[n['note'] % 12] += 1
    return dict(voices=V, seconds=length, rate16=1 / (spb / 4), pcs=(pcs / pcs.sum()).tolist(), nvoices=len(V),
                drum_density=next((v['density'] for v in V if v['drum']), 0))


def gax_stats(s, P, tune, tags, vecs):
    g = s['game']; iset = s['instruments']
    ev, times, secs = gax_song_events(s)
    if not ev or secs < 5: return None
    ins_ev = collections.defaultdict(list)
    for e in ev: ins_ev[e[3]].append(e)
    V = []; drum_ev = []; pcs = np.zeros(12)
    nxt = {}                                         # note length: until the next event on the channel
    bych = collections.defaultdict(list)
    for e in ev: bych[e[1]].append(e)
    for c, L in bych.items():
        for a, b in zip(L, L[1:]): nxt[id(a)] = b[0] - a[0]
        if L: nxt[id(L[-1])] = 1.0
    for ins, L in ins_ev.items():
        if ins == 0: continue
        key = f"{g}|{iset:x}|{ins}"; x = P[g]['inst'].get((iset, ins))
        if x is None: continue
        t = tune.get(key); fixed = bool(x['rows'] and x['rows'][0]['fixed'])
        if t is None and not fixed and not x.get('perc') and PT.get(key) is not None: t = PT[key] + 68.0   # sample-based tuning
        perc = t is None or fixed
        L = [e for e in L if e[2] != 1]
        if not L: continue
        if perc: drum_ev += L; continue
        pitches = [e[2] + e[4] + t for e in L]
        for p in pitches: pcs[int(round(p)) % 12] += 1
        rows_t = collections.Counter(round(e[0], 3) for e in L)
        env = x.get('envelope') or {}
        pts = sorted(env.get('points') or [(0, 255)])
        sustained = (x.get('looped') and (env.get('sustain', 255) != 255 or pts[-1][1] > 64))
        V.append(dict(name=f"ins {ins}", ins=ins, key=key, drum=False, notes=len(L), med=float(np.median(pitches)), p10=float(np.percentile(pitches, 10)),
                      p90=float(np.percentile(pitches, 90)), density=len(rows_t) / secs, dur=float(np.mean([min(nxt.get(id(e), 1.0), 2.0) for e in L])),
                      poly=max(rows_t.values()), vec=vecs.get(key), sustained=bool(sustained), chans=sorted({e[1] for e in L}),
                      first=L[0][0] / secs, last=L[-1][0] / secs, tag=tags.get(key, {}).get('family')))
    if drum_ev:
        on = collections.Counter(round(e[0], 3) for e in drum_ev)
        V.append(dict(name='drums', drum=True, notes=len(drum_ev), density=len(on) / secs, poly=max(on.values()), med=0, p10=0, p90=0,
                      dur=0.1, vec=None, sustained=None, ins_list=sorted({e[3] for e in drum_ev}), chans=sorted({e[1] for e in drum_ev}),
                      first=drum_ev[0][0] / secs, last=drum_ev[-1][0] / secs))
    fr = np.diff(times); fr = fr[fr > 0]
    return dict(game=g, file=s['file'], voices=V, seconds=secs, rows_per_s=float(1 / np.median(fr)) if len(fr) else 10, channels=len(s['chans']),
                pcs=(pcs / max(pcs.sum(), 1)).tolist(), nvoices=len(V), drum_density=next((v['density'] for v in V if v['drum']), 0),
                speeds=sorted({round(f * FR) for f in fr}))


def voice_cost(a, b):
    if a['drum'] != b['drum']: return 10.0, {}
    if a['drum']:
        d = abs(math.log2((a['density'] + 0.05) / (b['density'] + 0.05))) / 2 + abs(a['poly'] - b['poly']) / 6
        return d, dict(density=round(abs(math.log2((a['density'] + 0.05) / (b['density'] + 0.05))) / 2, 2))
    parts = {}
    parts['timbre'] = min(3.0, float(np.linalg.norm(np.array(a['vec']) - np.array(b['vec']))) / 2) if a['vec'] and b['vec'] else 1.0
    parts['register'] = abs(a['med'] - b['med']) / 12 + 0.5 * abs((a['p90'] - a['p10']) - (b['p90'] - b['p10'])) / 12
    parts['density'] = abs(math.log2((a['density'] + 0.02) / (b['density'] + 0.02))) / 2
    parts['length'] = abs(math.log2((a['dur'] + 0.02) / (b['dur'] + 0.02))) / 2
    parts['poly'] = abs(a['poly'] - b['poly']) / 3
    parts['sustain'] = 0.5 if (a['sustained'] is not None and b['sustained'] is not None and a['sustained'] != b['sustained']) else 0
    parts['span'] = (abs(a['first'] - b['first']) + abs(a['last'] - b['last'])) / 2
    W_ = dict(timbre=1.0, register=1.5, density=1.0, length=0.7, poly=0.7, sustain=0.5, span=0.5)
    return sum(W_[k] * v for k, v in parts.items()) / sum(W_.values()) * 3, parts


def song_distance(m, g):
    A = m['voices']; B = g['voices']
    w = np.array([math.sqrt(v['notes'] / sum(x['notes'] for x in A)) for v in A]); w = w / w.sum() * len(A)
    C = np.full((len(A), len(B) + len(A)), 0.0); parts = {}
    for i, a in enumerate(A):
        for j, b in enumerate(B):
            c, p = voice_cost(a, b); C[i, j] = c * w[i]; parts[(i, j)] = p
        C[i, len(B):] = 2.5 * w[i]                                  # unmatched MIDI voice
    r, c = linear_sum_assignment(C)
    match = [(A[i]['name'], B[j]['name'] if j < len(B) else None, round(float(C[i, j]), 2)) for i, j in zip(r, c)]
    vcost = float(C[r, c].sum()) / len(A)
    glob_ = dict(tempo=abs(math.log2(m['rate16'] / g['rows_per_s'])), length=abs(math.log2(m['seconds'] / g['seconds'])) / 2,
                 nvoices=abs(m["nvoices"] - g["nvoices"]) / 6, key=(1 - float(np.nan_to_num(np.corrcoef(m['pcs'], g['pcs'])[0, 1]))) / 2,
                 unused=max(0, len(B) - len(A)) / 6)
    return vcost + sum(glob_.values()), dict(voices=round(vcost, 3), **{k: round(v, 3) for k, v in glob_.items()}), match


if __name__ == '__main__':
    mid, sf2 = sys.argv[1:3]
    P = pickle.load(open('pal_all.pkl', 'rb')); tune = json.load(open('probe/tune.json')); PT.update(pickle.load(open('pal_tune_fixed.pkl', 'rb')))
    tags = json.load(open('tags_all.json')) if os.path.exists('tags_all.json') else {}
    if os.path.exists('vecs.pkl'): vecs = pickle.load(open('vecs.pkl', 'rb'))
    else:
        vecs = {}
        for g, h in P.items():
            for (iset, idx), x in h['inst'].items():
                r0 = x['rows'][0] if x['rows'] else None; slot = (max(r0['smp'], 1) - 1) if r0 else 0
                if slot >= len(x['blobs']): continue
                smp = (np.frombuffer(x['blobs'][slot], np.uint8).astype(float) - 128) / 128; sl = x['samples'][slot]
                ls, le = (sl['loop_start'], sl['loop_end']) if sl['loop_end'] > sl['loop_start'] else (None, None)
                fp = gmclass.fingerprint(smp, ls, le)
                if fp and fp['pitched']: vecs[f"{g}|{iset:x}|{idx}"] = gmclass.vec(fp).tolist()
        pickle.dump(vecs, open('vecs.pkl', 'wb'))
    # song artists from the gaxsim tags
    art = {}
    for p in glob.glob('../gaxsim/data/*.pkl'):
        d = pickle.load(open(p, 'rb'))
        for s in d['songs']: art[(d['name'], s['file'])] = s.get('artist') or ', '.join(d['artists'])
    m = midi_voices(mid, sf2)
    res = {'midi': m, 'songs': []}
    for g, h in P.items():
        for s in h['songs']:
            a = art.get((g, s['file']))
            if a not in ('Martin Schioeler', 'Manfred Linzner'): continue
            st = gax_stats(s, P, tune, tags, vecs)
            if not st: continue
            st['artist'] = a
            d, parts, match = song_distance(m, st); st.update(dist=round(d, 3), parts=parts, match=match)
            res['songs'].append(st)
    json.dump(res, open('songstats.json', 'w'))
    near = {}
    for a in ('Martin Schioeler', 'Manfred Linzner'):
        L = sorted([s for s in res['songs'] if s['artist'] == a], key=lambda s: s['dist'])
        near[a] = [dict(game=s['game'], file=s['file'], dist=s['dist'], parts=s['parts'], match=s['match'], seconds=round(s['seconds'], 1),
                        rows_per_s=round(s['rows_per_s'], 2), voices=s['nvoices'], channels=s['channels']) for s in L[:8]]
        print(a, len(L), 'songs')
        for s in L[:8]: print('  %.3f %-40s %-22s %s' % (s['dist'], s['game'][:40], s['file'][:22], s['parts']))
    json.dump(near, open('nearest.json', 'w'), indent=1)
