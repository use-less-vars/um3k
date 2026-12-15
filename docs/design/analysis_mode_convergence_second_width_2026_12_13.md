# Second width: what the 2026-12-13 mode-convergence generation says about width independence

* record set: **72** files on disk - 70 `status=ok`, 2 `status=skipped_budget`, 0 `status=error`; **70 used**
* campaign date: **2026-12-13**
* substrate eps_r: **4.4** (majority over the ok records; eps_r values present: 1.0, 4.4)
* analyst script: `tools/host/mode_convergence/analyse_convergence_v2.py` (read-only re-analysis; no solver was run)
* machine-readable result: `artifacts/mode_convergence_result_v2.json` (sha256 `77a08b28f0973fed56adef64889efe274ae08c854c12679c13d8d968254ad94f`), superseding `artifacts/mode_convergence_result.json`, which is left untouched

This is a technical record of what the second-width generation *measures*. It adds no model and no threshold: every number below is quoted from one of the three artefacts written by the v2 script on 2026-12-13, and every table row can be checked against them.

## 1. What this record covers

| artefact | lines | bytes | sha256 |
|---|---:|---:|---|
| `tools/host/mode_convergence/out/mesh_vs_width.md` | 171 | 14984 | `061b67845ba370e2b145ebb034e855550eba67aebf68091252b5b2aaab6da9a2` |
| `tools/host/mode_convergence/out/dh_vs_width.md` | 56 | 6230 | `fec8b66df1cec2ac7b76a6ba6de0b6089fb828b3305a3549d4ce19cb3afa9e79` |
| `tools/host/mode_convergence/out/closure_gap.md` | 109 | 11013 | `49ef5f6e8af3c4e1f25b0b3700541925a7a8510f3d6181780d0c5e0addb61e46` |

The four questions the generation was built to answer:

1. does the mesh-refinement correction depend on the box width?
2. does the Delta-h residue depend on the box width?
3. does the closure gap `open - pec_box` shrink monotonically with width, and how much of each closure's own mesh error survives in the gap?
4. does any of it depend on the box height?

The answer to (1) and (2) is the same in shape: **width independence is not supported**, and the width variation is larger than the numerical bracket that could excuse it. Answers to (3) and (4) are quantitative but not decisive, and are recorded as measured.

## 2. The record set

Census over `out/cases/*.json` (72 files):

| quantity | value |
|---|---:|
| records on disk | 72 |
| `status=ok` | 70 |
| `status=skipped_budget` | 2 |
| `status=error` | 0 |
| records used by the analysis | 70 |
| grid records | 58 |
| calibration records (`*__eps{1,4.4}_uniform`) | 12 |
| records newly added by this generation | 2 |
| `k0` [rad/m] | 125.750701317 |
| `lambda0` [mm] | 49.96540966670676 |

* the two skipped records are `open__W6.4mm_H8.8mm_dx0.1333mm.json` and `pec_box__W6.4mm_H8.8mm_dx0.1333mm.json` - both `status=skipped_budget`, so no beta exists for them and they enter no table;
* the 12 calibration records are all at `W = 6.4 mm`, `H = 2.4 mm`, over the spacings 0.4 / 0.2 / 0.1333 mm, split 6 at eps_r = 1.0 and 6 at eps_r = 4.4; their max |relative deviation| from the exact mode is 4.1484050521469134e-11;
* the build note recorded on the generation is verbatim: "Campaign is closed at these 72 records on disk (70 of them used); the previous generation saw 70 files."

Geometry present (grid records): closures `open` and `pec_box`; widths 6.4, 9.6, 12.8, 16.0, 19.2, 25.6 mm; heights 4.0, 5.6, 7.2, 8.8, 12.8, 16.0 mm in the grid (plus 2.4 mm in the calibration files only); spacings 0.4, 0.2, 0.1333 mm at `H = 4.0`, 0.4, 0.2, 0.16 mm at `H = 8.8`, and 0.4 mm elsewhere.

## 3. Mesh refinement versus width

Method, verbatim from `mesh_vs_width.md`: "one row per adjacent spacing pair of every width's dx ladder at a fixed (closure, H); Delta = beta(fine) - beta(coarse); per step the spread is max - min of Delta over the widths sharing that step at that H". The spread is compared with two reference scales already established in the mode-convergence work, not with a physical convergence threshold:

* `ROUTE_SEPARATION` = 0.250827919 rad/m - the separation between the two admissible route families;
* `DIRECT_HALF_WIDTH` = 0.2983134464709418 rad/m - the half-width of the direct estimate.

Convention: a NEGATIVE Delta means the coarse mesh over-predicts and the value falls as the mesh is refined.

### 3.1 The two ladders that carry more than one width

`H = 4.0 mm`, step 0.4 -> 0.2 mm (the only step at this height with more than one contributing width):

| closure | W [mm] | beta(0.4) [rad/m] | beta(0.2) [rad/m] | Delta [rad/m] | Delta/beta [%] |
|---|---:|---:|---:|---:|---:|
| `open` | 6.4 | 253.21113527759368 | 252.27026584344057 | -0.9408694341531145 | -0.37157506249543315 |
| `open` | 9.6 | 244.25638794400174 | 243.49373402515616 | -0.7626539188455865 | -0.3122349942472877 |
| `open` | 12.8 | 241.27627003518214 | 240.61958970660027 | -0.6566803285818708 | -0.2721694630334412 |
| `open` | 19.2 | 240.20354139135597 | 239.59141453003213 | -0.6121268613238442 | -0.2548367346202134 |
| `open` | 25.6 | 240.1296166244954 | 239.52092215109454 | -0.6086944734008739 | -0.2534857973611496 |
| `pec_box` | 6.4 | 218.10538941902993 | 218.03932435235683 | -0.06606506667310441 | -0.030290432918270733 |
| `pec_box` | 9.6 | 224.2375487000533 | 223.95570978607049 | -0.2818389139828241 | -0.12568765383705655 |
| `pec_box` | 12.8 | 227.92185706606355 | 227.51645320741522 | -0.4054038586483273 | -0.17786967159135608 |
| `pec_box` | 19.2 | 231.49685945581805 | 230.99007956943822 | -0.5067798863798316 | -0.21891436781091722 |
| `pec_box` | 25.6 | 232.69746116309793 | 232.1643594047787 | -0.5331017583192192 | -0.22909650825350758 |

`H = 8.8 mm`, step 0.4 -> 0.2 mm (two widths only):

| closure | W [mm] | beta(0.4) [rad/m] | beta(0.2) [rad/m] | Delta [rad/m] | Delta/beta [%] |
|---|---:|---:|---:|---:|---:|
| `open` | 6.4 | 253.1992024821885 | 252.25964421597675 | -0.9395582662117477 | -0.3710747336488319 |
| `open` | 12.8 | 239.91118640691542 | 239.24991997182033 | -0.6612664350950865 | -0.27562967988224896 |
| `pec_box` | 6.4 | 222.28581295463565 | 222.1862198636992 | -0.09959309093645174 | -0.04480406986512307 |
| `pec_box` | 12.8 | 233.8817119311282 | 233.38771542961462 | -0.4939965015135783 | -0.21121638687981165 |

At `H = 5.6`, 7.2, 12.8 and 16.0 mm no width has more than one spacing, so no mesh-refinement row exists at those heights.

### 3.2 Verdicts (spliced verbatim from `mesh_vs_width.md`, `## Summary of width-independence verdicts` -> EOF; heading demoted one level)

| closure | H [mm] | step [mm] | n widths | spread(Delta) [rad/m] | mean abs(Delta) [rad/m] | spread/beta [%] | spread/ROUTE_SEPARATION | spread/DIRECT_HALF_WIDTH | verdict |
|---|---:|---|---:|---:|---:|---:|---:|---:|---|
| `open` | 4.0 | 0.4 -> 0.2 | 5 | 0.3321749607522406 | 0.716205003261058 | 0.1362 | 1.32431 | 1.11351 | width-independence NOT supported |
| `open` | 8.8 | 0.4 -> 0.2 | 2 | 0.2782918311166611 | 0.8004123506534171 | 0.1129 | 1.10949 | 0.932884 | width-independence MARGINAL (only 2 widths contribute - not decisive: a two-width spread cannot establish width-independence either way) |
| `pec_box` | 4.0 | 0.4 -> 0.2 | 5 | 0.46703669164611483 | 0.3586378968006613 | 0.2058 | 1.86198 | 1.56559 | width-independence NOT supported |
| `pec_box` | 8.8 | 0.4 -> 0.2 | 2 | 0.3944034105771266 | 0.29679479622501503 | 0.1729 | 1.57241 | 1.32211 | width-independence NOT supported (only 2 widths contribute - not decisive: a two-width spread cannot establish width-independence either way) |

Reading:

* at `H = 4.0 mm`, five widths each carry a measured 0.4 -> 0.2 step for both closures. The Delta spread (0.3321749607522406 rad/m for `open`, 0.46703669164611483 rad/m for `pec_box`) exceeds BOTH reference scales - i.e. the width variation of the mesh correction is as large as the ambiguity between the two admissible route families, and larger than the direct estimate's own half-width;
* the signed Delta is negative at **every** width and both closures (10 of 10 rows at `H = 4.0`, 4 of 4 at `H = 8.8`): refining the mesh always lowers beta. The disagreement is in the magnitude, not the sign;
* the magnitude ordering is opposite between the closures. `open` has its largest correction at the narrowest box (W = 6.4: -0.9408694341531145 rad/m) and flattens by W = 25.6 (-0.6086944734008739); `pec_box` starts almost flat at W = 6.4 (-0.06606506667310441) and grows to -0.5331017583192192 at W = 25.6. Neither closure's correction is a constant, and they are not even monotone in the same direction;
* the `H = 8.8` row for `pec_box` is quantitatively the odd one out: the two-width spread 0.3944034105771266 rad/m is nearly half the mean |Delta| (0.29679479622501503 rad/m) because the correction at W = 6.4 (-0.09959309093645174) is five times smaller than at W = 12.8 (-0.4939965015135783).

## 4. Delta-h residue versus width

Method, verbatim from `dh_vs_width.md`: "residue = tail_summary central - beta(H = 8.8 mm) on the imported node basis, dx = 0.4 mm; bracket = min..max of the admissible primary model limits (Aitken excluded) is reported as the quantity itself, because the v2 script defines no criterion to test it against; control = 6-node residue at `pec_box` / W = 12.8 mm must equal 0.2535720632277503 bit-identically."

The script declares NO convergence criterion for this residue: its 1e-12 tolerance is an anchor-equality tolerance and its 1e-9 tolerance is a mesh-refit tolerance. The bracket is therefore reported as the quantity, never tested against an invented threshold.

### 4.1 Residue per width (spliced verbatim from `dh_vs_width.md`, `## Residue per width` -> before `## Is the residue constant in width?`; heading demoted one level)

| closure | W [mm] | node basis | central [rad/m] | beta(H = 8.8) [rad/m] | residue [rad/m] | bracket width [rad/m] | bracket / \|residue\| [%] |
|---|---:|---|---:|---:|---:|---:|---:|
| `open` | 16.0 | 3-node | 238.32274239699916 | 238.3322429206857 | -0.009500523686540419 | 1.0775116834338405e-06 | 0.011341603041949918 |
| `open` | 19.2 | 3-node | 237.61625793515654 | 237.659439527759 | -0.043181592602451246 | 0.0001516586984280366 | 0.35121145212098437 |
| `open` | 25.6 | 3-node | 237.13417434267885 | 237.23830208599009 | -0.10412774331123842 | 0.0010895494487215274 | 1.046358457481267 |
| `pec_box` | 12.8 | 3-node | 234.1392520003816 | 233.8817119311282 | 0.2575400692533947 | 0.003405523999816751 | 1.3223278263803069 |
| `pec_box` | 12.8 | 6-node | 234.13528399435594 | 233.8817119311282 | 0.2535720632277503 | 0.002904286129620459 | 1.1453494098093617 |
| `pec_box` | 16.0 | 3-node | 235.67331347942556 | 235.38781692972415 | 0.28549654970140637 | 0.005049846295548832 | 1.7687941590994143 |
| `pec_box` | 19.2 | 3-node | 236.36387560339483 | 236.09613174346177 | 0.2677438599330628 | 0.0051015216414498354 | 1.9053739057639787 |
| `pec_box` | 25.6 | 3-node | 236.83869133718815 | 236.62896029100094 | 0.2097310461872155 | 0.0035979336619789137 | 1.7154988388162782 |

Not listed (no residue exists): `open` and `pec_box` at W = 6.4 and 9.6 mm have no dx = 0.4 record at H = 16.0; `open` at W = 12.8 mm has central = None because all three admissible primary models refused.

### 4.2 Is the residue constant in width? (spliced verbatim; heading demoted)

`open`: 3-node residue over W = 16.0 mm -> -0.009500523686540419, 19.2 mm -> -0.043181592602451246, 25.6 mm -> -0.10412774331123842 rad/m; spread = 0.094627219624698 rad/m; sign(s) = negative.

`pec_box`: 3-node residue over W = 12.8 mm -> 0.2575400692533947, 16.0 mm -> 0.28549654970140637, 19.2 mm -> 0.2677438599330628, 25.6 mm -> 0.2097310461872155 rad/m; spread = 0.07576550351419087 rad/m; sign(s) = positive.

Node-set sensitivity at `pec_box` / W = 12.8 mm: 3-node residue 0.2575400692533947 rad/m vs 6-node residue 0.2535720632277503 rad/m (difference -0.003968006025644399 rad/m).

The closures do NOT share the residue sign: `open` is negative, `pec_box` is positive. The residue is not a shared extrapolation error that the gap would cancel - and its width variation is what kills the width-independence reading.

### 4.3 Bracket width versus residue spread (spliced verbatim; heading demoted)

`open`: 3 contributing rows over W = 16.0, 19.2, 25.6 mm. Largest bracket 0.0010895494487215274 rad/m; residue spread 0.094627219624698 rad/m; spread / largest bracket = 86.85.

`pec_box`: 5 contributing rows over W = 12.8, 16.0, 19.2, 25.6 mm. Largest bracket 0.0051015216414498354 rad/m; residue spread 0.07576550351419087 rad/m; spread / largest bracket = 14.85.

In both cases the width variation of the residue is one to two orders of magnitude larger than the bracket that a numerical-noise excuse would need, so the variation is real.

## 5. The closure gap `open - pec_box`

The gap file consumes 60 records (58 grid + the 6 uniform eps_r = 4.4 calibration files = 64 candidates, of which 60 form shared triples) and reports 30 (W, H, dx) triples present for BOTH closures. Largest and smallest:

* largest gap (worst agreement, narrowest structure): W = 6.4 mm, H = 4.0 mm, dx = 0.4 mm -> 35.10574585856375 rad/m (16.095771843178827% of beta(pec_box));
* smallest gap: W = 6.4 mm, H = 2.4 mm, dx = 0.1333 mm -> -1.2676082405960187e-11 rad/m (-4.805607533645636e-12% of beta(pec_box)) - the single negative gap, and at ~1e-11 rad/m it is a numerical identity, not a measurement.

The width sequence at `H = 4.0 mm`, dx = 0.4 mm, is monotone decreasing in W:

| W [mm] | beta(open) [rad/m] | beta(pec_box) [rad/m] | gap [rad/m] | gap/pec [%] |
|---:|---:|---:|---:|---:|
| 6.4 | 253.21113527759368 | 218.10538941902993 | 35.10574585856375 | 16.095771843178827 |
| 9.6 | 244.25638794400174 | 224.2375487000533 | 20.018839243948435 | 8.927514307929854 |
| 12.8 | 241.27627003518214 | 227.92185706606355 | 13.354412969118584 | 5.859206809309115 |
| 16.0 | 240.43011698777843 | 230.16981709079346 | 10.260299896984975 | 4.457708672087821 |
| 19.2 | 240.20354139135597 | 231.49685945581805 | 8.706681935537915 | 3.761036739766059 |
| 25.6 | 240.1296166244954 | 232.69746116309793 | 7.432155461397485 | 3.1939134291578193 |

At `H = 8.8 mm`, dx = 0.4 mm the same monotone decrease runs over the same six widths (30.91338952755285 / 13.332770844487271 / 6.029474475787225 / 2.9444259909615482 / 1.5633077842972227 / 0.6093417949891489 rad/m); at `H = 16.0 mm`, dx = 0.4 mm over four widths (5.7933854780735885 / 2.6603095053279446 / 1.2637073085376471 / 0.3059946309766701 rad/m). Every sequence with more than one width present is monotone decreasing; sequences with a single width (`H = 2.4`, `H = 5.6`, `H = 7.2`, and the 0.1333 mm and 0.16 mm ladders) have no ordering to test.

### 5.1 Every shared (W, H, dx) triple

The table below is spliced verbatim from `out/closure_gap.md`, table `## Closure gap (open - pec_box) per shared record` (artifact lines 12-43: header, separator, 30 body rows). Its column headings are the artifact's own. The six `H = 4.0 mm`, dx = `0.4 mm` rows of the sequence above appear here too, in their place in the artifact's ordering.

| W [mm] | H [mm] | dx [mm] | beta(open) [rad/m] | beta(pec_box) [rad/m] | gap [rad/m] | gap/pec [%] |
|---:|---:|---:|---:|---:|---:|---:|
| 6.4 | 2.4 | 0.1333 | 263.7768964113312 | 263.7768964113439 | -1.2676082405960187e-11 | -4.805607533645636e-12 |
| 6.4 | 2.4 | 0.2 | 263.77689640982356 | 263.776896409285 | 5.385913937061559e-10 | 2.041844456576135e-10 |
| 6.4 | 2.4 | 0.4 | 263.77689640996897 | 263.7768964099342 | 3.4788172342814505e-11 | 1.3188483455636086e-11 |
| 6.4 | 4.0 | 0.1333 | 251.96057397319254 | 218.01622611370834 | 33.944347859484196 | 15.569642895194514 |
| 6.4 | 4.0 | 0.2 | 252.27026584344057 | 218.03932435235683 | 34.23094149108374 | 15.699434766072615 |
| 6.4 | 4.0 | 0.4 | 253.21113527759368 | 218.10538941902993 | 35.10574585856375 | 16.095771843178827 |
| 9.6 | 4.0 | 0.2 | 243.49373402515616 | 223.95570978607049 | 19.538024239085672 | 8.724057206556155 |
| 9.6 | 4.0 | 0.4 | 244.25638794400174 | 224.2375487000533 | 20.018839243948435 | 8.927514307929854 |
| 12.8 | 4.0 | 0.2 | 240.61958970660027 | 227.51645320741522 | 13.103136499185041 | 5.759203923260695 |
| 12.8 | 4.0 | 0.4 | 241.27627003518214 | 227.92185706606355 | 13.354412969118584 | 5.859206809309115 |
| 16.0 | 4.0 | 0.4 | 240.43011698777843 | 230.16981709079346 | 10.260299896984975 | 4.457708672087821 |
| 19.2 | 4.0 | 0.2 | 239.59141453003213 | 230.99007956943822 | 8.601334960593903 | 3.7236815436518538 |
| 19.2 | 4.0 | 0.4 | 240.20354139135597 | 231.49685945581805 | 8.706681935537915 | 3.761036739766059 |
| 25.6 | 4.0 | 0.2 | 239.52092215109454 | 232.1643594047787 | 7.356562746315831 | 3.1686873752614453 |
| 25.6 | 4.0 | 0.4 | 240.1296166244954 | 232.69746116309793 | 7.432155461397485 | 3.1939134291578193 |
| 12.8 | 5.6 | 0.4 | 240.11682607547652 | 232.13294102344543 | 7.983885052031098 | 3.43935893666411 |
| 12.8 | 7.2 | 0.4 | 239.93124067601798 | 233.43297056253138 | 6.498270113486598 | 2.7837841834540074 |
| 6.4 | 8.8 | 0.16 | 252.0737419352566 | 222.16864914375827 | 29.905092791498333 | 13.460536806949614 |
| 6.4 | 8.8 | 0.2 | 252.25964421597675 | 222.1862198636992 | 30.073424352277556 | 13.535233810056353 |
| 6.4 | 8.8 | 0.4 | 253.1992024821885 | 222.28581295463565 | 30.91338952755285 | 13.907045670909143 |
| 9.6 | 8.8 | 0.4 | 243.7698952586891 | 230.43712441420183 | 13.332770844487271 | 5.785860623968789 |
| 12.8 | 8.8 | 0.2 | 239.24991997182033 | 233.38771542961462 | 5.862204542205717 | 2.511787962538949 |
| 12.8 | 8.8 | 0.4 | 239.91118640691542 | 233.8817119311282 | 6.029474475787225 | 2.578001685554081 |
| 16.0 | 8.8 | 0.4 | 238.3322429206857 | 235.38781692972415 | 2.9444259909615482 | 1.250882917122519 |
| 19.2 | 8.8 | 0.4 | 237.659439527759 | 236.09613174346177 | 1.5633077842972227 | 0.6621488343552734 |
| 25.6 | 8.8 | 0.4 | 237.23830208599009 | 236.62896029100094 | 0.6093417949891489 | 0.2575093911750253 |
| 12.8 | 16.0 | 0.4 | 239.92471076965728 | 234.1313252915837 | 5.7933854780735885 | 2.4744170695051557 |
| 16.0 | 16.0 | 0.4 | 238.3227836771243 | 235.66247417179636 | 2.6603095053279446 | 1.1288642855326203 |
| 19.2 | 16.0 | 0.4 | 237.61684075832034 | 236.3531334497827 | 1.2637073085376471 | 0.5346691580063793 |
| 25.6 | 16.0 | 0.4 | 237.13690056255373 | 236.83090593157706 | 0.3059946309766701 | 0.12920384262055526 |

## 6. Mesh sensitivity of the gap (spliced verbatim from `closure_gap.md`, `## Mesh sensitivity of the gap` -> before `## What the mesh sensitivity of the gap means`; heading demoted)

shift = gap(fine) - gap(coarse):

| W [mm] | H [mm] | dx coarse [mm] | dx fine [mm] | gap(coarse) [rad/m] | gap(fine) [rad/m] | shift [rad/m] | shift/gap(coarse) [%] |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 6.4 | 2.4 | 0.4 | 0.2 | 3.4788172342814505e-11 | 5.385913937061559e-10 | 5.038032213633414e-10 | 1448.202614379085 |
| 6.4 | 2.4 | 0.2 | 0.1333 | 5.385913937061559e-10 | -1.2676082405960187e-11 | -5.512674761121161e-10 | -102.35356200527704 |
| 6.4 | 4.0 | 0.4 | 0.2 | 35.10574585856375 | 34.23094149108374 | -0.8748043674800101 | -2.491912210053811 |
| 6.4 | 4.0 | 0.2 | 0.1333 | 34.23094149108374 | 33.944347859484196 | -0.2865936315995441 | -0.8372356094096746 |
| 9.6 | 4.0 | 0.4 | 0.2 | 20.018839243948435 | 19.538024239085672 | -0.4808150048627624 | -2.401812607632132 |
| 12.8 | 4.0 | 0.4 | 0.2 | 13.354412969118584 | 13.103136499185041 | -0.25127646993354347 | -1.8815987682469293 |
| 19.2 | 4.0 | 0.4 | 0.2 | 8.706681935537915 | 8.601334960593903 | -0.10534697494401257 | -1.2099554770000225 |
| 25.6 | 4.0 | 0.4 | 0.2 | 7.432155461397485 | 7.356562746315831 | -0.07559271508165466 | -1.0171035236585428 |
| 6.4 | 8.8 | 0.4 | 0.2 | 30.91338952755285 | 30.073424352277556 | -0.8399651752752959 | -2.717156507624768 |
| 6.4 | 8.8 | 0.2 | 0.16 | 30.073424352277556 | 29.905092791498333 | -0.1683315607792224 | -0.559735262627231 |
| 12.8 | 8.8 | 0.4 | 0.2 | 6.029474475787225 | 5.862204542205717 | -0.1672699335815082 | -2.7742041906507775 |

The hard assertion built into this table - shift == Delta-beta(open) - Delta-beta(pec_box) at the same (W, H) to within 1e-9 rad/m - passed at every box listed, as it must by construction: the gap difference IS the difference of the two mesh corrections.

What it says:

* the gap only PARTIALLY cancels the mesh error. Whatever the two closures share in their refinement correction cancels in `open - pec_box`; whatever they do not share survives as the shift;
* at `H = 4.0 mm` the survival is ordered and monotone: -2.491912210053811% (W = 6.4) -> -2.401812607632132% (9.6) -> -1.8815987682469293% (12.8) -> -1.2099554770000225% (19.2) -> -1.0171035236585428% (25.6). The narrower the box, the less the gap cancels;
* the two `H = 2.4 mm` rows (1448% and -102%) are divide-by-near-zero artefacts: the coarse gap there is already ~1e-10 rad/m, so only the absolute shift (5.038032213633414e-10 and -5.512674761121161e-10 rad/m) carries information;
* 11 boxes have only one spacing, including the largest (W = 25.6, H = 16.0, dx = 0.4 only): their mesh sensitivity is UNMEASURED and must not be inferred from the `H = 4.0` relatives.

## 7. Does the correction depend on height?

Four like-for-like pairs exist (same closure, same W, same 0.4 -> 0.2 step, two heights) - all of them `W = 6.4` and `W = 12.8` at `H = 4.0` vs `H = 8.8`:

| closure | W [mm] | Delta at H = 4.0 [rad/m] | Delta at H = 8.8 [rad/m] | difference [rad/m] |
|---|---:|---:|---:|---:|
| `open` | 6.4 | -0.9408694341531145 | -0.9395582662117477 | 0.0013111679413668 |
| `open` | 12.8 | -0.6566803285818708 | -0.6612664350950865 | -0.0045861065132157 |
| `pec_box` | 6.4 | -0.06606506667310441 | -0.09959309093645174 | -0.03352802426334733 |
| `pec_box` | 12.8 | -0.4054038586483273 | -0.4939965015135783 | -0.0885926428652510 |

For `open` the correction is the same at both heights to 0.7% of its own value at `W = 6.4` and 0.7% at `W = 12.8`: the `open` correction looks height-independent. For `pec_box` the `H = 8.8` correction is 1.5x the `H = 4.0` value at `W = 6.4` and 1.22x at `W = 12.8`: the `pec_box` correction is NOT height-independent. With two widths and two heights this is a measured difference, not a trend - it establishes that the height clause cannot be assumed, and nothing finer.

That is also why the B2 width fit is explicitly scoped to `H = 4.0` and says nothing about height (see section 10).

## 8. Why the box count reads 18 in one place and 19 in another

The result JSON says `n_boxes_with_both_closures = 18`; `closure_gap.md` tabulates 19 distinct (W, H) boxes. The difference is W = 6.4 mm / H = 2.4 mm, and it is a property of the loader, not of the data.

### 8.1 The loader route (confirmed against the code)

* all 12 `H = 2.4 mm` records are `*__eps{1,4.4}_uniform` calibration files - there is no grid record at `H = 2.4 mm`;
* `analyse_convergence_v2.py` line 112 routes any record key containing `uniform` into the dict `uni` instead of `recs`;
* `n_boxes_with_both_closures` (exported as `closure_gap_at_largest_box.n_boxes_with_both_closures`) is computed at line 521 over `recs` only, because `both` is built from `recs`;
* `closure_gap.md`, by contrast, consumes `recs` + `uni` (60 records), so the 6 eps_r = 4.4 uniform records contribute three (W = 6.4, H = 2.4, dx = 0.4/0.2/0.1333) triples that the count cannot see: 27 grid triples + 3 uniform triples = the 30 rows of the gap table, over 19 boxes.

Consequence for reading: 18 is the number of GRID boxes with both closures; 19 is the number of boxes with both closures once the calibration files are admitted. Every H = 2.4 mm gap is between -1.27e-11 and 5.39e-10 rad/m, i.e. the extra box measures no closure difference at all - both closures return the same beta there to ~1e-11 rad/m, which is exactly what the calibration files are for. Neither number is wrong; the disputed box carries no information about the gap.

## 9. What this generation changes against the first-generation README

| quantity | first generation (`README.md`) | this generation | change |
|---|---|---|---|
| median beta_infinity [rad/m] | 236.35693278633033 | 236.35105591932773 | -0.005876867002598374 (-0.0024864373273582527%) |
| gap at the largest box [rad/m] | 1.5633077842972227 | 0.3059946309766701 | NOT a generation change - see below |
| same, as % of beta(pec_box) | 0.6621488343552734 | 0.12920384262055526 | NOT a generation change - see below |
| `open` route A - route C [rad/m] | -0.0038561918364905523 | +0.0029083824279325654 | sign flip |
| `pec_box` route A - route C [rad/m] | +0.574220177564797 | +0.5774576325370901 | +0.0032374549722931 |

The two gap rows above are not a change of this generation. The README's headline `1.5633077842972227` rad/m belongs to a hardcoded W = 19.2 mm / H = 8.8 mm / dx = 0.4 mm box, and the README itself now states that this is not the largest box. The largest box in the artefact is W = 25.6 mm / H = 16.0 mm / dx = 0.4 mm, with gap 0.3059946309766701 rad/m (0.12920384262055526% of beta(pec_box)). Both that value and `n_boxes_with_both_closures = 18` are byte-identical to the previous generation: `closure_gap_at_largest_box`, box count included, does not appear in the artefact diff at all. The apparent 5.1x collapse is therefore a correction of the box selection, not a physical change and not a change of this generation. What moved in this generation is the median estimate and the three route estimates (and the fit in section 10); section 13 covers those.

The route A - route C comparison is the one substantive change: `open` moves from -0.0038561918364905523 to +0.0029083824279325654 rad/m. Both values lie below `ROUTE_SEPARATION` (0.250827919 rad/m) by factors of about 65 and 86, i.e. about two orders of magnitude, so the route agreement is unchanged in any practical sense; route A minus route C is unresolved within the route-separation scale for `open`, and no sign is assigned. For `pec_box` both finite-record differences are positive and the positive sign may be reported as a finite-record route-comparison result only. The cause of the flip is visible in section 13: the route C estimate fell further than route A because both the anchor value it is defined at and the geometric tail ratio it rests on moved - the anchor by -0.03397218342517 rad/m and the W tail ratio by a factor of 6.5. See section 16 and `docs/design/te_ruling_2026_12_14_mode_convergence_round6.md` (Q3).

## 10. The 5-width B2 fit and beta_infinity

The B2 fit is `pct(0.4 -> 0.2) = a + b/W` over every width with a measured pair at `H = 4.0` - the width list is derived from the records at run time, not hard-coded, so the fit consumed W = 6.4, 9.6, 12.8, 19.2, 25.6 mm (five widths; the first generation had four).

| closure | a [%] | b [%-mm] | rms [percentage points] |
|---|---:|---:|---:|
| `open` | -0.20195465665646647 | -1.0578124066331738 | 0.007515189411677101 |
| `pec_box` | -0.30604677642477784 | 1.741673303767928 | 0.005810686529961804 |

Residuals at the consumed widths are all <= 0.0125 percentage points (`open`: -0.0043372173025332805 / -9.154523319893082e-05 / 0.01242678789124202 / 0.0022123182150642906 / -0.010210343570574792; `pec_box`: 0.00361988979276838 / -0.0010651798881045615 / -0.007891122023447633 / -0.0035797426240523067 / 0.00891615474283558), so the 1/W form describes the measured ladder well. Two properties bound what that means:

* the fit is scoped to `H = 4.0` and does not consume height; section 7 shows why that clause cannot be carried over;
* the value quoted for W = 16.0 (`open` -0.26806793207103985%, `pec_box` -0.19719219493928236%) is an EXTRAPOLATION - W = 16.0 has no dx = 0.2 record at `H = 4.0`. The values at the five consumed widths are interpolations, and their residuals are as listed. Note that the fit's width list includes 25.6 mm, so the residual at 25.6 is an interpolation residual, not a held-out prediction; whether the corresponding four-width fit in the first generation also included 25.6 was not established here and is left open.

`beta_infinity` (B6) draws on six route/closure estimates:

* `open`: route A 236.42001930905695, route B 235.95453083624963, route C 236.41711092662902;
* `pec_box`: route A 236.84795322068166, route B 236.28500091202645, route C 236.27049558814457;
* median 236.35105591932773, range 235.95453083624963 .. 236.84795322068166;
* the prior claim 238.0 +- 2.0: the new median is 1.6489440806722655 rad/m away, i.e. INSIDE the +-2.0 band, yet `prior_claim.survives` is false. The flag is stricter than the band; the median is inside the band and the claim is not confirmed by it either way.

Against eight external literature values, all eight land outside the band: nearest `KJ_dispersive_235.582678` (-0.7683779193277473 rad/m, -0.325100269317186%), then `HJ_quasistatic_229.953246` (-6.397809919327727, -2.706909810257608%), `232.80` (-3.551055919327723, -1.5024497798477292%), `237.66` (+1.308944080672262, +0.553813510830701%), `242.99` (+6.638944080672275, +2.8089335394965635%), `245.81` (+9.458944080672268, +4.002073967421086%), `219.15` (-17.20105591932773, -7.277757170333463%), `214.05` (-22.301055919327723, -9.435564327218241%). The generation therefore moves the number by 0.0025% and changes no external agreement.

Whether the `a + b/W` form itself is adequate is a separate and answerable question: the previous generation's fit made a prediction at W = 25.6 mm which the new measurement can now score. Section 11 does that.

## 11. The out-of-sample test of the `a + b/W` form

The previous generation of the artefact consumed four widths (6.4, 9.6, 12.8, 19.2 mm) in the `a + b/W` fit and listed W = 25.6 mm among `extrapolated_widths_mm`, so its quoted value at 25.6 mm was a prediction, not a description. The new generation has the measurement. This section scores that prediction.

The measured mesh-refinement ladder at `H = 4.0 mm`, dx 0.4 -> 0.2 mm (`measured_pct_04_to_02`, in percent of beta), with the successive increments computed from those measured values:

| closure | W [mm] | measured pct(0.4 -> 0.2) [%] | increment from the previous width [percentage points] |
|---|---:|---:|---:|
| `open` | 6.4 | -0.37157506249543315 | - |
| `open` | 9.6 | -0.3122349942472877 | +0.05934006824814545 |
| `open` | 12.8 | -0.27216946303344114 | +0.04006553121384656 |
| `open` | 19.2 | -0.25483673462021333 | +0.01733272841322781 |
| `open` | 25.6 | -0.2534857973611496 | +0.00135093725906373 |
| `pec_box` | 6.4 | -0.03029043291827073 | - |
| `pec_box` | 9.6 | -0.12568765383705657 | -0.09539722091878584 |
| `pec_box` | 12.8 | -0.1778696715913561 | -0.05218201775429953 |
| `pec_box` | 19.2 | -0.21891436781091722 | -0.04104469621956112 |
| `pec_box` | 25.6 | -0.22909650825350758 | -0.01018214044259036 |

The last increment is the one the holdout tests. The artefact's `predicted_pct_04_to_02` holds the CURRENT five-width fit evaluated at each width, so the fit's own increment between W = 19.2 and W = 25.6 mm is `-0.24327545379057483 - (-0.2570490528352776)` for `open` and `-0.23801266299634316 - (-0.21533462518686491)` for `pec_box`, i.e. +0.0137736 and -0.0226780 percentage points. The measured increments are +0.0013509 and -0.0101821. The form therefore overstates the last increment by 10.2x (`open`) and 2.2x (`pec_box`). This is not a sign disagreement: the signs agree and only the magnitude is wrong.

The scored held-out prediction. Each fit uses only the widths listed and is then evaluated at W = 25.6 mm, which that fit never saw:

| closure | fit widths [mm] | predicted pct at W = 25.6 | measured | residual (measured - predicted) |
|---|---:|---:|---:|---:|
| `open` | 6.4, 9.6, 12.8, 19.2 | -0.2348154548320985 | -0.2534857973611496 | -0.018670342529051115 |
| `open` | 6.4, 9.6, 12.8 | -0.22617934083450741 | -0.2534857973611496 | -0.02730645652664221 |
| `pec_box` | 6.4, 9.6, 12.8, 19.2 | -0.24540033406897838 | -0.22909650825350758 | +0.016303825815470796 |
| `pec_box` | 6.4, 9.6, 12.8 | -0.2500580740368608 | -0.22909650825350758 | +0.02096156578335323 |

The in-sample rms of the same sequence of fits, in percentage points:

| closure | k = 3 widths | k = 4 widths | k = 5 widths |
|---|---:|---:|---:|
| `open` | 0.00320812005094655 | 0.004789565420395547 | 0.007515189411677101 |
| `pec_box` | 0.0013836095296971339 | 0.002421412597866212 | 0.005810686529961804 |

The k = 5 values are the ones stored in the artefact. The k = 3 and k = 4 values were recomputed by cumulative-subset refits of the same stored array; the k = 5 refit reproduces the stored `a`, `b` and `rms` to 0.0 absolute deviation, and that agreement is the integrity check on the refits.

What this shows:

* as widths are added, the in-sample rms rises monotonically for BOTH closures - `open` 0.00320812005094655 -> 0.004789565420395547 -> 0.007515189411677101 percentage points, a factor of x1.569 for the step from k = 4 to k = 5, and `pec_box` 0.0013836095296971339 -> 0.002421412597866212 -> 0.005810686529961804, a factor of x2.400 for the same step;
* over the SAME sequence of fits the out-of-sample error at W = 25.6 mm falls for BOTH closures: |residual| 0.02730645652664221 -> 0.018670342529051115 percentage points for `open`, and 0.02096156578335323 -> 0.016303825815470796 for `pec_box`;
* a correct form gains nothing in one direction while losing in the other. Together with the overstated last increment above, this is evidence that `a + b/W` is not the right form for the width dependence, and it is why the form is not promoted here;
* the evidentiary weight is limited and must be said: ONE held-out width per closure. What lifts the observation above noise is that both closures do it, and that the increment test above is independent of the holdout - it uses no held-out point at all.

Producer: `tools/host/mode_convergence/oos_width_form.py`, artefact `tools/host/mode_convergence/out/oos_width_form.md` (63 lines, 5080 bytes), exit 0, `OOS SUMMARY OK`. The script derives the width list from `measured_pct_04_to_02` at run time - no width is hardcoded - and asserts that the derived list equals `fit_widths_mm`. It is POST-HOC: added 2026-12-14, it consumes only the committed artefact, runs no solver, and is not part of the frozen pipeline. Its input was `artifacts/mode_convergence_result_v2.json`, sha256 `77a08b28f0973fed56adef64889efe274ae08c854c12679c13d8d968254ad94f`, built from 72 records on disk of which 70 were used.
## 12. What this generation does not establish

* **the height clause.** Four like-for-like pairs, two widths, two heights. `open` looks height-independent, `pec_box` does not; nothing between the two heights is measured.
* **the mesh sensitivity of the largest box.** W = 25.6 / H = 16.0 exists at dx = 0.4 only, so its gap (0.3059946309766701 rad/m) has no measured mesh error and 11 boxes share that defect.
* **the residue at five of the twelve width/closure combinations.** `open` and `pec_box` at W = 6.4 and 9.6 mm have no dx = 0.4 record at H = 16.0, and `open` at W = 12.8 mm has all three primary models refused; the remaining seven combinations are the rows of section 4.1.
* **any convergence criterion for the residue.** None exists in the code, and none is invented here: the brackets are reported as quantities.
* **the `pec_box` W = 25.6 anomaly** (the geometric prediction 235.07186184557256 rad/m vs the measured 232.69746116309793 rad/m, a shortfall of -2.3744006824746293 rad/m) is carried in the result JSON as `B5_anomaly_pec_W25.6`; this record reports it and does not explain it.
* **any functional form for the width dependence.** Section 11 shows the form in use, `a + b/W`, is not adequate: it overstates the last measured increment by 10.2x in one closure and 2.2x in the other, and its fit and its predictions move in opposite directions as widths are added. No replacement form is proposed here, and none should be read out of this record.

## 13. What the regeneration changed in the artefact, and what it left alone

The comparison below is `git diff d555fc8 -- artifacts/mode_convergence_result_v2.json`, i.e. the committed generation against the working tree, not against the README. The diff contains exactly five hunks, and they cover `meta`, `B2_mesh_vs_W` for both closures, the per-record closure-gap list (one record added), `B6_beta_infinity` (both closures, the six estimates, the median, the range and `prior_claim`) and `comparisons`. Nothing else in the artefact changed: `B3_additivity`, `B5_anomaly` and `closure_gap_at_largest_box` (including `n_boxes_with_both_closures = 18`) are byte-identical.

| quantity | committed generation | this generation | change |
|---|---|---|---|
| `meta.n_grid_records` | 56 | 58 | +2 |
| new `meta` count keys | absent | `n_records_on_disk` 72, `n_records_ok` 70, `n_records_skipped_budget` 2, `n_records_error` 0, `n_records_used` 70, `n_records_newly_added` 2 | added under the record-count rule |
| `meta.build_note` | absent | `Campaign is closed at these 72 records on disk (70 of them used); the previous generation saw 70 files.` | added |
| `B2` fit widths (both closures) | 6.4, 9.6, 12.8, 19.2 | 6.4, 9.6, 12.8, 19.2, 25.6 | the fifth width joined the fit by itself |
| `B2` extrapolated widths (both closures) | 16.0, 25.6 | 16.0 | W = 25.6 became an interpolation point |
| `open` `a` / `b` / `rms` | -0.18955638232076844 / -1.1586322562900502 / 0.004789565420395547 | -0.20195465665646647 / -1.0578124066331738 / 0.007515189411677101 | rms x1.569 |
| `pec_box` `a` / `b` / `rms` | -0.31687353575536387 / 1.8297139631714687 / 0.002421412597866212 | -0.30604677642477784 / 1.741673303767928 / 0.005810686529961804 | rms x2.400 |
| `open` `route_a_per_axis.tail_ratio_W` | 0.0032903598160066677 | 0.02144620596169133 | x6.518 |
| `open` `route_c_fitfree.remaining_W_tail_at_H8.8` | -0.002316300194736504 | -0.01569439148329774 | x6.776 |
| `pec_box` `tail_ratio_W` | 0.4395911401322638 | 0.44024862144515975 | +0.15 % |
| `pec_box` `remaining_W_tail_at_H8.8` | 0.9351429821205126 | 0.9405804808088483 | +0.58 % |
| `open` route A / B / C | 236.46060457006786 / 235.99018998619138 / 236.46446076190435 | 236.42001930905695 / 235.95453083624963 / 236.41711092662902 | -0.04058526101091 / -0.03565914994175 / -0.04734983527533 |
| `pec_box` route A / B / C | 236.8097874360266 / 236.25326100259284 / 236.2355672584618 | 236.84795322068166 / 236.28500091202645 / 236.27049558814457 | +0.03816578465506 / +0.03173990943361 / +0.03492832968277 |
| route C anchor value, `anchor_box_19.2_8.8` | 236.4716090346247 / 235.04986732769348 | 236.43763685119953 / 235.07933830272083 | -0.03397218342517 / +0.02947097502735 |
| median | 236.35693278633033 | 236.35105591932773 | -0.005876867002598374 (-0.0024864373273582527 %) |
| `open` route A - route C | -0.0038561918364905523 | +0.0029083824279325654 | sign flip |
| `pec_box` route A - route C | +0.574220177564797 | +0.5774576325370901 | +0.0032374549722931 |
| `closure_gap_at_largest_box` / `n_boxes_with_both_closures` | 0.3059946309766701 / 18 | 0.3059946309766701 / 18 | unchanged |

* the mesh-correction percentages moved at every consumed width, not only at W = 25.6 (`open` at 12.8 mm: -0.5601490546868572 -> -0.5691925018493663; `pec_box` at 12.8 mm: -0.34785426476518577 -> -0.33995709913581695), so what changed is a re-fit of the whole ladder, not a local addition;
* the route C estimate moved furthest because the geometric tail ratio it rests on moved by a factor of 6.5 in one closure. A quantity whose extrapolation weight changes by 6.5x when one width is added is not converged, and the same applies to `remaining_W_tail_at_H8.8`. In the `pec_box` closure the same two quantities moved by less than 1 %;
* the route C anchor is not fixed either: `anchor_box_19.2_8.8` moved by -0.03397218342517 rad/m (`open`) and +0.02947097502735 rad/m (`pec_box`), because it is a mesh-corrected value at that box and the mesh-correction ladder was refitted on this record set; of route C's -0.04734983527533 rad/m move under `open`, -0.03397218342517 is the anchor itself and the tail terms account for the remainder (-0.01337765185016), while under `pec_box` the split is +0.02947097502735 anchor and +0.00545735465542 tail.
* route B is the most stable of the three routes (`open` -0.03565914994175, `pec_box` +0.03173990943361, and its fitted rms `0.2600599406536359 -> 0.2582383766420963` and `0.38480287572295563 -> 0.38469442616579846` barely moved);
* the six-estimator median moved by 0.0025 %, which is the smallest move in the table and the reason no external comparison changes;
* the tail ratios are quoted nowhere in `README.md` (zero hits for `0.0032903`), so nothing outside this record needs correcting for them.

## 14. Anchor disagreements reported by `analyse_interaction.py`

The analysis prints an integrity line and a disagreement block. The block below is copied verbatim from the run log `out/run_interaction_2026_12_14.log` (lines 124-127):

```
DISAGREEMENTS WITH QUOTED ANCHORS (measured values stand)
  cumulative interaction at W25.6 (open): quoted -2.87938174272283  measured -2.87938174310014  delta -3.773102e-10
  cumulative interaction at W25.6 (pec_box): quoted -0.48864534210471  measured -0.2489244077027024  delta +2.397209e-01
  sub-rectangle [12.8,19.2] (pec_box): quoted -1.36058260142093  measured -1.360582577420928  delta +2.400000e-08
```

The integrity checks on the same run passed: `integrity checks: grid 24/24 match quoted table, csv 24/24 match json` and `integrity OK; 3 anchor disagreement(s)`. The run's exit code was 0, and it left `artifacts/interaction_term.json` byte-identical (sha256 `11e6eb65234054ac2dfe7c001ea381a1b54f8b1c6b14211cd48322afafbd68be`, before and after).

Entry (i) and entry (iii) are at numerical-noise level (3.8e-10 and 2.4e-08 rad/m) and are not substantive. Entry (ii) is substantive: the quoted `pec_box` cumulative at W = 25.6 mm differs from the measured value by 0.2397 rad/m, and because the two OVERLAPPING quoted sub-rectangles agree with the measurement to 2.4e-08 rad/m, the quoted cumulative is the inconsistent quantity, not the measurement. The segment it omits is [19.2, 25.6] mm, whose measured increment is -0.66777315974070 rad/m.

The disagreement is RECORDED and NOT REPAIRED. The quantity is a dx = 0.4 mm quantity, so it is unaffected by the records this generation adds, and repairing a quoted anchor would change an anchor other work depends on. It is escalated to the theory review in round 6.

Caution: the log under `out/` is gitignored and regenerated, so this section - not the log - is the durable record of the observation.

## 15. Reproduction

```
python3 tools/host/mode_convergence/analyse_convergence_v2.py   # writes artifacts/mode_convergence_result_v2.json
python3 tools/host/mode_convergence/analyse_second_width.py     # writes out/mesh_vs_width.md, out/dh_vs_width.md, out/closure_gap.md
python3 tools/host/mode_convergence/analyse_interaction.py      # writes artifacts/interaction_term.json
python3 tools/host/mode_convergence/oos_width_form.py           # writes out/oos_width_form.md (post-hoc, section 11)
```

* inputs: `tools/host/mode_convergence/out/cases/*.json` (72 files, 70 ok) and the imported node basis;
* no solver is run; the JSON `meta.note` records "read-only re-analysis; no solver was run";
* the three artefacts' sha256 values are in section 1, so a re-run can be diffed against this record;
* spliced blocks in sections 3.2, 4.1-4.3 and 6 are byte-identical to the artefact text apart from ONE documented change: their `##` headings are demoted to `###` so that they nest under this document's sections.
* the three `out/*.md` artefacts are produced by `analyse_second_width.py`; `analyse_convergence_v2.py` produces the result JSON and does NOT write them;
* all three analyses were re-run on the 2026-12-14 record set and reproduced the three `out/*.md` files byte for byte (sha256 as in section 1) seven hours after the stage-3 run, so the artefacts are deterministic for a fixed input set;
* `oos_width_form.py` is post-hoc (added 2026-12-14) and consumes only the result JSON.

## 16. TE ruling of 2026-12-14 (round 6): dispositions, corrections to this record, and the open `T_id` item

The round-6 ruling is filed verbatim as `docs/design/te_ruling_2026_12_14_mode_convergence_round6.md` (it answers Q1-Q7 of `docs/design/te_query_round6_second_width_mesh_form_2026_12_14.md`). It is binding: where this record and the ruling differ, the ruling governs, and this record is brought into line below. The eight final restrictions and the closing limit of the ruling are part of the filed text and apply as written there.

### 16.1 Dispositions

- **Q1 - width form.** `a + b/W` is REJECTED as a predictive or extrapolation model. It is kept only as a historical post-hoc diagnostic of the measured ladder, and no new functional form is to be fitted. The measured ladder is ACCEPTED without a form: the `open` closure may be described as "appearing close to a plateau" but not as having reached an asymptote, and `pec_box` must not be described as saturated. The rms-up / holdout-down pattern is a diagnostic observation only, not a formal falsification (one held-out width per closure).
- **Q2 - route C.** Route C keeps its existing slot, no sixth quantity is added, and the anchor at W = 19.2 mm, H = 8.8 mm remains definitional. Required wording, for both closures: "Route C: definitional finite-grid anchor plus a width tail that is not demonstrated to have converged." The route-C infinite-width value is not published, for `pec_box` either.
- **Q3 - route A minus route C sign.** Adjudicated per closure. `open`: the sign is suppressed - both route differences lie below the route-separation scale of 0.250827919 rad/m (by factors of about 65 and 86); required wording: "Route A minus route C is unresolved within the route-separation scale for `open`; no sign is assigned." `pec_box`: both differences are positive, at about 2.29-2.30 times that scale, and the sign may be reported as a finite-record route-comparison result only.
- **Q4 - height independence.** The four like-for-like classifications are ACCEPTED, as closure- and width-specific statements. The confounded dx + height comparison stays excluded.
- **Q5 - reporting and the identity floor `T_id`.** The reporting principle is ACCEPTED: an absolute identity floor `T_id` is to be defined and frozen from documented evidence of (i) numerical repeatability, (ii) numerical convergence and (iii) calibration-control resolution, with its inputs and its formation stated; it may not be tuned. Rule: |delta-β_closure| <= T_id means no closure difference is resolved above T_id. The raw absolute gap, with units, is always reported; the relative percentage is suppressed in outward-facing text under the floor (it may remain in the diagnostic record). The closures are never described as identical. **The floor itself is NOT YET ASSESSABLE and no number may be invented for it** - see 16.3.
- **Q6 - erratum.** The anchor correction is ACCEPTED as a dated, versioned erratum, issued as `docs/design/erratum_2026_12_14_pec_cumulative_interaction_anchor.md` (v1): the quoted value is preserved in the record, the corrected value is −0.2489244077027024 rad/m, a consumer review found nothing to recompute and no verdict change; the original artefact is not edited. See 16.2.
- **Q7 - width-independence verdicts.** The four verdicts stand unchanged as measured-grid verdicts. Record-count convention, to be used wherever these are described: 72 records on disk, 70 used, 2 skipped_budget - never "a 72-record evaluated set".

### 16.2 Corrections to this record

The "three orders of magnitude" phrasing is arithmetically inaccurate and is corrected: the two `open` route differences lie below the route-separation scale by factors of about 65 and 86, i.e. about two orders of magnitude. For `open` the route comparison is unresolved within that scale and no sign is assigned. The superseded `pec_box` cumulative interaction value at W = 25.6 mm (−0.48864534210471 rad/m) must not be quoted; the corrected value is −0.2489244077027024 rad/m, per the erratum.

### 16.3 The open item: the basis for `T_id`

No floor is frozen, and no number may be invented. The three inputs stand as follows. (i) Numerical repeatability of β is not measured: the recorded case set contains no repeat solve (the records are distinct by `spec_hash`), and the only repeatability figure in the repository is for a different observable at fixed mesh and is not transferable. (ii) Numerical convergence is documented only at the uniform-fill control box: absolute delta-β 1.454e-10 rad/m for dx 0.4 -> 0.2 and 1.508e-9 rad/m for 0.2 -> 0.1333. (iii) Calibration-control resolution: the calibration control set's maximum absolute relative deviation is 4.148e-11, i.e. of order 1e-8 rad/m at these wavenumbers. The TE closing note: "the next useful evidence item is the calibration/repeatability basis for setting `T_id`; until that is supplied, Q5's numeric floor remains open."

### 16.4 What is unchanged

Nothing is published. No solver-physics change is authorised. No further acquisition is authorised or required by the ruling. Every finite-grid finding of this record keeps its finite-grid status; the four width-independence verdicts stand as measured-grid verdicts; no route is selected and the two routes are not averaged.

## 17. TE ruling of 2026-12-15 (round 7): dispositions, corrections to this record, and the still-open T_id item

The round-7 ruling is filed verbatim as `docs/design/te_ruling_2026_12_15_repeatability_round7.md` (it answers Q1-Q6 of `docs/design/te_query_round7_repeatability_measured_2026_12_14.md`). It is BINDING: where this record and the ruling differ, the ruling governs, and this record is brought into line below. The ruling's eight numbered final restrictions and its closing limit are part of the filed text, apply as written there, and are not reproduced in full here; the filed ruling is the authority.

### 17.1 Dispositions

- **Q1 - the repeatability observation.** Both observations are reported, and they are not interchangeable. The repeat-to-repeat spread is zero, r1, r2 and r3 being bit-identical across the 30-case selection: the ruling requires it to be reported "as a determinism observation, not as zero numerical uncertainty". The non-zero observation is the inter-session offset. The required term is "Largest observed same-spec, inter-session beta difference in the selected 30-case repeatability study."; the value is 4.717719548352761e-10 rad/m (1.935317e-12 relative), at `open__W9.6mm_H8.8mm_dx0.4mm`, and 5 of the 30 baseline records differ from the 14 December repeat-generation records. It is NOT a bound, NOT a standard deviation and NOT a solver accuracy bound: "Do not call this a guaranteed upper bound on all future runs, a solver accuracy bound, or a statistical standard deviation. It is an empirical maximum over the sampled records." The zero spread licenses only bit-identical repeated executions in the selected cases and the recorded environment; it is not a zero contribution to a floor for distinct meshes or boxes.
- **Q2 - the thread arm.** The thread experiment (3 cases, 1 versus 4 threads) is ACCEPTED as a limited diagnostic footnote only and REJECTED as a general floor input; its 3.821014615823515e-10 rad/m is the session offset reappearing, not a thread effect. No further thread experiment is authorised.
- **Q3 - the formation of T_id.** NOT YET ASSESSABLE: no numerical `T_id` is frozen. Quadrature is rejected (no evidenced variance model and no independence); the maximum of the summaries is not accepted as a bound; the linear sum is not accepted as a frozen value yet, because it would combine unlike configurations and may double-count. The construction the ruling sets out for the future runs in this order: define the target first, the resolution of the PAIRED difference `Delta beta_closure = beta_pec_box - beta_open` ("For a future defensible construction, define the target first: the resolution of the paired difference"), then obtain configuration-matched contributions for that paired quantity; if established absolute upper bounds exist, the conservative worst case is the linear sum of their absolute magnitudes; a contribution measured directly on the paired difference must not be double-counted by separately adding its two constituent beta errors; quadrature would require a separately evidenced stochastic model together with covariance. The rule `|delta-beta_closure| <= T_id` holds only once `T_id` is evidenced for that paired quantity, and `T_id` must not be populated with an arbitrary combination of the three summaries.
- **Q4 - the sensitivity and basis question.** The floor is not settled, and the ruling fixes the basis rather than a number. (a) No universal floor for all boxes and betas follows from the current evidence: the measurements are the uniform-fill control box, and the 30-case selection lacks W = 25.6 mm and dx = 0.1333 mm records. The future object is a configuration-specific or comparison-specific `T_id`, unless a campaign-wide worst-case envelope is separately established. (b) A floor must cover the measured error at the box where it is applied, if it is presented as the resolution threshold for that comparison, but the measured mesh steps are NOT certified error bounds; and the floor must NOT be inflated with the six closure gaps, because that would derive the threshold from the outcomes it classifies. A control discrepancy above an independently established threshold is a control result to investigate, not a reason to raise the threshold retrospectively. (c) The closure gap is REJECTED as a substitute for input (iii): the calibration rows compare against a calibration reference while the closure gap compares two closure outputs. The six closure gaps remain a SEPARATE internal-consistency record. (d) One number for the control box is NOT YET ASSESSABLE, because the gap varies across the six rows; a single control-box envelope would need a predeclared aggregation rule over matched per-row evidence. (e) The RELATIVE calibration measure is the primary stored quantity (max |rel_dev| 4.1484050521469134e-11, worst row `open__W6.4mm_H2.4mm_dx0.1333mm__eps1_uniform`); its absolute equivalent 5.216648446548788e-09 rad/m is a conversion at that worst row only and not a grid-wide absolute floor - always use the calibration row's own beta and keep the row association. (f) NO resolved/unresolved classification against `T_id` is authorised: "**Ruling: no resolved/unresolved classification against \(T_{\mathrm{id}}\) is presently authorised.**" Raw absolute gaps are retained with units and sign convention, and the closures are never described as identical: "Retain every raw absolute gap with units and its sign convention. Do not label the closures identical. Do not say that a gap is unresolved above \(T_{\mathrm{id}}\) until the floor has been independently established." The 6.575405109288113e-09 rad/m gap must stay visible: "In particular, the \(6.575405109288113\times10^{-9}\ \mathrm{rad/m}\) gap must remain visible. It is not to be absorbed into the floor by definition."
- **Q5 - the baseline records.** The baseline records STAND and no forced re-solve is required. A same-session re-solve is not required, and it would neither attribute the historical offset nor invalidate the records. The ruling requires this accompanying wording, reproduced here exactly as filed:

  > Five of the 30 selected baseline records differ from the 14 December repeat-generation records. The largest observed absolute beta difference is \(4.717720\times10^{-10}\ \mathrm{rad/m}\). The three repeat phases are bit-identical to one another, and reproduce the same five-case difference from the baseline. The difference is correlated with the producing session; its cause has not been attributed. This is an observed inter-session reproducibility difference, not an accuracy bound.

  Any derived conclusion whose margin is comparable to the affected records' session differences needs a sensitivity check before it is treated as robust; results that are demonstrably insensitive are not reopened; the baseline and repeat records are both preserved; and baseline values are never overwritten with repeat values.
- **Q6 - the derived-quantity sensitivity study.** A restricted, READ-ONLY baseline-versus-repeat DERIVED-QUANTITY SENSITIVITY STUDY is ACCEPTED. The "3x sample" proposal is REJECTED: r1, r2 and r3 are bit-identical, so any deterministic derived quantity computed from them is identical, and a zero repeat-to-repeat spread carries no extra information ("Do not treat the three bit-identical repeat generations as a 3x statistical sample."). Method: compute the derived quantity from the committed baseline records; compute it once from a canonical repeat generation (for example r1); report the change as a baseline-to-repeat-generation sensitivity; and record that r2 and r3 carry the same inputs. Conditions: preserve the input hashes and the exact calculation version, and do not modify the baseline, the prior verdicts or the frozen acceptance criteria. Scope limits: the selection has NO W = 25.6 mm and NO dx = 0.1333 mm records, so there is no complete W = 25.6 mm quantity and no dx = 0.1333 mm quantity; the study must NOT claim to revalidate the 72-record width-independence verdicts or the route C tail, and a partial width-ladder sensitivity may be reported as PARTIAL, limited to the widths and meshes actually covered.
- **No run.** NO solver run is authorised or required by this ruling. The eight numbered final restrictions of the filed ruling apply as written there.

### 17.2 Corrections to this record

Three items of 16.3 are corrected or confirmed; the text of 16.3 itself is left unedited, because this is an appended record and earlier sections are not rewritten.

(i) 16.3's item (i) - that numerical repeatability is not measured - is SUPERSEDED. The 2026-12-14 repeatability study measured it: the repeat-to-repeat spread is zero across r1, r2 and r3, and the non-zero quantity is the five-case inter-session offset, at most 4.717719548352761e-10 rad/m (at `open__W9.6mm_H8.8mm_dx0.4mm`), recorded as `docs/design/repeatability_result_2026_12_14.md`. (ii) 16.3's item (ii) quoted only the `open`, eps_r = 4.4 ladder (1.454054654459469e-10 and 1.507657998445211e-09 rad/m, rounded in 16.3 as 1.454e-10 and 1.508e-9). The full eight-step control-box record is `docs/design/control_box_mesh_refinement_2026_12_14.md`, where three other ladder steps are larger, and the largest step is 5.657000201608753e-09 rad/m (open, eps 1, dx 0.2 -> 0.1333), which is 3.7521773555027713x the largest value quoted in 16.3. (iii) 16.3's item (iii) STANDS: the relative calibration measure is primary, and any absolute equivalent is a row-specific conversion, not a grid-wide floor.

### 17.3 The open item: the basis for T_id (a target defined, no number frozen)

No numerical `T_id` is frozen, and no number may be invented. What the round-7 ruling changes is that the target quantity is now DEFINED: the paired closure difference `Delta beta_closure = beta_pec_box - beta_open`. What is missing is a configuration-matched basis for the resolution of that paired difference - the evidence, not the definition. Until that evidence is supplied, the floor stays open and the rule `|delta-beta_closure| <= T_id` cannot be applied to any gap in this record.

### 17.4 What is unchanged

Nothing is published; publication remains BLOCKED. No solver-physics change is authorised. No further acquisition is authorised or required by this ruling. The four width-independence verdicts stand as measured-grid verdicts; the record-count convention remains 72 records on disk, 70 used, 2 skipped_budget; no route is selected and the routes are not averaged.

## 18. TE ruling of 2026-12-15 (round 8) - the paired closure difference as the measurement object

Ruling filed verbatim at `docs/design/te_ruling_2026_12_15_repeatability_round8.md` (round 8, answering `docs/design/te_query_round8_paired_resolution_basis_2026_12_15.md`). It is binding; this section records it and does not weaken it.

### 18.1 Dispositions on Q1-Q6

- Q1 configuration match: exact agreement in every specification field except `spec.closure`; same-session production is an additional evidence-quality requirement (a cross-session pair is historical or sensitivity evidence only).
- Q2 common-mode cancellation: NOT assumed; the paired closure difference `Delta beta_closure(c) = beta_pec_box(c) - beta_open(c)` is the observable and is to be measured directly.
- Q3 paired resolution basis: the paired mesh steps `M_{s,1}(c) = Delta beta_{s,c}(0.2) - Delta beta_{s,c}(0.4)` and `M_{s,2}(c) = Delta beta_{s,c}(0.1333) - Delta beta_{s,c}(0.2)` are ACCEPTED as finite-grid resolution diagnostics, not continuum error bounds; a paired dx-ladder extrapolation is NOT authorised as a governing model; the paired box-boundary perturbation is DEFERRED; any threshold-aggregation rule must be frozen before acquisition, labelled empirical, and not chosen post hoc.
- Q4 control coverage: no transfer from the six uniform-fill control combinations (eps_r 1.0 and 4.4, each at dx 0.4, 0.2 and 0.1333 mm) to physical boxes; a basis for all eleven physical rows must cover all eleven.
- Q5 acquisition design: dx 0.4, 0.2 and 0.1333 mm are required, so the 0.2 -> 0.1333 step is required; W = 25.6 mm is not required unless a conclusion covers it; two independently launched, fully recorded NEW session blocks are required, one solve per closure per dx per session, no three nominal repeats; two sessions are a limited empirical comparison, not a statistical guarantee.
- Q6 prospective design: the two admissible scopes are Scope A (all eleven physical closure-gap configurations) and Scope B (the three that moved: H4.0/W12.8, H8.8/W6.4, H8.8/W9.6 at dx 0.4 mm), with the six control combinations as a required control arm in both blocks. The acquisition is ACCEPTED IN PRINCIPLE and NOT AUTHORISED: no solver run until a scope-specific preregistration is committed, hashed and reviewed.

### 18.2 The anomalous fine-mesh control gap is an open control result

`control_gap__eps1__dx0.1333mm` reads `6.575405109288113e-09` rad/m and remains visible; the Q6.2 checklist (spec match apart from closure; same recorded session and environment; mode-selection and candidate fields agree; reproduction in a second session; paired mesh sequence changes / persists / reverses) is the prescribed route. If it persists it is retained as a resolved control discrepancy and is not erased by raising a threshold.

### 18.3 What the closure-gap rows of section 5 now mean, and what they do not

The eleven closure-gap rows (baselines from `-1.5633077842972227` to `-35.10574585856375` rad/m) are a pair of measured betas per configuration; they are not an error bound and no threshold may be read off them. The sign convention of the sensitivity study applies wherever `Delta beta_closure` is quoted here: gap := `beta(pec_box) - beta(open)`; older scripts in this repository use the negative of that. Of the eleven rows eight are unchanged between generations and three move (`+7.807443580531981e-11`, `+1.0155076779483352e-10`, `-1.9554136088117957e-10` rad/m).

The two `skipped_budget` records -- `open__W6.4mm_H8.8mm_dx0.1333mm` and `pec_box__W6.4mm_H8.8mm_dx0.1333mm`, status `skipped_budget`, result null, predicted n_dof 12755 and 12396, predicted memory 14.546 and 13.738 GB against the runner's default `--max-gb 12.0` -- belong to one of the three Scope-B configurations. That dx 0.1333 mm pair is required by any Scope A or Scope B acquisition and cannot be produced under the default gate.

### 18.4 What is unchanged

The four width-independence verdicts stand as measured-grid verdicts; no numerical `T_id` is frozen; no resolved/unresolved classification is authorised; no universal floor; the record-count convention remains 72 records on disk, 70 used, 2 skipped_budget; no solver-physics change; publication blocked. Section 17 stands in full.
