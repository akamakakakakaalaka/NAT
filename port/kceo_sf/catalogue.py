"""Every instrument the KCE Osaka-variant games' music uses, with how the games use it.

PCM: each sample (8-bit, its header rate = the playback rate at MIDI key 60 + the sample's tuning offset),
  its loop, and from the transcripts: note count, songs, pitch range, durations, the median envelope (per
  frame, mixer envelope 0-255), level, pan, and whether it plays pitched or as a fixed-pitch hit.
PSG: pulse (duty from SOUND1CNT_H / SOUND2CNT_L), wave (16-byte pattern from the engine's table at +0x1F),
  noise (SOUND4CNT_H settings), read from the I/O registers on the frame after each note starts.
usage: catalogue.py <trans dir> <out dir>   ->  <out>/catalogue.json, <out>/pcm/<game>_<addr>.npy"""
import sys, os, glob, json, pickle, struct, collections, subprocess, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'gun_arr')); sys.path.insert(0, os.path.join(HERE, '..', 'kceo_rip'))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools', 'trace'))
import capture, probe
from psf import load
FPS = 59.7275
WAVE_SIG = bytes.fromhex('0123456789abcdeffedcba9876543210123456ffff9955000000220000000000')


def wave_table(rom):
    """the engine's 16-byte wave patterns (shared by every game; used entries survive JoshW's zeroing)"""
    p = rom.find(WAVE_SIG)
    if p < 0:
        p = rom.find(bytes.fromhex('02468acefdb9753102468acefdb97531')) - 32
    if p < 0: return {}
    return {i: rom[p + 16 * i:p + 16 * i + 16].hex() for i in range(16) if any(rom[p + 16 * i:p + 16 * i + 16])}


def psg_key(n):
    """pulse: duty + hardware envelope ('2d7' = 50 %, decreasing every 7/64 s; '2s' = held); noise: NR43 + envelope"""
    e = n.get('nrenv', 0) or 0; step = e & 7; up = (e >> 3) & 1
    env = 's' if step == 0 else ('u' if up else 'd') + str(step)
    if n['kind'] == 'noise': return f"{n.get('nr43', 0) or 0:02x}{env}"
    return f"{n.get('duty', 2)}{env}"


def io_trace(mg, frames, tmp):
    rows = capture.probe(mg, frames, 0x04000060, 8, tmp)
    return [struct.unpack('<8I', r) for r in rows]


def psg_regs(song, set_dir, lib, tmpdir):
    """annotate the song's PSG notes with their register settings"""
    ps = [n for n in song['notes'] if n['kind'] in ('sq1', 'sq2', 'wave', 'noise')]
    if not ps: return
    mg = song['minigsf'] and os.path.join(set_dir, os.path.basename(song['minigsf']))
    if mg is None:
        link = os.path.join(tmpdir, lib)
        if not os.path.exists(link): os.symlink(os.path.realpath(os.path.join(set_dir, lib)), link)
        mg = os.path.join(tmpdir, f"s{song['song_id']}.minigsf")
        probe.write_psf(mg, lib, song['patch'], song['song_id'].to_bytes(2, 'little') + b'\0' * (song['width'] - 2))
    last = max(n['f0'] for n in ps) + 3
    io = io_trace(mg, min(song['frames'], last), os.path.join(tmpdir, 'io.bin'))
    for n in ps:
        r = io[min(len(io) - 1, n['f0'] + 1)]
        w = lambda a: (r[(a - 0x60) // 4] >> (16 * (((a - 0x60) % 4) // 2))) & 0xFFFF
        if n['kind'] == 'sq1': n['duty'] = (w(0x62) >> 6) & 3; n['nrenv'] = w(0x62) >> 8
        elif n['kind'] == 'sq2': n['duty'] = (w(0x68) >> 6) & 3; n['nrenv'] = w(0x68) >> 8
        elif n['kind'] == 'wave': n['wavevol'] = (w(0x72) >> 13) & 7
        else: n['nr43'] = w(0x7C) & 0xFF; n['nrenv'] = w(0x78) >> 8


def main(tdir, out):
    os.makedirs(os.path.join(out, 'pcm'), exist_ok=True)
    cat = dict(pcm={}, pulse={}, wave={}, noise={}, games={})
    pooled = {}                      # the wave table is shared engine data: fill zeroed entries from the other games
    for pk in sorted(glob.glob(os.path.join(tdir, '*.pkl'))):
        G = pickle.load(open(pk, 'rb'))
        for k, v in wave_table(load(os.path.join(G['set_dir'], G['lib']))[2]).items(): pooled.setdefault(k, v)
    cat['pooled_wave_table'] = pooled
    for pk in sorted(glob.glob(os.path.join(tdir, '*.pkl'))):
        G = pickle.load(open(pk, 'rb')); game = G['game']
        rom = load(os.path.join(G['set_dir'], G['lib']))[2]
        tmpdir = os.path.join(out, '_tmp'); os.makedirs(tmpdir, exist_ok=True)
        if not G.get('psg_annotated'):
            for s in G['songs']: psg_regs(s, G['set_dir'], G['lib'], tmpdir)
            G['psg_annotated'] = True; pickle.dump(G, open(pk, 'wb'))
        wt = dict(pooled); wt.update(wave_table(rom))
        cat['games'][game] = dict(songs=len(G['songs']), wave_table=wt)
        use = collections.defaultdict(list)
        for si, s in enumerate(G['songs']):
            for n in s['notes']:
                if n['kind'] == 'pcm': use[('pcm', n['wave'])].append((si, n))
                elif n['kind'] in ('sq1', 'sq2'): use[('pulse', psg_key(n))].append((si, n))
                elif n['kind'] == 'wave': use[('wave', n.get('timbre', 0))].append((si, n))
                else: use[('noise', psg_key(n))].append((si, n))
        for (kind, key), lst in use.items():
            ns = [n for _, n in lst]
            mids = [n['midi'] for n in ns if n.get('midi') is not None]
            durs = [n['f1'] - n['f0'] for n in ns]
            L = 32
            envs = np.array([(list(n['env'][:L]) + [0] * L)[:L] for n in ns if n['env']], float)
            peak = np.maximum(envs.max(1, keepdims=True), 1e-9) if len(envs) else None
            curve = (np.median(envs / peak, 0)).round(3).tolist() if len(envs) else []
            st = dict(game=game, notes=len(ns), songs=len(set(si for si, _ in lst)),
                      midi_lo=float(min(mids)) if mids else None, midi_hi=float(max(mids)) if mids else None,
                      midi_med=float(np.median(mids)) if mids else None, distinct=len(set(round(m) for m in mids)),
                      dur_med=float(np.median(durs)), dur_p90=float(np.percentile(durs, 90)),
                      level_med=float(np.median([n['level'] for n in ns])), env_curve=curve,
                      channels=sorted(set(str(n['ch']) for n in ns))[:8])
            if kind == 'pcm':
                o = key - 0x08000000
                typ, sts, freq, loop, size = struct.unpack_from('<HHIII', rom, o)
                pcm = np.frombuffer(rom[o + 16:o + 16 + size], np.int8)
                fn = f"{game.replace(' ', '_').replace('&', 'and')}_{key:08x}.npy"
                np.save(os.path.join(out, 'pcm', fn), pcm)
                off = capture.sample_offset(rom, key)
                pans = [(n['lr'][1] - n['lr'][0]) / max(1, n['lr'][0] + n['lr'][1]) for n in ns if n.get('lr')]
                st.update(file=fn, rate=freq / 1024.0, looped=bool(sts & 0x4000), loop_start=loop, size=size, tuning_offset=off,
                          pan_med=float(np.median(pans)) if pans else 0.0,
                          pitched=st['distinct'] >= 3)
                cat['pcm'][f'{game}:{key:08x}'] = st
            elif kind == 'wave':
                st.update(pattern=wt.get(key), wavevol=collections.Counter(n.get('wavevol') for n in ns).most_common(1)[0][0])
                cat['wave'][f'{game}:{key}'] = st
            elif kind == 'pulse':
                st['vol_med'] = float(np.median([n['env'][0] for n in ns if n['env']]))
                cat['pulse'][f'{game}:{key}'] = st
            else:
                st['vol_med'] = float(np.median([n['env'][0] for n in ns if n['env']]))
                cat['noise'][f'{game}:{key}'] = st
        print(game, {k: sum(1 for x in cat[k].values() if x['game'] == game) for k in ('pcm', 'pulse', 'wave', 'noise')}, flush=True)
    json.dump(cat, open(os.path.join(out, 'catalogue.json'), 'w'), indent=1)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
