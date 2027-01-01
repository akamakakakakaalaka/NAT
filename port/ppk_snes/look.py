#!/usr/bin/env python3
"""Two measures on notes, for same.py: the key a voice has in every step, and how often two voices rub."""
import numpy as np


def grid(v, n, step=6):
    g = np.full(n, -1); [g.__setitem__(slice(int(round(a / step)), max(int(round(a / step)) + 1, int(round(b / step)))), k) for a, b, k in v]; return g
def rubs(G):
    """share of steps with a semitone or major seventh between two voices that lasts three steps"""
    G = np.array(G)
    if not len(G): return 0.
    on = ((G >= 0).sum(0) > 1).sum(); bad = np.zeros(G.shape[1], bool)
    for i in range(len(G)):
        for j in range(i):
            d = (G[i] - G[j]) % 12; z = (G[i] >= 0) & (G[j] >= 0) & ((d == 1) | (d == 11))
            if z.any(): r = z[2:] & z[1:-1] & z[:-2]; r &= (G[i][2:] == G[i][:-2]) & (G[j][2:] == G[j][:-2]); bad[2:] |= r
    return float(bad.sum() / max(1, on))
