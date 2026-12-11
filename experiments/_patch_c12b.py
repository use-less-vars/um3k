"""Patch part 2: LEG 2 rewrite (defects 1-4) and main().  Exact-match, asserted."""

import pathlib

PATH = pathlib.Path("/workspace/experiments/c12_chain.py")
src = PATH.read_text()
EDITS = []


def splice(start_marker, end_marker, new, tag):
    global src
    assert src.count(start_marker) == 1, f"{tag}: start count={src.count(start_marker)}"
    assert src.count(end_marker) == 1, f"{tag}: end count={src.count(end_marker)}"
    i = src.index(start_marker)
    j = src.index(end_marker)
    assert j > i, f"{tag}: out of order"
    src = src[:i] + new + src[j:]
    EDITS.append(tag)


NEW_LEG2 = '''def _leg2_row(record, bins, cov, scale):
    """One row of the leg-2 table: split with a mis-declared beta, predict the 3rd plane.

    DEFECT 2: ``cov_predicted`` is taken STRAIGHT from
    ``predict_third_plane(split, carrier, ZETA_M)`` -- no re-derivation, no ``cov_v3``, no
    re-scaled closed form -- and IS the denominator:
    ``R = ||measured - predicted||_2 / sqrt(sum_k trace(cov_predicted[k]))``.
    """
    freq = _freq_axis()
    truth_third = _phasor(freq, ZETA_M)
    carrier = _carrier(record, truth_third)
    eps = float(np.finfo(float).eps)

    split = split_record(record, _supply(beta_scale=scale), cov_v=cov)
    prediction = predict_third_plane(split, carrier, ZETA_M)
    error = prediction.prediction_error
    measured = prediction.measured
    cov_predicted = prediction.cov_predicted

    sqrt_sum_tr_cov = math.sqrt(
        float(np.sum(np.trace(cov_predicted, axis1=1, axis2=2)))
    )
    norm_error = float(np.linalg.norm(error))
    measured_norm = float(np.linalg.norm(measured))
    rms_measured = math.sqrt(float(np.mean(np.abs(measured) ** 2)))
    relative_error = norm_error / measured_norm
    roundoff = float(np.max(split.roundoff_residual_rel))
    cond2 = float(np.max(split.cond2))

    return {
        "scale": float(scale),
        "cond2": cond2,
        "roundoff": roundoff,
        "bound": 100.0 * cond2 * eps,
        "relative_error": relative_error,
        "norm_error": norm_error,
        "measured_norm": measured_norm,
        "rms_measured": rms_measured,
        "sqrt_sum_tr_cov": sqrt_sum_tr_cov,
        "declared_sigma_rel": sqrt_sum_tr_cov / measured_norm,
        "R": norm_error / sqrt_sum_tr_cov,
        "blind": (relative_error / roundoff) if roundoff > 0.0 else math.inf,
    }


def _leg2(record, bins, cov, cov3):
    # ``cov3`` is deliberately NOT consumed anywhere below: the third row is the noiseless
    # truth, so the denominator of R is cov_predicted ALONE (defect 2).
    _say("-" * 78)
    _say("LEG2_BLINDNESS_LINEARITY_COVERAGE")
    _say("-" * 78)
    _say("PRE-REGISTERED grid (restored verbatim, a point exists at s = 1.00):")
    _say("  s = [0.80, 0.85, 0.90, 0.95, 0.98, 0.99, 1.00, 1.01, 1.02, 1.05, 1.10, 1.20]")
    _say("theta_z = s beta zeta at zeta = 2d; the trace is generated with the HONEST beta,")
    _say("the supply declares beta scaled by s.  Third measurement: the noiseless truth, so")
    _say("what is measured is the BIAS alone.")
    _say("R = ||measured - predicted||_2 / sqrt(sum_k trace(cov_predicted[k])), with")
    _say("cov_predicted straight from predict_third_plane(split, record, 2d) (no cov_v3).")
    _say()
    rows = [_leg2_row(record, bins, cov, float(s)) for s in LEG2_SCALES]
    by_scale = {item["scale"]: item for item in rows}

    header = (
        f"{'s':>8} {'cond2_max':>10} {'roundoff':>11} {'bound':>11} "
        f"{'err_rel':>11} {'sqrt_tr_cov':>13} {'dec_sig_rel':>13} {'R':>13} {'err/ro':>11}"
    )
    _say(header)
    _say("-" * len(header))
    for item in rows:
        _say(
            f"{item['scale']:>8.4f} {item['cond2']:>10.6f} {item['roundoff']:>11.4e} "
            f"{item['bound']:>11.4e} {item['relative_error']:>11.4e} "
            f"{item['sqrt_sum_tr_cov']:>13.6e} {item['declared_sigma_rel']:>13.6e} "
            f"{item['R']:>13.6e} {item['blind']:>11.3e}"
        )
    _say()

    # --- reference values this run MUST reproduce
    _say("REFERENCE_VALUES  (settled diagnostic; MATCH/MISMATCH asserted, not assumed)")
    ref_ok = True

    def _cmp(name, scale, measured, expected):
        nonlocal ref_ok
        same = abs(measured - expected) <= 1.0e-6 * abs(expected)
        ref_ok = ref_ok and same
        _say(f"REF_{name:<18} s={scale:<4} expected {expected:.6e}  measured {measured:.6e}"
             f"  {'MATCH' if same else 'MISMATCH'}")
        return same

    for scale in sorted(REF_SQRT_SUM_TR):
        _cmp("SQRT_SUM_TR_COV", scale, by_scale[scale]["sqrt_sum_tr_cov"],
             REF_SQRT_SUM_TR[scale])
    for scale in sorted(REF_REL_ERR):
        _cmp("REL_ERR", scale, by_scale[scale]["relative_error"], REF_REL_ERR[scale])
    for scale in sorted(REF_R):
        _cmp("R", scale, by_scale[scale]["R"], REF_R[scale])
    _cmp("RMS_MEASURED", 1.0, by_scale[1.0]["rms_measured"], REF_RMS_MEASURED_S1)
    _cmp("DECLARED_SIGMA_REL", 1.0, by_scale[1.0]["declared_sigma_rel"],
         REF_DECLARED_SIGMA_REL_S1)
    _say(f"REFERENCE_STATUS        {'ALL_MATCH' if ref_ok else 'MISMATCH_PRESENT'}")
    _say()

    # --- blindness
    worst_roundoff = max(item["roundoff"] for item in rows)
    worst_bound = max(item["bound"] for item in rows)
    bound_ok = all(item["roundoff"] <= item["bound"] for item in rows)
    blind_min = min(item["blind"] for item in rows if math.isfinite(item["blind"]))
    blind_ok = worst_roundoff <= 1.0e-12 and bound_ok and blind_min >= LEG2_BLIND_MIN
    _say(f"BLIND_MAX_RESIDUAL      {worst_roundoff:.4e}   bound 100*cond2*eps "
         f"{worst_bound:.4e}   {'within' if bound_ok else 'EXCEEDS'}")
    _say(f"BLIND_MIN_ERR_OVER_RO   {blind_min:.4e}   required > {LEG2_BLIND_MIN:.1e}")
    _verdict("BLINDNESS_CONFIRMED", blind_ok,
             f"residual <= {worst_roundoff:.3e}, err/roundoff >= {blind_min:.3e}")

    # --- linearity (defect 4): two independent fits on |s-1| in [0.01, 0.05]
    all_delta = np.array([abs(item["scale"] - 1.0) for item in rows], dtype=float)
    all_err = np.array([item["relative_error"] for item in rows], dtype=float)
    lo, hi = LEG2_LINEAR_BAND
    mask = (all_delta >= lo - 1.0e-12) & (all_delta <= hi + 1.0e-12)
    x = all_delta[mask]
    y = all_err[mask]
    subset_scales = [item["scale"] for item, keep in zip(rows, mask) if keep]

    lx = np.log(x)
    ly = np.log(y)
    slope_ll = float(np.sum((lx - lx.mean()) * (ly - ly.mean()))
                     / np.sum((lx - lx.mean()) ** 2))
    intercept_ll = float(ly.mean() - slope_ll * lx.mean())
    fitted_ll = intercept_ll + slope_ll * lx
    r2_ll = float(1.0 - np.sum((ly - fitted_ll) ** 2) / np.sum((ly - ly.mean()) ** 2))

    slope_to = float(y @ x / (x @ x))
    r2_to = float(1.0 - np.sum((y - slope_to * x) ** 2) / np.sum(y ** 2))

    linear_ok = abs(slope_ll - 1.0) <= LEG2_SLOPE_TOL and r2_to >= LEG2_R2_MIN
    _say(f"LINEAR_SUBSET           |s-1| in [{lo}, {hi}]: s = "
         f"{[round(v, 4) for v in subset_scales]}   ({x.size} points)")
    _say(f"LINEAR_LOGLOG_SLOPE     {slope_ll:.6f}   required |slope-1| <= "
         f"{LEG2_SLOPE_TOL!r}")
    _say(f"LINEAR_LOGLOG_INTERCEPT {intercept_ll:.6f}")
    _say(f"LINEAR_LOGLOG_R2        {r2_ll:.12f}   (in log space)")
    _say(f"LINEAR_ORIGIN_SLOPE     {slope_to:.6f}   (through-origin, rel. error per unit "
         f"rel. beta error)")
    _say(f"LINEAR_ORIGIN_R2        {r2_to:.12f}   required >= {LEG2_R2_MIN!r}")
    finite = all_delta > 0.0
    drift = all_err[finite] / all_delta[finite]
    _say(f"FULLRANGE_ERR_PER_DELTA [{drift.min():.6f}, {drift.max():.6f}]  max/min "
         f"{drift.max() / drift.min():.6f}   (s in [0.8, 1.2], FOR THE RECORD)")
    _say("   the full-range drift of err/|s-1| is a few percent and is set by |v(zeta)| =")
    _say("   |A+ e^-j theta + A- e^+j theta| varying with x across the band.  It is a real")
    _say("   geometric effect, NOT a linearity failure; the fits above decide the verdict.")
    _verdict("SENSITIVITY_LINEAR", linear_ok,
             f"log-log slope {slope_ll:.6f}, through-origin R2 {r2_to:.10f}")

    # --- the coverage horizon: two INDEPENDENT statements (defect 3)
    sigma_rel_1 = by_scale[1.0]["declared_sigma_rel"]
    horizon_closed = sigma_rel_1 / slope_to

    _say()
    _say("REFINEMENT_PASS (NOT part of the pre-registered grid; bracketing only, no verdict)")
    _say(f"  s = {LEG2_REFINEMENT.tolist()}")
    ref_rows = [_leg2_row(record, bins, cov, float(s)) for s in LEG2_REFINEMENT]
    ref_header = (
        f"{'s':>9} {'sqrt_tr_cov':>14} {'dec_sig_rel':>14} {'err_rel':>14} {'R':>14}"
    )
    _say("  " + ref_header)
    _say("  " + "-" * len(ref_header))
    for item in ref_rows:
        _say(f"  {item['scale']:>9.4f} {item['sqrt_sum_tr_cov']:>14.6e} "
             f"{item['declared_sigma_rel']:>14.6e} {item['relative_error']:>14.6e} "
             f"{item['R']:>14.6e}")
    crossing, s_lo, r_lo, s_hi, r_hi = _crossing(ref_rows)
    _say()

    if crossing is None:
        _say("P3a_MEASURED_CROSSING   n/a   (no straddling pair in the refinement pass)")
        ratio = math.nan
        p3a = False
    else:
        ratio = crossing / horizon_closed
        p3a = LEG2_HORIZON_RATIO_BAND[0] <= ratio <= LEG2_HORIZON_RATIO_BAND[1]
        _say(f"P3a_STRADDLING_PAIR     s {s_lo:.4f} (R {r_lo:.6e})  and  s {s_hi:.4f} "
             f"(R {r_hi:.6e})")
        _say(f"P3a_MEASURED_CROSSING   |s-1| = {crossing:.6e}   (linear interpolation, R = 1)")
    _say(f"P3a_SIGMA_REL_AT_S1     {sigma_rel_1:.6e}   (declared relative 1-sigma, s = 1.0 row)")
    _say(f"P3a_SLOPE               {slope_to:.6f}   (through-origin, rel. error per unit "
         f"rel. beta error)")
    _say(f"P3a_HORIZON_CLOSED      {horizon_closed:.6e}   (= sigma_rel(s=1) / slope)")
    _say(f"P3a_RATIO               " + ("n/a" if not math.isfinite(ratio) else f"{ratio:.6f}")
         + f"   band {list(LEG2_HORIZON_RATIO_BAND)}")
    _say("   R crosses 1 where ||e|| = 1 sigma: measured crossing vs the closed form above.")
    _verdict("P3A_HORIZON_INTERNAL_CONSISTENCY", p3a,
             "ratio " + ("n/a" if not math.isfinite(ratio) else f"{ratio:.4f}"))

    ratio_class = sigma_rel_1 / SIGMA_REL_CLASS
    band_lo, band_hi = LEG2_HORIZON_RATIO_BAND
    p3b = band_lo <= ratio_class <= band_hi
    _say(f"P3b_DECLARED_SIGMA_REL  {sigma_rel_1:.6f}")
    _say(f"P3b_SIGMA_REL_CLASS     {SIGMA_REL_CLASS!r}")
    _say(f"P3b_RATIO               {ratio_class:.6f}   (band [{band_lo}, {band_hi}]: the declared")
    _say("   sigma must be the O(1) propagated image of the 1 percent class uncertainty)")
    _say(f"DECLARED_SIGMA_CARRIES_CLASS_UNCERTAINTY={'yes' if p3b else 'no'}")
    _say(f"GEOMETRIC_FACTOR        {ratio_class:.6f}   (the O(1) propagation factor from |A|")
    _say("   to |v| at zeta = 2d: a geometric factor, not a defect)")
    _verdict("DECLARED_SIGMA_CARRIES_CLASS_UNCERTAINTY", p3b,
             f"ratio {ratio_class:.6f}")

    _verdict(
        "LEG2_MATCHES",
        blind_ok and linear_ok and p3a and p3b,
        f"blind {blind_ok}, linear {linear_ok}, P3a {p3a}, P3b {p3b}",
    )
    _say()
    return {
        "rows": rows,
        "refinement": ref_rows,
        "reference_status": ref_ok,
        "blind_min_err_over_roundoff": blind_min,
        "linear_loglog_slope": slope_ll,
        "linear_loglog_r2": r2_ll,
        "linear_origin_slope": slope_to,
        "linear_origin_r2": r2_to,
        "fullrange_drift": [float(drift.min()), float(drift.max())],
        "p3a_measured_crossing": crossing,
        "p3a_horizon_closed": horizon_closed,
        "p3a_ratio": ratio,
        "p3b_ratio": ratio_class,
    }


'''

splice(
    "def _leg2_response(record, bins, cov, cov3):",
    "# ---------------------------------------------------------------------------\n"
    "# LEG 3: the amplification measures are one statement up to an exact factor",
    NEW_LEG2,
    "leg2 rewrite",
)

NEW_MAIN = '''def main():
    _header()
    record, bins, cov, cov3, supply, split, prediction, self_ok = _leg0_self_check()
    leg1 = _leg1_calibration(record, bins, cov, cov3, supply)
    leg1b = _leg1b_systematic(supply, bins)
    leg2 = _leg2(record, bins, cov, cov3)
    _leg3()

    _say("=" * 78)
    _say("SUMMARY")
    _say("=" * 78)
    for name, passed, detail in VERDICTS:
        _say(f"  {'PASS' if passed else 'FAIL'}  {name:<36} {detail}")
    _say()
    _say(f"NOTE_RESIDUAL_IS_NOT_VALIDATION  the two-plane residual stays at "
         f"{ANCHOR_ROUNDOFF:.4e} for every beta on the grid: it is round-off, not a fit")
    _say(f"NOTE_NO_VERDICT                 no call in this chain passed "
         f"request_validation_verdict; the refusal is armed and printed in leg 0")
    _say(f"ELAPSED_S {time.time() - _T_START:.1f}")
    all_ok = self_ok and all(passed for _, passed, _ in VERDICTS)
    status = "ALL_VERDICTS_PASS" if all_ok else "SOME_VERDICT_FAILED"
    _say(f"CHAIN_STATUS {status}")

    payload = {
        "elapsed_s": time.time() - _T_START,
        "seeds": {"leg0": None, "leg1": LEG1_SEED, "leg1b": LEG1B_SEED},
        "leg2_preregistered_scales": LEG2_SCALES.tolist(),
        "leg2_refinement_scales": LEG2_REFINEMENT.tolist(),
        "reference_values": {
            "sqrt_sum_tr_cov": {str(k): v for k, v in REF_SQRT_SUM_TR.items()},
            "rel_err": {str(k): v for k, v in REF_REL_ERR.items()},
            "R": {str(k): v for k, v in REF_R.items()},
            "rms_measured_s1": REF_RMS_MEASURED_S1,
            "declared_sigma_rel_s1": REF_DECLARED_SIGMA_REL_S1,
            "all_match": bool(leg2["reference_status"]),
        },
        "leg1a_data": leg1,
        "leg1b_systematic": leg1b,
        "leg2": leg2,
        "verdicts": [{"name": n, "pass": p, "detail": d} for n, p, d in VERDICTS],
        "chain_status": status,
    }
    out = pathlib.Path(__file__).with_name("c12_chain.json")
    out.write_text(json.dumps(_jsonable(payload), indent=2, sort_keys=True) + "\\n",
                   encoding="utf-8")
    _say(f"JSON_WRITTEN {out}")
    return 0 if all_ok else 1


'''

splice(
    "def main():",
    'if __name__ == "__main__":',
    NEW_MAIN,
    "main rewrite",
)

PATH.write_text(src)
print(f"PATCHED {len(EDITS)} edits: {EDITS}")
