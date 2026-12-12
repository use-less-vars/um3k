"""Probe: what the identifiability ablation looks like when the per-length short-plane
offsets are DECLARED KNOWN.

MEASURES NOTHING.  Imports the synthetic model of
``tools/analysis/identifiability_check.py`` (commit 80c1657) and changes exactly one
thing: the offset column(s) are removed from the Jacobian and frozen at the generator's
own values during the fit.  No solver code is imported and no host data is read.

Two parts, run separately:

    python3 tools/analysis/identifiability_offset_fixed_probe.py structure
    python3 tools/analysis/identifiability_offset_fixed_probe.py fit [nstarts]
    python3 tools/analysis/identifiability_offset_fixed_probe.py weak

Part 1 (structure) - SVD of the real Jacobian with the delta column(s) dropped, N = 1..9,
both maps, both offset modes, rank tolerance TOL_REL relative to s_max.

Part 2 (fit) - multi-start LM on the same synthetic data, delta column(s) masked out of the
step (lm_fit never moves a masked column: the start's value is the used value), and the
same starts, with the delta entries pinned to the generator truth.  A baseline with the
offsets UNKNOWN, same starts, is run alongside so the two are like for like.
"""

import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import identifiability_check as ic


def delta_cols(cfg):
    i = ic.index(cfg)
    if cfg["offset_mode"] == "free":
        return [i["delta_%d" % k] for k in range(cfg["n"])]
    return [i["delta"]]


def pin_offsets(st, cfg):
    """Overwrite the offset entries of a start with the generator truth (base_theta)."""
    st = st.copy()
    truth = ic.base_theta(cfg)
    for j in delta_cols(cfg):
        st[j] = truth[j]
    return st


def mask_offsets_known(cfg):
    m = np.ones(len(ic.param_names(cfg)), dtype=bool)
    for j in delta_cols(cfg):
        m[j] = False
    return m


def part_structure():
    print("PART 1  STRUCTURE - real Jacobian, offset columns REMOVED (offsets declared known)")
    print("  rank tolerance %0.0e relative to s_max; p' = unknowns after removal; m = 2N reals"
          % ic.TOL_REL)
    for mode in ("free", "shared"):
        for e11_free in (True, False):
            print()
            print("  %s offsets, %s map"
                  % (mode, "full Moebius (6 real, 6 unknowns w/o delta)" if e11_free
                     else "e11 = 0 (4 real, 4 unknowns w/o delta)"))
            print("  %-3s %-4s %-4s %-4s %-14s %-12s %-12s %-11s %-11s"
                  % ("N", "p", "p'", "m", "rank'/nullity'", "s_max'", "s_min'", "s_min'/s_max'", "cond'"))
            for n in range(1, 10):
                cfg = ic.make_cfg(n, e11_free, mode)
                th = ic.base_theta(cfg)
                J = ic.jacobian(th, cfg)
                keep = [j for j in range(th.size) if j not in delta_cols(cfg)]
                Jp = J[:, keep]
                U, s, Vh = np.linalg.svd(Jp, full_matrices=True)
                p = th.size
                pp = len(keep)
                m = 2 * n
                rk = ic.rank_at(s, ic.TOL_REL)
                smax = s[0] if s.size else 0.0
                smin = s[-1] if s.size else 0.0
                cond = (smax / smin) if smin > 0.0 else float("inf")
                print("  %-3d %-4d %-4d %-4d %-14s %-12s %-12s %-11s %-11s"
                      % (n, p, pp, m, "%d/%d" % (rk, pp - rk), ic.fe(smax), ic.fe(smin),
                         ic.fe(smin / smax if smax else 0.0), ic.fe(cond)))
    print()
    print("  reading: m < p' means the counting deficit is NOT the offset degeneracy at all -")
    print("  it is N too small for the box + alpha + beta.  rank' == p' is what 'identifiable")
    print("  once the offsets are known' would have to mean, and it is a statement about the")
    print("  synthetic model only.")


def part_weak():
    """Which unknown owns the small singular value once the offsets are removed?"""
    print()
    print("PART 3  WEAK DIRECTION - largest components of the smallest right singular vector")
    print("  (offsets removed, so column j of J' is parameter j of the reduced vector)")
    for mode, e11_free, n in (("free", True, 4), ("free", True, 7), ("free", False, 4),
                              ("shared", True, 4)):
        cfg = ic.make_cfg(n, e11_free, mode)
        th = ic.base_theta(cfg)
        names = ic.param_names(cfg)
        keep = [j for j in range(th.size) if j not in delta_cols(cfg)]
        J = ic.jacobian(th, cfg)[:, keep]
        U, s, Vh = np.linalg.svd(J, full_matrices=True)
        v = Vh[-1]
        order = np.argsort(-np.abs(v))
        print()
        print("  %s offsets, %s map, N=%d : s_min'/s_max' = %s"
              % (mode, "full" if e11_free else "e11=0", n, ic.fe(s[-1] / s[0])))
        for j in order[:4]:
            print("    %-8s |v| = %-11s  v = %+.6f" % (names[keep[j]], ic.fe(abs(v[j])), v[j]))


def run_cases(nstarts):
    cases = (("offsets KNOWN, free, full map, N=7", 7, True, "free", True),
             ("offsets KNOWN, free, full map, N=4", 4, True, "free", True),
             ("offsets KNOWN, free, e11=0, N=7", 7, False, "free", True),
             ("offsets KNOWN, free, e11=0, N=4", 4, False, "free", True),
             ("offsets KNOWN, shared, full map, N=4", 4, True, "shared", True),
             ("offsets UNKNOWN, free, full map, N=7 (baseline)", 7, True, "free", False))
    for tag, n, e11_free, mode, known in cases:
        cfg = ic.make_cfg(n, e11_free, mode)
        th_true = ic.base_theta(cfg)
        data = ic.observables(th_true, cfg)
        starts = ic.make_starts(cfg, nstarts)
        if known:
            starts = [pin_offsets(s, cfg) for s in starts]
            mask = mask_offsets_known(cfg)
        else:
            mask = None
        i = ic.index(cfg)
        print()
        print("  --- %s   (p = %d, m = %d, %d starts)"
              % (tag, th_true.size, 2 * n, nstarts))
        print("  %-6s %-14s %-14s %-12s %-14s %-12s %-14s %s"
              % ("start", "beta_start", "beta_fit", "dbeta/beta", "alpha_fit", "alpha err",
                 "rms resid", "iters"))
        errs = []
        for si, st in enumerate(starts):
            fit, cost, it, lam = ic.lm_fit(data, st, cfg, free_mask=mask)
            e00, P, e11, alpha, beta, T, L, u = ic.unpack(fit, cfg)
            rel = abs(beta - ic.BETA_TRUE) / ic.BETA_TRUE
            errs.append(rel)
            print("  %-6d %-14.6f %-14.6f %-12s %-14.8f %-12s %-14s %d"
                  % (si, st[i["beta"]], beta, ic.fe(rel), alpha,
                     ic.fe(abs(alpha - ic.ALPHA_TRUE) / ic.ALPHA_TRUE),
                     ic.fe(ic.rms_residual(fit, data, cfg)), it))
        rec = all(e < ic.REC_TOL for e in errs)
        print("  -> beta %s from every start (max |dbeta|/beta = %s)"
              % ("RECOVERED" if rec else "NOT recovered", ic.fe(max(errs))))


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "structure"
    if what == "structure":
        part_structure()
    elif what == "fit":
        nstarts = int(sys.argv[2]) if len(sys.argv) > 2 else 3
        print("PART 2  FIT - offsets frozen at the generator truth, same starts as the note")
        print("  truth: alpha = %.8f Np/m, beta = %.8f rad/m, offsets %s"
              % (ic.ALPHA_TRUE, ic.BETA_TRUE,
                 "u_k = 0.5 sin(2.3k+0.7) cells" if True else ""))
        run_cases(nstarts)
    elif what == "weak":
        part_weak()
    else:
        raise SystemExit("usage: %s [structure|fit [nstarts]|weak]" % sys.argv[0])
