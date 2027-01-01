#!/usr/bin/env python3
"""The 73 tracks: number and title (KHInsider's), and the few places where the search for the tune (ds.Read.path) is overruled: t<bars>=<part>, parts lettered from the highest down, - for no tune.
Nothing from any game is stored in this file."""
import collections, re
FPS = 16777216 / 280896
TRACKS = '''
VI TITLE   |01 Title Screen                            |
VI SYS01   |02 Main Menu                               |
VI MINI0   |03 Minigame Menu                           |
VI MINI1   |04 Minigame                                |
VI WMAP    |05 Island Map                              |
VI DEM00_0 |06 The Chosen Ones Arrive                  |
VI DEM00_1 |07 Danger                                  |
VI DEM00_2 |08 The Wise Old Crab                       |
VI ST100   |09 Green Hill, Act 1                       |t1-4=A
VI ST101   |10 Green Hill, Act 2 (Creepy Cave)         |
VI ST200   |11 Tropical Jungle, Act 1                  |
VI ST201   |12 Tropical Jungle, Act 2 (Deep Jungle)    |
VI DEM03   |13 Jimmy Drops In                          |
VI DEM05   |14 Jimmy's Theme                           |
VI ST300   |15 Sandbar, Act 1                          |
VI ST301   |16 Sandbar, Act 2 (Separated Ocean)        |
VI DEM04   |17 Tucker's Theme                          |
VI ST400   |18 Riverbank, Act 1                        |
VI ST401   |19 Riverbank, Act 2 (Waterfall Caverns)    |
VI ST500   |20 Vortex Volcano, Act 1                   |
VI ST501   |21 Vortex Volcano, Act 2 (Inside the Volcano) |
VI BOS00   |22 Boss Battle                             |
VI BOS01   |23 Final Battle; Mawgu Battle              |
VI DEM00_3 |24 Dramatic Cutscene                       |
VI DEM01   |25 Normal Cutscene                         |
VI DEM02   |26 Creepy Cutscene                         |
VI STCLR   |27 Level Complete!                         |
VI VALUE0  |28 Level Results                           |t1-8=C
VI BOB     |29 Powerful SpongeBob                      |
VI DANNY   |30 Powerful Danny                          |
VI TIMMY   |31 Powerful Timmy                          |
VI CREDIT  |32 Credits                                 |
VI GOVER   |33 Game Over                               |
VI ST000   |34 Jingle #01                              |
TB TITLE   |01 Opening                                 |
TB ST02    |02 Amity Park                              |t29-32=B t37-40=B
TB SYSTEM  |03 Main Menu                               |
TB MAP     |04 Stage Select                            |
TB ST01    |05 Bikini Bottom                           |
TB ST03    |06 Retroville                              |t37-40=A
TB ST04    |07 Fairy World                             |t25-28=A
TB ST05    |08 Pupununu Village                        |
TB RIDE    |09 Riding Stage                            |
TB BOSS    |10 Boss                                    |t35-38=E
TB FBOSS   |11 Final Boss                              |
TB CLEAR   |12 Boss Defeated                           |
TB DEMO1   |13 Cutscene 1                              |
TB DEMO2   |14 Cutscene 2                              |
TB DEMO3   |15 Cutscene 3                              |
TB DEMO4   |16 Cutscene 4                              |
TB DEMO5   |17 Cutscene 5                              |t21-22=E
TB DEMO6   |18 Cutscene 6                              |
TB DEMO7   |19 Riding Stage Completed                  |
TB ENDING  |20 Credits                                 |
TB GOVER   |21 Game Over                               |
GD TITLE   |01 Title Screen                            |
GD SYSTEM  |02 Main Menu                               |
GD MAP     |03 World Selection                         |
GD DEMO1   |04 Cutscene 1                              |
GD DEMO2   |05 Cutscene 2                              |
GD DEMO3   |06 Cutscene 3                              |
GD DEMO4   |07 Cutscene 4                              |
GD DEMO5   |08 Boss Cutscene                           |
GD TUTO    |09 Tutorial                                |
GD ST01    |10 World 1 - Bikini Bottom                 |t9-16=D
GD ST02    |11 World 2 - Amity Park                    |t8-11=K t12-14=B t15-15=K t20-27=B t52-53=B
GD ST03    |12 World 3 - Pupununu Village              |t29-32=E
GD ST04    |13 World 4 - Retroville                    |
GD ST05    |14 World 5 - Planet Irk                    |t12-19=I t28-31=F t44-47=I
GD BOSS    |15 Boss Battle                             |
GD FBOSS   |16 Final Boss - Globulous Maximus          |
GD ENDING  |17 Credits                                 |
GD GOVER   |18 Game Over!                              |
'''


def table():
    O = collections.OrderedDict()
    for l in TRACKS.strip().splitlines():
        a = [x.strip() for x in l.split('|')]; t = {}; q = None
        for o in a[2].split() if len(a) > 2 else []:
            if o[:2] == 'q=': q = int(o[2:]); continue
            m = re.match(r't(\d+)(?:-(\d+))?=(.+)$', o); t.update({b: None if m[3] == '-' else m[3][0] for b in range(int(m[1]) - 1, int(m[2] or m[1]))})
        O[a[0]] = dict(no=int(a[1][:2]), title=a[1][3:], tune=t, q=q)
    return O
def frames(bpm):
    """frames a quarter: an even number where that changes the tempo by no more than 2.5 %"""
    q = 60 * FPS / bpm; c = 2 * round(q / 2); return c if abs(c / q - 1) <= .025 else round(q)
