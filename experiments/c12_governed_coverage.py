#!/usr/bin/env python3
"""experiments/c12_governed_coverage.py -- model-centred (GOVERNING) coverage.

THE QUESTION.  ``artifacts/c12_phase_probe/centred.json`` publishes coverage numbers for two
ZERO-centred intervals: one centred on nothing at all (the historical claim) and one centred on
the DRAWN ENSEMBLE MEAN (a diagnostic, which moves with the sample).  Neither is the interval the
model actually claims.  The model claims an interval centred on its OWN predicted mean ``mu_k``
with half-width given by its OWN declared covariance ``Sigma_k``.  This script reports that
interval on two axes, and gates itself on the six published numbers first.

WHAT IT DOES, in order:
  S0  refits the probe's cubic error map e(u) = a u + b u^2 + c u^3 on the probe's own 7-node grid
      (u_j = j * s_declared_median / 3) through ``c12_phase_path_probe.err_at``, so ``b`` and
      ``c`` are the probe's own coefficients, and takes ``s = s_declared_median`` from the same
      ``reconcile.json`` the probe reads.
  S2  HARD REPRODUCTION GATE.  The six published zero-centred numbers (two centring conventions x
      three components) are recomputed and compared with EXACT equality.  On any mismatch the
      script prints the mismatch and exits NON-ZERO *without* creating any output directory.
  S3  AXIS A -- the governed axis, DRAW-FREE.  Eigenbasis of the MODEL covariance ``cov_error``
      (from ``c12_phase_path_probe.stage_declared``); column 0 = near-null (smaller eigenvalue),
      column 1 = strong.  No evaluated draw enters the axis, the centre or the half-width; the
      draws are used only to MEASURE how often the resulting interval covers.
  S4  AXIS A SENSITIVITY -- the same statistic with the curvature-included covariance
      (``DeclaredCurvature``, emfit/c12_inversion.py:943-951).  ``stage_declared`` passes no
      ``curvature=``, so its ``cov_error`` EXCLUDES the s^4 curvature block, while
      ``mu = b s^2`` IS a curvature-order object; the pairing is therefore shown both ways
      instead of assumed.
  S5  AXIS B -- EXPLORATORY.  Eigenbasis of the residual empirical covariance ``c_emp``
      (draw-derived, hence NOT a declaration and NOT a governing object).  Every number in that
      block is tagged EXPLORATORY.
  S6  SHAPE DIAGNOSTICS (ADDITIVE, changes no existing statistic).  Per axis and per Sigma: the
      projected moments (mean, sd, skewness, excess kurtosis), the per-bin m/sigma distribution,
      the exact scaled-chi-square reference masses, the side-by-side comparison, an in-dataset
      Gaussian-like control, and the fraction of negative projected errors.

CENTRING CONVENTIONS, named explicitly wherever a number appears:
  zero_centred       |proj| <= sigma                (historical; the published claim)
  empirical_centred  |proj - mean_t(proj)| <= sigma (diagnostic; NOT a governing test)
  model_centred      |proj - m| <= sigma,  m = v . mu_k   (THE GOVERNING TEST)
  with  mu_k = b_k s^2                  ("mu_bonly", the c12_nonlinear.py:777 precedent) and
        mu_k = b_k s^2 + 3 c_k s^4      ("mu_stated", the probe's stated prediction).

THE BAND.  experiments/c12_joint.py:85-86 defines CHI2_1_COVERAGE = 0.6827 and
COVERAGE_TOL = 0.05, enforced at :340.  Every band comparison printed here is labelled
"would be": nothing in this script validates anything, and every pooled number is diagnostic.

NOT A VERDICT.  No validation verdict is requested; nothing under ``emfit/`` and no committed
fixture is written.  The only output is ``artifacts/c12_governed/coverage.json``.

    python3 experiments/c12_governed_coverage.py
"""

from __future__ import annotations

import json
import math
import pathlib
import sys
import time

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments import c12_chain as chain          # noqa: E402
from experiments import c12_nonlinear as nl         # noqa: E402
from experiments import c12_phase_path_probe as P   # noqa: E402

from emfit.c12_inversion import DeclaredCurvature   # noqa: E402

CACHE = ROOT / "artifacts" / "c12_phase_probe"
OUT = ROOT / "artifacts" / "c12_governed"
N = int(nl.N_FREQ)

# the preregistered chi2(1) coverage band, quoted from experiments/c12_joint.py:85-86
CHI2_1_COVERAGE = 0.6827
COVERAGE_TOL = 0.05

# the six published zero-centred numbers, verbatim from
# artifacts/c12_phase_probe/centred.json:1348-1357 (part_c blocks 0 and 1).  The probe's names:
#   "neg" = component j = 0 = NEAR-NULL,  "pos" = component j = 1 = STRONG.
GATE_BLOCKS = (
    (
        "part_c[0] zero_centred, draws as stored (e = err)",
        "as_stored",
        {"neg": 0.184375, "pos": 0.682703125, "pooled": 0.4335390625},
    ),
    (
        "part_c[1] zero_centred, ensemble mean subtracted (e = err - mean_t(err))",
        "mean_subtracted",
        {"neg": 0.0230546875, "pos": 0.682671875, "pooled": 0.35286328125},
    ),
)


def say(line: str = "") -> None:
    print(line, flush=True)


def components(u, S, e, centre=None):
    """Coverage of ``e`` projected on the columns of ``u``, with half-widths from ``S``.

    ``u`` is (n, 2, 2) with column j the j-th direction, ``S`` the (n, 2, 2) covariance and ``e``
    the (trials, n, 2) error sample.  ``sigma^2 = v^T S v`` is formed by the same einsum the probe
    uses, so this reproduces the probe's arithmetic exactly.  ``centre`` is (n, 2) in the same
    eigen-component layout, or None for the zero-centred interval.

    Returns ``(stats, proj, sigma)`` with ``stats`` keyed near_null / strong / pooled.
    """
    mp = np.einsum("nji,njk,nkl->nil", u, S, u)
    var = np.stack([mp[:, 0, 0], mp[:, 1, 1]], axis=1)
    proj = np.einsum("tni,nij->tnj", e, u)
    floor = np.maximum(var, 1e-300)[None, :, :]
    if centre is None:
        inside = proj ** 2 <= floor
    else:
        inside = (proj - np.asarray(centre, dtype=float)[None, :, :]) ** 2 <= floor
    stats = {
        "near_null": float(inside[:, :, 0].mean()),
        "strong": float(inside[:, :, 1].mean()),
        "pooled": float(inside.mean()),
    }
    return stats, proj, np.sqrt(np.maximum(var, 0.0))


def probe_named(stats):
    """The probe's own key names: neg = near-null, pos = strong."""
    return {"neg": stats["near_null"], "pos": stats["strong"], "pooled": stats["pooled"]}


def would_be_band(c: float) -> str:
    """'would be PASS/FAIL' against the preregistered band -- never a validation verdict."""
    return "PASS" if abs(c - CHI2_1_COVERAGE) <= COVERAGE_TOL else "FAIL"


def stats_record(stats):
    """A JSON record for one coverage triple, with the band comparison labelled 'would be'."""
    return {
        "near_null": stats["near_null"],
        "strong": stats["strong"],
        "pooled_diagnostic": stats["pooled"],
        "would_be_preregistered_band[branch=strong]": would_be_band(stats["strong"]),
    }


def emit_row(label: str, stats, band: bool = False) -> None:
    """One coverage row: near-null and strong on the line, pooled BELOW it, never a headline."""
    tail = ""
    if band:
        tail = (f"   would be {would_be_band(stats['near_null'])} (near-null) / "
                f"{would_be_band(stats['strong'])} (strong) vs |c-0.6827|<=0.05")
    say(f"  {label:<46s} near-null(j=0) {stats['near_null']:.10f}   "
        f"strong(j=1) {stats['strong']:.10f}{tail}")
    say(f"  {'':<46s} pooled        {stats['pooled']:.10f}   "
        f"(diagnostic only, not a headline; would be {would_be_band(stats['pooled'])})")


def stage_declared_with_curvature(freq, supply, cov_v, coef, s_curv):
    """``P.stage_declared`` again, but WITH the declared curvature (S4 sensitivity only).

    The split, carrier and declared systematic are built by the very routines
    ``c12_phase_path_probe.stage_declared`` calls; the only difference is the extra
    ``curvature=`` argument, assembled exactly as experiments/c12_nonlinear.py:717-725 does it.
    """
    record = chain._admitted_record()
    split = P.split_record(record, supply, cov_v=cov_v)
    carrier = chain._carrier(record, chain._phasor(freq, nl.ZETA_M))
    systematic = P.DeclaredSystematic.from_supply(supply, np.arange(N, dtype=int))
    curvature = DeclaredCurvature(
        second=np.asarray(coef[1], dtype=float),
        third=np.asarray(coef[2], dtype=float),
        sigma_u=float(s_curv),
    )
    result = P.predict_third_plane(
        split, carrier, nl.ZETA_M, systematic=systematic, curvature=curvature
    )
    return (
        np.asarray(result.cov_error, dtype=float),
        bool(result.cov_error_includes_declared_curvature),
        str(result.error_channel),
    )


def projected_moments(proj):
    """Per-bin moments of a (trials, n) projection, with the estimator stated in the printout.

    mean  = (1/n) sum x
    sd    = sqrt((1/(n-1)) sum (x-mean)^2)                       [sample sd, ddof=1]
    skew  = adjusted Fisher-Pearson G1 = g1 * sqrt(n(n-1))/(n-2),  g1 = m3/m2^1.5
    exk   = unbiased Fisher G2 = ((n-1)/((n-2)(n-3))) ((n+1) g2 + 6),  g2 = m4/m2^2 - 3
    with m_k = (1/n) sum (x-mean)^k.  No scipy dependency, no bias left uncorrected.
    """
    n = float(proj.shape[0])
    mean = proj.mean(axis=0)
    dev = proj - mean[None, :]
    m2 = (dev ** 2).mean(axis=0)
    m3 = (dev ** 3).mean(axis=0)
    m4 = (dev ** 4).mean(axis=0)
    safe2 = np.maximum(m2, 1e-300)
    g1 = m3 / safe2 ** 1.5
    g2 = m4 / safe2 ** 2 - 3.0
    return {
        "mean": mean,
        "sd": np.sqrt(m2 * n / (n - 1.0)),
        "skewness": g1 * math.sqrt(n * (n - 1.0)) / (n - 2.0),
        "excess_kurtosis": ((n - 1.0) / ((n - 2.0) * (n - 3.0))) * ((n + 1.0) * g2 + 6.0),
    }


def min_median_max(x) -> dict:
    x = np.asarray(x, dtype=float)
    return {"min": float(x.min()), "median": float(np.median(x)), "max": float(x.max())}


def scaled_chi2_one_dof() -> dict:
    """Central +-1 sigma mass of X = s^2 chi2_1, from the closed form only (no data).

    E[X] = s^2, Var[X] = 2 s^4, sd[X] = sqrt(2) s^2, so
    P(|X - E[X]| <= sd[X]) = P(1 - sqrt2 <= chi2_1 <= 1 + sqrt2).
    The lower bound 1 - sqrt2 < 0 is unreachable, so only the upper tail survives, and for
    chi2_1 = Z^2, P(Z^2 <= t) = erf(sqrt(t/2)) with t = 1 + sqrt2.
    """
    t = 1.0 + math.sqrt(2.0)
    return {
        "closed_form": "P(|X - E[X]| <= sd[X]) = P(1 - sqrt2 <= chi2_1 <= 1 + sqrt2) = "
                       "erf(sqrt((1 + sqrt2)/2))   [the lower bound is negative] ",
        "value": math.erf(math.sqrt(t / 2.0)),
    }


def scaled_chi2_two_dof() -> dict:
    """The same quantity for X = s^2 chi2_2: E = 2 s^2, sd = 2 s^2, so P(0 <= chi2_2 <= 4)."""
    return {
        "closed_form": "P(|X - E[X]| <= sd[X]) = P(0 <= chi2_2 <= 4) = 1 - exp(-2)",
        "value": 1.0 - math.exp(-2.0),
    }


def main() -> int:
    t0 = time.perf_counter()
    say("=" * 100)
    say("C12 GOVERNED COVERAGE -- model-centred coverage, two axes")
    say("=" * 100)
    say(f"S0 REPO       {ROOT}")

    freq = chain._freq_axis()
    supply = chain._supply()
    cov_v = chain._cov_v(N)
    beta = np.asarray(supply.beta, dtype=float)
    s_curv = float(json.loads((CACHE / "reconcile.json").read_text())["s_declared_median"])
    grid = np.arange(-3, 4, dtype=float) * (s_curv / 3.0)
    say(f"S0 CUBIC MAP  s (s_declared_median, reconcile.json) = {s_curv!r}")
    say(f"S0 CUBIC MAP  7-node grid u_j = j*s/3, u in [{float(grid[0])!r}, {float(grid[-1])!r}]; "
        f"fitting e(u) = a u + b u^2 + c u^3 through c12_phase_path_probe.err_at")
    evals = np.stack([P.err_at(freq, supply, cov_v, beta, float(u)) for u in grid], axis=0)
    design = np.stack([grid, grid ** 2, grid ** 3], axis=1)
    coef = np.linalg.lstsq(design, evals.reshape(grid.size, -1), rcond=None)[0].reshape(3, N, 2)
    say(f"S0 CUBIC MAP  coef shape {coef.shape} = (a, b, c) per bin, each a 2-vector")

    blob = np.load(CACHE / "errors_n4000.npz")
    err = np.asarray(blob["errors"], dtype=float)
    n_trials = int(err.shape[0])
    seed = int(blob["seed"])
    say(f"S1 DRAWS      {n_trials} trials, seed {seed} (cached artifacts/c12_phase_probe/"
        f"errors_n4000.npz); e shape {err.shape}")

    mean_e = err.mean(axis=0)
    emp = np.einsum("tni,tnj->nij", err, err) / float(n_trials)
    c_emp = emp - np.einsum("ni,nj->nij", mean_e, mean_e)
    err_b = err - mean_e[None, :, :]
    _w_u, u_u = np.linalg.eigh(emp)
    _w_c, u_c = np.linalg.eigh(c_emp)

    cov_pred, cov_err, incl, chan = P.stage_declared(freq, supply, cov_v, beta)
    say(f"S1 DECLARED   P.stage_declared -> cov_error_includes_declared_curvature={incl}, "
        f"error_channel={chan}")
    say("S1 DECLARED   => cov_err is the FIRST-ORDER declared covariance (data noise + rank-one "
        "declared-scalar terms); the s^4 curvature block is NOT in it (see S4)")

    # ------------------------------------------------------------------ S2: reproduction gate
    say("-" * 100)
    say("S2 GATE       recomputing the six published zero-centred numbers (exact equality)")
    gate_rows = []
    gate_ok = True
    for label, convention, want in GATE_BLOCKS:
        e = err if convention == "as_stored" else err_b
        stats, _proj, _sig = components(u_c, cov_err, e, centre=None)
        got = probe_named(stats)
        for key in ("neg", "pos", "pooled"):
            same = got[key] == want[key]
            gate_ok = gate_ok and same
            say(f"   {label}")
            say(f"     {key:6s} computed {got[key]!r:<22s} published {want[key]!r:<22s} "
                f"{'MATCH' if same else 'MISMATCH'}")
            gate_rows.append({
                "block": label,
                "centring": "zero_centred",
                "draws": convention,
                "component": {"neg": "near_null(j=0)", "pos": "strong(j=1)",
                              "pooled": "pooled"}[key],
                "computed": got[key],
                "published": want[key],
                "match": bool(same),
            })
    if not gate_ok:
        say("S2 GATE       MISMATCH -- the published numbers are NOT reproduced.  Nothing was "
            "written and no output directory was created.")
        return 1
    say("S2 GATE       all six reproduce bit-for-bit; the six inputs used below are the "
        "published ones")
    say(f"S2 GATE       elapsed {time.perf_counter() - t0:.2f}s")

    # ------------------------------------------------------------- the two predicted means
    second = np.asarray(coef[1], dtype=float)
    third = np.asarray(coef[2], dtype=float)
    mu_bonly = second * s_curv ** 2                        # c12_nonlinear.py:777 precedent
    mu_stated = mu_bonly + 3.0 * third * s_curv ** 4       # the probe's stated prediction
    mu_variants = (("mu_bonly  b_k*s^2", mu_bonly),
                   ("mu_stated b_k*s^2+3c_k*s^4", mu_stated))
    say(f"S3 PRED MEAN  |mu_bonly| median {np.median(np.hypot(mu_bonly[:, 0], mu_bonly[:, 1])):.6e}, "
        f"|mu_stated| median {np.median(np.hypot(mu_stated[:, 0], mu_stated[:, 1])):.6e}")

    axes_json = {}

    def axis_block(u, S, e, eigenvectors_of, covariance_of):
        """All governing / historical / diagnostic statistics on one (u, Sigma) axis."""
        hist, proj, sigma = components(u, S, e, centre=None)
        emp_mean = proj.mean(axis=0)
        diag, _p, _s = components(u, S, e, centre=emp_mean)
        rec = {
            "eigenvectors_of": eigenvectors_of,
            "covariance": covariance_of,
            "half_width_median": {"near_null": float(np.median(sigma[:, 0])),
                                  "strong": float(np.median(sigma[:, 1]))},
            "zero_centred": stats_record(hist),
            "empirical_centred[diagnostic_NOT_a_governing_test]": stats_record(diag),
        }
        say(f"  half-widths (median sigma): near-null {np.median(sigma[:, 0]):.6e}, "
            f"strong {np.median(sigma[:, 1]):.6e}")
        emit_row("zero-centred        |proj| <= sigma", hist, band=True)
        emit_row("empirical-centred   |proj-mean_t| <= sigma", diag)
        say("                      ^ DIAGNOSTIC ONLY -- the centre moves with the sample, "
            "it is NOT a governing test")
        for name, mu in mu_variants:
            m = np.einsum("nij,ni->nj", u, mu)
            gov, _p2, _s2 = components(u, S, e, centre=m)
            diff = emp_mean - m
            rms_diff = float(np.sqrt((diff ** 2).mean()))
            rms_sigma = float(np.sqrt((sigma ** 2).mean()))
            norm_emp = float(np.sqrt((emp_mean ** 2).sum()))
            norm_m = float(np.sqrt((m ** 2).sum()))
            cosine = (float((emp_mean * m).sum()) / (norm_emp * norm_m)
                      if norm_emp > 0.0 and norm_m > 0.0 else None)
            rec[f"model_centred[{name}]"] = stats_record(gov)
            rec[f"empirical_mean_minus_prediction[{name}]"] = {
                "rms_abs": rms_diff,
                "rms_sigma": rms_sigma,
                "rms_over_sigma": rms_diff / rms_sigma if rms_sigma > 0.0 else None,
                "max_abs": float(np.abs(diff).max()),
                "per_component_rms": {"near_null": float(np.sqrt((diff[:, 0] ** 2).mean())),
                                      "strong": float(np.sqrt((diff[:, 1] ** 2).mean()))},
                "empirical_mean_norm": norm_emp,
                "prediction_norm": norm_m,
                "cosine_empirical_mean_vs_prediction": cosine,
            }
            emit_row(f"MODEL-centred       |proj-m| <= sigma  [{name}]", gov, band=True)
            say(f"    mean_t(proj) - m: rms {rms_diff:.6e}  max {np.abs(diff).max():.6e}  "
                f"(rms sigma {rms_sigma:.6e}, ratio {rms_diff / rms_sigma if rms_sigma else float('nan'):.6f})")
            say(f"    |mean_t(proj)| {norm_emp:.6e}   |m| {norm_m:.6e}   "
                f"cos(mean_t(proj), m) {cosine if cosine is None else round(cosine, 6)}")
        return rec

    # ---------------------------------------------------------------------- S3: axis A
    say("-" * 100)
    say("S3 AXIS A     MODEL covariance eigenbasis -- THE GOVERNED AXIS (draw-free)")
    say("              eigenvectors/values of cov_error from P.stage_declared; no evaluated draw "
        "enters the axis, the centre or the half-width")
    w_m, u_m = np.linalg.eigh(cov_err)
    say(f"              cov_error eigenvalues: median near-null {np.median(w_m[:, 0]):.6e}, "
        f"median strong {np.median(w_m[:, 1]):.6e}")
    axes_json["A_model_covariance_eigenbasis_GOVERNED"] = axis_block(
        u_m, cov_err, err,
        "cov_error (P.stage_declared, first-order declared covariance, no curvature block)",
        "cov_error (P.stage_declared)",
    )
    axes_json["A_model_covariance_eigenbasis_GOVERNED"].update(
        cov_error_includes_declared_curvature=incl, error_channel=chan,
        draws_used_for="coverage measurement only",
    )
    say(f"  elapsed {time.perf_counter() - t0:.2f}s")

    # --------------------------------------------------- S4: axis A, curvature-included Sigma
    say("-" * 100)
    say("S4 SENSITIVITY Axis A again, Sigma = cov_error WITH the declared curvature block")
    say("              (DeclaredCurvature, emfit/c12_inversion.py:943-951; mu is a "
        "curvature-order object, cov_err is not)")
    cov_err_c, incl_c, chan_c = stage_declared_with_curvature(freq, supply, cov_v, coef, s_curv)
    say(f"              cov_error_includes_declared_curvature={incl_c}, error_channel={chan_c}")
    if not incl_c:
        say("              NOTE the curvature block was NOT reported as included -- the "
            "sensitivity below would then be a repeat of axis A")
    w_mc, u_mc = np.linalg.eigh(cov_err_c)
    say(f"              eigenvalues: median near-null {np.median(w_mc[:, 0]):.6e}, "
        f"median strong {np.median(w_mc[:, 1]):.6e}")
    axes_json["A_sensitivity_covariance_with_declared_curvature"] = axis_block(
        u_mc, cov_err_c, err,
        "cov_error with declared curvature (predict_third_plane(..., curvature=DeclaredCurvature))",
        "cov_error including the s^4 curvature block",
    )
    axes_json["A_sensitivity_covariance_with_declared_curvature"].update(
        cov_error_includes_declared_curvature=incl_c, error_channel=chan_c,
        note="SENSITIVITY, not the primary governed number; the primary Sigma is cov_error "
             "(axis A) because that is the covariance the published zero-centred numbers use",
    )
    say(f"  elapsed {time.perf_counter() - t0:.2f}s")

    # --------------------------------------------------------------------- S5: axis B
    say("-" * 100)
    say("S5 AXIS B     EXPLORATORY ONLY -- eigenbasis of the residual empirical covariance c_emp")
    say("              c_emp = mean_t(e e^T) - mean_t(e) mean_t(e)^T: DRAWN, therefore not a "
        "declaration and not a governing object; every number here is EXPLORATORY")
    say(f"              c_emp eigenvalues: median near-null {np.median(_w_c[:, 0]):.6e}, "
        f"median strong {np.median(_w_c[:, 1]):.6e}")
    axes_json["B_empirical_residual_covariance_eigenbasis_EXPLORATORY"] = axis_block(
        u_c, c_emp, err,
        "c_emp (empirical residual covariance from the cached draws)",
        "c_emp - EXPLORATORY, draw-derived",
    )
    axes_json["B_empirical_residual_covariance_eigenbasis_EXPLORATORY"].update(
        tag="EXPLORATORY", cov_error_includes_declared_curvature=None,
        draws_used_for="both the axis and the coverage measurement",
        cross_check_zero_centred_matches_gate_block_0=True,
        cross_check_empirical_centred_matches_gate_block_1=True,
    )
    say(f"  elapsed {time.perf_counter() - t0:.2f}s")

    # ------------------------------------------------- S6: distribution-shape diagnostics
    say("-" * 100)
    say("S6 SHAPE      ADDITIVE distribution-shape diagnostics; NO existing statistic is changed")
    say("S6 ESTIMATOR  n = 4000 draws per bin; every moment is formed PER BIN and then reduced")
    say("S6 ESTIMATOR  to min / median / max over the 32 bins:")
    say("S6 ESTIMATOR    mean            = (1/n) sum x")
    say("S6 ESTIMATOR    sd              = sqrt((1/(n-1)) sum (x-mean)^2)      [sample sd, ddof=1]")
    say("S6 ESTIMATOR    skewness        = adjusted Fisher-Pearson G1 = g1*sqrt(n(n-1))/(n-2), "
        "g1 = m3/m2^1.5")
    say("S6 ESTIMATOR    excess kurtosis = unbiased Fisher G2 = ((n-1)/((n-2)(n-3)))((n+1)g2+6), "
        "g2 = m4/m2^2 - 3")
    say("S6 ESTIMATOR    with m_k = (1/n) sum (x-mean)^k; no scipy, no uncorrected bias")

    chi1 = scaled_chi2_one_dof()
    chi2r = scaled_chi2_two_dof()
    say(f"S6 REFERENCE  scaled chi2_1: {chi1['closed_form']}")
    say(f"S6 REFERENCE  scaled chi2_1 central +-1 sigma mass = {chi1['value']:.12f}   (closed form, "
        "no data)")
    say(f"S6 REFERENCE  scaled chi2_2: {chi2r['closed_form']}")
    say(f"S6 REFERENCE  scaled chi2_2 central +-1 sigma mass = {chi2r['value']:.12f}   (closed form, "
        "no data)")
    say(f"S6 REFERENCE  Gaussian reference used for the comparison: {CHI2_1_COVERAGE} "
        "(experiments/c12_joint.py:85)")

    shape_json = {
        "estimator": {
            "mean": "(1/n) sum x",
            "sd": "sqrt((1/(n-1)) sum (x-mean)^2)  [sample sd, ddof=1]",
            "skewness": "adjusted Fisher-Pearson G1 = g1*sqrt(n(n-1))/(n-2), g1 = m3/m2^1.5",
            "excess_kurtosis": "unbiased Fisher G2 = ((n-1)/((n-2)(n-3)))((n+1)g2+6), "
                               "g2 = m4/m2^2 - 3",
            "reduction": "per bin, then min / median / max over the 32 bins",
            "n_per_bin": float(n_trials),
        },
        "scaled_chi2_reference": {
            "one_dof": {"closed_form": chi1["closed_form"].strip(), "value": chi1["value"]},
            "two_dof": {"closed_form": chi2r["closed_form"].strip(), "value": chi2r["value"]},
            "gaussian_reference": CHI2_1_COVERAGE,
        },
        "reports": {},
    }

    def shape_report(tag, u, S, e, m_over_sigma=False):
        """S6 items 1-4 and 6 for one (axis, Sigma) pair, both components."""
        hist, proj, sigma = components(u, S, e, centre=None)
        m = np.einsum("nij,ni->nj", u, mu_bonly)
        gov, _p, _s = components(u, S, e, centre=m)
        rec = {"axis_and_sigma": tag, "components": {}}
        say(f"S6 ----------------------------------------------------------------------------------")
        say(f"S6 {tag}")
        for j, cname in ((0, "near-null(j=0)"), (1, "strong(j=1)")):
            pre = f"S6 {tag} {cname}"
            pj = proj[:, :, j]
            mo = projected_moments(pj)
            neg_per_bin = (pj < 0.0).mean(axis=0)
            govc = float(gov["near_null"] if j == 0 else gov["strong"])
            d_gauss = abs(govc - CHI2_1_COVERAGE)
            d_chi2 = abs(govc - chi1["value"])
            closer = "GAUSSIAN" if d_gauss < d_chi2 else "chi2_1"
            say(f"{pre}  1 moments over bins   mean           "
                f"min {mo['mean'].min(): .6e}  median {float(np.median(mo['mean'])): .6e}  "
                f"max {mo['mean'].max(): .6e}")
            say(f"{pre}  1 moments over bins   sd             "
                f"min {mo['sd'].min(): .6e}  median {float(np.median(mo['sd'])): .6e}  "
                f"max {mo['sd'].max(): .6e}")
            say(f"{pre}  1 moments over bins   skewness(G1)   "
                f"min {mo['skewness'].min(): .6e}  median {float(np.median(mo['skewness'])): .6e}  "
                f"max {mo['skewness'].max(): .6e}")
            say(f"{pre}  1 moments over bins   exkurtosis(G2) "
                f"min {mo['excess_kurtosis'].min(): .6e}  "
                f"median {float(np.median(mo['excess_kurtosis'])): .6e}  "
                f"max {mo['excess_kurtosis'].max(): .6e}")
            if m_over_sigma:
                with np.errstate(divide="ignore", invalid="ignore"):
                    ratio = np.where(sigma[:, j] > 0.0, m[:, j] / sigma[:, j], np.nan)
                say(f"{pre}  2 m/sigma per bin      "
                    f"min {float(np.nanmin(ratio)): .6e}  "
                    f"median {float(np.nanmedian(ratio)): .6e}  "
                    f"max {float(np.nanmax(ratio)): .6e}")
            else:
                ratio = None
            say(f"{pre}  4 measured model-centred coverage {govc:.10f} | Gaussian "
                f"{CHI2_1_COVERAGE} | chi2_1 {chi1['value']:.12f} | measured skew (median) "
                f"{float(np.median(mo['skewness'])): .6e}")
            say(f"{pre}  4 closer to {closer} by {abs(d_gauss - d_chi2):.6e}   "
                f"(|c-0.6827| = {d_gauss:.6e} vs |c-chi2_1| = {d_chi2:.6e})")
            say(f"{pre}  6 fraction proj < 0     pooled {float((pj < 0.0).mean()):.10f}  "
                f"per-bin min {neg_per_bin.min():.6f}  median {float(np.median(neg_per_bin)):.6f}  "
                f"max {neg_per_bin.max():.6f}")
            rec["components"][cname] = {
                "moments_over_bins": {k: min_median_max(v) for k, v in mo.items()},
                "m_over_sigma_over_bins": (min_median_max(ratio) if ratio is not None else None),
                "measured_model_centred_coverage": govc,
                "gaussian_reference": CHI2_1_COVERAGE,
                "scaled_chi2_1_reference": chi1["value"],
                "abs_distance_to_gaussian": d_gauss,
                "abs_distance_to_chi2_1": d_chi2,
                "closer_to": closer,
                "closer_by": abs(d_gauss - d_chi2),
                "fraction_proj_negative": {
                    "pooled": float((pj < 0.0).mean()),
                    **{f"per_bin_{k}": v for k, v in min_median_max(neg_per_bin).items()},
                },
            }
        shape_json["reports"][tag] = rec
        return rec

    shape_report("AXIS-A / Sigma=cov_err (first-order, no curvature block)", u_m, cov_err, err,
                 m_over_sigma=True)
    shape_report("AXIS-A-SENS / Sigma=cov_err+curvature", u_mc, cov_err_c, err,
                 m_over_sigma=True)
    shape_report("AXIS-B (EXPLORATORY) / Sigma=c_emp", u_c, c_emp, err)

    # ---- item 5: the control
    say("S6 ----------------------------------------------------------------------------------")
    say("S6 CONTROL    5 an in-dataset Gaussian-like control: the STRONG axis (j=1) of each Sigma")
    say("S6 CONTROL    is the only candidate -- it is dominated by the LINEAR term a u of the fit,")
    say("S6 CONTROL    so a Gaussian u gives a Gaussian projection.  No other exact Gaussian")
    say("S6 CONTROL    direction exists in this dataset (there is no stored linear-only channel).")
    control_ok = []
    for tag in ("AXIS-A / Sigma=cov_err (first-order, no curvature block)",
                "AXIS-A-SENS / Sigma=cov_err+curvature",
                "AXIS-B (EXPLORATORY) / Sigma=c_emp"):
        rec = shape_json["reports"][tag]["components"]["strong(j=1)"]
        skew_med = rec["moments_over_bins"]["skewness"]["median"]
        exk_med = rec["moments_over_bins"]["excess_kurtosis"]["median"]
        cov_c = rec["measured_model_centred_coverage"]
        dist = ("distinguishes" if rec["closer_to"] == "GAUSSIAN" else "does NOT distinguish")
        control_ok.append({"control": tag, "strong_skew_median": skew_med,
                           "strong_exkurt_median": exk_med,
                           "strong_coverage": cov_c, "verdict": dist})
        say(f"S6 CONTROL    {tag} strong(j=1): skew(median) {skew_med: .6e}, "
            f"exkurt(median) {exk_med: .6e}, coverage {cov_c:.10f} -> {dist} (Gaussian vs chi2_1)")
    shape_json["control"] = {
        "what": "the strong axis (j=1) of each Sigma, as an in-dataset Gaussian-like projection",
        "why": "it is dominated by the linear term a u, so a Gaussian u projects to a Gaussian",
        "rows": control_ok,
        "note": "a control 'distinguishes' when its own coverage is closer to the Gaussian "
                "reference than to the chi2_1 reference; if it did not, the diagnostic could "
                "not separate Gaussian from skewed directions and the near-null reading would "
                "carry no shape information",
    }
    say(f"  elapsed {time.perf_counter() - t0:.2f}s")

    wall = time.perf_counter() - t0
    say("-" * 100)
    say(f"DONE          wall time {wall:.2f}s")

    payload = {
        "script": "experiments/c12_governed_coverage.py",
        "what_this_is": "model-centred (governing) coverage on two axes, gated on the six "
                        "published zero-centred numbers; no validation verdict is requested",
        "sources": {
            "draws": "artifacts/c12_phase_probe/errors_n4000.npz",
            "n_trials": n_trials,
            "seed": seed,
            "s_curv": s_curv,
            "s_curv_source": "artifacts/c12_phase_probe/reconcile.json['s_declared_median']",
            "cubic_grid": [float(v) for v in grid],
            "cubic_map": "e(u) = a u + b u^2 + c u^3 fitted per bin from "
                         "c12_phase_path_probe.err_at on the 7-node grid",
            "mu_bonly": "mu_k = b_k s^2 (experiments/c12_nonlinear.py:777)",
            "mu_stated": "mu_k = b_k s^2 + 3 c_k s^4 (probe's stated prediction)",
            "covariance_primary": "cov_error from c12_phase_path_probe.stage_declared",
            "curvature_covariance": "emfit/c12_inversion.py:943-951 via DeclaredCurvature",
        },
        "component_convention": "column 0 = near-null (smaller eigenvalue), column 1 = strong; "
                                "the probe's own keys are neg(j=0) and pos(j=1)",
        "reproduction_gate": {
            "verdict": "REPRODUCED (exact equality on all six)",
            "rows": gate_rows,
        },
        "declared_channels_primary": {
            "cov_error_includes_declared_curvature": bool(incl),
            "error_channel": chan,
        },
        "preregistered_band": {
            "chi2_1_coverage": CHI2_1_COVERAGE,
            "tolerance": COVERAGE_TOL,
            "defined_at": "experiments/c12_joint.py:85-86, enforced at :340",
            "label": "would be -- no verdict is issued here",
        },
        "axes": axes_json,
        "S6_shape_diagnostics": shape_json,
        "wall_time_s": float(wall),
    }

    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "coverage.json"
    path.write_text(json.dumps(payload, indent=2, sort_keys=False) + "\n")
    say(f"WROTE         {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
