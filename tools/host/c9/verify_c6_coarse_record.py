#!/usr/bin/env python3
"""verify_c6_coarse_record.py -- the HARD acceptance checks for the ONE coarse
rung of the C6 mesh-convergence pre-registration
(docs/design/c6_mesh_convergence_plan.md, locked sha256
2de9a682ca31de553d64231fa4a3e6e3bff0b63d5e4ca7811467e4e5d9d2285d).

usage: verify_c6_coarse_record.py NPZ [--json OUT.json]

Why this exists.  tools/host/c9/check_variant_npz.py checks only the 37-key
set, so a record of the WRONG LENGTH with the wrong study_f0 passes it.  This
checker holds the record to the run's own declared facts: nsteps, dt,
duration, n_open, the array shapes, study_f0, the variant box and the station
window.  A record either IS the authorised coarse rung or it is not.

Every constant below is FIXED here on purpose and no caller can override one:
the point of an acceptance check is that the record conforms to the plan, not
that the plan is bent to the record.  READ-ONLY on the npz: nothing is
written except the optional --json file.

exit: 0 every HARD check passed | 1 one failed | 2 usage error
"""
import hashlib
import json
import os
import sys

import numpy as np

# --- the run's declared facts, fixed ----------------------------------------
NX = 440
NY = 84
NZ = 33
NSTEPS = 3375
N_OPEN = 0
DT = 5.084199652082656e-13                     # exact float
DURATION = 1.7159173825778965e-9               # nsteps * dt
STUDY_F0 = 5827786408.327288                   # 10 / (nsteps * dt), snapped
STUDY_F0_TOL_PPM = 1.0
DURATION_RTOL = 1e-9
N_STATIONS = 4
REC_SHAPE = (NSTEPS, 4)
CAP_SHAPE = (NSTEPS, 11)
WIN_SPAN = 0.108                               # (x_last - x_first) * cell
WIN_RTOL = 1e-9
# Float agreement at repr level: the record stores y_half as 0.009600000000000001
# and cell as 0.0002666666666666667, so exact float equality is not the test;
# 1e-12 relative is the same number to every digit the record prints.
RTOL = 1e-12

BOX = {
    "n_clean": 30,
    "ny": 84,
    "nx": 440,
    "nz": 33,
    "j_centre": 42,
    "x_first": 18,
    "x_last": 423,
    "n_stations": 406,
    "cell": 0.0002666666666666667,
}
BOX_INT_KEYS = ("n_clean", "ny", "nx", "nz", "j_centre", "x_first",
                "x_last", "n_stations")

CAPTURE = {
    "arm": "pml",
    "n_pml": 6,
    "n_strip": 12,
    "k_strip": 6,
    "ix_port": 7,
    "f_pulse": 5.83e9,
    "y_half": 0.0096,
}

REQUIRED_KEYS = (
    "nsteps", "dt", "nx", "ny", "nz", "n_open", "rec", "cap", "n_stations",
    "study_f0", "study_beta", "study_eps_eff", "variant_box",
    "capture_geometry_agree", "arm", "n_pml", "n_strip", "k_strip", "ix_port",
    "f_pulse", "y_half", "cells",
)

HARD_ORDER = (
    "read_record", "grid_dims", "nsteps", "dt", "duration", "n_open",
    "record_shapes", "study_f0", "variant_box", "station_span",
    "capture_geometry", "required_keys",
)

USAGE = ("usage: verify_c6_coarse_record.py NPZ [--json OUT.json]\n"
         "  NPZ           the coarse rung's capture npz (read-only)\n"
         "  --json PATH   also write every check as JSON\n"
         "exit: 0 every hard check passed | 1 one failed | 2 usage error")


# --- helpers ----------------------------------------------------------------
def _usage_error(message):
    sys.stderr.write("verify_c6_coarse_record.py: %s\n%s\n" % (message, USAGE))
    return 2


def _parse_args(argv):
    npz_path = None
    json_out = None
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg in ("-h", "--help"):
            print(USAGE)
            raise SystemExit(0)
        if arg == "--json":
            i += 1
            if i >= len(argv):
                raise SystemExit(_usage_error("--json needs a path"))
            json_out = argv[i]
            i += 1
            continue
        if arg.startswith("-"):
            raise SystemExit(_usage_error("unknown flag %r" % arg))
        if npz_path is not None:
            raise SystemExit(_usage_error(
                "exactly one NPZ: got %r and %r" % (npz_path, arg)))
        npz_path = arg
        i += 1
    if npz_path is None:
        raise SystemExit(_usage_error("no NPZ given"))
    return npz_path, json_out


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


def _num_eq(got, want, rtol=RTOL):
    try:
        got_f = float(got)
    except (TypeError, ValueError):
        return False
    want_f = float(want)
    if got_f == want_f:
        return True
    return abs(got_f - want_f) <= rtol * abs(want_f)


def _add(rows, name, ok, detail):
    rows.append({"name": name, "ok": bool(ok), "detail": str(detail)})
    return bool(ok)


def _run(rows, name, func, data, ctx):
    try:
        ok, detail = func(data, ctx)
    except Exception as exc:                        # noqa: BLE001 -- reported
        ok, detail = False, "%s: %s" % (type(exc).__name__, exc)
    return _add(rows, name, ok, detail)


def _not_evaluated(rows, start_at, reason):
    started = False
    for name in HARD_ORDER:
        if name == start_at:
            started = True
            continue
        if started:
            _add(rows, name, False, "not evaluated: " + reason)


# --- the hard checks --------------------------------------------------------
def _chk_grid_dims(data, ctx):
    nx = _as_int(_scalar(data, "nx"))
    ny = _as_int(_scalar(data, "ny"))
    nz = _as_int(_scalar(data, "nz"))
    ok = (nx == NX) and (ny == NY) and (nz == NZ)
    return ok, "nx=%d ny=%d nz=%d (want %d/%d/%d)" % (nx, ny, nz, NX, NY, NZ)


def _chk_nsteps(data, ctx):
    nsteps = _as_int(_scalar(data, "nsteps"))
    ctx["nsteps"] = nsteps
    return (nsteps == NSTEPS), "nsteps=%d (want %d)" % (nsteps, NSTEPS)


def _chk_dt(data, ctx):
    dt = _as_float(_scalar(data, "dt"))
    ctx["dt"] = dt
    return (dt == DT), "dt=%r (want %r, exact float equality)" % (dt, DT)


def _chk_duration(data, ctx):
    nsteps = _as_int(_scalar(data, "nsteps"))
    dt = _as_float(_scalar(data, "dt"))
    duration = float(nsteps) * float(dt)
    ctx["duration"] = duration
    rel = abs(duration - DURATION) / DURATION
    detail = ("duration = %d * %r = %s ns (%r s), rel dev from %r s = %.3e"
              " (|rel| <= %.0e)" % (nsteps, dt, "%.12f" % (duration * 1e9),
                                    duration, DURATION, rel, DURATION_RTOL))
    return (rel <= DURATION_RTOL), detail


def _chk_n_open(data, ctx):
    n_open = _as_int(_scalar(data, "n_open"))
    nsteps = _as_int(_scalar(data, "nsteps"))
    ctx["n_open"] = n_open
    detail = ("n_open=%d, so nothing was discarded: effective n_acc ="
              " nsteps - n_open = %d" % (n_open, nsteps - n_open))
    return (n_open == N_OPEN), detail


def _chk_record_shapes(data, ctx):
    rec = data["rec"]
    cap = data["cap"]
    n_stations = _as_int(_scalar(data, "n_stations"))
    ctx["rec_shape"] = list(rec.shape)
    ctx["cap_shape"] = list(cap.shape)
    ok = (tuple(rec.shape) == REC_SHAPE and tuple(cap.shape) == CAP_SHAPE
          and n_stations == N_STATIONS)
    return ok, ("rec.shape=%s (want %s), cap.shape=%s (want %s),"
                " n_stations=%d (want %d)"
                % (tuple(rec.shape), REC_SHAPE, tuple(cap.shape), CAP_SHAPE,
                   n_stations, N_STATIONS))


def _chk_study_f0(data, ctx):
    study_f0 = _as_float(_scalar(data, "study_f0"))
    ctx["study_f0"] = study_f0
    diff_ppm = 1e6 * (study_f0 - STUDY_F0) / STUDY_F0
    ctx["study_f0_diff_ppm"] = diff_ppm
    detail = ("study_f0=%r (declared %r), diff_ppm=%.9f (|diff_ppm| <= %.1f)"
              % (study_f0, STUDY_F0, diff_ppm, STUDY_F0_TOL_PPM))
    return (abs(diff_ppm) <= STUDY_F0_TOL_PPM), detail


def _chk_variant_box(data, ctx):
    raw = _scalar(data, "variant_box")
    box = json.loads(raw)
    ctx["variant_box"] = box
    parts = []
    bad = []
    for key in BOX_INT_KEYS:
        got = box.get(key)
        parts.append("%s=%s" % (key, got))
        if got != BOX[key]:
            bad.append("%s=%s (want %s)" % (key, got, BOX[key]))
    cell_got = box.get("cell")
    parts.append("cell=%r" % (cell_got,))
    if not _num_eq(cell_got, BOX["cell"]):
        bad.append("cell=%r (want %r)" % (cell_got, BOX["cell"]))
    detail = " ".join(parts)
    if bad:
        detail += "  MISMATCH: " + "; ".join(bad)
    return (not bad), detail


def _chk_station_span(data, ctx):
    box = ctx.get("variant_box")
    if box is None:
        return False, "not evaluated: variant_box did not parse"
    x_first = _as_int(box.get("x_first"))
    x_last = _as_int(box.get("x_last"))
    cell = _as_float(box.get("cell"))
    span = (x_last - x_first) * cell
    ctx["station_span_m"] = span
    rel = abs(span - WIN_SPAN) / WIN_SPAN
    detail = ("(x_last - x_first) * cell = (%d - %d) * %r = %.12f mm"
              " (want %.12f mm), rel dev = %.3e (|rel| <= %.0e)"
              % (x_last, x_first, cell, span * 1e3, WIN_SPAN * 1e3, rel,
                 WIN_RTOL))
    return (rel <= WIN_RTOL), detail


def _chk_capture_geometry(data, ctx):
    agree = _scalar(data, "capture_geometry_agree")
    ctx["capture_geometry_agree"] = agree
    parts = ["capture_geometry_agree=%r" % (agree,)]
    bad = []
    if agree is not True:
        bad.append("capture_geometry_agree=%r (want True)" % (agree,))
    arm = _scalar(data, "arm")
    parts.append("arm=%r" % (arm,))
    if arm != CAPTURE["arm"]:
        bad.append("arm=%r (want %r)" % (arm, CAPTURE["arm"]))
    for key in ("n_pml", "n_strip", "k_strip", "ix_port"):
        got = _as_int(_scalar(data, key))
        parts.append("%s=%d" % (key, got))
        if got != CAPTURE[key]:
            bad.append("%s=%d (want %d)" % (key, got, CAPTURE[key]))
    for key in ("f_pulse", "y_half"):
        got = _as_float(_scalar(data, key))
        parts.append("%s=%r" % (key, got))
        if not _num_eq(got, CAPTURE[key]):
            bad.append("%s=%r (want %r)" % (key, got, CAPTURE[key]))
    detail = " ".join(parts)
    if bad:
        detail += "  MISMATCH: " + "; ".join(bad)
    return (not bad), detail


def _chk_required_keys(data, ctx):
    missing = [key for key in REQUIRED_KEYS if key not in data]
    ctx["n_keys"] = len(data)
    if missing:
        return False, "the record has %d arrays; MISSING: %s" % (
            len(data), ", ".join(missing))
    return True, "all %d required names present (record has %d arrays)" % (
        len(REQUIRED_KEYS), len(data))


CHECKS = (
    ("grid_dims", _chk_grid_dims),
    ("nsteps", _chk_nsteps),
    ("dt", _chk_dt),
    ("duration", _chk_duration),
    ("n_open", _chk_n_open),
    ("record_shapes", _chk_record_shapes),
    ("study_f0", _chk_study_f0),
    ("variant_box", _chk_variant_box),
    ("station_span", _chk_station_span),
    ("capture_geometry", _chk_capture_geometry),
    ("required_keys", _chk_required_keys),
)


# --- output -----------------------------------------------------------------
def _print_rows(rows):
    failed = 0
    for row in rows:
        verdict = "PASS" if row["ok"] else "FAIL"
        if not row["ok"]:
            failed += 1
        print("CHECK %-17s: %-4s  %s" % (row["name"], verdict, row["detail"]))
    return failed


def _print_reported(reported):
    print("")
    print("REPORTED, NOT ACCEPTED (printed only, never a hard failure):")
    for key in ("study_beta", "study_eps_eff"):
        print("  REPORTED, NOT ACCEPTED  %s = %r" % (key, reported.get(key)))
    print("  REPORTED, NOT ACCEPTED  a single rung cannot be compared to"
          " anything: the acceptance statistic Delta_mesh needs the MEDIUM"
          " rung, which the pre-registration does NOT authorise yet.")
    print("  REPORTED, NOT ACCEPTED  study_f0 must equal THE RECORD'S OWN"
          " value (it is the frequency that record was stepped at), not the"
          " figure in the plan; check 8 holds it to the plan to within"
          " %.1f ppm, and the analysis must read it from the npz."
          % STUDY_F0_TOL_PPM)


def _write_json(path, npz_path, sha, rows, reported, failed):
    payload = {
        "npz_path": npz_path,
        "npz_sha256": sha,
        "checks": {row["name"]: {"pass": row["ok"], "detail": row["detail"]}
                   for row in rows},
        "reported": reported,
        "hard_checks": len(rows),
        "hard_checks_failed": failed,
        "accepted": failed == 0,
    }
    with open(path, "w") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print("")
    print("json: %s" % path)


# --- main -------------------------------------------------------------------
def main(argv):
    npz_path, json_out = _parse_args(argv)
    rows = []
    ctx = {}
    reported = {}

    print("verify_c6_coarse_record.py -- hard acceptance checks")
    print("  npz    : %s" % npz_path)
    sha = _sha256_file(npz_path) if os.path.isfile(npz_path) else None
    print("  sha256 : %s" % (sha if sha else "(no such file)"))
    print("")

    data = None
    if sha is None:
        _add(rows, "read_record", False, "no such file: %s" % npz_path)
    else:
        try:
            data = _load_record(npz_path)
        except Exception as exc:                    # noqa: BLE001 -- reported
            _add(rows, "read_record", False, "numpy.load(allow_pickle=False):"
                 " %s: %s" % (type(exc).__name__, exc))
        else:
            _add(rows, "read_record", True, "%d arrays, allow_pickle=False"
                 % len(data))

    if data is None:
        _not_evaluated(rows, "read_record", "the record did not load")
    else:
        reported["study_beta"] = repr(_scalar(data, "study_beta"))
        reported["study_eps_eff"] = repr(_scalar(data, "study_eps_eff"))
        reported["nsteps"] = _scalar(data, "nsteps")
        reported["dt"] = _scalar(data, "dt")
        reported["study_f0"] = _scalar(data, "study_f0")
        for name, func in CHECKS:
            _run(rows, name, func, data, ctx)
        reported.update(ctx)

    failed = _print_rows(rows)
    _print_reported(reported)

    print("")
    print("SUMMARY: %d hard check(s), %d failed" % (len(rows), failed))
    if failed:
        print("VERDICT: REJECTED -- this record is not the authorised coarse"
              " rung")
    else:
        print("VERDICT: ACCEPTED -- every hard check passed")

    if json_out:
        _write_json(json_out, npz_path, sha, rows, reported, failed)

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
