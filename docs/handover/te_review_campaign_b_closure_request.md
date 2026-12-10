# TE review request -- the Campaign B closure and historical refit package: ten rulings sought on what the record may and may not be used to say

| field | value |
|---|---|
| status | **AWAITING RULING.** Ten requests, R1 to R10, section 12. Nothing in this package is authorised by it; it asks. |
| revision | Revision 1, written against `33a4e8d` (the Rule 23 commit). Section 14. |
| governing input | `docs/analysis/campaign_b_closure_record.md` (234 lines, 20,035 B, sha256 `96f8511f...`, truncated -- the full digest is not recorded in any artefact that survives; see section 2) committed as part of `3af832b726c7adb16fccd84dd129e3977577fb6b`, 3 files, +486 / -2. |
| ruling answered | `te_ruling_refit_20261211`, second round, recorded verbatim in `.thoughtmachine/working_docs/session_state_q3_q5.json`: "**ACCEPT WITH CONDITIONS. A frequency-normalised historical refit is now authorized.**" Its four authorised deliverables are all now on disk; this document asks what the fourth of them, and the refit's own numbers, may be used to conclude. |
| authorising ruling | The same ruling's `I authorize:` list, items 1 to 4: closure record, historical frequency-normalised refit of the eight surviving log-reported beta values, a separate account of the shared-estimator limitation, and preparation of a new locked pre-registration. |
| what the ruling withholds | New solves: "I do **not** authorize new solves under this ruling." And the description of the refit as "a recovered measurement campaign or as an independently validated clearance result". |
| building on | `docs/analysis/campaign_b_provenance_recovery.md` (207 lines, 27,268 B, sha256 `c3a1560fc8db95274b991c25e209847c6e1b156599fc58f77b7981df3f85c681`) -- carried forward, MODIFIED by the same commit. `docs/design/completeness_claim.md` (349 lines, 22,840 B, sha256 `b4a28a56c62a3a66af8d9c7610090923685a8007cf988130da4d6f06e874c5c5`) -- carried forward, read at `33a4e8d`. |
| questions answered | Q2 (`docs/Q2_ESTIMATOR_BENCHMARK.md`, 206 lines) and Q3 (`docs/Q3_WINDOWED_REFIT.md`, 236 lines) are both answered, and they contradict each other. Section 11 is the request that follows from that. |
| carried forward | The shared-estimator limitation of the closure record's section 6; the seven requirements of its section 7; the three structural defects of its section 7; the capacity wall of `completeness_claim.md` section 9 items 5 and 6. |
| labels | `CODE`, `ALGEBRA`, `MODEL/SYNTHETIC`, `MEASURED`. `MEASURED` appears only as a statement of absence. |

## 0. What this package is

This is a request to theory review. It reports what the closure commit contains, verifies the parts of it that are verifiable inside the repository, and asks ten rulings on what the Campaign B numbers may now be used to say and what they may not. It runs no solves, computes no new physics, and changes no file other than this one. Every number in it is either quoted from a committed artefact with a path and a line, or is arithmetic on such a number with the arithmetic shown.

It has three findings and one contradiction. The findings are the ones the closure record raised and did not close: the null verdict (section 6), the fact that eight surviving runs are not eight independent measurements (section 7), and the retention rule that allowed the arrays to be lost in the first place (section 8). The contradiction is between Q2 and Q3, which rank the same three estimators in opposite order and are both committed (section 11). The contradiction is the most important thing in the package because the closure record's section 3 and the refit's whole interpretation depend on which ranking is operative.

Labels. `CODE` means read from source at a named line and reproduced here. `ALGEBRA` means derived from other numbers in this document with the operation shown. `MODEL/SYNTHETIC` means it is a property of a synthetic benchmark or a model, not of a field. `MEASURED` is used only to say that no measurement exists.

## 1. What Campaign B was

Campaign B was a clearance study: eight solves of the same strip geometry at the same configured frequency with the lateral clearance, the near-port extent, the far-end absorber and the mesh varied between them. The point of the study was the Q1/Q3 question -- whether `eps_eff` depends on the distance from the strip to the side boundary, and whether that dependence plateaus at some clearance large enough to be called converged.

The eight producing runs and their configurations, read from the closure record's Table A (section 4, lines 79 to 86). Columns are: name, (n_clean, pml cells, n_win, ny, nz), then the `loss_fit` stage's `beta` and `eps_eff`, then the `loss_fit_two` stage's `beta` and `eps_eff`, then the two-stage difference in ppm (`CODE`, quoted):

| run | (n_clean, pml, n_win, ny, nz) | beta1 | eps1 | beta2 | eps2 | d_eps ppm |
|---|---|---|---|---|---|---|
| stripw-8 | (8, -, 18, 56, 33) | 123.12608612401942 | 1.016189178 | 123.12244041691741 | 1.016129001 | -59.22 |
| stripw-16 | (16, -, 18, 64, 33) | 123.08190932203452 | 1.015460106 | 123.07762543460807 | 1.015389420 | -69.61 |
| stripw-24 | (24, -, 18, 72, 33) | 123.05739124160782 | 1.015055584 | 123.05280171083758 | 1.014979871 | -74.59 |
| stripw-12-pml12 | (12, 12, 18, 72, 33) | 122.9472899242772 | 1.013240025 | 122.94782089200802 | 1.013248777 | +8.64 |
| stripw-12-nc24 | (12, 6, 24, 72, 33) | 122.60196100704633 | 1.007556131 | 122.59860262386037 | 1.007500933 | -54.78 |
| stripw-12-nc30 | (12, 6, 30, 84, 33) | 122.46032975587906 | 1.005229594 | 122.45733988628095 | 1.005180509 | -48.83 |
| pec-sidewall-nc18 | (12, 6, 18, 48, 33) | 122.26007898706426 | 1.001944719 | 122.26146636331683 | 1.001967459 | +22.70 |
| mesh-k12-nc18 | (12, 6, 18, 120, 66) | 123.07059259380901 | 1.015273382 | 123.06632791609292 | 1.015203020 | -69.30 |

The control row, Table B (lines 88 to 92), is `homog-fill-box60`, (12, 6, -, 60, 33): beta1 257.1279497014513, eps1 4.431726907, beta2 257.12453243282835, eps2 4.431609111, d_eps -26.58 ppm. The control is a homogeneous fill configured at `eps_r` = 4.4, so it is the one row whose truth is known independently of the fit.

What survives of Campaign B is `MANIFEST.json` and `run.log` per solve directory and nothing else. Every station array was written under `temp/`, and `temp/` is ignored at `.gitignore:36`; every `*.npz` dump is ignored at `.gitignore:66`. The repository itself states the consequence at `.gitignore:86-87`: "campaign B (2026-11) wrote every array to the ignored temp/ scratch path with a blanket *.npz rule in force, so nothing but MANIFEST.json and run.log remains". `docs/Q3_WINDOWED_REFIT.md` section 10 states the same limit from the other side: "Campaign B stores only scalars ... so none of this can be re-derived for Campaign B from what is on disk."

## 2. What was committed and the verdict

The commit is `3af832b726c7adb16fccd84dd129e3977577fb6b`: three files, +486 / -2.

| path | lines | bytes | sha256 |
|---|---|---|---|
| `docs/analysis/campaign_b_closure_record.md` | 234 | 20,035 | `96f8511f...` (truncated in the source; see below) |
| `tools/host/box/campaign_b_refit.py` | 250 | 11,339 | `7777a225...` (truncated) |
| `docs/analysis/campaign_b_provenance_recovery.md` (MOD) | 207 | 27,268 | `c3a1560fc8db95274b991c25e209847c6e1b156599fc58f77b7981df3f85c681` |

The two truncated digests are a defect in the record and are reported rather than repaired here: the closure record's section 10 records the first two hashes truncated and the third in full, and no other artefact carries the complete values. `docs/analysis/campaign_b_closure_record.md` and `tools/host/box/campaign_b_refit.py` can therefore be identified by line count and byte count only, which the closure record's own section 10 already flags as `UNVERIFIED` for commits `48be991` and `6201c60` ("no git in container"). This document does not close that gap and asks for no ruling on it; it is listed so that a reviewer does not mistake line and byte counts for integrity.

The verdict of the first ruling, which the closure record reproduces verbatim at line 13, is:

> HISTORICAL COMPUTATIONAL RESULTS PRESERVED. RAW NUMERICAL EVIDENCE LOST. QUANTITATIVE CLEARANCE CONCLUSION NOT ADMITTED.

The second ruling -- the one this package is written under -- accepts the frequency evidence and authorises the refit (line 37 of the closure record):

> ACCEPT WITH CONDITIONS. A frequency-normalised historical refit is now authorized.

The closure record's line 17 records the characterisation that both rulings rest on: the loss is a loss of evidence, not a proof that the calculations were wrong. The eight runs remain `PRESERVED IN LOGS`; the arrays are `LOST`; the clearance plateau is `NOT ESTABLISHED`; independent estimator validation is `NOT ESTABLISHED`; C9 remains `OPEN`.

## 3. The accepted frequency and unit correction

The frequency is established from two source facts and the run logs. `tools/host/box/trackA_energy.py:91` is, verbatim, `F0 = 5.827786408327289e9      # tone frequency of the audit's own phasor` (`CODE`). `tools/host/box/boxstudy.py:1070` passes it through unchanged, `cell=cell, dt=cell_dt, f0=float(T.F0),` (`CODE`). All eight producing logs print the resolved configuration in a banner of the form `f0 = 5.827786408 GHz   (5827786408.327289 Hz, lambda0 = 51.4419 mm)`, and each log carries a tone line reporting the discrepancy between the configured `f0` and the dumped `plane_f`: zero at printed precision in seven runs and 1.833e-14 in the refined-mesh run (`CODE`, quoted in the closure record at lines 63 to 67).

The unit correction is a note for the record, not a dispute. The ruling writes the digits of the Hz literal and names the unit GHz: "I accept the configured frequency: **f_0 = 5.827786408327289 GHz**". The source literal is `5.827786408327289e9` Hz, which is 5.827786408 GHz. This document therefore states the frequency in hertz with the unit named -- `f_0 = 5.827786408327289e9 Hz` -- and propagates no factor of 1e9 into any computation. Every `eps_eff` in the refit uses `f_0 = 5.827786408327289e9 Hz`, and the arithmetic of section 4 shows it doing so.

Three distinctions must survive, and this document keeps them separate throughout:

1. What is established: the configured analysis frequency, and the frequency passed to the source.
2. What is not established: an independent field-level verification of the spectral content. That requires the arrays, and the arrays are lost.
3. What remains unverified: the accuracy of the logged propagation-constant estimates. The frequency is recovered; the `beta` values are still only what an estimator reported.

Every derived number in section 4 carries the label `LOG_REPORTED_CONFIG_NORMALISED`, as the ruling requires: historical computational results, not independently reprocessed field measurements.

## 4. The refit: method and why n_wave=1 is primary

The method, as executed by the committed script `tools/host/box/campaign_b_refit.py` (250 lines) and recorded in the closure record's section 4:

1. Parse the `beta` from the committed `run.log` for each run, from the `loss_fit=LineFit(...)` and `loss_fit_two=LineFit(...)` lines. The script reads the log rather than holding a table, so a hardcoded answer cannot be introduced without the self-check failing.
2. Take `c_0 = 299792458.0` m/s from `emfit/materials.py:77` (`CODE`), and `f_0` from the banner of section 3.
3. Compute `eps_eff = (beta * c_0 / (2 * pi * f_0))^2` (`ALGEBRA`; the definition is at `emfit/studies.py:4495`, which is why the operation is a normalisation and not a measurement).
4. Report the excess over unity as `1e6 * (eps_eff - 1)` in ppm, and report the two-stage difference `d_eps_ppm` between the `n_wave=1` and `n_wave=2` columns.

`k_0 = 2 * pi * f_0 / c_0 = 122.1413713289042` rad/m is printed for reference and is not used in any number.

The `n_wave=1` column is primary and the `n_wave=2` column is a sensitivity check, not an error bar. The reason is `CODE`: the study body at `emfit/studies.py:4444-4445` calls `fit_line` twice on the same station record,

    loss_fit     = fit_line(station_x, v_stations, n_wave=1)
    loss_fit_two = fit_line(station_x, v_stations, n_wave=2)

and the run logs carry both results. `n_wave=1` is the stage the downstream chain consumes; `n_wave=2` is the two-wave variant. Which one is primary is a question about the campaign's own contract, and the campaign's contract is the one-wave stage.

**Self-correction, recorded because it was made and would otherwise be invisible.** An earlier draft of this method recorded the two-wave column as being produced by "`fit_line(..., backward=...)`". That is wrong: `backward` is **not** a parameter of `fit_line`. The signature at `emfit/ports.py:1058` is `def fit_line(z, v, n_wave=1) -> LineFit`, three arguments and no reflection argument (`CODE`). `backward` is a **field of the returned `LineFit` dataclass**, declared at `emfit/ports.py:1049` and documented at `emfit/ports.py:1031` as "The same for the backward wave (zero at `n_wave=1`)", with `gamma` documented at line 1032 as "`backward / forward`, a reflection coefficient at `z`". `class LineFit` itself is at `emfit/ports.py:980`. So the reflection amplitude is an *output* of the two-wave fit, never an input to either stage. The correction does not change any number in the refit -- the script never passed it -- but it changes what the two-wave column means: `n_wave=2` is a fit that *measures* a backward wave, which is why `|Gamma|` values in `docs/Q3_WINDOWED_REFIT.md` section 4 are outputs and not settings.

The excess over unity, in ppm, `1e6 * (eps_eff - 1)`, both stages (`ALGEBRA` on Table A):

| run | n_wave=1 | n_wave=2 |
|---|---|---|
| stripw-8 | +16189 | +16129 |
| stripw-16 | +15460 | +15389 |
| stripw-24 | +15056 | +14980 |
| stripw-12-pml12 | +13240 | +13249 |
| stripw-12-nc24 | +7556 | +7501 |
| stripw-12-nc30 | +5230 | +5181 |
| pec-sidewall-nc18 | +1945 | +1967 |
| mesh-k12-nc18 | +15273 | +15203 |

The stage choice moves `eps_eff` by -74.6 to +22.7 ppm (`d_eps_ppm` column). The smallest excess in the table is +1945 ppm. The stage difference is therefore between 26 and 130 times smaller than the smallest effect it is being used to discuss, so **the stage choice is not load-bearing** for any conclusion at the 1e-3 level. This is the one robustness claim the refit supports unconditionally, and it is a claim about the estimator stage only -- it says nothing about whether the excess itself is physical.

The anti-hardcode check, described in the closure record at line 115: the script perturbs the parsed `beta` by +1.0 relative and re-runs; `eps_eff` moves 1.016189178 to 1.032762690 and `d_eps` moves -59.22 to -16106.01. The script prints `SELF-CHECK FAILED` and exits 1 if that does not happen. This is a positive demonstration that the pipeline is live, and it is the property Rule 23 asks for (section 9).

## 5. What the refit cannot support

The refit produces eight numbers with the label `LOG_REPORTED_CONFIG_NORMALISED`. It cannot support any of the following, and this list is offered as a proposed enumeration for the ruling rather than as a self-granted limit:

1. **No clearance conclusion.** The eight numbers are not admitted as quantitative evidence for the clearance question. The excess runs +16189 / +15460 / +15056 ppm over `n_clean` = 8 / 16 / 24, which is a monotone decrease, and +7556 / +5230 ppm over `n_clean` = 24 / 30. A reader who plots those will see a trend. The trend is not admissible, because the estimator that produced it is shared with Campaign A and unvalidated in either (closure record section 6), and because section 7 below shows the eight points are not eight independent measurements of the clearance.
2. **No plateau.** `n_clean` = 30 is the largest clearance solved and its excess is still +5230 ppm, still falling. The closure record's section 5 lists the confounds; the largest is that the near-port extent `n_win` co-varies with `n_clean` in the ladder (`n_win` 18, 24, 30 at `n_clean` 18, 24, 30), so "clearance" and "how much near-port field the fit saw" are not separated by the design.
3. **No absolute `eps_eff`.** Every value is normalised by the recovered frequency and by the estimator's `beta`. Q3 section 9 shows the choice of fitting window alone moves `eps_eff` by 2.85e-3, which is the same order as the excess. A statement at 1e-3 is not available.
4. **No recovered campaign.** The ruling's own words: the refit "must not be described as a recovered measurement campaign or as an independently validated clearance result".
5. **No field-level frequency verification.** That needs the arrays.

What the refit *does* support is narrower and worth stating precisely: it shows what one estimator, run once per configuration at one configured frequency, reported across eight configurations, with the estimator stage's own variation bounded at tens of ppm. That is a statement about the estimator's output, and it is admissible as such.

## 6. Finding A -- the verdict is null in every producing run

The verdict field is null in all eight producing runs. The control run's verdict is not null: it reads `measured 2.100669675`, `passed false` (`CODE`, quoted in the closure record section 7 at line 175 and in `docs/design/completeness_claim.md` line 327).

Read as a set, that is not eight passes and one failure. It is eight non-events and one event. The acceptance check that was supposed to adjudicate each producing run did not execute on any of them, because a check that ran and produced no verdict would have to be a check whose output is unconditionally null, and the control shows the field can carry a value. The one run that did produce a verdict produced a failing one.

The control is also the only absolute check Campaign B has, and it fails. `2.100669675` against a configured `eps_r` = 4.4 is a deficit of 2.299330325, or -52.26 % (`ALGEBRA`). The closure record notes the same row from the other side: the control's `eps_eff` sits +7210.7 ppm above 4.4 in the `n_wave=1` column and +7183.9 ppm in the `n_wave=2` column, printed but not gated. So the control records two different numbers for the same discrepancy -- a percent-scale one in the verdict field and a 0.7 %-scale one in the fit columns -- and nothing reconciles them, because the verdict is not tied to the fit. That reconciliation is not performed here and is not required by the closure; it is recorded because a reviewer deciding R2 will want to know that the control's own arithmetic is not closed.

This is instance 4 of `docs/design/completeness_claim.md` section 10, quoted there as "A verdict that is null in every producing run while the control is non-null (Campaign B)".

## 7. Finding B -- eight surviving runs are not eight measurements

The label "eight runs" is accurate and the label "eight measurements" would not be. Three independent reasons, each `CODE` from Table A and the run names:

1. **The clearance ladder has three distinct clearances, not eight.** `n_clean` takes the values 8, 12, 16, 24, 30 across the eight runs, and 12 appears three times (`stripw-12-pml12`, `stripw-12-nc24` and the control's neighbours). The runs that vary something other than clearance are `stripw-12-pml12` (far-end absorber moved to 12 cells), `stripw-12-nc24` and `stripw-12-nc30` (near-port extent, `n_win`, moved with `n_clean`), `pec-sidewall-nc18` (a PEC wall replaces the side absorber at the same nominal clearance) and `mesh-k12-nc18` (a refined mesh, `ny`/`nz` 120/66 against 72/33, at the same clearance as `stripw-12-nc24`). A clearance trend needs points that differ in clearance alone; the design does not provide eight of them.
2. **One estimator produced all eight.** Section 4 and the closure record section 6: `class LineFit` at `emfit/ports.py:980`, `def fit_line` at `:1058`, both stages from the single study body at `emfit/studies.py:4444-4445`. Agreement among the eight is not independent confirmation of any of them; a shared systematic error propagates into all eight identically and is invisible to a comparison among them.
3. **One solver, one frequency, one substrate configuration.** The frequency is one recovered constant for all eight (section 3), so no run is a check on another's frequency. The substrate is the same `H = 1.6e-3` m, `N_SUB = 6` in every run (`tools/host/box/trackA_energy.py:92-93`, `CODE`), so no run is a check on another's material.

What this finding is not: it is not an accusation that the eight runs were mis-executed. Each is a legitimate solve of its configuration. It is a statement about what the *set* can carry. A set of eight with three distinct clearances, one estimator and one frequency is a set that can describe; it cannot certify. The ruling's phrase for this is already in place -- "It can describe what that estimator reported across the clearance configurations. It cannot establish that the resulting propagation constants are unbiased or physically correct" -- and this finding is the mechanical enumeration behind that sentence.

## 8. Finding C -- the retention rule

The arrays were not lost to an accident. They were lost to a rule that permitted it, and the rule is still in force. Stated as the requirement it is, and quoted verbatim from the ruling's own list (`te_ruling_refit_20261211`, item 6 of seven):

> 6. Mandatory preservation of raw arrays, run logs, manifests and hashes.

and, from the same ruling, the structural form of the same requirement:

> The provenance defect must be fixed structurally. No numerical output should exist only in a log while its underlying data are written to an ignored scratch directory.

The first is a requirement on outcome. Neither states a mechanism, and the mechanism is where the loss happened: the requirement as stated is satisfied by any process that happens not to delete its output, and Campaign B's process was one that never produced committed output at all. The operative form proposed for the successor pre-registration is mechanical rather than hortatory, and is quoted here verbatim so that it can be ruled on as text and not as intent (spelling and quotation marks as given):

> Before any run is executed, a retention manifest is committed to the tree. The manifest lists every artifact the run will produce (dumps, logs, manifests, verifier output), each with a content-describing hash (sha256 of the expected output shape, or a post-run sha256 with a pre-run committed schema). The run may not be declared complete until every artifact in the retention manifest exists in the tree and matches its hash. Missing artifact = failed run, not "we'll find it later."

The rule has three properties the ruling's requirement 6 does not: the artifact list is fixed *before* the run rather than reconstructed after it, the hash is content-describing rather than a filename check, and completion is defined by the manifest rather than by the operator's belief that the run is finished.

Against that rule, the two rules that lost the data are `.gitignore:36`, which is `temp/` -- cited in the closure record as the exact line -- and `.gitignore:66`, which is `*.npz`. Under both, a write of the station record to `temp/*.npz` is doubly ignored, and no warning is produced: `git status` is clean, the run looks complete, and the loss is invisible until someone needs the field. That is the mechanism, and it is mechanical rather than careless.

The rule is still in force today, and that is the finding. `temp/` at `.gitignore:36` and `*.npz` at `.gitignore:66` are unamended at `33a4e8d`; the exemptions that exist (.gitignore:67-68 for `tests/data/*.npz`, :73 for the reference volume, :80 for the C6 mesh evidence) are enumerated fixtures, not a general retention path. So the same defect is available to the next campaign, and it will be taken up by default unless the pre-registration the ruling authorises item 4 for states a retention path that the ignore rules cannot swallow. This document does not propose the amendment; it asks (R4) whether the ruling wishes the retention rule to be enforced at the ignore-rule level, at the manifest level, or both, because those are different amounts of work and different failure modes.

## 9. The defect class

`docs/design/completeness_claim.md` section 10 names a class and records four instances of it, each caught by a different mechanism. Quoted from lines 315 to 330, condensed to the identifying facts:

1. A sweep keyed on a syntactic marker that is correct in the adjacent context, clearing a defect on two passes (C12 s3/s4). Caught by re-keying the sweep.
2. A ratchet with two arms where arm 1 masks arm 2's failure (A12): arm 1 (count <= 125) satisfied by 124 entries while arm 2 (docs/kb zero-tolerance) was red. Caught by unmasking the arm.
3. A "recovery" that is algebraic identity with the input (C6/Q1): `k0 = beta / sqrt((beta*c/omega)^2) = omega/c` returns its own input. Caught by an injection test.
4. A verdict null in every producing run while the control is non-null (Campaign B, section 6 above). Caught by a control run.

The rule, quoted verbatim from `docs/design/completeness_claim.md:334-337`:

> **Rule 23.** A null verdict is not a pass, and a null verdict in every producing
> run while the control produces a non-null verdict means the acceptance check did
> not execute on the producing runs. Every acceptance check must demonstrate (a) it
> ran on every producing record, (b) it produced a non-null outcome, (c) the
> outcome is preserved in the artifact. Null is a finding, not an absence of
> finding.

and its remedy, verbatim from line 340:

> The remedy is mechanical: **every check must demonstrate it ran on the data it claims to validate, with a non-null outcome, and the outcome must be preserved in the artifact.** A check that cannot be shown to have run is not a check.

The argument for calling it a class rather than four bugs is in the document and is accepted here: each instance was closed by a different mechanism, so no single mechanism would have caught all four, so the remedy cannot be a single mechanism. The common requirement is the three-part demonstration.

This package's own compliance with Rule 23 is stated so that it can be checked rather than trusted: the refit's self-check (section 4) is a positive demonstration that the parse is live -- it perturbs the input and requires the output to move, and it fails loudly if the output does not move. It does not satisfy Rule 23 for the *original* verdict field, which remains null and cannot now be re-run, because the data the check would have needed are gone.

## 10. Two capacity findings

Both are from `docs/design/completeness_claim.md` section 9, items 5 and 6, at `33a4e8d`, and both are `CODE` (measured byte counts against header budgets).

**Finding 1 -- ADR-011 (Rule 23) cannot be filed.** The registry layer is at 30,713 B against a 30,720 B cap; `docs/kb/REGISTRY/decisions.md` is at 24,564 B against its own 24,576 B budget; the index row alone lands at 24,641 B, which is 65 B over the per-file budget and 70 B over the layer cap (`ALGEBRA` on those figures). No wording of the entry fits, so the rule that names this defect class is the one artefact that cannot be recorded. The drafted ADR-011 is not filed and its identifier is not used anywhere. `total_ingest` is 64,851 B of 100,000 B, so the binding constraint is the registry layer allocation and not the global one -- which means the wall is a policy choice, not a storage limit, and raising the cap to fit the document it is complaining about is the same defect class one level up. That last sentence is the closure document's own, and it is adopted here.

**Finding 2 -- the register that `decisions.md` indexes does not exist.** `docs/kb/REGISTRY/decisions.md:15-20` names `docs/design/decision_register.md` as the authority it reconstructs, and that path is absent repo-wide; verified absent at `33a4e8d` (no such file). The ADR-004..ADR-010 bodies exist only inside `decisions.md` itself, and `docs/design/dispatch_log.md` exists but carries none of the ADR labels. This is the appearance of a record without a record -- the same family as section 9 above, one level up: section 9 is about checks that do not test, this is about an index whose authority is not there.

The two findings together are the reason Rule 23 has no mechanism behind it. Section 9 states the rule and section 10 states that the rule cannot be filed and that the record the rule belongs to points at an absent authority. A ruling that adopts the rule without ruling on the capacity wall leaves the rule unenforceable.

## 11. The Q2 contradiction

This is the section that needs a ruling, and it is the reason the package exists.

Two committed documents answer Q2 -- which `beta` estimator is admissible -- and they rank the same three estimators in **opposite order**. Both are on disk at `33a4e8d`.

`docs/Q2_ESTIMATOR_BENCHMARK.md` (206 lines), section 0 verdict table (`CODE`):

- `study_beta` = `fit_beta`, `n_wave=2`: bias -0.0 to -1.6 ppm at alpha <= 0.074, worst -23.7 ppm at alpha = 1.02. "**yes, for beta.**"
- `fit_line`, `n_wave=2`: "machine zero in alpha; beta exact to 0.0 in the selftest". "**yes** -- the reference estimator".
- `beta_far` = `fit_far` (`tools/host/c9/far_window.py:107`): "294 to 25596 ppm at alpha = 0; up to 31586 ppm at alpha = 1.02". "**no**".

`docs/Q3_WINDOWED_REFIT.md` (236 lines), section 0 verdict (`CODE`):

- "At the backward amplitudes the captures actually show (|Gamma| = 2e-5 ... 2.3e-4) the far-window estimator's beta bias is **<= 44 ppm** -- thirty times smaller than the gap it was accused of."
- "**The far window is the trustworthy one; `study_beta` is biased high by ~1426 ppm.**"

So Q2 disqualifies the forward-only estimator by 294 to 31586 ppm and Q3 admits it at <= 44 ppm; Q2 clears the lossless two-wave estimator at 1.6 ppm and Q3 reports it biased by 1426 ppm. Neither document is wrong on its own terms, and that is what makes the contradiction load-bearing rather than a typo.

The resolution is stated in Q3 itself and in `docs/analysis/c6_estimator_benchmark.md`, and it moves the question rather than answering it. Q3 section 6 says the earlier benchmark "sampled |Gamma| = 0.02 ... 0.2, two to three orders of magnitude above what the captures show" -- so Q2's disqualification of `beta_far` measures a region the captures do not occupy. Q3's own lowgam stage samples the region they do occupy and finds `FAR150` <= 44 ppm for beta. C6 then states the result that survives both: `docs/analysis/c6_estimator_benchmark.md:287-288`, "Q2 is now assessable, and the answer is: not an estimator defect; a model mismatch, measured at 2.97 % near the port and 2.4e-4 far from it" (`CODE`).

Three consequences follow, and they are what R6 asks about:

First, **the 1426 ppm is not an estimator bias and must not be quoted as one.** It is the near-port contamination of the whole-record fit, which C6 measures at 2.968 % per-station residual near the port against 2.4e-4 far from it. Q3's section 9 conclusion stands on the corrected reading: the window choice moves `eps_eff` by 2 * 1426e-6 = 2.85e-3 (`ALGEBRA`), which is larger than the excess the downstream argument is about, so no `eps_eff` statement at the 1e-3 level survives until the window is settled -- but the cause is the data, not the estimator.

Second, **Q3's errata already withdrew the one claim that would have settled the estimator ranking.** `docs/Q3_WINDOWED_REFIT.md:224` onward: "section 8 is WITHDRAWN". The errata withdraws the plateau claim because the values it rests on span 2.54 times their own noise floor and one of them is negative, and because "The machine-precision figure of <= 9e-16 belongs to LINE2_150, and `docs/analysis/c6_estimator_benchmark.md` has since shown that such exactness holds only inside the two-wave family, while the real capture sits 2.968 percent outside it." Section 9 of Q3 survives the errata; section 8 does not.

Third, **the decisive test is pre-registered and not executed.** `docs/analysis/c6_estimator_benchmark.md` section 4.7 (`:298-308`) predicts, on the real captures, that the residual `v(x) - model(x)` should "(a) be concentrated at small x and decay away from the port, and (b) NOT show a line at spatial frequency 2*beta", with the falsification stated: "If (b) fails, this conclusion is wrong and the reflection route is reopened." The document's last sentence on it is "This is TE part C, not yet executed." Until it is executed, the ranking of the three estimators is **undetermined between two committed documents**, and any downstream document that cites either Q2 or Q3 as settling it is citing a contradiction.

The operational form of the problem, which is what R6 asks: the closure record's section 4 refit uses `n_wave=1`. Q2 says the `n_wave=1`-family estimator (`study_beta`) is admissible for beta to 1.6 ppm over the plausible domain; Q3 and C6 say the same estimator is contaminated by 1426 ppm on the whole record and that the whole record is what Campaign B stores (scalars only -- Q3 section 10, quoted in section 1 above; Campaign B cannot be re-windowed at all). So the Campaign B refit is performed on the estimator that one committed document clears and two committed documents say is wrong by an amount larger than the effect. **That is the reason the refit's clearance trend in section 5 item 1 is not admissible, and it is the reason this package does not propose to fix the refit by re-running it: the fix requires station data Campaign B does not have.**

## 12. Requested rulings

Ten, each stated as a question with the packet it needs. None is a request for authorisation to compute a new solve; the ruling in force withholds new solves and this package does not seek to reopen that. R6 is the ruling most of the others depend on.

**R1 -- the unit of the accepted frequency.** The ruling writes: "I accept the configured frequency: **f_0 = 5.827786408327289 GHz**". The source literal at `tools/host/box/trackA_energy.py:91` is `5.827786408327289e9`, and the run logs print `f0 = 5.827786408 GHz   (5827786408.327289 Hz, lambda0 = 51.4419 mm)`. Does the ruling accept that the configured frequency be recorded and propagated as `f_0 = 5.827786408327289e9 Hz`, that is 5.827786408 GHz, on the ground that the digits given are the digits of the hertz literal and the unit name is a slip, so that no factor of 1e9 enters any computation? The packet is section 3.

**R2 -- the null verdict.** Does the ruling adopt the reading that the eight null verdicts in the producing runs are eight non-events and not eight passes; that Campaign B's acceptance check therefore did not execute on any producing run; and that the failing control verdict (`measured 2.100669675`, `passed false`) is the only adjudication the campaign carries? The packet is section 6 and instance 4 of `docs/design/completeness_claim.md` section 10.

**R3 -- the independence of the eight runs.** Does the ruling accept that the eight surviving runs are to be described as eight configurations and not as eight measurements -- three distinct clearances, one estimator, one recovered frequency, one substrate -- and that agreement among them cannot function as validation of any one of them? The packet is section 7.

**R4 -- the retention rule: its text, its enforcement point, and its binding point.** Three questions, which the ruling's requirement 6 does not separate.

(a) *The text.* Does the ruling accept the retention-manifest rule quoted verbatim in section 8 as the operative statement of the requirement, to be carried unchanged into the successor pre-registration?

(b) *The enforcement point.* Should it be enforced at the ignore-rule level (a committed retention path that `.gitignore:36` and `.gitignore:66` cannot swallow), at the manifest level (a committed manifest naming the path and hash of every array, which no ignore rule can defeat because the manifest itself is tracked), or both? The failure modes differ: an ignore-rule fix is one line and fails open the moment a new scratch path appears; a manifest check fails closed but is only as strong as the check that runs it.

(c) *The binding point.* Does "Missing artifact = failed run" bind at run time (a run may not be declared finished until its manifest is committed), at close-out (a campaign may not be declared complete with an artifact missing), or both? Both is the only reading under which the rule cannot be satisfied after the fact.

The packet is section 8.

**R5 -- what the refit may be cited for.** Does the ruling confirm that the admissible content of the refit is the description of what one estimator reported across eight configurations at one recovered frequency; that the clearance trend visible in the excess over unity (+16189 / +15460 / +15056 / +7556 / +5230 ppm over `n_clean` 8 / 16 / 24 / 24 / 30) is not admissible as a clearance result, given that `n_win` co-varies with `n_clean` in the ladder; and that no plateau is available at any clearance solved? The packet is sections 4 and 5.

**R6 -- which estimator ranking is operative.** Q2 and Q3 are both committed and rank the same three estimators in opposite order (section 11): Q2 disqualifies `beta_far` at 294 to 31586 ppm and clears the two-wave estimator at 1.6 ppm; Q3 admits `beta_far` at 44 ppm or better in the |Gamma| band the captures actually occupy, and reports the whole-record estimator biased by about 1426 ppm. Does the ruling direct that (i) Q2 section 0 be read as not applicable outside the |Gamma| band Q3 section 6 shows the captures occupy, per Q3 section 6 and `docs/analysis/c6_estimator_benchmark.md` section 4.6; (ii) the 1426 ppm be described as near-port model mismatch and not as estimator bias; and (iii) the ranking be recorded as **undetermined** pending the pre-registered 2*beta residual test of C6 section 4.7, which that document states is "TE part C, not yet executed"? If the ruling prefers a fourth reading, the packet contains the material for it: the three documents are quoted, not summarised.

**R7 -- a zero-solve-cost recompute on existing artefacts.** `docs/Q2_ESTIMATOR_BENCHMARK.md` section 12 requires the refit to be recomputed with `fit_line(n_wave=2)`; C6 section 4.7 requires the 2*beta residual test. Both operate on captures that already exist, so neither costs a solve. Two questions. (a) Is such a recompute authorised under the ruling now in force, which withholds new solves but speaks only of solves? (b) If authorised, must it be pre-registered before it runs, so that the estimator, the window and the stopping rule are fixed before the number is seen? For Campaign B there is nothing to recompute -- it stores scalars only (section 1) -- so this ruling governs the captures that do retain station records, not the closure.

**R8 -- Rule 23, and whether a rule is enough.** (a) Does the ruling adopt Rule 23, quoted in section 9 from `docs/design/completeness_claim.md:334-337` with its remedy at :340, as a standing requirement? (b) Is the rule as stated sufficient, or is a machine-readable per-run receipt also required -- a committed artefact per run recording the check identifier, the records the check ran on, and its non-null outcome, so that "this check ran" is a file rather than a claim? The four recorded instances were each caught by a different mechanism, which is the argument that a rule without a receipt is a requirement nobody can audit. (c) Does the ruling confirm that the C6 negative and the Campaign B partial closure are to be read as the mechanism working -- two results that refused to certify -- and not as two regressions? All three findings are recorded in `docs/analysis/campaign_b_closure_record.md` sections 6 and 7. The packet is section 9.

**R9 -- the capacity wall, and the absent register.** (a) Adopting Rule 23 in knowledge-base form requires resolving the filing wall: registry layer 30,713 B of 30,720 B, `docs/kb/REGISTRY/decisions.md` 24,564 B of 24,576 B, the index row alone 24,641 B, which is 65 B over the per-file budget and 70 B over the layer. The available resolutions are to raise the registry allocation, to split `decisions.md`, or to move decision text outside the knowledge-base gate. Raising the cap to fit the document that complains about it is the defect class one level up, so this package does not do it. (b) Does the ruling direct what is to be done about `docs/design/decision_register.md`, which `decisions.md:15-20` names as the authority it indexes and which is absent repo-wide at `33a4e8d`? The packet is section 10.

**R10 -- the successor pre-registration.** The ruling's authorised item 4 is "preparation of a new locked pre-registration". Two questions. (a) Is its preparation authorised now, before R1 to R9 are ruled, given that its estimator section must be written as conditional on R6 and its retention section as conditional on R4? (b) Does the ruling require it to be frozen -- committed, hashed, and declared immutable at a named commit -- before any execution it governs, so that the estimator cannot be chosen after the number is seen? This package does not draft it; it asks whether the drafting may begin.

## 13. What this document does not claim

- No new numerical result. Every number is quoted from a committed artefact with a path, or is arithmetic on such a number with the operation shown.
- No claim that Campaign B's calculations were wrong. The finding is a loss of evidence (closure record line 17) and a non-executing check (section 6), not a refutation of any `beta`.
- No claim that the refit's excess over unity is physical or artefactual. Section 4 bounds the estimator-stage choice at tens of ppm and section 5 says what that bound does not reach.
- No clearance conclusion, no plateau, no validated `eps_eff`, no physical dispersion, no reflection coefficient as a physical quantity.
- No claim that the Q2/Q3 contradiction is a defect in either document. Both are internally consistent; section 11 records that they disagree and asks which ranking is operative.
- No claim to have closed the truncated sha256 values of section 2. They are reported as truncated because that is how they are recorded.
- No verification inside a git repository. This document was written without a git binary available in the container; the commit `3af832b726c7adb16fccd84dd129e3977577fb6b` and the `+486 / -2` statistic are the main session's, and the file contents are verified against the working tree at `33a4e8d` by line count and byte count, which is the strongest check available here.
- No amendment to `docs/kb/` and no edit to any file other than this one.

## 14. Revision log

**Revision 1**, written against `33a4e8d` (the Rule 23 commit; `docs/design/completeness_claim.md` 349 lines, 22,840 B, sha256 `b4a28a56c62a3a66af8d9c7610090923685a8007cf988130da4d6f06e874c5c5`). First issue. Ten requests, R1 to R10. The ruling list was extended from seven to ten while the draft was in review, and the retention-manifest rule in section 8 was quoted verbatim at the same time; no finding in sections 1 to 11 changed. The extension is recorded here so that it is visible rather than silent. Sources read in full for this revision: `docs/analysis/campaign_b_closure_record.md` (234 lines), `docs/Q2_ESTIMATOR_BENCHMARK.md` (206 lines), `docs/Q3_WINDOWED_REFIT.md` (236 lines), `docs/analysis/c6_estimator_benchmark.md` sections 4.6 and 4.7 (324 lines total), `docs/design/completeness_claim.md` sections 9 and 10, `docs/kb/REGISTRY/decisions.md` header and section 0, `.gitignore`, and the ruling text in `.thoughtmachine/working_docs/session_state_q3_q5.json`. Source lines verified: `emfit/ports.py:980`, `:1031-1032`, `:1049`, `:1058`; `emfit/studies.py:4444-4445`; `emfit/materials.py:77`; `tools/host/c9/far_window.py:107`; `tools/host/box/trackA_energy.py:91-93`; `tools/host/box/boxstudy.py:1070`; `.gitignore:36`, `:66`, `:86-87`.
