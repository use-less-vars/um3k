# 06 — Current work: the live state at `7a1534d`

**Pack v2, as of commit `7a1534d` (2026-12-12). Supersedes v1 (2026-11-16).**
*This is a dated snapshot, not live truth. Citations are provenance, not
navigation: you cannot open these paths, so read `path:line` as "where this came
from", never as something you can check.*

**In one paragraph:** This file answers "what is being done right now". The most
current document in the tree is the decision queue, an open/closed ledger of every
live decision sorted by who must move; C12 and Campaign B are both still open and
nothing is being built under either; and the newest act in the tree is the
registration of an identifiability ruling on 2026-12-12, not a code change.

---

## 0. The decision queue is the most current document in the tree

The most current document in this repository is `docs/design/decision_queue.md`,
and this file summarises it. Its own opening: it is "the single page the owner
reads on return: every live decision in the project, sorted by **who** has to
move, so ten blockers are not discovered one at a time" (decision_queue.md:3). It
records two rulings dated 2026-12-12 (decision_queue.md:7) and it supersedes every
handoff in the tree, including `docs/design/GEN13_HANDOFF.md` — a Gen 12 → Gen 13
letter about the 3D antenna engine, all of it older than every ruling below. Where the two differ, the queue
wins. Its §0, "The short version", is decision_queue.md:9: start there.

## 1. The page is an open/closed ledger, and that is what makes it useful

Every item names WHO must decide — "owner / theory engineer / nobody — just do
the work" — WHAT it unblocks, and the cost of deciding wrong, ordered "by how much they unblock, not by severity" (decision_queue.md:3). The sections
are §A waiting on the owner (:19), §B waiting on the theory engineer (:56), §C
"Not decisions — measurements that must be run" (:131) and §D "Needs nobody"
(:191). "Nothing is closed here: closing is the
register's act" (:206).

| State | Item | Citation |
|---|---|---|
| CLOSED | DR-46, JSON `null` for non-finite `gamma_plane` leaves | :11 |
| CLOSED by amendment, over a base status that still says OPEN | DR-72's artefact step, on a 2026-12-11 C12 ruling | defect_register.md:1628 |
| OPEN, no longer an owner question | DR-70 — what is owed is a source capture | :12 |
| OPEN, owner | A3/DR-34 (which AC-7 record is live), A4 (schema families) | :40, :47 |
| OPEN, theory engineer | the C12 gate and its implementation, Campaign B's residual work, DR-35 | :15, :73, :104 |
| OPEN, needs a run not a ruling | DR-57, DR-58, DR-62, DR-60 | :133, :159 |
| OPEN, needs nobody | DR-63, DR-24, 25, 26, 33, 56, 61, 67, 71 and 26 more engineering entries | :193, :202 |

## 2. The open items, one question each

**C12, the near-null gate: the gate itself is OPEN and the implementation is NOT
AUTHORISED. Nothing is being built.** The question is whether the near-null
acceptance tolerance is accepted as a band, so that a threshold may be installed
and a verdict emitted; it is not. One status line carries both halves — "C12
near-null gate: OPEN. C12 implementation: NOT AUTHORISED." (decision_queue.md:15,
restated at :92); the band "remains proposed, not accepted" (:82). C12 work
may be prepared and not executed (:94); everything downstream — the governed v5
run, the coverage artefacts, the arm 9 pin — is unauthorised until that line is
superseded (:93).

**Campaign B: ruled, and deliberately not closed.** All ten requests are answered, with R6 refusing a global estimator ranking and R9 not yet assessable on authority (decision_queue.md:14) — and the ruling states the consequence
itself: "**Campaign B is NOT CLOSED by this ruling.**" (:73). R9's authority half
is a one-line owner act: `docs/design/decision_register.md` was never committed and is absent from the tree, so the owner must designate a
decision-register authority or state that none is designated (:117).

**DR-57, DR-58, DR-62: these need MEASUREMENTS, not declarations.** The reviewer's
framing is exact — they "need measurements, not another round of theoretical
declarations" (decision_queue.md:16, quoted again at :133). Writing "fixed" in the
register is not the close condition here; a run is. DR-58 needs a Z0 measured by a
method sharing no assumption with four estimators that spread 27 % (:135–141).
DR-62 needs a third port-reflection route, because the two in dispute "agree
exactly at the cut plane and disagree by 45 % at the port" (:143–149). DR-57 needs
both budget terms formed on one plane by one estimator before any missing
11.5–13.7 pp is attributed to loss (:151–157).

**The host measurement campaign: NOT STARTED.** The vehicle is
`docs/design/work_item_2026_12_12_host_measurement_campaign.md`, 6,665 bytes,
status NOT STARTED, which "decides nothing and authorises nothing" and needs its
own locked protocol before anything is acquired (decision_queue.md:133). The
protocol is only a draft: `docs/prereg/prereg_host_measurement_campaign_v1.md`,
622 lines, committed 2026-12-12, deliberately unfrozen and unhashed (:133).

**DR-72: the pin certifies a record the current driver no longer reproduces.**
`artifacts/c12_governed/coverage.json` is byte-identical to the v4 record (57,557 bytes, last written 2026-12-07) while
`experiments/c12_governed_coverage.py` has changed four times since, so arm 9 of
`tests/test_c12_nearnull_tolerance.py` passes while asserting something false in
substance: the bytes are exactly as pinned, and they are not what the driver
produces (defect_register.md:1604). Its base status is OPEN
(defect_register.md:1608) and the appended amendment on the same page is CLOSED,
dated 2026-12-11 (:1628, status line :1632) — the register is amended, never
rewritten, so the highest defect id and its true state disagree on the page. See
`05_GOVERNANCE.md` §5.

**A3 / DR-34: two AC-7 records disagree and nobody has chosen which is
authoritative.** They are "3.1 % apart in β and opposite in verdict, both labelled
AC-7" (decision_queue.md:44), so the choice of record decides the outcome: "picking
the wrong one silently reverses an acceptance result" (:45). This is recorded here
as an unresolved conflict: the queue proposes one live AC-7 per graded state with
a supersession field on the older record, marks its own proposal "[PROPOSED here,
not stated by the source]" (:43), and no ruling has chosen.

**A4, also open and not in v1: which family a numeric `schema_version`
identifies.** Three documents in `evidence/termination/` carry `"schema_version": 1` and have no writer in the tree, so the same integer means two different things; DR-46's gate "no gate is keyed on
`schema_version` alone" cannot be honoured for them until the owner says how a
family is identified (decision_queue.md:47–54).

## 3. The newest ruling in the tree: identifiability, 2026-12-12

Identifiability asks whether a fitted parameter is determined by the data at all,
independently of how well the fit scores. A model can fit beautifully and still
have a parameter the measurements cannot pin: several different values give the
same fit, so a fitting report returns a number the evidence does not support.

The 2026-12-12 ruling answered three questions (decision_queue.md:121–124). R1:
the one-cell bounded-offset route to β is rejected as a route to
data-identifiability. R2: magnitude-only publication of the device reflection is
admissible with phase withheld, under a conditional model-sensitivity bound of no
more than 0.56 %. R3: one externally declared common reference plane is admissible
as a prior, subject to seven conditions. It unblocks "Protocol v2 drafting, and
nothing else. No acquisition, no host run, no freeze, and no calibration standard"
(:126). Nothing on the ruling itself remains open — it is "decided and complete"
(:129) — and what happened at this commit was REGISTRATION rather than action: a
new §B7 entry plus one bullet in §0 (decision_queue.md:17, :121). The request was
mis-dated 13 December 2026 and corrected in commit `1ef0319`; the ruling's Scope
line still cites the pre-correction filename (:123).

## 4. What is actually being worked on, honestly

Moving. This pack: v2 of the onboarding corpus, written at `7a1534d`, is itself
current writing work, and it exists because v1 (2026-11-16) was stale. DR-63's reporting half was repaired at commit `95470f4` and
the entry stays OPEN on its own closure clause, which needs DR-57 and a calibrated
tolerance rather than a ruling (decision_queue.md:193). A two-plane
forward/backward modal split, uncommitted in the working tree, touching
`emfit/modal.py`, `emfit/studies.py` and `tests/test_studies.py` `[BRIEFING]` —
handed to this author, not re-read: there is no git binary here and no `.git`.

Stalled. All of §C: the measurement campaign has no locked protocol, so C1–C7 wait
on a document rather than a decision (decision_queue.md:133). C12 work can be
prepared and cannot be executed (:94).

Superseded. v1 of this pack named `docs/design/graded_meshing_plan.md` as "the
current front of work" `[BRIEFING]`. That is no longer true: the decision queue is
the front, and the graded-meshing plan is one paragraph plus a pointer now (see
`02_PHYSICS_ROADMAP.md`).

## 5. Two knowledge bases, and the open problem between them

`docs/kb/` is the newer curated base and it has a hard ingest cap of 100,000 B.
The older large prose documents cannot be copied into it: the four governance
documents alone — defect register 379,069 B, dispatch log 215,587 B, evidence
ledger 47,690 B, decision queue 55,054 B — total 697,400 B, roughly seven times
the cap `[INFERRED]` (sizes and cap as recorded in `05_GOVERNANCE.md`). So the two
bases coexist, overlap, and disagree in places, and `docs/kb` defers to
`docs/design` where they conflict. This is an open problem, stated as one: no
document sets a schedule, an owner or a completion test for reconciling them, and
it is unresolved in-tree. The recommendation is DISTIL, DO NOT COPY — short
curated entries that cite the large document by path and date rather than
reproducing it, because the cap is a hard gate and a copy would both fail it and
freeze a second, divergent copy of the same prose. No source in this tree records
anyone as assigned to that work.
