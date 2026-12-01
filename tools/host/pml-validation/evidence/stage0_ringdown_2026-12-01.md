# Stage 0 ringdown — the closed PEC box is lossless

Stage 0 of `docs/design/pml_validation_proposal.md`. The production box is
closed on every face (PEC, PML flattened) and driven for 2400 steps, then left
to ring down to step 3750. The record below is the reason Stage 0's magnitude
gate was withdrawn.

```
Stage 0 ringdown, host run 2026-12-01, 318.8 s solve / 321 s total, 3750 steps, drive cut at 2400, PML flattened, closed PEC box, 871200 cells.
U(step 2400) = 3.568853e-06 J
U(step 3750) = 3.568853e-06 J
ratio        = 1.000000
ln U vs step = -2.203648e-20 +- 1.370e-19 per step
flatness |ratio-1| = 1.110e-16   (record's own scatter 3.775e-15)
verdict      = LOSSLESS
a fitted alpha of 3.323427 /m would have required -1.013117e-03 per step; measured/predicted = 0.000
same-run tail station DFT (drive off): beta 120.9843 rad/m, alpha -0.4147 /m, |A| 5.1784e5, |B| 5.8818e5, |G_ref| 1.135853, |G_wall| 1.030535, two-wave residual 0.026529
```

Reading:

1. The box is lossless to machine epsilon (`|ratio-1| = 1.11e-16`, against the record's own scatter of `3.775e-15`). The per-step PEC reset at the strip edges (`emfit/evolve.py:135-137`) is therefore **not** an energy sink worth `3.323427 /m`: that hypothesis is falsified and must not be resurrected without new arithmetic.
2. The fitted alpha moved by `3.7 /m` (`3.3234` driven → `-0.4147` with the drive off) purely because the drive was cut, in a system whose total energy is conserved to `1e-16`. alpha is a property of the driven transient, not of the box.
3. The interior is vacuum and the Yee update is exactly lossless, so the true interior alpha is identically `0` and every fitted alpha from a driven run is a measurement artefact. alpha is hereby demoted from "measured loss" to **estimator quality meter**; `tools/host_ladder.py:138-142` `ALPHA_MEASURED` is the same artefact class.
4. What survives from Stage 0 is the **phase** result (`179.012 deg`, i.e. `0.99 deg = 0.26 cell`, for wall location), plus the sign / normalisation / de-embedding-direction chain, because phase is insensitive to this artefact.
5. The magnitude gate was withdrawn as circular, and the model-free extrapolation to `0.947` is not a wall measurement either: with alpha forced to `0` the per-pair `|G|` would have to be **constant** across the span, and it is not (`0.467 … 0.834`).
6. Mechanism: 2400 warm steps is `1.56` round trips, so the driven field is not a steady state; the 4-cycle DFT mixes the driven tone with unresolved free ringing. The `2.5%` two-wave residual carries a coherent second spatial frequency at `1.333*beta` (coherence `0.656` against a `0.16` white-noise null, with three controls). This is what the header block above records as `|G_ref| 1.135853` / `|G_wall| 1.030535` with the drive already off.
7. Consequence for Stage 1: the reflection at the PML face can only be measured in the **driven** state, where absorption is what produces a steady state at all. That is why `tools/host/pml-validation/run_s1_pml.py` fits its headline `|B|/|A|` on the drive-on window and prints the model-free pair-spread beside it, rather than fitting the free-ringing tail.
8. Stage 0 did **not** pass a magnitude gate: no magnitude gate stands. The result recorded here is losslessness, a phase check, and a falsified hypothesis.
