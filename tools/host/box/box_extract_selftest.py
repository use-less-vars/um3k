#!/usr/bin/env python3
"""box_extract_selftest.py -- known-answer test for box_width_verdict.fit_row.

The extractor's whole job is: read one propagation constant off a station plane.
There is no way to check that against a known answer using an EM dump, because
the dump's true beta is exactly what is being measured.  So this test synthesises
the plane on the REAL station axis (cells 18..423 at n_sub 6, 36..846 at n_sub
12 -- the axis boxstudy registers) carrying ONE exact propagating wave

    V(x) = A * exp(-(alpha + i*beta) * x),   beta = k0 * sqrt(eps) * (1 + delta)

whose beta and alpha are known in closed form, and asks fit_row to give them
back.  Both resolutions are run over the SAME PHYSICAL window (the default
0.0685333..0.1048 mm), which is 257..393 station cells at n_sub 6 and 514..786
at n_sub 12, so the test also exercises the resolution-invariant window mapping.

The number that matters most is the EXACT-CASE error in ppm (delta = 0): it is
the extractor's own floor -- any sub-floor claim about a real dump is measuring
the estimator, not the physics.  The test reports it whatever it is.

Exit 0 when every assertion holds, 1 otherwise.

    PYTHONPATH=/workspace/build/cpp:/workspace python3 tools/host/box/box_extract_selftest.py
"""

from __future__ import annotations

import argparse
import math
import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(os.path.dirname(_HERE), "fit"))
import box_width_verdict as W                                        # noqa: E402

FAILS = []

# Regression fences, set from the MEASURED behaviour of this pipeline (printed on
# every run), not from what would be nice: the two-wave least-squares fit is the
# only estimator with a bias on perfect data (13.5 ppm worst case here), while
# the phase-slope estimators are exact to ~5e-8 relative; re-meshing the same
# physical profile at K=12 moves the fitted beta by ~2.3e-6 relative.
EXACT_TOL = 20.0      # ppm -- measured floor 13.5 ppm (eps 2.25) / 6.8 ppm (eps 1, alpha 1.94)
INV_TOL = 1e-5        # measured 2.34e-6 relative re-meshing K=6 -> K=12


def check(ok, what, detail):
    if not ok:
        FAILS.append("%s: %s" % (what, detail))
    return ok


def build(k, alpha, eps, delta, amp=1.0):
    """A synthetic dump at resolution K == n_sub, on boxstudy's own station axis.

    Every cell count scales with K/6 while the physical geometry is held: the
    substrate is still T_H thick, the strip is still 12 reference cells wide, the
    clearance 18 and the lateral PML 6.  The y axis is therefore ny = 120 at
    K=12, not 60 -- the same box, twice as finely meshed.
    """
    cell = W.T_H / float(k)
    s = float(k) / W.N_SUB                                  # resolution factor
    cells = np.arange(int(round(W.STATION_CELLS[0] * s)),
                      int(round(W.STATION_CELLS[1] * s)) + 1)
    x = cells * cell
    g = W.geometry(int(round(12 * s)), n_clean=int(round(18 * s)),
                   n_pml=int(round(6 * s)), n_sub=k,
                   n_air=int(round(W.N_AIR * s)))
    beta = W.K0 * math.sqrt(eps) * (1.0 + delta)
    v = amp * np.exp(-(alpha + 1j * beta) * x)
    E = np.zeros((cells.size, g["ny"] + 1, g["nz"]), dtype=np.complex128)
    # -sum_k Ez[k] * cell is what fit_row calls V, so Ez = v/n_sub puts V = -v*cell:
    # a global amplitude/phase factor, which cannot move |beta| or alpha.
    E[:, g["j0"]:g["j1"], :g["n_sub"]] = (v / g["n_sub"])[:, None, None]
    d = dict(name="synthetic_k%d" % k, Ez=E, cells=cells, x=x, f=W.F0)
    return d, g, cell, beta


def run_case(k, alpha, eps, delta):
    d, g, cell, beta = build(k, alpha, eps, delta)
    win = W.resolve_window(("default",), d, cell)
    r = W.fit_row(d, g, win, cell)
    exp_ppm = (math.sqrt(eps) * (1.0 + delta) - 1.0) * 1e6
    out = dict(k=k, alpha=alpha, eps=eps, delta=delta, win=win, nwin=win[1] - win[0] + 1,
               beta=beta, exp_ppm=exp_ppm)
    for t in ("col", "avg"):
        rw = r[t]
        out[t] = dict(
            ppm=(rw["ratio"] - 1.0) * 1e6,
            phase=(rw["phase"] / W.K0 - 1.0) * 1e6,
            bphls=(rw["bphls"] / W.K0 - 1.0) * 1e6,
            beta=rw["beta"],
            alpha=rw["alpha"],
            rms=rw["rms"],
            ba=rw["ba"])
    out["ppm_col_err"] = out["col"]["ppm"] - exp_ppm
    out["ppm_avg_err"] = out["avg"]["ppm"] - exp_ppm
    return out


def line(o):
    c, a = o["col"], o["avg"]
    return ("K=%2d alpha=%.5f eps=%.2f delta=%+.1e | win %d..%d (%d st)"
            " | ppm_col=%+12.6f (err %+9.3e) ppm_avg=%+12.6f (err %+9.3e)"
            " | ppm(phase) col %+11.6f avg %+11.6f | ppm(bphls) col %+11.6f"
            " avg %+11.6f"
            " | alpha col %+9.3e avg %+9.3e"
            % (o["k"], o["alpha"], o["eps"], o["delta"], o["win"][0], o["win"][1],
               o["nwin"], c["ppm"], o["ppm_col_err"], a["ppm"], o["ppm_avg_err"],
               c["phase"], a["phase"], c["bphls"], a["bphls"],
               c["alpha"] / o["alpha"] - 1.0, a["alpha"] / o["alpha"] - 1.0))


def main():
    print("box_width_verdict.fit_row KNOWN-ANSWER TEST")
    print("one exact wave V = A*exp(-(alpha + i*beta)x), beta = k0*sqrt(eps)*(1+delta),")
    print("synthesised on the real station axis at K=6 (cells 18..423) and K=12 (36..846)")
    print("")

    # (f) the window must land on the SAME physical band at both resolutions
    for k, want in ((6, (257, 393)), (12, (514, 786))):
        d, g, cell, _ = build(k, 0.5, 1.0, 0.0)
        got = W.resolve_window(("default",), d, cell)
        check(got == want, "window K=%d" % k,
              "resolve_window(default) = %s, expected %s" % (got, want))
        print("[window] K=%2d cell %.10g m -> default window %s (want %s)"
              % (k, cell, got, want))
        # and an explicit physical window must give the same cells -- driven
        # through parse_window, i.e. the STRING the operator types, because
        # --window-mm takes MILLIMETRES and only parse_window does that
        # conversion (a 1e3 slip there silently picks the wrong stations).
        mm = "%.7f:%.7f" % (W.WINDOW_M[0] * 1e3, W.WINDOW_M[1] * 1e3)
        spec = W.parse_window(argparse.Namespace(window=None, window_mm=mm))
        got_mm = W.resolve_window(spec, d, cell)
        check(got_mm == want, "window-mm K=%d" % k,
              "--window-mm %s -> %s, expected %s" % (mm, got_mm, want))
        print("[window] K=%2d --window-mm %s -> %s (via parse_window)"
              % (k, mm, got_mm))
    print("")

    cases = []
    for k in (6, 12):
        for alpha in (0.5, 1.94113):
            for delta in (0.0, 1e-3):
                cases.append(run_case(k, alpha, 1.0, delta))
    # a second medium, to prove the ppm axis is not a coincidence at eps = 1
    for k in (6, 12):
        cases.append(run_case(k, 1.2, 2.25, 0.0))

    print("MEASURED (all errors are relative or ppm against the closed form):")
    for o in cases:
        print("  " + line(o))
    print("")

    exact = [o for o in cases if o["delta"] == 0.0]
    pert = [o for o in cases if o["delta"] != 0.0]

    floor_col = max(abs(o["ppm_col_err"]) for o in exact)
    floor_avg = max(abs(o["ppm_avg_err"]) for o in exact)
    print("EXACT-CASE FLOOR (delta = 0, %d cases, both K, eps 1.0 and 2.25):" % len(exact))
    print("  |ppm_col - closed form| <= %.6e ppm" % floor_col)
    print("  |ppm_avg - closed form| <= %.6e ppm" % floor_avg)
    print("  => the estimator+fit has a systematic floor of %.3e ppm on PERFECT data"
          % max(floor_col, floor_avg))
    print("     (1 ppm = 1e-6 relative; a real-dump difference below ~10x this is not"
          " resolvable by this pipeline)")
    print("")

    for o in exact:
        for t in ("col", "avg"):
            e = o[t]["ppm"] - o["exp_ppm"]
            check(abs(e) <= EXACT_TOL, "exact ppm %s K=%d alpha=%.3f eps=%.2f"
                  % (t, o["k"], o["alpha"], o["eps"]),
                  "err %+.3e ppm exceeds %g" % (e, EXACT_TOL))
    for o in pert:
        for t in ("col", "avg"):
            e = o[t]["ppm"] - o["exp_ppm"]
            check(abs(e) <= EXACT_TOL, "perturbed ppm %s K=%d" % (t, o["k"]),
                  "err %+.3e ppm exceeds %g" % (e, EXACT_TOL))
    for o in cases:
        for t in ("col", "avg"):
            rel = o[t]["alpha"] / o["alpha"] - 1.0
            check(abs(rel) <= 5e-3, "alpha %s K=%d alpha=%.3f" % (t, o["k"], o["alpha"]),
                  "rel err %+.3e exceeds 5e-3" % rel)
    for o in exact:
        for t in ("col", "avg"):
            for est in ("phase", "bphls"):
                rel = abs(W.K0 * (1.0 + o[t][est] / 1e6) / o["beta"] - 1.0)
                check(rel <= 1e-6, "%s %s K=%d alpha=%.3f" % (est, t, o["k"], o["alpha"]),
                      "rel err %+.3e vs beta exceeds 1e-6" % rel)

    # (e) resolution invariance: same physical profile, same physical window
    for alpha in (0.5, 1.94113):
        a6 = run_case(6, alpha, 1.0, 1e-3)
        a12 = run_case(12, alpha, 1.0, 1e-3)
        for t in ("col", "avg"):
            rel = abs(a12[t]["beta"] / a6[t]["beta"] - 1.0)
            check(rel <= INV_TOL, "invariance %s alpha=%.3f" % (t, alpha),
                  "|beta12/beta6 - 1| = %.3e exceeds %g" % (rel, INV_TOL))
            print("[invariance] alpha=%.2f %s: beta(K=6)=%.12f beta(K=12)=%.12f"
                  " rel %+.3e ppm=%+9.4f vs %+9.4f"
                  % (alpha, t, a6[t]["beta"], a12[t]["beta"], rel,
                     a6[t]["ppm"], a12[t]["ppm"]))
    print("")

    if FAILS:
        print("FAILED %d assertion(s):" % len(FAILS))
        for f in FAILS:
            print("  - " + f)
        return 1
    print("PASS -- every assertion held")
    return 0


if __name__ == "__main__":
    sys.exit(main())
