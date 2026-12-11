# legacy_v1 -- the pre-v2 originals of the six DR-46 migrated records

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
| `build_A_50ohm.json` | 19678 | `778d573d75567887df0aaf7bb44925688e9517ee784c049402daa6006f7d5672` |
| `build_A_50ohm_nsub6_p76.json` | 19199 | `8ab44e58c734a18c8ed418e011f7394116acb9b0b564d42d090370ee5d4cfa55` |
| `build_A_n_default_p51.json` | 18789 | `b1a04bb938dbb9baabfd27b616a174476459ba0785c94c47f9fdbdf09546ac80` |
| `build_A_p51_n4800.json` | 18835 | `12045310dce25d13c60b86ed3fd7506665d39f309ae44a7d62f660461caf4328` |
| `build_A_p51_n9600.json` | 18831 | `8d7e671829b776150c2088115d27b9c7760511393a4ab3aec9fdb365dff1dfed` |
| `gate_gate_build_A_p51.json` | 18798 | `9d08fc016786c686b11a3928cd44a24ee73ecf0c6f0f081269bdcf1dbb498ed3` |

`MIGRATION_MANIFEST.json` records, per artefact, the same original hash and size
beside the migrated hash and size and the exact key paths the migration moved.
`migrate_v1_to_v2.py` is the script that performed the migration, kept here so
the transformation is reproducible and auditable.
