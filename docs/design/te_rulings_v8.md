# Theory engineer rulings - v8 round

**Reply to:** `docs/handover/te_review_v8_request.md`
**Round base commit:** `29fd161`
**Received:** 2026-12-04
**Status:** four rulings received. R1 ACCEPT. R2 ACCEPT THE REFUSAL. R3 OPTION TWO, conditionally discharged - C7 remains unpassed. R4 = option (i), build C11.

## Provenance of this document

The rulings below were delivered by the operator in chat on 2026-12-04 and are
transcribed here **without edit**. No wording, ordering or emphasis has been
changed by the agent. Where this document and the theory engineer's own text
could differ, the theory engineer's text governs; a transcription error would
be the agent's and not the theory engineer's.

The operator's message carried a trailing attachment marker
`Pasted text(20261204-104003).txt` at the end of section R4. **That attachment's
contents were not supplied to the agent and are not recorded here.** Nothing in
this document should be read as reproducing it.

Sections 1 and 2 are the theory engineer's text. Section 3 is the agent's, and
is labelled as such.

---

## 1. Formal theory engineer rulings

### R1. Role-as-a-type repair: ACCEPT

The distinction between an acceptance tolerance and an uncertainty bar is semantic, not numerical. Both can be positive, finite widths in the same units, and no defensible threshold separates them. Encoding the distinction in separate types is the correct fix.

One important limitation: a type proves what a value *claims to represent*. It does not prove that the stated basis is true, independent, or defensible. The type split fixes the category error; it does not establish provenance.

### R2. C8 floor-derived record: ACCEPT THE REFUSAL

`SOURCE_HAS_NO_UNCERTAINTY` is the correct result for the current fixture. Its floor is an acceptance threshold, not an estimate of achieved precision. The code must not turn one into the other.

A separately derived **MODEL/SYNTHETIC** uncertainty is legitimate for a synthetic test of the uncertainty-consumption path, provided it comes from an explicit noise or error model and is not the floor in disguise. It must remain labelled MODEL/SYNTHETIC, never MEASURED. The current fixture does not declare such an uncertainty, so its refusal should remain.

### R3. Does C7 require an uncertainty supplier?

**Ruling: option two, conditionally discharged.**

The isolated software defect is addressed: the contract distinguishes the two roles and rejects the prohibited floor. But the underlying requirement for an uncertainty with independent provenance and a defensible basis is not fulfilled merely by having a type and a `basis` field.

The report says no production supplier was found. The existing C1 propagated Type B declaration is not a measured source uncertainty, and the report itself says it is not used as the real-arm gate bar.

So the requirement to reject invalid bars is repaired. **Before C7 can be accepted on an actual source record, a suitable uncertainty supplier must exist.** That belongs to the later measurement qualification, not this isolated type-contract repair. C7 remains unpassed.

### R4. Next deliverable: C11

Choose **(i), build C11**.

C11 is the independent two-plane, single-field acquisition capability. C12 depends on C11 and also on a gamma supplier with stated uncertainty and a defined band.

After C11, the six architecture questions become the required C12 design package. They must be answered before C12 implementation and qualification. A further general defect sweep is not the next priority.

C11 implementation and software tests are authorised as the next work. This does **not** authorise a physical acquisition campaign or establish that C11 has passed.

---

## 2. Theory engineer message to the agent

TE v8 rulings, against `29fd161`:

**R1: ACCEPT.** Role-as-a-type is the correct disposition. No numeric bound can reliably separate acceptance tolerances from uncertainty bars when their ranges and units overlap. The type split prevents role confusion. It does not prove that a supplied basis is independently sourced or defensible.

**R2: ACCEPT THE CURRENT REFUSAL.** A floor-derived acceptance bar with no separately declared uncertainty must be refused with `SOURCE_HAS_NO_UNCERTAINTY`. A MODEL/SYNTHETIC uncertainty is admissible for a synthetic uncertainty-path test only when independently derived from an explicit synthetic error model. It must not be relabelled MEASURED or substituted for the floor.

**R3: OPTION TWO, CONDITIONALLY DISCHARGED.** The software admissibility defect is repaired. The independent-provenance uncertainty-supplier requirement remains outstanding for actual C7 use. A type and basis field do not establish the truth of the basis. The C1 declared Type B propagation is not a measured source uncertainty and does not discharge this condition. Before C7 can be accepted on an actual source record, a defensible supplier and its provenance must be provided. C7 remains unpassed.

**R4: NEXT DELIVERABLE IS (i), C11.** Build and specify the two-plane synchronized single-field acquisition path against the six R6 requirements. Provide its independent software-test evidence. Do not claim C11 passed merely because those tests are green, and do not begin a physical acquisition campaign.

After C11, submit the six architecture questions as the C12 design package. Resolve the equations, independent alpha/beta supply, conditioning, synthetic truth tests, and uncertainty propagation before implementing and qualifying C12.

No gate has passed. No measurement or physical capability is established.

**My assessment:** this is a useful architectural correction, not paperwork for its own sake. The agent has separated two concepts that the old interface conflated. The remaining gap is now visible: a trustworthy way to produce the uncertainty that the interface requires.

---

## 3. What these rulings change for the plan (agent's section, not the theory engineer's)

| ruling | consequence for the tree |
|---|---|
| R1 ACCEPT | `29fd161` needs no revisit. The role-as-a-type split stays as committed. |
| R2 ACCEPT THE REFUSAL | The C8 floor-derived record keeps refusing with `SOURCE_HAS_NO_UNCERTAINTY`. No synthetic uncertainty is to be added to that fixture. A MODEL/SYNTHETIC bar is admissible only from an explicit synthetic error model, and must stay labelled MODEL/SYNTHETIC. |
| R3 OPTION TWO | The uncertainty supplier is **out of scope for the current deliverable** and is scheduled into measurement qualification. C7 stays **unpassed** and must be reported as unpassed in every status line until an actual source record carries a defensible supplier. The repair of the admissibility defect is not a discharge of C7. |
| R4 = (i) | Next deliverable is C11: the independent two-plane, single-field acquisition capability, built and specified against the six R6 requirements, with independent software-test evidence. A physical acquisition campaign is **not** authorised. C11 is **not** passed by green tests. The six architecture questions become the C12 design package and must be answered before C12 is implemented or qualified. |

No gate has passed. No measurement or physical capability is established.
