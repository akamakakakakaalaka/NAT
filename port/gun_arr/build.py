"""Arrange an MP2000-mixer game's GSF set for the 2002 GUN driver.
usage: build.py <src set dir> <host code ARVJ|AKYJ> <host set dir> <out dir> <game title> [only song indexes]"""
import sys, os, json, pickle, struct, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools')); sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools', 'trace'))
import gun, capture, arrange, settags
from psf import load
FPS = 59.7275


def secs(s):
    p = [float(x) for x in s.split(':')]; return sum(v * 60 ** i for i, v in enumerate(reversed(p)))


def playlist(d):
    pl = os.path.join(d, '!playlist.m3u')
    if os.path.exists(pl):
        return [l.strip() for l in open(pl, encoding='utf-8', errors='replace') if l.strip().endswith('.minigsf')]
    return sorted(f for f in os.listdir(d) if f.endswith('.minigsf'))


def transcribe_set(src, work):
    os.makedirs(work, exist_ok=True)
    cache = os.path.join(work, 'transcripts.pkl')
    if os.path.exists(cache):
        T = pickle.load(open(cache, 'rb'))
        if all(t.get('retried') and t.get('psg_checked') for t in T): return T
        lib = [f for f in os.listdir(src) if f.endswith('.gsflib')][0]
        rom = load(os.path.join(src, lib))[2]
        for t in T:                      # earlier caches: retry long songs without a loop
            t['retried'] = True
            L = secs(t['tags'].get('length', '3:00'))
            if t['loop'] is None and L > 20:
                frames = int(L * 2.5 * FPS)
                si, pcm, cgb = capture.capture(os.path.join(src, t['file']), frames, os.path.join(work, '_probe.bin'))
                t['notes'] = capture.transcribe(si, pcm, cgb, rom); t['frames'] = frames
                t['loop'] = capture.find_loop(t['notes'], frames); print('retry', t['file'], t['loop'], flush=True)
        for t in T:                      # earlier caches: add PSG a sequencer drives itself
            if t.get('psg_checked'): continue
            t['psg_checked'] = True
            if not any(n['kind'] != 'pcm' for n in t['notes']):
                ps = capture.kceo_psg(os.path.join(src, t['file']), t['frames'], os.path.join(work, '_probe.bin'))
                t['notes'] = sorted(t['notes'] + ps, key=lambda n: (n['f0'], str(n['ch'])))
                print('psg', t['file'], len(ps), flush=True)
        pickle.dump(T, open(cache, 'wb'))
        return T
    lib = [f for f in os.listdir(src) if f.endswith('.gsflib')][0]
    rom = load(os.path.join(src, lib))[2]
    out = []
    for mg in playlist(src):
        tg = settags.read(os.path.join(src, mg))[1]
        L = secs(tg.get('length', '3:00'))
        frames = int((L + 6) * FPS)
        si, pcm, cgb = capture.capture(os.path.join(src, mg), frames, os.path.join(work, '_probe.bin'))
        notes = capture.transcribe(si, pcm, cgb, rom)
        if not cgb or not any(n['kind'] != 'pcm' for n in notes):   # a sequencer that drives the PSG itself
            notes = sorted(notes + capture.kceo_psg(os.path.join(src, mg), frames, os.path.join(work, '_probe.bin')), key=lambda n: (n['f0'], str(n['ch'])))
        loop = capture.find_loop(notes, frames) if notes else None
        if loop is None and L > 20:      # a long loop: capture long enough to hold two of them
            frames = int(L * 2.5 * FPS)
            si, pcm, cgb = capture.capture(os.path.join(src, mg), frames, os.path.join(work, '_probe.bin'))
            notes = capture.transcribe(si, pcm, cgb, rom)
            if not any(n['kind'] != 'pcm' for n in notes):
                notes = sorted(notes + capture.kceo_psg(os.path.join(src, mg), frames, os.path.join(work, '_probe.bin')), key=lambda n: (n['f0'], str(n['ch'])))
            loop = capture.find_loop(notes, frames)
        out.append(dict(file=mg, tags=tg, frames=frames, notes=notes, loop=loop, retried=True, psg_checked=True))
        print(mg, len(notes), loop, flush=True)
    pickle.dump(out, open(cache, 'wb'))
    return out


def main():
    src, code, hostdir, outdir, game = sys.argv[1:6]
    only = [int(x) for x in sys.argv[6:]] or None
    work = os.path.join(outdir, 'work'); os.makedirs(work, exist_ok=True)
    T = transcribe_set(src, work)
    lib = [f for f in os.listdir(src) if f.endswith('.gsflib')][0]
    srom = load(os.path.join(src, lib))[2]
    H = gun.HOSTS[code]
    hrom = gun.load_psf(os.path.join(hostdir, H['lib']))[1]
    hinst = json.load(open(os.path.join(HERE, 'data', f'{code}_inst.json')))
    A = arrange.Arranger(hrom, hinst, srom)
    shp = os.path.join(work, 'sample_shift.json')        # tune.py: per-sample pitch-class corrections
    shift = {int(k, 16): v for k, v in json.load(open(shp)).items()} if os.path.exists(shp) else {}
    for s in T:
        for n in s['notes']:
            if n['kind'] == 'pcm' and n['midi'] is not None and not n.get('shifted'):
                n['midi_raw'] = n['midi']; n['shifted'] = True
            if n.get('shifted'):
                n['midi'] = n['midi_raw'] + shift.get(n['wave'], 0)
    songs, meta = [], []
    for i, s in enumerate(T):
        if only and i not in only: continue
        N = s['notes']
        if not N: continue
        t0 = max(0, min(n['f0'] for n in N) - 2)
        loop = s['loop']
        if loop and loop[2] <= 0.08:
            S, L = loop[0], loop[1]; end = S + L; jingle = False
        else:
            S = None; L = 0; end = max(n['f1'] for n in N) + 2; jingle = True
        tracks, endr, tails, inf = A.arrange(N, t0, (S, L) if S is not None else None, end, jingle)
        songs.append((tracks, endr, tails))
        title = s['tags'].get('title') or os.path.splitext(s['file'])[0]
        intro = ((S - t0) if S is not None else endr) / FPS
        length = intro + (2 * L / FPS if S is not None else 0) + 0.1
        meta.append(dict(file=s['file'], title=title, t0=t0, loop=s['loop'], intro_s=round(intro, 3), loop_s=round(L / FPS, 3),
                         length=length, fade=10 if S is not None else 0, stats=inf['stats'],
                         mapping={(hex(k) if isinstance(k, int) else k): v for k, v in inf['mapping'].items()},
                         sources={(hex(k) if isinstance(k, int) else k): {kk: vv for kk, vv in v.items() if kk != 'feat'} for k, v in inf['info'].items()}))
    gdir = os.path.join(outdir, 'gsf')
    def tags(j):
        m = meta[j]
        return {'title': m['title'], 'game': f'{game} (GUN arrangement)', 'artist': 'arranged for the Konami KCEJ GUN driver',
                'comment': f"played by the GUN driver of {H['name']} with its own instruments",
                'length': f"{int(m['length'] // 60)}:{m['length'] % 60:06.3f}", 'fade': str(m['fade'])}
    names = gun.build_set(code, hostdir, gdir, songs, 'gun_arr', tags)
    with open(os.path.join(gdir, '!playlist.m3u'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(names) + '\n')
    for m, n in zip(meta, names): m['minigsf'] = n
    json.dump(meta, open(os.path.join(outdir, 'arrangement.json'), 'w'), indent=1, default=str)
    for m in meta: print(m['title'], m['stats'], {k: v['inst'] for k, v in m['mapping'].items()})


if __name__ == '__main__':
    main()
