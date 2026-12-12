# 05 — Governance: the machinery that decides what may be said

**Pack v2, as of commit `7a1534d` (2026-12-12). Supersedes v1 (2026-11-16).**
*This is a dated snapshot, not live truth. Citations are provenance, not
navigation: you cannot open these paths, so read `path:line` as "where this came
from", never as something you can check.*

**In one paragraph:** This project keeps four paper documents — a defect register,
a dispatch log, an evidence ledger and a decision queue — plus a byte-budgeted
knowledge base, and uses them to decide what may be asserted about an
electromagnetic solver. This file says what each document is for, which outranks
which when they disagree, what the status words mean, and the reading rules that
follow. The code itself is `01_ARCHITECTURE.md`.

---

## 1. Why this exists

This project published numbers and later withdrew them. `docs/kb/REGISTRY/ghosts.md`
is the negative index: nine claims that were published and then withdrawn, each
row naming the number that replaced it (`docs/kb/README.md:150`). Instead of
deleting the wrong numbers, the project built paperwork that makes withdrawal
cheap and silent replacement expensive. That is not process theatre. It is the
audit trail that lets a reader distrust a number — and a number you
cannot distrust is a number you cannot use.

## 2. The authority order

Higher wins, with no case-by-case judgement.

| rank | source | rule |
|---|---|---|
| 1 | the code and its tests | a prose claim contradicted by a readable line is a defect in the prose |
| 2 | `docs/design/*` | authoritative |
| 3 | `docs/kb/*` | indexes `docs/design`; never replaces it |

**Code first.** No path:line, no claim; when prose and line disagree, the line
wins (`docs/kb/CORE/00_invariants.md`, invariant 7). If you are told a function
raises and the readable line returns a value, the sentence is wrong, not the line.

**`docs/design` over `docs/kb`.** The knowledge base says this about itself:
`docs/design/*` stays the authority, `docs/kb` indexes it, and when the two
disagree `docs/design/` wins and the kb file is stale
(`docs/kb/README.md:144`), and `status: stale` is an honest header value there.

**Newest wins inside `docs/design/`.** The most recently dated document
supersedes older ones on the same subject. The decision queue is currently the
most current document in the tree: it carries rulings of 2026-12-12
(`docs/design/decision_queue.md:7`), the latest date present. An older design
document that contradicts it describes a state the project has left.

## 3. The four documents, and what each is for

| document | bytes | ids | the question it answers |
|---|---|---|---|
| defect register `docs/design/defect_register.md` | 379,069 | `DR-n` | what is known to be wrong, and what would close it |
| dispatch log `docs/design/dispatch_log.md` | 215,587 | dated slugs | who was authorised to change what, and what came of it |
| evidence ledger `docs/design/EM_SOLVER_LEDGER.md` | 47,690 | `E1`–`E13` | what status the evidence for each open question actually has |
| decision queue `docs/design/decision_queue.md` | 55,054 | A / B / C tiers | which live decision is waiting on whom, right now |

**Defect register.** One entry per known defect, each naming its own "what closes
it" line. Entries are appended; numbers are reserved before a body exists. Do not
expect a schedule — an entry records what is wrong, not when it will be fixed.

**Dispatch log.** One row per unit of authorised work, keyed by a dated slug such
as `s11-estimator-fix-2026-11-04`, stating write scope, purpose, pre-registered
brackets and outcome (`docs/design/dispatch_log.md:8-9`). It exists because one
dispatch carried a scope contradicting a ruling in the same message, and two
agents obeyed their own briefs (`:4-6`). The rule is blunt: a dispatch not on
this list is not authorised (`:6`).

**Evidence ledger.** Thirteen rows, E1 to E13, each an open question, the
artefact that decides it, and a status word. It is an evidence-STATUS ledger,
not a numbers board: a search of it for the physics figures this project quotes
— energy drift, wavefront speed, absorber dB, the referee floor — returns zero
matches. Never cite it for a measurement; the numbers live in `docs/OUTLINE.md`
and the test suite (see `02_PHYSICS_ROADMAP.md`).

**Decision queue.** The single page the owner reads on return: every live
decision, sorted by who must move, so ten blockers are not found one at a time
(`docs/design/decision_queue.md:3`). Read §0, "The short version", from `:9` and
stop. It also sets its own citation style — register entries are cited by defect
id, never line number, because line anchors go stale (`:5`). Do not expect
decisions: an item names who decides, not what they decided.

## 4. Four status words, and the register's own

The ledger grades every claim with exactly one of four words and says nothing
else is a status word (`docs/design/EM_SOLVER_LEDGER.md:10-20`):

| word | in plain English |
|---|---|
| VERIFIED | re-observed here, from a named command or a named file, with the observation recorded beside the claim |
| OPERATOR-REPORTED | a human said so. Run on the operator's own machine and reported back; nobody re-ran it here. Quote it as their report, never as a local observation |
| UNVERIFIED | believable and believed by someone, but nothing in the repository settles it. Do not build on it without producing that artefact |
| RETRACTED | it was claimed and is now known wrong. Kept in place with the correction, so the wrong number cannot return as a fresh discovery |

RETRACTED is a first-class status, not an erasure. The ledger's opening rule has
the same shape: when an item closes, its row changes status, it is not deleted
(`:7-8`). A row can carry two words at once — E1 reads "RETRACTED (the 5.45
percent claim) / UNVERIFIED (the residual itself)" (`:26`).

The register runs a smaller vocabulary, defined in its own header: OPEN, CLOSED,
and RESERVED, a number held for a check not yet run whose entry has no body yet
(`docs/design/defect_register.md:12-13`). A defect is CLOSED only when its "what
closes it" line has actually been discharged (`:13`).

Neither set belongs to this pack. Four vocabularies live in this tree and must
never be mixed:

| vocabulary | tokens | owner |
|---|---|---|
| ledger status | VERIFIED / OPERATOR-REPORTED / UNVERIFIED / RETRACTED | `EM_SOLVER_LEDGER.md` |
| register status | OPEN / CLOSED / RESERVED | `defect_register.md` |
| kb claim tags | bracketed `[VERIFIED-BY-RUN …]`, `[FIXED-TESTED …]`, `[CITED …]`, `[UNCITED]` | `docs/kb/README.md` |
| this pack's tags | no tag / `[BRIEFING]` / `[INFERRED]` | this pack |

When you quote a ledger row, quote the ledger's word and attribute it: "the
ledger records E7 as VERIFIED". Do not apply a ledger word to your own claim, or
this pack's tags to a ledger row. The kb tags are bracketed on purpose, so that
ordinary English "measured" and "closed" stay out of the grammar: only a
bracketed token is a claim (`docs/kb/README.md`).

## 5. Amend, never rewrite

Both big documents are append-only in practice. An entry's base status and a
later amendment can disagree on the same page, and both are true statements about
the same defect at different dates.

DR-72, the highest-numbered defect, is the worked example:

- The entry opens at `docs/design/defect_register.md:1604`.
- Its base status reads `- **status:** OPEN` at `:1608`.
- An appended amendment begins at `:1628` and closes it, dated 2026-12-11; its
  own status line says the OPEN line above "stands unedited and is superseded by
  this amendment" (`:1632`).

So the file says OPEN and says CLOSED, eleven lines apart, and neither is a typo:
the defect was open when written and closed later the same day. The rule for a
reader: always read the whole entry, never the status line alone. A grep for
`status: OPEN` over-reports open defects.

The dispatch log has the same shape. It records what was done, including work
later undone; its rows carry "DEFERRED, not cancelled" and "authorised then
SUPERSEDED" as distinct outcomes. Reading it as a list of current facts is the
mistake.

## 6. The `docs/kb` gate and its byte budgets

`docs/kb/` is the newer, curated knowledge base, and it is gated mechanically:
one command decides whether the whole tree is trustworthy
(`python -m pytest tests/test_kb_integrity.py -q`, `docs/kb/README.md`). Caps are
set once in `PINS.json.budgets` and quoted in both units because a human reads
KiB and the gate counts bytes (`docs/kb/PROCEDURE.md:49-50`). The figures, from
the table at `docs/kb/PROCEDURE.md:52-62` and `PINS.json:15-16`:

| cap | KiB | bytes | behaviour |
|---|---|---|---|
| `total_ingest` | — | 100,000 B | hard fail; warns at 0.85, i.e. 85,000 B |
| `core` | 45 KiB | 46,080 B | hard fail past it |
| `core_warn` | 38 KiB | 38,912 B | prints `WARN:` |
| `per_file_core_default` | 9 KiB | 9,216 B | per-file cap when a core file declares none |
| `registry` | 31 KiB | 31,744 B | hard fail |
| `work` | 20 KiB | 20,480 B | hard fail |
| `test_manifest` | 150 KiB | 153,600 B | `tests/COLLECTED.txt` only, not ingested |
| `archive`, `reference` | — | — | deliberately unbudgeted |

Total ingest is what a session actually reads: the root files, `PINS.json`, all
of `CORE/` and all of `REGISTRY/` (`docs/kb/PROCEDURE.md:73`).

The consequence is the point. Those four governance documents total 697,400
bytes; the entire ingest budget is 100,000. `docs/kb` therefore cannot be filled
by copying the older large prose documents in — everything entering it must be
distilled first, and the byte ceiling is what forces the distillation rather than
merely asking for it. [INFERRED]

The two knowledge bases currently coexist, saying overlapping things. The
duplication is a known open problem, not an oversight; `06_CURRENT_WORK.md`
covers it.

## 7. The rules that follow

1. Never quote a status word without its document; UNVERIFIED means the ledger's
   definition, not your feeling.
2. Never cite a document you have not opened; a citation is a receipt.
3. Treat an absence claim as expensive: "nothing does this" is cheap to say and
   costly to act on (`00_invariants.md`, invariant 11). Say when you did not look.
4. Prefer a measured number with its command, units and condition over a
   remembered one. A number without a condition is a rumour.
5. When two documents disagree, say so and cite both. The disagreement is the
   finding.
6. Record gaps as gaps. "I could not find X" is a result; an invented X is a
   defect.
7. Read the whole entry to the end of the page; the base status and the amendment
   can both be true.
