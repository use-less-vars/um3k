#!/usr/bin/env python3
"""Stage 1 -- does the absorber absorb MORE when it is told to absorb more?

THE RUNGS ARE ``target``, NOT ``n_pml``.  ``n_pml`` BUILDS the mesh
(studies.py:3148-3150: ``nx = n_pml + n_ref + n_line``,
``ny = 2*n_pml + n_strip + n_clean_lo + n_clean_hi``), so a ladder in
``n_pml`` moves the absorber depth, the interior length, the lateral width
and the source-to-PML standoff at once -- and changes the cavity modes, so
the driven transient differs between rungs.  Here the MESH IS FIXED
(``resolved_box()`` -> ``cfg_from_resolved()``, no key touched) and only the
PML's ``target`` changes:

    t1e-2  target 1e-2  ->  0.768 Np/cell
    t1e-4  target 1e-4  ->  1.535 Np/cell   (the production setting)
    t1e-6  target 1e-6  ->  2.303 Np/cell

The realised geometry is recorded per rung and asserted EQUAL across the
three -- that identical mesh is the whole point of the design.

THE HEADLINE is ``|Gamma_PML| = |B|/|A|`` from the two-wave fit of the
station record, with the envelope pair-spread printed beside it (the fit's
own scatter, not a gate).  The de-embedded ``gamma_face`` is carried as a
LABELLED SECONDARY diagnostic only: it is ``gamma_ref*exp(2*(alpha+1j*beta)*L)``
and therefore depends on the fitted alpha, so it is not independent evidence
about the boundary.

THE GATE IS MONOTONICITY ONLY.  Absolute dB is printed as context and never
gated: pml.py's depth table (-52/-63/-79 dB at 20/30/40 cells = 1 lambda0)
is a different grid, and quoting it here -- where one cell is ~1/200 of a
wavelength -- would be a category error.  The question Stage 1 asks is
narrower and answerable: when the layer is told to absorb more, does the
measured reflection FALL?

COST: ~320 s per rung on the host, so the three-rung ladder is ~17 min.  The
box is 871200 cells (440x60x33) and CANNOT be solved in a container -- this
driver is a host tool.  ``--smoke`` (nsteps 60, drive cut at 30) runs the
full real path in seconds to prove the wiring; its record is NOT a result.

Artefacts: ``out/s1_<tag>_energy.csv`` (step,t_s,energy_J; flushed every
step), ``out/s1_<tag>_capture.npz`` (BOTH windows of the station record --
``on_v``, ``tail_v``, the snapped grid ``x``, and the tone),
``out/s1_<tag>_result.json``, ``out/s1_ladder.json``.  Stage-1(c) keys can be
added to those json payloads without touching (a) or (b).

``--from-capture PATH`` re-derives ONE rung's whole report from its
``out/s1_<tag>_capture.npz`` (plus the ``_energy.csv`` sibling, and the
``_planes.npz`` if it is still there) and does NOT solve: the analysis, its
prints, its asserts and the json payload are the SAME code the live rung
runs, so a 320 s number is reproducible without another run.
"""

import argparse
import contextlib
import io
import json
import os
import sys
import tempfile
import time

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from run_s0_pecbox import (  # noqa: E402
    CELL_STEPS_PER_S, PROD1_BOX, PROD1_CELLS, _drive_off_stepper,
    _load_planes, _make_energy_logger, _resolve, _write_json,
    cfg_from_resolved,
    check_production_mesh, expected_shape, resolved_box)

# ---------------------------------------------------------------------------
# the rungs
# ---------------------------------------------------------------------------

#: ``pml.py``'s grading order (PML(grid, thickness_cells=20, order=2, ...)).
PML_ORDER = 2
#: vacuum impedance, ohms -- pml.py's symbol in the sigma_max formula.
ETA0 = 376.730313668

#: Rung key -> the ONLY argument this driver overrides.
TARGETS = (("t1e-2", 1e-2), ("t1e-4", 1e-4), ("t1e-6", 1e-6))
TARGET_BY_TAG = dict(TARGETS)
TAG_BY_TARGET = dict((float(t), tag) for tag, t in TARGETS)

#: The drive-on trace reads U over the DRIVE_WINDOW_STEPS steps ENDING at the
#: drive cut.  Nothing here is an absolute step number: the window is DERIVED
#: from the record's own cutoff -- ``[cutoff - min(DRIVE_WINDOW_STEPS,
#: cutoff), cutoff)`` -- so a short record is only ever asked for the window
#: it can provide.  300 steps IS the full-record reading: cut 2400 ->
#: [2100, 2400).
DRIVE_WINDOW_STEPS = 300
#: The drive-on STATION accumulation opens here and closes at the drive cut:
#: late in the ramp, and 1350 steps long -- the same number of steps the
#: transform window holds, so the two windows are shot with the same exposure.
#: Clamped by the record itself (``_on_window_start``), never assumed.
ON_WINDOW_START = 1050
#: Nominal sub-window width of the three-window classifier.  The EFFECTIVE
#: width is ``min(DRIVE_WIDTH, (hi-lo)//3)`` so the classifier can always be
#: attempted and only the sample count decides N/A.
DRIVE_WIDTH = 100
#: A window-mean slope counts as GROWING above this many of its own sigma.
DRIVE_SIGMA = 3.0
#: Fewest samples the drive-on window must hold for the three-window
#: classifier to mean anything: below this the rung prints N/A and carries
#: None -- never a raise.
MIN_DRIVE_SAMPLES = 200
#: Fewest (positive) samples a log-linear tail fit needs: below this, N/A.
TAIL_MIN_SAMPLES = 3
#: THERE IS NO TONE TOLERANCE, and the reason is worth keeping.
#: The tone a record is ANALYSED at is the tone the SOLVE was DRIVEN at, and
#: both are ONE ``studies.snapped_tone`` call (studies.py:3377) whose result
#: also builds the source waveform ``sin(2*pi*f0*n*dt)`` (studies.py:4021).  So
#: there is no drive-vs-analysis offset for a tolerance to guard: the phasors
#: close by construction, ``f0 * n_acc * dt`` being an integer.
#: ``MS_F_TARGET`` (studies.py:1186, 6.0e9) is only the REQUEST handed to that
#: snapper, which deliberately moves it onto a whole number of cycles: at 1350
#: steps of this grid the accumulator window is a 1.456947 GHz-wide bin, so a
#: 6 GHz request cannot land inside 1% of its own bin (half a bin is 12.1%,
#: and 1% would take ~32782 steps -- nine times this record).  A few percent of
#: request-vs-drive offset is therefore the DESIGN, not a defect: it is printed
#: and independently MEASURED (``tone_report``), never asserted.

#: SMOKE only: a short record is a DIFFERENT DFT tone, so it proves wiring.
SMOKE_NSTEPS = 60
SMOKE_CUT = 30

#: Stated cost, printed before the solve so the operator can plan.
HOST_SECONDS_PER_RUNG = 320.0

OUT_DIR = os.path.join("tools", "host", "pml-validation", "out")

#: The arguments the PML swap must pass through UNTOUCHED.
PASSTHROUGH = ("thickness_cells", "order", "axes", "walls", "cc", "audit")


def np_per_cell(target, thickness_cells, *, order=PML_ORDER):
    """(mean, peak) Neper per cell the layer's own numbers imply.

    ``pml.py``'s grading gives ``sigma_max = -(order+1)*ln|target|/(eta0*d)``
    with ``d = thickness_cells`` cells, so the total attenuation through the
    layer is ``-ln|target|`` whatever the thickness, the mean per cell is
    ``-ln|target|/thickness_cells`` and the wall value is ``order+1`` times
    that mean.
    """
    total = -float(np.log(abs(float(target))))
    mean = total / float(int(thickness_cells))
    return float(mean), float((order + 1) * mean)


# ---------------------------------------------------------------------------
# (a) the drive-on trace: is the driven field still GROWING at the cut?
# ---------------------------------------------------------------------------

def _drive_window(steps, cutoff=None, window=None):
    """[lo, hi) the drive-on trace reads, DERIVED from the record itself.

    ``hi`` is the drive cut; the width is ``min(DRIVE_WINDOW_STEPS, cutoff)``,
    so a record cut at 30 asks for [0, 30) and a full record cut at 2400 asks
    for [2100, 2400) -- the same span the full-record reading always had.
    With no cutoff at all the record's own last step stands in for the cut.
    """
    if window is not None:
        return int(window[0]), int(window[1])
    steps = np.asarray(steps, dtype=float).ravel()
    if cutoff is not None:
        hi = int(cutoff)
    else:
        hi = int(steps[-1]) + 1 if steps.size else 0
    hi = max(hi, 0)
    return max(0, hi - min(int(DRIVE_WINDOW_STEPS), hi)), hi


def _drive_windows(window, width=DRIVE_WIDTH):
    """Three ADJACENT sub-windows ENDING exactly at the drive cut.

    The width adapts to the window (``min(width, max(1, (hi-lo)//3))``), so
    this can never be the thing that raises: on a window too short to hold
    three 100-step sub-windows the sub-windows shrink instead, and the SAMPLE
    COUNT (``MIN_DRIVE_SAMPLES``) decides N/A downstream.
    """
    lo, hi = int(window[0]), int(window[1])
    w = int(min(int(width), max(1, (hi - lo) // 3)))
    return [(hi - (3 - k) * w, hi - (2 - k) * w) for k in range(3)]


def drive_trace(steps, times, energies, *, cutoff=None, window=None,
                width=DRIVE_WIDTH, sigma=DRIVE_SIGMA):
    """Classify the drive-on record GROWING or PLATEAU.

    RULE (stated, because a classifier needs one): take the mean of U over
    each of the three sub-windows ENDING at the drive cut, fit a straight
    line to those three means against step centre, and call the record
    GROWING if that slope exceeds ``sigma`` (3) times the fit's own slope
    standard error, else PLATEAU.  A perfectly flat triple has slope 0 and
    ``se = 0``, which is PLATEAU; a clean exponential ramp has a slope many
    sigma above zero, which is GROWING.

    GRACEFUL DEGRADATION: when the record is too short -- fewer than
    ``MIN_DRIVE_SAMPLES`` samples in the derived window, or an empty
    sub-window -- the verdict is ``"N/A"``, ``slope_per_step`` and
    ``slope_se`` are None and ``reason`` says why.  It NEVER raises: a short
    record is a wiring check, not a reason to break the run.

    Physics: a lossless closed box has no steady state at all, so PLATEAU is
    the signature of something actually absorbing -- this trace sets up the
    reading of the tail, it does not grade the reflection.
    """
    steps = np.asarray(steps, dtype=float).ravel()
    u = np.asarray(energies, dtype=float).ravel()
    lo, hi = _drive_window(steps, cutoff, window)
    bounds = _drive_windows((lo, hi), width)
    effective = int(bounds[0][1] - bounds[0][0])
    n_samples = int(np.count_nonzero((steps >= lo) & (steps < hi)))
    means = []
    for a, b in bounds:
        pick = (steps >= a) & (steps < b)
        means.append(float(np.mean(u[pick])) if np.any(pick) else None)
    rule = ("GROWING iff slope > %g * se(slope) on the three %d-step window"
            " means of [%d, %d); the window is DERIVED as [cutoff -"
            " min(%d, cutoff), cutoff)"
            % (sigma, effective, lo, hi, DRIVE_WINDOW_STEPS))
    out = dict(window=[lo, hi], width=effective,
               bounds=[[int(a), int(b)] for a, b in bounds],
               n_samples=n_samples, min_samples=int(MIN_DRIVE_SAMPLES),
               window_means=means, sigma_k=float(sigma),
               slope_per_step=None, slope_se=None, verdict="N/A",
               reason=None, rule=rule)
    empty = [b for b, m in zip(bounds, means) if m is None]
    if empty or n_samples < int(MIN_DRIVE_SAMPLES):
        out["reason"] = ("record too short: %d samples in [%d, %d), need >="
                         " %d" % (n_samples, lo, hi, MIN_DRIVE_SAMPLES))
        if empty:
            out["reason"] += (" (sub-window [%d, %d) holds no sample)"
                              % empty[0])
        return out
    x = np.array([0.5 * (a + b) for a, b in bounds], dtype=float)
    y = np.array(means, dtype=float)
    slope, intercept = np.polyfit(x, y, 1)
    resid = y - (slope * x + intercept)
    sxx = float(np.sum((x - x.mean()) ** 2))
    dof = max(len(x) - 2, 1)
    se = float(np.sqrt(float(np.sum(resid ** 2)) / dof / sxx)) if sxx else 0.0
    out["slope_per_step"] = float(slope)
    out["slope_se"] = float(slope_se_or(se))
    out["verdict"] = ("GROWING" if float(slope) > float(sigma) * se
                      else "PLATEAU")
    return out


def slope_se_or(se):
    """Keep a zero standard error as a number, never as a truthy None."""
    return 0.0 if se is None else float(se)


# ---------------------------------------------------------------------------
# (b) the tail: how fast is the stored energy falling after the drive is cut?
# ---------------------------------------------------------------------------

def tail_decay(steps, times, energies, *, cutoff):
    """Log-linear decay of U on [cutoff, end) and the power it implies.

    U is fitted as ``ln U = a + b*step`` (b per step).  With the step size
    ``dt`` from the record itself, ``rate = -b/dt`` [1/s] and, because
    ``-dU/dt = rate*U`` for an exponential decay, the absorbed power at the
    cut is ``rate * U(cutoff)`` [W].  Both are printed; neither is a gate.

    GRACEFUL DEGRADATION: a tail shorter than ``TAIL_MIN_SAMPLES`` samples (or
    holding fewer than that many positive energies) yields N/A -- every number
    None, ``reason`` saying why -- and never raises: a short record is a
    wiring check, not a reason to break the run.
    """
    steps = np.asarray(steps, dtype=float).ravel()
    times = np.asarray(times, dtype=float).ravel()
    u = np.asarray(energies, dtype=float).ravel()
    sel = steps >= float(cutoff)
    s, t, uu = steps[sel], times[sel], u[sel]
    ok = uu > 0.0
    n_pos = int(np.sum(ok))
    out = dict(cutoff=int(cutoff), n_samples=int(s.size), n_positive=n_pos,
               min_samples=int(TAIL_MIN_SAMPLES), dt_s=None,
               slope_per_step=None, rate_per_s=None, u_cutoff=None,
               u_end=None, u_ratio=None,
               absorbed_power_at_cutoff_w=None, reason=None,
               formula="rate = -slope_per_step/dt_s;"
                       " P_abs = -dU/dt = rate*U(cutoff)")
    if s.size < int(TAIL_MIN_SAMPLES):
        out["reason"] = ("record too short: %d samples at or after step %d,"
                         " need >= %d"
                         % (int(s.size), int(cutoff), TAIL_MIN_SAMPLES))
        return out
    if n_pos < int(TAIL_MIN_SAMPLES):
        out["reason"] = ("only %d positive energies at or after step %d, need"
                         " >= %d" % (n_pos, int(cutoff), TAIL_MIN_SAMPLES))
        return out
    slope, intercept = np.polyfit(s[ok], np.log(uu[ok]), 1)
    dstep = float(s[-1] - s[0])
    dt_s = float((t[-1] - t[0]) / dstep) if dstep else float("nan")
    rate = -float(slope) / dt_s if dt_s else float("nan")
    u_cutoff, u_end = float(uu[0]), float(uu[-1])
    out.update(dt_s=dt_s, slope_per_step=float(slope),
               rate_per_s=float(rate), u_cutoff=u_cutoff, u_end=u_end,
               u_ratio=float(u_end / u_cutoff) if u_cutoff else float("inf"),
               absorbed_power_at_cutoff_w=float(rate * u_cutoff))
    return out


# ---------------------------------------------------------------------------
# the layer swap: target ONLY, everything else passed through untouched
# ---------------------------------------------------------------------------

def install_layer(S, new_target, record, *, order=PML_ORDER):
    """Replace the module-global ``S.PML`` with a factory that builds the
    layer studies asked for with ``target`` substituted and NOTHING else.

    Mirrors ``run_s0_pecbox.neutralise_emfit_layer``'s hook (studies.py:56
    imports the name, studies.py:3354 calls it) but overrides one keyword
    instead of flattening the layer.  The layer must stay REAL: a flattened
    layer would answer a different question, so ``max|sigma_e| > 0`` is
    asserted here, before the solve.  The passthrough arguments are recorded
    and asserted equal to what studies actually passed -- an override that
    quietly moved a second argument would invalidate the whole ladder.

    Returns the original callable so the caller can restore it in a finally.
    """
    real_pml = S.PML

    def factory(grid, thickness_cells=20, order=2, target=1e-4,
                axes=("x", "y"), cc=None, walls=None, audit=None):
        asked = dict(thickness_cells=int(thickness_cells), order=int(order),
                     target=float(target), axes=tuple(axes),
                     walls=None if walls is None else tuple(walls),
                     cc_is_None=cc is None, audit=audit)
        # ``cc`` is the solver's CellComplex.  It IS forwarded to the factory
        # as the object itself (it is an argument, not a result), but what
        # this record keeps is a summary of it: the object used to be stored
        # here, leaked into the payload at depth 3 (payload -> layer ->
        # forwarded -> cc) and killed the rung inside _write_json's
        # default=float.  ``asked["cc_is_None"]`` beside it is the equality
        # that matters.
        cc_summary = ("None" if cc is None else
                      "%s(n_edges=%s, n_faces=%s)"
                      % (type(cc).__name__, getattr(cc, "n_edges", "?"),
                         getattr(cc, "n_faces", "?")))
        forwarded = dict(thickness_cells=int(thickness_cells),
                         order=int(order), axes=tuple(axes),
                         walls=None if walls is None else tuple(walls),
                         cc=cc_summary, audit=audit)
        layer = real_pml(grid, thickness_cells=forwarded["thickness_cells"],
                         order=forwarded["order"],
                         target=abs(float(new_target)),
                         axes=forwarded["axes"], cc=cc, audit=audit,
                         walls=walls)
        # (1) the override landed, and landed alone.
        got_target = float(getattr(layer, "target", float("nan")))
        assert abs(got_target - abs(float(new_target))) <= 1e-15 * max(
            1.0, abs(float(new_target))), (
            "layer.target %r is not the rung's %r" % (got_target, new_target))
        for key in ("thickness_cells", "order", "axes", "walls", "audit"):
            assert asked[key] == forwarded[key], (
                "passthrough %s changed: %r -> %r"
                % (key, asked[key], forwarded[key]))
        # (2) the layer is REAL -- never flattened.
        sigma_e = getattr(layer, "sigma_e", None)
        sigma_e_max = 0.0 if sigma_e is None or not np.size(sigma_e) else float(
            np.max(np.abs(np.asarray(sigma_e))))
        assert sigma_e_max > 0.0, (
            "the layer carries max|sigma_e| = 0: it is not absorbing anything"
            " (this is NOT Stage 0's closed box)")
        walls_realised = tuple(getattr(layer, "walls", ()))
        assert walls_realised, "the layer damps no wall (%r)" % (walls_realised,)
        mean, peak = np_per_cell(got_target, asked["thickness_cells"],
                                 order=asked["order"])
        d_map = dict(getattr(layer, "d", {}))
        record.update(
            studies_asked=asked, forwarded=forwarded,
            target_requested=abs(float(new_target)),
            realised_target=got_target,
            realised_walls=list(walls_realised),
            realised_axes=list(getattr(layer, "axes", ())),
            d_m=dict((k, float(v)) for k, v in d_map.items()),
            sigma_max=dict((k, float(v))
                           for k, v in getattr(layer, "sigma_max", {}).items()),
            sigma_e_abs_max=sigma_e_max,
            np_per_cell_mean=mean, np_per_cell_peak=peak,
            thickness_cells=asked["thickness_cells"], order=asked["order"])
        print("layer (built by the real factory, target OVERRIDDEN to %r):"
              % record["target_requested"])
        print("  studies asked  thickness_cells %d, order %d, target %r, axes %r,"
              " walls %r, audit %r"
              % (asked["thickness_cells"], asked["order"], asked["target"],
                 asked["axes"], asked["walls"], asked["audit"]))
        print("  forwarded      %s (target is the ONLY change)"
              % ", ".join("%s=%r" % (k, forwarded[k])
                          for k in ("thickness_cells", "order", "axes",
                                    "walls", "audit")))
        print("  realised       target %r, walls %r, axes %r, max|sigma_e| %.6g"
              % (got_target, walls_realised,
                 tuple(getattr(layer, "axes", ())), sigma_e_max))
        print("  sigma_max      %s S/m"
              % ", ".join("%s %.6g" % (k, record["sigma_max"][k])
                          for k in sorted(record["sigma_max"])))
        print("  grading        %d cells at order %d -> mean %.4f, peak %.4f"
              " Np/cell (mean = -ln|target|/cells)"
              % (asked["thickness_cells"], asked["order"], mean, peak))
        sys.stdout.flush()
        return layer

    S.PML = factory
    return real_pml


# ---------------------------------------------------------------------------
# the solve
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# the station capture: V(z) in BOTH windows, inside the documented hook
# ---------------------------------------------------------------------------

def _station_x(cfg):
    """prod1's station grid: n_stations points from x_first to x_last."""
    return np.linspace(float(cfg["x_first"]), float(cfg["x_last"]),
                       int(cfg["n_stations"]))


def _station_cells(cfg, res):
    """studies.py:3372-3374's station cells, RE-DERIVED, not copied."""
    nx = expected_shape(cfg)[0]
    cell = float(cfg["h"]) / float(cfg["n_sub"])
    js = np.floor(_station_x(cfg) / cell + 0.5).astype(int)
    return np.clip(js, int(res["ix_port"]) + 1, nx - 2)


def _station_x_cells(cfg, js):
    """The SNAPPED station grid studies itself dumps: ``js * cell``
    (studies.py:3430, written as ``plane_station_x``).

    Not ``_station_x``: that is the REQUESTED linspace, which snapping moves
    by up to half a cell.  Every fit below is done on this grid, so the fits
    and the record they are proved against share one abscissa.
    """
    cell = float(cfg["h"]) / float(cfg["n_sub"])
    return np.asarray(js, dtype=float) * cell


class StationCapture(object):
    """V(z) on the station line over BOTH windows, in the hook studies runs
    every step (studies.py:2813-2817, called at studies.py:4049-4050).

    The arithmetic is studies.py:4140-4156 transcribed, not re-invented:
    ``pl_ez = stepper.e[cc.off_ez:cc.off_ez+cc.n_ez].reshape(cc.nxn, cc.nyn,
    cc.nz)``, the phasor ``exp(-2j*pi*f0*n*dt)`` on the loop index ``n``
    (= ``stepper.n - 1``), and the station slice ``pl_ez[ix]``.  Only the
    decimation differs: studies dumps the whole (ny+1, nz) block, this sums
    y = j_centre and z < n_sub first -- which is exactly what
    ``plane_voltage()`` does to that dump afterwards -- so the TAIL windows
    must agree station by station (proved after the solve, asserted).

    WHY BOTH WINDOWS: the plane dump covers only [n_open, nsteps) = the
    free-ringing tail, and |B|/|A| read from a free-ringing superposition is
    not a reflection (Stage 0's lossless box read 1.1358 with the drive OFF).
    The reflection only has a meaning in the DRIVEN state, where absorption
    is what creates a steady state -- and the drive-on window is never in the
    dump, so it has to be accumulated here.
    """

    def __init__(self, *, module, js, j_centre, n_sub, nsteps, n_warm,
                 f_target, on_window, tail_window):
        self.S = module
        self.js = np.asarray(js, dtype=int)
        self.j_centre = int(j_centre)
        self.n_sub = int(n_sub)
        self.nsteps = int(nsteps)
        self.n_warm = int(n_warm)
        self.f_target = float(f_target)
        self.on_window = (int(on_window[0]), int(on_window[1]))
        self.tail_window = (int(tail_window[0]), int(tail_window[1]))
        self.f0 = None
        self.dt = None
        self.n_acc = None
        self.on_v = np.zeros(self.js.size, dtype=complex)
        self.tail_v = np.zeros(self.js.size, dtype=complex)
        #: The UNDEMODULATED drive-on series (summed over stations), kept so the
        #: tone can be measured WITHOUT the phasor that removed it -- see
        #: ``tone_report``.  It is ``n_on`` floats, nothing more.
        self.on_real = []
        self.n_on = 0
        self.n_tail = 0

    def _tone(self, stepper):
        """f0 on the FIRST step, from studies' own snapper (studies.py:3376)."""
        self.dt = float(stepper.dt)
        self.f0, _n_warm_resolved, self.n_acc = self.S.snapped_tone(
            self.dt, self.nsteps, self.n_warm, self.f_target)

    def __call__(self, stepper):
        cc = stepper.cc
        if self.f0 is None:
            self._tone(stepper)
        n = int(stepper.n) - 1
        in_on = self.on_window[0] <= n < self.on_window[1]
        in_tail = self.tail_window[0] <= n < self.tail_window[1]
        if not (in_on or in_tail):
            return
        pl_ez = stepper.e[cc.off_ez:cc.off_ez + cc.n_ez].reshape(
            cc.nxn, cc.nyn, cc.nz)
        blk = pl_ez[self.js, self.j_centre, :self.n_sub]
        phase = np.exp(-2.0j * np.pi * self.f0 * n * self.dt)
        v = phase * blk.sum(axis=1)
        if in_on:
            self.on_v = self.on_v + v
            self.on_real.append(float(blk.sum()))
            self.n_on += 1
        else:
            self.tail_v = self.tail_v + v
            self.n_tail += 1


def _planes_from_v(v, x):
    """A minimal planes dict whose ``plane_voltage()`` is exactly *v*."""
    v = np.asarray(v, dtype=complex).ravel()
    return {"plane_Ez": v.reshape(v.size, 1, 1),
            "plane_station_x": np.asarray(x, dtype=float).ravel()}


#: Stage 0's model-free pair spreads, for comparison: a DRIVEN run in a
#: LOSSLESS box (PEC wall), which is why they scatter.
STAGE0_PAIR_VALUES = (0.46720, 0.56997, 0.57141, 0.69245, 0.69354, 0.83296,
                      0.83354)
STAGE0_PAIR_SPREAD = 0.36634


def model_free_pairs(v, x, extrema=None):
    """|G| = (M-m)/(M+m) at each adjacent max/min pair of |V(z)|.

    DE-EMBEDDING-FREE and alpha-free.  ``plane_voltage``'s
    ``abs_gamma_local`` is NOT this quantity -- it carries a factor
    ``exp(2*alpha*z_bar)`` -- so it is not used here.

    With alpha forced to 0, one forward plus one backward wave has |V(z)|
    maxima at |A|+|B| and minima at ||A|-|B||, so (M-m)/(M+m) = |B|/|A| at
    EVERY pair: |G| must be CONSTANT across the span.  The spread across
    pairs is therefore the validity metric for the two-wave picture -- direct
    evidence about whether this record is one forward plus one backward wave
    at all -- not a nuisance number.

    ``extrema`` lets a caller hand in a FILTERED extremum list -- the envelope
    prominence sweep below does -- so this (M-m)/(M+m) arithmetic exists ONCE;
    by default the record's own strict-neighbour extrema are used, unchanged.
    """
    from plane_voltage import local_extrema
    v = np.asarray(v, dtype=complex).ravel()
    x = np.asarray(x, dtype=float).ravel()
    if extrema is None:
        extrema = local_extrema(np.abs(v))
    pairs = []
    for a, b in zip(extrema, extrema[1:]):
        if a["kind"] == b["kind"]:
            continue
        hi, lo = float(max(a["value"], b["value"])), float(
            min(a["value"], b["value"]))
        denom = hi + lo
        i_max = int(a["index"] if a["value"] >= b["value"] else b["index"])
        i_min = int(b["index"] if a["value"] >= b["value"] else a["index"])
        pairs.append(dict(z=float(0.5 * (x[i_max] + x[i_min])),
                          z_max=float(x[i_max]), z_min=float(x[i_min]),
                          max_value=hi, min_value=lo,
                          abs_gamma=float((hi - lo) / denom) if denom else None,
                          definition="(M-m)/(M+m), de-embedding-free"))
    vals = [p["abs_gamma"] for p in pairs if p["abs_gamma"] is not None]
    if vals:
        stats = dict(n_pairs=len(vals), low=float(min(vals)),
                     high=float(max(vals)),
                     spread=float(max(vals) - min(vals)),
                     std=float(np.std(vals)), mean=float(np.mean(vals)))
    else:
        stats = dict(n_pairs=0, low=None, high=None, spread=None, std=None,
                     mean=None)
    return dict(pairs=pairs, stats=stats)


#: The prominence floors the ENVELOPE sweep steps through, as a fraction of
#: mean |V|: 0 is the record's own strict-neighbour extremum set, then 0.1%,
#: 0.3%, 1% and 3%.  A floor is a REPORTING filter, never a gate.
RIPPLE_FLOORS = (0.0, 1.0e-3, 3.0e-3, 1.0e-2, 3.0e-2)

#: The largest ripple-implied |Gamma| the small-reflection relation is QUOTED
#: at.  ``|B|/|A| ~ ripple_pp/2`` is the FIRST-ORDER term of an expansion in
#: the ripple, so the printed number is only as good as the term left out:
#: past ~10% the quadratic is no longer small next to it, and a record with
#: no interior turning point cannot even tell a ripple from a monotone decay
#: between its two end stations.  Above this the bound is VOID, never gated.
SMALL_RIPPLE_GAMMA = 1.0e-1


def _prominence(mag, ext):
    """How far one strict-neighbour extremum clears its neighbours.

    The SMALLER of the two drops to the adjacent STATIONS -- a lower bound on
    the topographic prominence, so a lobe that only just rises off its
    neighbours is exactly the one a prominence floor is meant to drop.  Never
    negative: a plateau neighbour gives 0, which no floor above 0 keeps.
    """
    i, n = int(ext["index"]), int(np.asarray(mag).size)
    if i - 1 < 0 or i + 1 >= n:
        return 0.0
    left, right = float(mag[i - 1]), float(mag[i + 1])
    value = float(ext["value"])
    if ext["kind"] == "max":
        return max(0.0, min(value - left, value - right))
    return max(0.0, min(left - value, right - value))


def _pair_lines(pairs, stats, *, indent="    "):
    """The (M-m)/(M+m) pair list, its trend and its spread, as printed lines.

    ONE printer for the (c)(iii) block and for the envelope sweep's chosen
    floor, so one number can never be formatted two ways.
    """
    out = ["%s  z %10.6f mm   max %.6e @ %10.6f mm   min %.6e @ %10.6f mm"
           "   |G| %.6e"
           % (indent, p["z"] * 1e3, p["max_value"], p["z_max"] * 1e3,
              p["min_value"], p["z_min"] * 1e3, p["abs_gamma"])
           for p in pairs]
    if stats["n_pairs"] >= 2:
        zs = np.asarray([p["z"] for p in pairs], dtype=float)
        gs = np.asarray([p["abs_gamma"] for p in pairs], dtype=float)
        slope = float(np.polyfit(zs, gs, 1)[0])
        out.append("%strend over the span: %.3f -> %.3f mm, |G| %.6e -> %.6e,"
                   " least-squares slope %+.3e per m (%s with z)"
                   % (indent, zs[0] * 1e3, zs[-1] * 1e3, gs[0], gs[-1], slope,
                      "rising" if slope > 0 else "falling"))
    if stats["n_pairs"]:
        out.append("%sSPREAD %.6e  (max %.6e - min %.6e; std %.6e, mean"
                   " %.6e, %d pairs)"
                   % (indent, stats["spread"], stats["high"], stats["low"],
                      stats["std"], stats["mean"], stats["n_pairs"]))
    else:
        out.append("%sSPREAD: no max/min pairs in this record" % indent)
    return out


def envelope_reading(v, x, *, beta=None):
    """The record's |V(x)| envelope: its ripple, the extrema it could hold, and
    the small-reflection bound that ripple implies on |Gamma|.

    WHY THIS EXISTS: the pair detector accepts only STRICT-neighbour extrema
    that are ADJACENT and of OPPOSITE kind, with no prominence floor at all,
    so a ripple thinner than the station grid yields ZERO pairs and an empty
    spread -- which reads as "no answer" when it is in fact a measurement of a
    SMALL ripple.  This turns that silence into numbers: how many wavelengths
    the span covers (hence how many extrema COULD exist), the envelope's
    mean/min/max and peak-to-peak ripple, the extremum count at a sweep of
    prominence floors, and ``|B|/|A| ~ ripple_pp/2`` -- the small-reflection
    relation, an APPROXIMATION, printed as a bound and never gated.

    Never raises: a record whose envelope cannot be read comes back with
    ``reason`` set, every number None, and a printed reason.
    """
    from plane_voltage import local_extrema
    out = dict(n=None, span_m=None, wavelengths=None, mean=None, low=None,
               high=None, ripple=None, ripple_pct=None, sweep=[], floor=None,
               pairs=None, implied_gamma=None, reason=None)
    x = np.asarray(x, dtype=float).ravel()
    mag = np.abs(np.asarray(v, dtype=complex).ravel())
    out["n"] = int(mag.size)
    if mag.size >= 2 and x.size == mag.size:
        out["span_m"] = float(x[-1] - x[0])
    if beta is not None and out["span_m"] is not None:
        out["wavelengths"] = float(beta) * out["span_m"] / (2.0 * np.pi)
    if mag.size:
        out["mean"] = float(np.mean(mag))
        out["low"] = float(np.min(mag))
        out["high"] = float(np.max(mag))
        if out["mean"]:
            out["ripple"] = float((out["high"] - out["low"]) / out["mean"])
            out["ripple_pct"] = 100.0 * out["ripple"]
            out["implied_gamma"] = 0.5 * out["ripple"]
    try:
        extrema = local_extrema(mag)
    except (ValueError, ZeroDivisionError, FloatingPointError) as exc:
        out["reason"] = "the envelope has no extrema to count (%s)" % exc
        return out
    prom = [_prominence(mag, e) for e in extrema]
    mean = out["mean"] or 0.0
    for floor in RIPPLE_FLOORS:
        keep = [e for e, p in zip(extrema, prom) if p >= floor * mean]
        out["sweep"].append(dict(
            floor=float(floor),
            n_max=int(sum(1 for e in keep if e["kind"] == "max")),
            n_min=int(sum(1 for e in keep if e["kind"] == "min")),
            extrema=keep))
    for row in out["sweep"]:
        if row["n_max"] >= 2 and row["n_min"] >= 2:
            # SMALLEST floor that yields 2 maxima and 2 minima: the SAME
            # (M-m)/(M+m) maths the (c)(iii) block uses, on this floor's set.
            mf = model_free_pairs(v, x, extrema=row["extrema"])
            out["floor"] = row["floor"]
            out["pairs"] = dict(pairs=mf["pairs"], stats=mf["stats"])
            break
    return out


def envelope_lines(env):
    """The printed envelope block: the sweep, the chosen pair list, the bound.

    EVERY branch prints something.  A record with no extremum at any floor
    says so in words -- "the envelope ripple is below that" -- instead of an
    ``n/a`` a reader could mistake for a broken detector.
    """
    out = ["(c)(iii-b) ENVELOPE of the SAME drive-on record [DIAGNOSTIC, never"
           " gated] -- what the pair detector above could and could not see:"]
    if env["n"] and env["mean"]:
        out.append("      record: %d stations over %s mm; beta*(x[-1]-x[0])/"
                   "(2*pi) = %s wavelengths -- one maximum and one minimum"
                   " per wavelength, so about %s extrema COULD exist"
                   % (env["n"], _fmt(None if env["span_m"] is None
                                     else env["span_m"] * 1e3, "%.6f"),
                      _fmt(env["wavelengths"], "%.3f"),
                      _fmt(None if env["wavelengths"] is None
                           else 2.0 * env["wavelengths"], "%.0f")))
        out.append("      envelope |V|: mean %.6e, min %.6e, max %.6e;"
                   " peak-to-peak ripple (max-min)/mean = %.4f%%"
                   % (env["mean"], env["low"], env["high"],
                      env["ripple_pct"] or 0.0))
    else:
        out.append("      envelope |V|: n/a -- the record holds no usable"
                   " station")
    if env["reason"] is not None:
        out.append("      NO ENVELOPE: %s" % env["reason"])
    elif env["sweep"]:
        out.append("      prominence sweep -- strict-neighbour extrema kept only"
                   " if they clear the floor (floor as a fraction of mean"
                   " |V|):")
        for row in env["sweep"]:
            out.append("        floor %6.2f%%: %2d maxima, %2d minima"
                       % (100.0 * row["floor"], row["n_max"], row["n_min"]))
        total = max(row["n_max"] + row["n_min"] for row in env["sweep"])
        if env["floor"] is not None:
            out.append("      the SMALLEST floor reaching 2 maxima and 2 minima"
                       " is %.2f%%, so the |G| pair list AT THAT FLOOR is:"
                       % (100.0 * env["floor"]))
            out.extend(_pair_lines(env["pairs"]["pairs"],
                                   env["pairs"]["stats"], indent="      "))
        elif not total:
            if env["ripple"] is not None and env["ripple"] < RIPPLE_FLOORS[1]:
                out.append("      no extremum clears a 0.1% prominence floor,"
                           " so the envelope ripple is below that -- the empty"
                           " SPREAD above IS that measurement, not a missing"
                           " number")
            else:
                out.append("      no station is a strict-neighbour extremum at"
                           " ANY floor, yet the ripple is %.4f%% -- the"
                           " envelope has no interior turning point on this"
                           " grid, so the pair method has nothing to pair"
                           % (env["ripple_pct"] or 0.0))
        else:
            best = max(env["sweep"], key=lambda r: min(r["n_max"], r["n_min"]))
            out.append("      no floor reaches 2 maxima AND 2 minima (best %d"
                       " max / %d min, at %.2f%%), so the pair list stays"
                       " empty -- the record holds less than one max/min pair,"
                       " not a failed detector"
                       % (best["n_max"], best["n_min"], 100.0 * best["floor"]))
    if env["implied_gamma"] is None:
        out.append("      BOUND: n/a -- no envelope to take a ripple from")
    elif env["implied_gamma"] > SMALL_RIPPLE_GAMMA:
        # The relation below is FIRST ORDER in the ripple.  Handed a range
        # this large it returns a number that is not a reflection
        # coefficient: with no interior turning point the range is the decay
        # between the two END stations (which the pair detector never
        # reports), so say what the range IS and quote nothing.
        kept = (max(row["n_max"] + row["n_min"] for row in env["sweep"])
                if env["sweep"] else 0)
        out.append("      BOUND: VOID -- ripple_pp/2 = %.6e, above the %.1e at"
                   " which |B|/|A| ~ ripple_pp/2 is first order in the"
                   " ripple; peak-to-peak range %.4f%% over %d"
                   " strict-neighbour extremum(s):"
                   % (env["implied_gamma"], SMALL_RIPPLE_GAMMA,
                      100.0 * (env["ripple"] or 0.0), kept))
        if kept:
            out.append("        the range is a ripple OUTSIDE the expansion,"
                       " so the |Gamma| it would give (%.6e) is an"
                       " artefact -- none is quoted" % env["implied_gamma"])
        else:
            out.append("        no interior turning point, so that range is"
                       " the DECAY from the first station to the last, not"
                       " a standing-wave ripple -- no |Gamma| is quoted"
                       " from it")
    else:
        out.append("      BOUND (small-reflection approximation |B|/|A| ~"
                   " ripple_pp/2; DIAGNOSTIC, NEVER GATED): implied |Gamma|"
                   " = %.6e from a peak-to-peak ripple of %.6e"
                   % (env["implied_gamma"], env["ripple"] or 0.0))
    return out


def _meter_logger(handle, total, *, every=100, also=None):
    """``frame_callback``: the proved per-step CSV logger PLUS a stdout meter.

    ``also`` is the station capture: one callback drives both, so the CSV and
    V(z) are read off the SAME steps.

    ``_make_energy_logger`` already writes and flushes one row per step;
    this wraps it so the same callback also prints a step meter every
    ``every`` steps -- the operator watches that line during a 320 s rung.
    """
    base = _make_energy_logger(handle)
    started = [time.time()]

    def frame(stepper):
        base(stepper)
        if also is not None:
            also(stepper)
        n = int(stepper.n) - 1
        if n % int(every) == 0:
            elapsed = time.time() - started[0]
            print("  step %5d/%d  t %.6e s  U %.6e  [%.0f s elapsed]"
                  % (n, int(total), float(stepper.time),
                     float(stepper.energy()), elapsed))
            sys.stdout.flush()

    return frame


def _on_window_start(cutoff):
    """Where the drive-on STATION window opens, clamped by the record.

    The full record's reading is ``ON_WINDOW_START`` (1050 for a cut at 2400,
    i.e. 1350 drive-on steps).  A SHORT record cannot honour an absolute step
    number, so the opening never exceeds half of that record's own ramp --
    ``min(ON_WINDOW_START, cutoff // 2)`` -- which leaves 1050 for the full
    record and a proportional window for anything shorter.
    """
    cutoff = max(int(cutoff), 0)
    return max(0, min(int(ON_WINDOW_START), cutoff // 2))


def solve_rung(cfg, *, target, cutoff, js, j_centre, csv_path, planes_path,
               record, smoke=False):
    """One real solve: drive cut at *cutoff*, energy logged every step.

    Returns ``(wave, elapsed, capture)``.  The station capture rides the SAME
    ``frame_callback`` that writes the CSV, so the energy log and BOTH windows
    of V(z) are read off the same steps of one run -- there is no second pass
    and no second tone.
    """
    import emfit.studies as S                     # lazy: needs the kernel

    nsteps = int(cfg["nsteps"])
    cutoff = int(cutoff)
    # The drive-on window opens late in the ramp and closes at the cut; the
    # tail window is the dump's own [cutoff, nsteps) = [n_open, nsteps)
    # (studies.py:4089-4090 skips every step below n_open), and that overlap
    # is what makes the tail half of the capture checkable against the dump.
    on_start = _on_window_start(cutoff)
    capture = StationCapture(
        module=S, js=js, j_centre=int(j_centre), n_sub=int(cfg["n_sub"]),
        nsteps=nsteps, n_warm=int(cfg["n_warm"]),
        f_target=float(S.MS_F_TARGET),
        on_window=(on_start, cutoff), tail_window=(cutoff, nsteps))

    os.makedirs(os.path.dirname(os.path.abspath(csv_path)), exist_ok=True)
    handle = open(csv_path, "w", encoding="utf-8")
    handle.write("step,t_s,energy_J\n")
    real_pml = install_layer(S, target, record)
    real_stepper = S.FITStepper
    previous = os.environ.get(S.BIN_DUMP_ENV)
    os.environ[S.BIN_DUMP_ENV] = planes_path
    cfg = dict(cfg)
    cfg["frame_callback"] = _meter_logger(handle, int(cfg["nsteps"]),
                                         also=capture)
    started = time.time()
    try:
        S.FITStepper = _drive_off_stepper(S, int(cutoff))
        try:
            wave = S.microstrip_wave(**cfg)
        finally:
            S.FITStepper = real_stepper
    finally:
        S.PML = real_pml
        if previous is None:
            os.environ.pop(S.BIN_DUMP_ENV, None)
        else:
            os.environ[S.BIN_DUMP_ENV] = previous
        handle.close()
    elapsed = time.time() - started
    print("solver returned in %.1f s (drive cut at step %d, %d steps, %s)"
          % (elapsed, int(cutoff), int(cfg["nsteps"]),
             "SMOKE -- not a result" if smoke else "full record"))
    print("station capture: f0 %.12e, %d drive-on steps, %d tail steps"
          % (float(capture.f0), int(capture.n_on), int(capture.n_tail)))
    sys.stdout.flush()
    return wave, elapsed, capture


def _read_energy_log(path):
    data = np.loadtxt(path, delimiter=",", skiprows=1, ndmin=2)
    return (data[:, 0].astype(int), data[:, 1].astype(float),
            data[:, 2].astype(float))


def _pair_spread(res):
    """Envelope pair |B|/|A| values and their spread -- the fit's own scatter."""
    env = res.get("envelope") or {}
    vals = [float(p["abs_gamma_local"]) for p in env.get("pairs", [])
            if p.get("abs_gamma_local") is not None]
    if not vals:
        return dict(n_pairs=0, values=[], low=None, high=None, spread=None)
    lo, hi = float(min(vals)), float(max(vals))
    return dict(n_pairs=len(vals), values=vals, low=lo, high=hi,
                spread=float(hi - lo))


def _headline(planes, *, face_x):
    """|Gamma_PML| = |B|/|A| from the two-wave fit of the DRIVE-ON record.

    *planes* is a ``_planes_from_v`` view of the drive-on accumulation, whose
    ``plane_Ez`` already holds one complex number per station -- so the fit
    below runs with ``j_centre=0, n_sub=1`` (one value), which is exactly
    ``plane_voltage``'s sum over a (1, 1) block.

    WHY DRIVE-ON: the dumped planes are the FREE-RINGING tail.  |B|/|A| read
    from a free decay is not a reflection -- Stage 0's lossless box read
    1.1358 with the drive off.  The reflection only means something in the
    driven state, where absorption is what holds the field steady.
    """
    from plane_voltage import gamma_from_planes
    res = gamma_from_planes(planes, j_centre=0, n_sub=1,
                            wall_x=float(face_x))
    amp_a, amp_b = float(res["amp_forward"]), float(res["amp_backward"])
    abs_pml = float(amp_b / amp_a) if amp_a else float("inf")
    span_m = float(face_x) - float(res["z_first"])
    g_ref = complex(res["gamma_ref_re"], res["gamma_ref_im"])
    alpha, beta = float(res["alpha"]), float(res["beta"])
    g_face = g_ref * np.exp(2.0 * complex(alpha, beta) * span_m)
    return dict(
        headline=dict(
            abs_gamma_pml=abs_pml, amp_forward=amp_a, amp_backward=amp_b,
            db=float(20.0 * np.log10(max(abs_pml, 1e-300))),
            definition="|B|/|A| from the two-wave fit of the DRIVE-ON"
                       " station record (the dump holds only the free tail,"
                       " whose |B|/|A| is not a reflection)",
            residual_two_wave=float(res["residual_two_wave"]),
            residual_one_wave=float(res["residual_one_wave"]),
            beta=beta, alpha=alpha,
            alpha_reported=res["alpha_reported"],
            phase_deg_ref=float(res["phase_deg_ref"]),
            n_stations=int(res["n_stations"]),
            z_first=float(res["z_first"]), z_last=float(res["z_last"])),
        # SECONDARY, LABELLED: alpha-dependent, not independent evidence.
        secondary=dict(
            abs_gamma_face=float(abs(g_face)),
            gamma_face_re=float(g_face.real), gamma_face_im=float(g_face.imag),
            phase_deg_face=float(np.degrees(np.angle(g_face))),
            deembed_span_m=span_m, face_x=float(face_x),
            envelope_pairs_plane_voltage=_pair_spread(res),
            note="gamma_face = gamma_ref*exp(2*(alpha+1j*beta)*L) -- depends on"
                 " the fitted alpha, so it is NOT independent evidence about"
                 " the boundary.  Diagnostic only.  ``envelope_pairs_*``"
                 " below is plane_voltage's abs_gamma_local, which carries a"
                 " factor exp(2*alpha*z_bar): NOT the model-free (M-m)/(M+m)"))


# ---------------------------------------------------------------------------
# the analysis of ONE record, in one place: N/A in, N/A out, never a raise
# ---------------------------------------------------------------------------

def _na_envelope(reason):
    """A pair-spread view that carries no numbers."""
    return dict(n_pairs=0, values=[], low=None, high=None, spread=None)


def _na_headline(reason):
    """The headline/secondary pair for a record that is NOT a physics record.

    Every field exists with the same name the real fit uses, so nothing
    downstream needs a special case -- but every NUMBER is None: a record off
    the study's tone is a wiring check, and a wiring check has no result.
    """
    return dict(
        headline=dict(abs_gamma_pml=None, amp_forward=None, amp_backward=None,
                      db=None, residual_two_wave=None,
                      residual_one_wave=None, beta=None, alpha=None,
                      alpha_reported=None, phase_deg_ref=None,
                      n_stations=None, z_first=None, z_last=None,
                      definition="N/A -- " + reason),
        secondary=dict(abs_gamma_face=None, gamma_face_re=None,
                       gamma_face_im=None, phase_deg_face=None,
                       deembed_span_m=None, face_x=None,
                       envelope_pairs_plane_voltage=_na_envelope(reason),
                       note="N/A -- " + reason))


def _na_model_free(reason):
    """The model-free pair view for a record that is NOT a physics record."""
    return dict(pairs=[],
                stats=dict(n_pairs=0, low=None, high=None, spread=None,
                           std=None, mean=None),
                definition="N/A -- " + reason)


def _fits_or_na(on_v, x, *, face_x):
    """The headline and model-free fits, turned into N/A instead of a raise.

    Both underlying fits refuse a record they cannot read -- ``plane_voltage``
    raises ``ValueError("the station voltages are all zero")`` on an all-zero
    plane and ``local_extrema`` raises on an all-zero / non-finite |V|.  A
    record like that is a broken wiring run, not a reason to abort the whole
    report, so the raise is CAUGHT and its message carried as the printed
    reason: the field exists with every number None, exactly as a caller of
    ``_na_headline``/``_na_model_free`` expects.
    """
    try:
        head = _headline(_planes_from_v(on_v, x), face_x=face_x)
    except (ValueError, ZeroDivisionError, FloatingPointError) as exc:
        head = _na_headline("the two-wave fit produced no number (%s)" % exc)
    try:
        mf = model_free_pairs(on_v, x)
    except (ValueError, ZeroDivisionError, FloatingPointError) as exc:
        mf = _na_model_free("the max/min pairs produced no number (%s)" % exc)
    return head, mf


def tone_fft(trace, dt, pad=64):
    """Dominant frequency of the RAW drive-on series.  PRINTED, never gated.

    The station capture removes the tone with ``exp(-2j*pi*f0*n*dt)``, so that
    phasor can only ever confirm itself.  This measures the tone a SECOND way,
    from the undemodulated series: mean removed (the DC bin is not a tone),
    Hann window, zero-padded to at least ``pad`` times the record, and the peak
    picked with a parabolic fit on log|X|.  It is an ESTIMATOR on purpose: the
    padded bin is ``1/(nfft*dt)`` wide and the Hann peak locates it to a few
    percent of a bin, which is enough to separate a percent-level mistuning
    from the estimator's own drift (the selftest proves both directions).

    Returns ``(dict, None)`` or ``(None, reason)`` -- it never raises.
    """
    y = np.asarray([] if trace is None else trace, dtype=float).ravel()
    n = int(y.size)
    if n < 8:
        return None, "needs >= 8 drive-on samples, got %d" % n
    if dt is None or not float(dt) > 0.0:
        return None, "needs the record's dt"
    if not np.all(np.isfinite(y)):
        return None, "the drive-on trace is not finite"
    y = y - float(np.mean(y))
    if not np.any(y):
        return None, "the drive-on trace is all zero"
    nfft = 1 << int(np.ceil(np.log2(max(8, n * int(pad)))))
    spec = np.abs(np.fft.rfft(y * np.hanning(n), n=nfft))
    k = int(np.argmax(spec[1:])) + 1
    if k + 1 >= spec.size:
        return None, "the peak sits on the last FFT bin"
    tiny = np.finfo(float).tiny
    a, b, c = (float(np.log(spec[k + i] + tiny)) for i in (-1, 0, 1))
    den = a - 2.0 * b + c
    frac = (0.5 * (a - c) / den) if den else 0.0
    return dict(f_hz=(k + frac) / (nfft * float(dt)), n=n, nfft=nfft,
                pad=int(pad), win="hann", peak_bin=k), None


def tone_report(f0, f_target, trace=None, dt=None):
    """Everything the TONE block prints: drive, request, exactness, FFT.

    NONE of these numbers is a gate.  ``cycles`` is the identity that makes the
    phasors exact -- ``f_drive * n * dt`` must be a whole number of cycles over
    the accumulation window, which is exactly what ``snapped_tone`` arranges --
    and ``request_offset`` is the signed distance from the REQUEST
    (``MS_F_TARGET``), which the snapper is supposed to move away from.
    """
    f0, f_target = float(f0), float(f_target)
    dt = None if dt is None else float(dt)
    n = 0 if trace is None else int(np.asarray(trace).size)
    fft, why = tone_fft(trace, dt)
    if fft is not None:
        fft["f_ghz"] = fft["f_hz"] / 1e9
        fft["dev"] = (fft["f_hz"] - f0) / f0 if f0 else None
    return dict(
        f_drive=f0, f_drive_ghz=f0 / 1e9,
        f_request=f_target, f_request_ghz=f_target / 1e9,
        request_offset=((f0 - f_target) / abs(f_target) if f_target else None),
        n=n, dt=dt,
        cycles=(f0 * n * dt) if (n and dt) else None,
        bin_hz=(1.0 / (n * dt)) if (n and dt) else None,
        fft=fft, fft_reason=why)


def tone_lines(tn):
    """The TONE block of the rung print, as a list of lines.

    PRINTED, never gated.  Split out of ``run_rung`` so the selftest can prove
    the block FORMATS even when every optional field of the report is None (a
    bare ``%.6f`` on a None would abort a rung in the middle of its output).
    """
    out = ["TONE  f_drive %.9f GHz -- the tone the SOLVE was driven at"
           " (studies.py:4021) and the tone these phasors use (studies.py:3377):"
           " ONE snapped_tone call, so no drive-vs-analysis offset exists"
           % tn["f_drive_ghz"]]
    if tn["cycles"] is None:
        out.append("      exactness: n/a (no drive-on trace and/or no dt)")
    else:
        out.append("      exactness: f_drive * %d steps * %.6e s = %.6f cycles"
                   " -- an INTEGER, which is what snapping is FOR"
                   % (tn["n"], tn["dt"], tn["cycles"]))
    if tn["request_offset"] is None:
        out.append("      REQUEST: n/a (no target)")
    elif tn["bin_hz"] is None:
        out.append("      REQUEST %.9f GHz is %+.3f%% away; EXPECTED and not"
                   " gated (bin width n/a: no drive-on trace)"
                   % (tn["f_request_ghz"], 100.0 * tn["request_offset"]))
    else:
        out.append("      REQUEST %.9f GHz (S.MS_F_TARGET) is %+.3f%% away;"
                   " EXPECTED and not gated -- %.6f GHz is the bin a %.6f GHz"
                   " request snaps to at %d steps"
                   % (tn["f_request_ghz"], 100.0 * tn["request_offset"],
                      tn["bin_hz"] / 1e9, tn["f_request_ghz"], tn["n"]))
    if tn["fft"] is None:
        out.append("      FFT of the RAW drive-on trace: n/a -- %s"
                   % tn["fft_reason"])
    else:
        out.append("      FFT of the RAW drive-on trace (%d samples, %s,"
                   " zero-padded to %d): %.6f GHz, %+.4f%% from the drive"
                   "  [estimator, never gated]"
                   % (tn["fft"]["n"], tn["fft"]["win"], tn["fft"]["nfft"],
                      tn["fft"]["f_ghz"], 100.0 * tn["fft"]["dev"]))
    return out


def analyse_rung(*, steps, times, energies, cutoff, x, on_v, f0, f_target,
                 smoke=False, face_x=None, window=None, width=DRIVE_WIDTH,
                 trace=None, dt=None):
    """The WHOLE Stage 1 analysis of ONE record: tone report, (a), (b), (c).

    Nothing in this signature is an absolute step number and nothing below
    can raise on a record that is merely SHORT: the drive-on window is derived
    from *cutoff*, the tail asks only for [cutoff, end), and both degrade to
    N/A with a printed reason.

    A record that is not on the study's tone (today only --smoke) is still
    ANALYSED: ``wiring_only`` is true and ``caption`` says so, but every fit
    below still runs and still prints its number.  The numbers of such a record
    prove the CODE runs, they are not physics.  A
    number is None only when a fit genuinely cannot produce one (an all-zero
    or non-finite record), and then ``definition``/``reason`` name the fit and
    its error -- this function never raises.

    Returns ``dict(drive, tail, wiring_only, reason, caption, f0, f0_ghz,
    f_target, tone, hs, sec, mf)`` -- the same objects the rung prints and the
    ladder reads, produced by ONE call so the checks cannot diverge.  ``tone``
    carries the drive/request/cycles/FFT numbers; *trace* (the raw drive-on
    series, optional) and *dt* are what let ``tone`` measure the tone at all.
    """
    steps = np.asarray(steps, dtype=float).ravel()
    times = np.asarray(times, dtype=float).ravel()
    energies = np.asarray(energies, dtype=float).ravel()
    drive = drive_trace(steps, times, energies, cutoff=cutoff, window=window,
                        width=width)
    tail = tail_decay(steps, times, energies, cutoff=cutoff)
    f0 = float(f0)
    f_target = float(f_target)
    tone = tone_report(f0, f_target, trace=trace, dt=dt)
    why = []
    if smoke:
        why.append("record is the --smoke record (a short record is a"
                   " DIFFERENT DFT tone)")
    # No tone branch: the analysed tone IS the driven tone (see the note at the
    # top of this file on why there is no tone tolerance), so a gate here could
    # only restate itself or fire on the REQUEST the snapper moves away from.
    wiring_only = bool(why)
    reason = "; ".join(why) if why else None
    caption = (("WIRING ONLY -- tone %.6f GHz, not prod1's 5.8278 GHz; these"
                " numbers prove the code runs, they are not physics")
               % (f0 / 1e9)) if wiring_only else None
    head, mf = _fits_or_na(on_v, x, face_x=face_x)
    return dict(drive=drive, tail=tail, wiring_only=wiring_only,
                reason=reason, caption=caption, f0=f0, f0_ghz=f0 / 1e9,
                f_target=f_target, tone=tone,
                hs=head["headline"], sec=head["secondary"], mf=mf)


def _fmt(value, spec="%.6e"):
    """An N/A (None) number prints as ``n/a`` -- never as a fake number."""
    return "n/a" if value is None else spec % value


def _jsonable(obj):
    """*obj* as something ``json.dump`` writes with NO ``default`` hook.

    A ``CellComplex`` once reached the payload at ``layer -> forwarded -> cc``
    and killed a ladder rung inside ``_write_json``'s ``default=float``; this
    walker is the reason no object can do that again.  ``float()`` is never
    called on an unknown object: an unrecognised one becomes a
    ``'<ClassName: repr>'`` MARKER string rather than a guess, and a complex
    keeps BOTH parts as ``{'re': .., 'im': ..}`` so an imaginary part is never
    silently dropped.  It cannot raise -- a sanitiser that dies is worse than
    no sanitiser.
    """
    try:
        if obj is None or isinstance(obj, (bool, int, float, str)):
            return obj
        if isinstance(obj, complex):                 # incl. numpy complex
            return {"re": float(obj.real), "im": float(obj.imag)}
        if isinstance(obj, np.generic):              # numpy scalar
            return _jsonable(obj.item())
        if isinstance(obj, np.ndarray):
            return _jsonable(obj.tolist())
        if isinstance(obj, dict):
            return dict((str(k), _jsonable(v)) for k, v in obj.items())
        if isinstance(obj, (list, tuple)):
            return [_jsonable(v) for v in obj]
        if isinstance(obj, (set, frozenset)):
            return [_jsonable(v) for v in sorted(obj, key=repr)]
        return "<%s: %s>" % (type(obj).__name__, repr(obj))
    except Exception:                                # never raise out of here
        return "<%s: unrepresentable>" % type(obj).__name__


# ---------------------------------------------------------------------------
# the capture: ONE rung's station record, on disk
# ---------------------------------------------------------------------------

#: Every array/scalar a report is built from -- nothing else travels.
CAPTURE_KEYS = ("x", "on_v", "on_real", "tail_v", "js", "f0", "dt", "n_on",
                "n_tail", "n_acc", "on_window", "tail_window", "geometry")
#: The keys that must be 1-D (the rest are scalars, or a 0-rank JSON string).
CAPTURE_RANK1 = ("x", "on_v", "on_real", "tail_v", "js", "on_window",
                 "tail_window")
#: The geometry keys a report re-derives its abscissa and its cells from.
CAPTURE_GEOMETRY = ("nx", "ny", "nz", "n_pml", "h", "n_sub", "j_centre",
                    "f", "f_target", "n_acc", "station_cells")


def capture_name(tag):
    """The file a run of *tag* writes its station record to."""
    return "s1_%s_capture.npz" % tag


def capture_tag(path):
    """The run tag in ``s1_<tag>_capture.npz``, or None if it is not there."""
    base = os.path.basename(str(path))
    if not (base.startswith("s1_") and base.endswith("_capture.npz")):
        return None
    return base[3:-len("_capture.npz")] or None


def write_capture(path, *, x, js, capture, geometry):
    """Write ONE rung's station record: arrays and scalars, nothing else.

    ``geometry`` is stored as a JSON STRING, not as an object, so the file
    reads back with ``allow_pickle=False`` and no ``CellComplex`` can ever be
    pickled into it -- a capture that needs pickle is a capture that runs
    code on read.
    """
    path = str(path)
    np.savez(
        path,
        x=np.asarray(x, dtype=float).ravel(),
        on_v=np.asarray(capture.on_v, dtype=complex).ravel(),
        on_real=np.asarray(capture.on_real, dtype=float).ravel(),
        tail_v=np.asarray(capture.tail_v, dtype=complex).ravel(),
        js=np.asarray(js, dtype=int).ravel(),
        f0=float(capture.f0), dt=float(capture.dt),
        n_on=int(capture.n_on), n_tail=int(capture.n_tail),
        n_acc=int(capture.n_acc),
        on_window=np.asarray(capture.on_window, dtype=int).ravel(),
        tail_window=np.asarray(capture.tail_window, dtype=int).ravel(),
        geometry=json.dumps(_jsonable(dict(geometry))))
    print("capture: %s (%d bytes)" % (path, os.path.getsize(path)))
    sys.stdout.flush()
    return path


def read_capture(path):
    """Read ONE rung's station record back: a ValueError on ANY defect.

    Returns ``dict(path=, capture=StationCapture, geometry=dict, x=array)``
    with the capture rebuilt exactly as the live hook filled it, so the
    analysis, its prints and its asserts run on the objects a solve produced
    -- from a file, with no mesh and no stepper.  Every message names the
    FILE, the KEY, what was expected and what was found: a bare KeyError or
    an assert here would be a bug hunt on a 7-minute record.
    """
    path = str(path)
    if not os.path.exists(path):
        raise ValueError("--from-capture: %s does not exist" % path)
    try:
        with np.load(path, allow_pickle=False) as handle:
            raw = dict((key, handle[key]) for key in handle.files)
    except Exception as exc:                     # any npz read failure
        raise ValueError("--from-capture: %s is not a readable .npz (%s: %s)"
                         % (path, type(exc).__name__, exc))
    missing = [key for key in CAPTURE_KEYS if key not in raw]
    if missing:
        raise ValueError(
            "--from-capture: %s is missing key(s) %r; a capture holds %r"
            % (path, missing, list(CAPTURE_KEYS)))
    for key in CAPTURE_RANK1:
        arr = np.asarray(raw[key])
        if arr.ndim != 1:
            raise ValueError(
                "--from-capture: %s key %r must be a 1-D array, got rank %d"
                " (shape %r)" % (path, key, int(arr.ndim), tuple(arr.shape)))
    geom_raw = np.asarray(raw["geometry"])
    if geom_raw.ndim != 0:
        raise ValueError(
            "--from-capture: %s key 'geometry' must be a 0-rank JSON string,"
            " got rank %d (shape %r)"
            % (path, int(geom_raw.ndim), tuple(geom_raw.shape)))
    try:
        geometry = json.loads(str(geom_raw.item()))
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "--from-capture: %s key 'geometry' is not JSON (%s: %s)"
            % (path, type(exc).__name__, exc))
    if not isinstance(geometry, dict):
        raise ValueError(
            "--from-capture: %s key 'geometry' must decode to a JSON object,"
            " got %s" % (path, type(geometry).__name__))
    lost = [key for key in CAPTURE_GEOMETRY if key not in geometry]
    if lost:
        raise ValueError(
            "--from-capture: %s key 'geometry' lacks %r; a report needs %r"
            % (path, lost, list(CAPTURE_GEOMETRY)))
    x = np.asarray(raw["x"], dtype=float)
    js = np.asarray(raw["js"], dtype=int)
    on_v = np.asarray(raw["on_v"], dtype=complex)
    tail_v = np.asarray(raw["tail_v"], dtype=complex)
    on_real = np.asarray(raw["on_real"], dtype=float)
    n_on = int(raw["n_on"])
    on_window = tuple(int(v) for v in np.asarray(raw["on_window"]).tolist())
    tail_window = tuple(int(v)
                        for v in np.asarray(raw["tail_window"]).tolist())
    for key, n in (("js", js.size), ("on_v", on_v.size),
                   ("tail_v", tail_v.size)):
        if int(n) != int(x.size):
            raise ValueError(
                "--from-capture: %s has %d stations in 'x' but %d in %r"
                % (path, int(x.size), int(n), key))
    if int(on_real.size) != n_on:
        raise ValueError(
            "--from-capture: %s says n_on %d but 'on_real' holds %d samples"
            % (path, n_on, int(on_real.size)))
    if len(on_window) != 2 or len(tail_window) != 2:
        raise ValueError(
            "--from-capture: %s needs a 2-element on_window and tail_window,"
            " got %r and %r" % (path, on_window, tail_window))
    capture = StationCapture(
        module=None, js=js, j_centre=int(geometry["j_centre"]),
        n_sub=int(geometry["n_sub"]), nsteps=int(tail_window[1]),
        n_warm=int(tail_window[0]), f_target=float(geometry["f_target"]),
        on_window=on_window, tail_window=tail_window)
    capture.f0 = float(raw["f0"])
    capture.dt = float(raw["dt"])
    capture.n_acc = int(raw["n_acc"])
    capture.on_v = on_v
    capture.tail_v = tail_v
    capture.on_real = [float(v) for v in on_real.tolist()]
    capture.n_on = n_on
    capture.n_tail = int(raw["n_tail"])
    return dict(path=path, capture=capture, geometry=geometry, x=x)


def _proof(capture, js, geometry, x_meas, planes_path):
    """(c)(i) PROOF: on the window the two share, the hook IS the dump.

    Returns ``(proof, lines)``: the dict the payload carries and the printed
    lines.  The dict has the SAME keys with or without a dump on disk, so a
    re-analysis writes the payload a solve writes.  The three assertions that
    hold for every record are made here; the ``rel_peak`` one needs the dump,
    so it is made only when there is one -- and a capture whose dump was
    cleaned away still proves the grid and the tone, and says in one line
    what it could not re-prove instead of dying on a missing file.
    """
    tiny = np.finfo(float).tiny
    station_cells_match = bool(np.array_equal(
        np.asarray(js, dtype=int),
        np.asarray(geometry["station_cells"], dtype=int)))
    f_rel = abs(float(capture.f0) - float(geometry["f"])) / abs(
        float(geometry["f"]))
    have_dump = bool(planes_path) and os.path.exists(str(planes_path))
    rel_peak = rel_station = None
    n_stations = int(np.asarray(js).size)
    reason = None
    if have_dump:
        from plane_voltage import plane_voltage
        v_dump = plane_voltage(_load_planes(planes_path),
                               j_centre=int(geometry["j_centre"]),
                               n_sub=int(geometry["n_sub"]))
        scale = float(np.max(np.abs(v_dump))) if v_dump.size else 0.0
        dev = np.abs(capture.tail_v - v_dump)
        rel_peak = float(np.max(dev) / (scale if scale else tiny))
        rel_station = float(np.max(dev / np.maximum(np.abs(v_dump), tiny)))
        n_stations = int(v_dump.size)
    else:
        reason = ("%s is not on disk" % str(planes_path) if planes_path
                  else "this record has no plane dump path")
    proof = dict(tail_rel_dev=rel_peak, tail_rel_dev_per_station=rel_station,
                 tail_n_stations=n_stations,
                 tail_window=list(capture.tail_window),
                 station_cells_match=station_cells_match,
                 f0=float(capture.f0), f_dump=float(geometry["f"]),
                 f_rel=float(f_rel), n_tail=int(capture.n_tail),
                 n_acc_expected=int(geometry["n_acc"]),
                 x_first_m=float(x_meas[0]), x_last_m=float(x_meas[-1]))
    if reason is not None:
        proof["tail_rel_dev_reason"] = reason
    lines = []
    if have_dump:
        lines.append(
            "(c) PROOF  the hook vs the dumped planes on [%d, %d): %d"
            " stations, max|dV| / max|V| = %.3e (worst station %.3e)"
            % (capture.tail_window[0], capture.tail_window[1], n_stations,
               rel_peak, rel_station))
    else:
        lines.append(
            "(c) PROOF  the hook vs the dumped planes on [%d, %d): %d"
            " stations, max|dV| / max|V| = n/a -- %s"
            % (capture.tail_window[0], capture.tail_window[1], n_stations,
               reason))
    lines.append(
        "    station cells == geometry: %s; f0 %.12e vs dumped %.12e"
        " (rel %.1e); n_tail %d vs n_acc %d"
        % (station_cells_match, float(capture.f0), float(geometry["f"]),
           f_rel, int(capture.n_tail), int(geometry["n_acc"])))
    assert station_cells_match, (
        "the station cells the driver derived are not the solver's")
    assert f_rel <= 1e-12, (
        "the capture's tone %.12e is not the run's %.12e"
        % (float(capture.f0), float(geometry["f"])))
    assert int(capture.n_tail) == int(geometry["n_acc"]), (
        "the tail window holds %d steps, the transform %d"
        % (int(capture.n_tail), int(geometry["n_acc"])))
    if have_dump:
        assert rel_peak <= 1e-6, (
            "the capture is not the dump: max|dV|/max|V| = %.3e > 1e-6"
            % rel_peak)
    return proof, lines


# ---------------------------------------------------------------------------
# one rung, end to end
# ---------------------------------------------------------------------------

def rung_payload(*, tag, target, smoke, audit, nsteps, drive_cutoff, cells,
                 wall_clock_s, geometry, layer, drive, tail, hs, mf, sec,
                 proof, capture, js, x_meas, planes_npz, energy_csv):
    """The ONE payload a rung writes, returned RAW (the caller sanitises).

    Three callers -- the solve, ``run_capture`` and selftest (d) -- build
    this dict through this function, so a key added here cannot go missing
    from one of the three, and a key that cannot reach ``json.dump`` is
    caught by (d) without a 7-minute run.  ``target`` is None when a
    re-analysis found no rung tag for its file: an unknown rung prints
    ``n/a`` rather than inventing the target the layer was built with.
    """
    return dict(
        stage="1-pml-target-ladder", tag=tag,
        target=None if target is None else abs(float(target)),
        smoke=bool(smoke), audit=bool(audit), nsteps=int(nsteps),
        drive_cutoff=int(drive_cutoff), cells=int(cells),
        wall_clock_s=float(wall_clock_s), geometry=geometry, layer=layer,
        drive=drive, tail=tail,
        headline_pml=hs,
        model_free=dict(pairs=mf["pairs"], stats=mf["stats"],
                        definition="|G| = (M-m)/(M+m) at each adjacent"
                                   " max/min pair of |V(z)|; de-embedding"
                                   " free and alpha free",
                        stage0_reference=dict(
                            values=list(STAGE0_PAIR_VALUES),
                            spread=STAGE0_PAIR_SPREAD,
                            note="Stage 0 lossless PEC box with the drive"
                                 " OFF: a free-ringing superposition, which"
                                 " is why those pairs scatter")),
        proof=proof, secondary=sec,
        capture=dict(n_on=int(capture.n_on), n_tail=int(capture.n_tail),
                     f0=float(capture.f0), dt=float(capture.dt),
                     n_acc=int(capture.n_acc),
                     on_window=list(capture.on_window),
                     tail_window=list(capture.tail_window),
                     n_stations=int(np.asarray(js).size),
                     x_first_m=float(x_meas[0]), x_last_m=float(x_meas[-1])),
        gate=dict(name="monotone_fall", scope="ladder",
                  statement="|Gamma_PML| must FALL from t1e-2 to t1e-4 to"
                            " t1e-6 at a fixed mesh",
                  level_db="context, printed, never gated"),
        planes_npz=planes_npz, energy_csv=energy_csv)


def run_rung(target, *, tag, smoke=False, force=False, audit=False,
             out_dir=None):
    out_dir = _resolve(out_dir or OUT_DIR)
    csv_path = os.path.join(out_dir, "s1_%s_energy.csv" % tag)
    json_path = os.path.join(out_dir, "s1_%s_result.json" % tag)
    if os.path.exists(json_path) and not force:
        print("[%s] %s exists -- skipped (--force re-runs it)" % (tag, json_path))
        return json_path

    print("=" * 78)
    print("STAGE 1 rung %s: target %r -- the mesh is FIXED, this is the only"
          " change" % (tag, target))
    res = resolved_box()
    cfg = cfg_from_resolved(res)                 # n_pml and every other key
    cfg["audit"] = bool(audit)                   # untouched
    nx, ny, nz, cells = check_production_mesh(cfg, res)
    steps = int(SMOKE_NSTEPS) if smoke else int(cfg["nsteps"])
    cutoff = int(SMOKE_CUT) if smoke else int(cfg["n_warm"])
    if smoke:
        # A short record is a DIFFERENT DFT tone: wiring only, never a verdict.
        cfg["nsteps"] = steps
        cfg["n_warm"] = cutoff
    mean, peak = np_per_cell(target, int(cfg["n_pml"]), order=PML_ORDER)
    print("box: nx %d ny %d nz %d = %d cells (n_pml %d, NOT changed);"
          " nsteps %d, drive cut at %d"
          % (nx, ny, nz, cells, int(cfg["n_pml"]), steps, cutoff))
    print("predicted grading at %d cells: mean %.4f, peak %.4f Np/cell"
          " (the layer's realised numbers are printed again after it is built)"
          % (int(cfg["n_pml"]), mean, peak))
    print("cost: ~%.0f s at %.3e cell-steps/s; the ladder is ~%.1f min"
          % (cells * steps / CELL_STEPS_PER_S, CELL_STEPS_PER_S,
             3.0 * HOST_SECONDS_PER_RUNG / 60.0))
    if audit:
        print("audit ON: emfit/evolve.py:528-533 disables the compiled kernel"
              " -- this rung is a reference run, not a timing run")
    if smoke:
        print("SMOKE: %d steps, drive cut at %d -- proves the wiring only"
              % (steps, cutoff))
    print("=" * 78)
    sys.stdout.flush()

    record = {}
    planes_path = os.path.join(out_dir, "s1_%s_planes.npz" % tag)
    js = _station_cells(cfg, res)
    wave, elapsed, capture = solve_rung(
        cfg, target=target, cutoff=cutoff, js=js, j_centre=int(res["j_centre"]),
        csv_path=csv_path, planes_path=planes_path, record=record, smoke=smoke)

    geometry = dict(wave.geometry)
    realised = (int(geometry["nx"]), int(geometry["ny"]), int(geometry["nz"]))
    assert realised == expected_shape(cfg), (
        "the solver BUILT %r, the unchanged cfg said %r"
        % (realised, expected_shape(cfg)))
    assert record["realised_target"] == abs(float(target)), (
        "the layer did not receive this rung's target")

    # The station record first goes to disk, THEN to the report: a harness
    # bug in the analysis below must cost a 2-second re-analysis, not this
    # rung's whole solve.
    x_meas = _station_x_cells(cfg, js)
    write_capture(os.path.join(out_dir, capture_name(tag)), x=x_meas, js=js,
                  capture=capture, geometry=geometry)
    return report_rung(tag=tag, target=target, smoke=smoke, audit=audit,
                       nsteps=int(steps), cutoff=int(cutoff),
                       cells=int(cells), elapsed=float(elapsed),
                       geometry=geometry, layer=record, capture=capture,
                       js=js, x_meas=x_meas, planes_path=planes_path,
                       csv_path=csv_path, json_path=json_path)


def report_rung(*, tag, target, smoke, audit, nsteps, cutoff, cells, elapsed,
                geometry, layer, capture, js, x_meas, planes_path, csv_path,
                json_path):
    """Everything after the record exists: analysis, prints, json payload.

    THE ONE PLACE a rung's numbers are produced.  ``run_rung`` calls it right
    after the solve (mesh built, layer installed, ``capture`` filled by the
    hook); ``run_capture`` calls it on an npz that is indistinguishable from
    that capture.  A re-analysis is therefore not a second implementation:
    the same fits, the same checks, the same payload, the same file.
    """
    # ---- the TONE GATE, then the analysis of THIS record, in one call ----
    # *x_meas* is the SNAPPED station grid studies itself dumps
    # (``station_x = js * cell``, studies.py:3430); the solve derives it, the
    # npz carries it.  face_x is the PML face on that same abscissa, and both
    # it and the cell are re-derived from ``geometry`` -- no cfg reaches this
    # function -- so every fit below shares one abscissa with the record it
    # is proved against.
    steps_log, times_log, energy_log = _read_energy_log(csv_path)
    cell = float(geometry["h"]) / float(geometry["n_sub"])
    face_x = (int(geometry["nx"]) - int(geometry["n_pml"])) * cell
    ana = analyse_rung(steps=steps_log, times=times_log, energies=energy_log,
                       cutoff=cutoff, x=x_meas, on_v=capture.on_v,
                       f0=capture.f0, f_target=capture.f_target,
                       smoke=smoke, face_x=face_x,
                       trace=capture.on_real, dt=capture.dt)
    drive, tail = ana["drive"], ana["tail"]
    hs, sec, mf = ana["hs"], ana["sec"], ana["mf"]
    # ---- the TONE: what the solve was DRIVEN at, and what the raw trace says
    # NOTHING in this block is a gate.  The drive and the phasors are one tone
    # by construction (see the note at the top of this file), so the only thing
    # an assertion here could do is restate it -- or fire on the REQUEST.
    print("\n".join(tone_lines(ana["tone"])))
    if ana["wiring_only"]:
        print(ana["caption"])
        print("    why: %s" % ana["reason"])
    sys.stdout.flush()

    # (a) drive-on trace -- the window is DERIVED from this record's cutoff
    print("(a) drive-on [%d, %d): %d samples in three %d-step sub-windows %s"
          % (drive["window"][0], drive["window"][1], drive["n_samples"],
             drive["width"],
             ", ".join("[%d, %d)" % (b[0], b[1]) for b in drive["bounds"])))
    if drive["verdict"] == "N/A":
        print("    N/A -- %s" % drive["reason"])
    else:
        print("    window means %s"
              % " / ".join("%.6e" % v for v in drive["window_means"]))
        print("    slope %+.6e per step, se %.3e, %g*se %.3e -> %s"
              % (drive["slope_per_step"], drive["slope_se"],
                 drive["sigma_k"], drive["sigma_k"] * drive["slope_se"],
                 drive["verdict"]))
    print("    rule: %s" % drive["rule"])

    # (b) tail decay
    if tail["reason"]:
        print("(b) tail [%d, %d): N/A -- %s"
              % (tail["cutoff"], int(steps_log[-1]), tail["reason"]))
    else:
        print("(b) tail [%d, %d): U %.6e -> %.6e (ratio %.6e) over %.6e s;"
              " rate %.6g 1/s, P_abs %.6e W"
              % (tail["cutoff"], int(steps_log[-1]), tail["u_cutoff"],
                 tail["u_end"], tail["u_ratio"],
                 tail["dt_s"] * (steps_log[-1] - tail["cutoff"]),
                 tail["rate_per_s"], tail["absorbed_power_at_cutoff_w"]))
    print("    formula: %s" % tail["formula"])

    # ---- Stage 1(c): the DRIVE-ON station record --------------------------
    # (c)(i) PROOF: on the window the two share, the hook IS the dump --------
    # (the proof dict and its lines come from _proof: a solve has the plane
    # dump to compare against, a re-analysis may not, and BOTH get the same
    # keys -- only the one printed comparison can go n/a.)
    proof, proof_lines = _proof(capture, js, geometry, x_meas, planes_path)
    print("\n".join(proof_lines))

    # (c)(ii) HEADLINE: |B|/|A| from the DRIVE-ON record ONLY ---------------
    # hs/sec come from analyse_rung -- the SAME call that produced (a) and
    # (b) -- so a wiring-only record is N/A here too: no plausible number can
    # leak out of a record that is not on the study's tone.
    if hs["abs_gamma_pml"] is None:
        print("(c) HEADLINE |Gamma_PML| = |B|/|A| = N/A -- %s"
              % hs["definition"])
        print("    the fit ran on the %d drive-on steps [%d, %d) and produced"
              " no number -- the reason is in the definition above; nothing"
              " is substituted for it"
              % (int(capture.n_on), capture.on_window[0],
                 capture.on_window[1]))
    else:
        print("(c) HEADLINE |Gamma_PML| = |B|/|A| = %.6e  (|A| %.6e, |B|"
              " %.6e) = %+.2f dB"
              % (hs["abs_gamma_pml"], hs["amp_forward"], hs["amp_backward"],
                 hs["db"]))
        print("    two-wave fit of the DRIVE-ON record [%d, %d), %d steps;"
              " beta %.6f rad/m, residual two-wave %.3e (one-wave %.3e)"
              % (capture.on_window[0], capture.on_window[1],
                 int(capture.n_on), hs["beta"], hs["residual_two_wave"],
                 hs["residual_one_wave"]))
        # The headline and the fit's OWN unexplained remainder, side by side:
        # their ratio decides whether |B|/|A| is even separable from the fit
        # floor.  DIAGNOSTIC only -- it gates nothing, changes no exit code.
        resid, head = hs["residual_two_wave"], hs["abs_gamma_pml"]
        if resid is None or head is None or not np.isfinite(head) \
                or head <= 0.0:
            print("    DIAGNOSTIC (never gated): residual/headline n/a --"
                  " this record has no finite, positive |B|/|A| with a"
                  " two-wave residual to compare it to")
        else:
            ratio = float(resid) / float(head)
            print("    DIAGNOSTIC (never gated): headline |B|/|A| %.6e vs the"
                  " two-wave relative residual %.6e on the SAME record;"
                  " residual/headline = %.4f -- %s"
                  % (head, resid, ratio,
                     "the fitted backward amplitude is not separable from the"
                     " fit's own remainder -- read |B|/|A| as an UPPER BOUND"
                     " on |Gamma|, not as a measurement"
                     if ratio >= 0.5 else
                     "the fitted backward amplitude is above the fit"
                     " remainder -- |B|/|A| is a measurement"))
        print("    alpha %.6f 1/m -- ESTIMATOR QUALITY METER, not a loss"
              " measurement (interior is vacuum, the Yee update is exactly"
              " lossless, true alpha == 0)" % hs["alpha"])

    # (c)(iii) MODEL-FREE: (M-m)/(M+m) at every adjacent max/min pair -------
    st = mf["stats"]
    print("(c) MODEL-FREE |G| = (M-m)/(M+m), every adjacent max/min pair --"
          " de-embedding-free and alpha-free:")
    print("\n".join(_pair_lines(mf["pairs"], st)))
    print("    the spread is the VALIDITY METRIC for the two-wave picture, not"
          " a nuisance number: |G| CONSTANT across the span is exactly what"
          " one forward plus one backward wave with alpha = 0 means.")
    env = sec["envelope_pairs_plane_voltage"]
    print("    NOT the same quantity as plane_voltage's abs_gamma_local, which"
          " carries exp(2*alpha*z_bar); that one reads %s"
          % ("no pairs" if env["spread"] is None else
             "spread %.6e over %d pairs" % (env["spread"], env["n_pairs"])))
    print("    lossless-box reference (Stage 0, PEC wall, drive OFF): pairs %s,"
          " spread %.5f"
          % (", ".join("%.5f" % v for v in STAGE0_PAIR_VALUES),
             STAGE0_PAIR_SPREAD))
    # THE DETECTOR'S ACCEPTANCE RULE, read off plane_voltage.local_extrema and
    # model_free_pairs: a station is an extremum only if it is STRICTLY above
    # (below) BOTH neighbours over station index -- adjacent stations equal to
    # within 1e-12*max|V| first collapse to ONE representative and the two END
    # stations are never reported -- and a PAIR needs two ADJACENT extrema of
    # OPPOSITE kind.  There is NO prominence floor anywhere: a ripple thinner
    # than the station grid gives ZERO extrema, hence zero pairs, hence an
    # empty SPREAD that says nothing about |Gamma|.
    envd = envelope_reading(capture.on_v, x_meas, beta=hs["beta"])
    print("\n".join(envelope_lines(envd)))
    sys.stdout.flush()

    # (c)(iv) SECONDARY, LABELLED: alpha-dependent, not independent evidence -
    if sec["abs_gamma_face"] is None:
        print("    SECONDARY (alpha-dependent, diagnostic only): N/A -- %s"
              % sec["note"])
    else:
        print("    SECONDARY (alpha-dependent, diagnostic only): |Gamma_face|"
              " %.6e at x = %.9f m" % (sec["abs_gamma_face"], sec["face_x"]))
    sys.stdout.flush()

    payload = rung_payload(
        tag=tag, target=target, smoke=smoke, audit=audit, nsteps=nsteps,
        drive_cutoff=cutoff, cells=cells, wall_clock_s=elapsed,
        geometry=geometry, layer=layer, drive=drive, tail=tail, hs=hs, mf=mf,
        sec=sec, proof=proof, capture=capture, js=js, x_meas=x_meas,
        planes_npz=planes_path, energy_csv=csv_path)
    payload = _jsonable(payload)          # no object reaches json.dump
    written = _write_json(json_path, payload)
    print("json: %s" % written)
    sys.stdout.flush()
    return written


def run_capture(path, *, tag=None, smoke=False, out_dir=None):
    """Re-derive ONE rung's report from its capture: no mesh, no solve.

    Reads ``s1_<tag>_capture.npz`` (the rung writes it right after the
    solve), the ``s1_<tag>_energy.csv`` sibling -- the (a) and (b) windows
    are read from it -- and the ``_planes.npz`` dump if it is still there,
    then hands them to ``report_rung``: the same analysis, the same prints,
    the same asserts, the same json payload.  No layer is installed, no
    stepper runs, and the emfit kernel is never imported.
    """
    read = read_capture(path)
    tag = tag or capture_tag(path)
    if not tag:
        raise ValueError(
            "--from-capture: %s does not carry a rung tag; name the file"
            " s1_<tag>_capture.npz or pass --tag" % path)
    capture, geometry = read["capture"], read["geometry"]
    target = TARGET_BY_TAG.get(tag)
    here = os.path.dirname(os.path.abspath(read["path"]))
    csv_path = os.path.join(here, "s1_%s_energy.csv" % tag)
    planes_path = os.path.join(here, "s1_%s_planes.npz" % tag)
    out_dir = _resolve(out_dir or here)
    json_path = os.path.join(out_dir, "s1_%s_result.json" % tag)
    if not os.path.exists(csv_path):
        raise ValueError(
            "--from-capture: %s is missing; the (a) and (b) windows are"
            " read from it, so the capture alone is not enough" % csv_path)
    print("re-analysis only: solve skipped, data from %s" % read["path"])
    if target is None:
        print("rung %s: target n/a -- %r is not one of %r"
              % (tag, tag, [t for t, _ in TARGETS]))
    else:
        print("rung %s: target %.3e, read off the tag -- nothing is"
              " re-solved, so nothing can change" % (tag, target))
    if os.path.exists(planes_path):
        print("plane dump: %s -- the (c) PROOF compares the hook to it"
              % planes_path)
    else:
        print("plane dump: %s is not on disk -- the (c) PROOF comparison"
              " prints n/a and the grid and tone are still asserted"
              % planes_path)
    print("layer record: NOT in the capture, so this payload's layer is {}"
          " -- the layer was installed once, by the solve")
    if os.path.exists(json_path):
        print("json: %s exists -- REPLACED by this re-analysis" % json_path)
    sys.stdout.flush()
    return report_rung(
        tag=tag, target=target, smoke=smoke, audit=False,
        nsteps=int(capture.nsteps), cutoff=int(capture.tail_window[0]),
        cells=(int(geometry["nx"]) * int(geometry["ny"])
               * int(geometry["nz"])),
        elapsed=0.0, geometry=geometry, layer={}, capture=capture,
        js=capture.js, x_meas=read["x"], planes_path=planes_path,
        csv_path=csv_path, json_path=json_path)


def run_ladder(tags, *, smoke=False, force=False, audit=False, out_dir=None):
    out_dir = _resolve(out_dir or OUT_DIR)
    rows, geometries = [], []
    for tag in tags:
        target = TARGET_BY_TAG[tag]
        json_path = run_rung(target, tag=tag, smoke=smoke, force=force,
                             audit=audit, out_dir=out_dir)
        with open(json_path, "r", encoding="utf-8") as handle:
            rows.append(json.load(handle))
        geometries.append(tuple(int(rows[-1]["geometry"][k])
                                for k in ("nx", "ny", "nz")))

    # A smoke record is a DIFFERENT DFT tone at a drive cut ~80x shorter, so it
    # is NOT a rung: it must never reach this table and never reach P1/P2.
    kept = [(r, g) for r, g in zip(rows, geometries)
            if not r.get("smoke") and r.get("tag") != "smoke"]
    excluded = len(rows) - len(kept)
    rows = [r for r, _ in kept]
    geometries = [g for _, g in kept]
    if excluded:
        print("LADDER: %d smoke record(s) EXCLUDED from this table and from"
              " P1/P2 -- smoke proves wiring only (a short record is a"
              " DIFFERENT DFT tone), so it is never a ladder row" % excluded)
    if not rows:
        print("LADDER: no non-smoke rung in this run -- nothing to grade")
        return 1

    print("=" * 78)
    print("LADDER: the mesh is the SAME in every rung --"
          " %s" % ("yes: %r" % (geometries[0],)
                   if all(g == geometries[0] for g in geometries)
                   else "NO: %r" % (geometries,)))
    levels, by_tag = [], {}
    for r in rows:
        by_tag[r["tag"]] = r
        hp, mfs, dr = (r["headline_pml"], r["model_free"]["stats"],
                       r["drive"])
        cells_pml = int(r["geometry"]["n_pml"])
        mean, peak = np_per_cell(r["target"], cells_pml, order=PML_ORDER)
        levels.append(None if hp["abs_gamma_pml"] is None
                      else float(hp["abs_gamma_pml"]))
        print("  %-7s target %-7r  %6.4f/%6.4f Np/cell  |Gamma_PML| %s"
              " (%s dB)  pair-spread %s  drive-on %-9s  tail slope %s"
              "  alpha %s"
              % (r["tag"], r["target"], mean, peak,
                 _fmt(hp["abs_gamma_pml"]), _fmt(hp["db"], "%+7.2f"),
                 _fmt(mfs["spread"]), dr["verdict"],
                 _fmt(r["tail"]["slope_per_step"], "%+.3e"),
                 _fmt(hp["alpha"], "%+.6f")))
    complete = bool(levels) and all(v is not None for v in levels)
    falls = ([a > b for a, b in zip(levels, levels[1:])] if complete else [])
    monotone = bool(complete and len(falls) > 0 and all(falls))
    identical = all(g == geometries[0] for g in geometries)
    print("GATE monotone_fall: %s  (|Gamma_PML| must FALL as the layer is told"
          " to absorb more)" % ("PASS" if monotone else "FAIL"))
    print("     the dB column above is CONTEXT and is never gated: pml.py's"
          " -52/-63/-79 dB depth table is a different grid (20-50 cells ="
          " ~1 lambda0), so quoting it here would be a category error")
    print("-" * 78)

    def _lvl(tag):
        row = by_tag.get(tag)
        value = None if row is None else row["headline_pml"]["abs_gamma_pml"]
        return None if value is None else float(value)

    lo, mid, hi = _lvl("t1e-2"), _lvl("t1e-4"), _lvl("t1e-6")
    if None in (lo, mid, hi):
        p1 = p2 = None
        print("P1 t1e-2 -> t1e-4:    n/a (needs all three rungs)")
        print("P2 t1e-4 -> t1e-6:    n/a (needs all three rungs)")
    else:
        p1 = bool(mid < lo)
        p2 = bool(hi >= mid)
        print("P1 |Gamma_PML| IMPROVES t1e-2 -> t1e-4 (%.6e -> %.6e): %s"
              " -- must hold" % (lo, mid, "YES" if p1 else "NO"))
        print("P2 |Gamma_PML| does NOT keep improving t1e-4 -> t1e-6"
              " (%.6e -> %.6e, %+.1f dB): %s"
              % (mid, hi, 20.0 * np.log10(max(hi, 1e-300)
                                          / max(mid, 1e-300)),
                 "YES, it stalls or worsens" if p2 else "NO, it keeps falling"))
    print("-" * 78)
    if p1 is None:
        print("READING: undetermined -- the ladder is incomplete.")
    elif p2:
        print("READING: the numbers support \"the ~1.5 Np/cell ceiling IS real"
              " at this grid, and the production default is ALREADY at it\".")
        print("  Target t1e-4 is 1.535 Np/cell at 6 cells, i.e. already above"
              " pml.py:423-429's \"above ~1.5 Np/cell stops helping\"; t1e-6"
              " is 2.303 and OVER-DRIVES the profile, so the measured"
              " reflection gets WORSE, not better.  The fall from t1e-2 to"
              " t1e-4 is the last real gain the layer can make.")
    elif p1:
        print("READING: what was MEASURED -- |Gamma_PML| keeps falling all"
              " the way to t1e-6, so no ceiling shows up as a turning point"
              " on THIS grid.")
        print("  But the lever is weak and the number sits near its own floor:"
              " a 100x change of target (t1e-4 -> t1e-6) moves |Gamma_PML| by"
              " ~1.4% relative and the drive-on energy by only ~5%, and"
              " |Gamma_PML| itself is at the two-wave fit's own relative"
              " residual (~9.1e-3).  So this says the target is not a strong"
              " control in an all-PEC box -- NOT whether ~1.5 Np/cell is a"
              " real limit: this ladder cannot separate the two readings, and"
              " neither physical claim is made here.")
    else:
        print("READING: neither reading is supported -- |Gamma_PML| does not"
              " fall from t1e-2 to t1e-4, so the ladder failed its own premise"
              " before the ceiling question is even reachable.")
    payload = dict(stage="1-pml-target-ladder", smoke=bool(smoke),
                   tags=list(tags), rows=[dict(
                       tag=r["tag"], target=r["target"],
                       abs_gamma_pml=r["headline_pml"]["abs_gamma_pml"],
                       db=r["headline_pml"]["db"],
                       np_per_cell_mean=np_per_cell(
                           r["target"], int(r["geometry"]["n_pml"]))[0],
                       np_per_cell_peak=np_per_cell(
                           r["target"], int(r["geometry"]["n_pml"]))[1],
                       pair_spread=r["model_free"]["stats"]["spread"],
                       pair_spread_std=r["model_free"]["stats"]["std"],
                       drive_verdict=r["drive"]["verdict"],
                       tail_slope_per_step=r["tail"]["slope_per_step"],
                       tail_rate_per_s=r["tail"]["rate_per_s"],
                       alpha=r["headline_pml"]["alpha"],
                       geometry=geometries[i]) for i, r in enumerate(rows)],
                   geometry_identical=bool(identical),
                   monotone_fall=monotone,
                   p1_improves_t1e2_to_t1e4=p1,
                   p2_stalls_t1e4_to_t1e6=p2,
                   gate="monotone_fall only; dB is context")
    written = _write_json(os.path.join(out_dir, "s1_ladder.json"), payload)
    print("json: %s" % written)
    sys.stdout.flush()
    return 0 if (monotone and identical) else 1


# ---------------------------------------------------------------------------
# selftest: the two analysis functions, on synthetic records
# ---------------------------------------------------------------------------

def selftest():
    failures = [0]
    checks = [0]

    def report(name, ok, detail):
        checks[0] += 1
        print("%s %-46s %s" % ("PASS" if ok else "FAIL", name, detail))
        if not ok:
            failures[0] += 1

    n = np.arange(0, 2600)
    dt = 1.44e-11
    times = n * dt
    # The production drive cut: the drive-on window is DERIVED from it
    # ([2100, 2400) here), never hard-coded in the classifier.
    cutoff_of_record = 2400

    # (a) growing drive-on: U ramps inside [2100, 2400)
    u_grow = np.exp(0.0025 * n)
    got = drive_trace(n, times, u_grow, cutoff=cutoff_of_record)
    report("(a) growing U -> GROWING", got["verdict"] == "GROWING",
           "means %s, slope %+.3e, se %.2e -> %s"
           % ("/".join("%.4e" % v for v in got["window_means"]),
              got["slope_per_step"], got["slope_se"], got["verdict"]))

    # (a) plateauing drive-on: U flat inside [2100, 2400)
    u_flat = np.full(n.shape, 3.5e-12)
    got = drive_trace(n, times, u_flat, cutoff=cutoff_of_record)
    report("(a) plateauing U -> PLATEAU", got["verdict"] == "PLATEAU",
           "means %s, slope %+.3e, se %.2e -> %s"
           % ("/".join("%.4e" % v for v in got["window_means"]),
              got["slope_per_step"], got["slope_se"], got["verdict"]))

    # (b) decaying tail: gamma = 0.02 per step -> rate 0.02/dt 1/s
    gamma = 0.02
    cutoff = cutoff_of_record
    tail = tail_decay(n, times, np.exp(-gamma * n), cutoff=cutoff)
    want = gamma / dt
    rel = abs(tail["rate_per_s"] - want) / want
    report("(b) decaying tail -> positive rate recovered",
           tail["rate_per_s"] > 0.0 and rel < 1e-9
           and abs(tail["slope_per_step"] + gamma) < 1e-12,
           "rate %.9e 1/s (want %.9e, rel %.1e), slope %+.9f, ratio %.6e"
           % (tail["rate_per_s"], want, rel, tail["slope_per_step"],
              tail["u_ratio"]))

    # the arithmetic the rungs are labelled with
    got = dict((tag, np_per_cell(target, 6)[0]) for tag, target in TARGETS)
    peaks = dict((tag, np_per_cell(target, 6)[1]) for tag, target in TARGETS)
    ok = (abs(got["t1e-2"] - 0.7675) < 1e-4 and abs(got["t1e-4"] - 1.5351) < 1e-4
          and abs(got["t1e-6"] - 2.3026) < 1e-4
          and abs(peaks["t1e-4"] - 3.0 * got["t1e-4"]) < 1e-12)
    report("rung labels: Np/cell at 6 cells", ok,
           "/".join("%s %.4f" % (tag, got[tag]) for tag, _ in TARGETS))

    # (c)(iv) two-wave synthetic record, known |G|, alpha = 0: the headline
    # fit must recover |G| and the model-free pairs must AGREE across the span.
    beta0 = 122.1
    xs = np.linspace(4.8e-3, 112.8e-3, 406)
    g_two = 0.05
    v_two = np.exp(-1j * beta0 * xs) + g_two * np.exp(1j * beta0 * xs)
    face = 0.1157333
    head = _headline(_planes_from_v(v_two, xs), face_x=face)
    mf_two = model_free_pairs(v_two, xs)
    got_g = head["headline"]["abs_gamma_pml"]
    sp_two = mf_two["stats"]["spread"]
    ok = (abs(got_g - g_two) <= 1e-6
          and abs(head["headline"]["alpha"]) <= 1e-9
          and sp_two is not None and sp_two <= 1e-3)
    report("(c)(iv) two-wave -> |B|/|A| and a TIGHT spread", ok,
           "|B|/|A| %.9f (want %.6f), alpha %+.2e, beta %.4f, pair spread"
           " %.3e over %d pairs"
           % (got_g, g_two, head["headline"]["alpha"],
              head["headline"]["beta"], -1.0 if sp_two is None else sp_two,
              mf_two["stats"]["n_pairs"]))

    # (c)(v) the same record plus a third wave: the pair spread must BLOW UP.
    v_three = v_two + 0.03 * np.exp(1j * 0.37 * beta0 * xs)
    mf_three = model_free_pairs(v_three, xs)
    sp_three = mf_three["stats"]["spread"]
    ok = (sp_three is not None and sp_three >= 0.02
          and sp_three >= 10.0 * (sp_two or 0.0))
    report("(c)(v) + third wave -> pair spread LARGE", ok,
           "pair spread %.3e over %d pairs (two-wave %.3e, ratio %.1f)"
           % (-1.0 if sp_three is None else sp_three,
              mf_three["stats"]["n_pairs"],
              -1.0 if sp_two is None else sp_two,
              (sp_three / sp_two) if (sp_three and sp_two) else float("nan")))

    # (c)(vii) a SHORT record (60 steps, drive cut at 30 -- the --smoke length):
    # the WHOLE analysis must come back N/A with a printed reason and must NOT
    # raise.  No absolute step number is asserted anywhere in it.
    n_s = np.arange(0, 60)
    t_s = n_s * dt
    e_s = np.where(n_s < 30, np.exp(0.02 * n_s),
                   np.exp(0.6) * np.exp(-0.05 * (n_s - 30)))
    short = analyse_rung(steps=n_s, times=t_s, energies=e_s, cutoff=30, x=xs,
                         on_v=v_two, f0=65.6e9, f_target=5.827786e9,
                         smoke=True, face_x=face)
    tl_short = tail_decay(n_s, t_s, e_s, cutoff=58)
    d_sh, hs_sh, sec_sh, mf_sh = (short["drive"], short["hs"], short["sec"],
                                  short["mf"])
    # The ANALYSIS still runs on it: (a) is N/A (too few samples), but the
    # (c) fits DO produce numbers -- and the caption says they are not physics.
    ok = (d_sh["verdict"] == "N/A"
          and d_sh["slope_per_step"] is None
          and d_sh["slope_se"] is None
          and d_sh["n_samples"] == 30
          and list(d_sh["window"]) == [0, 30]
          and d_sh["reason"] is not None
          and "record too short" in d_sh["reason"]
          and short["wiring_only"] is True
          and short["caption"] is not None
          and "WIRING ONLY" in short["caption"]
          and "5.8278" in short["caption"]
          and hs_sh["abs_gamma_pml"] is not None
          and abs(hs_sh["abs_gamma_pml"] - g_two) <= 1e-6
          and hs_sh["db"] is not None
          and sec_sh["abs_gamma_face"] is not None
          and sec_sh["envelope_pairs_plane_voltage"]["spread"] is not None
          and mf_sh["stats"]["n_pairs"] >= 2
          and mf_sh["stats"]["spread"] is not None
          and tl_short["reason"] is not None
          and tl_short["rate_per_s"] is None)
    report("(c)(vii) 60-step record -> NUMBERS + WIRING ONLY caption", ok,
           "drive %s (%s), |G| %s (want %.6f), %d pairs, caption %r"
           % (d_sh["verdict"], d_sh["reason"],
              _fmt(hs_sh["abs_gamma_pml"]), g_two,
              mf_sh["stats"]["n_pairs"], short["caption"][:38]))

    # (c)(viii) a FULL-length record (3750 steps, cut 2400): the SAME call must
    # give the real numbers -- a window DERIVED as [2100, 2400), GROWING, a real
    # tail rate, the known |G| recovered.  Length is the only difference.
    n_p = np.arange(0, 3750)
    t_p = n_p * dt
    e_p = np.where(n_p < 2400, np.exp(0.0015 * n_p),
                   np.exp(3.6) * np.exp(-0.02 * (n_p - 2400)))
    full = analyse_rung(steps=n_p, times=t_p, energies=e_p, cutoff=2400, x=xs,
                        on_v=v_two, f0=5.827786e9, f_target=5.827786e9,
                        smoke=False, face_x=face)
    d_fu, tl_fu, mf_fu = full["drive"], full["tail"], full["mf"]
    g_fu = full["hs"]["abs_gamma_pml"]
    ok = (not full["wiring_only"]
          and list(d_fu["window"]) == [2100, 2400]
          and d_fu["n_samples"] == 300
          and d_fu["verdict"] == "GROWING"
          and d_fu["slope_per_step"] is not None
          and tl_fu["reason"] is None
          and tl_fu["rate_per_s"] is not None
          and g_fu is not None
          and abs(g_fu - g_two) <= 1e-6
          and mf_fu["stats"]["n_pairs"] >= 2
          and mf_fu["stats"]["spread"] is not None)
    report("(c)(viii) 3750-step record -> real numbers", ok,
           "window %s, %d samples, %s (slope %s), |G| %s (want %.6f),"
           " tail rate %s, %d pairs"
           % (list(d_fu["window"]), d_fu["n_samples"], d_fu["verdict"],
              _fmt(d_fu["slope_per_step"]), _fmt(g_fu), g_two,
              _fmt(tl_fu["rate_per_s"]), mf_fu["stats"]["n_pairs"]))

    # (d) THE PAYLOAD THE RUNG WRITES.  Built through the SAME helpers the
    # smoke rung uses -- install_layer fills ``record`` exactly as it does in
    # run_rung, cc and all -- and then it must go through ``json.dumps`` with
    # NO ``default=`` hook at all.  This is the regression that would have
    # caught the CellComplex at payload["layer"]["forwarded"]["cc"] without
    # a 17-minute host run.  The synthetic ``cc`` is a real OBJECT, not a
    # number: that is the whole point of it.
    class _SyntheticCellComplex(object):
        n_edges = 871200
        n_faces = 900000

    class _SyntheticLayer(object):
        def __init__(self, target, thickness_cells, order, axes, walls):
            self.target = target
            self.thickness_cells = thickness_cells
            self.order = order
            self.axes = axes
            self.walls = walls
            self.d = dict((ax, 6.0) for ax in axes)
            self.sigma_max = dict((ax, 1.0e4) for ax in axes)
            self.sigma_e = np.full(4, 1.0e4)

    class _SyntheticStudies(object):
        """Only what install_layer touches: the module-global ``PML``."""

        @staticmethod
        def PML(grid, thickness_cells=20, order=2, target=1e-4,
                axes=("x", "y"), cc=None, walls=None, audit=None):
            return _SyntheticLayer(abs(float(target)), int(thickness_cells),
                                   int(order), tuple(axes),
                                   tuple(walls or ()))

    record = {}
    js_syn = np.arange(xs.size, dtype=int)
    cap = StationCapture(module=None, js=js_syn, j_centre=30, n_sub=1,
                         nsteps=3750, n_warm=2400, f_target=full["f_target"],
                         on_window=(2100, 2400), tail_window=(2400, 3750))
    cap.f0, cap.dt, cap.n_acc = full["f0"], dt, 1350
    cap.on_v, cap.tail_v = v_two, v_two
    cap.n_on = cap.n_tail = 1350
    geometry = dict(nx=440, ny=60, nz=33, cell=5.7e-4, h=1e-3, n_sub=1,
                    n_pml=12, j_strip=(28, 32), j_centre=30, n_acc=1350,
                    f=full["f0"], f_target=full["f_target"], keep_slice=True,
                    load_station_excluded=False,
                    station_cells=[int(v) for v in js_syn],
                    station_fit_span_m=0.108, loads=("none",),
                    n_edges=_SyntheticCellComplex.n_edges)
    proof = dict(tail_rel_dev=1.67e-16, tail_rel_dev_per_station=0.0,
                 tail_n_stations=int(xs.size), tail_window=[2400, 3750],
                 station_cells_match=True, f0=full["f0"],
                 f_dump=float(geometry["f"]), f_rel=0.0, n_tail=1350,
                 n_acc_expected=1350, x_first_m=float(xs[0]),
                 x_last_m=float(xs[-1]))
    with contextlib.redirect_stdout(io.StringIO()):     # install_layer talks
        install_layer(_SyntheticStudies, TARGET_BY_TAG["t1e-4"], record)
        _SyntheticStudies.PML(
            grid=None, thickness_cells=int(geometry["n_pml"]), order=PML_ORDER,
            target=TARGET_BY_TAG["t1e-4"], axes=("x", "y"),
            cc=_SyntheticCellComplex(),
            walls=("xmin", "xmax", "ymin", "ymax", "zmin", "zmax"),
            audit=False)
    # The payload is built by the SAME helper report_rung calls, so this test
    # cannot drift from the real run: a key added there is here too.
    payload = _jsonable(rung_payload(
        tag="t1e-4", target=TARGET_BY_TAG["t1e-4"], smoke=True, audit=False,
        nsteps=3750, drive_cutoff=2400,
        cells=(int(geometry["nx"]) * int(geometry["ny"])
               * int(geometry["nz"])),
        wall_clock_s=1.0, geometry=geometry, layer=record,
        drive=full["drive"], tail=full["tail"], hs=full["hs"],
        mf=full["mf"], sec=full["sec"], proof=proof, capture=cap,
        js=js_syn, x_meas=xs, planes_npz="s1_t1e-4_planes.npz",
        energy_csv="s1_t1e-4_energy.csv"))

    def _markers(node):
        """Every NAME MARKER string the sanitiser had to substitute."""
        if isinstance(node, str):
            return [node] if node.startswith("<") and node.endswith(">") \
                and ": " in node else []
        if isinstance(node, dict):
            return sum([_markers(v) for v in node.values()], [])
        if isinstance(node, list):
            return sum([_markers(v) for v in node], [])
        return []

    try:
        text = json.dumps(payload)              # NO default=: that is the test
        err = None
    except (TypeError, ValueError) as exc:
        text, err = "", str(exc)
    hit = _markers(payload)
    report("(d) rung payload -> json.dumps, NO default hook",
           err is None and not hit,
           "%s, %d chars, %s; cc recorded as %r"
           % ("OK" if err is None else "FAILED: " + err, len(text),
              "no object reached the marker net" if not hit
              else "MARKERS %r" % (hit,), record["forwarded"]["cc"]))

    # (e) the sanitiser's own rules: a complex keeps BOTH parts, a numpy
    # scalar becomes a python one, a set/tuple becomes a list, a non-string
    # key is stringified, and an unknown object becomes a MARKER -- never a
    # float() call, never a raise.
    san = _jsonable({"z": np.complex128(1.0 - 2.5j), "n": np.int64(7),
                     "arr": np.array([1.0, 2.0]), "s": {3.5, 4.5},
                     "cc": _SyntheticCellComplex(), "tup": (1, 2),
                     3: {4: 5}, "nested": [{"v": np.float32(0.5)}]})
    ok = (san["z"] == {"re": 1.0, "im": -2.5}
          and isinstance(san["cc"], str) and san["cc"].startswith("<")
          and isinstance(san["n"], int) and san["n"] == 7
          and san["arr"] == [1.0, 2.0] and san["s"] == [3.5, 4.5]
          and san["tup"] == [1, 2] and san["3"] == {"4": 5}
          and san["nested"][0]["v"] == 0.5)
    report("(e) sanitiser: complex keeps im, unknown -> marker", ok,
           "z %r, n %r, cc %r" % (san["z"], san["n"], san["cc"]))

    # (f) the TONE report: NONE of it is a gate, but both of its printed claims
    # must still be TRUE -- ``f_drive * n_acc * dt`` is a whole number of cycles
    # (that is what snapping buys), and the raw-trace FFT must FIND the drive
    # tone while REJECTING one that is 10% away.  The 10% direction is the one
    # that matters: an estimator that always answered "f_drive" would pass the
    # first check and fail this one.
    dt_t = 5.0841998e-13                       # this record's time step
    n_t = 1350                                 # its accumulation window
    f_drv = 4.0 / (n_t * dt_t)                 # 4 cycles: the snapped tone
    idx_t = np.arange(0, n_t)
    tn = tone_report(f_drv, 6.0e9, dt=dt_t,
                     trace=np.sin(2.0 * np.pi * f_drv * idx_t * dt_t) + 0.35)
    tb = tone_report(f_drv, 6.0e9, dt=dt_t,
                     trace=(np.sin(2.0 * np.pi * (f_drv * 1.10) * idx_t * dt_t)
                            + 0.35))
    cyc = tn["cycles"]
    report("(f) tone: FFT finds the drive tone on the record's window",
           tn["fft"] is not None and abs(tn["fft"]["dev"]) < 1e-2
           and abs(cyc - round(cyc)) < 1e-9,
           "f_drive %.9f GHz, f_drive*n*dt %.9f cycles, bin %.6f GHz, FFT %s"
           % (tn["f_drive_ghz"], cyc, tn["bin_hz"] / 1e9,
              "n/a" if tn["fft"] is None
              else "%.6f GHz (%+.4f%%)" % (tn["fft"]["f_ghz"],
                                           100.0 * tn["fft"]["dev"])))
    report("(f) tone: the same trace 10% mistuned is NOT found",
           tb["fft"] is not None and abs(tb["fft"]["dev"]) > 5e-2,
           "FFT of a %.6f GHz sinusoid read as %s"
           % (1.10 * f_drv / 1e9,
              "n/a" if tb["fft"] is None
              else "%.6f GHz (%+.4f%%)" % (tb["fft"]["f_ghz"],
                                            100.0 * tb["fft"]["dev"])))
    # No trace / no dt / too few samples / a DC-only trace: the FFT half of the
    # report must print WHY and must never raise -- the smoke ladder and any
    # CSV-only analysis take exactly these paths.
    miss = [tone_report(f_drv, 6.0e9, trace=t, dt=d)
            for t, d in ((None, dt_t), (np.sin(idx_t) + 0.35, None),
                         (np.sin(idx_t)[:5] + 0.35, dt_t),
                         (np.zeros(64), dt_t))]
    report("(f) tone: no trace/no dt/short/all-zero -> reason, never raises",
           all(m["fft"] is None and isinstance(m["fft_reason"], str)
               and m["fft_reason"] for m in miss),
           "; ".join("%r" % (m["fft_reason"],) for m in miss))
    # The path the ladder takes when it has no trace: it must still return a
    # tone report (FFT N/A), and the REQUEST offset -- the number the old gate
    # aborted on -- must be REPORTED, not raised.
    sm_tone = analyse_rung(steps=n_s, times=t_s, energies=e_s, cutoff=30, x=xs,
                           on_v=v_two, f0=f_drv, f_target=6.0e9, smoke=True,
                           face_x=face)["tone"]
    # ... and the PRINTED block must format for BOTH ends of the range: a
    # complete report and one whose every optional field is None (no trace, no
    # dt, no target).  Formatting is the one place a None can still bite.
    try:
        lines_none = tone_lines(tone_report(f_drv, 0.0))
        lines_full = tone_lines(tn)
        err = None
    except (TypeError, ValueError) as exc:
        lines_none, lines_full, err = [], [], str(exc)
    report("(f) tone: the printed block formats with every field None",
           err is None and len(lines_none) == 4 and len(lines_full) == 4
           and all(isinstance(s, str) for s in lines_none + lines_full)
           and all("n/a" in s for s in lines_none[1:]),
           err if err is not None
           else "%d/%d lines; N/A end: %r"
                % (len(lines_none), len(lines_full), lines_none[1:]))
    report("(f) tone: analyse_rung without a trace -> report, FFT N/A",
           sm_tone["fft"] is None and bool(sm_tone["fft_reason"])
           and sm_tone["n"] == 0 and sm_tone["cycles"] is None
           and abs(sm_tone["request_offset"] + 2.870229e-2) < 1.0e-6,
           "n %d, fft %r, reason %r, REQUEST %+.4f%% (printed, not gated)"
           % (sm_tone["n"], sm_tone["fft"], sm_tone["fft_reason"],
              100.0 * sm_tone["request_offset"]))

    # (g) THE CAPTURE, round trip and all.  A rung writes its station record
    # to disk BEFORE it analyses anything, and --from-capture re-analyses
    # from that file alone: a harness bug in the analysis then costs 2 s
    # instead of a 7-minute solve.  That is only true if the round trip is
    # EXACT, so this builds a capture in a tempfile, reads it back, and runs
    # the REAL report_rung twice -- once on the in-memory record, once via
    # run_capture on the file.  The two payloads must differ in
    # wall_clock_s and in nothing else.  The last two checks are the error
    # paths a hand-edited or truncated npz takes: a bare KeyError there
    # would be a bug hunt on a 7-minute record.
    import shutil
    tmp = tempfile.mkdtemp(prefix="s1_capture_")
    try:
        js_g = np.arange(xs.size, dtype=int)
        cap_g = StationCapture(
            module=None, js=js_g, j_centre=30, n_sub=6, nsteps=3750,
            n_warm=2400, f_target=full["f_target"],
            on_window=(2100, 2400), tail_window=(2400, 3750))
        cap_g.f0, cap_g.dt, cap_g.n_acc = full["f0"], dt, 1350
        cap_g.on_v, cap_g.tail_v = v_two, v_two
        trace_g = np.sin(2.0 * np.pi * full["f0"] * np.arange(300) * dt) + 0.4
        cap_g.on_real = [float(v) for v in trace_g]
        cap_g.n_on, cap_g.n_tail = 300, 1350
        geom_cap = dict(nx=440, ny=60, nz=33, n_pml=6, h=0.0016, n_sub=6,
                        j_centre=30, n_acc=1350, f=full["f0"],
                        f_target=full["f_target"],
                        station_cells=[int(v) for v in js_g])
        cap_path = os.path.join(tmp, "s1_t1e-4_capture.npz")
        with contextlib.redirect_stdout(io.StringIO()):    # it talks
            write_capture(cap_path, x=xs, js=js_g, capture=cap_g,
                          geometry=geom_cap)
        back = read_capture(cap_path)
        bc, bg, bx = back["capture"], back["geometry"], back["x"]
        ok = (np.array_equal(bx, xs)
              and np.array_equal(bc.on_v, cap_g.on_v)
              and np.array_equal(bc.tail_v, cap_g.tail_v)
              and np.array_equal(bc.js, js_g)
              and bc.on_real == cap_g.on_real
              and bc.f0 == cap_g.f0 and bc.dt == cap_g.dt
              and bc.n_acc == cap_g.n_acc and bc.n_on == cap_g.n_on
              and bc.n_tail == cap_g.n_tail
              and bc.nsteps == cap_g.nsteps and bc.n_warm == cap_g.n_warm
              and bc.j_centre == cap_g.j_centre
              and bc.n_sub == cap_g.n_sub
              and bc.f_target == cap_g.f_target
              and bc.on_window == cap_g.on_window
              and bc.tail_window == cap_g.tail_window
              and bg == geom_cap)
        report("(g) capture round trip: every array identical", ok,
               "%d stations, n_on %d, n_tail %d, geometry %d keys, %d"
               " bytes"
               % (bx.size, bc.n_on, bc.n_tail, len(bg),
                  os.path.getsize(cap_path)))

        # The energy log is a SIBLING of the capture (the (a)/(b) windows are
        # read from it), and the planes dump is left ABSENT on purpose: both
        # runs then take the n/a proof branch and every key still matches.
        csv_g = os.path.join(tmp, "s1_t1e-4_energy.csv")
        np.savetxt(csv_g, np.column_stack([n_p, t_p, e_p]), delimiter=",",
                   header="step,t_s,energy_J", comments="",
                   fmt=["%d", "%.12e", "%.12e"])
        cells_g = (int(geom_cap["nx"]) * int(geom_cap["ny"])
                   * int(geom_cap["nz"]))
        planes_g = os.path.join(tmp, "s1_t1e-4_planes.npz")
        with contextlib.redirect_stdout(io.StringIO()):
            mem_path = report_rung(
                tag="t1e-4", target=TARGET_BY_TAG["t1e-4"], smoke=False,
                audit=False, nsteps=3750, cutoff=2400, cells=cells_g,
                elapsed=1.0, geometry=geom_cap, layer={}, capture=cap_g,
                js=js_g, x_meas=xs, planes_path=planes_g, csv_path=csv_g,
                json_path=os.path.join(tmp, "mem", "s1_t1e-4_result.json"))
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            disk_path = run_capture(cap_path,
                                    out_dir=os.path.join(tmp, "disk"))
        with open(mem_path, "r", encoding="utf-8") as handle:
            mem = json.load(handle)
        with open(disk_path, "r", encoding="utf-8") as handle:
            disk = json.load(handle)
        diff = sorted(key for key in set(mem) | set(disk)
                      if key != "wall_clock_s"
                      and mem.get(key) != disk.get(key))
        banner = "re-analysis only: solve skipped" in buf.getvalue()
        ok = (not diff and banner
              and mem["wall_clock_s"] == 1.0
              and disk["wall_clock_s"] == 0.0
              and abs(mem["headline_pml"]["abs_gamma_pml"] - g_two) <= 1e-6)
        report("(g) --from-capture: same analysis, same json", ok,
               "%s; %d keys, wall_clock_s %g/%g, |G| %s, banner %s"
               % ("identical but wall_clock_s" if not diff
                  else "DIFF %r" % (diff,), len(mem),
                  mem["wall_clock_s"], disk["wall_clock_s"],
                  _fmt(mem["headline_pml"]["abs_gamma_pml"]),
                  "found" if banner else "MISSING"))

        # (g) the two error paths, on hand-built npz files
        raw = dict(
            x=xs, on_v=cap_g.on_v, on_real=np.asarray(cap_g.on_real),
            tail_v=cap_g.tail_v, js=js_g, f0=cap_g.f0, dt=cap_g.dt,
            n_on=cap_g.n_on, n_tail=cap_g.n_tail, n_acc=cap_g.n_acc,
            on_window=np.asarray(cap_g.on_window, dtype=int),
            tail_window=np.asarray(cap_g.tail_window, dtype=int),
            geometry=json.dumps(_jsonable(dict(geom_cap))))
        miss_path = os.path.join(tmp, "s1_g_missing_capture.npz")
        np.savez(miss_path,
                 **dict((k, v) for k, v in raw.items() if k != "tail_v"))
        err_miss = None
        try:
            read_capture(miss_path)
        except ValueError as exc:
            err_miss = str(exc)
        report("(g) capture missing a key -> ValueError names it",
               err_miss is not None
               and err_miss.startswith("--from-capture: ")
               and "tail_v" in err_miss, "%s" % (err_miss,))
        rank_raw = dict(raw)
        rank_raw["on_v"] = np.asarray(cap_g.on_v).reshape(1, -1)
        rank_path = os.path.join(tmp, "s1_g_rank_capture.npz")
        np.savez(rank_path, **rank_raw)
        err_rank = None
        try:
            read_capture(rank_path)
        except ValueError as exc:
            err_rank = str(exc)
        report("(g) capture rank-2 key -> ValueError names it",
               err_rank is not None and "'on_v'" in err_rank
               and "1-D" in err_rank and "rank 2" in err_rank,
               "%s" % (err_rank,))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # (h) the ENVELOPE block: a KNOWN reflection must come back from the
    # ripple (small-reflection |B|/|A| ~ ripple_pp/2), and a record with NO
    # reflection must SAY why it holds no extremum instead of raising.  Same
    # maths and same printer the rung uses.
    v_env = np.exp(-1j * beta0 * xs) + g_two * np.exp(1j * beta0 * xs)
    env_known = envelope_reading(v_env, xs, beta=beta0)
    got_bound = env_known["implied_gamma"]
    v_flat = np.exp(-1j * beta0 * xs)
    env_flat = envelope_reading(v_flat, xs, beta=beta0)
    buf = io.StringIO()
    err_h = None
    try:
        with contextlib.redirect_stdout(buf):
            print("\n".join(envelope_lines(env_flat)))
    except (TypeError, ValueError) as exc:
        err_h = str(exc)
    text_h = buf.getvalue()
    ok = (got_bound is not None and 0.5 * g_two <= got_bound <= 2.0 * g_two
          and env_known["floor"] is not None
          and env_known["pairs"] is not None
          and env_known["pairs"]["stats"]["n_pairs"] >= 2
          and err_h is None and env_flat["pairs"] is None
          and env_flat["implied_gamma"] is not None
          and "no extremum clears a 0.1% prominence floor, so the envelope"
              " ripple is below that" in text_h)
    report("(h) envelope: known |B|/|A| from the ripple + empty->no extremum",
           ok, "|B|/|A| %.6f -> ripple bound %.6e (want %.6f); |B|/|A| 0 ->"
               " bound %.6e, %d max/%d min at floor 0, reason %r"
               % (g_two, -1.0 if got_bound is None else got_bound, g_two,
                  -1.0 if env_flat["implied_gamma"] is None
                  else env_flat["implied_gamma"],
                  env_flat["sweep"][0]["n_max"], env_flat["sweep"][0]["n_min"],
                  err_h or "printed, not raised"))

    # (i) the ENVELOPE's BOUND has a PREMISE: |B|/|A| ~ ripple_pp/2 is first
    # order in the ripple.  Handed a pure monotone DECAY over the span -- the
    # shape the t1e-4 drive-on record actually has (alpha ~ 5.773 1/m, no
    # interior turning point) -- the peak-to-peak range is not a ripple, so
    # the bound must come back VOID instead of quoting a |Gamma| the record
    # cannot support.  The FLAT record of (h) stays quoted.
    alpha_mono = 5.773
    v_decay = np.exp(-alpha_mono * xs) * np.exp(-1j * beta0 * xs)
    env_decay = envelope_reading(v_decay, xs, beta=beta0)
    got_decay = env_decay["implied_gamma"]
    buf = io.StringIO()
    err_i = None
    try:
        with contextlib.redirect_stdout(buf):
            print("\n".join(envelope_lines(env_decay)))
    except (TypeError, ValueError) as exc:
        err_i = str(exc)
    text_i = buf.getvalue()
    report("(i) envelope: monotone decay -> BOUND VOID, no |Gamma| quoted",
           err_i is None and got_decay is not None
           and got_decay > SMALL_RIPPLE_GAMMA
           and env_decay["pairs"] is None
           and "BOUND: VOID" in text_i
           and "implied |Gamma| = " not in text_i,
           "alpha %.3f 1/m -> ripple_pp %.4f%%, ripple_pp/2 %.6e (void above"
           " %.1e), %d extrema at floor 0; bound %s"
           % (alpha_mono, 100.0 * (env_decay["ripple"] or 0.0), got_decay,
              SMALL_RIPPLE_GAMMA, env_decay["sweep"][0]["n_max"]
              + env_decay["sweep"][0]["n_min"],
              "VOID" if "BOUND: VOID" in text_i else "QUOTED/other"))

    print("selftest: %d check(s), %d failed" % (checks[0], failures[0]))
    return 0 if failures[0] == 0 else 1


# ---------------------------------------------------------------------------
# cli
# ---------------------------------------------------------------------------

def _tags(text):
    out = []
    for piece in str(text).replace(",", " ").split():
        key = piece.strip().lower()
        if key in TARGET_BY_TAG:
            out.append(key)
            continue
        for tag, target in TARGETS:
            if abs(float(key) - target) <= 1e-15 * target:
                out.append(tag)
                break
        else:
            raise SystemExit("--target %r is not one of %r"
                             % (piece, [t for t, _ in TARGETS]))
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Stage 1: does the PML's measured reflection fall as its"
                    " target is tightened at a FIXED mesh?")
    parser.add_argument("--target", metavar="T", default=None,
                        help="one rung: 1e-2, 1e-4 or 1e-6 (tags t1e-2, t1e-4,"
                             " t1e-6).  Omit for all three.")
    parser.add_argument("--selftest", action="store_true",
                        help="synthetic checks of the drive-on trace, the tail"
                             " decay and the rung labels; no solve")
    parser.add_argument("--smoke", action="store_true",
                        help="%d steps, drive cut at %d, through the FULL real"
                             " solve path: wiring only, never a result"
                             % (SMOKE_NSTEPS, SMOKE_CUT))
    parser.add_argument("--force", action="store_true",
                        help="re-run a rung whose json already exists")
    parser.add_argument("--audit", action="store_true",
                        help="build the layer with audit on -- emfit/evolve.py:"
                             "528-533 then disables the compiled kernel"
                             " (default OFF)")
    parser.add_argument("--tag", metavar="TAG", default=None,
                        help="override the rung's artefact tag")
    parser.add_argument("--out-dir", metavar="PATH", default=None,
                        help="artefact directory (default %s)" % OUT_DIR)
    parser.add_argument("--from-capture", metavar="PATH", default=None,
                        help="re-analyse an existing s1_<tag>_capture.npz"
                             " plus its _energy.csv sibling: NO solve, no"
                             " mesh, no kernel -- the same report and json"
                             " the live rung writes (needs --tag only if"
                             " the file name does not carry one)")
    args = parser.parse_args(argv)

    if args.selftest:
        return selftest()
    if args.from_capture:
        try:
            return 0 if _ok(run_capture(args.from_capture, tag=args.tag,
                                        smoke=args.smoke,
                                        out_dir=args.out_dir)) else 1
        except ValueError as exc:
            parser.error(str(exc))          # exit 2, message on stderr
    if args.target:
        tags = _tags(args.target)
    else:
        tags = [tag for tag, _ in TARGETS]
    if args.tag:
        if len(tags) != 1:
            raise SystemExit("--tag names ONE rung; got %r" % (tags,))
        target, tag = TARGET_BY_TAG[tags[0]], args.tag
        return 0 if _ok(run_rung(target, tag=tag, smoke=args.smoke,
                                 force=args.force, audit=args.audit,
                                 out_dir=args.out_dir)) else 1
    return run_ladder(tags, smoke=args.smoke, force=args.force,
                      audit=args.audit, out_dir=args.out_dir)


def _ok(path):
    return bool(path) and os.path.exists(path)


if __name__ == "__main__":
    sys.exit(main())
