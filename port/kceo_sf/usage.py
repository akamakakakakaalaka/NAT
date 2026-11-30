"""Per instrument, from the transcripts: how the games use it (roles, register, note lengths, chords, doubling) and the
envelope they give it, measured from the per-frame volume (PCM: the mixer volume trace; PSG: the register volume with
the Game Boy hardware envelope simulated).
Envelope model (per frame, 59.73 Hz): instant attack, hold H frames, then a dB-linear decay of D dB/frame to a sustain
level S (dB below the peak), and after the note ends a release of R dB/frame - exactly SoundFont's envelope shape.
usage: usage.py <trans dir> <catalogue.json> <out.json> [skip game ...]"""
import sys, os, glob, json, pickle, math, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from analyze import song_roles
from catalogue import psg_key
FPS = 59.7275


def psg_effective(n):
    """the volume the Game Boy actually plays: each register write restarts the hardware envelope from its value"""
    env = n['env'] or []; e = n.get('nrenv', 0) or 0; step = e & 7; up = (e >> 3) & 1
    out = []; v0 = None; t0 = 0
    for t, v in enumerate(env):
        if v0 is None or v != v0: v0, t0 = v, t
        if step and n['kind'] != 'wave':
            k = int((t - t0) * 64 / (FPS * step))
            v = min(15, v0 + k) if up else max(0, v0 - k)
        out.append(v)
    return out


def fit_envelope(traces, durs, rel_traces):
    """hold (frames), decay (dB/frame), sustain (dB), release (dB/frame) from many notes' volume traces"""
    held = collections.defaultdict(list)
    for tr, d in zip(traces, durs):
        tr = [x for x in tr[:d]]
        if not tr: continue
        pk = max(tr[:4] or tr)
        if pk <= 0: continue
        start = next((i for i, x in enumerate(tr) if x >= 0.9 * pk), 0)
        for k in range(start, d):
            if k < len(tr) and tr[k] > 0: held[k - start].append(20 * math.log10(tr[k] / pk))
    ks = sorted(k for k, v in held.items() if len(v) >= max(3, len(traces) // 20))
    if not ks: return dict(hold=0, decay=0.0, sustain=0.0, release=0.5, frames=0)
    curve = np.array([np.median(held[k]) for k in ks])
    hold = next((i for i, c in enumerate(curve) if c < -0.8), len(curve))
    sus = float(np.median(curve[-max(1, len(curve) // 5):]))
    if hold < len(curve) and sus < -0.8:
        reach = next((i for i in range(hold, len(curve)) if curve[i] <= sus + 0.5), len(curve) - 1)
        decay = abs(sus) / max(1, reach - hold)
    else:
        decay = 0.0
    rel = []
    for tr in rel_traces:
        if len(tr) >= 3 and tr[0] > 0:
            k = min(len(tr) - 1, 8)
            if tr[k] > 0: rel.append(20 * math.log10(tr[0] / tr[k]) / k)
    return dict(hold=int(hold), decay=round(float(decay), 3), sustain=round(sus, 2), release=round(float(np.median(rel)), 3) if rel else 2.0,
                frames=int(ks[-1]), curve=[round(float(c), 1) for c in curve[:64]])


def main(tdir, catp, outp, skip):
    cat = json.load(open(catp)); out = {}
    for pk in sorted(glob.glob(os.path.join(tdir, '*.pkl'))):
        G = pickle.load(open(pk, 'rb')); game = G['game']
        if game in skip: continue
        cg = {k.split(':', 1)[1]: v for k, v in cat['pcm'].items() if v['game'] == game}
        U = collections.defaultdict(lambda: dict(roles=collections.Counter(), chord=0, solo=0, notes=0, traces=[], durs=[], rel=[], vib=[],
                                                 lead_with=collections.Counter(), tails=[]))
        for s in G['songs']:
            N = s['notes']
            if len(N) < 5: continue
            rs = song_roles(N, cg)
            starts = collections.defaultdict(list)
            for n, r in rs: starts[n['f0']].append(n)
            for n, r in rs:
                if n['kind'] == 'pcm': key = f"{game}:{n['wave']:08x}"; kind = 'pcm'
                elif n['kind'] in ('sq1', 'sq2'): key = f"{game}:{psg_key(n)}"; kind = 'pulse'
                elif n['kind'] == 'wave': key = f"{game}:{n.get('timbre', 0)}"; kind = 'wave'
                else: key = f"{game}:{psg_key(n)}"; kind = 'noise'
                u = U[(kind, key)]; u['roles'][r] += 1; u['notes'] += 1
                same = [m for m in starts[n['f0']] if m is not n and m.get('midi') is not None and n.get('midi') is not None]
                if any(m['kind'] == n['kind'] and (m['wave'] == n['wave']) for m in same): u['chord'] += 1
                for m in same:
                    iv = abs(round(m['midi'] - n['midi'])) if n.get('midi') is not None else None
                    if iv in (0, 12, 24): u['lead_with'][('pcm' if m['kind'] == 'pcm' else m['kind'], iv)] += 1
                d = n['f1'] - n['f0']
                if len(u['traces']) < 400:
                    if kind == 'pcm' and n.get('vtrace'):
                        u['traces'].append(n['vtrace']); u['durs'].append(d); u['rel'].append(n['vtrace'][d:d + 12])
                    elif kind != 'pcm':
                        u['traces'].append(psg_effective(n)); u['durs'].append(d)
                if kind == 'pcm' and n.get('vtrace') and len(u['tails']) < 2000:
                    u['tails'].append(max(0, len(n['vtrace']) - d))     # frames the channel still sounds after key-off
                # vibrato: pitch modulation inside the note (PCM frequency trace / PSG pitch)
                tr = None
                if kind == 'pcm' and n.get('freqs') and n.get('freq') and d >= 16:
                    tr = [12 * math.log2(f / n['freq']) for f in n['freqs'][4:d] if f > 0]
                elif kind != 'pcm' and n.get('pitch') and d >= 16:
                    tr = [(p - n['pitch'][0]) / 256 for p in n['pitch'][4:d]]
                if tr and len(tr) > 8 and len(u['vib']) < 300: u['vib'].append(float(np.std(tr)))
        for (kind, key), u in U.items():
            env = fit_envelope(u['traces'], u['durs'], u['rel'])
            if kind != 'pcm': env['release'] = 6.0       # the PSG stops at once when the channel is cut
            tot = sum(u['roles'].values())
            out[key] = dict(kind=kind, game=game, notes=u['notes'], roles={r: round(c / tot, 3) for r, c in u['roles'].items()},
                            chord_share=round(u['chord'] / max(1, u['notes']), 3),
                            doubled=[f'{k[0]}@{k[1]}:{c}' for k, c in u['lead_with'].most_common(3)],
                            vibrato_cents=round(100 * float(np.median(u['vib'])), 1) if u['vib'] else 0.0, envelope=env,
                            tail_frames=float(np.median(u['tails'])) if u['tails'] else None)
        print(game, len([k for k in out if k.startswith(game + ':')]), 'instruments', flush=True)
    json.dump(out, open(outp, 'w'), indent=1)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], set(sys.argv[4:]))
