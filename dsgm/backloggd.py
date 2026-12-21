"""Underrated / underrated-soundtrack status of DS games from Backloggd user lists.
Inputs: Firecrawl job exports of scraped Backloggd list pages (rows with url, title, description, content markdown).
Each list is classed from its title and description:
  und  - the list is about underrated / hidden-gem / overlooked / obscure / forgotten / niche / underplayed games
  mus  - the list is about soundtracks / OSTs / game music / VGM
  both - an underrated-*soundtrack* list (both of the above)
Lists that call games overrated / worst / bad are skipped. A game counts once per list.
usage: backloggd.py <catalog.json> <out.json> <export.json> [export.json ...] [--platforms wikidata_platforms.json] [--twins wikidata_twins.json]
A title whose Wikidata item also covers other platforms (Sonic Colors, Call of Duty...) only counts in DS-specific lists
or where the list shows the DS version's own IGDB cover."""
import sys, os, json, re, difflib, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

MUS = re.compile(r"\b(osts?|soundtracks?|music|musical|vgm|songs?|tracks?|bangers?|bops?|composers?|scores?|trilhas?|bgm)\b", re.I)
UND = re.compile(r"(underrated|under-rated|hidden[ -]?gems?|\bgems\b|overlooked|underappreciated|under-appreciated|"
                 r"slept[ -]on|obscure|forgotten|underplayed|niche|deserve[sd]? more|unsung|lesser[ -]known|"
                 r"less[ -]known|unknown|nobody (talks|knows|played)|no one (talks|plays)|underground|cult classics?)", re.I)
NEG = re.compile(r"(overrated|over-rated|\bworst\b|horrible|dismal|allergic|\bhate\b|\bbad\b|annoying|disappoint)", re.I)


def norm(t):
    t = t.lower().replace('&amp;', '&').replace('&#39;', "'").replace('’', "'")
    t = re.sub(r'\(.*?\)|\[.*?\]', ' ', t)
    t = t.replace('&', ' and ').replace('é', 'e')
    t = re.sub(r"[^a-z0-9]+", ' ', t)
    t = re.sub(r'\bnintendo ds\b', ' ds ', t)
    t = re.sub(r'\b(the|a|an)\b', ' ', t)
    return ' '.join(t.split())


DSLIST = re.compile(r"(\bn?dsi?\b|nintendo ds|\bdual screen|handheld)", re.I)
OTHER = {'Nintendo DS', 'Nintendo DSi', 'DSiWare', 'Nintendo DSi Shop'}


def games_in(md):
    """[(name, igdb cover id)] in list order; the cover id tells apart same-named games of different platforms"""
    out = []; seen = set()
    for m in re.finditer(r'!\[([^\]]+)\]\(https://images\.igdb\.com/igdb/image/upload/[^/]+/([A-Za-z0-9]+)\.[a-z]+\)', md):
        t = m.group(1).strip()
        if t and (t, m.group(2)) not in seen: seen.add((t, m.group(2))); out.append((t, m.group(2)))
    return out


def main(cp, outp, exports, platforms=None, twinsp=None):
    sets = json.load(open(cp))
    plat = json.load(open(platforms)) if platforms else {}
    twins = json.load(open(twinsp)) if twinsp else {}
    import knowledge
    multi = set()   # sets whose Wikidata item also covers other platforms' versions, or that share their name with one
    for i, s in enumerate(sets):
        w = s.get('wikidata') or {}; q = w.get('qid')
        if (q and set(plat.get(q, [])) - OTHER) or w.get('label') in twins or knowledge.NAMESAKE.search(s['title']):
            multi.add(i)
    index = {}
    for i, s in enumerate(sets):
        for t in [s['title']] + list(s.get('alts') or []):
            n = norm(t)
            if n:
                index.setdefault(n, set()).add(i)
                if not n.endswith(' ds') and not n.startswith('ds '): index.setdefault(n + ' ds', set()).add(i)
    keys = list(index)
    rows = {}
    for p in exports:
        for r in json.load(open(p))['rows']:
            if r.get('status') == 'completed' and r.get('content') and '/list/' in (r.get('url') or ''):
                rows[r['url'].rstrip('/')] = r
    cnt = {k: collections.Counter() for k in ('und', 'mus', 'both')}
    where = collections.defaultdict(list); lists = []; memo = {}
    # covers seen in DS-specific lists are the DS versions' covers; names seen with several covers are split by
    # platform on IGDB, so a DS-confirmed cover then really means the DS game
    ds_cover = set(); covers_of = collections.defaultdict(set)
    for url, r in rows.items():
        txt = f"{r.get('title') or ''} {(r.get('description') or '')[:300]} {url.rsplit('/', 1)[-1].replace('-', ' ')}"
        for g, c in games_in(r['content']):
            covers_of[norm(g)].add(c)
            if DSLIST.search(txt): ds_cover.add(c)
    skipped = collections.Counter()
    for url, r in rows.items():
        title = re.sub(r"\s*a list of games by.*$", '', r.get('title') or '').strip(" '\"")
        desc = (r.get('description') or '')[:300]
        slug = url.rsplit('/', 1)[-1].replace('-', ' ')
        text = f'{title} {desc} {slug}'
        if NEG.search(title + ' ' + slug): continue
        und = bool(UND.search(text)); mus = bool(MUS.search(title + ' ' + slug)) or bool(re.search(r'\b(ost|soundtrack|music)\b', desc, re.I))
        if not (und or mus): continue
        gs = games_in(r['content'])
        dslist = bool(DSLIST.search(text))
        lists.append(dict(url=url, title=title, und=und, mus=mus, ds=dslist, n=len(gs)))
        hit = set()
        for g, cov in gs:
            n = norm(g)
            if n not in memo:
                ids = index.get(n)
                if not ids:
                    m = difflib.get_close_matches(n, keys, 1, 0.93)
                    ids = index.get(m[0]) if m else None
                memo[n] = ids or set()
            for i in memo[n]:
                if i in multi and not dslist and not (cov in ds_cover and len(covers_of[n]) > 1):
                    skipped[sets[i]['title']] += 1; continue          # most likely the other platform's version
                hit.add(i)
        for i in hit:
            if und: cnt['und'][i] += 1
            if mus: cnt['mus'][i] += 1
            if und and mus: cnt['both'][i] += 1
            where[i].append(title[:60])
    res = {}
    for i in set(cnt['und']) | set(cnt['mus']):
        s = sets[i]
        res[s['path']] = dict(title=s['title'], und=cnt['und'][i], mus=cnt['mus'][i], both=cnt['both'][i], seen_in=where[i][:15])
    json.dump(dict(lists=lists, games=res), open(outp, 'w'), indent=1)
    print(len(lists), 'lists used:', sum(l['und'] for l in lists), 'underrated,', sum(l['mus'] for l in lists), 'music,',
          sum(l['und'] and l['mus'] for l in lists), 'both;', len(res), 'DS sets named')
    print('mentions not counted (multi-platform title, list not about the DS version):', sum(skipped.values()),
          skipped.most_common(12))
    top = sorted(res.values(), key=lambda x: (-(x['und'] + x['mus']), x['title']))
    for x in top[:70]: print(x['und'], x['mus'], x['both'], x['title'])


if __name__ == '__main__':
    a = sys.argv[1:]; opt = {}
    for o in ('--platforms', '--twins'):
        if o in a: k = a.index(o); opt[o] = a[k + 1]; del a[k:k + 2]
    main(a[0], a[1], a[2:], opt.get('--platforms'), opt.get('--twins'))
