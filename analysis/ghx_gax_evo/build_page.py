import json, glob, os, re, numpy as np
SP = os.environ.get('WORK', '.')
E = SP + '/ghxevo'
g = json.load(open(E + '/games.json')); b = json.load(open(E + '/behav_summary.json'))
CH = {
 'v0920': ('1999-09-20', 'The core is already complete: pulse and noise macros, volume retrigger, 2-bit attenuation, vibrato table, absolute notes, and the wave synth that slides a 16-byte window through ROM.'),
 'v0926': ('1999-09-26', 'Same driver, six days on.'),
 'v1026': ('1999-10-26', 'A cut-down build with no wave channel at all (Polaris SnoCross).'),
 'v2.0207': ('2000-02-07', 'RAM moved around; a random-number/SFX routine dropped.'),
 'v00218': ('2000-02-18', 'Master fade (NR50), stop/mute-all, interrupt save for timer mode, an extended duty command (duty 3 = keep, plus a 4-bit parameter), and volume retrigger now reuses the stored envelope instead of reading NR12 back.'),
 'Ver.00316': ('2000-03-16', 'Vicarious Visions branch: timer-interrupt PCM sample playback on the wave channel (writes wave RAM from the timer, checks GBC double speed).'),
 'Ver.00530': ('2000-05-30', 'The two lines merge: the v00218 features plus optional PCM mode.'),
 'Ver.01018': ('2000-10-18', 'PCM mode gains NR51 panning and an instrument flag bit. Every song pans.'),
 'Ver.01206t': ('2000-12-06', 'Interrupt-mask safeguarding. The build in use when Iridion 3D shipped: GHX-A 1.0 is this player.'),
 'Ver.10423t': ('2001-04-23', 'Only the version string changes.'),
}
order = list(CH)
builds = []
for v in order:
    gs = [x for x in g if x['ver'] == v]
    names = sorted({re.sub(r'\s*\(.*', '', x['game']) for x in gs})
    d = CH[v][0]; y, m, dd = map(int, d.split('-'))
    bb = b.get(v, {})
    builds.append(dict(ver=v, date=d, t=y + (m - 1) / 12 + dd / 365, games=', '.join(names), code=int(np.median([x['code_bytes'] for x in gs])),
                       ram=int(np.median([x['ram_vars'] for x in gs])), changed=CH[v][1],
                       sq=bb.get('sq n/s'), nz=bb.get('nz steps/hit'), pan=bb.get('pan>1')))
REV = [
 ('1.0', 'GAX 1.99', 2001.4, 'port', 'The ARM port of Ver.01206t, data format unchanged. Wave RAM goes through the GBA bank select.', 'Iridion moves from the GBC to the GBA and keeps its composer’s tracker.'),
 ('1.1', 'GAX 2.01–2.02', 2001.8, 'stereo', 'Per-instrument pan, plus a pan step command in the duty command’s spare nibble (stored by every GBC build since v00218, never read). The engine owns NR51; the wave synth no longer resets it.', 'Panning grows from no songs (1999) to 32–100 % of songs (Ver.01018–10423t).'),
 ('1.2', 'GAX 2.11', 2002.3, '7-bit noise', 'Per-instrument 7-bit noise (metallic hats and snares) next to the 15-bit table.', 'Noise steps per hit rise from 4 (1999) to 10–31 (2000): drums get more detailed every build.'),
 ('1.3', 'GAX 2.2–2.3', 2002.7, 'wave RAM', 'The GBA’s two wave banks: the synth writes the idle bank and flips, with no retrigger click. Row attenuation reaches the 75 % wave volume. Per-song PSG master (NR50) and PSG/DMA ratio.', 'The wave synth rewrote RAM with the channel off since 1999; master volume and fades arrived in v00218.'),
 ('2.0', 'GAX 3.0–3.01', 2003.2, 'sweep', 'Square-1 hardware sweep per instrument (kicks, toms, zaps), and pitch slide per instrument.', 'The last NR register no build used; GAX 3 rewrote its own instrument format the same year.'),
 ('2.1', 'GAX 3.03', 2003.7, '64-pt waves', '64-sample waves across both banks: wave instruments taken from the game’s own looped samples.', 'Wave timbres came from ROM tables since 1999; PCM on the wave channel was tried in Ver.00316.'),
 ('2.2', 'GAX 3.05', 2004.3, 'echo', 'Engine echo: the lead repeated on the idle square, delayed and attenuated, wherever that square is free.', 'Hand-written echoes are a GHX habit in every build; the engine takes the bookkeeping over.'),
 ('2.3', 'GAX 3.05A', 2005.0, '75 % steps', 'Wave volume steps gain the 75 % level.', 'Finer wave dynamics for the sample-derived waves of 2.1.'),
 ('2.4', 'GAX 3.05B', 2006.0, 'stereo echo', 'The echo answers from the other side of the stereo field.', 'Combines the 1.1 stereo and 2.2 echo: the last GAX version.'),
]
revs = [dict(rev=r, gax=x, t=t, short=sh, added=a, why=w, year=int(t)) for r, x, t, sh, a, w in REV]
S = json.load(open(E + '/ana/summary4.json')); A = json.load(open(E + '/ana/analysis4.json'))
D0 = json.load(open(SP + '/gpsg/analysis_dedup.json')); keep = {d['game'] for d in D0}
M = json.load(open(SP + '/gpsg/meta.json'))
inv = {v: k for k, vs in {'1.0': ['1.99'], '1.1': ['2.01a', '2.01b', '2.01C', '2.02', '2.02B', '2.02C'], '1.2': ['2.11'], '1.3': ['2.2', '2.3B'], '2.0': ['3.0', '3.01'], '2.1': ['3.03A'], '2.2': ['3.05'], '2.3': ['3.05A'], '2.4': ['3.05B']}.items() for v in vs}
def gv(n):
    if n.startswith('Iridion 3D'): return '1.99'
    for k, v in M.items():
        if k[:25] == n[:25]: return v.get('ver')
games = []
for r in A:
    if r['game'] not in keep: continue
    v = gv(r['game']); rev = inv.get(v, '?'); md = 'r21' if rev == '?' or rev >= '2.1' else 'r10'
    x = r[md]; ins = x['instruments']
    games.append(dict(game=r['game'], ver=v, rev=rev, pulse=ins.get('pulse', 0), noise=ins.get('noise', 0), wave=ins.get('wave', 0),
                      moved=x['moved_time'], wave_t=x['wave_time'], freed_kb=x['freed_bytes'] / 1024))
FEAT = {'1.0': 'Ver.01206t data as is', '1.1': 'pan per instrument', '1.2': 'pan, 7-bit noise', '1.3': 'PSG master + ratio, wave bank flip, 75 % wave',
        '2.0': 'square-1 hardware sweep kick', '2.1': '64-point sample waves', '2.2': 'engine echo', '2.3': 'wave 75 % steps', '2.4': 'stereo echo'}
show = []
for f in sorted(glob.glob(E + '/show/r*/*.json')):
    r = json.load(open(f))
    kinds = r['groups']
    parts = '%d instruments (%s)' % (len(r['moved']), ' + '.join(kinds))
    ex = {k for v in r['ext'].values() for k in v}; R = r['revision']; f = []
    if 'pan' in ex and any(v.get('pan') for v in r['ext'].values()): f.append('pan per instrument')
    if 'lfsr7' in ex: f.append('7-bit noise')
    if 'sweep' in ex: f.append('square-1 hardware sweep kick')
    if 'wave64' in ex: f.append('64-point sample waves')
    if R >= '1.3': f.append('PSG master %s, ratio %s' % (hex(r['nr50']), r['psg_ratio']))
    if R >= '1.3' and 'wave' in kinds: f.append('wave bank flip')
    if r.get('engine_echo'): f.append('stereo echo' if R == '2.4' else 'engine echo')
    if R == '1.0': f.append('Ver.01206t data as is')
    unused = {'1.2': '7-bit noise', '2.1': '64-point waves'}.get(R)
    f = f or ['all parts centred, no new feature needed']
    feats = ', '.join(f) + ('; new in this revision but not needed here: ' + unused if unused and unused.split()[0] not in ', '.join(f) else '')
    if r.get('engine_echo'): feats += '' if 'echo' in feats else ', engine echo'
    if r.get('dma_half'): feats += '; DirectSound at 50 %'
    if (r.get('gax_music_volume_db') or 0) < -0.1: feats += '; GAX music volume %.1f dB' % r['gax_music_volume_db']
    if r.get('spill_notes', 0) > 20: feats += '; %d notes had no free channel' % r['spill_notes']
    ge = r['group_db_error']; worst = max(ge.values(), key=abs)
    show.append(dict(rev=r['revision'], game=r['game'], song=r['song'], parts=parts, features=feats, chroma=r['chroma_psg_vs_original'],
                     env=r['envelope_corr'], short=worst, raw=r))
a10, a21, old = S['all_r10'], S['all_r21'], S['old_pulse_noise']
wave_games = sum(1 for x in games if x['wave'] > 0)
D = dict(title='Kept inside GAX, GHX would have grown into a four-channel PSG engine by 2006',
         lede=('In this version of the story, Iridion takes its GHX PSG part from the Game Boy Color to the GBA, and the part is revised with every GAX version until 3.05B. '
               'Ten GHX builds from 1999–2001 show where it was heading: more stereo, longer drum macros, a busier wave channel, and nothing ever done with the sweep. '
               'Nine revisions continue those trends. I re-implemented and verified the 2001 driver, built the revisions on top, played them on the GBA’s own PSG next to GAX, and measured 117 games with all four channels.'),
         figs=[['10', 'GHX builds measured, 1999–2001'], ['9', 'GHX-A revisions, GAX 1.99–3.05B'], ['100 %', 'register writes identical to the real driver'],
               ['%.1f %%' % (100 * a10['moved_time']), 'of voice time on PSG (was %.1f %% without wave)' % (100 * old['moved_time'])], ['%d' % wave_games, 'games with wave-channel parts']],
         wave_text=('With two squares and noise only, the PSG would have played %.1f %% of the corpus’s voice time. The wave channel raises that to %.1f %%: %.1f points are wave parts, mostly bass and synth loops in %d of 117 games. '
                    'It also frees %.1f MB of sample ROM, up from %.1f MB. The cost is crowding: one wave voice can’t hold a whole chordal sample part, so %.0f %% of songs fit cleanly, down from %.0f %%. '
                    'The 64-point tables from 2.1 rescue only 2 more samples (134 fit in 32 points). The 32-point table was already enough for what GAX games actually loop.') % (
                    100 * old['moved_time'], 100 * a10['moved_time'], 100 * a10['wave_time'], wave_games, a21['freed_kb'] / 1024, old['freed_kb'] / 1024, 100 * a10['fits'], 100 * old['fits']),
         switch=2001.0, builds=builds, revs=revs, corpus=S, showcase=[{k: v for k, v in s.items() if k != 'raw'} for s in show], games=games)
json.dump(dict(D, showcase_raw=[s['raw'] for s in show]), open(E + '/page/report_data.json', 'w'), indent=1)
t = open(E + '/page/tpl3.html').read().replace('__DATA__', json.dumps(D).replace('</', '<\\/'))
open(E + '/page/gax_psg.html', 'w').write(t)
print(len(games), 'games', len(show), 'showcases', len(t) // 1024, 'KB')
