"""Gate C11 -- an admitted two-plane record, and the declared properties it must carry.

C11 is an admittance contract on a record, not an inversion.  Nothing in this module
forms a characteristic impedance, a reflection coefficient, a forward/backward split,
or an estimate of a propagation constant; it checks that a two-plane record declares
enough for some later gate to attempt any of those honestly.

Every quantity here carries one of four labels: CODE (a predicate on declared fields,
into which no measured number enters), ALGEBRA (an exact expression over declared
numbers), MODEL/SYNTHETIC (a band or width that models rather than measures), or
MEASURED.  Nothing in this module, and nothing it produces, is MEASURED.

Test integrity: "Expected values only; no deleted assertions; no `in` used for `==`;
no skips, xfails, or conditional skips; no loosened tolerances."

``TwoPlaneRecord.skew_corrected`` is a refinement of the spec's field table
(``docs/design/c11_two_plane_acquisition_spec.md:41``): bullet 3 requires a declared
skew to be *corrected* rather than documented as correctable, and without a flag on
the record ``SKEW_IS_DECLARED_AND_UNCORRECTED`` would not be mechanically detectable.

``separation_m=None`` means "not supplied": no cross-check against the plane positions
is performed and the admitted separation is the derived one.  Whether a declared
separation should be mandatory is open question Q5 of the spec; this module does not
decide it.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from numbers import Real
from typing import Callable, Sequence, Tuple

import numpy as np


# MODEL/SYNTHETIC: the band is a model of where the planes stay distinguishable, never
# a measurement of it.  The label is a field of DistinguishabilityBand so a caller
# cannot relabel the band away from MODEL/SYNTHETIC except by passing a literal.
BAND_LABEL = "MODEL/SYNTHETIC"

# The whole refusal vocabulary of C11, in spec order.  TwoPlaneRecordRefused accepts
# nothing outside this tuple.
REFUSAL_CODES: tuple[str, ...] = (
    "PLANE_HAS_NO_GEOMETRIC_DEFINITION",
    "PLANES_ARE_NOT_DISTINCT",
    "FIELD_COMPONENT_DIFFERS_BETWEEN_PLANES",
    "RECORD_MIXES_FIELD_COMPONENTS",
    "TIME_GRIDS_DIFFER",
    "SKEW_IS_UNDECLARED",
    "SKEW_IS_DECLARED_AND_UNCORRECTED",
    "SPATIAL_SAMPLING_INCONSISTENT",
    "STENCIL_LOCATIONS_UNDOCUMENTED",
    "STENCIL_WEIGHTS_DO_NOT_SUM_TO_ONE",
    "STENCIL_OUTSIDE_RECORD",
    "SEPARATION_HAS_NO_UNCERTAINTY",
    "SEPARATION_UNCERTAINTY_IS_NOT_DECLARED",
    "SEPARATION_UNCERTAINTY_HAS_NO_BASIS",
    "SEPARATION_CONTRADICTS_PLANE_POSITIONS",
    "BAR_HANDED_TO_C11_IS_A_GAMMA_BAR",
    "LENGTH_UNCERTAINTY_UNITS_ARE_NOT_METRES",
    "BAND_NOT_COMPUTABLE",
    "BAND_IS_EMPTY",
    "BAND_WAS_ASSERTED_NOT_COMPUTED",
    "AMPLIFICATION_BUDGET_IS_NOT_DECLARED",
    "BETA_MODEL_HAS_NO_PROVENANCE",
)

# ALGEBRA, not a tunable: machine epsilon times a small factor covering the summation
# order of a handful of weights.  Stated as an expression so it can never be re-tuned.
STENCIL_WEIGHT_TOLERANCE = 8 * np.finfo(float).eps


class TwoPlaneRecordRefused(Exception):
    """C11's refusal: one of :data:`REFUSAL_CODES`, plus prose naming the trigger.

    The code is a fixed vocabulary member (an unknown code is a programming error and
    raises ``ValueError``); the detail names the plane, index or value responsible.
    """

    def __init__(self, code: str, detail: str = "") -> None:
        if code not in REFUSAL_CODES:
            raise ValueError(f"{code!r} is not one of REFUSAL_CODES")
        self.code = code
        self.detail = detail
        super().__init__(code, detail)

    def __str__(self) -> str:
        return f"{self.code}: {self.detail}" if self.detail else self.code


@dataclass(frozen=True)
class Plane:
    """One measurement plane, geometrically defined on the record's spatial grid.

    ``stencil_indices`` are grid indices and ``stencil_weights`` their dimensionless
    interpolation weights; ``spatial_step_m`` converts the stencil's index extent into
    metres, which is what bullet 1's distinctness test is made in.
    """

    label: str
    position_m: float
    stencil_indices: Tuple[int, ...]
    stencil_weights: Tuple[float, ...]
    spatial_step_m: float


@dataclass(frozen=True)
class LengthUncertainty:
    """A declared uncertainty on a length: a strictly positive width, and its basis.

    ``units`` is fixed to ``"m"``; any other unit string is refused, because a
    ``|Gamma|`` bar handed in as a length is a different claim, not a conversion.
    The type does not prove the basis -- that is the caller's prose to defend.
    """

    width: float
    basis: str
    units: str = "m"


@dataclass(frozen=True, eq=False)
class TwoPlaneRecord:
    """The record C11 admits: one component, two planes, one time grid, one trace.

    Frozen and compared by identity, because ``trace`` holds a numpy array.  The
    constructor refuses only bullet 2 (a blank component, or a trace that is not
    ``(2, sample_count)``); every other bullet is a predicate checked at admittance,
    so the record may exist while not yet being admitted.
    """

    component: str
    planes: Tuple[Plane, Plane]
    trace: np.ndarray
    time_step_s: float
    time_origin_s: float
    sample_count: int
    skew_s: float
    skew_bound_s: float | None = None
    separation_m: float | None = None
    separation_uncertainty: LengthUncertainty | None = None
    skew_corrected: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.component, str) or _is_blank(self.component):
            raise TwoPlaneRecordRefused(
                "FIELD_COMPONENT_DIFFERS_BETWEEN_PLANES",
                f"component is {type(self.component).__name__} {self.component!r}, not a "
                "single non-blank component label",
            )
        if not isinstance(self.trace, np.ndarray):
            raise TwoPlaneRecordRefused(
                "RECORD_MIXES_FIELD_COMPONENTS",
                f"trace is {type(self.trace).__name__}, not a numpy array of shape "
                "(2, sample_count)",
            )
        if self.trace.ndim != 2 or self.trace.shape[0] != 2:
            raise TwoPlaneRecordRefused(
                "RECORD_MIXES_FIELD_COMPONENTS",
                f"trace shape is {self.trace.shape}, expected (2, sample_count)",
            )


@dataclass(frozen=True)
class DistinguishabilityBand:
    """The frequency band over which the two planes remain distinguishable.

    ``f_lo_hz`` comes from the declared amplification budget, ``f_hi_hz`` from
    ``beta(f) * separation = pi``; ``beta_model_basis`` records where the SUPPLIED
    ``beta`` model came from.  The band is MODEL/SYNTHETIC and always computed.
    """

    f_lo_hz: float
    f_hi_hz: float
    beta_model_basis: str
    amplification_budget: float
    label: str = BAND_LABEL


def _is_blank(value) -> bool:
    """True when ``value`` is not a string, or is a string empty after stripping."""
    return not isinstance(value, str) or not value.strip()


def _is_finite_number(value) -> bool:
    """True when ``value`` is a finite real number other than a ``bool``."""
    return isinstance(value, Real) and not isinstance(value, bool) and math.isfinite(value)


def _looks_like_gamma_bar(value) -> bool:
    """Nominal type check: is ``value`` a C7/C8 ``|Gamma|`` bar?  No import, no value read.

    A hand-built ``UncertaintyBar(w, basis, "m")`` never passes through the C7 factory
    (``emfit/source_reflection.py:499-501``) and would sail past a unit-string test, so
    it is caught HERE, by type, before any value is read.
    """
    return (
        type(value).__name__ in {"UncertaintyBar", "AcceptanceBar"}
        and type(value).__module__ == "emfit.source_reflection"
    )


def _plane_half_width_m(plane: Plane) -> float:
    """Half the metre extent of a plane's stencil: half its index span times the step."""
    return 0.5 * (max(plane.stencil_indices) - min(plane.stencil_indices)) * plane.spatial_step_m


def derived_separation_m(planes: Sequence[Plane]) -> float:
    """The admitted separation, always derived from the two declared plane positions.

    A separately declared ``separation_m`` on the record is a cross-check and never an
    override, so this is the only value C11 reports.  A sequence that is not exactly
    two planes is not a pair of planes and is refused.
    """
    count = len(planes)
    if count != 2:
        raise TwoPlaneRecordRefused(
            "PLANE_HAS_NO_GEOMETRIC_DEFINITION",
            f"expected exactly two planes, got {count}",
        )
    return abs(planes[1].position_m - planes[0].position_m)


def _check_geometry(record: TwoPlaneRecord) -> float:
    """Bullet 1: two distinct, geometrically defined planes.  Returns the separation."""
    planes = record.planes
    count = len(planes)
    if count != 2:
        raise TwoPlaneRecordRefused(
            "PLANE_HAS_NO_GEOMETRIC_DEFINITION",
            f"expected exactly two planes, got {count}",
        )
    for plane in planes:
        label = plane.label
        if not _is_finite_number(plane.position_m):
            raise TwoPlaneRecordRefused(
                "PLANE_HAS_NO_GEOMETRIC_DEFINITION",
                f"plane {label!r}: position is not finite (got {plane.position_m!r})",
            )
        if not _is_finite_number(plane.spatial_step_m) or plane.spatial_step_m <= 0:
            raise TwoPlaneRecordRefused(
                "PLANE_HAS_NO_GEOMETRIC_DEFINITION",
                f"plane {label!r}: spatial step is not a finite positive number "
                f"(got {plane.spatial_step_m!r})",
            )
        if len(plane.stencil_indices) == 0:
            raise TwoPlaneRecordRefused(
                "PLANE_HAS_NO_GEOMETRIC_DEFINITION",
                f"plane {label!r}: stencil is empty: the plane has no geometric definition",
            )
        for index in plane.stencil_indices:
            if not isinstance(index, int) or isinstance(index, bool):
                raise TwoPlaneRecordRefused(
                    "PLANE_HAS_NO_GEOMETRIC_DEFINITION",
                    f"plane {label!r}: stencil index is not an integer (got {index!r})",
                )
        for weight in plane.stencil_weights:
            if not _is_finite_number(weight):
                raise TwoPlaneRecordRefused(
                    "PLANE_HAS_NO_GEOMETRIC_DEFINITION",
                    f"plane {label!r}: stencil weight is not finite (got {weight!r})",
                )
    separation = abs(planes[1].position_m - planes[0].position_m)
    half = _plane_half_width_m(planes[0]) + _plane_half_width_m(planes[1])
    if not separation > half:
        raise TwoPlaneRecordRefused(
            "PLANES_ARE_NOT_DISTINCT",
            f"separation {separation!r} m is not greater than the summed stencil "
            f"half-width {half!r} m: the two planes overlap",
        )
    return separation


def _check_component(record: TwoPlaneRecord) -> None:
    """Bullet 2: one component label, one trace row per plane.

    Defensive re-check only: the constructor already refuses both cases, so a record
    that exists has passed this.  Kept so admittance states every bullet in one order.
    """
    if _is_blank(record.component):
        raise TwoPlaneRecordRefused(
            "FIELD_COMPONENT_DIFFERS_BETWEEN_PLANES",
            f"component is {record.component!r}, not a single non-blank component label",
        )
    trace = record.trace
    if not isinstance(trace, np.ndarray) or trace.ndim != 2 or trace.shape[0] != 2:
        raise TwoPlaneRecordRefused(
            "RECORD_MIXES_FIELD_COMPONENTS",
            f"trace shape is {getattr(trace, 'shape', type(trace).__name__)}, "
            "expected (2, sample_count)",
        )


def _check_time(record: TwoPlaneRecord) -> None:
    """Bullet 3: one time step, one origin, one length, and any skew priced and removed."""
    if not _is_finite_number(record.time_step_s) or record.time_step_s <= 0:
        raise TwoPlaneRecordRefused(
            "TIME_GRIDS_DIFFER",
            f"time step {record.time_step_s!r} s is not a finite positive number",
        )
    if not _is_finite_number(record.time_origin_s):
        raise TwoPlaneRecordRefused(
            "TIME_GRIDS_DIFFER",
            f"time origin {record.time_origin_s!r} s is not finite",
        )
    if not isinstance(record.sample_count, int) or record.sample_count < 2:
        raise TwoPlaneRecordRefused(
            "TIME_GRIDS_DIFFER",
            f"sample count {record.sample_count!r} is not an integer of at least two",
        )
    if record.trace.shape[1] != record.sample_count:
        raise TwoPlaneRecordRefused(
            "TIME_GRIDS_DIFFER",
            f"trace has {record.trace.shape[1]} samples per plane but sample_count is "
            f"{record.sample_count}: two rows of different length are two time grids",
        )
    if not _is_finite_number(record.skew_s):
        raise TwoPlaneRecordRefused(
            "SKEW_IS_UNDECLARED",
            "the residual skew is not a finite number",
        )
    if record.skew_s != 0.0:
        bound = record.skew_bound_s
        if bound is None:
            raise TwoPlaneRecordRefused(
                "SKEW_IS_UNDECLARED",
                f"skew {record.skew_s!r} s is not zero and no skew_bound_s is declared",
            )
        if not _is_finite_number(bound) or not abs(record.skew_s) <= bound:
            raise TwoPlaneRecordRefused(
                "SKEW_IS_UNDECLARED",
                f"skew {record.skew_s!r} s is not within the declared bound {bound!r} s",
            )
        if not record.skew_corrected:
            raise TwoPlaneRecordRefused(
                "SKEW_IS_DECLARED_AND_UNCORRECTED",
                "a declared skew must be corrected in the recorded trace, not documented "
                "as correctable",
            )


def _check_stencils(record: TwoPlaneRecord) -> None:
    """Bullet 4: one spatial grid, and stencils documented, normalised and inside the record."""
    first, second = record.planes[0], record.planes[1]
    if first.spatial_step_m != second.spatial_step_m:
        raise TwoPlaneRecordRefused(
            "SPATIAL_SAMPLING_INCONSISTENT",
            f"spatial steps differ: plane {first.label!r} at {first.spatial_step_m!r} m, "
            f"plane {second.label!r} at {second.spatial_step_m!r} m",
        )
    for plane in record.planes:
        if len(plane.stencil_indices) != len(plane.stencil_weights) or len(plane.stencil_indices) == 0:
            raise TwoPlaneRecordRefused(
                "STENCIL_LOCATIONS_UNDOCUMENTED",
                f"plane {plane.label!r}: {len(plane.stencil_indices)} stencil indices and "
                f"{len(plane.stencil_weights)} weights",
            )
    for plane in record.planes:
        total = sum(plane.stencil_weights)
        if abs(total - 1.0) > STENCIL_WEIGHT_TOLERANCE:
            raise TwoPlaneRecordRefused(
                "STENCIL_WEIGHTS_DO_NOT_SUM_TO_ONE",
                f"plane {plane.label!r}: stencil weights sum to {total!r}, not to one",
            )
    for plane in record.planes:
        for index in plane.stencil_indices:
            if index not in range(record.sample_count):
                raise TwoPlaneRecordRefused(
                    "STENCIL_OUTSIDE_RECORD",
                    f"plane {plane.label!r}: stencil index {index!r} is outside "
                    f"range({record.sample_count})",
                )


def _check_separation(record: TwoPlaneRecord, derived_m: float) -> None:
    """Bullet 5, without the band: a declared uncertainty, and no contradiction with geometry."""
    uncertainty = record.separation_uncertainty
    if uncertainty is None:
        raise TwoPlaneRecordRefused(
            "SEPARATION_HAS_NO_UNCERTAINTY",
            "no separation_uncertainty is declared: a bare constant is not a separation",
        )
    if _looks_like_gamma_bar(uncertainty):
        raise TwoPlaneRecordRefused(
            "BAR_HANDED_TO_C11_IS_A_GAMMA_BAR",
            f"a {type(uncertainty).__name__} states a |Gamma| quantity and cannot declare a "
            "length; C11 requires its own LengthUncertainty",
        )
    if not isinstance(uncertainty, LengthUncertainty):
        raise TwoPlaneRecordRefused(
            "SEPARATION_UNCERTAINTY_IS_NOT_DECLARED",
            f"separation_uncertainty is a {type(uncertainty).__name__}, not a "
            "LengthUncertainty: a bare number is not a declaration",
        )
    if uncertainty.units != "m":
        raise TwoPlaneRecordRefused(
            "LENGTH_UNCERTAINTY_UNITS_ARE_NOT_METRES",
            f"separation uncertainty units are {uncertainty.units!r}, not 'm'",
        )
    if not _is_finite_number(uncertainty.width) or uncertainty.width <= 0:
        raise TwoPlaneRecordRefused(
            "SEPARATION_UNCERTAINTY_IS_NOT_DECLARED",
            f"separation uncertainty width is {uncertainty.width!r} m: zero width is a claim "
            "of infinite precision, not a declaration",
        )
    if _is_blank(uncertainty.basis):
        raise TwoPlaneRecordRefused(
            "SEPARATION_UNCERTAINTY_HAS_NO_BASIS",
            f"separation uncertainty basis is {uncertainty.basis!r}: the type proves the "
            "claim, not the basis",
        )
    if record.separation_m is not None:
        declared = record.separation_m
        if not _is_finite_number(declared):
            raise TwoPlaneRecordRefused(
                "SEPARATION_CONTRADICTS_PLANE_POSITIONS",
                f"declared separation {declared!r} m is not finite, derived separation is "
                f"{derived_m!r} m",
            )
        if not abs(declared - derived_m) <= uncertainty.width:
            raise TwoPlaneRecordRefused(
                "SEPARATION_CONTRADICTS_PLANE_POSITIONS",
                f"declared separation {declared!r} m, derived {derived_m!r} m, declared width "
                f"{uncertainty.width!r} m: a supplied separation is a cross-check, not an "
                "override",
            )


__all__: tuple[str, ...] = (
    "Plane", "LengthUncertainty", "TwoPlaneRecord", "DistinguishabilityBand",
    "TwoPlaneRecordRefused", "REFUSAL_CODES", "BAND_LABEL", "STENCIL_WEIGHT_TOLERANCE",
    "admit_two_plane_record", "derived_separation_m", "distinguishability_band", "amplification_factor",
)


def amplification_factor(x: float) -> float:
    """ALGEBRA: the conditioning of the two-plane split, ``max(|tan(x/2)|, |cot(x/2)|)``.

    ``x = beta * separation``.  This is a condition number, not a measurement and not a
    prediction: it reproduces the expression stated at
    ``docs/analysis/v7b_architecture_decision.md:670-671``, which evaluates to 6.3138 at
    ``x = 0.1*pi``, 1.0000 at ``x = 0.5*pi`` and 6.3138 at ``x = 0.9*pi``.

    That report labels the sentence this expression comes from ALGEBRA, but it does not
    derive it.  So this function reproduces a condition number and is **NOT** a
    derivation: spec open question Q3 stands, and the agreement at those three abscissae
    is not evidence that ``kappa`` is the quantity that sentence names.

    ``x == 0`` returns ``math.inf``, the analytic ``cot`` limit at zero separation.  A
    non-finite ``x`` returns ``math.inf`` for the same reason: no finite conditioning can
    be stated from a value that is not a value.
    """
    if not _is_finite_number(x) or x == 0:
        return math.inf
    half = 0.5 * x
    return max(abs(math.tan(half)), abs(1.0 / math.tan(half)))


def _bisect_crossing(
    beta_model: Callable[[float], float],
    separation_m: float,
    target_x: float,
    f_lo: float,
    f_hi: float,
) -> float:
    """Bisect for the frequency at which ``beta_model(f) * separation_m`` reaches ``target_x``.

    Two hundred halvings and no tolerance parameter: a tolerance would be a tunable, and
    the caller has already closed the bracket by checking both endpoints, so the fixed
    iteration count is the only stopping rule this needs.
    """
    for _ in range(200):
        mid = 0.5 * (f_lo + f_hi)
        if beta_model(mid) * separation_m < target_x:
            f_lo = mid
        else:
            f_hi = mid
    return 0.5 * (f_lo + f_hi)


def distinguishability_band(
    beta_model: Callable[[float], float],
    beta_model_basis: str,
    beta_model_validity_hz: Tuple[float, float],
    separation_m: float,
    amplification_budget: float | None,
) -> DistinguishabilityBand:
    """The band over which two planes stay distinguishable, computed from a supplied model.

    The band is MODEL/SYNTHETIC and the amplification expression behind its lower bound is
    ALGEBRA.  The band is *computed*, never asserted: a band handed in where a model
    belongs is refused as ``BAND_WAS_ASSERTED_NOT_COMPUTED`` rather than returned.

    Three thresholds stay distinct and are never interchanged.  ``pi`` is C11's
    resolvability limit, the upper end of the band.  ``0.25*pi`` at
    ``emfit/ports.py:1267-1284`` is the **splitter's** conditioning requirement and
    belongs to C12, not here.  The declared amplification budget is C11's lower bound.

    The supplied model is assumed non-decreasing over its declared validity range: C11
    checks only the two endpoints and the bracket the bisection runs in, so a model that
    dips or oscillates inside the range can carry the crossings past it.  The validity
    range is part of the declaration, not an extrapolation licence - a band that would
    need the model outside it is refused with ``BAND_NOT_COMPUTABLE``.  Likewise, if the
    model already satisfies the lower-bound condition at the bottom of its declared range,
    the band starts there and cannot extend below it: the model says nothing below.
    """
    if isinstance(beta_model, DistinguishabilityBand):
        raise TwoPlaneRecordRefused(
            "BAND_WAS_ASSERTED_NOT_COMPUTED",
            "a band is not a model",
        )
    if not callable(beta_model):
        raise TwoPlaneRecordRefused(
            "BAND_NOT_COMPUTABLE",
            f"beta_model is a {type(beta_model).__name__}, which is not callable: without "
            "a model there is no band",
        )
    if _is_blank(beta_model_basis):
        raise TwoPlaneRecordRefused(
            "BETA_MODEL_HAS_NO_PROVENANCE",
            f"beta_model_basis is {beta_model_basis!r}: a supplied model without "
            "provenance is supplied, not derived",
        )
    if not _is_finite_number(separation_m) or separation_m <= 0:
        raise TwoPlaneRecordRefused(
            "BAND_NOT_COMPUTABLE",
            f"separation is {separation_m!r} m, not a finite positive length",
        )
    validity = beta_model_validity_hz
    if (
        not isinstance(validity, Sequence)
        or isinstance(validity, str)
        or len(validity) != 2
    ):
        raise TwoPlaneRecordRefused(
            "BAND_NOT_COMPUTABLE",
            f"beta_model_validity_hz is {validity!r}, not a (lo_hz, hi_hz) pair",
        )
    lo, hi = validity
    if not _is_finite_number(lo) or not _is_finite_number(hi) or not 0 < lo < hi:
        raise TwoPlaneRecordRefused(
            "BAND_NOT_COMPUTABLE",
            f"beta_model_validity_hz is ({lo!r}, {hi!r}), not a finite range with "
            "0 < lo < hi",
        )
    if amplification_budget is None:
        raise TwoPlaneRecordRefused(
            "AMPLIFICATION_BUDGET_IS_NOT_DECLARED",
            "the lower bound of the band has no silent default",
        )
    if not _is_finite_number(amplification_budget) or amplification_budget <= 0:
        raise TwoPlaneRecordRefused(
            "AMPLIFICATION_BUDGET_IS_NOT_DECLARED",
            f"amplification budget is {amplification_budget!r}, not a finite positive "
            "number: the lower bound of the band has no silent default",
        )
    if amplification_budget < 1:
        raise TwoPlaneRecordRefused(
            "BAND_IS_EMPTY",
            "kappa >= 1 for every real x, so no frequency satisfies a budget below unity",
        )

    if beta_model(lo) * separation_m - math.pi >= 0:
        raise TwoPlaneRecordRefused(
            "BAND_IS_EMPTY",
            f"beta*d is already at or past pi at {lo!r} Hz, the bottom of the model's "
            "declared validity range",
        )
    if beta_model(hi) * separation_m - math.pi < 0:
        raise TwoPlaneRecordRefused(
            "BAND_NOT_COMPUTABLE",
            f"beta*d does not reach pi within the model's declared validity range "
            f"({lo!r}, {hi!r}) Hz",
        )
    f_hi_hz = _bisect_crossing(beta_model, separation_m, math.pi, lo, hi)

    x_min = 2 * math.atan(1 / amplification_budget)
    if beta_model(lo) * separation_m - x_min >= 0:
        f_lo_hz = lo
    else:
        f_lo_hz = _bisect_crossing(beta_model, separation_m, x_min, lo, f_hi_hz)

    if not f_lo_hz < f_hi_hz:
        raise TwoPlaneRecordRefused(
            "BAND_IS_EMPTY",
            f"the band closes at {f_lo_hz!r} Hz / {f_hi_hz!r} Hz: no frequency satisfies "
            "the budget inside the model's declared validity range",
        )

    return DistinguishabilityBand(
        f_lo_hz=f_lo_hz,
        f_hi_hz=f_hi_hz,
        beta_model_basis=beta_model_basis,
        amplification_budget=amplification_budget,
    )


def admit_two_plane_record(
    record: TwoPlaneRecord,
    *,
    beta_model: Callable[[float], float],
    beta_model_basis: str,
    beta_model_validity_hz: Tuple[float, float],
    amplification_budget: float | None,
) -> bool:
    """Admit a two-plane record, or refuse it.  Returns ``True`` on admission.

    Every refusal raises :class:`TwoPlaneRecordRefused` with one of
    :data:`REFUSAL_CODES`; there is no partial admission and no warning path.

    The four bullet-6 inputs are keyword-only and required: ``beta_model``,
    ``beta_model_basis``, ``beta_model_validity_hz`` and ``amplification_budget``.  The
    function takes **no** ``alpha``, **no** beta scalar, **no** separation and **no** ``d``
    argument, so the generating truth of a synthetic trace cannot be smuggled in through
    the admission call and mistaken for something derived.  It performs no inversion and
    returns no ratio - the derived separation is the only quantity it computes, and the
    band is computed and discarded.
    """
    derived = _check_geometry(record)
    _check_component(record)
    _check_time(record)
    _check_stencils(record)
    _check_separation(record, derived)
    distinguishability_band(
        beta_model=beta_model,
        beta_model_basis=beta_model_basis,
        beta_model_validity_hz=beta_model_validity_hz,
        separation_m=derived,
        amplification_budget=amplification_budget,
    )
    return True
