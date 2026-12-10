# P1 - dated TE adjudication of questions Q1 to Q6

**Provenance.** P1 (the 2 beta spatial residual test) is CLOSED as a record and this document does not reopen it. It relays a TE adjudication of the six questions that were parked at the close of P1, received by the operator on 2026-12-10. It interprets preserved results only: it does not amend the frozen pre-registration, it does not authorise another P1 run, and it does not alter the frozen constant. The results it interprets are the byte-preserved `evidence/p1_spatial_2beta_v2/VERDICT.md` together with the receipts at commits 7a8d0b9 (the amendment) and 6bc9f08 (the evidence run) on branch `sparams/one-port-contract`. The verbatim source extract relied on here is `docs/analysis/p1_te_evidence_pack.md` at commit a04aecd, sections 1 to 12. The Q4 post-ruling note cites a later commit, 04038f7, and is explicitly not part of any ruling.

| record | path | sha256 | note |
|---|---|---|---|
| verdict | `evidence/p1_spatial_2beta_v2/VERDICT.md` | 2af85b624b3a83c2581a28aa5a66224d0445b10630fc0866c40e3e1f867704b4 | 14843 bytes, 266 lines; byte-preserved, never edited by this document |
| receipt | `evidence/p1_spatial_2beta_v2/primary.json` | 2bd24096d2904b6bc7807e98171fac673218739e712de1b3bc30f29f58d465b5 | 9670 bytes; outcome B_DETECTED_BUT_INSUFFICIENT, check_version v2.1 |
| pre-registration | `docs/analysis/p1_spatial_2beta_prereg.md` | 68465326a670c1a2604eb1e0fccffd4e7a81569aa9ce40b43352d55999556620 | 46817 bytes; frozen, append-only proven, not rewritten here |
| estimator | `tools/host/c9/spatial_2beta.py` | 58e398b884ecbe04bba23f043cc3f2a28d8cb4a1c2a092459ab12b70581d716a | 71294 bytes; v2.1, frozen, not modified here |
| evidence pack | `docs/analysis/p1_te_evidence_pack.md` | 3fb88dbe39235172431e6265db1a1607b923c1cecf1822e5acce18c870f39036 | 34332 bytes; extraction only, the verbatim source for the rulings |
| input (Q1, Q6) | `docs/analysis/c6_estimator_benchmark.md` | 3015c86aa2026fc6920dc4fbc05a0074cfaec990daa133c4ab2f78db1166a4b8 | 19486 bytes; source of the 129.806783904 / 129.625592238 pair |
| input (Q4 note) | `artifacts/q4_sigma_gneg/diag_q4.json` | 08277a5abd726ea6a2bfecf30e916981adb7644b312e784ed1a48db66d9a1524 | 8273 bytes; offline re-derivation, cited in the post-ruling note only |
| input (Q1) | `docs/Q3_WINDOWED_REFIT.md` | 0e48a7f151e9d1b7d836623e57efa5412f1baddb10889db0b2d4e8c82c90da47 | 20833 bytes; the historical +1426 ppm claim at line 74 is unedited, a dated correction is appended below it |

## Rulings

### Q1. `T_RELEVANCE` provenance and the recorded mismatch

**RULING:** ACCEPT THE FROZEN THRESHOLD. REQUIRE A DATED LEDGER CORRECTION. `T_RELEVANCE` stays at 1426 ppm as frozen. The ledger that the constant came from is corrected in the ledger, by a dated and append-only note, not by editing the bar here.

Reason: `T_RELEVANCE = 1426e-6` is a constant in code (`tools/host/c9/spatial_2beta.py:111-114`) whose comment asserts the whole-record-versus-far-window discrepancy to be 1426 ppm, while prereg section 12 (:206-215) records that the arithmetic from the two committed betas does not reproduce it: 1397.807816 ppm of `beta_far` and 1395.856677 ppm of `beta_whole`. The frozen text chose the larger figure and required the run to print the recomputed arithmetic; the receipt does (`primary.json` `ppm_vs_far` 1397.807809832566). A search over the twelve candidate (beta_whole, beta_far) pairs under both denominator conventions finds no pair that reproduces 1426 ppm to within 0.05 ppm; the closest is 1426.475735 ppm, and the pair archived in `docs/analysis/c6_estimator_benchmark.md` (129.806783904, 129.625592238) gives 1397.807816 ppm of `beta_far` and 1395.856677 ppm of `beta_whole`. 1426 ppm is therefore reproducible from none of the twelve pairs; it is historical.

Consequence: no bar edit and no re-run. The source ledger - the code comment at `tools/host/c9/spatial_2beta.py:111-114` and prereg section 12 (:206-215) - receives a dated, append-only correction recording the exact recomputed values 1397.807816 ppm of `beta_far` and 1395.856677 ppm of `beta_whole`, together with the receipt's own 1397.807809832566 ppm. The correction identifies 1426 ppm explicitly as historical and as not an exact reproduction of any arithmetic in the ledger. The correction also records the direction of the choice, and the direction is not neutral: a larger bar is conservative against attributing the discrepancy to reflection, which is the safe direction for a B_DETECTED_BUT_INSUFFICIENT outcome, but a conservative choice is not the same as an arbitrary or a costless one, and it may not be described as neutral. No P1 outcome changes: the detected amplitude is 342.174375 in the 1e-6 units of the threshold, 4.17x below 1426 ppm and 4.09x below 1397.8 ppm, so B_DETECTED_BUT_INSUFFICIENT stands under either figure. The archived statement in `docs/Q3_WINDOWED_REFIT.md` line 74 is read as historical and carries a dated append-only correction; the frozen threshold itself is not altered by that correction.

### Q2. F-1 and F-2 and whether they feed `T_RELEVANCE`

**RULING:** NO. ACCEPT THE EXISTING THRESHOLD PROVENANCE AS INDEPENDENT OF F1/F2. F-1 and F-2 are corrections to the commissioning brief and carry no arithmetic; neither feeds the `T_RELEVANCE` derivation, and the earlier characterisation of them as ledger errors is withdrawn.

Reason: both items are recorded in prereg "Front matter B" (:20-41) and verified against the files on disk (evidence pack section 5). F-1: the brief said 406 stations for the medium capture, the file says 811 (:24). F-2: `variant_box` is a JSON string, not a mapping, with the medium `stations` [36,120,240,400] identical to `station_cells`, and the key absent in the coarse file (:25). F-3 (:26) is the item that carries arithmetic (149 x cell -> span) and it is also a brief correction.

Consequence: nothing downstream of F-1 or F-2 changes; the `T_RELEVANCE` provenance stands independent of them; the withdrawal is on the record and no earlier wording to the contrary may be reused.

### Q3. The section 13 gap: `(A_HOLDS, B_DETECTED_BUT_INSUFFICIENT)` reported together

**RULING:** BOTH FINDINGS MAY BE REPORTED TOGETHER. THEY ARE NOT MUTUALLY EXCLUSIVE. The two tests ask different questions and both can hold simultaneously. The licensed description, to be used verbatim, is:

> "The residual exhibits strong near-port spatial concentration. A statistically detectable positive 2 beta component is also present, but its estimated amplitude is insufficient to account for the full whole-record versus far-window propagation-constant discrepancy under the frozen relevance threshold. The analysis does not establish a causal decomposition of the discrepancy or identify the physical origin of either contribution."

Status of the licensed text: it is a dated TE interpretation of an unanticipated outcome pair received on 2026-12-10. It is NOT retroactively pre-registered, and it does not supply the missing pre-registered interpretation.

Reason: prereg section 13 pre-committed an interpretation for (a) holds with B_HOLDS_AT_RECORD_SENSITIVITY, and separately for B_FAILS_REFLECTION_REOPENED, and nothing for the pair actually obtained. The obtained pair is (A_HOLDS, B_DETECTED_BUT_INSUFFICIENT): Q = 149.90377550549468 against Q_HOLD 10.0, with bin means 2.534850e-02, 4.826510e-03, 6.731536e-04 and 1.690985e-04 (four decades), alongside Gamma+ = 3.421743753572897e-04 at the 1000-draw null floor p = 0.000999000999000999.

Consequence: the licensed blockquote above is the only description licensed for the pair, and it must be used verbatim. It states two findings without asserting that they are independent physical mechanisms, and without asserting that either one accounts for the whole of the estimator discrepancy as a causal decomposition. The missing pre-registered interpretation remains recorded as a governance gap and is not to be presented as having been anticipated; the dating of the licensed text is what keeps that distinction honest.

### Q4. The minus 2 beta companion at 57 % of the detected amplitude

**RULING:** NOT YET ASSESSABLE AS A PHYSICAL CONTRIBUTION. THE RECEIPT DOES NOT SUPPORT A SIGNIFICANCE CLAIM FOR IT. `Gamma-` may be reported as a measured number and nothing more.

Mathematical correction supplied with the ruling, and recorded here as part of it: for a strictly real residual, a and b are real, hence `Gamma-` = conj(`Gamma+`) and |`Gamma-`| / |`Gamma+`| is exactly 1.000. A real-valued amplitude modulation therefore cannot produce the observed modulus ratio of 0.567. The companion is consequently neither a basis artefact of forcing a real modulation into a two-sided basis, nor explained by that forcing; its origin is unexplained.

Reason: `Gamma+` and `Gamma-` are recovered by the exact identity a = `Gamma+` + `Gamma-` and b = i(`Gamma+` - `Gamma-`), inverted in the code; a pure +2 beta complex component yields `Gamma-` = 0 under that identity. The published 5.96 sigma is |`Gamma+`| / `sigma(Gamma+)` only, and the p-value comes separately from the null ensemble, so no significance is attached to `Gamma-` anywhere in the receipt; the frozen estimator does not emit `sigma(Gamma-)`.

Effect on A: none. This ruling changes no A result, no threshold, and no verdict.

Consequence: `Gamma-` is preserved as an UNEXPLAINED FITTED FEATURE. No physical reading of the companion is licensed by this ruling, and it is not to be treated as a detected physical mechanism. TE's preferred follow-up, should the companion ever be pursued, is an offline synthetic control on data with a known answer, covering: (a) a pure +2 beta travelling component; (b) a real amplitude modulation; (c) a complex two-sided residual; (d) a near-port evanescent component; (e) the interaction of these inside the actual analysis window; and (f) the uncertainty of BOTH complex amplitudes. That follow-up is not authorised by this document. The post-ruling note below records offline facts that are not part of this ruling.

### Q5. Decay length versus 1/kappa

**RULING:** NO MUTUAL CONFIRMATION. CONDITIONAL THEORETICAL RELATION ACCEPTED. The relation L_ev = 1/`kappa_hat` is accepted as conditionally valid for the isolated evanescent term only. The reported decay length is not that quantity: it is obtained from the binned means of the whole complex residual and is not the decay constant of a single exponential law. Both numbers are retained as reported.

Reason: `kappa_hat` = 80.70274180764721 1/m gives 1/`kappa_hat` = 0.012391152736588217 m, while the block decay length is 0.013078923730030282 m - 5.55 % larger. They arise from different quantities: a fitted evanescent decay constant on one side, a slope of bin means of the full complex residual on the other. This is exactly what `VERDICT.md` section 10 caveat 2 already says.

Consequence: no tolerance is defined, no agreement test is applied, and no corroboration or validation claim is made anywhere. Retaining the two numbers side by side is not a comparison of like quantities and must not be presented as one. Caveat 2 stands unedited and no document change is required beyond this ruling.

### Q6. Pipeline certification by like-for-like agreement

**RULING:** ACCEPT THE LIKE-FOR-LIKE RESULT AS PIPELINE REPRODUCTION EVIDENCE. DO NOT RETROACTIVELY DEMOTE SECTION 13. The licensed statement is:

> "The amended P1 pipeline reproduces the C6 far-window residual RMS to approximately 0.06% using a like-for-like comparison. The separately pre-registered Section 13 bin reproduction gate also passed, although its comparison uses partly unlike statistics and provides weaker evidence."

Reason: the comparison is same estimator, same 150 stations: `far_window_rms_abs_u` = 2.447534722391883e-04 against the C6 reference 2.446e-04, ratio 0.9993729517388079, i.e. 0.06 %. The section 13 bin check compares partly unlike statistics: near ratio 1.1716669172840892 and far ratio 1.419291268975912 against band factor 1.5, the far bin inside the band by 5.4 %. That difference in strength is what the licensed wording records; it is not grounds for reclassification.

Consequence: no pre-registration change, and no retroactive demotion of section 13, which stays recorded as executed and passed. Future pre-registrations are instructed to make a like-for-like comparison the primary reproduction gate; the frozen pre-registration is not rewritten to say so. No claim of physical validation, and no claim that the estimator returns the true propagation constant, may be founded on the 0.06 % figure.

## Prohibited interpretations

- No statement that the reflection route is reopened: that phrase is reserved for a B_FAILS_REFLECTION_REOPENED outcome, which was not obtained.
- No statement that reflection is absent.
- No claim that the entire discrepancy is near-port contamination.
- No claim that the two features are independent physical mechanisms.
- No treatment of the negative companion as a detected physical mechanism.
- No use of the decay-length agreement as validation.
- No claim of external validation.

## Not authorised

- Another P1 run, in any form, under any variant of the estimator.
- Retrospective alteration of the 1426 ppm threshold.
- Reclassification of section 13 as merely formal.
- Rewriting the frozen pre-registration.
- Altering `evidence/p1_spatial_2beta_v2/VERDICT.md`.

## Post-ruling note on Q4 (NOT part of the TE ruling)

The following are offline facts about the preserved fit, established after the ruling was received and outside its evidence base. They are recorded because they bear on Q4, and they are explicitly not a ruling: the TE ruling above stands as written.

(i) Degeneracy test. If the fitted residual were strictly real, the inversion would return Im(a) = Im(b) = 0, hence `Gamma-` = conj(`Gamma+`) and |`Gamma-`| = |`Gamma+`| exactly, a modulus ratio of 1.000. The re-derivation in `artifacts/q4_sigma_gneg/diag_q4.json` instead gives |`Gamma-`| / |`Gamma+`| = 0.5669822694, distance |`Gamma-` - conj(`Gamma+`)| = 4.8194986616818298e-04, which is 2.484191 x |`Gamma-`| and 1.408492 x |`Gamma+`|, and imaginary parts Im(a) = 2.771327292863e-04 and Im(b) = 3.943008037753104e-04, i.e. 0.809917 and 1.152339 of max(|`Gamma+`|, |`Gamma-`|) = 3.4217437535728968e-04. Their sum, 6.714335330616104e-04, is 1.962255 x that maximum. The real-modulation degeneracy is therefore strongly violated, not marginally, which is what makes the TE correction above inapplicable to this fit rather than decisive for it.

(ii) Amplitudes as measured. `Gamma+` = 0.0002002942225041321 + 0.0002774266165720524j with |`Gamma+`| = 3.421743753572897e-04; `Gamma-` = -0.0001940065812711783 - 2.93887285752445e-07j with |`Gamma-`| = 1.9400680386591354e-04. The ratio is 0.5670, i.e. `Gamma-` is 43.3018 % smaller in modulus than `Gamma+`. With a = 6.287641232953782e-06 + 0.0002771327292863j and b = -0.00027772050385780483 + 0.0003943008037753104j, the inverse transform returns `Gamma+` and `Gamma-` with residual 0 in the real part and 2.71e-20j in the imaginary part, so the split itself is exact.

(iii) The statistic the ruling says is missing. `sigma(Gamma-)` is not emitted by the frozen estimator. The offline re-derivation reports `sigma(Gamma-)` = `sigma(Gamma+)` = 5.7395034068709613e-05, bitwise equal, giving |`Gamma-`| / sigma = 3.3802019114347277, with bootstrap component SE 5.559066161661334e-05 and a 95 % interval on |`Gamma-`| of [1.1377095321682526e-04, 3.0601840475494784e-04], which excludes zero. The equality of the two component sigmas is structural: the inversion from (a, b) to (`Gamma+`, `Gamma-`) is a unitary plus/minus i transform, so the two complex amplitudes are recovered with the same variance. The 3.380 count is POST-HOC and exploratory: it is not pre-registered, it was not computed by the frozen pipeline as shipped, and it carries no licensed interpretation. Every reproduction gate in that re-derivation reports relative error 0.0 and `GATE_REPRODUCED` true, so it reuses the frozen pipeline rather than a variant of it. This closes nothing by itself: it supplies the statistic the ruling says was missing, and whether that statistic is admissible remains an open TE question. The ruling above was formed on an evidence base that predates this note.

## Standing

P1 remains closed. This document fixes the interpretation of preserved results and changes no result, no threshold and no frozen text. The six questions are adjudicated as above and are no longer parked: Q2 is closed by correction of record; Q3 and Q5 and Q6 are closed as rulings consistent with `VERDICT.md`, with Q3's licensed description explicitly dated rather than pre-registered; Q1 is closed with the bar held as frozen and a dated ledger correction required upstream; and Q4 is explicitly left not yet assessable, with the offline facts above recorded as a note rather than a ruling. `evidence/p1_spatial_2beta_v2/VERDICT.md` remains byte-identical to sha256 2af85b624b3a83c2581a28aa5a66224d0445b10630fc0866c40e3e1f867704b4, and the frozen pre-registration and estimator remain unmodified.
