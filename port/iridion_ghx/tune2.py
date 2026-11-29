"""per-instrument tuning of Iridion 3D from channel solos: pitch class from chroma, octave from YIN,
noisiness from spectral flatness, all over each note's window (engine latency 8 frames)."""
import sys, os, json, collections, numpy as np, wave, librosa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gax1
SR = 22050; FPS = 59.7275; HOP = 256; LAT = 8
def load(p): return np.frombuffer(wave.open(p).readframes(10 ** 9), np.int16).astype(np.float32).reshape(-1, 2).mean(1) / 32768
def analyse_file(path):
    x = load(path)
    f0 = librosa.yin(x, fmin=40, fmax=2000, sr=SR, frame_length=2048, hop_length=HOP)
    C = librosa.feature.chroma_stft(y=x, sr=SR, hop_length=HOP, n_fft=2048, tuning=0.0)
    S = np.abs(librosa.stft(x, n_fft=1024, hop_length=HOP))
    flat = librosa.feature.spectral_flatness(S=S)[0]
    rms = librosa.feature.rms(S=S, frame_length=1024)[0]
    return f0, C, flat, rms
def measure(setdir, solodir, only=None):
    rom = gax1.Rom(setdir + '/AGB-AI3E-USA.gsflib'); per = collections.defaultdict(list)
    for name, p in gax1.song_pointers(setdir):
        if only and name[:2] not in only: continue
        s = gax1.song(rom, p); rows, ev, _ = gax1.timeline(s, max_passes=1)
        for c in range(len(ev)):
            path = f'{solodir}/{name[:2]}_{c}/s.wav'
            if not os.path.exists(path): continue
            f0, C, flat, rms = analyse_file(path)
            evs = ev[c]
            for k, e in enumerate(evs):
                if not e['note'] or e['note'] < 2: continue
                nxt = next((q['frame'] for q in evs[k + 1:] if q['note']), e['frame'] + 30)
                a = int((e['frame'] + LAT + 2) * SR / FPS / HOP); b = int((min(nxt, e['frame'] + 30) + LAT) * SR / FPS / HOP)
                if b <= a: b = a + 1
                if a >= len(rms): continue
                note = e['note'] + e['tr']
                seg_rms = float(rms[a:b].mean())
                if seg_rms < 0.003: continue
                pc = int(C[:, a:b].mean(1).argmax())
                fz = float(np.median(f0[a:b])); m = 69 + 12 * np.log2(fz / 440)
                ins = s['inst'].get(e['ins'])
                if ins is None: continue
                per[ins['addr']].append(dict(song=name[:2], ch=c, note=note, pc_off=(pc - note) % 12, yin_off=m - note,
                                             flat=float(flat[a:b].mean()), rms=seg_rms))
    res = {}
    for a, L in per.items():
        cnt = collections.Counter(d['pc_off'] for d in L); pc, k = cnt.most_common(1)[0]; share = k / len(L)
        # octave: YIN offsets that agree with the pitch class
        oct_c = [round((d['yin_off'] - pc) / 12) for d in L if abs(((d['yin_off'] - pc + 6) % 12) - 6) < 1]
        octv = collections.Counter(oct_c).most_common(1)[0][0] if oct_c else 0
        notes = [d['note'] for d in L]
        res[hex(a)] = dict(n=len(L), offset=pc + 12 * octv, pc_share=round(share, 2), yin_agree=round(len(oct_c) / len(L), 2),
                           flat=round(float(np.median([d['flat'] for d in L])), 3), rms=round(float(np.median([d['rms'] for d in L])), 4),
                           notes=(min(notes), int(np.median(notes)), max(notes)), songs=sorted({d['song'] for d in L}))
    return res
if __name__ == '__main__':
    res = measure(sys.argv[1], sys.argv[2], sys.argv[4:] or None)
    json.dump(res, open(sys.argv[3], 'w'), indent=1)
    for a, v in sorted(res.items(), key=lambda kv: -kv[1]['n']): print(a, v)
