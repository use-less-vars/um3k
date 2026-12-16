# Scope-B paired acquisition analysis (tag `pairedB`)

READ-ONLY analyser. Nothing in this report was produced by a solve: every
number below is re-read from the artefacts written by `run_paired_scopeB.py`
(or is an arithmetic difference between two such numbers).

## Provenance

- analyser: `tools/host/mode_convergence/analyse_paired_scopeB.py`
- analyser sha256 (on disk now): `25b2055fecfa07ad5a05bafee7f38a2a3d418ff7ff9021ecc884421da3ad0859`
- manifest: `docs/design/preregistration_paired_two_session_scopeB_2026_12_15.configs.csv` (sha256 on disk now `ade19145d66514de6eb8ef38abf7c3373d6f8850d0dbde19ee169af51ee0dcab`, 30 rows)
- runner helper source used for spec rebuild: `run_mode_convergence`
- repo_head (recorded): s1=`1c0c1510e9d26b784772dd8ae724d9c6f84c2140`, s2=`aee98275b392efd057e3ff513d62eb15ea80e71c`
- prereg -- s1: `docs/design/preregistration_paired_two_session_scopeB_2026_12_15_rev2.md` sha256 `e15424317438ccf72be666de8d5e26c0dcb066b9d9f0f1a6c6193282114db5ec` | s2: `docs/design/preregistration_paired_two_session_scopeB_2026_12_15_rev2.md` sha256 `e15424317438ccf72be666de8d5e26c0dcb066b9d9f0f1a6c6193282114db5ec`
- ruling -- s1: `docs/design/te_ruling_2026_12_15_scopeB_preregistration.md` sha256 `74261d2fdb8ccb44bd934d671868d3b459d6932040cb59bdee1a66b0ba42c9c2` | s2: `docs/design/te_ruling_2026_12_15_scopeB_preregistration.md` sha256 `74261d2fdb8ccb44bd934d671868d3b459d6932040cb59bdee1a66b0ba42c9c2`

## Blocks

| block | completed | started | ended | usable ok | gated | missing |
| --- | --- | --- | --- | --- | --- | --- |
| s1 | True | 2026-12-15T02:40:15Z | 2026-12-16T16:24:55Z | 30 | 0 | 0 |
| s2 | False | 2026-12-16T17:15:43Z | None | 4 | 0 | 26 |

## Recorded environment (per block, as written by the driver)

| field | s1 | s2 |
| --- | --- | --- |
| env.platform | Linux-7.0.0-44-generic-x86_64-with-glibc2.39 | Linux-7.0.0-44-generic-x86_64-with-glibc2.39 |
| env.python | 3.12.3 | 3.12.3 |
| env.numpy | 1.26.4 | 1.26.4 |
| env.scipy | 1.11.4 | 1.11.4 |
| env.cpu_count | 12 | 12 |
| env.thread_env_set | {'MKL_NUM_THREADS': '1', 'NUMEXPR_NUM_THREADS': '1', 'OMP_NUM_THREADS': '1', 'OPENBLAS_NUM_THREADS': '1'} | {'MKL_NUM_THREADS': '1', 'NUMEXPR_NUM_THREADS': '1', 'OMP_NUM_THREADS': '1', 'OPENBLAS_NUM_THREADS': '1'} |
| env.thread_env_asserted | True | True |
| source_tree.clean_tracked_start | True | True |
| source_tree.clean_tracked_end | True | None |
| source_tree.per_case_recheck_ok | True | None |

## Level-1 mechanical checks

Verdict: **FAIL** (57 failure(s))

| # | check | status | details |
| --- | --- | --- | --- |
| 1 | manifest match (spec / spec_hash / case_key rebuilt from the manifest row) | PASS | - |
| 2 | retained-file sha256 (records, attempts, failures re-hashed on disk) | PASS | - |
| 3 | existence of every artefact named in attempts and failures | PASS | - |
| 4 | timestamps inside block and incarnation windows; incarnation ordering | PASS | - |
| 5 | mode2d_dense_max == 1e9 in every ok record and every ok attempt | PASS | - |
| 6 | result.n_dof == manifest predicted_n_dof for every ok record | PASS | - |
| 7 | pair closure: both closures usable and specs agree outside 'closure' | FAIL | block s1 unit arm=scopeB_physical W=12.8 H=4.0 dx=0.4 eps=4.4 uniform=- guard=-: both closures usable; specs agree outside 'closure' ; block s2 unit arm=scopeB_physical W=12.8 H=4.0 dx=0.4 eps=4.4 uniform=- guard=-: both closures usable; specs agree outside 'closure' ; block s1 unit arm=scopeB_physical W=12.8 H=4.0 dx=0.2 eps=4.4 uniform=- guard=-: both closures usable; specs agree outside 'closure' ; block s2 unit arm=scopeB_physical W=12.8 H=4.0 dx=0.2 eps=4.4 uniform=- guard=-: both closures usable; specs agree outside 'closure' ; block s1 unit arm=scopeB_physical W=12.8 H=4.0 dx=0.1333 eps=4.4 uniform=- guard=-: both closures usable; specs agree outside 'closure' ; FAIL: block s2 unit arm=scopeB_physical W=12.8 H=4.0 dx=0.1333 eps=4.4 uniform=- guard=-: closure open key open__W12.8mm_H4.0mm_dx0.1333mm has no records entry ; ... (+37 more details; see the full failures list) |
| 8 | both blocks completed == true | FAIL | FAIL: block s2: completed is False (must be true) |
| 9 | cross-block identity (env, repo_head, sources, source_tree) | FAIL | FAIL: block s2: source_tree.clean_tracked_end is None (must be true) ; FAIL: block s2: source_tree.per_case_recheck_ok is None (must be true) ; FAIL: block s2: source_tree.hashes_start != hashes_end: fields only in left: ['analyser', 'compiled_extensions', 'driver', 'package_digest', 'runner', 'solver'] ; FAIL: repo_head differs between s1 ('1c0c1510e9d26b784772dd8ae724d9c6f84c2140') and s2 ('aee98275b392efd057e3ff513d62eb15ea80e71c') |
| 10 | on-disk identity now (runner, driver, analyser, solver, package, extensions) | PASS | - |
| 11 | per-block structural + admission consistency (schema/tag/keys/gate/hashes/attempts) | FAIL | FAIL: block s2: key MISSING (NOT DETERMINED): no records entry ; FAIL: block s2: key MISSING (NOT DETERMINED): no records entry ; FAIL: block s2: key MISSING (NOT DETERMINED): no records entry ; FAIL: block s2: key MISSING (NOT DETERMINED): no records entry ; FAIL: block s2: key MISSING (NOT DETERMINED): no records entry ; FAIL: block s2: key MISSING (NOT DETERMINED): no records entry ; ... (+20 more details; see the full failures list) |

## Level-1 failures (full list)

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
- check 7 [pec_box__W9.6mm_H8.8mm_dx0.2mm]: block s2 unit arm=scopeB_physical W=9.6 H=8.8 dx=0.2 eps=4.4 uniform=- guard=-: closure open key open__W9.6mm_H8.8mm_dx0.2mm has no records entry
- check 7 [pec_box__W9.6mm_H8.8mm_dx0.2mm]: block s2 unit arm=scopeB_physical W=9.6 H=8.8 dx=0.2 eps=4.4 uniform=- guard=-: closure pec_box key pec_box__W9.6mm_H8.8mm_dx0.2mm has no records entry
- check 7 [pec_box__W9.6mm_H8.8mm_dx0.1333mm]: block s2 unit arm=scopeB_physical W=9.6 H=8.8 dx=0.1333 eps=4.4 uniform=- guard=-: closure open key open__W9.6mm_H8.8mm_dx0.1333mm has no records entry
- check 7 [pec_box__W9.6mm_H8.8mm_dx0.1333mm]: block s2 unit arm=scopeB_physical W=9.6 H=8.8 dx=0.1333 eps=4.4 uniform=- guard=-: closure pec_box key pec_box__W9.6mm_H8.8mm_dx0.1333mm has no records entry
- check 7 [pec_box__W6.4mm_H2.4mm_dx0.4mm__eps1_uniform]: block s2 unit arm=control W=6.4 H=2.4 dx=0.4 eps=1.0 uniform=1.0 guard=false: closure open key open__W6.4mm_H2.4mm_dx0.4mm__eps1_uniform has no records entry
- check 7 [pec_box__W6.4mm_H2.4mm_dx0.4mm__eps1_uniform]: block s2 unit arm=control W=6.4 H=2.4 dx=0.4 eps=1.0 uniform=1.0 guard=false: closure pec_box key pec_box__W6.4mm_H2.4mm_dx0.4mm__eps1_uniform has no records entry
- check 7 [pec_box__W6.4mm_H2.4mm_dx0.2mm__eps1_uniform]: block s2 unit arm=control W=6.4 H=2.4 dx=0.2 eps=1.0 uniform=1.0 guard=false: closure open key open__W6.4mm_H2.4mm_dx0.2mm__eps1_uniform has no records entry
- check 7 [pec_box__W6.4mm_H2.4mm_dx0.2mm__eps1_uniform]: block s2 unit arm=control W=6.4 H=2.4 dx=0.2 eps=1.0 uniform=1.0 guard=false: closure pec_box key pec_box__W6.4mm_H2.4mm_dx0.2mm__eps1_uniform has no records entry
- check 7 [pec_box__W6.4mm_H2.4mm_dx0.1333mm__eps1_uniform]: block s2 unit arm=control W=6.4 H=2.4 dx=0.1333 eps=1.0 uniform=1.0 guard=false: closure open key open__W6.4mm_H2.4mm_dx0.1333mm__eps1_uniform has no records entry
- check 7 [pec_box__W6.4mm_H2.4mm_dx0.1333mm__eps1_uniform]: block s2 unit arm=control W=6.4 H=2.4 dx=0.1333 eps=1.0 uniform=1.0 guard=false: closure pec_box key pec_box__W6.4mm_H2.4mm_dx0.1333mm__eps1_uniform has no records entry
- check 7 [pec_box__W6.4mm_H2.4mm_dx0.4mm__eps4.4_uniform]: block s2 unit arm=control W=6.4 H=2.4 dx=0.4 eps=4.4 uniform=4.4 guard=false: closure open key open__W6.4mm_H2.4mm_dx0.4mm__eps4.4_uniform has no records entry
- check 7 [pec_box__W6.4mm_H2.4mm_dx0.4mm__eps4.4_uniform]: block s2 unit arm=control W=6.4 H=2.4 dx=0.4 eps=4.4 uniform=4.4 guard=false: closure pec_box key pec_box__W6.4mm_H2.4mm_dx0.4mm__eps4.4_uniform has no records entry
- check 7 [pec_box__W6.4mm_H2.4mm_dx0.2mm__eps4.4_uniform]: block s2 unit arm=control W=6.4 H=2.4 dx=0.2 eps=4.4 uniform=4.4 guard=false: closure open key open__W6.4mm_H2.4mm_dx0.2mm__eps4.4_uniform has no records entry
- check 7 [pec_box__W6.4mm_H2.4mm_dx0.2mm__eps4.4_uniform]: block s2 unit arm=control W=6.4 H=2.4 dx=0.2 eps=4.4 uniform=4.4 guard=false: closure pec_box key pec_box__W6.4mm_H2.4mm_dx0.2mm__eps4.4_uniform has no records entry
- check 7 [pec_box__W6.4mm_H2.4mm_dx0.1333mm__eps4.4_uniform]: block s2 unit arm=control W=6.4 H=2.4 dx=0.1333 eps=4.4 uniform=4.4 guard=false: closure open key open__W6.4mm_H2.4mm_dx0.1333mm__eps4.4_uniform has no records entry
- check 7 [pec_box__W6.4mm_H2.4mm_dx0.1333mm__eps4.4_uniform]: block s2 unit arm=control W=6.4 H=2.4 dx=0.1333 eps=4.4 uniform=4.4 guard=false: closure pec_box key pec_box__W6.4mm_H2.4mm_dx0.1333mm__eps4.4_uniform has no records entry
- check 8: block s2: completed is False (must be true)
- check 9: block s2: source_tree.clean_tracked_end is None (must be true)
- check 9: block s2: source_tree.per_case_recheck_ok is None (must be true)
- check 9: block s2: source_tree.hashes_start != hashes_end: fields only in left: ['analyser', 'compiled_extensions', 'driver', 'package_digest', 'runner', 'solver']
- check 9: repo_head differs between s1 ('1c0c1510e9d26b784772dd8ae724d9c6f84c2140') and s2 ('aee98275b392efd057e3ff513d62eb15ea80e71c')
- check 11 [open__W12.8mm_H4.0mm_dx0.1333mm]: block s2: key MISSING (NOT DETERMINED): no records entry
- check 11 [pec_box__W12.8mm_H4.0mm_dx0.1333mm]: block s2: key MISSING (NOT DETERMINED): no records entry
- check 11 [open__W6.4mm_H8.8mm_dx0.4mm]: block s2: key MISSING (NOT DETERMINED): no records entry
- check 11 [pec_box__W6.4mm_H8.8mm_dx0.4mm]: block s2: key MISSING (NOT DETERMINED): no records entry
- check 11 [open__W6.4mm_H8.8mm_dx0.2mm]: block s2: key MISSING (NOT DETERMINED): no records entry
- check 11 [pec_box__W6.4mm_H8.8mm_dx0.2mm]: block s2: key MISSING (NOT DETERMINED): no records entry
- check 11 [open__W6.4mm_H8.8mm_dx0.1333mm]: block s2: key MISSING (NOT DETERMINED): no records entry
- check 11 [pec_box__W6.4mm_H8.8mm_dx0.1333mm]: block s2: key MISSING (NOT DETERMINED): no records entry
- check 11 [open__W9.6mm_H8.8mm_dx0.4mm]: block s2: key MISSING (NOT DETERMINED): no records entry
- check 11 [pec_box__W9.6mm_H8.8mm_dx0.4mm]: block s2: key MISSING (NOT DETERMINED): no records entry
- check 11 [open__W9.6mm_H8.8mm_dx0.2mm]: block s2: key MISSING (NOT DETERMINED): no records entry
- check 11 [pec_box__W9.6mm_H8.8mm_dx0.2mm]: block s2: key MISSING (NOT DETERMINED): no records entry
- check 11 [open__W9.6mm_H8.8mm_dx0.1333mm]: block s2: key MISSING (NOT DETERMINED): no records entry
- check 11 [pec_box__W9.6mm_H8.8mm_dx0.1333mm]: block s2: key MISSING (NOT DETERMINED): no records entry
- check 11 [open__W6.4mm_H2.4mm_dx0.4mm__eps1_uniform]: block s2: key MISSING (NOT DETERMINED): no records entry
- check 11 [pec_box__W6.4mm_H2.4mm_dx0.4mm__eps1_uniform]: block s2: key MISSING (NOT DETERMINED): no records entry
- check 11 [open__W6.4mm_H2.4mm_dx0.2mm__eps1_uniform]: block s2: key MISSING (NOT DETERMINED): no records entry
- check 11 [pec_box__W6.4mm_H2.4mm_dx0.2mm__eps1_uniform]: block s2: key MISSING (NOT DETERMINED): no records entry
- check 11 [open__W6.4mm_H2.4mm_dx0.1333mm__eps1_uniform]: block s2: key MISSING (NOT DETERMINED): no records entry
- check 11 [pec_box__W6.4mm_H2.4mm_dx0.1333mm__eps1_uniform]: block s2: key MISSING (NOT DETERMINED): no records entry
- check 11 [open__W6.4mm_H2.4mm_dx0.4mm__eps4.4_uniform]: block s2: key MISSING (NOT DETERMINED): no records entry
- check 11 [pec_box__W6.4mm_H2.4mm_dx0.4mm__eps4.4_uniform]: block s2: key MISSING (NOT DETERMINED): no records entry
- check 11 [open__W6.4mm_H2.4mm_dx0.2mm__eps4.4_uniform]: block s2: key MISSING (NOT DETERMINED): no records entry
- check 11 [pec_box__W6.4mm_H2.4mm_dx0.2mm__eps4.4_uniform]: block s2: key MISSING (NOT DETERMINED): no records entry
- check 11 [open__W6.4mm_H2.4mm_dx0.1333mm__eps4.4_uniform]: block s2: key MISSING (NOT DETERMINED): no records entry
- check 11 [pec_box__W6.4mm_H2.4mm_dx0.1333mm__eps4.4_uniform]: block s2: key MISSING (NOT DETERMINED): no records entry

## Wording

Every derived quantity below is a PAIRED DIFFERENCE between two raw
numbers, and the raw inputs are listed further down in the RAW BETAS
table so the arithmetic can be checked without re-running anything:

- `dbeta(c, dx) = beta(pec_box) - beta(open)` at the same box/eps/dx, per session;
- `M1 = dbeta(dx=0.2) - dbeta(dx=0.4)`, `M2 = dbeta(dx=0.1333) - dbeta(dx=0.2)`;
- `S(c, dx) = dbeta(s2, dx) - dbeta(s1, dx)`.

No threshold is applied and no number is compared against any reference
value. The description flags are descriptions only; the resolution status of
every row is the literal string `NOT ASSESSED (deferred to TE review)`.

## Level-2 description (no threshold, no verdict)

%d geometry signatures (3 physical boxes + 2 control fills); each row
aggregates the three dx pairing units (dx 0.4 / 0.2 / 0.1333) of one
geometry, i.e. the 15 pairing units of the preregistration.

| arm | box_w_mm | box_h_mm | eps_r | uniform_eps | guard | s1 dbeta(0.4) | s1 dbeta(0.2) | s1 dbeta(0.1333) | s1 M1=dbeta(0.2)-dbeta(0.4) | s1 M2=dbeta(0.1333)-dbeta(0.2) | s1 step signs agree | s1 \|M2\| vs \|M1\| | s2 dbeta(0.4) | s2 dbeta(0.2) | s2 dbeta(0.1333) | s2 M1=dbeta(0.2)-dbeta(0.4) | s2 M2=dbeta(0.1333)-dbeta(0.2) | s2 step signs agree | s2 \|M2\| vs \|M1\| | S(c,0.4) | S(c,0.2) | S(c,0.1333) | description flags | resolution_status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| scopeB_physical | 12.8 | 4.0 | 4.4 |  |  | -13.354412969 | -13.1031364992 | -13.0279319883 | +0.251276469855 | +0.0752045109326 | step signs agree (within session): yes | \|M2\| vs \|M1\|: smaller | -13.354412969 | -13.1031364992 | NOT DETERMINED | +0.251276469855 | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | 0 | 0 | NOT DETERMINED | description flag raised; NOT YET ASSESSABLE pending TE review [incomplete input] | NOT ASSESSED (deferred to TE review) |
| scopeB_physical | 6.4 | 8.8 | 4.4 |  |  | -30.9133895275 | -30.0734243528 | -29.7944143958 | +0.839965174616 | +0.279009957006 | step signs agree (within session): yes | \|M2\| vs \|M1\|: smaller | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | description flag raised; NOT YET ASSESSABLE pending TE review [incomplete input] | NOT ASSESSED (deferred to TE review) |
| scopeB_physical | 9.6 | 8.8 | 4.4 |  |  | -13.3327708447 | -12.9336079965 | -12.8067410551 | +0.399162848226 | +0.126866941315 | step signs agree (within session): yes | \|M2\| vs \|M1\|: smaller | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | description flag raised; NOT YET ASSESSABLE pending TE review [incomplete input] | NOT ASSESSED (deferred to TE review) |
| control | 6.4 | 2.4 | 1.0 | 1.0 | false | -2.48647324952e-10 | 1.09636744128e-09 | 6.57540510929e-09 | +1.34501476623e-09 | +5.47903766801e-09 | step signs agree (within session): yes | \|M2\| vs \|M1\|: larger | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | description flag raised; NOT YET ASSESSABLE pending TE review [incomplete input; growing final step (s1)] | NOT ASSESSED (deferred to TE review) |
| control | 6.4 | 2.4 | 4.4 | 4.4 | false | -3.47881723428e-11 | -5.38591393706e-10 | 1.2676082406e-11 | -5.03803221363e-10 | +5.51267476112e-10 | step signs agree (within session): no | \|M2\| vs \|M1\|: larger | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | description flag raised; NOT YET ASSESSABLE pending TE review [incomplete input; sign change between steps (s1); growing final step (s1)] | NOT ASSESSED (deferred to TE review) |

## Per-unit cells (5 pairing units)

| geometry | dx | s1 dbeta | s1 M1 | s1 M2 | s2 dbeta | s2 M1 | s2 M2 | S | flags | resolution_status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| arm=scopeB_physical W=12.8 H=4.0 eps=4.4 uniform=- guard=- | 0.1333 | -13.0279319883 | +0.251276469855 | +0.0752045109326 | NOT DETERMINED | +0.251276469855 | NOT DETERMINED | NOT DETERMINED | incomplete input | NOT ASSESSED (deferred to TE review) |
| arm=scopeB_physical W=12.8 H=4.0 eps=4.4 uniform=- guard=- | 0.2 | -13.1031364992 | +0.251276469855 | +0.0752045109326 | -13.1031364992 | +0.251276469855 | NOT DETERMINED | 0 | incomplete input | NOT ASSESSED (deferred to TE review) |
| arm=scopeB_physical W=12.8 H=4.0 eps=4.4 uniform=- guard=- | 0.4 | -13.354412969 | +0.251276469855 | +0.0752045109326 | -13.354412969 | +0.251276469855 | NOT DETERMINED | 0 | incomplete input | NOT ASSESSED (deferred to TE review) |
| arm=scopeB_physical W=6.4 H=8.8 eps=4.4 uniform=- guard=- | 0.1333 | -29.7944143958 | +0.839965174616 | +0.279009957006 | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | incomplete input | NOT ASSESSED (deferred to TE review) |
| arm=scopeB_physical W=6.4 H=8.8 eps=4.4 uniform=- guard=- | 0.2 | -30.0734243528 | +0.839965174616 | +0.279009957006 | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | incomplete input | NOT ASSESSED (deferred to TE review) |
| arm=scopeB_physical W=6.4 H=8.8 eps=4.4 uniform=- guard=- | 0.4 | -30.9133895275 | +0.839965174616 | +0.279009957006 | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | incomplete input | NOT ASSESSED (deferred to TE review) |
| arm=scopeB_physical W=9.6 H=8.8 eps=4.4 uniform=- guard=- | 0.1333 | -12.8067410551 | +0.399162848226 | +0.126866941315 | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | incomplete input | NOT ASSESSED (deferred to TE review) |
| arm=scopeB_physical W=9.6 H=8.8 eps=4.4 uniform=- guard=- | 0.2 | -12.9336079965 | +0.399162848226 | +0.126866941315 | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | incomplete input | NOT ASSESSED (deferred to TE review) |
| arm=scopeB_physical W=9.6 H=8.8 eps=4.4 uniform=- guard=- | 0.4 | -13.3327708447 | +0.399162848226 | +0.126866941315 | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | incomplete input | NOT ASSESSED (deferred to TE review) |
| arm=control W=6.4 H=2.4 eps=1.0 uniform=1.0 guard=false | 0.1333 | 6.57540510929e-09 | +1.34501476623e-09 | +5.47903766801e-09 | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | incomplete input; growing final step (s1) | NOT ASSESSED (deferred to TE review) |
| arm=control W=6.4 H=2.4 eps=1.0 uniform=1.0 guard=false | 0.2 | 1.09636744128e-09 | +1.34501476623e-09 | +5.47903766801e-09 | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | incomplete input; growing final step (s1) | NOT ASSESSED (deferred to TE review) |
| arm=control W=6.4 H=2.4 eps=1.0 uniform=1.0 guard=false | 0.4 | -2.48647324952e-10 | +1.34501476623e-09 | +5.47903766801e-09 | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | incomplete input; growing final step (s1) | NOT ASSESSED (deferred to TE review) |
| arm=control W=6.4 H=2.4 eps=4.4 uniform=4.4 guard=false | 0.1333 | 1.2676082406e-11 | -5.03803221363e-10 | +5.51267476112e-10 | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | incomplete input; sign change between steps (s1); growing final step (s1) | NOT ASSESSED (deferred to TE review) |
| arm=control W=6.4 H=2.4 eps=4.4 uniform=4.4 guard=false | 0.2 | -5.38591393706e-10 | -5.03803221363e-10 | +5.51267476112e-10 | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | incomplete input; sign change between steps (s1); growing final step (s1) | NOT ASSESSED (deferred to TE review) |
| arm=control W=6.4 H=2.4 eps=4.4 uniform=4.4 guard=false | 0.4 | -3.47881723428e-11 | -5.03803221363e-10 | +5.51267476112e-10 | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | incomplete input; sign change between steps (s1); growing final step (s1) | NOT ASSESSED (deferred to TE review) |

## RAW BETAS (inputs to the paired differences)

| unit | closure | dx_mm | session | key | beta | eps_eff | residual | n_dof | wall_s | rss_mb_highwater |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| arm=scopeB_physical W=12.8 H=4.0 dx=0.4 eps=4.4 uniform=- guard=- | open | 0.4 | s1 | open__W12.8mm_H4.0mm_dx0.4mm | 241.276270035 | 3.68136084691 | 1.93281082427e-18 | 1283 | 7.21944284439 | 114.125 |
| arm=scopeB_physical W=12.8 H=4.0 dx=0.4 eps=4.4 uniform=- guard=- | open | 0.4 | s2 | open__W12.8mm_H4.0mm_dx0.4mm | 241.276270035 | 3.68136084691 | 1.93281082427e-18 | 1283 | 7.90096282959 | 114.875 |
| arm=scopeB_physical W=12.8 H=4.0 dx=0.4 eps=4.4 uniform=- guard=- | pec_box | 0.4 | s1 | pec_box__W12.8mm_H4.0mm_dx0.4mm | 227.921857066 | 3.28511909021 | 5.45883212177e-18 | 1180 | 6.02991271019 | 114.125 |
| arm=scopeB_physical W=12.8 H=4.0 dx=0.4 eps=4.4 uniform=- guard=- | pec_box | 0.4 | s2 | pec_box__W12.8mm_H4.0mm_dx0.4mm | 227.921857066 | 3.28511909021 | 5.45883212177e-18 | 1180 | 6.92607951164 | 114.875 |
| arm=scopeB_physical W=12.8 H=4.0 dx=0.2 eps=4.4 uniform=- guard=- | open | 0.2 | s1 | open__W12.8mm_H4.0mm_dx0.2mm | 240.619589707 | 3.66134903694 | 8.69604824121e-19 | 5127 | 531.965961456 | 997.66796875 |
| arm=scopeB_physical W=12.8 H=4.0 dx=0.2 eps=4.4 uniform=- guard=- | open | 0.2 | s2 | open__W12.8mm_H4.0mm_dx0.2mm | 240.619589707 | 3.66134903694 | 8.69604824121e-19 | 5127 | 722.12085104 | 999.22265625 |
| arm=scopeB_physical W=12.8 H=4.0 dx=0.2 eps=4.4 uniform=- guard=- | pec_box | 0.2 | s1 | pec_box__W12.8mm_H4.0mm_dx0.2mm | 227.516453207 | 3.27344302247 | 2.88098069143e-18 | 4920 | 436.909846783 | 997.66796875 |
| arm=scopeB_physical W=12.8 H=4.0 dx=0.2 eps=4.4 uniform=- guard=- | pec_box | 0.2 | s2 | pec_box__W12.8mm_H4.0mm_dx0.2mm | 227.516453207 | 3.27344302247 | 2.88098069143e-18 | 4920 | 615.19708252 | 999.22265625 |
| arm=scopeB_physical W=12.8 H=4.0 dx=0.1333 eps=4.4 uniform=- guard=- | open | 0.1333 | s1 | open__W12.8mm_H4.0mm_dx0.1333mm | 240.407930069 | 3.65491050077 | 5.51537888068e-19 | 11531 | 8552.19788742 | 4672.8359375 |
| arm=scopeB_physical W=12.8 H=4.0 dx=0.1333 eps=4.4 uniform=- guard=- | open | 0.1333 | s2 | open__W12.8mm_H4.0mm_dx0.1333mm | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED |
| arm=scopeB_physical W=12.8 H=4.0 dx=0.1333 eps=4.4 uniform=- guard=- | pec_box | 0.1333 | s1 | pec_box__W12.8mm_H4.0mm_dx0.1333mm | 227.379998081 | 3.26951764366 | 1.8775762613e-18 | 11220 | 8412.686625 | 4672.8359375 |
| arm=scopeB_physical W=12.8 H=4.0 dx=0.1333 eps=4.4 uniform=- guard=- | pec_box | 0.1333 | s2 | pec_box__W12.8mm_H4.0mm_dx0.1333mm | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED |
| arm=scopeB_physical W=6.4 H=8.8 dx=0.4 eps=4.4 uniform=- guard=- | open | 0.4 | s1 | open__W6.4mm_H8.8mm_dx0.4mm | 253.199202482 | 4.05418754607 | 2.02846989192e-18 | 1435 | 10.0250520706 | 4672.8359375 |
| arm=scopeB_physical W=6.4 H=8.8 dx=0.4 eps=4.4 uniform=- guard=- | open | 0.4 | s2 | open__W6.4mm_H8.8mm_dx0.4mm | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED |
| arm=scopeB_physical W=6.4 H=8.8 dx=0.4 eps=4.4 uniform=- guard=- | pec_box | 0.4 | s1 | pec_box__W6.4mm_H8.8mm_dx0.4mm | 222.285812954 | 3.12465921816 | 3.50818078634e-17 | 1316 | 8.30884790421 | 4672.8359375 |
| arm=scopeB_physical W=6.4 H=8.8 dx=0.4 eps=4.4 uniform=- guard=- | pec_box | 0.4 | s2 | pec_box__W6.4mm_H8.8mm_dx0.4mm | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED |
| arm=scopeB_physical W=6.4 H=8.8 dx=0.2 eps=4.4 uniform=- guard=- | open | 0.2 | s1 | open__W6.4mm_H8.8mm_dx0.2mm | 252.259644215 | 4.0241552395 | 9.63217994441e-19 | 5687 | 654.117209673 | 4672.8359375 |
| arm=scopeB_physical W=6.4 H=8.8 dx=0.2 eps=4.4 uniform=- guard=- | open | 0.2 | s2 | open__W6.4mm_H8.8mm_dx0.2mm | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED |
| arm=scopeB_physical W=6.4 H=8.8 dx=0.2 eps=4.4 uniform=- guard=- | pec_box | 0.2 | s1 | pec_box__W6.4mm_H8.8mm_dx0.2mm | 222.186219862 | 3.12185989636 | 1.66992078041e-17 | 5448 | 580.884160042 | 4672.8359375 |
| arm=scopeB_physical W=6.4 H=8.8 dx=0.2 eps=4.4 uniform=- guard=- | pec_box | 0.2 | s2 | pec_box__W6.4mm_H8.8mm_dx0.2mm | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED |
| arm=scopeB_physical W=6.4 H=8.8 dx=0.1333 eps=4.4 uniform=- guard=- | open | 0.1333 | s1 | open__W6.4mm_H8.8mm_dx0.1333mm | 251.9500619 | 4.01428411765 | 7.06059795395e-19 | 12755 | 9982.9818449 | 5689.66015625 |
| arm=scopeB_physical W=6.4 H=8.8 dx=0.1333 eps=4.4 uniform=- guard=- | open | 0.1333 | s2 | open__W6.4mm_H8.8mm_dx0.1333mm | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED |
| arm=scopeB_physical W=6.4 H=8.8 dx=0.1333 eps=4.4 uniform=- guard=- | pec_box | 0.1333 | s1 | pec_box__W6.4mm_H8.8mm_dx0.1333mm | 222.155647505 | 3.12100083274 | 1.00224199423e-17 | 12396 | 10052.2081728 | 5689.66015625 |
| arm=scopeB_physical W=6.4 H=8.8 dx=0.1333 eps=4.4 uniform=- guard=- | pec_box | 0.1333 | s2 | pec_box__W6.4mm_H8.8mm_dx0.1333mm | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED |
| arm=scopeB_physical W=9.6 H=8.8 dx=0.4 eps=4.4 uniform=- guard=- | open | 0.4 | s1 | open__W9.6mm_H8.8mm_dx0.4mm | 243.769895259 | 3.75784886822 | 1.82875468495e-18 | 2139 | 53.8683474064 | 5689.66015625 |
| arm=scopeB_physical W=9.6 H=8.8 dx=0.4 eps=4.4 uniform=- guard=- | open | 0.4 | s2 | open__W9.6mm_H8.8mm_dx0.4mm | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED |
| arm=scopeB_physical W=9.6 H=8.8 dx=0.4 eps=4.4 uniform=- guard=- | pec_box | 0.4 | s1 | pec_box__W9.6mm_H8.8mm_dx0.4mm | 230.437124414 | 3.35802606319 | 6.71109326763e-18 | 2004 | 46.6790440083 | 5689.66015625 |
| arm=scopeB_physical W=9.6 H=8.8 dx=0.4 eps=4.4 uniform=- guard=- | pec_box | 0.4 | s2 | pec_box__W9.6mm_H8.8mm_dx0.4mm | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED |
| arm=scopeB_physical W=9.6 H=8.8 dx=0.2 eps=4.4 uniform=- guard=- | open | 0.2 | s1 | open__W9.6mm_H8.8mm_dx0.2mm | 242.998592076 | 3.7341063518 | 6.7362301925e-19 | 8503 | 3423.17774224 | 5689.66015625 |
| arm=scopeB_physical W=9.6 H=8.8 dx=0.2 eps=4.4 uniform=- guard=- | open | 0.2 | s2 | open__W9.6mm_H8.8mm_dx0.2mm | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED |
| arm=scopeB_physical W=9.6 H=8.8 dx=0.2 eps=4.4 uniform=- guard=- | pec_box | 0.2 | s1 | pec_box__W9.6mm_H8.8mm_dx0.2mm | 230.06498408 | 3.34718885203 | 3.1608578182e-18 | 8232 | 4164.58493543 | 5689.66015625 |
| arm=scopeB_physical W=9.6 H=8.8 dx=0.2 eps=4.4 uniform=- guard=- | pec_box | 0.2 | s2 | pec_box__W9.6mm_H8.8mm_dx0.2mm | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED |
| arm=scopeB_physical W=9.6 H=8.8 dx=0.1333 eps=4.4 uniform=- guard=- | open | 0.1333 | s1 | open__W9.6mm_H8.8mm_dx0.1333mm | 242.748590116 | 3.72642685309 | 4.32450993031e-19 | 19091 | 43067.6921642 | 9585.765625 |
| arm=scopeB_physical W=9.6 H=8.8 dx=0.1333 eps=4.4 uniform=- guard=- | open | 0.1333 | s2 | open__W9.6mm_H8.8mm_dx0.1333mm | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED |
| arm=scopeB_physical W=9.6 H=8.8 dx=0.1333 eps=4.4 uniform=- guard=- | pec_box | 0.1333 | s1 | pec_box__W9.6mm_H8.8mm_dx0.1333mm | 229.941849061 | 3.34360685656 | 2.29572112842e-18 | 18684 | 41021.3967037 | 9585.765625 |
| arm=scopeB_physical W=9.6 H=8.8 dx=0.1333 eps=4.4 uniform=- guard=- | pec_box | 0.1333 | s2 | pec_box__W9.6mm_H8.8mm_dx0.1333mm | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED |
| arm=control W=6.4 H=2.4 dx=0.4 eps=1.0 uniform=1.0 guard=false | open | 0.4 | s1 | open__W6.4mm_H2.4mm_dx0.4mm__eps1_uniform | 125.750701317 | 1 | 2.11409890169e-16 | 379 | 0.183370113373 | 9585.765625 |
| arm=control W=6.4 H=2.4 dx=0.4 eps=1.0 uniform=1.0 guard=false | open | 0.4 | s2 | open__W6.4mm_H2.4mm_dx0.4mm__eps1_uniform | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED |
| arm=control W=6.4 H=2.4 dx=0.4 eps=1.0 uniform=1.0 guard=false | pec_box | 0.4 | s1 | pec_box__W6.4mm_H2.4mm_dx0.4mm__eps1_uniform | 125.750701317 | 0.999999999999 | 2.15310207828e-16 | 324 | 0.118630170822 | 9585.765625 |
| arm=control W=6.4 H=2.4 dx=0.4 eps=1.0 uniform=1.0 guard=false | pec_box | 0.4 | s2 | pec_box__W6.4mm_H2.4mm_dx0.4mm__eps1_uniform | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED |
| arm=control W=6.4 H=2.4 dx=0.2 eps=1.0 uniform=1.0 guard=false | open | 0.2 | s1 | open__W6.4mm_H2.4mm_dx0.2mm__eps1_uniform | 125.750701318 | 1.00000000001 | 1.87338246321e-16 | 1527 | 14.8964028358 | 9585.765625 |
| arm=control W=6.4 H=2.4 dx=0.2 eps=1.0 uniform=1.0 guard=false | open | 0.2 | s2 | open__W6.4mm_H2.4mm_dx0.2mm__eps1_uniform | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED |
| arm=control W=6.4 H=2.4 dx=0.2 eps=1.0 uniform=1.0 guard=false | pec_box | 0.2 | s1 | pec_box__W6.4mm_H2.4mm_dx0.2mm__eps1_uniform | 125.750701319 | 1.00000000002 | 2.1778401452e-16 | 1416 | 12.6312179565 | 9585.765625 |
| arm=control W=6.4 H=2.4 dx=0.2 eps=1.0 uniform=1.0 guard=false | pec_box | 0.2 | s2 | pec_box__W6.4mm_H2.4mm_dx0.2mm__eps1_uniform | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED |
| arm=control W=6.4 H=2.4 dx=0.1333 eps=1.0 uniform=1.0 guard=false | open | 0.1333 | s1 | open__W6.4mm_H2.4mm_dx0.1333mm__eps1_uniform | 125.750701312 | 0.999999999917 | 1.9592490187e-16 | 3443 | 190.453752279 | 9585.765625 |
| arm=control W=6.4 H=2.4 dx=0.1333 eps=1.0 uniform=1.0 guard=false | open | 0.1333 | s2 | open__W6.4mm_H2.4mm_dx0.1333mm__eps1_uniform | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED |
| arm=control W=6.4 H=2.4 dx=0.1333 eps=1.0 uniform=1.0 guard=false | pec_box | 0.1333 | s1 | pec_box__W6.4mm_H2.4mm_dx0.1333mm__eps1_uniform | 125.750701318 | 1.00000000002 | 2.17790159231e-16 | 3276 | 204.732802153 | 9585.765625 |
| arm=control W=6.4 H=2.4 dx=0.1333 eps=1.0 uniform=1.0 guard=false | pec_box | 0.1333 | s2 | pec_box__W6.4mm_H2.4mm_dx0.1333mm__eps1_uniform | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED |
| arm=control W=6.4 H=2.4 dx=0.4 eps=4.4 uniform=4.4 guard=false | open | 0.4 | s1 | open__W6.4mm_H2.4mm_dx0.4mm__eps4.4_uniform | 263.77689641 | 4.4 | 1.94799871005e-16 | 379 | 0.168888807297 | 9585.765625 |
| arm=control W=6.4 H=2.4 dx=0.4 eps=4.4 uniform=4.4 guard=false | open | 0.4 | s2 | open__W6.4mm_H2.4mm_dx0.4mm__eps4.4_uniform | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED |
| arm=control W=6.4 H=2.4 dx=0.4 eps=4.4 uniform=4.4 guard=false | pec_box | 0.4 | s1 | pec_box__W6.4mm_H2.4mm_dx0.4mm__eps4.4_uniform | 263.77689641 | 4.4 | 2.0892992624e-16 | 324 | 0.128681182861 | 9585.765625 |
| arm=control W=6.4 H=2.4 dx=0.4 eps=4.4 uniform=4.4 guard=false | pec_box | 0.4 | s2 | pec_box__W6.4mm_H2.4mm_dx0.4mm__eps4.4_uniform | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED |
| arm=control W=6.4 H=2.4 dx=0.2 eps=4.4 uniform=4.4 guard=false | open | 0.2 | s1 | open__W6.4mm_H2.4mm_dx0.2mm__eps4.4_uniform | 263.77689641 | 4.4 | 1.96685685776e-16 | 1527 | 14.6461570263 | 9585.765625 |
| arm=control W=6.4 H=2.4 dx=0.2 eps=4.4 uniform=4.4 guard=false | open | 0.2 | s2 | open__W6.4mm_H2.4mm_dx0.2mm__eps4.4_uniform | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED |
| arm=control W=6.4 H=2.4 dx=0.2 eps=4.4 uniform=4.4 guard=false | pec_box | 0.2 | s1 | pec_box__W6.4mm_H2.4mm_dx0.2mm__eps4.4_uniform | 263.776896409 | 4.39999999998 | 2.16014961456e-16 | 1416 | 12.5893249512 | 9585.765625 |
| arm=control W=6.4 H=2.4 dx=0.2 eps=4.4 uniform=4.4 guard=false | pec_box | 0.2 | s2 | pec_box__W6.4mm_H2.4mm_dx0.2mm__eps4.4_uniform | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED |
| arm=control W=6.4 H=2.4 dx=0.1333 eps=4.4 uniform=4.4 guard=false | open | 0.1333 | s1 | open__W6.4mm_H2.4mm_dx0.1333mm__eps4.4_uniform | 263.776896411 | 4.40000000005 | 1.95301353703e-16 | 3443 | 165.643883228 | 9585.765625 |
| arm=control W=6.4 H=2.4 dx=0.1333 eps=4.4 uniform=4.4 guard=false | open | 0.1333 | s2 | open__W6.4mm_H2.4mm_dx0.1333mm__eps4.4_uniform | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED |
| arm=control W=6.4 H=2.4 dx=0.1333 eps=4.4 uniform=4.4 guard=false | pec_box | 0.1333 | s1 | pec_box__W6.4mm_H2.4mm_dx0.1333mm__eps4.4_uniform | 263.776896411 | 4.40000000005 | 2.14984255548e-16 | 3276 | 153.82486558 | 9585.765625 |
| arm=control W=6.4 H=2.4 dx=0.1333 eps=4.4 uniform=4.4 guard=false | pec_box | 0.1333 | s2 | pec_box__W6.4mm_H2.4mm_dx0.1333mm__eps4.4_uniform | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED | NOT DETERMINED |
