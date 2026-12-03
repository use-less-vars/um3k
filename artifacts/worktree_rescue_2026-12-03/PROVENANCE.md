---
status: current
layer: root
pinned_commit: d12c6f434880db3c0b50e9c40997dc41619a25c3
pinned_at: 2026-12-03
byte_budget: 8192
last_verified: 2026-12-03
reads_when: when you need to know what was in .worktrees/ before it was deleted on 2026-12-03, or why these 16 files exist under artifacts/
supersedes: null
superseded_by: null
---

# Worktree rescue, 2026-12-03

On 2026-12-03 the two stale git worktrees under `.worktrees/` were deleted
from the workspace to reclaim disk.  Before deletion the trees were
compared file-by-file against the main checkout and the 16 files below were
the ONLY content that existed nowhere else.  They were copied here, then
`.worktrees/` was removed.

## What was deleted

| worktree | files | bytes |
|---|---:|---:|
| `1368cbdb-dd46-4178-931d-8592d9441437` | 887 | 68,718,716 |
| `77f4224b-1876-44ea-bf38-3e08244a496f` | 917 | 69,215,565 |
| **total** | **1,804** | **137,934,281 (131.5 MiB)** |

Both trees were worktrees of the same repository (branch
`sparams/one-port-contract`); each contained a `.git` *file* pointing at the
main repository, not a directory.  Those two `.git` pointer files were
deliberately NOT copied: they are machine-local breadcrumbs to a git dir
that no longer has anything to point at, and they carry no content.

## How uniqueness was decided

For every file in either worktree, its path relative to that worktree root
was looked up in the main checkout at `/workspace`.  A file counted as
unique only when that relative path did not exist in the main tree.  Every
one of the 16 survivors was then also hashed and compared against the
sha256 of all 16,361 files of the main tree (excluding `.worktrees/` and
this rescue directory): **0 of 16 are byte-identical to anything in the
main tree**, so nothing here is a redundant copy.

## Rescued files

Layout below this directory is `<worktree-uuid>/<worktree-relative path>`,
so a file's original location is recoverable exactly.  Byte counts and
sha256 values are of the copies as they sit here; each was verified equal
to the sha256 of the source file before the source was deleted.

| worktree | relative path | bytes | sha256 |
|---|---|---:|---|
| `77f4224b` | `epsr1_check.py` | 5591 | `7f52451a8c989b484e68970659ae66b081df636d0dc400d7baf493ea2d3702ec` |
| `77f4224b` | `logs/__pycache__/portsolve2.cpython-312.pyc` | 44279 | `ebb39c283dd39c99a64397c881891d66079bf3e50a196a0875f132e3b948dccf` |
| `77f4224b` | `temp/sheet-large/host_runs/fit_clearance_probe.py` | 24529 | `aaeddda2466864c351958b64bbc717bcbf6acf0d317679527045211fde432522` |
| `77f4224b` | `temp/sheet-large/host_runs/logs/laplace_caseA.json` | 3056 | `ca679aa587bc8c169cb909389befbfbf7a078b2b2b13adb5836b0b26a0e7c799` |
| `77f4224b` | `temp/sheet-large/host_runs/logs/laplace_caseA.txt` | 1387 | `4f76e0d26875b78e372f0dd939118d12f0fa7481f61c1c708ab9db3b70a50f0a` |
| `77f4224b` | `temp/sheet-large/host_runs/logs/laplace_caseB.json` | 3058 | `ff1a9be6e16db5056486458daafa7ecf012bcc08ed1d5e09696b99c25907a04b` |
| `77f4224b` | `temp/sheet-large/host_runs/logs/laplace_caseB.txt` | 1393 | `2bc0025bbef45fb0e4536dbec7a009d9fdbdf6897ccf1fae0982b6700947eb2c` |
| `77f4224b` | `temp/sheet-large/host_runs/logs/laplace_caseC.json` | 3034 | `7b86404e0eb0a4a847a6b1322aa50882c83829a958e273059683128467377b67` |
| `77f4224b` | `temp/sheet-large/host_runs/logs/laplace_caseC.txt` | 1389 | `d2e20e1a7767a66ebde161561ce3a413edb3c75ea317bea442d83e614d441732` |
| `77f4224b` | `temp/sheet-large/host_runs/logs/matched_laplace.log` | 2394 | `116ae96e72b6200758eca40592aff734d1b7ab8b6b5014e95397a6dba7e3ef78` |
| `77f4224b` | `temp/sheet-large/host_runs/logs/r_3H_open.log` | 898 | `ef917db310f1cced53792200591fa037238b851b701846ffcc5bd02f907b3357` |
| `77f4224b` | `temp/sheet-large/host_runs/logs/r_3H_pec_box.log` | 901 | `4de81042c53799f45b87f117029ff2947cc743c31e4f84df67fead9ba02cb5a5` |
| `77f4224b` | `temp/sheet-large/host_runs/logs/r_4.5H_open.log` | 902 | `f1e0b650b2379cef289761e8c66174e0d5f8c20ec5d3bb75878054ff5abcbf18` |
| `77f4224b` | `temp/sheet-large/host_runs/logs/r_4.5H_pec_box.json` | 2248 | `e34cd743bebf2672709ef49474df288724f27ea5810270a2906e1b1a4ea6ae27` |
| `77f4224b` | `temp/sheet-large/host_runs/logs/r_4.5H_pec_box.log` | 1889 | `c58686924e7ec73aa2c390c953a497fc5440ff5e7cb8c55b2cc45f0fa7d47d08` |
| `77f4224b` | `temp/sheet-large/host_runs/progress.py` | 3968 | `3044ce19f0a13f83ae7a4b6a3770926eb4c0560efc73be678b2de567b627d69d` |

Total rescued: 16 files, 100,916 bytes.

`logs/__pycache__/portsolve2.cpython-312.pyc` is a compiled-bytecode cache
file.  It is kept anyway: it is not reproducible from sources that are no
longer present, and it was the only copy.

## Verification after deletion

`python -m pytest tests/test_kb_integrity.py -o addopts='' -q` was re-run
with `.worktrees/` gone.  A12 citation resolution no longer reports the
ambiguity that the duplicate trees caused; the remaining A12 backlog is
pre-existing and was not modified by this cleanup.

