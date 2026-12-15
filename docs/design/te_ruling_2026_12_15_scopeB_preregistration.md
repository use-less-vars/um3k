# TE ruling of 2026-12-15 -- Scope B paired two-session preregistration review (verbatim capture)

| Field | Value |
| --- | --- |
| Title | TE ruling of 2026-12-15 -- Scope B paired two-session preregistration review (verbatim capture) |
| Ruling date | 2026-12-15 |
| Reviewer | TE - theory/identifiability |
| Reviewed document | `docs/design/preregistration_paired_two_session_scopeB_2026_12_15.md` and its 30-row configuration manifest |
| Submitted HEAD | `21dbb23`, branch `ui/revive` |
| Overall decision | ACCEPT WITH CONDITIONS as the design for a bounded paired-resolution acquisition; AUTHORISE preparation of the driver, analysis implementation and corrected preregistration; DO NOT AUTHORISE solver execution under the submitted draft |
| Solver execution | NOT AUTHORISED -- a separate launch authorisation is required before either session block starts |
| Publication | BLOCKED |
| Status | BINDING |

Capture note: the text was received as one pasted block; one paste artifact line (`Pasted text(20261215-013359).txt`) appears in it and is retained verbatim, as is the whole received text. Where this capture and the reviewer's text differ, the reviewer's text governs.

---

## Filed text

<<<VERBATIM RULING BEGINS>>>
## TE review: Scope B preregistration

**Ruling: ACCEPT WITH CONDITIONS as an experimental design. NOT AUTHORISED TO RUN yet.**

Scope B is a sensible bounded choice: three physical boxes where paired session changes were observed, expanded across three mesh spacings, plus the six uniform-fill control combinations. That is 30 keys per session, 60 solves total. Any physical-box conclusion must remain limited to those three boxes. The proposed manifest and solve count are internally consistent. 

I accept the decision not to calculate a \(T_{\mathrm{id}}\) from this acquisition. Its purpose should be to deliver the paired values, mesh steps, and between-session differences for a later ruling, not to manufacture a threshold after seeing the results. 

There are, however, several items to correct before launch. The most important is evidence retention: the current draft explicitly leaves all raw records untracked, so the committed hashes would verify local files only while those files remain available. Pasted text(20261215-013359).txt

# Theory Engineer ruling: Scope B paired two-session preregistration

**Date:** 2026-12-15  
**Reviewed document:** `preregistration_paired_two_session_scopeB_2026_12_15.md` and its 30-row configuration manifest  
**Submitted HEAD:** `21dbb23`, branch `ui/revive`

## Overall decision

**ACCEPT WITH CONDITIONS** as the design for a bounded paired-resolution acquisition.

**AUTHORISE** preparation of the driver, analysis implementation, and corrected preregistration.

**DO NOT AUTHORISE** solver execution under the submitted draft.

The proposed Scope B is appropriate, and the decision not to derive or publish a numerical \(T_{\mathrm{id}}\) from this acquisition is correct. The conditions below must be closed in a committed successor before launch authorisation.

## 1. Scope B

**Ruling: ACCEPT.**

Confirm the proposed scope:

- Three physical box geometries: \(12.8\times4.0\), \(6.4\times8.8\), and \(9.6\times8.8\) mm.
- Three mesh spacings: 0.4, 0.2, and 0.1333 mm.
- Both closure conditions.
- Six uniform-fill control combinations, each with both closures.
- Two session blocks.

This is 30 keys per block and 60 solves in total.

The scope is scientifically coherent. It follows the three configurations with observed paired session changes and extends their measurements across the three-level mesh ladder.

The conclusion ceiling is strict: **physical-box conclusions apply only to these three geometries.** The extra W12.8/H4.0, dx = 0.2 record is a ladder measurement, not an expansion of the originally affected set. No statement may be extended to the other eight physical configurations.

The six control combinations are a separate control arm. They do not establish a transferable resolution threshold for physical boxes.

## 2. Memory budget cap

**Ruling: ACCEPT WITH CONDITIONS.**

Accept `--max-gb 48` as a frozen **predicted-memory admission threshold** for this acquisition.

The largest listed predicted requirement is approximately 32.586 GB, so the proposed limit gives headroom without changing the registered scope.

However, the preregistration must distinguish:

- refusal because the predictor estimates more than 48 GB; and
- an actual runtime memory failure.

Unless the driver imposes and verifies an operating-system memory limit, `--max-gb 48` is not a guaranteed 48 GB physical-memory ceiling.

The cost and memory predictor has not been validated at the largest proposed \(n_{\mathrm{dof}}\). A key that exceeds the registered predicted-memory gate must remain missing. Do not raise the cap after observing a failure.

Record actual peak RSS for every attempted solve. Do not treat agreement with the prediction as an acceptance requirement.

## 3. Layout, tag, and execution sequence

**Ruling: ACCEPT WITH CONDITIONS.**

Accept:

- tag `pairedB`;
- the proposed separate `s1` and `s2` output directories;
- two separately launched blocks;
- fresh directories;
- `s2` only after `s1` has completed;
- serial execution within each block;
- closure pairs solved back-to-back in manifest order.

The manifest order is suitable for the proposed pair execution.

Two separate operator-launched processes on the same host satisfy the round-eight requirement for two independently launched session blocks. A second physical machine is not required.

However, the preregistration must explicitly state that this is a **two-process, same-host comparison**, not an independent-host reproducibility study. The resulting evidence cannot support claims about cross-machine reproducibility.

### Restart semantics must be clarified

The draft calls each block a single launched process, but also makes the driver restartable.

Define a block as a logical acquisition session that may have more than one process incarnation following an interrupted execution. Record every process launch, stop, restart, and completion in the block metadata. Preserve the original block identity and never silently reset its start time or replace an earlier record.

A completed block must not be resumed or refreshed. A later execution is a new deviation requiring review.

## 4. Aggregation and threshold

**Ruling: ACCEPT.**

Confirm that this acquisition will produce:

\[
\Delta\beta_{s,c}(dx)
=\beta_{s,c,\mathrm{pec\_box}}(dx)
-\beta_{s,c,\mathrm{open}}(dx),
\]

the two paired mesh steps,

\[
M_{s,1}(c)=\Delta\beta_{s,c}(0.2)
-\Delta\beta_{s,c}(0.4),
\]

\[
M_{s,2}(c)=\Delta\beta_{s,c}(0.1333)
-\Delta\beta_{s,c}(0.2),
\]

and the between-session paired difference,

\[
S(c,dx)=\Delta\beta_{s2,c}(dx)
-\Delta\beta_{s1,c}(dx).
\]

Report these quantities separately. Do not sum, quadrature-combine, maximise, or otherwise collapse them into one number.

No empirical aggregation rule is proposed or frozen. No numerical \(T_{\mathrm{id}}\) is authorised. No resolved/unresolved classification is authorised by this acquisition.

This is the correct separation between measuring the paired numerical behaviour and deciding later what threshold, if any, the evidence supports.

## 5. Same-machine session interpretation

**Ruling: ACCEPT WITH CONDITIONS.**

The two blocks may run on the same host, provided they are separately launched, independently recorded, and satisfy the frozen environment requirements.

The four thread variables being pinned to 1 is acceptable. The exact values must be asserted by the driver, not merely written to metadata.

Both blocks must record the actual platform, interpreter, numerical-library versions, CPU count, thread settings, source revision, and relevant provenance. Any required environment mismatch invalidates the affected acquisition under the preregistration.

The interpretation is limited:

> The study measures paired-result variation between two controlled process sessions on one host.

It does not measure variation across different hosts or arbitrary execution environments.

## 6. Cost estimate

**Ruling: ACCEPT AS A PLANNING ESTIMATE ONLY.**

The listed predicted wall time sums to approximately 43.60 hours per block, or 87.2 hours for both blocks.

The proposed approximately 50-hour real-time estimate is an extrapolation from the observed predictor-to-runtime ratios. It is not a validated upper bound. In particular, the predictor has not been checked at the largest proposed \(n_{\mathrm{dof}}\), and the preregistration itself records disagreement between an existing runtime comment and the predictor.

Therefore:

- Retain 87.2 hours as the model's total prediction.
- Retain approximately 50 hours only as a rough planning scenario.
- Do not promise or preregister a 50-hour completion ceiling.
- Do not change the acquisition scope or resource cap because the run takes longer than expected.
- Record actual elapsed time and RSS per key.

The restartable execution design is appropriate for managing this uncertainty.

## 7. Mandatory corrections before launch

The following are blocking conditions.

### A. Raw-record retention

**RETURN FOR CORRECTION.**

The draft states that the raw JSON records will remain untracked and that the committed hashes make them checkable while they remain on disk.

That is insufficient as the final evidence-retention arrangement. A hash list cannot recover missing record contents, and an untracked local file is not durable, versioned evidence.

Amend the retention plan so that all 60 successful raw JSON records, both block metadata files, and the required failure records are preserved in a versioned evidence location.

Use narrow `.gitignore` exceptions for the designated `pairedB/s1` and `pairedB/s2` outputs. Do not globally unignore all host outputs. Include a `git check-ignore` verification demonstrating that the required outputs are not silently ignored.

The committed evidence must contain the actual record bytes or a committed, content-preserving archive of them, together with the hashes. A missing or hash-mismatched artifact remains a failed acquisition.

### B. Source-tree integrity

**RETURN FOR CORRECTION.**

Matching `repo_head` values are not sufficient if either block can run with a dirty working tree.

Add a source-integrity check requiring:

- a clean tracked working tree for the solver and campaign source paths at each block start;
- no uncommitted changes to imported solver, runner, driver, or analysis code during acquisition;
- identical source revision for both blocks;
- recorded hashes for the runner, driver, analysis script, and relevant solver implementation;
- failure closed if any source-integrity condition is violated.

Record the exact imported solver implementation, not just the runner and driver.

### C. Control manifest fields

**RETURN FOR CORRECTION.**

The document says control specifications additionally contain `uniform_eps` and `guard`, but the CSV column list does not contain these fields.

Either add explicit columns to the normative manifest or define an unambiguous deterministic mapping, such as:

\[
\texttt{uniform\_eps}=\texttt{eps\_r},\qquad
\texttt{guard}=\texttt{false}
\]

for every control row.

The analysis must check the actual record fields against that mapping. Do not rely on an undocumented reconstruction.

### D. Operational acceptance wording

**RETURN FOR CORRECTION.**

The acceptance criterion uses the terms "consistent refinement trend," "grows," and "differs materially between sessions." The raw quantities are defined, but the decision procedure for these phrases is not.

Do not invent a numerical materiality threshold merely to complete the document.

Instead, make the following distinction explicit:

1. **Acquisition completeness** is determined mechanically by the preregistered record, pairing, provenance, and retention checks.
2. **Trend description** reports the signs and magnitudes of \(M_{s,1}\) and \(M_{s,2}\) separately for each session.
3. **Resolution interpretation** is deferred to a subsequent TE review of the completed evidence. No automated stable-resolution, resolved, or unresolved verdict is produced by this acquisition.

For descriptive transparency, report whether the two mesh-step signs agree, whether the magnitude of the second step is smaller or larger than the first, and the between-session difference at each dx.

Any configuration showing a sign change, growing final step, or a material cross-session discrepancy must remain **NOT YET ASSESSABLE** pending that subsequent review. Do not widen a threshold or suppress an adverse result.

### E. Restart and failure metadata

**RETURN FOR CORRECTION.**

Define how the metadata represents interrupted process launches and in-block retries. Preserve every attempt and its outcome. A successful retry must not erase the failed attempt. The final record fingerprint list must identify the retained successful record for each key and all relevant failure artifacts.

## 8. Implementation review and launch authority

The submitted material is the preregistration and manifest. It does not include the proposed driver or analysis implementation.

This ruling therefore does not certify their behaviour.

After the corrections above, the agent may implement and commit:

- `run_paired_scopeB.py`;
- `analyse_paired_scopeB.py`;
- tests for manifest matching, paired closure validation, provenance, retention, retries, restart handling, and fail-closed behaviour.

The driver and analysis script must be committed and hashed before `s1` begins. The tests must demonstrate that missing records, mismatched specifications, invalid timestamps, source changes, and hash mismatches cannot silently pass.

Submit the corrected preregistration, manifest, driver, analysis script, and test evidence for final TE review. **A separate launch authorisation is required before either session block starts.**

## Final decision summary

| Item | Ruling |
|---|---|
| Scope B plus six controls | ACCEPT |
| 48 GB predicted-memory gate | ACCEPT WITH CONDITIONS |
| Two blocks, layout, and tag | ACCEPT WITH CONDITIONS |
| No aggregation and no \(T_{\mathrm{id}}\) | ACCEPT |
| Two process sessions on one host | ACCEPT WITH CONDITIONS |
| Approximately 50-hour planning estimate | ACCEPT AS PLANNING ESTIMATE ONLY |
| Raw records untracked | RETURN FOR CORRECTION |
| Source-tree integrity | RETURN FOR CORRECTION |
| Control manifest field completeness | RETURN FOR CORRECTION |
| Operational trend acceptance wording | RETURN FOR CORRECTION |
| Restart and failure metadata | RETURN FOR CORRECTION |
| Solver execution | **NOT AUTHORISED** |

The scientific scope is accepted. The remaining work is evidence integrity and executable preregistration, not a reason to expand the physics campaign. Keep the 60-solve design fixed while closing these conditions.

**Bottom line:** do not change the scientific scope or add more boxes. Correct the five blocking implementation/provenance points, then submit the actual driver and analyser for final review. No solver run is authorised yet.
<<<VERBATIM RULING ENDS>>>
