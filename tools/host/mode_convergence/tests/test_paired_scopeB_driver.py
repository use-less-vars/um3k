#!/usr/bin/env python3
"""Tests for the DRIVER ``run_paired_scopeB.py`` (Scope-B paired acquisition).

No real solves, no git binary, no network: every test installs the driver's
own monkeypatch seams (``git_provider``, ``solve_record``, ``OUT_PARENT_REL``)
and runs the REAL ``main()`` against the REAL 30-row manifest, so spec
rebuilding, key/spec_hash/predictor checks and source hashing are exercised
for real.  Nothing outside ``tmp_path`` is written.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

MC_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = MC_DIR.parents[2]
if str(MC_DIR) not in sys.path:
    sys.path.insert(0, str(MC_DIR))

import run_paired_scopeB as D  # noqa: E402  (path insert above)

MANIFEST_PATH = REPO_ROOT / D.MANIFEST_REL
PREREG_PATH = REPO_ROOT / D.PREREG_REL
RULING_PATH = REPO_ROOT / D.RULING_REL
THREAD_ENV = {k: "1" for k in D.THREAD_VARS}
META_KEYS = {
    "schema", "tag", "block", "out_dir", "keys", "manifest", "prereg",
    "ruling", "repo_head", "sources", "source_tree", "env", "max_gb", "gate",
    "started", "ended", "completed", "completed_at", "incarnations",
    "attempts", "records", "failures",
}
HASH_KEYS = {"runner", "driver", "analyser", "solver", "package_digest",
             "compiled_extensions"}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        h.update(fh.read())
    return h.hexdigest()


class FakeGit:
    """git seam: exact-argv fake, records every call."""

    def __init__(self, head="cafe1234", dirty_start="", dirty_end=None):
        self.head = head
        self.dirty_start = dirty_start
        self.dirty_end = dirty_start if dirty_end is None else dirty_end
        self.status_calls = 0
        self.head_calls = 0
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
        raise AssertionError("unexpected git argv: %r" % (args,))


class NoGit(FakeGit):
    def __call__(self, args):
        self.argvs.append(list(args))
        raise D.GitUnavailable("fake: git binary unavailable")


class FakeSolver:
    """Replacement for :func:`run_paired_scopeB.solve_record`."""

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
        self.mp = monkeypatch
        self.git = FakeGit()
        self.solver = FakeSolver()
        monkeypatch.setattr(D, "OUT_PARENT_REL", str(self.out_parent))
        monkeypatch.setattr(D, "git_provider", self.git)
        monkeypatch.setattr(D, "solve_record", self.solver)
        for k, v in THREAD_ENV.items():
            monkeypatch.setenv(k, v)

    def use_git(self, git):
        self.git = git
        self.mp.setattr(D, "git_provider", git)

    def use_solver(self, solver):
        self.solver = solver
        self.mp.setattr(D, "solve_record", solver)
        return solver

    def run(self, block="s1", *extra):
        argv = ["--block", block] + list(extra)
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


@pytest.fixture
def h(tmp_path, monkeypatch):
    return Harness(tmp_path, monkeypatch)


def manifest_keys():
    with open(MANIFEST_PATH, newline="") as fh:
        import csv
        return [r["key"] for r in csv.DictReader(fh)]


# ---------------------------------------------------------------------------
# 1. happy path: full meta.json shape, 30 cases, 30 attempt-1 files
# ---------------------------------------------------------------------------
def test_s1_happy_path_full_shape(h, capsys):
    keys = manifest_keys()
    r = h.run("s1")
    assert (r.rc, r.system_exit) == (0, False)

    meta = h.meta("s1")
    assert set(meta) == META_KEYS
    assert meta["schema"] == D.SCHEMA == "pairedB_meta_v1"
    assert meta["tag"] == D.TAG == "pairedB"
    assert meta["block"] == "s1"
    assert isinstance(meta["out_dir"], str) and meta["out_dir"]
    assert meta["keys"] == keys and len(meta["keys"]) == 30 == D.EXPECTED_ROWS
    assert meta["manifest"] == {"path": D.MANIFEST_REL, "rows": 30,
                                "sha256": sha256_file(MANIFEST_PATH)}
    assert meta["prereg"]["sha256"] == sha256_file(PREREG_PATH)
    assert meta["ruling"]["sha256"] == sha256_file(RULING_PATH)
    assert meta["repo_head"] == "cafe1234"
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
    assert set(st["hashes_start"]) == HASH_KEYS
    assert st["hashes_start"] == st["hashes_end"]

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
    assert h.git.argvs == [["rev-parse", "HEAD"],
                           ["status", "--porcelain", "--untracked-files=no"]] * 1 \
        or h.git.argvs[:2] == [["rev-parse", "HEAD"],
                               ["status", "--porcelain", "--untracked-files=no"]]
    assert h.git.head_calls == 1 and h.git.status_calls == 2
    out = capsys.readouterr().out
    assert out.count(" ok key=") == 30
    assert "MISSING" not in out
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
    meta0 = h.meta("s1")
    h.use_solver(FakeSolver())
    r = h.run("s1")
    assert (r.rc, r.system_exit) == (1, False)
    assert sha256_file(h.meta_path("s1")) == before
    meta = h.meta("s1")
    assert meta == meta0
    assert len(meta["incarnations"]) == 1
    assert h.solver.calls == []
    assert "already completed" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# helpers for the remaining tests
# ---------------------------------------------------------------------------
def manifest_rows():
    import csv
    with open(MANIFEST_PATH, newline="") as fh:
        return list(csv.DictReader(fh))


def run_raw(h, block="s1", *extra):
    """Call main() WITHOUT normalizing: ('rc', n) or ('exc', exception)."""
    try:
        return ("rc", D.main(["--block", block] + list(extra)))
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
    recs1 = {k: dict(v) for k, v in m1["records"].items()}
    atts1 = {k: [dict(a) for a in v] for k, v in m1["attempts"].items()}
    shas1 = {k: sha256_file(h.block_dir("s1") / "cases" / ("%s.json" % k))
             for k in done}

    s2 = h.use_solver(FakeSolver())
    r2 = h.run("s1")
    assert (r2.rc, r2.system_exit) == (0, False)
    m2 = h.meta("s1")
    assert m2["started"] == started1                   # never reset
    assert len(m2["incarnations"]) == 2
    old, new = m2["incarnations"]
    assert old["outcome"] == "interrupted" and old["ended"] is None
    assert {k: v for k, v in old.items() if k != "outcome"} == \
           {k: v for k, v in inc1.items() if k != "outcome"}
    assert new["incarnation"] == 2 and new["outcome"] == "completed"
    assert new["ended"] == m2["ended"] and m2["completed"] is True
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
    assert h.files("cases") == [] and h.files("attempts") == []
    assert "git unavailable" in out


# ---------------------------------------------------------------------------
# 12. dirty tracked tree at block start
# ---------------------------------------------------------------------------
def test_dirty_tracked_tree_at_start_is_fatal(h, capsys):
    h.use_git(FakeGit(dirty_start=" M emfit/mode2d.py\n"))
    r = h.run("s1")
    out = capsys.readouterr().out
    assert (r.rc, r.system_exit) == (1, False)
    assert h.solver.calls == []
    assert h.files("cases") == [] and h.files("attempts") == []
    meta = h.meta("s1")
    st = meta["source_tree"]
    assert st["clean_tracked_start"] is False
    assert st["dirty_paths_start"] == ["emfit/mode2d.py"]
    assert meta["completed"] is False and meta["incarnations"] == []
    assert meta["ended"] is not None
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
    import csv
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


# ---------------------------------------------------------------------------
# 16. the solver source changes between the block start and the first solve
# ---------------------------------------------------------------------------
def test_solver_fingerprint_change_before_solve_aborts(h, capsys):
    seen = []

    def fake_fp(sources):
        seen.append(1)
        return (("sha-1", "pkg-1", "ext-1") if len(seen) == 1
                else ("sha-2", "pkg-1", "ext-1"))

    h.mp.setattr(D, "solver_fingerprint", fake_fp)
    r = h.run("s1")
    out = capsys.readouterr().out
    assert r.system_exit is True and r.code == 1 and r.rc == 1
    assert h.solver.calls == []
    assert len(seen) == 2                              # start + first pre-solve check
    meta = h.meta("s1")
    assert meta["source_tree"]["per_case_recheck_ok"] is False
    assert meta["completed"] is False
    inc = meta["incarnations"][0]
    assert inc["outcome"] == "aborted" and inc["ended"] is not None
    assert meta["ended"] is not None
    assert meta["records"] == {} and meta["attempts"] == {}
    assert h.files("cases") == [] and h.files("attempts") == []
    assert "solver source changed before solve" in out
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
    s2 = h.use_solver(FakeSolver())
    r2 = h.run("s2")
    assert (r2.rc, r2.system_exit) == (0, False)
    m1, m2 = h.meta("s1"), h.meta("s2")
    assert m1["completed"] is True and m2["completed"] is True
    assert m2["block"] == "s2" and m2["tag"] == D.TAG
    assert m2["repo_head"] == "cafe1234" == m1["repo_head"]
    assert m2["manifest"] == m1["manifest"]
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
# extras: CLI parsing, --out override, atomic JSON writer
# ---------------------------------------------------------------------------
def test_parse_args_defaults_and_guards():
    a = D.parse_args(["--block", "s1"])
    assert a.block == "s1" and a.max_gb == 48.0 and a.jobs == 1 and a.out is None
    for argv in (["--block", "s3"], ["--block", "s1", "--jobs", "2"], []):
        with pytest.raises(SystemExit) as exc:
            D.parse_args(argv)
        assert exc.value.code == 2


def test_out_override_redirects_the_block_dir(h, tmp_path):
    custom = tmp_path / "custom_block"
    r = h.run("s1", "--out", str(custom))
    assert (r.rc, r.system_exit) == (0, False)
    with open(custom / "meta.json") as fh:
        meta = json.load(fh)
    assert meta["block"] == "s1" and meta["completed"] is True
    assert len(meta["records"]) == 30
    assert not (h.out_parent / "s1").exists()
    assert sorted(p.name for p in (custom / "cases").iterdir()) == sorted(
        "%s.json" % k for k in manifest_keys())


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
