"""Per-sample pitch-class correction from the original audio: for every pitched source sample, the shift
(0-11 semitones) that best aligns its notes' pitch classes with the chroma of the original render,
summed over every song that uses it. Catches samples whose PCM pitch estimate locked onto a harmonic.
usage: tune.py <src set dir> <work dir with transcripts.pkl>   -> <work>/sample_shift.json"""
import sys, os, json, pickle, subprocess, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import render as R


def main(src, work, seconds=60):
    T = pickle.load(open(os.path.join(work, 'transcripts.pkl'), 'rb'))
    score = collections.defaultdict(lambda: np.zeros(12)); count = collections.Counter()
    hop = 2048
    for s in T:
        N = [n for n in s['notes'] if n['kind'] == 'pcm' and n['midi'] is not None]
        if len(N) < 20: continue
        wav = os.path.join(work, '_tune.wav')
        subprocess.run([R.G2W, os.path.join(src, s['file']), wav, str(R.SR), str(seconds), '0'], check=True, stdout=subprocess.DEVNULL)
        C = R.chroma(R.rd(wav), hop=hop); os.remove(wav)
        nf = C.shape[1]
        by = collections.defaultdict(lambda: np.zeros((12, nf)))
        for n in N:
            a = int(n['f0'] * R.SR / R.FPS / hop); b = int(n['f1'] * R.SR / R.FPS / hop) + 1
            if a >= nf: continue
            by[n['wave']][int(round(n['midi'])) % 12, a:min(b, nf)] += 1
        for w, A in by.items():
            if len(set(int(round(n['midi'])) for n in N if n['wave'] == w)) < 3: continue   # drums
            A = A - A.mean(0, keepdims=True); act = np.abs(A).sum(0) > 0
            for k in range(12):
                score[w][k] += float((np.roll(A, k, 0)[:, act] * C[:, act]).sum())
            count[w] += int(act.sum())
    out = {}
    for w, sc in score.items():
        k = int(np.argmax(sc)); k = k - 12 if k > 6 else k
        margin = float((sc.max() - sc[0]) / (np.abs(sc).max() + 1e-9))
        if k != 0 and margin > 0.2 and count[w] > 40:
            out[hex(w)] = k
        print(hex(w), 'best shift', k, 'frames', count[w], 'margin', round(margin, 2))
    json.dump(out, open(os.path.join(work, 'sample_shift.json'), 'w'), indent=1)
    return out


if __name__ == '__main__':
    print(main(sys.argv[1], sys.argv[2]))
