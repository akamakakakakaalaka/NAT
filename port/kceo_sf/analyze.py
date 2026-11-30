"""Channel-level arrangement patterns of the KCE Osaka-variant games, from the transcripts.
Per song: every note gets a role (drums / bass / lead / harmony) and the channel that played it (MP2000 mixer
PCM channel 0-5, PSG pulse 1/2, wave, noise). Summed per game: which channel types carry which role, voices,
palette, tempo, dynamics, pan, loop shape.
usage: analyze.py <trans dir> <catalogue.json> <out.json> <out.md>"""
import sys, os, glob, json, pickle, collections
import numpy as np
FPS = 59.7275


def tempo(onsets):
    """beat period (frames) from the onset autocorrelation, 60-200 BPM"""
    if len(onsets) < 16: return None
    T = max(onsets) + 1; x = np.zeros(T); x[onsets] = 1
    lags = np.arange(int(FPS * 60 / 200), int(FPS * 60 / 60) + 1)
    ac = np.array([(x[:-l] * x[l:]).sum() for l in lags])
    return float(lags[int(ac.argmax())])


def song_roles(notes, cat_game):
    """role of every note: drums (hit samples, noise), bass (lowest pitched voice), lead (highest), harmony"""
    out = []
    pitched = [n for n in notes if n.get('midi') is not None and n['kind'] != 'noise' and
               (n['kind'] != 'pcm' or cat_game.get(f"{n['wave']:08x}", {}).get('pitched', True))]
    by_frame = collections.defaultdict(list)
    for n in pitched:
        for f in range(n['f0'], min(n['f1'], n['f0'] + 1) + 1): by_frame[f].append(n)
    active = []
    events = sorted(pitched, key=lambda n: n['f0'])
    # sounding set at each onset
    i = 0; sounding = []
    role = {}
    for n in events:
        sounding = [m for m in sounding if m['f1'] > n['f0']] + [n]
        ms = sorted(sounding, key=lambda m: m['midi'])
        if len(ms) == 1: role[id(n)] = 'lead' if n['midi'] >= 60 else 'bass'
        elif n is ms[0] and n['midi'] < 60: role[id(n)] = 'bass'
        elif n is ms[-1]: role[id(n)] = 'lead'
        else: role[id(n)] = 'harmony'
    for n in notes:
        r = role.get(id(n), 'drums')
        out.append((n, r))
    return out


def chan_type(n):
    return 'pcm' if n['kind'] == 'pcm' else {'sq1': 'pulse', 'sq2': 'pulse'}.get(n['kind'], n['kind'])


def main(tdir, catp, outj, outm):
    cat = json.load(open(catp))
    R = {}
    for pk in sorted(glob.glob(os.path.join(tdir, '*.pkl'))):
        G = pickle.load(open(pk, 'rb')); game = G['game']
        cg = {k.split(':', 1)[1]: v for k, v in cat['pcm'].items() if v['game'] == game}
        role_ch = collections.Counter(); voices = []; pcm_voices = []; tempos = []; palette = []; dyn = []; pans = []
        intro = []; loops = []; per_song = []
        for s in G['songs']:
            N = s['notes']
            if len(N) < 20: continue
            rs = song_roles(N, cg)
            for n, r in rs: role_ch[(r, chan_type(n))] += n['f1'] - n['f0']
            # polyphony at onsets
            ev = sorted([(n['f0'], 1, n['kind'] == 'pcm') for n in N] + [(n['f1'], -1, n['kind'] == 'pcm') for n in N])
            cur = curp = 0; mx = mxp = 0
            for t, d, p in ev:
                cur += d; curp += d if p else 0; mx = max(mx, cur); mxp = max(mxp, curp)
            voices.append(mx); pcm_voices.append(mxp)
            bp = tempo(sorted(set(n['f0'] for n in N)))
            if bp: tempos.append(60 * FPS / bp)
            palette.append(len(set((n['wave'] if n['kind'] == 'pcm' else n['kind']) for n in N)))
            dyn += [n['level'] for n in N if n['kind'] == 'pcm']
            pans += [(n['lr'][1] - n['lr'][0]) / max(1, sum(n['lr'])) for n in N if n.get('lr')]
            if s['loop']: intro.append(s['loop'][0] / FPS); loops.append(s['loop'][1] / FPS)
            per_song.append(dict(label=s['label'], listed=s['listed'], voices=mx, pcm_voices=mxp, palette=palette[-1],
                                 bpm=round(60 * FPS / bp, 1) if bp else None,
                                 roles={f'{r}/{c}': v for (r, c), v in collections.Counter({(r, chan_type(n)): 1 for n, r in rs}).items()}))
        tot = collections.defaultdict(float)
        for (r, c), v in role_ch.items(): tot[r] += v
        share = {r: {c: round(v / tot[r], 3) for (rr, c), v in role_ch.items() if rr == r} for r in tot}
        R[game] = dict(songs=len(per_song), role_by_channel=share,
                       voices_med=float(np.median(voices)) if voices else 0, voices_max=int(max(voices)) if voices else 0,
                       pcm_voices_med=float(np.median(pcm_voices)) if pcm_voices else 0, palette_med=float(np.median(palette)) if palette else 0,
                       bpm_med=float(np.median(tempos)) if tempos else None, bpm_iqr=[float(np.percentile(tempos, 25)), float(np.percentile(tempos, 75))] if tempos else None,
                       level_med=float(np.median(dyn)) if dyn else None, pan_spread=float(np.mean(np.abs(pans))) if pans else 0.0,
                       stereo_notes=float(np.mean(np.abs(pans) > 0.2)) if pans else 0.0,
                       intro_med_s=float(np.median(intro)) if intro else None, loop_med_s=float(np.median(loops)) if loops else None,
                       per_song=per_song)
    json.dump(R, open(outj, 'w'), indent=1)
    L = ['# Channel-level arrangement patterns of the KCE Osaka MP2000-variant games', '',
         'Share of each role\'s note time carried by each channel type (PCM = MP2000 mixer channels; pulse, wave, noise = the Game Boy PSG, driven by the game\'s own sequencer).', '']
    L.append('| game | songs | voices (median / max) | PCM voices | palette | BPM | drums | bass | lead | harmony | stereo notes |')
    L.append('| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |')
    fmt = lambda d: ', '.join(f'{k} {v:.0%}' for k, v in sorted(d.items(), key=lambda x: -x[1]) if v >= 0.05)
    for g, r in R.items():
        rb = r['role_by_channel']
        L.append(f"| {g} | {r['songs']} | {r['voices_med']:.0f} / {r['voices_max']} | {r['pcm_voices_med']:.0f} | {r['palette_med']:.0f} | "
                 f"{r['bpm_med'] or 0:.0f} | {fmt(rb.get('drums', {}))} | {fmt(rb.get('bass', {}))} | {fmt(rb.get('lead', {}))} | "
                 f"{fmt(rb.get('harmony', {}))} | {r['stereo_notes']:.0%} |")
    open(outm, 'w').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    main(*sys.argv[1:5])
