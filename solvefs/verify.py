"""Verification: does the manifest still describe what is on disk?

Never raises for a bad manifest — a verifier that throws on the thing it is
verifying is useless when the file is the only remaining evidence.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from . import schema
from .fingerprint import MISSING
from .recorder import manifest_path

STALE_AFTER = timedelta(hours=24)


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _parse_utc(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=timezone.utc
        )
    except ValueError:
        return None


def _invalid(problem: str) -> dict:
    return {"ok": False, "problems": [problem], "warnings": []}


def verify_manifest(path: str | Path) -> dict:
    """Re-hash a manifest's outputs and modules.

    Returns ``{"ok": bool, "problems": [str, ...], "warnings": [str, ...]}``.
    ``ok`` is true when ``problems`` is empty; a warning never fails a manifest.
    Problem codes:
    ``MANIFEST_INVALID``, ``MISSING``, ``HASH_DRIFT``, ``BYTES_DRIFT``,
    ``MODULE_MISSING``, ``MODULE_DRIFT``, ``MODULE_APPEARED``, ``NO_GIT_STATE``,
    ``STALE``.

    ``ARTIFACT_ABSENT`` is the second warning-level code: a reconstruction whose
    log printed an artefact that is no longer on disk keeps the logged bytes and
    says so (``existence: "not_present"``); the bytes are gone, the record is
    not wrong, so it is a warning. For a recorded manifest a missing output is
    still a ``MISSING`` problem.

    ``NO_GIT_STATE`` is the other warning-level code: it is not a drift, it is the
    absence of the field that says which code ran (``git_head``/``dirty`` null,
    i.e. the solve was recorded where git was unavailable). For a recorded
    manifest it is still counted in ``problems`` so that a clean report means a
    recorded code state, not merely an intact one. For a reconstructed manifest
    (``trust == "reconstructed"``, spec §5) the absence is expected -- nothing
    can identify the code after the fact -- so it is reported as a warning;
    verifying a reconstruction never promotes it to recorded-grade evidence.
    """
    problems: list[str] = []
    warnings: list[str] = []

    candidate = Path(path)
    if not candidate.is_file():
        if candidate.suffix == ".json":
            return _invalid(f"MANIFEST_INVALID: no manifest at {candidate}")
        candidate = manifest_path(str(path))
    if not candidate.is_file():
        return {"ok": False, "problems": [f"MANIFEST_INVALID: no manifest at {candidate}"]}

    try:
        manifest = json.loads(candidate.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return _invalid(f"MANIFEST_INVALID: {exc}")

    try:
        schema.validate(manifest)
    except schema.ManifestError as exc:
        return {"ok": False, "problems": [f"MANIFEST_INVALID: {exc}"]}

    # ``solves/<solve_id>/MANIFEST.json`` -> repository root.
    root = candidate.parent.parent.parent

    for entry in manifest["outputs"]:
        target = Path(entry["path"])
        if not target.is_absolute():
            target = root / target
        if not target.is_file():
            if (
                manifest.get("trust") == "reconstructed"
                and entry.get("existence") == "not_present"
            ):
                warnings.append(
                    f"ARTIFACT_ABSENT: {entry['path']} ({entry['bytes']} B as logged) "
                    "is not on disk, so its sha256 cannot be re-derived; the "
                    "reconstruction reports the logged bytes of a deleted artefact"
                )
                continue
            problems.append(f"MISSING: {entry['path']}")
            continue
        # A reconstruction records only what its log printed, so bytes/sha256
        # may be null; there is then nothing to drift from.
        if entry["bytes"] is not None and target.stat().st_size != entry["bytes"]:
            problems.append(
                f"BYTES_DRIFT: {entry['path']} recorded {entry['bytes']} B, "
                f"on disk {target.stat().st_size} B"
            )
        if entry["sha256"] is None:
            continue
        actual = _sha256_file(target)
        if actual != entry["sha256"]:
            problems.append(
                f"HASH_DRIFT: {entry['path']} recorded {entry['sha256'][:12]}, "
                f"on disk {actual[:12]}"
            )

    modules = manifest["code"]["imported_module_sha256"] or {}
    for module, recorded in sorted(modules.items()):
        target = Path(module)
        if not target.is_absolute():
            target = root / target
        if not target.is_file():
            if recorded != MISSING:
                problems.append(f"MODULE_MISSING: {module}")
            continue
        if recorded == MISSING:
            problems.append(f"MODULE_APPEARED: {module} was MISSING at run time")
            continue
        actual = _sha256_file(target)
        if actual != recorded:
            problems.append(
                f"MODULE_DRIFT: {module} recorded {recorded[:12]}, on disk {actual[:12]}"
            )

    code = manifest["code"]
    if code.get("git_head") is None or code.get("dirty") is None:
        message = (
            "NO_GIT_STATE: code.git_head/code.dirty are null, so this manifest cannot "
            "say which code ran; its code state is reconstructed-grade, not recorded"
        )
        if manifest.get("trust") == "reconstructed":
            warnings.append(
                message + " -- expected for a reconstruction (RECONSTRUCTED trust), "
                "re-record the solve on the host to get a recorded one"
            )
        else:
            problems.append(message + "; re-record the solve on the host")

    if manifest["status"] == "running":
        stamp = _parse_utc(manifest["finished_utc"] or manifest["created_utc"])
        if stamp is not None and datetime.now(timezone.utc) - stamp > STALE_AFTER:
            problems.append(
                f"STALE: status is running but the last write was {stamp.isoformat()}"
            )

    return {"ok": not problems, "problems": problems, "warnings": warnings}
