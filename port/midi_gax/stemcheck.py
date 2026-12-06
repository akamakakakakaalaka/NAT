import sys, os, subprocess, collections, numpy as np, librosa
sys.path.insert(0, '.'); import style
who = sys.argv[1]; nch = style.COMPOSER[who]['nch']
for c in range(nch):
    os.environ['SOLO'] = str(c); d = f'stems/{who[0]}{c}'
    S, bank, s0, info = style.write(who, 'passport.mid', 'WDS.sf2', d)
    subprocess.run(['/home/user/NAT/tools/gsf2wav', f'{d}/passport_{who}.minigsf', f'{d}.wav', '32768', '133', '0'], check=True, capture_output=True)
    y, sr = librosa.load(f'{d}.wav', sr=22050)
    ch = librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=2048).mean(1); ch /= ch.max()
    exp = np.zeros(12); ins = collections.Counter()
    for n in style.LAST_PLACED:
        if n['gch'] == c and n['ch'] != 9: exp[n['p'] % 12] += min(n['end'] - n['row'], 8); ins[n['ins'][1]] += 1
    if exp.max() == 0: print(c, 'drums only'); continue
    exp /= exp.max()
    sh = [float(np.dot(np.roll(exp, k), ch)) for k in range(12)]
    print(c, dict(ins.most_common(4)), 'best shift', int(np.argmax(sh)), 'cos0 %.2f best %.2f' % (sh[0] / np.linalg.norm(exp) / np.linalg.norm(ch), max(sh) / np.linalg.norm(exp) / np.linalg.norm(ch)), flush=True)
import soundfile as sf
for c in range(nch):
    y, sr = sf.read(f'stems/{who[0]}{c}.wav'); y = y.mean(1) if y.ndim > 1 else y
    S = np.abs(np.fft.rfft(y)) ** 2; fr = np.fft.rfftfreq(len(y), 1 / sr); tot = S[fr > 20].sum() + 1e-12
    m = (fr > 20) & (fr < 400); top = np.sort(fr[m][np.argsort(S[m])[-4:]])
    print(c, 'rms %.1f' % (10 * np.log10(np.mean(y ** 2) + 1e-12)), 'share<60Hz %.2f' % (S[(fr > 20) & (fr < 60)].sum() / tot), 'low lines', np.round(top, 1))
