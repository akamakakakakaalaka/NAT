"""BEST_MATCH.md from best_match.json: for each Schiøler sample, the best-quality version found and its GM/GS slot.
usage: python3 build_best_match.py <best_match.json> <out_dir>"""
import json, sys, os, collections
R = json.load(open(sys.argv[1])); OUT = sys.argv[2]
MA = {}
if os.path.exists('../sf/meta/all_sf2.json'):
    MA = {str(a['id']): a['name'].strip() for a in json.load(open('../sf/meta/all_sf2.json'))}


def font_name(f):
    if f.startswith('ma:'): return f"musical-artifacts #{f[3:]} \u201c{MA.get(f[3:], '?')}\u201d"
    if f.startswith('hf:'): return 'Hugging Face ' + f[3:]
    if f.startswith('ia:'):
        p = f[3:].split('/'); return f"Internet Archive {p[0]} / {p[-1]}"
    return {"Bill90's SoundFont.sf2": "Bill90's SoundFont", 'ColomboGMGS2.sf2': 'ColomboGMGS2 v11.6'}.get(f, f)


def esc(s): return str(s).replace('|', '\\|')


def slot_txt(sl):
    if not sl: return '—'
    if sl['type'] == 'drum':
        return f"drums: GS kit {sl['kit_program']} {sl['kit']}, note {sl['note']} {sl['note_name']}".rstrip()
    b = f", GS bank {sl['gs_bank']} (\u201c{sl['preset']}\u201d)" if sl['gs_bank'] else ''
    return f"program {sl['program'] + 1} {sl['program_name']}{b}"


def q_txt(q): return f"{q['rate']} Hz, {q['bits']:.0f}-bit, content to {q['bandwidth_hz'] / 1000:.1f} kHz"


rows = sorted(R.values(), key=lambda r: r['target'])
cnt = collections.Counter(r['kind'] for r in rows)
NF = NS = 0
if os.path.exists('../sf/all/done.jsonl'):
    for ln in open('../sf/all/done.jsonl'):
        for f in json.loads(ln).get('files') or []:
            if isinstance(f, dict) and f.get('samples'): NF += 1; NS += f['samples']
ALL = len(rows) > 100
scope = ('For every recording in Martin Schi\u00f8ler\u2019s GAX games (the 1,433 sample clusters across his 86 games, plus the six'
         ' sub-recordings split off groups 6, 10, 22, 40, 43 and 71; groups G0000\u2013G0080 are the 81 most shared)'
         if ALL else 'For each of the 81 most-shared sample groups in Martin Schi\u00f8ler\u2019s GAX games (plus the six sub-recordings split'
         ' off groups 6, 10, 22, 40, 43 and 71)')
L = ['# Best available version of each shared sample, with its GM/GS slot', '',
     scope + ': the best-quality version of the sound found, and the General MIDI / Roland GS slot it belongs in. The game',
     'copies are 8363 Hz, 8-bit.', '',
     '## How the version was chosen', '',
     'In this order of preference:', '',
     '1. **Same recording**: a font sample the deep comparator judged identical to the game sample or the same recording,',
     '   at a higher sample rate or bit depth than the game copy and with no less real bandwidth. Not counted: matches on pure-tone evidence alone (a',
     '   synthetic sine passes those too; they are listed apart), fonts ripped from Schi\u00f8ler\u2019s own games, and FM',
     '   renders. Among several copies the best covers the whole sound, then has the highest bit depth, real bandwidth',
     '   (highest 1/3-octave band within 60 dB of the loudest) and sample rate.',
     '2. **Probably same recording**: the same, for matches rated \u201cprobably same\u201d (detail \u2265 0.75).',
     '3. **Recreation**: for a steady synthetic wave (an unnamed \u201cWave\u201d or synth label, periodic to \u2265 0.97), a',
     '   clean additive resynthesis of the game copy at 44.1 kHz, 16-bit: the level and phase of every harmonic, frame by',
     '   frame, without the 8-bit noise; continued above the copy\u2019s 4.2 kHz limit when its harmonics follow a classic',
     '   waveform law (saw, square, triangle...).',
     f"4. **Similar sound**: the closest sample among every sample of every freely distributed SoundFont scanned"
     + (f" ({NF:,} fonts, {NS:,} samples before removing duplicates" if NS else '') + (')' if NS else '') + ': Hugging Face,',
     '   musical-artifacts.com, Internet Archive and the two GS reference fonts (Bill90\u2019s SoundFont, ColomboGMGS2).',
     '   Distance is by spectrum (1/6-octave bands, 60\u20133,800 Hz, attack and body) and level envelope, each candidate played',
     '   at the game sample\u2019s pitch (drums and noises over \u00b12 octaves). Preference: a sample of the named instrument',
     '   (played as it in a GM-layout font, or named as it) at clearly better quality than the game copy (\u2265 2 more bits and',
     '   real bandwidth \u2265 1.25\u00d7, or \u2265 2\u00d7 the rate without a resampled band edge); then any better-quality sample; then',
     '   any sample. Within 0.25 dB the better-quality sample goes first. The figure is the mean level difference in dB',
     '   (lower is closer). A stand-in, not the same recording.',
     '',
     'Excluded throughout: dumps or recordings of commercial synth hardware and sample libraries, FM-rendered fonts (their',
     'PCM samples count), and fonts ripped from Schi\u00f8ler\u2019s own games. Identical samples are counted once.', '',
     '## How the GM/GS slot was chosen', '',
     '1. A GS font that holds the same recording decides: the program, bank or drum kit and note it plays that sample in.',
     '2. Otherwise the instrument the label names, keeping the closest sample\u2019s GS bank or kit when it is that instrument.',
     '3. Otherwise a GS font that probably holds the recording.',
     '4. Otherwise the closest sound in the two GS fonts (\u201cby sound only\u201d; for unnamed waves this is a suggestion, not an',
     '   identification). The slot always comes from a GS font, because only they number their sounds as GS.', '',
     'Programs are numbered 1\u2013128 as on a GM module. GS bank is CC#0 (0 = the capital tone; other banks as the GS font',
     'numbers its variations). Drums are on channel 10: the kit is the program (0 STANDARD, 8 ROOM, 16 POWER, 24 ELECTRONIC,',
     '25 TR-808, 32 JAZZ, 40 BRUSH, 48 ORCHESTRA, 49 ETHNIC, 56 SFX, 127 CM-64/32L), the note is the key; notes in SFX,',
     'ETHNIC and similar kits carry the sample\u2019s own name.', '',
     f"Result: {cnt['same recording']} same recording at higher quality, {cnt['probably same recording']} probably same,"
     f" {cnt['recreation']} recreations, {cnt['similar sound']} similar sound only.", '',
     '| # | Sample | Games | Best version | Font / sample | Quality | GM/GS slot | Slot from |', '|---|---|---|---|---|---|---|---|']
for r in rows:
    b = r['best']; g = r['gm']
    if b and r['kind'] == 'recreation':
        fs = f"resynthesized from the game copy (periodicity {b['harmonicity']})"; extra = ''; q = '44100 Hz, 16-bit'
    elif b:
        fs = f"{esc(font_name(b['font']))} / \u201c{esc(b['sample'])}\u201d"
        extra = f" ({b['distance_db']} dB)" if r['kind'] == 'similar sound' else ''
        q = q_txt(b['quality'])
    else: fs, extra, q = '—', '', '—'
    sl = slot_txt(g['slot']) if g else '—'
    basis = g['basis'].replace("Bill90's SoundFont.sf2", "Bill90's").replace('ColomboGMGS2.sf2', 'Colombo') if g else '—'
    if g and g['sample'] and g['sample'] != (b or {}).get('sample') and 'label names' not in basis: basis += f" (\u201c{esc(g['sample'])}\u201d)"
    L.append(f"| {r['group'] if r['target'] >= 1433 else r['target']} | {esc(r['label'])} | {r['games'] or ''} | {r['kind']}{extra} | {fs} | {q} | {esc(sl)} | {esc(basis)} |")
RU = ['# Runners-up for each sample', '', 'Companion to BEST_MATCH.md. Other same-recording copies (best first), matches on pure-tone'
      ' evidence only, and the next most similar sounds, for choosing by ear.', '']
if ALL: L += ['', 'Runners-up (other copies and the next most similar sounds) are in [BEST_MATCH_RUNNERS_UP.md](BEST_MATCH_RUNNERS_UP.md).']
else: L += ['', '## Runners-up', '']; RU = L
for r in rows:
    parts = []
    if len(r['same_recording']) > 1:
        parts.append('same recording also in: ' + '; '.join(f"{esc(font_name(c['font']))} \u201c{esc(c['sample'])}\u201d ({c['quality']['rate']} Hz, {c['quality']['bits']:.0f}-bit)" for c in r['same_recording'][1:5]))
    if r['probably_same'] and r['kind'] != 'probably same recording':
        parts.append('probably same: ' + '; '.join(f"{esc(font_name(c['font']))} \u201c{esc(c['sample'])}\u201d" for c in r['probably_same'][:3]))
    if r.get('pure_tone_only'):
        parts.append('pure-tone evidence only: ' + '; '.join(f"{esc(font_name(c['font']))} \u201c{esc(c['sample'])}\u201d" for c in r['pure_tone_only'][:3]))
    sims = [s for s in r['similar'] if not (r['best'] and s['sample'] == r['best'].get('sample'))][:3]
    if sims:
        parts.append('similar: ' + '; '.join(f"{esc(font_name(s['font']))} \u201c{esc(s['sample'])}\u201d {s['distance_db']} dB" + (f" \u2192 {esc(slot_txt(s['slot']))}" if s.get('slot') else '') for s in sims))
    if parts: RU.append(f"- **{r['label']}** ({r['group']}): " + ' \u2014 '.join(parts))
NOTE = ['', 'No audio is published here; the SoundFonts are named so they can be fetched from their own pages.', '']
L += NOTE
open(os.path.join(OUT, 'BEST_MATCH.md'), 'w').write('\n'.join(L))
if RU is not L: open(os.path.join(OUT, 'BEST_MATCH_RUNNERS_UP.md'), 'w').write('\n'.join(RU + NOTE))
CAP = dict(same_recording=8, probably_same=5, pure_tone_only=5, similar=5, similar_gs=3)
DROP = ('uses', 'file', 'uid', 'gens', 'src')
def slim_c(c): return {a: b for a, b in c.items() if a not in DROP} if isinstance(c, dict) else c
slim = {k: {kk: ([slim_c(c) for c in v[kk][:CAP[kk]]] if kk in CAP else slim_c(v[kk]) if kk == 'best' else v[kk])
            for kk in ('target', 'label', 'group', 'games', 'pitched', 'f0_hz', 'drum', 'target_quality', 'kind', 'best', 'gm',
                       'same_recording', 'probably_same', 'pure_tone_only', 'similar', 'similar_gs') if kk in v} for k, v in R.items()}
with open(os.path.join(OUT, 'best_match.json'), 'w') as fo:   # one line per sample
    fo.write('{\n' + ',\n'.join(f'{json.dumps(k)}: {json.dumps(v, ensure_ascii=False, default=float)}' for k, v in slim.items()) + '\n}\n')
print('wrote', len(rows), 'rows', dict(cnt))
