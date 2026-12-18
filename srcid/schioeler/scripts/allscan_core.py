"""Scoring core of the all-fonts closest-sound scan: target descriptors for all 1,439 recordings, and one candidate
sample's distance to every target (the best_match distance: 0.45 attack spectrum + 0.35 body spectrum + 0.2 level
envelope, mean absolute dB difference), with the candidate pitch-shifted on a quarter-semitone grid:
  - unpitched targets: -24..+24 semitones in whole steps (as best_match);
  - pitched targets: the candidate's fundamental (YIN) set to the target's, and an octave either side.
Candidates without a fundamental are compared with unpitched targets only (as best_match does with GS samples)."""
import os, sys, re, json, glob, math, pickle
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../ms'))
from best_match import NT, NE, U0, feat, quality, todb

SG = np.arange(289)                         # shift grid index s: rho = 2^((s-144)/48), 1/8 .. 8
RHO = 2.0 ** ((SG - 144) / 48)
UNP = 144 + 4 * np.arange(-24, 25)          # whole semitones, -24..+24
TPKL = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pool/targets.pkl')


def G1(CT, t, u):
    t = np.clip(t, 0, NT - 1e-3); u = np.clip(u, 0, NE - 1 - 1e-3)
    t0 = np.floor(t).astype(int); ft = t - t0; u0 = np.floor(u).astype(int); fu = u - u0
    a = CT[t0, u0]; b = CT[t0 + 1, u0]; c = CT[t0, u0 + 1]; d = CT[t0 + 1, u0 + 1]
    return (a * (1 - ft) + b * ft) * (1 - fu) + (c * (1 - ft) + d * ft) * fu


def views1(CT, on, rho, nenv=100):
    """best_match.views for one candidate at several shifts"""
    u = U0 - 6 * np.log2(rho)[:, None] + np.arange(37)[None]
    t0 = float(on); ta = t0 + 12 * rho[:, None]; tb = t0 + 60 * rho[:, None]
    A = np.diff(G1(CT, np.broadcast_to(ta, u.shape), u) - G1(CT, np.full(u.shape, t0), u), axis=1)
    B = np.diff(G1(CT, np.broadcast_to(tb, u.shape), u) - G1(CT, np.broadcast_to(ta, u.shape), u), axis=1)
    ti = t0 + np.arange(nenv)[None] * rho[:, None]
    ue = u[:, [0, 36]]; E = []
    for tt in (ti, ti + rho[:, None]):
        g = G1(CT, np.broadcast_to(tt[:, :, None], tt.shape + (2,)), np.broadcast_to(ue[:, None, :], tt.shape + (2,)))
        E.append(g[:, :, 1] - g[:, :, 0])
    return A, B, np.maximum(E[1] - E[0], 1e-20)


def build_targets():
    import soundfile as sf
    import best_match as BM
    I = BM.I; out = []
    for t in range(len(I)):
        o = I[t]; lab, lab2 = BM.label_of(t); f = sorted(glob.glob(f'sbm/{t:02d}_*.wav'))[0]; x, rate = sf.read(f)
        if x.ndim > 1: x = x[:, 0]
        cat = BM.category(lab2)
        rx = next((r for r, p, k in BM.CAT if re.search(r, lab2, re.I)), None)
        drumcat = bool(cat and cat[1] and not cat[0])
        f0 = o['f0'] if (o.get('voiced', 0) >= 0.6 and (o.get('f0') or 0) >= 45 and not drumcat) else None
        drum = drumcat or not f0
        CTt, ont = feat(x, rate)
        tA, tB, tE = BM.views(CTt[None], np.array([ont]), np.array([1.0]))
        tdur = len(x) / rate
        nenv = int(min(100, max(10, tdur / 0.01))) if drum else int(min(40, max(10, tdur / 0.01)))
        A = 10 * np.log10(np.maximum(tA[0], 1e-30)); B = 10 * np.log10(np.maximum(tB[0], 1e-30))
        E = np.maximum(10 * np.log10(tE[0]) - 10 * np.log10(tE[0][:nenv]).max(), -60)
        out.append(dict(t=t, label=lab, label_used=lab2, cat=cat, rx=rx, f0=f0, drum=drum, A=A, B=B, E=E, tdur=tdur, nenv=nenv,
                        tq=quality(x, rate)))
    return out


class Scorer:
    def __init__(self, T):
        self.T = T; n = len(T)
        self.f0 = np.array([t['f0'] or 0 for t in T], float)
        self.P = np.where(self.f0 > 0)[0]; self.U = np.where(self.f0 <= 0)[0]
        mA = np.zeros((n, 36)); tcA = np.zeros((n, 36)); mB = np.zeros((n, 36)); tcB = np.zeros((n, 36))
        mE = np.zeros((n, 100)); tE = np.zeros((n, 100)); nenv = np.zeros(n, int); useB = np.zeros(n, bool)
        for i, t in enumerate(T):
            m = t['A'] > t['A'].max() - 50; mA[i] = m; tcA[i] = np.where(m, t['A'] - t['A'][m].mean(), 0)
            useB[i] = t['tdur'] > 0.15
            S = t['B'] if useB[i] else t['A']; m = S > S.max() - 50; mB[i] = m; tcB[i] = np.where(m, S - S[m].mean(), 0)
            nenv[i] = t['nenv']; mE[i, :t['nenv']] = 1; tE[i, :t['nenv']] = t['E'][:t['nenv']]
        self.mA, self.tcA, self.mB, self.tcB, self.mE, self.tE, self.nenv, self.useB = mA, tcA, mB, tcB, mE, tE, nenv, useB
        self.nA = mA.sum(1); self.nB = mB.sum(1)
        self.wA = mA / self.nA[:, None]; self.wB = mB / self.nB[:, None]
        U = self.U; f = np.float32   # float32 copies for the unpitched targets (all 49 shifts at once)
        self.u_wA, self.u_tcA, self.u_wB, self.u_tcB, self.u_tE, self.u_mE = (v[U].astype(f) for v in (self.wA, self.tcA, self.wB, self.tcB, tE, mE))
        self.u_useB = useB[U]; self.u_nenv = nenv[U]; self.u_inv = (1 / nenv[U]).astype(f)

    def score(self, x, rate):
        """-> (f0 Hz or None, quality dict, onset frame, distance per target (inf = not compared), shift index per target)"""
        x = np.asarray(x, np.float64); x = x - x.mean()
        import match
        f = match.f0_cps(x[:int(rate * 8)]); f0 = float(f * rate) if f and f > 0 else None
        CT, on = feat(x, rate); CT = CT.astype(np.float64)
        q = quality(x, rate)
        n = len(self.T); dist = np.full(n, np.inf, np.float32); shift = np.full(n, -1, np.int16)
        need = set(UNP.tolist())
        if f0:
            sp = np.round(48 * np.log2(self.f0[self.P][:, None] / f0 * np.array([0.5, 1.0, 2.0])[None])).astype(int) + 144   # (Tp, 3)
            okp = (sp >= 0) & (sp <= 288)
            need |= set(sp[okp].tolist())
        idx = np.array(sorted(need)); pos = np.full(289, -1); pos[idx] = np.arange(len(idx))
        A, B, env = views1(CT, on, RHO[idx])
        Ad = todb(A, 80); Bd = todb(B, 80); Ed = 10 * np.log10(env); pm = np.maximum.accumulate(Ed, axis=1)
        # ---- unpitched targets: every whole-semitone shift
        U = self.U; ru = pos[UNP]; f = np.float32
        a = Ad[ru].astype(f); b = Bd[ru].astype(f); e = Ed[ru].astype(f); pmu = pm[ru].astype(f)      # (49, 36/100)
        muA = a @ self.u_wA.T                                                  # (49, Tu)
        dA = np.einsum('stk,tk->st', np.abs(a[:, None, :] - muA[:, :, None] - self.u_tcA[None]), self.u_wA)
        Xb = np.where(self.u_useB[None, :, None], b[:, None, :], a[:, None, :])
        muB = np.einsum('stk,tk->st', Xb, self.u_wB)
        Xb -= muB[:, :, None]; Xb -= self.u_tcB[None]; np.abs(Xb, out=Xb)
        dB = np.einsum('stk,tk->st', Xb, self.u_wB)
        mx = pmu[:, self.u_nenv - 1]                                           # (49, Tu)
        En = e[:, None, :] - mx[:, :, None]; np.maximum(En, -60, out=En); En -= self.u_tE[None]; np.abs(En, out=En)
        dE = np.einsum('stk,tk->st', En, self.u_mE) * self.u_inv[None]
        D = 0.45 * dA + 0.35 * dB + 0.2 * dE
        k = np.argmin(D, axis=0); dist[U] = D[k, np.arange(len(U))]; shift[U] = UNP[k]
        # ---- pitched targets: the candidate set to the target's fundamental, and an octave either side
        if f0:
            P = self.P; best = np.full(len(P), np.inf); bs = np.full(len(P), -1)
            for j in range(3):
                ok = okp[:, j]
                if not ok.any(): continue
                tt = P[ok]; r = pos[sp[ok, j]]
                a = Ad[r]; b = Bd[r]; e = Ed[r]
                muA = (a * self.wA[tt]).sum(1)
                dA = (np.abs(a - muA[:, None] - self.tcA[tt]) * self.wA[tt]).sum(1)
                Xb = np.where(self.useB[tt][:, None], b, a)
                muB = (Xb * self.wB[tt]).sum(1)
                dB = (np.abs(Xb - muB[:, None] - self.tcB[tt]) * self.wB[tt]).sum(1)
                mx = pm[r, self.nenv[tt] - 1]
                En = np.maximum(e - mx[:, None], -60)
                dE = (np.abs(En - self.tE[tt]) * self.mE[tt]).sum(1) / self.nenv[tt]
                d = 0.45 * dA + 0.35 * dB + 0.2 * dE
                w = np.where(ok)[0]; upd = d < best[w]; best[w[upd]] = d[upd]; bs[w[upd]] = sp[ok, j][upd]
            dist[P] = best; shift[P] = bs
        return f0, q, int(on), dist, shift


def load_targets():
    if os.path.exists(TPKL): return pickle.load(open(TPKL, 'rb'))
    T = build_targets(); pickle.dump(T, open(TPKL, 'wb')); return T
