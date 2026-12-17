# TE query -- round 11: paired Scope B, revision 5 (pair-wide session lock), 2026-12-17

Addressed to the Theory Engineer. Submitted through the operator channel on 2026-12-17 (UTC).

This query answers the round-10 ruling of 2026-12-17 and requests authorisation of the first `s1` launch
under revision 5.

---

## 1. The ruling this query answers

| field | value |
| --- | --- |
| document | `docs/design/te_ruling_2026_12_17_paired_rev4_round10.md` |
| date | 2026-12-17 |
| lines | 198 |
| sha256 | `492df2c145867c6c6f39521b79be497b3331d15593265d6b98c7dc91eb7a71c2` |
| disposition as understood | ACCEPT C1-C6 and Q3; RETURN FOR CORRECTION the session lock (Q2); NOT YET AUTHORISED to create the pair anchor or launch `s1` or `s2` |

The ruling is committed verbatim in the same commit as this query. Its Q4 resubmission items are answered
below: (1) the versioned successor preregistration and (2) the updated driver with its SHA-256 are in
sections 3 and 5; (3) the updated lock tests including the explicit s1-versus-s2 concurrent-launch test
are in section 4; (4) the updated full test result is in section 4; (5) the commit and hash inventory are
in sections 5, 6 and 11.

## 2. The defect accepted

The round-10 ruling is correct, and the defect is accepted as stated. In the 2026-12-17 amendment carried
by revision 4, the session lock file was named

    tm_paired_<sha8 of the absolute pair directory>_<block>.lock

The block name was part of the lock file name, so `s1` and `s2` took two DIFFERENT lock files and a
simultaneous `s1` process and `s2` process could each acquire its own. The non-overlap requirement was
therefore not implemented. The `s2` precondition that `s1` carry `completed = true` and that the pair
anchor match is a precondition, not mutual exclusion: the completion marker can be written before the `s1`
process has exited and released its lock.

No acquisition has been launched under any revision, no pair anchor exists, and the defect never affected
a recorded measurement.

## 3. The correction in revision 5

Revision 5 (`docs/design/preregistration_paired_two_session_scopeB_2026_12_17_rev5.md`) is a VERSIONED
SUCCESSOR to revision 4. Revision 4 (`docs/design/preregistration_paired_two_session_scopeB_2026_12_16_rev4.md`,
sha256 `97045b41d808c2197cdff90d35e2eeb4c1f8b2403944618486dc5a95dbe0bbca`), revision 3 and revision 2 are
preserved unmodified in git, byte for byte. Revision 5 changes exactly ONE rule, the session lock of
section 4.1. Everything the round-10 ruling accepted -- the scope, the 30-key manifest, the 60 solves, the
48 GB predicted-memory cap, Policy B, the write-once pair anchor, the mandatory `--ruling` binding, the
frozen `.gitignore` and archiver, the write-once evidence archive, and the 2026-12-17 progress-line and
stdout-flush amendment -- is carried forward unchanged.

The lock is now ONE pair-wide exclusive process lock:

- the lock file is `tm_paired_<sha8 of the absolute pair directory>.lock`. Its identity depends on the
  ABSOLUTE PAIR DIRECTORY ALONE. `session_lock_path(pair_dir)` takes one argument and there is no block
  argument to vary, so `s1` and `s2` cannot map to two different locks. `acquire_session_lock(block,
  pair_dir)` keeps `block` for the lock payload and for the refusal message only;
- the block is recorded in the lock payload as a diagnostic (`{"pid": ..., "block": ..., "tag": ...,
  "started_utc": ...}`); it takes no part in the lock identity;
- a live holder refuses EVERY launch for that pair directory, whichever block is named: the launch exits
  non-zero before any write, the solver is never called, the pair directory is not created, and the live
  lock is never removed;
- a stale lock left by an interrupted process (dead pid) is reported, removed, and the acquisition is
  retried once; an interrupted `s1` resumes and keeps the original pair anchor and acquisition identity;
- a corrupt or unprobeable lock FAILS CLOSED: the launch is refused and the lock file is never removed;
- `s2` can acquire the pair lock only after `s1`'s final process incarnation has exited and released it,
  and the existing `s2` completion and anchor preconditions remain mandatory;
- the lock is released on every normal exit path; release refuses to drop a lock that records another
  pid.

The lock directory is `TM_PAIRED_SESSION_LOCK_DIR` (default: the system temporary directory), which is
what lets the tests plant and contend for locks without touching the real pair directory.

Correspondence with the seven required behaviours of the round-10 ruling (Q2):

| # | required behaviour | implementation and test |
| --- | --- | --- |
| 1 | `s1` claims the pair lock before creating or modifying acquisition records | the lock is acquired before any write; `test_two_simultaneous_s1_launches_cannot_overlap` asserts the refused launch created nothing (`solver.calls == []`, pair directory not created) |
| 2 | any other launch for the same pair directory, `s1` or `s2`, refused while a live process holds the lock | `test_s1_and_s2_launches_share_one_pair_wide_lock` (live `s1` holder, real `s2` launch refused); `test_two_simultaneous_s1_launches_cannot_overlap`; `test_two_simultaneous_s2_launches_cannot_overlap` |
| 3 | an interrupted process's lock recoverable by the registered dead-PID procedure | `test_an_interrupted_s1_resumes_after_the_stale_lock_is_recovered` (stale lock from a real dead pid is reported and removed, launch proceeds, all 30 keys solved, `completed = true`, no lock left) |
| 4 | an `s1` restart preserves the original pair anchor and acquisition identity | unchanged: the anchor is written once and validated, never rewritten; covered by the existing anchor tests (unchanged, still passing) and by the resume test above |
| 5 | `s2` acquires the pair lock only after `s1`'s final incarnation exited and released it | `test_s2_can_acquire_the_pair_lock_after_s1_exits` (refused while held, then `s2` claims the SAME lock path after release) |
| 6 | the existing `s2` completion and anchor checks remain mandatory | unchanged revision-4 preconditions and their tests |
| 7 | released on every normal exit path; stale lock reported and handled as preregistered; unreadable or unprobeable lock fails closed | `test_corrupt_or_unprobeable_lock_fails_closed` (corrupt JSON, and a holder pid whose probe raises); `test_a_live_lock_is_never_removed` (refusal path leaves the lock byte-identical; release refuses another pid's lock); `test_an_interrupted_s1_resumes_after_the_stale_lock_is_recovered` |

The explicitly requested s1-versus-s2 concurrent-launch test is
`test_s1_and_s2_launches_share_one_pair_wide_lock`: it starts a REAL child process that holds the pair
lock as block `s1`, then performs a REAL `s2` launch against the same pair directory and asserts the
launch is refused (`rc = 1`), that the message names the lock path, the live pid and the reason
(`s1 and s2 must never overlap`), that `s2` never reaches the solver, that `s2` created nothing at all,
and that the live `s1` lock and process are untouched. It also asserts that `session_lock_path` takes no
block argument and that neither `s1` nor `s2` appears in the lock file name.

## 4. Test evidence

Command, scoped to the mode-convergence test directory:

    python3 -m pytest -o addopts="" -q tools/host/mode_convergence/tests

Result: **153 passed, 0 failed**.

| test file | tests | group |
| --- | --- | --- |
| `tests/test_paired_scopeB.py` | 43 | revision 2 |
| `tests/test_paired_scopeB_driver.py` | 21 | revision 2 |
| `tests/test_paired_scopeB_rev3.py` | 15 | revision 4 |
| `tests/test_paired_scopeB_rev3_driver.py` | 63 | revision 5 (this submission) |
| `tests/test_paired_scopeB_rev3_archive.py` | 11 | revision 4 |

The revision-4 tests are 89 (15 + 63 + 11) and the revision-2 tests 64 (43 + 21). The driver test file
went from 55 to 63 test functions: 8 new lock tests and one renamed test.

New lock tests in `tests/test_paired_scopeB_rev3_driver.py`:

1. `test_s1_and_s2_launches_share_one_pair_wide_lock` -- live `s1` holder, concurrent `s2` refused;
2. `test_two_simultaneous_s1_launches_cannot_overlap`;
3. `test_two_simultaneous_s2_launches_cannot_overlap`;
4. `test_s2_can_acquire_the_pair_lock_after_s1_exits`;
5. `test_an_interrupted_s1_resumes_after_the_stale_lock_is_recovered`;
6. `test_a_live_lock_is_never_removed`;
7. `test_corrupt_or_unprobeable_lock_fails_closed`;
8. `test_the_pair_lock_name_is_independent_of_the_block` -- the file name is `tm_paired_<sha8>.lock` with
   `sha8` the first 8 hex digits of the SHA-256 of the absolute pair directory; two distinct pair
   directories give two distinct names; no block appears in the name.

Renamed: `test_session_lock_path_keys_on_the_pair_dir_only` (path keyed on the pair directory alone;
trailing-slash normalisation; distinct pair directories give distinct paths).

As in round 10, the test suite is offered as submitted evidence; it has not been independently
re-executed by the TE.

## 5. Hash inventory of this package

The frozen manifest is unchanged: six sources (runner, driver, analyser, archiver, `.gitignore`, solver),
`n_files = 63`.

Files added or modified in this submission:

| file | change | lines | sha256 |
| --- | --- | --- | --- |
| `docs/design/te_ruling_2026_12_17_paired_rev4_round10.md` | new (round-10 ruling, verbatim) | 198 | `492df2c145867c6c6f39521b79be497b3331d15593265d6b98c7dc91eb7a71c2` |
| `docs/design/preregistration_paired_two_session_scopeB_2026_12_17_rev5.md` | new (revision 5 preregistration) | 1411 | `52e54eba31a233ac07b3b5c34afa7f8af1c4f858f6bc2aa0454701544d2184b5` |
| `tools/host/mode_convergence/run_paired_scopeB_rev3.py` | modified (pair-wide lock; prereg path -> revision 5) | 1256 | `a9bd1bcd6a0fdb6c3a0b9588fe94dc522240720b9543d58005c5adfee9e0b0f6` |
| `tools/host/mode_convergence/tests/test_paired_scopeB_rev3_driver.py` | modified (63 tests) | 1923 | `66445f2065b0ac7e28cce163750edfaa50a2c4c2441edd08e486fe19f5565564` |
| `docs/design/te_query_round11_paired_rev5_pairwide_lock_2026_12_17.md` | new (this query) | (this file) | recorded in the commit message of the commit that adds it |

Frozen and unchanged (quoted so the TE can check them against its own records):

| file | lines | sha256 |
| --- | --- | --- |
| `tools/host/mode_convergence/analyse_paired_scopeB_rev3.py` | 2404 | `13f9d40cb2dee03924495d09dac3f208d8ec49dda0770cd0f77c44df33bea9b7` |
| `tools/host/mode_convergence/archive_paired_scopeB_rev3.py` | 624 | `ae224ee289fd31eb8b51101c30e608110785807fa52f4eaf7bc45fe65da75117` |
| `tools/host/mode_convergence/tests/test_paired_scopeB_rev3.py` | 667 | `22f78cb04709decca2efc4e64ec6e6958cc03fcff0de9a36ec2281bbaf86557a` |
| `tools/host/mode_convergence/tests/test_paired_scopeB_rev3_archive.py` | 256 | `4f83d9057118832d0a3369d880442ce3781a5465f0becc35a65891151dbdd7a7` |
| `.gitignore` | 181 | `b3ca3ceba1c8a8408af6a722c493790560466d6e1a427603c72446f48772cfb7` |
| `tools/host/mode_convergence/run_mode_convergence.py` | -- | `97380e0d4fec3be48d1994629e07da2306038150e5ff8940894b2b11118aa920` |
| `emfit/mode2d.py` (compiled extension) | -- | `d78b282d59757b27c7b177785bc771272ec0f9efc64b688d3154c90a84e805ca` |
| `docs/design/te_ruling_2026_12_16_paired_rev3_round9.md` (bound ruling) | 172 | `332e34e6845bf59b78e57a2def41c50b7e3f2c6357e4d7c48655228cf334a9ea` |
| `docs/design/preregistration_paired_two_session_scopeB_2026_12_17_rev3.md` | 1016 | `c5bd114932cfa7214bc963433d668985756cd62b24788c66c5be073b3cd14031` |
| `docs/design/preregistration_paired_two_session_scopeB_2026_12_16_rev4.md` | 1360 | `97045b41d808c2197cdff90d35e2eeb4c1f8b2403944618486dc5a95dbe0bbca` |
| `docs/design/preregistration_paired_two_session_scopeB_2026_12_17_rev3.configs.csv` (30 rows) | -- | `ade19145d66514de6eb8ef38abf7c3373d6f8850d0dbde19ee169af51ee0dcab` |

## 6. The commit

All five files above are in ONE commit on branch `ui/revive`, subject line:

    paired scopeB rev5: pair-wide session lock (TE round-10 correction) + round-11 query

The commit message carries this same hash inventory, including the sha256 of this query file. A document
cannot quote its own commit id; the id is the one that carries that subject line in the git log, and the
operator reports it with this query.

## 7. What is unchanged

- Scope B: three physical boxes at three mesh spacings; six uniform-fill control combinations.
- 30 keys per block, 2 blocks (`s1`, `s2`), 60 solves, serial execution, one host, two process sessions.
- `--max-gb 48`, never raised after a failure.
- Policy B and the write-once pair anchor.
- `--ruling` mandatory on every launch, bound into the anchor; the round-9 ruling as the bound ruling.
- The separate write-once evidence archive and its verification mode.
- No automatic aggregation, no numerical T_id.
- The revision-2 `pairedB` outputs remain historical diagnostic evidence only.
- The 30-key configuration manifest `...rev3.configs.csv` is byte-identical to the revision-2 manifest.

## 8. Current state

- No pair anchor exists: `tools/host/mode_convergence/out/paired/pairedB_rev3/` does not exist.
- No solve has been launched under revision 5 (or under any revision of this pair).
- No session-lock file is present.
- Round 11 is open; `s1` and `s2` remain unauthorised until the TE issues a launch authorisation.

## 9. The round-11 request

**Authorise the first `s1` launch under revision 5**, with the standing command:

    python3 tools/host/mode_convergence/run_paired_scopeB_rev3.py --block s1 --max-gb 48 --ruling docs/design/te_ruling_2026_12_16_paired_rev3_round9.md

`s2` remains a separate authorisation, conditional on `s1` completing and passing its full provenance,
record and retention checks.

## 10. One open question for the TE

`--ruling` is a launch argument, and at the first launch the driver hashes the named ruling file and
freezes its path and sha256 into the write-once pair anchor; a later launch naming a different ruling is
refused. The round-10 ruling accepted the round-9 ruling (`332e34e6...`, 172 lines) as the mandatory anchor
binding, so the plan is that the `s1` launch names the round-9 ruling, as the standing command above does.

**Question:** if the TE intends the round-11 ruling itself to be the bound ruling instead, please name its
expected path and sha256 in the authorisation, because the answer is needed BEFORE the first `s1` launch
(after it, the anchor is written once and never rewritten). With no such instruction we will keep the
round-9 ruling as the bound ruling, per the round-10 acceptance.

## 11. How to verify this submission

    sha256sum docs/design/te_ruling_2026_12_17_paired_rev4_round10.md \
              docs/design/preregistration_paired_two_session_scopeB_2026_12_17_rev5.md \
              tools/host/mode_convergence/run_paired_scopeB_rev3.py \
              tools/host/mode_convergence/tests/test_paired_scopeB_rev3_driver.py
    wc -l docs/design/preregistration_paired_two_session_scopeB_2026_12_17_rev5.md \
          tools/host/mode_convergence/run_paired_scopeB_rev3.py \
          tools/host/mode_convergence/tests/test_paired_scopeB_rev3_driver.py
    git log --oneline -5
    python3 -m pytest -o addopts="" -q tools/host/mode_convergence/tests    # expect 153 passed

-- end of round-11 query --
