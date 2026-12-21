"""The final shortlist and the soundfont's sources as one Markdown report.
usage: report.py <shortlist_final.json> <shortlist_working.json> <font_provenance.json> <verify.json> <out.md>"""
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


if __name__ == '__main__':
    main(*sys.argv[1:6])
