---
status: current
layer: core
pinned_commit: ac89c4fb98e9240ea90b60831c5289a76ee62e6a
pinned_at: 2026-12-07
byte_budget: 5632
last_verified: 2026-12-07
reads_when: every session, before any code and before any other kb file - this is the whole invariant set
supersedes: null
superseded_by: null
core_handoff_id: gen13->gen14
---
# emfit L0 invariants: do not re-derive these.
## Physics
1 Z0*sqrt(eps_eff) is invariant to eps_r, NOT to lateral box. Analytic 89.03, measured 93.39 ohm (+4.9%). Cross-check only; never use it to rule out truncation.
2 Truncation vs probe, same geometry: wave-extracted Z0 == static-solve Z0 means lateral truncation; disagreement means the V/I probe (ground-return current over lateral PML columns). A wider box is NOT a diagnostic (394,824 edges).
3 Never sweep vertical again: top walls flat to 0.01 ohm. Lateral half-width, dx=0.4mm: 3.0h 51.4886, 4.5h 50.2670, 6.0h 49.6218, 7.5h 49.2420, 9.0h 49.0101 ohm.
4 5% vs Hammerstad-Jensen at a stated box is the TEST. 2% is a report claim only and must quote its fit residual and the 3.0h-9.0h range. A test that cannot pass on the affordable box is a bad test.
## Stored literals - DATA, never identifiers
5 VIS_SCHEMA emfit.vis/2, legacy emfit.wavedude/1 and /2. STATE_SCHEMA_VIS emfit.poc-state/3; /1 is byte-frozen. VIS_FORMAT um3k or wavedude. Renaming one corrupts stored states.
6 pytest 9.2.0 aborts collection on tests/test_abc.py: stray compiled emfit_core shadows the reference and emfit/evolve.py:260 raises. Always --ignore=tests/test_abc.py.
## Epistemics
7 No path:line, no claim. When prose and line disagree, the line wins.
8 Silent failure is the default mode: nothing throws, it draws something plausible. A passing test may only prove no exception.
9 Keep four states apart: VERIFIED-BY-RUN, FIXED-TESTED, closed, measured. Read lines from git show HASH:path, never the working tree.
10 git status the path before you write it. An untracked file is a delete waiting for a helpful person (DR-44).
11 Claims of absence are the cheapest to make and the costliest to act on. Three ghosts refuted.
12 DR-47: no @state.change listener runs in the suite. A green suite says nothing about the UI; any claim resting on a listener test is unverified.
13 Gate design: no acceptance test may be built from the estimator's own constants, and a null case must declare its truth independently of it. A test that passes for every value of a parameter does not test that parameter (se_mapping_v1.md:818; prereg_pulse_reflection_v6.md:848-852).
14 Grep is not completeness: a sweep keyed on a syntactic marker clears the file where that marker is CORRECT in another context -- s^4 belongs in the variance key (experiments/c12_governed_coverage.py:607-608 at 563fe53^) and not in the mean block (:609 there) -- so a sweep must be keyed on the SEMANTIC predicate. The predicate here is "any term in a mean must carry an even count of cubic factors"; it was never applied. A grep not demonstrated to separate the intended case from its near-miss is not a sweep. (941e1e7)
15 Frozen artefacts are frozen by commitment, not by coincidence: once a defect in a frozen artefact is proven, the artefact is SUPERSEDED -- new commit, old bytes preserved under the _superseded name, the doc recording both -- and never patched in place, because patching destroys the audit trail that superseding preserves. (563fe53, 941e1e7)
16 A distance to a bound is an EDGE distance unless the text says centre: say which, every time. Both are valid; conflating them errs by the BAND WIDTH, not by the residue, which is why the error survives review. "Residue is 0.0017 to the nearest band edge" was the distance to the CENTRE; the edge is 0.0483 -- 3088x the largest residue, 27.6x the centre distance. (bands stored per branch, 8b1934f)
24 A document that quotes a ruling must be verified against the ruling's original bytes, not against a relay or a summary. When context compaction causes a worker to reconstruct from a summary, the document must be re-derived from the original — not patched — and the person who supplies the corrected text is responsible for reviewing the diff line-by-line against the original. The worker's self-flagging is the mechanism; without it, a reconstructed quote would enter the tree silently. (f28da63)
26 A hard-coded literal that restates a quantity the system derives is not an independent computation; a restatement that silently stops describing what it restates is worse than no test, because it stays green while the truth moves. Tie it to the owner -- the driver's own parser, kwargs or artefact -- and when literal and derivation DISAGREE, treat that as evidence, not a typo: read the number off the artefact that owns it, never reconcile the two by hand. The phase lever was a constant until the geometry was asked for it; the gap was ulps, and the fingerprint has no tolerance for ulps. (dcc8689, e508f6e)
