---
status: current
layer: registry
pinned_commit: ac89c4fb98e9240ea90b60831c5289a76ee62e6a
pinned_at: 2026-12-07
byte_budget: 2560
last_verified: 2026-12-07
reads_when: before a number from design prose is quoted or cited, to see whether it was retracted and what replaced it
supersedes: null
superseded_by: null
---

# REGISTRY/ghosts.md — nine retracted claims and the number that replaced them

Nine claims were published and then withdrawn. A ghost is cited only as retracted;
**the replacement is the number of record**, and a number is evidence only if a
named command or named file reproduces it (`docs/kb/PROCEDURE.md`, The evidence
rule). Each pointer is a `:line` read from the bytes.

## docs/design/passivity-resolution-2026-11-09.md

- **:185 — the 5.7e-4 residual.** A field-selection error, not physics: with
  `s11.magnitude` the identity `power_sum = |S11|²+|S21|²` is exact, max abs
  diff 0.0.
- **:187 — frame mixing as the cause of the sums above unity.** Re-mixing moves
  the sums ≤3.5 % and leaves all above unity; the excess is amplitude at the load
  node, not the phase referent.
- **:258 — the plane move as the cause of the `s11.magnitude` step.** Estimator
  vintage: `build_E_50ohm_v3c` stores 0.296951 at plane 75, and
  `build_B_100ohm_v3c` is bit-identical across the move.
- **:292 — |S11| is plane-invariant.** Writer vintage scatters it 34.7 % / 25.8 %
  and the plane costs 2.1–4.6 % on the 50-ohm family. |S21| still falls
  29.9–44.0 %.
- **:322 — the `modal_sparams` over-unity sum as a second gate defect.** No
  shipped call site; the shipped transmission is `emfit/studies.py:line_s21`.

## docs/design/zfree_diagnosis.md

- **:90 — `ratio_A` as a curve-wide invariant.** Mesh-local: 0.0272240 / 0.0264298
  / 0.0253657, ~7 % spread. T3 compares same-mesh only.
- **:1271 — the 21–28x rms ratio as an amplitude defect.** The sides sit on
  unrelated normalisations, so it measures neither; +31.18 %
  extracted-vs-extracted survives.

## docs/design/load_integration_verification_2026-11-07.md

- **:219 — the banked non-passivity argument.** The inversion used the port-plane
  angle; at the load-plane angle the same amplitude is +33.93 − j23.61 Ω, passive.
  Siblings: :224 superseded, :227 re-expressed.

## docs/design/load_definition_forensics_2026-11-07.md

- **:75 — the ~47.2 Ω figure as a measurement of the load.** It moves 1.43 Ω with
  beta, so the comparator is the gap capacitance. Companion, :77: a parallel
  capacitance lowers |Γ|, so R-C is reinstated.
