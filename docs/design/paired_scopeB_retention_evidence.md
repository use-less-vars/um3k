# Paired two-session Scope B — manifest and retention evidence

- Date: 2026-12-15
- Branch: `ui/revive`
- Purpose: evidence for TE ruling 2026-12-15 condition A (raw-record retention)
  and condition C (control manifest fields) on the Scope B paired two-session
  preregistration (`docs/design/preregistration_paired_two_session_scopeB_2026_12_15.md`).

---

## 1. Control manifest fields (condition C)

`docs/design/preregistration_paired_two_session_scopeB_2026_12_15.configs.csv`
gains two columns inserted immediately after `eps_r`. The header is now:

```
arm,key,closure,box_w_mm,box_h_mm,dx_mm,eps_r,uniform_eps,guard,strip_w_mm,sub_h_mm,f_ghz,spec_hash,predicted_n_dof,predicted_gb,predicted_wall_s,existing_record_status
```

The file still holds exactly 30 data rows (18 `scopeB_physical`, 12 `control`),
in the same order. Every pre-existing value is byte-identical: deleting the two
new columns and re-serialising the CSV reproduces the previous file byte for
byte.

Deterministic mapping from a manifest row to the case spec:

- `arm == 'scopeB_physical'` (18 rows) — `uniform_eps` and `guard` are empty.
  The spec is `make_spec(closure, box_w_mm, box_h_mm, dx_mm)` with **neither key
  added** (the same spec `build_case_specs()` produces for a physical case).
- `arm == 'control'` (12 rows) — `uniform_eps` repeats the row's `eps_r` value
  (`1.0` for the eps1 rows, `4.4` for the eps4.4 rows) and `guard` is `false`.
  The spec is `make_spec(closure, box_w_mm, box_h_mm, dx_mm)` followed by
  `spec['eps_r'] = float(uniform_eps)`, `spec['uniform_eps'] = float(uniform_eps)`,
  `spec['guard'] = False`.

Verification (throwaway script, `.agent_tmp/scopeB_manifest_verify.py`, not
committed; imports `tools/host/mode_convergence/run_mode_convergence.py` as `R`
and rebuilds all 30 specs from the manifest row alone):

```
30/30 rows verified: key, spec_hash, n_dof, predicted_gb, predicted_wall_s all reproduce from the manifest mapping
```

Assertions applied per row: `R.case_key(spec) == row['key']`;
`R.spec_hash(spec) == row['spec_hash']`; `int(p['n_dof_est']) ==
int(row['predicted_n_dof'])`; `p['ram_gb']` and `p['wall_s_est']` equal
`predicted_gb` / `predicted_wall_s` to within 1e-6 absolute or relative. Zero
mismatches. No CSV value was edited to make a check pass: the control
`spec_hash` values were already computed over the spec that carries both
`uniform_eps` and `guard`, and they reproduce as written.

## 2. Retention exception in `.gitignore` (condition A)

`.gitignore` line 52 (`tools/host/*/out/`) ignores every host tool's output
tree. Nothing has to change for that to keep holding for every other tool. For
`mode_convergence` only, a narrow exception is appended at the end of the file,
after the blanket rule and after the existing `tools/host/c9/out/` precedent
block:

```
!tools/host/mode_convergence/out/
tools/host/mode_convergence/out/*
!tools/host/mode_convergence/out/paired/
tools/host/mode_convergence/out/paired/*
!tools/host/mode_convergence/out/paired/pairedB/
tools/host/mode_convergence/out/paired/pairedB/*
!tools/host/mode_convergence/out/paired/pairedB/s1/
!tools/host/mode_convergence/out/paired/pairedB/s2/
```

git evaluates ignore rules top to bottom and the **last matching rule wins**, so
each `!` line above cancels the immediately preceding `*` line for that one
directory only. The parents are re-included for a mechanical reason: git cannot
re-include a path whose parent directory is excluded, so `out/` has to be
re-included before `out/paired/` can be, and `out/paired/` before
`out/paired/pairedB/` can be. Each re-inclusion is immediately followed by its
own `*` re-emptying rule, so the net effect is exactly two directories
(`.../pairedB/s1/` and `.../pairedB/s2/`) and nothing else: `out/cases/`,
`out/repeat/`, `out/table.csv`, `out/paired/pairedC/` and
`out/paired/pairedB/s3/` all stay ignored.

## 3. `git check-ignore -v` demonstration

**Blocker — recorded rather than fabricated.** The execution container used for
this work has no git binary at all, and the host shell is not available to this
sub-agent (`host_bash` grant is `banned`). What was actually run:

```
$ command -v git ; echo "git_rc=$?"
git_rc=127
$ /bin/sh: 1: git: not found
$ find / -name "git" -type f        # (over every mounted filesystem)
(no results)
```

So `git check-ignore -v` could not be executed for any of the 15 probe paths
below, and no exit status or rule output is claimed for them. The only git
command that could be run at all was the read-only status query in section 4,
via a separate containerized git backend. The rows below must therefore be read
as **unverified by git**; the "expected" column is what the rule order in
section 2 requires, i.e. what the TE's reviewer should confirm on a host with a
real git checkout.

| path | expected | exit status | `git check-ignore -v` output |
|---|---|---|---|
| `tools/host/mode_convergence/out/paired/pairedB/s1/meta.json` | not ignored | not run — git unavailable | — |
| `tools/host/mode_convergence/out/paired/pairedB/s1/cases/open__W6.4mm_H8.8mm_dx0.4mm.json` | not ignored | not run — git unavailable | — |
| `tools/host/mode_convergence/out/paired/pairedB/s1/cases/open__W6.4mm_H2.4mm_dx0.4mm__eps1_uniform.json` | not ignored | not run — git unavailable | — |
| `tools/host/mode_convergence/out/paired/pairedB/s2/meta.json` | not ignored | not run — git unavailable | — |
| `tools/host/mode_convergence/out/paired/pairedB/s2/cases/pec_box__W9.6mm_H8.8mm_dx0.1333mm.json` | not ignored | not run — git unavailable | — |
| `tools/host/mode_convergence/out/paired/pairedB/s1/attempts/open__W9.6mm_H8.8mm_dx0.1333mm.attempt1.json` | not ignored | not run — git unavailable | — |
| `tools/host/mode_convergence/out/paired/pairedB/s1/cases/analysis_table.md` | not ignored | not run — git unavailable | — |
| `tools/host/mode_convergence/out/cases/open__W6.4mm_H8.8mm_dx0.4mm.json` | ignored | not run — git unavailable | — |
| `tools/host/mode_convergence/out/repeat/2026_12_14/meta.json` | ignored | not run — git unavailable | — |
| `tools/host/mode_convergence/out/table.csv` | ignored | not run — git unavailable | — |
| `tools/host/mode_convergence/out/paired/pairedC/s1/meta.json` | ignored | not run — git unavailable | — |
| `tools/host/mode_convergence/out/paired/pairedB/s3/meta.json` | ignored | not run — git unavailable | — |
| `tools/host/c1-audit/out/foo.json` | ignored | not run — git unavailable | — |
| `tools/host/c9/out/something_else.json` | ignored | not run — git unavailable | — |
| `tools/host/c9/out/MANIFEST.json` | not ignored (c9 precedent) | not run — git unavailable | — |

## 4. Working-tree status after the change

`git status --porcelain` (read-only, via the containerized git backend that
*does* have a git binary), verbatim:

```
 M .gitignore
 M docs/design/preregistration_paired_two_session_scopeB_2026_12_15.configs.csv
?? .agent_tmp/
```

(plus this new evidence file once it is written.) No
`tools/host/mode_convergence/out/...` path appears as untracked, which is the
intended state: the only paths the exception lets through are the two
`pairedB/s1/` and `pairedB/s2/` session directories, and nothing has been
written there yet. The change set is the two edited tracked files, this evidence
file, and the pre-existing `.agent_tmp/` scratch directory.

## 5. Designated retention location (condition A)

The raw records of the paired two-session run are designated to live in exactly
two directories, and nowhere else:

- `tools/host/mode_convergence/out/paired/pairedB/s1/`
- `tools/host/mode_convergence/out/paired/pairedB/s2/`

Each holds `meta.json`, `cases/<key>.json` (one per executed manifest row) and
`attempts/<key>.attempt<n>.json`. These are the files the `.gitignore`
exception in section 2 admits to the index. Any other path under
`tools/host/mode_convergence/out/` remains ignored and out of the index.
