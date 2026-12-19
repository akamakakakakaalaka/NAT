#!/usr/bin/env python3
"""Write report.md (and wave_shapes.png) from rank.py's summary.json, the Natsume per-song stats and the
catalog cross-check.

usage: report.py <results dir> <natsume.jsonl> [<catalog_check.csv>]
"""
import json, os, sys, csv, collections, math, re
import numpy as np

CATN = dict(hw='Hardware handling', psg_use='PSG channel use', psg_adsr='PSG ADSR', wave='Wave-channel shape',
            psg_loud='PSG loudness', share='Shared PCM recordings', loop='PCM loop patterns', pcm_adsr='PCM ADSR',
            pcm_use='PCM channel use', pcm_loud='PCM loudness', rate='PCM sample rate')
ORDER = list(CATN)


def fmt(v, k=''):
    if v is None: return '–'
    if isinstance(v, dict):
        items = sorted(v.items(), key=lambda x: -x[1])
        return ', '.join(f'{a} {b * 100:.0f}%' for a, b in items if b >= 0.05) or '–'
    if isinstance(v, list): return '–'
    if 'octaves' in k:
        return f'{2 ** v / 1000:.1f} kHz' if 'rate' in k and 'IQR' not in k and 'spread' not in k else (f'{v:.2f}' if 'spread' in k or 'IQR' in k else midi(v * 12))
    if 'log2 1+n' in k: return f'{2 ** v - 1:.1f}'
    if 'log2 ms' in k: return f'{2 ** v:.0f} ms'
    if 'log2 frames' in k: return f'{2 ** v:.0f}'
    if '(log2)' in k: return f'{2 ** v:.1f}'
    if 'dB' in k: return f'{v:.1f}'
    if any(w in k for w in ('time', 'share', 'centred', 'mode', 'in use', 'routed', 'volume', 'ratio', 'sweep', 'looping',
                            'that are', 'under', 'of sample', 'of peak', 'streamed', 'buffer', 'shared', 'hardware envelope', 'at 16 kHz')):
        return f'{v * 100:.0f}%'
    return f'{v:.2f}'


def short(n): return re.sub(r' *\(\d{4}.*$', '', n)


NOTE = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
def midi(m):
    m = round(m); return f'{NOTE[m % 12]}{m // 12 - 1}'


def main():
    rd, natp = sys.argv[1:3]
    catp = sys.argv[3] if len(sys.argv) > 3 else None
    S = json.load(open(os.path.join(rd, 'summary.json')))
    ov = S['overall']; top = ov[0]
    L = []
    w = L.append
    w('# Which MP2000 game is closest to the Natsume GBA sound driver?\n')
    w(f"**{top['game']}** ({top['year']}, {top['developer']}) is the closest of {S['mp2000_games']} MP2000 games, "
      f"overall distance **{top['overall']:.2f}**. Next: " + '; '.join(f"{r['game']} ({r['year']}) {r['overall']:.2f}" for r in ov[1:5]) + '.\n')
    w('Distances are in units of "clearly different" (see *Method*): 0 is identical to the Natsume average, 1 is one clear step away, 5 is the cap. '
      'For reference, the Natsume games themselves sit at ' +
      f"{min(r['overall'] for r in S['natsume_self']):.2f}–{max(r['overall'] for r in S['natsume_self']):.2f} from their own average.\n")
    w('Closest game per category:\n')
    w('| category | closest MP2000 game | distance | runner-up |')
    w('| --- | --- | --- | --- |')
    for c in S['categories']:
        t = c['top']
        w(f"| {c['name']} | {t[0]['game']} ({t[0]['year']}) | {t[0]['d']:.2f} | {t[1]['game']} {t[1]['d']:.2f} |")
    w('')
    w('## Data\n')
    w(f"* **Natsume driver:** {len(S['natsume_games'])} games, {S['natsume_songs']} songs. Each game counts once in the average, "
      'whatever its number of songs: ' + ', '.join(S['natsume_games']) + '.')
    w(f"* **MP2000:** {S['mp2000_games']} games, {S['mp2000_songs']} songs (up to 12 BGM tracks per game, spread over its track list; "
      'tracks of 25 s or more; the first 120 s of each).')
    w('* Every song was played on the mGBA core (`tools/gsf2wav`) twice: DirectSound only with a per-frame log (`--deep`: sound '
      'registers, PSG state, DMA source addresses, FIFO levels, MP2000 SoundInfo and all channel structs), then PSG only. '
      'Everything below is measured from those runs.\n')
    # overall table
    w('## Overall ranking (top 40)\n')
    w('| # | game | year | developer | songs | overall | ' + ' | '.join(CATN[c] for c in ORDER) + ' | recordings shared with Natsume games |')
    w('| ' + ' | '.join(['---'] * (7 + len(ORDER))) + ' |')
    for r in ov[:40]:
        w(f"| {r['rank']} | {r['game']} | {r['year']} | {r['developer']} | {r['songs']} | **{r['overall']:.2f}** | " +
          ' | '.join('–' if r[c] is None else f'{r[c]:.2f}' for c in ORDER) + f" | {r['shared_with_natsume']} |")
    w('\nThe full list is in `ranking.csv`.\n')
    # feature tables per category
    feats = S['features']; td = S['top_detail']; tg = top['game']
    w('## Natsume profile against MP2000, category by category\n')
    w(f"Natsume = mean of the {len(S['natsume_games'])} games (± their spread). MP2000 = median over all MP2000 games. "
      f"Last column: {tg}.\n")
    for c in ORDER:
        ks = [k for k, v in feats.items() if v['category'] == c]
        if not ks: continue
        w(f'### {CATN[c]}\n')
        ct = next(x for x in S['categories'] if x['key'] == c)
        w('Closest: ' + ', '.join(f"{t['game']} {t['d']:.2f}" for t in ct['top'][:10]) + '.\n')
        w(f'| measure | Natsume | ± | MP2000 median | {tg} |')
        w('| --- | --- | --- | --- | --- |')
        for k in ks:
            v = feats[k]
            sp = v['natsume_spread']
            spt = '–' if sp is None else (f'{sp * 12:.1f} st' if 'octaves' in k and 'pitch' in k else f'{sp:.2f}')
            w(f"| {k} | {fmt(v['natsume'], k)} | {spt} | {fmt(v['mp2000_median'], k)} | {fmt(td.get(tg, {}).get(k), k)} |")
        w('')
        if c == 'wave':
            h = S['wave_natsume']['harmonics']
            if h:
                w('Natsume\'s average wave-channel waveform (one period, phase-aligned, unit RMS) and its harmonics 1–8: ' +
                  ', '.join(f'{x:.2f}' for x in h[:8]) + '. `wave_shapes.png` plots it against the closest games.\n')
    # Natsume per FIFO
    nat = [json.loads(l) for l in open(natp)]
    nat = [r for r in nat if not r.get('error')]
    by = collections.defaultdict(list)
    for r in nat: by[r['game']].append(r)
    w('## Natsume: how the two PCM channels are used\n')
    w('Each FIFO is one voice: the driver points DMA 1 (FIFO A, timer 0) or DMA 2 (FIFO B, timer 1) at the sample in ROM and sets '
      'the timer to the pitch. Game averages:\n')
    w('| FIFO | notes/s | drum notes | notes on looping samples | sample rate | playback rate | time busy |')
    w('| --- | --- | --- | --- | --- | --- | --- |')
    for f in ('fifoA', 'fifoB'):
        def gm(key):
            vals = []
            for songs in by.values():
                x = [s['pcm'].get(f, {}).get(key) for s in songs if s['pcm'].get(f, {}).get(key) is not None]
                if x: vals.append(np.median(x))
            return float(np.mean(vals)) if vals else None
        def gnat():
            vals = []
            for songs in by.values():
                x = [s['pcm'].get(f, {}).get('native_rate_med') for s in songs if s['pcm'].get(f, {}).get('native_rate_med')]
                if x: vals.append(np.median(x))
            return float(np.mean(vals)) if vals else None
        n = gm('notes_s'); d = gm('drum_share'); lp = gm('looped'); nr = gnat(); pr = gm('rate_med'); b = gm('busy')
        P = lambda v: '–' if v is None else f'{v * 100:.0f}%'
        K = lambda v: '–' if v is None else f'{v / 1000:.1f} kHz'
        w(f"| {f[-1]} | {n:.1f} | {P(d)} | {P(lp)} | {K(nr)} | {K(pr)} | {P(b)} |")
    w('')
    # roles by game
    w('PSG roles per Natsume game (most common role of each channel over its songs):\n')
    w('| game | square 1 | square 2 | wave | noise |')
    w('| --- | --- | --- | --- | --- |')
    for gmn, songs in sorted(by.items()):
        cells = []
        for c in range(1, 5):
            cnt = collections.Counter(s['psg'][f'ch{c}']['role'] for s in songs)
            r, k = cnt.most_common(1)[0]
            cells.append(f'{r} ({k}/{len(songs)})')
        w(f"| {short(gmn)} | " + ' | '.join(cells) + ' |')
    w('')
    # sharing
    ns = S['natsume_sharing']
    w('## Shared PCM recordings\n')
    w(f"Across the Natsume games, **{ns['distinct']}** distinct recordings were heard. **{ns['in2plus']}** of them occur in two or more games "
      f"(the most widely used one in {ns['max_games']} games). Identical sample data, or the same length within 0.5% with matching "
      'envelope and spectrum, counts as the same recording.\n')
    w('| Natsume game | recordings heard | shared with other Natsume games | share |')
    w('| --- | --- | --- | --- |')
    for g, v in ns['per_game'].items(): w(f"| {g} | {v['recordings']} | {v['shared']} | {v['frac'] * 100:.0f}% |")
    w('\nMost shared pairs: ' + '; '.join(f"{p['a']} + {p['b']} ({p['shared']})" for p in ns['pairs'][:15]) + '.\n')
    w('For an MP2000 game the same measure is the share of its recordings that also occur in other games by the same developer. '
      'MP2000 games with recordings identical to ones in Natsume games: ' +
      ('; '.join(f"{x['game']} ({x['shared']} of {x['recordings']})" for x in S['nat_overlap'][:20]) or 'none') + '.\n')
    # catalog
    if catp and os.path.exists(catp):
        rows = list(csv.DictReader(open(catp)))
        m = [r for r in rows if r['catalog_driver']]
        dis = [r for r in m if r['agree'] == 'NO']
        w('## Driver catalog cross-check\n')
        w(f"{len(rows)} joshw sets with a GSF lib; {len(m)} matched to a catalog entry by title. For {len(m) - len(dis)} the catalog's driver "
          f"agrees with the lib (MP2000 when MP2000's `Smsh` SoundInfo id is in the code, something else when it is not). {len(dis)} disagree:\n")
        if dis:
            w('| set | catalog says | `Smsh` in lib | MP2000 SoundInfo live in measured songs | also reported as MP2000 by you |')
            w('| --- | --- | --- | --- | --- |')
            for r in dis:
                live = '–' if r['mp2000_live'] in ('', None) else f"{float(r['mp2000_live']) * 100:.0f}%"
                w(f"| {short(r['set'])} | {r['catalog_driver']} | {r['smsh_in_lib']} | {live} | {'yes' if r.get('confirmed_mp2000') == 'True' else ''} |")
            w('')
            w('Reading the table: where `Smsh` is in the lib and MP2000 is live in the measured songs, the game plays its music through MP2000 '
              'whatever the catalog says. Where the catalog says "MP2000 screen" and `Smsh` is absent, the game uses a driver without the standard '
              'MP2000 SoundInfo id; those games are not in the comparison.\n')
        q = [r for r in rows if r['smsh_in_lib'] == 'True' and r['mp2000_live'] not in ('', None) and float(r['mp2000_live']) < 0.5]
        if q:
            w('MP2000 code present but not playing the music in most measured songs (only songs where MP2000 is live are compared): '
              + '; '.join(f"{short(r['set'])} ({float(r['mp2000_live']):.0%} live)" for r in q) + '.\n')
    w('## Method\n')
    w('* **Per song:** PSG notes start when a channel starts sounding, its level jumps up (re-trigger) or its pitch moves by ¾ semitone or more. '
      'ADSR is read from the per-frame envelope level of each note: attack = frames to 95% of the peak; sustain = the longest flat stretch after the peak; '
      'decay = frames from peak to that stretch; release = frames after it (MP2000 PCM: frames after the key-off flag). '
      'Role: noise = percussion; tone channels by median pitch (bass below E3, mid to G4, high above).')
    w('* **Wave channel:** the 32 (or 64) nibbles playing each frame, reduced to one period (a buffer holding the waveform twice counts once, an octave up), '
      'rotated so the fundamental starts at a rising zero, unit RMS, averaged over every frame it sounds.')
    w('* **Loudness:** PSG per channel from the hardware state (envelope level × NR50 master × PSG ratio, wave scaled by its waveform RMS) as dB of one '
      'full-scale square; PSG and PCM output levels in dBFS from the two separate renders (DirectSound only, PSG only), "while playing" = 100 ms blocks above −60 dBFS.')
    w('* **PCM samples:** MP2000 from each DirectSound channel\'s WaveData (loop flag, loop start, size, rate = freq/1024, i.e. the rate at key 60); '
      'Natsume from the 16-byte header before the data the DMA streams (size, rate, root, loop flag, loop start). Drum = not looping and no clear '
      'period (autocorrelation peak after the first zero crossing below 0.5). Sample rate = the sample\'s own rate; playback rate = what it actually played at.')
    w('* **Per game:** median over its songs. **Natsume profile:** mean over the Natsume games; spread = their standard deviation.')
    w('* **Distance:** per measure |game − Natsume| ÷ max(a fixed "clearly different" step, the Natsume spread), capped at 5. A measure Natsume has and '
      'the game lacks (a PSG channel it never uses) counts 5. Category = RMS of its measures; overall = mean of the 11 categories. '
      'Steps: 0.1–0.15 for shares of time/notes, ¼ octave for rates, ½ octave for pitch, 1–2 frames for envelope times, 0.12 for sustain levels, 3 dB for levels.')
    w('* Some Natsume traits no MP2000 game can share (each FIFO streamed straight from ROM on its own timer, retuned per note). They count the same '
      'for every MP2000 game, so they raise every hardware distance equally and do not change the order.')
    w('* Nothing here contains ROM data, samples or audio; the scripts read GSF sets you supply.')
    open(os.path.join(rd, 'report.md'), 'w').write('\n'.join(L) + '\n')
    # wave plot
    try:
        import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(8, 4), dpi=100)
        x = np.arange(32)
        ax.plot(x, S['wave_natsume']['shape'], lw=3, color='k', label='Natsume (average)')
        for gname, v in list(S['top_wave'].items())[:5]:
            if v['shape']: ax.plot(x, v['shape'], lw=1.2, label=gname[:40])
        ax.set_xlabel('nibble (one period)'); ax.set_ylabel('level (unit RMS)'); ax.legend(fontsize=7); ax.grid(alpha=.3)
        ax.set_title('Wave-channel shape: Natsume vs the five closest MP2000 games overall')
        fig.tight_layout(); fig.savefig(os.path.join(rd, 'wave_shapes.png'))
    except Exception as e:
        print('plot skipped', e)


if __name__ == '__main__':
    main()
