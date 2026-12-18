"""v2 search for the groups without a checked product: every sample of the two local GS fonts (Bill90's SoundFont,
ColomboGMGS2), not only those the fast scan kept, with the v2 pitch searches.
  mode P (pitched targets): each pitched font sample is set to the target's fundamental (YIN on both), then searched at
         -1/0/+1 octave and +-60 cents in 20-cent steps (attack window 2048, offsets up to 4096)
  mode F (drum, noise or badly pitched targets): every drum-kit sample, every unpitched sample and every sample named
         like the group's instrument, searched over +-2400 cents in 20-cent steps (attack window 1024)
  stage 2: the 50 best candidates per target are refined (+-20 cents, 4-cent steps, at their two best peaks) and judged
         by the deep same-recording comparator
  stage 3: version table: for every sample that stage 2 finds holding the recording, every sample that any kit of the
         two fonts plays at the same note (drum holders) or any preset with the same program plays (pitched holders) is
         compared too (attack search over +-2400 cents in 10-cent steps, five peaks refined at 2 cents)
usage: SHARD=i/n python3 -I v2_search.py <out.jsonl> <target,...>   (run from srcid_ms with SRCID_DIR set)"""
import os, sys, re, json, math, time, warnings
warnings.filterwarnings('ignore'); sys.path.insert(0, os.getcwd()); sys.path.insert(0, os.path.join(os.getcwd(), '../ms'))
import numpy as np
import match, deep, sf2
from version_check import ncc_abs

R = '../refs/'
FONTS = [R + "x_Bill90s_SoundFont/Bill90's SoundFont.sf2", R + 'x_ColomboGMGS2/ColomboGMGS2.sf2']
DRUMWORD = re.compile(r'snare|drum|kick|\bbd|hat|crash|cym|tom|clap|chuck|timpani|perc|conga|bongo', re.I)
NAMERX = [(r'snare', r'snare|sd\b|sn\b'), (r'bassdrum|\bbd|kick', r'kick|\bbd|bass ?drum|bassdr'), (r'hi-?hat|hihat', r'hat|hh'),
          (r'crash', r'crash|cym'), (r'timpani', r'timp'), (r'glock', r'glock'), (r'guitar', r'gtr|guit'), (r'harp\b', r'harp')]


def load_fonts():
    C = []
    for fp in FONTS:
        d = sf2.read(fp); S = d['shdr']; use = {}
        for p in sf2.presets(d):
            for ins in p['insts']:
                for z in ins['zones']:
                    si = z['sample']
                    if si is None or si >= len(S): continue
                    use.setdefault(si, set()).add(f"{p['bank']}:{p['prog']} {p['name'].strip()} / {ins['inst'].strip()} {z['kr'][0]}-{z['kr'][1]}")
        seen = set()
        for si, u in use.items():
            s = S[si]; n = s['end'] - s['start']; k = (s['name'].strip(), n)
            if k in seen or n < 64: continue
            seen.add(k)
            x = d['smpl'][s['start']:s['end']].astype(np.float32) / 32768; x = x - x.mean()
            kit = any(int(v.split(':')[0]) >= 120 for v in u)
            f = match.f0_cps(x); f = f * s['rate'] if f and f > 0 else None
            C.append(dict(font=os.path.basename(fp), name=s['name'].strip(), rate=s['rate'], x=x, uses=sorted(u), kit=kit, f0=f))
        del d
    return C


def at(t, x, s, maxoff):
    y = match.stretch(x[:int((len(t) + maxoff) / s) + 64].astype(float), s)
    if len(y) < 64: return -1.0
    return ncc_abs(t, deep.highpass(y, 0.15), min(len(y), maxoff))


def peaks(vals, n, sep):
    out = []
    for v, c in sorted(vals, reverse=True):
        if all(abs(c - p) > sep for _, p in out): out.append((v, c))
        if len(out) == n: break
    return out


def judge(T, c, base, cents):
    best = None
    for k in cents:
        try: o, _ = deep.compare(T, c['x'].astype(float), base * 2 ** (k / 1200), None)
        except Exception as e: print('ERR', T.i, c['name'], repr(e)[:80], flush=True); continue
        if best is None or o['detail'] > best[0]['detail']: best = (o, k)
    return best


def siblings(C, holder):
    """stage 3: samples that the same notes of any kit, or presets with the same program, play"""
    keys, progs = set(), set()
    for u in holder['uses']:
        m = re.match(r'(\d+):(\d+) .* (\d+)-(\d+)$', u)
        if not m: continue
        b, pg, lo, hi = map(int, m.groups())
        if b >= 120 and hi - lo <= 3: keys |= set(range(lo, hi + 1))
        elif b < 120: progs.add(pg)
    out = []
    for c in C:
        for u in c['uses']:
            m = re.match(r'(\d+):(\d+) .* (\d+)-(\d+)$', u)
            if not m: continue
            b, pg, lo, hi = map(int, m.groups())
            if (b >= 120 and keys and any(lo <= k <= hi for k in keys)) or (b < 120 and pg in progs):
                out.append(c); break
    return out


def main():
    out = sys.argv[1]; tg = [int(v) for v in sys.argv[2].split(',')]
    sh = os.environ.get('SHARD', '0/1').split('/'); si, sn = int(sh[0]), int(sh[1])
    mine = [t for j, t in enumerate(tg) if j % sn == si]
    done = set()
    if os.path.exists(out):
        for l in open(out):
            r = json.loads(l)
            if r.get('stage') == 'end': done.add(r['target'])
    I = json.load(open('sbm/info.json'))
    C = load_fonts(); print('fonts loaded', len(C), 'pitched', sum(1 for c in C if c['f0']), flush=True)
    TT = {T.i: T for T in match.TARGETS}
    with open(out, 'a') as fo:
        for ti in mine:
            if ti in done: continue
            T = TT[ti]; lab = I[ti]['name']; t0 = time.time()
            ft = T.p * T.rate if T.p else None
            modeP = ft is not None and ft >= 45
            modeF = (not modeP) or bool(DRUMWORD.search(lab)) or I[ti]['voiced'] < 0.6
            nrx = '|'.join(rx for lrx, rx in NAMERX if re.search(lrx, lab, re.I))
            S1 = []
            for c in C:
                base = T.rate / c['rate']; vals = []
                if modeP and c['f0']:
                    t = deep.highpass(T.x[:2048], 0.15); c0 = 1200 * math.log2(c['f0'] / ft)
                    for o in (-1200, 0, 1200):
                        for f in range(-60, 61, 20):
                            k = c0 + o + f
                            if abs(k) <= 4800: vals.append((at(t, c['x'], base * 2 ** (k / 1200), 4096), k, 'P'))
                if modeF and (c['kit'] or not c['f0'] or (nrx and re.search(nrx, c['name'] + ' '.join(c['uses']), re.I))):
                    t = deep.highpass(T.x[:1024], 0.15)
                    for k in range(-2400, 2401, 20): vals.append((at(t, c['x'], base * 2 ** (k / 1200), 2048), k, 'F'))
                if vals:
                    pk = peaks([(v, k) for v, k, _ in vals], 2, 40)
                    S1.append((pk[0][0], c, pk, vals[0][2]))
            S1.sort(key=lambda z: -z[0])
            print(ti, lab, 'P' if modeP else '', 'F' if modeF else '', 'stage1', len(S1), round(time.time() - t0), 's top', [(round(v, 3), c['name'][:18]) for v, c, _, _ in S1[:4]], flush=True)
            judged = {}
            for v1, c, pk, md in S1[:50]:
                base = T.rate / c['rate']; win = 2048 if md == 'P' else 1024; mo = 4096 if md == 'P' else 2048
                t = deep.highpass(T.x[:win], 0.15); ref = []
                for _, k0 in pk:
                    ref.append(max((at(t, c['x'], base * 2 ** (k / 1200), mo), k) for k in np.arange(k0 - 20, k0 + 21, 4)))
                res = judge(T, c, base, [k for _, k in ref])
                if not res: continue
                o, k = res; judged[(c['font'], c['name'])] = o
                fo.write(json.dumps(dict(stage=2, target=ti, font=c['font'], cand=c['name'], ncc=round(v1, 3), cents=round(float(k), 1),
                                         mode=md, uses=c['uses'][:12], detail=o['detail'], cover=o['cover'], verdict=o['verdict']), default=float) + '\n')
                fo.flush()
            holders = [c for v1, c, pk, md in S1[:50] if judged.get((c['font'], c['name'])) and judged[(c['font'], c['name'])]['verdict'].split()[0] in ('identical', 'same')]
            sib = {}
            for h in holders:
                for c in siblings(C, h): sib[(c['font'], c['name'])] = c
            t = deep.highpass(T.x[:1024], 0.15)
            for key, c in sib.items():
                if key in judged: continue
                base = T.rate / c['rate']
                vals = [(at(t, c['x'], base * 2 ** (k / 1200), 2048), k) for k in range(-2400, 2401, 10)]
                pk = [max((at(t, c['x'], base * 2 ** (k / 1200), 2048), k) for k in range(p - 10, p + 11, 2))[1] for _, p in peaks(vals, 5, 30)]
                res = judge(T, c, base, pk)
                if not res: continue
                o, k = res; judged[key] = o
                fo.write(json.dumps(dict(stage=3, target=ti, font=c['font'], cand=c['name'], cents=k, uses=c['uses'][:12],
                                         detail=o['detail'], cover=o['cover'], verdict=o['verdict']), default=float) + '\n')
                fo.flush()
            fo.write(json.dumps(dict(stage='end', target=ti, holders=len(holders), siblings=len(sib), secs=round(time.time() - t0))) + '\n'); fo.flush()
            print('done', ti, lab, 'holders', [(h['font'][:8], h['name']) for h in holders][:6], 'siblings', len(sib), round(time.time() - t0), 's', flush=True)
    print('V2_SEARCH_DONE', flush=True)


if __name__ == '__main__':
    main()
