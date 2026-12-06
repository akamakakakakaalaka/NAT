import sys, numpy as np, librosa, soundfile as sf
def mono(p, sr=22050):
    y, s = librosa.load(p, sr=sr, mono=True); return y
a = mono(sys.argv[1]); b = mono(sys.argv[2]); sr = 22050
if len(sys.argv) > 3: b = librosa.effects.time_stretch(b, rate=float(sys.argv[3]))   # GAX tempo / MIDI tempo
# align by onset envelope xcorr
oa = librosa.onset.onset_strength(y=a, sr=sr, hop_length=256); ob = librosa.onset.onset_strength(y=b, sr=sr, hop_length=256)
n = min(len(oa), len(ob)); X = np.correlate(ob[:n] - ob[:n].mean(), oa[:n] - oa[:n].mean(), 'full'); W = int(2.0 * sr / 256); m0 = n - 1; lag = int(np.argmax(X[m0 - W:m0 + W + 1])) - W   # within +-2 s
print('lag (ms, b behind a)', lag * 256 / sr * 1000)
sh = lag * 256
if sh > 0: b = b[sh:]
else: a = a[-sh:]
n = min(len(a), len(b)); a, b = a[:n], b[:n]
# drift: lag per 20 s window
for w0 in range(0, int(n / sr) - 20, 20):
    s0 = w0 * sr; s1 = s0 + 20 * sr
    o1 = librosa.onset.onset_strength(y=a[s0:s1], sr=sr, hop_length=128); o2 = librosa.onset.onset_strength(y=b[s0:s1], sr=sr, hop_length=128)
    X = np.correlate(o2 - o2.mean(), o1 - o1.mean(), 'full'); m = len(o1) - 1; win = 40
    l = np.argmax(X[m - win:m + win + 1]) - win; print(' window', w0, 's lag ms', round(l * 128 / sr * 1000, 1))
ca = librosa.feature.chroma_cqt(y=a, sr=sr, hop_length=2048); cb = librosa.feature.chroma_cqt(y=b, sr=sr, hop_length=2048)
cos = (ca * cb).sum(0) / (np.linalg.norm(ca, axis=0) * np.linalg.norm(cb, axis=0) + 1e-9)
print('chroma cos mean', cos.mean().round(3), 'p10', np.percentile(cos, 10).round(3))
rng = np.random.default_rng(0); perm = rng.permutation(ca.shape[1])
print('shuffled baseline', ((ca[:, perm] * cb).sum(0) / (np.linalg.norm(ca[:, perm], axis=0) * np.linalg.norm(cb, axis=0) + 1e-9)).mean().round(3))
Ma = librosa.amplitude_to_db(librosa.feature.melspectrogram(y=a, sr=sr, n_mels=64, hop_length=1024) + 1e-10)
Mb = librosa.amplitude_to_db(librosa.feature.melspectrogram(y=b, sr=sr, n_mels=64, hop_length=1024) + 1e-10)
Ma -= Ma.max(); Mb -= Mb.max()
print('mel band level diff (dB, b - a) per 8 bands:', np.round([(Mb[i:i + 8].mean() - Ma[i:i + 8].mean()) for i in range(0, 64, 8)], 1))
ea = librosa.feature.rms(y=a, hop_length=2048)[0]; eb = librosa.feature.rms(y=b, hop_length=2048)[0]
print('loudness envelope corr', np.corrcoef(20 * np.log10(ea + 1e-5), 20 * np.log10(eb + 1e-5))[0, 1].round(3))
mc = np.mean([np.corrcoef(Ma[:, i], Mb[:, i])[0, 1] for i in range(Ma.shape[1]) if Ma[:, i].std() > 0 and Mb[:, i].std() > 0])
print('mel frame corr', round(mc, 3))
