# C12 - Frequency provenance: what the configuration says, and what the extraction uses

**Status:** resolves Q1 as a provenance question. No frequency is recovered anywhere in this document. The circular recovery `k0 = beta / sqrt(eps_eff)` is **retracted** and marked as such. See Rule 22.

---

## 0. The rule that killed the old argument

`emfit/studies.py:4495` defines

```
eps_eff = (beta * C0 / (2.0 * np.pi * f0)) ** 2
```

so `beta / sqrt(eps_eff)` is identically `2*pi*f0/C0`, i.e. `k0 = omega/c`. Injecting any frequency into that expression returns that same frequency. It is an algebraic identity, not a check: it carries no information about the field, and repeating it over eight runs adds none. **Rule 22:** a recovery must be demonstrable by injecting X' != X and recovering X'. This one returns its own input for every input, which is the proof that it is vacuous.

The argument is withdrawn at `docs/TE_BRIEF_20261209.md:117`. It exists nowhere in executable code; its only occurrence in the tree is the retracted prose at `docs/TE_BRIEF_20261209.md:21`.

---

## 1. `geo["f"]` - where it is set

`emfit/studies.py:4830`:

```
"f": f0, "f_target": float(f_target), "dt": dt,
```

`f0` is the return of `snapped_tone(dt, nsteps, _n_discard, f_target)` at `emfit/studies.py:3377`. So `geo["f"]` is not an input - it is the snapped analysis tone, and both the snapped value and the requested value are stored in the record.

---

## 2. `F_PULSE` against the steady-state tone

| campaign | constant | file:line | value |
|---|---|---|---|
| A (pulse) | `F_PULSE` | `tools/host/pulse-reflection/run_pulse.py:54` | `5.83e9`, commented `# s4: MS_F_PULSE_GHZ, NOT the CW tone 5.827786408e9` |
| B (steady state) | `F0` | `tools/host/box/trackA_energy.py:91` | `5.827786408327289e9`, commented `# tone frequency of the audit's own phasor` |

These are deliberately different values, 2.2 MHz apart. The comment in `run_pulse.py` shows the distinction was known when the pulse driver was written.

`F0` is a hard-coded literal, but its origin is configuration, and that origin is arithmetic rather than asserted: `MS_F_TARGET = 6.0e9` (`emfit/studies.py:1186`) snapped onto bin **4** of a 1350-step accumulation window with `dt = 5.084199652082656e-13` gives `4 / (1350 * dt) = 5827786408.327289` - the literal, digit for digit.

---

## 3. The injected tone

**Campaign B.** `tools/host/box/boxstudy.py:1070` passes `cell=cell, dt=cell_dt, f0=float(T.F0),` into the driver; `trackA_energy.py:925` defaults to `run(warm=2400, acc=1350, source="lumped", ...)`; `boxstudy.py:1147` prints `nsteps = warm %d + guard %d + acc %d`. The injected source is therefore driven at **5.827786408327289 GHz** for the whole run, warm-up and accumulation alike.

**Campaign A.** The source is a pulse at carrier `F_PULSE = 5.83e9`. It is broadband, so the record is not monochromatic - which is why section 5 matters.

---

## 4. The extraction frequency

`emfit/studies.py:4339` `beta = float(fit_two.beta)` (the measured two-wave phase fit), then `:4495` `eps_eff = (beta * C0 / (2.0 * np.pi * f0)) ** 2`, where `f0` is the same snapped tone from `:3377` that section 1 traces. The frequency in `beta*c/omega` and in `(beta*c/omega)**2` is **the snapped analysis tone**, i.e. the same number as (1).

The same direction appears elsewhere: `emfit/studies.py:2168`; `emfit/modal.py:654-657` (`omega = 2*pi*f0`, `epsilon_eff = (beta*C0/omega)**2`); `emfit/mode2d.py:1361` and `:2273` (`eps_eff = beta_sq / (k0*k0)`, k0 from configuration). Every one of these computes `eps_eff` **from** beta and a configured frequency. None inverts.

---

## 5. The DFT bin

`emfit/studies.py:2561-2623`, load-bearing lines `:2616-2622`:

```
n_warm = nsteps // 4 if n_warm is None else int(n_warm)
n_acc  = nsteps - n_warm
...
span = n_acc * dt
f0 = max(1, int(round(float(f_target) * span))) / span
```

So the analysed tone is always a **bin of the accumulation window**, never the requested tone, unless the request happens to land on a bin.

**Campaign B - identity.** `f_target` is `T.F0`, which is already a bin of a 1350-step window. `round(5.827786408327289e9 * 6.863669530311586e-10) = 4`, and `4 / (1350 * dt)` returns the same 5827786408.327289. The snap is a fixed point: requested tone and analysed tone are the same number.

**Campaign A - not identity.** The string `f_target` does not occur in `run_pulse.py` at all, so the keyword default applies: `f_target: float = MS_F_TARGET` (`emfit/studies.py:2737`) with `MS_F_TARGET = 6.0e9` (`:1186`). With nsteps 3200 and n_warm 0, n_acc = 3200, `span = 1.6269438886664e-09`, `round(6e9 * span) = 10`, and `f0 = 10 / span = **6146493477.532686 Hz**`.

That is **5.4 % above Campaign A's own 5.83 GHz carrier**. The analysis tone is an unoverridden default, not a choice.

---

## 6. The round-trip check that exists

`tools/host/box/boxstudy.py:1335-1339` compares the dumped record against the audit's own numbers at 1e-12:

```
for key, want in (("cell", res["cell"]), ("dt", res["dt"]), ("f_target", res["f0"])):
    ... abs(float(got) - float(want)) <= 1e-12 * abs(float(want))
```

This is the only runtime guarantee that the hard-coded `F0` still matches the configuration it was derived from. A stale literal surfaces here as a failed assertion, not as a quietly wrong number.

---

## 7. Findings

**F1. Campaign B is provenance-clean.** The injected tone, the requested tone and the analysed tone are one value, 5.827786408327289 GHz. That value is derived from `MS_F_TARGET = 6.0e9` through the DFT snap, propagated by configuration into every record, and checked on the way out. It is **not** reconstructed from beta and eps_eff, and no code in the tree can reconstruct it that way.

**F2. Campaign A's carrier and its analysis tone differ by 5.4 %, and that is a setup defect rather than a normalisation defect.** The spatial fit measures beta *at the analysis tone*, because the fit runs on the transformed record; so beta and omega in `eps_eff = (beta*c/omega)**2` are a matched pair and the quantity is internally consistent. The consequence is narrower and sterner: Campaign A's `eps_eff` is a number **at 6.1465 GHz**, well above its own carrier. It may be quoted only with that frequency attached. It is not `eps_eff` at 5.83 GHz, and it is not `eps_eff` at the carrier.

**F3. Nothing recovers a frequency from beta and eps_eff.** A per-directory sweep of every source directory at the repository root (~20 directories: `emfit`, `tools` and its subdirectories, `experiments`, `probes`, `scripts`, `tests`, `src`, `infra`, `server`, `viz`, `examples`, `prototypes`, `solvefs`, `evidence`, `study-out`, `schemas`, `docker`, `docs`) found zero executable occurrences of `k0 = beta/sqrt(eps_eff)`. The direction of the code is uniformly beta -> eps_eff.

---

## 8. Caveats

**C1. `F0` is duplicated, not derived.** `trackA_energy.py:91` and the `MS_F_TARGET`/`snapped_tone` chain agree today, and nothing in the source enforces it except `boxstudy.py:1335-1339`. Change the requested frequency, `dt`, or the 1350-step window, and the literal goes stale silently - except at that one assertion. The relation should be computed, not copied, in any new driver.

**C2. Last-digit cluster spread.** `T.F0` and the Campaign B records print `...327289`; `tests/test_netlist.py:454` (`F_CW = 5827786408.327286`), `docs/design/session_open_gen11.md:25` and `evidence/referee/s11_extraction.json` print `...327286`. About 3 ulp, a `dt`-representation artefact. No claim here depends on it.

**C3. Method limit on F3.** Whole-repository grep is refused in this tree, so F3 is a union of per-directory sweeps rather than one exhaustive pass. Large output directories (`out`, `solves`, `artifacts`, `logs`, `build`, `.git`) were not searched; they hold run output rather than source. Code hiding there is not excluded.

---

## 9. What this document does and does not establish

Established: for each of the five questions - `geo["f"]`, `F_PULSE`, the injected tone, the extraction frequency, the DFT bin - there is a stated value, a source line, and a derivation path from configuration to computation. Neither campaign recovers its frequency from a measurement.

**Not established, and not claimed:** that 5.827786408327289 GHz is the physically correct excitation frequency for any structure, or that Campaign A's 6.1465 GHz is appropriate for a pulse whose carrier sits at 5.83 GHz. Q1 is resolved as a question of *provenance* - which number was used, and why - and not as a question of *physical correctness*. Whether Campaign A should be re-analysed at its carrier is a separate decision, downstream of Q2.
