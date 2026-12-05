# C12 design package: conformance evidence for revision 2

This return carries the traceability table, the conformance evidence and the status table, and it introduces no design claim of its own.

| Field | Value |
|---|---|
| Status | RETURN TO THE REVIEWER. Conformance evidence for revision 2. No gate has passed. No implementation is authorised. No claim in this document is an acceptance. |
| Ruling answered | docs/design/te_rulings_v9.md, 126 lines, sha256 930977d523037157bab3732ebcf8647dde4b900ecfac52a3c47f3d8afb2bfc98 |
| Document returned | docs/handover/te_review_v9_request.md, revision 2, 444 lines, sha256 a3bc1611df85c61b1407773af4a8f1b9018aff2b027fba0a2a3f8ba864fc3138 |
| Commit | 361e39a, parent 48592cc |
| Patch | 2 files changed, +242 -50 |
| What this document is | The traceability table, the conformance evidence and the status table that were asked for. It introduces no design claim of its own. |
| What this document is not | Not a summary offered in place of the two documents. Not an acceptance of revision 2. Not a frozen specification. |

## 0. How to obtain the documents, and what the cycle is

The two documents are taken at commit 361e39a, and they are identified below by path, by line count and by sha256.

| Document | Lines | sha256 |
|---|---|---|
| docs/design/te_rulings_v9.md | 126 | 930977d523037157bab3732ebcf8647dde4b900ecfac52a3c47f3d8afb2bfc98 |
| docs/handover/te_review_v9_request.md | 444 | a3bc1611df85c61b1407773af4a8f1b9018aff2b027fba0a2a3f8ba864fc3138 |

These are the bytes. Both counts and both digests were computed from the files as they stand, and if a paste is required the two documents must be pasted whole, because the reviewer has refused to certify from a summary and this document is not a substitute for the text.

The patch. Commit 361e39a against its parent 48592cc changes 2 files, +242 -50. File A, docs/design/te_rulings_v9.md, is new, so its full text is its own diff, +126. File B, docs/handover/te_review_v9_request.md, is +116 -50. The unified diff runs to about eighteen thousand tokens. It is not pasted here; it is emitted as a plain text artefact on request. That is a choice about transport and not a substitute for the patch.

The change set is also readable at per-ruling resolution in B's revision log: the heading at B:425, ten rows at B:431 to B:440, and the closing paragraphs at B:442 and B:444. Every anchor of that log was re-read in the pass that produced this document and each lands where it claims: 250, 254, 256, 182, 220, 326, 314, 178, 216, 160.

The cycle, and why it matters for citation. A rules on REVISION 1 of B, and A's front matter names the document it reviewed as 378 lines at commit 48592cc. B on disk at 361e39a is REVISION 2, 444 lines, and it applies all five returns for correction. Nothing in either file accepts revision 2. The consequence is a citation rule: cite the commit, not the path alone, when quoting what A reviewed. On supersession, A:9 reads "v8 governs the requirement and v9 governs the answer to it". On the numbering, A:11 reads "the five returns for correction", and it fixes RQ1 to RQ8 beside them.

## 1. Four numbering schemes, kept apart

Four numbering schemes are in force across three documents, and they number different objects, so a reader who conflates them will mis-attribute a ruling.

| Scheme | Defined at | What it numbers | Status |
|---|---|---|---|
| 1. R1 to R4 | docs/design/te_rulings_v8.md:28, :34, :40, :50 | four rulings by the previous reviewer, on the C7 repair, the C8 refusal, whether C7 requires an uncertainty supplier, and the next deliverable | in force, carried unchanged; not renumbered by A and not restated by B |
| 2. RQ1 to RQ8 | A:25 to A:32 | the eight ruling requests B made in revision 1, each now answered | answered; these are questions, not corrections |
| 3. V9.1 to V9.5 | A:38 to A:90 | the five returns for correction | applied by revision 2; A:11 verbatim: "`V9.1` to `V9.5` are the five returns for correction." |
| 4. R6 to R13 | docs/design/te_rulings_v7b.md:8, :44, :54, :74, :91, :109, :116, :124 | the acquisition rulings, of which R6 is the bullet list, R9 the data-side covariance refusal and R12 the four evidence labels | in force; cited by A and by B without renumbering |

### 1.1 The eight rulings, and where revision 2 applies each

| Ruling | Topic | Disposition as ruled | Applied at | Superseded by |
|---|---|---|---|---|
| RQ1 route | architecture C only, multi-plane deferred | "**ACCEPT**, architecture C only. The multi-plane variant is **DEFERRED, not permanently rejected**" | B:62, B:92, B:400 | none |
| RQ2 what a supplier must carry | accepted with additions | "**ACCEPT WITH ADDITIONS**: a covariance contract, and independence made machine-checkable" | B:182 to B:194, B:354 to B:362, B:401 | V9.2 refines it |
| RQ3 the conditioning budget | accepted with an addition | "**ACCEPT WITH ADDITION**: relative `kappa` is the frozen budget, the absolute amplification is also reported" | B:220, B:402 | V9.3 refines it |
| RQ4 the spacing heuristic | returned for correction | "**RETURN FOR CORRECTION**" | B:242, B:250, B:254, B:256, B:403 | V9.1, V9.1b, V9.1c |
| RQ5 the synthetic grade ceiling | accepted | "**ACCEPT**. Grade 2 is the ceiling a software-only test can reach, and is never a physical validation" | B:274, B:404 | none |
| RQ6 the uncertainty claim | structure accepted, covariance revised | "**ACCEPT THE STRUCTURE, REVISE THE COVARIANCE**" | B:314 to B:322, B:326 to B:346, B:405 | V9.4 replaces the scalar |
| RQ7 emfit/ports.py:681 | accepted, with a condition on where the arm may run | "**ACCEPT**, with a condition on where the equivalence arm may be exercised" | B:172, B:406 | none |
| RQ8 the three-or-more-plane route | accepted with a clarification, deferred | "**ACCEPT WITH CLARIFICATION**: deferred, not rejected" | B:90, B:92, B:407 | none |

### 1.2 The five returns for correction

| Return | What it returned | Applied at | Evidence |
|---|---|---|---|
| V9.1 (A:38 to A:44) | the docstring word "eighth" is correct and the agent's criticism of it is retracted | B:250, B:260 | B:250 reads "retracted in full here rather than softened" |
| V9.1b (A:46 to A:50) | the spacing ceiling is a recommendation, not an admission test | B:254, B:260 | B:254 reads "the helper's ceiling is a spacing recommendation for a caller who has declared no band" |
| V9.1c (A:52 to A:54) | the lossless closed form does not survive loss; bracket numerically per frequency | B:256 | B:256 reads "a lossy band must be bracketed NUMERICALLY" |
| V9.2 (A:56 to A:62) | covariance plus machine-checkable independence through structured lineage | B:182 to B:194, B:354 to B:362 | B:192 reads "the refusal fires when the two sets intersect" |
| V9.3 (A:64 to A:68) | the budget is the frozen quantity, with no default, frozen before grading | B:220 | B:220 reads "`K` has no default and is FROZEN BEFORE GRADING" |
| V9.4 (A:70 to A:84) | the scalar is the isotropic special case; the chain replaces it | B:326 to B:346 | the subsection at B:326 is headed "The covariance contract" |
| V9.5 (A:86 to A:90) | an interface specified is not a supplier satisfied | B:6, B:18, B:178 | B:178 reads "THE SUPPLIER IS OPEN AND BLOCKING" |

### 1.3 The four earlier rulings, and where each stands

| Ruling | What was ruled | State in this tree |
|---|---|---|
| "Role-as-a-type repair: ACCEPT" | the repair is as committed: two nominal types, never aliases, docs/analysis/c7_door_repair_report.md:508 | C7 remains UNPASSED, per the wording mandate at te_rulings_v8.md:88, "C7 stays **unpassed** and must be reported as unpassed in every status line" |
| "C8 floor-derived record: ACCEPT THE REFUSAL" | the refusal stands: SOURCE_HAS_NO_UNCERTAINTY at emfit/terminated_source.py:309, raised at :570, :583 and :590 | C8 is not passed; its audit grade is CONDITIONAL TRUTH, because a floor bounds precision and does not measure it, and the Gamma it consumes is self-generated |
| "Does C7 require an uncertainty supplier?" | conditionally discharged: C7 needs an independently supported supplier for actual source records, and needs C8 discharged first, docs/analysis/c7_door_repair_report.md:385 to :388 | OPEN |
| "Next deliverable: C11" | the next deliverable is C11 | delivered as built and independently audited, and still not passed; see section 3 |

These four are not renumbered by A and are not restated by revision 2; they are carried unchanged.

## 2. Conformance against the five returned corrections

Each block below is one of the five corrections, decomposed into the sub-points it actually asks for; the verdict word is one of ENFORCED, PARTIAL, ABSENT, RULED, and the evidence cell is a line anchor plus a short verbatim quote.

### A. The lossy forward model

| Sub-point | Verdict | Evidence |
|---|---|---|
| A1 the retraction of the agent's own criticism stands | ENFORCED | B:250 and B:260; B:250 reads "retracted in full here rather than softened" and B:260 restates the ruling request on the same word |
| A2 the actual lossy model and its equations are stated, not just asserted | ENFORCED | B:102 reads "b - a = 2 sinh(gd)"; the working form is at B:23, the lossy case at B:204, and the algebra block at A:84 gives the matrix, both exponential entries and both derivatives |
| A3 the lossless result is not used where attenuation is present | ENFORCED | B:256; and B:160 for the bias that belongs to the frozen interface rather than to a caller |
| A4 the three riders are listed, and each is enforced somewhere | ENFORCED | B:220 lists them; rider one is enforceable through B:360, rider two through B:256, rider three through B:220 and through report item 6 at B:321 |

### B. The gamma supplier

| Sub-point | Verdict | Evidence |
|---|---|---|
| B1 five items, each with a type and a meaning | PARTIAL | B:184 to B:188; a type word is explicit on items 3 and 4 only (B:186, B:187), and items 1, 2 and 5 name their object without one (B:184, B:185, B:188), so the frozen specification should type all five |
| B2 the derivation class comes from the four permitted classes | ENFORCED | B:356 reads "the four classes being declared constant, analytic model, fit to records and measurement"; B:42 |
| B3 the source is named, and a string is not sufficient | ENFORCED | B:187, B:192, B:373 |
| B4 the propagation quantity and its validity band are stated | ENFORCED | B:184, B:186 |
| B5 uncertainty is required, including the alpha/beta correlation | ENFORCED | B:186 |
| B6 lineage is machine-checkable | ENFORCED | B:187, B:361 |
| B7 the overlap rule is stated, and intersection fires a refusal | ENFORCED | B:192 reads "the refusal fires when the two sets intersect"; B:362 |
| B8 a worked positive independent case and a worked negative overlapping case | ABSENT | the rule is stated at B:192 and its testability is asserted there, and the refusal code exists at B:362, but no supplier is instantiated anywhere in B; two fixtures therefore belong in the frozen specification |
| B9 the supplier is open and blocking | ENFORCED | B:178 reads "THE SUPPLIER IS OPEN AND BLOCKING"; B:370 to B:380; A:101 to A:108 |

### C. Conditioning and spacing

| Sub-point | Verdict | Evidence |
|---|---|---|
| C1 the budget is declared, with no default | ENFORCED | B:220 reads "`K` has no default and is FROZEN BEFORE GRADING"; B:360 |
| C2 the absolute amplification is reported beside the relative figure | ENFORCED | B:220, the table at B:206 to B:212, and B:321 |
| C3 the actual noise covariance enters the uncertainty | ENFORCED | B:317, B:326 to B:346 |
| C4 the actual lossy matrix is used across the declared band | ENFORCED | B:256 |
| C5 both band boundaries are stated | ENFORCED | B:220, which declares the band 3.1228381e+09 to 9.3685143e+09 Hz at 12.0e-3 m |
| C6 the conflict between the bounded band and the one-sided ceiling | RULED | not a conflict: B:254 records that at the declared budget of 1 + sqrt(2) the two conditions together leave the single point beta d = pi/4, so the ceiling cannot be imposed as an admission test, and V9.1b demotes it to a recommendation for a caller who declares no band; the demotion IS the resolution and nothing remains to reconcile |
| C7 emfit/ports.py is untouched, and its docstring is not described as an error | ENFORCED | B:250, B:260, B:166, B:258; caveat: B:247 and B:159 do call two other docstring phrases deficient, neither is the word "eighth", neither asks for a code change, and both are labelled as findings rather than as corrections |

### D. The covariance contract

| Sub-point | Verdict | Evidence |
|---|---|---|
| D1 the report shape is seven items, the seventh a rule | ENFORCED | B:314 reads "seven items"; B:316 to B:322, of which B:316 reads "The point estimate `A`, with the reference plane, the carrier frequency and the labels of section 1." and item 7 at B:322 reads "added only when their cross-covariance vanishes" |
| D2 the data term is a real two-by-two with the circularity assumption stated where used | ENFORCED | B:317, B:336 |
| D3 the cross-plane block is declared, not zero by default | ENFORCED | B:334 |
| D4 the joint covariance of both amplitudes is propagated to the ratio | ENFORCED | B:338, B:340 |
| D5 the cross term carries the correct weighting | ENFORCED | B:340 |
| D6 magnitude and phase come through the polar form, never from the diagonal entries | ENFORCED | B:342 |
| D7 the two contributions are added only where the cross-covariance vanishes, and that condition is stated | ENFORCED | B:344, and item 7 at B:322 |
| D8 the pseudo-covariance is not silently assumed away | ENFORCED | B:336 reads "`P = 0` is CIRCULARITY: it is a property of the noise, it must be stated where it is used" |
| D9 the scalar form is refused as a shape, not merely supplemented | ENFORCED | B:330 reads "the isotropic special case", B:332 reads "`Sigma_G = sigma^2 I` is the special case and must be declared as one"; B:290 for the arm requirement, and A:72 gives the reason |

### E. Evidence and architecture

| Sub-point | Verdict | Evidence |
|---|---|---|
| E1 the route is architecture C only, and the one-way ratio is a separate capability | ENFORCED | B:62, B:400, B:79 to B:83 |
| E2 the three-or-more-plane route is deferred with its own specification and its own gate | ENFORCED | B:88, B:90, B:92 |
| E3 the frozen ports surface is not edited, and C12 gets its own lossy implementation | ENFORCED | B:166, B:258, B:406 |
| E4 the grade ceiling is grade 2 | ENFORCED | B:274 reads "The tree reaches GRADE 2 and no higher." |
| E5 grade 2 is not a physical validation, and grade 3 is out of reach here | ENFORCED | B:272, B:274, B:404 |
| E6 the alpha = 0 equivalence is an arm requirement on declared well-conditioned fixtures | ENFORCED | B:172, B:406 |

No sub-point above is a pass; each records that a requirement is present in the text and is checkable at a named line.

## 3. Status of the gates, and a correction to the acceptance list as stated to the agent

| Gate | Status word | What that word means | Recorded as missing |
|---|---|---|---|
| C7 | UNPASSED | the admissibility repair is accepted and the gate is not discharged by it | an independently supported uncertainty supplier for actual source records, and C8 discharged first, docs/analysis/c7_door_repair_report.md:385 to :388; no instrument-verified bar exists |
| C8 | NOT PASSED, audit grade CONDITIONAL TRUTH | the floor refusal is the correct result and stands; a floor is a bound, not a measurement of precision | a Gamma that is not self-generated |
| C11 | BUILT, INDEPENDENTLY AUDITED, NOT PASSED | the module exists and has been through an independent audit, and neither is a pass | an admitted record; five open questions carried at docs/design/c11_two_plane_acquisition_spec.md:261 to :269 |
| C12 | DESIGN ONLY, SPECIFICATION NOT FROZEN | a specification and a rulings cycle exist, and the specification has not been frozen | the reviewer's freeze ruling, and then implementation |
| gamma supplier | NO QUALIFIED SUPPLIER | every route considered so far produces a Gamma the tree cannot defend as measured | MEASURED for alpha, for beta and for the noise model, A:124 |

One fact underlies all five rows, and it is quoted rather than judged, from docs/design/te_rulings_v8.md:76: "No gate has passed. No measurement or physical capability is established."

### 3.1 The arithmetic behind the C11 row

The C11 row is not a verdict on a module's quality; it is a count of what exists. `emfit/two_plane_acquisition.py` is 631 lines, `tests/test_c11_two_plane_acquisition.py` is 1111 lines, and the arms number 53 by a count of `def test_`. The module has been through an independent read-only audit, and that audit's corrections are recorded at docs/design/c11_two_plane_acquisition_spec.md:219 to :247. Four limits in that record matter here.

First, guard 1 is order-sensitive and not set-valued (:223), so the surface check reads the committed tuple rather than a set. Second, guard 3 is a tripwire rather than a proof, and a `Z0` quoted to four significant figures escapes both of its windows (:225). Third, the component stage cannot fire, so the ordering claim covers five of the six stages the gate tests (:229). Fourth, three assertion sites were relabelled as fixture preconditions rather than deleted (:247).

The sign-off evidence that would matter for this row is an admitted record. None exists, and no reading of the module supplies one.

### 3.2 A correction to the acceptance list as it was stated to the agent

Five requirements were named to the agent: that the arms share one run, a common grid and time origin, the correct plane association, reproducible output and adequate provenance. That list does not exist anywhere in this tree.

Searches for "plane association" and "reproducible output" return no hit in any markdown or Python file, and "same run" occurs in measurement notes and scripts but never as an acceptance item.

The governing list is the six bullets at docs/design/te_rulings_v7b.md:17 to :22 together with the binding constraints at :23 to :40, enumerated as specification sections 6.1 to 6.6, with a refusal code set per bullet at docs/design/c11_two_plane_acquisition_spec.md:167 to :190. The mapping is this.

| Requirement as stated | Nearest recorded counterpart | Verdict |
|---|---|---|
| one run | no counterpart bullet; it is a property of the record provenance | no counterpart |
| common grid and time origin | exactly bullet three, with TIME_GRIDS_DIFFER, SKEW_IS_UNDECLARED, SKEW_IS_DECLARED_AND_UNCORRECTED | exact |
| correct plane association | bullets one and two, which require two distinct geometrically defined planes and the same measured field component at both | nearest equivalent |
| reproducible output | no counterpart bullet | no counterpart |
| adequate provenance | bullet six only, through BETA_MODEL_HAS_NO_PROVENANCE, and C11 question four | partial |

No requirement in that table is recorded as met, and this gate is not held open for want of a criterion but for want of an admitted record.

## 4. Findings this return raises, for the reviewer to rule on

Seven findings follow, F1 to F7. Each names the finding, its evidence and what it costs. None is resolved here; each is for the reviewer.

**F1 One of C11's open questions stays formally open while revision 2 treats its substance as answered.**
Evidence: B:389 still records that "the reviewer still has to ratify that reading", while B:260 and B:403 treat the reading as settled. A answers the substance in V9.1b at A:46 to A:50 and never names C11's question.
Cost: formally open, substantively closed; one line from the reviewer closes it.

**F2 The ruling document cites the reviewed document by path and length, and both have moved.**
Evidence: A's front matter names 378 lines at 48592cc, and the file on disk is 444 lines at 361e39a.
Cost: a later reader who follows the citation to the path reads a different text than the one that was ruled on.

**F3 V9.1's heading reads as an instruction to retract the docstring claim, while its own body rules that claim correct.**
Evidence: the heading at A:38 reads "retract the docstring claim", the body at A:38 to A:44 keeps it as "What survives, and is accepted", and section 6 of A forbids any change to `emfit/ports.py`. Revision 2 resolves the tension by retracting its own criticism at B:250, which reads "RETRACTED (`V9.1`)".
Cost: the resolution is the agent's reading of the return, not the return's own words, and it should be ratified.

**F4 The five-item acceptance list as stated to the agent has no counterpart in this tree.**
Evidence and mapping: section 3.2 above.

**F5 The supplier contract states a type explicitly on two of its five items.**
Evidence: B:184 to B:188.
Cost: three of five components are typed implicitly, and a frozen specification cannot leave the type of a declared input to inference.

**F6 The overlap rule has no worked cases.**
Evidence: B:192 and B:362 state the rule and the code, and no positive independent instance and no negative overlapping instance exists anywhere in B.
Cost: the rule is testable in principle and untested in fact, so two fixtures belong in the frozen specification.

**F7 No single census tracks C1 to C12.**
Evidence: docs/analysis/capability_map_v1.md runs C1 at :59 to C10 at :68 with no C11 row and no C12 row, and its C7 row at :65 and C8 row at :66 still read NOT BUILT although `emfit/terminated_source.py` and `emfit/source_reflection.py` exist, as recorded at docs/handover/status_defect_register.md:34.
Cost: a reader who takes the map as the census is misled about two gates and cannot see two others at all.

## 5. What a freeze would have to settle

Seven items follow. Each is a question a freeze would have to settle; none is settled here.

1. The reading of V9.1 resolved at F3, so that the status is the return's words and not the agent's inference.
2. C11's open question closed formally at F1, or left open in writing.
3. Whether the seven-item report shape at B:314 to B:322, and the chain at B:326 to B:346, are frozen as written.
4. Whether the nine refusal codes at B:354 to B:362 are frozen, noting that three of them cannot be exercised without a supplier and so need fixtures rather than code.
5. The two worked lineage cases required in the specification at F6.
6. The three untyped supplier components typed at F5.
7. The grade ceiling language at B:274, which reads "The tree reaches GRADE 2 and no higher.", confirmed, with no arm at grade one or grade two reportable as a physical validation.

## Provenance

| Item | Value |
|---|---|
| Documents read | docs/design/te_rulings_v9.md (126 lines) and docs/handover/te_review_v9_request.md (444 lines), both at 361e39a |
| Prior rulings consulted | docs/design/te_rulings_v8.md, docs/design/te_rulings_v7b.md |
| Other files read | docs/design/c11_two_plane_acquisition_spec.md, docs/analysis/c7_door_repair_report.md, docs/analysis/capability_map_v1.md, docs/handover/status_defect_register.md, emfit/terminated_source.py, emfit/source_reflection.py, emfit/ports.py |
| Method | every line number cited was read at that line during this pass, and every quotation was copied from the line it is attributed to |
| Scope | no gate state is tested here, because a document cannot pass a gate |

This return offers evidence and a status table; the ruling on whether revision 2 may be frozen is not made here.
