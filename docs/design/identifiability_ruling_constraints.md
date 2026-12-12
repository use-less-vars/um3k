| Field | Value |
| --- | --- |
| Title | Identifiability ruling constraints - derived checklist (not authoritative) |
| Status | DERIVED. NON-AUTHORITATIVE. |
| Derived from | `docs/design/te_ruling_2026_12_12_identifiability_ablation_r1_r3.md`, the verbatim capture of the theory reviewer's ruling of 2026-12-12 on questions R1, R2 and R3 |
| Authority | This file is derived from that ruling and is not authoritative. On any disagreement between this file and the ruling, the ruling file governs. |
| Derived on | 2026-12-12, by the orchestrator |
| What it is for | a reviewer reads each numbered item and records yes or no; a "no" is a defect against the ruling, not against this file |
| What it must not become | a source of requirements in its own right. Nothing here adds to, strengthens or weakens the ruling. Where this file and the ruling differ in strength, the ruling's strength applies. |

---

## 1. Claims that may not be made

1. No campaign document claims that a one-cell offset bound, or any bound on the per-length offsets, makes beta data-identifiable.
2. Bounded-fit results are described only as prior-constrained fits, and never as measured beta estimates carrying data-derived uncertainty.
3. No complex DUT reflection claim rests on a bounded-delta result.
4. The free-offset model is not presented as identifying beta at any number of line lengths.
5. Where the supporting note reports that the multi-start spread of beta is "unchanged to within" some amount under the bound, the direction is stated too: imposing the bound made the spread larger, by 0.9 %, 3.4 % and 4.2 % in the three tested cases.
6. The R1 conclusion is stated as specific to the tested bound and model, and is not widened into a claim that every physically justified prior is invalid.

## 2. Publication

7. The published magnitude is accompanied by its worst-case sensitivity bound of no more than 0.56 %, quoted in the same document rather than by cross-reference.
8. Every statement of that bound names the perturbation model that produced it: alpha and beta scaled together while the loss tangent alpha/beta is held fixed.
9. The alpha-fixed variant is stated alongside: with alpha held fixed, the pinned-plane magnitude damage is zero in the tested ablation while the phase changes.
10. Phase is withheld from the deliverable.
11. No complex Gamma is formed by combining an estimated magnitude with a phase that is not supported.
12. The withheld phase is never encoded as zero, or as any other numeric placeholder, in a table, figure or data file.
13. Nothing in the document implies that magnitude-only publication establishes a complete complex S-parameter, or that a complex S-parameter was measured.
14. The bound is never called a statistical confidence interval, an unconditional physical uncertainty bound, or a proof of solver accuracy.

## 3. The declared reference plane

15. The reference plane is declared independently of the campaign measurements and independently of the fitted beta.
16. The plane's coordinate and definition are fixed in writing before acquisition.
17. The same physical reference-plane convention applies to every line length.
18. The model uses one genuinely shared offset, and physically independent per-length offsets are not replaced by one shared variable merely to obtain a full-rank system.
19. The declaration, its source and its uncertainty are recorded in the protocol.
20. No plane is adjusted after results are seen, whether to improve residuals, fit stability or agreement with a preferred beta.
21. Reports say "beta identifiable conditional on the declared common reference plane".
22. Reports never say, or imply, that beta was independently measured without a prior.
23. The declared plane remains part of the definition of the published quantity: the residual magnitude dependence of up to the stated exp(2 alpha delta) factor is declared, and DUT phase is referred to the declared plane.
24. If the physical test pieces do not share the declared offset convention, the free-offset model applies, beta is unidentifiable, and neither beta nor a complex DUT reflection is published from that route.
25. R3 does not override R2: the current deliverable remains magnitude-only with phase withheld, and any future complex deliverable reviews and freezes that claim explicitly.

## 4. Termination and calibration

26. No run with a PEC boundary behind the six-cell absorbing layer is described as, or treated as, an observable modal short.
27. No such run is presented as a known Gamma = -1 calibration standard at this geometry without a demonstrated, physically reachable termination.
28. The earlier conditional code-change authorisation is never cited as a finding that this far-wall arrangement provides a usable calibration standard.

## 5. Process

29. Protocol v2 states the selected deliverable, the reference-plane prior and its physical basis, the conditions under which beta may be quoted, and the limitations on phase, and its matrix and analysis are consistent with those.
30. Protocol v2 is reviewed, frozen, hashed and committed before any acquisition.
31. No acquisition and no host run is claimed as authorised by this ruling.

## Precedence

This file is a derived checklist. The ruling it is derived from, `docs/design/te_ruling_2026_12_12_identifiability_ablation_r1_r3.md`, governs on any disagreement, including disagreement about what is required, about how strong a prohibition is, or about whether an item belongs here at all. If this file is ever found to say more or less than the ruling, the ruling is correct and this file is to be corrected.
