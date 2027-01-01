#!/usr/bin/env python3
"""What the sounds of the Pocket games are like, in the numbers of nick_natsume/sound.py, so that they can be compared with the SNES sounds.
KCEO names the directory made by port/kceo_sf/catalogue.py (samples and their roots)."""
import collections, functools, glob, json, os, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(H); sys.path[:0] = [H, P + '/nick_natsume']
import sound
W = os.environ.get('KCEO', '../kceo')
NAME = {'12': 'Power Pro Kun Pocket 1&2', 'D': 'Pawa Poke Dash', **{k: 'Power Pro Kun Pocket ' + k for k in '34567'}}


@functools.lru_cache(None)
def cat(): return json.load(open(W + '/catalogue.json'))['pcm']
@functools.lru_cache(None)
def sample(k, inst):
    """-> samples, rate, root, loop start or None"""
    import voices
    v = voices.I[k][0].get('%s:%s' % tuple(inst)); c = v and cat().get(NAME[k] + ':' + v['wave'])
    if not c: return None
    f = next(iter(glob.glob(W + '/pcm/' + c['file']) + glob.glob(W + '/' + c['file'])), None); x = np.load(f).astype(float); x = x - x.mean(); return x, c['rate'], c['root'], c['loop_start'] if c['looped'] else None
@functools.lru_cache(None)
def _tone(k, inst, key):
    s = sample(k, inst)
    if s is None: return None
    x, r, root, lp = s; r0 = r * 2 ** ((key - root) / 12); return np.concatenate([sound.over(x, r0, 440 * 2 ** ((key - 69) / 12)), sound.shape(x, r0, lp)])
WAVE = np.concatenate([np.array([0, -12, -10, -18, -16, -22, -20, -26, -24, -28.]), np.array([0, -1., -2., -3.])])
def tone(k, v):
    """a part's sound at its middle pitch"""
    if not v: return None
    c = collections.Counter(x['prog'] for x in v).most_common(1)[0][0]; key = int(np.median([x['key'] for x in v if x['prog'] == c]))
    if isinstance(c, str): return WAVE if c == 'wave' else np.concatenate([sound.duty(1) * .5 + sound.duty(2) * .5, np.array([0, -2., -4., -6.])])
    return _tone(k, tuple(c), key)
MID = dict(K=(90., .15, .9, .02), S=(900., .18, .1, .4), T=(200., .25, .4, .05), H=(7000., .05, 0., 1.), C=(6000., .7, 0., .8), P=(1500., .1, .05, .3))
@functools.lru_cache(None)
def _drum(k, inst):
    s = sample(k, inst); return None if s is None else sound.hit(s[0] / 128., s[1])
def drum(k, x):
    """numbers of a drum hit, with the kind the song reader found"""
    d = None if x['prog'] == 'noise' else _drum(k, tuple(x['prog'])); m = MID[x['k']]; return dict(d, k=x['k']) if d else dict(k=x['k'], mid=m[0], ln=m[1], lo=m[2], hi=m[3])
