"""Pins the DR-46 v2 shape on the shipped termination evidence, file by file.

The ruling (``docs/design/owner_ruling_2026_12_12_dr46_json_null_convention.md``)
says a non-finite published numeric leaf is JSON ``null``, never the bare
``NaN`` token, and that the six pre-v2 originals stay recoverable byte-for-byte
as legacy records.  Both halves are checked here, on the files themselves:

(a) every live ``evidence/termination/*.json`` parses under a STRICT reader --
    ``json.loads`` tolerates ``NaN`` by default, so a test that merely read the
    records back would pass on the very defect DR-46 names; the strict parse is
    what turns the token into a failure, and the message names the file;
(b) a record stamped ``schema_version`` 2 that carries a ``gamma_plane`` block
    publishes that block in the v2 shape -- leaves null-or-finite, with
    ``basis``/``valid``/``invalid_reason`` beside them, and the validity pair
    the same one its own ``s11_at_plane`` block reports;
(c) the six ``legacy_v1/`` copies are still the bytes the migration manifest
    hashed, still carry their four bare ``NaN`` tokens, and are still refused by
    a strict reader -- the originals are recoverable, checked rather than
    asserted in prose.

``evidence/termination/*.json`` does not recurse, so the legacy directory is out
of the live glob and is reached only through the manifest.  Pure file IO: no
solver, no numpy, nothing to be slow.
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = _ROOT / "evidence" / "termination"
LEGACY = EVIDENCE / "legacy_v1"
MANIFEST = LEGACY / "MIGRATION_MANIFEST.json"

#: The six records DR-46 migrated from a pre-v2 original.
MIGRATED = (
    "build_A_50ohm.json",
    "build_A_50ohm_nsub6_p76.json",
    "build_A_n_default_p51.json",
    "build_A_p51_n4800.json",
    "build_A_p51_n9600.json",
    "gate_gate_build_A_p51.json",
)
LEAVES = ("re", "im", "abs", "arg_deg")


def _strict_load(text: str, where: str):
    """``json.loads`` with the NaN / Infinity extensions switched off."""

    def _refuse(token):
        raise AssertionError(
            "%s: bare %s token -- a published numeric leaf must be JSON null, "
            "never the NaN extension (DR-46)" % (where, token))

    return json.loads(text, parse_constant=_refuse)


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_every_live_termination_record_is_strict_json():
    """(a) One bare ``NaN`` token in one live record fails the gate.

    The parse is the assertion: ``json.loads``'s default tolerance is exactly
    what let the six v1 records ship, so tolerance is switched off here and the
    offending file is named in the failure.
    """
    records = sorted(EVIDENCE.glob("*.json"))
    assert records, "no termination evidence found at %s" % EVIDENCE
    assert not [p for p in records if p.parent != EVIDENCE], "glob recursed"
    assert set(MIGRATED) <= {p.name for p in records}, sorted(
        set(MIGRATED) - {p.name for p in records})
    for path in records:
        _strict_load(path.read_text(encoding="utf-8"), path.name)


def test_every_v2_record_publishes_the_v2_gamma_plane_block():
    """(b) A v2 stamp and a v1 block would be a file that lies about itself.

    Scoped to records stamped 2: the key is also carried by the ``graded*.json``
    document family, whose own ``schema_version`` is 1 and means something else,
    so this test says nothing about theirs.
    """
    v2 = {}
    for path in sorted(EVIDENCE.glob("*.json")):
        record = _read(path)
        if record.get("schema_version") == 2:
            v2[path.name] = record
    missing = sorted(set(MIGRATED) - set(v2))
    assert not missing, "not migrated to schema_version 2: %s" % missing

    for name, record in v2.items():
        block = record.get("gamma_plane")
        if block is None:
            continue
        for key in ("basis", "valid", "invalid_reason"):
            assert key in block, (name, key, sorted(block))
        assert isinstance(block["basis"], str) and block["basis"].strip()
        for leaf in LEAVES:
            value = block[leaf]
            assert value is None or (isinstance(value, float)
                                    and math.isfinite(value)), (name, leaf, value)
        # The validity pair is the record's own, not a second opinion.
        s11 = record.get("s11_at_plane") or {}
        assert block["valid"] == s11.get("valid"), (name, block["valid"])
        assert block["invalid_reason"] == s11.get("invalid_reason"), (
            name, block["invalid_reason"])


def test_the_pre_v2_originals_are_still_recoverable():
    """(c) The ruling's other half: the originals survive, hashed, as legacy.

    A "preserved" original that had been quietly repaired would still pass a
    size check; this one fails, because the four tokens must still be there and
    a strict reader must still refuse the file.
    """
    manifest = _read(MANIFEST)
    by_name = {entry["filename"]: entry for entry in manifest["artefacts"]}
    assert set(by_name) == set(MIGRATED), sorted(by_name)

    for name in MIGRATED:
        entry = by_name[name]
        legacy = _ROOT / entry["original"]["legacy_copy"]
        assert legacy.parent == LEGACY, legacy
        text = legacy.read_text(encoding="utf-8")
        data = legacy.read_bytes()
        assert text.count("NaN") == 4, (name, text.count("NaN"))
        assert len(data) == entry["original"]["bytes"], name
        assert _sha256(data) == entry["original"]["sha256"], name
        with pytest.raises(AssertionError):
            _strict_load(text, legacy.name)
        # And the live record is the one the manifest says it migrated.
        live = (EVIDENCE / name).read_bytes()
        assert _sha256(live) == entry["migrated"]["sha256"], name
