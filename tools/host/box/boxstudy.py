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

eps_r is forced (and the strip geometry re-forced) by wrapping
emfit.studies.microstrip_wave; the box is injected by patching the
trackA_energy module globals that run() forwards as keywords, so run()'s own
_n_grid assertion stays self-consistent instead of being bypassed.
Default npz is <here>/dump_box_<variant>.npz.

--smoke builds all three variants through microstrip_wave on a SHORT line
(n_line=40) with nsteps=1, n_warm=0 -- build only, no dump -- and checks the
resolved (nx, ny, nz, cell, dt, f_target, j_strip) against this driver's own
arithmetic.  nsteps=0 is refused by the builder (snapped_tone needs
n_acc = nsteps - n_warm >= 1, studies.py:2616-2620), so 1 is the smallest
build-only step.
"""
from __future__ import annotations

import argparse
import inspect
import os
import sys
import time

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
_orig_station_cells = T._station_cells
_SIG_MM = inspect.signature(_orig_material_matrices)

#: Permittivity of the homogeneous cross-section fill, or None for no fill.
#: _set_fill() is the only writer.
_FILL_EPS = None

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


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--variant", type=str, default="base",
                   choices=sorted(_GEOM),
                   help="which box to run: %s (default base)"
                        % " | ".join(sorted(_GEOM)))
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
    p.add_argument("--smoke", action="store_true",
                   help="build all variants only (short line, nsteps=1,"
                        " no dump, no time stepping) and check the resolved"
                        " geometry")
    p.add_argument("--npz-out", type=str, default=None,
                   help="npz path (default: <here>/dump_box_<variant>.npz)")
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
    if smoke:
        # The smoke line is only 40 interior cells long, so it has to SLIDE with
        # the PML instead of staying pinned: studies clips the stations to
        # [ix_port + 1, nx - 2] with ix_port = n_pml + n_ref, so a station window
        # left at its 6-cell position would collapse onto one column under a
        # thicker PML ("two stations coincide").  Shifting both ends by the same
        # (n_pml - n_pml_reg) keeps the span and the station spacing identical
        # at every thickness, which is all the build-only smoke needs.
        x_first = int(_SMOKE["x_first"]) + (n_pml - n_pml_reg)
        x_last = int(_SMOKE["x_last"]) + (n_pml - n_pml_reg)
        n_stations = int(_SMOKE["n_stations"])
        n_line = int(_SMOKE["n_line"])
    else:
        x_first = X_FIRST
        # The x layout is pinned to the variant's OWN n_pml, not to the override:
        # a thicker PML must not move the station window (18..423), because the
        # extraction window 257..393 has to be identical across the whole sweep
        # for the ppm values to be comparable.  n_line still carries the
        # override, so nx = n_pml + n_ref + n_line = NX for every n_pml.
        x_last = NX - (n_pml_reg + n_ref + 10)    # 423: 10 cells clear of xmax
        n_stations = x_last - x_first + 1          # 406
        n_line = NX - n_pml - n_ref                # 433
    nx = n_pml + n_ref + n_line
    # studies.py:3115-3117
    ny = 2 * n_pml + n_strip + 2 * n_clean
    nz = n_sub + n_air + n_top
    # nz never depends on the strip width, so it is gated for every width.  ny
    # is gated only at the pre-registered width: at any other width the derived
    # ny IS the definition of the variant, and the box grows with the strip.
    if nz != int(g["nz"]) or (not (width_override or pml_override
                                    or nclean_override)
                               and ny != int(g["ny"])):
        raise SystemExit("variant %r: n_clean=%d n_air=%d n_strip=%d n_pml=%d give"
                         " ny=%d nz=%d, pre-registered (%d, %d)%s"
                         % (variant, n_clean, n_air, n_strip, n_pml, ny, nz,
                            int(g["ny"]), int(g["nz"]),
                            "" if not (width_override or pml_override
                                       or nclean_override) else
                            " [ny derived: %s override]"
                            % "/".join([s for s, o in
                                        (("strip width", width_override),
                                         ("n_pml", pml_override),
                                         ("n_clean", nclean_override)) if o])))
    ix_port = n_pml + n_ref                        # node layer of the port
    k_strip = n_sub                                # node layer of the strip
    j0 = n_pml + n_clean                           # first strip cell layer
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
    cell = T.H / n_sub
    grid = S.Grid.uniform(nx, ny, nz, nx * cell, ny * cell, nz * cell)
    return dict(
        variant=variant, note=g["note"], eps_r=eps_r, eps_src=eps_src,
        eps_top=eps_top, width_override=width_override,
        pml_override=pml_override, nclean_override=nclean_override,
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
        cell=cell, dt=float(cfl_dt(grid)), f0=float(T.F0),
        x_first=x_first, x_last=x_last, n_stations=n_stations,
        lid_cells_above=nz - k_strip,              # z cells strip top -> lid
        total_cells=nx * ny * nz,
        ref_cells=NX * _PROD_NY * _PROD_NZ,
    )


def _banner(res: dict, npz_out: str, smoke: bool = False) -> None:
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
    print("n_clean         = %d   (clear cells each side, y PML inner face)"
          % n_clean, flush=True)
    print("n_air           = %d   (air cells between strip and zmax)"
          % res["n_air"], flush=True)
    print("n_sub           = %d   (substrate cells, strip on node k=%d)"
          % (res["n_sub"], res["k_strip"]), flush=True)
    print("n_pml           = %d   n_ref = %d   n_top = %d (plain PEC lid)"
          % (n_pml, res["n_ref"], res["n_top"]), flush=True)
    print("ny              = 2*%d + %d + 2*%d = %d   (production %d, delta %+d)"
          % (n_pml, n_strip, n_clean, ny, _PROD_NY, ny - _PROD_NY), flush=True)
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
    print("nsteps          = warm %d + acc %d = %d   source=lumped"
          % (WARM, ACC, WARM + ACC), flush=True)
    print("npz_out         = %s" % npz_out, flush=True)
    print("=" * 72, flush=True)


def _builder_kwargs(res: dict, nsteps: int, n_warm: int) -> dict:
    """The microstrip_wave call run() makes, from the resolved geometry."""
    cell = res["cell"]
    return dict(
        w=res["n_strip"] * T.H / res["n_sub"],
        h=T.H, n_sub=res["n_sub"], n_air=res["n_air"], n_top=res["n_top"],
        n_strip=res["n_strip"], n_clean=res["n_clean"],
        n_clean_lo=res["n_clean"], n_clean_hi=res["n_clean"],
        n_pml=res["n_pml"], n_ref=res["n_ref"], n_line=res["n_line"],
        x_first=res["x_first"] * cell, x_last=res["x_last"] * cell,
        n_stations=res["n_stations"], eps_r=res["eps_r"],
        f_target=res["f0"], nsteps=nsteps, n_warm=n_warm,
        keep_slice=False, audit=False, source_kind="lumped",
        sink=None, frame_callback=None, plane_capture=False, drive=1.0,
    )


def _smoke() -> int:
    """Build all three variants through microstrip_wave.  No time stepping."""
    print("=" * 72, flush=True)
    print("boxstudy SMOKE: build-only, nsteps=%d n_warm=%d, n_line=%d (nx=%d)"
          % (_SMOKE["nsteps"], _SMOKE["n_warm"], _SMOKE["n_line"],
             _SMOKE["n_line"] + 7), flush=True)
    print("  ny nz n_strip n_clean n_air n_sub iy_node cell dt f0 below are the"
          " RUN's values;", flush=True)
    print("  only nx / x_first / x_last / n_stations shrink to keep the build"
          " cheap.", flush=True)
    print("=" * 72, flush=True)
    rc = 0
    rows = []
    for name in sorted(_GEOM):
        res = _resolve(name, smoke=True)
        _set_fill(res["eps_top"])     # 'homog' arms the fill, others disarm it
        _banner(res, "<not written: --smoke builds only>", smoke=True)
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
    print("=" * 72, flush=True)
    for name, state, extra in rows:
        print("[smoke] %-4s %-8s %s" % (name, state, extra), flush=True)
    print("[smoke] overall: %s" % ("PASS" if rc == 0 else "FAIL"), flush=True)
    print("=" * 72, flush=True)
    return rc


def main(argv=None) -> int:
    global EPS_R_CLI, FILL_EPS_CLI, _STRIP_CLI, _PML_CLI, _NCLEAN_CLI
    args = _parser().parse_args(argv)
    _STRIP_CLI = int(args.strip_cells)
    _PML_CLI = int(args.n_pml)
    # None = "the variant's own clearance"; only an explicit --n-clean overrides.
    _NCLEAN_CLI = None if args.n_clean is None else int(args.n_clean)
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
        return _smoke()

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
    npz_out = args.npz_out or os.path.join(_HERE, "dump_box_%s.npz" % _tag)
    _banner(res, npz_out)
    _set_fill(res["eps_top"])         # loud banner when the box is filled

    n_clean, n_line = res["n_clean"], res["n_line"]
    # patch BEFORE run() so run()'s keyword forwarding and its _n_grid /
    # _station_cells assertions all see the same numbers.
    T.N_AIR = res["n_air"]                # nz comes from here (run() reads it)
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
        ("n_clean", n_clean),
        ("n_clean_lo", n_clean),
        ("n_clean_hi", n_clean),
        ("w", res["n_strip"] * T.H / T.N_SUB),
    )
    _NSTEPS_TOTAL = WARM + ACC        # as handed to T.run below
    _clock = {"n": 0, "t0": 0.0}

    def _mw(**kw):
        applied = []
        for _name, _val in _WANT:
            if _name in _SIG.parameters:
                kw[_name] = _val
                applied.append("%s=%r" % (_name, _val))
        _orig_cb = kw.get("frame_callback")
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
    T.S = S
    try:
        rc = T.run(
            warm=WARM,
            acc=ACC,
            source="lumped",
            dump_planes=True,
            npz_out=npz_out,
            tag="box_%s" % args.variant,
            n_clean=n_clean,          # what run()'s _n_grid assertion must see
            split_pml=bool(args.split_pml),   # optional per-slab attribution
        )
    finally:
        S.microstrip_wave = _orig_mw
        T._station_cells = _orig_station_cells
        _set_fill(None)               # restore S.material_matrices
    print("[%s] run() returned %r after %.1f s"
          % (args.variant, rc, time.time() - t0), flush=True)
    if os.path.exists(npz_out):
        print("[%s] npz %s %d bytes"
              % (args.variant, npz_out, os.path.getsize(npz_out)), flush=True)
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
