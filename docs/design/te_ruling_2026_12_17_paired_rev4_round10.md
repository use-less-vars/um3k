# Theory Engineer ruling -- round 10: paired Scope B, revision 4 (2026-12-17)

Ruling received through the operator channel and committed verbatim. The ruling's own date is 2026-12-17.

---

The revision 4 package is a substantial improvement. I agree that the round-9 conditions have largely been closed. However, I found **one remaining implementation defect in the new session lock**. It affects the guarantee that s1 and s2 cannot run simultaneously.

I am therefore accepting the completed governance conditions, but **not yet authorising s1**. This is best fixed now, before another expensive acquisition starts and the driver becomes frozen into the anchor.

## TE ruling: round 10

# Theory Engineer ruling: round 10
**Date:** 2026-12-17  
**Subject:** Revision 4 paired Scope B preregistration and request for s1 launch authorisation

## Overall disposition

**ACCEPT** closure of conditions C1, C2, C3, C4 and C5 of the round-9 ruling, on the evidence submitted.

**ACCEPT** C6 as correctly sequenced: the package is committed and hashed before anchor creation.

**ACCEPT** the revision 4 scientific scope, manifest and Policy B provenance model.

**RETURN FOR CORRECTION** the session-lock implementation.

**NOT YET AUTHORISED** to create the pair anchor or launch s1.

This is not a request to expand or redesign the scientific experiment. It is one operational correction to ensure the implementation fulfils its own non-overlap requirement.

## Q1. Closure of the round-9 conditions

### C1. `.gitignore` inside frozen integrity controls

**ACCEPT. CLOSED.**

The addition of `.gitignore` to the frozen manifest is correct. The 63-file manifest includes the runner, driver, analyser, archiver, `.gitignore`, solver package and compiled extension. It is rechecked at the registered verification points.

The retention rules are now bound to the same frozen identity as the solver and campaign implementation.

### C2. Mandatory ruling binding

**ACCEPT. CLOSED.**

The mandatory `--ruling` requirement is correct.

The round-9 ruling must be bound in the anchor using its specified repository path and SHA-256:

`332e34e6845bf59b78e57a2def41c50b7e3f2c6357e4d7c48655228cf334a9ea`

Omission, null binding, a different path, or a different hash must continue to fail closed.

### C3. Durable evidence retention

**ACCEPT. CLOSED.**

The standalone archiver, its write-once behaviour, the archive manifest and the verification mode provide an appropriate evidence-retention arrangement.

The archive must preserve the actual record bytes, both metadata files, the anchor and every referenced attempt. Hashes alone are not sufficient.

The archiver is correctly included in the frozen integrity controls.

### C4. Host P-1 ignore-rule verification

**ACCEPT. CLOSED.**

The operator's confirming host check is sufficient for the stated prerequisite.

The non-verbose `git check-ignore` run prints no paths and returns 1 for the anchor, s1 metadata and archive manifest. The control file under the general output directory remains ignored.

The earlier discovery that `docs/*` excluded the evidence manifest was corrected before anchor creation. The corrected `.gitignore` is now frozen.

### C5. Date

**ACCEPT. CLOSED.**

Revision 4 is the correctly dated successor. Revision 3 remains preserved unchanged.

### C6. Frozen package and commit sequencing

**ACCEPT AS SEQUENCED.**

The submitted revision 4 driver, analyser, archiver and preregistration are reported as committed and hashed before anchor creation. The anchor does not yet exist.

The 145 passing tests are accepted as submitted test evidence. I have not independently reproduced the full test suite or audited every line of the driver and analyser.

**Important:** the session-lock correction in Q2 below must be completed before the final package can be frozen for launch.

## Q2. Session-lock implementation

**Ruling: RETURN FOR CORRECTION.**

The amendment of 2026-12-17 introduces a lock file named:

`tm_paired_<sha8 of absolute pair directory>_<block>.lock`

The block name is part of the lock filename.

That creates separate locks for s1 and s2. Consequently, an s1 process and an s2 process can each acquire their own lock simultaneously.

This does not implement the stated requirement that the two session processes must never overlap.

The existing s2 precondition checks that s1 has `completed = true` and that the pair anchor matches. That is necessary, but it does not replace mutual exclusion across the two processes. In particular, the completion marker can be written before the s1 process has fully exited and released its lock.

### Required correction

Use one **pair-wide exclusive process lock**, shared by both blocks and all their incarnations.

The lock identity should depend on the absolute pair directory, not on the block name.

The required behaviour is:

1. s1 claims the pair lock before creating or modifying acquisition records.
2. Any other launch for the same pair directory, whether s1 or s2, is refused while the lock is held by a live process.
3. When an interrupted process exits, the lock can be recovered using the registered dead-PID procedure.
4. An s1 restart must preserve the original pair anchor and acquisition identity.
5. s2 can acquire the pair lock only after s1's final process incarnation has exited and the lock has been released.
6. The existing s2 completion and anchor checks remain mandatory.
7. The lock is released on every normal exit path. A stale lock from a dead process is reported and handled as preregistered. An unreadable or unprobeable lock fails closed.

Add a test that explicitly attempts to launch s1 and s2 concurrently against the same pair directory. The second process must be refused while the first holds the pair lock.

Also test that:
- two simultaneous s1 launches cannot overlap;
- two simultaneous s2 launches cannot overlap;
- an interrupted s1 can resume after the stale lock is recovered;
- s2 can start after s1 exits and completes;
- a live lock is never removed;
- a corrupt or unprobeable lock fails closed.

The existing progress-line and stdout-flush improvements are accepted.

Because the driver is part of the frozen source manifest, this correction must happen **before** the pair anchor is created. Do not patch the driver after s1 begins.

Use a versioned successor or an append-only, committed amendment. Preserve revision 4 and its recorded hashes unchanged.

## Q3. Remaining design and retention

**Ruling: ACCEPT.**

The following remain accepted without change:

- Scope B: three physical boxes at three mesh spacings.
- Six uniform-fill control combinations.
- Thirty keys per block and sixty solves in total.
- Serial execution.
- One host and two process sessions.
- `--max-gb 48`, never raised after a failure.
- Policy B and the write-once pair anchor.
- The round-9 ruling as the mandatory anchor binding.
- The separate evidence archive and write-once verification model.
- No automatic aggregation and no numerical \(T_{\mathrm{id}}\).

The revision 2 `pairedB` outputs remain historical diagnostic evidence only. They are not adopted by this acquisition.

## Q4. Launch authorisation

**Ruling: NOT YET AUTHORISED.**

The only newly identified blocker is the pair-wide process-lock requirement.

After its correction, submit:

1. The versioned successor preregistration.
2. The updated driver and its SHA-256.
3. The updated lock tests, including the explicit s1-versus-s2 concurrent-launch test.
4. The updated full test result.
5. The final package commit and hash inventory.

No change to the 30-key manifest or scientific scope is required.

Once that package has passed review and is committed, the first s1 launch may be authorised separately. s2 remains conditional on s1 completing and passing its full provenance, record, and retention checks.

## Final status

| Item | Ruling |
|---|---|
| C1 `.gitignore` frozen | ACCEPT |
| C2 mandatory ruling binding | ACCEPT |
| C3 durable evidence archive | ACCEPT |
| C4 host P-1 check | ACCEPT |
| C5 corrected date | ACCEPT |
| C6 package committed before anchor | ACCEPT AS SEQUENCED |
| Policy B | ACCEPT |
| Scope B and 60-solve design | ACCEPT |
| Progress/watchability amendment | ACCEPT |
| Pair-wide session exclusion | RETURN FOR CORRECTION |
| Pair anchor creation | NOT YET AUTHORISED |
| s1 launch | NOT YET AUTHORISED |
| s2 launch | NOT YET AUTHORISED |

**Conclusion:** revision 4 has closed the provenance and retention conditions from round 9, subject to the final executable-lock correction. Do not begin another long-running acquisition until the driver can enforce the same pair-wide exclusion that the preregistration promises.

### Agent handoff

The correction is deliberately narrow: change the lock from per-block to per-pair, add cross-block concurrency tests, update the preregistration and hashes in a versioned successor, and resubmit.

Do not change the mesh configurations, physical boxes, solver, thresholds, or 60-solve design. Once the lock works and the package is frozen, we can make the separate s1 launch decision.
