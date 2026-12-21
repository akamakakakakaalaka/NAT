"""The finishing GM soundfonts have and DS instruments do not: depth (reverb and chorus sends per kind of instrument) and
a delayed vibrato on solo instruments whose DS sample is a static tone. DS games mix dry; a dry font sounds small in any
player. Sends are in 0.1 % units (SF2), modest, so a player without effects or a song with its own CC91/93 still works."""
import math
import numpy as np
import sf2

REV = {0: 90, 1: 200, 2: 120, 3: 110, 4: 20, 5: 220, 6: 250, 7: 190, 8: 170, 9: 220, 10: 140, 11: 280, 12: 280, 13: 150, 14: 180, 15: 150}
REV_P = {14: 280, 19: 280, 28: 60, 45: 200, 47: 220, 55: 200, 7: 60}
CHO = {4: 150, 5: 170, 6: 40, 11: 60, 16: 90, 17: 110, 18: 150, 21: 60, 23: 60, 25: 50, 26: 90, 27: 170, 35: 60, 44: 80, 48: 120, 49: 140, 50: 200, 51: 200,
       52: 140, 53: 120, 54: 160, 61: 60, 62: 150, 63: 170, 80: 60, 81: 110, 82: 60, 83: 60, 84: 80, 85: 110, 86: 90, 87: 80}
CHO_F = {11: 220, 12: 180}
DRUM_REV = {'kick': 15, 'snare': 110, 'hat_closed': 30, 'hat_pedal': 30, 'hat_open': 50, 'tom': 130, 'crash': 130, 'ride': 80, 'splash': 130, 'china': 120, 'rim': 110, 'clap': 130}
ROOM = {8: 2.0, 16: 1.5, 48: 2.0}
VIB = set(range(40, 43)) | {22, 52, 53, 54, 56, 57, 59} | set(range(64, 80)) | {80, 81, 82, 85, 110, 111}


def static(s):
    """a looped tone with no movement of its own: a loop too short to hold a vibrato"""
    return bool(s.loop) and (s.loop[1] - s.loop[0]) / s.rate < 0.12


def apply(presets):
    import gm
    n = {'reverb': 0, 'chorus': 0, 'vibrato': 0}
    for p in presets:
        for ins, *_ in p.layers:
            for zn in ins.zones:
                g = zn.gens
                if p.bank == 128:
                    v = DRUM_REV.get(gm.ROLE.get(zn.keylo), 90) * ROOM.get(p.program, 1.0); g['reverbEffectsSend'] = int(min(350, v)); continue
                f = p.program // 8; g['reverbEffectsSend'] = REV_P.get(p.program, REV[f])
                c = CHO.get(p.program, CHO_F.get(f, 0))
                if c: g['chorusEffectsSend'] = c
                if p.program in VIB and static(zn.sample) and 'vibLfoToPitch' not in g:
                    g['vibLfoToPitch'] = 9; g['freqVibLFO'] = int(round(1200 * math.log2(5.4 / 8.176))); g['delayVibLFO'] = sf2.timecents(0.4)
        z = [zn.gens for ins, *_ in p.layers for zn in ins.zones]
        n['reverb'] += 1; n['chorus'] += any('chorusEffectsSend' in g for g in z); n['vibrato'] += any('vibLfoToPitch' in g for g in z)
    return n
