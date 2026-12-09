#!/usr/bin/env python3
"""Bias benchmark of propagation-constant estimators against a KNOWN beta.

Synthetic field on the real 406-station geometry::

    x_i = (18 + i) * 2.6666666666666667e-04 m,   i = 0..405   (span 0.108 m)
    v(x) = A exp(-g x) + B exp(+g x),   g = alpha + 1j*beta,   B = A * gamma

which is exactly the ``n_wave=2`` model of :func:`emfit.ports.fit_beta`.  The
optional noise is complex circular Gaussian with per-station relative sigma::

    v += noise_rel * |v| * (randn + 1j*randn) / sqrt(2)

Estimators benchmarked, all scored against the known ``beta``:

    FAR{w}     forward-only phase slope over the LAST w stations
               (``far_window.fit_far`` if importable, else a local replica)
    N1_full    emfit.ports.fit_beta(x, v, n_wave=1)
    N2_full    emfit.ports.fit_beta(x, v, n_wave=2)      (+ gamma, residual)
    LINE1_full emfit.ports.fit_line(x, v, n_wave=1)      (alpha, beta, sigmas)
    LINE2_full emfit.ports.fit_line(x, v, n_wave=2)

Usage::

    python3 tools/host/c9/estimator_benchmark.py --selftest
    python3 tools/host/c9/estimator_benchmark.py --stage bias  [--resume]
    python3 tools/host/c9/estimator_benchmark.py --stage beta2 [--resume]
    python3 tools/host/c9/estimator_benchmark.py --stage noise [--resume]

Each stage appends rows to ``tools/host/c9/out/estimator_benchmark_<stage>.csv``
one row at a time, flushing after every row, so a partial run stays usable.
``--resume`` skips grid cells already present in that CSV (a cell is skipped if
any of its rows is present, so a cell interrupted half way is treated as done).
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT_DIR = os.path.join(HERE, "out")

for _p in (HERE, REPO):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from emfit import ports as PORTS

try:                                   # the ONE window definition (see _window_span)
    from far_window import derive_station_cells as _derive_cells
    from far_window import far_window as _far_window
    WINDOW_ROUTE = "far_window.far_window IMPORTED (%s)" % _far_window.__module__
except Exception as _exc:              # noqa: BLE001 - report, never crash
    _derive_cells = None
    _far_window = None
    WINDOW_ROUTE = ("far_window.far_window UNAVAILABLE (%s: %s) - falling back "
                    "to X[-w:] for every window" % (type(_exc).__name__, _exc))

N_STATIONS = 406
DX = 2.6666666666666667e-04
X0 = 18.0
X = (X0 + np.arange(N_STATIONS, dtype=float)) * DX

FAR_WINDOWS = (100, 150, 200, 250, 300)
FAR_LABELS = tuple("FAR%d" % w for w in FAR_WINDOWS)
LINE2_LABELS = tuple("LINE2_%d" % w for w in FAR_WINDOWS)
ESTIMATORS = FAR_LABELS + LINE2_LABELS + ("N1_full", "N2_full", "LINE1_full",
                                          "LINE2_full")

# Geometry the far windows are defined on (far_window.analyse() defaults for the
# Campaign A captures: nx=440, ix_port=7, n_pml=6 at cells 18..423, guard=11).
BENCH_NX = 440
BENCH_IX_PORT = 7
BENCH_N_PML = 6
FAR_GUARD = 11

COLUMNS = ("beta_true", "alpha_true", "gam_abs", "gam_theta_deg", "noise_rel",
           "seed", "estimator", "beta_ppm_err", "abs_alpha_err", "extra")

GAM_ABS_GRID = (0.0, 0.005, 0.01, 0.02, 0.05, 0.10, 0.15, 0.20)
THETA_GRID = (0, 90, 180, 270)

BIAS_BETA = 129.15
BIAS_ALPHAS = (0.0, 0.074, 1.02)
BETA2_BETA = 122.45
BETA2_ALPHAS = (0.0, 1.02)

NOISE_BETA = 129.15
NOISE_ALPHA = 0.074
NOISE_GAM_ABS = (0.0, 0.05, 0.10)
NOISE_THETA = (0, 180)
NOISE_REL = (1e-5, 4e-5, 4e-4, 1e-3)
NOISE_SEEDS_PER_CELL = 8

# lowgam: the range the real data actually occupies (|Gamma| = 2e-5 .. 2.3e-4),
# bracketed so the extrapolation the bias grid needs becomes visible.
LOWGAM_GAM_ABS = (0.0, 1e-5, 3e-5, 1e-4, 3e-4, 1e-3)
LOWGAM_THETA = (0, 90, 180, 270)
LOWGAM_BETAS = (129.15, 122.45)
LOWGAM_ALPHAS = (0.0, 0.074, 0.746)
LOWGAM_ESTIMATORS = FAR_LABELS + LINE2_LABELS + ("LINE2_full", "N2_full")
LOWGAM_PIVOT_BETA = 129.15
LOWGAM_PIVOT_ALPHA = 0.746


# --------------------------------------------------------------------------
# far-window estimator: import the real one, fall back to a local replica
# --------------------------------------------------------------------------

def _lsq_line(xx, yy):
    """Least squares ``y = a + b*x``; returns (a, b, se_b, residuals)."""
    n = xx.size
    xm = xx.mean()
    ym = yy.mean()
    sxx = float(np.sum((xx - xm) ** 2))
    sxy = float(np.sum((xx - xm) * (yy - ym)))
    b = sxy / sxx
    a = ym - b * xm
    res = yy - (a + b * xx)
    ss = float(np.sum(res ** 2))
    s2 = ss / (n - 2) if n > 2 else float("nan")
    se_b = float(np.sqrt(s2 / sxx)) if s2 > 0.0 else 0.0
    return a, b, se_b, res


def _fit_far_local(xx, vv):
    """Local replica of ``far_window.fit_far`` (used only if import fails).

    Single travelling wave: ``phi = unwrap(angle v)`` -> ``beta = -slope`` and
    ``log|v|`` -> ``alpha = -slope``, two independent real straight-line fits.
    """
    xx = np.asarray(xx, dtype=float)
    vv = np.asarray(vv, dtype=complex)
    n = int(xx.size)
    if n < 3:
        return dict(n=n, ok=False, why="fewer than 3 points")
    phi = np.unwrap(np.angle(vv))
    a_f, b_f, se_b, res_f = _lsq_line(xx, phi)
    beta = -b_f
    res_phase_deg = res_f * 180.0 / np.pi
    amp = np.abs(vv)
    if np.any(amp <= 0.0):
        return dict(n=n, ok=False, why="zero amplitude in window")
    a_m, b_m, se_m, res_m = _lsq_line(xx, np.log(amp))
    alpha = -b_m
    return dict(n=n, ok=True, why="", phi0=a_f, beta=beta, se_beta=se_b,
                alpha=alpha, se_alpha=se_m,
                rms_log=float(np.sqrt(np.mean(res_m ** 2))),
                rms_phase_deg=float(np.sqrt(np.mean(res_phase_deg ** 2))),
                max_phase_deg=float(np.max(np.abs(res_phase_deg))),
                logA=a_m)


def _load_far():
    try:
        from far_window import fit_far as _imported
    except Exception as exc:                      # noqa: BLE001 - report, never crash
        return _fit_far_local, ("local reimplementation "
                                "(import of far_window failed: %s: %s)"
                                % (type(exc).__name__, exc))
    return _imported, "far_window.fit_far IMPORTED (%s)" % _imported.__module__


FAR_FIT, FAR_ROUTE = _load_far()


def _window_span(n_far):
    """``(start, end)`` index range of the LAST ``n_far`` stations.

    Taken from ``far_window.far_window(js, nx, n_pml, n_far, guard)`` - the ONE
    window definition - so FAR{w} and LINE2_{w} see byte-identical (x, v)
    slices instead of two independently hardcoded index ranges.  Returns None
    when the real far_window is unavailable; the caller then keeps X[-w:].
    """
    if _far_window is None or _derive_cells is None:
        return None
    js, _note = _derive_cells(BENCH_NX, BENCH_IX_PORT, N_STATIONS, DX)
    start, end, _cutoff = _far_window(js, BENCH_NX, BENCH_N_PML, int(n_far),
                                      FAR_GUARD)
    if start is None or end is None:
        return None
    return int(start), int(end)


def _window_arrays(n_far, v):
    """The (x, v) slice of the trailing ``n_far`` stations."""
    span = _window_span(n_far)
    if span is None:
        return X[-int(n_far):], v[-int(n_far):]
    return X[span[0]:span[1] + 1], v[span[0]:span[1] + 1]


# --------------------------------------------------------------------------
# small helpers
# --------------------------------------------------------------------------

def _f(value, spec="%.10e"):
    """Format a float for the CSV; anything unusable becomes ``nan``."""
    if value is None:
        return "nan"
    try:
        fv = float(value)
    except (TypeError, ValueError):
        return "nan"
    if not np.isfinite(fv):
        return "nan"
    return spec % fv


def _kvs(pairs):
    """Compact ``k=v;k=v`` text with no spaces and no stray separators."""
    out = []
    for key, val in pairs:
        s = str(val).replace(" ", "_").replace(";", ",").replace("\n", "_")
        out.append("%s=%s" % (key, s))
    return ";".join(out)


def build_field(beta, alpha, gam_abs, theta_deg, noise_rel=0.0, rng=None):
    """Synthetic two-wave field on the real station axis; returns (v, gamma)."""
    g = complex(alpha, beta)
    theta = np.deg2rad(float(theta_deg))
    gamma = float(gam_abs) * complex(np.cos(theta), np.sin(theta))
    a = 1.0 + 0.0j
    b = a * gamma
    v = a * np.exp(-g * X) + b * np.exp(g * X)
    if noise_rel > 0.0:
        if rng is None:
            raise ValueError("noise_rel > 0 requires an rng")
        z = (rng.standard_normal(X.size) + 1j * rng.standard_normal(X.size)) / np.sqrt(2.0)
        v = v + float(noise_rel) * np.abs(v) * z
    return np.asarray(v, dtype=complex), gamma


def evaluate(v, beta_true, alpha_true, estimators=None):
    """Run the estimators on one synthetic field.

    ``estimators=None`` runs the historical set (FAR*, N1/N2_full, LINE1/2_full)
    exactly as before; pass a tuple of names to run a subset (lowgam stage).

    Returns a list of ``(estimator, beta_ppm_err, abs_alpha_err, extra)`` with
    floats (nan where an estimator reports nothing) and a compact extra string.
    """
    rows = []
    want = None if estimators is None else set(estimators)

    # --- forward-only phase slope over the last w stations -----------------
    for w in FAR_WINDOWS:
        name = "FAR%d" % w
        if want is not None and name not in want:
            continue
        x_w, v_w = _window_arrays(w, v)
        try:
            f = FAR_FIT(x_w, v_w)
            if not f.get("ok", False):
                rows.append((name, float("nan"), float("nan"),
                             _kvs([("ok", 0), ("why", f.get("why", ""))])))
                continue
            ppm = (float(f["beta"]) - beta_true) / beta_true * 1e6
            da = float(f["alpha"]) - alpha_true
            extra = _kvs([("se_beta", _f(f.get("se_beta"), "%.6e")),
                          ("alpha", _f(f.get("alpha"), "%.10e")),
                          ("rms_log", _f(f.get("rms_log"), "%.6e")),
                          ("rms_phase_deg", _f(f.get("rms_phase_deg"), "%.6e")),
                          ("n", int(f.get("n", 0)))])
            rows.append((name, ppm, da, extra))
        except Exception as exc:                  # noqa: BLE001
            rows.append((name, float("nan"), float("nan"),
                         _kvs([("error", "%s: %s" % (type(exc).__name__, exc))])))

    # --- two-wave joint fit with FREE alpha over the SAME windows -----------
    for w in FAR_WINDOWS:
        name = "LINE2_%d" % w
        if want is not None and name not in want:
            continue
        x_w, v_w = _window_arrays(w, v)
        span = _window_span(w)
        try:
            lf = PORTS.fit_line(x_w, v_w, n_wave=2)
            ppm = (lf.beta - beta_true) / beta_true * 1e6
            # alpha=None is recorded as nan, never substituted by 0
            da = float("nan") if lf.alpha is None else float(lf.alpha) - alpha_true
            extra = _kvs([("window", int(x_w.size)),
                          ("idx", "?" if span is None else "%d..%d" % span),
                          ("alpha", _f(lf.alpha, "%.10e")),
                          ("beta_sigma", _f(lf.beta_sigma, "%.6e")),
                          ("alpha_sigma", _f(lf.alpha_sigma, "%.6e")),
                          ("rho", _f(lf.rho, "%.6e")),
                          ("gamma_abs", _f(abs(lf.gamma), "%.10e")),
                          ("residual", _f(lf.residual, "%.6e")),
                          ("span", _f(x_w[-1] - x_w[0], "%.6g")),
                          ("n_wave", 2)])
            rows.append((name, ppm, da, extra))
        except Exception as exc:                  # noqa: BLE001
            rows.append((name, float("nan"), float("nan"),
                         _kvs([("error", "%s: %s" % (type(exc).__name__, exc))])))

    # --- full-span two-wave / one-wave fit_beta -----------------------------
    for name, n_wave in (("N1_full", 1), ("N2_full", 2)):
        if want is not None and name not in want:
            continue
        try:
            fb = PORTS.fit_beta(X, v, n_wave=n_wave)
            ppm = (fb.beta - beta_true) / beta_true * 1e6
            extra = _kvs([("residual", _f(fb.residual, "%.6e")),
                          ("gamma_abs", _f(abs(fb.gamma), "%.10e")),
                          ("gamma_arg_deg", _f(np.rad2deg(np.angle(fb.gamma)), "%.6e")),
                          ("backward_abs", _f(abs(fb.backward), "%.6e")),
                          ("forward_abs", _f(abs(fb.forward), "%.10e")),
                          ("n_stations", fb.n_stations),
                          ("span", _f(fb.span, "%.6g")),
                          ("n_wave", fb.n_wave)])
            rows.append((name, ppm, float("nan"), extra))
        except Exception as exc:                  # noqa: BLE001
            rows.append((name, float("nan"), float("nan"),
                         _kvs([("error", "%s: %s" % (type(exc).__name__, exc))])))

    # --- full-span fit_line (alpha and beta jointly) ------------------------
    for name, n_wave in (("LINE1_full", 1), ("LINE2_full", 2)):
        if want is not None and name not in want:
            continue
        try:
            lf = PORTS.fit_line(X, v, n_wave=n_wave)
            ppm = (lf.beta - beta_true) / beta_true * 1e6
            da = float("nan") if lf.alpha is None else float(lf.alpha) - alpha_true
            extra = _kvs([("alpha", _f(lf.alpha, "%.10e")),
                          ("beta_sigma", _f(lf.beta_sigma, "%.6e")),
                          ("alpha_sigma", _f(lf.alpha_sigma, "%.6e")),
                          ("rho", _f(lf.rho, "%.6e")),
                          ("gamma_abs", _f(abs(lf.gamma), "%.10e")),
                          ("residual", _f(lf.residual, "%.6e")),
                          ("n_wave", n_wave)])
            rows.append((name, ppm, da, extra))
        except Exception as exc:                  # noqa: BLE001
            rows.append((name, float("nan"), float("nan"),
                         _kvs([("error", "%s: %s" % (type(exc).__name__, exc))])))

    return rows


def _read_csv(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def _row_key(row):
    return (float(row["beta_true"]), float(row["alpha_true"]),
            float(row["gam_abs"]), float(row["gam_theta_deg"]),
            float(row["noise_rel"]), int(float(row["seed"])))


# --------------------------------------------------------------------------
# selftest
# --------------------------------------------------------------------------


def _gate(name, value, limit):
    """Print one gated check in the fixed CHECK format and return its verdict."""
    ok = bool(np.isfinite(value) and value <= limit)
    print("CHECK %s: %.6e vs %.1e -> %s"
          % (name, value, limit, "PASS" if ok else "FAIL"), flush=True)
    return ok


def selftest():
    """At alpha = 0 the two-wave model is exact, so the n_wave=2 fits must nail it."""
    # fit_beta's design is LOSSLESS (alpha fixed at 0), so the selftest is posed at alpha=0 where the two-wave model is exact; alpha!=0 runs measure the lossless-model bias.
    beta, alpha, gam_abs, theta_deg = 129.15, 0.0, 0.05, 60.0
    v, _gamma = build_field(beta, alpha, gam_abs, theta_deg, 0.0)

    print("selftest field: beta=%.17g alpha=%.17g |gamma|=%.17g theta_deg=%.17g "
          "n_stations=%d span=%.6g" % (beta, alpha, gam_abs, theta_deg,
                                       X.size, X[-1] - X[0]), flush=True)
    oks = []

    fb2 = PORTS.fit_beta(X, v, n_wave=2)
    rel_beta = abs(fb2.beta - beta) / abs(beta)
    err_gam = abs(abs(fb2.gamma) - gam_abs)
    print("N2_full: beta=%.17g  rel_err_beta=%.6e  gamma=(%.17g%+.17gj)  "
          "abs_gamma_err=%.6e  residual=%.6e"
          % (fb2.beta, rel_beta, fb2.gamma.real, fb2.gamma.imag, err_gam,
             fb2.residual), flush=True)
    oks.append(_gate("N2_full rel_err_beta", rel_beta, 1e-6))
    oks.append(_gate("N2_full abs_gamma_err", err_gam, 1e-3))

    fb1 = PORTS.fit_beta(X, v, n_wave=1)
    print("N1_full (not gated): beta=%.17g  rel_err_beta=%.6e  residual=%.6e"
          % (fb1.beta, abs(fb1.beta - beta) / abs(beta), fb1.residual), flush=True)

    lf2 = PORTS.fit_line(X, v, n_wave=2)
    rel_beta_line = abs(lf2.beta - beta) / abs(beta)
    err_alpha_line = (abs(lf2.alpha - alpha) if lf2.alpha is not None
                      else float("inf"))
    err_gam_line = abs(abs(lf2.gamma) - gam_abs)
    print("LINE2_full: alpha=%s  beta=%.17g  beta_sigma=%.6e  alpha_sigma=%s  "
          "rho=%s  abs_gamma_err=%.6e  residual=%.6e"
          % ("None" if lf2.alpha is None else "%.17g" % lf2.alpha,
             lf2.beta, lf2.beta_sigma, lf2.alpha_sigma, lf2.rho, err_gam_line,
             lf2.residual), flush=True)
    oks.append(_gate("LINE2_full rel_err_beta", rel_beta_line, 1e-12))
    oks.append(_gate("LINE2_full abs_alpha_err", err_alpha_line, 1e-12))
    oks.append(_gate("LINE2_full abs_gamma_err", err_gam_line, 1e-12))

    far150 = FAR_FIT(X[-150:], v[-150:])
    print("FAR150 (not gated): beta=%.17g  rel_err_beta=%.6e  alpha=%.17g"
          % (far150["beta"], abs(far150["beta"] - beta) / abs(beta),
             far150["alpha"]), flush=True)

    # Free (index-arithmetic only, so no runtime cost): FAR{w} and LINE2_{w}
    # must share one window definition.  Informational, NOT a gate.
    spans = ["%d:%s" % (w, "?" if _window_span(w) is None
                         else "%d..%d" % _window_span(w)) for w in FAR_WINDOWS]
    same = all(_window_span(w) is None
               or _window_arrays(w, v)[1] is not None
               and X[_window_span(w)[0]:_window_span(w)[1] + 1].size == w
               and np.array_equal(X[_window_span(w)[0]:_window_span(w)[1] + 1],
                                  X[-w:]) for w in FAR_WINDOWS)
    print("windows (from far_window.far_window): %s  == X[-w:] for all w: %s"
          % (", ".join(spans), same), flush=True)

    ok = bool(all(oks))
    print("SELFTEST: %s" % ("PASS" if ok else "FAIL"), flush=True)
    return 0 if ok else 1


# --------------------------------------------------------------------------
# stages
# --------------------------------------------------------------------------

def _write_row(writer, fh, beta_true, alpha_true, gam_abs, theta_deg,
               noise_rel, seed, est, ppm, da, extra):
    writer.writerow([
        _f(beta_true, "%.10g"), _f(alpha_true, "%.10g"), _f(gam_abs, "%.10g"),
        int(theta_deg), _f(noise_rel, "%.10g"), int(seed), est,
        _f(ppm, "%.10e"), _f(da, "%.10e"), extra,
    ])
    fh.flush()


def run_stage(stage, resume, base_seed):
    path = os.path.join(OUT_DIR, "estimator_benchmark_%s.csv" % stage)
    os.makedirs(OUT_DIR, exist_ok=True)

    done = set()
    if resume and os.path.exists(path) and os.path.getsize(path) > 0:
        for row in _read_csv(path):
            try:
                done.add(_row_key(row))
            except (KeyError, TypeError, ValueError):
                pass
        fh = open(path, "a", newline="")
        writer = csv.writer(fh)
        print("[%s] resume: %d grid-cell keys already in %s"
              % (stage, len(done), path), flush=True)
    else:
        fh = open(path, "w", newline="")
        writer = csv.writer(fh)
        writer.writerow(list(COLUMNS))
        fh.flush()
        print("[%s] writing %s" % (stage, path), flush=True)

    t0 = time.time()
    n_cell = 0
    try:
        if stage in ("bias", "beta2"):
            beta_true = BIAS_BETA if stage == "bias" else BETA2_BETA
            alphas = BIAS_ALPHAS if stage == "bias" else BETA2_ALPHAS
            n_total = len(GAM_ABS_GRID) * len(THETA_GRID) * len(alphas)
            for gam_abs in GAM_ABS_GRID:
                for theta_deg in THETA_GRID:
                    for alpha_true in alphas:
                        key = (float(beta_true), float(alpha_true),
                               float(gam_abs), float(theta_deg), 0.0, 0)
                        if key in done:
                            continue
                        v, _g = build_field(beta_true, alpha_true, gam_abs,
                                            theta_deg, 0.0)
                        rows = evaluate(v, beta_true, alpha_true)
                        for est, ppm, da, extra in rows:
                            _write_row(writer, fh, beta_true, alpha_true,
                                       gam_abs, theta_deg, 0.0, 0, est,
                                       ppm, da, extra)
                            print("[%s] gam=%.4g th=%d alpha=%.4g %-10s "
                                  "ppm=%.6g alpha_err=%s"
                                  % (stage, gam_abs, theta_deg, alpha_true, est,
                                     ppm, _f(da, "%.6g")), flush=True)
                        n_cell += 1
                        elapsed = time.time() - t0
                        print("[%s] cell %d/%d done, %.1fs elapsed, %.2fs/cell"
                              % (stage, n_cell + len(done), n_total, elapsed,
                                 elapsed / max(n_cell, 1)), flush=True)
        elif stage == "noise":
            cells = [(ga, th, nz) for ga in NOISE_GAM_ABS
                     for th in NOISE_THETA for nz in NOISE_REL]
            n_total = len(cells) * NOISE_SEEDS_PER_CELL
            for ci, (gam_abs, theta_deg, noise_rel) in enumerate(cells):
                for i in range(NOISE_SEEDS_PER_CELL):
                    seed = int(base_seed) + 7919 * ci + i
                    key = (float(NOISE_BETA), float(NOISE_ALPHA),
                           float(gam_abs), float(theta_deg), float(noise_rel),
                           int(seed))
                    if key in done:
                        continue
                    rng = np.random.default_rng(seed)
                    v, _g = build_field(NOISE_BETA, NOISE_ALPHA, gam_abs,
                                        theta_deg, noise_rel, rng)
                    rows = evaluate(v, NOISE_BETA, NOISE_ALPHA)
                    for est, ppm, da, extra in rows:
                        _write_row(writer, fh, NOISE_BETA, NOISE_ALPHA,
                                   gam_abs, theta_deg, noise_rel, seed, est,
                                   ppm, da, extra)
                        print("[noise] gam=%.4g th=%d noise=%.4g seed=%d "
                              "%-10s ppm=%.6g" % (gam_abs, theta_deg, noise_rel,
                                                  seed, est, ppm), flush=True)
                    n_cell += 1
                    elapsed = time.time() - t0
                    print("[noise] row %d/%d done, %.1fs elapsed, %.2fs/row"
                          % (n_cell + len(done), n_total, elapsed,
                             elapsed / max(n_cell, 1)), flush=True)
        else:
            # ---- lowgam: the |Gamma| range the real data occupies ----------
            cells = [(b, a, ga, th) for b in LOWGAM_BETAS for a in LOWGAM_ALPHAS
                     for ga in LOWGAM_GAM_ABS for th in LOWGAM_THETA]
            n_total = len(cells)
            for ci, (beta_true, alpha_true, gam_abs, theta_deg) in enumerate(cells):
                seed = int(base_seed) + 7919 * ci      # 1 seed per cell, i = 0
                key = (float(beta_true), float(alpha_true), float(gam_abs),
                       float(theta_deg), 0.0, int(seed))
                if key in done:
                    continue
                v, _g = build_field(beta_true, alpha_true, gam_abs, theta_deg, 0.0)
                rows = evaluate(v, beta_true, alpha_true, LOWGAM_ESTIMATORS)
                for est, ppm, da, extra in rows:
                    _write_row(writer, fh, beta_true, alpha_true, gam_abs,
                               theta_deg, 0.0, seed, est, ppm, da, extra)
                n_cell += 1
                print("[lowgam] cell %d/%d beta=%.6g alpha=%.4g gam=%.4g th=%d "
                      "%d rows, %.1fs elapsed"
                      % (ci + 1, n_total, beta_true, alpha_true, gam_abs,
                         theta_deg, len(rows), time.time() - t0), flush=True)
    finally:
        fh.close()

    print("[%s] finished %d new cells in %.1fs -> %s"
          % (stage, n_cell, time.time() - t0, path), flush=True)

    if stage == "bias":
        print_bias_tables(path)
    if stage == "noise":
        print_noise_summary(path)
    if stage == "lowgam":
        print_lowgam_tables(path)


def print_bias_tables(path):
    """Rows = |gamma|, columns = theta_deg, cells = beta error in ppm."""
    rows = _read_csv(path)
    for est in ("N2_full", "FAR150"):
        cell = {}
        for row in rows:
            if row.get("estimator") != est:
                continue
            try:
                cell[(float(row["gam_abs"]), float(row["gam_theta_deg"]))] = \
                    float(row["beta_ppm_err"])
            except (KeyError, TypeError, ValueError):
                pass
        print("", flush=True)
        print("### %s beta error (ppm)" % est, flush=True)
        print("| gam_abs | theta=0 | theta=90 | theta=180 | theta=270 |", flush=True)
        print("|---|---|---|---|---|", flush=True)
        for gam_abs in GAM_ABS_GRID:
            cells = []
            for theta_deg in THETA_GRID:
                val = cell.get((gam_abs, float(theta_deg)))
                cells.append("nan" if val is None else "%.4g" % val)
            print("| %g | %s |" % (gam_abs, " | ".join(cells)), flush=True)


def print_noise_summary(path):
    """Per-cell mean/std of the beta error across the 8 seeds."""
    rows = _read_csv(path)
    acc = {}
    for row in rows:
        try:
            key = (row["estimator"], float(row["gam_abs"]),
                   float(row["gam_theta_deg"]), float(row["noise_rel"]))
            val = float(row["beta_ppm_err"])
        except (KeyError, TypeError, ValueError):
            continue
        acc.setdefault(key, []).append(val)

    summary = os.path.join(OUT_DIR, "estimator_benchmark_noise_summary.csv")
    with open(summary, "w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(("gam_abs", "gam_theta_deg", "noise_rel", "estimator",
                         "beta_ppm_mean", "beta_ppm_std", "n"))
        for est in ESTIMATORS:
            for gam_abs in NOISE_GAM_ABS:
                for theta_deg in NOISE_THETA:
                    for noise_rel in NOISE_REL:
                        vals = [x for x in acc.get((est, gam_abs,
                                                    float(theta_deg), noise_rel), [])
                                if np.isfinite(x)]
                        if not vals:
                            continue
                        std = float(np.std(vals, ddof=1)) if len(vals) > 1 else float("nan")
                        writer.writerow((gam_abs, theta_deg, "%.10g" % noise_rel,
                                         est, "%.10e" % float(np.mean(vals)),
                                         "%.10e" % std, len(vals)))
    print("", flush=True)
    print("noise summary -> %s" % summary, flush=True)

    for est in ("N2_full", "FAR150"):
        for theta_deg in NOISE_THETA:
            print("", flush=True)
            print("### %s beta error ppm, mean+-std over %d seeds, theta=%d deg"
                  % (est, NOISE_SEEDS_PER_CELL, theta_deg), flush=True)
            print("| gam_abs | " + " | ".join("noise=%.0e" % n for n in NOISE_REL) + " |",
                  flush=True)
            print("|---|" + "---|" * len(NOISE_REL), flush=True)
            for gam_abs in NOISE_GAM_ABS:
                cells = []
                for noise_rel in NOISE_REL:
                    vals = [x for x in acc.get((est, gam_abs, float(theta_deg),
                                                noise_rel), []) if np.isfinite(x)]
                    if not vals:
                        cells.append("nan")
                    elif len(vals) == 1:
                        cells.append("%.4g" % vals[0])
                    else:
                        cells.append("%.4g+-%.2g" % (float(np.mean(vals)),
                                                     float(np.std(vals, ddof=1))))
                print("| %g | %s |" % (gam_abs, " | ".join(cells)), flush=True)


# --------------------------------------------------------------------------

def print_lowgam_tables(path):
    """The pivot that answers the question: rows = |gamma| x theta, cols = estimator.

    Printed twice (``abs_alpha_err`` in 1/m, ``beta_ppm_err`` in ppm) for the
    slice the real data sits in: beta_true = 129.15 rad/m, alpha_true = 0.746.
    Then one summary line per estimator over the whole stage.
    """
    rows = _read_csv(path)
    cell = {}
    for row in rows:
        try:
            key = (row["estimator"], float(row["beta_true"]),
                   float(row["alpha_true"]), float(row["gam_abs"]),
                   float(row["gam_theta_deg"]))
            cell[key] = (float(row["abs_alpha_err"]), float(row["beta_ppm_err"]))
        except (KeyError, TypeError, ValueError):
            continue

    rule = "=" * (30 + 14 * len(LOWGAM_ESTIMATORS))
    for idx, title, unit in ((0, "abs_alpha_err", "1/m"),
                             (1, "beta_ppm_err", "ppm")):
        print("", flush=True)
        print(rule, flush=True)
        print("### lowgam %s (%s)  rows = |gamma| x theta,  beta_true=%g, "
              "alpha_true=%g" % (title, unit, LOWGAM_PIVOT_BETA,
                                 LOWGAM_PIVOT_ALPHA), flush=True)
        print(rule, flush=True)
        print("| gam_abs | theta | " + " | ".join(LOWGAM_ESTIMATORS) + " |",
              flush=True)
        print("|---|---|" + "---|" * len(LOWGAM_ESTIMATORS), flush=True)
        for gam_abs in LOWGAM_GAM_ABS:
            for theta_deg in LOWGAM_THETA:
                cells = []
                for est in LOWGAM_ESTIMATORS:
                    hit = cell.get((est, float(LOWGAM_PIVOT_BETA),
                                    float(LOWGAM_PIVOT_ALPHA), float(gam_abs),
                                    float(theta_deg)))
                    val = None if hit is None else hit[idx]
                    ok = val is not None and np.isfinite(val)
                    cells.append("%.4g" % val if ok else "nan")
                print("| %g | %d | %s |"
                      % (gam_abs, theta_deg, " | ".join(cells)), flush=True)

    print("", flush=True)
    print("### lowgam max over the WHOLE stage "
          "(every beta_true, alpha_true, |gamma|, theta)", flush=True)
    print("| estimator | max|abs_alpha_err| (1/m) | max|beta_ppm_err| (ppm) | n |",
          flush=True)
    print("|---|---|---|---|", flush=True)
    for est in LOWGAM_ESTIMATORS:
        das, ppms = [], []
        for row in rows:
            if row.get("estimator") != est:
                continue
            try:
                das.append(abs(float(row["abs_alpha_err"])))
                ppms.append(abs(float(row["beta_ppm_err"])))
            except (KeyError, TypeError, ValueError):
                continue
        das = [x for x in das if np.isfinite(x)]
        ppms = [x for x in ppms if np.isfinite(x)]
        print("| %s | %s | %s | %d |"
              % (est, "-" if not das else "%.4g" % max(das),
                 "-" if not ppms else "%.4g" % max(ppms), len(ppms)), flush=True)


# --------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Bias benchmark of beta estimators against a known beta.")
    ap.add_argument("--selftest", action="store_true",
                    help="assert the n_wave=2 fit recovers beta and |gamma|; exit")
    ap.add_argument("--stage", choices=("bias", "beta2", "noise", "lowgam"),
                    help="which sweep to run")
    ap.add_argument("--seed", type=int, default=20261209,
                    help="base RNG seed (default 20261209)")
    ap.add_argument("--resume", action="store_true",
                    help="skip grid cells already present in the stage CSV")
    args = ap.parse_args(argv)

    print("FAR ROUTE: %s" % FAR_ROUTE, flush=True)
    print("WINDOW ROUTE: %s" % WINDOW_ROUTE, flush=True)
    if args.selftest:
        return selftest()
    if not args.stage:
        ap.error("either --selftest or --stage is required")
    run_stage(args.stage, args.resume, args.seed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
