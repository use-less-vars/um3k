#!/usr/bin/env python3
"""spatial_2beta.py - pre-registered spatial 2*beta residual test (C9 captures).

WHAT THIS DECIDES
  Fit the single forward-wave model on the FAR window only

        v(x) = A exp(-alpha x) exp(-i beta x)

  form the fractional residual

        u(x) = v(x) / model(x) - 1

  and test two pre-registered questions:

    (a) is |u| concentrated at small x and decaying away from the port?
    (b) is there a spectral line at spatial frequency 2*beta in u?
        (a 2*beta ripple is the signature of a reflection)

CONVENTION, pinned by selftest S2a/S2b
  A forward wave is exp(-i beta x): outgoing, phase DECREASES with x.  A
  reflection of complex amplitude Gamma turns the wave around, so the residual
  carries Gamma exp(+2i beta x) - the line sits at k = +2*beta in the exp(+i k x)
  sense.  u is COMPLEX, so the real basis {cos, sin} is NOT sign-free: it needs
  four free real coefficients (two for Re u, two for Im u), and the two
  directions Gamma+ (at +k) and Gamma- (at -k) are then exact linear
  combinations of those four numbers.  The test statistic is amp_pos = |Gamma+|.
  Do not trust this paragraph; trust S2a/S2b, which inject one sign at a time
  and must separate them to 1e-9 relative.

MODES
  --selftest              synthetic tests only.  Never opens a capture file.
  --run PATH --sha256 HEX  analyse one capture.  Implemented now, run later:
                           a frozen specification has to be committed before
                           any real data are touched.

No files are written; everything goes to stdout.

ASCII only.  numpy only.  The fit is far_window.fit_far, imported, never
reimplemented - it is the ONE fit path in this repo.

CHANGELOG - pre-registration amendments, recorded rather than silent
  F1  The first version fitted the real {cos, sin} basis and reported ONE
      sign-blind amplitude sqrt((|P|^2+|Q|^2)/2).  For a complex u that collapses
      the +k and -k subspaces onto each other: a +2beta and a -2beta injection
      produced the identical reading, so the "no -2beta line" test was
      unreachable by construction.  Resolved: four FREE real coefficients and
      the exact mapping to Gamma+ / Gamma- (see line_amplitude); amp_pos is the
      statistic used everywhere downstream.
  F2  A bare projection leaked a near-port evanescent term into the 2beta bin at
      877 / 469 / 127 ppm (kappa = 100 / 200 / 400, a 3.0e-2 exp(-kappa x)
      term) - the same order as the 1426 ppm discrepancy under test, so a bare
      projection could not decide (b).  Resolved: joint_line fits the evanescent
      confound alongside the line; S3 measures what is left.
  F3  sigma_bg = 1.4826*MAD of amplitudes is not the null scale of the amplitude
      statistic (on pure noise the null median sat at 2.69 sigma_bg and the null
      p95 at Z = 4.69, so K_DETECT = 3.0 fired on a large fraction of noise
      draws).  Resolved: retired.  null_ensemble builds an empirical null under
      heteroscedastic per-sample noise and returns a p-value; T_RELEVANCE is the
      pinned 1426 ppm discrepancy.
"""

import argparse
import datetime
import hashlib
import json
import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import far_window as fw

# ---------------------------------------------------------------- pre-declared
# Every constant below is fixed BEFORE the real capture is read.  Changing one
# after the fact is a change to the pre-registration, not a code tweak.

N_EXPECT = 406          # stations per capture (fw.N_EXPECT, held for every box)
FAR_N = 150             # far-window length in stations (fw.FAR_N)
GUARD = 11              # cells kept clear of the inner absorber face (fw.ABS_GUARD)

#: (a) is judged on these four pre-declared x bins, in metres.  They are the
#: whole station span cut at 25/50/75 mm: bin 1 is the near-port quarter, bin 4
#: the far quarter, so Q = (mean |u| bin 1) / (mean |u| bin 4) is the
#: concentration statistic and needs no tuning.
BINS_M = ((0.0048, 0.0250),
          (0.0250, 0.0500),
          (0.0500, 0.0750),
          (0.0750, 0.1128))

BLOCK = 10                  # stations per block for the log|u| decay fit
DECAY_ABOVE_FACTOR = 3.0    # a block counts only if its mean|u| > 3x the last-bin
                            # mean|u|: blocks already at the far-window floor
                            # carry no decay information, so including them would
                            # flatten the slope towards zero.

#: (b) the JOINT fit models the near-port evanescent confound explicitly (F2):
#: u = Gamma+ exp(+i k x) + Gamma- exp(-i k x) + c_ev exp(-kappa x).  kappa is
#: nonlinear, so it is searched on a log grid and then refined; the grid spans
#: every decay length the station span can resolve (50 mm down to 0.5 mm).
KAPPA_MIN = 20.0
KAPPA_MAX = 2000.0
KAPPA_GRID = 60             # log-spaced kappa starting points on [MIN, MAX]

#: Fixed seed for null_ensemble (F3).  Same seed => bitwise-identical p, and S6
#: asserts exactly that, so this constant is a reproducibility anchor.
NULL_SEED = 20261

#: Outcomes.  T_RELEVANCE = 1426 ppm: the whole-record-versus-far-window beta
#: discrepancy is 1426 ppm, so a 2beta ripple of that size or more is large
#: enough to matter against the discrepancy this analysis exists to explain.
T_RELEVANCE = 1426e-6

#: Section 12 reconciliation: the LEDGER's whole-record beta, quoted here only so
#: the run can reprint the discrepancy arithmetic next to the bar it set.  It is
#: NOT used to decide anything, and T_RELEVANCE above is NOT edited to match it -
#: 1426 ppm stays the frozen bar, which can only make the test stricter.
BETA_WHOLE_LEDGER = 129.80678390351662

#: Section 15 reproduction gates - the frozen reference values the receipt's
#: selftest.gates block is measured against.  None of these is fitted here.
GATE_FAR_SPAN_M = 0.03973333333333333       # 149 * 2.6666666666666667e-04 m
GATE_BETA_FAR = 129.625592238               # c6 section 3.6, to printed digits
GATE_ALPHA_FAR = 0.746013241                # c6 section 3.6, to printed digits
GATE_DIGITS = 9                             # decimals quoted in c6 section 3.6
GATE_SHA256_PRIMARY = ("0181496b2dff443c33cd881d5d6e7101d67720659cfdb4bfa07"
                       "8094818121880")       # section 5 table row for the primary
GATE_MANIFEST_X_FIRST = 18                  # section 6: manifest axis 18+arange(406)

P_CUT = 0.01                # empirical p-value cut (null_ensemble) for DETECTED
Q_HOLD = 10.0               # (a) holds if Q >= this
Q_FAIL = 3.0                # (a) fails if Q < this

SIGMA_AMP_NOISE = 2.4e-4    # S6 only: far-window rms log-amplitude residual
A_NEAR_NOISE = 3.0e-2       # S6 only: near-port noise amplitude scale
KAPPA_NOISE = 200.0         # S6 only: near-port noise decay, 1/m

#: Four-way names for (b), decided in this order - see decide_b().
B_FAILS = "B_FAILS_REFLECTION_REOPENED"
B_DETECTED = "B_DETECTED_BUT_INSUFFICIENT"
B_HOLDS = "B_HOLDS_AT_RECORD_SENSITIVITY"
B_INCONCLUSIVE = "B_INCONCLUSIVE"

LAST_SELFTEST_WARNINGS = ()


def _hr(title):
    print("")
    print("=" * 100)
    print(title)
    print("=" * 100)


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ------------------------------------------------------------------- capture
def load_capture(path, expect_sha256):
    """Load one capture and return the scalar geometry + the 406-station phasor.

    The sha256 of the FILE BYTES is checked FIRST, against the caller-supplied
    expected hash, and a mismatch is a SystemExit: fail closed, no fallback, no
    "close enough".  The hash is the integrity anchor of the retention record
    (tools/host/c9/out/MANIFEST.json), so a capture that does not hash to the
    declared value is a different capture and must not be analysed.
    """
    if not expect_sha256:
        raise SystemExit("load_capture: expect_sha256 is REQUIRED - the capture "
                         "hash is the integrity anchor, so a missing hash is a "
                         "hard failure (fail closed, no fallback).")
    want = str(expect_sha256).strip().lower()
    got = _sha256_file(path)
    if got != want:
        raise SystemExit("load_capture: sha256 MISMATCH for %s\n"
                         "  expected %s\n"
                         "  got      %s\n"
                         "refusing to analyse: this is not the capture the "
                         "pre-registered analysis declared." % (path, want, got))

    z = np.load(path, allow_pickle=False)
    v = np.asarray(z["study_v_stations"])
    if v.shape != (N_EXPECT,):
        raise SystemExit("load_capture: study_v_stations has shape %s, expected "
                         "(%d,) - refusing to analyse." % (str(v.shape), N_EXPECT))
    if v.dtype != np.complex128:
        v = v.astype(np.complex128)

    cell = float(fw.CELL_M)
    x_first = int(fw.X_FIRST)
    cell_src = "documented literal fw.CELL_M"
    xf_src = "documented literal fw.X_FIRST=18"

    vb = {}
    if "variant_box" in z.files:
        try:
            vb = json.loads(str(z["variant_box"][()]))
        except Exception as exc:                       # pragma: no cover
            vb = {}
            print("  WARNING variant_box present but unparseable (%s); the "
                  "documented literals are used for cell/x_first." % (exc,))
        if isinstance(vb, dict):
            if "cell" in vb:
                cell = float(vb["cell"])
                cell_src = "variant_box['cell']=%r" % (cell,)
            for key in ("x_first", "xfirst", "x_first_cell"):
                if key in vb:
                    x_first = int(vb[key])
                    xf_src = "variant_box['%s']=%d" % (key, x_first)
                    break

    nx = int(z["nx"])
    n_pml = int(z["n_pml"])
    if isinstance(vb, dict) and "n_pml" in vb and int(vb["n_pml"]) != n_pml:
        print("  WARNING n_pml: variant_box says %d, npz header says %d.  "
              "capture_payload() writes the header from the module constant, so "
              "for a non-frozen box the header can be a mislabel; the far-window "
              "cutoff uses the header value here (documented) - check the box."
              % (int(vb["n_pml"]), n_pml))

    print("  cell    : %.17g m      [source: %s]" % (cell, cell_src))
    print("  x_first : %d cells      [source: %s]" % (x_first, xf_src))

    return dict(path=path, v=v,
                study_f0=float(z["study_f0"]),
                study_beta=float(z["study_beta"]),
                study_eps_eff=float(z["study_eps_eff"]),
                nx=nx, ix_port=int(z["ix_port"]), n_pml=n_pml,
                cell=cell, x_first=x_first,
                cell_source=cell_src, x_first_source=xf_src,
                variant_box=vb)


def x_axis(n, x_first, cell):
    """x(i) = (x_first + i) * cell, metres.  The npz stores no x and no cell."""
    n = int(n)
    if n != N_EXPECT:
        raise SystemExit("x_axis: %d stations, expected exactly %d." % (n, N_EXPECT))
    return (float(x_first) + np.arange(n, dtype=float)) * float(cell)


# ---------------------------------------------------------------- the model
def fit_model(x, v, far_idx=None, nx=440, n_pml=6):
    """Fit v = A exp(-alpha x) exp(-i beta x) on the far window, via fw.fit_far.

    The window is computed by fw.far_window(js, nx, n_pml, FAR_N, GUARD) with
    js = arange(406); for the base/coarse boxes (nx=440, n_pml=6) that must be
    station indices (256, 405) - 150 stations ending 11 cells clear of the inner
    absorber face.  A different answer means the geometry assumption is wrong,
    so it is a hard failure rather than a silent re-window.
    """
    x = np.asarray(x, dtype=float)
    v = np.asarray(v, dtype=complex)
    js = np.arange(x.size, dtype=int)
    start, end, cutoff = fw.far_window(js, nx, n_pml, FAR_N, GUARD)
    if start is None or end is None:
        raise SystemExit("fit_model: no station satisfies x cell <= nx - n_pml "
                         "- %d = %d." % (GUARD, cutoff))
    if (int(start), int(end)) != (256, 405):
        raise SystemExit("fit_model: far window came out (%d, %d), expected "
                         "(256, 405) for nx=%d n_pml=%d.  The station geometry or "
                         "the box parameters are not the ones this analysis was "
                         "pre-registered against." % (start, end, nx, n_pml))
    sl = slice(start, end + 1) if far_idx is None else far_idx
    fit = fw.fit_far(x[sl], v[sl])
    if not fit["ok"]:
        raise SystemExit("fit_model: far-window fit failed: %s" % (fit["why"],))
    return dict(beta=float(fit["beta"]), alpha=float(fit["alpha"]),
                logA=float(fit["logA"]), phi0=float(fit["phi0"]),
                n=int(fit["n"]),
                rms_log=float(fit["rms_log"]),
                rms_phase_deg=float(fit["rms_phase_deg"]),
                se_beta=float(fit["se_beta"]), se_alpha=float(fit["se_alpha"]),
                start=int(start), end=int(end), cutoff=int(cutoff))


def fractional_residual(x, v, beta, alpha, logA, phi0=0.0):
    """u(x) = v / [exp(logA - alpha x) exp(-i beta x + i phi0)] - 1.

    phi0 is the fitted phase intercept of the far window (fw.fit_far's a_f).
    Without it the residual of a GOOD fit is not small: |u| = 2|sin(phi0/2)|
    flat across every station.  The default 0.0 keeps the synthetic selftests'
    model identical to theirs (their base carries no phase offset).
    """
    x = np.asarray(x, dtype=float)
    v = np.asarray(v, dtype=complex)
    model = np.exp(logA - alpha * x) * np.exp(-1j * beta * x)
    if phi0:
        model = model * np.exp(1j * float(phi0))
    return v / model - 1.0


# ------------------------------------------------------- (b) the 2beta line
def line_amplitude(x, u, k, w=None):
    """Complex least squares of u onto the real basis {cos(k x), sin(k x)}.

    u = a cos(k x) + b sin(k x), a and b COMPLEX: this is two independent REAL
    least-squares problems - one on Re u, one on Im u - sharing the same real
    design matrix (and the same weights).

    The two physical lines are separated with the exact identity

        G+ exp(+i k x) + G- exp(-i k x)
            = (G+ + G-) cos(k x) + i (G+ - G-) sin(k x),

    i.e. a = G+ + G- and b = i (G+ - G-), inverted as

        G+ = (a - i b) / 2,        G- = (a + i b) / 2.

    A single-sign line therefore feeds BOTH basis functions with equal weight,
    and |G+| - not sqrt(|a|^2 + |b|^2) - is the physical amplitude of
    exp(+i k x): no sqrt(2) appears anywhere in this file.  amp_pos = |G+| is
    the downstream statistic, because under the pinned convention a reflection
    lives at +2*beta.  amp_neg = |G-| is reported beside it: a
    negative-frequency line is NOT a reflection, and the pair is what
    separates "one line at the right frequency" from "one line at the wrong
    frequency".  amp_abs = sqrt((|a|^2+|b|^2)/2) is the direction-free
    amplitude an unconstrained cos/sin pair gives; it is kept for comparison
    only.
    """
    x = np.asarray(x, dtype=float).ravel()
    u = np.asarray(u, dtype=complex).ravel()
    design = np.column_stack([np.cos(k * x), np.sin(k * x)])
    if w is None:
        dw, uw = design, u
    else:
        sw = np.sqrt(np.asarray(w, dtype=float).ravel())
        dw = design * sw[:, None]
        uw = u * sw
    c_re, _r1, _k1, _s1 = np.linalg.lstsq(dw, uw.real, rcond=None)
    c_im, _r2, _k2, _s2 = np.linalg.lstsq(dw, uw.imag, rcond=None)
    a_coef = complex(c_re[0], c_im[0])
    b_coef = complex(c_re[1], c_im[1])
    g_pos = 0.5 * (a_coef - 1j * b_coef)
    g_neg = 0.5 * (a_coef + 1j * b_coef)
    return dict(a=a_coef.real, b=b_coef.real, c=a_coef.imag, d=b_coef.imag,
                p=g_pos.real, q=g_pos.imag, r=g_neg.real, s=g_neg.imag,
                amp_pos=float(abs(g_pos)), amp_neg=float(abs(g_neg)),
                amp_abs=float(np.sqrt(0.5 * (abs(a_coef) ** 2
                                             + abs(b_coef) ** 2))))


def _kappa_solve(x, ck, sk, yr, yi, kappa):
    """Linear part of the joint model at a FIXED kappa.

    Real three-column design [cos(k x), sin(k x), exp(-kappa x)], shared by
    Re u and Im u (one design, two right-hand sides).  Returns the three
    stacked complex coefficients, the total residual sum of squares over both
    parts, and the design matrix (the covariance of G+ needs it).
    """
    design = np.column_stack([ck, sk, np.exp(-kappa * x)])
    coef, _res, _rk, _sv = np.linalg.lstsq(design,
                                           np.column_stack([yr, yi]),
                                           rcond=None)
    rr = yr - design @ coef[:, 0]
    ri = yi - design @ coef[:, 1]
    rss = float(rr @ rr + ri @ ri)
    return coef[:, 0] + 1j * coef[:, 1], rss, design


def joint_line(x, u, k, kappa=None):
    """Joint fit u = G+ exp(+i k x) + G- exp(-i k x) + c_ev exp(-kappa x).

    The near-port evanescent term is a FREE column of the model (F2), so
    spectral leakage from it is absorbed instead of being read as a 2*beta
    line - that leakage is what S3/S3b quantify and what the sensitivity floor
    carries.  kappa is nonlinear: it is searched on KAPPA_GRID log-spaced
    points over [KAPPA_MIN, KAPPA_MAX] and then refined by golden section in
    log(kappa) on the bracketing neighbours until the bracket is 1e-6 wide.

    G+ is the +k (reflection) amplitude, G- its negative-frequency partner,
    c_ev the evanescent coefficient.  sigma_gamma is the least-squares
    standard error of Re/Im G+ from V = sigma^2 (X'X)^-1 with
    sigma^2 = rss/(2n - 6).  rms_resid_one_term is the residual of the same
    data on the two-column (no evanescent) model, reported so the improvement
    from the third column is visible.  kappa_at_boundary reports that the rms
    minimum sits ON the first or last grid point, i.e. the data want a decay
    outside [KAPPA_MIN, KAPPA_MAX] and the grid - not the data - ended the
    search; kappa_grid_edge names that edge, kappa_bracket is the refinement
    bracket and kappa_at_grid_min_index says it was the slow-decay edge.

    Never raises: failure comes back as ok=False with why set.
    """
    out = dict(ok=False, why="", n=0, kappa_hat=None, kappa_profile=None,
               kappa_at_boundary=False, kappa_grid_edge=None,
               kappa_bracket=None, kappa_at_grid_min_index=False,
               gamma_abs=None, gamma_re=None, gamma_im=None, amp_neg=None,
               c_ev_re=None, c_ev_im=None, sigma_gamma=None,
               rms_resid=None, rms_resid_one_term=None)
    try:
        x = np.asarray(x, dtype=float).ravel()
        u = np.asarray(u, dtype=complex).ravel()
        n = int(x.size)
        out["n"] = n
        if n != int(u.size):
            out["why"] = ("joint_line: x and u have different lengths "
                          "(%d vs %d)" % (n, u.size))
            return out
        if n < 5:
            out["why"] = ("joint_line: %d stations is too few for a 3-term "
                          "joint fit" % n)
            return out

        ck = np.cos(k * x)
        sk = np.sin(k * x)
        yr = np.asarray(u.real, dtype=float)
        yi = np.asarray(u.imag, dtype=float)

        if kappa is None:
            kappas = np.geomspace(KAPPA_MIN, KAPPA_MAX, KAPPA_GRID)
            rms = np.empty(KAPPA_GRID, dtype=float)
            for i in range(KAPPA_GRID):
                _c, rss, _d = _kappa_solve(x, ck, sk, yr, yi, float(kappas[i]))
                rms[i] = np.sqrt(rss / (2.0 * n))
            i0 = int(np.argmin(rms))
            out["kappa_profile"] = [(float(kappas[i]), float(rms[i]))
                                    for i in range(KAPPA_GRID)]
            lo_i = max(i0 - 1, 0)
            hi_i = min(i0 + 1, KAPPA_GRID - 1)
            kappa_hat = float(kappas[i0])
            out["kappa_bracket"] = [float(kappas[lo_i]), float(kappas[hi_i])]
            out["kappa_at_grid_min_index"] = bool(i0 == 0)
            out["kappa_at_boundary"] = bool(i0 == 0 or i0 == KAPPA_GRID - 1)
            if out["kappa_at_boundary"]:
                out["kappa_grid_edge"] = float(kappas[i0])
            if hi_i > lo_i:
                gr = (np.sqrt(5.0) - 1.0) / 2.0
                lA = float(np.log(kappas[lo_i]))
                hB = float(np.log(kappas[hi_i]))
                c1 = hB - gr * (hB - lA)
                c2 = lA + gr * (hB - lA)
                _c, f1, _d = _kappa_solve(x, ck, sk, yr, yi, float(np.exp(c1)))
                _c, f2, _d = _kappa_solve(x, ck, sk, yr, yi, float(np.exp(c2)))
                while abs(hB - lA) > 1e-6:
                    if f1 < f2:
                        hB, c2, f2 = c2, c1, f1
                        c1 = hB - gr * (hB - lA)
                        _c, f1, _d = _kappa_solve(x, ck, sk, yr, yi,
                                                  float(np.exp(c1)))
                    else:
                        lA, c1, f1 = c1, c2, f2
                        c2 = lA + gr * (hB - lA)
                        _c, f2, _d = _kappa_solve(x, ck, sk, yr, yi,
                                                  float(np.exp(c2)))
                kappa_hat = float(np.exp(0.5 * (lA + hB)))
            c3, rss, design = _kappa_solve(x, ck, sk, yr, yi, kappa_hat)
        else:
            kappa_hat = float(kappa)
            c3, rss, design = _kappa_solve(x, ck, sk, yr, yi, kappa_hat)

        g_pos = 0.5 * (c3[0] - 1j * c3[1])
        g_neg = 0.5 * (c3[0] + 1j * c3[1])

        dof = 2 * n - 6
        sig2 = (rss / dof) if dof > 0 else float("nan")
        v00 = float("nan")
        v11 = float("nan")
        if np.isfinite(sig2):
            xtx_inv = np.linalg.pinv(design.T @ design)
            v00 = float(sig2 * xtx_inv[0, 0])
            v11 = float(sig2 * xtx_inv[1, 1])
        sig_gam = np.sqrt((v00 + v11) / 4.0) if np.isfinite(v00 + v11) \
            else float("nan")

        d1 = np.column_stack([ck, sk])
        co1, _r1, _k1, _s1 = np.linalg.lstsq(d1,
                                             np.column_stack([yr, yi]),
                                             rcond=None)

        rr1 = yr - d1 @ co1[:, 0]
        ri1 = yi - d1 @ co1[:, 1]
        rss1 = float(rr1 @ rr1 + ri1 @ ri1)

        out.update(ok=True, why="", kappa_hat=kappa_hat,
                   gamma_abs=float(abs(g_pos)), gamma_re=float(g_pos.real),
                   gamma_im=float(g_pos.imag), amp_neg=float(abs(g_neg)),
                   c_ev_re=float(c3[2].real), c_ev_im=float(c3[2].imag),
                   sigma_gamma=float(sig_gam),
                   rms_resid=float(np.sqrt(rss / (2.0 * n))),
                   rms_resid_one_term=float(np.sqrt(rss1 / (2.0 * n))))
        return out
    except Exception as exc:                                  # noqa: BLE001
        out["ok"] = False
        out["why"] = ("joint_line failed: %s: %s"
                      % (type(exc).__name__, exc))
        return out


def null_ensemble(x, k, n_draws, sigma_far, a_near, kappa_noise,
                  seed=NULL_SEED, obs=None):
    """Empirical null of gamma_abs under the far-window noise model (F3).

    Null: pure forward-wave noise whose per-station rms amplitude is
    sigma(x) = a_near exp(-kappa_noise x) + sigma_far, with equal real and
    imaginary variance, so each draw is

        u = sigma (N + i N) / sqrt(2),     E|u|^2 = sigma^2.

    Every draw is put through the SAME joint_line fit, so the null carries the
    estimator's own nonlinear bias (kappa is re-estimated per draw) instead of
    a Gaussian approximation.  p = (1 + #{null >= obs}) / (n_draws + 1): the
    +1 is the observed value itself, so p is never 0 and never claims more
    resolution than n_draws draws can give.  A fixed seed makes the output
    bitwise reproducible, and S6 asserts exactly that.
    """
    x = np.asarray(x, dtype=float).ravel()
    n_draws = int(n_draws)
    if n_draws <= 0:
        raise ValueError("null_ensemble: n_draws must be positive, got %r"
                         % (n_draws,))
    sig = a_near * np.exp(-kappa_noise * x) + sigma_far
    rng = np.random.default_rng(seed)
    gam = np.empty(n_draws, dtype=float)
    for i in range(n_draws):
        u = (sig * (rng.standard_normal(x.size)
                    + 1j * rng.standard_normal(x.size)) / np.sqrt(2.0))
        r = joint_line(x, u, k)
        gam[i] = r["gamma_abs"] if r["gamma_abs"] is not None else np.nan

    finite = gam[np.isfinite(gam)]
    out = dict(p=None, p99=float("nan"), median=float("nan"),
               max_stat=float("nan"), p_at_ensemble_max=None,
               n_draws=n_draws, n_bad=int(n_draws - finite.size),
               seed=(int(seed) if seed is not None else None),
               sigma_far=float(sigma_far), a_near=float(a_near),
               kappa_noise=float(kappa_noise), gamma=gam)
    if finite.size:
        out["p99"] = float(np.percentile(finite, 99.0))
        out["median"] = float(np.median(finite))
        out["max_stat"] = float(finite.max())
        out["p_at_ensemble_max"] = float(
            (1.0 + float(np.sum(finite >= out["max_stat"]))) / (n_draws + 1.0))
        if obs is not None:
            out["p"] = float((1.0 + float(np.sum(finite >= obs)))
                             / (n_draws + 1.0))
    return out


def decide_b(res):
    """Four-way outcome for (b), decided in this order.

    1. sensitivity_floor missing            -> B_INCONCLUSIVE, explicit ERROR.
    2. sensitivity_floor >= T_RELEVANCE      -> B_INCONCLUSIVE: the method
       cannot resolve the threshold, so neither "holds" nor "fails" is sayable.
    3. kappa_at_boundary                      -> B_INCONCLUSIVE: kappa is pinned
       on the edge of the search grid, so Gamma+ is not determined.
    4. gamma_abs >= T_RELEVANCE              -> B_FAILS.
    5. p < P_CUT and gamma_abs < T_RELEVANCE -> B_DETECTED.
    6. otherwise                             -> B_HOLDS, bound = gamma + 2 sigma.

    A non-finite gamma_abs (failed joint fit) is B_INCONCLUSIVE, never a silent
    pass.  Every branch echoes the numbers it was decided on.  A pinned kappa
    cannot support any of the three answers: the evanescent column the fit was
    given does not describe the data, so the amplitude it leaves for Gamma+ is
    whatever the missing basis had to carry.  That number is still REPORTED, as
    gamma_abs_boundary_only / sigma_gamma_boundary_only, but it decides
    nothing.
    """
    gamma = res.get("gamma_abs")
    sigma = res.get("sigma_gamma")
    p = res.get("p")
    floor = res.get("sensitivity_floor")
    g = float("nan") if gamma is None else float(gamma)
    echo = ("Gamma+ %.6e, sigma_gamma %s, p %s, sensitivity_floor %s, "
            "T_RELEVANCE %.6e, P_CUT %.4g"
            % (g, "None" if sigma is None else "%.6e" % float(sigma),
               "None" if p is None else "%.4f" % float(p),
               "None" if floor is None else "%.6e" % float(floor),
               T_RELEVANCE, P_CUT))

    if floor is None:
        return dict(name=B_INCONCLUSIVE, bound=None,
                    missing_field="sensitivity_floor", echo=echo,
                    why="ERROR: sensitivity_floor is missing, so (b) cannot be "
                        "decided at all: the selftest sensitivity floor is a "
                        "REQUIRED input (SENSITIVITY_FLOOR_PPM * 1e-6). " + echo)
    floor = float(floor)
    if floor >= T_RELEVANCE:
        return dict(name=B_INCONCLUSIVE, bound=None, echo=echo,
                    why="sensitivity_floor %.6e >= T_RELEVANCE %.6e: this "
                        "estimator cannot resolve the relevance threshold on "
                        "this axis, so neither B_HOLDS nor B_FAILS is "
                        "supportable. %s" % (floor, T_RELEVANCE, echo))
    if not np.isfinite(g):
        return dict(name=B_INCONCLUSIVE, bound=None, echo=echo,
                    missing_field="gamma_abs",
                    why="ERROR: gamma_abs is missing or non-finite (the joint "
                        "fit did not produce a result), so (b) cannot be "
                        "decided. " + echo)
    if res.get("kappa_at_boundary"):
        edge = res.get("kappa_grid_edge")
        return dict(name=B_INCONCLUSIVE, bound=None, echo=echo,
                    gamma_abs_boundary_only=g,
                    sigma_gamma_boundary_only=None if sigma is None
                    else float(sigma),
                    kappa_grid_edge=edge,
                    kappa_bracket=res.get("kappa_bracket"),
                    kappa_at_grid_min_index=res.get("kappa_at_grid_min_index"),
                    why="ERROR: kappa pinned at grid edge (%s 1/m) - amplitude "
                        "not determined: the evanescent search ended on the "
                        "boundary of [KAPPA_MIN, KAPPA_MAX] = [%g, %g] 1/m, "
                        "not at an interior minimum, so the +k amplitude is "
                        "set by the missing basis rather than by the data. "
                        "No B_HOLDS/B_FAILS/B_DETECTED may be read off it. %s"
                        % ("None" if edge is None else "%.6e" % float(edge),
                           KAPPA_MIN, KAPPA_MAX, echo))
    if g >= T_RELEVANCE:
        return dict(name=B_FAILS, bound=None, echo=echo,
                    why="Gamma+ %.6e >= T_RELEVANCE %.6e: a 2*beta reflection "
                        "of this size is open again. %s"
                        % (g, T_RELEVANCE, echo))
    if p is not None and float(p) < P_CUT:
        return dict(name=B_DETECTED, bound=None, echo=echo,
                    why="Gamma+ %.6e < T_RELEVANCE %.6e but p %.4f < P_CUT "
                        "%.4g: a line IS detected against the noise-only null, "
                        "just below the relevance threshold. %s"
                        % (g, T_RELEVANCE, float(p), P_CUT, echo))
    bound = (g + 2.0 * float(sigma)) if sigma is not None else None
    return dict(name=B_HOLDS, bound=bound, echo=echo,
                why="Gamma+ %.6e < T_RELEVANCE %.6e with p %s >= P_CUT %.4g: "
                    "no line beyond the null, so (b) holds with the bound "
                    "Gamma+ + 2*sigma_gamma = %s. %s"
                    % (g, T_RELEVANCE,
                       "None" if p is None else "%.4f" % float(p), P_CUT,
                       "None" if bound is None else "%.6e" % bound, echo))


# --------------------------------------------------------- (a) concentration
def concentration(x, u):
    """Pre-declared bins, the Q ratio, and the log|u| decay length."""
    x = np.asarray(x, dtype=float)
    au = np.abs(np.asarray(u, dtype=complex))
    bins = []
    for i, (lo, hi) in enumerate(BINS_M):
        last = (i == len(BINS_M) - 1)
        m = (x >= lo) & ((x <= hi) if last else (x < hi))
        sel = au[m]
        bins.append(dict(lo=lo, hi=hi, n=int(sel.size),
                         mean=float(np.mean(sel)) if sel.size else float("nan"),
                         median=float(np.median(sel)) if sel.size else float("nan")))

    near, far_ = bins[0]["mean"], bins[-1]["mean"]
    if not np.isfinite(near) or not np.isfinite(far_) or far_ <= 0.0:
        q = float("inf") if near > 0.0 else float("nan")
        q_reason = "bin 1 or bin 4 mean |u| is undefined/zero"
    else:
        q = near / far_
        q_reason = ""

    nblk = au.size // BLOCK
    bx = np.array([float(np.mean(x[i * BLOCK:(i + 1) * BLOCK])) for i in range(nblk)])
    bv = np.array([float(np.mean(au[i * BLOCK:(i + 1) * BLOCK])) for i in range(nblk)])
    sel = bv > DECAY_ABOVE_FACTOR * far_ if far_ > 0.0 else np.zeros(nblk, bool)
    decay, decay_reason = None, ""
    if far_ <= 0.0:
        decay_reason = "last-bin mean |u| is zero, so no block can exceed 3x it"
    elif int(sel.sum()) < 2:
        decay_reason = ("only %d of %d %d-station blocks exceed 3x the last-bin "
                        "mean |u| (%.3e): |u| is not decaying into the far "
                        "window, so there is no decay length to report"
                        % (int(sel.sum()), nblk, BLOCK, far_))
    else:
        _a, slope, _se, _res = fw.lsq_line(bx[sel], np.log(bv[sel]))
        # log|u| = -b*x  =>  the decay length is 1/b = -1/slope.  A DECAYING
        # |u| therefore has a NEGATIVE slope, so the guard must reject
        # slope >= 0; asking for slope > 0 asked for a growing |u|.
        if not np.isfinite(slope) or slope >= 0.0:
            decay_reason = ("log(mean|u|) vs x slope %+.6e is not negative and "
                            "finite, so |u| does not decay with x" % slope)
        else:
            decay = -1.0 / slope

    return dict(bins=bins, Q=float(q), Q_reason=q_reason,
                n_blocks=int(nblk), n_selected=int(sel.sum()),
                decay_length_m=decay, decay_reason=decay_reason,
                block_x=bx, block_v=bv, block_selected=sel)


# ---------------------------------------- bin reproduction (REPORT ONLY)
#: v2.1 CHANGE 3.  This block re-measures the void record's bin<->reference
#: mapping in the same code that produces the receipt.  It is REPORTED ONLY:
#: nothing here is consulted by decide_b(), by the (a) Q rule or by any gate,
#: so the (a) decision is still Q_HOLD / Q_FAIL and nothing else.
CHECK_ID = "P1-spatial-2beta"
CHECK_VERSION = "v2.1"

BIN_NEAR_REF = 2.97e-2      # c6 residual RMS, whole-record study_beta, 406 stn
BIN_FAR_REF = 2.4e-4        # c6 residual RMS, far-window fit, stations 256..405
BIN_BAND_FACTOR = 1.5       # factor band applied to each ratio
FAR_WINDOW_RMS_REF = 2.446e-4   # like-for-like far-window rms|u| reference

BIN_MAPPING_NOTE = ("bin 1 <-> near 2.97e-2, last bin <-> far 2.4e-4; the same "
                    "mapping the void record c689e4a applied verbatim, so no "
                    "new mapping freedom is taken here. The references are c6 "
                    "residual RMS figures (whole-record study_beta over 406 "
                    "stations; far-window fit over stations 256..405) while "
                    "the bins are mean|u|, so the comparison is a factor band "
                    "on unlike statistics and must be disclosed as such.")


def _in_band(ratio, band):
    """True when ratio lies inside the factor band [1/band, band]."""
    if ratio is None or not np.isfinite(float(ratio)):
        return False
    return bool(1.0 / float(band) <= float(ratio) <= float(band))


def bin_reproduction_gate(bins, u):
    """Report the (a) bins against the c6 residual RMS references.

    bin 1 is mapped to the near reference and the LAST bin to the far
    reference - the mapping the void record c689e4a applied verbatim.  Each
    ratio is near_ref / measured (so > 1 means the record is smaller than the
    reference) and each is checked against the factor band BIN_BAND_FACTOR.

    THIS CHANGES NO DECISION.  The (a) decision stays Q_HOLD / Q_FAIL; "ok"
    below is a report of agreement with the references, not a verdict.  The
    comparison is unlike statistics (residual RMS vs mean|u|), so the
    far_window_rms_* entries add a like-for-like diagnostic
    (sqrt(mean|u|^2) over the far window, stations 256..405) which is also
    reported, never gated.  Its ratio is far_window_rms_ref / measured - the
    same direction as near_ratio and far_ratio, so every ratio in the
    returned dict reads ref / measured.
    """
    au = np.abs(np.asarray(u, dtype=complex))
    near = float(bins[0]["mean"]) if bins else float("nan")
    far = float(bins[-1]["mean"]) if bins else float("nan")
    near_ratio = (BIN_NEAR_REF / near) if (np.isfinite(near) and near > 0.0) \
        else float("nan")
    far_ratio = (BIN_FAR_REF / far) if (np.isfinite(far) and far > 0.0) \
        else float("nan")
    near_ok = _in_band(near_ratio, BIN_BAND_FACTOR)
    far_ok = _in_band(far_ratio, BIN_BAND_FACTOR)

    far_slice = au[-int(FAR_N):]
    fw_rms = (float(np.sqrt(np.mean(np.abs(far_slice) ** 2)))
              if far_slice.size else float("nan"))
    fw_ratio = ((FAR_WINDOW_RMS_REF / fw_rms)
                if (np.isfinite(fw_rms) and fw_rms > 0.0) else float("nan"))

    return dict(near_ref=BIN_NEAR_REF, far_ref=BIN_FAR_REF,
                band_factor=BIN_BAND_FACTOR,
                near_bin_mean_abs_u=near, far_bin_mean_abs_u=far,
                near_ratio=float(near_ratio), far_ratio=float(far_ratio),
                near_ok=bool(near_ok), far_ok=bool(far_ok),
                ok=bool(near_ok and far_ok),
                mapping_note=BIN_MAPPING_NOTE,
                far_window_rms_abs_u=fw_rms,
                far_window_rms_ref=FAR_WINDOW_RMS_REF,
                far_window_rms_ratio=float(fw_ratio),
                far_window_rms_diagnostic_only=True)


# ------------------------------------------------------------------ selftest
def _base(beta):
    x = x_axis(N_EXPECT, fw.X_FIRST, fw.CELL_M)
    return x, np.exp(-1j * beta * x)


def _u_of(v, x, beta, alpha_want=0.0):
    fit = fit_model(x, v)
    return fractional_residual(x, v, fit["beta"], fit["alpha"], fit["logA"],
                              fit["phi0"]), fit


def selftest():
    """Synthetic tests on the REAL station axis.  Opens no capture file.

    Returns (rc, warnings, nums).  nums holds every reported number as a
    STRING, so the S3/S3b floors and the S4/S5/S6 statistics still reach the
    receipt when a later gated test fails.  Gated (fail-closed): S0, S2a, S2b,
    S4, S5, S6, S6b.  Informational only: S2c, S3, S3b - they MEASURE the
    leakage, they do not assert it away.
    """
    warnings = []
    nums = {}
    ok_all = True

    _hr("SELFTEST - synthetic only, no capture is opened")

    beta = 129.625592238
    x, base = _base(beta)
    # the axis itself is an assertion, not an input
    if abs(x[0] - 4.80e-3) > 1e-12 or abs(x[-1] - 112.80e-3) > 1e-12:
        raise SystemExit("selftest: station axis is %.9g .. %.9g m, expected "
                         "4.80 .. 112.80 mm." % (x[0], x[-1]))
    if abs((x[1] - x[0]) - fw.CELL_M) > 1e-18:
        raise SystemExit("selftest: station step is %.12g m, expected %.12g."
                         % (x[1] - x[0], fw.CELL_M))
    print("  axis: %d stations, %.6f .. %.6f mm, step %.7f mm, beta %.9f rad/m"
          % (x.size, x[0] * 1e3, x[-1] * 1e3, (x[1] - x[0]) * 1e3, beta))

    rng = np.random.default_rng(NULL_SEED)

    # ---- S0 PARSEVAL (gated) ---------------------------------------------
    # The projection onto {cos, sin} must split the energy exactly: the
    # residual of a least-squares fit is orthogonal to the column space.
    u0 = (3.0e-2 * np.exp(-200.0 * x)
          + 1e-3 * np.exp(1j * 0.7) * np.exp(2j * beta * x)
          + 1e-4 * (rng.standard_normal(x.size)
                    + 1j * rng.standard_normal(x.size)))
    d0 = np.column_stack([np.cos(2.0 * beta * x), np.sin(2.0 * beta * x)])
    co0, _r0, _k0, _s0 = np.linalg.lstsq(d0, np.column_stack([u0.real, u0.imag]),
                                         rcond=None)
    fit0 = d0 @ co0[:, 0] + 1j * (d0 @ co0[:, 1])
    res0 = (u0.real - d0 @ co0[:, 0]) + 1j * (u0.imag - d0 @ co0[:, 1])
    tot0 = float(np.sum(np.abs(u0) ** 2))
    spl0 = float(np.sum(np.abs(fit0) ** 2) + np.sum(np.abs(res0) ** 2))
    rel_s0 = abs(spl0 - tot0) / tot0 if tot0 > 0.0 else float("inf")
    s0_ok = rel_s0 < 1e-15
    ok_all = ok_all and s0_ok
    nums["s0_parseval_rel"] = "%.6e" % rel_s0
    nums["gate_s0"] = "PASS" if s0_ok else "FAIL"
    print("  S0 PARSEVAL  |u|^2 = |fit|^2 + |resid|^2   rel %.3e (bar 1e-15)  %s"
          % (rel_s0, "PASS" if s0_ok else "FAIL"))

    # ---- S2a INJECTION at +2beta (gated) --------------------------------
    # PURE injection into u: this pins the amplitude CONVENTION only.
    gam2 = 1e-3 * np.exp(1j * 0.7)
    u_p = gam2 * np.exp(2j * beta * x)
    la = line_amplitude(x, u_p, 2.0 * beta)
    rel_s2a = abs(la["amp_pos"] - 1e-3) / 1e-3
    s2a_ok = rel_s2a < 1e-6
    ok_all = ok_all and s2a_ok
    nums["s2a_rel"] = "%.6e" % rel_s2a
    nums["s2a_amp_pos"] = "%.6e" % la["amp_pos"]
    nums["gate_s2a"] = "PASS" if s2a_ok else "FAIL"
    print("  S2a INJECT   amp_pos(+2beta) %.9e  want 1.000000000e-03  "
          "rel %.3e (bar 1e-6)  stray amp_neg %.3e  %s"
          % (la["amp_pos"], rel_s2a, la["amp_neg"],
             "PASS" if s2a_ok else "FAIL"))

    # ---- S2b CONVENTION at -2beta (gated) -------------------------------
    # A line at the WRONG frequency must land in amp_neg, and must NOT leak
    # into amp_pos beyond the float noise floor (1e-9 relative).
    u_m = gam2 * np.exp(-2j * beta * x)
    lb = line_amplitude(x, u_m, 2.0 * beta)
    rel_s2b = abs(lb["amp_neg"] - 1e-3) / 1e-3
    stray_s2b = lb["amp_pos"] / 1e-3
    s2b_ok = (rel_s2b < 1e-6) and (stray_s2b < 1e-9)
    ok_all = ok_all and s2b_ok
    nums["s2b_rel"] = "%.6e" % rel_s2b
    nums["s2b_stray_rel"] = "%.6e" % stray_s2b
    nums["gate_s2b"] = "PASS" if s2b_ok else "FAIL"
    print("  S2b CONVENT  amp_neg(-2beta) %.9e  want 1.000000000e-03  "
          "rel %.3e (bar 1e-6)  stray amp_pos(+2beta) %.3e "
          "(rel %.3e, bar 1e-9)  %s"
          % (lb["amp_neg"], rel_s2b, lb["amp_pos"], stray_s2b,
             "PASS" if s2b_ok else "FAIL"))

    # ---- S2c INFORMATIONAL: the same injections through the FULL pipeline
    # (fit_model then fractional_residual).  Not gated: the far-window fit
    # absorbs part of a smooth near-port term, so the amplitude recovered
    # from a real residual is below the injected one by a few 1e-3 relative.
    up2, _f2 = _u_of(base * (1.0 + gam2 * np.exp(2j * beta * x)), x, beta)
    lp2 = line_amplitude(x, up2, 2.0 * beta)
    um2, _f3 = _u_of(base * (1.0 + gam2 * np.exp(-2j * beta * x)), x, beta)
    lm2 = line_amplitude(x, um2, 2.0 * beta)
    jl2 = joint_line(x, um2, 2.0 * beta)
    print("  S2c PIPELINE (informational, not gated) through _u_of: "
          "+2beta -> amp_pos %.6e (rel %.2e); -2beta -> amp_neg %.6e "
          "(rel %.2e), joint gamma_abs %.3e kappa_hat %.2f 1/m"
          % (lp2["amp_pos"], abs(lp2["amp_pos"] - 1e-3) / 1e-3,
             lm2["amp_neg"], abs(lm2["amp_neg"] - 1e-3) / 1e-3,
             jl2["gamma_abs"], jl2["kappa_hat"]))

    # ---- S3 LEAKAGE of a single near-port evanescent term ---------------
    eps = 3.0e-2
    print("")
    s3_ppm = []
    for kap in (100.0, 200.0, 400.0):
        u, _fit = _u_of(base * (1.0 + eps * np.exp(-kap * x)), x, beta)
        jl = joint_line(x, u, 2.0 * beta)
        bare = line_amplitude(x, u, 2.0 * beta)["amp_pos"] * 1e6
        g_ppm = jl["gamma_abs"] * 1e6
        s3_ppm.append(g_ppm)
        print("  S3 LEAKAGE   kappa=%-6g joint gamma_abs %.3e ppm   "
              "kappa_hat %8.2f 1/m   (bare one-term projection %.2f ppm)"
              % (kap, g_ppm, jl["kappa_hat"], bare))
    leak_ppm = max(s3_ppm)
    nums["leakage_floor_joint_ppm"] = "%.6e" % leak_ppm
    nums["s3_ppm_100"] = "%.6e" % s3_ppm[0]
    nums["s3_ppm_200"] = "%.6e" % s3_ppm[1]
    nums["s3_ppm_400"] = "%.6e" % s3_ppm[2]
    print("  (eps = %.1e, noiseless, uniform weights, near-port evanescent term "
          "only)" % eps)
    print("LEAKAGE_FLOOR_JOINT_PPM = %.6e" % leak_ppm)

    # ---- S3b the sensitivity floor: two-term near-port contamination ----
    u, _fit = _u_of(base * (1.0 + eps * (0.7 * np.exp(-100.0 * x)
                                         + 0.3 * np.exp(-400.0 * x))), x, beta)
    jl3b = joint_line(x, u, 2.0 * beta)
    s3b_ppm = jl3b["gamma_abs"] * 1e6
    nums["s3b_ppm"] = "%.6e" % s3b_ppm
    nums["s3b_kappa_hat"] = "%.6f" % jl3b["kappa_hat"]
    print("  S3b TWO-TERM kappa={100,400} joint gamma_abs %.3e ppm   "
          "kappa_hat %8.2f 1/m   (bar %.3e ppm)"
          % (s3b_ppm, jl3b["kappa_hat"], s3b_ppm))
    sens_ppm = max(leak_ppm, s3b_ppm)
    nums["sensitivity_floor_ppm"] = "%.6e" % sens_ppm
    print("SENSITIVITY_FLOOR_PPM = %.6e" % sens_ppm)

    # ---- S4 MASKING: 5e-4 line under a kappa=200 evanescent term (gated)
    gam4 = 5e-4 * np.exp(1j * 0.7)
    v4 = base * (1.0 + eps * np.exp(-200.0 * x) + gam4 * np.exp(2j * beta * x))
    u, _fit = _u_of(v4, x, beta)
    jl4 = joint_line(x, u, 2.0 * beta)
    rel_s4 = abs(jl4["gamma_abs"] - 5e-4) / 5e-4
    s4_ok = rel_s4 < 0.20
    ok_all = ok_all and s4_ok
    nums["s4_rel"] = "%.6e" % rel_s4
    nums["s4_amp"] = "%.6e" % jl4["gamma_abs"]
    nums["gate_s4"] = "PASS" if s4_ok else "FAIL"
    print("")
    print("  S4 MASKING   gamma_abs %.6e  want 5.000000e-04  rel %.3e "
          "(bar 0.20)  %s"
          % (jl4["gamma_abs"], rel_s4, "PASS" if s4_ok else "FAIL"))
    if not s4_ok:
        msg = ("S4 MASKING FAILED: a 5e-4 line under a 3e-2 kappa=200 "
               "evanescent term was recovered as %.6e (rel error %.3e > 0.20) - "
               "the joint fit is not absorbing the leakage, so the reported "
               "Gamma+ is not a clean amplitude." % (jl4["gamma_abs"], rel_s4))
        warnings.append(msg)
        print("  " + msg)

    # ---- S5 MASKING at 1.5e-3 (gated) -----------------------------------
    gam5 = 1.5e-3 * np.exp(1j * 0.7)
    v5 = base * (1.0 + eps * np.exp(-200.0 * x) + gam5 * np.exp(2j * beta * x))
    u, _fit = _u_of(v5, x, beta)
    jl5 = joint_line(x, u, 2.0 * beta)
    rel_s5 = abs(jl5["gamma_abs"] - 1.5e-3) / 1.5e-3
    s5_ok = rel_s5 < 0.15
    ok_all = ok_all and s5_ok
    nums["s5_rel"] = "%.6e" % rel_s5
    nums["s5_amp"] = "%.6e" % jl5["gamma_abs"]
    nums["gate_s5"] = "PASS" if s5_ok else "FAIL"
    print("  S5 MASKING   gamma_abs %.6e  want 1.500000e-03  rel %.3e "
          "(bar 0.15)  %s"
          % (jl5["gamma_abs"], rel_s5, "PASS" if s5_ok else "FAIL"))
    if not s5_ok:
        msg = ("S5 MASKING FAILED: a 1.5e-3 line under a 3e-2 kappa=200 "
               "evanescent term was recovered as %.6e (rel error %.3e > 0.15)."
               % (jl5["gamma_abs"], rel_s5))
        warnings.append(msg)
        print("  " + msg)

    # ---- S6 NULL ENSEMBLE: reproducibility + calibration (gated) --------
    _hr("S6 NULL ENSEMBLE - reproducibility and calibration (gated)")
    obs_ref = 5.0e-4          # fixed observation for the p-value comparison
    n_draws = 1000
    ne1 = null_ensemble(x, 2.0 * beta, n_draws, SIGMA_AMP_NOISE, A_NEAR_NOISE,
                        KAPPA_NOISE, seed=NULL_SEED, obs=obs_ref)
    ne2 = null_ensemble(x, 2.0 * beta, n_draws, SIGMA_AMP_NOISE, A_NEAR_NOISE,
                        KAPPA_NOISE, seed=NULL_SEED, obs=obs_ref)
    s6_repro = bool(np.array_equal(ne1["gamma"], ne2["gamma"])) and \
        (ne1["p"] == ne2["p"])
    g1 = ne1["gamma"]
    finite = g1[np.isfinite(g1)]
    med_p = float("nan")
    if finite.size:
        gs = np.sort(finite)
        counts = finite.size - np.searchsorted(gs, finite, side="left")
        p_i = (1.0 + counts) / (n_draws + 1.0)
        med_p = float(np.median(p_i))
    p_at_max = ne1["p_at_ensemble_max"]
    s6_ok = (s6_repro and np.isfinite(med_p) and (0.35 <= med_p <= 0.65)
             and (p_at_max is not None) and (p_at_max <= P_CUT))
    ok_all = ok_all and s6_ok
    nums["s6_median_p"] = "%.6e" % med_p
    nums["s6_p_at_ensemble_max"] = "%.6e" % (p_at_max if p_at_max is not None
                                             else float("nan"))
    nums["s6_null_median"] = "%.6e" % ne1["median"]
    nums["s6_null_p99"] = "%.6e" % ne1["p99"]
    nums["s6_null_max"] = "%.6e" % ne1["max_stat"]
    nums["s6_n_bad"] = "%d" % ne1["n_bad"]
    nums["gate_s6"] = "PASS" if s6_ok else "FAIL"
    print("  S6 NULL      %d draws, seed %d, sigma(x) = %.1e*exp(-%.1f x) "
          "+ %.1e" % (n_draws, NULL_SEED, A_NEAR_NOISE, KAPPA_NOISE,
                      SIGMA_AMP_NOISE))
    print("               null Gamma+ median %.6e  p99 %.6e  max %.6e  "
          "(bad draws %d)" % (ne1["median"], ne1["p99"], ne1["max_stat"],
                              ne1["n_bad"]))
    print("               reproducibility: gamma arrays bitwise equal AND "
          "p equal  ->  %s" % ("YES" if s6_repro else "NO"))
    print("               median p_i %.6f (must be in [0.35, 0.65])   "
          "p_at_ensemble_max %.6f (must be <= %.4g)  %s"
          % (med_p, p_at_max if p_at_max is not None else float("nan"), P_CUT,
             "PASS" if s6_ok else "FAIL"))

    # ---- S6b KAPPA BOUNDARY: a pinned kappa is not a null (gated) -------
    _hr("S6b KAPPA BOUNDARY - a pinned kappa must not be read as a null "
        "(gated)")
    # An evanescent term decaying faster than the fastest grid decay
    # (kappa = 3000 1/m is a 0.33 mm decay length, below the 0.2667 mm station
    # pitch) cannot be resolved: the rms falls monotonically to the END of the
    # grid, so the search stops on KAPPA_MAX and the amplitude left for Gamma+
    # is whatever the missing basis had to carry.  joint_line must flag it and
    # decide_b must refuse to decide, reporting the number as boundary-only.
    v6 = base * (1.0 + eps * np.exp(-3000.0 * x))
    u6, _fit6 = _u_of(v6, x, beta)
    jl6 = joint_line(x, u6, 2.0 * beta)
    dec6 = decide_b(dict(gamma_abs=jl6["gamma_abs"],
                         sigma_gamma=jl6["sigma_gamma"], p=0.5,
                         sensitivity_floor=1.0e-6,
                         kappa_at_boundary=jl6["kappa_at_boundary"],
                         kappa_grid_edge=jl6["kappa_grid_edge"],
                         kappa_bracket=jl6["kappa_bracket"],
                         kappa_at_grid_min_index=jl6["kappa_at_grid_min_index"]))
    edge6 = jl6["kappa_grid_edge"]
    s6b_ok = (bool(jl6["ok"])
              and bool(jl6["kappa_at_boundary"])
              and edge6 is not None
              and abs(float(edge6) - KAPPA_MAX) <= 1e-9
              and not bool(jl6["kappa_at_grid_min_index"])
              and dec6["name"] == B_INCONCLUSIVE
              and "pinned at grid edge" in dec6["why"]
              and dec6.get("gamma_abs_boundary_only") == jl6["gamma_abs"])
    ok_all = ok_all and s6b_ok
    nums["s6b_kappa_hat"] = "%.6e" % jl6["kappa_hat"]
    nums["s6b_kappa_grid_edge"] = ("%.6e" % float(edge6) if edge6 is not None
                                   else "None")
    nums["s6b_kappa_at_boundary"] = "1" if jl6["kappa_at_boundary"] else "0"
    nums["s6b_gamma_abs"] = "%.6e" % jl6["gamma_abs"]
    nums["s6b_b_outcome"] = dec6["name"]
    nums["gate_s6b"] = "PASS" if s6b_ok else "FAIL"
    print("  S6b BOUNDARY kappa_true 3000 1/m (> KAPPA_MAX %g): kappa_hat "
          "%.6e 1/m, grid_edge %s, at_boundary %s  ->  decide_b %s  %s"
          % (KAPPA_MAX, jl6["kappa_hat"],
             "None" if edge6 is None else "%.1f" % float(edge6),
             "YES" if jl6["kappa_at_boundary"] else "no",
             dec6["name"], "PASS" if s6b_ok else "FAIL"))
    if not s6b_ok:
        msg = ("S6b KAPPA BOUNDARY FAILED: an unresolvable evanescent term "
               "(kappa 3000 1/m) gave kappa_at_boundary=%r, "
               "kappa_grid_edge=%r and decide_b %r; a pinned kappa must come "
               "back as %s with the amplitude reported boundary-only."
               % (jl6["kappa_at_boundary"], edge6, dec6["name"],
                  B_INCONCLUSIVE))
        warnings.append(msg)
        print("  " + msg)

    print("")
    if not ok_all:
        print("#" * 100)
        print("SELFTEST FAILED - a gated check (S0, S2a, S2b, S4, S5, S6, "
              "S6b) failed, so this estimator may not be pointed at real "
              "data.")
        print("#" * 100)
    else:
        print("SELFTEST PASS (S0, S2a, S2b, S4, S5, S6, S6b); S2c/S3/S3b are "
              "measurements, not checks.")
    print("  LEAKAGE_FLOOR_JOINT_PPM = %.6e   SENSITIVITY_FLOOR_PPM = %.6e"
          % (leak_ppm, sens_ppm))
    nums["script_sha256"] = _sha256_file(os.path.abspath(__file__))
    nums["LEAKAGE_FLOOR_JOINT_PPM"] = "%.6e" % leak_ppm
    nums["SENSITIVITY_FLOOR_PPM"] = "%.6e" % sens_ppm
    return (0 if ok_all else 1), tuple(warnings), nums


# ----------------------------------------------------------------------- run
# ----------------------------------------------------------------------- run
LAST_SELFTEST_NUMBERS = {}


def discrepancy_recompute(fit):
    """Section 12: reprint the whole-record versus far-window beta arithmetic.

    The ledger's 1426 ppm does not come out of the two quoted betas; the
    recomputed figures are reported verbatim next to the frozen bar so the gap
    is on the record from the first run.  Nothing here decides anything and
    T_RELEVANCE is not touched.
    """
    beta_far = float(fit["beta"])
    diff = float(BETA_WHOLE_LEDGER) - beta_far
    return dict(beta_whole=float(BETA_WHOLE_LEDGER), beta_far=beta_far,
                ppm_vs_far=float(diff / beta_far * 1e6),
                ppm_vs_whole=float(diff / float(BETA_WHOLE_LEDGER) * 1e6),
                T_RELEVANCE_ppm=float(T_RELEVANCE * 1e6))


def reproduction_gates(c, x, fit, expect_sha256):
    """Section 15 gates 1-5, as booleans plus the numbers they were read from.

    A failed gate VOIDS the run (section 13); it is never retried with other
    settings, so all five are measured here and none of them is derived from
    the record under test except through the frozen references below.
    """
    span = float(x[fit["end"]] - x[fit["start"]])
    g1 = bool(abs(span - GATE_FAR_SPAN_M) <= 1e-15)

    beta_far = float(fit["beta"])
    alpha_far = float(fit["alpha"])
    g2 = bool(round(beta_far, GATE_DIGITS) == GATE_BETA_FAR
              and round(alpha_far, GATE_DIGITS) == GATE_ALPHA_FAR)

    idx = np.rint(np.asarray(x, dtype=float) / float(c["cell"])).astype(int)
    vb = c["variant_box"] if isinstance(c.get("variant_box"), dict) else {}
    if vb:
        n_box = int(vb.get("n_stations", N_EXPECT))
        first = int(vb.get("x_first", c["x_first"]))
        axis_src = "variant_box x_first/n_stations"
    else:
        n_box = N_EXPECT
        first = GATE_MANIFEST_X_FIRST
        axis_src = "manifest axis %d + arange(%d)" % (GATE_MANIFEST_X_FIRST,
                                                       N_EXPECT)
    want = first + np.arange(n_box, dtype=int)
    g3 = bool(want.size == idx.size and np.array_equal(idx, want))
    if vb:
        if "x_last" in vb:
            g3 = bool(g3 and int(vb["x_last"]) == int(want[-1]))
        if "stations" in vb and "station_cells" in vb:
            g3 = bool(g3 and list(vb["stations"]) == list(vb["station_cells"]))

    got_sha = "" if expect_sha256 is None else str(expect_sha256).strip().lower()
    g4 = bool(got_sha == GATE_SHA256_PRIMARY)

    sn = dict(LAST_SELFTEST_NUMBERS)
    # v2.1: S6b joins gate 5, so a failing S6b voids the run as well.
    flags = [sn.get(k) for k in ("gate_s0", "gate_s2a", "gate_s2b",
                                 "gate_s6", "gate_s6b")]
    g5 = bool(all(f == "PASS" for f in flags))

    return dict(all_pass=bool(g1 and g2 and g3 and g4 and g5),
                gate1_far_window_span=dict(
                    ok=g1, span_m=span, want_m=GATE_FAR_SPAN_M,
                    n_stations=int(fit["end"] - fit["start"] + 1)),
                gate2_far_fit=dict(
                    ok=g2, beta_far=beta_far, alpha_far=alpha_far,
                    want_beta_far=GATE_BETA_FAR, want_alpha_far=GATE_ALPHA_FAR,
                    digits=GATE_DIGITS),
                gate3_axis=dict(
                    ok=g3, first_index=int(idx[0]), last_index=int(idx[-1]),
                    want_first_index=int(want[0]),
                    want_last_index=int(want[-1]), axis_source=axis_src),
                gate4_sha256=dict(ok=g4, sha256=got_sha,
                                  want_sha256=GATE_SHA256_PRIMARY),
                gate5_selftest=dict(ok=g5, s0=flags[0], s2a=flags[1],
                                    s2b=flags[2], s6=flags[3],
                                    s6b=flags[4],
                                    script_sha256=sn.get("script_sha256")))


def run(capture_path, expect_sha256, sensitivity_floor, sigma_far, a_near,
        kappa_noise, n_draws=1000, verbose=True, command=None):
    """Analyse one capture and return a receipt dict.  No files are written.

    The four scalars are REQUIRED and have no defaults: sensitivity_floor is
    the selftest SENSITIVITY_FLOOR_PPM as an amplitude FRACTION
    (ppm * 1e-6), and sigma_far / a_near / kappa_noise parameterise the null
    ensemble's near-port noise model.  None of them may be derived from the
    record being tested - that would be tuning the threshold to the answer.

    command is the invocation recorded in the receipt (section 16 / rule 23);
    it is a string for provenance only and decides nothing here.
    """
    if (sensitivity_floor is None or sigma_far is None or a_near is None
            or kappa_noise is None):
        raise SystemExit(
            "run: sensitivity_floor, sigma_far, a_near and kappa_noise are all "
            "REQUIRED (got %r, %r, %r, %r).  They come from the selftest and "
            "from the noise model, never from the record under test."
            % (sensitivity_floor, sigma_far, a_near, kappa_noise))

    if verbose:
        _hr("CAPTURE %s" % capture_path)
    c = load_capture(capture_path, expect_sha256)
    x = x_axis(N_EXPECT, c["x_first"], c["cell"])
    fit = fit_model(x, c["v"], None, c["nx"], c["n_pml"])
    u = fractional_residual(x, c["v"], fit["beta"], fit["alpha"], fit["logA"],
                            fit["phi0"])

    k = 2.0 * fit["beta"]
    jl = joint_line(x, u, k)
    if not jl["ok"] and verbose:
        print("  (b) joint fit FAILED: %s" % jl["why"])
    ne = null_ensemble(x, k, n_draws, sigma_far, a_near, kappa_noise,
                       seed=NULL_SEED,
                       obs=(jl["gamma_abs"] if jl["ok"] else None))
    res = dict(gamma_abs=jl["gamma_abs"], sigma_gamma=jl["sigma_gamma"],
               p=ne["p"], sensitivity_floor=float(sensitivity_floor),
               kappa_at_boundary=bool(jl["kappa_at_boundary"]),
               kappa_grid_edge=jl["kappa_grid_edge"],
               kappa_bracket=jl["kappa_bracket"],
               kappa_at_grid_min_index=bool(jl["kappa_at_grid_min_index"]))
    verdict = decide_b(res)
    conc = concentration(x, u)
    bing = bin_reproduction_gate(conc["bins"], u)
    disc = discrepancy_recompute(fit)
    gates = reproduction_gates(c, x, fit, expect_sha256)
    # Section 15 gates are PRIMARY-scoped: gate 4 pins the primary capture's
    # sha256, so this block reproduces the primary record and nothing else.
    # all_pass is therefore scoped too - it means "all five pass for the
    # primary capture", never a verdict on another capture.
    gates["applies_to_this_capture"] = bool(
        str(expect_sha256 if expect_sha256 is not None else "").strip().lower()
        == GATE_SHA256_PRIMARY)
    gates["scope"] = ("primary capture only - section 15 gates reproduce the "
                      "primary record")
    selftest_numbers = dict(LAST_SELFTEST_NUMBERS)
    selftest_numbers["gates"] = gates

    if verbose:
        print("  station axis : %.6f .. %.6f mm, %d stations, step %.7f mm"
              % (x[0] * 1e3, x[-1] * 1e3, x.size, (x[1] - x[0]) * 1e3))
        print("  far window   : station idx %d..%d (%d stations), cutoff %d"
              % (fit["start"], fit["end"], fit["n"], fit["cutoff"]))
        print("  beta_far     : %.12f rad/m   alpha_far %.12f 1/m   logA %.6f"
              % (fit["beta"], fit["alpha"], fit["logA"]))
        print("  fit residual : rms(log) %.3e   rms(phase) %.6f deg"
              % (fit["rms_log"], fit["rms_phase_deg"]))
        print("  npz globals  : study_beta %.12f   study_f0 %.6f Hz   "
              "eps_eff %.9f" % (c["study_beta"], c["study_f0"],
                                c["study_eps_eff"]))
        print("  (a) bins     : %-22s %5s %12s %12s"
              % ("[lo, hi] m", "n", "mean|u|", "median|u|"))
        for b in conc["bins"]:
            print("                 [%.4f, %.4f]  %5d %12.4e %12.4e"
                  % (b["lo"], b["hi"], b["n"], b["mean"], b["median"]))
        print("  (a) Q        : %.4f   (hold >= %.1f, fail < %.1f)  %s"
              % (conc["Q"], Q_HOLD, Q_FAIL, conc["Q_reason"]))
        print("  (a) decay    : %s"
              % ("%.6f m" % conc["decay_length_m"] if conc["decay_length_m"]
                 else "null - %s" % conc["decay_reason"]))
        print("  (b) joint    : Gamma+ %.6e   Gamma- %.6e   kappa_hat %.4f 1/m"
              % (jl["gamma_abs"] if jl["gamma_abs"] is not None else float("nan"),
                 jl["amp_neg"] if jl["amp_neg"] is not None else float("nan"),
                 jl["kappa_hat"] if jl["kappa_hat"] is not None else float("nan")))
        print("  (b) kappa    : bracket [%s, %s] 1/m   at_boundary %s   "
              "grid_edge %s   at_grid_min_index %s"
              % ("None" if jl["kappa_bracket"] is None
                 else "%.6f" % jl["kappa_bracket"][0],
                 "None" if jl["kappa_bracket"] is None
                 else "%.6f" % jl["kappa_bracket"][1],
                 "YES" if jl["kappa_at_boundary"] else "no",
                 "None" if jl["kappa_grid_edge"] is None
                 else "%.6f" % jl["kappa_grid_edge"],
                 "YES" if jl["kappa_at_grid_min_index"] else "no"))
        print("  (b) errors   : sigma_gamma %.6e   rms(resid) %.6e   "
              "rms(resid, one term) %.6e"
              % (jl["sigma_gamma"] if jl["sigma_gamma"] is not None
                 else float("nan"),
                 jl["rms_resid"] if jl["rms_resid"] is not None
                 else float("nan"),
                 jl["rms_resid_one_term"] if jl["rms_resid_one_term"] is not None
                 else float("nan")))
        print("  (b) null     : n_draws %d   seed %d   p %s   p99 %.6e   "
              "median %.6e   p_at_max %.4f"
              % (ne["n_draws"], ne["seed"],
                 "None" if ne["p"] is None else "%.4f" % ne["p"],
                 ne["p99"], ne["median"],
                 ne["p_at_ensemble_max"] if ne["p_at_ensemble_max"] is not None
                 else float("nan")))
        print("  (b) floor    : sensitivity_floor %.6e (amplitude fraction = "
              "%.6f ppm)"
              % (float(sensitivity_floor), float(sensitivity_floor) * 1e6))
        print("  (b) verdict  : %s" % verdict["name"])
        print("      %s" % verdict["why"])
        print("  discrepancy  : beta_whole %.12f   beta_far %.12f rad/m"
              % (disc["beta_whole"], disc["beta_far"]))
        print("                 ppm_vs_far %.4f   ppm_vs_whole %.4f   "
              "T_RELEVANCE_ppm %.4f   (ledger bar, NOT edited to match)"
              % (disc["ppm_vs_far"], disc["ppm_vs_whole"],
                 disc["T_RELEVANCE_ppm"]))
        if gates["applies_to_this_capture"]:
            print("  gates        : 1 far-span %s  2 far-fit %s  3 axis %s  "
                  "4 sha256 %s  5 selftest %s   -> %s"
                  % ("PASS" if gates["gate1_far_window_span"]["ok"] else "FAIL",
                     "PASS" if gates["gate2_far_fit"]["ok"] else "FAIL",
                     "PASS" if gates["gate3_axis"]["ok"] else "FAIL",
                     "PASS" if gates["gate4_sha256"]["ok"] else "FAIL",
                     "PASS" if gates["gate5_selftest"]["ok"] else "FAIL",
                     "ALL PASS" if gates["all_pass"] else "RUN VOID"))
        else:
            print("  gates        : NOT APPLICABLE - section 15 gates are "
                  "primary-scoped (gate 4 pins the primary sha256)")
        print("  bins repro   : near %.6e vs ref %.6e (ratio %.4f) %s   "
              "far %.6e vs ref %.6e (ratio %.4f) %s   band %.2fx -> %s"
              "   [report only, no decision]"
              % (bing["near_bin_mean_abs_u"], bing["near_ref"],
                 bing["near_ratio"], "IN" if bing["near_ok"] else "OUT",
                 bing["far_bin_mean_abs_u"], bing["far_ref"],
                 bing["far_ratio"], "IN" if bing["far_ok"] else "OUT",
                 bing["band_factor"], "IN BAND" if bing["ok"] else "OUT OF BAND"))
        print("  far-window   : rms|u| %.6e vs c6 ref %.6e (ref/meas %.4f)   "
              "[like-for-like diagnostic, NOT a gate]"
              % (bing["far_window_rms_abs_u"], bing["far_window_rms_ref"],
                 bing["far_window_rms_ratio"]))

    # Section 16 / rule 23 provenance.  The floors come from
    # LAST_SELFTEST_NUMBERS, which is only populated by an in-process
    # selftest (the canonical invocation is --selftest --run ...); a
    # --run-only process must say so explicitly rather than repeat a literal.
    _label = os.path.splitext(os.path.basename(capture_path))[0]
    _command = command or "python3 tools/host/c9/spatial_2beta.py"
    _selftest_block = dict(
        script_sha256=_sha256_file(os.path.abspath(__file__)),
        LEAKAGE_FLOOR_JOINT_PPM=selftest_numbers.get(
            "LEAKAGE_FLOOR_JOINT_PPM", "NOT_MEASURED_IN_THIS_PROCESS"),
        SENSITIVITY_FLOOR_PPM=selftest_numbers.get(
            "SENSITIVITY_FLOOR_PPM", "NOT_MEASURED_IN_THIS_PROCESS"),
        gates=gates)
    _inputs = [dict(path=capture_path,
                    sha256=(None if expect_sha256 is None
                            else str(expect_sha256).strip().lower()))]
    _timestamp_utc = datetime.datetime.now(
        datetime.timezone.utc).replace(microsecond=0).isoformat().replace(
            "+00:00", "Z")

    return dict(capture_path=capture_path, sha256=expect_sha256,
                cell=c["cell"], x_first=c["x_first"],
                cell_source=c["cell_source"],
                x_first_source=c["x_first_source"],
                beta_far=fit["beta"], alpha_far=fit["alpha"], logA=fit["logA"],
                far_start=fit["start"], far_end=fit["end"],
                rms_log=fit["rms_log"], rms_phase_deg=fit["rms_phase_deg"],
                gamma_abs=jl["gamma_abs"], gamma_neg=jl["amp_neg"],
                kappa_hat=jl["kappa_hat"], sigma_gamma=jl["sigma_gamma"],
                kappa_at_boundary=bool(jl["kappa_at_boundary"]),
                kappa_grid_edge=jl["kappa_grid_edge"],
                kappa_bracket=jl["kappa_bracket"],
                kappa_at_grid_min_index=bool(jl["kappa_at_grid_min_index"]),
                joint_ok=bool(jl["ok"]), joint_why=jl["why"],
                rms_resid_joint=jl["rms_resid"],
                rms_resid_one_term=jl["rms_resid_one_term"],
                c_ev_re=jl["c_ev_re"], c_ev_im=jl["c_ev_im"],
                p=ne["p"], p99_null=ne["p99"], null_median=ne["median"],
                p_at_ensemble_max=ne["p_at_ensemble_max"],
                n_draws=ne["n_draws"], null_seed=ne["seed"],
                null_sigma_far=float(sigma_far), null_a_near=float(a_near),
                null_kappa_noise=float(kappa_noise),
                sensitivity_floor=float(sensitivity_floor),
                b_outcome=verdict["name"], b_bound=verdict["bound"],
                b_reason=verdict["why"],
                gamma_abs_boundary_only=verdict.get("gamma_abs_boundary_only"),
                sigma_gamma_boundary_only=verdict.get(
                    "sigma_gamma_boundary_only"),
                q_ratio=conc["Q"],
                decay_length_m=conc["decay_length_m"],
                decay_reason=conc["decay_reason"],
                bins=conc["bins"],
                discrepancy_recompute=disc,
                selftest_numbers=selftest_numbers,
                selftest_warnings=list(LAST_SELFTEST_WARNINGS),
                reproduction_gate=gates,
                selftest=_selftest_block,
                bin_reproduction=bing,
                check_id=CHECK_ID,
                check_version=CHECK_VERSION,
                inputs=_inputs,
                command=_command,
                code_revision=_sha256_file(os.path.abspath(__file__)),
                outcome=verdict["name"],
                output_path=os.path.join("evidence", "p1_spatial_2beta",
                                         _label),
                timestamp_utc=_timestamp_utc)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Pre-registered spatial 2*beta residual test for C9 "
                    "captures.")
    ap.add_argument("--selftest", action="store_true",
                    help="synthetic tests only; opens no capture file")
    ap.add_argument("--run", metavar="NPZ", default=None,
                    help="analyse one capture (needs --sha256 and the four "
                         "noise/threshold scalars)")
    ap.add_argument("--sha256", default=None,
                    help="expected sha256 of the capture file bytes")
    ap.add_argument("--sensitivity-floor", dest="sensitivity_floor",
                    type=float, default=None, metavar="X",
                    help="REQUIRED for --run: selftest SENSITIVITY_FLOOR_PPM "
                         "* 1e-6, as an amplitude fraction")
    ap.add_argument("--sigma-far", dest="sigma_far", type=float, default=None,
                    metavar="X",
                    help="REQUIRED for --run: far-window noise amplitude "
                         "(null_ensemble sigma_far)")
    ap.add_argument("--a-near", dest="a_near", type=float, default=None,
                    metavar="X",
                    help="REQUIRED for --run: near-port noise amplitude "
                         "(null_ensemble a_near)")
    ap.add_argument("--kappa-noise", dest="kappa_noise", type=float,
                    default=None, metavar="X",
                    help="REQUIRED for --run: near-port noise decay in 1/m "
                         "(null_ensemble kappa_noise)")
    ap.add_argument("--n-draws", dest="n_draws", type=int, default=1000,
                    metavar="N", help="null_ensemble draw count (default 1000)")
    args = ap.parse_args(argv)

    if args.selftest:
        rc, warns, num = selftest()
        globals()["LAST_SELFTEST_WARNINGS"] = warns
        globals()["LAST_SELFTEST_NUMBERS"] = num
        # --selftest alone exits here; --selftest --run falls through so that
        # gate 5 (selftest PASS agreement) is populated by the same process.
        if args.run is None:
            return rc
        if rc != 0:
            print("  selftest rc %d: gate 5 will record FAIL." % rc)

    if args.run:
        missing = [name for name in ("sha256", "sensitivity_floor", "sigma_far",
                                     "a_near", "kappa_noise")
                   if getattr(args, name) is None]
        if missing:
            ap.error("--run requires --sha256 HEX plus all four noise/threshold "
                     "scalars; missing: %s"
                     % ", ".join("--" + m.replace("_", "-") for m in missing))
        _argv = list(sys.argv[1:]) if argv is None else list(argv)
        _cmd = ("python3 tools/host/c9/spatial_2beta.py"
                + ((" " + " ".join(_argv)) if _argv else ""))
        receipt = run(args.run, args.sha256, args.sensitivity_floor,
                      args.sigma_far, args.a_near, args.kappa_noise,
                      args.n_draws, command=_cmd)
        print("")
        print("RECEIPT")
        print(json.dumps(receipt, indent=2, default=str))
        return 0

    ap.error("nothing to do: use --selftest or --run NPZ --sha256 HEX")


if __name__ == "__main__":
    sys.exit(main())
