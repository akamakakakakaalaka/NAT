#!/usr/bin/env python3
"""Which song of the Natsume GBA driver games every track is modelled on, and how the two are laid over each other.

A line: DS sequence | title (KHInsider's track name) | model songs | settings
Models: a game's short name and the song number, then the bars its passages start at: 'Te39:15,19 Te18:29' gives the first passage of the DS song Telefang 2's song 39 from bar 15 on, the second the same
song from bar 19, the third song 18 from bar 29. Passages are the units() of the DS song: four bars each, counted from the loop point (two bars in tracks of up to eight). fit.py works these lists out.
Settings (all optional):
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
VI TITLE   |01 Title Screen                            |Te39:15,7,11,15,19 Te8:12| b17-20=ds
VI SYS01   |02 Main Menu                               |Te18:13,25,29 Te68:5 Te18:21|
VI MINI0   |03 Minigame Menu                           |Na50:13 Na46:5 Na51:3|
VI MINI1   |04 Minigame                                |Ax9:21,21 Ax15:5 Ha8:23,19| b1-8=ds
VI WMAP    |05 Island Map                              |Wf16:17,21 Wf6:22|
VI DEM00_0 |06 The Chosen Ones Arrive                  |An16:5 An29:5,5,9,9,1|
VI DEM00_1 |07 Danger                                  |Bu3:5 Na57:18,22|
VI DEM00_2 |08 The Wise Old Crab                       |An4:5 An29:5 An4:1|
VI ST100   |09 Green Hill, Act 1                       |Ss12:21 X821:5 Ss12:9 X821:5,9,13 Ss12:5 Na11:5| t1-4=A v29-32=1
VI ST101   |10 Green Hill, Act 2 (Creepy Cave)         |Rw27:2 Ss12:17,17 Te73:1,1,1,1,1,5 Ss13:5| v37-40=-1
VI ST200   |11 Tropical Jungle, Act 1                  |Wf7:25,29 Wf12:5,1,5,9,13,17,1| b3-26=ds b31-34=ds
VI ST201   |12 Tropical Jungle, Act 2 (Deep Jungle)    |Te14:4,4,4,8,4,8,8 Te18:33,21,25|
VI DEM03   |13 Jimmy Drops In                          |An9:57,89 An19:5,9| b13-16=ds
VI DEM05   |14 Jimmy's Theme                           |Ky6:13,13 Te7:50,54|
VI ST300   |15 Sandbar, Act 1                          |Ft1:13,13 Ft12:31,31 Ft1:13,21,25,21|
VI ST301   |16 Sandbar, Act 2 (Separated Ocean)        |Dt9:5,1,5 Te39:7,11,11,15 Na34:25 Na61:12 Na34:25,25 Na61:12| b1-8=ds v29-32=2 v37-44=3 v45-48=1
VI DEM04   |17 Tucker's Theme                          |Te59:1,5 Te6:8| b1-4=ds
VI ST400   |18 Riverbank, Act 1                        |Bu9:5,9,25,9,13,25 Rw7:1,5| b1-12=ds v25-30=1
VI ST401   |19 Riverbank, Act 2 (Waterfall Caverns)    |Ss11:1,5 Ft7:27,31 Hk7:29,29 Ft6:9,9 Ft11:8,8| b33-40=ds v1-8=-4 v17-24=3
VI ST500   |20 Vortex Volcano, Act 1                   |Ax20:2,2,2 Te33:25,25,5,9| b1-4=ds
VI ST501   |21 Vortex Volcano, Act 2 (Inside the Volcano)|Ss32:5,1 Hk7:25 Te28:33,33,25,29,33,37,41,41,41,41| b13-52=ds
VI BOS00   |22 Boss Battle                             |Te96:13 Te7:54,14,54,14,54,14,18,54,58,58|
VI BOS01   |23 Final Battle; Mawgu Battle              |Rw31:4,8 Rw16:13,13,17,21|
VI DEM00_3 |24 Dramatic Cutscene                       |Ss11:5,9,1 Ss10:1|
VI DEM01   |25 Normal Cutscene                         |Mo15:1,5 Ft10:17,21| v1-8=2 v9-16=-2
VI DEM02   |26 Creepy Cutscene                         |Hk16:5 An12:5,1,5,1| s9-18=AB
VI STCLR   |27 Level Complete!                         |Ns14:9 Sp7:21|
VI VALUE0  |28 Level Results                           |Ky11:5 Ky5:21,17,17| t1-8=C s1-8=BE
VI BOB     |29 Powerful SpongeBob                      |Ky8:25,25,29 Ky10:27| b1-6=ds
VI DANNY   |30 Powerful Danny                          |Sp2:1,1,1 Sp3:3|
VI TIMMY   |31 Powerful Timmy                          |X83:5 Ha8:7,23|
VI CREDIT  |32 Credits                                 |Wf6:10,14,14,2 Wf16:17 Wf6:14,14 Wf16:9 Wf6:26,30,10,14|
VI GOVER   |33 Game Over                               |Na57:10 Na13:33,37,25| b1-2=ds
VI ST000   |34 Jingle #01                              |Bu2:9|
TB TITLE   |01 Opening                                 |Na22:1 Te18:21,25,29,33,9 Na14:2|
TB ST02    |02 Amity Park                              |Wf16:5,5 Sp4:29,9,13,9,13,17,13,17,17| t29-32=B t37-40=B
TB SYSTEM  |03 Main Menu                               |Ft0:5,13,21,25 Ft7:27,11| b21-22=ds
TB MAP     |04 Stage Select                            |Ft6:1,1,1,9 Te9:29,21,29|
TB ST01    |05 Bikini Bottom                           |Ss18:9 Ha5:1 Wf14:5,5,5 Wf15:21,25 Wf16:9,13 Ss18:9|
TB ST03    |06 Retroville                              |Ft9:37,33 Te7:58,58,42 Te18:21,21,21,21,25 Te7:14,18 Te18:33| t37-40=A v1-8=-1
TB ST04    |07 Fairy World                             |X829:4,4 X88:9,1,5 X829:4,16,16,20| t25-28=A
TB ST05    |08 Pupununu Village                        |Wf7:9,13,13,17,13 Wf9:5,13 Te59:1,1| b5-20=ds
TB RIDE    |09 Riding Stage                            |Te7:34,38 Ft9:33,37,33,37 Te7:54,58,42,6,6,10,14| v9-24=-1
TB BOSS    |10 Boss                                    |Te8:16,4,4,8,4 Dt3:43,47,43,47 Te18:25,29,33| t35-38=E s35-38=J b35-38=ds
TB FBOSS   |11 Final Boss                              |Sp7:5,13,17,5 Te57:1,5 Na50:1| v25-26=2
TB CLEAR   |12 Boss Defeated                           |Ns2:1 An12:1| b1-4=ds
TB DEMO1   |13 Cutscene 1                              |Mo13:15,19,23 Na48:5,9|
TB DEMO2   |14 Cutscene 2                              |Te9:5 Te72:9,9,13,13,9,13|
TB DEMO3   |15 Cutscene 3                              |Te35:21,25,29 Rw5:11,15|
TB DEMO4   |16 Cutscene 4                              |Te18:25,29,5 Na12:7,23|
TB DEMO5   |17 Cutscene 5                              |Ss16:9,13,9,13 Ns13:9,13| t21-22=E
TB DEMO6   |18 Cutscene 6                              |X822:5 X810:2,6,10 X822:9|
TB DEMO7   |19 Riding Stage Completed                  |Te72:9,13 Te39:11|
TB ENDING  |20 Credits                                 |Ns14:1 Ns13:13,17 Ns12:5,5,9,13 Ns8:5 Ns12:5,9,13,17,5|
TB GOVER   |21 Game Over                               |Ft11:24 Ss16:9 Hk29:21|
GD TITLE   |01 Title Screen                            |Na29:1,5 Te27:21,25| b5-8=ds v9-14=-1
GD SYSTEM  |02 Main Menu                               |Ns17:9,13 Ns7:15|
GD MAP     |03 World Selection                         |Ft11:4,24 X88:1,5|
GD DEMO1   |04 Cutscene 1                              |Hk8:13,1 Ax25:5 Hk8:1| b9-12=ds
GD DEMO2   |05 Cutscene 2                              |Ns13:1,9,13,21,13,17,13 Hk29:21|
GD DEMO3   |06 Cutscene 3                              |Bu10:5,9 Rw23:9,13| v9-14=1
GD DEMO4   |07 Cutscene 4                              |Na50:17 Te33:5,5,5|
GD DEMO5   |08 Boss Cutscene                           |X811:9,13,25 X827:11,15 X811:25,9,13,13| v13-20=3
GD TUTO    |09 Tutorial                                |Te43:5,1 Te4:29 Te43:1 Te4:29| b1-6=ds b11-14=ds
GD ST01    |10 World 1 - Bikini Bottom                 |Te9:21,41 Rw6:1,1 X88:1,5,1 Ns13:5,9,13| t9-16=D s9-16=AE
GD ST02    |11 World 2 - Amity Park                    |Ss12:17,1,5,9,9 Te9:17,21 Te101:5,1 Te9:29,17,29,29 Ss6:1| t8-11=K t12-14=B t15-15=K t20-27=B t52-53=B b1-7=ds v52-55=-4
GD ST03    |12 World 3 - Pupununu Village              |X820:13,13 An24:1 X88:1,5 Na34:25,25 Na14:30,34,6| t29-32=E v9-12=-3 v13-20=-3 v21-28=2
GD ST04    |13 World 4 - Retroville                    |Wf11:17,21,25,65 Wf15:1,5,9,13,17,21,25| b25-36=ds
GD ST05    |14 World 5 - Planet Irk                    |Dt5:21,5 Dt6:25,29 Dt7:10,2,6 Dt3:15 Dt6:21,25 Dt3:39,43 Dt5:9| t12-19=I s12-19=EJ t28-31=F s28-31=I t44-47=I s44-47=B b8-11=ds b16-19=ds b24-27=ds b48-51=ds
GD BOSS    |15 Boss Battle                             |Dt6:1,5,9,33,1,5,9,13 Dt20:9,13,9,13,25,9,13,13,17|
GD FBOSS   |16 Final Boss - Globulous Maximus          |X814:16 X811:25 Dt6:5,9,21,25,29,33,21,25 Ha12:11,15 X811:13,25| b9-24=ds b33-40=ds
GD ENDING  |17 Credits                                 |Rw4:1 Rw28:4 Rw31:4,8 Sp7:5,13,13,5,5|
GD GOVER   |18 Game Over!                              |Te4:17 Sp22:11,15|
'''


def table():
    O = collections.OrderedDict()
    for l in TRACKS.strip().splitlines():
        a = [x.strip() for x in l.split('|')]; O[a[0]] = dict(no=int(a[1][:2]), title=a[1][3:], opt=a[3].split() if len(a) > 3 else [], **plan(a[2]))
    return O
def plan(s):
    """'Te39:15,19 Te18:29' -> the models (each once, the one with the most passages first) and [(model, bar)] for the passages"""
    P = [(x.split(':')[0], int(b) - 1) for x in s.split() if ':' in x for b in x.split(':')[1].split(',')]; c = collections.Counter(m for m, _ in P); return dict(models=[m for m, _ in c.most_common()] if P else s.split(), plan=P)
def text(P):
    """the other way round"""
    o = []
    for m, b in P:
        if o and o[-1][0] == m: o[-1][1].append(b + 1)
        else: o.append((m, [b + 1]))
    return ' '.join('%s:%s' % (m, ','.join(map(str, v))) for m, v in o)
def model(MS, t):
    m = re.match(r'([A-Z][a-z0-9])(\d+)$', t); return MS[(GAMES[m[1]], int(m[2]))]
def credit(MS, t):
    m = model(MS, t); n = getattr(m, 'num', m.n); l = getattr(m, 'label', '"%s"' % m.title if m.title else None); return FULL[t[:2]] + (' ' + l if l and l[0] != '"' else ' #%d' % n + (' ' + l if l else ''))
def frames(bpm):
    q = 60 * FPS / bpm; c = 2 * round(q / 2); return c if abs(c / q - 1) <= .025 else round(q)


# ---------------------------------------------------------------- the DS song's form
def passages(r, lb):
    """the units that get a passage of a model each: short tracks go in steps of two bars"""
    st, lab = units(r, lb)
    if r.nb <= 8 and all(n == 4 for _, n in st): st = [(b + d, 2) for b, n in st for d in (0, 2)]; lab = [10 * z + d for z in lab for d in (0, 1)]
    return st, lab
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
    s = r.s; lb = 0 if s.loop is None else max(0, int(round((s.ls - r.lead) / 192))); P = sp.get('plan'); st, lab = (passages if P else units)(r, lb); ms = [model(MS, t) for t in sp['models']]; q = frames(s.bpm); O = dict(at=[], t=[], s=[], b=[], p=[], x=[], l=[], u=[], v=[]); L = {p: chr(65 + i) for i, p in enumerate(sorted(r.P, key=lambda p: -np.median([x['key'] for x in r.P[p]])))}
    for o in sp['opt']:
        if o.startswith('q='): q = int(o[2:]); continue
        m = re.match(r'@(\d+)(?:-(\d+))?:([A-Z][a-z0-9]\d+)/(\d+)(?:x(\d+))?$', o)
        if m: O['at'].append((int(m[1]) - 1, int(m[2] or m[1]), model(MS, m[3]), int(m[4]) - 1, int(m[5] or 0))); continue
        m = re.match(r'([tsbpxluv])(\d+)(?:-(\d+))?=(.+)$', o); assert m, o; O[m[1]].append((int(m[2]) - 1, int(m[3] or m[2]), m[4]))
    get = lambda k, b, d=None: next((v[2:] if k == 'at' else v[2] for v in reversed(O[k]) if v[0] <= b < v[1]), d)
    # the model's bars in order: its intro for the DS intro, then its body from the loop point on
    body = []
    for m in ms:
        a = m.loop or 0
        while a + 4 <= m.nb: body.append((m, a)); a += 4
    if not body: body = [(m, m.loop or 0) for m in ms]
    ph = r.path(); G = {}; i = 0; sec = []; prev = None
    if P: assert len(P) == len(st), (r.id, len(P), len(st))
    for j, ((b, n), z) in enumerate(zip(st, lab)):
        if get('at', b): pass
        elif P: G[(b, 'at')] = (model(MS, P[j][0]), P[j][1])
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
            sec.append(dict(b0=c, b1=e, m=m, mb=mb % m.nb, tune=t[0] if t else None, tune2=t[1] if t and len(t) > 1 else None, second=w[0] if w else None, more=w[1:], bass=bs, put=p, mute=x, lead=int(l) if l else None, up=int(get('u', c, 0)), vol=int(get('v', c, 0)), lab=z))
    return dict(q=q, sec=sec, donor=donor)
