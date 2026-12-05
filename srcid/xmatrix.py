"""Print the pairwise matrices of deep/xcheck2_<name>.json.  usage: python3 xmatrix.py <name>"""
import json, sys
d = json.load(open(f'deep/xcheck2_{sys.argv[1]}.json'))
short = lambda s: ('SBM' if s.startswith('sbm') else s.split('|')[1].split('/')[-1][:14])
keys = list(d['copies']); M = {(p['ref'], p['cand']): p for p in d['pairs']}
for fld, lab in (('ap', 'breath/noise part'), ('hp', 'high-passed waveform'), ('common_band_hz', 'shared band, Hz')):
    print(f'{lab} (row = reference window, col = candidate)')
    print(' ' * 16 + ''.join(f'{short(k)[:9]:>10s}' for k in keys))
    for a in keys:
        cells = []
        for b in keys:
            v = M.get((a, b), {}).get(fld)
            cells.append(f'{"-":>10s}' if v is None else (f'{v:>10d}' if isinstance(v, int) else f'{v:>10.3f}'))
        print(f'{short(a):16s}' + ''.join(cells))
