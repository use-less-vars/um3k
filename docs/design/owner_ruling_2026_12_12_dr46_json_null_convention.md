| Field | Value |
| --- | --- |
| Title | Owner ruling of 2026-12-12 — DR-46: the JSON `null` convention for non-finite `gamma_plane` leaves (verbatim capture) |
| What this is | a verbatim transcription into the durable tree of the section `owner_ruling_dr46` parked in `.thoughtmachine/working_docs/rulings_2026_12_12_inbox.json`; section 1 of the reviewer's message, captured, not edited |
| Filed | 2026-12-12 |
| Date of the ruling | not stated in the ruling text — this section carries no date line of its own; received and filed 2026-12-12 |
| Status at filing | the DR-46 question is **DECIDED** by this ruling. The authorisation it gives is to **schema-migrate**, not to re-measure: the six records are to be migrated from their existing recorded contents, with no physics solve re-run. |
| Subject | DR-46; non-finite `gamma_plane` leaves in termination evidence records; `schema_version: 2`; migration of the six NaN-bearing artefacts with the originals preserved byte-for-byte as legacy records |
| Source | `.thoughtmachine/working_docs/rulings_2026_12_12_inbox.json`, key `sections.owner_ruling_dr46`; the leading `[2026-12-11 20:17:47] ` timestamp prefix was stripped and nothing else was altered |
| content_bytes | 1445 — the byte count of the QUOTED REGION ONLY (the ruling body between the two boundary markers, exclusive of the markers); it does not cover this header table, the separator, the markers or the status paragraph below |
| content_sha256 | d63fcac721b1578f6c64ceceb2949398099f059ebe1a3ac49b20b32916d2a44e — sha256 over the UTF-8 bytes of the QUOTED REGION ONLY, i.e. from the first byte of the `## 1. DR-46: decision made` line through the trailing newline of the final body line (`...must remain recoverable.`); it excludes this header table, the separator, the boundary markers and the status paragraph below |
| Relayed by | chat text relayed through the agent session, 2026-12-12 — not the reviewer's original message bytes |
| Capture statement | This file is a verbatim capture, not an editorial product. The body below is reproduced character for character from the parked source text. Nothing in it has been corrected, reworded or reflowed. |
| Relay status | **RELAY.** This text was received as chat text and relayed through the agent session on 2026-12-12. It is not the reviewer's original message bytes and not their serialized output. Under this project's invariant 24 that makes this document a RELAY, not an original. It can currently be checked only against `.thoughtmachine/working_docs/rulings_2026_12_12_inbox.json`, not against an original. Until the operator preserves the source message, this filing cannot be verified against original bytes — see the open defect DR-70, which exists precisely because a relay was once treated as an original. |

---
<<<VERBATIM RULING BEGINS>>>
## 1. DR-46: decision made

**RULING: ACCEPT OPTION A. Use JSON `null` for non-finite `gamma_plane` leaves.**

The six existing records should be migrated to the new schema, not left as the only six files that strict JSON readers cannot parse.

My decisions:

| Question | Decision |
|---|---|
| Non-finite values | Emit `null` for the four `gamma_plane` leaves. |
| Schema-version key | `"schema_version": 2` |
| Version 2 meaning | Strict JSON; non-finite published numeric leaves use `null`, never bare `NaN`. |
| Six affected artefacts | Schema-migrate from their existing recorded contents. Do **not** rerun the physics solves. |
| Historical preservation | Keep the original six byte-for-byte as legacy records, with hashes and a clear legacy designation. |

Retain the `gamma_plane` block. `null` means the field exists but has no finite published value. Omission would make it harder to distinguish that state from an old record or a field that was never part of the schema. Keep the basis and validity explanation, including `valid` and `invalid_reason`, consistent with the existing `s11_at_plane` convention.

The writer must emit `schema_version: 2` on all new termination evidence records. The six migrated records get that version. A missing version key means a legacy/pre-v2 record, not an implicit version-2 null convention.

This is a schema migration, not a new measurement. The six original artefacts must remain recoverable.
<<<VERBATIM RULING ENDS>>>

## Status and cross-reference (added by the agent, not part of the ruling)

This ruling **DECIDES** DR-46. Nothing in this filing acts on it: no artefact has been migrated and no file named by the ruling has been touched. The authorisation it gives is to schema-migrate the six existing records from their existing recorded contents, preserving the originals byte-for-byte as legacy records with hashes and a legacy designation; it is **not** an authorisation to re-measure, and no solver run is authorised by it.

This ruling is a different document from the DR-70 item in the same parked message, which is not transcribed here and which does not amend `docs/design/defect_register.md` by anything in this file. The two must not be cited interchangeably.
