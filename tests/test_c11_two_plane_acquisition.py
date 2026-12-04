"""Gate C11 software tests: the R6 two-plane acquisition bullets (bullets 1-6 here);
the frequency-band arms carry the MODEL/SYNTHETIC label and are not measurements.

WHAT THIS FILE TESTS
--------------------
Gate C11, the independent synchronised two-plane single-field acquisition capability,
against the six R6 bullets stated at ``docs/design/te_rulings_v7b.md:8-22`` and adopted
as the next deliverable at ``docs/design/te_rulings_v8.md:72``.  This file covers
bullet 1 (two distinct, geometrically defined measurement planes), bullet 2 (the same
measured field component at both planes), bullet 3 (a common time grid and time
origin, with any residual skew declared, bounded and corrected), bullets 4 and 5
(consistent spatial sampling with documented stencil locations, and a plane separation
carrying a declared length uncertainty) and bullet 6 (the frequency band over which the
two planes remain distinguishable).

Green tests do not pass the gate: ``docs/design/te_rulings_v8.md:72`` authorises the
implementation and its software tests while stating that C11 must not be claimed passed
merely because those tests are green, and ``docs/design/te_rulings_v8.md:58`` records
that no gate has passed and that no measurement or physical capability is established.

TEST INTEGRITY RULE VERBATIM
----------------------------
Expected values only; no deleted assertions; no `in` used for `==`; no skips, xfails, or
conditional skips; no loosened tolerances.

INDEPENDENCE ARGUMENT
---------------------
The record is synthesised inside this file from a forward model written inside this
file, ``trace[1] = trace[0] * exp(-(alpha + 1j*beta) * separation)``, whose generating
truth (alpha, beta, the separation, the time grid) lives only in this module's
constants.  None of it reaches the module under test: ``admit_two_plane_record`` takes
no alpha, no beta scalar, no separation and no ``d`` argument, and it is passed only the
record and the four declared bullet-6 inputs.  The record is therefore known to the
test before the module sees it, so every expectation below is stated in advance and
none is read off the module's behaviour.

NOTES
-----
Nothing in bullets 1-3 had to be left unwritten: the list of items that could not be
migrated is empty, so the line ``CANNOT MIGRATE WITHOUT WEAKENING`` appears nowhere in
this file.

KNOWN LIMIT (guard 3): the numeric window of
``test_structural_module_forms_no_z0_constant`` refuses a literal within 1e-12 ohm of the
free-space impedance (the frozen claim of ``docs/design/te_rulings_v7b.md:213``) and within
1e-6 relative of it (which catches 376.73, the value the project documents quote), but a Z0
quoted to four significant figures or fewer escapes both windows: 376.7 is 8.0e-5 relative
away and 377.0 is 7.2e-4 relative away.  That is a known limit of the numeric window, not a
bug to be papered over in code.  The complementary protection is guard 1 (no such symbol may
be exported or defined as a name) and guard 5 (no inversion call), so guard 3 is a tripwire
and not a proof.

VACUOUS-BY-DESIGN: the assertions at lines 263, 337 and 436 assert properties of this
file's TEST FIXTURE -- that the fixture's component label is ``"V"``, that its two planes
share a spatial step, and that a hand-built bar's unit string is ``"m"``.  The gate under
test never sees any of those objects, so each is a precondition of the evidence around it and
not evidence itself.  They are labelled ``# fixture precondition, not evidence`` and kept
rather than deleted, because the integrity rule above forbids deleting assertions.

CONSTRUCTOR-OWNED CODES: ``FIELD_COMPONENT_DIFFERS_BETWEEN_PLANES`` and
``RECORD_MIXES_FIELD_COMPONENTS`` are raised by ``TwoPlaneRecord.__post_init__``, not by any
``admit_two_plane_record`` stage.  The admit-time component stage is therefore unreachable for
a record built through the public constructor, and is retained as defence in depth against a
record built by bypassing ``__post_init__``.  The empirical fixed-order claim of
``test_fixed_order_earliest_stage_wins`` consequently covers geometry, time, stencils,
separation and band, and no more.

VOCABULARY CHECK, NOT EVIDENCE: the arm
``test_every_code_this_file_touches_is_a_declared_refusal_code`` compares twelve code strings
against the module's declared ``REFUSAL_CODES`` tuple.  It proves the vocabulary this file
uses is consistent with the module's declaration; it raises nothing, admits nothing and
refuses nothing, so it proves no behaviour of the gate.  Named here so that it is not counted
as coverage.

SHADOWED SUB-BRANCHES: two branches cannot fire through ``admit``.  The empty-stencil branch
of ``STENCIL_LOCATIONS_UNDOCUMENTED`` is unreachable because the geometry stage rejects an
empty stencil first (``PLANE_HAS_NO_GEOMETRIC_DEFINITION``), and the ``separation_m <= 0``
branch of ``BAND_NOT_COMPUTABLE`` is unreachable because the geometry stage guarantees a
positive separation -- which is why the arm for that branch calls ``distinguishability_band``
directly.  Recorded so that a later reader does not mistake an unreachable branch for tested
behaviour.

"""

import ast
import inspect
import math
import re
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

import emfit.two_plane_acquisition as c11_module
from emfit.two_plane_acquisition import (
    BAND_LABEL, REFUSAL_CODES, TwoPlaneRecord, TwoPlaneRecordRefused,
    LengthUncertainty, Plane, admit_two_plane_record, amplification_factor,
    derived_separation_m, distinguishability_band,
)

# The bar types and their factory are imported HERE, on the test side of the door: a TEST
# module may import C7 to build the other door's bar, while the C11 module under test may
# not -- it recognises a |Gamma| bar by nominal type alone
# (emfit/two_plane_acquisition.py:190-200).
from emfit.source_reflection import (
    BAR_NO_UNITS, MAGNITUDE_BAR_UNITS, BarRefused, UncertaintyBar, declare_uncertainty_bar,
)

DT_S = 1.0e-11
SAMPLE_COUNT = 32
SEPARATION_M = 12.0e-3
SPATIAL_STEP_M = 1.0e-3
NEAR_INDEX = 0
FAR_INDEX = 12
TEM_VELOCITY_M_PER_S = 2.0e8
ALPHA_NP_PER_M = 0.35
F_CENTRE_HZ = 5.0e9
BETA_RAD_PER_M = 2.0 * math.pi * F_CENTRE_HZ / TEM_VELOCITY_M_PER_S
AMPLIFICATION_BUDGET = 10.0
MODEL_VALIDITY_HZ = (1.0e7, 1.0e10)
MODEL_BASIS = "synthetic TEM velocity declared for this fixture only"
LENGTH_WIDTH_M = 1.0e-4
LENGTH_BASIS = "synthetic fixture: stated to exercise the contract, not measured"


def _plane(label, position_m, index, step_m=SPATIAL_STEP_M):
    """A plane resting on one grid index, with all of its interpolation weight there."""
    return Plane(
        label=label,
        position_m=position_m,
        stencil_indices=(index,),
        stencil_weights=(1.0,),
        spatial_step_m=step_m,
    )


def _planes():
    """The fixture's pair: near plane at the origin, far plane one declared separation on."""
    return (
        _plane("near", 0.0, NEAR_INDEX),
        _plane("far", SEPARATION_M, FAR_INDEX),
    )


def _planes_with(**far_overrides):
    """The fixture's pair, with the far plane rebuilt from ``far_overrides``."""
    near, far = _planes()
    return near, replace(far, **far_overrides)


def _synthetic_trace():
    """The forward model; see the independence argument in the module docstring.

    Two rows, one per plane, on one time grid: a gaussian envelope on a carrier at the
    near plane, propagated to the far plane by the declared alpha and beta over the
    declared separation.  The truth of this trace is known here and is never passed in.
    """
    t = np.arange(SAMPLE_COUNT) * DT_S
    carrier = np.exp(2j * math.pi * F_CENTRE_HZ * t)
    envelope = np.exp(-((t - 16.0 * DT_S) / (3.0 * DT_S)) ** 2)
    near = envelope * carrier
    far = near * np.exp(-(ALPHA_NP_PER_M + 1j * BETA_RAD_PER_M) * SEPARATION_M)
    return np.vstack([near, far])


def _record(**overrides):
    """A fully keyworded record that is admissible as built; ``overrides`` perturbs it."""
    fields = dict(
        component="V",
        planes=_planes(),
        trace=_synthetic_trace(),
        time_step_s=DT_S,
        time_origin_s=0.0,
        sample_count=SAMPLE_COUNT,
        skew_s=0.0,
        skew_bound_s=None,
        separation_m=SEPARATION_M,
        separation_uncertainty=LengthUncertainty(width=LENGTH_WIDTH_M, basis=LENGTH_BASIS),
        skew_corrected=False,
    )
    fields.update(overrides)
    return TwoPlaneRecord(**fields)


def _beta_model(f_hz):
    """The declared bullet-6 model: beta of a non-dispersive medium at the declared velocity."""
    return 2.0 * math.pi * f_hz / TEM_VELOCITY_M_PER_S


def _admit_kwargs(**overrides):
    """The four declared bullet-6 inputs, with ``overrides`` applied."""
    kwargs = dict(
        beta_model=_beta_model,
        beta_model_basis=MODEL_BASIS,
        beta_model_validity_hz=MODEL_VALIDITY_HZ,
        amplification_budget=AMPLIFICATION_BUDGET,
    )
    kwargs.update(overrides)
    return kwargs


def _admit(record, **overrides):
    """Admit ``record`` with the declared bullet-6 inputs, returning the boolean."""
    return admit_two_plane_record(record, **_admit_kwargs(**overrides))


def _refusal(record, **overrides):
    """Admit ``record`` expecting a refusal, returning the raised exception."""
    with pytest.raises(TwoPlaneRecordRefused) as excinfo:
        _admit(record, **overrides)
    return excinfo.value


# --- bullet 1: two distinct, geometrically defined planes (te_rulings_v7b.md:17) ---


def test_admit_two_distinct_planes():
    assert _admit(_record()) is True
    assert derived_separation_m(_record().planes) == pytest.approx(SEPARATION_M, rel=1e-15, abs=0.0)


def test_refuse_planes_are_not_distinct_overlapping_stencils():
    weights = (
        1.0 / 12.0, 1.0 / 12.0, 1.0 / 12.0, 1.0 / 12.0,
        1.0 / 12.0, 1.0 / 12.0, 1.0 / 12.0, 1.0 / 12.0,
        1.0 / 12.0, 1.0 / 12.0, 1.0 / 12.0, 1.0 / 12.0,
    )
    stencil = (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11)
    near = Plane(
        label="near",
        position_m=0.001,
        stencil_indices=stencil,
        stencil_weights=weights,
        spatial_step_m=1.0e-3,
    )
    far = Plane(
        label="far",
        position_m=0.003,
        stencil_indices=stencil,
        stencil_weights=weights,
        spatial_step_m=1.0e-3,
    )
    assert _refusal(_record(planes=(near, far))).code == "PLANES_ARE_NOT_DISTINCT"


def test_refuse_plane_has_no_geometric_definition_empty_stencil():
    assert _refusal(
        _record(planes=_planes_with(stencil_indices=(), stencil_weights=()))
    ).code == "PLANE_HAS_NO_GEOMETRIC_DEFINITION"


def test_refuse_plane_has_no_geometric_definition_nonfinite_position():
    assert _refusal(
        _record(planes=_planes_with(position_m=float("nan")))
    ).code == "PLANE_HAS_NO_GEOMETRIC_DEFINITION"


# --- bullet 2: the same measured field component at both planes (te_rulings_v7b.md:18) ---


def test_admit_single_field_component():
    assert _record().component == "V"  # fixture precondition, not evidence
    assert _admit(_record()) is True


def test_refuse_field_component_differs_between_planes():
    with pytest.raises(TwoPlaneRecordRefused) as excinfo:
        _record(component=("V", "V"))
    assert excinfo.value.code == "FIELD_COMPONENT_DIFFERS_BETWEEN_PLANES"


def test_refuse_record_mixes_field_components():
    with pytest.raises(TwoPlaneRecordRefused) as excinfo:
        _record(trace=np.zeros((3, SAMPLE_COUNT), dtype=complex))
    assert excinfo.value.code == "RECORD_MIXES_FIELD_COMPONENTS"


# --- bullet 3: one time grid, one origin, any skew declared and corrected (:19) ---


def test_admit_common_time_grid():
    assert _admit(_record()) is True


def test_refuse_time_grids_differ():
    assert _refusal(_record(sample_count=SAMPLE_COUNT - 1)).code == "TIME_GRIDS_DIFFER"


def test_refuse_skew_is_undeclared():
    assert _refusal(_record(skew_s=2.0e-12, skew_bound_s=None)).code == "SKEW_IS_UNDECLARED"


def test_refuse_skew_is_declared_and_uncorrected():
    assert _refusal(
        _record(skew_s=2.0e-12, skew_bound_s=5.0e-12, skew_corrected=False)
    ).code == "SKEW_IS_DECLARED_AND_UNCORRECTED"


def test_admit_declared_skew_within_bound_and_corrected():
    assert _admit(
        _record(skew_s=2.0e-12, skew_bound_s=5.0e-12, skew_corrected=True)
    ) is True


# --- the refusal vocabulary itself ---


def test_every_code_this_file_touches_is_a_declared_refusal_code():
    """Each expected code is asserted equal to a declared one, never tested by ``in``."""
    touched = (
        "PLANE_HAS_NO_GEOMETRIC_DEFINITION",
        "PLANES_ARE_NOT_DISTINCT",
        "FIELD_COMPONENT_DIFFERS_BETWEEN_PLANES",
        "RECORD_MIXES_FIELD_COMPONENTS",
        "TIME_GRIDS_DIFFER",
        "SKEW_IS_UNDECLARED",
        "SKEW_IS_DECLARED_AND_UNCORRECTED",
        "BAND_NOT_COMPUTABLE",
        "BAND_IS_EMPTY",
        "BAND_WAS_ASSERTED_NOT_COMPUTED",
        "AMPLIFICATION_BUDGET_IS_NOT_DECLARED",
        "BETA_MODEL_HAS_NO_PROVENANCE",
    )
    for code in touched:
        assert any(code == declared for declared in REFUSAL_CODES)


# --- bullet 4: one spatial grid, documented and normalised stencils (:20) ---


def test_admit_documented_stencils():
    """The fixture's stencils are one index each, unit weight, on one declared grid."""
    record = _record()
    assert _admit(record) is True
    near, far = record.planes
    assert near.spatial_step_m == far.spatial_step_m  # fixture precondition, not evidence


def test_refuse_spatial_sampling_inconsistent():
    assert _refusal(
        _record(planes=_planes_with(spatial_step_m=2.0e-3))
    ).code == "SPATIAL_SAMPLING_INCONSISTENT"


def test_refuse_stencil_locations_undocumented():
    assert _refusal(
        _record(planes=_planes_with(stencil_weights=(1.0, 1.0)))
    ).code == "STENCIL_LOCATIONS_UNDOCUMENTED"


def test_refuse_stencil_weights_do_not_sum_to_one():
    assert _refusal(
        _record(planes=_planes_with(stencil_weights=(0.5,)))
    ).code == "STENCIL_WEIGHTS_DO_NOT_SUM_TO_ONE"


def test_refuse_stencil_outside_record():
    assert _refusal(
        _record(planes=_planes_with(stencil_indices=(SAMPLE_COUNT,), stencil_weights=(1.0,)))
    ).code == "STENCIL_OUTSIDE_RECORD"


# --- bullet 5: the separation carries a declared length uncertainty (:21) ---


def test_refuse_separation_has_no_uncertainty():
    assert _refusal(
        _record(separation_uncertainty=None)
    ).code == "SEPARATION_HAS_NO_UNCERTAINTY"


def test_refuse_separation_uncertainty_is_not_declared_zero_width():
    assert _refusal(
        _record(separation_uncertainty=LengthUncertainty(width=0.0, basis=LENGTH_BASIS))
    ).code == "SEPARATION_UNCERTAINTY_IS_NOT_DECLARED"


def test_refuse_separation_uncertainty_bare_number_is_not_a_declaration():
    assert _refusal(
        _record(separation_uncertainty=1.0e-4)
    ).code == "SEPARATION_UNCERTAINTY_IS_NOT_DECLARED"


def test_refuse_separation_uncertainty_has_no_basis():
    assert _refusal(
        _record(separation_uncertainty=LengthUncertainty(width=LENGTH_WIDTH_M, basis="   "))
    ).code == "SEPARATION_UNCERTAINTY_HAS_NO_BASIS"


def test_refuse_separation_contradicts_plane_positions():
    """The positions give 0.012 m; 0.020 m is 0.008 m away, far outside the 1e-4 m width."""
    assert _refusal(
        _record(separation_m=0.020)
    ).code == "SEPARATION_CONTRADICTS_PLANE_POSITIONS"


def test_admit_separation_within_its_own_uncertainty():
    admitted = _record(separation_m=SEPARATION_M + 0.5 * LENGTH_WIDTH_M)
    assert _admit(admitted) is True
    assert derived_separation_m(admitted.planes) == pytest.approx(
        SEPARATION_M, rel=1e-15, abs=0.0
    )


def test_admit_separation_may_be_omitted():
    """Spec 6.7 / Q5: a cross-check that cannot be made is not performed, and the
    admitted separation is still the one derived from the plane positions."""
    omitted = _record(separation_m=None)
    assert omitted.separation_m is None
    assert _admit(omitted) is True
    assert derived_separation_m(omitted.planes) == pytest.approx(
        SEPARATION_M, rel=1e-15, abs=0.0
    )


# --- bullet 5's 6.5.1 link to ruling R1 (te_rulings_v8.md:30, :32, :86): two bars, two
# doors.  The three arms below separate the two checks on purpose: the TYPE check
# (BAR_HANDED_TO_C11_IS_A_GAMMA_BAR) and the UNIT-STRING check
# (LENGTH_UNCERTAINTY_UNITS_ARE_NOT_METRES) are not the same check, and neither of them
# is the other door's check.


def test_refuse_bar_handed_to_c11_is_a_gamma_bar_factory_built():
    bar = declare_uncertainty_bar(width=LENGTH_WIDTH_M, basis=LENGTH_BASIS)
    assert _refusal(
        _record(separation_uncertainty=bar)
    ).code == "BAR_HANDED_TO_C11_IS_A_GAMMA_BAR"


def test_refuse_bar_handed_to_c11_is_a_gamma_bar_hand_built():
    """Built directly, bypassing the factory, with units 'm' -- exactly what
    ``emfit/source_reflection.py:499-501`` warns is possible.  The unit string here is a
    LENGTH unit and the door still refuses, so it is the nominal type that is refused."""
    hand_built = UncertaintyBar(width=LENGTH_WIDTH_M, basis=LENGTH_BASIS, units="m")
    assert hand_built.units == "m"  # fixture precondition, not evidence
    assert _refusal(
        _record(separation_uncertainty=hand_built)
    ).code == "BAR_HANDED_TO_C11_IS_A_GAMMA_BAR"


def test_refuse_length_uncertainty_units_are_not_metres():
    """A real LengthUncertainty (so the type check passes) whose unit is |Gamma|: refused
    by the SEPARATE unit-string check, which a type check alone would not make."""
    assert _refusal(
        _record(
            separation_uncertainty=LengthUncertainty(
                width=LENGTH_WIDTH_M, basis=LENGTH_BASIS, units="|Gamma|"
            )
        )
    ).code == "LENGTH_UNCERTAINTY_UNITS_ARE_NOT_METRES"


def test_round_trip_c7_factory_refuses_metres():
    """C7's own door refuses a metre-valued bar: the factory checks the unit string, and
    it raises ``BarRefused`` (a ``SourceReflectionRefused``) whose message is the
    BAR_NO_UNITS refusal -- C7's refusals carry no ``code`` attribute, so the pinned
    string is the message itself, compared for equality."""
    with pytest.raises(BarRefused) as excinfo:
        declare_uncertainty_bar(width=LENGTH_WIDTH_M, basis=LENGTH_BASIS, units="m")
    assert type(excinfo.value) is BarRefused
    assert excinfo.value.args[0] == BAR_NO_UNITS.format(
        kind="uncertainty",
        width=float(LENGTH_WIDTH_M),
        units="m",
        expected=MAGNITUDE_BAR_UNITS,
    )


def test_round_trip_c11_refuses_gamma_bars():
    """Both halves in one arm, so the asymmetry is visible: the bar C7 accepts is the bar
    C11 refuses."""
    bar = declare_uncertainty_bar(width=LENGTH_WIDTH_M, basis=LENGTH_BASIS)
    assert isinstance(bar, UncertaintyBar)
    assert bar.units == MAGNITUDE_BAR_UNITS
    assert _refusal(_record(separation_uncertainty=bar)).code == "BAR_HANDED_TO_C11_IS_A_GAMMA_BAR"


# --- bullet 6: the frequency band over which the two planes remain distinguishable
# (te_rulings_v7b.md:20) ---
#
# Every expected value below is a CLOSED FORM evaluated on this file's own fixture
# constants, never a number copied out of a previous run.  ``beta(f) * separation`` is
# linear in ``f`` for the declared non-dispersive model, so
# ``f_hi = pi * v / (2*pi*d)`` and ``f_lo = 2*atan(1/budget) * v / (2*pi*d)`` follow by
# algebra from TEM_VELOCITY_M_PER_S, SEPARATION_M and AMPLIFICATION_BUDGET alone.


def test_admit_band_is_computed():
    """The band is a returned MODEL/SYNTHETIC object whose two ends are the closed forms."""
    band = distinguishability_band(separation_m=SEPARATION_M, **_admit_kwargs())
    assert band.label == BAND_LABEL
    assert BAND_LABEL == "MODEL/SYNTHETIC"
    assert band.beta_model_basis == MODEL_BASIS
    assert band.amplification_budget == AMPLIFICATION_BUDGET
    assert band.f_hi_hz == pytest.approx(
        math.pi * TEM_VELOCITY_M_PER_S / (2.0 * math.pi * SEPARATION_M), rel=1e-12
    )
    assert band.f_lo_hz == pytest.approx(
        2.0 * math.atan(1.0 / AMPLIFICATION_BUDGET) * TEM_VELOCITY_M_PER_S
        / (2.0 * math.pi * SEPARATION_M),
        rel=1e-12,
    )


def test_band_upper_bound_is_pi_over_beta():
    """The upper bound is exactly where ``beta*d == pi``, not a rounded or tabulated value.

    The model is pushed through the module's returned frequency and multiplied back by the
    separation, so a bound that had been snapped to a nearby round number would not land
    on ``pi`` to twelve decimal places.
    """
    band = distinguishability_band(separation_m=SEPARATION_M, **_admit_kwargs())
    assert _beta_model(band.f_hi_hz) * SEPARATION_M == pytest.approx(math.pi, rel=1e-12)


def test_band_lower_bound_moves_with_the_declared_budget():
    """Only the lower bound is budget-conditioned; the upper bound must not move with it.

    If both ends moved together the two bounds would have been conflated, and ``pi`` would
    have been quietly re-expressed in terms of the amplification budget.
    """
    band_tight = distinguishability_band(
        separation_m=SEPARATION_M, **_admit_kwargs(amplification_budget=10.0)
    )
    band_loose = distinguishability_band(
        separation_m=SEPARATION_M, **_admit_kwargs(amplification_budget=100.0)
    )
    assert band_loose.f_lo_hz < band_tight.f_lo_hz
    assert band_tight.f_lo_hz == pytest.approx(
        2.0 * math.atan(1.0 / 10.0) * TEM_VELOCITY_M_PER_S / (2.0 * math.pi * SEPARATION_M),
        rel=1e-12,
    )
    assert band_loose.f_lo_hz == pytest.approx(
        2.0 * math.atan(1.0 / 100.0) * TEM_VELOCITY_M_PER_S / (2.0 * math.pi * SEPARATION_M),
        rel=1e-12,
    )
    assert band_loose.f_hi_hz == pytest.approx(band_tight.f_hi_hz, rel=1e-12)


def test_band_amplification_reproduces_6_3138_and_1():
    """This reproduces a condition number, it is not a derivation, and spec open question
    Q3 stands.

    ``kappa = max(|tan(x/2)|, |cot(x/2)|)`` is a conditioning statement about a 2x2 solve,
    not a noise threshold: the three abscissae below are the ones the report quotes at
    ``docs/analysis/v7b_architecture_decision.md:670-671``, and agreeing with them is not
    evidence that ``kappa`` is the quantity that sentence names.
    """
    assert amplification_factor(0.1 * math.pi) == pytest.approx(6.314, abs=5.0e-4)  # half an ulp at the 3rd decimal of the quoted 6.314
    assert amplification_factor(0.5 * math.pi) == pytest.approx(1.0, rel=1.0e-15)
    assert amplification_factor(0.9 * math.pi) == pytest.approx(6.314, abs=5.0e-4)  # half an ulp at the 3rd decimal of the quoted 6.314
    # The definitional check, independent of the report's rounding: kappa at 0.1*pi is
    # exactly cot(0.05*pi), and the expression is symmetric about pi/2.
    assert amplification_factor(0.1 * math.pi) == pytest.approx(
        1.0 / math.tan(0.05 * math.pi), rel=1e-12
    )
    assert amplification_factor(0.1 * math.pi) == pytest.approx(
        amplification_factor(0.9 * math.pi), rel=1e-12
    )


def test_refuse_band_not_computable():
    """A constant 1 rad/m model never reaches ``beta*d == pi`` inside the declared
    validity, so no upper bound exists and the band is refused rather than clamped."""
    assert _refusal(
        _record(), beta_model=lambda f_hz: 1.0
    ).code == "BAND_NOT_COMPUTABLE"


def test_refuse_band_not_computable_for_zero_separation():
    """Zero separation leaves ``beta*d == 0`` for every frequency: no band, no default."""
    with pytest.raises(TwoPlaneRecordRefused) as excinfo:
        distinguishability_band(separation_m=0.0, **_admit_kwargs())
    assert excinfo.value.code == "BAND_NOT_COMPUTABLE"


def test_refuse_band_is_empty():
    """``kappa >= 1`` everywhere, so a budget below unity admits no frequency at all."""
    assert _refusal(_record(), amplification_budget=0.5).code == "BAND_IS_EMPTY"


def test_refuse_band_is_empty_when_the_model_starts_beyond_pi():
    """5000 rad/m is ``beta*d == 60`` rad already at the bottom of the validity range."""
    assert _refusal(
        _record(), beta_model=lambda f_hz: 5000.0
    ).code == "BAND_IS_EMPTY"


def test_refuse_band_was_asserted_not_computed():
    """A band is not a model: this is the mechanical difference between reporting and
    computing.  The band is legitimate, and it is still refused where a model belongs."""
    band = distinguishability_band(separation_m=SEPARATION_M, **_admit_kwargs())
    with pytest.raises(TwoPlaneRecordRefused) as excinfo:
        distinguishability_band(
            beta_model=band,
            beta_model_basis=MODEL_BASIS,
            beta_model_validity_hz=MODEL_VALIDITY_HZ,
            separation_m=SEPARATION_M,
            amplification_budget=AMPLIFICATION_BUDGET,
        )
    assert excinfo.value.code == "BAND_WAS_ASSERTED_NOT_COMPUTED"


def test_refuse_amplification_budget_is_not_declared():
    """The lower bound of the band has no silent default: zero is not a declaration
    either, so both the absent value and the empty value are refused."""
    assert _refusal(
        _record(), amplification_budget=None
    ).code == "AMPLIFICATION_BUDGET_IS_NOT_DECLARED"
    assert _refusal(
        _record(), amplification_budget=0.0
    ).code == "AMPLIFICATION_BUDGET_IS_NOT_DECLARED"


def test_refuse_beta_model_has_no_provenance():
    """Supplied is not derived, so a supplied model must say where it came from -- an
    empty basis and a whitespace basis are the same absence."""
    assert _refusal(_record(), beta_model_basis="").code == "BETA_MODEL_HAS_NO_PROVENANCE"
    assert _refusal(
        _record(), beta_model_basis="   "
    ).code == "BETA_MODEL_HAS_NO_PROVENANCE"


def test_admit_call_has_no_alpha_or_beta_parameter():
    """The generating truth of the synthetic trace cannot be smuggled in as a keyword: the
    admission call takes no alpha, no beta scalar, no separation and no ``d``.  The model
    function is a declared input, not the truth."""
    parameters = inspect.signature(admit_two_plane_record).parameters
    assert "alpha" not in tuple(parameters)
    assert "beta" not in tuple(parameters)
    assert "separation" not in tuple(parameters)
    assert "separation_m" not in tuple(parameters)
    assert "d" not in tuple(parameters)


# --- the gate's fixed refusal order: the earliest stage wins, by construction ---


def test_fixed_order_earliest_stage_wins():
    """One record can carry several faults; the gate reports the EARLIEST stage's code.

    ``admit_two_plane_record`` runs its checks in the fixed order geometry, component,
    time, stencils, separation, band, and the first offender wins.  The COMPONENT stage
    is deliberately absent from the ladder: ``TwoPlaneRecord.__post_init__`` refuses both
    component faults before ``admit_two_plane_record`` is reached and the record is
    frozen, so no record built through the public constructor can carry one.  The five
    faults below are each owned by a different reachable stage, read off that call
    sequence and not guessed:

      * GEOMETRY -- the far plane's position is ``nan``, which ``_check_geometry``
        refuses as ``PLANE_HAS_NO_GEOMETRIC_DEFINITION``;
      * TIME -- ``sample_count`` is one short of the trace's 32 columns, which
        ``_check_time`` refuses as ``TIME_GRIDS_DIFFER``;
      * STENCILS -- the far plane's spatial step is 2.0e-3 m against the near plane's
        1.0e-3 m, which ``_check_stencils`` refuses as
        ``SPATIAL_SAMPLING_INCONSISTENT``;
      * SEPARATION -- ``separation_uncertainty`` is ``None``, which ``_check_separation``
        refuses as ``SEPARATION_HAS_NO_UNCERTAINTY``;
      * BAND -- an ``amplification_budget`` of 0.5 is below unity, so
        ``distinguishability_band`` refuses with ``BAND_IS_EMPTY``.

    The LADDER is what proves the order, not the intent: a record with five faults is
    refused whatever order the checks ran in, so only subtracting the earliest remaining
    fault at each rung -- geometry, then geometry and time, then stencils, then
    separation -- shows that the code reported is the earliest offender and not merely
    one of the five.
    """
    # Two of these faults sit on the same field, so the geometry fault's plane carries the
    # stencil fault's spatial step as well and rung 2 keeps that step while dropping only
    # the ``nan`` position -- the subtraction stays one fault per rung.
    geometry_fault = {"planes": _planes_with(position_m=float("nan"), spatial_step_m=2.0e-3)}
    time_fault = {"sample_count": SAMPLE_COUNT - 1}
    stencil_fault = {"planes": _planes_with(spatial_step_m=2.0e-3)}
    separation_fault = {"separation_uncertainty": None}

    # Rung 1: all five faults present -> the GEOMETRY stage wins.
    with pytest.raises(TwoPlaneRecordRefused) as excinfo:
        _admit(
            _record(**geometry_fault, **time_fault, **separation_fault),
            amplification_budget=0.5,
        )
    assert excinfo.value.code == "PLANE_HAS_NO_GEOMETRIC_DEFINITION"

    # Rung 2: geometry fault removed -> the TIME stage is now the earliest offender.
    with pytest.raises(TwoPlaneRecordRefused) as excinfo:
        _admit(_record(**time_fault, **stencil_fault, **separation_fault), amplification_budget=0.5)
    assert excinfo.value.code == "TIME_GRIDS_DIFFER"

    # Rung 3: geometry and time faults removed -> the STENCILS stage is now the earliest.
    with pytest.raises(TwoPlaneRecordRefused) as excinfo:
        _admit(_record(**stencil_fault, **separation_fault), amplification_budget=0.5)
    assert excinfo.value.code == "SPATIAL_SAMPLING_INCONSISTENT"

    # Rung 4: stencils fault removed too -> the SEPARATION stage is now the earliest.
    with pytest.raises(TwoPlaneRecordRefused) as excinfo:
        _admit(_record(**separation_fault), amplification_budget=0.5)
    assert excinfo.value.code == "SEPARATION_HAS_NO_UNCERTAINTY"

    # Rung 5: separation fault removed -> the BAND stage is the only offender left.
    with pytest.raises(TwoPlaneRecordRefused) as excinfo:
        _admit(_record(), amplification_budget=0.5)
    assert excinfo.value.code == "BAND_IS_EMPTY"


# --- structural guards: the five checks of the spec's section 8 ---
#
# C11's entire point is that it cannot invert anything: it reads a record and declares
# properties.  These five arms are claims about the SOURCE TEXT of
# emfit/two_plane_acquisition.py, checked with ``ast`` and ``re`` -- not claims about its
# behaviour.  They freeze the public surface, freeze the import set (so no code path into
# this package's inversion machinery can creep in), forbid a free-space-impedance or
# permeability constant from being formed at all, pin the return annotations, and forbid
# every fitting call.

FROZEN_SURFACE = (
    "Plane",
    "LengthUncertainty",
    "TwoPlaneRecord",
    "DistinguishabilityBand",
    "TwoPlaneRecordRefused",
    "REFUSAL_CODES",
    "BAND_LABEL",
    "STENCIL_WEIGHT_TOLERANCE",
    "admit_two_plane_record",
    "derived_separation_m",
    "distinguishability_band",
    "amplification_factor",
)

FORBIDDEN = re.compile(
    r"(?i)^(z0|gamma|reflection|reflection_coefficient|forward|backward|split"
    r"|invert|inversion|impedance|fit_|solve_|estimate_)"
)

# Top-level "emfit" is deliberately absent from the allow-list: the module under test
# imports nothing from the package at all, so none of the package's inversion machinery
# is reachable from it.
ALLOWED_TOP_LEVEL = {"__future__", "dataclasses", "math", "numbers", "numpy", "typing"}
BANNED = {
    "numpy.linalg",
    "scipy.optimize",
    "emfit.ports",
    "emfit.independent_alpha",
    "emfit.modal_harness",
}

# Expected values only: the SI free-space impedance and vacuum permeability, stated here
# as literals so the guard does not read them back out of the module it is checking.  A
# module that forms either of these can form a reflection coefficient.
Z0_FREE_SPACE_OHM = 376.730313668
MU0_H_PER_M = 1.2566370614359173e-06

ALLOWED_RETURNS = {
    "bool",
    "float",
    "Plane",
    "TwoPlaneRecord",
    "LengthUncertainty",
    "DistinguishabilityBand",
    "tuple[float, float]",
    "None",
}

# Dynamic imports are a DIFFERENT category from a fitting call -- they are how an import could
# be made at run time that guard 2's static walk would never see -- so they get their own list
# and their own assertion, and a failure message says which kind fired.
FORBIDDEN_CALLS = {"curve_fit", "leastsq", "lstsq", "pinv", "solve", "inv", "polyfit"}
DYNAMIC_IMPORT_CALLS = {"__import__", "importlib", "import_module"}


def _module_source():
    return Path(c11_module.__file__).read_text(encoding="utf-8")


def _module_tree():
    return ast.parse(_module_source())


def _callee_name(node):
    """The bare name of a call's callee (``attr`` of an Attribute, ``id`` of a Name)."""
    func = node.func
    if isinstance(func, ast.Attribute):
        return func.attr
    if isinstance(func, ast.Name):
        return func.id
    return None


def _assignment_names(node):
    """The names bound by a module-level Assign/AnnAssign, for an offender report."""
    targets = node.targets if isinstance(node, ast.Assign) else [node.target]
    names = []
    for target in targets:
        names.extend(sub.id for sub in ast.walk(target) if isinstance(sub, ast.Name))
    return names or ["<unnamed assignment>"]


def test_structural_public_surface_has_no_inversion_symbol():
    """The public surface is frozen by exact tuple equality, order included: any addition,
    removal or reordering of ``__all__`` breaks this arm, and no exported or module-level
    symbol may be named after an inversion concept."""
    assert tuple(c11_module.__all__) == FROZEN_SURFACE

    names = list(FROZEN_SURFACE)
    for node in _module_tree().body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.append(node.name)

    offenders = [name for name in names if FORBIDDEN.search(name) is not None]
    assert offenders == []


def test_structural_module_imports_nothing_that_inverts():
    """Only the allow-listed top-level modules may be imported, and no banned module may
    be reached even as a submodule."""
    top = set()
    imported = []
    relative_offenders = []
    for node in ast.walk(_module_tree()):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported.append(alias.name)
                top.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                imported.append("<relative import>")
                relative_offenders.append(
                    (("." * node.level) + (node.module or ""), getattr(node, "lineno", None))
                )
            elif node.module is not None:
                imported.append(node.module)
                top.add(node.module.split(".")[0])

    assert sorted(top - ALLOWED_TOP_LEVEL) == []

    # A relative import is an import from ``emfit`` in disguise, and the module under test
    # imports nothing from the package: therefore ANY relative import is an offender
    # regardless of its target, and it is refused by name rather than by its module.
    assert relative_offenders == []

    banned_offenders = [
        module
        for module in imported
        if any(module == entry or module.startswith(entry + ".") for entry in BANNED)
    ]
    assert banned_offenders == []


def test_structural_module_forms_no_z0_constant():
    """No module-level assignment may evaluate ``sqrt``, no numeric literal anywhere in the
    source may be the free-space impedance or the vacuum permeability, and no identifier
    may name one."""
    tree = _module_tree()

    sqrt_offenders = []
    for node in tree.body:
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue
        forms_sqrt = any(
            (isinstance(sub, ast.Call) and _callee_name(sub) == "sqrt")
            or (isinstance(sub, ast.Attribute) and sub.attr == "sqrt")
            for sub in ast.walk(node.value)
        )
        if forms_sqrt:
            sqrt_offenders.extend(_assignment_names(node))
    assert sqrt_offenders == []

    constant_offenders = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Constant):
            continue
        value = node.value
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            continue
        # Both windows, not either: the absolute 1e-12 ohm is the frozen spec claim
        # (te_rulings_v7b.md:213); the relative 1e-6 catches a literal quoted to typical
        # few-significant-figure precision, e.g. 376.73, which the project docs quote.
        within_z0 = (
            abs(value - Z0_FREE_SPACE_OHM) <= 1.0e-12
            or abs(value - Z0_FREE_SPACE_OHM) <= 1.0e-6 * Z0_FREE_SPACE_OHM
        )
        within_mu0 = (
            abs(value - MU0_H_PER_M) <= 1.0e-12
            or abs(value - MU0_H_PER_M) <= 1.0e-6 * MU0_H_PER_M
        )
        constant_offenders.append(("Z0_FREE_SPACE", node.lineno, value)) if within_z0 else None
        constant_offenders.append(("MU0_VACUUM", node.lineno, value)) if within_mu0 else None
    assert constant_offenders == []

    identifier_offenders = []
    for node in ast.walk(tree):
        names = []
        if isinstance(node, ast.Name):
            names.append(node.id)
        elif isinstance(node, ast.arg):
            names.append(node.arg)
        elif isinstance(node, ast.Attribute):
            names.append(node.attr)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.append(node.name)
        for name in names:
            if re.search(r"(?i)(z0|eta0|mu0|eps0)", name) is not None:
                identifier_offenders.append(name)
    assert identifier_offenders == []


def test_structural_public_functions_return_declared_types_only():
    """Every public function declares a return annotation from the allow-list, and the set
    of public functions is exactly the four of the spec: no fifth public entry point."""
    missing_or_wrong = []
    public_names = set()
    for node in _module_tree().body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if node.name.startswith("_"):
            continue
        public_names.add(node.name)
        if node.returns is None:
            missing_or_wrong.append(node.name)
        elif ast.unparse(node.returns) not in ALLOWED_RETURNS:
            missing_or_wrong.append((node.name, ast.unparse(node.returns)))

    assert missing_or_wrong == []
    assert public_names == {
        "admit_two_plane_record",
        "derived_separation_m",
        "distinguishability_band",
        "amplification_factor",
    }


def test_structural_no_fitting_call():
    """No call anywhere in the module is a fit, a least-squares solve, a pseudo-inverse, a
    linear solve or a polynomial fit, and no call is a dynamic import -- a separate category,
    refused by its own assertion so that a failure says which kind fired."""
    offenders = []
    dynamic_import_offenders = []
    for node in ast.walk(_module_tree()):
        if not isinstance(node, ast.Call):
            continue
        name = _callee_name(node)
        if name is None:
            continue
        if name in FORBIDDEN_CALLS:
            offenders.append((name, getattr(node, "lineno", None)))
        elif name in DYNAMIC_IMPORT_CALLS or (
            isinstance(node.func, ast.Attribute) and node.func.attr == "import_module"
        ):
            dynamic_import_offenders.append((name, getattr(node, "lineno", None)))
    assert offenders == []
    assert dynamic_import_offenders == []


# --- positive controls: each guard is proved able to fail ---
#
# A structural guard that cannot fail is decoration, not evidence.  The five arms below
# each hand one guard a source that VIOLATES it, and require the guard to raise.  Nothing
# in emfit/two_plane_acquisition.py is touched: the text the guards read is swapped, for
# the duration of one arm only, and restored in a ``finally``.


def _mutated_source(old, new):
    """The REAL module source with exactly one occurrence of ``old`` replaced by ``new``.

    ``count == 1`` is asserted rather than assumed: a substitution that silently matched
    nothing would leave the guard reading the unmodified source, and the arm would then
    fail to raise for a reason that says nothing about the guard.
    """
    source = _module_source()
    assert source.count(old) == 1
    return source.replace(old, new)


class _patched_source:
    """Temporarily make the structural guards read ``text`` instead of the real source.

    The guards reach the source only through ``_module_source()`` (``_module_tree()``
    calls it), so swapping that module-level function is enough for guards 2-5, and is
    undone in ``__exit__`` whether the arm raises or not.

    Guard 1 is the exception: its frozen-surface clause is
    ``tuple(c11_module.__all__) == FROZEN_SURFACE``, evaluated on the imported module
    OBJECT, so a substitution inside the source text cannot move it.  An arm that needs
    that clause to fire therefore passes the reordered tuple as ``live_all`` and it is
    swapped on the module object too, and restored in the same ``__exit__``.
    """

    def __init__(self, text, live_all=None):
        self.text = text
        self.live_all = live_all
        self.saved_source = None
        self.saved_all = None

    def __enter__(self):
        self.saved_source = globals()["_module_source"]
        self.saved_all = c11_module.__all__
        globals()["_module_source"] = lambda: self.text
        if self.live_all is not None:
            c11_module.__all__ = self.live_all
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        globals()["_module_source"] = self.saved_source
        c11_module.__all__ = self.saved_all
        return False


def test_positive_control_guard1_rejects_reordered_public_surface():
    """Guard 1's freeze is ORDER-sensitive, not merely membership: the same twelve names
    in a different order must be refused.

    Technique: targeted string substitution on the real source (the ``__all__`` line of
    the module) rather than a fake module written from scratch, so the arm keeps the real
    module's every other property and differs only in the swap.  The pair swapped is
    indices 8 and 9, chosen because neither name is a substring of the other, so the
    failure message can name both without ambiguity.
    """
    reordered = (
        FROZEN_SURFACE[:8] + (FROZEN_SURFACE[9], FROZEN_SURFACE[8]) + FROZEN_SURFACE[10:]
    )
    assert reordered != FROZEN_SURFACE
    assert sorted(reordered) == sorted(FROZEN_SURFACE)  # a permutation: only order differs
    synthetic = _mutated_source(
        '"admit_two_plane_record", "derived_separation_m",',
        '"derived_separation_m", "admit_two_plane_record",',
    )
    with _patched_source(synthetic, live_all=reordered):
        assert '"derived_separation_m", "admit_two_plane_record",' in _module_source()
        assert tuple(c11_module.__all__) == reordered
        with pytest.raises(AssertionError) as excinfo:
            test_structural_public_surface_has_no_inversion_symbol()
        message = str(excinfo.value)
        # With a permuted surface the guard's ONLY reachable failing clause is the tuple
        # equality, and the message is that comparison; both swapped names appear in it.
        assert "derived_separation_m" in message
        assert "admit_two_plane_record" in message
    assert '"derived_separation_m", "admit_two_plane_record",' not in _module_source()
    assert tuple(c11_module.__all__) == FROZEN_SURFACE


def test_positive_control_guard2_rejects_relative_import():
    """Guard 2 refuses a relative import (an import from ``emfit`` in disguise) even when
    its target is not on the banned list.  Inserted on the line after ``__future__``, so
    the offender report names the module the clause refuses."""
    synthetic = _mutated_source(
        "from __future__ import annotations\n",
        "from __future__ import annotations\n\nfrom .ports import fit_beta\n",
    )
    with _patched_source(synthetic):
        assert "from .ports import fit_beta" in _module_source()
        with pytest.raises(AssertionError) as excinfo:
            test_structural_module_imports_nothing_that_inverts()
        # The relative-import assertion, not the top-level allow-list one: the report is
        # the offender tuple ('.ports', lineno).
        assert ".ports" in str(excinfo.value)
    assert "from .ports import fit_beta" not in _module_source()


def test_positive_control_guard5_rejects_dynamic_import():
    """Guard 5's dynamic-import clause (task item 3): a ``__import__`` CALL is invisible to
    guard 2's static walk of Import/ImportFrom nodes, so it is guard 5 that must catch it.
    Inserted inside a function body, where a run-time import would actually be made."""
    synthetic = _mutated_source(
        "    return not isinstance(value, str) or not value.strip()\n",
        '    __import__("numpy.linalg")\n'
        "    return not isinstance(value, str) or not value.strip()\n",
    )
    with _patched_source(synthetic):
        assert '__import__("numpy.linalg")' in _module_source()
        with pytest.raises(AssertionError) as excinfo:
            test_structural_no_fitting_call()
        # The dynamic-import assertion, not the fitting-call one: the offender report
        # names the callee itself.
        assert "'__import__'" in str(excinfo.value)
    assert '__import__("numpy.linalg")' not in _module_source()


def test_positive_control_guard3_rejects_z0_literal():
    """Guard 3's numeric window refuses the free-space impedance quoted to four
    significant figures (376.7303 is 1.37e-5 absolute and 3.6e-8 relative away), appended
    as a module-level assignment."""
    synthetic = _module_source() + "\n\nZ0_LOCAL = 376.7303\n"
    assert "Z0_LOCAL = 376.7303" in synthetic
    with _patched_source(synthetic):
        assert "Z0_LOCAL = 376.7303" in _module_source()
        with pytest.raises(AssertionError) as excinfo:
            test_structural_module_forms_no_z0_constant()
        # The constant window, not the identifier scan: the report is the
        # ('Z0_FREE_SPACE', lineno, value) tuple.
        assert "Z0_FREE_SPACE" in str(excinfo.value)
    assert "Z0_LOCAL = 376.7303" not in _module_source()


def test_positive_control_guard5_rejects_forbidden_fitting_call():
    """Guard 5's forbidden-call clause (task item 5): a polynomial fit inside a function
    body, which is a fit even though nothing is imported and no name matches."""
    synthetic = _mutated_source(
        "    return isinstance(value, Real) and not isinstance(value, bool) and math.isfinite(value)\n",
        "    _x = np.polyfit(a, b, 1)\n"
        "    return isinstance(value, Real) and not isinstance(value, bool) and math.isfinite(value)\n",
    )
    with _patched_source(synthetic):
        assert "_x = np.polyfit(a, b, 1)" in _module_source()
        with pytest.raises(AssertionError) as excinfo:
            test_structural_no_fitting_call()
        # The fitting-call assertion, not the dynamic-import one: the report names the
        # callee ('polyfit', lineno).
        assert "'polyfit'" in str(excinfo.value)
    assert "_x = np.polyfit(a, b, 1)" not in _module_source()

