# TE request: three rulings on the identifiability result (host measurement campaign)

| Field | Value |
| --- | --- |
| Title | TE request 2026-12-12 -- host measurement campaign (round 2): three rulings on the identifiability ablation |
| What this is | a request for ruling, paste-ready. Not a ruling, not a protocol revision, not a freeze. |
| Addressed to | the Theory Engineer |
| Filed | 2026-12-12 |
| Date correction | The first filing of this request, commit `ed241e5`, carried 2026-12-13 in this table, in its title and in its filename. The environment was checked on receipt of the ruling: the container and host clock read 2026-12-12T03:30:39 UTC, the timezone is UTC with no local offset, and the owner's relay file is named for 2026-12-12T03:12. So 2026-12-12 is correct and the first filing was one day ahead. Corrected here. The reviewer's ruling cites the pre-correction filename `te_request_2026_12_13_identifiability.md`, which is this same document. No substantive content changed. |
| STATUS | BLOCKING REQUEST FOR RULING -- the campaign design cannot be written until R1-R3 are answered. Section 10 lists the Campaign B residuals the previous ruling already decided on 2026-12-12 and asks no ruling on them. |
| Bottom line | The measurement map we intend to use puts `beta` in its nullspace at every length count when the per-length offsets are free, so this campaign can defend a magnitude and cannot defend a phase; we need rulings on whether the bounded-offset prior is dead, whether magnitude-only publication is admissible, and whether one externally declared reference plane may be used to fix the offsets. Section 10 records that the Campaign B residuals carried in round 1 were decided on 2026-12-12 and asks nothing of them. |
| Supporting document | `docs/prereg/prereg_host_measurement_campaign_v1_identifiability.md` (1092 lines, 81,320 bytes, committed at `ecfedab`). Every number below is read out of its section J, which reads out of `.scratch/identifiability_run4.log` (479 lines, 39,162 bytes, EXIT 0, script runtime 449.01 s), produced by `python3 tools/analysis/identifiability_check.py` at commit `80c1657`. |
| Previous ruling | `docs/design/te_ruling_2026_12_12_host_campaign_r4_r8_r9.md` -- ACCEPT WITH CONDITIONS (decision line: "ACCEPT WITH CONDITIONS. Protocol remains DRAFT. No acquisition authorised."); those conditions are being carried into protocol v2, and no part of that ruling is reopened here |
| Not asked | no new physical claim, no re-argument of the campaign's purpose, no authorisation of acquisition, no reopening of DR-46 v2 (binding) or DR-70 (open) |

## 1. What changed since round 1

Round 1's ruling is accepted WITH CONDITIONS, and those conditions are being carried into protocol v2; nothing in
that ruling is reopened here. One item was left explicitly open: section 5.2(a) of the protocol said of the
identifiability question that 'This document has not done that algebra'. That algebra has now been done as a
measurement rather than an argument, by a tool that is new work committed after that ruling (commit `80c1657`).
`tools/analysis/identifiability_check.py` builds the real Jacobian of the measurement map and
reports rank, total nullity, the null directions, the residual norm at each null direction, an analytic-versus-
finite-difference cross-check, and synthetic noiseless fits from multiple random starts. Run log of record:
`.scratch/identifiability_run4.log`, 479 lines, EXIT 0, 449.01 s.

This result gates the campaign design. It decides whether `beta` is estimable at all from the measurements the
protocol specifies, and therefore whether the deliverable is a propagation constant or a magnitude.

## 2. The measurement map, as counted

- Measured: the one-port reflection `Gamma` at the launch-box line-side port, for one test-piece at each of `N`
  different line lengths, at a single frequency. Two real numbers per length, so `m = 2N` equations.
- Full parameterisation (6-real): the launch-error box as a Moebius map with six real parameters, plus `alpha`,
  plus `beta`, plus one short-plane offset per length. Total `p = 8 + N`, so `p` runs 9 to 17 over `N` = 1..9.
- Reduced parameterisation (`e11 = 0`, 4-real): four launch-box reals, `alpha`, `beta`, plus one offset per
  length. Total `p = 6 + N`, so `p` runs 7 to 15 over `N` = 1..9.
- The only structural restriction used is `e11 = 0`. No assumption is made that the box is reciprocal, lossless,
  small or scalar; those are precisely the restrictions that were doing the work in the protocol's unknown count.

## 3. The result -- what IS identifiable

Rank and total nullity of the real Jacobian, one free offset per length (section J.1 of the note):

| N | 6-real map: rank / nullity | `e11 = 0` 4-real: rank / nullity |
| --- | --- | --- |
| 1 | 2 / 7 | 2 / 5 |
| 2 | 4 / 6 | 4 / 4 |
| 3 | 6 / 5 | 6 / 3 |
| 4 | 8 / 4 | 8 / 2 |
| 5 | 10 / 3 | 9 / 2 |
| 6 | 11 / 3 | 10 / 2 |
| 7 | 13 / 2 | 11 / 2 |
| 8 | 14 / 2 | 12 / 2 |
| 9 | 15 / 2 | 13 / 2 |

Read as total nullity, that is 7, 6, 5, 4, 3, 3, 2, 2, 2 over `N` = 1..9 in the 6-real map, and 5, 4, 3, 2, 2,
2, 2, 2, 2 in the `e11 = 0` map.

With ONE declared plane of offsets -- a single shared offset instead of one free offset per length -- there is one
offset in place of `N` of them, so the 6-real mode has `p` = 9 (six launch-box reals + `alpha` + `beta` + the single
shared offset), and rank 8 with nullity 1 is then a complete count. The rank saturates at 8 from `N` = 4 under the
6-real map and at 6 under the `e11 = 0` map (`p` = 7 there) from `N` = 3.

The one remaining null direction is NOT `beta`. It is the offset gauge of note C.3, equation (9):
`(P, e11) -> (P x, e11 x)` with `x = exp(-2 gamma delta)` and `e00` fixed, so `delta` trades against a rescaling of
`(P, e11)` and is never determined -- the calibration fixes `(e00, P x, e11 x)` and never `delta` itself. `beta`
itself is recovered, to between 1.6e-14 and 3.6e-13 from every start (3.611e-13 at `N` = 4, 5.006e-14 at `N` = 7).
What the gauge costs is narrower: `|Gamma_DUT|` is invariant only up to `exp(2 alpha delta)` = 1 + 2.59e-4 at one
0.4 mm cell, and the DUT phase is referred to the declared plane.

This is why one declared plane is the only prior that makes `beta` identifiable -- and a declared plane is a
declaration, not a measurement. Below those counts the system is underdetermined for a different reason: the offsets
no longer grow with `N`, so there are too few equations -- `m = 2N` is below the rank-saturating 8 (`N` = 4) or
6 (`N` = 3).

## 4. The result -- what is NOT identifiable

With free per-length offsets, `beta` is unidentifiable at EVERY `N`, and adding lengths does not help. Two
constructed directions are in the nullspace at every `N` from 1 to 9, in both parameterisations:

    v_a = beta scaling:  (alpha, beta, T_k) -> (lam alpha, lam beta, T_k / lam)
    v_b = plane shift :  (P, e11) -> (P, e11) exp(2 gamma CELL),  T_k -> T_k + CELL

- The residual norm at these directions is 4.798e-19 to 7.045e-18 (dimensionless, analytic Jacobian, 18
  free-mode rows): numerical zero. Identifiable directions sit many orders of magnitude above.
- The two are independent, not near-parallel: `abs(cos(v_a, v_b))` rises from 0.2123 at `N` = 1 to 0.5773 at
  `N` = 9 (0.5224 at `N` = 7). `v_b` is the plane-shift gauge already identified in note C.3, equation (9), so it is
  not new; `v_a`, the beta-scaling direction, is what is new, and it is what makes `beta` unidentifiable.
- The total nullity only reaches its floor of 2 at `N` = 7 in the 6-real map (`N` = 4 in the `e11 = 0` map), and
  that floor IS the 2-dimensional span of `v_a` and `v_b`. It is a floor, not a vanishing.
- This is not a solver artefact. The analytic Jacobian is cross-checked against central differences (relative
  Frobenius difference 8e-11 to 4.9e-10, ranks agreeing in 36 of 36 rows), and the reason a
  finite-difference-only version of the check wrongly failed the shared-offset case is documented in the note.

This is the load-bearing fact of the request: the campaign's minimum-`N` argument cannot succeed as stated,
however many lengths are run, as long as the offsets are free.

## 5. The one measurement that would brake it, and why we cannot make it

A known termination at the far end would supply a third, independent relation and break the beta degeneracy.
In this geometry it is not available, and the reason is reachability, not cost or time:

- The strip runs through the six-cell absorber to the far `x` wall, so the guided mode is terminated by that
  layer and not by the metal behind it.
- DR-65 (`docs/design/defect_register.md`, around line 1317), status FIXED, reads: "a load inside the far absorber
  reports `Gamma = 0` for any element". It is invoked here as a load-position guard, not as a live defect: a load
  inside the absorber is not a load, because the layer removes the outgoing wave before the reflection can return,
  so the extraction reports `Gamma = 0` whatever the element is.
- The reachability argument itself is carried in the note at lines 85-87, 425-439 and 989-990.
- Making the far wall PEC therefore does not produce a short at the far wall. The reflection would be neither -1
  nor 0 and would not be known. A short that is invisible is not a known termination.
- The only place a termination is well posed is inside the interior (a column, not the wall). That is a different
  geometry from the banked runs and is not in the matrix.

So the measurement that would settle `beta` exists in principle and is unreachable as the tree stands. Measurement
time is not what blocks us; if it were, we would run it.

## 6. What we can still publish, and the price

- **Magnitude.** The magnitude of `Gamma_DUT` survives at `<= 0.56` percent worst case. The exact worst value in
  the ablation is -5.576e-3, at `lam` = 1.40 and `T0` = 21.6 mm.
- **Phase.** The phase is recoverable only by granting exactly the freedom that destroys `beta`. With the plane
  free to move the phase damage is exactly 0.000e+00 and 0.0 deg; with the plane pinned at its declared `T0` the
  damage is already -5.34 deg at `lam` = 1.01, against a budget of 5.19 deg at `T` = 21.6 mm (4.80 deg at 20.0 mm).
  The phase is therefore destroyed at the smallest perturbation tested, not only at large ones.
- **DECLARED, not measured.** The ablation scales `alpha` to `lam` times `alpha` AND `beta` to `lam` times
  `beta`, holding the loss tangent `alpha / beta` fixed. Stated plainly: the magnitude robustness is a statement
  about `alpha`, and the phase sensitivity is a statement about `beta`. If `alpha` were held fixed instead, the
  pinned-plane magnitude damage would be exactly zero and only the phase would move.
- No phase claim is made in this request, and none is made in the note.

## 7. The prior that did not work

A bounded-`delta` prior -- offsets confined to one 0.4 mm cell -- does not rescue `beta`. At the three tested cases
the multi-start spread of `beta` is 0.9, 3.4 and 4.2 percent LARGER than the unbounded spread (factors 1.009,
1.034, 1.042), while the fitted residual rises from 3.4e-7 to 6.7e-5 in the full-map `N` = 7 case, from 9.9e-16 to
1.3e-2 in the `e11 = 0` case, and from 4.7e-7 to 2.0e-6 at `N` = 9, and the bounded fit leaves 0 to 2 offsets pinned
on the bound per start. The mechanism is that the beta-scaling direction scales the offsets rather than translating
them: at `lam` = 1.37 the required offset motion is 13.5 to 14.6 cells, so a one-cell box makes the true solution
inadmissible and the optimiser trades a small residual for a large beta wander. A bound on `delta` is not a
substitute for a declared plane.

## 8. The three rulings requested

Two of the three bear on whether ANY route to `beta` exists at this geometry: R1 asks whether a one-cell bound on
the offsets is such a route (we argue not), R3 whether one declared reference plane is (we argue it is, as a
declaration). R2 then decides what is published if neither is granted. R1 and R3 are therefore the primary rulings
and should be answered first; R2 follows from them, and is listed first only because the deliverable blocks v2.

### R1 -- Is bounded-`delta` dead as a prior, or may it be used to declare `beta` estimable?

**Question.** May any campaign text cite a one-cell bound on the per-length offsets as making `beta` estimable?
**Options.** (a) Dead: a cell bound is not a prior that restores identifiability, and no text may say it does.
(b) Admissible: a pre-registered cell bound may be declared, and `beta` quoted with the bounded-fit spread as its
uncertainty.
**Our recommendation.** (a).
**Under (a).** No `beta` claim is made from free-offset data at any `N`; the bounded-fit numbers stay in the note
as a negative result.
**Under (b).** We would have to publish the bounded-fit spread as the uncertainty. At the three tested cases that
bounded spread is 0.9 %, 3.4 % and 4.2 % LARGER than the unbounded spread (factors 1.009, 1.034, 1.042; bounded
0.7442 against unbounded 0.7199 at full-map `N` = 7, 0.7896 against 0.7825 at `e11 = 0` `N` = 7, 0.7708 against
0.7397 at full-map `N` = 9) -- the bound makes the spread slightly worse, it does not shrink it -- while the fitted
residual rises and 0 to 2 offsets park on the bound. So under (b) we would publish a `beta` whose spread is no
smaller than the unconstrained fit's, with the fit compensated by offsets sitting on the wall. We do not recommend
publishing that as an estimate, and we would be stating a number whose size is our prior, not our data.

### R2 -- Is a magnitude-only published `Gamma_DUT` acceptable, or must the complex value be published?

**Question.** Does this campaign publish magnitude with a stated bound and the phase withheld, or does it publish
complex `Gamma_DUT`, which needs a `beta` route granted under R1 or R3?
**Options.** (a) Magnitude-only is admissible, with the bound `<= 0.56` percent and the alpha co-scaling declared
in the same sentence. (b) Complex `Gamma_DUT` is required; declare `beta` unmeasurable and stop.
**Our recommendation.** (a).
**Under (a).** Protocol v2 is written with a magnitude deliverable, phase explicitly withheld and the reason
recorded; the register row carries magnitude only.
**Under (b).** This is conditional on R3: if R3 is also answered (b), no `beta` route is left at this geometry, so
the campaign stops and the value it would have delivered is deferred to a geometry with a known termination; if R3
is answered (a), the campaign continues with a complex deliverable under the declared plane. We are content with the
stopping answer if it is the ruling; we are not content to imply a phase we cannot defend.

### R3 -- Is one externally declared reference plane acceptable, or is that circular?

**Question.** May the per-length offsets be fixed by ONE externally declared reference plane, with the declaration
published as a declaration, in which case the remaining nullity is 1 from `N` = 4 (6-real) or `N` = 3 (4-real)?
**Options.** (a) Acceptable as a declaration: the plane is fixed externally, published, and `beta` is then
estimable in the sense the note shows (recovery between 1.6e-14 and 3.6e-13 from every start in noiseless
synthetic fits). (b) Circular: a declared plane carries the `beta` dependence it is meant to remove, so it cannot
support a `beta` claim.
**Our recommendation.** (a), explicitly as a declaration and not as a measurement -- and if you rule (b), then
R2 decides the campaign's scope, because no `beta` route remains other than the unreachable termination of
section 5.
**Under (a).** Protocol v2 declares the plane, states that the declaration is a prior, and the register row
carries magnitude plus the declared plane.
**Under (b).** The declared plane is withdrawn from the design; the campaign is magnitude-only by ruling, and the
protocol must say so.

## 9. What happens after the ruling

On receipt we register the amendments against the decision queue and the defect register as directed, write
protocol v2 to the rulings above (deliverable, prior status, plane status), return v2 to you for re-review, freeze
the approved bytes and hash them, and only then run on the host. Nothing blocks on hardware until the ruling
lands. The ablation is complete; no further analysis is queued behind it, so the ruling is the only open gate on
the design.

## 10. Not asked this round: the residual items the previous ruling already decided

Campaign B residuals R4, R8 and R9 were carried in round 1 and are named here only so that nothing appears to
have been dropped. None is reopened and no ruling on any of them is requested. All three citations are to
`docs/design/te_ruling_2026_12_12_host_campaign_r4_r8_r9.md` -- the ruling whose reviewer date is 12 December
2026, filed 2026-12-12, ruling body 16,062 bytes, content_sha256
`625dd1534884488420d633a7b3cd0af763378fd2b029dcb828d6d7f2139c1ef6`, a RELAY by its own header.

**R4 -- the retention rule: DECIDED.** Section D of that ruling: "RULING: ACCEPT BOTH THE IGNORE-RULE LEVEL AND
THE MANIFEST LEVEL." The manifest level is stated as "The manifest is the run's completion authority", the
ignore-rule level as a requirement that "The `.gitignore` rules for `temp/` and `*.npz` must not silently swallow
campaign outputs", and the ruling records that this "satisfies R4's missing enforcement-level decision." What is
left is implementation and it is ours: a narrow tracked campaign output path, a `git check-ignore` test over it,
and a per-run manifest committed before acquisition. Protocol v2 carries it.

**R8 -- Rule 23: DECIDED.** Section E: "RULING: ACCEPT. VERBATIM ADOPTION OF THE PROJECT'S RULE 23 IS APPROVED."
The adopted text is the statement and remedy of `docs/design/completeness_claim.md` section 10 (statement
paragraph 334-339, remedy 341-343), with one clarification to implement: legitimate states such as `DEGENERATE`,
`NOT_APPLICABLE` and `NO_REFERENCE` "must be represented as explicit, non-null outcome statuses." What is left is
implementation and it is ours.

**R9 -- the decision-register authority: the reviewer's part is answered; the owner's is open.** The 11 December
ruling asked that exact recovery from repository history be attempted first, and that attempt now has an outcome:
no commit reachable from HEAD has ever added, modified or deleted `docs/design/decision_register.md`, and the path
is absent from the working tree. Section F of the 12 December ruling then rules that no evidence establishes that
file as an authority and that the owner "must explicitly designate a decision-register authority or state that
none is currently designated"; the section following it supplies a recommended one-line designation. That is the
project owner's act and needs no reviewer action, so it is not requested here.
