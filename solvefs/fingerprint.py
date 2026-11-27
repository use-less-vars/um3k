"""Code-state fingerprinting: git identity plus a hash of the code that ran.

The audit (``docs/design/solve_provenance.md`` §1.2) showed that a commit hash
alone does not identify the code that produced a run, because the runs carry
fields that exist only as uncommitted hunks. R3 therefore pairs ``git_head``
with ``dirty_fingerprint``: the sha256 of a deterministic byte stream covering
the diffs and the on-disk hashes of every module the solver imports.

This module degrades rather than raises when git is absent: workers run in
containers that frequently have no git binary, and a recorder that refuses to
run there would simply not be used.
"""

from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path
from typing import Iterable

MISSING = "MISSING"

_GIT_NOT_AVAILABLE = "git unavailable: no git binary or not a repository; git_head/dirty recorded as null"


def _git(repo_root: Path, *args: str) -> bytes | None:
    """Run one git command. Returns stdout on success, ``None`` on any failure."""
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(repo_root),
            capture_output=True,
            check=False,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _porcelain_paths(status_bytes: bytes) -> list[str]:
    paths: list[str] = []
    for raw in status_bytes.decode("utf-8", "replace").splitlines():
        if len(raw) < 4:
            continue
        entry = raw[3:].strip()
        if " -> " in entry:  # rename/copy: the destination is the live path
            entry = entry.split(" -> ", 1)[1]
        paths.append(entry.strip('"'))
    return sorted(paths)


def code_state(repo_root: str | Path, modules: Iterable[str] = ()) -> dict:
    """Return the ``code`` block of a manifest.

    Keys: ``git_head``, ``git_branch``, ``dirty``, ``dirty_fingerprint``,
    ``dirty_files``, ``imported_module_sha256`` — plus ``note`` when git could
    not be interrogated. Never raises for a missing git, a missing module or a
    repository-less directory.
    """
    root = Path(repo_root)

    head_bytes = _git(root, "rev-parse", "HEAD")
    branch_bytes = _git(root, "rev-parse", "--abbrev-ref", "HEAD")
    status_bytes = _git(root, "status", "--porcelain")
    diff_bytes = _git(root, "diff")
    cached_bytes = _git(root, "diff", "--cached")

    git_available = head_bytes is not None

    if git_available:
        git_head: str | None = head_bytes.decode("utf-8", "replace").strip()
        git_branch: str | None = (
            branch_bytes.decode("utf-8", "replace").strip()
            if branch_bytes is not None
            else None
        )
        dirty: bool | None = (
            bool(status_bytes.strip()) if status_bytes is not None else None
        )
        dirty_files = _porcelain_paths(status_bytes) if status_bytes else []
    else:
        git_head = None
        git_branch = None
        dirty = None
        dirty_files = []

    module_hashes: dict[str, str] = {}
    for module in modules:
        path = Path(module)
        if not path.is_absolute():
            path = root / path
        try:
            module_hashes[str(module)] = _sha256_file(path)
        except OSError:
            module_hashes[str(module)] = MISSING

    # R3, byte for byte: `git diff`, newline, `git diff --cached`, newline, then
    # one "<sha256>  <path>\n" line per module in sorted path order. An untracked
    # module therefore moves the fingerprint through its own hash.
    digest = hashlib.sha256()
    digest.update(diff_bytes or b"")
    digest.update(b"\n")
    digest.update(cached_bytes or b"")
    digest.update(b"\n")
    for name in sorted(module_hashes):
        digest.update(f"{module_hashes[name]}  {name}\n".encode("utf-8"))

    state = {
        "git_head": git_head,
        "git_branch": git_branch,
        "dirty": dirty,
        "dirty_fingerprint": digest.hexdigest(),
        "dirty_files": dirty_files,
        "imported_module_sha256": module_hashes,
    }
    if not git_available:
        state["note"] = _GIT_NOT_AVAILABLE
    return state
