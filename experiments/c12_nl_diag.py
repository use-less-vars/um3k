#!/usr/bin/env python3
"""experiments/c12_nl_diag.py -- D0..D3 diagnostic for the N=4000 NONLINEAR_COVERAGE run.

WHAT THIS IS NOT.  It is not a verdict, it withdraws nothing, it repairs nothing, and it
never passes ``request_validation_verdict``.  ``experiments/c12_nonlinear.json`` stands
exactly as written; this file only explains why its numbers look the way they do.

THE QUESTION.  At N = 4000 (seed 20240117) the strong-direction statistic was healthy
(median Var(e.u_max)/lambda_max = 0.4918) while the STRUCTURE was not: the empirical 2x2
per bin has lambda_max ~5.5x the first-order lambda_max, the null direction moves by
1.78e-2 where first order predicts exactly 0, and the anisotropy spans ~14 decades.  Two
explanations survive:

  (H1) PHYSICS.  The first-order (delta-method) propagation is directionally wrong for a
       1 percent class systematic, and its error is only SECOND order in that systematic
       -- so at O(1e-2) the measured error has already left the linear cone.
  (H2) TRUTH-GENERATOR BUG.  The drawn perturbation does not reach the truth the way the
       Monte Carlo says it does: a fixture defect, not a physics limit.

D0  FIXTURE GATE.  eps = 0, one trial, NO sampling: the Monte Carlo path must reproduce
    the chain's own path to roundoff, and the truth-side GammaSupply must be the chain's
    object field for field.  If it is not, every number below is about a different
    fixture and the 4000-trial run is void -- the script prints D0_FAIL and stops.
D1  SCALE SWEEP.  C12_NL_SCALE in (1, 1e-1, 1e-2, 1e-3) multiplies the DRAWN beta error;
    the DECLARED cov_product_G is untouched.  If the propagated direction and magnitude
    are right in the linear limit, the measured error must approach u_max and
    trace(emp)/trace(cov_predicted) must approach 1 as the scale falls, with the error
    growing like the scale.
D2  PERTURBATION SIZE.  beta * d_m in radians, the odd-block per-component sigma, and
    their ratio -- the number that says whether O(1e-2) is "linear" at all.
D3  ONE SENTENCE, computed from D1, plus the number that decides it.

Every statistic is computed from the fixture's own functions -- ``nl._trial`` for the
Monte Carlo side, ``chain._admitted_record`` / ``split_record`` / ``predict_third_plane``
for the chain side.  Nothing is re-typed from the tests.
"""

from __future__ import annotations

import dataclasses
import json
import math
import os
import pathlib
import sys
import time

import numpy as np

_HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(_HERE.parents[1]))
sys.path.insert(0, str(_HERE.parent))

import c12_chain as chain  # noqa: E402  the fixture, reused verbatim
import c12_nonlinear as nl  # noqa: E402  the Monte Carlo it explains
from emfit.c12_inversion import predict_third_plane, split_record  # noqa: E402

FREQ = chain._freq_axis()
BETA_DECLARED = chain._beta_of(FREQ)
DECLARED_SUPPLY = chain._supply()
COV_V = chain._cov_v(nl.N_FREQ)
ODD_BLOCK = np.asarray(DECLARED_SUPPLY.cov_product_G, dtype=float)[1::2, 1::2]

DIAG_TRIALS = max(1, nl._env_int("C12_NL_DIAG_N", 2000))
SCALES = (1.0, 1.0e-1, 1.0e-2, 1.0e-3)

D0_EPS_TOL = 1.0e-13           # |e|_max / |predicted|_max at eps = 0
D0_COV_TOL = 1.0e-13           # relative disagreement between the two cov_predicted paths
D0_SUPPLY_TOL = 0.0            # the supply objects must agree EXACTLY, field for field

# Fields that are PROVENANCE, not fixture content: they must be allowed to differ,
# ``derivation_source`` above all.  The truth-side supply really is built by
# c12_nonlinear.py (not by the test generator) and saying so is the honest answer;
# forcing the string to match would be forging provenance.  Every numeric and array
# field is still required to be EXACT, and a difference anywhere else still fails D0.
PROVENANCE_FIELDS = frozenset({"derivation_source"})

ANGLE_TOL_DEG = 15.0           # "the propagated direction is right" in the linear limit
TRACE_BAND = (0.5, 2.0)        # "the propagated magnitude is right" in the linear limit
SLOPE_BAND = (0.85, 1.15)      # mean |e| must grow like the scale


def _say(text=""):
    print(text, flush=True)


def _rel(a, b):
    """max|a - b| / max|b| -- a difference in units of the reference's own largest entry."""
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    if a.shape != b.shape:
        return math.inf
    num = float(np.max(np.abs(a - b))) if a.size else 0.0
    denom = float(np.max(np.abs(b))) if b.size else 0.0
    if denom == 0.0:
        return 0.0 if num == 0.0 else math.inf
    return num / denom


def _chol():
    try:
        return np.linalg.cholesky(ODD_BLOCK), 0.0
    except np.linalg.LinAlgError:
        jitter = 1.0e-18 * float(np.max(np.diag(ODD_BLOCK)))
        return np.linalg.cholesky(ODD_BLOCK + jitter * np.eye(ODD_BLOCK.shape[0])), jitter


def _chain_reference():
    """The chain's OWN path to cov_predicted and the third-plane phasor, at declared beta."""
    record = chain._admitted_record()
    split = split_record(record, DECLARED_SUPPLY, cov_v=COV_V)
    return predict_third_plane(
        split, chain._carrier(record, chain._phasor(FREQ, nl.ZETA_M)), nl.ZETA_M
    )


# ---------------------------------------------------------------------------
# D0 -- the fixture gate
# ---------------------------------------------------------------------------

def _d0(chol):
    _say("=" * 78)
    _say("D0  FIXTURE GATE -- does the Monte Carlo path reproduce the CHAIN path at eps=0?")
    _say("=" * 78)

    round_trip = (BETA_DECLARED * nl.SUPPLIER_D_M) / nl.SUPPLIER_D_M
    round_trip_rel = _rel(round_trip, BETA_DECLARED)
    _say(f"ROUND_TRIP  (beta*d_m)/d_m vs beta   rel diff {round_trip_rel:.3e}")
    _say("  (an eps=0 draw is EXACTLY zero, but the d_m multiply-then-divide round trip is")
    _say("   not bit-exact in binary; that is the floor this gate can resolve, so the gate")
    _say("   is a TOLERANCE at 1e-13 and the bit-identity of the arrays is reported too)")

    interleaved, cov_mc = nl._trial(
        0, FREQ, BETA_DECLARED, np.zeros_like(chol), COV_V, DECLARED_SUPPLY
    )
    prediction = _chain_reference()
    cov_ref = np.asarray(prediction.cov_predicted, dtype=float)
    comp_ref = np.concatenate([prediction.predicted.real, prediction.predicted.imag])

    cov_rel = _rel(cov_mc, cov_ref)
    cov_bit = bool(np.array_equal(cov_mc, cov_ref))
    e_abs_max = float(np.max(np.abs(interleaved)))
    pred_abs_max = float(np.max(np.abs(comp_ref)))
    ratio = e_abs_max / pred_abs_max
    rms_ratio = float(np.sqrt(np.mean(interleaved ** 2)) / np.sqrt(np.mean(comp_ref ** 2)))

    _say("(a) PREDICTION ERROR AT eps=0     (it must be roundoff and nothing else)")
    _say(f"    max|e|                 {e_abs_max:.6e}   m")
    _say(f"    max|predicted|         {pred_abs_max:.6e}   m")
    _say(f"    |e|_max/|predicted|_max   {ratio:.6e}   bound {D0_EPS_TOL:.1e}")
    _say(f"    rms|e|/rms|predicted|     {rms_ratio:.6e}   (same ratio, rms form)")

    _say("(b) cov_predicted, MONTE CARLO PATH vs CHAIN PATH")
    _say(f"    max rel diff           {cov_rel:.6e}   bound {D0_COV_TOL:.1e}")
    _say(f"    bit-identical          {cov_bit}   (informational: the d_m round trip is the")
    _say("                            last-ulp difference, above)")
    _say(f"    max|cov|               {float(np.max(np.abs(cov_ref))):.6e}   m^2")

    _say("(c) TRUTH-SIDE GammaSupply, nl._supply_at(declared beta) vs chain._supply()")
    left = nl._supply_at(BETA_DECLARED)
    right = DECLARED_SUPPLY
    rows = []
    all_equal = True
    for field in dataclasses.fields(left):
        a = getattr(left, field.name)
        b = getattr(right, field.name)
        if isinstance(a, np.ndarray) or isinstance(b, np.ndarray):
            aa = np.asarray(a)
            bb = np.asarray(b)
            equal = aa.shape == bb.shape and bool(np.array_equal(aa, bb))
            if aa.shape == bb.shape and aa.dtype.kind in "fc" and aa.size:
                detail = f"max|d| {float(np.max(np.abs(aa - bb))):.3e}"
            else:
                detail = "shape/dtype differs" if not equal else "exact"
        else:
            equal = bool(a == b)
            detail = "exact" if equal else f"{a!r} != {b!r}"
        all_equal = all_equal and equal
        numeric = isinstance(a, np.ndarray) or isinstance(b, np.ndarray) or (
            isinstance(a, (int, float)) and not isinstance(a, bool)
        )
        rows.append({"field": field.name, "equal": equal, "detail": detail,
                     "content": bool(numeric)})
    for row in rows:
        if row["field"] in ("g", "G", "cov_product_G", "beta", "freq_hz") or not row["equal"]:
            _say(f"    {row['field']:<22} {'SAME' if row['equal'] else 'DIFFERS':<8} "
                 f"{row['detail']}")
    content = [r for r in rows if r["content"]]
    content_ok = all(r["equal"] for r in content)
    provenance = [r for r in rows if not r["content"]]
    differing = [r["field"] for r in rows if not r["equal"]]
    unexplained = [f for f in differing if f not in PROVENANCE_FIELDS]
    _say(f"    content fields         {len(content)}  (arrays and numbers)  "
         f"all exact: {content_ok}")
    _say(f"    provenance fields      {len(provenance)}  (strings -- allowed to differ)")
    if differing:
        _say(f"    DIFFERING FIELDS       {', '.join(differing)}")
    if unexplained:
        _say(f"    UNEXPLAINED DIFFS      {', '.join(unexplained)}  <-- these FAIL D0")
    _say("    NOTE the only allowed difference is a provenance string, not content:")
    _say("    this supply IS built by c12_nonlinear.py and says so, the chain's says")
    _say("    'tests/test_c12_inversion.py generator'.  Forcing the string to match")
    _say("    would forge provenance, so the gate is applied to content and the")
    _say("    string is printed instead.")

    anchor = float(getattr(chain, "ANCHOR_THIRD_REL_ERR", math.nan))
    anchor_rel = (
        abs(rms_ratio - anchor) / anchor
        if anchor and math.isfinite(anchor) and anchor != 0.0
        else math.nan
    )
    _say("(d) CROSS-CHECK against the chain's own roundoff anchor")
    _say(f"    chain.ANCHOR_THIRD_REL_ERR             {anchor:.16e}")
    _say(f"    this run's rms|e|/rms|predicted|       {rms_ratio:.16e}")
    _say(f"    rel diff                               {anchor_rel:.3e}"
         + ("   MATCH" if anchor_rel <= 1.0e-12 else "   MISMATCH"))

    passed = (
        (ratio <= D0_EPS_TOL)
        and (cov_rel <= D0_COV_TOL)
        and content_ok
        and not unexplained
    )
    _say()
    _say(f"D0_PASS  {passed}")
    if not passed:
        _say("D0_FAIL -- the Monte Carlo is not running the chain's fixture.  D1/D2/D3 are")
        _say("NOT run, and every number in c12_nonlinear.json is void: a Monte Carlo of a")
        _say("different fixture says nothing about C11's.")
        _say()
    return {
        "round_trip_rel": round_trip_rel,
        "eps_zero_error_max": e_abs_max,
        "predicted_max": pred_abs_max,
        "error_over_predicted": ratio,
        "rms_error_over_predicted": rms_ratio,
        "cov_rel_diff": cov_rel,
        "cov_bit_identical": cov_bit,
        "cov_max_abs": float(np.max(np.abs(cov_ref))),
        "supply_fields": rows,
        "supply_content_exact": bool(content_ok),
        "supply_all_exact": bool(all_equal),
        "supply_differing_fields": differing,
        "supply_unexplained_fields": unexplained,
        "provenance_fields": sorted(PROVENANCE_FIELDS),
        "anchor_third_rel_err": anchor,
        "anchor_rel_diff": anchor_rel,
        "tol": {"eps": D0_EPS_TOL, "cov": D0_COV_TOL},
        "passed": bool(passed),
    }


# ---------------------------------------------------------------------------
# D1 -- the scale sweep
# ---------------------------------------------------------------------------

def _draw(chol, n_trials):
    """N trials of the REAL Monte Carlo path, at whatever chol it is handed."""
    errors = np.empty((n_trials, nl.N_FREQ, 2), dtype=float)
    covs = np.empty((n_trials, nl.N_FREQ, 2, 2), dtype=float)
    for trial_index in range(n_trials):
        interleaved, cov = nl._trial(
            trial_index, FREQ, BETA_DECLARED, chol, COV_V, DECLARED_SUPPLY
        )
        errors[trial_index] = interleaved
        covs[trial_index] = cov
    return errors, covs


def _stats(errors, covs):
    trials = int(errors.shape[0])
    cov_mean = covs.mean(axis=0)
    cov_spread = float(np.max([_rel(covs[t], cov_mean) for t in range(trials)])) if trials else 0.0

    w, v = np.linalg.eigh(cov_mean)
    lam_max = w[:, 1]
    lam_min = w[:, 0]
    u_max = v[:, :, 1]
    u_min = v[:, :, 0]

    emp = np.einsum("tni,tnj->nij", errors, errors) / float(trials)
    emp_w, emp_v = np.linalg.eigh(emp)
    v_emp = emp_v[:, :, 1]

    e_strong = np.einsum("tni,ni->tn", errors, u_max)
    e_null = np.einsum("tni,ni->tn", errors, u_min)

    var_strong_bins = np.mean(e_strong ** 2, axis=0)
    ratio_bins = var_strong_bins / lam_max

    dot = np.abs(np.einsum("ni,ni->n", v_emp, u_max))
    angle_deg = np.degrees(np.arccos(np.clip(dot, -1.0, 1.0)))

    trace_emp = float(np.sum(np.trace(emp, axis1=1, axis2=2)))
    trace_pred = float(np.sum(np.trace(cov_mean, axis1=1, axis2=2)))
    mean_lam_max = float(np.mean(lam_max))

    return {
        "trials": trials,
        "trace_emp": trace_emp,
        "trace_pred": trace_pred,
        "trace_ratio": trace_emp / trace_pred if trace_pred else math.nan,
        "strong_ratio_median": float(np.median(ratio_bins)),
        "strong_ratio_p16": float(np.percentile(ratio_bins, 16.0)),
        "strong_ratio_p84": float(np.percentile(ratio_bins, 84.0)),
        "strong_ratio_bins": [float(x) for x in ratio_bins],
        "angle_median_deg": float(np.median(angle_deg)),
        "angle_p16_deg": float(np.percentile(angle_deg, 16.0)),
        "angle_p84_deg": float(np.percentile(angle_deg, 84.0)),
        "angle_bins_deg": [float(x) for x in angle_deg],
        "energy_fraction_in_u_max": float(var_strong_bins.sum() / trace_emp) if trace_emp else math.nan,
        "mean_abs_e": float(np.mean(np.abs(errors))),
        "mean_abs_e_null": float(np.mean(np.abs(e_null))),
        "mean_abs_e_null_over_sqrt_lam_max": float(np.mean(np.abs(e_null)) / math.sqrt(mean_lam_max)),
        "mean_abs_e_over_sqrt_lam_max": float(np.mean(np.abs(errors)) / math.sqrt(mean_lam_max)),
        "emp_lam_max_median": float(np.median(emp_w[:, 1])),
        "pred_lam_max_median": float(np.median(lam_max)),
        "emp_over_pred_lam_max": float(np.median(emp_w[:, 1]) / np.median(lam_max)),
        "pred_lam_min_median": float(np.median(lam_min)),
        "pred_anisotropy_span": float(np.max(lam_max) / np.min(lam_min)) if np.min(lam_min) > 0 else math.inf,
        "cov_between_trial_spread": cov_spread,
        "scale_factors": None,
    }


def _print_scale_row(scale, stats, elapsed_s):
    _say(f"SCALE {scale:<8g} N {stats['trials']}  elapsed {elapsed_s:.1f}s")
    _say(f"  trace(emp)/trace(cov_predicted)              {stats['trace_ratio']:.4f}")
    _say(f"  median Var(e.u_max)/lambda_max               {stats['strong_ratio_median']:.4f}"
         f"   [p16 {stats['strong_ratio_p16']:.4f}, p84 {stats['strong_ratio_p84']:.4f}]")
    _say(f"  angle(emp principal, u_max)   deg            {stats['angle_median_deg']:.2f}"
         f"   [p16 {stats['angle_p16_deg']:.2f}, p84 {stats['angle_p84_deg']:.2f}]")
    _say(f"  energy fraction inside u_max                 {stats['energy_fraction_in_u_max']:.4f}")
    _say(f"  mean |e . u_null|                            {stats['mean_abs_e_null']:.6e}   m")
    _say(f"  mean |e|                                     {stats['mean_abs_e']:.6e}   m"
         f"   / sqrt(mean lambda_max) = {stats['mean_abs_e_over_sqrt_lam_max']:.4e}")
    _say(f"  emp lambda_max / first-order lambda_max      {stats['emp_over_pred_lam_max']:.4f}"
         f"   (emp {stats['emp_lam_max_median']:.4e} vs {stats['pred_lam_max_median']:.4e})")
    _say(f"  cov_predicted spread across trials           {stats['cov_between_trial_spread']:.3e}")
    _say()


def _d1(chol):
    _say("=" * 78)
    _say("D1  SCALE SWEEP -- shrink the DRAWN beta error, leave the DECLARED covariance")
    _say("=" * 78)
    _say(f"N {DIAG_TRIALS} per scale, seed {nl.NL_SEED} (the same named seed every draw comes")
    _say("from), scales " + ", ".join(f"{s:g}" for s in SCALES))
    _say(f"NOTE  N = {DIAG_TRIALS} against PER_BIN_MIN_TRIALS = {nl.PER_BIN_MIN_TRIALS}: the")
    _say("      per-bin statistics are AT the stated floor of resolvability, not above it;")
    _say("      the 16/84 percentiles over 32 bins are given for exactly that reason.")
    _say()

    rows = []
    for scale in SCALES:
        t0 = time.perf_counter()
        errors, covs = _draw(chol * scale, DIAG_TRIALS)
        stats = _stats(errors, covs)
        stats["scale"] = float(scale)
        stats["elapsed_s"] = time.perf_counter() - t0
        stats.pop("scale_factors", None)
        rows.append(stats)
        _print_scale_row(scale, stats, stats["elapsed_s"])
    return rows


# ---------------------------------------------------------------------------
# D2 -- how big is the perturbation
# ---------------------------------------------------------------------------

def _d2():
    _say("=" * 78)
    _say("D2  PERTURBATION SIZE -- is O(1e-2) a linear regime at all?")
    _say("=" * 78)
    theta = BETA_DECLARED * nl.SUPPLIER_D_M
    sigma = np.sqrt(np.diag(ODD_BLOCK))
    rel = sigma / theta
    _say(f"beta * d_m   radians        min {np.min(theta):.6e}   max {np.max(theta):.6e}")
    _say(f"odd-block per-component sd  min {np.min(sigma):.6e}   max {np.max(sigma):.6e}")
    _say(f"sd / (beta*d_m)             min {np.min(rel):.6e}   median {np.median(rel):.6e}"
         f"   max {np.max(rel):.6e}")
    _say(f"declared SIGMA_REL_CLASS    {nl.SIGMA_REL_CLASS:.6e}   "
         f"ratio median / class {np.median(rel) / nl.SIGMA_REL_CLASS:.4f}")
    _say("so each bin's phase error is the ARGUMENT of a 1 percent amplitude error: the")
    _say("delta-method term is ~1e-2 rad, its quadratic remainder ~5e-5 rad -- a factor")
    _say(f"{np.median(rel):.1e}/{0.5 * np.median(rel) ** 2:.1e} = "
         f"{np.median(rel) / (0.5 * np.median(rel) ** 2):.1f} below it, in the phase alone.")
    _say()
    return {
        "beta_d_m_rad": {"min": float(np.min(theta)), "max": float(np.max(theta))},
        "odd_block_sigma": {"min": float(np.min(sigma)), "max": float(np.max(sigma))},
        "sigma_over_beta_d_m": {
            "min": float(np.min(rel)),
            "median": float(np.median(rel)),
            "max": float(np.max(rel)),
        },
        "sigma_rel_class": float(nl.SIGMA_REL_CLASS),
        "ratio_median_over_class": float(np.median(rel) / nl.SIGMA_REL_CLASS),
        "quadratic_remainder_median_rad": float(0.5 * np.median(rel) ** 2),
    }


# ---------------------------------------------------------------------------
# D3 -- one sentence, computed
# ---------------------------------------------------------------------------

def _d3(rows):
    """Which hypothesis the sweep supports, computed from the sweep, in one sentence.

    The magnitude test is done where the DECLARED sigma actually lives (scale 1), NOT at the
    smallest scale: a first-order error grows like the scale while cov_predicted stays put,
    so trace(emp)/trace(cov_predicted) MUST fall like scale^2 in a healthy first-order
    fixture.  Testing that ratio at scale 1e-3 would call every correct propagation broken.
    The linear-limit test is therefore the DIRECTION (angle to u_max, and the fraction of the
    error energy inside it) plus the scaling exponent of mean |e| with the scale.
    """
    scales = np.array([r["scale"] for r in rows], dtype=float)
    mean_e = np.array([r["mean_abs_e"] for r in rows], dtype=float)
    angles = np.array([r["angle_median_deg"] for r in rows], dtype=float)
    fractions = np.array([r["energy_fraction_in_u_max"] for r in rows], dtype=float)
    smallest = rows[int(np.argmin(scales))]
    declared_scale = rows[int(np.argmax(scales))]
    window = scales <= 1.0e-1
    slope = (
        float(np.polyfit(np.log(scales[window]), np.log(mean_e[window]), 1)[0])
        if int(window.sum()) >= 2 else math.nan
    )

    direction_ok = smallest["angle_median_deg"] <= ANGLE_TOL_DEG
    direction_stable = float(np.max(angles) - np.min(angles)) <= 5.0
    magnitude_ok = TRACE_BAND[0] <= declared_scale["trace_ratio"] <= TRACE_BAND[1]
    first_order = SLOPE_BAND[0] <= slope <= SLOPE_BAND[1]

    if direction_ok and magnitude_ok:
        tag = "PHYSICS_LINEAR_LIMIT_RECOVERED"
        sentence = (
            "The first-order propagation is recovered in its own linear limit -- at scale "
            "{s_min:g} the error lies {angle:.2f} deg from u_max with "
            "{frac:.3f} of its energy inside it, and at the declared sigma trace(emp)/"
            "trace(cov_predicted) = {trace:.3f} -- so the N=4000 incoherence is the "
            "truth generator's genuine second-order response at the declared 1 percent "
            "systematic: PHYSICS, not a bug."
        ).format(s_min=float(np.min(scales)), angle=smallest["angle_median_deg"],
                 frac=smallest["energy_fraction_in_u_max"],
                 trace=declared_scale["trace_ratio"])
    elif first_order:
        tag = "DEFECT_FIRST_ORDER_IN_THE_PERTURBATION_BUT_DIRECTIONALLY_WRONG"
        sentence = (
            "The error is FIRST order in the drawn perturbation (mean |e| grows like the "
            "scale^{slope:.3f}) yet it never lies where the propagation points -- {angle:.2f} "
            "deg from u_max with only {frac:.3f} of its energy inside it at scale {s_min:g}, "
            "{angle_declared:.2f} deg at the declared sigma, and the angle is CONSTANT to "
            "{stable:.2f} deg across three decades of scale -- so this is NOT a second-order "
            "physics limit at O(1e-2) but a first-order disagreement between the truth "
            "generator and the propagation map: it is one of those two that is wrong, and the "
            "deciding number is the scale-invariant {angle:.2f} deg against a first-order "
            "prediction of 0 deg."
        ).format(slope=slope, angle=smallest["angle_median_deg"],
                 frac=smallest["energy_fraction_in_u_max"], s_min=float(np.min(scales)),
                 angle_declared=declared_scale["angle_median_deg"],
                 stable=float(np.max(angles) - np.min(angles)))
    else:
        tag = "DEFECT_ERROR_DOES_NOT_TRACK_THE_PERTURBATION"
        sentence = (
            "The error does not even track the drawn perturbation (log-log slope {slope:.3f} "
            "against 1, band {band}), so it is not the declared systematic that produces it "
            "and the truth generator is the suspect; the deciding number is the slope "
            "{slope:.3f} with mean |e| = {e_large:.3e} m at scale {s_large:g} and "
            "{e_small:.3e} m at scale {s_small:g}."
        ).format(slope=slope, band=SLOPE_BAND, e_large=declared_scale["mean_abs_e"],
                 s_large=float(np.max(scales)), e_small=smallest["mean_abs_e"],
                 s_small=float(np.min(scales)))

    _say("=" * 78)
    _say("D3  ONE SENTENCE")
    _say("=" * 78)
    _say(f"D3_VERDICT             {tag}")
    _say(f"D3_LOGLOG_SLOPE        {slope:.4f}   (mean |e| against the scale, scales <= 1e-1)")
    _say(f"D3_ANGLE_SPREAD_DEG    {float(np.max(angles) - np.min(angles)):.2f}   "
         "(max - min of the per-scale median angle)")
    _say(f"D3_ENERGY_FRAC_U_MAX   " + " ".join(f"{s:g}:{f:.3f}" for s, f in zip(scales, fractions)))
    _say(f"D3_TRACE_RATIO         " + " ".join(
        f"{s:g}:{r['trace_ratio']:.4g}" for s, r in zip(scales, rows)))
    _say("  (a healthy first-order error grows like the scale while cov_predicted is fixed,")
    _say("   so this ratio MUST fall like scale^2; it is read at the DECLARED sigma only)")
    _say(sentence)
    _say()
    return {
        "tag": tag,
        "sentence": sentence,
        "loglog_slope": slope,
        "angle_spread_deg": float(np.max(angles) - np.min(angles)),
        "angle_by_scale": {f"{s:g}": float(a) for s, a in zip(scales, angles)},
        "energy_fraction_by_scale": {f"{s:g}": float(f) for s, f in zip(scales, fractions)},
        "trace_ratio_by_scale": {f"{s:g}": r["trace_ratio"] for s, r in zip(scales, rows)},
        "deciding": {
            "angle_deg_smallest_scale": smallest["angle_median_deg"],
            "smallest_scale": float(np.min(scales)),
            "trace_ratio_declared_scale": declared_scale["trace_ratio"],
            "first_order": bool(first_order),
            "direction_ok": bool(direction_ok),
            "direction_stable": bool(direction_stable),
            "magnitude_ok_at_declared_scale": bool(magnitude_ok),
        },
        "thresholds": {
            "angle_tol_deg": ANGLE_TOL_DEG,
            "trace_band_at_declared_scale": list(TRACE_BAND),
            "slope_band": list(SLOPE_BAND),
            "angle_stability_deg": 5.0,
        },
    }


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def main():
    json_path = _HERE.with_name("c12_nl_diag.json")
    _say("=" * 78)
    _say("experiments/c12_nl_diag.py -- DIAGNOSTIC, NOT A RESULT")
    _say("=" * 78)
    _say("NOTHING here is a verdict: it withdraws no number, amends no number and repairs no")
    _say("number in experiments/c12_nonlinear.json.  NO_VERDICT the estimator never passes")
    _say("request_validation_verdict, and this file has no estimator to validate.")
    _say(f"fixture          {nl.N_FREQ} bins {nl.F_LO_HZ:.3e}..{nl.F_HI_HZ:.3e} Hz, "
         f"ZETA_M {nl.ZETA_M:.6e} m, SUPPLIER_D_M {nl.SUPPLIER_D_M:.6e} m")
    _say(f"perturbation     the DECLARED cov_product_G odd block, sigma_rel_class "
         f"{nl.SIGMA_REL_CLASS:.3e}; only its DRAWN realisation is ever scaled below")
    _say()

    chol, jitter = _chol()
    _say(f"CHOLESKY         {ODD_BLOCK.shape}  rank {np.linalg.matrix_rank(ODD_BLOCK)}  "
         f"sqrt(max eig) {math.sqrt(float(np.max(np.linalg.eigvalsh(ODD_BLOCK)))):.6e}"
         + (f"  (jitter {jitter:.3e})" if jitter else ""))
    _say()

    d0 = _d0(chol)
    payload = {
        "status": "DIAGNOSTIC_NOT_A_VERDICT",
        "trials_per_scale": DIAG_TRIALS,
        "scales": list(SCALES),
        "d0": d0,
    }
    if not d0["passed"]:
        payload["d1"] = None
        payload["d2"] = None
        payload["d3"] = None
        json_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n",
                             encoding="utf-8")
        _say(f"JSON_WRITTEN {json_path}")
        return 2

    d1 = _d1(chol)
    d2 = _d2()
    d3 = _d3(d1)
    payload["d1"] = d1
    payload["d2"] = d2
    payload["d3"] = d3
    payload["radial_statistic_label"] = nl.RADIAL_LABEL
    json_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n",
                         encoding="utf-8")
    _say(f"JSON_WRITTEN {json_path}")
    _say(f"NO_VERDICT  {payload['status']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
