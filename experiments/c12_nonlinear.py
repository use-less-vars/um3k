"""experiments/c12_nonlinear.py -- the NONLINEAR coverage Monte Carlo (ex-LEG1b).

WHAT THIS FILE IS
-----------------
``experiments/c12_chain.py`` used to carry LEG 1b: a systematic-calibration claim for
``cov_predicted``.  It drew the beta error from the supplier's declared distribution,
generated a truth trace at ``beta_true``, split at the DECLARED ``beta``, and then
whitened the achieved error by ``cov_predicted`` -- a FIRST-ORDER propagation.  Dividing
an error by a first-order covariance assumes the linearity that the claim was supposed to
be testing: the beta error enters the trace through ``exp(-j beta zeta)``, which is not
linear in ``beta`` at this separation.  LEG 1b has therefore MOVED here, is no longer
measured inside ``c12_chain.py`` (that file now only echoes this script's JSON), and is
re-derived below without the assumption.

SPEC (kept here so it survives; this docstring is the pre-registration)
----------------------------------------------------------------------
PHYSICS, in order, per trial -- nothing is simplified:

1. The declared beta uncertainty lives in the odd rows of the supply's
   ``cov_product_G``: ``odd_block = cov_product_G[1::2, 1::2]`` (32x32, correlated, the
   supplier's 1 percent class term dominating).  ONE Cholesky of that block at start-up
   (tiny jitter only if it refuses).  Per trial ``eps = L @ randn(32)`` and
   ``beta_true = (beta * d_m + eps) / d_m``.
2. The truth trace is built FULLY NONLINEARLY at ``beta_true``: the ``GammaSupply`` is
   rebuilt so that ``g == 1j*beta_true`` and ``G[1::2] == beta_true*d_m`` hold EXACTLY,
   and ``cov_product_g`` is rebuilt with it.  ``TEM_VELOCITY`` is NEVER scaled -- it feeds
   the supply and the truth alike, so scaling it would cancel itself out and manufacture
   a fake null.  Truth rows: both estimation planes AND the third plane at ``zeta = 2 d``.
3. The estimator sees the DECLARED beta: ``split_record(record, supply_at_declared_beta,
   cov_v=...)`` then ``predict_third_plane(split, carrier, zeta_m)``.  Data came from
   ``beta_true``; the estimator did not.
4. ``request_validation_verdict`` is never passed (in this file or anywhere it calls).

PLUMBING (mandatory, this is why the leg moved out of the chain)
---------------------------------------------------------------
* Env knobs: ``C12_NL_N`` (default 4000), ``C12_NL_SEED`` (default 20240117),
  ``C12_NL_STATE`` (default ``experiments/c12_nonlinear_state.npz``),
  ``C12_NL_RESUME`` (default 1), ``C12_NL_CHUNK`` (default 100).
* Raw per-trial vectors are appended to the npz state after every chunk, atomically
  (``.tmp`` then ``os.replace``), so a killed run resumes at the exact trial index.  The
  per-trial draw is seeded ``SeedSequence([SEED, trial])``, so the resuming process makes
  the SAME draw for a given trial index as the process that started the run.
* On resume the stored seed and N are verified; a mismatch is refused, never silently
  averaged.
* Progress line every chunk, flushed: ``[trial 1200/4000  elapsed 34.2s  eta 79.9s]``.
* Final JSON: ``experiments/c12_nonlinear.json`` with ``n_trials``, ``trials``, ``seed``,
  ``elapsed_s``, ``per_trial_s``, ``per_bin``, ``aggregate``, ``verdicts``,
  ``withdrawn_note`` and the ``headline``/``headline_lines`` pair that
  ``c12_chain.py``'s LEG1b pointer echoes.

RADIAL STATISTIC -- read the label
----------------------------------
``sqrt(e^T cov_predicted^-1 e)`` is printed and exported as
RADIAL_STATISTIC_NOT_A_CONFIDENCE_REGION_BY_DEFAULT.  It is a scalar radial summary of a
2-D error in a covariance whose anisotropy spans ~15 decades; a radial quantile against
the chi2(2)/Rayleigh reference is NOT a per-direction confidence region and may not be
quoted as one.  The direction-resolved ratios are what carry the claim.

WITHDRAWN (carried forward from c12_chain.py, same wording)
----------------------------------------------------------
Four numbers from an earlier revision are NOT results of this file: ``R = 2.9255e8``,
``COVERAGE_HORIZON_DELTA = 2.08e-9``, a third-plane whitened variance of ``0.499215``,
and the horizon they implied.  CAUSE: the denominator there was built from
``cov_a_data`` ALONE.  ``cov_a_data`` holds only ``SIGMA_V`` (the data channel), while the
third row is the NOISELESS truth, so its prediction error carries the supplier's 1 percent
class systematic as well -- a denominator ~1.5e6 times too small, hence an R of 1e8.
"""

from __future__ import annotations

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

import c12_chain as chain  # noqa: E402  the fixture, reused verbatim (see provenance below)
from emfit.c12_inversion import predict_third_plane, split_record  # noqa: E402
from emfit.gamma_supply import GammaSupply, cov_product_g  # noqa: E402

# ---------------------------------------------------------------------------
# Provenance: the fixture is NOT re-typed, it is taken from c12_chain.py, which in turn
# copies it verbatim from tests/test_c12_inversion.py:60-265.  Same bins, same declared
# supply, same generating truth, same separation, so the numbers here are comparable to
# LEG 1a / LEG 2 / LEG 3 to the bit.
# ---------------------------------------------------------------------------

F_LO_HZ = chain.F_LO_HZ                  # 4.8e9
F_HI_HZ = chain.F_HI_HZ                  # 5.2e9
N_FREQ = chain.N_FREQ                    # 32
TEM_VELOCITY_M_PER_S = chain.TEM_VELOCITY_M_PER_S   # 2.0e8 (never scaled, see spec)
SEPARATION_M = chain.SEPARATION_M        # 12e-3, the record's d
SUPPLIER_D_M = chain.SUPPLIER_D_M        # 10e-3, the supplier's d_m
SIGMA_D_REL = chain.SIGMA_D_REL          # 1e-3
SIGMA_REL_DISC = chain.SIGMA_REL_DISC    # 1e-4
SIGMA_REL_CLASS = chain.SIGMA_REL_CLASS  # 1e-2, the term that dominates
CORR_LEN_HZ = chain.CORR_LEN_HZ
SIGMA_V = chain.SIGMA_V                  # 1e-9
A_PLUS = chain.A_PLUS                    # 0.8 - 0.35j
A_MINUS = chain.A_MINUS                  # 0.25 - 0.11j
ZETA_M = chain.ZETA_M                    # 2 * d

# This script's own pre-registered constants.
NL_TRIALS = 4000                     # pre-registered trial count (same as old LEG1b)
NL_SEED = 20240117                   # the named seed every draw comes from
NL_CHUNK = 100
LAMBDA_RATIO_FLOOR = 1.0e-6          # "strong subspace" = lambda > FLOOR * lambda_max
STRONG_VAR_BAND = (0.5, 2.0)         # empirical / first-order variance, strong direction
PER_BIN_MIN_TRIALS = 2000            # below this a per-bin variance ratio is not resolvable
STRONG_COVERAGE_TOL = 0.02           # |coverage - 0.95| for the calibrated subspace
CHI2_1_95 = 3.841458820694124        # chi-square, 1 dof, 0.95 quantile
RAYLEIGH_68_27 = 1.515               # sqrt(chi2(2)) quantiles, the radial reference
RAYLEIGH_95 = 2.448
RAYLEIGH_99 = 3.035

RADIAL_LABEL = "RADIAL_STATISTIC_NOT_A_CONFIDENCE_REGION_BY_DEFAULT"

WITHDRAWN_NOTE = {
    "R": 2.9255e8,
    "COVERAGE_HORIZON_DELTA": 2.08e-9,
    "third_plane_whitened_variance": 0.499215,
    "status": "withdrawn, not a result of this file",
    "cause": (
        "the denominator was built from cov_a_data ALONE (~1.5e6 times too small): the "
        "third row is the noiseless truth, so the prediction error carries the "
        "supplier's 1 percent class systematic as well, and cov_a_data holds SIGMA_V only"
    ),
}


def _say(text=""):
    print(text, flush=True)


def _env_int(name, default):
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return int(default)
    return int(raw.strip())


def _env_flag(name, default):
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return bool(default)
    return raw.strip().lower() not in ("0", "false", "no", "off", "")


def _env_float(name, default):
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return float(default)
    return float(raw.strip())


# ---------------------------------------------------------------------------
# Fixtures that must be rebuilt AT beta_true (c12_chain.py builds all of them at a
# declared beta, which is exactly what the estimator side needs and the truth side cannot
# use).  Same kwargs, same classes, same constructor -- only ``beta`` is an argument.
# ---------------------------------------------------------------------------

def _supply_at(beta_true, freq=None, d_m=SUPPLIER_D_M):
    """``chain._supply`` with ``beta`` as an argument, so g and G hold beta_true exactly."""
    freq = chain._freq_axis() if freq is None else np.asarray(freq, dtype=float)
    beta = np.asarray(beta_true, dtype=float)
    n = int(beta.size)
    stacked = np.zeros(2 * n, dtype=float)
    stacked[1::2] = beta * d_m
    cov = cov_product_g(
        freq, beta, d_m, SIGMA_D_REL, SIGMA_REL_DISC, SIGMA_REL_CLASS, CORR_LEN_HZ
    )
    return GammaSupply(
        freq_hz=freq,
        beta=beta,
        d_m=d_m,
        g=1j * beta,
        G=stacked,
        cov_product_G=cov,
        derivation_class=chain.gs.DERIVATION_CLASS_ANALYTIC_MODEL,
        derivation_source="experiments/c12_nonlinear.py, a declared model",
        lineage=frozenset(),
        independence_basis=chain.gs.INDEPENDENCE_BASIS_RECORD_IDS_DISJOINT_ONLY,
        shared_channels_checked=None,
        cross_covariance=None,
        product_form=chain.gs.PRODUCT_FORM_DIAGONAL_PRODUCT,
        freq_bin_correlation=chain.gs.FREQ_BIN_CORRELATION_CORRELATED_BINS,
        label=chain.gs.LABEL_MODEL_SYNTHETIC,
        lossy_claimed=False,
        band=(F_LO_HZ, F_HI_HZ),
        sigma_d_rel=SIGMA_D_REL,
        sigma_rel_disc=SIGMA_REL_DISC,
        sigma_rel_class=SIGMA_REL_CLASS,
        corr_len_hz=CORR_LEN_HZ,
    )


def _phasor_at(freq_hz, zeta_m, beta_true):
    """``v(zeta) = A+ exp(-j beta zeta) + A- exp(+j beta zeta)`` at the TRUE beta."""
    theta = np.asarray(beta_true, dtype=float) * zeta_m
    return A_PLUS * np.exp(-1j * theta) + A_MINUS * np.exp(1j * theta)


def _trace_at(freq_hz, beta_true):
    """Two estimation rows generated FULLY NONLINEARLY at ``beta_true``."""
    near = np.full(freq_hz.size, A_PLUS + A_MINUS, dtype=complex)
    far = _phasor_at(freq_hz, SEPARATION_M, beta_true)
    return np.vstack([near, far])


# ---------------------------------------------------------------------------
# State: chunked, restartable, atomic
# ---------------------------------------------------------------------------

def _load_state(path, n_target, seed, resume):
    if not path.exists():
        return None
    if not resume:
        _say(f"STATE_IGNORED           {path} exists but C12_NL_RESUME=0: starting over")
        return None
    with np.load(path, allow_pickle=False) as data:
        stored_seed = int(data["seed"])
        stored_n = int(data["n_target"])
        done = int(data["trials_done"])
        errors = np.array(data["errors"], dtype=float)
        cov = np.array(data["cov_predicted"], dtype=float)
    if stored_seed != seed:
        raise SystemExit(
            f"REFUSED: {path} was drawn with seed {stored_seed}, this run asks for {seed}. "
            "Delete the state or set C12_NL_SEED to the stored value; mixing draws is not "
            "allowed."
        )
    if stored_n != n_target:
        raise SystemExit(
            f"REFUSED: {path} targets {stored_n} trials, this run asks for {n_target}. "
            "Resume with the stored N or delete the state."
        )
    if errors.shape[0] != done:
        raise SystemExit(
            f"REFUSED: {path} says {done} trials but holds {errors.shape[0]} rows."
        )
    _say(f"STATE_RESUMED           {path}  trials_done {done}/{n_target}  seed {seed}")
    return {"done": done, "errors": errors, "cov_predicted": cov}


def _save_state(path, done, n_target, seed, errors, cov_predicted):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "wb") as handle:
        np.savez(
            handle,
            seed=np.int64(seed),
            n_target=np.int64(n_target),
            trials_done=np.int64(done),
            errors=errors,
            cov_predicted=cov_predicted,
        )
    os.replace(tmp, path)


# ---------------------------------------------------------------------------
# One trial
# ---------------------------------------------------------------------------

def _trial(trial_index, freq, beta_declared, chol, cov_v, supply_declared):
    """Draw the supplier's beta error, build the truth, split at the DECLARED beta."""
    rng = np.random.default_rng(np.random.SeedSequence([NL_SEED, int(trial_index)]))
    draw = chol @ rng.standard_normal(beta_declared.size)
    beta_true = (beta_declared * SUPPLIER_D_M + draw) / SUPPLIER_D_M

    trace = _trace_at(freq, beta_true)
    third_truth = _phasor_at(freq, ZETA_M, beta_true)

    record = chain._record(trace=trace)
    if chain._admit(record) is not True:
        raise RuntimeError(f"trial {trial_index}: the real C11 admission refused the record")

    split = split_record(record, supply_declared, cov_v=cov_v)
    prediction = predict_third_plane(split, chain._carrier(record, third_truth), ZETA_M)
    error = np.asarray(prediction.prediction_error, dtype=complex)
    interleaved = np.stack([error.real, error.imag], axis=1)  # (n, 2), (Re, Im)
    return interleaved, np.asarray(prediction.cov_predicted, dtype=float)


# ---------------------------------------------------------------------------
# Aggregation
# ---------------------------------------------------------------------------

def _directions(cov_predicted):
    """Explicit eigen-decomposition of the first-order 2x2 per bin (ascending)."""
    w, v = np.linalg.eigh(cov_predicted)
    return w, v


def _project(errors, vectors):
    """``e . u`` per (trial, bin) for the stacked unit vectors, shape (T, n)."""
    return np.einsum("tni,ni->tn", errors, vectors)


def _quantile(values, q):
    return float(np.quantile(values, q))


def _aggregate(errors, cov_predicted):
    trials, bins, _ = errors.shape
    w, v = _directions(cov_predicted)
    lam_max = w[:, 1]
    lam_min = w[:, 0]
    u_max = v[:, :, 1]
    u_min = v[:, :, 0]

    emp = np.einsum("tni,tnj->nij", errors, errors) / float(trials)
    emp_w, _ = np.linalg.eigh(emp)

    e_strong = _project(errors, u_max)
    e_null = _project(errors, u_min)
    var_strong = float(np.mean(e_strong ** 2, axis=0).mean())
    var_null = float(np.mean(e_null ** 2, axis=0).mean())
    # PER-BIN, each bin's own trials against that bin's own lambda: pooling the ratio
    # across bins mixes denominators that differ by 2.8x on this fixture and reports a
    # number no bin actually has.  The pooled form is kept ONLY as the fallback for
    # N < PER_BIN_MIN_TRIALS, where a per-bin variance is not resolvable, and is labelled
    # POOLED_FALLBACK whenever it is used.
    ratio_strong_bins = np.mean(e_strong ** 2, axis=0) / lam_max
    ratio_null_bins = np.mean(e_null ** 2, axis=0) / lam_min
    per_bin_mode = bool(trials >= PER_BIN_MIN_TRIALS)
    if per_bin_mode:
        ratio_strong = float(np.median(ratio_strong_bins))
        ratio_strong_p16 = float(np.percentile(ratio_strong_bins, 16.0))
        ratio_strong_p84 = float(np.percentile(ratio_strong_bins, 84.0))
        ratio_null = float(np.median(ratio_null_bins))
    else:
        ratio_strong = float(np.mean(ratio_strong_bins))
        ratio_strong_p16 = math.nan
        ratio_strong_p84 = math.nan
        ratio_null = float(np.mean(ratio_null_bins))

    # radial statistic (labelled, see module docstring)
    solved = np.linalg.solve(cov_predicted[None, :, :, :], errors[:, :, :, None])[:, :, :, 0]
    radial = np.sqrt(np.einsum("tni,tni->tn", errors, solved))
    radial_q = {
        "68.27": _quantile(radial, 0.6827),
        "95": _quantile(radial, 0.95),
        "99": _quantile(radial, 0.99),
    }

    # The strong DIRECTION (u_max) is always in scope.  The null DIRECTION (u_min) is in
    # scope per bin only when lambda_min > FLOOR * lambda_max, i.e. the 2x2 is not
    # effectively rank-deficient at that bin.  Coverage is quoted per direction.  With
    # this fixture the span is ~14 decades, so every null direction is OUT of scope.
    null_in_scope = lam_min > LAMBDA_RATIO_FLOOR * lam_max
    z_strong = (e_strong ** 2) / lam_max[None, :]
    coverage_strong = float(np.mean(z_strong <= CHI2_1_95))
    var_ratio_strong_bins = np.mean(e_strong ** 2, axis=0) / lam_max

    if null_in_scope.any():
        z_null = (e_null[:, null_in_scope] ** 2) / lam_min[None, null_in_scope]
        coverage_null = float(np.mean(z_null <= CHI2_1_95))
    else:
        coverage_null = math.nan

    null_disp = np.abs(e_null[:, ~null_in_scope])
    return {
        "trials": trials,
        "bins": bins,
        "lam_max": lam_max,
        "lam_min": lam_min,
        "u_max": u_max,
        "u_min": u_min,
        "emp_w": emp_w,
        "var_strong": var_strong,
        "var_null": var_null,
        "ratio_strong": ratio_strong,
        "ratio_null": ratio_null,
        "ratio_strong_bins": ratio_strong_bins,
        "ratio_null_bins": ratio_null_bins,
        "ratio_strong_p16": ratio_strong_p16,
        "ratio_strong_p84": ratio_strong_p84,
        "ratio_sigma_strong": float(math.sqrt(ratio_strong)) if ratio_strong > 0 else math.nan,
        "per_bin_mode": per_bin_mode,
        "radial_q": radial_q,
        "radial_mean": float(np.mean(radial)),
        "strong_mask": null_in_scope,
        "null_in_scope_bins": int(null_in_scope.sum()),
        "null_out_of_scope_bins": int((~null_in_scope).sum()),
        "coverage_strong": coverage_strong,
        "coverage_null": coverage_null,
        "strong_var_bin_min": float(np.min(var_ratio_strong_bins)),
        "strong_var_bin_max": float(np.max(var_ratio_strong_bins)),
        "null_mean_displacement": float(null_disp.mean()) if null_disp.size else math.nan,
        "null_max_displacement": float(null_disp.max()) if null_disp.size else math.nan,
        "null_first_order_prediction": 0.0,
    }


def _report(agg, elapsed_s, per_trial_s, n_target, seed):
    trials = agg["trials"]
    _say("-" * 78)
    _say("NONLINEAR_COVERAGE  (ex-LEG1b: the estimator sees the DECLARED beta, the data")
    _say("were generated at beta_true through exp(-j beta zeta) -- no linearisation)")
    _say("-" * 78)
    _say(f"TRIALS {trials}/{n_target}  BINS {agg['bins']}  SEED {seed}  "
         f"ELAPSED_S {elapsed_s:.1f}  PER_TRIAL_S {per_trial_s:.4f}")
    _say(f"{RADIAL_LABEL}: every radial number below is a scalar summary, not a "
         "per-direction confidence region")
    _say()

    _say("(i) FIRST-ORDER cov_predicted[k] (trial 0), explicit eigen-decomposition")
    _say("    bin     lambda_max     lambda_min     min/max        null eigenvector")
    for k in range(agg["bins"]):
        lm = agg["lam_max"][k]
        ln = agg["lam_min"][k]
        ratio = (ln / lm) if lm > 0.0 else 0.0
        u = agg["u_min"][k]
        _say(f"    {k:3d}  {lm:13.6e}  {ln:13.6e}  {ratio:11.3e}   "
             f"[{u[0]:+.6e}, {u[1]:+.6e}]")
    span = agg["lam_max"].max() / max(agg["lam_min"].min(), 1e-300)
    _say(f"    anisotropy span lambda_max/lambda_min = {span:.3e} "
         f"({math.log10(span):.1f} decades)")
    _say()

    _say("(ii) EMPIRICAL covariance of e, its eigenvalues, and the ratio PER DIRECTION")
    if agg["per_bin_mode"]:
        _say(f"    PER-BIN: each bin's own {trials} trials against that bin's OWN lambda")
        _say("    (no pooling across bins; a per-bin variance here is good to ~2 percent)")
    else:
        _say(f"    POOLED_FALLBACK: N = {trials} < {PER_BIN_MIN_TRIALS}, so a per-bin "
             "variance ratio is NOT resolvable")
        _say("    (the two ratio columns below are POOLED over bins, not per-bin numbers)")
    _say("    bin   emp_lam_max    emp_lam_min   emp_ratio    var/lam_max  var/lam_min")
    for k in range(agg["bins"]):
        ew = agg["emp_w"][k]
        rs = agg["ratio_strong_bins"][k] if agg["per_bin_mode"] else agg["ratio_strong"]
        rn = agg["ratio_null_bins"][k] if agg["per_bin_mode"] else agg["ratio_null"]
        _say(f"    {k:3d}  {ew[1]:12.5e}  {ew[0]:12.5e}  "
             f"{(ew[0] / ew[1] if ew[1] > 0 else 0.0):11.3e}  {rs:11.4e}  {rn:11.4e}")
    if agg["per_bin_mode"]:
        _say(f"    MEDIAN over {agg['bins']} bins, strong direction: var/lam_max = "
             f"{agg['ratio_strong']:.6e}"
             f"   16th {agg['ratio_strong_p16']:.6e}"
             f"   84th {agg['ratio_strong_p84']:.6e}")
        _say(f"    SIGMA SPACE: sigma_ratio = sqrt(var/lam_max) = "
             f"{agg['ratio_sigma_strong']:.6e}"
             f"   16th {math.sqrt(agg['ratio_strong_p16']):.6e}"
             f"   84th {math.sqrt(agg['ratio_strong_p84']):.6e}")
    else:
        _say(f"    POOLED_FALLBACK var/lam_max (strong direction) = "
             f"{agg['ratio_strong']:.6e}"
             f"   band [{STRONG_VAR_BAND[0]:g}, {STRONG_VAR_BAND[1]:g}]")
    _say(f"    MEDIAN over {agg['bins']} bins, null direction: var/lam_min = "
         f"{agg['ratio_null']:.6e}   first-order prediction is exactly 1")
    _say()

    _say(f"(iii) {RADIAL_LABEL}")
    _say(f"    sqrt(e^T cov_predicted^-1 e) empirical quantiles, vs chi2(2)/Rayleigh")
    _say(f"      68.27%  {agg['radial_q']['68.27']:.4f}   reference {RAYLEIGH_68_27:.3f}")
    _say(f"      95%     {agg['radial_q']['95']:.4f}   reference {RAYLEIGH_95:.3f}")
    _say(f"      99%     {agg['radial_q']['99']:.4f}   reference {RAYLEIGH_99:.3f}")
    _say("    a radial quantile mixes the strong and null directions; it is NOT a "
         "confidence region")
    _say()

    strong_bins = agg["bins"]
    null_out_bins = agg["null_out_of_scope_bins"]
    coverage = agg["coverage_strong"]
    var_ok = (
        math.isfinite(agg["strong_var_bin_min"])
        and agg["strong_var_bin_min"] >= STRONG_VAR_BAND[0]
        and agg["strong_var_bin_max"] <= STRONG_VAR_BAND[1]
    )
    cov_ok = abs(coverage - 0.95) <= STRONG_COVERAGE_TOL
    pass_strong = bool(var_ok and cov_ok)
    _say("(iv) VERDICT")
    _say(f"    NONLINEAR_COVERAGE_CALIBRATED_IN_STRONG_SUBSPACE  "
         f"{'PASS' if pass_strong else 'FAIL'}")
    _say(f"      strong direction u_max: in scope at all {strong_bins}/{agg['bins']} bins "
         f"(lambda_max > {LAMBDA_RATIO_FLOOR:g} * lambda_max by definition)")
    _say(f"      empirical var / lambda_max in [{agg['strong_var_bin_min']:.4e}, "
         f"{agg['strong_var_bin_max']:.4e}]  required inside {STRONG_VAR_BAND}")
    _say(f"      coverage at chi2(1) 0.95 = {CHI2_1_95:.6f}: {coverage:.4f}  "
         f"required |c - 0.95| <= {STRONG_COVERAGE_TOL}")
    _say("    OUT_OF_SCOPE_NONLINEAR  (null directions with lambda_min <= "
         f"{LAMBDA_RATIO_FLOOR:g} * lambda_max: NO coverage number is quoted there)")
    _say(f"      out-of-scope null directions: {null_out_bins}/{agg['bins']} bins   "
         f"in scope: {agg['null_in_scope_bins']}")
    _say(f"      coverage in the in-scope null directions: {agg['coverage_null']:.4f}"
         if agg["null_in_scope_bins"] else
         "      no null direction is in scope, so no null coverage is quoted at all")
    _say(f"      empirical mean |e . u_null|     = {agg['null_mean_displacement']:.6e}")
    _say(f"      empirical max  |e . u_null|     = {agg['null_max_displacement']:.6e}")
    _say(f"      first-order prediction there    = {agg['null_first_order_prediction']:.6e}"
         "   (exactly zero)")
    _say("      -> the first-order covariance is STRUCTURALLY unable to describe a "
         "displacement along its own null direction; coverage there is out of scope, the")
    _say("         displacement magnitude above is the honest statement.")
    _say()

    _say(f"(v) MEAN DISPLACEMENT ALONG THE NEAR-NULL DIRECTION")
    _say(f"    measured  {agg['null_mean_displacement']:.6e}")
    _say(f"    predicted {agg['null_first_order_prediction']:.6e}   "
         "(first order says: exactly zero)")
    _say()

    verdict_name = "NONLINEAR_COVERAGE_CALIBRATED_IN_STRONG_SUBSPACE"
    headline_lines = [
        f"strong subspace: {strong_bins}/{agg['bins']} bins, var/lambda_max in "
        f"[{agg['strong_var_bin_min']:.3e}, {agg['strong_var_bin_max']:.3e}], "
        f"coverage95 {coverage:.4f}",
        f"null direction: first-order prediction 0, measured mean |e.u_null| "
        f"{agg['null_mean_displacement']:.3e} (OUT_OF_SCOPE_NONLINEAR)",
        f"radial: {RADIAL_LABEL}  q95 {agg['radial_q']['95']:.3f} vs {RAYLEIGH_95:.3f}",
        f"trials {trials}  seed {seed}  per_trial_s {per_trial_s:.4f}",
    ]
    return {
        "verdict": verdict_name,
        "pass": pass_strong,
        "strong_bins": strong_bins,
        "coverage_95_strong": coverage,
        "var_ratio_band": [agg["strong_var_bin_min"], agg["strong_var_bin_max"]],
        "null_mean_displacement": agg["null_mean_displacement"],
    }, headline_lines


def _payload(agg, headline, headline_lines, elapsed_s, per_trial_s, n_target, seed):
    per_bin = []
    for k in range(agg["bins"]):
        per_bin.append(
            {
                "bin": k,
                "lambda_max": float(agg["lam_max"][k]),
                "lambda_min": float(agg["lam_min"][k]),
                "lambda_min_over_max": float(
                    agg["lam_min"][k] / agg["lam_max"][k]
                    if agg["lam_max"][k] > 0.0
                    else 0.0
                ),
                "null_eigenvector": [float(x) for x in agg["u_min"][k]],
                "empirical_lambda_max": float(agg["emp_w"][k][1]),
                "empirical_lambda_min": float(agg["emp_w"][k][0]),
                "ratio_strong": agg["ratio_strong"],
                "ratio_null": agg["ratio_null"],
                "both_directions_in_scope": bool(agg["strong_mask"][k]),
            }
        )
    return {
        "n_trials": n_target,
        "trials": agg["trials"],
        "seed": seed,
        "elapsed_s": round(float(elapsed_s), 3),
        "per_trial_s": round(float(per_trial_s), 5),
        "zeta_m": ZETA_M,
        "separation_m": SEPARATION_M,
        "supplier_d_m": SUPPLIER_D_M,
        "per_bin": per_bin,
        "aggregate": {
            "ratio_strong_median_over_bins": agg["ratio_strong"],
            "ratio_strong_p16": agg["ratio_strong_p16"],
            "ratio_strong_p84": agg["ratio_strong_p84"],
            "ratio_sigma_strong": agg["ratio_sigma_strong"],
            "ratio_statistic": (
                "PER_BIN_MEDIAN_OVER_BINS"
                if agg["per_bin_mode"]
                else "POOLED_FALLBACK_N_LT_2000"
            ),
            "ratio_null_pooled": agg["ratio_null"],
            "coverage_95_strong": agg["coverage_strong"],
            "coverage_95_null_in_scope": agg["coverage_null"],
            "null_out_of_scope_bins": agg["null_out_of_scope_bins"],
            "null_in_scope_bins": agg["null_in_scope_bins"],
            "strong_var_bin_range": [
                agg["strong_var_bin_min"],
                agg["strong_var_bin_max"],
            ],
            "anisotropy_span": float(
                agg["lam_max"].max() / max(agg["lam_min"].min(), 1e-300)
            ),
            "radial_statistic_label": RADIAL_LABEL,
            "radial_quantiles": agg["radial_q"],
            "radial_mean": agg["radial_mean"],
            "rayleigh_reference": {
                "68.27": RAYLEIGH_68_27,
                "95": RAYLEIGH_95,
                "99": RAYLEIGH_99,
            },
            "null_mean_displacement": agg["null_mean_displacement"],
            "null_max_displacement": agg["null_max_displacement"],
            "null_first_order_prediction": 0.0,
        },
        "verdicts": {
            "NONLINEAR_COVERAGE_CALIBRATED_IN_STRONG_SUBSPACE": bool(headline["pass"]),
            "OUT_OF_SCOPE_NONLINEAR": {
                "quoted": False,
                "reason": (
                    "the complement of lambda > 1e-6*lambda_max is where the first-order "
                    "covariance has no predictive content; only the measured "
                    "displacement magnitude is reported there"
                ),
                "mean_displacement": agg["null_mean_displacement"],
            },
        },
        "radial_statistic_label": RADIAL_LABEL,
        "headline": headline,
        "headline_lines": headline_lines,
        "withdrawn_note": WITHDRAWN_NOTE,
    }


def main():
    n_target = max(1, _env_int("C12_NL_N", NL_TRIALS))
    seed = _env_int("C12_NL_SEED", NL_SEED)
    chunk = max(1, _env_int("C12_NL_CHUNK", NL_CHUNK))
    resume = _env_flag("C12_NL_RESUME", True)
    state_path = pathlib.Path(os.environ.get("C12_NL_STATE") or
                              str(_HERE.with_name("c12_nonlinear_state.npz")))
    json_path = _HERE.with_name("c12_nonlinear.json")

    _say("=" * 78)
    _say("experiments/c12_nonlinear.py -- NONLINEAR coverage Monte Carlo (ex-LEG1b)")
    _say("=" * 78)
    _say(f"N  {n_target}   SEED {seed}   CHUNK {chunk}   STATE {state_path}")
    _say("WITHDRAWN  four numbers from an earlier revision are NOT results of this file:")
    _say(f"  R = {WITHDRAWN_NOTE['R']!r}   COVERAGE_HORIZON_DELTA = "
         f"{WITHDRAWN_NOTE['COVERAGE_HORIZON_DELTA']!r}   third-plane whitened variance = "
         f"{WITHDRAWN_NOTE['third_plane_whitened_variance']!r}")
    _say(f"  CAUSE  {WITHDRAWN_NOTE['cause']}")
    _say(f"LABEL      {RADIAL_LABEL}")
    _say(f"PREREGISTERED_STRONG_BAND  var ratio in "
         f"[{STRONG_VAR_BAND[0]:g}, {STRONG_VAR_BAND[1]:g}]  "
         f"|coverage95 - 0.95| <= {STRONG_COVERAGE_TOL}  "
         "(declared before the N=4000 run; not to be moved afterwards)")
    _say("the radial quantile below summarises a ~15-decade anisotropic error as a "
         "scalar; it is not a per-direction confidence region and is never quoted as one")
    _say("NO_VERDICT the estimator here never passes request_validation_verdict")
    _say()

    freq = chain._freq_axis()
    beta_declared = chain._beta_of(freq)
    declared_supply = chain._supply()
    cov_v = chain._cov_v(N_FREQ)

    odd_block = np.asarray(declared_supply.cov_product_G, dtype=float)[1::2, 1::2]
    try:
        chol = np.linalg.cholesky(odd_block)
        jitter = 0.0
    except np.linalg.LinAlgError:
        jitter = 1.0e-18 * float(np.max(np.diag(odd_block)))
        chol = np.linalg.cholesky(odd_block + jitter * np.eye(odd_block.shape[0]))
    _say(f"DECLARED_BETA_BLOCK    cov_product_G[1::2, 1::2] {odd_block.shape}  "
         f"rank {np.linalg.matrix_rank(odd_block)}  "
         f"sqrt(max eig) {math.sqrt(float(np.max(np.linalg.eigvalsh(odd_block)))):.6e}"
         + (f"  (jitter {jitter:.3e})" if jitter else ""))

    # DIAGNOSTIC KNOB: scales the DRAWN beta error only.  The declared cov_product_G, and
    # therefore everything the estimator is told and everything this file prints about the
    # DECLARED covariance, is untouched.  A run at scale != 1 is a different distribution
    # and must not be mixed into the scale-1 state, so it refuses to reuse that path.
    scale = _env_float("C12_NL_SCALE", 1.0)
    if scale != 1.0:
        if not os.environ.get("C12_NL_STATE"):
            raise SystemExit(
                f"REFUSED: C12_NL_SCALE = {scale:g} draws from a scaled supplier "
                f"distribution, so its trials cannot be mixed with the scale-1 draws in "
                f"{state_path}. Set C12_NL_STATE to a separate path."
            )
        chol = chol * scale
    _say(f"SCALE                  {scale:g}  (the DRAWN beta error is multiplied by this; "
         "the DECLARED covariance is untouched -- diagnostic knob, not a regime)")

    state = _load_state(state_path, n_target, seed, resume)
    if state is None:
        errors = np.zeros((0, N_FREQ, 2), dtype=float)
        cov_predicted = np.zeros((N_FREQ, 2, 2), dtype=float)
        done = 0
    else:
        errors = state["errors"]
        cov_predicted = state["cov_predicted"]
        done = state["done"]
    _say(f"START                  trial {done}/{n_target}")
    _say()

    t0 = time.perf_counter()
    while done < n_target:
        stop = min(done + chunk, n_target)
        fresh = np.empty((stop - done, N_FREQ, 2), dtype=float)
        for offset, trial_index in enumerate(range(done, stop)):
            interleaved, trial_cov = _trial(
                trial_index, freq, beta_declared, chol, cov_v, declared_supply
            )
            fresh[offset] = interleaved
            if done == 0 and offset == 0:
                cov_predicted = trial_cov
        errors = np.concatenate([errors, fresh], axis=0) if errors.size else fresh
        done = stop
        _save_state(state_path, done, n_target, seed, errors, cov_predicted)
        elapsed = time.perf_counter() - t0
        rate = elapsed / max(done - (state["done"] if state else 0), 1)
        eta = rate * (n_target - done)
        _say(f"[trial {done}/{n_target}  elapsed {elapsed:.1f}s  eta {eta:.1f}s]")

    elapsed_s = time.perf_counter() - t0
    per_trial_s = elapsed_s / float(n_target)
    _say()
    agg = _aggregate(errors, cov_predicted)
    headline, headline_lines = _report(agg, elapsed_s, per_trial_s, n_target, seed)
    payload = _payload(agg, headline, headline_lines, elapsed_s, per_trial_s,
                       n_target, seed)

    json_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n",
                        encoding="utf-8")
    _say(f"JSON_WRITTEN {json_path}")
    _say(f"CHUNK_STATE  {state_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
