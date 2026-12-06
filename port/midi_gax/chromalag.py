import sys, numpy as np, librosa
sr = 22050; hop = 512
a, _ = librosa.load(sys.argv[1], sr=sr); b, _ = librosa.load(sys.argv[2], sr=sr)
b = librosa.effects.time_stretch(b, rate=float(sys.argv[3]))
ca = librosa.feature.chroma_cqt(y=a, sr=sr, hop_length=hop); cb = librosa.feature.chroma_cqt(y=b, sr=sr, hop_length=hop)
ca /= np.linalg.norm(ca, axis=0) + 1e-9; cb /= np.linalg.norm(cb, axis=0) + 1e-9
best = []
for L in range(-130, 131):           # +-3 s
    x = ca[:, max(0, L):]; y = cb[:, max(0, -L):]; n = min(x.shape[1], y.shape[1])
    best.append(((x[:, :n] * y[:, :n]).sum(0).mean(), L))
best.sort(reverse=True); print('best lag s', round(best[0][1] * hop / sr, 3), 'chroma', round(best[0][0], 3), 'lag0', round([c for c, L in best if L == 0][0], 3))
