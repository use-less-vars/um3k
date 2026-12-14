| Field | Value |
| --- | --- |
| Title | TE ruling of 2026-12-15 — repeatability evidence, round 7: questions Q1-Q6 (verbatim capture) |
| Ruling date | 2026-12-15 |
| Reviewer | TE - theory/identifiability |
| Scope | Q1-Q6 of docs/design/te_query_round7_repeatability_measured_2026_12_14.md |
| Overall decision | ACCEPT WITH CONDITIONS the measured session-to-session offset as an observed reproducibility difference. REJECT zero repeat-to-repeat spread as the sole numerical repeatability input for comparisons between distinct boxes or meshes. NOT YET ASSESSABLE for a frozen numerical T_id. ACCEPT WITH CONDITIONS continued use of the historical baseline records as finite-grid evidence, and a restricted, read-only derived-quantity sensitivity study. |
| Solver-physics change | NOT AUTHORISED |
| Further acquisition | NOT AUTHORISED and not required by this ruling |
| Publication | BLOCKED |
| Status | BINDING |

---

## Filed text

The complete text of the reviewer's response is reproduced below without edit. Where the reviewer's text and the packet disagree, the reviewer's text governs. The reviewer's short prose review precedes the ruling body verbatim; the operator's paste marker `Pasted text(20261214-234015).txt` is omitted as a UI artefact. The ruling body is unmodified, including its LaTeX display equations.

<<<VERBATIM RULING BEGINS>>>
## TE review: round 7

**Central ruling: the session-correlated offset is the relevant repeatability observation, not the zero repeat-to-repeat spread. However, the three supplied inputs do not yet justify one numerical \(T_{\mathrm{id}}\).** I would not freeze a floor by taking their maximum, adding them, or combining them in quadrature. They are not yet demonstrated to be comparable bounds on the quantity the floor is intended to classify: the paired closure difference.

The repeat experiment is useful. All three repeat phases agree bit-for-bit, but five baseline records differ from the repeat generation, with a maximum observed difference of \(4.717720\times10^{-10}\ \mathrm{rad/m}\). The difference tracks the producing session, and its cause is unknown.

# Theory Engineer ruling: round 7
**Date:** 2026-12-15
**Scope:** Repeatability input, thread-count arm, formation and scope of \(T_{\mathrm{id}}\), baseline record standing, and repeat-set use.

## Overall disposition

**ACCEPT WITH CONDITIONS** the measured session-to-session offset as an observed reproducibility difference.

**REJECT** zero repeat-to-repeat spread as the sole numerical repeatability input for comparisons between distinct boxes or meshes.

**NOT YET ASSESSABLE** for a frozen numerical \(T_{\mathrm{id}}\). The current inputs do not establish a common, configuration-matched bound on the paired closure difference.

**ACCEPT WITH CONDITIONS** continued use of the historical baseline records as finite-grid evidence, with explicit disclosure of the observed session offset.

**ACCEPT WITH CONDITIONS** a targeted, read-only derived-quantity sensitivity analysis using one repeat generation against the baseline. Do not treat the three bit-identical repeat generations as a 3x statistical sample.

No solver run is authorised or required by this ruling.

## Q1. What is input (i)?

### (a) Repeat-to-repeat spread or session-to-session offset?

**Ruling: both must be reported, but the session-to-session offset is the relevant non-zero reproducibility observation.**

The three repeat phases have exactly zero measured spread. That is a determinism result for those phases, not evidence that distinct executions or configurations agree to arbitrary precision.

The baseline comparison gives a different result: five of 30 cases differ, with maximum absolute difference

\[
E_{\mathrm{session,obs}}
=4.717720\times10^{-10}\ \mathrm{rad/m},
\]

reported relative to beta as \(1.935317\times10^{-12}\). The five differences recur with the same values in all three repeat phases. They correlate with the producing session, but their mechanism is not attributed.

Use the term:

> Largest observed same-spec, inter-session beta difference in the selected 30-case repeatability study.

Do not call this a guaranteed upper bound on all future runs, a solver accuracy bound, or a statistical standard deviation. It is an empirical maximum over the sampled records.

For input (i), retain both facts:
- Repeat-to-repeat spread: zero, bit-identical across r1, r2 and r3.
- Baseline-to-repeat session difference: non-zero in five cases, maximum \(4.717720\times10^{-10}\ \mathrm{rad/m}\).

### (b) What does zero license?

It licenses the statement that the repeated executions were bit-identical for the selected cases and recorded environment. It does **not** license a zero contribution to a floor for distinct meshes or boxes.

### (c) May the offset be called measured repeatability?

**Ruling: ACCEPT WITH CONDITIONS.**

It may be described as measured same-spec inter-session reproducibility variation in the tested selection. Include the maximum, the five affected cases or a reference to their table, and the fact that the discrepancy tracks the producing session.

Do not assign a cause. Do not generalise the observed maximum into a universal repeatability guarantee.

## Q2. Thread-count arm

**Ruling: ACCEPT as a limited diagnostic footnote; REJECT as a general floor input.**

The 1-thread versus 4-thread comparison covers only three cases on one host. It found no difference between the two thread settings in those cases. This is useful evidence about those tested cases, not a sufficient bound over the campaign.

The \(3.821015\times10^{-10}\ \mathrm{rad/m}\) value is the already-observed session offset appearing in the arm. It is not a measured thread-induced error bound.

The three main repeat phases ran with the thread variables unset and were bit-identical to one another. That does not settle the effect of thread count across the full selection.

No further thread experiment is required to decide this query or to retain the current results. If a future claim specifically requires thread-count invariance, it needs a broader, predeclared paired test. No such run is authorised here.

## Q3. Combining inputs (i), (ii), and (iii)

**Ruling: NOT YET ASSESSABLE. Do not freeze a numerical \(T_{\mathrm{id}}\) from these three summaries.**

The three inputs measure different things and do not yet constitute comparable bounds on the paired closure difference:

- (i) is an empirical inter-session difference in beta at selected fixed specifications.
- (ii) consists of measured beta changes between mesh spacings at the uniform-fill control. These are mesh-step differences, not demonstrated upper bounds on discretisation error.
- (iii) is a relative calibration-control deviation. Its absolute equivalent depends on the beta value at the particular calibration row.

The packet does not establish that these are independent random uncertainties, hard error bounds, or even measurements of the same target quantity. Consequently:

- **Quadrature is rejected.** There are no supported variance or independence assumptions.
- **Taking the maximum is not accepted as a bound.** A maximum of sampled diagnostics does not automatically bound an unsampled configuration or the difference of two closure results.
- **A linear sum is not accepted as a frozen value yet.** Adding observed maxima from unlike configurations would produce a number, but not a demonstrated bound. It could also double-count contributions.

For a future defensible construction, define the target first: the resolution of the paired difference

\[
\Delta\beta_{\mathrm{closure}}
=\beta_{\mathrm{pec\_box}}-\beta_{\mathrm{open}}.
\]

Then obtain configuration-matched contributions for that paired quantity. If the contributions are established absolute upper bounds, a conservative worst-case construction is a linear sum of their absolute magnitudes. If a contribution is measured directly on the paired difference, do not count it twice by separately adding its two constituent beta errors. Quadrature would require a separately evidenced stochastic model and covariance structure.

The existing packet does not supply those prerequisites. Therefore **no numerical \(T_{\mathrm{id}}\) is frozen**.

The intended comparison rule remains

\[
|\Delta\beta_{\mathrm{closure}}|\leq T_{\mathrm{id}},
\]

but only once \(T_{\mathrm{id}}\) has been defined and evidenced as a resolution threshold for this paired quantity. It must not be populated with an arbitrary combination of the current three summary numbers.

## Q4. Scope and form of the floor

### (a) One absolute floor or per-box?

**Ruling: do not claim one universal floor for all boxes and beta values from the current evidence.**

The supplied numerical convergence and calibration measurements are from the uniform-fill control box. The repeatability selection covers a limited set of boxes and does not include W = 25.6 mm or dx = 0.1333 mm. The evidence therefore does not establish a common numerical-resolution envelope over the full grid.

The appropriate future object is a configuration-specific or comparison-specific \(T_{\mathrm{id}}\), unless a separately supported campaign-wide worst-case envelope is established.

A single absolute number could be used across a fixed domain only if it were independently demonstrated to cover that entire domain. That demonstration is absent here.

### (b) Must the floor cover the measured numerical error at the box where it is applied?

**Ruling: yes, if it is being represented as a resolution threshold for that comparison. But the current measured mesh steps are not themselves certified error bounds.**

A floor below a known, relevant error bound would understate the resolution limit. However, the packet has not established the necessary paired, same-configuration bounds.

Do not use the six closure gaps to inflate the floor until all six are labelled unresolved. That would derive the threshold from the very outcomes it is supposed to classify. A control discrepancy above an independently established threshold is a control result to investigate, not a reason to raise the threshold retrospectively.

### (c) Is the control-box closure gap input (iii)?

**Ruling: REJECT as a substitute for calibration-control resolution.**

The calibration rows compare against their calibration reference. The closure gap compares two closure outputs. Those are different diagnostics.

Retain the six closure gaps as a separate internal-consistency record. Do not replace the calibration-control \(4.1484050521469134\times10^{-11}\) relative deviation or its row-specific absolute equivalent with the largest closure gap.

### (d) Can one number stand for the control box?

**Ruling: NOT YET ASSESSABLE.**

The gap varies substantially across the six listed control rows. This establishes that the observed closure discrepancy is configuration-dependent. It does not establish the corresponding local resolution limit.

A single control-box envelope would require a defensible, predeclared aggregation rule over matched per-row evidence. The packet does not yet provide one for the paired closure difference.

### (e) Relative versus absolute form for input (iii)

**Ruling: preserve the relative measurement as the primary stored quantity.**

The absolute equivalent

\[
5.216648446548788\times10^{-9}\ \mathrm{rad/m}
\]

is a conversion at the stated worst row. It is not a universal absolute calibration floor for all beta values.

When translating a relative calibration measure to an absolute quantity, use the beta belonging to the same calibration row and retain the row association. Do not silently use the worst-row absolute equivalent throughout the grid.

### (f) Classification of the six closure gaps

**Ruling: no resolved/unresolved classification against \(T_{\mathrm{id}}\) is presently authorised.**

Retain every raw absolute gap with units and its sign convention. Do not label the closures identical. Do not say that a gap is unresolved above \(T_{\mathrm{id}}\) until the floor has been independently established.

In particular, the \(6.575405109288113\times10^{-9}\ \mathrm{rad/m}\) gap must remain visible. It is not to be absorbed into the floor by definition.

## Q5. Standing of the five differing baseline records

**Ruling: ACCEPT WITH CONDITIONS. No forced re-solve is required.**

The baseline records may remain the historical finite-grid evidence. The repeat study used unchanged solver code, and the supplied record reports identical `spec_hash` and `n_dof` across the 30 cases. The five differences are disclosed as a session-correlated, unexplained reproducibility observation.

A same-session re-solve is not required merely to preserve the baseline results. It would create another generation of results; it would not retroactively establish the origin of the historical offset or make the original records invalid.

The required accompanying wording is:

> Five of the 30 selected baseline records differ from the 14 December repeat-generation records. The largest observed absolute beta difference is \(4.717720\times10^{-10}\ \mathrm{rad/m}\). The three repeat phases are bit-identical to one another, and reproduce the same five-case difference from the baseline. The difference is correlated with the producing session; its cause has not been attributed. This is an observed inter-session reproducibility difference, not an accuracy bound.

Any derived conclusion whose margin is comparable to the affected records' session differences must receive a sensitivity check before it is treated as robust. This does not require reopening results whose relevant quantities are demonstrably insensitive to those small changes.

Preserve the historical baseline and repeat records. Do not overwrite the baseline with repeat values.

## Q6. Use of the three repeat sets for derived quantities

**Ruling: ACCEPT a restricted analysis-only sensitivity study; REJECT the description "3x sample" for estimating a repeatability distribution.**

All three repeat generations are bit-identical across the selected cases. Therefore, any deterministic derived quantity calculated independently from r1, r2 and r3 will also be identical. Its repeat-to-repeat spread will be zero. Treating those three equal outputs as three independent statistical observations would overstate the information available.

The useful comparison is instead:

1. Calculate a derived quantity from the committed baseline records.
2. Calculate it once from a canonical repeat generation, for example r1.
3. Compare the two derived values and report the change as baseline-to-repeat-generation sensitivity.
4. Record that r2 and r3 contain the same inputs and therefore do not provide additional independent samples.

I authorise this as read-only analysis, conditional on preserving input hashes and the exact calculation version. It must not modify the baseline, the prior verdicts, or the frozen acceptance criteria.

Only calculate quantities fully supported by the selected keys. In particular:
- No complete W = 25.6 mm quantity may be recomputed from these repeat sets.
- No quantity requiring dx = 0.1333 mm may be recomputed from these repeat sets.
- Do not claim that this analysis revalidates the 72-record width-independence verdicts or the route C tail.
- A partial width-ladder sensitivity result may be reported as partial and limited to the widths and meshes actually covered.

The purpose is to establish whether the observed baseline-to-repeat offset materially changes selected derived quantities. It is not to manufacture a statistical uncertainty estimate from three identical output sets.

## Final restrictions

1. Report zero repeat-to-repeat spread as a determinism observation, not as zero numerical uncertainty.
2. Report \(4.717720\times10^{-10}\ \mathrm{rad/m}\) as the largest observed inter-session difference in the selected cases, not a universal bound.
3. The thread-count arm remains a three-case diagnostic footnote.
4. Do not freeze a numerical \(T_{\mathrm{id}}\) from the current three summary inputs. A paired, configuration-matched resolution basis is still missing.
5. Keep the calibration relative measure, its row-specific absolute conversions, mesh-step differences, and closure gaps distinct.
6. Retain the five differing historical baseline records with the required disclosure. No compulsory re-solve.
7. A targeted baseline-versus-repeat derived-quantity sensitivity analysis is authorised under the restrictions in Q6. Do not call it a 3x sample.
8. No solver run is authorised or required by this ruling.

**Practical consequence:** Q5 and Q6 can move forward without another solve. The one unresolved engineering decision is the numeric \(T_{\mathrm{id}}\). Freezing it now would create false precision because the supplied diagnostics are not yet a matched error budget for the paired closure difference.
<<<VERBATIM RULING ENDS>>>
