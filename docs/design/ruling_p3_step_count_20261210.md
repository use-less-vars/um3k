# TE ruling of 2026-12-10: the P3 step count and the conditions before freeze

| Field | Value |
| --- | --- |
| Recorded by | The agent, transcribing the theory engineer's reply as relayed by the operator |
| Date of the ruling | 2026-12-10 |
| Author of the ruling | ChatGPT, acting as the independent theory engineer for this campaign |
| Governs | §10.1 of `docs/prereg/prereg_microstrip_lumped_load_v1.md` — the P3 step-count ladder, Option A, the additional-not-replacement clause and the empirical-sensitivity terminology |
| Authority | The text below is the reviewer's own, reproduced without editorial change. Where this file and the reviewer's original copy differ, the reviewer's copy governs; a correction is a separate dated ruling, never an edit to this one. |
| Filed because | `docs/design/defect_register.md` DR-70 recorded that §10.1 transcribed this ruling while no tag in §11.2 could denote a ruling and the ruling's text was nowhere in the tree |

## The question that was put to the reviewer

> P3 is defined as the same physics at a higher step count, but the count and stopping rule are unspecified. Is the proposed P3 = 4800 steps, with a conditional doubling to 9600 and a fixed 0.1353 rad/m failure bar, acceptable?

## The ruling, verbatim

# TE RULING — P3 step count and freeze conditions

**P3 proposal: ACCEPT WITH CONDITIONS.**

The preregistration must replace the unspecified higher step count with an explicit, deterministic procedure.

## 1. P3 step-count rule

Accept the proposed initial P3 run at **4800 steps**, twice the published P1 count of 2400.

Accept the proposed adaptive extension, subject to these exact rules:

1. Run P1 at 2400 steps.
2. Run P3 at 4800 steps, with all physical and numerical settings identical except the declared step count.
3. Calculate `D1 = |β(P1) − β(P3_4800)|`.
4. If `D1 ≤ 0.1353 rad/m`, stop. The P3 comparison satisfies its declared bar.
5. If `D1 > 0.1353 rad/m`, run the doubled configuration at 9600 steps.
6. Calculate `D2 = |β(P1) − β(P3_9600)|`.
7. If `D2 ≤ 0.1353 rad/m`, report both comparisons and use the 9600-step result as the final P3 value.
8. If `D2 > 0.1353 rad/m`, the freeze FAILS. Do not widen the bar, add another doubling, or select whichever result looks better.

The preregistration must specify that the comparison is absolute, in rad/m, and that equality with the bar satisfies the criterion.

The 9600-step extension is the maximum permitted extension under this rule.

## 2. Interpretation limitation

The quantity

`0.5 × |β(P1) − β(P3)|`

may be used as the preregistered step-count sensitivity contribution to the freeze uncertainty, provided the formula and selected P3 result are fixed in advance.

However, it is an empirical sensitivity estimate, not a rigorous bound on total numerical error.

Because the timestep remains unchanged, this experiment tests sensitivity to the simulation record length and settling. It does not establish temporal discretisation convergence.

The report must use that terminology. Any claim of time-step convergence requires a separate study varying the timestep while controlling the other relevant numerical parameters.

## 3. Conditions before freeze

The three implementation gaps identified by the agent must be closed before the preregistration is frozen:

- **P1 β handoff:** publish the actual `beta_two_wave` from the same `fit_beta` estimator specified by the preregistration. `loss_fit_two` from `fit_line` is not a substitute.
- **sigma_beta:** correct the stale declaration that it is absent. Identify the actual source, calculation, and provenance. Do not silently substitute another uncertainty estimate.
- **Geometry fingerprint:** validate against the expected, explicitly declared geometry, not merely hash whatever geometry is supplied. The writer must pass the expected geometry into the loader so that the mismatch refusal is exercised.

The geometry mismatch test must include a deliberately incorrect geometry and demonstrate that loading is refused.

## 4. Freeze decision

The three implementation fixes and the P3 rule must be reflected in the tracked preregistration and its generator/tests.

The resulting artefact must be regenerated, checked, hashed, and reviewed before it is locked.

**No P1/P2/P3 run is authorised by this ruling.**

Once these conditions are met, the agent may return the complete freeze candidate for TE review.

This text should be copied without editorial changes. Any later correction or clarification must be a separate, dated ruling, not an alteration to this historical artefact.
