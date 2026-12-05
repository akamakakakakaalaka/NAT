"""Per-sample deep-analysis report: combines the corpus deep pass, the GAX-sibling pass, the hi-fi re-checks,
time-resolved agreement and the closest-sounding search into deep/REPORT.md (+ plots for the chosen copies)."""
import json, re, os, sys, collections, numpy as np
sys.path.insert(0, '.')
import deep, effects, segcorr, deep_report as dr
INFO = json.load(open('sbm/info.json'))
SBM_DATE = '2004-10-27'
F0_FLOOR = 32.5   # the pitch tracker's lowest f0: a sample reported 'voiced' at exactly this pitch is a noise-like drum
# Per-sample control floors from pairwise checks: two candidates that are different recordings of each other but both
# reach this fine detail against SBM's sample show the level unrelated sounds reach for it (deep/xcheck2_<n>_*.json).
CTRL = {11: (0.66, "Heisei Inu Monogatari Bow (SNES, 1994) and Chameleon Twist (N64, 1998) both reach 0.60-0.63 against SBM's "
                   "Snare 2 while being different recordings of each other (0.05 / 0.47, deep/xcheck2_11_snare2.json)"),
        6: (0.80, "Gunparade March (PS1, 2000) and Metal Slader Glory: Director's Cut (SNES, 2000) reach 0.78 / 0.71 on the noise part "
                  "against SBM's near-sinusoidal Acoustic Bass while being different recordings of each other (-0.09 / -0.08, deep/xcheck2_6_bass.json)")}
def rv(o):
    # harmonics guard (deep.MIN_HARM): a pitched copy whose band shared with SBM holds < MIN_HARM harmonics cannot prove
    # the same recording (control: deep/puretone_ctrl*.json)
    I0 = INFO[o['target']]
    if I0['voiced'] > 0.5 and I0['f0'] <= F0_FLOOR and o.get('detail_ap') is not None:
        # no real pitch: the 'aperiodic part' is measured against a fake 32 Hz harmonic series - judge the waveform detail
        o = dict(o); o.pop('detail_ap'); o['detail'] = o['detail_hp']
    elif I0['voiced'] > 0.5 and 'common_band_hz' in o: o['harm_in_band'] = round(o['common_band_hz'] / I0['f0'], 2)
    v = deep.verdict(o)
    c = CTRL.get(o['target'])
    if c and o['detail'] < c[0] and not v.startswith('different'):   # 'detail' = the measure the verdict itself uses
        v = 'inconclusive: fine detail %.2f is within this sample\'s control floor %.2f' % (o['detail'], c[0])
    return v
R = [json.loads(l) for l in open('deep/results.jsonl')]; R = [r for r in R if 'verdict' in r]
GX = [json.loads(l) for l in open('deep/gax_results.jsonl')]
for r in R + GX: r['verdict'] = rv(r)
EXACT = json.load(open('deep/gax_exact.json'))
def _scansum(fn):
    if not os.path.exists(fn): return None
    return sum(1 for _ in open(fn))
def _perc2():
    n = _scansum('hits_perc2.jsonl')
    return 'not run' if n is None else f'{n} archives scanned; the copies it surfaced were deep-checked and are listed under each sample'
PERC2 = _perc2()
_np = _scansum('hits_pitch.jsonl')
PITCH = ('. The same padded scan was then run for the 12 pitched samples whose source was not yet traced (moog / boing bass, pizzicato, both '
         'choir organs, the synth basses, acoustic bass, synth moog, glockenspiel, marimba, banjo, synth pad) over every game the sheet credits '
         f'with a candidate preset for them ({_np} archives, gate 0.75; the 114 best hits up to SBM\'s release, about the top 10% per sample, deep-checked: all different recordings). Pitched copies are less exposed to the blind spot: a sustained '
         'tone still lines up one period later, which is how the steel-drum and glockenspiel copies that start late were found by the first scan anyway'
         ) if _np else ''

NOTES = {2: "Within SBM, the Ride Cymbal is not its own recording: its bytes are the Hi-Hat sample's (#9) from sample 710 (~202 ms) on, i.e. the cymbal's tail used as a ride.",
         9: "The Ride Cymbal (#2) is this same sample played from ~202 ms. No copy reaches the 'firm' attack line only because of SBM's own ~5.5 ms lead-in (a Nyquist-rate ring before the hit that none of the 12 copies has; see the source section): every copy's attack score sits at 0.86-0.87 for that reason, and past it they agree through the whole sound (tail 0.92-0.93).",
         23: "SBM's instrument starts 256 samples (~73 ms) into the stored sample."}
PERC = json.load(open('deep/perc_top.json'))
PV = collections.defaultdict(list)
if os.path.exists('deep/perc_verify.jsonl'):
    _have = {(r['target'], r['path'], r.get('sample')) for r in R}
    for o in map(json.loads, open('deep/perc_verify.jsonl')):
        if o['src'] == 'gax': continue                     # GAX copies are covered byte-for-byte above
        o['verdict'] = rv(o); o['found_by'] = 'closest-sounding search'; PV[o['target']].append(o)
        if (o['target'], o['path'], o.get('sample')) not in _have: R.append(o)     # verified copies join the candidate pool if os.path.exists('deep/perc_top.json') else {}
for extra in ('deep/ganbaru.jsonl', 'deep/probe.jsonl', 'deep/results_fix.jsonl', 'deep/results_modland.jsonl') + tuple('deep/results_cred%d.jsonl' % i for i in range(5)):      # targeted checks, polarity-fixed rescan, credited-game sweep, scene modules
    if os.path.exists(extra):
        _have = {(r['target'], r['path'], r.get('sample')) for r in R}
        for o in map(json.loads, open(extra)):
            if 'verdict' not in o or (o['target'], o['path'], o.get('sample')) in _have: continue
            o['verdict'] = rv(o); o.setdefault('group', dict(size=1, members=[])); R.append(o)
DESC = json.load(open('deep/preset_descriptions.json')) if os.path.exists('deep/preset_descriptions.json') else {}
SRC = json.load(open('deep/sources_found.json')) if os.path.exists('deep/sources_found.json') else dict(found={}, leads={})
HI = {}
for t in (16, 17, 18):
    f = f'deep/hiref_{t}.jsonl'
    if os.path.exists(f): HI[t] = {(o['path'], o.get('sample')): o for o in map(json.loads, open(f))}
def plat(o):
    p = o['path']
    m = re.search(r'\[(PS1|PS2|NDS|SNES|N64|GBA|GC|3DS|3DO|Jaguar|HES|N-Gage|Wii)\]', p)
    if m: return m.group(1)
    if p.startswith('GAX/'): return 'GBA'
    if p.startswith('Game Mods/'): m = re.search(r'\(([^,()]+), \d{4}\)', p); return m.group(1) if m else 'PC/Amiga'
    if p.startswith('VGM Rips/'): return p.split('/')[1]
    if p.startswith('Modland/'): return p.split('/')[1] + ' module (Modland)'
    return o['src']
def name(o):
    if o['path'].startswith('Modland/'): return '"%s" by %s' % (o['path'].rsplit('/', 1)[1], o['path'].split('/')[2])
    g = dr.game(o); g = re.sub(r'^(spc|psf|psf2|2sf|usf|gsf|gcn|3ds|hes|ngage|3do|jag)/[^/]+/', '', g)
    g = re.sub(r' \(\d{4}[^)]*\).*$', '', g) if not o['path'].startswith('Game Mods/') else g
    return g
def firm(o, sg):
    return dr.vr(o) >= 2 and sg['attack'] is not None and sg['attack'] >= 0.9 and (sg['tail'] is None or sg['tail'] >= 0.85)
def line(o, sg=None):
    v = o['verdict']; sg = sg or {}
    s = f"**{name(o)}** ({plat(o)}, {o['date']})"
    smp = (o.get('sample') or '').strip()
    if smp and not o['path'].startswith('Game Mods/'): s += f" - `{smp}`"
    s += f" - {v}; fine detail {o['detail']:.3f} (high-pass {o['detail_hp']:.3f}"
    if 'detail_ap' in o: s += f", noise/breath part {o['detail_ap']:.3f}"
    s += f"), fit {max(o['fir_cv_snr_db'], o.get('env_fit_cv_snr_db', 0)):.1f} dB"
    if sg: s += f", attack {sg.get('attack')}, tail {sg.get('tail')}"
    if o.get('group', {}).get('size', 1) > 1: s += f", same file in {o['group']['size']} rips"
    return s
def main():
    os.makedirs('deep/plots', exist_ok=True)
    by = collections.defaultdict(list); gby = collections.defaultdict(list)
    for r in R: by[r['target']].append(r)
    for r in GX: gby[r['target']].append(r)
    out = ['# SpongeBob Movie (GBA) samples - deep same-recording analysis', '',
           'Method, per candidate: pitch/offset aligned to 0.1 cent, both copies cut to the band they share and the candidate re-quantised to SBM\'s 8-bit step, '
           'then compared on the fine detail two different recordings never share (high-passed waveform for drums; the breath/bow/noise part for tones), '
           'with time-resolved agreement (attack vs tail), an EQ + volume-curve fit, and a search for leftover events (thumps, clicks) present in only one copy. '
           '"Firm" = agreement holds through the whole sound (attack >= 0.90 and tail >= 0.85).', '',
           'Harmonics guard: for a pitched sample, a copy that keeps fewer than 2.8 harmonics in the band it shares with SBM is reported as '
           '"inconclusive" whatever its scores - control runs (deep/puretone_ctrl*.json) showed two different flute recordings, both low-passed to '
           'their fundamental, scoring "same recording" (breath part 0.89-0.91), while with 3 or more harmonics they are told apart (0.22-0.44). '
           'Copies of one sample found in several games are also cross-checked against each other at their own fidelity (16-bit, common '
           'pitch-normalised frame; deep/xcheck2_<n>.json).', '',
           'Blind spot of the corpus scan for unpitched samples (found with the hi-hat): the scan only tried alignments where a copy starts at or before '
           'SBM\'s sample, ran without its middle window, and scored one sub-sample phase at a stretch rounded to a small fraction. For bright, noise-like '
           'drums that is fragile: the 12 copies of the hi-hat all start ~5 ms after SBM\'s sample, and a half-sample shift alone dropped a true copy from '
           '0.91 to 0.61-0.68. Targeted re-scans with those three things fixed (hatscan.py: front zero-padding, middle window, best of 4 phases) were run over '
           'every game the VGM Sound Sources sheet credits with a fitting drum kit or instrument - for the hi-hat / ride (880 archives + every Tecmo game: '
           '12 games found) and for the clap, snare #11, tom and snare #17 (' + PERC2 + ')' + PITCH + '. Copies outside those games that start late or sit at an unlucky '
           'phase can still have been missed by the first scan.', '']
    # coverage gap: JoshW sets above the per-format download cap were not scanned
    try:
        import scan_joshw as _sj
        _gap = []
        for _p, _cap in _sj.CAP.items():
            _c = [x for x in json.load(open(f'cat/{_p}.json')) if x['path'].lower().endswith('.7z') and (_p in _sj.NODATE or _sj.date(x['path']) <= '2004-11')]
            _b = [x for x in _c if _sj.sz(x['size']) > _cap]
            if _b: _gap.append(f"{_p} {len(_b)} of {len(_c)} sets ({sum(_sj.sz(x['size']) for x in _b) / 1e9:.0f} GB, over {_cap / 1e6:.0f} MB each)")
        if _gap:
            out += ['Coverage gap: JoshW rip sets above a per-format size cap were not downloaded or scanned - ' + '; '.join(_gap) +
                    '. These are mostly sets that carry long streamed / CD audio next to the sequenced music; a copy of an SBM sample inside one of them would not have been found.', '']
    except Exception as _e:
        out += [f'Coverage gap: could not be computed ({_e!r})', '']
    summ = {}
    for t in sorted(set(list(by) + list(gby) + [int(k) for k in PERC])):
        if t in (15, 19): continue
        I = INFO[t]; rs = by.get(t, []); gs = gby.get(t, [])
        out.append(f"## {t} {I['name']}")
        out.append(f"SBM: 8-bit, {I['rate']} Hz, {I['dur'] * 1000:.0f} ms, {('unpitched (the pitch tracker only reaches its %.0f Hz floor, so it is judged as a drum)' % I['f0'] if I['f0'] <= F0_FLOOR else 'pitched (f0 %.1f Hz)' % I['f0']) if I['voiced'] > 0.5 else 'unpitched'}.")
        pd = DESC.get(str(t))
        if pd:
            out.append(f"- **Preset (Every Path Ever style): {pd['epe_path']}**" + (f" - {pd['aliases']}" if pd.get('aliases') else ''))
            out.append('  - ' + pd['description'])
        S = {id(o): segcorr.summary(o) for o in rs + gs}
        vc = collections.Counter(re.split(r' \(| \[|: ', o['verdict'])[0] for o in rs)
        out.append(f"Corpus candidates checked: {len(rs)} ({', '.join(f'{k} {v}' for k, v in vc.most_common())}); GAX-engine games checked: {len(gs)}.")
        same = [o for o in rs if dr.vr(o) >= 2]; fs = [o for o in same if firm(o, S[id(o)])]
        gsame = [o for o in gs if dr.vr(o) >= 3]
        rec = summ.setdefault(t, {})
        ex = EXACT.get(str(t), [])
        if ex:
            pre = sorted([h for h in ex if h['date'] < SBM_DATE and h['date'] != '?'], key=lambda h: h['date'])
            post = sorted([h for h in ex if not (h['date'] < SBM_DATE and h['date'] != '?')], key=lambda h: h['date'])
            def desc(h):
                d = f"{h['game']} ({h['date']})"
                if h['sbm_start'] or h['cand_start']: d += f" [SBM sample = their bytes from {h['cand_start']}]"
                return d
            if pre: out.append('- **Same file, byte for byte, in earlier GBA games** (SBM re-uses this audio team\'s sample library; the GSF rips zero-fill sample tails the game never plays, so only the surviving bytes can be compared, and every one is equal): ' + '; '.join(desc(h) for h in pre))
            if post: out.append('- Same file re-used later in: ' + '; '.join(desc(h) for h in post[:8]) + (f" and {len(post) - 8} more" if len(post) > 8 else ''))
            rec['gax_first'] = pre[0] if pre else None
        else:
            out.append('- Not found byte-for-byte in any of the other 135 GAX-engine games: SBM is the first GBA game with this sample.')
        hr = [o for o in gs if o['stretch'] < 0.9 and dr.vr(o) >= 3]
        for o in hr:
            out.append(f"- Stored at {1 / o['stretch']:.0f}x SBM's rate in {name(o)} ({o['date']}): {o['verdict']}; "
                       + ('it carries real content above SBM\'s band' if (o.get('above_sbm_band_db') or -99) > -20 else 'but holds nothing above SBM\'s band (upsampled copy)'))
        if t in NOTES: out.append('- ' + NOTES[t])
        sf = SRC['found'].get(str(t))
        if sf:
            out.append(f"- **Source product: {sf['product']} - {sf['path']}**")
            if sf.get('confidence'): out.append(f"  - Confidence: {sf['confidence']}")
            for ev in sf['evidence']: out.append('  - ' + ev)
            out.append('  - ' + sf['epe'])
            ref = [o for o in rs if sf['ref']['path_contains'] in o['path'] and dr.vr(o) >= 2]
            if ref:
                o = max(ref, key=lambda o: o['detail']); sg = S[id(o)]; rec['source_copy'] = o
                out.append(f"  - Effects SBM added relative to the source product's own copy ({name(o)}, {int(min(effects.native_hz(o), 20000))} Hz content, {o['cand_bits']:.0f}-bit):")
                for l in effects.effects(o, sg): out.append('    - ' + l)
                dr.plot(o, f"deep/plots/{t:02d}_source.png", f"{t} {I['name']} vs source-product copy in {name(o)[:40]} [{o['verdict']}]")
        for ld in SRC['leads'].get(str(t), []): out.append('- Source lead checked: ' + ld)
        if fs:
            e = min(fs, key=lambda o: o['date']); rec['earliest'] = e
            out.append('- Earliest firm copy outside the GAX games: ' + line(e, S[id(e)]))
            ea = min(same, key=lambda o: o['date'])
            if ea['date'] < e['date']:
                out.append('  - Earlier, but only partly agreeing (likely the same recording, degraded or edited): ' + line(ea, S[id(ea)]))
            def e2e(o):
                sg = S[id(o)]; big = any(x['share'] > 0.5 for x in o['events'])
                return (not big, o['cover'] >= 0.9, round(min(sg['tail'] or 1, sg['attack'] or 0), 2), min(max(o['fir_cv_snr_db'], o.get('env_fit_cv_snr_db', 0)), 30))
            b = max(fs, key=e2e); rec['ear_to_ear'] = b
            out.append('- Ear-to-ear closest copy: ' + line(b, S[id(b)]))
            f = max(fs, key=lambda o: (round(effects.native_hz(o) / 250), o['cand_bits'], o['detail'])); rec['fidelity'] = f
            out.append(f"- Highest-fidelity copy (closest to the unaltered original): " + line(f, S[id(f)]) + f"; content to ~{int(min(effects.native_hz(f), 20000))} Hz")
            out.append('  - What SBM\'s version has that this copy does not (the effects / edits):')
            for l in effects.effects(f, S[id(f)]): out.append('    - ' + l)
            if t in HI:
                h = HI[t].get((f['path'], f.get('sample')))
                if h: out.append(f"  - Re-check against the {h['ref']} copy ({h['ref_rate']} Hz, band to {h['common_band_hz']} Hz): {h['verdict']}, high-pass {h['detail_hp']:.3f}")
            for role, o in (('earliest', e), ('ear_to_ear', b), ('fidelity', f)):
                dr.plot(o, f"deep/plots/{t:02d}_{role}.png", f"{t} {I['name']} vs {name(o)[:50]} ({o['date']}) [{o['verdict']}]")
        elif same:
            e = min(same, key=lambda o: o['date']); rec['earliest'] = e
            out.append('- Only partial agreement found (no copy agrees through the whole sound): ' + line(e, S[id(e)]))
            for l in effects.effects(e, S[id(e)]): out.append('    - ' + l)
            dr.plot(e, f"deep/plots/{t:02d}_earliest.png", f"{t} {I['name']} vs {name(e)[:50]} [{e['verdict']}]")
        else:
            out.append('- **No copy of the same recording found** in any corpus.')
        if not fs:
            if rs:
                c = max(rs, key=dr.closeness); rec['closest_wave'] = c
                out.append('- Closest waveform among the candidates: ' + line(c, S[id(c)]))
                dr.plot(c, f"deep/plots/{t:02d}_closest.png", f"{t} {I['name']} vs {name(c)[:50]} [{c['verdict']}]")
            pv = PV.get(t, [])
            if pv:
                sv = [o for o in pv if dr.vr(o) >= 2]
                out.append(f"- The top {len(pv)} closest-sounding candidates were also run through the full comparison: "
                           + (f"{len(sv)} turned out to be the same recording!" if sv else "none is the same recording (fine detail does not line up), so they are different recordings that sound alike."))
                cs = max(pv, key=lambda o: (dr.vr(o), -o['perc'][0]))
                rec['closest_sound'] = cs
                out.append('- Closest-sounding recording, full breakdown: ' + line(cs, segcorr.summary(cs)) + f"; sounds-alike distance {cs['perc'][0]}")
                for l in effects.effects(cs)[:8]: out.append('    - ' + l)
                dr.plot(cs, f"deep/plots/{t:02d}_closest_sound.png", f"{t} {I['name']} vs {name(cs)[:50]} [{cs['verdict']}]")
            p = PERC.get(str(t))
            if p:
                out.append('- Closest-sounding recordings (spectral shape + volume envelope, any playback rate):')
                for row in p[:5]:
                    d, ds, de, s, src, path, n, date = row[:8]; cnt = row[8] if len(row) > 8 else 1
                    out.append(f"    - {re.sub(r'^.*?/', '', path)[:70]} `{str(n).strip()[:40]}` (earliest {date}{', in %d rips' % cnt if cnt > 1 else ''}) - "
                               f"spectrum off by {ds} dB, envelope off by {de} dB, at x{1 / s:.2f} of its stored rate")
        out.append('')
    open('deep/REPORT.md', 'w').write('\n'.join(out))
    json.dump({t: {k: (dict(path=v['path'], sample=v.get('sample'), date=v['date'], verdict=v['verdict']) if 'path' in v else v) for k, v in d.items() if v} for t, d in summ.items()},
              open('deep/final_summary.json', 'w'), indent=1)
    print('\n'.join(out))
if __name__ == '__main__': main()
