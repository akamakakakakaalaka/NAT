"""All-fonts closest-sound scan: every sample of every freely distributed SoundFont the earlier scans covered (and the
Internet Archive ones they had not reached yet), scored against all 1,439 recordings with allscan_core's distance.
Fonts are downloaded one at a time per host, scanned and deleted; for each recording four top-K lists are kept:
  any        the closest samples whatever their quality or instrument
  cat        the closest samples of the instrument the label names (GM-layout font program/drum note, or the name)
  better     the closest samples of clearly better quality than the game copy (bit depth +2 and real bandwidth x1.25,
             or twice the sample rate without stopping at the game copy's Nyquist)
  bettercat  both
Only samples that are in some list keep their audio (full sample up to 12 s, int16, with loop points and root key).
usage: python3 allscan.py <outdir>      (cwd srcid_ms; SRCID_DIR set; resumes)"""
import os, sys, re, json, time, hashlib, struct, subprocess, zipfile, threading, queue, io, urllib.parse, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '../ms'))
import sf2
from concurrent.futures import ProcessPoolExecutor

OUT = sys.argv[1]; DL = OUT + '/dl'; SV = OUT + '/saved'
K = 24; LISTS = ('any', 'cat', 'better', 'bettercat')
MAXB = int(os.environ.get('SF_MAXB', 600 << 20)); NW = int(os.environ.get('SF_NW', 3)); PAUSE = float(os.environ.get('SF_PAUSE', 2))
HCAP = 1 << 17; SAVE_S = 12.0; SCORE_S = 8.0
OWN = ('Crash Bandicoot Fusion', 'Crash Nitro Kart', 'Madagascar ds sf2')
SELS = ['../sf/hf/select_hf.json', '../sf/meta/select_ma.json', '../sf/catchup_select.json', '../sf/ia/select_ia_ordered.json']
GSF = ["../refs/x_Bill90s_SoundFont/Bill90's SoundFont.sf2", '../refs/x_ColomboGMGS2/ColomboGMGS2.sf2']
# recordings or dumps of commercial sample-playback hardware are not used (as select_lib's 'skip:dump', which missed these)
HW = re.compile(r"(?i)edirol|\bsd-?(20|35|50|80|90)\b|boss dr|dr-?(550|660|670|770|880)\b|sonivox|roland|\bsc-?\d{2,4}|sound ?canvas|\bgs sound set|yamaha|korg|"
                r"e-?mu\b|proteus|kurzweil|ensoniq|akai|casio|kawai|alesis|creative labs|creative technology|awe ?\d+|sound ?blaster|gravis|microsoft gs|gm\.dls")
# FM-synth fonts count only through their PCM samples (fm_check: a sample that repeats cycle to cycle is a synth render)
FMRX = re.compile(r"(?i)\bopl[ -]?[234]?\b|opl[ -]?[234]|\bfm\b|fm[ -]?synth|ym2612|ym2151|ym3812|ymf262|adlib|fm-pcm|fmsynth|\bsapi\b|\bfm[ _-]")
MA = {a['id']: a for a in json.load(open(os.path.join(HERE, '../sf/meta/all_sf2.json')))}


sys.path.insert(0, os.path.join(HERE, '../sf'))
from select_lib import DUMP   # commercial synth / sample-CD / sound-card / phone ROM dumps and commercial libraries
DUMP_OK = {'emulator', 'trinity'}   # words that, in these game-rip listings, are not about a hardware set


def excluded(a):
    t = item_text(a); m = HW.search(t)
    if m: return m.group(0)
    for m in DUMP.finditer(t):
        if m.group(0).lower() not in DUMP_OK: return m.group(0)
    return None


def item_text(a):
    t = ' '.join([a.get('name') or '', a['id'], str(a.get('author') or ''), ' '.join(a.get('tags') or [])])
    if a['id'].startswith('ma:'):
        m = MA.get(int(a['id'][3:]), {}); t += ' ' + str(m.get('author') or '') + ' ' + (m.get('description') or '')[:400]
    return t


FM = json.load(open(os.path.join(HERE, 'fm_fonts.json'))) if os.path.exists(os.path.join(HERE, 'fm_fonts.json')) else {}


def fm_render(fname, smp):
    f = FM.get(urllib.parse.unquote(os.path.basename(fname)))
    return f is not None and f['samples'].get(smp, {}).get('cls') not in ('recording', 'aperiodic')


# ---------------------------------------------------------------- worker side
_S = None
def _init():
    global _S
    os.environ.setdefault('SBM_ONLY', '0')
    import allscan_core as C
    _S = C.Scorer(C.load_targets())


def _score(a):
    x, rate = a
    try:
        f0, q, on, d, s = _S.score(x.astype(np.float64) / 32768, rate)
        return f0, q, on, d, s
    except Exception as e:
        return None


# ---------------------------------------------------------------- categories
def sing(w): return w[:-1] if w.endswith('s') and not w.endswith(('ss', 'us', 'is')) else w


def build_cats(T):
    import best_match as BM
    stop = {'acoustic', 'electric', 'high', 'low', 'hi', 'mid', 'open', 'closed', 'mute', 'muted', 'long', 'short', 'pedal',
            'section', 'ensemble', 'grand', 'bright', 'synth', 'lead', 'pad', 'fx', 'drum', 'hand', 'side', 'floor', 'cymbal'}
    abbr = {'snare': 'snr|sd\\d|\\bsd\\b', 'kick': '\\bbd\\b|bd\\d|kick', 'hat': '\\bhh\\b|hh\\d|hat', 'guitar': 'gtr|guit', 'piano': 'pno|piano',
            'string': 'str\\b|strs|string', 'trumpet': 'tpt|trump', 'tom': '\\btom|tom\\d'}
    C = {}
    for t in T:
        if not t['cat'] or t['rx'] in C: continue
        progs, keys, eq = t['cat']; words = set()
        for p in eq or progs[:1]:
            n = re.sub(r'\(.*?\)|\d', '', BM.GM[p]).lower().split()
            words |= {sing(w) for w in n if w not in stop and len(sing(w)) >= 3}
        for k in keys:
            n = BM.DRUM.get(k, '').lower().replace('-', '').split()
            words |= {sing(w) for w in n if w not in stop and len(sing(w)) >= 3}
            if 'bass drum' in BM.DRUM.get(k, '').lower(): words.add('bass ?drum|kick')
            if 'cymbal' in BM.DRUM.get(k, '').lower(): words.add('cym')
        if keys and any(k in (38, 40) for k in keys): words.add('snare')
        extra = [abbr[w] for w in list(abbr) if any(w in x for x in words)]
        C[t['rx']] = (re.compile('|'.join([t['rx']] + sorted(words) + extra), re.I), (progs, keys, eq))
    return C


def gm_layout(presets):
    """True when a font's melodic presets follow GM: at least 16 bank-0 programs, half of them named like their GM program"""
    import best_match as BM
    n = ok = 0; progs = set()
    for p in presets:
        if p['bank'] != 0 or p['prog'] > 127: continue
        progs.add(p['prog']); n += 1
        g = set(w.rstrip('s') for w in re.sub(r'\(.*?\)|\d', ' ', BM.GM[p['prog']]).lower().split() if len(w) >= 3)
        nm = p['name'].lower()
        if any(w[:5] in nm for w in g if w not in ('acoustic', 'electric', 'synth')) or any(w[:5] in nm for w in g): ok += 1
    return len(progs) >= 16 and ok >= 0.5 * n


# ---------------------------------------------------------------- download and parse
def fetch(a):
    d = f'{DL}/' + hashlib.md5(str(a['id']).encode()).hexdigest()[:16]; os.makedirs(d, exist_ok=True)
    if a.get('local'): return d, [(a['local'], os.path.basename(a['local']))]
    err = None
    urls = [a['url']] + list(a.get('alt') or []); member = None
    m7 = re.search(r'^(https://archive\.org/download/.+?\.7z)/(.+)$', a['url'], re.I)
    if m7:   # archive.org streams 7z members without a length; big ones hit the size cap, so fetch the archive itself
        urls = [m7.group(1)] + urls; member = urllib.parse.unquote(m7.group(2))
    for url in urls:
        f = d + '/file.bin'
        r = subprocess.run(['curl', '-sL', '-f', '-m', '2400', '--max-filesize', str(MAXB), '-o', f, url], capture_output=True)
        if r.returncode or not os.path.exists(f): err = f'curl {r.returncode}'; continue
        with open(f, 'rb') as h: mg = h.read(12)
        paths = []
        if mg[:4] == b'RIFF' and mg[8:12] == b'sfbk': return d, [(f, urllib.parse.unquote(os.path.basename(url)))]
        if mg[:2] == b'PK':
            try:
                z = zipfile.ZipFile(f); tot = 0
                for i, m in enumerate(z.infolist()):
                    if m.is_dir() or not m.filename.lower().endswith(('.sf2', '.sf3')): continue
                    tot += m.file_size
                    if tot > 2 * MAXB: break
                    p = f'{d}/m{i}.sf2'
                    with z.open(m) as src, open(p, 'wb') as dst:
                        while True:
                            c = src.read(1 << 20)
                            if not c: break
                            dst.write(c)
                    paths.append((p, m.filename))
                z.close()
            except Exception as e: err = f'zip {e}'; continue
            os.remove(f); return d, paths
        if mg[:6] == b'7z\xbc\xaf\x27\x1c':
            x = d + '/x'; os.makedirs(x, exist_ok=True)
            if member and url != a['url']:
                subprocess.run(['7z', 'x', '-y', '-o' + x, f, member], capture_output=True)
            if not any(fs for _, _, fs in os.walk(x)):
                subprocess.run(['7z', 'x', '-y', '-o' + x, f, '-ir!*.sf2', '-ir!*.sf3', '-ir!*.SF2'], capture_output=True)
            os.remove(f)
            for root, _, fs in os.walk(x):
                for n in fs:
                    q = os.path.join(root, n)
                    if not os.path.islink(q): paths.append((q, os.path.relpath(q, x)))
            return d, paths
        err = 'not sf2/zip/7z: ' + mg[:8].hex(); os.remove(f)
    return d, err


def parse(path):
    """distinct samples of a font with what plays them; -> (gm_layout, [sample dicts])"""
    d = sf2.read(path)
    ver = d['info'].get(b'ifil', b'\2\0'); major = struct.unpack_from('<H', ver, 0)[0] if len(ver) >= 2 else 2
    raw = d['smpl'].tobytes() if major >= 3 else None
    use = {}; zg = {}
    try:
        P = sf2.presets(d)
        for p in P:
            for ins in p['insts']:
                for z in ins['zones']:
                    u = use.setdefault(z['sample'], [])
                    s = f"{p['bank']}:{p['prog']} {p['name'].strip()} / {ins['inst'].strip()} {z['kr'][0]}-{z['kr'][1]}"
                    if s not in u and len(u) < 24: u.append(s)
                    if z['sample'] not in zg: zg[z['sample']] = {k: z['gens'][k] for k in (51, 52, 54, 58) if k in z['gens']}
        gml = gm_layout(P)
    except Exception:
        gml = False
    out = []; k0 = set()
    for si, s in enumerate(d['shdr']):
        if s['name'] == 'EOS' or (s['start'], s['end']) in k0 or s['end'] - s['start'] < 64: continue
        k0.add((s['start'], s['end']))
        rate = s['rate']
        if major >= 3:
            import soundfile
            try: x, rate = soundfile.read(io.BytesIO(raw[s['start']:s['end']]), dtype='float32')
            except Exception: continue
            if x.ndim > 1: x = x[:, 0]
            x = (np.clip(x[:int(rate * SAVE_S)], -1, 1) * 32767).astype(np.int16); ls = le = 0; full = len(x)
        else:
            if not (1000 <= rate <= 200000): continue
            x = np.asarray(d['smpl'][s['start']:min(s['end'], s['start'] + int(rate * SAVE_S))]).astype(np.int16)
            ls, le, full = s['ls'] - s['start'], s['le'] - s['start'], s['end'] - s['start']
        if len(x) < 64 or not np.any(x) or not (1000 <= rate <= 200000): continue
        out.append(dict(name=s['name'].strip(), x=x, rate=int(rate), full_len=int(full), ls=int(ls), le=int(le), root=int(s['root']),
                        corr=int(s['corr']), gens=zg.get(si, {}), uses=use.get(si, [])))
    return gml, out


# ---------------------------------------------------------------- main
def main():
    os.makedirs(SV, exist_ok=True)
    import shutil; shutil.rmtree(DL, ignore_errors=True); os.makedirs(DL, exist_ok=True)
    os.environ.setdefault('SBM_ONLY', '0')
    import allscan_core as C, best_match as BM
    T = C.load_targets(); NT_ = len(T); CATS = build_cats(T)
    trx = [t['rx'] if t['cat'] else None for t in T]
    tq = {k: np.array([t['tq'][k] for t in T], float) for k in ('rate', 'bits', 'bandwidth_hz')}
    done, okids = set(), set()
    if os.path.exists(OUT + '/done.jsonl'):
        for l in open(OUT + '/done.jsonl'):
            try: r = json.loads(l); done.add(r['id']); (okids.add(r['id']) if 'error' not in r else None)
            except Exception: pass
    seen = set()
    if os.path.exists(OUT + '/seen.txt'):
        for l in open(OUT + '/seen.txt'):
            p = l.rstrip('\n').split('\t')
            if len(p) == 2 and p[0] in done: seen.add(p[1])
    st = OUT + '/state.npz'
    if os.path.exists(st):
        z = np.load(st); SC = {L: z['sc_' + L] for L in LISTS}; UID = {L: z['uid_' + L] for L in LISTS}; SH = {L: z['sh_' + L] for L in LISTS}
        nxt = int(z['next'])
    else:
        SC = {L: np.full((NT_, K), np.inf, np.float32) for L in LISTS}; UID = {L: np.full((NT_, K), -1, np.int64) for L in LISTS}
        SH = {L: np.full((NT_, K), -1, np.int16) for L in LISTS}; nxt = 0
    items = [dict(id='gs:' + os.path.basename(p), name=os.path.basename(p), local=p) for p in GSF]; ids = {a['id'] for a in items}
    for f in SELS:
        for a in json.load(open(f)):
            if a['id'] not in ids: ids.add(a['id']); items.append(a)
    todo = [a for a in items if a['id'] not in done]
    hw = [a for a in todo if not a.get('local') and excluded(a)]
    for a in hw: open(OUT + '/done.jsonl', 'a').write(json.dumps(dict(id=a['id'], name=a.get('name'), error='skipped: hardware or commercial sample set (' + excluded(a) + ')')) + '\n')
    todo = [a for a in todo if a not in hw]; print('skipped as hardware sample sets', len(hw), flush=True)
    if os.environ.get('ALLSCAN_LIMIT'): todo = todo[:int(os.environ['ALLSCAN_LIMIT'])]
    print('items', len(items), 'to do', len(todo), 'samples seen', len(seen), flush=True)
    # one download thread per host, so no host gets more than one connection at a time
    q = queue.Queue(3); groups = collections.defaultdict(list)
    NIA = int(os.environ.get('SF_IA_CONN', 1))   # archive.org: this many connections (items interleaved)
    for i, a in enumerate(todo):
        h = 'local' if a.get('local') else urllib.parse.urlparse(a['url']).netloc
        if h == 'archive.org' and NIA > 1: h += f'#{i % NIA}'
        groups[h].append(a)

    def pre(lst):
        for a in lst:
            t0 = time.time()
            try: d, p = fetch(a)
            except Exception as e_: d, p = None, f'fetch {e_!r}'[:200]
            q.put((a, d, p, time.time() - t0))
            if not a.get('local'): time.sleep(PAUSE)
        q.put(None)
    for g, lst in groups.items(): threading.Thread(target=pre, args=(lst,), daemon=True).start()
    live_threads = len(groups)
    fd = open(OUT + '/done.jsonl', 'a'); fs = open(OUT + '/seen.txt', 'a'); fc = open(OUT + '/cand.jsonl', 'a')
    ex = ProcessPoolExecutor(NW, initializer=_init); n_items = 0; t_start = time.time(); n_smp = 0

    def save_state():
        tmp = OUT + '/state.tmp.npz'
        np.savez(tmp, next=nxt, **{'sc_' + L: SC[L] for L in LISTS}, **{'uid_' + L: UID[L] for L in LISTS}, **{'sh_' + L: SH[L] for L in LISTS})
        os.replace(tmp, st)

    def gc():
        live = set()
        for L in LISTS: live |= set(UID[L][UID[L] >= 0].tolist())
        nd = 0
        for e in os.scandir(SV):
            if e.name.endswith('.npy') and int(e.name[:-4]) not in live: os.remove(e.path); nd += 1
        return len(live), nd
    while live_threads:
        e = q.get()
        if e is None: live_threads -= 1; continue
        a, d, paths, dt = e; t0 = time.time(); rec = dict(id=a['id'], name=a.get('name'), fetch_s=round(dt, 1)); pend = []
        own = any(w in (a.get('name') or '') + a['id'] for w in OWN)
        if isinstance(paths, str): rec['error'] = paths
        else:
            rec['files'] = []
            for p, fn in paths:
                try: gml, smp = parse(p)
                except Exception as ex_: rec['files'].append(dict(file=fn, error=str(ex_)[:200])); continue
                new = []
                for s in smp:
                    h = hashlib.md5(s['x'][:HCAP].tobytes()).hexdigest()
                    if h in seen: continue
                    seen.add(h); pend.append(h); s['md5'] = h; new.append(s)
                nent = 0
                if new:
                    res = list(ex.map(_score, [(s['x'][:int(s['rate'] * SCORE_S)], s['rate']) for s in new], chunksize=4))
                    keep = [(s, r) for s, r in zip(new, res) if r is not None]
                    if keep:
                        n = len(keep); D = np.stack([r[3] for _, r in keep]); Sh = np.stack([r[4] for _, r in keep])
                        fmf = bool(FMRX.search((a.get('name') or '') + ' ' + a['id'] + ' ' + fn))
                        if fmf: from fm_check import resid, klass
                        nfm = 0
                        for i, (s, r) in enumerate(keep):
                            if own or s['name'].startswith('MDGSC') or fm_render(fn, s['name']): D[i] = np.inf
                            elif fmf and klass(resid(s['x'].astype(np.float64))) not in ('recording', 'aperiodic'): D[i] = np.inf; nfm += 1
                        qb = np.array([r[1]['bits'] for _, r in keep]); qw = np.array([r[1]['bandwidth_hz'] for _, r in keep]); qr = np.array([r[1]['rate'] for _, r in keep])
                        better = (qb[:, None] >= tq['bits'][None] + 2) & ((qw[:, None] >= 1.25 * tq['bandwidth_hz'][None]) |
                                  ((qr[:, None] >= 2 * tq['rate'][None]) & ~((qw[:, None] >= 0.4 * tq['rate'][None]) & (qw[:, None] <= 0.525 * tq['rate'][None]))))
                        incat = np.zeros((n, NT_), bool)
                        for rx, (crx, cat) in CATS.items():
                            cols = np.array([j for j in range(NT_) if trx[j] == rx])
                            for i, (s, r) in enumerate(keep):
                                txt = s['name'] + ' ' + ' '.join(s['uses'])
                                if (gml and BM.in_cat(s['uses'], cat)) or crx.search(txt): incat[i, cols] = True
                        uids = np.arange(nxt, nxt + n); nxt += n
                        masks = dict(any=np.ones((n, NT_), bool), cat=incat, better=better, bettercat=better & incat)
                        entered = set()
                        for L in LISTS:
                            M = np.where(masks[L], D, np.inf).T.astype(np.float32)
                            cs = np.concatenate([SC[L], M], 1); cu = np.concatenate([UID[L], np.broadcast_to(uids[None], (NT_, n))], 1)
                            ch = np.concatenate([SH[L], Sh.T.astype(np.int16)], 1)
                            o = np.argsort(cs, axis=1, kind='stable')[:, :K]
                            SC[L] = np.take_along_axis(cs, o, 1); UID[L] = np.take_along_axis(cu, o, 1); SH[L] = np.take_along_axis(ch, o, 1)
                            e_ = UID[L][(UID[L] >= uids[0]) & np.isfinite(SC[L])]; entered |= set(e_.tolist())
                        for i, (s, r) in enumerate(keep):
                            u = int(uids[i])
                            if u not in entered: continue
                            np.save(f'{SV}/{u}.npy', s['x'])
                            fc.write(json.dumps(dict(uid=u, item=a['id'], file=fn, sample=s['name'], rate=s['rate'], full_len=s['full_len'], ls=s['ls'], le=s['le'],
                                                     root=s['root'], corr=s['corr'], gens=s['gens'], uses=s['uses'][:8], gm_layout=gml, f0=r[0], on=r[2],
                                                     quality=dict(r[1], length_s=round(s['full_len'] / s['rate'], 3)), md5=s['md5'])) + '\n')
                            nent += 1
                        fc.flush()
                    n_smp += len(new)
                rec['files'].append(dict(file=fn, samples=len(smp), new=len(new), entered=nent, gm_layout=gml, **({'fm_renders_left_out': nfm} if new and keep and fmf else {})))
        rec['scan_s'] = round(time.time() - t0, 1)
        if d and not a.get('local'): subprocess.run(['rm', '-rf', '--', d])
        save_state()
        fd.write(json.dumps(rec) + '\n'); fd.flush()
        fs.write(''.join(f"{a['id']}\t{h}\n" for h in pend)); fs.flush()
        n_items += 1
        if n_items % 25 == 0:
            nl, nd = gc(); print(f'GC live {nl} removed {nd}', flush=True)
        el = time.time() - t_start
        print(f"{n_items}/{len(todo)} {el / 60:.0f}min {n_smp} new samples | " + json.dumps(rec)[:240], flush=True)
    nl, nd = gc(); print(f'GC live {nl} removed {nd}', flush=True)
    print('ALLSCAN_DONE', flush=True)


if __name__ == '__main__':
    main()
