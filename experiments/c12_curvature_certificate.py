"""experiments/c12_curvature_certificate.py -- which exponent the curvature moments carry.

WHAT THIS FILE IS
-----------------
``emfit/c12_inversion.py:944-952`` adds a declared-curvature block to ``cov_error``:

    2.0 * s**4 * outer(b_k, b_k)
  + 3.0 * s**3 * (outer(a_error, c_k) + outer(c_k, a_error))   # the reviewed ruling
  + 15.0 * s**6 * outer(c_k, c_k)

with ``a_error`` the module's own first-order error sensitivity, ``b_k = second`` and
``c_k = third`` the Taylor coefficients of the error map ``e(u)`` (the caller's cubic fit:
``second = e''/2``, ``third = e'''/6``) and ``s = curvature.sigma_u``.

The point at issue is ONE exponent: the cross term.  With ``u ~ N(0, s**2)`` and
``e(u) = (de/du) u + b u**2 + c u**3``:

    E[e]        = b s**2                          (odd moments vanish)
    Var[e]      = (de/du)(de/du)^T s**2 + 2 b b^T s**4 + 15 c c^T s**6
                  + 6 s**4 sym( (de/du) c^T )

So in u-derivative units the cross term is ``6 s**4 sym(A c^T)`` with ``A = de/du``.  But
``a_error`` is NOT ``A``: by construction ``emfit/c12_inversion.py:930-936`` it already
carries one factor of ``s`` (``a_error ~ s * de/du``), because ``outer(a_error, a_error)``
is used as the ``s**2 A A^T`` term.  Substituting ``a_error = s * A`` turns the same
physical term into ``6 s**3 sym(a_error c^T) = 3 s**3 (outer(a_error, c) + outer(c,
a_error))``.  The code WROTE ``s**4`` there, i.e. it was short by exactly one factor of
``s`` (``2`` and ``15`` were right); a review ruling then changed that one line to
``s**3``.  This file certifies that convention and still computes BOTH exponents, so the
difference the ruling removes stays on the record as numbers.

This file certifies that reading four ways, and never prints a verdict token:

  L1  SYNTHETIC.  A cubic with known ``A, b, c``, integrated with 20-node Gauss-Hermite
      against the closed forms above, at ``s = sigma_u`` and again at ``s = 1``.
  L2  FIXTURE.  The real fixture of ``experiments/c12_nonlinear.py:706-722``: finite
      differences of ``_production_err_at`` in ``u`` reproduce ``2 * second`` and
      ``6 * third`` and their log2 convergence slopes.
  L3  INDEPENDENCE.  ``a_error`` is REBUILT here from the public fields of the split and
      of the declared systematic (copying the ``930-936`` formula), and compared with a
      5-point stencil of ``_production_err_at`` in ``u``.  If the rebuilt object is the
      ``s``-scaled derivative, the one-factor argument above is not an assumption.
  L4  END TO END.  ``cov_error`` with and without ``curvature=`` differ by exactly the
      code block; that difference is compared with the quadrature variance of the REAL
      error map over ``u = s z``, in both exponents.

Nothing on disk is written and no existing file is touched.  Deterministic: no RNG.

IMPORTABLE MACHINERY
--------------------
``main()`` is only the report; importing this module has no side effects and gives:

    build_fixture()                     the real fixture of ``c12_nonlinear.py``
    forward_err(fix, u)                 the per-bin error map ``e(u)``
    moment_variance(sigma_u, ...)        20-node Gauss-Hermite moments ``(var, mean, ...)``
    curvature_block(a, b, c, s, exp=3)  the declared-curvature block, exponent as given
    closed_form_variance(a, b, c, s)    ``a a^T`` + :func:`curvature_block`

so ``tests/test_c12_curvature_certification.py`` can pin the convention without
scraping this file's stdout.

HOW TO RUN
----------
    PYTHONDONTWRITEBYTECODE=1 python -B experiments/c12_curvature_certificate.py
"""

from __future__ import annotations

import math
import pathlib
import sys
from typing import NamedTuple

import numpy as np

_HERE = pathlib.Path(__file__).resolve()
for _path in (str(_HERE.parent), str(_HERE.parents[1])):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import c12_chain as chain  # noqa: E402  the fixture, reused verbatim
import c12_nonlinear as nl  # noqa: E402  _production_err_at / _trace_at / _phasor_at, reused
from emfit.c12_inversion import (  # noqa: E402
    _real_action,
    DeclaredCurvature,
    DeclaredSystematic,
    amplitude_sensitivity,
    predict_third_plane,
    split_record,
)

N_FREQ = chain.N_FREQ
ZETA_M = chain.ZETA_M
SIGMA_D_REL = chain.SIGMA_D_REL
SIGMA_REL_CLASS = chain.SIGMA_REL_CLASS
SIGMA_REL_DISC = chain.SIGMA_REL_DISC

S_U = math.sqrt(SIGMA_D_REL ** 2 + SIGMA_REL_CLASS ** 2 + SIGMA_REL_DISC ** 2)

NODE_COUNT = 20              # 20-node Gauss-Hermite integrates u^39 exactly; u^6 needs 4
LINEAR = np.array([1.0, 0.4])       # de/du at u = 0   (a, in u-derivative units)
QUADRATIC = np.array([0.6, -0.3])   # e''/2
CUBIC = np.array([0.25, 0.1])       # e'''/6
FD_STEPS = (3, 6, 12, 24)           # FD step in units of s: h = s / k
STENCIL_K = 6                       # h = s / 6 for the 5-point derivative in L3


# --------------------------------------------------------------------------- helpers


def _nodes(count=NODE_COUNT):
    """Probabilists' Gauss-Hermite nodes/weights, normalised so ``sum(w) == 1``."""
    nodes, weights = np.polynomial.hermite_e.hermegauss(count)
    return nodes, weights / weights.sum()


def _frob(mat):
    return float(np.linalg.norm(np.asarray(mat, dtype=float)))


def _max_abs(mat):
    return float(np.abs(np.asarray(mat, dtype=float)).max())


def _rel_error(candidate, reference):
    """max|candidate - reference| over max|reference|."""
    reference = np.asarray(reference, dtype=float)
    return _max_abs(np.asarray(candidate, dtype=float) - reference) / _max_abs(reference)


def _sym(outer_left_right):
    return outer_left_right + outer_left_right.T


def _outside(vec_left, vec_right):
    return np.outer(vec_left, vec_right)


def _eig_ratios(candidate, reference):
    """Per-direction eigenvalues of ``candidate`` over those of ``reference``."""
    return np.linalg.eigvalsh(np.asarray(candidate, dtype=float)) / np.linalg.eigvalsh(
        np.asarray(reference, dtype=float)
    )


def _say(text=""):
    print(text, flush=True)


def _outer_batch(left, right):
    """Outer product on stacked rows too: ``(..., k) x (..., l) -> (..., k, l)``."""
    return np.einsum(
        "...k,...l->...kl",
        np.asarray(left, dtype=float),
        np.asarray(right, dtype=float),
    )


def _sym_batch(outer_left_right):
    """``X + X^T`` on the last two axes, for 2-D and for stacked 3-D input."""
    return outer_left_right + np.swapaxes(outer_left_right, -1, -2)


def _expansion_and_units():
    _say("=" * 78)
    _say("EXPANSION AND UNITS -- what u, s, a_error, second and third are")
    _say("=" * 78)
    _say("  u        the declared systematic's single scalar, dimensionless, shared by")
    _say("           every bin: it is ONE physical nuisance, not one per bin.")
    _say("  s        sigma_u, the declared prior width of u, so u = s z, z ~ N(0,1).")
    _say("  e(u)     the per-bin error map, Taylor-expanded about u = 0:")
    _say("               e(u) = a_error z + b (s z)^2 + c (s z)^3 + O(u^4)")
    _say("  a_error  the module's own first-order sensitivity, which ALREADY carries")
    _say("           one factor of s: de_truth/du = J_beta beta s, and sens @ factor")
    _say("           is itself a 1-sigma amplitude motion, so outer(a_error, a_error)")
    _say("           is the s^2 A A^T term with A = de/du.")
    _say("  second   e''(0)/2   -- per unit u, not per unit z")
    _say("  third    e'''(0)/6  -- per unit u, not per unit z")
    _say("")
    _say("  Moments of z: E[z^2] = 1, E[z^4] = 3, E[z^6] = 15, odd moments vanish.")
    _say("  With e = a z + b s^2 z^2 + c s^3 z^3:")
    _say("      E[e]     = b s^2")
    _say("      E[e e^T] = a a^T + 3 b b^T s^4 + 15 c c^T s^6 + 3 s^3 sym(a c^T)")
    _say("      Var[e]   = a a^T + 2 b b^T s^4 + 15 c c^T s^6 + 3 s^3 sym(a c^T)")
    _say("  the 2 being 3 - 1 from centring, the 15 being E[z^6].")
    _say("")
    _say("  In u-derivative units (A = de/du) the same cross term reads 6 s^4 sym(A")
    _say("  c^T); substituting A = a_error / s turns it into 6 s^3 sym(a_error c^T)")
    _say("  = 3 s^3 (outer(a_error, c) + outer(c, a_error)).")
    _say("  So the cross term carries s**3, not s**4: the old s**4 was short by")
    _say(f"  exactly one factor of s = {S_U:.12e}.")
    _say("")


# --------------------------------------------------------------------- L1: synthetic


class Moments(NamedTuple):
    """Quadrature moments of a cubic error map under ``u = sigma_u * z``."""

    var: np.ndarray
    mean: np.ndarray
    second_moment: np.ndarray


def moment_variance(sigma_u, linear=None, quadratic=None, cubic=None):
    """20-node Gauss-Hermite moments of ``e(u) = A u + b u^2 + c u^3``, ``u = s z``."""
    linear = LINEAR if linear is None else np.asarray(linear, dtype=float)
    quadratic = QUADRATIC if quadratic is None else np.asarray(quadratic, dtype=float)
    cubic = CUBIC if cubic is None else np.asarray(cubic, dtype=float)
    z, w = _nodes()
    u = float(sigma_u) * z
    g = (
        linear[None, :] * u[:, None]
        + quadratic[None, :] * (u ** 2)[:, None]
        + cubic[None, :] * (u ** 3)[:, None]
    )
    mean = w @ g
    second_moment = np.einsum("i,ij,ik->jk", w, g, g)
    return Moments(
        var=second_moment - np.outer(mean, mean),
        mean=mean,
        second_moment=second_moment,
    )


def curvature_block(a_error, second, third, sigma_u, exponent=3):
    """The declared-curvature block of ``cov_error``, in ``a_error`` units.

    ``a_error`` already carries ONE factor of ``sigma_u``; ``second`` and ``third`` are
    Taylor coefficients PER UNIT ``u``.  The cross term is ``3 sigma_u**exponent`` times
    ``sym(a_error third^T)``: ``exponent=3`` is the reviewed convention, ``exponent=4``
    the old code (short by one factor of ``sigma_u``).  Accepts one row ``(2,)`` or ``n``
    rows ``(n, 2)`` and returns ``(2, 2)`` or ``(n, 2, 2)``.
    """
    sigma_u = float(sigma_u)
    quad = 2.0 * sigma_u ** 4 * _outer_batch(second, second)
    cross = 3.0 * sigma_u ** float(exponent) * _sym_batch(_outer_batch(a_error, third))
    sext = 15.0 * sigma_u ** 6 * _outer_batch(third, third)
    return quad + cross + sext


def closed_form_variance(a_error, second, third, sigma_u, exponent=3):
    """``Var[e]`` in ``a_error`` units: ``a a^T`` plus :func:`curvature_block`."""
    return _outer_batch(a_error, a_error) + curvature_block(
        a_error, second, third, sigma_u, exponent
    )


def _synthetic_variants(sigma_u):
    """The two candidate variances, in the units ``c12_inversion`` actually uses."""
    s = float(sigma_u)
    a_error = s * LINEAR                                   # one factor of s, as at :930-936
    linear = _outside(a_error, a_error)
    quad = 2.0 * s ** 4 * _outside(QUADRATIC, QUADRATIC)
    sext = 15.0 * s ** 6 * _outside(CUBIC, CUBIC)
    cross_s4 = 3.0 * s ** 4 * _sym(_outside(a_error, CUBIC))     # the code as written
    cross_s3 = 3.0 * s ** 3 * _sym(_outside(a_error, CUBIC))     # one factor of s less
    return {
        "linear": linear,
        "quad": quad,
        "sext": sext,
        "cross_s4": cross_s4,
        "cross_s3": cross_s3,
        "total_s4": linear + quad + sext + cross_s4,
        "total_s3": linear + quad + sext + cross_s3,
    }


def _report_synthetic(label, sigma_u):
    var_ref = moment_variance(sigma_u).var
    variants = _synthetic_variants(sigma_u)
    _say(f"  [{label}]  sigma_u = {float(sigma_u):.12e}")
    _say(f"    ||Var_ref||_F                     = {_frob(var_ref):.12e}")
    _say(f"    Var_ref[0,0], Var_ref[1,1]        = {var_ref[0, 0]:.12e}, {var_ref[1, 1]:.12e}")
    _say(f"    Var_ref[0,1]                      = {var_ref[0, 1]:.12e}")
    for tag in ("total_s4", "total_s3"):
        cand = variants[tag]
        _say(
            f"    {tag:9s} max|V - Var_ref| = {_max_abs(cand - var_ref):.6e}"
            f"   rel = {_rel_error(cand, var_ref):.6e}"
            f"   ||V - Var_ref||_F = {_frob(cand - var_ref):.6e}"
        )
        ratios = _eig_ratios(cand, var_ref)
        _say(
            f"    {tag:9s} eigen-direction ratios (ascending) = "
            f"[{ratios[0]:.12e}, {ratios[1]:.12e}]"
        )
    _say(
        f"    ||cross_s4||_F / ||cross_s3||_F   = "
        f"{_frob(variants['cross_s4']) / _frob(variants['cross_s3']):.12e}"
        f"      (sigma_u = {float(sigma_u):.12e})"
    )
    _say(f"    ||linear||_F, ||quad||_F, ||sext||_F = "
         f"{_frob(variants['linear']):.6e}, {_frob(variants['quad']):.6e}, "
         f"{_frob(variants['sext']):.6e}")
    _say(f"    ||cross_s4||_F, ||cross_s3||_F    = {_frob(variants['cross_s4']):.6e}, "
         f"{_frob(variants['cross_s3']):.6e}")
    return var_ref, variants


def leg1():
    _say("=" * 78)
    _say("L1  SYNTHETIC CUBIC -- the closed-form moments, 20-node Gauss-Hermite")
    _say("=" * 78)
    _say("  e(u) = A u + b u^2 + c u^3 with")
    _say(f"    A (de/du at 0) = {LINEAR.tolist()}")
    _say(f"    b (e''/2)      = {QUADRATIC.tolist()}")
    _say(f"    c (e'''/6)     = {CUBIC.tolist()}")
    _say("  u = sigma_u * z, z ~ N(0,1);  a_error := sigma_u * A  (one factor of s).")
    _say("")

    var_ref_u, variants_u = _report_synthetic("sigma_u = the fixture's", S_U)
    _say("")
    var_ref_1, variants_1 = _report_synthetic("sigma_u = 1", 1.0)
    _say("")
    _say("  discriminating power of the two variants:")
    _say(f"    at sigma_u = {S_U:.6e}:  rel(V_s4) = "
         f"{_rel_error(variants_u['total_s4'], var_ref_u):.6e}"
         f"   rel(V_s3) = {_rel_error(variants_u['total_s3'], var_ref_u):.6e}")
    _say(f"    at sigma_u = 1.0{' ' * 23}:  rel(V_s4) = "
         f"{_rel_error(variants_1['total_s4'], var_ref_1):.6e}"
         f"   rel(V_s3) = {_rel_error(variants_1['total_s3'], var_ref_1):.6e}")
    _say("    (the two variants coincide at sigma_u = 1, so only sigma_u != 1 separates them)")
    _say("")

    z, w = _nodes()
    u = S_U * z
    _moments = moment_variance(S_U)
    mean, second_moment = _moments.mean, _moments.second_moment
    s = S_U
    _say("  moment identities at sigma_u = the fixture's, against their closed forms:")
    _say(f"    E[z^4]  = {float(w @ z ** 4):.12e}   closed form 3")
    _say(f"    E[z^6]  = {float(w @ z ** 6):.12e}   closed form 15")
    _say(f"    E[u^4]  = {float(w @ u ** 4):.12e}   3 s^4 = {3 * s ** 4:.12e}")
    _say(f"    E[u^6]  = {float(w @ u ** 6):.12e}   15 s^6 = {15 * s ** 6:.12e}")
    mean_closed = QUADRATIC * s ** 2
    _say(f"    E[e]    rel vs b s^2                       = "
         f"{_rel_error(mean, mean_closed):.6e}")
    m2_closed = (
        _outside(LINEAR, LINEAR) * s ** 2
        + 3.0 * _outside(QUADRATIC, QUADRATIC) * s ** 4
        + 15.0 * _outside(CUBIC, CUBIC) * s ** 6
        + 3.0 * s ** 4 * _sym(_outside(LINEAR, CUBIC))
    )
    _say(f"    E[ee^T] rel vs AA^T s^2 + 3 bb^T s^4 + 15 cc^T s^6 + 3 s^4 sym(A c^T) = "
         f"{_rel_error(second_moment, m2_closed):.6e}")
    _say("")
    _say("  the same cross term in the two unit systems:")
    _say(f"    3 s^4 sym(A c^T)          with A = de/du    (||.||_F = "
         f"{_frob(3.0 * s ** 4 * _sym(_outside(LINEAR, CUBIC))):.6e})")
    _say(f"    3 s^3 sym(a_error c^T)    with a_error = s A (||.||_F = "
         f"{_frob(3.0 * s ** 3 * _sym(_outside(s * LINEAR, CUBIC))):.6e})")
    _say(f"    ratio between the two unit systems = 1/s = {1.0 / s:.12e}")
    _say("")


# ----------------------------------------------------------------------- L2 / L3 fixture


def build_fixture():
    """The production fixture of experiments/c12_nonlinear.py:706-722, reused verbatim."""
    freq = chain._freq_axis()
    supply = chain._supply()
    cov_v = chain._cov_v(N_FREQ)
    beta = np.asarray(supply.beta, dtype=float)
    n = int(N_FREQ)

    record = chain._record(trace=nl._trace_at(freq, beta))
    carrier = chain._carrier(record, nl._phasor_at(freq, ZETA_M, beta))
    split = split_record(record, supply, cov_v=cov_v)
    bin_index = np.arange(n, dtype=int)
    systematic = DeclaredSystematic.from_supply(supply, bin_index)

    grid = np.arange(-nl.FIT_NODES_PRODUCTION, nl.FIT_NODES_PRODUCTION + 1, dtype=float) * (
        S_U / 3.0
    )
    evals = np.stack(
        [nl._production_err_at(freq, supply, cov_v, beta, float(u)) for u in grid], axis=0
    )
    design = np.stack([grid, grid ** 2, grid ** 3], axis=1)
    coef = np.linalg.lstsq(design, evals.reshape(grid.size, -1), rcond=None)[0]
    coef = coef.reshape(3, n, 2)
    second, third = coef[1], coef[2]

    curvature = DeclaredCurvature(second=second, third=third, sigma_u=S_U)
    pred_plain = predict_third_plane(split, carrier, ZETA_M, systematic=systematic)
    pred_curv = predict_third_plane(
        split, carrier, ZETA_M, systematic=systematic, curvature=curvature
    )
    return {
        "freq": freq,
        "supply": supply,
        "cov_v": cov_v,
        "beta": beta,
        "n": n,
        "split": split,
        "systematic": systematic,
        "second": second,
        "third": third,
        "curvature": curvature,
        "pred_plain": pred_plain,
        "pred_curv": pred_curv,
    }


def forward_err(fix, u):
    return nl._production_err_at(fix["freq"], fix["supply"], fix["cov_v"], fix["beta"], float(u))


def leg2(fix):
    _say("=" * 78)
    _say("L2  FIXTURE -- finite differences of the REAL error map reproduce 2*second, 6*third")
    _say("=" * 78)
    _say(f"  cubic-fit grid: u = j * s/3, j = -{nl.FIT_NODES_PRODUCTION}.."
         f"{nl.FIT_NODES_PRODUCTION},  s = {S_U:.12e}")
    _say(f"  bins = {fix['n']},  each error is an interleaved (n, 2) real array")
    _say("")
    target2 = 2.0 * fix["second"]
    target3 = 6.0 * fix["third"]
    _say(f"  ||2*second||_F = {_frob(target2):.6e}   ||6*third||_F = {_frob(target3):.6e}")
    _say("")
    _say("  h            max|d2 - 2*second|   rel        med log2 slope   "
         "max|d3 - 6*third|   rel        med log2 slope")
    previous = {2: None, 3: None}
    rows = []
    for k in FD_STEPS:
        h = S_U / float(k)
        e_0 = forward_err(fix, 0.0)
        e_p = forward_err(fix, h)
        e_m = forward_err(fix, -h)
        e_2p = forward_err(fix, 2.0 * h)
        e_2m = forward_err(fix, -2.0 * h)
        d2 = (e_p - 2.0 * e_0 + e_m) / h ** 2
        d3 = (e_2p - 2.0 * e_p + 2.0 * e_m - e_2m) / (2.0 * h ** 3)
        per_bin2 = np.abs(d2 - target2).max(axis=1)
        per_bin3 = np.abs(d3 - target3).max(axis=1)
        slope2 = float("nan")
        slope3 = float("nan")
        if previous[2] is not None:
            with np.errstate(divide="ignore", invalid="ignore"):
                q2 = np.log2(previous[2] / per_bin2)
                q3 = np.log2(previous[3] / per_bin3)
            good2 = np.isfinite(q2) & (per_bin2 > 0.0) & (previous[2] > 0.0)
            good3 = np.isfinite(q3) & (per_bin3 > 0.0) & (previous[3] > 0.0)
            if good2.any():
                slope2 = float(np.median(q2[good2]))
            if good3.any():
                slope3 = float(np.median(q3[good3]))
        previous[2] = per_bin2
        previous[3] = per_bin3
        rows.append((k, d2, d3, slope2, slope3))
        _say(
            f"  s/{k:<3d} h={h:.6e}  {_max_abs(d2 - target2):.6e}  "
            f"{_rel_error(d2, target2):.6e}  {slope2:>14.6f}   "
            f"{_max_abs(d3 - target3):.6e}  {_rel_error(d3, target3):.6e}  {slope3:>14.6f}"
        )
    k_min, d2_min, d3_min, _, _ = rows[-1]
    _say("")
    _say(f"  finest step h = s/{k_min} = {S_U / k_min:.6e}")
    _say(f"    max|d2 - 2*second| = {_max_abs(d2_min - target2):.6e}"
         f"   rel = {_rel_error(d2_min, target2):.6e}")
    _say(f"    max|d3 - 6*third|  = {_max_abs(d3_min - target3):.6e}"
         f"   rel = {_rel_error(d3_min, target3):.6e}")
    _say("    (slope 2 is the truncation order of these stencils; the observed slopes fall to")
    _say("     0 because the difference has hit the floor left by the quartic term that the")
    _say("     caller's cubic fit does not carry -- the floor, not the stencil, sets these)")
    _say("")
    return rows, d2_min, d3_min


def _rebuild_a_error(split, systematic):
    """Copy of emfit/c12_inversion.py:930-936, rebuilt from public fields only."""
    n = int(np.asarray(split.beta).size)
    d = float(split.separation_m)
    d_m = float(split.supplier_d_m)
    zeta = float(ZETA_M)
    beta = np.asarray(split.beta, dtype=float)
    theta = beta * zeta
    forward = np.exp(-1j * theta)
    backward = np.exp(1j * theta)
    a_plus_s = np.asarray(split.a_plus, dtype=complex)
    a_minus_s = np.asarray(split.a_minus, dtype=complex)
    product_covariance = np.asarray(systematic.product_covariance, dtype=float)
    beta_link = float(systematic.beta_link)
    out = np.empty((n, 2), dtype=float)
    for k in range(n):
        jacobian = np.hstack([_real_action(forward[k]), _real_action(backward[k])])
        block = product_covariance[k]
        pivot = int(np.argmax(np.diag(block)))
        factor = block[:, pivot] / math.sqrt(float(block[pivot, pivot]))
        magnitude = abs(float(beta[k])) * d_m
        declared_scalar = float(np.linalg.norm(factor)) / magnitude
        amplitudes = np.array(
            [a_plus_s[k].real, a_plus_s[k].imag, a_minus_s[k].real, a_minus_s[k].imag],
            dtype=float,
        )
        sens = amplitude_sensitivity(float(beta[k]) * d, d, d_m, amplitudes)
        v_beta = 1j * zeta * (a_minus_s[k] * backward[k] - a_plus_s[k] * forward[k])
        j_beta = np.array([v_beta.real, v_beta.imag], dtype=float)
        out[k] = j_beta * (beta_link * declared_scalar * float(beta[k])) + jacobian @ (
            sens @ factor
        )
    return out


def leg3(fix):
    _say("=" * 78)
    _say("L3  INDEPENDENCE -- a_error rebuilt from the 930-936 formula vs a 5-point stencil")
    _say("=" * 78)
    a_error = _rebuild_a_error(fix["split"], fix["systematic"])
    h = S_U / float(STENCIL_K)
    g_2p = forward_err(fix, 2.0 * h)
    g_p = forward_err(fix, h)
    g_m = forward_err(fix, -h)
    g_2m = forward_err(fix, -2.0 * h)
    de_du = (-g_2p + 8.0 * g_p - 8.0 * g_m + g_2m) / (12.0 * h)
    s_de_du = S_U * de_du
    _say(f"  stencil: h = s/{STENCIL_K} = {h:.6e}, O(h^4) symmetric 5-point in u")
    _say(f"  ||a_error||_F      = {_frob(a_error):.12e}")
    _say(f"  ||s * de/du||_F    = {_frob(s_de_du):.12e}")
    _say(f"  max|a_error - s*de/du|             = {_max_abs(a_error - s_de_du):.6e}")
    _say(f"  rel (over max|a_error|)            = {_rel_error(s_de_du, a_error):.6e}")
    _say(f"  rel Frobenius ||diff||/||a_error||  = "
         f"{_frob(a_error - s_de_du) / _frob(a_error):.6e}")
    _say(f"  max|a_error + s*de/du| (sign check) = {_max_abs(a_error + s_de_du):.6e}")
    _say("")
    _say("  the same comparison against de/du WITHOUT the factor of s, for contrast:")
    _say(f"  max|a_error - de/du|               = {_max_abs(a_error - de_du):.6e}")
    _say(f"  rel (over max|a_error|)            = {_rel_error(de_du, a_error):.6e}")
    _say(f"  ||de/du||_F / ||s*de/du||_F        = "
         f"{_frob(de_du) / _frob(s_de_du):.12e}   (= 1/s = {1.0 / S_U:.12e})")
    _say("")
    return a_error, s_de_du


def leg4(fix, a_error):
    _say("=" * 78)
    _say("L4  END TO END -- the curvature block against the quadrature variance of e(u)")
    _say("=" * 78)
    block_code = np.asarray(fix["pred_curv"].cov_error, dtype=float) - np.asarray(
        fix["pred_plain"].cov_error, dtype=float
    )
    z, w = _nodes()
    evals = np.stack([forward_err(fix, S_U * float(zi)) for zi in z], axis=0)   # (nodes, n, 2)
    mean = np.einsum("i,ink->nk", w, evals)
    second_moment = np.einsum("i,ink,inl->nkl", w, evals, evals)
    var_quad = second_moment - np.einsum("nk,nl->nkl", mean, mean)
    empirical = var_quad - np.einsum("nk,nl->nkl", a_error, a_error)

    b_k = np.asarray(fix["second"], dtype=float)
    c_k = np.asarray(fix["third"], dtype=float)
    cross_s4 = 3.0 * S_U ** 4 * _sym_batch(_outer_batch(a_error, c_k))
    cross_s3 = 3.0 * S_U ** 3 * _sym_batch(_outer_batch(a_error, c_k))
    block_s4 = curvature_block(a_error, b_k, c_k, S_U, 4)
    block_s3 = curvature_block(a_error, b_k, c_k, S_U, 3)
    block_fix = block_s3

    _say(f"  20-node Gauss-Hermite over u = s z, s = {S_U:.12e}, {NODE_COUNT} calls of "
         "_production_err_at")
    _say(f"  ||Var_quad||_F (all bins)          = {_frob(var_quad):.12e}")
    _say(f"  ||empirical curvature||_F          = {_frob(empirical):.12e}")
    _say(f"  ||block from public cov_error||_F  = {_frob(block_code):.12e}")
    _say(f"  ||block with s^3 cross (ruling)||_F = {_frob(block_fix):.12e}")
    _say(f"  ||block with s^4 cross (old)||_F   = {_frob(block_s4):.12e}")
    _say(f"  max|public block - analytic s^3|   = {_max_abs(block_code - block_s3):.6e}")
    _say(f"  max|public block - analytic s^4|   = {_max_abs(block_code - block_s4):.6e}")
    _say(f"  ||cross_s4||_F / ||cross_s3||_F    = "
         f"{_frob(cross_s4) / _frob(cross_s3):.12e}   (= s = {S_U:.12e})")
    _say("")
    variants = (
        ("public cov_error", block_code),
        ("with s^3  (3 s^3)", block_s3),
        ("with s^4  (3 s^4)", block_s4),
    )
    for tag, block in variants:
        _say(f"  {tag}:")
        _say(f"    max|block - empirical curvature| = {_max_abs(block - empirical):.6e}")
        _say(f"    rel (over max|empirical|)        = "
             f"{_rel_error(block, empirical):.6e}")
        _say(f"    rel Frobenius                    = "
             f"{_frob(block - empirical) / _frob(empirical):.6e}")
    _say("")
    _say("  per-bin Frobenius relative error of the curvature block:")
    _say("    bin   ||empirical||      rel(public)    rel(s^3)     rel(s^4)")
    norms = np.linalg.norm(empirical, axis=(1, 2))
    per_bin_code = np.linalg.norm(block_code - empirical, axis=(1, 2)) / norms
    per_bin_fix = np.linalg.norm(block_fix - empirical, axis=(1, 2)) / norms
    per_bin_alt = np.linalg.norm(block_s4 - empirical, axis=(1, 2)) / norms
    for k in range(0, fix["n"], 4):
        _say(f"    {k:3d}   {norms[k]:.6e}  {per_bin_code[k]:.6e}  "
             f"{per_bin_fix[k]:.6e}  {per_bin_alt[k]:.6e}")
    _say(f"    median over bins: rel(public) = {float(np.median(per_bin_code)):.6e}"
         f"   rel(s^3) = {float(np.median(per_bin_fix)):.6e}"
         f"   rel(s^4) = {float(np.median(per_bin_alt)):.6e}")
    _say("")
    _say("  cross-check: Var_quad against aa^T + the curvature block")
    aa_t = _outer_batch(a_error, a_error)
    for tag, block in variants:
        total = aa_t + block
        _say(f"    max|Var_quad - (aa^T + {tag})| = "
             f"{_max_abs(var_quad - total):.6e}   rel = {_rel_error(total, var_quad):.6e}")
    _say("")


# ----------------------------------------------------------------------------- main


def main():
    _say("c12 curvature certificate -- which exponent the moments carry")
    _say(f"  s = sigma_u = sqrt({SIGMA_D_REL}^2 + {SIGMA_REL_CLASS}^2 + "
         f"{SIGMA_REL_DISC}^2) = {S_U:.15e}")
    _say(f"  1/s = {1.0 / S_U:.15e}")
    _say("  c12_inversion.py:944-952 cross term exponent, as reviewed: s**3")
    _say("  (the file previously wrote s**4, one factor of s short; both variants")
    _say("   are computed below so the difference the ruling removes stays visible)")
    _say("")
    _expansion_and_units()
    leg1()
    fix = build_fixture()
    leg2(fix)
    a_error, s_de_du = leg3(fix)
    leg4(fix, a_error)
    _say("=" * 78)
    _say("(no verdict token is printed by this file; the numbers are the evidence)")
    _say("=" * 78)
    return 0


if __name__ == "__main__":
    sys.exit(main())
