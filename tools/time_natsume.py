#!/usr/bin/env python3
"""Find exact loop/end points of Natsume-driver songs from the driver's own state.

Runs gsf2wav --probe, which records every track's sequence pointer once per
frame (the driver ticks in the VBlank IRQ, so frame resolution is exact).
The per-frame tuple of pointers is run-length encoded; a loop is the earliest
start s and shortest period P (in runs) such that the run sequence from s
stays periodic with period P until the end of the probe (at least three
periods).  Finite repeat commands therefore can't be mistaken for loops.  A song that stops changing
for the last 15 s is treated as non-looping and ends at its last event.

usage: time_natsume.py <gsf2wav> <ptr> <off> <stride> <count> <minigsf>... [--minutes 12]
prints: file  kind  intro_s  loop_s  length_tag  fade_tag  start_s
        (start_s = first frame with any active track: the lead-in before the song begins)
"""
import argparse, os, struct, subprocess, sys, tempfile

FPS = 16777216 / 280896  # GBA frame rate, 59.7275 Hz


def runs_of(seq):
    out = []
    for t in seq:
        if out and out[-1][0] == t:
            out[-1][1] += 1
        else:
            out.append([t, 1])
    return out


def analyse(seq, min_loop_s=3.0):
    runs = runs_of(seq)
    n = len(runs)
    starts = [0]
    for r in runs:
        starts.append(starts[-1] + r[1])
    # non-looping: tail unchanged for >= 15 s
    if runs[-1][1] >= 15 * FPS:
        return 'end', starts[-1] - runs[-1][1], None
    import numpy as np
    ids = {}
    key = np.array([ids.setdefault((tuple(r[0]), r[1]), len(ids)) for r in runs])
    m = n - 1  # last run is cut off by the end of the probe: ignore it
    best = None
    for P in range(1, m // 3 + 1):
        # earliest s from which key[k] == key[k+P] for every k < m-P
        bad = np.nonzero(key[:m - P] != key[P:m])[0]
        s = int(bad[-1]) + 1 if len(bad) else 0
        if m - s < 3 * P:                      # need >= 3 periods of evidence
            continue
        if starts[s + P] - starts[s] < min_loop_s * FPS:
            continue
        cand = (starts[s], starts[s + P] - starts[s])
        if best is None or cand < best:
            best = cand
    if best:
        return 'loop', best[0], best[1]
    return 'unknown', None, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('gsf2wav'); ap.add_argument('ptr'); ap.add_argument('off'); ap.add_argument('stride'); ap.add_argument('count', type=int)
    ap.add_argument('files', nargs='+'); ap.add_argument('--minutes', type=float, default=12)
    ap.add_argument('--fade', type=float, default=10)
    a = ap.parse_args()
    frames = int(a.minutes * 60 * FPS)
    for f in a.files:
        with tempfile.NamedTemporaryFile(suffix='.bin') as tf:
            subprocess.run([a.gsf2wav, '--probe', f, tf.name, str(frames), a.ptr, a.off, a.stride, str(a.count)], check=True)
            raw = open(tf.name, 'rb').read()
        w = a.count
        vals = struct.unpack('<%dI' % (len(raw) // 4), raw)
        seq = [vals[i:i + w] for i in range(0, len(vals), w)]
        kind, s, L = analyse(seq)
        act = [i for i, t in enumerate(seq) if any(0x08000000 <= x < 0x0a000000 for x in t)]
        st = f'{act[0] / FPS:.3f}' if act else '-'
        if kind == 'loop':
            length = (s + 2 * L) / FPS; fade = a.fade
            print(f'{os.path.basename(f)}\tloop\t{s / FPS:.3f}\t{L / FPS:.3f}\t{length:.3f}\t{fade:g}\t{st}')
        elif kind == 'end':
            length = s / FPS + 1.0
            print(f'{os.path.basename(f)}\tend\t{s / FPS:.3f}\t-\t{length:.3f}\t0\t{st}')
        else:
            print(f'{os.path.basename(f)}\tunknown\t-\t-\t-\t-\t{st}')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
