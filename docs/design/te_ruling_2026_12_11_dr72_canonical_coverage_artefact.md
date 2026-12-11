| Field | Value |
| --- | --- |
| Title | TE ruling of 2026-12-11 — DR-72: canonical C12 coverage artefact (verbatim capture) |
| Date of the ruling | 2026-12-11 |
| Decision | ACCEPT OPTION (a) with conditions; OPTION (b) rejected |
| Subject | canonical C12 coverage artefact identity and provenance; defect DR-72 |
| Relayed by | operator relay of the TE engineer's ruling, 2026-12-11 agent session |
| content_bytes | 5837 — the byte count of the QUOTED REGION ONLY (the ruling body between the two boundary markers, exclusive of the markers); it does not cover this header table, the separator, the markers or the status paragraph below |
| content_sha256 | 403bc75052e6bac9e0d08ca6d49ff58d7a3c5b8e90394e7caeee5af80b989532 — sha256 over the UTF-8 bytes of the QUOTED REGION ONLY, i.e. from the first byte of the `# TE ruling: DR-72` line to the last byte of the final body line (`...unless the four-leaf comparison fails.`), including that line's trailing newline. The hash covers the quoted region only and excludes this header table, the separator, the boundary markers and the status paragraph |
| Capture statement | This file is a verbatim capture, not an editorial product. The body below is reproduced character for character from the relayed ruling. Nothing in it has been corrected, reworded or reflowed. |

---
<<<VERBATIM RULING BEGINS>>>
# TE ruling: DR-72

**RULING: ACCEPT OPTION (a), WITH CONDITIONS.**

Repoint the canonical name to the v6-reviewed content plus the four authorised changes from `c816087`, publishing it as the v7 record.

Do not choose option (b).

The decisive issue is semantic integrity. The canonical file is currently described by arm 9 as the current record, but the supplied history establishes that it is actually v4. Its hash is valid; its description is not. A passing test that preserves that false description is not a sound assurance mechanism.

Option (a) repairs that defect without introducing new governing evidence, provided the reported comparison is accurate.

# TE RULING — DR-72: canonical C12 coverage artefact

**Date:** 11 December 2026  
**Decision:** ACCEPT OPTION (a), WITH CONDITIONS  
**Scope:** Canonical artefact identity and provenance. This is not a C12 scientific gate decision.

## 1. Decision

Authorise promotion of the v7 candidate to the canonical `artifacts/c12_governed/coverage.json` name.

The v7 content is to comprise:

- The previously reviewed v6 content.
- The three new non-governing retired-term sensitivity diagnostic keys.
- The extended `sources.mu_stated` provenance information.

The supplied comparison reports exactly four differing leaves between the new regeneration and `coverage_v6_reviewed.json`. It also reports zero differing leaves in `S7_independence_and_tolerance`.

I accept that comparison as the basis for this decision, subject to the verification conditions below.

## 2. Why option (a) is preferred

The current canonical file is v4, despite the driver having subsequently produced v5 and v6 records.

The current arm 9 assertion that the canonical file is the current record is therefore false in substance.

Option (b) would preserve v4 as the canonical object and weaken the assertion that the test currently makes. It would protect a historical snapshot at the expense of an accurate current-record contract.

Option (a) restores the intended meaning:

- v4 remains available as historical evidence.
- v6 remains available under its existing reviewed name.
- v7 becomes the canonical current record.
- The canonical test asserts the identity of the actual current record.

The 226 v4-to-v6 differences are not new changes introduced by this ruling. They are part of the already-published v6 record. Promoting that reviewed content does not grant it a new scientific status or retrospectively change its prior adjudication.

## 3. Conditions for promotion

Before installing v7:

1. Preserve `coverage_v4_all_branches.json` byte-for-byte, with its existing digest.
2. Preserve `coverage_v6_reviewed.json` byte-for-byte, with its existing digest.
3. Verify that the v7 candidate differs from v6 in exactly the four reported leaves, after normalising `wall_time_s` for the semantic comparison.
4. Verify that all leaves under `S7_independence_and_tolerance` remain identical to v6.
5. Verify that all governing statistics, including the `mu_bonly` governing centre, `bias_m`, and the correct variance/covariance terms, remain unchanged relative to the reviewed v6 record.
6. Verify that the three new diagnostic keys are explicitly non-governing and cannot be mistaken for an alternative model-centred prediction.
7. Record the v7 source revision, generation inputs, exact file size and SHA256.

If any additional substantive leaf differs, stop. Do not install the candidate under this ruling.

## 4. Test and provenance correction

Correct arm 9 of `tests/test_c12_nearnull_tolerance.py` and its provenance documentation.

The test must assert that the canonical file is the v7 record, not that it remains byte-identical to the historical v4 record.

The provenance text must identify:

- v4 as the historical anchor;
- v6 as the reviewed predecessor;
- v7 as the current canonical record;
- the four authorised changes from v6;
- the exact digest of the installed v7 bytes.

The old v4 digest must not continue to be labelled `SHA_CANONICAL`.

## 5. Reproducibility qualification

`wall_time_s` is volatile and is part of the actual JSON bytes.

Therefore:

- Use a normalised comparison for semantic leaf-level review.
- Use the exact, unnormalised bytes and SHA256 for the installed record's identity.
- Do not claim bit-for-bit reproducibility across executions.
- Do not treat equal file sizes as evidence of equal content.

The committed v7 artefact is a particular reviewed record, not a promise that a later execution will reproduce its digest.

## 6. Gate status

This decision does not change the C12 near-null gate.

The gate remains **OPEN**. No coverage PASS, physical validation, or prospective status is created by promoting the canonical filename.

Previously adjudicated evidence retains its original status. In particular, changing the canonical path does not convert retrospective evidence into predeclared or blinded evidence.

## 7. Closure

DR-72 may be closed after:

- v7 is installed as the canonical record;
- v4 and v6 historical records remain intact;
- arm 9 and its provenance description are corrected;
- the relevant tests pass;
- the final hashes and content-level comparison are recorded.

**Final decision: OPTION (a) authorised with the conditions above. OPTION (b) rejected.**

### One important qualification

The `wall_time_s` issue does not invalidate the v7 record. It does mean the project must distinguish two different guarantees:

- **Semantic reproducibility:** the governing and diagnostic values are reproduced under the same inputs and procedure.
- **Byte identity:** the exact committed artefact is identifiable by its SHA256.

Those are not interchangeable.

The agent can now execute the v7 promotion and close DR-72 after verification. No further theoretical adjudication is required unless the four-leaf comparison fails.
<<<VERBATIM RULING ENDS>>>

## Status and cross-reference (added by the agent, not part of the ruling)

This ruling was executed on 2026-12-11: `artifacts/c12_governed/coverage.json` is now the v7 record, 76558 bytes, sha256 `b3528876957c71b53bdd39fd6a8478b82fa877759009bc77a402d046d287ec7e`, and `docs/design/defect_register.md` DR-72 carries the closure amendment recording that execution. This ruling is a DIFFERENT document from `docs/design/te_ruling_2026_12_11_c12_governed_driver_mean_residue.md` — the driver/mean-residue ruling of the same date, which scoped the driver correction `c816087`. The two must not be cited interchangeably: the driver ruling does not name option (a) or option (b), while this ruling does, and this ruling is the one that decides between them.
