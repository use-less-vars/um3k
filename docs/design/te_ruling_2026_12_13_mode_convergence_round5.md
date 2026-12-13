| Field | Value |
| --- | --- |
| Title | TE ruling of 2026-12-13 — mode-convergence campaign, round 5: questions Q14-Q18 (verbatim capture) |
| Ruling date | 2026-12-13 |
| Reviewer | TE - theory/identifiability |
| Scope | Q14-Q18 of docs/design/te_query_round5_interaction_term_2026_12_14.md |
| Overall decision | ACCEPT FINITE-GRID OBSERVATIONS WITH CONDITIONS. REJECT CURRENT ASYMPTOTIC AND PUBLICATION CLAIMS. |
| Solver-physics change | NOT AUTHORISED |
| Further acquisition | NOT AUTHORISED by this ruling; requires a committed run plan first |
| Publication | BLOCKED |
| Status | BINDING |

---

## Filed text

The complete text of the reviewer's response is reproduced below without edit. Where the reviewer's text and the packet disagree, the reviewer's text governs.

<<<VERBATIM RULING BEGINS>>>
I've read the agent's complete round-five packet. This is substantial numerical work, and it has uncovered something important: **the width-height interaction is real in the sampled grid, but the extrapolation to infinite width is not yet defensible.**

My overall decision is to accept the finite-grid measurements as descriptive evidence, reject the proposed asymptotic claims for publication, and require consistent mesh and height corrections before releasing a central value.

## First, what actually ran

The terminal log shows one invocation of `run_mode_convergence.py` executing six remaining cases. It took **2,336.3 seconds, approximately 39 minutes**, and finished with 56 successful records, zero errors and two previously budget-skipped cases.

The two longest individual cases were:

| Case | Runtime |
|---|---:|
| Open, W = 25.6 mm, H = 8.8 mm | 1,024 seconds |
| PEC box, W = 25.6 mm, H = 8.8 mm | 858.4 seconds |

The separate ten-record extension estimated at approximately 6.2 hours is still queued, not executed.

I distinguish those actual computations from the subsequent interaction analysis, which the packet identifies as read-only re-analysis.

# Q14–Q18: TE decisions

## The decisive numerical findings

Three issues change how I assess the proposed conclusions.

**First, the open interaction is not monotonically decelerating across all five intervals.** Its magnitude increases from 0.47456 to 0.87859 rad/m before decreasing across the remaining intervals. The cumulative interaction is monotonic, but the individual increments are not. That weakens the justification for a geometric tail inferred from the complete sequence.

**Second, the two open deficit estimates do not differ by more than both quoted half-widths.** Their central values differ by:

\[
|3.306118509-3.055290590|
=0.250827919\ \text{rad/m}.
\]

The direct half-width is 0.298313446 rad/m, and the indirect half-width is 0.096038756 rad/m. The difference exceeds the indirect half-width, but is smaller than the direct one. The packet's contrary statement needs correction.

**Third, the proposed central value mixes correction bases.** The route-D correction changes its position relative to the six-route median, and the PEC-box corrected result lies outside the previously quoted ±1 rad/m band. This is a publication problem, not something a wider error bar automatically repairs.

## Formal ruling

# TE RULING — mode-convergence campaign, round 5

**Ruling date:** 13 December 2026  
**Scope:** Q14–Q18 in `te_query_round5_interaction_term_2026_12_14.md`  
**Overall decision:** ACCEPT FINITE-GRID OBSERVATIONS WITH CONDITIONS. REJECT CURRENT ASYMPTOTIC AND PUBLICATION CLAIMS.

No solver-physics change is authorised. No result is frozen or released by this ruling.

## Q14 — Is the interaction separable, and is a geometric tail admissible?

### Q14(a): interpretation of the two closures

**RULING: NOT YET ASSESSABLE as a claim about expected asymptotic physics or convergence to a common limit.**

The mixed differences are direct evidence of width-height interaction on the sampled grid.

For the open closure, all five mixed differences are negative. For PEC box, the first is positive and the subsequent four are negative.

These are distinct measured patterns. They establish that the interaction is not zero over the sampled domain and that its behaviour depends on the boundary closure.

They do not establish why the two patterns differ. In particular, they do not prove either:

- that the open and PEC-box interactions are behaving exactly as expected physical asymptotics; or
- that the two closures cannot converge to the same limiting result.

Finite-width boundary effects, crossover behaviour and closure-specific effects remain possible explanations.

**Permitted description:** the interaction is measured and closure-dependent over the sampled width range.

Do not describe the sign patterns as proof of the limiting physics.

### Q14(b): open-closure geometric tail

**RULING: REJECT as a governing extrapolation. ACCEPT as a diagnostic model only.**

The measured sequence is:

`0.47456, 0.87859, 0.73279, 0.44623, 0.34721`

in absolute magnitude.

The first interval increases relative to the second. Therefore, the statement that the five increments monotonically decay is not correct, even though the cumulative interaction grows monotonically in magnitude.

The geometric estimate:

- limit: −3.2331518155 rad/m;
- ratio: 0.3890531670;
- remaining tail: −0.3537700724 rad/m;

may remain in the analysis record as a model-dependent diagnostic.

It is not an admitted measurement of the infinite-width interaction and must not determine a published central value or uncertainty band.

The interaction must be reported as a measured function of W over the sampled domain.

### Q14(c): PEC-box refusal

**RULING: ACCEPT the refusal. LIMIT ITS INTERPRETATION.**

The five PEC-box increments change sign. The geometric-tail procedure's refusal to produce a direct limit is the correct outcome under its sign-consistency requirement.

However, that refusal does not demonstrate that the physical interaction grows indefinitely or cannot converge.

It means that the selected geometric-tail model cannot be justified from these increments.

Retain the finite-grid interaction values. Report no admissible PEC-box geometric tail.

## Q15 — Which deficit limit is the object to quote, and with what bar?

### Q15(a): the target quantity

**RULING: ACCEPT the finite-width deficit D(W) as the current reportable object. REJECT an established infinite-width deficit limit.**

The sampled values of D(W) are valid observations at their stated grid configurations.

The two extrapolation routes do not establish a sufficiently supported common limiting value.

For the open closure, the direct route gives:

\[
3.306118509\pm0.298313446\ \mathrm{rad/m}
\]

and the indirect paired route gives:

\[
3.055290590\pm0.096038756\ \mathrm{rad/m}.
\]

Neither is independently validated as the infinite-width answer.

For PEC box, the direct route is refused, while the indirect route gives a negative diagnostic estimate. It is not an independently established limit.

### Q15(b): route selection

**RULING: SELECT NEITHER AS THE GOVERNING LIMIT.**

The indirect route is not preferred merely because its reported spread is narrower.

The two estimates are constructed from related extrapolation models. Their errors cannot be assumed independent.

Do not select between them by comparing their reported half-widths. Do not average them to manufacture a central estimate.

### Q15(c): uncertainty bar

**RULING: NO INFINITE-WIDTH UNCERTAINTY BAND IS ACCEPTED.**

Keep the following quantities separate:

1. Direct-route model spread.
2. Indirect-route model spread.
3. Difference between the direct and indirect central values.
4. Unobserved width-tail contribution.
5. Mesh and height-correction uncertainties.

Do not combine these into a single band without an explicit dependence model.

Correct the packet's statement that the 0.250827919 rad/m difference exceeds both half-widths. It exceeds the indirect half-width only.

The finite-width measurements may be reported with their configuration identities. No uncertainty band for the infinite-width limit is approved.

## Q16 — May the deliverable be released?

**RULING: REJECT PUBLICATION OF THE CURRENT CENTRAL VALUE AND BAND.**

This is the blocking ruling.

The six-route median:

\[
236.4729528043\ \mathrm{rad/m}
\]

is not an admissible governing central value while its component routes are not demonstrated to be on a common correction basis.

The problem is substantive:

- Routes a/b/c use per-width mesh-corrected values.
- Route D is derived from raw-grid values and applies its mesh correction at the reference width.
- Route D also carries the transferred H-tail correction.

The corrected route-D means are:

- Open: 235.7868778096 rad/m.
- PEC box: 235.3881521968 rad/m.

They are respectively 0.686075 and 1.084801 rad/m below the six-route median.

The PEC-box difference exceeds the previously quoted ±1.0 rad/m band.

### Required disposition

1. Preserve the six-route median and route-D results as historical diagnostics.
2. Do not designate the six-route median as the published central value.
3. Do not promote route D to the central value simply because it carries more corrections.
4. Do not widen the ±1.0 band after observing the disagreement.
5. Do not publish the current band as a validated uncertainty interval.
6. Do not publish a single corrected central value until the routes have been brought onto a common, justified correction basis.

### Additional evidence required

Before a renewed publication proposal:

- Complete the queued W = 25.6 mm H-series extension.
- Obtain mesh-refinement evidence at a second representative width, not only W = 12.8 mm.
- Recalculate the route values using a consistent correction basis.
- Reassess the route spread and the residual systematic contributions.

The second-width refinement is necessary because the currently available mesh correction cannot be assumed independent of W.

The queued extension is necessary to test whether the measured H-tail transfers to the larger width.

A new analysis must keep measured quantities, model corrections and extrapolated quantities separately identifiable.

**Publication remains blocked until those conditions are met and the revised analysis receives review.**

## Q17 — May dH_resid be transferred unchanged in W?

### Q17(a): transfer validity

**RULING: REJECT the unchanged-W transfer as an established correction.**

The measured value:

\[
dH_{\mathrm{resid}}=0.2535720632\ \mathrm{rad/m}
\]

belongs to W = 12.8 mm.

There is no second-width H-series demonstrating that the same value applies at W = 25.6 mm.

A constant transfer is an assumption, not a measurement.

If the residual decreases with W, subtracting the W = 12.8 value at W = 25.6 overcorrects the result. If it increases, the result is undercorrected.

The direction and size of the transfer error are not established.

### Q17(b): route comparability

**RULING: ACCEPT THE OBJECTION. Mixed correction bases must not be pooled as though they were equivalent.**

Either:

- apply a justified and consistently estimated correction to all routes; or
- retain routes on their separate correction bases and do not pool them into one central value.

The present six-route combination does not satisfy this condition.

### Q17(c): preferred treatment

**RULING: ACCEPT the uncorrected H2 route as a diagnostic; retain dH_resid as separately measured at W = 12.8 mm.**

Do not subtract the W = 12.8 residual unchanged at W = 25.6 mm.

Do not silently set the residual to zero or describe it as negligible.

The honest current record is:

- H residual measured at W = 12.8 mm;
- H residual at W = 25.6 mm not measured;
- transfer between widths unverified;
- route-D transfer correction not admitted.

The H residual remains an unresolved systematic for the larger-width result. A numerical uncertainty bound at W = 25.6 mm is not established by the current data.

The queued second-width H-series is required before that transfer can be reconsidered.

## Q18 — May W = 6.4 mm remain in the interaction analysis?

### Q18(a): retain or re-anchor

**RULING: RETAIN W = 6.4 mm in the measured finite-grid record. DO NOT PROMOTE IT TO AN ESTABLISHED ASYMPTOTIC REGIME.**

It is a real sampled geometry, not an erroneous record merely because its behaviour differs from subsequent widths.

Its possible proximity to the box wall and finite-size effects must be stated.

Do not remove it or re-anchor the governing analysis at W = 9.6 mm after seeing the sign change.

### Q18(b): interpretation of its influence

**RULING: NEITHER THE SMALL BOX'S INCLUSION NOR ITS EXCLUSION MAY BE CHOSEN TO OBTAIN A PREFERRED SIGN PATTERN.**

The result that excluding W = 6.4 mm changes the PEC-box cumulative interaction is a legitimate sensitivity observation.

It is not a reason to require the small box as a universal asymptotic anchor, and it is not permission to discard it.

A sensitivity calculation excluding the first width may be retained as a secondary diagnostic. It must remain distinct from the full-grid result.

### Q18(c): admissibility of the sign-changing series

**RULING: ACCEPT THE PEC-BOX SIGN CHANGE AS A FINITE-GRID OBSERVATION. RESTRICT THE ASYMPTOTIC CONCLUSION.**

A sign-changing series is admissible evidence of a width-height interaction in the sampled domain.

It is not admissible input to the selected monotone geometric-tail extrapolation.

Therefore:

- Open: retain the finite-grid interaction series; no governing tail limit approved.
- PEC box: retain the finite-grid interaction series, including its initial positive increment; no admissible geometric tail approved.
- Neither closure: no common asymptotic interaction claim established.

## Final status and permissions

| Item | Status |
|---|---|
| Q14 finite-grid interaction | ACCEPTED |
| Q14 open geometric tail | Diagnostic only |
| Q14 PEC-box geometric tail | Refused |
| Q15 finite-width D(W) | ACCEPTED |
| Q15 infinite-width deficit limit | NOT ESTABLISHED |
| Q16 central value and ±1 band | PUBLICATION BLOCKED |
| Q17 constant H-tail transfer | REJECTED |
| Q18 W = 6.4 mm data | RETAINED |
| Solver-physics changes | NOT AUTHORISED |
| Further acquisition | NOT AUTHORISED by this ruling |
| Revised analysis and protocol | Required before renewed publication review |

The additional W = 25.6 mm H-series and second-width mesh refinement are required for a future publication proposal, not to justify this present negative publication decision.

Any further runs must have an explicit, committed run plan and retention record before execution. Results from unregistered runs may not be retroactively incorporated into the present packet.

**Final decision: measured finite-grid interaction accepted; asymptotic extrapolations not admitted as governing results; central publication blocked pending uniform correction evidence.**

## Two filing corrections

First, the packet is dated **14 December 2026**, but today is **13 December 2026**. Correct that date or explain why the document is future-dated before filing this ruling.

Second, the packet expressly says no beta is being published or frozen yet. Keep that status. This ruling does not authorize publication of one.

**My bottom line:** the long computation was worthwhile. It moved the work from a single-box interaction claim to a width-resolved observation. But the measurements now show why the extrapolation and correction chain need more discipline. Preserve the data, reject the premature central value, and do not spend another six hours running until the next run's purpose and comparison basis are fixed.
<<<VERBATIM RULING ENDS>>>
