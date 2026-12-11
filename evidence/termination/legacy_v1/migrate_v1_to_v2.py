#!/usr/bin/env python3
"""DR-46 schema migration: the six v1 termination records -> schema_version 2.

Transforms RECORDED BYTES only.  Nothing is recomputed and no solve is re-run:
the migrated record differs from its pre-v2 original in exactly the four
``gamma_plane`` leaves (bare ``NaN`` -> JSON ``null``), the three keys the v2
``gamma_plane`` block adds (``basis``, ``valid``, ``invalid_reason``) and the
top-level ``schema_version``.  Every other key path is flattened and compared
before and after and must be identical, value for value.

The v2 block is not transcribed: it is produced by the writer's own
``_gamma_plane_block`` (imported from evidence/termination/run_build_A.py), so
a migrated record and a freshly written one are the shape by construction.
``valid``/``invalid_reason`` are the record's own ``s11_at_plane`` values,
copied, never re-derived.

Run from the repository root:  python3 evidence/termination/legacy_v1/migrate_v1_to_v2.py
"""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path("evidence/termination")
LEGACY = ROOT / "legacy_v1"
NAMES = (
    "build_A_50ohm.json",
    "build_A_50ohm_nsub6_p76.json",
    "build_A_n_default_p51.json",
    "build_A_p51_n4800.json",
    "build_A_p51_n9600.json",
    "gate_gate_build_A_p51.json",
)
LEAVES = ("re", "im", "abs", "arg_deg")
MIGRATED_ON = "2026-12-11"
RULING = "docs/design/owner_ruling_2026_12_12_dr46_json_null_convention.md"

ALLOWED_ADDED = frozenset({
    "schema_version",
    "gamma_plane.basis",
    "gamma_plane.valid",
    "gamma_plane.invalid_reason",
})
ALLOWED_CHANGED = frozenset("gamma_plane." + leaf for leaf in LEAVES)

MIGRATION_NOTE = (
    "  THIS BLOCK WAS MIGRATED FROM A PRE-V2 ORIGINAL, NOT RE-MEASURED "
    "(DR-46): the four leaves were the bare NaN token there and are null "
    "here.  The migration transformed the recorded bytes only -- no solve was "
    "re-run and no number in this record was recomputed -- and the pre-v2 "
    "original is preserved byte-for-byte under "
    "evidence/termination/legacy_v1/, with its sha256 recorded in that "
    "directory's MIGRATION_MANIFEST.json."
)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def nan_constant(_token):
    """The NaN-tolerant parse: the bare token becomes a float nan."""
    return float("nan")


def strict_load(text: str, where: str) -> dict:
    """``json.loads`` with the NaN / Infinity extensions switched off."""

    def _refuse(token):
        raise AssertionError(
            "%s: bare %s token -- not a strict-JSON record" % (where, token))

    return json.loads(text, parse_constant=_refuse)


def value_key(value):
    """A comparable, bit-level identity for a leaf value."""
    if isinstance(value, float):
        return ("float", "nan" if value != value else value.hex())
    if isinstance(value, bool) or value is None:
        return (type(value).__name__, value)
    return (type(value).__name__, value)


def flatten(obj, prefix=""):
    """Every leaf key path in ``obj`` -> its value (``a.b[0].c``)."""
    out = {}
    if isinstance(obj, dict):
        for key, value in obj.items():
            out.update(flatten(value, "%s.%s" % (prefix, key) if prefix
                               else str(key)))
    elif isinstance(obj, list):
        for index, value in enumerate(obj):
            out.update(flatten(value, "%s[%d]" % (prefix, index)))
    else:
        out[prefix] = obj
    return out


def writer_module():
    """Import the writer whose ``_gamma_plane_block`` defines the v2 shape."""
    path = ROOT / "run_build_A.py"
    spec = importlib.util.spec_from_file_location("run_build_A_for_migration",
                                                 path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def migrate_one(writer, name):
    path = ROOT / name
    legacy_path = LEGACY / name
    orig_bytes = path.read_bytes()
    orig_text = orig_bytes.decode("utf-8")
    orig_sha = sha256(orig_bytes)

    # The legacy copy was made before any edit; it must still be the original.
    assert legacy_path.is_file(), "missing legacy copy: %s" % legacy_path
    legacy_bytes = legacy_path.read_bytes()
    assert sha256(legacy_bytes) == orig_sha, (
        "legacy copy of %s no longer hashes to the original" % name)

    v1 = json.loads(orig_text, parse_constant=nan_constant)
    assert "schema_version" not in v1, "%s already carries schema_version" % name
    block = v1["gamma_plane"]
    assert set(block) == set(LEAVES), (name, sorted(block))
    assert all(isinstance(block[leaf], float) and block[leaf] != block[leaf]
               for leaf in LEAVES), (name, block)

    s11 = v1["s11_at_plane"]
    geometry = {"s11_at_plane_valid": s11.get("valid"),
                "s11_at_plane_invalid_reason": s11.get("invalid_reason")}
    gamma = complex(float(block["re"]), float(block["im"]))

    # The writer's own block, so the migrated shape is the emitted shape.
    writer_block = writer._gamma_plane_block(gamma, geometry)
    new_block = dict(writer_block)
    new_block["basis"] = writer_block["basis"] + MIGRATION_NOTE

    v2 = copy.deepcopy(v1)
    v2["gamma_plane"] = new_block
    v2["schema_version"] = 2
    new_text = json.dumps(v2, indent=2, sort_keys=True) + "\n"

    # The migration is a schema change: the only paths that may move.
    old_flat, new_flat = flatten(v1), flatten(v2)
    added = sorted(set(new_flat) - set(old_flat))
    removed = sorted(set(old_flat) - set(new_flat))
    common = set(old_flat) & set(new_flat)
    changed = sorted(path_ for path_ in common
                     if value_key(old_flat[path_]) != value_key(new_flat[path_]))
    unchanged = len(common) - len(changed)
    assert not removed, (name, removed)
    assert set(added) == set(ALLOWED_ADDED), (name, added)
    assert set(changed) == set(ALLOWED_CHANGED), (name, changed)
    for path_ in changed:
        assert old_flat[path_] != old_flat[path_], (name, path_)  # was nan
        assert new_flat[path_] is None, (name, path_, new_flat[path_])

    # Nothing outside the migrated paths moved, compared at bit level.
    a, b = copy.deepcopy(v1), copy.deepcopy(v2)
    a.pop("gamma_plane")
    b.pop("gamma_plane")
    b.pop("schema_version")
    fa, fb = flatten(a), flatten(b)
    assert set(fa) == set(fb), (name, set(fa) ^ set(fb))
    moved = [k for k in fa if value_key(fa[k]) != value_key(fb[k])]
    assert not moved, (name, moved)

    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_text(new_text, encoding="utf-8")
    tmp.replace(path)
    new_bytes = path.read_bytes()
    assert new_bytes.decode("utf-8") == new_text

    # The file it just wrote is strict JSON, and re-writing it is a no-op.
    strict_load(new_text, name)
    assert json.dumps(json.loads(new_text), indent=2,
                      sort_keys=True) + "\n" == new_text, name

    return {
        "filename": name,
        "original": {"sha256": orig_sha, "bytes": len(orig_bytes),
                     "legacy_copy": str(legacy_path)},
        "migrated": {"sha256": sha256(new_bytes), "bytes": len(new_bytes)},
        "invalid_reason": {
            "recorded": new_block["invalid_reason"],
            "valid": new_block["valid"],
            "copied_from": "s11_at_plane.invalid_reason",
            "copied_value_was": s11.get("invalid_reason"),
        },
        "key_paths": {"added": added, "changed": changed, "removed": removed,
                      "unchanged": unchanged},
        "gamma_plane_basis_is_the_writers_plus_a_migration_note": (
            new_block["basis"].startswith(writer_block["basis"])),
    }


def write_readme(entries):
    rows = "\n".join(
        "| `%s` | %d | `%s` |" % (e["filename"], e["original"]["bytes"],
                                  e["original"]["sha256"])
        for e in entries)
    text = """# legacy_v1 -- the pre-v2 originals of the six DR-46 migrated records

These six files are the **originals** of the six termination-evidence records as
they stood before the DR-46 schema migration, copied here **byte-for-byte**
before any edit (each copy was verified against the live file by sha256 at the
moment it was made, and again by the migration script before it wrote anything).
They are kept because the owner's ruling requires exactly that:

> Keep the original six byte-for-byte as legacy records, with hashes and a clear
> legacy designation.

    docs/design/owner_ruling_2026_12_12_dr46_json_null_convention.md

## Legacy designation: these are v1, and they are NOT valid strict JSON

Each file carries four bare `NaN` tokens, all under `/gamma_plane/`
(`abs`, `arg_deg`, `im`, `re`).  That token is the defect DR-46 records.  A
strict JSON reader (one built with `parse_constant` made to raise, as
`json.loads` is by default tolerant) **refuses** these files.  They contain the
token BY DESIGN: they are the evidence of what v1 published, not a mistake to be
tidied up.

**DO NOT repair, reformat, regenerate or re-save these files.**  They must not be
read back over their live counterparts either: the live
`evidence/termination/<name>` files are the migrated v2 records, and these are
the recoverable originals.  Any change here destroys the property the ruling
asked for.

## Why they are in a subdirectory

`evidence/termination/*.json` does not recurse, so this directory stays out of
every glob over the live evidence (the schema regression test,
`tests/test_termination_evidence_schema.py`, iterates the live glob and checks
these files separately, as legacy).

## The six originals

| file | bytes | sha256 |
|---|---|---|
%s

`MIGRATION_MANIFEST.json` records, per artefact, the same original hash and size
beside the migrated hash and size and the exact key paths the migration moved.
`migrate_v1_to_v2.py` is the script that performed the migration, kept here so
the transformation is reproducible and auditable.
""" % rows
    (LEGACY / "README.md").write_text(text, encoding="utf-8")


def main():
    writer = writer_module()
    entries = [migrate_one(writer, name) for name in NAMES]
    manifest = {
        "statement": (
            "DR-46 schema migration of six termination-evidence records: a "
            "schema change applied to the RECORDED CONTENTS.  No physics solve "
            "was re-run, no number was recomputed, and the pre-v2 originals are "
            "preserved byte-for-byte in evidence/termination/legacy_v1/ with "
            "their sha256 below.  Each migrated record differs from its "
            "original only in the four gamma_plane leaves (bare NaN -> JSON "
            "null), the three keys the v2 gamma_plane block adds (basis, "
            "valid, invalid_reason) and the top-level schema_version."),
        "migrated_on": MIGRATED_ON,
        "implements": RULING,
        "schema_version": 2,
        "writer_shape_mirrored": (
            "evidence/termination/run_build_A.py::_gamma_plane_block -- the "
            "migrated block IS that function's output, with a migration note "
            "appended to its basis prose"),
        "serialiser": "json.dumps(obj, indent=2, sort_keys=True) + '\\n' "
                      "(the writer's write_json settings)",
        "artefacts": entries,
    }
    text = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    path = LEGACY / "MIGRATION_MANIFEST.json"
    path.write_text(text, encoding="utf-8")
    strict_load(text, "MIGRATION_MANIFEST.json")
    write_readme(entries)

    for e in entries:
        kp = e["key_paths"]
        print("%-30s orig %5d B %s" % (e["filename"], e["original"]["bytes"],
                                       e["original"]["sha256"][:16]))
        print("%-30s new  %5d B %s" % ("", e["migrated"]["bytes"],
                                       e["migrated"]["sha256"][:16]))
        print("    added    (%d): %s" % (len(kp["added"]), ", ".join(kp["added"])))
        print("    changed  (%d): %s" % (len(kp["changed"]), ", ".join(kp["changed"])))
        print("    removed  (%d): %s" % (len(kp["removed"]), kp["removed"] or "-"))
        print("    unchanged    : %d leaves" % kp["unchanged"])
        print("    invalid_reason: %r (copied from %s; was %r)" % (
            e["invalid_reason"]["recorded"], e["invalid_reason"]["copied_from"],
            e["invalid_reason"]["copied_value_was"]))
    print("manifest + README written")


if __name__ == "__main__":
    main()
