# Theory query -- round 8: the paired, configuration-matched resolution basis for `T_id` (2026-12-15)

| Field | Value |
| --- | --- |
| Title | Theory query -- round 8: the paired, configuration-matched resolution basis for `T_id` |
| Date | 2026-12-15 |
| Status | OPEN -- six questions put, no ruling received, nothing below is decided |
| Campaign | `tools/host/mode_convergence` (box convergence of `emfit.mode2d.solve_modes_mixed`) |
| Asks | Q1-Q6 for ruling |
| Records covered | the Q6 sensitivity study record `docs/design/repeatability_sensitivity_2026_12_15.md` (committed `196567c`) with its two tables and script (committed `1e8fe45`); the round-7 ruling `docs/design/te_ruling_2026_12_15_repeatability_round7.md` (committed `2e3de59`); the repeatability evidence `docs/design/repeatability_result_2026_12_14.md` |
| Solver-physics change | none -- no solver run is requested here; the round-7 ruling authorised none |
| Predecessor ruling | round 7, `2e3de59`: the largest observed same-spec inter-session beta difference 4.717720e-10 rad/m is an observed reproducibility difference, not a bound; no numerical `T_id` is frozen; the target is defined as the paired closure difference; quadrature, taking the maximum and a linear sum are rejected as a frozen value; no universal floor; no resolved/unresolved classification; the read-only Q6 sensitivity study is accepted with restrictions |

## What is new since the round-7 ruling

1. Q6 was executed.  The restricted read-only baseline-versus-repeat derived-quantity
   sensitivity study the ruling accepted is COMPLETE and committed.  The ruling's disposition
   on Q6 is ACCEPT WITH CONDITIONS for "a targeted, read-only derived-quantity sensitivity
   analysis using one repeat generation against the baseline", and it states, verbatim: "Do
   not treat the three bit-identical repeat generations as a 3x statistical sample."  Its
   final restriction 7 reads, verbatim: "A targeted baseline-versus-repeat derived-quantity
   sensitivity analysis is authorised under the restrictions in Q6. Do not call it a 3x
   sample."
2. The artefacts: `tools/host/mode_convergence/sensitivity_repeat.py` (709 lines, sha256
   cd57d8c71734ef84dd0d436e51bd0843afaa36e527f95551558607f6612c16f0),
   `docs/design/repeatability_sensitivity_2026_12_15.csv` (77 data rows, sha256
   f89a88d6018e2cf12c258c7348f5459d7978815983ccea5210b9144627ecde49),
   `docs/design/repeatability_sensitivity_2026_12_15_inputs.csv` (120 data rows, sha256
   403ce783a52ecb7a9b0b08559a89ddb8b4eb765e2ea9203cf9c9f4ffe346b1a1) -- all in commit
   `1e8fe45`; the record doc in commit `196567c`.
3. The result in one line: 77 quantities, 71 determined; 55 change exactly 0.0, 16 change by
   a non-zero amount; 6 are NOT DETERMINED because the repeat selection contains no
   dx 0.1333 mm record (and no W = 25.6 mm record).  r2 and r3 reproduce r1 exactly on 30/30
   keys.  The study produced no bound, no floor and no classification, and this packet
   proposes none.
4. One observation from the study bears directly on the next question and is NOT in the
   ruling: the session offset does NOT cancel exactly in the paired closure difference.  The
   three `closure_gap` rows that moved are listed in fact (c) below.

## The study facts that bear on the question

All values below are stored values of `docs/design/repeatability_sensitivity_2026_12_15.csv`,
in the study's sign convention `gap := beta(pec_box) - beta(open)` (study record section 4).

a) Largest absolute change in the study: 8.538734164176276e-10 rad/m at
   `W:open_dx0.4_H8.8_6.4to9.6` (a partial width step).  Largest individual record change:
   4.717719548352761e-10 rad/m at `record_beta__open__W9.6mm_H8.8mm_dx0.4mm`.  Largest
   row-wise relative change: 1.2226160950661583e-10.
b) The eight uniform-fill control-box records (both closures, dx 0.4 and 0.2 mm, eps_r 1
   and 4.4) ALL change exactly 0.0 between baseline and r1.  Under them, all four
   dx 0.4 -> 0.2 uniform-box steps and all four in-band control gaps change exactly 0.0.
c) The paired closure difference DOES change at 3 of the 11 `closure_gap` rows (sign
   convention `gap := beta(pec_box) - beta(open)`, section 4 of the study record):
   `closure_gap__eps4.4__dx0.4mm__H4mm__W12.8mm` change +7.807443580531981e-11;
   `closure_gap__eps4.4__dx0.4mm__H8.8mm__W6.4mm` change +1.0155076779483352e-10;
   `closure_gap__eps4.4__dx0.4mm__H8.8mm__W9.6mm` change -1.9554136088117957e-10 rad/m.
   The other 8 paired rows change exactly 0.0.  (The five affected individual records are
   all dx 0.4 mm; two closures of the same box change by different amounts, which is why the
   difference does not cancel.)
d) The SIX uniform-fill control closure gaps (the 'six listed control rows' of round-7
   Q4(d); baseline records; sign `gap := beta(pec_box) - beta(open)`):

   | quantity_id | baseline rad/m | change |
   | --- | --- | --- |
   | `control_gap__eps1__dx0.4mm` | -2.4864732495188946e-10 | 0.0 |
   | `control_gap__eps1__dx0.2mm` | 1.0963674412778346e-09 | 0.0 |
   | `control_gap__eps1__dx0.1333mm` | 6.575405109288113e-09 | NOT DETERMINED |
   | `control_gap__eps4.4__dx0.4mm` | -3.4788172342814505e-11 | 0.0 |
   | `control_gap__eps4.4__dx0.2mm` | -5.385913937061559e-10 | 0.0 |
   | `control_gap__eps4.4__dx0.1333mm` | 1.2676082405960187e-11 | NOT DETERMINED |

e) The EIGHT uniform-fill control-box dx steps (the mesh-step diagnostic of round-7 input
   (ii)), baseline rad/m | change:

   | quantity_id | baseline rad/m | change |
   | --- | --- | --- |
   | `S:open_eps1.0_0.4to0.2` | 2.829665390891023e-10 | 0.0 |
   | `S:pec_box_eps1.0_0.4to0.2` | 1.6279813053188263e-09 | 0.0 |
   | `S:open_eps4.4_0.4to0.2` | -1.454054654459469e-10 | 0.0 |
   | `S:pec_box_eps4.4_0.4to0.2` | -6.492086868092883e-10 | 0.0 |
   | `S:open_eps1.0_0.2to0.1333` | -5.657000201608753e-09 | NOT DETERMINED |
   | `S:pec_box_eps1.0_0.2to0.1333` | -1.779625335984747e-10 | NOT DETERMINED |
   | `S:open_eps4.4_0.2to0.1333` | 1.507657998445211e-09 | NOT DETERMINED |
   | `S:pec_box_eps4.4_0.2to0.1333` | 2.058925474557327e-09 | NOT DETERMINED |

   Note the span: absolute values from 1.454054654459469e-10 to 5.657000201608753e-09 rad/m,
   factor 38.90500390930414.
f) The Q5 band of the study record (10x the largest session difference,
   4.717719548352761e-09 rad/m): 12 rows fall inside; 8 are determined and change exactly
   0.0; 4 are NOT DETERMINED (the eps 4.4 dx 0.1333 control gap and the three
   dx 0.2 -> 0.1333 steps inside the band).
g) Scope: the 30-case repeat selection covers dx 0.4 mm (H 4.0 and 8.8 mm, eps_r 4.4, W in
   {6.4, 9.6, 12.8, 16.0, 19.2} mm), dx 0.2 mm (H 4.0, eps 4.4, W in {6.4, 12.8}), and the
   uniform control box (W 6.4, H 2.4, dx 0.4/0.2, eps 1/4.4).  NO W = 25.6 mm record and NO
   dx = 0.1333 mm repeat record.
h) The other standing inputs unchanged by round 7: calibration relative measure
   4.1484050521469134e-11 (primary; worst row
   `open__W6.4mm_H2.4mm_dx0.1333mm__eps1_uniform`), row-specific absolute equivalent
   5.216648446548788e-09 rad/m at that row; the mesh-step and closure-gap families must stay
   distinct (round-7 final restriction 5).

## The question

Round 7 left exactly one unresolved engineering decision -- the numeric `T_id`, the
resolution threshold on the paired closure difference
`Delta beta_closure = beta_pec_box - beta_open` -- and said the prerequisite is 'a paired,
configuration-matched resolution basis'.  This packet asks six questions about how that
basis is to be defined, what measurement would constitute it, on which configurations, and
what would then be authorised.

## Questions

### Q1. What makes a pair configuration-matched?

1. Is a pair (i) two records identical in every record spec field except `spec.closure` --
   same box W and H, same dx, same eps_r, same strip and substrate, and in particular both
   closure conditions applied to the SAME box -- and nothing else?
2. Is same-session production part of 'matched'?  The round-7 offset is correlated with the
   producing session.  May a pair assembled from baseline records produced in different
   sessions be used (a) as evidence in the basis, (b) only as a sensitivity check?

### Q2. Is common-mode cancellation an assumption, an observation, or a claim to be demonstrated?

1. In the Q6 study the session offset changes the paired difference at 3 of 11 paired rows
   (0.78e-10 to 1.96e-10 rad/m in magnitude) and leaves 8 exactly unchanged (fact c).  It
   therefore does not cancel exactly.
2. Does the TE accept a threshold whose evidence is measured on the paired quantity itself,
   with pairing argued common-mode to first order?  If so, what statement about cancellation
   may be written?
3. If cancellation is NOT to be assumed, what is the resolution object then?

### Q3. What object is the resolution evidence for the paired quantity?

1. Candidate (a): paired mesh steps -- the change of `Delta beta_closure` between two
   successive dx values at a fixed configuration.  The uniform-box examples exist (fact e).
2. Candidate (b): a paired dx-ladder residual, e.g. `Delta beta_closure(dx)` against an
   extrapolated `Delta beta_closure(infinity)`.  If the TE wants a dx ladder applied to the
   paired quantity, what sequence of dx values and what form or bound rule?  Round 6 rejected
   `a + b/W` for the width dependence of beta; would a dx law for the paired difference be a
   new object requiring its own justification?
3. Candidate (c): a paired box-perturbation or anchor experiment -- move the box boundary by
   an integer number of cells and take the change of the paired difference.
4. Which of these is admissible, and what is the acceptance criterion on it -- is `T_id(cfg)`
   the largest observed paired change at the finest dx, a linear sum of absolute per-level
   paired changes, or something else?

### Q4. On which configuration(s) must the basis be measured?

1. Round-7 Q4(a) rejected a universal floor and named the configuration-specific or
   comparison-specific object.  Is the uniform-fill control box (W 6.4 mm, H 2.4 mm, eps_r 1
   and 4.4, dx 0.4/0.2/0.1333 mm) an admissible anchor for a threshold applied to the
   physical boxes (eps_r 4.4, substrate 1.6 mm, strip 3.2 mm, H 4.0 or 8.8 mm, W 6.4 to
   19.2 mm)?
2. If not, must the basis be measured at each comparison configuration?  Which ones -- the 11
   selected closure-gap configurations, the 3 whose paired difference moved, the widths of the
   partial ladder?
3. Does the magnitude gap matter: the six control closure gaps (fact d) are 1.27e-11 to
   6.58e-09 rad/m while the physical-box closure gaps (record `closure_gap` rows) span -1.56
   to -35.1 rad/m.  Is a threshold calibrated on one of those scales usable on the other?

### Q5. Which missing records are required, and how many repeats?

1. The repeat selection has no dx 0.1333 mm record and no W 25.6 mm record, which makes 6
   quantities NOT DETERMINED (facts d, e, f).  Does the basis require a paired
   dx 0.2 -> 0.1333 measurement, or is the dx 0.4 -> 0.2 level sufficient?
2. Is W 25.6 mm needed at all for the basis?
3. Is ONE repeat generation per configuration the evidence the TE wants, given that r1, r2
   and r3 are bit-identical, or does the TE require same-session re-solves of the paired
   records?

### Q6. How is the threshold used once it exists, and what acquisition would the TE authorise?

1. Is the intended outcome the statement that the closure pair is numerically
   indistinguishable at a configuration when `|Delta beta_closure| <= T_id(cfg)`, and a
   statement that the closures are resolved apart when the gap exceeds it (i.e. exceeding the
   threshold is a result, not a failure)?
2. For the control-box gap 6.575405109288113e-09 rad/m (eps_r 1, dx 0.1333 mm), if it were to
   exceed a threshold established independently: round 7 said a control discrepancy above a
   threshold is a control result to investigate, not a reason to raise the threshold.  What
   would investigating mean?
3. Round 7 authorised no solver run.  If the basis once named requires a measurement not in
   the existing records, what is the MINIMAL set the TE would authorise -- which
   configurations, which closures, which dx values, how many repeats, and what acceptance
   criterion -- so that one predeclared run could settle it?

## What is not asked and not decided

No floor is proposed, frozen or bounded in this packet; nothing is classified; no
solver-physics change is proposed; the round-7 ruling stands unchanged.  No solver run is
requested here: Q6.3 asks what the TE would authorise, not for authorisation now.  Every
number above is a committed stored value of the study tables or of the round-7 ruling, and
none is a bound.
