# Formal review request to the theory engineer — prereg v6

Commit `2331942` · branch `sparams/one-port-contract` · `docs/prereg/prereg_pulse_reflection_v6.md` (1082 lines, 74 800 B, sha256 `9852a6a4…`).

## Status of the document

Prospective measurement protocol. No capability has been established. No terminated-port measurement has been performed. No new physics result and no PML claim is made. The offline referral diagnostic remains a recorded failure; its records are ineligible under v6; no historical result is promoted or rehabilitated.

The document is frozen. It must not be edited. Any accepted change is a v7-style file.

Companion files in this directory: `v6_review_packet.md` (factual extract: gate table C1–C10, the §12 item map, repo inventory, listed discrepancies — no recommendations) and `v6_order_comparison.md` (the ordering delta only).

## Three decisions requested

### 1. Route C — complex-amplitude template fit

Position in the document: implementer-proposed, unreviewed, and explicitly NOT authorized for measurement (§6.6, §13).

Rulings requested: (a) is the estimator mathematically appropriate for extracting the required complex travelling-wave amplitudes; (b) are its parameters identifiable under the intended acquisition conditions; (c) what synthetic validation is required — fractional delay, noise, tapering, pulse-shape variation, overlapping arrivals; (d) how must its uncertainty be computed; (e) exactly which measurement claims would a successful validation license.

Disposition required: approve / reject / request revision. No implementation may treat Route C as the accepted route before that disposition.

Additional risk to rule on: template adaptation concealing a physical reflection. A fit that is free to reshape its own template can absorb the very return it is supposed to detect. A synthetic self-test is necessary but not sufficient; the method also needs a defined uncertainty calculation and a clear statement of which physical quantities its outputs license.

### 2. Conditional 18–60 pair

Current status: excluded by default from the primary acceptance gate.

Derived requirement: 1.1171 steps peak-to-peak, against 1.5960 steps for the currently binding 60–120 pair. Basis: T_β 1.192° vs 1.703°, with 1° = 0.476463 ps and 1 ps = 2.098800°; source `evidence/phase_budget/`. Ratio 1.5960 / 1.1171 = 1.4287, so the requirement is 30.0 % smaller, equivalently ≈ 42.9 % greater timing precision.

Decision required: remain excluded / be retained as a secondary stress test / be admitted only after the measurement method independently demonstrates the stricter precision. Any admission rule must be frozen before experimental acquisition, and re-admission must not depend on whether its eventual experimental result looks good.

### 3. Milestone sequence (§12)

The sequence in §12 is the implementer's own dependency mapping. No TE sequencing ruling is recoverable from the repo: a grep for `round-4` returns only v6's own disclaimer sentence.

The following nine-step order was received from you as a preliminary position. Please confirm or correct it, and state whether it is authoritative text that a v7 may cite as a ruling:

P1 Freeze and review the measurement protocol.
P2 Approve the measurement estimator.
P3 Validate its performance on synthetic records.
P4 Establish reliable local forward/backward wave extraction.
P5 Establish modal impedance and uncertainty.
P6 Implement and validate the opt-in terminated port.
P7 Directly measure source reflection.
P8 Pass the new PEC control.
P9 Only then validate PML.

Requested: the authoritative ordered sequence of capability validation, measurement implementation, source termination, PEC control and PML validation; the dependencies between them; which gates must pass before the first physical acquisition; and an explicit separation of (a) software implementation success, (b) demonstrated measurement capability, (c) validated physical result.

## Two matters raised by the implementer

**M1 — §12 constrains more than §7 requires.** The factual extract reports that §12 over-constrains C3→C2 and C5→C3 relative to §7's own text, and that §12 step 7 bundles three independent gates into one milestone. Reported, not adjudicated. If §12 is to be rewritten, the correct dependency graph belongs in the ruling. Three specific conflicts are enumerated in docs/handover/v6_order_comparison.md: estimator approval having no home in §12; impedance and local wave extraction being ordered oppositely, which is a physics question and not a formatting one; and §12 item 7 bundling three independent gates into one unfailable milestone. None of the three is adjudicated by the implementer.

**M2 — Erratum E1 in the filed text.** §1.3 cites `docs/report/offline_referral_result_v1.json`. That file does not exist at that path; the JSON lives under `evidence/referral_diagnostic/`. The filed text is NOT edited. Recorded here as an erratum for the record.

## What the document does not claim

The review should not read the document as broader than it is: no α bound, no |Γ_src| bound, no PML claim, and no physics number quoted from the v1 records. The negative result is the deliverable.
