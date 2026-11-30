"""Add the volume envelope of every PCM note (the per-frame volume trace the game's sequencer writes, through the release
tail) and the MP2000 mixer envelope bytes to the transcripts: the channel struct's attack, decay, sustain and
release bytes (+4..+7) and the pseudo-echo volume / length (+0x0C/+0x0D), read on the note's first frame.
MP2000 envelope per frame (60 Hz): attack adds `a` until 255; decay multiplies by d/256 until the level reaches s;
release multiplies by r/256. Multiplying is linear in dB, as SoundFont envelopes are, so they convert exactly.
usage: adsr_pass.py <trans dir> [skip game ...]"""
import sys, os, glob, pickle, struct
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'gun_arr')); sys.path.insert(0, os.path.join(HERE, '..', 'kceo_rip'))
import capture, probe


def one(args):
    set_dir, lib, s, tmp = args
    os.makedirs(tmp, exist_ok=True)
    pcm_notes = [n for n in s['notes'] if n['kind'] == 'pcm']
    if not pcm_notes: return {}
    mg = s['minigsf'] and os.path.join(set_dir, os.path.basename(s['minigsf']))
    if mg is None:
        link = os.path.join(tmp, lib)
        if not os.path.exists(link): os.symlink(os.path.realpath(os.path.join(set_dir, lib)), link)
        mg = os.path.join(tmp, f"s{s['song_id']}.minigsf")
        probe.write_psf(mg, lib, s['patch'], s['song_id'].to_bytes(2, 'little') + b'\0' * (s['width'] - 2))
    t = os.path.join(tmp, f"a{s['song_id']}.bin")
    si = capture.sound_info(mg, t)
    last = max(n['f1'] for n in pcm_notes) + 120
    rows = capture.probe(mg, min(s['frames'], last), si['addr'] + 0x50, 16 * si['maxchans'], t)
    out = {}
    for n in pcm_notes:
        f = min(n['f0'] + 1, len(rows) - 1); c = n['ch']
        b = rows[f][64 * c:64 * c + 64]
        if struct.unpack_from('<I', b, 0x24)[0] != n['wave']:
            b = rows[n['f0']][64 * c:64 * c + 64]
        # the volume the mixer applies, frame by frame: (left + right) x envelope / 255; through the note and its
        # release tail (until the channel stops or plays another note)
        tr = []
        for k in range(n['f0'], min(len(rows), n['f1'] + 120)):
            bb = rows[k][64 * c:64 * c + 64]
            st = bb[0]
            if k > n['f0'] and (st & 0x80 or struct.unpack_from('<I', bb, 0x24)[0] != n['wave'] or st == 0): break
            tr.append(int(round((bb[2] + bb[3]) * bb[9] / 255)))
        out[(n['f0'], c)] = ((b[4], b[5], b[6], b[7]), (b[0x0C], b[0x0D]), tr)
    return out


def main(tdir, skip):
    for pk in sorted(glob.glob(os.path.join(tdir, '*.pkl'))):
        G = pickle.load(open(pk, 'rb'))
        if G['game'] in skip or G.get('adsr2'): continue
        with ProcessPoolExecutor(4) as pool:
            res = list(pool.map(one, [(G['set_dir'], G['lib'], s, os.path.join(tdir, '_ad', str(k % 4))) for k, s in enumerate(G['songs'])]))
        n = 0
        for s, r in zip(G['songs'], res):
            for x in s['notes']:
                if x['kind'] == 'pcm' and (x['f0'], x['ch']) in r:
                    a, e, tr = r[(x['f0'], x['ch'])]
                    x['adsr'] = a; x['echo'] = e; x['vtrace'] = tr; n += 1
        G['adsr'] = G['adsr2'] = True; pickle.dump(G, open(pk, 'wb'))
        print(G['game'], 'PCM notes with ADSR', n, flush=True)


if __name__ == '__main__':
    main(sys.argv[1], set(sys.argv[2:]))
