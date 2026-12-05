"""Control: can the comparator tell two DIFFERENT flute recordings apart once both are reduced to (almost) their
fundamental, as the 1994 SNES copies are?  Known different-recording flutes are low-passed in their own frame so
that harmonic 2 sits >=35 dB down (like Muscle Bomber's), then compared with SBM's flute.
usage: python3 puretone_ctrl.py"""
import sys, json, numpy as np, warnings
warnings.filterwarnings('ignore'); sys.path.insert(0, '.')
from scipy.signal import butter, sosfiltfilt
import match, deep, xcheck2
CUTS = [float(c) for c in sys.argv[1:]] or [None, 1.35]
t = 18; T = xcheck2.TT[t]; f0 = xcheck2.INFO[t]['f0']; ST = xcheck2.pool_stretch(t)
specs = ["joshw|2sf/g/Golden Sun - Dark Dawn (2010-10-28)(Camelot)(Nintendo)[NDS][tagged].7z|swar@192edc#90",
         "joshw|spc/r/RoboTrek [SlapStick] (1994-07-08)(Quintet)(Enix)[SNES].7z|02 Hometown in Autumn.spc:src0b",
         "joshw|spc/b/Brandish 2 - The Planet Buster (1995-08-11)(Falcom)(Koei)[SNES].7z|33 Epilogue.spc:src07",
         "joshw|spc/f/Final Fantasy V (1992-12-06)(Square)[SNES].7z|127 Musica Machina.spc:src2a",
         "joshw|psf/h/Hot Shots Golf 2 [Minna no Golf 2] [Everybody's Golf 2] (1999-07-29)(Clap Hanz)(SCE)[PS1].7z|F0034.psf@33650",
         "joshw|spc/s/Saturday Night Slam Masters [Muscle Bomber - The Body Explosion] (1994-03-30)(Capcom)[SNES].7z|10 Mexico.spc:src04"]
res = []
for sp in specs:
    src, pth, smp = sp.split('|'); s0 = ST.get((pth, smp))
    x = np.asarray(xcheck2.load(sp, T, s0), float)
    o, _ = deep.compare(T, x, s0, f0)
    fc = (f0 / T.rate) * o['stretch'] * 0 + match.f0_cps(x)    # native cycles/sample
    for cut in CUTS:
        y = x
        if cut is not None and cut > 0:
            sos = butter(8, min(0.95, cut * fc * 2), 'low', output='sos'); y = sosfiltfilt(sos, sosfiltfilt(sos, x))
        r, _ = deep.compare(T, y, o['stretch'], f0)
        row = dict(copy=pth[-50:], lowpass_harm=cut, verdict=r['verdict'], hp=r['detail_hp'], ap=r.get('detail_ap'), common_hz=r['common_band_hz'])
        res.append(row); print(json.dumps(row), flush=True)
json.dump(res, open('deep/puretone_ctrl_%s.json' % '_'.join(map(str, CUTS)), 'w'), indent=1)
