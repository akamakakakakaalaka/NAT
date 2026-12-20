#!/usr/bin/env python3
"""Write report.md (and wave_shapes.png) from rank.py's summary.json, the target driver's per-song stats and
(optionally) the catalog cross-check.

usage: report.py <results dir> <target.jsonl> [<catalog_check.csv>]   (driver name from summary.json's target_name)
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


DRIVER = {
    'Natsume': dict(title='the Natsume GBA sound driver', fifo=True,
                    samples='Natsume from the 16-byte header before the data the DMA streams (size, rate, root, loop flag, loop start)',
                    hw='Some Natsume traits no MP2000 game can share (each FIFO streamed straight from ROM on its own timer, retuned per note).',
                    fifo_text='Each FIFO is one voice: the driver points DMA 1 (FIFO A, timer 0) or DMA 2 (FIFO B, timer 1) at the sample in ROM and sets '
                              'the timer to the pitch.'),
    'Quintet': dict(title='the Quintet ("Ochiai") GBA sound driver', fifo=True,
                    samples='Quintet from the sample record the DMA streams ([u32 size][u16 rate][data], the DMA starting 32 bytes into the '
                            'note\'s window); its samples carry no loop flag (the song\'s E7 command sets a start/end/loop window in percent), so a '
                            'sample counts as looping when a note in the song re-armed it at the same rate after reaching the end of the window',
                    members='The Quintet games are the 13 JoshW sets of games the driver catalog lists as Quintet (Robopon 2 under its '
                            'Japanese title, Robot Poncots 2; Super Robot Taisen D\'s [tagged] duplicate set dropped). A fingerprint of the '
                            'executed driver code finds the same driver in all 13 and in none of the other JoshW sets that do not use MP2000.',
                    hw='Some Quintet traits no MP2000 game can share (each FIFO streamed straight from ROM on its own timer, retuned per note; '
                       'PCM volume only through the 50 %/100 % FIFO setting).',
                    fifo_text='Each FIFO is one voice: the driver points DMA 1 (FIFO A) or DMA 2 (FIFO B) at the sample in ROM and sets that FIFO\'s '
                              'timer to the pitch. There is no software mixer and no PCM volume envelope beyond the 50 %/100 % FIFO setting.'),
    'GUN': dict(title='Konami\'s GUN GBA sound driver (KCE Japan)', fifo=False,
                samples='GUN from the mixer\'s channel records in IWRAM (read position, bytes left, step, volume; found per game) and the '
                        'sample header before the data ([u32 step at the sample\'s own pitch][u32 length][u32 loop offset or -1]; the 2001 '
                        'build with 12-byte channels uses [start][params][end] instrument entries and no loop flag, so a loop is read from the '
                        'channel going back to an earlier position after running out of sample). GUN headers hold a mixer step, not a rate in Hz, '
                        'so a GUN sample\'s own rate is the rate it plays at when the step equals that value',
                members='The GUN games are the 27 JoshW sets of games the driver catalog lists as Konami (KCEJ)/GUN, plus Animal '
                        'Yokochou: Doki Doki Kyuushutsu Daisakusen! no Maki, which has no JoshW set and was ripped here from the ROM '
                        '(see gun/README.md). The catalog\'s other GUN entries are other-region releases of these games. In each game the '
                        'mixer\'s channel records were found in IWRAM from three songs (words pointing into ROM that advance every frame, at a '
                        'fixed spacing): 12-byte records in the 2001 games (Dungeon Dice Monsters, GetBackers, Duel Monsters 5), 16 bytes in '
                        'late 2001–2002, 20 bytes in Hikaru no Go 2, 28 bytes in 2003 and 24 or 28 bytes from late 2003 on.',
                hw='GUN mixes in software like MP2000 (a RAM buffer DMA\'d to the FIFOs), so its hardware handling is directly comparable.',
                fifo_text=''),
    'GUN 2001–2003': None, 'GUN 2003–2006': None,
    'GAX': dict(title='Shin\'en\'s GAX Sound Engine', fifo=False,
                samples='GAX from the song-channel records in the engine\'s work RAM (found again in every song: the instrument pointer, the '
                        'read position with 11 fraction bits, the pitch, the envelope level and the channel volume) and the instrument the '
                        'record points to: its first sounding row names a slot (tuning, loop start and end, ping-pong flag) and a sample, '
                        'read from the sample table of the song whose instrument table lists the instrument. GAX stores no sample rate, and games tune a sample either in its slot (tuning in 1/32 semitone) or in the instrument rows (most Vicarious Visions games leave every slot at 0), so a GAX sample\'s rate is the rate it is played at (the median over its notes), as for MP2000 samples whose header holds no usable rate. GAX 3 samples are unsigned 8-bit and are compared as signed data',
                members='',
                hw='GAX mixes in software like MP2000 (a RAM buffer DMA\'d to FIFO A), so its hardware handling is directly comparable.',
                fifo_text=''),

}


GAX_MEMBERS = {}        # filled from gax_members.json next to the results when present


GUN_FAMILY = {
    'GUN 2001–2003': 'The GUN driver is split in two families by its code: the Thumb code each game executes while two songs play '
                     '(execute-only coverage), with address-only operands masked, compared in 6-instruction windows. Anchors: Captain '
                     'Tsubasa and the two Rave games (old), Animal Yokochou, Minna no Ouji-sama and the two Mermaid Melody games (new). This '
                     'family: Hikaru no Go, Yu-Gi-Oh! Duel Monsters 6, Captain Tsubasa, Groove Adventure Rave, Kami no Kijutsu, Tennis no '
                     'Ouji-sama Genius Boys Academy, Hikaru no Go 2, Rave Master, Yu-Gi-Oh! The Eternal Duelist Soul and Worldwide Edition '
                     '(30–62 % of windows shared with the old anchors, 3–10 % with the new; Rave Master is a transitional build at 19 % / '
                     '20 % and goes with the Rave games), plus the three 2001 games on the earliest build (Dungeon Dice Monsters, GetBackers, '
                     'Duel Monsters 5: 12-byte mixer channels, no resampling, sharing only 2–5 % of windows with either family). The '
                     'ranking without those three is given at the end of the overall section.',
    'GUN 2003–2006': 'The GUN driver is split in two families by its code: the Thumb code each game executes while two songs play '
                     '(execute-only coverage), with address-only operands masked, compared in 6-instruction windows. Anchors: Captain '
                     'Tsubasa and the two Rave games (old), Animal Yokochou, Minna no Ouji-sama and the two Mermaid Melody games (new). This '
                     'family: Tennis no Ouji-sama Aim at the Victory (December 2002, already on the new code), Tennis no Ouji-sama 2003 '
                     'and 2004, Hunter X Hunter, both Mermaid Melody games, Minna no Ouji-sama, Gegege no Kitarou, Yu-Gi-Oh! WCT 2004, '
                     '7 Trials to Glory, GX Duel Academy and Ultimate Masters 2006, Shaman King 1 and 2, and Animal Yokochou: Doki Doki '
                     'Kyuushutsu Daisakusen! no Maki (ripped here from the ROM, see gun/README.md; it has no JoshW set). They share 26–48 % '
                     'of windows with the new anchors and 10–19 % with the old.',
}


def chan_table(w, by, groups, head):
    w(f'| {head} | notes/s | drum notes | notes on looping samples | sample rate | playback rate | time busy |')
    w('| --- | --- | --- | --- | --- | --- | --- |')
    for f, lab in groups:
        def gm(key):
            vals = []
            for songs in by.values():
                x = [s['pcm'].get(f, {}).get(key) for s in songs if s['pcm'].get(f, {}).get(key) is not None]
                if x: vals.append(np.median(x))
            return float(np.mean(vals)) if vals else None
        n = gm('notes_s'); d = gm('drum_share'); lp = gm('looped'); nr = gm('native_rate_med'); pr = gm('rate_med'); b = gm('busy')
        P = lambda v: '–' if v is None else f'{v * 100:.0f}%'
        K = lambda v: '–' if v is None else f'{v / 1000:.1f} kHz'
        w(f"| {lab} | {'–' if n is None else f'{n:.1f}'} | {P(d)} | {P(lp)} | {K(nr)} | {K(pr)} | {P(b)} |")
    w('')


def main():
    a = sys.argv[1:]
    rd, natp = a[0], a[1]
    catp = a[2] if len(a) > 2 else None
    S = json.load(open(os.path.join(rd, 'summary.json')))
    N = S.get('target_name', 'Natsume')
    gm = os.path.join(rd, 'members.json')
    if os.path.exists(gm): GAX_MEMBERS[N] = json.load(open(gm))['text']
    PO = S.get('pcm_only'); PW = S.get('with_psg')
    global ORDER
    ORDER = [c['key'] for c in S['categories']]
    if PO:
        D = dict(DRIVER.get(N.split()[0]) or DRIVER['Natsume'])
        D['title'] = D['title'].replace(' (KCE Japan)', '') + ', in the songs it plays without the PSG'
        used = PO['target_songs_used']; allc = PO['target_songs_all']
        pcmc = collections.Counter(short(r['game']) for r in map(json.loads, open(natp))
                                   if not r.get('error') and not (r.get('psg') or {}).get('channels_used'))
        few = [g for g in allc if g not in used and pcmc[g]]
        nopcm = [g for g in allc if g not in used and not pcmc[g]]
        if N.startswith('GAX'):
            D['title'] = "Shin'en's GAX Sound Engine against the MP2000 games that play no PSG"
            D['members'] = (f"PCM-only comparison: GAX plays no PSG, so every measured GAX song counts ({len(used)} games, "
                            f"{sum(used.values())} songs). Against them, only the MP2000 games in which no PSG channel plays a note in any "
                            f"measured song: {S['mp2000_games']} of the {PO['mp2000_all']} MP2000 games. With no PSG on either side, the four "
                            'PSG categories and the two PSG hardware settings (PSG/DirectSound mix ratio, NR50 master volume) are left out; '
                            f"the overall distance is the mean of the other {len(ORDER)} categories.")
        else:
            D['members'] = (f"PCM-only comparison: only the {N.split()[0]} songs in which no PSG channel plays a note, from every game with at least "
                        f"{PO['min_songs']} such songs ({len(used)} games: " +
                        ', '.join(f"{g} {used[g]} of {allc[g]}" for g in used) + '). '
                        f"Against them, only the MP2000 games in which no PSG channel plays a note in any measured song: "
                        f"{S['mp2000_games']} of the {PO['mp2000_all']} MP2000 games. Both sides are DirectSound only, so the four PSG "
                        'categories and the two PSG hardware settings (PSG/DirectSound mix ratio, NR50 master volume) are left out; '
                        f"the overall distance is the mean of the other {len(ORDER)} categories. " +
                        (f"Left out with fewer such songs: " + ', '.join(f"{g} {pcmc[g]} of {allc[g]}" for g in few) + '. ' if few else '') +
                        f"The other {len(nopcm)} {N.split()[0]} games use the PSG in every measured song.")
    elif PW:
        fam = next((k for k in GUN_FAMILY if N.startswith(k)), None)
        D = dict(DRIVER.get(N.split()[0]) or DRIVER['Natsume'])
        D['title'] = (f"Konami's GUN GBA sound driver, {fam[4:]} family" if fam else D['title'].replace(' (KCE Japan)', '')) + \
            ', in the songs it plays with both PSG and PCM'
        used = PW['target_songs_used']; allc = PW['target_songs_all']
        bothc = collections.Counter(short(r['game']) for r in map(json.loads, open(natp)) if not r.get('error')
                                    and (r.get('psg') or {}).get('channels_used') and (r['pcm'].get('n_notes') or 0) > 0)
        few = [g for g in allc if g not in used]
        D['members'] = (f"PSG+PCM comparison: on both sides only the songs in which a PSG channel plays a note and PCM plays too. "
                        f"{N}: the {len(used)} games with at least {PW['min_songs']} such songs (" +
                        ', '.join(f"{g} {used[g]} of {allc[g]}" for g in used) + '). ' +
                        ('Left out: ' + ', '.join(f"{g} ({bothc[g]} of {allc[g]})" for g in few) + '. ' if few else '') +
                        f"MP2000: the {S['mp2000_games']} of the {PW['mp2000_all']} MP2000 games with at least {PW['min_songs']} such songs, "
                        f"{S['mp2000_songs']} of their {PW['mp2000_songs_all']} measured songs; every game's profile, on both sides, is built from "
                        'those songs alone. All 11 categories count.' + (' ' + GUN_FAMILY[fam] if fam else ''))
    else:
        D = DRIVER.get(N) or (dict(DRIVER['GUN'], title=f"Konami's GUN GBA sound driver, {N[4:]} family (KCE Japan)", members=GUN_FAMILY[N])
                              if N.startswith('GUN') else dict(DRIVER['GAX'], title=f"Shin'en's GAX Sound Engine {N[4:]}")
                              if N.startswith('GAX') else DRIVER['Natsume'])
        if N.startswith('GAX') and GAX_MEMBERS.get(N): D = dict(D, members=GAX_MEMBERS[N])
        if S.get('no_target_features'):
            nm = [CATN[c] if CATN[c].startswith('PSG') else CATN[c][0].lower() + CATN[c][1:] for c in S['no_target_features']]
            nm = ', '.join(nm[:-1]) + ' and ' + nm[-1] if len(nm) > 1 else nm[0]
            D = dict(D, members=D['members'] + f" {N} plays no PSG note, so " + nm +
                     ' have nothing to compare and are left out; PSG channel use and the hardware settings still count against games '
                     f"that use the PSG, and the overall distance is the mean of the other {len(ORDER)} categories.")
    ov = S['overall']; top = ov[0]
    L = []
    w = L.append
    w(f"# Which MP2000 game is closest to {D['title']}?\n")
    w(f"**{top['game']}** ({top['year']}, {top['developer']}) is the closest of {S['mp2000_games']} MP2000 games, "
      f"overall distance **{top['overall']:.2f}**. Next: " + '; '.join(f"{r['game']} ({r['year']}) {r['overall']:.2f}" for r in ov[1:5]) + '.\n')
    w(f'Distances are in units of "clearly different" (see *Method*): 0 is identical to the {N} average, 1 is one clear step away, 5 is the cap. '
      f'For reference, the {N} games themselves sit at ' +
      f"{min(r['overall'] for r in S['natsume_self']):.2f}–{max(r['overall'] for r in S['natsume_self']):.2f} from their own average.\n")
    w('Closest game per category:\n')
    w('| category | closest MP2000 game | distance | runner-up |')
    w('| --- | --- | --- | --- |')
    for c in S['categories']:
        t = c['top']
        w(f"| {c['name']} | {t[0]['game']} ({t[0]['year']}) | {t[0]['d']:.2f} | {t[1]['game']} {t[1]['d']:.2f} |")
    w('')
    w('## Data\n')
    w(f"* **{N} driver:** {len(S['natsume_games'])} games, {S['natsume_songs']} songs. Each game counts once in the average, "
      'whatever its number of songs: ' + ', '.join(S['natsume_games']) + '.')
    w(f"* **MP2000:** {S['mp2000_games']} games, {S['mp2000_songs']} songs (up to 12 BGM tracks per game, spread over its track list; "
      'tracks of 25 s or more; the first 120 s of each).')
    w('* Every song was played on the mGBA core (`tools/gsf2wav`) twice: DirectSound only with a per-frame log (`--deep`: sound '
      'registers, PSG state, DMA source addresses, FIFO levels, MP2000 SoundInfo and all channel structs), then PSG only' +
      (', plus a third run logging the GUN mixer\'s channel records every frame (`--probe`)' if N.startswith('GUN') else
       ', plus a third run logging the GAX song-channel records in the engine\'s work RAM every frame (`--probe`)' if N.startswith('GAX') else '') + '. '
      'Everything below is measured from those runs.\n')
    if D.get('members'): w(D['members'] + '\n')
    # overall table
    w('## Overall ranking (top 40)\n')
    w('| # | game | year | developer | songs | overall | ' + ' | '.join(CATN[c] for c in ORDER) + f' | recordings shared with {N} games |')
    w('| ' + ' | '.join(['---'] * (7 + len(ORDER))) + ' |')
    for r in ov[:40]:
        w(f"| {r['rank']} | {r['game']} | {r['year']} | {r['developer']} | {r['songs']} | **{r['overall']:.2f}** | " +
          ' | '.join('–' if r[c] is None else f'{r[c]:.2f}' for c in ORDER) + f" | {r['shared_with_natsume']} |")
    w('\nThe full list is in `ranking.csv`.\n')
    vp = os.path.join(rd, 'variant.json')
    if os.path.exists(vp):
        V = json.load(open(vp))
        w(f"**{V['label']}:** closest " + '; '.join(f"{r['game']} ({r['year']}) {r['overall']:.2f}" for r in V['top'][:5]) + '.\n')
    # the driver's own games against their average
    SELF = S['natsume_self']
    if SELF and 'hw' in SELF[0]:
        w(f'## The {N} games against their own average\n')
        w(f"Each {N} game against the {N} average it is part of: how far the driver's own games spread, category by category.\n")
        w('| game | overall | ' + ' | '.join(CATN[c] for c in ORDER) + ' |')
        w('| ' + ' | '.join(['---'] * (2 + len(ORDER))) + ' |')
        for r in SELF:
            w(f"| {r['game']} | {r['overall']:.2f} | " + ' | '.join('–' if r[c] is None else f'{r[c]:.2f}' for c in ORDER) + ' |')
        w('')
        PSGC = ('psg_use', 'psg_adsr', 'wave', 'psg_loud')
        rest = [c for c in ORDER if c not in PSGC]
        nopsg = [r for r in SELF if 'psg_adsr' in ORDER and all((r.get(c) or 0) >= 4.99 for c in ('psg_adsr', 'wave', 'psg_loud'))]
        if nopsg:
            def restd(r): return float(np.mean([r[c] for c in rest if r[c] is not None]))
            others_rest = [restd(r) for r in SELF if r not in nopsg]
            w(f"{' and '.join(r['game'] for r in nopsg)} play{'s' if len(nopsg) == 1 else ''} no PSG notes in any measured song, so "
              f"{'its' if len(nopsg) == 1 else 'their'} PSG ADSR, wave-shape and PSG-loudness categories sit at the cap (5) and PSG use near it. "
              f"Over the {len(rest)} other categories {'it is' if len(nopsg) == 1 else 'they are'} at " +
              ' and '.join(f"{restd(r):.2f}" for r in nopsg) +
              f", against {min(others_rest):.2f}–{max(others_rest):.2f} for the other {N} games. Most of the distance comes from "
              "leaving the PSG unused; of the rest, the largest parts are " +
              '; '.join(r['game'] + ': ' + ', '.join(f"{CATN[c]} {r[c]:.2f}" for c in sorted(rest, key=lambda c: -(r[c] or 0))[:2]) for r in nopsg) + '.\n')
    if S.get('others'):
        on = S.get('others_name') or 'other'; O = S['others']
        w(f'## The {on} games against the {N} profile\n')
        w(f"The same distances, for the {len(O)} {on} games (kept out of the {N} average). Median overall "
          f"**{float(np.median([r['overall'] for r in O])):.2f}**, against {min(r['overall'] for r in S['natsume_self']):.2f}–"
          f"{max(r['overall'] for r in S['natsume_self']):.2f} for the {N} games themselves and {ov[0]['overall']:.2f} for the closest MP2000 game. "
          'Rank = where each would place among the MP2000 games.\n')
        w('| game | year | overall | would rank | ' + ' | '.join(CATN[c] for c in ORDER) + ' |')
        w('| ' + ' | '.join(['---'] * (4 + len(ORDER))) + ' |')
        for r in O:
            w(f"| {r['game']} | {r['year']} | {r['overall']:.2f} | {r['would_rank']} | " + ' | '.join('–' if r[c] is None else f'{r[c]:.2f}' for c in ORDER) + ' |')
        w('')
    # feature tables per category
    feats = S['features']; td = S['top_detail']; tg = top['game']
    w(f'## {N} profile against MP2000, category by category\n')
    w(f"{N} = mean of the {len(S['natsume_games'])} games (± their spread). MP2000 = median over " + ('the ranked MP2000 games (no PSG). ' if PO else 'the ranked MP2000 games (their PSG+PCM songs). ' if PW else 'all MP2000 games. ') +
      f"Last column: {tg}.\n")
    for c in ORDER:
        ks = [k for k, v in feats.items() if v['category'] == c]
        if not ks: continue
        w(f'### {CATN[c]}\n')
        ct = next(x for x in S['categories'] if x['key'] == c)
        w('Closest: ' + ', '.join(f"{t['game']} {t['d']:.2f}" for t in ct['top'][:10]) + '.\n')
        w(f'| measure | {N} | ± | MP2000 median | {tg} |')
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
                w(f'{N}\'s average wave-channel waveform (one period, phase-aligned, unit RMS) and its harmonics 1–8: ' +
                  ', '.join(f'{x:.2f}' for x in h[:8]) + '. `wave_shapes.png` plots it against the closest games.\n')
    # the target driver's PCM channels
    nat = [json.loads(l) for l in open(natp)]
    nat = [r for r in nat if not r.get('error')]
    if PO: nat = [r for r in nat if not (r.get('psg') or {}).get('channels_used') and short(r['game']) in PO['target_songs_used']]
    if PW: nat = [r for r in nat if (r.get('psg') or {}).get('channels_used') and (r['pcm'].get('n_notes') or 0) > 0
                  and short(r['game']) in PW['target_songs_used']]
    by = collections.defaultdict(list)
    for r in nat: by[r['game']].append(r)
    w(f"## {N}: how the {'two ' if D['fifo'] else ''}PCM channels are used\n")
    if D['fifo']:
        w(D['fifo_text'] + ' Game averages:\n')
        chan_table(w, by, [('fifoA', 'A'), ('fifoB', 'B')], 'FIFO')
    else:
        def gv(key):
            vals = [np.median([s['pcm'][key] for s in songs if s['pcm'].get(key) is not None]) for songs in by.values()]
            return float(np.mean(vals))
        if N.startswith('GAX'):
            mix = ('The engine mixes every song channel into a RAM buffer that DMA streams to FIFO A; one record per song channel in its work '
                   'RAM holds the read position, the instrument, the pitch, the envelope level and the channel volume; PCM ADSR is read from '
                   'envelope level × channel volume frame by frame, and a note starts where the record\'s tick counter falls back (in GAX 1.99, '
                   'where its note countdown restarts). ')
        else:
            mix = ('A software mixer in IWRAM mixes the voices into a RAM buffer that DMA streams to the FIFOs; each mixer channel record holds '
                   'the read position in ROM, the bytes left, the resampling step and a volume byte; PCM ADSR is read from that volume byte frame by frame. ')
        w(mix + f"Game averages: {gv('voices_mean'):.2f} PCM voices sounding at once (95th percentile {gv('voices_p95'):.1f}, most {gv('voices_max'):.1f}); "
          f"{gv('cap'):.1f} {'song' if N.startswith('GAX') else 'mixer'} channels used per song; PCM sounding {gv('ge1') * 100:.0f}% of the time, two or more voices "
          f"{gv('ge2') * 100:.0f}%, three or more {gv('ge3') * 100:.0f}%.\n")
        chan_table(w, by, [('melodic', 'melodic samples'), ('drum', 'drum samples'), ('all', 'all notes')], 'notes on')
    # roles by game
    if not PO:
        w(f'PSG roles per {N} game (most common role of each channel over its songs):\n')
        w('| game | square 1 | square 2 | wave | noise |')
        w('| --- | --- | --- | --- | --- |')
    for gmn, songs in (sorted(by.items()) if not PO else []):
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
    w(f"Across the {N} games, **{ns['distinct']}** distinct recordings were heard. **{ns['in2plus']}** of them occur in two or more games "
      f"(the most widely used one in {ns['max_games']} games). Identical sample data, or the same length within 0.5% with matching "
      'envelope and spectrum, counts as the same recording.\n')
    w(f'| {N} game | recordings heard | shared with other {N} games | share |')
    w('| --- | --- | --- | --- |')
    for g, v in ns['per_game'].items(): w(f"| {g} | {v['recordings']} | {v['shared']} | {v['frac'] * 100:.0f}% |")
    w('\nMost shared pairs: ' + '; '.join(f"{p['a']} + {p['b']} ({p['shared']})" for p in ns['pairs'][:15]) + '.\n')
    w('For an MP2000 game the same measure is the share of its recordings that also occur in other games by the same developer. '
      f'MP2000 games with recordings identical to ones in {N} games: ' +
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
      + D['samples'] + '. Drum = not looping and no clear '
      'period (autocorrelation peak after the first zero crossing below 0.5). Sample rate = the sample\'s own rate; playback rate = what it actually played at.')
    w(f'* **Per game:** median over its songs. **{N} profile:** mean over the {N} games; spread = their standard deviation.')
    w(f'* **Distance:** per measure |game − {N}| ÷ max(a fixed "clearly different" step, the {N} spread), capped at 5. A measure {N} has and '
      'the game lacks (a PSG channel it never uses) counts 5. Category = RMS of its measures; overall = mean of the ' + f'{len(ORDER)} categories. '
      'Steps: 0.1–0.15 for shares of time/notes, ¼ octave for rates, ½ octave for pitch, 1–2 frames for envelope times, 0.12 for sustain levels, 3 dB for levels.')
    w('* ' + D['hw'] + (' They count the same for every MP2000 game, so they raise every hardware distance equally and do not change the order.' if D['fifo'] else ''))
    w('* Nothing here contains ROM data, samples or audio; the scripts read GSF sets you supply.')
    open(os.path.join(rd, 'report.md'), 'w').write('\n'.join(L) + '\n')
    # wave plot
    if PO: return
    try:
        import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(8, 4), dpi=100)
        x = np.arange(32)
        ax.plot(x, S['wave_natsume']['shape'], lw=3, color='k', label=f'{N} (average)')
        for gname, v in list(S['top_wave'].items())[:5]:
            if v['shape']: ax.plot(x, v['shape'], lw=1.2, label=gname[:40])
        ax.set_xlabel('nibble (one period)'); ax.set_ylabel('level (unit RMS)'); ax.legend(fontsize=7); ax.grid(alpha=.3)
        ax.set_title(f'Wave-channel shape: {N} vs the five closest MP2000 games overall')
        fig.tight_layout(); fig.savefig(os.path.join(rd, 'wave_shapes.png'))
    except Exception as e:
        print('plot skipped', e)


if __name__ == '__main__':
    main()
