"""Compare ghxcore against the real driver's register log (gbs2wav --regs) for GBS songs built on the GHX bank."""
import sys, os, struct, subprocess, collections
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ghxcore
G = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../tools/gbs2wav')
DT = [('f', '<u4'), ('c', '<u4'), ('a', 'u1'), ('v', 'u1')]

def load(gbs):
    b = open(gbs, 'rb').read(); load = struct.unpack_from('<H', b, 6)[0]
    m = bytearray(0x10000); d = b[0x70:]; m[load:load + len(d)] = d[:0x10000 - load]
    return m, b

def stub_song(m, b, song):
    """our GBS stub: song table at 0x3F40 (bank, song index)"""
    return m[0x3F40 + 2 * song + 1]

def real(gbs, song, frames, tmp):
    subprocess.run([G, '--regs', gbs, tmp, str(song + 1), str(frames)], check=True, stdout=subprocess.DEVNULL)
    r = np.fromfile(tmp, DT); per = collections.defaultdict(list)
    for f, c, a, v in r: per[int(f)].append((int(a), int(v)))
    return per

def compare(gbs, song, frames=1200, idx=None, verbose=True):
    m, b = load(gbs)
    si = idx if idx is not None else stub_song(m, b, song)
    e = ghxcore.GHX(m, si)
    per = real(gbs, song, frames + 5, os.path.join(os.environ.get('WORK', '.'), '_r.bin'))
    fs = sorted(per)
    # first frame of play output: first frame with an NR13 write
    f0 = next(f for f in fs if any(a == 0x13 for a, v in per[f]))
    bad = 0; first = None
    for k in range(frames - 2):
        mine = e.play(); theirs = per.get(f0 + k, [])
        if mine != theirs:
            bad += 1
            if first is None:
                first = k
                if verbose:
                    print('frame', k); print(' mine  ', [(hex(a), hex(v)) for a, v in mine]); print(' driver', [(hex(a), hex(v)) for a, v in theirs])
    return bad, first

if __name__ == '__main__':
    gbs = sys.argv[1]; songs = [int(x) for x in sys.argv[2].split(',')]; n = int(sys.argv[3]) if len(sys.argv) > 3 else 1200
    for s in songs: print(gbs.split('/')[-1], s, compare(gbs, s, n))
