import os, mido, subprocess, sys, json, numpy as np, soundfile as sf, librosa
m = mido.MidiFile('passport.mid'); H = "../gaxrom/sets/Herbie - Fully Loaded (USA)"
res = {}; GM = sys.argv[1]
for c in range(10):
    mm = mido.MidiFile(ticks_per_beat=m.ticks_per_beat); tr = mido.MidiTrack(); mm.tracks.append(tr); acc = 0
    for e in m.tracks[0]:
        acc += e.time
        if hasattr(e, 'channel') and e.channel != c: continue
        tr.append(e.copy(time=acc)); acc = 0
    p = f'solo/ch{c}.mid'; mm.save(p)
    subprocess.run(['fluidsynth', '-ni', '-R', '0', '-C', '0', '-g', '0.6', '-r', '32768', '-F', f'solo/ref{c}.wav', 'WDS.sf2', p], capture_output=True)
    subprocess.run(['python3', 'faithful.py', p, 'WDS.sf2', H, f'solo/g{c}', '31'], capture_output=True, env=dict(os.environ, GMAX=GM))
    subprocess.run(['/home/user/NAT/tools/gsf2wav', f'solo/g{c}/passport_faithful.minigsf', f'solo/gax{c}.wav', '32768', '125', '0'], capture_output=True)
    r = {}
    for k in ('ref', 'gax'):
        y, sr = librosa.load(f'solo/{k}{c}.wav', sr=22050)
        r[k] = float(20 * np.log10(np.sqrt(np.mean(y ** 2)) + 1e-9))
        S = np.abs(librosa.stft(y, n_fft=2048)) ** 2; f = librosa.fft_frequencies(sr=22050, n_fft=2048)
        r[k + '_cent'] = float((S.sum(1) * f).sum() / S.sum())
    res[c] = r; print(c, {k: round(v, 1) for k, v in r.items()}, 'diff', round(r['gax'] - r['ref'], 1), flush=True)
json.dump(res, open('solo/levels.json', 'w'))
