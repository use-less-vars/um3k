#!/usr/bin/env python3
"""far_window.py - far-window dispersion estimate from C9 pulse-capture .npz files.

Reads N pulse-capture npz files DIRECTLY with numpy (never the repo capture
loader, never run_pulse.py --analyse: those refuse 36 of the 37 keys) and, for
each, fits the ONE stored 406-point complex station phasor

    study_v_stations : complex128, shape (406,)

to   v(x) = A * exp(-alpha*x) * exp(-i*beta*x)   over a FAR WINDOW, then reports
beta_far, alpha_far, Q, eps_eff beside the npz's own GLOBAL scalars study_beta
and study_eps_eff, with the relative difference between them.

WHY THIS EXISTS: the npz scalar study_beta is a fit over ALL 406 stations, so it
is biased by the near-source region.  The far window measures the asymptotic
guided wave only.  The comparison is the point, not a decoration.

STATION GEOMETRY - read from the source, not guessed.  emfit/studies.py:3384-3386
builds the station cells as

    wanted = np.linspace(float(x_first), float(x_last), n_stations)   # metres
    js     = np.floor(wanted / cell + 0.5).astype(int)
    js     = np.clip(js, ix_port + 1, nx - 2)

tools/host/pulse-reflection/run_pulse.py:1050 holds RESOLVED_BOX_FROZEN with
x_first=18, x_last=423, n_stations=406, and VARIANT_BOXES derives all five
variants from it (run_pulse.py:1067-1068: "The station cells (x_first 18 ..
x_last 423, n_stations 406) are HELD in all five").  So for cell = CELL:

    wanted = cell * (18 + i),  i = 0..405        (405 equal steps of one cell)
    js     = round(18 + i) = 18 + i              -> contiguous cells 18..423

and the clip to [ix_port+1, nx-2] does not bind in any of the five boxes:
frozen/nc30 [8,438], pml12 [14,444], xpad40 [8,478].  Hence

    x_cell(i) = x_first + i = 18 + i,   x(i) = x_cell(i) * cell

This file re-derives that axis from (nx, n_pml, ix_port) taken from the npz's
own `variant_box` record when that key is present and from the npz header
otherwise (the header alone is NOT enough - see the CAVEAT below), and CHECKS it
against the npz's own `cells` array (the four CAPTURED station columns, e.g.
18/60/120/200) - they must all be members of the reconstructed axis.  A
mismatch is a hard failure, not a warning.

CAVEAT, printed rather than hidden: the npz does not store `cell`.  It is taken
from `variant_box["cell"]` when that key is present and from the documented
literal CELL_M otherwise; the two are cross-checked where both are available.

The SAME rule is applied to n_pml (and to nx/ny/nz): run_pulse.py's
capture_payload() writes the header's n_pml and n_strip from its module
CONSTANTS N_PML/N_STRIP, NOT from cfg["resolved"], so a non-frozen box's header
n_pml is a MISLABEL - pml12's header says n_pml=6 while the solve used 12 (its
nx/ny/nz are written from the resolved box and are already correct).  Because
the far-window cutoff is nx - n_pml, the box's own n_pml is used where the npz
carries it, and any disagreement with the header is printed as a WARNING naming
both values: that disagreement IS the signature of the mislabel.

ASCII only.  numpy only.  Prints measurements and residuals; states no
conclusion beyond the printed numbers.
"""

import argparse
import json
import os
import sys

import numpy as np

C_LIGHT = 299792458.0
CELL_M = 2.6666666666666667e-04      # m; the npz does not store cell (see above)
X_FIRST = 18                         # station x_first, cells (run_pulse.py:1050)
N_EXPECT = 406                       # stations per file
FAR_N = 150                          # stations in the far window
ABS_GUARD = 11                       # cells kept clear of the inner absorber face

#: Honesty thresholds: outside these a row is reported INVALID, not as a number.
MIN_POINTS = 20
MAX_RMS_LOG = 0.25                   # ~25% amplitude scatter about the exp decay
MAX_RMS_PHASE_DEG = 5.0


def hr(title):
    print("")
    print("=" * 108)
    print(title)
    print("=" * 108)


def lsq_line(x, y):
    """Least squares y = a + b*x.  Returns a, b, se_b, residuals."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    n = int(x.size)
    xm = float(np.mean(x))
    ym = float(np.mean(y))
    sxx = float(np.sum((x - xm) ** 2))
    sxy = float(np.sum((x - xm) * (y - ym)))
    b = sxy / sxx
    a = ym - b * xm
    res = y - (a + b * x)
    ss = float(np.sum(res ** 2))
    s2 = ss / float(n - 2) if n > 2 else float("nan")
    se_b = float(np.sqrt(s2 / sxx)) if s2 > 0.0 else 0.0
    return a, b, se_b, res


def fit_far(x, v):
    """The ONE fit path, used by both the real files and --selftest.

    v(x) = A * exp(-alpha*x) * exp(-i*beta*x)

      phase  : the OUTGOING convention (probe_spatial_profile.py header: "phase
               decreases with x, so beta = -d(phi)/dx").  Fit phi = a + b*x and
               take beta = -b.
      log|v| : fit log|v| = logA + s*x and take alpha = -s.

    Least squares over the window, exactly as probe_spatial_profile.py:lsq_line.
    Returns a dict; never raises on a bad fit, the caller judges it.
    """
    x = np.asarray(x, dtype=float)
    v = np.asarray(v, dtype=complex)
    n = int(x.size)
    if n < 3:
        return dict(n=n, ok=False, why="too few points (%d < 3)" % n)
    phi = np.unwrap(np.angle(v))
    a_f, b_f, se_b, res_f = lsq_line(x, phi)
    beta = -b_f
    res_phase_deg = res_f * (180.0 / np.pi)
    rms_phase_deg = float(np.sqrt(np.mean(res_phase_deg ** 2)))

    amp = np.abs(v)
    if np.any(amp <= 0.0):
        return dict(n=n, ok=False, why="zero amplitude in window")
    a_m, b_m, se_m, res_m = lsq_line(x, np.log(amp))
    alpha = -b_m
    rms_log = float(np.sqrt(np.mean(res_m ** 2)))

    return dict(n=n, ok=True, why="", phi0=a_f, beta=beta, se_beta=se_b,
                alpha=alpha, se_alpha=se_m, rms_log=rms_log,
                rms_phase_deg=rms_phase_deg,
                max_phase_deg=float(np.max(np.abs(res_phase_deg))),
                logA=a_m)


def derive_station_cells(nx, ixp, n_stations, cell):
    """emfit/studies.py:3384-3386, with x_first/x_last/n_stations held.

    Returns (js, note).  Also proves the clip does not bind, so the monotone
    arange is the true axis rather than an assumption.
    """
    wanted = np.linspace(float(X_FIRST) * cell, float(423) * cell, int(n_stations))
    js = np.floor(wanted / cell + 0.5).astype(int)
    clipped = np.clip(js, int(ixp) + 1, int(nx) - 2)
    n_clip = int(np.count_nonzero(clipped != js))
    js = clipped
    uniq = np.unique(js)
    contig = bool(np.all(np.diff(js) == 1))
    note = ("formula x_first=18 x_last=423 n_steps=%d -> cells %d..%d, "
            "clip[ix_port+1=%d, nx-2=%d] moved %d, contiguous %s, unique %d"
            % (n_stations, int(js[0]), int(js[-1]), int(ixp) + 1, int(nx) - 2,
               n_clip, contig, uniq.size))
    return js, note


def far_window(js, nx, n_pml, n_far, guard):
    """Last n_far stations whose x cell <= nx - n_pml - guard (inner absorber face).

    The cutoff is computed PER FILE from its own nx and n_pml, so a box whose
    far window really differs would show it.  Returns (start_idx, end_idx, cutoff).
    """
    cutoff = int(nx) - int(n_pml) - int(guard)
    keep = np.where(js <= cutoff)[0]
    if keep.size == 0:
        return None, None, cutoff
    end = int(keep[-1])
    start = max(0, end - int(n_far) + 1)
    # window must itself satisfy the cutoff
    while start <= end and js[start] > cutoff:
        start += 1
    return start, end, cutoff


def analyse(path, n_far, guard, verbose=False):
    z = np.load(path, allow_pickle=False)

    nx = int(z["nx"])
    ny = int(z["ny"])
    nz = int(z["nz"])
    n_pml = int(z["n_pml"])
    ixp = int(z["ix_port"])
    # CAUTION: the npz key `n_stations` is the number of CAPTURED station columns
    # (z["cells"] = [18 60 120 200], so 4), NOT the length of study_v_stations.
    # The full station axis is HELD at 406 for every variant (run_pulse.py:1050),
    # and study_v_stations carries exactly those 406 samples.
    n_cap = int(z["n_stations"])
    n_stations = N_EXPECT
    f0 = float(z["study_f0"])

    cell = float(CELL_M)
    cell_src = "literal CELL_M"
    vb = {}                       # the npz's own box record, when it carries one
    if "variant_box" in z.files:
        try:
            vb = json.loads(str(z["variant_box"][()]))
            if "cell" in vb:
                cell_vb = float(vb["cell"])
                cell_src = ("variant_box['cell']=%r (agrees with literal: %s)"
                            % (cell_vb, cell_vb == CELL_M))
                cell = cell_vb
        except Exception as exc:                      # pragma: no cover
            vb = {}
            cell_src = "variant_box unparseable (%s); literal used" % (exc,)

    # ---- geometry: variant_box first, npz header only as a fallback --------
    # capture_payload() writes the header's n_pml (and n_strip) from the module
    # CONSTANTS N_PML/N_STRIP, not from cfg["resolved"], so a non-frozen box's
    # header n_pml is a MISLABEL (pml12: header 6, solve 12).  The far-window
    # cutoff is nx - n_pml, so trusting the header would silently pick the
    # wrong window in any box that changes n_pml AND narrows nx.
    pml_src = "npz header (authoritative only for the frozen box)"
    nx_src = ny_src = nz_src = "npz header"
    if vb:
        if "n_pml" in vb:
            hdr_pml = n_pml
            n_pml = int(vb["n_pml"])
            pml_src = ("variant_box['n_pml']=%d (npz header said %d)"
                       % (n_pml, hdr_pml))
            if n_pml != hdr_pml:
                print("  WARNING n_pml: variant_box['n_pml']=%d but the npz "
                      "header says n_pml=%d -- the header is NOT authoritative "
                      "for a non-frozen box (capture_payload() writes the "
                      "module constant N_PML, not the box's); using %d."
                      % (n_pml, hdr_pml, n_pml))
        geo = {"nx": nx, "ny": ny, "nz": nz}
        src = {"nx": nx_src, "ny": ny_src, "nz": nz_src}
        for _k in ("nx", "ny", "nz"):
            if _k not in vb:
                continue
            _v = int(vb[_k])
            if _v != geo[_k]:
                print("  WARNING %s: variant_box['%s']=%d but the npz header "
                      "says %s=%d -- the header is NOT authoritative for a "
                      "non-frozen box; using %d."
                      % (_k, _k, _v, _k, geo[_k], _v))
            geo[_k] = _v
            src[_k] = "variant_box['%s']=%d" % (_k, _v)
        nx, ny, nz = geo["nx"], geo["ny"], geo["nz"]
        nx_src, ny_src, nz_src = src["nx"], src["ny"], src["nz"]

    V = np.asarray(z["study_v_stations"])
    cap_cells = np.asarray(z["cells"]).astype(int)
    study_beta = float(z["study_beta"])
    study_eps = float(z["study_eps_eff"])

    rec = dict(path=path, nx=nx, ny=ny, nz=nz, n_pml=n_pml, ix_port=ixp,
               n_stations=n_stations, f0=f0, cell=cell, cell_src=cell_src,
               study_beta=study_beta, study_eps=study_eps,
               n_keys=len(z.files), cap_cells=cap_cells, valid=False)

    hr("FILE  %s" % path)
    print("  n_keys %d   nx=%d ny=%d nz=%d   n_pml=%d ix_port=%d   "
          "n_stations=%d (npz: captured columns) nx-axis stations=%d"
          % (len(z.files), nx, ny, nz, n_pml, ixp, n_cap, n_stations))
    print("  study_f0            : %.17g Hz" % f0)
    print("  cell                : %.17g m   [source: %s]" % (cell, cell_src))
    print("  n_pml               : %d   [source: %s]" % (n_pml, pml_src))
    print("  nx/ny/nz            : %d/%d/%d   [source: %s, %s, %s]"
          % (nx, ny, nz, nx_src, ny_src, nz_src))
    print("  study_v_stations    : shape %s dtype %s  size %d"
          % (str(V.shape), str(V.dtype), V.size))

    # ---- guard rails: shape / dtype / count ------------------------------
    if not np.iscomplexobj(V) or V.size != N_EXPECT or n_cap != cap_cells.size:
        print("  INVALID: study_v_stations is not %d complex samples "
              "(%s %s, npz n_stations=%d, len(cells)=%d) - nothing fitted."
              % (N_EXPECT, str(V.shape), str(V.dtype), n_cap, cap_cells.size))
        return rec

    js, note = derive_station_cells(nx, ixp, n_stations, cell)
    print("  station axis        : %s" % note)
    print("  station cells       : first %d last %d  (x %.6f .. %.6f mm)"
          % (int(js[0]), int(js[-1]), js[0] * cell * 1e3, js[-1] * cell * 1e3))

    # ---- cross-check the axis against the npz's OWN captured station cells
    missing = [int(c) for c in cap_cells if int(c) not in set(js.tolist())]
    print("  axis cross-check    : npz `cells` (4 captured station columns) = %s"
          % (cap_cells.tolist(),))
    print("                        all members of the reconstructed axis: %s%s"
          % (not missing, "" if not missing else "  MISSING=%s" % missing))
    if missing:
        print("  INVALID: the reconstructed station axis does not contain the "
              "npz's own captured station cells %s - the geometry formula is "
              "wrong for this file, so nothing is fitted." % (missing,))
        return rec

    # ---- far window ------------------------------------------------------
    start, end, cutoff = far_window(js, nx, n_pml, n_far, guard)
    if start is None or end is None:
        print("  INVALID: no station satisfies x cell <= nx - n_pml - %d = %d"
              % (guard, cutoff))
        return rec
    npts = end - start + 1
    print("  far window          : cutoff x cell <= nx - n_pml - %d = %d"
          % (guard, cutoff))
    print("                        station idx %d..%d  (%d stations)  x cell %d..%d"
          % (start, end, npts, int(js[start]), int(js[end])))
    print("                        x = %.6f .. %.6f mm"
          % (js[start] * cell * 1e3, js[end] * cell * 1e3))
    print("                        last station is %d cells from the inner "
          "absorber face (nx-n_pml=%d)"
          % (int(nx - n_pml - js[end]), int(nx - n_pml)))

    x = js[start:end + 1].astype(float) * cell
    v = V[start:end + 1]
    fit = fit_far(x, v)

    if not fit["ok"]:
        print("  INVALID: %s" % fit["why"])
        return rec
    if fit["n"] < MIN_POINTS:
        print("  INVALID: only %d points in the window (< %d)" % (fit["n"], MIN_POINTS))
        return rec

    omega = 2.0 * np.pi * f0
    beta = fit["beta"]
    alpha = fit["alpha"]
    q = beta / (2.0 * alpha) if alpha != 0.0 else float("inf")
    eps = (beta * C_LIGHT / omega) ** 2
    # study-side reference eps_eff, from the npz's own beta: validates cell+formula
    eps_from_study = (study_beta * C_LIGHT / omega) ** 2
    rel = (beta - study_beta) / study_beta * 100.0

    bad = []
    if fit["rms_log"] > MAX_RMS_LOG:
        bad.append("rms log-mag %.4f > %.2f" % (fit["rms_log"], MAX_RMS_LOG))
    if fit["rms_phase_deg"] > MAX_RMS_PHASE_DEG:
        bad.append("rms phase %.3f deg > %.1f" % (fit["rms_phase_deg"],
                                                 MAX_RMS_PHASE_DEG))

    print("  fit residual        : rms(log|v| res) %.6e   rms(phase res) %.6f deg"
          "   max|phase res| %.6f deg"
          % (fit["rms_log"], fit["rms_phase_deg"], fit["max_phase_deg"]))
    print("  beta_far            : %.12f rad/m   (se %.3e)"
          % (beta, fit["se_beta"]))
    print("  alpha_far           : %.12f 1/m       (se %.3e)"
          % (alpha, fit["se_alpha"]))
    print("  Q = beta/(2*alpha)  : %.9f" % q)
    print("  eps_eff (far)       : %.12f" % eps)
    print("  npz study_beta      : %.12f rad/m" % study_beta)
    print("  npz study_eps_eff   : %.12f" % study_eps)
    print("  eps_eff from study_beta (formula check): %.12f  (npz: %.12f, diff %.3e)"
          % (eps_from_study, study_eps, abs(eps_from_study - study_eps)))
    print("  (beta_far - study_beta)/study_beta : %+.6f %%" % rel)

    if bad:
        print("  INVALID: %s" % "; ".join(bad))
    else:
        print("  VALID")
        rec["valid"] = True
    rec.update(beta_far=beta, alpha_far=alpha, Q=q, eps_far=eps,
               rel_pct=rel, rms_log=fit["rms_log"],
               rms_phase_deg=fit["rms_phase_deg"],
               w_start=start, w_end=end, w_cell0=int(js[start]),
               w_cell1=int(js[end]), cutoff=cutoff,
               axis0=int(js[0]), axis1=int(js[-1]), invalid_why="; ".join(bad))
    return rec


def selftest():
    """Synthesise the model on the real 406-cell grid and prove the fit recovers it.

    This is the sign/off-by-one check: if beta came out negated, or the alpha
    sign were flipped, or the axis were shifted by a cell, this fails loudly.
    """
    hr("SELFTEST - synthetic v(x) = A*exp(-alpha*x)*exp(-i*beta*x) on 406 cells")
    cell = CELL_M
    js = np.arange(X_FIRST, X_FIRST + N_EXPECT, dtype=int)
    x = js.astype(float) * cell
    ok_all = True
    for (beta_t, alpha_t, A_t) in ((129.80678390351662, 12.5, 1.0e5),
                                   (129.6371366772572, 3.0, 7.5e4),
                                   (60.0, 0.0, 2.0)):
        v = A_t * np.exp(-alpha_t * x) * np.exp(-1j * beta_t * x)
        fit = fit_far(x, v)
        assert fit["ok"], fit["why"]
        rb = abs(fit["beta"] - beta_t) / abs(beta_t)
        # alpha_t = 0 has no relative scale; compare against beta instead
        ra = (abs(fit["alpha"] - alpha_t) / abs(alpha_t)) if alpha_t != 0.0 \
            else abs(fit["alpha"]) / abs(beta_t)
        good = (rb <= 1e-9) and (ra <= 1e-9)
        ok_all = ok_all and good
        print("  beta  want %-22.15g got %-22.15g rel %.3e" % (beta_t, fit["beta"], rb))
        print("  alpha want %-22.15g got %-22.15g rel %.3e" % (alpha_t, fit["alpha"], ra))
        print("  rms(log|v|) %.3e   rms(phase) %.3e deg   -> %s"
              % (fit["rms_log"], fit["rms_phase_deg"], "PASS" if good else "FAIL"))
        print("")
    print("SELFTEST %s (recovery to 1e-9 relative on both beta and alpha)"
          % ("PASS" if ok_all else "FAIL"))
    return 0 if ok_all else 1


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Far-window dispersion estimate from C9 pulse-capture npz.")
    ap.add_argument("npz", nargs="*", help="pulse-capture .npz files")
    ap.add_argument("--far", type=int, default=FAR_N,
                    help="stations in the far window (default %d)" % FAR_N)
    ap.add_argument("--guard", type=int, default=ABS_GUARD,
                    help="cells kept clear of the inner absorber face "
                         "(default %d)" % ABS_GUARD)
    ap.add_argument("--selftest", action="store_true",
                    help="synthesise the model and prove the fit recovers it")
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest()

    if not args.npz:
        ap.error("no npz files given (or use --selftest)")

    missing = [p for p in args.npz if not os.path.exists(p)]
    if missing:
        for p in missing:
            print("MISSING FILE: %s" % p)
        return 2

    rows = [analyse(p, args.far, args.guard) for p in args.npz]

    hr("SUMMARY - far window vs the npz's own GLOBAL study scalars")
    print("  %-16s %-14s %-8s %-16s %-16s %-9s %-13s %s"
          % ("label", "window idx", "n", "beta_far", "alpha_far", "Q",
             "eps_eff(far)", "beta_far vs study_beta"))
    print("  " + "-" * 116)
    for r in rows:
        label = os.path.basename(os.path.dirname(r["path"])) or r["path"]
        if r["valid"]:
            print("  %-16s %-14s %-8d %-16.9f %-16.9f %-9.4f %-13.9f %+.6f%%"
                  % (label, "%d..%d" % (r["w_start"], r["w_end"]),
                     r["w_end"] - r["w_start"] + 1, r["beta_far"],
                     r["alpha_far"], r["Q"], r["eps_far"], r["rel_pct"]))
        else:
            print("  %-16s %-14s %-8s %-16s %-16s %-9s %-13s %s"
                  % (label, "-", "-", "INVALID", "-", "-", "-",
                     r.get("invalid_why", "not fitted")))
    print("")
    print("  %-16s %-22s %-22s %-22s %-22s"
          % ("label", "study_beta (global)", "beta_far", "study_eps_eff", "eps_eff(far)"))
    print("  " + "-" * 116)
    for r in rows:
        label = os.path.basename(os.path.dirname(r["path"])) or r["path"]
        print("  %-16s %-22.12f %-22s %-22.12f %-22s"
              % (label, r["study_beta"],
                 ("%.12f" % r["beta_far"]) if r["valid"] else "INVALID",
                 r["study_eps"], ("%.12f" % r["eps_far"]) if r["valid"] else "INVALID"))
    print("")
    nvalid = sum(1 for r in rows if r["valid"])
    print("VERDICT: %d of %d files produced a VALID far-window fit; "
          "far window = last %d stations with x cell <= nx - n_pml - %d."
          % (nvalid, len(rows), args.far, args.guard))
    return 0 if nvalid == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
