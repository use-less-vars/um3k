| Field | Value |
| --- | --- |
| Title | TE ruling of 2026-12-12 — identifiability ablation (round 2): questions R1-R3 (verbatim capture) |
| What this is | a verbatim transcription into the durable tree of the theory reviewer's ruling, produced in response to a single request for ruling; captured, not edited |
| Filed | 2026-12-12 |
| Ruling date as written by the reviewer | 12 December 2026 — preserved exactly as the reviewer wrote it |
| Decision | as written in the body: R1 ACCEPT option (a); R2 ACCEPT option (a); R3 ACCEPT option (a) WITH CONDITIONS. Protocol v2 may be drafted. No acquisition and no host run authorised. This header does not summarise the conditions and is not a substitute for them — the body is the ruling. |
| Subject | the identifiability ablation result for the host measurement campaign and the three questions R1-R3 put to the reviewer, including the consequences the reviewer draws for protocol v2 |
| Request cited | the ruling's Scope line cites `te_request_2026_12_13_identifiability.md`. That filing was one day ahead on its date and was corrected and renamed to `docs/design/te_request_2026_12_12_identifiability.md` at commit `1ef0319`, which records the correction in a Date correction row. The two names are the same document; the reviewer's text is left citing the name it was given. |
| Source | `Pasted text(20261212-031219).txt` — the pasted chat text the workspace owner relayed, 2026-12-12 |
| content_bytes | 8951 — the byte count of the QUOTED REGION ONLY (the ruling body between the two boundary markers, exclusive of the markers); it does not cover this header table, the separator, the markers or the `## Filed text` heading |
| content_sha256 | 96fc908e7242f609594b9352cd2b4821f7b272900302ed4294b971ca4c1bdd9c — sha256 over the UTF-8 bytes of the QUOTED REGION ONLY, i.e. from the first byte of the `# TE ruling: identifiability ablation, round 2` line through the trailing newline of the final body line; it excludes this header table, the separator, the boundary markers and the `## Filed text` heading |
| Relayed by | chat text relayed by the workspace owner, 2026-12-12 — not the reviewer's original message bytes |
| Capture statement | This file is a verbatim capture, not an editorial product. The body below is reproduced character for character from the text the owner relayed. Nothing in it has been corrected, reworded or reflowed. ONE DISCLOSED DEPARTURE: the relay carried the transfer marker `Pasted text(20261212-031219).txt` inline at the end of the covering summary, mid-text; it is recorded in this Source row instead of being left inside the quoted region, because it is a transport artefact and not reviewer prose. That is the only byte of the relay that is not reproduced in place. |
| Authorship note | The quoted region opens with the relay's own two-line covering summary (a heading and a three-sentence precis) before the reviewer's numbered ruling begins. Both are reproduced as relayed; the relayed text does not distinguish who wrote the covering summary, so this file does not either. |
| Relay status | **RELAY.** This text was received as pasted chat text and relayed by the workspace owner on 2026-12-12. It is not the reviewer's original message bytes and not their serialized output. Under this project's invariant 24 that makes this document a RELAY, not an original. It is a faithful transcription of what the owner relayed, and the owner has confirmed that this text is the reviewer's response to the filed request; it still cannot be verified against the reviewer's own output bytes — see the open defect DR-70, which exists precisely because a relay was once treated as an original. |
| Non-ASCII content | **EXPECTED, NOT A DEFECT.** The quoted region holds U+2014 — 4, U+2013 – 2. These are the reviewer's characters: the four em dashes sit in the `# TE RULING` heading and the three `## R1`/`## R2`/`## R3` headings, the two en dashes in `R1–R3` and `13.5–14.6 cells`. The project's ASCII convention governs our own prose, not a filed quotation: do not ASCII-normalise, rewrap or correct the quoted region. |
| Trailing whitespace | three lines of the quoted region end with two spaces, being markdown hard line breaks on the reviewer's three-line signature block (`**Ruling date:**`, `**Scope:**`, `**Decision:**`). Chat transport strips trailing whitespace, so their position is a reconstruction, not an observation: the relay as received could not distinguish them from plain line starts. They are kept because markdown needs them for the three lines to render as separate lines, and this row records that they are reconstructed rather than preserved. |

---

## Filed text

<<<VERBATIM RULING BEGINS>>>
# TE ruling: identifiability ablation, round 2

**All three questions decided.** The key result is that increasing the number of line lengths does not recover \(\beta\) when every length has an independently free offset. A common, externally declared reference plane changes that identifiability result, but it is a prior, not a measurement.

# TE RULING — host measurement campaign: identifiability ablation

**Ruling date:** 12 December 2026  
**Scope:** Three questions R1–R3 in `te_request_2026_12_13_identifiability.md`.  
**Decision:** R1 ACCEPT (a); R2 ACCEPT (a); R3 ACCEPT WITH CONDITIONS (a).  

This ruling does not reopen the 12 December round-1 decisions. It does not authorise acquisition, a physical run, or a new numerical threshold.

The reported identifiability results are accepted as the basis for these decisions. The underlying 1092-line supporting note and 479-line run log have not been independently inspected in this review; the numerical claims below are therefore attributed to the supplied request.

## R1 — Is bounded-delta dead as a prior, or may it be used to declare beta estimable?

**RULING: ACCEPT OPTION (a). Bounded-delta is rejected as a route to data-identifiability.**

A one-cell bound on the per-length offsets does not restore identifiability of beta.

The reported measurement map has a beta-scaling null direction when offsets are free. The direction persists at every tested length count, N = 1 to 9, in both parameterisations.

The reported bounded-fit ablation does not rescue the situation:

- The multi-start spread of beta increases by 0.9%, 3.4% and 4.2% in the three tested cases.
- The fitted residual rises, substantially in the reduced parameterisation.
- Between zero and two offsets become pinned at the imposed bound.
- The required offset movement for the reported beta-scaling perturbation is 13.5–14.6 cells, so the one-cell bound excludes the corresponding solution.

A constraint that excludes the true solution and forces fitted offsets onto a boundary is not evidence that the data have identified beta.

**Consequences:**

1. No campaign document may claim that a one-cell offset bound makes beta estimable.
2. The bounded-fit numbers remain in the supporting note as a negative result.
3. They may be described as prior-constrained fits, but not as measured beta estimates with data-derived uncertainty.
4. No bounded-delta result may be used to justify a complex DUT reflection claim.

The conclusion is specific to the tested bound and model. This ruling does not claim that every possible physically justified prior is invalid.

## R2 — Is magnitude-only Gamma_DUT publication acceptable?

**RULING: ACCEPT OPTION (a). Magnitude-only publication is admissible. Phase is withheld.**

The reported ablation supports a worst-case magnitude sensitivity of no more than 0.56% under its declared perturbation.

That perturbation scales alpha and beta together while holding the loss tangent alpha/beta fixed. This qualification must accompany the published bound.

The bound is therefore a conditional model-sensitivity result. It is not a statistical confidence interval, an unconditional physical uncertainty bound, or proof of solver accuracy.

The supporting result also reports that, if alpha is instead held fixed, the pinned-plane magnitude damage is zero in the tested ablation while phase changes. This reinforces the need to state the perturbation model rather than presenting 0.56% as a universal bound.

**Publication requirements:**

- Publish `|Gamma_DUT|` with its declared bound of no more than 0.56%.
- State explicitly that the bound applies to the alpha-and-beta co-scaling ablation.
- Withhold the phase.
- Do not publish a complex Gamma_DUT by combining an estimated magnitude with an unsupported phase.
- Do not encode the withheld phase as zero.
- Do not imply that magnitude-only publication establishes a complete complex S-parameter.

This decision selects magnitude as the current deliverable. A future complex deliverable requires a separately admissible beta and reference-plane treatment.

## R3 — Is one externally declared reference plane acceptable?

**RULING: ACCEPT OPTION (a), WITH CONDITIONS.**

One externally declared reference plane is admissible as a prior that constrains the measurement map.

It must be described as a declaration, not as a measurement.

The reported shared-offset result has one remaining null direction, associated with the offset gauge rather than beta. The request reports beta recovery in noiseless synthetic fits to between 1.6e-14 and 3.6e-13 from every tested start.

This establishes conditional identifiability under the shared-plane parameterisation. It does not establish that the real physical setup satisfies that parameterisation.

### Conditions

1. The reference plane must be declared independently of the campaign measurements and independently of the fitted beta.
2. Its coordinate and definition must be fixed before acquisition.
3. The same physical reference-plane convention must apply to every line length.
4. The model must use one genuinely shared offset. It must not replace physically independent per-length offsets with one shared variable merely to obtain a full-rank system.
5. The declaration, its source and its uncertainty must be recorded in the protocol.
6. No plane may be adjusted after observing results to improve residuals, fit stability or agreement with a preferred beta.
7. Reports must say **beta identifiable conditional on the declared common reference plane**, not beta independently measured without a prior.

The remaining gauge must also be described. The request reports a residual magnitude dependence of up to the stated `exp(2 alpha delta)` factor and states that DUT phase is referred to the declared plane. The declared plane therefore remains part of the quantity's definition.

If the physical test pieces do not share the declared offset convention, the free-offset model applies again and beta is unidentifiable. In that case, the campaign must not publish beta or a complex DUT reflection from this route.

### Interaction with R2

R3 permits a conditional beta-identification route. It does not override R2.

The current campaign deliverable remains magnitude-only, with phase withheld. A future protocol may seek a complex deliverable using the declared-plane prior, but it must explicitly review and freeze that claim.

## Consequences for protocol v2

The protocol may now be drafted on the following basis:

- The one-cell bounded-offset prior is not an admissible beta-identification route.
- The current published DUT reflection is magnitude-only, with the conditional 0.56% model-sensitivity bound.
- One externally declared common reference plane is an admissible conditional prior for beta, subject to the physical common-offset conditions above.
- Phase remains withheld in the current deliverable.
- The free-offset model must not be presented as identifying beta, regardless of how many lengths are added.

The known-termination reachability limitation in the supporting note must also be respected. A PEC boundary placed behind the six-cell absorbing layer does not become an observable modal short merely because the outer wall is PEC. No such run may be used as a known `Gamma = -1` calibration standard at this geometry without a demonstrated, physically reachable termination.

The earlier conditional code-change authorisation is not a finding that this particular far-wall arrangement provides a usable calibration standard.

## Freeze and execution

These decisions permit the successor protocol to be drafted and returned for review.

They do not freeze it.

The revised protocol must state the selected deliverable, the common-plane prior and its physical basis, the conditions under which beta may be quoted, and the limitations on phase. Its matrix and analysis must be consistent with those decisions.

The protocol must then be reviewed, frozen, hashed and committed before acquisition.

**Final status: R1 ACCEPT (a); R2 ACCEPT (a); R3 ACCEPT WITH CONDITIONS (a). Protocol v2 may be drafted. No acquisition or host run is authorised.**

## What this changes

The campaign now has a defensible current deliverable: **magnitude-only DUT reflection, with phase explicitly withheld**.

There is also a potential route to beta through a common externally declared reference plane. But the declaration must correspond to the real geometry and be established independently. It cannot be used as a mathematical shortcut to make a rank-deficient measurement appear complete.

One administrative correction: the request's metadata says it was filed on **13 December 2026**, while the current date is **12 December 2026**. Please correct or explain that date before filing the ruling as a dated record.

**No run is authorised.** The next step is protocol v2, incorporating these three decisions and the previous round-1 conditions.
<<<VERBATIM RULING ENDS>>>
