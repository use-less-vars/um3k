"""The recorder: one context manager, one manifest, two ledger lines.

Recorded runs get a ``solve-manifest/1`` document (§3 of the design) and an
append-only ledger entry. The recorder refuses to start without a declared
intent, a pre-declared gate and both decision branches (R1, R2), and it refuses
to overwrite an existing manifest (R6).
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import time
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path
from typing import Any, Iterable, Mapping

from . import fingerprint, schema
from .schema import ManifestError

ENV_ROOT = "SOLVEFS_ROOT"
ENV_MODULES = "SOLVEFS_MODULES"

LEDGER_NAME = "LEDGER.jsonl"
MANIFEST_NAME = "MANIFEST.json"


def repo_root(explicit: str | Path | None = None) -> Path:
    """Resolve the repository root: explicit argument, ``$SOLVEFS_ROOT``, or cwd."""
    if explicit is not None:
        return Path(explicit).resolve()
    env = os.environ.get(ENV_ROOT)
    return Path(env).resolve() if env else Path.cwd().resolve()


def solves_dir(root: str | Path | None = None) -> Path:
    return repo_root(root) / "solves"


def manifest_path(solve_id: str, root: str | Path | None = None) -> Path:
    return solves_dir(root) / solve_id / MANIFEST_NAME


def ledger_path(root: str | Path | None = None) -> Path:
    return solves_dir(root) / LEDGER_NAME


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _write_json(path: Path, payload: Mapping[str, Any]) -> bytes:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    data = text.encode("utf-8")
    path.write_bytes(data)
    return data


def _append_ledger(root: Path, entry: Mapping[str, Any]) -> None:
    path = ledger_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(entry, sort_keys=True, ensure_ascii=False) + "\n"
    with path.open("a", encoding="utf-8") as handle:
        handle.write(line)


def _package_version(name: str) -> str | None:
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return None
    except Exception:  # pragma: no cover - defensive: metadata can raise on odd installs
        return None


def _host_block() -> dict:
    threads: int | None = None
    for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
        raw = os.environ.get(key)
        if raw and raw.strip().isdigit():
            threads = int(raw.strip())
            break
    try:
        user = os.environ.get("USER") or os.environ.get("USERNAME") or os.getlogin()
    except OSError:  # pragma: no cover - no controlling terminal
        user = os.environ.get("USER")
    return {
        "hostname": platform.node(),
        "user": user,
        "python": platform.python_version(),
        "numpy": _package_version("numpy"),
        "scipy": _package_version("scipy"),
        "blas_threads": threads,
        "nproc": os.cpu_count(),
    }


def _relative_to_root(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root).as_posix()
    except ValueError:
        return path.resolve().as_posix()


class SolveRecorder:
    """Context manager that files one solve.

    ``with SolveRecorder(...) as rec:`` writes a ``running`` manifest and a
    ``start`` ledger line on entry, and on a clean exit rewrites the manifest as
    ``finished`` and appends a ``finish`` line. On an exception it writes
    ``failed``, appends ``fail`` and re-raises.
    """

    def __init__(
        self,
        *,
        family: str,
        question: str,
        gate: Mapping[str, Any],
        on_pass: str,
        on_fail: str,
        entrypoint: str,
        config: Mapping[str, Any] | None = None,
        argv: Iterable[str] | None = None,
        slug: str = "run",
        modules: Iterable[str] | None = None,
        root: str | Path | None = None,
    ) -> None:
        if family not in schema.FAMILIES:
            raise ManifestError(
                f"family {family!r} not in {', '.join(schema.FAMILIES)}"
            )
        if not isinstance(question, str) or not question.strip():
            raise ManifestError("intent.question must be a non-empty string (R1)")
        if gate is None:
            raise ManifestError("intent.pre_declared_gate is required (R2)")
        schema.validate_gate(gate)
        if not isinstance(on_pass, str) or not on_pass.strip():
            raise ManifestError("intent.on_pass must be a non-empty string (R2)")
        if not isinstance(on_fail, str) or not on_fail.strip():
            raise ManifestError("intent.on_fail must be a non-empty string (R2)")

        self.root = repo_root(root)
        self.family = family
        self.question = question
        self.gate = dict(gate)
        self.on_pass = on_pass
        self.on_fail = on_fail
        self.entrypoint = entrypoint
        self.config = dict(config or {})
        self.argv = [str(a) for a in (argv if argv is not None else [])]
        self.slug = slug

        if modules is not None:
            self.modules = list(modules)
        else:
            env_modules = os.environ.get(ENV_MODULES, "")
            self.modules = [m.strip() for m in env_modules.split(os.pathsep) if m.strip()]

        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        self.solve_id = f"{stamp}-{family}-{slug}"
        self.path = manifest_path(self.solve_id, self.root)
        if self.path.exists():
            raise ManifestError(
                f"manifest already exists for {self.solve_id}: {self.path} (R6)"
            )

        self.manifest: dict = {}
        self._started_monotonic: float = 0.0

    # -- recording ---------------------------------------------------------

    def add_output(self, path: str | Path) -> dict:
        """Hash one output file now and record it (R4). Returns the entry."""
        target = Path(path)
        if not target.is_absolute():
            target = self.root / target
        if not target.is_file():
            raise ManifestError(f"output does not exist: {target}")
        entry = {
            "path": _relative_to_root(target, self.root),
            "bytes": target.stat().st_size,
            "sha256": sha256_file(target),
        }
        self.manifest["outputs"].append(entry)
        return entry

    def set_verdict(
        self,
        *,
        passed: bool | None,
        measured: float | None,
        note: str = "",
    ) -> None:
        if passed is not None and not isinstance(passed, bool):
            raise ManifestError("verdict.passed must be a bool or null")
        if measured is not None and not isinstance(measured, (int, float)):
            raise ManifestError("verdict.measured must be a number or null")
        self.manifest["verdict"] = {
            "passed": passed,
            "measured": measured,
            "note": note or "",
        }

    def amend_gate(self, new_gate: Mapping[str, Any], reason: str) -> dict:
        """Append one amendment; ``intent.pre_declared_gate`` is never touched (R2).

        The original gate stays where it was declared, so a reader can always see
        what was declared before the measurement existed. Each amendment is a
        ``{"gate", "reason", "declared_utc"}`` entry appended to
        ``amended_gate``, which is a list in call order -- a single amendment is a
        one-element list, so readers only ever handle one shape.

        Refused once the manifest is finalised (``status`` is no longer
        ``running``): a gate changed after the run is a retcon, not an amendment.
        """
        if not isinstance(reason, str) or not reason.strip():
            raise ManifestError("amended_gate.reason must be a non-empty string (R2)")
        status = self.manifest.get("status")
        if status != "running":
            raise ManifestError(
                f"amend_gate refused: manifest status is {status!r}, not 'running'; "
                "a gate amended after the run is a retcon (R2)"
            )
        schema.validate_gate(new_gate, "amended_gate.gate")
        entry = {
            "gate": dict(new_gate),
            "reason": reason,
            "declared_utc": utc_now(),
        }
        history = self.manifest.get("amended_gate")
        if history is None:
            history = []
            self.manifest["amended_gate"] = history
        history.append(entry)
        return entry

    # -- context manager ---------------------------------------------------

    def __enter__(self) -> "SolveRecorder":
        code = fingerprint.code_state(self.root, self.modules)
        code["entrypoint"] = self.entrypoint
        code["argv"] = list(self.argv)

        created = utc_now()
        self.manifest = {
            "schema": schema.SCHEMA,
            "solve_id": self.solve_id,
            "status": "running",
            "created_utc": created,
            "finished_utc": None,
            "wall_s": None,
            "host": _host_block(),
            "intent": {
                "question": self.question,
                "family": self.family,
                "pre_declared_gate": dict(self.gate),
                "gate_declared_utc": created,
                "on_pass": self.on_pass,
                "on_fail": self.on_fail,
            },
            "code": code,
            "config": dict(self.config),
            "outputs": [],
            "verdict": {"passed": None, "measured": None, "note": ""},
            "supersedes": [],
            "superseded_by": [],
            "duplicates": [],
            "amended_gate": None,
        }
        schema.validate(self.manifest)
        data = _write_json(self.path, self.manifest)
        _append_ledger(
            self.root,
            {
                "solve_id": self.solve_id,
                "utc": self.manifest["created_utc"],
                "event": "start",
                "status": "running",
                "manifest_sha256": hashlib.sha256(data).hexdigest(),
            },
        )
        self._started_monotonic = time.monotonic()
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        wall = round(time.monotonic() - self._started_monotonic, 3)
        self.manifest["wall_s"] = wall
        self.manifest["finished_utc"] = utc_now()
        if exc_type is None:
            self.manifest["status"] = "finished"
            event = "finish"
        else:
            self.manifest["status"] = "failed"
            event = "fail"
            note = f"{exc_type.__name__}: {exc}"
            if self.manifest["verdict"]["note"]:
                self.manifest["verdict"]["note"] += " | " + note
            else:
                self.manifest["verdict"]["note"] = note
        schema.validate(self.manifest)
        data = _write_json(self.path, self.manifest)
        _append_ledger(
            self.root,
            {
                "solve_id": self.solve_id,
                "utc": self.manifest["finished_utc"],
                "event": event,
                "status": self.manifest["status"],
                "manifest_sha256": hashlib.sha256(data).hexdigest(),
            },
        )
        return False  # an exception is re-raised, never swallowed


def load_manifest(path_or_id: str | Path, root: str | Path | None = None) -> dict:
    """Load and validate one manifest, by file path or by ``solve_id``."""
    candidate = Path(path_or_id)
    if candidate.suffix == ".json" or candidate.is_file():
        path = candidate
    else:
        path = manifest_path(str(path_or_id), root)
    if not path.is_file():
        raise ManifestError(f"no manifest at {path}")
    payload = json.loads(path.read_text(encoding="utf-8"))
    return schema.validate(payload)


def iter_ledger(root: str | Path | None = None) -> list[dict]:
    """Return the ledger entries in file order. Empty when no ledger exists yet."""
    path = ledger_path(root)
    if not path.is_file():
        return []
    entries: list[dict] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        raw = raw.strip()
        if not raw:
            continue
        try:
            entries.append(json.loads(raw))
        except json.JSONDecodeError:
            continue
    return entries
