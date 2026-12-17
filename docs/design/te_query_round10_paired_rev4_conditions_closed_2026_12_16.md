# TE query -- round 10: paired Policy-B acquisition, conditions of the round-9 ruling closed (revision 4)

| Field | Value |
| --- | --- |
| Title | TE query -- round 10: conditions of the round-9 ruling closed in revision 4 and request for `s1` authorisation |
| Date | 2026-12-16 (UTC), amended 2026-12-17 |
| From / to | the system engineer (workspace agent) to the TE engineer |
| Re | `docs/design/te_ruling_2026_12_16_paired_rev3_round9.md`, ACCEPT WITH CONDITIONS, sha256 `332e34e6845bf59b78e57a2def41c50b7e3f2c6357e4d7c48655228cf334a9ea` |
| Status | OPEN -- confirmation of closure and authorisation of `s1` are requested; no solve has been launched and no anchor exists |
| Campaign | `tools/host/mode_convergence` (box convergence of `emfit.mode2d.solve_modes_mixed`), Scope B, tag `pairedB_rev3` |
| Records covered | the revision 4 preregistration `docs/design/preregistration_paired_two_session_scopeB_2026_12_16_rev4.md` (1360 lines, sha256 `97045b41d808c2197cdff90d35e2eeb4c1f8b2403944618486dc5a95dbe0bbca`), its driver, analyser, archiver and tests, its manifest and the frozen `.gitignore` (section 3) |
| Solver-physics change | none -- revision 4 changes binding, manifest and retention controls only |
| Predecessor ruling | round-9 ruling of 2026-12-16 (above); governing ruling `docs/design/te_ruling_2026_12_15_scopeB_preregistration.md`; incident ruling of 2026-12-16, section 12 of `docs/design/paired_scopeB_incident_2026_12_16.md` |

## 1. What is being asked

The round-9 ruling returned **ACCEPT WITH CONDITIONS** on revision 3 and did **not** authorise `s1` or `s2`.
This packet closes those conditions in a **VERSIONED SUCCESSOR**, revision 4
(`docs/design/preregistration_paired_two_session_scopeB_2026_12_16_rev4.md`), which carries the corrected date
and leaves the committed revision 3 bytes untouched, and asks the TE for two things: **(a) confirmation that
the conditions are closed** as recorded in section 2 below, and **(b) authorisation of `s1`**, launched with
`docs/design/te_ruling_2026_12_16_paired_rev3_round9.md` bound via `--ruling` and frozen in the anchor
`pair.json`. `s2` remains conditioned on `s1` completing and passing its checks, exactly as the ruling
requires; it is not requested now. **No solve has been run and no anchor exists**: nothing under
`tools/host/mode_convergence/out/paired/pairedB_rev3/` has been created.

## 1a. Amendment of 2026-12-17

Commit `efc9bd6` changed the driver and its tests, and the preregistration and this query were amended on
2026-12-17 so that the text matches the code. **Nothing in the closure table of section 2 is affected**:
C1-C6 concern ruling binding, the frozen manifest, evidence retention and the `.gitignore` finding, and
none of them is touched. What changed:

- **the session lock of section 4.1.** Section 4.1 of the previous revision stated the requirement that
  the two session processes must not overlap in time **without an implementation**. It is now implemented
  and tested: on launch, before any record is written, the driver atomically claims a lock file in the
  system temporary directory, named `tm_paired_<sha8 of the absolute pair directory>_<block>.lock` and
  never inside the pair directory, created with `O_CREAT|O_EXCL` and released on every exit path; a lock
  held by a live pid refuses the launch (fatal, naming the pid, the lock file and the remedy), a lock left
  behind by a dead pid is reported, removed and the claim retried once, and a corrupt or unprobeable lock
  fails closed. Section 4.1 of the preregistration is amended to describe the implemented lock.
- **watchability.** The driver prints a progress line before each solve --
  `[s1] 07/30 starting key=<key> attempt=<n> predicted_wall=<seconds to 1 decimal place, or unknown>` --
  and `say()` flushes stdout unconditionally, so a redirected log shows progress live; the longest case is
  predicted at ~13.5 h and the driver was otherwise silent for that whole period.
- **tests.** 16 new driver tests: 11 for the session lock and 5 for watchability. The totals are now **81
  revision-4 tests** (15 + 55 + 11) and 64 revision-2 tests, **145 passed, 0 failed**.
- **sections amended:** the preregistration 4.1 (the lock), 13 (driver line count and sha256, test totals)
  and 14-C6 (driver sha256), its status section and its revision history; this query in the inventory of
  section 3, its test totals in section 5 and this subsection. Driver sha256 now
  `a748245f82e52c7ffe93b58bd4d624735a581bff2a7b91454058a3857b82ec84`, 1243 lines; no record schema, no
  manifest, no mapping and no acceptance criterion changed.

Round 10 remains **OPEN** and unanswered; no anchor exists and no solve has been launched.

## 2. Closure table

| Condition | How closed | Evidence (file + sha256) |
| --- | --- | --- |
| **C1** `.gitignore` inside the frozen integrity controls | Option 1 adopted. `hash_sources()` returns **six** frozen sources -- `runner`, `driver`, `analyser`, `archiver`, `gitignore`, `solver`; the anchor `file_hashes` carries the `'.gitignore'` entry and the archiver path; `n_files` = **63**; `.gitignore` is re-hashed at launch start and block end and by analyser check 10, and checks 7 and 9 fail without it; the analyser refuses an anchor whose `file_hashes` lacks either key. The sixth source `gitignore` is `.gitignore`, sha256 `b3ca3ceba1c8a8408af6a722c493790560466d6e1a427603c72446f48772cfb7`, inside the frozen manifest. **CLOSED.** | driver `tools/host/mode_convergence/run_paired_scopeB_rev3.py`, sha256 `a748245f82e52c7ffe93b58bd4d624735a581bff2a7b91454058a3857b82ec84`; analyser `tools/host/mode_convergence/analyse_paired_scopeB_rev3.py`, sha256 `13f9d40cb2dee03924495d09dac3f208d8ec49dda0770cd0f77c44df33bea9b7`; the four new analyser tests `test_anchor_without_gitignore_in_file_hashes_is_refused`, `test_anchor_without_archiver_in_file_hashes_is_refused`, `test_anchor_with_null_ruling_is_refused_by_analyser`, `test_meta_with_null_ruling_is_refused` in `tools/host/mode_convergence/tests/test_paired_scopeB_rev3.py`, sha256 `22f78cb04709decca2efc4e64ec6e6958cc03fcff0de9a36ec2281bbaf86557a` |
| **C2** ruling binding mandatory, never null | `--ruling` is declared `required=True`: a launch without it is refused at argument parsing, **before any write**. The anchor freezes `governing_docs.ruling` as `{path, sha256}` and never rewrites it. Later launches refuse an anchored ruling that is null or malformed, a blank `--ruling`, and a `--ruling` whose path or sha256 differs from the frozen value. Analyser check 10 and check 11 **fail** on a null ruling instead of skipping it. Bound ruling sha256 `332e34e6845bf59b78e57a2def41c50b7e3f2c6357e4d7c48655228cf334a9ea`. **CLOSED.** | 8 new driver tests in `tools/host/mode_convergence/tests/test_paired_scopeB_rev3_driver.py`, sha256 `4cf72d76fc3829477153e419cd4f3b1b8fe10811b28e7710b1abdfccf9bbccf0`: `test_missing_ruling_is_refused_before_any_write`, `test_anchor_freezes_ruling_archiver_and_gitignore`, `test_relaunch_with_a_different_ruling_is_refused`, `test_relaunch_with_ruling_at_another_path_is_refused`, `test_s2_resume_with_the_same_ruling_is_accepted`, `test_anchor_with_null_ruling_is_refused`, `test_check_governing_docs_null_entry_is_fatal`, `test_parse_args_ruling_is_required`; 2 analyser tests, names in the C1 row |
| **C3** evidence retention | Section 4.9 of the revision 4 preregistration specifies retention: the standalone archiver writes all raw records into `docs/design/paired_scopeB_rev3_evidence/` under manifest schema `pairedB_rev3_evidence_manifest_v1`, with verification as the default mode and `--write` writing once only (atomic). The archiver is itself a protected path inside the frozen manifest (C1). **CLOSED.** | `tools/host/mode_convergence/archive_paired_scopeB_rev3.py`, 624 lines, sha256 `ae224ee289fd31eb8b51101c30e608110785807fa52f4eaf7bc45fe65da75117`; 11 archiver tests in `tools/host/mode_convergence/tests/test_paired_scopeB_rev3_archive.py`, sha256 `4f83d9057118832d0a3369d880442ce3781a5465f0becc35a65891151dbdd7a7`; prereg section 4.9, sha256 `97045b41d808c2197cdff90d35e2eeb4c1f8b2403944618486dc5a95dbe0bbca` |
| **C4** operator P-1 host check of the ignore rules | **RAN ON THE HOST, 2026-12-16.** `git check-ignore` cannot be exercised from the acquisition container: the container has no git binary (`/bin/sh: 1: git: not found`, rc 127). The operator ran the exact command recorded in section 6 on the host and its output is recorded there verbatim. It found that `pair.json` and `s1/meta.json` are **NOT** ignored -- the pairedB_rev3 retention exception works -- but that `docs/design/paired_scopeB_rev3_evidence/manifest.json` **WAS** ignored by the pre-existing `docs/*` rule (`.gitignore:160:docs/*`), so the archive would not have been committable. The finding is resolved by the successor `.gitignore` block of 2026-12-16, appended before any anchor existed, which re-includes `docs/design/` and `docs/design/paired_scopeB_rev3_evidence/`. **CLOSED.** The confirming re-run after the successor block shows the anchor's last matching pattern is the negation at line 167 (`.gitignore:167:!tools/host/mode_convergence/out/paired/pairedB_rev3/pair.json`), the non-verbose form prints nothing and returns 1, and the control path `tools/host/mode_convergence/out/table.csv` is still ignored by line 157 `tools/host/mode_convergence/out/*`. The confirming output is in section 6. | Command and output in section 6; the resulting `.gitignore`, 181 lines, sha256 `b3ca3ceba1c8a8408af6a722c493790560466d6e1a427603c72446f48772cfb7`, quoted with its five added pattern lines and the successor block in section 5.2 of the revision 4 preregistration |
| **C5** the date | Revision 4 is dated **2026-12-16 (UTC)**. The committed revision 3 bytes are unchanged, byte for byte; revision 4 is the versioned successor that carries the corrected date. **CLOSED.** | `docs/design/preregistration_paired_two_session_scopeB_2026_12_17_rev3.md`, 1016 lines, sha256 `c5bd114932cfa7214bc963433d668985756cd62b24788c66c5be073b3cd14031` (unaltered); revision 4 prereg sha256 `97045b41d808c2197cdff90d35e2eeb4c1f8b2403944618486dc5a95dbe0bbca` |
| **C6** final frozen package committed and hashed before anchor creation | **SEQUENCED.** The revision 4 code and the revision 4 preregistration are committed (branch `ui/revive`, commits `268d5d6` and `145e939`, with the amendment of 2026-12-17 in commit `efc9bd6`, section 1a) **before** any anchor is created, with their hashes recorded in the commit and in this packet. No anchor exists; `s1` and `s2` are **NOT authorised**. The TE grants the `s1` authorisation, with the round-9 ruling bound in the anchor; `s2` becomes authorised only after `s1` has completed and its checks pass. Any change to a protected path after anchor creation is a stop, with no refresh. | Commit `268d5d6` (revision 4 code and preregistration), commit `145e939` (correction of the frozen-file count in the commit record, section 3) and commit `efc9bd6` (amendment of 2026-12-17, section 1a); the hashes in section 3 of this packet |

## 3. Revision-4 artefact inventory

| File | lines | sha256 |
| --- | --- | --- |
| `docs/design/preregistration_paired_two_session_scopeB_2026_12_16_rev4.md` | 1360 | `97045b41d808c2197cdff90d35e2eeb4c1f8b2403944618486dc5a95dbe0bbca` |
| `tools/host/mode_convergence/run_paired_scopeB_rev3.py` | 1243 | `a748245f82e52c7ffe93b58bd4d624735a581bff2a7b91454058a3857b82ec84` |
| `tools/host/mode_convergence/analyse_paired_scopeB_rev3.py` | 2404 | `13f9d40cb2dee03924495d09dac3f208d8ec49dda0770cd0f77c44df33bea9b7` |
| `tools/host/mode_convergence/archive_paired_scopeB_rev3.py` | 624 | `ae224ee289fd31eb8b51101c30e608110785807fa52f4eaf7bc45fe65da75117` |
| `tools/host/mode_convergence/tests/test_paired_scopeB_rev3.py` | 667 | `22f78cb04709decca2efc4e64ec6e6958cc03fcff0de9a36ec2281bbaf86557a` |
| `tools/host/mode_convergence/tests/test_paired_scopeB_rev3_driver.py` | 1700 | `4cf72d76fc3829477153e419cd4f3b1b8fe10811b28e7710b1abdfccf9bbccf0` |
| `tools/host/mode_convergence/tests/test_paired_scopeB_rev3_archive.py` | 256 | `4f83d9057118832d0a3369d880442ce3781a5465f0becc35a65891151dbdd7a7` |

Supporting files, now inside the frozen integrity controls or named in the anchor:

- `.gitignore` -- content changed by the 2026-12-16 successor block (the evidence and design-document
  exceptions), 181 lines, sha256 `b3ca3ceba1c8a8408af6a722c493790560466d6e1a427603c72446f48772cfb7`;
  it is inside the frozen manifest as the sixth source key `gitignore`;
- configurations CSV manifest -- unchanged, `docs/design/preregistration_paired_two_session_scopeB_2026_12_17_rev3.configs.csv`,
  30 rows, sha256 `ade19145d66514de6eb8ef38abf7c3373d6f8850d0dbde19ee169af51ee0dcab`;
- revision 3 preregistration -- unchanged, `docs/design/preregistration_paired_two_session_scopeB_2026_12_17_rev3.md`,
  1016 lines, sha256 `c5bd114932cfa7214bc963433d668985756cd62b24788c66c5be073b3cd14031`;
- runner `tools/host/mode_convergence/run_mode_convergence.py` -- unchanged, sha256
  `97380e0d4fec3be48d1994629e07da2306038150e5ff8940894b2b11118aa920`;
- solver `emfit/mode2d.py` -- unchanged, sha256
  `d78b282d59757b27c7b177785bc771272ec0f9efc64b688d3154c90a84e805ca`.

**The frozen file-hash manifest has `n_files` = 63**: 5 named files (runner, driver, analyser, archiver,
`.gitignore`), 57 `emfit` package files including `emfit/mode2d.py`, and 1 compiled extension
`build/cpp/emfit_core.cpython-312-x86_64-linux-gnu.so`. Both the code and the revision 4 preregistration
state 63.

One correction for the record: the earlier commit message of `268d5d6` wrote "n_files 62 -> 64". That was a
miscount in the message. The measured value is **63**; the tree and the code are unaffected, and the
correction is recorded in commit `145e939`.

## 4. What changed in code

- **driver** (`run_paired_scopeB_rev3.py`): `ARCHIVER_REL` added and `hash_sources()` now returns six entries
  (`runner`, `driver`, `analyser`, `archiver`, `gitignore`, `solver`); `flat_file_hashes()` adds the
  `.gitignore` and archiver paths; `--ruling` is `required=True`; the ruling is frozen in the anchor
  (`governing_docs.ruling`) and re-checked on every launch (blank, null, wrong path or wrong sha256 refused);
  `check_governing_docs()` treats a null ruling entry as fatal; `PREREG_REL` now names the revision 4
  preregistration.
- **analyser** (`analyse_paired_scopeB_rev3.py`): the flat file map is derived from the six source keys (63
  files); the pair-anchor validation refuses a null or malformed `governing_docs.ruling` and a `file_hashes`
  that lacks `.gitignore` or the archiver path; check 10 and check 11 **fail** on a null ruling rather than
  skipping it.
- **new archiver** (`archive_paired_scopeB_rev3.py`, 624 lines): standalone; verification is the default mode;
  `--write` writes once only and atomically.
- **tests**: 8 new driver tests, 4 new analyser tests, and the 11 archiver tests.
- **cosmetic**: the driver docstring usage block backslashes were fixed; no behaviour change.

## 5. Test evidence

`python3 -m pytest -o addopts="" -q` on the five paired test files: **145 passed, 0 failed** -- 15 + 55 + 11 =
**81 revision-4 tests**, plus 43 + 21 = **64 revision-2 tests**, unchanged.

New tests named: driver -- `test_missing_ruling_is_refused_before_any_write`,
`test_anchor_freezes_ruling_archiver_and_gitignore`, `test_relaunch_with_a_different_ruling_is_refused`,
`test_relaunch_with_ruling_at_another_path_is_refused`, `test_s2_resume_with_the_same_ruling_is_accepted`,
`test_anchor_with_null_ruling_is_refused`, `test_check_governing_docs_null_entry_is_fatal`,
`test_parse_args_ruling_is_required`; analyser -- `test_anchor_with_null_ruling_is_refused_by_analyser`,
`test_anchor_without_gitignore_in_file_hashes_is_refused`,
`test_anchor_without_archiver_in_file_hashes_is_refused`, `test_meta_with_null_ruling_is_refused`; archiver --
the 11 tests in `tools/host/mode_convergence/tests/test_paired_scopeB_rev3_archive.py`.

The 16 tests added by the amendment of 2026-12-17 (11 for the session lock, 5 for watchability) are listed in section 1a.

## 6. P-1, the operator host check (ran on the host; finding resolved by the .gitignore successor block)

The command below was run on the host as P-1 on 2026-12-16. The operator re-ran it -- and ran the non-verbose
and control forms -- on the host on 2026-12-16 **after** the `.gitignore` successor block. The re-run has
happened and its output is recorded below, after the original run.

```
git check-ignore -v tools/host/mode_convergence/out/paired/pairedB_rev3/pair.json tools/host/mode_convergence/out/paired/pairedB_rev3/s1/meta.json docs/design/paired_scopeB_rev3_evidence/manifest.json ; echo rc=$?
```

What the check covers: `pair.json` and `s1/meta.json` are **NOT** ignored; nothing else under
`tools/host/mode_convergence/out/paired/pairedB_rev3/` becomes tracked; the evidence directory
`docs/design/paired_scopeB_rev3_evidence/` is **NOT** ignored. Before the successor block the third of
these failed, as the first output below records; the confirming run measures all three.

P-1 OUTPUT (operator, host, 2026-12-16):
```
$ git check-ignore -v tools/host/mode_convergence/out/paired/pairedB_rev3/pair.json tools/host/mode_convergence/out/paired/pairedB_rev3/s1/meta.json docs/design/paired_scopeB_rev3_evidence/manifest.json ; echo rc=$?
.gitignore:160:docs/*	docs/design/paired_scopeB_rev3_evidence/manifest.json
rc=0
```
Result: the two acquisition-record paths (pair.json and s1/meta.json) are NOT ignored — the pairedB_rev3 retention exception works. The evidence manifest, however, WAS ignored by the pre-existing `docs/*` rule, so the archive would not have been committable. A successor block was appended to .gitignore on 2026-12-16 (before any anchor existed): it re-includes docs/design/, re-empties it, and lets through docs/design/*.md and docs/design/paired_scopeB_rev3_evidence/. .gitignore sha256 is now b3ca3ceba1c8a8408af6a722c493790560466d6e1a427603c72446f48772cfb7.

CONFIRMING RUN (operator, host, 2026-12-16), after the .gitignore successor block. The same three paths in
verbose form:

```
$ git check-ignore -v tools/host/mode_convergence/out/paired/pairedB_rev3/pair.json tools/host/mode_convergence/out/paired/pairedB_rev3/s1/meta.json docs/design/paired_scopeB_rev3_evidence/manifest.json ; echo rc=$?
.gitignore:167:!tools/host/mode_convergence/out/paired/pairedB_rev3/pair.json	tools/host/mode_convergence/out/paired/pairedB_rev3/pair.json
rc=0
```

In `--verbose` mode git prints the last matching pattern even when it is a negation (`!` = explicit
re-inclusion), and its exit code says that a pattern matched, so `rc=0` here does **NOT** mean the path is
ignored. `pair.json` is explicitly re-included by line 167; the manifest no longer matches anything;
`s1/meta.json` matches nothing.

The decisive form is the non-verbose one, whose exit code means that none of the paths is ignored:

```
$ git check-ignore tools/host/mode_convergence/out/paired/pairedB_rev3/pair.json tools/host/mode_convergence/out/paired/pairedB_rev3/s1/meta.json docs/design/paired_scopeB_rev3_evidence/manifest.json ; echo plain_rc=$?
plain_rc=1
```

No path is printed and the exit code is 1: none of the three paths is ignored.

CONTROL (operator, host, 2026-12-16), a path that must stay ignored -- the rest of `out/` is still excluded
by the re-emptying rule at line 157:

```
$ git check-ignore tools/host/mode_convergence/out/table.csv ; echo ctl_rc=$?
tools/host/mode_convergence/out/table.csv
ctl_rc=0
$ git check-ignore -v tools/host/mode_convergence/out/table.csv ; echo ctl_v_rc=$?
.gitignore:157:tools/host/mode_convergence/out/*	tools/host/mode_convergence/out/table.csv
ctl_v_rc=0
```

## 7. Unchanged

Nothing outside the binding, manifest and retention controls is changed. The scope (30 keys per block, 18
physical + 12 control, 2 blocks, 60 solves, strictly serial, one host, `--max-gb 48`), the 30-row mapping
manifest (the configurations CSV is byte-identical to the revision 3 and revision 2 manifests, sha256
`ade19145d66514de6eb8ef38abf7c3373d6f8850d0dbde19ee169af51ee0dcab`), the mapping rules, the aggregation and
the acceptance criteria are unchanged from revision 3.

## 8. Questions to the TE

1. Does the TE confirm closure of **C1, C2, C3 and C5**, and accept **C6** as sequenced (committed and hashed
   before anchor creation), with the **C4** operator host run and its confirming re-run recorded in section 6?
2. Does the TE then authorise **`s1`** under revision 4, with
   `docs/design/te_ruling_2026_12_16_paired_rev3_round9.md` bound via `--ruling` and frozen in the anchor?
3. `s2` remains authorised only after `s1` completes and its checks pass -- please confirm that this is the
   sequence the TE intends.
4. Is there any further condition to satisfy before `s1` is launched?
