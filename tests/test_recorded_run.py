"""Tests for ``tools/recorded_run.py``: the wrapper that records a solve run.

Every test writes a throwaway repository under ``tmp_path`` (handed to the tool
as ``$SOLVEFS_ROOT``) and shells out to the tool, so nothing here touches the
real ``solves/`` directory.

Why the wrapper refuses to run without git: a manifest is a provenance record,
and without ``HEAD``/``dirty`` there is nothing to trace a number back to.  The
tests therefore pass ``--allow-no-git`` (a temporary tree has no worktree) and
check that exactly one ``NO_GIT_STATE`` warning survives verification -- the
record stays honest about being reconstructed-grade instead of pretending
otherwise.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOL = REPO_ROOT / "tools" / "recorded_run.py"

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from solvefs import load_manifest, verify_manifest  # noqa: E402

SHA256_RE = re.compile(r"[0-9a-f]{64}")

CHILD_SOURCE = """\
import sys
from pathlib import Path

out = Path("out")
out.mkdir(exist_ok=True)
(out / "result.json").write_text('{"f_hz": 15650.17}', encoding="utf-8")
print("step 1/2")
print("RESULT 15650.17")
print("finished")
sys.exit(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
"""


def _repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "solves").mkdir(parents=True)
    return root


def _child(root: Path) -> Path:
    path = root / "child.py"
    path.write_text(CHILD_SOURCE, encoding="utf-8")
    return path


def _spec(root: Path, **overrides: object) -> Path:
    spec = {
        "slug": "demo",
        "family": "eigen2d",
        "question": "Does the demo solve reproduce the declared gate?",
        "gate": {"metric": "f_hz", "target": 15660.0, "tol": 0.02, "kind": "rel"},
        "on_pass": "accept the number",
        "on_fail": "reject the number",
        "outputs": ["out/result.json"],
        "verdict": {
            "regex": r"^RESULT\s+([0-9.]+)",
            "group": 1,
            "direction": "below",
            "threshold": 15660.0,
        },
        "progress": {"regex": r"step\s+(\d+)\s*/\s*(\d+)"},
    }
    spec.update(overrides)
    path = root / "spec.json"
    path.write_text(json.dumps(spec, indent=2), encoding="utf-8")
    return path


def _env(root: Path) -> dict[str, str]:
    return {
        "SOLVEFS_ROOT": str(root),
        "PATH": os.environ.get("PATH") or os.defpath,
        "HOME": str(root),
        "PYTHONUNBUFFERED": "1",
    }


def _run_tool(
    root: Path, spec: Path, command: list[str], *flags: str
) -> "subprocess.CompletedProcess[str]":
    args = [
        sys.executable,
        str(TOOL),
        "--spec",
        str(spec),
        "--allow-no-git",
        *flags,
        "--",
        *command,
    ]
    return subprocess.run(
        args,
        cwd=str(root),
        env=_env(root),
        capture_output=True,
        text=True,
        timeout=180,
    )


def _manifests(root: Path) -> list[Path]:
    return sorted((root / "solves").glob("*/MANIFEST.json"))


def test_happy_path_records_finished_run_with_verdict_and_output(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    spec = _spec(root)
    child = _child(root)

    result = _run_tool(root, spec, [sys.executable, str(child)])
    assert result.returncode == 0, result.stdout + result.stderr

    manifests = _manifests(root)
    assert len(manifests) == 1
    manifest = load_manifest(manifests[0])

    assert manifest["status"] == "finished"
    assert isinstance(manifest["wall_s"], (int, float))
    assert manifest["wall_s"] >= 0

    verdict = manifest["verdict"]
    assert verdict["passed"] is True
    assert float(verdict["measured"]) == pytest.approx(15650.17)

    outputs = manifest["outputs"]
    # The declared glob hit plus the run log, which is always recorded.
    assert len(outputs) == 2
    digests = [
        value
        for entry in outputs
        for value in entry.values()
        if isinstance(value, str) and SHA256_RE.fullmatch(value)
    ]
    assert digests, outputs

    report = verify_manifest(manifests[0])
    findings = list(report["problems"]) + list(report["warnings"])
    codes = [item.split(":", 1)[0].strip() for item in findings]
    # The only complaint allowed is the one this run invites: no git provenance.
    assert codes == ["NO_GIT_STATE"], findings


def test_nonzero_child_marks_the_manifest_failed_and_propagates_the_code(
    tmp_path: Path,
) -> None:
    root = _repo(tmp_path)
    spec = _spec(root)
    child = _child(root)

    result = _run_tool(root, spec, [sys.executable, str(child), "3"])
    assert result.returncode == 3

    manifests = _manifests(root)
    assert len(manifests) == 1
    assert load_manifest(manifests[0])["status"] == "failed"


def test_dry_run_writes_no_manifest_and_no_ledger(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    spec = _spec(root)
    child = _child(root)

    result = _run_tool(root, spec, [sys.executable, str(child)], "--dry-run")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "[dry-run] solve_id" in result.stdout

    assert _manifests(root) == []
    ledger = root / "solves" / "LEDGER.jsonl"
    assert not ledger.exists() or ledger.read_text(encoding="utf-8").strip() == ""
    assert not (root / "out").exists()


def test_run_log_is_recorded_even_without_outputs_or_verdict(
    tmp_path: Path,
) -> None:
    root = _repo(tmp_path)
    spec = _spec(root, outputs=[], verdict=None)
    child = _child(root)

    result = _run_tool(root, spec, [sys.executable, str(child)])
    assert result.returncode == 0, result.stdout + result.stderr

    manifests = _manifests(root)
    assert len(manifests) == 1
    manifest = load_manifest(manifests[0])
    assert manifest["status"] == "finished"
    assert manifest["verdict"]["passed"] is None

    outputs = manifest["outputs"]
    assert len(outputs) == 1
    paths = [
        value
        for entry in outputs
        for value in entry.values()
        if isinstance(value, str) and value.endswith("run.log")
    ]
    assert paths, outputs
    digests = [
        value
        for entry in outputs
        for value in entry.values()
        if isinstance(value, str) and SHA256_RE.fullmatch(value)
    ]
    assert digests, outputs


def test_two_sided_verdict_matches_the_target_in_both_directions(
    tmp_path: Path,
) -> None:
    root = _repo(tmp_path)
    child = _child(root)

    def spec_with(target: float, tol: float) -> Path:
        return _spec(
            root,
            outputs=[],
            verdict={
                "regex": r"^RESULT\s+([0-9.]+)",
                "group": 1,
                "target": target,
                "tol": tol,
            },
        )

    # The child prints RESULT 15650.17: on the target it passes, and the note
    # names the absolute error and the tolerance it was compared against.
    first = _run_tool(root, spec_with(15650.17, 1e-4), [sys.executable, str(child)])
    assert first.returncode == 0, first.stdout + first.stderr
    verdict = load_manifest(_manifests(root)[0])["verdict"]
    assert verdict["passed"] is True
    # Evidence keeps its digits: the note carries twelve significant figures.
    assert verdict["note"].startswith("measured 15650.17 abs(err)")
    assert "tolerance on 15650.17" in verdict["note"]

    # A value BELOW the target fails exactly as one above it does.
    time.sleep(1.05)
    second = _run_tool(
        root, spec_with(15651.0, 1e-4), [sys.executable, str(child)], "--force"
    )
    assert second.returncode == 0, second.stdout + second.stderr
    manifests = _manifests(root)
    assert len(manifests) == 2
    repeat = load_manifest(manifests[1])
    assert repeat["status"] == "finished"
    assert repeat["verdict"]["passed"] is False


def test_verdict_supplying_both_forms_is_refused(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    spec = _spec(
        root,
        verdict={
            "regex": r"^RESULT\s+([0-9.]+)",
            "group": 1,
            "target": 15650.17,
            "tol": 1e-4,
            "threshold": 15660.0,
        },
    )
    child = _child(root)

    result = _run_tool(root, spec, [sys.executable, str(child)])
    assert result.returncode == 2, result.stdout + result.stderr
    assert "BOTH forms" in result.stderr, result.stderr
    assert _manifests(root) == []


def test_second_identical_run_is_skipped(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    spec = _spec(root)
    child = _child(root)

    first = _run_tool(root, spec, [sys.executable, str(child)])
    assert first.returncode == 0, first.stdout + first.stderr
    assert len(_manifests(root)) == 1

    second = _run_tool(root, spec, [sys.executable, str(child)])
    assert second.returncode == 0, second.stdout + second.stderr
    assert "[skip] already recorded:" in second.stdout
    assert len(_manifests(root)) == 1


def test_force_records_an_independent_repeat(tmp_path: Path) -> None:
    """A repeat measurement is the evidence, so it must be recordable."""
    root = _repo(tmp_path)
    spec = _spec(root)
    child = _child(root)

    first = _run_tool(root, spec, [sys.executable, str(child)])
    assert first.returncode == 0, first.stdout + first.stderr
    originals = _manifests(root)
    assert len(originals) == 1
    recorded = hashlib.sha256(originals[0].read_bytes()).hexdigest()

    # Without --force the finished run is still a no-op.
    plain = _run_tool(root, spec, [sys.executable, str(child)])
    assert plain.returncode == 0, plain.stdout + plain.stderr
    assert "[skip] already recorded:" in plain.stdout
    assert _manifests(root) == originals

    # The solve id is second-precision: a repeat must not collide with the first.
    time.sleep(1.05)
    forced = _run_tool(root, spec, [sys.executable, str(child)], "--force")
    assert forced.returncode == 0, forced.stdout + forced.stderr
    assert "[repeat]" in forced.stdout
    assert "recording an independent repeat" in forced.stdout

    manifests = _manifests(root)
    assert len(manifests) == 2
    repeat = load_manifest(manifests[1])
    assert repeat["status"] == "finished"
    assert repeat["supersedes"] == []

    # The older record is untouched by the repeat.
    assert hashlib.sha256(originals[0].read_bytes()).hexdigest() == recorded
