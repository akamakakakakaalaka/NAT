"""Scan scene modules from Modland (artist folders) for the untraced SBM samples, with hatscan's padded scoring.
usage: SBM_ONLY=0,1,... PERC_GATE=0.7 python3 modland_scan.py <artist-regex> <out.jsonl> [workers]
Modules are freely distributed scene works; only their sample hits are kept, nothing is stored."""
import os, sys, re, json, urllib.parse
S = os.environ.get('SRCID_DIR', '.'); sys.path.insert(0, S)
os.environ['PERC_OUT'] = sys.argv[2]
import hatscan, scanlib, scan_mods
if os.environ.get('MODSMP'): scan_mods.B = S + '/' + os.environ['MODSMP']
IDX = os.environ.get('MODLAND_INDEX', S + '/allmods.txt')
def items(rx):
    R = re.compile(rx, re.I); out = []
    for l in open(IDX, encoding='latin1'):
        sz, p = l.rstrip('\n').split('\t', 1)
        parts = p.split('/')
        if len(parts) < 3 or not R.search(parts[0] + '/' + parts[1]): continue
        if not re.search(r'\.(xm|mod|it|s3m)$', p, re.I): continue
        out.append(dict(path='Modland/' + p, href='https://ftp.modland.com/pub/modules/' + urllib.parse.quote(p), size=int(sz)))
    return out
def extract(f, item):
    smp, _ = scan_mods.extract(f, dict(path='x/' + item['path'].split('/', 2)[2]))
    return smp, dict(game=item['path'], platform='module', year=None)
if __name__ == '__main__':
    its = items(sys.argv[1]); print(len(its), 'modules', sum(i['size'] for i in its) / 1e6, 'MB', flush=True)
    scanlib.run(its, extract, sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 2)
