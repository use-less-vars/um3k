# C12 v6 — retrospective independence audit

**Status:** evidence document. It reports what this repository's commit history can and
cannot establish about the provenance of the v6 tolerance band. It does not assign a status
label; the label is the theory engineer's, and the ruling of 2026-12-08 names the condition
this document exists to test.

**Question.** The ruling authorises the value `RETROSPECTIVE_INDEPENDENT` for a tolerance
frozen after outcome access, provided the pilot configuration, estimator and selection
procedure were not adjusted in response to the evaluation result. Disjoint draw seeds alone
do not discharge that condition. This audit asks: does the history show such an adjustment?

**Short answer.** It shows none. It also cannot exclude one from commit metadata, for a
reason that is structural rather than a gap in this search. Three measured facts bear
against the clean reading; they are recorded in section 5 and are not suppressed.

## 1. What git can answer, and what it cannot

Git records when a change was *committed*. It records nothing about when that change was
*conceived, drafted or executed*, and nothing about what the author had read before conceiving
it. An absent commit means only that no commit was made.

This matters here because the question is chronological. "Was the pilot adjusted in response
to the evaluation result?" is a question about the order of two mental and mechanical events:
reading an outcome, and changing an estimator. Commit timestamps order the artefacts that
survived, not the acts.

The strongest claim this document can support is therefore about *visible modification*: no
committed change to the named files appears in the window between outcome access and the
freeze. Any stronger claim — "the pilot was not influenced by the outcome" — would be an
inference from absence, and this document does not make it.

## 2. Method and corpus

Every fact below was measured with `git log --follow`-equivalent per-path history over the
whole repository, newest first, with a result cap set above the number of commits returned,
so each listing is the **complete** history of that path rather than a truncated window.
Commit shas, committer dates and insertion/deletion counts are quoted as git reports them.
No fact in this document is drawn from memory, from a working note, or from a prior session.

Paths queried, and the completeness of each answer:

| path | commits returned | complete? |
|---|---|---|
| `experiments/c12_governed_coverage.py` | 11 | yes (cap 12) |
| `experiments/c12_deff_core.py` | 1 | yes (cap 6) |
| `artifacts/c12_governed/coverage.json` | 5 | listing may continue past cap; the **newest** entry is what section 3 uses |
| `artifacts/c12_nearnull_pilot/summary.json` | 2 | yes (cap 4) |

## 3. The window between outcome access and the freeze

Outcome access is dated by the commit that first writes the evaluation outcomes into the
repository's coverage record:

| commit | date (UTC) | subject | delta |
|---|---|---|---|
| `8b1934f2` | 2026-12-07 16:05:53 | c12 coverage: store the band of all three branches, not strong alone (TE ruling R3) | 28+ / 10− |

That commit is the newest commit to `artifacts/c12_governed/coverage.json`, so it is the last
time the outcome record changed. It is the start of the window.

The freeze of the design-effect pilot is:

| commit | date (UTC) | subject | delta |
|---|---|---|---|
| `695d3e5e` | 2026-12-07 23:16:08 | C12: freeze the design-effect pilot (TE route (a), pre-v5 lock) | 316+ / 0− |

**The freeze is 7 h 10 min after the outcome access.**

The complete history of the driver `experiments/c12_governed_coverage.py` around that window:

| commit | date (UTC) | note |
|---|---|---|
| `da45700f` | 2026-12-06 18:11:52 | governed coverage introduced |
| `3e930bbb` | 2026-12-06 18:23:41 | independence and sampling tolerance |
| `7cdde4cb` | 2026-12-06 22:26:22 | near-null reference doc round |
| `0a8c9e38` | 2026-12-07 01:17:25 | regenerate under the corrected s^3 channel |
| `706171d3` | 2026-12-07 15:22:02 | CLI, refusal paths |
| `941e1e7c` | 2026-12-07 15:54:52 | retire the spurious mean term |
| **`8b1934f2`** | **2026-12-07 16:05:53** | **outcome access — window opens** |
| — | 16:05:53 → 23:54:30 | **no commit to this path at all** |
| `3a784906` | 2026-12-07 23:54:30 | v5 S7 tolerance arithmetic — 38 min *after* the freeze |
| `1cf91e7e` | 2026-12-08 01:47:58 | null sd_coverage means UNAVAILABLE |
| `6bd663d4` | 2026-12-08 14:48:35 | v6 (c)+(d) |
| `2a71105d` | 2026-12-08 15:03:34 | regenerate v6 artefact |

The window `16:05:53 → 23:16:08` (outcome access to freeze) contains **zero commits** to the
driver. The first post-access edit is 38 min after the freeze, not inside the window.

## 4. The estimator

`experiments/c12_deff_core.py` has exactly **one** commit in the repository:

| commit | date (UTC) | subject | delta |
|---|---|---|---|
| `695d3e5e` | 2026-12-07 23:16:08 | C12: freeze the design-effect pilot (TE route (a), pre-v5 lock) | 316+ / 0− |

The estimator and its freeze are therefore the same commit. There is no earlier version of it
to compare against and no later modification of it before the band was emitted.

## 5. Three measured facts that cut against the clean reading

These are stated plainly because a reader who discovers them unaided would be right to
distrust the rest of the document.

**(i) The estimator has no history before the freeze, so "not adjusted in the window" is a
weaker statement than it sounds.** The file was created at the freeze, so of course no commit
touches it during the window: it did not exist yet. The window argument establishes that the
*driver* was not edited while the outcome was known. It cannot establish that the estimator
was written before the outcome was known, because the estimator's only timestamp is 1 h 10 min
*after* the freeze point — and 23:16:08 is itself 7 h 10 min after the outcome access at
16:05:53. A single-commit history is compatible both with "written before, committed later"
and with "written after, committed promptly". Git cannot separate them.

**(ii) The rule that turns the factor into a band lands after the freeze.** The tolerance
arithmetic is `3a784906` at 23:54:30 and the v5 tolerance record is `56130126` at 23:56:02,
both after 23:16:08. So while the *factor* is frozen at 23:16:08, the *formula and the band
that consume it* postdate the freeze. A reader who treats "the freeze" as covering the whole
tolerance construction would be wrong, and the correct reading is narrower: the factor was
frozen, and the rule that consumes it was committed 38 minutes later.

**(iii) A second pilot exists, and it was computed after outcome access.** The near-null pilot
is `c049269e` at 2026-12-08 02:09:46 (410 insertions, subject "near-null pilot — independent
predeclared factors, NO new draws"), amended 11 minutes later by `985d2b9d` at 02:20:56. It is
a *later* artefact than the near-null summary it writes, and it postdates the outcome access by
approximately ten hours. It is the source of the *descriptive observed-coverage* factor
`5.6296895085774485`. It is **not** the factor the v6 band uses: the band's `F_ref` is
`5.62287795568153`, from the design-effect pilot frozen at `695d3e5e`. The two numbers differ
by 1.2099e-3 and are recorded elsewhere in this project as explicitly not interchangeable.
Because both are design-effect-style factors of similar magnitude, a reader will conflate
them; the distinction is that only `5.62287795568153` is admissible for the band, and only the
band's factor is claimed to be independent of the evaluation outcome.

## 6. Findings, at the narrowest defensible width

1. **No committed modification to the driver exists in the window between outcome access and
   the freeze.** The window is `16:05:53 → 23:16:08`; the complete history of
   `experiments/c12_governed_coverage.py` shows no commit inside it.
2. **The pilot estimator first appears at the freeze commit**, as a creation, not a
   modification. There is no prior version and no subsequent change to it before emission.
3. **The disjointness evidence is not in question here.** Pilot and evaluation draws use
   distinct seed roots and share no draw rows; that was established independently and is not
   what this audit tests.
4. **No evidence of outcome-informed adjustment was found** in the corpus named in section 2.

Finding 4 is a statement about evidence. It is not a statement that no adjustment occurred,
and it must not be quoted as one.

## 7. What this audit does not establish

- It does not establish that the pilot configuration was chosen before the evaluation result
  was known. Nothing in this repository dates that choice.
- It does not establish that the selection procedure — which cell's factor to use, and why
  that cell — was not informed by the outcome. The selection is visible in the artefacts; its
  chronology is not.
- It does not establish authorship time for any file. Section 1 gives the reason.
- It does not reach the near-null pilot's timing, which section 5(iii) records as an open
  question for the theory engineer rather than a resolved one.
- It does not evaluate the numerical result. The band, the coverage and their comparison are
  documented elsewhere and are untouched by this document.

## 8. Disposition

The condition attached to `RETROSPECTIVE_INDEPENDENT` has two halves. The half about
*independence of the evidence* is met and was met before this audit: the pilot and the
evaluation share no draws and no seed root. The half about *absence of adjustment in response
to the outcome* is **partially discharged**: no committed change contradicts it, but commit
metadata is the wrong instrument for the claim, and this document says so rather than
presenting absence of evidence as evidence of absence.

Two consequences follow, and both are recorded rather than acted on here.

1. The label may be applied with the chronology reported honestly alongside it: frozen after
   outcome access, independently sourced, not prospectively validated.
2. The near-null pilot's post-access computation, and the post-freeze arrival of the tolerance
   arithmetic, should be put to the theory engineer. They do not refute the label. They do
   mean the label rests on a weaker chronology than "no commits in the window" suggests, and
   the ruling itself says any adjustment would place the band in `POST_HOC`.
