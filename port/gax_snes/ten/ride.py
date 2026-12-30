"""The arrangement follows the volume of the GBA song: when a section comes out clearly louder or softer against the rest than in the game, the whole mix is faded up or down there.
Single notes and drum hits are left alone: only what lasts several seconds counts, and only what is off by more than 2.5 dB."""
import os, subprocess, tempfile, numpy as np
FS = 32000


def curve(y, sr):
    """level in dB in half-second steps, each over one second"""
    w = sr // 2; n = len(y) // w
    if n < 3: return np.zeros(0)
    e = (y[:n * w].reshape(n, w) ** 2).mean(1); e = np.convolve(np.pad(e, 1, 'edge'), [.25, .5, .25], 'valid'); return 10 * np.log10(e + 1e-9)


def start(y):
    """first sample that sounds: the game takes a moment, sometimes seconds, to begin"""
    a = np.abs(y); return int(np.argmax(a > .03 * np.percentile(a, 99.5))) if len(a) else 0


def gba(W, path, sec):
    """the song as the game plays it, from its first sound"""
    f = tempfile.NamedTemporaryFile(suffix='.wav', delete=False).name
    try:
        subprocess.run([W + '/gsf2wav', path, f, '32768', '%d' % (sec + 8), '0'], capture_output=True); b = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-f', 's16le', '-ac', '1', '-ar', '16000', '-'], capture_output=True).stdout; y = np.frombuffer(b, '<i2').astype(float) / 32768; return y[start(y):]
    finally: os.unlink(f)


def diff(o, a, keep=2.5, lim=(-9., 8.)):
    """correction in dB for every half second; o: level curve of the game, a: of the arrangement"""
    m = min(len(o), len(a)); o = o[:m]; a = a[:m]
    if m < 24: return np.zeros(m)
    ok = (o > np.percentile(o, 95) - 22) & (a > np.percentile(a, 95) - 32)
    if ok.sum() < 20: return np.zeros(m)
    i = np.arange(m); d = np.interp(i, i[ok], (o - a)[ok]); H = 9; p = np.pad(d, H, 'edge'); s = np.array([np.median(p[j:j + 2 * H + 1]) for j in range(m)]); s -= np.median(s[ok]); return np.clip(np.sign(s) * np.maximum(abs(s) - keep, 0), *lim)


def ride(y, W, path, fade=0):
    """y: stereo samples of the arrangement -> the same with the sections in balance, and the biggest change in dB"""
    mo = y.astype(float).mean(1) / 32768; s0 = start(mo); mo = mo[s0:]; k = len(mo) / FS; a = curve(mo, FS); o = curve(gba(W, path, k), 16000); m = int((k - fade) * 2); g = diff(o[:m], a[:m])
    if not len(g) or np.ptp(g) < 2: return y, 0.
    x = s0 + (np.arange(len(g)) + .5) * FS / 2; e = np.interp(np.arange(len(y)), x, g); w = FS // 2; c = np.concatenate([[0], np.cumsum(np.pad(e, (w // 2, w - w // 2), 'edge'))]); e = (c[w:] - c[:-w])[:len(y)] / w; e -= max(0, e.max()); return y * (10 ** (e / 20))[:, None], round(float(np.abs(g).max()), 1)
