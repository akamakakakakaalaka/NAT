"""sounds.py <work dir>: every sound of the KCE Osaka MP2000-variant games and how their songs use it -> <work>/sounds.pkl
Work dir: trans/ (transcribe_all.py, repsg.py, adsr_pass.py, pitchfix.py), cat/ (catalogue.py, octave.py). A recording that several games share is one sound; so is a pulse duty with its envelope, a wave pattern, a noise setting.
For each: the recording, keys, note lengths, part in the harmony, place in the bar, what else plays, the course of its loudness and pitch within a note (median over its notes), its vibrato, its tail after key-off."""
import sys, os, json, math, glob, pickle, hashlib, collections
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.dirname(H)]
import instruments
from analyze import tempo
from catalogue import psg_key
from usage import psg_effective, fit_envelope
OFF = json.load(open(H + '/roots.json'))      # semitones from the catalogue's root to the true one, for recordings whose strongest overtone was taken for the pitch or that the songs tune by ear
FPS = 59.7275; SKIP = {'International Superstar Soccer'}


def wobble(tr):
    """vibrato of one note from its pitch trace (semitones per frame): (rate Hz, depth in cents, delay s) or None"""
    x = np.asarray(tr, float); n = len(x)
    if n < 24: return None
    b = x[6:]; t = np.arange(len(b)); b = b - np.polyval(np.polyfit(t, b, 1), t); S = np.abs(np.fft.rfft(b * np.hanning(len(b)), 1024)); f = np.fft.rfftfreq(1024, 1 / FPS); m = (f > 2.2) & (f < 12)
    if not m.any(): return None
    k = int(np.argmax(S * m)); amp = 100 * math.sqrt(2) * float(b.std())
    if amp < 3 or amp > 150 or S[k] < .5 * S[1:].max(): return None
    d = np.where(np.abs(x - np.median(x[:4])) * 100 > .4 * amp)[0]; return float(f[k]), amp, float(d[0] / FPS) if len(d) else 0.


def trimmed(d, loop):
    """(recording, loop, was it cut?): the rips blank out the bytes no song reads, so a recording can end in silence, with its loop inside it. The silence goes, and so does a loop that touches it"""
    q = np.nonzero(d)[0]; e = int(q[-1]) + 1 if len(q) else len(d)
    if len(d) - e < 64: return d, loop, False
    return d[:e], None, True


def med_trace(T, least=3):
    """frame by frame median of traces of different lengths, as long as enough of them last"""
    if not T: return []
    n = sorted(map(len, T)); L = n[max(0, len(n) - max(least, len(n) // 10))] if len(n) >= least else n[-1]; return [float(np.median([t[i] for t in T if len(t) > i])) for i in range(L)]


def usage(tdir, cat, hash_of):
    U = collections.defaultdict(lambda: dict(n=0, songs=set(), keys=collections.Counter(), dur=[], gate=[], role=collections.Counter(), grid=np.zeros(16), also=collections.Counter(), vt=[], ft=[], vib=[], tail=[], per=collections.Counter()))
    for pk in sorted(glob.glob(os.path.join(tdir, '*.pkl'))):
        G = pickle.load(open(pk, 'rb')); g = G['game']
        if g in SKIP: continue
        for si, s in enumerate(G['songs']):
            N = [n for n in s['notes'] if n['f1'] > n['f0']]
            if not N: continue
            bp = tempo(sorted({n['f0'] for n in N})); t0 = min(n['f0'] for n in N); live = []; seen = set()
            def key(n):
                if n['kind'] == 'pcm': return hash_of.get('%s:%08x' % (g, n['wave']))
                return 'wave%d' % n.get('timbre', 0) if n['kind'] == 'wave' else ('noise' if n['kind'] == 'noise' else 'pulse') + psg_key(n)
            pitched = lambda n: n.get('midi') is not None and n['kind'] != 'noise' and (n['kind'] != 'pcm' or (cat['pcm'].get('%s:%08x' % (g, n['wave'])) or {}).get('pitched'))
            by_ch = collections.defaultdict(list)
            for n in N: by_ch[n['ch']].append(n)
            nxt = {id(a): b['f0'] - a['f0'] for v in by_ch.values() for a, b in zip(v, v[1:])}
            for n in N:
                k = key(n)
                if k is None: continue
                u = U[k]; d = n['f1'] - n['f0']; u['n'] += 1; u['songs'].add((g, si)); u['per'][g] += 1; seen.add(k); live = [m for m in live if m['f1'] > n['f0'] + 1]; u['dur'].append(d); u['gate'].append(min(d, nxt.get(id(n), d)))
                if n.get('midi') is not None: u['keys'][round(n['midi'] * 4) / 4] += 1
                if bp: u['grid'][int(round((n['f0'] - t0) / bp * 4)) % 16] += 1
                if pitched(n):
                    o = [m['midi'] for m in live if pitched(m)]; u['role']['n'] += 1; u['role']['poly'] += any(key(m) == k for m in live if m['ch'] != n['ch']); u['role']['bass'] += all(n['midi'] <= x for x in o) and n['midi'] < 60; u['role']['top'] += all(n['midi'] >= x for x in o)
                live.append(n)
                if len(u['vt']) < 500:
                    if n['kind'] == 'pcm' and n.get('vtrace'): u['vt'].append(n['vtrace']); u['tail'].append(max(0, len(n['vtrace']) - d))
                    elif n['kind'] != 'pcm': u['vt'].append(psg_effective(n))
                f = [12 * math.log2(x / n['freq']) if x > 0 else 0. for x in n['freqs'][:d]] if n['kind'] == 'pcm' and n.get('freq') else [(p - n['pitch'][0]) / 256 for p in n['pitch'][:d]] if n.get('pitch') else []
                if f and len(u['ft']) < 500: u['ft'].append(f)
                if len(f) >= 30 and len(u['vib']) < 400: u['vib'].append(wobble(f))
            for k in seen: U[k]['also'].update(x for x in seen if x != k)
    return U


def main(W):
    cat = json.load(open(W + '/cat/catalogue.json')); hash_of = {}; first = collections.defaultdict(list)
    for k, e in cat['pcm'].items():
        if e['game'] in SKIP: continue
        d = np.load(W + '/cat/pcm/' + e['file'])
        if len(d) < 32: continue
        h = hashlib.md5(d.tobytes()).hexdigest()[:10]; hash_of[k] = h; first[h].append(k)
    U = usage(W + '/trans', cat, hash_of); out = []
    for h, ks in first.items():
        ks.sort(key=lambda k: -cat['pcm'][k]['notes']); k = ks[0]; e = cat['pcm'][k]; pcm = np.load(W + '/cat/pcm/' + e['file']); u = U.get(h)
        if not u: continue
        pcm, loop, cut = trimmed(pcm, (e['loop_start'], len(pcm)) if e['looped'] and e['loop_start'] < len(pcm) - 4 else None)
        if len(pcm) < 32: continue
        mc = e.get('midi_med_cat', e['midi_med']); out.append(dict(kind='pcm', key=h, pcm=pcm.astype(np.float32) / 128, rate=float(e['rate']), root=float(e['root']) if e['pitched'] else 60. - (mc - 60 - e['tuning_offset']), pitched=bool(e['pitched']), loop=loop, cut=cut,
                                                                    ids={cat['pcm'][q]['game']: q.split(':')[1] for q in ks}, note_shift=e.get('note_shift', 0), tuning=e['tuning_offset'], u=u))
    for kind in ('pulse', 'wave', 'noise'):
        by = collections.defaultdict(list)
        for k, e in cat[kind].items():
            if e['game'] not in SKIP: by[k.split(':')[1]].append(e)
        for q, v in by.items():
            u = U.get(kind + q)
            if not u: continue
            e = max(v, key=lambda e: e['notes']); _, s = instruments.psg_instrument(kind, q, e, kind + q); out.append(dict(kind=kind, key=kind + q, pcm=s.pcm.astype(np.float32) / 32768, rate=float(s.rate), root=float(s.root), pitched=kind != 'noise', loop=tuple(s.loop), cut=False, ids={x['game']: q for x in v}, note_shift=0, tuning=0, u=u))
    for i, s in enumerate(out):
        u = s['u']
        if s['key'] in OFF: o = OFF[s['key']]; s['root'] += o; s['pitched'] = True; u['keys'] = collections.Counter({round(k + o, 3): v for k, v in u['keys'].items()})
        ds = [len(t) if s['kind'] != 'pcm' else d for t, d in zip(u['vt'], u['dur'])]; s['id'] = i; s['env'] = fit_envelope(u['vt'], ds, [t[d:d + 12] for t, d in zip(u['vt'], ds)]) if u['vt'] else {}
        top = [np.array(t, float) / max(1e-9, max(t[:4] or t)) for t in u['vt'] if t and max(t[:4] or t) > 0]; s['vol'] = med_trace(top); s['bend'] = med_trace(u['ft']); w = [x for x in u['vib'] if x]; s['vib'] = [round(float(x), 3) for x in np.median(np.array(w), 0)] if len(w) >= max(3, .4 * len(u['vib'])) else None
        s['tail'] = float(np.median(u['tail'])) if u['tail'] else 0.; s['sec'] = len(s['pcm']) / s['rate']
        for k in ('vt', 'ft', 'vib', 'tail'): del u[k]
        u['songs'] = len(u['songs']); u['also'] = u['also'].most_common(40)
    pickle.dump(out, open(W + '/sounds.pkl', 'wb')); print(len(out), 'sounds', collections.Counter(s['kind'] for s in out), '; over 3 s:', [(s['id'], round(s['sec'], 1), bool(s['loop'])) for s in out if s['sec'] > 3 and s['kind'] == 'pcm'], '; with vibrato', sum(1 for s in out if s['vib']))


if __name__ == '__main__': main(sys.argv[1])
