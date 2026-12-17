#!/usr/bin/env python3
"""Scope-B paired two-session acquisition driver, revision 3.

Implements the normative spec in
``docs/design/preregistration_paired_two_session_scopeB_2026_12_17_rev5.md``
sections 4.3-4.7 (thread pinning, environment, provenance/source-tree
integrity, freeze + driver interface), 4.5 Policy B (protected paths and the
frozen source-hash manifest) and section 6 (meta.json / record schema,
attempts, incarnations, retries).

Revision 3 replaces revision 2's re-stamped git HEAD with the WRITE-ONCE
anchor ``pair.json``: ``frozen_source_revision``, ``source_hashes`` and
``file_hashes`` live there and are only ever READ afterwards.  The git HEAD
of a launch is INFORMATIONAL and is recorded only as
``incarnations[i]["incarnation_head"]``.

NOTHING here may be launched without a separate TE launch authorisation.

Usage (``--ruling PATH`` is MANDATORY for BOTH blocks: TE ruling round 9):

    python3 tools/host/mode_convergence/run_paired_scopeB_rev3.py \
        --block s1 --ruling PATH
    python3 tools/host/mode_convergence/run_paired_scopeB_rev3.py \
        --block s2 --ruling PATH

``--ruling`` must name the TE ruling document that governs this acquisition.
Its path and sha256 are bound into ``pair.json`` at anchor creation and every
later launch must present the SAME document, or be refused.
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
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import run_mode_convergence as runner  # noqa: E402  (import after env set)

TAG = "pairedB_rev3"
SCHEMA = "pairedB_rev3_meta_v1"
POLICY = "B"
PAIR_SCHEMA = "pairedB_rev3_pair_v1"
PAIR_FILE_NAME = "pair.json"
MANIFEST_REL = ("docs/design/"
                "preregistration_paired_two_session_scopeB_2026_12_17_rev3"
                ".configs.csv")
PREREG_REL = ("docs/design/"
              "preregistration_paired_two_session_scopeB_2026_12_17_rev5.md")
OUT_PARENT_REL = os.path.join("tools", "host", "mode_convergence", "out",
                              "paired", TAG)
RUNNER_REL = os.path.join("tools", "host", "mode_convergence",
                          "run_mode_convergence.py")
#: repo-relative path of THIS file (hashed as sources["driver"])
DRIVER_REL = os.path.relpath(os.path.abspath(__file__),
                             REPO_ROOT).replace(os.sep, "/")
ANALYSER_REL = os.path.join("tools", "host", "mode_convergence",
                            "analyse_paired_scopeB_rev3.py")
ARCHIVER_REL = os.path.join("tools", "host", "mode_convergence",
                            "archive_paired_scopeB_rev3.py")
SOLVER_REL = os.path.join("emfit", "mode2d.py")
EMFIT_DIR_REL = "emfit"
BUILD_CPP_REL = os.path.join("build", "cpp")
EXPECTED_ROWS = 30
MAX_ATTEMPTS = 2          # at most one retry per key per block (rev2 6.4)
NOTE_LIMIT = 300

#: env var naming the directory that holds the session lock files (rev2 4.1).
#: Unset in production (the system temp dir is used); the tests point it at
#: tmp_path so a lock never collides with a real run.  The lock is NEVER
#: placed inside the pair directory: its records must stay untouched.
SESSION_LOCK_ENV = "TM_PAIRED_SESSION_LOCK_DIR"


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
# 1b. SESSION LOCK (rev2 4.1, rev5: ONE live session per PAIR DIRECTORY)
#     The lock is keyed on the ABSOLUTE PAIR DIRECTORY ALONE and NOT on the
#     block name, so s1, s2 and every incarnation of either block contend for
#     one pair-wide lock: while any process of this pair directory is live,
#     every other launch for it -- s1 or s2 -- is refused (section 4.1: the two
#     session processes must never overlap in time).  Taken atomically
#     (O_CREAT|O_EXCL) in the temp dir BEFORE the launch writes anything, and
#     released on every exit path.  A lock left behind by a killed process is
#     STALE: its pid is probed and, when dead, the lock is removed and creation
#     retried ONCE.  Every doubt fails closed.
# ---------------------------------------------------------------------------
def resolve_pair_dir(paired_dir):
    """Absolute pair directory for a ``--paired-dir`` value."""
    if not os.path.isabs(paired_dir):
        paired_dir = repo_path(paired_dir)
    return os.path.abspath(paired_dir)


def session_lock_dir():
    return os.environ.get(SESSION_LOCK_ENV) or tempfile.gettempdir()


def session_lock_path(pair_dir):
    """Pair-wide lock file for the resolved pair directory.

    Keyed on the ABSOLUTE PAIR DIRECTORY ALONE: the block name is NOT part
    of the name, so s1, s2 and every incarnation of either block contend
    for the same lock file (section 4.1, revision 5).
    """
    digest = hashlib.sha256(
        os.path.abspath(pair_dir).encode("utf-8")).hexdigest()[:8]
    return os.path.join(session_lock_dir(), "tm_paired_%s.lock" % digest)


def _pid_alive(pid):
    """True when ``pid`` names a live process, False when it does not.

    Fail closed: an unparseable/non-positive pid, or a probe that cannot be
    performed, counts as LIVE (the lock is treated as held).
    """
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return True
    if pid <= 0:
        return True
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:                 # exists (EPERM) or unprobeable: fail closed
        return True
    return True


def acquire_session_lock(block, pair_dir):
    """Claim the PAIR-WIDE session lock (tag + pair directory) or raise ``Fatal``; return its path."""
    path = session_lock_path(pair_dir)
    try:
        os.makedirs(session_lock_dir(), exist_ok=True)
    except OSError as exc:
        raise Fatal("cannot create the session lock directory %s (fail "
                    "closed): %s" % (session_lock_dir(), exc))
    payload = {"pid": os.getpid(), "argv": list(sys.argv), "block": block,
               "tag": TAG, "pair_dir": os.path.abspath(pair_dir),
               "started_utc": now_iso()}
    for try_no in (1, 2):
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
        except FileExistsError:
            holder = load_json(path)
            pid = holder.get("pid") if isinstance(holder, dict) else None
            try:
                alive = _pid_alive(pid)
            except Exception as exc:
                raise Fatal("session lock %s exists and the liveness of its "
                            "holder pid=%r cannot be probed (fail closed): %s"
                            % (path, pid, exc))
            if alive:
                raise Fatal(
                    "another session for tag=%s appears to be running: the "
                    "pair-wide session lock %s is held by pid=%s, block=%s "
                    "(started %s). Only ONE process per pair directory may "
                    "run -- s1 and s2 must never overlap: a concurrent launch "
                    "would corrupt the pair's records. Remedy: check that pid "
                    "is not a live run of this pair directory (ps -p %s); if "
                    "it is, wait for it to end; if it is gone, remove the "
                    "stale lock file %s and relaunch."
                    % (TAG, path, pid, holder.get("block") if isinstance(
                        holder, dict) else None,
                       (holder or {}).get("started_utc"), pid, path))
            if try_no == 2:
                raise Fatal("session lock %s is still held by pid=%s after "
                            "removing a stale lock: refusing to start"
                            % (path, pid))
            say("NOTE: removing stale session lock %s (holder pid=%s is not "
                "alive)" % (path, pid))
            try:
                os.unlink(path)
            except OSError as exc:
                raise Fatal("cannot remove the stale session lock %s: %s"
                            % (path, exc))
            continue
        except OSError as exc:
            raise Fatal("cannot create the session lock %s (fail closed): %s"
                        % (path, exc))
        try:
            with os.fdopen(fd, "w") as fh:
                json.dump(payload, fh, indent=1, sort_keys=True)
                fh.write("\n")
                fh.flush()
                os.fsync(fh.fileno())
        except OSError as exc:
            raise Fatal("cannot write the session lock %s: %s" % (path, exc))
        say("session lock acquired: %s (pid=%d block=%s)"
            % (path, os.getpid(), block))
        return path
    raise Fatal("session lock %s could not be acquired" % path)


def release_session_lock(path):
    """Drop the lock we hold.  Best effort, NEVER raises, never removes a
    lock that records a different pid than ours."""
    if not path:
        return
    try:
        holder = load_json(path)
        pid = holder.get("pid") if isinstance(holder, dict) else None
        if pid is not None and pid != os.getpid():
            say("WARNING: not releasing session lock %s: it records pid=%r, "
                "not this process (%d)" % (path, pid, os.getpid()))
            return
        os.unlink(path)
    except FileNotFoundError:
        pass
    except OSError as exc:
        say("WARNING: could not release session lock %s: %s" % (path, exc))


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
# 2b. rev3 write-once anchor (Policy B; spec sections 2 and 3 E3)
# ---------------------------------------------------------------------------
def flat_file_hashes(sources):
    """Flat {relpath: sha256} view of a `sources` structure, sorted.

    runner.path, driver.path, analyser.path, archiver.path,
    gitignore.path, solver.file, every
    package_files entry and every compiled_extensions entry.
    """
    flat = {}
    for name in ("runner", "driver", "analyser", "archiver", "gitignore"):
        flat[sources[name]["path"]] = sources[name]["sha256"]
    solver = sources["solver"]
    flat[solver["file"]] = solver["sha256"]
    for rel, sha in (solver.get("package_files") or {}).items():
        flat[rel] = sha
    for rel, sha in (solver.get("compiled_extensions") or {}).items():
        flat[rel] = sha
    return dict(sorted(flat.items()))


def compare_to_frozen(sources, pair):
    """Compare `sources` right now against the FROZEN manifest in pair.json."""
    frozen = pair.get("file_hashes") or {}
    now = flat_file_hashes(sources)
    mismatching = sorted(k for k in now if k in frozen and now[k] != frozen[k])
    missing = sorted(k for k in frozen if k not in now)
    extra = sorted(k for k in now if k not in frozen)
    frozen_solver = (pair.get("source_hashes") or {}).get("solver") or {}
    package_digest_ok = (sources["solver"]["package_digest"]
                         == frozen_solver.get("package_digest"))
    ok = (not mismatching and not missing and not extra
          and package_digest_ok)
    return {"ok": bool(ok), "mismatching": mismatching, "missing": missing,
            "extra": extra, "package_digest_ok": bool(package_digest_ok)}


def _governing_doc_path(path):
    """(absolute path, stored path): repo-relative inside, else absolute."""
    full = path if os.path.isabs(path) else repo_path(path)
    full = os.path.abspath(full)
    rel = rel_to_repo(full)
    return full, (full if rel.startswith("..") else rel)


def governing_docs_block(ruling_path):
    """The governing-docs block recorded in pair.json (spec section 2)."""
    rows = load_manifest()
    docs = {
        "prereg": {"path": PREREG_REL,
                   "sha256": sha256_file(repo_path(PREREG_REL))},
        "manifest": {"path": MANIFEST_REL,
                     "sha256": sha256_file(repo_path(MANIFEST_REL)),
                     "rows": len(rows)},
        "ruling": None,
    }
    if ruling_path:
        full, stored = _governing_doc_path(ruling_path)
        sha = sha256_file(full)
        if sha is None:
            raise Fatal("ruling document not found: %s" % ruling_path)
        docs["ruling"] = {"path": stored, "sha256": sha}
    return docs


def check_governing_docs(docs):
    """Re-hash every recorded governing doc from disk.

    A null entry for ANY of the three documents (prereg, manifest, ruling) is
    a preregistered FATAL, never a skip.  Returns a list of problem strings
    (empty when all still match).
    """
    problems = []
    for name in ("prereg", "manifest", "ruling"):
        doc = (docs or {}).get(name)
        if doc is None:
            raise Fatal("governing doc %r is null in the anchor: all three "
                        "governing documents (prereg, manifest, ruling) are "
                        "mandatory" % name)
        if not isinstance(doc, dict) or not doc.get("path"):
            problems.append("governing doc %r is malformed in the anchor"
                            % name)
            continue
        full, _stored = _governing_doc_path(doc["path"])
        now = sha256_file(full)
        if now is None:
            problems.append("governing doc %s is missing on disk: %s"
                            % (name, doc["path"]))
        elif now != doc.get("sha256"):
            problems.append("governing doc %s changed on disk: %s "
                            "(recorded %s, now %s)"
                            % (name, doc["path"], doc.get("sha256"), now))
    return problems


def load_or_create_pair(pair_dir, block, sources, dirty_start, ruling_path):
    """Read the write-once anchor, or create it on the first --block s1.

    Returns (pair, pair_sha, created).  Raises Fatal on any violation of the
    creation preconditions or of the anchor's own structural validation.
    The on-disk comparison of the protected files against the frozen
    manifest is done by the caller (compare_to_frozen / check_governing_docs)
    so that a mismatch is recorded in meta before the refusal.
    """
    pair_path = os.path.join(pair_dir, PAIR_FILE_NAME)

    if not os.path.isfile(pair_path):
        # ---- creation preconditions (spec section 2) ----------------------
        if block != "s1":
            raise Fatal("pair anchor %s is missing and only a first "
                        "--block s1 launch may create it"
                        % rel_to_repo(pair_path))
        for other in (os.path.join(pair_dir, "s1", "meta.json"),
                      os.path.join(pair_dir, "s2", "meta.json")):
            if os.path.exists(other):
                raise Fatal("%s exists without a pair anchor: a foreign or "
                            "legacy pair directory is never adopted"
                            % rel_to_repo(other))
        if dirty_start:
            raise Fatal("tracked tree is dirty at pair creation: %s"
                        % dirty_start)
        if not (isinstance(ruling_path, str) and ruling_path.strip()):
            raise Fatal("no --ruling document: the TE ruling is MANDATORY and "
                        "the anchor is not frozen without it")
        if sources["analyser"]["sha256"] is None:
            raise Fatal("analyser %s is missing: the anchor is not frozen "
                        "without it" % ANALYSER_REL)
        for rel in (PREREG_REL, MANIFEST_REL):
            if not os.path.isfile(repo_path(rel)):
                raise Fatal("governing document missing on disk: %s" % rel)
        docs = governing_docs_block(ruling_path)
        if not (isinstance(docs.get("ruling"), dict)
                and docs["ruling"].get("path")
                and docs["ruling"].get("sha256")):
            raise Fatal("the ruling document %s could not be bound into the "
                        "anchor: governing_docs.ruling would be null"
                        % ruling_path)
        pair = {
            "schema": PAIR_SCHEMA,
            "tag": TAG,
            "policy": POLICY,
            "created_utc": now_iso(),
            "frozen_source_revision": incarnation_head_now(),
            "governing_docs": docs,
            "source_hashes": sources,
            "file_hashes": flat_file_hashes(sources),
        }
        pair["n_files"] = len(pair["file_hashes"])
        write_json_atomic(pair_path, pair)
        # after writing, re-read: the FILE is the authority
        pair = load_json(pair_path)
        pair_sha = sha256_file(pair_path)
        return pair, pair_sha, True

    # ---- validation on every later launch (spec section 2) ----------------
    pair = load_json(pair_path)
    if not isinstance(pair, dict):
        raise Fatal("pair anchor %s is not a JSON object"
                    % rel_to_repo(pair_path))
    if pair.get("schema") != PAIR_SCHEMA:
        raise Fatal("pair anchor schema=%r, expected %r"
                    % (pair.get("schema"), PAIR_SCHEMA))
    if pair.get("tag") != TAG:
        raise Fatal("pair anchor tag=%r, expected %r" % (pair.get("tag"), TAG))
    if pair.get("policy") != POLICY:
        raise Fatal("pair anchor policy=%r, expected %r"
                    % (pair.get("policy"), POLICY))
    frozen = pair.get("frozen_source_revision")
    if not (isinstance(frozen, str) and len(frozen) == 40
            and all(c in "0123456789abcdef" for c in frozen)):
        raise Fatal("pair anchor frozen_source_revision is not a 40-char "
                    "lowercase hex string: %r" % (frozen,))
    file_hashes = pair.get("file_hashes")
    if not (isinstance(file_hashes, dict) and file_hashes and all(
            isinstance(k, str) and k and isinstance(v, str) and v
            for k, v in file_hashes.items())):
        raise Fatal("pair anchor file_hashes is not a dict of non-empty "
                    "strings")
    if pair.get("n_files") != len(file_hashes):
        raise Fatal("pair anchor n_files=%r != len(file_hashes)=%d"
                    % (pair.get("n_files"), len(file_hashes)))
    try:
        derived = flat_file_hashes(pair.get("source_hashes") or {})
    except (KeyError, TypeError, AttributeError):
        raise Fatal("pair anchor source_hashes is malformed")
    if derived != file_hashes:
        raise Fatal("pair anchor file_hashes is not consistent with "
                    "source_hashes")
    anchored_ruling = (pair.get("governing_docs") or {}).get("ruling")
    if not (isinstance(anchored_ruling, dict)
            and anchored_ruling.get("path")
            and anchored_ruling.get("sha256")):
        raise Fatal("pair anchor governing_docs.ruling is null or malformed: "
                    "an anchor without the bound TE ruling is not usable")
    if not (isinstance(ruling_path, str) and ruling_path.strip()):
        raise Fatal("no --ruling document on this launch: the TE ruling is "
                    "MANDATORY on every launch")
    launched_ruling = governing_docs_block(ruling_path)["ruling"]
    if (launched_ruling.get("path") != anchored_ruling.get("path")
            or launched_ruling.get("sha256")
            != anchored_ruling.get("sha256")):
        raise Fatal("the --ruling document on this launch is NOT the anchored "
                    "ruling: anchor path=%s sha256=%s, launch path=%s sha256=%s"
                    % (anchored_ruling.get("path"),
                       anchored_ruling.get("sha256"),
                       launched_ruling.get("path"),
                       launched_ruling.get("sha256")))
    return pair, sha256_file(pair_path), False


def incarnation_head_now():
    """git HEAD at this launch: INFORMATIONAL ONLY, never admission."""
    return git_provider(["rev-parse", "HEAD"]).strip()


def commits_since_anchor(frozen, head):
    """Best-effort informational list of commits since the anchor.

    NEVER raises and NEVER fails the block: any git failure returns None.
    """
    try:
        out = git_provider(["log", "--oneline", "--no-decorate",
                            "%s..%s" % (frozen, head)])
    except Exception:
        return None
    return [ln for ln in out.splitlines() if ln.strip()]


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
        "archiver": {"path": ARCHIVER_REL.replace(os.sep, "/"),
                     "sha256": sha256_file(repo_path(ARCHIVER_REL))},
        "gitignore": {"path": ".gitignore",
                      "sha256": sha256_file(repo_path(".gitignore"))},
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
        prog="run_paired_scopeB_rev3.py",
        description="Scope-B paired two-session acquisition driver, rev3 "
                    "(Policy B write-once anchor; NOT AUTHORISED).")
    ap.add_argument("--block", required=True, choices=("s1", "s2"),
                    help="session block to run (s2 refuses unless s1 completed)")
    ap.add_argument("--max-gb", type=float, default=48.0,
                    help="frozen predicted-memory admission threshold (48)")
    ap.add_argument("--paired-dir", default=OUT_PARENT_REL,
                    help="the pair directory holding pair.json and the "
                         "s1/ and s2/ block directories "
                         "(default %s)" % OUT_PARENT_REL)
    ap.add_argument("--jobs", type=int, default=1,
                    help="must be 1 (serial: rss_mb_highwater is per-process)")
    ap.add_argument("--ruling", required=True, metavar="PATH",
                    help="path to the TE ruling document: MANDATORY for this "
                         "acquisition (recorded in pair.json governing_docs "
                         "and re-checked on every later launch)")
    args = ap.parse_args(argv)
    if args.jobs != 1:
        ap.error("--jobs must be 1: this acquisition is strictly serial")
    return args


# ---------------------------------------------------------------------------
# 7. meta.json
# ---------------------------------------------------------------------------
def new_meta(block, block_dir, rows, sources, pair, pair_sha):
    docs = pair.get("governing_docs") or {}
    return {
        "schema": SCHEMA,
        "tag": TAG,
        "block": block,
        "out_dir": rel_to_repo(block_dir),
        "keys": [r["key"] for r in rows],
        "manifest": docs.get("manifest"),
        "prereg": docs.get("prereg"),
        "ruling": docs.get("ruling"),
        "pair": {"path": rel_to_repo(os.path.join(
                     os.path.dirname(block_dir), PAIR_FILE_NAME)),
                 "sha256": pair_sha},
        "policy": POLICY,
        "frozen_source_revision": pair["frozen_source_revision"],
        "source_hashes": pair["source_hashes"],
        "file_hashes": pair["file_hashes"],
        "source_tree": {"clean_tracked_start": None, "clean_tracked_end": None,
                        "dirty_paths_start": [], "dirty_paths_end": [],
                        "hashes_start": {}, "hashes_end": {},
                        "match_start": None, "match_end": None,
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
    handler so a Fatal from ANY stage is reported, never left to escape.

    The session lock (rev2 4.1, rev5: ONE live session per pair directory --
    s1 and s2 share ONE pair-wide lock) is taken
    BEFORE ``_run_block`` writes anything -- no pair.json, no meta.json -- and
    released on every exit path (normal return, Fatal, SystemExit).
    """
    args = parse_args(argv)
    lock = None
    try:
        lock = acquire_session_lock(args.block,
                                    resolve_pair_dir(args.paired_dir))
        return _run_block(args)
    except Fatal as exc:
        say("FATAL: %s" % exc)
        return 1
    finally:
        release_session_lock(lock)


def _run_block(args):
    block = args.block
    pair_dir = resolve_pair_dir(args.paired_dir)
    block_dir = os.path.join(pair_dir, block)
    meta_path = os.path.join(block_dir, "meta.json")
    pair_path = os.path.join(pair_dir, PAIR_FILE_NAME)

    # --- completed-block resume refusal (rev2 4.1, 4.7, 5.8) ---------------
    existing = load_json(meta_path)
    if isinstance(existing, dict) and existing.get("completed") is True:
        say("FATAL: block %s already completed (completed_at=%s); a completed "
            "block is never resumed" % (block, existing.get("completed_at")))
        return 1

    # --- s2 gate: s1 must have COMPLETED (rev2 4.1, 4.7) -------------------
    if block == "s2":
        s1_dir = os.path.join(pair_dir, "s1")
        s1_meta = load_json(os.path.join(s1_dir, "meta.json"))
        if not (isinstance(s1_meta, dict) and s1_meta.get("completed") is True):
            say("FATAL: block s2 refuses to start: %s records completed != true"
                % os.path.join(rel_to_repo(s1_dir), "meta.json"))
            return 1
        # s2 must run under the same write-once anchor as s1
        if os.path.isfile(pair_path):
            pair_sha_now = sha256_file(pair_path)
            s1_pair_sha = (s1_meta.get("pair") or {}).get("sha256")
            if s1_pair_sha != pair_sha_now:
                say("FATAL: pair identity mismatch: %s sha256=%s but %s "
                    "records pair.sha256=%s"
                    % (rel_to_repo(pair_path), pair_sha_now,
                       os.path.join(rel_to_repo(s1_dir), "meta.json"),
                       s1_pair_sha))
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
    # `head` is the git HEAD of THIS launch: INFORMATIONAL ONLY.  It is
    # recorded as this incarnation's `incarnation_head` and in NO other field;
    # the provenance authority is the write-once pair.json anchor.
    try:
        head = incarnation_head_now()
        dirty_start = dirty_tracked_paths()
    except GitUnavailable as exc:
        say("FATAL: git unavailable, source provenance cannot be established "
            "(fail closed, no solve): %s" % exc)
        return 1
    except Fatal as exc:
        say("FATAL: %s" % exc)
        return 1

    sources = hash_sources()

    # --- the write-once anchor: read it, or create it on the first s1 ------
    try:
        pair, pair_sha, created = load_or_create_pair(
            pair_dir, block, sources, dirty_start, args.ruling)
    except Fatal as exc:
        say("FATAL: %s" % exc)
        return 1
    if isinstance(existing, dict):
        if (existing.get("pair") or {}).get("sha256") != pair_sha:
            say("FATAL: block %s is bound to a different anchor: %s records "
                "pair.sha256=%s but %s sha256=%s"
                % (block, rel_to_repo(meta_path),
                   (existing.get("pair") or {}).get("sha256"),
                   rel_to_repo(pair_path), pair_sha))
            return 1
        if existing.get("schema") != SCHEMA:
            say("FATAL: %s carries meta schema=%r, expected %r (wrong or "
                "legacy meta in this block directory)"
                % (rel_to_repo(meta_path), existing.get("schema"), SCHEMA))
            return 1
    if created:
        say("[pair] anchor written: %s sha256=%s frozen_source_revision=%s"
            % (rel_to_repo(pair_path), pair_sha,
               pair["frozen_source_revision"]))

    # --- verification on disk against the FROZEN anchor --------------------
    match_start = compare_to_frozen(sources, pair)
    doc_problems = check_governing_docs(pair.get("governing_docs"))

    meta = new_meta(block, block_dir, rows, sources, pair, pair_sha)
    meta["max_gb"] = float(args.max_gb)
    if isinstance(existing, dict):
        # resume: keep block identity and start time, never reset them
        meta["started"] = existing.get("started", meta["started"])
        for field in ("incarnations", "attempts", "records", "failures"):
            meta[field] = existing.get(field, meta[field])
    meta["source_tree"]["match_start"] = match_start
    meta["source_tree"]["hashes_start"] = sources

    if not match_start["ok"] or doc_problems:
        # refuse: never repair, never warn-and-continue, no override
        meta["failures"].append(
            {"kind": "frozen_anchor_mismatch",
             "mismatching": match_start["mismatching"],
             "missing": match_start["missing"],
             "extra": match_start["extra"],
             "package_digest_ok": match_start["package_digest_ok"],
             "governing_doc_problems": list(doc_problems),
             "note": runner.truncate(
                 "source hashes and/or governing docs differ from the frozen "
                 "pair anchor: refusing to run (no solve)", NOTE_LIMIT),
             "timestamp": now_iso()})
        meta["ended"] = now_iso()
        save_meta(block_dir, meta)
        say("FATAL: frozen anchor mismatch, refusing to run (no solve): "
            "mismatching=%s missing=%s extra=%s package_digest_ok=%r "
            "governing_doc_problems=%s"
            % (match_start["mismatching"], match_start["missing"],
               match_start["extra"], match_start["package_digest_ok"],
               doc_problems))
        return 1

    checks = ThreadChecks()
    try:
        checks.check("start", None)
    except Fatal as exc:
        return fatal(block_dir, meta, str(exc))

    meta["env"] = env_block(checks.checks)
    meta["source_tree"]["clean_tracked_start"] = (len(dirty_start) == 0)
    meta["source_tree"]["dirty_paths_start"] = dirty_start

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
    # incarnation_head / commits_since_anchor are INFORMATIONAL: the
    # frozen_source_revision is copied from pair.json, never re-read from git
    inc = {"incarnation": inc_no,
           "incarnation_head": head,
           "pid": os.getpid(), "argv": list(sys.argv),
           "started": now_iso(), "ended": None, "outcome": "in_progress",
           "keys_ok": [], "keys_gated": [], "keys_skipped": [],
           "commits_since_anchor": commits_since_anchor(
               pair["frozen_source_revision"], head)}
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
        # compared to the FROZEN anchor AND to the block-start fingerprint
        now_solver = hash_sources()["solver"]
        now_fingerprint = (
            now_solver["sha256"], now_solver["package_digest"],
            json.dumps(now_solver["compiled_extensions"], sort_keys=True))
        frozen_solver_sha = pair["source_hashes"]["solver"]["sha256"]
        if (now_fingerprint != fingerprint
                or now_solver["sha256"] != frozen_solver_sha):
            meta["env"] = env_block(checks.checks)
            meta["source_tree"]["per_case_recheck_ok"] = False
            inc["outcome"] = "aborted"
            inc["ended"] = now_iso()
            meta["ended"] = inc["ended"]
            return fatal(block_dir, meta,
                         "solver source changed before solve of %s "
                         "(frozen solver sha256=%s)"
                         % (key, frozen_solver_sha))

        # ---- watchability: one line BEFORE the solve ---------------------
        # The driver would otherwise be silent for the whole case (the
        # longest is predicted ~13.5 h).  say() flushes, so a redirected log
        # shows this line live.
        pwall = pred.get("wall_s_est")
        say("[%s] %02d/%02d starting key=%s attempt=%d predicted_wall=%s"
            % (block, idx, len(keys), key, attempt,
               ("%.1f" % float(pwall))
               if isinstance(pwall, (int, float)) else "unknown"))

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
    hashes_end = hash_sources()
    match_end = compare_to_frozen(hashes_end, pair)
    meta["source_tree"]["hashes_end"] = hashes_end
    meta["source_tree"]["match_end"] = match_end
    source_ok = match_end["ok"]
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
