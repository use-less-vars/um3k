# System engineering brief — prereg v6 capability gates

Commit `2331942` · `docs/prereg/prereg_pulse_reflection_v6.md`.

## Stage

This is a specification and review stage. It is not authorization to begin a measurement campaign.

The document defines ten capability gates, C1–C10. Each gate uses four uniform fields: **Requirement**, **Acceptance test**, **Passing licenses**, **Passing does NOT license**. That last field is the one that matters architecturally: a gate may pass and still license nothing.

The document establishes no capability yet.

## Mapping requested

Produce a technical mapping of C1–C10 to:

1. Existing code components, and missing functionality.
2. Required input and output data.
3. Automated tests, and the evidence that must be retained.
4. Dependencies between capabilities — which are prerequisites for which.
5. Provenance and versioning requirements.
6. Which components can be developed independently of the still-unapproved Route C estimator.

For each gate, additionally state what runnable artefact would constitute its acceptance test, and whether that artefact exists today.

## Constraints

Do not implement Route C. Do not launch simulations on the assumption that it will be accepted. The theory review decides the measurement method and the milestone sequence first.

## Factual starting point

From `v6_review_packet.md`:

- `emfit/` — 46 top-level modules, 34 064 lines; largest `studies.py` (7 097), then `mode2d.py` (2 550), `ports.py` (1 918).
- `evidence/` — 244 files. `docs/` — 250 files.
- **No artefact anywhere in the repo is named after any of C1–C10, and no gate coverage exists.** The mapping starts from zero.
- The container has no `git` binary; the inventory in the packet is working-tree based rather than git-tracked. Provenance requirements should account for this.

## Architectural objective

Each capability must be independently testable, reproducible and auditable. Passing a software test must not automatically mark a physical measurement capability as validated, and neither may be reported as a physical result.
