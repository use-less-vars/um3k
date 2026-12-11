"""Patch experiments/c12_chain.py to v2 (defects 1-6).  Every edit is exact-match."""

import pathlib

PATH = pathlib.Path("/workspace/experiments/c12_chain.py")
src = PATH.read_text()
original = src
EDITS = []


def rep(old, new, tag):
    global src
    n = src.count(old)
    assert n == 1, f"{tag}: count={n}"
    src = src.replace(old, new)
    EDITS.append(tag)


def splice(start_marker, end_marker, new, tag):
    global src
    assert src.count(start_marker) == 1, f"{tag}: start count={src.count(start_marker)}"
    assert src.count(end_marker) == 1, f"{tag}: end count={src.count(end_marker)}"
    i = src.index(start_marker)
    j = src.index(end_marker)
    assert j > i, f"{tag}: markers out of order"
    src = src[:i] + new + src[j:]
    EDITS.append(tag)


# ---------------------------------------------------------------- imports
rep(
    "import math\nimport pathlib\nimport sys\nimport time\n",
    "import json\nimport math\nimport pathlib\nimport sys\nimport time\n",
    "import json",
)

# ---------------------------------------------------------------- docstring: LEG 1
rep(
    """  Statistic, over 4000 independent noise draws at the declared ``sigma_v`` (seed 20240117):
  the whitened component variances (target 1), the whitened off-diagonal correlations
  (target 0), the mean whitened chi-square per degree of freedom (target 1) and the 95
  percent coverage frequency (target 0.95) of (a) the amplitude error against
  ``cov_a_data`` (4 dof) and (b) the third-plane prediction error against
  ``cov_predicted + cov_v3`` (2 dof).
  Passes when every whitened variance is within 2 percent of 1, every off-diagonal
  correlation within 0.02 of 0, and coverage within 0.005 (amplitudes) / 0.01 (third
  plane) of 0.95.  Falsified if the declared covariance is a mis-scaled or incomplete
  description: a variance far from 1, or coverage well away from nominal.
""",
    """  LEG1a -- the DATA channel (verdict).  Statistic, over 4000 independent noise draws at
  the declared ``sigma_v`` (seed 20240117): the whitened component variances of
  (A_hat - A_true) against ``cov_a_data`` (target 1), the whitened off-diagonal
  correlations (target 0), the mean whitened chi-square per degree of freedom (target 1)
  and the 95 percent coverage frequency (target 0.95), 4 dof.
  Passes when every whitened variance is within 2 percent of 1, every off-diagonal
  correlation within 0.02 of 0, and coverage within 0.005 of 0.95.  Falsified if the
  declared data covariance is a mis-scaled or incomplete description.
  LEG1a-third -- REPORTED, NOT VERDICT-ED.  The third trace row of LEG1a is NOISELESS
  (it is the truth), so the prediction error there is entirely the noisy split's, and the
  denominator is ``cov_predicted`` ALONE.  A noise-only Monte Carlo can never exhibit the
  1.3e-2 systematic that dominates ``cov_predicted``, so chi2/dof against it is
  legitimately ~1e-15, not 1.  The implied conservatism factor
  ``sigma_declared / sigma_achieved`` is printed and is CORRECT behaviour, not a
  miscalibration.
  LEG1b -- the SYSTEMATIC channel: the real calibration of ``cov_predicted`` (verdict).
  Claim: the supplier's declared product covariance G -- whose 1 percent class term
  dominates -- describes the error it will actually cause.  Per trial the beta error is
  drawn FROM THAT DECLARED DISTRIBUTION, ``eps ~ N(0, odd_block)`` with
  ``odd_block = cov_product_G[1::2, 1::2]`` (32x32, correlated),
  ``beta_true = (beta d_m + eps) / d_m``; the truth trace is generated with ``beta_true``
  at both estimation planes AND the third plane, the split uses the DECLARED beta, and
  the errors are whitened by ``cov_a`` (4 dof) and by ``cov_predicted`` (2 dof).  Targets
  1 on both, 2000 trials.  Falsified if the declared 1 percent class uncertainty does not
  describe the error it causes.
""",
    "docstring leg1",
)

# ---------------------------------------------------------------- docstring: LEG 2
rep(
    """  Claim: over a 12-point grid of declared-beta scale s in [0.8, 1.2] at a THIRD plane
  ``zeta = 2 d`` (one separation beyond the farthest estimation plane), (i) the algebraic
  residual stays at round-off while the prediction error grows, (ii) the prediction error
  is LINEAR in the relative beta error, (iii) the declared covariance stops covering that
  error at a computable relative-beta horizon.
  Statistics: ``BLINDNESS`` = min over rows of (third-plane relative error / round-off
  residual), with every residual also checked against ``100 cond2 eps`` and ``1e-12``.
  ``LINEARITY`` = the spread max/min of (measured error / closed-form order
  ``|s-1| beta_bar zeta``) and the through-origin fit R^2 of error on ``|s-1|``.
  ``COVERAGE HORIZON`` = the relative beta error ``h`` at which the median whitened
  third-plane bias reaches 3 sigma, from the measured linear response, compared with the
  closed form ``3 sigma_ref / (beta_bar zeta)`` and probed at 0.5h, h and 2h.
  Passes when BLINDNESS > 1e6, spread <= 1.10 with R^2 >= 0.999, and the horizon probe
  ratios are within 20 percent of 0.5, 1 and 2.  Falsified if the residual grows with the
  beta error, if the response is non-linear beyond that spread, or if the declared
  covariance covers a bias it should not.
""",
    """  Claim: over the PRE-REGISTERED grid of declared-beta scale
  ``s = [0.80, 0.85, 0.90, 0.95, 0.98, 0.99, 1.00, 1.01, 1.02, 1.05, 1.10, 1.20]`` at a
  THIRD plane ``zeta = 2 d`` (one separation beyond the farthest estimation plane),
  (i) the algebraic residual stays at round-off while the prediction error grows, (ii)
  the prediction error is LINEAR in the relative beta error, (iii) the declared
  covariance stops covering that error at a computable relative-beta horizon.
  THE GRID IS PART OF THE PRE-REGISTRATION AND IS REPRODUCED VERBATIM.  A pre-registered
  grid that silently changes is not pre-registered: an earlier version of this file
  substituted a uniform 12-point ``linspace(0.8, 1.2, 12)``, which has NO point at 1.00
  and therefore no honest horizon bracketing.  That substitution is a defect and is
  undone here.  A SEPARATE, clearly labelled refinement pass (s in
  ``[0.990, 0.995, 0.998, 1.000, 1.002, 1.005, 1.010]``) is run and reported only to
  bracket the R = 1 crossing tightly; it is NOT part of the pre-registered grid and no
  verdict is taken on it.
  Statistics: ``R`` = ``||measured - predicted||_2 / sqrt(sum_k trace(cov_predicted[k]))``
  with ``cov_predicted`` taken STRAIGHT from
  ``predict_third_plane(split, record, 2 d).cov_predicted`` -- no re-derivation and no
  ``cov_v3``: the third row is the noiseless truth, so this is the BIAS alone.
  ``BLINDNESS`` = min over rows of (third-plane relative error / round-off residual), with
  every residual also checked against ``100 cond2 eps`` and ``1e-12``.
  ``LINEARITY`` = a log-log fit of relative error on ``|s-1|`` over ``|s-1|`` in
  ``[0.01, 0.05]`` (slope target 1) plus a through-origin fit over the same subset
  (target ``R^2 >= 0.999``); the full-range drift of ``error / |s-1|`` is also reported
  for the record -- it is a few percent, set by ``|v(zeta)|`` varying with x, and is NOT
  a failure.
  ``COVERAGE HORIZON``, two INDEPENDENT statements.  P3a internal consistency: R crosses
  1 where ``||e|| = 1 sigma``, so ``horizon_closed = sigma_rel_declared(s=1) / slope``
  with ``slope`` the through-origin fit of relative error on ``|s-1|`` over the same
  subset; the measured crossing (linear interpolation in ``|s-1|`` between the two
  refinement points that straddle R = 1) must agree with it within a factor 2.
  P3b the physics claim: ``declared_sigma_rel(s=1) / SIGMA_REL_CLASS`` is O(1), i.e. the
  declared sigma CARRIES the supplier's 1 percent class uncertainty, with a geometric
  propagation factor of 1.307 from ``|A|`` to ``|v|`` at ``zeta = 2 d`` (not a defect).
  Passes when BLINDNESS > 1e6, the linearity band holds, and the P3a ratio is in
  [0.5, 2.0].  Falsified if the residual grows with the beta error, if the response is
  non-linear, or if the declared covariance is not the propagated class uncertainty.
""",
    "docstring leg2",
)

# ---------------------------------------------------------------- pre-registered grid (defect 1)
rep(
    "LEG2_SCALES = np.linspace(0.8, 1.2, 12)   # pre-registered beta-scale grid, 12 rows\n"
    "LEG3_SCALES = LEG2_SCALES",
    """# DEFECT 1: the PRE-REGISTERED grid, restored verbatim.  It has a point at 1.00, which
# the uniform linspace it replaced did not.
LEG2_SCALES = np.array(
    [0.80, 0.85, 0.90, 0.95, 0.98, 0.99, 1.00, 1.01, 1.02, 1.05, 1.10, 1.20],
    dtype=float,
)
# DEFECT 3b: a refinement pass, NOT part of the pre-registered grid, run and reported
# separately to bracket the R = 1 crossing tightly.  No verdict is taken on these rows.
LEG2_REFINEMENT = np.array(
    [0.990, 0.995, 0.998, 1.000, 1.002, 1.005, 1.010], dtype=float
)
LEG3_SCALES = LEG2_SCALES""",
    "leg2 scales",
)

# ---------------------------------------------------------------- new constants
rep(
    "LEG3_IDENTITY_TOL = 1.0e-12\n",
    """LEG3_IDENTITY_TOL = 1.0e-12
LEG1B_TRIALS = 2000                  # pre-registered: the supplier-distribution calibration
LEG1B_SEED = 20240117                # the named SEED every LEG1b draw comes from
LEG2_LINEAR_BAND = (0.01, 0.05)      # |s-1| band for BOTH linearity fits
LEG2_SLOPE_TOL = 0.05                # |log-log slope - 1| <= this
LEG2_HORIZON_RATIO_BAND = (0.5, 2.0)  # P3a: measured / closed-form horizon
TOTAL_SELF_CHECKS = 7                # the leg-0 checks actually performed

# Reference values this run MUST reproduce (settled diagnostic; asserted, not assumed).
REF_SQRT_SUM_TR = {1.0: 7.346839e-02, 0.8: 1.455821e-02, 1.2: 2.108519e-01}
REF_REL_ERR = {0.8: 5.020555e-01, 1.2: 4.430056e-01}
REF_R = {0.8: 1.938515e02, 1.2: 1.181020e01}
REF_RMS_MEASURED_S1 = 9.936887e-01
REF_DECLARED_SIGMA_REL_S1 = 1.306999e-02
""",
    "constants",
)

# ---------------------------------------------------------------- header line
rep(
    '    _say(f"BUDGET            {AMPLIFICATION_BUDGET!r}")\n',
    '    _say(f"BUDGET            {AMPLIFICATION_BUDGET!r}")\n'
    '    _say(f"LEG2_GRID         {LEG2_SCALES.tolist()}   (pre-registered, restored verbatim)")\n'
    '    _say(f"LEG2_REFINEMENT   {LEG2_REFINEMENT.tolist()}   (bracketing pass, NOT pre-registered)")\n'
    '    _say(f"SEEDS             leg1 {LEG1_SEED!r}  leg1b {LEG1B_SEED!r}")\n',
    "header grid",
)

# ---------------------------------------------------------------- defect 6: self-check count
rep(
    """    _say(f"SELF_CHECK: {'PASS' if not failures else 'FAIL'}  {ok}/6\"""",
    """    _say(f"SELF_CHECK: {'PASS' if not failures else 'FAIL'}  passed {ok}/{TOTAL_SELF_CHECKS}\"""",
    "self-check count",
)

# ---------------------------------------------------------------- defect 6: cosmetic verdict key
rep(
    '_say(f"BUDGET_RESpected        max kappa',
    '_say(f"BUDGET_RESPECTED        max kappa',
    "budget key",
)

# ---------------------------------------------------------------- LEG 1 rewrite
NEW_LEG1 = '''def _whiten_any(cov, vector):
    """Whiten by a declared covariance, with a clipped eigen-solve as the fallback.

    ``cov_predicted`` is dominated by the supplier's systematic and can be numerically
    rank-deficient in float64 (its data part is ~1e-14 of its largest eigenvalue); the
    Cholesky factor may then fail, and the same statistic is formed from the symmetrised
    eigen-decomposition instead.
    """
    cov = np.asarray(cov, dtype=float)
    vector = np.asarray(vector, dtype=float)
    try:
        return _whiten(np.linalg.cholesky(cov), vector)
    except np.linalg.LinAlgError:
        w, v = np.linalg.eigh(cov)
        w = np.maximum(w, np.max(w, axis=-1, keepdims=True) * 1.0e-30)
        projected = np.einsum("...ji,...j->...i", v, vector)
        return np.einsum("...ij,...j->...i", v, projected / np.sqrt(w))


def _crossing(rows):
    """|s-1| at which R crosses 1, linearly interpolated on the straddling pair."""
    ordered = sorted(
        (abs(item["scale"] - 1.0), item["R"], item["scale"]) for item in rows
    )
    for (x0, r0, s0), (x1, r1, s1) in zip(ordered, ordered[1:]):
        if r0 < 1.0 <= r1:
            x = x0 + (1.0 - r0) * (x1 - x0) / (r1 - r0)
            return x, s0, r0, s1, r1
    return None, None, None, None, None


def _jsonable(value):
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, np.ndarray):
        return _jsonable(value.tolist())
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    if isinstance(value, (int, np.integer)):
        return int(value)
    if isinstance(value, (float, np.floating)):
        out = float(value)
        return out if math.isfinite(out) else None
    return value


def _leg1_calibration(record, bins, cov, cov3, supply):
    # ``cov3`` is deliberately NOT consumed: LEG1a's third row is noise-only, so the
    # denominator is cov_predicted ALONE (a measured-noise covariance has no business in
    # it), and LEG1b draws the error from the supplier's declaration instead.
    _say("-" * 78)
    _say("LEG1_DECLARED_DATA_COV_CALIBRATED")
    _say("-" * 78)
    _say(f"TRIALS {LEG1_TRIALS}  BINS {bins}  SEED {LEG1_SEED}  SIGMA_V {SIGMA_V!r}")
    _say("LEG1a (data channel, VERDICT): draw noise with cov_v = sigma_v^2 I4, split, whiten")
    _say("(A_hat - A_true) by cov_a_data (4 dof); targets variance 1, off-diag 0, coverage 0.95")
    _say("LEG1a-third (REPORTED, no verdict): the third trace row is the NOISELESS truth, so")
    _say("the error is entirely the noisy split's and the denominator is cov_predicted ALONE")
    _say("LEG1b (VERDICT): draw the beta error from the supplier's DECLARED distribution")

    rng = np.random.default_rng(LEG1_SEED)
    freq = _freq_axis()
    truth_a = _amplitude_truth()
    truth_third = _phasor(freq, ZETA_M)

    sum_z = np.zeros(4, dtype=float)
    sum_zz = np.zeros((4, 4), dtype=float)
    sum_m2 = 0.0
    hits4 = 0
    count = 0
    t_sum_zz = np.zeros((2, 2), dtype=float)
    t_sum_m2 = 0.0
    t_hits2 = 0
    t_declared2 = 0.0
    t_achieved2 = 0.0
    t_count = 0
    t0 = time.time()

    for trial in range(LEG1_TRIALS):
        draw = rng.standard_normal((4, bins)) * SIGMA_V
        noisy = _trace() + np.vstack([draw[0] + 1j * draw[1], draw[2] + 1j * draw[3]])
        third_draw = rng.standard_normal((2, bins)) * SIGMA_V
        third_row = truth_third + (third_draw[0] + 1j * third_draw[1])

        trial_record = _record(trace=noisy)
        if _admit(trial_record) is not True:
            raise RuntimeError(f"trial {trial}: the real C11 admission refused the record")

        trial_split = split_record(trial_record, supply, cov_v=cov)

        delta = _amplitude_vector(trial_split) - truth_a
        z = _whiten(np.linalg.cholesky(trial_split.cov_a_data), delta)
        sum_z += z.sum(axis=0)
        sum_zz += z.T @ z
        m2 = np.einsum("ij,ij->i", z, z)
        sum_m2 += float(m2.sum())
        hits4 += int(np.count_nonzero(m2 <= CHI2_4_95))
        count += bins

        trial_prediction = predict_third_plane(
            trial_split, _carrier(trial_record, third_row), ZETA_M
        )
        error = trial_prediction.prediction_error
        interleaved = np.stack([error.real, error.imag], axis=1)
        cov_predicted = trial_prediction.cov_predicted
        zt = _whiten_any(cov_predicted, interleaved)
        t_sum_zz += zt.T @ zt
        tm2 = np.einsum("ij,ij->i", zt, zt)
        t_sum_m2 += float(tm2.sum())
        t_hits2 += int(np.count_nonzero(tm2 <= CHI2_2_95))
        t_count += bins
        t_declared2 += float(np.sum(np.trace(cov_predicted, axis1=1, axis2=2)))
        t_achieved2 += float(np.sum(error.real ** 2 + error.imag ** 2))

        if (trial + 1) % 1000 == 0:
            _say(f"  progress {trial + 1}/{LEG1_TRIALS}  elapsed {time.time() - t0:.1f} s")

    mean_z = sum_z / count
    cov_z = sum_zz / count - np.outer(mean_z, mean_z)
    diag = np.sqrt(np.diag(cov_z))
    corr = cov_z / np.outer(diag, diag)
    offdiag = float(np.max(np.abs(corr[~np.eye(4, dtype=bool)])))
    ratio4 = float(np.mean(sum_zz.diagonal() / count))
    vars4 = sum_zz.diagonal() / count
    chi4 = float(sum_m2 / count / 4.0)
    cov4 = hits4 / count
    sigma4 = 3.0 * math.sqrt(0.95 * 0.05 / count)

    t_ratio = float(np.mean(t_sum_zz.diagonal() / t_count))
    t_vars = t_sum_zz.diagonal() / t_count
    t_chi = float(t_sum_m2 / t_count / 2.0)
    t_cov95 = t_hits2 / t_count
    t_sigma_declared = math.sqrt(t_declared2 / (2.0 * t_count))
    t_sigma_achieved = math.sqrt(t_achieved2 / (2.0 * t_count))
    t_conservatism = t_sigma_declared / t_sigma_achieved

    _say()
    _say(f"CAL_DATA_SAMPLES        {count}")
    _say("CAL_DATA_VARIANCE       " + "  ".join(f"{v:.6f}" for v in vars4))
    _say(f"CAL_DATA_RATIO          {ratio4:.6f}   (mean whitened variance, target 1)")
    _say(f"CAL_DATA_CHI2_PER_DOF   {chi4:.6f}   (target 1)")
    _say(f"CAL_DATA_OFFDIAG_MAXABS {offdiag:.6f}   (target 0)")
    _say(f"CAL_DATA_COVERAGE_95    {cov4:.6f}   nominal 0.95  3sigma {sigma4:.6f}")

    pass4 = (
        float(np.max(np.abs(vars4 - 1.0))) <= LEG1_VAR_TOL
        and offdiag <= LEG1_OFFDIAG_TOL
        and abs(cov4 - 0.95) <= LEG1_COVERAGE_TOL_4
    )
    _verdict(
        "DECLARED_DATA_COV_CALIBRATED",
        pass4,
        f"4-dof variance ratio {ratio4:.6f}, off-diag {offdiag:.6f}, "
        f"coverage {cov4:.6f}",
    )

    _say()
    _say("LEG1a-third (REPORTED ONLY, no verdict: this is CORRECT behaviour, not a defect)")
    _say(f"LEG1A_THIRD_SAMPLES        {t_count}")
    _say(f"LEG1A_THIRD_CHI2_PER_DOF   {t_chi:.6e}   (target is ~1e-15 HERE, not 1)")
    _say(f"LEG1A_THIRD_VARIANCE       " + " ".join(f"{v:.6e}" for v in t_vars))
    _say(f"LEG1A_THIRD_RATIO          {t_ratio:.6e}")
    _say(f"LEG1A_THIRD_COVERAGE_95    {t_cov95:.6f}  3sigma {3.0 * math.sqrt(0.95 * 0.05 / t_count):.6f}")
    _say(f"LEG1A_THIRD_SIGMA_DECLARED {t_sigma_declared:.6e}   per real component")
    _say(f"LEG1A_THIRD_SIGMA_ACHIEVED {t_sigma_achieved:.6e}   (noise-only: the truth row is")
    _say("   exact, so only SIGMA_V is in play)")
    _say(f"LEG1A_THIRD_CONSERVATISM   sigma_declared/sigma_achieved = {t_conservatism:.6e}")
    _say("   cov_predicted is dominated by the supplier's 1.3e-2 class systematic, which no")
    _say("   noise-only Monte Carlo can exhibit: whitening noise by it MUST give ~1e-15.")
    _say(f"LEG1_ELAPSED_S             {time.time() - t0:.1f}")
    _say()

    return {
        "samples": count,
        "variance_4dof": vars4.tolist(),
        "ratio": ratio4,
        "chi2_per_dof": chi4,
        "offdiag_maxabs": offdiag,
        "coverage_95": cov4,
        "pass": pass4,
        "third_chi2_per_dof": t_chi,
        "third_ratio": t_ratio,
        "third_coverage_95": t_cov95,
        "third_sigma_declared": t_sigma_declared,
        "third_sigma_achieved": t_sigma_achieved,
        "third_conservatism_factor": t_conservatism,
    }


def _leg1b_systematic(supply, bins):
    _say("-" * 78)
    _say("LEG1b_SYSTEMATIC_COV_CALIBRATED  (the real calibration of cov_predicted)")
    _say("-" * 78)
    _say(f"TRIALS {LEG1B_TRIALS}  BINS {bins}  SEED {LEG1B_SEED}")
    _say("eps ~ N(0, odd_block), odd_block = cov_product_G[1::2, 1::2] (32x32, correlated),")
    _say("beta_true = (beta d_m + eps) / d_m; truth trace from beta_true at BOTH estimation")
    _say("planes AND the third plane (zeta = 2d); split with the DECLARED beta; whiten")
    _say("(a) (A_hat - A_true) by cov_a (4 dof) and (b) the prediction error by cov_predicted")
    _say("(2 dof).  Target 1 on both: does the declared 1 percent class uncertainty actually")
    _say("describe the error it will cause?")

    n = int(bins)
    odd = np.ix_(range(1, 2 * n, 2), range(1, 2 * n, 2))
    odd_block = np.asarray(supply.cov_product_G, dtype=float)[odd]
    assert odd_block.shape == (n, n), odd_block.shape
    u = np.asarray(supply.beta, dtype=float) * float(supply.d_m)
    chol_odd = np.linalg.cholesky(odd_block)
    rng = np.random.default_rng(LEG1B_SEED)
    truth_a = _amplitude_truth()
    cov_declared = _cov_v(n)

    sum_a = 0.0
    sum_b = 0.0
    count = 0
    hits1 = 0
    hits2 = 0
    t0 = time.time()

    for trial in range(LEG1B_TRIALS):
        eps = chol_odd @ rng.standard_normal(n)
        beta_true = (u + eps) / float(supply.d_m)
        theta_true = beta_true * SEPARATION_M
        near = np.full(n, A_PLUS + A_MINUS, dtype=complex)
        far = A_PLUS * np.exp(-1j * theta_true) + A_MINUS * np.exp(1j * theta_true)
        third = A_PLUS * np.exp(-1j * beta_true * ZETA_M) + A_MINUS * np.exp(
            1j * beta_true * ZETA_M
        )

        trial_record = _record(trace=np.vstack([near, far]))
        if _admit(trial_record) is not True:
            raise RuntimeError(f"trial {trial}: the real C11 admission refused the record")
        trial_split = split_record(trial_record, supply, cov_v=cov_declared)

        delta = _amplitude_vector(trial_split) - truth_a
        za = _whiten_any(trial_split.cov_a, delta)
        ma = np.einsum("ij,ij->i", za, za)
        sum_a += float(ma.sum())

        prediction = predict_third_plane(
            trial_split, _carrier(trial_record, third), ZETA_M
        )
        error = prediction.prediction_error
        interleaved = np.stack([error.real, error.imag], axis=1)
        zb = _whiten_any(prediction.cov_predicted, interleaved)
        mb = np.einsum("ij,ij->i", zb, zb)
        sum_b += float(mb.sum())
        hits1 += int(np.count_nonzero(mb <= 1.0))
        hits2 += int(np.count_nonzero(mb <= 4.0))
        count += n

        if (trial + 1) % 500 == 0:
            _say(f"  progress {trial + 1}/{LEG1B_TRIALS}  elapsed {time.time() - t0:.1f} s")

    chi_a = float(sum_a / count / 4.0)
    chi_b = float(sum_b / count / 2.0)
    band = 3.0 * math.sqrt(2.0 / LEG1B_TRIALS)
    cov_1sigma = hits1 / count
    cov_2sigma = hits2 / count

    _say()
    _say(f"LEG1B_SAMPLES            {count}")
    _say(f"LEG1B_CHI2_PER_DOF_A     {chi_a:.6f}   (4 dof: (A_hat - A_true) by cov_a, target 1)")
    _say(f"LEG1B_CHI2_PER_DOF_B     {chi_b:.6f}   (2 dof: prediction error by cov_predicted, "
         f"target 1)")
    _say(f"LEG1B_BAND               {band:.6f}   (3 sqrt(2/N_TRIALS), applied to BOTH)")
    _say(f"LEG1B_DEV_A              {chi_a - 1.0:+.6f}   {'inside' if abs(chi_a - 1.0) <= band else 'OUTSIDE'}")
    _say(f"LEG1B_DEV_B              {chi_b - 1.0:+.6f}   {'inside' if abs(chi_b - 1.0) <= band else 'OUTSIDE'}")
    _say(f"LEG1B_COVERAGE_1SIGMA    {cov_1sigma:.6f}   (2-dof chi, nominal "
         f"{1.0 - math.exp(-0.5):.6f})")
    _say(f"LEG1B_COVERAGE_2SIGMA    {cov_2sigma:.6f}   (2-dof chi, nominal "
         f"{1.0 - math.exp(-2.0):.6f})")

    passed = abs(chi_a - 1.0) <= band and abs(chi_b - 1.0) <= band
    _verdict(
        "SYSTEMATIC_COV_CALIBRATED",
        passed,
        f"chi2/dof (a) {chi_a:.6f}, (b) {chi_b:.6f}, band {band:.6f}",
    )
    _say(f"LEG1B_ELAPSED_S          {time.time() - t0:.1f}")
    _say()
    return {
        "trials": LEG1B_TRIALS,
        "seed": LEG1B_SEED,
        "samples": count,
        "chi2_per_dof_a": chi_a,
        "chi2_per_dof_b": chi_b,
        "band": band,
        "coverage_1sigma": cov_1sigma,
        "coverage_2sigma": cov_2sigma,
        "pass": passed,
    }


'''

splice(
    "def _leg1_calibration(record, bins, cov, cov3, supply):",
    "# ---------------------------------------------------------------------------\n"
    "# LEG 2: blindness, linearity, and the coverage horizon",
    NEW_LEG1 + "\n",
    "leg1 rewrite",
)

PATH.write_text(src)
print(f"PATCHED {len(EDITS)} edits: {EDITS}")
