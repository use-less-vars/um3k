# TE query — round 5: the interaction term

**Date:** 2026-12-14
**For:** theory-expert reviewer (TE)
**From:** engineering — mode-convergence campaign
**Status:** OPEN enquiry. Measured, **not** published, **not** frozen. No code, no protocol change and no gate is proposed.
**Contents:** Q14 (separability of the interaction term), Q15 (extrapolating the deficit in W), Q16 (status of the deliverable — **blocks publication**), Q17 (transfer of `dH_resid` in W), Q18 (the low-W point).

> This is a **QUESTION packet, not a ruling.** Nothing in it has been ruled on. Nothing in it may be read as a decision, an authorisation or a precedent. No acquisition and no host run is authorised by this document.

**Basis.** Read-only re-analysis, no solver run: `artifacts/interaction_term.json` (`generated_by` = `tools/host/mode_convergence/analyse_interaction.py`, md5 `408d6314d17420bf6f67976f5ba741a0`), which reads the 58 verbatim case records in `tools/host/mode_convergence/out/cases` (56 ok, 2 `skipped_budget`: the two `dx` 0.1333 mm records at W6.4/H8.8) plus `out/table.csv`; and `artifacts/mode_convergence_result_v2.json` (md5 `8fc9dd380be7bfeead7fb355b45422d6`). Fixed physics throughout: `eps_r` 4.4, substrate 1.6 mm, strip 3.2 mm, f 6 GHz; `meta.k0_rad_m` = 125.750701317, `meta.lambda0_mm` = 49.96540966670676. Cell spacing `dx` = 0.4 mm unless stated; heights H1 = 4.0 mm, H2 = 8.8 mm; widths W = 6.4 / 9.6 / 12.8 / 16.0 / 19.2 / 25.6 mm.

**Numbering note.** Q14–Q18 continue the campaign's series. Round 4 ended at Q13; its packet (`te_query_round4_mode_convergence_2026_12_13.md`) is **no longer retained on disk** — it was withdrawn when this one was written, so anything this document quotes from round 4 (including its two `route_b` values, now superseded, see below) survives only here and cannot be checked against the original. Q1–Q10 are still not on disk, so the continuation rests on the campaign briefing, not on a citable file. If TE holds Q1–Q10 elsewhere, this numbering should be corrected against it before answering.

## What changed since the last round

(iv) The interaction (mixed-difference) term is now **measured across the whole width range**, both closures, instead of at the single doubly-refined box that Q13 had to work from. That is the reason this packet exists: round 4 could only say the deficit was 0.49–0.57 % at one box; it can now be said what the term does as W grows, and whether it vanishes, saturates or keeps growing. It does not do the same thing in the two closures.
(v) The re-analysis also settles the **mesh correction at the reference width**: a full p = 1 correction at W = 12.8 mm is −1.069705931809451 rad/m (open) and −1.1826394228011994 rad/m (pec_box), which is what "mesh-corrected" means everywhere below (Q17).
(vi) A 10-record grid extension (W = 25.6 mm at H 5.6/7.2/12.8 and the H = 16.0 mm line) is **queued and not run**; predicted 22,371.7 s ≈ 6.2 h. Nothing in this packet depends on it, and no number here is taken from it.

## The grid, once (`B` at `dx` = 0.4 mm, rad/m)

| W (mm) | open H4.0 | open H8.8 | pec_box H4.0 | pec_box H8.8 |
|---|---|---|---|---|
| 6.4 | 253.21113527759368 | 253.1992024821885 | 218.10538941902993 | 222.28581295463565 |
| 9.6 | 244.25638794400174 | 243.7698952586891 | 224.2375487000533 | 230.43712441420183 |
| 12.8 | 241.27627003518214 | 239.91118640691542 | 227.92185706606355 | 233.8817119311282 |
| 16.0 | 240.43011698777843 | 238.3322429206857 | 230.16981709079346 | 235.38781692972415 |
| 19.2 | 240.20354139135597 | 237.659439527759 | 231.49685945581805 | 236.09613174346177 |
| 25.6 | 240.1296166244954 | 237.23830208599009 | 232.69746116309793 | 236.62896029100094 |

All 24 values verify against the quoted table and against `out/table.csv` with delta 0.0, `failures` empty (`verification.grid_vs_quoted_table`, `verification.table_csv_crosscheck`). Key: `grid_dx_0_4.<closure>.<H>.<W>`.

## The five mixed differences

M(W1→W2) = B(W2,H2) − B(W1,H2) − B(W2,H1) + B(W1,H1), key `interaction.<closure>.intervals[*].mixed`:

| interval (mm) | open | pec_box |
|---|---|---|
| 6.4 → 9.6 | −0.4745598899074537 | **+2.019152178542811** |
| 9.6 → 12.8 | −0.8785909429540766 | −0.2397208490838807 |
| 12.8 → 16.0 | −0.7327904388260151 | −0.7418550261339476 |
| 16.0 → 19.2 | −0.44622779650424604 | −0.6187275512869803 |
| 19.2 → 25.6 | −0.3472126749083486 | −0.6677731597407046 |

`sign_pattern` is `["negative"] × 5` for open; for pec_box it is `["positive", "negative", "negative", "negative", "negative"]`. The open differences are sign-definite and decelerating; the pec_box series **changes sign once, in the first interval**, and that single interval is larger than the sum of the other four.

## The cumulative interaction C(W) and the deficit

C(W) = sum of the mixed differences from W = 6.4 mm (`interaction.<closure>.cumulative_from_w6_4`); D(W) = B(W,4.0) − B(W,8.8), `interaction_tail_task2.per_closure.<closure>.deficit_dx04`:

| W (mm) | C open | C pec_box | D open | D pec_box |
|---|---|---|---|---|
| 6.4 | 0 (anchor) | 0 (anchor) | 0.01193279540518688 | −4.180423535605712 |
| 9.6 | −0.4745598899074537 | +2.019152178542811 | 0.48649268531264056 | −6.199575714148523 |
| 12.8 † | −1.3531508328615303 | +1.7794313294589301 | 1.3650836282667171 | −5.959854865064642 |
| 16.0 | −2.0859412716875454 | +1.0375763033249825 | 2.0978740670927323 | −5.2179998389306945 |
| 19.2 | −2.5321690681917914 | +0.4188487520380022 | 2.5441018635969783 | −4.599272287643714 |
| 25.6 | −2.87938174310014 | −0.2489244077027024 | 2.891314538505327 | −3.9314991279030096 |

† C(12.8) is **imported** from the round-4 quoted sub-rectangles (`verification.sub_rectangles`: −1.35315083286174 open, +1.77943132945893 pec_box) rather than recomputed here; the recomputation in `interaction.*.cumulative_from_w6_4` agrees to 2.0983215165415459e−13 and 2.220446049250313e−16 respectively.

`telescope_residual` = 0.0 for both closures; `sum_of_increments` equals `cumulative_at_w25_6` exactly (−2.87938174310014 open, −0.2489244077027024 pec_box). **Disclosed discrepancy:** the earlier quoted cumulative at W25.6 was −2.87938174272283 (agrees to 3.7731018309727915e−10) for open but −0.48864534210471 for pec_box, i.e. 0.2397209344020076 away from the recomputed −0.2489244077027024, because the earlier figure carried the first interval with the wrong sign. The same defect appears once more in `verification.sub_rectangles` (sub-rectangle [12.8, 19.2] pec_box: quoted −1.36058260142093, measured −1.360582577420928, delta 2.4000001985768904e−08) and in `verification.anchor_disagreements`. We are not asking TE to adjudicate the arithmetic; we are stating that the pec_box series in this packet is the recomputed one and that the earlier quoted pec_box cumulative is **superseded**.

## The limit of the deficit as W → ∞, estimated two ways

`interaction_tail_task2.per_closure.<closure>`; `dx` = 0.4 mm, H1 = 4.0, H2 = 8.8.

| | model | direct limit (`deficit_dx04`) | indirect limit (`h1_limit − h2_limit`) |
|---|---|---|---|
| open | `geom_per_3.2mm` | 3.2450846108601024 | 3.1752129463528718 |
| open | `exp_fit_all` | 3.6349489039938665 | 2.9831354348975765 |
| open | `exp_fit_last2` | 3.038322011051983 | 3.007523388294743 |
| open | `geom_raw` (not a primary model) | 4.1088724193008375 | 3.560245516616078 |
| open | **summary (n = 3 primaries)** | **3.306118508635317 ± 0.2983134464709418** | **3.055290589848397 ± 0.09603875572764764** |
| pec_box | all five models | **refused**, `"increments change sign"` | −2.858724368823175 (geom_per_3.2mm) / −3.3776145768855486 (`exp_fit_all`) / −3.475550147915527 (`exp_fit_last2`) |
| pec_box | **summary (n = 3 primaries)** | **n = 0, no central** | **−3.237296364541417 ± 0.30841288954617596** |

The two open routes differ by ≈ 0.25 rad/m (difference of the two centrals), i.e. more than either half-width. The three "primaries" are `geom_per_3.2mm`, `exp_fit_all`, `exp_fit_last2`; `geom_raw` is the raw-geometry variant and `aitken_last3` is never admitted (`growth_note`). For **pec_box the direct route yields nothing at all** — the increment-sign refusal is the whole reason the pec_box interaction has no admissible tail.

Un-sampled remainder beyond the largest recorded width (`uncertainty_ledger_task5.terms.c_w_tail_remainder`), and the un-sampled deficit growth beyond the anchor W = 12.8 mm (`...d_w_deficit_growth_beyond_anchor`):

| quantity | open | pec_box |
|---|---|---|
| geometric tail limit of C(W), ratio | −3.2331518154549155, ratio 0.3890531670465363 | refused (`"increments change sign"`) |
| tail remainder beyond W = 25.6 | −0.35377007235477564 | — |
| deficit growth beyond anchor (measured at W12.8) | 1.3650836282667171 | −5.959854865064642 |
| same, `lower` / `mean_of_six` / `bracket_upper` | 1.6180518066308593 / 1.8156209209751402 / 1.8800009825933852 | — (`admissible` false) |
| same, `ceiling` | 2.2698652757271494 | — |
| `direction` | one-sided DOWN | `"unquantified: no admissible tail limit"` |

## The corrections ledger, one term at a time

`uncertainty_ledger_task5` carries each source as a separate named term and emits **no combined figure and no band** (`combined` = null, `no_band_note`).

| term | open | pec_box |
|---|---|---|
| (a) route spread half width, three routes | 0.034052322491518794 | 0.2861636370542726 |
| (a) six-route half width | 0.2861636370542726 (all six: min 236.21354015682604, max 236.7858674309346, mean 236.46869556448624) | |
| (b) quoted-value delta | median here 236.47295280432894 vs round-4 236.40716496350944 → 0.06578784081949607 | |
| (c) W-tail remainder of the interaction | −0.35377007235477564 (limit −3.2331518154549155) | refused |
| (d) deficit growth beyond anchor | 1.6180518066308593 … 1.8800009825933852 (ceiling 2.2698652757271494) | unquantified |
| (e) mesh-order bracket | p ∈ [0.6981, 1.0219]; half width 0.17020438794988718 vs quoted bracket 0.117062 (excess 0.05314238794988718) | p ∈ [0.9169, 1.2518]; 0.11889836517307854 vs 0.104919 (excess 0.013979365173078545) |
| (f) closure gap at H = 8.8 | W6.4 30.91338952755285 / W9.6 13.332770844487271 / W12.8 6.029474475787225 / W16.0 2.9444259909615482 / W19.2 1.5633077842972227 / **W25.6 0.6093417949891489** | |
| mesh full correction at W = 12.8 (`mesh_fit_task4`) | −0.45235868166901355 % = **−1.069705931809451 rad/m** (a −0.17721907660992386, b −1.253382764149339, rms 0.0032081200509465287) | −0.5001161480737215 % = **−1.1826394228011994 rad/m** (a −0.32352744999519584, b 1.8808160245333772, rms 0.0013836095296971488) |

`mesh_fit_task4` model: 100·(B(`dx` 0.2) − B(`dx` 0.4))/B(`dx` 0.4) = a + b/W fitted at H = 4.0 on W ∈ {6.4, 9.6, 12.8}; "corrected" everywhere in this packet means **full p = 1** correction, twice the 0.4 → 0.2 difference.

## Route D: the mesh-corrected answer

Route D = `b_inf`(W → ∞ at H = 8.8 mm) − `dH_resid` (`route_d_task4`), per model and as the mean of the three primaries:

| | model | raw route D | mesh-corrected route D |
|---|---|---|---|
| open | `geom_per_3.2mm` | 236.67777469364165 | 235.69900498677322 |
| open | `exp_fit_all` | 236.88411375665618 | 235.83540358492334 |
| open | `exp_fit_last2` | 236.85939177730268 | 235.82622485717022 |
| open | `aitken_last3` (not admitted) | 236.27999923163338 | 235.4735334626381 |
| open | **mean of three** | **236.80709340920018 ± 0.10316953150726249** | **235.78687780962227 ± 0.0681992990750615** |
| pec_box | `geom_per_3.2mm` | 236.88936136950002 | 235.53176157531905 |
| pec_box | `exp_fit_all` | 236.52464476304803 | 235.3006436305253 |
| pec_box | `exp_fit_last2` | 236.58833453435122 | 235.3320513845669 |
| pec_box | `aitken_last3` (not admitted) | 237.9932143244983 | 236.05911798615108 |
| pec_box | **mean of three** | **236.66744688896642 ± 0.1823583032259961** | **235.38815219680373 ± 0.11555897239688306** |

Measured against the six-route median (`route_d_task4.per_closure.*.comparison`, `median_v2` = 236.47295280432894): raw means sit **above** it by +0.3341406048712372 (open) and +0.1944940846374834 (pec_box); mesh-corrected means sit **below** it by −0.6860749947066722 (open) and −1.0848006075252101 (pec_box).

## The H-check that the transfer rests on

Re-analysis of the W = 12.8 mm H-series, pec_box, six nodes 4.0 / 5.6 / 7.2 / 8.8 / 12.8 / 16.0 mm (`h_series_crosscheck_task2`): every node reproduces its quoted value with delta 0.0 (`rows[*].match` true). H-limit at reference height: `summary.central` = 234.13528399435594 ± 0.0014521430648102296 (n = 3, min 234.134239257009, max 234.13714354313862); the figure previously quoted for this check was 234.1342 ± 0.0025, which the re-analysis still contains but no longer centres on. `b_at_reference_h` (H = 8.8) = 233.8817119311282, hence `dH_resid` = **0.2535720632277503**, spanning [0.2525273258808056, 0.2554316120104261] over the models (`geom_per_3.2mm` 0.2554316120104261, `geom_raw` 0.251038294279482, `exp_fit_all` 0.25275725179193387, `exp_fit_drop_first` 0.253020706101978, `exp_fit_last2` 0.2525273258808056). Mesh-corrected: 0.2521767088811089 (open) / 0.2526765040174439 (pec_box), `route_d_task4.note.h_residual`.

## What this changes

- **Superseded:** the round-4 headline median 236.40716496350944 rad/m. `B6_beta_infinity.median` is now **236.47295280432894** with `range` [236.21354015682604, 236.7858674309346]. The two `route_b_joint_model` figures quoted in round 4 also moved in the regenerated v2 file: open 236.312383014893 → **236.44395869653204**, pec_box 236.2246570939447 → **236.3547968489839**. `prior_claim.delta_from_new_median` is now 1.5270471956710594 (`survives` false).
- **Superseded:** the round-4 quoted pec_box cumulative interaction at W25.6 (−0.48864534210471) — see the disclosed discrepancy above.
- **Not restated:** the round-4 "± 1.0 rad/m" band. It was quoted against the six-route span; the mesh-corrected route D means now sit 0.6860749947066722 and 1.0848006075252101 below the centre, i.e. the pec_box one falls about 0.08 rad/m outside that band. Whether the band may be restated is Q16.
- **Confirmed, not changed:** the sub-additivity deficit of round 4 (−1.1790182353302612 rad/m open, −1.360582577420928 pec_box at W19.2/H8.8) is consistent with the cumulative interaction measured here at the same box, and the term keeps growing with W in the open closure instead of saturating.
- **No `beta` is published by this document**, no number is frozen, and no earlier published number is corrected here. This packet is a request for reading, not a result.

---

## Q14 — Is the interaction term separable, and may a geometric tail be read off five intervals?

**Measurement.** The five mixed differences and the cumulative C(W) above. In the open closure the term is sign-definite, grows monotonically in magnitude, and decelerates: 0.4745598899074537 → 0.8785909429540766 → 0.7327904388260151 → 0.44622779650424604 → 0.3472126749083486, with an implied tail ratio of 0.3890531670465363 (the `geom_per_3.2mm` model that survives) and an un-sampled remainder of −0.35377007235477564. In pec_box the sign changes in the first interval, the cumulative peaks at +2.019152178542811 at W9.6 and crosses zero between 19.2 and 25.6 (−0.2489244077027024 at 25.6), so **no** model yields a direct limit — all five are refused with `"increments change sign"`.

**Expected objection.** "One sign change in one closure is not a measurement of non-separability, it is a small box where the closed cavity has not yet become a waveguide; the first interval at W6.4 is dominated by the same wall that makes W6.4/H4.0 the outlier in every earlier table; and a geometric ratio read off five intervals whose last two differ by a factor 0.78 is fitted, not measured."

**Ruling requested.** (a) Is a sign-definite, W-decaying interaction in the open closure and a sign-changing one in pec_box *expected* physics (a radiating open boundary accumulates a growing correction; a closed cavity sheds it), or is it evidence that the two closures are not converging to the same limit — which would matter beyond this packet? (b) Is the geometric tail (limit −3.2331518154549155, remainder −0.35377007235477564, ratio 0.3890531670465363) admissible off five intervals, or must the interaction be carried as an un-extrapolated measurement at the largest box? (c) For pec_box, is "no admissible tail" the correct reading — i.e. the interaction genuinely resolves rather than saturating — or is a refused series a signal that the increment-sign test is being applied to a quantity it was never designed for?

---

## Q15 — Which deficit limit is the object to quote, and with what bar?

**Measurement.** Two estimates of lim<sub>W→∞</sub> D(W), open: direct **3.306118508635317 ± 0.2983134464709418** (n = 3, min 3.038322011051983, max 3.6349489039938665); indirect, as limit(B(W,4.0)) − limit(B(W,8.8)) with the models paired one to one, **3.055290589848397 ± 0.09603875572764764** (n = 3, min 2.9831354348975765, max 3.1752129463528718). The measured deficit at the largest box is D(25.6) = 2.891314538505327 open. pec_box: direct n = 0; indirect central −3.237296364541417 ± 0.30841288954617596.

**Expected objection.** "The two routes disagree by ≈ 0.25 rad/m, which is more than either half width, so neither is a limit; the indirect spread being three times smaller is not evidence that it is three times better, since it is a difference of two extrapolations that are not independent; and picking the narrower one after seeing both is estimator shopping."

**Ruling requested.** (a) Is the deficit limit the right object at all, or should the interaction be reported only as a function of W with no limit claimed? (b) If a limit is claimed, which route — and does the paired (indirect) route deserve the narrower bar? (c) What bar is honest, if neither half width is: the ± 0.2983134464709418 of the direct route, the range of the six primary models, or the 0.25 rad/m disagreement between routes? We will not choose on the narrower number alone.

---

## Q16 — May the deliverable be released at all? (**this question blocks publication**)

**Measurement.** Six-route median 236.47295280432894, six-route span [236.21354015682604, 236.7858674309346]. The mesh correction at W = 12.8 mm is −1.069705931809451 rad/m (open) and −1.1826394228011994 rad/m (pec_box), i.e. 0.45–0.50 %, and it is the **largest single unapplied systematic** in the campaign. Applying it to the mesh-extrapolated routes gives route D means of 235.78687780962227 (open) and 235.38815219680373 (pec_box), which sit 0.6860749947066722 and 1.0848006075252101 **below** the six-route median. The route set is **not uniformly corrected.** Routes a/b/c of `B6` are computed from per-width mesh-corrected values (`B6_beta_infinity.per_closure.<closure>.corrected_dx04.*`), whereas route D (`route_d_task4`) is computed from the raw grid (`...raw.*`, means 236.80709340920018 (open) and 236.66744688896642 (pec_box), which sit +0.3341406048712372 and +0.1944940846374834 **above** the median) and is corrected once, at W = 12.8 mm (`...mesh_corrected.*`). The six-route median therefore pools routes that are not all priced on the same mesh basis, and the route that does carry the applied correction sits low by an amount comparable to the band that was quoted around it.

**Expected objection.** "You are comparing a corrected route against a median that is not corrected on the same basis, so of course they differ — make the basis uniform, or quote the route you believe. And a number whose own correction moves it outside its band has no business being released, even internally."

**Ruling requested.** (a) Is it admissible to quote the six-route median as the central value while route D — the only route carrying both the mesh and the H-tail correction — lies 0.69 / 1.08 rad/m below it, or must the central value itself be the corrected figure — and if so, which closure? (b) Does a measured systematic larger than the quoted half width bar publication of the number (internal-with-band), or only bar publication of the band? (c) Is the correct treatment to widen the band to cover the correction, to quote the number with the correction applied, or to quote nothing until the queued 6.2 h extension and a second width's mesh refinement land? **We are not publishing or freezing anything until this is answered.**

---

## Q17 — May `dH_resid` be transferred unchanged in W?

**Measurement.** `dH_resid` = 0.2535720632277503 rad/m is measured at **W = 12.8 mm only** — the only width carrying an H-series (4.0 / 5.6 / 7.2 / 8.8 / 12.8 / 16.0 mm) — and is then subtracted unchanged at W = 25.6 mm in route D (`route_d_task4.note.transfer_note`: "the residual is measured at W = 12.8 mm, the only width carrying an H-series, and is reused at W = 25.6 mm in route D: the H-curvature is transferred unchanged in W, so it is a proxy and not a measurement at the reference box"). Model spread of the residual is [0.2525273258808056, 0.2554316120104261]; mesh-corrected it is 0.2521767088811089 (open) / 0.2526765040174439 (pec_box). Direction: subtracting it **lowers** the answer; a residual that shrinks with W would mean route D is biased low.

**Expected objection.** "The H-tail is a 0.108 % effect measured at one width and applied at another; if it shrinks with W the transfer over-corrects, and if it grows it under-corrects, and you have no measurement either way. Its magnitude is small enough to be inside your model spread, which means it may not deserve to be a term at all."

**Ruling requested.** (a) Is a constant-in-W transfer of a 0.25 rad/m H-tail admissible, and in which direction should the resulting uncertainty be carried? (b) Given that it is applied as a correction in route D but is not applied to routes a/b/c, does that asymmetry make the route comparison meaningless — i.e. must all six routes be either corrected or uncorrected before they are pooled? (c) Is the honest alternative to drop the H-tail (route D with `dH_resid` = 0, i.e. `b_inf_h2`) and carry it as an uncertainty instead? We have not done that in any table above.

---

## Q18 — May the W = 6.4 mm box stay in the interaction analysis?

**Measurement.** In pec_box, W6.4/H8.8 (222.28581295463565) sits *above* W9.6/H8.8 within the same H, i.e. the sequence is non-monotone at the first node in the H = 8.8 series, and the first interval's mixed difference +2.019152178542811 carries the opposite sign to the other four. That single interval is what makes the pec_box cumulative cross zero and what forces the "increments change sign" refusal. In open the same box is harmless: D(6.4) = 0.01193279540518688, essentially zero.

**Expected objection.** "W6.4 is 0.128 λ0 wide at 6 GHz and sits next to the box wall in both directions; it is an outlier in every table you have produced, and you are now letting it set the sign of a closure-wide conclusion. Drop it and the pec_box interaction may be well behaved."

**Ruling requested.** (a) Should the interaction analysis anchor at W = 9.6 mm instead of 6.4 mm, or is the small box legitimately part of the asymptotics? (b) If the anchor moves to 9.6, the pec_box cumulative loses its positive excursion entirely and the sign story in Q14 changes — is that a reason to *require* the small box, or a reason to distrust the term? (c) Is a series that changes sign once, at the smallest box, admissible evidence about the closure, or should the interaction conclusion be restricted to the open closure and pec_box be left unquantified?

---

## What we ask

1. **Q14–Q18, in that order.** Q14 and Q18 govern whether the interaction term is a measurable object at all; Q15 governs the width of any bar; Q17 governs whether route D may be compared with routes a/b/c. **Q16 blocks publication** — we are not releasing, freezing or quoting a central value, and not restating any band, until it is answered.
2. **Where a question cannot be answered**, say which reading to carry by default. The conservative branch we would otherwise take, applied as a unit and stated as an assumption: the interaction term is quoted as a measured function of W with no limit claimed (Q14b, Q15a denied); route D is quoted only as a diagnostic, never as the central value, and its mesh-corrected mean is not used (Q16a); `dH_resid` is carried as an uncertainty, not applied as a correction, so no route above is mesh- or H-tail-corrected (Q17c); and the interaction conclusion is restricted to the open closure, pec_box being left unquantified (Q18c). Under that branch **nothing is published and nothing is frozen**, and the internal number keeps the round-4 label.
3. **What we will not do on our own initiative:** re-anchor the width grid at 9.6 mm and re-derive the term (Q18), pool corrected and uncorrected routes into one median (Q17b), or widen the ± 1.0 band to cover the mesh correction without being told to (Q16c).
4. If a ruling requires the queued 10-record extension or an H-series at a second width before it can be given, say so explicitly and we will run it (≈ 6.2 h) rather than answer by inference. No acquisition, no host run beyond that, and no protocol change is proposed by this document.
