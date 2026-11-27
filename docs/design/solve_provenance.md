# Solve filing system — provenance ledger (`solve-manifest/1`)

Status: **specification and implementation record**. This document defines the
filing system, and it describes what now exists in the tree: `solvefs/` implements
the schema, the recorder, output/module verification and retro; `tests/test_solvefs.py`
and `tests/test_retro.py` hold the 31 tests; `python -m tools.solves list|show|verify|retro`
operates on it. The first use of retro reconstructed 74 legacy records from the
historical log tree, filed under `solves/legacy/` with `trust: "reconstructed"`.

Scope: every solve produced by the four simulation families that write under
`temp/sheet-large/` — `eigen2d`, `sheet-fdtd`, `openems`, `box3d` — plus
`bench` cases. One solve produces exactly one manifest. The manifest is the
record of record; the log and the dump are evidence attached to it.

---

## 1. Problem

We have roughly sixty simulation solves behind the modal-extraction report
(`docs/report/modal_extraction_full_report.md`) and not one of them records the
code state it ran from. The runs record what the operator typed and what the
solver printed; they do not record which source produced the binary behaviour,
which Python and numpy were linked, or whether the worktree was clean. The
external audit of `temp/sheet-large/` measured the gap across all four families.
Percentage = runs in which the field is present *and* unambiguous:

| field | sheet FDTD n=20 | 2D eigen n=15 | openEMS n=27 | 3D box n=6 |
|---|---|---|---|---|
| commit / tree state | 0 % | 0 % | 0 % | 0 % |
| intent + pre-declared gate | 0 % | 100 % | 4 % | 100 % |
| full input config | 100 % | 100 % | 4 % | 100 % |
| software + env version | 0 % | 0 % | 100 % | 0 % |
| artefacts produced | 100 % | 93 % | 0 % | 100 % |
| wall time | 100 % | 93 % | 85 % | 100 % |
| verdict | 100 % | 93 % | 0 % | 100 % |

Wall time is the one field that is broadly present, and it is the field that
matters least on its own: a wall clock is not a reproducible configuration.
Commit state is present in none.

### 1.1 Only openEMS records a version, and it is its own vendored one

Every openEMS engine log carries the engine's own banner — `openEMS 64bit --
version 5fecbb5` and `CSXCAD -- Version 626b99f` — in 27 of 27 engine runs
(`temp/sheet-large/host_runs/openems_out*/run_stdout.log`). No family records
the Python, numpy or git state, and the sheet FDTD, eigen and box recordings
carry no version string of any kind. A three-year-old vendor hash is a
last-resort anchor, not a substitute for the interpreter and library identities
that actually determine a floating-point result.

### 1.2 The mtime-to-commit reconstruction is not trustworthy

The obvious recovery — ask git which commit was current when a file was written,
via `git log --before=<mtime> -1` — names code that did not run. The runs
contain fields that exist only as uncommitted hunks. `temp/sheet-large/host_runs/ms44_long.log:2510`
carries a record repr with `modal_forward_port=(-9193.0846-26012.0488j)`,
`modal_backward_port`, `modal_ae_over_ah_port=(2.3065+0.6509j)` and
`s21_modal=(nan+nanj)`. Those fields are additions in the uncommitted diffs of
`emfit/studies.py` and `emfit/modal.py` (`modal_forward_backward` at
approximately line 470, plus `_modal_ratio` and `modal_plane_pair` at
approximately line 510). No commit in the 2026-11-23..2026-11-27 window can
emit those records, because no commit in that window contains the code that
produced them. A reconstructed commit therefore asserts a falsehood about the
run: it is worse than recording nothing, because it looks like provenance.

### 1.3 Citations point into a dirty worktree

`temp/sheet-large/gamma_audit_report.txt:61-73` cites `emfit/modal.py:374-467`,
`:470-491` and `:510-544`. Those are worktree line numbers of uncommitted
hunks. They resolve to nothing in any commit; the same numbers in HEAD address
different code. A citation that resolves only in a tree that no longer exists is
not a citation.

### 1.4 Counting is ambiguous

At least three eigen solves exist under three filenames each, with byte-identical
md5: the `d2_*`, `d2m2_*` and `eigen2d_dense2_*.txt` copies of the same stream
(md5 `320e1e7d`, `7c9b59a3`, `b68db344`). Separately,
`temp/sheet-large/host_runs/ms44_long.log` ends in a `TypeError` traceback after
writing its 188 MB dump, so that solve has a dump, a cost and no success line,
and its wall time is in no sum. "How many solves" currently has three defensible
answers depending on whether you count files, logs or results.

---

## 2. Design principles

Each principle is written so that a check can fail. A principle that cannot fail
is not a requirement.

**R1 — No run without a declared intent.**
The recorder refuses to create a manifest whose `intent.question` is empty or
whitespace. Creation happens before the solver is exec'd, so a run that never
finished still carries the question it was asking.

**R2 — The gate is declared before the run and stored.**
`intent.pre_declared_gate` is written at creation and is immutable — never
overwritten, not once — so a reader can always see what was declared before the
measurement existed. `intent.gate_declared_utc` records when that was. A gate
that changes afterwards is not an edit: each new gate is appended to
`amended_gate` as `{"gate": ..., "reason": ..., "declared_utc": ...}`, in call
order, so the whole amendment history survives and a single amendment is a
one-element list. `amend_gate` refuses once the manifest is finalised (`status`
is no longer `running`): a gate changed after the run is a retcon, not an
amendment. `verify` rejects a manifest whose `pre_declared_gate` was replaced in
place, or whose amendment carries no `reason`.

**R3 — A dirty tree is allowed but must be fingerprinted.**
Commit hash alone is insufficient by construction (§1.2). The manifest therefore
also carries `code.dirty_fingerprint`: the sha256 of a deterministic byte stream —
`git diff` followed by `git diff --cached`, each newline-terminated, then one
`<sha256>  <path>\n` line per imported module in sorted path order. Two runs with
the same `git_head` and the same `dirty_fingerprint` ran the same code; two runs
with the same `git_head` and different fingerprints did not.

**R4 — Every output is hashed at write time.**
Each entry in `outputs[]` carries `sha256` and `bytes` as measured by the recorder
when the solver returned, not by a later sweep. `verify` re-hashes and reports
drift, added files and missing files as three separate classes of finding.

**R5 — Citations name `solve_id#field`, never `file:line`.**
`file:line` is permitted only as a secondary locator, and only when the manifest
records `code.dirty == false`; against a dirty tree the line number is a pointer
into unknown code. This is the rule the current citations in §1.3 break.

**R6 — The ledger is append-only.**
A manifest with `status` of `finished`, `failed` or `abandoned` is never edited.
A correction is a new manifest whose `supersedes[]` names the old one, and the
old one's `superseded_by[]` is written in the same append-only transaction. The
ledger file `solves/LEDGER.jsonl` never has a line rewritten.

**R7 — Byte-identical outputs are duplicates of one solve, not separate solves.**
A solve whose primary output is byte-identical to a registered output is appended
to that solve's `duplicates[]` with its own path and md5, and is not counted.

**R8 — Unrecoverable legacy fields are recorded as absent.**
The value is `null`, the reason is a string, and there is no default, no
interpolation and no back-fill from a neighbouring run. A guessed field is
indistinguishable from a measured one once it is in the file, which is the defect
this whole document exists to remove.

---

## 3. The manifest schema, `solve-manifest/1`

Serialised as JSON, one object per file, UTF-8, keys in the order below. All
paths are repo-relative; all timestamps are UTC ISO 8601 with a `Z` suffix; all
hashes are lowercase hex sha256 with no prefix except where stated.

```json
{
  "schema": "solve-manifest/1",
  "solve_id": "20261127T002856Z-eigen2d-a4_s16",
  "status": "finished",
  "created_utc": "2026-11-27T00:28:56Z",
  "finished_utc": "2026-11-27T00:40:58Z",
  "wall_s": 722.0,
  "host": {
    "hostname": "build-01",
    "user": "operator",
    "python": "3.11.9",
    "numpy": "1.26.4",
    "scipy": "1.13.1",
    "blas_threads": 1,
    "nproc": 12
  },
  "intent": {
    "question": "does the a4_s6 stage hold nz=20 at n_free=4616",
    "family": "eigen2d",
    "pre_declared_gate": {"metric": "nz", "target": 20, "tol": 0, "kind": "exact"},
    "gate_declared_utc": "2026-11-27T00:28:56Z",
    "on_pass": "accept the stage and extend the ladder",
    "on_fail": "raise dy_mult and re-run the same stage"
  },
  "code": {
    "git_head": "790ce32f1a4c9d2e5b8a7c6d5e4f3a2b1c0d9e8f",
    "git_branch": "main",
    "dirty": true,
    "dirty_fingerprint": "9f2c1e...c4a7",
    "dirty_files": ["emfit/modal.py", "emfit/studies.py", "tests/test_studies.py"],
    "entrypoint": "temp/sheet-large/host_runs/eigen2d_dense2.py",
    "argv": ["60", "4", "16", "230", "400", "1"],
    "imported_module_sha256": {
      "emfit/modal.py": "3b1f...9a02",
      "emfit/studies.py": "77d0...41ce"
    }
  },
  "config": {"ny": 60, "n_air": 4, "n_sub": 16, "beta": 230, "dy_mult": 1},
  "outputs": [
    {
      "path": "temp/sheet-large/host_runs/dump_A_modal_w2400_a1350.npz",
      "bytes": 4718592,
      "sha256": "c0ffee...1234"
    }
  ],
  "verdict": {"passed": true, "measured": {"nz": 20}, "note": ""},
  "supersedes": [],
  "superseded_by": [],
  "duplicates": [],
  "amended_gate": null
}
```

| field | required | meaning |
|---|---|---|
| `schema` | yes | Literal `solve-manifest/1`. Readers reject anything else. |
| `solve_id` | yes | `<UTC compact>Z-<family>-<label>`, e.g. `20261127T002856Z-eigen2d-a4_s16`. Hyphens, not underscores (§4). Immutable once created. |
| `status` | yes | One of `running`, `finished`, `failed`, `abandoned`. `running` is legal only while the process lives. |
| `created_utc` | yes | Written before the solver is exec'd (R1). |
| `finished_utc` | yes | `null` while `running`; set exactly once on exit. |
| `wall_s` | yes | Monotonic process wall time. `null` if the process was killed without a handler. |
| `host.hostname`, `host.user` | yes | Who and where. |
| `host.python`, `host.numpy`, `host.scipy` | yes | Library identities that determine float behaviour. |
| `host.blas_threads`, `host.nproc` | yes | Thread policy actually in force, not the policy intended. |
| `intent.question` | yes | Non-empty or creation fails (R1). |
| `intent.family` | yes | One of `eigen2d`, `sheet-fdtd`, `openems`, `box3d`, `bench`. |
| `intent.pre_declared_gate` | yes | `{metric, target, tol, kind}`; `kind` one of `exact`, `at_most`, `at_least`, `interval`. Immutable — never overwritten, not even by an amendment (R2). |
| `intent.gate_declared_utc` | optional | When `pre_declared_gate` was written. Present in newly recorded manifests; absent from manifests recorded before the field existed, so absence is tolerated (R2). |
| `intent.on_pass`, `intent.on_fail` | yes | The decision, written before the measurement exists. |
| `code.git_head` | yes | Full 40-character hash. Spelled out even when short elsewhere. |
| `code.git_branch` | yes | Branch name, or `DETACHED`. |
| `code.dirty` | yes | Boolean, from `git status --porcelain` at creation. |
| `code.dirty_fingerprint` | yes | Defined exactly in R3. `null` only when `dirty` is false. |
| `code.dirty_files` | yes | The porcelain list, verbatim and sorted. |
| `code.entrypoint` | yes | File actually invoked, as under `-c`/`-m` this differs from `argv[0]`. |
| `code.argv` | yes | The arguments actually used, as strings, without the interpreter. |
| `code.imported_module_sha256` | yes | Map of in-repo module path to hash, for every module the solver imports. |
| `config` | yes | The full solver configuration as a flat map. `{}` is a legal but audited value. |
| `outputs[]` | yes | May be empty for a failed run; each entry `{path, bytes, sha256}` measured at exit (R4). |
| `verdict.passed` | yes | Boolean or `null`. |
| `verdict.measured` | yes | The measured values the gate was tested against, as a map. |
| `verdict.note` | yes | Free text; empty string, never absent. |
| `supersedes[]`, `superseded_by[]` | yes | Lists of `solve_id`; empty when unused (R6). |
| `duplicates[]` | yes | `{path, md5, note}` for byte-identical outputs (R7). |
| `amended_gate` | optional | `null`/absent unless a gate changed after declaration; then a **list** in call order, each entry `{gate, reason, declared_utc}` where `gate` is the *new* gate. `intent.pre_declared_gate` still holds the original (R2). |

Family vocabulary, closed: `eigen2d` (2D eigenmode ladder), `sheet-fdtd` (3D FDTD
sheet excitation), `openems` (vendored engine reference sweep), `box3d` (3D box
enclosure study), `bench` (known-answer and timing benches).

---

## 4. Storage layout and what is tracked in git

Manifests and the ledger are tracked. Simulation dumps are not.

```
solves/LEDGER.jsonl                  append-only, one line per state change
solves/<solve_id>/MANIFEST.json      the manifest of §3
solves/<solve_id>/notes/*.md         optional operator notes
solves/legacy/<family>__<run>.json   reconstructed history (§5)
```

`solve_id` fields are joined with hyphens, never underscores:
`20261127T002856Z-eigen2d-a4_s16`, not `20261127T002856Z_eigen2d_a4_s16`. The
underscore is already the character in use inside fields (`a4_s16`), so it cannot
also mark a boundary: a reader has to be able to cut the compact UTC stamp off the
front of a directory name it has never seen, and where the same character appears
in both roles there is no telling which is which. For the same reason the stamp
goes first, so a plain `ls` on `solves/` sorts by time.

The dumps currently number 34 `.npz` files totalling 1,306,263,238 B = 1.31 GB,
all under the gitignored `temp/`. They stay there and are referenced by path plus
sha256. The consequence is worth stating plainly, because it is the price of the
arrangement: if a dump is deleted, the manifest still says exactly what was lost
— its path, its size, its hash, the solve_id that produced it, the code
fingerprint that produced it and the wall time it cost — but the bytes are gone
and nothing can regenerate them except a re-run against a tree that may no
longer exist. That is strictly better than the present state, in which deleting a
dump removes the evidence and the record together, and it is strictly worse than
storing the dumps in the repository, which a 1.31 GB history cannot afford.

`solves/LEDGER.jsonl` is the index: one JSON object per line, `{solve_id, utc,
event, status, manifest_sha256}`, where `event` is one of `start`, `finish`,
`fail`, `supersede`, `duplicate`, `verify`, `drift`. It is append-only and it is
the file that answers "how many solves" without a filesystem sweep.

### Where solves must be recorded

On the host that runs the solver, in the checkout it runs from, through the
recorder, before the process starts (R1). That is not a filing preference: three
of the required fields — `code.git_head`, `code.git_branch`, `code.dirty` — can
only be read from a git working tree, so a manifest recorded where git cannot
answer (a container, a sandbox, an exported copy of the tree) stores them as
`null`. The question, the configuration and the outputs are still on the record,
but the code state is not, and `verify` reports the manifest as `NO_GIT_STATE`:
whatever else the manifest says, it is reconstructed-grade for the one thing it
was supposed to settle. The remedy is a re-run recorded on the host; the file is
not edited afterwards. `retro` (§5) exists for history that is already in this
position and labels its output `reconstructed` rather than pretending otherwise.

---

## 5. Migration of the existing ~60 solves

Migration is a `retro` mode of the same tool. It parses the four log formats
(sheet FDTD `run*.log`, eigen `eigen2d_dense2_*.txt` / `ladder_*.stdout.txt`,
openEMS `run_stdout.log`, box `box_*.log`) into manifests under `solves/legacy/`.
It never writes into `solves/<solve_id>/` and never claims to have recorded
anything.

Every field in a retro manifest is tagged with its `source`, and the tag is part
of the value, not a comment:

| source | meaning |
|---|---|
| `log` | Read from a line the run itself printed. |
| `mtime` | Derived from a filesystem timestamp. Approximate by construction. |
| `filename` | Read from the file or directory name. This is a naming convention, not a record. |
| `absent` | Not recoverable from the files that exist. |

The manifest-level `trust` is `recorded` for manifests written by the recorder
and `reconstructed` for everything `retro` produces. No retro manifest is ever
promoted to `recorded`.

Genuinely unrecoverable, and to be tagged `absent` (R8):

* **Code state, all four families.** No log carries a commit, a branch, a dirty
  flag or a module hash. This is not inferable from mtime (§1.2), so there is no
  `mtime` fallback here: the field is null.
* **Python, numpy and scipy versions, all families except openEMS.** openEMS
  records its own engine hash `5fecbb5` and `CSXCAD 626b99f`; that covers the
  engine, not the interpreter driving the sweep, so the interpreter fields are
  still `absent`.
* **Intent for sheet FDTD and openEMS.** Neither prints a question or a gate. The
  only forward-looking text is the run or case name, so a recovered question is
  tagged `filename` and never `log`.
* **Wall time where the process died** — `ms44_long` has a dump and a traceback
  and no elapsed figure.
* **Artefact identity for openEMS runs**: no engine log states which files it
  wrote, so `outputs[]` for those is empty with a note, not reconstructed by
  listing the directory.

The first retro run against this tree reconstructed 74 records (`solves/legacy/`,
coverage table in its `INDEX.md`): box3d 6, eigen2d 18, openEMS 33, sheet-fdtd 17.
Across all 74 the axes question, gate, config, commit, dirty set, software and
environment, host and argv are present exactly where the log text carried them and
`absent` everywhere else — commit, dirty set, host and argv are `absent` in 100% of
them, which is R8 observed rather than asserted. The counts that say most about
the old runs are the small ones: only 7 of the 74 records carry an artefact path
(`outputs[].path`) and 0 of 74 carry a `sha256`, so the dumps these runs wrote
cannot be tied to their producers by hash after the fact; where a log cites an
absolute host path it is re-based to the repository, the raw string kept in
`path_as_written`. Collapsing copies and re-captures (R7) leaves 15 duplicate
groups, all in eigen2d: 9 are byte-identical copies and 6 are one execution
captured into a different byte-stream (9 extra files between them, the ladder
logs), which leaves the 18 eigen2d records as 18 distinct invocations.

---

## 6. Definition of a solve

The count was ambiguous because there was no definition, so here is one.

> A **solve** is one execution of a solver entrypoint that produces a result.

Consequences, all of which are rulings rather than opinions:

* A `tee` copy of a stdout stream is not a solve.
* A second filename with an identical md5 is not a solve (R7). Three eigen solves
  under three names are one solve with two duplicates.
* A re-print of an existing log is not a solve.
* A run that died before producing a result is a `failed` manifest. It is a
  recorded run and it is not a solve.

Applied to the existing material: **60** is the count of executions that produced
an accepted result; **68** is the count of candidate files and variants examined
by the audit, the difference being byte-identical duplicates and non-result logs.
Neither figure is a verified unique count. The ledger exists to remove that
ambiguity from the next run onward, and §7 explains what it cannot do for the
existing ones.

---

## 7. What this does not solve

The filing system cannot retroactively identify the code that produced the
existing solves. The information is not in the files, it is not derivable from
the timestamps (§1.2), and the worktree that produced it is dirty and changing.
No amount of schema design recovers it.

What follows, and must be stated wherever these numbers are quoted: any existing
figure that depends on uncommitted code remains unverifiable at the commit level
and must be described that way. The report's numbers keep whatever standing their
internal evidence gives them; they do not gain a code identity they never had.
The ledger stops the bleeding from the next run onward. It does not heal this one.
