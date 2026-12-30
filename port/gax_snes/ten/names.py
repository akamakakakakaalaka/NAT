"""Other track names for finished games (names.json: game -> {file name as rendered: file name wanted}): files, order, titles inside the MP3s and the game's json. names.py <out dir>
The renderer keeps the names it knows: they seed the arrangement. Safe to run twice."""
import os, sys, json


def frame(k, s): b = b'\x03' + s.encode() + b'\x00'; return k.encode() + size(len(b)) + b'\x00\x00' + b
def size(n): return bytes((n >> s) & 127 for s in (21, 14, 7, 0))


def retag(b, title, track):
    """a new title and track number in an ID3v2.4 tag; every other frame and the sound stay as they are"""
    assert b[:4] == b'ID3\x04'; q = lambda x: x[0] << 21 | x[1] << 14 | x[2] << 7 | x[3]; end = 10 + q(b[6:10]); i = 10; o = b''
    while i + 10 <= end and b[i]:
        n = 10 + q(b[i + 4:i + 8]); k = b[i:i + 4]; o += b[i:i + n] if k not in (b'TIT2', b'TRCK') else frame('TIT2', title) if k == b'TIT2' else frame('TRCK', str(track)); i += n
    return b'ID3\x04\x00\x00' + size(len(o)) + o + b[end:]


def main(out):
    for g, M in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'names.json'))).items():
        p = '%s/%s.json' % (out, g)
        if not os.path.exists(p): print(g, 'not there yet'); continue
        R = json.load(open(p)); D = {r['name'] for r in R if 'len' in r}
        if D == set(M.values()): print(g, 'has its names'); continue
        assert D == set(M) and len(set(M.values())) == len(M), g; d = '%s/%s/' % (out, g); B = {r['name']: open(d + r['name'] + '.mp3', 'rb').read() for r in R}
        for r in R:
            n = M[r['name']]; B[r['name']] = (n, retag(B[r['name']], n[4:], int(n[:2]))); r['title'] = n[4:]
        for k in B: os.remove(d + k + '.mp3')
        for n, b in B.values(): open(d + n + '.mp3', 'wb').write(b)
        for r in R: r['name'] = M[r['name']]
        json.dump(R, open(p, 'w')); print(g, len(R), 'renamed')


if __name__ == '__main__': main(sys.argv[1])
