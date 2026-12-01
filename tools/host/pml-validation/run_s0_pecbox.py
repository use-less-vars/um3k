"""Stage-0 reflection validation: closed PEC box, exact answer |Gamma| = 1.

The PML layer is neutralised FROM THE DRIVER (no edit under ``emfit/``): the
module-global ``emfit.studies.PML`` is replaced by a factory that builds the
layer and then zeroes its conductivity (``walls=()`` is refused by
``emfit/pml.py``).  ``emfit.studies`` keeps its own PEC default on all six
faces (studies.py:3182 ``pec = cc.pec_edge_mask()``), so with the layer
flattened the cavity is fully closed -- Stage 0 of
docs/design/pml_validation_proposal.md.

The reflection is recovered from the plane dump (``EMFIT_BIN_DUMP``) by
``plane_voltage.gamma_from_planes``, which rebuilds the production station
voltage (the ground->strip line integral in the column y = j_centre) and fits
forward/backward waves to it.  Nothing here imports ``emfit.studies`` until a
solve is actually requested, so ``--selftest`` and ``--load`` run on a plain
python3 with numpy (no compiled kernel).

Usage -- go through run.sh, which cds to the repo root from anywhere and
resolves the interpreter (the compiled kernel lives in .venv/, not in the
default python3), forwarding every argument verbatim:

    tools/host/pml-validation/run.sh --selftest
    tools/host/pml-validation/run.sh                     # Stage 0, ~31 min
    tools/host/pml-validation/run.sh --load temp/ckpt_scale/prod1/r.npz \
        --j-centre 30 --n-sub 6 --wall-x 0.11733333333333335
    tools/host/pml-validation/run.sh --ringdown      # drive cut at n_warm

The mesh is RESOLVED, never transcribed: run_stage0() calls
``boxstudy._resolve("base", smoke=False)`` -- the same call prod1's launcher
(tools/host/box/test_ckpt_scale.sh:569-571) makes -- and holds the result to
prod1's own plane dump.  The box therefore has ONE source of truth
(tools/host/box/boxstudy.py: _GEOM["base"]), not a copy of it.

Default artefacts are REPO-ROOT relative (see DEFAULT_OUT_JSON /
DEFAULT_PLANES_NPZ below), so the working directory does not matter.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

import numpy as np


def _repo_root(start):
    """Walk up from *start* to the directory that holds ``emfit/``."""
    cur = os.path.abspath(start)
    while True:
        if os.path.isdir(os.path.join(cur, "emfit")):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            raise SystemExit(
                "cannot locate the repository root from %s\n"
                "  looked for : <dir>/emfit (an emfit/ package directory)"
                % (start,))
        cur = parent


_HERE = os.path.dirname(os.path.abspath(__file__))
#: Never count ".." levels: this file sits THREE below the root.  Same rule as
#: tools/host/_bootstrap.py and tools/host/box/boxstudy.py.
_ROOT = _repo_root(_HERE)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

#: Default artefacts, stated RELATIVE TO THE REPO ROOT -- never to the cwd and
#: never to the script dir, so the same command lands in the same place from
#: any working directory.  ``tools/host/*/*/out/`` is gitignored (.gitignore).
DEFAULT_OUT_JSON = os.path.join("tools", "host", "pml-validation", "out",
                                "stage0_result.json")
DEFAULT_PLANES_NPZ = os.path.join("tools", "host", "pml-validation", "out",
                                  "planes_stage0.npz")


def _resolve(path):
    """*path* as an absolute path: absolute kept, relative taken from the root."""
    if path is None:
        return None
    path = os.path.expanduser(str(path))
    return path if os.path.isabs(path) else os.path.join(_ROOT, path)


from plane_voltage import (_lsq_line, gamma_from_planes,  # noqa: E402
                           plane_voltage, residual_spectrum)

#: prod1's box, as prod1's own banner recorded it
#: (temp/ckpt_scale/prod1/R.log: "nx = n_pml + n_ref + n_line = 440",
#: "ny = 2*6 + 12 + 2*18 = 60", "nz = 6 + 27 + 0 = 33", "total cells 871200").
#: These three tuples are the FENCE the resolved box is held to -- they are
#: not the mesh, and nothing below is built from them.
PROD1_BOX = (440, 60, 33)
PROD1_CELLS = 871200
#: prod1's plane dump, read off temp/ckpt_scale/prod1/r.npz: plane_Ez
#: (406, 61, 33) complex128, i.e. (n_stations, ny + 1, nz).  This is the
#: SECOND, independent statement of the same box -- the y axis of that file is
#: 61 nodes and no amount of arithmetic in this driver can make it 43.
PROD1_PLANE_SHAPE = (406, 61, 33)
PROD1_DUMP = os.path.join("temp", "ckpt_scale", "prod1", "r.npz")
#: Where boxstudy lives: the builder prod1 was actually launched through.
BOXSTUDY_DIR = os.path.join(_ROOT, "tools", "host", "box")

#: prod1's box as a FROZEN COPY, copied -- never recomputed.
#: Counts: boxstudy._GEOM["base"] (boxstudy.py:148-151).  nx: boxstudy NX = 440
#: (boxstudy.py:118) with n_line = NX - n_pml - n_ref = 433.  x_first/n_stations:
#: boxstudy X_FIRST = 18 (boxstudy.py:119) and 18..423 (prod1 banner).  eps_r,
#: cell, dt, f0, nsteps 3750 = 2400 + 1350: prod1's banner and run.env.
#: The SOLVE does not read this dict: run_stage0() resolves the box by CALLING
#: boxstudy._resolve("base") (see resolved_box()) and check_production_mesh()
#: asserts this copy against that call and against prod1's dump.  It stays here
#: only for the paths that must run without the compiled kernel (--selftest).
PRODUCTION_MESH = dict(
    h=1.6e-3, w=3.2e-3, eps_r=1.0,
    n_sub=6, n_strip=12, n_clean=18,
    n_pml=6, n_ref=1, n_line=433, n_air=27, n_top=0,
    x_first=4.8e-3, x_last=112.8e-3, n_stations=406,
    nsteps=3750, n_warm=2400, plane_capture=True,
)

#: The counts the box is a function of -- the frozen copy and the resolved box
#: are compared key by key on exactly these.
MESH_KEYS = ("n_sub", "n_strip", "n_clean", "n_pml", "n_ref", "n_line",
             "n_air", "n_top", "n_stations")

#: Acceptance gates (docs/design/pml_validation_proposal.md sections 6 / 9.1).
ABS_GAMMA_TOL = 0.02          # | |Gamma| - 1 |
RESIDUAL_ONE_WAVE_MAX = 9.5e-3
PHASE_TOL_DEG = 30.0          # de-embedded wall phase against +-180

CELL_STEPS_PER_S = 1.744e6    # measured throughput, cells*steps per second

#: Ringdown artefacts (repo-root relative, like DEFAULT_OUT_JSON).
DEFAULT_RINGDOWN_CSV = os.path.join("tools", "host", "pml-validation", "out",
                                    "ringdown_energy.csv")
DEFAULT_RINGDOWN_JSON = os.path.join("tools", "host", "pml-validation", "out",
                                     "ringdown_result.json")
#: Speed of light in the (eps_r = 1.0) medium the box is filled with, for the
#: energy-decay -> attenuation-rate conversion.
C0 = 299792458.0
#: Four cycles at prod1's 5.827786408 GHz, in steps: the usual DFT window.
RINGDOWN_WINDOW = 1350
#: There is NO tolerance constant for the ringdown on purpose.  An earlier
#: revision carried ``RINGDOWN_TOL = 0.25`` -- an ad-hoc number that is not one
#: of the three Stage-0 gates (ABS_GAMMA_TOL / RESIDUAL_ONE_WAVE_MAX /
#: PHASE_TOL_DEG), that nothing in docs/design/pml_validation_proposal.md
#: fixes, and that judged a measured decay rate against the fit it was supposed
#: to test.  It is deleted.  What replaces it is a reading of the record's own
#: numbers (see _ringdown_analysis):
#:
#:   * the energy must FALL.  U(end) > U(cutoff) with the drive off cannot
#:     happen in a passive box, so the drive cut did not take;
#:   * the fall must exceed the record's OWN scatter.  ``rel_spread`` is the
#:     largest departure of U from the log-linear trend fitted to the very same
#:     tail -- i.e. how much change this record cannot even resolve.  A ratio
#:     U(end)/U(cutoff) inside that scatter is flat.
#:
#: Both quantities are measured on the record; neither is a threshold this
#: driver chose.


def resolved_box(variant="base"):
    """prod1's box AS BOXSTUDY RESOLVES IT -- the call prod1's launcher makes.

    prod1 was not launched with a mesh typed into a shell, so there is no table
    to transcribe: tools/host/box/test_ckpt_scale.sh:569-571 builds the run from
    ``boxstudy._resolve(variant, smoke=False)``, and boxstudy resolves every
    count from ``_GEOM[variant]`` (boxstudy.py:148-151, "THE SINGLE SOURCE OF
    TRUTH for all three boxes") plus NX = 440 (boxstudy.py:118) and
    X_FIRST = 18 (boxstudy.py:119).  ``temp/ckpt_scale/prod1/run.env`` says the
    same thing in one line: ``box_source=boxstudy_GEOM_base``.  This is that
    call.  Lazy, because boxstudy imports ``emfit.studies``.
    """
    if BOXSTUDY_DIR not in sys.path:
        sys.path.insert(0, BOXSTUDY_DIR)
    import boxstudy
    return boxstudy._resolve(variant, smoke=False)


def cfg_from_resolved(res):
    """The ``microstrip_wave`` kwargs, built from *res* and nothing else."""
    cell = float(res["cell"])
    return dict(
        h=cell * int(res["n_sub"]),            # = T.H, derived not typed
        w=cell * int(res["n_strip"]),          # 3.2 mm at n_strip 12
        eps_r=float(res["eps_r"]),             # prod1 ran eps_r = 1.0
        n_sub=int(res["n_sub"]), n_strip=int(res["n_strip"]),
        n_clean=int(res["n_clean"]), n_pml=int(res["n_pml"]),
        n_ref=int(res["n_ref"]), n_line=int(res["n_line"]),
        n_air=int(res["n_air"]), n_top=int(res["n_top"]),
        x_first=float(res["x_first"]) * cell,
        x_last=float(res["x_last"]) * cell,
        n_stations=int(res["n_stations"]),
        nsteps=int(res["warm"]) + int(res["acc"]),
        # prod1's 2400, so f0 is prod1's 5.827786408 GHz (2400 + 1350 = 3750).
        # Leaving this to studies' nsteps//4 default would move the tone.
        n_warm=int(res["warm"]),
        plane_capture=True,
    )


def expected_shape(cfg):
    """(nx, ny, nz) the BUILDER's own rules give for *cfg*.

    ny carries **two** n_clean terms: the strip sits n_clean cells off the PML
    inner face on BOTH sides (boxstudy.py:953-955, studies.py:3115-3117).  The
    first version of this file wrote ``2*n_pml + n_strip + n_clean`` and got
    42; that is the bug this function exists to not repeat.
    """
    nx = cfg["n_pml"] + cfg["n_ref"] + cfg["n_line"]
    ny = 2 * cfg["n_pml"] + cfg["n_strip"] + 2 * cfg["n_clean"]
    nz = cfg["n_sub"] + cfg["n_air"] + cfg["n_top"]
    return nx, ny, nz


def check_production_mesh(cfg, res=None):
    """Assert the box IS prod1's box -- and that prod1's own dump agrees.

    Three independent statements, all asserted: (a) the counts prod1
    registered (PROD1_BOX / PROD1_CELLS), (b) the plane dump prod1 actually
    WROTE, whose y axis is 61 nodes (PROD1_PLANE_SHAPE), and (c) the frozen
    copy above, so neither the copy nor the resolved box can drift alone.
    """
    nx, ny, nz = expected_shape(cfg)
    got = (nx, ny, nz)
    assert got == PROD1_BOX, (
        "resolved box (nx, ny, nz) = %r is NOT prod1's %r [n_pml %d, n_ref %d,"
        " n_line %d -> nx %d; 2*n_pml %d + n_strip %d + 2*n_clean %d -> ny %d;"
        " n_sub %d + n_air %d + n_top %d -> nz %d]"
        % (got, PROD1_BOX, cfg["n_pml"], cfg["n_ref"], cfg["n_line"], nx,
           cfg["n_pml"], cfg["n_strip"], cfg["n_clean"], ny,
           cfg["n_sub"], cfg["n_air"], cfg["n_top"], nz))
    cells = nx * ny * nz
    assert cells == PROD1_CELLS, (
        "%d x %d x %d = %d cells, prod1 is %d cells"
        % (nx, ny, nz, cells, PROD1_CELLS))
    # (b) prod1's plane dump is (n_stations, ny + 1, nz) -- 61 y NODES for 60 y
    # cells.  A mesh that satisfies the cell count but not this is still wrong.
    shape = (int(cfg["n_stations"]), ny + 1, nz)
    assert shape == PROD1_PLANE_SHAPE, (
        "this box's plane_Ez would be (n_stations, ny+1, nz) = %r, prod1's dump"
        " (temp/ckpt_scale/prod1/r.npz) is %r" % (shape, PROD1_PLANE_SHAPE))
    # (c) the frozen copy and the resolved box must be the same box.
    frozen = tuple(PRODUCTION_MESH[key] for key in MESH_KEYS)
    resolved = tuple(cfg[key] for key in MESH_KEYS)
    assert frozen == resolved, (
        "the frozen copy (%r) is not the resolved box (%r) on %r"
        % (frozen, resolved, list(MESH_KEYS)))
    if res is not None:
        # (d) the builder's own registration, from boxstudy's resolution.
        assert (int(res["nx"]), int(res["ny"]), int(res["nz"])) == got, (
            "boxstudy resolved %r, this driver derived %r from its counts"
            % ((int(res["nx"]), int(res["ny"]), int(res["nz"])), got))
        assert int(res["n_stations"]) == int(cfg["n_stations"]), (
            "boxstudy resolved n_stations %d, cfg says %d"
            % (int(res["n_stations"]), int(cfg["n_stations"])))
    return nx, ny, nz, cells


def check_against_prod1_dump(cfg, path=None):
    """Read prod1's OWN plane dump and hold the box to its shape.

    check_production_mesh() asserts the registered shape (406, 61, 33).  This
    reads the file prod1 wrote, so a mesh that agrees with the constant but not
    with the measurement cannot pass.  Absent file => say so, do not pretend.
    """
    nx, ny, nz = expected_shape(cfg)
    want = (int(cfg["n_stations"]), ny + 1, nz)
    path = _resolve(path or PROD1_DUMP)
    if not os.path.exists(path):
        print("prod1 dump cross-check: %s is not here -- checked the registered"
              " shape %r only" % (path, PROD1_PLANE_SHAPE))
        return want, None
    with np.load(path, allow_pickle=True) as handle:
        if "plane_Ez" not in handle.files:
            print("prod1 dump cross-check: %s carries no plane_Ez -- checked the"
                  " registered shape %r only" % (path, PROD1_PLANE_SHAPE))
            return want, None
        got = tuple(int(v) for v in handle["plane_Ez"].shape)
    assert got == want, (
        "prod1's plane_Ez %r != this box's (n_stations, ny+1, nz) %r"
        " [%s]" % (got, want, path))
    print("prod1 dump cross-check: plane_Ez %r == (n_stations %d, ny+1 %d,"
          " nz %d) of %s" % (got, want[0], want[1], want[2], path))
    return want, got


def neutralise_emfit_layer(S, record):
    """Replace the module-global ``S.PML`` with a factory that builds the layer
    exactly as studies asked for it and then FLATTENS it to zero conductivity
    on every face: ``sigma_e = sigma_m = 0`` and ``sigma_max = 0``.

    ``walls=()`` is not available for this: ``emfit/pml.py::_wall_names``
    refuses an empty wall list ("a layer that damps no wall damps nothing",
    pml.py:191-194).  Zeroing the conductivity arrays instead makes every
    damping multiplier ``exp(-0*dt/EPS0) = 1.0`` exactly, so ``damp_e`` /
    ``damp_h`` are bit-exact no-ops (pml.py:689-694) and the six faces keep
    the PEC default studies already set at studies.py:3182 -- a closed box.

    The grid keeps its ``n_pml`` border cells (studies refuses ``n_pml < 1``,
    studies.py:3091-3093): they are ordinary cavity cells here.  ``dt`` is
    ``cfl_dt(grid)*dt_scale`` (studies.py:3355) and does not see the layer, so
    the neutralised run keeps the production ``dt`` and DFT bin ``f0``.

    Returns the original callable so the caller can restore it.
    """
    real_pml = S.PML

    def factory(grid, thickness_cells=20, order=2, target=1e-4,
                axes=("x", "y"), cc=None, walls=None, audit=None):
        layer = real_pml(grid, thickness_cells=thickness_cells, order=order,
                         target=target, axes=axes, cc=cc, audit=audit,
                         walls=walls)
        record["requested_walls"] = None if walls is None else tuple(walls)
        record["realised_walls"] = tuple(getattr(layer, "walls", ()))
        record["realised_axes"] = tuple(getattr(layer, "axes", ()))
        record["sigma_max_before"] = dict(getattr(layer, "sigma_max", {}))
        for name in ("sigma_e", "sigma_m"):
            values = getattr(layer, name, None)
            if values is not None and np.size(values):
                record[name + "_abs_max_before"] = float(np.max(np.abs(values)))
                values[...] = 0.0
                record[name + "_abs_max_after"] = float(np.max(np.abs(values)))
        layer.sigma_max = {key: 0.0 for key in getattr(layer, "sigma_max", {})}
        layer._multipliers = None                 # drop any cached factors
        layer._last_dt = None
        multipliers, _ = layer.multipliers(1.0)
        record["damping_factor_abs_dev"] = float(np.max(np.abs(multipliers - 1.0)))
        return layer

    S.PML = factory
    return real_pml


def _load_planes(path):
    with np.load(path) as handle:
        return {key: handle[key] for key in handle.files}


def _verdicts(res):
    out = {}
    out["abs_gamma_wall within %.3f of 1.0" % ABS_GAMMA_TOL] = (
        abs(res["abs_gamma_wall"] - 1.0) <= ABS_GAMMA_TOL)
    out["residual_one_wave <= %.4f" % RESIDUAL_ONE_WAVE_MAX] = (
        res["residual_one_wave"] <= RESIDUAL_ONE_WAVE_MAX)
    out["wall phase within %.1f deg of +-180" % PHASE_TOL_DEG] = (
        abs(abs(res["phase_deg_wall"]) - 180.0) <= PHASE_TOL_DEG)
    return out


def _alpha_band(res, tol):
    """The alpha interval the |gamma_wall| gate ACTUALLY accepts.

    ``gamma_wall = gamma_ref * exp(2*(alpha + 1j*beta)*L)`` (plane_voltage.py),
    so at fixed ``|gamma_ref|`` and ``L`` the gate ``| |gamma_wall| - 1 | <=
    tol`` is exactly ``ln((1 -+ tol)/|gamma_ref|)/(2L)``: a band on alpha.  It
    is a restatement of the fitted alpha, not an independent test of the wall.
    """
    gamma_ref = res.get("abs_gamma")
    wall_x = res.get("wall_x")
    if not res.get("alpha_reported") or not gamma_ref or not wall_x:
        return None
    if gamma_ref <= 0.0 or tol >= 1.0:
        return None
    lo = float(np.log((1.0 - tol) / gamma_ref) / (2.0 * wall_x))
    hi = float(np.log((1.0 + tol) / gamma_ref) / (2.0 * wall_x))
    return min(lo, hi), max(lo, hi)


def _print_result(res, verdicts):
    def row(name, value, verdict):
        mark = "" if verdict is None else ("  PASS" if verdict else "  FAIL")
        print("  %-34s %s%s" % (name, value, mark))

    print("  stations          %d, z = %.4f .. %.4f mm (span %.4f mm)"
          % (res["n_stations"], res["z_first"] * 1e3, res["z_last"] * 1e3,
             res["span"] * 1e3))
    print("  column / layer    j_centre=%d, n_sub=%d"
          % (res["j_centre"], res["n_sub"]))
    print("  beta              %.4f rad/m   (one-wave %.4f, sigma %.4f)"
          % (res["beta"], res["beta_one_wave"], res["beta_sigma"] or 0.0))
    print("  alpha             %.6f 1/m   (sigma %.6f)"
          % (res["alpha"], res["alpha_sigma"] or 0.0))
    print("  |A| / |B|         %.6e / %.6e" % (res["amp_forward"],
                                              res["amp_backward"]))
    print("  gamma(ref plane)  %.6f%+.6fj  |G| = %.6f  phase = %+.3f deg"
          % (res["gamma_ref_re"], res["gamma_ref_im"], res["abs_gamma"],
             res["phase_deg_ref"]))
    if res["wall_x"] is not None:
        print("  gamma(wall x=%.6f m)  %.6f%+.6fj  |G| = %.6f  phase = %+.3f deg"
              % (res["wall_x"], res["gamma_wall_re"], res["gamma_wall_im"],
                 res["abs_gamma_wall"], res["phase_deg_wall"]))
        band = _alpha_band(res, ABS_GAMMA_TOL)
        print("  WARNING  the |G_wall| row above is CIRCULAR: it is"
              " |gamma_ref|*exp(2*alpha*L)")
        if band is None:
            print("           with the SAME fitted alpha, and no equivalent alpha"
                  " band can be")
            print("           stated here (|gamma_ref| or the fit's alpha is not"
                  " reported).")
        else:
            lo, hi = band
            width = 100.0 * (hi - lo) / abs(res["alpha"]) if res["alpha"] else float("nan")
            print("           with the SAME fitted alpha, so the %.1f%% gate is"
                  " equivalent to" % (100.0 * ABS_GAMMA_TOL))
            print("           alpha in [%.6f, %.6f] 1/m -- a %.1f%% band around"
                  " alpha." % (lo, hi, width))
            print("           That restates alpha; it does NOT measure the wall."
                  " The independent")
            print("           reading is the model-free envelope block below.")
    print("  residual          two-wave %.6f, one-wave %.6f"
          % (res["residual_two_wave"], res["residual_one_wave"]))
    print("  verdicts:")
    for key, ok in verdicts.items():
        row(key, "yes" if ok else "no", ok)


def _print_model_free(res):
    """Post-hoc, model-free reading of the standing-wave envelope of |V(z)|.

    Printed AFTER the fit, unconditionally, for every geometry -- and computed
    from nothing the fit produced (plane_voltage.envelope_analysis), so it can
    be read against the fit's alpha instead of inheriting it.
    """
    env = res.get("envelope") or {}

    def num(value, spec="%.6f"):
        return "n/a" if value is None else spec % value

    def sigma(value, dof):
        return "n/a (0 dof)" if value is None else "%.6f  (%d dof)" % (value, dof)

    print("")
    print("  -- post-hoc diagnostic: envelope of |V(z)|, NO fitted alpha used --")
    if not env or not env.get("n_pairs"):
        print("  no interior extremum in |V(z)|: 0 pairs, so this record carries no")
        print("  independent alpha.  Nothing below is inferred from the fit.")
        return
    span, beta = float(res["span"]), float(res["beta"])
    print("  extrema           %d max, %d min -> %d adjacent (max, min) pairs;"
          " the span holds"
          % (env["n_max"], env["n_min"], env["n_pairs"]))
    print("                    %.2f wavelengths (beta %.4f rad/m) -- the pairs"
          " SHARE their" % (span * beta / (2.0 * np.pi), beta))
    print("                    extrema, so they are not that many independent"
          " samples")
    print("  pair  i_max  i_min  z_max[mm]  z_min[mm]            M            m"
          "           |a|           |b|   |G(z_bar)|")
    for pair in env["pairs"]:
        print("  %4d %6d %6d %9.4f %10.4f %12.6e %12.6e %12.6e %12.6e %10.5f"
              % (pair["pair"], pair["i_max"], pair["i_min"],
                 pair["z_max"] * 1e3, pair["z_min"] * 1e3, pair["max_value"],
                 pair["min_value"], pair["amp_a"], pair["amp_b"],
                 pair["abs_gamma_local"] if pair["abs_gamma_local"] is not None
                 else float("nan")))
    print("  |G| vs z_bar      slope %s +- %s 1/m, mean %s  (n = %d)"
          % (num(env["slope_per_m"], "%.4f"),
             num(env["slope_se_per_m"], "%.4f"),
             num(env["mean_abs_gamma"], "%.5f"), env["n_pairs"]))
    print("  |G| at wall       %s  <- %s, z = %.6f m"
          % (num(env["extrap_abs_gamma"], "%.5f"), env["extrap_label"],
             env["extrap_z"]))
    print("                    EXTRAPOLATION %.3f mm past the last z_bar, not a"
          " fit of the model"
          % ((env["extrap_distance_m"] or 0.0) * 1e3))
    print("  alpha_a (ln|a|)   %s +- %s 1/m"
          % (num(env["alpha_a"]), sigma(env["alpha_a_se"], env["alpha_a_dof"])))
    print("  alpha_b (ln|b|)   %s +- %s 1/m"
          % (num(env["alpha_b"]), sigma(env["alpha_b_se"], env["alpha_b_dof"])))
    bracket = env.get("alpha_bracket")
    if bracket is None:
        print("  bracket           n/a (needs both alpha_a and alpha_b)")
    else:
        fitted = ("%.6f 1/m" % res["alpha"] if res.get("alpha_reported")
                  else "NOT REPORTED by the fit")
        verdict = ("INSIDE" if res.get("alpha_reported")
                   and bracket[0] <= res["alpha"] <= bracket[1] else "OUTSIDE")
        print("  bracket           %.6f .. %.6f 1/m; fitted alpha %s -> %s"
              % (bracket[0], bracket[1], fitted, verdict))
    # One number the envelope can check WITHOUT sharing anything with the fit:
    # the intercept of |G_local| vs z_bar is the model-free |G| at the
    # REFERENCE plane (z = 0), i.e. the fit's own |gamma_ref|.  A consistency
    # reading, not a gate.
    ref_env, ref_fit = env.get("intercept_abs_gamma"), res.get("abs_gamma")
    if ref_env is None or ref_fit in (None, 0.0):
        print("  CONSISTENCY       n/a (no model-free intercept on this record)")
    else:
        print("  CONSISTENCY       |G| at the reference plane: model-free %s vs"
              " fitted |gamma_ref| %s -> %+.1f%%  (not a gate)"
              % (num(ref_env, "%.5f"), num(ref_fit, "%.5f"),
                 100.0 * (ref_env - ref_fit) / ref_fit))
    print("  The envelope block is the reading that does not use the fit.  The"
          " |G_wall|")
    print("  gate is a band on alpha (WARNING above): compare that band with the"
          " bracket")
    print("  here, not with the |G_wall| row it labels.")
    sys.stdout.flush()


def _print_reference_plane_note(res):
    """Which |G| row is the measurement, and why the other one is small.

    The two-wave fit models the voltage on ABSOLUTE z, so its ``gamma`` is
    referred to the first station plane (z = 0), ``L = wall_x`` away from the
    wall it is supposed to measure.  Over that distance the amplitude carries
    ``exp(-2*alpha*L)``, so ``|G_ref| = |G_wall| * exp(-2*alpha*L)`` by
    construction: it is |G_wall| MULTIPLIED by a fitted decay, not an
    independent reading.  It is small only because of that exponent.
    """
    alpha = res.get("alpha")
    wall_x = res.get("wall_x")
    g_wall = res.get("abs_gamma_wall")
    g_ref = res.get("abs_gamma")
    if None in (alpha, wall_x, g_wall, g_ref):
        return
    deembed = float(np.exp(-2.0 * float(alpha) * float(wall_x)))
    print("")
    print("  -- what the |G_ref| row is: a REFERENCE PLANE, not a second reading --")
    print("  |G_ref| = |G_wall| * exp(-2*alpha*L) = %.6f * exp(-2*%.6f*%.6f)"
          % (g_wall, float(alpha), float(wall_x)))
    print("          = %.6f * %.6f = %.6f" % (g_wall, deembed, g_ref))
    print("  L = wall_x = %.6f m is the distance from the reference plane (z = 0)"
          % float(wall_x))
    print("  to the PEC wall.  |G_ref| is SMALL ONLY because it is referred to a")
    print("  plane L away through the FITTED alpha.  The reflection reading is")
    print("  |G_wall| = %.6f at the wall, and that is the row the gate reads."
          % g_wall)
    sys.stdout.flush()


def _print_residual_spectrum(planes, *, j_centre, n_sub, n_wave=2):
    """What the ``n_wave``-wave fit LEFT BEHIND, scanned in axial wavenumber.

    The direct three-wave test is unavailable: ``emfit.ports.fit_line`` refuses
    ``n_wave`` outside (1, 2) (emfit/ports.py:1109-1111) and emfit/ is not
    edited for this harness, so the left-over is projected onto
    ``exp(+1j*B*z)`` instead of refitted -- ``plane_voltage.residual_spectrum``
    does the arithmetic and states the reading.
    """
    z = np.asarray(planes["plane_station_x"], dtype=float).ravel()
    v = plane_voltage(planes, j_centre=j_centre, n_sub=n_sub)
    spec = residual_spectrum(z, v, n_wave=n_wave)
    print("")
    print("  -- residual spectrum: what the %d-wave fit left behind, scanned in B --"
          % spec["n_wave"])
    print("  fit              beta %.4f rad/m, alpha %.6f 1/m; residual rms %.3e"
          " of |V| rms %.3e"
          % (spec["beta"], spec["alpha"], spec["residual_rms"], spec["v_rms"]))
    print("  grid             B %g .. %g rad/m in %d steps (0 .. 2*beta); axial"
          " resolution 2*pi/span = %.4f rad/m"
          % (spec["b_first"], spec["b_last"], spec["n_trials"],
             spec["resolution"]))
    print("  top local maxima (coherence = |<e^{iBz}, r>| / (||e|| * ||r||))")
    if not spec["peaks"]:
        print("                   none (the residual is zero or has no interior"
              " maximum)")
    for peak in spec["peaks"]:
        wl, ratio = peak["wavelength_m"], peak["B_over_beta"]
        print("                   B %9.4f rad/m  coherence %.4f  wavelength %s mm"
              "  (B/beta %s)"
              % (peak["B"], peak["coherence"],
                 "    n/a" if wl is None else "%8.4f" % (wl * 1e3),
                 "n/a" if ratio is None else "%+.3f" % ratio))
    print("  axial band       |B| <= 2*(2*pi/span) = %.4f rad/m: coherence %.4f"
          % (spec["band_b_max"], spec["coh_low"]))
    print("                   outside that band: coherence %.4f" % spec["coh_out"])
    print("  READING          %s" % spec["reading"])
    print("                   (reading threshold coherence >= %.2f -- a reading,"
          " NOT one of the three Stage-0 gates)"
          % spec["reading_min_coherence"])
    sys.stdout.flush()
    return spec


def _write_json(path, payload):
    if path is None:
        return None
    directory = os.path.dirname(os.path.abspath(path))
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True, default=float)
    return path


def run_from_planes(planes, *, j_centre, n_sub, wall_x, source):
    res = gamma_from_planes(planes, j_centre=j_centre, n_sub=n_sub,
                            wall_x=wall_x)
    print("geometry source: %s" % source)
    verdicts = _verdicts(res) if wall_x is not None else {}
    _print_result(res, verdicts)
    _print_model_free(res)
    _print_reference_plane_note(res)
    sys.stdout.flush()
    return res, verdicts


def run_stage0(*, out_json=None, nsteps=None, planes_path=None):
    print("=" * 78)
    print("STAGE 0 -- closed PEC box, exact answer |Gamma| = 1.0000")
    print("This run is the measurement; the gates printed below are the")
    print("acceptance thresholds, not results.")
    # The box is RESOLVED, never typed: this is prod1's own call.
    resolved = resolved_box()
    cfg = cfg_from_resolved(resolved)
    nx, ny, nz, cells = check_production_mesh(cfg, resolved)
    print("box: boxstudy._resolve(%r, smoke=False) -> nx %d ny %d nz %d = %d"
          " cells; j_centre %d, ix_port %d, cell %r m, eps_r %r"
          % (resolved["variant"], nx, ny, nz, cells, int(resolved["j_centre"]),
             int(resolved["ix_port"]), resolved["cell"], cfg["eps_r"]))
    check_against_prod1_dump(cfg)
    steps = int(nsteps if nsteps else cfg["nsteps"])
    if nsteps and steps != int(cfg["nsteps"]):
        # SMOKE: wiring only.  A shorter record is a DIFFERENT tone (the DFT
        # bin is k/(n_acc*dt)), so this cannot be a Stage-0 verdict.  n_warm
        # follows nsteps//4 here so the ramp still completes inside the run.
        cfg["nsteps"] = steps
        cfg["n_warm"] = max(1, steps // 4)
        print("SMOKE: nsteps %d (not prod1's %d), n_warm %d -> the analysed tone"
              " is NOT prod1's 5.827786408 GHz; wiring only, not a verdict"
              % (steps, int(resolved["warm"]) + int(resolved["acc"]),
                 cfg["n_warm"]))
    print("mesh %d x %d x %d = %d cells, %d steps -> %.0f s at %.3e cell-steps/s"
          % (nx, ny, nz, cells, steps, cells * steps / CELL_STEPS_PER_S,
             CELL_STEPS_PER_S))
    print("=" * 78)
    sys.stdout.flush()

    import emfit.studies as S                     # lazy: needs the kernel

    planes_path = _resolve(planes_path or DEFAULT_PLANES_NPZ)
    if not planes_path.endswith(".npz"):
        planes_path += ".npz"

    record = {}
    real_pml = neutralise_emfit_layer(S, record)
    previous = os.environ.get(S.BIN_DUMP_ENV)
    os.environ[S.BIN_DUMP_ENV] = planes_path
    started = time.time()
    try:
        wave = S.microstrip_wave(**cfg)
    finally:
        S.PML = real_pml
        if previous is None:
            os.environ.pop(S.BIN_DUMP_ENV, None)
        else:
            os.environ[S.BIN_DUMP_ENV] = previous
    elapsed = time.time() - started

    print("solver returned in %.1f s" % elapsed)
    print("layer: studies asked for walls=%r (realised %r, axes %r)"
          % (record.get("requested_walls"), record.get("realised_walls"),
             record.get("realised_axes")))
    print("layer: sigma_max %r -> 0.0; max |sigma_e| %.6g -> %.6g;"
          " max |sigma_m| %.6g -> %.6g"
          % (record.get("sigma_max_before"),
             record.get("sigma_e_abs_max_before", 0.0),
             record.get("sigma_e_abs_max_after", 0.0),
             record.get("sigma_m_abs_max_before", 0.0),
             record.get("sigma_m_abs_max_after", 0.0)))
    print("layer: max |damping - 1| = %r  (0.0 => damp_e/damp_h are exact"
          " no-ops; all six faces keep their PEC default)"
          % (record.get("damping_factor_abs_dev"),))
    print("plane dump: %s" % planes_path)
    sys.stdout.flush()

    geometry = dict(wave.geometry)
    realised = (int(geometry["nx"]), int(geometry["ny"]), int(geometry["nz"]))
    assert realised == (nx, ny, nz), (
        "the solver BUILT %r, the resolved box was %r" % (realised, (nx, ny, nz)))
    planes = _load_planes(planes_path)
    got_shape = tuple(int(v) for v in np.asarray(planes["plane_Ez"]).shape)
    assert got_shape == PROD1_PLANE_SHAPE, (
        "this run's plane_Ez %r != prod1's %r (n_stations %d, ny+1 %d, nz %d)"
        % (got_shape, PROD1_PLANE_SHAPE, int(cfg["n_stations"]), ny + 1, nz))
    print("realised: geometry %r, plane_Ez %r (prod1's %r)"
          % (realised, got_shape, PROD1_PLANE_SHAPE))
    res, verdicts = run_from_planes(
        planes,
        j_centre=int(geometry["j_centre"]),
        n_sub=int(geometry["n_sub"]),
        wall_x=float(geometry["length"]),
        source="emfit.studies.microstrip_wave geometry dict (j_centre, n_sub,"
               " length = nx*cell)")

    payload = dict(stage="0-closed-PEC-box", mesh=geometry, nsteps=steps,
                   cells=cells, wall_clock_s=elapsed, layer=record,
                   planes_path=planes_path, result=res, verdicts=verdicts,
                   thresholds=dict(abs_gamma_tol=ABS_GAMMA_TOL,
                                   residual_one_wave_max=RESIDUAL_ONE_WAVE_MAX,
                                   phase_tol_deg=PHASE_TOL_DEG))
    written = _write_json(out_json, payload)
    print("json: %s" % written)
    return 0 if all(verdicts.values()) else 1


def _drive_off_stepper(S, cutoff):
    """``FITStepper`` subclass whose DRIVE is cut at step *cutoff*.

    Why a subclass and not a studies keyword: ``drive`` is a scalar
    (studies.py:2731) and the loop rebuilds ``drive_now = drive*ramp*sin(...)``
    every step (studies.py:4023-4033), so there is no per-step source scale to
    turn off.  What IS per-step is ``stepper.step(current)`` (studies.py:4034),
    and ``j`` is a pure source term inside the update -- ``ce = ce - j``
    (evolve.py:89-90) -- so ``j=None`` is BIT-EXACTLY a zero drive, not an
    approximation of one.

    ``self.n`` is the loop index at entry: ``FITStepper.step`` increments it
    after the update (evolve.py:573-575) and the loop drives with the same
    ``n`` (studies.py:4029), so the cut lands exactly between step
    ``cutoff - 1`` (last driven) and ``cutoff`` (first free).

    Installed as the module-global ``studies.FITStepper`` -- the same
    driver-level hook precedent as ``neutralise_emfit_layer`` for ``studies.PML``
    (studies.py:56 imports the name, studies.py:3354 calls it).
    """
    base = S.FITStepper

    class DriveOff(base):
        def step(self, j=None):
            if self.n >= cutoff:
                j = None
            return base.step(self, j)

    DriveOff.__name__ = "DriveOffFITStepper"
    return DriveOff


def _make_energy_logger(handle):
    """``frame_callback`` writing (step, t, U) -- the DOCUMENTED per-step hook
    (studies.py:2813-2817, called at studies.py:4049-4050), so no monkeypatch.

    ``stepper.n`` is already incremented and ``stepper.time`` already advanced
    when the callback runs (evolve.py:573-575), so the row written is the step
    just taken; the step index is written 0-based to line up with ``cutoff``.
    Flushed every step: a killed run still leaves the tail it reached.
    """
    def frame(stepper):
        handle.write("%d,%.17g,%.17g\n"
                     % (int(stepper.n) - 1, float(stepper.time),
                        float(stepper.energy())))
        handle.flush()

    return frame


def _stage0_alpha(path=None):
    """The alpha the Stage-0 fit reported, read back from its json.

    The ringdown is only a check if it uses the SAME fit's alpha: fitting the
    plane dump a second time here would compare two different records, and a
    disagreement could then be about the fit rather than about the decay.
    Returns ``(alpha_or_None, path)`` -- ``None`` means there is no record to
    read, which ``_print_ringdown`` prints as an undecidable verdict instead of
    substituting a number.
    """
    path = _resolve(path or DEFAULT_OUT_JSON)
    if not os.path.exists(path):
        return None, path
    try:
        with open(path, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except (OSError, ValueError):
        return None, path
    result = payload.get("result") if isinstance(payload, dict) else None
    if not isinstance(result, dict) or result.get("alpha_reported") is False:
        return None, path
    try:
        return float(result["alpha"]), path
    except (KeyError, TypeError, ValueError):
        return None, path


def _ringdown_analysis(steps, times, energies, *, cutoff, alpha_fit,
                       window=RINGDOWN_WINDOW):
    """Log-linear slope of U vs step on the tail; two windows.

    ``U`` of a wave ``exp(-alpha*z)`` travelling at ``c`` decays as
    ``exp(-2*alpha*c*t)``, so a slope of ``s`` per step is
    ``alpha = -s/(2*c*dt)``: the fit's alpha can be checked against the energy
    WITHOUT ever looking at the standing-wave pattern again.
    """
    out = dict(cutoff=int(cutoff), window=int(window), n_samples=int(steps.size),
               tail_samples=0, dt_s=None, u_cutoff=None, u_end=None,
               u_ratio=None, amp_ratio=None,
               slope_all=None, slope_all_se=None, alpha_all=None,
               slope_last=None, slope_last_se=None, alpha_last=None,
               windows_coincide=None, slope_predicted=None,
               alpha_predicted=None, alpha_ratio=None,
               rel_spread=None, flat=None, verdict=None)
    tail = steps >= cutoff
    n_tail = int(tail.sum())
    out["tail_samples"] = n_tail
    if n_tail < 3:
        return out
    s = steps[tail].astype(float)
    u = energies[tail].astype(float)
    span_steps = float(steps[-1] - steps[0])
    if span_steps <= 0.0:
        return out
    dt = float(times[-1] - times[0]) / span_steps
    out["dt_s"] = dt
    out["u_cutoff"] = float(u[0])
    out["u_end"] = float(u[-1])
    if u[0] != 0.0:
        out["u_ratio"] = float(u[-1] / u[0])
        out["amp_ratio"] = float(np.sqrt(max(0.0, u[-1] / u[0])))

    def _fit(x, y):
        good = y > 0.0
        if int(good.sum()) < 2:
            return None, None, None
        return _lsq_line(x[good], np.log(y[good]))

    slope_all, intercept_all, se_all = _fit(s, u)
    last = min(int(window), n_tail)
    slope_last, _, se_last = _fit(s[-last:], u[-last:])
    out["slope_all"], out["slope_all_se"] = slope_all, se_all
    out["slope_last"], out["slope_last_se"] = slope_last, se_last
    out["windows_coincide"] = bool(n_tail == last)
    for key, slope in (("alpha_all", slope_all), ("alpha_last", slope_last)):
        if slope is not None and dt > 0.0:
            out[key] = float(-slope / (2.0 * C0 * dt))
    # -- the verdict, from the record's OWN numbers ------------------------
    # rel_spread is the largest departure of U from the log-linear trend that
    # was just fitted to this same tail: it is the size of change this record
    # cannot resolve.  If U(end)/U(cutoff) sits inside it there is no decay to
    # explain; if the energy falls by more than that, the loss is real; if it
    # rises, the drive cut did not take and the record decides nothing.
    if slope_all is not None and intercept_all is not None:
        trend = np.exp(intercept_all + slope_all * s)
        with np.errstate(divide="ignore", invalid="ignore"):
            dev = np.abs(u / trend - 1.0)
        dev = dev[np.isfinite(dev)]
        if dev.size:
            out["rel_spread"] = float(dev.max())
    if out["u_ratio"] is not None and out["rel_spread"] is not None:
        flat = abs(float(out["u_ratio"]) - 1.0) <= out["rel_spread"]
        out["flat"] = bool(flat)
        if flat:
            out["verdict"] = "LOSSLESS"
        elif float(out["u_ratio"]) > 1.0:
            out["verdict"] = "HOOK FAILED"
        else:
            out["verdict"] = "SINK"
    if alpha_fit is None:
        return out                    # measured, but nothing to compare with
    out["alpha_predicted"] = float(alpha_fit)
    out["slope_predicted"] = float(-2.0 * alpha_fit * C0 * dt)
    if out["alpha_all"] is not None and float(alpha_fit) != 0.0:
        # Printed as an UPPER BOUND on the loss the energy budget allows, never
        # as a gate: alpha_all is one exponential fitted to a record that need
        # not be one exponential.
        out["alpha_ratio"] = float(out["alpha_all"] / float(alpha_fit))
    return out


def _print_ringdown(analysis):
    def num(value, spec="%.6e"):
        return "n/a" if value is None else spec % value

    print("  energy U(cutoff)  %s J   U(end) %s J   U(end)/U(cutoff) %s"
          % (num(analysis["u_cutoff"]), num(analysis["u_end"]),
             num(analysis["u_ratio"])))
    print("  amplitude ratio   sqrt(U(end)/U(cutoff)) = %s"
          % num(analysis["amp_ratio"]))
    print("  dt               %s s (from the logged clock)" % num(analysis["dt_s"]))
    print("  ln U vs step     whole tail (%d steps from %d):  %s +- %s /step"
          " -> alpha %s 1/m"
          % (analysis["tail_samples"], analysis["cutoff"],
             num(analysis["slope_all"], "%.6e"),
             num(analysis["slope_all_se"], "%.3e"),
             num(analysis["alpha_all"], "%.6f")))
    print("                   last %d steps: %s +- %s /step -> alpha %s 1/m"
          % (analysis["window"], num(analysis["slope_last"], "%.6e"),
             num(analysis["slope_last_se"], "%.3e"),
             num(analysis["alpha_last"], "%.6f")))
    if analysis["windows_coincide"]:
        print("                   the two windows COINCIDE here"
              " (nsteps = cutoff + %d): one" % analysis["window"])
        print("                   number, not two independent checks.")
    print("  the fit's alpha  %s 1/m would decay U as exp(-2*alpha*c*dt*step) ="
          " %s /step"
          % (num(analysis["alpha_predicted"], "%.6f"),
             num(analysis["slope_predicted"], "%.6e")))
    if analysis["flat"] is None:
        print("  flatness test    n/a: no tail energy ratio to test")
    else:
        print("  flatness test    |U(end)/U(cutoff) - 1| = %s vs this record's own"
              " scatter %s -> %s"
              % (num(abs(analysis["u_ratio"] - 1.0), "%.3e"),
                 num(analysis["rel_spread"], "%.3e"),
                 "FLAT" if analysis["flat"] else "NOT FLAT"))
    verdict = analysis["verdict"]
    if verdict is None:
        print("  RINGDOWN VERDICT: undecidable from this record"
              " (no usable tail energy).")
        return
    if verdict == "LOSSLESS":
        print("  RINGDOWN VERDICT: LOSSLESS -- the stored energy is FLAT with"
              " the drive")
        print("                   off, so alpha is a fit artefact of the standing"
              " wave, not a loss.")
    elif verdict == "SINK":
        print("  RINGDOWN VERDICT: SINK -- the stored energy FALLS with the"
              " drive off, so")
        print("                   the loss the fit calls alpha is REAL loss.")
    else:
        print("  RINGDOWN VERDICT: HOOK FAILED -- the stored energy RISES with"
              " the drive")
        print("                   off, so the drive was not actually cut: this"
              " record decides nothing.")
    if analysis["alpha_ratio"] is None:
        print("  alpha ratio      n/a (no alpha to compare against)")
        return
    print("  alpha ratio      measured/predicted = %s -- UPPER BOUND ONLY, never"
          " a gate:"
          % num(analysis["alpha_ratio"], "%.3f"))
    print("                   the fit's alpha %s 1/m would decay U as"
          " exp(-2*alpha*c*dt*step) = %s /step"
          % (num(analysis["alpha_predicted"], "%.6f"),
             num(analysis["slope_predicted"])))


def _print_tail_stations(wave, *, wall_x, n_acc):
    """Ordinary station fit on the DFT window that ends the run."""
    z = getattr(wave, "station_x", None)
    v = getattr(wave, "v_stations", None)
    print("  station DFT       last %d steps (drive already off): %s"
          % (n_acc, "not measured" if z is None or v is None
             else "%d stations" % np.asarray(v).size))
    if z is None or v is None:
        return None
    if wall_x is None or np.asarray(v).size < 3:
        return None
    columns = np.asarray(v, dtype=complex).reshape(-1, 1)
    res = gamma_from_planes({"plane_Ez": columns.reshape(-1, 1, 1),
                             "plane_station_x": np.asarray(z, dtype=float)},
                            j_centre=0, n_sub=1, wall_x=wall_x)
    print("                    beta %s rad/m, alpha %s 1/m, |A| %s, |B| %s"
          % ("%.4f" % res["beta"],
             "n/a" if not res["alpha_reported"] else "%.4f" % res["alpha"],
             "%.4e" % res["amp_forward"], "%.4e" % res["amp_backward"]))
    print("                    |G_ref| %.6f, |G_wall| %.6f, two-wave residual"
          " %.6f"
          % (res["abs_gamma"], res["abs_gamma_wall"], res["residual_two_wave"]))
    print("                    This is the TRANSIENT tail, not a reflection"
          " measurement:")
    print("                    no PASS/FAIL is attached to it.")
    return res


def run_ringdown(*, out_json=None, nsteps=None, csv_path=None,
                 alpha_path=None, alpha_fit=None):
    """Stage 0 with the drive CUT at ``n_warm``: does the stored energy fall at
    the rate the fitted alpha implies?

    Same box, same steps, same flattened PML as the Stage-0 measurement; the
    ONLY change is that the drive stops at step ``n_warm`` (2400 of 3750).  The
    energy is the stepper's own invariant (evolve.py:579), logged every step.
    """
    print("=" * 78)
    print("RINGDOWN -- same box and steps as Stage 0, the drive CUT at n_warm")
    print("If the loss the fit calls alpha is real loss, the stored energy")
    print("must fall as exp(-2*alpha*c*t) with the drive gone.  If it does")
    print("not, alpha is a fit artefact of a standing wave, not a loss.")
    resolved = resolved_box()
    cfg = cfg_from_resolved(resolved)
    nx, ny, nz, cells = check_production_mesh(cfg, resolved)
    print("box: boxstudy._resolve(%r, smoke=False) -> nx %d ny %d nz %d = %d"
          " cells" % (resolved["variant"], nx, ny, nz, cells))
    steps = int(nsteps if nsteps else cfg["nsteps"])
    if nsteps and steps != int(cfg["nsteps"]):
        cfg["nsteps"] = steps
        cfg["n_warm"] = max(1, steps // 4)
        print("SMOKE: nsteps %d (not prod1's %d), n_warm %d -> the analysed tone"
              " is NOT prod1's; wiring only, not a verdict"
              % (steps, int(resolved["warm"]) + int(resolved["acc"]),
                 cfg["n_warm"]))
    cutoff = int(cfg["n_warm"])
    cfg["plane_capture"] = False          # the dump is not needed for a ringdown
    print("drive off at step %d of %d (%d tail steps); plane dump off,"
          " audit/ckpt off" % (cutoff, steps, steps - cutoff))
    # Resolved BEFORE the solve, so a missing record is visible in the first
    # seconds rather than after the run.
    if alpha_fit is None:
        alpha_fit, alpha_src = _stage0_alpha(alpha_path)
        if alpha_fit is None:
            print("alpha to check against: NONE (%s) -> the decay is measured,"
                  " the verdict is UNDECIDABLE" % alpha_src)
        else:
            print("alpha to check against: %.6f 1/m, read from %s"
                  % (alpha_fit, alpha_src))
    else:
        print("alpha to check against: %.6f 1/m from --alpha (NOT the Stage-0"
              " record)" % alpha_fit)
    print("=" * 78)
    sys.stdout.flush()

    import emfit.studies as S                     # lazy: needs the kernel

    csv_out = _resolve(csv_path or DEFAULT_RINGDOWN_CSV)
    os.makedirs(os.path.dirname(os.path.abspath(csv_out)), exist_ok=True)
    record = {}
    real_pml = neutralise_emfit_layer(S, record)
    real_stepper = S.FITStepper
    handle = open(csv_out, "w", encoding="utf-8")
    handle.write("step,t_s,energy_J\n")
    cfg["frame_callback"] = _make_energy_logger(handle)
    started = time.time()
    try:
        S.FITStepper = _drive_off_stepper(S, cutoff)
        try:
            wave = S.microstrip_wave(**cfg)
        finally:
            S.FITStepper = real_stepper
    finally:
        S.PML = real_pml
        handle.close()
    elapsed = time.time() - started

    print("solver returned in %.1f s" % elapsed)
    print("layer: walls realised %r, max |sigma_e| %.6g -> %.6g,"
          " max |damping - 1| = %r"
          % (record.get("realised_walls"),
             record.get("sigma_e_abs_max_before", 0.0),
             record.get("sigma_e_abs_max_after", 0.0),
             record.get("damping_factor_abs_dev")))
    print("energy log: %s (step,t_s,energy_J; step is 0-based)" % csv_out)

    geometry = dict(wave.geometry)
    wall_x = float(geometry["length"])
    data = np.loadtxt(csv_out, delimiter=",", skiprows=1, ndmin=2)
    if data.size == 0:
        print("energy log is EMPTY: nothing to analyse")
        return 1
    analysis = _ringdown_analysis(data[:, 0].astype(int), data[:, 1],
                                 data[:, 2], cutoff=cutoff,
                                 alpha_fit=alpha_fit)
    print("-" * 78)
    _print_ringdown(analysis)
    print("-" * 78)
    station = _print_tail_stations(wave, wall_x=wall_x,
                                   n_acc=steps - cutoff)

    payload = dict(stage="ringdown", mesh=geometry, nsteps=steps, cells=cells,
                   cutoff=cutoff, wall_clock_s=elapsed, layer=record,
                   energy_csv=csv_out, analysis=analysis,
                   tail_stations=station, verdicts={})
    written = _write_json(out_json, payload)
    print("json: %s" % written)
    return 0 if analysis["verdict"] in ("LOSSLESS", "SINK") else 1


def run_load(path, *, j_centre=None, n_sub=None, wall_x=None, out_json=None,
             spectrum=False):
    planes = _load_planes(path)
    ez = np.asarray(planes["plane_Ez"])
    if ez.ndim != 3:
        raise SystemExit("plane_Ez must be (n_plane, nyn, nz), got %r" % (ez.shape,))
    n_plane, nyn, nz = ez.shape

    if j_centre is None:
        j_centre = (nyn - 1) // 2
        source = ("shape fallback j_centre=(nyn-1)//2=%d; n_sub from --n-sub"
                  % j_centre)
    else:
        source = "explicit --j-centre/--n-sub/--wall-x"
    if n_sub is None:
        raise SystemExit("--n-sub is required for --load (the dump does not "
                         "carry the substrate layer count)")
    if not 0 <= j_centre < nyn:
        raise SystemExit("j_centre=%d outside %d y node layers" % (j_centre, nyn))
    if not 1 <= n_sub <= nz:
        raise SystemExit("n_sub=%d outside %d z cells" % (n_sub, nz))

    print("=" * 78)
    print("LOAD-ONLY: re-fitting an existing plane dump (%s)" % path)
    print("This exercises the adapter on a real dump and prints exactly the")
    print("numbers the solve would: the dump IS the station-plane data, so the")
    print("verdicts below are the Stage-0 verdicts for the geometry that produced")
    print("it (there is no weaker \"geometry control\" reading of these rows).")
    print("plane_Ez %r, f=%r" % (ez.shape, planes.get("plane_f")))
    for key in ("plane_capture", "plane_n_samples", "plane_convention"):
        if key in planes:
            value = planes[key]
            print("  %-18s %r" % (key, value.item() if hasattr(value, "item")
                                  else value))
    print("=" * 78)
    res, verdicts = run_from_planes(planes, j_centre=j_centre, n_sub=n_sub,
                                    wall_x=wall_x, source=source)
    spec = None
    if spectrum:
        spec = _print_residual_spectrum(planes, j_centre=j_centre, n_sub=n_sub)
    payload = dict(stage="load", path=path, result=res, verdicts=verdicts,
                   residual_spectrum=spec,
                   thresholds=dict(abs_gamma_tol=ABS_GAMMA_TOL,
                                   residual_one_wave_max=RESIDUAL_ONE_WAVE_MAX,
                                   phase_tol_deg=PHASE_TOL_DEG))
    written = _write_json(out_json, payload)
    if written:
        print("json: %s" % written)
    return 0 if all(verdicts.values()) else 1


# ---------------------------------------------------------------------------
# selftest: synthetic, no solve, no kernel
# ---------------------------------------------------------------------------

def _planes_from_columns(columns):
    """(n_station, n_col) complex -> minimal plane dict with one y column."""
    columns = np.asarray(columns, dtype=complex)
    ez = columns.reshape(columns.shape[0], 1, columns.shape[1])
    n = columns.shape[0]
    z = np.linspace(PRODUCTION_MESH["x_first"], PRODUCTION_MESH["x_last"], n)
    return {"plane_Ez": ez, "plane_station_x": z}


def selftest():
    failures = [0]

    def report(name, ok, detail):
        print("%s %-52s %s" % ("PASS" if ok else "FAIL", name, detail))
        if not ok:
            failures[0] += 1

    # 1 -- adapter indexing: only the j_centre column, only cells 0..n_sub-1.
    rng = np.random.default_rng(20261201)
    ez = rng.normal(size=(5, 7, 9)) + 1j * rng.normal(size=(5, 7, 9))
    inject = rng.normal(size=(5, 4)) + 1j * rng.normal(size=(5, 4))
    ez[:, 3, :4] = inject
    v = plane_voltage({"plane_Ez": ez}, j_centre=3, n_sub=4)
    err = float(np.max(np.abs(v - inject.sum(axis=1))))
    ez2 = ez.copy()
    ez2[:, :3, :] += 7.0
    ez2[:, 4:, :] *= -2.0
    ez2[:, 3, 4:] = 1.0e3
    drift = float(np.max(np.abs(
        plane_voltage({"plane_Ez": ez2}, j_centre=3, n_sub=4) - v)))
    report("1 adapter indexing (column j, cells 0..n_sub-1, no dz)",
           err == 0.0 and drift == 0.0,
           "max|v-injected|=%.1e, other-entry drift=%.1e" % (err, drift))

    z = np.linspace(PRODUCTION_MESH["x_first"], PRODUCTION_MESH["x_last"],
                    PRODUCTION_MESH["n_stations"])
    beta_t = 232.0
    wall_x = float(z[-1]) + 2.0e-3

    # 2 -- PEC short: gamma(wall) == -1 exactly (the Stage-0 anchor).
    v_short = (np.exp(-1j * beta_t * z)
               - np.exp(-2j * beta_t * wall_x) * np.exp(+1j * beta_t * z))
    res = gamma_from_planes(_planes_from_columns(v_short[:, None]),
                            j_centre=0, n_sub=1, wall_x=wall_x)
    d_abs = abs(res["abs_gamma_wall"] - 1.0)
    d_ph = abs(abs(res["phase_deg_wall"]) - 180.0)
    report("2 PEC short: |gamma_wall| = 1, phase = +-180",
           d_abs < 1e-9 and d_ph < 1e-6,
           "| |G|-1 |=%.2e, |phase|-180=%.2e deg, resid=%.2e"
           % (d_abs, d_ph, res["residual_two_wave"]))

    # 3 -- travelling wave: |gamma| = 0 (the Stage-1 / PML anchor).
    v_trav = np.exp(-1j * beta_t * z)
    res = gamma_from_planes(_planes_from_columns(v_trav[:, None]),
                            j_centre=0, n_sub=1, wall_x=wall_x)
    report("3 travelling wave: |gamma| = 0",
           res["abs_gamma"] < 1e-9 and res["abs_gamma_wall"] < 1e-9,
           "|G|=%.2e, |G_wall|=%.2e, beta=%.4f"
           % (res["abs_gamma"], res["abs_gamma_wall"], res["beta"]))

    # 4 -- a known partial reflection (0.3447) with a known phase.
    rho_t, ang_t = 0.3447, 2.1
    v_part = (np.exp(-1j * beta_t * z)
              + rho_t * np.exp(1j * ang_t) * np.exp(+1j * beta_t * z))
    res = gamma_from_planes(_planes_from_columns(v_part[:, None]),
                            j_centre=0, n_sub=1, wall_x=wall_x)
    g_wall_exact = rho_t * np.exp(1j * (ang_t + 2.0 * beta_t * wall_x))
    d_ang = abs(np.angle(np.exp(1j * (res["phase_deg_wall"] * np.pi / 180.0))
                         / np.exp(1j * np.angle(g_wall_exact)))) * 180.0 / np.pi
    report("4 known 0.3447 recovered + wall phase exact",
           abs(res["abs_gamma"] - rho_t) < 1e-4 and d_ang < 1e-6,
           "|G|=%.6f (exact %.4f), wall-phase err=%.2e deg"
           % (res["abs_gamma"], rho_t, d_ang))

    # 5 -- a z-dependent contribution OUTSIDE the substrate moves |gamma|:
    # the weighting convention is not a free choice.  The stage-0 answer is
    # |gamma_wall| = 1 on cells 0..n_sub-1; cell n_sub then carries a forward
    # wave at 15% of the line amplitude, which a n_sub+1 column would eat.
    extra = 0.15 * np.exp(-1j * beta_t * z)
    res_ok = gamma_from_planes(
        _planes_from_columns(np.column_stack([v_short, np.zeros_like(z)])),
        j_centre=0, n_sub=1, wall_x=wall_x)
    res_bad = gamma_from_planes(
        _planes_from_columns(np.column_stack([v_short, extra])),
        j_centre=0, n_sub=2, wall_x=wall_x)
    move = abs(res_bad["abs_gamma_wall"] - res_ok["abs_gamma_wall"])
    report("5 wrong z-extent (n_sub+1) caught by the 2% gate",
           abs(res_ok["abs_gamma_wall"] - 1.0) < 1e-9 and move > ABS_GAMMA_TOL,
           "n_sub: |G_wall|=%.6f, n_sub+1: %.6f, move=%.3f%%"
           % (res_ok["abs_gamma_wall"], res_bad["abs_gamma_wall"],
              100.0 * move))

    # 6 -- all-zero voltage surfaces a ValueError, not a nan.
    try:
        gamma_from_planes(_planes_from_columns(np.zeros(9, dtype=complex)[:, None]),
                          j_centre=0, n_sub=1, wall_x=wall_x)
        raised, detail = False, "no exception"
    except ValueError as exc:
        raised, detail = True, "ValueError: %s" % (str(exc)[:44],)
    report("6 all-zero voltages raise ValueError", raised, detail)

    # 7 -- no decay at all: with the drive off a passive box loses nothing, so
    # there is no loss to explain and an alpha the fit reports would be an
    # artefact.  The record is a constant plus a 1e-13 ripple, so the flatness
    # test has to resolve 1e-13: it compares U(end)/U(cutoff) with the record's
    # own departure from its fitted trend, and this is deterministic.
    n7 = 3750
    steps7 = np.arange(n7, dtype=float)
    times7 = steps7 * 1e-12
    a7 = _ringdown_analysis(steps7, times7, 1.0 + 1e-13 * np.sin(steps7),
                            cutoff=2400, alpha_fit=None)
    report("7 flat energy -> LOSSLESS (no decay, no loss)",
           a7["verdict"] == "LOSSLESS" and abs(a7["slope_all"]) < 1e-12,
           "verdict=%s, slope=%.2e/step, |U ratio-1|=%.1e vs scatter %.1e"
           % (a7["verdict"], a7["slope_all"],
              abs(a7["u_ratio"] - 1.0), a7["rel_spread"]))

    # 8 -- a REAL exponential decay: the energy route must give alpha back and
    # the verdict must be SINK (the loss the fit calls alpha is real loss).
    alpha8 = 3.0
    gamma8 = 2.0 * alpha8 * C0 * 1e-12
    a8 = _ringdown_analysis(steps7, times7, np.exp(-gamma8 * steps7),
                            cutoff=2400, alpha_fit=alpha8)
    report("8 exp(-2*alpha*c*t) -> SINK, alpha recovered from U",
           a8["verdict"] == "SINK" and a8["alpha_all"] is not None
           and abs(a8["alpha_all"] - alpha8) / alpha8 < 0.05,
           "verdict=%s, alpha_all=%.6f 1/m (true %.1f), alpha_ratio=%.6f"
           % (a8["verdict"], a8["alpha_all"], alpha8, a8["alpha_ratio"]))

    # 9 -- the same record with the sign flipped: stored energy RISING with the
    # drive off cannot happen in a passive box, so the drive cut did not take
    # and the record decides nothing about loss.
    a9 = _ringdown_analysis(steps7, times7, np.exp(+gamma8 * steps7),
                            cutoff=2400, alpha_fit=alpha8)
    report("9 energy rising -> HOOK FAILED (drive cut did not take)",
           a9["verdict"] == "HOOK FAILED",
           "verdict=%s, U(end)/U(cutoff)=%.4f" % (a9["verdict"], a9["u_ratio"]))

    # 10 -- two exponentials: the analysis still returns a rate, and the VALUE
    # is deliberately NOT asserted -- a two-mode decay is not one exponential
    # and the driver must not pretend it is.  What IS asserted is that the
    # machinery survives it and still reads a sink.
    u10 = 0.7 * np.exp(-1e-4 * steps7) + 0.3 * np.exp(-2e-3 * steps7)
    a10 = _ringdown_analysis(steps7, times7, u10, cutoff=2400, alpha_fit=alpha8)
    report("10 two-mode energy: rate measured, value not asserted",
           a10["alpha_all"] is not None and a10["verdict"] == "SINK",
           "alpha_all=%.4f 1/m, alpha_ratio=%.4f, verdict=%s"
           % (a10["alpha_all"], a10["alpha_ratio"], a10["verdict"]))

    # 11 -- the two printers that only exist on the SOLVE path, called for real
    # here on synthetic data, so a crash is caught in 2 s rather than 31 min
    # into a run.  The wave stand-in carries exactly the two attributes
    # _print_tail_stations reads (station_x, v_stations).
    print("  ---- 11 printer smoke: _print_ringdown + _print_tail_stations ----")
    _print_ringdown(a8)

    class _Wave(object):
        station_x = None
        v_stations = None

    wall11 = 0.11733333333333335
    z11 = np.linspace(PRODUCTION_MESH["x_first"], PRODUCTION_MESH["x_last"],
                      PRODUCTION_MESH["n_stations"])
    k11 = 3.0 + 1j * 232.0
    # PEC short at wall11 with alpha > 0 on both waves: the Stage-0 shape, so
    # |G_wall| = 1 and |G_ref| = exp(-2*alpha*L) < 1 -- the two rows the
    # reference-plane note explains.
    v11 = np.exp(-k11 * z11) - np.exp(-2.0 * k11 * wall11) * np.exp(+k11 * z11)
    wave11 = _Wave()
    wave11.station_x = z11
    wave11.v_stations = v11
    res11 = _print_tail_stations(wave11, wall_x=wall11, n_acc=1350)
    missing11 = _print_tail_stations(_Wave(), wall_x=wall11, n_acc=1350)
    report("11 printers run: ringdown + tail stations (+ missing attrs)",
           res11 is not None and abs(res11["abs_gamma_wall"] - 1.0) < 1e-6
           and missing11 is None,
           "|G_wall|=%.6f, missing-attribute branch -> %r"
           % (res11["abs_gamma_wall"], missing11))

    # 12 -- the writer and the reader of the two artefacts, without a solve:
    # _make_energy_logger is the frame_callback the run installs (one row per
    # step, header written by run_ringdown) and run_ringdown reads it back with
    # np.loadtxt(skiprows=1); the json path is _write_json -> json.load.
    csv12 = _resolve(os.path.join("tools", "host", "pml-validation", "out",
                                  "selftest_ringdown.csv"))
    json12 = _resolve(os.path.join("tools", "host", "pml-validation", "out",
                                   "selftest_ringdown.json"))

    class _Stepper(object):
        """``energy`` is a METHOD on the real stepper (evolve.py:579)."""
        def __init__(self):
            self.n = 1
            self.time = 0.0

        def energy(self):
            return float(np.exp(-gamma8 * (self.n - 1)))

    os.makedirs(os.path.dirname(csv12), exist_ok=True)
    handle12 = open(csv12, "w", encoding="utf-8")
    handle12.write("step,t_s,energy_J\n")
    logger12 = _make_energy_logger(handle12)
    stepper12 = _Stepper()
    for step in range(6):
        stepper12.n = step + 1
        stepper12.time = step * 1e-12
        logger12(stepper12)
    handle12.close()
    data12 = np.loadtxt(csv12, delimiter=",", skiprows=1, ndmin=2)
    a12 = _ringdown_analysis(data12[:, 0].astype(int), data12[:, 1],
                             data12[:, 2], cutoff=1, alpha_fit=alpha8)
    _write_json(json12, dict(stage="selftest", analysis=a12))
    with open(json12, "r", encoding="utf-8") as handle:
        back12 = json.load(handle)
    report("12 energy CSV + json round-trip (logger, loadtxt, json)",
           data12.shape == (6, 3)
           and np.array_equal(data12[:, 0].astype(int), np.arange(6))
           and back12["analysis"]["verdict"] == "SINK"
           and abs(back12["analysis"]["alpha_all"] - alpha8) < 1e-9,
           "%r rows, alpha_all=%.9f, json verdict=%s"
           % (data12.shape, a12["alpha_all"],
              back12["analysis"]["verdict"]))

    print("selftest: %d check(s) failed" % failures[0])
    return 0 if failures[0] == 0 else 1


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Stage-0 closed-PEC-box reflection validation.")
    parser.add_argument("--selftest", action="store_true",
                        help="run the twelve synthetic checks and exit")
    parser.add_argument("--load", metavar="PATH", default=None,
                        help="re-fit an existing plane dump instead of solving")
    parser.add_argument("--j-centre", type=int, default=None)
    parser.add_argument("--n-sub", type=int, default=None)
    parser.add_argument("--wall-x", type=float, default=None,
                        help="far PEC wall position [m] for the de-embedding")
    parser.add_argument("--out", metavar="PATH", default=None,
                        help="json output path")
    parser.add_argument("--nsteps", type=int, default=None,
                        help="override the resolved box's nsteps: SMOKE only"
                             " (a shorter record is a DIFFERENT DFT tone, so it"
                             " is wiring, not a Stage-0 verdict)")
    parser.add_argument("--planes", metavar="PATH", default=None,
                        help="where the solve should write the plane dump")
    parser.add_argument("--ringdown", action="store_true",
                        help="drive-cut energy-decay discriminator instead of"
                             " the Stage-0 measurement")
    parser.add_argument("--csv", metavar="PATH", default=None,
                        help="energy log path for --ringdown")
    parser.add_argument("--alpha", type=float, default=None,
                        help="alpha [1/m] the --ringdown is checked against"
                             " (default: read from the Stage-0 json)")
    parser.add_argument("--residual-spectrum", action="store_true",
                        help="--load only: scan what the two-wave fit left"
                             " behind in axial wavenumber (is alpha an"
                             " estimator artefact?)")
    args = parser.parse_args(argv)

    if args.selftest:
        return selftest()
    if args.ringdown:
        return run_ringdown(
            out_json=_resolve(args.out or DEFAULT_RINGDOWN_JSON),
            nsteps=args.nsteps, csv_path=args.csv, alpha_fit=args.alpha)
    if args.load:
        return run_load(_resolve(args.load), j_centre=args.j_centre,
                        n_sub=args.n_sub, wall_x=args.wall_x,
                        out_json=_resolve(args.out),
                        spectrum=args.residual_spectrum)
    return run_stage0(out_json=_resolve(args.out or DEFAULT_OUT_JSON),
                      nsteps=args.nsteps, planes_path=args.planes)


if __name__ == "__main__":
    sys.exit(main())
