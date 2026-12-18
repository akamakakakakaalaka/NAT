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
L = ['# Best available version of each shared sample, with its GM/GS slot', '',
     'For each of the 81 most-shared sample groups in Martin Schi\u00f8ler\u2019s GAX games (plus the six sub-recordings split',
     'off groups 6, 10, 22, 40, 43 and 71): the best-quality version of the sound found, and the General MIDI / Roland GS',
     'slot it belongs in. The game copies are 8363 Hz, 8-bit.', '',
     '## How the version was chosen', '',
     'In this order of preference:', '',
     '1. **Same recording**: a font sample the deep comparator judged identical to the game sample or the same recording,',
     '   at a higher sample rate or bit depth than the game copy. Not counted: matches on pure-tone evidence alone (groups',
     '   48, 67 and 79, where a synthetic sine also passes, have none), fonts ripped from Schi\u00f8ler\u2019s own games, and FM',
     '   renders. Among several copies the best covers the whole sound, then has the highest bit depth, real bandwidth',
     '   (highest 1/3-octave band within 60 dB of the loudest) and sample rate. Sources: the SoundFont scans (Hugging Face,',
     '   musical-artifacts.com, Internet Archive) and every sample of the two GS reference fonts (Bill90\u2019s SoundFont,',
     '   ColomboGMGS2).',
     '2. **Probably same recording**: the same, for matches rated \u201cprobably same\u201d (detail \u2265 0.75).',
     '3. **Recreation**: for a steady synthetic wave (an unnamed \u201cWave\u201d or synth label, periodic to \u2265 0.97), a',
     '   clean additive resynthesis of the game copy at 44.1 kHz, 16-bit: the level and phase of every harmonic, frame by',
     '   frame, without the 8-bit noise; continued above the copy\u2019s 4.2 kHz limit when its harmonics follow a classic',
     '   waveform law (saw, square, triangle...).',
     '4. **Similar sound**: the closest of the 4,470 samples of the two GS fonts, by spectrum (1/6-octave bands, 60\u20133,800',
     '   Hz, attack and body) and level envelope, each candidate played at the game sample\u2019s pitch (drums and noises over',
     '   \u00b12 octaves). Where the label names an instrument, only samples the GS fonts play as that instrument are',
     '   considered. The figure is the mean level difference in dB (lower is closer). A stand-in, not the same recording.', '',
     '## How the GM/GS slot was chosen', '',
     '1. A GS font that holds the same recording decides: the program, bank or drum kit and note it plays that sample in.',
     '2. Otherwise the instrument the label names, keeping the closest sample\u2019s GS bank or kit when it is that instrument.',
     '3. Otherwise a GS font that probably holds the recording.',
     '4. Otherwise the closest sound (\u201cby sound only\u201d; for unnamed waves this is a suggestion, not an identification).', '',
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
L += ['', '## Runners-up', '',
      'Other same-recording copies (best first) and the next most similar GS-font sounds, for choosing by ear.', '']
for r in rows:
    parts = []
    if len(r['same_recording']) > 1:
        parts.append('same recording also in: ' + '; '.join(f"{esc(font_name(c['font']))} \u201c{esc(c['sample'])}\u201d ({c['quality']['rate']} Hz, {c['quality']['bits']:.0f}-bit)" for c in r['same_recording'][1:5]))
    if r['probably_same'] and r['kind'] != 'probably same recording':
        parts.append('probably same: ' + '; '.join(f"{esc(font_name(c['font']))} \u201c{esc(c['sample'])}\u201d" for c in r['probably_same'][:3]))
    sims = [s for s in r['similar'] if not (r['best'] and s['sample'] == r['best'].get('sample'))][:3]
    if sims:
        parts.append('similar: ' + '; '.join(f"{esc(font_name(s['font']))} \u201c{esc(s['sample'])}\u201d {s['distance_db']} dB \u2192 {esc(slot_txt(s['slot']))}" for s in sims))
    if parts: L.append(f"- **{r['label']}** ({r['group']}): " + ' \u2014 '.join(parts))
L += ['', 'No audio is published here; the SoundFonts are named so they can be fetched from their own pages.', '']
open(os.path.join(OUT, 'BEST_MATCH.md'), 'w').write('\n'.join(L))
slim = {k: {kk: v[kk] for kk in ('target', 'label', 'group', 'games', 'pitched', 'f0_hz', 'drum', 'target_quality', 'kind', 'best', 'gm',
                                  'same_recording', 'probably_same', 'similar')} for k, v in R.items()}
json.dump(slim, open(os.path.join(OUT, 'best_match.json'), 'w'), indent=1, ensure_ascii=False)
print('wrote', len(rows), 'rows', dict(cnt))
