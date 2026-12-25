"""Lists of a finished Konamfont.
usage: report.py <work dir> <cast.json> <font.sf2> <samples.csv> <presets.csv>
samples.csv: every different sample of the Konami games and every place it has in the font; presets.csv: every preset and drum key and its source"""
import sys, os, json, csv, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'dsgm'), os.path.join(HERE, '..', 'port', 'kceo_sf')]
import gm, sf2
from cast import game
NOTE = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']


def key(k): return '' if k is None else f'{NOTE[int(round(k)) % 12]}{int(round(k)) // 12 - 1}'


HOW = {'fits': 'fits', 'variation': 'fits', 'wave': 'plain wave', 'swell': 'cymbal the game lets swell', 'timpani': 'fits', 'extra': 'fits', 'closest': 'closest Konami sample', 'other game': 'no Konami sample fits: closest sample of another SNES game'}
OWN_FX = {27: 39, 28: 40, 32: 44, 34: 46, 84: 62}                        # keys of the drum kits that play a sound of the SFX kit


def main(w, castp, sf, out_s, out_p):
    j = lambda f: json.load(open(os.path.join(w, f))); c = j(castp); R = dict(k=j('table_k.json'), o=j('table_o.json')); names = {(b, p): n for n, b, p in sf2.Reader(sf).presets()}; at = collections.defaultdict(list); rows = []
    import sfx
    for x in sorted(c['presets'], key=lambda x: (x['bank'], x['program'])):
        r = R[x['src']][x['idx']]; at[(x['src'], x['idx'])].append((f"{x['bank']}:{x['program']} {x['name']}", HOW[x['how']])); rows.append((x['bank'], x['program'], x['name'], '', gm.GM[x['program']], game(r['game']), f"sample {r['s']}", HOW[x['how']]))
        for i, lo, hi in (c.get('splits') or {}).get(f"{x['bank']}:{x['program']}", []):
            if i != x['idx']: at[('k', i)].append((f"{x['bank']}:{x['program']} {x['name']} (keys {lo}-{hi})", 'fits')); rows.append((x['bank'], x['program'], x['name'], f'{lo}-{hi}', gm.GM[x['program']], game(R['k'][i]['game']), f"sample {R['k'][i]['s']}", 'fits'))
    for K, k in c['kits'].items():
        if K == 'sfx': continue
        main_kit = int(K) in (0, 8, 16, 24, 25, 32, 40, 48)
        for q, x in k['keys'].items():
            if main_kit and int(q) in OWN_FX and str(OWN_FX[int(q)]) in c['kits'].get('sfx', {}):
                e = c['kits']['sfx'][str(OWN_FX[int(q)])]; rows.append((128, int(K), names.get((128, int(K)), k['name']), q, sfx.R[OWN_FX[int(q)]][0], game(e['game']), f"sound effect {e['id']}", 'sound effect')); continue
            r = R[x['src']][x['idx']]; how = HOW.get(x['how'], 'same drum as key ' + x['how'].split()[-1]); at[(x['src'], x['idx'])].append((f"kit {K} {k['name']} key {q}", how)); role = x.get('role') or gm.ROLE.get(int(q), ''); rows.append((128, int(K), names.get((128, int(K)), k['name']), q, gm.DRUMS.get(int(q), role) if main_kit and not x.get('role') and hasattr(gm, 'DRUMS') else role, game(r['game']), f"sample {r['s']}", how))
    for q, e in c['kits'].get('sfx', {}).items():
        nm, prog = sfx.R[int(q)][:2]
        if int(q) < 100: rows.append((128, 56, 'SFX', q, nm, game(e['game']), f"sound effect {e['id']}", 'sound effect'))
        for p, b in prog: rows.append((b, p, names.get((b, p), nm), '', nm, game(e['game']), f"sound effect {e['id']}", 'sound effect'))
    rows.sort(key=lambda r: (r[0], r[1], int(r[3]) if str(r[3]).isdigit() else 0))
    with open(out_p, 'w', newline='', encoding='utf-8-sig') as f: o = csv.writer(f); o.writerow(['bank', 'program', 'preset', 'drum key / range', 'GM instrument or drum', 'game', 'source', 'why']); o.writerows([r if r[0] == 128 or r[1] < 200 else r for r in rows])
    lost = 0; first = {}
    for g in c['copies']:
        for i in g[1:]: first[i] = g[0]
    with open(out_s, 'w', newline='', encoding='utf-8-sig') as f:
        o = csv.writer(f); o.writerow(['game', 'sample', 'kind', 'root key', 'lowest note played', 'highest note played', 'notes in the music', 'length (samples)', 'loop start', 'loop length', 'place in the font', 'all places', 'same recording as'])
        for i, r in enumerate(R['k']):
            m = first.get(i, i); L = at.get(('k', m), []); lost += not L; n = r['brr'] // 9 * 16; mel = r['root'] is not None and c['kinds'][str(i)] == 'mel'
            o.writerow([game(r['game']) + (' (sound effects)' if r['game'].startswith('fx_') else ''), r['s'], dict(mel='instrument', drum='drum', voice='voice', fx='effect')[c['kinds'][str(i)]], f"{key(r['root'])} ({r['root']:.2f})" if mel else '', key(r['key_lo']) if mel else '', key(r['key_hi']) if mel else '', r['notes'], n, '' if r['loop'] is None else r['loop'], r['played_loop'] or '' if r['loop'] is not None else '', L[0][0] if L else '', '; '.join(a for a, _ in L), f"{game(R['k'][m]['game'])} {R['k'][m]['s']}" if m != i else ''])
    k = collections.Counter(r[-1] for r in rows); print(len(R['k']), 'Konami samples,', lost, 'without a place'); print(dict(k.most_common(8))); return lost


if __name__ == '__main__': main(*sys.argv[1:6])
