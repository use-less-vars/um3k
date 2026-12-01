#!/usr/bin/env python3
"""Box study: grow the closed box around ONE fixed vacuum strip-loaded line.

WHY.  dump_epsr1_long.npz (the production vacuum control) measures
beta/k0 = 1.0064, i.e. +0.63 % above the light line.  Two candidate causes:
(a) closed-box loading -- the PEC sidewalls in y and the PEC lid in z;
(b) an intrinsic solver error.  This driver separates the two: the strip, the
cell, the tone and the estimator are IDENTICAL in all three variants; only the
box moves.

    base   n_clean=18  n_air=27  ->  ny=60  nz=33   (production box, control)
    wide   n_clean=36  n_air=27  ->  ny=96  nz=33   (y sidewalls pushed out)
    lid    n_clean=18  n_air=60  ->  ny=60  nz=66   (z lid pushed up)
    ms96   n_clean=36  n_air=27  ->  ny=96  nz=33   (the wide box, but built on
                                                     the PRODUCTION substrate --
                                                     eps_r = studies.MS_EPS_R,
                                                     not vacuum)

Geometry relation, read out of the builder itself (emfit/studies.py,
microstrip_wave, lines 3115-3117) -- NOT guessed:

    nx = n_pml + n_ref + n_line
    ny = 2*n_pml + n_strip + n_clean_lo + n_clean_hi   (lo = hi = n_clean)
    nz = n_sub + n_air + n_top
    ix_port = n_pml + n_ref,  k_strip = n_sub,  j0 = n_pml + n_clean_lo,
    j1 = j0 + n_strip,  j_centre = j0 + n_strip // 2

microstrip_wave names these parameters exactly as trackA_energy does (n_sub,
n_air, n_top, n_strip, n_clean, n_pml, n_ref, n_line), so nothing is renamed.
dt is not a knob: dt = cfl_dt(grid) = 0.99*cell/(c0*sqrt 3) on the isotropic
grid (emfit/evolve.py:74), so every variant shares cell, dt and f0.

--pec-walls closes the two lateral (y) faces instead of absorbing on them.
studies.microstrip_wave always opens four lateral walls ("xmin", "xmax",
"ymin", "ymax", studies.py:3296) through one PML, and a PEC wall needs no
layer in front of it: with the y layers gone the wall lands exactly where their
INNER face used to be, so ny = n_strip + 2*n_clean = 12 + 36 = 48 (production
60, delta -12) and the strip keeps its 18 cells of clearance -- against a
reflecting wall rather than an absorber, which is the closed-box hypothesis
this driver exists to price.  The x layers are untouched (nx stays 440, the
port and the far end are still matched).  Nothing in emfit changes: the walls
are already PEC in the cell complex (pec_edge_mask() defaults to all six,
operators.py:271) -- this flag only stops opening a layer on the two of them.

--n-sub IS the one knob that moves cell (= T.H / n_sub) and with it dt.  It
scales every cell count in the same breath (_resolve, the [n-sub] banner), so
the physical box and the simulated duration are held and only h changes; at a
fixed count the same knob would move the box instead of refining it, which is
why the counts follow it and why a factor that cannot be split into cells is
refused rather than rounded.

--n-guard G adds G steps between the end of the warm-up ramp and the opening
of the accumulation window (nsteps = warm + G + acc), so the SAME record can be
tested for settling: the phase constant refitted on the first and on the second
half of the transformed window has to agree with itself to MS_SETTLE_TOL, and
the driver prints that comparison (SETTLE lines, one verdict) after the run.
The guard is ADDED, never taken out of acc, so f0 and the transform's span stay
those of the unguarded run it is read against; G=0 is the historical window and
changes nothing.  A guarded run's dump defaults to dump_box_<variant>_g<G>.npz.

eps_r is forced (and the strip geometry re-forced) by wrapping
emfit.studies.microstrip_wave; the box is injected by patching the
trackA_energy module globals that run() forwards as keywords, so run()'s own
_n_grid assertion stays self-consistent instead of being bypassed.
Default npz is <here>/dump_box_<variant>.npz.

--smoke builds all three variants through microstrip_wave on a SHORT line
(n_line=40) with nsteps=1, n_warm=0 -- build only, no dump -- and checks the
resolved (nx, ny, nz, cell, dt, f_target, j_strip) against this driver's own
arithmetic.  Giving --variant EXPLICITLY on the command line builds ONLY that
one variant, so a gate can smoke one box at a resolution where the widest
variants would not fit in memory; omitting it keeps the whole sweep.
nsteps=0 is refused by the builder (snapped_tone needs
n_acc = nsteps - n_warm >= 1, studies.py:2616-2620), so 1 is the smallest
build-only step.
"""
from __future__ import annotations

import argparse
import inspect
import os
import sys
import time
from fractions import Fraction

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))


def _repo_root(start: str) -> str:
    """Nearest ancestor of ``start`` that holds BOTH emfit/__init__.py and solvefs.

    This driver used to hardcode ``_ROOT = \"/workspace\"``; the tracked copy
    lives in tools/host/box/, so the root is discovered, not typed in.
    """
    d = os.path.abspath(start)
    while True:
        if (os.path.isfile(os.path.join(d, "emfit", "__init__.py"))
                and os.path.isdir(os.path.join(d, "solvefs"))):
            return d
        _up = os.path.dirname(d)
        if _up == d:
            raise SystemExit("boxstudy: no repo root above %r (needs a dir with"
                             " both emfit/__init__.py and solvefs/)" % start)
        d = _up


_ROOT = _repo_root(_HERE)
for _p in (_HERE, _ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import emfit.studies as S          # noqa: E402
import emfit.checkpoint as CK      # noqa: E402
import trackA_energy as T          # noqa: E402
from emfit.evolve import cfl_dt    # noqa: E402

# --- pre-registered constants (everything that does NOT vary) ---------------
NX = 440                  # nx = n_pml + n_ref + n_line = 6 + 1 + 433
X_FIRST = 18              # first station cell (production value)
#: --eps-r override, applied to EVERY variant.  None means "keep the
#: variant's own substrate" (_GEOM): 1.0 for the vacuum variants, the
#: production board for ms96.  main() is the only writer.
EPS_R_CLI = None
#: --fill-eps override of a variant's eps_top (the homogeneous cross-section
#: fill).  None means "keep the variant's own eps_top" (1.0 = no fill).
#: main() is the only writer.
FILL_EPS_CLI = None
WARM = 2400               # production warm-up
ACC = 1350                # production accumulation window
_PROD_NX = 119            # production mesh, for the deltas printed below
_PROD_NY = 60
_PROD_NZ = 33
_PROD_CELL = 2.6666666666666667e-4
_PROD_DT = 5.084199652082656e-13

#: The build-only smoke line: short on purpose (nx=47).  ny and nz do not see
#: n_line, so the box the banner resolves is the run's box; only nx, x_first,
#: x_last and n_stations shrink, which keeps the mesh small enough to build.
_SMOKE = {"n_line": 40, "x_first": 9, "x_last": 44, "n_stations": 20,
          "nsteps": 1, "n_warm": 0}

# --- THE SINGLE SOURCE OF TRUTH for all three boxes -------------------------
# Every geometry knob a variant owns lives here; the banner, the globals patch,
# the microstrip_wave override table and the smoke test all read this one dict.
# ``ny``/``nz`` are the pre-registered resolved counts (checked, not used).
_GEOM = {
    "base": dict(n_strip=12, n_clean=18, n_pml=6, n_ref=1, n_sub=6, n_air=27,
                 n_top=0, ny=60, nz=33, eps_r=1.0, eps_src="default",
                 note="control: production box (ny=60, nz=33)"),
    "wide": dict(n_strip=12, n_clean=36, n_pml=6, n_ref=1, n_sub=6, n_air=27,
                 n_top=0, ny=96, nz=33, eps_r=1.0, eps_src="default",
                 note="y clearance doubled (18 -> 36 cells each side)"),
    "lid":  dict(n_strip=12, n_clean=18, n_pml=6, n_ref=1, n_sub=6, n_air=60,
                 n_top=0, ny=60, nz=66, eps_r=1.0, eps_src="default",
                 note="air column doubled (27 -> 60 cells above the strip)"),
    # The production cross-section in the wide box: same strip, same substrate
    # thickness, same air column, same PEC lid -- only the clearance grows, and
    # the dielectric is the board's, not vacuum.  eps_r is READ OFF the builder
    # (studies.py:1184, the default of microstrip_wave, studies.py:2716), it is
    # not a number typed in here.
    "ms96": dict(n_strip=12, n_clean=36, n_pml=6, n_ref=1, n_sub=6, n_air=27,
                 n_top=0, ny=96, nz=33,
                 eps_r=float(S.MS_EPS_R), eps_src="module",
                 note="production substrate on the wide box (ny=96): only the"
                      " dielectric differs from 'wide'"),
    # The production substrate again, lateral clearance doubled once more
    # (36 -> 60 cells each side): ny = 2*6 + 12 + 2*60 = 144, nz stays 33.
    # n_clean_lo = n_clean_hi = n_clean = 60, so iy_node follows this file's
    # own formula: j0 = n_pml + n_clean = 66, iy_node = j0 + (n_strip-1)//2
    # = 71, strip y-cells 66..77.
    "ms144": dict(n_strip=12, n_clean=60, n_pml=6, n_ref=1, n_sub=6, n_air=27,
                  n_top=0, ny=144, nz=33,
                  eps_r=float(S.MS_EPS_R), eps_src="module",
                  note="production substrate on a 144-cell box (n_clean=60 each"
                       " side): only the y clearance differs from 'ms96'"),
    # The production substrate again, lateral clearance doubled once more
    # (60 -> 108 cells each side): ny = 2*6 + 12 + 2*108 = 240, nz stays 33.
    # n_clean_lo = n_clean_hi = n_clean = 108, so iy_node follows this file's
    # own formula: j0 = n_pml + n_clean = 114, iy_node = j0 + (n_strip-1)//2
    # = 119, strip y-cells 114..125.
    "ms240": dict(n_strip=12, n_clean=108, n_pml=6, n_ref=1, n_sub=6, n_air=27,
                  n_top=0, ny=240, nz=33,
                  eps_r=float(S.MS_EPS_R), eps_src="module",
                  note="production substrate on a 240-cell box (n_clean=108 each"
                       " side): only the y clearance differs from 'ms144'"),
    # HOMOGENEOUS FILL: the whole 8.8 mm cross-section is eps_r=4.4, strip
    # still at z=1.6 mm.  The substrate is not a 1.6 mm slab here, it is the
    # entire volume below the PEC lid: nz = 33 cells = 8.8 mm of eps_r.
    # eps_top is what the fill machinery (_set_fill) composes into the
    # material grid; the strip geometry is untouched.
    "homog": dict(n_strip=12, n_clean=18, n_pml=6, n_ref=1, n_sub=6, n_air=27,
                  n_top=0, ny=60, nz=33,
                  eps_r=float(S.MS_EPS_R), eps_top=float(S.MS_EPS_R),
                  eps_src="module",
                  note="HOMOGENEOUS FILL: the whole 8.8 mm cross-section is"
                       " eps_r=4.4, strip still at z=1.6 mm; exact"
                       " beta/k0 = sqrt(4.4)"),
}

_orig_mw = S.microstrip_wave
_orig_material_matrices = S.material_matrices
_orig_pml = S.PML
_orig_station_cells = T._station_cells

#: What the layer the LAST build constructed actually opened.  _pml_pec() is the
#: only writer; main()/_smoke() read it back as the check that the y walls were
#: left closed.
_PML_SEEN = {}
_SIG_MM = inspect.signature(_orig_material_matrices)

#: Permittivity of the homogeneous cross-section fill, or None for no fill.
#: _set_fill() is the only writer.
_FILL_EPS = None

#: One-line description of the checkpointing mode in force, or None when
#: --ckpt-dir was not given.  None is the inert case: _banner() then prints no
#: checkpointing line at all, so an unflagged run's log is byte-identical to
#: the pre-checkpoint one.  main() is the only writer.
_CKPT_LINE = None

# ---------------------------------------------------------------------------
# energy-budget state: the part of trackA_energy.Budget a resume must carry
# ---------------------------------------------------------------------------
#: trackA_energy.Budget is built INSIDE T.run() (trackA_energy.py:948), so the
#: driver never holds a handle to it; it is discovered from the frame callback
#: that same run installs -- ``frame_callback=budget.frame`` (:988) -- whose
#: ``__self__`` IS the Budget.  The two functions below are what studies takes
#: as ckpt_state_fn / ckpt_restore_fn (studies.py:2830-2831, called at :4060 and
#: :4003), and the closures that carry them stay None unless --ckpt-dir was
#: given, so an unflagged run forwards None and stays on the pre-checkpoint path.
#:
#: What is saved, and why (line numbers into tools/host/box/trackA_energy.py):
#:   n            counter: gates rows (:569-572) and the phasor phase (:721)
#:   cum          the running sums -- rel_residual (:722-726) and the BUDGET
#:                line (boxstudy.py:1398-1404) read cum and nothing else
#:   rows         the per-step table behind Budget.table(): one row per
#:                post-warm step (:569-572), NOT rebuildable from cum, and with
#:                reset_every=0 (the run() path never sets it) it grows with n
#:   buck*        the accumulated slabs plus three running MAXIMA (:645-654),
#:                which no later step can recover
#:   u0           written once, at the first closed step (:557-558)
#:   dmax_e/h     running maxima of the chain re-build error (:566-567)
#:   pEx/pHx      accumulated station phasors (:719-721), read by
#:                install_dump_hook at the END of the run (:909-910), so a
#:                resumed run without them dumps planes for its own window only
#: NOT saved, because saving them would be wrong rather than merely idle:
#:   spy_e0/spy_h0/spy_j/spy_m/spy_valid -- snapshots of the LIVE stepper taken
#:     before every step (:842-848) and cleared by frame() (:692).  The save
#:     happens after frame_callback (studies.py:4049 then :4060), so a
#:     checkpoint always sees spy_valid False, and the next step's spy wrapper
#:     overwrites all four before frame() can read them.
#:   stepper, grid, cc, dt, C, C_tilde, m_*, pec, pml, buckets, bucket_info --
#:     references and geometry, all rebuilt by setup_from_stepper() from the
#:     same grid the fingerprint pins.
_BUDGET_NUM = ("u0", "dmax_e", "dmax_h")   # numeric, None until the run sets it
_BUDGET_ARR = ("pEx", "pHx")               # arrays, None until a frame closes
_BUDGET_OPT = _BUDGET_NUM + _BUDGET_ARR


def _budget_state(b):
    """A live trackA_energy.Budget as checkpoint arrays keyed ``budget.<name>``.

    Three encoding rules, so that nothing object-typed ever reaches np.savez
    (Checkpoint.maybe_save runs ``np.asarray`` on every value and ``load`` reads
    with ``allow_pickle=False``):

    * a dict travels as its names (a ``<U`` unicode array, readable without
      pickle) plus its values in the same order, never as a Python dict whose
      order a round trip would have to preserve;
    * a ``None`` travels as a 0 in ``budget.flags``, with 0.0 in the numeric
      slot it guards -- a flag, not an object array;
    * ``rows`` travels as a matrix beside its own integer step column.

    Every attribute that grows with n is written WHOLE, never sliced: a slice
    would be a resume that silently keeps only the tail of the table.
    """
    terms = tuple(T._TERMS)
    rows = b.rows
    if rows:
        if tuple(rows[0]) != ("step",) + terms:
            raise RuntimeError(
                "budget rows carry the columns %r; this checkpoint writer knows"
                " 'step' + %r, so trackA_energy's row layout has moved"
                % (tuple(rows[0]), terms))
        n_rows = len(rows)
        steps = np.empty(n_rows, dtype=np.int64)
        table = np.empty((n_rows, len(terms)), dtype=np.float64)
        for i, row in enumerate(rows):
            steps[i] = int(row["step"])
            table[i] = [float(row[k]) for k in terms]
    else:
        steps = np.empty(0, dtype=np.int64)
        table = np.empty((0, len(terms)), dtype=np.float64)

    cum_keys = list(b.cum)
    buck_keys = list(b.buck)
    bcols = list(b.buck[buck_keys[0]]) if buck_keys else []
    out = {
        "budget.n": np.array([int(b.n)], dtype=np.int64),
        "budget.buck_steps": np.array([int(b.buck_steps)], dtype=np.int64),
        "budget.scalars": np.array(
            [0.0 if getattr(b, k, None) is None else float(getattr(b, k))
             for k in _BUDGET_NUM], dtype=np.float64),
        "budget.flags": np.array(
            [0 if getattr(b, k, None) is None else 1 for k in _BUDGET_OPT],
            dtype=np.int8),
        "budget.cum_names": np.array([str(k) for k in cum_keys], dtype=str),
        "budget.cum_vals": np.array([float(b.cum[k]) for k in cum_keys],
                                    dtype=np.float64),
        "budget.rows_step": steps,
        "budget.rows": table,
        "budget.buck_names": np.array([str(k) for k in buck_keys], dtype=str),
        "budget.buck_cols": np.array([str(c) for c in bcols], dtype=str),
        "budget.buck_vals": np.array(
            [[float(b.buck[k][c]) for c in bcols] for k in buck_keys],
            dtype=np.float64).reshape(len(buck_keys), len(bcols)),
    }
    for k in ("buck_dev", "buck_abs", "buck_scale"):
        d = getattr(b, k)
        if [str(c) for c in d] != [str(c) for c in bcols]:
            raise RuntimeError(
                "budget.%s carries the terms %r and budget.buck carries %r:"
                " both are built from one tuple, so this Budget was not built"
                " by trackA_energy"
                % (k, [str(c) for c in d], [str(c) for c in bcols]))
        out["budget." + k] = np.array([float(d[c]) for c in bcols],
                                      dtype=np.float64)
    for k in _BUDGET_ARR:
        v = getattr(b, k, None)
        if v is not None:
            out["budget." + k] = np.asarray(v)
    return out


def _budget_restore(b, state):
    """Put a saved Budget back into the LIVE one, in place.

    ``state`` is what studies hands ckpt_restore_fn -- ``ckpt.load()``'s
    ``{'arrays': ..., 'meta': ...}`` (studies.py:4003) -- but a bare mapping of
    the same arrays is accepted too, so a driver calling it directly works.

    Arrays are copied INTO the live object with ``[...] =``, never rebound:
    Budget.table(), cum_res() and the BUDGET line all read the object the run
    created.  A shape or dtype that disagrees raises, naming the key and both
    shapes: a name skipped in silence would come back not as an error but as a
    number that looks right.
    """
    arrays = state.get("arrays") if hasattr(state, "get") else None
    if arrays is None:
        arrays = state
    if not hasattr(arrays, "keys"):
        raise RuntimeError(
            "the resume state handed to the budget restorer is %r, not a"
            " mapping of checkpoint arrays" % (type(arrays).__name__,))

    def get(key):
        if key not in arrays:
            raise KeyError(
                "the checkpoint has no %r array, so it was not written by a"
                " driver that saves the energy budget (budget.* members it does"
                " have: %s); refusing to resume into an empty Budget"
                % (key, ", ".join(sorted(str(k) for k in arrays
                                         if str(k).startswith("budget.")))
                   or "none"))
        return np.asarray(arrays[key])

    def one(key):
        v = get(key).reshape(-1)
        if v.size != 1:
            raise ValueError("checkpoint array %r is %s, not one number"
                             % (key, tuple(v.shape)))
        return v[0]

    def same(key, live, saved):
        if (tuple(live.shape) != tuple(saved.shape)
                or np.dtype(live.dtype) != np.dtype(saved.dtype)):
            raise ValueError(
                "checkpoint array %r is %s/%s and the live array here is"
                " %s/%s: this checkpoint was not written by a run shaped like"
                " this one" % (key, tuple(saved.shape), saved.dtype,
                               tuple(live.shape), live.dtype))

    # -- counters, flags, running scalars ----------------------------------
    b.n = int(one("budget.n"))
    if b.n < 0:
        raise ValueError("checkpoint says %d steps were taken" % (b.n,))
    b.buck_steps = int(one("budget.buck_steps"))

    vals = get("budget.scalars").reshape(-1)
    flags = get("budget.flags").reshape(-1)
    if vals.size != len(_BUDGET_NUM) or flags.size != len(_BUDGET_OPT):
        raise ValueError(
            "the checkpoint's budget scalars/flags hold %d/%d values, not"
            " %d/%d: this driver and that checkpoint disagree on the slots"
            % (vals.size, flags.size, len(_BUDGET_NUM), len(_BUDGET_OPT)))
    for i, key in enumerate(_BUDGET_NUM):
        if flags[i]:
            setattr(b, key, float(vals[i]))
        elif key == "u0":
            b.u0 = None                  # __init__'s own value
        elif hasattr(b, key):
            # absent on a fresh Budget, and a 0.0 left behind would be a lie
            # about a running maximum
            delattr(b, key)

    for i, key in enumerate(_BUDGET_ARR):
        live = getattr(b, key, None)
        if not flags[len(_BUDGET_NUM) + i]:
            if live is not None:
                raise ValueError(
                    "the checkpoint holds no %r and the live Budget already has"
                    " one of shape %s: the run it was written from is not this"
                    " one" % ("budget." + key, tuple(live.shape)))
            continue
        saved = get("budget." + key)
        if live is None:
            # There is nothing to copy into: Budget.pEx/pHx are read as
            # attributes (trackA_energy.py:903-910), so handing the Budget the
            # loaded array IS the restore.
            setattr(b, key, np.array(saved, copy=True))
        else:
            same("budget." + key, live, saved)
            live[...] = saved

    # -- dicts: copied in place, key by key --------------------------------
    names = [str(k) for k in get("budget.cum_names").reshape(-1).tolist()]
    cvals = get("budget.cum_vals").reshape(-1)
    if cvals.size != len(names):
        raise ValueError(
            "checkpoint arrays 'budget.cum_names' and 'budget.cum_vals' hold"
            " %d/%d entries" % (len(names), cvals.size))
    missing = [k for k in T._TERMS if k not in names]
    if missing:
        raise ValueError(
            "the checkpoint's budget cum has no %r: it was written for another"
            " term set (it carries %r)" % (missing, names))
    b.cum.update(dict(zip(names, [float(v) for v in cvals])))

    terms = tuple(T._TERMS)
    step = get("budget.rows_step").reshape(-1)
    table = get("budget.rows")
    if table.ndim != 2 or tuple(table.shape) != (int(step.size), len(terms)):
        raise ValueError(
            "checkpoint array 'budget.rows' is %s and 'budget.rows_step' is %d"
            " long: expected (%d, %d), one row of %r per post-warm step"
            % (tuple(table.shape), step.size, step.size, len(terms), terms))
    b.rows[:] = [dict([("step", int(step[i]))]
                      + [(k, float(table[i, j])) for j, k in enumerate(terms)])
                 for i in range(int(step.size))]

    buck_keys = list(b.buck)
    bnames = [str(k) for k in get("budget.buck_names").reshape(-1).tolist()]
    bcols = [str(k) for k in get("budget.buck_cols").reshape(-1).tolist()]
    if bnames != [str(k) for k in buck_keys]:
        raise ValueError(
            "the checkpoint's PML buckets are %r and this run's are %r: the"
            " attribution would land in the wrong slabs"
            % (bnames, [str(k) for k in buck_keys]))
    bvals = get("budget.buck_vals")
    if tuple(bvals.shape) != (len(bnames), len(bcols)):
        raise ValueError(
            "checkpoint array 'budget.buck_vals' is %s, not (%d, %d) as"
            " 'budget.buck_names' x 'budget.buck_cols' says"
            % (tuple(bvals.shape), len(bnames), len(bcols)))
    for i, key in enumerate(buck_keys):
        live = b.buck[key]
        if [str(c) for c in live] != bcols:
            raise ValueError(
                "bucket %r carries the terms %r and the checkpoint's are %r"
                % (key, [str(c) for c in live], bcols))
        for j, c in enumerate(live):
            live[c] = float(bvals[i, j])
    for key in ("buck_dev", "buck_abs", "buck_scale"):
        arr = get("budget." + key).reshape(-1)
        if arr.size != len(bcols):
            raise ValueError(
                "checkpoint array 'budget.%s' holds %d values and the bucket"
                " terms are %d" % (key, arr.size, len(bcols)))
        live = getattr(b, key)
        if [str(c) for c in live] != bcols:
            raise ValueError(
                "%s carries the terms %r and the checkpoint's are %r"
                % (key, [str(c) for c in live], bcols))
        for c, v in zip(list(live), arr):
            live[c] = float(v)



#: --strip-cells: width of the PEC sheet in y cells.  12 is the production strip
#: every variant in _GEOM pre-registers, so the default resolves EXACTLY as it
#: did before this knob existed (see _resolve's width_override branch).
_STRIP_CLI = 12

#: --n-pml: PML thickness in cells on every wall the builder opens.  6 is the
#: thickness every variant in _GEOM pre-registers, so the default resolves
#: EXACTLY as it did before this knob existed (see _resolve's pml_override
#: branch).  It moves ny = 2*n_pml + n_strip + 2*n_clean and nothing else in the
#: y geometry: n_clean stays 18 and nz stays 33.
_PML_CLI = None

#: --n-clean: clear cells between each strip edge and the y PML inner face.
#: ``None`` means "whatever the variant pre-registers" (18 on the production
#: geometry, 36 on wide/ms96, 60 on ms144, 108 on ms240).  A literal default of
#: 18 here would silently reshape every one of those variants, so the default is
#: deliberately NOT a number; see _resolve's nclean_override branch.
_NCLEAN_CLI = None

#: --pec-walls: close the two lateral faces instead of absorbing on them.  False
#: is the production box (both y layers opened), so every variant resolves
#: EXACTLY as it did before this flag existed.  main() is the only writer.
_PEC_CLI = False

#: --n-sub: cells through the substrate, i.e. the cell itself, cell = T.H /
#: n_sub.  ``None`` means "whatever the variant pre-registers" (6 in every row
#: of _GEOM); a literal default of 6 would be a lie the day a variant carries a
#: different value, so the default is NOT a number.  This is the fourth and last
#: knob, and the only one that does not simply keep the other counts fixed: a
#: finer cell at an unchanged cell COUNT shortens every physical length in the
#: box, so _resolve scales every count with it and refuses a factor the counts
#: cannot be split by.  main() is the only writer.
_NSUB_CLI = None


def _set_fill(eps_top) -> None:
    """Arm (eps_top != 1.0) or disarm the homogeneous cross-section fill.

    studies.microstrip_wave builds its substrate as a callable
    (``substrate = lambda x, y, z: np.where(z <= h, eps_r, 1.0)``,
    studies.py:3120) and hands it to material_matrices, whose m_eps is FROZEN
    into the compiled kernel (studies.py:3321).  The fill therefore has to be
    composed into that callable BEFORE material_matrices runs, which is why
    S.material_matrices is swapped here and restored afterwards.
    """
    global _FILL_EPS
    _FILL_EPS = None if eps_top is None else float(eps_top)
    if _FILL_EPS is None or _FILL_EPS == 1.0:
        _FILL_EPS = None
        S.material_matrices = _orig_material_matrices
        return
    print("=" * 72, flush=True)
    print("[FILL] whole cross-section eps = %r; exact answer beta/k0 ="
          " sqrt(eps) = %.9f; the closed-form Microstrip reference above"
          " DOES NOT APPLY to a filled box" % (_FILL_EPS, _FILL_EPS ** 0.5),
          flush=True)
    print("=" * 72, flush=True)
    S.material_matrices = _mm


def _mm(*a, **kw):
    """material_matrices with a callable eps_r composed into a homogeneous fill."""
    ba = _SIG_MM.bind(*a, **kw)
    eps = ba.arguments.get("eps_r")
    if _FILL_EPS is None or eps is None or not callable(eps):
        return _orig_material_matrices(*a, **kw)

    def _composed(*ca, **ck):
        arr = np.asarray(eps(*ca, **ck))       # the builder's callable, ONCE
        out = np.where(arr > 1.0, arr, _FILL_EPS)
        if out.dtype != arr.dtype:             # keep the builder's dtype
            out = out.astype(arr.dtype, copy=False)
        print("[FILL] composed eps array shape=%r min=%.6g max=%.6g (dtype %s)"
              % (out.shape, float(out.min()), float(out.max()), out.dtype),
              flush=True)
        return out

    ba.arguments["eps_r"] = _composed
    return _orig_material_matrices(*ba.args, **ba.kwargs)


def _pml_pec(*a, **kw):
    """PML with the two y walls left CLOSED (PEC).

    ``microstrip_wave`` builds one layer with a hardcoded wall list --
    ``pml_walls = ("xmin", "xmax", "ymin", "ymax") + (("zmax",) if n_top
    else ())`` then ``PML(grid, thickness_cells=n_pml, ..., walls=pml_walls)``
    (studies.py:3296-3306) -- and that list is not a parameter of the function.
    The layer is therefore the one place the lateral faces can be closed without
    editing studies.py: drop ``ymin``/``ymax`` from the list handed to the class
    the module looks up by that name and no lateral layer is built at all.

    The two faces stay PEC either way: the cell complex pins every tangential
    edge on all six walls (``pec_edge_mask()``, operators.py:271) and that mask
    is taken BEFORE the layer is constructed, so nothing here weakens a boundary
    condition -- it only removes the absorber that used to stand in front of two
    of them.
    """
    walls = kw.get("walls")
    if walls is not None:
        kept = tuple(w for w in walls if w not in ("ymin", "ymax"))
        print("[pec] layer asked for walls %r -> opening %r only; ymin/ymax stay"
              " PEC (no lateral absorption)" % (tuple(walls), kept), flush=True)
        kw["walls"] = kept
    pml = _orig_pml(*a, **kw)
    seen = tuple(getattr(pml, "walls", ()))
    if "ymin" in seen or "ymax" in seen:
        raise RuntimeError(
            "the layer the build constructed opened %r, which still contains a"
            " lateral face: --pec-walls did not reach it, so the run would"
            " absorb on the walls it is supposed to reflect from" % (seen,))
    _PML_SEEN["walls"] = seen
    _PML_SEEN["axes"] = tuple(getattr(pml, "axes", ()))
    return pml


def _station_cells(n_stations=None, x_first=None, x_last=None):
    """trackA's station-cell resolver, re-bound to THIS module's globals.

    trackA_energy._station_cells is declared ``def _station_cells(
    n_stations=N_STATIONS, x_first=X_FIRST, x_last=X_LAST)`` (line 144), so its
    defaults are bound once at import time and patching T.X_FIRST/T.X_LAST/
    T.N_STATIONS afterwards does NOT move it: the Budget would book its planes
    on the production cells 18..112 while run() hands the builder 18..423.
    This driver rebinds it so both sides of the record describe one axis.
    """
    ns = T.N_STATIONS if n_stations is None else int(n_stations)
    xf = T.X_FIRST if x_first is None else float(x_first)
    xl = T.X_LAST if x_last is None else float(x_last)
    return np.rint(np.linspace(xf, xl, ns)).astype(int)


def _ckpt_fingerprint(res: dict, nsteps: int, n_guard: int) -> str:
    """Stable identity of EVERYTHING that would make a restored state wrong.

    Handed to ``Checkpoint(fingerprint=...)``: a checkpoint written by a run
    whose string differs is refused on load (CheckpointMismatch) instead of
    being silently stepped onward from a state that belongs to a different
    problem.  Determinism is the whole point, so:

      * no timestamp, no PID, no hostname; and --ckpt-dir is deliberately NOT
        in here -- the same box checkpointed in two directories is the same
        state, so the directory must not invalidate it;
      * every float goes through ``%.12g``, a fixed round-trip-safe form, so
        the string cannot wobble with repr() or a platform change;
      * the items are an ORDERED tuple of (name, value) pairs, so dict
        iteration order never enters;
      * only arguments of the problem go in, never anything the run derives
        from them (j_strip, station cells, total_cells are all functions of
        the quantities below).

    What is in it: the variant selector and every grid count the stepper sees
    (nx, ny, nz, n_pml, n_ref, n_line, n_strip, n_clean, n_clean_y, n_sub,
    n_air, n_top), the step itself (cell, dt, h), the material on the path
    (eps_r, eps_src, eps_top, --fill-eps), the driver and its parameters
    (source=lumped, f0, the station span x_first/x_last/n_stations,
    dump_planes), the record's shape (warm, guard, acc, nsteps) and the
    geometry selector (pec_walls).
    """
    def _f(x) -> str:
        return "%.12g" % float(x)

    def _e(x) -> str:
        return "None" if x is None else _f(x)

    items = (
        ("variant", res["variant"]),
        ("nx", res["nx"]), ("ny", res["ny"]), ("nz", res["nz"]),
        ("n_pml", res["n_pml"]), ("n_ref", res["n_ref"]),
        ("n_line", res["n_line"]),
        ("n_strip", res["n_strip"]), ("n_clean", res["n_clean"]),
        ("n_clean_y", res["n_clean_y"]),
        ("n_sub", res["n_sub"]), ("n_air", res["n_air"]),
        ("n_top", res["n_top"]),
        ("cell", _f(res["cell"])), ("dt", _f(res["dt"])),
        ("h", _f(T.H)),
        ("eps_r", _f(res["eps_r"])), ("eps_src", res["eps_src"]),
        ("eps_top", _e(res["eps_top"])), ("fill_eps", _e(FILL_EPS_CLI)),
        ("source", "lumped"), ("f0", _f(res["f0"])),
        ("x_first", res["x_first"]), ("x_last", res["x_last"]),
        ("n_stations", res["n_stations"]), ("dump_planes", True),
        ("warm", res["warm"]), ("guard", n_guard), ("acc", res["acc"]),
        ("nsteps", nsteps),
        ("pec_walls", bool(res["pec_walls"])),
    )
    return "boxstudy/ckpt-1 " + "|".join("%s=%s" % (k, v)
                                         for k, v in items)


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    # default None, NOT "base": main() resolves an absent --variant to base
    # (the non-smoke path has always run base), but --smoke has to tell the two
    # cases apart -- given explicitly it builds THAT variant only, absent it
    # keeps the all-variants sweep.
    p.add_argument("--variant", type=str, default=None,
                   choices=sorted(_GEOM),
                   help="which box to run: %s (default base; with --smoke, an"
                        " explicit --variant builds ONLY that variant instead"
                        " of every one)" % " | ".join(sorted(_GEOM)))
    p.add_argument("--strip-cells", type=int, default=12,
                   help="width of the PEC sheet in y cells (default 12 = the"
                        " production strip every variant pre-registers).  Any"
                        " other width keeps n_clean fixed and DERIVES ny ="
                        " 2*n_pml + n_strip + 2*n_clean, so the strip widens"
                        " inside the same lateral clearance; the dump default"
                        " then becomes dump_box_<variant>_w<N>.npz")
    p.add_argument("--n-pml", type=int, default=6,
                   help="PML thickness in cells (default 6 = the thickness every"
                        " variant in _GEOM pre-registers).  Any other value"
                        " DERIVES ny = 2*n_pml + n_strip + 2*n_clean with"
                        " n_clean still 18 and nz still 33, so the lateral PML"
                        " thickens at a FIXED strip width; the dump default"
                        " then becomes dump_box_<variant>_pml<N>.npz")
    p.add_argument("--n-clean", type=int, default=None,
                   help="clear cells between each strip edge and the y PML inner"
                        " face (default: the variant's own value -- 18 on the"
                        " production geometry; the default is NOT hardwired to"
                        " 18 because wide/lid/ms96/ms144/ms240 pre-register"
                        " 36/18/36/60/108 and a fixed default would silently"
                        " reshape them).  Any other value keeps n_strip, n_pml"
                        " and nz fixed and DERIVES ny = 2*n_pml + n_strip +"
                        " 2*n_clean, so the clearance widens around an"
                        " unchanged strip; the dump default then becomes"
                        " dump_box_<variant>_nc<N>.npz")
    p.add_argument("--n-sub", type=int, default=None,
                   help="substrate cells through T.H = 1.6 mm, i.e. the CELL"
                        " itself: cell = T.H/n_sub (default: the variant's own"
                        " value -- 6 in every row of _GEOM -- for the same"
                        " reason --n-clean's default is not a number).  This is"
                        " NOT a refinement on its own: every other knob here is"
                        " a CELL COUNT, so a finer cell at a fixed count"
                        " SHORTENS the box, the strip, the clearance, both PML"
                        " thicknesses, the air column, the line and the station"
                        " window.  --n-sub K therefore scales ALL of those"
                        " counts by K/n_sub as well (and the step counts, so"
                        " the simulated duration and the warm/acc split are"
                        " held): the physical geometry is unchanged and only h"
                        " moves.  Any count that does not land on an exact"
                        " integer REFUSES the run -- on the production geometry"
                        " n_ref=1 and n_line=433 are why K must be a multiple of"
                        " 6.  The dump default then becomes"
                        " dump_box_<variant>_sub<K>.npz")
    p.add_argument("--n-guard", type=int, default=0,
                   help="settling guard band in STEPS between the end of the"
                        " warm-up ramp and the opening of the accumulation"
                        " window (default 0 = the historical window, every"
                        " number unchanged).  It is ADDED to the record --"
                        " nsteps = warm + guard + acc -- rather than taken out"
                        " of acc, so the transform's span, and with it the tone"
                        " f0 that snapped_tone derives from nsteps, is the same"
                        " in a guarded run as in the unguarded run it is"
                        " compared against.  A non-zero guard gets its own dump"
                        " default, dump_box_<variant>_g<GUARD>.npz, so it can"
                        " never overwrite the unguarded control dump")
    p.add_argument("--eps-r", type=float, default=None,
                   help="substrate relative permittivity, override for EVERY"
                        " variant (default: the variant's own value; ms96"
                        " uses emfit.studies.MS_EPS_R = %r)" % float(S.MS_EPS_R))
    p.add_argument("--fill-eps", type=float, default=None,
                   help="permittivity of the HOMOGENEOUS cross-section fill:"
                        " every cell the fill machinery sees (all but the"
                        " metal) becomes this, on ANY variant (default: the"
                        " variant's own eps_top, 1.0 = no fill)")
    p.add_argument("--split-pml", action="store_true",
                   help="ask trackA's Budget for its optional per-axis PML"
                        " attribution and print pml_table() at the end.  The"
                        " split is over SIX SLABS -- x_lo, x_hi, y_lo, y_hi,"
                        " the corner where an x-slab meets a y-slab, and the"
                        " undamped interior -- NOT per PML face: each bucket"
                        " sums every damped edge/face on that pair of parallel"
                        " walls, and z carries no PML at all.  It adds no"
                        " arithmetic to the step; the unsplit totals are"
                        " unchanged")
    p.add_argument("--pec-walls", action="store_true",
                   help="close the two lateral (y) faces with PEC instead of"
                        " absorbing on them: no y layer is built, so the wall"
                        " stands where the layer's inner face did and ny ="
                        " n_strip + 2*n_clean (48 on the production"
                        " geometry, against 60).  The strip keeps its n_clean"
                        " cells of clearance, now against a reflector; the x"
                        " layers, nx, nz and every station are untouched")
    p.add_argument("--smoke", action="store_true",
                   help="build all variants only (short line, nsteps=1,"
                        " no dump, no time stepping) and check the resolved"
                        " geometry")
    p.add_argument("--npz-out", type=str, default=None,
                   help="npz path (default: <here>/dump_box_<variant>.npz)")
    p.add_argument("--ckpt-dir", type=str, default=None, metavar="PATH",
                   help="directory for resumable checkpoints (default: None ="
                        " checkpointing OFF -- no directory is created, no"
                        " array is copied and no branch inside the step is"
                        " taken, so the run is the pre-checkpoint one).  With"
                        " it, the full stepper state is written there every"
                        " --ckpt-every steps and the --ckpt-keep newest are"
                        " kept")
    p.add_argument("--ckpt-every", type=int, default=250, metavar="N",
                   help="write a checkpoint every N steps (default: 250)."
                        " Only read when --ckpt-dir is given")
    p.add_argument("--ckpt-keep", type=int, default=2, metavar="K",
                   help="keep the K newest checkpoints in --ckpt-dir, deleting"
                        " older ones (default: 2).  Only read when"
                        " --ckpt-dir is given")
    p.add_argument("--resume", action="store_true",
                   help="continue from the newest valid checkpoint in"
                        " --ckpt-dir instead of starting from step 0.  A run"
                        " with --ckpt-dir but WITHOUT this flag is FRESH: it"
                        " discards the stale checkpoints there first, so it"
                        " can never silently adopt an old state.  --resume"
                        " without --ckpt-dir is refused (there is nothing to"
                        " resume from)")
    return p


def _resolve(variant: str, smoke: bool = False) -> dict:
    """Every derived number for one variant, from _GEOM and the builder rules."""
    g = dict(_GEOM[variant])
    eps_r, eps_src = float(g["eps_r"]), str(g.get("eps_src", "default"))
    #: 1.0 = no fill.  Every variant that predates the fill says nothing here.
    eps_top = float(g.get("eps_top", 1.0))
    if EPS_R_CLI is not None:
        eps_r, eps_src = float(EPS_R_CLI), "cli"
    if FILL_EPS_CLI is not None:
        eps_top = float(FILL_EPS_CLI)
    pec_walls = bool(_PEC_CLI)
    n_strip_reg = int(g["n_strip"])
    n_clean_reg = int(g["n_clean"])
    n_strip, n_clean = n_strip_reg, n_clean_reg
    # The strip width is a knob (--strip-cells).  A width other than the one the
    # variant pre-registers keeps the lateral clearance n_clean FIXED and lets
    # the box follow the strip: ny is DERIVED below rather than pre-registered.
    if _STRIP_CLI is not None:
        n_strip = int(_STRIP_CLI)
    if n_strip < 1:
        raise SystemExit("--strip-cells %d is not a positive cell count"
                         % n_strip)
    width_override = n_strip != n_strip_reg
    # The PML thickness is the SECOND knob (--n-pml).  Like the width it keeps
    # everything else the variant owns fixed: n_clean (18) and nz (33) are
    # untouched, so only the y PML grows and ny = 2*n_pml + n_strip + 2*n_clean
    # with it -- a thicker lateral absorber at an UNCHANGED strip width.
    n_pml_reg = int(g["n_pml"])
    n_pml = n_pml_reg if _PML_CLI is None else int(_PML_CLI)
    if n_pml < 1:
        raise SystemExit("--n-pml %d is not a positive cell count" % n_pml)
    pml_override = n_pml != n_pml_reg
    # The lateral clearance is the THIRD knob (--n-clean).  Like the other two it
    # keeps everything else the variant owns fixed -- n_strip, n_pml and nz are
    # untouched -- so only the y PML inner faces move outward and ny = 2*n_pml
    # + n_strip + 2*n_clean grows by exactly 2 cells per clearance cell added.
    if _NCLEAN_CLI is not None:
        n_clean = int(_NCLEAN_CLI)
    if n_clean < 1:
        raise SystemExit("--n-clean %d is not a positive cell count" % n_clean)
    nclean_override = n_clean != n_clean_reg
    n_ref = int(g["n_ref"])
    n_sub, n_air, n_top = int(g["n_sub"]), int(g["n_air"]), int(g["n_top"])
    # The cell itself is the FOURTH knob (--n-sub), and it is the only one that
    # is not self-contained: every other count in this file is a CELL COUNT, so
    # halving the cell at a fixed count halves the physical length.  n_sub alone
    # is therefore a BOX CHANGE, not a refinement.  To make it a refinement the
    # factor is applied to every physical-anchored count at once -- the box
    # (n_pml, n_air, n_top), the strip (n_strip), the clearance (n_clean), the
    # port offset (n_ref), the x line and the station window -- and to the step
    # counts, so h is the only thing that moves.  A count that does not land on
    # an exact integer means some physical position CANNOT be preserved at this
    # n_sub; that is refused here rather than rounded, because a rounded box is
    # a different experiment wearing a refinement's name.
    if _NSUB_CLI is not None and int(_NSUB_CLI) < 1:
        raise SystemExit("--n-sub %d is not a positive cell count"
                         % int(_NSUB_CLI))
    nsub_override = (_NSUB_CLI is not None
                     and int(_NSUB_CLI) != int(g["n_sub"]))
    _fac = (Fraction(int(_NSUB_CLI), int(g["n_sub"])) if nsub_override
            else Fraction(1))
    _nref_reg = int(g["n_ref"])

    def _sc(what: str, n: int) -> int:
        """``n`` cells scaled to the --n-sub factor, or refuse the run."""
        m = Fraction(int(n)) * _fac
        if m.denominator != 1:
            raise SystemExit(
                "--n-sub %d (cell %r m, variant pre-registers %d -> %r m):"
                " %s = %d production cells x %s = %s cells is NOT an integer,"
                " so that physical length cannot be held; %d and %d do not"
                " share the factor %s.  Only n_sub multiples of %d preserve"
                " this variant's geometry exactly"
                % (int(_NSUB_CLI), T.H / int(_NSUB_CLI), int(g["n_sub"]),
                   T.H / int(g["n_sub"]), what, int(n), _fac, m, int(_NSUB_CLI),
                   int(g["n_sub"]), _fac, int(g["n_sub"])))
        return int(m)

    if nsub_override:
        n_strip = _sc("n_strip (strip width)", n_strip)
        n_clean = _sc("n_clean (y clearance)", n_clean)
        n_pml = _sc("n_pml (PML thickness)", n_pml)
        n_ref = _sc("n_ref (port offset)", n_ref)
        n_sub = _sc("n_sub (substrate)", n_sub)
        n_air = _sc("n_air (air column)", n_air)
        n_top = _sc("n_top (z lid PML)", n_top)
    if smoke:
        # The smoke line is only 40 interior cells long, so it has to SLIDE with
        # the PML instead of staying pinned: studies clips the stations to
        # [ix_port + 1, nx - 2] with ix_port = n_pml + n_ref, so a station window
        # left at its 6-cell position would collapse onto one column under a
        # thicker PML ("two stations coincide").  Shifting both ends by the same
        # (n_pml - n_pml_reg) keeps the span and the station spacing identical
        # at every thickness, which is all the build-only smoke needs.
        _pml_shift = n_pml - _sc("n_pml (pre-registered)", n_pml_reg)
        x_first = _sc("smoke x_first", _SMOKE["x_first"]) + _pml_shift
        x_last = _sc("smoke x_last", _SMOKE["x_last"]) + _pml_shift
        n_stations = int(_SMOKE["n_stations"])
        n_line = _sc("smoke n_line", _SMOKE["n_line"])
    else:
        # The x layout is pinned to the variant's OWN n_pml, not to the override:
        # a thicker PML must not move the station window (18..423), because the
        # extraction window 257..393 has to be identical across the whole sweep
        # for the ppm values to be comparable.  n_line still carries the
        # override, so nx = n_pml + n_ref + n_line = NX for every n_pml.
        # Under --n-sub the x layout scales with the cell too: same line, same
        # station window, same 10-cell clearance off xmax, in cells twice as
        # fine.  n_stations follows the mesh (no separate knob): 406 -> 811 at
        # n_sub 12, one plane per cell as before.
        x_first = _sc("x_first", X_FIRST)
        x_last = (_sc("nx (NX)", NX) - _sc("n_pml (pre-registered)", n_pml_reg)
                  - _sc("n_ref (pre-registered)", _nref_reg)
                  - _sc("x clearance off xmax (10 cells)", 10))
        n_stations = x_last - x_first + 1
        n_line = _sc("nx (NX)", NX) - n_pml - n_ref
    nx = n_pml + n_ref + n_line
    # studies.py:3115-3117
    # --pec-walls closes the two y faces instead of absorbing on them.  A PEC
    # wall needs no layer in front of it, so the n_pml cells that layer occupied
    # are not part of the box at all: ny = n_strip + 2*n_clean, and because the
    # wall then stands where the layer's INNER face did, the strip keeps its
    # n_clean cells of clearance -- against a reflector.  n_clean_y is what the
    # builder is handed as n_clean_lo/hi: its own ny = 2*n_pml + n_strip +
    # n_clean_lo + n_clean_hi then lands on this ny exactly.
    if pec_walls:
        n_clean_y = n_clean - n_pml
        if n_clean_y < 1:
            raise SystemExit(
                "--pec-walls stands the y wall (n_clean - n_pml) cells in front"
                " of the builder's lateral n_clean, so n_clean=%d has to exceed"
                " n_pml=%d on this variant; it would leave %d.  Raise the"
                " clearance with --n-clean"
                % (n_clean, n_pml, n_clean_y))
        ny = n_strip + 2 * n_clean
    else:
        n_clean_y = n_clean
        ny = 2 * n_pml + n_strip + 2 * n_clean
    nz = n_sub + n_air + n_top
    # nz never depends on the strip width, so it is gated for every width.  ny
    # is gated only at the pre-registered width: at any other width the derived
    # ny IS the definition of the variant, and the box grows with the strip.
    # Under --n-sub both pre-registered counts are compared in the scaled
    # geometry, so "the variant as pre-registered, h/n_sub finer" is the
    # reference, not the production counts.
    ny_reg, nz_reg = _sc("pre-registered ny", g["ny"]), _sc("pre-registered nz",
                                                            g["nz"])
    if pec_walls:
        # The same box with its two lateral layers removed: the wall lands on
        # the layer's inner face, so the pre-registered box loses exactly the
        # 2*n_pml cells those layers occupied.  Checked, not assumed.
        ny_reg -= 2 * _sc("n_pml (pre-registered)", n_pml_reg)
    if nz != nz_reg or (not (width_override or pml_override or nclean_override)
                        and ny != ny_reg):
        raise SystemExit("variant %r: n_clean=%d n_air=%d n_strip=%d n_pml=%d give"
                         " ny=%d nz=%d, pre-registered (%d, %d)%s"
                         % (variant, n_clean, n_air, n_strip, n_pml, ny, nz,
                            ny_reg, nz_reg,
                            "" if not (width_override or pml_override
                                       or nclean_override) else
                            " [ny derived: %s override]"
                            % "/".join([s for s, o in
                                        (("strip width", width_override),
                                         ("n_pml", pml_override),
                                         ("n_clean", nclean_override)) if o])))
    ix_port = n_pml + n_ref                        # node layer of the port
    k_strip = n_sub                                # node layer of the strip
    # first strip cell layer.  Under --pec-walls the builder is handed
    # n_clean_y (no lateral layer to leave room for), so j0 = n_pml + n_clean_y,
    # which is n_clean -- the wall sits exactly n_clean cells off the strip edge.
    j0 = n_pml + n_clean_y
    j1 = j0 + n_strip                              # one past the last
    if width_override or pml_override:
        # The clearance is normally the variant's own and really is held; with
        # --n-clean it is a knob too, and "held" would then be a lie.
        _nc_clause = ("n_clean held at %d" % n_clean if not nclean_override
                      else "n_clean set to %d by --n-clean" % n_clean)
        print("[strip] --strip-cells %d --n-pml %d (variant %r pre-registers"
              " %d / %d): %s, nz held at %d, ny DERIVED = 2*%d"
              " + %d + 2*%d = %d (pre-registered %d, delta %+d); strip y cells"
              " %d..%d; iy_node = %d + (%d-1)//2 = %d"
              % (n_strip, n_pml, variant, n_strip_reg, n_pml_reg, _nc_clause, nz,
                 n_pml, n_strip, n_clean, ny, int(g["ny"]), ny - int(g["ny"]),
                 j0, j1 - 1, j0, n_strip, j0 + (n_strip - 1) // 2), flush=True)
    if nclean_override:
        print("[clean] --n-clean %d (variant %r pre-registers %d): n_strip %d,"
              " n_pml %d and nz %d held, ny DERIVED = 2*%d + %d + 2*%d = %d"
              " (pre-registered %d, delta %+d); strip y cells %d..%d;"
              " iy_node = %d + (%d-1)//2 = %d"
              % (n_clean, variant, n_clean_reg, n_strip, n_pml, nz,
                 n_pml, n_strip, n_clean, ny, int(g["ny"]), ny - int(g["ny"]),
                 j0, j1 - 1, j0, n_strip, j0 + (n_strip - 1) // 2), flush=True)
    if pec_walls:
        print("[pec] --pec-walls: ymin/ymax stay PEC and no lateral layer is"
              " built; ny DERIVED = %d + 2*%d = %d (production %d, delta %+d)."
              "  n_clean = %d is measured to the wall itself (where the layer's"
              " inner face was), so the builder -- which still subtracts the %d"
              " cells a layer WOULD occupy -- is handed n_clean_lo = n_clean_hi"
              " = n_clean - n_pml = %d, and ITS ny = 2*%d + %d + 2*%d = %d;"
              " strip y cells %d..%d, iy_node = %d"
              % (n_strip, n_clean, ny, _PROD_NY, ny - _PROD_NY, n_clean, n_pml,
                 n_clean_y, n_pml, n_strip, n_clean_y,
                 2 * n_pml + n_strip + 2 * n_clean_y, j0, j1 - 1,
                 j0 + (n_strip - 1) // 2), flush=True)
    cell = T.H / n_sub
    grid = S.Grid.uniform(nx, ny, nz, nx * cell, ny * cell, nz * cell)
    cell_dt = float(cfl_dt(grid))
    warm, acc = _sc("warm-up steps", WARM), _sc("accumulation steps", ACC)
    if nsub_override:
        # Loud, and in mm: the log has to carry the geometry the run IS, not
        # just the cell.  ``was`` refolds the exact factor, so a row that did
        # not hold would print MOVED instead of ok.
        _was_cell = cell * _fac
        print("=" * 72, flush=True)
        print("[n-sub] --n-sub %d (variant %r pre-registers %d): cell = T.H/n_sub"
              " = %r -> %r m (x%s); nx=%d ny=%d nz=%d (production 440/60/33 x%s);"
              " nx/ny/nz FOLLOW the factor, not just nz"
              % (n_sub, variant, int(g["n_sub"]), T.H / int(g["n_sub"]),
                 cell, _fac, nx, ny, nz, _fac), flush=True)
        print("[n-sub] which dims follow (all as CELL COUNTS x %s): n_strip %d,"
              " n_clean %d, n_pml %d, n_ref %d, n_air %d, n_top %d, the x line"
              " (nx %d) and the station window; only n_sub itself sets the cell"
              % (_fac, n_strip, n_clean, n_pml, n_ref, n_air, n_top, nx),
              flush=True)
        _rows = (
            ("substrate h", n_sub, int(g["n_sub"])),
            ("strip w", n_strip, int(g["n_strip"])),
            ("y clearance", n_clean, int(g["n_clean"])),
            ("y PML inner face", n_pml + n_clean,
             int(g["n_pml"]) + int(g["n_clean"])),
            ("y PML thickness", n_pml, int(g["n_pml"])),
            ("air column", n_air, int(g["n_air"])),
            ("PEC lid (nz)", nz, int(g["nz"])),
            ("x PML inner face", n_pml, int(g["n_pml"])),
            ("x port plane", n_pml + n_ref, int(g["n_pml"]) + _nref_reg),
            ("x line", n_line, NX - int(g["n_pml"]) - _nref_reg),
            ("x PML thickness", n_pml, int(g["n_pml"])),
        )
        for _nm, _now, _was in _rows:
            _a, _b = _now * cell * 1e3, _was * _was_cell * 1e3
            print("[n-sub]   %-17s %6d cells = %10.6f mm   (was %6d cells ="
                  " %10.6f mm)  %s"
                  % (_nm, _now, _a, _was, _b,
                     "ok" if abs(_a - _b) <= 1e-9 else "MOVED"), flush=True)
        print("[n-sub] dt = %r s (was %r, x1/%s); same physical duration needs"
              " warm %d + acc %d = %d steps (was %d + %d = %d): the 2400/1350"
              " split is held and n_acc*dt is INVARIANT, so the tone the builder"
              " snaps does not move"
              % (cell_dt, cell_dt * _fac, _fac, warm, acc, warm + acc,
                 WARM, ACC, WARM + ACC), flush=True)
        print("=" * 72, flush=True)
    return dict(
        variant=variant, note=g["note"], eps_r=eps_r, eps_src=eps_src,
        eps_top=eps_top, width_override=width_override,
        pml_override=pml_override, nclean_override=nclean_override,
        pec_walls=pec_walls, n_clean_y=n_clean_y,
        n_strip=n_strip, n_strip_reg=n_strip_reg, n_clean=n_clean,
        n_clean_reg=n_clean_reg,
        n_pml=n_pml, n_pml_reg=n_pml_reg, n_ref=n_ref,
        n_sub=n_sub, n_air=n_air, n_top=n_top,
        nx=nx, ny=ny, nz=nz, n_line=n_line,
        ix_port=ix_port, k_strip=k_strip,
        j_strip=(j0, j1), j_centre=j0 + n_strip // 2,
        # node layer under the strip centre cell: strip cells are j0..j0+n_strip-1,
        # so cell 24..35 -> iy_node = 24 + (12-1)//2 = 29 (production value).
        iy_node=j0 + (n_strip - 1) // 2,
        cell=cell, dt=cell_dt, f0=float(T.F0),
        warm=warm, acc=acc, nsub_override=nsub_override,
        x_first=x_first, x_last=x_last, n_stations=n_stations,
        lid_cells_above=nz - k_strip,              # z cells strip top -> lid
        total_cells=nx * ny * nz,
        ref_cells=NX * _PROD_NY * _PROD_NZ,
    )


def _banner(res: dict, npz_out: str, n_guard: int = 0,
            smoke: bool = False) -> None:
    n_pml, n_strip, n_clean = res["n_pml"], res["n_strip"], res["n_clean"]
    cell, dt, f0 = res["cell"], res["dt"], res["f0"]
    ny, nz, nx = res["ny"], res["nz"], res["nx"]
    span_mm = (res["x_last"] - res["x_first"]) * cell * 1e3
    lam0_mm = 299792458.0 / f0 * 1e3
    print("=" * 72, flush=True)
    print("boxstudy   variant=%s   eps_r = %r (source: %s)%s"
          % (res["variant"], res["eps_r"], res["eps_src"],
             "   [SMOKE: build only]" if smoke else ""), flush=True)
    print("           %s" % res["note"], flush=True)
    print("-" * 72, flush=True)
    print("n_strip         = %d   (%.4f mm strip, cells j %d..%d)"
          % (n_strip, n_strip * cell * 1e3, res["j_strip"][0],
             res["j_strip"][1] - 1), flush=True)
    print("n_clean         = %d   (clear cells each side, to the %s)"
          % (n_clean, "PEC y wall" if res["pec_walls"] else "y PML inner face"),
          flush=True)
    if res["pec_walls"]:
        print("y walls         = PEC: no lateral layer, so the %d cells it"
              " occupied are gone (ny %d -> %d) and the strip meets a"
              " reflector at %d cells instead of an absorber"
              % (n_pml, ny + 2 * n_pml, ny, n_clean), flush=True)
    print("n_air           = %d   (air cells between strip and zmax)"
          % res["n_air"], flush=True)
    print("n_sub           = %d   (substrate cells, strip on node k=%d)"
          % (res["n_sub"], res["k_strip"]), flush=True)
    print("n_pml           = %d   n_ref = %d   n_top = %d (plain PEC lid)"
          % (n_pml, res["n_ref"], res["n_top"]), flush=True)
    if res["pec_walls"]:
        print("ny              = %d + 2*%d = %d   (production %d, delta %+d; no"
              " lateral layer at all)"
              % (n_strip, n_clean, ny, _PROD_NY, ny - _PROD_NY), flush=True)
    else:
        print("ny              = 2*%d + %d + 2*%d = %d   (production %d, delta %+d)"
              % (n_pml, n_strip, n_clean, ny, _PROD_NY, ny - _PROD_NY),
              flush=True)
    print("nz              = %d + %d + %d = %d   (production %d, delta %+d)"
          % (res["n_sub"], res["n_air"], res["n_top"], nz,
             _PROD_NZ, nz - _PROD_NZ), flush=True)
    print("nx              = n_pml + n_ref + n_line = %d   (production %d, delta %+d)"
          % (nx, _PROD_NX, nx - _PROD_NX), flush=True)
    print("iy_node         = j0 + (n_strip-1)//2 = %d + %d = %d"
          "   (production 29; strip centre y node)"
          % (res["j_strip"][0], (n_strip - 1) // 2, res["iy_node"]), flush=True)
    print("j_centre        = %d   (studies' j0 + n_strip//2)" % res["j_centre"],
          flush=True)
    print("lid above strip = nz - n_sub = %d z cells (strip top node k=%d, lid k=%d)"
          % (res["lid_cells_above"], res["k_strip"], nz), flush=True)
    print("cell            = %r m   (h=%r m, n_sub=%d)"
          % (cell, T.H, res["n_sub"]), flush=True)
    print("dt              = %r s   (= cfl_dt(grid), 0.99*cell/(c0*sqrt3))"
          % dt, flush=True)
    print("f0              = %.9f GHz   (%r Hz, lambda0 = %.4f mm)"
          % (f0 / 1e9, f0, lam0_mm), flush=True)
    print("-" * 72, flush=True)
    print("ix_port         = %d   x_first = %d cells = %.4f mm"
          % (res["ix_port"], res["x_first"], res["x_first"] * cell * 1e3),
          flush=True)
    print("x_last          = %d cells = %.4f mm   n_stations = %d"
          % (res["x_last"], res["x_last"] * cell * 1e3, res["n_stations"]),
          flush=True)
    print("span            = %.4f mm = %.4f lambda0(eps_r=%r)"
          % (span_mm, span_mm / lam0_mm, res["eps_r"]), flush=True)
    print("total cells     = %d   (nx=440 with the production box %d, ratio %.3f)"
          % (res["total_cells"], res["ref_cells"],
             res["total_cells"] / res["ref_cells"]), flush=True)
    print("nsteps          = warm %d + guard %d + acc %d = %d   source=lumped"
          % (res["warm"], n_guard, res["acc"],
             res["warm"] + n_guard + res["acc"]), flush=True)
    # The guard is a step count in the RECORD, not a knob of the box: the
    # transformed window opens at warm+guard and the banner says so, because
    # every number the run publishes is averaged inside it.
    print("window          = transformed steps %d..%d (%d of %d steps averaged)"
          % (res["warm"] + n_guard,
             res["warm"] + n_guard + res["acc"] - 1,
             res["acc"], res["warm"] + n_guard + res["acc"]), flush=True)
    if _CKPT_LINE is not None:
        # printed only when --ckpt-dir was given, so the banner of an unflagged
        # run is unchanged line for line
        print("checkpointing   = %s" % _CKPT_LINE, flush=True)
    print("npz_out         = %s" % npz_out, flush=True)
    print("=" * 72, flush=True)


def _settle(res: dict, wave, n_guard: int) -> None:
    """Is this record settled?  ONE verdict, out of the numbers the run returned.

    The question the guard band exists to answer, asked in the terms the rest of
    the project already uses (emfit/studies.py:5595-5607, MS_SETTLE_TOL): the
    phase constant refitted on the FIRST and on the SECOND half of the very same
    transformed record has to agree with itself, because every number averaged
    inside that window is only believable if the window agrees with itself.  A
    record still filling fits perfectly well, it just fits a different line
    depending on where the window was opened -- and nothing else in this driver's
    output can see that.

    Read off the returned ``wave`` only: ``beta``, ``beta_first_half``,
    ``beta_second_half`` (rad/m, each half accumulated separately by the solver)
    and, for the amplitude half, ``sx_station_first_half`` /
    ``sx_station_second_half`` (per-station mean Poynting flux, W/m^2).  Those two
    are filled ONLY when microstrip_wave was asked for its Poynting split; this
    driver never asks, so they arrive as ``None`` and the amplitude half-split
    prints ``unavailable`` with that reason instead of a number that was never
    measured.  Nothing here raises and nothing here touches the exit status: a
    guarded run that FAILS this test has still produced a record, and the runner
    above reads the verdict, not the return code.
    """
    # --- the window the split was taken over -------------------------------
    # wave.geometry carries the numbers the solve ACTUALLY used (studies.py:4636),
    # which is not the same thing as this driver's pre-registered warm/acc when
    # snapped_tone has moved n_acc to put f0 on a bin; the banner prints the
    # request and this line prints the record.
    _geo = getattr(wave, "geometry", None) or {}
    try:
        _w = int(_geo.get("n_warm", res["warm"]))
        _g = int(_geo.get("n_guard", n_guard))
        _a = int(_geo.get("n_acc", res["acc"]))
        print("SETTLE window: transformed steps %d..%d, %d steps averaged"
              " (record nsteps = %s = warm %d + guard %d + acc %d)"
              % (_w + _g, _w + _g + _a - 1, _a, _geo.get("nsteps", "?"),
                 _w, _g, _a), flush=True)
    except Exception as exc:                                      # noqa: BLE001
        print("SETTLE window: unreadable: %r" % (exc,), flush=True)

    # --- the reference test: beta on the two halves ------------------------
    tol = float(S.MS_SETTLE_TOL)
    _b1 = getattr(wave, "beta_first_half", None)
    _b2 = getattr(wave, "beta_second_half", None)
    _b = getattr(wave, "beta", None)
    beta_ok = None
    try:
        if _b1 is None or _b2 is None or not _b:
            print("SETTLE beta: unavailable: the run returned no half-record"
                  " phase constants (beta_first_half=%r, beta_second_half=%r, "
                  "beta=%r)" % (_b1, _b2, _b), flush=True)
        else:
            _drift = abs(float(_b1) - float(_b2)) / abs(float(_b))
            beta_ok = bool(np.isfinite(_drift) and _drift <= tol)
            print("SETTLE beta: first_half=%.6f second_half=%.6f rad/m"
                  "  |drift|/|beta| = %.3e  tol = %.0e  %s"
                  % (float(_b1), float(_b2), _drift, tol,
                     "settled" if beta_ok else "NOT settled"), flush=True)
    except Exception as exc:                                      # noqa: BLE001
        print("SETTLE beta: unreadable: %r" % (exc,), flush=True)

    # --- the same split on an amplitude: half-window Poynting flux ---------
    amp_ok = None
    _a1 = getattr(wave, "sx_station_first_half", None)
    _a2 = getattr(wave, "sx_station_second_half", None)
    try:
        if _a1 is None or _a2 is None:
            print("SETTLE amplitude: unavailable: sx_station_first_half/second_"
                  "half are None because poynting=%r in this run (geometry),"
                  " so no half-window Poynting flux was accumulated: the"
                  " amplitude half-split is NOT tested here"
                  % (_geo.get("poynting"),), flush=True)
        else:
            _m1 = float(np.nanmean(np.asarray(_a1, dtype=float)))
            _m2 = float(np.nanmean(np.asarray(_a2, dtype=float)))
            _ref = 0.5 * (_m1 + _m2)
            _adrift = (abs(_m1 - _m2) / abs(_ref)) if _ref else float("nan")
            amp_ok = bool(np.isfinite(_adrift) and _adrift <= tol)
            print("SETTLE amplitude: <sx> first_half=%.6e second_half=%.6e W/m^2"
                  "  |drift|/|<sx>| = %.3e  tol = %.0e  %s"
                  % (_m1, _m2, _adrift, tol,
                     "settled" if amp_ok else "NOT settled"), flush=True)
    except Exception as exc:                                      # noqa: BLE001
        print("SETTLE amplitude: unreadable: %r" % (exc,), flush=True)

    # --- the one verdict line ----------------------------------------------
    # PASS needs the beta half-split to pass; when the amplitude split could not
    # be formed the verdict is stated on beta ALONE and says so, rather than
    # quietly claiming a settledness it only half measured.
    if beta_ok is None:
        print("SETTLE verdict: FAIL (the beta half-split could not be formed, so"
              " settling was not demonstrated)", flush=True)
    elif amp_ok is None:
        print("SETTLE verdict: %s (beta half-split only: amplitude half-split"
              " unavailable, not part of this verdict)"
              % ("PASS" if beta_ok else "FAIL"), flush=True)
    else:
        print("SETTLE verdict: %s (beta %s, amplitude %s)"
              % ("PASS" if (beta_ok and amp_ok) else "FAIL",
                 "PASS" if beta_ok else "FAIL",
                 "PASS" if amp_ok else "FAIL"), flush=True)


def _builder_kwargs(res: dict, nsteps: int, n_warm: int, n_guard: int = 0) -> dict:
    """The microstrip_wave call run() makes, from the resolved geometry."""
    cell = res["cell"]
    return dict(
        w=res["n_strip"] * T.H / res["n_sub"],
        h=T.H, n_sub=res["n_sub"], n_air=res["n_air"], n_top=res["n_top"],
        n_strip=res["n_strip"], n_clean=res["n_clean_y"],
        n_clean_lo=res["n_clean_y"], n_clean_hi=res["n_clean_y"],
        n_pml=res["n_pml"], n_ref=res["n_ref"], n_line=res["n_line"],
        x_first=res["x_first"] * cell, x_last=res["x_last"] * cell,
        n_stations=res["n_stations"], eps_r=res["eps_r"],
        f_target=res["f0"], nsteps=nsteps, n_warm=n_warm, n_guard=n_guard,
        keep_slice=False, audit=False, source_kind="lumped",
        sink=None, frame_callback=None, plane_capture=False, drive=1.0,
    )


def _smoke(only=None) -> int:
    """Build the variants through microstrip_wave.  No time stepping.

    ``only`` is a single variant name -- main() passes it when --variant was
    given EXPLICITLY on the command line -- and then ONLY that box is built.
    None (--variant absent) keeps the all-variants sweep, in sorted order, with
    the same table, because that is the regression sweep other work reads.
    """
    print("=" * 72, flush=True)
    print("boxstudy SMOKE: build-only, nsteps=%d n_warm=%d, n_line=%d (nx=%d)"
          % (_SMOKE["nsteps"], _SMOKE["n_warm"], _SMOKE["n_line"],
             _SMOKE["n_line"] + 7), flush=True)
    print("  ny nz n_strip n_clean n_air n_sub iy_node cell dt f0 below are the"
          " RUN's values;", flush=True)
    print("  only nx / x_first / x_last / n_stations shrink to keep the build"
          " cheap.", flush=True)
    print("=" * 72, flush=True)
    if only is not None:
        print("boxstudy SMOKE: FILTERED -- --variant %s was given explicitly, so"
              " ONLY %s is built (no --variant builds all of: %s)"
              % (only, only, " ".join(sorted(_GEOM))), flush=True)
        print("=" * 72, flush=True)
    rc = 0
    rows = []
    for name in ([only] if only is not None else sorted(_GEOM)):
        res = _resolve(name, smoke=True)
        _set_fill(res["eps_top"])     # 'homog' arms the fill, others disarm it
        _banner(res, "<not written: --smoke builds only>", smoke=True)
        # --pec-walls: the layer is built through _pml_pec(), which opens the
        # same walls minus ymin/ymax.  _PML_SEEN is what that wrapper actually
        # left open, so the check below reads the build rather than the flag.
        S.PML = _pml_pec if res["pec_walls"] else _orig_pml
        _PML_SEEN.clear()
        kw = _builder_kwargs(res, _SMOKE["nsteps"], _SMOKE["n_warm"])
        try:
            wave = S.microstrip_wave(**kw)
        except Exception as exc:                                # noqa: BLE001
            print("[smoke] %-4s REFUSED by the builder: %s: %s"
                  % (name, type(exc).__name__, exc), flush=True)
            rows.append((name, "REFUSED", ""))
            rc = 1
            continue
        geom = getattr(wave, "geometry", None) or {}
        checks = []
        for key, want in (("nx", res["nx"]), ("ny", res["ny"]),
                          ("nz", res["nz"]), ("k_strip", res["k_strip"]),
                          ("j_strip", tuple(res["j_strip"]))):
            got = geom.get(key)
            ok = (tuple(got) == want) if key == "j_strip" else (got == want)
            checks.append((key, got, want, ok))
        for key, want in (("cell", res["cell"]), ("dt", res["dt"]),
                          ("f_target", res["f0"])):
            got = geom.get(key)
            ok = (got is not None
                  and abs(float(got) - float(want)) <= 1e-12 * abs(float(want)))
            checks.append((key, got, want, ok))
        if res["pec_walls"]:
            # the two lateral faces must NOT be in the list the layer opened
            _seen = _PML_SEEN.get("walls")
            _ok = (_seen is not None
                   and not any(w in ("ymin", "ymax") for w in _seen))
            checks.append(("pml_walls", _seen, "xmin/xmax only", _ok))
        bad = [c for c in checks if not c[3]]
        state = "PASS" if not bad else "FAIL"
        if bad:
            rc = 1
        print("[smoke] %-4s builder returned %s" % (name, type(wave).__name__),
              flush=True)
        for key, got, want, ok in checks:
            print("[smoke]   %-9s got %-22r want %-22r %s"
                  % (key, got, want, "ok" if ok else "MISMATCH"), flush=True)
        print("[smoke] %s" % ("every variant's geometry as pre-registered"
                              if state == "PASS" else
                              "SOME VARIANT DID NOT RESOLVE AS PRE-REGISTERED"),
              flush=True)
        print("[smoke] note: the record's analysed tone f is degenerate here"
              " (n_acc=%d), so f_target is what is checked."
              % (_SMOKE["nsteps"] - _SMOKE["n_warm"]), flush=True)
        rows.append((name, state,
                     "ny=%r nz=%r" % (geom.get("ny"), geom.get("nz"))))
    _set_fill(None)                   # leave the module clean
    S.PML = _orig_pml                 # and the layer unpatched
    print("=" * 72, flush=True)
    for name, state, extra in rows:
        print("[smoke] %-4s %-8s %s" % (name, state, extra), flush=True)
    print("[smoke] overall: %s" % ("PASS" if rc == 0 else "FAIL"), flush=True)
    print("=" * 72, flush=True)
    return rc


def main(argv=None) -> int:
    global EPS_R_CLI, FILL_EPS_CLI, _STRIP_CLI, _PML_CLI, _NCLEAN_CLI, _NSUB_CLI
    global _PEC_CLI
    global _CKPT_LINE
    args = _parser().parse_args(argv)
    # --variant's argparse default is None so "--variant was NOT given" stays
    # visible here: the non-smoke path has always run 'base' in that case, and
    # --smoke must build EVERY variant then, but ONLY the named one when the
    # flag was typed (mesh_k12.sh's STEP-1 gate smokes base at n_sub 12, where
    # the widest variants do not fit on the host).
    _variant_given = args.variant is not None
    if not _variant_given:
        args.variant = "base"
    _STRIP_CLI = int(args.strip_cells)
    _PML_CLI = int(args.n_pml)
    # False = the production box (both y layers absorbing), so nothing changes
    # unless the flag is given.  _resolve() reads it for every variant.
    _PEC_CLI = bool(args.pec_walls)
    # None = "the variant's own clearance"; only an explicit --n-clean overrides.
    _NCLEAN_CLI = None if args.n_clean is None else int(args.n_clean)
    # None = "the variant's own n_sub"; only an explicit --n-sub overrides.
    _NSUB_CLI = None if args.n_sub is None else int(args.n_sub)
    # --n-guard: a step count ADDED to the record (trackA.run's nsteps =
    # warm + guard + acc), never taken out of acc, so f0 and the transform's
    # span stay those of the unguarded run it is compared against.  0 = the
    # historical window, and every number this driver prints is then unchanged.
    _guard = int(args.n_guard)
    if _guard < 0:
        raise SystemExit("--n-guard %r is negative: the guard band is a step"
                         " count between the warm-up and the accumulation"
                         " window, so 0 is the floor" % args.n_guard)
    # --- checkpointing flags: validated HERE, before anything is resolved ----
    # --resume on its own is refused rather than quietly downgraded to a fresh
    # run: a resume that silently started from step 0 would produce a dump that
    # looks resumed and is not.
    if args.resume and args.ckpt_dir is None:
        raise SystemExit("--resume needs --ckpt-dir PATH: there is no directory"
                         " to resume from, and a run that silently started"
                         " from step 0 would not be the resumed run")
    if args.ckpt_dir is not None:
        if int(args.ckpt_every) < 1:
            raise SystemExit("--ckpt-every %r is not a step count: an interval"
                             " of 0 would never write a checkpoint, so the"
                             " --ckpt-dir run would silently keep nothing"
                             % args.ckpt_every)
        if int(args.ckpt_keep) < 1:
            raise SystemExit("--ckpt-keep %r keeps no checkpoint at all"
                             % args.ckpt_keep)
    if args.eps_r is not None:
        if not args.eps_r > 0.0:
            raise SystemExit("--eps-r %r is not a positive permittivity"
                             % args.eps_r)
        EPS_R_CLI = float(args.eps_r)
    if args.fill_eps is not None:
        if not args.fill_eps > 0.0:
            raise SystemExit("--fill-eps %r is not a positive permittivity"
                             % args.fill_eps)
        FILL_EPS_CLI = float(args.fill_eps)
    if args.smoke:
        return _smoke(args.variant if _variant_given else None)

    res = _resolve(args.variant, smoke=False)
    # A non-production strip width or PML thickness gets its own default dump
    # name, so a sweep can never overwrite the control dump (dump_box_base.npz)
    # it is read against.  The default (width and n_pml as pre-registered) keeps
    # the plain dump_box_<variant>.npz pattern, so existing dumps are still found.
    _tag = args.variant
    if res["width_override"]:
        _tag += "_w%d" % res["n_strip"]
    if res["pml_override"]:
        _tag += "_pml%d" % res["n_pml"]
    if res["nclean_override"]:
        _tag += "_nc%d" % res["n_clean"]
    if res["nsub_override"]:
        _tag += "_sub%d" % res["n_sub"]
    if res["pec_walls"]:
        # a PEC-wall box is a different physical problem from the absorbing one,
        # so it may never write over the control dump it would be read against
        _tag += "_pec"
    if _guard:
        # a guarded record is a different RECORD: same box, but the window is
        # opened _guard steps later, so it may never write over the
        # unguarded control dump (dump_box_<variant>.npz) it is read against
        _tag += "_g%d" % _guard
    npz_out = args.npz_out or os.path.join(_HERE, "dump_box_%s.npz" % _tag)
    # --- checkpointing: constructed HERE, where nsteps and the resolved box --
    # are both known and BEFORE microstrip_wave is called, because the object
    # is closed over by the kwarg filter inside _mw() below.
    #
    # ck stays None unless --ckpt-dir was given, and None is exactly what
    # reaches studies.microstrip_wave as ckpt=: that is the pre-checkpoint code
    # path (no directory created, no per-step array copy, no extra branch in
    # the loop), so an unflagged invocation of this driver is unchanged.
    _CKPT_LINE = None             # reset: an unflagged run prints no ckpt line
    _nsteps = res["warm"] + _guard + res["acc"]
    ck = None
    if args.ckpt_dir is not None:
        ck = CK.Checkpoint(args.ckpt_dir, every=int(args.ckpt_every),
                           keep=int(args.ckpt_keep), tag="box_%s" % _tag,
                           fingerprint=_ckpt_fingerprint(res, _nsteps, _guard))
        if args.resume:
            # never clear here: adopting what is already on disk IS the flag
            _at = ck.should_start(_nsteps)
            if _at >= _nsteps:
                # should_start() clamps to nsteps, so _at == nsteps here means
                # the checkpoint already holds the LAST step this invocation
                # asks for: a resume would run the loop zero times and then
                # re-dump a state no step of its own advanced (and every
                # checkpointer would report that dump as a completed run).
                print("[ckpt] RESUME refused: %s already holds a valid"
                      " checkpoint of tag box_%s at step %d and this"
                      " invocation asks for only %d step(s), so it would take"
                      " ZERO steps and re-dump an unadvanced state.  Ask for"
                      " more steps (--acc / --warm / --guard) or use a fresh"
                      " --ckpt-dir."
                      % (args.ckpt_dir, _tag, _at, _nsteps),
                      file=sys.stderr, flush=True)
                return 3
            if _at:
                print("[ckpt] RESUME from %s: the newest valid checkpoint"
                      " completed step %d of %d, so the solve continues at"
                      " step %d" % (args.ckpt_dir, _at, _nsteps, _at),
                      flush=True)
            else:
                # A refusal must SAY WHY: the hazard this feature exists to remove
                # is a run that silently starts over, so name the reason the
                # newest candidate pair was refused (ck.why() -- field-level when
                # that manifest carries a fingerprint string, the sha256 pair
                # otherwise) and how many candidates were refused at all
                # (ck.rejections(), newest step first).  should_start() above is
                # what filled both in.
                _why = ck.why()
                _nrej = len(ck.rejections())
                print("[ckpt] RESUME asked for, but %s holds no usable"
                      " checkpoint: no usable checkpoint, starting from step 0."
                      "%s%s"
                      % (args.ckpt_dir,
                         "" if not _why else "  WHY: %s" % (_why,),
                         "" if _nrej <= 1 else
                         "  (newest of %d rejected pair(s))" % (_nrej,)),
                      flush=True)
        else:
            # a FRESH run must never silently adopt an older state
            ck.clear()
            print("[ckpt] FRESH run: DISCARDED every stale checkpoint of tag"
                  " box_%s in %s.  Pass --resume to continue one instead"
                  % (_tag, args.ckpt_dir), flush=True)
        print(ck.describe(), flush=True)
        _CKPT_LINE = ("%s every %d steps keep %d %s"
                      " (tag box_%s, %d steps)"
                      % (args.ckpt_dir, int(args.ckpt_every),
                         int(args.ckpt_keep),
                         "RESUME" if args.resume else "FRESH", _tag, _nsteps))
    _banner(res, npz_out, n_guard=_guard)
    _set_fill(res["eps_top"])         # loud banner when the box is filled

    n_line = res["n_line"]
    # --pec-walls: the clearance the BUILDER must be handed (see _resolve) --
    # res["n_clean"] stays the physical clearance to the wall (18 on 'base'),
    # n_clean_y is what makes microstrip_wave's ny = 2*n_pml + n_strip +
    # 2*n_clean_y land on n_strip + 2*n_clean, i.e. 48 instead of 60.  Every
    # consumer below (trackA's _n_grid assertion included) takes n_clean_y.
    n_clean_y = res["n_clean_y"]
    # patch BEFORE run() so run()'s keyword forwarding and its _n_grid /
    # _station_cells assertions all see the same numbers.
    T.N_AIR = res["n_air"]                # nz comes from here (run() reads it)
    # --n-sub moves the cell, so the substrate count must reach trackA too:
    # run() converts x_first/x_last to metres with H/N_SUB (trackA_energy.py:973)
    # and _n_grid() takes nz = N_SUB + N_AIR + N_TOP, which run() asserts the
    # built mesh against.  Patching N_SUB (not just passing n_sub to the
    # builder) is what keeps that assertion describing the same grid.
    T.N_SUB = res["n_sub"]
    T.N_TOP = res["n_top"]
    # run() asserts the built mesh against trackA._n_grid(), which reads N_PML
    # and N_STRIP off trackA_energy as well as N_REF/N_LINE/N_AIR: without these
    # two the assertion compares the production (440, 60, 33) against a box that
    # was deliberately widened, so BOTH axes must patch them here.
    T.N_PML = res["n_pml"]
    T.N_STRIP = res["n_strip"]
    T.N_REF = res["n_ref"]
    T.N_LINE = n_line
    T.X_FIRST = res["x_first"]
    T.X_LAST = res["x_last"]
    T.N_STATIONS = res["n_stations"]
    T._station_cells = _station_cells     # see the function's docstring
    _st_cells = _station_cells()
    if (_st_cells.size != res["n_stations"] or _st_cells[0] != res["x_first"]
            or _st_cells[-1] != res["x_last"] or _st_cells[-1] > res["nx"] - 2):
        raise SystemExit("station cells %r..%r (%d) are not %d..%d (%d on nx=%d)"
                         % (_st_cells[0], _st_cells[-1], _st_cells.size,
                            res["x_first"], res["x_last"], res["n_stations"],
                            res["nx"]))

    # --- what this run overrides on microstrip_wave ------------------------
    # Applied through inspect.signature so only names that really ARE parameters
    # are touched, and every applied override is printed.  n_strip is the
    # production strip in all three variants, so the layout inside the box never
    # moves; only the clearance (wide) or the air column (lid) does.  w is the
    # same expression trackA uses (w = N_STRIP*H/N_SUB), so the n_strip*cell vs
    # w check at studies.py:3105-3112 is satisfied exactly.
    _SIG = inspect.signature(_orig_mw)
    _WANT = (
        ("eps_r", res["eps_r"]),
        ("n_strip", res["n_strip"]),
        ("n_clean", n_clean_y),
        ("n_clean_lo", n_clean_y),
        ("n_clean_hi", n_clean_y),
        ("w", res["n_strip"] * res["cell"]),
    )
    # The checkpoint kwargs go through the SAME inspect.signature filter as the
    # overrides above: a builder that does not take them is never handed a
    # stray keyword, and a builder that does is.  ck is None when --ckpt-dir
    # was not given, so ckpt=None is forwarded there and nothing else changes.
    # The two state callables carry the energy budget, the one thing studies.py
    # does not own (trackA_energy.Budget lives inside run()).  The handle on it
    # is _budget_cell: filled in by _mw() below from the frame callback the run
    # installs, empty until that callback arrives.
    _budget_cell = {"b": None}

    def _budget_state_fn(step):
        # Called at SAVE time, after studies has also closed this step's
        # frame_callback (studies.py:4049 then :4060), so the Budget already
        # holds every number of step ``step``.  {} is the legal answer while the
        # handle is unknown: a run whose frame callback never arrived has no
        # budget state to add, and returning {} never raises.
        b = _budget_cell["b"]
        if b is None:
            return {}
        return _budget_state(b)

    def _budget_restore_fn(state):
        # Called at RESUME time, BEFORE the step loop (studies.py:4003), i.e.
        # before the first frame_callback has set this Budget up.
        b = _budget_cell["b"]
        if b is None:
            raise RuntimeError(
                "resuming with an energy budget needs the run's own Budget"
                " object, but the frame callback that carries it has not"
                " arrived: ckpt_restore_fn ran before microstrip_wave installed"
                " it.  Refusing rather than continuing with an empty Budget,"
                " whose residual would then be summed over a window it never"
                " measured.")
        _budget_restore(b, state)

    _CKPT_KW = (
        ("ckpt", ck),
        ("ckpt_state_fn", _budget_state_fn if ck is not None else None),
        ("ckpt_restore_fn", _budget_restore_fn if ck is not None else None),
    )
    _NSTEPS_TOTAL = res["warm"] + _guard + res["acc"]   # as handed to T.run below
    _clock = {"n": 0, "t0": 0.0}

    def _mw(**kw):
        applied = []
        for _name, _val in _WANT:
            if _name in _SIG.parameters:
                kw[_name] = _val
                applied.append("%s=%r" % (_name, _val))
        for _name, _val in _CKPT_KW:
            if _name in _SIG.parameters:
                kw[_name] = _val
                if ck is not None:
                    # only logged when checkpointing is ON: an unflagged run's
                    # "overrides applied" line stays byte-identical
                    applied.append("%s=%s"
                                   % (_name, "None" if _val is None
                                      else type(_val).__name__))
        # The Budget studies is about to build is unreachable from here except
        # through the callback it passes (trackA_energy.py:988
        # ``frame_callback=budget.frame``): a bound method's __self__ IS the
        # Budget, and None when the callback is a plain function.  Nothing
        # reads the cell unless a state callable was forwarded, so filling it
        # on an unflagged run changes no behaviour.
        _orig_cb = kw.get("frame_callback")
        _budget_cell["b"] = getattr(_orig_cb, "__self__", None)
        _clock["n"] = 0
        _clock["t0"] = time.time()

        def _cb(stepper, *a, **k):
            # studies calls ``frame_callback(stepper)`` -- one positional
            # argument, once per Yee step, BEFORE the warm-up gate
            # (studies.py:3836-3837) -- so every one of them is counted.
            _clock["n"] += 1
            n = _clock["n"]
            if n % 25 == 0:
                el = time.time() - _clock["t0"]
                eta = el * (_NSTEPS_TOTAL - n) / float(n)
                print("step %d/%d  %.2f%%  elapsed %.1f s  eta %.0f s"
                      % (n, _NSTEPS_TOTAL, 100.0 * n / _NSTEPS_TOTAL, el, eta),
                      flush=True)
            if _orig_cb is not None:
                return _orig_cb(stepper, *a, **k)
            return None

        if "frame_callback" in _SIG.parameters:
            kw["frame_callback"] = _cb
        print("[box] overrides applied: %s" % " ".join(applied), flush=True)
        return _orig_mw(**kw)

    t0 = time.time()
    S.microstrip_wave = _mw
    # the layer run() builds must be the PEC one too: run() calls the patched
    # microstrip_wave, which calls S.PML, so the patch has to be live HERE, not
    # only inside _mw().
    S.PML = _pml_pec if res["pec_walls"] else _orig_pml
    _PML_SEEN.clear()
    T.S = S
    try:
        rc = T.run(
            warm=res["warm"],
            acc=res["acc"],
            n_guard=_guard,           # settling guard: ADDED to the record
            source="lumped",
            dump_planes=True,
            npz_out=npz_out,
            tag="box_%s" % args.variant,
            n_clean=n_clean_y,        # what run()'s _n_grid assertion must see
            split_pml=bool(args.split_pml),   # optional per-slab attribution
        )
    finally:
        S.microstrip_wave = _orig_mw
        S.PML = _orig_pml
        T._station_cells = _orig_station_cells
        _set_fill(None)               # restore S.material_matrices
    print("[%s] run() returned %r after %.1f s"
          % (args.variant, rc, time.time() - t0), flush=True)
    if res["pec_walls"]:
        print("[pec] the RUN's layer opened walls=%r axes=%r"
              % (_PML_SEEN.get("walls"), _PML_SEEN.get("axes")), flush=True)
    if os.path.exists(npz_out):
        print("[%s] npz %s %d bytes"
              % (args.variant, npz_out, os.path.getsize(npz_out)), flush=True)
    # --- settledness: is the window the run just averaged trustworthy? ------
    # Stated BEFORE the budget, because the budget says the field was advanced
    # consistently while this says whether the record it was advanced over had
    # stopped filling: a consistent record of a transient passes the budget.  The
    # wave comes back as rc["wave"], so nothing here is recomputed; a missing or
    # odd wave prints unavailable lines and leaves the exit status alone (see
    # _settle).
    _settle(res, rc.get("wave") if isinstance(rc, dict) else None, _guard)
    # --- energy audit: ONE line, at the END, read off the run's own Budget --
    # T.run() hands its Budget back as rc["budget"], so every number below is
    # taken from the run rather than recomputed here and cannot disagree with the
    # bookkeeping that produced it.  The line deliberately ends the data output:
    # it is the closure identity sum(terms) = R that says whether the field the
    # npz holds was advanced consistently, and it was previously computed and
    # thrown away.  Nothing here may raise -- a missing or odd budget prints an
    # UNAVAILABLE line and leaves the exit status alone.
    _bud = rc.get("budget") if isinstance(rc, dict) else None
    if _bud is None:
        print("BUDGET unavailable: run() handed back no budget (rc is %s)"
              % type(rc).__name__, flush=True)
    else:
        try:
            _cum = getattr(_bud, "cum", None) or {}
            _rel = float(_bud.rel_residual)
            _terms = " ".join("%s=%+.6e" % (k, float(_cum[k])) for k in T._TERMS)
            print("BUDGET variant=%s steps=%d %s rel=%.3e tol=%.0e %s"
                  % (args.variant, int(getattr(_bud, "n", 0)), _terms, _rel,
                     T.RUN_TOL,
                     "PASS" if abs(_rel) <= T.RUN_TOL else "FAIL"), flush=True)
        except Exception as exc:                              # noqa: BLE001
            print("BUDGET unreadable: %r" % (exc,), flush=True)
        if getattr(_bud, "split_pml", False):
            # NOT per PML face: six SLABS.  Each bucket adds up every damped
            # edge/face lying on one PAIR of parallel walls (x_lo/x_hi,
            # y_lo/y_hi), the corner where an x-slab meets a y-slab, and the
            # undamped interior.  There is no z bucket because this box opens no
            # z PML, and nothing here is a per-face number.
            print("[budget] --split-pml attribution over 6 SLABS -- x_lo, x_hi,"
                  " y_lo, y_hi, corner (x-slab and y-slab overlap), interior --"
                  " NOT per PML face: each row sums all the damped edges/faces"
                  " on that pair of parallel walls, and z has no PML here",
                  flush=True)
            try:
                _tbl = _bud.pml_table()
            except Exception as exc:                          # noqa: BLE001
                _tbl = "[budget] pml_table() failed: %r" % (exc,)
            if _tbl:
                print(_tbl, flush=True)
    # --- truthful exit status ----------------------------------------------
    # T.run() returns a DICT on the success path (keys: budget, wave, elapsed,
    # dump_path, out_path), not an int, so nothing below may raise: every
    # lookup is a guarded .get, every conversion is wrapped.
    if rc is None:
        return 0
    if isinstance(rc, dict):
        try:
            _npz = rc.get("out_path") or rc.get("dump_path") or npz_out
        except Exception:                                       # noqa: BLE001
            _npz = npz_out
        try:
            _nb = "%d" % os.path.getsize(_npz)
        except Exception:                                       # noqa: BLE001
            _nb = "?"
        try:
            _el_s = "%.1f" % float(rc.get("elapsed"))
        except Exception:                                       # noqa: BLE001
            _el_s = "?"
        print("%s: OK, npz %s (%s bytes) %s s"
              % ("box_%s" % args.variant, _npz, _nb, _el_s), flush=True)
        return 0
    try:
        if rc == 0:
            return 0
        return int(rc)
    except Exception:                                           # noqa: BLE001
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
