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

Where a reference plane may sit
-------------------------------
:func:`safe_reference_column` and :func:`reference_plane_verdict` carry the
geometric precondition both verdicts above assume.  A wave split is a
decomposition of a *line* field, so a plane may not sit on a lumped element's
mesh column, nor within :data:`MIN_REFERENCE_CLEARANCE_CELLS` of it: the
recorded ``v`` and ``i`` there are the element's node quantities, and both
halves of the split carry its near field.  The numbers behind that constant
are the section 5 pair reckoned again from the stored cut-plane blocks --
``|S21|`` 1.106043 on the load's column against 0.761705 one 0.4 mm cell off
it, ``|b_cut/a_cut|`` 0.318356 against 0.043908.  It is a condition on where
the measurement is taken, so it is answered before the ratio is read and not
instead of reading it: :func:`check_forward_ratio` stays the measured-side
diagnostic.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from emfit.ports import read_touchstone, write_touchstone

__all__ = [
    "PASSIVITY_SLACK",
    "FORWARD_RATIO_SLACK",
    "MIN_REFERENCE_CLEARANCE_CELLS",
    "PASSIVE",
    "NON_PASSIVE",
    "NOT_ASSESSABLE",
    "WITHIN_BOUND",
    "ABOVE_BOUND",
    "PLANE_CLEAR",
    "PLANE_ON_ELEMENT",
    "PassivityVerdict",
    "ForwardRatioVerdict",
    "ReferencePlaneVerdict",
    "OnePortVerdict",
    "check_passivity",
    "forward_ratio_bound",
    "check_forward_ratio",
    "safe_reference_column",
    "reference_plane_verdict",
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

#: How many mesh cells a travelling-wave reference plane must stay clear of a
#: lumped-element node before its wave split is trusted [cells].  The measured
#: support, reckoned from the stored cut-plane blocks of
#: ``evidence/termination/build_A_50ohm_p50_plane.json`` .. ``_p54_plane.json``
#: (one ``z_c``, one identical station block, so only the plane moves): on the
#: load's own column (50) the forward ratio reads ``|S21| = 1.106043`` and
#: ``|b_cut/a_cut| = 0.318356``; one 0.4 mm cell off it (51) the same split
#: reads ``0.761705`` and ``0.043908``, and columns 52 / 53 / 54 read
#: ``0.754948`` / ``0.750565`` / ``0.747464`` (``0.032255`` / ``0.025473`` /
#: ``0.022006``).  One cell is the whole of it: 51..54 agree to two per cent
#: while 50 sits 45 per cent above them.  The evidence bounds this condition
#: from below, so raising it is allowed and lowering it is not.
MIN_REFERENCE_CLEARANCE_CELLS = 1

#: The plane clears every lumped-element node by at least the required cells.
PLANE_CLEAR = "PLANE_CLEAR"
#: The plane sits on a lumped-element node, or within the required clearance of
#: one, so the split taken there is the element's near field and not a wave
#: pair.
PLANE_ON_ELEMENT = "PLANE_ON_ELEMENT"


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


@dataclass(frozen=True)
class ReferencePlaneVerdict:
    """Whether a reference plane clears every lumped-element node, and by how much.

    Attributes:
        column: The column that was checked [cells].
        element_columns: The lumped-element columns [cells], ascending.
        clearance_cells: ``min |column - element|`` over ``element_columns``, or
            ``None`` when there are no elements to clear.
        nearest_element: The element column that clearance was measured to, or
            ``None`` when there are no elements.
        required_cells: The clearance the support condition asks for [cells].
        status: :data:`PLANE_CLEAR` or :data:`PLANE_ON_ELEMENT`.
    """

    column: int
    element_columns: tuple[int, ...]
    clearance_cells: int | None
    nearest_element: int | None
    required_cells: int
    status: str

    @property
    def ok(self) -> bool:
        """True only for :data:`PLANE_CLEAR`.

        Geometry alone.  A clear plane can still carry an inflated ratio for a
        reason this module cannot see (a stale port, a badly conditioned split),
        and a plane on an element is the correct plane when the element is the
        device under test.  This flag answers the geometric question and no
        other; :func:`check_forward_ratio` is what reads the measurement.
        """
        return self.status == PLANE_CLEAR

    def line(self) -> str:
        """One report line naming the plane, the element and the verdict."""
        if self.clearance_cells is None:
            return (f"reference plane: column {self.column} (no lumped-element "
                    f"nodes, required clearance {self.required_cells} cells) "
                    f"-> {self.status}")
        return (f"reference plane: column {self.column} vs element column "
                f"{self.nearest_element} (clearance {self.clearance_cells} "
                f"cells, required {self.required_cells}) -> {self.status}")


def reference_plane_verdict(
        column, element_columns, *,
        clearance_cells: int = MIN_REFERENCE_CLEARANCE_CELLS,
) -> ReferencePlaneVerdict:
    """Check one column against the clearance a travelling-wave plane needs.

    The condition is geometric: ``min |column - e| >= clearance_cells`` over the
    lumped-element columns ``e``.  It exists because the split
    ``a = (v + z_c i) / 2``, ``b = (v - z_c i) / 2`` is a decomposition of a
    *line* field, and on an element's own column the recorded ``v`` and ``i`` are
    the element's node quantities, so both halves carry its near field.  The
    size of the artefact is the pair in :data:`MIN_REFERENCE_CLEARANCE_CELLS`:
    ``|S21| = 1.106043`` and ``|b_cut/a_cut| = 0.318356`` on the load's column
    against ``0.761705`` and ``0.043908`` one 0.4 mm cell downstream.

    This asks *where the plane is*; it does not read the ratio there.  A clear
    plane with an inflated ratio is still a bad measurement, and
    :func:`check_forward_ratio` is what flags that one.

    Args:
        column: The column the plane sits on [cells].
        element_columns: The lumped-element columns [cells].  Any iterable of
            integers; duplicates collapse and order is irrelevant.  Empty means
            there is nothing to clear, so any column is clear.
        clearance_cells: The clearance the condition asks for [cells].  Must be
            an integer of at least one: zero would license the very plane this
            condition exists to refuse.

    Returns:
        A :class:`ReferencePlaneVerdict`.

    Raises:
        ValueError: If ``column`` or an element column is not a non-negative
            integer, or ``clearance_cells`` is not an integer of at least one.
            These are columns, not measurements: a malformed one is a
            programming error, so it is refused rather than marked
            not-assessable.
    """
    col = _column(column, "column")
    required = _cells(clearance_cells, "clearance_cells")
    elements = tuple(sorted({_column(e, "element_columns")
                             for e in element_columns}))
    distance, nearest = _clearance(col, elements)
    status = (PLANE_CLEAR if distance is None or distance >= required
              else PLANE_ON_ELEMENT)
    return ReferencePlaneVerdict(column=col, element_columns=elements,
                                clearance_cells=distance,
                                nearest_element=nearest,
                                required_cells=required, status=status)


def safe_reference_column(
        candidate, element_columns, *,
        clearance_cells: int = MIN_REFERENCE_CLEARANCE_CELLS,
        n_line: int | None = None,
) -> int | None:
    """The nearest column to ``candidate`` that clears every lumped-element node.

    The moving half of :func:`reference_plane_verdict`: the caller has a column
    in mind (the extraction column of a run, the end of a station span) and
    wants the closest column the split may actually be taken on.  Columns are
    tried nearest first and the first one satisfying the clearance wins; a tie
    between ``candidate - d`` and ``candidate + d`` goes to the lower column.
    The two sides are equally clear by the condition, so the bias is a
    tie-break and not physics -- the measurements behind
    :data:`MIN_REFERENCE_CLEARANCE_CELLS` were taken on the downstream side
    only.

    Args:
        candidate: The column the plane would sit on [cells].
        element_columns: The lumped-element columns [cells]; as in
            :func:`reference_plane_verdict`.
        clearance_cells: The clearance the condition asks for [cells].  Must be
            an integer of at least one.
        n_line: The last column of the line [cells], inclusive, or ``None`` for
            no upper bound.  The search is confined to ``[0, n_line]``; a
            candidate outside that range is searched back into it.

    Returns:
        The safe column, or ``None`` when no column in range clears by the
        required number of cells (a line with no room left of any element).

    Raises:
        ValueError: On malformed input, as in
            :func:`reference_plane_verdict`, or when ``n_line`` is a negative
            or non-integer column.
    """
    start = _column(candidate, "candidate")
    required = _cells(clearance_cells, "clearance_cells")
    elements = tuple(sorted({_column(e, "element_columns")
                             for e in element_columns}))
    limit = None if n_line is None else _column(n_line, "n_line")
    if not elements:
        return start if limit is None else min(start, limit)
    # far enough to reach column 0, the far side of every element, and (when the
    # line is bounded) the far end of the line itself
    span = max(start, max(elements) + required) + required + 1
    if limit is not None:
        span = max(span, abs(start - limit)) + 1
    for delta in range(0, span + 1):
        for col in (start - delta, start + delta):
            if col < 0:
                continue
            if limit is not None and col > limit:
                continue
            distance, _ = _clearance(col, elements)
            if distance is not None and distance >= required:
                return col
    return None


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


def _column(value, name: str) -> int:
    """A mesh column index: an integer of at least zero."""
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)):
        raise ValueError(
            f"{name} must be an integer column index, got {value!r}")
    out = int(value)
    if out < 0:
        raise ValueError(f"{name} must be non-negative, got {value!r}")
    return out


def _cells(value, name: str) -> int:
    """A clearance in mesh cells: an integer of at least one."""
    out = _column(value, name)
    if out < 1:
        raise ValueError(f"{name} must be at least one cell, got {value!r}")
    return out


def _clearance(column: int, elements: tuple[int, ...]) -> tuple[int | None, int | None]:
    """``(min |column - e|, nearest e)``, or ``(None, None)`` with no elements."""
    if not elements:
        return None, None
    distance, nearest = min((abs(column - e), e) for e in elements)
    return int(distance), int(nearest)
