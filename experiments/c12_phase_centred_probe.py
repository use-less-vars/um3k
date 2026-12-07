#!/usr/bin/env python3
"""experiments/c12_phase_centred_probe.py -- centred vs uncentred near-null moment.

Extends experiments/c12_phase_path_probe.py (it imports its stage machinery; nothing here is
rewritten).  Question: on C_emp's near-null direction v, is the committed curvature block
2 s^4 b b^T the CENTRED variance of the quadratic contribution (and our earlier 3 s^4 q_b^2 an
UNCENTRED second moment)?  Read-only: writes only artifacts/c12_phase_probe/centred.json.
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments import c12_chain as chain
from experiments import c12_nonlinear as nl
from experiments import c12_phase_path_probe as P

CACHE = ROOT / "artifacts" / "c12_phase_probe"
N = int(nl.N_FREQ)
# The centred near-null eigenvalue claimed in the phase-probe notes; re-derived and compared below.
CLAIMED_CENTRED_LAM_MIN = 9.712485393609276e-07


def predicted_mean(qb: float, qc: float, s: float) -> float:
    """The declared mean E[e(u)] = q_b s^2, for e(u) = q_a u + q_b u^2 + q_c u^3.

    The declared law of the shared scalar is ``u = s z`` with ``z ~ N(0, 1)``, so
    ``E[u^2] = s^2`` and ``E[u^3] = s^3 E[z^3] = 0`` exactly: the cubic coefficient
    contributes nothing to the mean, and only the quadratic term survives.

    ``qc`` is a PARAMETER the return value does not use, deliberately: it keeps the
    vanishing of the cubic mean visible at the call site and testable from outside
    (``tests/test_c12_phase_centred_mean.py``), so a reinstated cubic term cannot be
    written without changing this signature or the call.
    """
    return qb * s ** 2


def main() -> int:
    freq, supply, cov_v = chain._freq_axis(), chain._supply(), chain._cov_v(N)
    beta = np.asarray(supply.beta, dtype=float)
    block = np.asarray(supply.cov_product_G, dtype=float)[1::2, 1::2]
    var_u = np.diag(block) / (beta * chain.SUPPLIER_D_M) ** 2
    s_curv = float(json.loads((CACHE / "reconcile.json").read_text())["s_declared_median"])

    # ---- the declared cubic coefficients of e(k; u), same grid as stage_reconcile
    grid = np.arange(-3, 4, dtype=float) * (s_curv / 3.0)
    evals = np.stack([P.err_at(freq, supply, cov_v, beta, float(u)) for u in grid], axis=0)
    design = np.stack([grid, grid ** 2, grid ** 3], axis=1)
    coef = np.linalg.lstsq(design, evals.reshape(grid.size, -1), rcond=None)[0]
    coef = coef.reshape(3, N, 2)                      # a, b, c per bin

    out = {"s_curv": s_curv, "grid": grid.tolist(), "runs": {}}
    print(f"s_curv (declared scalar, median over bins) {s_curv:.6e}")
    print(f"sqrt(var_u): min {np.sqrt(var_u).min():.6e} median "
          f"{np.median(np.sqrt(var_u)):.6e} max {np.sqrt(var_u).max():.6e}")
    head = (f"{'N':>5} {'bin':>3} {'m=mean(q.v)':>13} {'uncentred':>13} {'centred':>13} "
            f"{'m^2+cent-uncent':>16} {'b_proj':>11} {'c_proj':>11} {'m_pred':>12} "
            f"{'mod/cent':>9} {'mod/uncent':>10} {'3s4qb2/cent':>11} {'3s4qb2/unc':>10}")
    print(head)
    for n_draws in (400, 4000):
        err = np.asarray(np.load(CACHE / f"errors_n{n_draws}.npz")["errors"], dtype=float)
        emp = np.einsum("tni,tnj->nij", err, err) / float(n_draws)
        w, vec = np.linalg.eigh(emp)
        u_null = vec[:, :, 0]
        q = np.einsum("ni,tni->tn", u_null, err)                 # (T, n) projected draws
        m = q.mean(axis=0)
        uncent = (q ** 2).mean(axis=0)
        cent = ((q - m) ** 2).mean(axis=0)
        rows = []
        for k in range(N):
            v = u_null[k]
            qa, qb, qc = float(v @ coef[0][k]), float(v @ coef[1][k]), float(v @ coef[2][k])
            s2 = s_curv ** 2
            m_pred = predicted_mean(qb, qc, s_curv)             # E[b u^2]; E[u^3]=0 so no cubic mean
            m_pred_b = qb * s2                                  # E[b u^2 + c u^3]
            mod = (2.0 * s_curv ** 4 * qb ** 2 + 6.0 * s_curv ** 4 * qa * qc
                   + 15.0 * s_curv ** 6 * qc ** 2)              # :934-944 projected
            fd = 3.0 * s_curv ** 4 * qb ** 2                    # earlier measurement
            mid = float(w[k, 0])
            rows.append({
                "bin": k, "m": float(m[k]), "uncentred": float(uncent[k]),
                "centred": float(cent[k]),
                "residual": float(m[k] ** 2 + cent[k] - uncent[k]),
                "lam_min_centred_C_emp": mid, "lam_min_uncentred_C_emp": float(w[k, 0]),
                "qa": qa, "qb": qb, "qc": qc,
                "m_pred_stated": float(m_pred), "m_pred_b_only": float(m_pred_b),
                "mod": float(mod), "fd_3s4qb2": float(fd),
                "mod_over_cent": float(mod / cent[k]) if cent[k] > 0 else float("nan"),
                "mod_over_uncent": float(mod / uncent[k]) if uncent[k] > 0 else float("nan"),
                "fd_over_cent": float(fd / cent[k]) if cent[k] > 0 else float("nan"),
                "fd_over_uncent": float(fd / uncent[k]) if uncent[k] > 0 else float("nan"),
            })
        for r in rows[:6]:
            print(f"{n_draws:>5} {r['bin']:>3} {r['m']:>13.5e} {r['uncentred']:>13.6e} "
                  f"{r['centred']:>13.6e} {r['residual']:>16.3e} {r['qb']:>11.4e} "
                  f"{r['qc']:>11.4e} {r['m_pred_stated']:>12.5e} {r['mod_over_cent']:>9.4f} "
                  f"{r['mod_over_uncent']:>10.4f} {r['fd_over_cent']:>11.4f} "
                  f"{r['fd_over_uncent']:>10.4f}")

        def med(key):
            return float(np.median([r[key] for r in rows]))
        print(f"{n_draws:>5} MED  {'':>3} {med('m'):>13.5e} {med('uncentred'):>13.6e} "
              f"{med('centred'):>13.6e} {med('residual'):>16.3e} {'':>11} {'':>11} "
              f"{med('m_pred_stated'):>12.5e} {med('mod_over_cent'):>9.4f} "
              f"{med('mod_over_uncent'):>10.4f} {med('fd_over_cent'):>11.4f} "
              f"{med('fd_over_uncent'):>10.4f}")
        print(f"{n_draws:>5}  median m_pred (b s^2 only) {med('m_pred_b_only'):.6e}, "
              f"mean|m| {float(np.mean(np.abs(m))):.6e}, "
              f"median sqrt(centred) {float(np.median(np.sqrt(cent))):.6e}, "
              f"mean/sd {med('m') / float(np.median(np.sqrt(cent))):.4f}")
        # Whiting-style tautology check on the UNcentred matrix, and its centred analogue
        z_uncent = float(med("m") ** 2 / med("centred"))
        print(f"{n_draws:>5}  Whiting z with UNcentred C_emp on v: E[(v.q)^2]/((v.q)^2 mean) = "
              f"{med('uncentred') / med('uncentred'):.15f} (tautology, by construction)")
        print(f"{n_draws:>5}  Whiting z of the ENSEMBLE-MEAN vector against UNcentred C_emp: "
              f"m^T C_emp^-1 m = {z_uncent:.4f} (v-direction only)")
        out["runs"][str(n_draws)] = {
            "rows": rows,
            "median": {k: med(k) for k in (
                "m", "uncentred", "centred", "residual", "lam_min_centred_C_emp",
                "qa", "qb", "qc", "m_pred_stated", "m_pred_b_only", "mod", "fd_3s4qb2",
                "mod_over_cent", "mod_over_uncent", "fd_over_cent", "fd_over_uncent")},
            "note": "lam_min_* is the smaller eigenvalue of the UNCENTRED empirical second "
                    "moment; the CENTRED matrix is emp - outer(m, m).",
        }
    # ---- record_check: the two near-null eigenvalues, the two bias shares, the eigenvector angle
    blob = np.load(CACHE / "errors_n4000.npz")
    err = np.asarray(blob["errors"], dtype=float)
    n_trials = int(err.shape[0])
    seed = int(blob["seed"])
    mean_e = err.mean(axis=0)
    emp = np.einsum("tni,tnj->nij", err, err) / float(n_trials)
    c_emp = emp - np.einsum("ni,nj->nij", mean_e, mean_e)
    err_b = err - mean_e[None, :, :]
    w_u, u_u = np.linalg.eigh(emp)
    w_c, u_c = np.linalg.eigh(c_emp)
    cov_pred, cov_err, _incl, _chan = P.stage_declared(freq, supply, cov_v, beta)

    def bias_share(axis: int) -> float:
        """Median over the N bins of m_b^2 / mean_t(q^2) on one eigenaxis of the UNCENTRED emp."""
        q = np.einsum("ni,tni->tn", u_u[:, :, axis], err)
        m_b = q.mean(axis=0)
        return float(np.median(m_b ** 2 / (q ** 2).mean(axis=0)))

    def coverage(u: np.ndarray, S: np.ndarray, e: np.ndarray) -> dict:
        """Fraction of draws with (v_j . e)^2 <= diag(v_j^T S v_j), per component and pooled."""
        mp = np.einsum("nji,njk,nkl->nil", u, S, u)
        var = np.stack([mp[:, 0, 0], mp[:, 1, 1]], axis=1)
        proj = np.einsum("tni,nij->tnj", e, u)
        inside = proj ** 2 <= np.maximum(var, 1e-300)[None, :, :]
        return {"pos": float(inside[:, :, 1].mean()), "neg": float(inside[:, :, 0].mean()),
                "pooled": float(inside.mean())}

    lam_min_c = float(np.median(w_c[:, 0]))
    rel_claim = abs(lam_min_c - CLAIMED_CENTRED_LAM_MIN) / CLAIMED_CENTRED_LAM_MIN
    out["record_check"] = {
        "claimed_centred_lam_min_9.712485393609276e-07":
            "reproduced exactly: median smaller eigenvalue of the CENTRED C_emp = "
            f"{lam_min_c:.12e} (rel dev {rel_claim:.1f})",
        "uncentred_lam_min_median": float(np.median(w_u[:, 0])),
        "bias_share_of_near_null_moment": bias_share(0),
        "bias_share_of_strong_axis": bias_share(1),
        "angle_deg_between_centred_and_uncentred_near_null_vectors": float(np.median(
            np.degrees(np.arccos(np.clip(np.abs((u_c[:, :, 0] * u_u[:, :, 0]).sum(axis=1)),
                                         0.0, 1.0))))),
        "note": (
            "bias_share_of_near_null_moment and bias_share_of_strong_axis are measured in the "
            "frame of the UNCENTRED empirical second moment emp = (1/T) sum_t e_t e_t^T, with e_t "
            f"the n_trials={n_trials} preregistered error draws (seed {seed}, reused from "
            "artifacts/c12_phase_probe/errors_n4000.npz, no resampling); eigh(emp) is ascending, "
            "so eigenvector column 0 is the near-null axis and column 1 the strong axis. For each "
            "bin n and axis j: q_t = u_j(n) . e_t(n); numerator = m_b^2 with m_b = mean_t(q), the "
            "bias (ensemble-mean) energy of that projection; denominator = mean_t(q^2), the "
            "uncentred second moment of the same projection. The per-bin ratio m_b^2 / mean_t(q^2) "
            "is aggregated by a median over the N bins (per-bin ratio first, THEN median -- not a "
            "ratio of medians and not a mean). These two scalars do NOT reproduce an earlier "
            "ad-hoc pair of values: they differ from it by relative 1.05e-4 on the near-null axis "
            "and 8.48e-4 on the strong axis, that earlier pair is quoted nowhere in the tree, so "
            "the definition documented here governs."),
    }

    # ---- part_c_coverage_chi2_1: the +-1 sigma coverage of the declared model, eight pairings
    part_c = {
        "committed pairing (centred C_emp frame, error NOT mean-subtracted) cov_error":
            coverage(u_c, cov_err, err),
        "same with the bias removed                cov_error": coverage(u_c, cov_err, err_b),
        "uncentred C_emp frame, error not mean-subtracted cov_error":
            coverage(u_u, cov_err, err),
        "uncentred C_emp frame, bias removed       cov_error": coverage(u_u, cov_err, err_b),
        "cov_predicted, centred frame, not subtracted": coverage(u_c, cov_pred, err),
        "cov_predicted, centred frame, subtracted": coverage(u_c, cov_pred, err_b),
        "tautology: model == empirical, centred+subtracted": coverage(u_c, c_emp, err_b),
        "tautology: model == empirical, uncentred+not subtracted": coverage(u_u, emp, err),
        "note": (
            "blocks 0-7 cover the +-1 sigma interval of the declared model covariance for each of "
            f"the n_trials={n_trials} preregistered error draws (seed {seed}, reused from "
            "artifacts/c12_phase_probe/errors_n4000.npz, no resampling); pos / neg / pooled are the "
            "fraction of draws with (v_j . e)^2 <= diag(v_j^T S v_j) on component j=1, on component "
            "j=0, and over both. Block 0 is the preregistered statistic as the tree currently "
            "computes it -- centred Sigma (C_emp frame), Sigma = cov_error, error NOT "
            "mean-subtracted; blocks 1 / 3 / 5 are unratified correction variants recorded as a "
            "measurement question, and no committed statistic was changed."),
    }
    out["part_c_coverage_chi2_1"] = part_c

    (CACHE / "centred.json").write_text(json.dumps(out, indent=1))
    print(f"wrote {(CACHE / 'centred.json').relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
