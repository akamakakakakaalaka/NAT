"""The initial Astro Bot DS shortlist: score every DS game on 2sf.joshw.info against the brief's criteria and assign
one game per track of the brief (Hungarian assignment on criteria + soundtrack-style prior), plus bench games up to
87. Also writes the candidate pool to download and render (the shortlist plus the next best games).

criteria (1 point each):  developed by Dimps / Indies Zero / Natsume; published by Konami / Nintendo / Sega;
2D platformer; cute main character; robotic main character; underrated on Backloggd (game lists) - and a half point
more for an underrated soundtrack (Backloggd music lists).
usage: shortlist.py <catalog.json> <backloggd.json> <out dir> [n=87] [pool=220]"""
import sys, os, json, re, collections
import numpy as np
from scipy.optimize import linear_sum_assignment
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import knowledge as K, vibes as V

DEV = [r'\bdimps\b', r'indies ?zero', r'\bnatsume']
PUB = [r'\bkonami\b', r'\bnintendo\b', r'\bsega\b']
SKIP = re.compile(r'(DSi System|DSi Shop|DSi Camera|Transfer Tool|Tech Demo|Countdown Calendar|Hobonichi|Rosenzu|'
                  r'Kabutore|Kabushiki|Gaitame|Mainichi Shinbun|Nihon Keizai|English Training|Practice English|'
                  r'Tabi no Yubisashi|Brain Age|Flash Focus|Kanshuu|Kentei|Recipe|Kondate|Personal Trainer|'
                  r'Bimoji|Kokoro|Uranai|Bungaku|Shikaku|U-Can|Saeki|Shiseido|Facening|Let\'s (Yoga|Pilates)|'
                  r'Onsei|Cooking Recipes|Classic Books|Active Health|Mind Quiz|Otona|CrossworDS|Crosswords|'
                  r'Sudoku|Picture ?Book|100 Classic|Little Charo|Nova Usagi|Kaite Oboeru|Mabeop|Zombie Shiki|'
                  r'Kuruma de DS|Art Academy|Photo Dojo|Face Pilot|Ganbaru Watashi|Diary Girl|Card de Asobu|'
                  r'Typing Adventure|Asobikata|Jissen Pachi-Slot Hisshouhou! DS - Hokuto|Daredemo Asobi|Dokodemo Wii)', re.I)


def has(title, names):
    t = title.lower()
    return any(n.lower() in t for n in names)


def prior(title):
    best = None
    for k, v in K.MUSIC_PRIOR.items():
        if k.lower() in title.lower() and (best is None or len(k) > len(best[0])): best = (k, v)
    return V.tags(best[1]) if best else set()


def score_sets(cat, bl):
    """one entry per game title (largest non-prototype set), with criteria and scores"""
    by = collections.defaultdict(list); qkey = {}
    for s in cat:                       # 'Kirby - Canvas Curse' and 'Kirby Canvas Curse' are one game: key on the
        k = re.sub(r'[^a-z0-9]+', '', K.SAME.get(s['title'], s['title']).lower())      # normalised title, merged through Wikidata
        q = (s.get('wikidata') or {}).get('qid')
        if q: k = qkey.setdefault(q, k)
        by[k].append(s)
    games = []
    for _, ss in by.items():
        ss = [s for s in ss if not s['proto']] or ss
        def size(s):
            m = re.match(r'([\d.]+)([KMG])', s.get('size') or '0K'); u = {'K': 1e3, 'M': 1e6, 'G': 1e9}
            return float(m.group(1)) * u[m.group(2)] if m else 0
        s = max(ss, key=size); title = s['title']
        alls = [title] + list(s.get('alts') or [])
        req = has(title, K.REQUESTED)
        if any(has(t, K.OMIT) for t in alls) or (SKIP.search(title) and not req): continue
        wd = s.get('wikidata') or {}
        devs = s['dev'] + (wd.get('wdev') or []); pubs = s['pub'] + (wd.get('wpub') or [])
        genres = wd.get('genres') or []
        c = dict(dev=any(re.search(p, d, re.I) for d in devs for p in DEV),
                 pub=any(re.search(p, d, re.I) for d in pubs for p in PUB),
                 plat2d=(has(title, K.PLAT2D) or (any('platform' in g for g in genres) and not has(title, K.NOT2D))),
                 cute=has(title, K.CUTE), robot=has(title, K.ROBOT))
        b = {'und': 0, 'mus': 0, 'both': 0}
        for x in ss:
            if x['path'] in bl: b = {k: max(b[k], bl[x['path']][k]) for k in b}
        c['underrated'] = b['und'] > 0
        c['underrated_ost'] = b['both'] > 0 or (b['mus'] > 0 and b['und'] > 0)
        crit = sum(c[k] for k in ('dev', 'pub', 'plat2d', 'cute', 'robot', 'underrated')) + 0.5 * c['underrated_ost']
        crit += 0.15 * min(b['und'], 6) + 0.1 * min(b['mus'], 6)     # more lists, more weight (capped)
        games.append(dict(title=title, path=s['path'], fmt=s['fmt'], year=s['year'], dev=s['dev'], pub=s['pub'],
                          size=s.get('size'), criteria=c, backloggd=b, crit=round(crit, 2), prior=sorted(prior(title)), requested=req))
    return games


def assign(games, n_slots=87):
    tracks = [(name, V.tags(t)) for name, _, t in V.TRACKS]
    cand = [g for g in games if g['crit'] >= 1]
    cand.sort(key=lambda g: -g['crit'])
    cand = cand[:400]
    M = np.zeros((len(tracks), len(cand)))
    for j, g in enumerate(cand):
        pg = set(g['prior'])
        for i, (_, tt) in enumerate(tracks):
            ov = len(tt & pg) / len(tt) if tt else 0
            M[i, j] = 1.0 * g['crit'] / 4 + 2.0 * ov
    r, cidx = linear_sum_assignment(-M)
    rows = []
    used = set()
    for i, j in zip(r, cidx):
        g = cand[j]; used.add(j)
        rows.append(dict(slot=int(i) + 1, track=tracks[i][0], vibe=V.TRACKS[i][1], game=g['title'], path=g['path'],
                         crit=g['crit'], criteria=[k for k, v in g['criteria'].items() if v], prior=g['prior'],
                         fit=round(float(M[i, j]), 3)))
    bench = [cand[j] for j in range(len(cand)) if j not in used][:max(0, n_slots - len(tracks))]
    for k, g in enumerate(bench):
        rows.append(dict(slot=len(tracks) + k + 1, track='(bench: alternate / extra instrument donor)', vibe='',
                         game=g['title'], path=g['path'], crit=g['crit'],
                         criteria=[k2 for k2, v in g['criteria'].items() if v], prior=g['prior'], fit=None))
    return rows, cand


def main(catp, blp, outd, n=87, pool_n=220):
    cat = json.load(open(catp)); bl = json.load(open(blp))['games'] if os.path.exists(blp) else {}
    games = score_sets(cat, bl)
    rows, cand = assign(games, n)
    os.makedirs(outd, exist_ok=True)
    json.dump(rows, open(os.path.join(outd, 'shortlist_initial.json'), 'w'), indent=1)
    json.dump(games, open(os.path.join(outd, 'scored_games.json'), 'w'), indent=0)
    chosen = [r['path'] for r in rows]
    pool = list(dict.fromkeys(chosen + [g['path'] for g in cand]))[:pool_n]
    json.dump(pool, open(os.path.join(outd, 'pool.json'), 'w'), indent=0)
    print(len(games), 'games scored;', sum(g['crit'] >= 1 for g in games), 'meet a criterion; pool', len(pool))
    for r in rows: print(f"{r['slot']:2d} {r['track'][:34]:34s} | {r['game'][:44]:44s} {r['crit']:4.2f} {','.join(r['criteria'])}")


def has_instruments(path, sets_dir, alt_dir):
    """the rip has sequenced music with its own instrument data: an SDAT, or an XM / emulator-trace conversion"""
    from fetch_sets import slug
    s = slug(path)
    return (os.path.exists(os.path.join(sets_dir, s, 'tracks.json')) or os.path.exists(os.path.join(alt_dir, s, 'alt.json')))


def substitute(sl_p, scored_p, pool_p, sets_dir, alt_dir, out_p):
    """the shortlist with every pre-mixed-audio game (streams only, no instruments) replaced by the next game in line
    (by criteria score) that has instrument data; the replacement takes over the slot"""
    SL = json.load(open(sl_p)); G = {g['path']: g for g in json.load(open(scored_p))}; pool = json.load(open(pool_p))
    on = {r['path'] for r in SL}
    nxt = sorted((p for p in pool if p not in on and has_instruments(p, sets_dir, alt_dir)),
                 key=lambda p: -(G.get(p) or {}).get('crit', 0.0))
    out = []; subs = []
    for r in SL:
        if has_instruments(r['path'], sets_dir, alt_dir): out.append(dict(r, source=('alt' if not os.path.exists(
            os.path.join(sets_dir, __import__('fetch_sets').slug(r['path']), 'tracks.json')) else 'sdat'))); continue
        p = nxt.pop(0); g = G[p]
        out.append(dict(r, game=g['title'], path=p, crit=g['crit'], criteria=[k for k, v in g['criteria'].items() if v],
                        prior=g['prior'], source='sdat', replaces=r['game']))
        subs.append((r['slot'], r['game'], g['title']))
    json.dump(out, open(out_p, 'w'), indent=1)
    for s_, a_, b_ in subs: print(f'slot {s_:2d}: {a_} -> {b_}')
    return subs


CRIT_MD = {'dev': 'Dev', 'pub': 'Pub', 'plat2d': '2D', 'cute': 'Cute', 'robot': 'Robot', 'underrated': 'U', 'underrated_ost': 'U-OST'}


def working_md(work_p, scored_p, sets_dir, alt_dir, out_p):
    """the substituted shortlist as Markdown (the same table as shortlist_initial.md)"""
    from fetch_sets import slug
    W = json.load(open(work_p)); G = {g['path']: g for g in json.load(open(scored_p))}
    def ntracks(path):
        t = os.path.join(sets_dir, slug(path), 'tracks.json'); a = os.path.join(alt_dir, slug(path), 'alt.json')
        if os.path.exists(t): return len(json.load(open(t))['tracks'])
        if os.path.exists(a): return len(json.load(open(a))['tracks'])
        return 0
    L = ['# Astro Bot DS: working shortlist (pre-mixed-audio games substituted)', '',
         'The initial 87-game shortlist, with every game whose rip holds only pre-mixed audio streams (no instruments to '
         'extract) replaced by the next game in line, by criteria score, that has sequenced music with instrument data. '
         'Each replacement keeps the slot of the game it replaces. Four games without an SDAT stay, because their '
         'instruments could be recovered another way (✚): GoPets from its XM modules, and Super Princess Peach, Bleach DS '
         '2nd and Gurren Lagann by tracing the DS sound hardware while their music plays in an emulator.', '',
         'Slots 1–80 are still the provisional, pre-listening pairing. The listening pass re-pairs games to tracks by how '
         'their music actually sounds and names a specific track from each game.', '',
         '**Criteria:** Dev = Dimps / Indies Zero / Natsume; Pub = Konami / Nintendo / Sega; 2D = 2D platformer; '
         'Cute / Robot = main character; U / U-OST = on Backloggd underrated / underrated-soundtrack lists '
         '(counts: lists the game appears on).', '',
         '| # | Astro Bot DS track | Game | Year | Developer | Publisher | Criteria | Backloggd U / OST | Tracks | Note |',
         '|---|---|---|---|---|---|---|---|---|---|']
    for r in W:
        g = G.get(r['path']) or {}; bl = g.get('backloggd') or {}
        at = '*bench (instrument donor / alternate)*' if str(r['track']).startswith('(bench') else r['track'].replace('|', '/')
        note = (f"🔁 replaces *{r['replaces']}*" if r.get('replaces') else
                ('✚ ' + ('XM modules' if 'GoPets' in r['game'] else 'sound-hardware trace') if r.get('source') == 'alt' else ''))
        nm = f"**{r['game']}**" + (' 🔁' if r.get('replaces') else (' ✚' if r.get('source') == 'alt' else ''))
        L.append(f"| {r['slot']} | {at} | {nm} | {g.get('year', '')} | {', '.join(g.get('dev') or [])} | "
                 f"{', '.join(g.get('pub') or [])} | {' · '.join(CRIT_MD.get(c, c) for c in r['criteria'])} | "
                 f"{bl.get('und', 0)} / {bl.get('mus', 0)} | {ntracks(r['path'])} | {note} |")
    subs = [r for r in W if r.get('replaces')]
    L += ['', f'🔁 **{len(subs)} substitutions** (pre-mixed audio only, so no instruments):', '']
    for r in subs: L.append(f"- slot {r['slot']} ({r['track']}): {r['replaces']} → **{r['game']}**")
    open(out_p, 'w').write('\n'.join(L) + '\n')
    return out_p


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'substitute': substitute(*a[1:7]); sys.exit()
    if a[0] == 'md': print(working_md(*a[1:6])); sys.exit()
    main(a[0], a[1], a[2], int(a[3]) if len(a) > 3 else 87, int(a[4]) if len(a) > 4 else 220)
