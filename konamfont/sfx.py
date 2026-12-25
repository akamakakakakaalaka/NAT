"""The GS SFX kit (bank 128, program 56, keys 39-84) and the GS effect tones (programs 120-127): what each key must sound like,
and which game sound effect comes closest. CLAP compares every effect with the words for the role and with the same key of GS
soundfonts known to be good.
usage: sfx.py refs <out.npz> <gs font.sf2>...
       sfx.py hear <fx dir> <out.npz> [a/n] [threads]
       sfx.py rank <fx dir> <refs.npz> <out.json> <hear.npz>..."""
import sys, os, json, glob, math, tempfile, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'dsgm'), os.path.join(HERE, '..', 'port', 'kceo_sf')]
# key: (name, [(program, bank)], words, shortest s, longest s, goes on for as long as the key is held)
R = {39: ('High Q', [], ['a short high-pitched electronic blip', 'a synthesizer zap click'], .02, .5, 0),
     40: ('Slap', [], ['a slap', 'a whip crack'], .05, .7, 0),
     41: ('Scratch Push', [], ['a turntable record scratch', 'a DJ scratching a record forward'], .05, .6, 0),
     42: ('Scratch Pull', [], ['a turntable record scratch backwards', 'a DJ scratch'], .05, .6, 0),
     43: ('Sticks', [], ['drum sticks hit together', 'a wooden stick click'], .02, .5, 0),
     44: ('Square Click', [], ['a short electronic click', 'a beep click'], .01, .3, 0),
     45: ('Metronome Click', [], ['a metronome click', 'a wood block tick'], .01, .4, 0),
     46: ('Metronome Bell', [], ['a metronome bell', 'a small bell ding'], .1, 1.5, 0),
     47: ('Guitar Fret Noise', [(120, 0)], ['guitar fret noise', 'fingers sliding on guitar strings'], .05, 1., 0),
     48: ('Guitar Cut Noise Down', [(120, 1)], ['a muted guitar strum', 'scratching muted electric guitar strings'], .03, .6, 0),
     49: ('Guitar Cut Noise Up', [], ['a muted guitar strum', 'scratching muted electric guitar strings upwards'], .03, .6, 0),
     50: ('String Slap', [(120, 2)], ['a slap on double bass strings', 'a bass string slap'], .03, .6, 0),
     51: ('Fl.Key Click', [(121, 1)], ['a flute key click', 'a soft short click'], .01, .3, 0),
     52: ('Laughing', [(126, 1)], ['a person laughing', 'laughter, ha ha ha'], .4, 4., 0),
     53: ('Screaming', [(126, 2)], ['a person screaming', 'a scream of terror'], .3, 3., 0),
     54: ('Punch', [(126, 3)], ['a punch', 'a hard punch hitting someone'], .05, 1., 0),
     55: ('Heart Beat', [(126, 4)], ['a heart beat', 'a heart beating'], .2, 3., 0),
     56: ('Footsteps 1', [(126, 5)], ['footsteps', 'someone walking on a hard floor'], .05, 2.5, 0),
     57: ('Footsteps 2', [], ['footsteps', 'a single step on gravel'], .05, 2.5, 0),
     58: ('Applause', [(126, 0)], ['applause', 'a crowd clapping and cheering'], 1., 9, 1),
     59: ('Door Creaking', [(124, 2)], ['a door creaking open', 'a creaky door'], .3, 4., 0),
     60: ('Door', [(124, 3)], ['a door slamming shut', 'closing a door'], .1, 1.5, 0),
     61: ('Scratch', [(124, 4)], ['a scratching noise', 'a zipper'], .05, 1., 0),
     62: ('Wind Chimes', [(124, 5)], ['wind chimes', 'a bell tree glissando'], .5, 6., 0),
     63: ('Car Engine', [(125, 1)], ['a car engine starting', 'a motorcycle engine revving'], .4, 9, 0),
     64: ('Car Stop', [(125, 2)], ['car tires screeching to a stop', 'tires skidding'], .3, 3., 0),
     65: ('Car Pass', [(125, 3)], ['a racing car passing by', 'a fast car driving past'], .5, 5., 0),
     66: ('Car Crash', [(125, 4)], ['a car crash', 'metal and glass smashing in a crash'], .3, 4., 0),
     67: ('Siren', [(125, 5)], ['a police siren', 'an ambulance siren wailing'], .8, 9, 1),
     68: ('Train', [(125, 6)], ['a train running on the rails', 'a steam train'], .8, 9, 1),
     69: ('Jetplane', [(125, 7)], ['a jet plane flying over', 'a jet engine roaring'], .7, 9, 0),
     70: ('Helicopter', [(125, 0)], ['a helicopter', 'helicopter rotor blades'], .6, 9, 1),
     71: ('Starship', [(125, 8)], ['a spaceship taking off in a science fiction film', 'a UFO flying'], .6, 9, 1),
     72: ('Gun Shot', [(127, 0)], ['a gunshot', 'a single pistol shot'], .1, 2., 0),
     73: ('Machine Gun', [(127, 1)], ['a machine gun firing', 'rapid automatic gunfire'], .2, 5., 0),
     74: ('Lasergun', [(127, 2)], ['a laser gun', 'a ray gun shooting in a video game'], .08, 1.5, 0),
     75: ('Explosion', [(127, 3)], ['an explosion', 'a big bomb exploding'], .5, 6., 0),
     76: ('Dog', [(123, 1)], ['a dog barking', 'a dog bark'], .08, 2., 0),
     77: ('Horse Gallop', [(123, 2)], ['a horse galloping', 'horse hooves'], .3, 9, 1),
     78: ('Birds', [(123, 0)], ['birds chirping', 'a bird tweeting'], .1, 6., 0),
     79: ('Rain', [(122, 1)], ['rain falling', 'heavy rain'], 1., 9, 1),
     80: ('Thunder', [(122, 2)], ['thunder', 'a thunderclap and rumbling'], .6, 6.5, 0),
     81: ('Wind', [(122, 3)], ['howling wind', 'strong wind blowing'], 1., 9, 1),
     82: ('Seashore', [(122, 0)], ['ocean waves on a beach', 'waves breaking on the shore'], 1., 9, 1),
     83: ('Stream', [(122, 4)], ['a stream of running water', 'a babbling brook'], .8, 9, 1),
     84: ('Bubble', [(122, 5)], ['bubbles', 'bubbling water'], .1, 4., 0),
     # effect tones that are not in the kit
     200: ('Breath Noise', [(121, 0)], ['a breath', 'someone breathing out into a flute'], .15, 1.5, 0),
     201: ('Bird 2', [(123, 3)], ['a crow cawing', 'a seagull crying'], .1, 4., 0),
     202: ('Telephone 1', [(124, 0)], ['a telephone ringing', 'an old phone ringing'], .4, 9, 1),
     203: ('Telephone 2', [(124, 1)], ['a phone ringtone', 'an electronic telephone ring'], .4, 9, 1),
     204: ('Burst Noise', [(125, 9)], ['a burst of white noise', 'a rocket engine burning'], .5, 9, 1)}
HOME = {72: ('Lethal Enforcers', .8), 73: ('Lethal Enforcers', .8), 63: ('Biker Mice', .6), 64: ('Biker Mice', .6), 65: ('Biker Mice', .8), 66: ('Biker Mice', .6), 58: ('Powerful Pro', .3)}      # games that are about guns, cars and stadiums
GROUPS = [('cartoon', 'a funny cartoon sound effect'), ('blip', 'a video game menu sound'), ('jump', 'a video game jump sound'), ('coin', 'a video game coin sound'), ('voice', 'a person shouting a word'),
          ('speech', 'a person speaking'), ('music', 'a short melody'), ('drum', 'a drum hit'), ('whoosh', 'a whoosh'), ('beep', 'an electronic beep'), ('noise', 'white noise'), ('power', 'a video game power up sound'),
          ('glass', 'glass breaking'), ('splash', 'a splash of water'), ('ball', 'a ball being kicked'), ('sword', 'a sword clash'), ('fire', 'fire burning'), ('whistle', "a referee's whistle"), ('bell', 'a bell ringing'), ('drop', 'something falling down')]


def loudness(x, rate=32000):
    """loudest 0.2 s of a sound in dB, high and very low parts weighted as the ear does"""
    x = np.asarray(x, np.float64); n = len(x) + 2048; F = np.fft.rfft(x, n); f = np.fft.rfftfreq(n, 1 / rate); f2 = f * f
    A = 12194 ** 2 * f2 * f2 / ((f2 + 20.6 ** 2) * np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2)) * (f2 + 12194 ** 2)) * 1.26
    y = np.fft.irfft(F * A, n)[:len(x)]; w = int(.2 * rate); c = np.concatenate([[0], np.cumsum(y * y)]); e = (c[w:] - c[:-w]).max() / w if len(y) > w else c[-1] / w
    return 10 * math.log10(max(e, 1e-3) / 32768 ** 2)


def refs(out, fonts):
    import ear, drumear
    C = ear.Clap(2); keys = sorted(k for k in R if k < 100); E = []; w = tempfile.mkdtemp(); old = drumear.SLOT; drumear.SLOT = 4.0
    try:
        for f in fonts: E.append(C.audio(drumear.render(f, [(128, 56, k, 3.0) for k in keys], w))); print(os.path.basename(f), flush=True)
    finally: shutil.rmtree(w, ignore_errors=True); drumear.SLOT = old
    ks = sorted(R); T = C.text([t for k in ks for t in R[k][2]]).reshape(len(ks), 2, -1); np.savez(out, E=np.array(E), keys=keys, T=T, tkeys=ks, G=C.text([t for _, t in GROUPS]))


def clip(p):
    x = np.load(p)['x'].astype(np.float32).mean(1) / 32768; n = len(x) * 3 // 2; return np.interp(np.arange(n) / 1.5, np.arange(len(x)), x).astype(np.float32)[:48000 * 6]


def hear(d, out, shard='0/1', threads='2'):
    import ear
    a, n = map(int, shard.split('/')); C = ear.Clap(int(threads)); L = [x for f in sorted(glob.glob(d + '/list_*.json')) for x in json.load(open(f))][a::n]; E = []
    for i in range(0, len(L), 64):
        c = [clip(f"{d}/{x['name']}.npz") for x in L[i:i + 64]]; E.append(C.audio([np.pad(y, (0, max(0, 9600 - len(y)))) for y in c]).astype(np.float16))
        np.savez(out + '.part.npz', names=[x['name'] for x in L[:i + 64]], E=np.concatenate(E)); os.replace(out + '.part.npz', out)
        if i % 512 == 0: print(i, 'of', len(L), flush=True)


def rank(d, refp, out, *hs):
    L = {x['name']: x for f in sorted(glob.glob(d + '/list_*.json')) for x in json.load(open(f))}; Z = [np.load(h) for h in hs]; names = [str(n) for z in Z for n in z['names']]; X = np.concatenate([z['E'] for z in Z]).astype(np.float64)
    X /= np.linalg.norm(X, axis=1, keepdims=True); r = np.load(refp); ks = [int(k) for k in r['tkeys']]; T = np.einsum('nd,kjd->nkj', X, r['T'].astype(float)).mean(2); G = X @ r['G'].astype(float).T
    T = T - T.mean(0); T /= T.std(0); A = np.zeros_like(T); E = r['E'].astype(float); ak = [int(k) for k in r['keys']]
    for i, k in enumerate(ks):
        if k in ak: s = np.sort(X @ E[:, ak.index(k)].T, 1)[:, -4:].mean(1); A[:, i] = (s - s.mean()) / s.std()
        else: A[:, i] = T[:, i]
    S = (T + A) / 2; res = {}
    # the same effect in two games, or twice in one, counts once
    same = {}; C_ = X @ X.T; sec = np.array([L[n]['secs'] for n in names]); cen = X - X.mean(0); cen /= np.linalg.norm(cen, axis=1, keepdims=True); C_ = cen @ cen.T
    for i in range(len(names)):
        w = np.flatnonzero((C_[i, :i] > .93) & (np.abs(sec[:i] - sec[i]) < .08 + .05 * sec[i])); same[names[i]] = same[names[int(w[C_[i, w].argmax()])]] if len(w) else names[i]
    # a sound that fits every role a little (noise) fits none well
    heard = {}

    def faint(n):
        """a rumble or a hiss that stays far below the other keys even at full scale costs points"""
        if n not in heard:
            x = np.load(f'{d}/{n}.npz')['x'].astype(np.float64).mean(1); e = np.sqrt(np.convolve(x * x, np.ones(1600) / 1600, 'same')); l = np.flatnonzero(e > .01 * e.max())
            heard[n] = .12 * max(0., -24 - loudness(x * 29000 / max(1, np.abs(x).max()))) + 1.5 * bool(len(l) > 1 and np.diff(l).max() > 32000)      # and two sounds a second apart are not one
        return heard[n]
    S = S - .35 * np.sort(S, 1)[:, -8:].mean(1, keepdims=True); gz = (G - G.mean(0)) / G.std(0)
    for i, k in enumerate(ks):
        lo, hi = R[k][3], R[k][4]; o = []
        for j in np.argsort(-S[:, i])[:400]:
            x = L[names[j]]; t = x['secs']; pen = 1.2 * max(0, np.log2(lo / max(t, .01))) + .8 * max(0, np.log2(t / hi)) + faint(names[j]); home = HOME.get(k); o.append((float(S[j, i] - pen + (home[1] if home and home[0] in x['game'] else 0)), names[j], round(float(T[j, i]), 2), round(float(A[j, i]), 2)))
        o.sort(reverse=True); res[k] = [dict(name=n, same=same[n], score=round(s, 2), words=t, fonts=a, game=L[n]['game'], id='%02x' % L[n]['id'], base=L[n]['base'], secs=L[n]['secs'], also=GROUPS[int(gz[names.index(n)].argmax())][0]) for s, n, t, a in o[:24]]
    json.dump(res, open(out, 'w'))
    for k in ks: print(k, R[k][0], '|', ' ; '.join(f"{x['score']} {x['game'][:14]} {x['name']} {x['secs']}s ({x['also']})" for x in res[k][:5]))


if __name__ == '__main__':
    a = sys.argv; dict(refs=lambda o, *f: refs(o, f), hear=hear, rank=rank)[a[1]](*a[2:])
