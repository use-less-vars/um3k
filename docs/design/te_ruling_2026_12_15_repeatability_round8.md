# TE ruling of 2026-12-15 -- repeatability evidence, round 8: questions Q1-Q6 (verbatim capture)

| Field | Value |
| --- | --- |
| Title | TE ruling of 2026-12-15 -- repeatability evidence, round 8: questions Q1-Q6 (verbatim capture) |
| Ruling date | 2026-12-15 |
| Reviewer | TE - theory/identifiability |
| Scope | Q1-Q6 of `docs/design/te_query_round8_paired_resolution_basis_2026_12_15.md` |
| Overall decision | ACCEPT WITH CONDITIONS the paired closure difference as the primary measurement object; REJECT any assumption that session variation cancels when the closures are subtracted; ACCEPT WITH CONDITIONS paired mesh steps as finite-grid resolution diagnostics; REJECT transfer of a uniform-fill control threshold to physical boxes without direct supporting evidence; NOT YET ASSESSABLE for a numerical T_id; ACCEPT IN PRINCIPLE a two-session, paired acquisition subject to a frozen preregistration |
| Solver-physics change | NOT AUTHORISED |
| Further acquisition | ACCEPTED IN PRINCIPLE, NOT AUTHORISED -- a complete preregistration must be committed, hashed and reviewed before execution |
| Publication | BLOCKED |
| Status | BINDING |

---

## Filed text

The complete text of the reviewer's response is reproduced below without edit. Where the reviewer's text and the packet disagree, the reviewer's text governs.

<<<VERBATIM RULING BEGINS>>>
## TE review: round 8

**Overall ruling: ACCEPT the paired-quantity approach. \(T_{\mathrm{id}}\) remains NOT YET ASSESSABLE.**

The new sensitivity study establishes an important fact: the session offset does not cancel exactly when the two closure results are subtracted. Three of eleven paired closure-gap rows change between baseline and repeat generation, by approximately \(0.78\times10^{-10}\) to \(1.96\times10^{-10}\ \mathrm{rad/m}\). The other eight are unchanged. 

That resolves one conceptual question: **common-mode cancellation must not be assumed. The paired closure difference itself must be measured.** The study does not yet provide a numerical floor. It reports 77 derived quantities, 71 determined, with 16 non-zero changes and six not determined because required records are absent. 

The key distinction is between measuring an empirical sensitivity of the paired result and proving an upper bound on its error. The former is now achievable. The latter is not established by the current record.

# Theory Engineer ruling: round 8
**Date:** 2026-12-15  
**Scope:** Configuration matching, common-mode cancellation, paired resolution evidence, configuration coverage, missing records, and a prospective acquisition design.

## Overall disposition

- **ACCEPT WITH CONDITIONS** the paired closure difference as the primary measurement object.
- **REJECT** any assumption that session variation cancels when the closures are subtracted.
- **ACCEPT WITH CONDITIONS** paired mesh steps as finite-grid resolution diagnostics.
- **REJECT** transfer of a uniform-fill control threshold to physical boxes without direct supporting evidence.
- **NOT YET ASSESSABLE** for a numerical \(T_{\mathrm{id}}\).
- **ACCEPT IN PRINCIPLE** a two-session, paired acquisition as the next evidence-producing experiment, subject to a frozen preregistration. This ruling does not authorise execution.

The target remains

\[
\Delta\beta_{\mathrm{closure}}(c)
=\beta_{\mathrm{pec\_box}}(c)-\beta_{\mathrm{open}}(c),
\]

where \(c\) denotes the complete configuration other than closure.

## Q1. What makes a pair configuration-matched?

**Ruling: ACCEPT the strict specification match in Q1.1. Same-session production is an additional evidence-quality requirement, not part of the mathematical definition of configuration matching.**

A valid pair must have identical values for every specification field other than `spec.closure`. In particular, it must have the same:

- W and H, and therefore the same box geometry;
- dx and discretisation settings;
- \(\epsilon_r\);
- substrate, strip, and all other material and geometric parameters;
- solver options, mode-selection rules, and relevant numerical settings.

The two closure conditions must be applied to that same box. Merely having similar dimensions or nominally equivalent settings is insufficient.

For the **primary paired-resolution evidence**, both members of the pair must also be produced in the same recorded execution session and environment. This controls the observed session association without assuming it cancels.

Pairs assembled from different producing sessions:

- may be retained as historical evidence;
- may be used for a baseline-to-repeat sensitivity analysis;
- are not primary configuration-matched resolution evidence unless session provenance is established and the cross-session effect is explicitly evaluated.

A pair can therefore be configuration-matched in its specifications while still being unsuitable as the primary measurement of the paired resolution basis.

## Q2. Common-mode cancellation

**Ruling: common-mode cancellation is not an assumption. It must be measured, and it has already been shown not to be exact.**

The sensitivity study reports three paired closure-gap changes and eight unchanged rows. The three changed values are:

\[
\begin{aligned}
+7.80744358\times10^{-11},\\
+1.01550768\times10^{-10},\\
-1.95541361\times10^{-10}
\end{aligned}
\qquad \mathrm{rad/m}.
\]

The changes are consistent with partial cancellation in some cases, but they directly disprove a general exact-cancellation assumption.

**Q2.2: ACCEPT the threshold-evidence approach based on the paired quantity itself.**

The permitted statement is:

> The closure-paired session difference is measured directly. Session-associated variation cancels exactly in some tested pairs, but not in all. No common-mode cancellation is assumed in the resolution assessment.

**Q2.3: If cancellation is not assumed, the resolution object is the complete paired observable.**

Measure \(\Delta\beta_{\mathrm{closure}}\) directly at each configuration, mesh level, and session. Do not construct it by separately assigning independent error estimates to the two beta values and presuming cancellation.

## Q3. What is the resolution evidence?

**Ruling: ACCEPT candidate (a) as the primary finite-grid diagnostic. Candidates (b) and (c) are separate investigations, not substitutes for it.**

### (a) Paired mesh steps: ACCEPT

At a fixed configuration, define

\[
M_{s,1}(c)
=\Delta\beta_{s,c}(0.2)-\Delta\beta_{s,c}(0.4),
\]

\[
M_{s,2}(c)
=\Delta\beta_{s,c}(0.1333)-\Delta\beta_{s,c}(0.2),
\]

where \(s\) identifies the production session.

These are directly measured changes in the target quantity. They avoid the unsupported assumption that errors in the two closures cancel.

They are **mesh-sensitivity measurements**, not automatically bounds on the error at the finest mesh. A small final step is evidence of stability over that step, not proof of convergence to the continuum value.

### (b) Paired dx-ladder extrapolation: NOT AUTHORISED AS A GOVERNING MODEL

A fitted dx law would be a new model with its own assumptions and validation requirements. The rejection of `a + b/W` for width dependence does not mathematically prohibit a dx model, but it does prohibit treating a new functional form as self-justifying.

No extrapolation to \(dx\rightarrow0\) is admitted under this ruling. The three-level ladder is to be reported as measured finite-grid evidence.

A later proposal for a dx extrapolation would need its own registered form, independent justification, and held-out test. Do not fit candidate forms to this acquisition and then select the most favourable one.

### (c) Paired box-boundary perturbation: DEFER

Moving the box boundary measures a different sensitivity: dependence on the computational-domain boundary. It is not a mesh-refinement measurement.

It may become necessary if the intended claim includes robustness to box placement or boundary location. It is not part of the minimum mesh/session resolution experiment defined here.

### What can become a threshold?

The acquisition should produce a configuration-specific **paired mesh/session sensitivity record**. It must preserve the paired differences and the two mesh increments separately.

A maximum observed step, a sum of steps, or a quadrature combination is not automatically a valid error bound. The present evidence does not justify any of those as a universal threshold rule.

For a future operational empirical threshold, the aggregation rule must be frozen before acquisition and explicitly labelled empirical. It may support wording such as “not resolved above the measured paired mesh/session variation.” It must not be described as a rigorous upper bound on continuum error.

A claim of a true numerical error bound would require further evidence beyond this finite set of observations.

## Q4. Which configurations require the basis?

**Ruling: REJECT transfer from the uniform-fill control to the physical boxes as an established fact. Use configuration-specific evidence for any classification.**

### Uniform-fill control

The uniform-fill box is an appropriate identity control for its own specified configuration. The six control combinations in the packet cover \(\epsilon_r=1.0\) and \(4.4\), each at dx values 0.4, 0.2, and 0.1333 mm.

They may establish the observed closure-pair behaviour at those control configurations. They do not automatically establish the resolution of physical-box comparisons.

The control discrepancy at \(\epsilon_r=1.0\), dx = 0.1333 mm, remains a control result requiring investigation. It must not be absorbed into a larger floor simply to make the result classify as unresolved.

### Physical boxes

A threshold used to classify a physical-box closure difference requires paired resolution evidence at that physical configuration, or an independently validated transfer rule. No such transfer rule is supplied.

The fact that physical-box gaps are much larger in magnitude than the control gaps does not establish that the control resolution threshold transfers to them. The numerical sensitivity of the paired observable may depend on configuration.

Accordingly:

- If all 11 physical closure-gap configurations are to receive a resolved/unresolved classification, the basis must cover all 11.
- If the immediate question is restricted to the three configurations whose paired differences changed between baseline and repeat generation, the basis may be restricted to those three, but its conclusions apply only to those three.
- The eight unchanged pairs do not thereby acquire a general resolution guarantee.

Do not publish one grid-wide \(T_{\mathrm{id}}\) from a control-box measurement.

## Q5. Missing records and number of repeats

**Ruling: the dx = 0.2 to 0.1333 mm step is required for a basis that claims to cover the finest recorded mesh. W = 25.6 mm is not required unless a conclusion is intended to cover that width.**

The repeat selection has neither dx = 0.1333 mm nor W = 25.6 mm records. The six undetermined quantities must remain undetermined.

For the proposed three-level mesh diagnostic, use:

\[
dx\in\{0.4,\;0.2,\;0.1333\}\ \mathrm{mm}.
\]

A dx = 0.4 to 0.2 comparison alone does not establish sensitivity over the final 0.2 to 0.1333 step.

W = 25.6 mm is outside the present target domain of the 11 selected closure-gap configurations. It should not be added merely because the width exists elsewhere in the campaign. If a later claim includes W = 25.6 mm, that configuration must be added explicitly.

### Number of production sessions

**Require two independently launched, fully recorded session blocks.**

Each block must produce both closures at every included configuration and mesh level. Thus, for each included configuration and dx, the two closure cases form a same-session pair.

One solve per closure per dx per session is sufficient for this deterministic sensitivity study. Do not add three nominal repeats within a session and call them independent samples. The previous r1/r2/r3 phases were bit-identical and do not provide three independent observations of session variation.

Two new session blocks are required because the historical baseline lacks the provenance needed to serve as a controlled session block. A single new block would give paired mesh steps but would not measure the variation of the paired quantity between controlled sessions.

Two sessions still provide a limited empirical comparison, not a statistical guarantee over all future sessions.

## Q6. Use of the threshold and prospective acquisition

### Q6.1 Interpretation

**Ruling: ACCEPT WITH CONDITIONS.**

Once a valid, independently established \(T_{\mathrm{id}}(c)\) exists, the intended reporting distinction is:

\[
|\Delta\beta_{\mathrm{closure}}(c)|\leq T_{\mathrm{id}}(c)
\]

means:

> No closure difference resolved above the stated identity-resolution threshold at this configuration.

A gap exceeding the threshold is a result, not a test failure:

> A closure difference is resolved above the stated identity-resolution threshold at this configuration.

Neither statement means that the closures are mathematically identical or that all numerical error has been bounded. The threshold must be labelled according to the evidence that supports it.

### Q6.2 Investigation of the anomalous control gap

If the \(6.575405109288113\times10^{-9}\ \mathrm{rad/m}\) control gap exceeds a threshold established independently, investigate the control rather than enlarging the threshold.

The investigation should establish:

1. Both records have exactly matching specifications apart from closure.
2. The two records were produced within the same recorded session and environment.
3. The mode-selection and candidate fields agree as required by the frozen control specification.
4. The result reproduces in the second session.
5. The paired mesh sequence shows whether the discrepancy changes, persists, or reverses with refinement.

If the gap persists, retain it as a resolved control discrepancy. The identity-control expectation has not been met at that configuration. Do not erase it by raising \(T_{\mathrm{id}}\).

### Q6.3 Minimum acquisition I would accept as a future preregistered proposal

There are two legitimate scopes. They must not be conflated.

**Scope A: classify all 11 physical closure-gap configurations.**

Include all 11 exact configurations enumerated from the committed sensitivity CSV. For each one, obtain:

- `open` and `pec_box` results;
- dx = 0.4, 0.2, and 0.1333 mm;
- one complete same-session closure pair at every dx;
- two independently launched, environment-recorded session blocks.

This is the minimum coverage for applying a per-configuration result to all 11. It does not create a universal threshold for other boxes.

**Scope B: resolve only the three configurations that exhibited non-cancelling session variation.**

The same paired three-level, two-session design may be limited to those three configurations. Any resulting empirical sensitivity assessment applies only to those configurations. It cannot be transferred to the other eight.

**Control arm:** include the six uniform-fill control combinations, namely \(\epsilon_r=1.0\) and \(4.4\), each at dx = 0.4, 0.2, and 0.1333 mm, with both closures in each of the two session blocks. This tests the identity-control behaviour and directly revisits the anomalous fine-mesh control gap. It does not substitute for the physical-box measurements in Scope A.

### Preregistration and data acceptance criteria

Before any acquisition, the plan must freeze:

1. The exact configuration list and specification fields that must match.
2. The two session blocks, execution environment, numerical libraries, thread settings, and production provenance to record.
3. The closure-pair execution and retention rules.
4. The paired quantity and the two paired mesh-step definitions above.
5. The separate reporting of mesh changes and session changes.
6. The handling of missing, failed, or mismatched records.

The data are admissible only if every required pair is complete, all non-closure specification fields match, and both session blocks retain their raw records and provenance.

For each configuration, report the two session-specific values of \(\Delta\beta_{\mathrm{closure}}\), both paired mesh increments, and the difference between session-specific paired results at each dx.

**Acceptance criterion:** the acquisition passes as a complete paired-resolution evidence set only if every preregistered pair and provenance requirement is satisfied. It supports a stable empirical resolution assessment only where both sessions show a consistent refinement trend and the finest-step changes and session difference are reported. If the trend changes sign, grows, or differs materially between sessions, that configuration receives **NOT YET ASSESSABLE**, not a widened threshold.

The numerical \(T_{\mathrm{id}}\) is not to be selected after seeing the results by choosing the largest, smallest, or most convenient observed value. The acquisition supplies the evidence for a subsequent threshold ruling. The threshold-formation rule itself must be frozen before that acquisition if the intention is to calculate it automatically.

**No run is authorised by this round-eight ruling.** A complete preregistration implementing the selected scope must be submitted and reviewed before execution.

## Final restrictions

1. Configuration matching requires exact agreement in every specification field except closure.
2. Same-session pairing is required for primary resolution evidence.
3. No exact common-mode cancellation is assumed.
4. The paired closure difference, not separate beta errors, is the target observable.
5. Paired mesh steps are accepted as finite-grid diagnostics, not continuum error bounds.
6. No dx extrapolation model or box-boundary correction is admitted.
7. No uniform-fill threshold may be transferred to physical boxes without independent validation.
8. No universal \(T_{\mathrm{id}}\) is frozen.
9. Use two controlled session blocks, with each closure pair produced within its session.
10. The full 11-configuration scope requires evidence for all 11; a three-configuration study supports only those three.
11. Include W = 25.6 mm only if a stated conclusion is intended to cover it.
12. The six control combinations must be retained as controls, including the anomalous \(\epsilon_r=1.0\), dx = 0.1333 mm result.
13. No solver run is authorised until a scope-specific preregistration is committed, hashed, and reviewed.

### The engineering decision now

Round 8 has resolved the design of the measurement object: it is the paired closure difference, measured within matched configurations and sessions. It has **not** resolved the numerical threshold itself.

My recommendation is to avoid a 17-configuration campaign by default. First decide the claim scope: all 11 physical rows, or only the three affected rows. The six uniform-fill controls remain a separate control arm. That gives the next preregistration a bounded scientific purpose instead of turning it into another open-ended convergence campaign.
<<<VERBATIM RULING ENDS>>>
