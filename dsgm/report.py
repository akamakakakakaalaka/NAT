"""The final shortlist and the soundfont's sources as one Markdown report.
usage: report.py <shortlist_final.json> <shortlist_working.json> <font_provenance.json> <verify.json> <out.md>
       report.py grown <the 150-game shortlist_final.json> <font_provenance.json> <out.md>"""
import sys, os, json, collections

CRIT = {'dev': 'Dev', 'pub': 'Pub', 'plat2d': '2D', 'cute': 'Cute', 'robot': 'Robot', 'underrated': 'U',
        'underrated_ost': 'U-OST'}


def esc(s): return str(s or '').replace('|', '/').replace('\n', ' ')


def main(final_p, working_p, prov_p, ver_p, out_p):
    F = json.load(open(final_p)); W = json.load(open(working_p))
    prov = json.load(open(prov_p)) if os.path.exists(prov_p) else []
    ver = json.load(open(ver_p)) if os.path.exists(ver_p) else {}
    onlist = {r['path'] for r in W}
    use = collections.Counter(p['game'] for p in prov)
    L = ['# Astro Bot DS: final shortlist and soundfont sources', '',
         'Each Astro Bot DS track is paired with one DS game and one specific track from that game. The pairing comes '
         'from the listening pass: every track of every candidate game was analysed for tempo, key and mode, scale, '
         'rhythm, density, instrumentation (GM classes from the trained classifier) and audio features. Each Astro Bot '
         'DS track description was turned into the same tags, and the best match was chosen with one game per track. '
         'Games on the working shortlist (the initial shortlist with pre-mixed-audio games substituted) are preferred.',
         '', '**Criteria:** Dev = Dimps / Indies Zero / Natsume; Pub = Konami / Nintendo / Sega; 2D = 2D platformer; '
         'Cute / Robot = main character; U / U-OST = on Backloggd underrated (soundtrack) lists. '
         '"On list" marks a game from the working shortlist; ✦ marks a game the listening pass brought in. '
         '"Presets" is how many soundfont presets / drum keys come from the game.', '',
         '| # | Astro Bot DS track | Game | Track picked | Fit | Criteria | On list | Presets |',
         '|---|---|---|---|---|---|---|---|']
    for r in F:
        bench = str(r['astro_track']).startswith('(bench')
        at = '*bench*' if bench else esc(r['astro_track'])
        crit = ' · '.join(CRIT.get(c, c) for c in r.get('criteria') or [])
        ol = 'yes' if r['path'] in onlist else '✦'
        L.append(f"| {r['slot']} | {at} | **{esc(r['game'])}** | {esc(r['track'])} | {r['fit']:.2f} | {crit} | {ol} | "
                 f"{use.get(r['game'], 0)} |")
    subs = [r for r in W if r.get('replaces')]
    if subs:
        L += ['', '## Substitutions for pre-mixed-audio games', '',
              'These games hold their music only as pre-mixed streams, so they have no instruments to extract. Each was '
              'replaced by the next game in line (by criteria score) that has sequenced music with instrument data:', '']
        for r in subs: L.append(f"- slot {r['slot']}: {r['replaces']} → **{r['game']}**")
    alt = [r for r in W if r.get('source') == 'alt']
    if alt:
        L += ['', '## Games without an SDAT, extracted another way', '']
        for r in alt: L.append(f"- {r['game']}: instruments from its "
                               f"{'XM modules' if 'GoPets' in r['game'] else 'sound-register trace (emulated playback)'}")
    if ver:
        s = ver['summary']
        L += ['', '## Soundfont check', '',
              f"- melodic presets played at C3/C4/C5 and their pitch measured: {s['ok']} of {s['presets']} sound at the "
              f"key pressed, {s['octave']} an octave off, {s['off']} off, {s['unpitched']} unpitched (effects/noise), "
              f"{s['silent']} silent",
              f"- drum keys: {s['drum_keys'] - s['drum_silent']} of {s['drum_keys']} sound"]
    L += ['', '## Games contributing to the soundfont', '']
    for g, n in use.most_common(): L.append(f'- {g}: {n}')
    open(out_p, 'w').write('\n'.join(L) + '\n')
    print('wrote', out_p)


def grown(final_p, prov_p, out_p):
    """the 150-game shortlist: every brief track with its one, two or three games, then the bench; with how much of the
    soundfont each game gives once there is a provenance file"""
    F = json.load(open(final_p)); prov = json.load(open(prov_p)) if os.path.exists(prov_p) else []; use = collections.Counter(p['game'] for p in prov)
    by = collections.defaultdict(list); n = collections.Counter(e['role'] for e in F)
    for e in F:
        if e['role'] != 'bench': by[e['for_slot']].append(e)
    tag = lambda e: ''.join((' ✦' if e.get('new') else '', ' ★' if e.get('requested') else ''))
    crit = lambda e: ' · '.join(CRIT.get(c, c) for c in e.get('criteria') or [])
    cell = lambda e: f"**{esc(e['game'])}**{tag(e)}"
    col = lambda h, v: f' {h if v is None else v} |' if prov else ''
    L = [f"# Astro Bot DS: the {len(F)}-game shortlist", '',
         f"- **{len(by)} tracks**, each with a main game and one specific track from it (the pairings of the 87-game list).",
         f"- **{n['second']} tracks get a second game.** A track deserves one when its description has two sides that hardly ever meet in one piece of DS music "
         "(measured over every track of the pool), and the second game's track brings a side the first lacks.",
         f"- **1 track gets a third game**: {', '.join(e['astro_track'] for e in F if e['role'] == 'third')}, the one whose description still had the most left to cover.",
         f"- **{n['bench']} bench games**, picked for how well their music captures the vibe of the soundtrack as a whole.", '',
         '✦ = new on the list; ★ = you asked for it. "Fit" is how well the track matches the description, from 0 to 1.'
         + (' "Presets" counts the soundfont presets and drum keys that come from the game.' if prov else ''), '',
         '**Criteria:** Dev = Dimps / Indies Zero / Natsume; Pub = Konami / Nintendo / Sega; 2D = 2D platformer; Cute / Robot = main character; '
         'U / U-OST = on Backloggd underrated / underrated-soundtrack lists.', '',
         '## Tracks with more than one game', '', '| # | Astro Bot DS track | Game | Track picked | Fit | What it brings |' + col('Presets', None), '|---|---|---|---|---|---|' + ('---|' if prov else '')]
    nth = {'first': 'main', 'second': '2nd', 'third': '3rd'}
    for b in sorted(by):
        if len(by[b]) < 2: continue
        for e in by[b]:
            what = ', '.join(e.get('adds') or []) if e['role'] != 'first' else 'the main match'
            L.append(f"| {b if e['role'] == 'first' else ''} | {esc(e['astro_track']) if e['role'] == 'first' else ''} | {nth[e['role']]}: {cell(e)} | {esc(e['track'])} | {e['fit']:.2f} | {what} |" + col('', use.get(e['game'], 0)))
    L += ['', '## Tracks with one game', '', '| # | Astro Bot DS track | Game | Track picked | Fit | Criteria |' + col('Presets', None), '|---|---|---|---|---|---|' + ('---|' if prov else '')]
    for b in sorted(by):
        if len(by[b]) == 1: e = by[b][0]; L.append(f"| {b} | {esc(e['astro_track'])} | {cell(e)} | {esc(e['track'])} | {e['fit']:.2f} | {crit(e)} |" + col('', use.get(e['game'], 0)))
    L += ['', '## Bench', '', '| # | Game | Track that captures the vibe best | Vibe match | Criteria |' + col('Presets', None), '|---|---|---|---|---|' + ('---|' if prov else '')]
    for e in F:
        if e['role'] == 'bench': L.append(f"| {e['slot']} | {cell(e)} | {esc(e['track'])} | {e['fit']:.2f} | {crit(e)} |" + col('', use.get(e['game'], 0)))
    open(out_p, 'w').write('\n'.join(L) + '\n'); print('wrote', out_p, dict(n))


if __name__ == '__main__':
    if sys.argv[1] == 'grown': grown(*sys.argv[2:5])
    else: main(*sys.argv[1:6])
