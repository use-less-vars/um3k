#!/usr/bin/env python3
"""run_mode_convergence.py -- two-axis (box width x box height) convergence
harness for ``emfit.mode2d.solve_modes_mixed``.

WHAT IT IS
----------
One driver, one process, one case at a time:

    axis A   lateral box width   W  in {6.4, 9.6, 12.8, 16.0, 19.2, 25.6} mm  at H = 4.0
    axis B   vertical box height H  in {4.0, 5.6, 7.2, 8.8} mm           at W = 12.8
    axis C   mesh refinement     dx in {0.4, 0.2} mm                     at small W
    axis C'  the dx set {0.4, 0.2, 0.16, 0.1333} mm at W = 6.4, H = 8.8 mm -- the
             H-independence control for axis C: same refinement, 2.2x taller box
    x        closure             {"open", "pec_box"}   (every case, both)

Optional, OFF by default: ``--stage2-second-width`` adds FOUR records to the grid
above -- W = 19.2 mm at H = 4.0 and 8.8 mm, dx = 0.2 mm, one per closure.  That
is the first mesh refinement at a width other than 6.4 / 12.8 mm, so the dx
correction is measured at a width where the b/W fit only extrapolates.  Without
the flag the grid is exactly what the axis list above describes, and a bare run
is unchanged.

Optional, also OFF by default and independent of the flag above:
``--stage3-widest-refinement`` adds TWO records -- W = 25.6 mm, H = 4.0 mm,
dx = 0.2 mm, one per closure.  The dx 0.4 -> 0.2 mm correction is measured today
at W = 6.4 / 9.6 / 12.8 / 19.2 mm and is width dependent; W = 16.0 and 25.6 mm
carry dx = 0.4 mm only, so at the widest box that correction is extrapolated.
These two cases measure it there, which is the largest remaining systematic in
the mesh analysis.

The PHYSICAL cross-section is held fixed while the computational box grows:
substrate height 1.6 mm, strip width 3.2 mm, eps_r = 4.4, f = 6.0 GHz
(``emfit/studies.py:1178-1184``: MS_H, MS_W, MS_EPS_R, MS_F_TARGET).  The box is
``W x H`` with the substrate on the bottom wall, the strip centred in x at
z = hs, and the vertical air clearance is ``H - 1.6 mm``.  A case is converged
when beta stops moving as either box dimension grows.

WHAT IT WRITES (all under ``<script>/out`` by default)
-----------------------------------------------------
    cases/<key>.json   one ATOMIC record per case (tmp + os.replace).  Never a
                       half-written file, so the study can be killed at any
                       moment and resumed with no loss and no rework.
    table.csv          flattened record of every case on disk, REWRITTEN after
                       every case
    table.md           the same, plus the per-axis convergence blocks (successive
                       relative change in beta, observed order, Aitken limit),
                       REWRITTEN after every case

Resume rule: a record whose ``status`` is ``ok`` AND whose ``spec_hash`` matches
the current spec is skipped (no re-solve).  ``error`` records are skipped too
unless ``--retry-errors`` is given (a deterministic failure must not spin).  A
``skipped_budget`` record is re-tested against the *current* ``--max-gb``, so
raising the budget resumes those cases instead of re-planning them.

RESOURCES
---------
The dense path is engaged for every case (see MONKEYPATCH below), so cost is the
dense generalised eigenproblem: wall ~ O(n_dof^3), RAM ~ n_dof^2 * 16 * 6 bytes
(six dense complex128 n_dof x n_dof working matrices).  ``--dry-run`` prints
those predictions for the whole grid WITHOUT solving anything -- it builds each
mesh and its PEC mask (cheap: no assembly, no eigensolve) and reports n_dof,
predicted peak RAM and predicted wall time, flagging the cases that exceed
``--max-gb``.  Such a case is recorded as ``skipped_budget`` and the run
continues on the rest; nothing is ever silently dropped.  ``--plan`` prints the
resume plan instead (settled count, then every pending case key with its
``spec_hash``) and exits read-only: no mesh, no eigensolve, no writes.

MONKEYPATCH -- the only thing this driver changes inside the library
-------------------------------------------------------------------
``emfit/`` is READ-ONLY for this harness; no file under it is edited.  The one
run-time change is a module-level constant assigned from here::

    from emfit import mode2d
    mode2d._MIXED_DENSE_MAX = 10 ** 9

``mode2d`` reads that constant INSIDE the call path
(``emfit/mode2d.py:2162``: ``use_dense = (n_e <= _MIXED_DENSE_MAX) if dense is
None else bool(dense)``), i.e. by module-global lookup at call time, so the
assignment above does take effect and keeps every case on the dense solver.
Without it a case above n_e = 3000 would silently switch to the sparse path and
stop being comparable with the small ones -- a convergence study that changes
algorithm halfway through is worthless.  The value in force is stamped into
every record (``mode2d_dense_max``) so a result can never be read out of context.

TRUNCATED ERRORS
----------------
Solver failures are recorded with a TRUNCATED message.  The residual-tolerance
``ValueError`` in ``mode2d`` embeds the full candidate ``beta^2`` and residual
arrays in its text (~970 floats); printing that verbatim buries the run log.

Exit status: 0 study finished (or dry run printed), 1 at least one case ended in
``error``, 2 bad command line.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import resource
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------
# repo root: this file lives at <repo>/tools/host/mode_convergence/x.py, so
# never count ".." -- ask tools/host/_bootstrap.py (see its docstring for the
# two traps: three levels down, and C1_REPO is not a *path* for the interpreter)
# ---------------------------------------------------------------------------
sys.path.insert(0, os.path.join(HERE, os.pardir))
from _bootstrap import bootstrap                      # noqa: E402

REPO = bootstrap(start=HERE, extra_paths=("build/cpp",))

from emfit import mode2d                              # noqa: E402

#: see MONKEYPATCH in the module docstring -- library constant, call-time lookup
mode2d._MIXED_DENSE_MAX = 10 ** 9
DENSE_MAX_APPLIED = int(mode2d._MIXED_DENSE_MAX)

# ---------------------------------------------------------------------------
# physics / geometry constants (emfit/studies.py:1178-1184)
# ---------------------------------------------------------------------------
C0 = 299792458.0
F_GHZ = 6.0           # MS_F_TARGET = 6.0e9
EPS_R = 4.4           # MS_EPS_R
SUB_H_MM = 1.6        # MS_H
STRIP_W_MM = 3.2      # MS_W
GEOM_TOL = 1.0e-9     # metres; every node coordinate is an exact multiple of dx

# ---------------------------------------------------------------------------
# cost model.  Dense generalised eigenproblem, so wall ~ n_dof^3 and RAM ~ the
# six dense complex128 n_dof x n_dof working matrices.
#   anchor: 28.90 s wall at n_dof = 1603
# ---------------------------------------------------------------------------
T_ANCHOR_S = 28.90
T_ANCHOR_DOF = 1603
DENSE_MATS = 6
ELEM_BYTES = 16       # complex128

DEFAULT_MAX_GB = 12.0
CLOSURES = ("open", "pec_box")

W_AXIS_MM = (6.4, 9.6, 12.8, 16.0, 19.2)   # axis A, H = 4.0 mm, dx = 0.4 mm
H_AXIS_MM = (4.0, 5.6, 7.2, 8.8)           # axis B, W = 12.8 mm, dx = 0.4 mm
DX_FINE_MM = 0.2                           # axis C, H = 4.0 mm
DX_FINE_W_MM = (6.4, 9.6, 12.8)

#: the H = 8.8 mm line at the COARSE cell size.  W = 6.4 (dx family), 12.8 (axis
#: B) and 19.2 (corner) are already on that line; these fill it in between and
#: beyond them, all at dx = 0.4 mm like every other point on it.
H_LINE_MM = 8.8
H_LINE_W_MM = (9.6, 16.0, 25.6)

#: Third cell size.  0.1333 mm is NOT an exact divisor of the physical box, so
#: ``build_geometry`` rounds each count to the nearest integer number of cells
#: and the mesh carries the nearest REPRESENTABLE box instead of the nominal one:
#: 48 x 30 cells -> 6.3984 x 3.9990 mm, strip 3.1992 mm, substrate 1.5996 mm,
#: i.e. every dimension 0.025 % off nominal.  That is 2.5e-4 in relative terms,
#: far below the effect being measured, but it is a real (small) change of the
#: cross-section and is reported as such rather than passed off as exact.
DX_COARSE_THIRD_MM = 0.1333

#: Fourth cell size, inserted BETWEEN the 0.2 and 0.1333 mm points.  Unlike
#: 0.1333 mm this one is an EXACT divisor of every geometric length in the
#: study, on purpose: 6.4/0.16 = 40, 8.8/0.16 = 55, 3.2/0.16 = 20, 1.6/0.16 = 10,
#: so ``build_geometry``'s round() is a no-op, the mesh carries the nominal box
#: exactly, and no similarity correction (s_x, s_y) is needed.  It is therefore a
#: clean member of the refinement sequence, not a repeat of the 0.1333 mm case.
DX_EXACT_FOURTH_MM = 0.16

#: exact-case calibration box (uniform fill, see ``calibrate_exact.py``): small on
#: purpose, since the point is a known analytic answer, not a realistic mode.
CAL_W_MM = 6.4
CAL_H_MM = 2.4
#: air and the substrate's own eps: both ends of the physical range, both closures
CAL_EPS_UNIFORM = (1.0, 4.4)

SMOKE_KEY = "open__W12.8mm_H4.0mm_dx0.4mm"  # the banked reference case


def say(msg):
    sys.stdout.write(str(msg) + "\n")
    sys.stdout.flush()


# ---------------------------------------------------------------------------
# case specs
# ---------------------------------------------------------------------------
def make_spec(closure, box_w_mm, box_h_mm, dx_mm):
    return {
        "closure": closure,
        "box_w_mm": float(box_w_mm),
        "box_h_mm": float(box_h_mm),
        "dx_mm": float(dx_mm),
        "strip_w_mm": STRIP_W_MM,
        "sub_h_mm": SUB_H_MM,
        "eps_r": EPS_R,
        "f_ghz": F_GHZ,
    }


def _mm(value):
    """One decimal, always: 12.8 -> "12.8", 4.0 -> "4.0" (never "%g"'s "4")."""
    return "%.1f" % float(value)


def _dxmm(value):
    """Four decimals for dx, trailing zeros trimmed: 0.4 -> "0.4", 0.1333 -> "0.1333".

    dx gets its OWN formatter.  ``_mm`` would round 0.1333 to "0.1" and make two
    different cell sizes share one key, i.e. silently resolve to the wrong record.
    """
    out = ("%.4f" % float(value)).rstrip("0")
    return out + "0" if out.endswith(".") else out


def case_key(spec):
    key = "%s__W%smm_H%smm_dx%smm" % (
        spec["closure"], _mm(spec["box_w_mm"]), _mm(spec["box_h_mm"]),
        _dxmm(spec["dx_mm"]))
    # a calibration case is the SAME mesh with a different fill, so it must not
    # collide with the physical case it shares a geometry with
    if spec.get("uniform_eps") is not None:
        key += "__eps%g_uniform" % float(spec["uniform_eps"])
    return key


def spec_hash(spec):
    blob = json.dumps(spec, sort_keys=True).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()[:16]


def build_case_specs(include_stage2=False, include_stage3=False):
    """The proposed grid, deduplicated, deterministic order.

    ``include_stage2`` (--stage2-second-width, OFF by default) appends the four
    STAGE 2 records described at the end of this function; ``include_stage3``
    (--stage3-widest-refinement, OFF by default, independent of stage 2) appends
    the two STAGE 3 records described there.  Nothing else changes.
    """
    specs = []

    def add(closure, w, h, dx):
        specs.append(make_spec(closure, w, h, dx))

    for closure in CLOSURES:
        for w in W_AXIS_MM:                       # axis A (W at H = 4.0)
            add(closure, w, 4.0, 0.4)
        for h in H_AXIS_MM:                       # axis B (H at W = 12.8)
            add(closure, 12.8, h, 0.4)
        for w in DX_FINE_W_MM:                    # axis C (dx = 0.2)
            add(closure, w, 4.0, DX_FINE_MM)

    # ---- axis B height at the fine cell size: a SECOND doubly refined box ---
    # Every axis-B point above is dx = 0.4 mm, so the W and H corrections have
    # only ever been measured on the coarse mesh while the box extrapolation in
    # use assumes they ADD.  That assumption is measurably FALSE: at the one
    # doubly refined box in the grid (W = 19.2, H = 8.8, dx 0.4 -> 0.2 mm) the
    # measured change is -0.494 % (open) / -0.573 % (pec_box) away from the sum
    # of the two single-axis corrections.  ONE box cannot say whether that
    # deficit shrinks, holds or grows with box size, so a second doubly refined
    # box is asked for here.  W = 12.8, H = 8.8, dx = 0.2 mm is the cheapest
    # such box available: dx = 0.4 mm already exists there (axis B), so the
    # coarse endpoint costs nothing and only one new case per closure is paid
    # for.  Together with the W = 6.4, H = 8.8 mm dx family added below, this
    # puts two refined points on the H = 8.8 mm line, so the additivity deficit
    # can be RE-MEASURED at a second box.  It is a second POINT, not a fit: it
    # does NOT resolve the additivity question, it only makes the deficit
    # observable at a box size other than W = 19.2 mm.
    add("open", 12.8, 8.8, DX_FINE_MM)
    add("pec_box", 12.8, 8.8, DX_FINE_MM)

    # ---- the wider box / taller box corners that the axes do not reach ----
    add("pec_box", 25.6, 4.0, 0.4)
    add("pec_box", 12.8, 12.8, 0.4)
    add("pec_box", 12.8, 16.0, 0.4)
    add("open", 25.6, 4.0, 0.4)
    add("open", 19.2, 8.8, 0.4)
    add("pec_box", 19.2, 8.8, 0.4)

    # ---- the H = 8.8 mm line filled in at dx = 0.4 mm -------------------
    # The additivity deficit (B3 of analyse_convergence_v2.py) is measured at one
    # box only, W = 19.2 / H = 8.8.  Three more COARSE boxes on the same H = 8.8
    # line re-measure the W correction at a height where it is already known to
    # be smaller than at H = 4.0, so the deficit becomes observable at more than
    # one W instead of resting on a single box.  dx = 0.4 mm is the cell size
    # every other point on that line uses (axis B, the 19.2/25.6 corners, the
    # W = 6.4 dx family), so the new points are directly comparable with them.
    for closure in CLOSURES:
        for w in H_LINE_W_MM:
            add(closure, w, H_LINE_MM, 0.4)

    # ---- measurement programme: the W = 25.6 mm H-series at dx = 0.4 mm ----
    # PURPOSE: the open closure has NO record above H = 8.8 mm anywhere in this
    # grid, so its H-limit and its dH_resid are currently TRANSFERRED from
    # pec_box rather than measured.  These points make both quantities MEASURED
    # at the widest box for the same closure pair every other axis uses.  The
    # H = 16.0 mm member of this series is contributed by the H = 16.0 line
    # below (one add, not two).  Cheapest first, so the run shows progress
    # within minutes.
    for h in (5.6, 7.2, 12.8):
        add("open", 25.6, h, 0.4)

    # ---- measurement programme: the H = 16.0 mm line at dx = 0.4 mm ----
    # PURPOSE: gives the H interaction term a SECOND separation - H1 = 8.8 /
    # H2 = 16.0 alongside the existing H1 = 4.0 / H2 = 8.8 - which tests
    # whether the monotone growth of C(W) = b(W, 4.0) - b(W, 8.8) is physical
    # or an artefact of the H = 4.0 point.  pec_box at W = 12.8 is already in
    # the grid above, so only its open twin is new at that width.
    for w in (12.8, 16.0, 19.2):
        add("open", w, 16.0, 0.4)
    add("open", 25.6, 16.0, 0.4)      # also the W-series' H = 16.0 member
    for w in (16.0, 19.2, 25.6):      # ~20/35/89 min: last is the dearest of the line
        add("pec_box", w, 16.0, 0.4)

    # ---- NOT in the grid on purpose: dx = 0.2 mm at W = 25.6 / H = 8.8 ----
    # A third measurement programme (a second doubly refined box at the widest
    # tall box: open 22583 dof, pec_box 22152 dof) is deliberately NOT added
    # here, so that a bare `python3 run_mode_convergence.py` stays a ~6 h run.
    # It is 2 records at ~20-28 h EACH and needs `--max-gb 48`, because the RAM
    # model below over-predicts the real peak by ~3x (45.6 GB modelled vs
    # 15.3 GB measured-equivalent) and the default 12 GB gate would otherwise
    # record both as skipped_budget.  Whoever funds ~2 days of wall time adds
    # them here:
    #     add("open", 25.6, 8.8, DX_FINE_MM)
    #     add("pec_box", 25.6, 8.8, DX_FINE_MM)

    # ---- axis C extended to the third cell size, on the small box ----
    add("open", 6.4, 4.0, DX_COARSE_THIRD_MM)
    add("pec_box", 6.4, 4.0, DX_COARSE_THIRD_MM)

    # ---- axis C repeated on a TALL box (W = 6.4 mm, H = 8.8 mm) ----
    # The dx correction was only ever measured at H = 4.0 mm.  If it is a
    # property of the cell size it must not care about H, so the same three cell
    # sizes are asked for at a height where the vertical discretisation does the
    # same 22/44/66-cell work a 4.0 mm box does at 10/20/30 cells.  Same closure
    # pair as every other dx triplet so the two H values are directly comparable.
    # The four cell sizes are the three above PLUS the exact-divisor 0.16 mm
    # point, which sits between 0.2 and 0.1333 mm and costs no similarity
    # correction (see DX_EXACT_FOURTH_MM).
    for closure in CLOSURES:
        for dx in (0.4, DX_FINE_MM, DX_EXACT_FOURTH_MM, DX_COARSE_THIRD_MM):
            add(closure, 6.4, 8.8, dx)

    # ---- exact-case calibration: UNIFORM fill everywhere, so the discrete
    # problem has a known analytic answer (TEM: beta = k0 sqrt(eps_u)) and any
    # deviation is solver error with nothing else to blame.  eps_eff == eps_max
    # there, which the library mode guard rejects by design, hence guard=False.
    for closure in CLOSURES:
        for eps_u in CAL_EPS_UNIFORM:
            for dx in (0.4, DX_FINE_MM, DX_COARSE_THIRD_MM):
                spec = make_spec(closure, CAL_W_MM, CAL_H_MM, dx)
                spec["eps_r"] = float(eps_u)
                spec["uniform_eps"] = float(eps_u)
                spec["guard"] = False
                specs.append(spec)

    # ---- STAGE 2 (opt-in: --stage2-second-width): a second-width mesh pair ---
    # Every dx = 0.2 mm case in the grid sits at W = 6.4, 9.6 or 12.8 mm (axis C)
    # or at W = 6.4 / 19.2 / 25.6 mm with H = 8.8 mm.  W = 19.2 mm is beyond the
    # W <= 12.8 mm range the b/W fit is fitted on, so the pair below measures the
    # dx correction where that fit EXTRAPOLATES, at ~2x less cost than the same
    # pair at W = 25.6 mm.  Off by default: a bare run keeps its previous grid.
    if include_stage2:
        for closure in CLOSURES:
            for h in (4.0, 8.8):
                add(closure, 19.2, h, DX_FINE_MM)

    # ---- STAGE 3 (opt-in: --stage3-widest-refinement): the mesh correction at
    # the WIDEST width.  The dx 0.4 -> 0.2 mm correction is MEASURED today at
    # W = 6.4 / 9.6 / 12.8 / 19.2 mm only, and it is width dependent: -0.9409 /
    # -0.7627 / -0.6567 / -0.6121 rad/m for the open closure and -0.0661 /
    # -0.2818 / -0.4054 / -0.5068 rad/m for pec_box.  W = 16.0 and 25.6 mm carry
    # dx = 0.4 mm only, so at the widest box that correction is EXTRAPOLATED,
    # and it is the largest remaining systematic in the mesh analysis: its
    # spread across the four measurable widths (0.3287 rad/m open, 0.4407 rad/m
    # pec_box) exceeds the 0.250827919 rad/m route separation the study is trying
    # to resolve.  One refined case per closure at W = 25.6 / H = 4.0 mm removes
    # that extrapolation, and it is the cheapest width that removes it: the
    # coarse dx = 0.4 mm endpoint already exists, so only the two 0.2 mm halves
    # are new.  Independent of --stage2-second-width; a bare run is unchanged.
    if include_stage3:
        for closure in CLOSURES:
            add(closure, 25.6, 4.0, DX_FINE_MM)

    seen, out = set(), []
    for spec in specs:
        key = case_key(spec)
        if key in seen:
            continue
        seen.add(key)
        out.append(spec)
    return out


def select_specs(args):
    specs = build_case_specs(
        include_stage2=getattr(args, "stage2_second_width", False),
        include_stage3=getattr(args, "stage3_widest_refinement", False))
    if args.only:
        specs = [s for s in specs if any(pat in case_key(s) for pat in args.only)]
    if args.max_cases is not None:
        specs = specs[:args.max_cases]
    return specs


# ---------------------------------------------------------------------------
# geometry: mesh + boundary predicates only (NO assembly, NO eigensolve), so
# the dry run is cheap and the prediction is honest
# ---------------------------------------------------------------------------
def build_geometry(spec, uniform_eps=None):
    """Mesh + boundary predicates (+ eps callable).  No assembly, no eigensolve.

    ``uniform_eps`` is the exact-case calibration hook (see
    ``calibrate_exact.py``): when it is a float, the SAME mesh and the SAME
    boundary predicates are built but the permittivity is uniform everywhere,
    so the discrete problem has a known analytic answer and any deviation from
    it is solver error with nothing else to blame.  ``None`` (the default)
    keeps the physical two-layer fill, so every real case is unchanged.
    """
    dx = spec["dx_mm"] * 1e-3
    ny = int(round(spec["box_w_mm"] * 1e-3 / dx))
    nz = int(round(spec["box_h_mm"] * 1e-3 / dx))
    ny_strip = int(round(spec["strip_w_mm"] * 1e-3 / dx))
    nz_sub = int(round(spec["sub_h_mm"] * 1e-3 / dx))

    if ny < 4 or nz < 3:
        raise ValueError("box too small for dx: ny=%d nz=%d" % (ny, nz))
    if ny_strip < 1 or ny_strip >= ny:
        raise ValueError("strip does not fit: ny_strip=%d ny=%d" % (ny_strip, ny))
    if nz_sub < 1 or nz_sub >= nz:
        raise ValueError("substrate must leave at least one air cell: "
                         "nz_sub=%d nz=%d" % (nz_sub, nz))

    ly = ny * dx
    lz = nz * dx
    hs = nz_sub * dx                       # mesh-aligned substrate height
    ws = ny_strip * dx                     # mesh-aligned strip width
    ny_clear = (ny - ny_strip) // 2        # strip centred in x
    y0 = ny_clear * dx
    y1 = y0 + ws

    mesh = mode2d.box_mesh(ly, lz, ny, nz)
    nodes = np.asarray(mesh.nodes, dtype=float)

    # PREDICATES, one per conductor surface: a callable p -> bool node mask.
    # ``mode2d.pec_edge_mask`` (emfit/mode2d.py:588) calls each predicate on the
    # node array and calls an edge PEC only when BOTH endpoints lie on the SAME
    # predicate -- the union of the masks would wrongly delete the E_y DOFs of
    # the parallel-plate section.  So the surfaces must stay separate here.
    preds = {
        "ground": lambda p: np.asarray(p)[:, 1] <= GEOM_TOL,
        "strip": lambda p: ((np.abs(np.asarray(p)[:, 1] - hs) <= GEOM_TOL)
                            & (np.asarray(p)[:, 0] >= y0 - GEOM_TOL)
                            & (np.asarray(p)[:, 0] <= y1 + GEOM_TOL)),
        "ymin": lambda p: np.asarray(p)[:, 0] <= GEOM_TOL,
        "ymax": lambda p: np.asarray(p)[:, 0] >= ly - GEOM_TOL,
        "top": lambda p: np.asarray(p)[:, 1] >= lz - GEOM_TOL,
    }
    order = {"open": ("ground", "strip"),
             "pec_box": ("ground", "strip", "ymin", "ymax", "top")}[spec["closure"]]
    boundaries = tuple(preds[name] for name in order)

    eps_r = float(spec["eps_r"])

    if uniform_eps is None:
        def eps_fun(p):
            """eps_r below z = hs, air above (sampled at the triangle centroids)."""
            p = np.asarray(p, dtype=float)
            return np.where(p[:, 1] <= hs + GEOM_TOL, eps_r, 1.0)
    else:
        eps_u = float(uniform_eps)

        def eps_fun(p):
            """calibration: the same permittivity on BOTH sides of z = hs."""
            p = np.asarray(p, dtype=float)
            return np.full(p.shape[0], eps_u)

    return {
        "mesh": mesh, "nodes": nodes, "boundaries": boundaries,
        "eps_fun": eps_fun, "preds": preds, "order": order,
        "uniform_eps": None if uniform_eps is None else float(uniform_eps),
        "ly": ly, "lz": lz, "hs": hs, "ws": ws, "y0": y0, "y1": y1,
        "ny": ny, "nz": nz, "ny_strip": ny_strip, "nz_sub": nz_sub,
    }


def predict(spec):
    """n_dof / RAM / wall estimates from the mesh alone.

    ``n_dof = free edges + free nodes`` (the mixed formulation has one edge DOF
    per non-PEC edge plus one nodal DOF per non-PEC node); both counts come from
    the mesh and the PEC masks only, so this costs no assembly and no eigensolve.
    Verified exact against both banked smoke cases (1283 open / 1180 pec_box).
    """
    geo = build_geometry(spec, uniform_eps=spec.get("uniform_eps"))
    mesh = geo["mesh"]
    # the two masks come from the library itself, deliberately NOT derived from
    # one another (see ``pec_node_mask``: a node is PEC if on ANY surface, an
    # edge only if both endpoints are on the SAME surface)
    mask = mode2d.pec_edge_mask(mesh, geo["boundaries"])
    n_pec_e = int(np.count_nonzero(mask))
    n_pec_n = int(np.count_nonzero(mode2d.pec_node_mask(mesh, geo["boundaries"])))

    n_edges = int(mesh.n_edges)
    n_nodes = int(mesh.n_nodes)
    n_dof = (n_edges - n_pec_e) + (n_nodes - n_pec_n)
    ram_bytes = (n_dof ** 2) * ELEM_BYTES * DENSE_MATS
    wall_s = T_ANCHOR_S * (n_dof / float(T_ANCHOR_DOF)) ** 3
    return {
        "geo": geo,
        "n_edges": n_edges, "n_nodes": n_nodes,
        "n_pec_edges": n_pec_e, "n_pec_nodes": n_pec_n,
        "n_dof_est": n_dof,
        "ram_gb": ram_bytes / float(2 ** 30),
        "wall_s_est": wall_s,
        "n_cells": geo["ny"] * geo["nz"],
    }


# ---------------------------------------------------------------------------
# one case
# ---------------------------------------------------------------------------
def curl_abs(mode):
    """|curl_ratio|; mode2d reports the ratio as a 1-tuple of a signed value."""
    cr = getattr(mode, "curl_ratio", None)
    if cr is None:
        return float("nan")
    try:
        return float(abs(np.atleast_1d(np.asarray(cr, dtype=float))[0]))
    except Exception:
        return float("nan")


def energy_split(spec, geo, mode, eps_sub=None, eps_air=None):
    """Energy fractions in the four (material x strip) regions, and the
    energy-weighted permittivity they imply.

    qf_R = v_R^T m_eps v_R / (v^T m_eps v) with v = mode.e_t (e^T B e = 1, zero
    on PEC), regions assigned by EDGE MIDPOINT:
        sub_in   z <= hs  and  y0 <= x <= y1   (under the strip)
        sub_out  z <= hs  outside the strip
        air_in   z  > hs  and  y0 <= x <= y1   (fringing above the strip)
        air_out  z  > hs  outside the strip
    eps_weighted = eps_r*(sub_in+sub_out) + 1*(air_in+air_out); the modal
    eps_eff sits BELOW it by the fraction of energy that lives in air.
    """
    mesh = geo["mesh"]
    edges = np.asarray(mesh.edges)
    nodes = geo["nodes"]
    mid = 0.5 * (nodes[edges[:, 0]] + nodes[edges[:, 1]])
    sub = mid[:, 1] <= geo["hs"] + GEOM_TOL
    inx = (mid[:, 0] >= geo["y0"] - GEOM_TOL) & (mid[:, 0] <= geo["y1"] + GEOM_TOL)

    v = np.asarray(mode.e_t, dtype=complex).reshape(-1)
    _m1, m_eps, _c, _kzz, _mzz = mode2d.assemble_mixed(
        mesh, eps_r=geo["eps_fun"], mu_r=1.0)
    if v.size != m_eps.shape[0]:
        raise ValueError("e_t has %d entries but m_eps is %dx%d"
                         % (v.size, m_eps.shape[0], m_eps.shape[1]))

    total = np.conj(v) @ (m_eps @ v)
    if total == 0:
        raise ValueError("v^T m_eps v == 0")

    split = {}
    for name, mask in (("sub_in", sub & inx), ("sub_out", sub & ~inx),
                       ("air_in", ~sub & inx), ("air_out", ~sub & ~inx)):
        q = np.conj(v) @ (m_eps @ (v * mask.astype(float)))
        split[name] = float(np.real(q / total))

    # weighting permittivity per region; the defaults reproduce the physical
    # two-layer fill, and the calibration passes eps_sub = eps_air so that a
    # uniform fill gives eps_weighted = eps_u identically (any residual gap
    # there is then pure solver error, by construction)
    eps_r = float(spec["eps_r"]) if eps_sub is None else float(eps_sub)
    eps_a = 1.0 if eps_air is None else float(eps_air)
    split["eps_weighted"] = (eps_r * (split["sub_in"] + split["sub_out"])
                             + eps_a * (split["air_in"] + split["air_out"]))
    return split


def run_case(spec):
    """Solve one case.  Returns (result, wall_s, split_note)."""
    eps_u = spec.get("uniform_eps")            # calibration hook; None = physical
    geo = build_geometry(spec, uniform_eps=eps_u)
    mesh = geo["mesh"]
    k0 = 2.0 * math.pi * spec["f_ghz"] * 1e9 / C0
    guard = bool(spec.get("guard", True))

    t0 = time.time()
    mode = mode2d.solve_modes_mixed(
        mesh, k0, sigma=1.0,
        eps_r=geo["eps_fun"], mu_r=1.0,
        boundaries=geo["boundaries"], k=8, dense=None, guard=guard)
    wall_s = time.time() - t0

    candidates = getattr(mode, "candidates", None)
    result = {
        "beta": float(mode.beta),
        "beta_sq": float(mode.beta_sq),
        "eps_eff": float(mode.eps_eff),
        "residual": float(mode.residual),
        "k0": k0,
        "chosen": int(getattr(mode, "chosen", -1) or 0),
        "n_candidates": int(len(candidates)) if candidates is not None else 0,
        "curl_abs": curl_abs(mode),
        "n_dof": int(mode.n_dof),
        "n_pec": int(mode.n_pec),
        "n_edges": int(mesh.n_edges),
        "n_nodes": int(mesh.n_nodes),
        "ny": geo["ny"], "nz": geo["nz"],
        "hs_m": geo["hs"], "ws_m": geo["ws"], "y0_m": geo["y0"],
        "eps_weighted": float("nan"), "gap_rel": float("nan"),
    }

    split_note = ""
    try:                                        # never lose the solve over this
        split = energy_split(spec, geo, mode, eps_sub=eps_u, eps_air=eps_u)
        result.update(split)
        result["gap_rel"] = result["eps_eff"] / split["eps_weighted"] - 1.0
    except Exception as exc:
        split_note = "energy split failed: %s: %s" % (type(exc).__name__,
                                                      truncate(exc, 200))
    return result, wall_s, split_note


def truncate(text, limit=300):
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[:limit] + " ...[truncated]"


def rss_mb_highwater():
    """Peak RSS of this process in MB (Linux: ru_maxrss is KiB).  HIGH-WATER
    MARK: it never decreases, so for every case after the largest one it is an
    upper label, not a per-case measurement."""
    return float(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss) / 1024.0


# ---------------------------------------------------------------------------
# records: atomic write, resume
# ---------------------------------------------------------------------------
def case_path(cases_dir, spec):
    return os.path.join(cases_dir, case_key(spec) + ".json")


def write_json_atomic(path, payload):
    tmp = "%s.tmp.%d" % (path, os.getpid())
    with open(tmp, "w") as fh:
        json.dump(payload, fh, indent=1, sort_keys=True)
        fh.write("\n")
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


def load_record(path):
    try:
        with open(path) as fh:
            return json.load(fh)
    except Exception:
        return None


def resume_verdict(path, spec, max_gb, retry_errors):
    """('skip' | 'run', reason, record_or_None)."""
    rec = load_record(path)
    if not isinstance(rec, dict):
        return "run", "no record", None
    if rec.get("spec_hash") != spec_hash(spec):
        return "run", "spec changed", rec
    status = rec.get("status")
    if status == "ok":
        return "skip", "done", rec
    if status == "skipped_budget":
        gb = float(rec.get("predicted_gb", 0.0))
        if gb > max_gb:
            return "skip", "over budget (%.2f GB > %.2f GB)" % (gb, max_gb), rec
        return "run", "budget raised", rec
    if status == "error":
        return ("run", "retry error", rec) if retry_errors else ("skip", "error", rec)
    return "run", "unknown status", rec


# ---------------------------------------------------------------------------
# tables (rewritten after every case)
# ---------------------------------------------------------------------------
CSV_COLUMNS = [
    "key", "status", "closure", "box_w_mm", "box_h_mm", "dx_mm", "f_ghz",
    "n_dof", "n_pec", "beta", "eps_eff", "residual", "curl_abs",
    "qf_sub_in", "qf_sub_out", "qf_air_in", "qf_air_out",
    "eps_weighted", "gap_rel", "wall_s", "rss_mb_highwater", "note",
]

RESULT_FIELDS = ("n_dof", "n_pec", "beta", "eps_eff", "residual", "curl_abs",
                 "qf_sub_in", "qf_sub_out", "qf_air_in", "qf_air_out",
                 "eps_weighted", "gap_rel")


def load_records(cases_dir):
    recs = {}
    if not os.path.isdir(cases_dir):
        return recs
    for name in sorted(os.listdir(cases_dir)):
        if not name.endswith(".json"):
            continue
        rec = load_record(os.path.join(cases_dir, name))
        if isinstance(rec, dict):
            recs[name[:-5]] = rec
        else:
            say("WARN unreadable case record %s -- ignored (that case will be redone)"
                % name)
    return recs


def flatten(key, rec):
    spec = rec.get("spec") or {}
    res = rec.get("result") or {}
    row = {
        "key": key, "status": rec.get("status", "?"),
        "closure": spec.get("closure", "?"),
        "box_w_mm": spec.get("box_w_mm", float("nan")),
        "box_h_mm": spec.get("box_h_mm", float("nan")),
        "dx_mm": spec.get("dx_mm", float("nan")),
        "f_ghz": spec.get("f_ghz", float("nan")),
        "wall_s": rec.get("wall_s", float("nan")),
        "rss_mb_highwater": rec.get("rss_mb_highwater", float("nan")),
        "note": truncate(rec.get("note", ""), 120),
    }
    for name in RESULT_FIELDS:
        row[name] = res.get(name, float("nan"))
    return row


def fmt(x, spec="%.6f"):
    if x is None:
        return "-"
    try:
        f = float(x)
    except (TypeError, ValueError):
        return str(x)
    if not np.isfinite(f):
        return "-"
    return spec % f


def write_tables(out_dir, all_specs):
    """Rewrite table.csv and table.md from every record on disk.  Returns
    (n_records, n_ok)."""
    cases_dir = os.path.join(out_dir, "cases")
    recs = load_records(cases_dir)
    rows = [flatten(key, rec) for key, rec in sorted(recs.items())]
    os.makedirs(out_dir, exist_ok=True)

    # ---- csv
    csv_path = os.path.join(out_dir, "table.csv")
    tmp = csv_path + ".tmp"
    with open(tmp, "w") as fh:
        fh.write(",".join(CSV_COLUMNS) + "\n")
        for row in rows:
            fh.write(",".join(str(row.get(c, "")) for c in CSV_COLUMNS) + "\n")
    os.replace(tmp, csv_path)

    n_ok = sum(1 for r in rows if r["status"] == "ok")
    n_err = sum(1 for r in rows if r["status"] == "error")
    n_bud = sum(1 for r in rows if r["status"] == "skipped_budget")

    # ---- markdown
    md = ["# mode2d box-mode convergence -- two-axis study", ""]
    md.append("generated: %s UTC by tools/host/mode_convergence/run_mode_convergence.py"
              % time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    md.append("")
    md.append("planned cases: %d   on disk: %d   ok: %d   error: %d   "
              "skipped(budget): %d" % (len(all_specs), len(rows), n_ok, n_err, n_bud))
    md.append("")
    md.append("fixed physics: eps_r = %g, substrate = %g mm, strip = %g mm, f = %g GHz"
              % (EPS_R, SUB_H_MM, STRIP_W_MM, F_GHZ))
    md.append("")
    md.append("case key: `<closure>__W<box width>mm_H<box height>mm_dx<cell>mm`")
    md.append("")
    md.append("## all cases")
    md.append("")
    md.append("| key | status | n_dof | n_pec | beta [rad/m] | eps_eff | resid | "
              "\\|curl\\| | qf sub_in/sub_out/air_in/air_out | eps_w | gap % | "
              "wall s | peak RSS MB |")
    md.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for row in rows:
        qf = "%s / %s / %s / %s" % (fmt(row["qf_sub_in"], "%.4f"), fmt(row["qf_sub_out"], "%.4f"),
                                    fmt(row["qf_air_in"], "%.4f"), fmt(row["qf_air_out"], "%.4f"))
        gap = "-" if not np.isfinite(row["gap_rel"]) else "%+.1f" % (100.0 * row["gap_rel"])
        md.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |"
                  % (row["key"], row["status"], fmt(row["n_dof"], "%d"), fmt(row["n_pec"], "%d"),
                     fmt(row["beta"], "%.6f"), fmt(row["eps_eff"], "%.6f"),
                     fmt(row["residual"], "%.2e"), fmt(row["curl_abs"], "%.2f"),
                     qf, fmt(row["eps_weighted"], "%.4f"), gap,
                     fmt(row["wall_s"], "%.1f"), fmt(row["rss_mb_highwater"], "%.0f")))
    md.append("")
    md.append("`beta` in rad/m.  `resid` is the relative residual of the chosen "
              "candidate.  `qf` are the four region energy fractions "
              "(substrate/air x under/outside the strip) and `eps_w` is the "
              "energy-weighted permittivity they imply; `gap %` = eps_eff/eps_w - 1, "
              "i.e. how far the modal eps_eff sits below eps_w because part of the "
              "energy sits in air.")
    md.append("")
    md.append("`peak RSS MB` is ru_maxrss of the driving process: a HIGH-WATER MARK, "
              "monotonically non-decreasing, so it over-states every case after the "
              "largest one seen so far.  `n_dof` is the value the solver itself "
              "reports, never a count derived here.")
    md.append("")

    md.append("## convergence")
    md.append("")
    md.append("Points on each axis are equally spaced (W: 3.2 mm, H: 1.6 mm, dx: a "
              "factor 2), so the last three also give an Aitken extrapolation of "
              "the limit and a ratio of successive changes.")
    md.append("")
    for closure in CLOSURES:
        md.append("### closure = `%s`" % closure)
        md.append("")
        md.extend(axis_block(rows, closure, 0.4, "box_w_mm", "box_h_mm", 4.0,
                             "box width W [mm]", "(H = 4.0 mm, dx = 0.4 mm)"))
        md.append("")
        md.extend(axis_block(rows, closure, 0.4, "box_h_mm", "box_w_mm", 12.8,
                             "box height H [mm]", "(W = 12.8 mm, dx = 0.4 mm)"))
        md.append("")
        md.extend(dx_block(rows, closure))
        md.append("")

    md_path = os.path.join(out_dir, "table.md")
    tmp = md_path + ".tmp"
    with open(tmp, "w") as fh:
        fh.write("\n".join(md) + "\n")
    os.replace(tmp, md_path)
    return len(rows), n_ok


def _axis_points(rows, closure, dx_mm, axis, fixed_name, fixed_value):
    pts = [r for r in rows
           if r["status"] == "ok" and r["closure"] == closure
           and np.isfinite(r["dx_mm"]) and abs(r["dx_mm"] - dx_mm) < 1e-12
           and abs(r[fixed_name] - fixed_value) < 1e-12]
    pts.sort(key=lambda r: r[axis])
    return pts


def axis_block(rows, closure, dx_mm, axis, fixed_name, fixed_value, label, qualifier):
    pts = _axis_points(rows, closure, dx_mm, axis, fixed_name, fixed_value)
    out = ["**%s** %s" % (label, qualifier), ""]
    if not pts:
        out.append("no completed case yet.")
        return out
    out.append("| %s | n_dof | beta [rad/m] | d beta / beta | eps_eff | "
               "d eps_eff / eps_eff |" % axis.replace("_", " "))
    out.append("|---|---|---|---|---|---|")
    deltas_b, deltas_e, prev = [], [], None
    for r in pts:
        if prev is None:
            db = de = "-"
        else:
            rb = (r["beta"] - prev["beta"]) / prev["beta"]
            re = (r["eps_eff"] - prev["eps_eff"]) / prev["eps_eff"]
            deltas_b.append(rb)
            deltas_e.append(re)
            db, de = "%+.2e" % rb, "%+.2e" % re
        out.append("| %.1f | %s | %s | %s | %s | %s |"
                   % (r[axis], fmt(r["n_dof"], "%d"), fmt(r["beta"], "%.6f"), db,
                      fmt(r["eps_eff"], "%.6f"), de))
        prev = r
    out.append("")
    out.append(_verdict(pts, deltas_b, deltas_e, axis))
    return out


def _verdict(pts, deltas_b, deltas_e, axis):
    if len(pts) < 3:
        return "%d point(s) completed: not enough for a limit estimate." % len(pts)
    b = [r["beta"] for r in pts]
    e = [r["eps_eff"] for r in pts]
    bits = []
    # Aitken: x_inf = x_n - x_n * d_n^2 / (d_n - d_{n-1}), d on relative changes
    for name, xs, ds in (("beta", b, deltas_b), ("eps_eff", e, deltas_e)):
        d2, d3 = ds[-2], ds[-1]
        if d2 == 0 or (d3 - d2) == 0:
            bits.append("%s limit: no estimate" % name)
            continue
        limit = xs[-1] - xs[-1] * d3 * d3 / (d3 - d2)
        bits.append("%s limit ~ %.6f (last point %.6f, Aitken)" % (name, limit, xs[-1]))
    trend = ""
    if len(deltas_b) >= 2 and deltas_b[-2] != 0 and deltas_b[-1] != 0:
        ratio = abs(deltas_b[-1]) / abs(deltas_b[-2])
        if ratio < 1.0 and deltas_b[-1] * deltas_b[-2] > 0:
            trend = "successive |d beta| ratio = %.2f (monotone, shrinking)" % ratio
        else:
            trend = ("successive |d beta| ratio = %.2f (NOT shrinking monotonically "
                     "-- not converged in this axis)" % ratio)
    return "last %s |d beta/beta| = %.2e; %s; %s" % (
        axis.replace("_", " "), abs(deltas_b[-1]), trend, "; ".join(bits))


def dx_block(rows, closure):
    out = ["**mesh refinement dx [mm]** (W = 12.8 mm, H = 4.0 mm)", ""]
    pts = [r for r in rows
           if r["status"] == "ok" and r["closure"] == closure
           and abs(r["box_w_mm"] - 12.8) < 1e-12 and abs(r["box_h_mm"] - 4.0) < 1e-12]
    pts.sort(key=lambda r: -r["dx_mm"])
    if not pts:
        out.append("no completed case yet.")
        return out
    out.append("| dx [mm] | n_dof | beta [rad/m] | d beta / beta | eps_eff | "
               "d eps_eff / eps_eff |")
    out.append("|---|---|---|---|---|---|")
    prev = None
    for r in pts:
        if prev is None:
            db = de = "-"
        else:
            db = "%+.2e" % ((r["beta"] - prev["beta"]) / prev["beta"])
            de = "%+.2e" % ((r["eps_eff"] - prev["eps_eff"]) / prev["eps_eff"])
        out.append("| %.1f | %s | %s | %s | %s | %s |"
                   % (r["dx_mm"], fmt(r["n_dof"], "%d"), fmt(r["beta"], "%.6f"), db,
                      fmt(r["eps_eff"], "%.6f"), de))
        prev = r
    out.append("")
    if len(pts) < 2:
        out.append("only one cell size completed: no refinement comparison yet.")
    else:
        d = (pts[-1]["beta"] - pts[0]["beta"]) / pts[0]["beta"]
        out.append("beta moves by %+.2e going dx %g -> %g mm."
                   % (d, pts[0]["dx_mm"], pts[-1]["dx_mm"]))
        if len(pts) == 2:
            out.append("An observed order needs THREE cell sizes (p = log2(d1/d2)); "
                       "with two, only this difference is meaningful, so no order "
                       "is claimed.")
    return out


# ---------------------------------------------------------------------------
# dry run
# ---------------------------------------------------------------------------
def dry_run(specs, max_gb):
    say("DRY RUN -- meshes + PEC masks only; no assembly, no eigensolve, nothing written")
    say("dense solver forced for every case: mode2d._MIXED_DENSE_MAX = %d "
        "(monkeypatched from the driver)" % DENSE_MAX_APPLIED)
    say("cost model: wall = %.2f s * (n_dof/%d)^3 ; RAM = n_dof^2 * %d * %d bytes"
        % (T_ANCHOR_S, T_ANCHOR_DOF, ELEM_BYTES, DENSE_MATS))
    say("budget: --max-gb %.2f" % max_gb)
    say("")
    head = ("%-49s %-8s %6s %6s %7s %7s %7s %8s %9s %9s  %s"
            % ("case", "closure", "W[mm]", "H[mm]", "dx[mm]", "cells",
               "n_edges", "n_dof~", "RAM[GB]", "wall[s]", "budget"))
    say(head)
    say("-" * len(head))
    total_s = 0.0
    worst = 0.0
    max_ram = 0.0
    over = []
    failed = []
    for spec in specs:
        try:
            pred = predict(spec)
        except Exception as exc:
            failed.append(case_key(spec))
            say("%-49s %s" % (case_key(spec), "PREDICT FAILED %s: %s"
                              % (type(exc).__name__, truncate(exc, 160))))
            continue
        gb, t = pred["ram_gb"], pred["wall_s_est"]
        max_ram = max(max_ram, gb)
        verdict = "ok"
        if gb > max_gb:
            verdict = "OVER BUDGET -> skipped"
            over.append((case_key(spec), gb, t))
        else:
            total_s += t
            worst = max(worst, t)
        say("%-49s %-8s %6.1f %6.1f %7.4f %7d %7d %8d %9.2f %9.1f  %s"
            % (case_key(spec), spec["closure"], spec["box_w_mm"], spec["box_h_mm"],
               spec["dx_mm"], pred["n_cells"], pred["n_edges"], pred["n_dof_est"],
               gb, t, verdict))
    say("-" * len(head))
    say("cases: %d   within budget: %d   over budget: %d   predict-failed: %d"
        % (len(specs), len(specs) - len(over) - len(failed), len(over), len(failed)))
    say("predicted wall for the cases within budget: %.1f s (%.1f min); "
        "largest single case %.1f s" % (total_s, total_s / 60.0, worst))
    say("largest predicted peak RAM on the grid: %.2f GB (budget %.2f GB)"
        % (max_ram, max_gb))
    if over:
        say("")
        say("REFUSED -- predicted peak RAM above --max-gb.  These are recorded as")
        say("status=skipped_budget and the run continues on the rest; raise --max-gb")
        say("on a machine with the memory to include them:")
        for key, gb, t in over:
            say("  %-38s %8.2f GB  %8.1f s" % (key, gb, t))
    return 0


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def resume_plan(specs, cases_dir, max_gb, retry_errors):
    """(n_settled, [specs still to run]) -- the resume predicate, once."""
    plan = []
    n_skip = 0
    for spec in specs:
        verdict, _reason, _rec = resume_verdict(case_path(cases_dir, spec), spec,
                                                max_gb, retry_errors)
        if verdict == "skip":
            n_skip += 1
            continue
        plan.append(spec)
    return n_skip, plan


def parse_args(argv):
    ap = argparse.ArgumentParser(
        description="Two-axis convergence harness for emfit.mode2d.solve_modes_mixed "
                    "(resumable, one atomic JSON per case).",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true",
                    help="print the case table with n_dof/RAM/wall predictions and exit; "
                         "builds meshes only (no assembly, no eigensolve, no writes)")
    ap.add_argument("--only", action="append", metavar="SUBSTR", default=None,
                    help="run only cases whose key contains SUBSTR (repeatable)")
    ap.add_argument("--plan", action="store_true",
                    help="print the resume plan (settled / pending case keys) and exit; "
                         "read-only: no mesh, no eigensolve, no writes")
    ap.add_argument("--max-cases", type=int, default=None, metavar="N",
                    help="stop after N selected cases")
    ap.add_argument("--jobs", type=int, default=1, metavar="N",
                    help="workers; only 1 is supported (LAPACK already threads the "
                         "dense eigensolve and the RAM model assumes one case at a time)")
    ap.add_argument("--max-gb", type=float, default=DEFAULT_MAX_GB, metavar="GB",
                    help="predicted-peak-RAM budget per case (default %g); a case above "
                         "it is recorded as skipped_budget and the run continues"
                         % DEFAULT_MAX_GB)
    ap.add_argument("--out", default=os.path.join(HERE, "out"), metavar="DIR",
                    help="output directory (default <script>/out)")
    ap.add_argument("--retry-errors", action="store_true",
                    help="re-run cases whose record has status=error (default: skip them)")
    ap.add_argument("--stage2-second-width", action="store_true",
                    help="also emit the STAGE 2 pair -- W = 19.2 mm at H = 4.0 and "
                         "8.8 mm, dx = 0.2 mm, both closures (4 extra cases).  OFF by "
                         "default: without it the grid and its cost are unchanged")
    ap.add_argument("--stage3-widest-refinement", action="store_true",
                    help="also emit the STAGE 3 pair -- W = 25.6 mm, H = 4.0 mm, "
                         "dx = 0.2 mm, both closures (2 extra cases): the dx "
                         "0.4 -> 0.2 mm correction measured at the widest width, "
                         "where it is otherwise extrapolated.  OFF by default and "
                         "independent of --stage2-second-width")
    return ap.parse_args(argv)


def main(argv=None):
    args = parse_args(sys.argv[1:] if argv is None else argv)

    if args.jobs != 1:
        say("REFUSED: --jobs %d.  Only --jobs 1 is supported: LAPACK already "
            "threads the dense eigensolve, and the RAM model "
            "(n_dof^2 * %d * %d bytes per case) assumes one case at a time."
            % (args.jobs, ELEM_BYTES, DENSE_MATS))
        return 2

    specs = select_specs(args)
    if not specs:
        say("REFUSED: no case matches --only %r / --max-cases %r"
            % (args.only, args.max_cases))
        return 2

    if args.dry_run:
        return dry_run(specs, args.max_gb)

    out_dir = os.path.abspath(args.out)
    cases_dir = os.path.join(out_dir, "cases")
    if not args.plan:
        os.makedirs(cases_dir, exist_ok=True)

    say("repo      : %s" % REPO)
    say("out       : %s" % out_dir)
    say("selected  : %d case(s)" % len(specs))
    say("dense cap : mode2d._MIXED_DENSE_MAX = %d (monkeypatched from this driver; "
        "emfit/ is not edited)" % DENSE_MAX_APPLIED)
    say("budget    : --max-gb %.2f  (peak RAM model n_dof^2*%d*%d bytes)"
        % (args.max_gb, ELEM_BYTES, DENSE_MATS))
    say("resume    : skip status=ok with matching spec_hash; skip status=error "
        "unless --retry-errors; re-test skipped_budget against the current --max-gb")
    say("")

    # ---- plan: which cases still need work (same predicate the solve loop uses)
    n_skip, plan = resume_plan(specs, cases_dir, args.max_gb, args.retry_errors)

    if args.plan:
        # ---- read-only report: no mesh, no eigensolve, nothing written
        say("resume    : %d case(s) already settled, %d to run" % (n_skip, len(plan)))
        for spec in plan:
            say("pending   : %-38s %s" % (case_key(spec), spec_hash(spec)))
        say("plan only : --plan stops here; nothing was built, solved or written")
        return 0

    write_tables(out_dir, specs)

    say("resume    : %d case(s) already settled, %d to run" % (n_skip, len(plan)))
    if not plan:
        say("nothing to do; tables are up to date")
        return 0

    # ---- predictions for the whole plan, once (cheap, and the ETA needs them)
    preds = {}
    for spec in plan:
        try:
            preds[case_key(spec)] = predict(spec)
        except Exception:
            preds[case_key(spec)] = None

    t_start = time.time()
    n_error = 0
    for index, spec in enumerate(plan, 1):
        key = case_key(spec)
        prefix = "[%d/%d] %-38s" % (index, len(plan), key)
        pred = preds[key]
        stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

        # ---- prediction failed -> geometry never built, record and move on
        if pred is None:
            note = "geometry/prediction failed (see stderr from the dry run)"
            say("%s ERROR %s" % (prefix, note))
            write_json_atomic(case_path(cases_dir, spec), {
                "key": key, "spec": spec, "spec_hash": spec_hash(spec),
                "status": "error", "note": note, "timestamp": stamp})
            n_error += 1
            write_tables(out_dir, specs)
            continue

        # ---- budget gate (no eigensolve was issued to get here)
        if pred["ram_gb"] > args.max_gb:
            say("%s SKIP predicted peak %.2f GB > --max-gb %.2f"
                % (prefix, pred["ram_gb"], args.max_gb))
            write_json_atomic(case_path(cases_dir, spec), {
                "key": key, "spec": spec, "spec_hash": spec_hash(spec),
                "status": "skipped_budget",
                "predicted_gb": pred["ram_gb"],
                "predicted_wall_s": pred["wall_s_est"],
                "predicted_n_dof": pred["n_dof_est"],
                "note": "predicted peak RAM %.2f GB exceeds --max-gb %.2f"
                        % (pred["ram_gb"], args.max_gb),
                "timestamp": stamp})
            write_tables(out_dir, specs)
            continue

        # ---- solve
        try:
            result, wall_s, split_note = run_case(spec)
        except Exception as exc:
            note = "%s: %s" % (type(exc).__name__, truncate(exc))
            say("%s ERROR %s" % (prefix, note))
            write_json_atomic(case_path(cases_dir, spec), {
                "key": key, "spec": spec, "spec_hash": spec_hash(spec),
                "status": "error", "note": note, "timestamp": stamp})
            n_error += 1
            write_tables(out_dir, specs)
            continue

        rec = {
            "key": key, "spec": spec, "spec_hash": spec_hash(spec),
            "status": "ok", "result": result,
            "wall_s": wall_s,
            "predicted_n_dof": pred["n_dof_est"],
            "predicted_gb": pred["ram_gb"],
            "predicted_wall_s": pred["wall_s_est"],
            "rss_mb_highwater": rss_mb_highwater(),
            "mode2d_dense_max": DENSE_MAX_APPLIED,
            "note": split_note,
            "timestamp": stamp}
        write_json_atomic(case_path(cases_dir, spec), rec)
        n_records, _n_ok = write_tables(out_dir, specs)

        # ---- ETA from the pre-computed predictions of what is left
        eta_s = 0.0
        for spec_l in plan[index:]:
            pred_l = preds.get(case_key(spec_l))
            if pred_l is not None and pred_l["ram_gb"] <= args.max_gb:
                eta_s += pred_l["wall_s_est"]
        gap = result["gap_rel"]
        say("%s n_dof=%d beta=%.6f eps_eff=%.6f gap=%s wall=%.1fs rss<=%.0fMB "
            "eta=%.0fs records=%d"
            % (prefix, result["n_dof"], result["beta"], result["eps_eff"],
               ("%+.1f%%" % (100.0 * gap)) if np.isfinite(gap) else "n/a",
               wall_s, rec["rss_mb_highwater"], eta_s, n_records))

    elapsed = time.time() - t_start
    n_records, n_ok = write_tables(out_dir, specs)
    say("")
    say("DONE  elapsed=%.1fs  records=%d  ok=%d  errors=%d"
        % (elapsed, n_records, n_ok, n_error))
    say("      tables: %s" % os.path.join(out_dir, "table.csv"))
    say("              %s" % os.path.join(out_dir, "table.md"))
    return 1 if n_error else 0


if __name__ == "__main__":
    sys.exit(main())
