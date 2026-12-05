# Engineer brief -- 5 December 2026

**Branch:** `sparams/one-port-contract`, tip `1a29a78`. **Window covered:** 2026-12-04 11:30 to 2026-12-05 16:10.
**Written for:** a system engineer arriving cold, who has a file reader and no history, and who should be able to check every sentence here against a file without trusting this one.

Every claim below names the file and the line it came from. Where two files disagree, both are given and neither is picked. Where this brief states a number, the number is a count of something in the tree or a figure pasted from a file that is in the tree. There are no measured quantities in it: no measurement was produced in this window, and nothing in this window is a physical measurement.

## 1. The state of play, in one paragraph

The window carried two fronts and neither produced a measurement. **C11**, the two-plane acquisition capability, is **built and NOT PASSED**: a module of 631 lines and a test file of 1111 lines carrying 53 arms, with no admitted record to run it on, which is the whole of why it cannot move (`docs/design/c11_two_plane_acquisition_spec.md:5`, `:10`, `:11`). **C12**, forward and backward separation, exists as a **design package in its fourth revision, 623 lines, with no module, no test file, no admitted record and no gate in a passed state** (`docs/handover/te_review_v9_request.md:5`, `:24`). The exchange around it ran three legs in the window: a ruling on revision 1 that sent it back for correction (`docs/design/te_rulings_v9.md:13`), a conformance return against that ruling (`docs/handover/te_conformance_v9_return.md:7`), and a ruling on revision 2 that accepted seven findings, closed one C11 question, and required one final narrowly scoped revision (`docs/design/te_rulings_v10.md:15`, `:23`). Revision 4 is that return, and what it asks for is not another ruling but the freeze decision on C12's specification (`te_review_v9_request.md:545`). The one thing that blocks everything downstream is not theory and not code: **nothing in the tree can supply the propagation constant**, and the supplier contract now exists while nothing satisfies it (`te_rulings_v10.md:220`, cited at `te_review_v9_request.md:570`).

## 2. What this report covers, and what it does not

It covers the twelve gates C1 to C12 as the tree states them, the C11 build and its correction record, the six questions C12 answers, the two rulings and what was conceded in them, the one correction that took three passes to land, and the documentation machinery that is meant to keep the rest honest. It is written to be read top to bottom in about twenty minutes and then used as an index.

It does not report a measurement, a gate outcome, a fitted parameter or a performance figure, because none exists in this window. It does not restate the earlier work: the propagation story in `docs/report/ENGINEER_BRIEF_20261130.md` still stands as written, including the numbers in its section 1, and nothing here revises them. It does not choose between sources that disagree, and it does not supersede any ruling, specification or census entry.

Three kinds of file carry what follows, and they are not equally strong. The rulings are somebody else's decision, and the tree holds copies of them rather than the originals: the second ruling's own header says so in one line, "Authority: The theory engineer's own copy. This file is a record of it, not the ruling itself." (`docs/design/te_rulings_v10.md:5` to `:10`). Our own documents are descriptions of work, and a description can be stronger than the thing described. Code and its check script are the only artefacts in the tree that can be run, and even they only show that the code does what the code does.

If you find a disagreement this brief did not report, the useful move is to record both sides rather than to reconcile them quietly. The census takes that position explicitly for the one gap it could not close, and says that no document reconciles it (`docs/analysis/capability_census.md:265`, `:280`).

## 3. The gate programme, as the tree states it

Three columns, because a fourth would invite the reading that these rows are graded. The middle column is the gate name as the census carries it; the right column is **copied verbatim** from the gate-acceptance column of the capability census in the request document (`docs/handover/te_review_v9_request.md:553` to `:564`), with nothing paraphrased and nothing reordered.

| gate | what it measures | gate-acceptance state, copied verbatim |
|---|---|---|
| C1 | Synchronised V and I at one station plane | NOT PASSED, global statement only, no per-gate row exists |
| C2 | Modal impedance: definition, cross-section, and sensitivity | NOT PASSED, global statement only, no per-gate row exists |
| C3 | Local wave separation against a KNOWN synthetic Gamma | NOT PASSED, global statement only, no per-gate row exists |
| C4 | Phase precision, bias and uncertainty reported apart | NOT PASSED, global statement only, no per-gate row exists |
| C5 | Settle and record-length criterion | NOT PASSED, global statement only, no per-gate row exists |
| C6 | Propagation-constant qualification (Level 2 prerequisite only) | NOT PASSED, global statement only, no per-gate row exists |
| C7 | Opt-in terminated-port source with a defensible R_src | UNPASSED |
| C8 | Direct measurement of source reflection at the port plane | NOT PASSED |
| C9 | PEC control re-pass under the NEW instrument | NOT PASSED, global statement only, no per-gate row exists |
| C10 | PML validation | NOT PASSED, global statement only, no per-gate row exists |
| C11 | Two-plane single-field acquisition | NOT PASSED |
| C12 | Forward and backward separation from an admitted two-plane record | DESIGN ONLY, SPEC NOT FROZEN |

The gate names above the fold come from the census's own names-and-anchors table for C1 to C6 (`docs/analysis/capability_census.md:30` to `:35`) and from its later sections for C7 to C12 (`:226`, `:247`, `:261`, `:271`, `:285`, `:300`). Four footnotes belong to this table, and they are footnotes rather than choices:

1. **Eight of the twelve rows carry a general statement rather than a per-gate record.** C1 to C6 and C9 to C10 have no per-gate row anywhere, which the cell says in its own words. That is not the same claim as the one carried by a gate whose cell names a single state, and the two should not be read as equal evidence.
2. **C9 and C10 are a documented gap, not a state.** No ruling document states a C9 or C10 state; `capability_map_v1.md:69` and `:70` say PARTIAL while `docs/analysis/v7_assignment_report.md:1168` and `:1169` say NOT BUILT, and the census records both with the note that no document reconciles them (`capability_census.md:265`, `:280`). This brief reports both and reconciles neither.
3. **C12's wording differs slightly between two files that mean the same thing.** The request's census cell reads `DESIGN ONLY, SPEC NOT FROZEN`; the capability census reads `DESIGN ONLY; SPECIFICATION NOT FROZEN.` and attributes it to `docs/design/te_rulings_v10.md:219` (`capability_census.md:305`). The table above copies the request's cell because the table is a copy of the request's census. The difference is punctuation and abbreviation, and reading it as a substantive disagreement would be over-reading.
4. **The map is stale and the census says so.** `capability_map_v1.md` is headed "Code state at c43e034" and dated 2026-12-02 23:31, which is before this window (`te_review_v9_request.md:566` to `:570`). Anything read from it should be treated as a snapshot of an older tip.

**No row above is a pass, and the census says that in one sentence of its own** (`te_review_v9_request.md:566` to `:570`).

Two things about the table's shape are deliberate. The states in the right-hand column are three different kinds of sentence and they do not add up to a score: one describes the absence of a per-gate record, one is a single word, and one is a statement about a design document rather than about a capability. Counting them, averaging them or ranking the gates by them would be a category error. And the census row that carries each gate has more columns than this brief shows, including an evidence-grade column that the census explains is empty by construction, because no document in the tree assigns an evidence grade (`:566`). A reader who wants the full row should read it in the source rather than infer it from this three-column copy.

## 4. C11: built, reviewed, and corrected in the open

C11's scope is narrow on purpose and the specification's scope paragraph is worth reading before the code: C11 is an admittance contract on a record. It performs no inversion, forms no Z0 and no Gamma, does not estimate alpha or beta from the record, does not split forward from backward, and does not discharge C1 or C7 (`docs/design/c11_two_plane_acquisition_spec.md:16` to `:19`). The split into forward and backward is C12's job, and keeping the two apart is what lets C11 be reviewed without waiting for C12.

The build is a module of 631 lines (`:10`) and a test file of 1111 lines carrying 53 arms (`:11`). An independent read-only review compared the shipped guards against the five items the specification promised, and found them weaker in five places; the corrections were made in the open and are recorded where the guards are, not in a changelog (`:217` to `:229`). Three of the five are instructive to anyone who writes guards:

- **A guard that tested a set was written as an ordering.** Guard 1 is a tuple equality against the frozen surface rather than a set-valued comparison, so the property it proves is narrower than the one its name suggests, and the specification now says which it is (`:217` to `:229`, item 1).
- **A guard that walked imports had two holes.** A relative import landed on an inert sentinel, and `__import__("numpy.linalg")` was invisible to a walk over Import nodes (`:217` to `:229`, item 2).
- **A guard with a numeric window is a tripwire, and the file now says so.** Guard 3 accepts an absolute difference within `1e-12` or a relative one within `1e-6` of Z0; the known limit is at 376.7 and 377.0, where the first sits `8.0e-5` relative away and the second `7.2e-4` away, and the specification's own phrase for the result is "a tripwire and not a proof" (`c11_two_plane_acquisition_spec.md:217` to `:229`, item 3; the two relative distances are restated at `te_review_v9_request.md:568`).

The response to that review was not a patch to the guards alone. Five positive controls were added, one per guard, each substituting a mutated module source, asserting the mutation actually landed, asserting the expected failure, and asserting the live source was restored -- because, in the specification's words, "a guard that cannot fail is not evidence but decoration" (`c11_two_plane_acquisition_spec.md:231`).

**What C11 still cannot show, stated by C11.** The component stage cannot fire through the public path, so the ordering claim covers five admission stages and not six (`:229`). Three assertion sites are fixture preconditions, labelled as such in the source and listed in the notes as vacuous by design (`te_review_v9_request.md:568`). Guard 5 does not defeat deliberate evasion: `getattr(np.linalg, "solve")(...)` walks past both of its lists (`:568`).

Those four limitations were not left in the specification to be discovered. The design package carries them into its own census entry for C11, in the row's blocking column rather than in a footnote to it (`te_review_v9_request.md:563`, `:568`). That is the right direction of travel: a limitation recorded only where the builder can see it is a limitation nobody downstream will find.

**A count that moved, and is worth knowing about.** The specification's arm count is 53, and the sentence stating it records that it read 52 until it was corrected against a collection of the test file (`c11_two_plane_acquisition_spec.md:249`). The commit subject that landed the module names a lower count again. Read the test file, not any of the three sentences, if the number matters.

Five questions were left open at the end of the specification, and one of them has since closed. Q1 asks whether derived and supplied separation can be kept apart, Q3 what the amplification expression is, Q4 what provenance a length uncertainty may carry, and Q5 whether `separation_m` is a field at all (`c11_two_plane_acquisition_spec.md:261` to `:269`); Q2 asked which resolvability limit applies and is closed against `te_rulings_v10.md` (`:263`).

## 5. C12: the six-question package

C12 is defined in one sentence: from an admitted two-plane record and an independently qualified propagation constant, recover A+ and A- and hence a local voltage-wave ratio (`te_review_v9_request.md:58`). The package answers six questions against that definition, and the state column below is copied from its own summary table (`:45` to `:50`).

| question | what the package says | state copied verbatim |
|---|---|---|
| 1. Which route? | Architecture C only, not both routes | PROPOSED |
| 2. The equations | `A+ = (v1 b - v2)/(b - a)`, `A- = (v2 - v1 a)/(b - a)`, with `b - a = 2 sinh(gd)` | DETERMINED |
| 3. What supplies alpha and beta | A supplier interface specified as a five-item contract; nothing in the tree satisfies it, so availability is open and blocking | ANSWERED AS A REQUIREMENT |
| 4. Conditioning | `kappa` bounded by a declared K, with the band set by the requirement at the low edge | DETERMINED |
| 5. Synthetic truth tests | Three grades, of which the tree reaches grade 2 and that only as a ceiling; five mutations proposed, one of which is vacuous unless written as an inequality | PROPOSED |
| 6. Uncertainty propagation | Two contributions reported separately and never merged, `dA = M^-1 dv + (dM^-1/dG) v dG`, with gamma carried as a covariance | DETERMINED in structure, OPEN in inputs |

Two of those rows deserve a sentence more than the table gives them. **Question 3 is the one that stops the programme**, and the shape of the answer is the honest part: it was not answered with a model but with a requirement, and a requirement exposes that the supplier is missing rather than hiding it (`:47`, `:578` to `:585`, the V9.5 row). **Question 5 carries a ceiling rather than a result**, and the request says so in words that survive being read aloud: a C12 that were green at grade 2 would still be unpassed, since grade 2 is a software fact about a module and never a statement about the line (`:380` to `:392`). The design's own count of what it has achieved at any grade is zero: no C12 module, no C12 test file and no graded arm (`:392`).

The five-mutation proposal is the part of the package most worth stealing for other work, because four of the five leave a self-consistent record whose residual sits at the floor, so each mutation is paired with the check that must catch it rather than with the residual (`:398` to `:410`). The vacuity example is exact: an arm asserting only that a pair comes back to `1e-12` passes when the test's own generator silently drops `alpha`, and the bar has to be an inequality for that to be catchable at all (`:398`).

**Question 2 is one line of algebra and one substantive consequence.** The equations are two-by-two and unremarkable until the determinant is written: `b - a = 2 sinh(gd)`, which is zero at `beta d = n pi` only when `alpha` is zero (`:125`). That single fact is why the lossless closed form cannot be treated as authority for a band, and it is the correction V9.1c records.

**Question 4 in one pasted table.** At `x = pi/4` the two conditioning figures read `2.41421` and `1.30656`, and the point of the pair is that they measure different things: one bounds a relative error and the other an absolute one, so a budget has to say which it is bounding (`:324` to `:330`). The band at `K = 1 + sqrt(2)` inverts to exactly `[pi/4, 3pi/4]`, and with the tree's declared `12.0e-3` m separation it runs from `3.1228381e+09` Hz to `9.3685143e+09` Hz, with the declared `5.83e+09` Hz carrier inside it at `kappa = 1.1104153` (`:338`). The table those numbers come from has five positive controls behind it, which print a single line when all five pass (`:336`); they are arithmetic checks on a model and not a measurement.

## 6. The theory exchange: what was conceded, what was pushed back

Three documents and two rulings in the window. The first ruling reviews revision 1 at `48592cc`, 378 lines (`docs/design/te_rulings_v9.md:6`), and its verdict is blunt in both directions: the architecture is accepted, most of the design is accepted, implementation does not start, and the package goes back for correction on five points (`:13`). The second ruling reviews revision 2 at `361e39a`, 444 lines, as returned in our conformance document (`docs/design/te_rulings_v10.md:5` to `:10`), ratifies our reading of two clauses, closes the outstanding C11 question, accepts seven findings, and requires one final narrowly scoped revision (`:15` to `:23`).

**Conceded.** Five numbered items, all applied in revision 2 and logged (`te_review_v9_request.md:578` to `:585`). The grade-2 ceiling claim was withdrawn and demoted to a recommendation (`:578`, V9.1). Both band edges are computed numerically on the actual matrix at alpha above zero rather than from the lossless closed form (`:579`, V9.1b). The lossless closed form does not survive loss, and the document now says which case it covers (`:580`, V9.1c). The supplier was raised from four items to five, with lineage as a set of source-record identities carrying a derivation class rather than a free-text provenance (`:581`, V9.2). The relative `kappa` budget is frozen with no default, the absolute `1/sigma_min` is reported beside it, and uncertainty is carried on the absolute scale with a full covariance (`:582`, V9.3).

**Pushed back, and lost one of them.** RQ4 was returned for correction, and the correction was to us: the docstring's "eighth of a guide wavelength" was correct and no correction was requested for it, while our own grade claim was demoted (`:522` to `:528`; `te_rulings_v9.md:38`, `:48`, `:54`). On the covariance, the structure was accepted and the covariance returned (`:527`, RQ6), which produced section 7.1 and is the subject of the next section. The rest of the rulings accepted the architecture, the equations and the conditioning as proposed, with additions (`:531`).

**Found by us, not by a reviewer, and logged as such.** Four entries in the revision log belong to nobody's finding. A numerical bound contradicted its own derivation twelve lines above it. One non-ASCII byte pair corrupted the symbol `A_hat+`, and the log's own summary of the fix is that "the document is now ASCII throughout, with zero em dashes" (`:578` to `:585`). The check script the document had claimed since revision 1 was not in the tree, and now is, at `scripts/check_te_review_v9.py` (`:605`). And an arm count that had read 52 was corrected to 53 against a collection of the test file (`c11_two_plane_acquisition_spec.md:249`).

That last group is the useful pattern in this window, and it repeats: a documentation claim being stronger than the artefact behind it, caught by looking at the artefact. The commit that added the honest description of the verifier names the pattern in its own subject line.

**One bookkeeping rule that saves an afternoon.** Four numbering schemes are in play at once -- R1 to R4 for the early rulings, RQ1 to RQ8 for the requests, V9.1 to V9.5 for the returned clauses, and F1 to F7 for the findings -- and the conformance return says to keep them apart and to "cite the commit, not the path alone, when quoting what A reviewed" (`docs/handover/te_conformance_v9_return.md:30`). The reason is that the request document has been through four revisions, so a path plus a line number identifies a moving target unless the revision is named as well.

## 7. Worked example: the cross-covariance correction

This one took three passes and is the clearest case in the window of a plausible check being wrong in a way that would have hidden a real failure.

**The set-up.** C12's uncertainty has two contributions. The data term comes from the record and falls as more of the record is averaged; the gamma term comes from the supplied propagation constant and does not fall at all, being a property of an input rather than of a measurement (`te_review_v9_request.md:418`). Revision 2 said they are added when they are independent. Revision 3 was told, correctly, that independence is not the condition, and the correction landed in revision 4 as section 7.1(g) (`:444`, `:462` to `:464`).

**The correction, in the document's own words.** The two contributions are added only when their cross-covariance is zero, and `independence_basis` is the field that states whether that has been shown. With `C` the declared `2 n_freq` square cross-covariance, the combined object is `Sigma_1 + Sigma_2 + C + C^T`, the two cross terms appearing separately because `C` is a cross-covariance and is in general neither symmetric nor equal to its transpose. That sum is the covariance of the sum only when the joint block matrix `[[Sigma_1, C], [C^T, Sigma_2]]` is positive semi-definite, and that condition constrains the pair and not `C` alone: `C` need not be symmetric, need not be positive semi-definite, and may carry a negative diagonal entry, so a check demanding those properties of `C` would refuse genuine cross-covariances as malformed (`:462` to `:464`).

**Why the naive check is the dangerous one.** A validator written by someone reading "covariance" and thinking "statistics" would demand that `C` be symmetric and positive semi-definite. That check is strict in appearance and wrong in effect: it rejects the honest cases and accepts only the degenerate symmetric ones, which are precisely the cases where the cross term carries no directional information. The correct check is on the block, and it is a check on a pair. The document states the typing rule that follows from this: `cross_covariance` is typed by shape, order and finiteness alone, and nothing else is asserted about it (`:270`; landing recorded at `:611` to `:621`, correction 2).

**Worked, because the document carries fixtures rather than prose.** Three lineages are worked end to end (`:292` to `:305`), and the three differ in exactly one field each so that the field's job cannot be misread:

| fixture | identity intersection and declared basis | combined figure | disposition |
|---|---|---|---|
| 1 | intersection empty, from `RECORD_IDS_DISJOINT_ONLY` | none issued | ADMITTED |
| 2 | intersection is one element, and the basis is `NOT_ESTABLISHED` | none issued, and no `A+` and no `A-` either | REFUSED on `GAMMA_LINEAGE_OVERLAPS_RECORD` |
| 3 | intersection empty, from `SHARED_CHANNELS_DECLARED_DISJOINT` over all five channels | `Sigma_1 + Sigma_2 + C + C^T`, with `C` zero in the base form | ADMITTED |

Fixture 1 is admitted and issues no combined figure, because an empty record-identity intersection proves only that no listed source-record is shared, while the supplier names the same synthetic generator the inversion's own record comes from -- and a shared generator is one of the five channels that must be shown disjoint (`:294`). Fixture 2 is refused independently by two states: the lineage intersects the record, which raises `GAMMA_LINEAGE_OVERLAPS_RECORD`, and the basis is `NOT_ESTABLISHED`, so no combined figure could issue even with an empty intersection (`:296`). Fixture 3 differs from fixture 1 only in the basis, declares all five channels disjoint -- `CALIBRATION`, `CLOCK_OR_REFERENCE`, `GENERATOR`, `MODEL_CLASS`, `UPSTREAM_RECORD` -- and is the only one of the three that issues a combined figure (`:298`).

**The pass that failed.** Revision 3 read fixture 1 as authorising the sum. It does not, and the request now says so where the fixture is, not in a changelog: an empty intersection establishes exactly one thing, and a shared generator is one of the channels that must be shown disjoint before anything is added (`:294`). The same fixture now carries a `CROSS_COVARIANCE_DECLARED` variant for the honest case where a shared channel cannot be excluded, and that variant reports the same three-term sum with `C` supplied (`:298`).

**The identity that makes the set operation possible.** A record identity is computed rather than written: the prefix `rec-` followed by 32 hex characters of a SHA-256 over six admission fields, with lineage identities living in two spaces that cannot intersect by construction (`:274`; landing recorded at `:611` to `:621`, correction 2). That is what turns the circularity check into a set operation instead of a test on a provenance string, and the document is explicit that the set operation is the test for the refusal rather than a proof of independence (`:308`).

**What may not be claimed about any of it.** None of the three fixtures can be executed today: there is no lineage field, no record identity, no independence basis, no gamma object and no refusal code in the tree, so all three are worked examples in a specification and not an arm count (`:308`).

## 8. The documentation spine

Four documents carry the weight, and the machinery between them is the part a stranger should check first, because it is the part that says how little the rest can be trusted.

**The request document has four revisions, and each revision's identity is recorded outside it** (`te_review_v9_request.md:19` to `:24`; `docs/handover/te_review_v9_request.manifest`):

| revision | commit | lines | identity as recorded |
|---|---|---|---|
| 1 | 48592cc | 378 | digest recorded from the host at 2026-12-05: `35ccfe1d9bcb144610eeb94fb84e5e1ac354b793cad06166456d2b10d1fd8aa7` |
| 2 | 361e39a | 444 | `a3bc1611df85c61b1407773af4a8f1b9018aff2b027fba0a2a3f8ba864fc3138` |
| 3 | d4b0f5d | 573 | `71d2a00a6a037ec35bfaa7ba2c3b50c374bebda327d0553aee1df749f5a16aa5` |
| 4 | c65e224 | 623 | `6902ae5673950ade8513c38ca606251950117edb86a7ebf8a32a05ce00bcf101` |

**Why the identity lives in a separate file.** A document cannot carry a digest of its own bytes, and a commit hash cannot be written before the commit exists, so the request carries no identity of its own and the manifest is written from the committed bytes immediately after the commit that adds a revision (`te_review_v9_request.md:26`; manifest, prose paragraph). The manifest also records that revision 3 spans three commits, `52ec0c9`, `8c2c1f7` and `d4b0f5d`, and that the row names the tip; an earlier attempt to name a commit inside the document had named the one carrying the payload rather than the one finishing the revision (`te_review_v9_request.md:26`). All four digests are now verified on the operator's host rather than inherited (manifest, prose paragraph): revision 1's was supplied by the operator's host run on 2026-12-05 and written into the manifest cell, so the table above and the manifest now agree.

**The pointer rule, which is the same rule as the numbering rule.** The revision log's pointers were re-expressed as a section plus a quoted fragment, because three insertions had moved every line number the table carried, and the document's own reason is the one to keep: "a citation that drifts is not a citation" (`:605`). Any anchor in this tree that names a line of a document under live revision should be read as naming a line of a named revision, or not trusted.

**The census, and the citation convention that makes it checkable.** `docs/analysis/capability_census.md` is 373 lines and its convention is stated in one sentence near the top: bare line anchors are read against the document last named in full, which in the C12 entries is the TE review request, and every anchor to that document names a line of revision 4, the 623-line revision, and none is to be read against an earlier revision of it (`:13` to `:20`). That sentence exists because the request has been through four revisions of different lengths, and an anchor to `:470` means nothing unless the revision is fixed. The census's column set follows the ruling that requires it (`:15`, citing `te_rulings_v10.md:125`), and its six columns are defined at (`:16` to `:18`, and the column definition it follows at `docs/design/te_rulings_v10.md:133` to `:138`).

**The check script, and what it does not do.** `scripts/check_te_review_v9.py` is 1134 lines and runs 21 checks, one per property the revision log claims (`te_review_v9_request.md:605`, `:623`). It locates every anchor by heading or cell pattern and never by line number, which is the only reason it survived four revisions of shifting lines (`:623`). Run at this tip it reports `SUMMARY: 21 checks, 0 failed` and exits 0. The properties it covers are concrete enough to name a few: that the document is ASCII (`scripts/check_te_review_v9.py:222`), that the version table and the manifest agree (`:616`, `:675`), that the cross-covariance is typed by shape and the joint block is present (`:833`), and that no gate cell carries either of the two status words it must never carry (`:953`).

What that means is bounded and should be said plainly: the script checks that the document's text carries the properties the document says it carries. It does not check that the document is right, and a document can be internally consistent and wrong. Its last check is the one most worth knowing about -- that no row of the census reads as a pass, its gate-acceptance column carrying neither of the two status words it must never carry, in any of the twelve (`te_review_v9_request.md:623`).

**One structural rule the spine depends on.** Three states are kept apart and the separation is not decorative: built, independently reviewed, and passed, with C11 sitting in the first two and not the third at the same time (`te_review_v9_request.md:570`). Any sentence anywhere in the tree that collapses two of the three should be treated as an error until shown otherwise.

**One hole in the spine, recorded where it is.** The review that produced revision 3's seven corrections is not in the tree, so revision 4 records each correction by its content and by where it landed, and quotes no wording, on the ground that a quotation would need a document to quote from (`:609`). That is the honest way to handle a missing source, and it is also the reason this brief's section 12 asks for the file.

## 9. What we refuse to claim

1. That any gate in this programme has reached a pass. None has, and the census says a document cannot produce one (`te_review_v9_request.md:535`).
2. That C11 inherits anything to C12. C11 is built and independently reviewed and is NOT PASSED, so nothing downstream inherits a pass from it (`te_review_v9_request.md:540`).
3. That grade 2 is a result. It is a ceiling on what a software-only test can reach, and a C12 green at grade 2 would still be unpassed (`te_review_v9_request.md:392`).
4. That a synthetic gamma can be read as a physical input. A synthetic can qualify software behaviour; it cannot turn a conditional calculation into a measured physical result (`te_rulings_v10.md:251` to `:262`).
5. That the guards prove the property they are named for. One of them is a tripwire by its own description, one is evadable by construction, and the ordering claim covers five stages rather than six (`c11_two_plane_acquisition_spec.md:229`; `te_review_v9_request.md:568`).
6. That the 21 checks make the document correct. They make it consistent with what it claims about itself, which is a weaker thing (`te_review_v9_request.md:623`).
7. That the three lineage fixtures are executable. They are worked examples in a specification with no types behind them in the tree (`te_review_v9_request.md:308`).

## 10. Reading order

Eight files, in this order, one line each on why.

1. `docs/analysis/capability_census.md` -- the twelve gates and their states, and the citation convention that tells you which revision its anchors mean.
2. `docs/handover/te_review_v9_request.md:547` -- section 13 alone: the census table this brief's section 3 copies, and the three-states paragraph at `:570` that goes with it.
3. `docs/handover/te_review_v9_request.md:39` -- sections 0 to 2 for the six-question package and the one-sentence definition of C12.
4. `docs/design/c11_two_plane_acquisition_spec.md:5` -- C11's status line, then its scope paragraph at `:16`, before any of its code.
5. `docs/design/c11_two_plane_acquisition_spec.md:217` -- the conformance corrections and the positive controls, which is the honest part of that document.
6. `docs/design/te_rulings_v9.md:13` -- the first ruling's verdict and its five numbered items, which is where the concessions came from.
7. `docs/design/te_rulings_v10.md:15` -- the second ruling's verdict and, at `:251`, the sequence that follows the freeze decision.
8. `docs/handover/te_review_v9_request.md:444` -- section 7.1, the covariance contract, together with `:290` for the three fixtures that make it checkable.

Optional ninth, for anyone who wants to see the machinery from the inside: `scripts/check_te_review_v9.py`, which is 1134 lines and reads faster than that suggests because 21 functions each carry one property.

## 11. The next three moves

Each has a completion test a stranger can run without asking us anything. The order is the ruling's, not ours: freeze the specification, decide the supplier route, then implement and qualify, with C11 sign-off completed separately and on its own terms (`te_rulings_v10.md:257` to `:262`).

**Move 1: get the freeze decision on C12's specification.** The document is at revision 4 at `c65e224` and asks for a decision rather than a ruling (`te_review_v9_request.md:545`). *Completion test:* a ruling document exists in the tree whose header names revision 4 at `c65e224`, or a return exists that names the corrections it requires; either way, `ls emfit/` shows no `two_plane_separation.py` and the tree still holds no C12 test file. Absence of a module is the test that the decision has not been run ahead of itself.

**Move 2: make an explicit gamma-supplier route decision.** This is item 2 of the ruling's own sequence, and it is the binding constraint: the five-item contract exists and nothing in the tree satisfies it (`te_rulings_v10.md:257` to `:262`; `:220`). *Completion test:* either a supplier exists whose declared object carries the five items and a `2 n_freq` covariance of the product `G = g d`, or a route is written down that names where the qualified constant will come from. A document that says "TBD" is not the test passing.

**Move 3: complete C11 sign-off separately, on a record that can be admitted.** C11's block is not code and not review: there is no admitted record (`c11_two_plane_acquisition_spec.md:5`). *Completion test:* a record exists in the tree with an identity of the `rec-` form the request describes, six admission fields, and an admitted disposition, and C11's status line changes from NOT PASSED with a named record rather than with a plan.

## 12. Three things we need from the operator

1. **Supply the revision-3 review.** Revision 4 records the seven required corrections by content because the review itself is not in the tree, and says why it quotes no wording: "a quotation would need a document to quote from" (`te_review_v9_request.md:609`). The corrections are therefore checkable against our description of them and not against the reviewer's words, which is a weaker position than it looks. One file in `docs/design/` or `docs/handover/` closes it.
2. **Confirm the wording in section 13's gate-acceptance column.** C7's cell reads `UNPASSED` while eight other rows read `NOT PASSED` (`te_review_v9_request.md:559` against `:553` to `:562`). The two are probably the same state written twice, and this brief does not assert that they are. A one-line confirmation either way, and section 3 of this brief can carry the reading rather than the ambiguity.
3. **Nothing else is blocking.** The remaining open items are known, owned and recorded: the four C11 questions still open (`c11_two_plane_acquisition_spec.md:261` to `:269`), the C9 and C10 gap that no document reconciles (`capability_census.md:265`, `:280`), and the staleness of `capability_map_v1.md` (`te_review_v9_request.md:566` to `:570`). None of the three is waiting on a decision from an operator, and none of them is hidden.
