# Scope B paired two-block acquisition — repo-provenance incident report (2026-12-16)

**Subject:** the paired two-session Scope B acquisition, blocks `s1` and `s2`, retained under `tools/host/mode_convergence/out/paired/pairedB`.
**Status:** NOT ADMISSIBLE as preregistered paired-resolution evidence. Historical diagnostic evidence only.
**Append-only:** this document is APPEND-ONLY. Text already written is never edited or deleted; corrections and additions are appended as dated entries under section 15, *Append-only log*.

## 1. Status and verdict

**Verdict: the paired acquisition FAILED its pre-registered cross-block provenance requirement and is NOT ADMISSIBLE as paired-resolution evidence.** Each block records a `repo_head`, and the two recorded values differ: `s1` records `1c0c1510e9d26b784772dd8ae724d9c6f84c2140`, `s2` records `aee98275b392efd057e3ff513d62eb15ea80e71c`. Eight commits landed in the repository between the start of `s1`'s first incarnation (`2026-12-15T02:40:15Z`) and the launch of `s2` (`2026-12-16T17:15:43Z`), while prereg rev2 §4.5(iv) requires the two blocks' `repo_head` values to be identical. The frozen analyser therefore fails cross-block identity (check 9, 4 failures) and, downstream of it, per-block admissibility consistency (check 11, 26 failures) and pair closure (check 7, 26 failures); `s2` is additionally incomplete (check 8, 1 failure). Total 57 failures, analyser exit status 2.

This report documents that failure. It does not convert it to a pass, and no retained artefact has been edited to hide it: both blocks' outputs are retained unchanged as historical diagnostic evidence only (see §13). The solver and campaign sources are nevertheless provably unchanged between the two blocks — all 62 recorded source hashes are identical in `s1` and `s2` (§6) — which is the one positive finding TE accepted while still refusing admissibility.

## 2. Recorded provenance (read from the retained meta.json files, unmodified)

| Field | s1 | s2 |
| --- | --- | --- |
| `meta file` | `tools/host/mode_convergence/out/paired/pairedB/s1/meta.json` | `tools/host/mode_convergence/out/paired/pairedB/s2/meta.json` |
| `meta bytes` | `36424` | `13070` |
| `meta sha256` | `5903aa7e849bf036b76ca6d9b30a7bf4d109ccb108cb78a59bb42528a19624bc` | `4b8bbf98c8628eeaac48e7617a07da1fc56e2c122324ef68a2ce616105fb92b8` |
| `schema` | `pairedB_meta_v1` | `pairedB_meta_v1` |
| `tag` | `pairedB` | `pairedB` |
| `block` | `s1` | `s2` |
| `started` | `2026-12-15T02:40:15Z` | `2026-12-16T17:15:43Z` |
| `ended` | `2026-12-16T16:24:55Z` | `null` |
| `completed` | `true` | `false` |
| `completed_at` | `2026-12-16T16:24:55Z` | `null` |
| `repo_head` | `1c0c1510e9d26b784772dd8ae724d9c6f84c2140` | `aee98275b392efd057e3ff513d62eb15ea80e71c` |
| `max_gb` | `48.0` | `48.0` |
| `gate` | `{"kind": "predicted_memory_admission_threshold", "note": "not a physical memory ceiling"}` | `{"kind": "predicted_memory_admission_threshold", "note": "not a physical memory ceiling"}` |
| `records` | `30` | `4` |
| `attempts` | `30` | `4` |
| `failures` | `[]` | `[]` |
| `source_tree.clean_tracked_start` | `true` | `true` |
| `source_tree.clean_tracked_end` | `true` | `null` |
| `source_tree.dirty_paths_start` | `[]` | `[]` |
| `source_tree.dirty_paths_end` | `[]` | `[]` |
| `source_tree.per_case_recheck_ok` | `true` | `null` |
| `source_tree.hashes_start (fields recorded)` | `6` | `6` |
| `source_tree.hashes_end (fields recorded)` | `6` | `0` |

### 2.1 `hashes_start` / `hashes_end`

| Point | runner | driver | analyser | solver | package_digest | compiled_extensions |
| --- | --- | --- | --- | --- | --- | --- |
| `s1 hashes_start` | 97380e0d4fec3be48d1994629e07da2306038150e5ff8940894b2b11118aa920 | 36766cb19f494fedd34bb678bcd8390ff0790f65d2c48fff93f00e7c4421be06 | 25b2055fecfa07ad5a05bafee7f38a2a3d418ff7ff9021ecc884421da3ad0859 | d78b282d59757b27c7b177785bc771272ec0f9efc64b688d3154c90a84e805ca | f5ca72bca7648eef2d217926d1298648b088b5bc95e1ef5a53f6e192676974c4 | {"build/cpp/emfit_core.cpython-312-x86_64-linux-gnu.so": "b32a6e4e53c59d42d807ff5cb1d0fa3313dcdcd6c946bb167538a64ad78afc0f"} |
| `s1 hashes_end` | 97380e0d4fec3be48d1994629e07da2306038150e5ff8940894b2b11118aa920 | 36766cb19f494fedd34bb678bcd8390ff0790f65d2c48fff93f00e7c4421be06 | 25b2055fecfa07ad5a05bafee7f38a2a3d418ff7ff9021ecc884421da3ad0859 | d78b282d59757b27c7b177785bc771272ec0f9efc64b688d3154c90a84e805ca | f5ca72bca7648eef2d217926d1298648b088b5bc95e1ef5a53f6e192676974c4 | {"build/cpp/emfit_core.cpython-312-x86_64-linux-gnu.so": "b32a6e4e53c59d42d807ff5cb1d0fa3313dcdcd6c946bb167538a64ad78afc0f"} |
| `s2 hashes_start` | 97380e0d4fec3be48d1994629e07da2306038150e5ff8940894b2b11118aa920 | 36766cb19f494fedd34bb678bcd8390ff0790f65d2c48fff93f00e7c4421be06 | 25b2055fecfa07ad5a05bafee7f38a2a3d418ff7ff9021ecc884421da3ad0859 | d78b282d59757b27c7b177785bc771272ec0f9efc64b688d3154c90a84e805ca | f5ca72bca7648eef2d217926d1298648b088b5bc95e1ef5a53f6e192676974c4 | {"build/cpp/emfit_core.cpython-312-x86_64-linux-gnu.so": "b32a6e4e53c59d42d807ff5cb1d0fa3313dcdcd6c946bb167538a64ad78afc0f"} |
| `s2 hashes_end` | NOT RECORDED (empty) | NOT RECORDED (empty) | NOT RECORDED (empty) | NOT RECORDED (empty) | NOT RECORDED (empty) | NOT RECORDED (empty) |

`s1`: `hashes_start` and `hashes_end` agree field for field. `s2`: `hashes_start` was written at launch and is field-for-field identical to `s1`'s; `hashes_end` has 0 entries because the block never reached its end-of-block code path.

## 3. Root cause

The defect is in the driver, `tools/host/mode_convergence/run_paired_scopeB.py` (sha256 `36766cb19f494fedd34bb678bcd8390ff0790f65d2c48fff93f00e7c4421be06`). At L521, on **every** launch of a block, the driver shells out to `git rev-parse HEAD` (subprocess) and **overwrites** `meta.repo_head` with the result. There is no frozen anchor: the driver has no field that survives a restart, so a restarted block silently re-stamps its provenance with whatever HEAD the repository happens to have at the moment of the restart.

- `s1` ran in two incarnations (inc1 launched `2026-12-15T02:40:15Z`, inc2 launched 2026-12-15T16:50:35Z). The `repo_head` recorded in `s1/meta.json` — `1c0c1510e9d26b784772dd8ae724d9c6f84c2140` — is therefore the HEAD **at incarnation 2's launch**, not the HEAD at the block's first start.
- Commit `1c0c1510e9d26b784772dd8ae724d9c6f84c2140` was committed at **2026-12-15 02:42:52Z**, i.e. 2 minutes 37 seconds **after** `s1` incarnation 1 started at `2026-12-15T02:40:15Z`. It did not exist when the block began.
- `s2` ran in a single incarnation, so its recorded `repo_head` (`aee98275b392efd057e3ff513d62eb15ea80e71c`) is the HEAD at its own launch.

Consequence: the two blocks declare different `repo_head` values. Prereg rev2 §4.5(iv) requires them to be identical, so the analyser's cross-block identity check (check 9) fails 4 times, and the downstream per-block admissibility check (check 11) fails 26 times. §4.6 of the same preregistration asserts that commits to documentation and other paths do not change the recorded `repo_head`; the driver's re-capture on restart falsifies that assumption, because **any** commit anywhere in the repository — including under `docs/design/` — changes the recorded value at the next launch. §5.5 forbids editing retained records and the analyser is frozen, so the defect cannot be repaired after the fact. That is the whole failure: nothing substantive changed in the solver or campaign, but the recorded provenance of the pair is inconsistent and cannot be rewritten.

## 4. The original s1 start head — RECONSTRUCTED, EXTERNALLY EVIDENCED

> **`194d0f8e966d222b16bf2a68261b56294887c75b` is a RECONSTRUCTED value. It is NOT recorded in any retained artefact** — no `meta.json`, record, attempt, analysis or checks file contains it. It is not evidence for any acceptance rule and must never be substituted for the recorded `repo_head` values in §2. It is included here for diagnosis only, as TE directed.

`194d0f8e966d222b16bf2a68261b56294887c75b` is the reconstructed git HEAD at the instant `s1` incarnation 1 started (2026-12-15T02:40:15Z). The grounds are:

1. It is the recorded parent of `1c0c1510e9d26b784772dd8ae724d9c6f84c2140` in the commit graph.
2. `1c0c1510` was committed at 2026-12-15 02:42:52Z — 2 min 37 s after `s1` incarnation 1 started — so `1c0c1510` did not exist when incarnation 1 launched and cannot have been its HEAD.
3. The HEAD observed at that first launch was recorded only outside the block (in that session's working notes), and it matches the parent above.

This reconstruction is the only way to name the HEAD the block actually started on, and it is offered as such: reconstructed and externally evidenced, not recorded.

## 5. Commits between the reconstructed s1 start head and the s2 head

Range `194d0f8e..aee98275`: **8 commits**. All eight have author == committer == `ThoughtMachine Agent <agent@thoughtmachine.local>`, and author epoch == committer epoch. **None of the eight touches `emfit/`, `tools/host/mode_convergence/`, `build/cpp/` or `docs/design/`** — no solver, campaign or design/evidence path was modified.

| # | Commit | Committed (UTC) | Message | Files | Paths changed |
| --- | --- | --- | --- | --- | --- |
| 1 | `1c0c1510e9d26b784772dd8ae724d9c6f84c2140` | 2026-12-15 02:42:52Z | Study Console core (W1a): a study's own Param declarations become a form, a run, a metrics table and a record | 2 | `server/study_console.py`, `tests/test_study_console.py` |
| 2 | `c806767534f52ff788f11bf9d5fa566137a8dc46` | 2026-12-15 18:25:58Z | Retire the last "nearest capture" wording; record that the three orphan controls are resolved; file the two engine asks | 3 | `docs/kb/WORK/ee2_handoff_external_engineer.md`, `server/poc_app.py`, `tests/test_animation_volume.py` |
| 3 | `c426530718f573f359026efef79f49fd319ae8bd` | 2026-12-15 18:34:21Z | StudyJob: a study run off the UI thread, polled from the page (W1b, headless half) | 2 | `server/study_console.py`, `tests/test_study_job.py` |
| 4 | `8117cda27054041cbd168a2b43ae7fb03715c239` | 2026-12-15 18:41:31Z | Study Console in the left panel (W1b 1/2): a study picker and a form built from the study's own Param declarations | 2 | `server/poc_app.py`, `server/um3k_panels.py` |
| 5 | `04b7afc2df049c715fa818058f104b86e1c4a577` | 2026-12-15 18:41:34Z | Study result -> HTML, headless: metrics table, figure gallery, activity record | 2 | `server/study_console.py`, `tests/test_study_html.py` |
| 6 | `145f02ff28581406807e220ffb11760cb3218e4f` | 2026-12-15 18:49:59Z | Study Console runs a study (W1b 2/2): press Run, the study goes to a thread, the page polls it | 2 | `server/poc_app.py`, `tests/test_study_console_panel.py` |
| 7 | `87b90f63ada56e699e91a4692f5291f59ccd78c7` | 2026-12-15 22:18:24Z | cut-sheet picture: mask non-finite samples to the window floor; default the cell-edge grid OFF | 4 | `server/poc_app.py`, `tests/test_vis_cell_edges_toggle.py`, `tests/test_vis_extent_and_markers.py`, `tests/test_vis_nonfinite_paint.py` |
| 8 | `aee98275b392efd057e3ff513d62eb15ea80e71c` | 2026-12-15 22:34:09Z | per-structure live dumps: solve arm B without destroying arm A | 5 | `server/poc_app.py`, `tests/test_live_structure_switch.py`, `tests/test_poc_playback.py`, `tests/test_poc_run_config_solve.py`, `tests/test_solve_log_panel.py` |

Totals in this range: 22 changed-path entries, 16 unique paths (15 unique paths once the `docs/kb/` note in `c8067675` is excluded). The four UI commits `04b7afc2`, `145f02ff`, `87b90f63`, `aee98275` account for 13 changed-path entries / 11 unique paths. See §15 for the correction of an earlier, wrong count.

## 6. Source identity: the 62 hashed items and the verification method

**Method.** The driver's `sha256_file()` is `hashlib.sha256` over the file *content* only, read in 1 MiB chunks; no mtime, size, mode or git blob id is folded into the digest, so the hashes bind content and nothing else. Keys are `os.path.relpath(abspath, REPO_ROOT)` with `/` separators. The solver package is enumerated by a sorted `os.walk(emfit)` taken over `*.py` only (57 files); the compiled extension list comes from the loaded modules or a sorted glob of `build/cpp/**/*.so` (1 file). `hashes_start` is written by the driver at L550-557; `hashes_end` is recomputed at L708-715 and compared for equality at L717 (`hashes_start == hashes_end` is a *comparison*, not a stored field).

**Result.** `62` hashed items over `61` distinct paths (`emfit/mode2d.py` is declared twice, as the solver entry point and inside the package manifest, with the same hash). `s1.sources` and `s2.sources` are canonically equal (`json.dumps(..., sort_keys=True)`, 5,974 bytes, identical). All `62` items re-hash on disk today to the recorded values — analyser check 10 PASS. Source-hash identity is nevertheless **not** by itself sufficient for admissibility; that is a separate requirement, and it is check 9 that fails.

| # | Role | Path | SHA-256 |
| --- | --- | --- | --- |
| 1 | runner | `tools/host/mode_convergence/run_mode_convergence.py` | `97380e0d4fec3be48d1994629e07da2306038150e5ff8940894b2b11118aa920` |
| 2 | driver | `tools/host/mode_convergence/run_paired_scopeB.py` | `36766cb19f494fedd34bb678bcd8390ff0790f65d2c48fff93f00e7c4421be06` |
| 3 | analyser | `tools/host/mode_convergence/analyse_paired_scopeB.py` | `25b2055fecfa07ad5a05bafee7f38a2a3d418ff7ff9021ecc884421da3ad0859` |
| 4 | solver | `emfit/mode2d.py` | `d78b282d59757b27c7b177785bc771272ec0f9efc64b688d3154c90a84e805ca` |
| 5 | package | `emfit/__init__.py` | `97dddc1edd54393e62f43069d1dfd3d2576a174d498d81eb61d750af9246da62` |
| 6 | package | `emfit/__main__.py` | `be1e87f3bd3ccebd30d8b8554aba94869919531a411407638b4330dc307aada0` |
| 7 | package | `emfit/_env.py` | `663e82780375b2a77631db67eb7df35f7ec7fa28e334f084ac3b6d66cf3118fd` |
| 8 | package | `emfit/abc.py` | `4aef38b3228f450ee0634b6cd1a668b2d715a2ea08c697210381a3c6252d878c` |
| 9 | package | `emfit/animate.py` | `344f4f14727e45ab1ad0c64803bb58369b08d7e9df168109e8c31d4cbb128d11` |
| 10 | package | `emfit/antenna.py` | `01fca61a0fd6a14f85011b91e93f46f948ca856eeae6d8f68e6013d3e5da293a` |
| 11 | package | `emfit/board.py` | `f1ad8ef3a5c78afebd3bd1595e1ab89e3b01473c198aa86b2741fd530ab4959a` |
| 12 | package | `emfit/c12_inversion.py` | `a4de9cfb5b6f94aab06ae4d26e2073fd125c64a0cbaf7595f9426cf3edeed633` |
| 13 | package | `emfit/c12_nearnull_tolerance.py` | `f3a2b173ae96057a1118dc14e6dd19f0442700b52ea76c0f518f10efb40e4201` |
| 14 | package | `emfit/checkpoint.py` | `b58717f89a8281b31ddbeb78dd21907e9deb1fb359ed4b86e1c8dff280fae97a` |
| 15 | package | `emfit/cli.py` | `b0e4ba08d90df67871bd0fbcb476e9c894be9470a9b0fee24bcffe5d828c6f53` |
| 16 | package | `emfit/config.py` | `83617ad41885ad5da4acfe6d1b53a2dcc5c91112f14b033171d4c86beaee2c72` |
| 17 | package | `emfit/copper.py` | `aa86be929ee1ba55cd7645e23186003fbc67c2e6fccbb85547be03515546a822` |
| 18 | package | `emfit/coupling.py` | `e5eb53536513ca87354870fc6615e6e60c0fc50481c0a577736eb020935814b0` |
| 19 | package | `emfit/demos.py` | `81439585bf4b72ebc4f236933ff91098d91b01579089a574d884462acd798c2c` |
| 20 | package | `emfit/eigen.py` | `837c7839dc9dfa457c8ab9c52245f302cc85999182d8ed9c6abef11e6ad018ae` |
| 21 | package | `emfit/evolve.py` | `950f7a1f8123e0db2db841136ab59be81ca3637718a2a4d34cef59c81ae4a0c5` |
| 22 | package | `emfit/frozen_beta.py` | `2703c4ca40e9d74fb6bf613d253cdfda746af41faeec3280ac048aa6150fb153` |
| 23 | package | `emfit/gamma_supply.py` | `56b2d1d06294e2dd8f5448cf0ebe8c31d8ff0cf060edacf0ab4693f49ff62234` |
| 24 | package | `emfit/gerber.py` | `f30818cde637d4d704ffafb12e999dd1dc8e72faa81d177cc9a0414cb6fe237f` |
| 25 | package | `emfit/graded.py` | `2d3e2bcdd8c0bfc402dff13c0998661d668adc8a8a98761e958e401e678890a3` |
| 26 | package | `emfit/grid.py` | `ee1058171fb7eef9bb53db0bca7daa78e536aa6b207b9e7f7dc752f2aabbf132` |
| 27 | package | `emfit/huygens.py` | `91f683c24a1e81f5bb4ee8e9a426ca81501ec7e4e5e1a393832f2d78cda6d197` |
| 28 | package | `emfit/huygens_fields.py` | `a33e8b089f13628d8f5d8e1cb1de11ae39d410331d8000e7dd4a7203aaedf706` |
| 29 | package | `emfit/independent_alpha.py` | `673b970987ecf02885f1ff8be799d4bbb4cb8ed95b6383117c7a2ceb808bf6e1` |
| 30 | package | `emfit/kicad.py` | `cff91fe4469c50c55bd5b1588197a232165b398d082b499f970c9124f8af49ae` |
| 31 | package | `emfit/materials.py` | `b88e682a8b10b7886b766b9372a07ed89ae8929b1d2968a7b5df88c950a9331e` |
| 32 | package | `emfit/maxwell.py` | `ef3cf2a8b391b8ba2bada790bee5d037b013cbba36e11dd47a2db2b0642222c5` |
| 33 | package | `emfit/microstrip.py` | `808079b5921f2117c5ce7a18b3d35b2c7725d5b28ff9e2b249278d5c3e13d169` |
| 34 | package | `emfit/mie.py` | `b0305fbd49721853db6fa84d0a3ae796e54f49b4502a9a6222f58c5ba4047238` |
| 35 | package | `emfit/modal.py` | `47451bf1ebdb964434c4b75cba4caf27cb347d4dfc485c7fcb3617a2d0885ebd` |
| 36 | package | `emfit/modal_harness.py` | `f3568e77aa248a6a6891469fd301f2e208d5f734e5881132c7fe7e4548d414c7` |
| 37 | package | `emfit/modal_source.py` | `12c3b2993623e4528634dda1f053c2c908e65f288a3597757d9cbf5579382a77` |
| 38 | package | `emfit/modalport.py` | `2d43f1ea3c50acc46210d4f8b329594cae99b90e59899f6f078b234de1a2706e` |
| 39 | package | `emfit/mode2d.py` | `d78b282d59757b27c7b177785bc771272ec0f9efc64b688d3154c90a84e805ca` |
| 40 | package | `emfit/mode_profile.py` | `a74e7a2729a88e9a3d7c9a8675c70d13bfc4f7d92db236f9e9be5a8bd50ee509` |
| 41 | package | `emfit/nearfield.py` | `05e570b1e7a208f9efebde395ca66594fad3c58e6c3031b40e320eeb70aa0c21` |
| 42 | package | `emfit/netlist.py` | `5bc4c7692a774a0505b08b5a6681673194f988947894014456697706571b80f0` |
| 43 | package | `emfit/ntff.py` | `7226327b9ab0d2653b91b94b22edf9f3e6714af6a071f4b060407f1362e9c87e` |
| 44 | package | `emfit/operators.py` | `931db18c9050831c940462669ae01535a9970c6b8e54eb4d6e3aa67e1077929d` |
| 45 | package | `emfit/plane_phasor.py` | `595bf4e8f795e4588ae0ec8ae299c3abec2d14bef1de8d02e6f47d6706c76b3f` |
| 46 | package | `emfit/pml.py` | `3dc9e25848ffa791082dd74614047570c665accc493a0971e46ca669ae7473fc` |
| 47 | package | `emfit/ports.py` | `d436bfda33cf4b5c2d318687dc89e88d7886bb224838b269f3e29426ccb2f082` |
| 48 | package | `emfit/pulse_probe_pairing.py` | `141d66383e7c84bf486de31b76df86db3b27ea86b5cdca21f1bd6175d4f76c56` |
| 49 | package | `emfit/quasistatic.py` | `b85ea16fcb815f4764fc9fda4e32c70ff81cdbe2d04878b78a4069e0134ed778` |
| 50 | package | `emfit/raster.py` | `2ac1fee705e46214bca521223c59de2035c5b99c09ade96287c235da2e02b87a` |
| 51 | package | `emfit/scatter.py` | `a6027067694f56dbb3eb34532a8fa60e2354f9dee7f9360f4b1759346322984f` |
| 52 | package | `emfit/settle.py` | `c3f23cfe107ad4232c67dce00fcada0737cdfa24a3b526790f3f28dcf728395b` |
| 53 | package | `emfit/source_reflection.py` | `214f0dcf2d51a4e399f223e550e180427a7320928a78f870004740080d3e6a2d` |
| 54 | package | `emfit/sparams.py` | `c056092f4aaf81094aa447e90cbf9df7f885b0e51cf2e7a78630dd5bacd965ad` |
| 55 | package | `emfit/spice.py` | `1e82a8538de15500718546abadd1fe3eb595715d6d56d2a9d706e177d2ecfde2` |
| 56 | package | `emfit/studies.py` | `76c8cb9718c7ecd93a0ea42833d869b06c6e158992c883ba226df361da3eaf3f` |
| 57 | package | `emfit/terminated_source.py` | `8ebd90d39748073dcb3f888629fb4abe73b60f4a357572c3cb541bb446b7cd33` |
| 58 | package | `emfit/terminations.py` | `02a01e91feff92503f5c1e1da9a49b044267d6fcefe9a9845bd172dd535bb406` |
| 59 | package | `emfit/two_plane_acquisition.py` | `0a4b6cb000b9616c6393d2330e30a61fbfb0731c628b4ecf0051bd4cb5985c1f` |
| 60 | package | `emfit/viz.py` | `c770480f1f8b81559145dbc1650e8f85d4e9f252642516091adf79dd2a298b89` |
| 61 | package | `emfit/webapp.py` | `653c69c9133ab5a2559c283044f573102fa6702d15fc67d245dadb51165a3499` |
| 62 | extension | `build/cpp/emfit_core.cpython-312-x86_64-linux-gnu.so` | `b32a6e4e53c59d42d807ff5cb1d0fa3313dcdcd6c946bb167538a64ad78afc0f` |

Hashed items: 62 (runner 1, driver 1, analyser 1, solver entry point 1, package files 57, compiled extensions 1). Distinct paths: 61.

## 7. Clean-tree checks

The driver captures the tree state with `git status --porcelain --untracked-files=no` — tracked files only, so untracked files are invisible to this check. It performs the check at block start, at block end, and per case.

| Check | s1 | s2 |
| --- | --- | --- |
| clean at block start | `true` | `true` |
| dirty paths at start | `[]` | `[]` |
| clean at block end | `true` | `null` |
| dirty paths at end | `[]` | `[]` |
| per-case recheck ok | `true` | `null` |

`s1` is clean at start and at end with no dirty paths. `s2` is clean at start with no dirty paths, but **its end-of-block check was never performed** because the block never ended: `clean_tracked_end` is `null` and `per_case_recheck_ok` is `null`. The recorded `dirty_paths_end: []` for `s2` is an *absent measurement*, not an observation of a clean tree. These clean-tree results are about the working tree only; they say nothing about commits, which is the actual failure (§3).

## 8. Incarnation and restart history

| Block | Incarnation | pid | Started (UTC) | Ended (UTC) | Outcome | keys_ok | keys_gated | keys_skipped |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| s1 | 1 | 2264706 | 2026-12-15T02:40:15Z | null | interrupted | 16 | 0 | 0 |
| s1 | 2 | 338942 | 2026-12-15T16:50:35Z | 2026-12-16T16:24:55Z | completed | 14 | 0 | 16 |
| s2 | 1 | 3042914 | 2026-12-16T17:15:43Z | null | in_progress | 4 | 0 | 0 |

`s1` was interrupted after incarnation 1 and restarted as incarnation 2, which completed the block on 2026-12-16T16:24:55Z; incarnation 2's `keys_skipped` list is exactly incarnation 1's 16 `keys_ok` keys, and 16 + 14 = 30 keys. `s2` ran a single incarnation (pid 3042914) that never reached block end: `ended` is `null` and `outcome` is `in_progress`.

Recorded argv, both blocks:

- `s1` (both incarnations): `["tools/host/mode_convergence/run_paired_scopeB.py", "--block", "s1", "--max-gb", "48"]`
- `s1` incarnation 1 argv: `["tools/host/mode_convergence/run_paired_scopeB.py", "--block", "s1", "--max-gb", "48"]`
- `s1` incarnation 2 argv: `["tools/host/mode_convergence/run_paired_scopeB.py", "--block", "s1", "--max-gb", "48"]`
- `s2` incarnation 1 argv: `["tools/host/mode_convergence/run_paired_scopeB.py", "--block", "s2", "--max-gb", "48"]`

## 9. How s2 was stopped

The operator sent **SIGTERM**: `kill 3042914`, the pid taken from `s2/meta.json` `incarnations[-1].pid`. Afterwards `/proc/3042914` no longer exists and no `run_paired_scopeB.py` process is running.

What SIGTERM did to the evidence: Python installs no SIGTERM handler here, so the process died immediately. **Nothing partial was written** — no partial record, no partial attempt, no temporary or stray file anywhere under `tools/host/mode_convergence/out/paired/pairedB`. `s2/meta.json` stayed at its last checkpoint (last write 2026-12-16T17:38:16Z) and is byte-identical to the pre-SIGTERM state: 13070 bytes, sha256 `4b8bbf98c8628eeaac48e7617a07da1fc56e2c122324ef68a2ce616105fb92b8`, `completed: false`, `ended: null`, `completed_at: null`, incarnation 1 `ended: null` / `outcome: in_progress`. **SIGTERM wrote no termination marker.**

Why not Ctrl-C. The driver wraps the per-key solve as:

```python
try:
    rec = solve_record(...)
except BaseException as exc:
    if isinstance(exc, SystemExit):
        raise
    rec = record_error(...)
```

`KeyboardInterrupt` is a `BaseException`, so a Ctrl-C during a solve is swallowed and converted into an **error record**: it would have written an error attempt for that key — burning one of the two permitted attempts — and the loop would have **continued**. SIGTERM terminates the interpreter without raising, so nothing partial is written and the meta stays at its last checkpoint. SIGTERM was therefore the clean stop. No attempt was burned: `s2` holds 4 records and 4 attempts.

## 10. The analyser's unmodified output

`analyse_paired_scopeB.py` (1,951 lines, sha256 `25b2055fecfa07ad5a05bafee7f38a2a3d418ff7ff9021ecc884421da3ad0859`) was **not modified**. Its imports are `argparse`, `csv`, `datetime`, `hashlib`, `json`, `sys`, `pathlib` only — no `subprocess`, no `os`, no `git`, no `glob`. It reads both blocks' meta, records and attempts, the manifest CSV, prereg rev2, the ruling, the 62 sources and itself, and writes only into its output directory.

It was run **twice** on the frozen evidence, exit status **2** both times: the operator's queued run at 2026-12-16T19:18:23Z and a re-run at 2026-12-16T19:19:42Z. `paired_scopeB_analysis.md` and `paired_scopeB_analysis.csv` came out **byte-identical** between the two runs; `paired_scopeB_checks.json` differs in exactly one leaf, `$.provenance.generated_utc` (operator `2026-12-16T19:18:23.154161+00:00`, sha256 `87f03c8cf40178d234e19608767e61adb59b9c028a09532ad0f8e7b73d7555ed`; re-run `2026-12-16T19:19:42.046856+00:00`, sha256 `21cd621caa0e6cd7d092cb7afee8ce7f36c9d78f8277490bcdd87a3bebdab105`, the archived copy).

### 10.1 Archived analyser output

| File | Bytes | SHA-256 |
| --- | --- | --- |
| `docs/design/paired_scopeB_aborted_2026_12_16/analyser_stdout.txt` | 3785 | `5ee6c402aae26e8d22b3494502583ac9906d9ebb075a4ad95faecb5d51c8a152` |
| `docs/design/paired_scopeB_aborted_2026_12_16/paired_scopeB_analysis.csv` | 2559 | `b2069b706aedaa1003759748b962a9edd509c458548010289737d42add23c311` |
| `docs/design/paired_scopeB_aborted_2026_12_16/paired_scopeB_analysis.md` | 35969 | `a28d0ce504ac8c803c0d6de1cd4734890fa5977a9bf34a870d519b0dea75b449` |
| `docs/design/paired_scopeB_aborted_2026_12_16/paired_scopeB_checks.json` | 52002 | `21cd621caa0e6cd7d092cb7afee8ce7f36c9d78f8277490bcdd87a3bebdab105` |

### 10.2 Verbatim analyser stdout

Reproduced below byte for byte from `docs/design/paired_scopeB_aborted_2026_12_16/analyser_stdout.txt` (exit status 2):

```text
Scope-B paired acquisition analysis (pairedB)
  paired-dir: tools/host/mode_convergence/out/paired/pairedB
  manifest  : docs/design/preregistration_paired_two_session_scopeB_2026_12_15.configs.csv
  Level-1 verdict: FAIL  (57 failure(s))
    [PASS] check  1: manifest match (spec / spec_hash / case_key rebuilt from the manifest row)
    [PASS] check  2: retained-file sha256 (records, attempts, failures re-hashed on disk)
    [PASS] check  3: existence of every artefact named in attempts and failures
    [PASS] check  4: timestamps inside block and incarnation windows; incarnation ordering
    [PASS] check  5: mode2d_dense_max == 1e9 in every ok record and every ok attempt
    [PASS] check  6: result.n_dof == manifest predicted_n_dof for every ok record
    [FAIL] check  7: pair closure: both closures usable and specs agree outside 'closure'  (26 failure(s))
    [FAIL] check  8: both blocks completed == true  (1 failure(s))
    [FAIL] check  9: cross-block identity (env, repo_head, sources, source_tree)  (4 failure(s))
    [PASS] check 10: on-disk identity now (runner, driver, analyser, solver, package, extensions)
    [FAIL] check 11: per-block structural + admission consistency (schema/tag/keys/gate/hashes/attempts)  (26 failure(s))
  block s1: completed=True usable=30 gated=0 missing=0
  block s2: completed=False usable=4 gated=0 missing=26
  Level-2 rows: 5 geometry rows / 5 pairing units; resolution_status = 'NOT ASSESSED (deferred to TE review)'
  written: tools/host/mode_convergence/out/paired/pairedB/analysis/paired_scopeB_analysis.md
  written: tools/host/mode_convergence/out/paired/pairedB/analysis/paired_scopeB_analysis.csv
  written: tools/host/mode_convergence/out/paired/pairedB/analysis/paired_scopeB_checks.json
  first failures:
    - check 7 [pec_box__W12.8mm_H4.0mm_dx0.1333mm]: block s2 unit arm=scopeB_physical W=12.8 H=4.0 dx=0.1333 eps=4.4 uniform=- guard=-: closure open key open__W12.8mm_H4.0mm_dx0.1333mm has no records entry
    - check 7 [pec_box__W12.8mm_H4.0mm_dx0.1333mm]: block s2 unit arm=scopeB_physical W=12.8 H=4.0 dx=0.1333 eps=4.4 uniform=- guard=-: closure pec_box key pec_box__W12.8mm_H4.0mm_dx0.1333mm has no records entry
    - check 7 [pec_box__W6.4mm_H8.8mm_dx0.4mm]: block s2 unit arm=scopeB_physical W=6.4 H=8.8 dx=0.4 eps=4.4 uniform=- guard=-: closure open key open__W6.4mm_H8.8mm_dx0.4mm has no records entry
    - check 7 [pec_box__W6.4mm_H8.8mm_dx0.4mm]: block s2 unit arm=scopeB_physical W=6.4 H=8.8 dx=0.4 eps=4.4 uniform=- guard=-: closure pec_box key pec_box__W6.4mm_H8.8mm_dx0.4mm has no records entry
    - check 7 [pec_box__W6.4mm_H8.8mm_dx0.2mm]: block s2 unit arm=scopeB_physical W=6.4 H=8.8 dx=0.2 eps=4.4 uniform=- guard=-: closure open key open__W6.4mm_H8.8mm_dx0.2mm has no records entry
    - check 7 [pec_box__W6.4mm_H8.8mm_dx0.2mm]: block s2 unit arm=scopeB_physical W=6.4 H=8.8 dx=0.2 eps=4.4 uniform=- guard=-: closure pec_box key pec_box__W6.4mm_H8.8mm_dx0.2mm has no records entry
    - check 7 [pec_box__W6.4mm_H8.8mm_dx0.1333mm]: block s2 unit arm=scopeB_physical W=6.4 H=8.8 dx=0.1333 eps=4.4 uniform=- guard=-: closure open key open__W6.4mm_H8.8mm_dx0.1333mm has no records entry
    - check 7 [pec_box__W6.4mm_H8.8mm_dx0.1333mm]: block s2 unit arm=scopeB_physical W=6.4 H=8.8 dx=0.1333 eps=4.4 uniform=- guard=-: closure pec_box key pec_box__W6.4mm_H8.8mm_dx0.1333mm has no records entry
    - check 7 [pec_box__W9.6mm_H8.8mm_dx0.4mm]: block s2 unit arm=scopeB_physical W=9.6 H=8.8 dx=0.4 eps=4.4 uniform=- guard=-: closure open key open__W9.6mm_H8.8mm_dx0.4mm has no records entry
    - check 7 [pec_box__W9.6mm_H8.8mm_dx0.4mm]: block s2 unit arm=scopeB_physical W=9.6 H=8.8 dx=0.4 eps=4.4 uniform=- guard=-: closure pec_box key pec_box__W9.6mm_H8.8mm_dx0.4mm has no records entry
```

### 10.3 Level-1 check summary (57 failures)

| # | Check | Result | Failures |
| --- | --- | --- | --- |
| 1 | manifest match (spec / spec_hash / case_key rebuilt from the manifest row) | PASS | 0 |
| 2 | retained-file sha256 (records, attempts, failures re-hashed on disk) | PASS | 0 |
| 3 | existence of every artefact named in attempts and failures | PASS | 0 |
| 4 | timestamps inside block and incarnation windows; incarnation ordering | PASS | 0 |
| 5 | mode2d_dense_max == 1e9 in every ok record and every ok attempt | PASS | 0 |
| 6 | result.n_dof == manifest predicted_n_dof for every ok record | PASS | 0 |
| 7 | pair closure: both closures usable and specs agree outside 'closure' | FAIL | 26 |
| 8 | both blocks completed == true | FAIL | 1 |
| 9 | cross-block identity (env, repo_head, sources, source_tree) | FAIL | 4 |
| 10 | on-disk identity now (runner, driver, analyser, solver, package, extensions) | PASS | 0 |
| 11 | per-block structural + admission consistency (schema/tag/keys/gate/hashes/attempts) | FAIL | 26 |

Per-block lines printed by the analyser: `block s1: completed=True usable=30 gated=0 missing=0` and `block s2: completed=False usable=4 gated=0 missing=26`. The level-2 geometry layer reports 5 geometry rows over 5 pairing units with `resolution_status` = `NOT ASSESSED (deferred to TE review)` — it does not assess pairing and must not be read as an assessment of it.

## 11. Evidence retained and governing documents

Retained block evidence (both untouched):

| File | Bytes | SHA-256 |
| --- | --- | --- |
| `tools/host/mode_convergence/out/paired/pairedB/s1/meta.json` | 36424 | `5903aa7e849bf036b76ca6d9b30a7bf4d109ccb108cb78a59bb42528a19624bc` |
| `tools/host/mode_convergence/out/paired/pairedB/s2/meta.json` | 13070 | `4b8bbf98c8628eeaac48e7617a07da1fc56e2c122324ef68a2ce616105fb92b8` |

`s1` holds 30 case files and 30 attempt files (case == attempt 1, byte-identical); `s2` holds 4 case files and 4 attempt files (case == attempt 1, byte-identical; case sha256 `9827a06a...` open dx0.2, `ee46e891...` open dx0.4, `6c536784...` pec_box dx0.2, `e37292c3...` pec_box dx0.4). No temporary, partial or stray file exists anywhere under `tools/host/mode_convergence/out/paired/pairedB`.

Governing documents (sha256 verified by the analyser's own provenance block):

| Document | SHA-256 | Note |
| --- | --- | --- |
| `docs/design/preregistration_paired_two_session_scopeB_2026_12_15.configs.csv` | `ade19145d66514de6eb8ef38abf7c3373d6f8850d0dbde19ee169af51ee0dcab` | retention manifest, 30 rows |
| `docs/design/preregistration_paired_two_session_scopeB_2026_12_15_rev2.md` | `e15424317438ccf72be666de8d5e26c0dcb066b9d9f0f1a6c6193282114db5ec` | prereg rev2 (§4.5(iv), §4.6, §5.5) |
| `docs/design/te_ruling_2026_12_15_scopeB_preregistration.md` | `74261d2fdb8ccb44bd934d671868d3b459d6932040cb59bdee1a66b0ba42c9c2` | the pre-existing ruling |

Branch at the time of the acquisition: `ui/revive` — taken from the session's working notes, **not** independently verifiable in this environment (no git binary available).

## 12. TE ruling, 2026-12-16 (quoted verbatim)

> TE RULING (2026-12-16) — Scope B repo provenance incident: NOT ADMISSIBLE as preregistered paired-resolution evidence.  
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

Note for the reader of §5: the ruling's phrase "all four intervening commit IDs" reflects the earlier working count; the verified count is eight commits, all listed in §5. See the correction entry in §15.

## 13. Disposition

- **The existing `s1` and `s2` outputs are historical diagnostic evidence only.** They support no paired-resolution claim and must not be cited as preregistered Scope B evidence.
- **No reuse.** `s1` must not be paired with a newly acquired `s2`. No partial output is to be deleted: the 4 completed `s2` keys stay on disk exactly as they are.
- **No amendment.** Check 9, `meta.json` and the acceptance rules are not to be edited; retained records are not to be rewritten (prereg rev2 §5.5). The analyser stays frozen.
- **A fresh two-block acquisition is REQUIRED** under a corrected, newly authorised preregistration. **That successor preregistration is NOT part of this document** and is not drafted here.
- The successor preregistration must separate four distinct fields: `frozen_source_revision` (an immutable anchor captured before `s1` starts), `incarnation_head` (the actual git HEAD at each launch and restart), `source_hashes`, and `source_tree_clean`. The driver must never overwrite the frozen source revision on resume.
- It must select exactly one unambiguous policy and the document and the implementation must agree exactly: **Policy A** — no commits anywhere in the repository between `s1` start and `s2` end; or **Policy B** — commits outside the protected paths are allowed, with a frozen anchor plus a full source-hash manifest binding, and incarnation HEADs recorded separately.
- The same 30-key / 60-solve scope may be retained.
- A fresh retention manifest and a complete evidence archive are required for the fresh acquisition.
- Docker pool: TE cannot prune. The operator must inspect ownership before removing anything, and the persistent execution container must not be deleted.
- Solver execution under the successor acquisition is **NOT YET AUTHORISED**.

## 14. Diagnostic content — NOT ADMISSIBLE EVIDENCE, DIAGNOSTIC ONLY

> **The numbers below are NOT admissible evidence of anything. They are diagnostic only** — the 4 keys that `s2` happened to finish before it was stopped. They must not be used for any resolution, comparison, claim or downstream analysis.

Betas printed by the driver as diagnostic output (key geometry `W12.8mm_H4.0mm`):

| Boundary | Key | Beta (diagnostic) | Wall (s) |
| --- | --- | --- | --- |
| open | W12.8mm_H4.0mm, dx 0.4 | 241.276270035 | 7.9 |
| pec_box | W12.8mm_H4.0mm, dx 0.4 | 227.921857066 | 6.9 |
| open | W12.8mm_H4.0mm, dx 0.2 | 240.619589707 | 722.1 |
| pec_box | W12.8mm_H4.0mm, dx 0.2 | 227.516453207 | 615.2 |

Observation, also diagnostic: for all 4 of these keys the recorded `record.result` and `record.spec` are **equal** between `s1` and `s2`; the enclosing case files differ only in `block`, `timestamp`, `wall_s` and `rss_mb_highwater`. That is consistent with the source-hash identity in §6 and with nothing having changed in the solver. It does not make the pair admissible.

## 15. Append-only log

### 2026-12-16 — correction to the commit count (supersedes the earlier working note)

An earlier working note on this incident stated that **four** commits fell between the two recorded heads, touching 15 changed paths. That count is wrong and is corrected here. The verified range `194d0f8e..aee98275` contains **eight** commits, all listed in §5, with 22 changed-path entries over 16 unique paths (15 unique paths once the `docs/kb/` note in `c8067675` is excluded). The four UI commits named in the earlier note — `04b7afc2`, `145f02ff`, `87b90f63`, `aee98275` — account for 13 changed-path entries over 11 unique paths, not 15. The earlier figure is superseded by §5 of this document; no other statement in the earlier note is affected, and nothing above this entry has been edited.

## Appendix A — git EOL normalisation of the archived CSV (appended 2026-12-16)

This appendix records a git EOL-normalisation artefact affecting the archived analyser output. It changes nothing above this line; the entry is appended, as §15 requires.

### A.1 What git reported at commit time

When the archive `docs/design/paired_scopeB_aborted_2026_12_16/` was committed (commit `2c0abb1`), git printed:

```text
warning: in the working copy of 'docs/design/paired_scopeB_aborted_2026_12_16/paired_scopeB_analysis.csv', CRLF will be replaced by LF the next time Git touches it
```

### A.2 Verification without git

Verification was performed without a git binary: git blob oids were recomputed from the on-disk bytes as `sha1('blob <len>\0' + bytes)` and compared against the HEAD blob oids reported by `git ls-tree -r HEAD`.

| File | On-disk bytes | On-disk sha256 | CRLF | HEAD blob oid | Verdict |
| --- | --- | --- | --- | --- | --- |
| `analyser_stdout.txt` | 3785 | `5ee6c402aae26e8d22b3494502583ac9906d9ebb075a4ad95faecb5d51c8a152` | 0 | `7cef12bb3a4af4171f26fe57a5ce68eaeb303654` = raw bytes | VERBATIM |
| `paired_scopeB_analysis.md` | 35969 | `a28d0ce504ac8c803c0d6de1cd4734890fa5977a9bf34a870d519b0dea75b449` | 0 | `99b576523e3d12f806f7c9502b5ceb204fdf906c` = raw bytes | VERBATIM |
| `paired_scopeB_checks.json` | 52002 | `21cd621caa0e6cd7d092cb7afee8ce7f36c9d78f8277490bcdd87a3bebdab105` | 0 | `9bd79e114fff762ffb85c89232d1dae799f58a37` = raw bytes | VERBATIM |
| `paired_scopeB_analysis.csv` | 2559 | `b2069b706aedaa1003759748b962a9edd509c458548010289737d42add23c311` | 6 | `0692f88afdb89813dba324264d406b2001560fdb` = LF-normalised bytes | NORMALISED |

`paired_scopeB_analysis.csv`, in detail:

- **On disk** (as written by the analyser, and the bytes whose sha256 the body of this report quotes in §10.1): 2559 B, sha256 `b2069b706aedaa1003759748b962a9edd509c458548010289737d42add23c311`, 6 CRLF pairs, 0 lone CR. Its raw git blob oid would be `2dd4bc6c0dd122e710960a807bcfd9baa929fed5`.
- **Blob actually stored in `2c0abb1`**: `0692f88afdb89813dba324264d406b2001560fdb` = the same bytes with the 6 CRLF pairs collapsed to LF — 2553 B, sha256 `2f6870f948f68ff7ab4f13308d5837c63337f58ce531df741f994c685d9d27ca`.
- Verdict: **NORMALISED** (CRLF → LF at staging time), not verbatim.

### A.3 Consequence

The on-disk file `b2069b70…` is the authoritative analyser artefact and is unchanged. But a checkout of the blob committed in `2c0abb1` yields the LF-normalised 2553 B variant, which does **not** hash to `b2069b70…`. No `.gitattributes` existed anywhere in the tree, and the repository `.git/config` is not visible from the container, so the exact mechanism that performed the normalisation is not observable in-tree. The other three archive files were unaffected: they contain no CRLF and their stored blobs equal their on-disk bytes.

### A.4 Remediation (same follow-up commit)

1. Added `docs/design/paired_scopeB_aborted_2026_12_16/.gitattributes` containing `* -text`, so that no file in this archive directory is ever EOL-normalised.
2. The CSV was re-staged from disk, so that the stored blob becomes `2dd4bc6c0dd122e710960a807bcfd9baa929fed5` (raw CRLF bytes, 2559 B, sha256 `b2069b70…`), making a checkout of the archive byte-identical to the analyser output.
3. This appendix was appended.

Nothing else in the archive changed. Both hash pairs are recorded here so that the archive is verifiable either way.



---

## 16. Record-wording clarification (TE round-11 ruling, 2026-12-17)

The TE round-11 ruling of 2026-12-17 (`docs/design/te_ruling_2026_12_17_paired_rev5_round11.md`, Q3
"Record wording correction") requires a clarification of a statement made in the round-11 query
(`docs/design/te_query_round11_paired_rev5_pairwide_lock_2026_12_17.md`). The query stated that no
acquisition had been launched "under any revision". That wording is too broad, because the revision 2
acquisition WAS launched and was subsequently ruled inadmissible.

The accurate statement, quoted from the ruling:

> No acquisition has been launched under revision 5, and no revision 5 pair anchor exists. The
> revision 2 acquisition was launched, then ruled inadmissible as preregistered evidence. Its outputs
> remain preserved as historical diagnostic records.

The revision 2 outputs in `tools/host/mode_convergence/out/paired/pairedB/` remain preserved, in place,
as historical diagnostic records; they are not adopted, moved, overwritten or used as records in
revision 5. This clarification changes neither the revision 5 scientific scope nor the revision 5
launch authority.
