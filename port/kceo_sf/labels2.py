"""Second labelling pass: what each unique sound is, from its physical descriptors (descriptors.py, at the pitch it
is heard at) and how the games use it (labels_auto.json: roles, register, chords, note lengths, vibrato).
Hand corrections in labels_review.json ({sound: label or {label, alt, note}}) override the rules.
Output labels.json: {sound: {label, alt: [...], family, why, conf}} and labels2_table.txt grouped by label.
usage: labels2.py <labels_auto.json> <descriptors.json> <labels_review.json|-> <out dir>"""
import sys, os, json, collections

FAMILY = {}
for fam, labs in {
    'drum': 'kick taiko tom tom_low tom_high timpani snare snare_e clap rim sticks click hat_closed hat_open hat_pedal cymbal_crash '
            'cymbal_ride cymbal_splash cymbal_china tambourine shaker cabasa woodblock claves cowbell agogo triangle bongo conga timbale '
            'castanets guiro vibraslap whistle_ref synth_perc',
    'voice_sfx': 'crowd applause voice_clip voice_shout sfx_misc sfx_impact sfx_swoosh sfx_pitched sfx_bird sfx_engine sfx_wind silence orch_hit',
    'keys': 'piano epiano harpsichord clav',
    'mallet': 'marimba xylophone vibraphone glockenspiel celesta bell musicbox kalimba steeldrum chime mallet_soft mallet_bright',
    'pluck': 'guitar_nylon guitar_steel guitar_clean guitar_muted guitar_dist harp pizzicato koto banjo shamisen',
    'bass': 'bass_acoustic bass_finger bass_pick bass_fretless bass_slap bass_synth',
    'strings': 'strings strings_solo synth_strings strings_trem',
    'voice': 'choir voice_ooh synth_voice',
    'organ': 'organ organ_pipe organ_reed accordion harmonica',
    'brass': 'trumpet trombone horn tuba brass_section synth_brass trumpet_muted',
    'reed': 'sax clarinet oboe bassoon',
    'pipe': 'flute piccolo recorder panflute ocarina whistle_tone shakuhachi',
    'synth': 'square_lead saw_lead sine_lead pad'}.items():
    for l in labs.split(): FAMILY[l] = fam


def hit(x, d):
    """percussion / effects, from the broadband shape at the pitch the games play it"""
    bs = d.get('band_share') or [0] * 6; low, lowmid, mid, midhi, hi, air = bs
    dec = d.get('own_decay_s'); dec = 3.0 if dec is None else dec
    L = d.get('heard_length_s', x['length_s']); cen = d.get('centroid', 0); flat = d.get('flatness', 0); main = d.get('main_hz', 0)
    roles = x['roles']; games = x['games']
    if x['length_s'] < 0.005: return 'silence', [], 'empty sample'
    if x.get('issa_clip'): return 'voice_clip', ['voice_shout'], "one of ISS Advance's 0.5 s commentary / chant clips"
    if L > 1.2 and dec > 0.6 and flat > 0.2: return 'crowd', ['applause', 'sfx_wind'], 'long sustained noise (stadium crowd / cheer)'
    if L > 1.0 and dec > 0.6: return 'voice_clip', ['sfx_misc', 'crowd'], 'long one-shot with structure (a voice, cheer or stinger)'
    if 1800 < main or (midhi + hi > 0.6 and flat < 0.12 and dec > 0.08): return 'whistle_ref', ['whistle_tone'], 'narrow high tone'
    if low >= 0.55 and dec < 0.45: return 'kick', ['taiko', 'tom_low'], 'low thump that dies fast'
    if low + lowmid >= 0.6 and dec >= 0.45: return 'taiko', ['tom_low', 'timpani', 'kick'], 'big low drum with a long boom'
    if low + lowmid >= 0.55: return 'tom', ['tom_low', 'taiko'], 'low-mid resonant drum'
    if hi + air >= 0.45 or cen > 6000:
        if dec < 0.12: return 'hat_closed', ['shaker', 'hat_pedal'], 'short bright noise'
        if dec < 0.45: return 'hat_open', ['tambourine', 'cymbal_splash'], 'bright noise with some ring'
        return 'cymbal_crash', ['cymbal_ride', 'cymbal_splash'], 'long bright wash'
    if flat > 0.25 and (mid + midhi) > 0.4:
        if dec < 0.06: return 'clap', ['snare', 'rim'], 'very short mid noise burst'
        return 'snare', ['clap', 'snare_e'], 'noise burst over a drum body'
    if lowmid + mid > 0.5 and flat <= 0.25:
        if dec < 0.08: return 'woodblock', ['claves', 'rim'], 'short pitched knock'
        return 'tom_high', ['bongo', 'conga'], 'pitched mid drum'
    if midhi > 0.35 and flat < 0.2:
        if dec < 0.1: return 'claves', ['woodblock', 'click'], 'short high click'
        return 'cowbell', ['agogo', 'triangle'], 'metallic ring'
    return 'sfx_misc', ['synth_perc'], 'unclassified hit'


def tonal(x, d):
    """pitched sounds (played at 3+ notes)"""
    r = x['roles']; bass = r.get('bass', 0); lead = r.get('lead', 0); harm = r.get('harmony', 0); drums = r.get('drums', 0)
    reg = x['median']; dec = d.get('own_decay_s'); att = d.get('attack_ms', 0)
    nz = d.get('noise') or 0; sl = d.get('slope_db_oct'); sl = -12 if sl is None else sl; oe = d.get('odd_even_db') or 0
    nh = d.get('nharm30') or 0; inh = d.get('inharm_cents') or 0; amd = d.get('am_depth_db') or 0
    ba, bb = d.get('bright_attack') or 1, d.get('bright_body') or 1
    l5 = d.get('lvl_0.5'); l5 = 0 if l5 is None else l5
    decays = dec is not None or l5 < -12
    vib = x['vib']; chord = x['chord']
    if nz >= 0.6 and nh >= 9:
        # broadband: a drum or noise played at several pitches
        lab, alt, why = hit(x, d)
        return lab, alt, 'noisy, played at several pitches: ' + why
    if bass >= 0.6 and reg < 50:
        if not decays: return 'bass_synth', ['bass_finger', 'bass_fretless'], 'held low line'
        if nh <= 3 and sl < -14: return 'bass_acoustic', ['bass_finger', 'bass_fretless'], 'round, dark decaying low line'
        if sl > -6 or ba > 1.6: return 'bass_pick', ['bass_slap', 'bass_finger'], 'bright plucked low line'
        return 'bass_finger', ['bass_pick', 'bass_acoustic'], 'plucked low line'
    if decays:
        short = dec is not None and dec < 0.35
        if (nh <= 4 or sl < -14) and inh >= 15 and reg >= 72: return 'glockenspiel', ['celesta', 'musicbox', 'bell'], 'pure, high, inharmonic ring'
        if (nh <= 4 or sl < -14) and short: return ('xylophone' if reg >= 72 else 'marimba'), ['mallet_soft', 'kalimba', 'vibraphone'], 'pure tone that dies at once'
        if (nh <= 4 or sl < -14): return ('celesta' if reg >= 74 else 'vibraphone'), ['glockenspiel', 'mallet_soft', 'musicbox'], 'pure tone with a long ring'
        if inh >= 25 and not short and reg >= 67: return 'bell', ['chime', 'glockenspiel', 'celesta'], 'inharmonic long ring'
        if short and dec < 0.2 and x['dur'] <= 10: return 'pizzicato', ['guitar_muted', 'harp', 'koto'], 'very short pluck'
        if sl > -4 and nh >= 9: return 'harpsichord', ['clav', 'guitar_steel', 'koto'], 'very bright, buzzy pluck'
        if chord >= 0.15 or (harm >= 0.5 and 48 <= reg <= 79): return 'piano', ['epiano', 'guitar_clean', 'harp'], 'struck / plucked, decays, plays chords'
        if ba > bb * 1.3: return 'guitar_steel', ['guitar_clean', 'guitar_nylon', 'piano'], 'bright pluck that mellows'
        return 'guitar_clean', ['guitar_nylon', 'harp', 'piano'], 'plucked line'
    # held sounds
    steady = amd < 2.5 and vib < 5
    if nh <= 3 and sl < -15:
        if nz >= 0.25: return 'flute', ['panflute', 'recorder', 'ocarina'], 'near-sine with breath'
        if att < 15 and steady: return 'sine_lead', ['ocarina', 'flute', 'whistle_tone'], 'pure, instant, steady'
        return ('voice_ooh' if harm >= 0.4 else 'ocarina'), ['flute', 'choir', 'pad'], 'pure, held'
    if oe >= 8 and nh <= 9: return ('clarinet' if not steady or att > 15 else 'square_lead'), ['square_lead', 'clarinet', 'oboe'], 'odd harmonics (hollow)'
    F = [f for f, _ in d.get('formants', [])]
    formanty = any(250 <= f <= 900 for f in F) and any(900 < f <= 3000 for f in F) and sl < -9
    if formanty and (vib >= 8 or att >= 40 or amd >= 2.5) and harm >= 0.3: return 'choir', ['voice_ooh', 'synth_voice', 'strings'], 'vowel formants, slow / wavering'
    if att < 12 and steady and lead < 0.6: return 'organ', ['organ_pipe', 'organ_reed', 'accordion'], 'instant, perfectly steady'
    if att < 12 and steady: return ('saw_lead' if sl > -8 else 'square_lead' if oe > 3 else 'organ'), ['synth_brass', 'organ'], 'instant steady lead'
    if lead >= 0.5 and sl > -8 and (bb > ba or att >= 15): return 'trumpet', ['brass_section', 'sax', 'synth_brass'], 'bright held lead that blooms'
    if lead >= 0.5 and vib >= 8: return 'sax', ['trumpet', 'oboe', 'violin'], 'reedy lead with vibrato'
    if chord >= 0.15 or harm >= 0.5:
        if sl > -8 and att < 40: return 'brass_section', ['strings', 'synth_brass', 'organ'], 'bright held chords'
        return 'strings', ['synth_strings', 'choir', 'pad'], 'held chords / harmony'
    return ('strings' if att >= 30 else 'synth_brass'), ['pad', 'organ', 'saw_lead'], 'held line'


def main(lp, dp, rp, out):
    L = json.load(open(lp)); D = json.load(open(dp))
    R = json.load(open(rp)) if rp != '-' and os.path.exists(rp) else {}
    res = {}
    for h, x in L.items():
        d = D.get(h, {})
        if 'error' in d or x['length_s'] < 0.005: lab, alt, why = 'silence', [], 'empty sample'
        elif x['pitched']: lab, alt, why = tonal(x, d)
        else: lab, alt, why = hit(x, d)
        conf = 'rule'
        if h in R:
            o = R[h] if isinstance(R[h], dict) else dict(label=R[h])
            lab = o['label']; alt = o.get('alt', alt); why = o.get('note', 'hand review'); conf = 'review'
        res[h] = dict(label=lab, alt=alt, family=FAMILY.get(lab, '?'), why=why, conf=conf)
    json.dump(res, open(os.path.join(out, 'labels.json'), 'w'), indent=1)
    with open(os.path.join(out, 'labels2_table.txt'), 'w') as f:
        for lab in sorted({v['label'] for v in res.values()}):
            grp = sorted((h for h in res if res[h]['label'] == lab), key=lambda h: L[h]['median'])
            f.write(f'== {lab} ({len(grp)})\n')
            for h in grp:
                x = L[h]; roles = ','.join(f"{k[0]}{int(v*100)}" for k, v in list(x['roles'].items())[:3])
                f.write(f"{h} n{x['notes']:<5d} {x['range']:9s} {roles:13s} {'L' if x['looped'] else '1'} {x['length_s']:.2f}s  {res[h]['why']}\n")
    c = collections.Counter(v['label'] for v in res.values())
    print(len(res), 'sounds;', ', '.join(f'{k} {n}' for k, n in c.most_common()))
    print('families:', collections.Counter(v['family'] for v in res.values()).most_common())


if __name__ == '__main__':
    main(*sys.argv[1:5])
