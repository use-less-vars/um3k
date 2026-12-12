| Field | Value |
| --- | --- |
| Title | TE ruling of 2026-12-12 — host measurement campaign (protocol §3, §13 Q1–Q7, §5.2) and Campaign B residuals R4/R8/R9 (verbatim capture) |
| What this is | a verbatim transcription into the durable tree of the theory reviewer's ruling, produced in response to a single assembled 822-line brief; captured, not edited |
| Filed | 2026-12-12 |
| Ruling date as written by the reviewer | 12 December 2026 — preserved exactly as the reviewer wrote it |
| Decision | as written in the body: **ACCEPT WITH CONDITIONS**, protocol remains DRAFT, no acquisition authorised. This header does not summarise the conditions and is not a substitute for them — the body is the ruling. |
| Subject | the host measurement campaign protocol `prereg_host_measurement_campaign_v1.md` (authorisation of two code changes, Q1–Q7 answers, the §5.2 calibration choice, retention and Rule 23 items, freeze conditions) and Campaign B residuals R4, R8 and R9 |
| Source | `Pasted text(20261212-001109).txt` — the pasted chat text the workspace owner relayed, 2026-12-12 |
| content_bytes | 16062 — the byte count of the QUOTED REGION ONLY (the ruling body between the two boundary markers, exclusive of the markers); it does not cover this header table, the separator, the markers or the `## Filed text` heading |
| content_sha256 | 625dd1534884488420d633a7b3cd0af763378fd2b029dcb828d6d7f2139c1ef6 — sha256 over the UTF-8 bytes of the QUOTED REGION ONLY, i.e. from the first byte of the `# TE ruling: host measurement campaign and Campaign B residuals` line through the trailing newline of the final body line (the closing code fence of the last paragraph); it excludes this header table, the separator, the boundary markers and the `## Filed text` heading |
| Relayed by | chat text relayed by the workspace owner, 2026-12-12 — not the reviewer's original message bytes |
| Capture statement | This file is a verbatim capture, not an editorial product. The body below is reproduced character for character from the text the owner relayed. Nothing in it has been corrected, reworded or reflowed. The ruling was transcribed once, and this file was assembled from that stored transcription rather than retyped, so the quoted region is byte-identical to it. |
| Relay status | **RELAY.** This text was received as pasted chat text and relayed by the workspace owner on 2026-12-12. It is not the reviewer's original message bytes and not their serialized output. Under this project's invariant 24 that makes this document a RELAY, not an original. It is a faithful transcription of what the owner relayed, and the owner has confirmed that this text is the reviewer's response to the 822-line brief assembled for it; it still cannot be verified against the reviewer's own output bytes — see the open defect DR-70, which exists precisely because a relay was once treated as an original. |
| Non-ASCII content | **EXPECTED, NOT A DEFECT.** The quoted region holds U+2014 (8), U+00A7 (10), U+201C and U+201D (3 each), U+2013 (2) and U+2212 (1). These are the reviewer's characters, including a −1 in `A(ii)` and the `“`/`”` quotation marks around the corrected briefing wording. The project's ASCII convention governs our own prose, not a filed quotation: do not ASCII-normalise, rewrap or "fix" the quoted region. |

---

## Filed text

<<<VERBATIM RULING BEGINS>>>
# TE ruling: host measurement campaign and Campaign B residuals

**Overall decision: ACCEPT WITH CONDITIONS. Protocol remains DRAFT. No acquisition authorised.**

# TE RULING — host measurement campaign and Campaign B residuals

**Date:** 12 December 2026  
**Decision:** ACCEPT WITH CONDITIONS  
**Protocol:** `prereg_host_measurement_campaign_v1.md`  
**Status:** DRAFT. NOT FROZEN. NO ACQUISITION AUTHORISED.

## A. Protocol §3: authorise the two code changes

### A(i). Publish station-fit amplitudes

**RULING: AUTHORISED WITH CONDITIONS.**

Authorise publication of `A_V`, `B_V`, `A_I`, `B_I`, and the associated fit inputs and diagnostics.

The purpose is to make the estimator auditable, not to change how fields are computed.

Conditions:

1. Publish complex coefficients as real/imaginary pairs, using the existing output convention.
2. Publish them for each station-fit set, alongside the exact selected stations. The coefficients are outputs of a fit over a station set; do not imply that there is a separate independent coefficient at every individual station.
3. Preserve the actual `beta`, `sigma_beta`, and `alpha` passed to the fit. Inspect the call site and record what it actually supplies. Do not infer the values from the existence of `line.sigma_beta_from_curvature`.
4. Preserve the reference plane, fit residuals, mode-consistency residual and uncertainty components.
5. Where a quantity cannot be supplied, write an explicit unavailable status. Do not substitute a guessed value.
6. Existing artefact values and existing `STATION_FIT` outputs must not change.
7. Do not add any fields to `gamma_plane`. Its existing DR-46 schema contract is separate.

The wording in the brief must be corrected from “for every station” to “for every station-fit set, with the selected station records identified.”

The new output must have tests demonstrating that existing calculations are unchanged and that the emitted coefficients correspond to the existing fit result.

### A(ii). Known-termination far-end run mode

**RULING: AUTHORISED WITH CONDITIONS.**

Authorise a genuine far-end PEC short mode.

`--load-ohm 0` is not an acceptable substitute. A zero-ohm lumped stamp is not the same physical or numerical boundary condition as a PEC termination wall.

The mode must:

- impose a PEC short between the strip conductor and its ground return at the far end;
- preserve the existing lateral PML and all unrelated boundary conditions;
- record the termination type and its exact grid location in a top-level or `run` record;
- leave `gamma_plane` unchanged;
- preserve the existing absorbing-boundary mode as the default;
- demonstrate the short condition in tests, including zero tangential electric field at the PEC wall and the expected negative modal-voltage reflection.

The exact `−1` statement applies to the propagating modal voltage reflection. It does not mean that all field components at the wall contain only the propagating mode. The evanescent/fringe field must remain an acknowledged limitation.

The wall must be represented as an actual PEC termination, not merely a one-cell numerical approximation labelled “short.” Its grid representation must be recorded and reviewed.

### A overall

Both code changes are authorised as additive prerequisites. They may not alter existing published numerical results or the solver's update equations, material model, source or PML.

Code review and tests must finish before the protocol is frozen. No code change may be slipped in after freeze under this authorisation.

---

## B. Protocol §13: Q1–Q7

### Q1 — Authorise §3?

**ACCEPT WITH CONDITIONS.** Both changes are authorised as specified in section A.

### Q2 — Is `--load-ohm 0` a known short?

**NO.**

Use the dedicated PEC far-end boundary condition. Do not treat a zero-ohm lumped load as a modal PEC short.

### Q3 — Which plane does the register quote?

**ACCEPT WITH CONDITIONS: P-PORT is the primary comparison plane; P-CUT must be reported alongside it.**

DR-62 concerns the port reflection. A P-CUT result alone does not settle a P-PORT disagreement.

Every reported value must carry its plane tag. Report:

- the directly measured P-CUT value;
- the P-PORT value, if the declared plane transformation is admissible;
- the distance and propagation constant used for the transformation;
- the associated uncertainty contribution.

If the plane transformation is refused under §6.2, do not manufacture a P-PORT value. Report P-CUT and mark P-PORT unavailable.

Do not silently choose whichever plane makes the two estimators agree.

### Q4 — Is the Z0 target a value or a spread?

**RULING: THE MEASURED OUTPUT IS A VALUE WITH UNCERTAINTY. THE 27% SPREAD IS A DIAGNOSTIC, NOT AN ACCEPTANCE THRESHOLD.**

M-Z0 must produce an estimate in ohms with a named reference plane, estimator identity and separately reported uncertainty components.

The historical 27% spread may be used for descriptive comparison. A reduction below 27% is not proof of accuracy, independence or physical validity. It must not be used as a pass/fail criterion.

There is also an independence qualification:

The load-free forward-wave estimate `A_V/A_I` is useful because the reflected-wave contamination is expected to be small. However, it uses the existing station-fit machinery and shares its implementation, station extraction and solver environment. I therefore accept it as a **load-free forward-wave check**, but not as an unqualified independent validation of the solver or geometry.

The report must identify those shared assumptions. The result may help distinguish reflection-related error in the loaded station fit; it cannot establish that the solver's underlying fields are physically correct.

The proposed `1e-3` fit-residual stop value in §10.9 is not yet substantiated by the supplied evidence. Before freeze, provide its calibration or synthetic-control rationale. Do not adjust it after observing campaign results.

### Q5 — Is the approximately 29-minute envelope authorised?

**NOT YET AUTHORISED FOR THE CURRENT MATRIX.**

The unknown count in §5.2(a) requires a correction before the matrix can be frozen.

The stated model has:

- four real launch-error parameters;
- one unknown short-position offset per distinct line length;
- one complex reflection observation per length, equivalent to two real observations.

For \(N\) distinct lengths:

\[
\text{observations}=2N,\qquad
\text{unknowns}=4+N.
\]

On that stated parameterisation, \(N=4\) is just-determined. At least **five distinct lengths** are required for an overdetermined system.

M2 and M3 use the same length at different step counts. They do not constitute two independent length settings. The current matrix therefore has only two distinct shorted-line lengths.

Before freeze, the team must:

1. write down the actual measurement equations;
2. derive the independent observation and unknown counts;
3. demonstrate identifiability, including a full-rank sensitivity/Jacobian check at the selected lengths;
4. demonstrate recovery on synthetic data with known launch parameters;
5. revise the matrix to provide sufficient distinct lengths and re-cost it.

If the exact equations establish a different number of independent observations per length, that derivation may revise the count. A statement that the equations are overdetermined is not sufficient.

The current 29-minute envelope is based on the existing matrix and cannot automatically cover an expanded one.

I accept the principle of one unchanged-settings repeat only for a documented execution or retention failure where no valid result was produced. It must not be used to rerun an unfavourable valid result or to seek a preferred number.

Recalculate the envelope after the matrix is corrected. The numerical budget can then be reviewed before freeze.

This decision grants no host access and no `host_bash` permission.

### Q6 — Is station time-series capture required?

**NO, FOR THE SELECTED METHOD.**

I select method (a), frequency-domain calibration. It uses the existing single-frequency phasor pathway and does not require a station time series.

The absence or presence of another time-series tool remains unverified, but it does not block this version because method (b) is not selected.

Do not silently fall back to method (b). A time-domain campaign would require a separately reviewed protocol revision, including the third emitter change, its data-retention requirements and its own pulse-separation tests.

No broadband claim may be made from the selected single-frequency method.

### Q7 — Is DR-60 in scope?

**NO.**

DR-60 is outside this campaign's declared scope, which is DR-57, DR-58 and DR-62.

Do not add DR-60 measurements or claim that this campaign resolves it. Its INCONCLUSIVE status remains unchanged.

---

## C. §5.2: rank the two reflection-calibration candidates

**RULING: SELECT (a), frequency-domain calibration with a known PEC short at multiple line lengths. DO NOT RUN (b) UNDER THIS PROTOCOL.**

Method (a) is the better current route because it uses the existing single-frequency phasor outputs and avoids requiring a station time-series emitter that the protocol has not established exists.

However, this selection is conditional on the identifiability work in Q5. The current two-length matrix is insufficient under the stated unknown count.

The preregistration must also demonstrate:

- the launch geometry and source remain unchanged as `--n-line` changes;
- the selected lengths produce a well-conditioned, identifiable calibration;
- the short's modal phase reference and per-length position offsets are represented explicitly;
- evanescent/fringe effects do not invalidate the common-launch cancellation;
- synthetic known-launch cases recover their input parameters.

The statement that beta and Z0 cancel in a ratio must be demonstrated by the actual equations and tested, not merely asserted.

A minimum of five distinct lengths follows from the currently stated count for an overdetermined fit. The exact final count is to be fixed only after the equations and rank test are complete.

No run may be used to discover the minimum number of lengths after the protocol is frozen.

---

## D. Campaign B R4: retention rule

**RULING: ACCEPT BOTH THE IGNORE-RULE LEVEL AND THE MANIFEST LEVEL.**

The operative retention rule is accepted:

> Before any run is executed, a retention manifest is committed to the tree. The manifest lists every artifact the run will produce (dumps, logs, manifests, verifier output), each with a content-describing hash (sha256 of the expected output shape, or a post-run sha256 with a pre-run committed schema). The run may not be declared complete until every artifact in the retention manifest exists in the tree and matches its hash. Missing artifact = failed run, not "we'll find it later."

The two enforcement levels serve different purposes and both are necessary.

**Ignore-rule level:**

- Required campaign evidence must have a narrow, explicit tracked path.
- The `.gitignore` rules for `temp/` and `*.npz` must not silently swallow campaign outputs.
- Do not globally unignore every `.npz` file.
- Add a test using `git check-ignore` to demonstrate that the declared campaign output paths are not ignored, while unrelated temporary files remain ignored.

**Manifest level:**

- Commit the manifest before each run.
- Enumerate raw arrays, run logs, JSON records, command/resolved flags, verifier output and all other expected outputs.
- Verify every listed artifact exists and matches the declared schema/hash contract before marking the run complete.
- Missing artifact or mismatch means FAILED, not completed with a warning.

The manifest is the run's completion authority. The ignore-rule guard prevents accidental exclusion before the manifest can do its job.

This satisfies R4's missing enforcement-level decision.

---

## E. Campaign B R8: Rule 23

**RULING: ACCEPT. VERBATIM ADOPTION OF THE PROJECT'S RULE 23 IS APPROVED.**

The supplied text is consistent with the requirement I have applied throughout this review:

1. The check must have run on every record it claims to validate.
2. It must produce an explicit outcome for each such record.
3. That outcome must be preserved in the artefact.

A null verdict is not a pass. If every producing run has a null verdict while the control has a non-null verdict, the acceptance check did not execute successfully on the producing records.

The Rule 23 text in `docs/design/completeness_claim.md` §10 may be adopted verbatim as the project's numbered invariant.

One clarification is required in implementation: legitimate states such as `DEGENERATE`, `NOT_APPLICABLE` and `NO_REFERENCE` must be represented as explicit, non-null outcome statuses. They are not PASS, but neither are they missing outcomes. Do not collapse these distinct states back into a null.

The rule is a reporting and evidence requirement, not a demand that every check produce PASS.

This completes the outstanding Rule 23 text review for R8.

---

## F. Campaign B R9: decision-register authority

**RULING:** No evidence supplied from the repository establishes `docs/design/decision_register.md` as an existing authority; `defect_register.md` governs defect state only, so the owner must explicitly designate a decision-register authority or state that none is currently designated.

---

## Freeze and execution status

The following must be completed before the protocol can be frozen:

1. Implement and review the two authorised code changes in §3.
2. Resolve the station-fit amplitude wording and verify the actual `alpha` and `sigma_beta` call arguments.
3. Complete the §5.2 measurement equations and identifiability proof.
4. Revise the matrix to contain enough distinct line lengths.
5. Recalculate the runtime envelope and resolve the provisional `1e-3` fit-residual tolerance.
6. Apply the ignore-rule and manifest-level retention protections.
7. Incorporate the Q1–Q7 decisions and R4/R8 rulings into a new, reviewed protocol version.

Freeze the final protocol bytes, hash them, commit the freeze record and commit the per-run retention manifest before acquisition.

No run performed before that freeze may be cited under this protocol.

**Final status: code changes authorised conditionally; method (a) selected conditionally; method (b) not selected; R4 and R8 decided; R9 authority requires owner designation; protocol not frozen; no acquisition authorised.**

## The one-line owner decision for R9

I recommend **not** pointing the KB at `defect_register.md` as though it were a general decision register. That would collapse two different kinds of authority.

Use this owner designation:

> Remove the KB pointer to the nonexistent `docs/design/decision_register.md`; designate `docs/design/defect_register.md` as authoritative for defect state only, and state that no general project-wide decision register is currently designated.

That is honest and reversible if a proper decision register is created later. The brief confirms that repository history contains no such file and asks for an explicit owner designation. Pasted text(20261212-001109).txt

## DR-46 schema-version reminder

The earlier owner-side decision remains:

```json
"schema_version": 2
```

Version 2 means strict JSON, with non-finite `gamma_plane` numeric leaves represented by `null`. The six legacy artefacts retain their historical bytes; migrated records use the v2 convention. The new host protocol correctly treats that decision as binding and does not reopen it.

## DR-70

Still **OPEN** until the original source conversation bytes are obtained. The new campaign brief does not resolve that provenance requirement.

```
The good news: R4 and R8 are now decided, and the measurement campaign has a selected route. The next real blocker is no longer vague: it is the **calibration algebra and the expanded length matrix**, followed by code review and freeze. No physics data should be generated ahead of that sequence.
```
<<<VERBATIM RULING ENDS>>>
