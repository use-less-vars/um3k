# Theory query -- round 9: review of preregistration revision 3 for the paired Scope B acquisition (2026-12-17)

| Field | Value |
| --- | --- |
| Title | Theory query -- round 9: review of preregistration revision 3 and request for launch authorisation |
| Date | 2026-12-17 |
| Status | OPEN -- review and a separate launch authorisation are requested; no solve has been launched under revision 3 |
| Campaign | `tools/host/mode_convergence` (box convergence of `emfit.mode2d.solve_modes_mixed`) |
| Asks | Q1-Q4 for ruling (the four points of section 14 of revision 3) |
| Records covered | the revision 3 preregistration `docs/design/preregistration_paired_two_session_scopeB_2026_12_17_rev3.md` (1016 lines, sha256 `c5bd114932cfa7214bc963433d668985756cd62b24788c66c5be073b3cd14031`, committed `15c50d8` plus the one-line textual correction `d4aa29c`); its manifest `docs/design/preregistration_paired_two_session_scopeB_2026_12_17_rev3.configs.csv` (30 rows, sha256 `ade19145d66514de6eb8ef38abf7c3373d6f8850d0dbde19ee169af51ee0dcab`, byte-identical to the revision 2 manifest); the driver `tools/host/mode_convergence/run_paired_scopeB_rev3.py` (1039 lines, sha256 `d4f28e78b8acd94a6daa2b5b946d66d33658fc66e0d7fa8cbb42da737c142e7f`); the analyser `tools/host/mode_convergence/analyse_paired_scopeB_rev3.py` (2362 lines, sha256 `b58f41bca41241c02f2dc745628ae26728fa08e39f18320da98611cac9c082bb`); the incident report `docs/design/paired_scopeB_incident_2026_12_16.md` and the ruling in its section 12 |
| Solver-physics change | none -- no solver-physics change is proposed and no solve has been launched under revision 3 |
| Predecessor rulings | governing ruling `docs/design/te_ruling_2026_12_15_scopeB_preregistration.md` (2026-12-15, sha256 `74261d2fdb8ccb44bd934d671868d3b459d6932040cb59bdee1a66b0ba42c9c2`); round-8 ruling `docs/design/te_ruling_2026_12_15_repeatability_round8.md` (sha256 `b2bc3c0aee4135cc92caaf04974bd190c5c2fb780003a356cb97180228485361`); incident ruling of 2026-12-16, section 12 of the incident report |

## What this round asks

Two things, and nothing else:

1. **Review.** Rule whether revision 3, `docs/design/preregistration_paired_two_session_scopeB_2026_12_17_rev3.md`, is admissible as the preregistration for a fresh two-block acquisition under the governing ruling and the incident ruling of 2026-12-16, and rule on the four points of its section 14 (put as Q1-Q4 below).
2. **Authorisation.** If it is admissible, grant the separate launch authorisation the incident ruling requires for `s1` and then `s2` under this document.

**No solve has been launched under revision 3.** No `s1` launch has been made, no anchor exists on disk, and none will be made until the TE authorises. The revision 3 package is committed (`15c50d8`; `d4aa29c` corrects one line of its revision history, see the note at the end of this packet).

## What happened since the round-8 ruling

1. Revision 2 (`docs/design/preregistration_paired_two_session_scopeB_2026_12_15_rev2.md`, sha256 `e15424317438ccf72be666de8d5e26c0dcb066b9d9f0f1a6c6193282114db5ec`) was implemented as `run_paired_scopeB.py` / `analyse_paired_scopeB.py`, and its acquisition `pairedB` was started.
2. The acquisition hit a provenance failure: the revision 2 driver re-read `git rev-parse HEAD` at every launch and stored it in `meta.json` as `repo_head`, so the first `s2` incarnation re-stamped the recorded head. The `s1` block recorded `1c0c1510...` and the first `s2` incarnation recorded `aee98275...`, while **all 62 recorded source hashes were identical** and the intervening commits (eight in number, listed with their affected paths in section 5 of the incident report) touched no solver or campaign source path. The incident is recorded in `docs/design/paired_scopeB_incident_2026_12_16.md`; the ruling in its section 12 reads, verbatim:

> TE RULING (2026-12-16) -- Scope B repo provenance incident: NOT ADMISSIBLE as preregistered paired-resolution evidence.
> ACCEPT source-hash identity (62 hashes) as proof the solver/campaign sources did not change.
> REJECT any amendment of check9, of meta.json, or of the acceptance rules.
> Existing s1/s2 outputs = historical diagnostic evidence only; do not reuse s1 with a new s2; do not delete partial output.
> DIRECT: stop s2 cleanly at next safe checkpoint (do not wait 44 h).
> Fresh two-block acquisition REQUIRED under a corrected, newly authorised preregistration.
> Solver execution under the successor: NOT YET AUTHORISED.
> REQUIRED: append-only incident report preserving: both recorded repo_head values; the original s1 start head (194d0f8) clearly labelled reconstructed/externally evidenced; all four intervening commit IDs and their affected paths; the 62 source hashes and verification method; hashes_start/hashes_end; clean-tree checks; incarnation/restart history; the analyser's unmodified output.
> Report documents the failure, does not convert it to a pass.
> Successor prereg must separate: frozen_source_revision (immutable anchor captured before s1), incarnation_head (actual git HEAD at each launch/restart), source_hashes, source_tree_clean.
> Driver must never overwrite the frozen source revision on resume.
> Must pick one unambiguous policy: Policy A = no commits anywhere between s1 start and s2 end; Policy B = commits outside protected paths allowed, frozen anchor + full hash manifest binding, incarnation HEADs recorded separately. Doc and implementation must agree exactly.
> Same 30-key/60-solve scope may be retained.
> Fresh retention manifest + complete evidence archive.
> Docker pool: TE cannot prune; operator must inspect ownership before removing anything; do not delete the persistent execution container.

(The ruling's phrase "all four intervening commit IDs" reflects the earlier working count; the verified count is eight, listed in section 5 of the incident report and noted in its section 15.)
3. The retained partial output stays where it is: `tools/host/mode_convergence/out/paired/pairedB/`, never deleted, never moved, never adopted; subsequent interpretation of it remains the admitted claim (62 identical source hashes; documentation-only intervening commits), nothing more.
4. One sentence for the diagnosis: revision 2 conflated four distinct things -- the frozen source revision, the git head of a particular launch, the actual source bytes, and the clean-tree flags -- in one `repo_head` field; revision 3 separates them.

## What revision 3 changes (provenance only; nothing scientific)

Three changes, all answering the successor requirements of the ruling:

(a) **A write-once anchor `pair.json`**, at `tools/host/mode_convergence/out/paired/pairedB_rev3/pair.json`, created by the first `--block s1` launch before any solve with `indent=1` and `sort_keys=True`, and afterwards only read and re-verified. It has exactly nine keys: `schema` (`pairedB_rev3_pair_v1`), `tag` (`pairedB_rev3`), `policy` (`B`), `created_utc`, `frozen_source_revision` (the `git rev-parse HEAD` of pair creation, 40-character lowercase hex), `governing_docs` (`prereg`, `manifest` with its row count, and `ruling` -- `null` when `--ruling` was not given), `source_hashes` (runner, driver, analyser, solver module with `package_files`, `package_digest` and `compiled_extensions`), `file_hashes` (the flat, sorted `{repo-relative path: sha256}` frozen manifest) and `n_files`. There is no way to obtain a new anchor except a fresh pair directory; a block directory that exists without an anchor is refused, never adopted; every later launch validates `schema`, `tag`, `policy`, all nine keys, `n_files == len(file_hashes)`, `file_hashes == flat_file_hashes(source_hashes)`, the governing-document hashes, and `file_hashes == hash_sources()` of the launch -- any failure is fatal (no solve, no record, non-zero exit). `s2` additionally requires that `s1/meta.json[pair][sha256]` equals the sha256 of `pair.json` as it is on disk.

(b) **The per-launch git head is informational only.** It is recorded per incarnation as `incarnations[i]["incarnation_head"]`, together with `commits_since_anchor` (the commits between `frozen_source_revision` and that head, or null). No check compares these for equality and they neither admit nor condemn a block. **No top-level `repo_head` key exists in a revision 3 `meta.json`** (25 keys), and a `meta.json` that carries one fails check 11. `frozen_source_revision`, `source_hashes` and `file_hashes` are copied from `pair.json` into every new incarnation unchanged; a resumed block never re-stamps them.

(c) **Policy B** (section 4.6) and the rewritten Level-1 checks 7, 9, 10 and 11 (section 8.1), quoted below.

## Policy B in one paragraph

Commits anywhere in the repository are permitted between pair creation and the end of `s2`, except that no protected path may change. Protected paths (section 4.8) are: the runner `tools/host/mode_convergence/run_mode_convergence.py`; the driver; the analyser; the solver `emfit/mode2d.py` and every `.py` file under `emfit/`; any compiled extension under `build/cpp` loaded at run time or present when none was loaded; and the governing documents (this preregistration, the manifest CSV, and the ruling document if `--ruling` was supplied). The binding list is not the enumeration but the anchor itself: `pair["file_hashes"]` and `pair["governing_docs"]` (revision 2 measured 62 protected source files; the anchor records the actual list and its length `n_files`). Documentation, notes and other campaigns' files are not protected and may change freely; such commits change `incarnation_head` only. `repo_head` is **not** an admission criterion.

Against the frozen manifest the driver verifies, at **five** verification points: (1) at every launch, `hash_sources()` now, flattened, equals `pair["file_hashes"]` exactly -- recorded as `source_tree.match_start`; (2) at every launch, each governing document in `pair.json` still hashes to its recorded value; (3) immediately before each solve, the solver module, package digest and loaded extensions are re-hashed against the frozen values -- recorded as `source_tree.per_case_recheck_ok`; (4) at block end, the launch-start comparison is repeated (`source_tree.match_end`); (5) at analysis time, every path in the frozen `file_hashes` and every recorded governing document is re-hashed on disk (section 5.2, check 10). At the start of each launch the tracked tree must be clean (`git status --porcelain --untracked-files=no` empty); a non-empty result is fatal. There is no partial credit, no assumption that a dirty path is irrelevant, and no override flag.

## The rewritten checks (section 8.1, items 7, 9, 10, 11 verbatim)

7. **pair closure**: pair.json anchor valid; both blocks exist and are bound to the same anchor; governing
   docs equal; both closures usable and specs agree outside `closure`;
9. **cross-block frozen identity**: frozen_source_revision, source_hashes, file_hashes, policy, source_tree
   match flags and env identical across the blocks and the pair anchor (incarnation_heads informational
   only);
10. **on-disk identity now**: every file in the pair anchor's file_hashes re-hashed on disk; governing docs
    (prereg, manifest, ruling) re-hashed; both blocks' file_hashes equal the on-disk values;
11. **per-block structural + admission consistency** (rev3 schema/tag/keys, no repo_head, anchor equality,
    incarnation records, gate, attempts, records).

An unusable anchor -- `pair.json` missing, unreadable, of the wrong schema, tag or policy, or failing its own checks -- fails checks 7, 9, 10 and 11 **each**: check 7 because the anchor is not valid, checks 9 and 10 because the identity cannot be established without it, and check 11 with the single detail `anchor equality not evaluable: pair anchor unusable (<first problem>)`. A `meta.json` that carries a top-level `repo_head` key fails check 11. Checks 1-6 and 8 are unchanged from revision 2 and do not consult the anchor.

## Evidence that the document and the implementation agree

| item | value |
| --- | --- |
| preregistration rev 3 | 1016 lines, sha256 `c5bd114932cfa7214bc963433d668985756cd62b24788c66c5be073b3cd14031` |
| driver rev 3 | 1039 lines, sha256 `d4f28e78b8acd94a6daa2b5b946d66d33658fc66e0d7fa8cbb42da737c142e7f` |
| analyser rev 3 | 2362 lines, sha256 `b58f41bca41241c02f2dc745628ae26728fa08e39f18320da98611cac9c082bb` |
| driver tests | `test_paired_scopeB_rev3_driver.py`, sha256 `48234ba97207bdc4c12e2925c58b3719388d11769cb456dabfff59c8ccb3bbaf`, 31 tests |
| analyser tests | `test_paired_scopeB_rev3.py`, sha256 `403b1c141cd3c62168d960e511a0ee57bc4312f22ef52b59e33cf9bd1715980b`, 11 tests |
| test result | 42 revision 3 tests plus the 64 unchanged revision 2 tests: **106 passed** |
| commits | `15c50d8` (7 files, 6283 insertions: prereg rev 3, manifest CSV, driver, analyser, both test files, `.gitignore`), `d4aa29c` (one-line textual correction of the revision-history Rev 2 bullet) |

Two mechanical facts about the code: the revision 3 driver contains **zero** occurrences of the string `repo_head`; the revision 3 analyser contains four, all on the check-11 rejection path (lines 86, 1466, 1468, 1469) -- the title of that check and the message emitted when a `meta.json` carries the forbidden key. The unusable-anchor behaviour (checks 7, 9, 10, 11 failing together) is covered by the analyser tests.

**P-1, the one open launch prerequisite.** The five pattern lines added to the repository `.gitignore` in `15c50d8` keep the new output directory out of git; they will be confirmed on the host by the operator with `git check-ignore` immediately before the launch. The workspace container has no git, and this document does not offer the check as evidence. P-1 touches no protected path and does not change any file hashed into the anchor.

## The four points put to the TE

### Q1. Policy B as the single unambiguous policy

The ruling of 2026-12-16 offered Policy A (no commits anywhere between `s1` start and `s2` end) and Policy B (commits outside protected paths allowed, frozen anchor + full hash manifest binding, incarnation heads recorded separately), and required that document and implementation agree exactly. Revision 3 adopts **Policy B** throughout (sections 4.5, 4.6, 4.8, 6.2.1 and checks 7, 9, 10, 11), and never mentions Policy A as an option. Is Policy B acceptable as the single unambiguous policy, and is the protected-path boundary of section 4.8 the right one -- in particular the governing documents (preregistration, manifest CSV, ruling document) being protected, and everything else in the repository not?

### Q2. The ruling document is optional in the anchor

Section 4.7: `--ruling PATH` is optional. When it is given to the first `s1` launch, its path and sha256 are recorded in `pair.json` (`governing_docs.ruling`) and re-verified at every verification point of section 4.5; when it is not given, `governing_docs.ruling` is `null` and `meta.json`'s `ruling` is `null`. The governing ruling and the incident ruling are named in the header of the preregistration either way. The operator intends to pass, as `--ruling`, the TE's reply to this round once it exists. Is an optional binding acceptable, and is the TE's reply to this round the document that should be bound?

### Q3. A fresh pair directory, the old partial output untouched

Revision 3 writes into `tools/host/mode_convergence/out/paired/pairedB_rev3/` (the anchor and both blocks `s1/`, `s2/`). The retained revision 2 partial output under `tools/host/mode_convergence/out/paired/pairedB/` is untouched by this revision, is never deleted, moved or adopted, and revision 3 refuses to run in a pair directory that already holds a `pair.json`. Please confirm this is the retention arrangement the ruling intended.

### Q4. Launch authorisation

If revision 3 is admissible: do the TE authorise the launch of `s1` and then `s2` under it, as written? The launch is `python3 tools/host/mode_convergence/run_paired_scopeB_rev3.py --block s1 --max-gb 48 [--ruling PATH]` followed by the same command with `--block s2 --max-gb 48`; the scope is the ruled 30 keys per block (18 physical + 12 control), 60 solves, serial (`--jobs 1`), one host, `--max-gb 48` frozen and never raised. The predicted wall time is of order 20 h per block and of order 40 h for the pair; the jobs run on the operator's host, are restartable by relaunching the same block (a new incarnation is appended to `meta.json`, keys already usable are skipped, no record is rewritten), and are expected to be watchable live. Launch will be made only on the TE's word; nothing in this packet is a launch.

## What is not asked and not decided

Nothing about the solver physics is asked or proposed; the drop scope, the 48 GB predicted-memory gate, the output layout (now with the anchor `pair.json`), the aggregation and the same-host two-session structure are **SETTLED** by the governing ruling and are not reopened. No amendment of the revision 2 rules is sought: the `pairedB` outputs remain historical diagnostic evidence only. Nothing from `pairedB` is reused. The revision 3 preregistration states throughout that it is NOT AUTHORISED.

Note on `d4aa29c`: the revision-history bullet describing revision 2 said "this document" while sitting inside the revision 3 file; the one-line correction names `docs/design/preregistration_paired_two_session_scopeB_2026_12_15_rev2.md` instead. No other line of the preregistration changed, and the file is hashed into the anchor at pair creation, so no frozen hash is affected.
