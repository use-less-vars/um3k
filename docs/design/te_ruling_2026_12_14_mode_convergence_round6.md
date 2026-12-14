| Field | Value |
| --- | --- |
| Title | TE ruling of 2026-12-14 — mode-convergence campaign, round 6: questions Q1-Q7 (verbatim capture) |
| Ruling date | 2026-12-14 |
| Reviewer | TE - theory/identifiability |
| Scope | Q1-Q7 of docs/design/te_query_round6_second_width_mesh_form_2026_12_14.md |
| Overall decision | ACCEPT WITH CONDITIONS for the finite-grid measurements and the closure-specific observations. REJECT `a + b/W` as a predictive or extrapolation model. DO NOT ADMIT an infinite-width value or an infinite-width uncertainty band from route C. |
| Solver-physics change | NOT AUTHORISED |
| Further acquisition | NOT AUTHORISED and not required by this ruling |
| Publication | BLOCKED |
| Status | BINDING |

---

## Filed text

The complete text of the reviewer's response is reproduced below without edit. Where the reviewer's text and the packet disagree, the reviewer's text governs. The reviewer's two-paragraph preamble precedes the ruling body; the operator's paste marker `Pasted text(20261214-133043).txt` is omitted as a UI artefact.

<<<VERBATIM RULING BEGINS>>>
**Overall ruling:** The new width records strengthen the finite-grid evidence, but they do not establish an infinite-width result. The `a + b/W` form is not admissible as a predictive or extrapolation model on this evidence. Route C remains reportable as a decomposed diagnostic, not as a converged \(\beta_\infty\).

The packet describes a read-only reanalysis: 72 records on disk, 70 used, two skipped for budget, zero errors, and no solver run.  The width ladder and held-out increment comparison are the central new evidence.

# Theory Engineer ruling: round 6
**Date:** 2026-12-14  
**Scope:** Second-width record set, width dependence, route C, route differences, height dependence, identity floor, and quoted anchor correction.  

## Overall disposition

**ACCEPT WITH CONDITIONS** for the finite-grid measurements and the closure-specific observations below.

**REJECT** the use of `a + b/W` as a validated predictive or extrapolation model.

**DO NOT ADMIT** an infinite-width value or an infinite-width uncertainty band from route C.

This ruling concerns the supplied read-only reanalysis. It does not authorise a solver run or establish physical validation.

## Q1. Width dependence and `a + b/W`

**(a) Ruling: REJECT as a predictive or extrapolation model. Retain only as a historical post-hoc diagnostic.**

The newly measured W = 25.6 mm point scores the previous held-out prediction. The fitted form predicts the correct direction of the final increment, but overstates its magnitude by 10.2 times for `open` and 2.2 times for `pec_box`.

That is sufficient to withhold predictive or extrapolative use in this campaign. It is not sufficient to prove that no function of this form could describe some other range or dataset. Do not present the fit as a supported physical width law.

Preserve the existing fit coefficients and diagnostic results historically. Do not replace them with a newly fitted form under this query.

**(b) Ruling: ACCEPT the measured ladder without a functional form.**

Report the measured width values and increments directly.

- `open`: the measured correction moves monotonically toward zero over the sampled widths, with the final increment much smaller than the preceding increments. It is reasonable to describe the finite ladder as appearing close to a plateau. Do not claim that it has reached an asymptote.
- `pec_box`: the measured correction continues to move at W = 25.6 mm. Do not describe it as saturated.

This satisfies the round-5 restriction: finite-grid observations may be reported, but no asymptotic conclusion follows.

**(c) Ruling: the in-sample and held-out pattern is diagnostic, not a standalone formal falsification.**

The rising in-sample RMS and falling held-out error do not, on their own, establish overfitting or falsify a functional family. There is only one held-out width per closure. The more direct concern is the held-out increment magnitude error.

The correct conclusion is therefore: the form failed this campaign's held-out increment check and is unsupported for prediction or extrapolation. Do not make a stronger general claim.

## Q2. Route C

**(a) Ruling: retain route C in its existing slot among the five separate quantities, but demote its tail to an unvalidated diagnostic. Do not create a sixth quantity.**

The route C anchor at (19.2, 8.8) remains definitional and can be reported as a finite-grid anchor. The tail is a separate model-dependent addition. The current evidence does not establish that the tail has converged.

For `open`, the roughly 6.8-fold movement in the remaining-tail weight and 6.5-fold movement in the tail ratio after adding one width are substantial sensitivity. The resulting route C value changes by about -0.04735 rad/m. The tail is not stable enough to support an infinite-width estimate.

Report this as:

> Route C: definitional finite-grid anchor plus a width tail that is not demonstrated to have converged.

Do not publish its `beta_infinity` as an established result.

**(b) Ruling: the publication disposition is the same for `pec_box`, although its observed weight sensitivity is much smaller.**

The sub-1% changes in the two quoted PEC tail weights are useful stability diagnostics. They are not a convergence demonstration. The tail remains an extrapolated contribution, the final measured width increment remains nonzero, and the packet supplies no independent validation of the tail rule.

Thus:
- `open`: route C tail clearly sensitive to the added width.
- `pec_box`: route C tail less sensitive to this particular addition, but still not demonstrated converged.

Neither closure earns an infinite-width route C result or band from these records.

## Q3. Sign of route A minus route C

**Ruling: adjudicate by closure and distinguish a finite-record sign from an asymptotic interpretation.**

For `open`, suppress the sign in outward-facing conclusions. Both values are below the 0.250827919 rad/m route-separation scale. They are smaller by factors of about 65 and 86, respectively. The packet's description of this as “about three orders of magnitude” is arithmetically inaccurate.

Report the result as:

> Route A minus route C is unresolved within the route-separation scale for `open`; no sign is assigned.

For `pec_box`, the two reported finite-record differences are positive and approximately 2.29 to 2.30 times the route-separation scale. The positive sign may be reported as a **finite-record route-comparison result**. Do not interpret it as a resolved difference between validated infinite-width quantities, because route C's tail has not been admitted as converged.

## Q4. Height independence

**Ruling: ACCEPT the four like-for-like classifications, strictly at the tested closure and width combinations.**

- `pec_box`, W = 6.4 mm: height-independence test FAIL.
- `pec_box`, W = 12.8 mm: height-independence test FAIL.
- `open`, W = 6.4 mm: height-independence test holds.
- `open`, W = 12.8 mm: height-independence test holds.

The height-independence clause is therefore not satisfied by the tested `pec_box` pairs. The tested `open` pairs satisfy it.

Do not turn this into a universal statement about all widths. Report height dependence per closure and per width. The confounded comparison that changes both height and mesh spacing is inadmissible for this purpose and must remain excluded.

## Q5. Relative percentages near a numerical identity

**Ruling: ACCEPT the reporting principle, but NOT YET ASSESSABLE for a numerical floor.**

Relative percentages become ill-conditioned when the reference gap is close to zero. Suppressing those percentages below a stated absolute resolution floor is appropriate. The supplied packet does not establish enough information to certify a particular numerical floor in rad/m.

Define and freeze an absolute identity floor, \(T_{\mathrm{id}}\), using documented same-configuration evidence for numerical repeatability, numerical convergence, and calibration-control resolution. State the individual inputs and how the floor is formed. Do not tune it to the percentages being reported.

The reporting rule should be:

\[
|\Delta\beta_{\mathrm{closure}}|\leq T_{\mathrm{id}}
\quad\Longrightarrow\quad
\text{no closure difference resolved above }T_{\mathrm{id}}.
\]

Always retain and report the raw absolute gap, with units, even when it is below the floor. Suppress the relative percentage in the outward-facing result when the floor condition applies. The raw percentage may remain in the diagnostic record.

Do not use “the closures are identical” or an unqualified “measures no closure difference.” The evidence supports a resolution-limited statement, not exact equality.

## Q6. Quoted PEC cumulative anchor

**(a) Ruling: ACCEPT as an erratum, provided the correction is confined to the arithmetic or quoted value and uses the same preserved records and definitions.**

The reported PEC cumulative discrepancy is substantive: the quoted value is -0.48864534210471 rad/m, while the reproduced measured value is -0.2489244077027024 rad/m. This is a correction to a quoted derived quantity, not a new solver experiment.

Issue a dated, versioned erratum. Preserve the original value and artifact byte-for-byte. Record the corrected value, the source records, the calculation, and the reason the original anchor was inconsistent. Do not silently overwrite the historical record.

**(b) Ruling: any conclusion that consumed the old cumulative value must be reviewed.**

Identify each downstream result or conclusion that used -0.48864534210471. Recompute it using the corrected value under the same frozen definitions and issue a versioned re-derivation alongside the historical result.

If the correction changes a verdict or interpretation, state that explicitly. The arithmetic correction itself does not require a new solver registration. A changed estimator, acceptance criterion, or new scientific claim would require its own prospective registration.

## Q7. Width-independence verdicts

**Ruling: ACCEPT WITH CONDITIONS.**

The failure of `a + b/W` does not invalidate width-independence verdicts that are calculated solely from the measured correction spreads and do not consume the fitted form or its extrapolation.

On the premise stated in the packet, retain these verdicts:

- `open`, H = 4.0 mm: 0.3321749607522406 rad/m, NOT supported.
- `open`, H = 8.8 mm: 0.2782918311166611 rad/m, MARGINAL.
- `pec_box`, H = 4.0 mm: 0.46703669164611483 rad/m, NOT supported.
- `pec_box`, H = 8.8 mm: 0.3944034105771266 rad/m, NOT supported.

These remain measured-grid verdicts. They do not establish width independence beyond the measured set, and no width beyond that set may be quoted through the failed extrapolation.

Correct the record-count wording wherever these verdicts are described: the packet reports 72 records on disk, 70 used, and 2 skipped for budget. Do not call this a 72-record evaluated set.

## Final restrictions

1. Preserve the measured width ladder as finite-grid evidence.
2. Keep `a + b/W` only as a historical post-hoc diagnostic, not as an accepted predictive form.
3. Keep route C in its existing route slot, but report its anchor and tail separately. Do not publish a converged \(\beta_\infty\), or an infinite-width band, from it.
4. Suppress the unresolved `open` route-difference sign. Any `pec_box` sign statement must be explicitly limited to the finite-record comparison.
5. Keep height-independence statements closure- and width-specific.
6. Do not invent a numerical identity floor. Establish and freeze it from calibration and numerical-resolution evidence.
7. Correct the PEC cumulative anchor through a versioned erratum and review all downstream consumers.
8. No solver run is authorised or required by this ruling.

One important limit: this is a ruling on the evidence as presented in the query, not an independent audit of `oos_width_form.py`, the stored JSON, or the underlying solver records. The next useful evidence item is the calibration/repeatability basis for setting \(T_{\mathrm{id}}\); until that is supplied, Q5's numeric floor remains open.
<<<VERBATIM RULING ENDS>>>
