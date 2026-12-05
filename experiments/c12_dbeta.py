"""experiments/c12_dbeta.py -- where the beta systematic of ``cov_a_beta`` actually lives.

WHAT THIS FILE IS
-----------------
``experiments/c12_jacobian.py`` measured, analytically, that the truth-side derivative of
the THIRD-plane prediction error with respect to the supplier's beta error sits
``68.013910`` degrees away from ``cov_a_beta``'s principal direction and is ``1.879`` times
larger in sigma.  That number localises nothing: it is a statement about the prediction
error, and the prediction error is the product of two separable claims --

    (i)  ``cov_a_beta`` correctly describes the error the beta uncertainty puts into the
         SPLIT's amplitudes ``(A+, A-)``, and
    (ii) ``predict_third_plane`` correctly carries that amplitude covariance forward.

This file measures (i) on its own, by finite differences, and compares it with the closed
form ``cov_a_beta = S cov_G S^T`` that ``emfit/c12_inversion.py`` builds.  If (i) holds,
the 68 degrees must come from (ii), and the file names the locus in (ii).

ANALYTIC, NOT A VERDICT.  No call below passes ``request_validation_verdict``; nothing here
is or may be read as a validation verdict, and nothing in ``emfit/`` is imported besides the
real public API.  ``emfit/`` is READ-ONLY for this file: nothing under it is modified, and
no number produced here flows back into it.

Run: ``cd experiments && python3 c12_dbeta.py``
"""

from __future__ import annotations

import json
import math
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import c12_chain as chain
import c12_nonlinear as nl
from emfit.c12_inversion import (
    amplitude_sensitivity,
    real_layout_matrix,
    split_record,
)

# ---------------------------------------------------------------------------
# Constants, all taken from the already-green fixtures rather than restated.
# ---------------------------------------------------------------------------

FREQ = chain._freq_axis()                       # (32,) the supplied bins
BETA_DECLARED = chain._beta_of(FREQ)            # (32,) 1/m, the DECLARED beta
DECLARED_SUPPLY = chain._supply()               # the real GammaSupply the split consumes
COV_V = chain._cov_v(nl.N_FREQ)                 # (32, 4, 4) declared data covariance
BLOCK = np.asarray(DECLARED_SUPPLY.cov_product_G, dtype=float)[1::2, 1::2]  # (32, 32)
SIGMA = np.sqrt(np.diag(BLOCK))                 # (32,) sigma of the Im G component
N = int(BLOCK.shape[0])                         # 32 bins == 32 directions
D_M = float(nl.SUPPLIER_D_M)                    # 0.01 m, the supplier's thickness
D_REC = float(chain.SEPARATION_M)               # 0.012 m, the record's separation

H_REL = 1.0e-6                                  # FD step, relative to sigma
A_RULE_DEG = 5.0                                # Q4 rule R1 bound
ROT_RULE_DEG = 60.0                             # Q4 rule R2 bound
OUT_JSON = pathlib.Path(__file__).with_name("c12_dbeta.json")


def _say(text: str = "") -> None:
    print(text, flush=True)


# ---------------------------------------------------------------------------
# One split at a given draw of the supplier's beta error.
# ---------------------------------------------------------------------------

def _split(draw: np.ndarray):
    """Split the record whose truth is placed at ``beta_true = (beta d_m + eps) / d_m``.

    The draw is the perturbation of ``Im G = beta d_m`` in metres, exactly the quantity
    ``cov_product_G[1::2, 1::2]`` is the covariance of; the split itself is always taken
    with the DECLARED supply.  Same construction as ``c12_nonlinear._trial``.
    """
    draw = np.asarray(draw, dtype=float)
    beta_true = (BETA_DECLARED * D_M + draw) / D_M
    trace = nl._trace_at(FREQ, beta_true)
    record = chain._record(trace=trace)
    assert chain._admit(record) is True
    return split_record(record, DECLARED_SUPPLY, cov_v=COV_V)


def _jacobian(base: np.ndarray):
    """Central-difference ``d(A+, A-) / d eps`` per bin, (N, N) complex, diagonal by physics."""
    j_p = np.zeros((N, N), dtype=complex)
    j_m = np.zeros((N, N), dtype=complex)
    for i in range(N):
        h = H_REL * float(SIGMA[i])
        step = np.zeros(N, dtype=float)
        step[i] = h
        up = _split(base + step)
        dn = _split(base - step)
        j_p[:, i] = (up.a_plus - dn.a_plus) / (2.0 * h)
        j_m[:, i] = (up.a_minus - dn.a_minus) / (2.0 * h)
    return j_p, j_m


def _cov_angle_deg(a: np.ndarray, b: np.ndarray) -> float:
    """Angle between the top eigenvectors of two symmetric 4x4, folded to [0, 90] deg."""
    a = 0.5 * (a + a.T)
    b = 0.5 * (b + b.T)
    _, va = np.linalg.eigh(a)
    _, vb = np.linalg.eigh(b)
    cosine = float(abs(va[:, -1] @ vb[:, -1]))
    return math.degrees(math.acos(min(1.0, max(0.0, cosine))))


def _stats(values) -> tuple:
    arr = np.asarray(values, dtype=float)
    return (
        float(np.median(arr)),
        float(np.quantile(arr, 0.16)),
        float(np.quantile(arr, 0.84)),
    )


# ---------------------------------------------------------------------------
# Q1 -- the code reading (done before the run; quoted, not re-derived)
# ---------------------------------------------------------------------------

def q1_reading() -> None:
    _say("=" * 78)
    _say("Q1  CODE READING -- emfit/c12_inversion.py (READ-ONLY, unmodified)")
    _say("=" * 78)
    _say("split_record:519-538")
    _say("  520  x_k = float(x[k])          # x = beta*d, DECLARED beta (:492-493 beta = supply.beta; x = beta*d)")
    _say("  521  matrix = real_layout_matrix(x_k)")
    _say("  522  inverse = np.linalg.inv(matrix)")
    _say("  525  a_vector = np.array([a_plus.real, a_plus.imag, a_minus.real, a_minus.imag])")
    _say("  532  sensitivity = amplitude_sensitivity(x_k, d, d_m, a_vector)")
    _say("  537  cov_a_beta[k] = sensitivity @ block @ sensitivity.T")
    _say("")
    _say("amplitude_sensitivity:236-244")
    _say("  239  derivative_re = np.zeros((4, 4), dtype=float)")
    _say("  240  derivative_im = (float(d) / float(d_m)) * real_layout_derivative(x)")
    _say("  242  sensitivity[:, 0] = -inverse @ derivative_re @ amplitude_vector")
    _say("  243  sensitivity[:, 1] = -inverse @ derivative_im @ amplitude_vector")
    _say("")
    _say("real_layout_derivative:202 -> _interleaved(_complex_derivative_matrix(x)) :163-170")
    _say("  dM/dx = [[0, 0], [-1j exp(-jx), +1j exp(+jx)]]      # COMPLEX exact")
    _say("  embedded into the real 4x4 by _real_action :121-132")
    _say("")
    _say("PLAIN MATHS")
    _say("  S[:,1] = -M^-1 (d/d_m) (dM/dx) A  is the derivative of A = M^-1 v with the DATA")
    _say("  HELD FIXED, i.e. the MODEL side.  The complex dM/dx is carried exactly: no")
    _say("  magnitude/phase split, no conjugation, no symmetrisation.  S[:,0] == 0 exactly,")
    _say("  so only block[1,1] survives in cov_a_beta[k], which is therefore rank 1.")
    _say("")
    _say("IDENTITY")
    _say("  A = M^-1 v holds identically with v generated at the same beta, so along the")
    _say("  DATA side d/dbeta[M^-1 v] = M^-1 dv/dbeta = +(d_m/d) M^-1 (dM/dx) A")
    _say("  = -d_m * S[:,1].  The code carries the MODEL-side derivative; on this data the")
    _say("  two sides therefore differ by AT MOST AN OVERALL SIGN, which a covariance")
    _say("  cannot see.  Whether they differ by more than a sign is what Q2/Q3 measure.")
    _say("")


# ---------------------------------------------------------------------------
# Q2 -- the finite-difference Jacobian and its structure
# ---------------------------------------------------------------------------

def q2_jacobian() -> tuple:
    zero = _split(np.zeros(N))
    a_true = np.array(
        [
            [chain.A_PLUS.real, chain.A_PLUS.imag],
            [chain.A_MINUS.real, chain.A_MINUS.imag],
        ]
    )
    gate = max(
        float(np.max(np.abs(zero.a_plus - chain.A_PLUS))),
        float(np.max(np.abs(zero.a_minus - chain.A_MINUS))),
    )

    j_p, j_m = _jacobian(np.zeros(N))

    diag = np.concatenate([np.abs(np.diag(j_p)), np.abs(np.diag(j_m))])
    off = np.concatenate(
        [
            np.abs(j_p - np.diag(np.diag(j_p))).ravel(),
            np.abs(j_m - np.diag(np.diag(j_m))).ravel(),
        ]
    )

    # Principal-direction step: the FD of the projection j @ u_max must match the
    # contraction of the per-direction FD, otherwise the Jacobian is not the derivative.
    w, v = np.linalg.eigh(BLOCK)
    u_max = v[:, -1]
    lam_max = float(w[-1])
    h_dir = H_REL * math.sqrt(lam_max)
    up = _split(h_dir * u_max)
    dn = _split(-h_dir * u_max)
    fd_dir = (up.a_plus - dn.a_plus) / (2.0 * h_dir)
    j_dir = j_p @ u_max
    resid = float(np.linalg.norm(fd_dir - j_dir) / np.linalg.norm(j_dir))

    _say("=" * 78)
    _say("Q2  FINITE-DIFFERENCE JACOBIAN d(A+, A-)/d eps   (N = 32 directions)")
    _say("=" * 78)
    _say(f"GATE_BASE_POINT          max|A_hat - A_true| at eps = 0 : {gate:.6e}")
    _say(f"DECOUPLING               max|off-diagonal| = {off.max():.6e}")
    _say(f"                         max|diagonal|     = {diag.max():.6e}")
    _say(f"                         ratio             = {off.max() / diag.max():.6e}")
    _say(f"PRINCIPAL_DIRECTION      sqrt(lam_max) = {math.sqrt(lam_max):.6e}, "
         f"h_dir = {h_dir:.6e}")
    _say(f"                         rel resid (FD along u_max vs j @ u_max) = {resid:.6e}")
    _say(f"|dA+/deps|               min {np.abs(np.diag(j_p)).min():.9e}   "
         f"med {np.median(np.abs(np.diag(j_p))):.9e}   "
         f"max {np.abs(np.diag(j_p)).max():.9e}")
    _say(f"|dA-/deps|               min {np.abs(np.diag(j_m)).min():.9e}   "
         f"med {np.median(np.abs(np.diag(j_m))):.9e}   "
         f"max {np.abs(np.diag(j_m)).max():.9e}")
    _say("")
    return zero, j_p, j_m


# ---------------------------------------------------------------------------
# Q3 -- FD covariance versus the closed form cov_a_beta
# ---------------------------------------------------------------------------

def q3_compare(zero, j_p: np.ndarray, j_m: np.ndarray) -> dict:
    c_fd = np.zeros((N, 4, 4), dtype=float)
    for k in range(N):
        rows = np.vstack(
            [j_p[k].real, j_p[k].imag, j_m[k].real, j_m[k].imag]
        )  # (4, N)
        c_fd[k] = rows @ BLOCK @ rows.T

    c_code = np.asarray(zero.cov_a_beta, dtype=float)

    a_vec = np.array(
        [
            zero.a_plus.real,
            zero.a_plus.imag,
            zero.a_minus.real,
            zero.a_minus.imag,
        ]
    ).T  # (N, 4)
    s_code_p = np.zeros(N, dtype=complex)
    s_code_m = np.zeros(N, dtype=complex)
    rank1_resid = np.zeros(N, dtype=float)
    for k in range(N):
        sens = amplitude_sensitivity(
            float(BETA_DECLARED[k]) * D_REC, D_REC, D_M, a_vec[k]
        )
        s_code_p[k] = sens[0, 1] + 1j * sens[1, 1]
        s_code_m[k] = sens[2, 1] + 1j * sens[3, 1]
        col = np.array([sens[0, 1], sens[1, 1], sens[2, 1], sens[3, 1]], dtype=float)
        recon = float(BLOCK[k, k]) * np.outer(col, col)
        rank1_resid[k] = float(np.linalg.norm(recon - c_code[k]) / np.linalg.norm(c_code[k]))

    r_p = np.diag(j_p) / s_code_p
    r_m = np.diag(j_m) / s_code_m

    angles = np.array([_cov_angle_deg(c_fd[k], c_code[k]) for k in range(N)])
    sqrt_tr = np.array(
        [
            math.sqrt(float(np.trace(c_fd[k])) / float(np.trace(c_code[k])))
            for k in range(N)
        ]
    )

    _say("=" * 78)
    _say("Q3  FD COVARIANCE  C_A_fd = J^T BLOCK J   versus   C_A_code = cov_a_beta")
    _say("=" * 78)
    _say(f"RANK1_RECONSTRUCTION     max over bins of ||BLOCK[k,k] col col^T - cov_a_beta[k]||"
         f" / ||cov_a_beta[k]|| = {rank1_resid.max():.6e}")
    _say(f"RATIO_R_P_RANGE          |r+| in [{np.abs(r_p).min():.9f}, {np.abs(r_p).max():.9f}]"
         f"   arg r+ in [{np.degrees(np.angle(r_p)).min():.6f},"
         f" {np.degrees(np.angle(r_p)).max():.6f}] deg")
    _say(f"RATIO_R_M_RANGE          |r-| in [{np.abs(r_m).min():.9f}, {np.abs(r_m).max():.9f}]"
         f"   arg r- in [{np.degrees(np.angle(r_m)).min():.6f},"
         f" {np.degrees(np.angle(r_m)).max():.6f}] deg")
    _say("")
    _say("   k    ang(C_A_fd,C_A_code)   sqrt(tr_fd/tr_code)     |r+|    arg r+ (deg)"
         "     |r-|    arg r- (deg)")
    _say("  " + "-" * 96)
    for k in range(N):
        _say(
            f"{k:4d}    {angles[k]:18.9f}   {sqrt_tr[k]:20.9f}   "
            f"{abs(r_p[k]):8.6f}   {math.degrees(np.angle(r_p[k])):12.6f}   "
            f"{abs(r_m[k]):8.6f}   {math.degrees(np.angle(r_m[k])):12.6f}"
        )
    _say("")
    a_med, a_lo, a_hi = _stats(angles)
    t_med, t_lo, t_hi = _stats(sqrt_tr)
    rp_med, rp_lo, rp_hi = _stats(np.abs(r_p))
    rm_med, rm_lo, rm_hi = _stats(np.abs(r_m))
    _say(f"MEDIAN angle            {a_med:.9f} deg    p16 {a_lo:.9f}    p84 {a_hi:.9f}")
    _say(f"MEDIAN sqrt(tr ratio)   {t_med:.9f}        p16 {t_lo:.9f}        p84 {t_hi:.9f}")
    _say(f"MEDIAN |r+|             {rp_med:.9f}        p16 {rp_lo:.9f}        p84 {rp_hi:.9f}")
    _say(f"MEDIAN |r-|             {rm_med:.9f}        p16 {rm_lo:.9f}        p84 {rm_hi:.9f}")
    _say(f"MEDIAN arg(r-/r+)       {math.degrees(np.median(np.angle(r_m / r_p))):.9f} deg")
    _say("")

    return {
        "zero": zero,
        "c_fd": c_fd,
        "c_code": c_code,
        "angles": angles,
        "sqrt_trace_ratio": sqrt_tr,
        "r_p": r_p,
        "r_m": r_m,
        "rank1_resid": rank1_resid,
        "a_med": a_med,
        "a_lo": a_lo,
        "a_hi": a_hi,
        "t_med": t_med,
        "t_lo": t_lo,
        "t_hi": t_hi,
        "arg_ratio": math.degrees(np.median(np.angle(r_m / r_p))),
    }


# ---------------------------------------------------------------------------
# Q4 -- the pre-registered rule
# ---------------------------------------------------------------------------

def q4_rule(q3: dict) -> str:
    a_med = q3["a_med"]
    _say("=" * 78)
    _say("Q4  PRE-REGISTERED RULE  (stated before the run)")
    _say("=" * 78)
    _say(f"  R1  a_med <= {A_RULE_DEG:.1f} deg  -> DEFECT_IS_DOWNSTREAM_OF_A")
    _say(f"  R2  a_med >= {ROT_RULE_DEG:.1f} deg  -> DEFECT_IS_IN_COV_A_BETA_CONSTRUCTION")
    _say("  R3  otherwise               -> NO_DEFECT_FOUND_AT_THE_A_LEVEL_UNEXPLAINED")
    _say("")
    _say(f"DECIDING_NUMBER         median angle(C_A_fd, C_A_code) = {a_med:.6f} deg")
    _say(f"                        (p16 {q3['a_lo']:.6f}, p84 {q3['a_hi']:.6f})")
    _say(f"SUPPORTING_NUMBER       median sqrt(tr ratio) = {q3['t_med']:.6f}"
         f"   (p16 {q3['t_lo']:.6f}, p84 {q3['t_hi']:.6f})")
    _say(f"SUPPORTING_NUMBER       median arg(r-/r+)    = {q3['arg_ratio']:.6f} deg")
    _say("")
    if a_med <= A_RULE_DEG:
        verdict = "DEFECT_IS_DOWNSTREAM_OF_A"
        _say(f"VERDICT                 {verdict}")
        _say("")
        _say("LOCUS  emfit/c12_inversion.py:595-694  predict_third_plane")
        _say("  it propagates ONLY the amplitude covariance: cov_predicted = J_zeta")
        _say("  cov_a J_zeta^T with J_zeta = d v(zeta) / d(A+, A-) at the DECLARED beta;")
        _say("  cov_v3 is carried and never consumed (:669-683).  The third row shares the")
        _say("  SAME beta systematic as the data, and the beta-dependence of the third-plane")
        _say("  PHASE, d v(zeta)/d beta = (i zeta)(A- e^{+j beta zeta} - A+ e^{-j beta zeta}),")
        _say("  is a separate term of the same first order that no amplitude covariance can")
        _say("  hold.  That term is what carries the 68.013910 deg and the 1.879x sigmas.")
    elif a_med >= ROT_RULE_DEG:
        verdict = "DEFECT_IS_IN_COV_A_BETA_CONSTRUCTION"
        _say(f"VERDICT                 {verdict}")
        _say("LOCUS  emfit/c12_inversion.py:236-244 amplitude_sensitivity, consumed at :532-537")
    else:
        verdict = "NO_DEFECT_FOUND_AT_THE_A_LEVEL_UNEXPLAINED"
        _say(f"VERDICT                 {verdict}")
    _say("")
    return verdict


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def main() -> int:
    _say("c12_dbeta.py -- ANALYTIC; NOT_A_VERDICT; emfit/ READ-ONLY and unmodified")
    _say("")
    q1_reading()
    zero, j_p, j_m = q2_jacobian()
    q3 = q3_compare(zero, j_p, j_m)
    verdict = q4_rule(q3)

    payload = {
        "kind": "ANALYTIC",
        "not_a_verdict": True,
        "emfit_modified": False,
        "validation_status": "NOT_ASSESSED_NO_INDEPENDENT_OBSERVATION",
        "constants": {
            "n_bins": N,
            "d_m": D_M,
            "d_record": D_REC,
            "h_rel": H_REL,
            "a_rule_deg": A_RULE_DEG,
            "rot_rule_deg": ROT_RULE_DEG,
        },
        "q3": {
            "angle_deg": q3["angles"].tolist(),
            "sqrt_trace_ratio": q3["sqrt_trace_ratio"].tolist(),
            "r_plus_abs": np.abs(q3["r_p"]).tolist(),
            "r_plus_arg_deg": np.degrees(np.angle(q3["r_p"])).tolist(),
            "r_minus_abs": np.abs(q3["r_m"]).tolist(),
            "r_minus_arg_deg": np.degrees(np.angle(q3["r_m"])).tolist(),
            "rank1_reconstruction_residual": q3["rank1_resid"].tolist(),
            "median_angle_deg": q3["a_med"],
            "p16_angle_deg": q3["a_lo"],
            "p84_angle_deg": q3["a_hi"],
            "median_sqrt_trace_ratio": q3["t_med"],
            "p16_sqrt_trace_ratio": q3["t_lo"],
            "p84_sqrt_trace_ratio": q3["t_hi"],
            "median_arg_ratio_deg": q3["arg_ratio"],
        },
        "deciding_number_deg": q3["a_med"],
        "verdict": verdict,
        "locus": (
            "emfit/c12_inversion.py:595-694 predict_third_plane"
            if verdict == "DEFECT_IS_DOWNSTREAM_OF_A"
            else None
        ),
    }
    OUT_JSON.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    _say(f"JSON_WRITTEN            {OUT_JSON}")
    _say("END  ANALYTIC; NOT_A_VERDICT; no verdict requested; emfit/ unmodified")
    return 0


if __name__ == "__main__":
    sys.exit(main())
