"""A closer look at how the KCE Osaka-variant games arrange their music at the channel level (true pitches, labelled
instruments), for the arranger:
  - who plays what: roles (drums / bass / lead / harmony) by channel type and by instrument label;
  - layering: notes struck together on the same pitch class by different instruments, their true interval (unison,
    octave, two octaves...) and the instrument pairs that do it;
  - echo: a part repeated by another channel a fixed number of frames later and quieter;
  - arpeggios: fast cycling notes (chords spread over time) and the channels that play them;
  - articulation: gate (note length / time to the next note) by role and instrument;
  - vibrato: depth and delay by role and channel type;
  - the PSG: pulse duty by role, the wave channel's patterns by role, noise settings by drum role;
  - drums: hits by label, PCM vs noise, hi-hat subdivision; pan and level spread by role.
usage: patterns.py <work dir> <out.json> <out.md>"""
import sys, os, glob, json, pickle, collections, math, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from analyze import song_roles, tempo
from catalogue import psg_key
FPS = 59.7275
SKIP = {'International Superstar Soccer'}


def chan_type(n):
    return {'sq1': 'pulse', 'sq2': 'pulse'}.get(n['kind'], n['kind'])


def pct(c):
    t = sum(c.values()) or 1
    return {k: round(v / t, 3) for k, v in c.most_common()}


def main(W, outj, outm):
    cat = json.load(open(os.path.join(W, 'cat', 'catalogue.json')))
    L = json.load(open(os.path.join(W, 'labels_auto.json'))); N = json.load(open(os.path.join(W, 'labels.json')))
    key_label = {k: N[h]['label'] for h, x in L.items() for k in x['keys']}
    res = {}
    pooled = collections.defaultdict(collections.Counter); pooled_l = collections.defaultdict(list)
    for pk in sorted(glob.glob(os.path.join(W, 'trans', '*.pkl'))):
        G = pickle.load(open(pk, 'rb')); game = G['game']
        if game in SKIP: continue
        cg = {k.split(':', 1)[1]: v for k, v in cat['pcm'].items() if v['game'] == game}
        C = collections.defaultdict(collections.Counter); Lst = collections.defaultdict(list)
        for s in G['songs']:
            notes = [n for n in s['notes'] if n.get('midi') is not None or n['kind'] == 'noise']
            if len(notes) < 10: continue
            rs = song_roles(s['notes'], cg)
            role = {id(n): r for n, r in rs}
            def lab(n):
                if n['kind'] == 'pcm': return key_label.get(f"{game}:{n['wave']:08x}", '?')
                if n['kind'] in ('sq1', 'sq2'): return f"pulse{psg_key(n)[0]}"
                return 'wave' if n['kind'] == 'wave' else 'noise'
            bpf = tempo(sorted(set(n['f0'] for n in s['notes']))) or 30
            # parts: one per instrument (PCM sample / PSG channel)
            parts = collections.defaultdict(list)
            for n in s['notes']:
                pid = (n['kind'], n['wave']) if n['kind'] == 'pcm' else (n['kind'],)
                parts[pid].append(n)
            for pid in parts: parts[pid].sort(key=lambda n: n['f0'])
            for n in s['notes']:
                r = role.get(id(n), 'drums' if n['kind'] == 'noise' else None)
                if r is None: continue
                C['role_chan'][f"{r}|{chan_type(n)}"] += 1; C['role_label'][f"{r}|{lab(n)}"] += 1
                if n['kind'] in ('sq1', 'sq2'): C['pulse_duty'][f"{r}|{psg_key(n)[0]}"] += 1
                if n['kind'] == 'wave': C['wave_pattern'][f"{r}|{n.get('timbre', 0)}"] += 1
                if n['kind'] == 'noise': C['noise_setting'][psg_key(n)[:2]] += 1
                if n.get('lr'):
                    L_, R_ = n['lr']; Lst[f'pan|{r}'].append((R_ - L_) / max(1, L_ + R_))
            # layering: same onset frame, same pitch class, different instrument
            by_f = collections.defaultdict(list)
            for n in s['notes']:
                if n.get('midi') is not None and n['kind'] != 'noise': by_f[n['f0']].append(n)
            for f0, ns in by_f.items():
                for i, a in enumerate(ns):
                    for b in ns[i + 1:]:
                        if (a['kind'], a.get('wave')) == (b['kind'], b.get('wave')): continue
                        iv = round(a['midi'] - b['midi'])
                        if iv % 12: continue
                        hi, lo = (a, b) if iv >= 0 else (b, a)
                        typ = '-'.join(sorted(['pcm' if x['kind'] == 'pcm' else 'psg' for x in (a, b)]))
                        C['layer_interval'][f"{typ}|{abs(iv)}"] += 1
                        C['layer_pair'][f"{lab(hi)}>{lab(lo)}|{abs(iv)}"] += 1
                        C['layer_role'][f"{role.get(id(a), '?')}|{abs(iv)}"] += 1
            # echo: part B repeats part A's pitches d frames later, quieter
            pl = [p for p in parts.values() if len(p) >= 12 and p[0].get('midi') is not None and p[0]['kind'] != 'noise']
            for A in pl:
                onA = {(n['f0'], round(n['midi'])): n for n in A}
                for B in pl:
                    if B is A: continue
                    ds = collections.Counter()
                    for n in B:
                        for d in range(2, 31):
                            if (n['f0'] - d, round(n['midi'])) in onA: ds[d] += 1; break
                    if not ds: continue
                    d, c = ds.most_common(1)[0]
                    if c >= 0.6 * len(B) and c >= 8:
                        la = np.median([x['level'] for x in A]); lb = np.median([x['level'] for x in B])
                        if lb < la * 0.95:
                            C['echo'][f"{lab(A[0])}>{lab(B[0])}"] += c; Lst['echo_delay_frames'].append(d); Lst['echo_level_ratio'].append(lb / max(1, la))
                            Lst['echo_delay_beats'].append(d / bpf)
            # arpeggios: >= 6 consecutive notes of <= 3 frames on one part, cycling <= 4 pitch classes
            for pid, P in parts.items():
                if P[0]['kind'] == 'noise': continue
                run = []
                def flush(run):
                    if len(run) >= 6 and len({round(x['midi']) % 12 for x in run}) <= 4 and len({round(x['midi']) for x in run}) >= 2:
                        C['arpeggio_chan'][chan_type(run[0])] += len(run); C['arpeggio_label'][lab(run[0])] += len(run)
                        Lst['arpeggio_step'].append(float(np.median([x['f1'] - x['f0'] for x in run])))
                for n in P:
                    if n.get('midi') is None: flush(run); run = []; continue
                    if n['f1'] - n['f0'] <= 3 and (not run or n['f0'] - run[-1]['f1'] <= 1): run.append(n)
                    else: flush(run); run = [n] if n['f1'] - n['f0'] <= 3 else []
                flush(run)
                C['notes_chan'][chan_type(P[0])] += len(P)
            # articulation: gate = duration / time to the part's next onset
            for pid, P in parts.items():
                for a, b in zip(P, P[1:]):
                    ioi = b['f0'] - a['f0']
                    if 0 < ioi <= 4 * bpf:
                        r = role.get(id(a), 'drums' if a['kind'] == 'noise' else '?')
                        Lst[f'gate|{r}'].append(min(1.5, (a['f1'] - a['f0']) / ioi))
                        if r != 'drums': Lst[f'gate_label|{lab(a)}'].append(min(1.5, (a['f1'] - a['f0']) / ioi))
                    if a['kind'] == 'noise' or (a['kind'] == 'pcm' and key_label.get(f"{game}:{a['wave']:08x}", '').startswith('hat')):
                        if 0 < ioi <= 2 * bpf: Lst['hat_ioi_beats'].append(round(ioi / bpf * 4) / 4)
            # vibrato: pitch modulation (cents) and its delay, notes of >= 24 frames
            for n in s['notes']:
                d = n['f1'] - n['f0']
                if d < 24 or n.get('midi') is None: continue
                if n['kind'] == 'pcm' and n.get('freqs') and n.get('freq'):
                    tr = np.array([1200 * math.log2(f / n['freq']) for f in n['freqs'][:d] if f > 0])
                elif n['kind'] != 'pcm' and n.get('pitch'):
                    tr = (np.array(n['pitch'][:d], float) - n['pitch'][0]) / 256 * 100
                else: continue
                if len(tr) < 24: continue
                tr = tr - np.median(tr[:4])
                dev = np.abs(tr) > 8
                r = role.get(id(n), '?')
                if dev.any() and np.std(tr) > 4:
                    Lst[f'vib_depth|{r}|{chan_type(n)}'].append(float(np.std(tr[int(np.argmax(dev)):])))
                    Lst[f'vib_delay|{r}'].append(int(np.argmax(dev)))
                    zc = np.sum(np.diff(np.sign(tr[int(np.argmax(dev)):] - np.mean(tr[int(np.argmax(dev)):]))) != 0)
                    Lst[f'vib_rate_hz|{r}'].append(zc / 2 / max(1, len(tr) - int(np.argmax(dev))) * FPS)
                    C['vib_share'][f'{r}|yes'] += 1
                else: C['vib_share'][f'{r}|no'] += 1
            for n in s['notes']:
                r = role.get(id(n))
                if r and n['kind'] == 'pcm': Lst[f'level|{r}'].append(n['level'])
        out = {k: pct(v) for k, v in C.items()}
        for k, v in Lst.items():
            if v: out[k] = dict(median=round(float(np.median(v)), 3), p25=round(float(np.percentile(v, 25)), 3), p75=round(float(np.percentile(v, 75)), 3), n=len(v))
        res[game] = out
        for k, v in C.items(): pooled[k].update(v)
        for k, v in Lst.items(): pooled_l[k].extend(v)
        print(game, 'done', flush=True)
    P = {k: pct(v) for k, v in pooled.items()}
    for k, v in pooled_l.items():
        if v: P[k] = dict(median=round(float(np.median(v)), 3), p25=round(float(np.percentile(v, 25)), 3), p75=round(float(np.percentile(v, 75)), 3), n=len(v))
    res['_pooled'] = P
    json.dump(res, open(outj, 'w'), indent=1)
    # report
    top = lambda d, n=8: ', '.join(f'{k} {v:.0%}' for k, v in list(d.items())[:n])
    with open(outm, 'w') as f:
        f.write('# KCE Osaka-variant arrangement patterns (true pitches, labelled instruments)\n\n')
        f.write('Pooled over the ten games (ISS 1 left out). Shares are of notes.\n\n')
        sel = lambda d, pre: {k.split('|', 1)[1]: v for k, v in d.items() if k.startswith(pre + '|')}
        for r in ('lead', 'harmony', 'bass', 'drums'):
            rc = sel(P.get('role_chan', {}), r); t = sum(rc.values()) or 1
            rl = sel(P.get('role_label', {}), r); tl = sum(rl.values()) or 1
            f.write(f"**{r}**: by channel {top({k: v / t for k, v in rc.items()})}; by instrument {top({k: v / tl for k, v in rl.items()}, 10)}\n\n")
        f.write('## Layering\n\nSame-onset, same-pitch-class notes of two instruments, by true interval (semitones): '
                f"{top(P.get('layer_interval', {}), 12)}\n\nMost common pairs (higher > lower | interval): {top(P.get('layer_pair', {}), 14)}\n\n")
        f.write('## Echo\n\n' + (f"Pairs (source > echo): {top(P.get('echo', {}), 10)}; delay {P.get('echo_delay_frames')} frames "
                f"({P.get('echo_delay_beats')} beats), level ratio {P.get('echo_level_ratio')}\n\n" if P.get('echo') else 'none found\n\n'))
        f.write('## Arpeggios\n\n' + (f"Channels {top(P.get('arpeggio_chan', {}))}; instruments {top(P.get('arpeggio_label', {}))}; step {P.get('arpeggio_step')} frames\n\n" if P.get('arpeggio_chan') else 'none found\n\n'))
        f.write('## Articulation (gate = length / time to the next note)\n\n' + ''.join(f"- {r}: {P.get('gate|' + r)}\n" for r in ('lead', 'harmony', 'bass', 'drums')) + '\n')
        f.write('## Vibrato\n\n' + ''.join(f"- {k.split('|', 1)[1]}: depth {v} cents\n" for k, v in P.items() if k.startswith('vib_depth|')) +
                ''.join(f"- delay {k.split('|')[1]}: {v} frames\n" for k, v in P.items() if k.startswith('vib_delay|')) +
                ''.join(f"- rate {k.split('|')[1]}: {v} Hz\n" for k, v in P.items() if k.startswith('vib_rate_hz|')) + '\n')
        f.write('## The PSG\n\n' + f"Pulse duty by role (0 = 12.5 %, 1 = 25 %, 2 = 50 %, 3 = 75 %): {top(P.get('pulse_duty', {}), 12)}\n\n"
                f"Wave channel patterns by role: {top(P.get('wave_pattern', {}), 10)}\n\nNoise settings (NR43): {top(P.get('noise_setting', {}), 10)}\n\n")
        f.write('## Drums\n\n' + f"Hits by instrument: {top(sel(P.get('role_label', {}), 'drums'), 14)}\n\nHi-hat / noise spacing (beats): {P.get('hat_ioi_beats')}\n\n")
        f.write('## Pan and level\n\n' + ''.join(f"- {k}: {v}\n" for k, v in P.items() if k.startswith(('pan|', 'level|'))) + '\n')
        f.write('## Per game\n\n')
        for g, o in res.items():
            if g == '_pooled': continue
            rc = o.get('role_chan', {})
            f.write(f"**{g}**: lead {top(sel(rc, 'lead'), 4)}; bass {top(sel(rc, 'bass'), 4)}; drums {top(sel(rc, 'drums'), 4)}; "
                    f"layer intervals {top(o.get('layer_interval', {}), 5)}; echo {'yes' if o.get('echo') else 'no'}; arpeggios {o.get('arpeggio_step', {}).get('n', 0)} runs\n\n")
    print('wrote', outj, outm)


if __name__ == '__main__':
    main(*sys.argv[1:4])
