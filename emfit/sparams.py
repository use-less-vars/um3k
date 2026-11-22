"""The one-port S-parameter contract: passivity on ``|S11|``, the forward ratio as a diagnostic.

What is being contracted
------------------------
A reflection coefficient measured at one plane of a passive line satisfies
``|S11| <= 1``.  That is the whole of the passivity contract here, and it is
one magnitude against one bound: the power reflected cannot exceed the power
incident, so the ratio of their amplitudes cannot exceed one.

It is deliberately **not** the sum of squares
``|S11|^2 + |S21|^2 <= 1``, and sharing a cross-section is not what would
rescue it.  One frame is *necessary* for the sum to mean anything and it is
not *sufficient*: squared, each magnitude carries its estimator's own relative
error doubled, and on a **uniform** line -- nothing reflects, nothing
amplifies -- the measurement alone puts the sum above one.  The numbers:

* ``evidence/termination/build_A_50ohm_v3.json`` is a 50 ohm line closed on a
  50 ohm series termination, so to the wave it is a continuation of itself --
  nothing reflects and nothing amplifies.  It measured
  ``|S11| = 0.29906903095609255`` and ``|S21| = 1.1299418599696962``, sum
  ``1.3662108921887928``.  Expanding the sum as
  ``1 + 2 * 0.129942 + 0.129942**2 + 0.089442`` puts the excess on the two
  magnitudes themselves: ``|S21|`` alone reads 12.99 per cent above the one an
  element that cannot amplify may not exceed.  The run's dispatch row says the
  same in words -- "passivity is violated, and that is impossible for this
  element" (``docs/design/dispatch_log_archive_2026-Q4.md``, row
  ``termination-v3-a-2026-11-02``, item H) -- and adds that the quantity called
  ``s21`` is "not the load's S-parameter" while its magnitude is "UNEXPLAINED
  by code read" (item J), and that the recorded ``|S11|`` is in part a station
  fit whose last station is the load column (item I).  Whatever the split of
  the blame, the excess is the estimators' defect and not power the line
  supplied.  ``build_E_50ohm.json`` is the same shape on a longer line:
  ``0.236123``, ``1.013186``, sum ``1.082300``.
* Neither number needed a frame mismatch to fail the sum, and both are
  residual-sized: ``|S11|``'s two-wave residual is documented at up to 13.8
  per cent (``S11_TWO_WAVE_REL_ERR_MAX``,
  ``evidence/termination/run_build_A.py:2641``) and squaring doubles it, which
  is why the writer's gate had to be widened to
  ``2 * 0.138 = 0.276`` to stop calling physically passive pairs violations
  (``tests/test_passivity_tolerance.py``).  A bound that wide cannot separate
  a violation from the residuals both estimators carry.

So the sum is unsound in one frame, and the frame mismatch below is a second,
independent reason to distrust it rather than the reason.  ``emfit/
studies.py:4599`` asserts the sum "between the station planes", and the
station-span branch (``s21_plane`` blank, ``s21_planes = (station_x[0],
station_x[-1])`` at ``emfit/studies.py:3685``) is the sum's best case, one
frame pair -- and the numbers above are why even that case is not a passivity
test.  Name an extraction plane and the two magnitudes are not even in one
frame: ``s21_planes`` becomes ``(x_port, x_cut)`` and
``s21 = raw_s21 / reference.forward_ratio(x_port, x_cut)``
(``emfit/studies.py:3352``), so the transmission is a port-to-cut transfer
ratio while ``result.gamma`` stays referred to ``z = 0`` of the station fit
(``emfit/studies.py:1452-1454``).  Adding ``|gamma|^2`` at one plane to a
transfer ratio measured between other planes measures nothing physical, and no
step count or mesh refinement can make it valid; ``docs/design/
passivity-resolution-2026-11-09.md`` section 4 writes that verdict out in full
(``DIFFERENT FRAMES whenever ... s21_plane is set``) and section 5 records the
mechanism that produces sums above one there -- a measurement plane sitting on
a load's own column, whose recorded "forward" amplitude carries the element's
near field.

So the contract enforced by this module is the one that survives a change of
frame, and the transmission is demoted to a **diagnostic** with a bound of its
own (:func:`check_forward_ratio`): a forward-wave ratio over a length ``dx`` of
line is at most ``exp(-alpha * dx)``, which is one on a lossless line.  A
diagnostic outside its bound is not a failed contract.  It is a statement
about the measurement -- the plane is on the element, or the split there is
not a split (:func:`emfit.ports.deembed_transmission` notes that a real
``beta`` cannot change a magnitude at all) -- and the caller reads it as such
rather than as a passivity failure.

What this module is not
-----------------------
It is not the study-path assert, which is untouched: narrowing ``emfit/
studies.py:4599`` is the change this module's contract would license, and
``docs/design/passivity-resolution-2026-11-09.md`` section 7 says that is not
to be done on a code reading alone.  It is also not
``emfit/modal.py:746``, which sums its own ``s11`` and its own ``s21`` from one
pair in one frame: that is a check on the pair, not a passivity proof, and its
own ``passive`` docstring writes the reason out -- on a uniform line ``|S21|``
is one and the sum exceeds one whenever ``S11`` is not small (section 4 there
says the same).

Slack, and why it is not an allowance
-------------------------------------
``PASSIVITY_SLACK`` is float64 roundoff on a number that should be one, in the
spirit of ``_BIN_PASSIVITY_SLACK`` at ``emfit/studies.py:1923`` ("how far above
one a bin's passivity may sit before it is a bug and not noise").  It is not a
physical allowance, and a magnitude that needs it to pass is at one.

Files
-----
Every quantity here is a scalar or a 1-D array; nothing runs the solver.
``.s1p`` export delegates to :func:`emfit.ports.write_touchstone`, so a
one-port file and a two-port file carry the same option line and the same
``s[f, out, in]`` convention.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from emfit.ports import read_touchstone, write_touchstone

__all__ = [
    "PASSIVITY_SLACK",
    "FORWARD_RATIO_SLACK",
    "PASSIVE",
    "NON_PASSIVE",
    "NOT_ASSESSABLE",
    "WITHIN_BOUND",
    "ABOVE_BOUND",
    "PassivityVerdict",
    "ForwardRatioVerdict",
    "OnePortVerdict",
    "check_passivity",
    "forward_ratio_bound",
    "check_forward_ratio",
    "assess",
    "write_s1p",
    "read_s1p",
]

#: How far above one ``|S11|`` may sit before it is a real reflection and not
#: float64 roundoff [dimensionless].  Precedent for the size:
#: ``_BIN_PASSIVITY_SLACK = 1e-6`` at ``emfit/studies.py:1923``.  A magnitude
#: that passes only because of this constant is at one.
PASSIVITY_SLACK = 1e-9

#: How far above ``exp(-alpha * dx)`` a forward-wave ratio may sit before the
#: diagnostic flags the measurement rather than the line [dimensionless].
#: Looser than the passivity slack on purpose: this bound is a diagnostic, and
#: the numbers it separates are the ones in section 5 of
#: ``docs/design/passivity-resolution-2026-11-09.md`` (1.106 at a load's own
#: column against 0.761 one column downstream), which are per cent apart.
FORWARD_RATIO_SLACK = 1e-6

#: ``|S11| <= 1`` within the slack.
PASSIVE = "PASSIVE"
#: ``|S11| > 1`` by more than the slack: the reflection is not a passive one.
NON_PASSIVE = "NON_PASSIVE"
#: The magnitude could not be read, so it is neither.  Distinct from both
#: above by construction: a NaN is not a pass, and it is not a failure either.
NOT_ASSESSABLE = "NOT_ASSESSABLE"
#: ``|forward ratio| <= exp(-alpha * dx)`` within the slack.
WITHIN_BOUND = "WITHIN_BOUND"
#: ``|forward ratio| > exp(-alpha * dx)``: the diagnostic points at the
#: measurement, not at the contract.
ABOVE_BOUND = "ABOVE_BOUND"


@dataclass(frozen=True)
class PassivityVerdict:
    """``|S11|`` against the one-port passivity bound, with the reason.

    Attributes:
        s11: The reflection coefficient that was checked, as given.
        magnitude: ``|S11|``, or NaN when it is not a finite number.
        slack: The slack the bound was widened by [dimensionless].
        status: :data:`PASSIVE`, :data:`NON_PASSIVE` or :data:`NOT_ASSESSABLE`.
        reason: Why the magnitude is not assessable, or ``None``.
    """

    s11: complex
    magnitude: float
    slack: float
    status: str
    reason: str | None = None

    @property
    def ok(self) -> bool:
        """True only for :data:`PASSIVE`.

        A not-assessable magnitude is **not** ok: the contract was not met, it
        was not read.  Returning True here would let an unmeasured reflection
        through as a passive one.
        """
        return self.status == PASSIVE

    @property
    def margin(self) -> float:
        """``1 - |S11|``, the room left under the bound (NaN if unreadable).

        Signed: negative is the amount by which the reflection exceeds the
        bound.  The slack is not included, so the number reported is the one a
        reader would compare against 1 by hand.
        """
        if self.status == NOT_ASSESSABLE:
            return float(np.nan)
        return 1.0 - self.magnitude

    def line(self) -> str:
        """One report line naming the quantity, the bound and the verdict."""
        if self.status == NOT_ASSESSABLE:
            return (f"passivity: |S11| = nan (bound |S11| <= 1, slack "
                    f"{self.slack:g}) -> {self.status}: {self.reason}")
        return (f"passivity: |S11| = {self.magnitude:.9g} vs bound 1 (slack "
                f"{self.slack:g}) -> {self.status}")


@dataclass(frozen=True)
class ForwardRatioVerdict:
    """The forward-wave ratio against ``exp(-alpha * dx)``: a diagnostic only.

    Attributes:
        ratio: The ratio that was checked, as given.
        magnitude: ``|ratio|``, or NaN when it is not a finite number.
        distance: The line length the ratio was taken over [m].
        alpha: The attenuation constant used for the bound [1/m].
        bound: ``exp(-alpha * distance)``, the largest magnitude a passive
            stretch of that line can deliver.
        slack: The slack the bound was widened by [dimensionless].
        status: :data:`WITHIN_BOUND`, :data:`ABOVE_BOUND` or
            :data:`NOT_ASSESSABLE`.
        reason: Why the ratio is not assessable, or ``None``.
    """

    ratio: complex
    magnitude: float
    distance: float
    alpha: float
    bound: float
    slack: float
    status: str
    reason: str | None = None

    @property
    def ok(self) -> bool:
        """True only for :data:`WITHIN_BOUND` -- and this is not the contract.

        Nothing in this module vetoes a measurement on this flag.  It answers
        "did the ratio come back at or below what the line can deliver?", which
        on a load-adjacent plane it will not, for the reason in section 5 of
        ``docs/design/passivity-resolution-2026-11-09.md``.
        """
        return self.status == WITHIN_BOUND

    @property
    def excess(self) -> float:
        """``|ratio| - bound``; positive is how far the diagnostic is out."""
        if self.status == NOT_ASSESSABLE:
            return float(np.nan)
        return self.magnitude - self.bound

    def line(self) -> str:
        """One report line naming the quantity, the bound and the verdict."""
        if self.status == NOT_ASSESSABLE:
            return (f"forward ratio: |a+(x2)/a+(x1)| = nan (bound "
                    f"exp(-alpha*dx) = {self.bound:.9g}) -> {self.status}: "
                    f"{self.reason}")
        return (f"forward ratio: |a+(x2)/a+(x1)| = {self.magnitude:.9g} vs "
                f"bound exp(-alpha*dx) = {self.bound:.9g} (alpha "
                f"{self.alpha:.6g} 1/m, dx {self.distance * 1e3:.6g} mm) -> "
                f"{self.status}")


@dataclass(frozen=True)
class OnePortVerdict:
    """Both verdicts for one measurement: the contract, then the diagnostic.

    Attributes:
        passivity: The ``|S11| <= 1`` verdict.  This is the contract.
        forward: The ``exp(-alpha * dx)`` verdict, or ``None`` when no forward
            ratio was supplied -- an unmeasured diagnostic is absent, not
            failed.
    """

    passivity: PassivityVerdict
    forward: ForwardRatioVerdict | None = None

    @property
    def ok(self) -> bool:
        """The contract's verdict, and only that.

        ``forward`` is a diagnostic: a measurement whose reflection is passive
        and whose forward ratio is inflated is a passive one-port whose
        transmission was taken on a bad plane, and this property says so by
        ignoring the second verdict.
        """
        return self.passivity.ok

    def lines(self) -> tuple[str, ...]:
        """The two report lines, passivity first.

        The second line is present even with no ratio, so a caller printing
        ``lines()`` always prints the same number of rows and never has to
        branch on whether the diagnostic exists.
        """
        if self.forward is None:
            second = ("forward ratio: not measured -- diagnostic absent, not "
                      "failed")
        else:
            second = self.forward.line()
        return (self.passivity.line(), second)


def check_passivity(s11, *, slack: float = PASSIVITY_SLACK) -> PassivityVerdict:
    """Check one reflection coefficient against the one-port passivity bound.

    The bound is ``|S11| <= 1``, widened by ``slack`` for roundoff.  It is not
    the sum of squares: see the module docstring for why that sum is a
    passivity test only when both magnitudes share a cross-section pair, and
    ``docs/design/passivity-resolution-2026-11-09.md`` section 4 for the frame
    verdict.

    A non-finite ``s11`` gives :data:`NOT_ASSESSABLE` rather than a pass or a
    failure: an unreadable reflection is not evidence either way.

    Args:
        s11: The complex reflection coefficient, a scalar.
        slack: How far above one the magnitude may sit and still be called
            roundoff [dimensionless].  Must be finite and non-negative.

    Returns:
        A :class:`PassivityVerdict`.
    """
    slack = _slack(slack, "slack")
    value = complex(s11)
    magnitude = float(abs(value))
    if not np.isfinite(magnitude):
        return PassivityVerdict(s11=value, magnitude=float(np.nan), slack=slack,
                                status=NOT_ASSESSABLE,
                                reason="|S11| is not a finite number")
    status = PASSIVE if magnitude <= 1.0 + slack else NON_PASSIVE
    return PassivityVerdict(s11=value, magnitude=magnitude, slack=slack,
                            status=status)


def forward_ratio_bound(distance: float, *, alpha: float = 0.0) -> float:
    """``exp(-alpha * distance)``: the largest forward ratio a passive line delivers.

    ``forward_ratio`` in the study path is ``a+(x2) / a+(x1)`` over the planes
    it is taken between (``emfit/studies.py:1812-1826``, used at ``:3352``).
    Along a line of length ``distance`` with attenuation ``alpha`` [1/m] the
    forward amplitude decays as ``exp(-alpha x)``, so a passive stretch
    delivers at most ``exp(-alpha * distance)``, and exactly ``1`` when there
    is no loss: ``alpha = 0`` is a line with no loss model in it, which is what
    :meth:`emfit.studies.LineReference.from_wave` records when the run cannot
    support one.

    The sign convention is the one :func:`emfit.ports.deembed_transmission`
    uses: with ``beta = beta' - 1j * alpha`` and ``alpha > 0`` the factor it
    multiplies in has magnitude ``exp(+alpha * distance)``, which is exactly
    the attenuation being undone.  The bound here is the attenuation itself.

    Args:
        distance: The line length the ratio was taken over [m].  Must be
            finite and non-negative; a negative distance is a sign error
            between the two planes, not a ratio that can be over one.
        alpha: The attenuation constant [1/m].  Must be finite and
            non-negative, being a magnitude of loss.

    Returns:
        The bound, a float in ``(0, 1]``.
    """
    length = _non_negative(distance, "distance")
    loss = _non_negative(alpha, "alpha")
    return float(np.exp(-loss * length))


def check_forward_ratio(ratio, *, distance: float, alpha: float = 0.0,
                        slack: float = FORWARD_RATIO_SLACK) -> ForwardRatioVerdict:
    """Check a forward-wave ratio against ``exp(-alpha * dx)``: a diagnostic, not a contract.

    A ratio above the bound does not say the device is active.  It says the
    measurement does not look like a forward wave over a passive stretch of
    line, which is what a probe sitting on a load's own column looks like: the
    recorded "forward" amplitude there contains the element's near field, so
    the ratio is inflated by the wave split rather than by any energy the
    device supplied.  Section 5 of
    ``docs/design/passivity-resolution-2026-11-09.md`` measures the size of
    that artefact on the available evidence -- ``|S21| = 1.106`` at the load's
    column against ``0.761`` one column downstream, a 45 per cent drop from one
    0.4 mm mesh column -- and section 6 lists the fourteen banked records that
    carry the inflated sums.

    A non-finite ``ratio`` gives :data:`NOT_ASSESSABLE`, on the same reasoning
    as in :func:`check_passivity`.

    Args:
        ratio: The complex forward-wave ratio, a scalar.
        distance: The line length it was taken over [m].
        alpha: The attenuation constant of that line [1/m].
        slack: How far above the bound the magnitude may sit and still be
            called within it [dimensionless].

    Returns:
        A :class:`ForwardRatioVerdict`.
    """
    slack = _slack(slack, "slack")
    bound = forward_ratio_bound(distance, alpha=alpha)
    value = complex(ratio)
    magnitude = float(abs(value))
    if not np.isfinite(magnitude):
        return ForwardRatioVerdict(
            ratio=value, magnitude=float(np.nan), distance=float(distance),
            alpha=float(alpha), bound=bound, slack=slack,
            status=NOT_ASSESSABLE, reason="|ratio| is not a finite number")
    status = WITHIN_BOUND if magnitude <= bound + slack else ABOVE_BOUND
    return ForwardRatioVerdict(ratio=value, magnitude=magnitude,
                               distance=float(distance), alpha=float(alpha),
                               bound=bound, slack=slack, status=status)


def assess(s11, *, forward_ratio=None, distance: float = 0.0,
           alpha: float = 0.0, slack: float = PASSIVITY_SLACK,
           ratio_slack: float = FORWARD_RATIO_SLACK) -> OnePortVerdict:
    """Both verdicts for one measurement, in one call.

    ``s11`` is checked against the contract (:func:`check_passivity`) and
    ``forward_ratio``, when given, against ``exp(-alpha * dx)``
    (:func:`check_forward_ratio`).  The two are kept apart on purpose: the
    first is what the device must satisfy, the second is a statement about
    where the transmission was measured.  :attr:`OnePortVerdict.ok` follows the
    first alone.

    Args:
        s11: The complex reflection coefficient.
        forward_ratio: The complex forward-wave ratio, or ``None`` when it was
            not measured.
        distance: The line length the ratio was taken over [m]; ignored when
            there is no ratio.
        alpha: The attenuation constant of that line [1/m]; ignored when there
            is no ratio.
        slack: Slack for the passivity bound.
        ratio_slack: Slack for the diagnostic bound.

    Returns:
        A :class:`OnePortVerdict`.
    """
    passivity = check_passivity(s11, slack=slack)
    forward = None if forward_ratio is None else check_forward_ratio(
        forward_ratio, distance=distance, alpha=alpha, slack=ratio_slack)
    return OnePortVerdict(passivity=passivity, forward=forward)


def write_s1p(handle, freqs, s11, *, z0: float = 50.0, fmt: str = "ri") -> None:
    """Write a one-port Touchstone (``.s1p``) file.

    A one-port network is the ``n_ports = 1`` case of
    :func:`emfit.ports.write_touchstone`: the same option line
    (``# HZ S RI R 50``), then one row per frequency, ``S11`` alone.  The
    single-port matrix is shaped ``(n_freqs, 1, 1)`` because that is the shape
    the writer and :func:`emfit.ports.read_touchstone` both take and return,
    so a one-port file reads back through the same reader as a two-port one.

    Args:
        handle: A path or a file object opened for writing.
        freqs: Frequencies in Hz, shape ``(n_freqs,)``.
        s11: Complex ``S11``, shape ``(n_freqs,)``.
        z0: Reference impedance for the option line [ohm].
        fmt: ``"ri"`` (real/imaginary) or ``"ma"`` (magnitude/angle, degrees).

    Raises:
        ValueError: If the frequency and value arrays disagree in length.
    """
    f = np.atleast_1d(np.asarray(freqs, dtype=float)).ravel()
    values = np.asarray(s11, dtype=complex).reshape(-1)
    if values.size != f.size:
        raise ValueError(
            f"{f.size} frequencies but {values.size} values of S11")
    write_touchstone(handle, f, values.reshape(f.size, 1, 1), z0=z0, fmt=fmt)


def read_s1p(handle) -> tuple[np.ndarray, np.ndarray]:
    """Read a one-port Touchstone file written by :func:`write_s1p`.

    Args:
        handle: A path or a file object opened for reading.

    Returns:
        ``(freqs, s11)``, both shape ``(n_freqs,)``; frequencies in Hz, ``s11``
        complex.

    Raises:
        ValueError: If the file holds more than one port.
    """
    freqs, s = read_touchstone(handle)
    if s.shape[1] != 1 or s.shape[2] != 1:
        raise ValueError(
            f"expected a one-port file, got {s.shape[1]} ports")
    return freqs, s[:, 0, 0]


def _slack(value, name: str) -> float:
    """A slack: finite and non-negative, or a programming error."""
    slack = float(value)
    if not np.isfinite(slack) or slack < 0.0:
        raise ValueError(f"{name} must be finite and non-negative, got {value!r}")
    return slack


def _non_negative(value, name: str) -> float:
    """A physical length or attenuation: finite and non-negative."""
    out = float(value)
    if not np.isfinite(out) or out < 0.0:
        raise ValueError(f"{name} must be finite and non-negative, got {value!r}")
    return out
