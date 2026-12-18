"""Best available version of each recording from every SoundFont scanned (allscan.py lists), and its GM/GS slot.
For each target: the candidates in its four allscan lists are re-measured exactly (best_match distance, exact pitch
ratio), the closest better-quality ones are checked for being the same recording (deep comparator), and
  same recording / probably same: the best-quality holder found (free fonts, the two GS fonts, earlier evidence);
  similar sound: the closest better-quality sample of the named instrument (else of any instrument), near-ties
                 (within 0.25 dB) going to the better recording;
  GM/GS slot: from the two GS fonts as before (same-recording holder, the label's instrument, closest GS sound).
usage: SHARD=k/n python3 bm_all.py <out.json> [all|t,t,...]   (cwd srcid_ms; SRCID_DIR set; SBM_ONLY=0)"""
import os, sys, json, glob, math, time, collections, warnings
import numpy as np
warnings.filterwarnings('ignore'); sys.path.insert(0, os.getcwd()); sys.path.insert(0, os.path.join(os.getcwd(), '../ms'))
import soundfile as sf
import best_match as BM
from best_match import (I, SFE, OWN, GSF, REJECTED, label_of, category, slot, quality, qkey, feat, views, distances,
                        free_font_index, deep_rows, gs_rows, firm)
from v2_search import load_fonts, at, judge
import deep, match
ALL = '../sf/all'


def better_q(q, tq):
    return q['bits'] >= tq['bits'] + 2 and (q['bandwidth_hz'] >= 1.25 * tq['bandwidth_hz'] or
                                           (q['rate'] >= 2 * tq['rate'] and not (0.4 * tq['rate'] <= q['bandwidth_hz'] <= 0.525 * tq['rate'])))


def load_lists():
    z = np.load(ALL + '/state.npz'); L = {k: (z['sc_' + k], z['uid_' + k]) for k in ('any', 'cat', 'better', 'bettercat')}
    want = set()
    for sc, u in L.values(): want |= set(u[(u >= 0) & np.isfinite(sc)].tolist())
    CM = {}
    for l in open(ALL + '/cand.jsonl'):
        try: r = json.loads(l)
        except Exception: continue
        if r['uid'] in want: CM[r['uid']] = r
    return L, CM


def saved(uid):
    p = f'{ALL}/saved/{uid}.npy'
    return np.load(p) if os.path.exists(p) else None


def loop_of(m, n):
    mode = (m.get('gens') or {}).get('54', (m.get('gens') or {}).get(54, 0))
    if mode in (1, 3) and 8 < m['le'] - m['ls'] and m['le'] <= n and m['ls'] >= 0: return (m['ls'], m['le'])
    return None


def main():
    out = sys.argv[1]
    A = list(range(81)) + [1433, 1434, 1435, 1436, 1437, 1438]
    if len(sys.argv) > 2 and sys.argv[2] != 'all': tg = [int(v) for v in sys.argv[2].split(',')]
    else: tg = A + [t for t in range(len(I)) if t not in A]
    sh = os.environ.get('SHARD'); k_ = 0
    if sh: k_, n_ = map(int, sh.split('/')); tg = tg[k_::n_]
    TG = {T.i: T for T in match.TARGETS}
    chk = open(f'deep/bmall_check_{k_}.jsonl', 'a')
    LS, CM = load_lists(); print('list candidates', len(CM), flush=True)
    C = load_fonts(); byname = {(c['font'], c['name']): c for c in C}
    z = np.load('bm_feat.npz'); CTg = z['CT']; CONg = z['CON']; F0g = np.array([c['f0'] or 0 for c in C], float)
    FI = free_font_index(); DR = deep_rows(); GR = gs_rows()
    for f in glob.glob('deep/bmall_check_*.jsonl'):
        for l in open(f):
            try: r = json.loads(l)
            except Exception: continue
            kk = (r['target'], r['font'], r['cand'])
            if kk not in GR or (r['detail'] or 0) > (GR[kk]['detail'] or 0): GR[kk] = r
    res = json.load(open(out)) if os.path.exists(out) else {}
    for t in tg:
        if str(t) in res: continue
        t0_ = time.time()
        o = I[t]; lab, lab2 = label_of(t); x, rate = sf.read(sorted(glob.glob(f'sbm/{t:02d}_*.wav'))[0])
        if x.ndim > 1: x = x[:, 0]
        cat = category(lab2); drumcat = bool(cat and cat[1] and not cat[0])
        f0 = o['f0'] if (o.get('voiced', 0) >= 0.6 and (o.get('f0') or 0) >= 45 and not drumcat) else None
        drum = drumcat or not f0; g = f'G{t:04d}'; tq = quality(x, rate)
        CTt, ont = feat(x, rate); tA, tB, tE = views(CTt[None], np.array([ont]), np.array([1.0]))
        tdur = len(x) / rate; nenv = int(min(100, max(10, tdur / 0.01))) if drum else int(min(40, max(10, tdur / 0.01)))
        T = (10 * np.log10(np.maximum(tA[0], 1e-30)), 10 * np.log10(np.maximum(tB[0], 1e-30)),
             np.maximum(10 * np.log10(tE[0]) - 10 * np.log10(tE[0][:nenv]).max(), -60), tdur)

        def closest(CT, CON, F0):
            N = len(CON); best = np.full(N, np.inf); brho = np.ones(N)
            if f0:
                ok = F0 > 0; r0 = np.where(ok, f0 / np.maximum(F0, 1e-9), 1.0); grid = [r0 * m for m in (0.5, 1.0, 2.0)]
            else:
                ok = np.ones(N, bool); grid = [np.full(N, 2 ** (kk / 12)) for kk in range(-24, 25)]
            for rho in grid:
                valid = ok & (rho >= 1 / 8) & (rho <= 8)
                A_, B_, env = views(CT, CON, np.clip(rho, 1 / 8, 8))
                d = np.where(valid, distances(T, A_, B_, env, nenv), np.inf)
                upd = d < best; best[upd] = d[upd]; brho[upd] = rho[upd]
            return best, brho
        # ---- GS fonts only: the GM/GS slot evidence (as in best_match)
        bg, rg = closest(CTg, CONg, F0g)
        og = [i for i in np.argsort(bg) if np.isfinite(bg[i])]
        ig = [i for i in og if BM.in_cat(C[i]['uses'], cat)] if cat else og

        def fmt_gs(i):
            c = C[i]
            return dict(font=c['font'], sample=c['name'], src='gs', distance_db=round(float(bg[i]), 2), semitones=round(12 * math.log2(rg[i]), 1),
                        quality=quality(c['x'], c['rate']), slot=slot(c['uses'], drum, cat, c['name']), uses=c['uses'][:4])
        similar_gs = [fmt_gs(i) for i in ig[:5]]
        # ---- every font: the allscan list candidates, measured exactly
        uids = []
        for L in ('bettercat', 'better', 'cat', 'any'):
            sc, u = LS[L]
            for v, s_ in zip(u[t], sc[t]):
                if v >= 0 and np.isfinite(s_) and int(v) not in uids and int(v) in CM: uids.append(int(v))
        cand = []; CTs = []; ONs = []; F0s = []
        for u in uids:
            m = CM[u]; y = saved(u)
            if y is None: continue
            if m['item'].startswith('gs:'):
                font = m['item'][3:]; c = byname.get((font, m['sample']))
                xf = c['x'].astype(float) if c is not None else y.astype(float) / 32768
            else: font = m['item']; xf = y.astype(float) / 32768
            ct, on = feat(xf[:int(m['rate'] * 8)], m['rate']); CTs.append(ct); ONs.append(on); F0s.append(m['f0'] or 0)
            q = dict(m['quality'])
            incat = (bool(cat) and ((m.get('gm_layout') and BM.in_cat(m['uses'], cat)) or bool(_crx(cat_rx(lab2), m))))
            cand.append(dict(font=font, file=m['file'], sample=m['sample'], src='gs' if m['item'].startswith('gs:') else 'free', uid=u,
                             quality=q, uses=m['uses'][:6], incat=incat, better=better_q(q, tq), gm_layout=m.get('gm_layout'), _x=xf, rate=m['rate'],
                             loop=loop_of(m, len(y)), root=m['root'], f0=m['f0']))
        if cand:
            bc, rc = closest(np.stack(CTs), np.array(ONs), np.array(F0s, float))
            for c, d, r in zip(cand, bc, rc): c['distance_db'] = round(float(d), 2); c['semitones'] = round(12 * math.log2(r), 1)
        cand = [c for c in cand if np.isfinite(c['distance_db'])]; cand.sort(key=lambda c: c['distance_db'])
        pool = [c for c in cand if c['better'] and c['incat']] if cat else []
        basis = 'named instrument, better quality'
        if not pool: pool = [c for c in cand if c['better']]; basis = 'better quality, any instrument' if cat else 'better quality'
        if not pool: pool = cand; basis = 'closest, any quality'
        if pool:   # near-ties go to the better recording
            d0 = pool[0]['distance_db']; tie = [c for c in pool if c['distance_db'] <= d0 + 0.25]
            top = max(tie, key=qkey); pool = [top] + [c for c in pool if c is not top]
        clean = lambda c: {k: v for k, v in c.items() if not k.startswith('_')}
        similar = [clean(c) for c in pool[:5]]; similar_any = [clean(c) for c in cand[:3]]
        # ---- same-recording check of the closest better-quality candidates not compared before
        Tm = TG[t]; pick = []
        for c in [c for c in cand if c['better'] and c['incat']][:6] + [c for c in cand if c['better']][:4]:
            if c not in pick and (t, c['font'], c['sample']) not in GR and (t, c['font'], c['sample']) not in DR: pick.append(c)
        for c in pick:
            base = Tm.rate / c['rate']; kk0 = -100 * c['semitones']
            if f0: mo, ks = 4096, [kk0 + o_ + d for o_ in (-1200, 0, 1200) for d in range(-60, 61, 20)]
            else: mo, ks = 2048, [kk0 + d for d in range(-120, 121, 10)]
            win = 2048 if f0 else 1024
            tt_ = deep.highpass(Tm.x[:win], 0.15); cx = dict(x=c['_x'], name=c['sample'], rate=c['rate'])
            vals = sorted(((at(tt_, cx['x'], base * 2 ** (kk / 1200), mo), kk) for kk in ks if abs(kk) <= 4800), reverse=True)
            if not vals: continue
            pk = [vals[0][1]] + [kk for v_, kk in vals[1:] if abs(kk - vals[0][1]) >= 40][:1]
            ref = [max((at(tt_, cx['x'], base * 2 ** (kk / 1200), mo), kk) for kk in np.arange(p_ - 10, p_ + 11, 2)) for p_ in pk]
            if max(r_[0] for r_ in ref) < 0.4:
                row = dict(target=t, font=c['font'], cand=c['sample'], uid=c['uid'], ncc=round(float(max(ref)[0]), 3), cents=round(float(max(ref)[1]), 1),
                           detail=None, cover=None, verdict='different recording (attack correlation below 0.4)')
            else:
                r_ = judge(Tm, cx, base, [kk for _, kk in ref])
                if not r_: continue
                o_, kk = r_
                row = dict(target=t, font=c['font'], cand=c['sample'], uid=c['uid'], ncc=round(float(max(ref)[0]), 3), cents=round(float(kk), 1),
                           detail=o_['detail'], cover=o_.get('cover'), verdict=o_['verdict'])
            row['uses'] = c['uses'][:6]
            chk.write(json.dumps(row, default=float) + '\n'); chk.flush(); GR[(t, c['font'], c['sample'])] = row
        # ---- same recording (firm) and probably-same, from every source of evidence
        same, near, pure, seen = [], [], [], set()
        bykey = {(c['font'], c['sample']): c for c in cand}

        def add(font, sample, verdict, detail=None, cover=1.0, cents=None):
            if (font, sample) in seen or (t, sample) in REJECTED or any(w in font for w in OWN) or sample.startswith('MDGSC'): return
            seen.add((font, sample)); c = bykey.get((font, sample))
            if c is not None: e = dict(clean(c), verdict=verdict, detail=detail, cover=cover)
            elif font in GSF and (font, sample) in byname:
                cc = byname[(font, sample)]; e = dict(font=font, sample=sample, src='gs', verdict=verdict, detail=detail, cover=cover, quality=quality(cc['x'], cc['rate']), uses=cc['uses'][:8])
            else:
                fi = FI.get((font, sample))
                if not fi: return
                zq = np.load(fi[0]); q = quality(zq[fi[1]], fi[2]); q['length_s'] = round(fi[3] / fi[2], 3)
                e = dict(font=font, file=fi[5], sample=sample, src='free', verdict=verdict, detail=detail, cover=cover, quality=q, uses=fi[4][:6])
            if cents is not None: e['cents'] = cents
            if 'pure-tone' in verdict: pure.append(e); return   # a sine matches it as well: not evidence of the recording
            (same if firm(verdict) else near).append(e)
        for m in SFE.get(g, {}).get('matches', []): add(m['font'], m['sample'], m['verdict'], m.get('detail'), m.get('cover') if m.get('cover') is not None else 1.0)
        for (tt, font, cn), r in GR.items():   # GS-font passes and this script's checks (free-font evidence comes from sf_evidence.json, which applies the FM rule)
            if tt != t: continue
            v = r['verdict']
            if firm(v) or (v.startswith('probably same') and (r.get('detail') or 0) >= 0.75):
                add(font, cn, v, r.get('detail'), r.get('cover') if r.get('cover') is not None else 1.0, r.get('cents'))
        same.sort(key=qkey, reverse=True); near.sort(key=lambda c: (c['detail'] or 0) > 0.9, reverse=True); near.sort(key=qkey, reverse=True)
        better = lambda c: c['quality']['rate'] > tq['rate'] * 1.2 or c['quality']['bits'] > tq['bits'] + 2   # as best_match, for a copy of the recording itself
        if same and better(same[0]): kind, bestc = 'same recording', same[0]
        elif near and better(near[0]): kind, bestc = 'probably same recording', near[0]
        elif similar: kind, bestc = 'similar sound', similar[0]
        else: kind, bestc = 'none', None
        res[str(t)] = dict(target=t, label=lab, label_used=lab2, seconds=round(time.time() - t0_, 1), group=f'G{o.get("parent", t):04d}', games=o.get('n_games'),
                           pitched=bool(f0), f0_hz=f0, drum=drum, category=cat and dict(programs=cat[0], notes=cat[1], label_programs=cat[2]), target_quality=tq,
                           kind=kind, best=bestc, similar_basis=basis, n_candidates=len(cand), n_checked=len(pick), same_recording=same[:8], probably_same=near[:5], pure_tone_only=pure[:3],
                           similar=similar, similar_any=similar_any, similar_gs=similar_gs)
        b = bestc
        print(t, f'{time.time() - t0_:.0f}s', lab2[:16].ljust(16), kind[:9].ljust(9),
              (str(b['font'])[-34:] + ' | ' + b['sample'][:22] + f" {b['quality']['rate']}Hz {b['quality']['bits']}b {b.get('distance_db', '')}") if b else '-', flush=True)
        json.dump(res, open(out, 'w'), indent=1, default=float)
    print('BM_ALL_DONE', flush=True)


_RX = {}
def cat_rx(lab2):
    if lab2 not in _RX:
        import re
        from allscan import build_cats
        import allscan_core as AC
        if '_cats' not in _RX: _RX['_cats'] = build_cats(AC.load_targets())
        rx = next((r for r, p, k in BM.CAT if re.search(r, lab2, re.I)), None)
        _RX[lab2] = _RX['_cats'].get(rx, (None, None))[0]
    return _RX[lab2]


def _crx(crx, m):
    return crx is not None and crx.search(m['sample'] + ' ' + ' '.join(m['uses']))


if __name__ == '__main__':
    main()
