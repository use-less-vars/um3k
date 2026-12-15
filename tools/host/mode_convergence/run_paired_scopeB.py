#!/usr/bin/env python3
"""Scope-B paired two-session acquisition driver.

Implements the normative spec in
``docs/design/preregistration_paired_two_session_scopeB_2026_12_15_rev2.md``
sections 4.3-4.7 (thread pinning, environment, provenance/source-tree
integrity, freeze + driver interface) and section 6 (meta.json / record
schema, attempts, incarnations, retries).

NOTHING here may be launched without a separate TE launch authorisation.
"""

import os
import sys

# ---------------------------------------------------------------------------
# 1. THREAD PINNING (rev2 4.3) -- MUST happen before numpy / the runner is
#    imported: those libraries read these variables at import time.
# ---------------------------------------------------------------------------
THREAD_VARS = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS",
               "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS")

#: values seen in the environment BEFORE this driver set them
THREAD_ENV_INHERITED = {k: os.environ.get(k) for k in THREAD_VARS}

for _k in THREAD_VARS:
    os.environ[_k] = "1"

#: the value this driver set (recorded in meta.env.thread_env_set)
THREAD_ENV_SET = {k: os.environ.get(k) for k in THREAD_VARS}

sys.dont_write_bytecode = True

import argparse
import csv
import datetime
import glob
import hashlib
import json
import subprocess
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import run_mode_convergence as runner  # noqa: E402  (import after env set)

TAG = "pairedB"
SCHEMA = "pairedB_meta_v1"
MANIFEST_REL = ("docs/design/"
                "preregistration_paired_two_session_scopeB_2026_12_15.configs.csv")
PREREG_REL = ("docs/design/"
              "preregistration_paired_two_session_scopeB_2026_12_15_rev2.md")
RULING_REL = "docs/design/te_ruling_2026_12_15_scopeB_preregistration.md"
OUT_PARENT_REL = os.path.join("tools", "host", "mode_convergence", "out",
                              "paired", TAG)
RUNNER_REL = os.path.join("tools", "host", "mode_convergence",
                          "run_mode_convergence.py")
DRIVER_REL = os.path.join("tools", "host", "mode_convergence",
                          "run_paired_scopeB.py")
ANALYSER_REL = os.path.join("tools", "host", "mode_convergence",
                            "analyse_paired_scopeB.py")
SOLVER_REL = os.path.join("emfit", "mode2d.py")
EMFIT_DIR_REL = "emfit"
BUILD_CPP_REL = os.path.join("build", "cpp")
EXPECTED_ROWS = 30
MAX_ATTEMPTS = 2          # at most one retry per key per block (rev2 6.4)
NOTE_LIMIT = 300


class GitUnavailable(RuntimeError):
    """The `git` binary could not be executed (fail closed, no override)."""


class Fatal(RuntimeError):
    """A preregistered fatal condition: exit non-zero, write no solve."""


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------
def say(msg):
    sys.stdout.write(str(msg) + "\n")
    sys.stdout.flush()


def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).replace(
        microsecond=0).isoformat().replace("+00:00", "Z")


def sha256_file(path):
    """sha256 hex of a file, or None when it does not exist."""
    if not os.path.isfile(path):
        return None
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def repo_path(rel):
    return os.path.join(REPO_ROOT, rel)


def rel_to_repo(path):
    return os.path.relpath(os.path.abspath(path), REPO_ROOT).replace(os.sep, "/")


def write_json_atomic(path, payload):
    """Same style as the campaign runner: indent=1, sort_keys=True."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = "%s.tmp.%d" % (path, os.getpid())
    with open(tmp, "w") as fh:
        json.dump(payload, fh, indent=1, sort_keys=True)
        fh.write("\n")
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


def load_json(path):
    try:
        with open(path) as fh:
            return json.load(fh)
    except Exception:
        return None


# ---------------------------------------------------------------------------
# 2. git seam (rev2 4.5) -- monkeypatchable, fail-closed
# ---------------------------------------------------------------------------
def git_provider(args):
    """Run `git <args>` at the repo root and return stdout.

    Raises ``GitUnavailable`` when the git binary is missing.  Tests may
    monkeypatch ``run_paired_scopeB.git_provider``; there is no env-var or
    CLI override: git being unavailable is fatal.
    """
    try:
        proc = subprocess.run(["git"] + list(args), cwd=REPO_ROOT,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except (FileNotFoundError, PermissionError, OSError) as exc:
        raise GitUnavailable("git binary unavailable: %s" % exc)
    if proc.returncode == 127:
        raise GitUnavailable("git binary unavailable (rc=127)")
    if proc.returncode != 0:
        raise Fatal("git %s failed (rc=%d): %s" % (
            " ".join(args), proc.returncode,
            runner.truncate(proc.stderr.decode("utf-8", "replace"), 200)))
    return proc.stdout.decode("utf-8", "replace")


def dirty_tracked_paths():
    """`git status --porcelain --untracked-files=no`, parsed to path strings."""
    out = git_provider(["status", "--porcelain", "--untracked-files=no"])
    paths = []
    for line in out.splitlines():
        if not line.strip():
            continue
        paths.append(line[3:].strip())
    return paths


# ---------------------------------------------------------------------------
# 3. thread assert (rev2 4.3)
# ---------------------------------------------------------------------------
class ThreadChecks(object):
    def __init__(self):
        self.sequence = 0
        self.checks = []

    def check(self, when, key=None):
        self.sequence += 1
        values = {k: os.environ.get(k) for k in THREAD_VARS}
        ok = all(values[k] == "1" for k in THREAD_VARS)
        entry = {"when": when, "key": key, "sequence": self.sequence,
                 "ok": bool(ok), "values": values}
        self.checks.append(entry)
        if not ok:
            raise Fatal("thread env assert failed (%s, key=%r): %s"
                        % (when, key, values))
        return entry


def assert_thread_env(when, key=None):
    """Module-level seam: assert all four thread vars equal '1'."""
    values = {k: os.environ.get(k) for k in THREAD_VARS}
    if not all(values[k] == "1" for k in THREAD_VARS):
        raise Fatal("thread env assert failed (%s, key=%r): %s"
                    % (when, key, values))
    return {"ok": True, "values": values}


# ---------------------------------------------------------------------------
# 4. manifest -> specs (rev2 3.2)
# ---------------------------------------------------------------------------
def load_manifest():
    path = repo_path(MANIFEST_REL)
    with open(path, newline="") as fh:
        rows = list(csv.DictReader(fh))
    if len(rows) != EXPECTED_ROWS:
        raise Fatal("manifest has %d rows, expected %d"
                    % (len(rows), EXPECTED_ROWS))
    return rows


def spec_from_row(row):
    """Exhaustive deterministic mapping of rev2 3.2, from the ROW alone."""
    spec = runner.make_spec(row["closure"], float(row["box_w_mm"]),
                            float(row["box_h_mm"]), float(row["dx_mm"]))
    spec["strip_w_mm"] = float(row["strip_w_mm"])
    spec["sub_h_mm"] = float(row["sub_h_mm"])
    spec["f_ghz"] = float(row["f_ghz"])
    uniform = (row.get("uniform_eps") or "").strip()
    guard = (row.get("guard") or "").strip()
    if uniform == "":
        # physical row: exactly the eight make_spec keys
        if guard != "":
            raise Fatal("physical row %s carries a guard value %r"
                        % (row["key"], guard))
        spec["eps_r"] = float(row["eps_r"])
    else:
        if guard.lower() != "false":
            raise Fatal("control row %s guard=%r, expected 'false'"
                        % (row["key"], guard))
        spec["eps_r"] = float(uniform)
        spec["uniform_eps"] = float(uniform)
        spec["guard"] = False
    return spec


def check_row(row, spec):
    """Rebuilt key / spec_hash / predictor must all match the manifest row."""
    key = runner.case_key(spec)
    if key != row["key"]:
        raise Fatal("key mismatch: rebuilt %r != manifest %r"
                    % (key, row["key"]))
    sh = runner.spec_hash(spec)
    if sh != row["spec_hash"]:
        raise Fatal("spec_hash mismatch for %s: rebuilt %s != manifest %s"
                    % (key, sh, row["spec_hash"]))
    pred = runner.predict(spec)
    ndof = int(pred["n_dof_est"])
    if ndof != int(row["predicted_n_dof"]):
        raise Fatal("n_dof mismatch for %s: %d != %s"
                    % (key, ndof, row["predicted_n_dof"]))
    # the manifest prints 6 decimals, so compare at 1e-6 (abs)
    for field, got in (("predicted_gb", pred["ram_gb"]),
                       ("predicted_wall_s", pred["wall_s_est"])):
        want = float(row[field])
        if abs(got - want) > 1e-6:
            raise Fatal("%s mismatch for %s: %.9f != %.9f"
                        % (field, key, got, want))
    return ndof, pred["ram_gb"], pred["wall_s_est"]


# ---------------------------------------------------------------------------
# 5. source-tree integrity (rev2 4.5)
# ---------------------------------------------------------------------------
def hash_sources():
    """sha256 of runner / driver / analyser / solver package / extensions."""
    analyser_sha = sha256_file(repo_path(ANALYSER_REL))
    solver_path = repo_path(SOLVER_REL)
    package_files = {}
    emfit_dir = repo_path(EMFIT_DIR_REL)
    for dirpath, dirnames, filenames in os.walk(emfit_dir):
        dirnames.sort()
        for name in sorted(filenames):
            if not name.endswith(".py"):
                continue
            full = os.path.join(dirpath, name)
            package_files[rel_to_repo(full)] = sha256_file(full)
    package_files = dict(sorted(package_files.items()))
    package_digest = hashlib.sha256(
        json.dumps(package_files, sort_keys=True).encode("utf-8")).hexdigest()

    compiled = {}
    for mod in list(sys.modules.values()):
        mod_file = getattr(mod, "__file__", None)
        if not mod_file:
            continue
        full = os.path.abspath(mod_file)
        if os.sep.join(BUILD_CPP_REL.split(os.sep)) in full and os.path.isfile(full):
            compiled[rel_to_repo(full)] = sha256_file(full)
    build_dir = repo_path(BUILD_CPP_REL)
    if not compiled and os.path.isdir(build_dir):
        for full in sorted(glob.glob(os.path.join(build_dir, "**", "*.so"),
                                     recursive=True)):
            compiled[rel_to_repo(full)] = sha256_file(full)
    compiled = dict(sorted(compiled.items()))

    return {
        "runner": {"path": RUNNER_REL.replace(os.sep, "/"),
                   "sha256": sha256_file(repo_path(RUNNER_REL))},
        "driver": {"path": DRIVER_REL.replace(os.sep, "/"),
                   "sha256": sha256_file(repo_path(DRIVER_REL))},
        "analyser": {"path": ANALYSER_REL.replace(os.sep, "/"),
                     "sha256": analyser_sha,
                     "note": (None if analyser_sha is not None else
                              "analyser file not present at block start")},
        "solver": {"module": "emfit.mode2d",
                   "file": SOLVER_REL.replace(os.sep, "/"),
                   "sha256": sha256_file(solver_path),
                   "package_files": package_files,
                   "package_digest": package_digest,
                   "compiled_extensions": compiled},
    }


def solver_fingerprint(sources):
    """The value re-checked immediately before every solve."""
    solver = hash_sources()["solver"]
    return (solver["sha256"], solver["package_digest"],
            json.dumps(solver["compiled_extensions"], sort_keys=True))


def env_block(checks):
    import numpy
    import scipy
    import platform as _platform
    return {
        "platform": _platform.platform(),
        "python": _platform.python_version(),
        "numpy": numpy.__version__,
        "scipy": scipy.__version__,
        "cpu_count": os.cpu_count(),
        "thread_env_set": dict(THREAD_ENV_SET),
        "thread_env_inherited": dict(THREAD_ENV_INHERITED),
        "thread_env_asserted": True,
        "thread_assert_checks": list(checks),
    }


# ---------------------------------------------------------------------------
# 6. CLI
# ---------------------------------------------------------------------------
def parse_args(argv):
    ap = argparse.ArgumentParser(
        prog="run_paired_scopeB.py",
        description="Scope-B paired two-session acquisition driver "
                    "(rev2 preregistration; NOT AUTHORISED).")
    ap.add_argument("--block", required=True, choices=("s1", "s2"),
                    help="session block to run (s2 refuses unless s1 completed)")
    ap.add_argument("--max-gb", type=float, default=48.0,
                    help="frozen predicted-memory admission threshold (48)")
    ap.add_argument("--out", default=None,
                    help="override the block output directory "
                         "(default tools/host/mode_convergence/out/paired/"
                         "pairedB/<block>)")
    ap.add_argument("--jobs", type=int, default=1,
                    help="must be 1 (serial: rss_mb_highwater is per-process)")
    args = ap.parse_args(argv)
    if args.jobs != 1:
        ap.error("--jobs must be 1: this acquisition is strictly serial")
    return args


# ---------------------------------------------------------------------------
# 7. meta.json
# ---------------------------------------------------------------------------
def new_meta(block, block_dir, rows, sources):
    return {
        "schema": SCHEMA,
        "tag": TAG,
        "block": block,
        "out_dir": rel_to_repo(block_dir),
        "keys": [r["key"] for r in rows],
        "manifest": {"path": MANIFEST_REL, "sha256": sha256_file(repo_path(MANIFEST_REL)),
                     "rows": len(rows)},
        "prereg": {"path": PREREG_REL, "sha256": sha256_file(repo_path(PREREG_REL))},
        "ruling": {"path": RULING_REL, "sha256": sha256_file(repo_path(RULING_REL))},
        "repo_head": None,
        "sources": sources,
        "source_tree": {"clean_tracked_start": None, "clean_tracked_end": None,
                        "dirty_paths_start": [], "dirty_paths_end": [],
                        "hashes_start": {}, "hashes_end": {},
                        "per_case_recheck_ok": None},
        "env": {},
        "max_gb": 0.0,
        "gate": {"kind": "predicted_memory_admission_threshold",
                 "note": "not a physical memory ceiling"},
        "started": now_iso(),
        "ended": None,
        "completed": False,
        "completed_at": None,
        "incarnations": [],
        "attempts": {},
        "records": {},
        "failures": [],
    }


def save_meta(block_dir, meta):
    write_json_atomic(os.path.join(block_dir, "meta.json"), meta)


def fatal(block_dir, meta, msg):
    say("FATAL: %s" % msg)
    if meta is not None and block_dir:
        meta["fatal"] = runner.truncate(msg, NOTE_LIMIT)
        try:
            save_meta(block_dir, meta)
        except Exception:
            pass
    raise SystemExit(1)


# ---------------------------------------------------------------------------
# 8. per-key logic
# ---------------------------------------------------------------------------
def attempt_path(block_dir, key, n):
    return os.path.join(block_dir, "attempts", "%s.attempt%d.json" % (key, n))


def case_path_of(block_dir, key):
    return os.path.join(block_dir, "cases", "%s.json" % key)


def has_usable_record(meta, key):
    rec = (meta.get("records") or {}).get(key)
    return isinstance(rec, dict) and rec.get("status") in ("ok", "skipped_budget")


def solve_record(block, key, spec, s_hash, attempt, pred, max_gb, meta, block_dir):
    """Run one case; return the record payload (status ok|error)."""
    result, wall_s, split_note = runner.run_case(spec)
    rss = runner.rss_mb_highwater()
    rec = {
        "key": key, "spec": spec, "spec_hash": s_hash, "status": "ok",
        "result": result, "wall_s": float(wall_s),
        "predicted_n_dof": int(pred["n_dof_est"]),
        "predicted_gb": float(pred["ram_gb"]),
        "predicted_wall_s": float(pred["wall_s_est"]),
        "rss_mb_highwater": float(rss),
        "mode2d_dense_max": int(runner.DENSE_MAX_APPLIED),
        "note": split_note, "timestamp": now_iso(),
        "block": block, "attempt": int(attempt),
    }
    return rec


def gate_record(block, key, spec, s_hash, attempt, pred, max_gb):
    return {
        "key": key, "spec": spec, "spec_hash": s_hash,
        "status": "skipped_budget", "result": None,
        "predicted_n_dof": int(pred["n_dof_est"]),
        "predicted_gb": float(pred["ram_gb"]),
        "predicted_wall_s": float(pred["wall_s_est"]),
        "max_gb": float(max_gb),
        "mode2d_dense_max": int(runner.DENSE_MAX_APPLIED),
        "note": "predicted-memory admission refusal: predicted_gb > max_gb "
                "(not a runtime memory failure)",
        "timestamp": now_iso(), "block": block, "attempt": int(attempt),
    }


def error_record(block, key, spec, s_hash, attempt, pred, note):
    return {
        "key": key, "spec": spec, "spec_hash": s_hash, "status": "error",
        "result": None,
        "predicted_n_dof": int(pred["n_dof_est"]),
        "predicted_gb": float(pred["ram_gb"]),
        "predicted_wall_s": float(pred["wall_s_est"]),
        "note": runner.truncate(note, NOTE_LIMIT),
        "timestamp": now_iso(), "block": block, "attempt": int(attempt),
    }


# ---------------------------------------------------------------------------
# 9. main
# ---------------------------------------------------------------------------
def main(argv=None):
    """Entry point: parse args, then run the block under the fail-closed
    handler so a Fatal from ANY stage is reported, never left to escape."""
    args = parse_args(argv)
    try:
        return _run_block(args)
    except Fatal as exc:
        say("FATAL: %s" % exc)
        return 1


def _run_block(args):
    block = args.block
    block_dir = (os.path.abspath(args.out) if args.out
                 else repo_path(os.path.join(OUT_PARENT_REL, block)))
    meta_path = os.path.join(block_dir, "meta.json")

    # --- completed-block resume refusal (rev2 4.1, 4.7, 5.8) ---------------
    existing = load_json(meta_path)
    if isinstance(existing, dict) and existing.get("completed") is True:
        say("FATAL: block %s already completed (completed_at=%s); a completed "
            "block is never resumed" % (block, existing.get("completed_at")))
        return 1

    # --- s2 gate: s1 must have COMPLETED (rev2 4.1, 4.7) -------------------
    if block == "s2":
        s1_dir = repo_path(os.path.join(OUT_PARENT_REL, "s1"))
        s1_meta = load_json(os.path.join(s1_dir, "meta.json"))
        if not (isinstance(s1_meta, dict) and s1_meta.get("completed") is True):
            say("FATAL: block s2 refuses to start: %s records completed != true"
                % os.path.join(rel_to_repo(s1_dir), "meta.json"))
            return 1

    # --- manifest, specs, predictor checks (rev2 3.2, fatal on mismatch) ---
    rows = load_manifest()
    keys, specs, preds = [], {}, {}
    for row in rows:
        spec = spec_from_row(row)
        ndof, gb, wall = check_row(row, spec)
        keys.append(row["key"])
        specs[row["key"]] = spec
        preds[row["key"]] = {"n_dof_est": ndof, "ram_gb": gb, "wall_s_est": wall}

    # --- git-dependent provenance: FAIL CLOSED if git unavailable ----------
    try:
        repo_head = git_provider(["rev-parse", "HEAD"]).strip()
        dirty_start = dirty_tracked_paths()
    except GitUnavailable as exc:
        say("FATAL: git unavailable, source provenance cannot be established "
            "(fail closed, no solve): %s" % exc)
        return 1
    except Fatal as exc:
        say("FATAL: %s" % exc)
        return 1

    sources = hash_sources()
    meta = new_meta(block, block_dir, rows, sources)
    meta["max_gb"] = float(args.max_gb)
    meta["repo_head"] = repo_head
    if isinstance(existing, dict):
        # resume: keep block identity and start time, never reset them
        meta["started"] = existing.get("started", meta["started"])
        for field in ("incarnations", "attempts", "records", "failures"):
            meta[field] = existing.get(field, meta[field])

    checks = ThreadChecks()
    try:
        checks.check("start", None)
    except Fatal as exc:
        return fatal(block_dir, meta, str(exc))

    meta["env"] = env_block(checks.checks)
    meta["source_tree"]["clean_tracked_start"] = (len(dirty_start) == 0)
    meta["source_tree"]["dirty_paths_start"] = dirty_start
    meta["source_tree"]["hashes_start"] = {
        "runner": sources["runner"]["sha256"],
        "driver": sources["driver"]["sha256"],
        "analyser": sources["analyser"]["sha256"],
        "solver": sources["solver"]["sha256"],
        "package_digest": sources["solver"]["package_digest"],
        "compiled_extensions": sources["solver"]["compiled_extensions"],
    }

    if dirty_start:
        say("FATAL: tracked tree is dirty at block start: %s" % dirty_start)
        meta["ended"] = now_iso()
        save_meta(block_dir, meta)
        return 1

    # --- incarnation bookkeeping (rev2 5.6, 5.7, 6.5) ---------------------
    for entry in meta["incarnations"]:
        if entry.get("ended") is None:
            entry["outcome"] = "interrupted"     # touch nothing else
    inc_no = len(meta["incarnations"]) + 1
    inc = {"incarnation": inc_no, "pid": os.getpid(), "argv": list(sys.argv),
           "started": now_iso(), "ended": None, "outcome": "in_progress",
           "keys_ok": [], "keys_gated": [], "keys_skipped": []}
    meta["incarnations"].append(inc)
    save_meta(block_dir, meta)

    fingerprint = solver_fingerprint(sources)
    t_start = time.time()
    n_ok = n_gated = n_error = 0
    missing = []

    for idx, key in enumerate(keys, start=1):
        spec = specs[key]
        s_hash = runner.spec_hash(spec)
        pred = preds[key]
        if has_usable_record(meta, key):
            inc["keys_skipped"].append(key)
            say("[%s] %02d/%02d skip key=%s (already %s)"
                % (block, idx, len(keys), key, meta["records"][key]["status"]))
            save_meta(block_dir, meta)
            continue
        done_attempts = meta["attempts"].get(key, [])
        if len(done_attempts) >= MAX_ATTEMPTS:
            inc["keys_skipped"].append(key)
            missing.append(key)
            say("[%s] %02d/%02d MISSING key=%s (%d attempts used)"
                % (block, idx, len(keys), key, len(done_attempts)))
            save_meta(block_dir, meta)
            continue

        attempt = len(done_attempts) + 1
        apath = attempt_path(block_dir, key, attempt)
        cpath = case_path_of(block_dir, key)

        # ---- predicted-memory admission gate (rev2 4.7, 9.1) -------------
        if float(pred["ram_gb"]) > float(args.max_gb):
            rec = gate_record(block, key, spec, s_hash, attempt, pred,
                              args.max_gb)
            write_json_atomic(apath, rec)
            write_json_atomic(cpath, rec)
            a_sha = sha256_file(apath)
            meta["attempts"].setdefault(key, []).append(
                {"attempt": attempt, "incarnation": inc_no,
                 "status": "skipped_budget", "file": rel_to_repo(apath),
                 "sha256": a_sha, "timestamp": rec["timestamp"]})
            meta["records"][key] = {"file": rel_to_repo(cpath),
                                    "sha256": sha256_file(cpath),
                                    "status": "skipped_budget",
                                    "attempt": attempt}
            inc["keys_gated"].append(key)
            inc["keys_skipped"].append(key)
            n_gated += 1
            say("[%s] %02d/%02d gated key=%s predicted_gb=%.3f > max_gb=%.1f"
                % (block, idx, len(keys), key, pred["ram_gb"], args.max_gb))
            save_meta(block_dir, meta)
            continue

        # ---- thread assert immediately before the solve ------------------
        try:
            checks.check("pre_solve", key)
            assert_thread_env("pre_solve", key)
        except Fatal as exc:
            meta["env"] = env_block(checks.checks)
            inc["outcome"] = "aborted"
            inc["ended"] = now_iso()
            return fatal(block_dir, meta, str(exc))

        # ---- re-hash the solver immediately before the solve ------------
        if solver_fingerprint(sources) != fingerprint:
            meta["env"] = env_block(checks.checks)
            meta["source_tree"]["per_case_recheck_ok"] = False
            inc["outcome"] = "aborted"
            inc["ended"] = now_iso()
            meta["ended"] = inc["ended"]
            return fatal(block_dir, meta,
                         "solver source changed before solve of %s" % key)

        # ---- solve -------------------------------------------------------
        try:
            rec = solve_record(block, key, spec, s_hash, attempt, pred,
                               args.max_gb, meta, block_dir)
            status = "ok"
        except BaseException as exc:            # MemoryError, Exception, ...
            if isinstance(exc, SystemExit):
                raise
            rec = error_record(block, key, spec, s_hash, attempt, pred,
                               "%s: %s" % (type(exc).__name__, exc))
            status = "error"

        write_json_atomic(apath, rec)
        a_sha = sha256_file(apath)
        meta["attempts"].setdefault(key, []).append(
            {"attempt": attempt, "incarnation": inc_no, "status": status,
             "file": rel_to_repo(apath), "sha256": a_sha,
             "timestamp": rec["timestamp"]})

        if status == "ok":
            write_json_atomic(cpath, rec)
            meta["records"][key] = {"file": rel_to_repo(cpath),
                                    "sha256": sha256_file(cpath),
                                    "status": "ok", "attempt": attempt}
            inc["keys_ok"].append(key)
            n_ok += 1
            elapsed = (time.time() - t_start) / 60.0
            say("[%s] %02d/%02d ok key=%s beta=%.9f wall=%.1fs rss=%.1fMB "
                "elapsed=%.1fm" % (block, idx, len(keys), key,
                                   rec["result"]["beta"], rec["wall_s"],
                                   rec["rss_mb_highwater"], elapsed))
        else:
            meta["failures"].append(
                {"key": key, "attempt": attempt, "file": rel_to_repo(apath),
                 "sha256": a_sha, "status": status,
                 "note": rec["note"], "timestamp": rec["timestamp"]})
            if attempt >= MAX_ATTEMPTS:
                inc["keys_skipped"].append(key)
                missing.append(key)
            n_error += 1
            say("[%s] %02d/%02d %s key=%s note=%s"
                % (block, idx, len(keys), status, key, rec["note"]))
        save_meta(block_dir, meta)

    # --- per-case recheck flag, end-of-block provenance (rev2 4.5(iii)) ----
    meta["source_tree"]["per_case_recheck_ok"] = True
    try:
        dirty_end = dirty_tracked_paths()
    except (GitUnavailable, Fatal) as exc:
        # fail closed: end-of-block provenance cannot be established
        meta["source_tree"]["clean_tracked_end"] = False
        meta["source_tree"]["dirty_paths_end"] = None
        inc["outcome"] = "aborted"
        inc["ended"] = now_iso()
        meta["ended"] = inc["ended"]
        meta["env"] = env_block(checks.checks)
        return fatal(block_dir, meta,
                     "end-of-block git provenance unavailable (fail closed): "
                     "%s" % exc)
    meta["source_tree"]["clean_tracked_end"] = (len(dirty_end) == 0)
    meta["source_tree"]["dirty_paths_end"] = dirty_end
    end_sources = hash_sources()
    meta["source_tree"]["hashes_end"] = {
        "runner": end_sources["runner"]["sha256"],
        "driver": end_sources["driver"]["sha256"],
        "analyser": end_sources["analyser"]["sha256"],
        "solver": end_sources["solver"]["sha256"],
        "package_digest": end_sources["solver"]["package_digest"],
        "compiled_extensions": end_sources["solver"]["compiled_extensions"],
    }
    source_ok = (meta["source_tree"]["hashes_end"] ==
                 meta["source_tree"]["hashes_start"])
    if dirty_end or not source_ok:
        inc["outcome"] = "aborted"
        inc["ended"] = now_iso()
        meta["ended"] = inc["ended"]
        meta["env"] = env_block(checks.checks)
        return fatal(block_dir, meta,
                     "end-of-block provenance check failed (dirty=%r, "
                     "source_unchanged=%r)" % (dirty_end, source_ok))

    meta["env"] = env_block(checks.checks)
    missing = [k for k in keys if not has_usable_record(meta, k)]
    meta["ended"] = now_iso()
    inc["ended"] = meta["ended"]
    if not missing:
        meta["completed"] = True
        meta["completed_at"] = meta["ended"]
        inc["outcome"] = "completed"
    else:
        meta["completed"] = False
        inc["outcome"] = "interrupted"
    save_meta(block_dir, meta)

    say("[%s] block finished: ok=%d gated=%d error_attempts=%d completed=%s"
        % (block, n_ok, n_gated, n_error, meta["completed"]))
    if missing:
        say("[%s] NOTE: %d key(s) have no usable record and are MISSING "
            "(the analyser reports them MISSING): %s"
            % (block, len(missing), ", ".join(missing)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
