# TE rulings on the v7 review request

Status: authoritative for the next engineering round. Recorded by the implementer from the theory
engineer's reply; the reviewer's wording is preserved where it is normative, and no ruling is extended
beyond what was given. The request answered is `docs/handover/te_review_v7_request.md` (filed at
`b5e8a9c`, blob `767e6d9`), whose rulings R1-R5 are answered below in the same numbering.

The reviewer's own scope caveat, recorded because it bounds the rulings: the rulings are on the submitted
technical record, not a claim that every calculation in it was independently reproduced. The reviewer did
not independently inspect the full `docs/analysis/se_mapping_v1.md`,
`docs/design/route_c_model_spec_v1.md` or the source code in that turn.

The reviewer's overall verdict, verbatim: the new analysis changes the decision about Route C and exposes
a problem with how some of the capability gates are designed; a measurement campaign is not authorized
yet, but a focused next round of analytical work is authorized.

## The distinction this round must preserve

> we now have a plausible *measurand*, D_s, and an authorized *research direction*, B. We do not yet have
> an approved measurement method. That boundary must remain visible in every project status report.

## R1. Route C - NEEDS REVISION. Not approved.

The central identifiability finding is agreed with. At a single tone the reflected-record fit identifies
the combined complex quantity

```text
D_s = c_s exp(-i omega_0 tau_s)
```

and therefore its magnitude and phase, `|D_s|` and `arg D_s = arg c_s - omega_0 tau_s`. It does not
independently identify `arg c_s` and `tau_s`: the null direction in the submitted Jacobian means changing
both quantities together can leave the predicted record unchanged.

Immediate consequence: the claimed internal consistency check between fitted phase and fitted delay is
not an independent check. At the single-tone degeneracy the fit can satisfy that relationship for an
entire family of parameter values without distinguishing between them.

Qualification, in the reviewer's terms: finite bandwidth breaks the degeneracy at second order in
fractional bandwidth, so not every possible broadband template-fitting method is declared mathematically
impossible - but the campaign bandwidth and the resulting conditioning are not established, and that
possibility does not rescue the current specification.

### What the revision must do

The phase requirement is attached to `arg D_s`; that is the declared primary estimand. The revised Route
C specification must:

1. estimate `D_s` as a complex quantity;
2. report `|D_s|` and `arg D_s`, with uncertainty;
3. stop presenting `tau_s` and `arg c_s` as separately measured quantities unless additional independent
   information is supplied;
4. remove the claimed fit-internal consistency check as evidence of independent validation.

If the campaign later requires a separate delay or intrinsic template phase, it must state which one is
measured independently and how. Finite-bandwidth separation may also be investigated, but only with the
actual intended bandwidth and a conditioning/uncertainty analysis.

**Licensed:** a revised mathematical specification targeting `D_s`, and further offline analysis of
finite-bandwidth identifiability.

**Not licensed:** Route C implementation, measurement use, or a claim that its delay and phase parameters
have been independently validated.

## R2. Successor route - B authorized for investigation only

| Option | Ruling | Reason (reviewer's wording) |
| --- | --- | --- |
| (A) single-parameter arrival picking | Not authorized as the measurement route | identifiability alone does not establish that envelope-centre delay measures the required carrier-phase quantity; bias transfer is unestablished |
| (B) find a genuinely additional, non-proportional dependence | Authorized for further analysis | the only proposal that could add information without relying on the disproven V/I rank-gain argument |
| (C) joint V/I pair as an identifiability remedy | Rejected under the stated single-mode model | the submitted Jacobian result shows no rank gain from the added channel |

The limited nature of the B authorization is emphasized by the reviewer. The two-station finite-bandwidth
result is promising, but full numerical rank is not the same as useful measurement capability: the
campaign bandwidth is not established, and the practical conditioning and uncertainty remain unresolved.

The next investigation must therefore establish:

- the intended pulse bandwidth from the actual source definition, or explicitly report that it remains
  unknown;
- how identifiability changes across a defensible bandwidth range;
- the singular-value spectrum and practical conditioning, not just a rank count at one threshold;
- parameter uncertainty under noise, waveform mismatch and overlapping arrivals;
- whether the added station dependence is genuinely independent of the nuisance parameters.

> Do not pick a convenient bandwidth merely to make the matrix full rank.

On the joint V/I result: rejected as a claimed rank-gain solution under the current single-mode model.
That does not mean current measurements are useless for every purpose; it means they cannot be credited
with resolving the particular identifiability problem when their model sensitivities are proportional.

## R3. Gate-design rule - RATIFIED

The four principles of `docs/analysis/se_mapping_v1.md` section 7.4 become standing rules for
capability-gate design:

1. A gate cannot claim to validate a parameter using an oracle that simply reuses the estimator's own
   value for that parameter.
2. A synthetic null case must have its truth defined independently of the estimator being tested.
3. If a test passes for every value of the parameter it purports to test, it does not test that
   parameter.
4. These rules apply retrospectively to C1-C10.

Clarification, which is itself normative: a test may use a known value of `Z_0` to test whether a
decomposition algorithm works **conditional on that value**. It must not then claim that the test also
validates the value of `Z_0`. Two capabilities must be kept separate: testing the algorithm given a known
physical parameter, and testing the determination of that physical parameter. They require independent
acceptance evidence.

Consequence for C1-C10: the gates must now receive an anti-vacuity audit. This does not mean all ten
automatically fail; it means each gate must identify the quantity it claims to validate, the independent
source of truth, which estimator parameters are fixed during the test, whether the test actually responds
to errors in the quantity being tested, and what a pass does and does not license. The submitted C3
analysis is a good reason to perform the audit, and its three synthetic cases must be assessed separately
rather than pooled into one reassuring pass number.

This ruling does not authorize rewriting the frozen v6 gate text. Required changes belong in a v7
successor.

## R4. Conditional 18-60 pair - excluded, retained as a stress test

Remains excluded from the primary acceptance gate; retained as a secondary stress test. The submitted
requirements are accepted for this decision: 60-120 = 1.5960 steps peak-to-peak, 18-60 = 1.1171 steps
peak-to-peak, the latter requiring approximately 42.9 % greater timing precision. The 18-60 pair may be
reinstated in the primary gate only after the selected measurement method independently demonstrates the
stricter requirement, including bias and uncertainty. The admission criterion must be frozen before
experimental acquisition, and its eventual result cannot determine whether it is admitted.

## R5. Milestone sequence - an architecture-dependent dependency graph

A single unconditional list is rejected: the new findings make it inappropriate to insist that C2 must
always precede C3, or that C3 can always be tested without C2. The correct dependency depends on the
measurement architecture.

### A. Measurement specification and instrument qualification

| Order | Work | Ruling |
| --- | --- | --- |
| 1 | Preserve v6 unchanged | mandatory; accepted changes recorded in a v7 successor |
| 2 | Define the measurand and estimator | required before estimator implementation; present preferred target `D_s`, not separately fitted `arg c_s` and `tau_s` |
| 3 | Apply the anti-vacuity rule to the gate designs | mandatory before accepting any gate-test design |
| 4 | C1: establish paired, synchronized probe acquisition | core acquisition prerequisite |
| 5 | C2: qualify the relevant modal impedance | required before using an impedance-dependent decomposition or quoting an impedance-dependent reflection coefficient |
| 6 | C3: validate wave separation against independent known truth | required before using the selected decomposition on campaign records |
| 7 | C4: qualify the selected phase measurement | must test the actual required phase quantity; a group-delay picker test is not a substitute for carrier-phase validation |
| 8 | C5: qualify settling, window and truncation residual | required before campaign records are considered eligible |

C2/C3 dependency: for a one-plane V/I decomposition the applicable impedance definition is a real
prerequisite; for a two-plane voltage decomposition `Z_0` need not enter the inversion, although
propagation information such as `beta` may. Dependencies must be mapped to the actual selected equations
rather than one universal edge being imposed.

v6 compatibility issue, flagged by the reviewer: C1 is written around paired V/I measurements, while the
two-station proposal may rely on a different observation architecture. The two-station proposal must not
be quietly declared C1-compliant; any change in the required measurement architecture must be reflected
explicitly in v7.

### B. Port, source and PEC qualification

| Order | Gate | Required outcome |
| --- | --- | --- |
| 9 | C7 | opt-in termination justified by a physical `R_src`, with uncertainty |
| 10 | C8 | direct measurement of source reflection at the port plane |
| 11 | C9 | new PEC control passed on the qualified acquisition path |

C7 → C8 → C9 is retained because the old source-plane reflection problem must not be allowed to
contaminate another PEC result.

On the implementer's note that C7 is recorded NOT BUILT: the reviewer qualifies it - a search for one
symbol name is not proof that no equivalent capability exists under another implementation, and a
semantic source-code investigation is needed before declaring the feature entirely absent.

### C. First eligible campaign record, referral and PML

| Order | Work | What it licenses |
| --- | --- | --- |
| 12 | First eligible acquisition under section 8 | a campaign record acquired using the qualified measurement path |
| 13 | C6: independently qualify `alpha` and `beta` | Level 2 reference-plane referral |
| 14 | C10: validate absorbing boundary against a known load over a stated band | the specified PML / absorbing-boundary claim |

C6 is not inherently required to report a properly qualified Level 1 local reflection at its actual
measurement plane; it is required before Level 2 referral. C10 remains last because PML residuals are
measured using the instrument whose preceding capabilities must be qualified.

Terminology: the first eligible acquisition under section 8 is not necessarily the first commissioning
record of any kind. C7-C9 need their own controlled records; those are explicitly designated
qualification acquisitions, not permission to start the campaign or promote a physical result.

Prerequisites before the first eligible campaign acquisition, under the v6 sequence: C1-C5 and C7-C9. C6
may follow the acquisition but must pass before Level 2 referral. C10 must pass before a PML claim.

## The assignment this ruling issues

One focused deliverable, not another design document, covering five items. The reviewer's own framing:
the next deliverable should close the outstanding mathematical questions and turn the rulings into an
actionable, testable architecture.

**A. Route B: bandwidth and identifiability.** Trace the actual pulse-source definition and relevant
configuration; establish the campaign bandwidth if the repository supports it, otherwise state exactly
what is missing; extend the existing two-station identifiability analysis across a defensible bandwidth
range; report singular values, conditioning and sensitivity to noise; clearly distinguish illustrative
model results from campaign-specific results. Do not select a convenient bandwidth merely to obtain full
rank.

**B. C1-C10 anti-vacuity audit.** For each gate report: the parameter or capability being tested; the
independent source of truth; which parameters are supplied to the estimator; whether the test responds to
an error in the quantity it claims to test; what a pass actually licenses; and any vacuity, circularity
or untested dependency. C3's three cases are reported separately.

**C. C2/C3 mathematical dependency.** Trace the actual implementation of `emfit/ports.py` and the
relevant pulse-path acquisition functions. Compare at least two architectures - single-plane V/I
decomposition, and two-plane voltage-based decomposition - stating for each the equations, required
parameters, observables, assumptions, identifiability conditions and conditioning concerns, and explain
exactly when C2 is a prerequisite for C3 and when it is not. Physical validation is not to be inferred
from an existing function or a synthetic calculation.

**D. C1 and C4 compatibility.** Determine whether the proposed two-station route satisfies the existing
C1 requirement or needs an explicitly revised gate in v7; and whether C4's fractional-delay picker test
actually validates the selected measurand `arg D_s` or instead a different quantity such as
envelope-centre / group delay. These quantities are not to be treated as interchangeable without a
demonstrated condition.

**E. Route C revised target.** A concise revised mathematical statement of the `D_s`-only estimation
problem, plus a separate identification of what additional information would be required to estimate
`tau_s` or `arg c_s` individually, evaluating the finite-bandwidth possibility without assuming campaign
conditioning has been established.

## Restrictions on the assignment

No edits to the frozen v6 document. No changes to frozen predecessor protocols. No Route C
implementation. No estimator or picker implementation. No solver changes. No simulations, solves or
physical acquisitions. No host access. No changes to default source behaviour. No claim that any
capability gate has passed. One new concise TE ruling record and the focused analytical report may be
created; the work must not expand into another large preregistration document.

## What the assignment does not authorize

No measurement campaign is authorized by this assignment. The reviewer's recommendation on the decision
itself: the next decision should be based on the Route B conditioning results and the gate audit, not on
how elegant the estimator looks on paper.
