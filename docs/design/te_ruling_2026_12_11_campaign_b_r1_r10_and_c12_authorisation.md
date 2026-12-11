| Field | Value |
| --- | --- |
| Title | TE ruling of 2026-12-11 — Campaign B R1–R10 and C12 authorisation (verbatim capture) |
| What this is | a verbatim transcription into the durable tree of the section `te_ruling_campaign_b_and_c12` parked in `.thoughtmachine/working_docs/rulings_2026_12_12_inbox.json`; section 3 of the reviewer's message, captured, not edited |
| Filed | 2026-12-12 |
| Ruling date as written by the reviewer | 11 December 2026 — preserved exactly as the reviewer wrote it, and **not** corrected to the filing date. The discrepancy is real and expected: the ruling is dated 11 December 2026, and it was received and filed on 12 December 2026. |
| Decision | as written in the body: ten rulings, R1–R10, plus the ruling on C12 implementation authorisation. This header does not summarise them and is not a substitute for them — the table in the body is the ruling. |
| Subject | the ten Campaign B closure questions R1–R10 and the C12 implementation authorisation; the retention/provenance rule and its per-run receipt (R8) |
| Source | `.thoughtmachine/working_docs/rulings_2026_12_12_inbox.json`, key `sections.te_ruling_campaign_b_and_c12`; the leading `[2026-12-11 20:17:53] ` timestamp prefix was stripped and nothing else was altered |
| content_bytes | 6300 — the byte count of the QUOTED REGION ONLY (the ruling body between the two boundary markers, exclusive of the markers); it does not cover this header table, the separator, the markers or the status paragraph below |
| content_sha256 | f20ad0db51b016d8478700fa65407ac37f9d72bd375f4c67b7df34cb4fc36512 — sha256 over the UTF-8 bytes of the QUOTED REGION ONLY, i.e. from the first byte of the `## 3. Campaign B and C12: TE rulings` line through the trailing newline of the final body line (`**C12 near-null gate: OPEN. C12 implementation: NOT AUTHORISED.**`); it excludes this header table, the separator, the boundary markers and the status paragraph below |
| Relayed by | chat text relayed through the agent session, 2026-12-12 — not the reviewer's original message bytes |
| Capture statement | This file is a verbatim capture, not an editorial product. The body below is reproduced character for character from the parked source text. Nothing in it has been corrected, reworded or reflowed. |
| Relay status | **RELAY.** This text was received as chat text and relayed through the agent session on 2026-12-12. It is not the reviewer's original message bytes and not their serialized output. Under this project's invariant 24 that makes this document a RELAY, not an original. It can currently be checked only against `.thoughtmachine/working_docs/rulings_2026_12_12_inbox.json`, not against an original. Until the operator preserves the source message, this filing cannot be verified against original bytes — see the open defect DR-70, which exists precisely because a relay was once treated as an original. |

---
<<<VERBATIM RULING BEGINS>>>
## 3. Campaign B and C12: TE rulings

The queue gives the ten Campaign B questions, but explicitly notes that R4, R9 and R10 have sub-options not reproduced there. It also says the closure package remains awaiting ruling and authorises nothing by itself.

I can decide the points supported by the queue and the established Campaign B evidence. I will not invent missing request text.

# TE RULING — Campaign B R1–R10 and C12

**Date:** 11 December 2026
**Basis:** `docs/design/decision_queue.md` and the Campaign B evidence previously supplied.
**Limitation:** The underlying Campaign B closure request, section 12, was not available for direct inspection. Where the queue does not contain enough detail, the ruling is explicitly limited.

## Campaign B

| Request | Ruling | Decision |
|---|---|---|
| R1 | **ACCEPT** | The accepted frequency is 5,827,786,408.327289 Hz. The GHz label is a unit-description issue. No additional factor of \(10^9\) enters calculations already using the value in Hz. |
| R2 | **ACCEPT** | The eight null verdicts are non-events, not passes. A missing verdict does not demonstrate that an acceptance check passed. The producing runs did not establish eight passes. |
| R3 | **ACCEPT** | The eight surviving runs are eight configurations, not eight independent measurements. Their agreement cannot independently validate an estimator or validate any one configuration. |
| R4 | **NOT YET ASSESSABLE** | The queue does not reproduce the proposed retention rule or its precise enforcement and binding points. I will not invent those details. The full R4 request must be supplied before this ruling can be completed. |
| R5 | **ACCEPT WITH CONDITIONS** | The recovered refit may be cited only as what the identified estimator reported across eight configurations at the recovered frequency. The clearance trend is not admissible as evidence of clearance or convergence because `n_win` co-varies with `n_clean`. It is not independent spectral validation, measurement validation or proof of estimator accuracy. |
| R6 | **NO GLOBAL ESTIMATOR RANKING ACCEPTED** | Q2 and Q3, as summarised, produce conflicting admissibility conclusions for `beta_far`. The results do not support a single universal ranking. Retain the estimator ranking as undetermined pending a like-for-like adjudication of the Q2/Q3 domains and the specified \(2\beta\) residual test. Do not promote either reported ranking into a general estimator preference. |
| R7 | **ACCEPT WITH CONDITIONS** | An analysis-only recomputation using existing, preserved raw captures is authorised. Its analysis plan must be preregistered and locked before execution, naming input hashes, estimator implementation, frequency, fitting/window choices, admissibility criteria and outputs. No solver run is authorised by this ruling. Campaign B arrays previously reported lost cannot be reconstructed from logs and manifests; those records cannot support a numerical recomputation. |
| R8 | **ACCEPT WITH CONDITIONS** | Adopt the principle that evidence-producing runs require a standing, enforceable retention/provenance rule and a machine-readable per-run receipt. A prose rule alone is insufficient to demonstrate compliance for an individual run. The receipt must identify the preregistration, inputs, code and environment, execution status, outputs and their hashes, and whether a verdict was actually emitted. Treat the C6 negative result and Campaign B partial closure as examples of the assurance process working: a properly preserved negative or non-event is not a regression. The exact text of Rule 23 must still be checked before claiming verbatim adoption of that numbered invariant. |
| R9 | **ACCEPT WITH CONDITIONS on capacity; NOT YET ASSESSABLE on authority.** Respect both the 24,576-byte per-file limit and the 30,720-byte registry-layer limit. The over-limit index row must be shortened to a concise pointer; full material belongs in a separately referenced document. Do not exceed the limits by a small amount or silently discard required information. For `docs/design/decision_register.md`, first attempt exact recovery from repository history. If no authoritative version exists, do not fabricate one or assume `defect_register.md` is interchangeable. The project owner must explicitly designate the authoritative decision-register location and repair the KB pointer accordingly. |
| R10 | **ACCEPT** | Drafting a successor preregistration may begin before R1–R9 are all resolved. It must remain a draft while material dependencies are unsettled. The final preregistration must be reviewed, frozen and hashed before any execution it governs. No run may be justified retrospectively by the successor document. |

### Campaign B closure status

**Campaign B is NOT CLOSED by this ruling.**

R1, R2 and R3 are decided. R5 is limited to descriptive use. R7 authorises only preregistered analysis of genuinely retained raw captures. R4 and part of R9 still need their complete source material; R6 has no accepted global estimator ranking; R8 requires verification against the exact Rule 23 text.

The closure package must not convert those unresolved items into passes.

## C12 implementation authorisation

**RULING: IMPLEMENTATION REMAINS WITHHELD.**

The existing instruction in `docs/design/te_rulings_v10.md` remains operative:

> I do not authorise C12 implementation yet.

The near-null acceptance band remains proposed, not accepted. No threshold may be installed and no near-null acceptance verdict may be emitted.

The two identified C12 v5 blockers remain material:

1. **S7 design-effect provenance:** an out-of-sample variance for the clustered design, or an independent pilot locked before the run it will judge.
2. **Numerical threshold tau:** the previously ratified value must be instantiated with the provenance and conditions required by the ruling.

A final, narrowly scoped C12 package revision may be prepared for review. That permission is not permission to execute the governed v5 driver or to implement the withheld C12 work.

This ruling does not invalidate already completed, separately authorised historical-record and provenance repairs. It does not authorise new C12 implementation or governed execution.

**C12 near-null gate: OPEN. C12 implementation: NOT AUTHORISED.**
<<<VERBATIM RULING ENDS>>>

## Status and cross-reference (added by the agent, not part of the ruling)

This ruling was filed on 2026-12-12 and is **not executed**: nothing in this filing acts on it, and no work it authorises or withholds has been performed or undone here. As the ruling itself states, Campaign B is **NOT CLOSED** and C12 implementation **REMAINS WITHHELD**; the near-null acceptance band remains proposed.

This is a DIFFERENT document from the rulings of the same date on other subjects — `docs/design/te_ruling_2026_12_11_c12_governed_driver_mean_residue.md`, `docs/design/te_ruling_2026_12_11_c12_semantic_reproducibility.md` and `docs/design/te_ruling_2026_12_11_dr72_canonical_coverage_artefact.md` — and the four must not be cited interchangeably. Its R1–R10 numbering is the Campaign B request numbering, not the numbering of any other ruling.
