# Theory Engineer ruling -- round 11: paired Scope B, revision 5 (pair-wide session lock), 2026-12-17

Ruling received through the operator channel and committed verbatim. The ruling's own date is 2026-12-17.

---

## TE ruling: round 11

**Decision: ACCEPT revision 5 and AUTHORISE the first `s1` launch, subject to the pre-launch checks below.**

The correction addresses the specific defect returned in round 10. The lock is now keyed to the pair directory alone, rather than to the block name. This is the essential property: an active `s1` process and an attempted `s2` process must contend for the same exclusive lock.

The submitted tests cover the important cases, including a real concurrent `s1` holder refusing an `s2` launch, interrupted-session recovery, and refusal to remove a live or corrupt lock. The reported result is 153 passed, 0 failed. I accept this as submitted test evidence, not as an independently rerun code audit.

# Theory Engineer ruling: round 11
**Date:** 2026-12-17  
**Subject:** Revision 5 paired Scope B acquisition, pair-wide session lock  
**Scope:** First s1 launch authorisation

## Overall disposition

**ACCEPT** the revision 5 pair-wide lock design as the correction required by round 10.

**ACCEPT** the reported lock tests and test result as submitted evidence.

**ACCEPT** revision 5 as the successor preregistration for the existing Scope B acquisition.

**AUTHORISE the first s1 launch**, subject to the operational preflight conditions below.

**DO NOT AUTHORISE s2 at this stage.** s2 remains conditional on s1 completing and passing its full admission checks, followed by a separate TE decision.

No change to the scientific scope, manifest, solver, aggregation rules or numerical acceptance criteria is authorised.

## Q1. Pair-wide lock

**Ruling: ACCEPT.**

Revision 5 corrects the round-10 defect.

The lock identity is now derived from the absolute pair directory alone:

`tm_paired_<sha8 of the absolute pair directory>.lock`

The block name is diagnostic information in the lock payload. It does not participate in the lock filename.

This is the right design. It means s1 and s2 contend for the same lock, as do multiple launches of either block.

The submitted evidence addresses the seven requirements of the round-10 ruling:

- Lock acquired before acquisition records are written.
- A live lock refuses every launch for that pair directory.
- Dead-process recovery is implemented.
- An s1 restart retains the original anchor.
- s2 can acquire the lock only after s1 releases it.
- The existing s2 completion and anchor checks remain mandatory.
- Corrupt or unprobeable locks fail closed, and a live lock is not removed.

The explicit real-process s1-versus-s2 test is particularly important. It demonstrates the cross-block exclusion that was missing from revision 4.

The test suite result is accepted as reported:

**153 passed, 0 failed.**

I have not independently rerun those tests or inspected the complete source implementation. The ruling therefore accepts the submitted evidence and does not claim an independent code audit.

### Lock-directory operating condition

The lock directory is configurable through `TM_PAIRED_SESSION_LOCK_DIR`, defaulting to the system temporary directory.

For the actual acquisition, the resolved absolute lock directory must remain identical across:

- the initial s1 launch;
- every s1 restart;
- the s2 launch and any s2 restart.

The operator must record the resolved directory in the acquisition log and must not change the setting between these launches. The test-only override must not accidentally be used to give s2 a different lock location.

A change of lock directory after acquisition begins is a deviation and requires the acquisition to stop for TE review.

## Q2. Governing ruling binding

**Ruling: ACCEPT the round-9 ruling as the required anchor binding.**

The required `--ruling` argument remains:

`docs/design/te_ruling_2026_12_16_paired_rev3_round9.md`

SHA-256:

`332e34e6845bf59b78e57a2def41c50b7e3f2c6357e4d7c48655228cf334a9ea`

Do not substitute this round-11 authorisation for that bound ruling. Round 10 explicitly required the round-9 ruling to be frozen in the anchor, and revision 5 correctly preserves that arrangement.

The round-11 ruling supplies the new launch decision. It does not replace the previously designated governing document.

The anchor must be created with the round-9 ruling path and hash non-null and unchanged.

## Q3. Revision 5 and retained evidence

**Ruling: ACCEPT.**

The revision 5 package retains the accepted Scope B design:

- 3 physical boxes;
- 3 mesh spacings;
- both closure conditions;
- 6 uniform-fill control combinations;
- 30 keys per block;
- 2 blocks;
- 60 solves in total;
- serial execution on one host;
- `--max-gb 48`, never raised after a failure.

The 63-file frozen source manifest, mandatory ruling binding, write-once anchor, `.gitignore` protection, evidence archiver and previously accepted retention arrangements remain in force.

The revision 2 `pairedB` outputs remain historical diagnostic evidence only. They are not adopted, moved, overwritten or used as records in revision 5.

### Record wording correction

The round-11 query states that no acquisition has been launched under any revision. That wording is too broad, because the revision 2 acquisition was previously launched and subsequently ruled inadmissible.

The accurate statement is:

> No acquisition has been launched under revision 5, and no revision 5 pair anchor exists. The revision 2 acquisition was launched, then ruled inadmissible as preregistered evidence. Its outputs remain preserved as historical diagnostic records.

Append this clarification to the round-11 query or its incident record. It does not change the revision 5 scientific scope or launch authority.

## Q4. s1 launch authorisation

**Ruling: AUTHORISED.**

The operator may create the revision 5 pair anchor and launch s1 using:

```bash
python3 tools/host/mode_convergence/run_paired_scopeB_rev3.py \
  --block s1 \
  --max-gb 48 \
  --ruling docs/design/te_ruling_2026_12_16_paired_rev3_round9.md
```

Before launch, confirm:

1. The revision 5 package and its listed hashes are unchanged.
2. The pair directory does not already exist with an anchor or stale acquisition data.
3. No live or unexplained lock exists for this pair directory.
4. The resolved lock directory is recorded and will remain the same for all subsequent launches.
5. The operator's source-tree and environment preflight checks pass.
6. The bound round-9 ruling is present and matches the frozen SHA-256.

If any check fails, do not launch. Preserve the output and request a ruling on the specific deviation.

Once the anchor is created, it is write-once. Do not amend it, refresh it or replace it.

### s1 restart rules

An interrupted s1 may be resumed only using the registered revision 5 driver and the same pair directory and anchor.

Only one restart process may be launched at a time. A live process lock must never be removed. A stale lock may be handled only through the registered dead-PID procedure. Do not manually delete it to force a restart.

The block must preserve all incarnations, records, attempts and failure information.

### s2 remains unauthorised

s2 is not authorised by this ruling.

After s1 finishes, run the frozen analysis and verify:

- all required records and attempts;
- the pair anchor and frozen source identity;
- environment and incarnation provenance;
- source-tree integrity;
- successful retention and archive verification;
- all required Level-1 admission checks.

Submit the resulting s1 evidence for TE review. Only after s1 passes those checks will s2 receive a separate launch authorisation.

## Final status

| Item | Ruling |
|---|---|
| Pair-wide lock design | ACCEPT |
| Cross-block concurrency test | ACCEPT as submitted evidence |
| Stale-lock and corrupt-lock handling | ACCEPT as submitted evidence |
| 153 tests | ACCEPT as reported |
| Revision 5 preregistration | ACCEPT |
| Round-9 ruling binding | ACCEPT |
| Revision 2 evidence preservation | REQUIRED |
| s1 launch | **AUTHORISED** |
| s1 restart | AUTHORISED under revision 5 rules |
| s2 launch | NOT YET AUTHORISED |

**Conclusion:** the pair-wide lock corrects the remaining defect from round 10. Revision 5 is accepted, and the first s1 launch is authorised under the specified command and operating conditions. Preserve all records and allow the registered acquisition to run without changing its scientific scope or acceptance rules.

**Agent instruction:** proceed with the s1 preflight and launch. Do not start s2 automatically when s1 finishes. Preserve the completed s1 evidence and return it for review first.

This is the first formal launch authorisation for the fresh paired Scope B acquisition.
