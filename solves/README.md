# `solves/` — the solve ledger

Every simulation run in this repository is supposed to leave one manifest here.
A manifest is a JSON file that says what question the run was asking, what code
and libraries ran, what configuration was in force, which files came out, how
long it took and whether it passed the gate that was declared before it started.
The point is simple: six months from now, a number in the report should lead back
to a record of the run that produced it, without anyone having to guess.

The ledger has one job. It records what the run actually was, so that nobody has
to reconstruct it from log timestamps afterwards. The reconstruction attempt on
the existing solves is documented in `docs/design/solve_provenance.md` §1, and it
fails: the code state of every one of those runs is unrecoverable.

## Where things live

| Path | What it is |
|---|---|
| `solves/LEDGER.jsonl` | Append-only index. One line per state change. Never rewritten. |
| `solves/<solve_id>/MANIFEST.json` | The manifest for one solve. |
| `solves/legacy/<family>__<run>.json` | Reconstructed history. `trust` is `reconstructed`, never `recorded`. |

Simulation dumps are **not** here. They stay in the gitignored `temp/sheet-large/`
and are referenced by path, size and sha256. If a dump is deleted, the manifest
still says what was lost and what it cost; the bytes do not come back.

### Where solves must be recorded

On the host that runs the solver, from the checkout it runs in, by the recorder,
before the process starts. Three of the required fields — `code.git_head`,
`code.git_branch`, `code.dirty` — can only be read from a git working tree, so a
manifest recorded where git cannot answer (a container, a sandbox, an exported
copy of the tree) stores them as `null`. The question, the configuration and the
outputs are still on the record; the code state is not, and
`python -m tools.solves verify` reports it as `NO_GIT_STATE`. The remedy is a
re-run recorded on the host — the file is not edited afterwards. `retro` (§5 of
the design) covers history already in this position, and labels its output
`reconstructed`.

## The one rule

**Declare the intent before you run.** A manifest whose `intent.question` is empty
is refused by the recorder, and the gate in `intent.pre_declared_gate` is written
before the measurement exists. If the gate turns out to be wrong it is not
edited: the change goes into `amended_gate` with a reason and the original stays
on the record. A gate that can be adjusted after the number is known is not a
gate.

Two more that matter in practice. Every output is hashed at write time, so
`verify` can tell you later whether the file on disk is the file the run wrote.
And a dirty worktree is fine — this repository runs dirty constantly — but it
must be fingerprinted, because a commit hash alone does not identify the code that
ran. `code.dirty_fingerprint` is that fingerprint.

## Citing a solve

Cite `solve_id#field`, for example `20261127T002856Z-eigen2d-a4_s16#nz`. Do not
cite `file:line` into a tree: line numbers in a dirty worktree address code that
no longer exists, which is how the citations in
`temp/sheet-large/gamma_audit_report.txt:61-73` came to resolve to nothing. A
`file:line` locator is acceptable as a secondary pointer only when the manifest
records `code.dirty == false`.

## Counting

A solve is one execution of a solver entrypoint that produces a result. A `tee`
copy, a second filename with an identical md5, or a re-print of an existing log is
not a solve. Where two outputs are byte-identical, the second is recorded in
`duplicates[]` and is not counted.

## Status

The schema is specified in `docs/design/solve_provenance.md` and implemented in
`solvefs/` — recorder, manifest validation, output and module verification, and
`retro` — with tests in `tests/test_solvefs.py` and `tests/test_retro.py`.
`python -m tools.solves list`, `show`, `retro` and `verify` read and write it.
Nothing here appears by itself, though: a solve is in the ledger because someone
recorded it, so a manifest added by hand is still a hand-written claim.

`retro` (§5 of the design) is implemented and has been run. It reconstructed
**83** records from the historical log tree into `solves/legacy/`: box3d 6,
eigen2d 27, openEMS 33, sheet-fdtd 17. Every one carries
`trust: "reconstructed"` — the `trust` column of the table `retro` writes says so
— and none is ever promoted to `recorded`; their code state is unrecoverable by
construction, which is why `verify` reports them as warnings and not as errors.
The coverage table for those records, including what each log could not supply
and which duplicate groups were collapsed, is `solves/legacy/INDEX.md`.

`solves/LEDGER.jsonl` is empty by design: no solve has yet been recorded on this
host, so there is nothing to list. It is append-only and the recorder writes its
first line on the first recorded solve; a reconstruction never touches it.
