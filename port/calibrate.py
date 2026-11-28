#!/usr/bin/env python3
"""Match the port's per-channel loudness to the original MP2000 parts.
usage: calibrate.py <host.gba> <set_dir> <gsflib> <song_table> <songs> <workdir> [iterations] [opts.json]
Each iteration: build the port with solo headers, render every port channel group solo (square 1,
square 2, wave, noise, both PCM FIFOs) and every MP2000 track solo (first 45 s), compare RMS per group
against the power sum of the MP2000 tracks routed to it, and adjust the gains (median over songs). Prints and saves the final opts.json."""
import glob, json, math, os, struct, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'tools', 'trace'))
import mp2k, natsume_port as NP
from psf import load
GSF2WAV = os.path.join(HERE, '..', 'tools', 'gsf2wav')
RIP = os.path.join(HERE, '..', 'tools', 'rip_natsume.py')
SECS = 45
KEYS = {'0': ['gain0'], '1': ['gain1'], '2': [], '3': ['noise_gain'], 'pcm': ['pcm_gain', 'drum_gain']}   # wave: 4 fixed steps, mapped exactly
verbose = os.environ.get('CAL_VERBOSE') == '1'

def rms_db(wav):
    x = np.fromfile(wav, dtype=np.int16)[22:].astype(np.float64)
    return 10 * math.log10(np.mean(x ** 2) + 1e-9)

def main():
    host, sdir, lib, table, songs, work = sys.argv[1:7]
    iters = int(sys.argv[7]) if len(sys.argv) > 7 else 2
    opts = json.load(open(sys.argv[8])) if len(sys.argv) > 8 else {}
    os.makedirs(work, exist_ok=True)
    table_i = int(table, 0); song_list = [int(x, 0) for x in songs.split(',')]
    rom = mp2k.Rom(load(lib)[2])
    minis = sorted(glob.glob(glob.escape(sdir) + '/*.minigsf'))
    by_song = {}
    for m in minis:
        by_song[struct.unpack('<H', load(m)[2][:2])[0]] = m
    # original solo levels per MP2000 track, routed to slots
    target = {}
    for n in song_list:
        od = os.path.join(work, f'orig{n}')
        if not os.path.exists(os.path.join(od, 't0.wav')):
            subprocess.run([sys.executable, '-I', os.path.join(HERE, 'mp2k_solo.py'), sdir, lib, table, str(n), by_song[n], od, str(SECS)], check=True, capture_output=True)
        tr, _ = NP.collect(rom, mp2k.song_header(rom, table_i, n))
        for i, t in enumerate(tr):
            if not t['notes']: continue
            kinds = {}
            for nt in t['notes']: kinds[NP.ROUTE[nt['kind']]] = kinds.get(NP.ROUTE[nt['kind']], 0) + 1
            slot = max(kinds, key=kinds.get)
            g = 'pcm' if slot in (8, 9) else str(slot)
            p = 10 ** (rms_db(os.path.join(od, f't{i}.wav')) / 10)
            target.setdefault(n, {}); target[n][g] = target[n].get(g, 0) + p
    for it in range(iters):
        o = dict(opts, solos=True)
        gba, js = os.path.join(work, 'cal.gba'), os.path.join(work, 'cal.json')
        subprocess.run([sys.executable, '-I', os.path.join(HERE, 'natsume_port.py'), host, lib, table, songs, gba, js, json.dumps(o)], check=True, capture_output=True)
        info = json.load(open(js))
        idx = [v for d in info['songs'] for v in d['solo_songs'].values()]
        gd = os.path.join(work, f'calgsf{it}')
        subprocess.run([sys.executable, '-I', RIP, gba, gd, '0x2b0', '0x80758d8', str(min(idx)), str(max(idx)), '--literal'], check=True, capture_output=True)
        jobs = []
        for d in info['songs']:
            for g, si in d['solo_songs'].items():
                w = os.path.join(work, f'p{d["mp2k_song"]}_{g}.wav')
                jobs.append(subprocess.Popen([GSF2WAV, glob.glob(os.path.join(gd, f'*-{si:04d}.minigsf'))[0], w, '48000', str(SECS), '0'],
                                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
                if len(jobs) >= 8:
                    jobs.pop(0).wait()
        for j in jobs: j.wait()
        diffs = {}
        for d in info['songs']:
            n = d['mp2k_song']
            for g in d['solo_songs']:
                t = target.get(n, {}).get(g)
                if not t: continue
                dv = 10 * math.log10(t) - rms_db(os.path.join(work, f'p{n}_{g}.wav'))
                diffs.setdefault(g, []).append(dv)
                if verbose: print(f'  song {n:>3} group {g:>3}: {dv:+.1f} dB')
        med = {g: float(np.median(v)) for g, v in diffs.items()}
        print(f'iteration {it}: dB to add per group', {g: round(v, 1) for g, v in sorted(med.items())}, flush=True)
        for g, dv in med.items():
            for k in KEYS[g]:
                opts[k] = opts.get(k, 1.0) * 10 ** (dv / 20)
    opts.pop('solos', None)
    json.dump(opts, open(os.path.join(work, 'opts.json'), 'w'), indent=1)
    print('opts', json.dumps({k: round(v, 3) for k, v in opts.items()}))

if __name__ == '__main__':
    main()
