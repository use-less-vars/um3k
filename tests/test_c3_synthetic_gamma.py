"""C3 case (i), rebuilt: a synthetic gate for the two-probe wave splitter.

**What this file is.**  ``C3`` case (i) as originally written asked for a
matched termination (``Gamma = 0``), and an estimator hard-wired to return
``(v_plus, v_minus) = (v1, 0)`` -- no separation performed at all --
reproduces ``Gamma = 0`` *exactly* and therefore passes it.  That is ``E3``
in ``docs/handover/erratum_register.md``; ``docs/design/c_gate_amendments.md``
§4 rebuilds the case as two arms in form (b) only, and this file is that
rebuild, made executable.  Two arms, not one:

* **Arm A** -- matched, ``phi = theta = pi/2``.  Truth ``Gamma = 0`` and
  ``v_plus = 1``, both exact.  Retained as a regression check on the
  arithmetic and **explicitly non-evidential** (§4.1): every estimator in
  this family passes it, the null splitter included, which
  ``test_t2_...`` demonstrates rather than asserts in prose.  Arm A is also
  what fixes the grid and exercises the refusal path.
* **Arm B** -- declared mismatch, ``phi = theta - delta`` with
  ``delta = 0.01`` rad.  The truth is declared *by this file* from the closed
  forms in §4.2 (``|Gamma| = tan(delta/2)``, ``|v_plus| = cos(delta/2)``,
  ``arg v_plus = +delta/2``) and is therefore independent of the estimator's
  algebra -- rule R3 (ii) in ``docs/analysis/se_mapping_v1.md`` -- while its
  pass condition *does* vary with the qualified quantity, which is R3 (iii).
  It is the falsifying arm: the null splitter, a constant scale error, a swap
  of the outputs, a dropped imaginary part and a re-fitted ``beta`` all turn
  it red (§4.3, and ``test_t10`` .. ``test_t14`` here).

**Why a synthetic record and not a solver run.**  The gate licenses exactly
one thing (§4.4): *the splitter reproduces a declared 0.5% wave ratio and its
phase to ``1e-6``, given a ``beta`` declared to ``1e-6``, on a synthetic
record with no noise.*  It does **not** license any statement about a
captured record, about ``Z0``, or the reading that a passing ``C3``
demonstrates separation on real data.  Nothing here touches a solver, a
structure or an artefact; the record is built in this file from the
travelling-wave solution at two probes and fed through the shipped primitives
``emfit.ports.DftAccumulator``, ``travelling_waves`` and ``reflection``,
unmodified.

**The grid.**  ``F0 = C0 * beta_hat / 2 pi = C0 / 4`` exactly (``lambda =
4 m``), the probes are ``d = 1 m = lambda / 4`` apart, and the record is
``N = 2000`` samples at ``dt = 500 / (F0 * N)``, i.e. four samples per period
and exactly ``500`` whole cycles.  ``F0 * dt == 0.25`` and ``F0 * dt * N ==
500.0`` are both exact in binary floating point, so the accumulator's own
image term vanishes identically and the only residual on the matched arm is
round-off (measured, not assumed: ``test_t8`` prints it).  ``theta = pi/2``
sits at the maximum of ``|sin theta|``, the best-conditioned point of the
split, and ``sin(theta) == 1.0`` exactly there.

**The bars are declared before the measurement.**  ``bars()`` takes no
arguments on purpose (``test_t0`` checks its signature as well as its
values): a bar a call site can pass in is a bar a call site can widen when
the estimator misses it, which is how a gate stops being a gate.

**One honest limitation, stated here rather than discovered later.**  §4.3's
table records "passes" in the Arm A column for every mutation, and that is
true of the *ratio* only.  Once Arm A carries its declared truth
``|v_plus| = 1`` exactly (§4.1), ``M2`` (a scale error) and ``M3`` (a swap)
turn Arm A's *level* verdict red as well -- ``test_t11`` and ``test_t12``
assert the two sub-verdicts separately instead of asserting the table's
blanket word.  Reddening the matched arm is not a defect in the mutations:
it is what the matched arm is for, and it is why Arm A is worth keeping
even though it can never be evidence.
"""

from __future__ import annotations

import cmath
import functools
import inspect
import math
from typing import NamedTuple

import numpy as np
import pytest

from emfit.ports import DftAccumulator, reflection, travelling_waves

# ---------------------------------------------------------------------------
# The declared grid.  Every constant here is fixed before any measurement and
# is not read from the code under test.
# ---------------------------------------------------------------------------
C0 = 299792458.0                    # m/s
D = 1.0                             # m, probe separation
BETA_HAT = math.pi / 2.0            # rad/m, the beta this test *declares*
THETA = BETA_HAT * D                # rad; == pi/2 to the last bit
DELTA = 0.01                        # rad, the declared mismatch of Arm B
M_CYCLES = 500                      # whole cycles in the record
N_SAMPLES = 2000                    # samples in the record
F0 = C0 * BETA_HAT / (2.0 * math.pi)  # Hz; == C0 / 4.0 exactly
DT = M_CYCLES / (F0 * N_SAMPLES)      # s; F0 * DT == 0.25 exactly
SCALE = 1.01                        # the M2 scale error

MAG_BAR = 1.0e-6                    # absolute, on |v_plus| and on |Gamma|
PHASE_BAR = 1.0e-6                  # rad, on arg v_plus and arg Gamma
RESIDUAL_BAR = 1.0e-9               # Arm A: round-off on this grid


def bars():
    """The three bars this gate is judged against, as declared constants.

    No parameters, and that is the point: a bar a caller can supply is a bar
    a caller can relax when the estimator misses it.  Everything below reads
    the bars through this function, so there is exactly one place they live.
    """
    return MAG_BAR, PHASE_BAR, RESIDUAL_BAR


# ---------------------------------------------------------------------------
# The truth.  Magnitude and phase, `math` only, never the splitter.
# ---------------------------------------------------------------------------
def arm_b_truth(delta=DELTA):
    """§4.2's closed forms for Arm B, as magnitudes and phases.

    For ``v_minus = 0``, ``phi = theta - delta`` and ``theta = pi/2`` exactly
    (so ``sin theta = 1``, ``b - a = 2j``, ``a = -j``, ``b = +j``) the split
    has the closed form

        v_plus  = (1 + exp(+j delta)) / 2 = cos(delta/2) exp(+j delta/2)
        v_minus = (1 - exp(+j delta)) / 2 = sin(delta/2) exp(-j pi/2 + j delta/2)
        Gamma   = v_minus / v_plus       = -j tan(delta/2)

    Written with ``math`` alone and deliberately *not* by calling the
    splitter: this is the reference the estimator is judged against, and
    sharing code with it would be exactly the R3 (i) violation the rebuild
    exists to remove.
    """
    half = delta / 2.0
    return {
        "phi": THETA - delta,
        "vp_mag": math.cos(half),
        "vp_arg": half,
        "vm_mag": math.sin(half),
        "vm_arg": -math.pi / 2.0 + half,
        "g_mag": math.tan(half),
        "g_arg": -math.pi / 2.0,
    }


def arm_b_closed_form(delta=DELTA):
    """The same three quantities as complex numbers, from the delta algebra.

    Used to reproduce §4.2's printed digits and to cross-check the
    magnitude/phase form above; never used as the pass condition itself,
    because it is the same algebra the splitter performs.
    """
    e = cmath.exp(1j * delta)
    return {
        "gamma": (1.0 - e) / (1.0 + e),
        "v_plus": (1.0 + e) / 2.0,
        "v_minus": (1.0 - e) / 2.0,
    }


def _arm_truth():
    b = arm_b_truth()
    return {
        # Arm A (§4.1): truth Gamma = 0 and v_plus = 1, both exact.  The phase
        # of a zero Gamma is undefined, hence g_arg = None.
        "A": dict(g_mag=0.0, g_arg=None, vp_mag=1.0, vp_arg=0.0,
                  ratio_bar=RESIDUAL_BAR),
        # Arm B (§4.2): the falsifying arm.
        "B": dict(g_mag=b["g_mag"], g_arg=b["g_arg"],
                  vp_mag=b["vp_mag"], vp_arg=b["vp_arg"], ratio_bar=MAG_BAR),
        # Cases (ii) and (iii): a backward wave is present, phi = theta, so
        # the split must return v_plus = 1 and Gamma = v_minus exactly.
        "ii": dict(g_mag=1.0, g_arg=0.7, vp_mag=1.0, vp_arg=0.0,
                   ratio_bar=MAG_BAR),
        "iii": dict(g_mag=0.25, g_arg=2.1, vp_mag=1.0, vp_arg=0.0,
                    ratio_bar=MAG_BAR),
    }


ARM_TRUTH = _arm_truth()


# ---------------------------------------------------------------------------
# The path under test: record -> phasors -> split -> Gamma.
# ---------------------------------------------------------------------------
def synthetic_record(v_plus, v_minus, phi, *, f0=F0, dt=DT,
                     n_samples=N_SAMPLES):
    """Two probe records of one tone, on the declared grid.

    The record is the *real* part of the travelling-wave solution at the two
    probes -- what a time-domain solver would hand the accumulator::

        v1(t) = Re{(v_plus + v_minus) exp(+j 2 pi f0 t)}
        v2(t) = Re{(v_plus exp(-j phi) + v_minus exp(+j phi)) exp(+j 2 pi f0 t)}

    ``phi`` is ``beta * d`` **of the record**.  The estimator is told
    ``beta`` separately (``split_phasors``), which is what makes Arm B a test
    of the splitter's declared phase rather than a tautology about the
    record's own.
    """
    n = np.arange(n_samples, dtype=float)
    carrier = np.exp(2j * math.pi * f0 * n * dt)
    v1 = np.real((v_plus + v_minus) * carrier)
    v2 = np.real((v_plus * cmath.exp(-1j * phi)
                  + v_minus * cmath.exp(+1j * phi)) * carrier)
    return np.column_stack([v1, v2])


def measure(record, *, f0=F0, dt=DT):
    """Phasors at ``f0`` from the record, via ``DftAccumulator``.

    ``2 * S / N`` is the phasor: a real tone splits into two conjugate images,
    of which the one at ``f0`` accumulates ``N`` and the one at ``-f0``
    accumulates ``sum_n (-1)**n``, which is zero for an even ``N`` over a
    whole number of cycles on this grid.  No window gain, no detrend, no
    normalisation beyond that: the class documents itself as leaving the
    single-sided factor to the caller, and every consumer here forms ratios
    accumulated the same way.
    """
    acc = DftAccumulator([f0], dt)
    for n, row in enumerate(record):
        acc.add(row, n)
    return (2.0 / acc.n_samples) * np.asarray(acc.spectrum[0], dtype=complex)


def split_phasors(p1, p2, *, beta=BETA_HAT, d=D):
    """Hand two phasors to ``emfit.ports.travelling_waves``; scalars out."""
    v_plus, v_minus = travelling_waves(p1, p2, d, beta)
    return complex(np.ravel(v_plus)[0]), complex(np.ravel(v_minus)[0])


def s11(v_plus, v_minus):
    """``emfit.ports.reflection`` as a scalar."""
    return complex(np.ravel(reflection(v_plus, v_minus))[0])


class Estimate(NamedTuple):
    """One pass of the path: both phasors, both waves, and the ratio."""

    p1: complex
    p2: complex
    v_plus: complex
    v_minus: complex
    gamma: complex


def estimate(v_plus, v_minus, phi, *, beta=BETA_HAT, d=D):
    """The whole path in one call: record -> phasors -> split -> Gamma."""
    p1, p2 = measure(synthetic_record(v_plus, v_minus, phi))
    vp, vm = split_phasors(p1, p2, beta=beta, d=d)
    return Estimate(p1=p1, p2=p2, v_plus=vp, v_minus=vm, gamma=s11(vp, vm))


ARMS = {
    # Arm A: matched, pure forward wave, the estimate told the true phase.
    "A": dict(v_plus=1.0 + 0j, v_minus=0j, phi=THETA),
    # Arm B: declared mismatch of DELTA radians, still a pure forward wave.
    "B": dict(v_plus=1.0 + 0j, v_minus=0j, phi=THETA - DELTA),
    # Case (ii): matched, with a unit backward wave at 0.7 rad.
    "ii": dict(v_plus=1.0 + 0j, v_minus=cmath.exp(0.7j), phi=THETA),
    # Case (iii): matched, with a quarter-amplitude backward wave at 2.1 rad.
    "iii": dict(v_plus=1.0 + 0j, v_minus=0.25 * cmath.exp(2.1j), phi=THETA),
}


@functools.lru_cache(maxsize=None)
def arm(name):
    """The unmutated estimate for one arm; built once per session."""
    spec = ARMS[name]
    return estimate(spec["v_plus"], spec["v_minus"], spec["phi"])


# ---------------------------------------------------------------------------
# Scoring: two independent verdicts per arm, ratio and absolute level.
# ---------------------------------------------------------------------------
def _dphase(a, b):
    """Angle difference ``a - b``, wrapped into ``(-pi, pi]``."""
    return math.remainder(a - b, 2.0 * math.pi)


class Verdict(NamedTuple):
    ratio: str
    level: str
    gamma: complex
    v_plus: complex
    v_minus: complex
    g_mag_err: float
    g_phase_err: float | None
    vp_mag_err: float
    vp_phase_err: float

    def __str__(self):
        if self.g_phase_err is None:
            g_ph = "n/a   "
        else:
            g_ph = f"{self.g_phase_err:+.3e}"
        return (f"ratio {self.ratio:5s} |Gamma|={abs(self.gamma):.6e} "
                f"dmag={self.g_mag_err:+.3e} dph={g_ph} | "
                f"level {self.level:5s} |v_plus|={abs(self.v_plus):.15f} "
                f"dmag={self.vp_mag_err:+.3e} dph={self.vp_phase_err:+.3e}")


def judge(name, v_plus, v_minus):
    """Score ``(v_plus, v_minus)`` against ``ARM_TRUTH[name]``, in two parts.

    ``ratio`` is the reflection coefficient's magnitude and, except on Arm A
    where the truth is ``Gamma = 0`` and the phase is undefined, its phase.
    ``level`` is the *absolute* forward-wave level ``|v_plus|`` and its phase.
    The split is not decoration: a constant scale error is invisible to the
    ratio and only the level arm sees it (§4.3's M2, and
    ``docs/design/GEN13_HANDOFF.md:23``).
    """
    truth = ARM_TRUTH[name]
    bar_mag, bar_phase, _ = bars()
    g = s11(v_plus, v_minus)
    g_mag_err = abs(g) - truth["g_mag"]
    g_phase_err = (None if truth["g_arg"] is None
                   else _dphase(cmath.phase(g), truth["g_arg"]))
    vp_mag_err = abs(v_plus) - truth["vp_mag"]
    vp_phase_err = _dphase(cmath.phase(v_plus), truth["vp_arg"])
    ratio_ok = (abs(g_mag_err) <= truth["ratio_bar"]
                and (g_phase_err is None or abs(g_phase_err) <= bar_phase))
    level_ok = (abs(vp_mag_err) <= bar_mag
                and abs(vp_phase_err) <= bar_phase)
    return Verdict(ratio="green" if ratio_ok else "red",
                   level="green" if level_ok else "red",
                   gamma=g, v_plus=v_plus, v_minus=v_minus,
                   g_mag_err=g_mag_err,
                   g_phase_err=g_phase_err, vp_mag_err=vp_mag_err,
                   vp_phase_err=vp_phase_err)


# ---------------------------------------------------------------------------
# The mutations of §4.3: each is a change to the *estimator*, never to the
# truth.  They take an unmutated Estimate and return (v_plus, v_minus).
# ---------------------------------------------------------------------------
def _m0(est):
    """M0 -- the shipped estimator, unchanged.  The control."""
    return est.v_plus, est.v_minus


def _m1(est):
    """M1 -- hard-wired null splitter ``(v_plus, v_minus) = (v1, 0)``.

    No separation is performed at all.  This is the mutation that passes C3
    case (i) as originally written (E3).
    """
    return est.p1, 0j


def _m2a(est):
    """M2a -- a constant scale error applied to *both* recovered waves.

    ``Gamma`` is a ratio, so it is invariant under this; only the absolute
    level moves.  This is §4.3's M2.
    """
    return SCALE * est.v_plus, SCALE * est.v_minus


def _m2b(est):
    """M2b -- the same scale error on the forward wave only.

    Both the level and (unlike M2a) the ratio move: ``Gamma -> Gamma / c``.
    """
    return SCALE * est.v_plus, est.v_minus


def _m3(est):
    """M3 -- the two outputs swapped, ``v_plus <-> v_minus``."""
    return est.v_minus, est.v_plus


def _m4(est):
    """M4 -- the imaginary part dropped from both recovered waves.

    ``Gamma`` becomes ``Re(v_minus)/Re(v_plus)``, which on Arm B is
    ``tan^2(delta/2)`` with argument ``0``: both its magnitude and its phase
    are wrong, and the phase is wrong by ``pi/2``.
    """
    return complex(est.v_plus.real, 0.0), complex(est.v_minus.real, 0.0)


def _m5(est):
    """M5 -- ``beta`` re-fitted from the record instead of taken as declared.

    ``phi_fit = -arg(v2 / v1)``, ``beta_fit = phi_fit / d``.  An estimator
    that does this is not the object under test: the gate supplies ``theta``
    and a re-fit estimator silently satisfies it for *any* record.  It has to
    be excluded by construction (``test_t14`` asserts that
    ``travelling_waves`` takes ``beta`` as a required argument), and this
    mutation shows what would slip through if it were not.
    """
    phi_fit = -cmath.phase(est.p2 / est.p1)
    return split_phasors(est.p1, est.p2, beta=phi_fit / D)


MUTATIONS = {
    "M0": _m0,
    "M1": _m1,
    "M2a": _m2a,
    "M2b": _m2b,
    "M3": _m3,
    "M4": _m4,
    "M5": _m5,
}


def mutate(name, arm_name):
    """Score mutation ``name`` on ``arm_name``, against the unmutated truth."""
    v_plus, v_minus = MUTATIONS[name](arm(arm_name))
    return judge(arm_name, v_plus, v_minus)


# ---------------------------------------------------------------------------
# T0 - the declarations.  Bars, closed-form truth, grid: all fixed here,
# before anything is measured, and none of them read from the estimator.
# ---------------------------------------------------------------------------
def test_t0_bars_and_the_arm_b_truth_are_declared_before_any_measurement():
    """R3 (i): the reference is not built from anything the estimator owns."""
    sig = inspect.signature(bars)
    assert list(sig.parameters) == [], (
        "bars() must take no arguments, or a call site can widen a bar")
    assert bars() == (1.0e-6, 1.0e-6, 1.0e-9)

    truth = arm_b_truth()
    # §4.2's three printed digits, asserted as literals.
    assert abs(truth["g_mag"] - 5.0000416670833376e-3) <= 1.0e-15
    assert abs(truth["vp_mag"] - 0.9999875000260416) <= 1.0e-15
    assert abs(truth["vm_mag"] - 4.999979166692708e-3) <= 1.0e-15
    assert abs(truth["vp_arg"] - 0.005) <= 1.0e-15

    # ... and the complex delta algebra agrees with the magnitude/phase form.
    cf = arm_b_closed_form()
    assert abs(abs(cf["gamma"]) - truth["g_mag"]) <= 1.0e-15
    assert abs(abs(cf["v_plus"]) - truth["vp_mag"]) <= 1.0e-15
    assert abs(abs(cf["v_minus"]) - truth["vm_mag"]) <= 1.0e-15
    # |Gamma| = tan(delta/2) is bit-identical here; report it rather than
    # depend on it, since one ulp of either side would be a false failure.
    print(f"\n[T0] |Gamma| closed form = {abs(cf['gamma'])!r}, "
          f"tan(delta/2) = {truth['g_mag']!r}, "
          f"bit-identical = {abs(cf['gamma']) == truth['g_mag']}")

    # §4.2's "arg Gamma = -pi/2 exactly".  At theta = pi/2 the coefficient is
    # -j tan(delta/2), so the phase is -pi/2 up to the round-off of the
    # evaluation itself; the printed claim is an evaluated number and this is
    # the number it evaluates to.
    g_arg = cmath.phase(cf["gamma"])
    print(f"[T0] arg Gamma closed form = {g_arg!r}, "
          f"arg + pi/2 = {g_arg + math.pi / 2:.3e} rad")
    assert abs(g_arg + math.pi / 2.0) <= 1.0e-14
    # the delta/2 phase rides on the two waves and cancels in the ratio
    assert abs(cmath.phase(cf["v_plus"]) - DELTA / 2.0) <= 1.0e-15
    # |v_plus| * |Gamma| == |v_minus|
    assert abs(abs(cf["v_plus"]) * abs(cf["gamma"]) - abs(cf["v_minus"])) <= 1.0e-15


# ---------------------------------------------------------------------------
# T1 - Arm A passes.  Nothing more than that: §4.1 says what it is worth.
# ---------------------------------------------------------------------------
def test_t1_arm_a_matched_passes():
    est = arm("A")
    v = judge("A", est.v_plus, est.v_minus)
    print(f"\n[T1] Arm A (matched, phi = theta): {v}")
    assert v.ratio == "green", v
    assert v.level == "green", v
    # the numbers §4.1 declares: Gamma = 0 and v_plus = 1, to round-off
    assert abs(est.gamma) <= RESIDUAL_BAR
    assert abs(abs(est.v_plus) - 1.0) <= RESIDUAL_BAR
    assert abs(cmath.phase(est.v_plus)) <= RESIDUAL_BAR


# ---------------------------------------------------------------------------
# T2 - Arm A is non-evidential, and this is the executable form of E3.
# ---------------------------------------------------------------------------
def test_t2_the_null_splitter_passes_arm_a_so_a_pass_there_is_not_evidence():
    """E3: ``(v1, 0)`` reproduces ``Gamma = 0`` exactly and passes §4.1.

    A case the null splitter passes is a case that certifies nothing, which
    is why Arm A may never be cited as evidence that separation works.  This
    test exists so that the claim is run, not asserted in prose.
    """
    honest = arm("A")
    null = mutate("M1", "A")
    print(f"\n[T2] honest      : {judge('A', honest.v_plus, honest.v_minus)}")
    print(f"[T2] null (v1,0): {null}")
    assert null.ratio == "green"
    assert null.level == "green"
    assert null.gamma == 0.0                       # exactly zero, not small
    assert judge("A", honest.v_plus, honest.v_minus).ratio == "green"
    # both estimators pass, so passing Arm A does not separate them
    assert null.ratio == judge("A", honest.v_plus, honest.v_minus).ratio


# ---------------------------------------------------------------------------
# T3 - Arm B passes, at the declared bars.  The falsifying arm's good case.
# ---------------------------------------------------------------------------
def test_t3_arm_b_declared_mismatch_passes_at_the_declared_bars():
    est = arm("B")
    truth = arm_b_truth()
    mag, phase, _ = bars()
    v = judge("B", est.v_plus, est.v_minus)
    print(f"\n[T3] Arm B (delta = {DELTA} rad): {v}")
    print(f"[T3] v_minus = {est.v_minus!r}  |v_minus| = {abs(est.v_minus)!r} "
          f"(truth {truth['vm_mag']!r}), arg = {cmath.phase(est.v_minus)!r} "
          f"(truth {truth['vm_arg']!r})")
    assert v.ratio == "green", v
    assert v.level == "green", v
    # the two barred quantities of §4.2, spelled out
    assert abs(abs(est.gamma) - truth["g_mag"]) <= mag
    assert abs(_dphase(cmath.phase(est.gamma), truth["g_arg"])) <= phase
    assert abs(abs(est.v_plus) - truth["vp_mag"]) <= mag
    assert abs(_dphase(cmath.phase(est.v_plus), truth["vp_arg"])) <= phase
    # and this is not Arm A in disguise: the ratio is genuinely non-zero
    assert abs(est.gamma) > MAG_BAR


# ---------------------------------------------------------------------------
# T4 - Arm B is falsified by the null splitter.  The point of the rebuild.
# ---------------------------------------------------------------------------
def test_t4_the_null_splitter_fails_arm_b():
    truth = arm_b_truth()
    v = mutate("M1", "B")
    print(f"\n[T4] M1 on Arm B: {v}")
    assert v.ratio == "red", v
    assert v.level == "red", v
    assert v.gamma == 0.0
    # the magnitude error is the whole truth, not a fraction of it
    assert abs(v.g_mag_err + truth["g_mag"]) <= 1.0e-15
    assert abs(v.g_phase_err) >= 1.0 / 4.0          # ~pi/2 away
    # the level error is 1 - cos(delta/2) ~ 1.25e-5, the declared 0.5% ratio
    # seen from the forward wave
    assert abs(v.vp_mag_err - (1.0 - truth["vp_mag"])) <= 1.0e-16


# ---------------------------------------------------------------------------
# T5, T6 - the two cases with a backward wave present.  Separation itself.
# ---------------------------------------------------------------------------
def test_t5_a_unit_backward_wave_at_0_7_rad_is_recovered():
    est = arm("ii")
    v = judge("ii", est.v_plus, est.v_minus)
    mag, phase, _ = bars()
    print(f"\n[T5] case (ii), v_minus = exp(0.7j): {v}")
    assert v.ratio == "green", v
    assert v.level == "green", v
    assert abs(abs(est.gamma) - 1.0) <= mag
    assert abs(_dphase(cmath.phase(est.gamma), 0.7)) <= phase
    assert abs(abs(est.v_plus) - 1.0) <= mag


def test_t6_a_quarter_amplitude_backward_wave_is_recovered_and_the_null_fails_both():
    est = arm("iii")
    v = judge("iii", est.v_plus, est.v_minus)
    mag, phase, _ = bars()
    print(f"\n[T6] case (iii), v_minus = 0.25 exp(2.1j): {v}")
    assert v.ratio == "green", v
    assert v.level == "green", v
    assert abs(abs(est.gamma) - 0.25) <= mag
    assert abs(_dphase(cmath.phase(est.gamma), 2.1)) <= phase
    # the null splitter fails these two as well as Arm B, so the pair of them
    # is what makes the gate about separation rather than about Gamma = 0
    for name in ("ii", "iii"):
        null = mutate("M1", name)
        print(f"[T6] M1 on case ({name}): {null}")
        assert (null.ratio, null.level) == ("red", "red")


# ---------------------------------------------------------------------------
# T7 - the grid is exact, and a pooled number would hide every arm.
# ---------------------------------------------------------------------------
def test_t7_the_grid_is_exact_and_a_pooled_number_would_hide_every_arm():
    assert F0 == C0 / 4.0                     # lambda = 4 m, bit-exact
    assert THETA == math.pi / 2.0
    assert math.sin(THETA) == 1.0             # best-conditioned point
    assert F0 * DT == 0.25                    # four samples per period
    assert F0 * DT * N_SAMPLES == float(M_CYCLES)   # whole cycles
    assert DT == M_CYCLES / (F0 * N_SAMPLES)

    gammas = {name: abs(arm(name).gamma) for name in sorted(ARMS)}
    pooled = sum(gammas.values()) / len(gammas)
    print("\n[T7] per-arm |Gamma|: "
          + ", ".join(f"{k}={v:.6e}" for k, v in gammas.items()))
    print(f"[T7] pooled mean |Gamma| = {pooled:.6e}")
    # A pooled figure cannot stand in for any individual arm: each of them is
    # separated from the pool by far more than the bar it is judged on, which
    # is the prereg's point that a pooled statistic hides the case that fails.
    for name, g in gammas.items():
        assert abs(pooled - g) > MAG_BAR, (name, g, pooled)


# ---------------------------------------------------------------------------
# T8 - the residual of the grid itself, measured and reported.
# ---------------------------------------------------------------------------
def test_t8_the_matched_arm_residual_is_below_the_declared_bar():
    est = arm("A")
    r1 = abs(est.p1 - 1.0)
    r2 = abs(est.p2 - cmath.exp(-1j * THETA))
    r_split_vp = abs(est.v_plus - 1.0)
    r_split_vm = abs(est.v_minus)
    worst = max(r1, r2, r_split_vp, r_split_vm)
    print(f"\n[T8] phasor residuals: |p1-1| = {r1:.3e}, "
          f"|p2-exp(-j theta)| = {r2:.3e}")
    print(f"[T8] split residuals : |v_plus-1| = {r_split_vp:.3e}, "
          f"|v_minus| = {r_split_vm:.3e}")
    print(f"[T8] worst = {worst!r}, bar = {RESIDUAL_BAR!r} "
          f"({worst / N_SAMPLES:.2e} per sample)")
    assert worst <= RESIDUAL_BAR


# ---------------------------------------------------------------------------
# T9 - the refusal path, and why theta = pi/2 is the point it is evaluated at.
# ---------------------------------------------------------------------------
def test_t9_the_splitter_refuses_half_wavelength_probes_and_accepts_theta_pi_2():
    for half_waves in (1, 2):
        with pytest.raises(ValueError, match="half wavelengths"):
            travelling_waves(1.0, 1.0, D, half_waves * math.pi / D)
    with pytest.raises(ValueError, match="half wavelengths"):
        travelling_waves(1.0, 1.0, D, 0.0)
    # theta = pi/2 is admissible, and it is where sin(theta) == 1 exactly, so
    # the split's denominator 2j sin(theta) is at its maximum magnitude
    v_plus, v_minus = split_phasors(1.0 + 0j, cmath.exp(-1j * THETA))
    print(f"\n[T9] sin(theta) = {math.sin(THETA)!r}; split of a pure forward "
          f"record: v_plus = {v_plus!r}, v_minus = {v_minus!r}")
    assert abs(v_plus - 1.0) <= 1.0e-12
    assert abs(v_minus) <= 1.0e-12



# ---------------------------------------------------------------------------
# T10 - M1: the null splitter, scored on both arms.
# ---------------------------------------------------------------------------
def test_t10_m1_a_hard_wired_null_splitter_leaves_arm_a_green_and_turns_arm_b_red():
    a = mutate("M1", "A")
    b = mutate("M1", "B")
    print(f"\n[T10] M1 on Arm A: {a}")
    print(f"[T10] M1 on Arm B: {b}")
    # §4.3's own column, and the reason the rebuild was needed
    assert (a.ratio, a.level) == ("green", "green")
    assert (b.ratio, b.level) == ("red", "red")


# ---------------------------------------------------------------------------
# T11 - M2a / M2b: a constant scale error, and the level arm that alone sees it.
# ---------------------------------------------------------------------------
def test_t11_m2_a_constant_scale_error_is_caught_by_the_absolute_level_arm_only():
    truth = arm_b_truth()
    cf = arm_b_closed_form()
    a2 = mutate("M2a", "A")
    b2 = mutate("M2a", "B")
    print(f"\n[T11] M2a (both waves x{SCALE}) on Arm A: {a2}")
    print(f"[T11] M2a (both waves x{SCALE}) on Arm B: {b2}")
    # the ratio is scale-invariant, so it stays green on both arms ...
    assert (a2.ratio, b2.ratio) == ("green", "green")
    # ... and only the absolute level moves.  This is §4.3's M2 in full.
    assert (a2.level, b2.level) == ("red", "red")
    assert abs(b2.g_mag_err) <= MAG_BAR
    assert abs(abs(b2.v_plus) - SCALE * truth["vp_mag"]) <= 1.0e-12
    assert abs(b2.vp_mag_err - (SCALE - 1.0) * truth["vp_mag"]) <= 1.0e-12

    # M2b: the same scale error on the forward wave only.
    a2b = mutate("M2b", "A")
    b2b = mutate("M2b", "B")
    print(f"[T11] M2b (v_plus only x{SCALE}) on Arm A: {a2b}")
    print(f"[T11] M2b (v_plus only x{SCALE}) on Arm B: {b2b}")
    assert (a2b.ratio, a2b.level) == ("green", "red")
    assert (b2b.ratio, b2b.level) == ("red", "red")
    # Gamma -> Gamma / c, predicted from the closed form and checked
    predicted = abs(cf["gamma"]) / SCALE
    print(f"[T11] M2b |Gamma| = {abs(b2b.gamma)!r}, "
          f"|Gamma_truth|/{SCALE} = {predicted!r}")
    assert abs(abs(b2b.gamma) - predicted) <= 5.0e-15


# ---------------------------------------------------------------------------
# T12 - M3: the outputs swapped.
# ---------------------------------------------------------------------------
def test_t12_m3_swapping_the_outputs_turns_the_ratio_into_its_reciprocal():
    truth = arm_b_truth()
    a = mutate("M3", "A")
    b = mutate("M3", "B")
    print(f"\n[T12] M3 on Arm A: {a}")
    print(f"[T12] M3 on Arm B: {b}")
    # On Arm A, v_plus becomes the grid residual -- small but not zero, so
    # reflection() does not refuse and returns a coefficient of order 1e14.
    # That is worth stating: the refusal path is not what catches a swap.
    assert abs(a.gamma) > 1.0e12
    assert (a.ratio, a.level) == ("red", "red")
    # On Arm B the ratio is the reciprocal of the truth: 1/tan(delta/2).
    predicted = 1.0 / truth["g_mag"]
    print(f"[T12] M3 |Gamma| = {abs(b.gamma)!r}, 1/tan(delta/2) = {predicted!r}")
    assert abs(abs(b.gamma) - predicted) <= 1.0e-9
    assert (b.ratio, b.level) == ("red", "red")


# ---------------------------------------------------------------------------
# T13 - M4: the imaginary part dropped.
# ---------------------------------------------------------------------------
def test_t13_m4_dropping_the_imaginary_part_lands_on_tan_squared_half_delta():
    truth = arm_b_truth()
    a = mutate("M4", "A")
    b = mutate("M4", "B")
    print(f"\n[T13] M4 on Arm A: {a}")
    print(f"[T13] M4 on Arm B: {b}")
    # Arm A cannot see it: both recovered waves are real there already.
    assert (a.ratio, a.level) == ("green", "green")
    # Arm B: Re(v_minus)/Re(v_plus) = sin^2(delta/2) / cos^2(delta/2)
    assert (b.ratio, b.level) == ("red", "red")
    predicted = truth["g_mag"] ** 2
    print(f"[T13] M4 |Gamma| = {abs(b.gamma)!r}, "
          f"tan^2(delta/2) = {predicted!r}, arg = {cmath.phase(b.gamma)!r}")
    assert abs(abs(b.gamma) - predicted) <= 1.0e-12
    # §4.3 states the failure as "arg Gamma = 0 against -pi/2"
    assert abs(cmath.phase(b.gamma)) <= 1.0e-12


# ---------------------------------------------------------------------------
# T14 - M5: beta re-fitted from the record, and the structural exclusion.
# ---------------------------------------------------------------------------
def test_t14_m5_a_re_fitted_beta_turns_arm_b_red_and_is_excluded_by_construction():
    """The gate supplies ``theta``; an estimator that re-fits ``beta`` from
    ``(v1, v2)`` is not the object under test and must be excluded by
    construction, not by tolerance (§4.3's M5 note).  The construction is the
    splitter's signature: ``beta`` is a required argument, so an estimator
    cannot recover it from the record and still call this function.
    """
    sig = inspect.signature(travelling_waves)
    assert [p.name for p in sig.parameters.values()] == ["v1", "v2", "d", "beta"]
    for required in ("d", "beta"):
        assert sig.parameters[required].default is inspect.Parameter.empty, (
            f"{required} must be required: a default would let a caller "
            f"leave the declared geometry or beta to the callee")
    assert not any(p.kind is inspect.Parameter.VAR_KEYWORD
                   for p in sig.parameters.values())

    a = mutate("M5", "A")
    b = mutate("M5", "B")
    print(f"\n[T14] M5 on Arm A: {a}")
    print(f"[T14] M5 on Arm B: {b}")
    assert (a.ratio, a.level) == ("green", "green")
    assert (b.ratio, b.level) == ("red", "red")
    # What a re-fit actually does: it recovers |v_plus| = |v1| = 1 exactly,
    # i.e. it honours the record and ignores the declaration, which is why it
    # would pass a ratio-only test on any record at all.
    assert abs(abs(b.v_plus) - 1.0) <= 1.0e-9
    assert abs(b.v_minus) <= 1.0e-9

    _report()


# ---------------------------------------------------------------------------
# The report: every arm, every mutation, printed once.
# ---------------------------------------------------------------------------
def _report():
    """Print the four sub-verdicts per mutation, and what the gate licenses."""
    print("\n" + "=" * 78)
    print("C3 case (i), rebuilt -- amendments §4.1-4.3, as run")
    print("=" * 78)
    print(f"grid: F0 = {F0!r} Hz (= C0/4), d = {D} m, beta_hat = {BETA_HAT!r} "
          f"rad/m, theta = {THETA!r} rad")
    print(f"      dt = {DT!r} s, N = {N_SAMPLES}, M = {M_CYCLES} cycles, "
          f"delta = {DELTA} rad")
    print(f"bars: |v_plus| and |Gamma| {MAG_BAR:g} abs, phase {PHASE_BAR:g} rad, "
          f"Arm A residual {RESIDUAL_BAR:g}")
    print("-" * 78)
    print(f"{'mut':4s} {'Arm A ratio':12s} {'Arm A level':12s} "
          f"{'Arm B ratio':12s} {'Arm B level':12s}")
    rows = []
    for name in ("M0", "M1", "M2a", "M2b", "M3", "M4", "M5"):
        a = mutate(name, "A")
        b = mutate(name, "B")
        rows.append((name, a, b))
        print(f"{name:4s} {a.ratio:12s} {a.level:12s} "
              f"{b.ratio:12s} {b.level:12s}")
    print("-" * 78)
    print("every mutation must fail Arm B on at least one sub-verdict, and M0")
    print("must not fail it on either; M2a fails only the level arm by design")
    assert [r[0] for r in rows] == ["M0", "M1", "M2a", "M2b", "M3", "M4", "M5"]
    assert all(b.ratio == "red" or b.level == "red"
               for n, a, b in rows if n != "M0")
    assert (rows[0][2].ratio, rows[0][2].level) == ("green", "green")
    by_name = {n: b for n, a, b in rows}
    assert (by_name["M2a"].ratio, by_name["M2a"].level) == ("green", "red")
    print("Arm A is non-evidential (§4.1): M1, M4 and M5 leave it fully green,")
    print("and M2a/M2b/M3 redden it only because it carries |v_plus| = 1.")
    print("Licensed by a pass: the splitter reproduces a declared 0.5% wave")
    print("ratio and its phase to 1e-6, given beta declared to 1e-6, on a")
    print("synthetic record with no noise.  Not licensed: anything about a")
    print("captured record, anything about Z0, or separation on real data.")
    print("=" * 78)

