"""C12 -- a lossless MODEL/SYNTHETIC beta supply, and the declared covariance it carries.

What this module IS: a supplier.  It takes a declared frequency band and a callable that
returns one tracked 2D eigenvalue mode per frequency, and it hands back a
:class:`GammaSupply` -- a frozen, validated bundle of the propagation constant ``beta``,
the product ``G = i beta d`` in the interleaved real layout of the C12 contract, and the
DECLARED model covariance of that product.  Nothing here inverts a measurement.

What it is NOT, stated so that no reader has to infer it:

* It is a LABELLED SYNTHETIC SUPPLY.  The label is ``MODEL/SYNTHETIC`` and nothing else
  is accepted; ``MEASURED`` is refused with ``SUPPLIER_LABEL_NOT_MODEL_SYNTHETIC``.
* It PASSES NO GATE.  No C12 gate is evaluated anywhere in this module.  The object it
  builds is an input to a gate that does not exist yet.
* It IS NOT MEASURED DATA.  Every number is either computed from the caller's solver or
  DECLARED below; none was acquired from a structure.
* It is NOT PHYSICAL VALIDATION.  Agreement with it tests software, not the world.
* No lossy claim is made or permitted anywhere in the object.

Specification: ``docs/design/c12_beta_supplier_spec.md`` (frozen, 187 lines).  Section 2
fixes the model ``alpha(f) := 0``, ``gamma = g = i beta``, ``G = i beta d``; section 3 the
band and the beta source; section 4 the synthetic error model; section 5 the lineage,
independence basis and label; section 6 the refusal vocabulary.

The constraint, and why ``Re G`` is a constant zero
--------------------------------------------------
``alpha(f) := 0`` for every ``f`` in the declared band, so ``Re G_k = 0`` identically --
by the constraint, NOT by measurement (spec section 2).  ``alpha`` has no uncertainty
term either: ``s_alpha_rel = 0`` and none is invented.  Read ``Re G`` through
:meth:`GammaSupply.real_product_G`, whose docstring says so in those words; the field
``lossy_claimed`` is ``False`` on every object this module constructs so nothing
downstream can read a measured attenuation out of it.

Layout: ``x`` is the stacked real vector of length ``2 n_freq`` with ``x[2k] = Re G_k``
(exactly ``0.0``) and ``x[2k+1] = Im G_k = beta_k d``; ``cov_product_G`` is the
``(2 n_freq, 2 n_freq)`` covariance of that vector under the declared model.  The Re-Re
and Re-Im blocks are exactly zero: that zero alpha-beta correlation is declared by the
lossless constraint, not assumed away (spec section 4).

Beta source (spec section 3)
---------------------------
``beta`` comes from the 2D eigenvalue route: ``solve_modes`` (emfit/mode2d.py:1034-1044)
with ``k0_from_freq`` (emfit/mode2d.py:1026), and this module reads ``Mode2D.beta`` and
``Mode2D.residual`` (emfit/mode2d.py:646-656, field at :728).  ``beta`` is ``None`` at and
below cutoff (emfit/mode2d.py:646-653), so such a bin is not supplied.  The band is the
half-open interval ``[f_lo, f_hi)`` with ``n_freq`` uniform bins, the outermost bin at
each end excluded (edge-exclusion margin), every residual at most the tolerance, and at
least three supplied bins.  Where the tracked mode is not identifiable the bin is NOT
supplied and this module raises ``SUPPLIER_BAND_EDGE_UNIDENTIFIABLE``: it does not
extrapolate, does not interpolate across a gap, and does not fall back to another
candidate.

Narrowing, stated rather than hidden: spec section 3 item 4 asks the supplier to validate
that the material is real (``eps_r``, ``mu_r`` real, ``mu_r = 1.0``) *before* the solve
call.  This interface never sees the material -- the solve callable closes over it -- so
that validation cannot be performed here and is the caller's.  It is not silently
skipped: this paragraph is the whole of what this module can say about it.

Refusal vocabulary: exactly the eleven codes of spec section 6
-------------------------------------------------------------
:data:`REFUSAL_CODES`, in spec order, and :class:`GammaSupplyRefused` accepts nothing
outside it -- an unknown code is a programming error and raises ``ValueError``.
:class:`IndependenceNotAuthorised` is deliberately NOT a twelfth code: ``RECORD_IDS_
DISJOINT_ONLY`` authorises no combined figure because nothing is wrong with either
supply, so the refusal is a property of the declaration, not a defect to name in the
data vocabulary.

``ValueError`` is for interface misuse -- a declaration the interface does not accept
(a negative relative uncertainty, a non-positive correlation length or thickness, a
non-positive ``mu_r``-like parameter, a stacked vector that does not follow from the
declared ``beta`` and ``d``).  The house precedent for that split is
``Mode2D.__post_init__``, which raises ``ValueError`` for a ``beta``/``beta_sq`` pair
that contradicts itself (emfit/mode2d.py:763-771).  No twelfth code is invented for any
of it.

Declared, not derived
--------------------
Every value below is DECLARED (spec section 4 table); none has a derivation in the tree.
They are module constants so a test can assert the specification's table rather than
trust a literal sprinkled through the builder, and so a reader can see that they are
judgements.  :func:`build_gamma_supply` takes the three sigmas as REQUIRED arguments and
never defaults them: a caller must state its declaration at the call site.

Test integrity: "Expected values only; no deleted assertions; no `in` used for `==`; no
skips, xfails or conditional skips; no loosened tolerances."  Tests:
tests/test_c12_beta_supplier.py.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from numbers import Real
from typing import Callable, FrozenSet, Tuple

import numpy as np


# ----------------------------------------------------------------------
# the refusal vocabulary (spec section 6, in spec order)
# ----------------------------------------------------------------------
GAMMA_HAS_NO_UNCERTAINTY = "GAMMA_HAS_NO_UNCERTAINTY"
GAMMA_HAS_NO_LINEAGE = "GAMMA_HAS_NO_LINEAGE"
GAMMA_LINEAGE_OVERLAPS_RECORD = "GAMMA_LINEAGE_OVERLAPS_RECORD"
LOSSY_CASE_NOT_AUTHORISED = "LOSSY_CASE_NOT_AUTHORISED"
GAMMA_COV_SHAPE_MISMATCH = "GAMMA_COV_SHAPE_MISMATCH"
GAMMA_COV_NOT_SYMMETRIC = "GAMMA_COV_NOT_SYMMETRIC"
GAMMA_COV_NOT_PSD = "GAMMA_COV_NOT_PSD"
GAMMA_COV_NOT_FINITE = "GAMMA_COV_NOT_FINITE"
GAMMA_BAND_MISMATCH = "GAMMA_BAND_MISMATCH"
SUPPLIER_BAND_EDGE_UNIDENTIFIABLE = "SUPPLIER_BAND_EDGE_UNIDENTIFIABLE"
SUPPLIER_LABEL_NOT_MODEL_SYNTHETIC = "SUPPLIER_LABEL_NOT_MODEL_SYNTHETIC"

#: The whole refusal vocabulary of C12, in spec order.  :class:`GammaSupplyRefused`
#: accepts nothing outside this tuple, and no twelfth code exists.
REFUSAL_CODES: Tuple[str, ...] = (
    GAMMA_HAS_NO_UNCERTAINTY,
    GAMMA_HAS_NO_LINEAGE,
    GAMMA_LINEAGE_OVERLAPS_RECORD,
    LOSSY_CASE_NOT_AUTHORISED,
    GAMMA_COV_SHAPE_MISMATCH,
    GAMMA_COV_NOT_SYMMETRIC,
    GAMMA_COV_NOT_PSD,
    GAMMA_COV_NOT_FINITE,
    GAMMA_BAND_MISMATCH,
    SUPPLIER_BAND_EDGE_UNIDENTIFIABLE,
    SUPPLIER_LABEL_NOT_MODEL_SYNTHETIC,
)


# ----------------------------------------------------------------------
# the declared labels and form declarations
# ----------------------------------------------------------------------
#: MODEL/SYNTHETIC: admissible for software-only development and qualification and never
#: as a measured input (docs/handover/te_review_v9_request.md:211).
LABEL_MODEL_SYNTHETIC = "MODEL/SYNTHETIC"

#: The only admissible label.  ``MEASURED``, ``MODEL``, ``SYNTHETIC``, ``CODE`` and
#: ``ALGEBRA`` are all "anything else" in the spec section 6 table and are refused.
ADMISSIBLE_LABELS: FrozenSet[str] = frozenset({LABEL_MODEL_SYNTHETIC})

#: The lineage class of a supply whose beta comes from the 2D model and nothing else
#: (spec section 5).  An empty lineage set is admissible for this class.
DERIVATION_CLASS_ANALYTIC_MODEL = "ANALYTIC_MODEL"

#: Declines ``SHARED_CHANNELS_DECLARED_DISJOINT``: the five channels have not been
#: checked against anything, so claiming them disjoint would be a false statement about
#: an unchecked quantity.  This basis authorises NO combined figure (spec section 5).
INDEPENDENCE_BASIS_RECORD_IDS_DISJOINT_ONLY = "RECORD_IDS_DISJOINT_ONLY"

#: The within-frequency 2x2 block is exactly diagonal, which the contract requires to be
#: declared as one (docs/handover/te_review_v9_request.md:209).
PRODUCT_FORM_DIAGONAL_PRODUCT = "DIAGONAL_PRODUCT"

#: The two rank-1 terms make every cross-frequency entry non-zero, so ``INDEPENDENT_BINS``
#: would be false (spec section 4).
FREQ_BIN_CORRELATION_CORRELATED_BINS = "CORRELATED_BINS"


# ----------------------------------------------------------------------
# the declared error model (spec section 4 table) -- declared, not derived
# ----------------------------------------------------------------------
#: DECLARED, NOT DERIVED: one physical dimension, fully correlated across the band.
#: Completion test: measured thickness plus uncertainty.
DECLARED_SIGMA_D_REL = 1.0e-3

#: DECLARED, NOT DERIVED: the discretisation systematic, an OU kernel in frequency.
#: Completion test: mesh convergence sweep (spec section 4).
DECLARED_SIGMA_REL_DISC = 1.0e-4

#: DECLARED, NOT DERIVED: the unknown distance between the 2D cross-section model and the
#: structure it stands in for.  One number, fully correlated across the band.  Completion
#: test: model-vs-reference comparison.
DECLARED_SIGMA_REL_CLASS = 1.0e-2

#: DECLARED, NOT DERIVED: ``L = 0.25 * (f_hi - f_lo)``, i.e. the smooth error is assumed
#: to vary on the band scale.  Completion test: error-vs-frequency structure.
DECLARED_CORR_LEN_FRACTION = 0.25

#: DECLARED: ``Mode2D.residual`` at most this on every supplied bin (spec section 3
#: item 2).  A normalised eigenpair residual, not an error bound (emfit/mode2d.py:656).
DECLARED_RESIDUAL_TOLERANCE = 1.0e-8


# ----------------------------------------------------------------------
# tolerances that are ALGEBRA, not tunables (spec section 6)
# ----------------------------------------------------------------------
#: ``GAMMA_COV_NOT_SYMMETRIC``: asymmetry above this, relative to the largest entry.
SYMMETRY_TOLERANCE = 1.0e-12

#: ``GAMMA_COV_NOT_PSD``: smallest eigenvalue below ``-PSD_TOLERANCE * largest entry``.
PSD_TOLERANCE = 1.0e-12

#: Spec section 3 item 5: at least three supplied bins.
MIN_SUPPLIED_BINS = 3


class GammaSupplyRefused(Exception):
    """C12's refusal: one of :data:`REFUSAL_CODES`, plus prose naming the trigger.

    The code is a fixed vocabulary member (an unknown code is a programming error and
    raises ``ValueError``); the detail names the bin, field or value responsible.  No
    code is ever reused for a condition the spec table does not name.
    """

    def __init__(self, code: str, detail: str = "") -> None:
        if code not in REFUSAL_CODES:
            raise ValueError(f"{code!r} is not one of REFUSAL_CODES")
        self.code = code
        self.detail = detail
        super().__init__(code, detail)

    def __str__(self) -> str:
        return f"{self.code}: {self.detail}" if self.detail else self.code


class IndependenceNotAuthorised(Exception):
    """No combined figure is authorised.  A REFUSAL, not a defect in any supply.

    ``independence_basis`` is ``RECORD_IDS_DISJOINT_ONLY`` (spec section 5), which
    authorises NO combined figure: the five channels (CALIBRATION, CLOCK_OR_REFERENCE,
    MODEL_CLASS, GENERATOR, UPSTREAM_RECORD) have not been checked against anything.  The
    check that fails is the declaration itself, so this refusal carries the basis rather
    than a code from the section 6 vocabulary -- no twelfth code is invented for it.
    """

    def __init__(self, basis: str, detail: str = "") -> None:
        self.basis = basis
        self.detail = detail
        super().__init__(basis, detail)

    def __str__(self) -> str:
        return f"{self.detail} (independence_basis = {self.basis})" if self.detail else (
            f"combined figure not authorised by independence_basis = {self.basis}"
        )


# ----------------------------------------------------------------------
# small predicates -- no coercion anywhere
# ----------------------------------------------------------------------
def _is_finite_number(value) -> bool:
    """True when ``value`` is a finite real number other than a ``bool``."""
    return isinstance(value, Real) and not isinstance(value, bool) and math.isfinite(value)


def _require_count(value, name: str) -> int:
    """A non-negative integer argument, or ``ValueError`` (interface misuse)."""
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError(f"{name} must be a non-negative integer, got {value!r}")
    return int(value)


def _require_half_open_band(f_lo_hz, f_hi_hz) -> Tuple[float, float]:
    """``[f_lo, f_hi)`` as two floats, or ``GAMMA_BAND_MISMATCH``.

    Half-open means ``f_lo`` is inside the band and ``f_hi`` is not; a band whose ends are
    not finite, or which is inside out or empty, is not a band this supplier can carry.
    """
    if not _is_finite_number(f_lo_hz) or not _is_finite_number(f_hi_hz):
        raise GammaSupplyRefused(
            GAMMA_BAND_MISMATCH,
            f"band [{f_lo_hz!r}, {f_hi_hz!r}) is not two finite frequencies",
        )
    f_lo, f_hi = float(f_lo_hz), float(f_hi_hz)
    if not f_hi > f_lo:
        raise GammaSupplyRefused(
            GAMMA_BAND_MISMATCH,
            f"band [{f_lo!r}, {f_hi!r}) is inside out or empty: the half-open band "
            "requires f_hi > f_lo",
        )
    return f_lo, f_hi


def _require_declared_uncertainty(value, name: str) -> float:
    """A declared relative uncertainty: finite and not negative, or ``ValueError``.

    A declaration is the caller's to state and this module's to read, not to repair; a
    negative or non-finite one is not a declaration the interface accepts, and it names no
    spec section 6 code because it is a caller bug rather than a data condition.
    """
    if not _is_finite_number(value) or value < 0.0:
        raise ValueError(f"{name} must be a finite non-negative number, got {value!r}")
    return float(value)


def _require_declared_length(value, name: str) -> float:
    """A declared length (thickness, correlation length): finite and positive."""
    if not _is_finite_number(value) or value <= 0.0:
        raise ValueError(f"{name} must be a finite positive number, got {value!r}")
    return float(value)


def _check_beta_axis(beta: np.ndarray) -> None:
    """A supplied ``beta`` is finite and strictly positive on every supplied bin.

    ``beta`` is ``None`` at and below cutoff (emfit/mode2d.py:646-653), so a supplied bin
    carrying a non-propagating constant is a tracked mode this supplier could not
    identify -- the condition ``SUPPLIER_BAND_EDGE_UNIDENTIFIABLE`` names (spec section 3).
    """
    if not np.all(np.isfinite(beta)):
        raise GammaSupplyRefused(
            GAMMA_COV_NOT_FINITE,
            "the supplied beta axis contains a non-finite value",
        )
    if np.any(beta <= 0.0):
        bad = int(np.flatnonzero(beta <= 0.0)[0])
        raise GammaSupplyRefused(
            SUPPLIER_BAND_EDGE_UNIDENTIFIABLE,
            f"supplied bin {bad} carries beta = {float(beta[bad])!r}, which is not a "
            "positive propagating constant: the tracked mode is not identifiable there, "
            "and spec section 3 supplies no such bin",
        )


# ----------------------------------------------------------------------
# the declared covariance (spec section 4)
# ----------------------------------------------------------------------
def cov_product_g(
    freq_hz,
    beta,
    d_m,
    sigma_d_rel,
    sigma_rel_disc,
    sigma_rel_class,
    corr_len_hz,
) -> np.ndarray:
    """The declared ``(2n, 2n)`` covariance of the interleaved product vector ``x``.

    With ``u_k = beta_k d``, ``s_d = sigma_d_rel``, ``s_r = sigma_rel_disc``,
    ``s_c = sigma_rel_class`` and ``L = corr_len_hz``, for all ``i, j`` in the bins
    (spec section 4)::

        Cov(x[2i],   x[2j])   = 0
        Cov(x[2i],   x[2j+1]) = 0
        Cov(x[2i+1], x[2j+1]) = u_i u_j [ s_d^2 + s_c^2 + s_r^2 exp(-|f_i-f_j|/L) ]

    The three terms are PSD and are built separately and summed, never fused: the two
    rank-1 outer products ``s_d^2 u u^T`` and ``s_c^2 u u^T`` (fully correlated single
    unknowns) and the Schur product ``s_r^2 rho(f_i, f_j) u u^T`` with the OU kernel
    ``rho(f_i, f_j) = exp(-|f_i - f_j| / L)``, which is itself PSD.  A sum of PSD
    kernels is PSD, so no eigenvalue projection, clipping or repair step is needed -- and
    none is permitted.  The alpha term is absent because ``s_alpha_rel = 0`` by section 2.

    Returns a ``float64`` array whose even rows and columns are exactly ``0.0``.

    Raises
    ------
    GammaSupplyRefused
        ``GAMMA_COV_SHAPE_MISMATCH`` for a ``freq_hz``/``beta`` axis that is not two
        equal-length vectors; ``GAMMA_COV_NOT_FINITE`` for a non-finite frequency;
        ``SUPPLIER_BAND_EDGE_UNIDENTIFIABLE`` for a bin whose ``beta`` is not a positive
        propagating constant.
    ValueError
        For a declaration the interface does not accept: a negative or non-finite
        relative uncertainty, or a non-positive ``d_m`` or ``corr_len_hz``.
    """
    freq = np.asarray(freq_hz, dtype=float)
    b = np.asarray(beta, dtype=float)
    if freq.ndim != 1 or b.ndim != 1 or freq.size != b.size:
        raise GammaSupplyRefused(
            GAMMA_COV_SHAPE_MISMATCH,
            f"freq_hz has shape {freq.shape} and beta has shape {b.shape}: the covariance "
            "is defined only for two equal-length one-dimensional axes",
        )
    n = int(freq.size)
    if n < 1:
        raise GammaSupplyRefused(
            GAMMA_COV_SHAPE_MISMATCH,
            "the frequency axis is empty, so there is no product vector to declare a "
            "covariance for",
        )
    d = _require_declared_length(d_m, "d_m")
    s_d = _require_declared_uncertainty(sigma_d_rel, "sigma_d_rel")
    s_r = _require_declared_uncertainty(sigma_rel_disc, "sigma_rel_disc")
    s_c = _require_declared_uncertainty(sigma_rel_class, "sigma_rel_class")
    corr_len = _require_declared_length(corr_len_hz, "corr_len_hz")
    if not np.all(np.isfinite(freq)):
        raise GammaSupplyRefused(
            GAMMA_COV_NOT_FINITE,
            "the frequency axis contains a non-finite value",
        )
    _check_beta_axis(b)

    u = b * d
    outer = np.outer(u, u)
    thickness = outer * (s_d * s_d)
    model_class = outer * (s_c * s_c)
    rho = np.exp(-np.abs(np.subtract.outer(freq, freq)) / corr_len)
    discretisation = outer * (s_r * s_r * rho)

    odd_block = thickness + model_class + discretisation
    cov = np.zeros((2 * n, 2 * n), dtype=float)
    cov[1::2, 1::2] = odd_block
    return cov


# ----------------------------------------------------------------------
# the band driver (spec section 3)
# ----------------------------------------------------------------------
@dataclass(frozen=True, eq=False)
class BetaBand:
    """The bins the band driver supplied: accepted axis, beta, and what it excluded.

    ``freq_hz`` and ``beta`` are the ACCEPTED bins only, in increasing frequency.
    ``excluded_bins`` records ``(bin index, frequency, reason)`` for the outermost bins
    the edge-exclusion margin removed, so the exclusion is auditable rather than silent.
    ``candidate_residuals`` carries each mode's full candidate-residual tuple for the same
    reason (spec section 3 item 2: the audit trail is carried, not scored).
    """

    freq_hz: np.ndarray
    beta: np.ndarray
    residuals: Tuple[float, ...]
    candidate_residuals: Tuple[Tuple[float, ...], ...]
    excluded_bins: Tuple[Tuple[int, float, str], ...]
    band: Tuple[float, float]
    n_freq_requested: int
    edge_margin_bins: int
    residual_tolerance: float

    def __post_init__(self) -> None:
        n = int(np.asarray(self.beta).size)
        if int(np.asarray(self.freq_hz).size) != n:
            raise ValueError(
                f"freq_hz has {int(np.asarray(self.freq_hz).size)} bins and beta has {n}"
            )
        if len(self.residuals) != n or len(self.candidate_residuals) != n:
            raise ValueError(
                f"beta has {n} bins but residuals/candidate_residuals have "
                f"{len(self.residuals)}/{len(self.candidate_residuals)}"
            )

    @property
    def n_freq(self) -> int:
        """Number of SUPPLIED bins (the requested count minus both margins)."""
        return int(np.asarray(self.beta).size)


def beta_band(
    solve: Callable[[float], object],
    *,
    f_lo_hz: float,
    f_hi_hz: float,
    n_freq: int,
    residual_tolerance: float,
    edge_margin_bins: int,
) -> BetaBand:
    """Drive ``solve`` over ``n_freq`` uniform bins in ``[f_lo, f_hi)`` and accept a band.

    ``solve(freq_hz)`` must return an object carrying ``beta`` (``None`` at or below
    cutoff, ``emfit/mode2d.py:646-653``) and ``residual`` (``emfit/mode2d.py:656``), i.e.
    a ``Mode2D``; ``candidate_residuals`` is carried through when present.

    Every bin of the grid is solved and checked, and only then are the outermost
    ``edge_margin_bins`` bins at each end excluded from the accepted axis, so no supplied
    bin sits within one bin width of ``f_lo`` or ``f_hi`` (spec section 3 item 3) while a
    band-edge bin that is not identifiable still refuses.

    There is no interpolation, no extrapolation, no gap-filling and no candidate fallback.
    A bin whose mode is not identifiable -- ``beta`` absent or not strictly positive, or a
    residual above ``residual_tolerance`` or not finite -- raises
    ``SUPPLIER_BAND_EDGE_UNIDENTIFIABLE`` naming the bin, edge or interior, and the
    frequency.  An interior failure refuses the same way: the spec names one code for
    "the tracked mode is not identifiable" and this module does not invent another.

    ``n_freq`` counts the requested grid, not the supplied bins.  Fewer than
    :data:`MIN_SUPPLIED_BINS` bins left after both margins is
    ``GAMMA_BAND_MISMATCH`` (spec section 3 item 5), not a short supply.
    """
    f_lo, f_hi = _require_half_open_band(f_lo_hz, f_hi_hz)
    n_grid = _require_count(n_freq, "n_freq")
    margin = _require_count(edge_margin_bins, "edge_margin_bins")
    if not callable(solve):
        raise ValueError(f"solve must be callable, got {type(solve).__name__}")
    if not _is_finite_number(residual_tolerance) or residual_tolerance <= 0.0:
        raise ValueError(
            f"residual_tolerance must be a finite positive number, got {residual_tolerance!r}"
        )
    if n_grid < 1:
        raise GammaSupplyRefused(
            GAMMA_BAND_MISMATCH,
            f"requested band [{f_lo!r}, {f_hi!r}) with n_freq = {n_grid} has no bins",
        )
    supplied = n_grid - 2 * margin
    if supplied < MIN_SUPPLIED_BINS:
        raise GammaSupplyRefused(
            GAMMA_BAND_MISMATCH,
            f"n_freq = {n_grid} with an edge-exclusion margin of {margin} bin(s) leaves "
            f"{supplied} supplied bins, below the {MIN_SUPPLIED_BINS} that spec section 3 "
            "item 5 requires",
        )

    width = f_hi - f_lo
    freq = f_lo + width * (np.arange(n_grid, dtype=float) / float(n_grid))
    beta = np.empty(n_grid, dtype=float)
    residuals = []
    candidate_residuals = []
    for k in range(n_grid):
        f_k = float(freq[k])
        mode = solve(f_k)
        if not hasattr(mode, "beta") or not hasattr(mode, "residual"):
            raise ValueError(
                f"solve returned {type(mode).__name__} at f = {f_k!r} Hz, which carries "
                "no beta/residual: a Mode2D is expected (emfit/mode2d.py:646-656)"
            )
        at_edge = "band-edge bin" if k in (0, n_grid - 1) else "interior bin"
        b_k = mode.beta
        if b_k is None:
            raise GammaSupplyRefused(
                SUPPLIER_BAND_EDGE_UNIDENTIFIABLE,
                f"{at_edge} {k} of {n_grid} at f = {f_k!r} Hz: beta is None, i.e. at or "
                "below cutoff (emfit/mode2d.py:646-653).  This supplier does not "
                "extrapolate, interpolate across the gap, or fall back to another "
                "candidate (spec section 3)",
            )
        if not _is_finite_number(b_k) or b_k <= 0.0:
            raise GammaSupplyRefused(
                SUPPLIER_BAND_EDGE_UNIDENTIFIABLE,
                f"{at_edge} {k} of {n_grid} at f = {f_k!r} Hz: beta = {b_k!r} is not a "
                "positive propagating constant, so the tracked mode is not identifiable "
                "there (spec section 3)",
            )
        r_k = mode.residual
        if not _is_finite_number(r_k) or r_k > residual_tolerance:
            raise GammaSupplyRefused(
                SUPPLIER_BAND_EDGE_UNIDENTIFIABLE,
                f"{at_edge} {k} of {n_grid} at f = {f_k!r} Hz: residual {r_k!r} exceeds "
                f"the tolerance {residual_tolerance!r}, so the tracked mode is not "
                "identifiable there (spec section 3 item 2)",
            )
        beta[k] = float(b_k)
        residuals.append(float(r_k))
        carried = getattr(mode, "candidate_residuals", ())
        candidate_residuals.append(tuple(float(v) for v in carried))

    excluded = []
    for k in list(range(margin)) + list(range(n_grid - margin, n_grid)):
        if k < margin:
            reason = (
                "excluded: within the edge-exclusion margin of f_lo "
                "(spec section 3 item 3)"
            )
        else:
            reason = (
                "excluded: within the edge-exclusion margin of f_hi "
                "(spec section 3 item 3)"
            )
        excluded.append((k, float(freq[k]), reason))
    excluded.sort(key=lambda item: item[0])

    keep = slice(margin, n_grid - margin)
    return BetaBand(
        freq_hz=np.array(freq[keep], dtype=float),
        beta=np.array(beta[keep], dtype=float),
        residuals=tuple(residuals[keep]),
        candidate_residuals=tuple(candidate_residuals[keep]),
        excluded_bins=tuple(excluded),
        band=(f_lo, f_hi),
        n_freq_requested=n_grid,
        edge_margin_bins=margin,
        residual_tolerance=float(residual_tolerance),
    )


# ----------------------------------------------------------------------
# the supply
# ----------------------------------------------------------------------
@dataclass(frozen=True, eq=False)
class GammaSupply:
    """A labelled synthetic beta supply, frozen and validated, never repaired.

    Compared by identity, because ``freq_hz``, ``beta``, ``g``, ``G`` and
    ``cov_product_G`` hold numpy arrays.  Fields, in the order the constructor takes
    them:

    ``freq_hz`` (n,) Hz, the supplied bins, strictly increasing inside ``band``;
    ``beta`` (n,) 1/m, finite and strictly positive on every supplied bin;
    ``d_m`` the thickness the product is taken over;
    ``g`` (n,) complex, exactly ``1j * beta`` -- the model is ``alpha(f) := 0``;
    ``G`` (2n,) the interleaved product, ``x[2k] = Re G_k`` exactly ``0.0`` and
    ``x[2k+1] = Im G_k = beta_k d``;
    ``cov_product_G`` (2n, 2n) the declared covariance of ``x`` (:func:`cov_product_g`);
    ``derivation_class`` ``ANALYTIC_MODEL``;
    ``derivation_source`` prose naming where the beta axis came from;
    ``lineage`` frozenset of record identities, EMPTY admissible and not an absence;
    ``independence_basis`` ``RECORD_IDS_DISJOINT_ONLY``, which authorises no combined
    figure;
    ``shared_channels_checked`` ``None``: no channel was checked, so none may be claimed
    disjoint;
    ``cross_covariance`` ``None``: no cross-record covariance is declared;
    ``product_form`` ``DIAGONAL_PRODUCT``; ``freq_bin_correlation`` ``CORRELATED_BINS``;
    ``label`` ``MODEL/SYNTHETIC`` and nothing else;
    ``lossy_claimed`` must be ``False``, on every object this module builds and on
    anything a caller passes;
    ``band`` the declared half-open ``(f_lo, f_hi)``;
    ``sigma_d_rel``, ``sigma_rel_disc``, ``sigma_rel_class``, ``corr_len_hz`` the
    declarations the covariance was built from, carried so a consumer can see them.

    ``__post_init__`` validates in this order, each condition with the code spec section 6
    gives it: the covariance is present (``GAMMA_HAS_NO_UNCERTAINTY``), then the shapes
    (``GAMMA_COV_SHAPE_MISMATCH``), the label
    (``SUPPLIER_LABEL_NOT_MODEL_SYNTHETIC``), the lossless constraint
    (``LOSSY_CASE_NOT_AUTHORISED``), the beta axis
    (``SUPPLIER_BAND_EDGE_UNIDENTIFIABLE`` / ``GAMMA_COV_NOT_FINITE``), the covariance's
    finiteness (``GAMMA_COV_NOT_FINITE``), symmetry (``GAMMA_COV_NOT_SYMMETRIC``),
    positive semidefiniteness (``GAMMA_COV_NOT_PSD``), the lineage field
    (``GAMMA_HAS_NO_LINEAGE``) and the band (``GAMMA_BAND_MISMATCH``).

    Nothing is clipped, symmetrised, coerced, projected or overwritten: an object either
    already was what the specification admits, or it does not exist.
    """

    freq_hz: np.ndarray
    beta: np.ndarray
    d_m: float
    g: np.ndarray
    G: np.ndarray
    cov_product_G: np.ndarray | None
    derivation_class: str
    derivation_source: str
    lineage: FrozenSet[str]
    independence_basis: str
    shared_channels_checked: Tuple[str, ...] | None
    cross_covariance: np.ndarray | None
    product_form: str
    freq_bin_correlation: str
    label: str
    lossy_claimed: bool
    band: Tuple[float, float]
    sigma_d_rel: float
    sigma_rel_disc: float
    sigma_rel_class: float
    corr_len_hz: float

    def __post_init__(self) -> None:
        # 1. The covariance must be present: an absent one is not a zero one.
        if self.cov_product_G is None:
            raise GammaSupplyRefused(
                GAMMA_HAS_NO_UNCERTAINTY,
                "cov_product_G is None: a supply with no declared covariance cannot be "
                "consumed as an uncertainty, and a zero covariance is a different claim",
            )
        # 2. Shapes, and every axis agreeing on n_freq.
        freq = np.asarray(self.freq_hz, dtype=float)
        beta = np.asarray(self.beta, dtype=float)
        if freq.ndim != 1 or beta.ndim != 1 or freq.size != beta.size:
            raise GammaSupplyRefused(
                GAMMA_COV_SHAPE_MISMATCH,
                f"freq_hz has shape {freq.shape} and beta has shape {beta.shape}: the "
                "supplied axis is one-dimensional and one length",
            )
        n = int(beta.size)
        g = np.asarray(self.g)
        if g.shape != (n,):
            raise GammaSupplyRefused(
                GAMMA_COV_SHAPE_MISMATCH,
                f"g has shape {g.shape}, expected ({n},) to match {n} frequency bins",
            )
        big_g = np.asarray(self.G, dtype=float)
        if big_g.shape != (2 * n,):
            raise GammaSupplyRefused(
                GAMMA_COV_SHAPE_MISMATCH,
                f"G has shape {big_g.shape}, expected ({2 * n},) for the interleaved "
                f"layout of {n} bins",
            )
        if not isinstance(self.cov_product_G, np.ndarray):
            raise GammaSupplyRefused(
                GAMMA_COV_SHAPE_MISMATCH,
                f"cov_product_G is {type(self.cov_product_G).__name__}, not a numpy "
                f"array of shape ({2 * n}, {2 * n})",
            )
        cov = self.cov_product_G
        if cov.shape != (2 * n, 2 * n):
            raise GammaSupplyRefused(
                GAMMA_COV_SHAPE_MISMATCH,
                f"cov_product_G has shape {cov.shape}, expected ({2 * n}, {2 * n}): "
                f"n_freq is {n}",
            )

        # 3. The label.  MEASURED is "anything else" here, and so is every other label.
        if self.label not in ADMISSIBLE_LABELS:
            raise GammaSupplyRefused(
                SUPPLIER_LABEL_NOT_MODEL_SYNTHETIC,
                f"label is {self.label!r}; this supplier is MODEL/SYNTHETIC only "
                f"(docs/handover/te_review_v9_request.md:211), admissible labels are "
                f"{sorted(ADMISSIBLE_LABELS)!r}",
            )

        # 4. The lossless constraint: no alpha anywhere, and no lossy claim.
        if self.lossy_claimed:
            raise GammaSupplyRefused(
                LOSSY_CASE_NOT_AUTHORISED,
                "lossy_claimed is True: no lossy claim is made or permitted anywhere in "
                "this specification (spec section 1 and section 7)",
            )
        if not np.array_equal(g, 1j * beta):
            raise GammaSupplyRefused(
                LOSSY_CASE_NOT_AUTHORISED,
                "g is not exactly 1j * beta: Re g IS alpha, and alpha(f) := 0 by the "
                "constraint of spec section 2, so a g that differs is claiming a loss "
                "this specification does not authorise",
            )
        if np.any(big_g[0::2] != 0.0):
            bad = int(np.flatnonzero(big_g[0::2] != 0.0)[0])
            raise GammaSupplyRefused(
                LOSSY_CASE_NOT_AUTHORISED,
                f"G[{2 * bad}] = {float(big_g[2 * bad])!r} is a non-zero Re G: Re G is "
                "zero BY THE CONSTRAINT alpha(f) := 0 (spec section 2), so a non-zero "
                "entry is an attenuation claim (spec section 6)",
            )

        # 5. The beta axis, and the product that must follow from it and d.
        _check_beta_axis(beta)
        d = _require_declared_length(self.d_m, "d_m")
        if not np.array_equal(big_g[1::2], beta * d):
            bad = int(np.flatnonzero(big_g[1::2] != beta * d)[0])
            raise ValueError(
                f"G[{2 * bad + 1}] = {float(big_g[2 * bad + 1])!r} is not exactly "
                f"beta[{bad}] * d_m = {float(beta[bad] * d)!r}: the interleaved product "
                "does not follow from the declared beta and thickness, which is a "
                "construction-site bug rather than a data condition (compare "
                "Mode2D.__post_init__, emfit/mode2d.py:763-771)"
            )

        # 6. The covariance's finiteness, symmetry and spectrum -- read, never repaired.
        if np.any(~np.isfinite(cov)) or np.any(np.diag(cov) < 0.0):
            if np.any(~np.isfinite(cov)):
                detail = "cov_product_G contains a non-finite entry"
            else:
                bad = int(np.flatnonzero(np.diag(cov) < 0.0)[0])
                detail = (
                    f"cov_product_G[{bad}, {bad}] = {float(cov[bad, bad])!r} is a "
                    "negative diagonal entry, so it is not a covariance"
                )
            raise GammaSupplyRefused(GAMMA_COV_NOT_FINITE, detail)
        largest = float(np.max(np.abs(cov)))
        asymmetry = float(np.max(np.abs(cov - cov.T)))
        if asymmetry > SYMMETRY_TOLERANCE * largest:
            raise GammaSupplyRefused(
                GAMMA_COV_NOT_SYMMETRIC,
                f"cov_product_G is not symmetric: max |C - C^T| = {asymmetry!r} exceeds "
                f"{SYMMETRY_TOLERANCE!r} times the largest entry {largest!r}.  This "
                "module does not symmetrise it",
            )
        smallest = float(np.min(np.linalg.eigvalsh(cov)))
        if smallest < -PSD_TOLERANCE * largest:
            raise GammaSupplyRefused(
                GAMMA_COV_NOT_PSD,
                f"cov_product_G is not positive semidefinite: smallest eigenvalue "
                f"{smallest!r} is below -{PSD_TOLERANCE!r} times the largest entry "
                f"{largest!r}.  No eigenvalue projection or clipping is permitted, so "
                "the object is refused instead of repaired",
            )

        # 7. The lineage field: present and empty is admissible, absent is not.
        if not isinstance(self.lineage, frozenset):
            raise GammaSupplyRefused(
                GAMMA_HAS_NO_LINEAGE,
                f"lineage is {type(self.lineage).__name__} ({self.lineage!r}), not a "
                "frozenset: the field is present and empty or present and non-empty, and "
                "only those two are the admissible cases (spec section 5)",
            )

        # 8. The band.
        if not isinstance(self.band, tuple) or len(self.band) != 2:
            raise GammaSupplyRefused(
                GAMMA_BAND_MISMATCH,
                f"band is {self.band!r}, not a (f_lo, f_hi) pair",
            )
        f_lo, f_hi = _require_half_open_band(self.band[0], self.band[1])
        if n < MIN_SUPPLIED_BINS:
            raise GammaSupplyRefused(
                GAMMA_BAND_MISMATCH,
                f"{n} supplied bin(s) is below the {MIN_SUPPLIED_BINS} that spec "
                "section 3 item 5 requires",
            )
        if np.any(freq < f_lo) or np.any(freq >= f_hi):
            bad = int(np.flatnonzero((freq < f_lo) | (freq >= f_hi))[0])
            raise GammaSupplyRefused(
                GAMMA_BAND_MISMATCH,
                f"supplied bin {bad} at f = {float(freq[bad])!r} Hz is not inside the "
                f"half-open band [{f_lo!r}, {f_hi!r}): f_hi is excluded and f_lo is not",
            )
        if np.any(np.diff(freq) <= 0.0):
            bad = int(np.flatnonzero(np.diff(freq) <= 0.0)[0])
            raise GammaSupplyRefused(
                GAMMA_BAND_MISMATCH,
                f"the supplied frequency axis does not increase: bin {bad + 1} at "
                f"{float(freq[bad + 1])!r} Hz does not exceed bin {bad} at "
                f"{float(freq[bad])!r} Hz, so the axis is not a grid over the band",
            )

        # Declarations carried for the consumer.  Read, not repaired.
        _require_declared_uncertainty(self.sigma_d_rel, "sigma_d_rel")
        _require_declared_uncertainty(self.sigma_rel_disc, "sigma_rel_disc")
        _require_declared_uncertainty(self.sigma_rel_class, "sigma_rel_class")
        _require_declared_length(self.corr_len_hz, "corr_len_hz")

    # -- the fields a consumer reads --------------------------------------
    @property
    def n_freq(self) -> int:
        """Number of supplied frequency bins."""
        return int(np.asarray(self.beta).size)

    def real_product_G(self) -> np.ndarray:
        """Re ``G`` for every bin: a constant zero, by the constraint, not by measurement.

        The model fixes ``alpha(f) := 0`` on the whole band (spec section 2), so
        ``Re G_k = 0`` identically and this accessor reads a constant zero.  It is not a
        measured attenuation, it carries no uncertainty, and it is not evidence of one:
        any non-zero value here would be refused at construction with
        ``LOSSY_CASE_NOT_AUTHORISED``.
        """
        return np.array(np.asarray(self.G, dtype=float)[0::2], dtype=float)

    def product_covariance(self) -> np.ndarray:
        """The declared covariance of the stacked product vector.

        Re-reads ``cov_product_G`` and refuses ``GAMMA_HAS_NO_UNCERTAINTY`` if the field
        has become absent, which spec section 6 lists as a check at the POINT OF
        CONSUMPTION.  The constructor already refuses ``None``, so this is the same
        predicate stated a second time where a consumer actually asks for the number.
        """
        if self.cov_product_G is None:
            raise GammaSupplyRefused(
                GAMMA_HAS_NO_UNCERTAINTY,
                "cov_product_G is None at the point of consumption: no covariance was "
                "declared, and a missing covariance is not a zero one",
            )
        return self.cov_product_G

    # -- the overlap refusal (spec section 5) ------------------------------
    def assert_no_record_overlap(self, record_identity: str) -> None:
        """Refuse ``GAMMA_LINEAGE_OVERLAPS_RECORD`` when the lineage holds a record.

        A record identity is ``rec-`` plus the first 32 hex characters of the SHA-256 of a
        canonical serialisation of the six C11 admission fields
        (docs/handover/te_review_v9_request.md:274); the overlap refusal is
        docs/handover/te_review_v9_request.md:484.  An empty lineage can never trigger
        this, which is exactly why the check is implemented and shown to fail on a
        non-empty set: a future lineage meets a check already exercised.
        """
        if not isinstance(record_identity, str) or not record_identity.strip():
            raise ValueError(
                f"record_identity must be a non-blank string, got {record_identity!r}"
            )
        if record_identity in self.lineage:
            raise GammaSupplyRefused(
                GAMMA_LINEAGE_OVERLAPS_RECORD,
                f"the lineage set contains {record_identity!r}, so this supply is not "
                "independent of that record: no combination with it is admissible",
            )

    def combined_product_covariance(self, other, *, record_identity: str) -> np.ndarray:
        """Refuse.  ``RECORD_IDS_DISJOINT_ONLY`` authorises NO combined figure.

        The refusal is the point of this method, not an error inside it.  This supplier
        declines to claim ``SHARED_CHANNELS_DECLARED_DISJOINT``: the five channels
        (CALIBRATION, CLOCK_OR_REFERENCE, MODEL_CLASS, GENERATOR, UPSTREAM_RECORD) have
        not been checked against anything, and claiming they are disjoint would be a
        false statement about an unchecked quantity (spec section 5).  So there is no
        return value this method could honestly produce, and it raises
        :class:`IndependenceNotAuthorised` after the overlap check has been made.

        The overlap check runs FIRST, so a lineage that does overlap a record is reported
        as that (``GAMMA_LINEAGE_OVERLAPS_RECORD``) rather than as the basis refusal: the
        overlapping case is a defect in the data, the basis case is not.
        """
        if not isinstance(other, GammaSupply):
            raise ValueError(
                f"other must be a GammaSupply, got {type(other).__name__}"
            )
        self.assert_no_record_overlap(record_identity)
        other.assert_no_record_overlap(record_identity)
        for supply in (self, other):
            if supply.independence_basis != INDEPENDENCE_BASIS_RECORD_IDS_DISJOINT_ONLY:
                raise ValueError(
                    "unknown independence_basis "
                    f"{supply.independence_basis!r}: this supplier knows exactly one, "
                    f"{INDEPENDENCE_BASIS_RECORD_IDS_DISJOINT_ONLY!r}"
                )
        raise IndependenceNotAuthorised(
            INDEPENDENCE_BASIS_RECORD_IDS_DISJOINT_ONLY,
            "no combined figure is authorised for a supply whose independence rests on "
            "disjoint record identities alone",
        )


# ----------------------------------------------------------------------
# the builder
# ----------------------------------------------------------------------
def build_gamma_supply(
    solve: Callable[[float], object],
    *,
    f_lo_hz: float,
    f_hi_hz: float,
    n_freq: int,
    d_m: float,
    sigma_d_rel: float,
    sigma_rel_disc: float,
    sigma_rel_class: float,
    residual_tolerance: float,
    edge_margin_bins: int,
    derivation_source: str,
    lineage: FrozenSet[str],
) -> GammaSupply:
    """Build one validated :class:`GammaSupply`: drive, declare, validate, return.

    Composition, in order: :func:`beta_band` drives the caller's solver over the half-open
    band and hands back the accepted axis; :func:`cov_product_g` builds the declared
    covariance from that axis, the thickness and the three sigmas; this function assembles
    ``g = 1j beta`` and the interleaved ``G``; the constructor then validates the whole
    thing and refuses anything the specification does not admit.

    The three relative uncertainties are REQUIRED arguments with no defaults, and so is
    every other parameter: a declaration is stated at the call site.  The constants
    :data:`DECLARED_SIGMA_D_REL`, :data:`DECLARED_SIGMA_REL_DISC`,
    :data:`DECLARED_SIGMA_REL_CLASS`, :data:`DECLARED_CORR_LEN_FRACTION` and
    :data:`DECLARED_RESIDUAL_TOLERANCE` record what the specification declares; this
    function reads none of them as a fallback, because a fallback would be a declaration
    the caller did not make.

    ``corr_len_hz`` is not a parameter: spec section 4 declares it as
    ``0.25 * (f_hi - f_lo)``, i.e. ``DECLARED_CORR_LEN_FRACTION`` times the band width, so
    the builder computes it from the band rather than letting a caller re-declare it.

    ``derivation_class`` is fixed to ``ANALYTIC_MODEL`` and ``lineage`` is taken from the
    caller, empty or not: an empty set is admissible for that class and is not an absence
    (spec section 5).  The label is ``MODEL/SYNTHETIC``, ``lossy_claimed`` is ``False``,
    ``shared_channels_checked`` and ``cross_covariance`` are ``None`` and the form
    declarations are ``DIAGONAL_PRODUCT`` / ``CORRELATED_BINS`` -- all of them fixed by the
    specification, none of them a caller choice.
    """
    f_lo, f_hi = _require_half_open_band(f_lo_hz, f_hi_hz)
    if not isinstance(derivation_source, str) or not derivation_source.strip():
        raise ValueError(
            "derivation_source must be non-blank prose naming where the beta axis came "
            f"from, got {derivation_source!r}"
        )
    if not isinstance(lineage, frozenset):
        raise ValueError(
            f"lineage must be a frozenset of record identities, got "
            f"{type(lineage).__name__}"
        )
    d = _require_declared_length(d_m, "d_m")
    s_d = _require_declared_uncertainty(sigma_d_rel, "sigma_d_rel")
    s_r = _require_declared_uncertainty(sigma_rel_disc, "sigma_rel_disc")
    s_c = _require_declared_uncertainty(sigma_rel_class, "sigma_rel_class")
    corr_len_hz = DECLARED_CORR_LEN_FRACTION * (f_hi - f_lo)

    banded = beta_band(
        solve,
        f_lo_hz=f_lo,
        f_hi_hz=f_hi,
        n_freq=n_freq,
        residual_tolerance=residual_tolerance,
        edge_margin_bins=edge_margin_bins,
    )
    freq = np.array(banded.freq_hz, dtype=float)
    beta = np.array(banded.beta, dtype=float)
    n = int(beta.size)

    cov = cov_product_g(freq, beta, d, s_d, s_r, s_c, corr_len_hz)
    stacked = np.zeros(2 * n, dtype=float)
    stacked[1::2] = beta * d

    return GammaSupply(
        freq_hz=freq,
        beta=beta,
        d_m=d,
        g=1j * beta,
        G=stacked,
        cov_product_G=cov,
        derivation_class=DERIVATION_CLASS_ANALYTIC_MODEL,
        derivation_source=derivation_source,
        lineage=lineage,
        independence_basis=INDEPENDENCE_BASIS_RECORD_IDS_DISJOINT_ONLY,
        shared_channels_checked=None,
        cross_covariance=None,
        product_form=PRODUCT_FORM_DIAGONAL_PRODUCT,
        freq_bin_correlation=FREQ_BIN_CORRELATION_CORRELATED_BINS,
        label=LABEL_MODEL_SYNTHETIC,
        lossy_claimed=False,
        band=(f_lo, f_hi),
        sigma_d_rel=s_d,
        sigma_rel_disc=s_r,
        sigma_rel_class=s_c,
        corr_len_hz=corr_len_hz,
    )
