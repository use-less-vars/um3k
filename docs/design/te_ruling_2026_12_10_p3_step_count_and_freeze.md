# TE ruling of 2026-12-10 — P3 step count and freeze conditions, preserved as a relay transcription

> **Editorial cross-reference, added 2026-12-11. Not part of the ruling text, and not inside the `content_sha256` region recorded in the header below.**
>
> This file is the Theory Engineer's **2026-12-11 reproduction** of its **2026-12-10** step-count ruling. It is **not byte-identical** to the earlier 2026-12-10 filing of the same ruling, `docs/design/ruling_p3_step_count_20261210.md` — the two agree line for line for 59 lines and diverge thereafter — and **that earlier filing remains the artefact that the four `[RULING: ...]` tags in section 10.1 of the preregistration point at.** A reader who wants the artefact section 10.1 cites must open that filing, not this file. The divergence between the two relays, and why neither can be preferred to the other without the reviewer's original bytes, is recorded in **DR-70 amendment 3** (`docs/design/defect_register.md`).
>
> Placement: this note ends before the `# TE RULING — P3 step count and freeze conditions` line, so it lies wholly outside the hashed region. The `content_sha256` in the header row below still covers exactly the bytes it names — the ruling body from that line to the last byte of the final body line, 3933 bytes — and it was re-computed and confirmed unchanged after this note was added. The hashed bytes are unedited. This note is not a ruling, not a correction to the ruling, and not a substitute for either artefact.

| Field | Value |
| --- | --- |
| Author of the ruling | ChatGPT, acting as independent Theory Engineer |
| Date of the ruling | 2026-12-10 |
| Originating question | P3 was defined as the same physics at a higher step count, but neither the step count nor the stopping rule was specified. Was the proposed 4800-step P3, with conditional doubling to 9600 and a fixed 0.1353 rad/m failure bar, acceptable? |
| content_sha256 | b4bb41a816278582661f6e70c61ec7e3bd41648e00df05a0b229a31ba988ce63 — over the UTF-8 bytes of the ruling body exactly as stored below: from the first byte of the `# TE RULING — P3 step count and freeze conditions` line to the last byte of the final body line (`...authenticate one.`), excluding the trailing newline, and excluding this header, the heading below and the provenance limitation block |

## The ruling text, as relayed

Reproduced without editorial change. It is a transcription of a relayed message, not a byte-for-byte export of the original — see the provenance limitation below.

# TE RULING — P3 step count and freeze conditions

**P3 proposal: ACCEPT WITH CONDITIONS.**

The preregistration must replace the unspecified higher step count with an explicit, deterministic procedure.

## 1. P3 step-count rule

Accept the proposed initial P3 run at **4800 steps**, twice the published P1 count of 2400.

Accept the proposed adaptive extension, subject to these exact rules:

1. Run P1 at 2400 steps.
2. Run P3 at 4800 steps, with all physical and numerical settings identical except the declared step count.
3. Calculate `D1 = |β(P1) − β(P3_4800)|`.
4. If `D1 ≤ 0.1353 rad/m`, stop. The P3 comparison satisfies its declared bar.
5. If `D1 > 0.1353 rad/m`, run the doubled configuration at 9600 steps.
6. Calculate `D2 = |β(P1) − β(P3_9600)|`.
7. If `D2 ≤ 0.1353 rad/m`, report both comparisons and use the 9600-step result as the final P3 value.
8. If `D2 > 0.1353 rad/m`, the freeze FAILS. Do not widen the bar, add another doubling, or select whichever result looks better.

The preregistration must specify that the comparison is absolute, in rad/m, and that equality with the bar satisfies the criterion.

The 9600-step extension is the maximum permitted extension under this rule.

## 2. Interpretation limitation

The quantity

`0.5 × |β(P1) − β(P3)|`

may be used as the preregistered step-count sensitivity contribution to the freeze uncertainty, provided the formula and selected P3 result are fixed in advance.

However, it is an empirical sensitivity estimate, not a rigorous bound on total numerical error.

Because the timestep remains unchanged, this experiment tests sensitivity to the simulation record length and settling. It does not establish temporal discretisation convergence.

The report must use that terminology. Any claim of time-step convergence requires a separate study varying the timestep while controlling the other relevant numerical parameters.

## 3. Conditions before freeze

The three implementation gaps identified by the agent must be closed before the preregistration is frozen:

- **P1 β handoff:** publish the actual `beta_two_wave` from the same `fit_beta` estimator specified by the preregistration. `loss_fit_two` from `fit_line` is not a substitute.
- **sigma_beta:** correct the stale declaration that it is absent. Identify the actual source, calculation, and provenance. Do not silently substitute another uncertainty estimate.
- **Geometry fingerprint:** validate against the expected, explicitly declared geometry, not merely hash whatever geometry is supplied. The writer must pass the expected geometry into the loader so that the mismatch refusal is exercised.

The geometry mismatch test must include a deliberately incorrect geometry and demonstrate that loading is refused.

## 4. Freeze decision

The three implementation fixes and the P3 rule must be reflected in the tracked preregistration and its generator/tests.

The resulting artefact must be regenerated, checked, hashed, and reviewed before it is locked.

**No P1/P2/P3 run is authorised by this ruling.**

Once these conditions are met, the agent may return the complete freeze candidate for TE review.

**Important provenance limitation:** I can reproduce the exact visible text of my earlier response, as above. I cannot extract or certify the platform's underlying raw serialized message bytes from this interface. Therefore, do not claim that I have supplied a cryptographic byte-for-byte export. Under the stated Invariant 24, DR-70 must remain open until the original message content is captured from its original conversation source and its stored bytes can be checked against that source. Do not use a newly typed transcription as proof of byte identity.

If §10.1's four blocks derive from a different TE ruling, this P3 ruling must not be substituted for it. The supplied handover does not identify another source ruling precisely enough for me to authenticate one.

## Provenance limitation

The Theory Engineer could reproduce the visible text of its own response, and that visible text is what is transcribed above. It stated explicitly that it **cannot extract or certify the platform's underlying raw serialized message bytes** from the interface it answered through.

- This file is therefore a **RELAY transcription**, delivered to this workspace on **2026-12-11 16:52:39 UTC**. It is **not** a cryptographic byte-for-byte export of the ruling.
- It must not be described as byte-identical to the original ruling — not by this file, and not by anything citing it.
- **DR-70 remains OPEN** until the original message content is captured from its original conversation source and the bytes stored in this file are checked against that source.
