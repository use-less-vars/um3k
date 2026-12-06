"""experiments/c12_betadir.py -- is the missing beta term a direction the declared covariance
cannot see, and what is ``cov_a_beta`` actually a covariance of?

READ-ONLY DIAGNOSTIC.  Nothing under ``emfit/`` is written, nothing under ``tests/`` is
imported, ``TEM_VELOCITY`` is never rescaled, and ``request_validation_verdict`` is never
passed.  The fixture is ``experiments/c12_chain.py``'s own construction, reused through
``c12_conv.py``'s ``_fixture()`` recipe; the measured ``dv3/dbeta`` used in section E is
read back from ``experiments/c12_conv.json`` rather than re-derived.

Five questions, five blocks:

  A  the null direction of ``J_A cov_a J_A^T`` against the real 2-vector of ``dv3/dbeta``;
  B  ``cov_a_data`` and ``cov_a_beta`` rebuilt separately, with their spectra and traces;
  C  what ``cov_product_G`` and ``amplitude_sensitivity`` are, quoted from the source;
  D  where the declared beta uncertainty is set, and whether the Monte Carlo truth
     perturbs beta;
  E  the magnitude of the beta term against the current per-bin prediction sigma.

Run: ``python3 experiments/c12_betadir.py``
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

import c12_chain as chain  # noqa: E402

from emfit.c12_inversion import (  # noqa: E402
    _real_action,
    amplitude_sensitivity,
    real_layout_matrix,
    split_record,
)

ROOT = _HERE.parents[1]
INV_SRC = ROOT / "emfit" / "c12_inversion.py"
SUP_SRC = ROOT / "emfit" / "gamma_supply.py"
NL_SRC = _HERE.with_name("c12_nonlinear.py")
CHAIN_SRC = _HERE.with_name("c12_chain.py")
CONV_JSON = _HERE.with_name("c12_conv.json")
OUT_JSON = _HERE.with_name("c12_betadir.json")

ZETA = 2.0 * chain.SEPARATION_M          # 24 mm, one separation past the far plane
D_M = float(chain.SUPPLIER_D_M)          # 10 mm, the supplier's
RANK_TOL = 1.0e-12                       # relative to the largest |lambda|
BINS_SHOWN = (0, 10, 20, 31)
ALIGN_YES_DEG = 1.0                      # every bin within 1 deg of the axis => aligned
ALIGN_PARTIAL_DEG = 45.0                 # median acute angle within 45 deg => partial


def _say(text: str = "") -> None:
    print(text, flush=True)


def _rule(title: str) -> None:
    _say("=" * 78)
    _say(title)
    _say("=" * 78)


# ---------------------------------------------------------------------------
# verbatim source quoting: located by content, printed with its real line number
# ---------------------------------------------------------------------------

def _lines(path):
    return path.read_text(encoding="utf-8").splitlines()


def _put(lines, needle, start=0, label=""):
    """Print the first line containing ``needle`` (from ``start``), with its number."""
    for index in range(int(start), len(lines)):
        if needle in lines[index]:
            _say(f"  {index + 1:4d}  {lines[index]}")
            return index
    _say(f"  ????  <<SOURCE ANCHOR MISSING: {label or needle}>>")
    return None


def _span(lines, first, last, label=""):
    """Print the contiguous span from the line holding ``first`` to the one holding ``last``."""
    begin = None
    for index in range(len(lines)):
        if first in lines[index]:
            begin = index
            break
    if begin is None:
        _say(f"  ????  <<SOURCE ANCHOR MISSING: {label or first}>>")
        return None, None
    end = None
    for index in range(begin, len(lines)):
        if last in lines[index]:
            end = index
            break
    if end is None:
        _say(f"  ????  <<SOURCE ANCHOR MISSING (end): {label or last}>>")
        return begin, None
    for index in range(begin, end + 1):
        _say(f"  {index + 1:4d}  {lines[index]}")
    return begin, end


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
    return freq, supply, record, split, cov_v


def _rank(values) -> int:
    values = np.asarray(values, dtype=float)
    top = float(np.max(np.abs(values)))
    if top == 0.0:
        return 0
    return int(np.count_nonzero(np.abs(values) > RANK_TOL * top))


def _angle_deg(first, second) -> float:
    """Unsigned angle in [0, 180] between two real vectors."""
    a = np.asarray(first, dtype=float)
    b = np.asarray(second, dtype=float)
    dot = float(a @ b) / (float(np.linalg.norm(a)) * float(np.linalg.norm(b)))
    return math.degrees(math.acos(max(-1.0, min(1.0, dot))))


def _stats(values):
    array = np.asarray(values, dtype=float)
    return {
        "min": float(np.min(array)),
        "max": float(np.max(array)),
        "median": float(np.median(array)),
        "mean": float(np.mean(array)),
    }


# ---------------------------------------------------------------------------
# A) the decisive number
# ---------------------------------------------------------------------------

def section_a(split) -> dict:
    _rule("A)  NULL DIRECTION OF J_A cov_a J_A^T  vs  THE BETA DIRECTION")
    _say("  convention (emfit/c12_inversion.py:121-132): multiplication by a complex w on a")
    _say("  (Re, Im) column is _real_action(w) = [[Re w, -Im w], [Im w, Re w]], so a complex")
    _say("  number w is carried as the real 2-vector (Re w, Im w).")
    _say("")
    _say("  C(k)     = J_A cov_a J_A^T, real 2x2, J_A = hstack([_real_action(forward),")
    _say("             _real_action(backward)])            [lines 646-651]")
    _say("  u_null   = unit eigenvector of C's SMALLER eigenvalue   (eigh, ascending)")
    _say("  zb(k)    = 1j*zeta*(a_minus*exp(1j*theta) - a_plus*exp(-1j*theta))   [dv3/dbeta]")
    _say("  bvec(k)  = (Re zb(k), Im zb(k)), normalised")
    _say("")

    cov_a = np.asarray(split.cov_a, dtype=float)
    beta = np.asarray(split.beta, dtype=float)
    theta = beta * ZETA
    forward = np.exp(-1j * theta)
    backward = np.exp(1j * theta)
    a_plus = np.asarray(split.a_plus, dtype=complex)
    a_minus = np.asarray(split.a_minus, dtype=complex)
    n = int(beta.size)

    angles = np.zeros(n)
    acutes = np.zeros(n)
    cosines = np.zeros(n)
    lam_max = np.zeros(n)
    lam_min = np.zeros(n)
    nulls = np.zeros((n, 2))
    bvecs = np.zeros((n, 2))
    rows = []

    for k in range(n):
        jacobian = np.hstack([_real_action(forward[k]), _real_action(backward[k])])
        cov_pred = jacobian @ cov_a[k] @ jacobian.T
        values, vectors = np.linalg.eigh(cov_pred)
        u_null = np.array(vectors[:, 0], dtype=float)
        zb = 1j * ZETA * (a_minus[k] * backward[k] - a_plus[k] * forward[k])
        bvec = np.array([zb.real, zb.imag], dtype=float)
        bvec = bvec / float(np.linalg.norm(bvec))
        dot = float(u_null @ bvec)
        angle = math.degrees(math.acos(max(-1.0, min(1.0, dot))))
        angles[k] = angle
        acutes[k] = min(angle, 180.0 - angle)
        cosines[k] = abs(dot)
        lam_min[k] = float(values[0])
        lam_max[k] = float(values[1])
        nulls[k] = u_null
        bvecs[k] = bvec
        rows.append(
            {
                "k": k,
                "angle_deg": angle,
                "acute_deg": float(acutes[k]),
                "abs_cos": float(cosines[k]),
                "u_null": u_null.tolist(),
                "bvec": bvec.tolist(),
                "lambda_max": float(values[1]),
                "lambda_min": float(values[0]),
                "zb": [float(zb.real), float(zb.imag)],
            }
        )

    _say("  PER BIN")
    _say("    k    angle(u_null, bvec) deg    |cos|          |zb|        sqrt(lambda_max)"
         "     sqrt(lambda_min)")
    _say("  " + "-" * 104)
    for k in range(n):
        _say(f"  {k:3d}   {angles[k]:+20.12f}   {cosines[k]:.6e}   "
             f"{float(np.linalg.norm([rows[k]['zb'][0], rows[k]['zb'][1]])):.6e}   "
             f"{math.sqrt(lam_max[k]):.6e}   {math.sqrt(max(lam_min[k], 0.0)):.6e}")
    _say("")

    angle_stats = _stats(angles)
    acute_stats = _stats(acutes)
    cosine_stats = _stats(cosines)
    _say(f"  ANGLE  min {angle_stats['min']:+.12f}  max {angle_stats['max']:+.12f}  "
         f"median {angle_stats['median']:+.12f}  deg")
    _say(f"  ACUTE  min {acute_stats['min']:.12f}  max {acute_stats['max']:.12f}  "
         f"median {acute_stats['median']:.12f}  deg   (= min(angle, 180-angle))")
    _say(f"  |cos|  min {cosine_stats['min']:.6e}  max {cosine_stats['max']:.6e}  "
         f"median {cosine_stats['median']:.6e}")
    _say("  AT BINS " + ", ".join(f"{k}" for k in BINS_SHOWN))
    for k in BINS_SHOWN:
        _say(f"    bin {k:2d}  angle {angles[k]:+.12f} deg   acute {acutes[k]:.12f} deg   "
             f"|cos| {cosines[k]:.6e}    sqrt(lam_max) {math.sqrt(lam_max[k]):.6e}")
    _say("")
    if acute_stats["max"] <= ALIGN_YES_DEG:
        aligned = "yes"
    elif acute_stats["median"] <= ALIGN_PARTIAL_DEG:
        aligned = "partial"
    else:
        aligned = "no"
    _say(f"  THRESHOLDS: aligned = every bin within {ALIGN_YES_DEG!r} deg of the axis;")
    _say(f"              partial = median acute angle within {ALIGN_PARTIAL_DEG!r} deg.")
    _say(f"  STATE: the null direction of the current covariance is "
         f"{'ALIGNED' if aligned == 'yes' else ('PARTIALLY aligned' if aligned == 'partial' else 'NOT aligned')}"
         f" with the direction the missing beta term would")
    _say(f"  excite (median acute angle {acute_stats['median']:.12f} deg, median |cos| "
         f"{cosine_stats['median']:.6e}).")
    _say("")

    return {
        "definition": "angle between the smallest-eigenvalue eigenvector of J_A cov_a J_A^T "
                      "and the normalised real 2-vector (Re zb, Im zb) of dv3/dbeta",
        "angle_deg": angle_stats,
        "acute_deg": acute_stats,
        "abs_cos": cosine_stats,
        "angle_deg_at_bins": {int(k): float(angles[k]) for k in BINS_SHOWN},
        "abs_cos_at_bins": {int(k): float(cosines[k]) for k in BINS_SHOWN},
        "alignment": aligned,
        "thresholds_deg": {"aligned": ALIGN_YES_DEG, "partial": ALIGN_PARTIAL_DEG},
        "bins": rows,
    }


# ---------------------------------------------------------------------------
# B) decompose cov_a
# ---------------------------------------------------------------------------

def section_b(supply, split, cov_v) -> dict:
    _rule("B)  cov_a DECOMPOSED: cov_a_data AND cov_a_beta, REBUILT FROM LINES 519-538")
    _say("  rebuilt here from the module's own helpers (real_layout_matrix,")
    _say("  amplitude_sensitivity) and then checked against split.cov_a_data /")
    _say("  split.cov_a_beta so the rebuild cannot silently drift from the code.")
    _say("")

    cov_a = np.asarray(split.cov_a, dtype=float)
    d = float(split.separation_m)
    d_m = D_M
    product_covariance = np.asarray(supply.cov_product_G, dtype=float)
    supply_freq = np.asarray(supply.freq_hz, dtype=float)
    split_freq = np.asarray(split.freq_hz, dtype=float)
    a_plus = np.asarray(split.a_plus, dtype=complex)
    a_minus = np.asarray(split.a_minus, dtype=complex)
    beta = np.asarray(split.beta, dtype=float)
    n = int(beta.size)

    data = np.zeros((n, 4, 4))
    betaterm = np.zeros((n, 4, 4))
    block_rank = np.zeros(n, dtype=int)
    block_shape = None
    for k in range(n):
        x_k = float(beta[k]) * d
        matrix = real_layout_matrix(x_k)
        inverse = np.linalg.inv(matrix)
        a_vector = np.array([a_plus[k].real, a_plus[k].imag, a_minus[k].real,
                             a_minus[k].imag], dtype=float)
        data[k] = inverse @ np.asarray(cov_v, dtype=float)[k] @ inverse.T
        sensitivity = amplitude_sensitivity(x_k, d, d_m, a_vector)
        matches = np.flatnonzero(supply_freq == float(split_freq[k]))
        supplied = int(matches[0])
        block = product_covariance[
            2 * supplied:2 * supplied + 2, 2 * supplied:2 * supplied + 2
        ]
        block_shape = block.shape
        block_rank[k] = _rank(np.linalg.eigvalsh(block))
        betaterm[k] = sensitivity @ block @ sensitivity.T

    drift_data = float(np.max(np.abs(data - np.asarray(split.cov_a_data, dtype=float))))
    drift_beta = float(np.max(np.abs(betaterm - np.asarray(split.cov_a_beta, dtype=float))))
    drift_total = float(np.max(np.abs(data + betaterm - cov_a)))
    scale = float(np.max(np.abs(cov_a)))
    _say(f"  REBUILD vs CODE   max|cov_a_data - split.cov_a_data|   {drift_data:.6e}"
         f"   (relative to max|cov_a| {drift_data / scale:.6e})")
    _say(f"                    max|cov_a_beta - split.cov_a_beta|   {drift_beta:.6e}"
         f"   (relative {drift_beta / scale:.6e})")
    _say(f"                    max|cov_a_data + cov_a_beta - cov_a| {drift_total:.6e}"
         f"   (relative {drift_total / scale:.6e})")
    _say(f"  the declared 2x2 block read at line 533-536 has shape {block_shape} and rank "
         f"{int(block_rank.min())}..{int(block_rank.max())}")
    _say("")

    lam_data = np.zeros((n, 4))
    lam_beta = np.zeros((n, 4))
    tr_data = np.zeros(n)
    tr_beta = np.zeros(n)
    tr_all = np.zeros(n)
    rank_data = np.zeros(n, dtype=int)
    rank_beta = np.zeros(n, dtype=int)
    top_data = np.zeros((n, 4))
    top_beta = np.zeros((n, 4))
    princ_angle = np.zeros(n)
    rows = []

    for k in range(n):
        lam_data[k] = np.sort(np.linalg.eigvalsh(data[k]))[::-1]
        lam_beta[k] = np.sort(np.linalg.eigvalsh(betaterm[k]))[::-1]
        tr_data[k] = float(np.trace(data[k]))
        tr_beta[k] = float(np.trace(betaterm[k]))
        tr_all[k] = float(np.trace(cov_a[k]))
        rank_data[k] = _rank(lam_data[k])
        rank_beta[k] = _rank(lam_beta[k])
        values_d, vectors_d = np.linalg.eigh(data[k])
        values_b, vectors_b = np.linalg.eigh(betaterm[k])
        top_data[k] = vectors_d[:, -1]
        top_beta[k] = vectors_b[:, -1]
        princ_angle[k] = _angle_deg(top_data[k], top_beta[k])
        rows.append(
            {
                "k": k,
                "cov_a_data_eigenvalues": lam_data[k].tolist(),
                "cov_a_data_rank": int(rank_data[k]),
                "cov_a_data_trace": tr_data[k],
                "cov_a_data_trace_fraction": tr_data[k] / tr_all[k],
                "cov_a_beta_eigenvalues": lam_beta[k].tolist(),
                "cov_a_beta_rank": int(rank_beta[k]),
                "cov_a_beta_trace": tr_beta[k],
                "cov_a_beta_trace_fraction": tr_beta[k] / tr_all[k],
                "trace_cov_a": tr_all[k],
                "principal_vector_angle_deg": float(princ_angle[k]),
                "block_rank": int(block_rank[k]),
            }
        )

    _say("  EVERY BIN, BOTH COMPONENTS  (rank tol: |lambda| > 1e-12 * lambda_max of that "
         "component)")
    _say("    k  component   lambda_1        lambda_2        lambda_3        lambda_4"
         "        rank  trace        trace/trace(cov_a)")
    _say("  " + "-" * 122)
    for k in range(n):
        for label, lam, rank, trace, frac in (
            ("data", lam_data[k], rank_data[k], tr_data[k], tr_data[k] / tr_all[k]),
            ("beta", lam_beta[k], rank_beta[k], tr_beta[k], tr_beta[k] / tr_all[k]),
        ):
            _say(f"  {k:3d}  {label:9s}  {lam[0]:.6e}  {lam[1]:.6e}  {lam[2]:.6e}  "
                 f"{lam[3]:.6e}   {rank}    {trace:.6e}   {frac:.6e}")
    _say("")

    frac = tr_data / tr_all
    _say(f"  cov_a_data NONZERO: {bool(np.max(np.abs(data)) > 0.0)}"
         f"   max|cov_a_data| = {float(np.max(np.abs(data))):.6e}")
    _say(f"  cov_a_data rank over all bins:  min {int(rank_data.min())}  "
         f"max {int(rank_data.max())}")
    _say(f"  cov_a_beta rank over all bins:  min {int(rank_beta.min())}  "
         f"max {int(rank_beta.max())}")
    _say(f"  trace(cov_a_data)/trace(cov_a): min {float(frac.min()):.6e}  "
         f"max {float(frac.max()):.6e}  median {float(np.median(frac)):.6e}")
    _say(f"  trace(cov_a_beta)/trace(cov_a): min {float((1 - frac).min()):.6e}  "
         f"max {float((1 - frac).max()):.6e}  median {float(np.median(1 - frac)):.6e}")
    _say(f"  ANGLE between the two principal 4-eigenvectors: min "
         f"{float(princ_angle.min()):.9f}  max {float(princ_angle.max()):.9f}  "
         f"median {float(np.median(princ_angle)):.9f}  deg")
    _say("")
    if int(rank_data.min()) == 1 and int(rank_data.max()) == 1:
        _say("  BOTH components are rank 1, so the SUM being rank 1 is consistent with two")
        _say("  aligned rank-1 terms; the angle above is the alignment.")
    else:
        _say("  cov_a_beta IS rank 1 at every bin, but cov_a_data is NOT: it is rank "
             f"{int(rank_data.min())}..{int(rank_data.max())} (algebraically full rank 4,")
        _say("  with its full four-eigenvalue spectrum printed above).  The SUM cov_a is rank 1")
        _say(f"  only because cov_a_data contributes a trace fraction of "
             f"{float(np.median(frac)):.3e} of the total, i.e. its four")
        _say("  eigenvalues fall below the 1e-12 relative rank tolerance -- not because it is")
        _say("  rank 1 or because it shares the beta term's direction.")
    _say("")
    _say(f"  AT BINS {', '.join(str(k) for k in BINS_SHOWN)}: principal-vector angle "
         + ", ".join(f"bin {k} {princ_angle[k]:.9f} deg" for k in BINS_SHOWN))
    _say("")

    return {
        "rebuilt_from": "emfit/c12_inversion.py:519-538",
        "rebuild_max_abs_drift": {
            "cov_a_data": drift_data,
            "cov_a_beta": drift_beta,
            "sum_vs_cov_a": drift_total,
        },
        "declared_block_shape": list(block_shape) if block_shape else None,
        "declared_block_rank": [int(block_rank.min()), int(block_rank.max())],
        "cov_a_data_nonzero": bool(np.max(np.abs(data)) > 0.0),
        "cov_a_data_rank": [int(rank_data.min()), int(rank_data.max())],
        "cov_a_beta_rank": [int(rank_beta.min()), int(rank_beta.max())],
        "cov_a_data_trace_fraction": _stats(frac),
        "principal_vector_angle_deg": _stats(princ_angle),
        "principal_vector_angle_deg_at_bins": {int(k): float(princ_angle[k]) for k in BINS_SHOWN},
        "bins": rows,
    }


# ---------------------------------------------------------------------------
# C) what cov_a_beta actually is
# ---------------------------------------------------------------------------

def section_c() -> dict:
    _rule("C)  WHAT cov_a_beta ACTUALLY IS -- verbatim source")
    inv = _lines(INV_SRC)
    sup = _lines(SUP_SRC)

    _say("C1  THE DECLARED PRODUCT COVARIANCE  emfit/gamma_supply.py")
    _span(sup, "def cov_product_g(", "cov[1::2, 1::2] = odd_block", "cov_product_g")
    _say("  => NAME: cov_product_G on the supply; SHAPE: (2n, 2n) = (64, 64) here; it is the")
    _say("     covariance of the INTERLEAVED PRODUCT VECTOR x, whose ODD components are")
    _say("     x[2k+1] = Im G[k] = beta[k] * d_m (enforced exactly, next quote).  The even")
    _say("     components are structurally zero, so the only nonzero block is the odd one.")
    _say("")
    _say("  Im G == beta*d_m, enforced by the real constructor:")
    _put(sup, "if not np.array_equal(big_g[1::2], beta * d):")
    _say("")
    _say("  THE SCALAR u = beta*d_m, and the three terms summed into the odd block:")
    _put(sup, "    u = b * d")
    _put(sup, "    outer = np.outer(u, u)")
    _put(sup, "    odd_block = thickness + model_class + discretisation")
    _say("  => the local name ``d`` at line 384 IS ``d_m`` (bound from the d_m argument), so")
    _say("     u = beta*d_m: the PHASE ACCUMULATED PER PERIOD, and the odd block is u u^T")
    _say("     times a scalar kernel, i.e. the rank-1 covariance of that one scalar.")
    _say("")

    _say("C2  THE SENSITIVITY  emfit/c12_inversion.py: amplitude_sensitivity")
    _span(inv, "def amplitude_sensitivity(", "    return sensitivity", "amplitude_sensitivity")
    _say("  => it differentiates (Re A+, Im A+, Re A-, Im A-) with respect to the TWO")
    _say("     components of G.  Column 0 (w.r.t. Re G) is exactly zero; column 1 is")
    _say("     -M^-1 (d/d_m)(dM/dx) A, i.e. dA/dIm G with Im G = beta d_m.")
    _say("")

    _say("C3  THE CHAIN FROM DECLARATION TO cov_a_beta  emfit/c12_inversion.py")
    _put(inv, "    beta = np.asarray(supply.beta, dtype=float)[bin_index]")
    _put(inv, "    x = beta * d")
    _put(inv, "    d_m = float(supply.d_m)")
    _put(inv, "    product_covariance = np.asarray(supply.cov_product_G, dtype=float)")
    _put(inv, "        cov_a_data[k] = inverse @ data_covariance[k] @ inverse.T")
    _put(inv, "        sensitivity = amplitude_sensitivity(x_k, d, d_m, a_vector)")
    _span(inv, "        supplied = int(bin_index[k])",
          "        cov_a_beta[k] = sensitivity @ block @ sensitivity.T", "block")
    _put(inv, "        cov_a_beta[k] = sensitivity @ block @ sensitivity.T")
    _put(inv, "        cov_a[k] = cov_a_data[k] + cov_a_beta[k]")
    _say("")
    _say("  => cov_a_beta[k] = S B S^T with S = S[:, 1][:, None] * 1 (column 0 is exactly")
    _say("     zero) and B a 2x2 whose only nonzero entry is the scalar variance of u.")
    _say("     Because dx/dbeta = d and dx/dIm G = d/d_m, S[:, 1] = d_m * (dA/dbeta): the")
    _say("     rank-1 direction of cov_a_beta IS the direction of dA/dbeta.")
    _say("")
    return {
        "cov_product_G_name": "supply.cov_product_G, (2n, 2n) = (64, 64) here",
        "cov_product_G_is_covariance_of": "the interleaved product vector x = (Re G, Im G) "
                                          "per bin; only the odd block Im G = beta*d_m is "
                                          "nonzero",
        "scalar_u": "u = beta*d_m (phase accumulated per period), emfit/gamma_supply.py:384",
        "amplitude_sensitivity_definition": "4x2 real S, S[:,0] = -M^-1 (dM/dReG) A = 0 "
                                            "exactly, S[:,1] = -M^-1 (d/d_m)(dM/dx) A",
        "cov_a_beta_form": "S @ block @ S.T with a single scalar u per bin => "
                           "dA/du Var(u) dA/du^T",
        "cov_a_beta_is_single_scalar_u": True,
        "rank1_direction_equals_dA_dbeta": True,
    }


# ---------------------------------------------------------------------------
# D) the declared beta uncertainty and what the Monte Carlo truth does with it
# ---------------------------------------------------------------------------

def section_d(supply) -> dict:
    _rule("D)  THE DECLARED BETA UNCERTAINTY, AND WHETHER THE TRUTH PERTURBS beta")
    nl = _lines(NL_SRC)
    cn = _lines(CHAIN_SRC)

    _say("D1  WHERE THE DECLARATION IS SET")
    _say("  experiments/c12_chain.py (the fixture's declared relative uncertainties):")
    _put(cn, "SIGMA_D_REL = 1.0e-3")
    _put(cn, "SIGMA_REL_DISC = 1.0e-4")
    _put(cn, "SIGMA_REL_CLASS = 1.0e-2")
    _put(cn, "CORR_LEN_HZ = 0.25 * (F_HI_HZ - F_LO_HZ)")
    _say("  experiments/c12_nonlinear.py (the same three, re-declared for this experiment):")
    _put(nl, "SIGMA_D_REL = chain.SIGMA_D_REL")
    _put(nl, "SIGMA_REL_DISC = chain.SIGMA_REL_DISC")
    _put(nl, "SIGMA_REL_CLASS = chain.SIGMA_REL_CLASS")
    _put(nl, "CORR_LEN_HZ = chain.CORR_LEN_HZ")
    _say("")

    _say("D2  THE PRE-REGISTERED STATEMENT OF WHAT THE TRUTH DOES")
    _put(nl, "1. The declared beta uncertainty lives in the odd rows of the supply's")
    _put(nl, "   supplier's 1 percent class term dominating).  ONE Cholesky of that block at start-up")
    _put(nl, "   ``beta_true = (beta * d_m + eps) / d_m``.")
    _put(nl, "3. The estimator sees the DECLARED beta")
    _put(nl, "   ``beta_true``; the estimator did not.")
    _say("")

    _say("D3  THE CODE: the drawn block, then the whole trial")
    _put(nl, "    odd_block = np.asarray(declared_supply.cov_product_G, dtype=float)[1::2, 1::2]")
    _span(nl, "        chol = np.linalg.cholesky(odd_block)",
          "        chol = np.linalg.cholesky(odd_block + jitter * np.eye(odd_block.shape[0]))",
          "cholesky")
    _say("")
    _span(nl, "def _trial(", "    return interleaved, np.asarray(prediction.cov_predicted, dtype=float)",
          "_trial")
    _say("")
    _say("D4  THE TWO v3 BUILDERS, NAMED")
    _put(nl, "    trace = _trace_at(freq, beta_true)", label="truth trace (estimation rows)")
    _put(nl, "    third_truth = _phasor_at(freq, ZETA_M, beta_true)",
         label="truth v3")
    _put(nl, "    split = split_record(record, supply_declared, cov_v=cov_v)",
         label="estimator split, DECLARED beta")
    _put(nl, "    prediction = predict_third_plane(split, chain._carrier(record, third_truth), ZETA_M)",
         label="predicted v3")
    _say("  and the phasor builder both sides use:")
    _span(nl, "def _phasor_at(", "    return A_PLUS * np.exp(-1j * theta) + A_MINUS * np.exp(1j * theta)",
          "_phasor_at")
    _say("  => the TRUTH v3 is evaluated at beta_true; the PREDICTED v3 is evaluated at the")
    _say("     DECLARED beta carried on the split.  A_PLUS and A_MINUS are module constants")
    _say("     on both sides, and _trial draws no additive noise, so in that Monte Carlo the")
    _say("     ONLY error source is beta: the amplitudes do not move at all.")
    _say("")

    odd_block = np.asarray(supply.cov_product_G, dtype=float)[1::2, 1::2]
    beta = np.asarray(supply.beta, dtype=float)
    sigma_u = np.sqrt(np.diag(odd_block))
    sigma_beta = sigma_u / D_M
    relative = sigma_beta / beta
    analytic = math.sqrt(chain.SIGMA_D_REL ** 2 + chain.SIGMA_REL_CLASS ** 2
                         + chain.SIGMA_REL_DISC ** 2)
    _say("D5  THE NUMBERS")
    _say(f"  sqrt(sigma_d_rel^2 + sigma_rel_class^2 + sigma_rel_disc^2) = "
         f"sqrt({chain.SIGMA_D_REL!r}^2 + {chain.SIGMA_REL_CLASS!r}^2 + "
         f"{chain.SIGMA_REL_DISC!r}^2) = {analytic!r}")
    _say("  that is sigma_u/u, and since u = beta*d_m with d_m a declared constant it is")
    _say("  also sigma_beta/beta: the odd block is u u^T times a scalar kernel, so the")
    _say("  relative uncertainty is the same at every bin.")
    _say(f"  MEASURED sigma_beta/beta from diag(cov_product_G[1::2, 1::2]): min "
         f"{float(relative.min()):.12e}  max {float(relative.max()):.12e}  "
         f"median {float(np.median(relative)):.12e}")
    _say(f"  sigma_beta per bin: min {float(sigma_beta.min()):.12e}  max "
         f"{float(sigma_beta.max()):.12e}  1/m   (bin 0 {float(sigma_beta[0]):.12e})")
    _say(f"  beta per bin:       min {float(beta.min()):.12e}  max "
         f"{float(beta.max()):.12e}  1/m")
    _say(f"  agreement analytic vs measured relative: "
         f"{float(np.max(np.abs(relative - analytic))):.3e}")
    _say("")
    return {
        "declaration_sites": {
            "experiments/c12_chain.py": ["SIGMA_D_REL = 1.0e-3",
                                         "SIGMA_REL_DISC = 1.0e-4",
                                         "SIGMA_REL_CLASS = 1.0e-2",
                                         "CORR_LEN_HZ = 0.25 * (F_HI_HZ - F_LO_HZ)"],
            "experiments/c12_nonlinear.py": ["SIGMA_D_REL = chain.SIGMA_D_REL",
                                             "SIGMA_REL_DISC = chain.SIGMA_REL_DISC",
                                             "SIGMA_REL_CLASS = chain.SIGMA_REL_CLASS",
                                             "CORR_LEN_HZ = chain.CORR_LEN_HZ"],
        },
        "beta_perturbed_in_mc_truth": True,
        "beta_perturbed_evidence": "c12_nonlinear.py _trial: beta_true = (beta_declared * "
                                   "SUPPLIER_D_M + draw) / SUPPLIER_D_M, truth rows and "
                                   "truth v3 built at beta_true, split built with "
                                   "supply_declared",
        "amplitude_perturbed_in_mc_truth": False,
        "additive_noise_in_mc_trial": False,
        "truth_v3_beta": "beta_true",
        "predicted_v3_beta": "declared beta (split.beta)",
        "sigma_relation": "sigma_u/u = sqrt(sigma_d_rel^2 + sigma_rel_class^2 + "
                          "sigma_rel_disc^2) = sigma_beta/beta, because the odd block is "
                          "outer(u,u) times a scalar kernel with u = beta*d_m",
        "sigma_beta_over_beta_analytic": analytic,
        "sigma_beta_over_beta": _stats(relative),
        "sigma_beta_per_m": _stats(sigma_beta),
        "sigma_beta_per_m_at_bins": {int(k): float(sigma_beta[k]) for k in BINS_SHOWN},
    }


# ---------------------------------------------------------------------------
# E) scale sanity check
# ---------------------------------------------------------------------------

def section_e(split, sigma_beta) -> dict:
    _rule("E)  MAGNITUDE: |dv3/dbeta * sigma_beta| AGAINST THE CURRENT PREDICTION sigma")
    if not CONV_JSON.exists():
        _say(f"  CONV_JSON_MISSING  {CONV_JSON}")
        return {"available": False, "path": CONV_JSON.name}
    payload = json.loads(CONV_JSON.read_text(encoding="utf-8"))
    conv_bins = payload["section3_fd"]["bins"]

    cov_a = np.asarray(split.cov_a, dtype=float)
    beta = np.asarray(split.beta, dtype=float)
    theta = beta * ZETA
    forward = np.exp(-1j * theta)
    backward = np.exp(1j * theta)
    n = int(beta.size)

    _say(f"  dv3/dbeta read back from {CONV_JSON.name} (section3_fd.bins[k].dv3_dbeta_fd,")
    _say("  the 1e-7 finite-difference column, no re-derivation).")
    _say("  sigma_current(k) = sqrt(larger eigenvalue of J_A cov_a J_A^T).")
    _say("")

    betaterm = np.zeros(n)
    current = np.zeros(n)
    ratio = np.zeros(n)
    rows = []
    for k in range(n):
        fd = np.array(conv_bins[k]["dv3_dbeta_fd"], dtype=float)
        derivative = complex(float(fd[0]), float(fd[1]))
        betaterm[k] = abs(derivative * float(sigma_beta[k]))
        jacobian = np.hstack([_real_action(forward[k]), _real_action(backward[k])])
        values = np.linalg.eigvalsh(jacobian @ cov_a[k] @ jacobian.T)
        current[k] = math.sqrt(float(values[1]))
        ratio[k] = betaterm[k] / current[k]
        rows.append(
            {
                "k": k,
                "dv3_dbeta": [float(derivative.real), float(derivative.imag)],
                "sigma_beta": float(sigma_beta[k]),
                "beta_term": float(betaterm[k]),
                "current_sigma": float(current[k]),
                "ratio": float(ratio[k]),
            }
        )

    _say("    k    |dv3/dbeta * sigma_beta|    sqrt(lam_max J_A cov_a J_A^T)    ratio")
    _say("  " + "-" * 78)
    for k in range(n):
        _say(f"  {k:3d}   {betaterm[k]:.12e}            {current[k]:.12e}         "
             f"{ratio[k]:.9f}")
    _say("")
    stats = _stats(ratio)
    _say(f"  RATIO min {stats['min']:.9f}  max {stats['max']:.9f}  "
         f"median {stats['median']:.9f}  mean {stats['mean']:.9f}")
    _say(f"  AT BINS {', '.join(str(k) for k in BINS_SHOWN)}: "
         + ", ".join(f"bin {k} {ratio[k]:.6f}" for k in BINS_SHOWN))
    _say("  (scale sanity check only: nothing is fitted.)")
    _say("")
    return {
        "available": True,
        "source": CONV_JSON.name,
        "source_key": "section3_fd.bins[k].dv3_dbeta_fd",
        "ratio": stats,
        "ratio_at_bins": {int(k): float(ratio[k]) for k in BINS_SHOWN},
        "bins": rows,
    }


# ---------------------------------------------------------------------------

def main() -> int:
    _say("c12_betadir.py -- READ-ONLY DIAGNOSTIC; emfit/ unmodified; TEM_VELOCITY not rescaled")
    _say(f"fixture: F_LO {chain.F_LO_HZ!r} Hz, F_HI {chain.F_HI_HZ!r} Hz, N {chain.N_FREQ}, "
         f"d {chain.SEPARATION_M!r} m, d_m {chain.SUPPLIER_D_M!r} m, zeta {ZETA!r} m")
    _say("")

    freq, supply, record, split, cov_v = _fixture()

    block_a = section_a(split)
    block_b = section_b(supply, split, cov_v)
    block_c = section_c()
    block_d = section_d(supply)
    odd_block = np.asarray(supply.cov_product_G, dtype=float)[1::2, 1::2]
    sigma_beta = np.sqrt(np.diag(odd_block)) / D_M
    block_e = section_e(split, sigma_beta)

    _rule("VERDICT")
    _say(f"VERDICT null_dir_vs_beta_dir_angle_deg = "
         f"{block_a['angle_deg']['min']:.12f}..{block_a['angle_deg']['max']:.12f}, "
         f"median {block_a['angle_deg']['median']:.12f}")
    _say(f"VERDICT null_dir_vs_beta_dir_acute_deg = "
         f"{block_a['acute_deg']['min']:.12f}..{block_a['acute_deg']['max']:.12f}, "
         f"median {block_a['acute_deg']['median']:.12f}")
    _say(f"VERDICT null_dir_vs_beta_dir_abs_cos = "
         f"{block_a['abs_cos']['min']:.6e}..{block_a['abs_cos']['max']:.6e}, "
         f"median {block_a['abs_cos']['median']:.6e}")
    _say(f"VERDICT null_aligned_with_beta = {block_a['alignment']}")
    _say(f"VERDICT cov_a_data_rank = {block_b['cov_a_data_rank'][0]}.."
         f"{block_b['cov_a_data_rank'][1]} (cov_a_beta rank "
         f"{block_b['cov_a_beta_rank'][0]}..{block_b['cov_a_beta_rank'][1]})")
    _say(f"VERDICT cov_a_data_trace_fraction = {block_b['cov_a_data_trace_fraction']['min']:.6e}"
         f"..{block_b['cov_a_data_trace_fraction']['max']:.6e}, median "
         f"{block_b['cov_a_data_trace_fraction']['median']:.6e}")
    _say(f"VERDICT beta_perturbed_in_mc_truth = "
         f"{'yes' if block_d['beta_perturbed_in_mc_truth'] else 'no'}")
    _say(f"VERDICT sigma_beta_over_beta = "
         f"{block_d['sigma_beta_over_beta']['min']:.12e}.."
         f"{block_d['sigma_beta_over_beta']['max']:.12e} "
         f"(median {block_d['sigma_beta_over_beta']['median']:.12e})")
    if block_e.get("available"):
        _say(f"VERDICT beta_term_over_current_sigma = {block_e['ratio']['min']:.9f}.."
             f"{block_e['ratio']['max']:.9f}, median {block_e['ratio']['median']:.9f}")
    else:
        _say("VERDICT beta_term_over_current_sigma = UNAVAILABLE (c12_conv.json missing)")
    _say(f"VERDICT cov_a_beta_is_single_scalar_u = "
         f"{'yes' if block_c['cov_a_beta_is_single_scalar_u'] else 'no'}")
    _say("")

    payload = {
        "kind": "READ_ONLY_DIAGNOSTIC",
        "emfit_modified": False,
        "tem_velocity_rescaled": False,
        "request_validation_verdict_passed": False,
        "fixture": {
            "f_lo_hz": chain.F_LO_HZ,
            "f_hi_hz": chain.F_HI_HZ,
            "n_freq": chain.N_FREQ,
            "separation_m": chain.SEPARATION_M,
            "supplier_d_m": chain.SUPPLIER_D_M,
            "zeta_m": ZETA,
        },
        "section_a_null_direction": block_a,
        "section_b_decomposition": block_b,
        "section_c_what_cov_a_beta_is": block_c,
        "section_d_declared_beta_uncertainty": block_d,
        "section_e_magnitude": block_e,
    }
    OUT_JSON.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    _say(f"JSON_WRITTEN {OUT_JSON}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
