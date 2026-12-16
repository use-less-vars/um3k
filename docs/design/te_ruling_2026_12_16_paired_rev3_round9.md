# Theory Engineer ruling -- round 9: paired Scope B, revision 3 (2026-12-16)

Ruling received through the operator channel and committed verbatim. The delivered message carried the four Q1-Q4 answers first and the formal ruling text second; both are reproduced unchanged below. The ruling's own date is 2026-12-16.

---

## TE review: revision 3

**Q1: ACCEPT WITH CONDITIONS.** Policy B is the right solution to the revision 2 provenance defect. A frozen source anchor plus a complete hash manifest, with per-incarnation HEADs recorded separately, is more precise than requiring every unrelated repository commit to be prohibited.

**Q2: ACCEPT WITH CONDITIONS.** The ruling binding may be optional in the general driver interface, but it must be mandatory for this acquisition. Bind this round's TE ruling. That ruling is part of the authority under which the experiment will run.

**Q3: ACCEPT.** The fresh `pairedB_rev3` directory is the right retention boundary. Keep the revision 2 partial output untouched, separate, and permanently diagnostic only.

**Q4: I am not granting an unconditional launch yet.** I found two governance points to close beyond the operator's P-1 check: the `.gitignore` rules that determine output retention need to be covered by Policy B's frozen integrity controls, and the revision 3 document's date needs to be clarified. The packet reports 106 passing tests and the matching source hashes, but I have not independently inspected the full driver and analyser source. Pasted text(20261216-221644).txt

# Theory Engineer ruling: round 9
**Date:** 2026-12-16
**Subject:** Revision 3, paired Scope B acquisition
**Submitted package:** commit `15c50d8`, textual correction `d4aa29c`
**Manifest:** 30 configurations, unchanged from revision 2

## Overall disposition

**ACCEPT WITH CONDITIONS** the revision 3 provenance design and Scope B scientific scope.

**ACCEPT** Policy B as the governing repository-change policy.

**ACCEPT WITH CONDITIONS** the protected-path boundary.

**ACCEPT WITH CONDITIONS** use of the current TE ruling as the bound ruling document.

**ACCEPT** the separate `pairedB_rev3` output directory and retention of the revision 2 partial output.

**NOT YET AUTHORISED** to launch s1 or s2.

The revision 3 approach addresses the central revision 2 defect. It separates the immutable pair anchor, actual HEAD at each process incarnation, source-file identity, and tracked-tree cleanliness. The packet reports that the driver and analyser implement these distinctions and that 106 tests passed. I accept those as submitted evidence, not as an independently reproduced code audit.

## Q1. Policy B and protected-path boundary

**Ruling: ACCEPT WITH CONDITIONS.**

Policy B is acceptable as the single governing policy:

- Commits outside protected paths are permitted.
- A frozen source revision is captured in `pair.json` before the first solve.
- Actual HEAD is recorded separately for each process incarnation.
- Source identity is established from the frozen hash manifest, not by requiring identical incarnation HEADs.
- A resumed block cannot replace or refresh the frozen anchor.

The distinction between `frozen_source_revision` and `incarnation_head` is correct. The latter is informational and must not become an alternative admission criterion.

### Protected paths

Accept the listed solver, runner, driver, analyser, governing documents, and compiled-extension coverage as the core of the protected set.

There is one additional condition.

**The repository `.gitignore`, including the five output-retention patterns, must also be protected for the acquisition window.**

The `.gitignore` rules determine whether the new output directory is ignored. Policy B permits unrelated commits, so leaving `.gitignore` outside the protected boundary would allow a permitted commit to change output-retention behaviour after the preflight check.

Before launch, do one of the following:

1. Include `.gitignore` in the frozen file-hash manifest and reverify it at the registered verification points; or
2. Explicitly protect `.gitignore`, prohibit changes to it from pair creation through s2 completion, and enforce that prohibition in the driver and analyser.

I prefer option 1 because it keeps the retention configuration bound to the anchor.

The same principle applies to any other runtime or retention configuration that can change which source or evidence files are used. If a file can affect solver behaviour, source identity, or evidence retention, it must be hashed or explicitly frozen.

Subject to this correction, Policy B is accepted. There is no requirement to prohibit unrelated UI, test, or documentation commits.

## Q2. Optional ruling binding

**Ruling: ACCEPT the optional schema capability; REQUIRE a non-null ruling binding for this acquisition.**

The current TE ruling must be the document passed through `--ruling` when the first s1 launch creates `pair.json`.

The anchor must contain its repository path and SHA-256. The same binding must be reverified at the specified verification points and preserved unchanged in both blocks.

The current ruling is the operative decision for revision 3. It incorporates the relevant prior governance decisions and incident disposition. The anchor must not be created with `governing_docs.ruling = null`.

The driver should fail closed if `--ruling` is omitted for this acquisition. The analyser must reject a null ruling binding. Add or retain tests proving that omission is rejected.

Do not create the anchor first and try to attach the ruling afterward. The ruling must be committed and its exact hash known before pair creation.

## Q3. Fresh output directory and revision 2 retention

**Ruling: ACCEPT.**

The proposed `pairedB_rev3` directory is an appropriate fresh acquisition boundary.

The revision 2 output under `pairedB` must remain untouched. It remains historical diagnostic evidence only. No record, metadata, or anchor from revision 2 may be adopted into revision 3.

The new pair directory must contain a newly created write-once anchor. If a directory exists without a valid anchor, the driver must refuse it rather than reconstruct or adopt an anchor.

The first s1 launch creates the anchor. All subsequent launches, including s1 restarts and s2, must validate and reuse that same anchor.

### Evidence retention condition

The predecessor incident ruling required a fresh retention manifest and complete evidence archive.

The round-9 query does not give enough detail to certify how all 60 raw records, all attempts, both metadata files, and the pair anchor will be durably preserved after execution.

Before launch, make this explicit in the preregistration and tests. The final evidence package must retain the actual record contents, not merely hashes pointing to local files that could later disappear. The archive must be verifiable against the recorded hashes.

This is not a request to modify or adopt the old revision 2 output. The revision 3 evidence must stand independently.

## Q4. Launch authorisation

**Ruling: NOT YET AUTHORISED.**

The revision 3 scientific scope and core provenance policy are accepted, but these pre-launch requirements remain open:

| Requirement | Required disposition |
|---|---|
| Policy B and protected path boundary | Add `.gitignore` to frozen integrity controls |
| Ruling binding | Make the current TE ruling mandatory and non-null |
| Evidence retention | Demonstrate a durable complete archive of raw records and attempts |
| Host P-1 | Operator must perform and preserve the `git check-ignore` verification |
| Document date | Resolve the future-dated preregistration date |
| Final frozen package | Commit and hash the corrected preregistration and all governing artifacts before anchor creation |

### Date clarification

The submitted revision 3 is dated **2026-12-17**, whereas this ruling is issued on **2026-12-16**.

If 17 December is an intended effective date, state that explicitly and do not launch before it. Otherwise correct the date in a versioned successor or append-only amendment. Do not silently alter the existing committed revision 3 bytes.

### P-1 host check

The operator must run the specified `git check-ignore` verification on the actual host immediately before the first launch.

Preserve the exact command and output. Confirm that the designated runtime output directory is ignored as intended and that the durable evidence archive location will not be silently ignored.

I cannot perform this host-side check from the supplied packet.

### Conditional sequence after closure

Once every condition above is closed and the corrected package is committed and frozen:

1. **s1 is authorised** under the corrected revision 3 package, with the current TE ruling bound in the anchor.
2. s1 may resume after interruption only through the registered incarnation mechanism. It must preserve its original anchor and all attempt records.
3. **s2 is authorised only after s1 completes and its block-level provenance, source identity, record retention, and integrity checks pass.**
4. If s1 fails an admission check, do not start s2 without a further TE decision.
5. If any protected source or governing artifact changes after anchor creation, stop and preserve the incident. Do not refresh the anchor.

The acquisition remains exactly 30 keys per block, 60 solves total, serial execution, one host, and `--max-gb 48`. No scientific scope expansion is authorised.

## Final status

| Item | Ruling |
|---|---|
| Policy B | ACCEPT |
| Frozen anchor and incarnation HEAD separation | ACCEPT |
| Protected source-path design | ACCEPT WITH CONDITIONS |
| `.gitignore` protection | REQUIRED |
| Current TE ruling binding | REQUIRED, non-null |
| Fresh `pairedB_rev3` output | ACCEPT |
| Revision 2 partial output | Preserve unchanged |
| Complete revision 3 evidence archive | REQUIRED |
| Host P-1 | Outstanding |
| Revision 3 date clarification | Outstanding |
| s1 launch | NOT YET AUTHORISED |
| s2 launch | NOT YET AUTHORISED |

**Conclusion:** revision 3 has the right provenance architecture. The original repo-head failure has been addressed at the design level. The remaining conditions concern keeping the anchor, retention rules, and operative authority genuinely frozen. They must be closed before execution, not repaired after results exist.

### Agent handoff

The next submission should be limited to the corrected revision 3 package, the `.gitignore` protection, mandatory ruling binding, evidence-archive specification and tests, plus the operator's P-1 output. Do not expand the configuration manifest or change the scientific acquisition.
