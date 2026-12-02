"""Sigma Star Saga in the style of Manfred Linzner, on the GAX 3.05A engine of Herbie: Fully Loaded.

usage: build.py <palette.pkl> <Herbie set dir> <Sigma Star Saga set dir> <out dir> [song numbers]
  palette.pkl: {game: palette.features(palette.harvest(game, lib))} for Sigma Star Saga and the Linzner games
"""
import sys, os, glob, json, pickle
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import hostlib, restyle

SOURCE = 'Sigma Star Saga'
LEVEL_DB = -4.0   # Linzner's songs play 4 dB quieter than Sigma Star Saga's (median of 48 songs from 8 games: -21.7 vs -17.7 dBFS)
TARGET_GAMES = ['Harry Potter and the Goblet of Fire', 'Shrek 2', 'Crash Bandicoot 2 - N-Tranced', 'Iridion II',
                'Maya the Bee - Sweet Gold', 'Finding Nemo', 'Ford Racing 3', 'Herbie - Fully Loaded',
                "Tony Hawk's Underground", 'F1 2002']


def src_tags(sigma, fn):
    p = os.path.join(sigma, fn)
    t = hostlib.read_psf(p)[2] if os.path.exists(p) else {}
    return {k: t[k] for k in ('length', 'fade', 'year') if k in t}


def main(pal, herbie, sigma, out, only=None, volumes=None):
    P = pickle.load(open(pal, 'rb')); src = P[SOURCE]
    games = [g for g in TARGET_GAMES if g in P]
    songs = []; infos = {}
    volumes = volumes or {}
    for k, s in enumerate(src['songs'], 1):
        if only and k not in only: continue
        bank = hostlib.Bank()
        S, info = restyle.arrange(s, src['inst'], P, games, bank)
        title = s['file'].replace('.minigsf', '')
        stem = title
        vol = volumes.get(stem, int(max(32, min(0xFFFF, s['volume'] * info['volume_scale'] * 10 ** (LEVEL_DB / 20)))))
        songs.append((stem, S, dict(rate=15769, volume=vol, loop_pattern=s['loop']),
                      dict({'title': title[3:] if title[:2].isdigit() else title, 'track': str(k)}, **src_tags(sigma, s['file'])), bank))
        info['volume'] = vol; infos[stem] = info
        print(f"{stem:22s} kit {info['kit'][:30]:30s} instruments {len(info['instruments']):2d} {info['stats']}", flush=True)
    host_lib = glob.glob(glob.escape(herbie) + '/*.gsflib')[0]
    host_mini = sorted(glob.glob(glob.escape(herbie) + '/*.minigsf'))[0]
    n = hostlib.write_set(out, host_lib, host_mini, songs, lib_name='sigma_linzner.gsflib', tags_common={
        'game': 'Sigma Star Saga (in the style of Manfred Linzner)', 'artist': 'Martin Schioeler (arranged with Manfred Linzner\'s instruments)',
        'comment': 'Sigma Star Saga songs re-voiced with instruments from Manfred Linzner\'s GAX games, played by the GAX 3.05A engine of Herbie: Fully Loaded',
        'fade': '10'})
    json.dump(infos, open(os.path.join(out, 'info.json'), 'w'), indent=1, default=str)
    print('data block', n, 'bytes')
    return infos


if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[0], a[1], a[2], a[3], [int(x) for x in a[4:]] or None)
