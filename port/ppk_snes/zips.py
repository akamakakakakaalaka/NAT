#!/usr/bin/env python3
"""zips.py <dir with built.pkl> <audio out dir> <zip dir> [game ...]: one or more zips per Pocket game (each under 100 MB): <game>/SPC, <game>/MP3 and a list of the tracks with the SNES game whose sounds they use."""
import collections, os, pickle, sys, zipfile
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import ppk, ref, world
LIM = 96e6
mmss = lambda s: '%d:%02d' % divmod(int(round(s)), 60)


def about(k, B):
    n = len(ref.L[k]); c = collections.Counter(B[(k, i)]['info']['home'] for i in range(1, n + 1)); T = []
    for i in range(1, n + 1): r = B[(k, i)]; T.append('%02d %s  %5s%s  %s' % (i, ref.L[k][i - 1]['label'], mmss(r['one']), ' loops' if r['loop'] is not None else '      ', world.TITLE[r['info']['home']]))
    L = [ppk.NAME[k] + ' - arranged for Konami\'s SNES sound driver (1994-96)', '', '%d tracks. The SPC files are real ones: the sound driver of Jikkyou Powerful Pro Yakyuu 3 plays them, with 8 voices' % n, 'and 64 KB of sound memory.', '', 'Every track is its own arrangement: tune, bass, backing, drums, chords and form are the GBA song\'s own notes. No track is', 'modelled on a particular SNES song. The SNES games with this driver are examples for the sound: each track takes its', 'instruments and drum kit from one game and keeps them throughout; levels, panning, vibrato and the soft echo behind the tune', 'follow what is usual in all 719 songs of those games.', '', 'Tracks with the sounds of each SNES game:'] + ['  %3d  %s' % (v, world.TITLE[g]) for g, v in c.most_common()] + ['', 'Track, length of one pass, and the SNES game its sounds come from:', '']
    return '\r\n'.join(L + T) + '\r\n'


def main():
    a = sys.argv[1:]; B = pickle.load(open(a[0] + '/built.pkl', 'rb')); out = a[2]; os.makedirs(out, exist_ok=True)
    for k in a[3:] or ppk.GAMES:
        N = ppk.NAME[k]; F = [(None, '%s/About this set.txt' % N)]
        for i in range(1, len(ref.L[k]) + 1): nm = '%02d %s' % (i, ref.L[k][i - 1]['label']); F += [(os.path.join(a[0], k, nm + '.spc'), '%s/SPC/%s.spc' % (N, nm))]
        F += [(os.path.join(a[1], k, 'MP3', '%02d %s.mp3' % (i, x['label'])), '%s/MP3/%02d %s.mp3' % (N, i, x['label'])) for i, x in enumerate(ref.L[k], 1)]; parts = [[]]; n = 0
        for f, t in F:
            s = (os.path.getsize(f) if f else 20000) * (1 if t.endswith('.mp3') else .6)
            if n + s > LIM: parts.append([]); n = 0
            parts[-1].append((f, t)); n += s
        for j, q in enumerate(parts):
            z = '%s/%s [Konami SNES driver, own arrangements]%s.zip' % (out, N, ' part %d of %d' % (j + 1, len(parts)) if len(parts) > 1 else '')
            with zipfile.ZipFile(z, 'w') as h:
                for f, t in q:
                    if f is None: h.writestr(t, about(k, B), zipfile.ZIP_DEFLATED)
                    else: h.write(f, t, zipfile.ZIP_STORED if t.endswith('.mp3') else zipfile.ZIP_DEFLATED)
            assert zipfile.ZipFile(z).testzip() is None and os.path.getsize(z) < 1e8; print(os.path.basename(z), len(q), 'files', round(os.path.getsize(z) / 1e6, 1), 'MB')


if __name__ == '__main__': main()
