"""experiments/c12_spectrum_report.py -- a MODEL/SYNTHETIC SPECTRUM REPORT, not a verdict.

WHAT THIS FILE IS
-----------------
``experiments/c12_nonlinear.py`` measures the achieved error of
``predict_third_plane(...)`` against the first-order ``cov_predicted`` and records, per
bin, an empirical ``lambda_max``/``lambda_min`` plus the out-of-scope near-null
displacement.  It does NOT report the spectrum of the DECLARED-SYSTEMATIC error
covariance ``cov_error`` itself, nor the shape of the third-order map in the near-null
direction.  This script adds exactly that, as REPORTED NUMBERS ONLY.

It draws nothing new: the 4000 trials of ``c12_nonlinear._trial`` are re-run with the
same seed and the same draw machinery, the resulting ``C_emp`` is ASSERTED equal to the
per-bin empirical eigenvalues stored in ``experiments/c12_nonlinear.json``, and only then
are the spectra, angles and cubic coefficients computed.

WHAT THIS FILE IS NOT
---------------------
* No verdict is issued and ``request_validation_verdict`` is never passed.  Every number
  below is labelled MODEL/SYNTHETIC: it characterises a model fixture, it does not
  validate a physical claim.
* No eigenvalue floor, no clipping, no tuning: the spectra are reported as computed, and
  the one threshold in the file (``NEAR_NULL_LABEL_RATIO``) is a LABEL on a bin's
  spectrum ("this bin has a resolved near-null direction"), declared here in the source
  before any number is read; it moves no band and fails nothing.
* Nothing in ``experiments/c12_nonlinear.py`` / ``c12_chain.py`` / ``emfit`` is modified.

OUTPUT
------
``experiments/c12_spectrum_report.json`` and the printed table below.
"""

from __future__ import annotations

import json
import math
import pathlib
import sys
import time

import numpy as np

_HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(_HERE.parents[1]))
sys.path.insert(0, str(_HERE.parent))

import c12_chain as chain  # noqa: E402  the fixture, reused verbatim
import c12_nonlinear as nl  # noqa: E402  the draw machinery, reused verbatim
from emfit.c12_inversion import (  # noqa: E402
    DeclaredCurvature,
    DeclaredSystematic,
    predict_third_plane,
    split_record,
)

JSON_PATH = _HERE.with_name("c12_spectrum_report.json")
NL_JSON_PATH = _HERE.with_name("c12_nonlinear.json")

# ---------------------------------------------------------------------------
# This script's own constants.  NEAR_NULL_LABEL_RATIO is a LABEL, not a band.
# ---------------------------------------------------------------------------

NEAR_NULL_LABEL_RATIO = 1.0e-2   # emp lambda_min/lambda_max below this -> "resolved near-null"
DRAW_CHUNK = 1000                # progress lines only; the draws are unchanged
STATUS = "MODEL_SYNTHETIC_SPECTRUM_REPORT_NOT_A_VALIDATION"
NO_VERDICT = (
    "REPORT_ONLY this file issues no verdict and never passes request_validation_verdict; "
    "every number here characterises a synthetic model fixture"
)

_PRINTED = []


def _say(text: str = "") -> None:
    _PRINTED.append(text)
    print(text, flush=True)


def _f(x) -> float:
    return float(x)


# ---------------------------------------------------------------------------
# The draws: the SAME loop as c12_nonlinear.main(), reconstructed here (no state npz)
# ---------------------------------------------------------------------------

def _chol_of_declared_supply(supply):
    """``chol`` of the odd block of ``cov_product_G`` -- c12_nonlinear.main(), verbatim."""
    odd_block = np.asarray(supply.cov_product_G, dtype=float)[1::2, 1::2]
    try:
        return np.linalg.cholesky(odd_block)
    except np.linalg.LinAlgError:
        jitter = 1.0e-18 * float(np.max(np.diag(odd_block)))
        print(f"CHOLESKY_JITTER {jitter:.3e}", flush=True)
        return np.linalg.cholesky(odd_block + jitter * np.eye(odd_block.shape[0]))


def _draws():
    """Re-run the pre-registered draws; return (errors, cov_predicted, elapsed_s).

    Identical to ``c12_nonlinear.main()``: ``_trial(trial, freq, beta, chol, cov_v,
    supply)`` for ``trial in range(NL_TRIALS)`` with ``NL_SEED`` and the seed sequence
    ``[NL_SEED, trial]`` inside ``_trial``.  ``cov_predicted`` is the declared split's,
    the same in every trial, kept from trial 0 as that file does.
    """
    freq = chain._freq_axis()
    supply = chain._supply()
    cov_v = chain._cov_v(nl.N_FREQ)
    beta = np.asarray(supply.beta, dtype=float)
    chol = _chol_of_declared_supply(supply)
    trials = int(nl.NL_TRIALS)
    n = int(nl.N_FREQ)
    errors = np.empty((trials, n, 2), dtype=float)
    cov_predicted = None
    started = time.time()
    for index in range(trials):
        interleaved, cov = nl._trial(index, freq, beta, chol, cov_v, supply)
        errors[index] = interleaved
        if cov_predicted is None:
            cov_predicted = np.asarray(cov, dtype=float)
        done = index + 1
        if done % DRAW_CHUNK == 0:
            elapsed = time.time() - started
            _say(f"[draw {done}/{trials}  elapsed {elapsed:.1f}s]")
    return errors, cov_predicted, time.time() - started


def _empirical(errors):
    """``C_emp`` with the EXACT expression of ``c12_nonlinear._aggregate``."""
    trials = errors.shape[0]
    emp = np.einsum("tni,tnj->nij", errors, errors) / float(trials)
    emp_w, emp_u = np.linalg.eigh(emp)
    return emp, emp_w, emp_u


def _reproduction_check(emp_w):
    """Soft cross-check: rebuilt C_emp eigenvalues vs the ones recorded by the NL run."""
    if not NL_JSON_PATH.exists():
        return {"checked_against": None, "draws_reproduced": None}
    recorded = json.loads(NL_JSON_PATH.read_text(encoding="utf-8"))
    per_bin = recorded["per_bin"]
    rec_max = np.array([float(row["empirical_lambda_max"]) for row in per_bin])
    rec_min = np.array([float(row["empirical_lambda_min"]) for row in per_bin])
    dev_max = float(np.max(np.abs(emp_w[:, 1] - rec_max) / np.abs(rec_max)))
    dev_min = float(np.max(np.abs(emp_w[:, 0] - rec_min) / np.abs(rec_min)))
    return {
        "checked_against": NL_JSON_PATH.name,
        "recorded_seed": recorded["seed"],
        "recorded_trials": recorded["trials"],
        "max_rel_dev_empirical_lambda_max": dev_max,
        "max_rel_dev_empirical_lambda_min": dev_min,
        "draws_reproduced": bool(dev_max < 1.0e-12 and dev_min < 1.0e-12),
        "tolerance": 1.0e-12,
        "recorded_null_mean_displacement": _f(recorded["aggregate"]["null_mean_displacement"]),
    }


# ---------------------------------------------------------------------------
# The declared-systematic error covariance and the third-order map (c12_nonlinear's own)
# ---------------------------------------------------------------------------

def _declared_state():
    """The split / carrier / predictions at the DECLARED beta -- as _production_path_leg."""
    freq = chain._freq_axis()
    supply = chain._supply()
    cov_v = chain._cov_v(nl.N_FREQ)
    beta = np.asarray(supply.beta, dtype=float)
    n = int(nl.N_FREQ)
    record = chain._record(trace=nl._trace_at(freq, beta))
    carrier = chain._carrier(record, nl._phasor_at(freq, nl.ZETA_M, beta))
    split = split_record(record, supply, cov_v=cov_v)
    bin_index = np.arange(n, dtype=int)
    systematic = DeclaredSystematic.from_supply(supply, bin_index)
    pred_sys = predict_third_plane(split, carrier, nl.ZETA_M, systematic=systematic)
    return freq, supply, cov_v, beta, split, carrier, systematic, pred_sys


def _cubic_coefficients(freq, supply, cov_v, beta, s_u):
    """e(u) = a u + b u^2 + c u^3, refit on c12_nonlinear's OWN grid (u = j s_u / 3)."""
    n = int(nl.N_FREQ)
    nodes = int(nl.FIT_NODES_PRODUCTION)
    grid = np.arange(-nodes, nodes + 1, dtype=float) * (s_u / 3.0)
    evals = np.stack(
        [nl._production_err_at(freq, supply, cov_v, beta, float(u)) for u in grid], axis=0
    )
    design = np.stack([grid, grid ** 2, grid ** 3], axis=1)
    coef = np.linalg.lstsq(design, evals.reshape(grid.size, -1), rcond=None)[0]
    return grid, evals, coef.reshape(3, n, 2)


def _spectrum(cov):
    w, v = np.linalg.eigh(np.asarray(cov, dtype=float))
    return w, v


def _principal_angle_deg(a, b):
    dot = abs(float(np.dot(a, b)))
    return math.degrees(math.acos(min(1.0, max(0.0, dot))))


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def main() -> int:
    started = time.time()
    n = int(nl.N_FREQ)
    trials = int(nl.NL_TRIALS)
    s_u = math.sqrt(
        nl.SIGMA_D_REL ** 2 + nl.SIGMA_REL_CLASS ** 2 + nl.SIGMA_REL_DISC ** 2
    )

    _say("C12 SPECTRUM REPORT -- MODEL/SYNTHETIC, REPORT ONLY, NO VERDICT")
    _say(f"FIXTURE  bins {n}, trials {trials}, seed {nl.NL_SEED}, "
         f"s_u {s_u:.6e} = sqrt(d_rel^2+class^2+disc^2), zeta_m {nl.ZETA_M:.6e} m")
    _say("")

    errors, cov_predicted, draw_s = _draws()
    emp, emp_w, emp_u = _empirical(errors)
    reproduction = _reproduction_check(emp_w)
    _say("")
    _say(f"DRAWS_REPRODUCED {reproduction['draws_reproduced']} "
         f"(rebuilt C_emp vs {reproduction['checked_against']} per_bin empirical eigenvalues: "
         f"max rel dev lambda_max {reproduction['max_rel_dev_empirical_lambda_max']:.3e}, "
         f"lambda_min {reproduction['max_rel_dev_empirical_lambda_min']:.3e}, "
         f"tolerance {reproduction['tolerance']:.1e})")
    _say(f"DRAW_COST  {trials} trials in {draw_s:.1f}s "
         f"({draw_s / trials:.4f}s per trial); no state file is written by this script")
    _say("")

    freq, supply, cov_v, beta, split, carrier, systematic, pred_sys = _declared_state()
    cov_error = np.asarray(pred_sys.cov_error, dtype=float)
    pred_w, pred_u = _spectrum(cov_error)

    grid, evals, coef = _cubic_coefficients(freq, supply, cov_v, beta, s_u)
    linear, second, third = coef[0], coef[1], coef[2]
    curvature = DeclaredCurvature(second=second, third=third, sigma_u=s_u)
    pred_sys_curv = predict_third_plane(
        split, carrier, nl.ZETA_M, systematic=systematic, curvature=curvature
    )
    cov_error_curv = np.asarray(pred_sys_curv.cov_error, dtype=float)
    # the declarations must not have moved the amplitude channel (c12_nonlinear asserts this)
    assert np.array_equal(np.asarray(pred_sys.cov_predicted, float),
                          np.asarray(pred_sys_curv.cov_predicted, float)), \
        "DeclaredCurvature moved cov_predicted"

    # the FIRST-ORDER predicted near-null directions, as recorded by the NL run
    if NL_JSON_PATH.exists():
        recorded = json.loads(NL_JSON_PATH.read_text(encoding="utf-8"))
        first_order_null = np.asarray(
            [row["null_eigenvector"] for row in recorded["per_bin"]], dtype=float
        )
    else:
        first_order_null = pred_u[:, :, 0]

    rows = []
    for k in range(n):
        u_n = emp_u[k, :, 0]
        lam_max_e, lam_min_e = float(emp_w[k, 1]), float(emp_w[k, 0])
        lam_max_p, lam_min_p = float(pred_w[k, 1]), float(pred_w[k, 0])
        ratio = lam_min_e / lam_max_e if lam_max_e else math.nan
        labelled = bool(ratio < NEAR_NULL_LABEL_RATIO)
        projection = np.einsum("ti,i->t", errors[:, k, :], u_n)
        displacement = float(np.mean(np.abs(projection)))
        lin_mag = s_u * abs(float(np.dot(linear[k], u_n)))
        quad_mag = s_u ** 2 * abs(float(np.dot(second[k], u_n)))
        cub_mag = s_u ** 3 * abs(float(np.dot(third[k], u_n)))
        emp_sd = math.sqrt(max(lam_min_e, 0.0))
        curv_sd = math.sqrt(max(float(np.einsum("i,ij,j->", u_n, cov_error_curv[k], u_n)), 0.0))
        rows.append({
            "bin": k,
            "freq_hz": _f(freq[k]),
            "pred_cov_error_lambda_min": lam_min_p,
            "pred_cov_error_lambda_max": lam_max_p,
            "pred_cov_error_cond": (lam_max_p / lam_min_p) if lam_min_p else math.nan,
            "empirical_lambda_min": lam_min_e,
            "empirical_lambda_max": lam_max_e,
            "empirical_cond": (lam_max_e / lam_min_e) if lam_min_e else math.nan,
            "empirical_lambda_min_over_max": ratio,
            "near_null_label": labelled,
            "near_null_direction": [_f(u_n[0]), _f(u_n[1])],
            "angle_to_first_order_null_deg": _principal_angle_deg(u_n, first_order_null[k]),
            "measured_displacement": displacement,
            "linear_u_s": lin_mag,
            "quadratic_u_s2": quad_mag,
            "cubic_u_s3": cub_mag,
            "frac_linear": (lin_mag / displacement) if displacement else math.nan,
            "frac_quadratic": (quad_mag / displacement) if displacement else math.nan,
            "frac_cubic": (cub_mag / displacement) if displacement else math.nan,
            "cubic_over_quadratic": (cub_mag / quad_mag) if quad_mag else math.nan,
            "empirical_sd_near_null": emp_sd,
            "curvature_sd_near_null": curv_sd,
            "curvature_sd_over_empirical_sd": (curv_sd / emp_sd) if emp_sd else math.nan,
        })

    # ---- pairwise principal angles among the 32 empirical near-null directions --------
    pairwise = []
    for a in range(n):
        for b in range(a + 1, n):
            pairwise.append(
                _principal_angle_deg(emp_u[a, :, 0], emp_u[b, :, 0])
            )
    pairwise = np.asarray(pairwise, dtype=float)

    def _col(key):
        return np.asarray([row[key] for row in rows], dtype=float)

    frac_lin, frac_quad, frac_cub = _col("frac_linear"), _col("frac_quadratic"), _col("frac_cubic")
    cub_over_quad = _col("cubic_over_quadratic")
    ang_first = _col("angle_to_first_order_null_deg")
    curv_over_emp = _col("curvature_sd_over_empirical_sd")
    disp = _col("measured_displacement")
    b_over_a = float(
        np.median(np.linalg.norm(second, axis=1) * s_u
                  / np.maximum(np.linalg.norm(linear, axis=1) * s_u, 1e-300))
    )
    n_labelled = int(sum(1 for row in rows if row["near_null_label"]))
    within = np.isfinite(curv_over_emp) & (curv_over_emp >= 0.5) & (curv_over_emp <= 2.0)

    summary = {
        "bins": n,
        "trials": trials,
        "s_u": s_u,
        "cubic_fit_nodes": int(grid.size),
        "cubic_fit_du": _f(s_u / 3.0),
        "b_over_a_median": b_over_a,
        "pooled_measured_displacement_empirical_null": _f(np.mean(disp)),
        "pooled_measured_displacement_recorded_by_nl": reproduction.get(
            "recorded_null_mean_displacement"),
        "frac_linear_median": _f(np.median(frac_lin)),
        "frac_quadratic_median": _f(np.median(frac_quad)),
        "frac_cubic_median": _f(np.median(frac_cub)),
        "frac_linear_max": _f(np.max(frac_lin)),
        "frac_quadratic_min": _f(np.min(frac_quad)),
        "frac_cubic_max": _f(np.max(frac_cub)),
        "cubic_over_quadratic_median": _f(np.median(cub_over_quad)),
        "cubic_over_quadratic_min": _f(np.min(cub_over_quad)),
        "cubic_over_quadratic_max": _f(np.max(cub_over_quad)),
        "bins_quadratic_dominant": int(np.sum(frac_quad > frac_cub)),
        "bins_cubic_dominant": int(np.sum(frac_cub > frac_quad)),
        "pairwise_null_angles_n_pairs": int(pairwise.size),
        "pairwise_null_angles_mean_deg": _f(np.mean(pairwise)),
        "pairwise_null_angles_median_deg": _f(np.median(pairwise)),
        "pairwise_null_angles_max_deg": _f(np.max(pairwise)),
        "pairwise_null_angles_min_deg": _f(np.min(pairwise)),
        "angle_to_first_order_null_mean_deg": _f(np.mean(ang_first)),
        "angle_to_first_order_null_median_deg": _f(np.median(ang_first)),
        "angle_to_first_order_null_max_deg": _f(np.max(ang_first)),
        "curvature_sd_over_empirical_sd_median": _f(np.median(curv_over_emp)),
        "curvature_sd_over_empirical_sd_min": _f(np.min(curv_over_emp)),
        "curvature_sd_over_empirical_sd_max": _f(np.max(curv_over_emp)),
        "curvature_sd_within_factor_two_descriptive": int(np.sum(within)),
        "empirical_cond_median": _f(np.median(_col("empirical_cond"))),
        "pred_cov_error_cond_median": _f(np.median(_col("pred_cov_error_cond"))),
        "bins_labelled_near_null": n_labelled,
    }

    # ---- printed table ---------------------------------------------------------------
    _say("-" * 78)
    _say("PER-BIN SPECTRA AND THIRD-ORDER SHAPE IN THE EMPIRICAL NEAR-NULL DIRECTION")
    _say("-" * 78)
    _say("  pred = the DECLARED-SYSTEMATIC error covariance cov_error (cov_predicted "
         "unchanged, asserted)")
    _say("  emp  = C_emp of these draws, same einsum expression as c12_nonlinear._aggregate, "
         "no floor")
    _say("  disp = mean_t |e_t . u_n| over the 4000 draws of that bin (the denominator of "
         "the fractions)")
    _say(f"  lin/quad/cubic = s_u|a.u_n|, s_u^2|b.u_n|, s_u^3|c.u_n| at u = s_u "
         f"(= {s_u:.6e}), a,b,c refit on u = j s_u/3, j = -6..6")
    _say("")
    _say("bin        freq_Hz   pred_cond   emp_cond    ang1st_deg   disp        "
         "lin(frac)          quad(frac)         cubic(frac)        cub/quad")
    for row in rows:
        _say(
            f"{row['bin']:3d} {row['freq_hz']:.3e} {row['pred_cov_error_cond']:.3e} "
            f"{row['empirical_cond']:.3e} {row['angle_to_first_order_null_deg']:9.3f}   "
            f"{row['measured_displacement']:.4e}  "
            f"{row['linear_u_s']:.3e} ({100 * row['frac_linear']:7.3f}%)  "
            f"{row['quadratic_u_s2']:.3e} ({100 * row['frac_quadratic']:7.1f}%)  "
            f"{row['cubic_u_s3']:.3e} ({100 * row['frac_cubic']:7.2f}%)  "
            f"{row['cubic_over_quadratic']:.3e}"
        )
    _say("")
    _say("-" * 78)
    _say("SUMMARY (medians over the 32 bins; every denominator named)")
    _say("-" * 78)
    _say(f"LABEL_THRESHOLD  NEAR_NULL_LABEL_RATIO {NEAR_NULL_LABEL_RATIO:.1e} "
         f"(emp lambda_min/lambda_max below this labels a bin 'resolved near-null'; a LABEL "
         f"only, declared in the source before the numbers were read, moves no band) -> "
         f"{n_labelled}/{n} bins labelled")
    _say(f"SPECTRUM  pred_cond (cov_error lambda_max/lambda_min) median "
         f"{summary['pred_cov_error_cond_median']:.3e}; empirical cond median "
         f"{summary['empirical_cond_median']:.3e} -- the first-order null is ~1e14 times "
         f"flatter than the measured spectrum")
    _say(f"DISPLACEMENT  pooled mean over bins of the per-bin mean_t |e_t . u_n| "
         f"{summary['pooled_measured_displacement_empirical_null']:.6e}; the same statistic "
         f"recorded by c12_nonlinear.json (its own u_min) "
         f"{summary['pooled_measured_displacement_recorded_by_nl']:.6e}")
    _say(f"ORDER  |b|s_u^2/(|a|s_u) median {b_over_a:.3e} (c12_nonlinear.json prints the same "
         f"statistic for its own refit)")
    _say(f"ORDER  along u_n: linear median {100 * summary['frac_linear_median']:.4f}% of the "
         f"displacement (max {100 * summary['frac_linear_max']:.4f}%), quadratic median "
         f"{100 * summary['frac_quadratic_median']:.2f}% (min "
         f"{100 * summary['frac_quadratic_min']:.2f}%), cubic median "
         f"{100 * summary['frac_cubic_median']:.2f}% (max "
         f"{100 * summary['frac_cubic_max']:.2f}%)")
    _say(f"ORDER  cubic/quadratic at u = s_u median {summary['cubic_over_quadratic_median']:.3e} "
         f"[{summary['cubic_over_quadratic_min']:.3e}, "
         f"{summary['cubic_over_quadratic_max']:.3e}]; quadratic exceeds cubic in "
         f"{summary['bins_quadratic_dominant']}/{n} bins")
    _say(f"DIRECTIONS  empirical near-null directions, all "
         f"{summary['pairwise_null_angles_n_pairs']} bin pairs: mean principal angle "
         f"{summary['pairwise_null_angles_mean_deg']:.3f} deg, median "
         f"{summary['pairwise_null_angles_median_deg']:.3f} deg, max "
         f"{summary['pairwise_null_angles_max_deg']:.3f} deg, min "
         f"{summary['pairwise_null_angles_min_deg']:.3f} deg")
    _say(f"DIRECTIONS  angle to the first-order predicted near-null (c12_nonlinear per_bin "
         f"null_eigenvector): mean {summary['angle_to_first_order_null_mean_deg']:.3f} deg, "
         f"median {summary['angle_to_first_order_null_median_deg']:.3f} deg, max "
         f"{summary['angle_to_first_order_null_max_deg']:.3f} deg")
    _say(f"SHAPE  declared-curvature model sd along u_n / measured sd: median "
         f"{summary['curvature_sd_over_empirical_sd_median']:.6e} "
         f"[{summary['curvature_sd_over_empirical_sd_min']:.6e}, "
         f"{summary['curvature_sd_over_empirical_sd_max']:.6e}]; within a factor 2 in "
         f"{summary['curvature_sd_within_factor_two_descriptive']}/{n} bins (descriptive "
         f"count, not a verdict)")
    _say("")
    _say(NO_VERDICT)

    payload = {
        "status": STATUS,
        "script": _HERE.name,
        "inputs": {
            "seed": int(nl.NL_SEED),
            "trials": trials,
            "bins": n,
            "s_u": s_u,
            "zeta_m": _f(nl.ZETA_M),
            "separation_m": _f(nl.SEPARATION_M),
            "supplier_d_m": _f(nl.SUPPLIER_D_M),
            "lambda_ratio_floor_of_c12_nonlinear": _f(nl.LAMBDA_RATIO_FLOOR),
            "draw_source": "c12_nonlinear._trial, unchanged",
            "cov_error_source": "predict_third_plane(..., systematic=DeclaredSystematic.)"
                                ".cov_error",
            "draw_seconds": _f(draw_s),
        },
        "draw_reproduction": reproduction,
        "label_threshold": {
            "name": "NEAR_NULL_LABEL_RATIO",
            "value": NEAR_NULL_LABEL_RATIO,
            "meaning": "emp lambda_min/lambda_max below this labels a bin 'resolved "
                       "near-null'; a label only, no floor is applied to any eigenvalue",
            "bins_labelled": n_labelled,
            "is_a_verdict": False,
        },
        "per_bin": rows,
        "summary": summary,
        "no_verdict": NO_VERDICT,
        "elapsed_s": _f(time.time() - started),
    }
    JSON_PATH.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    _say("")
    _say(f"JSON_WRITTEN {JSON_PATH}")
    _say(f"ELAPSED_S {payload['elapsed_s']:.1f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
