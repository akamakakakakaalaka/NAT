"""Parse the 2sf.joshw.info listing into a game catalogue and join Wikidata genres.

usage: catalog.py cat/2sf.json wiki/wd.json out/catalog.json
"""
import json, re, sys, unicodedata, difflib

def norm(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    s = s.replace('&', ' and ').replace("'", '')
    s = re.sub(r'\b(the|a|an|ds|nds)\b', ' ', s)
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()

def parse(path):
    base = path.split('/')[-1][:-3]
    fmt = re.search(r'\[(NDS|NCSF)\]$', base)
    fmt = fmt.group(1) if fmt else '?'
    groups = re.findall(r'\(([^()]*)\)', base)
    head = re.split(r'\s*\(', base, 1)[0]
    titles = [t.strip() for t in re.split(r'\s*\[|\]\s*', head) if t.strip() and t.strip() not in ('DSiWare', 'DSIWare')]
    date = next((g for g in groups if re.match(r'^\d{4}', g)), '')
    rest = groups[groups.index(date) + 1:] if date in groups else groups
    dev = [x for x in (rest[0].split(', ') if len(rest) > 0 else []) if x and x != '-']
    pub = [x for x in (rest[1].split(', ') if len(rest) > 1 else []) if x and x != '-']
    if len(rest) == 1: pub = dev; dev = []
    alts = []
    for t in titles[1:]: alts += [a.strip() for a in t.split(',')]
    return dict(path=path, title=titles[0] if titles else head, alts=alts, date=date, year=date[:4], dev=dev, pub=pub,
                fmt=fmt, dsiware='dsiware' in path.lower(), proto='prototype' in path.lower() or 'unreleased' in path.lower())

def main(cat, wd, out):
    items = [x for x in json.load(open(cat)) if x['path'].endswith('.7z')]
    wdd = json.load(open(wd))['results']['bindings']
    idx = {}
    for b in wdd:
        rec = dict(qid=b['game']['value'].rsplit('/', 1)[1], label=b['gameLabel']['value'],
                   genres=[g for g in b['genres']['value'].split('|') if g],
                   wdev=[g for g in b['devs']['value'].split('|') if g], wpub=[g for g in b['pubs']['value'].split('|') if g])
        for n in [rec['label']] + [a for a in b['aliases']['value'].split('|') if a]:
            idx.setdefault(norm(n), rec)
    keys = list(idx)
    games = []
    for x in items:
        g = parse(x['path']); g['href'] = x['href']; g['size'] = x['size']
        hit = None
        for t in [g['title']] + g['alts']:
            k = norm(t)
            if k in idx: hit = idx[k]; break
        if not hit:
            m = difflib.get_close_matches(norm(g['title']), keys, 1, 0.92)
            if m: hit = idx[m[0]]
        g['wikidata'] = hit
        games.append(g)
    json.dump(games, open(out, 'w'), indent=1, ensure_ascii=False)
    print(len(games), 'sets;', sum(1 for g in games if g['wikidata']), 'matched to Wikidata;',
          sum(1 for g in games if g['fmt'] == 'NCSF'), 'NCSF')

if __name__ == '__main__':
    main(*sys.argv[1:])
