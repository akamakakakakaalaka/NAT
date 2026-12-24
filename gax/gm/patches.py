"""The sounds of one GAX game sorted into General MIDI slots.

Every instrument of the songs becomes (part of) a patch: one recording or one macro with one envelope. A patch has a class:
0-127 a GM program, 128+k drum key k. The class comes from the labels of the recordings; plain synthesiser waves
and other neutral sounds get theirs from the part they play."""
import os, sys, math, collections
import numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import gaxsim as M
FPS = M.FPS
TWINS = {48: (49,), 49: (48,), 50: (51,), 51: (50,), 36: (37,), 37: (36,), 38: (39,), 39: (38,), 62: (63,), 63: (62,), 0: (1,), 1: (0,), 52: (53,), 80: (), 81: ()}      # programs that are two of a kind
DTWINS = {35: (36,), 36: (35,), 38: (40,), 40: (38,), 49: (57,), 57: (49,), 51: (59,), 59: (51,), 42: (44,), 44: (42,)}
TOMS = (41, 43, 45, 47, 48, 50)
SUSTAIN = set(range(16, 24)) | {29, 30} | set(range(40, 45)) | set(range(48, 55)) | set(range(56, 104)) | {109, 110, 111}      # programs that hold as long as the key is down
OCT = {16: 12, 17: 12, 18: 12, 19: 12}                                           # key minus sounding pitch, by GM habit
WAVES = dict(sine=((38, 39), (79, 78, 80), (89, 90), (12, 11, 10, 8, 108)), tri=((38, 39), (79, 73, 74, 80), (89, 90), (12, 11, 10, 108)), sqr=((39, 38), (80,), (90, 80), (10, 6, 80)),
             pul=((39, 38), (80,), (90, 80), (6, 7, 80)), saw=((38, 39), (81,), (90, 50), (81, 6)))      # bass, lead, chords, plucked


def tune(U):
    """how far a set of instruments is tuned away from A = 440 as a whole: {instrument set: semitones, -0.5 .. 0.5}"""
    by = collections.defaultdict(list)
    for (s, i), u in U.items():
        if u.get('off') is not None and u['pitch']['clear'] > .9: by[s].append((u['off'] % 1, sum(u['dur'])))
    return {s: float(np.angle(sum(w * np.exp(2j * np.pi * r) for r, w in L)) / 2 / np.pi) for s, L in by.items()}


def level(env, n, off):
    y = np.array(M.env_levels(env, n, off), float) / 255; m = y.max(); return np.sqrt(y / m) if m else y


def alike(u, w, tol=.12):
    """do two instruments shape their notes the same way? compared on an ordinary note of the first one"""
    g = int(np.clip(np.median(u['gate']), 6, 240)); n = int(g * 1.6) + 30; off = g if u['offs'] or w['offs'] else None
    return float(np.sqrt(((level(u['ins']['env'], n, off) - level(w['ins']['env'], n, off)) ** 2).mean())) < tol


def role(u):
    """'bass', 'lead' or 'chords' by register and by what else sounds"""
    r = u.get('role') or {}; n = max(1, r.get('n', 1)); b, t, p = r.get('bass', 0) / n, r.get('top', 0) / n, r.get('poly', 0) / n; m = u['midi'] if u.get('midi') is not None else 60
    if (m < 46 and b > .4) or m < 40: return 'bass'
    if p > .45 or (m < 72 and t < .25 and b < .4 and r.get('n', 0) > 40 and p > .25): return 'chords'
    return 'lead'


def plucked(u):
    """does the envelope die away while the key is held?"""
    y = np.array(M.env_levels(u['ins']['env'], 90), float); return y.max() > 0 and y[60:].max() < .12 * y.max()


def by_role(word, u, prob=None):
    """program for a plain wave: the group by role, the member by the recogniser when it has an opinion"""
    g = WAVES[word]; r = role(u); L = g[0] if r == 'bass' else g[3] if plucked(u) and r != 'chords' else g[2] if r == 'chords' else g[1]
    if prob is None or len(L) == 1: return L[0]
    q = np.array([prob[c] for c in L]) + .02; q[0] *= 1.8; return L[int(np.argmax(q))]


class Patch:
    def __init__(p, cls, ent, macro, u, k): p.bank = 0; p.kind = 'note'; p.word = None; p.cls = cls; p.ent = ent; p.macro = macro; p.u = u; p.members = [(k, u)]; p.slot = None; p.k = 1.0

    @property
    def n(p): return sum(u['n'] for _, u in p.members)

    @property
    def spare(p): return not p.n

    @property
    def weight(p): return sum(sum(u['dur']) for _, u in p.members) * len({s for _, u in p.members for s in u['songs']}) ** .5


def loop_key(u):
    if u['main'] is None: return None
    s = u['ins']['slots'][u['main'][0]]; return (s['start'] // 64, s['ls'] // 16, s['le'] // 16, bool(s['bidir'])) if s['le'] > s['ls'] else (s['start'] // 64,)


def patches(U, ents, classes, tol=.12, kinds=None):
    """U: usage records; ents: {(set, ins): (entity, is macro)}; classes: {(set, ins): class or None (left out)};
    kinds: {(set, ins): (bank or None, kind, label)}, kind being note, var (a GS variation), phrase (a recorded phrase or chord), fx or drum -> [Patch]"""
    P = []; by = collections.defaultdict(list)
    for k, u in sorted(U.items(), key=lambda x: -x[1]['n']):
        c = classes.get(k)
        if c is None or u.get('main') is None: continue
        e, mac = ents[k]; vib = u['ins']['vib'] if u['ins']['vib'] and u['ins']['vib'][1] and u['ins']['vib'][2] else None; key = (c, e, None if mac else loop_key(u), (vib[1] // 3, vib[2] // 4) if vib and c < 128 else None)
        for p in by[key]:
            if alike(u, p.u, tol): p.members.append((k, u)); break
        else: p = Patch(c, e, mac, u, k); p.bank, p.kind, p.word = (kinds or {}).get(k, (0, 'note' if c < 128 else 'drum', None)); P.append(p); by[key].append(p)
    return P


# ---------------------------------------------------------------- melodic slots
BANKS = (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 24, 32, 40, 48, 56, 64, 72, 80, 88, 96, 104, 112, 119) + tuple(b for b in range(17, 127) if b % 8)


def place(P, alt=None, banks=BANKS):
    """gives every melodic patch its (bank, program). First the main version of every sound, the most used first: bank 0 of its
    program, a twin program or another program of the same family its label allows, then variation banks. Recorded phrases,
    chords and noises never take bank 0; GS variations go to the bank they have there, or to bank 0 when the game has nothing
    else for the program. Sounds no song plays come last."""
    used = {}; seen = set(); L = sorted([p for p in P if p.cls < 128], key=lambda p: -p.weight); first = []; rest = []; order = dict(note=0, var=1, phrase=2, fx=2)
    for p in L: (rest if (p.cls, p.ent) in seen else first).append(p); seen.add((p.cls, p.ent))
    for p in sorted(first + rest, key=lambda p: (p.spare, p in rest, order[p.kind])):
        c = p.cls
        if p.kind == 'note': opts = [(0.0, 0, c)] + [(.35, 0, t) for t in TWINS.get(c, ())] + [(.3 + .1 * i, 0, a) for i, a in enumerate((alt or {}).get(p.ent, [])) if a < 128 and a != c] + [(.6 + .02 * i, b, c) for i, b in enumerate(banks[1:])]
        elif p.kind == 'var':                                             # its GS bank, or bank 0 if the game has no plain version of the program
            opts = ([(.2, 0, c)] if c < 119 else []) + [(0.0, p.bank, c)] + [(.6 + .02 * i, b, c) for i, b in enumerate(banks[1:]) if b > p.bank or b == 1] + [(9 + .02 * i, b, c) for i, b in enumerate(banks[1:])]
        else: opts = [(.6 + .02 * i, b, c) for i, b in enumerate(banks[1:])]
        for _, b, pr in sorted(opts):
            if (b, pr) not in used: used[(b, pr)] = p; p.slot = (b, pr); break
    return used
