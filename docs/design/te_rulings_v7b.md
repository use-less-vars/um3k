# TE rulings v7b: the next-stage assignment, following the v7 audit

These are the Theory Engineer's rulings on `docs/analysis/v7_assignment_report.md`, committed at
`83ae20b`, and received 2026-12-03. They preserve the frozen gates, withhold two numerical results of
the report (R8, R9), and authorise the next stage. Where a sentence is quoted it is the TE's own wording.
Nothing here authorises a campaign.

## R6. C1 is preserved; Option 1 becomes a SEPARATE gate

* **Overall assessment.** "This is a strong engineering audit." Its most valuable part is "the report's
  separation of what a test actually establishes from what its acceptance criterion appears to promise".
* **Option 1 is accepted as a concept and authorised as a new capability, not as a C1 amendment.**
  Redefining or replacing frozen C1 is not authorised. C1 keeps its existing meaning: paired V/I or E/H at
  one plane, qualifying the relevant local impedance and supporting the formation of Gamma.
* **The new capability is a separate, explicitly named gate for SYNCHRONISED TWO-PLANE VOLTAGE
  (single-field) ACQUISITION.** Its specification must include:
  - two distinct, geometrically defined measurement planes;
  - the same measured field component at both planes;
  - a common time grid and time origin;
  - consistent spatial sampling and documented stencil locations;
  - a known plane separation with its uncertainty;
  - the frequency band over which the two planes remain distinguishable.
* **Three architectures must be distinguished throughout the next report, and never conflated:**
  - **A. One-plane V/I.** Modal impedance from paired field quantities; licenses impedance and, after
    qualification, local Gamma.
  - **B. Two-plane one-way propagation.** The voltage ratio between two planes; establishes propagation
    alpha and beta only, provided the segment carries the assumed one-way wave. This is what
    `emfit/independent_alpha.py` implements: `alpha = -ln|V2/V1|/d`, `beta = -arg(V2/V1)/d`. "That is a
    propagation measurement. It is not, by itself, a forward/backward wave splitter."
  - **C. Two-plane forward/backward decomposition.** Recovers incident and reflected voltage-wave
    amplitudes A+ and A- from two complex voltage measurements, given independently qualified propagation
    information: `[V1; V2] = [[exp(-gamma x1), exp(+gamma x1)], [exp(-gamma x2), exp(+gamma x2)]] [A+; A-]`,
    with `gamma = alpha + j beta`. It licenses a local voltage-wave reflection ratio, provided the
    decomposition is qualified. Its conditioning depends on plane separation and frequency.
* **B and C are not the same capability.** The alpha/beta ratio route "must not be credited with
  forward/backward separation or local reflection measurement."
* **A two-plane acquisition gate does not by itself qualify a reflection estimator.** If forward/backward
  separation is the intended route to Gamma, a second, separate gate must qualify that separation.
* **If C is pursued,** its equations, conditioning and physical assumptions must be derived explicitly,
  and its relationship to `emfit/ports.py:681` established.
* **Rationale.** This keeps C1's meaning intact and prevents the project acquiring two incompatible
  definitions of a qualified station.

## R7. C4: name the measurand; do not qualify a picker by assumption

* The report is correct that an envelope-centre picker measures a group-delay-like quantity and does not
  automatically validate `arg D_s`.
* An arrival picker must not be implemented or qualified on the assumption that its output is the
  required carrier-phase quantity.
* The next estimator specification must name its measurand. If the measurand is `arg D_s`, the synthetic
  validation must independently inject known complex D values and test phase recovery, bias and
  uncertainty.

## R8. The A2 conditioning result is a SURROGATE-MODEL result, not a campaign result

* **Accepted.** The exact-tone degeneracy is mathematically established; the previously published
  singular-value table is not reproducible from the documented conventions; the new sweep is a useful
  analytical investigation.
* **Not accepted as established conditioning for the actual campaign template:** the condition number
  `142` and the singular-value ratio `6.69e-3`.
* **Reason, in the TE's terms.** A2's sweep uses a Gaussian-envelope carrier template
  `E(x) = exp[-delta^2 W^2 (x - t0)^2]`, while the actual source is a Ricker wavelet. "Matching their RMS
  bandwidths does not make their waveform shapes identical. Singular values and parameter conditioning
  depend on the complete template and its derivatives, not just one spectral-width statistic." The report
  itself acknowledges that it has not computed the recorded incident template.
* **Consequence.** Those two numbers are labelled as results for the specified surrogate model until the
  analysis is repeated with the actual discrete Ricker template and the intended measurement model.
* **"What is the bandwidth?" has no unique answer until the metric is named:** RMS `0.343848`, -3 dB
  `0.412285`, -20 dB `1.007887`. The code defines the source waveform, not a named convention, and does
  not establish the spectrum of a physical source outside the simulation's idealised injection.
* **Separate point, already conceded in the report.** The six-parameter joint-fit condition number cannot
  be transferred to the closed-form ratio estimator of `independent_alpha.py`.

## R9. The D_s covariance in E1 is NOT approved as written

* **Approved.** Choosing `D_s = c_s exp(-j omega_0 tau_s)` as the target, rather than claiming to
  identify `arg c_s` and `tau_s` separately.
* **Not approved.** `Var(D_s_hat) ~ sigma^2 / sum_n w_n |s_n|^2`.
* **Required derivation, as the TE states it.** For `r_n = Re(D_s s_n) + eps_n`, write `s_n = p_n + j q_n`
  and `D_s = a + j b`; the real-valued regression has two columns, `X_n = [p_n, -q_n]`; with independent
  noise of common scale, `Cov([a_hat; b_hat]) = sigma^2 (X^T W X)^-1`.
* The scalar energy expression is only a special case, valid when the two quadratures are suitably
  balanced and orthogonal, with the exact factor depending on the noise convention.
* **Required.** Derive the actual covariance, report a two-dimensional uncertainty region for the complex
  estimate, and test whether the quadratures are sufficiently independent on the actual finite record.
* **Second issue.** One complex coefficient fitted across a broadband pulse is the carrier-frequency
  `D_s` only if its frequency dependence is negligible or modelled; otherwise the fit produces an
  effective, spectrum-weighted coefficient. The estimator specification must state this explicitly (E3
  notices it; the specification must carry it).

## R10. C7 and C8: repaired in PARALLEL, not as prerequisites

* These defects are not prerequisites for Route-B analytical investigation. A separate remediation task is
  opened. They are blockers for relying on C7/C8, not mathematical dependencies of the two-station
  investigation.
* **C8, the circular synthetic standard.** The test generates its load pair by an expression that is the
  exact inverse of the reduction under test, so the zero discrepancy is an arithmetic closure and not
  evidence. Required repair: replace the inverse-generated synthetic load pair with a genuinely
  independent standard or forward model; include a mutation or mismatch the test must detect. A zero
  residual produced by the same inverse operation is not independent validation.
* **C7, an algebraic floor accepted as an uncertainty.** The module accepts any positive finite magnitude
  bar, including the `1e-6` numerical/algebraic floor that `source_reflection.py` says must never be
  quoted as an instrument uncertainty. Required repair: the bar must carry independent provenance and a
  defensible uncertainty basis; include a test that presents the prohibited floor and confirms rejection.
* The changes are kept isolated and separately reviewable.
* "Do not mark C7 or C8 passed just because their software tests subsequently become green." The
  measurement record and the gate acceptance conditions remain outstanding.

## R11. Provenance: append, do not rewrite

* The report records a snapshot at `c212805`, including the then-untracked status of the documents; both
  are now committed at `83ae20b`.
* A short append-only provenance note identifies the new commit and the status of both documents. The
  earlier snapshot is preserved as historical.

## R12. Labels

* Four labels are retained, and only these: **CODE**, **ALGEBRA**, **MODEL/SYNTHETIC**, **MEASURED**.
* This supersedes the two-label ALGEBRA/MEASURED convention used in sections D and E of the v7 report:
  MODEL/SYNTHETIC is now a named label, and any singular-value or conditioning computation belongs under
  it.
* No simulated or physical result may be inferred from analytical calculations.

## R13. Restrictions

* No campaign acquisition, no physical measurement, no host run. No edits to frozen v6 or to predecessor
  protocols. No claim that any capability gate has passed.
* Permitted work: analytical investigation, specification clarification, and the isolated C7/C8 test
  repairs.

## The six questions the next deliverable must answer

1. Is the intended route a two-plane one-way propagation measurement, a two-plane forward/backward wave
   decomposition, or both?
2. Which actual equations correspond to each capability?
3. What independent information supplies alpha and beta?
4. What is the conditioning of the actual two-plane inversion across the intended frequency band and plane
   separations?
5. What synthetic tests independently establish known A+ and A-?
6. What uncertainty follows from the actual acquisition noise and spatial/time sampling?

## Expected return

Two separately reviewable deliverables: (i) a concise ARCHITECTURE DECISION REPORT that distinguishes the
three measurement architectures, identifies the appropriate new gate structure, and states whether a
two-plane forward/backward measurement path is mathematically and practically viable; (ii) the separate
C7/C8 REPAIR REPORT with tests. Plus the append-only provenance note and the two withheld results (R8, R9)
correctly re-derived. No measurement campaign is authorised by this assignment.
