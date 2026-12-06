"""experiments/c12_joint.py -- does the supplier systematic move the AMPLITUDES and BETA jointly?

WHAT THIS FILE ASKS
-------------------
``experiments/c12_nonlinear.py`` measured the achieved error of ``cov_predicted`` when the
supplier's beta error is drawn from its declared distribution.  Its denominator was the
FIRST-ORDER ``cov_predicted``, which is built from ``cov_a`` alone: the beta error reaches
the third plane only through the amplitudes ``A+``, ``A-`` (whose covariance ``cov_a_beta``
already carries the supplier's product uncertainty) and never through ``beta`` itself.

Here the third-plane covariance is rebuilt as a two-family model and three variants are
compared against the empirical error covariance of the same Monte Carlo:

  M0  the current model: ``J_A cov_a J_A^T`` with ``cov_a = cov_a_data + cov_a_beta``,
      taken STRAIGHT from ``split_record`` (4 parameters, delta method);
  M1  M0 plus beta's DECLARED variance as an independent rank-one 2x2 term,
      ``M0 + sigma_beta^2 J_beta J_beta^T`` with ``sigma_beta`` from
      ``diag(cov_product_G)[1::2]`` -- the naive "add the beta variance" fix;
  M2  the JOINT model: a 5-parameter delta method ``J Sigma J^T`` with
      ``J = [J_A | J_beta]`` and ``Sigma = blkdiag(cov_a_data, 0) + s_u^2 jac_u jac_u^T``,
      where ``jac_u`` (5,) is the finite-difference derivative of the RECOVERED
      parameter vector ``(Re A+, Im A+, Re A-, Im A-, beta_truth)`` with respect to the
      supplier's relative uncertainty ``u`` (all three declared RELATIVE terms act on beta
      as ``beta (1+u)`` at first order, so ``s_u = sqrt(SIGMA_D_REL^2 +
      SIGMA_REL_CLASS^2 + SIGMA_REL_DISC^2)``).  ``jac_u`` comes from a truth rebuild:
      truth at ``beta (1+s)``, estimator at the DECLARED beta, so the systematic reaches
      BOTH the amplitudes and beta and the amplitude-vs-beta cross-block is carried.

PRE-REGISTRATION (declared before the run; not moved afterwards)
----------------------------------------------------------------
Fixture: ``experiments/c12_chain.py`` verbatim (32 bins, 4.8-5.2 GHz, d = 12 mm,
d_m = 10 mm, the supplier's 1 percent class term), third plane at ``ZETA_M = 2 d``.
Empirical target: 4000 trials of ``c12_nonlinear._trial`` (same seed and draw machinery),
``C_emp[k]`` the 2x2 covariance of the interleaved ``(Re E, Im E)``.

  * ``*_larger_eig_ratio`` / ``*_smaller_eig_ratio`` = model eigenvalue / EMPIRICAL
    eigenvalue, min / median / max over the 32 bins.  PASS band (median): [0.5, 2.0].
  * ``*_principal_angle_deg`` = ACUTE angle between the model's larger eigenvector and
    the empirical larger eigenvector, per bin; PASS when the MEDIAN is <= 10 degrees.
  * ``M2_chi2_coverage`` = fraction of ``|e.u_i| <= sqrt(u_i^T M2 u_i)`` with ``u_i`` the
    EMPIRICAL eigenvectors (chi2(1) in the empirical eigenframe), pooled over bins,
    trials and both directions; ideal 0.6827.  PASS when ``|c - 0.6827| <= 0.05``.
  * ``M2_null_width_sigma_v3`` = ``sqrt(u_null^T M2 u_null)`` in ABSOLUTE v3 units with
    ``u_null`` the SMALLER eigenvector of M0 -- the direction the first-order model calls
    exactly null.  The claim is that this width is NON-ZERO; PASS when min over bins > 0.
  * ``M2_is_full_rank`` = ``lambda_min/lambda_max > 1e-6`` at every bin.
  * ``cross_term_necessary`` = carrying the 5th parameter (beta) instead of folding its
    variance into the amplitudes changes the M0-null width by more than 20 percent at the
    median bin (otherwise beta's own row is redundant and M1 would do).

No call passes ``request_validation_verdict``.  ``emfit/`` is READ ONLY here.

Run: ``PYTHONPATH=/workspace python3 -u experiments/c12_joint.py``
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

import c12_chain as chain  # noqa: E402  the fixture, verbatim
import c12_nonlinear as nl  # noqa: E402  the truth machinery and the trial draw
from emfit.c12_inversion import split_record  # noqa: E402

N_TRIALS = 4000
CHUNK = 500
FD_EPS = (1.0e-3, 1.0e-4, 1.0e-5, 1.0e-6)
REPORT_BINS = (0, 10, 20, 31)

S_U = math.sqrt(
    chain.SIGMA_D_REL ** 2 + chain.SIGMA_REL_CLASS ** 2 + chain.SIGMA_REL_DISC ** 2
)
LAM_RATIO_BAND = (0.5, 2.0)
ANGLE_TOL_DEG = 10.0
CHI2_1_COVERAGE = 0.6827
COVERAGE_TOL = 0.05
FULL_RANK_FLOOR = 1.0e-6
CROSS_TERM_REL = 0.20
AMP_MOVE_FLOOR = 1.0e-3


def _say(text=""):
    print(text, flush=True)


def _env_int(name, default):
    raw = os.environ.get(name)
    return int(raw.strip()) if raw and raw.strip() else int(default)


def _real_action(w):
    """The 2x2 real matrix by which multiplication by ``w`` acts on an (Re, Im) pair."""
    w = complex(w)
    return np.array([[w.real, -w.imag], [w.imag, w.real]], dtype=float)


def _params_at(freq, supply, cov_v, beta_true):
    """Recovered parameter vector: truth at ``beta_true``, estimator at the DECLARED beta."""
    trace = nl._trace_at(freq, beta_true)
    record = chain._record(trace=trace)
    if chain._admit(record) is not True:
        raise RuntimeError("the real C11 admission refused a truth record")
    split = split_record(record, supply, cov_v=cov_v)
    out = np.empty((int(freq.size), 5), dtype=float)
    out[:, 0] = split.a_plus.real
    out[:, 1] = split.a_plus.imag
    out[:, 2] = split.a_minus.real
    out[:, 3] = split.a_minus.imag
    out[:, 4] = beta_true
    return out


def _jac_u(freq, supply, cov_v, beta):
    """Central-difference ``d(recovered params)/ds``, median over the FD eps plateau."""
    stacks = []
    for eps in FD_EPS:
        plus = _params_at(freq, supply, cov_v, beta * (1.0 + eps))
        minus = _params_at(freq, supply, cov_v, beta * (1.0 - eps))
        stacks.append((plus - minus) / (2.0 * eps))
    stacked = np.stack(stacks, axis=0)                      # (n_eps, n, 5)
    jac = np.median(stacked, axis=0)
    spread = 0.0
    for c in range(5):
        ref = float(np.max(np.abs(jac[:, c])))
        if ref > 0.0:
            span = np.max(stacked[:, :, c], axis=0) - np.min(stacked[:, :, c], axis=0)
            spread = max(spread, float(np.max(span)) / ref)
    beta_err = float(np.max(np.abs(jac[:, 4] - beta)) / float(np.max(np.abs(beta))))
    return jac, spread, beta_err


def _triple(values):
    return [float(np.min(values)), float(np.median(values)), float(np.max(values))]


def _metrics(model, w_emp, u_emp, errs, mean_scale):
    """Ratios, principal-axis angle, empirical-frame chi2(1) coverage, variance ratio."""
    w_model, u_model = np.linalg.eigh(model)
    safe = np.maximum(w_emp, 1e-300)
    larger = w_model[:, 1] / safe[:, 1]
    smaller = w_model[:, 0] / safe[:, 0]
    dots = np.abs(np.sum(u_model[:, :, 1] * u_emp[:, :, 1], axis=1))
    angle = np.degrees(np.arccos(np.clip(dots, 0.0, 1.0)))
    mprime = np.einsum("nji,njk,nkl->nil", u_emp, model, u_emp)
    var_axis = np.stack([mprime[:, 0, 0], mprime[:, 1, 1]], axis=1)
    proj = np.einsum("tni,nij->tnj", errs, u_emp)
    inside = (proj ** 2) <= np.maximum(var_axis, 1e-300)[None, :, :]
    coverage_bins = np.mean(inside, axis=(0, 2))
    var_ratio_bins = 0.5 * (mprime[:, 0, 0] / safe[:, 0] + mprime[:, 1, 1] / safe[:, 1])
    return {
        "larger_ratio": _triple(larger),
        "smaller_ratio": _triple(smaller),
        "angle_deg": _triple(angle),
        "angle_median": float(np.median(angle)),
        "coverage_pooled": float(np.mean(inside)),
        "coverage_bins": _triple(coverage_bins),
        "var_ratio_median": float(np.median(var_ratio_bins)),
        "var_ratio": _triple(var_ratio_bins),
        "lam_model": w_model,
        "lam_ratio": w_model[:, 0] / np.maximum(w_model[:, 1], 1e-300),
        "larger_ratio_median": float(np.median(larger)),
        "mean_scale": mean_scale,
    }


def main():
    n_target = max(1, _env_int("C12_JOINT_N", N_TRIALS))
    _say("=" * 78)
    _say("experiments/c12_joint.py -- the systematic moves A AND beta: M0 vs M1 vs M2")
    _say("=" * 78)

    freq = chain._freq_axis()
    supply = chain._supply()
    cov_v = chain._cov_v(int(freq.size))
    beta = np.asarray(supply.beta, dtype=float)
    zeta = chain.ZETA_M
    n = int(freq.size)
    a_plus = np.full(n, chain.A_PLUS, dtype=complex)
    a_minus = np.full(n, chain.A_MINUS, dtype=complex)

    # the split the estimator actually forms at the DECLARED beta (noise-free data)
    nominal = split_record(chain._record(trace=nl._trace_at(freq, beta)), supply, cov_v=cov_v)

    # ---- M0 and M1 ------------------------------------------------------------------
    theta = beta * zeta
    forward = np.exp(-1j * theta)
    backward = np.exp(1j * theta)
    j_a = np.empty((n, 2, 4), dtype=float)
    for k in range(n):
        j_a[k] = np.hstack([_real_action(forward[k]), _real_action(backward[k])])
    cov_a = np.asarray(nominal.cov_a, dtype=float)
    m0 = np.einsum("nij,njk,nlk->nil", j_a, cov_a, j_a)

    # cov_product_G's odd block is the covariance of G[1::2] = beta * d_m, so its
    # standard deviation is in metres and must be divided by d_m to be a beta in 1/m.
    sigma_beta = (np.sqrt(np.diag(np.asarray(supply.cov_product_G, dtype=float))[1::2])
                  / float(supply.d_m))
    dv_dbeta = 1j * zeta * (a_minus * backward - a_plus * forward)
    j_beta = np.stack([dv_dbeta.real, dv_dbeta.imag], axis=1)
    m1 = m0 + (sigma_beta ** 2)[:, None, None] * np.einsum("ni,nj->nij", j_beta, j_beta)

    # ---- M2 (joint) and the same model with beta folded into the amplitudes ---------
    jac_u, fd_spread, fd_beta_err = _jac_u(freq, supply, cov_v, beta)
    sigma = np.zeros((n, 5, 5), dtype=float)
    sigma[:, 0:4, 0:4] = np.asarray(nominal.cov_a_data, dtype=float)
    sigma += (S_U ** 2) * np.einsum("ni,nj->nij", jac_u, jac_u)
    j_full = np.concatenate([j_a, j_beta[:, :, None]], axis=2)
    m2 = np.einsum("nij,njk,nlk->nil", j_full, sigma, j_full)
    # DIAGNOSTIC (not part of the design's M2): the PREDICTION ERROR's own sensitivity is
    # de/du = J_beta beta - J_A dA_hat/du, i.e. the two paths enter with OPPOSITE signs,
    # because the truth moves with beta while the estimate absorbs the beta error into its
    # amplitudes.  The same Sigma propagated with that sign is reported as M2e ONLY so the
    # cost of the design's plus-sign convention is visible; no verdict is taken on it.
    j_full_err = np.concatenate([-j_a, j_beta[:, :, None]], axis=2)
    m2e = np.einsum("nij,njk,nlk->nil", j_full_err, sigma, j_full_err)

    sigma_nb = np.array(sigma[:, 0:4, 0:4], dtype=float)
    sigma_nb += (S_U ** 2) * np.einsum("ni,nj->nij", jac_u[:, 0:4], jac_u[:, 0:4])
    m2_nobeta = np.einsum("nij,njk,nlk->nil", j_a, sigma_nb, j_a)

    amp_scale = float(np.max(np.abs(np.concatenate(
        [a_plus.real, a_plus.imag, a_minus.real, a_minus.imag]))))
    amp_move = np.max(np.abs(jac_u[:, 0:4]), axis=1) / amp_scale

    u_null = np.linalg.eigh(m0)[1][:, :, 0]
    null_width = np.sqrt(np.maximum(
        np.einsum("ni,nij,nj->n", u_null, m2, u_null), 0.0))
    null_width_nb = np.sqrt(np.maximum(
        np.einsum("ni,nij,nj->n", u_null, m2_nobeta, u_null), 0.0))
    cross_rel = np.abs(null_width / np.maximum(null_width_nb, 1e-300) - 1.0)

    _say(f"FIXTURE   bins {n}  zeta {zeta:g} m  d {chain.SEPARATION_M:g} m  "
         f"d_m {chain.SUPPLIER_D_M:g} m  s_u {S_U:.6e}")
    _say(f"FD        jac_u plateau spread {fd_spread:.3e}  "
         f"beta column vs beta rel err {fd_beta_err:.3e}")
    _say(f"MONTE CARLO  N {n_target}  seed {nl.NL_SEED}  chunk {CHUNK}")
    _say(f"M0/M1/M2  sigma_beta(median) {float(np.median(sigma_beta)):.6e} 1/m  "
         f"vs s_u*beta(median) {float(np.median(S_U * beta)):.6e} 1/m  "
         f"rel diff {float(np.max(np.abs(sigma_beta / (S_U * beta) - 1.0))):.3e}")

    # ---- the empirical target -------------------------------------------------------
    odd = np.asarray(supply.cov_product_G, dtype=float)[1::2, 1::2]
    try:
        chol = np.linalg.cholesky(odd)
        jitter = 0.0
    except np.linalg.LinAlgError:
        jitter = 1.0e-18 * float(np.max(np.diag(odd)))
        chol = np.linalg.cholesky(odd + jitter * np.eye(odd.shape[0]))
    errs = np.empty((n_target, n, 2), dtype=float)
    t0 = time.perf_counter()
    done = 0
    while done < n_target:
        stop = min(done + CHUNK, n_target)
        for index in range(done, stop):
            errs[index], _ignored = nl._trial(index, freq, beta, chol, cov_v, supply)
        done = stop
        _say(f"[trial {done}/{n_target}  elapsed {time.perf_counter() - t0:.1f}s]")
    elapsed = time.perf_counter() - t0
    mean_e = errs.mean(axis=0)
    c_emp = np.einsum("tni,tnj->nij", errs, errs) / float(n_target)
    c_emp -= np.einsum("ni,nj->nij", mean_e, mean_e)
    w_emp, u_emp = np.linalg.eigh(c_emp)
    _say(f"ELAPSED_S {elapsed:.1f}  per_trial_s {elapsed / n_target:.5f}  "
         f"jitter {jitter:.1e}")
    _say(f"C_emp     |mean error| / sqrt(trace) max over bins "
         f"{float(np.max(np.linalg.norm(mean_e, axis=1) / np.sqrt(np.maximum(w_emp.sum(axis=1), 1e-300)))):.3e}")
    _say()

    models = {"M0": m0, "M1": m1, "M2": m2, "M2e": m2e}
    res = {name: _metrics(model, w_emp, u_emp, errs, 1.0) for name, model in models.items()}
    emp_ratio = w_emp[:, 0] / np.maximum(w_emp[:, 1], 1e-300)
    _say(f"C_emp     lam-/lam+ over bins min {float(np.min(emp_ratio)):.3e}  "
         f"med {float(np.median(emp_ratio)):.3e}  "
         f"lam+ med {float(np.median(w_emp[:, 1])):.6e}")

    _say("(1-4) MODEL vs EMPIRICAL (ratios are model/empirical over the 32 bins)")
    _say("      model  lam+ ratio [min,med,max]      lam- ratio [min,med,max]"
         "     angle deg [min,med,max]   cov    var_ratio")
    for name in ("M0", "M1", "M2", "M2e"):
        r = res[name]
        lp, lm, an = r["larger_ratio"], r["smaller_ratio"], r["angle_deg"]
        _say(f"      {name:<4}  [{lp[0]:9.3e},{lp[1]:9.3e},{lp[2]:9.3e}]  "
             f"[{lm[0]:9.3e},{lm[1]:9.3e},{lm[2]:9.3e}]  "
             f"[{an[0]:6.2f},{an[1]:6.2f},{an[2]:6.2f}]  "
             f"{r['coverage_pooled']:.4f}  {r['var_ratio_median']:.4f}")
    _say()

    _say("(5) M2 PER BIN: the first-order null direction of M0 is NOT null for M2")
    _say("      bin   lam_min(M2)   lam_max(M2)  lam-/lam+   u_null                "
         "null width (|v3|)")
    for k in list(REPORT_BINS):
        lm2 = res["M2"]["lam_model"]
        _say(f"      {k:3d}  {lm2[k, 0]:12.5e}  {lm2[k, 1]:12.5e}  "
             f"{res['M2']['lam_ratio'][k]:10.3e}   "
             f"[{u_null[k, 0]:+.4f}, {u_null[k, 1]:+.4f}]   {null_width[k]:.6e}")
    lw = _triple(null_width)
    _say(f"      null width over all bins  min {lw[0]:.6e}  med {lw[1]:.6e}  "
         f"max {lw[2]:.6e}   (first-order M0 prediction: exactly 0)")
    _say(f"      lam_min/lam_max over all bins  min "
         f"{float(np.min(res['M2']['lam_ratio'])):.3e}  med "
         f"{float(np.median(res['M2']['lam_ratio'])):.3e}")
    _say()

    _say("(6) VERDICTS (pre-registered; see module docstring)")
    amp_min = float(np.min(amp_move))
    v1 = amp_min > AMP_MOVE_FLOOR
    _say(f"    parameters_moving_both_A_and_beta            "
         f"{'PASS' if v1 else 'FAIL'}   min over bins of |dA/ds|/|A| = {amp_min:.4e} "
         f"(floor {AMP_MOVE_FLOOR:g}); beta moves by construction")
    verdicts = {"parameters_moving_both_A_and_beta": bool(v1)}
    for name in ("M0", "M1", "M2"):
        med = res[name]["larger_ratio_median"]
        ok = LAM_RATIO_BAND[0] <= med <= LAM_RATIO_BAND[1]
        lp = res[name]["larger_ratio"]
        _say(f"    {name}_larger_eig_ratio{' ' * (30 - len(name) - 18)}"
             f"{'PASS' if ok else 'FAIL'}   med {med:.4e}  "
             f"[{lp[0]:.4e}, {lp[2]:.4e}]  band {LAM_RATIO_BAND}")
        verdicts[f"{name}_larger_eig_ratio"] = {
            "pass": bool(ok), "median": med, "min": lp[0], "max": lp[2]}
    for name in ("M0", "M1", "M2"):
        med = res[name]["angle_median"]
        ok = med <= ANGLE_TOL_DEG
        an = res[name]["angle_deg"]
        _say(f"    {name}_principal_angle_deg{' ' * (30 - len(name) - 21)}"
             f"{'PASS' if ok else 'FAIL'}   med {med:.3f} deg  "
             f"[{an[0]:.3f}, {an[2]:.3f}]  tol {ANGLE_TOL_DEG:g}")
        verdicts[f"{name}_principal_angle_deg"] = {
            "pass": bool(ok), "median": med, "min": an[0], "max": an[2]}
    cov = res["M2"]["coverage_pooled"]
    ok = abs(cov - CHI2_1_COVERAGE) <= COVERAGE_TOL
    _say(f"    M2_chi2_coverage                            "
         f"{'PASS' if ok else 'FAIL'}   {cov:.4f} (ideal {CHI2_1_COVERAGE})  "
         f"per-bin [{res['M2']['coverage_bins'][0]:.4f}, "
         f"{res['M2']['coverage_bins'][2]:.4f}]")
    verdicts["M2_chi2_coverage"] = {
        "pass": bool(ok), "pooled": cov, "per_bin": res["M2"]["coverage_bins"]}
    ok = lw[0] > 0.0
    _say(f"    M2_null_width_sigma_v3                      "
         f"{'PASS' if ok else 'FAIL'}   min {lw[0]:.6e}  med {lw[1]:.6e}  "
         f"max {lw[2]:.6e}  (|v3| units)")
    verdicts["M2_null_width_sigma_v3"] = {
        "pass": bool(ok), "min": lw[0], "median": lw[1], "max": lw[2]}
    rank_ok = bool(np.all(res["M2"]["lam_ratio"] > FULL_RANK_FLOOR))
    _say(f"    M2_is_full_rank                             "
         f"{'PASS' if rank_ok else 'FAIL'}   lam_min/lam_max min "
         f"{float(np.min(res['M2']['lam_ratio'])):.3e}  floor {FULL_RANK_FLOOR:g}")
    verdicts["M2_is_full_rank"] = {
        "pass": rank_ok,
        "lam_ratio_min": float(np.min(res["M2"]["lam_ratio"])),
    }
    best = min(res, key=lambda name: res[name]["angle_median"])
    _say(f"    best_model_by_principal_angle               {best}   "
         + "  ".join(f"{name} {res[name]['angle_median']:.3f} deg"
                     for name in ("M0", "M1", "M2")))
    verdicts["best_model_by_principal_angle"] = best
    cross_med = float(np.median(cross_rel))
    cross_ok = bool(cross_med > CROSS_TERM_REL)
    _say(f"    cross_term_necessary                        "
         f"{'PASS' if cross_ok else 'FAIL'}   median |null_width/null_width_no_beta - 1|"
         f" = {cross_med:.4e} (needs > {CROSS_TERM_REL:g})")
    verdicts["cross_term_necessary"] = {
        "pass": cross_ok, "median_rel_change": cross_med,
        "rel_change": _triple(cross_rel),
    }

    payload = {
        "n_trials": int(n_target),
        "seed": int(nl.NL_SEED),
        "n_bins": n,
        "zeta_m": zeta,
        "separation_m": chain.SEPARATION_M,
        "supplier_d_m": chain.SUPPLIER_D_M,
        "s_u": S_U,
        "sigma_beta_median": float(np.median(sigma_beta)),
        "fd_plateau_spread": fd_spread,
        "fd_beta_column_rel_err": fd_beta_err,
        "elapsed_s": round(float(elapsed), 3),
        "per_trial_s": round(float(elapsed) / n_target, 5),
        "amplitude_move": {
            "min": amp_min,
            "median": float(np.median(amp_move)),
            "max": float(np.max(amp_move)),
            "definition": "max_i |d(Re/Im A+-,)/ds| / max|A| per bin, s = relative "
                          "supplier uncertainty",
        },
        "models": {
            name: {
                "larger_eig_ratio": res[name]["larger_ratio"],
                "smaller_eig_ratio": res[name]["smaller_ratio"],
                "principal_angle_deg": res[name]["angle_deg"],
                "chi2_1_coverage_pooled": res[name]["coverage_pooled"],
                "chi2_1_coverage_per_bin": res[name]["coverage_bins"],
                "var_ratio_median": res[name]["var_ratio_median"],
                "var_ratio_min_med_max": res[name]["var_ratio"],
            }
            for name in ("M0", "M1", "M2", "M2e")
        },
        "m2e_note": (
            "M2e is a DIAGNOSTIC, not the design's M2: the same 5-parameter Sigma "
            "propagated with the prediction error's own sensitivity "
            "de/du = J_beta*beta - J_A*dA_hat/du (opposite signs). No verdict is taken "
            "on M2e."
        ),
        "empirical": {
            "lambda_max_over_bins": _triple(w_emp[:, 1]),
            "lambda_min_over_bins": _triple(w_emp[:, 0]),
            "mean_error_over_sqrt_trace_max": float(np.max(
                np.linalg.norm(mean_e, axis=1)
                / np.sqrt(np.maximum(w_emp.sum(axis=1), 1e-300)))),
            "n_trials": int(n_target),
        },
        "m2_per_bin": [
            {
                "bin": int(k),
                "lambda_min": float(res["M2"]["lam_model"][k, 0]),
                "lambda_max": float(res["M2"]["lam_model"][k, 1]),
                "lambda_ratio": float(res["M2"]["lam_ratio"][k]),
                "u_null": [float(x) for x in u_null[k]],
                "null_width_abs_v3": float(null_width[k]),
                "null_width_no_beta_abs_v3": float(null_width_nb[k]),
            }
            for k in range(n)
        ],
        "null_width_abs_v3": _triple(null_width),
        "null_width_no_beta_abs_v3": _triple(null_width_nb),
        "thresholds": {
            "lam_ratio_band": list(LAM_RATIO_BAND),
            "angle_tol_deg": ANGLE_TOL_DEG,
            "chi2_1_coverage": CHI2_1_COVERAGE,
            "coverage_tol": COVERAGE_TOL,
            "full_rank_floor": FULL_RANK_FLOOR,
            "cross_term_rel": CROSS_TERM_REL,
            "amp_move_floor": AMP_MOVE_FLOOR,
        },
        "verdicts": verdicts,
    }
    json_path = _HERE.with_name("c12_joint.json")
    json_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n",
                         encoding="utf-8")
    _say()
    _say(f"JSON_WRITTEN {json_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
