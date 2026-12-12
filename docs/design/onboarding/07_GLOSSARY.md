# 07 — Glossary

**Pack v2, as of commit `7a1534d` (2026-12-12). Supersedes v1 (2026-11-16).**
*This is a dated snapshot, not live truth. Citations are provenance, not
navigation: you cannot open these paths, so read `path:line` as "where this came
from", never as something you can check.*

**In one paragraph:** This file decodes the vocabulary. The repository is dense
with local terms and reuses ordinary words with narrowed meanings, so a reader
arriving cold cannot tell jargon from English. Five groups follow: repository
words, governance status words, physics and numerics, code-specific names, and a
short list of phrases that mean less than they appear to.

---

## A. Repository and project vocabulary

- **generation (gen5 … gen14)** — a numbered work era; each leaves its own
  session and handoff files, which are the real chronology.
- **session open / close / handoff** — the three-file per-generation record of
  intent, outcome and what the next era inherits.
- **`docs/design` vs `docs/kb`** — design is authoritative prose; kb is a
  distilled knowledge base under byte budgets. Where they disagree, design wins
  (docs/kb/README.md:144).
- **the onboarding pack (v1 / v2)** — this corpus. v1 was five files, 78,110 B,
  2026-11-16; v2 supersedes it.
- **`server/poc_app.py`** — the monolithic UI server, 989,282 B in one file.
- **`emfit`** — the solver library (Python plus an optional C++ kernel).
- **"distil, do not copy"** — the rule for `docs/kb`: rewrite under budget,
  never duplicate.

## B. Governance and status words

- **defect register** — `docs/design/defect_register.md`, the defect record of
  authority.
- **DR-nn** — a defect register id. The highest is DR-72.
- **dispatch log** — `docs/design/dispatch_log.md`: the dated record of what
  agent sessions were sent to do.
- **evidence ledger** — `docs/design/EM_SOLVER_LEDGER.md`, rows E1-E13 grading
  whether a claim was actually shown. It holds no physics numbers.
- **VERIFIED / OPERATOR-REPORTED / UNVERIFIED / RETRACTED** — the ledger's own
  four words (EM_SOLVER_LEDGER.md:10-20). Attribute them to the ledger, not to this pack.
- **decision queue** — `docs/design/decision_queue.md`; the most current document
  in the tree.
- **OPEN / CLOSED / RESERVED** — the register's three statuses
  (defect_register.md:12-13); RESERVED is an id held for a check never run.
- **ghost** — a fact published then withdrawn or inverted; nine are in
  docs/kb/REGISTRY/ghosts.md.
- **[VERIFIED-BY-RUN] / [FIXED-TESTED] / [CITED] / [UNCITED]** — `docs/kb`'s
  bracketed tags: a third status vocabulary.
- **total_ingest** — the byte sum the kb gate enforces: 100,000 B hard, warning
  at 85 % (docs/kb/PINS.json).
- **"amend, never rewrite"** — entries gain appended amendments rather than being
  edited, so base status and true status can disagree on one page.

## C. Physics and numerics

- **CFL / Courant limit** — the largest timestep a mesh permits before the update
  diverges (emfit/evolve.py:74).
- **free edges** — edges the boundary mask leaves free: the eigensolve unknowns.
- **graded meshing** — non-uniform cells, finer where the field varies. Planned.
- **Mur-1** — a first-order absorbing boundary; measured -49.57 dB against
  -49.24 dB theory.
- **PML** — perfectly matched layer; measured -79.09 dB.
- **TE10** — the fundamental rectangular-waveguide mode; the 2 GHz excitation.
- **v_ph** — phase velocity as a multiple of c; 1.00693c in the Mur-1 case.
- **Gamma** — reflection coefficient. The referee floor is quoted at Gamma=0.
- **near-null coverage / the arm 9 byte pin** — coverage of near-zero
  eigenpairs; "arm 9" is pinned by a byte hash that DR-72 says certifies an
  artefact the driver no longer reproduces.
- **referee floor (5.364e-4)** — smallest reflection at Gamma=0 treated as a
  real measurement.
- **max_dense (3000)** — the unknowns ceiling of the dense eigensolve
  (emfit/eigen.py:122).
- **schema_version** — an integer stamped into emitted artefacts so a reader can
  refuse an old shape (emfit/ntff.py:122).

## D. Code-specific names

- **`FITSystem`** — the discrete Maxwell system: operators, material matrices,
  boundary mask (emfit/maxwell.py:30). Constructed NOWHERE in the tree; the
  assembled-system stage is only a shape.
- **`M_sigma`** — the conductivity material matrix, in siemens
  (emfit/materials.py:372).
- **`Plotter.render()`** — the actual GL draw; the renderer is built off-screen
  (server/poc_app.py:9812). Only a real call segfaults here, so it bounds
  what the suite can test.
- **`dt_scale`** — a multiplier on the CFL timestep, default 1.0
  (emfit/studies.py:2739).
- **`microstrip_board`** — a study driving a board file through the solver
  (`_run_microstrip_board`, emfit/studies.py:6343).
- **`_bare_board_page`** — the page dict emitted with no simulation attached
  (server/poc_app.py:8810).

## E. Things you will hear and should distrust

- **"verified"** with no document named — it cites nothing checkable.
- **"all tests pass"** — the tree holds 2,123 `def test_` definitions, and a
  definition count is never a pass count.
- **any line number quoted from v1 of this pack** — every one is stale; re-read
  or do not cite.
- **"fixed" in the register** — the close condition is often a measurement, not a
  repair.
