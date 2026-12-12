# Onboarding engineer questions answered - 2026-12-12 (outgoing orchestrator)

| Field | Value |
| --- | --- |
| Title | Onboarding engineer questions answered - 2026-12-12 (outgoing orchestrator) |
| Author | outgoing orchestrator (session ending 2026-12-12) |
| Date | 2026-12-12 |
| Baseline | repository at commit 58f6c26 on branch sparams/one-port-contract |
| Supersedes | nothing; first answers document |
| Status | ANSWERS TO HANDOFF QUESTIONS, NOT A GOVERNANCE DOCUMENT; where these answers and a ruling disagree, the ruling governs |

Discipline used throughout: each answer is tagged ANSWERED (verified against a file in this repo), DERIVED (worked out here from repo numbers, not quoted from a source), RECOMMENDATION (my judgement, not a ruling), or GAP (I do not have this in working state and will not guess).

## ANSWER 0: EXECUTION ENVIRONMENT (the thing only the orchestrator can answer)
Tag: ANSWERED.
- There is no shell you drive directly. You operate through the workspace tools: reads and searches, a Worker that executes bash inside a container, and Git tools held by the orchestrator.
- Container envelope: 512 MiB memory. Python tests need PYTHONPATH=build/cpp. A test command that works: timeout 300 python3 -m pytest <file> -o addopts="" -o timeout=0 -q ; exit code 124 means STALLED, not failed.
- git: NO git binary in the containers. The orchestrator holds the git tools and has been committing throughout; every git call reports execution_mode: containerized. So the old workflow "ask the user to run git on the host and paste back" is NOT current for repository operations. Correction to your question 10 on that point.
- git_read show_file takes `path`, not `file_path`, and `source` = working | committed, with line_start/line_end. Use it to read a file's current bytes or its committed bytes.
- /tmp does not persist between separate container calls. Read, edit and verify inside one call.
- Long solves: run on the operator's host, started by the operator, restartable, with live progress the operator can watch. Workers have no host_bash. There is no active peeking at a running solve.
- Practical consequence for you: anything you want to run, you ask the Worker to run; anything you want committed, you ask the orchestrator; the operator is for host solves and relay of reviewer messages only.

## Q1 DUT measurement: banked loaded record vs new device row
Tag: RECOMMENDATION plus GAP.
- The decision is genuinely open and is recorded as open in the draft protocol v2 (section 11.1) with the theory reviewer as decider. I did not resolve it.
- GAP: I do not have the banked loaded record's path, commit, acquisition configuration, uncertainty, or C11/C12 admission status in working state. Do not take a provenance claim from me on this.
- RECOMMENDATION, with the reason that decides it rather than a preference: acquire a NEW device row. The ruling's R3 requires the reference plane to be declared independently of the measurements, fixed before acquisition, and never adjusted after results are seen. A record acquired before that declaration was made cannot satisfy "declared before acquisition" cleanly, whatever its quality. A new row acquired after the declaration sidesteps the argument entirely. Cost is in the draft's section 6.9 envelope terms and is not the constraint.
- What makes a new row admissible: it must be listed in the frozen matrix with flags, step count, cells, wall time and the analysis term it feeds (draft 6.1); it must terminate at an admitted interior shunt boundary, never at the far wall (draft 6.6); and its plane must be the declared one.

## Q2 Protocol v2 scope and naming
Tag: ANSWERED for scope, DERIVED for the naming set.
- Protocol v2 is the successor to the HOST MEASUREMENT CAMPAIGN protocol, i.e. docs/prereg/prereg_host_measurement_campaign_v1.md. It is not a successor to the computational identification work. The identifiability note (docs/prereg/prereg_host_measurement_campaign_v1_identifiability.md) is an ANALYSIS NOTE, not a protocol: it opens by saying no run was executed to produce it and no number in it is a measurement.
- Canonical names to use:
  - Campaign B = the host measurement campaign governed by prereg v1, comprising the ten ruled requests. It is explicitly NOT CLOSED by the ruling.
  - protocol v1 = docs/prereg/prereg_host_measurement_campaign_v1.md (621 lines).
  - protocol v2 = docs/prereg/prereg_host_measurement_campaign_v2.md (452 lines, commit 58f6c26, DRAFT, not frozen, not reviewed).
  - identifiability note = docs/prereg/prereg_host_measurement_campaign_v1_identifiability.md (1092 lines), analysis only.
  - run matrix = the table of acquisition rows. In v1 it is section 9.1 (rows M0 to M5). In the v2 draft it does NOT yet exist: section 6 is titled "Pairing of the run matrix with the analysis" but contains rules and no rows. Say "the v2 matrix is not yet drafted", not "the matrix is empty".
- Why the decisive-test note says "live host campaign": the probe itself is analysis only; the campaign it informs is the host one.

## Q3 TE round-3 request: status
Tag: ANSWERED.
- NOT SENT. As of this handoff no round-3 request exists. The intended contents are the five items you list, and I have drafted the request as a separate document in the same pass as this one; check for docs/design/te_request_2026_12_12_round3_offset_provenance.md. If it is not there, it was not produced and you should ask for it rather than assume.
- Reviewer: the theory reviewer (the TE seat above the orchestrator). Expected: a ruling on the five questions, delivered as a relayed message and then filed verbatim in docs/design/ following the filing precedent.
- Which of Appendix A's four unmet items must close before freeze: items 16 and 19 need the plane record of draft 3.6, which is an independent fixture record and not a TE decision; item 29 needs both the DUT decision (Q1) and a real matrix; item 30 is closed by the act of freezing and hashing and cannot be closed before it. So: Q1 and the matrix are the blockers I control, the plane record is the blocker that needs fixture data, and item 30 is procedural.

## Q4 Offset-provenance evidence and reproduction
Tag: ANSWERED for the citations (these were re-verified verbatim in the pass that produced the probe), DERIVED for the reproduction command.
- The per-length offsets live only in the analysis script tools/analysis/identifiability_check.py: the free case sets 0.5 * math.sin(2.3 * k + 0.7) cells per length k at L179; the shared case sets the single constant 0.32 cells at L181; both reach the model as T = L + u * CELL at L173 and L197. The probe was committed as f495848 (document docs/design/identifiability_offset_model_provenance_probe.md) with its script at 6bb41b9 (tools/analysis/identifiability_offset_fixed_probe.py). The analysis script itself is at commit 80c1657.
- Neither offset constant appears anywhere in the identifiability note: the note says only that delta_k is "real and unknown" (note L232) and that it is "not arbitrary, it is a mesh quantisation (0.4 mm) plus a fringe" (note L275-279).
- Reproduce: python3 tools/analysis/identifiability_offset_fixed_probe.py. The probe imports the note's model, observables, starts and optimiser from the analysis script, changes only the Jacobian columns and the frozen offset entries, and writes three logs under .scratch/ named identifiability_offset_fixed_structure.log, _fit.log and _weak.log (55/44/27 lines, all exited 0 in the pass I reviewed). No solver, no host data, no input dataset. If the exact invocation differs, the script header is authoritative, not this answer.
- Why deleting the offsets is not the R3-forbidden move: the forbidden move is to take physically independent per-length offsets and collapse them into one shared variable in order to obtain rank, which manufactures identifiability out of an assumption contradicted by the hardware. Here there is nothing physical to collapse: the per-length array was invented in the generator as a stress pattern. We are removing an invented nuisance parameter, not asserting that a per-length reality is shared. The draft states this argument at section 3 and explicitly refers it to the reviewer rather than settling it, because it is an argument, not a fact.
- Has the reviewer responded: NO. Nothing in this repo records a response to the provenance finding; the ruling on file predates it.

## Q5 Port-gauge defect
Tag: ANSWERED for the numbers, GAP for the formula and the propagation.
- Measured and recorded in docs/design/port_gauge_offset_rejected_2026-11-23.md at L51-64: 0.030702 rad = 1.759 degrees apart on the 0.267 mm mesh, and 0.046560 rad = 2.668 degrees on the 0.400 mm study mesh, and the source says "the defect is mesh-dependent in phase, but it is never zero", and "at every k". It also records that moving both by one cell relocates the misalignment but never removes it, and that no integer-cell offset converges (L51-53).
- So yes: it is k-invariant, which is why it is the shared case rather than the per-length case. That is the whole reason the declared-plane route fits the physics better than the free-offset model did.
- GAP: the exact formula that produces those two angles. I can tell you it is a half-cell port-plane mismatch against the modal phase reference and that it scales with the mesh, not the closed form. Read the source file rather than trusting a reconstruction from me.
- Propagation into the declared-plane uncertainty and the 0.56 percent bound: NOT DONE. It is recorded as an open decision in draft 3.6 and as a required analysis obligation for alpha in the same section. Do not treat the bound as having absorbed this.
- Hardware analogue: GAP. I have no measured hardware offset in this repo, and the ruling forbids inferring that the real fixture satisfies the shared convention.

## Q6 Alpha estimator and alpha to magnitude propagation
Tag: DERIVED with one GAP.
- GAP: the current alpha estimator's identity and uncertainty. I will not name an estimator I cannot cite.
- DERIVED, from the draft's own numbers, and this is the useful part: the published magnitude depends on alpha through exp(-2 alpha T). So a relative magnitude change equals 2 T times the absolute alpha error. At T = 21.6 mm, 2T = 0.0432 m. To hold the magnitude inside the 1.1e-3 step-sensitivity band the alpha error must satisfy 0.0432 * d_alpha < 1.1e-3, i.e. d_alpha < 2.5e-2 Np/m, which against alpha = 0.3236 Np/m is about 7.9 percent. That is the alpha error budget implied by the existing band. It is my arithmetic on draft inputs, not a ruled number.
- "Report alpha with beta, or neither" means: no deliverable may quote beta without also quoting the alpha it was fitted with and that alpha's uncertainty, because magnitude cannot be published without alpha and beta is conditional on the same fit. The draft makes this a rule at 6.5.
- C6's closed-negative status: GAP. I cannot confirm or deny that C6 means alpha is not established. Resolve it from docs/design/defect_register.md and the decision queue, not from this note. If C6 does close alpha negatively then the magnitude deliverable cannot proceed on an alpha from this pipeline, and that is a question for TE round 3, not a workaround.

## Q7 Does magnitude-only need C12
Tag: RECOMMENDATION with GAP on admission status.
- On its face, no. C12 is the near-null acceptance gate: what it forbids is a near-null acceptance VERDICT and the installation of a near-null threshold. A magnitude-only reflection claim is not a near-null verdict, so the gate does not appear to bind it. This is my reading, not a ruling.
- C12 pilot status: OPEN and NOT AUTHORISED. The ruling on file states it twice: the near-null gate is OPEN, the C12 implementation is NOT AUTHORISED, and the band remains proposed and not accepted. Nothing may be installed and no verdict emitted.
- Does it block TE round 3: no. Round 3 is about offset provenance, alpha propagation and the campaign's shape; C12 is a separate gate and stays open through it.

## Q8 M7a exact acceptance
Tag: GAP, with the one thing I can state.
- I cannot give you the M7a acceptance test in detail; I do not hold it. What I can state with confidence: the M7 collision you identified is real in the sense that the M-numbering is used both by the campaign rows and by the theory reviewer for a different item, which is exactly why a rename is wanted. Do not let anyone silently reuse M7 for two things.
- What must be true of any M7a acceptance, from the ruling and the draft, and this part is safe: it is a magnitude-only |Gamma| claim, not S21; phase is withheld and never encoded as zero; the published number carries the bound with its perturbation model; and it cannot be presented as a complete complex S-parameter. Whether it needs C11 or C12 is a GAP.

## Q9 FR4 loss scope
Tag: RECOMMENDATION; banner text is a GAP.
- If M7a is |Gamma| only, then the lossless-stepper gap is out of scope for the claim but NOT harmless: alpha has to come from somewhere, and if the stepper cannot represent loss then alpha is an assumption rather than a measurement, which is precisely what Q6's budget makes load-bearing.
- If S21 is involved, then yes: publish lossless only now, with the analytic post-hoc treatment flagged for microstrip and the M_sigma implementation deferred.
- GAP: the exact banner text and the place in the completeness claim where it is recorded. Do not paste a banner you cannot cite.

## Q10 Exact commands
Tag: ANSWERED and DERIVED.
- Decisive test: python3 tools/analysis/identifiability_offset_fixed_probe.py (writes three .scratch logs). See Q4.
- Verify protocol v2's hash: there is no hash yet, because protocol v2 is not frozen. When it is, the freeze record (draft section 10.2) is what names the hashed files and stores the digest. Verify then with sha256sum over the named files, not over a guess.
- Inspect artifacts inside the 120 s / 512 MiB envelope: the .scratch logs are small (55/44/27 lines); wc -l and head are sufficient and cheap. For test runs use the pinned pytest invocation in Answer 0 and treat exit 124 as STALLED.
- git: correction to your question. The workflow is NOT "ask the user to run git on the host and paste back". Repository operations are the orchestrator's, executed inside the containerised backend, and every git call reports its execution mode. The operator is only for host solves and for relaying reviewer messages.

## Q11 Worktree state
Tag: ANSWERED at handoff time, plus GAP.
- At the end of this session the tree was clean on branch sparams/one-port-contract; the last commits were 58f6c26 (protocol v2 draft), 6bb41b9 (probe script), f495848 (probe document), 7a1534d (decision queue registration), e5fee26 (constraint checklist), fa60238 (the ruling filed), 1ef0319 (request date correction), ed241e5, d875e94.
- GAP: the modal-split work in modal.py, studies.py and test_studies.py. I do not know its current disposition, and I will not assert it is committed or discarded. Check git status and git diff yourself as the first action; if it is uncommitted, save it as a patch rather than discarding, because it is somebody's work and discarding is irreversible.

## Q12 Freeze and host authorisation
Tag: ANSWERED as designed in the draft, and it is not yet exercised.
- Concretely, per draft section 10: the theory reviewer reviews the draft; then the document is frozen (status changed from DRAFT to FROZEN, no further edits); then its bytes are hashed; the digest is recorded in a freeze record that names every hashed file; that record is committed. Only then may acquisition begin. Any later change requires a new version, not an edit.
- Who authorises the host run: the project owner. The orchestrator can prepare and propose; it cannot authorise.
- What "no host run is authorised" blocks: every acquisition and every host solve. It does not block analysis of already-generated synthetic data, which is why the decisive test was legitimate, provided it is labelled post-hoc and is not presented as a campaign result.

## Q13 Status-table reconciliation
Tag: RECOMMENDATION, with the honest note that I have not audited the individual cells.
- Canonical wording rule: use the wording of the ruling and the specification, verbatim, in the table, and let conflicting softer phrasings lose. On your specific instances: C7 should read NOT PASSED if that is what the specification says, since a specification's own status string outranks a summary's paraphrase; C9/C10 must be a single string each, chosen from the register, not merged into "PARTIAL vs NOT BUILT"; and M7 must be disambiguated by the rename (M7a for the campaign item) rather than by context.
- Where it should live: one table, one file, and every other document points at it instead of restating cells. Prefer putting it in the decision queue's neighbourhood as a dedicated status file and linking it, because the queue is already the index of record and duplicating status in prose is what produced the contradictions.
- Do not have me fix the table blind: the reconciliation needs the register open.

## Q14 Pack v3 fixes
Tag: UNVERIFIED RECOMMENDATIONS.
- The content fixes are real needs on my own experience of the last hours: a C11 status line, the C1-C12 table, the FR4-loss gap (load-bearing for alpha, see Q6), M7a, and the decisive test plus protocol v2 as current work. 06_CURRENT_WORK being stale is confirmed by the fact that it does not know protocol v2 exists.
- The two cross-reference corrections (01_ARCHITECTURE section 3 PEC/PML, 02_PHYSICS_ROADMAP section 1 E13 pointer to 06) I have NOT verified. Treat them as reported-but-unchecked.

## Q15 Old unanswered items
Tag: GAP for all of them.
- AC-7 identity, the three schema_version: 1 documents, DR-70, DR-57/58/62 specifics, E13 NTFF status, the modal-excitation test file, and the completeness-claim path: I have no reliable fragments from other session threads, and inventing pointers would be worse than admitting the gap. Mark them as gaps in v3 and resolve them from the repository.

## Q16 ADR-009 and status vocabularies
Tag: PARTIAL, GAP on location.
- The vocabulary PREDECLARED / BLINDED / RETROSPECTIVE_INDEPENDENT / POST_HOC is the predeclaration-status vocabulary and it matters here directly: the decisive test is POST_HOC and must be labelled so, while protocol v2's campaign data would be PREDECLARED. That distinction is not decoration; it is what stops a post-hoc fit being presented as a pre-registered result.
- GAP: the exact file path of ADR-009 and whether it is still active. Resolve from the repository; do not quote me on the path.

## ANSWER 17: THE SHARED-PLANE DECLARATION - IMPORTANT CAVEAT
Tag: ANSWERED, and this is the one you flagged, so be precise.
- Yes, protocol v2 records it: the declaration appears in draft section 3 as an owner declaration made 2026-12-12, before any acquisition, as a prior and not a measurement, with the port-gauge defect as its uncertainty.
- BUT the provenance of that declaration is a relay, not a direct statement from the owner to the protocol: it came through the outside review handoff which stated that the owner had authorised the declaration. I recorded it on that basis and I am flagging it rather than presenting it as a direct owner signature.
- Therefore: the missing link is the owner's explicit confirmation, in their own words, that they commit to treating the test pieces as sharing one reference plane, dated before acquisition. Until that exists, treat the declaration as relayed and provisional. This is exactly the kind of thing that DR-70 exists to catch.
- Ask the owner once, in one sentence, and record the answer verbatim with its date. Do not re-derive it and do not let it drift into "the protocol says so".

## Closing note for the engineer
Your instinct to distrust the 0.56 percent bound as it stands, and to treat alpha as central, is correct and is the most useful judgement anyone has made about this campaign today. Reproduce the probe first (Q4), then read draft sections 5 and 6.5 next to it, then decide whether you agree with the DERIVED alpha budget in Q6. If you disagree with my arithmetic there, say so in a document; it is the number protocol v2 will stand on.
