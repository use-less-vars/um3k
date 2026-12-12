# Pre-registration: host measurement campaign, protocol v2

File: `docs/prereg/prereg_host_measurement_campaign_v2.md`

Status: DRAFT. NOT REVIEWED. NOT FROZEN. NOT HASHED. No acquisition is
authorised. No host run is authorised. No work item is started. Host access has not
been granted.

Relationship to v1: candidate successor to
`docs/prereg/prereg_host_measurement_campaign_v1.md` (621 lines, DRAFT, not
frozen). v1 is not amended, withdrawn or superseded by this draft; until this file
is reviewed and frozen it has no more authority than v1, and neither is a protocol
of record.

Authority: `docs/design/te_ruling_2026_12_12_identifiability_ablation_r1_r3.md`
(155 lines; "the ruling"), which governs. The 31-item checklist in
`docs/design/identifiability_ruling_constraints.md` (61 lines) is derived from the
ruling and is NON-AUTHORITATIVE, a checking aid only. The 1092-line
`prereg_host_measurement_campaign_v1_identifiability.md` ("the note") is analysis,
not protocol; `identifiability_offset_model_provenance_probe.md` (152 lines; "the
probe") records where its offsets come from.

Owner declaration: the shared reference plane is declared by the owner on 2026-12-12,
given directly and recorded verbatim at 3.7. It is a commitment to the plane, not a
coordinate; 3.6 remains open. The draft status above is unchanged: the declaration
authorises no acquisition and no host run.

Nothing here is a measurement; every number is quoted from a cited source so that
it can be checked. The ruling's closing line governs: "Protocol v2 may be drafted.
No acquisition or host run is authorised."

## 1. Selected deliverable

1.1 Selected: a magnitude-only statement of `|Gamma_DUT|`, referred to the declared
common reference plane of section 3, published with the worst-case bound of section
5 quoted in the same document, never by cross-reference.

1.2 Withheld: `arg Gamma_DUT`, at every stage, in any table, figure, file, field or
summary, never encoded as zero or as a numeric placeholder - a phase column is
absent, not empty. Not produced either: a complex `Gamma_DUT`, a complete complex
S-parameter, or any claim that one was measured.

1.3 `beta` is quoted only under section 3, and only as "beta identifiable
conditional on the declared common reference plane": never as measured, never as
identifiable without a prior. Every published number carries a plane tag; one
without a tag is a defect. R2 authorises 1.1 and 1.2 and R3 does not override it -
the declared plane buys a conditional `beta`, not a phase.

## 2. Negative results carried forward

2.1 R1, the one-cell bound on per-length offsets, does not restore identifiability
of `beta`: the beta-scaling null direction persists at every length count N = 1..9
in both parameterisations. The bounded-fit ablation made the multi-start spread of
`beta` larger, not smaller, by 0.9%, 3.4% and 4.2% in the three tested cases, the
fitted residual rising in each; 0 to 2 offsets were pinned at the bound. The offset
movement the beta-scaling direction requires is 13.5 to 14.6 cells, so a one-cell
box excludes the true solution and the fit is inadmissible there.

2.2 Consequences, binding on this draft and on anything derived from it: no claim
that a one-cell bound, or any bound, makes `beta` data-identifiable; bounded-fit
numbers are prior-constrained fits only, never a measured `beta` with a
data-derived uncertainty and never a basis for a complex DUT claim; the R1
conclusion is quoted with its scope (the tested bound, the tested model) and not
widened into a claim about every physically justified prior; and a spread
comparison reports its direction, "unchanged to within" being prohibited - the
bound made the spread larger by 0.9%, 3.4% and 4.2%.

2.3 Free-offset model: nothing here presents per-length free offsets as identifying
`beta` at any number of lengths. They constrain only the ratio alpha/beta, and two
exact null directions remain - a beta scaling (alpha, beta, T_k) -> (lambda alpha,
lambda beta, T_k / lambda), and a plane shift (P, e11) -> (P, e11) exp(2 gamma
CELL) with T_k -> T_k + CELL, both at numerical zero - so no matrix of free-offset
rows identifies `beta` and no rank count rescues it. Declaring every per-length
offset known is a stronger prior than the ruling permits: it removes the exact null
space but not the stiffness (probe S6.1), and the campaign neither uses it nor
presents it.

2.4 Provenance. The offsets exercised in the analysis are hand-chosen constants in
a data generator, not measurements: free mode sets 0.5 * sin(2.3 k + 0.7) cells for
length k, shared mode one constant of 0.32 cells, and neither number appears in the
note (probe S1). Whether the real offset is per-length or shared cannot be inferred
from any fit; it is a physical premise (section 4), never a finding.

## 3. Declared common reference plane

3.1 What is declared: one reference plane, by coordinate and definition, at which
the short offset is declared common to every length and at which the published
magnitude is referred. It is a declaration, not a measurement, and is named as a
declaration wherever it is used.

3.2 The seven conditions of R3, as obligations here:

1. Declared independently of the campaign measurements and of any fitted `beta`.
2. Coordinate and definition fixed in writing before acquisition, in the record of
   3.4.
3. The same physical reference-plane convention for every line length.
4. One genuinely shared offset; physically independent per-length offsets are not
   replaced by one shared variable merely to obtain full rank.
5. Declaration, source and uncertainty recorded here and at freeze.
6. Not adjusted after results are seen, and not moved to improve residuals, fit
   stability, or agreement with a preferred `beta`.
7. Every report says "beta identifiable conditional on the declared common
   reference plane"; none says or implies that `beta` was measured independently of
   a prior.

3.3 What survives the declaration. It removes the beta-scaling direction, not
everything: one null direction remains, associated with the offset gauge rather than
with `beta`. For the map Gamma_meas,k = e00 + P x z_k / (1 + e11 x z_k) with
x = exp(-2 gamma delta), the gauge (P, e11) -> (P x, e11 x) at fixed e00 leaves the
observations unchanged, so the calibration determines (e00, P x, e11 x) and never
delta: the calibrated reflection is Gamma_DUT / x = Gamma_DUT exp(+2 gamma delta),
referred to a plane shifted by delta. Reports describe this gauge, state that the
declared plane remains part of the definition of the published quantity, and
declare the residual magnitude dependence of up to exp(2 alpha delta) - 1 = 2.59e-4
for one 0.400 mm cell at the banked alpha of 0.32357301 Np/m.

3.4 Declaration record, fixed before acquisition and carried into the freeze
record: the plane coordinate in metres and in grid columns on the 0.400 mm mesh;
its definition in words, including how the short's offset convention applies at
every length; the source of the number (drawing, fixture CAD or micrometer reading)
at file granularity; its uncertainty in metres and in radians at the fitted `beta`;
date and author; and the sentence stating that it was declared before acquisition
and independently of any fitted `beta`.

3.5 If the premise fails, the free-offset model of 2.3 applies again, `beta` is
unidentifiable, and the campaign must not publish `beta` or a complex DUT reflection
from this route. That is a stop, not a fallback to another estimator.

3.6 TO BE DECIDED: the numeric plane coordinate, its definition and its uncertainty.
Decider: the fixture record or drawing, independent of the campaign, entered in 3.4
and restated at freeze. Until it exists, item 2 of 3.2 is unsatisfied and no `beta`
may be quoted. The declaration of commitment itself is recorded at 3.7 and is
owner-direct; that does not fill this gap.

3.7 Owner declaration of the plane, and what it does and does not close. The plane
of 3.1 is declared by the owner of the measurement, not inferred by the analyst. The
declaration was given directly, in the owner's own words, on 2026-12-12, and is
recorded verbatim because the wording is the record:

    "I agree with the shared testplane. Lets go, lets build this machine"

Given directly in answer to the request that asked for it, so it is an owner
statement and not a relay of one. What it closes: the choice of a declared common
reference plane over per-length offsets is no longer a recommendation awaiting a
decision; it is decided, dated and attributable. What it does not close: 3.2 item 2,
because a commitment to the concept is not a coordinate. 3.6 stands unchanged and no
`beta` may be quoted until the numeric plane coordinate and its uncertainty are
entered in 3.4 from a source independent of the campaign. The declaration is recorded
as "owner-declared 2026-12-12; numeric definition pending the fixture record" and
must not be cited as satisfying 3.2 as a whole.

Two disclosures, made here rather than left to be discovered. First, the owner gave
the declaration with the identifiability analysis of section 2 in view; it was not
made in ignorance of the result that the alternative is unidentifiable. Whether that
bears on 3.2 item 1 - declared independently of the campaign measurements and of any
fitted `beta` - is put to the reviewer at round 3 and is not resolved by this
paragraph. Second, the declaration commits the campaign to acquiring a device row
(11.1); it does not create one, and a row that does not exist yet cannot satisfy 6.1.

## 4. Physical basis, and what it can and cannot carry

4.1 The premise is physical: that the offset between the short's actual and assumed
positions is common to all lengths within the declared tolerance. The ruling shows
`beta` identifiable conditional on that parameterisation; it does not show that the
real setup satisfies it, and this protocol claims no more.

4.2 The available support, at its true strength. The tree's one documented
offset-like defect is a port-plane half-cell mismatch invariant in k: 0.030702 rad =
1.759 degrees at every k on the 0.267 mm mesh, 0.046560 rad = 2.668 degrees on the
0.400 mm study mesh, because a plate-current read at column k is centred at
(k + 0.5) cell while the voltage at column k sits at k cell. Moving both reads by
one cell relocates the misalignment and never removes it, so no integer-cell offset
converges, and choosing the offset that minimises a disagreement metric would be
selection on the outcome. A k-invariant defect is a shared defect: support for the
shared parameterisation, not proof of it, and no evidence about the fringe.

4.3 What no analysis can supply. The note's "real and unknown" delta_k, sized as
mesh quantisation plus a fringe, is an assumption; the protocol text it cites says
in the same breath that the short contributes one unknown offset per length and that
"This document has not done that algebra". The campaign inherits an assumption, not
a measurement.

4.4 The fringe, the weakest clause. The protocol requires the fringe negligible at
the measurement plane or identical between runs; the second branch is weaker than it
looks, since an identical fringe makes f a constant rather than unity, and a 1%
fringe amplitude error is a 1% magnitude error, roughly ten times the 1.1e-3
step-sensitivity band. The campaign adopts the first branch only - demonstrated
negligible at the declared plane, or the row is not used to quote `beta` - and that
demonstration is a design-time obligation, not a post-hoc argument.

4.5 Falsifiers, and their honest power. The design-time tests are the residual of an
over-determined system, the same short at two station windows, one short at two step
counts, and a beta box recovered from two disjoint length subsets. The outcome is
one-sided: disagreement falsifies the shared premise and stops the campaign under
3.5, while agreement does not confirm it, because free per-length offsets spend
those degrees of freedom absorbing exactly this kind of disagreement. Agreement is
reported as "not falsified", never "verified".

4.6 TO BE DECIDED: which tests of 4.5 stop the campaign and which are diagnostics,
with a numeric threshold for each. Decider: the freeze record, written before
acquisition, since a threshold set after the data are seen is not a test.

## 5. Limitations on phase, and the magnitude bound

5.1 The bound. The worst-case magnitude sensitivity of the published `|Gamma_DUT|`
is no more than 0.56%, under the declared perturbation model in which alpha and beta
are scaled together by a factor lambda up to 1.40 while the loss tangent alpha/beta
is held fixed. The figure is the pinned-plane magnitude damage
exp(-2 alpha (lambda - 1) T0) = 0.9944 at lambda = 1.40 and T0 = 21.6 mm, i.e. the
measured -5.576e-3. Every statement of the bound names this model in the same
sentence, quotes the figure in the same document as the magnitude it accompanies,
and never cites it elsewhere by cross-reference.

5.2 The alpha-fixed variant, stated alongside and never omitted. With alpha fixed
and only `beta` scaled, the pinned-plane magnitude damage in the tested ablation is
exactly zero and only the phase moves: -5.34 degrees already at lambda = 1.01, -26.68
degrees at lambda = 1.05 (-28.81 at 21.6 mm), +162.6 degrees at lambda = 1.37,
+146.59 degrees at lambda = 1.40. The phase budget from a bounded |dbeta|/beta of at
most 0.9% is at most 5.19 degrees at T = 21.6 mm and 4.80 degrees at T = 20.0 mm, and
is already exceeded at lambda = 1.01. That asymmetry is why the deliverable is
magnitude-only.

5.3 The invariance that must not be mistaken for phase support. If the DUT plane may
move with the gauge, magnitude and phase are both exactly invariant (0.000e+00 and
0.0 degrees at lambda = 1.01, 1.05, 1.37, 1.40, at 20.0 mm and at 21.6 mm). That is a
statement about a moving plane; the campaign's plane is declared and fixed under
section 3, and the invariance is recorded only so that it cannot be read as evidence
that the phase is publishable.

5.4 What the bound is not: a statistical confidence interval, an unconditional
physical uncertainty bound, or a proof of solver accuracy. It is a conditional
model-sensitivity result, and none of those descriptions may be attached to it.

5.5 Phase handling, as a rule. The withheld phase is not published, not estimated for
publication, not encoded as zero, not replaced by a numeric placeholder. The banked
artefact cannot manufacture one: its `s11.magnitude` and `s11.phase_deg` come from
different estimators at different planes (magnitude from a two-wave fit referred to
z = 0 and not de-embedded, phase from a one-wave station fit at the port plane), so
joining them does not yield one complex number, and the artefact labels the pair a
diagnostic, not graded. Any future phase deliverable needs its own review and freeze
of the plane prior, in its own document.

## 6. Pairing of the run matrix with the analysis

6.1 Matrix and analysis must be consistent (ruling). Two v1 defects are closed here
as rules, because each would break the count: the unknown count is stated once, in
reals, and the matrix must supply it (v1 stated 4 and 6 reals in different places,
and its matrix contains no device measurement); and no row may name a flag that does
not exist or a cells figure the geometry cannot produce (v1's M5 named `--n-line` for
`--load-at-mm`). Every row is listed at freeze with flags, step count, cells,
expected wall time and the analysis term it feeds; a row feeding no term is removed,
and a term with no row is a defect.

6.2 Coverage, in reals. Each shorted length contributes one complex observation,
i.e. 2N reals, at one plane. P-CUT is where the short estimator is defined; P-PORT is
not a second observation but P-CUT moved by a declared de-embed distance the campaign
inherits from `deembed_distance_m` rather than chooses. A matrix on P-CUT and P-PORT
therefore supplies 2N reals, not 4N, and is not counted twice. The S21 two-plane pair
is a genuine second-plane route but is not admitted - the two-plane acquisition
specification is marked NOT PASSED and no record is admitted - so it supplies nothing
here.

6.3 Counting for the shared parameterisation. With a common offset and e11 = 0 the
map supplies 4 reals and the minimum identifiable length count is N = 3; with a full
Moebius map and a common offset it supplies 6 reals and the minimum is N = 4; rank
saturates at 6 and 8. The matrix supplies at most one of those lengths, being one
geometry, so one redundant observation is added on top of the minimum: N = 5
restricted, N = 7 general. TO BE DECIDED: which reading is adopted. Decider: TE.

6.4 Over-determination is not optional. At the minimum count the system is exactly
determined and a local method can fail: in the exactly determined free-offset case
(p = 12 against m = 8) one start ended at alpha 0.50487653 and 5.3e-03 relative beta
after 2500 iterations, while the over-determined cases converged. `rank' == p'`
describes the Jacobian at the true point, not convergence, and a near-null direction
at s_min/s_max = 8.1e-07 is what that failure looks like. Hence the redundant
observation and a multi-start report.

6.5 Stiffness, and which parameter is weak. Declaring the plane removes the null
direction but not the stiffness, and the smallest identifiable count is the worst
case: cond' = 6.573e+05 for the shared full map at N = 4 (7.529e+04 at N = 7,
3.153e+04 at N = 9), 4.463e+04 for the shared e11 = 0 map at N = 3. The stiff
direction is not `beta`: in the shared declared case the smallest right singular
vector is alpha -0.997129 against beta -0.065094 (s_min'/s_max' = 1.521e-06), while
in the free case it is `beta` (0.996317 at N = 4). So alpha is never left implicit:
it enters the published magnitude through exp(-2 alpha T), which at T = 21.6 mm is
0.986119, so an alpha = 0 branch is wrong by 1.39% and even a 10% alpha error moves
the magnitude by about 1.4e-3, beyond the 1.1e-3 step-sensitivity band. Alpha is
reported with `beta`, or neither is reported.

6.6 Termination rows. No row may terminate at the far wall and be described as a
short: the PEC boundary behind the six-cell absorbing layer does not become an
observable modal short merely because the outer wall is PEC; no such run may serve as
a known Gamma = -1 calibration standard at this geometry without a demonstrated,
physically reachable termination; and the earlier conditional code-change
authorisation is never cited as evidence that the far-wall arrangement provides one.
An admitted termination is an interior shunt boundary condition at a declared node
column of the 0.400 mm grid.

6.7 Matrix geometry. TO BE DECIDED, against two worked candidates. Option A moves the
station window to 10.4-16.8 mm (9 stations, columns 26..42 step 2, span 6.4 mm) with
the termination at columns 44..55 (17.6-22.0 mm), standoff 0.8-5.2 mm, travel 4.4 mm,
2.05 rad = 117 degrees of beta lever, n_line 54, 289168 cells, 41.0 s measured or
80.0 s on the ladder rate per row. Option B grows the mesh to n_line 64 and 335808
cells, keeps the frozen 10.4-20.0 mm window, terminates at columns 51..65
(20.4-26.0 mm), travel 5.6 mm, 2.61 rad = 149 degrees, 44.3 s measured or 92.9 s on
the ladder rate. Both use the 0.400 mm column grid. Deciders: a TE ruling on whether
the frozen station window may move; for the termination columns and standoff, the
fringe demonstration of 4.4.

6.8 Consequences reported with any result: both options shorten the beta lever from
the frozen 8.4 mm window (112.0 degrees), and the 6.4 mm window costs 8.4/6.4 = 1.31
in sigma_beta. Lever, standoff, length count and conditioning sit next to every
quoted `beta`, and the station window must lie wholly in front of the nearest
termination in every row, or the row is not a measurement of the line.

6.9 Cost. TO BE DECIDED: the envelope and the sample rate it is computed on. On the
ladder rate of 0.033333 s/step: 640.0 s for the restricted matrix against a 1760.8 s
envelope (36.3%), 800.0 s for the general reading (45.4%); on the banked rate of
0.017066 s/step: 327.66 s (18.6%) and 409.58 s (23.3%). The rates differ by a factor
1.95, so the protocol states which it uses. Decider: the freeze record, on the rate
the existing artefacts were produced at.

6.10 The device row. That the campaign acquires a device row is decided, by the
owner, on 2026-12-12 (3.7, 11.1); the banked loaded record is not used. What is not
decided is the row itself. It is not listed at 6.1 because its geometry, step count,
cells figure, expected wall time and analysis term are not yet fixed, and inventing
them here would be the v1 defect that 6.1 exists to close. Until it is listed, the
magnitude term of 6.2 has no row behind it, which 6.1 calls a defect; this paragraph
leaves that on the record rather than papering over it. The row must satisfy 6.6 on
termination, 6.7 on geometry and 6.9 on cost, and it is specified in one place only.

## 7. Uncertainty, tolerances and residual handling

7.1 Three uncertainty classes are reported separately and never combined into one
number: the statistical class (z0_sigma_stat); the class propagated through `beta`
and the curvature (z0_sigma_beta); and model form, for which the 27% inter-estimator
spread is the only banked figure. The 0.56% bound of section 5 belongs to none of the
three.

7.2 `z0_sigma_beta` is absent from the banked artefact: `line.sigma_beta_from_curvature`
is not present and `beta_two_wave` equals `beta` to the last digit, so no beta
uncertainty can be inherited. Any data-derived uncertainty is computed by this
campaign from its own rows, with the sensitivity stated: d(phase)/d(beta) = -2T =
-43.2 mm per rad/m at T = 21.6 mm.

7.3 Step-count sensitivity. The same quantity is measured at two step counts; if
`|S11|` moves by more than 1.1e-3 the row is unconverged and does not count. That band
is also the reference against which the gauge figure of 2.59e-4 and the alpha branch
error of 1.39e-3 are read.

7.4 Fit residual. A row whose residual exceeds the stated relative tolerance fails
and no `beta` is quoted from it. TO BE DECIDED: the numeric tolerance; candidate 1e-3
relative, as in v1. Decider: the freeze record.

7.5 Plane tolerance. TO BE DECIDED: the largest admissible uncertainty on the declared
plane coordinate, in metres and in radians at the fitted `beta`, small enough that the
declaration is a prior and not a free parameter. One 0.400 mm cell is 10.671 degrees at
the fitted `beta` and the phase budget of 5.2 is at most 5.19 degrees, so a tolerance
above roughly half a cell supports no phase-adjacent statement. Decider: the record of
3.4.

7.6 Residuals no design choice removes: the gauge of 3.3 (one cell of declaration
error is 2.59e-4 in magnitude, inside the 1.1e-3 band, and 10.671 degrees in phase,
far outside); the intercept e00, which the gauge does not touch; and the k-invariant
half-cell port mismatch of 4.2, absorbed by the shared offset rather than by `beta`.

## 8. Prohibitions

8.1 No claim that any bound on the per-length offsets makes `beta` data-identifiable.
8.2 No bounded-fit number presented as a measured `beta` or with a data-derived
uncertainty.
8.3 No complex DUT claim resting on a bounded-delta result.
8.4 No free-offset model presented as identifying `beta` at any number of lengths.
8.5 No spread comparison without its direction, and no "unchanged to within".
8.6 No publication of `arg Gamma_DUT`; no complex `Gamma_DUT` assembled from a
magnitude plus an unsupported phase; no zero or other placeholder in a phase field.
8.7 No implication that magnitude-only publication establishes a complete complex
S-parameter, or that one was measured.
8.8 No description of the 0.56% figure as a statistical confidence interval, an
unconditional physical uncertainty bound or a proof of solver accuracy, and no
statement of it omitting the co-scaling model of 5.1.
8.9 No use of a PEC-behind-absorber far-wall arrangement as an observable modal short
or as a known Gamma = -1 standard, and no citation of the earlier conditional
code-change authorisation as evidence that it is one.
8.10 No adjustment of the declared plane after results are seen; no choice of plane or
of offset convention made to obtain full rank.
8.11 No number published without a plane tag, and no `beta` published without the
wording of 3.2 item 7.
8.12 No claim that the ruling authorises acquisition or a host run.

## 9. Capture, retention and provenance

9.1 A manifest is written and its sha256 recorded before the run. A missing artefact
is a failed run, not a partially successful one.

9.2 The retained set holds, per row, the flags actually used, the step count, the
cells, the wall time, the plane tag and the analysis term fed; the record of 3.4 is
retained with the run at freeze-record granularity; and withheld phase is absent in
the sense of 1.2 - no field, no column, no placeholder.

9.3 Every analysis number quoted here carries the script commit that produced it and
the log it is read from: the nullities, condition numbers, singular-vector components
and recovery figures in sections 2, 4 and 6 are properties of that run, not of the
physics. The analysis must be re-runnable from the retained artefacts alone, and it
is not a measurement: its noiseless 1.4e-14 to 3.6e-13 recovery figures measure local
convergence on an exact-solution landscape and say nothing about noise, about whether
the real offset is shared, or about 2.2.

## 10. Freeze and hash

10.1 Order of operations: review, then freeze, then hash, then commit; acquisition
follows, and only on a frozen and committed file.

10.2 The freeze record fixes, at file-and-line granularity: the sha256 of this file
over its bytes as committed and its line count; the resolved value of every TO BE
DECIDED item; the record of 3.4; the retention schema; the estimator list; and the
tolerances and ceilings of 4.6, 6.9, 7.3, 7.4 and 7.5.

10.3 Amendments are a new version, committed before the affected run; edits to a
frozen file are prohibited, and a run whose row cannot be traced to a frozen line is
void. Freeze is not authorisation: a frozen, hashed and committed protocol still does
not authorise acquisition, which needs a separate decision this draft does not
anticipate.

## 11. Open decisions and status

11.1 Open decisions, carried in one place so that freeze cannot silently resolve one:

- 3.6 plane coordinate, definition and uncertainty; decider: independent fixture
  record.
- 4.6 which falsifiers stop the campaign and their thresholds; decider: freeze record.
- 6.3 restricted N = 5 or general N = 7 reading; decider: TE.
- 6.7 station window option A or B; decider: TE ruling on moving the frozen window.
- 6.7 termination columns and standoff; decider: the fringe demonstration of 4.4.
- 6.9 cost envelope and the sample rate it is computed on; decider: freeze record.
- 7.4 fit-residual tolerance and 7.5 plane tolerance; decider: freeze record, from the
  record of 3.4.
- device row: DECIDED by the owner on 2026-12-12 and recorded at 3.7. A new device
  row is acquired after the declaration; the banked loaded record, acquired before
  it, is not used. Not resolved by that decision: the reviewer's confirmation that a
  post-declaration row is admissible (round 3, Q3), and the row's own parameters at
  6.7 and 6.9.

11.2 Not yet satisfied, and not waivable by freeze: the declared plane record of 3.4
does not exist; the fringe demonstration of 4.4 has not been made; the matrix of 6.7
has no TE ruling behind it; and none of the thresholds in 4.6, 7.4 or 7.5 has been
fixed. Until they are satisfied this document is a candidate protocol and nothing in it
may be executed.

11.3 Status. This is a DRAFT of protocol v2. It has not been reviewed, frozen, hashed
or committed. No acquisition or host run is authorised by it, and none is authorised by
the ruling that permitted it to be drafted.

Protocol v2 may be drafted. No acquisition or host run is authorised.

## Appendix A - item-by-item traceability against the derived checklist

The 31 items are those of `docs/design/identifiability_ruling_constraints.md`, which is derived and non-authoritative; the ruling governs on any disagreement. Each verdict is against this draft as it stands: nothing is marked satisfied without a section reference, and an item blocked by an open decision is marked not yet satisfied with that decision named in the last column.

| Item | Label | Verdict | Section |
| --- | --- | --- | --- |
| 1 | one-cell offset bound does not restore identifiability | satisfied | 2.1, 2.2, 8.1 |
| 2 | bounded fits are prior-constrained only | satisfied | 2.2, 8.2 |
| 3 | no complex DUT claim from a bounded-delta result | satisfied | 2.2, 8.3 |
| 4 | free-offset model never presented as identifying `beta` | satisfied | 2.3, 8.4 |
| 5 | spread comparison states direction, 0.9 and 3.4 and 4.2 % | satisfied | 2.1, 2.2, 8.5 |
| 6 | R1 conclusion scoped to the tested bound and model | satisfied | 2.2 |
| 7 | 0.56 % bound published with the magnitude, not by cross-reference | satisfied | 1.1, 5.1 |
| 8 | every statement of the bound names the co-scaling model | satisfied | 5.1, 8.8 |
| 9 | alpha-fixed variant stated alongside | satisfied | 5.2 |
| 10 | phase withheld from the deliverable | satisfied | 1.2, 5.5, 8.6 |
| 11 | no magnitude combined with an unsupported phase | satisfied | 1.2, 5.5, 8.6 |
| 12 | withheld phase never zero or any numeric placeholder | satisfied | 1.2, 5.5, 8.6, 9.2 |
| 13 | no implication of a measured complex S-parameter | satisfied | 1.2, 8.7 |
| 14 | bound never a confidence interval, unconditional bound or solver proof | satisfied | 5.4, 8.8 |
| 15 | plane declared independently of measurements and of fitted `beta` | satisfied subject to | 3.2 item 1; independent decider named at 3.6 |
| 16 | plane coordinate and definition fixed in writing before acquisition | not yet satisfied | 3.6 TO BE DECIDED |
| 17 | one reference-plane convention at every length | satisfied subject to | 3.2 item 3, 3.4; the definition itself is due at 3.6 |
| 18 | one genuinely shared offset, no full-rank substitution | satisfied | 3.2 item 4, 2.3, 8.10 |
| 19 | declaration, source and uncertainty recorded in the protocol | not yet satisfied | 3.6 TO BE DECIDED; 3.4 gives only the record's shape |
| 20 | no plane adjustment after results are seen | satisfied | 3.2 item 6, 4.2, 8.10 |
| 21 | reports say beta identifiable conditional on the declared plane | satisfied | 1.3, 3.2 item 7, 8.11 |
| 22 | never beta measured without a prior | satisfied | 1.3, 3.2 item 7, 8.2 |
| 23 | declared plane stays in the definition; exp(2 alpha delta) declared | satisfied | 3.3, 7.6 |
| 24 | premise failure stops beta and any complex output | satisfied | 3.5 |
| 25 | R3 does not override R2; a future complex claim is reviewed and frozen | satisfied | 1.3, 5.5 |
| 26 | no PEC-behind-absorber run treated as a modal short | satisfied | 6.6, 8.9 |
| 27 | no far-wall run as a Gamma = -1 standard without a reachable termination | satisfied | 6.6, 8.9 |
| 28 | earlier code-change authorisation never cited as a finding | satisfied | 6.6, 8.9 |
| 29 | deliverable, plane prior, beta conditions and phase limits stated; matrix consistent with them | not yet satisfied | 1, 3, 4, 5 stated; matrix open at 6.7 TO BE DECIDED, device row decided at 3.7 and 11.1 but not yet specified or acquired |
| 30 | reviewed, frozen, hashed and committed before any acquisition | not yet satisfied | order fixed at 10.1; file is DRAFT per 11.3 |
| 31 | no acquisition or host run claimed as authorised | satisfied | 8.12, 11.3 |

Satisfied: 25. Satisfied subject to: 2 (items 15 and 17, each awaiting the plane record of 3.6).
Not yet satisfied: 4 (items 16, 19, 29 and 30).
