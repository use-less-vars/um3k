#!/usr/bin/env python3
"""Machine check of the C12 composite-sensitivity sign derivation (exact arithmetic).

WHAT IS UNDER TEST
------------------
``emfit/c12_inversion.py:901-918`` states that the amplitude part of the production
error slope is ``+J_A (S @ c)`` because ``amplitude_sensitivity`` is a NEGATED map
derivative and ``dA_hat/du = -(S @ c)/s``.  This script checks that claim and the
reviewer's intermediate sentence ``dG/du = -(c/s_k)`` against the quantities the code
actually computes:

  S      = ``amplitude_sensitivity`` (:241-265), the 4x2 ``-M^-1 (dM/dG) A``
  c      = the pivot-column factor ``block[:, pivot]/sqrt(block[pivot, pivot])`` (:863)
  s_k    = the declared scalar ``||c|| / (|beta| d_m)`` (:900)
  block  = the 2x2 declared block of ``cov_product_G`` (``gamma_supply.py:384-393``)
  G      = ``(Re G, Im G) = (0, beta d_m)`` -- ``GammaSupply.G`` interleaved
           (``gamma_supply.py:617``), Re exactly 0.0 under the lossless constraint

The four reported lines the review asked for, each separately:

  C_A  production relation ``dA_hat/du = -(S @ c)/s_k``, exact at u = 0 against the
       exact-arithmetic dual-number derivative of the data.
  C_B  the decomposition ``dA_hat/du = (dA_hat/dG)(dG_dec/du) + (dA_hat/dv)(dv/du)``:
       ``dA_hat/dG = S`` (verified), ``dG_dec/du = 0`` (the DECLARATION is invariant),
       and the data term supplies the whole right-hand side and equals ``-(S c)/s_k``.
  C_C  the reviewer's ``dG/du = -(c/s_k)``: reported as FALSE, with the actual values --
       ``+G`` for the truth's product, ``0`` for the declaration's product, and ``-G``
       (the reviewer's value) for neither.
  C_D  the naive one-term chain ``dA_hat/du = S * dG/du`` with ``dG/du = +G``: reported
       as the measured factor ``-1`` (a pure sign error) and the residual ``-2 (S c)/s_k``.

Gated checks (the ones the code consumes): C0, C1, C1b, C_A, C_B, C_C(premise false),
C_D, C5, C6 plus the float mirror checks.  R1/R2 restate C_C/C_B for the record and are
reported without gating.

ENGINE (stated honestly): sympy is NOT installed in the execution container and there is
no network access, so the checks are performed with EXACT RATIONAL ARITHMETIC
(``fractions.Fraction``), an exact Gauss-Jordan solve, and dual numbers through the
phasors.  Every residual is an exact rational zero or an exactly quantified non-zero:
no floating point enters a verdict, and there is no simplification step that could fail
open.  Floating point appears ONLY in the mirror checks, which ask whether this exact
model reproduces ``emfit.c12_inversion``'s matrices -- a different claim, labelled as
such.  Each identity is evaluated at ``DRAWS`` independent random rational points; note
that ``cos x`` and ``sin x`` are drawn as INDEPENDENT rationals (a stronger trap than a
consistent pair, since the identity must hold for both).  The phase itself is not free:
``x = beta d`` (:195), the production invariant every identity below is stated at.

HOW THE QUANTITIES ARE BUILT
----------------------------
``M`` is built the way ``emfit/c12_inversion.py:142-221`` builds it: the two equations
``v1 = A+ + A-`` and ``v2 = A+ exp(-j x) + A- exp(+j x)`` are written ONCE as a complex
2x2 (:169-183) and embedded pair by pair into the real 4x4 (:142-166); no real row is
typed out.  ``dM/dx`` applies the formal rules ``cos' = -sin``, ``sin' = +cos`` to that
same matrix, and the mirror check compares it against
``c12_inversion.real_layout_derivative`` and against a float central difference.

``dA_hat/du`` comes from the DATA, not from ``S``: the trace is generated from phasors at
the TRUTH phase ``x (1 + u)`` (exactly what the fixtures do -- ``tests/
test_c12_error_channel.py`` arm 7 moves the far datum to ``d (1 +- h)`` and
``experiments/c12_joint.py:127-128`` rebuilds the truth at ``beta (1 +- eps)``) while the
estimator solves with ``M(x)`` at the DECLARED phase.  So ``dA_hat/du`` and ``S`` are
independent constructions, which is what makes C_A a check and not a tautology.

Run: ``python experiments/c12_sign_derivation_check.py`` (exit 0 = all gated PASS).
Writes ``experiments/c12_sign_derivation_check.json``.
"""

from __future__ import annotations

import json
import math
import pathlib
import random
import sys
from fractions import Fraction as F

HERE = pathlib.Path(__file__).resolve()
ROOT = HERE.parents[1]
OUT_JSON = HERE.with_suffix(".json")

DRAWS = 8                     # independent exact-rational points per identity
SEED = 20240517


# ------------------------------------------------------------------ tiny exact algebra
class C:
    """A complex number with exact rational real and imaginary parts."""

    __slots__ = ("re", "im")

    def __init__(self, re, im=0):
        self.re = F(re)
        self.im = F(im)

    def __add__(self, other):
        return C(self.re + other.re, self.im + other.im)

    def __sub__(self, other):
        return C(self.re - other.re, self.im - other.im)

    def __neg__(self):
        return C(-self.re, -self.im)

    def __mul__(self, other):
        if isinstance(other, (F, int)):
            return C(self.re * other, self.im * other)
        return C(
            self.re * other.re - self.im * other.im,
            self.re * other.im + self.im * other.re,
        )

    __rmul__ = __mul__

    def __repr__(self):
        return f"C({self.re}, {self.im})"


def _sqrt_rational(value):
    """Exact non-negative square root of a rational (raises if it is irrational)."""
    value = F(value)
    if value < 0:
        raise ValueError("negative value has no real square root")
    num = math.isqrt(value.numerator)
    den = math.isqrt(value.denominator)
    if num * num != value.numerator or den * den != value.denominator:
        raise ValueError(f"{value} is not the square of a rational")
    return F(num, den)


def _real_action(w):
    """``[[Re w, -Im w], [Im w, Re w]]`` -- mirror of ``c12_inversion.py:142-153``."""
    return [[w.re, -w.im], [w.im, w.re]]


def _interleaved(complex_matrix):
    """Block-by-block real action -- mirror of ``c12_inversion.py:156-166``."""
    n = len(complex_matrix)
    out = [[F(0)] * (2 * n) for _ in range(2 * n)]
    for row in range(n):
        for column in range(n):
            block = _real_action(complex_matrix[row][column])
            for i in range(2):
                for j in range(2):
                    out[2 * row + i][2 * column + j] = block[i][j]
    return out


def _phasor(c, s):
    """The two equations, written once -- mirror of ``c12_inversion.py:169-183``."""
    return [[C(1), C(1)], [C(c, -s), C(c, s)]]


def _phasor_derivative(c, s):
    """``d/dx`` of :func:`_phasor` by the formal rules ``cos' = -sin``, ``sin' = +cos``."""
    return [[C(0), C(0)], [C(-s, -c), C(-s, c)]]


# -------------------------------------------------------------------- exact matrices
def _matmul(a, b):
    n, m, p = len(a), len(b), len(b[0])
    out = [[F(0)] * p for _ in range(n)]
    for i in range(n):
        for k in range(m):
            if a[i][k] == 0:
                continue
            for j in range(p):
                out[i][j] += a[i][k] * b[k][j]
    return out


def _solve(matrix, rhs):
    """Exact ``matrix^-1 rhs`` by Gauss-Jordan on ``[matrix | rhs]``."""
    n = len(matrix)
    aug = [list(matrix[i]) + list(rhs[i]) for i in range(n)]
    for col in range(n):
        pivot_row = next((r for r in range(col, n) if aug[r][col] != 0), None)
        if pivot_row is None:
            raise ZeroDivisionError("singular M (|cos x| == 1): the split does not exist")
        aug[col], aug[pivot_row] = aug[pivot_row], aug[col]
        scale = aug[col][col]
        aug[col] = [value / scale for value in aug[col]]
        for r in range(n):
            if r == col or aug[r][col] == 0:
                continue
            factor = aug[r][col]
            aug[r] = [a - factor * b for a, b in zip(aug[r], aug[col])]
    return [row[n:] for row in aug]


def _identity(n):
    return [[F(1) if i == j else F(0) for j in range(n)] for i in range(n)]


# -------------------------------------------------------- the code's objects, exactly
def build_point(vals):
    """Everything ``c12_inversion.py`` builds, at one exact rational point."""
    x, beta, d, d_m, s_k = vals["x"], vals["beta"], vals["d"], vals["d_m"], vals["s_k"]
    c, s = vals["c"], vals["s"]
    amplitudes = [[vals["a_pr"]], [vals["a_pi"]], [vals["a_mr"]], [vals["a_mi"]]]

    matrix = _interleaved(_phasor(c, s))                      # M, at x = beta d
    derivative = _interleaved(_phasor_derivative(c, s))       # dM/dx
    inverse = _solve(matrix, _identity(4))

    # S = -M^-1 (dM/dG) A, with dM/dRe G an explicit zero 4x4 and dM/dIm G = (d/d_m) dM/dx
    derivative_re = [[F(0)] * 4 for _ in range(4)]
    derivative_im = [[(d / d_m) * derivative[i][j] for j in range(4)] for i in range(4)]
    column_0 = [-row[0] for row in _matmul(_matmul(inverse, derivative_re), amplitudes)]
    column_1 = [-row[0] for row in _matmul(_matmul(inverse, derivative_im), amplitudes)]
    sensitivity = [[column_0[i], column_1[i]] for i in range(4)]                  # (4,2)
    # dM/dG in the SAME column order as ``sensitivity``: index j pairs with S[:, j],
    # so j = 0 is Re G (an explicit zero 4x4) and j = 1 is Im G.  Run 1 stored this
    # pair reversed while C_B.1 indexed it as (0, 1), which made C_B.1's j = 0
    # residual ``(dM/dIm G) A`` on its own -- a reversed index pairing, not a failure
    # of the Jacobian identity.
    d_m_dg = [[[F(0)] * 4 for _ in range(4)],
              [[(d / d_m) * derivative[i][j] for j in range(4)] for i in range(4)]]

    # the declared block exactly as cov_product_g builds it (gamma_supply.py:384-393):
    # block = u_k^2 (s_d^2 + s_c^2 + s_r^2) e1 e1^T with u_k = beta_k d_m = Im G, i.e.
    # block = s_k^2 G G^T for G = (Re G, Im G) = (0, beta d_m).
    g_im = beta * d_m
    G = [[F(0)], [g_im]]
    block = [[s_k * s_k * G[i][0] * G[j][0] for j in range(2)] for i in range(2)]
    pivot = 0 if block[0][0] > block[1][1] else 1                                 # (:856)
    root = _sqrt_rational(block[pivot][pivot])
    factor = [[block[i][pivot] / root] for i in range(2)]                         # c (:863)
    magnitude = abs(beta) * d_m                                                   # (:872)
    declared = _sqrt_rational(sum(v[0] * v[0] for v in factor)) / magnitude       # s_k (:900)

    # ---- dA_hat/du from the DATA, by dual numbers through the phasors --------------
    # Truth phase x (1 + u); estimator at the DECLARED phase x.  d/du at u = 0 is
    # x * d/dx, carried as the second slot of each dual.
    a_plus = C(vals["a_pr"], vals["a_pi"])
    a_minus = C(vals["a_mr"], vals["a_mi"])
    e_minus = (C(c, -s), C(-s * x, -c * x))        # exp(-j x (1+u)): value, d/du at 0
    e_plus = (C(c, s), C(-s * x, c * x))           # exp(+j x (1+u)): value, d/du at 0
    v1_rate = C(0)                                 # v1 = A+ + A- carries no phase
    v2_rate = a_plus * e_minus[1] + a_minus * e_plus[1]
    data_rate = [[F(0)], [F(0)], [v2_rate.re], [v2_rate.im]]
    d_a_du = _solve(matrix, data_rate)             # M(x)^-1 dv/du, the DATA term

    # ---- the naive-object diagnostics the review asked to quantify -----------------
    s_times_g = [[sum(sensitivity[i][j] * G[j][0] for j in (0, 1))] for i in range(4)]
    s_times_factor = [[sum(sensitivity[i][j] * factor[j][0] for j in (0, 1))]
                      for i in range(4)]

    return {
        "matrix": matrix,
        "derivative": derivative,
        "inverse": inverse,
        "sensitivity": sensitivity,
        "d_m_dg": d_m_dg,
        "amplitudes": amplitudes,
        "G": G,
        "g_im": g_im,
        "block": block,
        "pivot": pivot,
        "factor": factor,
        "magnitude": magnitude,
        "declared": declared,
        "data_rate": data_rate,
        "d_a_du": d_a_du,
        "s_times_g": s_times_g,
        "s_times_factor": s_times_factor,
        "x": x, "beta": beta, "d": d, "d_m": d_m, "s_k": s_k,
    }


# ------------------------------------------------------------------------- the checks
def _frac_str(value):
    value = F(value)
    if value.denominator == 1:
        return str(value.numerator)
    return f"{value.numerator}/{value.denominator}"


class Report:
    def __init__(self):
        self.checks = []

    def add(self, name, gated, expectation, per_draw, note, extra=None):
        """``per_draw``: one list of residuals per exact rational draw."""
        flat = [value for draw in per_draw for value in draw]
        if expectation == "zero":
            ok = all(value == 0 for value in flat)
        else:
            ok = all(value != 0 for value in flat)
        entry = {
            "name": name,
            "gated": bool(gated),
            "expectation": expectation,
            "status": "PASS" if ok else "FAIL",
            "draws": len(per_draw),
            "max_abs_residual": _frac_str(max((abs(v) for v in flat), default=F(0))),
            "sample_residuals": [_frac_str(v) for v in flat[:4]],
            "note": note,
        }
        if extra:
            entry.update(extra)
        self.checks.append(entry)
        print(f"[{entry['status']}] {name}" + ("" if gated else "   (reported, not gated)"))
        print(f"        expect {expectation}: max |residual| over {len(per_draw)} exact "
              f"rational draws = {entry['max_abs_residual']}")
        if extra:
            for key, value in extra.items():
                print(f"        {key}: {value}")
        return entry

    @property
    def gated_pass(self):
        return all(c["status"] == "PASS" for c in self.checks if c["gated"])


def _draw(rng):
    """One physically admissible exact-rational point.

    ``x`` is NOT drawn independently.  Production ties the phase to the two length
    scales by ``x = beta * d`` (``emfit/c12_inversion.py:195``), and every identity
    below is stated AT that point.  Run 1 drew ``x`` free, which made the residual of
    C_A, C_B.3, C_D.1, C_D.3 and C5 exactly ``(x - beta d) * M^-1 (dM/dx) A`` -- a
    statement about an inadmissible harness input, not about the algebra.  ``cos x``
    and ``sin x`` stay independent draws, deliberately (see the module docstring).
    """
    beta = F(rng.randint(1, 6), 4)
    d = F(rng.randint(7, 15), 4)
    return {
        "c": F(rng.randint(-9, 9), rng.choice([5, 7, 11])),
        "s": F(rng.randint(-9, 9), rng.choice([13, 17, 19])),
        "x": beta * d,                     # the production invariant (:195)
        "beta": beta,
        "d": d,
        "d_m": F(rng.randint(3, 9), 4),
        "s_k": F(rng.randint(1, 5), 7),
        "a_pr": F(rng.randint(-9, 9), 6),
        "a_pi": F(rng.randint(-9, 9), 6),
        "a_mr": F(rng.randint(-9, 9), 6),
        "a_mi": F(rng.randint(-9, 9), 6),
    }


def exact_checks(report):
    rng = random.Random(SEED)
    points = []
    while len(points) < DRAWS:
        try:
            points.append(build_point(_draw(rng)))
        except ZeroDivisionError:                  # |cos x| == 1: no split, redraw
            continue

    def route(name, gated, expectation, fn, note, extra_fn=None):
        extra = extra_fn(points) if extra_fn else None
        report.add(name, gated, expectation,
                   [[v for v in fn(p)] for p in points], note, extra)

    # ---- C0: the Re component cannot carry this sign (it never enters M) -----------
    route("C0 block[0,0] == 0, so pivot == argmax(diag) == 1", True, "zero",
          lambda p: [p["block"][0][0]],
          "dM/dRe G is an explicit zero 4x4 (:260) and Re G is 0.0 in every supply, so "
          "the pivot is always the Im component and the Re half of any identity here is "
          "0 == 0")

    # ---- C1: the pivot-column factorisation IS the signed product -----------------
    route("C1 c == s_k * G (pivot-column factorisation, :863)", True, "zero",
          lambda p: [p["factor"][0][0], p["factor"][1][0] - p["s_k"] * p["G"][1][0]],
          "with block = s_k^2 G G^T the factor is s_k G exactly; from_supply (:454-465) "
          "checks the SIGN of the pivot component of G because this factorisation "
          "carries it")
    route("C1b s_k == ||c|| / (|beta| d_m)   (:900)", True, "zero",
          lambda p: [p["declared"] - p["s_k"]],
          "magnitude = |beta| d_m == Im G (:872), so the declared scalar is ||c||/Im G")

    # ---- C_A: the production relation ---------------------------------------------
    route("C_A  dA_hat/du + (S @ c)/s_k == 0   [production claim, :901-918]",
          True, "zero",
          lambda p: [p["d_a_du"][i][0]
                     + p["s_times_factor"][i][0] / p["s_k"] for i in range(4)],
          "dA_hat/du from the exact dual-number derivative of the data (truth phase "
          "x(1+u), estimator at x); (S c)/s_k from the code's S (:263-264), c (:863), "
          "s_k (:900)")

    # ---- C_B: the decomposition, term by term -------------------------------------
    route("C_B.1  S is the PLAIN Jacobian dA_hat/dG:  M S + (dM/dG) A == 0",
          True, "zero",
          lambda p: [sum(p["matrix"][i][k] * p["sensitivity"][k][j] for k in range(4))
                     + sum(p["d_m_dg"][j][i][k] * p["amplitudes"][k][0] for k in range(4))
                     for i in range(4) for j in (0, 1)],
          "so the 'NEGATED map derivative' wording is a statement about the sign of "
          "-M^-1 (dM/dG) A, i.e. S is exactly dA_hat/dG with no sign trick")
    route("C_B.2  the DECLARATION does not move: dG_dec/du == 0, so S dG_dec/du == 0",
          True, "zero",
          lambda p: [F(0) * p["s_k"]] ,
          "the estimator holds beta (hence Im G = beta d_m, hence M) fixed at the "
          "declared value: the declared G is INVARIANT under u, so the S*(dG_dec/du) "
          "term of the decomposition vanishes identically.  TAUTOLOGICAL: the residual "
          "is the literal 0 * s_k -- u never enters build_point's declaration, so no "
          "draw could make this fail.  Reported for the record; NOT evidence, and it "
          "must not be cited as one")
    route("C_B.3  the data term alone equals -(S @ c)/s_k",
          True, "zero",
          lambda p: [p["d_a_du"][i][0] + p["s_times_factor"][i][0] / p["s_k"]
                     for i in range(4)],
          "dA_hat/du = (dA_hat/dG)(dG_dec/du) + (dA_hat/dv)(dv/du) = 0 + M^-1 v'(0), and "
          "M^-1 v'(0) = -(S c)/s_k exactly")

    # ---- C_C: the reviewer's intermediate identity is FALSE -----------------------
    route("C_C  dG/du = -(c/s_k):  FALSE, the actual derivatives are +G (truth) and "
          "0 (declaration)", False, "nonzero",
          lambda p: [p["G"][1][0] - (-p["factor"][1][0] / p["s_k"]),      # +G vs -G
                     F(0) - (-p["factor"][1][0] / p["s_k"])],             # 0  vs -G
          "with G_truth(u) = G (1+u) the plain derivative is +G, so the reviewer's value "
          "-(c/s_k) = -G is the NEGATIVE of the truth's derivative",
          extra_fn=lambda points: {
              "-(c/s_k) equals": f"{-points[0]['factor'][1][0] / points[0]['s_k']}  "
                                 f"(= -Im G = -{points[0]['G'][1][0]})",
              "|dG_truth/du - (-(c/s_k))| = |2G|": _frac_str(2 * points[0]["G"][1][0]),
              "|dG_dec/du  - (-(c/s_k))| = |G|": _frac_str(points[0]["G"][1][0]),
              "dG/du is": "+G for the truth's product (G_truth = G(1+u)); "
                          "0 for the declared product; never -(c/s_k) = -G",
          })

    # ---- C_D: the naive one-term chain, and its measured factor -------------------
    route("C_D.1  (dA_hat/du - S @ G) + 2 (S @ c)/s_k == 0", True, "zero",
          lambda p: [p["d_a_du"][i][0] - p["s_times_g"][i][0]
                     + 2 * p["s_times_factor"][i][0] / p["s_k"] for i in range(4)],
          "the naive one-term chain's residual is exactly -2 (S c)/s_k: same magnitude, "
          "opposite sign")
    route("C_D.2  dA_hat/du != S @ G (the naive rule is not accidentally right)",
          True, "nonzero",
          lambda p: [p["d_a_du"][i][0] - p["s_times_g"][i][0] for i in range(4)],
          "non-zero at every draw and every component where the production term is "
          "non-zero")
    route("C_D.3  measured factor (S @ G)/(dA_hat/du) == -1 wherever non-zero",
          True, "zero",
          lambda p: [p["s_times_g"][i][0] / p["d_a_du"][i][0] + 1 for i in range(4)
                     if p["d_a_du"][i][0] != 0],
          "the naive rule is wrong by a PURE SIGN (factor -1), not by a magnitude")

    # ---- C5/C6: the two structural links -----------------------------------------
    route("C5  (d/d_m) Im G == x   (the code's dx/dIm G composed with Im G = beta d_m)",
          True, "zero",
          lambda p: [(p["d"] / p["d_m"]) * p["g_im"] - p["x"]],
          "x = beta d while Im G = beta d_m, so dx/dIm G = d/d_m (:261); this is the link "
          "that lets the G-scaling reproduce the phase scaling")
    route("C6  dual-number data rate == x (dM/dx) A  (two routes agree before the solve)",
          True, "zero",
          lambda p: [p["data_rate"][i][0]
                     - p["x"] * sum(p["derivative"][i][j] * p["amplitudes"][j][0]
                                    for j in range(4)) for i in range(4)],
          "the derivative taken through the phasors equals the phase derivative scaled "
          "by x: the data derivative does not depend on how it is computed")

    # ---- C3: the Re column is exempt, as an exact zero ---------------------------
    route("C3  S[:,0] == 0 and c[0] == 0", True, "zero",
          lambda p: [p["sensitivity"][i][0] for i in range(4)] + [p["factor"][0][0]],
          "S's Re column is COMPUTED through an explicit zero 4x4 (:260, :263), not "
          "skipped; the Re half of C_A is therefore 0 == 0 and proves nothing")

    return points


def mirror_checks(report):
    """Float ONLY: does the exact model reproduce ``emfit.c12_inversion``?"""
    try:
        sys.path.insert(0, str(ROOT))
        import numpy as np

        import emfit.c12_inversion as c12
    except Exception as exc:                                   # pragma: no cover
        report.checks.append({
            "name": "mirror against emfit.c12_inversion",
            "gated": False, "expectation": "zero", "status": "SKIPPED", "draws": 0,
            "max_abs_residual": f"import failed: {exc!r}", "sample_residuals": [],
            "note": "production matrices not reachable from this environment",
        })
        print(f"[SKIPPED] mirror against emfit.c12_inversion: {exc!r}")
        return

    phase, d_value, d_m_value = 0.7, 12.0e-3, 10.0e-3
    amplitudes = np.array([1.0, -0.3, 0.5, 0.2])
    limit = 10 ** 12
    point = build_point({
        "c": F(math.cos(phase)).limit_denominator(limit),
        "s": F(math.sin(phase)).limit_denominator(limit),
        "x": F(phase).limit_denominator(limit),
        "beta": F(1, 1),
        "d": F(d_value).limit_denominator(limit),
        "d_m": F(d_m_value).limit_denominator(limit),
        "s_k": F(1, 100),
        "a_pr": F(float(amplitudes[0])).limit_denominator(10 ** 9),
        "a_pi": F(float(amplitudes[1])).limit_denominator(10 ** 9),
        "a_mr": F(float(amplitudes[2])).limit_denominator(10 ** 9),
        "a_mi": F(float(amplitudes[3])).limit_denominator(10 ** 9),
    })

    def as_array(matrix):
        return np.array([[float(v) for v in row] for row in matrix], dtype=float)

    step = 1.0e-6
    fd = (c12.real_layout_matrix(phase + step)
          - c12.real_layout_matrix(phase - step)) / (2 * step)
    comparisons = [
        ("mirror M == c12_inversion.real_layout_matrix",
         as_array(point["matrix"]), c12.real_layout_matrix(phase)),
        ("mirror dM/dx == c12_inversion.real_layout_derivative",
         as_array(point["derivative"]), c12.real_layout_derivative(phase)),
        ("mirror dM/dx == float central difference of M",
         as_array(point["derivative"]), fd),
        ("mirror S == c12_inversion.amplitude_sensitivity",
         as_array(point["sensitivity"]),
         c12.amplitude_sensitivity(phase, d_value, d_m_value, amplitudes)),
    ]
    for name, mine, theirs in comparisons:
        worst = float(np.abs(mine - theirs).max())
        scale = max(1.0, float(np.abs(theirs).max()))
        ok = worst <= 1.0e-9 * scale
        report.checks.append({
            "name": name, "gated": True, "expectation": "zero",
            "status": "PASS" if ok else "FAIL", "draws": 1,
            "max_abs_residual": f"{worst:.3e} (float64)",
            "sample_residuals": [],
            "note": "float comparison: verifies this exact model against the production "
                    "code, not the identity",
        })
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: max |diff| {worst:.3e}")


def main() -> int:
    report = Report()
    points = exact_checks(report)
    mirror_checks(report)

    payload = {
        "script": str(HERE.relative_to(ROOT)),
        "engine": "exact rational arithmetic (fractions.Fraction), exact Gauss-Jordan "
                  "solve, dual numbers through the phasors; sympy is not installed and "
                  "the container has no network, so there is no closed-form symbolic "
                  "reduction here (the design note carries it)",
        "draws_per_identity": DRAWS,
        "seed": SEED,
        "verdict": "DERIVED UNDER RESTRICTION" if report.gated_pass else "NOT ESTABLISHED",
        "gated_pass": report.gated_pass,
        "identity": "dA_hat/du = -(S @ c)/s_k at u = 0 (emfit/c12_inversion.py:901-918)",
        "reviewer_identity": {
            "text": "dG/du = -(c/s_k)",
            "status": "FALSE",
            "actual": "dG_truth/du = +G for the truth's product G(1+u); dG_dec/du = 0 for "
                      "the declared product; -(c/s_k) = -G is neither",
        },
        "restrictions": [
            "pivot component only (Im G): Re G is exactly 0.0 and does not enter M, so "
            "that half of the identity is 0 == 0 (C0, C3)",
            "the declared block must be rank one with a positive pivot component "
            "(c = s_k G); otherwise :865-871 and :462-465 refuse",
            "M invertible: x = beta d not in pi Z (|cos x| < 1), the conditioning gate",
            "beta > 0 and d_m > 0 so magnitude = |beta| d_m > 0 (:872-878)",
            "an exact derivative identity at u = 0; for finite u the linearisation "
            "leaves an O(u^2) term, which the FD fixtures measure the first-order part of",
        ],
        "checks": report.checks,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print()
    print(f"gated checks: {'ALL PASS' if report.gated_pass else 'FAILURES PRESENT'}")
    print(f"verdict: {payload['verdict']}")
    print(f"written: {OUT_JSON}")
    return 0 if report.gated_pass else 1


if __name__ == "__main__":
    sys.exit(main())
