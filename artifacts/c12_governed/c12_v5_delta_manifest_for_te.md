# C12 governed — v4 → v5 delta manifest (for TE sign-off)

**Status: DRAFT FOR TE APPROVAL.** Every row below is generated mechanically from the two coverage artefacts; no value is hand-typed.

## Inputs (read-only, hashed before and after the run)

| side | path | bytes | md5 |
| --- | --- | --- | --- |
| v4 (old) | `artifacts/c12_governed/coverage.json` | 57557 | `9f182f1504232a031b6c9d29490439d7` |
| v5 (new) | `artifacts/c12_governed/coverage_v5_te_review.json` | 68257 | `00c0da94ae6dca9134805f9d20946b90` |


## 1. Counts

| metric | value |
| --- | --- |
| leaves_both | 1048 |
| changed | 54 |
| only_in_old | 3 |
| only_in_new | 149 |
| flip_set_size | 18 |
| total entries in this manifest | 206 |

## 2. Read this before approving

**(a) Two reconciliations between the supplied category map and the data.** Both were applied in the direction the map's own parenthetical/ rationale describes, and both are disclosed here so the TE can confirm:

- **C4 / `NAIVE_PSRC`** — the pattern names `naive_binomial`. Under `summary/4_near_null_sd_and_design_effect/` the key is `naive`, not `naive_binomial`, so a literal reading would have dropped 2 of the 11 entries the map itself says belong to C4. Applied as: `endswith('naive_binomial')` OR (`summary/4_*` AND `endswith('/naive')`).
- **C7 / `CHI2_MOVED`** — the pattern names `near_null_chi2_1`, but that key holds a `<axis>/<sigma>` dictionary in BOTH versions, so no leaf path *ends* with it; read literally the rule would have pushed the 3 `summary/5_z_vs_reference/near_null_chi2_1/<axis>/<sigma>` value changes into C12. The rationale ("the z-score denominator changed") also covers the 2 tolerance-cell `/z` leaves. Applied as: (path contains `/near_null_chi2_1`) OR (`tolerance/*` AND `endswith('/z')`) = 5, which is the C7 count the map itself states.

**(b) The C12 (unexplained) bucket is large: 111 of 206 entries (54%).** The supplied rationale map covers *value changes* and the *flip set*, but not the v5 schema additions. This is a finding, not a silent pass: it is broken down in §6 with a suggested mapping for the TE to approve or reject. No category was invented here.

## 3. Section A — the flip set (band leaves, 18 of 27 changed)

Every leaf carrying `would_be_preregistered_band[branch=...]` or `diagnostic_band_would_be[branch=...]`.

| path | kind | old (v4) | new (v5) |
| --- | --- | --- | --- |
| axes/A_model_covariance_eigenbasis_GOVERNED/empirical_centred[diagnostic_NOT_a_governing_test]/diagnostic_band_would_be[branch=near_null] | changed | 'FAIL' | 'NOT_APPLICABLE' |
| axes/A_model_covariance_eigenbasis_GOVERNED/empirical_centred[diagnostic_NOT_a_governing_test]/diagnostic_band_would_be[branch=pooled] | changed | 'FAIL' | 'NO_REFERENCE' |
| axes/A_model_covariance_eigenbasis_GOVERNED/empirical_centred[diagnostic_NOT_a_governing_test]/would_be_preregistered_band[branch=strong] | unchanged | 'PASS' | 'PASS' |
| axes/A_model_covariance_eigenbasis_GOVERNED/model_centred[mu_bonly  b_k*s^2]/diagnostic_band_would_be[branch=near_null] | changed | 'FAIL' | 'NOT_APPLICABLE' |
| axes/A_model_covariance_eigenbasis_GOVERNED/model_centred[mu_bonly  b_k*s^2]/diagnostic_band_would_be[branch=pooled] | changed | 'FAIL' | 'NO_REFERENCE' |
| axes/A_model_covariance_eigenbasis_GOVERNED/model_centred[mu_bonly  b_k*s^2]/would_be_preregistered_band[branch=strong] | unchanged | 'PASS' | 'PASS' |
| axes/A_model_covariance_eigenbasis_GOVERNED/zero_centred/diagnostic_band_would_be[branch=near_null] | changed | 'FAIL' | 'NOT_APPLICABLE' |
| axes/A_model_covariance_eigenbasis_GOVERNED/zero_centred/diagnostic_band_would_be[branch=pooled] | changed | 'FAIL' | 'NO_REFERENCE' |
| axes/A_model_covariance_eigenbasis_GOVERNED/zero_centred/would_be_preregistered_band[branch=strong] | unchanged | 'PASS' | 'PASS' |
| axes/A_sensitivity_covariance_with_declared_curvature/empirical_centred[diagnostic_NOT_a_governing_test]/diagnostic_band_would_be[branch=near_null] | changed | 'FAIL' | 'NOT_APPLICABLE' |
| axes/A_sensitivity_covariance_with_declared_curvature/empirical_centred[diagnostic_NOT_a_governing_test]/diagnostic_band_would_be[branch=pooled] | changed | 'FAIL' | 'NO_REFERENCE' |
| axes/A_sensitivity_covariance_with_declared_curvature/empirical_centred[diagnostic_NOT_a_governing_test]/would_be_preregistered_band[branch=strong] | unchanged | 'PASS' | 'PASS' |
| axes/A_sensitivity_covariance_with_declared_curvature/model_centred[mu_bonly  b_k*s^2]/diagnostic_band_would_be[branch=near_null] | changed | 'FAIL' | 'NOT_APPLICABLE' |
| axes/A_sensitivity_covariance_with_declared_curvature/model_centred[mu_bonly  b_k*s^2]/diagnostic_band_would_be[branch=pooled] | changed | 'FAIL' | 'NO_REFERENCE' |
| axes/A_sensitivity_covariance_with_declared_curvature/model_centred[mu_bonly  b_k*s^2]/would_be_preregistered_band[branch=strong] | unchanged | 'PASS' | 'PASS' |
| axes/A_sensitivity_covariance_with_declared_curvature/zero_centred/diagnostic_band_would_be[branch=near_null] | changed | 'FAIL' | 'NOT_APPLICABLE' |
| axes/A_sensitivity_covariance_with_declared_curvature/zero_centred/diagnostic_band_would_be[branch=pooled] | changed | 'PASS' | 'NO_REFERENCE' |
| axes/A_sensitivity_covariance_with_declared_curvature/zero_centred/would_be_preregistered_band[branch=strong] | unchanged | 'PASS' | 'PASS' |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/empirical_centred[diagnostic_NOT_a_governing_test]/diagnostic_band_would_be[branch=near_null] | changed | 'FAIL' | 'NOT_APPLICABLE' |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/empirical_centred[diagnostic_NOT_a_governing_test]/diagnostic_band_would_be[branch=pooled] | changed | 'FAIL' | 'NO_REFERENCE' |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/empirical_centred[diagnostic_NOT_a_governing_test]/would_be_preregistered_band[branch=strong] | unchanged | 'PASS' | 'PASS' |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/model_centred[mu_bonly  b_k*s^2]/diagnostic_band_would_be[branch=near_null] | changed | 'FAIL' | 'NOT_APPLICABLE' |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/model_centred[mu_bonly  b_k*s^2]/diagnostic_band_would_be[branch=pooled] | changed | 'FAIL' | 'NO_REFERENCE' |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/model_centred[mu_bonly  b_k*s^2]/would_be_preregistered_band[branch=strong] | unchanged | 'PASS' | 'PASS' |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/zero_centred/diagnostic_band_would_be[branch=near_null] | changed | 'FAIL' | 'NOT_APPLICABLE' |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/zero_centred/diagnostic_band_would_be[branch=pooled] | changed | 'PASS' | 'NO_REFERENCE' |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/zero_centred/would_be_preregistered_band[branch=strong] | unchanged | 'PASS' | 'PASS' |

**Transitions measured:** 18 leaf/leaves changed value.

| transition | count |
| --- | --- |
| FAIL->NOT_APPLICABLE | 9 |
| FAIL->NO_REFERENCE | 7 |
| PASS->NO_REFERENCE | 2 |

**The 9 leaves that did NOT change** (all on the predeclared `branch=strong`):

| path | old = new (v5) |
| --- | --- |
| axes/A_model_covariance_eigenbasis_GOVERNED/empirical_centred[diagnostic_NOT_a_governing_test]/would_be_preregistered_band[branch=strong] | 'PASS' |
| axes/A_model_covariance_eigenbasis_GOVERNED/model_centred[mu_bonly  b_k*s^2]/would_be_preregistered_band[branch=strong] | 'PASS' |
| axes/A_model_covariance_eigenbasis_GOVERNED/zero_centred/would_be_preregistered_band[branch=strong] | 'PASS' |
| axes/A_sensitivity_covariance_with_declared_curvature/empirical_centred[diagnostic_NOT_a_governing_test]/would_be_preregistered_band[branch=strong] | 'PASS' |
| axes/A_sensitivity_covariance_with_declared_curvature/model_centred[mu_bonly  b_k*s^2]/would_be_preregistered_band[branch=strong] | 'PASS' |
| axes/A_sensitivity_covariance_with_declared_curvature/zero_centred/would_be_preregistered_band[branch=strong] | 'PASS' |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/empirical_centred[diagnostic_NOT_a_governing_test]/would_be_preregistered_band[branch=strong] | 'PASS' |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/model_centred[mu_bonly  b_k*s^2]/would_be_preregistered_band[branch=strong] | 'PASS' |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/zero_centred/would_be_preregistered_band[branch=strong] | 'PASS' |

**Verdict.** 18 of the 27 band leaves changed. The transitions are: FAIL → NOT_APPLICABLE = 9 (near-null branch), FAIL → NO_REFERENCE = 7 (pooled branch), PASS → NO_REFERENCE = 2 (pooled branch). The 9 `branch=strong` leaves are unchanged PASS. This is exactly the hand-measured expectation (18 / 9 / 7 / 2) — the delta issues **no new verdict on any branch**: it *removes* the verdicts (PASS/FAIL) that the TE ruled could not be issued off the predeclared branch, and it leaves the predeclared branch untouched.

## 4. Section B — is the AXIS-A degeneracy converted into NOT_APPLICABLE?

All leaves under `tolerance/AXIS-A*` (the prefix also matches `AXIS-A-SENS`; the `axis` column separates them), all leaves under `S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/`, and all `axes/*` leaves carrying `outcome`, `classification`, `*_band_would_be` or `would_be_preregistered_band`. Unchanged leaves are shown as well, because the question is about node identity.

| path | axis | kind | old (v4) | new (v5) |
| --- | --- | --- | --- | --- |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A-SENS/Sigma=cov_err+curvature/deff_status |  | only_in_new | *(absent)* | 'ESTIMABLE' |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A-SENS/Sigma=cov_err+curvature/design_effect |  | only_in_old | 5.6356387800458 | *(absent)* |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A-SENS/Sigma=cov_err+curvature/naive |  | changed | 0.000890664682407748 | 0.0009090347602033982 |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A-SENS/Sigma=cov_err+curvature/outcome |  | only_in_new | *(absent)* | 'NOT_APPLICABLE' |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A-SENS/Sigma=cov_err+curvature/sd_coverage |  | unchanged | 0.005019464424194281 | 0.005019464424194281 |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A-SENS/Sigma=cov_err+curvature/se_inflation_factor |  | only_in_new | *(absent)* | 5.521751910863305 |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A-SENS/Sigma=cov_err+curvature/variance_design_effect |  | only_in_new | *(absent)* | 30.48974416512256 |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A/Sigma=cov_err |  | only_in_old | 'coverage 0, sd(Y) 0, naive 0, ratio undefined' | *(absent)* |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A/Sigma=cov_err/deff_status |  | only_in_new | *(absent)* | 'NOT_ESTIMABLE' |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A/Sigma=cov_err/naive |  | only_in_new | *(absent)* | 0.0009090347602033982 |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A/Sigma=cov_err/outcome |  | only_in_new | *(absent)* | 'DEGENERATE' |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A/Sigma=cov_err/reason |  | only_in_new | *(absent)* | 'Insufficient coverage events for a reliable cluster variance estimate' |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A/Sigma=cov_err/sd_coverage |  | only_in_new | *(absent)* | 0.0 |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A/Sigma=cov_err/se_inflation_factor |  | only_in_new | *(absent)* | None |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A/Sigma=cov_err/supersedes |  | only_in_new | *(absent)* | "the v4 string 'coverage 0, sd(Y) 0, naive 0, ratio undefined' -- the naive sd was 0 only because it was built from the observed coverage; against the reference it exists, but sd(Y) = 0 makes the cell DEGENERATE, so no factor is published" |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A/Sigma=cov_err/variance_design_effect |  | only_in_new | *(absent)* | None |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-B/Sigma=c_emp/deff_status |  | only_in_new | *(absent)* | 'ESTIMABLE' |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-B/Sigma=c_emp/design_effect |  | only_in_old | 5.629763775799372 | *(absent)* |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-B/Sigma=c_emp/naive |  | changed | 0.0008937187111986363 | 0.0009090347602033982 |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-B/Sigma=c_emp/outcome |  | only_in_new | *(absent)* | 'NOT_APPLICABLE' |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-B/Sigma=c_emp/sd_coverage |  | unchanged | 0.005031425226060183 | 0.005031425226060183 |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-B/Sigma=c_emp/se_inflation_factor |  | only_in_new | *(absent)* | 5.53490960558471 |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-B/Sigma=c_emp/variance_design_effect |  | only_in_new | *(absent)* | 30.635224341993894 |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/reference |  | only_in_new | *(absent)* | 'NEAR_NULL_REFERENCE_V5 = the S8 bridge median, NOT the pure-quadratic closed form (the v4 reference)' |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/band_2sd_proposal_only[0] | AXIS-A | changed | 0.8797616593431027 | 0.8797735417416143 |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/band_2sd_proposal_only[1] | AXIS-A | changed | 0.8797616593431027 | 0.8797735417416143 |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/band_predeclared_2sd | AXIS-A | only_in_new | *(absent)* | None |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/cluster_variance_ratio | AXIS-A | only_in_new | *(absent)* | None |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/coverage | AXIS-A | unchanged | 0.0 | 0.0 |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/coverage_events | AXIS-A | only_in_new | *(absent)* | 0 |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/deff_status | AXIS-A | only_in_new | *(absent)* | 'NOT_ESTIMABLE' |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/design_effect | AXIS-A | unchanged | None | None |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/design_effect_note | AXIS-A | only_in_new | *(absent)* | 'design_effect == se_inflation_factor == sd(coverage)/sqrt(p_ref(1-p_ref)/(n*k)) with p_ref the REFERENCE, not the observed coverage; it is a STANDARD-ERROR INFLATION FACTOR, not a variance ratio -- for the latter see variance_design_effect = design_effect**2' |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/intracluster_correlation | AXIS-A | only_in_new | *(absent)* | None |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/naive_binomial | AXIS-A | changed | 0.0 | 0.0009090347602033982 |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/outcome | AXIS-A | only_in_new | *(absent)* | 'DEGENERATE' |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/reason | AXIS-A | only_in_new | *(absent)* | 'Insufficient coverage events for a reliable cluster variance estimate' |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/reference | AXIS-A | changed | 0.8797616593431027 | 0.8797735417416143 |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/sd_Y | AXIS-A | unchanged | 0.0 | 0.0 |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/sd_coverage | AXIS-A | unchanged | 0.0 | 0.0 |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/se_inflation_factor | AXIS-A | only_in_new | *(absent)* | None |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/se_predeclared | AXIS-A | only_in_new | *(absent)* | None |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/variance_design_effect | AXIS-A | only_in_new | *(absent)* | None |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/z | AXIS-A | unchanged | None | None |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/z_predeclared | AXIS-A | only_in_new | *(absent)* | None |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/band_2sd_proposal_only | AXIS-A | unchanged | None | None |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/band_predeclared_2sd | AXIS-A | only_in_new | *(absent)* | None |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/cluster_variance_ratio | AXIS-A | only_in_new | *(absent)* | None |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/coverage | AXIS-A | unchanged | 0.3417421875 | 0.3417421875 |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/coverage_events | AXIS-A | only_in_new | *(absent)* | 87486 |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/deff_status | AXIS-A | only_in_new | *(absent)* | 'NO_REFERENCE' |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/design_effect | AXIS-A | changed | 3.903388224472336 | None |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/design_effect_note | AXIS-A | only_in_new | *(absent)* | 'design_effect == se_inflation_factor == sd(coverage)/sqrt(p_ref(1-p_ref)/(n*k)) with p_ref the REFERENCE, not the observed coverage; it is a STANDARD-ERROR INFLATION FACTOR, not a variance ratio -- for the latter see variance_design_effect = design_effect**2' |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/intracluster_correlation | AXIS-A | only_in_new | *(absent)* | None |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/naive_binomial | AXIS-A | changed | 0.0009374051301638368 | None |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/outcome | AXIS-A | only_in_new | *(absent)* | 'NO_REFERENCE' |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/reason | AXIS-A | only_in_new | *(absent)* | 'no valid reference exists for the pooled component' |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/reference | AXIS-A | unchanged | None | None |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/sd_Y | AXIS-A | unchanged | 0.23141903019652277 | 0.23141903019652277 |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/sd_coverage | AXIS-A | unchanged | 0.003659056146641478 | 0.003659056146641478 |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/se_inflation_factor | AXIS-A | only_in_new | *(absent)* | None |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/se_predeclared | AXIS-A | only_in_new | *(absent)* | None |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/variance_design_effect | AXIS-A | only_in_new | *(absent)* | None |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/z | AXIS-A | unchanged | None | None |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/z_predeclared | AXIS-A | only_in_new | *(absent)* | None |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/band_2sd_proposal_only[0] | AXIS-A | unchanged | 0.6680637754134341 | 0.6680637754134341 |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/band_2sd_proposal_only[1] | AXIS-A | unchanged | 0.6973362245865659 | 0.6973362245865659 |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/band_predeclared_2sd[0] | AXIS-A | only_in_new | *(absent)* | 0.6680637754134341 |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/band_predeclared_2sd[1] | AXIS-A | only_in_new | *(absent)* | 0.6973362245865659 |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/cluster_variance_ratio | AXIS-A | only_in_new | *(absent)* | 0.9889131567724825 |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/coverage | AXIS-A | unchanged | 0.683484375 | 0.683484375 |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/coverage_events | AXIS-A | only_in_new | *(absent)* | 87486 |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/deff_status | AXIS-A | only_in_new | *(absent)* | 'ESTIMABLE' |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/design_effect | AXIS-A | changed | 5.629141707433378 | 5.6254085199849655 |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/design_effect_note | AXIS-A | only_in_new | *(absent)* | 'design_effect == se_inflation_factor == sd(coverage)/sqrt(p_ref(1-p_ref)/(n*k)) with p_ref the REFERENCE, not the observed coverage; it is a STANDARD-ERROR INFLATION FACTOR, not a variance ratio -- for the latter see variance_design_effect = design_effect**2' |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/intracluster_correlation | AXIS-A | only_in_new | *(absent)* | 0.988555516668369 |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/naive_binomial | AXIS-A | changed | 0.001300040516588748 | 0.0013009032619203476 |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/outcome | AXIS-A | only_in_new | *(absent)* | 'PASS' |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/reason | AXIS-A | only_in_new | *(absent)* | None |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/reference | AXIS-A | unchanged | 0.6827 | 0.6827 |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/sd_Y | AXIS-A | unchanged | 0.46283806039304554 | 0.46283806039304554 |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/sd_coverage | AXIS-A | unchanged | 0.007318112293282956 | 0.007318112293282956 |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/se_inflation_factor | AXIS-A | only_in_new | *(absent)* | 5.6254085199849655 |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/se_predeclared | AXIS-A | only_in_new | *(absent)* | 0.007318112293282956 |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/variance_design_effect | AXIS-A | only_in_new | *(absent)* | 31.64522101671944 |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/z | AXIS-A | unchanged | 0.10718269528605215 | 0.10718269528605215 |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/z_predeclared | AXIS-A | only_in_new | *(absent)* | 0.10718269528605215 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/band_2sd_proposal_only[0] | AXIS-A-SENS | changed | 0.8697227304947142 | 0.8697346128932257 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/band_2sd_proposal_only[1] | AXIS-A-SENS | changed | 0.8898005881914912 | 0.8898124705900028 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/band_predeclared_2sd[0] | AXIS-A-SENS | only_in_new | *(absent)* | 0.8697346128932257 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/band_predeclared_2sd[1] | AXIS-A-SENS | only_in_new | *(absent)* | 0.8898124705900028 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/cluster_variance_ratio | AXIS-A-SENS | only_in_new | *(absent)* | 0.95280450516008 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/coverage | AXIS-A-SENS | unchanged | 0.8853046875 | 0.8853046875 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/coverage_events | AXIS-A-SENS | only_in_new | *(absent)* | 113319 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/deff_status | AXIS-A-SENS | only_in_new | *(absent)* | 'ESTIMABLE' |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/design_effect | AXIS-A-SENS | changed | 5.6356387800458 | 5.521751910863305 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/design_effect_note | AXIS-A-SENS | only_in_new | *(absent)* | 'design_effect == se_inflation_factor == sd(coverage)/sqrt(p_ref(1-p_ref)/(n*k)) with p_ref the REFERENCE, not the observed coverage; it is a STANDARD-ERROR INFLATION FACTOR, not a variance ratio -- for the latter see variance_design_effect = design_effect**2' |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/intracluster_correlation | AXIS-A-SENS | only_in_new | *(absent)* | 0.9512820698426632 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/naive_binomial | AXIS-A-SENS | changed | 0.000890664682407748 | 0.0009090347602033982 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/outcome | AXIS-A-SENS | only_in_new | *(absent)* | 'NOT_APPLICABLE' |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/reason | AXIS-A-SENS | only_in_new | *(absent)* | 'the preregistered band names the strong branch, so no PASS/FAIL is issued for the near-null direction' |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/reference | AXIS-A-SENS | changed | 0.8797616593431027 | 0.8797735417416143 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/sd_Y | AXIS-A-SENS | unchanged | 0.3174588042927902 | 0.3174588042927902 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/sd_coverage | AXIS-A-SENS | unchanged | 0.005019464424194281 | 0.005019464424194281 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/se_inflation_factor | AXIS-A-SENS | only_in_new | *(absent)* | 5.521751910863305 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/se_predeclared | AXIS-A-SENS | only_in_new | *(absent)* | 0.005019464424194281 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/variance_design_effect | AXIS-A-SENS | only_in_new | *(absent)* | 30.48974416512256 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/z | AXIS-A-SENS | changed | 1.104306692598403 | 1.1019394283830615 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/z_predeclared | AXIS-A-SENS | only_in_new | *(absent)* | 1.1019394283830615 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/band_2sd_proposal_only | AXIS-A-SENS | unchanged | None | None |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/band_predeclared_2sd | AXIS-A-SENS | only_in_new | *(absent)* | None |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/cluster_variance_ratio | AXIS-A-SENS | only_in_new | *(absent)* | None |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/coverage | AXIS-A-SENS | unchanged | 0.784203125 | 0.784203125 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/coverage_events | AXIS-A-SENS | only_in_new | *(absent)* | 200756 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/deff_status | AXIS-A-SENS | only_in_new | *(absent)* | 'NO_REFERENCE' |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/design_effect | AXIS-A-SENS | changed | 6.6795294050305944 | None |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/design_effect_note | AXIS-A-SENS | only_in_new | *(absent)* | 'design_effect == se_inflation_factor == sd(coverage)/sqrt(p_ref(1-p_ref)/(n*k)) with p_ref the REFERENCE, not the observed coverage; it is a STANDARD-ERROR INFLATION FACTOR, not a variance ratio -- for the latter see variance_design_effect = design_effect**2' |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/intracluster_correlation | AXIS-A-SENS | only_in_new | *(absent)* | None |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/naive_binomial | AXIS-A-SENS | changed | 0.0008130492944682324 | None |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/outcome | AXIS-A-SENS | only_in_new | *(absent)* | 'NO_REFERENCE' |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/reason | AXIS-A-SENS | only_in_new | *(absent)* | 'no valid reference exists for the pooled component' |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/reference | AXIS-A-SENS | unchanged | None | None |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/sd_Y | AXIS-A-SENS | unchanged | 0.3434731072824748 | 0.3434731072824748 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/sd_coverage | AXIS-A-SENS | unchanged | 0.0054307866701399365 | 0.0054307866701399365 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/se_inflation_factor | AXIS-A-SENS | only_in_new | *(absent)* | None |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/se_predeclared | AXIS-A-SENS | only_in_new | *(absent)* | None |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/variance_design_effect | AXIS-A-SENS | only_in_new | *(absent)* | None |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/z | AXIS-A-SENS | unchanged | None | None |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/z_predeclared | AXIS-A-SENS | only_in_new | *(absent)* | None |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/band_2sd_proposal_only[0] | AXIS-A-SENS | unchanged | 0.6680583221298874 | 0.6680583221298874 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/band_2sd_proposal_only[1] | AXIS-A-SENS | unchanged | 0.6973416778701126 | 0.6973416778701126 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/band_predeclared_2sd[0] | AXIS-A-SENS | only_in_new | *(absent)* | 0.6680583221298874 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/band_predeclared_2sd[1] | AXIS-A-SENS | only_in_new | *(absent)* | 0.6973416778701126 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/cluster_variance_ratio | AXIS-A-SENS | only_in_new | *(absent)* | 0.9896502086626279 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/coverage | AXIS-A-SENS | unchanged | 0.6831015625 | 0.6831015625 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/coverage_events | AXIS-A-SENS | only_in_new | *(absent)* | 87437 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/deff_status | AXIS-A-SENS | only_in_new | *(absent)* | 'ESTIMABLE' |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/design_effect | AXIS-A-SENS | changed | 5.629413478660289 | 5.627504480425057 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/design_effect_note | AXIS-A-SENS | only_in_new | *(absent)* | 'design_effect == se_inflation_factor == sd(coverage)/sqrt(p_ref(1-p_ref)/(n*k)) with p_ref the REFERENCE, not the observed coverage; it is a STANDARD-ERROR INFLATION FACTOR, not a variance ratio -- for the latter see variance_design_effect = design_effect**2' |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/intracluster_correlation | AXIS-A-SENS | only_in_new | *(absent)* | 0.9893163444259384 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/naive_binomial | AXIS-A-SENS | changed | 0.0013004621108056486 | 0.0013009032619203476 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/outcome | AXIS-A-SENS | only_in_new | *(absent)* | 'PASS' |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/reason | AXIS-A-SENS | only_in_new | *(absent)* | None |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/reference | AXIS-A-SENS | unchanged | 0.6827 | 0.6827 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/sd_Y | AXIS-A-SENS | unchanged | 0.46301050836038987 | 0.46301050836038987 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/sd_coverage | AXIS-A-SENS | unchanged | 0.007320838935056328 | 0.007320838935056328 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/se_inflation_factor | AXIS-A-SENS | only_in_new | *(absent)* | 5.627504480425057 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/se_predeclared | AXIS-A-SENS | only_in_new | *(absent)* | 0.007320838935056327 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/variance_design_effect | AXIS-A-SENS | only_in_new | *(absent)* | 31.668806677204092 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/z | AXIS-A-SENS | unchanged | 0.05485197851807651 | 0.05485197851807651 |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/z_predeclared | AXIS-A-SENS | only_in_new | *(absent)* | 0.054851978518076515 |
| axes/A_model_covariance_eigenbasis_GOVERNED/empirical_centred[diagnostic_NOT_a_governing_test]/classification |  | only_in_new | *(absent)* | 'NOT_NEAR_NULL_DOMINATED' |
| axes/A_model_covariance_eigenbasis_GOVERNED/empirical_centred[diagnostic_NOT_a_governing_test]/diagnostic_band_would_be[branch=near_null] |  | changed | 'FAIL' | 'NOT_APPLICABLE' |
| axes/A_model_covariance_eigenbasis_GOVERNED/empirical_centred[diagnostic_NOT_a_governing_test]/diagnostic_band_would_be[branch=pooled] |  | changed | 'FAIL' | 'NO_REFERENCE' |
| axes/A_model_covariance_eigenbasis_GOVERNED/empirical_centred[diagnostic_NOT_a_governing_test]/would_be_preregistered_band[branch=strong] |  | unchanged | 'PASS' | 'PASS' |
| axes/A_model_covariance_eigenbasis_GOVERNED/model_centred[mu_bonly  b_k*s^2]/classification |  | only_in_new | *(absent)* | 'NOT_NEAR_NULL_DOMINATED' |
| axes/A_model_covariance_eigenbasis_GOVERNED/model_centred[mu_bonly  b_k*s^2]/diagnostic_band_would_be[branch=near_null] |  | changed | 'FAIL' | 'NOT_APPLICABLE' |
| axes/A_model_covariance_eigenbasis_GOVERNED/model_centred[mu_bonly  b_k*s^2]/diagnostic_band_would_be[branch=pooled] |  | changed | 'FAIL' | 'NO_REFERENCE' |
| axes/A_model_covariance_eigenbasis_GOVERNED/model_centred[mu_bonly  b_k*s^2]/would_be_preregistered_band[branch=strong] |  | unchanged | 'PASS' | 'PASS' |
| axes/A_model_covariance_eigenbasis_GOVERNED/zero_centred/classification |  | only_in_new | *(absent)* | 'NOT_NEAR_NULL_DOMINATED' |
| axes/A_model_covariance_eigenbasis_GOVERNED/zero_centred/diagnostic_band_would_be[branch=near_null] |  | changed | 'FAIL' | 'NOT_APPLICABLE' |
| axes/A_model_covariance_eigenbasis_GOVERNED/zero_centred/diagnostic_band_would_be[branch=pooled] |  | changed | 'FAIL' | 'NO_REFERENCE' |
| axes/A_model_covariance_eigenbasis_GOVERNED/zero_centred/would_be_preregistered_band[branch=strong] |  | unchanged | 'PASS' | 'PASS' |
| axes/A_sensitivity_covariance_with_declared_curvature/empirical_centred[diagnostic_NOT_a_governing_test]/classification |  | only_in_new | *(absent)* | 'NEAR_NULL_DOMINATED' |
| axes/A_sensitivity_covariance_with_declared_curvature/empirical_centred[diagnostic_NOT_a_governing_test]/diagnostic_band_would_be[branch=near_null] |  | changed | 'FAIL' | 'NOT_APPLICABLE' |
| axes/A_sensitivity_covariance_with_declared_curvature/empirical_centred[diagnostic_NOT_a_governing_test]/diagnostic_band_would_be[branch=pooled] |  | changed | 'FAIL' | 'NO_REFERENCE' |
| axes/A_sensitivity_covariance_with_declared_curvature/empirical_centred[diagnostic_NOT_a_governing_test]/would_be_preregistered_band[branch=strong] |  | unchanged | 'PASS' | 'PASS' |
| axes/A_sensitivity_covariance_with_declared_curvature/model_centred[mu_bonly  b_k*s^2]/classification |  | only_in_new | *(absent)* | 'NEAR_NULL_DOMINATED' |
| axes/A_sensitivity_covariance_with_declared_curvature/model_centred[mu_bonly  b_k*s^2]/diagnostic_band_would_be[branch=near_null] |  | changed | 'FAIL' | 'NOT_APPLICABLE' |
| axes/A_sensitivity_covariance_with_declared_curvature/model_centred[mu_bonly  b_k*s^2]/diagnostic_band_would_be[branch=pooled] |  | changed | 'FAIL' | 'NO_REFERENCE' |
| axes/A_sensitivity_covariance_with_declared_curvature/model_centred[mu_bonly  b_k*s^2]/would_be_preregistered_band[branch=strong] |  | unchanged | 'PASS' | 'PASS' |
| axes/A_sensitivity_covariance_with_declared_curvature/zero_centred/classification |  | only_in_new | *(absent)* | 'NEAR_NULL_DOMINATED' |
| axes/A_sensitivity_covariance_with_declared_curvature/zero_centred/diagnostic_band_would_be[branch=near_null] |  | changed | 'FAIL' | 'NOT_APPLICABLE' |
| axes/A_sensitivity_covariance_with_declared_curvature/zero_centred/diagnostic_band_would_be[branch=pooled] |  | changed | 'PASS' | 'NO_REFERENCE' |
| axes/A_sensitivity_covariance_with_declared_curvature/zero_centred/would_be_preregistered_band[branch=strong] |  | unchanged | 'PASS' | 'PASS' |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/empirical_centred[diagnostic_NOT_a_governing_test]/classification |  | only_in_new | *(absent)* | 'NEAR_NULL_DOMINATED' |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/empirical_centred[diagnostic_NOT_a_governing_test]/diagnostic_band_would_be[branch=near_null] |  | changed | 'FAIL' | 'NOT_APPLICABLE' |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/empirical_centred[diagnostic_NOT_a_governing_test]/diagnostic_band_would_be[branch=pooled] |  | changed | 'FAIL' | 'NO_REFERENCE' |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/empirical_centred[diagnostic_NOT_a_governing_test]/would_be_preregistered_band[branch=strong] |  | unchanged | 'PASS' | 'PASS' |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/model_centred[mu_bonly  b_k*s^2]/classification |  | only_in_new | *(absent)* | 'NEAR_NULL_DOMINATED' |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/model_centred[mu_bonly  b_k*s^2]/diagnostic_band_would_be[branch=near_null] |  | changed | 'FAIL' | 'NOT_APPLICABLE' |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/model_centred[mu_bonly  b_k*s^2]/diagnostic_band_would_be[branch=pooled] |  | changed | 'FAIL' | 'NO_REFERENCE' |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/model_centred[mu_bonly  b_k*s^2]/would_be_preregistered_band[branch=strong] |  | unchanged | 'PASS' | 'PASS' |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/zero_centred/classification |  | only_in_new | *(absent)* | 'NEAR_NULL_DOMINATED' |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/zero_centred/diagnostic_band_would_be[branch=near_null] |  | changed | 'FAIL' | 'NOT_APPLICABLE' |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/zero_centred/diagnostic_band_would_be[branch=pooled] |  | changed | 'PASS' | 'NO_REFERENCE' |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/zero_centred/would_be_preregistered_band[branch=strong] |  | unchanged | 'PASS' | 'PASS' |

### Section B — answer (data only)

**Does any single node hold `DEGENERATE` in v4 and `NOT_APPLICABLE` in v5? NO — 0 such paths.** `DEGENERATE` never occurs as a *value* in v4 (0 leaves). It occurs in 1 v4 prose label(s); `s8_exact_model_coverage/cubic/A/label` = 'primary governed axis (first-order cov_error); sigma is DEGENERATE, no conclusion drawn' — and the AXIS-A degradation itself is not called `DEGENERATE` there at all: v4 carried it as the free-text summary string "coverage 0, sd(Y) 0, naive 0, ratio undefined" at the node that v5 promotes to a record (C10).

**Where do `DEGENERATE` and `NOT_APPLICABLE` coexist in v5?** On different nodes:

- `DEGENERATE` as a value: 2 leaves
  - `S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/outcome`
  - `S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A/Sigma=cov_err/outcome`
- `DEGENERATE` inside a longer string (not as the value itself): 4 leaves
  - `S7_independence_and_tolerance/estimators/outcome` = 'one of PASS / FAIL / DEGENERATE / NOT_APPLICABLE / NO_REFERENCE; PASS and FAIL exist only for the strong branch, because a preregistration names one branch'
  - `S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A/Sigma=cov_err/supersedes` = "the v4 string 'coverage 0, sd(Y) 0, naive 0, ratio undefined' -- the naive sd was 0 only because it was built from the observed coverage; against the reference it exists, but sd(Y) = 0 makes the cell DEGENERATE, so no factor is published"
  - `S7_independence_and_tolerance/summary/5_z_vs_reference/near_null_chi2_1/AXIS-A/Sigma=cov_err` = 'null -- DEGENERATE: sd(Y) = 0, so no z exists'
  - `s8_exact_model_coverage/cubic/A/label` = 'primary governed axis (first-order cov_error); sigma is DEGENERATE, no conclusion drawn'
- `NOT_APPLICABLE` as a value: 13 leaves
  - `axes/A_model_covariance_eigenbasis_GOVERNED/zero_centred/diagnostic_band_would_be[branch=near_null]`
  - `axes/A_model_covariance_eigenbasis_GOVERNED/empirical_centred[diagnostic_NOT_a_governing_test]/diagnostic_band_would_be[branch=near_null]`
  - `axes/A_model_covariance_eigenbasis_GOVERNED/model_centred[mu_bonly  b_k*s^2]/diagnostic_band_would_be[branch=near_null]`
  - `axes/A_sensitivity_covariance_with_declared_curvature/zero_centred/diagnostic_band_would_be[branch=near_null]`
  - `axes/A_sensitivity_covariance_with_declared_curvature/empirical_centred[diagnostic_NOT_a_governing_test]/diagnostic_band_would_be[branch=near_null]`
  - `axes/A_sensitivity_covariance_with_declared_curvature/model_centred[mu_bonly  b_k*s^2]/diagnostic_band_would_be[branch=near_null]`
  - `axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/zero_centred/diagnostic_band_would_be[branch=near_null]`
  - `axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/empirical_centred[diagnostic_NOT_a_governing_test]/diagnostic_band_would_be[branch=near_null]`
  - `axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/model_centred[mu_bonly  b_k*s^2]/diagnostic_band_would_be[branch=near_null]`
  - `S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/outcome`
  - `S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/near-null(j=0)/outcome`
  - `S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A-SENS/Sigma=cov_err+curvature/outcome`
  - `S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-B/Sigma=c_emp/outcome`

**Intersection of the two path sets: 0.** The AXIS-A degeneracy was therefore **not** converted into a not-applicable band: it survives at its own leaf (`tolerance/AXIS-A …/near-null(j=0)/outcome` and `summary/4_…/AXIS-A/Sigma=cov_err/outcome`) while the near-null *band* leaves became `NOT_APPLICABLE` under C8. A TE reading the band leaves alone would not see the degeneracy; it is published at `outcome` and in `reason`/`deff_status` (`NOT_ESTIMABLE`).

## 5. Full delta, grouped by category (206 entries)

Rule order is the order of the sub-sections below; first match wins. `old`/`new` are Python `repr` of the JSON scalar, so strings are quoted and absent sides read `(absent)`.

| category | changed | only_in_old | only_in_new | total |
| --- | --- | --- | --- | --- |
| C11 WALL_CLOCK | 1 | 0 | 0 | 1 |
| C8 FLIP_NEARNULL | 9 | 0 | 0 | 9 |
| C9 FLIP_POOLED | 9 | 0 | 0 | 9 |
| C1 DOC_STRING | 2 | 0 | 10 | 12 |
| C2 REFERENCE_MOVED | 3 | 0 | 0 | 3 |
| C3 BAND_NEARNULL | 6 | 0 | 0 | 6 |
| C4 NAIVE_PSRC | 11 | 0 | 1 | 12 |
| C7 CHI2_MOVED | 5 | 0 | 0 | 5 |
| C5 DESIGN_EFFECT_NULL | 3 | 0 | 10 | 13 |
| C6 DESIGN_EFFECT_MOVED | 5 | 0 | 14 | 19 |
| C10 STRUCT_RESTRUCTURE | 0 | 1 | 5 | 6 |
| C12 UNEXPLAINED | 0 | 2 | 109 | 111 |
| **TOTAL** | 54 | 3 | 149 | 206 |

### C11 — WALL_CLOCK (1 entries)

> Non-deterministic wall-clock duration; excluded from any pinned comparison.

| path | kind | old | new | old_type | new_type |
| --- | --- | --- | --- | --- | --- |
| wall_time_s | changed | 5.598239780054428 | 2.940501416916959 | float | float |

### C8 — FLIP_NEARNULL (9 entries)

> PASS/FAIL are reserved for the single predeclared branch; the near-null branch is not that branch, so no verdict may be issued. TE ruling: band leaves may say NOT_APPLICABLE.

| path | kind | old | new | old_type | new_type |
| --- | --- | --- | --- | --- | --- |
| axes/A_model_covariance_eigenbasis_GOVERNED/empirical_centred[diagnostic_NOT_a_governing_test]/diagnostic_band_would_be[branch=near_null] | changed | 'FAIL' | 'NOT_APPLICABLE' | str | str |
| axes/A_model_covariance_eigenbasis_GOVERNED/model_centred[mu_bonly  b_k*s^2]/diagnostic_band_would_be[branch=near_null] | changed | 'FAIL' | 'NOT_APPLICABLE' | str | str |
| axes/A_model_covariance_eigenbasis_GOVERNED/zero_centred/diagnostic_band_would_be[branch=near_null] | changed | 'FAIL' | 'NOT_APPLICABLE' | str | str |
| axes/A_sensitivity_covariance_with_declared_curvature/empirical_centred[diagnostic_NOT_a_governing_test]/diagnostic_band_would_be[branch=near_null] | changed | 'FAIL' | 'NOT_APPLICABLE' | str | str |
| axes/A_sensitivity_covariance_with_declared_curvature/model_centred[mu_bonly  b_k*s^2]/diagnostic_band_would_be[branch=near_null] | changed | 'FAIL' | 'NOT_APPLICABLE' | str | str |
| axes/A_sensitivity_covariance_with_declared_curvature/zero_centred/diagnostic_band_would_be[branch=near_null] | changed | 'FAIL' | 'NOT_APPLICABLE' | str | str |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/empirical_centred[diagnostic_NOT_a_governing_test]/diagnostic_band_would_be[branch=near_null] | changed | 'FAIL' | 'NOT_APPLICABLE' | str | str |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/model_centred[mu_bonly  b_k*s^2]/diagnostic_band_would_be[branch=near_null] | changed | 'FAIL' | 'NOT_APPLICABLE' | str | str |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/zero_centred/diagnostic_band_would_be[branch=near_null] | changed | 'FAIL' | 'NOT_APPLICABLE' | str | str |

### C9 — FLIP_POOLED (9 entries)

> The pooled cells have no near-null reference, so neither a verdict nor a not-applicable band exists for them; the TE ruled the pooled statistic carries no reference and no verdict.

| path | kind | old | new | old_type | new_type |
| --- | --- | --- | --- | --- | --- |
| axes/A_model_covariance_eigenbasis_GOVERNED/empirical_centred[diagnostic_NOT_a_governing_test]/diagnostic_band_would_be[branch=pooled] | changed | 'FAIL' | 'NO_REFERENCE' | str | str |
| axes/A_model_covariance_eigenbasis_GOVERNED/model_centred[mu_bonly  b_k*s^2]/diagnostic_band_would_be[branch=pooled] | changed | 'FAIL' | 'NO_REFERENCE' | str | str |
| axes/A_model_covariance_eigenbasis_GOVERNED/zero_centred/diagnostic_band_would_be[branch=pooled] | changed | 'FAIL' | 'NO_REFERENCE' | str | str |
| axes/A_sensitivity_covariance_with_declared_curvature/empirical_centred[diagnostic_NOT_a_governing_test]/diagnostic_band_would_be[branch=pooled] | changed | 'FAIL' | 'NO_REFERENCE' | str | str |
| axes/A_sensitivity_covariance_with_declared_curvature/model_centred[mu_bonly  b_k*s^2]/diagnostic_band_would_be[branch=pooled] | changed | 'FAIL' | 'NO_REFERENCE' | str | str |
| axes/A_sensitivity_covariance_with_declared_curvature/zero_centred/diagnostic_band_would_be[branch=pooled] | changed | 'PASS' | 'NO_REFERENCE' | str | str |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/empirical_centred[diagnostic_NOT_a_governing_test]/diagnostic_band_would_be[branch=pooled] | changed | 'FAIL' | 'NO_REFERENCE' | str | str |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/model_centred[mu_bonly  b_k*s^2]/diagnostic_band_would_be[branch=pooled] | changed | 'FAIL' | 'NO_REFERENCE' | str | str |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/zero_centred/diagnostic_band_would_be[branch=pooled] | changed | 'PASS' | 'NO_REFERENCE' | str | str |

### C1 — DOC_STRING (12 entries)

> Estimator documentation text revised to state the variance/standard-error distinction and that the naive binomial now uses the reference probability; no measurement stored in these nodes.

| path | kind | old | new | old_type | new_type |
| --- | --- | --- | --- | --- | --- |
| S7_independence_and_tolerance/estimators/band_predeclared_2sd | only_in_new | *(absent)* | 'reference +- 2 se_predeclared; PROPOSAL ONLY' | ABSENT | str |
| S7_independence_and_tolerance/estimators/cluster_variance_ratio | only_in_new | *(absent)* | 'variance_design_effect/k' | ABSENT | str |
| S7_independence_and_tolerance/estimators/deff_status | only_in_new | *(absent)* | "ESTIMABLE / NOT_ESTIMABLE / NO_REFERENCE -- separate from the outcome, because 'the band would say X' and 'the factor exists' are different questions" | ABSENT | str |
| S7_independence_and_tolerance/estimators/design_effect | changed | 'sd(coverage)/naive' | 'v4 key name RETAINED, same value and same type as se_inflation_factor (a standard-error inflation factor).  It is NOT a survey design effect, which is a VARIANCE ratio -- that quantity is published as variance_design_effect' | str | str |
| S7_independence_and_tolerance/estimators/intracluster_correlation | only_in_new | *(absent)* | '(variance_design_effect - 1)/(k - 1), k = the number of indicators per draw (32 for near-null/strong, 64 for pooled)' | ABSENT | str |
| S7_independence_and_tolerance/estimators/naive | changed | 'sqrt(p (1-p)/(4000*32)), p = coverage' | 'sqrt(p_ref (1-p_ref)/(4000*32)), p_ref = the REFERENCE, never the observed coverage; null when the component has no reference (pooled).  v4 used p = coverage, which put the observation on both sides and made a cell with sd(Y) = 0 read as 0/0' | str | str |
| S7_independence_and_tolerance/estimators/near_null_reference | only_in_new | *(absent)* | "NEAR_NULL_REFERENCE_V5 = the S8 bridge median float(np.median(s8_p['A_sens'])), which REPLACES the pure-quadratic closed form for the near-null component of every axis" | ABSENT | str |
| S7_independence_and_tolerance/estimators/outcome | only_in_new | *(absent)* | 'one of PASS / FAIL / DEGENERATE / NOT_APPLICABLE / NO_REFERENCE; PASS and FAIL exist only for the strong branch, because a preregistration names one branch' | ABSENT | str |
| S7_independence_and_tolerance/estimators/se_inflation_factor | only_in_new | *(absent)* | 'sd(coverage)/naive_binomial -- the factor by which the clustered sd exceeds the binomial standard error.  A ratio of STANDARD ERRORS, not a variance ratio' | ABSENT | str |
| S7_independence_and_tolerance/estimators/se_predeclared | only_in_new | *(absent)* | 'se_inflation_factor * naive_binomial' | ABSENT | str |
| S7_independence_and_tolerance/estimators/variance_design_effect | only_in_new | *(absent)* | 'se_inflation_factor**2; null when not estimable' | ABSENT | str |
| S7_independence_and_tolerance/estimators/z_predeclared | only_in_new | *(absent)* | '(coverage - reference)/se_predeclared' | ABSENT | str |

### C2 — REFERENCE_MOVED (3 entries)

> The near-null reference moved from the closed-form pure-quadratic limit to the S8 simulated median of the exact model coverage; the late-firing equality assert passed in the real run and the value is corroborated at s8_exact_model_coverage/cubic/A_sens/p/median.

| path | kind | old | new | old_type | new_type |
| --- | --- | --- | --- | --- | --- |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/reference | changed | 0.8797616593431027 | 0.8797735417416143 | float | float |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/reference | changed | 0.8797616593431027 | 0.8797735417416143 | float | float |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/near-null(j=0)/reference | changed | 0.8797616593431027 | 0.8797735417416143 | float | float |

### C3 — BAND_NEARNULL (6 entries)

> Band endpoints translate with the reference: the interval is centred on the reference, so a moved reference moves both endpoints by the same amount; width is unchanged.

| path | kind | old | new | old_type | new_type |
| --- | --- | --- | --- | --- | --- |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/band_2sd_proposal_only[0] | changed | 0.8797616593431027 | 0.8797735417416143 | float | float |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/band_2sd_proposal_only[1] | changed | 0.8797616593431027 | 0.8797735417416143 | float | float |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/band_2sd_proposal_only[0] | changed | 0.8697227304947142 | 0.8697346128932257 | float | float |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/band_2sd_proposal_only[1] | changed | 0.8898005881914912 | 0.8898124705900028 | float | float |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/near-null(j=0)/band_2sd_proposal_only[0] | changed | 0.8696988088909823 | 0.8697106912894939 | float | float |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/near-null(j=0)/band_2sd_proposal_only[1] | changed | 0.8898245097952231 | 0.8898363921937347 | float | float |

### C4 — NAIVE_PSRC (12 entries)

> The naive binomial uses the reference probability now, not the observed coverage; v4 put the observation on both sides of the ratio, which made a cell with sd(Y)=0 read as 0/0. Formula: sqrt(p_ref(1-p_ref)/(4000*32)).

| path | kind | old | new | old_type | new_type |
| --- | --- | --- | --- | --- | --- |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A-SENS/Sigma=cov_err+curvature/naive | changed | 0.000890664682407748 | 0.0009090347602033982 | float | float |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A/Sigma=cov_err/naive | only_in_new | *(absent)* | 0.0009090347602033982 | ABSENT | float |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-B/Sigma=c_emp/naive | changed | 0.0008937187111986363 | 0.0009090347602033982 | float | float |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/naive_binomial | changed | 0.0 | 0.0009090347602033982 | float | float |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/naive_binomial | changed | 0.0009374051301638368 | None | float | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/naive_binomial | changed | 0.001300040516588748 | 0.0013009032619203476 | float | float |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/naive_binomial | changed | 0.000890664682407748 | 0.0009090347602033982 | float | float |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/naive_binomial | changed | 0.0008130492944682324 | None | float | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/naive_binomial | changed | 0.0013004621108056486 | 0.0013009032619203476 | float | float |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/near-null(j=0)/naive_binomial | changed | 0.0008937187111986363 | 0.0009090347602033982 | float | float |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/pooled/naive_binomial | changed | 0.0008151265303780635 | None | float | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/strong(j=1)/naive_binomial | changed | 0.0013028093639106365 | 0.0013009032619203476 | float | float |

### C7 — CHI2_MOVED (5 entries)

> Consequence of C4: the z-score denominator changed. In the one cell with sd(Y)=0 the value is replaced by an explicit statement that no z exists.

| path | kind | old | new | old_type | new_type |
| --- | --- | --- | --- | --- | --- |
| S7_independence_and_tolerance/summary/5_z_vs_reference/near_null_chi2_1/AXIS-A-SENS/Sigma=cov_err+curvature | changed | 1.104306692598403 | 1.1019394283830615 | float | float |
| S7_independence_and_tolerance/summary/5_z_vs_reference/near_null_chi2_1/AXIS-A/Sigma=cov_err | changed | 'undefined (sd(coverage) = 0)' | 'null -- DEGENERATE: sd(Y) = 0, so no z exists' | str | str |
| S7_independence_and_tolerance/summary/5_z_vs_reference/near_null_chi2_1/AXIS-B/Sigma=c_emp | changed | 0.9215635627219941 | 0.9192019260131683 | float | float |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/z | changed | 1.104306692598403 | 1.1019394283830615 | float | float |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/near-null(j=0)/z | changed | 0.9215635627219941 | 0.9192019260131683 | float | float |

### C5 — DESIGN_EFFECT_NULL (13 entries)

> The cell has no reference and therefore no predeclared standard error; v4 published a factor computed with a single global inflation applied at the wrong cluster count, which a per-cell recalculation shows to be inadmissible. Null, not zero.

| path | kind | old | new | old_type | new_type |
| --- | --- | --- | --- | --- | --- |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A/Sigma=cov_err/se_inflation_factor | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A/Sigma=cov_err/variance_design_effect | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/se_inflation_factor | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/variance_design_effect | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/design_effect | changed | 3.903388224472336 | None | float | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/se_inflation_factor | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/variance_design_effect | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/design_effect | changed | 6.6795294050305944 | None | float | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/se_inflation_factor | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/variance_design_effect | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/pooled/design_effect | changed | 6.676319877893661 | None | float | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/pooled/se_inflation_factor | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/pooled/variance_design_effect | only_in_new | *(absent)* | None | ABSENT | NoneType |

### C6 — DESIGN_EFFECT_MOVED (19 entries)

> The factor is re-expressed against the reference-based naive; the numerator (sd of coverage) is unchanged, the denominator changed under C4.

| path | kind | old | new | old_type | new_type |
| --- | --- | --- | --- | --- | --- |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A-SENS/Sigma=cov_err+curvature/se_inflation_factor | only_in_new | *(absent)* | 5.521751910863305 | ABSENT | float |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A-SENS/Sigma=cov_err+curvature/variance_design_effect | only_in_new | *(absent)* | 30.48974416512256 | ABSENT | float |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-B/Sigma=c_emp/se_inflation_factor | only_in_new | *(absent)* | 5.53490960558471 | ABSENT | float |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-B/Sigma=c_emp/variance_design_effect | only_in_new | *(absent)* | 30.635224341993894 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/design_effect | changed | 5.629141707433378 | 5.6254085199849655 | float | float |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/se_inflation_factor | only_in_new | *(absent)* | 5.6254085199849655 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/variance_design_effect | only_in_new | *(absent)* | 31.64522101671944 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/design_effect | changed | 5.6356387800458 | 5.521751910863305 | float | float |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/se_inflation_factor | only_in_new | *(absent)* | 5.521751910863305 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/variance_design_effect | only_in_new | *(absent)* | 30.48974416512256 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/design_effect | changed | 5.629413478660289 | 5.627504480425057 | float | float |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/se_inflation_factor | only_in_new | *(absent)* | 5.627504480425057 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/variance_design_effect | only_in_new | *(absent)* | 31.668806677204092 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/near-null(j=0)/design_effect | changed | 5.629763775799372 | 5.53490960558471 | float | float |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/near-null(j=0)/se_inflation_factor | only_in_new | *(absent)* | 5.53490960558471 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/near-null(j=0)/variance_design_effect | only_in_new | *(absent)* | 30.635224341993894 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/strong(j=1)/design_effect | changed | 5.628911242559855 | 5.6371588034943745 | float | float |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/strong(j=1)/se_inflation_factor | only_in_new | *(absent)* | 5.6371588034943745 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/strong(j=1)/variance_design_effect | only_in_new | *(absent)* | 31.77755937581413 | ABSENT | float |

### C10 — STRUCT_RESTRUCTURE (6 entries)

> A summary node was promoted from a free-text string to a structured record so that its fields can be validated; the information is not lost, it is decomposed.

| path | kind | old | new | old_type | new_type |
| --- | --- | --- | --- | --- | --- |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A/Sigma=cov_err | only_in_old | 'coverage 0, sd(Y) 0, naive 0, ratio undefined' | *(absent)* | str | ABSENT |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A/Sigma=cov_err/deff_status | only_in_new | *(absent)* | 'NOT_ESTIMABLE' | ABSENT | str |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A/Sigma=cov_err/outcome | only_in_new | *(absent)* | 'DEGENERATE' | ABSENT | str |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A/Sigma=cov_err/reason | only_in_new | *(absent)* | 'Insufficient coverage events for a reliable cluster variance estimate' | ABSENT | str |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A/Sigma=cov_err/sd_coverage | only_in_new | *(absent)* | 0.0 | ABSENT | float |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A/Sigma=cov_err/supersedes | only_in_new | *(absent)* | "the v4 string 'coverage 0, sd(Y) 0, naive 0, ratio undefined' -- the naive sd was 0 only because it was built from the observed coverage; against the reference it exists, but sd(Y) = 0 makes the cell DEGENERATE, so no factor is published" | ABSENT | str |

### C12 — UNEXPLAINED (111 entries)

> UNEXPLAINED - needs investigation

| path | kind | old | new | old_type | new_type |
| --- | --- | --- | --- | --- | --- |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A-SENS/Sigma=cov_err+curvature/deff_status | only_in_new | *(absent)* | 'ESTIMABLE' | ABSENT | str |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A-SENS/Sigma=cov_err+curvature/design_effect | only_in_old | 5.6356387800458 | *(absent)* | float | ABSENT |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A-SENS/Sigma=cov_err+curvature/outcome | only_in_new | *(absent)* | 'NOT_APPLICABLE' | ABSENT | str |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-B/Sigma=c_emp/deff_status | only_in_new | *(absent)* | 'ESTIMABLE' | ABSENT | str |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-B/Sigma=c_emp/design_effect | only_in_old | 5.629763775799372 | *(absent)* | float | ABSENT |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-B/Sigma=c_emp/outcome | only_in_new | *(absent)* | 'NOT_APPLICABLE' | ABSENT | str |
| S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/reference | only_in_new | *(absent)* | 'NEAR_NULL_REFERENCE_V5 = the S8 bridge median, NOT the pure-quadratic closed form (the v4 reference)' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/band_predeclared_2sd | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/cluster_variance_ratio | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/coverage_events | only_in_new | *(absent)* | 0 | ABSENT | int |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/deff_status | only_in_new | *(absent)* | 'NOT_ESTIMABLE' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/design_effect_note | only_in_new | *(absent)* | 'design_effect == se_inflation_factor == sd(coverage)/sqrt(p_ref(1-p_ref)/(n*k)) with p_ref the REFERENCE, not the observed coverage; it is a STANDARD-ERROR INFLATION FACTOR, not a variance ratio -- for the latter see variance_design_effect = design_effect**2' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/intracluster_correlation | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/outcome | only_in_new | *(absent)* | 'DEGENERATE' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/reason | only_in_new | *(absent)* | 'Insufficient coverage events for a reliable cluster variance estimate' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/se_predeclared | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/z_predeclared | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/band_predeclared_2sd | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/cluster_variance_ratio | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/coverage_events | only_in_new | *(absent)* | 87486 | ABSENT | int |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/deff_status | only_in_new | *(absent)* | 'NO_REFERENCE' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/design_effect_note | only_in_new | *(absent)* | 'design_effect == se_inflation_factor == sd(coverage)/sqrt(p_ref(1-p_ref)/(n*k)) with p_ref the REFERENCE, not the observed coverage; it is a STANDARD-ERROR INFLATION FACTOR, not a variance ratio -- for the latter see variance_design_effect = design_effect**2' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/intracluster_correlation | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/outcome | only_in_new | *(absent)* | 'NO_REFERENCE' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/reason | only_in_new | *(absent)* | 'no valid reference exists for the pooled component' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/se_predeclared | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/pooled/z_predeclared | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/band_predeclared_2sd[0] | only_in_new | *(absent)* | 0.6680637754134341 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/band_predeclared_2sd[1] | only_in_new | *(absent)* | 0.6973362245865659 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/cluster_variance_ratio | only_in_new | *(absent)* | 0.9889131567724825 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/coverage_events | only_in_new | *(absent)* | 87486 | ABSENT | int |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/deff_status | only_in_new | *(absent)* | 'ESTIMABLE' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/design_effect_note | only_in_new | *(absent)* | 'design_effect == se_inflation_factor == sd(coverage)/sqrt(p_ref(1-p_ref)/(n*k)) with p_ref the REFERENCE, not the observed coverage; it is a STANDARD-ERROR INFLATION FACTOR, not a variance ratio -- for the latter see variance_design_effect = design_effect**2' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/intracluster_correlation | only_in_new | *(absent)* | 0.988555516668369 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/outcome | only_in_new | *(absent)* | 'PASS' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/reason | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/se_predeclared | only_in_new | *(absent)* | 0.007318112293282956 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/z_predeclared | only_in_new | *(absent)* | 0.10718269528605215 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/band_predeclared_2sd[0] | only_in_new | *(absent)* | 0.8697346128932257 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/band_predeclared_2sd[1] | only_in_new | *(absent)* | 0.8898124705900028 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/cluster_variance_ratio | only_in_new | *(absent)* | 0.95280450516008 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/coverage_events | only_in_new | *(absent)* | 113319 | ABSENT | int |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/deff_status | only_in_new | *(absent)* | 'ESTIMABLE' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/design_effect_note | only_in_new | *(absent)* | 'design_effect == se_inflation_factor == sd(coverage)/sqrt(p_ref(1-p_ref)/(n*k)) with p_ref the REFERENCE, not the observed coverage; it is a STANDARD-ERROR INFLATION FACTOR, not a variance ratio -- for the latter see variance_design_effect = design_effect**2' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/intracluster_correlation | only_in_new | *(absent)* | 0.9512820698426632 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/outcome | only_in_new | *(absent)* | 'NOT_APPLICABLE' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/reason | only_in_new | *(absent)* | 'the preregistered band names the strong branch, so no PASS/FAIL is issued for the near-null direction' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/se_predeclared | only_in_new | *(absent)* | 0.005019464424194281 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/near-null(j=0)/z_predeclared | only_in_new | *(absent)* | 1.1019394283830615 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/band_predeclared_2sd | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/cluster_variance_ratio | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/coverage_events | only_in_new | *(absent)* | 200756 | ABSENT | int |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/deff_status | only_in_new | *(absent)* | 'NO_REFERENCE' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/design_effect_note | only_in_new | *(absent)* | 'design_effect == se_inflation_factor == sd(coverage)/sqrt(p_ref(1-p_ref)/(n*k)) with p_ref the REFERENCE, not the observed coverage; it is a STANDARD-ERROR INFLATION FACTOR, not a variance ratio -- for the latter see variance_design_effect = design_effect**2' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/intracluster_correlation | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/outcome | only_in_new | *(absent)* | 'NO_REFERENCE' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/reason | only_in_new | *(absent)* | 'no valid reference exists for the pooled component' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/se_predeclared | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/pooled/z_predeclared | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/band_predeclared_2sd[0] | only_in_new | *(absent)* | 0.6680583221298874 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/band_predeclared_2sd[1] | only_in_new | *(absent)* | 0.6973416778701126 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/cluster_variance_ratio | only_in_new | *(absent)* | 0.9896502086626279 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/coverage_events | only_in_new | *(absent)* | 87437 | ABSENT | int |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/deff_status | only_in_new | *(absent)* | 'ESTIMABLE' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/design_effect_note | only_in_new | *(absent)* | 'design_effect == se_inflation_factor == sd(coverage)/sqrt(p_ref(1-p_ref)/(n*k)) with p_ref the REFERENCE, not the observed coverage; it is a STANDARD-ERROR INFLATION FACTOR, not a variance ratio -- for the latter see variance_design_effect = design_effect**2' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/intracluster_correlation | only_in_new | *(absent)* | 0.9893163444259384 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/outcome | only_in_new | *(absent)* | 'PASS' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/reason | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/se_predeclared | only_in_new | *(absent)* | 0.007320838935056327 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-A-SENS / Sigma=cov_err+curvature/strong(j=1)/z_predeclared | only_in_new | *(absent)* | 0.054851978518076515 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/near-null(j=0)/band_predeclared_2sd[0] | only_in_new | *(absent)* | 0.8697106912894939 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/near-null(j=0)/band_predeclared_2sd[1] | only_in_new | *(absent)* | 0.8898363921937347 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/near-null(j=0)/cluster_variance_ratio | only_in_new | *(absent)* | 0.9573507606873092 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/near-null(j=0)/coverage_events | only_in_new | *(absent)* | 113203 | ABSENT | int |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/near-null(j=0)/deff_status | only_in_new | *(absent)* | 'ESTIMABLE' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/near-null(j=0)/design_effect_note | only_in_new | *(absent)* | 'design_effect == se_inflation_factor == sd(coverage)/sqrt(p_ref(1-p_ref)/(n*k)) with p_ref the REFERENCE, not the observed coverage; it is a STANDARD-ERROR INFLATION FACTOR, not a variance ratio -- for the latter see variance_design_effect = design_effect**2' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/near-null(j=0)/intracluster_correlation | only_in_new | *(absent)* | 0.9559749787739966 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/near-null(j=0)/outcome | only_in_new | *(absent)* | 'NOT_APPLICABLE' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/near-null(j=0)/reason | only_in_new | *(absent)* | 'the preregistered band names the strong branch, so no PASS/FAIL is issued for the near-null direction' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/near-null(j=0)/se_predeclared | only_in_new | *(absent)* | 0.005031425226060183 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/near-null(j=0)/z_predeclared | only_in_new | *(absent)* | 0.9192019260131683 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/pooled/band_predeclared_2sd | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/pooled/cluster_variance_ratio | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/pooled/coverage_events | only_in_new | *(absent)* | 200365 | ABSENT | int |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/pooled/deff_status | only_in_new | *(absent)* | 'NO_REFERENCE' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/pooled/design_effect_note | only_in_new | *(absent)* | 'design_effect == se_inflation_factor == sd(coverage)/sqrt(p_ref(1-p_ref)/(n*k)) with p_ref the REFERENCE, not the observed coverage; it is a STANDARD-ERROR INFLATION FACTOR, not a variance ratio -- for the latter see variance_design_effect = design_effect**2' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/pooled/intracluster_correlation | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/pooled/outcome | only_in_new | *(absent)* | 'NO_REFERENCE' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/pooled/reason | only_in_new | *(absent)* | 'no valid reference exists for the pooled component' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/pooled/se_predeclared | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/pooled/z_predeclared | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/strong(j=1)/band_predeclared_2sd[0] | only_in_new | *(absent)* | 0.6680332034491423 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/strong(j=1)/band_predeclared_2sd[1] | only_in_new | *(absent)* | 0.6973667965508576 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/strong(j=1)/cluster_variance_ratio | only_in_new | *(absent)* | 0.9930487304941915 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/strong(j=1)/coverage_events | only_in_new | *(absent)* | 87162 | ABSENT | int |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/strong(j=1)/deff_status | only_in_new | *(absent)* | 'ESTIMABLE' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/strong(j=1)/design_effect_note | only_in_new | *(absent)* | 'design_effect == se_inflation_factor == sd(coverage)/sqrt(p_ref(1-p_ref)/(n*k)) with p_ref the REFERENCE, not the observed coverage; it is a STANDARD-ERROR INFLATION FACTOR, not a variance ratio -- for the latter see variance_design_effect = design_effect**2' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/strong(j=1)/intracluster_correlation | only_in_new | *(absent)* | 0.9928244959940041 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/strong(j=1)/outcome | only_in_new | *(absent)* | 'PASS' | ABSENT | str |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/strong(j=1)/reason | only_in_new | *(absent)* | None | ABSENT | NoneType |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/strong(j=1)/se_predeclared | only_in_new | *(absent)* | 0.007333398275428836 | ABSENT | float |
| S7_independence_and_tolerance/tolerance/AXIS-B (EXPLORATORY) / Sigma=c_emp/strong(j=1)/z_predeclared | only_in_new | *(absent)* | -0.23820811776348988 | ABSENT | float |
| axes/A_model_covariance_eigenbasis_GOVERNED/empirical_centred[diagnostic_NOT_a_governing_test]/classification | only_in_new | *(absent)* | 'NOT_NEAR_NULL_DOMINATED' | ABSENT | str |
| axes/A_model_covariance_eigenbasis_GOVERNED/model_centred[mu_bonly  b_k*s^2]/classification | only_in_new | *(absent)* | 'NOT_NEAR_NULL_DOMINATED' | ABSENT | str |
| axes/A_model_covariance_eigenbasis_GOVERNED/zero_centred/classification | only_in_new | *(absent)* | 'NOT_NEAR_NULL_DOMINATED' | ABSENT | str |
| axes/A_sensitivity_covariance_with_declared_curvature/empirical_centred[diagnostic_NOT_a_governing_test]/classification | only_in_new | *(absent)* | 'NEAR_NULL_DOMINATED' | ABSENT | str |
| axes/A_sensitivity_covariance_with_declared_curvature/model_centred[mu_bonly  b_k*s^2]/classification | only_in_new | *(absent)* | 'NEAR_NULL_DOMINATED' | ABSENT | str |
| axes/A_sensitivity_covariance_with_declared_curvature/zero_centred/classification | only_in_new | *(absent)* | 'NEAR_NULL_DOMINATED' | ABSENT | str |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/empirical_centred[diagnostic_NOT_a_governing_test]/classification | only_in_new | *(absent)* | 'NEAR_NULL_DOMINATED' | ABSENT | str |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/model_centred[mu_bonly  b_k*s^2]/classification | only_in_new | *(absent)* | 'NEAR_NULL_DOMINATED' | ABSENT | str |
| axes/B_empirical_residual_covariance_eigenbasis_EXPLORATORY/zero_centred/classification | only_in_new | *(absent)* | 'NEAR_NULL_DOMINATED' | ABSENT | str |

## 6. The C12 bucket (111 entries) — breakdown and suggested mapping

C12 is the fallback: *no supplied rationale matches*. Nothing here has been given a made-up category.

| leaf key | kind | n | example path |
| --- | --- | --- | --- |
| deff_status | only_in_new | 11 | S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A-SENS/Sigma=cov_err+curvature/deff_status |
| outcome | only_in_new | 11 | S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A-SENS/Sigma=cov_err+curvature/outcome |
| band_predeclared_2sd[] | only_in_new | 10 | S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/strong(j=1)/band_predeclared_2sd[0] |
| classification | only_in_new | 9 | axes/A_model_covariance_eigenbasis_GOVERNED/empirical_centred[diagnostic_NOT_a_governing_test]/classification |
| cluster_variance_ratio | only_in_new | 9 | S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/cluster_variance_ratio |
| coverage_events | only_in_new | 9 | S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/coverage_events |
| design_effect_note | only_in_new | 9 | S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/design_effect_note |
| intracluster_correlation | only_in_new | 9 | S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/intracluster_correlation |
| reason | only_in_new | 9 | S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/reason |
| se_predeclared | only_in_new | 9 | S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/se_predeclared |
| z_predeclared | only_in_new | 9 | S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/z_predeclared |
| band_predeclared_2sd | only_in_new | 4 | S7_independence_and_tolerance/tolerance/AXIS-A / Sigma=cov_err (first-order, no curvature block)/near-null(j=0)/band_predeclared_2sd |
| design_effect | only_in_old | 2 | S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/AXIS-A-SENS/Sigma=cov_err+curvature/design_effect |
| reference | only_in_new | 1 | S7_independence_and_tolerance/summary/4_near_null_sd_and_design_effect/reference |

**Suggested mapping — SUGGESTION ONLY, needs TE approval before it is applied (it is NOT applied anywhere in this manifest):**

| C12 leaf group | suggested home | why |
| --- | --- | --- |
| `se_predeclared`, `z_predeclared`, `band_predeclared_2sd` in tolerance cells | new category, or C4+C6 knock-on | predeclared-denominator quantities that exist only in v5; they are arithmetic consequences of the new `naive_binomial` (C4) and `se_inflation_factor` (C6), but neither rule matches their key name |
| `coverage_events`, `intracluster_correlation`, `cluster_variance_ratio`, `design_effect_note`, `deff_status`, `outcome`, `reason` | new category: v5 publishing schema | new per-cell fields added by the v5 report schema; not a value change to a v4 field, so no v4-anchored rationale can cover them |
| `axes/.../classification` and the three `*_band_would_be` keys | new category: axis classification | a new axes-level block; no v4 counterpart at all |
| `summary/4_/…/design_effect` (only_in_old, numeric) | C6 with a rename | the key was renamed to `se_inflation_factor`; C5/C6 are written to require a same-key counterpart on the other side, so the v4 side matches nothing |
| `summary/4_/reference` (doc string), `summary/4_/…/supersedes` | C1/C2 or C10 extension | documentation/structural text introduced by the v5 schema |

---

### Appendix — build integrity

| check | result |
| --- | --- |
| input byte sizes + md5 identical to the verified probe | PASS |
| leaf census == 1048 both / 54 changed / 149 only_in_new / 3 only_in_old | PASS (1048/54/149/3) |
| category split of the 54 CHANGED == hand-computed expectation | PASS |
| flip set == 18 with 9/7/2 transitions | PASS |
| sum of all entries == changed + only_in_old + only_in_new | PASS (206) |
| Section A flip set == 27 leaves (18 changed + 9 unchanged) | PASS |
| outputs written | `c12_v4_to_v5_delta_manifest.json` (98819 bytes, md5 `102379c3af30acc4e7761c3906d048fd`) and `c12_v5_delta_manifest_for_te.md` (md5 in the handing-over message) |

