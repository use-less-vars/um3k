"""Gate C7 -- an opt-in terminated-port source whose shift is bounded before the run.

The frozen text this gate implements lives in
``docs/prereg/prereg_pulse_reflection_v6.md`` (FROZEN; sha256
``9852a6a4d3642fe10bc56ae9227d800e751070baa4e8572c0966c2695b15b1b2``), ``:788-800``.
It is quoted below verbatim; the wording is the prereg's, the line breaks are this
file's::

    ### C7 -- Opt-in terminated-port source with a defensible R_src

    **Requirement.** A terminated-port source is opt-in. Its R_src must be justified
    by a number, a physical basis and an uncertainty. The default remains PEC.

    **Acceptance test.** For any run using a terminated source, print R_src with a bar
    and the physical basis for that value; run the same case with the PEC default and
    print the shift in |Gamma| between them. Pass condition: both runs printed, R_src
    justified, shift bounded and reported as its own term.

    **Passing licenses.** Using a terminated source for runs whose source reflection
    is characterised under C8.

    **Passing does NOT license.** Assuming R_src = 0, assuming a matched source, or
    quoting any Gamma from such a run before the C8 measurement exists.

Read against that text, exactly one of its clauses has a truth value that varies with
the thing C7 qualifies: "shift bounded". "Both runs printed" is a printing duty,
"R_src justified" is satisfiable for every R_src, and "reported as its own term" is a
format. So this module is the bound.

Why this module exists: the amendment, not the frozen text
----------------------------------------------------------
``docs/design/c_gate_amendments.md:246`` (verbatim, one table row):

    | ``C7`` | none -- no numeric truth is declared (``:793-795``) | **no** --
    "justified" is satisfiable for every ``R_src`` | no | fails (iii): a reporting
    checklist, not a discrimination |

and ``docs/design/c_gate_amendments.md:274-279`` (verbatim): "'Justified' is an
argument, and `:852` forbids passing by argument. Every value of `R_src` admits a
justification, so the gate passes for every `R_src` and tests it not at all. The shift
term is at least a measurable quantity. Minimal repair: declare a bar for the
PEC-versus-terminated shift *before* the run and require the shift to fall inside it --
i.e. require `R_src` to matter less than the bar for the claim being made. `R_src`'s own
value is then `C8`'s subject, and `C7` becomes a reporting gate, which is what it is."

So: the caller declares, before the run, the largest PEC-versus-terminated shift in
``|Gamma|`` that the claim being made can tolerate, and the measured shift must fall
inside it. R_src arrives here as a C8 ``GammaMeasurement`` and is CONSUMED. It is never
re-derived: this module does not know what a termination looks like physically, does not
import C1 or C8 to recompute the source reflection, opens no file, and holds no path by
which a run deck or a solver artefact could be read. That is C8's subject and stays
C8's subject.

A FAIL of this gate does not mean the run is bad. It means **R_src matters more than
the bar for the claim being made, and the claim needs C8.** That sentence is the whole
of the fail message, and it is deliberate: C7's remedy is a measurement, never a
tighter claim re-fitted to a number already seen.

The unit
--------
:class:`ShiftBar` -- the bound, as (*bar*, *basis*), frozen. A bar that can arrive by
omission, or be widened once the shift is known, is not a bar; it is a description.
:func:`declare_shift_bar` is its only constructor, and a bare float handed to
:func:`check_shift` is refused (``SHIFT_BAR_IS_A_CLAIM``), because a bar travelling
without the claim it is for can be re-read after the fact.

:class:`RunReflection` -- one run's Gamma, its kind (``PEC`` or ``TERMINATED``), and the
identity of the record it came from. The identity is required because of the first
refusal below.

:func:`check_shift` -- the acceptance test. Keyword-only, no default on the bar.

:func:`format_report` -- the page, because the frozen pass condition is partly a
printing duty.

Four states, the same four C1 and C8 use: ``PASS-AGREEMENT``,
``FAIL-DISAGREEMENT``, ``FAIL-NO-MEASUREMENT``, ``INDETERMINATE``. Only
``PASS-AGREEMENT`` is eligible, and -- as in C8 -- a bar of zero width is
``INDETERMINATE``, never agreement. Two rules are C7's own:

1. **One record twice is not two runs.** The shift is a difference of two runs. Two
   quantities drawn from one capture are not two runs, so a shift whose two halves
   share a record identity is refused outright (``ONE_RECORD_TWICE``), the way C1
   refuses a pair it cannot show is a pair. A refusal, not a state: there is no
   half-measurement to grade.
2. **A shift at the resolution of the algebra is not a measurement.** Above 1e-16
   (``SHIFT_RESOLUTION``) a difference means something; at or below it, it is the
   arithmetic cancelling to nothing -- C8 measured ``|dGamma|`` <= 7.9e-17 for analytic
   phasors and 1.121e-16 for a real pair whose mirror terms cancel exactly. A shift that
   small says the two arms are the same algebra, not that R_src is small, so it is
   ``INDETERMINATE`` with that sentence as its reason. It is never a pass.

The shift itself is ``delta = gamma_terminated - gamma_PEC`` and ``shift = |delta|``,
with ``delta_magnitudes = ||gamma_terminated| - |gamma_PEC||`` reported beside it. The
complex difference is the primary because ``||a| - |b|| <= |a - b|``: a magnitude-only
subtraction could report a small number while a phase rotation went unmentioned.

One quantity graded, and therefore one bar
------------------------------------------
C7 grades exactly ONE quantity: the complex difference magnitude
``|Gamma_terminated - Gamma_pec|``. One graded number needs one bar -- the ``shift_bar``
declared for the claim -- which is why no second bar is needed, and why this module takes
no bar on R_src's phase: a caller-settable bar that no state compares is a licence, not a
decoration, so the phase bar is gone rather than printed. R_src's phase survives where it
was measured, in the complex ``source_reflection`` the page prints. The printed magnitude
difference ``||Gamma_terminated| - |Gamma_pec||`` is reported beside the graded shift and
may not be quoted as the graded shift: here it is 6.683324e-03 against a graded
9.742394e-03, and the smaller of the two is not the number this gate decided on.

There is no phase blindness in C7
---------------------------------
C7's graded quantity is the complex difference, so a pure phase rotation IS caught.
Measured: ``|Gamma|`` = 0.35 with phase +0.05 rad gives a graded shift of 1.749818e-02 =
2``|Gamma|``sin(dphi/2) = 0.01749817714029863 (rel 1e-12), while the magnitude difference
stays at 5.551e-17 -- a ratio of ~3.2e14. So there is NO phase blindness in C7. What the
magnitude difference can do is make a phase rotation look invisible, which is exactly why
it is printed beside the graded quantity and never instead of it.

What this gate cannot test
--------------------------
The shift is a difference of two runs, so **any error common to both runs cancels in
it**. A common scale -- a miscounted sample interval, a gain applied to both arms, a
window that shortens both records equally -- is invisible to C7 exactly as it is
invisible to C8, and for the same reason. The prereg already states the shape of this
(``:920-924``): run-to-run scatter measures none of those, and a zero scatter is
evidence about the solver's determinism, not about the measurement. C7 bounds the source
termination's effect on the record and nothing else. It does not license quoting a Gamma
(``:797-800``): that licence is C8's, and passing C7 is not passing C8.

What this module does not do
----------------------------
No R_src value is computed, propagated or corrected for; C8's ``Correction`` is the
object for that. No bar has a default and no bar is chosen here. No run is read. The only
arithmetic is a complex subtraction, a magnitude and a comparison, so the module imports
``math`` and nothing else -- no solver, no numpy array, no file handle.

Citation: prereg v6:788-800 (frozen); amendment
``docs/design/c_gate_amendments.md:246`` and ``:274-279``.
"""

from __future__ import annotations

import math
from typing import NamedTuple

# deliberate and acyclic: emfit/source_reflection.py imports only math, typing and
# emfit/pulse_probe_pairing.py, so this edge cannot form a cycle
from emfit.source_reflection import AcceptanceBar, UncertaintyBar

__all__ = [
    "PASS_AGREEMENT",
    "FAIL_DISAGREEMENT",
    "FAIL_NO_MEASUREMENT",
    "INDETERMINATE",
    "STATES",
    "PEC",
    "TERMINATED",
    "SHIFT_RESOLUTION",
    "PREREG_CITATION",
    "AMENDMENT_CITATION",
    "SHIFT_BAR_REQUIRED",
    "SHIFT_BAR_IS_A_CLAIM",
    "SHIFT_BAR_MALFORMED",
    "SHIFT_BAR_NO_BASIS",
    "NO_RUN",
    "RUN_IS_NOT_A_RUN",
    "RUN_HAS_NO_RECORD",
    "RUN_HAS_NO_GAMMA",
    "SHIFT_NOT_PEC_VERSUS_TERMINATED",
    "ONE_RECORD_TWICE",
    "NO_SOURCE_MEASUREMENT",
    "SOURCE_HAS_NO_NUMBER",
    "SOURCE_HAS_NO_BASIS",
    "SOURCE_HAS_NO_UNCERTAINTY",
    "SOURCE_NOT_QUALIFIED",
    "ShiftBar",
    "RunReflection",
    "ShiftMeasurement",
    "TerminatedSourceRefused",
    "ShiftBarRefused",
    "RunRefused",
    "OneRecordTwice",
    "SourceNotMeasured",
    "declare_shift_bar",
    "check_shift",
    "format_report",
]

# ---------------------------------------------------------------------------
# citations
# ---------------------------------------------------------------------------
PREREG_CITATION = "v6:788-800 (frozen)"
AMENDMENT_CITATION = "docs/design/c_gate_amendments.md:246, :274-279"

# ---------------------------------------------------------------------------
# the four states -- C1's and C8's names, unchanged
# ---------------------------------------------------------------------------
PASS_AGREEMENT = "PASS-AGREEMENT"
FAIL_DISAGREEMENT = "FAIL-DISAGREEMENT"
FAIL_NO_MEASUREMENT = "FAIL-NO-MEASUREMENT"
INDETERMINATE = "INDETERMINATE"
STATES = (PASS_AGREEMENT, FAIL_DISAGREEMENT, FAIL_NO_MEASUREMENT, INDETERMINATE)

#: The two kinds of run the acceptance test compares.  Both present, once each.
PEC = "PEC"
TERMINATED = "TERMINATED"

#: The resolution of the algebra: a shift at or below this is the arithmetic cancelling
#: to nothing, not a measurement of R_src's effect.  Basis is C8's measured floor --
#: ``|dGamma|`` <= 7.9e-17 for analytic phasors, 1.121e-16 for a real pair whose mirror
#: terms cancel exactly (``emfit/source_reflection.py:84``, ``:101``).
SHIFT_RESOLUTION = 1e-16

#: The algebraic resolution floor of a ``|Gamma|`` magnitude bar.  This is the resolution
#: of the algebra on a noiseless closed-form record -- ``|dGamma|`` <= 7.9e-17 for analytic
#: phasors (``emfit/source_reflection.py:84``, ``:101``) -- and it is NOT a measurement
#: uncertainty.  A ``magnitude_bar_uncertainty`` at or below it means no uncertainty was
#: supplied, and is refused as such: the floor is a numerical safeguard, and the frozen
#: asks for an uncertainty, not for a safeguard.  Pinned equal to the floor declared in
#: ``emfit/source_reflection.py`` (``FLOOR_IS_NOT_A_BAR``, ``:296-308``) by
#: ``tests/test_c7_c8_source_reflection.py``, so the two can never drift apart.
ALGEBRA_FLOOR = 1e-6

#: The declared unit of a bar on ``|Gamma|``.  ``|Gamma|`` is dimensionless, and the unit is
#: still declared: a bar travelling with no unit is a number that could be read as ohms,
#: as radians, or as nothing at all.
MAGNITUDE_BAR_UNITS = "|Gamma|"

# ---------------------------------------------------------------------------
# refusal names -- the text lives here, never at a raise site.  The citations are
# concatenated rather than %-formatted, so a raise site can `.format` its own values
# without having to count the citation placeholders.
# ---------------------------------------------------------------------------
_BOTH = " (" + PREREG_CITATION + "; " + AMENDMENT_CITATION + ")"
_FROZEN = " (" + PREREG_CITATION + ")"
_AMEND = " (" + AMENDMENT_CITATION + ")"

SHIFT_BAR_REQUIRED = (
    "C7: shift_bar is required and has no default -- the bar for the "
    "PEC-versus-terminated shift is declared before the run, so it cannot be chosen by "
    "omitting it" + _BOTH)

SHIFT_BAR_IS_A_CLAIM = (
    "C7: shift_bar must be a ShiftBar built by declare_shift_bar(value, basis), not "
    "{bar!r}. The bar is a claim about what this run is for, and a number travelling "
    "without its claim can be re-read once the shift is known" + _AMEND)

SHIFT_BAR_MALFORMED = (
    "C7: shift_bar must be a finite, non-negative width in |Gamma|, not {bar!r}. A bar "
    "is a width; anything else is not a bound" + _AMEND)

SHIFT_BAR_NO_BASIS = (
    "C7: shift_bar carries no basis, and an unjustified bar is the argument the "
    "amendment rejects -- a bar is the bar *for a named claim*, so the claim is part of "
    "the number" + _AMEND)

SHIFT_BAR_NO_UNITS = (
    "C7: declare_shift_bar was given no usable unit (units={units!r}, expected "
    "{expected!r}). A width without a unit is a number, not a claim: |Gamma| is "
    "dimensionless and must say so." + _AMEND)

NO_RUN = (
    "C7: {name} is required -- the acceptance test compares two runs, the case driven "
    "with the PEC default and the same case driven with the terminated source, and a "
    "missing run is not a zero shift" + _FROZEN)

RUN_IS_NOT_A_RUN = (
    "C7: {name} must be a RunReflection carrying its Gamma, its kind and the identity "
    "of the record it came from, not {run!r}. A run that cannot name its record cannot "
    "be shown to be a second run at all" + _FROZEN)

RUN_HAS_NO_RECORD = (
    "C7: {name} carries no record identity, and the shift is a difference of two runs. "
    "Two quantities that cannot be shown to come from different records are not a "
    "difference, so the shift is refused rather than graded" + _FROZEN)

RUN_HAS_NO_GAMMA = (
    "C7: {name} carries no Gamma, so there is no shift to bound -- a run that was never "
    "reduced is not a run with zero shift" + _FROZEN)

SHIFT_NOT_PEC_VERSUS_TERMINATED = (
    "C7: the comparison must be one PEC run against one TERMINATED run; this one is "
    "{pec_kind!r} against {terminated_kind!r}. Any other pair measures something other "
    "than the source termination's effect, and the bar was declared for the source "
    "termination" + _FROZEN)

ONE_RECORD_TWICE = (
    "C7: both runs name the same defining record ({record_id!r}). Two quantities drawn "
    "from one capture are not two runs, so their difference is not a shift -- the same "
    "refusal C1 makes for a pair drawn from one capture" + _BOTH)

NO_SOURCE_MEASUREMENT = (
    "C7: source_measurement is required -- the terminated source's own reflection as "
    "measured under C8. C7 consumes that measurement and never re-derives it: without "
    "it there is no basis for the terminated run, and v6:799-800 declines to license "
    "quoting any Gamma from such a run" + _FROZEN)

SOURCE_HAS_NO_NUMBER = (
    "C7: source_measurement carries no usable measured reflection ({value!r}). The "
    "frozen requirement is that R_src be justified by a number, and a record with no "
    "number is a record with no R_src" + _FROZEN)

SOURCE_HAS_NO_BASIS = (
    "C7: source_measurement declares no physical basis (provenance_route={route!r}, "
    "provenance_citation={citation!r}). The frozen requirement is a number, a physical "
    "basis and an uncertainty -- all three, and the basis is not inferable from the "
    "other two" + _FROZEN)

SOURCE_HAS_NO_UNCERTAINTY = (
    "C7: source_measurement carries no usable bar "
    "(magnitude_bar_uncertainty={uncertainty!r}). "
    "A source reflection quoted without an uncertainty is a point claim, and the frozen "
    "requirement asks for three things of which the uncertainty is one" + _FROZEN)

SOURCE_BAR_IS_THE_FLOOR = (
    "C7: source_measurement's magnitude_bar_uncertainty={uncertainty!r} is at or below the "
    "resolution floor ALGEBRA_FLOOR={floor!r}, so no measurement uncertainty was supplied. "
    "The floor is the resolution of the algebra on a noiseless record, NOT a measurement "
    "uncertainty, and a bar at the floor is a point claim wearing a bar's clothes. Supply an "
    "independently supported bar STRICTLY greater than the floor, with its basis and units "
    "-- C1's declared propagation, section_impedance_bar() = 0.2037474753929583 ohm on Z, "
    "carried through dGamma/dZ = 2*Z0/(Z + Z0)^2, is the one such input that exists in "
    "this tree (emfit/pulse_probe_pairing.py:213-225, 330-350)" + _BOTH)

SOURCE_BAR_HAS_NO_BASIS = (
    "C7: source_measurement's magnitude_bar_uncertainty={uncertainty!r} carries no basis "
    "(basis={basis!r}). A bar is a claim about a measurement, and a claim "
    "has to be stated: the basis names the independent input the width comes from. A "
    "restated number is not a basis -- a bar written out again in words is still a bare "
    "number" + _BOTH)

SOURCE_BAR_HAS_NO_UNITS = (
    "C7: source_measurement's magnitude_bar_uncertainty={uncertainty!r} carries no usable "
    "unit (units={units!r}, expected {expected!r}). A width without a unit is a "
    "number that can be misread as ohms or as radians; a |Gamma| bar is dimensionless and "
    "must say so" + _BOTH)

SOURCE_BAR_IS_AN_ACCEPTANCE_BAR = (
    "C7: source_measurement's magnitude_bar_uncertainty is an AcceptanceBar "
    "({bar!r}). C8's grading bar says what counts as agreement -- it is a tolerance, "
    "not a measurement uncertainty, and one number cannot carry both roles (R2, 'one "
    "number, two roles'). C7 consumes the source's own uncertainty, which must carry "
    "independent provenance." + _BOTH)

SOURCE_NOT_QUALIFIED = (
    "C7: source_measurement is {state!r}, not an eligible 'PASS-AGREEMENT' "
    "(eligible={eligible!r}). A source that C8 has not itself passed cannot license a "
    "shift here: an unmeasured source would make any shift admissible, which is the "
    "reporting checklist the amendment rejects" + _BOTH)


# ---------------------------------------------------------------------------
# exceptions
# ---------------------------------------------------------------------------
class TerminatedSourceRefused(ValueError):
    """C7 refused to grade: there is no measurement to grade.

    A refusal is not a state.  As in C1 and C8, inputs that cannot support the
    measurement at all raise rather than grading a half-measurement -- "not a coarse
    Gamma, none" (v6:692).
    """


class ShiftBarRefused(TerminatedSourceRefused):
    """The bar is missing, malformed, or has no claim attached to it."""


class RunRefused(TerminatedSourceRefused):
    """One of the two runs is absent, unnamed, unreduced, or not the right kind."""


class OneRecordTwice(TerminatedSourceRefused):
    """Both halves of the proposed shift name the same defining record."""


class SourceNotMeasured(TerminatedSourceRefused):
    """The C8 measurement of R_src is absent, numberless, baseless, or unqualified."""


# ---------------------------------------------------------------------------
# the unit
# ---------------------------------------------------------------------------
class ShiftBar(NamedTuple):
    """The largest PEC-versus-terminated shift in ``|Gamma|`` the claim can tolerate.

    ``bar`` is a width, ``basis`` is the claim it was declared for.  Both are required
    and neither can be edited afterwards: the amendment requires the bar to exist before
    the run, and a mutable bar is a bar that can be widened once the shift is known
    (``docs/design/c_gate_amendments.md:277-279``).

    The width is dimensionless -- ``|Gamma|`` -- and it says so: the unit travels with the
    number, so a caller cannot hand C7 a width carrying no unit at all.
    """

    bar: float
    basis: str
    units: str = MAGNITUDE_BAR_UNITS


class RunReflection(NamedTuple):
    """One run: its Gamma, which kind it is, and the record it came from.

    ``record_id`` is the identity that makes two runs two -- it is what
    :func:`check_shift` compares to refuse a "shift" computed from one capture twice.
    ``record`` is the artefact itself, carried so a report can name it; it is never
    parsed, opened or read.
    """

    label: str
    kind: str
    gamma: complex
    record_id: str
    record: object = None


class ShiftMeasurement(NamedTuple):
    """The C7 report -- the acceptance test's data, with the page as a rendering.

    The frozen test asks for three printed things (R_src with a bar, the physical basis
    for that value, and the shift as its own term) and the amendment adds the bound.
    All four are fields here, so a test asserts fields rather than text.
    """

    pec_label: str
    terminated_label: str
    gamma_pec: complex
    gamma_terminated: complex
    delta: complex
    shift: float                      # |delta|
    delta_magnitudes: float           # ||gamma_t| - |gamma_p||, reported beside it
    shift_bar: float
    shift_bar_basis: str
    shift_in_bars: float              # shift / shift_bar (inf if the bar is 0)
    resolution: float                 # SHIFT_RESOLUTION, carried on the record
    source_reflection: complex        # consumed from C8, never re-derived here
    source_magnitude: float
    source_magnitude_bar: float
    source_basis: str
    source_citation: str
    source_state: str
    pec_record: str
    terminated_record: str
    state: str                        # one of STATES
    eligible: bool                    # True only for PASS-AGREEMENT
    reason: str


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------
def _finite(value) -> bool:
    """True when ``value`` is a finite real number."""
    try:
        return math.isfinite(float(value))
    except (TypeError, ValueError):
        return False


def _blank(value) -> bool:
    """True when ``value`` is None or an empty/whitespace-only string."""
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    return False


#: Everything a restated number can be spelled with.  Used by :func:`_restated_number`.
_NUMBER_CHARS = frozenset("0123456789+-.eE_ ")


def _restated_number(value) -> bool:
    """True when a claimed 'basis' is the bar written out again, e.g. ``'1e-6'``.

    A basis names the independent input a width comes from.  ``'0.05'`` -- or ``'1e-6'``
    -- names nothing: it repeats the number.  The test is deliberately narrow (only
    digits, sign, decimal point, exponent and padding), so that every real basis a caller
    might write survives it.
    """
    if not isinstance(value, str):
        return False
    text = value.strip()
    return bool(text) and set(text) <= _NUMBER_CHARS


# ---------------------------------------------------------------------------
# the bar
# ---------------------------------------------------------------------------
def declare_shift_bar(value, basis, units=MAGNITUDE_BAR_UNITS):
    """Declare the bound for the PEC-versus-terminated shift, before the run.

    ``value`` is a width in ``|Gamma|``: finite, non-negative, and zero is allowed but
    can never pass (a bar of zero width is a claim of infinite precision no measurement
    supports).  ``basis`` names in words the claim the bar is for, and is required -- the
    amendment's objection to the frozen gate is that an unjustified number is an
    argument, and the answer is not to move the argument onto the bar.  ``units`` is the
    unit the width is stated in and must be ``|Gamma|``: ``|Gamma|`` is dimensionless, and
    a bar that does not say so is a number a reader could take for ohms or for radians.

    Returns a frozen :class:`ShiftBar`.  There is no other way to make one, and no way to
    widen one afterwards.
    """
    if value is None:
        raise TypeError(SHIFT_BAR_REQUIRED)
    if not isinstance(basis, str) or _blank(basis):
        # a non-string basis has no basis at all: it is refused as such, rather than
        # escaping as an AttributeError from ``basis.strip()`` below
        raise ShiftBarRefused(SHIFT_BAR_NO_BASIS)
    if isinstance(value, bool) or _blank(value):
        raise ShiftBarRefused(SHIFT_BAR_MALFORMED.format(bar=value))
    try:
        bar = float(value)
    except (TypeError, ValueError):
        raise ShiftBarRefused(SHIFT_BAR_MALFORMED.format(bar=value))
    if not math.isfinite(bar) or bar < 0.0:
        raise ShiftBarRefused(SHIFT_BAR_MALFORMED.format(bar=value))
    if (not isinstance(units, str) or _blank(units)
            or units.strip() != MAGNITUDE_BAR_UNITS):
        raise ShiftBarRefused(
            SHIFT_BAR_NO_UNITS.format(units=units, expected=MAGNITUDE_BAR_UNITS))
    return ShiftBar(bar=bar, basis=basis.strip(), units=units.strip())


# ---------------------------------------------------------------------------
# consuming C8's measurement
# ---------------------------------------------------------------------------
def _consume_source(source):
    """Read R_src off a C8 record, or refuse.  Nothing is recomputed here.

    The uncertainty is read from the record's ``magnitude_bar_uncertainty`` field, as an
    :class:`~emfit.source_reflection.UncertaintyBar`.  Nine refusals, in the order they
    are applied -- the frozen requirement names a number, a physical basis and an
    uncertainty, and eligibility, because a source C8 has not passed is a source that
    was never measured and cannot license a shift:

    1. no record at all (:data:`NO_SOURCE_MEASUREMENT`);
    2. no measured number (:data:`SOURCE_HAS_NO_NUMBER`);
    3. no provenance basis, route or citation (:data:`SOURCE_HAS_NO_BASIS`);
    4. no uncertainty (:data:`SOURCE_HAS_NO_UNCERTAINTY`) -- absent, not an
       :class:`UncertaintyBar`, or not a positive width;
    5. the uncertainty is an :class:`~emfit.source_reflection.AcceptanceBar`
       (:data:`SOURCE_BAR_IS_AN_ACCEPTANCE_BAR`) -- refused BY NAME, before any width,
       basis or unit is looked at: C8's grading bar says what counts as agreement, so it
       is a tolerance and not a measurement uncertainty, and one number cannot carry both
       roles (R2, 'one number, two roles');
    6. a width at or below :data:`ALGEBRA_FLOOR` (:data:`SOURCE_BAR_IS_THE_FLOOR`): the
       floor is the resolution of the algebra on a noiseless record, not a measurement;
    7. a bar with no basis, or a basis that only restates the number
       (:data:`SOURCE_BAR_HAS_NO_BASIS`);
    8. a bar with no unit, or a unit that is not ``|Gamma|``
       (:data:`SOURCE_BAR_HAS_NO_UNITS`);
    9. a source C8 has not itself passed (:data:`SOURCE_NOT_QUALIFIED`).
    """
    if source is None:
        raise SourceNotMeasured(NO_SOURCE_MEASUREMENT)

    magnitude = getattr(source, "magnitude_measured", None)
    if _blank(magnitude) or not _finite(magnitude):
        raise SourceNotMeasured(SOURCE_HAS_NO_NUMBER.format(value=magnitude))

    route = getattr(source, "provenance_route", None)
    citation = getattr(source, "provenance_citation", None)
    if _blank(route) or _blank(citation):
        raise SourceNotMeasured(
            SOURCE_HAS_NO_BASIS.format(route=route, citation=citation))

    bar = getattr(source, "magnitude_bar_uncertainty", None)
    if bar is None:
        raise SourceNotMeasured(
            SOURCE_HAS_NO_UNCERTAINTY.format(uncertainty=bar))
    if isinstance(bar, AcceptanceBar):
        # C8's grading bar and C7's consumed uncertainty are two roles of one number
        # (R2), and they are not interchangeable: a tolerance says what counts as
        # agreement, an uncertainty says how uncertain the source is.  Refused BY NAME,
        # before any width/basis/unit test, so the fault reported is the conflation
        # itself and not a missing field.
        raise SourceNotMeasured(
            SOURCE_BAR_IS_AN_ACCEPTANCE_BAR.format(bar=bar))
    if not isinstance(bar, UncertaintyBar):
        # a bare float, a string, a bool: a bar that is not an UncertaintyBar was never
        # declared, and an undeclared width carries no basis and no unit
        raise SourceNotMeasured(
            SOURCE_HAS_NO_UNCERTAINTY.format(uncertainty=bar))
    if (isinstance(bar.width, (bool, str, bytes)) or not _finite(bar.width)
            or float(bar.width) <= 0.0):
        # a bool and a string are not numbers here even when float() accepts them
        # (float('0.05') == 0.05, float(True) == 1.0): a bar is a measured width, and a
        # width that arrives as text or as a truth value has not been measured
        raise SourceNotMeasured(
            SOURCE_HAS_NO_UNCERTAINTY.format(uncertainty=bar))

    # the floor is not an uncertainty: a bar at or below it is a numerical safeguard
    # standing where a measurement was asked for, and it is refused as such -- with its
    # own refusal name, because SOURCE_HAS_NO_UNCERTAINTY would report the wrong fault
    if float(bar.width) <= ALGEBRA_FLOOR:
        raise SourceNotMeasured(
            SOURCE_BAR_IS_THE_FLOOR.format(uncertainty=float(bar.width),
                                           floor=ALGEBRA_FLOOR))

    if not isinstance(bar.basis, str) or _blank(bar.basis) or _restated_number(bar.basis):
        raise SourceNotMeasured(
            SOURCE_BAR_HAS_NO_BASIS.format(uncertainty=float(bar.width),
                                           basis=bar.basis))

    if (not isinstance(bar.units, str) or _blank(bar.units)
            or bar.units.strip() != MAGNITUDE_BAR_UNITS):
        raise SourceNotMeasured(
            SOURCE_BAR_HAS_NO_UNITS.format(uncertainty=float(bar.width),
                                           units=bar.units,
                                           expected=MAGNITUDE_BAR_UNITS))

    state = getattr(source, "state", None)
    eligible = getattr(source, "eligible", None)
    if state != PASS_AGREEMENT or eligible is not True:
        raise SourceNotMeasured(
            SOURCE_NOT_QUALIFIED.format(state=state, eligible=eligible))

    gamma = getattr(source, "gamma_measured", None)
    if _blank(gamma):
        gamma = complex(float(magnitude), 0.0)
    return {
        "gamma": complex(gamma),
        "magnitude": float(magnitude),
        "magnitude_bar": float(bar.width),
        "basis": "%s (%s)" % (route, citation),
        "citation": str(citation),
        "state": str(state),
    }


def _check_run(run, name):
    """One run, or a refusal naming which run and why."""
    if run is None:
        raise RunRefused(NO_RUN.format(name=name))
    if not isinstance(run, RunReflection):
        raise RunRefused(RUN_IS_NOT_A_RUN.format(name=name, run=run))
    if _blank(run.record_id):
        raise RunRefused(RUN_HAS_NO_RECORD.format(name=name))
    if run.gamma is None:
        raise RunRefused(RUN_HAS_NO_GAMMA.format(name=name))
    return run


# ---------------------------------------------------------------------------
# the gate
# ---------------------------------------------------------------------------
def check_shift(*, shift_bar, pec, terminated, source_measurement):
    """Grade the PEC-versus-terminated shift against a bar declared before the run.

    ``shift_bar`` is keyword-only with no default: a bound that can arrive by omission is
    a bound the claimant did not make.  ``None`` raises :class:`TypeError`, as C8's
    ``magnitude_bar`` does (``emfit/source_reflection.py:580-582``); anything that is not
    a :class:`ShiftBar` raises :class:`ShiftBarRefused`, so the bar always travels with
    the claim it is for.

    ``pec`` and ``terminated`` are :class:`RunReflection` -- the same case driven with
    the PEC default and with the terminated source.  ``source_measurement`` is C8's
    ``GammaMeasurement`` for that source; it is read, never recomputed.

    Returns one :class:`ShiftMeasurement`.  The state precedence is C8's, with C7's
    resolution rule inserted before the comparison:

    1. a non-finite number anywhere -> ``FAIL-NO-MEASUREMENT``;
    2. a shift bar of zero width -> ``INDETERMINATE``, never agreement;
    3. a shift at or below :data:`SHIFT_RESOLUTION` -> ``INDETERMINATE``, because the
       difference is arithmetic cancelling, not a measurement of R_src;
    4. ``shift <= shift_bar`` -> ``PASS-AGREEMENT``, the only eligible state;
    5. otherwise -> ``FAIL-DISAGREEMENT``, which means R_src matters more than the bar
       for this claim and the claim needs C8.

    A refusal is not a state: a missing run, two draws from one record, or a source with
    no number, no basis, no uncertainty or no C8 pass has nothing to grade, so it raises.
    """
    if shift_bar is None:
        raise TypeError(SHIFT_BAR_REQUIRED)
    if not isinstance(shift_bar, ShiftBar):
        raise ShiftBarRefused(SHIFT_BAR_IS_A_CLAIM.format(bar=shift_bar))
    if (not math.isfinite(shift_bar.bar) or shift_bar.bar < 0.0
            or _blank(shift_bar.basis)):
        raise ShiftBarRefused(SHIFT_BAR_MALFORMED.format(bar=shift_bar))

    pec = _check_run(pec, "pec")
    terminated = _check_run(terminated, "terminated")

    if pec.kind != PEC or terminated.kind != TERMINATED:
        raise RunRefused(
            SHIFT_NOT_PEC_VERSUS_TERMINATED.format(
                pec_kind=pec.kind, terminated_kind=terminated.kind))

    same_record = (str(pec.record_id) == str(terminated.record_id))
    if not same_record and pec.record is not None and terminated.record is not None:
        same_record = pec.record is terminated.record
    if same_record:
        raise OneRecordTwice(
            ONE_RECORD_TWICE.format(record_id=pec.record_id))

    source = _consume_source(source_measurement)

    gamma_pec = complex(pec.gamma)
    gamma_terminated = complex(terminated.gamma)
    delta = gamma_terminated - gamma_pec
    shift = abs(delta)
    delta_magnitudes = abs(abs(gamma_terminated) - abs(gamma_pec))
    bar = float(shift_bar.bar)
    shift_in_bars = float("inf") if bar == 0.0 else shift / bar

    numbers_finite = all(
        _finite(part) for part in (
            gamma_pec.real, gamma_pec.imag, gamma_terminated.real,
            gamma_terminated.imag, source["gamma"].real, source["gamma"].imag,
            shift, delta_magnitudes))

    if not numbers_finite:
        state = FAIL_NO_MEASUREMENT
        reason = (
            "a non-finite number in the comparison (PEC %r, terminated %r): a "
            "measurement that did not happen is not a zero shift (invariant 8: silent "
            "failure is the default mode)" % (gamma_pec, gamma_terminated))
    elif bar == 0.0:
        state = INDETERMINATE
        reason = (
            "the shift bar has zero width: a bar of zero width is a claim of infinite "
            "precision no measurement supports, so no measured shift can meet it and "
            "this is INDETERMINATE, never agreement (the rule C8 applies at "
            "emfit/source_reflection.py:571)")
    elif shift <= SHIFT_RESOLUTION:
        state = INDETERMINATE
        reason = (
            "the shift |Gamma_terminated - Gamma_PEC| = %.3e is at or below the "
            "resolution of the algebra (%.0e): a difference this small between two "
            "runs of one algebra is the arithmetic cancelling, not a measurement of "
            "R_src's effect. C7 will not certify it as a bounded shift; the claim "
            "needs C8's direct measurement" % (shift, SHIFT_RESOLUTION))
    elif shift <= bar:
        state = PASS_AGREEMENT
        reason = (
            "shift %.6e is inside the %.6e declared for this claim (%s): R_src matters "
            "less than the bar, which is what %s asks this gate to establish"
            % (shift, bar, shift_bar.basis, PREREG_CITATION))
    else:
        state = FAIL_DISAGREEMENT
        reason = (
            "shift %.6e exceeds the %.6e declared for this claim (%s) by %.6e "
            "(%.1f bars): R_src matters more than the bar for the claim being made, "
            "so the claim needs C8 -- not a wider bar, and not a quieter number"
            % (shift, bar, shift_bar.basis, shift - bar, shift_in_bars))

    return ShiftMeasurement(
        pec_label=pec.label,
        terminated_label=terminated.label,
        gamma_pec=gamma_pec,
        gamma_terminated=gamma_terminated,
        delta=delta,
        shift=shift,
        delta_magnitudes=delta_magnitudes,
        shift_bar=bar,
        shift_bar_basis=shift_bar.basis,
        shift_in_bars=shift_in_bars,
        resolution=SHIFT_RESOLUTION,
        source_reflection=source["gamma"],
        source_magnitude=source["magnitude"],
        source_magnitude_bar=source["magnitude_bar"],
        source_basis=source["basis"],
        source_citation=source["citation"],
        source_state=source["state"],
        pec_record=str(pec.record_id),
        terminated_record=str(terminated.record_id),
        state=state,
        eligible=state == PASS_AGREEMENT,
        reason=reason)


# ---------------------------------------------------------------------------
# the page
# ---------------------------------------------------------------------------
def _g(value):
    """A complex Gamma as ``a+bi`` with six figures, without numpy's repr."""
    return "%.6e%+.6ei" % (value.real, value.imag)


def _bars(value):
    """A bar count, with the infinite case said out loud rather than printed as inf."""
    if not _finite(value):
        return "undefined (a zero-width bar admits no count)"
    return "%.3f" % value


def format_report(result):
    """Render one :class:`ShiftMeasurement` as the page the frozen test asks to print.

    v6:793-795 asks for R_src with a bar and the physical basis for that value, and for
    the shift between the two runs "bounded and reported as its own term".  So the page
    carries: which two runs, and from which records; the consumed R_src with its bar and
    its basis; the shift with the magnitude-only difference beside it; the bar it was
    judged against and the claim that bar was declared for; and the state.  Then the
    reason, verbatim.

    This is a rendering.  The evidence is the fields, which is what a test asserts;
    nothing here decides a state or widens a bar.
    """
    if result is None:
        raise TypeError("C7: format_report needs a ShiftMeasurement, not None")

    lines = [
        "C7 -- opt-in terminated-port source, shift bounded before the run (%s)"
        % PREREG_CITATION,
        "",
        "  runs compared",
        "    PEC default   %-24s gamma = %s  (record %s)"
        % (result.pec_label, _g(result.gamma_pec), result.pec_record),
        "    terminated    %-24s gamma = %s  (record %s)"
        % (result.terminated_label, _g(result.gamma_terminated),
           result.terminated_record),
        "",
        "  R_src, consumed from C8, never re-derived here",
        "    R_src         %s" % _g(result.source_reflection),
        "    |R_src|       %.6e  +/- %.6e (magnitude; no bar on phase -- C7 grades "
        "|Delta Gamma|, so R_src's phase is carried only in the complex value above)"
        % (result.source_magnitude, result.source_magnitude_bar),
        "    physical basis  %s" % result.source_basis,
        "    C8 state      %s" % result.source_state,
        "",
        "  the shift, as its own term",
        "    |Gamma_t - Gamma_p|       %.6e" % result.shift,
        "    ||Gamma_t| - |Gamma_p||   %.6e" % result.delta_magnitudes,
        "    declared bar              %.6e  (%s)"
        % (result.shift_bar, result.shift_bar_basis),
        "    shift in bars             %s" % _bars(result.shift_in_bars),
        "    resolution of the algebra %.0e" % result.resolution,
        "",
        "  state  %s%s" % (result.state,
                          "  (eligible)" if result.eligible else "  (not eligible)"),
        "  %s" % result.reason,
        "",
        "  citation: prereg %s; amendment %s" % (PREREG_CITATION,
                                                 AMENDMENT_CITATION),
    ]
    return "\n".join(lines)
