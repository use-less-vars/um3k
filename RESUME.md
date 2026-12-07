# RESUME -- start here

**This file is a pointer, not a status report.** It is kept short on purpose so it cannot go stale the
way its predecessors did. The previous long snapshot (position as of 2026-10-21, carrying the
Poynting / board-excess narrative) is preserved in git history -- `git log --follow -- RESUME.md` -- and
its argument is `decisions.md` sections 54-68.

Last reviewed: 2026-12-07.

## The live position is derived, never quoted

Read, in this order:

1. `docs/kb/README.md` -- how the knowledge base is organised, and which file to read when.
2. `docs/kb/CORE/00_invariants.md` -- the invariant set. Before any code, before any other KB file.
3. `docs/kb/WORK/current.md` -- what is open and in flight.
4. `git log --oneline -20` -- what actually happened most recently.

`docs/handover/` holds point-in-time Theory-Engineer exchanges. They are **evidence for specific
rulings**, not current guidance: open one only when a rule or a commit message names it.

## Verify you are current before you act

- `python3 scripts/repin_kb.py --check` -- exits 1 if any KB pin is stale. Needs a host with git. In the
  agent container the git binary is absent, so the A2/A4/A10 gates SKIP -- and a skip is not a pass.
- `PYTHONPATH=build/cpp python3 -m pytest tests/test_kb_integrity.py -o addopts="" -o timeout=0 -q`
  -- the KB integrity gates.
- Bring-up and run instructions: `docs/kb/RUNBOOK.md`.

## How to read claims in this repository

- A `file:line` citation under `docs/**` is checked by gate A12. One that does not resolve is a defect,
  not a typo.
- A number in prose is a **claim**. Re-measure it before quoting it, and say when your number was measured.
- A rule that exists and is anchored is not the same as a rule that is verified true. Checkers test
  existence; only reading the cited target tests truth.
- Nothing here is above revision -- the invariant set is re-derived, not inherited.

## If you are an agent picking this up

Do not trust a status line in any document, including this one. Run the three checks above, read
`docs/kb/WORK/current.md`, then state in your own words what state you believe the repository is in --
before you change anything.
