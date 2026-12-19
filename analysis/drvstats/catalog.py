#!/usr/bin/env python3
"""Cross-check a GBA audio-driver catalog (xlsx, first sheet: Game, Best finding, ...) against what each
gsf.joshw.info set contains: MP2000's 'Smsh' SoundInfo id in the GSF lib (static), and whether MP2000's
SoundInfo was live while the songs played (runtime, from extract.py output).

usage: catalog.py <catalog.xlsx> <classify.jsonl> <out.csv> [<extract out.jsonl> ...] [--confirmed "title;title;..."]
  --confirmed: titles you already know to be MP2000 (noted in the output)
"""
import sys, re, json, csv, difflib, collections, unicodedata
import openpyxl


def norm(t):
    t = unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode().lower()
    t = re.sub(r'^(.*), (the|a|an)\b', r'\2 \1', t)
    t = t.replace('&', ' and ')
    t = re.sub(r"[^a-z0-9]+", ' ', t)
    t = re.sub(r'\b(the|a|an)\b', ' ', t)
    return ' '.join(t.split())


def set_names(s):
    base = re.sub(r'\s*\(\d{4}.*$', '', s)
    alts = re.findall(r'\[([^\]]+)\]', base)
    main = re.sub(r'\s*\[[^\]]+\]', '', base).strip()
    names = [main] + alts
    if ' - ' in main:                       # "Smurfs, The - The Revenge of the Smurfs": also try the subtitle alone
        sub = main.split(' - ', 1)[1]
        if len(sub.split()) >= 3: names.append(sub)
    return names


def is_mp2k(drv):
    return bool(drv) and ('MP2000' in drv or 'MusicPlayer2000' in drv)


def main():
    a = sys.argv[1:]
    conf = []
    if '--confirmed' in a:
        i = a.index('--confirmed'); conf = [norm(x) for x in a[i + 1].split(';') if x.strip()]; del a[i:i + 2]
    xl, cls, out = a[:3]
    wb = openpyxl.load_workbook(xl, read_only=True, data_only=True)
    rows = list(wb.worksheets[0].iter_rows(values_only=True))[1:]
    cat = {}
    for r in rows:
        if r[0]: cat.setdefault(norm(str(r[0])), (str(r[0]), r[1] or '', r[2] or ''))
    keys = list(cat)
    runtime = collections.defaultdict(list)
    for p in a[3:]:
        for l in open(p):
            j = json.loads(l)
            if not j.get('error'): runtime[j['game']].append(bool(j.get('mp2k')))
    res = []
    for l in open(cls):
        x = json.loads(l)
        if not x['libs']: continue
        hit = None
        for nm in set_names(x['set']):
            n = norm(nm)
            if n in cat: hit = cat[n]; how = 'exact'; break
        if not hit:
            best = (0, None)
            for nm in set_names(x['set']):
                for m in difflib.get_close_matches(norm(nm), keys, n=1, cutoff=0.88):
                    sc = difflib.SequenceMatcher(None, norm(nm), m).ratio()
                    if sc > best[0]: best = (sc, m)
            if best[1]: hit = cat[best[1]]; how = f'fuzzy {best[0]:.2f}'
        rt = runtime.get(x['set'])
        res.append(dict(set=x['set'], catalog_game=hit[0] if hit else '', catalog_driver=hit[1] if hit else '',
                        catalog_evidence=hit[2] if hit else '', match=how if hit else 'none',
                        smsh_in_lib=x['mp2000'], mp2000_live=(round(sum(rt) / len(rt), 2) if rt else ''),
                        confirmed_mp2000=any(c in norm(' '.join(set_names(x['set']))) for c in conf)))
    for r in res:
        c = is_mp2k(r['catalog_driver'])
        r['agree'] = '' if not r['catalog_driver'] else ('yes' if c == r['smsh_in_lib'] else 'NO')
    with open(out, 'w', newline='') as fo:
        w = csv.DictWriter(fo, fieldnames=list(res[0])); w.writeheader(); w.writerows(res)
    m = [r for r in res if r['catalog_driver']]
    print(len(res), 'sets with a GSF lib;', len(m), 'matched to the catalog;',
          sum(r['agree'] == 'yes' for r in m), 'agree;', sum(r['agree'] == 'NO' for r in m), 'disagree')
    for r in m:
        if r['agree'] == 'NO': print('  ', r['set'][:70], '| catalog:', r['catalog_driver'], '| Smsh:', r['smsh_in_lib'], '| live:', r['mp2000_live'])
    q = [r for r in res if r['smsh_in_lib'] and r['mp2000_live'] != '' and r['mp2000_live'] < 0.5]
    print(len(q), 'sets have the MP2000 signature but MP2000 is not playing most measured songs:')
    for r in q: print('  ', r['set'][:70], '| catalog:', r['catalog_driver'] or '-', '| live:', r['mp2000_live'])


if __name__ == '__main__':
    main()
