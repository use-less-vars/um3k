"""experiments/c12_error_channel.py -- VERIFY the declared-systematic error channel.

Six checks, one line each, against the already-patched ``emfit/c12_inversion.py``
(``DeclaredSystematic``, ``DeclaredCurvature``, ``cov_error``,
``prediction_uncertainty_covariance()``).  This file WRITES NOTHING into ``emfit/`` and
edits no existing experiment: it is a verification harness only.

  CHECK 1  declaring a systematic does not move the amplitude channel (bit identity);
  CHECK 2  the per-bin declared scalar ``s_k`` equals ``S_U`` from the chain fixture;
  CHECK 3a ``cov_error`` against the five-parameter reference M2e, minus-sign amplitude
           column (PASS <= 1e-8: the reference's ``jac_u`` is finite-difference);
  CHECK 3b the same with the plus-sign column M2, which must now be O(1) away -- the
           patch must NOT reproduce it (that object was the double-negated sign defect);
  CHECK 4  the curvature assembly, against 2 s^4 bb^T + 3 s^4 (a c^T + c a^T) + 15 s^6 cc^T
           with ``a`` rebuilt here from the same sensitivities the patch uses;
  CHECK 5  the amplitude channel is NOT the error channel (eigenvalue ratio, principal
           angle between the dominant eigenvectors);
  CHECK 6  the three refusals, plus ``prediction_uncertainty_covariance()`` on both paths;
  CHECK 7  both channels against the EMPIRICAL per-bin third-plane covariance of the
           nonlinear MC draws that ``experiments/c12_nonlinear.py`` already made (its
           ``c12_nonlinear_state.npz``, no new Monte Carlo).

Run: ``python3 experiments/c12_error_channel.py``
"""

from __future__ import annotations

import json
import math
import pathlib
import sys

import numpy as np

_HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(_HERE.parents[1]))
sys.path.insert(0, str(_HERE.parent))

import c12_chain as chain  # noqa: E402  the fixture, verbatim
import c12_joint as joint  # noqa: E402  _jac_u, import-safe
import c12_nonlinear as nl  # noqa: E402  the truth machinery
from emfit.c12_inversion import (  # noqa: E402
    C12InversionRefused,
    DeclaredCurvature,
    DeclaredSystematic,
    _real_action,
    amplitude_sensitivity,
    predict_third_plane,
    split_record,
)

S_U = math.sqrt(
    chain.SIGMA_D_REL ** 2 + chain.SIGMA_REL_CLASS ** 2 + chain.SIGMA_REL_DISC ** 2
)
FIT_NODES = 6
TOL = 1.0e-10
TOL_REF = 1.0e-8   # the M2e reference's own jac_u is finite-difference


def _say(text=""):
    print(text, flush=True)


def _verdict(name, passed, detail):
    _say(f"{name}: {'PASS' if passed else 'FAIL'} {detail}")


def _same(first, second):
    if first is None or second is None:
        return first is None and second is None
    return bool(np.array_equal(first, second))


def _code_of(call):
    """The refusal code the call raises, or ``NO_REFUSAL``."""
    try:
        call()
    except C12InversionRefused as exc:
        return exc.code
    return "NO_REFUSAL"


def _err_at(freq, supply, cov_v, beta, u):
    """The interleaved (n, 2) prediction error at ``beta_true = beta (1 + u)``."""
    beta_true = beta * (1.0 + u)
    record = chain._record(trace=nl._trace_at(freq, beta_true))
    split = split_record(record, supply, cov_v=cov_v)
    third = nl._phasor_at(freq, chain.ZETA_M, beta_true)
    pred = predict_third_plane(split, chain._carrier(record, third), chain.ZETA_M)
    err = np.asarray(pred.prediction_error, dtype=complex)
    return np.stack([err.real, err.imag], axis=1)


def main():
    freq = chain._freq_axis()
    supply = chain._supply()
    cov_v = chain._cov_v(int(freq.size))
    beta = np.asarray(supply.beta, dtype=float)
    zeta = chain.ZETA_M
    n = int(freq.size)
    d = float(chain.SEPARATION_M)
    d_m = float(supply.d_m)
    product_covariance = np.asarray(supply.cov_product_G, dtype=float)

    # the split the estimator forms at the declared beta (noise-free data), and the
    # third-plane carrier that keeps a measured row so measured/prediction_error exist
    record = chain._record(trace=nl._trace_at(freq, beta))
    carrier = chain._carrier(record, chain._phasor(freq, zeta))
    split = split_record(record, supply, cov_v=cov_v)

    # the identity bin map: split_record(freq_hz=None) uses np.arange(n), which is the
    # same slicing DeclaredSystematic.from_supply reproduces
    bin_index = np.arange(n, dtype=int)
    pred_default = predict_third_plane(split, carrier, zeta)
    systematic = DeclaredSystematic.from_supply(supply, bin_index)
    pred_sys = predict_third_plane(split, carrier, zeta, systematic=systematic)

    _say("experiments/c12_error_channel.py -- the declared-systematic error channel")
    _say(f"FIXTURE  bins {n}  zeta {zeta:g} m  d {d:g} m  d_m {d_m:g} m  s_u {S_U:.6e}")

    # ---- CHECK 1: bit identity ------------------------------------------------------
    identical = (
        np.array_equal(pred_default.cov_predicted, pred_sys.cov_predicted)
        and _same(pred_default.predicted, pred_sys.predicted)
        and _same(pred_default.measured, pred_sys.measured)
        and _same(pred_default.prediction_error, pred_sys.prediction_error)
    )
    _verdict(
        "CHECK 1 BIT_IDENTITY", identical,
        f"identical={bool(identical)}"
        f" | default conditional_on_declared_beta={pred_default.conditional_on_declared_beta}"
        f" error_channel={pred_default.error_channel}"
        f" cov_error_is_None={pred_default.cov_error is None}"
        f" | systematic conditional_on_declared_beta={pred_sys.conditional_on_declared_beta}"
        f" error_channel={pred_sys.error_channel}"
        f" cov_error_is_None={pred_sys.cov_error is None}"
        f" | max|cov_predicted| {float(np.max(np.abs(pred_default.cov_predicted))):.6e}",
    )

    # ---- CHECK 2: the one declared scalar -------------------------------------------
    declared_scalar = np.empty(n, dtype=float)
    for k in range(n):
        block = product_covariance[2 * k:2 * k + 2, 2 * k:2 * k + 2]
        pivot = int(np.argmax(np.diag(block)))
        factor = block[:, pivot] / math.sqrt(float(block[pivot, pivot]))
        declared_scalar[k] = float(np.linalg.norm(factor)) / (
            abs(float(beta[k])) * d_m
        )
    scalar_rel = float(np.max(np.abs(declared_scalar / S_U - 1.0)))
    _verdict(
        "CHECK 2 THE_SCALAR", scalar_rel <= TOL,
        f"s min {float(declared_scalar.min()):.12e}"
        f" max {float(declared_scalar.max()):.12e}"
        f" spread {float(declared_scalar.max() - declared_scalar.min()):.3e}"
        f" | s_u {S_U:.12e} | max|s/s_u-1| {scalar_rel:.3e} (<= {TOL:g})",
    )

    # ---- CHECK 3: equivalence to M2e ------------------------------------------------
    theta = beta * zeta
    forward = np.exp(-1j * theta)
    backward = np.exp(1j * theta)
    j_a = np.empty((n, 2, 4), dtype=float)
    for k in range(n):
        j_a[k] = np.hstack([_real_action(forward[k]), _real_action(backward[k])])
    dv_dbeta = 1j * zeta * (
        np.full(n, chain.A_MINUS, complex) * backward
        - np.full(n, chain.A_PLUS, complex) * forward
    )
    j_beta = np.stack([dv_dbeta.real, dv_dbeta.imag], axis=1)
    jac_u, fd_spread, fd_beta_err = joint._jac_u(freq, supply, cov_v, beta)
    sigma = np.zeros((n, 5, 5), dtype=float)
    sigma[:, 0:4, 0:4] = np.asarray(split.cov_a_data, dtype=float)
    sigma += (S_U ** 2) * np.einsum("ni,nj->nij", jac_u, jac_u)
    j_minus = np.concatenate([-j_a, j_beta[:, :, None]], axis=2)
    m2e = np.einsum("nij,njk,nlk->nil", j_minus, sigma, j_minus)
    # the same Sigma carried with the design's plus signs, reported as a number on the
    # same line so a deviation names which convention cov_error follows
    j_plus = np.concatenate([j_a, j_beta[:, :, None]], axis=2)
    m2 = np.einsum("nij,njk,nlk->nil", j_plus, sigma, j_plus)

    def _rel(model):
        num = np.max(np.linalg.norm(pred_sys.cov_error - model, axis=(1, 2)))
        return float(num / np.max(np.linalg.norm(model, axis=(1, 2))))

    rel_m2e = _rel(m2e)
    rel_m2 = _rel(m2)
    _verdict(
        "CHECK 3a EQUIVALENCE_TO_M2e", rel_m2e <= TOL_REF,
        f"minus-sign reference max_k||cov_error-M2e||/max_k||M2e|| {rel_m2e:.6e}"
        f" (<= {TOL_REF:g}, finite-difference floor)"
        f" | fd_plateau_spread {fd_spread:.3e} fd_beta_col_rel {fd_beta_err:.3e}"
        f" | ||M2e||max {float(np.max(np.linalg.norm(m2e, axis=(1, 2)))):.6e}"
        f" ||cov_error||max"
        f" {float(np.max(np.linalg.norm(pred_sys.cov_error, axis=(1, 2)))):.6e}",
    )
    _verdict(
        "CHECK 3b EQUIVALENCE_TO_M2", rel_m2 >= 1.0e-1,
        f"plus-sign wrong object max_k||cov_error-M2||/max_k||M2|| {rel_m2:.6e}"
        f" (must be O(1), i.e. >= 1e-01: the patch no longer reproduces it)"
        f" | ||M2||max {float(np.max(np.linalg.norm(m2, axis=(1, 2)))):.6e}",
    )

    # ---- CHECK 4: curvature assembly ------------------------------------------------
    second = third = None
    source = "c12_scalars.json"
    scalars_path = _HERE.with_name("c12_scalars.json")
    if scalars_path.exists():
        payload = json.loads(scalars_path.read_text(encoding="utf-8"))
        if "second" in payload and "third" in payload:
            second = np.asarray(payload["second"], dtype=float)
            third = np.asarray(payload["third"], dtype=float)
    if second is None or third is None:
        # refit the cubic e(u) = a u + b u^2 + c u^3 on the same map c12_scalars.py used
        grid = np.arange(-FIT_NODES, FIT_NODES + 1, dtype=float) * (S_U / 3.0)
        evals = np.stack(
            [_err_at(freq, supply, cov_v, beta, float(u)) for u in grid], axis=0
        )
        design = np.stack([grid, grid ** 2, grid ** 3], axis=1)
        coef = np.linalg.lstsq(design, evals.reshape(grid.size, -1), rcond=None)[0]
        coef = coef.reshape(3, n, 2)
        second, third = coef[1], coef[2]
        source = "REFIT (c12_scalars.json stores no per-bin second/third)"
    curvature = DeclaredCurvature(second=second, third=third, sigma_u=S_U)
    pred_curv = predict_third_plane(
        split, carrier, zeta, systematic=systematic, curvature=curvature
    )
    # a: the sensitivity of the error to the declared scalar, rebuilt here from the same
    # single-scalar factor and the same beta_link the patch uses
    own_a = np.empty((n, 2), dtype=float)
    beta_link = float(systematic.beta_link)
    for k in range(n):
        block = product_covariance[2 * k:2 * k + 2, 2 * k:2 * k + 2]
        pivot = int(np.argmax(np.diag(block)))
        factor = block[:, pivot] / math.sqrt(float(block[pivot, pivot]))
        amplitudes = np.array(
            [split.a_plus[k].real, split.a_plus[k].imag,
             split.a_minus[k].real, split.a_minus[k].imag],
            dtype=float,
        )
        sens = amplitude_sensitivity(float(beta[k]) * d, d, d_m, amplitudes)
        own_a[k] = (
            j_beta[k] * (beta_link * S_U * float(beta[k]))
            + j_a[k] @ (sens @ factor)
        )
    s = S_U
    expected = (
        2.0 * s ** 4 * np.einsum("ni,nj->nij", second, second)
        + 3.0 * s ** 4 * (
            np.einsum("ni,nj->nij", own_a, third)
            + np.einsum("ni,nj->nij", third, own_a)
        )
        + 15.0 * s ** 6 * np.einsum("ni,nj->nij", third, third)
    )
    delta = pred_curv.cov_error - pred_sys.cov_error
    curv_rel = float(
        np.max(np.linalg.norm(delta - expected, axis=(1, 2)))
        / np.max(np.linalg.norm(delta, axis=(1, 2)))
    )
    flagged = pred_curv.cov_error_includes_declared_curvature is True
    _verdict(
        "CHECK 4 CURVATURE_ASSEMBLY", (curv_rel <= TOL and flagged),
        f"includes_declared_curvature={flagged}"
        f" | max rel dev {curv_rel:.6e} (<= {TOL:g})"
        f" | source {source}"
        f" | ||delta||max {float(np.max(np.linalg.norm(delta, axis=(1, 2)))):.6e}"
        f" ||expected||max {float(np.max(np.linalg.norm(expected, axis=(1, 2)))):.6e}",
    )

    # ---- CHECK 5: the error is not the estimate's response -------------------------
    w_pred, u_pred = np.linalg.eigh(np.asarray(pred_sys.cov_predicted, dtype=float))
    w_err, u_err = np.linalg.eigh(np.asarray(pred_sys.cov_error, dtype=float))
    ratio = w_pred[:, 1] / w_err[:, 1]
    dots = np.abs(np.sum(u_pred[:, :, 1] * u_err[:, :, 1], axis=1))
    angle = np.degrees(np.arccos(np.clip(dots, 0.0, 1.0)))
    _verdict(
        "CHECK 5 ERROR_VS_ESTIMATE",
        (float(np.median(angle)) >= 45.0 and float(np.median(ratio)) <= 0.5),
        f"conditional channel vs error channel: median principal angle"
        f" {float(np.median(angle)):.3f} deg"
        f" [min {float(angle.min()):.3f} max {float(angle.max()):.3f}] (>= 45 deg)"
        f" | median lam+_predicted/lam+_error {float(np.median(ratio)):.6e}"
        f" [min {float(ratio.min()):.6e} max {float(ratio.max()):.6e}] (<= 0.5)"
        f" | lam+_error med {float(np.median(w_err[:, 1])):.6e}"
        f" lam+_predicted med {float(np.median(w_pred[:, 1])):.6e}",
    )

    # ---- CHECK 6: refusals ----------------------------------------------------------
    declared_blocks = np.asarray(systematic.product_covariance, dtype=float)
    rank_two = DeclaredSystematic(
        product_covariance=declared_blocks + 0.01 * np.eye(2)[None, :, :]
    )
    scaled = DeclaredSystematic(product_covariance=declared_blocks * 1.5)
    code_rank = _code_of(
        lambda: predict_third_plane(split, carrier, zeta, systematic=rank_two)
    )
    code_scaled = _code_of(
        lambda: predict_third_plane(split, carrier, zeta, systematic=scaled)
    )
    code_undeclared = _code_of(pred_default.prediction_uncertainty_covariance)
    declared_shape = np.shape(pred_sys.prediction_uncertainty_covariance())
    want_rank = "C12_DECLARED_SYSTEMATIC_NOT_SINGLE_SCALAR"
    want_scaled = "C12_DECLARED_SYSTEMATIC_INCONSISTENT"
    want_undeclared = "C12_PREDICTION_UNCERTAINTY_NOT_DECLARED"
    ok6 = (
        code_rank == want_rank
        and code_scaled == want_scaled
        and code_undeclared == want_undeclared
        and declared_shape == (n, 2, 2)
    )
    _verdict(
        "CHECK 6 REFUSALS", ok6,
        f"(a) block+0.01I {code_rank}"
        f" | (b) block*1.5 {code_scaled}"
        f" | (c) default {code_undeclared}"
        f" systematic shape {declared_shape}"
        f" | default cov_error_is_None={pred_default.cov_error is None}",
    )

    # ---- CHECK 7: the empirical third-plane covariance of the SAME MC draws ---------
    state_path = _HERE.with_name("c12_nonlinear_state.npz")
    if not state_path.exists():
        _say(f"CHECK 7 MC: SKIPPED no {state_path.name} (run experiments/c12_nonlinear.py)")
    else:
        state = np.load(state_path)
        trials = int(state["trials_done"])
        state_seed = int(state["seed"])
        draws = np.asarray(state["errors"], dtype=float)
        if draws.shape != (trials, n, 2) or trials < 2000:
            _say(f"CHECK 7 MC: SKIPPED state holds {draws.shape} at {trials} trials")
        elif state_seed != int(nl.NL_SEED):
            _say(f"CHECK 7 MC: SKIPPED stored seed {state_seed} != NL_SEED {nl.NL_SEED}")
        else:
            # the harness of experiments/c12_nonlinear.py already drew these: no new MC
            empirical = np.einsum("tki,tkj->kij", draws, draws) / trials
            w_emp, u_emp = np.linalg.eigh(empirical)
            cell = {}
            for label, model in (
                ("conditional", np.asarray(pred_sys.cov_predicted, dtype=float)),
                ("error", np.asarray(pred_sys.cov_error, dtype=float)),
            ):
                w_mod, u_mod = np.linalg.eigh(model)
                over = w_emp[:, 1] / w_mod[:, 1]
                dot = np.abs(np.sum(u_mod[:, :, 1] * u_emp[:, :, 1], axis=1))
                cell[label] = (
                    float(np.median(over)),
                    1.0 / float(np.median(over)),
                    float(np.median(np.degrees(np.arccos(np.clip(dot, 0.0, 1.0))))),
                )
            ok7 = (
                abs(cell["error"][0] - 1.0) <= 0.25
                and cell["error"][2] <= 2.0
                and cell["conditional"][2] >= 45.0
            )
            _verdict(
                "CHECK 7 MC_V3_COVARIANCE", ok7,
                f"draws {trials} seed {state_seed} (c12_nonlinear.py's own)"
                f" | conditional lam+_emp/lam+_model"
                f" {cell['conditional'][0]:.4f} (model/emp {cell['conditional'][1]:.4f})"
                f" angle {cell['conditional'][2]:.2f} deg"
                f" | error lam+_emp/lam+_model {cell['error'][0]:.4f}"
                f" (model/emp {cell['error'][1]:.4f}) angle {cell['error'][2]:.3f} deg"
                f" | lam+_emp med {float(np.median(w_emp[:, 1])):.6e}",
            )

    _say("SIGN FIX DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
