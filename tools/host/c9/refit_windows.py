#!/usr/bin/env python3
"""Nested-window refits of the Campaign A captures: does alpha drift with the window?

For each capture and each far-anchored, nested station window (n = 100/150/200/250/300
and the full 406) this driver runs four estimators on the SAME slice:

    far    far_window.fit_far(x, v)                  one forward wave, the baseline
    line1  emfit.ports.fit_line(x, v, n_wave=1)
    line2  emfit.ports.fit_line(x, v, n_wave=2)      free alpha, joint with beta
    beta2  emfit.ports.fit_beta(x, v, n_wave=2)      LOSSLESS design, for contrast

Every window ends at the last station (index 405, x cell 423 = far_window's cutoff),
so the n=150 case is the existing far-window fit and is asserted against the numbers
already stored (RESULTS_WIDTH_SWEEP.md / estimator_benchmark_report.py CAMPAIGN).

Loader conventions, the station axis and the far window are all taken from
tools/host/c9/far_window.py - nothing about the geometry is re-derived here.

Usage::

    python3 tools/host/c9/refit_windows.py --selftest
    python3 tools/host/c9/refit_windows.py                  # the six Campaign A files
    python3 tools/host/c9/refit_windows.py a.npz b.npz --out /tmp/x.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT_DIR = os.path.join(HERE, "out")

for _p in (HERE, REPO):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import far_window as FW                       # noqa: E402  (path set up above)
from emfit import ports as PORTS              # noqa: E402

CELL_M = 2.6666666666666667e-04
N_STATIONS = 406                              # held at 406 for every variant
X_LAST = 423                                  # cell of the last station
N_FAR = 150
GUARD = 11
WINDOWS = (100, 150, 200, 250, 300, 406)
ESTIMATORS = ("far", "line1", "line2", "beta2")

COLUMNS = ("file", "box", "n_clean", "n_pml", "n_win", "span_m", "estimator",
           "alpha", "alpha_sigma", "beta", "beta_sigma", "rho", "gamma_abs",
           "residual", "n_stations", "status")

DEFAULT_INPUTS = (
    os.path.join(HERE, "out", "pulse_pml_capture.npz"),
    os.path.join(HERE, "out", "variants", "xpad40", "full", "pulse_pml_capture.npz"),
    os.path.join(HERE, "out", "variants", "pml12", "full", "pulse_pml_capture.npz"),
    os.path.join(HERE, "out", "variants", "nc30", "full", "pulse_pml_capture.npz"),
    os.path.join(HERE, "out", "variants", "nc45", "full", "pulse_pml_capture.npz"),
    os.path.join(HERE, "out", "variants", "nc60", "full", "pulse_pml_capture.npz"),
)

# The far-window numbers already stored on disk (RESULTS_WIDTH_SWEEP.md, and the
# CAMPAIGN table in estimator_benchmark_report.py).  Only used as a cross-check.
REF = {
    "xbase": (129.625592238, 0.746013241),
    "xpad40": (129.619952902, 0.756948741),
    "pml12": (129.419217912, 0.677666397),
    "nc30": (128.935256120, 0.074216421),
    "nc45": (128.915713316, -0.002069299),
    "nc60": (128.971639572, 0.029098766),
}


# --------------------------------------------------------------------------
# formatting helpers
# --------------------------------------------------------------------------

def _s(value, spec="%.12g"):
    """CSV field: empty for None/absent, ``nan`` for a non-finite float."""
    if value is None:
        return ""
    try:
        fv = float(value)
    except (TypeError, ValueError):
        return ""
    if not np.isfinite(fv):
        return "nan"
    return spec % fv


# --------------------------------------------------------------------------
# loader (mirrors far_window.analyse)
# --------------------------------------------------------------------------

def load_capture(path, verbose=True):
    """Return (record, None) for a usable capture, else (None, reason)."""
    z = np.load(path, allow_pickle=False)
    keys = set(z.files)
    for need in ("study_v_stations", "study_f0", "study_beta", "study_eps_eff",
                 "nx", "ix_port"):
        if need not in keys:
            return None, "npz has no key %r" % need

    V = np.asarray(z["study_v_stations"])
    if not np.iscomplexobj(V) or V.size != N_STATIONS:
        return None, ("study_v_stations is %s %s, not %d complex samples"
                      % (str(V.shape), str(V.dtype), N_STATIONS))

    nx = int(z["nx"])
    ixp = int(z["ix_port"])
    n_pml_hdr = int(z["n_pml"]) if "n_pml" in keys else 6
    f0 = float(z["study_f0"])
    study_beta = float(z["study_beta"])
    study_eps = float(z["study_eps_eff"])

    vb = {}
    if "variant_box" in keys:
        try:
            vb = json.loads(str(z["variant_box"][()]))
        except Exception as exc:                      # noqa: BLE001
            print("  WARNING variant_box unparseable (%s); header geometry used"
                  % (exc,))
            vb = {}

    cell = CELL_M
    cell_src = "literal CELL_M"
    if "cell" in vb:
        cell = float(vb["cell"])
        cell_src = "variant_box['cell']=%r (agrees with literal: %s)" % (
            cell, cell == CELL_M)

    # variant_box is authoritative for geometry: the npz header's n_pml is the
    # module constant N_PML, not the box's (pml12: header 6, solve 12).
    n_pml = n_pml_hdr
    pml_src = "npz header"
    if "n_pml" in vb:
        n_pml = int(vb["n_pml"])
        pml_src = "variant_box['n_pml']=%d" % n_pml
        if n_pml != n_pml_hdr:
            print("  WARNING n_pml: variant_box['n_pml']=%d but the npz header "
                  "says n_pml=%d -- the header is NOT authoritative for a "
                  "non-frozen box; using %d." % (n_pml, n_pml_hdr, n_pml))
    if "nx" in vb and int(vb["nx"]) != nx:
        print("  WARNING nx: variant_box['nx']=%d but the npz header says nx=%d "
              "-- using %d." % (int(vb["nx"]), nx, int(vb["nx"])))
        nx = int(vb["nx"])

    n_clean = vb.get("n_clean")
    if n_clean is None and "n_clean" in keys:
        n_clean = int(z["n_clean"])
    if n_clean is None:
        print("  NOTE n_clean: absent (no variant_box, no npz key) -- left blank")

    js, note = FW.derive_station_cells(nx, ixp, N_STATIONS, cell)
    if not (np.all(np.diff(js) == 1) and np.unique(js).size == N_STATIONS):
        return None, "derived station axis is not 406 contiguous unique cells: %s" % note

    parent = os.path.basename(os.path.dirname(os.path.abspath(path)))
    if parent == "full":                       # <variant>/full/pulse_pml_capture.npz
        parent = os.path.basename(os.path.dirname(os.path.dirname(os.path.abspath(path))))
    box = parent if vb else "xbase"
    rec = dict(path=path, box=box, nx=nx, ix_port=ixp, n_pml=n_pml, n_clean=n_clean,
               cell=cell, js=js, x=js * cell, V=np.asarray(V, dtype=complex),
               f0=f0, study_beta=study_beta, study_eps=study_eps, note=note,
               cell_src=cell_src, pml_src=pml_src, vb=bool(vb))

    if verbose:
        print("FILE  %s" % path)
        print("  box %-7s nx=%d ny=%s nz=%s ix_port=%d  n_pml=%d [%s]  "
              "n_clean=%s  cell=%.17g [%s]"
              % (box, nx, vb.get("ny", "-"), vb.get("nz", "-"), ixp, n_pml,
                 pml_src, "n/a" if n_clean is None else n_clean, cell, cell_src))
        print("  study_f0 %.17g Hz  study_beta %.17g rad/m  study_eps_eff %.17g"
              % (f0, study_beta, study_eps))
        print("  study_v_stations shape %s dtype %s  size %d"
              % (str(V.shape), str(V.dtype), V.size))
        print("  station axis        : %s" % note)
    return rec, None


# --------------------------------------------------------------------------
# estimators
# --------------------------------------------------------------------------

def run_estimator(name, x_w, v_w):
    """One estimator on one window; returns a dict of CSV-ready fields."""
    out = dict(alpha="", alpha_sigma="", beta="", beta_sigma="", rho="",
               gamma_abs="", residual="", n_stations=int(x_w.size), status="ok")
    # Centre on the window start.  The offset is absorbed in the complex
    # amplitudes, so beta/alpha must not move (checked in main()).
    x_c = np.asarray(x_w, dtype=float) - float(x_w[0])
    try:
        if name == "far":
            f = FW.fit_far(x_w, v_w)
            # raw values kept in memory only (never written: DictWriter uses COLUMNS)
            out["_raw"] = (f.get("alpha"), f.get("beta"))
            out.update(alpha=_s(f.get("alpha")), alpha_sigma=_s(f.get("se_alpha")),
                       beta=_s(f.get("beta")), beta_sigma=_s(f.get("se_beta")),
                       # fit_far's own misfit is rms log|v| (dimensionless)
                       residual=_s(f.get("rms_log")),
                       n_stations=int(f.get("n", x_w.size)))
            out["status"] = "ok" if f.get("ok", False) else "invalid:%s" % f.get("why", "")
            return out
        if name in ("line1", "line2"):
            n_wave = 1 if name == "line1" else 2
            lf = PORTS.fit_line(x_c, v_w, n_wave=n_wave)
            out.update(alpha=_s(lf.alpha), alpha_sigma=_s(lf.alpha_sigma),
                       beta=_s(lf.beta), beta_sigma=_s(lf.beta_sigma),
                       rho=_s(lf.rho), gamma_abs=_s(abs(lf.gamma)),
                       residual=_s(lf.residual), n_stations=int(lf.n_stations))
            return out
        if name == "beta2":
            bf = PORTS.fit_beta(x_c, v_w, n_wave=2)
            out.update(beta=_s(bf.beta), gamma_abs=_s(abs(bf.gamma)),
                       residual=_s(bf.residual), n_stations=int(bf.n_stations))
            return out
    except Exception as exc:                          # noqa: BLE001
        out["status"] = "error:%s: %s" % (type(exc).__name__, exc)
        return out
    raise ValueError("unknown estimator %r" % (name,))


# --------------------------------------------------------------------------
# pivot
# --------------------------------------------------------------------------

def print_pivot(rows):
    """rows = box, columns = (n_win, estimator) - alpha and beta separately."""
    keys = [(r["box"], r["n_win"], r["estimator"]) for r in rows]
    cell = {}
    for r in rows:
        cell[(r["box"], r["n_win"], r["estimator"])] = r
    boxes = []
    for r in rows:
        if r["box"] not in boxes:
            boxes.append(r["box"])
    del keys

    for metric, ests, unit in (("alpha", ("far", "line1", "line2"), "1/m"),
                               ("beta", ("far", "line1", "line2", "beta2"), "rad/m")):
        print("")
        print("=" * 118)
        print("### %s (%s) by box x window x estimator   [empty = None/absent]"
              % (metric, unit))
        print("=" * 118)
        head = ["box"]
        for n in WINDOWS:
            for est in ests:
                head.append("%d/%s" % (n, est))
        print("  " + "".join("%20s" % h for h in head))
        for box in boxes:
            line = ["%-12s" % box]
            for n in WINDOWS:
                for est in ests:
                    r = cell.get((box, n, est))
                    line.append("%20s" % ("-" if r is None else r[metric]))
            print("  " + "".join(line))


# --------------------------------------------------------------------------
# selftest
# --------------------------------------------------------------------------

def _build_field(beta, alpha, gamma, n=N_STATIONS, x0=18.0, cell=CELL_M):
    """Same conventions as tools/host/c9/estimator_benchmark.py:171 build_field."""
    X = (x0 + np.arange(n, dtype=float)) * cell
    g = complex(alpha, beta)
    a = 1.0 + 0.0j
    v = a * np.exp(-g * X) + (a * gamma) * np.exp(g * X)
    return X, np.asarray(v, dtype=complex)


def selftest():
    beta, alpha = 129.15, 0.074
    gamma = 0.02 * np.exp(1j * np.pi)                 # |gamma| 0.02, theta 180 deg
    X, v = _build_field(beta, alpha, gamma)
    print("selftest field: beta=%.17g alpha=%.17g |gamma|=%.17g theta_deg=180 "
          "n_stations=%d span=%.6g" % (beta, alpha, abs(gamma), X.size, X[-1] - X[0]),
          flush=True)

    oks = []
    lf2 = PORTS.fit_line(X - X[0], v, n_wave=2)
    d_alpha = (abs(lf2.alpha - alpha) if lf2.alpha is not None else float("inf"))
    d_beta = abs(lf2.beta - beta) / abs(beta)
    print("line2: alpha=%s beta=%.17g alpha_sigma=%s beta_sigma=%s rho=%s "
          "residual=%.6e  |dalpha|=%.6e  rel_dbeta=%.6e"
          % ("None" if lf2.alpha is None else "%.17g" % lf2.alpha, lf2.beta,
             lf2.alpha_sigma, lf2.beta_sigma, lf2.rho, lf2.residual, d_alpha, d_beta),
          flush=True)
    for name, val, lim in (("line2 abs_alpha_err", d_alpha, 1e-9),
                           ("line2 rel_beta_err", d_beta, 1e-6)):
        ok = bool(np.isfinite(val) and val <= lim)
        print("CHECK %s: %.6e vs %.1e -> %s"
              % (name, val, lim, "PASS" if ok else "FAIL"), flush=True)
        oks.append(ok)

    # The one-wave baseline is expected to be badly wrong on a two-wave field:
    # print it, do not gate on it.
    f150 = FW.fit_far(X[-150:], v[-150:])
    print("far(150) [NOT GATED]: beta=%.17g rel_err=%.6e alpha=%.17g  "
          "(known bias: one forward wave cannot absorb the reflection)"
          % (f150["beta"], (f150["beta"] - beta) / beta, f150["alpha"]), flush=True)

    ok = bool(all(oks))
    print("SELFTEST: %s" % ("PASS" if ok else "FAIL"), flush=True)
    return 0 if ok else 1


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Nested-window refits (free alpha) of the Campaign A captures.")
    ap.add_argument("npz", nargs="*", help="capture npz paths (defaults: the six)")
    ap.add_argument("--out", default=os.path.join(OUT_DIR, "refit_windows.csv"),
                    help="output CSV (default tools/host/c9/out/refit_windows.csv)")
    ap.add_argument("--selftest", action="store_true",
                    help="synthetic-field gates; exit with their verdict")
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest()

    paths = args.npz or list(DEFAULT_INPUTS)
    rows = []
    checks = []

    for path in paths:
        if not os.path.exists(path):
            print("MISSING %s -- skipped" % path, flush=True)
            continue
        try:
            rec, why = load_capture(path)
        except Exception as exc:                      # noqa: BLE001
            print("FILE  %s\n  INVALID: %s: %s" % (path, type(exc).__name__, exc),
                  flush=True)
            rec, why = None, "load error: %s: %s" % (type(exc).__name__, exc)
        if rec is None:
            print("FILE  %s\n  INVALID: %s -- nothing fitted" % (path, why), flush=True)
            rows.append(dict(file=os.path.basename(path), box="?", n_clean="",
                             n_pml="", n_win="", span_m="", estimator="all",
                             alpha="", alpha_sigma="", beta="", beta_sigma="",
                             rho="", gamma_abs="", residual="", n_stations="",
                             status="invalid:%s" % why))
            continue

        js, nx, n_pml = rec["js"], rec["nx"], rec["n_pml"]

        # The far window from far_window must be the last 150 stations.
        start, end, cutoff = FW.far_window(js, nx, n_pml, N_FAR, GUARD)
        checks.append((rec["box"], start, end, cutoff))
        if (start, end) != (N_STATIONS - N_FAR, N_STATIONS - 1):
            raise SystemExit(
                "FAIL %s: far_window gave stations %s..%s, expected %d..%d "
                "(cutoff cell %s)" % (rec["box"], start, end,
                                      N_STATIONS - N_FAR, N_STATIONS - 1, cutoff))

        for n_win in WINDOWS:
            sl = slice(N_STATIONS - n_win, N_STATIONS)      # far-anchored, ends at 405
            x_w, v_w = rec["x"][sl], rec["V"][sl]
            span = float(x_w[-1] - x_w[0])
            for est in ESTIMATORS:
                r = run_estimator(est, x_w, v_w)
                r.update(file=os.path.basename(path), path=path, box=rec["box"],
                         n_clean="" if rec["n_clean"] is None else int(rec["n_clean"]),
                         n_pml=int(n_pml), n_win=int(n_win), span_m=_s(span),
                         estimator=est)
                rows.append(r)

        # ---- cross-check: n_win=150 `far` must reproduce the stored numbers ----
        far150 = [r for r in rows if r["path"] == path
                  and r["n_win"] == 150 and r["estimator"] == "far"]
        fresh = FW.fit_far(rec["x"][start:end + 1], rec["V"][start:end + 1])
        raw_a, raw_b = far150[0].get("_raw", (None, None))
        ok_slice = (raw_b == fresh["beta"] and raw_a == fresh["alpha"])
        ref = REF.get(rec["box"])
        print("  n_win=150 far window %s: beta=%.17g alpha=%.17g  "
              "(fresh fit_far on far_window's own slice: beta=%.17g alpha=%.17g, "
              "identical=%s)" % (rec["box"], float(far150[0]["beta"]),
                                 float(far150[0]["alpha"]), fresh["beta"],
                                 fresh["alpha"], ok_slice), flush=True)
        if not ok_slice:
            raise SystemExit("FAIL %s: n_win=150 far does not reproduce a fresh "
                             "far_window.fit_far on the far window" % rec["box"])
        if ref is not None:
            db = abs(float(far150[0]["beta"]) - ref[0])
            da = abs(float(far150[0]["alpha"]) - ref[1])
            ok_ref = bool(db <= 5e-9 and da <= 5e-9)
            print("  stored far_window numbers: dbeta=%.3e dalpha=%.3e -> %s"
                  % (db, da, "PASS" if ok_ref else "FAIL"), flush=True)
            if not ok_ref:
                raise SystemExit("FAIL %s: n_win=150 far disagrees with the stored "
                                 "far_window numbers" % rec["box"])
        # Offset invariance: centring x must not move beta/alpha.
        lf_a = PORTS.fit_line(rec["x"][sl], rec["V"][sl], n_wave=2)
        lf_b = PORTS.fit_line(rec["x"][sl] - rec["x"][sl][0], rec["V"][sl], n_wave=2)
        da_off = abs(lf_a.beta - lf_b.beta)
        da_off_a = (abs(lf_a.alpha - lf_b.alpha)
                    if (lf_a.alpha is not None and lf_b.alpha is not None) else 0.0)
        print("  offset-invariance (n_win=406): |dbeta|=%.3e |dalpha|=%.3e"
              % (da_off, da_off_a), flush=True)

    out_path = args.out
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(COLUMNS), extrasaction="ignore")
        writer.writeheader()
        for r in rows:
            writer.writerow({k: r.get(k, "") for k in COLUMNS})
    print("\nwrote %d rows -> %s" % (len(rows), out_path), flush=True)
    print("far window per box (start, end, cutoff cell): %s" % (checks,), flush=True)

    print_pivot(rows)

    n_none = [r for r in rows if r["estimator"] == "line2" and r["alpha"] == ""]
    print("\nline2 returned alpha=None in %d of %d (file, window) cases"
          % (len(n_none), sum(1 for r in rows if r["estimator"] == "line2")),
          flush=True)
    for r in n_none:
        print("  %-28s n_win=%-4s alpha=None" % (r["file"], r["n_win"]), flush=True)
    bad = [r for r in rows if r["status"] not in ("ok",) and r["estimator"] != "all"]
    if bad:
        print("\nnon-ok statuses:", flush=True)
        for r in bad:
            print("  %-28s n_win=%-4s %-6s %s"
                  % (r["file"], r["n_win"], r["estimator"], r["status"]), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
