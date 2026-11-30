"""Label every unique KCEO sound (samples with identical PCM across games are one sound) with what it is.
First pass: rules over what the sound is made of (harmonic profile at the pitch the games play it, odd/even balance,
inharmonicity, brightness relative to pitch, noisiness, low-end share, its own decay / loop) and how the games use it
(role, register, chords, note lengths, the envelope they give it, vibrato). The result is reviewed by hand
(labels_review.json overrides it).
usage: labels.py <catalogue dir> <usage.json> <out dir> [skip game ...]"""
import sys, os, json, hashlib, math, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from review import play, SR, nn


def analyse(y, f0):
    y = y - np.mean(y)                                  # 8-bit samples often carry a DC offset
    if len(y) < 1024: y = np.pad(y, (0, 1024 - len(y)))
    env = np.sqrt(np.convolve(y ** 2, np.ones(220) / 220, 'same')) + 1e-9
    pk = int(env.argmax()); peak = env[pk]
    t25 = np.where(env[pk:] < peak * 0.25)[0]; own_decay = (t25[0] / SR) if len(t25) else len(env[pk:]) / SR
    seg = y[pk:pk + 4096] if len(y) - pk >= 2048 else y[:4096]
    S = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), 32768)) + 1e-9; f = np.fft.rfftfreq(32768, 1 / SR); P = S ** 2
    hp = []; hen = 0.0
    for h in range(1, 13):
        band = (f > h * f0 * 0.97) & (f < h * f0 * 1.03)
        if h * f0 < SR / 2 - 300 and band.any():
            hp.append(10 * math.log10(P[band].sum())); hen += P[band].sum()
        else: hp.append(None)
    top = max(v for v in hp if v is not None)
    hpr = [round(v - top, 1) if v is not None else -60 for v in hp]
    odd = np.mean([10 ** (hpr[i] / 10) for i in (2, 4, 6) if hpr[i] > -60] or [1e-6])
    even = np.mean([10 ** (hpr[i] / 10) for i in (1, 3, 5) if hpr[i] > -60] or [1e-6])
    flat = float(np.exp(np.log(S[f < 8000]).mean()) / S[f < 8000].mean())
    cen = float((P * f).sum() / P.sum())
    return dict(hp=hpr[:8], odd_even_db=round(10 * math.log10(odd / even), 1), harmonic=round(float(hen / P.sum()), 2),
                flat=round(flat, 3), cen_ratio=round(cen / f0, 1), centroid=round(cen), low=round(float(P[f < 180].sum() / P.sum()), 2),
                own_decay_s=round(own_decay, 2))


def rules(x):
    """first guess: (label, confidence, why)"""
    r = x['roles']; e = x['env']; a = x['a']; reg = x['median']
    bass = r.get('bass', 0); lead = r.get('lead', 0); harm = r.get('harmony', 0); drums = r.get('drums', 0)
    looped = x['looped']; sustained = looped and e['sustain'] > -6 and e['decay'] < 0.6
    decays = (not looped) or e['decay'] >= 0.6 or e['sustain'] <= -12
    pure = a['hp'][1] < -15 and a['hp'][2] < -15
    rich = sum(1 for v in a['hp'][1:6] if v > -18) >= 4
    oddy = a['odd_even_db'] > 6
    if not x['pitched']:
        lo, fl, cen, dec = a['low'], a['flat'], a['centroid'], a['own_decay_s']
        L = x['length_s']
        if x['issa_clip']: return 'voice_clip', 0.6, 'one of ISS Advance\'s 0.5 s speech / chant clips'
        if L > 1.2 and fl > 0.25: return 'crowd', 0.5, 'long noisy hit'
        if lo > 0.45 and dec < 0.6: return 'kick', 0.7, 'low-frequency thump'
        if lo > 0.35: return 'tom_low', 0.5, 'low resonant hit'
        if fl > 0.3 and cen > 5000: return ('hat_closed' if dec < 0.12 else 'hat_open' if dec < 0.5 else 'cymbal_crash'), 0.6, 'bright noise'
        if fl > 0.2 and 1200 < cen <= 5000: return ('snare' if dec < 0.4 else 'cymbal_crash'), 0.55, 'mid noise burst'
        if a['harmonic'] > 0.5 and dec < 0.15: return ('woodblock' if cen < 2500 else 'claves'), 0.4, 'short pitched click'
        if a['harmonic'] > 0.4: return ('cowbell' if cen < 3000 else 'triangle'), 0.35, 'pitched metallic hit'
        return 'sfx_misc', 0.3, 'unclassified hit'
    if bass >= 0.5 and reg <= 57:
        if sustained:
            return ('bass_synth', 0.55, 'sustained bass') if rich or oddy else ('bass_synth', 0.45, 'pure sustained bass')
        if pure: return 'bass_acoustic', 0.45, 'round decaying bass'
        return ('bass_pick' if a['cen_ratio'] > 6 else 'bass_finger'), 0.5, 'plucked bass'
    if decays:
        if a['harmonic'] < 0.55 and a['cen_ratio'] > 4 and reg >= 72: return 'bell', 0.45, 'inharmonic bright decay'
        if pure and reg >= 72: return ('glockenspiel' if reg >= 84 else 'celesta'), 0.45, 'pure high decay'
        if pure: return ('marimba' if a['own_decay_s'] < 0.5 else 'vibraphone'), 0.45, 'pure decaying'
        if a['own_decay_s'] < 0.15 or (x['dur'] < 6 and e['release'] > 1.5): return 'pizzicato', 0.4, 'very short pluck'
        if a['cen_ratio'] > 9: return 'harpsichord', 0.4, 'very bright pluck'
        if x['chord'] > 0.15 or (40 <= reg <= 76 and harm > 0.4): return 'piano', 0.45, 'rich decaying, chords'
        return 'guitar_clean', 0.4, 'rich decaying line'
    # sustained voices
    if pure: return ('flute' if reg >= 64 else 'voice_ooh' if harm > 0.4 else 'ocarina'), 0.45, 'pure sustained'
    if oddy and not rich: return ('clarinet' if a['cen_ratio'] < 4 else 'square_lead'), 0.4, 'odd harmonics'
    if a['flat'] > 0.15 and harm > 0.4: return 'choir', 0.35, 'breathy sustained harmony'
    if x['chord'] > 0.2 or harm > 0.55:
        return ('strings' if a['cen_ratio'] < 7 else 'synth_strings'), 0.45, 'rich sustained chords'
    if lead > 0.5:
        if x['vib'] > 8: return ('trumpet' if a['cen_ratio'] > 5 else 'sax'), 0.4, 'rich lead with vibrato'
        return ('saw_lead' if a['cen_ratio'] > 7 else 'trumpet'), 0.35, 'rich lead'
    return ('organ' if x['vib'] < 2 and x['env']['decay'] == 0 else 'strings'), 0.3, 'rich sustained'


def main(cdir, usagep, out, skip):
    cat = json.load(open(os.path.join(cdir, 'catalogue.json'))); U = json.load(open(usagep))
    shifts = json.load(open(os.path.join(cdir, 'sample_shift.json'))) if os.path.exists(os.path.join(cdir, 'sample_shift.json')) else {}
    sounds = collections.defaultdict(list)
    for k, e in cat['pcm'].items():
        if e['game'] in skip: continue
        d = np.load(os.path.join(cdir, 'pcm', e['file']))
        sounds[hashlib.md5(d.tobytes()).hexdigest()[:10]].append(k)
    rows = {}
    for h, keys in sounds.items():
        es = [cat['pcm'][k] for k in keys]; us = [U.get(k) for k in keys if U.get(k)]
        e = max(es, key=lambda e: e['notes']); k0 = keys[es.index(e)]
        roles = collections.Counter()
        for u in us:
            for r, v in u['roles'].items(): roles[r] += v * u['notes']
        tot = sum(roles.values()) or 1
        mids = [x['midi_med'] for x in es if x['midi_med'] is not None]
        med = float(np.median(mids)) if mids else 60.0
        pcm8 = np.load(os.path.join(cdir, 'pcm', e['file']))
        root = e.get('root', 60 + e['tuning_offset'] + shifts.get(k0, 0))
        target = med if e['pitched'] else root
        y = play(pcm8, e['rate'], e['loop_start'], e['looped'], 2 ** ((target - root) / 12), 1.5)
        a = analyse(y, 440 * 2 ** ((target - 69) / 12))
        u0 = U.get(k0) or {}
        x = dict(sound=h, keys=keys, games=sorted({cat['pcm'][k]['game'] for k in keys}), notes=sum(z['notes'] for z in es),
                 pitched=e['pitched'], looped=e['looped'], length_s=round(len(pcm8) / e['rate'], 2), loop_cycles=None,
                 median=med, range=f"{nn(min(z['midi_lo'] for z in es if z['midi_lo'] is not None) if mids else None)}-"
                                   f"{nn(max(z['midi_hi'] for z in es if z['midi_hi'] is not None) if mids else None)}",
                 roles={r: round(v / tot, 2) for r, v in roles.most_common()}, chord=max([u['chord_share'] for u in us] or [0]),
                 doubled=sum([u['doubled'] for u in us], [])[:3], vib=max([u['vibrato_cents'] for u in us] or [0]),
                 env=u0.get('envelope') or dict(hold=0, decay=0, sustain=0, release=1), dur=e['dur_med'], a=a)
        x['issa_clip'] = x['games'] == ['International Superstar Soccer Advance'] and not e['pitched'] and 0.45 <= x['length_s'] <= 0.6
        lab, conf, why = rules(x)
        x.update(label=lab, conf=conf, why=why)
        rows[h] = x
    json.dump(rows, open(os.path.join(out, 'labels_auto.json'), 'w'), indent=1)
    # readable table, grouped by first-guess label
    with open(os.path.join(out, 'labels_table.txt'), 'w') as f:
        for lab in sorted({r['label'] for r in rows.values()}):
            grp = sorted((r for r in rows.values() if r['label'] == lab), key=lambda r: r['median'])
            f.write(f'== {lab} ({len(grp)})\n')
            for r in grp:
                a = r['a']; e = r['env']
                f.write(f"{r['sound']} {'/'.join(g.split()[-1] if 'Pocket' in g else g[:4] for g in r['games'])[:14]:14s} n{r['notes']:<5d} {r['range']:9s} "
                        f"med{nn(r['median']):4s} {'L' if r['looped'] else '1'} {r['length_s']:4.2f}s dur{r['dur']:<4.0f} "
                        f"roles {','.join(f'{k[0]}{int(v*100)}' for k, v in r['roles'].items())[:20]:20s} ch{r['chord']:.2f} vib{r['vib']:<4.0f} "
                        f"env h{e['hold']} d{e['decay']} s{e['sustain']} r{e['release']} | hp{a['hp'][:6]} oe{a['odd_even_db']} "
                        f"harm{a['harmonic']} flat{a['flat']} cr{a['cen_ratio']} low{a['low']} own{a['own_decay_s']}\n")
    print(len(rows), 'sounds;', collections.Counter(r['label'] for r in rows.values()).most_common())


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], set(sys.argv[4:]))
