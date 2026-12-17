#!/usr/bin/env python3
"""Tests for the rev3 DRIVER ``run_paired_scopeB_rev3.py`` (Scope-B paired).

Adapted from ``test_paired_scopeB_driver.py`` (rev2).  The differences are the
revision-3 contract:

* there is no ``RULING_REL`` and no ``--out``: the pair directory is
  ``--paired-dir`` (default ``OUT_PARENT_REL``, so monkeypatching that module
  global still steers every launch).  The TE ruling is MANDATORY: ``--ruling``
  is a required argument, ``governing_docs['ruling']`` in the anchor and
  ``meta['ruling']`` are NEVER null, and every later launch must present the
  SAME ruling document (path AND sha256) or it is refused;
* provenance is the WRITE-ONCE anchor ``pair.json``: ``frozen_source_revision``,
  ``source_hashes`` and ``file_hashes`` live there and in ``meta``, while the
  git HEAD of a launch is informational and recorded ONLY as
  ``incarnations[i]["incarnation_head"]`` -- there is no ``repo_head`` key;
* the thread-env and dirty-tree refusals happen exactly as before, except that
  a dirty tree can no longer freeze an anchor at all.

No real solves, no git binary, no network: every test installs the driver's
own monkeypatch seams (``git_provider``, ``solve_record``, ``OUT_PARENT_REL``)
and runs the REAL ``main()`` against a REAL 30-row manifest, so spec
rebuilding, key/spec_hash/predictor checks, source hashing and the write-once
anchor are exercised for real.  Nothing outside ``tmp_path`` is written.

The rev3 governing artefacts (prereg doc, configs CSV, analyser) and the TE
ruling document are ALWAYS served from copies under ``tmp_path``: ``Harness`` copies the real bytes when
the file is in the tree and writes a stand-in otherwise (the manifest
stand-in is the rev2 CSV, whose 30 rows carry valid keys, spec_hashes and
predictions), then points the driver's rel-path constant at the copy.  No
test ever reads or mutates the repo copies of those files.
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

MC_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = MC_DIR.parents[2]
if str(MC_DIR) not in sys.path:
    sys.path.insert(0, str(MC_DIR))

import run_paired_scopeB_rev3 as D  # noqa: E402  (path insert above)

LEGACY_MANIFEST_SRC = (REPO_ROOT / "docs" / "design" /
                       "preregistration_paired_two_session_scopeB_2026_12_15"
                       ".configs.csv")
#: the real round-9 TE ruling document (a COPY of it is what every test serves)
RULING_SRC = (REPO_ROOT / "docs" / "design" /
              "te_ruling_2026_12_16_paired_rev3_round9.md")
THREAD_ENV = {k: "1" for k in D.THREAD_VARS}
#: rev3 meta.json key set (spec 6 / E5): no ``repo_head``, no ``sources``
META_KEYS = {
    "schema", "tag", "block", "out_dir", "keys", "manifest", "prereg",
    "ruling", "pair", "policy", "frozen_source_revision", "source_hashes",
    "file_hashes", "source_tree", "env", "max_gb", "gate", "started", "ended",
    "completed", "completed_at", "incarnations", "attempts", "records",
    "failures",
}
#: the write-once anchor's key set
PAIR_KEYS = {"schema", "tag", "policy", "created_utc",
             "frozen_source_revision", "governing_docs", "source_hashes",
             "file_hashes", "n_files"}
#: top-level keys of a `sources` structure (hashes_start / hashes_end)
SOURCE_KEYS = {"runner", "driver", "analyser", "archiver", "gitignore",
               "solver"}
#: 40-char lowercase hex: the anchor validates frozen_source_revision on reload
FAKE_HEAD = "cafe1234" * 5
#: a DIFFERENT 40-char lowercase hex head: the "new commit after the anchor"
NEW_HEAD = "beef5678" * 5


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        h.update(fh.read())
    return h.hexdigest()


def manifest_path():
    """Current manifest path (the fixture may have redirected MANIFEST_REL)."""
    return Path(D.repo_path(D.MANIFEST_REL))


def prereg_path():
    return Path(D.repo_path(D.PREREG_REL))


def manifest_rows():
    with open(manifest_path(), newline="") as fh:
        return list(csv.DictReader(fh))


def manifest_keys():
    return [r["key"] for r in manifest_rows()]


class FakeGit:
    """git seam: exact-argv fake, records every call.

    rev3 also calls ``git log --oneline --no-decorate <frozen>..<head>``
    (``commits_since_anchor``, informational only): that argv is tolerated and
    returns an empty log unless ``log_out`` is set.
    """

    def __init__(self, head=FAKE_HEAD, dirty_start="", dirty_end=None,
                 log_out=""):
        self.head = head
        self.dirty_start = dirty_start
        self.dirty_end = dirty_start if dirty_end is None else dirty_end
        self.log_out = log_out
        self.status_calls = 0
        self.head_calls = 0
        self.log_ranges = []
        self.argvs = []

    def __call__(self, args):
        args = list(args)
        self.argvs.append(args)
        if args == ["rev-parse", "HEAD"]:
            self.head_calls += 1
            return self.head + "\n"
        if args == ["status", "--porcelain", "--untracked-files=no"]:
            self.status_calls += 1
            return self.dirty_start if self.status_calls == 1 else self.dirty_end
        if (len(args) == 4
                and args[:3] == ["log", "--oneline", "--no-decorate"]):
            self.log_ranges.append(args[3])
            return self.log_out
        raise AssertionError("unexpected git argv: %r" % (args,))


class NoGit(FakeGit):
    def __call__(self, args):
        self.argvs.append(list(args))
        raise D.GitUnavailable("fake: git binary unavailable")


class FakeSolver:
    """Replacement for :func:`run_paired_scopeB_rev3.solve_record`."""

    def __init__(self, fail=None, interrupt_at=None):
        self.fail = fail or (lambda block, key, attempt: False)
        self.interrupt_at = interrupt_at
        self.calls = []

    def __call__(self, block, key, spec, s_hash, attempt, pred, max_gb,
                 meta, block_dir):
        n = len(self.calls) + 1
        self.calls.append({"block": block, "key": key, "attempt": attempt,
                           "spec_hash": s_hash, "n": n})
        if self.interrupt_at is not None and n == self.interrupt_at:
            raise SystemExit(130)          # killed process: no save, no cleanup
        if self.fail(block, key, attempt):
            raise RuntimeError("fake solve failure for %s attempt %d"
                               % (key, attempt))
        return {"key": key, "spec": spec, "spec_hash": s_hash, "status": "ok",
                "result": {"beta": 0.5}, "wall_s": 0.25,
                "predicted_n_dof": int(pred["n_dof_est"]),
                "predicted_gb": float(pred["ram_gb"]),
                "predicted_wall_s": float(pred["wall_s_est"]),
                "rss_mb_highwater": 11.5, "mode2d_dense_max": 0,
                "note": "fake", "timestamp": "2026-12-20T00:00:00Z",
                "block": block, "attempt": int(attempt)}

    @property
    def keys(self):
        return [c["key"] for c in self.calls]


class Result(object):
    def __init__(self, rc, system_exit, code):
        self.rc = rc
        self.system_exit = system_exit
        self.code = code


class Harness(object):
    def __init__(self, tmp_path, monkeypatch):
        self.tmp = tmp_path
        self.out_parent = tmp_path / "out"
        self.fixture_dir = tmp_path / "_governing"
        self.mp = monkeypatch
        self._install_governing_fixture()
        self.git = FakeGit()
        self.solver = FakeSolver()
        monkeypatch.setattr(D, "OUT_PARENT_REL", str(self.out_parent))
        monkeypatch.setattr(D, "git_provider", self.git)
        monkeypatch.setattr(D, "solve_record", self.solver)
        # the session lock goes to a tmp_path dir: never the shared system temp
        # dir (no collision with a real run, nothing written outside tmp_path)
        self.lock_dir = tmp_path / "locks"
        self.lock_dir.mkdir(parents=True, exist_ok=True)
        monkeypatch.setenv(D.SESSION_LOCK_ENV, str(self.lock_dir))
        for k, v in THREAD_ENV.items():
            monkeypatch.setenv(k, v)

    def _install_governing_fixture(self):
        """Install tmp copies of the governing artefacts, always.

        The driver's rel-path constants are ALWAYS redirected at a copy under
        ``tmp_path`` (real bytes when the file exists in the tree, a stand-in
        otherwise), so no test ever reads or mutates the repo copies.
        """
        self.fixture_dir.mkdir(parents=True, exist_ok=True)
        manifest_src = Path(D.repo_path(D.MANIFEST_REL))
        dst = self.fixture_dir / "rev3.configs.csv"
        if manifest_src.is_file():
            dst.write_bytes(manifest_src.read_bytes())
        else:
            dst.write_bytes(LEGACY_MANIFEST_SRC.read_bytes())
        self.mp.setattr(D, "MANIFEST_REL", str(dst))

        prereg_src = Path(D.repo_path(D.PREREG_REL))
        dst = self.fixture_dir / "rev3_prereg.md"
        if prereg_src.is_file():
            dst.write_bytes(prereg_src.read_bytes())
        else:
            dst.write_text("# fixture rev3 prereg stand-in\n")
        self.mp.setattr(D, "PREREG_REL", str(dst))

        analyser_src = Path(D.repo_path(D.ANALYSER_REL))
        dst = self.fixture_dir / "analyse_rev3_stub.py"
        if analyser_src.is_file():
            dst.write_bytes(analyser_src.read_bytes())
        else:
            dst.write_text("# fixture rev3 analyser stand-in\n")
        self.mp.setattr(D, "ANALYSER_REL", str(dst))

        # the TE ruling is MANDATORY: a tmp copy, never the repo file
        ruling_dst = self.fixture_dir / "te_ruling_round9.md"
        if RULING_SRC.is_file():
            ruling_dst.write_bytes(RULING_SRC.read_bytes())
        else:
            ruling_dst.write_text("# fixture TE ruling stand-in (round 9)\n")
        self.ruling_path = ruling_dst

    def use_git(self, git):
        self.git = git
        self.mp.setattr(D, "git_provider", git)

    def use_solver(self, solver):
        self.solver = solver
        self.mp.setattr(D, "solve_record", solver)
        return solver

    def run(self, block="s1", *extra, ruling=True):
        """Run the driver.  ``--ruling`` is passed unless ``ruling=False``."""
        argv = ["--block", block]
        if ruling:
            argv += ["--ruling", str(self.ruling_path)]
        argv += list(extra)
        try:
            return Result(D.main(argv), False, None)
        except SystemExit as exc:
            code = exc.code
            rc = code if isinstance(code, int) else (0 if code is None else 1)
            return Result(rc, True, code)

    def block_dir(self, block="s1"):
        return self.out_parent / block

    def meta_path(self, block="s1"):
        return self.block_dir(block) / "meta.json"

    def pair_path(self):
        return self.out_parent / D.PAIR_FILE_NAME

    def pair(self):
        with open(self.pair_path()) as fh:
            return json.load(fh)

    def meta(self, block="s1"):
        with open(self.meta_path(block)) as fh:
            return json.load(fh)

    def case(self, key, block="s1"):
        with open(self.block_dir(block) / "cases" / ("%s.json" % key)) as fh:
            return json.load(fh)

    def attempt(self, key, n, block="s1"):
        p = self.block_dir(block) / "attempts" / ("%s.attempt%d.json" % (key, n))
        with open(p) as fh:
            return json.load(fh)

    def write_s1_meta(self, payload):
        d = self.out_parent / "s1"
        d.mkdir(parents=True, exist_ok=True)
        (d / "meta.json").write_text(json.dumps(payload))

    def files(self, sub, block="s1"):
        d = self.block_dir(block) / sub
        return sorted(p.name for p in d.iterdir()) if d.is_dir() else []

    def lock_path(self):
        """The ONE pair-wide lock path for this harness's pair directory."""
        return Path(D.session_lock_path(str(self.out_parent)))

    def lock_files(self):
        return sorted(p.name for p in self.lock_dir.iterdir()) \
            if self.lock_dir.is_dir() else []

    def plant_lock(self, payload):
        p = self.lock_path()
        p.write_text(json.dumps(payload) if not isinstance(payload, str)
                     else payload)
        return p


@pytest.fixture
def h(tmp_path, monkeypatch):
    return Harness(tmp_path, monkeypatch)


# ---------------------------------------------------------------------------
# 1. happy path: full meta.json shape, the anchor, 30 cases, 30 attempts
# ---------------------------------------------------------------------------
def test_s1_happy_path_full_shape(h, capsys):
    keys = manifest_keys()
    r = h.run("s1")
    assert (r.rc, r.system_exit) == (0, False)

    meta = h.meta("s1")
    assert set(meta) == META_KEYS
    assert "repo_head" not in meta                    # rev3: no re-stamped HEAD
    assert "sources" not in meta
    assert meta["schema"] == D.SCHEMA == "pairedB_rev3_meta_v1"
    assert meta["tag"] == D.TAG == "pairedB_rev3"
    assert meta["policy"] == D.POLICY == "B"
    assert meta["block"] == "s1"
    assert isinstance(meta["out_dir"], str) and meta["out_dir"]
    assert meta["keys"] == keys and len(meta["keys"]) == 30 == D.EXPECTED_ROWS
    assert meta["manifest"] == {"path": D.MANIFEST_REL, "rows": 30,
                                "sha256": sha256_file(manifest_path())}
    assert meta["prereg"] == {"path": D.PREREG_REL,
                              "sha256": sha256_file(prereg_path())}
    # the TE ruling is MANDATORY: recorded on every launch, never null
    assert meta["ruling"] == {"path": os.path.abspath(str(h.ruling_path)),
                              "sha256": sha256_file(h.ruling_path)}

    # ---- the write-once anchor -------------------------------------------
    pair = h.pair()
    assert set(pair) == PAIR_KEYS
    assert pair["schema"] == D.PAIR_SCHEMA == "pairedB_rev3_pair_v1"
    assert pair["tag"] == D.TAG and pair["policy"] == D.POLICY
    assert pair["created_utc"]
    assert pair["frozen_source_revision"] == FAKE_HEAD
    assert pair["governing_docs"] == {"prereg": meta["prereg"],
                                      "manifest": meta["manifest"],
                                      "ruling": meta["ruling"]}
    assert pair["governing_docs"]["ruling"]["sha256"] == \
        sha256_file(h.ruling_path)
    assert meta["pair"] == {"path": D.rel_to_repo(str(h.pair_path())),
                            "sha256": sha256_file(h.pair_path())}
    assert meta["frozen_source_revision"] == pair["frozen_source_revision"]
    assert meta["source_hashes"] == pair["source_hashes"]
    assert meta["file_hashes"] == pair["file_hashes"]
    assert pair["n_files"] == len(pair["file_hashes"])
    assert meta["file_hashes"] == D.flat_file_hashes(meta["source_hashes"])
    assert meta["file_hashes"][D.SOLVER_REL] == \
        meta["source_hashes"]["solver"]["sha256"]
    assert meta["source_hashes"]["driver"]["path"] == D.DRIVER_REL
    assert meta["source_hashes"]["driver"]["sha256"] == sha256_file(
        MC_DIR / "run_paired_scopeB_rev3.py")
    assert meta["file_hashes"][D.DRIVER_REL] == \
        meta["source_hashes"]["driver"]["sha256"]
    # round 9: the archiver and .gitignore are protected files too
    archiver_path = D.ARCHIVER_REL.replace(os.sep, "/")
    assert meta["source_hashes"]["archiver"] == {
        "path": archiver_path,
        "sha256": sha256_file(MC_DIR / "archive_paired_scopeB_rev3.py")}
    assert meta["file_hashes"][archiver_path] == \
        meta["source_hashes"]["archiver"]["sha256"]
    assert meta["source_hashes"]["gitignore"]["path"] == ".gitignore"
    assert meta["file_hashes"][".gitignore"] == \
        sha256_file(REPO_ROOT / ".gitignore")

    assert meta["max_gb"] == 48.0
    assert meta["gate"]["kind"] == "predicted_memory_admission_threshold"
    assert meta["gate"]["note"] == "not a physical memory ceiling"
    assert meta["started"] and meta["ended"] and meta["ended"] >= meta["started"]
    assert meta["completed"] is True and meta["completed_at"] == meta["ended"]
    assert meta["failures"] == []

    assert len(meta["incarnations"]) == 1
    inc = meta["incarnations"][0]
    assert inc["incarnation"] == 1 and inc["outcome"] == "completed"
    assert inc["ended"] == meta["ended"] and inc["pid"] > 0
    assert inc["incarnation_head"] == FAKE_HEAD       # informational only
    assert inc["commits_since_anchor"] == []          # the fake log is empty
    assert inc["keys_ok"] == keys and inc["keys_gated"] == []
    assert inc["keys_skipped"] == []

    assert sorted(meta["attempts"]) == sorted(keys)
    for key in keys:
        atts = meta["attempts"][key]
        assert len(atts) == 1
        assert atts[0]["attempt"] == 1 and atts[0]["status"] == "ok"
        assert atts[0]["incarnation"] == 1

    assert sorted(meta["records"]) == sorted(keys)
    cases = h.files("cases")
    attempts = h.files("attempts")
    assert cases == sorted("%s.json" % k for k in keys)
    assert attempts == sorted("%s.attempt1.json" % k for k in keys)
    for key in keys:
        rec = h.case(key)
        assert rec["block"] == "s1" and rec["attempt"] == 1
        assert rec["key"] == key and rec["status"] == "ok"
        assert meta["records"][key] == {
            "file": meta["records"][key]["file"],
            "sha256": sha256_file(h.block_dir("s1") / "cases" / ("%s.json" % key)),
            "status": "ok", "attempt": 1,
        }
        att = h.attempt(key, 1)
        assert att["attempt"] == 1 and att["block"] == "s1"
        assert meta["attempts"][key][0]["sha256"] == sha256_file(
            h.block_dir("s1") / "attempts" / ("%s.attempt1.json" % key))

    st = meta["source_tree"]
    assert st["clean_tracked_start"] is True
    assert st["clean_tracked_end"] is True
    assert st["dirty_paths_start"] == [] and st["dirty_paths_end"] == []
    assert st["per_case_recheck_ok"] is True
    assert set(st["hashes_start"]) == SOURCE_KEYS
    assert st["hashes_start"] == st["hashes_end"]
    assert st["match_start"]["ok"] is True and st["match_end"]["ok"] is True
    assert st["match_start"]["mismatching"] == [] == st["match_start"]["missing"]
    assert st["match_end"]["package_digest_ok"] is True

    env = meta["env"]
    assert env["thread_env_asserted"] is True
    assert env["thread_env_set"] == D.THREAD_ENV_SET
    assert all(v == "1" for v in env["thread_env_set"].values())
    assert set(env["thread_env_inherited"]) == set(D.THREAD_VARS)
    assert "numpy" in env and "scipy" in env and env["platform"]
    checks = env["thread_assert_checks"]
    assert len(checks) == 1 + 30
    assert checks[0]["when"] == "start" and checks[0]["key"] is None
    assert checks[0]["ok"] is True
    assert [c["sequence"] for c in checks] == list(range(1, 32))
    assert all(c["when"] == "pre_solve" and c["ok"] is True for c in checks[1:])
    assert [c["key"] for c in checks[1:]] == keys

    assert len(h.solver.calls) == 30
    assert [c["attempt"] for c in h.solver.calls] == [1] * 30
    assert [c["key"] for c in h.solver.calls] == keys

    # git: HEAD twice (the incarnation head + the anchor's frozen revision),
    # status twice, and one informational log range
    assert h.git.head_calls == 2 and h.git.status_calls == 2
    assert h.git.log_ranges == ["%s..%s" % (FAKE_HEAD, FAKE_HEAD)]
    assert h.git.argvs[0] == ["rev-parse", "HEAD"]
    assert h.git.argvs[1] == ["status", "--porcelain", "--untracked-files=no"]
    assert h.git.argvs[2] == ["rev-parse", "HEAD"]     # pair frozen revision
    assert h.git.argvs[3] == ["log", "--oneline", "--no-decorate",
                              "%s..%s" % (FAKE_HEAD, FAKE_HEAD)]
    assert h.git.argvs[4] == ["status", "--porcelain", "--untracked-files=no"]
    assert len(h.git.argvs) == 5

    out = capsys.readouterr().out
    assert out.count(" ok key=") == 30
    assert "MISSING" not in out
    assert "[pair] anchor written" in out
    assert not list(h.block_dir("s1").glob("*.tmp.*"))


# ---------------------------------------------------------------------------
# 2. s2 refuses before s1 has completed
# ---------------------------------------------------------------------------
def test_s2_refused_before_s1(h, capsys):
    r = h.run("s2")
    assert (r.rc, r.system_exit) == (1, False)
    assert not (h.out_parent / "s2").exists()
    assert h.solver.calls == []
    assert "s2 refuses to start" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# 3. s2 refuses when s1 meta exists but completed != true
# ---------------------------------------------------------------------------
def test_s2_refused_when_s1_incomplete(h, capsys):
    h.write_s1_meta({"block": "s1", "completed": False, "completed_at": None})
    r = h.run("s2")
    assert (r.rc, r.system_exit) == (1, False)
    assert not (h.out_parent / "s2").exists()
    assert h.solver.calls == []
    assert "completed != true" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# 4. a completed block is NEVER resumed
# ---------------------------------------------------------------------------
def test_completed_block_resume_refused(h, capsys):
    assert h.run("s1").rc == 0
    before = sha256_file(h.meta_path("s1"))
    pair_before = sha256_file(h.pair_path())
    meta0 = h.meta("s1")
    h.use_solver(FakeSolver())
    r = h.run("s1")
    assert (r.rc, r.system_exit) == (1, False)
    assert sha256_file(h.meta_path("s1")) == before
    assert sha256_file(h.pair_path()) == pair_before    # anchor never rewritten
    meta = h.meta("s1")
    assert meta == meta0
    assert len(meta["incarnations"]) == 1
    assert h.solver.calls == []
    assert "already completed" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# helpers for the remaining tests
# ---------------------------------------------------------------------------
def run_raw(h, block="s1", *extra):
    """Call main() WITHOUT normalizing: ('rc', n) or ('exc', exception).

    The MANDATORY ``--ruling`` argument is always supplied.
    """
    argv = ["--block", block, "--ruling", str(h.ruling_path)]
    try:
        return ("rc", D.main(argv + list(extra)))
    except BaseException as exc:                       # noqa: BLE001
        return ("exc", exc)


# ---------------------------------------------------------------------------
# 5. restart after an interruption: a block spans incarnations
# ---------------------------------------------------------------------------
def test_restart_after_interruption_records_second_incarnation(h, capsys):
    keys = manifest_keys()
    s1 = h.use_solver(FakeSolver(interrupt_at=11))
    r1 = h.run("s1")
    assert r1.system_exit is True and r1.code == 130
    m1 = h.meta("s1")
    assert m1["completed"] is False and m1["ended"] is None
    assert len(m1["incarnations"]) == 1
    inc1 = m1["incarnations"][0]
    assert inc1["incarnation"] == 1
    assert inc1["outcome"] == "in_progress" and inc1["ended"] is None
    done = keys[:10]
    assert len(s1.calls) == 11                         # the 11th solve was killed
    assert sorted(m1["records"]) == sorted(done)
    assert sorted(m1["attempts"]) == sorted(done)
    assert h.files("attempts") == sorted("%s.attempt1.json" % k for k in done)
    assert "%s.json" % keys[10] not in h.files("cases")
    started1 = m1["started"]
    pair_sha1 = m1["pair"]["sha256"]
    recs1 = {k: dict(v) for k, v in m1["records"].items()}
    atts1 = {k: [dict(a) for a in v] for k, v in m1["attempts"].items()}
    shas1 = {k: sha256_file(h.block_dir("s1") / "cases" / ("%s.json" % k))
             for k in done}

    s2 = h.use_solver(FakeSolver())
    r2 = h.run("s1")
    assert (r2.rc, r2.system_exit) == (0, False)
    m2 = h.meta("s1")
    assert m2["started"] == started1                   # never reset
    assert m2["pair"]["sha256"] == pair_sha1           # same write-once anchor
    assert m2["frozen_source_revision"] == FAKE_HEAD
    assert len(m2["incarnations"]) == 2
    old, new = m2["incarnations"]
    assert old["outcome"] == "interrupted" and old["ended"] is None
    assert {k: v for k, v in old.items() if k != "outcome"} == \
           {k: v for k, v in inc1.items() if k != "outcome"}
    assert new["incarnation"] == 2 and new["outcome"] == "completed"
    assert new["ended"] == m2["ended"] and m2["completed"] is True
    assert new["incarnation_head"] == FAKE_HEAD
    assert new["commits_since_anchor"] == []
    assert len(s2.calls) == 20                         # only the 20 usable-key misses
    assert s2.keys == keys[10:]
    assert new["keys_skipped"] == done
    assert new["keys_ok"] == keys[10:]
    assert sorted(m2["records"]) == sorted(keys)
    for k in done:
        assert m2["records"][k] == recs1[k]
        assert m2["attempts"][k] == atts1[k]
        assert sha256_file(h.block_dir("s1") / "cases" / ("%s.json" % k)) == shas1[k]


# ---------------------------------------------------------------------------
# 6. a failed attempt is retried in a later incarnation, never erased
# ---------------------------------------------------------------------------
def test_retry_success_in_later_incarnation_keeps_failed_attempt(h, capsys):
    keys = manifest_keys()
    bad = keys[5]
    s1 = h.use_solver(FakeSolver(fail=lambda b, k, n: k == bad and n == 1))
    r1 = h.run("s1")
    assert (r1.rc, r1.system_exit) == (0, False)
    assert len(s1.calls) == 30
    m1 = h.meta("s1")
    assert m1["completed"] is False
    assert bad not in m1["records"]
    assert [a["attempt"] for a in m1["attempts"][bad]] == [1]
    assert [a["status"] for a in m1["attempts"][bad]] == ["error"]
    assert len(m1["failures"]) == 1
    f1 = m1["failures"][0]
    assert f1["key"] == bad and f1["attempt"] == 1 and f1["status"] == "error"
    assert "RuntimeError: fake solve failure" in f1["note"]
    a1 = h.block_dir("s1") / "attempts" / ("%s.attempt1.json" % bad)
    assert a1.is_file() and h.attempt(bad, 1)["status"] == "error"
    assert not (h.block_dir("s1") / "cases" / ("%s.json" % bad)).exists()
    sha_a1 = sha256_file(a1)

    s2 = h.use_solver(FakeSolver())
    r2 = h.run("s1")
    assert (r2.rc, r2.system_exit) == (0, False)
    assert [(c["key"], c["attempt"]) for c in s2.calls] == [(bad, 2)]
    m2 = h.meta("s1")
    atts = m2["attempts"][bad]
    assert [a["attempt"] for a in atts] == [1, 2]
    assert [a["status"] for a in atts] == ["error", "ok"]
    assert [a["incarnation"] for a in atts] == [1, 2]
    assert len(m2["failures"]) == 1 and m2["failures"][0] == f1
    assert m2["records"][bad]["attempt"] == 2
    assert m2["records"][bad]["status"] == "ok"
    assert m2["records"][bad]["sha256"] == sha256_file(
        h.block_dir("s1") / "cases" / ("%s.json" % bad))
    assert sha256_file(a1) == sha_a1                   # attempt 1 kept, immutable
    assert (h.block_dir("s1") / "attempts" / ("%s.attempt2.json" % bad)).is_file()
    assert h.attempt(bad, 2)["attempt"] == 2 and h.attempt(bad, 2)["status"] == "ok"
    assert h.case(bad)["attempt"] == 2 and h.case(bad)["status"] == "ok"
    assert all(len(m2["attempts"][k]) == 1 for k in keys if k != bad)
    assert len(m2["records"]) == 30 and m2["completed"] is True
    assert m2["incarnations"][1]["outcome"] == "completed"


class LongFailSolver(FakeSolver):
    """Fails one key/attempt with an over-long message (NOTE_LIMIT check)."""

    def __init__(self, bad):
        FakeSolver.__init__(self)
        self.bad = bad

    def __call__(self, block, key, spec, s_hash, attempt, pred, max_gb,
                 meta, block_dir):
        if key == self.bad and attempt == 1:
            self.calls.append({"block": block, "key": key, "attempt": attempt})
            raise RuntimeError("y" * 1000)
        return FakeSolver.__call__(self, block, key, spec, s_hash, attempt,
                                   pred, max_gb, meta, block_dir)


def test_failure_note_is_truncated_to_note_limit(h):
    bad = manifest_keys()[7]
    h.use_solver(LongFailSolver(bad))
    assert h.run("s1").rc == 0
    m = h.meta("s1")
    note = m["failures"][0]["note"]
    assert note.endswith("...[truncated]")
    assert len(note) <= D.NOTE_LIMIT + len(" ...[truncated]")
    assert h.attempt(bad, 1)["note"] == note


# ---------------------------------------------------------------------------
# 7. both attempts fail: the key stays MISSING and is never attempted again
# ---------------------------------------------------------------------------
def test_both_attempts_fail_key_reported_missing(h, capsys):
    keys = manifest_keys()
    bad = keys[9]
    h.use_solver(FakeSolver(fail=lambda b, k, n: k == bad))
    r1 = h.run("s1")
    capsys.readouterr()
    assert (r1.rc, r1.system_exit) == (0, False)
    r2 = h.run("s1")
    out2 = capsys.readouterr().out
    assert (r2.rc, r2.system_exit) == (0, False)
    m2 = h.meta("s1")
    assert [a["attempt"] for a in m2["attempts"][bad]] == [1, 2]
    assert [a["status"] for a in m2["attempts"][bad]] == ["error", "error"]
    assert len(m2["failures"]) == 2
    assert [f["attempt"] for f in m2["failures"]] == [1, 2]
    assert bad not in m2["records"]
    assert len(m2["records"]) == 29
    assert m2["completed"] is False and m2["completed_at"] is None
    assert m2["incarnations"][1]["outcome"] == "interrupted"
    assert "MISSING" in out2 and bad in out2

    s3 = h.use_solver(FakeSolver())
    r3 = h.run("s1")
    out3 = capsys.readouterr().out
    assert (r3.rc, r3.system_exit) == (0, False)
    m3 = h.meta("s1")
    assert s3.calls == []                              # no third attempt
    assert len(m3["attempts"][bad]) == 2
    assert len(m3["failures"]) == 2
    assert "MISSING key=%s (2 attempts used)" % bad in out3
    assert m3["completed"] is False
    assert len(m3["incarnations"]) == 3
    assert m3["incarnations"][2]["outcome"] == "interrupted"


# ---------------------------------------------------------------------------
# 8. the predicted-memory admission gate (strict >, not a runtime failure)
# ---------------------------------------------------------------------------
GATE_FIELDS = {"key", "spec", "spec_hash", "status", "result", "predicted_n_dof",
               "predicted_gb", "predicted_wall_s", "max_gb", "mode2d_dense_max",
               "note", "timestamp", "block", "attempt"}


def test_gate_refusal_skips_budget_keys_over_max_gb(h, capsys):
    keys = manifest_keys()
    r = h.run("s1", "--max-gb", "0.2")
    assert (r.rc, r.system_exit) == (0, False)
    meta = h.meta("s1")
    assert meta["max_gb"] == 0.2
    recs = {k: h.case(k) for k in keys}
    gated = [k for k in keys if recs[k]["status"] == "skipped_budget"]
    solved = [k for k in keys if recs[k]["status"] == "ok"]
    assert len(gated) == 20 and len(solved) == 10
    assert sorted(gated + solved) == sorted(keys)
    assert h.solver.keys == solved
    assert all(recs[k]["predicted_gb"] > 0.2 for k in gated)
    assert all(recs[k]["predicted_gb"] <= 0.2 for k in solved)
    for k in gated:
        rec = recs[k]
        assert GATE_FIELDS <= set(rec)
        assert rec["key"] == k and rec["block"] == "s1" and rec["attempt"] == 1
        assert rec["result"] is None and rec["max_gb"] == 0.2
        assert rec["note"] == ("predicted-memory admission refusal: "
                               "predicted_gb > max_gb (not a runtime memory "
                               "failure)")
        assert rec["timestamp"]
        assert h.attempt(k, 1) == rec                  # retained == the attempt
        assert meta["records"][k]["status"] == "skipped_budget"
        assert meta["records"][k]["attempt"] == 1
        assert [a["status"] for a in meta["attempts"][k]] == ["skipped_budget"]
    assert len(h.files("cases")) == 30 and len(h.files("attempts")) == 30
    assert meta["failures"] == []
    assert meta["completed"] is True
    inc = meta["incarnations"][0]
    assert inc["keys_gated"] == gated
    assert inc["keys_ok"] == solved
    assert inc["keys_skipped"] == gated
    checks = meta["env"]["thread_assert_checks"]
    assert len(checks) == 1 + 10                       # no check for gated keys
    assert [c["key"] for c in checks[1:]] == solved


# ---------------------------------------------------------------------------
# 9. a violated thread assert is fatal and writes no record
# ---------------------------------------------------------------------------
def test_thread_env_violation_is_fatal_before_any_solve(h, capsys):
    h.mp.setenv("OMP_NUM_THREADS", "4")
    r = h.run("s1")
    out = capsys.readouterr().out
    assert r.system_exit is True and r.code == 1 and r.rc == 1
    assert h.solver.calls == []
    assert h.files("cases") == [] and h.files("attempts") == []
    assert "thread env assert failed" in out
    meta = h.meta("s1")
    assert meta["completed"] is False and meta["ended"] is None
    assert meta["records"] == {} and meta["attempts"] == {}
    assert meta["incarnations"] == []
    assert "thread env assert failed" in meta["fatal"]
    # the anchor is frozen before the thread assert, and stays intact
    assert h.pair_path().is_file()
    assert meta["pair"]["sha256"] == sha256_file(h.pair_path())


# ---------------------------------------------------------------------------
# 10. normal thread env: one assert at start and one before EVERY solve
# ---------------------------------------------------------------------------
def test_thread_env_asserted_at_start_and_before_every_solve(h):
    r = h.run("s1", "--max-gb", "0.2")
    assert (r.rc, r.system_exit) == (0, False)
    env = h.meta("s1")["env"]
    assert env["thread_env_asserted"] is True
    assert env["thread_env_set"] == dict(THREAD_ENV)
    assert set(env["thread_env_inherited"]) == set(D.THREAD_VARS)
    checks = env["thread_assert_checks"]
    assert len(checks) == 1 + len(h.solver.calls) == 11
    assert checks[0] == {"when": "start", "key": None, "sequence": 1,
                         "ok": True, "values": dict(THREAD_ENV)}
    seqs = [c["sequence"] for c in checks]
    assert seqs == sorted(set(seqs)) == list(range(1, 12))
    assert [c["when"] for c in checks[1:]] == ["pre_solve"] * 10
    assert [c["key"] for c in checks[1:]] == h.solver.keys
    for c in checks:
        assert c["ok"] is True and c["values"] == dict(THREAD_ENV)


# ---------------------------------------------------------------------------
# 11. git unavailable: fail closed, no provenance, no solve
# ---------------------------------------------------------------------------
def test_git_unavailable_fails_closed_before_any_solve(h, capsys):
    h.use_git(NoGit())
    r = h.run("s1")
    out = capsys.readouterr().out
    assert (r.rc, r.system_exit) == (1, False)
    assert h.solver.calls == []
    assert not h.block_dir("s1").exists()
    assert not h.pair_path().exists()
    assert h.files("cases") == [] and h.files("attempts") == []
    assert "git unavailable" in out


# ---------------------------------------------------------------------------
# 12. dirty tracked tree at block start: no anchor may be frozen
# ---------------------------------------------------------------------------
def test_dirty_tracked_tree_at_start_is_fatal(h, capsys):
    h.use_git(FakeGit(dirty_start=" M emfit/mode2d.py\n"))
    r = h.run("s1")
    out = capsys.readouterr().out
    assert (r.rc, r.system_exit) == (1, False)
    assert h.solver.calls == []
    assert h.files("cases") == [] and h.files("attempts") == []
    assert not h.pair_path().exists()                  # never frozen dirty
    assert not h.meta_path("s1").exists()
    assert "dirty at pair creation" in out and "emfit/mode2d.py" in out


# ---------------------------------------------------------------------------
# 12b. dirty tracked tree at block start under an EXISTING anchor
# ---------------------------------------------------------------------------
def test_dirty_tracked_tree_at_start_with_existing_anchor_is_fatal(h, capsys):
    s1 = h.use_solver(FakeSolver(interrupt_at=1))
    r1 = h.run("s1")
    assert r1.system_exit is True and r1.code == 130
    assert h.pair_path().is_file()
    pair_sha = sha256_file(h.pair_path())
    capsys.readouterr()

    h.use_git(FakeGit(dirty_start=" M emfit/mode2d.py\n"))
    h.use_solver(FakeSolver())
    r2 = h.run("s1")
    out = capsys.readouterr().out
    assert (r2.rc, r2.system_exit) == (1, False)
    assert s1.calls and h.solver.calls == []           # no solve on the dirty tree
    meta = h.meta("s1")
    st = meta["source_tree"]
    assert st["clean_tracked_start"] is False
    assert st["dirty_paths_start"] == ["emfit/mode2d.py"]
    assert meta["completed"] is False and meta["ended"] is not None
    assert len(meta["incarnations"]) == 1              # no new incarnation
    assert meta["incarnations"][0]["outcome"] == "in_progress"
    assert meta["records"] == {}
    assert sha256_file(h.pair_path()) == pair_sha      # anchor untouched
    assert "dirty at block start" in out and "emfit/mode2d.py" in out


# ---------------------------------------------------------------------------
# 13. dirty tracked tree at block END
# ---------------------------------------------------------------------------
def test_dirty_tracked_tree_at_end_aborts_the_block(h, capsys):
    h.use_git(FakeGit(dirty_start="", dirty_end=" M emfit/mode2d.py\n"))
    r = h.run("s1")
    out = capsys.readouterr().out
    assert r.system_exit is True and r.code == 1 and r.rc != 0
    meta = h.meta("s1")
    st = meta["source_tree"]
    assert st["clean_tracked_start"] is True
    assert st["clean_tracked_end"] is False
    assert st["dirty_paths_end"] == ["emfit/mode2d.py"]
    assert st["match_end"]["ok"] is True               # sources still match
    assert meta["completed"] is False and meta["completed_at"] is None
    inc = meta["incarnations"][0]
    assert inc["outcome"] == "aborted" and inc["ended"] is not None
    assert len(h.solver.calls) == 30                   # solves ran, end check failed
    assert "end-of-block provenance check failed" in out


# ---------------------------------------------------------------------------
# 14. manifest row count mismatch
# ---------------------------------------------------------------------------
def test_manifest_row_count_mismatch_stops_before_any_solve(h, tmp_path,
                                                            capsys):
    rows = manifest_rows()
    short = tmp_path / "short_manifest.csv"
    with open(short, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows[:29])
    h.mp.setattr(D, "MANIFEST_REL", str(short))
    kind, val = run_raw(h)
    out = capsys.readouterr().out
    # the manifest stage sits inside the fail-closed handler: FATAL is
    # reported and the block exits non-zero with no exception escaping.
    assert kind == "rc" and val == 1
    assert "FATAL: manifest has 29 rows, expected 30" in out
    assert "Traceback" not in out
    assert h.solver.calls == []
    assert h.files("cases") == [] and h.files("attempts") == []
    assert not h.meta_path("s1").exists()
    assert not h.pair_path().exists()


# ---------------------------------------------------------------------------
# 15. a manifest row whose rebuilt spec_hash does not match
# ---------------------------------------------------------------------------
def test_manifest_spec_hash_mismatch_stops_before_any_solve(h, capsys):
    rows = manifest_rows()
    rows[0]["spec_hash"] = "0" * 64
    h.mp.setattr(D, "load_manifest", lambda: rows)
    kind, val = run_raw(h)
    out = capsys.readouterr().out
    assert kind == "rc" and val == 1
    assert "FATAL: " in out and "spec_hash mismatch" in out
    assert "Traceback" not in out
    assert h.solver.calls == []
    assert h.files("cases") == [] and h.files("attempts") == []
    assert not h.meta_path("s1").exists()
    assert not h.pair_path().exists()


# ---------------------------------------------------------------------------
# 16. the solver source changes before the first solve (vs the FROZEN anchor)
# ---------------------------------------------------------------------------
def test_solver_change_before_solve_aborts_against_the_frozen_anchor(h, capsys):
    real = D.hash_sources
    frozen_solver_sha = real()["solver"]["sha256"]
    seen = []

    def fake_hash_sources():
        seen.append(1)
        src = json.loads(json.dumps(real()))           # deep copy
        # call 1 = block start (freezes the anchor), call 2 = the block-start
        # fingerprint, call 3 = the immediate pre-solve re-hash
        if len(seen) >= 3:
            src["solver"]["sha256"] = "0" * 64
        return src

    h.mp.setattr(D, "hash_sources", fake_hash_sources)
    r = h.run("s1")
    out = capsys.readouterr().out
    assert r.system_exit is True and r.code == 1 and r.rc == 1
    assert h.solver.calls == []
    assert len(seen) == 3                              # start + fingerprint + recheck
    meta = h.meta("s1")
    assert meta["source_tree"]["per_case_recheck_ok"] is False
    assert meta["source_tree"]["match_start"]["ok"] is True
    assert meta["completed"] is False
    inc = meta["incarnations"][0]
    assert inc["outcome"] == "aborted" and inc["ended"] is not None
    assert meta["ended"] is not None
    assert meta["records"] == {} and meta["attempts"] == {}
    assert h.files("cases") == [] and h.files("attempts") == []
    assert "solver source changed before solve" in out
    # the message quotes the FROZEN anchor hash, not the drifted one
    assert "frozen solver sha256=%s" % frozen_solver_sha in out
    assert "frozen solver sha256=%s" % ("0" * 64) not in out
    # the anchor itself is NOT rewritten by the observation
    assert h.pair()["source_hashes"]["solver"]["sha256"] == frozen_solver_sha
    # the pre_solve thread assert DID run and this abort path refreshes the
    # env block, so both the start and the pre_solve checks are recorded.
    whens = [c["when"] for c in meta["env"]["thread_assert_checks"]]
    assert whens == ["start", "pre_solve"]


# ---------------------------------------------------------------------------
# 17. s2 runs after a completed s1 and carries its own block identity
# ---------------------------------------------------------------------------
def test_s2_runs_after_completed_s1(h, capsys):
    keys = manifest_keys()
    s1 = h.use_solver(FakeSolver())
    assert h.run("s1").rc == 0
    # an informational non-empty log for the s2 launch only
    h.use_git(FakeGit(log_out="deadbee an extra commit\n"))
    s2 = h.use_solver(FakeSolver())
    r2 = h.run("s2")
    assert (r2.rc, r2.system_exit) == (0, False)
    m1, m2 = h.meta("s1"), h.meta("s2")
    assert m1["completed"] is True and m2["completed"] is True
    assert m2["block"] == "s2" and m2["tag"] == D.TAG
    assert "repo_head" not in m1 and "repo_head" not in m2
    # both blocks share the one write-once anchor
    assert m2["frozen_source_revision"] == \
        m1["frozen_source_revision"] == FAKE_HEAD
    assert m2["pair"] == m1["pair"]
    assert m2["source_hashes"] == m1["source_hashes"]
    assert m2["file_hashes"] == m1["file_hashes"]
    assert m2["manifest"] == m1["manifest"]
    assert m2["incarnations"][0]["incarnation_head"] == FAKE_HEAD
    assert m2["incarnations"][0]["commits_since_anchor"] == \
        ["deadbee an extra commit"]
    assert m1["incarnations"][0]["commits_since_anchor"] == []
    assert len(s1.calls) == 30 and len(s2.calls) == 30
    assert h.files("cases", "s2") == sorted("%s.json" % k for k in keys)
    assert len(m2["records"]) == 30
    for k in keys:
        rec = h.case(k, "s2")
        assert rec["block"] == "s2" and rec["attempt"] == 1
        assert h.case(k, "s1")["block"] == "s1"
    assert m2["source_tree"]["hashes_start"] == m2["source_tree"]["hashes_end"]
    assert m1["incarnations"][0]["outcome"] == "completed"
    assert m2["incarnations"][0]["outcome"] == "completed"


# ---------------------------------------------------------------------------
# extras: CLI parsing, --paired-dir override, --ruling, atomic JSON writer
# ---------------------------------------------------------------------------
def test_parse_args_defaults_and_guards():
    a = D.parse_args(["--block", "s1", "--ruling", "docs/te_ruling.md"])
    assert a.block == "s1" and a.max_gb == 48.0 and a.jobs == 1
    assert a.paired_dir == D.OUT_PARENT_REL
    assert a.ruling == "docs/te_ruling.md"             # MANDATORY, never None
    assert not hasattr(D, "RULING_REL")                # no default ruling path
    # --ruling is REQUIRED: any invocation without it is refused by argparse
    for argv in (["--block", "s1"], ["--block", "s2"],
                 ["--block", "s1", "--max-gb", "48"], [],
                 ["--block", "s1", "--out", "x"]):     # --out no longer exists
        with pytest.raises(SystemExit) as exc:
            D.parse_args(argv)
        assert exc.value.code == 2
    # WITH --ruling supplied only the remaining guards refuse
    for argv in (["--block", "s3", "--ruling", "r.md"],
                 ["--block", "s1", "--jobs", "2", "--ruling", "r.md"],
                 ["--block", "s1", "--out", "x", "--ruling", "r.md"]):
        with pytest.raises(SystemExit) as exc:
            D.parse_args(argv)
        assert exc.value.code == 2


def test_parse_args_ruling_is_required(capsys):
    with pytest.raises(SystemExit) as exc:
        D.parse_args(["--block", "s1"])
    assert exc.value.code == 2
    err = capsys.readouterr().err
    assert "--ruling" in err and "required" in err


def test_paired_dir_override_redirects_the_block_dir(h, tmp_path):
    custom = tmp_path / "custom_pair"
    r = h.run("s1", "--paired-dir", str(custom))
    assert (r.rc, r.system_exit) == (0, False)
    with open(custom / "s1" / "meta.json") as fh:
        meta = json.load(fh)
    assert meta["block"] == "s1" and meta["completed"] is True
    assert len(meta["records"]) == 30
    assert (custom / D.PAIR_FILE_NAME).is_file()       # anchor in the pair dir
    assert meta["pair"]["sha256"] == sha256_file(custom / D.PAIR_FILE_NAME)
    assert not (h.out_parent / "s1").exists()
    assert not h.pair_path().exists()
    assert sorted(p.name for p in (custom / "s1" / "cases").iterdir()) == sorted(
        "%s.json" % k for k in manifest_keys())


def test_ruling_is_recorded_on_every_launch(h, tmp_path):
    ruling = tmp_path / "te_ruling.md"
    ruling.write_text("# fixture ruling\n")
    r = h.run("s1", "--ruling", str(ruling))
    assert (r.rc, r.system_exit) == (0, False)
    meta = h.meta("s1")
    assert set(meta["ruling"]) == {"path", "sha256"}
    assert meta["ruling"]["sha256"] == sha256_file(ruling)
    assert Path(meta["ruling"]["path"]).name == "te_ruling.md"
    assert h.pair()["governing_docs"]["ruling"] == meta["ruling"]
    # s2 presents the SAME document and records the identical binding
    r2 = h.run("s2", "--ruling", str(ruling))
    assert (r2.rc, r2.system_exit) == (0, False)
    assert h.meta("s2")["ruling"] == meta["ruling"]
    # the default launch (no --ruling on the command line) is refused outright
    assert h.run("s1", ruling=False).code == 2


def test_write_json_atomic_and_load_json_roundtrip(tmp_path):
    p = tmp_path / "sub" / "meta.json"
    payload = {"b": 1, "a": [1, 2, 3], "s": "x"}
    D.write_json_atomic(str(p), payload)
    text = p.read_text()
    assert json.loads(text) == payload
    assert text.endswith("\n")
    assert text.index('"a"') < text.index('"b"')        # sort_keys=True
    assert '\n ' in text                                # indent=1
    assert not list(p.parent.glob("*.tmp.*"))
    assert D.load_json(str(p)) == payload
    assert D.load_json(str(tmp_path / "missing.json")) is None
    bad = tmp_path / "bad.json"
    bad.write_text("{not json")
    assert D.load_json(str(bad)) is None


# ---------------------------------------------------------------------------
# T1 (18). the anchor is written once and immutable across resume + new commit
# ---------------------------------------------------------------------------
def test_anchor_written_once_and_immutable_across_resume(h, capsys):
    s1 = h.use_solver(FakeSolver(interrupt_at=1))
    r1 = h.run("s1")
    out1 = capsys.readouterr().out
    assert r1.system_exit is True and r1.code == 130
    assert s1.calls and h.pair_path().is_file()
    assert "[pair] anchor written" in out1
    # spec section 2: the anchor's exact key list -- no more, no less
    pair = h.pair()
    assert set(pair) == PAIR_KEYS == {
        "schema", "tag", "policy", "created_utc", "frozen_source_revision",
        "governing_docs", "source_hashes", "file_hashes", "n_files"}
    pair_sha = sha256_file(h.pair_path())

    # a NEW commit lands between the two launches, then the block resumes
    h.use_git(FakeGit(head=NEW_HEAD, log_out="deadbee an extra commit\n"))
    h.use_solver(FakeSolver())
    r2 = h.run("s1")
    out2 = capsys.readouterr().out
    assert (r2.rc, r2.system_exit) == (0, False)
    assert "[pair] anchor written" not in out2            # written exactly once
    assert sha256_file(h.pair_path()) == pair_sha         # bytes untouched
    assert h.pair() == pair
    meta = h.meta("s1")
    assert meta["completed"] is True
    assert meta["pair"] == {"path": D.rel_to_repo(str(h.pair_path())),
                            "sha256": pair_sha}
    assert pair["frozen_source_revision"] == FAKE_HEAD
    assert meta["frozen_source_revision"] == pair["frozen_source_revision"]


# ---------------------------------------------------------------------------
# T2 (19). resume after a new commit: the anchor holds, the HEAD is information
# ---------------------------------------------------------------------------
def test_resume_after_new_commit_keeps_anchor_and_records_new_head(h, capsys):
    h.use_solver(FakeSolver(interrupt_at=1))
    assert h.run("s1").system_exit is True
    capsys.readouterr()

    h.use_git(FakeGit(head=NEW_HEAD, log_out="deadbee an extra commit\n"))
    h.use_solver(FakeSolver())
    r2 = h.run("s1")
    assert (r2.rc, r2.system_exit) == (0, False)
    meta = h.meta("s1")
    assert set(meta) == META_KEYS
    assert "repo_head" not in meta                        # rev3: no such key
    assert meta["frozen_source_revision"] == FAKE_HEAD    # the anchor, not HEAD
    assert h.pair()["frozen_source_revision"] == FAKE_HEAD
    incs = meta["incarnations"]
    assert len(incs) == 2
    assert incs[0]["outcome"] == "interrupted"
    assert incs[0]["incarnation_head"] == FAKE_HEAD
    assert incs[1]["incarnation"] == 2 and incs[1]["outcome"] == "completed"
    assert incs[1]["incarnation_head"] == NEW_HEAD        # informational only
    assert incs[1]["commits_since_anchor"] == ["deadbee an extra commit"]
    assert h.git.log_ranges == ["%s..%s" % (FAKE_HEAD, NEW_HEAD)]
    assert h.files("cases") == sorted("%s.json" % k for k in manifest_keys())


# ---------------------------------------------------------------------------
# T3 (20). a protected SOURCE file changes between launches -> refused
# ---------------------------------------------------------------------------
def test_protected_source_change_between_launches_is_refused(h, capsys):
    h.use_solver(FakeSolver(interrupt_at=1))
    assert h.run("s1").system_exit is True
    capsys.readouterr()
    pair_sha = sha256_file(h.pair_path())

    # the analyser is a protected SOURCE file (it is in file_hashes), not a
    # governing document: its drift must be refused as a frozen-anchor mismatch
    Path(D.ANALYSER_REL).write_text("# drifted analyser\n")
    s2 = h.use_solver(FakeSolver())
    r2 = h.run("s1")
    out = capsys.readouterr().out
    assert (r2.rc, r2.system_exit) == (1, False)
    assert s2.calls == []                                 # no solve, ever
    assert "FATAL: frozen anchor mismatch, refusing to run (no solve)" in out
    analyser_rel = D.ANALYSER_REL.replace(os.sep, "/")
    meta = h.meta("s1")
    ms = meta["source_tree"]["match_start"]
    assert ms["ok"] is False
    assert ms["mismatching"] == [analyser_rel]
    assert ms["missing"] == [] and ms["extra"] == []
    assert ms["package_digest_ok"] is True
    assert meta["completed"] is False
    fail = meta["failures"][-1]
    assert fail["kind"] == "frozen_anchor_mismatch"
    assert fail["mismatching"] == [analyser_rel]
    assert fail["governing_doc_problems"] == []
    assert h.files("cases") == [] and h.files("attempts") == []
    assert sha256_file(h.pair_path()) == pair_sha         # anchor not repaired


# ---------------------------------------------------------------------------
# T4 (21). compare_to_frozen: an added file is "extra", a removed one "missing"
# ---------------------------------------------------------------------------
def test_compare_to_frozen_reports_extra_and_missing_files():
    # synthetic structures ONLY: the real emfit package is never touched
    def make_sources():
        pkg = {"emfit/__init__.py": "1" * 64, "emfit/mode2d.py": "2" * 64}
        return {
            "runner": {"path": "tools/mc/run.py", "sha256": "a" * 64},
            "driver": {"path": "tools/mc/drv.py", "sha256": "b" * 64},
            "analyser": {"path": "tools/mc/ana.py", "sha256": "c" * 64},
            "archiver": {"path": "tools/mc/arc.py", "sha256": "f" * 64},
            "gitignore": {"path": ".gitignore", "sha256": "1" * 64},
            "solver": {"module": "emfit.mode2d", "file": "emfit/mode2d.py",
                       "sha256": "2" * 64, "package_files": dict(pkg),
                       "package_digest": "d" * 64, "compiled_extensions": {}},
        }

    def clone(src):
        return json.loads(json.dumps(src))

    sources = make_sources()
    pair = {"file_hashes": D.flat_file_hashes(sources),
            "source_hashes": sources}
    assert D.compare_to_frozen(sources, pair) == {
        "ok": True, "mismatching": [], "missing": [], "extra": [],
        "package_digest_ok": True}

    # a .py file ADDED to the package -> extra
    added = clone(sources)
    added["solver"]["package_files"]["emfit/new_module.py"] = "e" * 64
    res = D.compare_to_frozen(added, pair)
    assert res["ok"] is False and res["extra"] == ["emfit/new_module.py"]
    assert res["missing"] == [] and res["mismatching"] == []

    # a package file REMOVED -> missing
    removed = clone(sources)
    del removed["solver"]["package_files"]["emfit/__init__.py"]
    res = D.compare_to_frozen(removed, pair)
    assert res["ok"] is False and res["missing"] == ["emfit/__init__.py"]
    assert res["extra"] == [] and res["mismatching"] == []

    # a package file EDITED -> mismatching
    edited = clone(sources)
    edited["solver"]["package_files"]["emfit/__init__.py"] = "9" * 64
    res = D.compare_to_frozen(edited, pair)
    assert res["ok"] is False and res["mismatching"] == ["emfit/__init__.py"]
    assert res["missing"] == [] and res["extra"] == []


# ---------------------------------------------------------------------------
# T5 (22). a block directory without a pair anchor is never adopted
# ---------------------------------------------------------------------------
def test_meta_without_pair_anchor_is_never_adopted(h, capsys):
    payload = {"schema": D.SCHEMA, "block": "s1", "completed": False,
               "pair": {"sha256": "0" * 64}}
    h.write_s1_meta(payload)
    s = h.use_solver(FakeSolver())
    r = h.run("s1")
    out = capsys.readouterr().out
    assert (r.rc, r.system_exit) == (1, False)
    assert "FATAL: " in out and "exists without a pair anchor" in out
    assert "is never adopted" in out
    assert not h.pair_path().exists()                     # no anchor invented
    assert s.calls == []
    assert h.files("cases") == [] and h.files("attempts") == []
    with open(h.meta_path("s1")) as fh:                   # the old meta untouched
        assert json.load(fh) == payload


# ---------------------------------------------------------------------------
# T6 (23). --block s2 with no pair anchor (even with a "completed" s1) -> refused
# ---------------------------------------------------------------------------
def test_s2_without_pair_anchor_is_refused(h, capsys):
    h.write_s1_meta({"schema": D.SCHEMA, "block": "s1", "completed": True,
                     "completed_at": "2026-12-20T00:00:00Z",
                     "pair": {"sha256": "0" * 64}})
    s = h.use_solver(FakeSolver())
    r = h.run("s2")
    out = capsys.readouterr().out
    assert (r.rc, r.system_exit) == (1, False)
    assert ("is missing and only a first --block s1 launch may create it"
            in out)
    assert not h.pair_path().exists()                     # s2 never creates it
    assert not h.block_dir("s2").exists()
    assert s.calls == []


# ---------------------------------------------------------------------------
# T7 (24). an anchor with a foreign schema / tag / policy is refused
# ---------------------------------------------------------------------------
def test_pair_anchor_wrong_schema_tag_policy_is_refused(h, capsys):
    def valid_pair():
        src = D.hash_sources()
        pair = {"schema": D.PAIR_SCHEMA, "tag": D.TAG, "policy": D.POLICY,
                "created_utc": "2026-12-20T00:00:00Z",
                "frozen_source_revision": FAKE_HEAD,
                "governing_docs": D.governing_docs_block(None),
                "source_hashes": src,
                "file_hashes": D.flat_file_hashes(src)}
        pair["n_files"] = len(pair["file_hashes"])
        return pair

    expected = {"schema": D.PAIR_SCHEMA, "tag": D.TAG, "policy": D.POLICY}
    bads = {"schema": "pairedB_rev2_pair_v1", "tag": "pairedB_rev2",
            "policy": "A"}
    s = h.use_solver(FakeSolver())
    for field in ("schema", "tag", "policy"):
        pair = valid_pair()
        pair[field] = bads[field]
        D.write_json_atomic(str(h.pair_path()), pair)
        before = sha256_file(h.pair_path())
        capsys.readouterr()
        r = h.run("s1")
        out = capsys.readouterr().out
        assert (r.rc, r.system_exit) == (1, False), field
        assert ("pair anchor %s=%r, expected %r"
                % (field, bads[field], expected[field])) in out
        assert sha256_file(h.pair_path()) == before       # never repaired
        assert not h.meta_path("s1").exists()
        assert s.calls == []
        assert h.files("cases") == [] and h.files("attempts") == []


# ---------------------------------------------------------------------------
# T8 (25). a governing document edited after the anchor was frozen -> refused
# ---------------------------------------------------------------------------
def test_governing_doc_edited_after_anchor_is_refused(h, capsys):
    h.use_solver(FakeSolver(interrupt_at=1))
    assert h.run("s1").system_exit is True
    capsys.readouterr()
    pair_sha = sha256_file(h.pair_path())

    Path(D.PREREG_REL).write_text("# amended prereg doc\n")
    s = h.use_solver(FakeSolver())
    r = h.run("s1")
    out = capsys.readouterr().out
    assert (r.rc, r.system_exit) == (1, False)
    assert "FATAL: frozen anchor mismatch, refusing to run (no solve)" in out
    assert "governing doc prereg changed on disk" in out
    meta = h.meta("s1")
    ms = meta["source_tree"]["match_start"]
    assert ms["ok"] is True                    # sources untouched, the doc drifted
    problems = meta["failures"][-1]["governing_doc_problems"]
    assert len(problems) == 1
    assert problems[0].startswith("governing doc prereg changed on disk: ")
    assert meta["completed"] is False
    assert s.calls == []
    assert h.files("cases") == [] and h.files("attempts") == []
    assert sha256_file(h.pair_path()) == pair_sha


# ---------------------------------------------------------------------------
# R1 (round 9). the TE ruling is MANDATORY: no --ruling -> refused, no writes
# ---------------------------------------------------------------------------
def test_missing_ruling_is_refused_before_any_write(h, capsys):
    s = h.use_solver(FakeSolver())
    r = h.run("s1", ruling=False)
    assert r.system_exit is True and r.code == 2 and r.rc == 2
    assert "--ruling" in capsys.readouterr().err
    assert not h.pair_path().exists()                     # no anchor invented
    assert not h.block_dir("s1").exists()
    assert s.calls == []


# ---------------------------------------------------------------------------
# R2 (round 9). the anchor binds the ruling + hashes the archiver/.gitignore
# ---------------------------------------------------------------------------
def test_anchor_freezes_ruling_archiver_and_gitignore(h):
    r = h.run("s1")
    assert (r.rc, r.system_exit) == (0, False)
    pair = h.pair()
    ruling = pair["governing_docs"]["ruling"]
    assert set(ruling) == {"path", "sha256"}              # NEVER null
    assert ruling["sha256"] == sha256_file(h.ruling_path)
    assert Path(ruling["path"]).name == h.ruling_path.name
    assert pair["governing_docs"]["ruling"] == h.meta("s1")["ruling"]

    fh = pair["file_hashes"]
    archiver_path = D.ARCHIVER_REL.replace(os.sep, "/")
    assert archiver_path in fh
    assert fh[archiver_path] == sha256_file(
        MC_DIR / "archive_paired_scopeB_rev3.py")
    assert ".gitignore" in fh
    assert fh[".gitignore"] == sha256_file(REPO_ROOT / ".gitignore")
    assert pair["n_files"] == len(fh)
    assert pair["source_hashes"]["archiver"]["path"] == archiver_path
    assert set(pair["source_hashes"]) == SOURCE_KEYS
    assert h.meta("s1")["file_hashes"] == fh


# ---------------------------------------------------------------------------
# R3 (round 9). a later launch with a DIFFERENT ruling document is refused
# ---------------------------------------------------------------------------
def test_relaunch_with_a_different_ruling_is_refused(h, tmp_path, capsys):
    h.use_solver(FakeSolver(interrupt_at=1))
    assert h.run("s1").system_exit is True
    capsys.readouterr()
    pair_sha = sha256_file(h.pair_path())

    amended = tmp_path / "amended_ruling.md"
    amended.write_text("# amended TE ruling: different bytes\n")
    h.ruling_path = amended
    s = h.use_solver(FakeSolver())
    r = h.run("s1")
    out = capsys.readouterr().out
    assert (r.rc, r.system_exit) == (1, False)
    assert "NOT the anchored ruling" in out
    assert s.calls == []                                 # no solve, ever
    assert sha256_file(h.pair_path()) == pair_sha        # anchor not repaired
    assert h.files("cases") == [] and h.files("attempts") == []


# ---------------------------------------------------------------------------
# R3b (round 9). the binding is path + sha256: the same bytes at another
# path is a DIFFERENT document and is refused too
# ---------------------------------------------------------------------------
def test_relaunch_with_ruling_at_another_path_is_refused(h, tmp_path, capsys):
    h.use_solver(FakeSolver(interrupt_at=1))
    assert h.run("s1").system_exit is True
    capsys.readouterr()

    twin = tmp_path / "te_ruling_copy.md"
    twin.write_bytes(h.ruling_path.read_bytes())
    assert sha256_file(twin) == sha256_file(h.ruling_path)   # identical bytes
    h.ruling_path = twin
    s = h.use_solver(FakeSolver())
    r = h.run("s1")
    out = capsys.readouterr().out
    assert (r.rc, r.system_exit) == (1, False)
    assert "NOT the anchored ruling" in out
    assert s.calls == []


# ---------------------------------------------------------------------------
# R4 (round 9). the SAME ruling on a later launch (s2) is accepted
# ---------------------------------------------------------------------------
def test_s2_resume_with_the_same_ruling_is_accepted(h):
    assert h.run("s1").rc == 0
    r2 = h.run("s2")
    assert (r2.rc, r2.system_exit) == (0, False)
    assert h.meta("s2")["ruling"] == h.meta("s1")["ruling"]
    assert h.pair()["governing_docs"]["ruling"] == h.meta("s1")["ruling"]
    assert h.meta("s2")["ruling"]["sha256"] == sha256_file(h.ruling_path)


# ---------------------------------------------------------------------------
# R5 (round 9). a structurally valid anchor whose ruling is null is unusable
# ---------------------------------------------------------------------------
def test_anchor_with_null_ruling_is_refused(h, capsys):
    src = D.hash_sources()
    pair = {"schema": D.PAIR_SCHEMA, "tag": D.TAG, "policy": D.POLICY,
            "created_utc": "2026-12-20T00:00:00Z",
            "frozen_source_revision": FAKE_HEAD,
            "governing_docs": D.governing_docs_block(None),
            "source_hashes": src,
            "file_hashes": D.flat_file_hashes(src)}
    pair["n_files"] = len(pair["file_hashes"])
    assert pair["governing_docs"]["ruling"] is None
    D.write_json_atomic(str(h.pair_path()), pair)
    before = sha256_file(h.pair_path())
    s = h.use_solver(FakeSolver())
    r = h.run("s1")
    out = capsys.readouterr().out
    assert (r.rc, r.system_exit) == (1, False)
    assert "governing_docs.ruling is null or malformed" in out
    assert sha256_file(h.pair_path()) == before          # never repaired
    assert not h.meta_path("s1").exists()
    assert s.calls == []
    assert h.files("cases") == [] and h.files("attempts") == []


# ---------------------------------------------------------------------------
# R6 (round 9). check_governing_docs: a null entry for ANY of the three
# governing documents (prereg, manifest, ruling) is a FATAL, never a skip
# ---------------------------------------------------------------------------
def test_check_governing_docs_null_entry_is_fatal(h):
    docs = D.governing_docs_block(str(h.ruling_path))
    assert set(docs) == {"prereg", "manifest", "ruling"}
    assert docs["ruling"] is not None
    assert D.check_governing_docs(docs) == []
    for name in ("prereg", "manifest", "ruling"):
        bad = json.loads(json.dumps(docs))
        bad[name] = None
        with pytest.raises(D.Fatal) as exc:
            D.check_governing_docs(bad)
        assert name in str(exc.value)
        assert "mandatory" in str(exc.value)
    # a malformed (non-dict) entry is reported as a problem, not a skip
    for name in ("prereg", "manifest", "ruling"):
        bad = json.loads(json.dumps(docs))
        bad[name] = "not-a-doc"
        problems = D.check_governing_docs(bad)
        assert problems == ["governing doc %r is malformed in the anchor"
                            % name]


# ---------------------------------------------------------------------------
# S (rev2 4.1, rev5).  THE SESSION LOCK: ONE live session per PAIR DIRECTORY.
# The lock file is keyed on the absolute pair directory ALONE (never on the
# block name), so s1, s2 and every incarnation of either block contend for the
# SAME lock.  Taken atomically BEFORE anything is written, released on every
# exit path, stale (dead-pid) locks recovered once, and every doubt fails
# closed.
# ---------------------------------------------------------------------------
def _dead_pid():
    """A pid that is certainly dead: a real child, reaped by wait()."""
    proc = subprocess.Popen([sys.executable, "-c", "pass"])
    proc.wait()
    return proc.pid


def _live_child():
    """A real live child process (terminated by the caller)."""
    return subprocess.Popen([sys.executable, "-c",
                             "import time; time.sleep(60)"])


def test_session_lock_acquired_before_the_anchor_and_released(h, capsys):
    r = h.run("s1")
    out = capsys.readouterr().out
    assert (r.rc, r.system_exit) == (0, False)
    assert "session lock acquired" in out
    # taken BEFORE anything was written (the anchor line comes later)
    assert out.index("session lock acquired") < out.index("[pair] anchor")
    assert h.lock_files() == []                     # released on exit


def test_session_lock_never_lands_inside_the_pair_dir(h, capsys):
    h.run("s1")
    capsys.readouterr()
    lock = h.lock_path()
    digest = hashlib.sha256(str(h.out_parent).encode("utf-8")).hexdigest()[:8]
    assert lock.name == "tm_paired_%s.lock" % digest
    assert lock.parent == h.lock_dir
    assert not list(h.out_parent.rglob("*.lock"))


def test_session_lock_path_keys_on_the_pair_dir_only(tmp_path, monkeypatch):
    monkeypatch.setenv(D.SESSION_LOCK_ENV, str(tmp_path))
    a = D.session_lock_path(str(tmp_path / "out_a"))
    b = D.session_lock_path(str(tmp_path / "out_b"))
    assert a != b
    assert D.session_lock_path(str(tmp_path / "out_a") + "/") == a


def test_session_lock_refuses_a_second_launch_with_a_live_pid(h, capsys):
    p = h.plant_lock({"pid": os.getpid(),
                      "started_utc": "2026-12-20T00:00:00Z"})
    s = h.use_solver(FakeSolver())
    r = h.run("s1")
    out = capsys.readouterr().out
    assert (r.rc, r.system_exit) == (1, False)
    assert "appears to be running" in out
    assert str(p) in out and str(os.getpid()) in out
    assert "Remedy" in out
    assert s.calls == []
    assert not h.out_parent.exists()        # nothing at all was written
    assert p.exists()                       # the holder's lock is untouched


def test_session_lock_refuses_a_live_child_process(h, capsys):
    proc = _live_child()
    try:
        p = h.plant_lock({"pid": proc.pid,
                          "started_utc": "2026-12-20T00:00:00Z"})
        r = h.run("s1")
        out = capsys.readouterr().out
        assert (r.rc, r.system_exit) == (1, False)
        assert "appears to be running" in out and str(proc.pid) in out
        assert str(p) in out
        assert proc.poll() is None          # the live session is not killed
        assert not h.out_parent.exists()
        assert p.exists()
    finally:
        proc.terminate()
        proc.wait(timeout=30)


def test_session_lock_recovers_a_stale_lock_from_a_kill(h, capsys):
    dead = _dead_pid()
    p = h.plant_lock({"pid": dead, "started_utc": "2026-12-20T00:00:00Z"})
    s = h.use_solver(FakeSolver())
    r = h.run("s1")
    out = capsys.readouterr().out
    assert (r.rc, r.system_exit) == (0, False)
    assert "removing stale session lock" in out and str(dead) in out
    assert len(s.calls) == 30
    assert h.meta("s1")["completed"] is True
    assert h.lock_files() == []             # replaced, then released


def test_session_lock_second_attempt_failure_is_fatal(h, capsys, monkeypatch):
    dead = _dead_pid()
    h.plant_lock({"pid": dead, "started_utc": "2026-12-20T00:00:00Z"})
    real_unlink = os.unlink

    def racing_unlink(path):
        """Another session grabs the lock the instant we drop the stale one."""
        real_unlink(path)
        if str(path).endswith(".lock"):
            h.plant_lock({"pid": dead,
                          "started_utc": "2026-12-20T00:00:00Z"})

    monkeypatch.setattr(D.os, "unlink", racing_unlink)
    s = h.use_solver(FakeSolver())
    r = h.run("s1")
    out = capsys.readouterr().out
    assert (r.rc, r.system_exit) == (1, False)
    assert "still held by pid=%d after removing a stale lock" % dead in out
    assert s.calls == []
    assert not h.out_parent.exists()


def test_session_lock_unprobeable_pid_fails_closed(h, capsys, monkeypatch):
    p = h.plant_lock({"pid": 12345, "started_utc": "2026-12-20T00:00:00Z"})

    def boom(pid):
        raise RuntimeError("probe exploded")

    monkeypatch.setattr(D, "_pid_alive", boom)
    r = h.run("s1")
    out = capsys.readouterr().out
    assert (r.rc, r.system_exit) == (1, False)
    assert "cannot be probed (fail closed)" in out
    assert p.exists()                       # an unknown holder is never removed
    assert not h.out_parent.exists()


def test_session_lock_corrupt_lock_file_is_treated_as_held(h, capsys):
    p = h.plant_lock("{not json")
    r = h.run("s1")
    out = capsys.readouterr().out
    assert (r.rc, r.system_exit) == (1, False)
    assert "appears to be running" in out
    assert p.exists()
    assert not h.out_parent.exists()


def test_session_lock_released_after_a_fatal_abort(h, capsys):
    h.mp.setenv("OMP_NUM_THREADS", "4")
    r = h.run("s1")
    out = capsys.readouterr().out
    assert (r.rc, r.system_exit) == (1, True)
    assert "thread env assert failed" in out
    assert h.lock_files() == []


def test_session_lock_released_after_a_hard_interruption(h, capsys):
    h.use_solver(FakeSolver(interrupt_at=1))
    r = h.run("s1")
    capsys.readouterr()
    assert r.system_exit is True and r.code == 130
    assert h.lock_files() == []             # SystemExit still runs the finally


# ---------------------------------------------------------------------------
# S2 (rev5).  THE LOCK IS PAIR-WIDE: one live process per PAIR DIRECTORY.
# The lock name is keyed on the absolute pair directory ALONE, so s1 and s2
# (and every incarnation of either) contend for the SAME lock file and the two
# session processes can never overlap in time (preregistration section 4.1).
# ---------------------------------------------------------------------------
def _lock_holding_child(h, block="s1", pair_dir=None):
    """A REAL child python process holding the driver's PAIR-WIDE lock.

    The child imports the driver itself and claims the pair lock exactly as a
    launch does (``acquire_session_lock``), then sleeps.  Returns
    ``(proc, lock_path)`` once the lock file exists and records the child's
    pid.  The caller MUST terminate the child.
    """
    pair_dir = str(h.out_parent if pair_dir is None else pair_dir)
    code = ("import sys; sys.path.insert(0, %r);"
            "import run_paired_scopeB_rev3 as D;"
            "D.acquire_session_lock(%r, %r);"
            "import time; time.sleep(120)"
            % (str(MC_DIR), block, pair_dir))
    proc = subprocess.Popen([sys.executable, "-c", code],
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL)
    lock = h.lock_path()
    deadline = time.time() + 60
    while time.time() < deadline:
        holder = None
        if lock.exists():
            try:
                holder = json.loads(lock.read_text())
            except ValueError:
                holder = None
        if isinstance(holder, dict) and holder.get("pid") == proc.pid:
            return proc, lock
        if proc.poll() is not None:
            break
        time.sleep(0.05)
    proc.terminate()
    proc.wait(timeout=30)
    raise AssertionError("the child process never acquired the pair lock")


def test_s1_and_s2_launches_share_one_pair_wide_lock(h, capsys):
    """s1 and s2 contend for ONE lock: a live s1 refuses a concurrent s2."""
    # the path takes NO block argument, so s1 and s2 cannot get two locks
    assert D.session_lock_path.__code__.co_argcount == 1
    path = D.session_lock_path(str(h.out_parent))
    assert path == D.session_lock_path(str(h.out_parent))
    assert "s1" not in os.path.basename(path)
    assert "s2" not in os.path.basename(path)

    proc, lock = _lock_holding_child(h, block="s1")   # a REAL live s1 session
    try:
        assert str(lock) == path
        s = h.use_solver(FakeSolver())
        r = h.run("s2")                    # a REAL concurrent s2 launch
        out = capsys.readouterr().out
        assert (r.rc, r.system_exit) == (1, False)
        assert "appears to be running" in out
        assert str(lock) in out and str(proc.pid) in out
        assert "s1 and s2 must never overlap" in out
        assert s.calls == []               # s2 never reached the solver
        assert not h.out_parent.exists()   # s2 wrote nothing at all
        assert lock.exists()               # the live s1 lock is untouched
        assert proc.poll() is None         # the live s1 is not killed
    finally:
        proc.terminate()
        proc.wait(timeout=30)


def test_two_simultaneous_s1_launches_cannot_overlap(h, capsys):
    """A second s1 for the same pair directory is refused while the first runs."""
    proc, lock = _lock_holding_child(h, block="s1")
    try:
        s = h.use_solver(FakeSolver())
        r = h.run("s1")
        out = capsys.readouterr().out
        assert (r.rc, r.system_exit) == (1, False)
        assert "appears to be running" in out
        assert str(lock) in out and str(proc.pid) in out
        assert "block=s1" in out
        assert s.calls == []
        assert not h.out_parent.exists()
        assert lock.exists() and proc.poll() is None
    finally:
        proc.terminate()
        proc.wait(timeout=30)


def test_two_simultaneous_s2_launches_cannot_overlap(h, capsys):
    """A second s2 for the same pair directory is refused while the first runs."""
    proc, lock = _lock_holding_child(h, block="s2")
    try:
        s = h.use_solver(FakeSolver())
        r = h.run("s2")
        out = capsys.readouterr().out
        assert (r.rc, r.system_exit) == (1, False)
        assert "appears to be running" in out
        assert str(lock) in out and str(proc.pid) in out
        assert "block=s2" in out
        assert s.calls == []
        assert not h.out_parent.exists()
        assert lock.exists() and proc.poll() is None
    finally:
        proc.terminate()
        proc.wait(timeout=30)


def test_s2_can_acquire_the_pair_lock_after_s1_exits(h, capsys):
    """s2 can claim the pair lock only once s1 has released it."""
    pair_dir = str(h.out_parent)
    p_s1 = D.acquire_session_lock("s1", pair_dir)
    assert Path(p_s1) == h.lock_path()                 # pair-wide, no block
    holder = json.loads(Path(p_s1).read_text())
    assert holder["pid"] == os.getpid() and holder["block"] == "s1"
    # while s1 holds the pair lock, an s2 launch is refused (same pair dir)
    with pytest.raises(D.Fatal) as exc:
        D.acquire_session_lock("s2", pair_dir)
    assert "s1 and s2 must never overlap" in str(exc.value)
    assert Path(p_s1).exists()
    # s1 exits: the lock is released, and then s2 claims the SAME lock path
    D.release_session_lock(p_s1)
    assert not Path(p_s1).exists()
    p_s2 = D.acquire_session_lock("s2", pair_dir)
    assert p_s2 == p_s1 == str(h.lock_path())
    assert json.loads(Path(p_s2).read_text())["block"] == "s2"
    D.release_session_lock(p_s2)
    assert h.lock_files() == []


def test_an_interrupted_s1_resumes_after_the_stale_lock_is_recovered(h,
                                                                    capsys):
    """A lock left by an interrupted (dead) s1 is recovered and s1 resumes."""
    dead = _dead_pid()
    p = h.plant_lock({"pid": dead, "block": "s1", "tag": D.TAG,
                      "started_utc": "2026-12-20T00:00:00Z"})
    assert p == h.lock_path()
    s = h.use_solver(FakeSolver())
    r = h.run("s1")                       # the resumed s1 launch
    out = capsys.readouterr().out
    assert (r.rc, r.system_exit) == (0, False)
    assert "removing stale session lock" in out and str(dead) in out
    assert len(s.calls) == 30
    assert h.meta("s1")["completed"] is True
    assert h.lock_files() == []


def test_a_live_lock_is_never_removed(h, capsys):
    """The refusal path never unlinks a live holder's lock, and our own
    release refuses to drop a lock that records another pid."""
    proc, lock = _lock_holding_child(h, block="s1")
    try:
        before = lock.read_text()
        r = h.run("s2")
        out = capsys.readouterr().out
        assert (r.rc, r.system_exit) == (1, False)
        assert "appears to be running" in out
        assert lock.exists()                       # never unlinked
        assert lock.read_text() == before          # byte-identical
        assert json.loads(lock.read_text())["pid"] == proc.pid
        # releasing another process's lock is refused
        D.release_session_lock(str(lock))
        assert lock.exists() and lock.read_text() == before
        assert "not releasing session lock" in capsys.readouterr().out
        assert proc.poll() is None
    finally:
        proc.terminate()
        proc.wait(timeout=30)


def test_corrupt_or_unprobeable_lock_fails_closed(h, capsys, monkeypatch):
    """A corrupt lock file and an unprobeable holder pid both fail closed and
    the lock file is never removed."""
    p = h.plant_lock("{not json")
    r = h.run("s1")
    out = capsys.readouterr().out
    assert (r.rc, r.system_exit) == (1, False)
    assert "appears to be running" in out
    assert p.exists() and p.read_text() == "{not json"
    assert not h.out_parent.exists()

    # an unprobeable holder pid: also fail closed, lock never removed
    p.write_text(json.dumps({"pid": 12345, "block": "s1",
                             "tag": D.TAG,
                             "started_utc": "2026-12-20T00:00:00Z"}))

    def boom(pid):
        raise RuntimeError("probe exploded")

    monkeypatch.setattr(D, "_pid_alive", boom)
    r2 = h.run("s2")
    out2 = capsys.readouterr().out
    assert (r2.rc, r2.system_exit) == (1, False)
    assert "cannot be probed (fail closed)" in out2
    assert p.exists()
    assert not h.out_parent.exists()


def test_the_pair_lock_name_is_independent_of_the_block(tmp_path, monkeypatch):
    """The lock name is keyed on the absolute pair directory ALONE."""
    monkeypatch.setenv(D.SESSION_LOCK_ENV, str(tmp_path))
    # there is no block argument to vary: the path is a function of the pair
    # directory only, so s1 and s2 map to the same lock file
    assert D.session_lock_path.__code__.co_argcount == 1
    a1 = D.session_lock_path(str(tmp_path / "out_a"))
    a2 = D.session_lock_path(str(tmp_path / "out_a"))
    b = D.session_lock_path(str(tmp_path / "out_b"))
    assert a1 == a2
    assert a1 != b                                 # distinct pairs: distinct
    digest_a = hashlib.sha256(
        str(tmp_path / "out_a").encode("utf-8")).hexdigest()[:8]
    digest_b = hashlib.sha256(
        str(tmp_path / "out_b").encode("utf-8")).hexdigest()[:8]
    assert Path(a1).name == "tm_paired_%s.lock" % digest_a
    assert Path(b).name == "tm_paired_%s.lock" % digest_b
    assert "s1" not in Path(a1).name and "s2" not in Path(a1).name
    assert Path(a1).parent == tmp_path


# ---------------------------------------------------------------------------
# W (watchability).  One 'starting' line BEFORE each solve, on the flushing
# say() path, so a redirected log is not silent for a whole 13.5 h case.
# ---------------------------------------------------------------------------
def test_say_flushes_every_line(monkeypatch):
    events = []

    class Spy(object):
        def write(self, text):
            events.append(("write", text))

        def flush(self):
            events.append(("flush", None))

    monkeypatch.setattr(D.sys, "stdout", Spy())
    D.say("hello")
    assert events == [("write", "hello\n"), ("flush", None)]


def test_starting_line_is_printed_before_the_solve_returns(h, capsys):
    s = h.use_solver(FakeSolver(interrupt_at=1))
    r = h.run("s1")
    out = capsys.readouterr().out
    assert r.system_exit is True and r.code == 130
    key = manifest_keys()[0]
    assert "[s1] 01/30 starting key=%s attempt=1 predicted_wall=" % key in out
    assert " ok key=" not in out            # the solve never returned
    assert len(s.calls) == 1


def test_starting_line_precedes_each_case_result(h, capsys):
    r = h.run("s1", "--max-gb", "0.2")      # 10 solved, 20 gated
    out = capsys.readouterr().out
    assert (r.rc, r.system_exit) == (0, False)
    lines = out.splitlines()
    starts = [i for i, l in enumerate(lines) if " starting key=" in l]
    oks = [i for i, l in enumerate(lines) if " ok key=" in l]
    gated = [i for i, l in enumerate(lines) if " gated key=" in l]
    assert len(starts) == len(oks) == len(h.solver.calls) == 10
    assert len(gated) == 20                 # a gated key is never "starting"
    for n, (si, oi) in enumerate(zip(starts, oks)):
        assert si < oi
        if n:
            assert oks[n - 1] < si
    for line in (lines[i] for i in starts):
        assert line.startswith("[s1] ") and " attempt=1 predicted_wall=" in line


def test_starting_line_carries_the_predicted_wall_of_the_case(h, capsys):
    h.run("s1", "--max-gb", "0.2")
    out = capsys.readouterr().out
    first = [l for l in out.splitlines() if " starting key=" in l][0]
    key = h.solver.keys[0]
    rec = h.case(key)
    idx = manifest_keys().index(key) + 1
    assert first == ("[s1] %02d/30 starting key=%s attempt=1 predicted_wall=%.1f"
                     % (idx, key, rec["predicted_wall_s"]))


def test_every_progress_line_goes_through_the_flushing_say(h, monkeypatch):
    seen = []
    real_say = D.say

    def spy(msg):
        seen.append(str(msg))
        real_say(msg)

    monkeypatch.setattr(D, "say", spy)
    h.run("s1", "--max-gb", "0.2")
    assert len([m for m in seen if " starting key=" in m]) == 10
    assert len([m for m in seen if " ok key=" in m]) == 10
    assert len([m for m in seen if " gated key=" in m]) == 20
