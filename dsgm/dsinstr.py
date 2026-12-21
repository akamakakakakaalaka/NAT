"""Every instrument a game's music plays, pitch-normalised and described with the reference timbre features.

For each set (fetch_sets.py output) the music sequences are run through the sequencer for their whole length (up to
3 minutes) to find which (SDAT, bank, program) they play, with which keys, how often and in how many tracks. Each of
those SBNK instruments is turned into an SF2 instrument (dsbank.py: true root keys, DS envelope), all of them are
written into one analysis SoundFont, and timbre.analyse renders it exactly like the reference soundfonts (melodic:
C2 / C4 / C6; drum sets: every used key, moved onto keys 27-87 with the same sound).
Output <out>/<set>.json: the instruments with usage, sample quality, pitch analysis and features. No audio is kept.
An output written with older features (feat_v < timbre.FEAT_V) is refreshed in place: its melodic instruments are
rebuilt and rendered again, usage and drum features are kept.
usage: dsinstr.py <sets dir> <out dir> [workers]
"""
import sys, os, json, glob, tempfile, shutil, collections, signal
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'port', 'kceo_sf'))


class _TO(Exception): pass
def _alarm(*a): raise _TO()


def usage_of(d, meta, sdats):
    import sdatplay as sp
    use = {}; done = set()
    signal.signal(signal.SIGALRM, _alarm)
    for tr in meta['tracks']:
        fn, seq = tr['sdat_file'], tr.get('seq')
        if (fn, seq) in done or seq is None: continue
        done.add((fn, seq))
        sd = sdats[fn]
        if seq >= len(sd.sequences) or sd.sequences[seq][1] is None or getattr(sd.sequences[seq][1], 'bad', False): continue
        secs = min(180.0, max(20.0, (tr.get('length') or 120.0)))
        try:
            signal.alarm(60); notes, info = sp.sequence(sd, seq, secs); signal.alarm(0)
        except _TO: continue
        except Exception: signal.alarm(0); continue
        bid = info['bank']
        for n in notes:
            k = (fn, bid, n['prg'] % 128)
            u = use.setdefault(k, dict(n=0, tracks=set(), keys=collections.Counter(), vel=0, dur=0.0))
            u['n'] += 1; u['tracks'].add(tr['title']); u['keys'][n['key']] += 1; u['vel'] += n['vel']; u['dur'] += n['dur']
    return use


def quality(bank, ds):
    """sample format / rate / length / loop of the zones' PCM sources (PSG: synthetic)"""
    fm = collections.Counter(); rates = []; length = 0; loops = 0; psg = 0
    for z in ds.zones:
        s = z['src']
        if s[0] != 'pcm': psg += 1; continue
        try: w = bank.swars[s[1]].waves[s[2]]
        except Exception: continue
        fm[{0: 'pcm8', 1: 'pcm16', 2: 'adpcm'}.get(int(w.waveType), '?')] += 1; rates.append(int(w.sampleRate))
        length = max(length, len(w.data)); loops += bool(w.isLooped)
    return dict(formats=dict(fm), rate=max(rates) if rates else None, bytes=length, looped=loops, psg=psg,
                zones=len(ds.zones), waves=len({z['src'] for z in ds.zones}))


def refeature(d, out, old):
    """melodic features again with the current renderer; everything else stays"""
    import sdatplay as sp, dsbank, sf2, timbre
    sdats = {}; caches = {}; presets = []; slots = []; recs = []
    for r in old['instruments']:
        if 'slot' not in r: continue
        fn = r['sdat']
        if fn not in sdats: sdats[fn] = sp.load_sdat(open(os.path.join(d, fn), 'rb').read())
        key = (fn, r['bank'])
        if key not in caches:
            try: b = sp.Bank(sdats[fn], r['bank']); caches[key] = (b, dsbank.SampleCache(b))
            except Exception: caches[key] = None
        if caches[key] is None: continue
        bank, cache = caches[key]
        ds = dsbank.read_instrument(bank.sbnk, r['prg'])
        if ds is None: continue
        ins, info = dsbank.sf2_instrument(ds, cache, f'i{r["id"]}')
        if ins is None: continue
        b, p = r['slot']; presets.append(sf2.Preset(f'i{r["id"]}', b, p, [(ins, 0, 127, {})])); slots.append((b, p)); recs.append(r)
    if presets:
        work = tempfile.mkdtemp(prefix='di', dir=os.environ.get('DI_TMP'))
        try:
            sfp = os.path.join(work, 'a.sf2'); sf2.write(sfp, presets, 'analysis')
            feats = timbre.analyse(sfp, slots, [], work)
        finally:
            shutil.rmtree(work, ignore_errors=True)
        for r in recs:
            b, p = r['slot']; r['features'] = {str(n): feats.get(f'mel:{b}:{p}:{n}') for n in (36, 60, 84)}
    old['feat_v'] = timbre.FEAT_V
    json.dump(old, open(out, 'w'))
    return f'refeatured {len(recs)} melodic instruments'


def one_set(d, outdir):
    import sdatplay as sp, dsbank, sf2, timbre
    out = os.path.join(outdir, os.path.basename(d) + '.json')
    if os.path.exists(out):
        old = json.load(open(out))
        if old.get('feat_v', 1) >= timbre.FEAT_V: return 'have'
        return refeature(d, out, old)
    meta = json.load(open(os.path.join(d, 'tracks.json')))
    sdats = {}
    for fn in {t['sdat_file'] for t in meta['tracks']}:
        sdats[fn] = sp.load_sdat(open(os.path.join(d, fn), 'rb').read())
    use = usage_of(d, meta, sdats)
    insts = []; presets = []; mel_slots = []; kits = []
    caches = {}
    for (fn, bid, prg), u in sorted(use.items(), key=lambda x: (x[0][0], x[0][1], x[0][2])):
        key = (fn, bid)
        if key not in caches:
            try: b = sp.Bank(sdats[fn], bid); caches[key] = (b, dsbank.SampleCache(b))
            except Exception: caches[key] = None
        if caches[key] is None: continue
        bank, cache = caches[key]
        ds = dsbank.read_instrument(bank.sbnk, prg)
        if ds is None: continue
        rec = dict(id=len(insts), sdat=fn, bank=bid, prg=prg, kind=ds.kind, notes=u['n'], tracks=sorted(u['tracks'])[:12],
                   n_tracks=len(u['tracks']), key_lo=min(u['keys']), key_hi=max(u['keys']),
                   key_mean=round(sum(k * c for k, c in u['keys'].items()) / u['n'], 1), vel=round(u['vel'] / u['n'], 1),
                   quality=quality(bank, ds))
        if ds.kind == 'drum':
            used = sorted(k for k in u['keys'] if any(z['key'] == k for z in ds.zones))
            if not used: continue
            for c in range(0, len(used), 61):                         # one analysis kit per 61 used keys
                part = used[c:c + 61]
                dmap = {k: 27 + i for i, k in enumerate(part)}
                ins, info = dsbank.sf2_instrument(ds, cache, f'k{len(insts)}_{c}', drum_map=dmap)
                if ins is None: continue
                kp = len(kits)
                if kp >= 128: break
                presets.append(sf2.Preset(f'kit{kp}', 128, kp, [(ins, 0, 127, {})]))
                kits.append(kp); rec.setdefault('kits', []).append(dict(kit=kp, map=dmap))
            rec['zones'] = [dict(key=z['key'], src=list(z['src']), ds_root=z['ds_root']) for z in ds.zones if z['key'] in used]
        else:
            ins, info = dsbank.sf2_instrument(ds, cache, f'i{len(insts)}')
            if ins is None: continue
            slot = (len(mel_slots) // 128, len(mel_slots) % 128)
            presets.append(sf2.Preset(f'i{len(insts)}', slot[0], slot[1], [(ins, 0, 127, {})]))
            mel_slots.append(slot); rec['slot'] = list(slot); rec['zones'] = info
        insts.append(rec)
    if not presets:
        json.dump(dict(path=meta['path'], title=meta['title'], instruments=[], feat_v=timbre.FEAT_V), open(out, 'w')); return '0 instruments'
    work = tempfile.mkdtemp(prefix='di', dir=os.environ.get('DI_TMP'))
    try:
        sfp = os.path.join(work, 'a.sf2'); sf2.write(sfp, presets, 'analysis')
        feats = timbre.analyse(sfp, mel_slots, kits, work)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    for r in insts:
        if 'slot' in r:
            b, p = r['slot']
            r['features'] = {str(n): feats.get(f'mel:{b}:{p}:{n}') for n in (36, 60, 84)}
        else:
            fd = {}
            for k in r.get('kits', []):
                for dk, g in k['map'].items():
                    f = feats.get(f'drum:128:{k["kit"]}:{g}')
                    if f: fd[str(dk)] = f
            r['features'] = fd
    json.dump(dict(path=meta['path'], title=meta['title'], instruments=insts, feat_v=timbre.FEAT_V), open(out, 'w'))
    return f'{len(insts)} instruments ({sum(r["kind"] == "drum" for r in insts)} drum sets)'


def main(setsdir, outdir, workers=2):
    import concurrent.futures as cf
    os.makedirs(outdir, exist_ok=True)
    ds = sorted(x for x in glob.glob(os.path.join(setsdir, '*')) if os.path.exists(os.path.join(x, 'tracks.json')))
    if os.environ.get('REVERSE'): ds = ds[::-1]
    if len(sys.argv) > 4: ds = [x for x in ds if os.path.basename(x) in set(json.load(open(sys.argv[4])))]
    with cf.ProcessPoolExecutor(workers) as ex:
        futs = {ex.submit(one_set, d, outdir): d for d in ds}
        for i, f in enumerate(cf.as_completed(futs)):
            try: r = f.result()
            except Exception as e: r = 'CRASH ' + type(e).__name__ + ' ' + str(e)[:100]
            print(i + 1, '/', len(ds), os.path.basename(futs[f])[:60], '->', r, flush=True)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 2)
