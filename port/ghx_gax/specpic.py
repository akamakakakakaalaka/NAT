"""side-by-side constant-Q spectrograms (for eyeballing arrangement vs original vs model)."""
import sys, numpy as np, librosa, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
def cq(p, t0, dur, tuning):
    y, sr = librosa.load(p, sr=22050, mono=True, offset=t0, duration=dur)
    C = np.abs(librosa.cqt(y, sr=sr, hop_length=256, fmin=librosa.note_to_hz('C2'), n_bins=72, tuning=tuning))
    return librosa.amplitude_to_db(C, ref=np.max)
if __name__ == '__main__':
    out, t0, dur = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]); items = sys.argv[4:]
    fig, ax = plt.subplots(len(items), 1, figsize=(14, 3.2 * len(items)), dpi=80)
    for a, it in zip(np.atleast_1d(ax), items):
        path, label, tun = it.split('|')
        D = cq(path, t0, dur, float(tun))
        a.imshow(D, origin='lower', aspect='auto', vmin=-60, vmax=0, cmap='magma', extent=[t0, t0 + dur, 0, 72])
        a.set_yticks(range(0, 72, 12)); a.set_yticklabels([f'C{o}' for o in range(2, 8)]); a.set_title(label, fontsize=10)
    plt.tight_layout(); plt.savefig(out)
