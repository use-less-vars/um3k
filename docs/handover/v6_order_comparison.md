# v6 order comparison — PROPOSED order (P1–P9) vs §12 milestone sequence

Scope: `docs/prereg/prereg_pulse_reflection_v6.md` §12 (L1021–1053), as recorded in `docs/handover/v6_review_packet.md`. This file reports the delta only; it does not adjudicate which sequence is correct.

## Quotation basis (read this before the table)

- The packet does **not** reproduce §12 verbatim. It records: the ten §12 item lines, the gate assigned to each item (packet Step 5 gate-coverage check: 2→C1, 3→C2, 4→C3, 5→C4, 6→C5, 7→C9/C7/C8, 9→C6, 10→C10; items 1 and 8 carry no gate), two dependency phrases quoted from §12 (item 4: C3 "depends on C1 and C2"; item 6: C5 "depends on C3"), and §12's own provenance sentence. Verbatim §12 sentences are therefore **ABSENT** from the packet. The prereg was not re-opened for this comparison.
- Consequently the §12 column quotes the **packet's** Step 5 wording for each item and marks it `[packet]`. Text marked `[packet]` is the extract's characterisation of the milestone, not a quotation of the filed document.
- Item numbers below follow the packet's Step 5 numbering (the numbering that carries the gate mapping). The packet's own Step 5 table uses a different ten-row proposal with its own P-numbers; those numbers are unrelated to the P1–P9 numbering used here (its "P10" absorbing-boundary row corresponds to **P9** here).
- **Line-number caveat:** the packet's section map records the ten §12 item lines as 1028, 1030, 1031, 1033, 1035, 1037, 1039, 1041, 1044, 1046, while its Step 5 table labels L1031 as step 4, L1033 as step 5, L1041 as step 9 and L1046 as step 10, and gives no line for step 3. The two records are not in one-to-one agreement (1044 is unused in Step 5); the prereg was not re-opened to resolve it. Line numbers are quoted only where the packet's Step 5 states them.

## Table

| PROPOSED (P#) | nearest §12 milestone (quoted) | agreement |
|---|---|---|
| **P1** Freeze and review the measurement protocol | item 1 (L1028), no gate — "[packet] Freeze v6 as filed; confirm it authorises no run (P-7)" | AGREES |
| **P2** Approve the measurement estimator | none. No §12 item is an estimator-approval milestone; every gate-bearing item maps to a C-gate, and the estimator (Route C) is not a C-gate — it is an §13 open item | ABSENT |
| **P3** Validate its performance on synthetic records | item 4 (L1031), gate C3 — "[packet] Known-Γ synthetic harness, three cases reported separately" | AGREES (shares one milestone with P4 — see (d)) |
| **P4** Establish reliable local forward/backward wave extraction | item 4 (L1031), gate C3 — same item; C3 is "local wave separation demonstrated against a known synthetic Γ" | AGREES (shares one milestone with P3 — see (d)) |
| **P5** Establish modal impedance and uncertainty | item 3 (line not recorded in Step 5), gate C2 — C2 is the impedance-definition / same-cross-section gate; §12 also calls C2 a dependency of C3 ("depends on C1 and C2") | ORDER-DISAGREES — §12 puts C2 at item 3, **before** the item-4 synthetic milestone; PROPOSED puts impedance at P5, **after** it |
| **P6** Implement and validate the opt-in terminated port | item 7 (L1037), gate C7, one of three gates bundled in this item | AGREES — C7 precedes C8 in both |
| **P7** Directly measure source reflection | item 7 (L1037), gate C8, same bundled item | AGREES — C8 follows C7 in both |
| **P8** Pass the new PEC control | item 7 (L1037), gate C9, same bundled item — the packet records the item as "C9/C7/C8" | ORDER-DISAGREES (inside the bundle only) — PROPOSED places PEC control after terminated-port and source-reflection work; §12 bundles all three in one item and does not itself establish an order within it |
| **P9** Only then validate PML | item 10 (L1046), gate C10 — "[packet] Absorbing boundary validated against a known load over a stated band" | AGREES — last in both |

## (a) PROPOSED items with no §12 counterpart

- **P2** (approve the measurement estimator). §12 contains no estimator-approval milestone. Because P3's "its" is that estimator, P3's antecedent also has no §12 counterpart; only the synthetic-validation activity itself does (item 4).

## (b) §12 milestones with no PROPOSED counterpart

- **item 2** — gate C1 (both probes, one grid, one time origin). No PROPOSED item names probe pairing or synchronisation; the nearest is P4.
- **item 5** — gate C4 (picker characterisation on synthetic fractional delays; bias ≠ uncertainty). No PROPOSED item.
- **item 6** — gate C5 (settle length / analysis window / truncation residual). No PROPOSED item.
- **item 8** — first eligible acquisition under §8. No PROPOSED item.
- **item 9** — gate C6 (independent-route α/β qualification, then Level 2 referral). No PROPOSED item.

## (c) Does §12 place anything before P1 (freeze)?

**No.** Packet Step 5: "§12 places **nothing** before step 1: no gate, no acquisition, no analysis precedes the freeze. Verified, no flag."

## (d) Merges and splits between the two lists

- **§12 makes two PROPOSED items one milestone:** item 4 (C3) covers both **P3** (synthetic validation) and **P4** (local forward/backward wave extraction) as a single numbered item.
- **§12 makes three PROPOSED items one milestone:** item 7 bundles gates C9, C7, C8 — covering **P6**, **P7** and **P8** — into a single numbered item.
- **§12 splits one PROPOSED item into two:** none found.
- Adjacent fact, not a split: §12 keeps acquisition (item 8) and C6 (item 9) as two items; the PROPOSED list contains no item for either.

## Provenance

- **PROPOSED (P1–P9)** — supplied by the theory reviewer as a preliminary position; it is **not** a repository artefact and is not authoritative text. Captured verbatim in `docs/handover/_order_input.txt`.
- **§12** — the implementer's own mapping onto the §7 gates, inside the filed document; §12 states of itself "*No round-4 sequencing ruling was recovered from the repository*" (quoted in the packet, Step 5), and a repo-wide grep for `round-4` corroborates that no such ruling is on disk.

## Substantive conflicts for the reviewers

1. **Estimator approval has no home in §12.** The PROPOSED order has **P2** (approve the measurement estimator) as its second step, before any validation. §12 contains no counterpart: item 1 is the freeze, item 2 is gate C1 (probe pairing), items 3–4 are C2 and C3, and no numbered item is an estimator-approval milestone — the estimator is an §13 open item, not a C-gate (see (a)). Consequence, stated plainly: if P2 is authoritative, §12 as written would let validation proceed on an estimator that has not been approved; if §12 is authoritative, the proposed order contains a step the document does not require.

2. **Impedance and local wave extraction are ordered oppositely.** §12 places C2 (modal impedance and uncertainty) at item 3, **before** C3 (local forward/backward wave extraction) at item 4. The PROPOSED order places synthetic validation and local wave extraction (P3, P4) **before** modal impedance (P5). The physics question this raises, stated without answering it: whether the local separation of forward and backward waves requires a `Z0` value — in which case §12's order is physically forced and the proposed order would be wrong — or whether that separation can be obtained without one — in which case §12's order is an over-constraint. Recorded as a fact: `emfit/ports.py` already contains a routine named `travelling_waves`, defined at `emfit/ports.py:681` with the signature `def travelling_waves(v1, v2, d, beta):`, and its body contains no reference to `Z0`; the dependency may therefore already be encoded in existing code. Whether that settles the question is **ABSENT** here — this comparison does not trace how the estimator uses `Z0` elsewhere in the module. This is a question for the theory reviewer; it is not something this comparison resolves.

3. **§12 item 7 bundles three independent gates.** Item 7 merges C7, C8 and C9 into a single milestone while establishing no order between them. That makes the milestone un-failable as a unit: three independently testable capabilities share one pass/fail boundary.

Finally, the two lists are not reorderings of one another — they are partially different sets. In the PROPOSED → §12 direction one item has no counterpart (**P2**); in the other direction five §12 milestones have no PROPOSED counterpart — item 2 gate C1 (probe pairing), item 5 C4, item 6 C5, item 8 (the first eligible acquisition under §8), item 9 C6 — as recorded in (b).
