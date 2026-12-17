"""Internet Archive -> selection for sf2_mass.py. Direct .sf2/.sf3 files, plus .sf2/.sf3 members listed inside zip/7z/rar
archives (fetched one member at a time through archive.org's archive browsing). Same dump filter as the other sources."""
import json, subprocess, re, os, sys, time, urllib.parse, html
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from select_lib import verdict
S = {x['identifier']: x for x in json.load(open('search.json'))}
def txt(v): return ' '.join(v) if isinstance(v, list) else str(v or '')
MEM = 'members.jsonl'; mem = {}
if os.path.exists(MEM):
    for l in open(MEM): r = json.loads(l); mem[(r['id'], r['arc'])] = r['members']
def members(i, arc):
    if (i, arc) in mem: return mem[(i, arc)]
    if os.environ.get('IA_NOLIST'): return []
    u = f'https://archive.org/download/{urllib.parse.quote(i)}/{urllib.parse.quote(arc)}/'
    r = subprocess.run(['curl', '-s', '-L', '-m', '180', u], capture_output=True); t = r.stdout.decode('utf8', 'replace')
    out = []
    for m in re.finditer(r'<tr>(.*?)</tr>', t, re.S):
        h = re.search(r'href="([^"]+)"', m.group(1)); sz = re.findall(r'<td[^>]*>\s*(\d+)\s*</td>', m.group(1))
        if not h: continue
        path = urllib.parse.unquote(html.unescape(h.group(1))).split(arc + '/', 1)[-1]
        if path.lower().endswith(('.sf2', '.sf3')): out.append((path, int(sz[-1]) if sz else 0))
    with open(MEM, 'a') as f: f.write(json.dumps(dict(id=i, arc=arc, members=out)) + '\n')
    mem[(i, arc)] = out; time.sleep(0.5); return out
known = {(a['name'].split('/')[-1].lower(), a['size']) for a in json.load(open('../hf/select_hf.json'))}
sel, stat = [], {}
for l in open('files.jsonl'):
    x = json.loads(l); it = S.get(x['id'], {})
    itext = ' '.join(txt(it.get(k)) for k in ('title', 'subject')) + ' ' + txt(it.get('description'))[:300]
    ITEMDUMP = re.compile(r"(?i)(conversion of|converted from|samples (taken )?from the|sampled from|cdxtract|vintage syn|sound library|sample library|sample cd|factory (library|sounds|samples)|rom dump|dumped|phone models|mobile phone|edirol|wingroove|e-?mu |emax|akai|roland|korg|yamaha|kurzweil|ensoniq|casio|proteus|sound ?canvas|factory dis[ck]|fairlight|walkman|phone rom)")
    idump = bool(ITEMDUMP.search(itext)) or verdict(itext, txt(it.get('title')), 0) == 'skip:dump'
    cand = []
    for f in x['files']:
        n = f['name']; lo = n.lower()
        if lo.endswith(('.sf2', '.sf3')): cand.append((n, f['size'], None))
        elif lo.endswith(('.zip', '.7z', '.rar')) and f['size'] < 8e9 and not lo.endswith('_64kb_mp3.zip'):
            for p, s in members(x['id'], n): cand.append((p, s, n))
    for n, s, arc in cand:
        base = n.split('/')[-1]
        text = (itext + ' ' if len(cand) <= 3 else '') + n
        v = verdict(text, base, s)
        if idump: v = "skip:dump"
        if v.startswith('skip'): stat[v] = stat.get(v, 0) + 1; continue
        if (base.lower(), s) in known: stat['dup'] = stat.get('dup', 0) + 1; continue
        known.add((base.lower(), s))
        q = urllib.parse.quote
        url = f'https://archive.org/download/{q(x["id"])}/' + (q(arc) + '/' if arc else '') + q(n)
        sel.append(dict(id=f'ia:{x["id"]}/' + (arc + '/' if arc else '') + n, name=base, size=s, cls=v, src='ia:' + x['id'], url=url))
        stat[v] = stat.get(v, 0) + 1
sel.sort(key=lambda a: (a['cls'] != 'game', a['size']))
json.dump(sel, open('select_ia.json', 'w'), indent=0)
print(stat, '->', len(sel), 'selected', round(sum(a['size'] for a in sel) / 1e9, 1), 'GB')
