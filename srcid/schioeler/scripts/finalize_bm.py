"""Final reading of the best_match shard outputs:
  - groups whose sine control also passes as 'same' (a synthetic sine matches them: 48, 67, 79) cannot be matched to
    any font sample on the evidence the comparator has: their same-recording matches are set aside;
  - the GM/GS slot: the GS font that holds the same recording decides; otherwise the instrument the label names
    (keeping the closest sample's GS bank or kit when it agrees); otherwise a GS font that probably holds the recording;
    otherwise the closest sound ('by sound only');
  - GS drum-kit note names follow the kit (BRUSH and ORCHESTRA rename some notes; SFX, ETHNIC and fonts' own kits
    give the sample's name).
usage: python3 finalize_bm.py <out.json> [shard json ...]"""
import os, sys, json, glob, math
sys.path.insert(0, os.getcwd()); sys.path.insert(0, '../ms')
import best_match as B
from v2_search import load_fonts
import soundfile as sf
from recreate import harmonicity
from build_sf2_rules import SYNTH

out = sys.argv[1]; files = sys.argv[2:] or sorted(glob.glob('bm_v2_*.json'))
R = {}
for f in files: R.update(json.load(open(f)))
SC = json.load(open('v2s/sine_control.json'))
SINEBAD = {int(t) for t, v in SC.items() if any(x['verdict'].split()[0] in ('identical', 'same', 'probably') for x in v.values())}
USES = {(c['font'], c['name']): c['uses'] for c in load_fonts()}
NOTE = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
KITNOTES = {40: {38: 'Brush Tap', 39: 'Brush Slap', 40: 'Brush Swirl'},
            48: {27: 'Closed Hi-Hat', 28: 'Pedal Hi-Hat', 29: 'Open Hi-Hat', 30: 'Ride Cymbal', 88: 'Applause',
                 **{n: f'Timpani {NOTE[n % 12]}' for n in range(41, 54)}}}
STD = {0, 1, 8, 16, 24, 25, 26, 32, 127}


def note_name(sl, sample):
    k, n = sl.get('kit_program'), sl['note']
    if k in KITNOTES and n in KITNOTES[k]: return KITNOTES[k][n]
    if k in STD or k in KITNOTES: return B.DRUM.get(n, f'({sample})')
    return f'({sample})'


def fix(sl, sample):
    if sl and sl['type'] == 'drum': sl['note_name'] = note_name(sl, sample)
    return sl


n_set = 0
for t, r in R.items():
    t = int(t)
    cat = r.get('category'); cat = (cat['programs'], cat['notes'], cat['label_programs']) if cat else None
    drum = r['drum']; drumcat = bool(cat and cat[1] and not cat[0])
    if t in SINEBAD and (r['same_recording'] or r['probably_same']):
        r['set_aside_pure_tone'] = r['same_recording'] + r['probably_same']; r['same_recording'] = []; r['probably_same'] = []; n_set += 1
    tq = r['target_quality']
    better = lambda c: c and (c['quality']['rate'] > tq['rate'] * 1.2 or c['quality']['bits'] > tq['bits'] + 2) and \
        (c['quality']['bandwidth_hz'] or 0) >= 0.95 * tq['bandwidth_hz']   # never less real content than the game copy
    same, near, sim = r['same_recording'], r['probably_same'], r['similar'] or r.get('similar_any') or []
    b_same = next((c for c in same if better(c)), None); b_near = next((c for c in near if better(c)), None)
    if b_same: r['kind'], r['best'] = 'same recording', b_same
    elif b_near: r['kind'], r['best'] = 'probably same recording', b_near
    elif sim: r['kind'], r['best'] = 'similar sound', sim[0]
    else: r['kind'], r['best'] = 'none', None
    lab2 = r.get('label_used', r['label'])
    if r['kind'] == 'similar sound' and r.get('f0_hz') and (not cat or SYNTH.search(lab2)):
        x, _ = sf.read(sorted(glob.glob(f'sbm/{t:02d}_*.wav'))[0])
        hm = harmonicity(x if x.ndim == 1 else x[:, 0], 8363, r['f0_hz'])
        if hm >= 0.97:
            r['kind'] = 'recreation'; r['best'] = dict(method='additive resynthesis of the game copy at 44.1 kHz / 16-bit', harmonicity=round(hm, 4),
                                                         quality=dict(rate=44100, bits=16, bandwidth_hz=None, length_s=r['target_quality']['length_s']))
    simg = r.get('similar_gs') or sim   # the GM/GS slot is read from the two GS fonts (bm_all keeps their closest sounds apart)
    for s in sim + (simg if simg is not sim else []):
        s['slot'] = fix(B.slot(USES.get((s['font'], s['sample']), s['uses']), drum, cat, s['sample']), s['sample']) if s.get('src', 'gs') == 'gs' else None
    chosen = None
    for s in same:
        if s['src'] == 'gs':
            sl = B.slot(USES.get((s['font'], s['sample']), s['uses']), drum, cat, s['sample'])
            if sl: chosen = dict(basis=f"same recording in {s['font']}", sample=s['sample'], slot=fix(sl, s['sample'])); break
    lab2 = r.get('label_used', r['label'])
    if not chosen and cat and not lab2.startswith('?'):
        sl = simg[0]['slot'] if simg else None
        if sl and sl['type'] == 'drum' and sl['kit_program'] not in STD | {40, 48}:   # SFX / ETHNIC / a font's own kit: the GS STANDARD kit at that note
            sl = dict(sl, kit_program=0, kit='STANDARD', found_in=sl.get('found_in', ''))
        progs, keys, eq = cat
        if drumcat:
            if not (sl and sl['type'] == 'drum' and sl['note'] in keys):
                sl = dict(type='drum', kit_program=0, kit='STANDARD', kit_mapped=True, found_in='', note=keys[0], note_name=B.DRUM.get(keys[0], ''))
        elif not (sl and sl['type'] == 'melodic' and sl['program'] in eq):
            p_ = eq[0] if eq else progs[0]
            sl = dict(type='melodic', program=p_, program_name=B.gm_name(p_), gs_bank=0, preset='', keys='0-127')
        what = 'the instrument the label names'
        chosen = dict(basis=what, sample=simg[0]['sample'] if simg else '', slot=fix(sl, simg[0]['sample'] if simg else ''))
    if not chosen:
        for s in near:
            if s['src'] == 'gs':
                sl = B.slot(USES.get((s['font'], s['sample']), s['uses']), drum, cat, s['sample'])
                if sl: chosen = dict(basis=f"probably same recording in {s['font']}", sample=s['sample'], slot=fix(sl, s['sample'])); break
    s_ = next((s for s in simg if s['slot']), None) if not chosen else None   # the closest GS-font sample that a GS preset plays
    if s_:
        what = f" within the auto-detected class \u201c{lab2.lstrip('?')}\u201d" if lab2.startswith('?') and cat else ''
        chosen = dict(basis=f"by sound only: closest sound{what} in {s_['font']}", sample=s_['sample'], slot=s_['slot'])
    r['gm'] = chosen
json.dump(R, open(out, 'w'), indent=1, default=float)
import collections
print(len(R), 'targets;', n_set, 'pure-tone matches set aside;', collections.Counter(r['kind'] for r in R.values()))
print(collections.Counter(r['gm']['basis'].split(' in ')[0].split(':')[0].split(' (')[0] if r['gm'] else '-' for r in R.values()))
