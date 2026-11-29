import sys, json, numpy as np, wave as wv
import gbregs as g
def env_vol(env, n):
    v0, up, per = env >> 4, env & 8, env & 7
    return [v0 if per == 0 else (min(15, v0 + int(f * 64 / 59.7275 / per)) if up else max(0, v0 - int(f * 64 / 59.7275 / per))) for f in range(n)]
def analyse(gbs_log, wavpath, order, seg_frames=240):
    r = np.fromfile(gbs_log, g.DT); n = int(r['f'].max()) + 2; F = g.frames(r, n)
    a = np.frombuffer(wv.open(wavpath).readframes(10**9), np.int16).astype(float).reshape(-1, 2).mean(1)
    spf = 48000 / 59.7275
    out = {}
    trig_frames = {c: [f for f in range(n) if F[f]['ch'][c]['trig']] for c in range(4)}
    # segment k starts at the k-th "first trigger" on its channel; find by scanning in order
    cursor = 0
    for i, ch, note in order:
        tf = next(f for f in trig_frames[ch] if f >= cursor)
        cursor = tf + seg_frames - 20
        N = 200
        pitch = []; vol = []; duty = []; noise = []; waves = set(); last_env = None; last_trig = tf; retrig = 0
        for f in range(tf, tf + N):
            st = F[f]['ch'][ch]
            if ch < 2:
                hz = g.hz_sq(st['freq']); pitch.append(g.midi(hz) if hz else None)
                if st['trig']:
                    if f > tf: retrig += 1
                    last_env = st['env']; last_trig = f
                vol.append(env_vol(last_env or st['env'], f - last_trig + 1)[-1]); duty.append(st['duty'])
            elif ch == 2:
                hz = g.hz_wave(st['freq']); pitch.append(g.midi(hz) if hz else None); waves.add(st['wave'])
                vol.append([0, 15, 8, 4][st['wvol']] * st['dac'])
            else:
                if st['trig']:
                    if f > tf: retrig += 1
                    last_env = st['env']; last_trig = f
                noise.append(st['noise']); vol.append(env_vol(last_env or st['env'], f - last_trig + 1)[-1])
        p0 = next((p for p in pitch if p is not None), None)
        offs = [round(p - p0, 2) if (p is not None and p0 is not None) else None for p in pitch]
        s0 = int(tf * spf); seg = a[s0:s0 + int(N * spf)]
        e = np.array([np.sqrt((seg[k:k + 480] ** 2).mean()) for k in range(0, len(seg) - 480, 480)]) + 1e-9
        el = 20 * np.log10(e / 32768); m = int(el.argmax())
        dec = next((k for k in range(m, len(el)) if el[k] < el[m] - 20), len(el)) * 10
        r_offs = sorted({round(o) for o in offs if o is not None})
        out[i] = dict(ch=ch, note=note, pitch0=round(p0, 2) if p0 else None, offsets=r_offs[:12],
                      vib=round(float(np.std([o for o in offs[:120] if o is not None])), 2) if offs and p0 else 0,
                      vol0=vol[0], vol_end=vol[-1], retrig=retrig, duty=sorted(set(duty)), waves=len(waves),
                      noise=sorted(set(noise))[:8], peak_db=round(float(el.max()), 1), decay_ms=dec,
                      sustain_db=round(float(np.median(el[30:60]) - el.max()), 1) if len(el) > 60 else None)
    return out
if __name__ == '__main__':
    order = json.load(open(sys.argv[3]))
    res = analyse(sys.argv[1], sys.argv[2], order)
    json.dump(res, open(sys.argv[4], 'w'), indent=1)
    for i, v in res.items():
        print('%2s ch%d n%2d p0 %6s offs %-24s vib %.2f vol %2d->%2d retrig %2d duty %s waves %d noise %s | peak %5.1f decay %4d sus %s' % (
            i, v['ch'], v['note'], v['pitch0'], str(v['offsets'])[:24], v['vib'], v['vol0'], v['vol_end'], v['retrig'], v['duty'], v['waves'], v['noise'][:4], v['peak_db'], v['decay_ms'], v['sustain_db']))
