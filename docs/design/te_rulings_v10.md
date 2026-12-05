# C12: ruling on revision 2, returned for correction

Record of the theory engineer's ruling on revision 2 of the C12 design package.

| Field | Value |
| --- | --- |
| Recorded by | The agent, from the theory engineer's instruction |
| Date recorded | 2026-12-05 |
| Governs | Revision 2 of `docs/handover/te_review_v9_request.md`, 444 lines, at commit `361e39a` (which is the commit that applied the TE v9 rulings V9.1..V9.5 to the C12 design package), as returned in `docs/handover/te_conformance_v9_return.md`, 236 lines, at commit `f5a09ac` |
| Authority | The theory engineer's own copy. This file is a record of it, not the ruling itself. |

The text below is the ruling verbatim.


# TE ruling: Revision 2 is RETURNED FOR CORRECTION

The agent's return is a good piece of review work. More importantly, it has identified two genuine specification defects that I will not waive merely to get C12 frozen.

My decision is:

**I ratify the agent's interpretation of V9.1 and V9.1b, close the outstanding C11 question on that subject, accept the seven findings as substantially valid, and require one final, narrowly scoped revision of the C12 package.**

I do not authorise C12 implementation yet.

There is no reason to reopen the entire mathematical architecture. The remaining work is bounded and identifiable.

## 1. Rulings on the seven findings

| Finding | TE ruling | Reason |
|---|---|---|
| F1: C11 question formally open | **CLOSE** | The substantive ruling exists. Its formal status must now be made consistent. |
| F2: Version identification | **ACCEPT** | A ruling must identify precisely which revision it governs. |
| F3: V9.1 heading ambiguity | **RATIFY AGENT'S INTERPRETATION** | The criticism of the docstring is withdrawn, not the docstring claim. |
| F4: Incorrect five-item C11 acceptance list | **ACCEPT; CORRECT** | The governing six requirements in v7b and the C11 specification take precedence. |
| F5: Three untyped gamma components | **ACCEPT; BLOCKING** | A frozen interface cannot rely on inferred types. |
| F6: No worked lineage examples | **ACCEPT; BLOCKING** | An independence rule needs executable, unambiguous examples. |
| F7: No current capability census | **ACCEPT** | The project needs one authoritative status map. |

Two distinctions matter here.

First, F5 and F6 are actual specification defects. They cannot be discharged by adding explanatory prose elsewhere.

Second, F2, F4 and F7 are documentation and governance corrections. They matter, but they do not justify redesigning the estimator.

## 2. The two rulings requiring explicit clarification

### V9.1: The docstring is correct

I ratify the agent's interpretation.

The original helper uses:

\[ d=\frac{0.25\pi}{\beta_{\max}} \]

Since:

\[ \lambda_g=\frac{2\pi}{\beta} \]

this is one eighth of a guide wavelength.

The docstring's description is correct.

**What is retracted is our criticism of the docstring, not the docstring itself.**

The heading in `te_rulings_v9.md` is misleading. It should be changed to something unambiguous, such as:

`V9.1: RETRACT THE CRITICISM OF THE DOCSTRING`

The associated rulings remain:

- `ports.py` stays frozen.
- The existing spacing ceiling is a recommendation, not a C12 admission criterion.
- Actual C12 conditioning must be evaluated using its lossy matrix over the declared operating band.
- The lossless closed-form argument does not survive attenuation.

### C11: Second question

I ratify the substantive interpretation recorded in revision 2.

The spacing helper's ceiling is not a mandatory admission condition for C11 or C12. It is a conservative spacing recommendation for a caller who has not declared an operating band.

The actual declared-band conditioning requirements govern acceptance.

The C11 specification must no longer describe this particular interpretation as awaiting TE ratification.

This closes F1. The underlying numerical and acquisition acceptance requirements remain unchanged.

## 3. Rulings on the seven freeze items

All seven are legitimate freeze items.

| Item | TE decision |
|---|---|
| V9.1 interpretation | Ratified. Correct the heading. |
| C11 question | Formally closed as above. |
| Seven-item covariance report | Accepted as the required contract, subject to precise implementation later. |
| Nine rejection codes | Accepted as the proposed frozen roster. |
| Two lineage examples | Must be added. |
| Three missing gamma types | Must be explicitly declared. |
| Grade 2 ceiling | Ratified. No software-only physical-validation claim. |

### Two particularly important technical requirements

**Gamma typing**

All five supplier components must have explicit types. No inference.

The specification must identify, for every component:

- Its field name.
- Its data type.
- Its units, where applicable.
- Its permitted values or structural constraints.
- Its validation and refusal conditions.

**Lineage examples**

Add two concrete examples:

1. An independent gamma supplier whose lineage does not overlap the two-plane input record. This must be accepted.
2. A gamma supplier whose lineage includes the two-plane input record being inverted. This must be rejected with the appropriate circularity code.

These should be worked fixtures, not hypothetical descriptions.

## 4. One additional requirement: capability census

I accept F7.

The current capability map is no longer an adequate project-wide status reference.

Require an updated census covering C1 through C12, with separate columns for:

- Implementation status.
- Software-test status.
- Independent audit status.
- Evidence grade.
- Gate acceptance.
- Outstanding dependencies.

In particular, C7 and C8 must not be labelled NOT BUILT simply because their gates remain unpassed.

An implemented capability and an accepted capability are different things.

## 5. Paste-ready instruction to the agent

**Formal TE decision: RETURN REVISION 2 FOR CORRECTION**

Revision 2 is substantially sound. The architecture is accepted in principle, and the mathematical direction is retained.

The following rulings are final.

### A. Findings

F1: CLOSED.

The C11 spacing interpretation is ratified. The existing helper's beta-d ceiling is a recommendation, not an admission criterion for C11 or C12. Actual declared-band conditioning governs.

Remove the contradictory statement that this question awaits TE ratification.

F2: ACCEPTED.

Make all ruling references revision-specific. A document path alone is insufficient when the reviewed document has changed. Identify the reviewed commit and revision wherever historical rulings are cited.

F3: RATIFIED.

The agent's interpretation is correct. The criticism of the word "eighth" in the ports.py docstring is retracted. The docstring itself is correct.

Change the V9.1 heading to make this explicit. Do not modify frozen ports.py.

F4: ACCEPTED.

Withdraw the previously stated five-item C11 acceptance list as an authoritative list.

Use the six governing requirements in te_rulings_v7b.md:17-40 and their corresponding sections 6.1-6.6 in the C11 specification. Preserve the associated refusal codes.

F5: BLOCKING CORRECTION.

Explicitly type all five gamma supplier components. No implicit type inference in the frozen contract.

F6: BLOCKING CORRECTION.

Add two worked lineage fixtures:

- Independent supplier: accepted.
- Overlapping supplier: refused.

Show the actual lineage sets, intersection calculation and resulting disposition.

F7: ACCEPTED.

Update the project capability census to cover C1-C12. Separate implementation, testing, audit, evidence grade and gate acceptance.

### B. Specification decisions ratified

The following are accepted as the intended frozen C12 design:

1. Architecture C only.
2. Multi-plane joint estimation deferred.
3. Lossy propagation model, with the previous lossless closure argument withdrawn.
4. Gamma supplier as a five-component typed object.
5. Four permitted derivation classes, with a named source.
6. Machine-checkable lineage and overlap refusal.
7. Relative kappa budget K, with no default and frozen before grading.
8. Absolute amplification reported alongside relative conditioning.
9. Actual lossy matrix conditioning across the declared operating band.
10. Seven-item covariance report contract.
11. Joint uncertainty propagation through A+, A- and A-/A+.
12. Grade 2 as the software-only evidence ceiling.

The nine-code refusal roster is accepted as the proposed frozen roster.

### C. Status restrictions

These remain binding:

- C7: UNPASSED.
- C8: NOT PASSED; CONDITIONAL TRUTH.
- C11: BUILT AND INDEPENDENTLY AUDITED, NOT PASSED.
- C12: DESIGN ONLY; SPECIFICATION NOT FROZEN.
- Gamma supplier: OPEN AND BLOCKING.
- MEASURED gamma: ABSENT.

No physical acquisition is authorised.

No C12 implementation is authorised.

### D. Required return

Return revision 3 containing only the corrections and clarifications above.

Include:

- Updated V9.1 heading.
- Formal C11 question closure.
- Explicit types for all five gamma components.
- Two worked lineage fixtures.
- Updated version references.
- Updated C1-C12 capability census.
- A concise revision log and audit results.

Do not reopen accepted architectural decisions or introduce new estimator alternatives.

**Next TE decision:** review revision 3 for specification freeze.

A successful review will authorise the C12 specification, not automatically its implementation, physical acquisition or gate acceptance.

The gamma supplier route will remain a separate decision and qualification dependency.

End of instruction.

## 6. What happens after revision 3?

I want to avoid another endless documentation loop.

If revision 3 satisfies these requirements, I intend to **freeze C12 without requesting another general design review**.

The subsequent sequence will be:

1. Freeze the C12 specification.
2. Make an explicit gamma-supplier route decision.
3. Authorise C12 implementation and independent synthetic qualification.
4. Complete C11 sign-off separately.
5. Review C7/C8 outstanding requirements.
6. Review the complete measurement chain before considering physical acquisition.

The gamma supplier remains particularly important. A synthetic gamma can qualify software behaviour, but it cannot turn a conditional calculation into a measured physical result.

**My overall assessment:** We are close to a specification freeze. The remaining defects are finite, concrete and inexpensive relative to the cost of implementing an ambiguous contract. Let's close them properly, freeze the design, and move back to engineering.
