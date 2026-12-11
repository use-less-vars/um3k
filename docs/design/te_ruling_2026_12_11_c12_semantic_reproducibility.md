| Field | Value |
| --- | --- |
| Title | TE ruling of 2026-12-11 — C12: semantic reproducibility versus byte identity (verbatim capture) |
| Date of the ruling | 2026-12-11 |
| Decision | ACCEPT WITH CONDITIONS |
| Subject | the semantic-reproducibility versus byte-identity contract for the C12 coverage artefact; five conditions |
| Relayed by | operator relay of the TE engineer's ruling, 2026-12-11 agent session |
| content_bytes | 6280 — the byte count of the QUOTED REGION ONLY (the ruling body between the two boundary markers, exclusive of the markers); it does not cover this header table, the separator, the markers or the status paragraph below |
| content_sha256 | eba3b3822e04b3863240ae23046b7b0ee77a3e33e3f77f354d0f34eb26eef0da — sha256 over the UTF-8 bytes of the QUOTED REGION ONLY, i.e. from the first byte of the `## TE review: semantic reproducibility versus byte identity` line to the last byte of the final body line (`...**C12 remains OPEN, but its evidence chain is more trustworthy.**`), including that line's trailing newline. The hash covers the quoted region only and excludes this header table, the separator, the boundary markers and the status paragraph |
| Capture statement | This file is a verbatim capture, not an editorial product. The body below is reproduced character for character from the relayed ruling. Nothing in it has been corrected, reworded or reflowed. |

---
<<<VERBATIM RULING BEGINS>>>
## TE review: semantic reproducibility versus byte identity

**RULING: ACCEPT WITH CONDITIONS.**

I agree with the contract. In fact, the distinction is important enough that I would make it an explicit EMFIT-wide evidence principle.

The two guarantees answer different questions:

- **Byte identity:** Is this exactly the artefact that was reviewed and committed?
- **Semantic reproducibility:** Does a fresh execution reproduce the same scientific content under the declared comparison rules?

A SHA256 digest proves the first. It does not prove the second, and a differing digest caused by `wall_time_s` does not disprove it.

There are five conditions I would attach.

### 1. Keep two independent assurances

The installed artefact's SHA256 must identify its exact committed bytes.

A separate regeneration test must compare the scientific content of a fresh output with the installed record.

Never use a regenerated file's byte hash as the test for semantic reproducibility.

### 2. Make normalisation explicit and narrow

For this record, `wall_time_s` is the identified volatile field.

Normalise that field for semantic comparison, and no others without a separate justification and review.

Do not silently exclude timestamps, floating-point fields, provenance, or newly introduced fields. New fields should be significant by default until classified.

### 3. Prefer exact leaf comparison where possible

Where the same implementation, inputs, seed and numerical procedure produce deterministic values, require exact leaf equality.

Where cross-platform numerical variation is genuinely expected, declare field-specific tolerances in advance, with units and rationale. Do not introduce a blanket floating-point tolerance.

### 4. Keep the two contracts separately testable

I recommend two explicit test responsibilities:

| Test | What it proves |
|---|---|
| Artefact identity | The committed canonical file has the reviewed SHA256. |
| Semantic regeneration | A fresh scratch execution matches the canonical scientific payload under the declared normalisation rules. |

The tests should fail closed when an unclassified field appears.

### 5. Bound the present claim

The reported zero-leaf difference after normalising `wall_time_s` is strong evidence that the v7 artefact matches a fresh execution at the reported revision.

It establishes semantic agreement for that comparison. It does not, by itself, establish universal bitwise determinism across machines, runtimes or future executions.

---

## Paste-ready TE ruling

# TE RULING — C12 semantic reproducibility and artefact identity

**Date:** 11 December 2026  
**Decision:** ACCEPT WITH CONDITIONS  
**Scope:** Artefact provenance, test contracts and regeneration assurance.  

### 1. Decision

Accept the distinction between semantic reproducibility and byte reproducibility as the governing contract for the C12 coverage artefact.

The exact committed bytes must be identifiable through their SHA256 digest.

A fresh regeneration must be evaluated separately through a declared semantic comparison.

The two guarantees are complementary, not interchangeable.

### 2. Byte identity

The committed artefact's SHA256 identifies the exact reviewed file.

A test asserting that digest establishes the identity of the installed artefact. It does not establish that a fresh execution will reproduce the same digest.

A regenerated file with a different `wall_time_s` may legitimately have a different SHA256 while carrying identical scientific content.

The project must not describe an identity pin as proof of reproducibility.

### 3. Semantic reproducibility

Semantic comparison must use an explicit, versioned normalisation contract.

For the current C12 coverage record, `wall_time_s` is an identified volatile field and may be normalised for the comparison.

No additional fields may be silently excluded.

All governing statistics, diagnostics, provenance fields and structural keys remain significant unless explicitly classified otherwise.

Exact leaf equality is required where the declared execution procedure supports it. Where numerical variation is expected, any field-specific tolerance must be specified before comparison, with units and justification.

Unclassified new fields must cause the comparison to fail rather than being silently ignored.

### 4. Test responsibilities

Maintain separate test responsibilities:

- **Artefact identity test:** verifies the SHA256 of the committed canonical artefact.
- **Semantic regeneration test:** generates to a scratch destination and compares the scientific payload against the canonical record using the declared normalisation contract.

The semantic test must report which fields were normalised and which fields differed. It must not infer equality from file size.

### 5. Permitted claim

The reported zero-leaf difference after normalising `wall_time_s` supports the claim that the installed v7 record is semantically reproducible against the reported fresh execution.

It does not establish universal byte reproducibility or numerical invariance across all execution environments.

The evidence report must retain that limitation.

### 6. Scientific status

This ruling does not alter any governing numerical result, coverage threshold, tolerance, or verdict.

The C12 near-null gate remains OPEN.

The distinction between artefact identity and semantic reproducibility is an assurance improvement, not a physics validation result.

**Final decision: ACCEPT WITH CONDITIONS. The two-part contract is approved.**

### One broader recommendation

I would carry this principle into EMFIT's future result architecture:

**Every engineering result should have both an immutable identity and a reproducibility contract.**

The identity says exactly which result was reviewed. The reproducibility contract says what must happen when the computation is repeated.

That distinction will become increasingly valuable when EMFIT starts running the same physical model on different CPUs, GPUs, solver versions and mesh configurations.

And the C12 milestone is meaningful precisely because it repaired a misleading assurance claim without pretending to have advanced the physics gate. **C12 remains OPEN, but its evidence chain is more trustworthy.**
<<<VERBATIM RULING ENDS>>>

## Status and cross-reference (added by the agent, not part of the ruling)

This ruling was received on 2026-12-11 and is **not yet executed**; it is filed here so that its five conditions cannot be lost or later misremembered. Its condition 1 and condition 4 identify a gap that this filing records rather than closes: the zero-leaf regeneration agreement recorded in `docs/design/defect_register.md` under DR-72 (Amendment 1, item I7) is a one-off measurement, not a maintained test, and no semantic regeneration test exists at the time of filing. This ruling is a DIFFERENT document from `docs/design/te_ruling_2026_12_11_dr72_canonical_coverage_artefact.md` (which decided DR-72) and from `docs/design/te_ruling_2026_12_11_c12_governed_driver_mean_residue.md` (which scoped the estimator correction at `c816087`); the three must not be cited interchangeably.
