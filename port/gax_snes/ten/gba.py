"""GAX songs out of GSF sets, note by note, and every instrument measured as it sounds -> gba/<game>.pkl

usage: gba.py <work dir> [i/n] [part of a game name]        with <work>/user/*/<Game (year) [developer] [publisher]>/ those sets are read instead
Reads <work>/gsf/<set>/ and <work>/proto/. A record: dict(game, songs=[...], inst={(iset, ins): ...})
song: title, file, rows, end, loop, rows, notes [dict(ch, t, off, z, ins, k, vol, vols, bend)]  (ticks of 1/59.7275 s; k = GAX note)
inst: what the instrument does by itself: steps of its macro, sample data, sound at its usual key, measured level curves
"""
import os; os.environ['OPENBLAS_NUM_THREADS'] = '1'
import sys, glob, json, pickle, re, collections, traceback, hashlib
import numpy as np
R0 = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path[:0] = [R0 + '/gax/gm', R0 + '/gax']
import gaxsong as G, tracks as T, usage as U, gax2xm as X, gaxsim as M, render as RD
FPS = M.FPS
SKIP = ('Kim Possible', 'Spy Kids', "Tony Hawk's Underground 2")          # another engine; one broken song; streamed


def title(f, tags):
    t = (tags.get('title') or '').strip(); n = re.sub(r'\.(mini)?gsf$', '', os.path.basename(f)); return t or n


def level(y, sr, spt):
    """level of a sound per tick: rms of windows of two ticks"""
    n = int(len(y) / spt); c = np.concatenate([[0], np.cumsum(y.astype(np.float64) ** 2)]); o = []
    for i in range(n):
        a, b = int(max(0, (i - .5) * spt)), int(min(len(y), (i + 1.5) * spt)); o.append(np.sqrt((c[b] - c[a]) / max(1, b - a)))
    return np.array(o, np.float32)


def steps(ins, note, T):
    """what the macro does on each tick: slot, pitch (semitones, absolute reading pitch / 32), volume, new start, sounding, fixed"""
    q = X.simulate(ins, int(round(note * 32)), T); return [(a[0], a[1] / 32, a[2], bool(a[3]) or t == 0, bool(a[5]), a[4] == 1) for t, a in enumerate(q)]


def measure(u):
    """sound of an instrument at its middle key, held long, and let go at its usual time"""
    ins = u['ins']; med = u['med']; g = int(np.clip(np.percentile(u['gate'], 75), 4, 300)); sr = 22050; spt = sr / FPS
    L = int(min(420, max(90, g + 60))); y = RD.play(ins, med, L, None, sr); held = level(y, sr, spt)
    z = RD.play(ins, med, g + 90, g, sr); rel = level(z, sr, spt)
    return dict(clip=y[:int(1.6 * sr)].astype(np.float32), whole=y[:int(4 * sr)].astype(np.float32), held=held, rel=rel, gate=g)


def load(d):
    r = G.load_set(d, probe=True, deep=not os.path.isdir(os.path.dirname(d.rstrip("/")) + "/../../user"))
    if not r: return None
    out = []; seen = set(); N = []; S = []; dup = []
    for s in r['songs']:
        if s.get('dup'): dup.append((title(s['file'], s['tags']), os.path.basename(s['file']), s['file'], os.path.basename(s['dup']))); continue
        if not G.usable(s): continue
        q = T.voices(s)
        for L in q['chans']:
            for v in L:
                try: v['aud'] = T.audible(s['inst'].get(v['ins']), v)
                except Exception: v['aud'] = v['end']
        S.append(s); N.append(q)
    P = U.roles(S, N, U.profile(S, N)); inst = {}
    for k, u in P.items():
        if u.get('main') is None: continue
        ins = u['ins']; sl = ins['slots'][u['main'][0]]
        try: m = measure(u)
        except Exception as e: print('   no sound', k, repr(e)[:80]); continue
        T0 = int(np.clip(np.percentile(u['gate'], 90) + 4, 24, 400)); h = hashlib.sha1(repr([(x['pitch'], x['start'], x['ls'], x['le'], x['bidir'], x['b2'], x['i10'], x['u14'], x['u16'], hashlib.sha1(x['data'].tobytes()).hexdigest() if x['data'] is not None else None) for x in ins['slots']]).encode() + repr((ins['rows'], ins['speed'])).encode()).hexdigest()[:12]
        inst[k] = dict(m, n=u['n'], songs=len(u['songs']), keys=dict(u['keys']), med=u['med'], fixed=u['fixed'], midi=u.get('midi'), off=u.get('off'), clear=u['pitch']['clear'] if u.get('pitch') else 0, hz=u.get('hz'), fs=u['fs'], role=dict(u['role']),
                       dur=float(np.median(u['dur'])), gates=np.percentile(u['gate'], [10, 50, 90]).tolist(), offs=u['offs'] / max(1, u['n']), bends=u['bends'] / max(1, u['n']), steps=steps(ins, u['med'], T0), speed=ins['speed'], h=h,
                       data=sl['data'], slot={x: sl[x] for x in ('ls', 'le', 'bidir', 'start', 'pitch')}, slots=[len(x['data']) if x['data'] is not None else 0 for x in ins['slots']], env=ins['env'], ins=ins)
    for s, q in zip(S, N):
        notes = [dict(ch=v['ch'], t=v['t0'], off=v['off'], z=v['end'], aud=v['aud'], ins=(s['iset'], v['ins']), k=v['note'], vol=v['vol'], vols=v['vols'], bend=v['bend'], cut=v['cut']) for L in q['chans'] for v in L if (s['iset'], v['ins']) in inst]
        out.append(dict(title=title(s['file'], s['tags']) if s.get('file') else 'song %x' % s['addr'], name=s['name'], file=os.path.basename(s.get('file') or ''), path=s.get('file'), rows=q['rows'], end=q['end'], loop=q['loop'], nch=s['nch'], notes=notes, echo=s.get('echo'), ver=s['ver'], length=s['tags'].get('length') if s.get('tags') else None))
    return dict(songs=out, inst=inst, lost=[os.path.basename(f) for f in r['lost']], extra=len(r['extra']), dup=dup, files=r['minis'])


def short(d):
    """name of a game: its folder without year and companies"""
    return re.sub(r'\s+', ' ', re.sub(r'\s*(\((19|20)\d\d\).*|\[.*)$', '', os.path.basename(d.rstrip('/')))).strip()


def mine(W):
    """the sets handed over as folders: main set, and sub-folders (prototypes, other regions) as sets of their own"""
    L = []
    for d in sorted(glob.glob(W + '/user/*/*/')):
        L.append((short(d), d)); L += [('%s (%s)' % (short(d), os.path.basename(q.rstrip('/'))), q) for q in sorted(glob.glob(glob.escape(d) + '*/'))]
    return L


def sets(W):
    if os.path.isdir(W + '/user'): return mine(W)
    have = json.load(open(W + '/../idx/gsf_have.json')); L = []
    for g, v in have.items():
        d = W + '/gsf/' + v[1][:-3]
        if any(x in g for x in SKIP) or 'Cat in the Hat' in g or not os.path.isdir(d): continue
        if glob.glob(glob.escape(d) + '/**/*.*gsf', recursive=True): L.append((g, d))
    for d in sorted(glob.glob(W + '/proto/WayForward - Native Prototype GSFs/*/')): L.append((d.rstrip('/').split('/')[-1] + ' (Prototype)', d))
    return L


def main():
    W = sys.argv[1]; i, n = map(int, (sys.argv[2] if len(sys.argv) > 2 else '0/1').split('/')); os.makedirs(W + '/gba', exist_ok=True); G.PLAYER = W + '/gsf2wav'
    for g, d in sets(W)[i::n]:
        if len(sys.argv) > 3 and sys.argv[3] not in g: continue
        o = W + '/gba/%s.pkl' % g
        if os.path.exists(o) and len(sys.argv) < 4: continue
        try: r = load(d)
        except Exception: print('FAILED', g); traceback.print_exc(); continue
        r['game'] = g; pickle.dump(r, open(o + '.t', 'wb'), 4); os.replace(o + '.t', o)
        print('%-60s %3d songs %6d notes %3d instruments, %3d files, %d the same as another, lost %s' % (g, len(r['songs']), sum(len(s['notes']) for s in r['songs']), len(r['inst']), r.get('files', 0), len(r.get('dup', [])), r['lost'][:4]), flush=True)


if __name__ == '__main__': main()
