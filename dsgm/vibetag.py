"""Vibe tags for every listened track, and the shortlist update that follows from them.

Each track (listen.py) gets a raw score for every vibe tag of the brief (vibes.py) from what was measured:
  score    tempo, density, mode, scale colour (augmented 2nd, Japanese in / hirajoshi, pentatonic, whole tone),
           swing, tresillo / dembow, four-on-the-floor, articulation, PSG share, pitch bends / portamento
  audio    brightness, low end, percussive share, dynamics
  instr    which GM instruments the track plays: the classifier's program probabilities for each DS instrument
           (classify.py ds), weighted by how long each one sounds; drum roles of the drum-set keys
Raw scores are turned into percentiles over all eligible tracks of the pool, so "arabic 0.97" means more Arabic
sounding than 97 % of the pool's tracks. A brief track's fit with a game track is the mean percentile of the brief
track's tags (plus a little of the overall "fun and cool" vibe). One game per brief track: Hungarian assignment on
0.75 x music fit + 0.25 x shortlist criteria; then 7 bench games.
usage: vibetag.py <listen dir> <instcls dir> <scored_games.json> <catalog.json> <sets dir> <out dir>
       vibetag.py expand <listen dir> <instcls dir> <scored_games.json> <the 87-game shortlist.json> <out dir> [150]
"""
import sys, os, json, glob, collections, math, re
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import vibes as V, gm

R = lambda *a: set(a)
G = dict(dist_gtr=R(29, 30), el_gtr=R(26, 27, 28, 29, 30, 31), ac_gtr=R(24, 25), nylon=R(24), steel_gtr=R(25),
         guitar=set(range(24, 32)), piano=R(0, 1, 2, 3), ep=R(4, 5), harpsi=R(6), clav=R(7), celesta=R(8), glock=R(9),
         musicbox=R(10), vibes=R(11), marimba=R(12), xylo=R(13), bells=R(8, 9, 10, 14, 112), organ=R(16, 17, 18, 19, 20),
         accordion=R(21, 23), harmonica=R(22), ac_bass=R(32), el_bass=R(33, 34, 35), slap=R(36, 37), syn_bass=R(38, 39),
         bass=set(range(32, 40)), strings=set(range(40, 46)) | R(48, 49), tremolo=R(44), pizz=R(45), harp=R(46),
         timpani=R(47), syn_str=R(50, 51), choir=R(52, 53, 54, 91), orch_hit=R(55), trumpet=R(56, 59), trombone=R(57),
         tuba=R(58), horn=R(60), brass=set(range(56, 62)), syn_brass=R(62, 63), sax=set(range(64, 68)),
         dbl_reed=R(68, 69, 70), clarinet=R(71), bassoon=R(70), flute=R(72, 73, 74), panflute=R(75),
         shakuhachi=R(77), whistle=R(78, 72), ocarina=R(79), square=R(80), saw=R(81), calliope=R(82),
         leads=set(range(80, 88)), pads=set(range(88, 96)), synfx=set(range(96, 104)), sitar=R(104), banjo=R(105),
         shamisen=R(106), koto=R(107), kalimba=R(108), bagpipe=R(109), fiddle=R(110, 40), shanai=R(111),
         ethnic=set(range(104, 112)), steeldrum=R(114), woodblock=R(115), taiko=R(116), meltom=R(117, 118),
         percussive=set(range(112, 120)))
G['synth'] = G['leads'] | G['pads'] | G['synfx'] | G['syn_bass'] | G['syn_str'] | G['syn_brass']
G['orch'] = G['strings'] | G['brass'] | G['harp'] | G['timpani'] | G['flute'] | G['dbl_reed'] | G['clarinet'] | G['choir'] | G['horn']
LATIN_R = {'conga', 'bongo', 'timbale', 'shaker', 'claves', 'cowbell', 'agogo', 'guiro', 'cuica', 'surdo', 'woodblock'}


def z(x, lo, hi):
    return float(np.clip((x - lo) / (hi - lo), 0.0, 1.0)) if hi != lo else 0.0


def track_instruments(tr, cls):
    """-> (GM program share (128), drum role share) of a track"""
    D = np.zeros(128); roles = collections.Counter()
    for prg, u in (tr.get('instr') or {}).items():
        e = cls.get((tr['sdat'], tr.get('bank'), int(prg)))
        if e is None: continue
        w = u['dur'] + 0.02 * u['n']
        if e['kind'] == 'drum':
            ks = [v for k, v in e.get('keys', {}).items() if u['key_lo'] <= int(k) <= u['key_hi']]
            for v in ks:
                for p, r in v['role'][:2]: roles[r] += p * u['n'] / max(1, len(ks))
        elif 'top' in e:
            for p, pr in e['top']: D[p] += w * pr
    if D.sum() > 0: D /= D.sum()
    t = sum(roles.values())
    return D, ({k: v / t for k, v in roles.items()} if t else {})


def raw_tags(tr, D, rl):
    s = tr['score']; a = tr.get('audio') or {}
    g = lambda *names: float(sum(D[list(set().union(*[G[n] for n in names]))]))
    r = lambda *names: float(sum(rl.get(n, 0.0) for n in names))
    minor = 1.0 if s['mode'] == 'minor' else 0.0; major = 1 - minor
    bpm = s['bpm']; dens = s['dens']; fit = s['fit']
    dia = max(fit['major'], fit['hmin'], 1e-3)
    pent_x = z(fit['pent'] / dia, 0.85, 1.0); in_x = z(max(fit['in'], fit['hira']) / dia, 0.85, 1.0)
    whole_x = z(fit['whole'] / dia, 0.75, 0.95); chrom = z(s['pc_entropy'], 3.0, 3.45)
    fast = 0.6 * z(bpm, 120, 175) + 0.4 * z(dens, 8, 26); slow = 0.6 * z(110 - bpm, 0, 40) + 0.4 * z(10 - dens, 0, 8)
    perc = a.get('perc', 0.3); low = a.get('low', 0.3); dyn = z(a.get('dyn', 2), 1.5, 6); cen = a.get('centroid', 1500)
    four = s['four']; tres = s['tresillo']; swing = s['swing']; stacc = s['stacc']; legato = s['legato']
    psg = s['psg']; synth = g('synth'); orch = g('orch'); backbeat = r('snare', 'clap')
    t = {}
    t['electronic'] = 0.55 * synth + 0.25 * psg + 0.2 * four * (1 - orch)
    t['techno'] = 0.4 * four + 0.25 * z(bpm, 118, 150) + 0.35 * synth - 0.2 * orch
    t['synth'] = 0.8 * synth + 0.2 * psg
    t['fun'] = 0.4 * major + 0.3 * z(bpm, 100, 165) + 0.3 * stacc
    t['cool'] = 0.25 * minor + 0.2 * swing + 0.35 * g('ep', 'slap', 'sax', 'synth', 'el_gtr', 'organ') + 0.2 * s['eighth_off']
    t['aggressive'] = 0.3 * minor + 0.3 * fast + 0.25 * g('dist_gtr', 'saw', 'syn_brass') + 0.15 * perc
    t['fast'] = fast
    t['slow'] = slow
    t['epic'] = 0.45 * g('brass', 'strings', 'choir', 'timpani', 'orch_hit', 'horn') + 0.2 * fast + 0.15 * minor + 0.2 * dyn
    t['rock'] = 0.55 * g('dist_gtr', 'el_gtr', 'el_bass') + 0.25 * backbeat + 0.2 * perc
    t['latin'] = 0.35 * tres + 0.3 * g('nylon', 'marimba', 'steeldrum', 'trumpet', 'ac_gtr') + 0.35 * r(*LATIN_R)
    t['arabic'] = 0.5 * z(s['aug2'], 0.04, 0.25) + 0.15 * z(max(fit['hijaz'], fit['dharm']) / dia, 0.85, 1.0) + \
        0.3 * g('sitar', 'shanai', 'shamisen', 'dbl_reed', 'ethnic') + 0.05 * r('tambourine', 'conga', 'bongo')
    t['chill'] = 0.4 * slow + 0.2 * legato + 0.3 * g('ep', 'pads', 'piano', 'vibes', 'ac_gtr') + 0.1 * (1 - perc)
    t['creepy'] = 0.3 * minor + 0.25 * chrom + 0.2 * slow + 0.25 * g('organ', 'harpsi', 'musicbox', 'choir', 'pads', 'tremolo')
    t['spooky'] = 0.25 * whole_x + 0.2 * chrom + 0.3 * g('organ', 'harpsi', 'pizz', 'bassoon', 'tuba', 'choir', 'celesta') + 0.25 * minor
    t['guitar'] = g('guitar')
    t['quirky'] = 0.3 * stacc + 0.2 * chrom + 0.4 * g('pizz', 'bassoon', 'tuba', 'xylo', 'marimba', 'clarinet', 'dbl_reed') + 0.1 * swing
    t['pop'] = 0.3 * major + 0.3 * backbeat + 0.2 * g('piano', 'ep', 'synth', 'el_gtr') + 0.2 * z(bpm, 95, 140)
    t['dramatic'] = 0.3 * minor + 0.5 * g('strings', 'brass', 'timpani', 'choir', 'orch_hit', 'tremolo') + 0.2 * dyn
    t['orchestral'] = orch
    t['dance'] = 0.4 * four + 0.3 * z(bpm, 110, 135) * (1 - z(bpm, 140, 160)) + 0.3 * synth
    t['tense'] = 0.3 * minor + 0.2 * fast + 0.2 * chrom + 0.3 * g('tremolo', 'strings', 'trombone', 'tuba', 'timpani', 'syn_str')
    t['jazz'] = 0.4 * swing + 0.4 * g('sax', 'trumpet', 'piano', 'ep', 'vibes', 'ac_bass', 'organ', 'trombone') + 0.2 * chrom
    t['japanese'] = 0.4 * in_x + 0.6 * g('koto', 'shamisen', 'shakuhachi', 'taiko')
    t['acoustic'] = 0.75 * g('ac_gtr', 'ac_bass', 'banjo', 'fiddle', 'harmonica', 'accordion', 'flute', 'piano', 'harp') - 0.25 * synth
    t['winter'] = 0.6 * g('bells', 'vibes', 'harp', 'celesta') + 0.2 * major + 0.2 * (1 - abs(z(bpm, 60, 160) - 0.5) * 2)
    t['beach'] = 0.5 * g('steeldrum', 'marimba', 'steel_gtr', 'nylon', 'kalimba') + 0.2 * tres + 0.3 * major
    t['adventurous'] = 0.3 * major + 0.3 * g('brass', 'strings', 'flute', 'horn') + 0.3 * z(bpm, 110, 165) + 0.1 * z(dens, 6, 20)
    t['bass'] = 0.5 * z(low, 0.3, 0.8) + 0.5 * g('bass')
    t['western'] = 0.7 * g('banjo', 'harmonica', 'whistle', 'steel_gtr', 'fiddle') + 0.3 * max(swing, s['triplet'] * 3)
    t['funfair'] = 0.6 * g('calliope', 'organ', 'accordion', 'glock', 'tuba') + 0.2 * major + 0.2 * stacc
    t['carnival'] = t['funfair']
    t['percussion'] = 0.4 * perc + 0.4 * z(s['drum_dens'] / max(0.5, dens), 0.2, 0.7) + 0.2 * g('percussive', 'timpani')
    t['8bit'] = 0.75 * psg + 0.25 * g('square', 'saw')
    t['desert'] = 0.7 * t['arabic'] + 0.3 * slow
    t['hawaiian'] = 0.5 * g('steel_gtr', 'nylon', 'ac_gtr') + 0.25 * z(s['bends'] + s['porta'], 0, 0.2) + 0.25 * major
    t['cave'] = 0.3 * slow + 0.2 * z(8 - dens, 0, 6) + 0.25 * g('marimba', 'kalimba', 'pads', 'harp') + 0.25 * z(1500 - cen, 0, 1000)
    t['ethnic'] = 0.6 * g('ethnic', 'panflute', 'shakuhachi', 'ocarina', 'taiko', 'steeldrum', 'kalimba') + 0.4 * max(pent_x, in_x) * 0.5
    t['shanty'] = 0.55 * g('accordion', 'fiddle', 'whistle', 'tuba') + 0.25 * z(s['triplet'], 0.05, 0.3) + 0.2 * minor
    t['vaporwave'] = 0.35 * slow + 0.45 * g('ep', 'pads', 'sax', 'syn_bass', 'syn_str') + 0.2 * legato
    t['heartfelt'] = 0.3 * slow + 0.3 * major + 0.2 * legato + 0.2 * g('piano', 'strings', 'harp', 'flute', 'musicbox')
    t['funk'] = 0.5 * g('slap', 'clav', 'ep', 'brass', 'el_gtr', 'el_bass') + 0.3 * s['eighth_off'] + 0.2 * z(bpm, 90, 125)
    t['jawharp'] = 0.4 * z(s['bends'] + s['porta'], 0, 0.25) + 0.35 * g('sitar', 'banjo', 'shamisen') + 0.25 * t['western']
    t['whistle'] = g('whistle', 'ocarina')
    t['reggaeton'] = 0.6 * tres + 0.4 * z(bpm, 80, 100) * (1 - z(bpm, 105, 120))
    t['metal'] = 0.5 * g('dist_gtr') + 0.3 * fast + 0.2 * minor
    t['harmonica'] = g('harmonica')
    t['cartoon'] = 0.5 * g('tuba', 'xylo', 'accordion', 'pizz', 'bassoon', 'clarinet') + 0.2 * swing + 0.3 * stacc
    t['native'] = 0.3 * pent_x + 0.4 * g('panflute', 'shakuhachi', 'flute', 'meltom', 'taiko') + 0.3 * r('tom')
    t['underwater'] = 0.3 * slow + 0.2 * legato + 0.3 * g('pads', 'ep', 'harp', 'vibes', 'marimba', 'celesta') + 0.2 * z(s['porta'], 0, 0.1)
    t['march'] = 0.4 * g('brass', 'tuba') * 0.5 + 0.3 * r('snare') + 0.2 * z(bpm, 100, 130) * (1 - z(bpm, 135, 150)) + 0.1 * major
    t['space'] = 0.5 * g('pads', 'synfx', 'syn_str') + 0.3 * slow + 0.2 * legato
    t['country'] = 0.6 * g('banjo', 'steel_gtr', 'fiddle', 'harmonica') + 0.2 * swing + 0.2 * major
    t['percussion'] = t['percussion']
    t['heroic'] = t['epic']
    return t


def eligible(tr):
    s = tr.get('score')
    if not s or s['n'] < 40 or s['dens'] < 0.8: return False
    ln = tr.get('length')
    if ln is not None and ln < 30: return False
    if tr.get('ended') and tr.get('loop_at') is None and (ln is None or ln < 45): return False      # a one-shot jingle
    t = tr['title'] + ' ' + (tr.get('seq_name') or '')
    return not re.search(r'(\bse\b|\bsfx|jingle|fanfare|\bvoice|sound effect|\blose\d?\b|_lose|game ?over|gameover|'
                         r'level ?up|lvup|\bme_|_me_?\d|\bfail|_clear|\bclear\b|_win\b|\bwin\d?\b|get_item|_get\b)', t, re.I)


SHORTLIST_B = 0.15     # preference for the games on the (substituted) shortlist over the rest of the listened pool


def survey(listen_dir, cls_dir, scored):
    """every eligible track of the pool with its tag percentiles, and its fit with every brief track"""
    rows = []
    for f in sorted(glob.glob(os.path.join(listen_dir, '*.json'))):
        L = json.load(open(f))
        c = os.path.join(cls_dir, os.path.basename(f)); cls = {}
        if os.path.exists(c):
            for e in json.load(open(c))['instruments']: cls[(e['sdat'], e['bank'], e['prg'])] = e
        for i, tr in enumerate(L['tracks']):
            if not eligible(tr): continue
            D, rl = track_instruments(tr, cls)
            title = L.get('title') or (scored.get(L['path']) or {}).get('title') or L['path']
            rows.append(dict(game=L['path'], title=title, track=tr['title'], file=tr['file'], tags=raw_tags(tr, D, rl),
                             top=[(gm.GM[int(p)], round(float(D[p]), 3)) for p in np.argsort(-D)[:4] if D[p] > 0.03],
                             bpm=tr['score']['bpm'], mode=tr['score']['mode']))
    names = sorted(rows[0]['tags'])
    M = np.array([[r['tags'][n] for n in names] for r in rows])
    P = (np.argsort(np.argsort(M, 0), 0) + 0.5) / len(M)               # percentile of every tag over the pool
    idx = {n: i for i, n in enumerate(names)}
    briefs = [(nm, desc, [t for t in V.tags(tg) if t in idx]) for nm, desc, tg in V.TRACKS]
    over = [idx[t] for t in V.tags(V.OVERALL) if t in idx]
    F = np.zeros((len(briefs), len(rows)))
    for b, (_, _, tg) in enumerate(briefs):
        ti = [idx[t] for t in tg]
        F[b] = P[:, ti].mean(1) * 0.85 + P[:, over].mean(1) * 0.15 if ti else P[:, over].mean(1)
    return rows, names, P, idx, briefs, F


def main(listen_dir, cls_dir, scored_p, cat_p, sets_dir, out_dir, sl_p=None):
    from scipy.optimize import linear_sum_assignment
    os.makedirs(out_dir, exist_ok=True)
    scored = {g['path']: g for g in json.load(open(scored_p))}
    onlist = {r['path']: r for r in json.load(open(sl_p))} if sl_p and os.path.exists(sl_p) else {}
    rows, names, P, idx, briefs, F = survey(listen_dir, cls_dir, scored)
    games = sorted({r['game'] for r in rows}); gi = {g: i for i, g in enumerate(games)}
    best = np.full((len(briefs), len(games)), -1.0); bestt = np.zeros((len(briefs), len(games)), int)
    for j, r in enumerate(rows):
        g = gi[r['game']]
        upd = F[:, j] > best[:, g]; best[upd, g] = F[upd, j]; bestt[upd, g] = j
    crit = np.array([min(5.0, (scored.get(g) or {}).get('crit', 0.0)) / 5 for g in games])
    S = 0.75 * best + 0.25 * crit[None, :] + SHORTLIST_B * np.array([g in onlist for g in games], float)[None, :]
    S[best < 0] = -9
    ri, ci = linear_sum_assignment(-S)
    out = []; used = set()
    for b, g in zip(ri, ci):
        j = bestt[b, g]; r = rows[j]; used.add(g)
        alts = sorted([(F[b, k], rows[k]['track']) for k in range(len(rows)) if gi[rows[k]['game']] == g and k != j], reverse=True)[:2]
        sg = scored.get(games[g]) or {}
        out.append(dict(slot=int(b) + 1, astro_track=briefs[b][0], astro_vibe=briefs[b][1], tags=briefs[b][2],
                        game=r['title'], path=games[g], track=r['track'], file=r['file'], fit=round(float(best[b, g]), 3),
                        score=round(float(S[b, g]), 3), criteria=[k for k, v in (sg.get('criteria') or {}).items() if v],
                        crit=sg.get('crit'), backloggd=sg.get('backloggd'),
                        tag_pct={t: round(float(P[j, idx[t]]), 2) for t in briefs[b][2]},
                        instruments=r['top'], bpm=r['bpm'], mode=r['mode'],
                        alternates=[dict(track=t, fit=round(float(v), 3)) for v, t in alts],
                        initial=(onlist.get(games[g]) or {}).get('slot'), replaces=(onlist.get(games[g]) or {}).get('replaces')))
    rest = [g for g in range(len(games)) if g not in used]
    # the bench: the shortlist's games that got no track first (instrument donors / alternates), then the pool
    bench = sorted(rest, key=lambda g: (games[g] not in onlist, -(0.5 * best[:, g].max() + 0.5 * crit[g])))[:7]
    for k, g in enumerate(bench):
        b = int(np.argmax(best[:, g])); j = bestt[b, g]; sg = scored.get(games[g]) or {}
        out.append(dict(slot=len(briefs) + k + 1, astro_track='(bench: instrument donor / alternate for ' + briefs[b][0] + ')',
                        game=rows[j]['title'], path=games[g], track=rows[j]['track'], file=rows[j]['file'],
                        fit=round(float(best[b, g]), 3), criteria=[k_ for k_, v in (sg.get('criteria') or {}).items() if v],
                        crit=sg.get('crit'), backloggd=sg.get('backloggd'), instruments=rows[j]['top']))
    out.sort(key=lambda x: x['slot'])
    json.dump(out, open(os.path.join(out_dir, 'shortlist_final.json'), 'w'), indent=1)
    json.dump(dict(tags=names, tracks=[dict(game=r['title'], track=r['track'], pct={n: round(float(P[k, idx[n]]), 3) for n in names})
                                       for k, r in enumerate(rows)]), open(os.path.join(out_dir, 'track_tags.json'), 'w'))
    print(len(rows), 'eligible tracks from', len(games), 'games')
    for x in out:
        print(f"{x['slot']:2d} {x['astro_track'][:34]:34s} | {x['game'][:30]:30s} | {x['track'][:34]:34s} {x['fit']:.2f}")


SIDES = -0.05         # two tags of a brief whose correlation over the pool is below this are two different sides


def expand(listen_dir, cls_dir, scored_p, old_p, out_dir, n=150):
    """the shortlist grown to n games. The 80 pairings stay. A brief track gets a second game when it has two sides, i.e.
    two of its tags pull apart over the whole pool (hardly any DS track is both), and the second game's track is the one
    that best supplies what the first lacks. The brief with the most sides left gets a third. All other places are bench:
    the games whose music comes closest to the vibe of the whole soundtrack (every tag weighted by how many of the 80
    briefs ask for it). Games the user asked for (knowledge.REQUESTED) always have a place, the old bench where it has the vibe."""
    from scipy.optimize import linear_sum_assignment
    n = int(n); scored = {g['path']: g for g in json.load(open(scored_p))}; old = json.load(open(old_p))
    rows, names, P, idx, briefs, F = survey(listen_dir, cls_dir, scored)
    at = {(r['game'], r['file']): j for j, r in enumerate(rows)}; first = [at[(r['path'], r['file'])] for r in old[:len(briefs)]]
    crit = lambda p: min(5.0, (scored.get(p) or {}).get('crit', 0.0)) / 5
    req = {g['path'] for g in scored.values() if g.get('requested')}
    R = np.corrcoef(P.T); sides = []
    for _, _, tg in briefs:
        ti = [idx[t] for t in tg]; c = R[np.ix_(ti, ti)]; k = np.unravel_index(np.argmin(c), c.shape); sides.append((float(c.min()), tg[k[0]], tg[k[1]]))
    want = [b for b in range(len(briefs)) if sides[b][0] < SIDES]
    keep = {r['path'] for r in old}; rows_ok = np.array([r['game'] in scored or r['game'] in keep for r in rows])      # one rip per game
    used = {rows[j]['game'] for j in first}; have = {b: [first[b]] for b in range(len(briefs))}; cr = np.array([crit(r['game']) for r in rows])

    def add(bs):
        """the best free game for each of the briefs bs, one game each"""
        free = [j for j, r in enumerate(rows) if r['game'] not in used and rows_ok[j]]; gs = sorted({rows[j]['game'] for j in free}); gi = {g: k for k, g in enumerate(gs)}
        S = np.full((len(bs), len(gs)), -9.0); T = np.zeros((len(bs), len(gs)), int); fj = np.array(free); fg = np.array([gi[rows[j]['game']] for j in free])
        for a, b in enumerate(bs):
            ti = [idx[t] for t in briefs[b][2]]; cov = np.maximum(P[have[b]][:, ti].max(0), P[fj][:, ti]).mean(1)
            v = 0.5 * cov + 0.35 * F[b, fj] + 0.15 * cr[fj]
            for j, g, x in zip(fj, fg, v):
                if x > S[a, g]: S[a, g] = x; T[a, g] = j
        for a, g in zip(*linear_sum_assignment(-S)): have[bs[a]].append(int(T[a, g])); used.add(gs[g])

    def lacks(b, j, before):
        """the tags of brief b that track j has clearly more of than the tracks before it"""
        d = [(float(P[j, idx[t]] - P[before, idx[t]].max()), t) for t in briefs[b][2]]
        return [t for x, t in sorted(d, reverse=True) if x > 0.02]

    while True:                                            # a second game that brings nothing new is not deserved
        add(want); idle = [b for b in want if not lacks(b, have[b][1], have[b][:1])]
        if not idle: break
        for b in want: used.discard(rows[have[b].pop()]['game'])
        want = [b for b in want if b not in idle]
    left = {b: len(briefs[b][2]) * (1 - np.max(P[have[b]][:, [idx[t] for t in briefs[b][2]]], 0).mean()) for b in want}
    three = max(left, key=left.get); add([three])
    w = collections.Counter(t for _, _, tg in briefs for t in tg); W = np.array([w.get(t, 0) for t in names], float); W /= W.sum()
    V_ = P @ W; vibe = (np.argsort(np.argsort(V_)) + 0.5) / len(V_); per = collections.defaultdict(list)
    for j, r in enumerate(rows): per[r['game']].append(j)
    game_v = {g: float(np.mean(sorted(V_[js], reverse=True)[:8])) for g, js in per.items()}
    gv = sorted(game_v.values()); rank = lambda g: np.searchsorted(gv, game_v[g]) / len(gv)
    must = req | keep; series = collections.Counter(); bench = []
    for g in sorted((g for g in per if g not in used and rows_ok[per[g][0]]), key=lambda g: (g not in must, -(0.75 * rank(g) + 0.25 * crit(g)))):
        k = rows[per[g][0]]['title'].split()[0].lower()
        if g not in must and series[k] >= 2: continue      # two games of a series at most
        if g not in req and max(vibe[j] for j in per[g]) < 0.9: continue       # nothing on it that has the overall vibe
        series[k] += 1; bench.append(g)
    out = []; prev = {r['path']: r for r in old}

    def entry(j, **k):
        r = rows[j]; g = scored.get(r['game']) or {}
        return dict(k, game=r['title'], path=r['game'], track=r['track'], file=r['file'], criteria=[c for c, v in (g.get('criteria') or {}).items() if v], crit=g.get('crit'),
                    backloggd=g.get('backloggd'), instruments=r['top'], bpm=r['bpm'], mode=r['mode'], requested=r['game'] in req, new=r['game'] not in prev)
    for place, role in enumerate(('first', 'second', 'third')):
        for b, js in have.items():
            if len(js) > place:
                j = js[place]; ti = [idx[t] for t in briefs[b][2]]
                e = entry(j, slot=0, role=role, for_slot=b + 1, astro_track=briefs[b][0], astro_vibe=briefs[b][1], tags=briefs[b][2], fit=round(float(F[b, j]), 3),
                          tag_pct={t: round(float(P[j, idx[t]]), 2) for t in briefs[b][2]})
                if place: e['adds'] = lacks(b, j, js[:place])
                elif b in want: e['sides'] = [sides[b][1], sides[b][2], round(sides[b][0], 2)]
                out.append(e)
    for g in bench[:n - len(out)]:
        own = [j for j in per[g] if not rows[j]['file'].endswith('.smd')] or per[g]         # songs the rip names (dse.py also reads the others)
        j = max(own, key=lambda j: V_[j]); out.append(entry(j, slot=0, role='bench', astro_track='(bench: overall vibe)', fit=round(float(vibe[j]), 3), game_vibe=round(float(rank(g)), 2)))
    for k, e in enumerate(out): e['slot'] = k + 1
    os.makedirs(out_dir, exist_ok=True); json.dump(out, open(os.path.join(out_dir, 'shortlist_final.json'), 'w'), indent=1)
    c = collections.Counter(e['role'] for e in out); print(len(rows), 'tracks of', len(per), 'games;', dict(c)); print('left out although asked for:', [g for g in req if g not in {e['path'] for e in out}])
    return out


if __name__ == '__main__':
    if sys.argv[1] == 'expand': expand(*sys.argv[2:8])
    else: main(*sys.argv[1:8])
