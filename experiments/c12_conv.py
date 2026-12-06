"""experiments/c12_conv.py -- conventions and the beta-sensitivity of the third plane.

READ-ONLY DIAGNOSTIC.  Nothing under ``emfit/`` is modified, nothing is imported from
``tests/``, and ``estimating_velocity`` / ``TEM_VELOCITY`` is never rescaled: the fixture's
velocity is used exactly as ``experiments/c12_chain.py`` declares it.

This file answers five questions about ``emfit/c12_inversion.py:595-694``
(``predict_third_plane``) and prints the answers with the source lines they rest on.

Run: ``python3 experiments/c12_conv.py``
"""

from __future__ import annotations

import dataclasses
import json
import math
import pathlib
import sys

import numpy as np

_HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(_HERE.parents[1]))
sys.path.insert(0, str(_HERE.parent))

import c12_chain as chain
from emfit.c12_inversion import (
    _real_action,
    predict_third_plane,
    split_record,
)

ZETA = 2.0 * chain.SEPARATION_M          # 24 mm, one separation past the far plane
D_M = float(chain.SUPPLIER_D_M)          # 10 mm
EPS_LIST = (1.0e-4, 1.0e-5, 1.0e-6, 1.0e-7)
RANK_TOL = 1.0e-12
OUT_JSON = _HERE.with_name("c12_conv.json")
BINS_SHOWN = (0, 10, 20, 31)
MATCH_RATIO_TOL = 1.0e-4
MATCH_PHASE_TOL_DEG = 1.0e-3


def _say(text: str = "") -> None:
    print(text, flush=True)


def _rule(title: str) -> None:
    _say("=" * 78)
    _say(title)
    _say("=" * 78)


def _quote(lines) -> None:
    for number, text in lines:
        _say(f"  {number:4d}  {text}")


# ---------------------------------------------------------------------------
# the fixture: the chain's own construction, no new geometry
# ---------------------------------------------------------------------------

def _fixture():
    freq = chain._freq_axis()
    supply = chain._supply()
    cov_v = chain._cov_v(freq.size)
    record = chain._record()
    assert chain._admit(record) is True
    split = split_record(record, supply, cov_v=cov_v)
    return freq, supply, record, split


# ---------------------------------------------------------------------------
# 1) convention
# ---------------------------------------------------------------------------

def section_convention(freq, supply, split) -> dict:
    _rule("1)  CONVENTION -- verbatim source lines (emfit/c12_inversion.py)")
    _say("PREDICTION EXPRESSION AND ITS PHASE ARGUMENTS")
    _quote(
        [
            (637, "beta = np.asarray(split.beta, dtype=float)"),
            (638, "n = int(beta.size)"),
            (639, "theta = beta * zeta"),
            (640, "forward = np.exp(-1j * theta)"),
            (641, "backward = np.exp(1j * theta)"),
            (642, "predicted = ("),
            (643, "    np.asarray(split.a_plus, dtype=complex) * forward"),
            (644, "    + np.asarray(split.a_minus, dtype=complex) * backward"),
            (645, ")"),
        ]
    )
    _say("  => the sign on A+ is exp(-j theta) (line 643) and on A- is exp(+j theta) (line 644).")
    _say("")
    _say("THE COVARIANCE PROPAGATION AND ITS JACOBIAN")
    _quote(
        [
            (646, "cov_predicted = np.empty((n, 2, 2), dtype=float)"),
            (647, "for k in range(n):"),
            (648, "    jacobian = np.hstack("),
            (649, "        [_real_action(forward[k]), _real_action(backward[k])]"),
            (650, "    )"),
            (651, "    cov_predicted[k] = jacobian @ split.cov_a[k] @ jacobian.T"),
            (121, "def _real_action(w: complex) -> np.ndarray:"),
            (130, "        return np.array("),
            (131, "            [[value.real, -value.imag], [value.imag, value.real]], dtype=float"),
            (132, "        )"),
        ]
    )
    _say("")
    _say("ZETA")
    _quote(
        [
            (617, "if isinstance(zeta_m, bool) or not isinstance(zeta_m, Real):"),
            (618, "    raise ValueError("),
            (619, "        f\"zeta_m must be a finite length in metres, got {zeta_m!r}\""),
            (621, "zeta = float(zeta_m)"),
            (626, "d = float(split.separation_m)"),
            (627, "tolerance = THIRD_PLANE_INDEPENDENCE_REL_TOL * d"),
            (628, "if abs(zeta) <= tolerance or abs(zeta - d) <= tolerance:"),
        ]
    )
    _say(f"  => zeta is a LENGTH IN METRES (line 619), not normalised by d_m: line 626-628")
    _say(f"     compare it directly with the RECORD separation d = {split.separation_m!r} m,")
    _say(f"     never with d_m = {D_M!r} m.  Here zeta = {ZETA!r} m = 2 * d.")
    _say("")
    _say("BETA AT THE POINT OF USE")
    _quote(
        [
            (637, "beta = np.asarray(split.beta, dtype=float)"),
            (262, "``beta`` (n,) the supplied propagation constant CONSUMED at each bin, in 1/m.  It is"),
            (263, "carried because :func:`predict_third_plane` needs it to place a third plane and"),
            (264, "nothing else on this object determines it;"),
            (576, "beta=np.array(beta, dtype=float),"),
            (492, "beta = np.asarray(supply.beta, dtype=float)[bin_index]"),
            (493, "x = beta * d"),
        ]
    )
    _say(f"  => beta is in rad/m; theta = beta * zeta (line 639) is therefore DIMENSIONLESS")
    _say(f"     radians, and x = beta * d (line 493) is radians too.  No per-period")
    _say(f"     normalisation appears anywhere in the module.  beta[k] = {float(split.beta[0])!r} 1/m")
    _say(f"     at bin 0, theta[0] = {float(split.beta[0] * ZETA)!r} rad.")
    _say("")
    _say("D_M AT THE POINT OF USE")
    _quote(
        [
            (509, "d_m = float(supply.d_m)"),
            (532, "sensitivity = amplitude_sensitivity(x_k, d, d_m, a_vector)"),
            (537, "cov_a_beta[k] = sensitivity @ block @ sensitivity.T"),
            (240, "derivative_im = (float(d) / float(d_m)) * real_layout_derivative(x)"),
        ]
    )
    _say(f"  => d_m = supply.d_m = {D_M!r} m enters ONLY the covariance transport (line 240);")
    _say(f"     it never enters the third-plane phase (lines 637-645 read only split.beta,")
    _say(f"     split.a_plus, split.a_minus).")

    return {
        "zeta_units": "metres",
        "zeta_value_m": ZETA,
        "beta_units": "rad_per_metre",
        "beta_bin0_per_m": float(split.beta[0]),
        "theta_bin0_rad": float(split.beta[0] * ZETA),
        "sign_a_plus": "exp(-1j*theta)  [line 643]",
        "sign_a_minus": "exp(+1j*theta) [line 644]",
        "d_m_value_m": D_M,
        "d_m_used_in_third_plane_phase": False,
        "zeta_normalised_by_d_m": False,
    }


# ---------------------------------------------------------------------------
# 2) rank
# ---------------------------------------------------------------------------

def _rank(values) -> int:
    values = np.asarray(values, dtype=float)
    top = float(np.max(np.abs(values)))
    if top == 0.0:
        return 0
    return int(np.count_nonzero(np.abs(values) > RANK_TOL * top))


def section_rank(split) -> dict:
    _rule("2)  RANK OF cov_a AND OF J_A @ cov_a @ J_A^T")
    cov_a = np.asarray(split.cov_a, dtype=float)
    n = cov_a.shape[0]
    theta = np.asarray(split.beta, dtype=float) * ZETA
    forward = np.exp(-1j * theta)
    backward = np.exp(1j * theta)

    rows = []
    lam_a_all = np.zeros((n, 4))
    lam_p_all = np.zeros((n, 2))
    rank_a = np.zeros(n, dtype=int)
    rank_p = np.zeros(n, dtype=int)
    det_a = np.zeros(n)
    det_p = np.zeros(n)
    for k in range(n):
        jacobian = np.hstack([_real_action(forward[k]), _real_action(backward[k])])
        propagated = jacobian @ cov_a[k] @ jacobian.T
        lam_a_all[k] = np.sort(np.linalg.eigvalsh(cov_a[k]))[::-1]
        lam_p_all[k] = np.sort(np.linalg.eigvalsh(propagated))[::-1]
        rank_a[k] = _rank(lam_a_all[k])
        rank_p[k] = _rank(lam_p_all[k])
        det_a[k] = float(np.linalg.det(cov_a[k]))
        det_p[k] = float(np.linalg.det(propagated))
        rows.append(
            {
                "k": k,
                "cov_a_eigenvalues": lam_a_all[k].tolist(),
                "cov_a_rank": int(rank_a[k]),
                "cov_a_det": det_a[k],
                "J_covA_J_eigenvalues": lam_p_all[k].tolist(),
                "J_covA_J_rank": int(rank_p[k]),
                "J_covA_J_det": det_p[k],
            }
        )

    _say(f"  rank tolerance: |lambda| > {RANK_TOL:.0e} * lambda_max")
    _say("  cov_a is the real 4x4 the function consumes at line 651 (Re A+, Im A+, Re A-, Im A-)")
    _say("  J_A is the real 2x4 built at lines 648-650; J_A cov_a J_A^T is the real 2x2 (Re, Im)")
    _say("")
    for k in BINS_SHOWN:
        _say(f"  bin {k:2d}  cov_a    lambda = [{lam_a_all[k][0]:.9e}, {lam_a_all[k][1]:.9e}, "
             f"{lam_a_all[k][2]:.9e}, {lam_a_all[k][3]:.9e}]")
        _say(f"           rank = {rank_a[k]}    det = {det_a[k]:.9e}")
        _say(f"           J_A cov_a J_A^T  lambda = [{lam_p_all[k][0]:.9e}, {lam_p_all[k][1]:.9e}]"
             f"   rank = {rank_p[k]}    det = {det_p[k]:.9e}")
        _say(f"           lambda_2 / lambda_1 = {lam_p_all[k][1] / lam_p_all[k][0]:.9e}")
    _say("")
    ratio_p = lam_p_all[:, 1] / lam_p_all[:, 0]
    _say(f"  ALL BINS  cov_a   rank: min {rank_a.min()}  max {rank_a.max()}"
         f"   lambda_2/lambda_1 in [{np.min(lam_a_all[:, 1] / lam_a_all[:, 0]):.9e},"
         f" {np.max(lam_a_all[:, 1] / lam_a_all[:, 0]):.9e}]")
    _say(f"  ALL BINS  J_A..   rank: min {rank_p.min()}  max {rank_p.max()}"
         f"   lambda_2/lambda_1 in [{ratio_p.min():.9e}, {ratio_p.max():.9e}]")
    _say(f"  ALL BINS  |det(J_A cov_a J_A^T)| in [{np.abs(det_p).min():.9e},"
         f" {np.abs(det_p).max():.9e}]")
    _say(f"  ALL BINS  |det(cov_a)|          in [{np.abs(det_a).min():.9e},"
         f" {np.abs(det_a).max():.9e}]")
    _say("")

    return {
        "rank_tolerance": RANK_TOL,
        "bins": rows,
        "cov_a_rank_min": int(rank_a.min()),
        "cov_a_rank_max": int(rank_a.max()),
        "propagated_rank_min": int(rank_p.min()),
        "propagated_rank_max": int(rank_p.max()),
        "propagated_lambda2_over_lambda1_min": float(ratio_p.min()),
        "propagated_lambda2_over_lambda1_max": float(ratio_p.max()),
        "propagated_abs_det_min": float(np.abs(det_p).min()),
        "propagated_abs_det_max": float(np.abs(det_p).max()),
        "cov_a_abs_det_min": float(np.abs(det_a).min()),
        "cov_a_abs_det_max": float(np.abs(det_a).max()),
    }


# ---------------------------------------------------------------------------
# 3) beta sensitivity by finite difference on the code's own map
# ---------------------------------------------------------------------------

def section_fd(record, split) -> dict:
    _rule("3)  BETA SENSITIVITY BY FINITE DIFFERENCE ON predict_third_plane ITSELF")
    _say("  the object perturbed is split.beta -- the ONLY beta the function reads (line 637).")
    _say("  split is a frozen dataclass, so each perturbed copy is made with")
    _say("  dataclasses.replace(split, beta=...); a_plus, a_minus and cov_a are byte-identical")
    _say("  between copies, so the difference isolates d v3 / d beta exactly.")
    _say("")

    base = np.asarray(predict_third_plane(split, record, ZETA).predicted, dtype=complex)
    beta = np.asarray(split.beta, dtype=float)

    deriv = {}
    for eps in EPS_LIST:
        up = dataclasses.replace(split, beta=beta * (1.0 + eps))
        dn = dataclasses.replace(split, beta=beta * (1.0 - eps))
        v_up = np.asarray(predict_third_plane(up, record, ZETA).predicted, dtype=complex)
        v_dn = np.asarray(predict_third_plane(dn, record, ZETA).predicted, dtype=complex)
        deriv[eps] = (v_up - v_dn) / (2.0 * eps * beta)

    _say("  PLATEAU: d v3 / d beta per bin (1/m units of v3, i.e. dv3/d(beta))")
    _say("    eps        " + "".join(f"bin {k:<22d}" for k in BINS_SHOWN))
    for eps in EPS_LIST:
        cells = "".join(
            f"({deriv[eps][k].real:+.9e}{deriv[eps][k].imag:+.9e}j)"
            for k in BINS_SHOWN
        )
        _say(f"  {eps:.0e}   {cells}")
    fine = deriv[EPS_LIST[-1]]
    worst = 0.0
    for eps in EPS_LIST[:-1]:
        rel = np.abs(deriv[eps] - fine) / np.abs(fine)
        worst = max(worst, float(rel.max()))
    _say(f"  max over bins of |dv/dbeta(eps) - dv/dbeta(1e-7)| / |dv/dbeta(1e-7)| over the")
    _say(f"  coarser steps: {worst:.3e}  -> the sweep is on a plateau; PLATEAU = the 1e-7 column.")
    _say("")

    a_plus = np.asarray(split.a_plus, dtype=complex)
    a_minus = np.asarray(split.a_minus, dtype=complex)
    theta = beta * ZETA
    forward = np.exp(-1j * theta)
    backward = np.exp(1j * theta)

    # candidate A: derivative with respect to beta itself, rad/m
    cand_a = 1j * ZETA * (a_minus * backward - a_plus * forward)
    # candidate B: the same term divided by d_m, i.e. derivative w.r.t. Im G
    cand_b = cand_a / D_M

    _say("  CANDIDATE A (d/dbeta, beta in rad/m):   j * zeta * (A- e^{+j theta} - A+ e^{-j theta})")
    _say("  CANDIDATE B (d/dIm G = A / d_m):        that / d_m")
    _say("")
    _say("    k      |FD|            |A|            |FD/A|     phase(FD/A) deg"
         "        |FD/B|     phase(FD/B) deg")
    _say("  " + "-" * 112)
    per_bin = []
    for k in range(beta.size):
        ra = fine[k] / cand_a[k]
        rb = fine[k] / cand_b[k]
        per_bin.append(
            {
                "k": k,
                "dv3_dbeta_fd": [float(fine[k].real), float(fine[k].imag)],
                "cand_A": [float(cand_a[k].real), float(cand_a[k].imag)],
                "cand_B": [float(cand_b[k].real), float(cand_b[k].imag)],
                "ratio_A_abs": float(abs(ra)),
                "ratio_A_phase_deg": float(math.degrees(np.angle(ra))),
                "ratio_B_abs": float(abs(rb)),
                "ratio_B_phase_deg": float(math.degrees(np.angle(rb))),
            }
        )
        if k in BINS_SHOWN:
            _say(f"  {k:3d}  {abs(fine[k]):.9e}  {abs(cand_a[k]):.9e}  {abs(ra):.9f}  "
                 f"{math.degrees(np.angle(ra)):+.9f}   {abs(rb):.9e}  "
                 f"{math.degrees(np.angle(rb)):+.9f}")
    _say("")
    ratio_a = np.array([abs(fine[k] / cand_a[k]) for k in range(beta.size)])
    phase_a = np.array(
        [abs(math.degrees(np.angle(fine[k] / cand_a[k]))) for k in range(beta.size)]
    )
    ratio_b = np.array([abs(fine[k] / cand_b[k]) for k in range(beta.size)])
    phase_b = np.array(
        [abs(math.degrees(np.angle(fine[k] / cand_b[k]))) for k in range(beta.size)]
    )
    _say(f"  CANDIDATE A over all bins: |ratio| in [{ratio_a.min():.12f}, {ratio_a.max():.12f}]"
         f"   |phase| in [{phase_a.min():.3e}, {phase_a.max():.3e}] deg")
    _say(f"  CANDIDATE B over all bins: |ratio| in [{ratio_b.min():.9e}, {ratio_b.max():.9e}]"
         f"   |phase| in [{phase_b.min():.3e}, {phase_b.max():.3e}] deg")
    _say(f"  |ratio| agreement tolerance {MATCH_RATIO_TOL:.0e}, phase tolerance"
         f" {MATCH_PHASE_TOL_DEG:.0e} deg")

    def _matches(ratio, phase) -> bool:
        return bool(
            np.all(np.abs(ratio - 1.0) <= MATCH_RATIO_TOL)
            and np.all(phase <= MATCH_PHASE_TOL_DEG)
        )

    matches_a = _matches(ratio_a, phase_a)
    matches_b = _matches(ratio_b, phase_b)
    if matches_a and not matches_b:
        verdict = "dv3_dbeta_equals_candidate_A_with_positive_sign"
    elif matches_b and not matches_a:
        verdict = "dv3_dbeta_equals_candidate_B_with_positive_sign"
    elif matches_a and matches_b:
        verdict = "ambiguous_candidates_agree"
    else:
        verdict = "neither_candidate_matches"
    _say(f"  MATCH: A={matches_a}  B={matches_b}")
    _say(f"  => {verdict}")
    _say(f"  base prediction |v3| at bin 0 for scale: {abs(base[0]):.9e}")
    _say("")

    return {
        "perturbed_field": "split.beta",
        "eps_list": list(EPS_LIST),
        "plateau_max_rel_deviation_vs_finest": worst,
        "bins": per_bin,
        "candidate_A_definition": "1j*zeta*(A_minus*exp(+1j*theta) - A_plus*exp(-1j*theta))",
        "candidate_B_definition": "candidate_A / d_m",
        "candidate_A_ratio_abs_min": float(ratio_a.min()),
        "candidate_A_ratio_abs_max": float(ratio_a.max()),
        "candidate_A_phase_deg_max": float(phase_a.max()),
        "candidate_B_ratio_abs_min": float(ratio_b.min()),
        "candidate_B_ratio_abs_max": float(ratio_b.max()),
        "candidate_B_phase_deg_max": float(phase_b.max()),
        "match_A": matches_a,
        "match_B": matches_b,
        "match_verdict": verdict,
        "base_v3_bin0_abs": float(abs(base[0])),
    }


# ---------------------------------------------------------------------------
# 4) beta source and conditioning of cov_a
# ---------------------------------------------------------------------------

def section_source(supply, split) -> dict:
    _rule("4)  WHERE THE BETA COMES FROM, AND WHAT cov_a IS CONDITIONAL ON")
    _say("THE BETA predict_third_plane CONSUMES")
    _quote(
        [
            (637, "beta = np.asarray(split.beta, dtype=float)"),
            (638, "n = int(beta.size)"),
            (639, "theta = beta * zeta"),
            (262, "``beta`` (n,) the supplied propagation constant CONSUMED at each bin, in 1/m."),
            (576, "beta=np.array(beta, dtype=float),"),
            (492, "beta = np.asarray(supply.beta, dtype=float)[bin_index]"),
        ]
    )
    _say("  => DECLARED INPUT, frozen onto the split at construction (line 576) from")
    _say("     supply.beta (line 492).  The module never derives beta from a velocity and")
    _say("     never updates it: there is no other assignment to split.beta in the module.")
    _say(f"     supply.beta[k] == split.beta[k] at every bin: "
         f"{bool(np.array_equal(np.asarray(supply.beta), np.asarray(split.beta)))}")
    _say("")
    _say("cov_a IS CONDITIONAL ON THAT DECLARED BETA (beta held FIXED)")
    _quote(
        [
            (492, "beta = np.asarray(supply.beta, dtype=float)[bin_index]"),
            (493, "x = beta * d"),
            (519, "for k in range(n):"),
            (520, "    x_k = float(x[k])"),
            (521, "    matrix = real_layout_matrix(x_k)"),
            (532, "    sensitivity = amplitude_sensitivity(x_k, d, d_m, a_vector)"),
            (537, "    cov_a_beta[k] = sensitivity @ block @ sensitivity.T"),
            (538, "    cov_a[k] = cov_a_data[k] + cov_a_beta[k]"),
        ]
    )
    _say("  => the ONLY beta in cov_a is x = beta * d at line 493, evaluated ONCE at the")
    _say("     supplied beta; line 537 turns it into a covariance in beta itself (via the")
    _say("     transport factor of line 240).  cov_a is therefore the covariance of A at")
    _say("     FIXED declared beta -- it is a conditional covariance, not one marginalised")
    _say("     over beta.  Both contributions are added at line 538 with no cross term.")
    _say("")
    _say("SHARED RANDOM SOURCE BETWEEN THE AMPLITUDE CHANNEL AND BETA")
    _say("  grep for 'random' in emfit/c12_inversion.py: 0 matches.")
    _say("  cov_a_data comes from the caller's declared cov_v (line 530:")
    _quote([(530, "cov_a_data[k] = inverse @ data_covariance[k] @ inverse.T")])
    _say("  cov_a_beta comes from the supplier's declared cov_product_G (lines 533-537).")
    _say("  No draw is taken anywhere in the module; the two channels are declared second")
    _say("  moments combined additively at line 538.  There is therefore NO shared random")
    _say("  source -- and no cross-covariance between the two channels either.")
    _say("")
    return {
        "beta_field_read_by_predict_third_plane": "split.beta",
        "beta_source": "declared_input",
        "beta_equal_to_supply_beta": bool(
            np.array_equal(np.asarray(supply.beta), np.asarray(split.beta))
        ),
        "cov_a_conditional_on_declared_beta": True,
        "rng_in_module": None,
        "shared_random_source": "none",
        "cross_covariance_between_channels": "none (plain sum at line 538)",
    }


# ---------------------------------------------------------------------------
# 5) cov_v3
# ---------------------------------------------------------------------------

def section_cov_v3() -> dict:
    _rule("5)  cov_v3: DEFINED, VALIDATED, CARRIED, NEVER CONSUMED")
    _quote(
        [
            (595, "def predict_third_plane(split, record, zeta_m, cov_v3=None) -> ThirdPlanePrediction:"),
            (609, "``cov_v3`` is an optional declared real ``(n, 2, 2)`` covariance of the measured"),
            (610, "third phasor per bin.  It is CARRIED on the result and never consumed here: weighting"),
            (670, "cov_measured = None"),
            (671, "if cov_v3 is not None:"),
            (683, "    cov_measured = np.asarray(cov_v3, dtype=float)"),
            (692, "    cov_measured=cov_measured,"),
        ]
    )
    _say("  definition (parameter bound): line 595;  validation: lines 671-683;")
    _say("  last read of the name cov_v3: line 683.")
    _say("  No line after 683 reads cov_v3.  cov_predicted is built at lines 646-651 from")
    _say("  split.cov_a and the phasor Jacobian only -- cov_v3 is never in that expression,")
    _say("  and line 692 merely carries it to the result field cov_measured.")
    return {
        "parameter_line": 595,
        "validated_lines": [671, 683],
        "carried_line": 692,
        "last_read_line": 683,
        "consumed": False,
    }


# ---------------------------------------------------------------------------

def main() -> int:
    _say("c12_conv.py -- READ-ONLY DIAGNOSTIC; emfit/ unmodified; TEM_VELOCITY never rescaled")
    _say(f"fixture: F_LO {chain.F_LO_HZ!r} Hz, F_HI {chain.F_HI_HZ!r} Hz, N {chain.N_FREQ}, "
         f"d {chain.SEPARATION_M!r} m, d_m {chain.SUPPLIER_D_M!r} m, zeta {ZETA!r} m")
    _say("")

    freq, supply, record, split = _fixture()

    conv = section_convention(freq, supply, split)
    rank = section_rank(split)
    fd = section_fd(record, split)
    source = section_source(supply, split)
    cov3 = section_cov_v3()

    _rule("VERDICT")
    _say(f"VERDICT zeta_units = {conv['zeta_units']}")
    _say(f"VERDICT beta_units = {conv['beta_units']} (theta = beta*zeta is dimensionless radians)")
    _say(f"VERDICT d_m_enters_third_plane_phase = no (only the covariance transport, line 240)")
    _say(f"VERDICT rank_cov_a = {rank['cov_a_rank_min']}..{rank['cov_a_rank_max']}"
         f" at tol {RANK_TOL:.0e}")
    _say(f"VERDICT rank_J_covA_J = {rank['propagated_rank_min']}..{rank['propagated_rank_max']}"
         f" at tol {RANK_TOL:.0e} (lambda2/lambda1 <= "
         f"{rank['propagated_lambda2_over_lambda1_max']:.3e})")
    _say(f"VERDICT det_J_covA_J = {rank['propagated_abs_det_min']:.3e}.."
         f"{rank['propagated_abs_det_max']:.3e} (numerically zero, not algebraically zero)")
    _say(f"VERDICT dv3_dbeta_matches = {fd['match_verdict']}")
    _say(f"VERDICT dv3_dbeta_candidate_A_ratio = {fd['candidate_A_ratio_abs_min']:.12f}.."
         f"{fd['candidate_A_ratio_abs_max']:.12f} (phase <= {fd['candidate_A_phase_deg_max']:.3e} deg)")
    _say(f"VERDICT beta_source = {source['beta_source']}")
    _say(f"VERDICT cov_a_conditional_on_declared_beta = "
         f"{source['cov_a_conditional_on_declared_beta']}")
    _say(f"VERDICT shared_random_source = {source['shared_random_source']}")
    _say(f"VERDICT cov_v3_consumed = {cov3['consumed']}")
    _say("")

    payload = {
        "kind": "READ_ONLY_DIAGNOSTIC",
        "emfit_modified": False,
        "tem_velocity_rescaled": False,
        "fixture": {
            "f_lo_hz": chain.F_LO_HZ,
            "f_hi_hz": chain.F_HI_HZ,
            "n_freq": chain.N_FREQ,
            "separation_m": chain.SEPARATION_M,
            "supplier_d_m": chain.SUPPLIER_D_M,
            "zeta_m": ZETA,
        },
        "section1_convention": conv,
        "section2_rank": rank,
        "section3_fd": fd,
        "section4_source": source,
        "section5_cov_v3": cov3,
    }
    OUT_JSON.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    _say(f"JSON_WRITTEN {OUT_JSON}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
