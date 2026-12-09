# Q1 - Excitation and analysis frequency: the trace, and a retraction

Status: **ANSWERED for the steady-state campaign. ANSWERED, WITH A DEFECT, for the pulse campaign.**
Branch `sparams/one-port-contract`. Supersedes section 2 of `docs/TE_BRIEF_20261209.md`.

## 1. Retraction

An earlier version of section 2 argued that eight runs recovered a free-space wavenumber to 1.2e-4 and that this established a field frequency of 5.8282 GHz. **That argument was circular and is withdrawn.**

`emfit/studies.py:4495`:

    eps_eff = (beta * C0 / (2.0 * np.pi * f0)) ** 2

`eps_eff` is *defined* as (beta*c/omega)^2, so `beta / sqrt(eps_eff) = 2*pi*f0/C0` identically. The "recovered" wavenumber is the normalisation constant written into the same expression, not an independent measurement. Repeating this over eight runs adds no information about the field.

Neither 5.8282 GHz nor 6.1465 GHz was established by that route.

The 1.2e-4 scatter then reported as a possible code mystery is also resolved, and it was an error in my table, not in the code - see section 5.

## 2. The mechanism: the analysis frequency is a DFT bin

`emfit/studies.py:2561-2620`, `snapped_tone`, states in its own docstring:

    A run is never analysed at ``f_target``.  The DFT of the accepted window has
    bins spaced ``1/span`` with ``span = n_acc * dt``, and the study reads the
    bin NEAREST the request:

        n_acc = nsteps - n_warm,  span = n_acc * dt
        k     = max(1, round(f_target * span))
        f0    = k / span

    Every number the study reports belongs to ``f0``, not to ``f_target``: the
    station phasors, ``s11``, ``s21`` ...

and `:2620`: `f0 = max(1, int(round(float(f_target) * span))) / span`.

The station fields are single-bin: every accumulator is constructed as `DftAccumulator([f0], dt)` (`emfit/studies.py:3455, 3505, 3511, 3516, 3533, 3544`) and the time loop's phasor is `np.exp(-2.0j * np.pi * f0 * n * dt)` (`:4142`). No band integral was found in the accumulation.

Consequence: **the frequency a run is analysed at is quantised to the grid `1/(n_acc*dt)` and is not the frequency anyone requested.** The grid resolution is set purely by the record length.

## 3. Steady-state campaign (Campaign B) - clean

The tone is a configuration constant:

- `tools/host/box/trackA_energy.py:91`: `F0 = 5.827786408327289e9      # tone frequency of the audit's own phasor`
- `tools/host/box/boxstudy.py:1070`: `cell=cell, dt=cell_dt, f0=float(T.F0),`
- `tools/host/box/boxstudy.py:1082`: `cell, dt, f0 = res["cell"], res["dt"], res["f0"]`
- `tools/host/box/boxstudy.py:1279`: `f_target=res["f0"], nsteps=nsteps, n_warm=n_warm, n_guard=n_guard,`
- `tools/host/box/boxstudy.py:1336`: `("f_target", res["f0"])):` - cross-checked against the geometry dict

Records from all three inspected runs carry `f = 5827786408.327289` Hz, identical across runs and equal to `T.F0` to all printed digits. `nsteps` is built as warm 2400 + guard + acc 1350 (`boxstudy.py:1147, 1469`; `trackA_energy.py:925`).

**Campaign B's analysis frequency is 5.827786408327289 GHz, taken from configuration and not reconstructed from beta and eps_eff.** This answers the reviewer's Q1 demand for that campaign.

The snap is a no-op here by construction, and the source says so. An earlier draft of this section flagged a tension: a 1350-step analysis window gives a bin spacing of about 1.457 GHz, so a requested tone would normally be displaced by up to half a bin. It is not displaced, because `F0` was chosen to sit exactly on that grid. From `tools/host/box/trackA_energy.py:84-91`:

    # The audit's own tone.  A run never analyses the requested tone itself:
    # studies.snapped_tone (studies.py:2622) snaps it onto the accepted window's
    # DFT grid, f0 = max(1, round(f_target * n_acc * dt)) / (n_acc * dt).  At the
    # production window (n_acc=1350, dt=5.084199652082656e-13 s) this value sits on
    # that grid exactly -- f*1350*dt = 4.000000 -- so the phasors the bookkeeping
    # accumulates carry the same tone the dump advertises (plane_f), and
    # install_dump_hook can hold the two to 1e-12 rather than warn.
    F0 = 5.827786408327289e9      # tone frequency of the audit's own phasor

Verified independently: `f_target * span = 5.827786408327289e9 * 1350 * 5.084199652082656e-13 = 4.00000000000000000`, `k = 4`, `f0 = 4/span = 5827786408.327289` Hz, within 2e-16 relative of `F0`. The recorded geometry key `f` is this snapped value (`emfit/studies.py:4830`: `"f": f0, "f_target": float(f_target)`), and `trackA_energy.py` contains no `"f":` key, so nothing overwrites it downstream.

Campaign B therefore carries two phasors on the same path - the audit's own at `F0` (`trackA_energy.py:712`: `ph = np.exp(-2j * np.pi * self.f0 * self.n * self.dt)`) and the station DFT from `microstrip_wave` - and the module asserts in-source that they coincide at the production window. There is no frequency skew on the steady-state side, and the ~9 ppm provenance bias that a snap would have introduced does not exist.

## 4. Pulse campaign (Campaign A) - the analysis frequency is an accident

Two different frequencies exist on this path and they do not agree.

**Carrier.** `tools/host/pulse-reflection/run_pulse.py:54`: `F_PULSE = 5.83e9  # s4: MS_F_PULSE_GHZ, NOT the CW tone 5.827786408e9`, injected at `run_pulse.py:1231-1232`: `cfg["excite"] = "pulse"` / `cfg["f_pulse"] = float(F_PULSE)`.

**Analysis frequency.** The string `f_target` does not occur in `run_pulse.py` at all, so the keyword default `f_target: float = MS_F_TARGET` (`emfit/studies.py:2737`) applies, and `emfit/studies.py:1186`: `MS_F_TARGET = 6.0e9`. On the pulse path `n_warm` is forced to 0, so `n_acc = nsteps = 3200`, with `dt = 0.99*cell/(c0*sqrt(3)) = 5.084199652082656e-13 s` (`emfit/evolve.py:74`, `boxstudy.py:30`). Then:

    span = 3200 * 5.084199652082656e-13 = 1.6269438886664e-09 s
    k    = round(6.0e9 * span) = 10
    f0   = 10 / span = 6146493477.5326548 Hz

against the stored `study_f0 = 6146493477.5326862 Hz`, relative difference **5.1e-15**. The bin grid is 614.649 MHz; the bins bracketing the carrier are `k=9 -> 5.5318 GHz` and `k=10 -> 6.1465 GHz`.

Campaign A is therefore analysed at **6.1465 GHz**, which is

- 5.4 % above the 5.83 GHz carrier that actually drives the wavelet,
- 2.4 % above the 6.0 GHz default that was requested but never deliberately chosen,
- the upper of two adjacent bins, selected by rounding, on a grid whose spacing is 10.5 % of the carrier.

All six box widths report the same `study_f0` because the analysis window never changed.

**This is the substance of the Q1 defect.** Campaign A's propagation constant, and every `eps_eff` derived from it, are normalised at a frequency fixed by (a) a default library constant `MS_F_TARGET = 6.0e9` that this driver never overrides and (b) a 615 MHz rounding grid - not by any decision about the physics.

## 5. Correction to my own earlier tables

Campaign B's `run.log` carries **two distinct propagation constants per run**: a station/record-level fit and a `loss_fit` value. The logged `eps_eff` is computed from the **station** beta. My earlier summary tables quoted the `loss_fit` beta, which is higher by 6.5e-5 relative.

| run | station beta (rad/m) | loss_fit beta (rad/m) |
|---|---|---|
| 20261127T193316Z-box3d-stripw-12-nc30 | 122.45238150592881 | 122.46032975587906 |
| 20261127T180218Z-box3d-stripw-12-pml12 | 122.93748803683832 | 122.94728992427720 |
| 20261127T220932Z-box3d-pec-sidewall-nc18 | 122.25872740132400 | 122.26007898706426 |

Pairing the station beta with the logged `eps_eff` reproduces the stored `f` exactly; pairing the `loss_fit` beta does not. The reported "1.2e-4 scatter in recovered k0" was this mis-pairing. There is no code mystery.

## 6. What this does and does not settle

Settled: both campaigns now have a frequency derived from configuration and code, with no inversion through `eps_eff`.

Not settled, and the reviewer's to rule on:

1. Whether a phasor extracted at 6.1465 GHz from a wavelet whose carrier is 5.83 GHz is a valid measurement of that structure. The field is broadband, so a component at 6.1465 GHz exists; but it sits above the carrier where the pulse spectrum has rolled off, and a rectangular-window DFT leaks. Signal-to-noise and leakage were not quantified.
2. Whether the two campaigns may be compared at all. They sit at 5.827786 GHz and 6.146493 GHz, 5.4 % apart, and the pulse-side value was not chosen. The 25 ppm cross-campaign agreement is an agreement across that gap, not a validation.
3. What the intended Campaign A frequency is.

## 7. Required changes

- Any reported result must record the **snapped** analysis frequency `f0` next to the requested one, together with the bin grid `1/(n_acc*dt)`.
- Future manifests must record `nsteps`, `n_warm`, `dt`, requested `f_target`, and effective `f0`.
- To analyse at a chosen frequency, `n_acc` must be chosen so that `f0 = k/(n_acc*dt)` equals it; with `dt = 5.0842e-13 s` a 0.1 % tolerance needs of order 3.4e5 steps and 1 % needs of order 3.4e4. No run in either campaign was configured that way. Alternatively the extraction must stop forcing integer-bin alignment.
