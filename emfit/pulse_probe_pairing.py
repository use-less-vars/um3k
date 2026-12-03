"""Gate C1 -- synchronised V and I at one station plane, and the ratio that forms Gamma.

Frozen source, verbatim
-----------------------
``docs/prereg/prereg_pulse_reflection_v6.md:675-692`` is C1, "Synchronised V and I
at one station plane" (v6:675).  The requirement (v6:677-679) is: "Every station
plane presents V(t) and I(t) -- or E and H -- from the same run, on the same step
grid, with the same time origin.  A plane carrying one field or one probe is not a
station (Part 1 section 3.1) and may not be used to form Gamma."  The acceptance
test (v6:681-684) is: "Sample a closed-form single travelling wave at one plane with
both probes on identical step grids and form the ratio V/I.  Pass condition: the
complex ratio returns the section impedance of the very cross-section the probes
sampled -- quasistatic 48.0237405 ohm for the line of record (Part 1 section 4.4) --
inside a complex bound declared before the test runs, the bound carried as a bar and
not as a point."  v6:686-687 is what passing licenses: "Formation of Gamma = (V -
Z0 I)/(V + Z0 I) at that plane, and therefore every Level 1 statement in Part 1
section 4."  v6:689-692 is what it does not: co-located treatment of probes at
different planes, probes of different stencil widths as one instant, a time origin
the run never recorded -- and "Gamma is a two-probe construct, so absent C1 there is
no Gamma at all -- not a coarse Gamma, none."

So :func:`verdict` forms nothing from a pair that :func:`check_pairing` refuses: it
raises :class:`PairingRefused` rather than grading a half-pair.  A pair that is not
a pair has no state -- "none" is not one of the four states, it is the absence of a
measurement to grade.

Where the truth 48.0237405 ohm comes from, and how independent it is
--------------------------------------------------------------------
``docs/design/z0_quasistatic_ladder_2026-11-05.md:326-340`` records the board-width
(3.2 mm) ladder: rungs ``n = 100/200/400/800`` give ``Z0 = 48.658870 / 48.209081 /
48.076346 / 48.040141`` ohm, fitted by ``Z0(n) = Z0_inf + a/n^p`` with
``Z0_inf = 48.023741``, ``a = 2315.8844``, ``p = 1.780906`` (residuals -6.335e-5,
+4.988e-4, -1.184e-3, +7.482e-4; the fit covariance, sd 1.769e-3, is recorded
there as explicitly NOT an error bar).  :350 quotes the result as "48.02 ohm
(window 48.004-48.028)", -0.156 % from the board-width closed form 48.0987, and
:487-493 reproduces it (48.0237405 vs 48.023741 with p = 1.78090566 vs 1.780906;
truncation, not tuning).  The Part 1 section 4.4 bracket grading at :355-358 fires
W1 on it (48.0237 inside [47.136726, 49.060674], 0.156 % from 48.0987, inside the
2 % band).

What that provenance is, stated precisely: 48.0237405 is a *quasistatic 2D solver*
extrapolation, not a closed form.  It is independent of the INSTRUMENT UNDER TEST --
the pulse/FDTD recorder that measures V and I -- and it is cross-checked to 0.156 %
by an independent closed form (48.0987 ohm).  It is NOT independent of the codebase,
and this module does not claim it is.  The gate's truth is external to the estimator
that forms V/I, which is exactly what C1:681-682 asks for ("the section impedance of
the very cross-section the probes sampled"), and not more than that.

The bound, and why it cannot be widened from a call site
--------------------------------------------------------
:data:`Z0_SECTION_OHM`, :data:`SIGMA_COMPLEX_REL`, :data:`BAR_COVERAGE` and
:data:`BAND_FRACTION` are module constants, declared before any measurement in
``tests/test_c1_pulse_probe_pairing.py`` was taken.  :func:`section_impedance_bar`
takes **no arguments at all**, so the bound cannot be widened from a call site:
there is no call site at which to widen it.  It reads the declarations at call time
only so that a test can perturb the declaration itself (and see the state change),
which is the opposite of widening it.

The bar is ``k * sqrt(2) * sigma * Z0`` = 3 * sqrt(2) * 1e-3 * 48.0237405 =
0.2037474753929583 ohm, i.e. 0.4243 % of the section impedance.  ``sqrt(2)``
because a ratio of two probes carries both probes' declared noise; ``k = 3``
because a bar that must not fail an honest measurement by chance is set at three
sigma.  It is a *per-sample* bound on the declared acquisition noise, deliberately
not divided by ``sqrt(N)``: C1:683-684 asks for a bound declared before the test
runs, not for the standard error of an estimator, and a bar tightened to the
estimator's actual scatter would admit a slip of one sample.  The honest arm below
therefore lands at ~0.0125 bars, a one-sample time-origin slip at 4.39 bars, and
the ratio between those two numbers is the resolution this gate actually has.

Why the ratio is formed in the frequency domain (this is the whole point)
------------------------------------------------------------------------
Two REAL time series admit only a real least-squares ratio, ``sum(v i)/sum(i i)``.
That estimator is blind to a time-origin error: a slip of one sample at 5.83 GHz is
``2 pi f dt = 0.018624 rad = 1.0671 deg`` of phase, and the honest real estimator
absorbs it as a ``1.88e-4`` relative amplitude loss -- 0.044 bars, a pass.  The
complex ratio C1:681-684 asks for ("the complex ratio returns the section
impedance") only exists for the analytic (positive-frequency) signal, so it is
formed here over the occupied positive-frequency band:

    ``V_k = FFT(v)_k``, ``I_k = FFT(i)_k``, candidate bins ``1 .. n//2 - 1``
    (DC excluded: an offset is not a wave; the Nyquist bin ``n//2`` excluded: it is
    its own mirror), ``peak = max |I_k|^2`` over the candidates,
    ``occupied = {k : |I_k|^2 > BAND_FRACTION * peak}``, and

        ``Z = sum_k V_k conj(I_k) / sum_k |I_k|^2``

which is the least-squares ratio of the two band-limited analytic signals and is
complex by construction.  On the same slipped pair it returns 48.0153347776 -
0.8942329367j: |delta| 0.894272 ohm = 4.389 bars, phase -0.01862175 rad.  The slip
is visible in the complex ratio and invisible in the real one; that difference is
the reason this module does not compute ``sum(v i)/sum(i i)`` anywhere.

What the field checks can and cannot see
----------------------------------------
:func:`check_pairing` runs nine checks on the record alone -- same run, same plane,
same length, same step size, same time origin, same step grid, uniform grid, finite
numbers, and a current that was carried rather than copied -- and reads no flag of
any kind.  What it cannot see is :data:`PAIRING_LIMITS`: metadata that is
internally consistent and false (a one-sample skew that the recorder stamped with
the right step index), and a current manufactured as a scaled copy of the voltage.
The first is caught by the arithmetic (4.39 bars); the second is not caught at all,
and ``tests/test_c1_pulse_probe_pairing.py``'s T7 shows it passing at 1e-14 ohm so
that the limit is recorded rather than hoped away.

Four states, kept apart (``docs/kb/CORE/00_invariants.md`` 9): PASS-AGREEMENT,
FAIL-DISAGREEMENT, FAIL-NO-MEASUREMENT, INDETERMINATE.  Only PASS-AGREEMENT is
eligible.  A non-finite number is FAIL-NO-MEASUREMENT, never a pass (invariant 8:
silent failure is the default mode); a bar of zero width is INDETERMINATE, because
zero width is a claim of infinite precision no measurement supports.

This module does not discharge C1 on the production instrument, and cannot: see
:data:`PRODUCTION_LIMITS`.  It makes the gate runnable, failable, and blind in one
recorded place.

One limitation this gate cannot see from inside: a REAL pair carrying a reactive Z is
biased, measured 2026-12-03 in closed form with no solver.  A reflection formed from a
physically real pair (``i = env cos w t``, ``v = env (ReZ cos w t - ImZ sin w t)``) is
biased for a reactive termination, because the quadrature component enters ``V_k``
with the mirror (negative-frequency) term of opposite sign to ``I_k`` and the two
therefore do not cancel: ``|dGamma|`` = 5.078e-03 at ``Z = 48 + 4j``, 2.668e-02 at the
``|Gamma|`` = 0.35 load (``Z = 71.7766664383 - 36.8864485873j``), 3.881e-02 at a purely
reactive ``Z = 312.8j`` -- 2.7 % at worst, more than 1e4 times the 1e-6 floor the C8
arms declare -- and 1.121e-16 for a purely real ``Z = 99.7416`` ohm, where the mirror
terms cancel exactly.
The bias falls as ``1/(w0*tau)``, NOT its square: with ``env = exp(-t/tau)`` measured
from the start of the record (``tau`` = 2.4e-10 s, ``f0`` = 5.82 GHz, ``dt`` =
5.084199652082656e-13 s, 3200 samples), ``|dGamma|*(w0*tau)`` = 0.047315 / 0.044570 /
0.043410 / 0.043438 for ``tau``/2, ``tau``, 2*``tau`` and 4*``tau`` -- constant to 9 % --
while ``|dGamma|*(w0*tau)^2`` spans 0.2076 to 1.5249 and is nothing like constant.  It
is a property of the UNCENTERED EXPONENTIAL ENVELOPE's spectral tail, not of "a real
record" as such: the same four impedances fed as real pairs under a centered gaussian
envelope ``exp(-((t-c)/tau)^2)`` return ``|dGamma|`` <= 1e-10, at least 1e3x smaller.  A
caller whose envelope is not the one named above must re-measure their own bias rather
than quote these numbers.

This module's own arms use real traces at real ``Z``, so they could not have detected
it -- at a real ``Z`` the bias cancels and the gate looks exact.  It is pinned where a
reactive standard exists: C8, ``emfit/source_reflection.py``, at arms a12 and a13 of
``tests/test_c7_c8_source_reflection.py``.  And the two floors are not the same thing:
1e-6 is the resolution of the algebra on a noiseless closed-form record and is NOT an
instrument bar, whereas this module's own declared bar, ``section_impedance_bar()`` =
0.2037474753929583 ohm, is ~0.85 % on ``|Gamma|`` at a short (8.485281e-03) -- four
orders above the algebra's floor.
"""

from __future__ import annotations

import math

import numpy as np

__all__ = [
    "Z0_SECTION_OHM", "SIGMA_COMPLEX_REL", "BAR_COVERAGE", "BAND_FRACTION",
    "STATES", "CAPTURE_SCHEMA", "C1_CITATION", "Z0_PROVENANCE",
    "GATE_AMENDMENT_CITATION", "PAIRING_LIMITS", "PRODUCTION_LIMITS",
    "PairingRefused", "ProbeTrace", "PairRecord",
    "section_impedance_bar", "check_pairing", "sample_impedance", "verdict",
    "format_report", "pair_from_capture",
]

#: Where the gate is, clause by clause (``docs/kb/CORE/00_invariants.md`` 7).
C1_CITATION = (
    "C1: docs/prereg/prereg_pulse_reflection_v6.md:675-692 (requirement v6:677-679, "
    "acceptance test v6:681-684, licensed v6:686-687, not licensed v6:689-692)")

#: Where 48.0237405 ohm comes from, and what kind of number it is.
Z0_PROVENANCE = (
    "docs/design/z0_quasistatic_ladder_2026-11-05.md:326-340 (board-width 3.2 mm ladder "
    "n=100/200/400/800 -> 48.658870/48.209081/48.076346/48.040141, fit Z0_inf=48.023741), "
    ":350 (quoted 48.02 ohm, window 48.004-48.028, -0.156% from the board-width closed form "
    "48.0987), :355-358 (W1 fired), :487-493 (reproduction). A quasistatic 2D solver "
    "extrapolation: independent of the instrument under test, not of the codebase")

#: The rule C1 is the exemplar of (docs/design/c_gate_amendments.md section 5).
GATE_AMENDMENT_CITATION = (
    "docs/design/c_gate_amendments.md:304-309 (C1 already satisfies the gate rule: truth named "
    "from Part 1 section 4.4, bound 'declared before the test runs, carried as a bar and not as "
    "a point')")

#: What the nine field checks cannot see, so a PASS is not read as more than it is.
PAIRING_LIMITS = (
    "the checks read the record, not the run: metadata that is internally consistent and false "
    "passes all nine of them. A one-sample time-origin skew stamped with the right step index by "
    "the recorder is the worked case -- metadata cannot see it (all nine checks true) and only "
    "the complex arithmetic can (4.39 bars). A current manufactured as a scaled copy of the "
    "voltage is not detectable at all: distinct array object, non-zero energy, and the ratio "
    "returns the factor it was scaled by (T7). Nothing here verifies that the two probes share a "
    "stencil width, a location, or a physical plane -- only that the record says so, which is "
    "what v6:689-692 declines to treat as co-location")

#: What the production record can and cannot support.
PRODUCTION_LIMITS = (
    "the production instrument records V only. tools/host/pulse-reflection/run_pulse.py:1597-1645 "
    "(class RawRecorder) sums pl_ez over the strip cells to one voltage per station and never "
    "reads a magnetic face; :1709-1726 (capture_payload) writes exactly twelve keys "
    "(rec, cells, dt, f_pulse, arm, walls, nsteps, n_pml, n_strip, nx, ny, nz) and the "
    "self-test at :2012 pins them; tools/host/pulse-reflection/out/pulse_pec_capture.npz has "
    "those twelve keys and rec float64 (3200, 4). So C1 cannot be discharged on the production "
    "record from the artefacts in this repository, and :func:`pair_from_capture` refuses it "
    "rather than manufacturing a current. C1's acceptance test (v6:681-684) is a closed-form "
    "sampling test, so the gate is dischargeable without the engine; the instrument is not "
    "discharged by this module")

# The four declarations the bar and the band are built from.  They are constants because a
# bound that a call site can widen is not a bound (docs/design/c_gate_amendments.md:304-309),
# and they predate every measurement in tests/test_c1_pulse_probe_pairing.py.

#: Section impedance of the line of record [ohm] -- the quasistatic value of Part 1 section 4.4,
#: as named by name in C1:682-683.  Provenance in :data:`Z0_PROVENANCE`; it is the *truth* the
#: measured ratio is compared against, never an input to the measurement.
Z0_SECTION_OHM = 48.0237405

#: Declared per-probe measurement noise: the relative error on a probe trace, i.e. 0.1 % on the
#: amplitude.  A property of the acquisition, declared rather than measured -- nothing in this
#: module reads it back from data.
#:
#: Declared, and *underived*: the number is **proposed, not derived**, and
#: the operator should rule on it -- the flag this tree already carries for an underived number
#: (reports/2026-10-26_13-52-03_Design_pass_1__modal_port_pipeline_ownership__and_.md:182, at the
#: number itself, and in the registers that quote it, docs/design/d52b_claim_inventory.md:121 and
#: docs/design/soundness.md:265).  Nothing in this tree measures or derives 1.0e-3, and no
#: uncertainty budget for the acquisition is recorded anywhere, so the width is a DECLARED
#: property of the acquisition, not a measured one.  A campaign that quotes this sigma quotes
#: that status with it.
SIGMA_COMPLEX_REL = 1.0e-3

#: Coverage factor of the bound.  A bar that must not fail an honest measurement by chance is
#: set at 3 sigma; and because it is a ratio of two probes, one extra ``sqrt(2)``.
BAR_COVERAGE = 3.0

#: A frequency bin counts as occupied when its current power exceeds this fraction of the peak.
#: Declared, not fitted: the band is where the pulse put its energy, and the ratio is formed
#: there and nowhere else (a bin with no current has no ratio -- see :func:`_band_ratio`).
BAND_FRACTION = 1.0e-2

#: The four states, kept apart (``docs/kb/CORE/00_invariants.md`` 9).
STATES = ("PASS-AGREEMENT", "FAIL-DISAGREEMENT", "FAIL-NO-MEASUREMENT", "INDETERMINATE")

#: Every key a capture must carry to be read as a C1 pair.  A reader that accepted less would be
#: free to invent the time origin (v6:691-692: not licensed) or the current (v6:689-692: there is
#: no Gamma at all without two probes).
CAPTURE_SCHEMA = ("rec_v", "rec_i", "step", "dt", "t0", "run_id", "plane")

#: How far a recorded origin may sit from ``step[0] * dt`` (and two probes' origins from each
#: other), in samples.  A thousandth of a sample is not a tolerance on the physics; it is room
#: for a float round-trip through a capture file.  Anything larger is a different origin.
_ORIGIN_TOL_SAMPLES = 1.0e-3

#: Two probes' step sizes must agree to a float round-trip; ``dt`` is normally bit-identical.
_DT_TOL_REL = 1.0e-12

#: Fewer samples than this and there is no band to form a ratio over (two bins at most).
_MIN_SAMPLES = 4


# ---------------------------------------------------------------------------
# the record
# ---------------------------------------------------------------------------
class PairingRefused(ValueError):
    """A pair that C1 does not license, or a capture that is not a pair at all.

    Raised instead of returning a state: a plane carrying one probe is not a station
    (v6:678-679) and may not be used to form Gamma (v6:689-692), so there is no
    quantity to grade and no Gamma to report -- "not a coarse Gamma, none".
    """


class ProbeTrace:
    """One probe of one station plane: a series and the metadata that locates it.

    ``values`` is the series (volts or amperes; only the ratio's units matter and the
    ratio is in ohms because both are SI).  ``step`` is the run's step index of each
    sample, ``dt`` the step size [s], ``t0`` the time origin of the run [s] (so sample
    ``k`` is at ``t0 + step[k] * dt``), ``run_id`` and ``plane`` the identity of the
    run and of the plane.  ``t0`` is the origin of the *run*, and the trace is
    consistent with it only when ``t0 == step[0] * dt``; :func:`check_pairing` is
    where that is checked.

    No validation happens here, on purpose.  A trace is a record of what the run
    said, not a claim that what it said is a grid.  A constructor that refused a
    broken grid would move the gate into the constructor, where a caller could route
    around it by building the record another way; the gate is
    :func:`check_pairing`, it runs on every call, and it reads no flag.
    """

    __slots__ = ("values", "step", "t0", "dt", "run_id", "plane")

    def __init__(self, values, step=None, t0=None, dt=None, run_id=None, plane=None):
        self.values = values
        self.step = step
        self.t0 = t0
        self.dt = dt
        self.run_id = run_id
        self.plane = plane

    def __repr__(self):
        step = self.step
        try:
            span = "%d..%d" % (int(np.ravel(step)[0]), int(np.ravel(step)[-1]))
        except (TypeError, ValueError, IndexError):
            span = repr(step)
        try:
            n = np.asarray(self.values).size
        except (TypeError, ValueError):
            n = "?"
        return ("ProbeTrace(n=%s, run_id=%r, plane=%r, step=%s, dt=%r, t0=%r)"
                % (n, self.run_id, self.plane, span, self.dt, self.t0))


class PairRecord:
    """Two probes offered as one plane's pair -- the thing whose pairing is checked.

    Keyword-only with no defaults: a record cannot arrive with a probe missing, and
    ``None`` is refused by :func:`check_pairing` like any other non-series.
    """

    __slots__ = ("v", "i")

    def __init__(self, *, v, i):
        self.v = v
        self.i = i

    def __repr__(self):
        return "PairRecord(v=%r, i=%r)" % (self.v, self.i)


# ---------------------------------------------------------------------------
# the bound
# ---------------------------------------------------------------------------
def section_impedance_bar() -> float:
    """The declared bound on the measured section impedance [ohm].

    ``k * sqrt(2) * sigma * Z0`` = 0.2037474753929583 ohm = 0.4243 % of 48.0237405.

    Takes no arguments: the bound is a property of the declared acquisition, not of
    the data, and cannot be widened by a caller.  It reads the module declarations at
    call time only so that the declaration itself can be perturbed (T6), which is not
    a widening but the opposite -- a change to the constant that every user sees.

    The three inputs do not share a status, and the bar inherits the weakest of them.
    ``SIGMA_COMPLEX_REL`` is DECLARED and underived -- see its own declaration -- so
    this is a declared bound, not a measured one.  ``BAR_COVERAGE`` is empirically
    supported: over 64 repetitions of the two planes the scatter of the alpha route is
    measured, and ``alpha_route_bar() == approx(BAR_COVERAGE * alpha_spread, rel=0.35)``
    holds (tests/test_c6_independent_beta_alpha.py:453 and :484-485).  ``sqrt(2)`` is
    structural, not empirical: this bar is a ratio of two probes
    (:data:`BAR_COVERAGE` says so in the same words).  One declared input, one supported
    factor, one structural factor -- the bar is declared, not measured.
    """
    return BAR_COVERAGE * math.sqrt(2.0) * SIGMA_COMPLEX_REL * Z0_SECTION_OHM


# ---------------------------------------------------------------------------
# the nine field checks -- the record, and nothing but the record
# ---------------------------------------------------------------------------
def _series(trace):
    """``(series, raw)`` for one trace, or ``(None, None)`` if it carries no series."""
    if trace is None:
        return None, None
    values = getattr(trace, "values", None)
    if values is None:
        return None, None
    try:
        raw = np.asarray(values)
        series = np.asarray(values, dtype=complex).ravel()
    except (TypeError, ValueError):
        return None, None
    return series, raw


def _steps(trace):
    """One trace's step indices as a flat float array, or ``None``."""
    step = getattr(trace, "step", None)
    if step is None:
        return None
    try:
        arr = np.asarray(step, dtype=float).ravel()
    except (TypeError, ValueError):
        return None
    return arr


def _finite_number(value) -> bool:
    """True for a finite real number; False for ``None``, a sequence, ``nan``, ``inf``."""
    if value is None:
        return False
    try:
        number = float(value)
    except (TypeError, ValueError):
        return False
    return math.isfinite(number)


def _evidence(trace, samples, steps) -> dict:
    """One probe's evidence, as printed by :func:`format_report`."""
    span = None if steps is None or steps.size == 0 else (int(steps[0]), int(steps[-1]))
    return {
        "run_id": getattr(trace, "run_id", None),
        "plane": getattr(trace, "plane", None),
        "samples": int(samples),
        "step": span,
        "t0": getattr(trace, "t0", None),
        "dt": getattr(trace, "dt", None),
    }


def check_pairing(pair) -> dict:
    """Check, on the record alone, that ``pair`` is one station plane's two probes.

    Nine checks, in this order, each named in the returned ``checks`` mapping:

    ``same_run``
        Both probes carry a non-``None`` ``run_id`` and they are equal (v6:677:
        "from the same run").
    ``same_plane``
        Both probes carry a non-``None`` ``plane`` and they are equal (v6:677-679:
        one station plane, not two co-located ones -- which v6:689-690 does not
        license either).
    ``same_length``
        Both series exist, are non-empty, and are the same length.
    ``same_dt``
        Both step sizes are finite, positive, and equal to a float round-trip.
    ``same_origin``
        Both time origins are finite and within :data:`_ORIGIN_TOL_SAMPLES` samples
        of each other: one origin, not two claims about one trace.
    ``same_grid``
        Both step arrays have the length of their series, hold integer-valued
        indices, and are elementwise equal.
    ``grid_uniform``
        Per probe: ``dt`` finite and positive, at least :data:`_MIN_SAMPLES`
        samples, integer step indices advancing by exactly one per sample, and a
        recorded origin consistent with the trace's own first step
        (``|t0 - step[0] dt| <= _ORIGIN_TOL_SAMPLES * dt``).  A trace that skips
        steps is not a uniform grid, and ``dt`` then misdescribes it.
    ``finite``
        Every number in both series, both step arrays, both ``dt`` and both ``t0``
        is finite (invariant 8: a non-finite number is not a measurement).
    ``carried_current``
        The current was carried: ``i`` has a series, it is not the same array
        object (nor sharing memory with) ``v``'s series, and it has non-zero
        energy.  This reads no flag.  It cannot detect a current manufactured as a
        *scaled copy* of the voltage -- that is :data:`PAIRING_LIMITS`, and T7
        demonstrates it.

    Returns a dict with ``checks`` (name -> bool, in the order above), ``failed``
    (the names that failed, in that order), ``ok``, ``reason`` (which names each
    failed check and says what it saw), and ``evidence`` -- ``{"v": {...}, "i":
    {...}}`` each holding ``run_id``, ``plane``, ``samples``, ``step`` (the first and
    last step index, or ``None``), ``t0`` and ``dt``.

    The record may be any object with ``v`` and ``i`` attributes; a flag on it is
    never read.  This function never raises for a broken pair -- it reports.
    """
    v = getattr(pair, "v", None)
    i = getattr(pair, "i", None)
    series_v, raw_v = _series(v)
    series_i, raw_i = _series(i)
    n_v = 0 if series_v is None else int(series_v.size)
    n_i = 0 if series_i is None else int(series_i.size)
    steps_v = _steps(v)
    steps_i = _steps(i)
    checks = {}
    notes = {}

    def record(name, ok, note=""):
        checks[name] = bool(ok)
        if not ok:
            notes[name] = note

    run_v = getattr(v, "run_id", None)
    run_i = getattr(i, "run_id", None)
    record("same_run",
           run_v is not None and run_i is not None and run_v == run_i,
           "run_id is %r on v and %r on i: two runs are two experiments, not one pair"
           % (run_v, run_i))

    plane_v = getattr(v, "plane", None)
    plane_i = getattr(i, "plane", None)
    record("same_plane",
           plane_v is not None and plane_i is not None and plane_v == plane_i,
           "plane is %r on v and %r on i: a plane carrying one of the two probes is not "
           "a station, and probes at different planes are not co-locatable (v6:677-679, "
           "v6:689-690)" % (plane_v, plane_i))

    record("same_length",
           series_v is not None and series_i is not None and n_v > 0 and n_v == n_i,
           "v carries %d samples and i carries %d: one step grid means one length"
           % (n_v, n_i))

    dt_v = getattr(v, "dt", None)
    dt_i = getattr(i, "dt", None)
    record("same_dt",
           _finite_number(dt_v) and _finite_number(dt_i)
           and float(dt_v) > 0.0 and float(dt_i) > 0.0
           and abs(float(dt_v) - float(dt_i)) <= _DT_TOL_REL * abs(float(dt_v)),
           "dt is %r on v and %r on i: two step sizes are two step grids" % (dt_v, dt_i))

    t0_v = getattr(v, "t0", None)
    t0_i = getattr(i, "t0", None)
    origin_tol = _ORIGIN_TOL_SAMPLES * float(dt_v) if _finite_number(dt_v) and float(dt_v) > 0 else 1.0
    record("same_origin",
           _finite_number(t0_v) and _finite_number(t0_i)
           and abs(float(t0_v) - float(t0_i)) <= origin_tol,
           "t0 is %r on v and %r on i: v6:677-679 requires one time origin, and an origin "
           "the run never recorded is not licensed to be assumed (v6:691-692)" % (t0_v, t0_i))

    record("same_grid",
           steps_v is not None and steps_i is not None
           and steps_v.size == steps_i.size == n_v and n_v > 0
           and bool(np.all(steps_v == np.round(steps_v)))
           and bool(np.array_equal(steps_v, steps_i)),
           "the step arrays are not the same grid (v %s, i %s): the ratio of two probes on "
           "two grids is not the ratio at one plane"
           % (None if steps_v is None else "%d indices" % steps_v.size,
              None if steps_i is None else "%d indices" % steps_i.size))

    uniform_ok = []
    uniform_why = []
    for label, trace, steps, n in (("v", v, steps_v, n_v), ("i", i, steps_i, n_i)):
        dt = getattr(trace, "dt", None)
        t0 = getattr(trace, "t0", None)
        why = None
        if not (_finite_number(dt) and float(dt) > 0.0):
            why = "%s: dt %r is not a finite positive step" % (label, dt)
        elif n < _MIN_SAMPLES:
            why = "%s: %d samples is not a grid (need >= %d)" % (label, n, _MIN_SAMPLES)
        elif steps is None or steps.size != n:
            why = "%s: %s step indices for %d samples" % (
                label, "no" if steps is None else steps.size, n)
        elif not bool(np.all(steps == np.round(steps))):
            why = "%s: the step indices are not integers" % (label,)
        elif not bool(np.all(np.diff(steps) == 1.0)):
            why = "%s: the step indices advance by %r, not by one, so dt misdescribes the grid" % (
                label, float(np.diff(steps)[0]) if steps.size > 1 else None)
        elif not _finite_number(t0) or abs(float(t0) - steps[0] * float(dt)) > _ORIGIN_TOL_SAMPLES * float(dt):
            why = ("%s: t0 %r is not the trace's own first step %d times dt %r, so the origin "
                   "and the step index are two claims about one trace" % (label, t0, int(steps[0]), dt))
        uniform_ok.append(why is None)
        if why is not None:
            uniform_why.append(why)
    record("grid_uniform", all(uniform_ok), "; ".join(uniform_why))

    record("finite",
           series_v is not None and series_i is not None
           and bool(np.all(np.isfinite(series_v))) and bool(np.all(np.isfinite(series_i)))
           and _finite_number(dt_v) and _finite_number(dt_i)
           and _finite_number(t0_v) and _finite_number(t0_i)
           and steps_v is not None and steps_i is not None
           and bool(np.all(np.isfinite(steps_v))) and bool(np.all(np.isfinite(steps_i))),
           "a number in this pair is non-finite: an unmeasured sample is not a measurement "
           "(docs/kb/CORE/00_invariants.md 8)")

    shared = (raw_v is not None and raw_i is not None
              and (raw_v is raw_i
                   or (isinstance(raw_v, np.ndarray) and isinstance(raw_i, np.ndarray)
                       and np.shares_memory(raw_v, raw_i))))
    energy = 0.0 if series_i is None else float(np.sum(np.abs(series_i) ** 2))
    record("carried_current",
           series_i is not None and series_i.size > 0 and not shared
           and math.isfinite(energy) and energy > 0.0,
           "the current is the voltage's own array (or shares its memory) or carries no "
           "energy: C1 needs a current probe, not a second reading of the voltage "
           "(v6:678-679, v6:689-692)")

    failed = [name for name, is_ok in checks.items() if not is_ok]
    evidence = {"v": _evidence(v, n_v, steps_v), "i": _evidence(i, n_i, steps_i)}
    if failed:
        reason = ("pair refused by %d of nine field checks -- %s: %s"
                  % (len(failed), ", ".join(failed),
                     "; ".join("%s: %s" % (name, notes[name]) for name in failed)))
    else:
        reason = ("v and i are the two probes of one station plane: run %r, plane %r, %d samples "
                  "on one step grid (steps %d..%d), dt %r s, one time origin (t0 %r s); all nine "
                  "field checks hold and the current is a series of its own, not a copy of the "
                  "voltage"
                  % (run_v, plane_v, n_v, int(steps_v[0]), int(steps_v[-1]), float(dt_v),
                     float(t0_v)))
    return {"checks": checks, "failed": failed, "ok": not failed,
            "reason": reason, "evidence": evidence}


# ---------------------------------------------------------------------------
# the measurement -- the complex ratio over the occupied band
# ---------------------------------------------------------------------------
def _band_ratio(pair) -> dict:
    """``Z`` from the two probes over the occupied positive-frequency band [ohm].

    DC is excluded because an offset is not a wave; the Nyquist bin ``n//2`` is
    excluded because it is its own mirror and carries no phase.  The band is where
    the current put its energy (``|I_k|^2 > BAND_FRACTION * peak``), and the ratio
    is the least-squares one over exactly those bins:

        ``Z = sum_k V_k conj(I_k) / sum_k |I_k|^2``

    which is complex because the bins are one-sided.  A real time-domain ratio would
    exist for any two real series and would be blind to the time origin; that is why
    it is not used anywhere in this module.
    """
    v = np.asarray(pair.v.values, dtype=complex).ravel()
    i = np.asarray(pair.i.values, dtype=complex).ravel()
    n = int(v.size)
    spectrum_v = np.fft.fft(v)
    spectrum_i = np.fft.fft(i)
    candidates = np.arange(1, n // 2)                  # no DC, no Nyquist mirror
    if candidates.size == 0:
        raise PairingRefused(
            "a %d-sample trace has no positive-frequency bin to form a ratio over: C1's band "
            "needs at least %d samples (%s)" % (n, 2 * _MIN_SAMPLES, C1_CITATION))
    power = np.abs(spectrum_i[candidates]) ** 2
    peak = float(power.max())
    if not (math.isfinite(peak) and peak > 0.0):
        raise PairingRefused(
            "the current has no power in any positive-frequency bin, so there is no band to "
            "form a ratio over: a zero current is not a probe (%s)" % (C1_CITATION,))
    occupied = candidates[power > BAND_FRACTION * peak]
    denominator = float(np.sum(np.abs(spectrum_i[occupied]) ** 2))
    if not (math.isfinite(denominator) and denominator > 0.0):
        raise PairingRefused(
            "the occupied band holds no current energy, so V/I does not exist: the pair is "
            "refused rather than given a division by zero (%s)" % (C1_CITATION,))
    z = complex(np.sum(spectrum_v[occupied] * np.conj(spectrum_i[occupied])) / denominator)
    df = 1.0 / (n * float(pair.v.dt))
    return {
        "z": z,
        "n_bins": int(occupied.size),
        "k_min": int(occupied[0]),
        "k_max": int(occupied[-1]),
        "df_hz": df,
        "f_min_hz": float(occupied[0]) * df,
        "f_max_hz": float(occupied[-1]) * df,
    }


def sample_impedance(pair) -> complex:
    """The complex ratio ``V/I`` at the plane, in ohms.

    Calls :func:`check_pairing` first and raises :class:`PairingRefused` *before*
    forming anything: a pair the record does not license has no ratio, and forming
    one anyway is the "coarse Gamma" C1:689-692 refuses.  The band is the one
    :func:`_band_ratio` selects; :func:`verdict` reports it in full.
    """
    pairing = check_pairing(pair)
    if not pairing["ok"]:
        raise PairingRefused("C1: no ratio is formed from this pair -- %s (%s)"
                             % (pairing["reason"], C1_CITATION))
    return _band_ratio(pair)["z"]


# ---------------------------------------------------------------------------
# the verdict
# ---------------------------------------------------------------------------
def verdict(pair) -> dict:
    """Compare the measured complex ratio with 48.0237405 ohm, inside the declared bar.

    One parameter, and no other: there is no argument through which a caller can
    set, scale, widen or omit the bound -- :func:`section_impedance_bar` takes no
    arguments either, and both the truth and the bar are module declarations.

    Order of the state tests (``docs/kb/CORE/00_invariants.md`` 8-9):

    0. a pair :func:`check_pairing` refuses raises :class:`PairingRefused` -- not a
       state, the absence of one;
    1. non-finite measured ratio, truth or bar -> ``FAIL-NO-MEASUREMENT``;
    2. bar of zero width -> ``INDETERMINATE`` (infinite precision is not a claim any
       measurement supports, and it is not read as agreement);
    3. ``|V/I - 48.0237405| <= bar`` -> ``PASS-AGREEMENT``, the only eligible state;
    4. otherwise -> ``FAIL-DISAGREEMENT``, which names C1 as unsatisfied and no Gamma
       as licensable at that plane.

    Returns a dict with ``state``, ``eligible``, ``reason``, an ``agreement``
    sentence, ``z``, ``z_re``, ``z_im``, ``truth``, ``bar``, ``delta``,
    ``delta_magnitude``, ``bars`` (the magnitude in units of the bar, ``nan`` when
    the bar has no width), ``phase_rad``, ``band`` (bins and the frequencies they
    span), ``pairing`` (the check result and its evidence), and the declarations
    ``bar_coverage``, ``sigma_complex_rel``, ``band_fraction``.
    """
    pairing = check_pairing(pair)
    if not pairing["ok"]:
        raise PairingRefused(
            "C1: this pair is not a station plane, so there is no ratio to qualify and no Gamma "
            "to license -- %s (%s)" % (pairing["reason"], C1_CITATION))
    band = _band_ratio(pair)
    z = complex(band["z"])
    truth = Z0_SECTION_OHM                       # read the declaration, not a copy of it
    bar = section_impedance_bar()
    delta = z - truth
    magnitude = abs(delta)

    measured_finite = math.isfinite(z.real) and math.isfinite(z.imag)
    if not (measured_finite and math.isfinite(truth) and math.isfinite(bar)):
        missing = [name for name, value in (("V/I", measured_finite), ("truth", math.isfinite(truth)),
                                            ("bar", math.isfinite(bar))) if not value]
        state = "FAIL-NO-MEASUREMENT"
        reason = ("no measurement to compare: %s not finite -- a gate cannot be discharged by a "
                  "number that does not exist, and C1 fails closed "
                  "(docs/kb/CORE/00_invariants.md 8)" % (", ".join(missing),))
        agreement = "no agreement statement can be made: %s is not a number" % (", ".join(missing),)
        bars = float("nan")
    elif bar <= 0.0:
        state = "INDETERMINATE"
        reason = ("the declared bar is %r ohm: zero width is a claim of infinite precision that no "
                  "measurement supports, so agreement cannot be read from it -- C1 asks for a bar "
                  "and not a point (v6:683-684; docs/kb/CORE/00_invariants.md 9)" % (bar,))
        agreement = ("no agreement statement can be made: the bar is zero width, so every "
                     "measurement would agree with it and the state would carry no information")
        bars = float("nan")
    elif magnitude <= bar:
        bars = magnitude / bar
        state = "PASS-AGREEMENT"
        reason = ("the complex ratio is %+0.9f %+0.9fj ohm; |delta| from %.10g ohm is %.6g ohm "
                  "= %.4g bars, inside the declared bar %.6g ohm (k = %r, sigma %r relative per "
                  "probe, sqrt(2) for a ratio of two probes); the band held %d bins, %.6g-%.6g GHz"
                  % (z.real, z.imag, truth, magnitude, bars, bar, BAR_COVERAGE,
                     SIGMA_COMPLEX_REL, band["n_bins"], band["f_min_hz"] / 1e9,
                     band["f_max_hz"] / 1e9))
        agreement = ("the ratio of the two probes returns the section impedance of the "
                     "cross-section they sampled, inside a bar declared before the test ran: "
                     "%+0.9f %+0.9fj ohm against %.10g ohm, |delta| %.6g ohm (%.4g bars); Gamma = "
                     "(V - Z0 I)/(V + Z0 I) is licensed at this plane"
                     % (z.real, z.imag, truth, magnitude, bars))
    else:
        bars = magnitude / bar
        state = "FAIL-DISAGREEMENT"
        reason = ("the complex ratio is %+0.9f %+0.9fj ohm; |delta| from %.10g ohm is %.6g ohm "
                  "= %.4g bars, outside the declared bar %.6g ohm: C1 is not satisfied at this "
                  "plane and no Gamma may be formed from this pair (v6:689-692)"
                  % (z.real, z.imag, truth, magnitude, bars, bar))
        agreement = ("the two probes do not return the section impedance of the cross-section "
                     "they sampled: %+0.9f %+0.9fj ohm against %.10g ohm, |delta| %.6g ohm "
                     "(%.4g bars, bar %.6g ohm)" % (z.real, z.imag, truth, magnitude, bars, bar))

    return {
        "state": state,
        "eligible": state == "PASS-AGREEMENT",
        "reason": reason,
        "agreement": agreement,
        "z": z,
        "z_re": z.real,
        "z_im": z.imag,
        "truth": truth,
        "bar": bar,
        "delta": delta,
        "delta_magnitude": magnitude,
        "bars": bars,
        "phase_rad": math.atan2(z.imag, z.real),
        "band": band,
        "pairing": pairing,
        "bar_coverage": BAR_COVERAGE,
        "sigma_complex_rel": SIGMA_COMPLEX_REL,
        "band_fraction": BAND_FRACTION,
    }


def format_report(results, header=None):
    """Render :func:`verdict` dicts as the printed record C1:681-684 asks for.

    On the page for every result: the measured complex ratio, the truth it is
    compared against, the magnitude of the difference and how many bars that is, the
    declared bar with the declarations it is built from, the band and the
    frequencies it spans, the phase, and -- per probe -- the run, the plane, the
    sample count, the step span, the step size and the time origin, so that a reader
    can see the pairing evidence and not just the verdict.  Then the state and the
    two sentences that carry the reason and the agreement.
    """
    lines = []
    if header:
        lines.append(header)
    for r in results:
        lines.append("  V/I %+0.9f %+0.9fj ohm   truth %.10g ohm   |delta| %.6g ohm (%.4g bars)"
                     % (r["z_re"], r["z_im"], r["truth"], r["delta_magnitude"], r["bars"]))
        lines.append("  bar %.9g ohm   (k = %r, sigma %r relative per probe, sqrt(2) for the "
                     "ratio)   phase %+0.9f rad"
                     % (r["bar"], r["bar_coverage"], r["sigma_complex_rel"], r["phase_rad"]))
        band = r["band"]
        lines.append("  band %d bins, k %d..%d, df %.6g MHz, %.6g..%.6g GHz (fraction %r)"
                     % (band["n_bins"], band["k_min"], band["k_max"], band["df_hz"] / 1e6,
                        band["f_min_hz"] / 1e9, band["f_max_hz"] / 1e9, r["band_fraction"]))
        for label in ("v", "i"):
            probe = r["pairing"]["evidence"][label]
            span = probe["step"]
            steps = "steps %d..%d" % span if span is not None else "steps not recorded"
            lines.append("  %s: run %r plane %r samples %d %s dt %r s t0 %r s"
                         % (label, probe["run_id"], probe["plane"], probe["samples"], steps,
                            probe["dt"], probe["t0"]))
        lines.append("  state %s%s" % (r["state"], "" if r["eligible"] else " (not eligible)"))
        lines.append("      %s" % (r["reason"],))
        lines.append("      %s" % (r["agreement"],))
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# reading a capture -- all seven keys, or a refusal that names what is missing
# ---------------------------------------------------------------------------
#: The spellings each required key may arrive under.  The production recorder writes
#: its voltage as ``rec`` (run_pulse.py:1709-1726) and its step size as ``dt``, so those
#: two spellings are accepted; nothing else is aliased, and there is deliberately no
#: alias for the current, because the production capture has none.
_CAPTURE_ALIASES = {
    "rec_v": ("rec_v", "rec"),
    "rec_i": ("rec_i",),
    "step": ("step",),
    "dt": ("dt", "dt_s"),
    "t0": ("t0",),
    "run_id": ("run_id",),
    "plane": ("plane",),
}


def _scalar(value):
    """A numpy scalar as the Python scalar a caller would have written."""
    try:
        return value.item()
    except AttributeError:
        return value


def _shared_or_per_probe(value):
    """A metadata value both probes share (scalar) or each probe carries (2-sequence)."""
    if isinstance(value, str):
        return value, value
    arr = np.asarray(value)
    if arr.ndim == 1 and arr.size == 2 and arr.dtype.kind not in "OSU":
        return _scalar(arr[0]), _scalar(arr[1])
    return _scalar(arr) if arr.ndim == 0 else value, _scalar(arr) if arr.ndim == 0 else value


def _step_grids(value):
    """One step grid both probes share, or two rows, one per probe."""
    arr = np.asarray(value)
    if arr.ndim == 2 and arr.shape[0] == 2:
        return arr[0], arr[1]
    flat = arr.ravel()
    return flat, flat


def _one_series(name, value, path):
    """One probe's series from a capture, refusing the ambiguous."""
    arr = np.asarray(value)
    if arr.ndim > 1:
        raise PairingRefused(
            "%s of capture %s has shape %r: that is several probes, not one. C1 is formed at one "
            "plane from one V probe and one I probe, and co-located treatment of several probes "
            "is not licensed (v6:689-690); select the single column before pairing"
            % (name, path, arr.shape))
    if arr.size == 0:
        raise PairingRefused("%s of capture %s is empty: an empty trace is not a probe (%s)"
                             % (name, path, C1_CITATION))
    return np.asarray(value, dtype=complex).ravel()


def pair_from_capture(path) -> PairRecord:
    """Read a capture file as a :class:`PairRecord`, or refuse it.

    All seven :data:`CAPTURE_SCHEMA` keys are required, and the refusal names the
    ones that are missing.  Nothing is inferred: a capture without a current probe,
    a step index or a time origin is refused, never completed by inventing the
    missing half -- "a plane carrying one field or one probe is not a station
    (Part 1 section 3.1) and may not be used to form Gamma" (v6:677-679), and absent
    C1 there is no Gamma at all, not a coarse one (v6:689-692).

    Metadata keys (``dt``, ``t0``, ``run_id``, ``plane``) may be scalars that both
    probes share or two-element sequences giving each probe its own; ``step`` may be
    one shared grid or two rows.  ``rec_v`` and ``rec_i`` must be one-dimensional
    (or scalar) series -- a two-dimensional ``rec`` is several probes, and which
    station column is meant is not something this reader will guess.

    A file that does not exist raises ``FileNotFoundError``; a file that exists and
    is not a C1 pair raises :class:`PairingRefused`.
    """
    store = np.load(path, allow_pickle=False)
    keys = list(store.files)
    resolved = {}
    missing = []
    for canonical in CAPTURE_SCHEMA:
        for spelling in _CAPTURE_ALIASES[canonical]:
            if spelling in store.files:
                resolved[canonical] = store[spelling]
                break
        else:
            missing.append(canonical)
    if missing:
        raise PairingRefused(
            "capture %s is not a C1 pair: it holds %s, and no %s. A station plane presents V(t) "
            "and I(t) from the same run, on the same step grid, with the same time origin "
            "(prereg_pulse_reflection_v6.md:677-679); the production recorder of "
            "tools/host/pulse-reflection/run_pulse.py records the voltage alone, and this reader "
            "will not manufacture the current or the origin it does not have -- absent C1 there "
            "is no Gamma at all, not a coarse one (v6:689-692)"
            % (path, sorted(str(k) for k in keys), ", ".join(missing)))

    series_v = _one_series("rec_v", resolved["rec_v"], path)
    series_i = _one_series("rec_i", resolved["rec_i"], path)
    if series_v.size != series_i.size:
        raise PairingRefused(
            "capture %s carries %d voltage samples and %d current samples: one step grid means "
            "one length (%s)" % (path, series_v.size, series_i.size, C1_CITATION))
    step_v, step_i = _step_grids(resolved["step"])
    run_v, run_i = _shared_or_per_probe(resolved["run_id"])
    plane_v, plane_i = _shared_or_per_probe(resolved["plane"])
    dt_v, dt_i = _shared_or_per_probe(resolved["dt"])
    t0_v, t0_i = _shared_or_per_probe(resolved["t0"])
    return PairRecord(
        v=ProbeTrace(series_v, step_v, t0_v, dt_v, run_v, plane_v),
        i=ProbeTrace(series_i, step_i, t0_i, dt_i, run_i, plane_i))
