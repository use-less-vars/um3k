# C12 semantic reproducibility contract (v1)

Status: **implemented** for the C12 governed coverage artefact
(`artifacts/c12_governed/coverage.json`) at normalisation contract version **1**.
Authority: `docs/design/te_ruling_2026_12_11_c12_semantic_reproducibility.md`. That ruling governs;
this note only records the concrete contract, the literals that pin it and the measured basis for
them. Where the two disagree, the ruling wins and this note is wrong.

This note is an assurance document. It claims no physics result, and it does not move the C12
near-null gate, which remains OPEN.

## 1. Two contracts, two owners

Semantic reproducibility of the artefact is two separate responsibilities. Conflating them is what
the ruling forbids, because a digest pin and a semantic check answer different questions and fail
for different reasons.

| Contract | Question answered | Where it is tested |
| --- | --- | --- |
| Artefact **identity** | Is the committed record still the reviewed file, byte for byte? | `tests/test_c12_nearnull_tolerance.py`, arm 9 (`test_9_the_canonical_artefact_is_the_current_record`) |
| **Semantic regeneration** | Does a fresh execution at the current revision reproduce the record's scientific payload? | `tests/test_c12_semantic_reproducibility.py` |

The identity pin stays where it is. `tests/test_c12_semantic_reproducibility.py` reads no digest as
evidence about content; it reads the canonical digest only to prove that the regeneration arm left
the canonical file untouched.

## 2. Semantic regeneration: what is compared

The regeneration arm executes the driver `experiments/c12_governed_coverage.py` with `--output`
pointed at a pytest `tmp_path` scratch file. The canonical artefact is read, never written. The
default output path of the driver (the artefact itself) is therefore never exercised by the test, and
the arm re-checks the canonical file's size and digest afterwards.

Both payloads are flattened to `{leaf path: leaf}` with a flattener that walks dicts **and list
elements** (list components are integer indices), so drift inside a list is a leaf-level event rather
than an opaque list inequality. Empty containers are leaves in their own right (`{}` / `[]`), so a
container that empties out is a difference, not a vanished subtree. The flattener in the test module
is deliberately independent of the helper in `tests/test_c12_nearnull_tolerance.py`: one bug must not
blind both checks.

Comparison is then exact equality per leaf, with no float tolerance anywhere:

* leaf present only in the fresh payload -> **added**, fails;
* leaf present only in the canonical record -> **removed**, fails;
* leaf present in both with unequal values -> **changed**, fails **unless** the path is declared
  normalised in §3, in which case it is reported as **normalised** and does not fail.

The report names, by rendered path, every leaf that was normalised and every leaf that differed. A
bare pass/fail is not enough: the output must say *which* fields were normalised and *which*
differed.

## 3. Normalisation contract v1

Exactly one leaf is excluded from the comparison.

| Leaf path | What it is | Why it may be normalised |
| --- | --- | --- |
| `wall_time_s` | Wall-clock duration of the emitting run. | It is the run's own timing, present in the record only because the record embeds its timing; it carries no scientific content. |

Pinned in the test module as the literals `NORMALISATION_CONTRACT_VERSION = 1`,
`NORMALISED_LEAVES = frozenset({("wall_time_s",)})` and a `NORMALISATION_JUSTIFICATION` mapping whose
keys must equal `NORMALISED_LEAVES` exactly. One arm asserts those literals, so widening the contract
requires editing them deliberately, with a justification, and under review.

### Measured basis for the narrowness of v1

A fresh run of the driver at the same revision was compared to the canonical record:

* leaves either side: 1257 and 1257;
* added: 0; removed: 0; changed: **1**, namely `wall_time_s` (1.5790336869995372 in the record versus
  1.6414872850000393 freshly measured).

Every other leaf reproduced **exactly**. Exact equality is therefore achievable and sufficient today,
so no tolerance of any kind is introduced, and none is permitted for any other field.

## 4. Fail-closed rules

* An **unclassified new field fails** the comparison. It is never skipped, never warned about and
  never silently ignored: the failure mode to avoid is a field appearing in the record that the
  contract has never seen and the test passing anyway.
* A **stale contract fails**. If a declared-normalised leaf is absent from either payload, the
  normalisation no longer describes the data, and the arm fails rather than normalising nothing and
  matching trivially.
* The canonical record is **never modified** by the arm. A size or digest change during the run is a
  failure of the test itself.

## 5. Not evidence

* A **byte digest** is not evidence of semantic agreement. Two executions of the same emitter at the
  same revision produce different digests, because `wall_time_s` sits inside the hashed bytes. Digest
  equality would be a stronger statement than the contract makes, and digest inequality says nothing
  about the payload.
* A **file size** is not evidence of anything. The fresh run produced a file of exactly the same size
  as the canonical record (76558 bytes) while being a different file. Size agreement is discarded as
  a signal in both directions.

## 6. Bounded claim

A pass establishes semantic agreement between the installed artefact and **one** fresh execution at
the **current** revision, under the normalisation rules of §3. It does not establish universal
bitwise determinism, and it says nothing about other machines, other runtimes, other library
versions, or future executions. Those are outside the claim, not implicitly inside it.

## 7. Changing this contract

Widening the normalisation set is a contract change, not an edit: bump
`NORMALISATION_CONTRACT_VERSION`, add a justification entry with a concrete reason and a measurement
that motivates it, and update this note in the same change.

If cross-platform or cross-runtime numerical variation becomes real, the response is **not** a
blanket float tolerance. It is a new contract version declaring, field by field, in advance: the
exact leaf path, the tolerance (with its units and whether it is absolute or relative), and the
rationale for that magnitude — normally backed by measurements of the observed spread across the
platforms in question. Fields not declared keep exact equality. A tolerance that names a type
("all floats") instead of a field is not admissible, and neither is widening a tolerance after a
failure without the measurement that justifies the new value.

## 8. What is deliberately absent

* No retry-until-match, no seed pinning beyond what the driver itself already fixes, no re-run to
  obtain a "good" sample.
* No comparison of the fresh payload to a freshly generated second payload: the contract is against
  the canonical record.
* No physics assertion of any kind. Agreement about a record's contents is not agreement about the
  near-null gate's status.
