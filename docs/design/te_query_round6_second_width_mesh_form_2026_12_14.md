# Theory query -- round 6: is the width dependence modellable, and is route C still admissible? (2026-12-14)

| Field | Value |
| --- | --- |
| Title | Theory query -- round 6: the second-width record set, the `a + b/W` form, and route C's tail |
| Date | 2026-12-14 |
| Status | OPEN -- six questions put, no ruling received, nothing below is decided |
| Campaign | `tools/host/mode_convergence` (box convergence of `emfit.mode2d.solve_modes_mixed`) |
| Asks | Q1-Q6 for ruling; Q7 is argued by the querent and needs only confirmation or rejection |
| Records covered | 72 on disk, 70 used (`n_records_ok` 70, `n_records_skipped_budget` 2, `n_records_error` 0, `n_grid_records` 56 -> 58) |
| Solver-physics change | none -- read-only re-analysis, no solver was run, no run is being requested |
| Predecessor ruling | round 5, `bbace6d`: five quantities kept separate; finite-grid observations accepted; asymptotic and publication rejected; no infinite-width band; select neither route nor average |

## What is new since the round-5 ruling

One width joined the record set: W = 25.6 mm now has a dx = 0.4 / 0.2 mm pair at
H = 4.0 mm in BOTH closures.  Three consequences matter for the ruling above, and
one bookkeeping defect was found on the way.

1. The previous generation's quoted value at W = 25.6 mm was a PREDICTION, not a
   measurement: that width sat in `extrapolated_widths_mm`.  It is now a
   measurement, so the out-of-sample test that could not be scored before can be
   scored now.  It fails, and the form is `a + b/W`.
2. The width list of the fit is derived from the records at run time, so the fit
   now consumes five widths without any code change, `extrapolated_widths_mm`
   falls to [16.0] alone, and the route C anchor value and the two tail weights
   moved as a result.
3. One quoted `pec_box` cumulative anchor in the interaction analysis is
   inconsistent with its own overlapping sub-rectangles.  It is recorded and NOT
   repaired; Q6 asks whether repairing it is in errata scope.

Everything below is stored values, reproduced unrounded.  Nothing is extrapolated
in this packet, and no number here is an average of anything.

## Q1. Is any closing correction claimable at all, or must the width dependence be reported as unmodelled?

Measured ladder, percent of beta, dx 0.4 -> 0.2 at H = 4.0 mm:

- `open`: -0.37157506249543315 / -0.3122349942472877 / -0.27216946303344114 /
  -0.25483673462021333 / -0.2534857973611496 at W = 6.4 / 9.6 / 12.8 / 19.2 /
  25.6 mm.  Successive increments +0.05934006824814545 / +0.04006553121384656 /
  +0.01733272841322781 / +0.00135093725906373 -- the series has essentially
  saturated at the last step;
- `pec_box`: -0.03029043291827073 / -0.12568765383705657 / -0.1778696715913561 /
  -0.21891436781091722 / -0.22909650825350758, increments
  -0.09539722091878584 / -0.05218201775429953 / -0.04104469621956112 /
  -0.01018214044259036 -- still moving at the last step.

The fit's own increment across that same last step is +0.0137736 percentage points
(`open`) and -0.0226780 (`pec_box`); the measurement is +0.0013509 and -0.0101821.
Same sign, magnitude overstated 10.2x and 2.2x.  This is not a sign error on our
part and we are not asking to be corrected on it: the form predicts an increase
and the measurement is an increase, 10.2x smaller.  In-sample rms meanwhile rises
monotonically as widths are added while the held-out error falls:

- `open`: rms 0.00320812005094655 -> 0.004789565420395547 -> 0.007515189411677101
  for k = 3, 4, 5 widths; held-out |residual| at W = 25.6 mm 0.02730645652664221 ->
  0.018670342529051115 for k = 3 -> 4;
- `pec_box`: rms 0.0013836095296971339 -> 0.002421412597866212 ->
  0.005810686529961804; held-out |residual| 0.02096156578335323 ->
  0.016303825815470796.

Provenance of the numbers: `oos_width_form.py`, post-hoc, added 2026-12-14,
consumes only `artifacts/mode_convergence_result_v2.json` (sha256
`77a08b28f0973fed56adef64889efe274ae08c854c12679c13d8d968254ad94f`), derives the
width list from the stored measurements, asserts that k = 5 reproduces the stored
coefficients and rms to 0.0 absolute deviation, and runs no solver.

Questions:

- (a) Is `a + b/W` admissible in this campaign for ANY purpose after this test, or
  must it be withdrawn as a description as well as an extrapolation?
- (b) If it is withdrawn, may the width dependence be reported as a measured
  ladder with no functional form attached -- monotone, saturating in `open`, still
  moving in `pec_box` -- and does that satisfy the round-5 requirement that no
  asymptotic claim be made?
- (c) Is "in-sample rms rises while held-out error falls" sufficient falsification
  on its own, or does one held-out width per closure make the observation
  unadjudicable, in which case we report the increment overstatement as a fact and
  the form as unsupported, and claim nothing further?

We are NOT asking for a replacement form and we will not fit one on this evidence.
If the ruling is (b), we publish nothing; the record keeps the ladder and states
that no form is known to fit it.

## Q2. Is route C still admissible as one of the five separate quantities?

Route C is anchored at (19.2, 8.8) by definition, not by selection.  On adding the
one width:

- `open`: anchor `anchor_box_19.2_8.8` 236.4716090346247 -> 236.43763685119953
  (-0.03397218342517); `remaining_W_tail_at_H8.8` -0.002316300194736504 ->
  -0.01569439148329774 (x6.776); route A `tail_ratio_W` 0.0032903598160066677 ->
  0.02144620596169133 (x6.518); route C `beta_infinity` 236.46446076190435 ->
  236.41711092662902;
- `pec_box`: anchor 235.04986732769348 -> 235.07933830272083 (+0.02947097502735);
  `remaining_W_tail_at_H8.8` 0.9351429821205126 -> 0.9405804808088483 (+0.58 %);
  `tail_ratio_W` 0.4395911401322638 -> 0.44024862144515975 (+0.15 %); route C
  `beta_infinity` 236.2355672584618 -> 236.27049558814457.

Two questions, and we would like them answered separately per closure:

- (a) An extrapolation weight that moves by 6.5x when one record at another width
  is added: is that "not converged" in the round-5 sense, and does it disqualify
  route C as one of the five separate quantities -- or must route C be reported as
  "a definitional anchor plus a tail that is not converged", and if so is that a
  sixth quantity or still one of the five?
- (b) In `pec_box` the same two weights move by under 1 %.  Does the same ruling
  apply to both closures, or does the `pec_box` route C remain admissible while
  the `open` one does not?

## Q3. Route A minus route C changed sign below the separation scale

`open`: -0.0038561918364905523 -> +0.0029083824279325654 rad/m, a sign flip.
`pec_box`: +0.574220177564797 -> +0.5774576325370901 (+0.0032374549722931).
Both `open` values are about three orders of magnitude below `ROUTE_SEPARATION`
(0.250827919 rad/m).

Question: does a sign flip below the separation scale carry any information, or
should the difference be reported as "unresolved within separation" with no sign
quoted?  Until ruled, we quote neither sign in any outward-facing statement.

## Q4. Height independence fails for one closure only

Like-for-like pairs -- same closure, same W, same dx step, two heights -- are the
only admissible test, and there are four of them:

- `pec_box` at W = 6.4 mm: 50.75 % discrepancy -> FAIL;
- `pec_box` at W = 12.8 mm: 21.85 % -> FAIL;
- `open` at W = 6.4 mm: 0.14 % -> holds;
- `open` at W = 12.8 mm: 0.70 % -> holds.

A comparison that changes dx together with height (dx 0.4 -> 0.1333 against
dx 0.2 -> 0.1333) exists in the record and is NOT like-for-like; it is confounded
and we do not cite it either way.  We state that explicitly because an earlier
draft did cite it.

Questions: (a) is the height clause dead for `pec_box`, and does it survive for
`open`?  (b) May anything be said about height dependence in general, or must
anything said be per closure and per width?

## Q5. How to report a percentage of a numerical identity

The (W = 6.4 mm, H = 2.4 mm) box is the uniform-fill control: both closures return
the same beta there to about 1e-10 rad/m (263.7768964 and neighbours), which is
what the calibration files exist for.  Percentages computed on that gap are
+1448.202614379085 % and -102.35356200527704 %.

Question: we propose to suppress relative figures below a stated absolute floor
and to report such boxes as "measures no closure difference".  What floor should
be named, and should the absolute gap be reported even when it is that small?  At
present the record reports both the raw gap and the percentage, and says the box
carries no information.

## Q6. Is repairing a quoted anchor in errata scope?

`analyse_interaction.py` prints, and this generation reproduced verbatim:

```
DISAGREEMENTS WITH QUOTED ANCHORS (measured values stand)
  cumulative interaction at W25.6 (open): quoted -2.87938174272283  measured -2.87938174310014  delta -3.773102e-10
  cumulative interaction at W25.6 (pec_box): quoted -0.48864534210471  measured -0.2489244077027024  delta +2.397209e-01
  sub-rectangle [12.8,19.2] (pec_box): quoted -1.36058260142093  measured -1.360582577420928  delta +2.400000e-08
```

The first and third entries are at numerical-noise level.  The second is
substantive: because the two overlapping quoted sub-rectangles agree with the
measurement to 2.4e-08 rad/m, the quoted cumulative is the inconsistent quantity,
not the measurement.  The segment it omits is [19.2, 25.6] mm, whose measured
increment is -0.66777315974070 rad/m.  The quantity is a dx = 0.4 mm quantity, so
the records this generation adds do not touch it.

Questions: (a) is correcting a quoted anchor an errata act or a re-derivation that
needs its own registration?  (b) if any stored conclusion consumed the quoted
cumulative, does correcting it change that conclusion, or is the corrected value
required to be carried forward alongside the old one?

## Q7. A question we have answered ourselves, for confirmation only

Does the failure of `a + b/W` change the admissibility of the width-independence
verdicts already computed?  Our reading, which we ask to be confirmed or rejected
rather than assumed:

- the verdicts are spreads of MEASURED corrections and consume no fitted form, so
  they survive the form's failure;
- the EXTRAPOLATION does not survive, and no width beyond the measured set may be
  quoted;
- the verdicts at 72 records are: `open` H = 4.0 mm 0.3321749607522406 rad/m
  (1.32431x / 1.11351x) NOT supported; `open` H = 8.8 mm 0.2782918311166611
  MARGINAL; `pec_box` H = 4.0 mm 0.46703669164611483 rad/m (1.86198 / 1.56559)
  NOT supported; `pec_box` H = 8.8 mm 0.3944034105771266 NOT supported.

## What we will do with each answer

No run is gated on any answer.  Q1 decides whether the record keeps a form or a
bare ladder; Q2 decides whether route C keeps its place among the five quantities
or is demoted in one closure only; Q3 decides whether a sign may be quoted; Q4
decides whether the height clause is closure-specific; Q5 sets one reporting floor;
Q6 decides who may edit an anchor.  Until ruled, nothing is published, no
asymptotic statement is made, and the record states that the width form is
unsupported.
