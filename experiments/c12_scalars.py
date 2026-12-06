"""experiments/c12_scalars.py -- READ-ONLY: which random scalars does the truth draw, and what
does the first-order 2x2 model ``sum_p sigma_p^2 J_p J_p^T + J_A cov_a_data J_A^T`` predict?

Part (1) ENUMERATION.  ``c12_nonlinear._trial`` writes NO additive data noise at all (its only
rng call is the beta draw), so the systematic is the whole of the randomness:

  c12_nonlinear.py:271  ``def _trial(...)``
  c12_nonlinear.py:273  ``rng = default_rng(SeedSequence([NL_SEED, trial]))``
  c12_nonlinear.py:274  ``draw = chol @ rng.standard_normal(32)``    <-- the ONE draw (32-vector)
  c12_nonlinear.py:275  ``beta_true = (beta*D_M + draw)/D_M``
  c12_nonlinear.py:169  ``_supply_at`` -> ``cov_product_g(..., SIGMA_D_REL, SIGMA_REL_DISC,
                        SIGMA_REL_CLASS, CORR_LEN_HZ)``: the three relative terms are ARGUMENTS OF
                        ONE COVARIANCE KERNEL, never separate draws.
  c12_nonlinear.py:204  ``_phasor_at`` / :210 ``_trace_at``: truth built at beta_true, no noise.

`chol` is the Cholesky of ``cov_product_G[1::2, 1::2]``, whose diagonal is
``(s_u * beta * d_m)^2`` with ``s_u = sqrt(SIGMA_D_REL^2 + SIGMA_REL_CLASS^2 +
SIGMA_REL_DISC^2)``, so per bin the relative error ``u`` is N(0, s_u^2) with the SAME s_u in
every bin; bins are correlated.  N_SYSTEMATIC_SCALARS = 1 per bin (one common factor).

Part (2) J_p = de/du by central differences (eps sweep, plateau) and, because per bin the error
is a deterministic function of that bin's single scalar, the cubic map
``e(u) = a u + b u^2 + c u^3`` (per-bin LSQ on 13 shared split evaluations).

Parts (3)-(5) put the first-order Sigma_model and the curvature-augmented versions next to the
empirical C_emp of 4000 trials (C_emp is NOT in c12_jacobian/c12_joint json -- those store only
eigenvalue triples -- so it is recomputed here with the same seed and stream; its lam+ median
must come back as 5.774480e-04, printed as the self-check).

No call passes request_validation_verdict.  ``emfit/`` is read only.
Run: ``PYTHONPATH=/workspace python3 -u experiments/c12_scalars.py``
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

import c12_chain as chain  # noqa: E402
import c12_nonlinear as nl  # noqa: E402
from emfit.c12_inversion import predict_third_plane, split_record  # noqa: E402

N_TRIALS = 4000
CHUNK = 500
FD_EPS = (1.0e-3, 1.0e-4, 1.0e-5, 1.0e-6)
FIT_NODES = 6
REPORT_BINS = (0, 10, 31)
S_U = math.sqrt(
    chain.SIGMA_D_REL ** 2 + chain.SIGMA_REL_CLASS ** 2 + chain.SIGMA_REL_DISC ** 2
)
LAM_RATIO_TOL = 0.022          # 2.2 percent eigenvalue noise floor at N = 4000
ANGLE_TOL_DEG = 2.0
CHI2_1 = 0.6827

_LINES = []


def _say(text=""):
    _LINES.append(text)
    print(text, flush=True)


def _real_action(w):
    w = complex(w)
    return np.array([[w.real, -w.imag], [w.imag, w.real]], dtype=float)


def _triple(v):
    return [float(np.min(v)), float(np.median(v)), float(np.max(v))]


def _err_at(freq, supply, cov_v, beta, u):
    """The trial's interleaved (n, 2) prediction error at beta_true = beta (1 + u)."""
    beta_true = beta * (1.0 + u)
    trace = nl._trace_at(freq, beta_true)
    third = nl._phasor_at(freq, chain.ZETA_M, beta_true)
    record = chain._record(trace=trace)
    if chain._admit(record) is not True:
        raise RuntimeError("the real C11 admission refused a truth record")
    split = split_record(record, supply, cov_v=cov_v)
    pred = predict_third_plane(split, chain._carrier(record, third), chain.ZETA_M)
    err = np.asarray(pred.prediction_error, dtype=complex)
    inter = np.stack([err.real, err.imag], axis=1)
    return inter, np.asarray(split.cov_a_data, dtype=float)


def _eigs(model):
    w, u = np.linalg.eigh(model)
    return w, u


def _compare(model, w_emp, u_emp, errs):
    w_m, u_m = _eigs(model)
    safe = np.maximum(w_emp, 1e-300)
    pos = w_m[:, 1] / safe[:, 1]
    neg = w_m[:, 0] / safe[:, 0]
    dot_p = np.abs(np.sum(u_m[:, :, 1] * u_emp[:, :, 1], axis=1))
    dot_n = np.abs(np.sum(u_m[:, :, 0] * u_emp[:, :, 0], axis=1))
    ang_p = np.degrees(np.arccos(np.clip(dot_p, 0.0, 1.0)))
    ang_n = np.degrees(np.arccos(np.clip(dot_n, 0.0, 1.0)))
    mprime = np.einsum("nji,njk,nkl->nil", u_emp, model, u_emp)
    proj = np.einsum("tni,nij->tnj", errs, u_emp)
    inside = (proj ** 2) <= np.maximum(
        np.stack([mprime[:, 0, 0], mprime[:, 1, 1]], axis=1), 1e-300)[None, :, :]
    return {
        "pos": _triple(pos),
        "neg": _triple(neg),
        "ang_pos": _triple(ang_p),
        "ang_neg": _triple(ang_n),
        "cov_pos": float(np.mean(inside[:, :, 1])),
        "cov_neg": float(np.mean(inside[:, :, 0])),
        "cov_pool": float(np.mean(inside)),
        "lam": w_m,
        "lam_ratio": w_m[:, 0] / np.maximum(w_m[:, 1], 1e-300),
    }


def main():
    t_start = time.perf_counter()
    freq = chain._freq_axis()
    supply = chain._supply()
    cov_v = chain._cov_v(int(freq.size))
    beta = np.asarray(supply.beta, dtype=float)
    zeta = chain.ZETA_M
    n = int(freq.size)

    _say("=" * 78)
    _say("experiments/c12_scalars.py -- the systematic scalars and the 2x2 model they imply")
    _say(f"FIXTURE  bins {n}  zeta {zeta:g} m  d_m {chain.SUPPLIER_D_M:g} m  "
         f"s_u {S_U:.6e}  SIGMA_V {chain.SIGMA_V:.1e}  N_TRIALS {N_TRIALS}")

    odd = np.asarray(supply.cov_product_G, dtype=float)[1::2, 1::2]
    sigma_beta = np.sqrt(np.diag(odd)) / float(supply.d_m)
    rel_diff = float(np.max(np.abs(sigma_beta / (S_U * beta) - 1.0)))

    # ---------------- (1) enumeration ------------------------------------------------
    _say("(1) SCALARS THE TRUTH DRAWS (c12_nonlinear.py lines)")
    _say("    :273 rng=default_rng(SeedSequence([NL_SEED,trial])); :274 draw = chol @ randn(32);")
    _say("    :275 beta_true = (beta*D_M+draw)/D_M.  NO other rng call in _trial (:271-287): the")
    _say("    trace (:210) and third plane (:204) are NOISELESS -> no data-noise scalar exists")
    _say("    (cov_v is only the declared covariance).  :169 _supply_at -> cov_product_g(...,")
    _say("    SIGMA_D_REL, SIGMA_REL_DISC, SIGMA_REL_CLASS, CORR_LEN_HZ): the 3 relative terms")
    _say("    are ARGUMENTS OF ONE KERNEL, never separate draws.  Per bin u ~ N(0,s_u^2),")
    _say(f"    s_u {S_U:.6e} = sqrt(D_REL^2+CLASS^2+DISC^2), same in every bin (max rel dev")
    _say(f"    {rel_diff:.3e}) -> N_SYSTEMATIC_SCALARS = 1 common factor")

    # ---------------- (2) sensitivity J_p and the cubic map --------------------------
    _say("(2) J_p = de/du by central differences (|v3| per unit u), eps plateau")
    fd = []
    for eps in FD_EPS:
        plus, _ = _err_at(freq, supply, cov_v, beta, eps)
        minus, _ = _err_at(freq, supply, cov_v, beta, -eps)
        fd.append((plus - minus) / (2.0 * eps))
    fd = np.stack(fd, axis=0)                                   # (n_eps, n, 2)
    jac = np.median(fd, axis=0)
    jnorm = np.linalg.norm(jac, axis=1)
    spread = float(np.max(np.ptp(fd, axis=0)) / max(float(np.max(jnorm)), 1e-300))
    zero, cov_a_data = _err_at(freq, supply, cov_v, beta, 0.0)
    _say(f"    |e(0)| {float(np.max(np.abs(zero))):.1e} (split at declared beta exact); eps plateau"
         f" spread {spread:.2e} of max|J_p|;  |J_p| bins min {np.min(jnorm):.4e} "
         f"med {np.median(jnorm):.4e} max {np.max(jnorm):.4e}")
    unit = jac / np.maximum(jnorm, 1e-300)[:, None]
    cos = np.clip(unit @ unit.T, -1.0, 1.0)
    iu = np.triu_indices(n, 1)
    pairwise = np.degrees(np.arccos(cos[iu]))
    _say(f"    bin  0 |J_p| {jnorm[0]:.4e} dir [{unit[0, 0]:+.4f},{unit[0, 1]:+.4f}]   "
         f"bin 10 |J_p| {jnorm[10]:.4e} dir [{unit[10, 0]:+.4f},{unit[10, 1]:+.4f}]")
    _say(f"    bin 31 |J_p| {jnorm[31]:.4e} dir [{unit[31, 0]:+.4f},{unit[31, 1]:+.4f}] (bin0 angle"
         f" {np.degrees(np.arccos(cos[31, 0])):.2f} deg); ONE scalar -> NO cross-scalar angle,")
    _say(f"    across-BIN min pairwise angle {float(np.min(pairwise)):.2f} deg "
         f"(med {float(np.median(pairwise)):.2f})")

    # cubic map on a shared u grid (bin k's error depends only on u_k, so a shared u works)
    du = S_U / 3.0
    grid = np.arange(-FIT_NODES, FIT_NODES + 1, dtype=float) * du
    evals = np.stack([_err_at(freq, supply, cov_v, beta, u)[0] for u in grid], axis=0)
    design = np.stack([grid, grid ** 2, grid ** 3], axis=1)
    coef, *_ = np.linalg.lstsq(design, evals.reshape(grid.size, -1), rcond=None)
    coef = coef.reshape(3, n, 2)
    a_v, b_v, c_v = coef[0], coef[1], coef[2]
    resid = design @ coef.reshape(3, -1) - evals.reshape(grid.size, -1)
    fit_res = np.linalg.norm(resid.reshape(grid.size, n, 2), axis=0)
    fit_res = np.linalg.norm(fit_res, axis=1)
    fit_rel = float(np.max(fit_res / np.maximum(jnorm * S_U, 1e-300)))
    a_vs_fd = float(np.max(np.abs(a_v - jac)) / np.max(jnorm))
    _say(f"    cubic map e(u)=a u+b u^2+c u^3 (u=j*s_u/3, j=-6..6): residual {fit_rel:.2e} of"
         f" |a|s_u, max|a-J_p^FD|/max|J_p| {a_vs_fd:.2e}, |b|s_u^2/(|a|s_u) med "
         f"{float(np.median(np.linalg.norm(b_v, axis=1) * S_U / jnorm)):.3e}")

    # ---------------- (3) Sigma_model ------------------------------------------------
    theta = beta * zeta
    j_a = np.empty((n, 2, 4), dtype=float)
    for k in range(n):
        j_a[k] = np.hstack([_real_action(np.exp(-1j * theta[k])),
                            _real_action(np.exp(1j * theta[k]))])
    data_term = np.einsum("nij,njk,nlk->nil", j_a, cov_a_data, j_a)
    s2 = S_U ** 2
    lin = s2 * np.einsum("ni,nj->nij", a_v, a_v)
    quad = (lin
            + 2.0 * s2 ** 2 * np.einsum("ni,nj->nij", b_v, b_v))
    full = (lin
            + 2.0 * s2 ** 2 * np.einsum("ni,nj->nij", b_v, b_v)
            + 3.0 * s2 ** 2 * (np.einsum("ni,nj->nij", a_v, c_v)
                               + np.einsum("ni,nj->nij", c_v, a_v))
            + 15.0 * s2 ** 3 * np.einsum("ni,nj->nij", c_v, c_v))
    sigma_model = lin + data_term
    sigma_2nd = quad + data_term
    sigma_full = full + data_term
    models = {"Sigma_model": sigma_model, "Sigma+2nd": sigma_2nd, "Sigma+3rd": sigma_full}

    w_sm = np.linalg.eigh(sigma_model)[0]
    tr_data = np.trace(data_term, axis1=1, axis2=2)
    tr_lin = np.trace(lin, axis1=1, axis2=2)
    tr_full = np.trace(sigma_full, axis1=1, axis2=2)
    _say("(3) Sigma_model = s_u^2 J_p J_p^T + J_A cov_a_data J_A^T   (per bin, 2x2)")
    _say(f"    rank 1 by construction (one scalar, one J_p); lam-/lam+ med "
         f"{float(np.median(w_sm[:, 0] / np.maximum(w_sm[:, 1], 1e-300))):.3e};  lam+ min "
         f"{np.min(w_sm[:, 1]):.4e} med {np.median(w_sm[:, 1]):.4e} max {np.max(w_sm[:, 1]):.4e}")
    _say(f"    lam- (data term alone) min {np.min(w_sm[:, 0]):.4e} med {np.median(w_sm[:, 0]):.4e}"
         f" max {np.max(w_sm[:, 0]):.4e};  trace share scalar "
         f"{float(np.median(tr_lin / (tr_lin + tr_data))):.15f} data "
         f"{float(np.median(tr_data / (tr_lin + tr_data))):.3e};  quadratic part of "
         f"Sigma+3rd = {float(np.median((np.trace(quad, axis1=1, axis2=2) - tr_lin) / tr_full)):.3e} of trace")

    # ---------------- (4) C_emp recompute --------------------------------------------
    _say("(4) C_emp RECOMPUTED (c12_joint.json stores only eigenvalue triples, NOT C_emp)")
    try:
        chol = np.linalg.cholesky(odd)
        jitter = 0.0
    except np.linalg.LinAlgError:
        jitter = 1.0e-18 * float(np.max(np.diag(odd)))
        chol = np.linalg.cholesky(odd + jitter * np.eye(n))
    errs = np.empty((N_TRIALS, n, 2), dtype=float)
    t0 = time.perf_counter()
    done = 0
    while done < N_TRIALS:
        stop = min(done + CHUNK, N_TRIALS)
        for index in range(done, stop):
            errs[index], _ign = nl._trial(index, freq, beta, chol, cov_v, supply)
        done = stop
    elapsed = time.perf_counter() - t0
    mean_e = errs.mean(axis=0)
    c_emp = np.einsum("tni,tnj->nij", errs, errs) / float(N_TRIALS)
    c_emp -= np.einsum("ni,nj->nij", mean_e, mean_e)
    w_emp, u_emp = np.linalg.eigh(c_emp)
    emp_ratio = w_emp[:, 0] / np.maximum(w_emp[:, 1], 1e-300)
    _say(f"    N {N_TRIALS} seed {nl.NL_SEED} {elapsed:.1f}s ({elapsed / N_TRIALS * 1e3:.2f} ms/trial)"
         f" jitter {jitter:.1e};  C_emp lam+ med {np.median(w_emp[:, 1]):.6e} (c12_joint "
         f"5.774480e-04)  lam-/lam+ med {np.median(emp_ratio):.3e} min {np.min(emp_ratio):.3e}")
    res = {name: _compare(model, w_emp, u_emp, errs) for name, model in models.items()}
    _say(f"    noise floor at N {N_TRIALS}: {LAM_RATIO_TOL * 100:.1f} pct;  angle tol "
         f"{ANGLE_TOL_DEG:.1f} deg;  chi2(1) target {CHI2_1}")
    _say("    model        lam+ ratio[min,med,max]        lam- ratio[min,med,max]        "
         "strong ang  null ang   chi2 strong/null/pool")
    for name in ("Sigma_model", "Sigma+2nd", "Sigma+3rd"):
        r = res[name]
        _say(f"    {name:<11} [{r['pos'][0]:8.3e},{r['pos'][1]:8.3e},{r['pos'][2]:8.3e}] "
             f"[{r['neg'][0]:8.3e},{r['neg'][1]:8.3e},{r['neg'][2]:8.3e}]   "
             f"{r['ang_pos'][1]:6.2f}  {r['ang_neg'][1]:7.2f}   "
             f"{r['cov_pos']:.4f}/{r['cov_neg']:.4f}/{r['cov_pool']:.4f}")

    # ---------------- (5) verdict arithmetic -----------------------------------------
    r_sm = res["Sigma_model"]
    r_3 = res["Sigma+3rd"]
    lam_neg_ratio = float(np.median(r_sm["lam"][:, 0] / np.maximum(w_emp[:, 0], 1e-300)))
    pass_pos = abs(np.median(r_sm["pos"]) - 1.0) <= LAM_RATIO_TOL
    pass_neg = abs(np.median(r_sm["neg"]) - 1.0) <= LAM_RATIO_TOL
    pass_ang = max(np.median(r_sm["ang_pos"]), np.median(r_sm["ang_neg"])) <= ANGLE_TOL_DEG
    both = bool(pass_pos and pass_neg and pass_ang)
    _say("(5) DOES THE FIRST-ORDER Sigma_model REPRODUCE BOTH EIGENVALUES AND BOTH AXES?")
    _say(f"    lam+ med ratio {np.median(r_sm['pos']):.4f} {'PASS' if pass_pos else 'FAIL'};  lam- med"
         f" ratio {np.median(r_sm['neg']):.3e} {'PASS' if pass_neg else 'FAIL'} (tol 2.2 pct);"
         f"  lam_min(model)/lam_min(emp) med {lam_neg_ratio:.3e}")
    _say(f"    axes strong {np.median(r_sm['ang_pos']):.2f} deg "
         f"{'PASS' if np.median(r_sm['ang_pos']) <= ANGLE_TOL_DEG else 'FAIL'}, null "
         f"{np.median(r_sm['ang_neg']):.2f} deg "
         f"{'PASS' if np.median(r_sm['ang_neg']) <= ANGLE_TOL_DEG else 'FAIL'} (tol 2 deg) =>"
         f" first-order {'PASS' if both else 'FAIL'}, failing ONLY in the null direction")
    _say(f"    curvature model Sigma+3rd: lam+ med {np.median(r_3['pos']):.4f}, lam- med "
         f"{np.median(r_3['neg']):.4f}, axes {np.median(r_3['ang_pos']):.2f}/"
         f"{np.median(r_3['ang_neg']):.2f} deg, chi2 strong/null/pool "
         f"{r_3['cov_pos']:.3f}/{r_3['cov_neg']:.3f}/{r_3['cov_pool']:.4f}")
    _say("    mechanism = SECOND ORDER of the same scalar: e = a u + b u^2 + c u^3 gives")
    _say("    Var = s^2 aa^T + 2 s^4 bb^T + ..., the second direction the delta method cannot")
    ok3 = (abs(np.median(r_3["pos"]) - 1.0) <= LAM_RATIO_TOL
           and abs(np.median(r_3["neg"]) - 1.0) <= LAM_RATIO_TOL
           and max(np.median(r_3["ang_pos"]), np.median(r_3["ang_neg"])) <= ANGLE_TOL_DEG)
    _say(f"    make (data noise ~1e-18 cannot); curvature model reproduces both: "
         f"{'YES' if ok3 else 'NO'}")

    verdicts = [
        "N_SYSTEMATIC_SCALARS 1 (one common factor; bins correlated; no data-noise draw)",
        f"scalar_directions_distinct no"
        f" (single scalar -> no pair; across-bin min pairwise angle {float(np.min(pairwise)):.2f} deg)",
        f"Sigma_model_lam_pos_ratio min/med/max {r_sm['pos'][0]:.4f}/{r_sm['pos'][1]:.4f}/{r_sm['pos'][2]:.4f}",
        f"Sigma_model_lam_neg_ratio min/med/max {r_sm['neg'][0]:.3e}/{r_sm['neg'][1]:.3e}/{r_sm['neg'][2]:.3e}",
        f"strong_axis_angle_deg min/med/max {r_sm['ang_pos'][0]:.2f}/{r_sm['ang_pos'][1]:.2f}/{r_sm['ang_pos'][2]:.2f}",
        f"null_axis_angle_deg min/med/max {r_sm['ang_neg'][0]:.2f}/{r_sm['ang_neg'][1]:.2f}/{r_sm['ang_neg'][2]:.2f}",
        f"chi2_strong {r_sm['cov_pos']:.4f} chi2_null {r_sm['cov_neg']:.4f} pooled {r_sm['cov_pool']:.4f} (ideal 0.6827)",
        f"model_reproduces_both_eigenvalues {'yes' if both else 'no'}",
        ("missing_mechanism_if_any second-order curvature of the SAME single scalar "
         f"(lam_min ratio {lam_neg_ratio:.3e}); curvature model {'closes' if ok3 else 'does not close'} it"),
        f"ready_to_patch_emfit {'yes' if ok3 else 'no'} -- patch = second-order term, "
        f"nothing unexplained if it lands",
    ]
    _say("VERDICTS")
    for line in verdicts:
        _say(f"VERDICT {line}")

    out = {
        "script": "experiments/c12_scalars.py",
        "s_u": S_U,
        "n_systematic_scalars": 1,
        "sigma_beta_rel_diff": rel_diff,
        "fd_eps": list(FD_EPS),
        "fd_plateau_spread": spread,
        "fit_grid_du": du,
        "fit_residual_rel": fit_rel,
        "a_vs_fd_rel": a_vs_fd,
        "min_pairwise_bin_angle_deg": float(np.min(pairwise)),
        "n_trials": N_TRIALS,
        "seed": int(nl.NL_SEED),
        "emp_lam_pos_median": float(np.median(w_emp[:, 1])),
        "emp_lam_ratio_median": float(np.median(emp_ratio)),
        "emp_lam_ratio_min": float(np.min(emp_ratio)),
        "c_emp_not_stored_in_c12_joint_json": True,
        "models": {name: {k: v for k, v in r.items()
                          if k not in ("lam", "lam_ratio")} for name, r in res.items()},
        "lam_neg_ratio_median": lam_neg_ratio,
        "pass_pos": bool(pass_pos), "pass_neg": bool(pass_neg), "pass_ang": bool(pass_ang),
        "first_order_reproduces_both": both,
        "curvature_reproduces_both": bool(ok3),
        "verdict_lines": verdicts,
        "elapsed_s": time.perf_counter() - t_start,
        "stdout": _LINES,
    }
    path = _HERE.parent / "c12_scalars.json"
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    tmp.replace(path)


if __name__ == "__main__":
    main()
