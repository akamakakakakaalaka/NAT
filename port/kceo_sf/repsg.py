"""Replace the PSG notes of the transcripts with register-level ones (capture.psg_from_registers), which work for all
four layouts of the KCE Osaka PSG voice struct.
usage: repsg.py <trans dir>"""
import sys, os, glob, pickle
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'gun_arr')); sys.path.insert(0, os.path.join(HERE, '..', 'kceo_rip'))
import capture, probe
PSG = ('sq1', 'sq2', 'wave', 'noise')


def one(args):
    set_dir, lib, s, tmp = args
    os.makedirs(tmp, exist_ok=True)
    mg = s['minigsf'] and os.path.join(set_dir, os.path.basename(s['minigsf']))
    if mg is None:
        link = os.path.join(tmp, lib)
        if not os.path.exists(link): os.symlink(os.path.realpath(os.path.join(set_dir, lib)), link)
        mg = os.path.join(tmp, f"s{s['song_id']}.minigsf")
        probe.write_psf(mg, lib, s['patch'], s['song_id'].to_bytes(2, 'little') + b'\0' * (s['width'] - 2))
    return capture.psg_from_registers(mg, s['frames'], os.path.join(tmp, f"r{s['song_id']}.bin"))


def main(tdir):
    for pk in sorted(glob.glob(os.path.join(tdir, '*.pkl'))):
        G = pickle.load(open(pk, 'rb'))
        if G.get('psg_registers'): continue
        with ProcessPoolExecutor(4) as pool:
            res = list(pool.map(one, [(G['set_dir'], G['lib'], s, os.path.join(tdir, '_rp', str(k % 4))) for k, s in enumerate(G['songs'])]))
        n = 0
        for s, ps in zip(G['songs'], res):
            s['notes'] = sorted([x for x in s['notes'] if x['kind'] not in PSG] + ps, key=lambda x: (x['f0'], str(x['ch'])))
            n += len(ps)
        G['psg_registers'] = True; G['psg_annotated'] = True
        pickle.dump(G, open(pk, 'wb'))
        print(G['game'], 'PSG notes', n, flush=True)


if __name__ == '__main__':
    main(sys.argv[1])
