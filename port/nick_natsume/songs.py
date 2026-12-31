#!/usr/bin/env python3
"""Which song of the Natsume GBA driver games every track is modelled on, and how the two are laid over each other.

A line: DS sequence | title (KHInsider's track name) | model song(s) | settings
Models: a game's short name and the song number; several are used one after the other. Settings (all optional):
  q=30          frames a quarter (default: the DS tempo, nearest even count within 2.5 %, else the nearest)
  @1-4:Te8/1    bars 1-4 of the DS song (counted from its loop point backwards for an intro: see layout) use song Te8 from bar 1 on; /1x4 repeats these 4 bars
  t1-8=E        the tune of these bars is part E of the DS song (letters: parts from high to low, as ds.py lists them); t1-8=- none; t1-8=EF: F fills where E rests
  s1-8=D        a second line; s1-8=- none
  b1-8=ds       the DS song's own bass line in the model's bass sound; default: the model's bass figure on the DS song's chords
  p1-8=1:C      slot 1 plays part C of the DS song
  x1-8=9,3      slots that are silent there ('dr': all drums)
  l1-8=8        the slot that leads
  u1-8=1        the tune an octave up
Everything not given is worked out by layout()."""
import re, collections
import numpy as np
from arr import Block

GAMES = dict(Bu='Buffy the Vampire Slayer - Wrath of the Darkhul King', Ft='Family Tennis Advance', Ha='Hachiemon', Hk='Harukanaru Toki no Naka de', Te='Keitai Denjuu Telefang 2', Ax='Medabots AX', Na='Medarot Navi', Mo='Monsters Inc.', Dt='Power Rangers - Dino Thunder',
             Ns='Power Rangers Ninja Storm', Sp='Power Rangers SPD', Wf='Power Rangers Wild Force', Ky='Samurai Deeper Kyo', Rw='WWF Road to Wrestlemania', X8='WWE - Road to WrestleMania X8', Ss='WWE - Survivor Series', An='Angelique')
FULL = dict(Bu='Buffy the Vampire Slayer: Wrath of the Darkhul King', Ft='Family Tennis Advance', Ha='Hachiemon', Hk='Harukanaru Toki no Naka de', Te='Keitai Denjuu Telefang 2', Ax='Medabots AX', Na='Medarot Navi', Mo='Monsters, Inc.', Dt='Power Rangers: Dino Thunder',
            Ns='Power Rangers: Ninja Storm', Sp='Power Rangers S.P.D.', Wf='Power Rangers Wild Force', Ky='Samurai Deeper Kyo', Rw='WWF Road to WrestleMania', X8='WWE Road to WrestleMania X8', Ss='WWE Survivor Series', An='Angelique')
FPS = 16777216 / 280896

TRACKS = '''
VI TITLE   |01 Title Screen                               |Ns9        |
VI SYS01   |02 Main Menu                                  |Dt12       |
VI MINI0   |03 Minigame Menu                              |Na56       |
VI MINI1   |04 Minigame                                   |Ha7        |
VI WMAP    |05 Island Map                                 |Na6        |
VI DEM00_0 |06 The Chosen Ones Arrive                     |Sp16       |
VI DEM00_1 |07 Danger                                     |Ky6        |
VI DEM00_2 |08 The Wise Old Crab                          |An33       |
VI ST100   |09 Green Hill, Act 1                          |Ha5        | t1-4=A
VI ST101   |10 Green Hill, Act 2 (Creepy Cave)            |Wf8        |
VI ST200   |11 Tropical Jungle, Act 1                     |Wf14       |
VI ST201   |12 Tropical Jungle, Act 2 (Deep Jungle)       |Ns5        |
VI DEM03   |13 Jimmy Drops In                             |Rw11       |
VI DEM05   |14 Jimmy's Theme                              |Te96       |
VI ST300   |15 Sandbar, Act 1                             |Na27       |
VI ST301   |16 Sandbar, Act 2 (Separated Ocean)           |Na12       |
VI DEM04   |17 Tucker's Theme                             |Wf10       |
VI ST400   |18 Riverbank, Act 1                           |Dt2        |
VI ST401   |19 Riverbank, Act 2 (Waterfall Caverns)       |Wf15       |
VI ST500   |20 Vortex Volcano, Act 1                      |Na51       |
VI ST501   |21 Vortex Volcano, Act 2 (Inside the Volcano) |Dt19       |
VI BOS00   |22 Boss Battle                                |Te7        |
VI BOS01   |23 Final Battle; Mawgu Battle                 |Ax10       |
VI DEM00_3 |24 Dramatic Cutscene                          |Dt21       |
VI DEM01   |25 Normal Cutscene                            |Mo13       |
VI DEM02   |26 Creepy Cutscene                            |Mo15       | s9-18=AB
VI STCLR   |27 Level Complete!                            |Te13       |
VI VALUE0  |28 Level Results                              |Na31       | t1-8=C s1-8=BE
VI BOB     |29 Powerful SpongeBob                         |Ha11       |
VI DANNY   |30 Powerful Danny                             |Ky5        |
VI TIMMY   |31 Powerful Timmy                             |Ax17       |
VI CREDIT  |32 Credits                                    |Wf6        |
VI GOVER   |33 Game Over                                  |Na20       |
VI ST000   |34 Jingle #01                                 |Na16       |
TB TITLE   |01 Opening                                    |Ns4        |
TB ST02    |02 Amity Park                                 |Wf7        | t29-32=B t37-40=B
TB SYSTEM  |03 Main Menu                                  |Ky13       |
TB MAP     |04 Stage Select                               |Te34       |
TB ST01    |05 Bikini Bottom                              |Ha8        |
TB ST03    |06 Retroville                                 |Dt6        | t37-40=A
TB ST04    |07 Fairy World                                |Na22       | t25-28=A
TB ST05    |08 Pupununu Village                           |Ax14       |
TB RIDE    |09 Riding Stage                               |Te21       |
TB BOSS    |10 Boss                                       |Te8        | t35-38=E s35-38=J
TB FBOSS   |11 Final Boss                                 |Sp7        |
TB CLEAR   |12 Boss Defeated                              |Te10       |
TB DEMO1   |13 Cutscene 1                                 |Ft10       |
TB DEMO2   |14 Cutscene 2                                 |Na30       |
TB DEMO3   |15 Cutscene 3                                 |Wf9        |
TB DEMO4   |16 Cutscene 4                                 |Te18       |
TB DEMO5   |17 Cutscene 5                                 |Ky9        | t21-22=E
TB DEMO6   |18 Cutscene 6                                 |Ax13       |
TB DEMO7   |19 Riding Stage Completed                     |Te72       |
TB ENDING  |20 Credits                                    |Te4        |
TB GOVER   |21 Game Over                                  |Ax20       |
GD TITLE   |01 Title Screen                               |Ns2        |
GD SYSTEM  |02 Main Menu                                  |Rw4        |
GD MAP     |03 World Selection                            |X810       |
GD DEMO1   |04 Cutscene 1                                 |X85        |
GD DEMO2   |05 Cutscene 2                                 |Ax9        |
GD DEMO3   |06 Cutscene 3                                 |Na45       |
GD DEMO4   |07 Cutscene 4                                 |Mo16       |
GD DEMO5   |08 Boss Cutscene                              |Ax18       |
GD TUTO    |09 Tutorial                                   |Na44       |
GD ST01    |10 World 1 - Bikini Bottom                    |Dt18       | t9-16=D s9-16=AE
GD ST02    |11 World 2 - Amity Park                       |Dt3        | t8-11=K t12-14=B t15-15=K t20-27=B t52-53=B
GD ST03    |12 World 3 - Pupununu Village                 |Ky11       | t29-32=E
GD ST04    |13 World 4 - Retroville                       |Ns14       |
GD ST05    |14 World 5 - Planet Irk                       |Wf17       | t12-19=I s12-19=EJ t28-31=F s28-31=I t44-47=I s44-47=B
GD BOSS    |15 Boss Battle                                |Wf18       |
GD FBOSS   |16 Final Boss - Globulous Maximus             |Te9        |
GD ENDING  |17 Credits                                    |Rw12       |
GD GOVER   |18 Game Over!                                 |Ax20       |
'''


def table():
    O = collections.OrderedDict()
    for l in TRACKS.strip().splitlines():
        a = [x.strip() for x in l.split('|')]; O[a[0]] = dict(no=int(a[1][:2]), title=a[1][3:], models=a[2].split(), opt=a[3].split() if len(a) > 3 else [])
    return O
def model(MS, t):
    m = re.match(r'([A-Z][a-z0-9])(\d+)$', t); return MS[(GAMES[m[1]], int(m[2]))]
def credit(MS, t):
    m = model(MS, t); n = getattr(m, 'num', m.n); l = getattr(m, 'label', '"%s"' % m.title if m.title else None); return FULL[t[:2]] + (' ' + l if l and l[0] != '"' else ' #%d' % n + (' ' + l if l else ''))
def frames(bpm):
    q = 60 * FPS / bpm; c = 2 * round(q / 2); return c if abs(c / q - 1) <= .025 else round(q)


# ---------------------------------------------------------------- the DS song's form
def units(r, lb):
    """blocks of 4 bars counted from the loop point (the intro before it, the rest at the end), each with a label: the same label means the same music"""
    st = [] ; b = lb % 4 if lb % 4 else 0
    if b: st.append((0, b))
    while b < r.nb: st.append((b, min(4, r.nb - b, (lb - b) if b < lb else 99))); b += st[-1][1]
    sig = []
    for a, n in st:
        s = set()
        for k, v in r.P.items():
            for x in v:
                if a * 192 - 4 <= x['t'] < (a + n) * 192 - 4: s.add((k, round((x['t'] - a * 192) / 12), x['key'] % 12))
        sig.append(s)
    lab = []; rep = []
    for i, s in enumerate(sig):
        best = max(((len(s & sig[j]) / max(1, len(s | sig[j])), j) for j in rep if st[j][1] == st[i][1]), default=(0, None))
        if best[0] >= .62: lab.append(lab[best[1]])
        else: lab.append(len(rep)); rep.append(i)
    return st, lab


def seconds(r, tune, b0, b1, n=3):
    """the most tuneful other lines, best first, none of them the tune or one another again: [part]"""
    N = lambda k: [(round(x['t'] / 6), x['key'] % 12) for x in r.P[k] if b0 * 192 - 4 <= x['t'] < b1 * 192 - 4]; taken = [set(N(tune))] if tune else []; C = []; out = []
    for k in r.P:
        f = [r.F[k][b] for b in range(b0, b1)]
        if k in (tune, r.bass) or sum(1 for x in f if x) < max(1, (b1 - b0) * .5): continue
        C.append((np.mean([r.tune(k, b) + .4 * (x['loud'] - .5) for b, x in zip(range(b0, b1), f) if x]), k))
    for s, k in sorted(C, reverse=True):
        v = N(k)
        if s <= 1.55 or not v or any(np.mean([any((t + d, p) in T for d in range(0, 5)) for t, p in v]) > .6 for T in taken): continue      # a double or an echo
        out.append(k); taken.append(set(v))
        if len(out) == n: break
    return out


def layout(r, sp, MS, donor):
    """-> the plan for arr.Arr"""
    s = r.s; lb = 0 if s.loop is None else max(0, int(round((s.ls - r.lead) / 192))); st, lab = units(r, lb); ms = [model(MS, t) for t in sp['models']]; q = frames(s.bpm); O = dict(at=[], t=[], s=[], b=[], p=[], x=[], l=[], u=[]); L = {p: chr(65 + i) for i, p in enumerate(sorted(r.P, key=lambda p: -np.median([x['key'] for x in r.P[p]])))}
    for o in sp['opt']:
        if o.startswith('q='): q = int(o[2:]); continue
        m = re.match(r'@(\d+)(?:-(\d+))?:([A-Z][a-z0-9]\d+)/(\d+)(?:x(\d+))?$', o)
        if m: O['at'].append((int(m[1]) - 1, int(m[2] or m[1]), model(MS, m[3]), int(m[4]) - 1, int(m[5] or 0))); continue
        m = re.match(r'([tsbpxlu])(\d+)(?:-(\d+))?=(.+)$', o); assert m, o; O[m[1]].append((int(m[2]) - 1, int(m[3] or m[2]), m[4]))
    get = lambda k, b, d=None: next((v[2:] if k == 'at' else v[2] for v in reversed(O[k]) if v[0] <= b < v[1]), d)
    # the model's bars in order: its intro for the DS intro, then its body from the loop point on
    body = []
    for m in ms:
        a = m.loop or 0
        while a + 4 <= m.nb: body.append((m, a)); a += 4
    if not body: body = [(m, m.loop or 0) for m in ms]
    ph = r.path(); G = {}; i = 0; sec = []; prev = None
    for (b, n), z in zip(st, lab):
        if get('at', b): pass
        elif b < lb and ms[0].loop: m = ms[0]; G[(b, 'at')] = (m, max(0, m.loop - (lb - b)))
        elif z in G and prev != z: G[(b, 'at')] = G[z]
        else: G[(b, 'at')] = body[i % len(body)]; G.setdefault(z, body[i % len(body)]); i += 1
        prev = z
        # cut where the tune or a setting changes
        cuts = [b]
        for c in range(b + 1, b + n):
            if any(v[0] == c or v[1] == c for k in O for v in O[k]) or (c % 2 == 0 and ph[c // 2] != ph[(c - 1) // 2] and not get('t', c)): cuts.append(c)
        for c, e in zip(cuts, cuts[1:] + [b + n]):
            at = get('at', c)
            if at: m, mb, rp = at; o = next(v for v in reversed(O['at']) if v[0] <= c < v[1]); d = c - o[0]; mb += d % rp if rp else d
            else: m, mb = G[(b, 'at')]; mb += c - b
            t = get('t', c); t = (L[ph[c // 2]] if ph[c // 2] else None) if t is None else None if t == '-' else t; inv = {v: k for k, v in L.items()}
            w = get('s', c); w = [L[k] for k in seconds(r, inv[t[0]] if t else None, c, e)] if w is None else [] if w == '-' else list(w); bs = get('b', c, 'model'); bs = L[r.bass] if bs == 'ds' else bs
            p = {int(x.split(':')[0]): x.split(':')[1] for x in (get('p', c) or '').split(',') if x}; x = get('x', c, ''); x = tuple('dr' if y == 'dr' else int(y) for y in x.split(',') if y); l = get('l', c)
            sec.append(dict(b0=c, b1=e, m=m, mb=mb % m.nb, tune=t[0] if t else None, tune2=t[1] if t and len(t) > 1 else None, second=w[0] if w else None, more=w[1:], bass=bs, put=p, mute=x, lead=int(l) if l else None, up=int(get('u', c, 0)), lab=z))
    return dict(q=q, sec=sec, donor=donor)
