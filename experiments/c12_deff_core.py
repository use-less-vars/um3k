#!/usr/bin/env python3
"""experiments/c12_deff_core.py -- ONE shared code path for C12 coverage and design effect.

WHO USES THIS.  experiments/c12_deff_pilot.py only.  The governed driver
``experiments/c12_governed_coverage.py`` is NOT modified and is NOT re-run: it is imported, and
everything it exposes as a function is CALLED, not re-typed.

WHAT IS REUSED, AND FROM WHERE (all imported and called)
-------------------------------------------------------
  indicator arithmetic      c12_governed_coverage.components                      (:115-143)
  A-SENS covariance build   c12_governed_coverage.stage_declared_with_curvature   (:184-207)
  chi2_1 reference mass     c12_governed_coverage.scaled_chi2_one_dof             (:241-255)
  Gaussian reference        c12_governed_coverage.CHI2_1_COVERAGE                 (:80)
  declared axis A (Sigma)   c12_phase_path_probe.stage_declared                   (:189-201)
  cubic error map e(u)      c12_phase_path_probe.err_at                           (:203-219)
  declared fixtures         c12_chain._freq_axis / _supply / _cov_v

WHAT COULD NOT BE CALLED, AND WHAT WAS DONE INSTEAD (stated plainly)
-------------------------------------------------------------------
(1) THE ESTIMATOR.  ``Y_t``, ``sd(Y)``, ``sd(coverage)``, ``naive_binomial``, ``design_effect``,
    ``z`` and the 2 sd band exist ONLY INLINE inside ``c12_governed_coverage.main`` at
    :867-900.  There is no function to import, and calling ``main`` would rewrite
    ``artifacts/c12_governed/coverage.json``.  It is therefore EXTRACTED into
    ``tolerance_records`` below, arithmetic copied line for line from :869-900 (the source of
    every line is named in the function body).  Equivalence is not asserted, it is MEASURED:
    ``python3 experiments/c12_deff_pilot.py --verify-frozen`` reproduces every number of
    ``artifacts/c12_governed/coverage.json["S7_independence_and_tolerance"]["tolerance"]``
    -- all 3 axes x 3 components x 8 fields -- EXACTLY, from
    ``artifacts/c12_phase_probe/errors_n4000.npz``, through this module.

(2) THE DECLARED-AXIS ASSEMBLY.  freq/supply/cov_v/beta, ``s_declared_median``, the 7-node cubic
    fit, ``cov_err``, ``cov_err_c``, ``mu_bonly`` and the ``eigh`` directions are likewise inline
    at ``main`` :335-348, :374, :412-418, :475, :498.  ``declared_axes`` below performs the same
    calls in the same order (no draw enters it); its output is checked bit-for-bit against the
    committed artefact by the same ``--verify-frozen`` run.

DRAW-FREE DENOMINATORS.  Nothing here ever uses a per-trial ``cov_predicted`` (that object is
draw-dependent: the record is built at the drawn ``beta_true``).  The half-widths come from the
declared covariance handed in as ``S``; for AXIS-A / AXIS-A-SENS that matrix is built from the
committed declared fixtures alone.

    python3 experiments/c12_deff_pilot.py --verify-frozen        # this module's proof
"""

from __future__ import annotations

import hashlib
import json
import math
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments import c12_chain as chain                       # noqa: E402
from experiments import c12_governed_coverage as GOV             # noqa: E402
from experiments import c12_phase_path_probe as P                # noqa: E402

TAG_A = "AXIS-A / Sigma=cov_err (first-order, no curvature block)"
TAG_A_SENS = "AXIS-A-SENS / Sigma=cov_err+curvature"
TAG_B = "AXIS-B (EXPLORATORY) / Sigma=c_emp"

COMPONENTS = ((0, "near-null(j=0)"), (1, "strong(j=1)"), (None, "pooled"))

#: the driver file whose inline estimator was extracted; hashed so drift is detectable
DRIVER_SOURCE = ROOT / "experiments" / "c12_governed_coverage.py"


def file_sha256(path) -> str:
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def driver_sha256() -> str:
    return file_sha256(DRIVER_SOURCE)


def s_declared_median() -> float:
    """``s = s_declared_median`` exactly as the driver binds it at :335."""
    path = GOV.CACHE / "reconcile.json"
    return float(json.loads(path.read_text())["s_declared_median"])


def declared_axes():
    """The two DRAW-FREE axes, assembled exactly as c12_governed_coverage.main does.

    Mirrors main :335-348 (cubic map), :374 (declared covariance), :412-418 (predicted mean),
    :475 / :498 (eigen-decompositions), :497 (curvature-included covariance).  No draw is read.

    Returns ``(axes, meta)``; ``axes`` is a tuple of dicts in the driver's own order (A, A-SENS),
    each with ``u`` (n, 2, 2) columns = (near-null, strong), ``S`` (n, 2, 2) the DECLARED
    covariance, ``eigenvalues``, ``tag``, ``prospective``.
    """
    freq = chain._freq_axis()
    supply = chain._supply()
    cov_v = chain._cov_v(GOV.N)
    beta = np.asarray(supply.beta, dtype=float)

    s_curv = s_declared_median()
    grid = np.arange(-3, 4, dtype=float) * (s_curv / 3.0)
    evals = np.stack([P.err_at(freq, supply, cov_v, beta, float(u)) for u in grid], axis=0)
    design = np.stack([grid, grid ** 2, grid ** 3], axis=1)
    coef = np.linalg.lstsq(design, evals.reshape(grid.size, -1), rcond=None)[0].reshape(
        3, GOV.N, 2
    )

    _cov_pred, cov_err, incl, chan = P.stage_declared(freq, supply, cov_v, beta)
    cov_err_c, incl_c, chan_c = GOV.stage_declared_with_curvature(freq, supply, cov_v, coef,
                                                                  s_curv)
    w_m, u_m = np.linalg.eigh(cov_err)
    w_mc, u_mc = np.linalg.eigh(cov_err_c)
    mu_bonly = np.asarray(coef[1], dtype=float) * s_curv ** 2          # c12_nonlinear.py:777

    axes = (
        {
            "key": "A",
            "tag": TAG_A,
            "u": u_m,
            "S": cov_err,
            "eigenvalues": w_m,
            "prospective": True,
            "sigma_source": "cov_error from P.stage_declared (first-order declared covariance, "
                            "no curvature block) -- DRAW-FREE",
            "note": "governed axis: the published zero-centred numbers use this covariance",
        },
        {
            "key": "A-SENS",
            "tag": TAG_A_SENS,
            "u": u_mc,
            "S": cov_err_c,
            "eigenvalues": w_mc,
            "prospective": True,
            "sigma_source": "cov_error WITH the declared s^4 curvature block "
                            "(DeclaredCurvature, emfit/c12_inversion.py:943-951) -- DRAW-FREE",
            "note": "sensitivity, not the primary governed number",
        },
    )
    meta = {
        "freq": freq,
        "supply": supply,
        "cov_v": cov_v,
        "beta": beta,
        "s_curv": s_curv,
        "grid": grid,
        "coef": coef,
        "mu_bonly": mu_bonly,
        "cov_err": cov_err,
        "cov_err_c": cov_err_c,
        "cov_error_includes_declared_curvature": incl,
        "error_channel": chan,
        "cov_error_c_includes_declared_curvature": incl_c,
        "error_channel_c": chan_c,
    }
    return axes, meta


def empirical_axis(err):
    """AXIS-B: eigenbasis of c_emp, from the draws handed in.

    c_emp = mean_t(e e^T) - mean_t(e) mean_t(e)^T, exactly as c12_governed_coverage.py:367-370.
    DRAW-DERIVED on both counts (direction AND covariance), hence NOT a predeclared input.
    """
    n_trials = float(err.shape[0])
    mean_e = err.mean(axis=0)
    emp = np.einsum("tni,tnj->nij", err, err) / n_trials
    c_emp = emp - np.einsum("ni,nj->nij", mean_e, mean_e)
    w_c, u_c = np.linalg.eigh(c_emp)
    return {
        "key": "B",
        "tag": TAG_B,
        "u": u_c,
        "S": c_emp,
        "eigenvalues": w_c,
        "prospective": False,
        "sigma_source": "c_emp = empirical residual covariance of the draws handed in, and the "
                        "direction is its near-null eigenvector -- BOTH DRAW-DERIVED",
        "note": "EXPLORATORY: this axis can never be a predeclared input, its deff is "
                "DESCRIPTIVE-ONLY",
    }


def model_centred_inside(u, S, err, mu_bonly):
    """``Z_tkj = 1[(proj_tkj - m_kj)^2 <= sigma_kj^2]`` -- the driver's own arithmetic.

    ``proj`` and ``sigma`` are returned by ``GOV.components`` (:115-143) called with the model
    centre ``m = u . mu_bonly``; the indicator comparison is the one the driver writes at :874.
    ``stats`` is the driver's coverage triple for the very same centre, so the caller can show
    that the two agree.
    """
    m = np.einsum("nij,ni->nj", u, mu_bonly)
    stats, proj, sigma = GOV.components(u, S, err, centre=m)
    inside = (proj - m[None, :, :]) ** 2 <= sigma[None, :, :] ** 2
    return {"inside": inside, "stats": stats, "proj": proj, "sigma": sigma, "m": m}


def tolerance_records(inside, n_trials, chi1_value=None):
    """EXTRACTED VERBATIM from c12_governed_coverage.py:869-900 (the S7-TOLERANCE loop).

    Line-by-line provenance of the extraction:
      :870-873   var = einsum("nji,njk,nkl->nil", u, S, u); sigma = sqrt(stack(var)); proj; m
                 -- these three are produced OUTSIDE, by ``model_centred_inside`` above, which
                 obtains proj/sigma from ``GOV.components`` and sigma from the same einsum; the
                 caller passes the resulting ``inside``.
      :874       inside = (proj - m)^2 <= sigma^2
      :877-884   Z, Y = Z.mean(axis=1), cov = Y.mean(), sd_y = Y.std(ddof=1),
                 sd_cov = sd_y/sqrt(n_trials), naive = sqrt(cov(1-cov)/(n_trials*n_indicators)),
                 deff = sd_cov/naive (None when naive == 0)
      :885       z = (cov - reference)/sd_cov
      :886-896   the per-component loop over (near-null, strong, pooled) and the 2 sd band
      :897-906   the stored record: coverage, sd_Y, sd_coverage, naive_binomial, design_effect,
                 reference, z, band_2sd_proposal_only

    Returns ``{component_name: record}``; identical in keys and values to the driver's
    ``s7_json["tolerance"][tag]``.
    """
    if chi1_value is None:
        chi1_value = float(GOV.scaled_chi2_one_dof()["value"])
    n_trials = int(n_trials)
    tol = {}
    for j, cname, ref in ((0, "near-null(j=0)", chi1_value),
                          (1, "strong(j=1)", float(GOV.CHI2_1_COVERAGE)),
                          (None, "pooled", None)):
        Z = (inside[:, :, j] if j is not None else inside.reshape(n_trials, -1))
        Y = Z.mean(axis=1)
        cov = float(Y.mean())
        sd_y = float(Y.std(ddof=1))
        sd_cov = sd_y / math.sqrt(float(n_trials))
        naive = (math.sqrt(cov * (1.0 - cov) / (n_trials * Z.shape[1]))
                 if 0.0 < cov < 1.0 else 0.0)
        deff = (sd_cov / naive) if naive > 0.0 else None
        z = ((cov - ref) / sd_cov) if (ref is not None and sd_cov > 0.0) else None
        tol[cname] = {
            "coverage": cov,
            "sd_Y": sd_y,
            "sd_coverage": sd_cov,
            "naive_binomial": naive,
            "design_effect": deff,
            "reference": ref,
            "z": z,
            "band_2sd_proposal_only": ([ref - 2.0 * sd_cov, ref + 2.0 * sd_cov]
                                       if ref is not None else None),
        }
    return tol


def mc_uncertainty(inside, n_trials):
    """Monte-Carlo uncertainty of the ESTIMATED variance and of the design effect.

    METHOD: DELTA METHOD (no bootstrap is run).  With the per-draw statistic ``Y_t``
    (t = 1..n), ``p = mean(Y)``, ``s2 = var(Y, ddof=1)``, ``d_t = Y_t - p``,
    ``mu3 = mean(d^3)``, ``mu4 = mean(d^4)``, and ``K`` = indicators per draw (32 for one
    component, 64 pooled):

      Var(Y_t) estimate s2:   Var(s2) ~= (mu4 - s2^2) / n
                              relsd(Var(Y_t)) = sqrt(mu4 - s2^2) / (s2 sqrt(n))
                              = sqrt((kappa + 2)/n) with kappa the excess kurtosis of Y_t
      design effect deff = sqrt(f), f = s2 K / (p (1-p))     [deff = sd(coverage)/naive]
                              log f = log s2 + log K - log(p(1-p))
                              Var(log f) = Var(s2)/s2^2
                                         + ((1-2p)/(p(1-p)))^2 Var(p)
                                         - 2 (1/s2) ((1-2p)/(p(1-p))) Cov(s2, p)
                              Var(p) = s2/n,   Cov(s2, p) = mu3/n
                              relsd(deff) = 0.5 sqrt(Var(log f))

    Both are plug-in (sample moments replace population moments) and first order; they say how
    much this pilot's OWN n moves Var(Y_t) and deff, which is what decides whether a later
    predeclared tolerance may quote a deff taken from this many draws.
    """
    n_trials = int(n_trials)
    n = float(n_trials)
    out = {}
    for j, cname in COMPONENTS:
        Z = (inside[:, :, j] if j is not None else inside.reshape(n_trials, -1))
        K = int(Z.shape[1])
        Y = Z.mean(axis=1)
        p = float(Y.mean())
        d = Y - p
        s2 = float(np.var(Y, ddof=1))
        mu3 = float(np.mean(d ** 3))
        mu4 = float(np.mean(d ** 4))
        h = p * (1.0 - p)
        if s2 > 0.0:
            var_s2 = (mu4 - s2 * s2) / n
            rel_sd_var = math.sqrt(max(var_s2, 0.0)) / s2
        else:
            var_s2 = 0.0
            rel_sd_var = 0.0
        if s2 > 0.0 and h > 0.0:
            g = (1.0 - 2.0 * p) / h
            var_log_f = (var_s2 / s2 ** 2) + (g ** 2) * (s2 / n) - 2.0 * (1.0 / s2) * g * (mu3 / n)
            rel_sd_deff = 0.5 * math.sqrt(max(var_log_f, 0.0))
            deff = math.sqrt(s2 * K / h)
        else:
            var_log_f = None
            rel_sd_deff = None
            deff = None
        out[cname] = {
            "p_coverage": p,
            "var_Y": s2,
            "sd_Y": math.sqrt(s2),
            "indicators_per_draw": K,
            "mu3": mu3,
            "mu4": mu4,
            "excess_kurtosis": (mu4 / (s2 * s2) - 3.0) if s2 > 0.0 else None,
            "var_of_var_Y": var_s2,
            "rel_mc_uncertainty_of_Var_Y": rel_sd_var,
            "var_of_log_f": var_log_f,
            "rel_mc_uncertainty_of_deff": rel_sd_deff,
            "deff_from_delta_method": deff,
            "method": "delta method, plug-in moments, first order "
                      "(formula in c12_deff_core.mc_uncertainty docstring)",
        }
    return out
