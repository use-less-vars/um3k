"""Tests for ``solvefs``: the recorder, the ledger, verify, and the CLI.

Every test runs against a temporary repository root (``$SOLVEFS_ROOT``) and a
stubbed ``solvefs.fingerprint._git``, so nothing here reads or writes the real
``solves/`` directory and nothing shells out to git.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from solvefs import (
    ManifestError,
    SolveRecorder,
    iter_ledger,
    load_manifest,
    verify_manifest,
)
from solvefs import fingerprint, recorder as recorder_mod, retro
from solvefs.schema import CODE_FIELDS, HOST_FIELDS

REPO_ROOT = Path(__file__).resolve().parent.parent
CLI = REPO_ROOT / "tools" / "solves.py"

GATE = {"metric": "nz", "target": 20, "tol": 0, "kind": "exact"}


# --------------------------------------------------------------------------- #
# fixtures
# --------------------------------------------------------------------------- #


@pytest.fixture()
def root(tmp_path, monkeypatch):
    """A throwaway repository root, selected through the documented env var."""
    monkeypatch.setenv(recorder_mod.ENV_ROOT, str(tmp_path))
    return tmp_path


@pytest.fixture(autouse=True)
def fake_git(monkeypatch):
    """Replace git with a fixed dirty tree: no subprocess, deterministic output."""

    def _git(repo_root, *args):
        replies = {
            ("rev-parse", "HEAD"): b"a" * 40 + b"\n",
            ("rev-parse", "--abbrev-ref", "HEAD"): b"main\n",
            ("status", "--porcelain"): b" M solvefs/recorder.py\n?? solves/x.jsonl\n",
            ("diff",): b"diff --git a/solvefs/recorder.py b/solvefs/recorder.py\n",
            ("diff", "--cached"): b"",
        }
        return replies.get(args, b"")

    monkeypatch.setattr(fingerprint, "_git", _git)
    return _git


def _recorder(**overrides) -> SolveRecorder:
    kwargs = dict(
        family="bench",
        question="does the recorder file one solve",
        gate=dict(GATE),
        on_pass="accept the recorder and use it everywhere",
        on_fail="fix the recorder before it is used again",
        entrypoint="tools/solves.py",
        slug="run",
    )
    kwargs.update(overrides)
    return SolveRecorder(**kwargs)


def _manifest_of(root: Path, solve_id: str) -> dict:
    return load_manifest(recorder_mod.manifest_path(solve_id, root))


# --------------------------------------------------------------------------- #
# R1/R2: the recorder refuses to start without a declared intent
# --------------------------------------------------------------------------- #


def test_blank_question_is_refused(root):
    with pytest.raises(ManifestError) as excinfo:
        _recorder(question="   ")
    assert "question" in str(excinfo.value)
    assert not recorder_mod.solves_dir(root).exists()


def test_missing_gate_is_refused(root):
    with pytest.raises(ManifestError):
        _recorder(gate=None)
    with pytest.raises(ManifestError):
        _recorder(gate={"metric": "nz", "target": 20, "tol": 0, "kind": "fuzzy"})


def test_blank_decision_branch_is_refused(root):
    with pytest.raises(ManifestError):
        _recorder(on_pass="")
    with pytest.raises(ManifestError):
        _recorder(on_fail="\n\t ")


def test_unknown_family_is_refused(root):
    with pytest.raises(ManifestError):
        _recorder(family="magic")


def test_existing_manifest_is_never_overwritten(root):
    first = _recorder()
    first.path.parent.mkdir(parents=True)
    first.path.write_text("{}", encoding="utf-8")
    with pytest.raises(ManifestError) as excinfo:
        _recorder()
    assert "already exists" in str(excinfo.value)
    assert first.path.read_text(encoding="utf-8") == "{}"


# --------------------------------------------------------------------------- #
# the happy path: one manifest, two ledger lines
# --------------------------------------------------------------------------- #


def test_clean_run_writes_finished_manifest_and_two_ledger_lines(root):
    payload = b"nz=20\n"
    (root / "report.txt").write_bytes(payload)

    with _recorder(config={"n_free": 4616}) as rec:
        solve_id = rec.solve_id
        rec.add_output("report.txt")
        rec.set_verdict(passed=True, measured=20.0, note="gate met")

    manifest = _manifest_of(root, solve_id)
    assert manifest["schema"] == "solve-manifest/1"
    assert manifest["status"] == "finished"
    assert manifest["finished_utc"] is not None
    assert isinstance(manifest["wall_s"], (int, float))
    assert manifest["intent"]["question"] == "does the recorder file one solve"
    assert manifest["intent"]["pre_declared_gate"] == GATE
    assert manifest["config"] == {"n_free": 4616}
    assert manifest["verdict"]["passed"] is True
    assert manifest["outputs"] == [
        {
            "path": "report.txt",
            "bytes": len(payload),
            "sha256": hashlib.sha256(payload).hexdigest(),
        }
    ]
    assert manifest["code"]["git_head"] == "a" * 40
    assert manifest["code"]["git_branch"] == "main"
    assert manifest["code"]["dirty"] is True
    assert manifest["code"]["dirty_files"] == ["solvefs/recorder.py", "solves/x.jsonl"]
    assert manifest["code"]["entrypoint"] == "tools/solves.py"

    ledger = iter_ledger(root)
    assert [entry["event"] for entry in ledger] == ["start", "finish"]
    assert [entry["status"] for entry in ledger] == ["running", "finished"]
    assert all(entry["solve_id"] == solve_id for entry in ledger)
    written = recorder_mod.manifest_path(solve_id, root).read_bytes()
    assert ledger[-1]["manifest_sha256"] == hashlib.sha256(written).hexdigest()


def test_solve_id_shape(root):
    with _recorder() as rec:
        solve_id = rec.solve_id
    assert re.fullmatch(r"\d{8}T\d{6}Z-bench-run", solve_id), solve_id


def test_exception_marks_the_solve_failed_and_reraises(root):
    with pytest.raises(RuntimeError):
        with _recorder() as rec:
            failed_id = rec.solve_id
            raise RuntimeError("solver diverged")

    manifest = _manifest_of(root, failed_id)
    assert manifest["status"] == "failed"
    assert "RuntimeError: solver diverged" in manifest["verdict"]["note"]
    assert [entry["event"] for entry in iter_ledger(root)] == ["start", "fail"]
    assert iter_ledger(root)[-1]["status"] == "failed"


def test_missing_output_file_is_refused(root):
    with _recorder() as rec:
        with pytest.raises(ManifestError):
            rec.add_output("does-not-exist.bin")


def test_amend_gate_keeps_the_original_and_appends_history(root):
    first = {"metric": "nz", "target": 24, "tol": 0, "kind": "exact"}
    second = {"metric": "nz", "target": 28, "tol": 0, "kind": "exact"}
    with _recorder() as rec:
        solve_id = rec.solve_id
        entry = rec.amend_gate(first, reason="mesh grew, nz target raised")
        assert entry["gate"] == first
        rec.amend_gate(second, reason="mesh grew again")
        with pytest.raises(ManifestError):
            rec.amend_gate(first, reason="   ")

    manifest = _manifest_of(root, solve_id)
    # R2: what was declared before the measurement survives, verbatim.
    assert manifest["intent"]["pre_declared_gate"] == GATE
    assert manifest["intent"]["gate_declared_utc"] == manifest["created_utc"]
    assert [item["gate"] for item in manifest["amended_gate"]] == [first, second]
    assert [item["reason"] for item in manifest["amended_gate"]] == [
        "mesh grew, nz target raised",
        "mesh grew again",
    ]
    assert all(item["declared_utc"].endswith("Z") for item in manifest["amended_gate"])


def test_amend_gate_after_close_is_refused(root):
    with _recorder() as rec:
        solve_id = rec.solve_id
    with pytest.raises(ManifestError) as excinfo:
        rec.amend_gate({"metric": "nz", "target": 24, "tol": 0, "kind": "exact"},
                       reason="after the fact")
    assert "retcon" in str(excinfo.value)
    assert _manifest_of(root, solve_id)["amended_gate"] is None


# --------------------------------------------------------------------------- #
# degradation: no git, missing modules
# --------------------------------------------------------------------------- #


def test_code_state_degrades_without_git(root, monkeypatch):
    monkeypatch.setattr(fingerprint, "_git", lambda *a, **k: None)
    with _recorder() as rec:
        solve_id = rec.solve_id

    code = _manifest_of(root, solve_id)["code"]
    assert code["git_head"] is None
    assert code["git_branch"] is None
    assert code["dirty"] is None
    assert code["dirty_files"] == []
    assert isinstance(code["dirty_fingerprint"], str) and code["dirty_fingerprint"]
    assert "git unavailable" in code["note"]


def test_verify_reports_a_solve_recorded_without_git_state(root, monkeypatch):
    monkeypatch.setattr(fingerprint, "_git", lambda *a, **k: None)
    with _recorder() as rec:
        solve_id = rec.solve_id

    report = verify_manifest(recorder_mod.manifest_path(solve_id, root))
    assert report["ok"] is False
    assert [problem.split(":", 1)[0] for problem in report["problems"]] == [
        "NO_GIT_STATE"
    ]
    assert "cannot say which code ran" in report["problems"][0]


def test_module_is_hashed_then_reported_missing(root):
    (root / "solver.py").write_text("x = 1\n", encoding="utf-8")
    with _recorder(modules=["solver.py"]) as rec:
        solve_id = rec.solve_id
    path = recorder_mod.manifest_path(solve_id, root)

    manifest = load_manifest(path)
    digest = hashlib.sha256(b"x = 1\n").hexdigest()
    assert manifest["code"]["imported_module_sha256"] == {"solver.py": digest}
    assert verify_manifest(path) == {"ok": True, "problems": [], "warnings": []}

    (root / "solver.py").unlink()
    report = verify_manifest(path)
    assert report["ok"] is False
    assert any(
        problem.startswith("MODULE_MISSING: solver.py")
        for problem in report["problems"]
    )


# --------------------------------------------------------------------------- #
# verification
# --------------------------------------------------------------------------- #


def test_tampered_output_reports_drift(root):
    (root / "report.txt").write_bytes(b"nz=20\n")
    with _recorder() as rec:
        solve_id = rec.solve_id
        rec.add_output("report.txt")
    path = recorder_mod.manifest_path(solve_id, root)

    (root / "report.txt").write_bytes(b"nz=210\n")  # different bytes AND length
    codes = {problem.split(":", 1)[0] for problem in verify_manifest(path)["problems"]}
    assert {"HASH_DRIFT", "BYTES_DRIFT"} <= codes

    (root / "report.txt").unlink()
    codes = {problem.split(":", 1)[0] for problem in verify_manifest(path)["problems"]}
    assert codes == {"MISSING"}


def test_verify_reports_a_malformed_manifest_instead_of_raising(root):
    path = recorder_mod.manifest_path("20261127T000000Z-bench-run", root)
    path.parent.mkdir(parents=True)
    path.write_text("{}", encoding="utf-8")
    report = verify_manifest(path)
    assert report["ok"] is False
    assert report["problems"][0].startswith("MANIFEST_INVALID")

    with pytest.raises(ManifestError):
        load_manifest(recorder_mod.manifest_path("no-such-solve", root))


def test_load_manifest_accepts_a_path_or_an_id(root):
    with _recorder() as rec:
        solve_id = rec.solve_id
    path = recorder_mod.manifest_path(solve_id, root)
    assert load_manifest(path) == load_manifest(solve_id)


# --------------------------------------------------------------------------- #
# retro (signature only) and the CLI
# --------------------------------------------------------------------------- #


def test_retro_all_exists_and_reconstructs_nothing_without_logs(root):
    assert callable(retro.retro_all)
    # The historical log tree it walks; an empty one is a legitimate inventory,
    # not an error: nothing to reconstruct, so nothing is written.
    (root / "temp" / "sheet-large").mkdir(parents=True)
    assert retro.retro_all(root) == []


LEGACY_ID = "box3d__legacy-run"


def _legacy_manifest(root: Path) -> Path:
    """A reconstruction, hand-written the way retro mode writes one."""
    legacy_dir = recorder_mod.solves_dir(root) / retro.LEGACY_DIRNAME
    legacy_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "schema": "solve-manifest/1",
        "solve_id": LEGACY_ID,
        "trust": "reconstructed",
        "status": "finished",
        "created_utc": None,
        "finished_utc": "2024-05-01T00:00:00Z",
        "wall_s": None,
        "host": {name: None for name in HOST_FIELDS},
        "intent": {
            "question": "what does the legacy box study produce",
            "family": "box3d",
            "pre_declared_gate": None,
            "on_pass": None,
            "on_fail": None,
        },
        "code": {name: None for name in CODE_FIELDS},
        "config": {},
        "outputs": [],
        "verdict": {
            "passed": None,
            "measured": None,
            "note": "log ended without an outcome line",
        },
        "supersedes": None,
        "superseded_by": None,
        "duplicates": [],
        "notes": ["parsed from an existing log; nothing here was recorded"],
        "provenance": {
            "solve_id": "filename",
            "status": "log",
            "finished_utc": "mtime",
            "code.git_head": "absent",
            "code.dirty": "absent",
        },
    }
    path = legacy_dir / f"{LEGACY_ID}.json"
    path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return path


def _cli(root: Path, *args: str) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env[recorder_mod.ENV_ROOT] = str(root)
    return subprocess.run(
        [sys.executable, str(CLI), *args],
        capture_output=True,
        text=True,
        env=env,
        cwd=str(root),
    )


def test_cli_list_show_verify_and_retro(root):
    _legacy_manifest(root)
    # retro walks the historical log tree; an empty one still writes an INDEX.md.
    (root / "temp" / "sheet-large").mkdir(parents=True)

    (root / "report.txt").write_bytes(b"nz=20\n")
    with _recorder() as rec:
        solve_id = rec.solve_id
        rec.add_output("report.txt")
        rec.set_verdict(passed=True, measured=20.0)

    listed = _cli(root, "list")
    assert listed.returncode == 0, listed.stderr
    assert solve_id in listed.stdout
    assert "bench" in listed.stdout
    assert "recorded" in listed.stdout
    # The legacy record is listed too, and labelled as such rather than merged.
    assert LEGACY_ID in listed.stdout
    assert "reconstructed" in listed.stdout

    shown = _cli(root, "show", solve_id)
    assert shown.returncode == 0, shown.stderr
    assert json.loads(shown.stdout)["solve_id"] == solve_id

    legacy_shown = _cli(root, "show", LEGACY_ID)
    assert legacy_shown.returncode == 0, legacy_shown.stderr
    assert json.loads(legacy_shown.stdout)["trust"] == "reconstructed"

    # A reconstruction has no code state: NO_GIT_STATE is a warning, so exit 0.
    ok = _cli(root, "verify", "--all")
    assert ok.returncode == 0, ok.stdout + ok.stderr
    assert "2 manifest(s), 0 error(s), 1 warning(s)" in ok.stdout
    assert "WARNING" in ok.stdout
    assert "NO_GIT_STATE" in ok.stdout

    recorded = _cli(root, "verify", "--recorded")
    assert recorded.returncode == 0, recorded.stdout + recorded.stderr
    assert "1 manifest(s), 0 error(s), 0 warning(s)" in recorded.stdout

    legacy_only = _cli(root, "verify", "--legacy")
    assert legacy_only.returncode == 0, legacy_only.stdout + legacy_only.stderr
    assert "NO_GIT_STATE" in legacy_only.stdout
    assert "1 warning(s)" in legacy_only.stdout

    (root / "report.txt").write_bytes(b"nz=21\n")
    bad = _cli(root, "verify", solve_id)
    assert bad.returncode == 1, bad.stdout + bad.stderr
    assert bad.stdout.startswith("ERROR ")
    assert "HASH_DRIFT" in bad.stdout
    assert "1 error(s)" in bad.stdout

    missing = _cli(root, "show", "no-such-solve")
    assert missing.returncode == 1

    called = _cli(root, "retro")
    assert called.returncode == 0, called.stdout + called.stderr
    assert "reconstructed 0 legacy manifest(s)" in called.stdout
    assert "INDEX.md" in called.stdout
    assert (recorder_mod.solves_dir(root) / retro.LEGACY_DIRNAME / "INDEX.md").is_file()
