# Status defect register - the working tree

**What this registers.** Statements about the state of the tree, in documents that live in the tree, that contradict the tree: stale status rows, stale census rows, and a documented rule that refuses the tree's own declared constants. It does not register frozen artefacts; those go in `docs/handover/erratum_register.md`.

**Standing, and how it differs from the erratum register.** Entries here ARE actioned. Each entry ends with a `**Done.**` line naming what was changed and where, or a `**Not changed, and why.**` line naming the constraint that forbids the change. `docs/handover/erratum_register.md` explicitly fixes nothing; this file fixes what it can.

**Method.** Every entry was verified against the artefact itself, by opening the file and counting, not against any summary. Where a claim could not be verified it is marked **UNVERIFIED**. No simulations, no host runs, no gate claims.

**Scope.** Status and census statements only. Nothing here is MEASURED, nothing here passes a gate, and no ruling is requested; where a defect needs a decision it is carried in `docs/handover/te_review_v9_request.md` and named.

---

## D1 - `docs/design/c11_two_plane_acquisition_spec.md` carried four stale status statements

The specification was written before the capability existed and four statements in it were never revisited after it was built. The front-matter status row at `:5` read "**NOT PASSED**, **NOT BUILT** - no module, no test file, no admitted record". The module row at `:10` named `emfit/two_plane_acquisition.py` as "(not written)". The tests row at `:11` named `tests/test_c11_two_plane_acquisition.py` as "(not written)". The closing bullet at `:274` read "**C11 is not passed, not built, and not started.**".

All four were stale against the same document and against the tree:

- the conformance corrections section at `:219`;
- `emfit/two_plane_acquisition.py` exists at 631 lines;
- `tests/test_c11_two_plane_acquisition.py` exists at 1111 lines and holds 53 arms, counted by `grep -c '^def test_'`;
- commits `362ec29` and `756afa1`.

**The harm.** A reader who follows a citation to `:274` to confirm that C11 is not passed finds, in the same sentence, the false claim that it is not built.

**Done.** - corrected in place at all four points, with the previous wording quoted inside the corrected row rather than deleted, so the correction is visible to the next audit; `docs/handover/te_review_v9_request.md` carries the matching note in its front matter.

A fifth statement of the same class was found while correcting the four, at `:249`, where the document reported an arm count of 52 against a measured 53. It was corrected on the same terms: the measurement is named in the corrected sentence, the previous value is visible in it, and no other sentence in the document was touched.

---

## D2 - `docs/analysis/capability_map_v1.md` is a census that stops at C10

The file is 505 lines. It enumerates capabilities C1 to C10 and carries no row for C11 and none for C12. Its C7 and C8 rows read **NOT BUILT** although `emfit/terminated_source.py` and `emfit/source_reflection.py` exist in the tree.

**The harm.** A reader who trusts the map concludes that three capabilities do not exist, two of which have modules and one of which is built, audited and has a specification.

**Not changed, and why.** - the map is a v1 census, R13 forbids edits to frozen predecessors, and a census is superseded by a new census rather than amended in place; silence in this register would be worse than the defect, so the defect is recorded and the map is left byte-identical. A v2 census would have to carry:

- a row per capability for C11 and C12, with the artefact paths that exist;
- a status vocabulary that distinguishes NOT STARTED, BUILT, AUDITED and PASSED, since the current binary **NOT BUILT** forces a built capability to be recorded as absent;
- the two modules that exist but are marked NOT BUILT, `emfit/terminated_source.py` for C7 and `emfit/source_reflection.py` for C8;
- the gate each capability answers to;
- the document that governs each row, so the map stops being an authority in its own right.

---

## D3 - `emfit/ports.py:1267` `suggest_probe_spacing` refuses the tree's own declared geometry

At the declared carrier the rule's own default returns a spacing of `0.0064277971` m where `kappa = 2.4142136`, while the tree's declared separation of `12.0e-3` m sits at `kappa = 1.1104153` and is refused by the rule as `1.8668915` times larger, so the rule refuses the better-conditioned geometry.

The rule is also one-sided: it bounds `beta_max * d` against the singular end only, while `kappa` diverges at the other end as the phase separation goes to zero, so its docstring claim of a spacing that "keeps the split well conditioned up to beta_max" overstates what the rule can deliver.

**Not changed, and why.** - `emfit/ports.py` is a frozen-surface module, the finding changes no number, and the decision it needs is put to the reviewer as RQ4 in `docs/handover/te_review_v9_request.md` section 11, with the conditioning arithmetic in section 5.

---

## Summary

| entry | artefact | state |
|---|---|---|
| D1 | `docs/design/c11_two_plane_acquisition_spec.md` | corrected in place |
| D2 | `docs/analysis/capability_map_v1.md` | recorded, not corrected |
| D3 | `emfit/ports.py:1267` | recorded, not corrected |
