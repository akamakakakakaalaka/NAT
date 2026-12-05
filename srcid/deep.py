"""Deep same-recording comparison between an SBM target sample and one candidate sample.

Works for candidates at any native rate (500 Hz .. 48 kHz), any bit depth (1..16 bit, PCM or ADPCM-decoded),
and any length (one tick .. minutes): the alignment searches every offset of the whole candidate.

Steps
 1. fine alignment: stretch refined to ~0.1 cent around the scan's stretch, offset over the full candidate,
    polarity (an inverted copy is still the same recording)
 2. equal footing: both signals cut to the band they share; the cleaner one quantised to the coarser one's step
 3. evidence
    - raw / detail (high-passed) / per-octave-band correlation
    - cross-validated FIR fit (an EQ is allowed, nothing else): residual SNR vs the target's own 8-bit floor
    - residual analysis: localised events (extra / missing thump, click, note), tonal leftovers, level-dependent
      leftovers (distortion / clipping / compression)
    - envelope: correlation, attack, decay slope, end level
    - harmonics (voiced targets): per-harmonic level differences
    - candidate fidelity: native band edge and resolution expressed in the target's pitch frame
 4. verdict: identical (ear-to-ear) / same recording with differences / similar but different recording
"""
import numpy as np, math
from fractions import Fraction
from scipy.signal import resample_poly, butter, sosfiltfilt, fftconvolve, firwin, welch

def stretch(x, s):
    fr = Fraction(float(s)).limit_denominator(512)
    if fr.numerator > 4000 or fr.denominator > 4000: fr = Fraction(float(s)).limit_denominator(96)
    if fr.numerator == fr.denominator: return np.asarray(x, float)
    return resample_poly(np.asarray(x, float), fr.numerator, fr.denominator)

def ncc_full(t, y):
    """normalised correlation of t against every window of y (y zero-padded so t can hang off either end).
    returns (r array, offset of r[0]) - offset can be negative (candidate starts after the target)."""
    n = len(t); pad = n // 4
    y = np.r_[np.zeros(pad), y, np.zeros(n)]
    c = fftconvolve(y, t[::-1], 'valid')
    cs = np.cumsum(np.r_[0, y * y]); en = np.sqrt(np.maximum(cs[n:n + len(c)] - cs[:len(c)], 0))
    r = c / (np.sqrt((t * t).sum()) * np.maximum(en, 1e-9)); r[en < 1e-6 * np.sqrt((t*t).sum())] = 0
    return r, -pad

def align(t, x, s0, span_cents=60):
    """refine stretch around s0 (coarse 5 cent grid, then 0.5, then 0.1 cent) using full-offset |NCC|"""
    def best_at(s):
        y = stretch(x, s); r, o0 = ncc_full(t, y); k = int(np.argmax(np.abs(r)))
        return abs(r[k]), s, k + o0, np.sign(r[k]) or 1.0
    grid = [s0 * 2 ** (c / 1200) for c in np.arange(-span_cents, span_cents + 0.1, 5)]
    best = max((best_at(s) for s in grid), key=lambda v: v[0])
    for step, n in ((0.5, 6), (0.1, 5)):
        grid = [best[1] * 2 ** (c / 1200) for c in np.arange(-n, n + 1) * step]
        best = max([best] + [best_at(s) for s in grid], key=lambda v: v[0])
    return dict(ncc=float(best[0]), stretch=float(best[1]), offset=int(best[2]), sign=float(best[3]))

def segment(x, a, n, s, off, sign):
    y = stretch(x, s) * sign
    out = np.zeros(n)
    lo, hi = max(0, off), min(len(y), off + n)
    if hi > lo: out[lo - off:hi - off] = y[lo:hi]
    cover = (hi - lo) / n if hi > lo else 0.0
    return out, cover

def band_edge(x, frac_db=-45):
    """highest frequency (fraction of Nyquist) whose smoothed level is within frac_db of the spectral peak"""
    x = np.asarray(x, float)
    if len(x) < 64 or not np.any(x): return 0.0
    f, P = welch(x, nperseg=min(1024, len(x)))
    P = np.convolve(P, np.ones(5) / 5, 'same'); L = 10 * np.log10(P + 1e-20); pk = L.max()
    ok = np.nonzero(L > pk + frac_db)[0]
    return float(f[ok[-1]] / 0.5) if len(ok) else 0.0

def resolution_bits(x):
    """resolution of the stored sample values: bits implied by the smallest step between distinct levels
    relative to the peak (8-bit PCM -> ~8, 16-bit -> up to 16; ADPCM-decoded data reads as its output width)"""
    x = np.asarray(x, float); pk = np.abs(x).max()
    if pk <= 0: return 0.0
    q = np.unique(np.round(x / pk * 2 ** 20))
    if len(q) < 3: return 1.0
    d = np.diff(q); d = d[d > 0]; step = np.percentile(d, 5)
    return float(min(16.0, math.log2(2 ** 21 / max(step, 1))))

def lowpass(x, fc):
    if fc >= 0.98: return x
    return sosfiltfilt(butter(8, max(fc, 0.02), 'low', output='sos'), x)

def highpass(x, fc):
    return sosfiltfilt(butter(4, min(max(fc, 0.01), 0.9), 'high', output='sos'), x)

def corr(a, b):
    a = a - a.mean(); b = b - b.mean(); d = math.sqrt((a @ a) * (b @ b))
    return float(a @ b / d) if d > 0 else 0.0

def fir_fit(y, t, taps=33, blk=128):
    """least-squares FIR mapping y -> t, fitted on even blocks, tested on odd blocks (and vice versa).
    returns (cv SNR dB, full-fit filter, fitted signal, train SNR dB)"""
    h = taps // 2; n = len(t)
    Y = np.stack([np.r_[np.zeros(max(0, k)), y[:n - k] if k >= 0 else y[-k:], np.zeros(max(0, -k))][:n]
                  for k in range(-h, h + 1)], 1)
    idx = np.arange(n); even = (idx // blk) % 2 == 0
    res = np.zeros(n)
    for tr in (even, ~even):
        if tr.sum() < taps * 3 or (~tr).sum() < 8: return 0.0, None, np.zeros(n), 0.0
        w, *_ = np.linalg.lstsq(Y[tr], t[tr], rcond=None)
        res[~tr] = t[~tr] - Y[~tr] @ w
    w, *_ = np.linalg.lstsq(Y, t, rcond=None); fit = Y @ w
    snr = lambda r: 10 * math.log10((t @ t) / max(r @ r, 1e-20))
    return snr(res), w, fit, snr(t - fit)

def eq_curve(w, rate, bands):
    """gain (dB) of the fitted FIR at band centre frequencies (Hz, target frame)"""
    if w is None: return {}
    H = np.fft.rfft(w, 4096); f = np.fft.rfftfreq(4096, 1 / rate)
    ref = np.abs(H[(f > 0)]).max() + 1e-12
    return {int(b): round(float(20 * np.log10(np.abs(H[np.argmin(np.abs(f - b))]) / ref + 1e-12)), 1) for b in bands}

def period_track(t, p0, fr=256):
    """per-frame period (samples) of the target near 1/p0, by normalised autocorrelation"""
    P0 = 1.0 / p0; out = []
    for a in range(0, len(t), fr):
        seg = t[max(0, a - fr):a + 2 * fr]; best = (P0, -1)
        if len(seg) > 3 * P0 and np.any(seg):
            for P in np.arange(P0 * 0.9, P0 * 1.1, max(P0 * 0.002, 0.05)):
                k = int(P); f = P - k
                if len(seg) <= k + 2: break
                sh = (1 - f) * seg[k:-1] + f * seg[k + 1:]; base = seg[:len(sh)]
                c = corr(base, sh)
                if c > best[1]: best = (P, c)
        out.append(best[0])
    return np.array(out), fr

def aperiodic(x, per, fr):
    """x minus its average one period before and after (period per frame, fractional): leaves breath, bow and
    attack noise, i.e. the parts of a tone that differ between two performances"""
    n = len(x); idx = np.arange(n); P = np.repeat(per, fr)[:n]
    def at(pos):
        pos = np.clip(pos, 0, n - 1.001); k = pos.astype(int); f = pos - k
        return (1 - f) * x[k] + f * x[np.minimum(k + 1, n - 1)]
    r = x - 0.5 * (at(idx - P) + at(idx + P))
    m = int(np.ceil(P.max())) + 1
    r[:m] = 0; r[-m:] = 0
    return r

def env_fit(y, t, rate, taps=33, frame_s=0.02):
    """FIR (time-invariant EQ) times a smooth gain curve: t ~ g(n) * (h * y). returns cv SNR, gain curve (dB per frame)"""
    n = len(t); fr = max(16, int(rate * frame_s)); g = np.ones(n)
    for _ in range(3):
        cv, w, fit, tr = fir_fit(y * g, t, taps)
        nf = n // fr
        if nf < 3: break
        F = fit[:nf * fr].reshape(nf, fr) / np.maximum(g[:nf * fr].reshape(nf, fr), 1e-9)
        Tt = t[:nf * fr].reshape(nf, fr)
        gk = (F * Tt).sum(1) / np.maximum((F * F).sum(1), 1e-20)
        gk = np.clip(np.convolve(gk, np.ones(3) / 3, 'same'), 0.05, 20)
        g = np.interp(np.arange(n), np.arange(nf) * fr + fr / 2, gk)
    cv, w, fit, tr = fir_fit(y * g, t, taps)
    gd = 20 * np.log10(np.maximum(g[::fr], 1e-9)); gd -= np.median(gd)
    return cv, gd, fit

def envelope(x, fr):
    n = len(x) // fr
    return np.sqrt((x[:n * fr].reshape(n, fr) ** 2).mean(1) + 1e-12)

def attack_decay(env, fr, rate):
    pk = int(np.argmax(env)); e = env / env[pk]
    a10 = np.argmax(e >= 0.1); a90 = np.argmax(e >= 0.9)
    tail = e[pk:]; ln = 20 * np.log10(tail + 1e-9)
    tt = np.arange(len(tail)) * fr / rate
    slope = float(np.polyfit(tt, ln, 1)[0]) if len(tail) > 3 else 0.0
    return dict(attack_ms=round((a90 - a10) * fr / rate * 1000, 1), peak_ms=round(pk * fr / rate * 1000, 1),
                decay_db_s=round(slope, 1), end_db=round(float(ln[-1]), 1) if len(ln) else 0.0)

def harmonics(x, rate, f0, nh=10):
    if not f0 or len(x) < 256: return None
    a = len(x) // 6; seg = x[a:a + min(len(x) - a, 8192)]
    if len(seg) < 256: return None
    S = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), 1 << 16)); f = np.fft.rfftfreq(1 << 16, 1 / rate)
    out = []
    for k in range(1, nh + 1):
        fk = f0 * k
        if fk > rate / 2 * 0.95: break
        m = (f > fk * 0.97) & (f < fk * 1.03); out.append(float(20 * np.log10(S[m].max() + 1e-12)))
    return np.array(out) - (max(out) if out else 0)

def residual_events(t, fit, rate, fr=None):
    """frames where the leftover stands out from its own typical level and is a real part of the sound there"""
    fr = fr or max(16, int(rate * 0.006))
    r = t - fit; n = len(t) // fr
    if n < 4: return [], 0.0
    er = (r[:n * fr].reshape(n, fr) ** 2).mean(1); et = (t[:n * fr].reshape(n, fr) ** 2).mean(1)
    ef = (fit[:n * fr].reshape(n, fr) ** 2).mean(1)
    med = np.median(er) + 1e-12; gl = (t @ t) / len(t)
    ev = []
    for k in np.nonzero((er > 6 * med) & (er > 0.02 * gl))[0]:
        seg = r[k * fr:(k + 1) * fr]; S = np.abs(np.fft.rfft(seg, 256)); f = np.fft.rfftfreq(256, 1 / rate)
        ev.append(dict(ms=round(k * fr / rate * 1000, 1), share=round(float(er[k] / (et[k] + 1e-12)), 2),
                       where='only in SBM sample' if et[k] > 2 * ef[k] else ('only in candidate' if ef[k] > 2 * et[k] else 'differs in both'),
                       centroid_hz=int((S * f).sum() / (S.sum() + 1e-12))))
    # merge neighbours
    merged = []
    for e in ev:
        if merged and e['ms'] - merged[-1]['ms_end'] <= fr / rate * 1000 * 1.01:
            merged[-1]['ms_end'] = e['ms']; merged[-1]['share'] = max(merged[-1]['share'], e['share'])
        else: merged.append(dict(e, ms_end=e['ms']))
    return merged, float(er.max() / med)

def residual_character(t, fit, rate):
    r = t - fit
    if len(r) < 128: return {}
    f, P = welch(r, fs=rate, nperseg=min(512, len(r)))
    flat = float(np.exp(np.mean(np.log(P + 1e-20))) / (np.mean(P) + 1e-20))
    pk = f[np.argsort(P)[-3:][::-1]]
    # level dependence: does the leftover grow with |fit| faster than linearly (distortion / clipping)?
    a = np.abs(fit); hi = a > np.percentile(a, 90); mid = (a > np.percentile(a, 40)) & (a < np.percentile(a, 60))
    lev = float(np.sqrt((r[hi] ** 2).mean() / max((r[mid] ** 2).mean(), 1e-20))) if hi.any() and mid.any() else 1.0
    lev_ref = float(a[hi].mean() / max(a[mid].mean(), 1e-12)) if hi.any() and mid.any() else 1.0
    return dict(flatness=round(flat, 3), peaks_hz=[int(v) for v in pk], level_growth=round(lev / max(lev_ref, 1e-9), 2))

def compare(T, x, s0, f0_hz=None, src_rate=None, qbits=8):
    """T: target (x, rate, n, i, name). x: candidate float samples (native). s0: scan stretch."""
    t = np.asarray(T.x, float); n = len(t); rate = T.rate
    al = align(t, np.asarray(x, float), s0)
    y, cover = segment(x, 0, n, al['stretch'], al['offset'], al['sign'])
    # candidate's native band edge in the target frame: native Nyquist maps to (1/stretch) of target Nyquist
    cand_edge_native = band_edge(x)                       # fraction of candidate Nyquist
    cand_edge = min(1.0, cand_edge_native / al['stretch']) # fraction of target Nyquist
    tgt_edge = band_edge(t)
    common = max(0.05, min(cand_edge, tgt_edge, 0.98))
    tl = lowpass(t, common); yl = lowpass(y, common)
    g = (yl @ tl) / max(yl @ yl, 1e-20); yl_g = yl * g
    # bit-depth equal footing: quantise the candidate with the target's own step (8-bit, peak-normalised)
    step = np.abs(t).max() / (2 ** (qbits - 1) - 0.5)
    yq = np.round(yl_g / step) * step
    out = dict(target=T.i, name=T.name, **al, cover=round(cover, 3),
               cand_edge_native=round(cand_edge_native, 3), cand_edge_tgt=round(cand_edge, 3),
               tgt_edge=round(tgt_edge, 3), common_band_hz=int(common * rate / 2))
    out['raw'] = round(corr(t, y), 4)
    out['common'] = round(corr(tl, yq), 4)
    f0c = (f0_hz or 0) / (rate / 2)
    hpf = min(0.6, max(0.15, 3 * f0c)) if f0c else 0.15
    hpf = min(hpf, common * 0.6)
    out['detail_hp_hz'] = int(0.15 * rate / 2)
    out['detail_hp'] = round(corr(highpass(tl, 0.15), highpass(yq, 0.15)), 4)
    out['detail'] = out['detail_hp']
    if getattr(T, 'p', None):
        per, pfr = period_track(tl, T.p)
        at_, ay_ = aperiodic(tl, per, pfr), aperiodic(yq, per, pfr)
        out['aperiodic_share'] = round(float((at_ @ at_) / max(tl @ tl, 1e-20)), 3)
        out['detail_ap'] = round(corr(at_, ay_), 4)
        out['detail'] = out['detail_ap']
    bands = [b for b in (55, 110, 220, 440, 880, 1760, 3520, 7040) if b < common * rate / 2]
    bc = {}
    for b in bands:
        lo, hi = b / math.sqrt(2) / (rate / 2), b * math.sqrt(2) / (rate / 2)
        if hi >= 0.99: hi = 0.98
        if hi <= max(lo, 0.005) * 1.05: continue
        sos = butter(4, [max(lo, 0.005), hi], 'band', output='sos')
        bt, by = sosfiltfilt(sos, tl), sosfiltfilt(sos, yq)
        share = float((bt @ bt) / max(tl @ tl, 1e-20))
        bc[b] = (round(corr(bt, by), 3), round(share, 3))
    out['bands'] = bc
    cv, w, fit, tr = fir_fit(yq, tl)
    out['fir_cv_snr_db'] = round(cv, 1); out['fir_train_snr_db'] = round(tr, 1)
    sq = 10 * math.log10((tl @ tl / n) / (step ** 2 / 12))
    out['tgt_8bit_floor_db'] = round(sq, 1)
    out['eq_db'] = eq_curve(w, rate, [b for b in bands] or [100])
    ecv, gcurve, efit = env_fit(yq, tl, rate)
    out['env_fit_cv_snr_db'] = round(ecv, 1)
    out['gain_curve_db'] = [round(float(v), 1) for v in gcurve]
    if ecv > cv + 1.5: fit = efit                       # judge leftovers after the volume edit is undone
    ev, evmax = residual_events(tl, fit, rate)
    out['events'] = ev[:8]; out['event_peak_ratio'] = round(evmax, 1)
    out['residual'] = residual_character(tl, fit, rate)
    fr = max(8, int(rate * 0.01))
    et, ey = envelope(tl, fr), envelope(yq, fr)
    out['env_corr'] = round(corr(np.log(et), np.log(ey)), 3) if len(et) > 3 else None
    out['env_t'] = attack_decay(et, fr, rate); out['env_c'] = attack_decay(ey, fr, rate)
    if f0_hz:
        ht, hy = harmonics(tl, rate, f0_hz), harmonics(yq, rate, f0_hz)
        if ht is not None and hy is not None and len(ht) and len(hy):
            m = min(len(ht), len(hy)); out['harm_diff_db'] = [round(float(a - b), 1) for a, b in zip(ht[:m], hy[:m])]
    out['cand_bits'] = round(resolution_bits(x), 1)
    out['cand_len_s_tgt'] = round(len(x) * al['stretch'] / rate, 3)
    if src_rate: out['cand_native_rate'] = src_rate
    if f0_hz: out['harm_in_band'] = round(out['common_band_hz'] / f0_hz, 2)
    out['verdict'] = verdict(out)
    return out, (t, y, tl, yq, fit)

MIN_HARM = 2.8
def verdict(o):
    """same-recording evidence = fine detail that two different recordings never share:
    voiced -> the aperiodic part (breath / bow / attack noise) ; unvoiced -> the high-passed waveform.
    ear-to-ear = same recording and nothing left over beyond an EQ / volume curve."""
    cv = max(o['fir_cv_snr_db'], o.get('env_fit_cv_snr_db', 0))
    det = o['detail']
    weak = False
    if 'detail_ap' in o:
        ap_snr = 10 * math.log10(max(o['aperiodic_share'], 1e-9)) + o['tgt_8bit_floor_db']
        if ap_snr < 12: det = o['detail_hp']; weak = True       # aperiodic part buried in the 8-bit floor
        elif o['detail_hp'] < 0.35: det = min(det, o['detail_hp'])  # both kinds of fine detail must agree
    big = [e for e in o['events'] if e['share'] > 0.5]
    cov = '' if o['cover'] >= 0.9 else ' (candidate covers %d%% of the sample)' % (o['cover'] * 100)
    tag = ' [pure-tone evidence only]' if weak else ''
    hib = o.get('harm_in_band')
    if hib is not None and hib < MIN_HARM and det >= 0.45:
        # control (deep/puretone_ctrl*.json): two DIFFERENT flute recordings both cut down to < ~2.5 harmonics
        # score 'same' / 'probably same'; with >= 3 harmonics they are told apart
        return 'inconclusive: only %.1f harmonics survive in the shared band' % hib + cov
    if det >= 0.80:
        if cv >= 20 and not big and o['cover'] >= 0.9: return 'identical' + tag
        return 'same recording, with differences' + cov + tag
    if det >= 0.60: return 'probably same recording, altered' + cov + tag
    if det < (0.45 if 'detail_ap' in o and not weak else 0.55): return 'different recording' + tag
    return 'uncertain' + cov + tag
