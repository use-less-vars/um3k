| Field | Value |
| --- | --- |
| Title | Extract for the TE reviewer - the full text of R4, R8, R9 and R10 from the Campaign B closure request, and the exact Rule 23 definition |
| What this is | an **extract**. It quotes two existing documents and adds nothing to the quoted text. The agent's observations are confined to part D and are marked as the agent's. |
| Filed | 2026-12-12 |
| Why it exists | the reviewer declined to rule on truncated text: "The most useful next handoff is the complete Campaign B closure request, especially the full text of R4, R8, R9 and R10, plus the exact Rule 23 definition. That will let me finish the outstanding rulings without guessing." |
| Sources | `docs/handover/te_review_campaign_b_closure_request.md` (parts A and B); `docs/design/completeness_claim.md` (part C) |
| Fidelity | every quoted byte below was extracted from its source file programmatically by line range and compared back to that file by string equality. The comparison is reported at the end of this document. Nothing is summarised or elided inside a quote. |

---

## PART A - source document facts

Source: `docs/handover/te_review_campaign_b_closure_request.md`.

- **Total line count: 282** (`wc -l`; the final line is newline-terminated).
- **Full heading list, with line numbers** - all 16 headings in the file, in order:

| Line | Heading |
| --- | --- |
| 1 | `# TE review request -- the Campaign B closure and historical refit package: ten rulings sought on what the record may and may not be used to say` |
| 16 | `## 0. What this package is` |
| 24 | `## 1. What Campaign B was` |
| 45 | `## 2. What was committed and the verdict` |
| 67 | `## 3. The accepted frequency and unit correction` |
| 81 | `## 4. The refit: method and why n_wave=1 is primary` |
| 118 | `## 5. What the refit cannot support` |
| 130 | `## 6. Finding A -- the verdict is null in every producing run` |
| 140 | `## 7. Finding B -- eight surviving runs are not eight measurements` |
| 150 | `## 8. Finding C -- the retention rule` |
| 170 | `## 9. The defect class` |
| 196 | `## 10. Two capacity findings` |
| 206 | `## 11. The Q2 contradiction` |
| 237 | `## 12. Requested rulings` |
| 269 | `## 13. What this document does not claim` |
| 280 | `## 14. Revision log` |

## PART B - verbatim extract of section 12

Section 12 is `## 12. Requested rulings` at line 237 and runs to line 268 (line 269 is `## 13.`). It contains a preamble, ten numbered requests R1-R10, and nothing else.

**Requests R1, R2, R3, R5, R6 and R7 exist in the source and are omitted here because they were not requested.** They are at lines 241, 243, 245, 257, 259 and 261 respectively. Nothing else in section 12 is omitted: the preamble and the four requested items appear in full below, byte for byte, including sub-bullets, parentheticals and emphasis, and without truncation or elision.

### B.1 - section 12 preamble

**Quoted, line 239:**
```
Ten, each stated as a question with the packet it needs. None is a request for authorisation to compute a new solve; the ruling in force withholds new solves and this package does not seek to reopen that. R6 is the ruling most of the others depend on.
```

### B.2 - R4

**Quoted, lines 247-255:**
```
**R4 -- the retention rule: its text, its enforcement point, and its binding point.** Three questions, which the ruling's requirement 6 does not separate.

(a) *The text.* Does the ruling accept the retention-manifest rule quoted verbatim in section 8 as the operative statement of the requirement, to be carried unchanged into the successor pre-registration?

(b) *The enforcement point.* Should it be enforced at the ignore-rule level (a committed retention path that `.gitignore:36` and `.gitignore:66` cannot swallow), at the manifest level (a committed manifest naming the path and hash of every array, which no ignore rule can defeat because the manifest itself is tracked), or both? The failure modes differ: an ignore-rule fix is one line and fails open the moment a new scratch path appears; a manifest check fails closed but is only as strong as the check that runs it.

(c) *The binding point.* Does "Missing artifact = failed run" bind at run time (a run may not be declared finished until its manifest is committed), at close-out (a campaign may not be declared complete with an artifact missing), or both? Both is the only reading under which the rule cannot be satisfied after the fact.

The packet is section 8.
```

### B.3 - R8

**Quoted, line 263:**
```
**R8 -- Rule 23, and whether a rule is enough.** (a) Does the ruling adopt Rule 23, quoted in section 9 from `docs/design/completeness_claim.md:334-337` with its remedy at :340, as a standing requirement? (b) Is the rule as stated sufficient, or is a machine-readable per-run receipt also required -- a committed artefact per run recording the check identifier, the records the check ran on, and its non-null outcome, so that "this check ran" is a file rather than a claim? The four recorded instances were each caught by a different mechanism, which is the argument that a rule without a receipt is a requirement nobody can audit. (c) Does the ruling confirm that the C6 negative and the Campaign B partial closure are to be read as the mechanism working -- two results that refused to certify -- and not as two regressions? All three findings are recorded in `docs/analysis/campaign_b_closure_record.md` sections 6 and 7. The packet is section 9.
```

### B.4 - R9

**Quoted, line 265:**
```
**R9 -- the capacity wall, and the absent register.** (a) Adopting Rule 23 in knowledge-base form requires resolving the filing wall: registry layer 30,713 B of 30,720 B, `docs/kb/REGISTRY/decisions.md` 24,564 B of 24,576 B, the index row alone 24,641 B, which is 65 B over the per-file budget and 70 B over the layer. The available resolutions are to raise the registry allocation, to split `decisions.md`, or to move decision text outside the knowledge-base gate. Raising the cap to fit the document that complains about it is the defect class one level up, so this package does not do it. (b) Does the ruling direct what is to be done about `docs/design/decision_register.md`, which `decisions.md:15-20` names as the authority it indexes and which is absent repo-wide at `33a4e8d`? The packet is section 10.
```

### B.5 - R10

**Quoted, line 267:**
```
**R10 -- the successor pre-registration.** The ruling's authorised item 4 is "preparation of a new locked pre-registration". Two questions. (a) Is its preparation authorised now, before R1 to R9 are ruled, given that its estimator section must be written as conditional on R6 and its retention section as conditional on R4? (b) Does the ruling require it to be frozen -- committed, hashed, and declared immutable at a named commit -- before any execution it governs, so that the estimator cannot be chosen after the number is seen? This package does not draft it; it asks whether the drafting may begin.
```

## PART C - the exact Rule 23 definition

Source: `docs/design/completeness_claim.md`. The rule is stated in section 10, which is headed at line 308. The rule statement is lines 334-339 and the remedy is lines 341-343; **line 340 is blank**, which matters for the pointer discussed in part D.1.

### C.1 - the section 10 heading

**Quoted, line 308:**
```
## 10. Rule 23 -- the appearance of verification: four recorded instances, and a mechanical remedy
```

### C.2 - the Rule 23 statement and its remedy

**Quoted, lines 334-343:**
```
**Rule 23.** A null verdict is not a pass, and a null verdict in every producing
run while the control produces a non-null verdict means the acceptance check did
not execute on the producing runs. Every acceptance check must demonstrate (a) it
ran on every producing record, (b) it produced a non-null outcome, (c) the
outcome is preserved in the artifact. Null is a finding, not an absence of
finding.

The remedy is mechanical: **every check must demonstrate it ran on the data it
claims to validate, with a non-null outcome, and the outcome must be preserved in
the artifact.** A check that cannot be shown to have run is not a check.
```

## PART D - agent notes (the agent's, not quoted from any source)

Everything in this part is the agent's observation. It is separated from every quote above and must not be read as text from the closure request or from `completeness_claim.md`.

1. **The R8 pointer is slightly off, and the reviewer should know it before relying on "verbatim adoption".** R8 cites the rule as `docs/design/completeness_claim.md:334-337` with its remedy at `:340`. The rule statement actually spans **334-339** (six lines, ending with "Null is a finding, not an absence of finding."), **line 340 is blank**, and the remedy begins at **341** and runs to 343. The cited line numbers therefore miss the last two lines of the rule and point the remedy one line early, into the blank. The quoted text above is taken from the whole range, so nothing is lost by quoting this document; the discrepancy only affects a reader who follows R8's pointer instead.
2. **Rule 23 has no heading-form definition anywhere under `docs/`.** The only heading that names it in `docs/` is `docs/design/completeness_claim.md:308` (part C.1). Other files under `docs/` mention it in passing or define *receipt fields* - `docs/analysis/p1_spatial_2beta_prereg.md:287` and `docs/analysis/p1_te_evidence_pack.md:235` both give a "Rule 23 receipt fields" list, which is a receipt schema and not a definition of the rule. The authority is completeness_claim.md section 10. There is also a copy at `.thoughtmachine/knowledge/personal/lessons_learned.md:1012` under the heading "Rule 23 - a check that cannot be shown to have run is not a check"; that copy **self-describes as a pointer, not a fork** - it says the heading "is a pointer, not a fork - the authority is the completeness-claim section". It sits outside `docs/` and is not a second authority.
3. **R9's premise that no authoritative `docs/design/decision_register.md` exists is CONFIRMED, by absence.** The path does not exist in the tree; the check made was an attempt to stat `docs/design/decision_register.md`, which failed with "No such file or directory". There is no rename or relocation to report: the file that `decisions.md:15-20` names as the authority it indexes was never written at that path.
4. **The capacity wall R9 describes is still in place, recomputed now rather than taken from R9.** The registry layer, summing the three files `docs/kb/PINS.json` pins as layer `registry`, is **30,713 B against a 30,720 B cap - 7 B of headroom**. `docs/kb/REGISTRY/decisions.md` is **24,564 B against its own 24,576 B budget - 12 B of headroom**. Those two figures are unchanged from R9, so the index row R9 puts at 24,641 B is still **65 B over the per-file budget and 70 B over the layer cap**: the row still does not fit, and nothing has been resolved in the interim. The 30,720 B figure is confirmed against `docs/kb/PINS.json` key `budgets.registry`; the 24,576 B per-file figure is `decisions.md`'s own header budget and was not independently re-derived. The 24,641 B index-row figure was **not** recomputed and is quoted from R9.

## Fidelity check (added by the agent)

After this file was written, each quoted block above was extracted back out of this document and compared, as a Python string, against the same line range read fresh from the source file. Result: **all seven quoted blocks are byte-identical to their sources** (section 12 preamble; R4; R8; R9; R10; the section 10 heading; the Rule 23 statement and remedy). Any mismatch would have been reported here rather than corrected silently.
