#!/usr/bin/env python3
"""zips.py <plans.json> <dir with built.pkl> <audio out dir> <zip dir> [game ...]: one or more zips per Pocket game (each under 100 MB): <game>/SPC, <game>/MP3 and a list of the tracks with the SNES songs they are modelled on."""
import collections, json, os, pickle, sys, zipfile
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import ppk, ref, world
LIM = 96e6
mmss = lambda s: '%d:%02d' % divmod(int(round(s)), 60)


def about(k, P, B, W):
    n = len(ref.L[k]); c = collections.Counter(); L = [ppk.NAME[k] + ' - arranged for Konami\'s SNES sound driver (1994-96)', '']; T = []
    for i in range(1, n + 1):
        p = P['%s:%d' % (k, i)]; r = B[(k, i)]; d = collections.OrderedDict()
        for q in p['plan']: g, j = map(int, q[2].split(':')); d[(g, j)] = d.get((g, j), 0) + q[1]; c[g] += q[1]
        T.append('%02d %s  %5s%s  %s' % (i, ref.L[k][i - 1]['label'], mmss(r['one']), ' loops' if r['loop'] is not None else '      ', ' + '.join('%s "%s"' % (world.TITLE[g], W.M[(g, j)].title) for g, j in d)))
    z = sum(c.values()); L += ['%d tracks. The SPC files are real ones: the sound driver of Jikkyou Powerful Pro Yakyuu 3 plays them, with 8 voices' % n, 'and 64 KB of sound memory. Tune, chords, key, tempo and form are the GBA song\'s; drums, bass, backing, instruments,', 'envelopes, panning, levels and echo are those of songs from the SNES games that use this driver.', '', 'Share of the bars modelled on each SNES game:'] + ['  %4.1f %%  %s' % (100 * v / z, world.TITLE[g]) for g, v in c.most_common()] + ['', 'Track, length of one pass, and the SNES songs it is modelled on (names as in the SNES sets):', '']
    return '\r\n'.join(L + T) + '\r\n'


def main():
    a = sys.argv[1:]; P = json.load(open(a[0])); B = pickle.load(open(a[1] + '/built.pkl', 'rb')); W = world.World(); out = a[3]; os.makedirs(out, exist_ok=True)
    for k in a[4:] or ppk.GAMES:
        N = ppk.NAME[k]; F = [(None, '%s/About this set.txt' % N)]
        for i in range(1, len(ref.L[k]) + 1): nm = '%02d %s' % (i, ref.L[k][i - 1]['label']); F += [(os.path.join(a[1], k, nm + '.spc'), '%s/SPC/%s.spc' % (N, nm))]
        F += [(os.path.join(a[2], k, 'MP3', '%02d %s.mp3' % (i, x['label'])), '%s/MP3/%02d %s.mp3' % (N, i, x['label'])) for i, x in enumerate(ref.L[k], 1)]; parts = [[]]; n = 0
        for f, t in F:
            s = (os.path.getsize(f) if f else 20000) * (1 if t.endswith('.mp3') else .6)
            if n + s > LIM: parts.append([]); n = 0
            parts[-1].append((f, t)); n += s
        for j, q in enumerate(parts):
            z = '%s/%s [Konami SNES driver]%s.zip' % (out, N, ' part %d of %d' % (j + 1, len(parts)) if len(parts) > 1 else '')
            with zipfile.ZipFile(z, 'w') as h:
                for f, t in q:
                    if f is None: h.writestr(t, about(k, P, B, W), zipfile.ZIP_DEFLATED)
                    else: h.write(f, t, zipfile.ZIP_STORED if t.endswith('.mp3') else zipfile.ZIP_DEFLATED)
            assert zipfile.ZipFile(z).testzip() is None and os.path.getsize(z) < 1e8; print(os.path.basename(z), len(q), 'files', round(os.path.getsize(z) / 1e6, 1), 'MB')


if __name__ == '__main__': main()
