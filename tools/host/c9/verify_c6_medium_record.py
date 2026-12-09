#!/usr/bin/env python3
"""verify_c6_medium_record.py -- the HARD acceptance checks for the ONE medium
rung of the C6 mesh-convergence pre-registration
(docs/design/c6_mesh_convergence_plan.md, locked sha256
2de9a682ca31de553d64231fa4a3e6e3bff0b63d5e4ca7811467e4e5d9d2285d).

usage: verify_c6_medium_record.py [NPZ] [MANIFEST] [COARSE_NPZ]
       verify_c6_medium_record.py --npz P --manifest P --coarse P
       verify_c6_medium_record.py --help

Why this exists.  tools/host/c9/check_variant_npz.py checks only the 37-key
set, so a record of the WRONG LENGTH stepped at the WRONG dt with a shifted
study_f0 passes it.  This checker holds the medium record to the plan's own
medium row (section 3), to sections 5/6/8 and to the completed coarse record,
and it makes exactly ONE quantitative comparison between the two rungs: the
mesh-sensitivity statistic Delta_mesh = 10^6*|eps_eff,med - eps_eff,coarse| of
section 8.  A record either IS the authorised medium rung and satisfies that
criterion, or it does not.

What a PASS means is fixed by the pre-registration and is printed at the end of
every run in the NOT CLAIMED BY THIS VERIFIER block.  It is part of the result,
not a courtesy.

Every constant below is FIXED in this file and no caller can override one: the
point of an acceptance check is that the record conforms to the plan, not that
the plan is bent to the record.  This file deliberately carries its OWN copy of
the medium spec and of the coarse baselines rather than importing run_pulse.py
or verify_c6_coarse_record.py, so that a change in either cannot silently
change what is verified.  The hardcoded baselines are not trusted either: they
are re-derived from the coarse record at run time and any disagreement is fatal
(checks f0_baseline_anchor and coarse_eps_eff), so a stale baseline cannot pass
by being forgotten.

READ-ONLY: nothing is written anywhere, there is no network use, and no import
beyond the standard library and numpy.  The record's sha256 is recomputed at
the end to show it did not move (check npz_unchanged).

exit: 0 every check passed | 1 at least one check failed | 2 the medium record
      or its manifest is absent -- that is, the run has not happened yet
"""
import hashlib
import json
import os
import sys

import numpy as np

# =============================================================================
# CONSTANTS -- every number this verifier accepts or rejects the record against.
# Each line names where it came from:
#   [PLAN]  docs/design/c6_mesh_convergence_plan.md, verbatim: section 3 medium
#           row, section 5 (what is held fixed), section 6 (analysis frequency),
#           section 8 (threshold)
#   [PREC]  executed precedent, read out of the COMPLETED coarse record
#           tools/host/c9/out/variants/nc30/nacc3375/pulse_pml_capture.npz
#   [INVAR] derived by invariance: (x_last-x_first)*cell is the same physical
#           window and nsteps*dt the same physical duration at every rung
# =============================================================================

# --- the locked pre-registration --------------------------------------------
LOCKED_PLAN_PATH = "docs/design/c6_mesh_convergence_plan.md"
LOCKED_PLAN_SHA256 = (
    "2de9a682ca31de553d64231fa4a3e6e3bff0b63d5e4ca7811467e4e5d9d2285d")   # [PLAN]

# --- medium spec: the discretisation (section 3, K = 12 row) ----------------
CELL = 1.3333333333333333e-04        # [PLAN] cell (m)
DT = 2.542099826041281e-13           # [PLAN] dt (s)
NSTEPS_EXPECTED = 6750               # [PLAN] n_acc; also the record length
N_SUB = 12                           # [PLAN] n_sub
N_PML = 12                           # [PLAN] n_pml
N_STRIP = 24                         # [PLAN] n_strip
N_CLEAN = 60                         # [PLAN] n_clean
N_REF = 2                            # [PLAN] n_ref
N_AIR = 54                           # [PLAN] n_air
N_LINE = 866                         # [PLAN] n_line
NX = 880                             # [PLAN] nx
NY = 168                             # [PLAN] ny
NZ = 66                              # [PLAN] nz
IX_PORT = 14                         # [PLAN] ix_port
K_STRIP = 12                         # [PLAN] k_strip
J_CENTRE = 84                        # [PLAN] ny // 2
Y_HALF = 0.009600000000000001        # [PREC] physical port half-height (m)
DURATION = 1.7159173825778647e-9     # [INVAR] nsteps * dt; plan section 3

# --- medium spec: the station window (sections 3 and 5) ---------------------
X_FIRST = 36                         # [PLAN] first station cell
X_LAST = 846                         # [PLAN] last station cell
N_STATIONS_STUDY = 811               # [PLAN] x_last - x_first + 1
SPAN_M = 0.108                       # [PLAN] section 5: 108.000 mm every level
SPAN_RTOL = 1e-12                    # [INVAR] same window, same arithmetic

# --- capture geometry (record level, not the study level) -------------------
CAPTURE_CELLS = (36, 120, 240, 400)  # [PREC] exactly 2x the coarse (18,60,120,200)
N_CAPTURE_STATIONS = 4               # [PREC] stations in rec/cap
CAP_COLS = 11                        # [PREC] coarse cap width: 11 named columns
ARM = "pml"                          # [PREC] the arm the coarse rung used
F_PULSE = 5.83e9                     # [PLAN] section 6, the PULSE parameter only

# --- the one analysis frequency --------------------------------------------
# Both rungs are analysed at ONE common discrete bin of the common duration;
# a wrong step count misses it by 5.2%, a wrong dt by about 100%.
EXPECTED_F0 = 5827786408.327288      # [PLAN] section 6: 5.827786408327 GHz
COARSE_F0 = 5827786408.327288        # [PREC] the coarse record's own study_f0
F0_RTOL = 1e-9                       # ~6 Hz at 5.83 GHz

# --- the coarse baseline this rung is compared against ---------------------
COARSE_NPZ_PATH = "tools/host/c9/out/variants/nc30/nacc3375/pulse_pml_capture.npz"
COARSE_NPZ_SHA256 = (
    "ea88f60d1d596faf178831e259d2b1aed2b4f87fca083178d558d5a1d9f6561f")   # [PREC]
COARSE_EPS_EFF = 1.005141615171335   # [PREC] the coarse record's study_eps_eff
BASELINE_RTOL = 1e-12                # re-deriving a baseline must agree exactly

# --- tolerances and the threshold ------------------------------------------
DT_RTOL = 1e-12                      # matches the driver's own DT_RTOL
DUR_RTOL = 1e-12                     # n*dt; absorbs the ~2e-14 between the
                                     # literal dt and the solver's cfl_dt
BOX_RTOL = 1e-12                     # float fields inside variant_box
DELTA_MESH_PPM_MAX = 147.0           # [PLAN] section 8, the Q5 threshold

# --- default medium record and its manifest (beside it, per the run layout) -
MEDIUM_NPZ_PATH = "tools/host/c9/out/variants/k12nc60/nacc6750/pulse_pml_capture.npz"

# --- the manifest must separate the locked specification from the code that
# --- executed it.  Accepted spellings for the implementation block's fields.
IMPLEMENTATION_FIELDS = (
    ("driver_commit", ("driver_commit", "git_commit", "commit")),
    ("driver_file_sha256", ("driver_file_sha256", "driver_sha256")),
    ("kernel_name", ("kernel_name",)),
    ("kernel_abi", ("kernel_abi",)),
    ("kernel_shared_object_sha256", ("kernel_shared_object_sha256",
                                     "kernel_so_sha256", "kernel_sha256")),
)

USAGE = (
    "usage: verify_c6_medium_record.py [NPZ] [MANIFEST] [COARSE_NPZ]\n"
    "       verify_c6_medium_record.py --npz P --manifest P --coarse P\n"
    "  NPZ         the medium rung's capture npz (read-only, verified)\n"
    "  MANIFEST    manifest.json for that run (default: beside the npz)\n"
    "  COARSE_NPZ  the completed coarse record (default: nc30/nacc3375)\n"
    "  --npz P | --manifest P | --coarse P   the same three, by flag\n"
    "  -h, --help  this text\n"
    "Nothing is written anywhere.\n"
    "exit: 0 every check passed | 1 at least one check failed\n"
    "      | 2 the medium record or its manifest is absent")


# --- helpers ----------------------------------------------------------------
def _usage_error(message):
    sys.stderr.write("verify_c6_medium_record.py: %s\n%s\n" % (message, USAGE))
    return 2


def _parse_args(argv):
    npz_path = None
    manifest_path = None
    coarse_path = None
    flags = {"--npz": None, "--manifest": None, "--coarse": None}
    positional = []
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg in ("-h", "--help"):
            print(USAGE)
            raise SystemExit(0)
        if arg in flags:
            i += 1
            if i >= len(argv):
                raise SystemExit(_usage_error("%s needs a path" % arg))
            flags[arg] = argv[i]
            i += 1
            continue
        if arg.startswith("-") and arg != "-":
            raise SystemExit(_usage_error("unknown flag %r" % arg))
        positional.append(arg)
        i += 1
    if len(positional) > 3:
        raise SystemExit(_usage_error(
            "at most three paths (npz, manifest, coarse): got %d"
            % len(positional)))
    slots = [flags["--npz"], flags["--manifest"], flags["--coarse"]]
    for slot, arg in enumerate(positional):
        if slots[slot] is not None and slots[slot] != arg:
            raise SystemExit(_usage_error(
                "%s given twice: %r and %r" % (
                    ("--npz", "--manifest", "--coarse")[slot], slots[slot], arg)))
        slots[slot] = arg
    npz_path = slots[0] if slots[0] is not None else _default(MEDIUM_NPZ_PATH)
    manifest_path = (slots[1] if slots[1] is not None
                     else os.path.join(os.path.dirname(npz_path), "manifest.json"))
    coarse_path = (slots[2] if slots[2] is not None
                   else _default(COARSE_NPZ_PATH))
    return npz_path, manifest_path, coarse_path


def _root():
    """The repository root, three directories above this file's directory."""
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.dirname(os.path.dirname(os.path.dirname(here)))


def _default(relative):
    return os.path.join(_root(), relative)


def _sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load_record(path):
    """Every array of the npz, allow_pickle=False (the payload needs none)."""
    with np.load(path, allow_pickle=False) as handle:
        return {key: handle[key] for key in handle.files}


def _scalar(data, key):
    """The record's scalar for KEY, or None when the key is absent/scalar-less."""
    if key not in data:
        return None
    try:
        return data[key].item()
    except (AttributeError, ValueError):
        return None


def _as_int(value):
    return int(value)


def _as_float(value):
    return float(value)


def _reldev(got, want):
    """|got - want| / |want|; exact equality is 0.0, a zero want is handled."""
    if got == want:
        return 0.0
    if want == 0.0:
        return float("inf")
    return abs(got - want) / abs(want)


def _within(got, want, rtol):
    if got == want:
        return True
    return abs(got - want) <= rtol * abs(want)


def _variant_box(data):
    """The record's variant_box, parsed: it is a JSON string in a 0-d array."""
    raw = _scalar(data, "variant_box")
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8")
    return json.loads(raw)


def _add(rows, name, ok, detail):
    rows.append({"name": name, "ok": bool(ok), "detail": str(detail)})
    return bool(ok)


def _run(rows, name, func, data, ctx):
    try:
        ok, detail = func(data, ctx)
    except Exception as exc:                        # noqa: BLE001 -- reported
        ok, detail = False, "%s: %s" % (type(exc).__name__, exc)
    return _add(rows, name, ok, detail)


# --- A. integrity -----------------------------------------------------------
def _chk_manifest_json(data, ctx):
    path = ctx["manifest_path"]
    try:
        with open(path, "r") as handle:
            payload = json.load(handle)
    except FileNotFoundError:
        return False, "no such file: %s" % path
    except Exception as exc:                        # noqa: BLE001 -- reported
        return False, "%s: %s: %s" % (path, type(exc).__name__, exc)
    if not isinstance(payload, dict):
        return False, "%s: top-level JSON is %s, not an object" % (
            path, type(payload).__name__)
    ctx["manifest"] = payload
    return True, "%s parses, %d top-level key(s): %s" % (
        path, len(payload), ", ".join(sorted(payload)))


def _chk_manifest_npz_sha(data, ctx):
    manifest = ctx.get("manifest")
    if manifest is None:
        return False, "not evaluated: the manifest did not parse"
    got = manifest.get("npz_sha256")
    want = ctx["npz_sha256"]
    ok = isinstance(got, str) and got.strip().lower() == want
    detail = "manifest npz_sha256=%r, file on disk sha256=%s" % (got, want)
    if not ok:
        detail += "  MISMATCH: want %s" % want
    return ok, detail


# --- H. the coarse record this rung is measured against ---------------------
def _chk_coarse_record(data, ctx):
    path = ctx["coarse_path"]
    try:
        coarse = _load_record(path)
    except FileNotFoundError:
        return False, "no such file: %s" % path
    except Exception as exc:                        # noqa: BLE001 -- reported
        return False, "%s: %s: %s" % (path, type(exc).__name__, exc)
    ctx["coarse"] = coarse
    return True, "%s: %d arrays, sha256=%s" % (path, len(coarse),
                                               _sha256_file(path))


def _coarse(ctx):
    return ctx.get("coarse")


def _coarse_box(ctx):
    box = ctx.get("coarse_box")
    if box is None:
        box = _variant_box(_coarse(ctx))
        ctx["coarse_box"] = box
    return box


# --- B. key set -------------------------------------------------------------
def _chk_key_set(data, ctx):
    coarse = _coarse(ctx)
    if coarse is None:
        return False, "not evaluated: the coarse record did not load"
    mine = set(data)
    theirs = set(coarse)
    extra = sorted(mine - theirs)
    missing = sorted(theirs - mine)
    detail = ("medium record has %d top-level key(s), the coarse record has %d"
              % (len(mine), len(theirs)))
    if extra:
        detail += "; EXTRA (medium only): " + ", ".join(extra)
    if missing:
        detail += "; MISSING (coarse only): " + ", ".join(missing)
    if not extra and not missing:
        detail += "; the key sets are identical"
    return (not extra and not missing), detail


# --- C. time base -----------------------------------------------------------
def _chk_dt(data, ctx):
    got = _as_float(_scalar(data, "dt"))
    ctx["dt_recorded"] = got
    rel = _reldev(got, DT)
    return _within(got, DT, DT_RTOL), (
        "recorded dt=%r, declared dt=%r, rel dev=%.3e (|rel| <= %.0e)"
        % (got, DT, rel, DT_RTOL))


def _chk_nsteps(data, ctx):
    nsteps = _as_int(_scalar(data, "nsteps"))
    rec_len = int(data["rec"].shape[0])
    ctx["nsteps"] = nsteps
    ok = (nsteps == NSTEPS_EXPECTED) and (rec_len == NSTEPS_EXPECTED)
    return ok, ("recorded nsteps=%d (want %d), rec length=%d (want %d)"
                % (nsteps, NSTEPS_EXPECTED, rec_len, NSTEPS_EXPECTED))


def _chk_n_open(data, ctx):
    n_open = _as_int(_scalar(data, "n_open"))
    nsteps = _as_int(_scalar(data, "nsteps"))
    n_acc = nsteps - n_open
    ctx["n_acc"] = n_acc
    ok = (n_open == 0) and (n_acc == NSTEPS_EXPECTED)
    return ok, ("n_open=%d (want 0), so n_acc = nsteps - n_open = %d"
                " (want %d)" % (n_open, n_acc, NSTEPS_EXPECTED))


def _chk_duration(data, ctx):
    nsteps = _as_int(_scalar(data, "nsteps"))
    dt = _as_float(_scalar(data, "dt"))
    duration = float(nsteps) * float(dt)
    ctx["duration"] = duration
    rel = _reldev(duration, DURATION)
    return _within(duration, DURATION, DUR_RTOL), (
        "nsteps * recorded dt = %d * %r = %r s (declared %r s),"
        " rel dev=%.3e (|rel| <= %.0e)"
        % (nsteps, dt, duration, DURATION, rel, DUR_RTOL))


# --- D. shapes --------------------------------------------------------------
def _chk_rec_cap_shapes(data, ctx):
    rec = data["rec"]
    cap = data["cap"]
    n_stations = _as_int(_scalar(data, "n_stations"))
    want_rec = (NSTEPS_EXPECTED, N_CAPTURE_STATIONS)
    want_cap = (NSTEPS_EXPECTED, CAP_COLS)
    ok = (tuple(rec.shape) == want_rec and tuple(cap.shape) == want_cap
          and n_stations == N_CAPTURE_STATIONS)
    return ok, ("rec.shape=%s (want %s), cap.shape=%s (want %s), n_stations=%d"
                " (want %d capture stations)"
                % (tuple(rec.shape), want_rec, tuple(cap.shape), want_cap,
                   n_stations, N_CAPTURE_STATIONS))


def _chk_capture_cells(data, ctx):
    got = tuple(int(value) for value in np.asarray(data["cells"]).ravel())
    ctx["capture_cells"] = got
    bad = []
    if got != CAPTURE_CELLS:
        bad.append("cells=%s (want %s)" % (got, CAPTURE_CELLS))
    parts = ["cells=%s (want %s)" % (got, CAPTURE_CELLS)]
    if "station_cells" in data:
        station = tuple(int(value)
                        for value in np.asarray(data["station_cells"]).ravel())
        parts.append("station_cells=%s" % (station,))
        if station != CAPTURE_CELLS:
            bad.append("station_cells=%s (want %s)" % (station, CAPTURE_CELLS))
    detail = ", ".join(parts)
    if bad:
        detail += "  MISMATCH: " + "; ".join(bad)
    return (not bad), detail


def _chk_n_pml_n_strip(data, ctx):
    n_pml = _as_int(_scalar(data, "n_pml"))
    n_strip = _as_int(_scalar(data, "n_strip"))
    ok = (n_pml == N_PML) and (n_strip == N_STRIP)
    return ok, ("recorded n_pml=%d (want %d), n_strip=%d (want %d)"
                % (n_pml, N_PML, n_strip, N_STRIP))


def _chk_capture_geometry(data, ctx):
    bad = []
    parts = []
    agree = _scalar(data, "capture_geometry_agree")
    parts.append("capture_geometry_agree=%r" % (agree,))
    if agree is not True:
        bad.append("capture_geometry_agree=%r (want True)" % (agree,))
    arm = _scalar(data, "arm")
    parts.append("arm=%r" % (arm,))
    if arm != ARM:
        bad.append("arm=%r (want %r)" % (arm, ARM))
    for key, want in (("n_pml", N_PML), ("n_strip", N_STRIP),
                      ("k_strip", K_STRIP), ("ix_port", IX_PORT)):
        got = _as_int(_scalar(data, key))
        parts.append("%s=%d" % (key, got))
        if got != want:
            bad.append("%s=%d (want %d)" % (key, got, want))
    for key, want in (("f_pulse", F_PULSE), ("y_half", Y_HALF)):
        got = _as_float(_scalar(data, key))
        rel = _reldev(got, want)
        parts.append("%s=%r" % (key, got))
        if not _within(got, want, BOX_RTOL):
            bad.append("%s=%r (want %r, rel dev %.3e)" % (key, got, want, rel))
    detail = ", ".join(parts)
    if bad:
        detail += "  MISMATCH: " + "; ".join(bad)
    return (not bad), detail


# --- E. geometry, read out of the record's own variant_box ------------------
def _chk_variant_box(data, ctx):
    box = _variant_box(data)
    ctx["variant_box"] = box
    parts = []
    bad = []
    for key, want in (("n_clean", N_CLEAN), ("nx", NX), ("ny", NY),
                      ("nz", NZ), ("j_centre", J_CENTRE),
                      ("x_first", X_FIRST), ("x_last", X_LAST),
                      ("n_stations", N_STATIONS_STUDY),
                      ("n_pml", N_PML), ("n_strip", N_STRIP)):
        got = box.get(key)
        parts.append("%s=%s" % (key, got))
        if got != want:
            bad.append("%s=%s (want %s)" % (key, got, want))
    cell = box.get("cell")
    parts.append("cell=%r" % (cell,))
    if cell is None or not _within(_as_float(cell), CELL, BOX_RTOL):
        bad.append("cell=%r (want %r)" % (cell, CELL))
    detail = ", ".join(parts)
    if bad:
        detail += "  MISMATCH: " + "; ".join(bad)
    return (not bad), detail


def _chk_box_scaling(data, ctx):
    box = ctx.get("variant_box")
    if box is None:
        return False, "not evaluated: variant_box did not parse"
    parts = []
    bad = []
    for key, want in (("n_sub", N_SUB), ("n_ref", N_REF),
                      ("n_air", N_AIR), ("n_line", N_LINE)):
        got = box.get(key)
        parts.append("%s=%s" % (key, got))
        if got != want:
            bad.append("%s=%s (want %s)" % (key, got, want))
    detail = ", ".join(parts)
    if bad:
        detail += "  MISMATCH: " + "; ".join(bad)
    return (not bad), detail


def _chk_box_identities(data, ctx):
    box = ctx.get("variant_box")
    if box is None:
        return False, "not evaluated: variant_box did not parse"
    ny = _as_int(box.get("ny"))
    n_pml = _as_int(box.get("n_pml"))
    n_strip = _as_int(box.get("n_strip"))
    n_clean = _as_int(box.get("n_clean"))
    j_centre = _as_int(box.get("j_centre"))
    composed = 2 * n_pml + n_strip + 2 * n_clean
    ok = (ny == composed) and (j_centre == ny // 2)
    return ok, ("ny == 2*n_pml + n_strip + 2*n_clean: %d == 2*%d + %d + 2*%d"
                " = %d (want %d);  j_centre == ny // 2: %d == %d // 2 = %d"
                " (want %d)"
                % (ny, n_pml, n_strip, n_clean, composed, ny, j_centre, ny,
                   ny // 2, ny // 2))


def _chk_box_station_agree(data, ctx):
    box = ctx.get("variant_box")
    if box is None:
        return False, "not evaluated: variant_box did not parse"
    recorded = tuple(int(value) for value in np.asarray(data["cells"]).ravel())
    present = [(key, box[key]) for key in
               ("cells", "capture_cells", "station_cells", "stations")
               if key in box]
    if not present:
        return True, ("variant_box carries no station field (no cells/"
                      "capture_cells/station_cells/stations); the recorded"
                      " cells=%s are checked by capture_cells" % (recorded,))
    parts = []
    bad = []
    for key, raw in present:
        try:
            got = tuple(int(value) for value in raw)
        except (TypeError, ValueError):
            got = raw
        parts.append("variant_box[%r]=%s vs recorded cells=%s"
                     % (key, got, recorded))
        if got != recorded:
            bad.append("variant_box[%r]=%s but the record's cells array is %s"
                       % (key, got, recorded))
    detail = "; ".join(parts)
    if bad:
        detail += "  MISMATCH: " + "; ".join(bad)
    return (not bad), detail


# --- F. span: the physical-invariance check ---------------------------------
def _chk_span_invariance(data, ctx):
    box = ctx.get("variant_box")
    if box is None:
        return False, "not evaluated: variant_box did not parse"
    coarse = _coarse(ctx)
    if coarse is None:
        return False, "not evaluated: the coarse record did not load"
    x_first = _as_int(box.get("x_first"))
    x_last = _as_int(box.get("x_last"))
    cell = _as_float(box.get("cell"))
    span = (x_last - x_first) * cell
    cbox = _coarse_box(ctx)
    c_span = (_as_int(cbox.get("x_last")) - _as_int(cbox.get("x_first"))) * \
        _as_float(cbox.get("cell"))
    ctx["station_span_m"] = span
    rel_plan = _reldev(span, SPAN_M)
    rel_coarse = _reldev(span, c_span)
    ok = (_within(span, SPAN_M, SPAN_RTOL)
          and _within(span, c_span, SPAN_RTOL))
    return ok, ("medium (x_last - x_first) * cell = (%d - %d) * %r ="
                " %.12f mm; declared %.12f mm, rel dev=%.3e (|rel| <= %.0e);"
                " coarse record gives %.12f mm, medium vs coarse rel dev=%.3e"
                " (|rel| <= %.0e)"
                % (x_last, x_first, cell, span * 1e3, SPAN_M * 1e3, rel_plan,
                   SPAN_RTOL, c_span * 1e3, rel_coarse, SPAN_RTOL))


# --- G. the analysis frequency (read from the record, never from the box) ---
def _chk_study_f0_declared(data, ctx):
    # The frequency is a property of the SOLVE: it is read from the record's
    # study_f0, never from variant_box (the box says nothing about the bin).
    f0 = _as_float(_scalar(data, "study_f0"))
    ctx["study_f0"] = f0
    rel = _reldev(f0, EXPECTED_F0)
    return _within(f0, EXPECTED_F0, F0_RTOL), (
        "recorded study_f0=%r, declared study_f0=%r, rel dev=%.3e"
        " (%.6f Hz; |rel| <= %.0e)"
        % (f0, EXPECTED_F0, rel, f0 - EXPECTED_F0, F0_RTOL))


def _chk_study_f0_coarse(data, ctx):
    coarse = _coarse(ctx)
    if coarse is None:
        return False, "not evaluated: the coarse record did not load"
    f0 = _as_float(_scalar(data, "study_f0"))
    c_f0 = _as_float(_scalar(coarse, "study_f0"))
    ctx["coarse_study_f0"] = c_f0
    rel = _reldev(f0, c_f0)
    return _within(f0, c_f0, F0_RTOL), (
        "medium study_f0=%r vs the coarse record's own study_f0=%r,"
        " rel dev=%.3e (%.6f Hz; |rel| <= %.0e)"
        % (f0, c_f0, rel, f0 - c_f0, F0_RTOL))


def _chk_f0_baseline_anchor(data, ctx):
    coarse = _coarse(ctx)
    if coarse is None:
        return False, "not evaluated: the coarse record did not load"
    c_f0 = _as_float(_scalar(coarse, "study_f0"))
    rel = _reldev(EXPECTED_F0, c_f0)
    return _within(EXPECTED_F0, c_f0, BASELINE_RTOL), (
        "hardcoded EXPECTED_F0=%r vs the coarse record's study_f0=%r,"
        " rel dev=%.3e (|rel| <= %.0e); a stale baseline is fatal, not a"
        " warning" % (EXPECTED_F0, c_f0, rel, BASELINE_RTOL))


# --- H. the coarse record's provenance and baseline -------------------------
def _chk_coarse_npz_sha256(data, ctx):
    coarse = _coarse(ctx)
    if coarse is None:
        return False, "not evaluated: the coarse record did not load"
    got = _sha256_file(ctx["coarse_path"])
    ctx["coarse_sha256"] = got
    ok = got == COARSE_NPZ_SHA256
    detail = "coarse npz sha256=%s, declared=%s" % (got, COARSE_NPZ_SHA256)
    if not ok:
        detail += "  MISMATCH: the comparison baseline moved"
    return ok, detail


def _chk_coarse_eps_eff(data, ctx):
    coarse = _coarse(ctx)
    if coarse is None:
        return False, "not evaluated: the coarse record did not load"
    got = _as_float(_scalar(coarse, "study_eps_eff"))
    rel = _reldev(got, COARSE_EPS_EFF)
    return _within(got, COARSE_EPS_EFF, BASELINE_RTOL), (
        "coarse study_eps_eff=%r, declared=%r, rel dev=%.3e (|rel| <= %.0e);"
        " a mismatch means the baseline moved, which is fatal"
        % (got, COARSE_EPS_EFF, rel, BASELINE_RTOL))


# --- I. the locked plan -----------------------------------------------------
def _chk_locked_plan(data, ctx):
    path = _default(LOCKED_PLAN_PATH)
    ctx["locked_plan_sha256_computed"] = None
    if not os.path.isfile(path):
        return False, "no such file: %s" % path
    got = _sha256_file(path)
    ctx["locked_plan_sha256_computed"] = got
    ok = got == LOCKED_PLAN_SHA256
    detail = "%s sha256=%s, locked=%s" % (path, got, LOCKED_PLAN_SHA256)
    if not ok:
        detail += "  MISMATCH: this is not the locked pre-registration"
    return ok, detail


# --- J. implementation identity in the manifest -----------------------------
def _chk_manifest_implementation(data, ctx):
    manifest = ctx.get("manifest")
    if manifest is None:
        return False, "not evaluated: the manifest did not parse"
    impl = manifest.get("implementation")
    if not isinstance(impl, dict):
        return False, (
            "the manifest carries no separate 'implementation' block"
            " (got %r); top-level keys: %s. The locked experimental"
            " specification must be distinguished from the implementation"
            " revision that executed it."
            % (type(impl).__name__, ", ".join(sorted(manifest))))
    bad = []
    parts = []
    for label, aliases in IMPLEMENTATION_FIELDS:
        found = [(key, impl[key]) for key in aliases if key in impl]
        if not found:
            bad.append("%s absent (looked for %s)"
                       % (label, "/".join(aliases)))
            continue
        parts.append("%s=%r" % (found[0][0], found[0][1]))
        value = found[0][1]
        if value in (None, "", "unknown"):
            bad.append("%s=%r is not a recorded value" % (found[0][0], value))
    detail = "implementation block: " + (", ".join(parts) if parts else "(empty)")
    other = sorted(set(impl) - {alias
                                for _, aliases in IMPLEMENTATION_FIELDS
                                for alias in aliases})
    if other:
        detail += "; other implementation keys: " + ", ".join(other)
    if bad:
        detail += "  INCOMPLETE: " + "; ".join(bad)
    return (not bad), detail


def _chk_manifest_specification(data, ctx):
    manifest = ctx.get("manifest")
    if manifest is None:
        return False, "not evaluated: the manifest did not parse"
    spec = manifest.get("specification")
    if not isinstance(spec, dict):
        return False, (
            "the manifest carries no separate 'specification' block"
            " (got %r); top-level keys: %s"
            % (type(spec).__name__, ", ".join(sorted(manifest))))
    if spec is manifest.get("implementation"):
        return False, ("the specification block and the implementation block"
                       " are the same object: they are not distinct")
    got = spec.get("preregistration_sha256")
    missing = [key for key in ("preregistration_sha256",) if key not in spec]
    detail = "specification block: %s" % json.dumps(spec, sort_keys=True,
                                                    default=repr)
    bad = []
    if missing:
        bad.append("preregistration_sha256 absent")
    elif not (isinstance(got, str) and got.strip().lower() == LOCKED_PLAN_SHA256):
        bad.append("preregistration_sha256=%r (want %s)"
                   % (got, LOCKED_PLAN_SHA256))
    if "implementation" not in manifest:
        bad.append("there is no 'implementation' block to be separate from")
    if bad:
        detail += "  MISMATCH: " + "; ".join(bad)
    return (not bad), detail


# --- K. the acceptance statistic -------------------------------------------
def _chk_delta_mesh(data, ctx):
    eps = _as_float(_scalar(data, "study_eps_eff"))
    ctx["study_eps_eff"] = eps
    delta_ppm = 1e6 * abs(eps - COARSE_EPS_EFF)
    ctx["delta_mesh_ppm"] = delta_ppm
    ok = delta_ppm <= DELTA_MESH_PPM_MAX
    return ok, ("study_eps_eff=%r  Delta_mesh = 1e6 * |%r - %r| = %.6f ppm"
                " (threshold %.1f ppm: %s)"
                % (eps, eps, COARSE_EPS_EFF, delta_ppm, DELTA_MESH_PPM_MAX,
                   "at or below" if ok else "ABOVE"))


# --- A (last). the record must not have moved -------------------------------
def _chk_npz_unchanged(data, ctx):
    got = _sha256_file(ctx["npz_path"])
    ok = got == ctx["npz_sha256"]
    detail = "sha256 after the checks=%s, before=%s (%s)" % (
        got, ctx["npz_sha256"], "unchanged, read-only proven" if ok
        else "CHANGED: this verifier does not write, so something else did")
    return ok, detail


CHECKS = (
    ("manifest_json", _chk_manifest_json, False),
    ("manifest_npz_sha256", _chk_manifest_npz_sha, False),
    ("coarse_record", _chk_coarse_record, False),
    ("key_set", _chk_key_set, True),
    ("dt", _chk_dt, True),
    ("nsteps", _chk_nsteps, True),
    ("n_open", _chk_n_open, True),
    ("duration", _chk_duration, True),
    ("rec_cap_shapes", _chk_rec_cap_shapes, True),
    ("capture_cells", _chk_capture_cells, True),
    ("n_pml_n_strip", _chk_n_pml_n_strip, True),
    ("capture_geometry", _chk_capture_geometry, True),
    ("variant_box", _chk_variant_box, True),
    ("box_scaling", _chk_box_scaling, True),
    ("box_identities", _chk_box_identities, True),
    ("box_station_agree", _chk_box_station_agree, True),
    ("span_invariance", _chk_span_invariance, True),
    ("study_f0_declared", _chk_study_f0_declared, True),
    ("study_f0_coarse", _chk_study_f0_coarse, True),
    ("f0_baseline_anchor", _chk_f0_baseline_anchor, True),
    ("coarse_npz_sha256", _chk_coarse_npz_sha256, True),
    ("coarse_eps_eff", _chk_coarse_eps_eff, True),
    ("locked_plan", _chk_locked_plan, False),
    ("manifest_implementation", _chk_manifest_implementation, False),
    ("manifest_specification", _chk_manifest_specification, False),
    ("delta_mesh", _chk_delta_mesh, True),
    ("npz_unchanged", _chk_npz_unchanged, False),
)

NOT_CLAIMED = """\
NOT CLAIMED BY THIS VERIFIER
  A PASS on this file means exactly one thing: the declared two-level
  mesh-sensitivity criterion of docs/design/c6_mesh_convergence_plan.md
  section 8 was satisfied at n_clean = 30 -- Delta_mesh, printed above, is at
  or below 147 ppm -- under the estimator of section 7 and the common analysis
  frequency of section 6, between the coarse rung and this medium rung.
  A PASS is explicitly NOT:
    - a demonstration of second-order convergence (two levels, no order);
    - a demonstration of mesh independence;
    - a statement that the residual dispersion is physically valid;
    - a statement that the frozen computational box is certified;
    - evidence that eps_eff is validated as an estimator of truth.
  The estimator is the one Q2 disqualified as an estimator of truth; it is
  admissible here ONLY because a mesh comparison asks whether the same
  estimator moves with the mesh. A stable estimator can still be a biased one.
  Nothing here establishes anything at n_clean 45 or 60, or across the ladder.
  Section 12: there is no tolerance band and no near-threshold discretion."""


# --- output -----------------------------------------------------------------
def _print_rows(rows):
    failed = 0
    for row in rows:
        verdict = "PASS" if row["ok"] else "FAIL"
        if not row["ok"]:
            failed += 1
        print("%s %-26s %s" % (verdict, row["name"], row["detail"]))
    return failed


def _print_reported(data, ctx):
    print("")
    print("RECORD VALUES (labels as in verify_c6_coarse_record.py):")
    print("  VERIFIED               study_f0     = %r"
          % (_scalar(data, "study_f0"),))
    print("  VERIFIED               n_acc        = %r"
          % (ctx.get("n_acc"),))
    print("  ACCEPTANCE STATISTIC   study_eps_eff= %r  (Delta_mesh = %.6f ppm)"
          % (_scalar(data, "study_eps_eff"), ctx.get("delta_mesh_ppm",
                                                     float("nan"))))
    print("  REPORTED-NOT-ACCEPTED  study_beta   = %r"
          % (_scalar(data, "study_beta"),))
    print("  REPORTED-NOT-ACCEPTED  study_beta is printed only: section 8"
          " compares eps_eff with eps_eff, so no threshold is applied to it.")


# --- main -------------------------------------------------------------------
def main(argv):
    npz_path, manifest_path, coarse_path = _parse_args(argv)
    ctx = {"npz_path": npz_path, "manifest_path": manifest_path,
           "coarse_path": coarse_path}
    rows = []

    print("verify_c6_medium_record.py -- hard acceptance checks, ONE medium"
          " rung of the locked C6 mesh-convergence plan")
    print("  npz      : %s" % npz_path)
    print("  manifest : %s" % manifest_path)
    print("  coarse   : %s" % coarse_path)
    print("  plan     : %s" % _default(LOCKED_PLAN_PATH))
    print("")

    # exit 2 is reserved for exactly one condition: the run has not happened.
    absent = []
    for label, path in (("npz", npz_path), ("manifest", manifest_path)):
        if not os.path.isfile(path):
            absent.append((label, path))
    if absent:
        for label, path in absent:
            print("ABSENT %-8s %s" % (label, path))
        print("")
        print("the medium record has not been produced: %d path(s) above are"
              " absent, so there is nothing to verify." % len(absent))
        print("VERIFY 0/0 NOT RUN")
        return 2

    sha = _sha256_file(npz_path)
    ctx["npz_sha256"] = sha
    print("  sha256   : %s" % sha)
    print("  bytes    : %d (recorded, never assumed)" % os.path.getsize(npz_path))
    print("")

    data = None
    try:
        data = _load_record(npz_path)
    except Exception as exc:                        # noqa: BLE001 -- reported
        _add(rows, "npz_load", False,
             "numpy.load(allow_pickle=False): %s: %s"
             % (type(exc).__name__, exc))
    else:
        _add(rows, "npz_load", True, "%d arrays, allow_pickle=False"
             % len(data))

    for name, func, needs_data in CHECKS:
        if needs_data and data is None:
            _add(rows, name, False, "not evaluated: the record did not load")
            continue
        _run(rows, name, func, data, ctx)

    failed = _print_rows(rows)

    if data is not None:
        _print_reported(data, ctx)

    print("")
    print(NOT_CLAIMED)
    print("")
    print("VERIFY %d/%d %s" % (len(rows) - failed, len(rows),
                               "PASS" if failed == 0 else "FAILED"))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
