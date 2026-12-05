"""c12_jacobian.py -- the ANALYTIC truth-side Jacobian of the third-plane prediction error.

DISCLAIMERS (read before quoting any number below)
--------------------------------------------------
ANALYTIC.  There is NO Monte Carlo here.  No draw is sampled, no seed is used, no trial
count exists.  Every number below is a finite-difference derivative of the REAL chain
(experiments/c12_chain.py fixtures -> emfit.two_plane_acquisition -> emfit.c12_inversion)
evaluated at ONE point -- the DECLARED beta, i.e. the draw eps = 0 -- and pushed through
the DECLARED beta covariance, the odd block of the supplier's ``cov_product_G``.  Nothing
in emfit/ is edited or re-tuned; both are imported and called read-only.

WHAT IT ANSWERS.  experiments/c12_nl_diag.py measured, at Monte Carlo scale 1, a prediction
error whose direction sits ~68 deg away from the principal eigenvector of ``cov_predicted``
with an empirical/predicted trace ratio near 3.3, while the SAME code reproduces the chain's
own anchor to 1.5e-16 at eps = 0 and its cov_predicted bit for bit.  So the estimator is not
broken at the declared point: the QUESTION is what the true, first-order sensitivity of the
prediction error to the beta error is, and whether ``cov_predicted`` describes it.  This file
computes that sensitivity EXACTLY as a Jacobian (central differences on eps, the odd-block
coordinate), so the comparison carries no sampling error at all:

  (1) J[k, i] = d e_k / d eps_i, then C_truth[k] = the exact 2-vector (Re, Im) covariance
      of e_k induced by eps ~ N(0, BLOCK), BLOCK = cov_product_G[1::2, 1::2] -- cross-bin
      correlations INCLUDED.  Compared against cov_predicted[k].
  (2) The diagonal lever arm r_k = J[k, k] / (1j * truth_k): the length and phase the beta
      error of bin k actually acquires on its way to the third plane, and the length
      -angle(r_k)/beta it corresponds to.  Compared against the four candidate lengths.
  (3) The decomposition of cov_predicted[k] = jacobian @ split.cov_a[k] @ jacobian.T
      (emfit/c12_inversion.py:651) into its cov_a_beta and cov_a_data contributions, each
      propagated by the SAME carrier, so the culprit piece (if any) is named.
  (4) ONE verdict line, from a pre-registered decision rule printed with it.

NOT_A_VERDICT.  This file is a diagnostic.  It withdraws no number, amends no number and
repairs no number in experiments/c12_nonlinear.json or experiments/c12_nl_diag.json, and
it does not re-run the 4000-trial job.  The verdict token in section (4) is a label for the
CAUSE this analytic calculation identifies; NO_VERDICT the estimator never passes
``request_validation_verdict``, and this file contains no estimator to validate.
"""

from __future__ import annotations

import dataclasses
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
import c12_nonlinear as nl  # noqa: E402  the nonlinear chain, reused verbatim
from emfit.c12_inversion import predict_third_plane, split_record  # noqa: E402

# ---------------------------------------------------------------------------
# The fixture, taken from the two existing scripts -- NOT re-typed.
# ---------------------------------------------------------------------------

FREQ = chain._freq_axis()
BETA_DECLARED = chain._beta_of(FREQ)
DECLARED_SUPPLY = chain._supply()
COV_V = chain._cov_v(nl.N_FREQ)
BLOCK = np.asarray(DECLARED_SUPPLY.cov_product_G, dtype=float)[1::2, 1::2]
SIGMA = np.sqrt(np.diag(BLOCK))
N = int(np.asarray(BETA_DECLARED).size)
ZETA = float(nl.ZETA_M)
D_M = float(nl.SUPPLIER_D_M)
D_REC = float(chain.SEPARATION_M)

H_REL = 1.0e-6                    # h_i = H_REL * SIGMA[i], central difference step
MATCH_ANGLE_DEG = 5.0             # "the covariance describes the truth" <= 5 deg
BETA_SHARE_MIN = 0.9              # "cov_predicted is essenceially the beta channel"
CANDIDATE_TOL = 0.10              # 10 percent, per the brief
ZERO = np.zeros(N, dtype=float)

CANDIDATES = (
    ("ZETA_M", ZETA),
    ("2*SUPPLIER_D_M", 2.0 * D_M),
    ("SEPARATION_M", D_REC),
    ("SUPPLIER_D_M", D_M),
)

OUT_JSON = _HERE.parent / "c12_jacobian.json"

DISCLAIMERS = {
    "ANALYTIC": True,
    "MONTE_CARLO": False,
    "NOT_A_VERDICT": True,
    "request_validation_verdict": "never called: this file has no estimator to validate",
    "re_runs_4000_trial_job": False,
    "edits_under_emfit": False,
}


def _say(text=""):
    print(text, flush=True)


# ---------------------------------------------------------------------------
# The one evaluation path: everything is built from the draw in the odd-block coordinate,
# EXACTLY as c12_nonlinear._trial does it, so the derivative is of the real chain.
# ---------------------------------------------------------------------------

def _parts(draw):
    """The full nonlinear chain at one odd-block draw; the estimator stays at DECLARED beta."""
    draw = np.asarray(draw, dtype=float)
    beta_true = (BETA_DECLARED * D_M + draw) / D_M
    trace = nl._trace_at(FREQ, beta_true)
    third = nl._phasor_at(FREQ, ZETA, beta_true)
    record = chain._record(trace=trace)
    assert chain._admit(record) is True
    split = split_record(record, DECLARED_SUPPLY, cov_v=COV_V)
    prediction = predict_third_plane(split, chain._carrier(record, third), ZETA)
    return {
        "beta_true": beta_true,
        "third": third,
        "record": record,
        "split": split,
        "prediction": prediction,
    }


def _error(draw):
    """The third-plane prediction error, complex (n,)."""
    return np.asarray(_parts(draw)["prediction"].prediction_error, dtype=complex)


def _stepped(index, step):
    draw = np.zeros(N, dtype=float)
    draw[index] = step
    return draw


# ---------------------------------------------------------------------------
# 2x2 helpers: eigen-description and the angle between principal directions
# ---------------------------------------------------------------------------

def _spectrum(cov):
    """(lam_max, lam_min, principal eigenvector), ascending eigh."""
    w, v = np.linalg.eigh(np.asarray(cov, dtype=float))
    return float(w[-1]), float(w[0]), v[:, -1]


def _principal(cov):
    return _spectrum(cov)[2]


def _angle_deg(a, b):
    """Angle between two directions, in degrees, folded to [0, 90]."""
    cosine = abs(float(np.dot(a, b)))
    return math.degrees(math.acos(min(1.0, cosine)))


def _summary(values):
    arr = np.asarray(values, dtype=float)
    return (
        float(np.median(arr)),
        float(np.percentile(arr, 16)),
        float(np.percentile(arr, 84)),
    )


def _mm(metres):
    return 1.0e3 * float(metres)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    started = time.time()
    _say("=" * 78)
    _say("C12 JACOBIAN  --  ANALYTIC TRUTH-SIDE SENSITIVITY OF THE THIRD-PLANE ERROR")
    _say("=" * 78)
    _say("ANALYTIC: finite differences on the REAL chain; NO Monte Carlo, no seed, no trials.")
    _say("NOT_A_VERDICT: this file amends nothing and validates no estimator; it never calls")
    _say("request_validation_verdict.  It names the CAUSE of a number measured elsewhere.")
    _say()
    _say(f"fixture     {N} bins {FREQ[0]:.3e}..{FREQ[-1]:.3e} Hz, zeta {ZETA:.6e} m, "
         f"d {D_REC:.6e} m, d_m {D_M:.6e} m")
    _say(f"beta        declared {BETA_DECLARED[0]:.6f}..{BETA_DECLARED[-1]:.6f} rad/m")
    _say(f"BLOCK       {BLOCK.shape} odd block of cov_product_G, "
         f"sigma {SIGMA.min():.6e}..{SIGMA.max():.6e}, "
         f"rank {np.linalg.matrix_rank(BLOCK)}, "
         f"max|offdiag|/max|diag| {np.max(np.abs(BLOCK - np.diag(np.diag(BLOCK)))) / np.max(np.abs(np.diag(BLOCK))):.6e}")
    _say(f"step        h_i = {H_REL:.1e} * SIGMA[i] (central differences), "
         f"{N} components, {2 * N} extra chain evaluations")
    _say()

    base = _parts(ZERO)
    e0 = np.asarray(base["prediction"].prediction_error, dtype=complex)
    truth = np.asarray(base["third"], dtype=complex)
    cov_pred = np.asarray(base["prediction"].cov_predicted, dtype=float)
    split = base["split"]
    carrier = chain._carrier(base["record"], base["third"])

    rel0 = float(np.linalg.norm(e0) / np.linalg.norm(base["prediction"].measured))
    _say(f"zero draw   |e|/|measured| {rel0!r}  (chain.ANCHOR_THIRD_REL_ERR "
         f"{chain.ANCHOR_THIRD_REL_ERR!r})  -> the derivative is taken where e is round-off,")
    _say("            so J is the sensitivity of the WHOLE chain, not of a residual.")
    _say()

    jac = np.zeros((N, N), dtype=complex)
    for i in range(N):
        h = H_REL * float(SIGMA[i])
        plus = _error(_stepped(i, +h))
        minus = _error(_stepped(i, -h))
        jac[:, i] = (plus - minus) / (2.0 * h)

    # -- (1) the exact 2-vector covariance of e under eps ~ N(0, BLOCK) --------------------
    _say("-" * 78)
    _say("(1) TRUTH JACOBIAN vs cov_predicted   C_truth[k] = [[Jr'B Jr, Jr'B Ji],[., Ji'B Ji]]")
    _say("-" * 78)
    _say("B = BLOCK (cross-bin correlations included).  Jr = Re(de/deps), Ji = Im(de/deps).")
    _say()
    _say(f"{'k':>3} {'lam_max_t':>12} {'lam_min_t':>12} {'ratio_t':>9} "
         f"{'lam_max_p':>12} {'lam_min_p':>12} {'ratio_p':>9} {'angle':>8}")

    c_truth = np.empty((N, 2, 2), dtype=float)
    truth_spectra = []
    pred_spectra = []
    angles_main = []
    trace_ratios = []
    for k in range(N):
        jr = np.asarray(jac[k].real, dtype=float)
        ji = np.asarray(jac[k].imag, dtype=float)
        vrr = float(jr @ BLOCK @ jr)
        vii = float(ji @ BLOCK @ ji)
        cri = float(jr @ BLOCK @ ji)
        c_truth[k] = ((vrr, cri), (cri, vii))

        lt_max, lt_min, vt = _spectrum(c_truth[k])
        lp_max, lp_min, vp = _spectrum(cov_pred[k])
        angle = _angle_deg(vt, vp)
        angles_main.append(angle)
        trace_ratios.append(math.sqrt(max(lt_max + lt_min, 0.0) / max(lp_max + lp_min, 1e-300)))
        truth_spectra.append((lt_max, lt_min))
        pred_spectra.append((lp_max, lp_min))
        _say(f"{k:>3} {lt_max:>12.5e} {lt_min:>12.5e} {lt_max / max(lt_min, 1e-300):>9.2e} "
             f"{lp_max:>12.5e} {lp_min:>12.5e} {lp_max / max(lp_min, 1e-300):>9.2e} "
             f"{angle:>8.2f}")

    a_med, a_lo, a_hi = _summary(angles_main)
    _say()
    _say(f"angle(cov_pred, C_truth)  median {a_med:.3f} deg  p16 {a_lo:.3f}  p84 {a_hi:.3f}  "
         f"(min {min(angles_main):.3f}, max {max(angles_main):.3f})")
    _say(f"median sqrt(trace C_truth / trace cov_pred)   {float(np.median(trace_ratios)):.6f}")
    lam_t = np.array([s[0] for s in truth_spectra])
    lam_p = np.array([s[0] for s in pred_spectra])
    _say(f"median lam_max_truth / lam_max_pred           {float(np.median(lam_t / lam_p)):.6f}")
    _say()

    # -- (2) the lever arm ---------------------------------------------------------------
    _say("-" * 78)
    _say("(2) BETA LEVER ARM   r_k = J[k,k] / (1j * truth_k),  armlen_k = -angle(r_k) / beta_k")
    _say("-" * 78)
    _say(f"{'k':>3} {'Re(r)':>12} {'Im(r)':>12} {'|r|':>12} {'angle(deg)':>11} {'armlen(mm)':>11}")

    r_diag = np.empty(N, dtype=complex)
    armlen = np.empty(N, dtype=float)
    for k in range(N):
        r_diag[k] = jac[k, k] / (1j * truth[k])
        armlen[k] = -float(np.angle(r_diag[k])) / float(BETA_DECLARED[k])
        _say(f"{k:>3} {r_diag[k].real:>12.6f} {r_diag[k].imag:>12.6f} "
             f"{abs(r_diag[k]):>12.6f} {math.degrees(float(np.angle(r_diag[k]))):>11.3f} "
             f"{_mm(armlen[k]):>11.4f}")

    abs_r = np.abs(r_diag)
    _say()
    _say(f"median |r| {float(np.median(abs_r)):.6f}   median Re(r) "
         f"{float(np.median(r_diag.real)):.6f}   median |armlen| "
         f"{_mm(np.median(np.abs(armlen))):.4f} mm")
    _say()
    _say("candidate lengths (10 percent tolerance; |r| and Re(r) are dimensionless as defined,")
    _say("so the armlen column -- the LENGTH the phase corresponds to -- is the one that can")
    _say("match a length at all; its match is reported too, and labelled):")
    _say(f"  {'candidate':<16} {'target(m)':>11} {'|r|':>10} {'match':>6} "
         f"{'Re(r)':>12} {'match':>6} {'|armlen|(m)':>13} {'match':>6}")

    lever_rows = []
    arm_match = None
    for name, target in CANDIDATES:
        def _hit(value):
            return abs(float(value) - target) <= CANDIDATE_TOL * target

        hit_r = _hit(float(np.median(abs_r)))
        hit_re = _hit(float(np.median(r_diag.real)))
        hit_arm = _hit(float(np.median(np.abs(armlen))))
        if hit_arm and arm_match is None:
            arm_match = name
        lever_rows.append(
            {
                "candidate": name,
                "target_m": target,
                "median_abs_r": float(np.median(abs_r)),
                "median_abs_r_match": bool(hit_r),
                "median_re_r": float(np.median(r_diag.real)),
                "median_re_r_match": bool(hit_re),
                "median_abs_armlen_m": float(np.median(np.abs(armlen))),
                "median_abs_armlen_match": bool(hit_arm),
            }
        )
        _say(f"  {name:<16} {target:>11.6e} {float(np.median(abs_r)):>10.5f} "
             f"{'YES' if hit_r else 'no':>6} {float(np.median(r_diag.real)):>12.6f} "
             f"{'YES' if hit_re else 'no':>6} {float(np.median(np.abs(armlen))):>13.6e} "
             f"{'YES' if hit_arm else 'no':>6}")
    _say()
    _say(f"ARM           observed median |armlen| {_mm(np.median(np.abs(armlen))):.4f} mm, "
         f"candidate {arm_match if arm_match else 'NONE_WITHIN_10PCT'}")
    _say()

    # -- (3) the cov_a decomposition ------------------------------------------------------
    _say("-" * 78)
    _say("(3) cov_predicted[k] = jacobian @ cov_a[k] @ jacobian.T   (c12_inversion.py:651)")
    _say("-" * 78)
    p_data = predict_third_plane(
        dataclasses.replace(split, cov_a=split.cov_a_data), carrier, ZETA
    )
    p_beta = predict_third_plane(
        dataclasses.replace(split, cov_a=split.cov_a_beta), carrier, ZETA
    )
    same_pred = (
        np.array_equal(p_data.predicted, base["prediction"].predicted)
        and np.array_equal(p_beta.predicted, base["prediction"].predicted)
    )
    _say(f"SAME carrier, same split, only cov_a replaced: predicted identical "
         f"{same_pred}; measured identical "
         f"{np.array_equal(p_data.measured, base['prediction'].measured)}; error identical "
         f"{np.array_equal(p_data.prediction_error, base['prediction'].prediction_error)}")
    cov_data = np.asarray(p_data.cov_predicted, dtype=float)
    cov_beta = np.asarray(p_beta.cov_predicted, dtype=float)
    resid = cov_pred - (cov_data + cov_beta)
    scale = float(np.max(np.abs(cov_pred)))
    _say(f"additivity  cov_pred - (cov_a_data part + cov_a_beta part): max|resid| "
         f"{float(np.max(np.abs(resid))):.6e}  ({float(np.max(np.abs(resid))) / scale:.3e} of "
         f"max|cov_pred| {scale:.6e})  -> {'ADDITIVE' if float(np.max(np.abs(resid))) <= 1e-12 * max(scale, 1e-300) else 'NOT ADDITIVE'}")

    shares = []
    for k in range(N):
        tb = float(np.trace(cov_beta[k]))
        tt = float(np.trace(cov_pred[k]))
        shares.append(tb / tt if tt > 0.0 else float("nan"))
    _say(f"share       median trace(cov_a_beta part) / trace(cov_pred) "
         f"{float(np.median(shares)):.9f}   (cov_a_data part "
         f"{1.0 - float(np.median(shares)):.3e})")
    _say()
    _say(f"{'k':>3} {'ang_pred':>9} {'ang_beta':>9} {'ang_data':>9} {'ang_b':>9} "
         f"{'ang_d':>9} {'tr_beta/tr_pred':>16}")

    ang = {"pred": [], "beta": [], "data": [], "beta_pred": [], "data_pred": []}
    for k in range(N):
        vt = _principal(c_truth[k])
        v_pred = _principal(cov_pred[k])
        v_beta = _principal(cov_beta[k])
        v_data = _principal(cov_data[k])
        row = {
            "pred": _angle_deg(vt, v_pred),
            "beta": _angle_deg(vt, v_beta),
            "data": _angle_deg(vt, v_data),
            "beta_pred": _angle_deg(v_beta, v_pred),
            "data_pred": _angle_deg(v_data, v_pred),
        }
        for key, value in row.items():
            ang[key].append(value)
        _say(f"{k:>3} {row['pred']:>9.3f} {row['beta']:>9.3f} {row['data']:>9.3f} "
             f"{row['beta_pred']:>9.3f} {row['data_pred']:>9.3f} {shares[k]:>16.9f}")

    _say()
    labels = (
        ("pred", "angle(cov_pred,       C_truth)"),
        ("beta", "angle(cov_a_beta part, C_truth)"),
        ("data", "angle(cov_a_data part, C_truth)"),
        ("beta_pred", "angle(cov_a_beta part, cov_pred) "),
        ("data_pred", "angle(cov_a_data part, cov_pred) "),
    )
    summ = {}
    for key, label in labels:
        med, lo, hi = _summary(ang[key])
        summ[key] = (med, lo, hi)
        _say(f"{label}  median {med:7.3f} deg  p16 {lo:7.3f}  p84 {hi:7.3f}")
    _say()

    # -- (4) the verdict ------------------------------------------------------------------
    _say("-" * 78)
    _say("(4) VERDICT")
    _say("-" * 78)
    a_pred = summ["pred"][0]
    a_beta = summ["beta"][0]
    a_data = summ["data"][0]
    share = float(np.median(shares))
    _say("pre-registered rule, in order:")
    _say(f"  R1 angle(cov_pred, C_truth) <= {MATCH_ANGLE_DEG} deg          -> "
         "TRUTH_JACOBIAN_MATCHES_COVARIANCE")
    _say(f"  R2 else, beta share >= {BETA_SHARE_MIN} AND angle(cov_a_beta part, C_truth) > "
         f"{MATCH_ANGLE_DEG} deg -> TRUTH_AND_COVARIANCE_DIFFER_BETA_LEVER_ARM_IS <arm>")
    _say(f"  R3 else, beta share <  {BETA_SHARE_MIN}                        -> "
         "TRUTH_AND_COVARIANCE_DIFFER_COV_A_BETA_CONTRIBUTION_IS_WRONG")
    _say("  R4 else                                                    -> "
         "TRUTH_AND_COVARIANCE_DIFFER_UNEXPLAINED")
    _say()

    arm_value_mm = _mm(np.median(np.abs(armlen)))
    arm_str = f"{arm_value_mm:.4f}mm({arm_match if arm_match else 'NO_CANDIDATE_WITHIN_10PCT'})"

    if a_pred <= MATCH_ANGLE_DEG:
        verdict = "TRUTH_JACOBIAN_MATCHES_COVARIANCE"
        rule = "R1"
    elif share >= BETA_SHARE_MIN and a_beta > MATCH_ANGLE_DEG:
        verdict = f"TRUTH_AND_COVARIANCE_DIFFER_BETA_LEVER_ARM_IS {arm_str}"
        rule = "R2"
    elif share < BETA_SHARE_MIN:
        verdict = "TRUTH_AND_COVARIANCE_DIFFER_COV_A_BETA_CONTRIBUTION_IS_WRONG"
        rule = "R3"
    else:
        verdict = "TRUTH_AND_COVARIANCE_DIFFER_UNEXPLAINED"
        rule = "R4"

    _say(f"inputs      a_pred {a_pred:.3f} deg   a_beta {a_beta:.3f} deg   "
         f"a_data {a_data:.3f} deg   beta share {share:.9f}")
    _say(f"DECIDING_NUMBER  median angle(cov_pred, C_truth) = {a_pred:.6f} deg  (rule {rule})")
    _say(f"ARM              {arm_str}")
    _say()
    _say(f"VERDICT     {verdict}")
    _say()
    _say("NOT_A_VERDICT: analytic, one point, no trials; the label names the cause of a number")
    _say("measured by experiments/c12_nl_diag.py and withdraws nothing.  NO_VERDICT the")
    _say("estimator never calls request_validation_verdict.")
    _say(f"elapsed {time.time() - started:.3f} s")

    payload = {
        "disclaimers": DISCLAIMERS,
        "status": "ANALYTIC_DIAGNOSTIC",
        "radial_label": None,
        "fixture": {
            "n_freq": N,
            "freq_hz": [float(FREQ[0]), float(FREQ[-1])],
            "zeta_m": ZETA,
            "separation_m": D_REC,
            "supplier_d_m": D_M,
            "block_shape": list(BLOCK.shape),
            "block_rank": int(np.linalg.matrix_rank(BLOCK)),
            "sigma_min": float(SIGMA.min()),
            "sigma_max": float(SIGMA.max()),
            "h_rel": H_REL,
        },
        "anchor": {
            "zero_draw_relative_error": rel0,
            "chain_anchor_third_rel_err": chain.ANCHOR_THIRD_REL_ERR,
        },
        "section_1_jacobian_vs_cov_predicted": {
            "angle_median_deg": a_med,
            "angle_p16_deg": a_lo,
            "angle_p84_deg": a_hi,
            "angle_min_deg": float(min(angles_main)),
            "angle_max_deg": float(max(angles_main)),
            "median_sqrt_trace_ratio_truth_over_pred": float(np.median(trace_ratios)),
            "median_lambda_max_ratio_truth_over_pred": float(np.median(lam_t / lam_p)),
            "per_bin": [
                {
                    "k": k,
                    "lam_max_truth": truth_spectra[k][0],
                    "lam_min_truth": truth_spectra[k][1],
                    "lam_max_pred": pred_spectra[k][0],
                    "lam_min_pred": pred_spectra[k][1],
                    "angle_deg": float(angles_main[k]),
                    "sqrt_trace_ratio": float(trace_ratios[k]),
                }
                for k in range(N)
            ],
        },
        "section_2_lever_arm": {
            "definition": "r_k = J[k,k] / (1j * truth_k); armlen_k = -angle(r_k) / beta_k",
            "median_abs_r": float(np.median(abs_r)),
            "median_re_r": float(np.median(r_diag.real)),
            "median_abs_armlen_m": float(np.median(np.abs(armlen))),
            "arm_match": arm_match,
            "candidates": lever_rows,
            "per_bin": [
                {
                    "k": k,
                    "re_r": float(r_diag[k].real),
                    "im_r": float(r_diag[k].imag),
                    "abs_r": float(abs(r_diag[k])),
                    "angle_deg": math.degrees(float(np.angle(r_diag[k]))),
                    "armlen_m": float(armlen[k]),
                }
                for k in range(N)
            ],
        },
        "section_3_cov_a_decomposition": {
            "predicted_identical_under_cov_a_swap": bool(same_pred),
            "additive": bool(float(np.max(np.abs(resid))) <= 1e-12 * max(scale, 1e-300)),
            "additivity_max_abs_resid": float(np.max(np.abs(resid))),
            "beta_share_median": share,
            "angles_median_deg": {key: summ[key][0] for key in summ},
            "angles_p16_deg": {key: summ[key][1] for key in summ},
            "angles_p84_deg": {key: summ[key][2] for key in summ},
            "per_bin": [
                {
                    "k": k,
                    "angle_pred_truth_deg": float(ang["pred"][k]),
                    "angle_beta_truth_deg": float(ang["beta"][k]),
                    "angle_data_truth_deg": float(ang["data"][k]),
                    "angle_beta_pred_deg": float(ang["beta_pred"][k]),
                    "angle_data_pred_deg": float(ang["data_pred"][k]),
                    "beta_share": float(shares[k]),
                }
                for k in range(N)
            ],
        },
        "section_4_verdict": {
            "verdict": verdict,
            "rule": rule,
            "DECIDING_NUMBER": {
                "name": "median_angle_cov_pred_vs_C_truth_deg",
                "value": a_pred,
            },
            "inputs": {
                "a_pred_deg": a_pred,
                "a_beta_deg": a_beta,
                "a_data_deg": a_data,
                "beta_share": share,
            },
            "arm": arm_str,
        },
        "elapsed_s": time.time() - started,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    _say(f"wrote {OUT_JSON}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
