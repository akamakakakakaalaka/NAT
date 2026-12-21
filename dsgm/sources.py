"""Where every preset and drum key of the built soundfont comes from: a Markdown listing (per-game summary, bank 0,
GS variations, drum kits key by key) and a CSV with one row per preset / drum key.
usage: sources.py <provenance.json> <shortlist_final.json> <font.sf2> <alt dir> <out.md> <out.csv>"""
import sys, os, json, csv, glob, collections, re

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'port', 'kceo_sf'))
import sf2  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gm  # noqa: E402

ALT_HOW = {'trace': 'traced from the sound channels (emulator)', 'xm': 'XM module instrument', 'dse': 'Procyon SWDL bank'}


def upload_name(f):
    return re.sub(r'^[0-9a-f]{8}-', '', f).rsplit('.', 1)[0].replace('_', ' ')


def ds_ref(d, alt):
    if d['game'] in alt:
        s = f"{alt[d['game']]} · instr. {d['ds_program']}"
    else:
        s = f"SDAT bank {d['sdat_bank']} · prg {d['ds_program']}"
    if d.get('ds_key') is not None: s += f" · key {d['ds_key']}"
    return s


def notes(d):
    n = []
    r = d.get('replaced') or ''
    if "the Standard kit's" in r:
        why = '; '.join(x for x in r.split('; ') if 'Standard kit' not in x)
        n.append(f"the Standard kit's sound: this kit's own sounded off ({why})")
    elif r: n.append(f"swapped in: the first pick sounded off ({r})")
    if d.get('attenuated_db'): n.append(f"{d['attenuated_db']:g} dB quieter to sit in the kit")
    if d.get('shortened_to_s'): n.append(f"faded out after about {d['shortened_to_s']:g} s")
    for r in d.get('retuned') or []:
        if r['octaves']: n.append(f"zone {r['zone']} root moved {r['octaves']:+d} oct")
        if abs(r['cents']) >= 5: n.append(f"zone {r['zone']} tuned {r['cents']:+d} c")
    hs = d.get('human_source') or []
    if hs: n.append(f"same sample as “{hs[0][1]}” in {upload_name(hs[0][0])}")
    elif d.get('human') is True: n.append('drum role from an uploaded DS soundfont')
    return '; '.join(n)


def main(prov_p, sl_p, sf_p, alt_dir, md_p, csv_p):
    L = json.load(open(prov_p)); SL = json.load(open(sl_p))
    names = {(b, p): n for n, b, p in sf2.Reader(sf_p).presets()}
    alt_paths = {}
    for p in glob.glob(os.path.join(alt_dir, '*', 'alt.json')):
        m = json.load(open(p)); alt_paths[m['path']] = ALT_HOW.get(m.get('source'), m.get('source'))
    entry = {e['game']: e for e in SL}; place = {'second': ' (2nd game)', 'third': ' (3rd game)'}
    alt = {g: alt_paths[e['path']] for g, e in entry.items() if e.get('path') in alt_paths}
    by_game = collections.defaultdict(list)
    for d in L: by_game[d['game']].append(d)

    rows = []
    for d in L:
        b, p = d['bank'], d['program']
        if b == 128:
            kind, nm = 'drum key', d.get('name') or ''
        else:
            kind = 'GM' if b == 0 else 'GS variation'
            nm = gm.GM[p] if b == 0 else (d.get('name') or names.get((b, p), ''))
        e = entry.get(d['game'], {})
        rows.append(dict(kind=kind, bank=b, program=p, key=d.get('key', ''), kit=names.get((b, p), '') if b == 128 else '',
                         preset=nm, role=d.get('role', ''), game=d['game'], set=os.path.basename(e.get('path', '')),
                         source=ds_ref(d, alt), notes=notes(d)))
    with open(csv_p, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

    out = ['# Astro Bot DS soundfont: source game of every preset', '',
           f'{sum(1 for d in L if d["bank"] != 128)} melodic presets and {sum(1 for d in L if d["bank"] == 128)} drum keys '
           f'(8 kits × 61 keys) from {len(by_game)} games. "Source" is the instrument inside the game: SDAT bank and '
           'program (and key, for a drum), or for the games without an SDAT, how the instrument was extracted. '
           'The same rows are in the CSV next to this file.', '',
           '## By game', '',
           '| Game | 2SF set | Picked for Astro Bot DS track | Its track | GM | GS var. | Drum keys | GM programs |',
           '|---|---|---|---|---|---|---|---|']
    order = sorted(by_game, key=lambda g: (-len(by_game[g]), g))
    for g in order + [e['game'] for e in SL if e['game'] not in by_game]:
        ds = by_game.get(g, []); e = entry.get(g, {})
        gmp = sorted(d['program'] for d in ds if d['bank'] == 0)
        out.append(f"| **{g}** | {os.path.basename(e.get('path', '')).rsplit('.', 1)[0]} | {e.get('astro_track', '')}{place.get(e.get('role'), '')} | "
                   f"{e.get('track', '')} | {len(gmp)} | {sum(1 for d in ds if d['bank'] not in (0, 128))} | "
                   f"{sum(1 for d in ds if d['bank'] == 128)} | {', '.join(f'{p} {gm.GM[p]}' for p in gmp) or '—'} |")
    out += ['', '## Bank 0: General MIDI', '', '| Prg | Preset | Game | Source | Notes |', '|---|---|---|---|---|']
    for r in sorted((r for r in rows if r['kind'] == 'GM'), key=lambda r: r['program']):
        out.append(f"| {r['program']} | {r['preset']} | {r['game']} | {r['source']} | {r['notes']} |")
    out += ['', '## GS variation tones', '', '| Bank:Prg | Preset | Game | Source | Notes |', '|---|---|---|---|---|']
    for r in sorted((r for r in rows if r['kind'] == 'GS variation'), key=lambda r: (r['program'], r['bank'])):
        out.append(f"| {r['bank']}:{r['program']} | {r['preset']} | {r['game']} | {r['source']} | {r['notes']} |")
    out += ['', '## Drum kits (bank 128)']
    for kp in sorted({r['program'] for r in rows if r['kind'] == 'drum key'}):
        kr = sorted((r for r in rows if r['kind'] == 'drum key' and r['program'] == kp), key=lambda r: r['key'])
        cnt = collections.Counter(r['game'] for r in kr)
        out += ['', f"### {kp}: {kr[0]['kit']}", '',
                'Games: ' + ', '.join(f'{g} ({n})' for g, n in cnt.most_common()), '',
                '| Key | Drum | Game | Source | Notes |', '|---|---|---|---|---|']
        for r in kr:
            out.append(f"| {r['key']} | {r['preset']} | {r['game']} | {r['source']} | {r['notes']} |")
    open(md_p, 'w').write('\n'.join(out) + '\n')
    print('wrote', md_p, csv_p, len(rows), 'rows,', len(by_game), 'games')


if __name__ == '__main__':
    main(*sys.argv[1:7])
