"""Find songs a GSF set leaves out, for the games whose sequencer is KCE Osaka's MP2000 variant.
Every minigsf of these sets writes one song id at one place in the game; this rebuilds the same minigsf for
every other id and measures what the game plays (RMS over time).
usage: probe.py <set dir> <out.json> [max_id]"""
import sys, os, glob, json, struct, zlib, subprocess, tempfile, wave
from concurrent.futures import ThreadPoolExecutor
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
G2W = os.path.join(HERE, '..', '..', 'tools', 'gsf2wav')
sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools', 'trace'))
from psf import load


def write_psf(path, lib, off, data):
    prog = struct.pack('<III', 0x08000000, off, len(data)) + data
    z = zlib.compress(prog, 9)
    open(path, 'wb').write(b'PSF\x22' + struct.pack('<III', 0, len(z), zlib.crc32(z)) + z + b'[TAG]_lib=' + lib.encode() + b'\nlength=0:30\nfade=0\n')


def measure(wav, sr=16000, win=0.5):
    w = wave.open(wav); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).mean(1)
    n = int(sr * win); k = len(a) // n
    r = np.sqrt((a[:k * n].reshape(k, n) ** 2).mean(1)) if k else np.zeros(1)
    return r


def main(d, outp, max_id=None):
    mgs = sorted(glob.glob(glob.escape(d) + '/*.minigsf'))
    lib = os.path.basename(glob.glob(glob.escape(d) + '/*.gsflib')[0])
    offs = set(); ids = []; lens = set()
    for m in mgs:
        e, off, data, tg = load(m); offs.add(off); lens.add(len(data)); ids.append(int.from_bytes(data[:2], 'little'))
    assert len(offs) == 1 and len(lens) == 1, (offs, lens)
    off = offs.pop(); n = lens.pop(); known = set(ids)
    hi = max_id or min(max(ids) + 64, 400)
    tmp = tempfile.mkdtemp(prefix='kprobe')
    os.symlink(os.path.realpath(os.path.join(d, lib)), os.path.join(tmp, lib))
    todo = [i for i in range(0, hi) if i not in known]
    def run(i):
        mg = os.path.join(tmp, f'{i}.minigsf'); wav = os.path.join(tmp, f'{i}.wav')
        write_psf(mg, lib, off, i.to_bytes(2, 'little') + b'\0' * (n - 2))
        subprocess.run([G2W, mg, wav, '16000', '14', '0'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        r = measure(wav) if os.path.exists(wav) else np.zeros(1)
        for p in (mg, wav):
            if os.path.exists(p): os.remove(p)
        return i, [round(float(x), 1) for x in r]
    with ThreadPoolExecutor(4) as ex: res = dict(ex.map(run, todo))
    # a baseline: the same game with a silent id (max_id) shows what the boot itself plays
    json.dump(dict(set=os.path.basename(d), patch=hex(off), width=n, known=sorted(known), probes=res), open(outp, 'w'))
    loud = {i: r for i, r in res.items() if max(r[8:] or [0]) > 40}
    print(os.path.basename(d)[:50], 'known', len(known), 'range 0..%d' % hi, 'audible unlisted', sorted(loud))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else None)
