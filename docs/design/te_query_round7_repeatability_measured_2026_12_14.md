# Theory query -- round 7: the measured repeatability input (i), and the formation of one frozen T_id (2026-12-14)

| Field | Value |
| --- | --- |
| Title | Theory query -- round 7: the measured repeatability input (i), and the formation of one frozen `T_id` |
| Date | 2026-12-14 |
| Status | OPEN -- six questions put, no ruling received, nothing below is decided |
| Campaign | `tools/host/mode_convergence` (box convergence of `emfit.mode2d.solve_modes_mixed`) |
| Asks | Q1-Q6 for ruling |
| Records covered | repeatability selection: 30 cases x 3 repeat phases = 90 comparisons (all `status: ok`) and a thread arm of 3 cases at t1 and t4, each against its committed baseline record; 12 calibration-control records behind `B7_calibration`; raw repeat records are gitignored, the committed evidence is `docs/design/repeatability_result_2026_12_14.md` and its `.csv` copy |
| Solver-physics change | none -- the repeat run used unchanged `emfit/` code and is complete; no further run is requested here |
| Predecessor ruling | round 6, `a9f55d5`: `a + b/W` rejected; width ladder kept with no form; route C = definitional anchor plus a tail not demonstrated to have converged; `open` route-difference sign suppressed; height statements closure- and width-specific; `T_id` NOT YET ASSESSABLE and no number to be invented for it; `pec_box` cumulative anchor corrected by versioned erratum; no solver run authorised or required |

## What is new since the round-6 ruling

The round-6 ruling closed Q5 with one open item: the basis for `T_id`.  The input
that was missing is now measured, and the other two now have committed
full-precision statements.  Four things changed.

1. Input (i), numerical repeatability of beta, is now MEASURED.  The run plan
   `docs/design/repeatability_plan_2026_12_14.md` and its driver were committed
   at `c66355f` before any repeat solve; the run completed on 2026-12-14 and 90 of
   90 comparisons carry a repeat record with `status: ok`.
2. The measured repeat-to-repeat spread is exactly zero: r1, r2 and r3 agree with
   EACH OTHER bit-for-bit, and the thread arms t1 and t4 agree with each other.
   But 5 of the 30 cases differ from their committed baseline records, by up to
   4.717720e-10 rad/m, and the five are exactly the five baseline records written
   outside the bulk production window.  The offset is reproducible, tracks the
   producing session, and is not attributed to any mechanism.
3. Inputs (ii) and (iii) now have committed full-precision statements in
   `docs/design/control_box_mesh_refinement_2026_12_14.md`: the eight dx steps at
   the uniform-fill control box, and the 12 calibration rows behind
   `max_abs_rel_dev` 4.1484050521469134e-11.  The rounded pair 1.454e-10 and
   1.508e-9 rad/m quoted in the earlier design record is the `open` / eps_r 4.4
   ladder only; three of the eight steps exceed 1.507657998445211e-09 rad/m, and
   the largest is 3.7521773555027713 times that value.
4. The raw repeat records stay gitignored (`.gitignore` line 52).  The committed
   evidence is the result note and its `.csv` copy; nothing under `emfit/` changed.

Everything below is stored values, reproduced from the committed evidence.  No
floor is proposed, frozen or bounded in this packet, and nothing here is an
accuracy statement.

## The measurement of input (i), in full

Command: `python3 -u tools/host/mode_convergence/run_repeatability.py --tag 2026_12_14`, run on the operator host on 2026-12-14.

1. **What ran.** Three repeat phases r1, r2, r3 of the same 30-case selection,
   each into its own fresh output directory and each compared against the
   committed baseline record `tools/host/mode_convergence/out/cases/<key>.json`;
   phases UTC r1 14:50:21Z-15:39:08Z, r2 15:39:08Z-16:15:22Z,
   r3 16:15:22Z-16:50:29Z.  A thread arm repeated 3 cases with the four BLAS
   thread variables set to 1 (t1 16:50:29Z-16:51:46Z) and to 4
   (t4 16:51:46Z-16:53:04Z).  Environment recorded for every phase:
   Linux-7.0.0-44-generic-x86_64-with-glibc2.39, python 3.12.3, numpy 1.26.4,
   scipy 1.11.4, cpu_count 12; `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`,
   `MKL_NUM_THREADS` and `NUMEXPR_NUM_THREADS` were unset for r1, r2 and r3, 1 for
   t1 and 4 for t4.
2. **What did not differ.** 25 / 30 cases are bit-identical in beta (75 / 90
   comparisons).  In none of the 90 comparisons did `chosen`, `n_candidates`,
   `spec_hash` or `mode2d_dense_max` differ, and no repeat record has a status
   other than `ok`.  The three repeats agree with each other bit-for-bit: the five
   differing cases and their magnitudes are identical in r1, r2 and r3.
3. **What differed, with sign.** 5 / 30 cases differ from the baseline, every one
   of them a dx 0.4 mm case.  Signed, as the report prints them (rad/m):
   `open__W12.8mm_H4.0mm_dx0.4mm` -7.807444e-11;
   `open__W6.4mm_H8.8mm_dx0.4mm` -3.821015e-10;
   `pec_box__W6.4mm_H8.8mm_dx0.4mm` -2.805507e-10;
   `open__W9.6mm_H8.8mm_dx0.4mm` 4.717720e-10;
   `pec_box__W9.6mm_H8.8mm_dx0.4mm` 2.762306e-10 -- three negative, two positive.
   Read from the committed `.csv` copy at full precision the same five are
   -7.807443580531981e-11, -3.821014615823515e-10, -2.8055069378751796e-10,
   +4.717719548352761e-10, +2.7623059395409655e-10 rad/m.  Aggregate as
   reported: max |delta beta| 4.717720e-10 rad/m (1.935317e-12 relative) at
   `open__W9.6mm_H8.8mm_dx0.4mm`.  The largest case in the selection,
   `open__W12.8mm_H4.0mm_dx0.2mm` at n_dof 5127, is one of the 25 bit-identical
   ones.
4. **Session correlation, observed and not explained.** The five differing cases
   are EXACTLY the five baseline records written outside the bulk production
   window.  25 of the 30 baseline records carry a timestamp inside
   2026-12-12 15:44:43Z .. 18:44:51Z and agree with today's records bit-for-bit;
   the five exceptions, with their baseline record timestamps, are
   `open__W12.8mm_H4.0mm_dx0.4mm` (2026-12-12T06:44:10Z),
   `open__W6.4mm_H8.8mm_dx0.4mm` (2026-12-12T22:36:10Z),
   `pec_box__W6.4mm_H8.8mm_dx0.4mm` (2026-12-12T22:50:36Z),
   `open__W9.6mm_H8.8mm_dx0.4mm` (2026-12-13T13:25:51Z),
   `pec_box__W9.6mm_H8.8mm_dx0.4mm` (2026-12-13T13:47:05Z).  No file under
   `emfit/` changed after commit 807a5a37 (2026-12-12 06:04:44), which is itself
   earlier than the earliest of the five records, and `spec_hash` and `n_dof` are
   identical in all 30, so all 30 baseline records were written with the same
   solver code as today's.  The baseline records carry no host, python, numpy,
   scipy, cpu or thread field or string anywhere, so the origin of the offset is
   not attributable from the records; environmental causes are hypotheses only and
   are not claimed.  All five of today's phases agree with the old bulk session to
   the last bit, so the offset tracks the producing session, not the case, and
   today's repeat-to-repeat spread is exactly zero.
5. **Thread arm.** t1 and t4 produced identical results.  On the 3 cases tested
   the arm shows the same 1-of-3 differing case as r1/r2/r3 and the same max
   |delta beta| 3.821015e-10 rad/m at `open__W6.4mm_H8.8mm_dx0.4mm`; BLAS threads
   1 vs 4 changed nothing measurable on these three cases.  The plan notes that
   the thread count is the only floating-point-level variation the code neither
   pins nor records, and that a figure from a different capture (8.13e-11 relative
   on beta^2) is not an input to this run.
6. **Cost, as a footnote about the host.** Wall clock r1 2926.5 s, r2 2173.1 s,
   r3 2106.5 s, t1 and t4 77.3 s each; the committed baseline campaign's own sum
   of `wall_s` over the same 30 cases is 2016.8 s, so the repeats were 4-45 %
   slower than the baseline campaign's `wall_s`.  The selection's baseline beta
   span is 125.75070131700963 .. 263.77689640996897 rad/m, a factor of
   2.097617696341939.

The three inputs the round-6 ruling names now stand as follows.

| input | stored form | smallest measured | largest measured |
| --- | --- | --- | --- |
| (i) numerical repeatability | `docs/design/repeatability_result_2026_12_14.md` and its `.csv` copy: 90-row per-case comparison table, aggregate `max |beta_repeat - beta_baseline|` | 0, bit-identical (25 / 30 cases, 75 / 90 comparisons) | 4.717720e-10 rad/m (1.935317e-12 relative) at `open__W9.6mm_H8.8mm_dx0.4mm` |
| (ii) numerical convergence | `docs/design/control_box_mesh_refinement_2026_12_14.md`: eight dx steps at the uniform-fill control box (W 6.4 mm, H 2.4 mm, both closures, eps_r 1.0 and 4.4), from `artifacts/mode_convergence_result_v2.json` `B7_calibration` | 1.454054654459469e-10 rad/m (`open`, eps_r 4.4, dx 0.4 -> 0.2; stored -1.454054654459469e-10) | 5.657000201608753e-09 rad/m (`open`, eps_r 1.0, dx 0.2 -> 0.1333; stored -5.657000201608753e-09) |
| (iii) calibration-control resolution | the same JSON `B7_calibration`: 12 rows, `max_abs_rel_dev`, worst row `open__W6.4mm_H2.4mm_dx0.1333mm__eps1_uniform` | 5.409002201575817e-14 relative | 4.1484050521469134e-11 relative; absolute equivalent 5.216648446548788e-09 rad/m at the worst row |

The eight (ii) steps (two per closure-eps_r ladder) and the 12 (iii) rows are
tabulated in `docs/design/control_box_mesh_refinement_2026_12_14.md`, derived from
the committed JSON with no solver run; the steps are differences of stored betas,
not convergence-order estimates.  Input (iii) is stored as a relative quantity and
its absolute equivalent is not a stored field: the worst row's absolute deviation
is 5.216648446548788e-09 rad/m and the `open` / eps_r 4.4 / dx 0.1333 row's is
1.3765202311333269e-09 rad/m, and the control-box note states that the relative
and the absolute measure are not compared there.

## Q1. What is input (i): the repeat-to-repeat spread, or the session-to-session offset?

The repeats agree with each other bit-for-bit in all 30 cases.  The only non-zero
difference in the arm is between today's solves and the committed baseline, in 5
of 30 cases, reproducible in r1, r2 and r3 and in t1 and t4, correlated with the
producing session, with no attributable cause.  The plan's own statement of what a
zero means is: "A measured spread of 0 is a DETERMINISM statement, not an accuracy
statement, and it does not by itself justify any tolerance for comparing distinct
meshes or distinct boxes."

Questions:

- (a) Is input (i) the measured repeat-to-repeat spread (zero), the reproducible
  baseline-vs-repeat offset (up to 4.717720e-10 rad/m, 1.935317e-12 relative), or
  both -- for instance a floor taken at the offset, because a same-spec solve of
  the same case has been observed to land on either side of it?
- (b) If a zero is admissible as (i), what does it license for a floor that will
  be used to compare DISTINCT boxes and DISTINCT meshes, given the plan's own
  "determinism, not accuracy" statement?
- (c) Since the cause of the offset is not attributable -- no `emfit/` change,
  identical `spec_hash` and `n_dof`, no host or library provenance in the
  baseline records, and the offset correlating exactly with the producing
  session -- may the offset be reported as the measured repeatability of beta at
  fixed spec, and if so in what wording?  We will not name a mechanism.

## Q2. Does the thread-count arm count as input (i)?

BLAS threads 1 vs 4 changed nothing on the 3 cases tested: t1 and t4 are
identical, and the arm's own max |delta beta|, 3.821015e-10 rad/m at
`open__W6.4mm_H8.8mm_dx0.4mm`, is the session offset appearing again, not a thread
effect.

Questions: (a) does a 3-case null result on one host count as evidence for the
floor, or is it too narrow and should be reported as a footnote only?  (b) if it
counts, is the bound it carries the arm's own max |delta beta| 3.821015e-10 rad/m?
(c) is anything further needed for the thread question, or is it settled by the
record that the thread variables are unset for r1-r3 and that the three repeats,
run that way, agree with the bulk baseline bit-for-bit in 25 of 30 cases?

## Q3. How do the three inputs form one frozen absolute floor?

On the numbers above, the measured (i) 4.717720e-10 rad/m is larger than the
smallest (ii) step 1.454054654459469e-10 rad/m, and smaller than the largest (ii)
step 5.657000201608753e-09 rad/m and than the worst-row absolute (iii) value
5.216648446548788e-09 rad/m.  Input (i) is measured at fixed spec on the selection;
(ii) and (iii) are measured at the uniform-fill control box only.

Questions: (a) what is the combination rule -- largest of the three, sum,
quadrature, or a construction stated in words so that a later recalculation
reproduces the frozen number -- and are the three to be combined as magnitudes?
(b) is an input measured at one configuration admissible as a component of a floor
used to judge comparisons between DISTINCT configurations?  (c) is a floor formed
this way expected to be applied to differences of stored betas (such as the dx
steps and the closure gaps), and if so with the same rule as the ruling's
`|delta beta_closure| <= T_id`?

## Q4. One absolute floor for the whole grid, or per box, absolute or relative?

Three facts bear on the form of the floor.  The selection's baseline beta spans
125.75070131700963 .. 263.77689640996897 rad/m, a factor of 2.097617696341939, so
a single absolute floor is not a fixed relative floor across it.  Input (iii) is
stored as a relative deviation (4.1484050521469134e-11) while (i) and (ii) are
stored as absolute rad/m increments, and the control-box note does not compare the
two measures.  And the closure gaps live at the uniform-fill control box itself,
where the two closures are expected to agree: six stored gaps at the largest box,
W 6.4 mm, H 2.4 mm, gap = beta(pec_box) - beta(open) rad/m (the negation of the
sign convention the JSON's `closure_gap_at_largest_box` stores,
beta(open) - beta(pec_box)):

| eps_r | dx [mm] | beta(open) | beta(pec_box) | gap |
| ---: | ---: | ---: | ---: | ---: |
| 1.0 | 0.4 | 125.75070131725828 | 125.75070131700963 | -2.4864732495188946e-10 |
| 1.0 | 0.2 | 125.75070131754124 | 125.75070131863761 | 1.0963674412778346e-09 |
| 1.0 | 0.1333 | 125.75070131188424 | 125.75070131845965 | 6.575405109288113e-09 |
| 4.4 | 0.4 | 263.77689640996897 | 263.7768964099342 | -3.4788172342814505e-11 |
| 4.4 | 0.2 | 263.77689640982356 | 263.776896409285 | -5.385913937061559e-10 |
| 4.4 | 0.1333 | 263.7768964113312 | 263.7768964113439 | 1.2676082405960187e-11 |

Smallest |gap| 1.2676082405960187e-11 rad/m, largest 6.575405109288113e-09 rad/m,
a factor of 518.7253363228699.

Questions:
- (a) is one absolute `T_id` frozen for all boxes and all beta, or must the floor
  be per box, or scaled by beta?
- (b) must the floor exceed the largest measured numerical error at the box where
  it is applied?  Under the ruling's own rule -- |delta beta_closure| <= `T_id`
  means no closure difference is resolved above `T_id` -- a floor drawn from
  input (i) alone (4.717720e-10 rad/m), or from the rounded pair the earlier
  record quoted (1.454054654459469e-10 and 1.507657998445211e-09 rad/m), would
  report the 6.575405109288113e-09 rad/m gap at eps_r 1.0, dx 0.1333 as a
  RESOLVED closure difference, at a box the record describes as measuring no
  closure difference; even the largest measured (ii) step 5.657000201608753e-09
  rad/m falls short of that gap.
- (c) is the control-box closure gap admissible evidence for input (iii) at all --
  it compares closure with closure, not closure with exact -- and if it is, does
  (iii) become 6.575405109288113e-09 rad/m rather than the 5.216648446548788e-09
  rad/m the calibration rows give?
- (d) may one number stand for the control box at all, when the gap within that
  one box ranges over a factor of 518.7253363228699?
- (e) may the absolute worst-row equivalent 5.216648446548788e-09 rad/m stand in
  for (iii) when the control-box note does not compare the relative and absolute
  measures, or must the floor be stated in the form in which each input is
  stored?
- (f) do the six gaps above all fall under the same floor, and for the ones at or
  below it is the required report exactly the ruling's sentence -- no closure
  difference resolved above `T_id` -- with the raw absolute gap and units always
  retained?  We will not describe the two closures as identical in any case.

## Q5. Do the 5 differing baseline records keep their standing, and what must the record say?

Every finite-grid comparison in this campaign is built on the committed baseline
records, which are the records the repeat run compared against.  Five of them
differ from today's solves by up to 4.717720e-10 rad/m, always in the same
direction per case, in every repeat and in both thread settings; the origin of
the offset is not attributable from the records and is not claimed.

Questions: (a) may the baseline records continue to be used as the finite-grid
evidence, with the offset disclosed as a measured same-spec reproducibility bound,
or must the five be re-solved in one session before the closures are compared?
(b) if a re-solve is required, we note that further acquisition needs a committed
run plan first: is it necessary, or is disclosure acceptable?  Our preference is
disclosure, and no run is gated on this answer.  (c) what wording must accompany
any statement that consumes these records, given that the session correlation is
observed and the mechanism is not attributed?

## Q6. May the three repeat record sets be used as a 3x sample?

Each repeat phase wrote a full record for each of the 30 cases (beta, beta_sq,
eps_eff, residual, curl_abs and the spec fields), and the three sets are in hand
though gitignored.  We have used them only for the repeatability comparison and
for nothing else.  The selection covers widths 6.4 .. 19.2 mm, both heights (4.0
and 8.8 mm), dx 0.4 and 0.2 mm, plus the control box at dx 0.4 and 0.2 mm; it
carries no W = 25.6 mm case and no dx 0.1333 mm case, so these sets say nothing
about the quantities that live at those points.

Questions: (a) are the three repeat record sets admissible as a 3x sample from
which the repeatability of a DERIVED quantity (an anchor, a cumulative
interaction, a width-independence spread) could be computed for the keys they
cover, and would the TE want that done?  (b) if so, must the derived-quantity
repeatability be reported as a spread among the three repeats, or also against the
baseline-derived value?  We have done neither and will not without a ruling.

## What we will do with each answer

No run is gated on any answer and no `T_id` number is proposed here.  Q1 decides
whether input (i) is the zero repeat-to-repeat spread, the reproducible
session-correlated offset, or both; Q2 decides whether the thread arm counts as
evidence or as a footnote; Q3 decides how the three inputs form one frozen
absolute floor; Q4 decides whether that floor is one number for the grid or per
box, absolute or scaled, and how the control-box closure gaps are reported under
it, whether the floor must exceed the largest measured error at the box where
it is applied, and whether the control-box closure gap is admissible as
calibration evidence;
Q5 decides whether the five differing baseline records may stand with a
disclosed bound or must be re-solved under a new committed plan; Q6 decides
whether the three repeat record sets may be used as a 3x sample for derived-
quantity repeatability, which we offer and have not done.  Until ruled, no floor
is published, no comparison is reported as resolved or unresolved against a floor,
the raw absolute gaps keep their units everywhere, neither closure is described as
having an identical value to the other, and the record states that input (i) is
measured at 4.717720e-10 rad/m with the session correlation observed and
unexplained.
