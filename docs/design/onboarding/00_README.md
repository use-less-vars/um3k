# 00 — Start here

**Pack v2, as of commit `7a1534d` (2026-12-12). Supersedes v1 (2026-11-16).**
*This is a dated snapshot, not live truth. Citations are provenance, not
navigation: you cannot open these paths, so read `path:line` as "where this came
from", never as something you can check.*

**In one paragraph:** This file is the map of the pack: the reading order, the
question each file answers, the byte-and-hash manifest, how to get the text in
front of you, and what the pack does not cover. It carries no technical content of
its own, and it is the only file you are expected to read before choosing a
second.

---

## WHAT THIS IS

A dated snapshot of a large computational-electromagnetics repository, written so
that an AI with no repository access can be useful about it. The tree is two
coupled artefacts: an electromagnetic field solver (`emfit` / UM3K, Python plus an
optional C++ kernel, with a browser front end) and the evidence-and-governance
apparatus that builds it — defect register, dispatch log, evidence ledger,
decision queue, a byte-budgeted knowledge base. This is not live truth and nothing
here is guaranteed current; the tree kept moving after the as-of commit.

Pack v1 (authored 2026-11-16, last committed `46f5a2d`) is superseded in full and
remains recoverable from git history.

## READING ORDER

1. `01_ARCHITECTURE.md` — 12,865 B — what is the code shaped as, layer by layer?
2. `02_PHYSICS_ROADMAP.md` — 10,890 B — what does the solver compute, and how well is that verified?
3. `03_KNOWN_BUGS.md` — 11,912 B — what is known broken, and what does a green suite not tell you?
4. `04_HISTORY_AND_VISION.md` — 9,692 B — why is it shaped this way, and which published numbers were withdrawn?
5. `05_GOVERNANCE.md` — 10,679 B — how are claims recorded, amended and gated?
6. `06_CURRENT_WORK.md` — 10,333 B — what is open right now?
7. `07_GLOSSARY.md` — 5,377 B — what does this word mean?
8. `08_OPERATING_LIMITS.md` — 5,005 B — what breaks, at what ceiling, and how do you run it?
9. `00_README.md` — this file — where do I start, and what is in the box?
10. `STATE.json` — 3,512 B — the same facts as data, for a program to read.

## IF YOU READ ONLY TWO

`06_CURRENT_WORK.md` and `03_KNOWN_BUGS.md`. 06 says what is open now: the
decision queue at the as-of commit, which items are closed and which are still
moving. 03 says what is broken now: DR-47 first, because it establishes that a
green suite says nothing about the UI. Everything else in the pack is context for
those two answers.

## HOW TO USE IT

You cannot open these paths, so the pack has to arrive as pasted text. From a host
shell in the repository root, the whole pack in one paste:

```sh
cd docs/design/onboarding && cat 00_README.md 01_*.md 02_*.md 03_*.md 04_*.md 05_*.md 06_*.md 07_*.md 08_*.md STATE.json
```

The current state alone:

```sh
cd docs/design/onboarding && cat 06_CURRENT_WORK.md
```

`scripts/onboarding_pack.sh` in the repo does the same job from anywhere
(`cat-all`, or `cat 06` for one file by number, stem or full name), and
`scripts/onboarding_pack.sh verify` recomputes every byte count and hash against
`STATE.json`.

## MANIFEST

| file | bytes | sha256 (first 16) |
|---|---:|---|
| `00_README.md` | 5,448 | — |
| `01_ARCHITECTURE.md` | 12,865 | `b6781a0a2f9bffb9` |
| `02_PHYSICS_ROADMAP.md` | 10,890 | `82128380be66d6e1` |
| `03_KNOWN_BUGS.md` | 11,912 | `e6d06ed4808e1488` |
| `04_HISTORY_AND_VISION.md` | 9,692 | `9d2c6a84af56cabd` |
| `05_GOVERNANCE.md` | 10,679 | `196752ef25bc72cb` |
| `06_CURRENT_WORK.md` | 10,333 | `00c4bd89e3ccdc35` |
| `07_GLOSSARY.md` | 5,377 | `3e84559b80f22786` |
| `08_OPERATING_LIMITS.md` | 5,005 | `c161a45c5861545a` |
| `STATE.json` | 3,512 | — |

Full 64-character hashes are in `STATE.json`; only the first 16 characters are
shown here. A file cannot contain its own digest, so this README's row is blank in
its own table and appears in full in `STATE.json`, and `STATE.json`'s own entry
pins the digest of its content with that one field zeroed.

## HONEST LIMITS OF THIS PACK

- The project documents its own physics meticulously and its own runtime not at
  all. The operating limits in 08 were measured outside the tree and are tagged
  accordingly; read them as conditions of the authoring host, not as repo facts.
- There is no coverage of individual test outcomes. The tree holds a count of
  `def test_` definitions (2,123) and never a count of passes; this pack states no
  pass count anywhere.
- Every line number in v1 was stale, so every one was re-measured for v2. If a
  line number reaches you from v1, do not trust it.
- Total pack size: 85,713 B across ten files, as of commit `7a1534d`
  (2026-12-12), against a 100,000 B limit.

## MAINTENANCE RULE

This is a working document, not a monument. If a claim here is wrong, fix it in
place. Re-measure rather than remembering, and record the gap if you cannot.

## TAGS AND STATUS WORDS

Three provenance tags are used, and only three: no tag (the author read that line
in this tree), `[BRIEFING]` (handed over, not re-read, every one listed in
`STATE.json`), and `[INFERRED]` (a conclusion drawn from cited lines). The evidence
ledger's four words — VERIFIED / OPERATOR-REPORTED / UNVERIFIED / RETRACTED — and
`docs/kb`'s bracketed tags belong to those documents, are quoted only as theirs
and attributed, and are never applied to this pack's own claims.
