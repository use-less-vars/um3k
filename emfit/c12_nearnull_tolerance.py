"""C12 -- the near-null acceptance tolerance the sampling design fixes by itself.

What this module IS: five pure functions over the recorded near-null coverage record.
Two of them compute the width that the record may legitimately be judged against -- the
worst-case standard error of the coverage estimate, and the band built from it -- and a
third records the estimate against that band.  A fourth computes a distribution-free
alternative of the same kind, and a fifth computes the width that is INADMISSIBLE on this
record, kept here precisely because an inadmissible width that EXCLUDES the observation
is what makes the admissible one decisive.

What this module is NOT, in words, because the words are the contract:

* It returns NO VERDICT.  A coverage inside :func:`near_null_band` is a NON-REJECTION of
  the declared model at the recorded sampling design.  It is not a certificate for the
  model, it is not a certificate for the curvature code that produced the prediction,
  and it is not a gate result: nothing here may be quoted as "calibrated".
* It READS NOTHING AND FITS NOTHING.  There is no I/O, no quantity loaded from anywhere,
  and no fitted constant: each function is a closed-form expression in its arguments, so
  every number in ``docs/design/c12_nearnull_tolerance.md`` can be recomputed by hand
  from the formula its function states.
* It installs NO THRESHOLD and retires none.  The record's gate stays OPEN; this module
  supplies a tolerance for review, never a verdict for quotation.

Why the width needs no correlation assumption
---------------------------------------------
The covered quantity is the fraction of the 32 bins lying inside their own 1-sigma
interval, averaged over the 4000 perturbation draws.  Let ``Y_t`` in [0, 1] be the
per-draw fraction (the number of inside bins for draw ``t``, divided by 32) and let
``p_hat = (1/N) sum_t Y_t`` with ``N = 4000``.  The DRAWS are independent -- each carries
its own perturbation -- but the 32 bins WITHIN one draw are dependent, because they all
share that single perturbation, exactly as the record's own S7 note says.

For any random variable supported on [0, 1] with mean ``p`` the variance obeys
``Var(Y) <= p (1 - p)`` (Bhatia-Davis / Popoviciu).  Independence across draws is all
that the variance of a mean needs, so

    Var(p_hat) = Var(Y) / N <= p (1 - p) / N,    SE(p_hat) <= sqrt(p (1 - p) / N),

and that upper bound -- :func:`worst_case_se` -- holds for EVERY within-draw correlation
structure: positive, negative, known or unknown.  It is therefore not an estimate of the
record's sampling scatter; it is an envelope the record's own draw-clustered standard
deviation may not exceed, so a coverage inside the band cannot be attributed to
clustering.

:func:`independence_halfwidth` is the width a reader gets by pretending the 128000 bin
indicators are independent trials.  It is NOT a tolerance for this record -- the 32 bins
of a draw share one perturbation, so that width is far too small -- and it is implemented
only so the inadmissibility can be shown numerically rather than asserted.

Reading the band after the fact
-------------------------------
The width is a function of ``p`` and ``N`` alone.  It cannot be widened or narrowed after
the coverage is seen without changing the model's prediction or the sample size, and
neither of those is a free parameter of this test.  The dependence that makes the
independence width inadmissible is verifiable in the generating loop itself, not assumed;
and the way to falsify a non-rejection is to recompute the SAME formula on an independent
seed, never to re-choose the formula.

House style: pure functions, ``from __future__ import annotations``, validation by
``ValueError`` at the interface, no clamping anywhere -- a coverage probability of exactly
0 or 1 is refused rather than nudged, because the width of a degenerate proportion is not
a small number, it is undefined.  Tests: ``tests/test_c12_nearnull_tolerance.py``, which
also carries the provenance of the constants used to instantiate these functions.
"""

from __future__ import annotations

import math
from numbers import Real


# ----------------------------------------------------------------------
# validation -- refuse, never repair
# ----------------------------------------------------------------------
def _probability(p: Real, name: str = "p") -> float:
    """Return ``p`` as a float, refusing anything outside the open interval (0, 1)."""
    if isinstance(p, bool) or not isinstance(p, Real):
        raise ValueError(f"{name} must be a real number strictly inside (0, 1), got {p!r}")
    value = float(p)
    if not math.isfinite(value) or not 0.0 < value < 1.0:
        raise ValueError(f"{name} must be a real number strictly inside (0, 1), got {p!r}")
    return value


def _count(n: int, name: str) -> int:
    """Return ``n``, refusing anything that is not an integer of at least 1."""
    if isinstance(n, bool) or not isinstance(n, int):
        raise ValueError(f"{name} must be an integer >= 1, got {n!r}")
    if n < 1:
        raise ValueError(f"{name} must be an integer >= 1, got {n!r}")
    return int(n)


def _positive(k: Real, name: str = "k") -> float:
    """Return ``k`` as a float, refusing anything that is not finite and positive."""
    if isinstance(k, bool) or not isinstance(k, Real):
        raise ValueError(f"{name} must be a finite number > 0, got {k!r}")
    value = float(k)
    if not math.isfinite(value) or value <= 0.0:
        raise ValueError(f"{name} must be a finite number > 0, got {k!r}")
    return value


# ----------------------------------------------------------------------
# the tolerance
# ----------------------------------------------------------------------
def worst_case_se(p: float, n_draws: int) -> float:
    """Upper bound on ``SE(p_hat)``: ``sqrt(p (1 - p) / n_draws)``.

    ``p`` is the per-bin coverage probability (or its estimate) and ``n_draws`` the number
    of independent perturbation draws entering the average.  The bound follows from
    ``Var(Y) <= p (1 - p)`` for a draw-level fraction ``Y`` supported on [0, 1] with mean
    ``p``, combined with ``Var(p_hat) = Var(Y) / n_draws``, which needs independence ACROSS
    draws and nothing else.  The 32 bins of one draw are dependent and that dependence
    CANNOT make the standard error exceed this value, so no correlation assumption enters
    the tolerance and none is estimated from the record.

    Raises ``ValueError`` unless ``p`` lies strictly inside (0, 1) and ``n_draws >= 1``.
    """
    prob = _probability(p)
    draws = _count(n_draws, "n_draws")
    return math.sqrt(prob * (1.0 - prob) / draws)


def near_null_band(p: float, n_draws: int, k: float = 2.0) -> tuple[float, float, float]:
    """The tolerance band ``(lo, hi, halfwidth)`` about ``p``: ``halfwidth = k * SE_worst``.

    ``lo = p - halfwidth`` and ``hi = p + halfwidth``, so the band is symmetric about the
    model's prediction by construction.  ``k = 2`` is the caller's choice of scale, not a
    property of the record: it is stated at the call site and never defaulted silently into
    a verdict.

    A coverage inside the band is a NON-REJECTION of the declared model at this sampling
    design.  It is not evidence that the model is right, and it is not evidence that the
    code producing the prediction is right; a width of two worst-case standard errors is
    exactly the width the design supports and no narrower claim is made.

    Raises ``ValueError`` unless ``p`` lies strictly inside (0, 1), ``n_draws >= 1`` and
    ``k > 0``.
    """
    prob = _probability(p)
    draws = _count(n_draws, "n_draws")
    scale = _positive(k)
    halfwidth = scale * math.sqrt(prob * (1.0 - prob) / draws)
    return (prob - halfwidth, prob + halfwidth, halfwidth)


def recorded_z(value: float, p: float, n_draws: int) -> float:
    """The recorded ``value`` expressed in worst-case standard errors: ``(value - p)/SE``.

    The denominator is :func:`worst_case_se`, so the number is deliberately CONSERVATIVE: a
    coverage recorded at ``z`` is at most ``z`` draw-clustered standard errors from ``p``,
    because the true standard error may be smaller than the bound.  Nothing here converts
    ``z`` into a p-value, a threshold or a verdict; a small ``z`` is a non-rejection.

    Raises ``ValueError`` unless ``value`` is finite and real, ``p`` lies strictly inside
    (0, 1) and ``n_draws >= 1``.
    """
    if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(float(value)):
        raise ValueError(f"value must be a finite real number, got {value!r}")
    se = worst_case_se(p, n_draws)
    return (float(value) - float(p)) / se


# ----------------------------------------------------------------------
# two comparison widths, one admissible and one not
# ----------------------------------------------------------------------
def hoeffding_halfwidth(n_draws: int, alpha: float = 0.05) -> float:
    """Distribution-free half-width ``sqrt(ln(2 / alpha) / (2 n_draws))`` at level ``alpha``.

    Hoeffding's inequality for a mean of independent variables supported on [0, 1].  It
    needs no variance at all, so it is even more assumption-free than
    :func:`worst_case_se` -- and correspondingly wider, because it is a finite-sample
    confidence statement rather than a standard error.  It is a CHECK on the band, not a
    replacement for it: the two answer different questions (how far an estimate may stray
    with probability ``1 - alpha``, versus how large its standard error can be).

    Raises ``ValueError`` unless ``n_draws >= 1`` and ``alpha`` lies strictly inside (0, 1).
    """
    draws = _count(n_draws, "n_draws")
    level = _probability(alpha, "alpha")
    return math.sqrt(math.log(2.0 / level) / (2.0 * draws))


def independence_halfwidth(
    value_scale_p: float, n_draws: int, n_bins: int, k: float = 2.0
) -> float:
    """The INADMISSIBLE width ``k * sqrt(p (1 - p) / (n_draws * n_bins))``.

    This is what a reader gets by treating the ``n_draws * n_bins`` bin indicators as
    independent Bernoulli trials.  They are not: one perturbation perturbs all ``n_bins``
    bins of a draw together, so the indicators within a draw are strongly dependent and the
    effective number of independent observations is nearer ``n_draws`` than
    ``n_draws * n_bins``.  The resulting width is too small by roughly ``sqrt(n_bins)`` and
    must never be quoted as this record's sampling uncertainty.

    It lives here for one reason: with the recorded numbers it EXCLUDES the observation,
    which shows that the admissibility question is not a matter of taste -- the wrong width
    decides the opposite way.  Raises ``ValueError`` unless ``value_scale_p`` lies strictly
    inside (0, 1), ``n_draws >= 1``, ``n_bins >= 1`` and ``k > 0``.
    """
    prob = _probability(value_scale_p, "value_scale_p")
    draws = _count(n_draws, "n_draws")
    bins = _count(n_bins, "n_bins")
    scale = _positive(k)
    return scale * math.sqrt(prob * (1.0 - prob) / (draws * bins))


__all__: tuple[str, ...] = (
    "hoeffding_halfwidth",
    "independence_halfwidth",
    "near_null_band",
    "recorded_z",
    "worst_case_se",
)
