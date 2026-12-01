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


from plane_voltage import gamma_from_planes, plane_voltage  # noqa: E402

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
    print("  residual          two-wave %.6f, one-wave %.6f"
          % (res["residual_two_wave"], res["residual_one_wave"]))
    print("  verdicts:")
    for key, ok in verdicts.items():
        row(key, "yes" if ok else "no", ok)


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


def run_load(path, *, j_centre=None, n_sub=None, wall_x=None, out_json=None):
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
    print("This exercises the adapter on a real dump.  It is a Stage-0 verdict")
    print("ONLY if that dump came from a closed PEC box; otherwise read it as")
    print("geometry control.  plane_Ez %r, f=%r"
          % (ez.shape, planes.get("plane_f")))
    for key in ("plane_capture", "plane_n_samples", "plane_convention"):
        if key in planes:
            value = planes[key]
            print("  %-18s %r" % (key, value.item() if hasattr(value, "item")
                                  else value))
    print("=" * 78)
    res, verdicts = run_from_planes(planes, j_centre=j_centre, n_sub=n_sub,
                                    wall_x=wall_x, source=source)
    payload = dict(stage="load", path=path, result=res, verdicts=verdicts,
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

    print("selftest: %d check(s) failed" % failures[0])
    return 0 if failures[0] == 0 else 1


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Stage-0 closed-PEC-box reflection validation.")
    parser.add_argument("--selftest", action="store_true",
                        help="run the six synthetic adapter checks and exit")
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
    args = parser.parse_args(argv)

    if args.selftest:
        return selftest()
    if args.load:
        return run_load(_resolve(args.load), j_centre=args.j_centre,
                        n_sub=args.n_sub, wall_x=args.wall_x,
                        out_json=_resolve(args.out))
    return run_stage0(out_json=_resolve(args.out or DEFAULT_OUT_JSON),
                      nsteps=args.nsteps, planes_path=args.planes)


if __name__ == "__main__":
    sys.exit(main())
