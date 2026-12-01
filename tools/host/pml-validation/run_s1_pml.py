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
step), ``out/s1_<tag>_result.json``, ``out/s1_ladder.json``.  Stage-1(c)
keys can be added to those json payloads without touching (a) or (b).
"""

import argparse
import json
import os
import sys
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

#: The drive-on trace reads U over [2100, 2400) in three 100-step windows.
DRIVE_WINDOW = (2100, 2400)
#: The drive-on STATION accumulation opens here and closes at the drive cut
#: (2400 for a full run): late in the ramp, and 1350 steps long -- the same
#: number of steps the transform window holds, so the two windows are shot
#: with the same exposure.
ON_WINDOW_START = 1050
DRIVE_WIDTH = 100
#: A window-mean slope counts as GROWING above this many of its own sigma.
DRIVE_SIGMA = 3.0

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

def _drive_windows(window=DRIVE_WINDOW, width=DRIVE_WIDTH):
    lo, hi = int(window[0]), int(window[1])
    bounds = [(lo + k * int(width), lo + (k + 1) * int(width)) for k in range(3)]
    if bounds[-1][1] != hi:
        raise ValueError("window %r is not 3 x %d steps" % (window, width))
    return bounds


def drive_trace(steps, times, energies, *, window=DRIVE_WINDOW,
                width=DRIVE_WIDTH, sigma=DRIVE_SIGMA):
    """Classify the drive-on record GROWING or PLATEAU.

    RULE (stated, because a classifier needs one): take the mean of U over
    each of the three 100-step windows in [2100, 2400), fit a straight line
    to those three means against step centre, and call the record GROWING if
    that slope exceeds ``sigma`` (3) times the fit's own slope standard
    error, else PLATEAU.  A perfectly flat triple has slope 0 and
    ``se = 0``, which is PLATEAU; a clean exponential ramp has a slope many
    sigma above zero, which is GROWING.

    Physics: a lossless closed box has no steady state at all, so PLATEAU is
    the signature of something actually absorbing -- this trace sets up the
    reading of the tail, it does not grade the reflection.
    """
    steps = np.asarray(steps, dtype=float).ravel()
    u = np.asarray(energies, dtype=float).ravel()
    bounds = _drive_windows(window, width)
    means = []
    for lo, hi in bounds:
        sel = (steps >= lo) & (steps < hi)
        if not np.any(sel):
            raise ValueError("no samples in drive-on window [%d, %d)" % (lo, hi))
        means.append(float(np.mean(u[sel])))
    x = np.array([0.5 * (lo + hi) for lo, hi in bounds], dtype=float)
    y = np.array(means, dtype=float)
    slope, intercept = np.polyfit(x, y, 1)
    resid = y - (slope * x + intercept)
    sxx = float(np.sum((x - x.mean()) ** 2))
    dof = max(len(x) - 2, 1)
    se = float(np.sqrt(float(np.sum(resid ** 2)) / dof / sxx)) if sxx else 0.0
    verdict = "GROWING" if float(slope) > float(sigma) * se else "PLATEAU"
    return dict(window=list(window), width=int(width), window_means=means,
                slope_per_step=float(slope), slope_se=float(slope_se_or(se)),
                sigma_k=float(sigma), verdict=verdict,
                rule="GROWING iff slope > %g * se(slope) on the three 100-step"
                     " window means of [%d, %d)" % (sigma, window[0], window[1]))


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
    """
    steps = np.asarray(steps, dtype=float).ravel()
    times = np.asarray(times, dtype=float).ravel()
    u = np.asarray(energies, dtype=float).ravel()
    sel = steps >= float(cutoff)
    s, t, uu = steps[sel], times[sel], u[sel]
    if s.size < 3:
        raise ValueError("only %d samples at or after step %d"
                         % (int(s.size), int(cutoff)))
    ok = uu > 0.0
    if int(np.sum(ok)) < 3:
        raise ValueError("fewer than 3 positive energies after step %d"
                         % int(cutoff))
    slope, intercept = np.polyfit(s[ok], np.log(uu[ok]), 1)
    dstep = float(s[-1] - s[0])
    dt_s = float((t[-1] - t[0]) / dstep) if dstep else float("nan")
    rate = -float(slope) / dt_s if dt_s else float("nan")
    u_cutoff, u_end = float(uu[0]), float(uu[-1])
    return dict(cutoff=int(cutoff), n_samples=int(s.size),
                n_positive=int(np.sum(ok)), dt_s=dt_s,
                slope_per_step=float(slope), rate_per_s=float(rate),
                u_cutoff=u_cutoff, u_end=u_end,
                u_ratio=float(u_end / u_cutoff) if u_cutoff else float("inf"),
                absorbed_power_at_cutoff_w=float(rate * u_cutoff),
                formula="rate = -slope_per_step/dt_s;"
                        " P_abs = -dU/dt = rate*U(cutoff)")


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
        forwarded = dict(thickness_cells=int(thickness_cells),
                         order=int(order), axes=tuple(axes),
                         walls=None if walls is None else tuple(walls),
                         cc=cc, audit=audit)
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
        phase = np.exp(-2.0j * np.pi * self.f0 * n * self.dt)
        v = phase * pl_ez[self.js, self.j_centre, :self.n_sub].sum(axis=1)
        if in_on:
            self.on_v = self.on_v + v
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


def model_free_pairs(v, x):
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
    """
    from plane_voltage import local_extrema
    v = np.asarray(v, dtype=complex).ravel()
    x = np.asarray(x, dtype=float).ravel()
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
    on_start = max(0, cutoff // 2) if smoke else int(ON_WINDOW_START)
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
# one rung, end to end
# ---------------------------------------------------------------------------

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

    # (a) drive-on trace
    steps_log, times_log, energy_log = _read_energy_log(csv_path)
    drive = drive_trace(steps_log, times_log, energy_log)
    print("(a) drive-on [%d, %d): window means %s"
          % (drive["window"][0], drive["window"][1],
             " / ".join("%.6e" % v for v in drive["window_means"])))
    print("    slope %+.6e per step, se %.3e, %g*se %.3e -> %s"
          % (drive["slope_per_step"], drive["slope_se"], drive["sigma_k"],
             drive["sigma_k"] * drive["slope_se"], drive["verdict"]))
    print("    rule: %s" % drive["rule"])

    # (b) tail decay
    tail = tail_decay(steps_log, times_log, energy_log, cutoff=cutoff)
    print("(b) tail [%d, %d): U %.6e -> %.6e (ratio %.6e) over %.6e s;"
          " rate %.6g 1/s, P_abs %.6e W"
          % (tail["cutoff"], int(steps_log[-1]), tail["u_cutoff"], tail["u_end"],
             tail["u_ratio"], tail["dt_s"] * (steps_log[-1] - tail["cutoff"]),
             tail["rate_per_s"], tail["absorbed_power_at_cutoff_w"]))
    print("    formula: %s" % tail["formula"])

    # ---- Stage 1(c): the DRIVE-ON station record --------------------------
    # The abscissa is the SNAPPED station grid studies itself dumps --
    # ``station_x = js * cell`` (studies.py:3430) -- so every fit below sits on
    # the same grid as the record it is proved against.
    x_meas = _station_x_cells(cfg, js)
    cell = float(cfg["h"]) / float(cfg["n_sub"])
    face_x = (int(geometry["nx"]) - int(cfg["n_pml"])) * cell
    tiny = np.finfo(float).tiny

    # (c)(i) PROOF: on the window the two share, the hook IS the dump --------
    from plane_voltage import plane_voltage
    v_dump = plane_voltage(_load_planes(planes_path),
                           j_centre=int(geometry["j_centre"]),
                           n_sub=int(geometry["n_sub"]))
    scale = float(np.max(np.abs(v_dump))) if v_dump.size else 0.0
    dev = np.abs(capture.tail_v - v_dump)
    rel_peak = float(np.max(dev) / (scale if scale else tiny))
    rel_station = float(np.max(dev / np.maximum(np.abs(v_dump), tiny)))
    station_cells_match = bool(np.array_equal(
        np.asarray(js, dtype=int),
        np.asarray(geometry["station_cells"], dtype=int)))
    f_rel = abs(float(capture.f0) - float(geometry["f"])) / abs(
        float(geometry["f"]))
    proof = dict(tail_rel_dev=rel_peak, tail_rel_dev_per_station=rel_station,
                 tail_n_stations=int(v_dump.size),
                 tail_window=list(capture.tail_window),
                 station_cells_match=station_cells_match,
                 f0=float(capture.f0), f_dump=float(geometry["f"]),
                 f_rel=float(f_rel), n_tail=int(capture.n_tail),
                 n_acc_expected=int(geometry["n_acc"]),
                 x_first_m=float(x_meas[0]), x_last_m=float(x_meas[-1]))
    print("(c) PROOF  the hook vs the dumped planes on [%d, %d): %d stations,"
          " max|dV| / max|V| = %.3e (worst station %.3e)"
          % (capture.tail_window[0], capture.tail_window[1], v_dump.size,
             rel_peak, rel_station))
    print("    station cells == geometry: %s; f0 %.12e vs dumped %.12e"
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
    assert rel_peak <= 1e-6, (
        "the capture is not the dump: max|dV|/max|V| = %.3e > 1e-6" % rel_peak)

    # (c)(ii) HEADLINE: |B|/|A| from the DRIVE-ON record ONLY ---------------
    head = _headline(_planes_from_v(capture.on_v, x_meas), face_x=face_x)
    hs, sec = head["headline"], head["secondary"]
    print("(c) HEADLINE |Gamma_PML| = |B|/|A| = %.6e  (|A| %.6e, |B| %.6e)"
          " = %+.2f dB"
          % (hs["abs_gamma_pml"], hs["amp_forward"], hs["amp_backward"],
             hs["db"]))
    print("    two-wave fit of the DRIVE-ON record [%d, %d), %d steps;"
          " beta %.6f rad/m, residual two-wave %.3e (one-wave %.3e)"
          % (capture.on_window[0], capture.on_window[1], int(capture.n_on),
             hs["beta"], hs["residual_two_wave"], hs["residual_one_wave"]))
    print("    alpha %.6f 1/m -- ESTIMATOR QUALITY METER, not a loss"
          " measurement (interior is vacuum, the Yee update is exactly"
          " lossless, true alpha == 0)" % hs["alpha"])

    # (c)(iii) MODEL-FREE: (M-m)/(M+m) at every adjacent max/min pair -------
    mf = model_free_pairs(capture.on_v, x_meas)
    st = mf["stats"]
    print("(c) MODEL-FREE |G| = (M-m)/(M+m), every adjacent max/min pair --"
          " de-embedding-free and alpha-free:")
    for p in mf["pairs"]:
        print("      z %10.6f mm   max %.6e @ %10.6f mm   min %.6e @"
              " %10.6f mm   |G| %.6e"
              % (p["z"] * 1e3, p["max_value"], p["z_max"] * 1e3,
                 p["min_value"], p["z_min"] * 1e3, p["abs_gamma"]))
    if st["n_pairs"] >= 2:
        zs = np.asarray([p["z"] for p in mf["pairs"]], dtype=float)
        gs = np.asarray([p["abs_gamma"] for p in mf["pairs"]], dtype=float)
        slope = float(np.polyfit(zs, gs, 1)[0])
        print("    trend over the span: %.3f -> %.3f mm, |G| %.6e -> %.6e,"
              " least-squares slope %+.3e per m (%s with z)"
              % (zs[0] * 1e3, zs[-1] * 1e3, gs[0], gs[-1], slope,
                 "rising" if slope > 0 else "falling"))
    if st["n_pairs"]:
        print("    SPREAD %.6e  (max %.6e - min %.6e; std %.6e, mean %.6e,"
              " %d pairs)"
              % (st["spread"], st["high"], st["low"], st["std"], st["mean"],
                 st["n_pairs"]))
    else:
        print("    SPREAD: no max/min pairs in this record")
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

    # (c)(iv) SECONDARY, LABELLED: alpha-dependent, not independent evidence -
    print("    SECONDARY (alpha-dependent, diagnostic only): |Gamma_face|"
          " %.6e at x = %.9f m" % (sec["abs_gamma_face"], sec["face_x"]))
    sys.stdout.flush()

    payload = dict(
        stage="1-pml-target-ladder", tag=tag, target=abs(float(target)),
        smoke=bool(smoke), audit=bool(audit), nsteps=int(steps),
        drive_cutoff=int(cutoff), cells=int(cells),
        wall_clock_s=float(elapsed), geometry=geometry, layer=record,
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
        planes_npz=planes_path, energy_csv=csv_path)
    written = _write_json(json_path, payload)
    print("json: %s" % written)
    sys.stdout.flush()
    return written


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
        levels.append(float(hp["abs_gamma_pml"]))
        print("  %-7s target %-7r  %6.4f/%6.4f Np/cell  |Gamma_PML| %.6e"
              " (%+7.2f dB)  pair-spread %s  drive-on %-9s  tail slope %+.3e"
              "  alpha %+.6f"
              % (r["tag"], r["target"], mean, peak, hp["abs_gamma_pml"],
                 hp["db"],
                 "n/a" if mfs["spread"] is None else "%.6e" % mfs["spread"],
                 dr["verdict"], r["tail"]["slope_per_step"], hp["alpha"]))
    falls = [a > b for a, b in zip(levels, levels[1:])]
    monotone = bool(len(falls) > 0 and all(falls))
    identical = all(g == geometries[0] for g in geometries)
    print("GATE monotone_fall: %s  (|Gamma_PML| must FALL as the layer is told"
          " to absorb more)" % ("PASS" if monotone else "FAIL"))
    print("     the dB column above is CONTEXT and is never gated: pml.py's"
          " -52/-63/-79 dB depth table is a different grid (20-50 cells ="
          " ~1 lambda0), so quoting it here would be a category error")
    print("-" * 78)

    def _lvl(tag):
        row = by_tag.get(tag)
        return None if row is None else float(
            row["headline_pml"]["abs_gamma_pml"])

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
        print("READING: the numbers support \"the ceiling is NOT real at this"
              " grid\" -- the measured reflection falls all the way to t1e-6,"
              " so the 1.5 Np/cell limit was a property of pml.py's 20+ cell"
              " grid and does not bind at 6 cells.")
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

    def report(name, ok, detail):
        print("%s %-46s %s" % ("PASS" if ok else "FAIL", name, detail))
        if not ok:
            failures[0] += 1

    n = np.arange(0, 2600)
    dt = 1.44e-11
    times = n * dt

    # (a) growing drive-on: U ramps inside [2100, 2400)
    u_grow = np.exp(0.0025 * n)
    got = drive_trace(n, times, u_grow)
    report("(a) growing U -> GROWING", got["verdict"] == "GROWING",
           "means %s, slope %+.3e, se %.2e -> %s"
           % ("/".join("%.4e" % v for v in got["window_means"]),
              got["slope_per_step"], got["slope_se"], got["verdict"]))

    # (a) plateauing drive-on: U flat inside [2100, 2400)
    u_flat = np.full(n.shape, 3.5e-12)
    got = drive_trace(n, times, u_flat)
    report("(a) plateauing U -> PLATEAU", got["verdict"] == "PLATEAU",
           "means %s, slope %+.3e, se %.2e -> %s"
           % ("/".join("%.4e" % v for v in got["window_means"]),
              got["slope_per_step"], got["slope_se"], got["verdict"]))

    # (b) decaying tail: gamma = 0.02 per step -> rate 0.02/dt 1/s
    gamma = 0.02
    cutoff = 2400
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

    print("selftest: %d check(s) failed" % failures[0])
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
    args = parser.parse_args(argv)

    if args.selftest:
        return selftest()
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
