"""experiments/c12_null_axis_stability.py -- MODEL/SYNTHETIC AXIS-STABILITY MEASUREMENT, not a verdict.

WHY THIS FILE EXISTS
--------------------
The C12 near-null statistic (``c12_nonlinear.json /aggregate/null_mean_displacement``) is a
projection of the measured error onto the near-null EIGENVECTOR of a PREDICTED covariance whose
condition number is of order 1e14.  Before that statistic is used again, the decision record
``docs/design/c12_null_statistic_decision.md`` needs one measured fact, not an opinion: how far
does that axis move when the matrix it comes from carries an error of a stated size?

WHAT THIS FILE MEASURES (and nothing else)
------------------------------------------
Three covariance families are built from the SAME fixture, with exactly the machinery of
``experiments/c12_spectrum_report.py`` (whose draw loop, ``C_emp`` expression and reproduction
check are imported, not re-implemented):

  * ``cov_predicted`` -- the FIRST-ORDER predicted covariance of ``predict_third_plane``.  Its
    near-null eigenvector is the axis the preregistered statistic actually projects on
    (``c12_nonlinear._aggregate``: ``w, v = eigh(cov_predicted)``, ``u_min = v[:, :, 0]``).
  * ``cov_error``     -- the DECLARED-SYSTEMATIC error covariance
    (``predict_third_plane(..., systematic=DeclaredSystematic...)``), i.e. the matrix whose
    condition number ``c12_spectrum_report.json /summary/pred_cov_error_cond_median`` reports.
  * ``C_emp``         -- the measured covariance of the 4000 preregistered draws.

For each family and each bin, the near-null eigenvector ``u_min`` is perturbed by
``Sigma + delta * ||Sigma||_2 * E`` with ``E`` a random symmetric matrix of unit 2-norm (so
``||dSigma||_2 = delta * ||Sigma||_2`` exactly), 8 draws of ``E`` per delta, and the rotation of
``u_min`` is reported.

TWO ANGLE METRICS, AND WHY BOTH ARE REPORTED
---------------------------------------------
``theta_chord`` = ``2 asin(||v1 -+ v2|| / 2)`` is the PRIMARY metric: it is first-order equal to
the principal angle and its resolution near 0 is ~eps, not ~sqrt(eps).
``theta_acos``  = ``acos(|v1 . v2|)`` is kept for continuity with
``c12_spectrum_report._principal_angle_deg``, but it SATURATES: ``1 - cos`` is a second-order
difference of unit vectors, so any true angle below ``sqrt(2 eps) ~ 2.1e-8 rad ~ 1.2e-6 deg``
is reported as 0 or as that floor.  A stability sweep read through ``acos`` alone measures the
metric's floor, not the axis.

WHAT THIS FILE IS NOT
---------------------
* No verdict, no band, no threshold on any angle: ``request_validation_verdict`` is never
  passed and no eigenvalue is floored, clipped or tuned.  Every number is MODEL/SYNTHETIC.
* No new draws: the 4000 preregistered draws are re-run and ASSERTED to reproduce the per-bin
  empirical eigenvalues recorded in ``experiments/c12_nonlinear.json`` (1e-12), and this
  script's ``acos`` angle to the recorded axis is ASSERTED to reproduce
  ``c12_spectrum_report.json /summary/angle_to_first_order_null_median_deg``.
* Nothing outside this script's own JSON output is written; ``c12_nonlinear.py``,
  ``c12_chain.py``, ``c12_spectrum_report.py`` and ``emfit`` are not modified.

OUTPUT
------
``experiments/c12_null_axis_stability.json`` and the printed table below.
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

import c12_nonlinear as nl  # noqa: E402  constants only
import c12_spectrum_report as rep  # noqa: E402  the draw loop / C_emp / fixture, reused verbatim

JSON_PATH = _HERE.with_name("c12_null_axis_stability.json")
NL_JSON_PATH = _HERE.with_name("c12_nonlinear.json")
REPORT_JSON_PATH = _HERE.with_name("c12_spectrum_report.json")

# ---------------------------------------------------------------------------
# This script's own constants.  PERTURBATION_SEED is declared here, before any number is read;
# it fixes the 8 perturbation directions and is reported in the JSON.
# ---------------------------------------------------------------------------

PERTURBATION_SEED = 20240117
PERTURBATION_DRAWS = 8
DELTAS = (1e-16, 1e-15, 1e-14, 1e-13, 1e-12, 1e-11, 1e-10, 1e-9, 1e-8, 1e-6, 1e-4, 1e-2)
STATUS = "MODEL_SYNTHETIC_AXIS_STABILITY_REPORT_NOT_A_VALIDATION"
NO_VERDICT = (
    "REPORT_ONLY this file issues no verdict and never passes request_validation_verdict; "
    "it measures the perturbation response of three computed covariances of a synthetic "
    "fixture and nothing else"
)
ANGLE_TOLERANCE_REPORT_JSON = 1.0e-6  # deg; this script's acos angle vs the spectrum report's

_PRINTED = []


def _say(text: str = "") -> None:
    _PRINTED.append(text)
    print(text, flush=True)


def _f(x) -> float:
    return float(x)


# ---------------------------------------------------------------------------
# Angles
# ---------------------------------------------------------------------------

def _angle_chord_deg(a, b) -> float:
    """Principal angle between two unit 2-vectors, resolved down to ~eps (sign-free)."""
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    d = min(float(np.linalg.norm(a - b)), float(np.linalg.norm(a + b)))
    return math.degrees(2.0 * math.asin(min(1.0, 0.5 * d)))


def _angle_acos_deg(a, b) -> float:
    """c12_spectrum_report._principal_angle_deg, imported semantics, for continuity."""
    return rep._principal_angle_deg(np.asarray(a, dtype=float), np.asarray(b, dtype=float))


# ---------------------------------------------------------------------------
# The three covariances
# ---------------------------------------------------------------------------

def _spectrum(cov):
    return np.linalg.eigh(np.asarray(cov, dtype=float))


def _rank1_residual(cov) -> dict:
    """||Sigma - sigma_max u_max u_max^T||_2 / ||Sigma||_2: how far from rank 1 the matrix is."""
    w, v = _spectrum(cov)
    cov = np.asarray(cov, dtype=float)
    scale = np.asarray([float(np.linalg.norm(cov[k], 2)) for k in range(cov.shape[0])])
    resid = np.asarray([
        float(np.linalg.norm(cov[k] - float(w[k, 1]) * np.outer(v[k, :, 1], v[k, :, 1]), 2))
        for k in range(cov.shape[0])
    ])
    return {
        "rank1_residual_abs": [_f(x) for x in resid],
        "rank1_residual_rel": [_f(a / b) if b else math.nan for a, b in zip(resid, scale)],
    }


def _family(cov) -> dict:
    w, v = _spectrum(cov)
    lam_min = w[:, 0].copy()
    lam_max = w[:, 1].copy()
    eps = float(np.finfo(float).eps)
    row = {
        "lambda_min": [_f(x) for x in lam_min],
        "lambda_max": [_f(x) for x in lam_max],
        "cond": [_f(a / b) if b else math.nan for a, b in zip(lam_max, lam_min)],
        "near_null_direction": [[_f(x) for x in v[k, :, 0]] for k in range(v.shape[0])],
        "matrix_norm2": [_f(np.linalg.norm(cov[k], 2)) for k in range(cov.shape[0])],
        # how far lambda_min sits above the roundoff floor of a matrix of this scale:
        # a value of 1.0 means lambda_min is at the representation floor of its own entries
        "lambda_min_over_eps_scale": [
            _f(lm / (eps * sc)) if sc else math.nan
            for lm, sc in zip(lam_min, [float(np.linalg.norm(cov[k], 2)) for k in range(cov.shape[0])])
        ],
    }
    return row


def _summary3(x) -> dict:
    x = np.asarray(x, dtype=float)
    return {
        "median": _f(np.median(x)),
        "min": _f(np.min(x)),
        "max": _f(np.max(x)),
    }


# ---------------------------------------------------------------------------
# The perturbation sweep
# ---------------------------------------------------------------------------

def _perturbation_draws() -> np.ndarray:
    """PERTURBATION_DRAWS symmetric matrices with ||E||_2 = 1, from PERTURBATION_SEED."""
    rng = np.random.default_rng(PERTURBATION_SEED)
    out = []
    for _ in range(PERTURBATION_DRAWS):
        e = rng.standard_normal((2, 2))
        e = 0.5 * (e + e.T)
        n2 = float(np.linalg.norm(e, 2))
        out.append(e / n2)
    return np.stack(out)


def _sweep(cov, e_draws) -> dict:
    """Rotation of each bin's near-null eigenvector under delta * ||Sigma||_2 * E."""
    w, v = _spectrum(cov)
    u0 = v[:, :, 0]
    scale = np.asarray([float(np.linalg.norm(cov[k], 2)) for k in range(cov.shape[0])])
    lam_min = w[:, 0].copy()
    rows = {}
    for delta in DELTAS:
        chord = np.empty((len(lam_min), e_draws.shape[0]), dtype=float)
        acos = np.empty_like(chord)
        drift = np.empty_like(chord)
        for j in range(e_draws.shape[0]):
            for k in range(len(lam_min)):
                pert = np.asarray(cov[k], float) + delta * scale[k] * e_draws[j]
                wp, vp = np.linalg.eigh(pert)
                u1 = vp[:, 0]
                chord[k, j] = _angle_chord_deg(u0[k], u1)
                acos[k, j] = _angle_acos_deg(u0[k], u1)
                drift[k, j] = (abs(float(wp[0]) - float(lam_min[k])) / abs(float(lam_min[k]))
                               if lam_min[k] else math.nan)
        rows[repr(delta)] = {
            "delta": delta,
            "perturbation_norm_rel": delta,
            "chord_deg_per_bin_median": [_f(x) for x in np.median(chord, axis=1)],
            "chord_deg_per_bin_max": [_f(x) for x in np.max(chord, axis=1)],
            "chord_deg_pooled_median": _f(np.median(chord)),
            "chord_deg_pooled_max": _f(np.max(chord)),
            "acos_deg_pooled_median": _f(np.median(acos)),
            "acos_deg_pooled_max": _f(np.max(acos)),
            "lambda_min_rel_drift_median": _f(np.nanmedian(drift)),
            "lambda_min_rel_drift_max": _f(np.nanmax(drift)),
        }
    return rows


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def main() -> int:
    started = time.time()
    n = int(nl.N_FREQ)
    trials = int(nl.NL_TRIALS)
    eps = float(np.finfo(float).eps)

    _say("C12 NEAR-NULL AXIS STABILITY -- MODEL/SYNTHETIC, REPORT ONLY, NO VERDICT")
    _say(f"FIXTURE  bins {n}, trials {trials}, seed {nl.NL_SEED}; perturbation seed "
         f"{PERTURBATION_SEED}, {PERTURBATION_DRAWS} draws per delta, "
         f"||dSigma||_2 = delta * ||Sigma||_2")
    _say("")

    errors, cov_predicted_from_draws, draw_s = rep._draws()
    emp, emp_w, emp_u = rep._empirical(errors)
    reproduction = rep._reproduction_check(emp_w)
    if not reproduction.get("draws_reproduced"):
        raise SystemExit("DRAWS NOT REPRODUCED -- refusing to report angles on unreproduced draws")
    _say(f"DRAWS_REPRODUCED True (rebuilt C_emp vs {reproduction['checked_against']} per_bin "
         f"empirical eigenvalues: max rel dev lambda_max "
         f"{reproduction['max_rel_dev_empirical_lambda_max']:.3e}, lambda_min "
         f"{reproduction['max_rel_dev_empirical_lambda_min']:.3e}, tolerance "
         f"{reproduction['tolerance']:.1e}) in {draw_s:.1f}s")
    _say("")

    freq, supply, cov_v, beta, split, carrier, systematic, pred_sys = rep._declared_state()
    cov_predicted = np.asarray(pred_sys.cov_predicted, dtype=float)
    cov_error = np.asarray(pred_sys.cov_error, dtype=float)

    # the declared split's cov_predicted vs the draws' own trial-0 cov_predicted: measured, not
    # asserted -- c12_spectrum_report._declared_state and c12_nonlinear._trial build their
    # splits separately, so the two matrices are compared and the deviation is REPORTED
    _cp_draws = np.asarray(cov_predicted_from_draws, dtype=float)
    _scale = np.maximum(np.abs(cov_predicted), 1e-300)
    _pu = np.asarray([np.linalg.eigh(_cp_draws[k])[1][:, 0] for k in range(n)], dtype=float)
    _pud = np.asarray([np.linalg.eigh(cov_predicted[k])[1][:, 0] for k in range(n)], dtype=float)
    draw_cov_check = {
        "matrices_bitwise_equal": bool(np.array_equal(cov_predicted, _cp_draws)),
        "max_rel_dev_elementwise": _f(np.max(np.abs(cov_predicted - _cp_draws) / _scale)),
        "max_abs_dev": _f(np.max(np.abs(cov_predicted - _cp_draws))),
        "near_null_angle_between_the_two_builds_deg": _summary3(
            [_angle_chord_deg(_pud[k], _pu[k]) for k in range(n)]),
        "note": "both builds are first-order cov_predicted of the same fixture; the two methods "
                "construct their split/carrier separately",
    }

    families = {
        "cov_predicted": {
            "source": "predict_third_plane(split, carrier, ZETA_M).cov_predicted "
                      "(first order; the axis c12_nonlinear._aggregate projects on)",
            "matrix": cov_predicted,
        },
        "cov_error": {
            "source": "predict_third_plane(..., systematic=DeclaredSystematic.from_supply)"
                      ".cov_error (declared systematic; the matrix c12_spectrum_report "
                      "reports the spectrum of)",
            "matrix": cov_error,
        },
        "empirical": {
            "source": "C_emp = einsum('tni,tnj->nij', errors, errors) / trials over the "
                      f"{trials} preregistered draws",
            "matrix": emp,
        },
    }

    e_draws = _perturbation_draws()
    spectra = {}
    sweeps = {}
    for name, fam in families.items():
        cov = fam["matrix"]
        spectra[name] = _family(cov)
        spectra[name]["source"] = fam["source"]
        spectra[name].update(_rank1_residual(cov))
        sweeps[name] = _sweep(cov, e_draws)

    # ---- deterministic cross-checks between the three axes and the recorded one ----------
    recorded = json.loads(NL_JSON_PATH.read_text(encoding="utf-8"))
    rec_u = np.asarray([row["null_eigenvector"] for row in recorded["per_bin"]], dtype=float)
    up = np.asarray(spectra["cov_predicted"]["near_null_direction"], dtype=float)
    ue = np.asarray(spectra["cov_error"]["near_null_direction"], dtype=float)
    um = np.asarray(spectra["empirical"]["near_null_direction"], dtype=float)

    pairs = {
        "recorded_vs_cov_predicted": (rec_u, up),
        "recorded_vs_cov_error": (rec_u, ue),
        "recorded_vs_empirical": (rec_u, um),
        "cov_predicted_vs_cov_error": (up, ue),
        "cov_predicted_vs_empirical": (up, um),
        "cov_error_vs_empirical": (ue, um),
    }
    cross = {}
    for key, (a, b) in pairs.items():
        chord = [_angle_chord_deg(a[k], b[k]) for k in range(n)]
        acos = [_angle_acos_deg(a[k], b[k]) for k in range(n)]
        cross[key] = {
            "chord_deg": _summary3(chord),
            "acos_deg": _summary3(acos),
        }

    # this script must reproduce the spectrum report's own angle statistic
    report_median = None
    report_check = {"checked_against": None, "tolerance_deg": ANGLE_TOLERANCE_REPORT_JSON}
    if REPORT_JSON_PATH.exists():
        rj = json.loads(REPORT_JSON_PATH.read_text(encoding="utf-8"))
        report_median = _f(rj["summary"]["angle_to_first_order_null_median_deg"])
        mine = cross["recorded_vs_empirical"]["acos_deg"]["median"]
        report_check.update({
            "checked_against": REPORT_JSON_PATH.name,
            "key_path": "/summary/angle_to_first_order_null_median_deg",
            "recorded_value_deg": report_median,
            "this_script_value_deg": mine,
            "abs_dev_deg": abs(mine - report_median),
            "reproduced": bool(abs(mine - report_median) < ANGLE_TOLERANCE_REPORT_JSON),
        })
        if not report_check["reproduced"]:
            raise SystemExit("ANGLE STATISTIC NOT REPRODUCED -- refusing to report axis stability")

    # ---- printed table -------------------------------------------------------------------
    _say("-" * 96)
    _say("SPECTRA OF THE THREE COVARIANCES (per-bin medians)")
    _say("-" * 96)
    for name in families:
        s = spectra[name]
        _say(f"{name:<14} cond median {np.median(s['cond']):.6e}  lambda_min median "
             f"{np.median(s['lambda_min']):.6e}  lambda_max median "
             f"{np.median(s['lambda_max']):.6e}")
        _say(f"{'':<14} lambda_min / (eps*||Sigma||_2) median "
             f"{np.median(s['lambda_min_over_eps_scale']):.6e}   "
             f"rank-1 residual ||S - l_max u_max u_max^T||_2/||S||_2 median "
             f"{np.median(s['rank1_residual_rel']):.6e}")
    _say("")
    _say("-" * 96)
    _say("ROTATION OF THE NEAR-NULL EIGENVECTOR UNDER ||dSigma||_2 = delta * ||Sigma||_2")
    _say("  theta_chord = 2 asin(||v1 -+ v2||/2)  [primary; resolves to ~eps]")
    _say(f"  theta_acos  = acos(|v1.v2|)          [secondary; floor sqrt(2 eps) = "
         f"{math.degrees(math.sqrt(2 * eps)):.3e} deg]")
    _say("")
    _say("delta      cov_predicted chord      cov_error chord        empirical chord      "
         "  acos(median, pred / err / emp)   lam_min rel drift (pred / err / emp)")
    for delta in DELTAS:
        key = repr(delta)
        cells = []
        for name in ("cov_predicted", "cov_error", "empirical"):
            r = sweeps[name][key]
            cells.append(f"{r['chord_deg_pooled_median']:.3e}/{r['chord_deg_pooled_max']:.3e}")
        acos_cells = "/".join(
            f"{sweeps[nm][key]['acos_deg_pooled_median']:.3e}"
            for nm in ("cov_predicted", "cov_error", "empirical")
        )
        drift_cells = "/".join(
            f"{sweeps[nm][key]['lambda_min_rel_drift_median']:.3e}"
            for nm in ("cov_predicted", "cov_error", "empirical")
        )
        _say(f"{delta:.0e}  {cells[0]:>28}  {cells[1]:>28}  {cells[2]:>28}  {acos_cells}  "
             f"{drift_cells}")
    _say("")
    _say("(cells are pooled median/max over the 32 bins x "
         f"{PERTURBATION_DRAWS} perturbation draws, in degrees)")
    _say("")
    _say("-" * 96)
    _say("DETERMINISTIC ANGLES BETWEEN THE AXES (per-bin median / max, degrees)")
    _say("-" * 96)
    for key in pairs:
        c = cross[key]
        _say(f"{key:<28} chord {c['chord_deg']['median']:9.6f} / {c['chord_deg']['max']:9.6f}   "
             f"acos {c['acos_deg']['median']:9.6f} / {c['acos_deg']['max']:9.6f}")
    _say("")
    _say(f"REPORT_JSON_REPRODUCED {report_check.get('reproduced')} "
         f"({report_check.get('key_path')} = {report_check.get('recorded_value_deg')} deg; "
         f"this script {report_check.get('this_script_value_deg')} deg; tol "
         f"{ANGLE_TOLERANCE_REPORT_JSON:.0e} deg)")
    _say("")
    _say(NO_VERDICT)

    summary = {
        "bins": n,
        "trials": trials,
        "perturbation_draws_per_delta": PERTURBATION_DRAWS,
        "deltas": list(DELTAS),
        "cov_predicted_cond_median": _f(np.median(spectra["cov_predicted"]["cond"])),
        "cov_error_cond_median": _f(np.median(spectra["cov_error"]["cond"])),
        "empirical_cond_median": _f(np.median(spectra["empirical"]["cond"])),
        "cov_predicted_lambda_min_median": _f(np.median(spectra["cov_predicted"]["lambda_min"])),
        "cov_error_lambda_min_median": _f(np.median(spectra["cov_error"]["lambda_min"])),
        "empirical_lambda_min_median": _f(np.median(spectra["empirical"]["lambda_min"])),
        "cov_predicted_rank1_residual_rel_median": _f(
            np.median(spectra["cov_predicted"]["rank1_residual_rel"])),
        "cov_error_rank1_residual_rel_median": _f(
            np.median(spectra["cov_error"]["rank1_residual_rel"])),
        "epsilon_double": eps,
        "acos_floor_deg": _f(math.degrees(math.sqrt(2.0 * eps))),
    }
    for delta in DELTAS:
        key = repr(delta)
        for name in families:
            r = sweeps[name][key]
            summary[f"chord_deg_pooled_median_at_delta_{delta:.0e}_{name}"] = \
                r["chord_deg_pooled_median"]
            summary[f"chord_deg_pooled_max_at_delta_{delta:.0e}_{name}"] = \
                r["chord_deg_pooled_max"]

    payload = {
        "status": STATUS,
        "script": _HERE.name,
        "inputs": {
            "seed": int(nl.NL_SEED),
            "trials": trials,
            "bins": n,
            "perturbation_seed": PERTURBATION_SEED,
            "perturbation_draws_per_delta": PERTURBATION_DRAWS,
            "perturbation_definition": "Sigma_perturbed = Sigma + delta * ||Sigma||_2 * E, "
                                       "E symmetric with ||E||_2 = 1",
            "deltas": list(DELTAS),
            "zeta_m": _f(nl.ZETA_M),
            "draw_source": "c12_nonlinear._trial via c12_spectrum_report._draws, unchanged",
            "draw_seconds": _f(draw_s),
        },
        "draw_reproduction": reproduction,
        "draw_cov_predicted_check": draw_cov_check,
        "angle_metric": {
            "primary": "theta_chord = 2*asin(||v1 -+ v2||/2), resolves to ~eps",
            "secondary": "theta_acos = acos(|v1.v2|), floor sqrt(2 eps) = "
                         f"{math.degrees(math.sqrt(2.0 * eps)):.3e} deg",
            "why_both": "acos reports its own floor below sqrt(2 eps); a sweep read through "
                        "acos alone measures the metric, not the axis",
        },
        "report_json_reproduction": report_check,
        "spectra": spectra,
        "perturbation_sweep": sweeps,
        "axis_cross_angles": cross,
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
