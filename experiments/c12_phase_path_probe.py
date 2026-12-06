#!/usr/bin/env python3
"""experiments/c12_phase_path_probe.py -- the phase-path probe.

THE QUESTION.  On the near-null direction of the empirical 2x2 covariance ``C_emp`` the declared
prediction-error covariance ``cov_error`` reports a variance of ~1.38e-18 (its ``eps * ||Sigma||``
floor) while the 4000-draw ensemble reports ~1.45e-06.  Twelve decades.  Is the cause (i) an
omitted PHASE PATH in the propagation, (ii) a numerically unreachable cancellation, or (iii) a
genuinely SECOND-ORDER effect that no delta-method covariance carries?

WHAT THIS SCRIPT DOES, in order:
  S1  loads the pre-registered draws.  Preferred source: ``experiments/c12_nonlinear_state.npz``,
      which already holds the 4000 trial error vectors (seed 20240117, unchanged).  Otherwise it
      runs ``c12_nonlinear._trial`` for ``--n`` draws with the same seed machinery.  It verifies
      the draw set against any per-bin empirical eigenvalues stored in the committed JSON before
      printing anything else, and it PRINTS the check, pass or fail.
  S2  builds ``C_emp`` per bin and takes its near-null eigenvector ``u_null``.
  S3  builds the DECLARED split at the declared beta and evaluates the module's own
      ``cov_predicted`` and ``cov_error`` on that same ground, then projects both on ``u_null``.
  S4  finite-differences the PHASE PATH: the truth-side third phasor
      ``v3 = A+ exp(-j beta zeta) + A- exp(+j beta zeta)`` is perturbed through ``beta_true =
      beta (1+u)`` and the projected observable's sensitivity and curvature are formed, then
      turned into variances with the declared variance of ``u``.  The reported ratio
      (phase-path + curvature variance) / (empirical variance) is the answer to "would including
      the phase path close the gap".

RESTARTABLE.  Stage output goes to ``artifacts/c12_phase_probe/`` inside the repo (NOT /tmp,
which is not shared between calls).  ``--restart`` off means "reuse the cache".

NOT A VERDICT.  Nothing here calls ``request_validation_verdict``; nothing under ``emfit/`` or in
any committed JSON fixture is written.  ``TEM_VELOCITY`` is never scaled.

    python3 experiments/c12_phase_path_probe.py --n 400          # small-N, quick
    python3 experiments/c12_phase_path_probe.py                  # full 4000 draws from the state
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments import c12_chain as chain          # noqa: E402
from experiments import c12_nonlinear as nl         # noqa: E402

from emfit.c12_inversion import (                   # noqa: E402
    DeclaredSystematic,
    _real_action,
    amplitude_sensitivity,
    predict_third_plane,
    split_record,
)

CACHE = ROOT / "artifacts" / "c12_phase_probe"
STATE = ROOT / "experiments" / "c12_nonlinear_state.npz"
DIAG_JSON = ROOT / "experiments" / "c12_nl_diag.json"

H_PHASE = 1.0e-6        # central-difference step for dv3/du (linear sensitivity)
H_CURV = 1.0e-3         # step for the second difference (curvature); sigma_u ~ 1e-2


def say(text: str = "") -> None:
    print(text, flush=True)


def rule(title: str = "") -> None:
    say("=" * 78)
    if title:
        say(title)
        say("=" * 78)


# ---------------------------------------------------------------------------
# S1 -- the draws
# ---------------------------------------------------------------------------

def stored_empirical_eigenvalues():
    """Any committed per-bin empirical eigenvalues, found by a tolerant search."""
    if not DIAG_JSON.exists():
        return None, None
    blob = json.loads(DIAG_JSON.read_text())
    found = []

    def walk(node, path):
        if isinstance(node, dict):
            for key, value in node.items():
                walk(value, f"{path}/{key}")
        elif isinstance(node, list) and len(node) == int(nl.N_FREQ):
            low = path.lower()
            if "empir" in low and ("eig" in low or "lambda" in low):
                found.append((path, node))

    walk(blob, "")
    for path, node in sorted(found, key=lambda item: len(item[0])):
        try:
            array = np.asarray(node, dtype=float)
        except (TypeError, ValueError):
            continue
        if array.ndim == 2 and array.shape[1] == 2:
            return path, array
    return None, None


def stage_draws(n_requested: int, restart: bool) -> tuple[np.ndarray, str, int]:
    """Return (errors (T, n, 2), provenance string, seed)."""
    cache = CACHE / f"errors_n{n_requested}.npz"
    if cache.exists() and not restart:
        blob = np.load(cache)
        say(f"S1 CACHE      {cache.relative_to(ROOT)}  errors {blob['errors'].shape}")
        return np.asarray(blob["errors"]), f"cache {cache.name}", int(blob["seed"])

    if STATE.exists():
        blob = np.load(STATE)
        seed = int(blob["seed"])
        done = int(blob["trials_done"])
        if seed != nl.NL_SEED:
            raise SystemExit(f"REFUSED: state seed {seed} != NL_SEED {nl.NL_SEED}")
        if n_requested <= done:
            errors = np.asarray(blob["errors"][:n_requested], dtype=float)
            provenance = (f"experiments/c12_nonlinear_state.npz, first {n_requested} of {done} "
                          f"pre-registered trials (seed {seed}, no resampling)")
            say(f"S1 DRAW SET   {provenance}")
        else:
            errors = None
            provenance = ""
    else:
        errors, provenance, seed = None, "", nl.NL_SEED

    if errors is None:
        freq = chain._freq_axis()
        supply = chain._supply()
        cov_v = chain._cov_v(int(nl.N_FREQ))
        beta = np.asarray(supply.beta, dtype=float)
        block = np.asarray(supply.cov_product_G, dtype=float)[1::2, 1::2]
        chol = np.linalg.cholesky(block + 1.0e-30 * np.eye(block.shape[0]))
        errors = np.empty((n_requested, int(nl.N_FREQ), 2), dtype=float)
        say(f"S1 DRAW SET   running {n_requested} trials of c12_nonlinear._trial "
            f"(seed {nl.NL_SEED})")
        for trial in range(n_requested):
            interleaved, _ = nl._trial(trial, freq, beta, chol, cov_v, supply)
            errors[trial] = interleaved
            if trial % 25 == 0 or trial + 1 == n_requested:
                frac = 100.0 * (trial + 1) / n_requested
                print(f"\rS1 progress   {trial + 1}/{n_requested} trials  {frac:5.1f}%  "
                      f"eta {0.0:5.1f}s", end="", flush=True)
        print(flush=True)
        provenance = f"recomputed {n_requested} trials of c12_nonlinear._trial (seed {nl.NL_SEED})"
    else:
        seed = int(np.load(STATE)["seed"])

    CACHE.mkdir(parents=True, exist_ok=True)
    np.savez(CACHE / f"errors_n{n_requested}.npz", errors=errors, seed=np.int64(seed))
    return errors, provenance, seed


def stage_verify(errors: np.ndarray, empirical: np.ndarray) -> dict:
    path, stored = stored_empirical_eigenvalues()
    report = {"stored_key": path, "n_trials": int(errors.shape[0])}
    if stored is None:
        report["verdict"] = "NO_STORED_EIGENVALUES_FOUND (self-consistency only)"
        say("S1 REPRO      no per-bin empirical eigenvalues found in the committed JSON; "
            "the draw set is used as-is")
        return report
    model = np.sort(empirical, axis=1)
    stored_sorted = np.sort(stored, axis=1)
    denom = np.maximum(np.abs(stored_sorted), 1.0e-300)
    dev = float(np.max(np.abs(model - stored_sorted) / denom))
    report.update(stored_key=path, max_rel_dev=dev,
                  verdict="REPRODUCED" if dev <= 1.0e-12 else "MISMATCH")
    say(f"S1 REPRO      empirical eigenvalues vs {path}: max rel dev {dev:.6e} "
        f"-> {report['verdict']}")
    if dev > 1.0e-12:
        say("S1 REPRO      NOTE a mismatch is expected when --n is smaller than the committed "
            "trial count; only the full draw set can reproduce it exactly")
    return report


# ---------------------------------------------------------------------------
# S3 -- the declared build
# ---------------------------------------------------------------------------

def stage_declared(freq, supply, cov_v, beta):
    record = chain._admitted_record()
    split = split_record(record, supply, cov_v=cov_v)
    carrier = chain._carrier(record, chain._phasor(freq, nl.ZETA_M))
    systematic = DeclaredSystematic.from_supply(supply, np.arange(int(nl.N_FREQ), dtype=int))
    result = predict_third_plane(split, carrier, nl.ZETA_M, systematic=systematic)
    return (
        np.asarray(result.cov_predicted, dtype=float),
        np.asarray(result.cov_error, dtype=float),
        bool(result.cov_error_includes_declared_curvature),
        str(result.error_channel),
    )


def err_at(freq, supply, cov_v, beta, u: float) -> np.ndarray:
    """The trial's interleaved (n, 2) prediction error at beta_true = beta (1 + u).

    Verbatim in shape and content to experiments/c12_scalars.py:81-93, so the finite difference
    below walks the SAME error definition the Monte Carlo walks.
    """
    beta_true = beta * (1.0 + u)
    trace = nl._trace_at(freq, beta_true)
    third = nl._phasor_at(freq, nl.ZETA_M, beta_true)
    record = chain._record(trace=trace)
    if chain._admit(record) is not True:
        raise RuntimeError("the real C11 admission refused a truth record")
    split = split_record(record, supply, cov_v=cov_v)
    prediction = predict_third_plane(split, chain._carrier(record, third), nl.ZETA_M)
    err = np.asarray(prediction.prediction_error, dtype=complex)
    return np.stack([err.real, err.imag], axis=1)


def stage_reconcile(freq, supply, cov_v, beta, u_null, var_emp, cov_pred, cov_error) -> dict:
    """S6 -- reconcile the committed ``eigvalsh(cov_error)[0]`` headline with the projection.

    ``eigvalsh(cov_error)[0]`` and ``u @ cov_error @ u`` for a FOREIGN direction ``u`` are two
    different numbers whenever the two directions differ; on a matrix with condition 4e14 a
    0.1-degree direction error moves the quadratic form by many decades.  This stage prints,
    per bin, both numbers, the direction error that separates them, and the decomposition of
    the projected error slope into the two terms added at ``emfit/c12_inversion.py:921-926``.
    Read-only: nothing outside ``artifacts/`` is written.
    """
    record = chain._admitted_record()
    split = split_record(record, supply, cov_v=cov_v)
    d = float(split.separation_m)
    d_m = float(split.supplier_d_m)
    zeta = float(nl.ZETA_M)
    n = int(nl.N_FREQ)
    beta = np.asarray(split.beta, dtype=float)
    theta = beta * zeta
    forward = np.exp(-1j * theta)
    backward = np.exp(1j * theta)
    a_plus = np.asarray(split.a_plus, dtype=complex)
    a_minus = np.asarray(split.a_minus, dtype=complex)
    product_covariance = np.asarray(supply.cov_product_G, dtype=float)

    a_err = np.empty((n, 2), dtype=float)
    rows = []
    worst_rebuild = 0.0
    s_declared = []
    for k in range(n):
        v = np.asarray(u_null[k], dtype=float)
        jacobian = np.hstack([_real_action(forward[k]), _real_action(backward[k])])
        block = product_covariance[2 * k:2 * k + 2, 2 * k:2 * k + 2]
        pivot = int(np.argmax(np.diag(block)))
        factor = block[:, pivot] / math.sqrt(float(block[pivot, pivot]))
        magnitude = abs(float(beta[k])) * d_m
        amplitudes = np.array(
            [a_plus[k].real, a_plus[k].imag, a_minus[k].real, a_minus[k].imag], dtype=float
        )
        sens = amplitude_sensitivity(float(beta[k]) * d, d, d_m, amplitudes)
        s_k = float(np.linalg.norm(factor)) / magnitude
        s_declared.append(s_k)
        v_beta = 1j * zeta * (a_minus[k] * backward[k] - a_plus[k] * forward[k])
        j_beta = np.array([v_beta.real, v_beta.imag], dtype=float)
        term_phase = j_beta * (s_k * float(beta[k]))          # :921-923, truth side
        term_amp = jacobian @ (sens @ factor)                 # :924-926, estimate side
        a_error = term_phase + term_amp
        a_err[k] = a_error
        data_cov = jacobian @ split.cov_a_data[k] @ jacobian.T
        rebuilt = np.outer(a_error, a_error) + data_cov
        scale = max(float(np.abs(cov_error[k]).max()), 1.0e-300)
        worst_rebuild = max(worst_rebuild,
                            float(np.abs(rebuilt - cov_error[k]).max()) / scale)

        w_err, vec_err = np.linalg.eigh(np.asarray(cov_error[k], dtype=float))
        w_pred, vec_pred = np.linalg.eigh(np.asarray(cov_pred[k], dtype=float))
        ang_err = math.degrees(math.acos(float(np.clip(abs(v @ vec_err[:, 0]), 0.0, 1.0))))
        ang_pred = math.degrees(math.acos(float(np.clip(abs(v @ vec_pred[:, 0]), 0.0, 1.0))))
        q_err = float(v @ cov_error[k] @ v)
        q_pred = float(v @ cov_pred[k] @ v)
        sin2_err = math.sin(math.radians(ang_err)) ** 2
        sin2_pred = math.sin(math.radians(ang_pred)) ** 2
        rows.append({
            "bin": k,
            "emp": float(var_emp[k]),
            "q_err": q_err,
            "lam_min_err": float(w_err[0]),
            "lam_max_err": float(w_err[1]),
            "ang_err_deg": ang_err,
            "predict_err_from_angle": float(sin2_err * w_err[1]),
            "q_pred": q_pred,
            "lam_min_pred": float(w_pred[0]),
            "lam_max_pred": float(w_pred[1]),
            "ang_pred_deg": ang_pred,
            "predict_pred_from_angle": float(sin2_pred * w_pred[1]),
            "proj_phase_term": float(v @ term_phase),
            "proj_amp_term": float(v @ term_amp),
            "proj_sum": float(v @ (term_phase + term_amp)),
            "q_data_noise": float(v @ data_cov @ v),
            "q_curv_module": 0.0,
            "q_curv_fd": 0.0,
        })

    s_curv = float(np.median(s_declared))
    spread = (max(s_declared) - min(s_declared)) / s_curv
    grid = np.arange(-3, 4, dtype=float) * (s_curv / 3.0)
    evals = np.stack([err_at(freq, supply, cov_v, beta, float(u)) for u in grid], axis=0)
    design = np.stack([grid, grid ** 2, grid ** 3], axis=1)
    coef = np.linalg.lstsq(design, evals.reshape(grid.size, -1), rcond=None)[0]
    coef = coef.reshape(3, int(nl.N_FREQ), 2)
    for row in rows:
        k = int(row["bin"])
        v = np.asarray(u_null[k], dtype=float)
        qa = float(v @ a_err[k])
        qb = float(v @ coef[1][k])
        qc = float(v @ coef[2][k])
        # DeclaredCurvature block, emfit/c12_inversion.py:934-944, projected on v
        row["q_curv_module"] = float(
            2.0 * s_curv ** 4 * qb ** 2
            + 6.0 * s_curv ** 4 * qa * qc
            + 15.0 * s_curv ** 6 * qc ** 2
        )
        row["q_curv_fd"] = float(3.0 * s_curv ** 4 * qb ** 2)

    for row in rows:
        emp = row["emp"] if row["emp"] > 0.0 else float("nan")
        row["ratio_err"] = row["q_err"] / emp
        row["ratio_curv_module"] = row["q_curv_module"] / emp
        row["ratio_curv_fd"] = row["q_curv_fd"] / emp

    say("S6 RECONCILE  every number below is a quadratic form along C_emp's near-null vector v")
    say(f"   replication of cov_error from its parts: worst rel dev {worst_rebuild:.3e}")
    say(f"   declared scalar s (median over bins) {s_curv:.6e}, bin spread {spread:.2e} rel")
    hdr = (f"{'bin':>3} {'emp':>11} {'q_err':>11} {'lam_min_e':>11} {'ang_e':>7} "
           f"{'q_pred':>11} {'lam_min_p':>11} {'ang_p':>7} {'q_data':>9} "
           f"{'err/emp':>9} {'cuM/emp':>9} {'cuF/emp':>9}")
    say(hdr)
    say("-" * len(hdr))
    for row in rows:
        say(f"{row['bin']:>3} {row['emp']:>11.4e} {row['q_err']:>11.4e} "
            f"{row['lam_min_err']:>11.4e} {row['ang_err_deg']:>7.3f} "
            f"{row['q_pred']:>11.4e} {row['lam_min_pred']:>11.4e} "
            f"{row['ang_pred_deg']:>7.3f} {row['q_data_noise']:>9.2e} "
            f"{row['ratio_err']:>9.3e} {row['ratio_curv_module']:>9.3f} "
            f"{row['ratio_curv_fd']:>9.3f}")
    say("-" * len(hdr))

    def stats(key):
        arr = np.asarray([row[key] for row in rows], dtype=float)
        arr = arr[np.isfinite(arr)]
        return {"median": float(np.median(arr)), "min": float(arr.min()),
                "q25": float(np.percentile(arr, 25)), "q75": float(np.percentile(arr, 75)),
                "max": float(arr.max())}

    summary = {key: stats(key) for key in (
        "emp", "q_err", "lam_min_err", "ang_err_deg", "q_pred", "lam_min_pred",
        "ang_pred_deg", "q_data_noise", "ratio_err", "ratio_curv_module", "ratio_curv_fd",
        "proj_phase_term", "proj_amp_term", "proj_sum",
    )}
    say(f"{'MEDIAN':>3} {summary['emp']['median']:>11.4e} {summary['q_err']['median']:>11.4e} "
        f"{summary['lam_min_err']['median']:>11.4e} {summary['ang_err_deg']['median']:>7.3f} "
        f"{summary['q_pred']['median']:>11.4e} {summary['lam_min_pred']['median']:>11.4e} "
        f"{summary['ang_pred_deg']['median']:>7.3f} {summary['q_data_noise']['median']:>9.2e} "
        f"{summary['ratio_err']['median']:>9.3e} {summary['ratio_curv_module']['median']:>9.3f} "
        f"{summary['ratio_curv_fd']['median']:>9.3f}")
    say()
    say(f"Q2 IDENTITY  lam_min(cov_error) median {summary['lam_min_err']['median']:.4e} "
        f"vs q_err median {summary['q_err']['median']:.4e}")
    dev_err = [abs(row["q_err"] - row["lam_min_err"] - row["predict_err_from_angle"])
               / max(row["lam_max_err"], 1.0e-300) for row in rows]
    dev_pred = [abs(row["q_pred"] - row["lam_min_pred"] - row["predict_pred_from_angle"])
                / max(row["lam_max_pred"], 1.0e-300) for row in rows]
    say(f"   (q-lam_min) vs sin^2(ang)*lam_max: worst |residual|/lam_max "
        f"cov_error {max(dev_err):.3e}, cov_predicted {max(dev_pred):.3e}")
    say(f"Q3 DECOMPOSITION median over bins: v.j_beta (truth, phase) "
        f"{summary['proj_phase_term']['median']:.4e}, "
        f"v.(J_A S c) (estimate, amplitude) {summary['proj_amp_term']['median']:.4e}, "
        f"sum {summary['proj_sum']['median']:.4e}")
    say(f"   data-noise term along v, median {summary['q_data_noise']['median']:.4e} "
        f"(negligible against {summary['emp']['median']:.4e})")
    for tag, key in (("cov_error", "ratio_err"), ("curvature (module formula)",
                      "ratio_curv_module"), ("curvature (u^2 term only)", "ratio_curv_fd")):
        st = summary[key]
        say(f"Q4 {tag:<28} ratio/emp min {st['min']:.3f}  q25 {st['q25']:.3f}  "
            f"median {st['median']:.3f}  q75 {st['q75']:.3f}  max {st['max']:.3f}")
    say()

    CACHE.mkdir(parents=True, exist_ok=True)
    out = CACHE / "reconcile.json"
    payload = {
        "n_bins": int(len(rows)),
        "note": "quadratic forms along C_emp's near-null eigenvector; no verdict issued",
        "s_declared_median": s_curv,
        "cubic_fit_nodes_u": grid.tolist(),
        "cov_error_rebuild_worst_rel_dev": worst_rebuild,
        "summary": summary,
        "per_bin": rows,
    }
    out.write_text(json.dumps(payload, indent=2) + "\n")
    say(f"WROTE  {out.relative_to(ROOT)}")
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, default=4000,
                        help="draws to use (default 4000 = the pre-registered set from the state)")
    parser.add_argument("--restart", action="store_true", help="ignore the stage cache")
    parser.add_argument("--bins", type=int, default=6, help="bins to print in the table")
    args = parser.parse_args()

    rule("experiments/c12_phase_path_probe.py -- phase path vs the near-null direction")
    say(f"FIXTURE  {int(nl.N_FREQ)} bins, zeta {nl.ZETA_M:.6e} m, d_m {chain.SUPPLIER_D_M:.6e} m,"
        f" seed {nl.NL_SEED}")
    say(f"REPRODUCE  python3 experiments/c12_phase_path_probe.py --n {args.n}"
        f"{' --restart' if args.restart else ''}")
    say()

    errors, provenance, seed = stage_draws(int(args.n), args.restart)
    trials = int(errors.shape[0])
    empirical = np.einsum("tni,tnj->nij", errors, errors) / float(trials)
    reproduction = stage_verify(errors, empirical)
    say()

    freq = chain._freq_axis()
    supply = chain._supply()
    cov_v = chain._cov_v(int(nl.N_FREQ))
    beta = np.asarray(supply.beta, dtype=float)
    block = np.asarray(supply.cov_product_G, dtype=float)[1::2, 1::2]
    # Var(u_k) with beta_true = (beta d_m + eps)/d_m and eps ~ N(0, block):
    var_u = np.diag(block) / (beta * chain.SUPPLIER_D_M) ** 2

    cov_pred, cov_error, has_curv, channel = stage_declared(freq, supply, cov_v, beta)
    say(f"S3 DECLARED   cov_predicted/cov_error from predict_third_plane(split, carrier, zeta, "
        f"systematic=DeclaredSystematic.from_supply(supply, np.arange(int(nl.N_FREQ), dtype=int)))")
    say(f"S3 DECLARED   error_channel {channel}   cov_error_includes_declared_curvature "
        f"{has_curv}")
    say()

    # empirical near-null direction, and the two declared builds' own near-null directions
    emp_w, emp_v = np.linalg.eigh(empirical)
    u_null = emp_v[:, :, 0]
    var_emp = np.einsum("ni,nij,nj->n", u_null, empirical, u_null)
    var_pred = np.einsum("ni,nij,nj->n", u_null, cov_pred, u_null)
    var_error = np.einsum("ni,nij,nj->n", u_null, cov_error, u_null)

    # S4: the phase path by finite difference on the truth-side phasor
    plus = chain._phasor(freq, nl.ZETA_M, beta_scale=1.0 + H_PHASE)
    minus = chain._phasor(freq, nl.ZETA_M, beta_scale=1.0 - H_PHASE)
    dv_du = np.stack([((plus - minus) / (2.0 * H_PHASE)).real,
                      ((plus - minus) / (2.0 * H_PHASE)).imag], axis=1)
    s_phase = np.einsum("ni,ni->n", u_null, dv_du)                        # ds/du, truth side
    var_phase = s_phase ** 2 * var_u

    e_plus = err_at(freq, supply, cov_v, beta, +H_CURV)
    e_zero = err_at(freq, supply, cov_v, beta, 0.0)
    e_minus = err_at(freq, supply, cov_v, beta, -H_CURV)
    s_tot = np.einsum("ni,ni->n", u_null, (e_plus - e_minus) / (2.0 * H_CURV))
    d2 = np.einsum("ni,ni->n", u_null, (e_plus - 2.0 * e_zero + e_minus) / H_CURV ** 2)
    var_lin_tot = s_tot ** 2 * var_u
    # E[(1/2 d2 u^2)^2] = (1/4) d2^2 * 3 sigma^4 for u ~ N(0, sigma^2)
    var_curv = 0.25 * d2 ** 2 * 3.0 * var_u ** 2
    # the estimate/amplitude channel, as the SIGNED remainder of the linear part: a value at or
    # below zero means the linear part is the two channels cancelling, not a residual channel
    var_amp = var_lin_tot - var_phase

    say("S4 PHASE PATH by central difference of the truth phasor v3(beta(1+u)) and of the FULL "
        "trial error e(u)")
    say(f"   steps: linear dv3/du h={H_PHASE:g}, curvature d2e/du2 h={H_CURV:g}, "
        f"median sqrt(Var u) {math.sqrt(float(np.median(var_u))):.6e}")
    say()

    order = np.argsort(var_emp)[::-1]
    show = sorted(set(list(order[:args.bins]) + [int(np.argmin(var_emp)), 0, 15]))
    hdr = (f"{'bin':>3} {'Emp var':>12} {'cov_pred':>12} {'cov_err':>12} "
           f"{'phase var':>12} {'curv var':>12} {'(ph+cu)/emp':>12}")
    say(hdr)
    say("-" * len(hdr))
    ratios = []
    for k in show:
        denom = var_emp[k] if var_emp[k] > 0.0 else float("nan")
        ratio = (var_phase[k] + var_curv[k]) / denom
        ratios.append(ratio)
        say(f"{k:>3} {var_emp[k]:>12.4e} {var_pred[k]:>12.4e} {var_error[k]:>12.4e} "
            f"{var_phase[k]:>12.4e} {var_curv[k]:>12.4e} {ratio:>12.4e}")
    say("-" * len(hdr))

    with np.errstate(divide="ignore", invalid="ignore"):
        allratio = (var_phase + var_curv) / var_emp
    finite = allratio[np.isfinite(allratio)]
    summary = {
        "n_trials": trials,
        "draw_provenance": provenance,
        "seed": int(seed),
        "reproduction": reproduction,
        "error_channel": channel,
        "cov_error_includes_declared_curvature": has_curv,
        "median_var_empirical_near_null": float(np.median(var_emp)),
        "median_var_cov_predicted": float(np.median(var_pred)),
        "median_var_cov_error": float(np.median(var_error)),
        "median_var_phase_path": float(np.median(var_phase)),
        "median_var_curvature": float(np.median(var_curv)),
        "median_var_amplitude_channel": float(np.median(var_amp)),
        "ratio_phase_plus_curvature_over_empirical_median": float(np.median(finite)),
        "ratio_min": float(np.min(finite)), "ratio_max": float(np.max(finite)),
        "ratio_phase_alone_median": float(np.median(var_phase / var_emp)),
        "ratio_cov_error_over_empirical_median": float(np.median(var_error / var_emp)),
        "ratio_curvature_over_empirical_median": float(np.median(var_curv / var_emp)),
        "ratio_amplitude_channel_over_cov_predicted_median": float(
            np.median(var_amp / np.maximum(var_pred, 1.0e-300))),
        "ratio_cov_error_over_phase_alone_median": float(np.median(var_error / var_phase)),
    }
    say("S5 SUMMARY (median over bins, near-null direction of C_emp)")
    say(f"   empirical            {summary['median_var_empirical_near_null']:.6e}")
    say(f"   cov_predicted        {summary['median_var_cov_predicted']:.6e}  "
        f"ratio/emp {np.median(var_pred / var_emp):.3e}")
    say(f"   cov_error            {summary['median_var_cov_error']:.6e}  "
        f"ratio/emp {summary['ratio_cov_error_over_empirical_median']:.3e}")
    say(f"   phase path (linear)  {summary['median_var_phase_path']:.6e}  "
        f"ratio/emp {summary['ratio_phase_alone_median']:.3e}")
    say(f"   curvature (2nd order){summary['median_var_curvature']:.6e}  "
        f"ratio/emp {summary['ratio_curvature_over_empirical_median']:.3e}")
    say(f"   amplitude channel    {summary['median_var_amplitude_channel']:.6e}  "
        f"ratio/cov_predicted "
        f"{summary['ratio_amplitude_channel_over_cov_predicted_median']:.3e}")
    say(f"   CANCELLATION  phase alone / cov_error median "
        f"{1.0 / summary['ratio_cov_error_over_phase_alone_median']:.3e}")
    say(f"   (phase+curvature)/emp  median {summary['ratio_phase_plus_curvature_over_empirical_median']:.3e}"
        f"   range [{summary['ratio_min']:.3e}, {summary['ratio_max']:.3e}]"
        "   [a SUM, not the declared statistic: only valid if the two channels add]" )
    say()
    if trials < 2000:
        say("READ THE SMALL-N CAVEAT: at N < PER_BIN_MIN_TRIALS a per-bin empirical covariance "
            "cannot resolve its own small eigenvalue; the empirical side here is a floor set by "
            "the sample size, not a measurement.  The DECLARED side (cov_predicted, cov_error, "
            "phase path, curvature) is N-independent and IS resolved.")
        say()

    stage_reconcile(freq, supply, cov_v, beta, u_null, var_emp, cov_pred, cov_error)

    CACHE.mkdir(parents=True, exist_ok=True)
    out = CACHE / f"summary_n{trials}.json"
    payload = dict(summary)
    payload["per_bin"] = {
        "var_empirical": var_emp.tolist(),
        "var_cov_predicted": var_pred.tolist(),
        "var_cov_error": var_error.tolist(),
        "var_phase_path": var_phase.tolist(),
        "var_curvature": var_curv.tolist(),
        "var_amplitude_channel": var_amp.tolist(),
    }
    out.write_text(json.dumps(payload, indent=2) + "\n")
    say(f"WROTE  {out.relative_to(ROOT)}")
    say("NOT A VERDICT: this file issues none and passes no validation gate.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
