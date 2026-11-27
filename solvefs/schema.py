"""Schema constants and validation for the ``solve-manifest/1`` record.

Pure module: constants plus one validating function. No I/O, no import-time
work.
"""

from __future__ import annotations

from typing import Any, Mapping

SCHEMA = "solve-manifest/1"

#: Closed vocabulary of solver families (spec §3).
FAMILIES = ("eigen2d", "sheet-fdtd", "openems", "box3d", "bench")

#: Closed vocabulary of manifest states (spec §3).
STATUSES = ("running", "finished", "failed", "abandoned")

#: Closed vocabulary of gate kinds. ``abs``/``rel`` are the tolerance senses used
#: by the recorder's own callers; the four interval senses are the spec's.
GATE_KINDS = ("exact", "abs", "rel", "at_most", "at_least", "interval")

#: Closed vocabulary of ledger events (spec §4).
EVENTS = ("start", "finish", "fail", "supersede", "duplicate", "verify", "drift")

#: How much of a manifest was observed at run time. ``recorded`` is what the
#: recorder writes; ``reconstructed`` is a retro-mode parse of a pre-existing
#: log (spec §5) and is never promoted to ``recorded``. Optional, because the
#: manifests recorded before retro mode existed carry no tag and are recorded.
TRUSTS = ("recorded", "reconstructed")

#: Where a reconstructed field's value came from (spec §5): the tag is part of
#: the value, not a comment.
SOURCES = ("log", "mtime", "filename", "absent")

REQUIRED_FIELDS = (
    "schema",
    "solve_id",
    "status",
    "created_utc",
    "finished_utc",
    "wall_s",
    "host",
    "intent",
    "code",
    "config",
    "outputs",
    "verdict",
    "supersedes",
    "superseded_by",
    "duplicates",
)

HOST_FIELDS = (
    "hostname",
    "user",
    "python",
    "numpy",
    "scipy",
    "blas_threads",
    "nproc",
)

INTENT_FIELDS = ("question", "family", "pre_declared_gate", "on_pass", "on_fail")

GATE_FIELDS = ("metric", "target", "tol", "kind")

#: One entry of ``amended_gate``: the new gate, why it changed, and when (R2).
AMENDED_GATE_FIELDS = ("gate", "reason", "declared_utc")

CODE_FIELDS = (
    "git_head",
    "git_branch",
    "dirty",
    "dirty_fingerprint",
    "dirty_files",
    "entrypoint",
    "argv",
    "imported_module_sha256",
)

OUTPUT_FIELDS = ("path", "bytes", "sha256")

VERDICT_FIELDS = ("passed", "measured", "note")


class ManifestError(Exception):
    """Raised when a manifest is malformed or a recorder precondition fails."""


def _blank(value: Any) -> bool:
    return not isinstance(value, str) or not value.strip()


def _mapping(value: Any, where: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ManifestError(f"{where} must be an object, got {type(value).__name__}")
    return value


def _require_fields(obj: Mapping[str, Any], fields: tuple[str, ...], where: str) -> None:
    missing = [f for f in fields if f not in obj]
    if missing:
        raise ManifestError(f"{where}: missing required field(s) {', '.join(missing)}")


def validate_gate(gate: Any, where: str = "intent.pre_declared_gate") -> Mapping[str, Any]:
    """Validate one gate dict and return it unchanged."""
    g = _mapping(gate, where)
    _require_fields(g, GATE_FIELDS, where)
    if _blank(g["metric"]):
        raise ManifestError(f"{where}.metric must be a non-empty string")
    if not isinstance(g["target"], (int, float)) or isinstance(g["target"], bool):
        raise ManifestError(f"{where}.target must be a number")
    if not isinstance(g["tol"], (int, float)) or isinstance(g["tol"], bool):
        raise ManifestError(f"{where}.tol must be a number")
    if g["kind"] not in GATE_KINDS:
        raise ManifestError(f"{where}.kind {g['kind']!r} not in {', '.join(GATE_KINDS)}")
    return g


def validate(manifest: Any) -> dict:
    """Validate a manifest dict and return it. Raises ``ManifestError``."""
    m = _mapping(manifest, "manifest")
    _require_fields(m, REQUIRED_FIELDS, "manifest")

    if m["schema"] != SCHEMA:
        raise ManifestError(f"manifest.schema must be {SCHEMA!r}, got {m['schema']!r}")
    if _blank(m["solve_id"]):
        raise ManifestError("manifest.solve_id must be a non-empty string")
    if m["status"] not in STATUSES:
        raise ManifestError(
            f"manifest.status {m['status']!r} not in {', '.join(STATUSES)}"
        )
    trust = m.get("trust", "recorded")
    if trust not in TRUSTS:
        raise ManifestError(f"manifest.trust {trust!r} not in {', '.join(TRUSTS)}")
    reconstructed = trust == "reconstructed"

    # A reconstruction parses a log that already existed, so the fields only the
    # recorder can observe are legitimately null there; for a recorded manifest
    # they must be present.
    if reconstructed:
        if m["created_utc"] is not None and _blank(m["created_utc"]):
            raise ManifestError("manifest.created_utc must be a string or null")
    elif _blank(m["created_utc"]):
        raise ManifestError("manifest.created_utc must be a non-empty string")
    if m["status"] != "running" and _blank(m["finished_utc"]):
        raise ManifestError(
            f"manifest.finished_utc is required when status is {m['status']!r}"
        )
    if m["finished_utc"] is not None and _blank(m["finished_utc"]):
        raise ManifestError("manifest.finished_utc must be a string or null")
    if m["wall_s"] is not None and not isinstance(m["wall_s"], (int, float)):
        raise ManifestError("manifest.wall_s must be a number or null")

    host = _mapping(m["host"], "manifest.host")
    _require_fields(host, HOST_FIELDS, "manifest.host")

    intent = _mapping(m["intent"], "manifest.intent")
    _require_fields(intent, INTENT_FIELDS, "manifest.intent")
    if _blank(intent["question"]) and not reconstructed:
        raise ManifestError("manifest.intent.question must be a non-empty string")
    if intent["family"] not in FAMILIES:
        raise ManifestError(
            f"manifest.intent.family {intent['family']!r} not in {', '.join(FAMILIES)}"
        )
    if not (reconstructed and intent["pre_declared_gate"] is None):
        validate_gate(intent["pre_declared_gate"], "manifest.intent.pre_declared_gate")
    # Optional: written by the recorder since R2 was clarified, absent from the
    # manifests recorded before it, so absence is tolerated rather than fatal.
    if "gate_declared_utc" in intent and _blank(intent["gate_declared_utc"]):
        raise ManifestError(
            "manifest.intent.gate_declared_utc must be a non-empty string when present"
        )
    if not reconstructed:
        if _blank(intent["on_pass"]):
            raise ManifestError("manifest.intent.on_pass must be a non-empty string")
        if _blank(intent["on_fail"]):
            raise ManifestError("manifest.intent.on_fail must be a non-empty string")

    code = _mapping(m["code"], "manifest.code")
    _require_fields(code, CODE_FIELDS, "manifest.code")
    for field, kind, label in (
        ("dirty_files", list, "a list"),
        ("argv", list, "a list"),
        ("imported_module_sha256", Mapping, "an object"),
    ):
        value = code[field]
        if value is None:
            if not reconstructed:
                raise ManifestError(f"manifest.code.{field} must be {label}")
            continue
        if not isinstance(value, kind):
            raise ManifestError(f"manifest.code.{field} must be {label}")

    _mapping(m["config"], "manifest.config")

    if not isinstance(m["outputs"], list):
        raise ManifestError("manifest.outputs must be a list")
    for index, output in enumerate(m["outputs"]):
        entry = _mapping(output, f"manifest.outputs[{index}]")
        _require_fields(entry, OUTPUT_FIELDS, f"manifest.outputs[{index}]")
        if _blank(entry["path"]):
            raise ManifestError(f"manifest.outputs[{index}].path must be non-empty")
        if entry["bytes"] is None:
            if not reconstructed:
                raise ManifestError(f"manifest.outputs[{index}].bytes must be an int")
        elif not isinstance(entry["bytes"], int):
            raise ManifestError(f"manifest.outputs[{index}].bytes must be an int")
        if entry["sha256"] is None:
            if not reconstructed:
                raise ManifestError(f"manifest.outputs[{index}].sha256 must be non-empty")
        elif _blank(entry["sha256"]):
            raise ManifestError(f"manifest.outputs[{index}].sha256 must be non-empty")

    verdict = _mapping(m["verdict"], "manifest.verdict")
    _require_fields(verdict, VERDICT_FIELDS, "manifest.verdict")
    if verdict["passed"] is not None and not isinstance(verdict["passed"], bool):
        raise ManifestError("manifest.verdict.passed must be a bool or null")
    if not isinstance(verdict["note"], str):
        raise ManifestError("manifest.verdict.note must be a string")

    # R2: the original gate is never overwritten, so every amendment lives here,
    # in call order. A bare object is accepted as a one-entry list.
    amended = m.get("amended_gate")
    if amended is not None:
        is_list = isinstance(amended, list)
        entries = amended if is_list else [amended]
        for index, raw in enumerate(entries):
            where = (
                f"manifest.amended_gate[{index}]"
                if is_list
                else "manifest.amended_gate"
            )
            entry = _mapping(raw, where)
            _require_fields(entry, AMENDED_GATE_FIELDS, where)
            validate_gate(entry["gate"], f"{where}.gate")
            if _blank(entry["reason"]):
                raise ManifestError(f"{where}.reason must be a non-empty string")
            if _blank(entry["declared_utc"]):
                raise ManifestError(f"{where}.declared_utc must be a non-empty string")

    # Spec §5: every reconstructed field is tagged with where its value came
    # from, and a reconstruction without those tags is not a record of anything.
    provenance = m.get("provenance")
    if provenance is None:
        if reconstructed:
            raise ManifestError(
                "manifest.provenance is required when trust is 'reconstructed'"
            )
    else:
        prov = _mapping(provenance, "manifest.provenance")
        for key, source in prov.items():
            if source not in SOURCES:
                raise ManifestError(
                    f"manifest.provenance[{key!r}] {source!r} not in "
                    f"{', '.join(SOURCES)}"
                )

    return dict(m)
