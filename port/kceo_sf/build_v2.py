"""Build KCEO GM v2 from match.py's map.
  - every GM / GS / XG melodic slot: the sounds match.py chose, split low / mid / high where it found the same kind of
    sound at different pitches, each sample at its true pitch, with the envelope the games give that sound
    (usage.py: hold, dB-linear decay to a sustain level, and the release measured after key-off), the GBA mixer's
    low-pass for its game, and layers for detuned / octave / combination variations;
  - every drum kit key: its hit, at the pitch the games play it (tuned per key for tom / conga / ... families), one-shot,
    hats choking each other;
  - per-game exact banks (101+, at each instrument's best GM program) and per-game kits (bank 128, programs 101+) with the
    games' own balance and envelopes, for the game MIDIs.
usage: build_v2.py <work dir> <map.json> <out dir>"""
import sys, os, json, math, collections, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import sf2, instruments, presets
from build_sf2 import MIXER, GAMES_ORDER

FPS = 59.7275
SKIP = {'International Superstar Soccer'}
GAME_BANK0 = 101
GAMES = [g for g in GAMES_ORDER if g not in SKIP]
ABBR = {'J-League Pocket': 'JLP1', 'J-League Pocket 2': 'JLP2', 'International Superstar Soccer Advance': 'ISSA', 'Pawa Poke Dash': 'Dash',
        'Power Pro Kun Pocket 1&2': 'PP12', 'Power Pro Kun Pocket 3': 'PP3', 'Power Pro Kun Pocket 4': 'PP4', 'Power Pro Kun Pocket 5': 'PP5',
        'Power Pro Kun Pocket 6': 'PP6', 'Power Pro Kun Pocket 7': 'PP7'}


def tc_frames(frames): return sf2.timecents(max(frames, 0.5) / FPS)


def lowpass(game):
    hz = 0.45 * MIXER.get(game, (21024, 7))[0]
    return int(min(13500, round(1200 * math.log2(hz / 8.176))))


def env_from_usage(u, kind, gm=False):
    """the games' envelope as SoundFont generators (FluidSynth's decay / release run over 96 dB)"""
    g = {}
    e = (u or {}).get('envelope') or {}
    if kind == 'pcm':
        if e.get('decay', 0) > 0.05 and e.get('sustain', 0) < -1.0:
            g['holdVolEnv'] = tc_frames(e['hold'])
            g['decayVolEnv'] = tc_frames(96.0 / e['decay'])
            g['sustainVolEnv'] = int(round(min(960, -10 * e['sustain'])))
        tail = (u or {}).get('tail_frames')
        R = e.get('release') or 0
        if tail is not None and tail > 6 and R > 0.05: rel = 96.0 / R / FPS          # it really rings on after key-off
        else: rel = max(2.0, tail or 2.0) / FPS                                        # cut within a few frames
        g['releaseVolEnv'] = sf2.timecents(min(2.5, max(0.06 if gm else 0.03, rel)))
    else:
        if e.get('decay', 0) > 0.05 and e.get('sustain', 0) < -1.0:
            g['holdVolEnv'] = tc_frames(e['hold']); g['decayVolEnv'] = tc_frames(96.0 / e['decay'])
            g['sustainVolEnv'] = int(round(min(960, -10 * e['sustain'])))
        g['releaseVolEnv'] = sf2.timecents(0.05 if gm else 0.02)
    return g


class Bank:
    """SF2 samples made once per sound / PSG voice"""
    def __init__(self, W, pool):
        self.cat = json.load(open(os.path.join(W, 'cat', 'catalogue.json'))); self.U = json.load(open(os.path.join(W, 'usage.json')))
        self.W = W; self.pool = pool; self.samples = {}; self.rms = {}

    def pcm_sample(self, key):
        if key in self.samples: return self.samples[key]
        e = self.cat['pcm'][key]; pcm8 = np.load(os.path.join(self.W, 'cat', 'pcm', e['file']))
        root = e['root']; R = int(round(root)); corr = int(round(-(root - R) * 100))
        loop = (e['loop_start'], len(pcm8)) if e['looped'] and e['loop_start'] < len(pcm8) - 4 else None
        nm = f"{ABBR.get(e['game'], 'G')}{key.split(':')[1][-5:]}"
        s = sf2.Sample(nm, pcm8.astype(np.int16) * 256, int(round(e['rate'])), min(127, max(0, R)), corr, loop)
        x = pcm8.astype(float) / 128; x = x - x.mean()
        n = int(0.4 * e['rate'])
        if loop and len(x) < n: x = np.concatenate([x] + [x[e['loop_start']:]] * (n // max(1, len(x) - e['loop_start']) + 1))
        self.rms[key] = 20 * math.log10(np.sqrt(np.mean(x[:n] ** 2)) + 1e-6)
        self.samples[key] = s
        return s

    def psg_sample(self, sid):
        if sid in self.samples: return self.samples[sid]
        p = self.pool[sid]
        if p['kind'] == 'pulse': s = instruments.pulse_sample(int(p['key']), f'pulse{p["key"]}')
        elif p['kind'] == 'wave': s = instruments.wave_sample(p['key'], f'wave{sid[-1]}')
        else: s = instruments.noise_sample(int(p['key'], 16), f'noise{p["key"]}')
        self.samples[sid] = s; self.rms[sid] = 20 * math.log10(instruments.PSG_AMP * 0.7)
        return s

    def sound(self, sid):
        p = self.pool[sid]
        return self.pcm_sample(p['key']) if p['kind'] == 'pcm' else self.psg_sample(sid)


def main(W, mp, out):
    os.makedirs(out, exist_ok=True)
    M = json.load(open(mp)); pool = M['pool']; B = Bank(W, pool)
    presets_out = []; inst_cache = {}
    # loudness target for the GM / GS / XG slots: the quieter quarter of the PCM sounds in use
    used = {z['sound'] for v in M['melodic'].values() for z in v.get('zones', [])}
    for sid in used: B.sound(sid)
    target = float(np.percentile([B.rms[pool[s]['key'] if pool[s]['kind'] == 'pcm' else s] for s in used], 25))

    def zone_gens(sid, gm=True, extra=None):
        p = pool[sid]
        if p['kind'] == 'pcm':
            u = B.U.get(p['key']); g = env_from_usage(u, 'pcm', gm); g['initialFilterFc'] = lowpass(B.cat['pcm'][p['key']]['game'])
            lv = B.rms[p['key']]
        else:
            g = env_from_usage(None, p['kind'], gm); lv = B.rms[sid]
        if gm and lv > target: g['initialAttenuation'] = int(min(400, round((lv - target) * 10)))
        if extra: g.update(extra)
        return g

    # ---------------- melodic GM / GS / XG slots
    for k, v in M['melodic'].items():
        if v.get('kit') or not v.get('zones'): continue
        bank, prog = map(int, k.split(':'))
        sig = json.dumps([v['zones'], v['layers']], sort_keys=True)
        if sig not in inst_cache:
            zones = []
            for z in v['zones']:
                s = B.sound(z['sound']); zones.append(sf2.Zone(s, z['lo'], z['hi'], zone_gens(z['sound'])))
            for l in v['layers']:
                if l['of'] == 'main':
                    for z in v['zones']:
                        s = B.sound(z['sound']); g = zone_gens(z['sound'])
                        if 'tune_cents' in l: g['fineTune'] = l['tune_cents']; g['pan'] = l.get('pan', 0) * 10; zones[-len(v['zones'])].gens['pan'] = -l.get('pan', 0) * 10
                        if 'tune_semis' in l: g['coarseTune'] = l['tune_semis']
                        g['initialAttenuation'] = g.get('initialAttenuation', 0) + int(-l['gain_db'] * 10)
                        zones.append(sf2.Zone(s, z['lo'], z['hi'], g))
                elif l.get('sound'):
                    s = B.sound(l['sound']); g = zone_gens(l['sound']); g['initialAttenuation'] = g.get('initialAttenuation', 0) + int(-l['gain_db'] * 10)
                    zones.append(sf2.Zone(s, 0, 127, g))
            inst_cache[sig] = sf2.Instrument(v['name'][:20], zones)
        presets_out.append(sf2.Preset(v['name'][:20], bank, prog, [(inst_cache[sig], 0, 127, {})]))

    # ---------------- drum kits
    def kit_instrument(name, keys, gm=True):
        zones = []
        for note, x in sorted(keys.items(), key=lambda kv: int(kv[0])):
            note = int(note); sid = x['sound']; p = pool[sid]; s = B.sound(sid)
            if p['kind'] == 'pcm':
                natural = (p['med'] - p['root']) if p['pitched'] else 0.0       # the pitch the games play it at
            else: natural = 0.0
            shift = x.get('tune', 0) + natural
            root_key = int(round(note - shift)); fine = int(round(-((note - shift) - root_key) * 100))
            g = zone_gens(sid, gm)
            g.pop('holdVolEnv', None); g.pop('decayVolEnv', None); g.pop('sustainVolEnv', None)
            g['overridingRootKey'] = max(0, min(127, root_key))
            if fine: g['fineTune'] = fine
            g['releaseVolEnv'] = sf2.timecents(0.08 if x.get('exclusive') == 1 and note == 42 else 1.5)
            if p['kind'] == 'noise':                       # a PSG noise hit: its hardware decay, short
                g['decayVolEnv'] = sf2.timecents(0.12 if note in (42, 44) else 0.35); g['sustainVolEnv'] = 960
            if x.get('exclusive'): g['exclusiveClass'] = x['exclusive']
            zones.append(sf2.Zone(s, note, note, g))
        return sf2.Instrument(name[:20], zones)
    for k, v in M['kits'].items():
        bank, prog = map(int, k.split(':'))
        presets_out.append(sf2.Preset(v['name'][:20], bank, prog, [(kit_instrument(v['name'], v['keys']), 0, 127, {})]))

    # ---------------- per-game exact banks and kits (the game MIDIs)
    taken = {(int(k.split(':')[0]), int(k.split(':')[1])) for k in M['melodic']} | {(128, int(k.split(':')[1])) for k in M['kits'] if k.startswith('128:')}
    used_bp = collections.defaultdict(set)
    for b, p in taken: used_bp[p].add(b)
    game_meta = {}
    G = M['game']
    def free_slot(p):
        for q in sorted(range(128), key=lambda q: (q // 8 != p // 8, abs(q - p))):
            for b in range(GAME_BANK0, 125):
                if b not in used_bp[q]: used_bp[q].add(b); return b, q
        raise RuntimeError('no free slot')
    cat = B.cat
    order = sorted(G.items(), key=lambda kv: (GAMES.index(kv[0].split(':')[0]) if kv[0].split(':')[0] in GAMES else 99, kv[0]))
    kit_keys = collections.defaultdict(dict)                 # game -> note -> (instrument key, gens info)
    for key, g in order:
        game, k = key.split(':', 1)
        if game in SKIP: continue
        if key in cat['pcm']:
            e = cat['pcm'][key]; s = B.pcm_sample(key); u = B.U.get(key)
            if g['hit']:
                kit_keys[game][key] = ('pcm', g); continue
            gens = env_from_usage(u, 'pcm', False); gens['initialFilterFc'] = lowpass(game)
            inst = sf2.Instrument(f"{ABBR[game]} {k[-6:]}", [sf2.Zone(s, 0, 127, gens)])
            b, p = free_slot(g['program'])
            presets_out.append(sf2.Preset(f"{ABBR[game]} {k[-6:]}", b, p, [(inst, 0, 127, {})]))
            game_meta[key] = dict(bank=b, program=p, label=g['label'], root=e['root'])
        else:
            kind = 'pulse' if key in cat['pulse'] else 'wave' if key in cat['wave'] else 'noise'
            e = cat[kind][key]; u = B.U.get(key)
            if kind == 'noise':
                kit_keys[game][key] = ('noise', g); continue
            inst, smp = instruments.psg_instrument(kind, k, e, f"{ABBR[game]} {kind[:2]}{k}"[:20])
            zg = env_from_usage(u, kind, False)
            if kind == 'pulse': zg.update(instruments.hw_env(k[1:], e.get('vol_med', 15)))
            inst.zones[0].gens.update(zg)
            b, p = free_slot(g['program'])
            presets_out.append(sf2.Preset(f"{ABBR[game]} {kind[:2]}{k}"[:20], b, p, [(inst, 0, 127, {})]))
            game_meta[key] = dict(bank=b, program=p, label=g['label'])
    # per-game kits: each hit on the GM key that suits it (by label), conflicts move to the next-best free key
    for gi, game in enumerate(GAMES):
        hits = kit_keys.get(game)
        if not hits: continue
        notes = {}; zones = []
        stdd = {n: presets.describe_key('Standard', n) for n in range(27, 88)}
        for key, (kind, g) in sorted(hits.items(), key=lambda kv: -(cat['pcm'][kv[0]]['notes'] if kv[1][0] == 'pcm' else cat['noise'][kv[0]]['notes'])):
            if kind == 'pcm':
                sid = g['sound']; p = pool.get(sid)
                labs = [p['label']] + p['alt'] if p else [g['label']]
            else:
                labs = ['noise_psg', 'hat_closed' if (int(key.split(':')[1][:2], 16) >> 4) <= 2 else 'snare_e']
            rank = []
            for n, d in stdd.items():
                hit_t = [i for i, t in enumerate(d['tags']) if t in labs]
                if hit_t: rank.append((hit_t[0] + 0.5 * (labs.index(d['tags'][hit_t[0]]) if d['tags'][hit_t[0]] in labs else 3), n))
            rank.sort()
            pref = ([g['drum_key']] if g.get('drum_key') else []) + [n for _, n in rank] + list(range(27, 88))
            n = next((n for n in pref if n not in notes), None)
            if n is None: continue
            notes[n] = key
            if kind == 'pcm':
                s = B.pcm_sample(key); e = cat['pcm'][key]
                gens = env_from_usage(B.U.get(key), 'pcm', False); gens['initialFilterFc'] = lowpass(game)
                gens['overridingRootKey'] = n; gens['releaseVolEnv'] = sf2.timecents(1.0)
                for x in ('holdVolEnv', 'decayVolEnv', 'sustainVolEnv'): gens.pop(x, None)
            else:
                s = instruments.noise_sample(int(key.split(':')[1][:2], 16), f"{ABBR[game]}n{key.split(':')[1]}"[:20])
                gens = dict(instruments.hw_env(key.split(':')[1][2:], cat['noise'][key].get('vol_med', 15)))
                gens['overridingRootKey'] = n; gens.setdefault('releaseVolEnv', sf2.timecents(0.03))
            if n in (42, 44, 46): gens['exclusiveClass'] = 1
            zones.append(sf2.Zone(s, n, n, gens))
            game_meta[key] = dict(bank=128, program=GAME_BANK0 + gi, drum_key=n, label=g['label'])
        presets_out.append(sf2.Preset(f'{ABBR[game]} kit', 128, GAME_BANK0 + gi, [(sf2.Instrument(f'{ABBR[game]} kit', zones), 0, 127, {})]))
    path = os.path.join(out, 'KCEO_GM_v2.sf2')
    ns, ni, npre = sf2.write(path, presets_out, 'KCEO GM v2',
                              {'ICMT': 'Instruments of the KCE Osaka MP2000-variant GBA games (ISS 1 excluded), each GM / GS / XG preset and drum key '
                                       'matched to its description; true sample pitches; the games\' own envelopes. Banks 101+: each game\'s exact instruments; '
                                       'bank 128 programs 101+: each game\'s kit.'})
    json.dump(dict(game=game_meta, target_rms_db=target), open(os.path.join(out, 'KCEO_GM_v2.json'), 'w'), indent=1)
    print('wrote', path, os.path.getsize(path) // 1024, 'KB:', ns, 'samples', ni, 'instruments', npre, 'presets')


if __name__ == '__main__':
    main(*sys.argv[1:4])
