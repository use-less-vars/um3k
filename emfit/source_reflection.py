"""Gate C8 -- the source reflection at the port plane, measured and not inferred.

Frozen source, verbatim
-----------------------
``docs/prereg/prereg_pulse_reflection_v6.md:802-815`` is C8 (v6:802), "Direct
measurement of source reflection at the port plane".  The requirement
(v6:804-805) is: "The source reflection at the port plane is measured directly,
with uncertainty.  It is never inferred from a fit residual."  The acceptance test
(v6:807-809) is: "Drive the source into a known termination at the port plane and
measure the reflected wave at that plane with the C1 probe pair; report magnitude
and phase with bars and name the record.  Pass condition: the measurement, its
bars, and its defining record are all printed."  v6:811-812 is what passing
licenses: "Correcting a Gamma for source mismatch, the correction carried as its
own term with its own bar."  v6:814-815 is what it does not: "Inverting a fit
residual to recover a source reflection, or reporting a Gamma \"corrected\" by a
source term that was never measured."

Why this module exists at all (the amendment, not the frozen text)
-----------------------------------------------------------------
``docs/design/c_gate_amendments.md:247`` rules that C8 "fails (iii) as written":
its pass condition is that three things are *printed* (v6:809), so it "passes for
every measured ``Gamma``".  The minimal repair is the C8 note at :281-286, quoted
verbatim: "declare the termination's expected reflection and a bar before the run,
and require ``|Gamma_measured - Gamma_standard|`` inside it.  If the termination's
expected value is computed by the same library that will later be measured, the
gate is (i) in disguise and the termination must be characterised by an
independent route."

This module is that repair and nothing else.  It does not rewrite v6, and a
:class:`GammaMeasurement` reports the frozen printing duty *and* the amended
comparison, kept as separate fields so that neither can be mistaken for the other.
What passing licenses is exactly v6:811-812 -- and a measurement which passes here
licenses nothing about a source that was never driven into a standard.

Provenance is a required field, not a claim in prose
----------------------------------------------------
A :class:`Termination` carries its expected reflection *and* two provenance fields:
a route from :data:`PROVENANCE_ROUTES` and a citation identifying the record the
number came from (a file and line in an analytic derivation, a data-sheet id with a
date, a separately traceable measurement).  A route that is not in the tuple is
refused by :class:`ProvenanceRefused`, and so is a route without a citation.  The
forbidden class is named in :data:`FORBIDDEN_PROVENANCE`: a value computed by this
library, by the solver run that will later be measured, or read out of a run deck is
R3 (i) in disguise -- the gate would be measuring its own output and comparing it
with itself.  Nothing here can *detect* such a value; the field forces it to be
declared, and the declaration is what a reader audits.

The two bars are the caller's, and they arrive before the run
-------------------------------------------------------------
``acceptance_bar`` and ``phase_bar`` are required keyword-only arguments of
:func:`verdict` with **no default** and ``None`` raising -- ``acceptance_bar`` must be
an :class:`AcceptanceBar`, and a bare number is refused -- following the ``R3``
pattern of ``emfit/settle.py`` (``docs/design/c_gate_amendments.md:263-265``): a
bar that can arrive by omission, or be widened after the number is known, is not a
bar.  A bar of zero width is ``INDETERMINATE`` rather than a pass -- zero width is
a claim of infinite precision that no measurement supports (C1 takes the same
line).  Both bars are needed: the frozen text asks for "magnitude and phase with
bars" (v6:808), and a single complex-bar radius compared against a complex delta
would let an arbitrary magnitude/phase trade pass.

1e-6 is the floor of the algebra, not an instrument bar
-------------------------------------------------------
The synthetic arms of ``tests/test_c7_c8_source_reflection.py`` declare
``phase_bar = 1e-6`` and ``1e-6`` as C8's *acceptance* width.  That number is the
resolution floor of the algebra on a noiseless closed-form record: it may be declared
as an :class:`AcceptanceBar` ("we do not accept sub-floor shifts") and it may NOT be
declared as a source *uncertainty* -- C7's door refuses a
``magnitude_bar_uncertainty`` at or below it.  It is *not* an instrument bar and must
never be quoted as one.  The measured context, so that nobody mistakes the floor
for a claim about a real measurement: C1's own declared bar on ``Z``,
``c1.section_impedance_bar()`` = 0.2037474753929583 ohm, propagates through
``dGamma/dZ = 2 Z0 / (Z + Z0)^2`` to a bar on ``|Gamma|`` of **8.485281e-03
(0.8485 %)** at a short and 1.245449e-03 (0.1245 %) at a load of ``|Gamma| = 0.35``
-- four orders above 1e-6.  :func:`verdict` reports ``c1_bar_ohm`` and
``c1_bar_gamma`` beside every measurement for exactly that reason, and never uses
them as the gate's bar: on a synthetic arm they describe noise that is not present,
and on a real arm the caller's bar is the claim.

What a real V/I record can and cannot carry (measured, not assumed)
------------------------------------------------------------------
C1's band ratio is formed over one-sided bins, so it returns a *complex* ratio from
a pair of *real* traces: a real record is not blind to reactance.  It is, however,
biased by the pulse's own negative-frequency content, because a quadrature
component enters ``V_k`` with the mirror term of opposite sign to ``I_k`` and the
two therefore do not cancel.  Measured on a closed-form carrier (3200 samples,
``dt`` = 5.084199652082656e-13 s, ``tau`` = 2.4e-10 s, ``f0`` = 5.82 GHz, ``env``
= ``exp(-t/tau)``), the same impedance fed as complex (analytic)
phasors returns ``|dGamma|`` <= 7.9e-17, while as a *physically real* pair
(``i = env cos w``, ``v = env (ReZ cos w - ImZ sin w)``) it returns ``|dGamma|`` =
5.078e-03 at ``Z = 48 + 4j``, 2.668e-02 at ``Z = 71.7766664383 - 36.8864485873j``
(``|Gamma|`` = 0.35) and 3.881e-02 at a purely reactive ``Z = 312.8j`` (an offset
short).  So a real pair is **not** admissible at a 1e-6 floor -- that bias is 2.7 % at
worst, more than 1e4 times the floor -- and the arms use analytic phasors for exactly
that reason: at a 1e-6 floor an analytic arm measures *this gate*, while a real arm
would also be measuring C1's envelope-leakage bias.  A real pair is admissible when that
bias is inside the caller's bar, which needs an envelope slow compared with the carrier
(``w0*tau`` >> 1; measured, the bias falls as ``1/(w0*tau)``, NOT its square: with
the uncentered exponential envelope above and ``Z = 48 + 4j``, ``|dGamma|`` =
1.078e-02, 5.078e-03, 2.473e-03 and 1.237e-03 for ``tau``/2, ``tau``, 2*``tau`` and
4*``tau``, so ``|dGamma|*(w0*tau)`` = 0.047315 / 0.044570 / 0.043410 / 0.043438 --
constant to 9 % -- while ``|dGamma|*(w0*tau)^2`` spans 0.2076 to 1.5249, i.e. 7.3x
and nothing like constant; the worst magnitude measured here is 2.67 % at the
``|Gamma|`` = 0.35 load, not 1.3 %) and vanishes for a purely real ``Z``, where the
mirror terms cancel exactly (measured: ``Z`` = 99.7416 ohm real, ``|dGamma|`` =
1.121e-16).  A caller quoting a real arm is quoting that bias as well, and must say
so.

SCOPE OF THAT BIAS (limitation, measured).  It is a property of the *uncentered
exponential envelope's spectral tail*, not of "a real record" as such, and it names
its envelope: with ``env = exp(-t/tau)`` on ``t`` = 0..(N-1)*dt and ``tau`` =
2.4e-10 s, the four magnitudes above are reproduced; the same four impedances fed
as real pairs under a CENTERED GAUSSIAN envelope (``exp(-((t-c)/tau)^2)``, same
``N``, ``dt``, ``f0``, ``tau``) return ``|dGamma|`` <= 1e-10 -- at least 1e3x
smaller -- while the analytic phasors on that envelope stay at <= 1.2e-16.  So the
bias scales with the envelope's spectral tail, not with the record being real, and
a caller whose envelope is not this one must re-measure their own bias rather than
quote these numbers.  C1's own docstring carries the matching note.

What a V/I pair cannot carry at all is a **common** scale error on both channels.
``Z = V/I`` divides it out, so it is invisible at every termination and this gate
cannot test it from a pair, at any plane, with any standard.  Measured: a common
factor of 1.01, 1.20 or 3.00 on both traces moves ``|Gamma|`` by 0, 7.9e-17,
7.9e-17.  State that as a limit of the instrument and of the gate, not as a pass.

The blindness arm is on the CURRENT channel
-------------------------------------------
The error a V/I pair *can* expose is a scale on one channel.  With ``s`` the
current-channel factor the audit's arithmetic (``docs/design/c_gate_amendments.md``
:288-291) is ``Gamma = (V - s*Z0*I)/(V + s*Z0*I)``, which is ``-1`` for **every**
``s`` at a short.  Measured here at ``s = 1.01``: at a short the delta is exactly
0.0 in both magnitude and phase; at a load of ``|Gamma| = 0.35`` the delta is
4.914962e-03 -- 4.9e+03 floors, with ``|Gamma|`` moving 0.350000 -> 0.346671 and a
phase shift of 1.038098e-02 rad.  So a unity-``|Gamma|``-only evidence set is blind
to the very error the licence is about, and :func:`verdict` **refuses** such a set
(:data:`UNITY_ONLY`) rather than passing it more weakly: at least one declared
standard must have ``|Gamma|`` departing from 1 by more than the declared magnitude
bar, otherwise the bar cannot resolve the departure and the arm is the blind one.

Plane discipline (prereg section 3.4)
-------------------------------------
``docs/prereg/prereg_pulse_reflection_v6.md:247-248``: "A local reflection
measurement is not the reflection coefficient of a remote boundary, and must never
be reported as one."  So ``port_plane`` is named by the caller and must equal the
plane the record carries; a mismatch is :class:`PlaneRefused`, and so is an unnamed
port plane.  Referring a reflection from the probe plane to a different port plane
needs a C6-qualified propagation constant (``emfit/independent_alpha.py``); this
module **refuses** instead of offering that referral, because a referral carried
here would be a de-embedding whose residual is neither quantified nor qualified
(:254-259 of the same section).  The refusal names the route that would be needed.

No record in this tree discharges C8
------------------------------------
:data:`NO_RECORD_AVAILABLE` is that state, and :func:`standard_for_tree_artefact`
is where a caller meets it.  ``artifacts/load_trace_A.npz`` and
``artifacts/load_trace_D.npz`` are genuine V/I pairs (2400 samples each,
``dt`` = 7.6263e-13 s) but carry none of C1's seven ``CAPTURE_SCHEMA`` keys, and
their expected reflection exists only as ``load_ohm = 50.0`` in a run deck --
provenance of the forbidden class.  ``evidence/termination/*`` and
``build_A_50ohm_p51_ghostwave_fields.npz`` are produced by the same solver stack
that would later be measured.  Nothing in this module invents a standard to fill
the gap.

Four states, kept apart (``docs/kb/CORE/00_invariants.md`` 9)
------------------------------------------------------------
PASS-AGREEMENT, FAIL-DISAGREEMENT, FAIL-NO-MEASUREMENT, INDETERMINATE.  A refusal
is not a state: a pair C1 does not license, an evidence set that is all unity, and
a plane that is not the port plane have no measurement to grade, so they raise
rather than grading a half-measurement -- "not a coarse Gamma, none" (v6:692).
Only PASS-AGREEMENT is eligible.  A non-finite number is FAIL-NO-MEASUREMENT, never
a pass (invariant 8: silent failure is the default mode).

What this module does not do
----------------------------
It does not measure a *terminated source*: that is C7, whose subject is the
PEC-versus-terminated shift and whose input is this module's
:class:`GammaMeasurement`.  It does not discharge C8 on the production instrument
(the production record carries V only, ``c1.PRODUCTION_LIMITS``), and it does not
apply :func:`correct_gamma` anywhere on a caller's behalf: the correction is
returned as its own term with its own bar, and folding it in is the failure mode
v6:814-815 names.
"""

from __future__ import annotations

import math
from typing import NamedTuple

from emfit import pulse_probe_pairing as c1

__all__ = [
    "C8_CITATION", "C8_AMENDMENT_CITATION", "PLANE_CITATION", "BLINDNESS_CITATION",
    "PROVENANCE_ROUTES", "FORBIDDEN_PROVENANCE", "UNITY_ONLY", "PLANE_NOT_PORT",
    "NO_TERMINATION", "CORRECTION_WITHOUT_BAR", "SINGULAR_CORRECTION",
    "NO_RECORD_AVAILABLE", "FLOOR_IS_NOT_A_BAR", "COMMON_SCALE_IS_INVISIBLE",
    "STATES",
    "SourceReflectionRefused", "ProvenanceRefused", "PlaneRefused", "StandardRefused",
    "Termination", "GammaMeasurement", "Correction",
    "measure_gamma", "verdict", "correct_gamma", "standard_for_tree_artefact",
    "format_report",
]

# ---------------------------------------------------------------------------
# where the gate is, clause by clause
# ---------------------------------------------------------------------------
#: The frozen text: requirement, acceptance test, pass condition, licensed, not licensed.
C8_CITATION = (
    "C8: docs/prereg/prereg_pulse_reflection_v6.md:802-815 (requirement v6:804-805, "
    "acceptance test and pass condition v6:807-809, licensed v6:811-812, not licensed "
    "v6:814-815)")

#: The repair that makes the gate able to fail, and the row that demanded it.
C8_AMENDMENT_CITATION = (
    "docs/design/c_gate_amendments.md:247 (C8 row: 'fails (iii) as written') and :281-286 "
    "(C8 note: declare the termination's expected reflection and a bar before the run, and "
    "require |Gamma_measured - Gamma_standard| inside it; a standard whose value comes from "
    "the library that will be measured is (i) in disguise)")

#: Section 3.4 of the prereg, the rule that keeps a local measurement local.
PLANE_CITATION = (
    "docs/prereg/prereg_pulse_reflection_v6.md:247-248: 'A local reflection measurement is "
    "not the reflection coefficient of a remote boundary, and must never be reported as "
    "one.' (:254-259 qualifies de-embedding: an explicit inverse operation, independently "
    "justified, separately validated, with its residual error quantified)")

#: The blindness arithmetic, and the arm that defeats it.
BLINDNESS_CITATION = (
    "docs/design/c_gate_amendments.md:288-291 (at a short V = 0 exactly, so "
    "Gamma = (V - s*Z0*I)/(V + s*Z0*I) = -1 for every value of the current-channel scale "
    "factor s) and :294 (a second control whose |Gamma| is not unity is the minimal repair; "
    "|Gamma| = 1 is invariant to a scale error)")

#: A route the tree is allowed to declare its standard from.
PROVENANCE_ROUTES = ("analytic-closed-form", "datasheet", "traceable-measurement")

#: The forbidden class, and the reason it is refused.
FORBIDDEN_PROVENANCE = (
    "the standard's expected reflection is not independently characterised. A value computed "
    "by this library, by the solver run that will later be measured, or read out of a run deck "
    "is R3 (i) in disguise (docs/design/c_gate_amendments.md:281-286): the gate would compare "
    "the estimator's output with the estimator's output. Declare a route from "
    "PROVENANCE_ROUTES -- an analytic closed form for an ideal geometry, a data sheet with a "
    "date, or a separately traceable measurement -- and cite the record it came from")

#: The refusal a unity-only evidence set earns, with the measured number that motivates it.
UNITY_ONLY = (
    "every declared standard has |Gamma| within the declared magnitude bar of 1, so the "
    "evidence set cannot see a mis-scaled current channel: at a short "
    "Gamma = (V - s*Z0*I)/(V + s*Z0*I) = -1 for EVERY current-channel scale factor s "
    "(docs/design/c_gate_amendments.md:288-291), and measured here at s = 1.01 the delta at a "
    "short is exactly 0.0 while at a load of |Gamma| = 0.35 it is 4.914962e-03. Declare at "
    "least one standard whose |Gamma| departs from 1 by more than the magnitude bar -- an "
    "offset short or a characterised load -- or the gate passes the blind arm and licenses a "
    "magnitude calibration it never measured")

#: The refusal a probe plane that is not the port plane earns.
PLANE_NOT_PORT = (
    "the measurement is not at the port plane. " + PLANE_CITATION + ". Referring this "
    "reflection from the probe plane to the port plane needs a C6-qualified propagation "
    "constant (emfit/independent_alpha.py); this module refuses rather than carrying an "
    "unqualified referral, and an unnamed port plane is refused for the same reason: without "
    "the name there is no claim that the plane measured is the plane C8 is about")

#: The refusal an empty evidence set earns.
NO_TERMINATION = (
    "no termination was declared. C8 requires the source to be driven into a known "
    "termination at the port plane (v6:807-809); with no standard there is no comparison and "
    "no measurement to grade -- this is not a state of the gate, it is the absence of one")

#: The refusal a correction term with no bar earns.
CORRECTION_WITHOUT_BAR = (
    "a source-mismatch correction is being returned without a bar of its own. v6:811-812 "
    "licenses the correction only 'carried as its own term with its own bar', and v6:814-815 "
    "declines to license 'a Gamma \"corrected\" by a source term that was never measured'. A "
    "term with no bar is a correction folded in mutely")

#: The refusal a singular correction earns.
SINGULAR_CORRECTION = (
    "the correction 1 + Gamma_obs*Gamma_s is zero: the geometric series the correction inverts "
    "does not converge there, so no corrected reflection exists and none is reported")

#: The state of the evidence in this tree -- carried as a constant so it cannot be softened.
NO_RECORD_AVAILABLE = (
    "no record in this tree discharges C8. artifacts/load_trace_A.npz and "
    "artifacts/load_trace_D.npz are genuine V/I pairs (2400 samples, dt = 7.6263e-13 s) but "
    "carry none of C1's seven CAPTURE_SCHEMA keys, and their expected reflection exists only "
    "as load_ohm = 50.0 in the run deck that wrote them -- the forbidden provenance. "
    "evidence/termination/* (build_A_50ohm.json and build_A_50ohm_p51_ghostwave_fields.npz) "
    "is produced by the same solver stack that would later be measured. No standard is "
    "manufactured from any of them here")

#: The algebraic resolution floor declared here, for C7's door to be pinned against.
#: It is NOT an uncertainty; ``emfit/terminated_source.py`` refuses a bar at or below it.
ALGEBRA_FLOOR = 1e-6

#: What the arms' 1e-6 is, and what it is not.  Measured context, not a claim.
FLOOR_IS_NOT_A_BAR = (
    "1e-6 is the resolution floor of the algebra on a noiseless closed-form record, NOT an "
    "instrument bar and NOT a measurement uncertainty. C7's door REFUSES a source "
    "magnitude_bar_uncertainty at or below it (emfit/terminated_source.py, "
    "ALGEBRA_FLOOR / SOURCE_BAR_IS_THE_FLOOR): a numerical safeguard is not an "
    "uncertainty. C1's declared bar on Z (0.2037474753929583 "
    "ohm) propagates through dGamma/dZ = 2*Z0/(Z + Z0)^2 to 8.485281e-03 (0.8485 %) on "
    "|Gamma| at a short and 1.245449e-03 (0.1245 %) at |Gamma| = 0.35 -- four orders above "
    "1e-6 -- and that propagation is a TYPE B input a caller may declare as the basis of a "
    "bar (a declared 0.1 % per-probe amplitude noise at k = 3, not a measured certificate). "
    "This module still reports C1's propagation beside every measurement (c1_bar_ohm, "
    "c1_bar_gamma) and never uses it as C8's own gate bar: C8's bar remains the caller's "
    "declaration, and a real discharge of C8 still needs an instrument bar")

#: What a common scale does, and why no C8 arm can test it.
COMMON_SCALE_IS_INVISIBLE = (
    "a common scale factor on BOTH channels divides out of Z = V/I, so it is invisible at "
    "every termination and this gate cannot test it from a V/I pair at all: measured, a "
    "common factor of 1.01, 1.20 or 3.00 moves |Gamma| by 0, 7.9e-17, 7.9e-17. Only a scale "
    "on ONE channel is observable, which is why the blindness arm is built on the "
    "current-channel factor s (BLINDNESS_CITATION) and not on a common scale")

#: The four states, kept apart (``docs/kb/CORE/00_invariants.md`` 9).
STATES = ("PASS-AGREEMENT", "FAIL-DISAGREEMENT", "FAIL-NO-MEASUREMENT", "INDETERMINATE")


# ---------------------------------------------------------------------------
# refusals -- not states: there is no measurement to grade
# ---------------------------------------------------------------------------
class SourceReflectionRefused(ValueError):
    """C8 is not licensable on this evidence, so no ``Gamma`` is reported at all.

    Raised instead of returning a state, for the reasons C1 raises rather than
    grading a half-pair: "Gamma is a two-probe construct, so absent C1 there is no
    Gamma at all -- not a coarse Gamma, none" (v6:689-692), and absent an
    independent standard there is no comparison to grade (v6:807-809).
    """


class ProvenanceRefused(SourceReflectionRefused):
    """The declared standard's expected value has no independent route, or no citation."""


class PlaneRefused(SourceReflectionRefused):
    """The measurement is not at the port plane, or the port plane was never named."""


class StandardRefused(SourceReflectionRefused):
    """A declared termination is unusable as a standard (non-finite, unnamed, or not real)."""


class BarRefused(SourceReflectionRefused):
    """A bar is not a bar: a bare number, a width with no claim, or no unit at all."""


# ---------------------------------------------------------------------------
# the two bars -- one number, two roles
#
# R2: "One number, two roles.  That is not cosmetic."  A width that says "this comparison
# is significant" and a width that says "this is how uncertain the source is" are
# different claims that happen to share a numeral, and a single float type lets one be
# handed in where the other is required.  So: two types, two factories, two doors -- and
# each door refuses the other's type by name.
# ---------------------------------------------------------------------------
#: The declared unit of a bar on ``|Gamma|``.  ``|Gamma|`` is dimensionless, and the unit
#: is still declared: a width travelling with no unit is a number that could be read as
#: ohms, as radians, or as nothing at all.  ``emfit/terminated_source.py:223`` declares the
#: same string for C7's bar; ``tests/test_c7_c8_source_reflection.py`` pins the two equal.
MAGNITUDE_BAR_UNITS = "|Gamma|"

#: Everything a restated number can be spelled with.  This MIRRORS ``_restated_number``
#: in ``emfit/terminated_source.py:455-470`` instead of sharing it: that module imports
#: THIS one (for the two bar types), so the helper cannot move without an import cycle.
#: The two checks are kept identical on purpose -- a basis that repeats the number is not
#: a basis, in either door.
_RESTATING_CHARS = frozenset("0123456789+-.eE_ ")


#: The citation suffix the bar refusals share.
_BAR_AMEND = " (" + C8_AMENDMENT_CITATION + ")"

BAR_REQUIRED = (
    "C8: the {kind} bar is required and has no default -- a bar is frozen from the intended "
    "claim before the run, so it cannot arrive by omission. Build one with "
    "{builder}(width, basis)" + _BAR_AMEND)

BAR_MALFORMED = (
    "C8: the {kind} bar must be a finite, non-negative width in |Gamma|, not {bar!r}. A bar "
    "is a width; a bool, a string, a NaN or a negative number is not a bound" + _BAR_AMEND)

BAR_IS_NOT_A_WIDTH = (
    "C8: the {kind} bar was handed another bar as its width ({bar!r}). A bar is a claim "
    "about a width, not a width: the two roles do not nest and do not convert" + _BAR_AMEND)

BAR_NO_BASIS = (
    "C8: the {kind} bar (width {width!r}) carries no basis ({basis!r}). A bar is the bar "
    "*for a named claim*, so the claim travels with the number" + _BAR_AMEND)

BAR_BASIS_IS_THE_NUMBER = (
    "C8: the {kind} bar (width {width!r}) has {basis!r} for a basis, which restates the "
    "number. A basis names the independent input the width comes from, and a bar written "
    "out again in words is still a bare number" + _BAR_AMEND)

BAR_NO_UNITS = (
    "C8: the {kind} bar (width {width!r}) carries no usable unit ({units!r}, expected "
    "{expected!r}). A width without a unit can be misread as ohms or as radians; a |Gamma| "
    "bar is dimensionless and must say so" + _BAR_AMEND)

UNCERTAINTY_BAR_IS_THE_FLOOR = (
    "C8: an uncertainty bar of width {width!r} is at or below the algebraic resolution "
    "floor ALGEBRA_FLOOR={floor!r}, so no measurement uncertainty was declared. The floor "
    "is the resolution of the algebra on a noiseless record, NOT an uncertainty: it is "
    "admissible as C8's *acceptance* bar (where the role is 'we do not accept sub-floor "
    "shifts') and inadmissible as a source *uncertainty* (where the role is 'this is how "
    "uncertain the source is'). Supply an independently supported width "
    "STRICTLY greater than the floor" + _BAR_AMEND)

ACCEPTANCE_BAR_IS_AN_UNCERTAINTY = (
    "C8: acceptance_bar is an UncertaintyBar ({bar!r}). That object is a claim about how "
    "uncertain a source measurement is, and C8's bar is a claim about how large a "
    "disagreement is significant -- one number, two roles, and this is the conflation the "
    "split exists to refuse. Declare C8's bar with declare_acceptance_bar(width, basis)" +
    _BAR_AMEND)

ACCEPTANCE_BAR_IS_A_NUMBER = (
    "C8: acceptance_bar must be an AcceptanceBar built by declare_acceptance_bar(width, "
    "basis), not {bar!r}. A bare number is not a claim: it can be re-read once the "
    "disagreement is known, and nothing records what width the comparison was for" +
    _BAR_AMEND)


def _restates_the_number(value) -> bool:
    """True when a claimed 'basis' is the width written out again, e.g. ``'1e-6'``.

    Mirrors ``emfit/terminated_source.py:_restated_number`` (see :data:`_RESTATING_CHARS`);
    deliberately narrow -- only digits, sign, point, exponent and padding -- so every real
    basis a caller might write survives it.
    """
    if not isinstance(value, str):
        return False
    text = value.strip()
    return bool(text) and set(text) <= _RESTATING_CHARS


def _bar_width(width, *, kind, builder):
    """The number inside a declared bar, or a refusal."""
    if isinstance(width, (AcceptanceBar, UncertaintyBar)):
        raise BarRefused(BAR_IS_NOT_A_WIDTH.format(kind=kind, bar=width))
    if width is None:
        raise TypeError(BAR_REQUIRED.format(kind=kind, builder=builder))
    if isinstance(width, bool) or (isinstance(width, str) and not width.strip()):
        raise BarRefused(BAR_MALFORMED.format(kind=kind, bar=width))
    try:
        value = float(width)
    except (TypeError, ValueError):
        raise BarRefused(BAR_MALFORMED.format(kind=kind, bar=width))
    if not math.isfinite(value) or value < 0.0:
        raise BarRefused(BAR_MALFORMED.format(kind=kind, bar=width))
    return value


def _bar_basis(basis, *, kind, width):
    """The claim a width was declared for, or a refusal."""
    if not isinstance(basis, str) or not basis.strip():
        raise BarRefused(BAR_NO_BASIS.format(kind=kind, width=width, basis=basis))
    if _restates_the_number(basis):
        raise BarRefused(BAR_BASIS_IS_THE_NUMBER.format(kind=kind, width=width, basis=basis))
    return basis.strip()


def _bar_units(units, *, kind, width):
    """The declared unit, or a refusal."""
    if (not isinstance(units, str) or not units.strip()
            or units.strip() != MAGNITUDE_BAR_UNITS):
        raise BarRefused(BAR_NO_UNITS.format(kind=kind, width=width, units=units,
                                            expected=MAGNITUDE_BAR_UNITS))
    return units.strip()


class AcceptanceBar(NamedTuple):
    """ROLE: C8's grading bar -- "this comparison is significant, so grade it".

    A declared tolerance on ``|Gamma_measured - Gamma_standard|``, frozen before the run,
    with the claim it was declared for and its unit.  It is **not** an
    :class:`UncertaintyBar`: it never claims to measure how uncertain the source is, and
    no door that asks for a source uncertainty will accept it (``emfit/terminated_source.py
    :_consume_source`` refuses it by name).  The algebraic floor (:data:`ALGEBRA_FLOOR`)
    IS admissible as an acceptance width -- "we do not accept sub-floor shifts" is a
    tolerance a claimant may declare -- and inadmissible as an uncertainty.
    """

    width: float
    basis: str
    units: str = MAGNITUDE_BAR_UNITS


class UncertaintyBar(NamedTuple):
    """ROLE: C7's consumed uncertainty -- "this is how uncertain the source is".

    A width on ``|Gamma|`` that stands for the uncertainty of an independent source
    measurement, with the provenance route that supports it and its unit.  It is **not**
    an :class:`AcceptanceBar`: it is not a tolerance, it was not chosen to make a
    comparison come out, and C8's door (:func:`verdict`) refuses it by name.  A width at
    or below :data:`ALGEBRA_FLOOR` is refused at construction and again at C7's door --
    two layers, because a hand-built ``UncertaintyBar(1e-6, basis)`` never passes through
    the factory and the floor must still hold.
    """

    width: float
    basis: str
    units: str = MAGNITUDE_BAR_UNITS


def declare_acceptance_bar(width, basis, units=MAGNITUDE_BAR_UNITS) -> AcceptanceBar:
    """Declare C8's grading bar, before the run.  Returns a frozen :class:`AcceptanceBar`.

    ``width`` is a tolerance in ``|Gamma|``: finite and non-negative, and zero is allowed
    but can never pass (a bar of zero width is a claim of infinite precision that no
    measurement supports, so the comparison is INDETERMINATE).  ``basis`` names in words
    the comparison the width is for and must not restate the number.  ``units`` must be
    ``'|Gamma|'``.

    The floor is NOT refused here, and that is the ruling: as an acceptance width the
    1e-6 floor says "we do not accept sub-floor shifts", which is a tolerance like any
    other, declared and attributable.  The same number as an uncertainty claims a
    measurement that was never made -- see :func:`declare_uncertainty_bar`.
    """
    value = _bar_width(width, kind="acceptance", builder="declare_acceptance_bar")
    return AcceptanceBar(width=value,
                         basis=_bar_basis(basis, kind="acceptance", width=value),
                         units=_bar_units(units, kind="acceptance", width=value))


def declare_uncertainty_bar(width, basis, units=MAGNITUDE_BAR_UNITS) -> UncertaintyBar:
    """Declare the source-uncertainty bar C7 consumes.  Returns a frozen
    :class:`UncertaintyBar`.

    Same discipline as :func:`declare_acceptance_bar`, with one extra refusal: a width at
    or below :data:`ALGEBRA_FLOOR` is refused, because the floor is the resolution of the
    algebra on a noiseless record and not an uncertainty.  C7's door refuses the same
    width again (:data:`SOURCE_BAR_IS_THE_FLOOR` in ``emfit/terminated_source.py``) --
    this factory is the front door, that door is the back one, and a bar built by hand
    walks in through the back.
    """
    value = _bar_width(width, kind="uncertainty", builder="declare_uncertainty_bar")
    if value <= ALGEBRA_FLOOR:
        raise BarRefused(UNCERTAINTY_BAR_IS_THE_FLOOR.format(width=value,
                                                             floor=ALGEBRA_FLOOR))
    return UncertaintyBar(width=value,
                          basis=_bar_basis(basis, kind="uncertainty", width=value),
                          units=_bar_units(units, kind="uncertainty", width=value))


# ---------------------------------------------------------------------------
# the declared standard
# ---------------------------------------------------------------------------
class Termination:
    """A known termination: its expected reflection and where that number comes from.

    Keyword-only with no defaults, so a standard cannot arrive with either
    provenance field missing.  ``gamma`` is the *expected* reflection at the port
    plane, declared before the run; it is never computed from the record that will
    be measured (:data:`FORBIDDEN_PROVENANCE`).  ``provenance_route`` is one of
    :data:`PROVENANCE_ROUTES` and ``provenance_citation`` identifies the record --
    a file and line, a data-sheet id with a date, or a measurement's own record.
    ``record`` is the name of the defining record that v6:808-809 requires to be
    printed; it is a separate field from the citation because the frozen text asks
    for the record by *name* and the citation is what makes the name checkable.

    Validation happens here, unlike C1's traces, because this is a *declaration* and
    not a record of what a run said: a declaration with no provenance is not a
    weaker standard, it is not a standard.
    """

    __slots__ = ("name", "gamma", "provenance_route", "provenance_citation", "record")

    def __init__(self, *, name, gamma, provenance_route, provenance_citation, record):
        if not isinstance(name, str) or not name.strip():
            raise StandardRefused(
                "C8: a standard must be named -- the name is what the report prints "
                "(%s)" % (C8_CITATION,))
        try:
            value = complex(gamma)
        except (TypeError, ValueError):
            raise StandardRefused(
                "C8: the expected reflection of standard %r is not a complex number: %r"
                % (name, gamma))
        if not (math.isfinite(value.real) and math.isfinite(value.imag)):
            raise StandardRefused(
                "C8: the expected reflection of standard %r is not finite (%r), so no delta "
                "can be formed against it" % (name, gamma))
        if not isinstance(provenance_route, str) or provenance_route not in PROVENANCE_ROUTES:
            raise ProvenanceRefused(
                "C8: standard %r declares provenance route %r, which is not one of %r. %s (%s)"
                % (name, provenance_route, PROVENANCE_ROUTES, FORBIDDEN_PROVENANCE,
                   C8_AMENDMENT_CITATION))
        if not isinstance(provenance_citation, str) or not provenance_citation.strip():
            raise ProvenanceRefused(
                "C8: standard %r declares route %r with no citation. A route with no record "
                "behind it is a claim, not a provenance: %s"
                % (name, provenance_route, FORBIDDEN_PROVENANCE))
        self.name = name
        self.gamma = value
        self.provenance_route = provenance_route
        self.provenance_citation = provenance_citation
        self.record = record

    def __repr__(self):
        return ("Termination(name=%r, gamma=%r, provenance_route=%r, record=%r)"
                % (self.name, self.gamma, self.provenance_route, self.record))


# ---------------------------------------------------------------------------
# the report -- a record, because the frozen pass condition is a printing duty
# ---------------------------------------------------------------------------
class GammaMeasurement(NamedTuple):
    """One standard, measured and compared.  Every printed field is a field here.

    v6:807-809 asks for "magnitude and phase with bars" and for "the measurement,
    its bars, and its defining record" to be printed, and the amendment
    (``:281-286``) requires ``|Gamma_measured - Gamma_standard|`` inside a bar
    declared before the run.  This module reports that as data, so that a test
    asserts fields and :func:`format_report` is a rendering, not the evidence.

    ``delta_magnitude_bars`` and ``delta_phase_bars`` are two numbers because the
    gate has two bars: a single radius compared against a complex delta would let a
    magnitude error be paid for with a phase error.
    """

    standard: str                      # the declared standard's name
    record: object                     # the standard's defining record, printed by name
    plane: object                      # the plane the record carries (== port plane)
    gamma_measured: complex
    magnitude_measured: float
    phase_measured: float              # rad, principal value
    gamma_standard: complex
    magnitude_standard: float
    phase_standard: float              # rad, principal value
    delta: complex                     # Gamma_measured - Gamma_standard
    delta_magnitude: float             # |delta|
    delta_phase: float                 # wrapped phase(measured) - phase(standard), rad
    phase_bar: float
    delta_magnitude_bars: float        # delta_magnitude / acceptance width (inf if 0)
    delta_phase_bars: float            # |delta_phase| / phase_bar (inf if bar is 0)
    z_measured: complex                # C1's ratio at the plane [ohm]
    c1_bar_ohm: float                  # c1.section_impedance_bar(), context only
    c1_bar_gamma: float                # |dGamma/dZ| * c1_bar_ohm, context only
    band: dict                         # C1's occupied band (bins, df, f range)
    c1_reason: str                     # C1's own reason, verbatim
    provenance_route: str
    provenance_citation: str
    state: str                         # one of STATES
    eligible: bool                     # True only for PASS-AGREEMENT
    reason: str
    # ONE NUMBER, TWO ROLES (R2).  A magnitude bar plays two different parts and they
    # are not interchangeable, so they are two fields of two DIFFERENT types.
    #
    # ``magnitude_bar_acceptance`` -- C8's grading bar, set by :func:`verdict` from the
    # bar declared before the run.  Its role is "this comparison is significant", so a
    # minimum detectable shift is a legitimate width and the algebraic floor
    # (:data:`ALGEBRA_FLOOR`) is admissible here.
    #
    # ``magnitude_bar_uncertainty`` -- C7's consumed uncertainty, read by
    # ``emfit/terminated_source.py:_consume_source``.  Its role is "this is how
    # uncertain the source is", so it must carry independent provenance and it may not
    # sit at or below the floor: the floor is the resolution of the algebra, never a
    # measurement's uncertainty.
    #
    # The types are distinct (:class:`AcceptanceBar` / :class:`UncertaintyBar`) so that
    # each door refuses the other's role BY NAME rather than by value: C7 refuses to
    # consume an acceptance bar as an uncertainty, and :func:`verdict` refuses an
    # uncertainty bar as a tolerance.  Both fields are TRAILING and DEFAULT to None, so
    # every construction that predates them still builds a record.
    magnitude_bar_acceptance: AcceptanceBar | None = None    # C8's grading bar, or None
    magnitude_bar_uncertainty: UncertaintyBar | None = None  # C7's consumed uncertainty


class Correction(NamedTuple):
    """A source-mismatch correction as its own term, with its own bar.

    ``corrected`` is the reflection that would have been measured into a matched
    source, ``term`` is ``corrected - gamma_observed`` and ``bar`` is what the
    correction is worth: the first-order propagation of the source bar through
    ``dGamma_L/dGamma_s``.  The three are separate fields because v6:811-812
    licenses the correction only "carried as its own term with its own bar", and a
    caller who adds ``corrected`` to a report without ``term`` and ``bar`` is
    reporting the folded-in correction v6:814-815 declines to license.
    """

    gamma_observed: complex
    corrected: complex
    term: complex
    bar: float
    source_reflection: complex
    source_bar: float
    reason: str

# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------
def _wrap(angle) -> float:
    """Principal value of an angle, in ``(-pi, pi]``."""
    angle = float(angle)
    if not math.isfinite(angle):
        return angle
    wrapped = math.remainder(angle, 2.0 * math.pi)
    if wrapped == -math.pi:
        wrapped = math.pi
    return wrapped


def _pair_plane(pair):
    """The plane the record carries, from the voltage probe (C1 checks both agree)."""
    return getattr(getattr(pair, "v", None), "plane", None)


def _evidence(evidence):
    """``[(pair, Termination), ...]`` from what the caller handed in, or a refusal."""
    if evidence is None:
        raise SourceReflectionRefused("C8: %s" % (NO_TERMINATION,))
    try:
        items = list(evidence)
    except TypeError:
        raise SourceReflectionRefused(
            "C8: evidence must be a sequence of (pair, Termination) couples, one per "
            "termination driven, not %r (%s)" % (evidence, C8_CITATION))
    couples = []
    for index, item in enumerate(items):
        try:
            pair, standard = item
        except (TypeError, ValueError):
            raise SourceReflectionRefused(
                "C8: evidence[%d] is %r; each entry must be a (pair, Termination) couple, so "
                "that every standard is measured by its own run's pair (%s)"
                % (index, item, C8_CITATION))
        if not isinstance(standard, Termination):
            raise StandardRefused(
                "C8: evidence[%d] carries %r where a declared Termination is required. A "
                "standard is declared with its expected reflection and its provenance before "
                "the run; it is never read off the record it is compared against (%s)"
                % (index, standard, C8_AMENDMENT_CITATION))
        couples.append((pair, standard))
    if not couples:
        raise SourceReflectionRefused("C8: %s" % (NO_TERMINATION,))
    return couples


# ---------------------------------------------------------------------------
# the measurement -- C1's, and its refusal is a refusal
# ---------------------------------------------------------------------------
def measure_gamma(pair):
    """``(gamma, band, pairing)`` for one pair at its plane, formed by C1.

    Returns the complex reflection ``Gamma = (Z - Z0)/(Z + Z0)`` with
    ``Z = V/I`` the complex ratio C1 forms over the occupied band, C1's own band
    record, and C1's pairing evidence.  ``Z0`` is ``c1.Z0_SECTION_OHM``, the
    section impedance of the line of record -- the same 48.0237405 ohm C1:682-683
    names, so that this module cannot quietly change the reference impedance a
    reflection is quoted against.

    A pair C1 does not license raises :class:`SourceReflectionRefused` carrying
    C1's own reason verbatim, before any ratio is formed: "Gamma is a two-probe
    construct, so absent C1 there is no Gamma at all -- not a coarse Gamma, none"
    (v6:689-692).  The refusal is never converted into a state, never into an empty
    measurement, and never into a ``Gamma`` of zero.
    """
    pairing = c1.check_pairing(pair)
    if not pairing["ok"]:
        raise SourceReflectionRefused(
            "C8: no Gamma is formed from this pair -- %s (%s)"
            % (pairing.get("reason", "C1 refused it"), C8_CITATION))
    try:
        band = c1._band_ratio(pair)
    except c1.PairingRefused as exc:                 # no band, no ratio, no Gamma
        raise SourceReflectionRefused(
            "C8: no Gamma is formed from this pair -- %s (%s)" % (exc, C8_CITATION))
    z = complex(band["z"])
    denominator = z + c1.Z0_SECTION_OHM
    if denominator == 0:
        raise SourceReflectionRefused(
            "C8: the ratio at this plane is -%r ohm, and Gamma = (Z - Z0)/(Z + Z0) has no "
            "value there: %r is neither a passive nor a reportable reflection (%s)"
            % (c1.Z0_SECTION_OHM, z, C8_CITATION))
    return (z - c1.Z0_SECTION_OHM) / denominator, band, pairing


# ---------------------------------------------------------------------------
# the verdict
# ---------------------------------------------------------------------------
def verdict(*, evidence, acceptance_bar: AcceptanceBar, phase_bar, port_plane=None):
    """C8 for one evidence set: every standard measured, and compared inside its bars.

    ``evidence`` is a sequence of ``(pair, Termination)`` couples, one couple per
    termination the source was driven into -- a different termination is a
    different run, so it needs its own C1 pair.
    ``acceptance_bar`` is an :class:`AcceptanceBar` and nothing else.  A bare number is
    refused (:data:`ACCEPTANCE_BAR_IS_A_NUMBER`): a width without its basis and unit is a
    number pretending to be a claim.  An :class:`UncertaintyBar` is refused by name
    (:data:`ACCEPTANCE_BAR_IS_AN_UNCERTAINTY`), because handing C8 a source uncertainty
    is the conflation itself, not a malformed input.  ``phase_bar`` is a float in radians.
    Both are keyword-only with no default and ``None`` raising: the bars are frozen from the
    intended claim before the run (``docs/design/c_gate_amendments.md:281-286``) and
    cannot arrive by omission or be widened afterwards.  ``port_plane`` names the
    plane C8 is about; it must equal the plane the record carries
    (:data:`PLANE_CITATION`).

    Order of the tests, mirroring C1 and ``emfit/settle.py``:

    0. refusals raise, and are not states: an empty evidence set
       (:data:`NO_TERMINATION`), a plane that is not the port plane or is unnamed
       (:data:`PLANE_NOT_PORT`), a standard with no independent provenance
       (:data:`FORBIDDEN_PROVENANCE`, raised by :class:`Termination`), a pair C1
       refuses (C1's own reason, verbatim), and an evidence set every standard of
       which is unity-``|Gamma|`` (:data:`UNITY_ONLY` -- the arm the licence is
       actually about, ``docs/design/c_gate_amendments.md:288-291``);
    1. a non-finite number anywhere in the comparison -> ``FAIL-NO-MEASUREMENT``;
    2. a bar of zero width -> ``INDETERMINATE``, never agreement;
    3. ``|delta| <= acceptance_bar.width`` and ``|delta phase| <= phase_bar`` ->
       ``PASS-AGREEMENT``, the only eligible state;
    4. otherwise -> ``FAIL-DISAGREEMENT``.

    Returns a list of :class:`GammaMeasurement`, one per standard, in the order
    given.  A caller discharges C8 on this evidence set only if every element is
    eligible; :func:`format_report` prints the page and the summary line.
    """
    if acceptance_bar is None:
        raise TypeError(
            "verdict: acceptance_bar is required and has no default -- C8's acceptance bar "
            "must be declared before the run (docs/design/c_gate_amendments.md:281-286)")
    if isinstance(acceptance_bar, UncertaintyBar):
        raise BarRefused(ACCEPTANCE_BAR_IS_AN_UNCERTAINTY.format(bar=acceptance_bar))
    if not isinstance(acceptance_bar, AcceptanceBar):
        raise BarRefused(ACCEPTANCE_BAR_IS_A_NUMBER.format(bar=acceptance_bar))
    if phase_bar is None:
        raise TypeError(
            "verdict: phase_bar is required and has no default -- C8's phase bar must be "
            "declared before the run (docs/design/c_gate_amendments.md:281-286)")
    mbar = float(acceptance_bar.width)
    pbar = float(phase_bar)
    if mbar < 0.0:
        raise ValueError("verdict: acceptance_bar must not be negative, got %r"
                         % (acceptance_bar.width,))
    if pbar < 0.0:
        raise ValueError("verdict: phase_bar must not be negative, got %r" % (phase_bar,))
    couples = _evidence(evidence)

    if port_plane is None:
        raise PlaneRefused("C8: %s" % (PLANE_NOT_PORT,))
    for pair, _standard in couples:
        plane = _pair_plane(pair)
        if plane != port_plane:
            raise PlaneRefused(
                "C8: the probe plane of the record is %r and the port plane is %r. %s"
                % (plane, port_plane, PLANE_NOT_PORT))

    if all(abs(1.0 - abs(standard.gamma)) <= mbar for _pair, standard in couples):
        raise SourceReflectionRefused("C8: %s" % (UNITY_ONLY,))

    results = []
    for pair, standard in couples:
        gamma, band, pairing = measure_gamma(pair)
        delta = gamma - standard.gamma
        magnitude_measured = abs(gamma)
        phase_measured = math.atan2(gamma.imag, gamma.real)
        magnitude_standard = abs(standard.gamma)
        phase_standard = math.atan2(standard.gamma.imag, standard.gamma.real)
        delta_magnitude = abs(delta)
        delta_phase = _wrap(phase_measured - phase_standard)
        delta_magnitude_bars = (math.inf if mbar == 0.0
                                else delta_magnitude / mbar)
        delta_phase_bars = (math.inf if pbar == 0.0 else abs(delta_phase) / pbar)

        z = complex(band["z"])
        c1_bar_ohm = c1.section_impedance_bar()
        slope = 2.0 * c1.Z0_SECTION_OHM / (z + c1.Z0_SECTION_OHM) ** 2
        c1_bar_gamma = abs(slope) * c1_bar_ohm

        finite = all(math.isfinite(value) for value in
                     (gamma.real, gamma.imag, magnitude_measured, phase_measured,
                      standard.gamma.real, standard.gamma.imag, magnitude_standard,
                      phase_standard, delta.real, delta.imag, delta_magnitude,
                      delta_phase, mbar, pbar))
        within = delta_magnitude <= mbar and abs(delta_phase) <= pbar
        if not finite:
            state = "FAIL-NO-MEASUREMENT"
            reason = ("a non-finite number entered the comparison (Gamma_measured %r, "
                      "Gamma_standard %r, acceptance_bar %r, phase_bar %r); a number that is "
                      "not a number is never agreement "
                      "(docs/kb/CORE/00_invariants.md 8)" % (gamma, standard.gamma, mbar, pbar))
        elif mbar <= 0.0 or pbar <= 0.0:
            state = "INDETERMINATE"
            reason = ("a bar of zero width (magnitude %r, phase %r) is a claim of infinite "
                      "precision that no measurement supports, so the comparison is "
                      "uninformative and is not read as agreement" % (mbar, pbar))
        elif within:
            state = "PASS-AGREEMENT"
            reason = ("|Gamma_measured - Gamma_standard| = %.6g <= magnitude bar %.6g "
                      "(%.6g bars) and |delta phase| = %.6g rad <= phase bar %.6g rad "
                      "(%.6g bars), against standard %r defined by record %r via %s"
                      % (delta_magnitude, mbar, delta_magnitude_bars, abs(delta_phase), pbar,
                         delta_phase_bars, standard.name, standard.record,
                         standard.provenance_route))
        else:
            state = "FAIL-DISAGREEMENT"
            reason = ("|Gamma_measured - Gamma_standard| = %.6g against a magnitude bar of "
                      "%.6g (%.6g bars, %s) and |delta phase| = %.6g rad against %.6g rad "
                      "(%.6g bars, %s). C8 is not discharged at this plane, and no Gamma "
                      "corrected by a source term from this measurement may be quoted "
                      "(v6:814-815)"
                      % (delta_magnitude, mbar, delta_magnitude_bars,
                         "outside" if delta_magnitude > mbar else "inside",
                         abs(delta_phase), pbar, delta_phase_bars,
                         "outside" if abs(delta_phase) > pbar else "inside"))

        results.append(GammaMeasurement(
            standard=standard.name,
            record=standard.record,
            plane=_pair_plane(pair),
            gamma_measured=gamma,
            magnitude_measured=magnitude_measured,
            phase_measured=phase_measured,
            gamma_standard=standard.gamma,
            magnitude_standard=magnitude_standard,
            phase_standard=phase_standard,
            delta=delta,
            delta_magnitude=delta_magnitude,
            delta_phase=delta_phase,
            magnitude_bar_acceptance=acceptance_bar,
            phase_bar=pbar,
            delta_magnitude_bars=delta_magnitude_bars,
            delta_phase_bars=delta_phase_bars,
            z_measured=z,
            c1_bar_ohm=c1_bar_ohm,
            c1_bar_gamma=c1_bar_gamma,
            band=band,
            c1_reason=pairing.get("reason", ""),
            provenance_route=standard.provenance_route,
            provenance_citation=standard.provenance_citation,
            state=state,
            eligible=state == "PASS-AGREEMENT",
            reason=reason))
    return results

# ---------------------------------------------------------------------------
# the correction -- its own term, with its own bar, never folded in
# ---------------------------------------------------------------------------
def correct_gamma(gamma, *, source_reflection, source_bar):
    """The source-mismatch correction as its own term, with its own bar.

    ``gamma`` is the reflection observed at the plane and ``source_reflection`` the
    *measured* source reflection for that plane -- a
    :attr:`GammaMeasurement.gamma_measured` from this module, never a value inverted
    out of a fit residual (v6:814-815).  With ``Gamma_s`` the source reflection, the
    wave re-reflected at the source adds to the outgoing wave as a geometric series,
    so the observed reflection is ``Gamma_obs = Gamma_L / (1 - Gamma_L*Gamma_s)`` and

        ``Gamma_corrected = Gamma_obs / (1 + Gamma_obs*Gamma_s)``
        ``term            = -Gamma_obs^2 * Gamma_s / (1 + Gamma_obs*Gamma_s)``

    The bar on the term is the first-order propagation of ``source_bar`` through
    ``dGamma_L/dGamma_s = Gamma_obs^2 / (1 + Gamma_obs*Gamma_s)^2``, i.e.
    ``|Gamma_obs|^2 / |1 + Gamma_obs*Gamma_s|^2 * source_bar``, which reduces to
    ``|Gamma_obs|^2 * source_bar`` when the series is truncated at first order.

    The three outputs are separate fields of :class:`Correction` because v6:811-812
    licenses the correction only "carried as its own term with its own bar": a caller
    who reports ``corrected`` without ``term`` and ``bar`` has folded the correction
    in, which is exactly what v6:814-815 declines to license.  ``source_bar`` has no
    default, and ``None`` raises :data:`CORRECTION_WITHOUT_BAR`: a correction whose
    bar is unknown is not reportable at any size.
    """
    if source_bar is None:
        raise SourceReflectionRefused("C8: %s (%s)" % (CORRECTION_WITHOUT_BAR, C8_CITATION))
    bar_value = float(source_bar)
    if bar_value < 0.0:
        raise ValueError("correct_gamma: source_bar must not be negative, got %r"
                         % (source_bar,))
    try:
        observed = complex(gamma)
        source = complex(source_reflection)
    except (TypeError, ValueError):
        raise SourceReflectionRefused(
            "C8: the correction needs two complex reflections; got gamma %r and "
            "source_reflection %r (%s)" % (gamma, source_reflection, C8_CITATION))
    for label, value in (("gamma", observed), ("source_reflection", source)):
        if not (math.isfinite(value.real) and math.isfinite(value.imag)):
            raise SourceReflectionRefused(
                "C8: %s is not finite (%r). A number that is not a number is not a "
                "correction, and no corrected reflection is reported from it "
                "(docs/kb/CORE/00_invariants.md 8)" % (label, value))
    denominator = 1.0 + observed * source
    if denominator == 0:
        raise SourceReflectionRefused("C8: %s (%s)" % (SINGULAR_CORRECTION, C8_CITATION))
    corrected = observed / denominator
    term = corrected - observed
    slope = abs(observed) ** 2 / abs(denominator) ** 2
    reason = (
        "Gamma_corrected = Gamma_obs/(1 + Gamma_obs*Gamma_s) = %.12g%+.12gj; term = "
        "-Gamma_obs^2*Gamma_s/(1 + Gamma_obs*Gamma_s) = %.12g%+.12gj; bar = "
        "|Gamma_obs|^2/|1 + Gamma_obs*Gamma_s|^2 * source_bar = %.9g (%.6g x "
        "source_bar %.9g). Report the term and its bar beside the corrected value: "
        "v6:811-812 licenses the correction only carried as its own term with its own "
        "bar, and v6:814-815 declines to license a Gamma corrected by a source term "
        "that was never measured"
        % (corrected.real, corrected.imag, term.real, term.imag,
           slope * bar_value, slope, bar_value))
    return Correction(
        gamma_observed=observed,
        corrected=corrected,
        term=term,
        bar=slope * bar_value,
        source_reflection=source,
        source_bar=bar_value,
        reason=reason)


# ---------------------------------------------------------------------------
# where a caller looking for a standard meets the refusal
# ---------------------------------------------------------------------------
def standard_for_tree_artefact(name=None):
    """Refuse to declare a C8 standard from any artefact in this tree -- it always raises.

    :data:`NO_RECORD_AVAILABLE` is the state of the evidence, and this function is
    where a caller meets it: the three artefacts it names are the only "known
    terminations" the tree holds, and each one fails a different requirement -- no
    ``CAPTURE_SCHEMA`` keys (so no pair, hence no ``Gamma``), an expected reflection
    that exists only as a run-deck input (the forbidden provenance), or a record
    produced by the solver stack that would be measured.  It is a function and not a
    bare constant so that the refusal happens where a standard would have been
    *returned*, with the artefact the caller asked for named in the message.

    ``name`` is the artefact asked about; it is only ever used to name the refusal,
    because there is no value here to return for any name.
    """
    asked = ("the artefact %r" % (name,)) if name else "any artefact in this tree"
    raise SourceReflectionRefused(
        "C8: no Termination is declared from %s. %s (%s; %s)"
        % (asked, NO_RECORD_AVAILABLE, C8_AMENDMENT_CITATION, C8_CITATION))


# ---------------------------------------------------------------------------
# the page -- the frozen pass condition is a printing duty (v6:807-809)
# ---------------------------------------------------------------------------
def format_report(results, header=None):
    """Render :func:`verdict`'s measurements as the printed record v6:807-809 asks for.

    Printed for every measurement: the state and the standard's name and defining
    record, the measured reflection as magnitude, phase and complex value, the
    standard it is compared against in the same three forms, the magnitude and phase
    deltas as numbers *and* as counts of their own bars, C1's ratio and band, and
    C1's own reason.  Then the summary line: how many standards were measured and how
    many are eligible -- C8 is discharged on an evidence set only when *all* of them
    are -- and the citation of the gate, so the page carries its own defining record.

    This is a rendering.  The evidence is the :class:`GammaMeasurement` fields, which
    is what the tests assert; nothing here decides a state or widens a bar.
    """
    lines = []
    if header:
        lines.append(header)
    measurements = list(results)
    eligible = 0
    for r in measurements:
        if r.eligible:
            eligible += 1
        lines.append("  %s%s   standard %r   plane %r   record %r"
                     % (r.state, "" if r.eligible else " (not eligible)", r.standard,
                        r.plane, r.record))
        lines.append("  measured   |Gamma| %.12g   phase %+0.12f rad (%+0.9f deg)   "
                     "Gamma %.12g%+.12gj"
                     % (r.magnitude_measured, r.phase_measured,
                        math.degrees(r.phase_measured),
                        r.gamma_measured.real, r.gamma_measured.imag))
        lines.append("  standard   |Gamma| %.12g   phase %+0.12f rad (%+0.9f deg)   "
                     "Gamma %.12g%+.12gj"
                     % (r.magnitude_standard, r.phase_standard,
                        math.degrees(r.phase_standard),
                        r.gamma_standard.real, r.gamma_standard.imag))
        lines.append("  delta      |Gamma| %.9g  (%.6g bars of %.9g)   phase %+0.12f rad "
                     "(%.6g bars of %.9g rad)"
                     % (r.delta_magnitude, r.delta_magnitude_bars,
                        r.magnitude_bar_acceptance.width,
                        r.delta_phase, r.delta_phase_bars, r.phase_bar))
        band = r.band or {}
        lines.append("  C1         Z %.12g%+.12gj ohm, band %s bins k %s..%s, df %.6g MHz, "
                     "%s..%s GHz; C1 bar %.9g ohm -> |dGamma| %.6g (context, not the bar)"
                     % (r.z_measured.real, r.z_measured.imag, band.get("n_bins"),
                        band.get("k_min"), band.get("k_max"),
                        (band.get("df_hz") or 0.0) / 1e6,
                        (band.get("f_min_hz") or 0.0) / 1e9,
                        (band.get("f_max_hz") or 0.0) / 1e9,
                        r.c1_bar_ohm, r.c1_bar_gamma))
        if r.c1_reason:
            lines.append("  C1         %s" % (r.c1_reason,))
        lines.append("  provenance %s: %s" % (r.provenance_route, r.provenance_citation))
        lines.append("      %s" % (r.reason,))
    if measurements:
        lines.append("  C8: %d standard(s) measured, %d eligible; C8 is discharged on this "
                     "evidence set only if every one is eligible"
                     % (len(measurements), eligible))
    else:
        lines.append("  C8: no measurement on this page. An empty evidence set is a "
                     "refusal (%s), never a pass" % (NO_TERMINATION,))
    lines.append("  %s" % (C8_CITATION,))
    return "\n".join(lines)

