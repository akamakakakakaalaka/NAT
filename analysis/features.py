#!/usr/bin/env python3
"""Per-track statistics for comparing GBA sound drivers.

usage: features.py <jobs.jsonl> <out.jsonl> [-j N]
jobs: {"group": ..., "game": ..., "file": path, "length": s, "skip": s}

Each track is rendered with tools/gsf2wav (32768 Hz, first FEATURE_SECONDS (default 20) s of music, no fade),
with --io (sound/timer/DMA registers every frame) and --timers (timer reload values,
sampled by single-stepping). Results are appended as JSON lines, so the run can resume.
"""
import json, os, subprocess, sys, tempfile, warnings
import numpy as np
from concurrent.futures import ProcessPoolExecutor

warnings.filterwarnings('ignore')
GSF2WAV = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools', 'gsf2wav')
SR = 32768
SECONDS = float(os.environ.get('FEATURE_SECONDS', '20'))   # music analysed per track
BANDS = [(0, 150), (150, 600), (600, 2400), (2400, 6000), (6000, 10000), (10000, 16384)]


def audio_stats(x):
    import librosa
    L, R = x[:, 0], x[:, 1]
    m = (L + R) / 2
    s = (L - R) / 2
    eps = 1e-12
    f = {}
    rms = np.sqrt(np.mean(m ** 2) + eps)
    f['rms_dbfs'] = 20 * np.log10(rms)
    pk = np.max(np.abs(x)) + eps
    f['peak_dbfs'] = 20 * np.log10(pk)
    f['crest_db'] = f['peak_dbfs'] - f['rms_dbfs']
    w = int(0.4 * SR)
    seg = m[: len(m) // w * w].reshape(-1, w)
    sdb = 10 * np.log10(np.mean(seg ** 2, axis=1) + eps)
    f['silence_frac'] = float(np.mean(sdb < -50))
    act = sdb[sdb > -70]
    f['loudness_range_db'] = float(np.percentile(act, 95) - np.percentile(act, 10)) if len(act) > 5 else 0.0
    S = np.abs(librosa.stft(m, n_fft=2048, hop_length=1024)) + eps   # one STFT feeds every spectral feature
    freqs = librosa.fft_frequencies(sr=SR, n_fft=2048)
    P = S ** 2
    tot = P.sum(axis=0)
    loud = tot > np.percentile(tot, 20)            # ignore near-silent frames for spectral shape
    cen = (freqs[:, None] * P).sum(0) / tot
    f['centroid_hz'] = float(np.mean(cen[loud]))
    f['centroid_std_hz'] = float(np.std(cen[loud]))
    f['bandwidth_hz'] = float(np.mean(np.sqrt(((freqs[:, None] - cen) ** 2 * P).sum(0) / tot)[loud]))
    cum = np.cumsum(P, axis=0) / tot
    f['rolloff85_hz'] = float(np.mean(freqs[np.argmax(cum >= 0.85, axis=0)][loud]))
    f['flatness'] = float(np.mean((np.exp(np.mean(np.log(S), 0)) / np.mean(S, 0))[loud]))
    for lo, hi in BANDS:
        sel = (freqs >= lo) & (freqs < hi)
        f[f'band_{lo}_{hi}'] = float(P[sel].sum() / P.sum())
    f['zcr'] = float(np.mean(np.abs(np.diff(np.sign(m))) > 0))
    f['stereo_corr'] = float(np.corrcoef(L, R)[0, 1]) if np.std(L) > 0 and np.std(R) > 0 else 1.0
    f['side_mid_db'] = float(10 * np.log10((np.mean(s ** 2) + eps) / (np.mean(m ** 2) + eps)))
    mel_db = librosa.power_to_db(librosa.feature.melspectrogram(S=P, sr=SR, n_mels=40))
    oenv = librosa.onset.onset_strength(S=mel_db, sr=SR, hop_length=1024)   # reuses the same spectrogram
    ons = librosa.onset.onset_detect(onset_envelope=oenv, sr=SR, hop_length=1024)
    f['onset_rate'] = len(ons) / (len(m) / SR)
    f['tempo_bpm'] = float(np.atleast_1d(librosa.feature.tempo(onset_envelope=oenv, sr=SR, hop_length=1024))[0])
    mf = librosa.feature.mfcc(S=mel_db, n_mfcc=13)
    for i in range(13):
        f[f'mfcc{i + 1}'] = float(np.mean(mf[i][loud]))
    ch = librosa.feature.chroma_stft(S=P, sr=SR, tuning=0.0)   # tuning estimation crashes numba here
    f['chroma_clarity'] = float(np.mean((ch.max(0) / (ch.sum(0) + eps))[loud]))
    return f


def driver_stats(io, tm):
    f = {}
    if len(io) == 0:
        return f
    sl, sh, sx, bias = io[:, 0], io[:, 1], io[:, 2], io[:, 3]
    d1, d2 = io[:, 8], io[:, 9]
    fifo1 = ((d1 & 0x8000) != 0) & ((d1 & 0x3000) == 0x3000)
    fifo2 = ((d2 & 0x8000) != 0) & ((d2 & 0x3000) == 0x3000)
    ds = fifo1 | fifo2
    f['ds_active_frac'] = float(np.mean(ds))
    a_on = (sh & 0x0300) != 0
    b_on = (sh & 0x3000) != 0
    both = a_on & b_on & ds
    if np.any(ds):
        f['ds_two_timers_frac'] = float(np.mean((((sh >> 10) & 1) != ((sh >> 14) & 1))[both])) if np.any(both) else 0.0
        a_lr = (sh >> 8) & 3
        b_lr = (sh >> 12) & 3
        f['ds_split_stereo_frac'] = float(np.mean((((a_lr == 1) & (b_lr == 2)) | ((a_lr == 2) & (b_lr == 1)))[ds]))
        f['ds_mono_both_sides_frac'] = float(np.mean(((a_lr == 3) | (b_lr == 3))[ds]))
        f['ds_vol_full_frac'] = float(np.mean((((sh >> 2) & 3) == 3)[ds]))
    for c in range(4):
        f[f'psg{c + 1}_active_frac'] = float(np.mean((sx >> c) & 1))
    f['psg_master_vol'] = float(np.mean(np.array([0.25, 0.5, 1.0, 1.0])[sh & 3]))
    f['psg_any_active_frac'] = float(np.mean((sx & 0xF) != 0))
    f['bias_resolution'] = float(np.median((bias >> 14) & 3))
    rates = []
    for rec in tm:
        for t in range(2):
            mn, mx, n = rec[3 * t], rec[3 * t + 1], rec[3 * t + 2]
            if n > 100 and mx > mn:
                rates.append(16777216.0 / (65536 - int(mn)))
    if rates:
        f['ds_rate_hz'] = float(np.median(rates))
        f['ds_rate_spread'] = float(max(rates) / min(rates))
    return f


def one(job):
    try:
        return _one(job)
    except Exception as e:
        return dict(job, error=f'{type(e).__name__}: {e}')


def _one(job):
    with tempfile.TemporaryDirectory() as td:
        wav, io, tm = (os.path.join(td, n) for n in ('o.wav', 'io.bin', 'tm.bin'))
        skip = float(job.get('skip') or 0)
        secs = min(float(job['length']), skip + SECONDS)
        r = subprocess.run([GSF2WAV, job['file'], wav, str(SR), f'{secs:.3f}', '0', '--io', io, '--timers', tm],
                           capture_output=True)
        if r.returncode or not os.path.exists(wav):
            return dict(job, error='render failed')
        x = np.fromfile(wav, dtype=np.int16)[22:].astype(np.float32).reshape(-1, 2) / 32768.0
        if len(x) < SR * 5 or np.max(np.abs(x)) < 1e-3:
            return dict(job, error='silent or too short')
        out = dict(job)
        out.update(audio_stats(x))
        iod = np.fromfile(io, dtype=np.uint16).reshape(-1, 10) if os.path.exists(io) else np.zeros((0, 10), np.uint16)
        skipf = int(skip * 59.7275)
        tmd = np.fromfile(tm, dtype=np.uint16).reshape(-1, 6) if os.path.exists(tm) else np.zeros((0, 6), np.uint16)
        out.update(driver_stats(iod[skipf:], tmd))
        out['length_s'] = float(job['length'])
        return out


def main():
    jobs = [json.loads(l) for l in open(sys.argv[1])]
    outp = sys.argv[2]
    nj = int(sys.argv[sys.argv.index('-j') + 1]) if '-j' in sys.argv else os.cpu_count()
    done = set()
    if os.path.exists(outp):
        for l in open(outp):
            try: done.add(json.loads(l)['file'])
            except Exception: pass
    todo = [j for j in jobs if j['file'] not in done]
    print(f'{len(jobs)} jobs, {len(done)} done, {len(todo)} to go', flush=True)
    with open(outp, 'a') as o, ProcessPoolExecutor(nj) as ex:
        for i, res in enumerate(ex.map(one, todo, chunksize=4), 1):
            o.write(json.dumps(res, default=float) + '\n')
            if i % 200 == 0:
                o.flush(); print('progress', i, flush=True)
    print('DONE', flush=True)


if __name__ == '__main__':
    main()
