# Formal review request to the theory engineer — v7 round

Sources read for this request, with the paths actually used: `docs/prereg/prereg_pulse_reflection_v6.md` (1082 lines, frozen, not edited); `docs/handover/te_review_v6_request.md` (59 lines, the v6 request); `docs/analysis/se_mapping_v1.md` (962 lines, identifiability and gate mapping); `docs/design/route_c_model_spec_v1.md` (594 lines, the Route C model specification); `docs/analysis/capability_map_v1.md`; `docs/handover/v6_review_packet.md`; `docs/handover/v6_order_comparison.md`. The v6 request was filed against commit `2331942` on branch `sparams/one-port-contract` (`te_review_v6_request.md:3`). Four commits have been made on that branch since, and this request is filed against the last of them: `f0c3096` (the per-gate capability map, new file, 505 lines), `92d294a` (`route_c_model_spec_v1.md` §1–§4, new file, 594 lines), `269f6c6` (five citation anchors corrected in the capability map, five lines changed), and `78a3723` (`se_mapping_v1.md`, new file, 962 lines), which is current HEAD. Every anchor below resolves against `78a3723`. The two documents this request leans on hardest first exist at `92d294a` and `78a3723`, so the request does rest on repository state later than `2331942`, and no earlier state is claimed for it.

## Status of the request

This is a ruling request, not a result. No acquisition has been performed, no code has been written for it, no solve or host run has been executed, and no commit has been made for it. What has been committed since the v6 request is documentation and one specification: the four commits named above add the capability map, `route_c_model_spec_v1.md` and `se_mapping_v1.md`, and correct five anchors in the map. No code, no solve and no measurement is added by any of them. Nothing is in flight. The machine is at rest.

The v6 text remains frozen: "The document is frozen. It must not be edited. Any accepted change is a v7-style file." (`te_review_v6_request.md:9`). No capability has been established, no terminated-port measurement has been performed, and no physics number is offered here.

## Reading conventions

Every factual statement below carries an anchor: either `path:line` into a file of this repository, or a named section of one of the documents listed above. Where the anchor is a line range, the claim is drawn from the whole range and not from its first line.

The state words **NOT FOUND**, **NOT ESTABLISHED** and **NOT CHECKED** are used in the sense carried throughout `se_mapping_v1.md` and reasserted at §9.2 (`:952`): NOT FOUND means a stated search returned nothing, NOT ESTABLISHED means the reviewed set contains no value or derivation for it, NOT CHECKED means the question was identified and deliberately left unexamined. None of the three asserts that the thing is absent from the physics.

The rank, singular-value and residual numbers quoted here are model algebra evaluated on a declared synthetic template, not campaign estimates; the template's own bandwidth is itself one of the NOT ESTABLISHED items (`se_mapping_v1.md` §8, `:837`, and §8.7, `:932`).

## What has changed since the v6 request

One item of the v6 request is now settled and two successor proposals have been tested. Route C (`prereg_pulse_reflection_v6.md:589`–`:599`, §6.6, marked implementer-proposed and not yet reviewed at `:597`) is refuted as an identifiability argument. At a single tone the pair `(arg c_s, tau_s)` is inseparable: the Jacobian is rank 2 of 3 with null direction `da = -omega0 b delta`, `db = +omega0 a delta`, for which `d|c| = 0` and `d(arg c) = +omega0 delta` (`route_c_model_spec_v1.md` §4.2, eqs. 4.1–4.3, `:440`; restated at `se_mapping_v1.md` §8.1, `:841`). Finite bandwidth breaks the degeneracy only at second order in fractional bandwidth (`route_c_model_spec_v1.md` §4.3, `:490`).

The first successor — the joint voltage/current pair at one plane — is also refuted. Every column of `J_I` is exactly `-1/Z0` times the corresponding column of `J_V`, at every bandwidth, with a measured proportionality residual of `1.1e-11` / `1.0e-11` / `1.2e-11` relative to `max abs(J_V)` at the three templates, and the stacked normal matrix is `1 + 1/64.3839^2 = 1.00024124` times `J_V^T J_V` — a uniform scaling of every eigenvalue, at most a `sqrt(2)` reduction in every uncertainty, and no rank gain (`se_mapping_v1.md` §8.2, `:849`).

The second successor — single-parameter arrival picking per station — has its identifiability premise confirmed: rank 1 of 1, and 2 of 2 with `|c|` free, because an envelope-magnitude picker is invariant under rotation of `c` and therefore never meets the degeneracy's null coordinate (`se_mapping_v1.md` §8.5, `:908`). In place of the degeneracy it adds a bias-transfer premise that nothing in the reviewed set establishes (`:908`).

These are model-algebra results, not campaign estimates: every singular value scales with a template bandwidth that the specification lists **NOT ESTABLISHED** (`route_c_model_spec_v1.md` §2.9, `:327`; `se_mapping_v1.md` §8.7, `:932`), and the rank results themselves do not depend on the illustration used (`se_mapping_v1.md:837`). The two matters raised by the implementer (`te_review_v6_request.md:51`–`:55`, M1 and M2) are unchanged and unanswered; they are not restated here.

## Rulings requested

R1 settles the v6 item that is now closed. R2 and R3 are new. R4 and R5 are open v6 items, carried over verbatim and unaltered.

### R1. Is Route C to be recorded as formally refuted, or as needing revision?

The answer is required in one of those two terms. "Approved" is excluded by the evidence and is not offered.

**Evidence.** The degeneracy is exact at a tone and is derived, not observed: eq. 4.1 makes the `tau` column a real-linear combination of the `a` and `b` columns, eqs. 4.2–4.3 give the null direction and the reparametrisation `(arg c_s, tau_s) -> (arg c_s + omega0 delta, tau_s + delta)` under which `|D_s|` and `arg D_s` are invariant (`route_c_model_spec_v1.md` §4.2, `:440`). The disposition table records the consequence: identified, `|D_s|` and `arg D_s`; not identified, `arg c_s` and `tau_s` separately (`se_mapping_v1.md` §8.6, `:922`). Bandwidth does not repair it within the campaign's use: the break is second order in fractional bandwidth (`route_c_model_spec_v1.md` §4.3, `:490`) and conditioning is **NOT ESTABLISHED** (`se_mapping_v1.md` §8.7, `:932`). On the phase budget: `1.5960` steps peak-to-peak `= 1.703` deg at `1.067071823` deg/step (`:729`–`:747` of the prereg, quoted at `se_mapping_v1.md:908`) attaches to the identified combination `arg D_s = arg c_s - omega0 tau_s`, which Route C does deliver. It is not escaped, it is renamed: the budget is met once, on `arg D_s`, and the delay never becomes a second, independent quantity.

```
dr/dtau = omega0 ( b dr/da - a dr/db )                                   eq. 4.1
da = -omega0 b delta,   db = +omega0 a delta                            the null direction
   ->   d|c| = 0,   d(arg c) = +omega0 delta
   ->   (arg c_s, tau_s)  ->  (arg c_s + omega0 delta,  tau_s + delta)    eq. 4.3
```

Those four lines are eqs. 4.1–4.3 as stated (`route_c_model_spec_v1.md` §4.2, `:440`), and they are the whole of the identifiability argument: the `tau` column of the Jacobian is a real-linear combination of the `a` and `b` columns, so the direction those two span is a flat direction of the residual for every `delta`, and the disposition that follows is one line — identified, `|D_s|` and `arg D_s`; not identified, `arg c_s` and `tau_s` separately (`se_mapping_v1.md` §8.6, `:922`).

The reviewer's concurrence is asked explicitly on one point. §6.6 states that one fit yields a delay "whose mutual consistency is an internal check" (`prereg_pulse_reflection_v6.md:593`–`:594`). Under eqs. 4.2–4.3 that check cannot exist: for every `delta` the pair `(arg c_s + omega0 delta, tau_s + delta)` returns an identical prediction and identical residual, so consistency between the fitted phase and the fitted delay is satisfied for all `delta` and discriminates nothing. A test that passes for every value of a parameter does not test that parameter — the same form as the `C3` vacuity finding (`se_mapping_v1.md` §7.4, `:818`). The question is whether the reviewer concurs that the internal check claimed at `:594` cannot exist.

**If the answer is "needs revision".** The revision must name which of `tau_s` and `arg c_s` the campaign intends to obtain, and from which observation, independent of the reflected-record fit, the other is to come. Absent that naming, a revision is a rewording of the same model and the degeneracy stands.

**What the ruling licenses.** Recording Route C as refuted (or as deferred pending the named observation), and a v7-style replacement of the Route C entry in §6.6 — which is the only route the frozen document allows (`te_review_v6_request.md:9`).

**What it would not license.** No implementation, and no measurement use: Route C is not authorized for measurement in v6 (`prereg_pulse_reflection_v6.md:597`–`:599`), and §6.6 opens with "No route is mandatory and none is pre-approved." (`:551`). Nor does a refutation select a successor: §6.7 makes the route whichever is simplest while meeting the strictest applicable per-pair requirement, states that loyalty to an estimator is not a criterion, and requires a replacement rather than a defence when a route fails (`:601`–`:606`).

### R2. Which successor route is authorized — (A), (B), (C), or none?

The three options are stated with their own premises. None is recommended.

**(A) Accept single-parameter arrival picking per station.** Premise: identifiability is confirmed (`se_mapping_v1.md` §8.5, `:908`). Price: the bias curve measured on synthetic records transfers to a real record only if the synthetic envelope matches the recorded one within the budget of `1.5960` steps / `1.703` deg (`se_mapping_v1.md:908`); that transferability is **NOT ESTABLISHED**, and the distinction between the envelope centre (a group delay) and `arg D_s` (a carrier-phase combination) is not established either — the two are equal only for an envelope symmetric about its centre and a non-dispersive segment (`se_mapping_v1.md` §8.5 items 1–3, `:908`). No campaign picker exists: **NOT FOUND** (`se_mapping_v1.md` §8.6, `:922`, on §1.4).

Three costs attach to (A), and none of them is removed by the identifiability result. They are recorded at `se_mapping_v1.md` §8.5 (`:908`) and are restated here in the order in which they bind.

First, the quantity a picker returns is an envelope centre, that is a group delay, whereas the identified combination is `arg D_s = arg c_s - omega0 tau_s`, a carrier-phase combination; the two coincide only for an envelope symmetric about its centre on a non-dispersive segment, and neither condition is established for a campaign record (`se_mapping_v1.md` §8.5, `:908`).

Second, the choice between (A) and a phase-based route is not a choice between two equally expensive claims. A phase claim needs no arrival time at all, since `arg D_s` is already identified, whereas on a delay claim it is precisely the ratio estimator's `tau` that is not identified (`se_mapping_v1.md` §8.5, `:908`). (A) therefore buys nothing on the phase budget and pays for it in a parameter the mapping never identifies.

Third, the budget is unchanged by the choice: the arm signature is 12 cells at `1.7627552605` steps per cell, `21.153063` steps, `22.571838` deg, `13.3x` the `1.703` deg budget, and it cancels only in an inter-arm difference (`se_mapping_v1.md:908`; `route_c_model_spec_v1.md` §2.5, `:209`).

**(B) Reject both successors and require a route whose added dependence is not proportional to the existing one.** The corrected generalisation is at §8.4: a rank gain requires the added dependence to have a component outside the span of the existing dependence, "a fixed scalar multiple" being a sufficient condition for no gain and not the general condition; the superposed two-station case is "not by itself a rank gain"; rank is recovered only by a dependence the nuisance parameters cannot equally mimic — for this campaign, bandwidth, and after bandwidth, station count (`se_mapping_v1.md` §8.4, `:890`). The families named there are two stations sharing an unknown, dispersion, and a genuinely different observable.

One branch of (B) is unexplored and is the only point in this request at which a ruling releases work that is otherwise blocked. The two-station case reaches full rank only with finite bandwidth: rank 4 of 6 analytically at a tone and 5 of 6 counted at a `1e-9` threshold (smallest to largest `2.2e-10`, with finite-difference residue at `3.5e-8`), against 6 of 6 at `sigma = 400` steps (`2.26e-4`) and `sigma = 40` steps (`1.70e-3`) (`se_mapping_v1.md` §8.4, `:890`). The campaign template's bandwidth is not established anywhere in the reviewed set (`route_c_model_spec_v1.md` §2.9, `:327`; `se_mapping_v1.md` §8.7, `:932`). Whether that number is to be declared is a ruling matter; no value is requested here beyond the declaration.

**(C) Overturn the joint V/I refutation.** This requires naming a parameter dependence in the current channel that is not a fixed scalar multiple of the voltage channel's, and stating why it is not proportional. The refutation is exact and bandwidth-independent (`se_mapping_v1.md` §8.2, `:849`), so the answer must identify the regime in which `V` and `I` cease to be proportional functionals of the two unknowns. §8.7 records what that regime is: the one in which the single-mode premise fails, and in which the one-packet model itself is not the model, so a channel added there would be evidence against the model rather than for the estimator (`se_mapping_v1.md` §8.7, `:932`). No pulse-path record carries a current in any case — the recorder writes `V` only (`run_pulse.py:1634`, cited at `se_mapping_v1.md:922` and `capability_map_v1.md:406`) — so (C) also presupposes a recorder change.

**What the ruling licenses.** One of (A), (B), (C), or none: for (A), specification work subject to §6.8's synthetic fractional-delay validation (`prereg_pulse_reflection_v6.md:615`–`:620`); for (B), analysis of the two-station branch once a bandwidth is declared; for (C), a re-derivation.

**What it would not license.** Acceptance for measurement. Only one route may be declared the measurement route for a given real run, and only after §6.8 validation (`:611`–`:613`). Nor implementation, nor any statement that one option is cheaper than another.

### R3. Is the gate-design rule recorded in `se_mapping_v1.md` §7.4 ratified or rejected?

The rule is put as four statements, drawn from `se_mapping_v1.md:818`: (i) no acceptance test may be built from the estimator's own constants; (ii) a null case must declare its truth independently of the estimator; (iii) a test that passes for every value of a parameter does not test that parameter; (iv) if ratified, the rule applies retroactively to `C1`–`C10`.

**Evidence.** `C3` case (i) is a pure forward wave with `Gamma = 0` (`prereg_pulse_reflection_v6.md:716`–`:721`). In the two forms that contain an impedance, the recovered ratio is identically zero exactly when the synthesis uses the same impedance as the estimator — in which case the case passes for any `Z0` and tests nothing about it — and is non-zero in proportion to the impedance error otherwise, in which case the verdict is a statement about `C2`'s subject and cannot be read as a statement about separation (`se_mapping_v1.md:818`). The summary sentence is at `:826`. The import structure that makes this general is the per-gate table at §7.3: `C1`, `C8` and the licence half of `C3` name the impedance split, no gate names either of the other two forms, four gates name no decomposition, and the two gates that import an impedance are `C2` and — through its licence — `C3`, the one gate that imports a propagation constant being `C6` (`:791`, `:808`). §7.5 records that no `C3` synthetic harness is established in any form (`:828`, `:832`).

The rule statements are general; the finding they rest on is per case, and ratification is easier to judge with the cases separated. In `C3` case (c) the impedance `Z0` has to be a number before the test runs: a synthetic case may declare it, and a captured record may not, so the passage `C3 -> C2` exists for captured records only (`se_mapping_v1.md:812`).

Case (a) is the same with `z0_power`, with one difference in its favour: its cross-section clause is satisfied by construction whenever the mode is placed on the sampled plane (`se_mapping_v1.md:814`).

Case (b) is the one non-vacuous form, and non-vacuous for a reason worth recording separately: it tests the declared propagation constant, because `beta` enters through an inter-plane phase that the record carries independently of the estimator's algebra (`se_mapping_v1.md:824`). That is the shape a gate must have for the rule to be satisfiable at all, and it is why statement (iv) can be applied retroactively without resolving `C1`–`C10` into untestable forms.

**What the ruling licenses.** Ratification makes the rule standing policy for gate design; the identification of the vacuous cases is then citable as a finding rather than as an opinion.

**What it would not license.** Rewriting any gate text, and any consequential change to `C1`–`C10`, in this round. Re-specifying the affected tests is implementation work and awaits the ratification; nothing of it is done here. Ratification also does not assert that any gate passes: §9.2 records that nothing in the mapping moves a gate and that no gate is marked passed, tested, measured or validated (`se_mapping_v1.md` §9.2, `:952`).

### R4. Conditional 18–60 pair — carried over verbatim from the v6 request (item 2)

**Status: open.** The text below is `te_review_v6_request.md:25`–`:31`, reproduced verbatim with its original numbering and its original status line. No ruling has been received on it, and no new evidence in this round bears on it.

### 2. Conditional 18–60 pair

Current status: excluded by default from the primary acceptance gate.

Derived requirement: 1.1171 steps peak-to-peak, against 1.5960 steps for the currently binding 60–120 pair. Basis: T_β 1.192° vs 1.703°, with 1° = 0.476463 ps and 1 ps = 2.098800°; source `evidence/phase_budget/`. Ratio 1.5960 / 1.1171 = 1.4287, so the requirement is 30.0 % smaller, equivalently ≈ 42.9 % greater timing precision.

Decision required: remain excluded / be retained as a secondary stress test / be admitted only after the measurement method independently demonstrates the stricter precision. Any admission rule must be frozen before experimental acquisition, and re-admission must not depend on whether its eventual experimental result looks good.

### R5. Milestone sequence (§12) — carried over verbatim from the v6 request (item 3)

**Status: open.** The text below is `te_review_v6_request.md:33`–`:49`, reproduced verbatim with its original numbering and its original status line. No ruling has been received on it.

### 3. Milestone sequence (§12)

The sequence in §12 is the implementer's own dependency mapping. No TE sequencing ruling is recoverable from the repo: a grep for `round-4` returns only v6's own disclaimer sentence.

The following nine-step order was received from you as a preliminary position. Please confirm or correct it, and state whether it is authoritative text that a v7 may cite as a ruling:

P1 Freeze and review the measurement protocol.
P2 Approve the measurement estimator.
P3 Validate its performance on synthetic records.
P4 Establish reliable local forward/backward wave extraction.
P5 Establish modal impedance and uncertainty.
P6 Implement and validate the opt-in terminated port.
P7 Directly measure source reflection.
P8 Pass the new PEC control.
P9 Only then validate PML.

Requested: the authoritative ordered sequence of capability validation, measurement implementation, source termination, PEC control and PML validation; the dependencies between them; which gates must pass before the first physical acquisition; and an explicit separation of (a) software implementation success, (b) demonstrated measurement capability, (c) validated physical result.

## Provenance of the quoted numbers

Ranks are counted as the number of singular values exceeding `1e-9` times the largest; Jacobians are formed by central differences of the model's own prediction, not by differentiating repository code. No repository code was executed for any number in this request and no simulation was run (`se_mapping_v1.md` §8.1, `:841`).

The proportionality residuals, the stacked factor `1.00024124`, and the `Z0`-free and two-station singular values are §8.2–§8.4 of the same document (`:849`, `:878`, `:890`). The `1.5960` steps / `1.703` deg budget at `1.067071823` deg/step, and the arm signature, are taken from `prereg_pulse_reflection_v6.md:729`–`:747` and `route_c_model_spec_v1.md` §2.5 (`:209`), as recorded at `se_mapping_v1.md:908`; the `C3` gate text is `prereg_pulse_reflection_v6.md:711`–`:727`.

Any number not anchored in one of those places is not quoted in this request.

## Material not located

Recorded as gaps rather than as findings, each with what was searched. The campaign's arrival picker: **NOT FOUND**, searched in the solver library and the pulse-path driver (`se_mapping_v1.md` §8.6, `:922`, on §1.4). A current channel on the pulse path: **NOT FOUND**; the recorder stores a summed `E_z` column and writes `V` only (`run_pulse.py:1634`, cited at `se_mapping_v1.md:922` and `capability_map_v1.md:406`). The campaign template's bandwidth: **NOT ESTABLISHED** (`route_c_model_spec_v1.md` §2.9, `:327`; `se_mapping_v1.md` §8.7, `:932`). Conditioning of the identified directions: **NOT ESTABLISHED** (`se_mapping_v1.md` §8.1, `:841`, and §8.7, `:932`). A `C3` synthetic harness in any form: **NOT FOUND** (`se_mapping_v1.md` §7.5, `:832`).

Two further gaps are recorded here rather than in the sections above, because no ruling in this request depends on either. The relation between `eta_eff` and either of the two frozen impedance definitions is **NOT CHECKED** (`se_mapping_v1.md` §7.2, `:776`, and §7.5, `:832`): the two are not shown to coincide and not shown to differ, and no number in this request uses either. A campaign picker's bias curve is **NOT ESTABLISHED**, because no campaign picker exists to measure one on (`se_mapping_v1.md` §8.7, `:932`); the transferability premise of option (A) is therefore unquantified in both directions.

The last gap is not a gap in the repository but in the record of the review: no authoritative sequenced ruling on capability validation, measurement implementation, source termination, PEC control and PML is recoverable, and item 3 of the v6 request (`te_review_v6_request.md:33`–`:49`) is carried forward as the way to obtain one rather than restated as a finding.

## What is not being asked

No implementation is requested: no estimator, picker, recorder or gate is to be written as a result of this request. No solve is requested, no host run is requested, and no commit is requested. Nothing is in flight and the machine is at rest. No gate verdict is requested beyond the three rulings above, and no answer to a gate is asked for in any other form.

No simulation was performed to produce this request. Every number quoted is model algebra on a declared synthetic template, computed from the published equations, with no repository code executed (`se_mapping_v1.md` §8.1, `:841`).

## What this request does not claim

It does not claim that `kappa` is established. `se_mapping_v1.md` §8.5 records only that a picker, being magnitude-scale invariant, does not need it, and that the premise a picker does need is the envelope's shape (`:908`). It does not claim that conditioning is established (`:932`).

It does not check, and does not attribute, the reviewer's positions on the v6 request: no position of the reviewer's is quoted, inferred or used anywhere in these documents.

It does not change the capability map's `C7` state, and it does not vouch for that state beyond what the map records. The entry reads **NOT BUILT** — no `R_src`, no `port_impl`, the drive a soft impressed current with no series impedance, the default still PEC — on `studies.py:3719`–`:3723`, `run_pulse.py:59` and `:885`, and zero hits for `port_impl` (`capability_map_v1.md:65`). The design note agrees: no `R_src`/`port_impl` symbol in `emfit/`, `src/` or `tools/` (`:405`). Both searches look for that one symbol name, and neither searched for the same capability under a different name. The residue is therefore exactly one open naming question — whether a terminated-port source exists under a name that was not searched for — recorded here as open and not resolved either way. No other part of this request depends on the `C7` state.

It does not move any gate. No gate is marked passed, tested, measured or validated, no capability is claimed, no record is shown to meet `prereg` §8, and nothing here is evidence about the physics (`se_mapping_v1.md` §9.2, `:952`).
