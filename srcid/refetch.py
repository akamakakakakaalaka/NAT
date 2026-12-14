"""Re-extract the full-length audio of a scan hit (Game Mods / VGM Rips / JoshW / N64), with a download cache.
get(hit) -> (samples list [(name, x)], chosen x, native rate or None)"""
import os, sys, json, hashlib, subprocess, tempfile, shutil, glob, numpy as np
S = __import__('os').environ.get('SRCID_DIR', '.'); sys.path.insert(0, S)
import scanlib
C = S + '/cache'; os.makedirs(C, exist_ok=True)
_cat = {}
def cat(name):
    if name not in _cat: _cat[name] = json.load(open(f'{S}/cat/{name}.json'))
    return _cat[name]
def fetch(href):
    p = C + '/' + hashlib.md5(href.encode()).hexdigest()
    if not os.path.exists(p):
        if not scanlib.fetch(href, p + '.%d.part' % os.getpid()): return None
        os.replace(p + '.%d.part' % os.getpid(), p)
    return p
_mem = {}
def samples_of(src, path, sample=None):
    key = (src, path, sample if src == 'vgm' else None)
    if key in _mem: return _mem[key]
    out = []
    if src == 'mods':
        import scan_mods
        it = [i for i in cat('gamemods') if i['path'] == path][0]
        f = fetch(it['href']); out = scan_mods.extract(f, it)[0] if f else []
    elif src == 'vgm':
        import vgmx, scan_vgm
        it = [i for i in scan_vgm.games() if i['path'] == path][0]
        fn = sample.split(':', 1)[1] if sample and ':' in sample else None
        for h in it['hrefs']:
            if fn and h.rsplit('/', 1)[-1] != fn: continue
            f = fetch(h)
            if not f: continue
            try:
                s, _ = vgmx.extract(open(f, 'rb').read()); out += [(k + ':' + h.rsplit('/', 1)[-1], x) for k, x in s]
            except Exception: pass
    elif src in ('joshw', 'n64'):
        plat = path.split('/')[0]
        sub = path.split('/', 1)[1]
        it = [i for i in cat(plat) if i['path'] == sub][0]
        f = fetch(it['href'])
        if f:
            t = tempfile.mkdtemp(dir=S + '/tmp')
            try:
                subprocess.run(['7z', 'x', '-y', '-o' + t + '/x', f], capture_output=True)
                if src == 'joshw':
                    import scan_joshw; out = scan_joshw.process(t + '/x', plat)
                else:
                    import scan_n64, n64survey as sv, n64banks as nb
                    for z in glob.glob(t + '/x/**/*.7z', recursive=True): subprocess.run(['7z', 'x', '-y', '-o' + z + '_x', z], capture_output=True)
                    try:
                        rom, rams, tags, nm = sv.load_states(t + '/x'); r = nb.n64_all_states(rom, rams) if rom or rams else []
                    except Exception: r = []
                    r += scan_n64.extras(t + '/x'); out = [(n, np.asarray(x, np.float32)) for n, x, _ in r]
            finally: shutil.rmtree(t, ignore_errors=True)
    out = [(n, np.asarray(x, np.float32)) for n, x in out if len(x)]
    _mem.clear(); _mem[key] = out
    return out
def get(h):
    smp = samples_of(h['src'], h['_path'], h.get('sample'))
    cand = [x for n, x in smp if n == h.get('sample')] if h.get('sample') else []
    if not cand: cand = [x for n, x in smp]
    if not cand: return smp, None
    # the scan stored n = length after its truncation (65536 for long ones)
    cand.sort(key=lambda x: abs(min(len(x), 65536) - h['n']))
    return smp, cand[0]
