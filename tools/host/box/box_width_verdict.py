#!/usr/bin/env python3
"""box_width_verdict.py -- beta/k0 of a box3d dump at ANY PEC strip width.

The width-aware successor to temp/sheet-large/host_runs/box_verdict.py, which
hard-codes (ny, nk, iy_node) per dump and a single N_STRIP = 12.  Here the strip
width comes off the command line and the y geometry is DERIVED from it by the
SAME rule boxstudy._resolve uses, so the numbers this prints are the numbers the
run's own banner declares:

    ny       = 2*n_pml + n_strip + 2*n_clean          (studies.py:3115-3117)
    j0       = n_pml + n_clean                        first strip cell layer
    strip    = cells j0 .. j0+n_strip-1
    iy_node  = j0 + (n_strip - 1) // 2                centre y NODE

The (n_strip - 1) // 2 centre node is what boxstudy prints as ``iy_node``, and it
is defined for an EVEN width too (width 8 -> j0+3, i.e. the 4th of the 8 cells,
the same lower-middle convention studies' j_centre = j0 + n_strip//2 follows).
Because a single column is a choice and not a measurement, every run is ALSO
reduced over the whole strip (mean of the n_strip columns) and both numbers are
printed; the column value is the one comparable to the recorded +6074.86 ppm
reference, the strip-averaged one is the check that the choice did not matter.

Reduction (verbatim from box_verdict.py / portsolve3.py):
    V(x)    = -sum_{k < n_sub} Ez[station, iy_node, k] * cell
    beta    = portsolve3.solve_global(x, V, x[0], pi/cell, grid=400)
    beta/k0 -> TEM in a uniform medium demands exactly 1.0; ppm = (beta/k0-1)*1e6

The fit module imported is the TRACKED copy at tools/host/fit/portsolve3.py
(two-wave global least squares + golden-section refinement), never logs/.

Two diagnostics of box_verdict.py are carried over verbatim and printed on the
DIAG line, next to (never instead of) the RESULT line: alpha = -d/dx ln|V| by
OLS in Np/m, and beta_ph_ls = -median of portsolve3.local_slopes(half=6).  The
dump's own plane_f is checked against F0 in the gate: a dump written at another
tone would silently mis-scale every beta/k0, so it is refused instead.  The
SPREAD block works on TWO AXES, not one.  n_pml is not on the command line: it
is INFERRED from the dump's own y size by inverting the same relation,
n_pml = (ny - n_strip - 2*n_clean) / 2, and a dump for which that is not a
positive integer is refused with the usual [STOP] (exit 1, no RESULT line) -- so
a thick-PML dump can never be read as a width point by accident.  The SPREAD
block prints ONE LINE PER AXIS GROUP: strip widths are compared at one
(n_pml, n_clean) inside one medium, and clearances (n_clean, i.e. domain size)
at one (n_pml, n_strip) inside one medium -- each line says which axis it is on
and carries the geometry it held fixed.  Anything else is omitted with a
notice, since index-paired widths across two media or two geometries compare
nothing.

Usage
    python3 tools/host/box/box_width_verdict.py \\
        --run w8:8:temp/box_width/dump_box_base_w8.npz \\
        --run w16:16:temp/box_width/dump_box_base_w16.npz \\
        --run w24:24:temp/box_width/dump_box_base_w24.npz \\
        --out temp/box_width/verdict.txt

    A run is TAG:NSTRIP:PATH (a colon in PATH is fine: only the first two colons
    split).  Exit 0 when every dump passed the shape gate and was reduced, 1 when
    at least one dump was refused -- a refused dump prints NO RESULT line, so a
    number can never be quoted for a dump whose geometry was not confirmed.
"""

from __future__ import annotations

import argparse
import math
import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(_HERE), "fit"))
import portsolve3 as P                                            # noqa: E402

T_H = 1.6e-3                          # substrate thickness (fixed physical geometry)
CELL = 2.6666666666666667e-4          # REFERENCE resolution = T_H / 6 -- NOT an
                                      # assumption: the cell is read OFF the dump
                                      # (mesh_of), this is only the K=6 value
C0 = 299792458.0
F0 = 5.827786408327289e9              # trackA_energy.F0, the audit's own tone
K0 = 2.0 * math.pi * F0 / C0          # beta/k0 == 1.0 is the TEM closed form
N_SUB = 6                             # substrate cells -> gap k = 0..5
N_AIR = 27                            # air cells above the strip
N_PML = 6
N_CLEAN = 18                          # lateral clearance, HELD FIXED per width
WINDOW = (257, 393)                   # the operative window of box_verdict.py
WINDOW_M = (WINDOW[0] * CELL, WINDOW[1] * CELL)    # 0.0685333..0.1048 m
#   -- in METRES, despite the millimetre being the unit the operator types:
#   WINDOW_M * 1e3 = 68.5333333..104.8 mm, which is what --window-mm takes.
STATION_CELLS = (18, 423)   # boxstudy's registered span at n_sub 6; scales with n_sub
MEDIUM_TOL = 5e-2                     # beta/k0 spread that still counts as ONE
                                      # medium: a width trend moves it by ppm,
                                      # eps_r 4.4 puts it at 2.10 vs 1.00
NEED = ("plane_Ez", "plane_station_cells", "plane_station_x", "plane_f")


def geometry(n_strip, n_clean=N_CLEAN, n_pml=N_PML, n_sub=N_SUB, n_air=N_AIR,
             pec=False):
    """The y geometry of one strip width, by boxstudy._resolve's own rules.

    pec=True is the boxstudy --pec-walls geometry: the two lateral y-PMLs are
    REPLACED by perfect-electric walls, so the y relation has no 2*n_pml term
    (ny = n_strip + 2*n_clean) and the strip starts at j0 = n_clean.  ny on its
    own cannot tell this from a PML box -- ny=48 is BOTH this PEC box at
    n_clean=18 and the PML box at n_clean=12 -- so the caller must state it
    (--pec TAG); it is never inferred.
    """
    if pec:
        ny = n_strip + 2 * n_clean
        j0 = n_clean
    else:
        ny = 2 * n_pml + n_strip + 2 * n_clean
        j0 = n_pml + n_clean
    return dict(n_strip=n_strip, n_clean=n_clean, n_sub=n_sub, n_pml=n_pml,
                pec=pec,
                ny=ny, nz=n_sub + n_air, j0=j0, j1=j0 + n_strip,
                j_strip=(j0, j0 + n_strip - 1),
                iy_node=j0 + (n_strip - 1) // 2)


def load(path):
    with np.load(path) as z:
        missing = [k for k in NEED if k not in z.files]
        if missing:
            raise KeyError("%s: missing key(s) %s" % (path, missing))
        return dict(name=os.path.basename(path),
                    Ez=np.asarray(z["plane_Ez"]),
                    cells=np.asarray(z["plane_station_cells"]).astype(int),
                    x=np.asarray(z["plane_station_x"]).astype(float),
                    f=float(z["plane_f"]))


def mesh_of(d):
    """cell / n_sub / n_air read OFF THE DUMP, never assumed.

    The npz carries no cell / n_sub / geometry key.  What it carries is the SAME
    stations twice -- once as cell indices, once in metres -- so
    cell = d(plane_station_x)/d(plane_station_cells) = T.H/n_sub, and n_sub =
    T.H/cell must be whole.  Returns (dict, None) or (None, reason).
    """
    c, x = d["cells"], d["x"]
    if c.size < 2 or c.size != x.size:
        return None, ("station axis has %d cells and %d x values -- cell ="
                      " d(x)/d(cell) needs at least two of each"
                      % (c.size, x.size))
    if not np.all(np.diff(c) > 0):
        return None, "station cells are not strictly increasing"
    cell = float((x[-1] - x[0]) / (c[-1] - c[0]))
    if not cell > 0:
        return None, "station_x is not increasing in station_cells"
    b = float(x[0] - cell * c[0])
    resid = float(np.max(np.abs(x - (cell * c + b))))
    if resid > 1e-6 * cell:
        return None, ("station_x is not an affine function of station_cells"
                      " (residual %.3e m at cell %.6e m), so the mesh cannot"
                      " be read off the dump" % (resid, cell))
    nsub_f = T_H / cell
    n_sub = int(round(nsub_f))
    if n_sub < 1 or abs(nsub_f - n_sub) > 1e-6 * max(1.0, nsub_f):
        return None, ("station spacing %.10g m is T.H/%.6f, not T.H/K for a"
                      " whole K -- state the mesh with --n-sub K"
                      % (cell, nsub_f))
    nz = int(d["Ez"].shape[2])
    n_air = nz - n_sub
    if n_air < 1:
        return None, ("nz = %d leaves n_air = %d cells above a %d-cell"
                      " substrate -- not a box3d mesh" % (nz, n_air, n_sub))
    return dict(cell=cell, n_sub=n_sub, n_air=n_air, nz=nz, resid=resid,
                offset=b), None


def parse_window(args):
    """--window-mm (physical) beats --window (station cells) beats the default."""
    if args.window_mm is not None:
        lo, hi = (float(s) for s in args.window_mm.split(":"))
        return ("mm", lo * 1e-3, hi * 1e-3)
    if args.window is not None:
        lo, hi = (int(s) for s in args.window.split(":"))
        return ("cells", lo, hi)
    return ("default",)


def describe_window(spec):
    if spec[0] == "default":
        return "window = %d..%d stations" % WINDOW
    if spec[0] == "cells":
        return "window = %d..%d stations" % (spec[1], spec[2])
    return ("window = %.6f..%.6f mm = %d..%d stations at n_sub = %d (PHYSICAL,"
            " resolution-invariant)"
            % (spec[1] * 1e3, spec[2] * 1e3, int(round(spec[1] / CELL)),
               int(round(spec[2] / CELL)), N_SUB))


def resolve_window(spec, d, cell):
    """Window as station-CELL indices for THIS dump.

    'cells' is taken verbatim; 'default' and 'mm' are mapped through the dump's
    own station axis, so the window is PHYSICAL and K-invariant (n_sub 12 ->
    514..786).  At the reference resolution the default resolves to WINDOW
    exactly, so a K=6 report cannot move.
    """
    if spec[0] == "cells":
        return int(spec[1]), int(spec[2])
    if spec[0] == "default" and cell == CELL:
        return WINDOW
    lo_m, hi_m = (WINDOW_M if spec[0] == "default" else (spec[1], spec[2]))
    b = float(d["x"][0] - cell * d["cells"][0])

    def to_cell(xm):
        v = (xm - b) / cell
        r = round(v)
        return int(r) if abs(v - r) <= 1e-6 else int(math.floor(v + 0.5))

    return to_cell(lo_m), to_cell(hi_m)


def infer_n_pml(ny, n_strip, n_clean=N_CLEAN):
    """n_pml implied by a dump's own y size: ny = 2*n_pml + n_strip + 2*n_clean.

    Returns None unless the implied n_pml is a positive integer, i.e. unless the
    dump can be a box at SOME whole-cell PML thickness.  The inference is the
    inverse of the geometry() relation, so a dump built by boxstudy --n-pml N
    reads back as exactly N, and the default dumps read back as N_PML = 6.
    """
    rem = int(ny) - int(n_strip) - 2 * int(n_clean)
    if rem < 2 or rem % 2:
        return None
    return rem // 2


def infer_n_clean(ny, n_strip, n_pml):
    """n_clean implied by a dump's own y size at a GIVEN n_pml.

    The inverse of the same relation, ny = 2*n_pml + n_strip + 2*n_clean, so a
    clearance run (boxstudy --n-clean N) reads back as exactly N.  Returns None
    unless the implied clearance is a POSITIVE INTEGER: a dump whose y size is
    not of that shape is refused, never measured against an invented geometry.
    """
    rem = int(ny) - 2 * int(n_pml) - int(n_strip)
    if rem < 2 or rem % 2:
        return None
    n_clean = rem // 2
    return n_clean if n_clean > 0 else None


def _is_int(s):
    """True when s parses as an int -- the TAG:N:NPML:PATH discriminator."""
    try:
        int(s)
    except (TypeError, ValueError):
        return False
    return True


def medium_of(ratios):
    """Cluster beta/k0 into media; returns each row's medium key.

    Members within MEDIUM_TOL of the cluster's lowest ratio are ONE medium, and
    the key is that lowest ratio (so the SPREAD line names the medium it is
    talking about, e.g. beta/k0 = 1.006075 for vacuum, 2.100670 for the fill).
    """
    keys = [0.0] * len(ratios)
    base = None
    for i in sorted(range(len(ratios)), key=lambda j: ratios[j]):
        if base is None or ratios[i] / base - 1.0 >= MEDIUM_TOL:
            base = ratios[i]
        keys[i] = base
    return keys


def check(d, g, path):
    """Shape/key gate: empty list == the dump is the geometry it claims."""
    E, bad = d["Ez"], []
    if E.ndim != 3:
        return ["%s: plane_Ez is %dD, expected [station, iy, k]" % (path, E.ndim)]
    if E.shape[0] != d["cells"].size:
        bad.append("%s: plane_Ez station axis %d != station_cells %d"
                   % (path, E.shape[0], d["cells"].size))
    if E.shape[1] != g["ny"] + 1:
        bad.append("%s: plane_Ez y axis %d != ny+1 = %d (n_strip=%d, n_pml=%d,"
                   " n_clean=%d)"
                   % (path, E.shape[1], g["ny"] + 1, g["n_strip"], g["n_pml"],
                      g["n_clean"]))
    if E.shape[2] != g["nz"]:
        bad.append("%s: plane_Ez k axis %d != nz = %d"
                   % (path, E.shape[2], g["nz"]))
    lo_e = int(round(STATION_CELLS[0] * g["n_sub"] / float(N_SUB)))
    hi_e = int(round(STATION_CELLS[1] * g["n_sub"] / float(N_SUB)))
    if d["cells"].size and (d["cells"][0] != lo_e or d["cells"][-1] != hi_e):
        bad.append("%s: station cells %d..%d != %d..%d"
                   % (path, d["cells"][0], d["cells"][-1], lo_e, hi_e))
    if d["x"].size != d["cells"].size:
        bad.append("%s: station_x %d != station_cells %d"
                   % (path, d["x"].size, d["cells"].size))
    k0_dump = 2.0 * math.pi * d["f"] / C0
    if not abs(k0_dump / K0 - 1.0) < 1e-9:
        bad.append("%s: plane_f %.12g Hz -> k0(dump) %.10f rad/m != the"
                   " hard-coded K0 %.10f rad/m (f0 = %.12g Hz), rel %+.3e --"
                   " beta/k0 would be mis-scaled"
                   % (path, d["f"], k0_dump, K0, F0, k0_dump / K0 - 1.0))
    return bad


def alpha_of(x, v):
    """Old box_verdict.alpha_of verbatim: -d/dx ln|V| by OLS, same window."""
    lv = np.log(np.abs(v))
    M = np.column_stack([x - x.mean(), np.ones_like(x)])
    sol, *_ = np.linalg.lstsq(M, lv, rcond=None)
    return -float(sol[0])


def beta_ph_ls(x, ph, half=6):
    """Old box_verdict.beta_phase_pair's second element verbatim."""
    return -float(np.nanmedian(P.local_slopes(x, ph, half)))


def fit_row(d, g, window, cell=CELL):
    """beta at the centre column and over the whole strip, same window."""
    lo, hi = window
    idx = np.where((d["cells"] >= lo) & (d["cells"] <= hi))[0]
    if idx.size < 16:
        raise SystemExit("window %d..%d holds only %d stations" % (lo, hi, idx.size))
    x = d["x"][idx]
    E = d["Ez"][idx]
    v_col = -np.sum(E[:, g["iy_node"], :g["n_sub"]], axis=1) * cell
    v_avg = -np.mean(np.sum(E[:, g["j0"]:g["j0"] + g["n_strip"], :g["n_sub"]],
                            axis=2), axis=1) * cell
    out = {}
    for tag, v in (("col", v_col), ("avg", v_avg)):
        r = P.solve_global(x, v, float(x[0]), math.pi / cell, grid=400)
        ph = np.unwrap(np.angle(v))
        out[tag] = dict(beta=float(r["beta"]), n=int(r["n"]),
                        ratio=float(r["beta"]) / K0,
                        rms=math.sqrt(r["resid"] / r["n"]) / abs(r["A"]) * 100.0,
                        ba=abs(r["B"]) / abs(r["A"]),
                        phase=-float(np.median(np.diff(ph) / np.diff(x))),
                        alpha=alpha_of(x, v),
                        bphls=beta_ph_ls(x, ph),
                        amp=float(abs(r["A"])))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run", action="append", default=[],
                    metavar="TAG:N:PATH | TAG:N:NPML:PATH",
                    help="one dump: TAG, strip width in cells and npz path."
                         "  TAG:N:PATH keeps n_clean at --n-clean (18) and"
                         " INFERS n_pml from the dump's y size;"
                         " TAG:N:NPML:PATH states n_pml and DERIVES"
                         " n_clean = (ny - 2*n_pml - n_strip)/2 (refused unless"
                         " that is a positive integer)")
    ap.add_argument("--pec", action="append", default=[], metavar="TAG",
                    help="mark TAG as a PEC-sidewall run (boxstudy"
                         " --pec-walls): the lateral y-PMLs are replaced by"
                         " PEC walls, so the y relation is ny = n_strip +"
                         " 2*n_clean (NO 2*n_pml term) and the clearance is"
                         " --n-clean itself, never derived.  ny=48 is ALSO the"
                         " PML box at n_clean=12, which is exactly why the run"
                         " must be marked.  Such rows are kept OUT of every"
                         " SPREAD axis (not comparable to PML n_clean points).")
    ap.add_argument("--n-clean", type=int, default=N_CLEAN,
                    help="lateral clearance for the TAG:N:PATH form only, held"
                         " fixed for every width (18).  The TAG:N:NPML:PATH"
                         " form derives n_clean from the dump instead")
    ap.add_argument("--window", type=str, default=None,
                    help="station-cell window lo:hi, in THIS dump's own station"
                         " cells (default: the physical window %d:%d at n_sub 6,"
                         " i.e. 68.5333333:104.8 mm, which lands on 257:393 at"
                         " n_sub 6 and 514:786 at n_sub 12).  Station cells are"
                         " NOT resolution-invariant; prefer --window-mm"
                         % WINDOW)
    ap.add_argument("--window-mm", type=str, default=None, metavar="LO:HI",
                    help="window in PHYSICAL MILLIMETRES (e.g. 68.5333333:104.8,"
                         " the default; NOT metres -- 0.0685333:0.1048 means"
                         " 0.0685 mm and is refused as too narrow)."
                         " Resolution-invariant: the same physical window is"
                         " used at every n_sub.  Takes precedence over --window")
    ap.add_argument("--n-sub", type=int, default=None, metavar="K",
                    help="EXPECTED substrate cell count K.  K is READ OFF the"
                         " dump's own station axis (cell = d x / d station_cell ="
                         " T.H/K), so this flag is only a CROSS-CHECK: the run is"
                         " REFUSED when the axis implies a different K.  Nothing"
                         " is ever assumed to be K=6")
    ap.add_argument("--out", type=str, default=None,
                    help="also write the report here (e.g. temp/box_width/verdict.txt)")
    args = ap.parse_args(argv)
    pec_tags = set(args.pec or ())
    win_spec = parse_window(args)

    # Write to <out>.tmp and rename only on success, so a corrupt dump or a
    # crash mid-report can never destroy a previously good verdict file.
    fh = None
    tmp_out = None
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        tmp_out = args.out + ".tmp"
        fh = open(tmp_out, "w", encoding="utf-8")

    def out(s=""):
        print(s, flush=True)
        if fh is not None:
            fh.write(s + "\n")
            fh.flush()

    out("BOX3D STRIP-WIDTH SWEEP -- beta/k0 at fixed lateral clearance")
    out("cell = %.17g m, n_sub = %d, y geometry from ny = 2*n_pml + n_strip"
        " + 2*n_clean: TAG:N:PATH infers n_pml (n_clean = %d, held fixed),"
        " TAG:N:NPML:PATH states n_pml and derives n_clean"
        % (CELL, N_SUB, args.n_clean))
    out("k0 = %.10f rad/m  (f0 = %.12g Hz; beta/k0 = 1 is the TEM closed form"
        " for two ideal conductors in a uniform medium)" % (K0, F0))
    out(describe_window(win_spec) + "; ratio column = centre column V, avg ="
        " mean of all n_strip columns")
    out("")

    rc, rows = 0, []
    for spec in args.run:
        # TWO forms.  TAG:N:PATH keeps the clearance at --n-clean (18) and
        # INFERS n_pml from the dump's own y size.  TAG:N:NPML:PATH states n_pml
        # outright and DERIVES n_clean = (ny - 2*n_pml - n_strip)/2, which is the
        # only way a clearance run (n_pml fixed, n_clean varying) can be read at
        # all: from ny alone the two are indistinguishable.
        parts = spec.split(":", 3)
        pml_given = None
        if len(parts) == 4 and _is_int(parts[2]):
            tag, n_str, pml_given, path = parts
        else:
            tag, n_str, path = parts[0], parts[1], ":".join(parts[2:])
        n_strip = int(n_str)
        try:
            d = load(path)
        except (OSError, KeyError) as exc:
            out("[STOP] %s %s" % (tag, exc))
            rc = 1
            continue
        if d["Ez"].ndim != 3:
            out("[STOP] %s %s: plane_Ez is %dD, expected [station, iy, k] --"
                " no y size, so n_pml cannot be inferred and no beta is"
                " computed for this dump" % (tag, d["name"], d["Ez"].ndim))
            rc = 1
            continue
        ny_dump = int(d["Ez"].shape[1]) - 1
        # The mesh is read OFF THE DUMP (no cell/n_sub key exists): the station
        # axis is given twice, in cells and in metres, so cell = T.H/n_sub.
        mesh, why = mesh_of(d)
        if mesh is None:
            out("[STOP] %s %s: %s -- no beta computed for this dump"
                % (tag, d["name"], why))
            rc = 1
            continue
        if args.n_sub is not None and mesh["n_sub"] != int(args.n_sub):
            out("[STOP] %s %s: --n-sub %d stated but the station axis is"
                " %.10g m/cell = T.H/%d -- K is read off the dump, so flag and"
                " dump disagree; no beta computed"
                % (tag, d["name"], int(args.n_sub), mesh["cell"],
                   mesh["n_sub"]))
            rc = 1
            continue
        win = resolve_window(win_spec, d, mesh["cell"])
        if mesh["n_sub"] != N_SUB:
            # Emitted only off the reference resolution, so a K=6 report is
            # byte-identical to the pre-generalisation one.
            out("[MESH] %-5s %-26s cell %.10g m -> n_sub %d (reference %d),"
                " nz %d = n_sub + n_air %d"
                % (tag, d["name"], mesh["cell"], mesh["n_sub"], N_SUB,
                   mesh["nz"], mesh["n_air"]))
            b = mesh["offset"]
            out("[WINDOW] %-5s stations %d..%d = x %.6f..%.6f mm (physical,"
                " resolution-invariant; %d..%d cells at n_sub %d)"
                % (tag, win[0], win[1], (b + win[0] * mesh["cell"]) * 1e3,
                   (b + win[1] * mesh["cell"]) * 1e3, WINDOW[0], WINDOW[1],
                   N_SUB))
        pec = tag in pec_tags
        if pec:
            # PEC sidewalls (boxstudy --pec-walls): the lateral y-PMLs are gone,
            # so ny = n_strip + 2*n_clean and the clearance is the --n-clean we
            # were told, NOT (ny - n_strip)/2 (that would read ny=48 as
            # n_clean=18 correctly here, but ny=48 is also the PML n_clean=12
            # box, so only the explicit marker may decide).  n_pml is still
            # printed for the record (stated via TAG:N:NPML:PATH, else N_PML).
            n_clean = int(args.n_clean)
            n_pml = int(pml_given) if pml_given is not None else N_PML
            if ny_dump != n_strip + 2 * n_clean:
                out("[STOP] %s %s: PEC run y axis %d -> ny = %d; expected"
                    " n_strip(%d) + 2*n_clean(%d) = %d -- not a PEC-sidewall"
                    " box, geometry not confirmed, no beta computed"
                    % (tag, d["name"], d["Ez"].shape[1], ny_dump, n_strip,
                       n_clean, n_strip + 2 * n_clean))
                rc = 1
                continue
        elif pml_given is None:
            n_clean = int(args.n_clean)
            n_pml = infer_n_pml(ny_dump, n_strip, n_clean)
            if n_pml is None:
                out("[STOP] %s %s: y axis %d -> ny = %d; ny - n_strip(%d) -"
                    " 2*n_clean(%d) = %d is not 2 * a positive integer, so n_pml"
                    " cannot be inferred -- geometry not confirmed, no beta"
                    " computed for this dump"
                    % (tag, d["name"], d["Ez"].shape[1], ny_dump, n_strip,
                       n_clean, ny_dump - n_strip - 2 * n_clean))
                rc = 1
                continue
        else:
            n_pml = int(pml_given)
            if n_pml < 1:
                out("[STOP] %s: n_pml=%d is not a positive cell count"
                    % (tag, n_pml))
                rc = 1
                continue
            n_clean = infer_n_clean(ny_dump, n_strip, n_pml)
            if n_clean is None:
                out("[STOP] %s %s: y axis %d -> ny = %d; ny - 2*n_pml(%d) -"
                    " n_strip(%d) = %d is not 2 * a POSITIVE integer, so n_clean"
                    " cannot be derived -- geometry not confirmed, no beta"
                    " computed for this dump"
                    % (tag, d["name"], d["Ez"].shape[1], ny_dump, n_pml,
                       n_strip, ny_dump - 2 * n_pml - n_strip))
                rc = 1
                continue
        g = geometry(n_strip, n_clean=n_clean, n_pml=n_pml,
                     n_sub=mesh["n_sub"], n_air=mesh["n_air"], pec=pec)
        bad = check(d, g, d["name"])
        # PEC rows are labelled on EVERY line and print n_clean as "18[PEC]" so
        # they can never be mistaken for a PML n_clean=12 point at the same ny.
        lbl = "PEC-SIDEWALL " if pec else ""
        ncf = ("%d[PEC]" % g["n_clean"]) if pec else ("%d" % g["n_clean"])
        ncf3 = ("%d[PEC]" % g["n_clean"]) if pec else ("%3d" % g["n_clean"])
        out(lbl + "[SHAPE] %-5s %-26s n_strip=%2d n_pml=%2d n_clean=%s ny=%3d"
            " ny1=%3d nz=%2d iy_node=%3d strip j %d..%d nst=%d cells %d..%d"
            % (tag, d["name"], g["n_strip"], g["n_pml"], ncf3, g["ny"],
               d["Ez"].shape[1], d["Ez"].shape[2], g["iy_node"],
               g["j_strip"][0], g["j_strip"][1], d["cells"].size,
               d["cells"][0], d["cells"][-1]))
        if bad:
            for b in bad:
                out("[STOP] %s" % b)
            out("[STOP] %s: shape gate FAILED -- no beta computed for this dump"
                % tag)
            rc = 1
            continue
        r = fit_row(d, g, win, mesh["cell"])
        c, a = r["col"], r["avg"]
        rows.append((tag, g, c, a))
        out(lbl + "RESULT tag=%s n_strip=%d n_pml=%d n_clean=%s ny=%d"
            " iy_node=%d"
            " beta_k0=%.8f"
            " ppm=%+.1f beta=%.6f rms_pct=%.4f ba=%.5f beta_phase=%.6f"
            " beta_k0_avg=%.8f ppm_avg=%+.1f rms_avg_pct=%.4f"
            % (tag, g["n_strip"], g["n_pml"], ncf, g["ny"],
               g["iy_node"],
               c["ratio"], (c["ratio"] - 1.0) * 1e6, c["beta"], c["rms"],
               c["ba"], c["phase"], a["ratio"], (a["ratio"] - 1.0) * 1e6,
               a["rms"]))
        out(lbl + "DIAG   tag=%s iy_node=%d alpha=%.5f Np/m beta_ph_ls=%.6f"
            " alpha_avg=%.5f Np/m beta_ph_ls_avg=%.6f"
            % (tag, g["iy_node"], c["alpha"], c["bphls"], a["alpha"],
               a["bphls"]))
    out("")

    # PEC-sidewall rows are physically a different lateral boundary, so they are
    # NOT points on the PML n_clean axis: a SPREAD line that averaged them in
    # would read a boundary-condition change as a domain-size trend.  Everything
    # below the run loop reduces `proll`, which is `rows` minus the PEC rows.
    proll = [r for r in rows if r[0] not in pec_tags]
    seen_pec = [t for t in dict.fromkeys(r[0] for r in rows) if t in pec_tags]
    if seen_pec:
        out("[PEC] tag(s) %s: lateral y-PML replaced by PEC walls; not"
            " comparable to PML n_clean points -- kept out of every SPREAD"
            " axis (own RESULT/DIAG lines above)" % ", ".join(seen_pec))
        out("")

    ppm_all = [(c["ratio"] - 1.0) * 1e6 for _t, _g, c, _a in proll]
    ratios_all = [c["ratio"] for _t, _g, c, _a in proll]
    widths_all = [g["n_strip"] for _t, g, _c, _a in proll]
    pmls_all = [g["n_pml"] for _t, g, _c, _a in proll]
    cleans_all = [g["n_clean"] for _t, g, _c, _a in proll]
    one_medium = (bool(ratios_all)
                  and max(ratios_all) / min(ratios_all) - 1.0 < MEDIUM_TOL)
    distinct = len(set(widths_all)) == len(widths_all)
    # TWO AXES, one at a time.  A strip-width comparison is only meaningful
    # inside ONE medium with the rest of the geometry HELD FIXED, i.e. at one
    # (n_pml, n_clean); a clearance comparison likewise at one (n_pml,
    # n_strip).  Both groupings are built from every row, so a single run can be
    # a point on the width axis and on the n_clean axis at once -- it is only
    # never a point on an axis whose fixed coordinates it does not share.
    meds = medium_of(ratios_all)
    wgroups, cgroups = {}, {}
    for (_tag, g, c, _a), med in zip(proll, meds):
        ppm = (c["ratio"] - 1.0) * 1e6
        wgroups.setdefault((med, g["n_pml"], g["n_clean"]), []).append(
            (g["n_strip"], ppm))
        cgroups.setdefault((med, g["n_pml"], g["n_strip"]), []).append(
            (g["n_clean"], ppm))
    wspread = [(k, pts) for k, pts in wgroups.items()
               if len(pts) >= 2
               and len(set(v for v, _p in pts)) == len(pts)]
    cspread = [(k, pts) for k, pts in cgroups.items()
               if len(pts) >= 2
               and len(set(v for v, _p in pts)) == len(pts)]
    in_w = set(k for k, _p in wspread)
    in_c = set(k for k, _p in cspread)
    if wspread or cspread:
        for (med, pml, nc), pts in wspread:
            vs = [v for v, _p in pts]
            ppm = [p for _v, p in pts]
            out("SPREAD axis=strip width [medium beta/k0=%.6f n_pml=%d"
                " n_clean=%d held, %d widths]: %.1f ppm (min %+.1f at %d"
                " cells, max %+.1f at %d cells); mean %+.1f ppm"
                % (med, pml, nc, len(pts), max(ppm) - min(ppm), min(ppm),
                   vs[ppm.index(min(ppm))], max(ppm), vs[ppm.index(max(ppm))],
                   sum(ppm) / len(ppm)))
            w12 = [p for v, p in zip(vs, ppm) if v == 12]
            if w12:
                out("versus the 12-cell reference [n_pml=%d n_clean=%d]"
                    " (%+.1f ppm): %s"
                    % (pml, nc, w12[0],
                       ", ".join("w%d %+.1f ppm" % (v, p - w12[0])
                                 for v, p in zip(vs, ppm))))
        for (med, pml, nstr), pts in cspread:
            vs = [v for v, _p in pts]
            ppm = [p for _v, p in pts]
            out("SPREAD axis=n_clean (domain size) [medium beta/k0=%.6f"
                " n_pml=%d n_strip=%d held, %d clearances]: %.1f ppm (min"
                " %+.1f at n_clean=%d, max %+.1f at n_clean=%d); mean %+.1f ppm"
                % (med, pml, nstr, len(pts), max(ppm) - min(ppm), min(ppm),
                   vs[ppm.index(min(ppm))], max(ppm), vs[ppm.index(max(ppm))],
                   sum(ppm) / len(ppm)))
            n18 = [p for v, p in zip(vs, ppm) if v == 18]
            if n18:
                out("versus the n_clean=18 reference [n_pml=%d n_strip=%d]"
                    " (%+.1f ppm): %s"
                    % (pml, nstr, n18[0],
                       ", ".join("nc%d %+.1f ppm" % (v, p - n18[0])
                                 for v, p in zip(vs, ppm))))
        for (tag, g, c, _a), med in zip(proll, meds):
            if ((med, g["n_pml"], g["n_clean"]) in in_w
                    or (med, g["n_pml"], g["n_strip"]) in in_c):
                continue
            out("   tag=%s w%d/pml%d/nc%d %+.1f ppm is NOT a spread point"
                " (medium beta/k0=%.6f): alone on both the strip-width and the"
                " n_clean axis -- no spread claimed for it"
                % (tag, g["n_strip"], g["n_pml"], g["n_clean"],
                   (c["ratio"] - 1.0) * 1e6, med))
        out("reading: a spread that does not shrink with strip width is"
            " solver-side (the strip edge is not where the TEM error comes"
            " from); a monotone trend with width puts it at the PEC edges.  A"
            " spread that moves with n_clean instead is the lateral"
            " clearance/domain size talking, not the strip.  Each axis is only"
            " compared at one medium and one fixed geometry; rows alone on both"
            " axes are listed individually and never averaged in.")
    elif len(proll) >= 2:
        why = []
        if not one_medium:
            why.append("beta/k0 spans %.6f..%.6f, so these runs are not one "
                       "medium" % (min(ratios_all), max(ratios_all)))
        if not distinct:
            why.append("width(s) repeated (%s)"
                       % ", ".join(str(w) for w in widths_all))
        if len(set(pmls_all)) > 1:
            why.append("n_pml differs (%s), so these runs are PML-axis points,"
                       " not widths"
                       % ", ".join(str(p) for p in pmls_all))
        if len(set(cleans_all)) > 1:
            why.append("n_clean differs (%s), so these runs are clearance"
                       " (domain size) points, not widths"
                       % ", ".join(str(n) for n in cleans_all))
        out("[SPREAD] omitted: %s. A cross-width (or cross-clearance) spread is"
            " only meaningful for ONE medium at ONE n_pml at ONE n_clean at"
            " DISTINCT widths; a SPREAD line here would be index-paired"
            " nonsense. Per-run numbers are in the RESULT lines."
            % "; ".join(why))
        for t in dict.fromkeys(r[0] for r in proll):
            grp = [(g["n_strip"], g["n_pml"], g["n_clean"],
                    (c["ratio"] - 1.0) * 1e6)
                   for tag, g, c, _a in proll if tag == t]
            out("   tag=%s %s"
                % (t, ", ".join("w%d/pml%d/nc%d %+.1f ppm" % w for w in grp)))
    elif proll:
        out("one width only: nothing to compare, no spread claimed")
    if fh is not None:
        fh.close()
        if rc == 0:
            os.replace(tmp_out, args.out)
        else:
            try:
                os.remove(tmp_out)
            except OSError:
                pass
    return rc


if __name__ == "__main__":
    sys.exit(main())
