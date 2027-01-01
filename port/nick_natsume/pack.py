#!/usr/bin/env python3
"""pack.py <config.json> <sets dir (build.py)> <wav dir (listen.py)> <zip dir>: one zip a game: <game>/GSF, <game>/MP3 and a list of the tracks with the Natsume game whose sounds they use."""
import collections, glob, json, os, re, subprocess, sys, zipfile
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import build, ds, extract as X
mmss = lambda s: '%d:%02d' % divmod(int(round(s)), 60)
ZIP = dict(VI='Nicktoons - Battle for Volcano Island (Natsume GBA)', TB='Nicktoons - Attack of the Toybots (Natsume GBA)', GD='SpongeBob - Globs of Doom (Natsume GBA)')


def main():
    cfg, sets, wav, out = sys.argv[1:5]; W = build.World(json.load(open(cfg))); W.share(); os.makedirs(out, exist_ok=True)
    def one(g):
        K = [k for k in W.T if k.startswith(g)]; L = []; F = []; R = {k: (W.plan(k).home, W.ds[k].loop is not None) for k in K}; d = os.path.join(out, 'mp3', g); os.makedirs(d, exist_ok=True); J = []
        for k in K:
            m, = glob.glob(glob.escape(os.path.join(sets, g)) + '/%02d *.minigsf' % W.T[k]['no']); n = os.path.basename(m)[:-8]; w = os.path.join(wav, g, n[:2] + '.wav'); o = os.path.join(d, n + '.mp3'); t = W.T[k]
            assert os.path.getmtime(w) >= os.path.getmtime(m), w
            J.append(['ffmpeg', '-v', 'error', '-y', '-i', w, '-q:a', '2', '-metadata', 'title=' + t['title'], '-metadata', 'album=%s (Natsume GBA driver)' % ds.FULL[g], '-metadata', 'track=%d/%d' % (t['no'], len(K)), '-metadata', 'comment=own arrangement with sounds of ' + R[k][0], o])
            tag = X.load(m)[3]; L.append('%s  %5s%s  %s' % (n.ljust(46), tag['length'].split('.')[0], ' loops' if R[k][1] else '      ', R[k][0])); F += [(m, 'GSF/' + n + '.minigsf'), (o, 'MP3/' + n + '.mp3')]
        with ThreadPoolExecutor(4) as ex: list(ex.map(lambda c: subprocess.run(c, check=True), J))
        F += [(f, 'GSF/' + os.path.basename(f)) for f in glob.glob(glob.escape(os.path.join(sets, g)) + '/*.gsflib')]; N = ZIP[g]; c = collections.Counter(h for h, _ in R.values())
        T = ['%s - arranged for Natsume\'s GBA sound driver' % ds.FULL[g], '', '%d tracks. The GSF files are real ones: the sound driver of Natsume\'s GBA games plays them' % len(K), '(two square waves, one wave, one noise, two sampled voices).', '',
             'Every track is its own arrangement: tune, bass line, chords, drums and form come from the DS song.', 'The songs of the Natsume GBA games were only examples for the sound: which sounds go together, how', 'loud each part is, envelopes, echo. No track follows one particular Natsume song.', '',
             'Every track keeps one set of sounds from start to finish. Sets used: ' + ', '.join('%s (%d)' % x for x in c.most_common()) + '.', '', 'Track, length, sounds from', '']
        z = os.path.join(out, N + '.zip')
        with zipfile.ZipFile(z, 'w') as h:
            h.writestr(N + '/About this set.txt', '\r\n'.join(T + L) + '\r\n', zipfile.ZIP_DEFLATED)
            for f, t in sorted(F, key=lambda x: x[1]): h.write(f, N + '/' + t, zipfile.ZIP_STORED if t.endswith('.mp3') else zipfile.ZIP_DEFLATED)
        assert zipfile.ZipFile(z).testzip() is None and os.path.getsize(z) < 1e8; return '%s: %d files, %.1f MB' % (os.path.basename(z), len(F) + 1, os.path.getsize(z) / 1e6)
    for g in ('VI', 'TB', 'GD'): print(one(g), flush=True)


if __name__ == '__main__': main()
