"""Gate C5 -- the settle / record-length criterion, measured and not assumed.

Frozen sources, and what each one actually says
-----------------------------------------------
``docs/prereg/prereg_pulse_reflection_v6.md:750-767`` states C5 in full.  The
requirement (v6:752) is that the analysis window be settled to a *stated
fraction* of its asymptotic value and that the truncation residual be
*estimated and reported* -- "it is never assumed zero".  The acceptance test
(v6:755) asks for three numbers for the record in hand: the settle lengths the
documentation already carries, the window actually available in steps and in
time, and an estimate of the residual with its bar -- and for the pass
condition to be "stated as an explicit comparison".  v6:761 lists what passing
licenses; v6:764-767 lists three things passing does *not* license, including
"using whatever window the run happens to provide", and says that when the
length is not there the claim must be shortened or moved to the CW alternative.

The settle costs in steps are at ``prereg_pulse_reflection_v6.md:571-575``
(inside section 6.6, ROUTE B) and repeat, with the allowed phase residual, in
``SUMMARY.md:114-127``:

    60 GHz  gain 0.5127   6.89 round trips   10 525 steps   tan(T_beta) 2.97 %
    120 GHz gain 0.6839  12.12 round trips   18 506 steps                3.97 %
    200 GHz gain 0.6902  12.42 round trips   18 964 steps                2.08 %
    18 GHz  gain 1.2104  no decay            the length grows without bound

C5:755 attributes those numbers to "Part 1 section 6.2".  They are not there:
section 6.2 ("The derived phase table", v6:468-494) carries the derived phase
table and nothing else, and v6:876 repeats the same pointer.  This module cites
the lines that do carry the numbers and names the pointer as a defect of the
frozen text (:data:`SETTLE_COST_CITATION`); it does not repair either document.

The rule behind that table is not written in v6 at all.  It is transcribed from
``evidence/phase_budget/phase_budget.py:94-113``: with ``spc = 1487.8 / 844`` a
round trip is ``2 * (440 - 7) * spc = 1526.58`` steps; the per-round-trip gain
is the envelope peak one round trip after the first arrival over the
first-arrival peak (frozen arrival predictions, 40-step half window); and the
1 %-settle length is ``ln(0.01) / ln(gain)`` round trips.  The threshold is 1 %
of the first-arrival amplitude and nothing else, so the settle length is a
property of the *envelope*: it is independent of the fit that is later being
validated.

Why this module exists (the R3 repair)
--------------------------------------
``docs/design/c_gate_amendments.md:244`` records C5 as "fails (iii) as written"
and :263-265 states the minimal repair: "the tolerance must be frozen from the
intended claim before the run, per operating point; and the residual must be
computed from an extended-window difference (window versus 2x window), never
from the fit being validated".  So here:

* ``tolerance`` is keyword-only, has no default, and ``None`` is a
  :class:`TypeError` -- a caller cannot inherit a tolerance by omission;
* the residual is :func:`truncation_residual`: an un-normalised
  extended-window difference of the single complex DFT bin sum at the operating
  frequency.  Its signature holds the record, ``dt``, ``f_pulse`` and a window
  length -- no fit, no gain, no estimator constant.

Epistemic state of what this module returns
-------------------------------------------
:func:`verdict` reports what the *record* says: the settle length is measured
from the record's own envelope and the residual from the record's own tail, so
a verdict is VERIFIED-BY-RUN against the record handed in.  :data:`FROZEN_SETTLE`
is FIXED-TESTED against those measurements (``tests/test_c5_settle_window.py``)
and is reported beside them, never silently preferred to them.

Four states, kept apart (``docs/kb/CORE/00_invariants.md`` 9): PASS-SETTLED,
PASS-RESIDUAL, FAIL, INDETERMINATE.  Only the two PASS states are eligible, and
INDETERMINATE is not a pass -- an unmeasurable residual is never read as zero
(invariant 8: silent failure is the default mode).
"""

from __future__ import annotations

import math

import numpy as np

__all__ = [
    "SPC", "ROUND_TRIP_STEPS", "ARRIVAL_STEPS", "HALF_WINDOW", "SETTLE_FRACTION",
    "SETTLE_COST_CITATION", "FROZEN_SETTLE", "STATES",
    "settle_steps", "measure_gain", "truncation_residual", "load_capture",
    "verdict", "format_report",
]

#: Cells per step, ``protocol:166-168`` via ``evidence/phase_budget/phase_budget.py:99``.
SPC = 1487.8 / 844.0

#: Source <-> PEC face, ``phase_budget.py:100``.  1526.5815165876777 steps.
ROUND_TRIP_STEPS = 2.0 * (440 - 7) * SPC

#: Frozen first-arrival predictions in steps, ``phase_budget.py:101``.
ARRIVAL_STEPS = {18: 694.1, 60: 768.2, 120: 874.0, 200: 1015.0}

#: Half window around an arrival peak, ``phase_budget.py:103``.
HALF_WINDOW = 40

#: The stated fraction of C5:752 -- 1 % of the first-arrival amplitude.
SETTLE_FRACTION = 0.01

#: Where the settle costs really are, and where C5 and v6:876 say they are.
SETTLE_COST_CITATION = (
    "settle costs: prereg_pulse_reflection_v6.md:571-575 (section 6.6 ROUTE B) and "
    "SUMMARY.md:114-127; C5 (v6:755) and v6:876 point at 'Part 1 section 6.2', "
    "which carries only the derived phase table (v6:468-494)"
)

#: The frozen table as published (``prereg_pulse_reflection_v6.md:571-575``,
#: ``SUMMARY.md:116-119``).  ``steps`` is ``None`` where no decay means the
#: settle length does not exist.  ``allowed_residual`` is the frozen phase
#: allowance ``tan(T_beta)``, reported for context only: it is NOT a tolerance
#: for :func:`verdict` (docs/design/c_gate_amendments.md:263-265).
FROZEN_SETTLE = {
    18: {"gain": 1.2104, "round_trips": None, "steps": None, "allowed_residual": None},
    60: {"gain": 0.5127, "round_trips": 6.89, "steps": 10525.0, "allowed_residual": 0.0297},
    120: {"gain": 0.6839, "round_trips": 12.12, "steps": 18506.0, "allowed_residual": 0.0397},
    200: {"gain": 0.6902, "round_trips": 12.42, "steps": 18964.0, "allowed_residual": 0.0208},
}

#: The four states, kept apart (``docs/kb/CORE/00_invariants.md`` 9).
STATES = ("PASS-SETTLED", "PASS-RESIDUAL", "FAIL", "INDETERMINATE")


def _as_column(column, name="column"):
    x = np.asarray(column, dtype=float)
    if x.ndim != 1:
        raise ValueError("%s must be one-dimensional, got shape %r" % (name, x.shape))
    if x.size < 2:
        raise ValueError("%s must hold at least 2 steps, got %d" % (name, x.size))
    return x


def settle_steps(gain, fraction=SETTLE_FRACTION, round_trip_steps=ROUND_TRIP_STEPS):
    """Steps a signal needs to decay to ``fraction`` of its first-arrival peak.

    ``ln(fraction) / ln(gain)`` round trips, ``phase_budget.py:107-108``.

    A ``gain`` at or above 1 means the envelope does not decay and the settle
    length does not exist: ``inf`` is returned rather than a large number, which
    is what ``SUMMARY.md:119`` records for 18 GHz ("grows") and what v6:575
    states outright ("18 GHz, gain 1.2104, no decay").
    """
    if gain is None:
        raise TypeError("settle_steps: gain is required, None given")
    g = float(gain)
    f = float(fraction)
    if not math.isfinite(g) or g <= 0.0:
        raise ValueError("settle_steps: gain must be finite and > 0, got %r" % (gain,))
    if not 0.0 < f < 1.0:
        raise ValueError("settle_steps: fraction must lie in (0, 1), got %r" % (fraction,))
    rts = float(round_trip_steps)
    if not (math.isfinite(rts) and rts > 0.0):
        raise ValueError("settle_steps: round_trip_steps must be finite and > 0, got %r"
                         % (round_trip_steps,))
    if g >= 1.0:
        return float("inf")
    return math.log(f) / math.log(g) * rts


def measure_gain(column, cell, half_window=HALF_WINDOW, arrival_steps=None):
    """Envelope peak one round trip after the first arrival / the first peak.

    ``phase_budget.py:104-108`` verbatim: the peak of ``|record|`` inside
    ``+/- half_window`` steps of the frozen predicted arrival, and the same one
    round trip later.  The arrival predictions are geometric
    (``protocol:166-168``); no fitted quantity enters.

    A record too short to see the second window raises: a gain that cannot be
    measured is not reported as 1.
    """
    x = _as_column(column)
    arrivals = ARRIVAL_STEPS if arrival_steps is None else arrival_steps
    cell = int(cell)
    if cell not in arrivals:
        raise ValueError("measure_gain: no frozen arrival for cell %r; known cells are %r"
                         % (cell, sorted(arrivals)))
    if cell not in ARRIVAL_STEPS:
        raise ValueError("measure_gain: cell %r has no round-trip geometry; known cells are %r"
                         % (cell, sorted(ARRIVAL_STEPS)))
    half = int(half_window)
    if half < 1:
        raise ValueError("measure_gain: half_window must be >= 1, got %r" % (half_window,))
    a = np.abs(x)
    t0 = float(arrivals[cell])
    t1 = t0 + ROUND_TRIP_STEPS
    lo0, hi0 = int(round(t0)) - half, int(round(t0)) + half
    lo1, hi1 = int(round(t1)) - half, int(round(t1)) + half
    if lo0 < 0 or hi1 > a.size:
        raise ValueError(
            "measure_gain: cell %d needs %d steps to see the first arrival and one round "
            "trip later; the record holds %d" % (cell, hi1, a.size))
    p0 = float(a[lo0:hi0].max())
    p1 = float(a[lo1:hi1].max())
    if p0 <= 0.0:
        raise ValueError("measure_gain: cell %d has a zero first-arrival peak; no gain to "
                         "measure" % (cell,))
    return p1 / p0


def truncation_residual(column, dt, f_pulse, n_window):
    """Relative truncation residual of the single DFT bin at ``f_pulse``.

    The estimate C5:755 asks for, built the way
    ``docs/design/c_gate_amendments.md:263-265`` demands -- an *extended-window
    difference*, never a fit residual.  With ``Z(W)`` the raw ``W``-point
    rectangular single-bin sum at ``f_pulse``, i.e.
    ``sum_{n < W} x_n exp(-1j 2 pi f_pulse n dt)`` -- the plain window *sum*, no
    division by ``W`` -- and ``N = n_window``::

        residual = |Z(N) - Z(N/2)| / |Z(N)|

    ``Z(N) - Z(N/2)`` is exactly the contribution of the window's *second half*
    to the sum: the numerator is the part of ``|Z(N)|`` that the last ``N/2``
    samples carry.  For an envelope decaying geometrically per round trip the
    earlier half-block is the larger one, so this ratio does not understate the
    movement a further doubling of the window would produce -- it is an estimate
    with a bar (C5:755), not a proof.  A settled window gives ~0; a window that
    stops mid-ringdown gives O(1).

    The normalisation is per-record, never per-window: dividing each window by
    its own length would turn the numerator into a difference of *means*, which
    for a decaying record is dominated by the ``1/W`` collapse of the mean
    itself -- the ratio would then report the signal's decay, not its
    truncation.  (A fully settled synthetic record scored 0.98 under the mean
    form and 1.6e-4 under the sum form.)  The result is relative by construction
    -- it is already divided by ``|Z(N)|`` -- so no caller reads it as an
    amplitude.

    The signature holds the record, the two frozen constants ``dt`` and
    ``f_pulse``, and a window length.  There is no gain, no fitted phase and no
    estimator constant in it (invariant 13; c_gate_amendments.md:263-265).
    """
    x = _as_column(column)
    dt = float(dt)
    f_pulse = float(f_pulse)
    if not (math.isfinite(dt) and dt > 0.0):
        raise ValueError("truncation_residual: dt must be finite and > 0, got %r" % (dt,))
    if not (math.isfinite(f_pulse) and f_pulse > 0.0):
        raise ValueError("truncation_residual: f_pulse must be finite and > 0, got %r"
                         % (f_pulse,))
    if n_window is None:
        raise TypeError("truncation_residual: n_window is required, None given")
    n = int(n_window)
    if n < 8:
        raise ValueError("truncation_residual: n_window must be >= 8 to halve, got %r"
                         % (n_window,))
    if n > x.size:
        raise ValueError("truncation_residual: n_window %d exceeds the record length %d"
                         % (n, x.size))
    n_short = n // 2
    w = 2.0 * math.pi * f_pulse * dt
    k = np.arange(n, dtype=float)
    phase = np.exp(-1j * w * k)
    z_long = complex((x[:n] * phase).sum())
    z_short = complex((x[:n_short] * phase[:n_short]).sum())
    if z_long == 0:
        raise ValueError("truncation_residual: the %d-step bin is exactly zero; the relative "
                         "residual is undefined" % (n,))
    return abs(z_long - z_short) / abs(z_long)


def load_capture(path):
    """Read a pulse-reflection capture ``.npz``, structurally checked.

    Mirrors ``tools/host/pulse-reflection/analyze_offline_referral.py:272-285``:
    ``allow_pickle=False``, ``rec`` as float, ``dt``/``f_pulse``/``nsteps``/
    ``cells`` required, and ``rec.shape == (nsteps, len(cells))``.  Anything
    missing or inconsistent raises -- a short or mis-shaped record is never
    padded or truncated into looking usable (invariant 8).
    """
    with np.load(path, allow_pickle=False) as z:
        missing = [k for k in ("rec", "cells", "dt", "f_pulse", "nsteps") if k not in z.files]
        if missing:
            raise ValueError("load_capture: %s is missing %r" % (path, missing))
        rec = np.asarray(z["rec"], dtype=float)
        cells = [int(c) for c in z["cells"]]
        dt = float(z["dt"])
        f_pulse = float(z["f_pulse"])
        nsteps = int(z["nsteps"])
    if rec.ndim != 2:
        raise ValueError("load_capture: rec must be 2-D (steps, cells), got shape %r"
                         % (rec.shape,))
    if rec.shape != (nsteps, len(cells)):
        raise ValueError("load_capture: rec shape %r != (nsteps, len(cells)) = (%d, %d)"
                         % (rec.shape, nsteps, len(cells)))
    if not (math.isfinite(dt) and dt > 0.0):
        raise ValueError("load_capture: dt must be finite and > 0, got %r" % (dt,))
    if not (math.isfinite(f_pulse) and f_pulse > 0.0):
        raise ValueError("load_capture: f_pulse must be finite and > 0, got %r" % (f_pulse,))
    return {"rec": rec, "cells": cells, "dt": dt, "f_pulse": f_pulse, "nsteps": nsteps}


def verdict(column, cell, *, dt, f_pulse, tolerance, n_window=None,
            fraction=SETTLE_FRACTION, half_window=HALF_WINDOW, arrival_steps=None):
    """C5 for one cell of one record: both branches, printed, explicitly compared.

    The two branches of C5:755, in its own order:

    1. the window is at or beyond the settle length for that operating point
       (``n_window >= settle_steps``), which is the hard, fit-independent
       discrimination;
    2. or the truncation residual is bounded below the tolerance the gate is
       being asked to judge (``truncation_residual(...) <= tolerance``).

    ``tolerance`` is keyword-only and has no default; ``None`` raises.  That is
    the repair at ``docs/design/c_gate_amendments.md:263-265``: the tolerance is
    frozen from the intended claim before the run, per operating point, and
    cannot arrive by omission.

    Returns a dict; the fields C5:755 mandates (settle lengths, window in steps
    *and* time, residual with its bar, the explicit comparison) are all present
    and formatted by :func:`format_report`.  ``state`` is one of :data:`STATES`
    and ``eligible`` is True only for the two PASS states.
    """
    if tolerance is None:
        raise TypeError(
            "verdict: tolerance is required and has no default -- C5's acceptance bar must "
            "be frozen from the intended claim before the run "
            "(docs/design/c_gate_amendments.md:263-265)")
    tol = float(tolerance)
    x = _as_column(column)
    cell = int(cell)
    dt = float(dt)
    f_pulse = float(f_pulse)
    if not (math.isfinite(dt) and dt > 0.0):
        raise ValueError("verdict: dt must be finite and > 0, got %r" % (dt,))
    if not (math.isfinite(f_pulse) and f_pulse > 0.0):
        raise ValueError("verdict: f_pulse must be finite and > 0, got %r" % (f_pulse,))
    n_rec = x.size
    n_win = n_rec if n_window is None else int(n_window)
    if n_win < 8 or n_win > n_rec:
        raise ValueError("verdict: n_window must lie in [8, %d], got %r" % (n_rec, n_window))
    frozen = FROZEN_SETTLE.get(cell)

    gain = None
    gain_error = None
    try:
        gain = measure_gain(x, cell, half_window=half_window, arrival_steps=arrival_steps)
        length = settle_steps(gain, fraction=fraction)
    except ValueError as exc:                      # short record: not measurable
        gain_error = str(exc)
        length = None

    residual = None
    residual_error = None
    try:
        residual = truncation_residual(x, dt, f_pulse, n_win)
    except ValueError as exc:                      # window too short / bin zero
        residual_error = str(exc)

    settled = length is not None and n_win >= length
    within = residual is not None and residual <= tol
    if settled:
        state = "PASS-SETTLED"
        reason = ("window %d steps >= settle length %.1f steps at %.3g of the first-arrival "
                  "amplitude" % (n_win, length, float(fraction)))
    elif within:
        state = "PASS-RESIDUAL"
        reason = ("window %d steps < settle length %s steps, but the truncation residual "
                  "%.6g is below the tolerance %.6g"
                  % (n_win, "n/a" if length is None else "%.1f" % length,
                     residual, tol))
    elif length is None and residual is None:
        state = "INDETERMINATE"
        reason = ("neither branch is measurable -- %s; %s"
                  % (gain_error, residual_error))
    else:
        state = "FAIL"
        parts = []
        if length is None:
            parts.append("settle length not measurable: %s" % (gain_error,))
        elif math.isinf(length):
            parts.append("no decay (gain %.6g >= 1): the settle length does not exist, so the "
                         "window can never reach it" % (gain,))
        else:
            parts.append("window %d steps < settle length %.1f steps (%.3fx too short)"
                         % (n_win, length, length / float(n_win)))
        if residual is None:
            parts.append("truncation residual not measurable: %s" % (residual_error,))
        else:
            parts.append("truncation residual %.6g is not below the tolerance %.6g"
                         % (residual, tol))
        reason = "; ".join(parts)

    return {
        "cell": cell,
        "state": state,
        "eligible": state in ("PASS-SETTLED", "PASS-RESIDUAL"),
        "reason": reason,
        "window_steps": n_win,
        "window_time_s": n_win * dt,
        "record_steps": n_rec,
        "fraction": float(fraction),
        "gain_measured": gain,
        "gain_frozen": None if frozen is None else frozen["gain"],
        "settle_steps_measured": length,
        "settle_steps_frozen": None if frozen is None else frozen["steps"],
        "allowed_residual_frozen": None if frozen is None else frozen["allowed_residual"],
        "round_trip_steps": ROUND_TRIP_STEPS,
        "residual": residual,
        "tolerance": tol,
        "residual_bar": None if residual is None else
                        ("%.6g %s %.6g" % (residual, "<=" if residual <= tol else ">", tol),
                         bool(residual <= tol)),
    }


def format_report(results, header=None):
    """Render :func:`verdict` dicts as the printed table C5:755 asks for.

    Every mandated element is on the page: the settle lengths the documentation
    carries (``10525 / 18506 / 18964``), the window in steps and in time, the
    residual with its bar, and the pass condition as an explicit comparison.
    """
    lines = []
    if header:
        lines.append(header)
    lines.append("%-5s %-11s %-11s %-19s %-19s %-9s %-12s %-11s %-11s %s"
                 % ("cell", "gain(meas)", "gain(frozen)", "settle_meas(steps)",
                    "settle_frozen(steps)", "window", "window(s)", "residual",
                    "tolerance", "state"))
    for r in results:
        def _num(v, fmt):
            return fmt % v if v is not None else "-"
        lines.append("%-5d %-11s %-11s %-19s %-19s %-9d %-12.6g %-11s %-11.6g %s"
                     % (r["cell"],
                        _num(r["gain_measured"], "%.6f"),
                        _num(r["gain_frozen"], "%.6f"),
                        _num(r["settle_steps_measured"], "%.1f"),
                        _num(r["settle_steps_frozen"], "%.0f"),
                        r["window_steps"],
                        r["window_time_s"],
                        _num(r["residual"], "%.6g"),
                        r["tolerance"],
                        r["state"]))
        lines.append("      %s" % (r["reason"],))
    return "\n".join(lines)
