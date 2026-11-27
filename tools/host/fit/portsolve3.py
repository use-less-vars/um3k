#!/usr/bin/env python3
"""portsolve3.py -- standalone phase-constant (beta) extractor for FIT plane dumps.

Reads an .npz containing the plane fields written by the FIT solver, reduces the
strip cross-section to a one-dimensional complex line voltage V (vertical E field
integrated through the substrate) and a line current W (horizontal H field
integrated over the strip width above the substrate), then extracts the
propagation constant beta from the station series in three independent ways:

  1. local unwrapped-phase slope profile   (beta as a function of station index)
  2. global exact two-wave least-squares fit
         v(x) = A exp(-j beta (x-x0)) + B exp(+j beta (x-x0))
     with a grid scan on (0, pi/cell] followed by a golden-section refinement,
     a curvature-derived sigma_beta, and the residual at beta*(1 +/- 1 %) -- the
     central resolvability question (is a 1 % change in beta visible at all?)
  3. windowed version of (2), which exposes drift along the line.

numpy only.  No scipy, no emfit import, no code shared with the solver.

Reductions (units: metres, radians)
    V(st) = -sum_{k < n_sub} Ez[st, iy_node, k] * cell        (vertical E path)
    W(st) =  sum_{iy in strip} Hz[st, iy, zrow] * cell        (current over width)

Usage
    python3 logs/portsolve3.py dump.npz
    python3 logs/portsolve3.py dump.npz --n-strip 4 --n-sub 4 --obs W
    python3 logs/portsolve3.py --selftest
"""

import argparse
import math
import sys

import numpy as np


# ----------------------------------------------------------------------------
# small helpers
# ----------------------------------------------------------------------------

def section(title):
    print("")
    print(title)
    print("-" * len(title))


def pick(dump, names, required=False):
    """first array present among names (aliases differ between dumps)."""
    for nm in names:
        if nm in dump:
            return np.asarray(dump[nm]), nm
    if required:
        raise SystemExit("missing required array: %s" % " / ".join(names))
    return None, None


def _run_below(p, rel):
    """longest contiguous run of p < rel*median(p); returns (lo, hi) or None."""
    p = np.asarray(p, dtype=float)
    if p.size < 3:
        return None
    med = float(np.median(p))
    if not np.isfinite(med) or med <= 0.0:
        return None
    mask = p < rel * med
    best = None
    i = 0
    while i < mask.size:
        if mask[i]:
            j = i
            while j + 1 < mask.size and mask[j + 1]:
                j += 1
            if best is None or (j - i) > (best[1] - best[0]):
                best = (i, j)
            i = j + 1
        else:
            i += 1
    return best


def detect_strip(Hz, station, rel=0.5):
    """depressed |Hz| run across the width; returns ((lo, hi), z row) or (None, None)."""
    prof = np.abs(Hz[station])
    best = None
    for k in range(prof.shape[1]):
        p = prof[:, k]
        run = _run_below(p, rel)
        if run is None:
            continue
        peak = float(np.max(p)) / max(float(np.median(p)), 1e-30)
        key = (run[1] - run[0], peak)
        if best is None or key > best[0]:
            best = (key, run, k)
    if best is None:
        return None, None
    return best[1], best[2]


def detect_n_sub(Ez, lo, hi, min_ratio=1.5):
    """sharpest |Ez| drop along z inside the strip; returns (n_sub, ratio)."""
    prof = np.abs(Ez[:, lo:hi + 1, :]).mean(axis=(0, 1))
    if prof.size < 3:
        return None, float("nan")
    ratios = prof[:-1] / np.maximum(prof[1:], 1e-300)
    k = int(np.argmax(ratios))
    return k + 1, float(ratios[k])


def build_x(dump, cell, n):
    """station coordinates [m] from whatever the dump provides."""
    xarr, _ = pick(dump, ["x", "station_x", "xs"])
    if xarr is not None and np.asarray(xarr).size == n:
        return np.asarray(xarr, dtype=float).ravel(), "x"
    cs, _ = pick(dump, ["station_cells", "cells", "station_steps"])
    if cs is not None:
        cs = np.asarray(cs, dtype=float).ravel()
        if cs.size >= n and cs[0] == 0.0 and np.all(np.diff(cs[:n]) >= 0.0):
            return cs[:n] * cell, "station_cells (grid indices)"
        if cs.size >= n:
            steps = cs[: n - 1]
        elif cs.size == n - 1:
            steps = cs
        elif cs.size > 0:
            steps = np.full(n - 1, float(np.median(cs)))
        else:
            steps = np.ones(n - 1)
        if n == 1:
            return np.zeros(1), "single station"
        return np.concatenate([[0.0], np.cumsum(steps)]) * cell, "station_cells (steps)"
    return np.arange(n) * cell, "uniform 1 cell"


# ----------------------------------------------------------------------------
# phase slope profile
# ----------------------------------------------------------------------------

def local_slopes(x, ph, half):
    """least-squares slope of the unwrapped phase over +/- half stations."""
    out = np.full(x.size, np.nan)
    for i in range(x.size):
        a = max(0, i - half)
        b = min(x.size, i + half + 1)
        if b - a < 3:
            continue
        xs = x[a:b]
        ys = ph[a:b]
        M = np.column_stack([xs - xs.mean(), np.ones_like(xs)])
        sol, *_ = np.linalg.lstsq(M, ys, rcond=None)
        out[i] = sol[0]
    return out


# ----------------------------------------------------------------------------
# exact two-wave least squares
# ----------------------------------------------------------------------------

def two_wave_fit(x, v, beta, x0):
    """complex LS for (A, B) at fixed beta; returns (coeffs, sum |r|^2)."""
    u = np.exp(-1j * beta * (x - x0))
    w = np.exp(+1j * beta * (x - x0))
    M = np.column_stack([u, w])
    G = M.conj().T @ M
    rhs = M.conj().T @ v
    try:
        c = np.linalg.solve(G, rhs)
    except np.linalg.LinAlgError:
        c, *_ = np.linalg.lstsq(M, v, rcond=None)
    r = v - M @ c
    return c, float(np.sum(np.abs(r) ** 2))


def residual_cost(x, v, x0):
    def f(beta):
        return two_wave_fit(x, v, beta, x0)[1]
    return f


def golden_min(f, a, b, iters=60):
    gr = (math.sqrt(5.0) - 1.0) / 2.0
    c = b - gr * (b - a)
    d = a + gr * (b - a)
    fc = f(c)
    fd = f(d)
    for _ in range(iters):
        if fc < fd:
            b, d, fd = d, c, fc
            c = b - gr * (b - a)
            fc = f(c)
        else:
            a, c, fc = c, d, fd
            d = a + gr * (b - a)
            fd = f(d)
    return 0.5 * (a + b)


def solve_global(x, v, x0, hi_beta, grid=400):
    """grid scan on (0, hi_beta] then golden-section refinement."""
    f = residual_cost(x, v, x0)
    betas = np.linspace(hi_beta / (grid + 1.0), hi_beta, grid)
    costs = np.array([f(b) for b in betas])
    i = int(np.argmin(costs))
    lo = betas[max(i - 1, 0)]
    hi = betas[min(i + 1, betas.size - 1)]
    if hi <= lo:
        lo, hi = betas[0], betas[-1]
    b = golden_min(f, lo, hi, 60)
    c, r = two_wave_fit(x, v, b, x0)
    n = x.size
    h = max(1e-3 * b, 1e-9)
    curv = (f(b + h) - 2.0 * f(b) + f(b - h)) / (h * h)
    sigma = math.sqrt(max(2.0 * r / (curv * max(n - 2, 1)), 0.0)) if curv > 0 else float("nan")
    return {
        "beta": b, "A": c[0], "B": c[1], "resid": r, "curv": curv,
        "sigma": sigma, "resid_m1": f(b * 0.99), "resid_p1": f(b * 1.01),
        "grid_beta": float(betas[i]), "grid_cost": float(costs[i]),
        "grid_step": float(betas[1] - betas[0]), "n": n,
    }


def windowed_fits(x, v, x0, hi_beta, nwin, nstep, grid=200):
    n = x.size
    nwin = int(min(max(nwin, 8), n))
    starts = list(range(0, max(n - nwin, 0) + 1, max(nstep, 1)))
    if not starts or starts[-1] != n - nwin:
        starts.append(max(n - nwin, 0))
    out = []
    for s in starts:
        sx = x[s:s + nwin]
        sv = v[s:s + nwin]
        fit = solve_global(sx, sv, sx[0], hi_beta, grid=grid)
        fit["start"] = s
        fit["xc"] = 0.5 * (sx[0] + sx[-1])
        out.append(fit)
    return out


def fit_trend(xc, betas):
    """linear trend of windowed beta vs window centre; returns (slope, r2)."""
    if xc.size < 2:
        return float("nan"), float("nan")
    M = np.column_stack([xc - xc.mean(), np.ones_like(xc)])
    sol, *_ = np.linalg.lstsq(M, betas, rcond=None)
    pred = M @ sol
    ss_res = float(np.sum((betas - pred) ** 2))
    ss_tot = float(np.sum((betas - betas.mean()) ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else float("nan")
    return float(sol[0]), r2


# ----------------------------------------------------------------------------
# reporting
# ----------------------------------------------------------------------------

def propagation_report(tag, x, val, hi_beta, half):
    section("BETA PROPAGATION (%s)" % tag)
    ph = np.unwrap(np.angle(val))
    beta_local = -local_slopes(x, ph, half)
    med = float(np.nanmedian(beta_local))
    if np.isfinite(med) and med < 0.0:
        beta_local = -beta_local
        med = -med
        print("  note: sign convention taken from the data (conjugate case)")
    k = x.size
    third = max(k // 3, 1)
    near = float(np.nanmedian(beta_local[:third]))
    far = float(np.nanmedian(beta_local[-third:]))
    scat = float(np.nanstd(beta_local))
    print("  local unwrapped-phase slope profile, %d stations, +/-%d window:"
          % (k, half))
    print("    beta_local median  = %14.6f rad/m" % med)
    print("    beta_local min/max = %14.6f / %.6f rad/m"
          % (float(np.nanmin(beta_local)), float(np.nanmax(beta_local))))
    print("    first third / last third = %12.6f / %.6f rad/m" % (near, far))
    print("    scatter (std)      = %14.6f rad/m  (%.4f %%)"
          % (scat, 100.0 * scat / med if med else float("nan")))

    fit = solve_global(x, val, x[0], hi_beta, grid=400)
    A, B, beta = fit["A"], fit["B"], fit["beta"]
    rms = math.sqrt(fit["resid"] / max(k, 1))
    ba = abs(B) / abs(A) if abs(A) > 0 else float("nan")
    rel_sigma = 100.0 * fit["sigma"] / beta if beta else float("nan")
    print("  global exact two-wave fit (A exp(-j beta (x-x0)) + B exp(+j beta (x-x0))):")
    print("    beta_global  = %14.6f rad/m   (grid min %.1f, grid step %.2f rad/m)"
          % (beta, fit["grid_beta"], fit["grid_step"]))
    print("    A = %12.6e %+12.6e j    |A| = %12.6e" % (A.real, A.imag, abs(A)))
    print("    B = %12.6e %+12.6e j    |B| = %12.6e    |B/A| = %.6f"
          % (B.real, B.imag, abs(B), ba))
    print("    resid_min = %14.6e   (sum |r|^2 over N=%d, rms = %.6e)"
          % (fit["resid"], k, rms))
    print("    curvature d2cost/dbeta2 = %14.6e" % fit["curv"])
    print("    sigma_beta (curvature)  = %14.6f rad/m  (%.4f %% of beta)"
          % (fit["sigma"], rel_sigma))
    r1 = fit["resid_m1"] / fit["resid"] if fit["resid"] > 0 else float("inf")
    r2 = fit["resid_p1"] / fit["resid"] if fit["resid"] > 0 else float("inf")
    print("    resid at beta*(1-0.01) = %14.6e  (x %.6f resid_min)" % (fit["resid_m1"], r1))
    print("    resid at beta*(1+0.01) = %14.6e  (x %.6f resid_min)" % (fit["resid_p1"], r2))
    worst = min(r1, r2)
    if worst > 1.5:
        word = "RESOLVED (a 1 % shift is far above the noise floor)"
    elif worst < 1.05:
        word = "NOT RESOLVED (a 1 % shift is inside the noise floor)"
    else:
        word = "MARGINAL (a 1 % shift is only partly visible)"
    print("    resolvability  : %s" % word)
    return {
        "beta_global": beta, "BA": ba, "beta_near": near, "beta_far": far,
        "scatter": scat, "sigma": fit["sigma"], "resid": fit["resid"],
        "fit": fit,
    }


def window_report(tag, x, val, hi_beta, nwin, nstep):
    section("WINDOWED FIT (%s)" % tag)
    wins = windowed_fits(x, val, x[0], hi_beta, nwin, nstep, grid=200)
    print("  %d windows of %d stations, step %d, last window anchored at station %d"
          % (len(wins), min(max(nwin, 8), x.size), nstep, x.size - 1))
    print("   start   xc[mm]     beta[rad/m]    |B/A|     resid_min    sigma_beta   dbeta[%%]")
    ref = wins[0]["beta"] if wins else float("nan")
    for w in wins:
        d = 100.0 * (w["beta"] - ref) / ref if ref else float("nan")
        ba = abs(w["B"]) / abs(w["A"]) if abs(w["A"]) > 0 else float("nan")
        print("%6d %9.4f  %14.6f  %8.5f  %12.5e  %11.6f  %+8.4f"
              % (w["start"], 1e3 * w["xc"], w["beta"], ba, w["resid"], w["sigma"], d))
    xc = np.array([w["xc"] for w in wins])
    betas = np.array([w["beta"] for w in wins])
    slope, r2 = fit_trend(xc, betas)
    spread = float(np.max(betas) - np.min(betas))
    mean = float(np.mean(betas))
    if xc.size >= 2:
        print("  trend: dbeta/dx = %+.6f rad/m per mm   (r2 = %.4f)" % (1e-3 * slope, r2))
    print("  window beta: first = %.6f, last = %.6f, spread = %.6f rad/m (%.4f %% of mean)"
          % (betas[0], betas[-1], spread, 100.0 * spread / mean if mean else float("nan")))
    return wins


def print_station_table(x, cell, V, W, max_rows=40):
    section("STATION TABLE")
    n = x.size
    if n <= max_rows:
        idx = list(range(n))
    else:
        idx = list(range(12)) + [-1] + list(range(n - 8, n))
    print("   i     x[mm]   x/cell        |V|         argV[deg]         |W|        argW[deg]")
    for i in idx:
        if i < 0:
            print("   ...   (truncated)")
            continue
        print("%4d %9.4f %8.2f  %12.6e %10.3f  %12.6e %10.3f"
              % (i, 1e3 * x[i], x[i] / cell if cell else float("nan"),
                 abs(V[i]), math.degrees(np.angle(V[i])),
                 abs(W[i]), math.degrees(np.angle(W[i]))))


# ----------------------------------------------------------------------------
# main analysis
# ----------------------------------------------------------------------------

def run(args):
    dump = {}
    with np.load(args.npz, allow_pickle=True) as z:
        for k in z.files:
            dump[k] = z[k]

    known = ["plane_Ey", "plane_Ez", "plane_Hy", "plane_Hz", "plane_Ex", "plane_Hx",
             "station_cells", "cell", "x", "plane_f", "f"]

    section("INPUT")
    print("  file              : %s" % args.npz)
    print("  arrays in dump    : %d" % len(dump))
    Ey, kn_ey = pick(dump, ["plane_Ey"])
    Ez, kn_ez = pick(dump, ["plane_Ez"], required=True)
    Hy, kn_hy = pick(dump, ["plane_Hy"], required=True)
    Hz, kn_hz = pick(dump, ["plane_Hz"], required=True)
    Ex, _ = pick(dump, ["plane_Ex"])
    Hx, _ = pick(dump, ["plane_Hx"])
    cs, _ = pick(dump, ["station_cells"])
    freqs, kn_f = pick(dump, ["plane_f", "f", "freq"])
    for nm, arr in ((kn_ey, Ey), (kn_ez, Ez), (kn_hy, Hy), (kn_hz, Hz),
                    ("plane_Ex", Ex), ("plane_Hx", Hx),
                    ("station_cells", cs), ("plane_f", freqs)):
        if arr is not None:
            print("  %-16s: shape %s" % (nm, tuple(np.shape(arr))))
    ignored = [k for k in dump if k not in known]
    print("  ignored keys      : %d%s" % (len(ignored),
          ("  (" + ", ".join(ignored[:6]) + ("...)" if len(ignored) > 6 else ")"))
           if ignored else ""))
    if freqs is not None:
        fv = np.asarray(freqs, dtype=float).ravel()
        if fv.size:
            print("  frequency         : %.6f GHz" % (fv[0] / 1e9))

    Ez = np.asarray(Ez)
    if Ez.ndim != 3:
        raise SystemExit("plane_Ez must be (n, ny+1, nz), got %s" % (Ez.shape,))
    n, ny1, nz = Ez.shape
    Hz = np.asarray(Hz)
    ny = Hz.shape[1]

    cell, kn_cell = pick(dump, ["cell", "cell_m", "cell_size", "dx", "h", "pitch"])
    if args.cell is not None:
        cell = float(args.cell)
        src = "--cell"
    elif cell is not None:
        cell = np.asarray(cell, dtype=float).ravel()
        src = "key '%s'" % kn_cell
        if cell.size >= 3:
            print("  (cell triple given, lateral spacing used)")
        cell = float(cell[0])
    else:
        cell = 1.0
        src = "FALLBACK 1.0 (no cell in dump; pass --cell)"
    if not np.isfinite(cell) or cell <= 0.0:
        raise SystemExit("cell must be positive")
    x, xsrc = build_x(dump, cell, n)

    section("GEOMETRY")
    print("  stations          : %d" % n)
    print("  plane_Ez          : %s  (n, ny+1, nz)" % (tuple(Ez.shape),))
    print("  plane_Hz          : %s  (n, ny, nz+1)" % (tuple(Hz.shape),))
    print("  cell              : %.6f um   (from %s)" % (1e6 * cell, src))
    print("  x stations        : %.6f .. %.6f mm  (from %s)"
          % (1e3 * x[0], 1e3 * x[-1], xsrc))
    if n > 1:
        dx = np.diff(x)
        print("  station spacing   : min %.6f mm, max %.6f mm, mean %.6f mm"
              % (1e3 * dx.min(), 1e3 * dx.max(), 1e3 * dx.mean()))

    st_mid = n // 2
    strip, zrow_auto = detect_strip(Hz, st_mid, rel=0.5)
    if args.n_strip is not None:
        lo = args.y_strip_lo if args.y_strip_lo is not None else max(0, (ny - args.n_strip) // 2)
        hi = min(ny - 1, lo + args.n_strip - 1)
        print("  strip y nodes     : %d..%d (%d nodes, from --n-strip)" % (lo, hi, hi - lo + 1))
    elif strip is not None:
        lo, hi = strip
        print("  strip y nodes     : %d..%d (%d nodes, autodetected from depressed |Hz|"
              " at station %d, z row %d)" % (lo, hi, hi - lo + 1, st_mid, zrow_auto))
    else:
        lo, hi = 0, min(ny - 1, 0)
        print("  strip y nodes     : autodetect FAILED (no depressed |Hz| run);"
              " using y=%d, pass --n-strip" % lo)
    if args.y_strip_lo is not None and args.n_strip is None:
        lo = max(0, args.y_strip_lo)
        hi = max(lo, hi)
        print("  strip y nodes     : shifted to %d..%d (from --y-strip-lo)" % (lo, hi))

    iy_node = args.iy_node if args.iy_node is not None else min(ny1 - 1, (lo + hi) // 2)
    zrow = args.zrow if args.zrow is not None else None

    if args.n_sub is not None:
        n_sub = int(args.n_sub)
        ratio = float("nan")
        print("  n_sub             : %d (from --n-sub)" % n_sub)
    else:
        n_sub, ratio = detect_n_sub(Ez, lo, hi, min_ratio=1.5)
        if n_sub is None or not (ratio >= 1.5):
            raise SystemExit("n_sub autodetect failed (best drop ratio %s < 1.5);"
                             " pass --n-sub" % ("%.3f" % ratio if np.isfinite(ratio) else "n/a"))
        print("  n_sub             : %d (autodetected: |Ez| drop x %.3f at z edge %d)"
              % (n_sub, ratio, n_sub))
    n_sub = max(1, min(n_sub, nz))
    if zrow is None:
        zrow = min(n_sub + 1, ny1 - 1)
    zrow = max(0, min(zrow, Hz.shape[2] - 1))
    print("  V y node / n_sub  : y=%d, cells 0..%d" % (iy_node, n_sub - 1))
    print("  W z row           : %d" % zrow)
    print("  Nyquist bound     : beta <= pi/cell = %.6f rad/m" % (math.pi / cell))

    V = -np.sum(Ez[:, iy_node, :n_sub], axis=1) * cell
    W = np.sum(Hz[:, lo:hi + 1, zrow], axis=1) * cell

    print_station_table(x, cell, V, W)

    hi_beta = math.pi / cell
    rep_v = propagation_report("V", x, V, hi_beta, args.half)
    rep_w = propagation_report("W", x, W, hi_beta, args.half)
    win_v = window_report("V", x, V, hi_beta, args.nwin, args.nstep)
    win_w = window_report("W", x, W, hi_beta, args.nwin, args.nstep)

    section("SUMMARY")
    rep = rep_v if args.obs == "V" else rep_w
    wins = win_v if args.obs == "V" else win_w
    betas = np.array([w["beta"] for w in wins])
    xc = np.array([w["xc"] for w in wins])
    beta_far = float(betas[-1])
    beta_near = float(betas[0])
    scatter = float(np.std(betas, ddof=1)) if betas.size > 1 else 0.0
    print("SUMMARY obs=%s beta_global=%.6f |B/A|=%.6f beta_far=%.6f beta_near=%.6f"
          " scatter=%.6f sigma_beta=%.6f"
          % (args.obs, rep["beta_global"], rep["BA"], beta_far, beta_near,
             scatter, rep["sigma"]))
    slope, r2 = fit_trend(xc, betas)
    drift = beta_far - beta_near
    se = scatter / math.sqrt(max(betas.size, 1))
    tol = max(3.0 * se, 0.005 * rep["beta_global"])
    if abs(drift) <= tol:
        verdict = "AGREES"
    elif (abs(drift) >= 0.02 * rep["beta_global"] and np.isfinite(r2) and r2 > 0.5
          and np.sign(slope) == np.sign(drift)):
        verdict = "DRIFTS"
    else:
        verdict = "INCONCLUSIVE"
    print("OVERALL verdict=%s" % verdict)


# ----------------------------------------------------------------------------
# selftest (no input file needed)
# ----------------------------------------------------------------------------

def _synth(x, beta, A=1.0, B=0.0, x0=0.0):
    return A * np.exp(-1j * beta * (x - x0)) + B * np.exp(+1j * beta * (x - x0))


def selftest():
    cell = 266.6667e-6
    beta = 227.0
    n = 95
    x = np.arange(n) * cell
    x0 = x[0]
    hi = math.pi / cell
    print("SELFTEST setup: %d stations, cell %.6f um, beta_hypothesis %.6f rad/m,"
          " span %.4f mm" % (n, 1e6 * cell, beta, 1e3 * (x[-1] - x[0])))
    results = []

    def record(name, ok, lines):
        print("SELFTEST %s: %s" % (name, "PASS" if ok else "FAIL"))
        for ln in lines:
            print("    " + ln)
        results.append((name, bool(ok)))

    # (a) pure travelling wave, exact recovery
    v = _synth(x, beta, 1.0, 0.0, x0)
    fit = solve_global(x, v, x0, hi)
    err = (fit["beta"] - beta) / beta
    record("a_single_wave", abs(err) < 1e-6,
           ["beta_true=%.6f beta_fit=%.6f rel_err=%.3e"
            % (beta, fit["beta"], err),
            "|B/A|=%.3e (should be ~0), sigma_beta=%.3e rad/m"
            % (abs(fit["B"]) / abs(fit["A"]), fit["sigma"])])

    # (b) strong standing wave: the fit must still return beta and |B/A|
    ba_true = 0.5
    v = _synth(x, beta, 1.0, ba_true * np.exp(1j * 0.7), x0)
    fit = solve_global(x, v, x0, hi)
    err = (fit["beta"] - beta) / beta
    ph = np.unwrap(np.angle(v))
    naive = -local_slopes(x, ph, 3)
    naive_med = float(np.nanmedian(naive))
    worst = float(np.nanmax(np.abs(naive - beta))) / beta
    record("b_two_wave_reflection",
           abs(err) < 1e-6 and abs(abs(fit["B"]) / abs(fit["A"]) - ba_true) < 1e-3,
           ["beta_fit=%.6f rel_err=%.3e |B/A|_fit=%.6f |B/A|_true=%.6f"
            % (fit["beta"], err, abs(fit["B"]) / abs(fit["A"]), ba_true),
            "naive phase slope: median=%.6f (rel %.3e), worst point rel dev %.3e"
            " -> the two-wave fit is the reason this test passes"
            % (naive_med, (naive_med - beta) / beta, worst)])

    # (c) evanescent contamination on a 40-station window: does it bias beta
    #     by more than +0.2 % (the claim this test was written to check)?
    nwin = 40
    xs = x[:nwin]
    c_ev, kappa = 0.02, 400.0
    v = _synth(xs, beta, 1.0, 0.0, xs[0]) + c_ev * np.exp(-kappa * (xs - xs[0]))
    fit = solve_global(xs, v, xs[0], hi)
    bias = (fit["beta"] - beta) / beta
    span = xs[-1] - xs[0]
    record("c_evanescent_bias", bias > 0.002,
           ["window %d stations = %.4f mm, c=%.4f, kappa=%.1f 1/m (1/kappa=%.3f mm)"
            % (nwin, 1e3 * span, c_ev, kappa, 1e3 / kappa),
            "beta_fit=%.9f beta_true=%.6f bias=%.3e (%.3e %%)"
            % (fit["beta"], beta, bias, 100.0 * bias),
            "claim under test: contamination pushes beta high by >0.2%%"
            " -> measured %+.2e %%" % (100.0 * bias)])

    # (d) 2 % complex noise: claim under test is <0.01 % recovery
    rng = np.random.default_rng(7)
    v0 = _synth(x, beta, 1.0, 0.0, x0)
    v = v0 + 0.02 * (rng.standard_normal(n) + 1j * rng.standard_normal(n)) / math.sqrt(2.0)
    fit = solve_global(x, v, x0, hi)
    err = (fit["beta"] - beta) / beta
    record("d_noise_2pct", abs(err) < 1e-4,
           ["beta_fit=%.6f rel_err=%.3e (%.4f %%), sigma_beta=%.6f rad/m (%.4f %%)"
            % (fit["beta"], err, 100.0 * err, fit["sigma"], 100.0 * fit["sigma"] / beta),
            "claim under test: |rel_err| < 1e-4 (0.01 %%) -> measured %.2e %%" % (100.0 * err)])

    # (e) phase slope profile and global fit agree on a clean line
    v = _synth(x, beta, 1.0, 0.0, x0)
    rep_beta = solve_global(x, v, x0, hi)["beta"]
    ph = np.unwrap(np.angle(v))
    naive = -local_slopes(x, ph, 3)
    med = float(np.nanmedian(naive))
    wins = windowed_fits(x, v, x0, hi, 40, 5, grid=200)
    wb = np.array([w["beta"] for w in wins])
    dev = abs(med - rep_beta) / rep_beta
    record("e_phase_slope_agrees",
           dev < 1e-3 and float(np.max(np.abs(wb - rep_beta))) / rep_beta < 1e-3,
           ["phase-slope median=%.9f vs fit=%.9f (rel %.3e)"
            % (med, rep_beta, dev),
            "%d windows: max |beta-beta_fit|/beta = %.3e"
            % (wins.__len__(), float(np.max(np.abs(wb - rep_beta))) / rep_beta)])

    # (f) autodetect: depressed |Hz| run across the width and the |Ez| z drop
    ny, nz = 16, 10
    Hz = np.ones((n, ny, nz + 1), dtype=complex)
    Hz[:, 6:10, :] = 0.05
    Ez = np.ones((n, ny + 1, nz), dtype=complex)
    Ez[:, :, 4:] = 0.1
    strip, zrow_det = detect_strip(Hz, n // 2, rel=0.5)
    n_sub_det, ratio = detect_n_sub(Ez, 6, 9)
    record("f_autodetect",
           strip == (6, 9) and n_sub_det == 4 and ratio >= 1.5,
           ["strip run detected %s (true (6, 9)) on z row %s"
            % (strip, zrow_det),
            "n_sub detected %s with drop ratio %.3f (true 4, ratio 10.0)"
            % (n_sub_det, ratio)])

    passed = sum(1 for _, ok in results if ok)
    print("SELFTEST SUMMARY: %d/%d passed" % (passed, len(results)))
    return 0 if passed == len(results) else 1


# ----------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(
        description="independent beta extractor for FIT plane dumps (numpy only)")
    ap.add_argument("npz", nargs="?", help="FIT plane dump (.npz)")
    ap.add_argument("--cell", type=float, default=None, help="grid cell [m]")
    ap.add_argument("--n-strip", type=int, default=None, help="strip width in y cells")
    ap.add_argument("--y-strip-lo", type=int, default=None, help="first strip y index")
    ap.add_argument("--iy-node", type=int, default=None, help="y node used for V")
    ap.add_argument("--n-sub", type=int, default=None, help="substrate cells below the strip")
    ap.add_argument("--zrow", type=int, default=None, help="z row used for W")
    ap.add_argument("--nwin", type=int, default=40, help="window length in stations")
    ap.add_argument("--nstep", type=int, default=5, help="window step in stations")
    ap.add_argument("--half", type=int, default=3, help="phase-slope half window")
    ap.add_argument("--obs", choices=("V", "W"), default="V", help="observation for SUMMARY")
    ap.add_argument("--selftest", action="store_true", help="run built-in checks, no input")
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    if not args.npz:
        ap.error("no dump given (use --selftest for the built-in check)")
    run(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
