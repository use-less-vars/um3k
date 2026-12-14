#!/usr/bin/env python3
"""run_repeatability.py -- restartable repeat driver and analysis for the
solver-repeatability measurement of ``docs/design/repeatability_plan_2026_12_14.md``.

WHAT IT DOES
------------
Phases, in order: ``r1 .. rN`` (repeat phases, environment inherited from this
process) and then ``t1``, ``t4`` (the thread-count arm: the same three cases
with the four BLAS/OpenMP thread-count variables set to 1 and to 4 in the
SUBPROCESS environment only -- this process never mutates its own env).

    python3 -u tools/host/mode_convergence/run_repeatability.py --tag 2026_12_14
    python3 -u tools/host/mode_convergence/run_repeatability.py --tag 2026_12_14 --analyse-only

WHY EVERY REPEAT NEEDS A FRESH --out
------------------------------------
The convergence driver SKIPS any case whose record already exists with status
``ok`` and a matching ``spec_hash`` (its resume rule,
``run_mode_convergence.py`` lines 49-53 and 671-688).  A repeat written into
``out/`` -- or into an earlier repeat's directory -- would therefore be a
RESUME, not a second solve: it would reuse the baseline result and report a
spread of exactly zero.  Each repeat phase is given its own ``--out`` under
``out/repeat/<tag>/``; the committed baseline under ``out/cases/`` is only ever
read, never written.

SELECTION
---------
The 30 repeat cases and the 3 thread-arm cases are FIXED tuples of
(closure, box_w_mm, box_h_mm, dx_mm, eps_r, uniform-fill flag).  A tuple is
resolved against the SPEC FIELDS of the committed baseline records, never
against the record's key string; a tuple that matches no record or more than
one record ABORTS the run naming the tuple.  The uniform-fill calibration
control is distinguished by ``spec["uniform_eps"]`` being present (the
structured cases never carry it), exactly as ``case_key()`` distinguishes them
with its ``__eps%g_uniform`` suffix.

OUTPUTS (all under ``out/repeat/<tag>/``, gitignored via ``tools/host/*/out/``)
------------------------------------------------------------------------------
    r1..rN/cases/<key>.json      one record per case per repeat phase
    threads/t1|t4/cases/<key>.json  the thread-count arm
    meta.json                    host/run metadata, one dict per phase
    repeatability.csv            per-case comparison rows
    repeatability.md             the report (summary, tables, thread arm)
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNNER = HERE / "run_mode_convergence.py"
OUT_ROOT = HERE / "out"
BASELINE_CASES = OUT_ROOT / "cases"
REPO_ROOT = HERE.parents[2]

#: the four thread-count variables set, and the two settings the arm uses
THREAD_ENV_VARS = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS",
                   "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS")
THREAD_SETTINGS = (1, 4)
MAX_GB = "12"
FLOAT_TOL = 1.0e-9

CSV_COLUMNS = ["phase", "key", "closure", "box_w_mm", "box_h_mm", "dx_mm", "n_dof",
               "beta_baseline", "beta_repeat", "dbeta_abs", "dbeta_rel",
               "beta_bit_identical", "dbeta_sq_rel", "eps_eff_abs_diff",
               "residual_abs_diff", "curl_abs_abs_diff", "chosen_same",
               "n_candidates_same", "spec_hash_same", "dense_max_same",
               "status_repeat", "wall_s_repeat"]


def say(msg=""):
    sys.stdout.write(str(msg) + "\n")
    sys.stdout.flush()


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------
def iso_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def fmt_duration(seconds):
    s = float(seconds)
    if s < 60.0:
        return "%.1f s" % s
    m, sec = divmod(int(round(s)), 60)
    if m < 60:
        return "%d min %02d s" % (m, sec)
    h, m = divmod(m, 60)
    return "%d h %02d min" % (h, m)


def rel_to_repo(path):
    try:
        return str(Path(path).resolve().relative_to(REPO_ROOT))
    except ValueError:
        return str(path)


def load_json(path):
    try:
        with open(str(path)) as fh:
            return json.load(fh)
    except Exception:
        return None


def write_json(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(str(path), "w") as fh:
        json.dump(payload, fh, indent=1, sort_keys=True)
        fh.write("\n")
        fh.flush()


def fmt_beta(x):
    return "" if x is None else "%.17g" % x


def fmt_diff(x):
    """Zero is visibly zero; a difference below 1e-12 must not print as 0.0."""
    if x is None:
        return ""
    if x == 0.0:
        return "0"
    return "%.6e" % x


def fmt_bool(b):
    return "" if b is None else ("True" if b else "False")


def nz(x):
    """fmt_diff with an explicit n/a for the case where nothing was compared."""
    return fmt_diff(x) or "n/a"


def at_key(key):
    return "" if key is None else "  [case %s]" % key


def as_list(items):
    if not items:
        return "none"
    return "%d: %s" % (len(items), ", ".join(items))


# ---------------------------------------------------------------------------
# selection: fixed tuples, resolved against baseline SPEC fields
# ---------------------------------------------------------------------------
def selection_tuples():
    """The 30 cases of selection S as (group, closure, W, H, dx, eps_r, uniform).

    A: dx 0.4, H 4.0, eps 4.4, both closures, W 6.4..19.2      (10)
    B: dx 0.4, H 8.8, eps 4.4, both closures, W 6.4/9.6/12.8/19.2 (8)
    C: dx 0.2, H 4.0, eps 4.4, both closures, W 6.4/12.8        (4)
    D: uniform-fill control box W 6.4, H 2.4, dx 0.4 and 0.2,
       both closures x eps_r 1.0 and 4.4                        (8)
    """
    closures = ("open", "pec_box")
    tups = []
    for w in (6.4, 9.6, 12.8, 16.0, 19.2):
        for c in closures:
            tups.append(("A", c, w, 4.0, 0.4, 4.4, False))
    for w in (6.4, 9.6, 12.8, 19.2):
        for c in closures:
            tups.append(("B", c, w, 8.8, 0.4, 4.4, False))
    for w in (6.4, 12.8):
        for c in closures:
            tups.append(("C", c, w, 4.0, 0.2, 4.4, False))
    for dx in (0.4, 0.2):
        for c in closures:
            for eps_r in (1.0, 4.4):
                tups.append(("D", c, 6.4, 2.4, dx, eps_r, True))
    return tups


def thread_tuples():
    """The 3 structured cases of the thread-count arm (all members of S)."""
    return [
        ("T", "pec_box", 6.4, 4.0, 0.4, 4.4, False),
        ("T", "open", 6.4, 8.8, 0.4, 4.4, False),
        ("T", "open", 6.4, 4.0, 0.2, 4.4, False),
    ]


def describe_tuple(tup):
    return ("(group %s, closure=%s, box_w_mm=%g, box_h_mm=%g, dx_mm=%g, eps_r=%g, uniform=%s)"
            % (tup[0], tup[1], tup[2], tup[3], tup[4], tup[5], tup[6]))


def spec_matches(spec, tup):
    """Does a record's spec carry exactly this tuple's fields?"""
    _, closure, w, h, dx, eps_r, uniform = tup
    if not isinstance(spec, dict):
        return False
    if spec.get("closure") != closure:
        return False
    for name, want in (("box_w_mm", w), ("box_h_mm", h), ("dx_mm", dx), ("eps_r", eps_r)):
        try:
            got = float(spec[name])
        except (KeyError, TypeError, ValueError):
            return False
        if abs(got - float(want)) > FLOAT_TOL:
            return False
    have_uniform = spec.get("uniform_eps") is not None
    return have_uniform == bool(uniform)


def load_baseline_records(cases_dir=BASELINE_CASES):
    """Every committed baseline record, keyed by filename stem."""
    recs = {}
    for path in sorted(Path(cases_dir).glob("*.json")):
        rec = load_json(path)
        if isinstance(rec, dict):
            recs[path.stem] = rec
    return recs


def resolve_key(baseline, tup):
    """Exactly ONE baseline record must match the tuple; else abort naming it."""
    hits = [k for k, rec in sorted(baseline.items()) if spec_matches(rec.get("spec"), tup)]
    if len(hits) != 1:
        raise SystemExit("ABORT: tuple %s matches %d baseline record(s) (%s); exactly one required"
                         % (describe_tuple(tup), len(hits), ", ".join(hits) or "none"))
    return hits[0]


def check_baseline(baseline, tup):
    """Resolve a tuple to its key and verify the baseline record, or abort."""
    key = resolve_key(baseline, tup)
    rec = baseline[key]
    if rec.get("key") != key:
        raise SystemExit("ABORT: baseline record %s carries key %r" % (key, rec.get("key")))
    if rec.get("status") != "ok":
        raise SystemExit("ABORT: baseline record %s has status %r, need 'ok'"
                         % (key, rec.get("status")))
    if not spec_matches(rec.get("spec"), tup):
        raise SystemExit("ABORT: baseline spec of %s disagrees with %s"
                         % (key, describe_tuple(tup)))
    res = rec.get("result") or {}
    n_dof = res.get("n_dof")
    wall = rec.get("wall_s")
    if n_dof is None or wall is None:
        raise SystemExit("ABORT: baseline record %s has no n_dof / wall_s" % key)
    return key, int(n_dof), float(wall)


def startup_check(baseline, repeats, with_threads, tag):
    """Print the whole selection and its expected cost; abort on any mismatch."""
    say("== STARTUP CHECK ==")
    say("tag              : %s" % tag)
    say("baseline records : %s (%d records on disk)"
        % (rel_to_repo(BASELINE_CASES), len(baseline)))
    say("runner           : %s" % rel_to_repo(RUNNER))
    if not RUNNER.is_file():
        raise SystemExit("ABORT: runner not found at %s" % RUNNER)

    repeat_keys, repeat_n_dof, repeat_wall, group_of = [], {}, {}, {}
    for tup in selection_tuples():
        key, n_dof, wall = check_baseline(baseline, tup)
        if key in repeat_wall:
            raise SystemExit("ABORT: selection tuple %s resolves to %s, already selected by group %s"
                             % (describe_tuple(tup), key, group_of[key]))
        repeat_keys.append(key)
        repeat_n_dof[key] = n_dof
        repeat_wall[key] = wall
        group_of[key] = tup[0]
    if len(repeat_keys) != 30:
        raise SystemExit("ABORT: selection S resolved to %d keys, expected 30" % len(repeat_keys))

    thread_keys, thread_n_dof, thread_wall = [], {}, {}
    for tup in thread_tuples():
        key, n_dof, wall = check_baseline(baseline, tup)
        if key not in repeat_wall:
            raise SystemExit("ABORT: thread-arm tuple %s resolves to %s, which is not in selection S"
                             % (describe_tuple(tup), key))
        thread_keys.append(key)
        thread_n_dof[key] = n_dof
        thread_wall[key] = wall

    say("")
    say("selection S: %d cases (all baseline records present, status ok, spec agrees)"
        % len(repeat_keys))
    say("  %-46s %-5s %6s %11s" % ("key", "group", "n_dof", "wall_s"))
    for key in repeat_keys:
        say("  %-46s %-5s %6d %11.3f"
            % (key, group_of[key], repeat_n_dof[key], repeat_wall[key]))
    say("  %-46s %-5s %6s %11.3f" % ("TOTAL (30 cases)", "", "",
                                    sum(repeat_wall[k] for k in repeat_keys)))
    say("")
    say("thread arm: %d cases" % len(thread_keys))
    for key in thread_keys:
        say("  %-46s %-5s %6d %11.3f" % (key, "T", thread_n_dof[key], thread_wall[key]))
    say("  %-46s %-5s %6s %11.3f" % ("TOTAL (3 cases)", "", "",
                                    sum(thread_wall[k] for k in thread_keys)))
    say("")

    total = 0.0
    for r in range(1, repeats + 1):
        per = sum(repeat_wall[k] for k in repeat_keys)
        total += per
        say("[eta] r%d: %.1f s (%s) for %d case(s)" % (r, per, fmt_duration(per), len(repeat_keys)))
    if with_threads:
        per = sum(thread_wall[k] for k in thread_keys)
        for t in THREAD_SETTINGS:
            total += per
            say("[eta] t%d: %.1f s (%s) for %d case(s), thread env %s=%d"
                % (t, per, fmt_duration(per), len(thread_keys), THREAD_ENV_VARS[0], t))
    say("[eta] total expected wall time: %.1f s (%s)" % (total, fmt_duration(total)))
    say("")
    say("== STARTUP CHECK PASSED: %d repeat keys + %d thread-arm keys resolved, "
        "all baseline records ok ==" % (len(repeat_keys), len(thread_keys)))
    return repeat_keys, repeat_wall, thread_keys, thread_wall


# ---------------------------------------------------------------------------
# phases: run one repeat directory through the existing driver
# ---------------------------------------------------------------------------
def make_phases(tag, repeats, with_threads, repeat_keys, thread_keys):
    root = OUT_ROOT / "repeat" / tag
    phases = []
    for r in range(1, repeats + 1):
        phases.append({"name": "r%d" % r, "out": root / ("r%d" % r),
                       "threads": None, "keys": repeat_keys})
    if with_threads:
        for t in THREAD_SETTINGS:
            phases.append({"name": "t%d" % t, "out": root / "threads" / ("t%d" % t),
                           "threads": int(t), "keys": thread_keys})
    return phases


def scan_phase(phase):
    """(ok_keys, not_ok_keys, records) for one phase's cases directory."""
    cases_dir = phase["out"] / "cases"
    recs, ok, pending = {}, [], []
    for key in phase["keys"]:
        rec = load_json(cases_dir / (key + ".json"))
        recs[key] = rec
        if isinstance(rec, dict) and rec.get("status") == "ok":
            ok.append(key)
        else:
            pending.append(key)
    return ok, pending, recs


def thread_env_snapshot():
    return {var: os.environ.get(var) for var in THREAD_ENV_VARS}


def dist_version(name):
    try:
        return metadata.version(name)
    except Exception:
        return None


def meta_entry(phase, args, started, ended):
    return {
        "tag": args.tag,
        "phase": phase["name"],
        "out_dir": rel_to_repo(phase["out"]),
        "keys": list(phase["keys"]),
        "thread_env_set": (None if phase["threads"] is None
                           else {var: str(phase["threads"]) for var in THREAD_ENV_VARS}),
        "platform": platform.platform(),
        "python": sys.version.split()[0],
        "numpy": dist_version("numpy"),
        "scipy": dist_version("scipy"),
        "cpu_count": os.cpu_count(),
        "inherited_thread_env": thread_env_snapshot(),
        "started": started,
        "ended": ended,
    }


def write_meta(path, entry):
    """Overwrite meta.json, keeping the entries of phases not touched now."""
    data = {}
    old = load_json(path)
    if isinstance(old, dict):
        data = {k: v for k, v in old.items() if isinstance(v, dict)}
    data[entry["phase"]] = entry
    write_json(path, data)


def run_phase(phase, baseline_wall, args):
    """Run (or skip) one phase; return its meta entry, or None if skipped."""
    name = phase["name"]
    ok, pending, _ = scan_phase(phase)
    if not pending:
        say("[phase %s] already complete, skipping (%d / %d records with status ok)"
            % (name, len(ok), len(phase["keys"])))
        return None

    expected_s = sum(baseline_wall[k] for k in pending)
    started = iso_now()
    say("[phase %s] out           : %s" % (name, rel_to_repo(phase["out"])))
    say("[phase %s] pending       : %d of %d case(s)" % (name, len(pending), len(phase["keys"])))
    if phase["threads"] is None:
        say("[phase %s] thread env    : inherited from this process (nothing overridden)" % name)
    else:
        say("[phase %s] thread env    : %s = %d (subprocess environment only)"
            % (name, ", ".join(THREAD_ENV_VARS), phase["threads"]))
    say("[phase %s] expected wall : %.1f s (%s), summing the baseline wall_s of the pending cases"
        % (name, expected_s, fmt_duration(expected_s)))
    say("[phase %s] start         : %s" % (name, started))
    say("")

    cmd = [sys.executable, "-u", str(RUNNER), "--out", str(phase["out"]), "--max-gb", MAX_GB]
    for key in phase["keys"]:
        cmd += ["--only", key]
    env = None
    if phase["threads"] is not None:
        env = dict(os.environ)
        for var in THREAD_ENV_VARS:
            env[var] = str(phase["threads"])

    t0 = time.time()
    rc = subprocess.run(cmd, env=env).returncode
    wall = time.time() - t0
    ended = iso_now()

    ok2, pending2, recs2 = scan_phase(phase)
    sum_wall = sum(float(recs2[k].get("wall_s") or 0.0) for k in ok2)
    say("")
    say("[phase %s] done: %d ok / %d expected, sum wall_s = %.1f s, phase wall = %.1f s (%s)%s"
        % (name, len(ok2), len(phase["keys"]), sum_wall, wall, fmt_duration(wall),
           "" if rc == 0 else ", driver exit code %d" % rc))
    if pending2:
        for key in pending2:
            rec = recs2[key]
            status = rec.get("status") if isinstance(rec, dict) else "MISSING"
            say("[phase %s]   NOT OK: %s (status %s)" % (name, key, status))
        say("[phase %s]   %d case(s) did not end ok; continuing with the next phase"
            % (name, len(pending2)))
    if rc == 2:
        raise SystemExit("ABORT: the driver refused the command line (exit 2) for phase %s" % name)
    return meta_entry(phase, args, started, ended)


# ---------------------------------------------------------------------------
# analysis
# ---------------------------------------------------------------------------
def abs_diff(a, b):
    if a is None or b is None:
        return None
    return abs(float(a) - float(b))


def same(a, b):
    if a is None or b is None:
        return None
    return a == b


def compare_case(phase_name, key, base, rep):
    """One comparison row: repeat record vs baseline record for one case."""
    bs = base.get("spec") or {}
    br = base.get("result") or {}
    b_beta = br.get("beta")
    b_bsq = br.get("beta_sq")
    row = {
        "phase": phase_name, "key": key,
        "closure": bs.get("closure"),
        "box_w_mm": bs.get("box_w_mm"), "box_h_mm": bs.get("box_h_mm"),
        "dx_mm": bs.get("dx_mm"), "n_dof": br.get("n_dof"),
        "beta_baseline": b_beta,
        "beta_repeat": None, "dbeta_abs": None, "dbeta_rel": None,
        "beta_bit_identical": None, "dbeta_sq_rel": None,
        "eps_eff_abs_diff": None, "residual_abs_diff": None,
        "curl_abs_abs_diff": None, "chosen_same": None,
        "n_candidates_same": None, "spec_hash_same": None,
        "dense_max_same": None, "status_repeat": "MISSING",
        "wall_s_repeat": None,
    }
    if not isinstance(rep, dict):
        return row
    row["status_repeat"] = rep.get("status", "MISSING")
    row["wall_s_repeat"] = rep.get("wall_s")
    rr = rep.get("result")
    if not isinstance(rr, dict):
        return row
    r_beta = rr.get("beta")
    if r_beta is not None and b_beta is not None:
        row["beta_repeat"] = r_beta
        row["dbeta_abs"] = r_beta - b_beta
        row["beta_bit_identical"] = (r_beta == b_beta)
        if b_beta != 0.0:
            row["dbeta_rel"] = (r_beta - b_beta) / b_beta
    r_bsq = rr.get("beta_sq")
    if r_bsq is not None and b_bsq not in (None, 0.0):
        row["dbeta_sq_rel"] = (r_bsq - b_bsq) / b_bsq
    row["eps_eff_abs_diff"] = abs_diff(rr.get("eps_eff"), br.get("eps_eff"))
    row["residual_abs_diff"] = abs_diff(rr.get("residual"), br.get("residual"))
    row["curl_abs_abs_diff"] = abs_diff(rr.get("curl_abs"), br.get("curl_abs"))
    row["chosen_same"] = same(rr.get("chosen"), br.get("chosen"))
    row["n_candidates_same"] = same(rr.get("n_candidates"), br.get("n_candidates"))
    row["spec_hash_same"] = (rep.get("spec_hash") == base.get("spec_hash"))
    row["dense_max_same"] = (rep.get("mode2d_dense_max") == base.get("mode2d_dense_max"))
    return row


def collect_rows(phases, baseline):
    rows = []
    for phase in phases:
        cases_dir = phase["out"] / "cases"
        for key in phase["keys"]:
            rep = load_json(cases_dir / (key + ".json"))
            rows.append(compare_case(phase["name"], key, baseline[key], rep))
    return rows


def aggregate(rows):
    agg = {"n_rows": len(rows), "n_compared": 0,
           "n_bit_identical": 0, "max_abs": None, "max_abs_key": None,
           "max_rel": None, "max_rel_key": None,
           "chosen_mismatch": [], "n_candidates_mismatch": [],
           "spec_hash_mismatch": [], "dense_max_mismatch": [],
           "status_not_ok": [], "missing": []}
    for row in rows:
        if row["status_repeat"] != "ok":
            agg["status_not_ok"].append((row["key"], row["status_repeat"]))
            if row["status_repeat"] == "MISSING":
                agg["missing"].append(row["key"])
        if row["beta_repeat"] is None:
            continue
        agg["n_compared"] += 1
        if row["beta_bit_identical"]:
            agg["n_bit_identical"] += 1
        d = abs(row["dbeta_abs"])
        if agg["max_abs"] is None or d > agg["max_abs"]:
            agg["max_abs"], agg["max_abs_key"] = d, row["key"]
        r = None if row["dbeta_rel"] is None else abs(row["dbeta_rel"])
        if r is not None and (agg["max_rel"] is None or r > agg["max_rel"]):
            agg["max_rel"], agg["max_rel_key"] = r, row["key"]
        if row["chosen_same"] is False:
            agg["chosen_mismatch"].append(row["key"])
        if row["n_candidates_same"] is False:
            agg["n_candidates_mismatch"].append(row["key"])
        if row["spec_hash_same"] is False:
            agg["spec_hash_mismatch"].append(row["key"])
        if row["dense_max_same"] is False:
            agg["dense_max_mismatch"].append(row["key"])
    return agg


def agg_lines(label, agg):
    """The aggregate block, shared verbatim by the report and stdout."""
    return [
        "%s -- %d of %d case(s) carry a repeat record with a result"
        % (label, agg["n_compared"], agg["n_rows"]),
        "  max |beta_repeat - beta_baseline| (rad/m) : %s%s"
        % (nz(agg["max_abs"]), at_key(agg["max_abs_key"])),
        "  max relative |dbeta| / beta_baseline      : %s%s"
        % (nz(agg["max_rel"]), at_key(agg["max_rel_key"])),
        "  bit-identical betas (beta_repeat == beta_baseline) : %d / %d"
        % (agg["n_bit_identical"], agg["n_compared"]),
        "  chosen differs                            : %s" % as_list(agg["chosen_mismatch"]),
        "  n_candidates differs                      : %s" % as_list(agg["n_candidates_mismatch"]),
        "  spec_hash mismatch                        : %s" % as_list(agg["spec_hash_mismatch"]),
        "  mode2d_dense_max mismatch                 : %s" % as_list(agg["dense_max_mismatch"]),
        "  repeat status other than ok               : %s"
        % as_list(["%s (%s)" % kv for kv in agg["status_not_ok"]]),
    ]


def case_row_cells(row):
    return [row["key"], str(row["n_dof"]), fmt_beta(row["beta_baseline"]),
            fmt_beta(row["beta_repeat"]), fmt_diff(row["dbeta_abs"]),
            fmt_diff(row["dbeta_sq_rel"]), fmt_diff(row["eps_eff_abs_diff"]),
            fmt_diff(row["residual_abs_diff"]), fmt_diff(row["curl_abs_abs_diff"]),
            fmt_bool(row["chosen_same"]), fmt_bool(row["n_candidates_same"]),
            fmt_bool(row["spec_hash_same"]), fmt_bool(row["dense_max_same"]),
            str(row["status_repeat"]),
            "" if row["wall_s_repeat"] is None else "%.3f" % row["wall_s_repeat"]]


CASE_HEADERS = ["key", "n_dof", "beta_base", "beta_rep", "dbeta_abs", "dbeta_sq_rel",
                "deps_eff", "dresid", "dcurl", "chosen=", "n_cand=", "hash=",
                "dense=", "status", "wall_s_rep"]


def md_table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |",
             "|" + "|".join(["---"] * len(headers)) + "|"]
    for cells in rows:
        lines.append("| " + " | ".join(str(c) for c in cells) + " |")
    return lines


def csv_cells(row):
    out = []
    for name in CSV_COLUMNS:
        value = row[name]
        if name in ("beta_baseline", "beta_repeat"):
            out.append(fmt_beta(value))
        elif name in ("dbeta_abs", "dbeta_rel", "dbeta_sq_rel", "eps_eff_abs_diff",
                      "residual_abs_diff", "curl_abs_abs_diff"):
            out.append(fmt_diff(value))
        elif name in ("beta_bit_identical", "chosen_same", "n_candidates_same",
                      "spec_hash_same", "dense_max_same"):
            out.append(fmt_bool(value))
        elif name == "wall_s_repeat":
            out.append("" if value is None else "%.6f" % float(value))
        elif name == "n_dof":
            out.append("" if value is None else str(int(value)))
        elif value is None:
            out.append("")
        else:
            out.append(str(value))
    return out


def analyse(args, repeat_phases, thread_phases, baseline):
    """Write repeatability.csv and repeatability.md; return the summary lines."""
    root = OUT_ROOT / "repeat" / args.tag
    rows = collect_rows(repeat_phases, baseline)
    per_phase = {}
    for phase in repeat_phases:
        per_phase[phase["name"]] = aggregate([r for r in rows if r["phase"] == phase["name"]])
    overall = aggregate(rows)

    # ---- CSV
    csv_path = root / "repeatability.csv"
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [",".join(CSV_COLUMNS)]
    for row in rows:
        lines.append(",".join(csv_cells(row)))
    with open(str(csv_path), "w") as fh:
        fh.write("\n".join(lines) + "\n")

    # ---- thread arm rows
    thread_tables = []
    for phase in thread_phases:
        trows = collect_rows([phase], baseline)
        thread_tables.append((phase, trows, aggregate(trows)))

    # ---- markdown
    md = []
    md.append("# Repeatability report -- tag %s" % args.tag)
    md.append("")
    md.append("Baseline records: `%s/<key>.json` (read only, never written)."
              % rel_to_repo(BASELINE_CASES))
    md.append("")
    md.append("Repeat phases compared: %s (%d phase(s), %d case(s) each)."
              % (", ".join(p["name"] for p in repeat_phases), len(repeat_phases),
                 len(repeat_phases[0]["keys"]) if repeat_phases else 0))
    if args.no_threads:
        md.append("Thread-count arm: disabled (`--no-threads`).")
    else:
        md.append("Thread-count arm: %s, %s set to 1 and to 4 in the subprocess environment; "
                  "%d case(s) each."
                  % (", ".join(p["name"] for p in thread_phases),
                     ", ".join("`%s`" % v for v in THREAD_ENV_VARS),
                     len(thread_phases[0]["keys"]) if thread_phases else 0))
    md.append("")
    md.append("Zero is printed as `0`; every non-zero difference is printed in `%.6e` form, "
              "so a spread below 1e-12 is never rounded to `0.0`.")
    md.append("")

    md.append("## Aggregate")
    md.append("")
    summary_lines = []
    for name, agg in per_phase.items():
        block = agg_lines(name, agg)
        summary_lines += block
        md.append("### %s" % name)
        md.append("")
        md.append("    " + "\n    ".join(block))
        md.append("")
    block = agg_lines("overall (%s)" % ", ".join(per_phase.keys()), overall)
    summary_lines += block
    md.append("### overall")
    md.append("")
    md.append("    " + "\n    ".join(block))
    md.append("")

    md.append("## Per-case comparison")
    md.append("")
    for phase in repeat_phases:
        md.append("### %s" % phase["name"])
        md.append("")
        md += md_table(CASE_HEADERS,
                       [case_row_cells(r) for r in rows if r["phase"] == phase["name"]])
        md.append("")

    md.append("## Thread-count arm")
    md.append("")
    if args.no_threads:
        md.append("Not run (`--no-threads`).")
        md.append("")
    else:
        for phase, trows, tagg in thread_tables:
            md.append("### threads = %d (`%s`)"
                      % (phase["threads"], rel_to_repo(phase["out"])))
            md.append("")
            md += md_table(CASE_HEADERS, [case_row_cells(r) for r in trows])
            md.append("")
            md += ["    " + line for line in agg_lines("t%d vs baseline" % phase["threads"], tagg)]
            md.append("")

    md_path = root / "repeatability.md"
    with open(str(md_path), "w") as fh:
        fh.write("\n".join(md) + "\n")

    say("== ANALYSIS ==")
    for line in summary_lines:
        say(line)
    say("")
    for phase, _, tagg in thread_tables:
        for line in agg_lines("t%d (threads=%d) vs baseline" % (phase["threads"], phase["threads"]),
                              tagg):
            say(line)
    say("")
    say("wrote %s" % rel_to_repo(csv_path))
    say("wrote %s" % rel_to_repo(md_path))
    return summary_lines


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def parse_args(argv):
    ap = argparse.ArgumentParser(
        description="Restartable repeat driver and analysis for the solver-repeatability "
                    "measurement (docs/design/repeatability_plan_2026_12_14.md).",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tag", default="2026_12_14", metavar="TAG",
                    help="run tag; outputs go to out/repeat/<tag>/ (default 2026_12_14)")
    ap.add_argument("--repeats", type=int, default=3, metavar="N",
                    help="number of repeat phases r1..rN (default 3)")
    ap.add_argument("--analyse-only", action="store_true",
                    help="skip every solve phase; only resolve the selection and re-run the "
                         "analysis over the records already on disk")
    ap.add_argument("--no-threads", action="store_true",
                    help="skip the t1/t4 thread-count arm")
    return ap.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    if args.repeats < 1:
        say("REFUSED: --repeats %d; need at least one repeat phase" % args.repeats)
        return 2

    baseline = load_baseline_records()
    if not baseline:
        say("ABORT: no baseline records under %s" % rel_to_repo(BASELINE_CASES))
        return 2

    say("run_repeatability.py -- tag %s, %d repeat phase(s), thread arm %s"
        % (args.tag, args.repeats, "off" if args.no_threads else "on"))
    repeat_keys, repeat_wall, thread_keys, thread_wall = startup_check(
        baseline, args.repeats, not args.no_threads, args.tag)

    repeat_phases = make_phases(args.tag, args.repeats, False, repeat_keys, repeat_keys)
    thread_phases = ([] if args.no_threads
                     else make_phases(args.tag, 0, True, repeat_keys, thread_keys))
    all_wall = dict(repeat_wall)
    all_wall.update(thread_wall)

    if not args.analyse_only:
        root = OUT_ROOT / "repeat" / args.tag
        meta_path = root / "meta.json"
        root.mkdir(parents=True, exist_ok=True)
        for phase in repeat_phases + thread_phases:
            entry = run_phase(phase, all_wall, args)
            if entry is not None:
                write_meta(meta_path, entry)
                say("[phase %s] meta written to %s" % (phase["name"], rel_to_repo(meta_path)))
            say("")

    analyse(args, repeat_phases, thread_phases, baseline)
    return 0


if __name__ == "__main__":
    sys.exit(main())
