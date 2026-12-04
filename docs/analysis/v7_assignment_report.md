# The v7 assignment: implementer's report, part A1

Status: analysis document. Answers assignment **A** of `docs/design/te_rulings_v7.md:198-203`, under that
ruling's finding at `:73-86` that "the campaign bandwidth is not established" and its prohibition at `:86`.
Delivered so far: **A1 only** — the source definition, and the bandwidth it fixes. A2 (identifiability
across a range, singular values, conditioning, noise) and items B-E are not in this document.

---

## A1. The source definition, and what bandwidth it fixes

Everything below is arithmetic on frozen constants and on the two functions that launch the pulse. No
solver was run, nothing was measured, no bandwidth is chosen or recommended, and no identifiability
statement is made. The question answered is exactly R2's first bullet (`te_rulings_v7.md:79-80`): what
bandwidth the *actual source definition* fixes. Because `DT_FROZEN` is frozen in seconds, every width is
reportable in Hz as well as fractionally; the fractional form is the one the campaign cannot re-declare (§3.3).

### 1. The source, traced to the line that launches it

`run_pulse.py:1155-1157` injects `excite="pulse"`, `f_pulse=float(F_PULSE)`, `nsteps=NSTEPS` into the
resolved config; the solve is `studies.microstrip_wave` (`run_pulse.py:1801`); the drive is applied at
`studies.py:4012-4018`:

```python
        if excite == "pulse":
            # The wavelet, not a tone.  ``t0 = 2 / f_pulse`` puts the peak well
            # past the start of the record: a Ricker evaluated at ``t = 0``
            # with that centre is ~1e-17 of its peak, so nothing is launched
            # at step 0 and the record is the whole of a clean pulse.
            drive_now = float(drive) * float(
                ricker(n * dt, 2.0 / f_pulse, f_pulse))
```

`ricker` is the two-parameter form, whose reference copy in the driver states it verbatim
(`run_pulse.py:80-81`; `:76-78` records that this copy is for self-tests only and that the solver has its
own implementation in `emfit/evolve.py`):

```python
    a = math.pi * float(fmax) * (float(t) - float(t0))
    return (1.0 - 2.0 * a * a) * math.exp(-a * a)
```

So the launched sequence is `v[n] = (1 - 2a^2) exp(-a^2)`, `a = pi*f0*(n*dt - 2/f0)`, `f0 = F_PULSE =
5.83e9 Hz`, with `t0 = 2/f0` (`studies.py:4013`, `run_pulse.py:86`) and no source transfer function between
`drive` and the lumped injection (`studies.py:4022`). `run_pulse.py:53` records why `f0` is that number and
not the CW tone: "s4: MS_F_PULSE_GHZ, NOT the CW tone 5.827786408e9"; `studies.py:1240-1243` supplies it
and the reason it is a bandwidth statement at all: "A Ricker's spectrum peaks at its own fmax". The one
number that sets the centre also sets the shape: the drive is not a tone with a numerical envelope, and its
width is not a free parameter anywhere in the tree.

### 2. Established constants

Full printed precision, quoted; derived rows name the derivation instead of a path.

| Symbol | Value | Unit | Source |
|---|---|---|---|
| `CELL` | 2.6666666666666667e-04 | m | `run_pulse.py:45` |
| `DT_FROZEN` | 5.084199652082656e-13 | s | `run_pulse.py:46` ("ASSERTED, never recomputed") |
| `F_PULSE` | 5.83e9 | Hz | `run_pulse.py:53` |
| `NSTEPS` | 3200 | steps | `run_pulse.py:52` |
| `STATIONS` | (18, 60, 120, 200) | x cells | `run_pulse.py:56` |
| `V_P` | 2.97546e8 | m/s | `run_pulse.py:54` |
| steps/cell, `CELL/(V_P*DT_FROZEN)` | 1.7627552605293162 | steps/cell | `run_pulse.py:68-70` |
| `t0 = 2/F_PULSE` | 3.4305317324185247e-10 | s | `run_pulse.py:86`, `studies.py:4013` |
| `t0` | 674.7437093689398 | steps | `run_pulse.py:86` |
| support half-width, `2.5/(pi*F_PULSE)/DT` | 268.47199166557 | steps | `run_pulse.py:87`, `:93` |
| support end, `t0 + half-width` | 943.2157010345097 | steps | `run_pulse.py:94` |
| period, `1/F_PULSE` | 337.3718546844699 | steps | `run_pulse.py:89` |
| `omega0 = 2*pi*F_PULSE` | 36630970340.85699 | rad/s | arithmetic |
| `omega0*dt` | 0.01862391666624352 / 1.0670718229791079 | rad/step, deg/step | arithmetic |
| `v[0]` | -5.579499975750437e-16 | — | `v[n]` at `n = 0` |
| `max\|v\|` on 0..944 | 0.9999829129652631 | — | max of `v[n]` |

Two consequences, both arithmetic: `v` is non-zero only on steps 0..944 of the 3200-step record, so the
record holds the whole pulse with no warm-up skip, as `run_pulse.py:52` and `studies.py:4013-4016` assert.

### 3. The widths the waveform fixes

Computed from `v[n]` on the record grid `f_k = k/(NSTEPS*DT)` (resolution `df = 614649347.7532686 Hz`;
zero-padded to 204800 samples, peak by parabolic refinement of the rfft magnitude). `B` is the half-width,
`delta = B/f0` the fractional half-width.

| Quantity | Value | Unit | How derived |
|---|---|---|---|
| `f0` | 5.83e9 | Hz | `run_pulse.py:53`, field centre |
| spectrum peak | 5830002618.295471 | Hz | refined rfft peak (raw bin 5829564907.597407); +4.491072849384916e-07 rel. |
| `f_lo`, -3 dB (as `f_lo/f0`) | 3596783709.564954 (0.6169440325154295) | Hz | lowest crossing of `\|U\|^2 = 0.5*peak` |
| `f_hi`, -3 dB (as `f_hi/f0`) | 8404022771.585152 (1.4415133398945372) | Hz | highest crossing of `\|U\|^2 = 0.5*peak` |
| `B_3dB` | 2403619531.010099 | Hz | `(f_hi - f_lo)/2` |
| **`delta_3dB = B_3dB/f0`** | **0.41228465368955386** | — | ratio; full width/`f0` = 0.8245693073791077 |
| `f_lo` / `f_hi`, -20 dB | 1139755306.3417556 / 12891722227.236074 | Hz | crossings of `\|U\|^2 = 0.01*peak` |
| `B_20dB` | 5875983460.44716 | Hz | `(f_hi - f_lo)/2` |
| `delta_20dB` | 1.0078873860115196 | — | `B_20dB/f0` |
| `f_bar` | 6202222652.641259 | Hz | `\|U\|^2`-weighted one-sided mean; `f_bar/f0 - 1` = 0.0638460810705419 |
| `B_rms` | 2004634422.298939 | Hz | `\|U\|^2`-weighted second moment |
| `delta_rms` | 0.3438480998797494 | — | `B_rms/f0` |
| `Q = f0/(2*B_3dB)` | 1.2127543325357313 | — | ratio |
| `df = 1/(NSTEPS*DT)` | 614649347.7532686 | Hz | record grid; `f0/df` = 9.485082870925405 |
| `2*B_3dB/df` | 7.821108213312399 | bins | ratio; 8 of 3200 bins at or above half peak |

§3.1 The three conventions disagree and nothing selects one. `delta_3dB = 0.41228465368955386`,
`delta_rms = 0.3438480998797494` and `delta_20dB = 1.0078873860115196` describe the same waveform and differ
because "the bandwidth" is computable only under a stated criterion: `delta_3dB/delta_rms` =
1.1990313566767945, `delta_20dB/delta_3dB` = 2.444639588187167, and §4(iii) records that the tree fixes no
criterion. (The peak row is a discretisation artefact, not a source property: the analytic spectrum is
proportional to `f^4 exp(-2(f/f0)^2)`, maximal exactly at `f0`.)

§3.2 Independent checks. The -3 dB condition is analytically the root pair of `x^4 exp(-2x^2) = 0.5`, found
by `brentq` at 0.616944174684549 and 1.4415132500606624 and giving `B/f0 = 0.41228453768805673` — relative
deviation -2.3044081676193429e-07 from §3; the -20 dB roots are 0.1955025364203734 and 2.2112711660642748,
deviation 6.231914606580347e-08. Re-evaluating on an 8192-step window changes `|U|` by the ratio
0.9999999899324254, so truncation at 3200 steps is negligible: the widths are the wavelet's, not the
record's. Neither check involves the solver.

§3.3 The fractional width does not depend on `F_PULSE`. `delta_3dB` recomputed at `f0` = 2e9, 5e9,
5.827786408e9, 5.83e9 and 6.5e9 Hz is 0.412288002510945, 0.41228544231472836, 0.4122848439957971,
0.41228465368955386 and 0.4122848139366822 — 3.3e-6 of spread over a factor 3.25 in `f0`. `F_PULSE` moves
the centre and leaves the fractional width alone; no setting of the frozen constant makes it narrow or wide.

### 4. What the waveform does and does not fix: the defensible range

The assignment (`te_rulings_v7.md:200-201`) asks for the analysis to be "extend[ed] across a defensible
bandwidth range", `:79-80` for the bandwidth "from the actual source definition, or explicitly report that
it remains unknown". The answer separates into three buckets; A1 fills only the first.

**(i) Fixed by the code — one point, not a range.** Waveform family and centre: a Ricker at
`F_PULSE = 5.83e9 Hz`, `t0` = 674.7437093689398 steps, support 0..944 of 3200 steps. Its widths:
`delta_3dB` = 0.41228465368955386, `delta_rms` = 0.3438480998797494, `delta_20dB` = 1.0078873860115196,
`Q` = 1.2127543325357313. The grid they are observed on: `df` = 614649347.7532686 Hz, `f0/df` =
9.485082870925405, `2*B_3dB/df` = 7.821108213312399 (`k` = 6..13, 8 bins at or above half peak). And their
scale invariance (§3.3), which makes them properties of the waveform and not of one frequency setting. These
are single values; A1 does not widen them into a range.

**(ii) Declared by the campaign — asserted, not derived.** That the physical source is a Ricker centred at
`MS_F_PULSE_GHZ = 5.83` (`studies.py:1243`), and that this is the drive the rig intends: `run_pulse.py:53`
asserts it against the CW tone 5.827786408e9 but cites `s4`, not a measurement, and the 0.038% difference
between those numbers is far below the width in (i) — no document read here measures either against
hardware. That the 3200-step record is "the whole record analysed" (`run_pulse.py:52`). That
`drive * ricker(...)` through `_drive_lumped` is the entire source model, i.e. no connector, cable, source
or antenna response intervenes (`studies.py:4017-4022`) — an assumption the runs are made under, not a
result in the tree.

**(iii) Fixed by nothing in the tree.** Which criterion names "the campaign bandwidth": -3 dB, RMS and
-20 dB give 0.4123, 0.3438 and 1.0079 and no source, spec or prereg section read here selects one, so every
downstream number inherits that choice, and A1 does not make it. The bandwidth *range* over which the
two-station analysis is to be extended: neither `te_rulings_v7.md`, `route_c_model_spec_v1.md` nor
`se_mapping_v1.md` fixes any interval, so the range is an analysis input that has to be declared, and
declaring it is not an A1 act. Any realised-source spectrum: §3's widths are of the *nominal* sequence, and
jitter, amplitude droop, driver nonlinearity and the receiver path are absent numbers, not small ones. Any
link between the drive's bandwidth and the record's resolution requirement: the grid in (i) follows from
`NSTEPS` alone.

**Station separations, for the pairs the ruling pairs.** Arithmetic only, from `STATIONS` and the frozen
table (`run_pulse.py:192-197`), with the half-period of `f0` = 168.68592734223495 steps; these are
separations, and no statement is made here about what they resolve.

| Pair | `dt` (steps) | Separation (cells) | `dt` in cycles of `f0` | `dt` in half-periods of `f0` |
|---|---|---|---|---|
| 18-60 | 74.03572094223128 | 42 | 0.21944842142055349 | 0.43889684284110697 |
| 60-120 | 105.76531563175897 | 60 | 0.31349774488650495 | 0.6269954897730099 |
| 120-200 | 141.0204208423453 | 80 | 0.4179969931820066 | 0.8359939863640132 |

Pairing follows `te_rulings_v7.md:120-127` (18-60 conditional there and in
`port_termination_design_note.md:702-705`, `offline_referral_protocol_v1.md:291-299`): {60-120} and
{120-200} primary, {18-60} conditional. The arrivals differenced are recomputed from the constants and agree
with the frozen table to its printed digit: `t_inc` = 694.1340172347623 / 768.1697381769935 /
873.9350538087525 / 1014.9554746510978 steps for cells 18 / 60 / 120 / 200.

**Cross-check against `se_mapping_v1.md`.** Its factor is `1/(W*sigma)` with `W = omega0*dt` =
0.01862391666624352, giving 0.134235995832785 at `sigma = 400` (`:865`, `:885`, `:901`) and
1.3423599583278498 at `sigma = 40` (`:866`, `:886`, `:902`); against the waveform those sit
`delta_3dB/0.134235995832785` = 3.0713420132341276 and `1.3423599583278498/delta_3dB` = 3.255905710569167
away, so `sigma = 400` and `sigma = 40` are declared grid points bracketing the drive's own width by about 3
either way, not campaign values — the same finding as `sigma_eff` = 156.15732165421886 (from `delta_rms`)
and 130.2362284227667 (from `delta_3dB`).

**Cross-check against `route_c_model_spec_v1.md`'s NOT ESTABLISHED judgement, with one correction.** §2.9
(`:327-341`) is a symbol table of quantities recorded NOT ESTABLISHED (`v`, `x_b`, `tau_s`, `kappa`,
`alpha`, `e_s` statistics, `Gamma_b`, `Gamma_src`) and holds **no bandwidth row**, so the campaign-bandwidth
gap is not recorded there and should not be attributed to it; the nearest real statement is §4.3
(`:490-504`) — "The actual conditioning on this rig's template is NOT ESTABLISHED" (`:499`), its projection
argument flagged "[DER, as a projection argument — not a computed value for this pulse]" (`:496-497`), and
"badly conditioned, by an amount nobody has measured here" (`:504`). For the *drive waveform* that gap is
now closed: §3 computes this pulse's widths rather than projecting them, and §3.2 shows them agreeing with
the analytic form to 2.3e-7. What §4.3 leaves open, and A1 does not touch, is the conditioning of the
recorded template — the three column inner products on a recorded incident window, which belongs to A2.

## A2. Conditioning of the recorded template: reproduction of the published spectra, and a bandwidth sweep

**Status: REPRODUCED IN STRUCTURE, NOT IN DIGITS — and the one published number that is
NOT a property of the model at all is identified.** This section recomputes the singular-value
spectra of `se_mapping_v1.md` §8.4 (`:900-902`) and §8.2 (`:866-873`) from
`route_c_model_spec_v1.md` eq. 2.5 / eq. 2.12 analytically (no finite differences), and then
sweeps the one parameter that governs the whole question — the fractional bandwidth δ.

### A2.1 The three claims, separated

The source text states three different kinds of thing under one heading. They get three
different verdicts, and it matters which is which:

| # | claim in `se_mapping_v1.md` | kind | verdict |
|---|---|---|---|
| C1 | at a pure tone the 6×6 two-station Jacobian has **rank 4 of 6** analytically | algebraic | **REPRODUCES** — exactly, and structurally (A2.3) |
| C2 | "5 of 6 counted at 1e-9" | numerical | **REPRODUCES AS A NUMBER, FAILS AS A CLAIM** — it counts the FD residue, not the model (A2.3) |
| C3 | the SV tables `45.748, 18.828, 18.828, 18.828, 1.623, 1.033e-2` (σ=400 steps) and `16.833, 7.470, 5.853, 3.886, 3.190, 2.85e-2` (σ=40 steps) | numerical, at a stated bandwidth | **PARTIALLY REPRODUCES** — 4–5 of 6 values to ≤5e-3 *only after* fitting two undocumented column scales; one σ row keeps 16 % and 37 % discrepancies (A2.4) |
| C4 | the tone-row SV list `132.86 … 2.926e-8` | numerical, at zero bandwidth | **DOES NOT REPRODUCE** — the relative pattern is off by a factor ≈31 and is not reachable by any diagonal rescaling of the Jacobian (A2.4) |
| C5 | V/I proportionality residual 1.1e-11 / 1.0e-11 / 1.2e-11; stacked factor `1 + 1/64.3839² = 1.00024124` | arithmetic | **REPRODUCES** — 1.00024124 to 9 s.f. (independent of everything else here) |

None of A2.1's numbers are measurements on data. C1–C5 are all statements about the *model
manifold*; the recorded template is not computed anywhere in this section (A2.8).

### A2.2 The construction I declare, and the seven conventions the sources leave free

Every number below comes from this Jacobian, stated in full so it can be re-derived or refuted:

* record: `N = 3200` samples, `n = 0 … 3199`; `dt = 5.084199652082656e-13 s`;
  carrier `ω₀ = 2π·5.83e9·dt`, i.e. `W = 0.01862391666624352 rad/sample`;
  `1.0670718229791079 °/sample`, `1.7627552605293162` samples/cell.
* template (eq. 2.5): `p(n) = E(n)cos(W n)`, `q(n) = E(n)sin(W n)` with the **analytic
  columns** `∂r/∂a = p`, `∂r/∂b = −q`, `∂r/∂τ = −(a p′ − b q′)` (`′= d/dx`, `x = n − τ`).
  No finite differences anywhere; the "tone" row uses `E ≡ 1` exactly.
* envelope: `E(x) = exp(−δ²W²(x − t₀)²)`, `t₀ = 1600` (record centre). Its one-sided spectral
  standard deviation is **exactly** `σ_ω = δW` (verified numerically, and via
  `∫|E′|²/∫|E|² = (δW)²` to machine precision), so δ is *defined* as `σ_ω/ω`.
* stations at `x_s` cells; `τ_s = (x_s − x_b)/v`; `v = 0.5672937261294697 cells/sample`
  (`= 2.97546e8 m/s`), `x_b = 440` cells; parameter vector `(a₁,b₁,a₂,b₂,v,x_b)`.
* geometry columns: `∂r_s/∂v = −(x_s−x_b)/v² · ∂r_s/∂τ_s`, `∂r_s/∂x_b = (1/v)·∂r_s/∂τ_s`.
* two spectra are reported: **natural units** (`v` in cells/sample, `x_b` in cells) and
  **column-equilibrated** (each column divided by its 2-norm, so the spectrum is unit-free).
* rank is counted at `s_i/s₁ > 1e-9` and `> 1e-12`.

The sources fix **none** of: record length N, the station pair, x_b, the template
normalisation, the units of v and x_b, the σ→bandwidth map used in §8.2's "σ = 400 steps"
label, or the FD step behind the 3.5e-8 residue. Those are seven free conventions; the
published digits are a function of them (A2.4), and the *exponents* in A2.5 are too.

### A2.3 C1/C2: the rank claim is exact, and "5 of 6" is the finite-difference residue

With analytic columns at an exact tone (`E ≡ 1`, δ = 0) the two-station Jacobian has rank **4**
of 6, and this is a theorem, not a numerical accident: at a tone `r_s` lies in a 2-dimensional
subspace per station (2 real numbers `α_s, β_s`), so the data manifold is 4-dimensional; the
per-station null direction is the phase rotation `(δa, δb, δτ) = (−W b, W a, 1)`, exactly
satisfied because at a tone `A = (a+jb)` and the data coefficient `c = A e^{−jWτ}` are related by
`dA/dτ = jW A`. Measured: at δ = 1e-9 the two smallest relative SVs are `8.548e-18`,
`3.884e-19`, and the leakage of the analytic null direction `‖J n̂‖/s₁` is `2.215e-18` — i.e.
the degeneracy is exact to roundoff, which is the *strongest possible confirmation* of C1.

C2 does not survive the same treatment. The published 5th and 6th SVs are `4.620e-6` and
`2.926e-8`, and `4.620e-6/132.86 = 3.478e-8` is **the published FD residue, 3.5e-8** — the two
numbers are the same number. So "5 of 6 counted at 1e-9" is a statement about the size of the
finite-difference error in the published Jacobian, elevated to a threshold: the count would go
to 4 of 6 or to 6 of 6 for a better or worse difference scheme, with the model unchanged. This
is exactly the failure mode A2 exists to catch. My own columns give 4 of 6 at both thresholds —
the honest count — and reach 6 of 6 as soon as δ > 0 (A2.5).

The published tone row can be inverted against the sweep: the 5th relative SV obeys
`s₅/s₁ = 0.74 δ²` over two decades (A2.5), so `3.478e-8` corresponds to an **effective
δ ≈ 2.2e-4** — the nominal "tone" in §8.4 is a band-limited template at 0.02 % fractional
bandwidth, not a tone. Report the rank, not the count.

### A2.4 C3/C4: the published digit columns

Reconstruction at the declared stations `(18, 60)` cells, `x_b = 440`, unit template, unit
amplitudes, with the §8.2 envelope read literally as `E = exp(−(n−t₀)²/2σ²)` (σ in samples,
`δ = 1/(√2 σ W)`, so σ=400 ↔ δ=0.0952, σ=40 ↔ δ=0.951):

| row | published SVs | my natural-unit SVs | agreement |
|---|---|---|---|
| σ=400 steps | 45.748, 18.828, 18.828, 18.828, 1.623, 1.033e-2 | 878.7, 18.82, 18.82, 18.82, 1.77, 6.109e-3 | **three of six match to 4e-4 with no fitting at all** |
| σ=40 steps | 16.833, 7.470, 5.853, 3.886, 3.190, 2.85e-2 | 376.7, 7.470, 6.895, 3.886, 2.054, 1.358e-2 | two of six match to 4e-7; one station-block SV off by 16 %, one by 37 % |
| tone | 132.86, 55.012, 54.692, 54.532, 4.620e-6, 2.926e-8 | 1864, 24.5, 23.5, 23.5, ~1e-16, ~1e-17 | middle/first = 0.414 published vs 0.0132 mine: **factor 31** |

The repeating `18.828` (σ=400) and the exact `7.470`, `3.886` (σ=40) are not coincidence: they
are the SVs that are essentially pure station-block and therefore insensitive to how the two
geometry columns are scaled. Fitting those two scales `(α for the v-column, β for the x_b
column)` by 2-parameter least squares on the log spectrum:

* σ=400 row: `α = 2.392e-3`, `β = 33.62` reproduces **five of six SVs to ≤4.5e-3** and the
  sixth (`1.033e-2`) to **3.1e-8**. The row is a real computation; I recovered its convention
  to a part in 10³ — but only by fitting two numbers the text never states, and `α, β` are not
  any clean unit conversion (they imply neither m/s, nor cells/sample, nor a relative-velocity
  parametrisation).
* σ=40 row: the same 2-scale family cannot do it — best fit leaves `5.853 vs 6.809` (16 %) and
  `3.190 vs 2.006` (37 %) unresolved, so §8.2's two rows are *not* the same construction with
  the same units, or one of them has a further undeclared choice (the σ→δ map is the obvious
  suspect: at σ=40, δ=0.95 is so wide that the exponent of the envelope matters).
* tone row: **no** diagonal rescaling reaches it (2-scale fit residual 24–27 % on the three
  middle SVs). Its relative pattern is closer to the σ=400 row scaled by 2.904 than to an exact
  tone, so C4's digits appear to come from a template that is neither a tone nor the σ=400 one.

**Verdict on the digits: ILLUSTRATIVE, not reproducible.** They are consistent with a real
computation, but the computation is under-specified by (at least) the two column scales in
addition to the seven conventions of A2.2. Quoting `45.748` alongside a threshold invites a
precision the sources do not support. What *is* reproducible is the rank statement and the
scaling law below.

### A2.5 The bandwidth sweep (the number the sources never quote)

Single station, parameters `(a, b, τ)`, `a=1, b=0, τ=1000`, N=3200, analytic columns.
`s_min/s_max` is the model's conditioning; the leakage column is `‖J n̂‖/s₁` for the *analytic*
tone null direction `n̂ = (−W b, W a, 1)/‖·‖` — i.e. how fast the exact degeneracy dies:

| δ (σ_ω/ω) | σ_env [samples] | s_min/s_max | leakage of n̂ | regime |
|---|---|---|---|---|
| 1e-9 | 2.9e7 | 2.39e-18 | 2.22e-18 | exact null (roundoff) |
| 1e-4 | 3.8e5 | 6.389e-9 | 9.380e-9 | **record-limited** (σ_env ≫ N) |
| 1e-3 | 3.8e4 | 6.98e-8 | 1.25e-7 | record-limited |
| 0.01 | 3.8e3 | 6.209e-5 | 8.700e-5 | record-limited |
| 0.02 | 1.9e3 | 2.1999e-4 | 2.7857e-4 | record-limited |
| 0.05 | 759 | 7.572e-4 | 7.900e-4 | resolved |
| 0.10 | 380 | 1.7888e-3 | 1.7889e-3 | resolved |
| 0.20 | 190 | 3.7234e-3 | 3.7234e-3 | resolved |
| 0.30 | 127 | 5.6815e-3 | 5.6819e-3 | resolved |
| **0.343848** | **111** | **6.6851e-3** | **6.6904e-3** | **campaign (A1)** |
| 0.60 | 63 | 1.1409e-2 | 1.1999e-2 | resolved |
| 1.00 | 38 | 1.2887e-2 | 1.4690e-2 | very wide |

Two findings that the flat statement "degenerate at a tone" hides:

1. **The exponent is not universal.** `s_min/s_max ∝ δ^1.99` for δ ≤ 0.02 and `∝ δ^1.3–1.5`
   for δ ≥ 0.05. The crossover sits where `σ_env` crosses the record half-length (~1600
   samples): a Gaussian envelope much wider than the record is a *truncated paraboloid*, with a
   curvature set by N rather than by δ. So the published exponent — and therefore the published
   digits at any given bandwidth — depends on an N the sources never state (A2.2). Any future
   quoting of this ratio must be quoted as a pair (δ, N).
2. **At campaign bandwidth there is no near-degeneracy left to worry about.** δ = 0.3438 is
   two orders of magnitude above the regime where `s_min/s_max < 1e-3`; the ratio is 6.7e-3 and
   the leakage is the same to 8e-4 relative, i.e. the analytic null direction is no longer
   special — it is the SVD's weakest direction. §4.3's "badly conditioned [on this rig's
   template], by an amount nobody has measured here" is, for *this declared template*, measured:
   the answer is "not badly".

### A2.6 Six parameters, two stations: the angle is the whole physics

`(a₁,b₁,a₂,b₂,v,x_b)`, equilibrated columns, campaign δ=0.343848, `x_b = 440` cells:

| δ | equilibrated s_min/s_max | condition number |
|---|---|---|
| 1e-9 | 9.5e-17 | roundoff-limited |
| 1e-6 | 7.35e-13 | 1.4e12 |
| 1e-3 | 7.34e-7 | 1.4e6 |
| 0.01 | 7.16e-5 | 1.4e4 |
| 0.10 | 2.12e-3 | 471 |
| **0.343848** | **7.06e-3** | **142** |
| 0.95 | 1.06e-2 | 94 |

and the `s₅/s₁` entry obeys `∝ δ²` over 1e-6…1e-2 (i.e. the joint degeneracy is lifted at
*quartic* order in the eigenvalue — the second-order statement of §4.3 holds for the
single-station 3-parameter problem, not for the 6-parameter one; the two stations' phase
rotations are lifted by a *common* envelope curvature, which cancels to one further order).

Station-separation scan at campaign δ, equilibrated, `x_b = 440`:

| stations [cells] | Δτ [steps] | Δθ [°] | SVs (equil.) | s_min/s_max | cn |
|---|---|---|---|---|---|
| (18, 60) | 74.0 | 79 | 1.711 1.001 0.999 0.999 0.270 0.0121 | 7.06e-3 | 142 |
| (60, 120) | 105.8 | 113 | 1.710 1.002 0.999 0.999 0.270 0.0197 | 1.15e-2 | 51 |
| (120, 200) | 141.0 | 150 | 1.708 1.005 0.999 0.999 0.270 0.0326 | 1.91e-2 | 31 |
| (18, 120) | 179.8 | 192 | 1.709 1.005 0.999 0.999 0.270 0.0314 | 1.84e-2 | 32 |
| (60, 200) | 246.8 | 263 | 1.704 1.012 0.999 0.999 0.270 0.0506 | 2.97e-2 | 20 |
| (18, 200) | 320.8 | 342 | 1.701 1.017 0.999 0.999 0.269 0.0608 | 3.57e-2 | 16 |

The three largest SVs are untouched by geometry (they are the per-station amplitude block);
*all* of the geometry information lives in the fifth and sixth SVs, and the conditioning
improves monotonically with separation as `cn·Δτ ≈ 5.1e3` steps (scatter ±14 % for
Δτ ≥ 106 steps; the 74-step pair sits a factor 2 above the law). In degrees: `cn ≈ 4.8e3/Δθ` —
i.e. the resolvable velocity/position pair improves linearly in the *interval in degrees of
phase*, which is the practical statement the two geometry parameters deserve, and it is not in
the sources. At campaign δ the 6-parameter problem is a factor 10–20 better conditioned than
the 3-parameter one at the same bandwidth (142 vs, effectively, the same order): adding a
second station buys geometry, not amplitude.

### A2.7 The campaign row, and a convention (C4 item D)

A1's bandwidth numbers reproduce from the drive moments to ≤3e-7 (`w = |U|² ∝ f⁴e^{−2(f/f₀)²}`
analytic: `f̄ = 6202222652.640941`, `B_rms = 2004634422.2993803`,
`δ_rms = B_rms/f₀ = 0.3438480998798251` vs A1's `0.3438480998797494`, rel 2.2e-13;
`δ_3dB = 0.4122845376880556` vs A1's `0.41228465368955386`, rel 2.8e-7; the two differ by the
factor 1.1995 A1 reports). A1's `σ_eff = 1/(W δ_rms) = 156.157…` steps is exactly the width of
the Gaussian envelope that reproduces the campaign δ, `σ_env = σ_eff/√2 = 110.42` steps
(A2.5, bold row) — so A1's widths and this table are one object, not two.

One convention is genuinely open, and it is the estimator-vs-data question flagged as C4 item
(D): **which δ does the model's second-order term use?** The model's own expansion parameter is
`σ_ω/ω̄` about the *centroid* of the one-sided spectrum, which for the campaign drive is
`B_rms/f̄ = 0.3232122635013427` — a factor `1.06385` below `B_rms/f₀`. `f₀` is A1's drive label
(`F_PULSE`), not the spectral centroid. I do not resolve this here: it is a one-line
parametrisation choice and it moves every leakage estimate in A2.5 by 6 %, in a direction that
depends on the template. Declaring `δ_rms = B_rms/f₀` (A1) as the A2 quantity is defensible;
silently mixing the two is not.

### A2.8 What A2 does not establish

Everything above is model-manifold algebra on **declared synthetic templates**. The recorded
template is not computed: no window of recorded incident field, no measured `p`/`q`, no
`Γ_b`, no `κ`. In particular:

* the three column inner products on a **recorded** incident window — the thing §4.3 leaves
  NOT ESTABLISHED and A1 does not touch — remain NOT ESTABLISHED;
* the published digit columns of §8.2/§8.4 should be read as **ILLUSTRATIVE**, and the
  "5 of 6" count should not be read at all (A2.3);
* a claim of the form "the estimator is degenerate" is a claim about `J` from the model
  (measured here) *and* about noise-weighted data (not measured here); the second of those is
  the C4 item (D) above and is not settled by any number in this section.

---

## B1. Anti-vacuity audit, C1-C5

Five frozen gates read against the artefacts that claim to discharge them, at this commit and no other:
C1 at `prereg_pulse_reflection_v6.md:675-692`, C2 `:694-709`, C3 `:711-727`, C4 `:729-747`, C5
`:750-767`. The rule applied is statement (iii) of `docs/design/c_gate_amendments.md:236-240` — does the
pass condition move when the quantity the gate qualifies moves? Nothing here was run to make a gate look
better: the prereg is byte-identical to the state audited (`9852a6a4…5b1b2`), no source file was edited,
and A1 and A2 above are untouched. Evidence is file reads and greps; no solver was run for this section
and no campaign number is quoted from it.

Four labels, with these meanings and no others:

* **INDEPENDENT TRUTH** — the truth value is fixed outside the estimator under test (analytic, injected
  by the test, or a physical standard) and perturbing the qualified quantity moves the verdict.
* **CONDITIONAL TRUTH** — the verdict moves, but only for records the test itself builds from the same
  frozen geometry the estimator assumes; it establishes the machinery, not the physical claim.
* **VACUOUS** — the pass condition holds for every value of the qualified quantity, including a null
  estimator. A gate that cannot fail licenses nothing.
* **NOT BUILT** — no artefact implements the acceptance test; there is no verdict to audit.

Artefacts read, and what else exists:

| Gate | Artefact | Size | Anything else in the tree |
|---|---|---|---|
| C1 | `emfit/pulse_probe_pairing.py`, `tests/test_c1_pulse_probe_pairing.py` | 885 / 471 L | — |
| C2 | none | — | `modal.py:56-68`, `mode2d.py:2402`, `ports.py:1737` are ingredients no call site applies |
| C3 | `tests/test_c3_synthetic_gamma.py` | 781 L | the only `emfit` import is `emfit.ports` (`:75`) |
| C4 | none | — | `analyze_offline_referral.py:802` records the absence in the tree's own words |
| C5 | `emfit/settle.py`, `tests/test_c5_settle_window.py` | 435 / 279 L | — |

### The table

| Gate | What the prereg asks for | Truth independent? | Params fixed before the run? | Responds to error? | Verdict |
|---|---|---|---|---|---|
| C1 | one coherent `V`/`I` pair at one plane, ratio against a named `Z0` inside a declared bar (`:677-684`) | **yes** — bar is `k√2 σ Z0` on declared acquisition noise, `Z0` named from Part 1 §4.4 | **yes** — the bar is a zero-argument declaration (`:686-687`) | **yes** — 1.3× current → 54.4 bars; one-sample slip → 4.38 bars; both FAIL | **INDEPENDENT TRUTH**, two caveats |
| C2 | `\|Γ\|` computed twice from one record, once per candidate impedance, plus the induced shift as a complex bar (`:700-703`) | n/a — nothing computes it | n/a | n/a | **NOT BUILT** |
| C3 | analytic `Γ` on synthetic records, three cases (`:716-720`) | **arm B only** — truth from `math`, never from the splitter | **yes** for bars and grid; **no** for `β`, which cases ii/iii are handed | **yes** — five mutations caught | **CONDITIONAL TRUTH** (case i non-evidential; ii/iii conditional) |
| C4 | known sub-step delay, the campaign picker, bias and uncertainty reported apart (`:734-741`) | n/a — no picker, no injection | n/a | n/a | **NOT BUILT** |
| C5 | window at or beyond the settle length, or the residual bounded below a stated tolerance (`:755-761`) | **partly** — settle length measured off the record, but both synthetic arms inject the geometry it inverts | **yes** — tolerance is keyword-only with no default | **yes** for the window: 3200 steps FAIL, 40 000 PASS-SETTLED | **CONDITIONAL TRUTH** (branch 1 hard, branch 2 arranged) |

### C1 — the pairing is discriminated; the number is not

* The bar is a declaration, not a fit. `section_impedance_bar()` (`pulse_probe_pairing.py:330`) takes no
  argument and returns `k√2 σ Z0` = 0.2037474753929583 Ω = 0.4243 % of the section (`σ` `:213-225`,
  `BAR_COVERAGE` `:229`); T0 (`test_c1…:139-152`) fails a call that tries to supply one.
* The verdict moves with the pairing rather than with amplitude. A current scaled by 1.3 gives
  `z = Z0/1.3`, 54.392829 bars, `FAIL-DISAGREEMENT`, while the nine field checks still pass
  (`:207-211`). A one-sample origin slip gives 4.382661 bars and `Δ.imag = −0.892917` (`:232-264`),
  where the same slip read as a raw time-domain ratio is 0.041 bars — it would pass. That one
  comparison is C1's whole anti-vacuity content: the gate discriminates what a naive measurement of the
  same record cannot.
* **Caveat 1, invariance to the impedance.** The test synthesises `CURRENT = WAVE / c1.Z0_SECTION_OHM`
  (`test_c1…:76-77`), so the ratio returns `Z0` for *any* value of it. C1's pass is therefore silent on
  whether 48.0237405 Ω is the correct section impedance; that is C2's subject and C2 is not built
  (below). The gap is not closed here, and `:211` states the constant is "never an input to the
  measurement" — true of the comparison, not of the record.
* **Caveat 2, monotone in a declared σ.** T5 (`:324-359`) widens `SIGMA_COMPLEX_REL` by 10× and the same
  one-sample slip flips to `PASS-AGREEMENT` (`:348-353`). `σ` is declared, not measured, and says so
  (`:213-216`), so the pass/fail boundary is a chosen number — defensible, but chosen.
* T6 (`:361`) is the file's own negative control: the circular arm `I := V/Z0` passes on 3/3 arms, which
  is why the other arms cannot be replaced by it.

### C2 — no artefact

* The requirement (`:696-703`): one record, `|Γ|` computed twice, once per candidate impedance, with the
  induced shift taken from the Part 1 §4 sensitivity at the reported `Z0` and carried as a complex bar;
  "a single `|Γ|` with no definition named fails by construction, whatever its value" (`:703`).
* Nothing does this. No `test_c2*` file exists, no `emfit` module places two definitions at one call
  site, and the only bar-qualified `|Γ|` in the tree (`pulse_probe_pairing.py`) compares a ratio of two
  probes against a single `Z0`.
* The ingredients are present and unused for this purpose: `emfit/modal.py:56-68` names all three
  definitions and quotes their spread on a coarse section — 64.3839 Ω power-current against 66.4084 Ω
  electrostatic, 3.06 %; `mode2d.py:2402` (`mode_z0_from_power`, `V²/2P`) and `ports.py:1737`
  (`power_current_check`) are the two implementations C2 asks to see side by side.
* The C1 record cannot supply the missing half either: `Z0` is written into it (`test_c1…:77`), so a
  second definition entered there would move numerator and denominator together and print a zero shift.
* Prior documents agree and claim nothing more: `se_mapping_v1.md:353` says PARTIAL;
  `c_gate_amendments.md:37` and `:308` decline to score C2 because its acceptance is "a printing
  requirement". What this audit adds is that the printing does not exist either.

### C3 — conditional on a `β` it is given

* Truth is analytic and never touches the splitter: `arm_b_truth` (`test_c3…:110-135`) uses `math` only —
  `tan(δ/2)`, `cos(δ/2)`, `+δ/2` — so for the declared mismatch `φ = θ − δ` the verdict has an external
  target (`5.000042e-3`).
* Case (i) is non-evidential and labelled so: matched `φ = θ`, truth `Γ = 0`, `v₊ = 1` (`:81-89`), and
  T2 (`:467`) shows a null splitter passing it. It is kept as an executable regression, not as evidence
  — the honest handling of a case that cannot discriminate.
* Cases (ii) and (iii) are matched in `β`: the estimator is handed the record's own `BETA_HAT = π/2`
  (`:81-89`), so they test the separation algorithm given a correct propagation constant, not the
  constant. Their truths (`|Γ| = 1` at 0.7 rad `:133`; `0.25` at 2.1 rad `:135`; `ARM_TRUTH :167-171`)
  are external to the splitter but not to the test's own grid.
* What does move is the algorithm: five mutations are caught — null splitter `:334`, two variants
  `:343`/`:352`, a swapped pair `:360`, a dropped imaginary part `:365`, a re-fitted `β` `:375`, against
  tests at `:623`, `:636`, `:668`, `:689`, `:710`. The judge keeps ratio and absolute level apart
  (`:295`) because T7 (`:562`) shows a pooled number would hide every arm.
* Residual weakness: `β` is precisely the input the campaign cannot supply — C6's subject, outside this
  section — so (ii)/(iii) are true conditional on a number no gate here establishes.

### C4 — no artefact

* The requirement (`:731-741`): synthetic records carrying a known sub-step delay, the picker the
  campaign intends to use run on them, (a) the mean offset as bias and (b) the propagated or scattered
  uncertainty reported as two separate numbers, judged against 1.5960 steps peak-to-peak (1.1171 if
  18–60 is admitted), with the interpolation resolution explicitly never an error bar.
* Nothing does this. No `test_c4*` file exists; a tree-wide grep for `test_c4`, `c4_phase`,
  `phase_precision` returns only `docs/analysis/se_mapping_v1.md`.
* The tree says so itself: `analyze_offline_referral.py:802` — "no sub-step arrival picker and no stored
  sub-step arrivals; the frozen table is a prediction, which is why A4 is Unresolved a priori".
  `se_mapping_v1.md:355` lists C4 as NO with "no campaign phase picker" as the blocking ingredient.
* The paper audit at `c_gate_amendments.md:243` scores C4 "**yes** — a known sub-step delay injected by
  the test (`:734-741`)" and calls it "the best-formed gate in the section" (`:253`). That row grades the
  *requirement text*, which indeed demands injection; nothing in the tree performs the injection it
  credits. The two statements are compatible and the difference matters: a well-formed requirement with
  no implementation is not a well-formed gate.
* Consequence: any phase difference quoted today carries no bias-corrected bar, and per `:746-747` a
  deterministic solver's reproducibility bounds nothing about the physics.

### C5 — the window is measured and it fails; the tolerance is arranged

* Both branches are implemented (`settle.py:291-405`): branch 1 `n_window >= settle_steps(gain)` from the
  record's own envelope (`measure_gain` `:158-196`), branch 2 `truncation_residual(...) <= tolerance`, an
  extended-window difference `|Z(N) − Z(N/2)|/|Z(N)|` with no fitted quantity in its signature
  (`:198-258`; T3 `test_c5…:132-138` asserts the signature). Four states stay apart (`:119`), and
  `eligible` is true only for the two PASS states (`:386`).
* The tolerance cannot arrive by omission: keyword-only, no default, `None` raises, positional refused
  (`test_c5…:206-219`), and a NaN tolerance fails closed (`:221-227`). This is the one part of
  `c_gate_amendments.md:263-265`'s repair that a test enforces.
* The production record is judged and fails. 3200 steps = 1.626944 ns against 10525 / 18506 / 18964 at
  60 / 120 / 200 GHz; all four cells `FAIL`, none eligible, 18 GHz "no decay" (`test_c5…:234-262`). The
  settle length is measured off the record's gain (0.5127 / 0.6839 / 0.6902 / 1.2104) rather than looked
  up, reproducing `FROZEN_SETTLE` to 1e-3 (`:74-93`). The prereg had already predicted this — "3.3x to
  5.9x too long" (`v6:575-577`) — so the result is confirmation of a prediction, not a discovery, and
  the gate licenses nothing about this record's tail.
* Where it is circular: the synthetic PASS arm is built with `exp(−k ln(1/gain)/ROUND_TRIP_STEPS)`
  (`test_c5…:42-52`), i.e. with the same round-trip length `2(440−7)·1487.8/844.0` (`settle.py:85-88`)
  the estimator inverts, and `measure_gain` locates both peaks from frozen `ARRIVAL_STEPS` (`:91`). The
  gain is therefore recovered in part by construction; T1's identity `round_trips × ROUND_TRIP_STEPS ==
  steps` (`test_c5…:59-71`) re-derives `ln(0.01)/ln(gain)` and does not independently derive 10525.
* Where branch 2 is arranged: the PASS-RESIDUAL arm sets `tolerance = 2 × residual` from the same record
  at the same window (`test_c5…:170-179`) — exactly the failure mode `c_gate_amendments.md:258-262` names
  ("the tolerance is chosen after the number"). The implementation forbids omission, not retrofit. The
  bar used on the real record is `1e-3`, written in the test file with the comment "a bar frozen before
  the run" (`:237`) and no prereg trace; the frozen allowance `tan(T_β)` is explicitly "NOT a tolerance"
  (`settle.py:107-110`).
* A citation defect is carried into the gate and cannot be repaired here: C5 (`:755`) and `v6:876` both
  point at "Part 1 §6.2", which is the derived phase table (`v6:468-494`); the numbers are at `v6:571-575`
  (§6.6 Route B). `settle.py:100-105` records the discrepancy; the prereg is frozen and was not edited.

### What this audit licenses and does not

It licenses the negatives, which are the useful part: C1's coherence discrimination responds to pairing
error that amplitude alone hides; C3's arm B carries an analytic truth at a declared mismatch; C5's first
branch correctly refuses a 3200-step record; C2 and C4 have no artefact at all, and C3 cases (ii)/(iii)
and C5's branch 2 are true only conditionally on what the test supplies.
It does not state that any gate of C1–C5 passes — none is recorded as passing above, and C5's own record
fails its criterion — does not amend the prereg (`9852a6a4…5b1b2`, unmodified), and does not reach C6–C10
or the A-series. Whether the campaign extends the record or moves to the CW alternative of `:766-767` is
an engineering decision this section does not take.

---

## B2. Anti-vacuity audit, C6-C10

Five more gates read the same way, at the same commit: C6 at `prereg_pulse_reflection_v6.md:769-786`, C7
`:788-800`, C8 `:802-815`, C9 `:817-830`, C10 `:832-846`. The rule is B1's, statement (iii) of
`docs/design/c_gate_amendments.md:236-240`: does the pass condition move when the quantity the gate qualifies
moves? The prereg is byte-identical to the state audited (`9852a6a4…5b1b2`), no source file was edited, and
A1, A2 and B1 are untouched; evidence is reads and greps, no solver run. B1 found two gates of five with no
artefact; B2 finds two — and three that exist, two built in the last day, so the defects below are in code.

The four labels, with B1's meanings unchanged:

* **INDEPENDENT TRUTH** — the truth value is fixed outside the estimator under test and perturbing the
  qualified quantity moves the verdict.
* **CONDITIONAL TRUTH** — the verdict moves, but only for records the test itself builds, or only on a
  quantity narrower than the claim; it establishes the machinery, not the physical claim.
* **VACUOUS** — the pass condition holds for every value of the qualified quantity. Not used below.
* **NOT BUILT** — no artefact implements the acceptance test; there is no verdict to audit.

Artefacts read, and what else exists:

| Gate | Artefact | Size | Anything else in the tree |
|---|---|---|---|
| C6 | `emfit/independent_alpha.py`, `tests/test_c6_independent_beta_alpha.py` | 494 / 491 L | no `emfit.studies` import; `ROUTE_LIMITS :111-119` records that the production record carries no plane-resolved voltages |
| C7 | `emfit/terminated_source.py`, `tests/test_c7_c8_source_reflection.py` (`:556-1229`) | 695 L / 10 arms | imports neither C1 nor C8; `R_src` is consumed, never re-derived (`:50-66`) |
| C8 | `emfit/source_reflection.py`, `tests/test_c7_c8_source_reflection.py` (`:1-556`) | 855 L / 15 arms | the only `emfit` import is `pulse_probe_pairing` (`:189`); `NO_RECORD_AVAILABLE :278-287` |
| C9 | none | — | `tests/test_abc.py:285` is a 1-D duct PEC control, not a port-plane measurement |
| C10 | none | — | `emfit/pml.py:33` and `docs/pml_notes.md:79` already quote −52…−89 dB with no gate behind them |

### The table

| Gate | What the prereg asks for | Truth independent? | Params fixed before the run? | Responds to error? | Verdict |
|---|---|---|---|---|---|
| C6 | `alpha` and `beta` from routes independent of the referral, each with a bar, compared against the fit, dof and `chi2` printed (`:771-778`) | **yes** — two-plane phase progression and amplitude ratio, closed form, no fit, no referral | **yes** — the route bar is zero-argument `k√2σ/d`; the verdict takes no defaults | **yes** — planes at 1.3×`alpha` → FAIL-DISAGREEMENT; at 1.02×`beta`, 11 bars → FAIL | **INDEPENDENT TRUTH**, three caveats |
| C7 | both runs printed, `R_src` justified, the shift bounded and reported as its own term (`:793-795`) | **partly** — the bound is external; the `R_src` it consumes is C8's, and C8's measured Γ is self-generated | **yes** — the bar has one constructor and no default | **yes** — one step, both edges: 1.000001× → PASS, 0.999999× → FAIL | **CONDITIONAL TRUTH**, deliberately |
| C8 | Γ measured directly with uncertainty, never inferred from a fit residual (`:804-805`) | **in kind** — declared closed form, required provenance, unity-only refused; **not in value** | **yes** — `magnitude_bar`/`phase_bar` keyword-only, no default; `Z0` nailed | **yes** — blind pair → 4914.96 bars; 0.0 at a short, 4.91e-3 at \|Γ\| = 0.35 | **CONDITIONAL TRUTH** |
| C9 | `\|Γ\|` = 1, phase `π`, re-passed on the new acquisition path, bars against ideal, frozen numbers printed as context only (`:822-824`) | n/a — nothing measures it | n/a | n/a | **NOT BUILT** |
| C10 | known load, residual reflection per frequency across a stated band, below the needed tolerance per frequency and band-wide (`:838-840`) | n/a — nothing measures it, and the band and tolerance are stated nowhere | n/a | n/a | **NOT BUILT** |

### C6 — the truth is outside it; the record is not

* The requirement (`:771-773`) asks for `alpha` and `beta` "from routes independent of the referral — two-plane
  phase progression for `beta`, a transmission or calorimetric route for `alpha` — each with a bar"; the pass
  condition (`:775-778`) is agreement inside the combined bars, or disagreement "reported as a failure of the
  referral", with dof and `chi2` printed with every fit.
* Both routes are closed form and neither fits anything: `alpha_from_amplitude_ratio`
  (`independent_alpha.py:181`) is `−ln|v_far/v_near|/d`; `beta_from_phase_progression` (`:221`) is `−angle/d`
  over `PLANE_SEPARATION_M = 12.0e-3` (`:128`), and neither reads `alpha_fit`. T5 (`test_c6…:298-322`) shows
  why that matters: one fit, two plane truths — `fit`, `fit_bar` and `chi2` bitwise identical, only the plane
  delta differs, PASS on one and FAIL on the other. The fit cannot see the planes; the routes are the only
  discriminator in the file.
* The bar cannot be widened and the verdict responds where the gate is aimed: `_plane_noise_bar()` (`:271`)
  takes no argument and returns `k√2σ/d` = 0.35355339059327373, and `verdict` (`:324`) is keyword-only over
  eight parameters with no defaults, `_number` raising `TypeError` on `None` (`:319-320`). Planes at
  1.3× `alpha_true` → FAIL-DISAGREEMENT (`test_c6…:220-229`); at 1.02× `beta_true` → FAIL at eleven bars
  (`:251-259`); a zero bar gives INDETERMINATE and a NaN route FAIL-NO-MEASUREMENT (`:330`).
* Caveat 1, the record is generated by the inverse of the route: `_planes()` (`:113-123`) builds the two plane
  voltages from the same closed form the route inverts, and the truth is a test literal (`ALPHA_TRUE = 14.0`,
  `BETA_TRUE` `:44-46`). A PASS measures the inversion's resolution floor, not an `alpha` — B1's C5 caveat in
  a cleaner form.
* Caveats 2 and 3, the two numbers at the edges are not the gate's to choose: T7 (`:405-431`) inflates the
  caller-supplied `alpha_fit_bar` by 1000× and turns a FAIL into PASS-AGREEMENT — not the gate's bar, but the
  number the gate is asked to agree with — and `ROUTE_LIMITS` (`:111-119`) records that the production record
  of `tools/host/pulse-reflection/` carries no station- or plane-resolved voltages, so no campaign record can
  supply the two planes C6 needs: "made runnable and failable, not passed", which is all it claims.
* Verdict: **INDEPENDENT TRUTH**, on three caveats. The truth is outside the estimator in kind and the verdict
  is failable in both directions on a quantity the fit provably cannot see — more than B1 could say of C3 — but
  nothing here has been compared with a measurement. It is machinery, exercised, and it says so.

### C7 — the bound is failable; the `R_src` it consumes is not its own

* The requirement (`:790-791`) and acceptance (`:793-795`): both runs printed, `R_src` justified, the shift
  "bounded and reported as its own term". Four clauses, and the module's own reading
  (`terminated_source.py:32-56`) is that exactly one of them varies with the thing C7 qualifies: "both runs
  printed" is a printing duty, "`R_src` justified" is satisfiable for every `R_src`, "reported as its own term"
  is a format. That reading is correct, and it is why the gate can be scored at all: C7 is the bound.
* The bound is independent and failable at both edges on a single step. A7 (`test_c7…:963-1042`) walks one
  shift: `bar == shift` → PASS at exactly 1.0 bar, `bar = shift × 1.000001` → PASS, `bar = shift × 0.999999` →
  FAIL-DISAGREEMENT; all four states are reachable and `shift ≤ 1e-16` is INDETERMINATE ("arithmetic
  cancelling, not a measurement", `:504-630`). `declare_shift_bar` (`:412-441`) is the only constructor:
  `None` → `TypeError`, a blank or non-`str` basis refused by name, boolean/NaN/inf/negative refused, a zero
  bar not representable, the same record twice refused. It also discriminates where a cheaper comparison would
  not: the A7 arm's magnitude-only term has `delta_magnitudes < shift_bar < shift`.
* Where the independence stops: `R_src` never enters the graded comparison. It is stored in the result and
  enters `numbers_finite` only, so no perturbation of `R_src` can move C7's verdict except to non-finite. The
  one clause C7 cannot test is the one it must be handed — and what it is handed is C8's LOAD standard
  (`C7_SOURCE = benign_set()[1]`, `test_c7…:665`), whose measured Γ equals the number that generated its own
  record (`:124-126`). A8 (`:1047`) characterises the blindness deliberately: a common error cancels and C7
  cannot see it, "not evidence that a fault was caught".
* A defect is carried at the door: `_consume_source` (`terminated_source.py:444-486`) requires `magnitude_bar`
  to be positive and finite and nothing else, so the 1e-6 algebra floor that `source_reflection.py:288-303`
  says "must never be quoted as an instrument bar" would satisfy it as "an uncertainty". Nothing in C7 tells
  that floor from a bar, and the C1-propagated bar the same file computes — 8.485281e-03 at a short,
  1.245449e-03 at |Γ| = 0.35 — is four orders larger.
* Verdict: **CONDITIONAL TRUTH** — deliberately, and this is the amendment's target (`:246`, note `:274-279`:
  "C7 becomes a reporting gate, which it is"). The bound is real and the gate does not pretend to certify the
  `R_src` it consumes; the licence at `:797` is conditional on C8 by construction, the default stays PEC.

### C8 — the standard is independent in kind; the record is not

* Requirement (`:804-805`): the reflection measured directly, with uncertainty, "never inferred from a fit
  residual". Pass (`:807-809`): "the measurement, its bars, and its defining record are all printed".
* Three devices stop the standard being invented by the estimator. `Termination` (`source_reflection.py:336`)
  refuses construction without a `provenance_route` from `PROVENANCE_ROUTES` (`:229`) and a non-blank citation,
  on the stated ground that "a declaration with no provenance is not a weaker standard, it is not a standard";
  `FORBIDDEN_PROVENANCE` (`:232-239`) names the three forbidden origins (a value computed by this library, the
  solver run that will later be measured, a value read out of a run deck); `UNITY_ONLY` (`:241-250`) refuses an
  evidence set whose every standard is |Γ| = 1.
* It responds to error and its parameters are fixed before the run: A3 (`:207`) gives zero-width
  `magnitude_bar`/`phase_bar` → INDETERMINATE three times and a blind pair `I × 1.01` → FAIL-DISAGREEMENT at
  ς4914.961958 bars; A6 (`:320`) is the discriminating pair — the same 1 % scale error gives exactly 0.0 at a
  unity standard and 4.914962e-03 at |Γ| = 0.35. `magnitude_bar`/`phase_bar` are keyword-only with no default,
  `None` → `TypeError`, negative → `ValueError` (`:549-690`); the reference is `c1.Z0_SECTION_OHM` (`:537`);
  `port_plane` must equal the record's probe plane.
* Where independence in kind is not independence in value: every passing arm's standard and the record it is
  compared against are one number. `LOAD_PAIR = pair(ANA*zof(G_LOAD), ANA)` and `OFFSET_PAIR` the same
  (`test_c7…:125-126`), with `zof`/`gz` exact inverses (`:82-88`). A2's PASS at `delta_magnitude == 0.0`
  (`:172-201`) is therefore arithmetic closure of a declared inversion — the reduction computes back what the
  rig put in — not a measurement of a reflection. The module cannot detect this: `FORBIDDEN_PROVENANCE` is
  prose, and `:43-45` says so — "Nothing here can *detect* such a value; the field forces it to be declared".
* Nothing in the tree measures a source. `NO_RECORD_AVAILABLE` (`:278-287`) is explicit: `load_trace_A.npz` and
  `_D.npz` are V/I pairs of 2400 samples at `dt = 7.6263e-13 s` but carry none of C1's seven `CAPTURE_SCHEMA`
  keys; their expected reflection exists only as `load_ohm = 50.0` in the run deck, the module's own forbidden
  provenance; `evidence/termination/*` came off the same solver stack. A14 (`:512`) asserts the absence.
* Verdict: **CONDITIONAL TRUTH** — independent in kind, failable at both edges, responsive to a measured
  perturbation, no absolute Γ certified. A12 is known-failing at HEAD and A13 contradicts its own recipe.

### C9 — no artefact

* Requirement (`:819-820`): the PEC control — |Γ| = 1, phase = π — "must be re-passed under the new
  acquisition path. It is not inherited from the frozen runs." Acceptance (`:822-824`): run it, report |Γ| and
  phase with bars against the ideal, print the frozen runs' control numbers beside it as context only. Licence
  (`:826-827`): the instrument's absolute magnitude and phase calibration at the port plane.
* Nothing implements it: no `test_c9*` file, no module. A grep for the whole C9 vocabulary across `tests/` and
  `emfit/` returns one line, `tests/test_abc.py:285` (`test_pec_control_reflects`), which asserts `|db_near|`,
  `|db_far| < 1.0 dB` and `near/far > 0.5 × incident` on the wall echo of a 320 × 16 × 1 duct. It reports dB,
  not |Γ| and phase, it is not on the C1 probe pair, and its own header (`:1-11`) calls the module a regression
  test for the boundary update. The frozen control numbers the gate wants printed beside it exist; the new
  measurement does not.
* Why a short cannot be the second control is settled in the tree's own correction
  (`c_gate_amendments.md:325-347`), and it constrains any future implementation: at a short |Γ| = 1 exactly for
  every current-channel scale, so a common mis-scale passes and the licence's magnitude half would be granted
  on a case that cannot see it. `|dΓ/ds|` at `s = 1` is `|Γ²−1|/2` — 0.0 at a short, 0.375 at |Γ| = 0.5 — so a
  characterised load is required, and a 2e-3 bar then resolves a differential scale error of 5.3333e-03 (exact
  root 5.340453938584732e-03). A short grades only the phase convention against `:819`.
* Consequence: the licence of `:826-827` is held by nothing today, and P-10 (`:1011-1012`) keeps S-parameters
  out of scope until after C9.
* Verdict: **NOT BUILT**.

### C10 — no artefact, and the band it must be judged over is not stated

* Requirement (`:834-836`): "validation of the boundary's reflection against a known load over a stated band,
  with uncertainty. No PML claim is permitted before it passes". Acceptance (`:838-840`): residual reflection
  per frequency with bars, "below the tolerance the intended claim needs, stated per frequency and stated
  band-wide". Licence (`:842-843`): "a PML statement bounded by the validated band and level — and nothing
  wider."
* Nothing implements it: no `test_c10*` file, no validation run, and `emfit/pml.py` is the boundary and its
  sizing arithmetic (`cells_for_wavelength`, `:774`), not a validation of it.
* The pass condition depends on two numbers the prereg never states. It asks for a *stated* band (`:835`,
  `:839`) and a tolerance "the intended claim needs" (`:840`), and states neither: a grep across the 1082-line
  prereg finds no frequency band attached to C10, `docs/pml_notes.md:58` fixes a single tone
  (`DUCT_F0 = 2.0 GHz`), and `pml.py:33`/`:405-412` quote −52/−63/−79/−89 dB at 20/30/40/50 cells with no band
  and no bar, "measured by a two-run difference at normal incidence" (`:30-31`). An implementation must freeze
  both, and freezing them now is a prereg restatement, not an implementation detail: the amendment's note
  (`:297-302`) requires that freeze and makes a restatement after a residual is seen a new run.
* A PML claim is nonetheless already standing in the source tree, which is what P-8 (`:1005-1007`) forbids:
  `pml.py:26-35` and `docs/pml_notes.md:79` state "−52 dB at one free-space wavelength, ~−79 dB at two, mesh
  independent to 0.6 dB between 20 and 40 ppw" — no known load, no bar, no band, normal incidence only, and
  measured by the same library. On the prereg's own words that "remains a statement about an unvalidated
  boundary".
* The nearest artefact is a code test, and the closing rule (`:848-852`) is explicit that a green test "proves
  nothing about what the instrument measures": `tests/test_abc.py` reports the Mur wall echo at "about −49.6
  dB" (`:10-12`) against a 1.0 dB assertion, at one 2 GHz tone burst, no bar and no band.
* Verdict: **NOT BUILT** — and unlike C2 and C4 in B1, the requirement it is not built to is itself not fully
  stated, so the defect is in the prereg text as well as in the tree. That is reported here, not repaired: the
  prereg is frozen.

### What B2 licenses and does not

It licenses the same kind of negatives B1 did, plus three narrower positives: C6's routes discriminate against
a fit that provably cannot see the planes; C7's shift bound is failable at both edges on a single step and
refuses a bar that could arrive by omission; C8's provenance devices force a standard to declare itself and
refuse a unity-only evidence set. It does not state that any of C6–C10 passes — none is recorded as passing
above, and C7 and C8 cannot be discharged on any record in this tree — does not amend the prereg
(`9852a6a4…5b1b2`), does not reach C1–C5 (B1) or the A-series, and takes no position on whether the campaign
proceeds. The three defects it names are of one kind: C8's self-generated record (`:124-126`), C7 accepting an
algebra floor as a bar (`terminated_source.py:478-481`), C6's caller-supplied fit bar — in each case the
machinery is sound and the number the gate is finally judged against is chosen by the party judged.

---

## C. Architecture-specific C2/C3 dependency

R5 (`docs/design/te_rulings_v7.md:129-151`) rejects a single unconditional milestone list and states the
reason at `:148-151` in the terms this section exists to apply: "C2/C3 dependency: for a one-plane V/I
decomposition the applicable impedance definition is a real prerequisite; for a two-plane voltage
decomposition `Z_0` need not enter the inversion, although propagation information such as `beta` may.
Dependencies must be mapped to the actual selected equations rather than one universal edge being imposed."
What follows is that mapping for the two architectures the assignment leaves open, and for nothing else.

What decides whether the edge exists is whether `Z_0` appears inside the expression that produces the
measured quantity — not whether the measurement is impedance-like, not whether a route is called "impedance"
anywhere. Both architectures are in the tree, in states that differ in kind rather than in degree.

### (a) The two architectures, named by their inversion equations

Architecture A — one plane, two channels, one ratio.

* The estimator is `emfit/pulse_probe_pairing.py`, and its inversion is stated twice, at `:85` and `:574`:
  `Z = sum_k V_k conj(I_k) / sum_k |I_k|^2`; implementation `sample_impedance()` `:615`, band restriction
  `_band_ratio()` `:566`, verdict `verdict()` `:633`.
* `Z_0` is not a symbol in that expression. The module's constant `Z0_SECTION_OHM = 48.0237405` (`:211`)
  appears only outside the inversion: as the truth the estimator is scored against (`:665`,
  `truth = Z0_SECTION_OHM`) and as the scale of the acceptance bar (`:321` `section_impedance_bar`, `:331`
  `= BAR_COVERAGE * sqrt(2) * SIGMA_COMPLEX_REL * Z0_SECTION_OHM`). Its comment (`:205-210`): "never an input
  to the measurement".
* The module imports `math` (`:148`) and `numpy` (`:150`) and nothing from `emfit`: no impedance model, no
  mode solver, no port calibration is reachable from the inversion.
* The current channel is not recorded. The recorder writes the voltage sum alone
  (`tools/host/pulse-reflection/run_pulse.py:1634-1642`: `v = pl_ez[...].sum(axis=1)`, `self.rec[n] = v`)
  and reads no `Z_0` at record time. Where a current is formed from that wave at all it is
  `CURRENT = WAVE / c1.Z0_SECTION_OHM` (`tests/test_c1_pulse_probe_pairing.py:80`) — a caller declaration one
  level outside the module under test, and the only `CURRENT =` assignment in the repository.

Architecture B — two planes, voltage only, two closed forms.

* The estimator is `emfit/independent_alpha.py`, the route gate C6 owns: `alpha = -ln(|v_far|/|v_near|)/d`
  (`:181`) and `beta = -angle(v_far/v_near)/d` (`:221`), with `PLANE_SEPARATION_M = 12.0e-3` (`:128`) and
  `SIGMA_COMPLEX_REL = 1.0e-3`.
* No `Z_0` appears in either form. `beta` is an output, not an assumed parameter; the only length scale is
  the geometric separation `d`, which the operator fixes by building the pair, not by declaring a material
  property.
* State: **BUILT BUT CONDITIONAL**. `ROUTE_LIMITS` (`:111-119`) records that the production record carries no
  station- or plane-resolved voltages — the two planes C6 needs are absent from the artefact it would run
  on — and the routes were "made runnable and failable, not passed". The equations exist, execute, and fail.

### (b) Where the edge falls: R5's conditional, applied

For A the edge is downstream of the inversion, not inside it. `Z_0` is absent from
`sum V conj I / sum |I|^2`, so C2 cannot be a prerequisite to producing `Z`; but every reflection
coefficient quotable from `Z` is a function of a `Z_0` the inversion never constrained,
`Gamma = (Z - Z_0)/(Z + Z_0)`.

* If the reported quantity stops at `Z`, the edge does not exist for A: separation can be validated with no
  impedance definition in hand.
* If a `|Gamma|` is quoted, C2 becomes a prerequisite to the quoting step and to nothing earlier — the
  definition enters once, at the map from `Z` to `Gamma`, and the prereg's demand that it be named
  (`:694-709`) is a demand about that map.
* The dependency is real but relocated: the physics R5 describes, moved from the estimator to the reading of
  its output. Relocated is not weaker — a `Gamma` quoted with an unnamed `Z_0` fails C2 on either route.

For B the edge is empty on the `Z_0` side and non-empty on the propagation side.

* `Z_0` enters neither closed form, so no definition of it can move `alpha` or `beta`, and C2's acceptance
  test (two `|Gamma|` from one record, one per candidate definition, `:694-709`) has no input to vary here.
* B does depend on the number R5 calls "propagation information such as `beta`". B does not assume `beta` —
  `:221` measures it — so the dependence transfers from `beta` to `d` and to the two planes it is measured
  across. R5's warning does not vanish on this route; it changes object.
* Ordering consequence: on B, C3-as-separation (`:711-727`) can be attempted while C2 is unbuilt, because the
  separation inversion contains nothing C2 qualifies. On A the same holds for `Z` and not for `Gamma`.

Where the edge lives in code, as opposed to in the argument:

* `emfit/ports.py` holds the only impedance-aware machinery — `fit_beta`, `travelling_waves`,
  `fit_station_impedance`, `deembed_reflection` (`:1700-1706`), `deembed_transmission` (`:1707-1726`),
  `power_current_check` (`:1737`).
* Its only consumer is the station/CW path: `emfit/studies.py:68`, `from .ports import (...)` (call sites
  `:1272`, `:1477`, `:1524`, `:1552`, `:1559`, `:2434`).
* No pulse-path module imports `emfit.ports`. On the pulse path the C2→C3 edge is conceptual, not structural:
  changing the `Z_0` definition would re-run no pulse estimator and fail no test written against `ports`.
  That bounds what a green test could ever show here.

### (c) What C2 and C3 can each establish under either architecture

C2 — the definition spread is real, and large enough to matter.

* The tree carries three named definitions: power-current `v_mode/i_mode` (`modal.py:56-68`, which also states
  that the quoted `Z_0` "is *not* the profile's own `ModeProfile.z0`: on the coarse section the two read
  64.3839 ohm and 66.4084 ohm, a 3.06 % difference"), power-voltage `V^2/2P` (`mode2d.py:2402`), and
  quasistatic `1/(cC)` (same `modal.py:56-68` block).
* Those two numbers through `Gamma = (Z - Z_0)/(Z + Z_0)` at the section truth `Z = 48.0237405`:
  `|Gamma| = 0.14554312702613836` at 64.3839 ohm, `0.16065992840534166` at 66.4084 ohm — a shift of
  `1.5116801379203293e-2`, `10.3864756021687 %` relative. That is the pair C2 asks to be printed together
  (`:700-703`); the complex-bar half is not computed and no phase asserted, and the magnitudes alone make the
  choice of definition first-order.
* Under A the test is runnable in principle, and only because the inversion delivers `Z`; it needs a record
  and both candidate definitions supplied from outside. Nothing performs it — the ingredients at
  `modal.py:56-68`, `mode2d.py:2402`, `ports.py:1737` have no applying call site on this route — so C2 on A is
  **NOT BUILT**, as B1 found independently.
* Under B the test cannot be run as written. B produces `alpha` and `beta` and never a `Gamma`, so "compute
  `|Gamma|` twice from one record" has no artefact to apply to without a downstream map B does not contain.
  That is R5's architecture-dependence arriving as an inapplicable gate, not as a missing one.

C3 — separation is demonstrable against a known `Gamma`, but the only artefact belongs to neither route.

* The requirement (`:711-727`) is three synthetic cases — pure forward `Gamma = 0`, pure standing
  `|Gamma| = 1` at a known phase, an intermediate magnitude at a known phase — recovered inside bounds
  declared before the test and reported separately.
* The only artefact is `tests/test_c3_synthetic_gamma.py`, whose only `emfit` import is `emfit.ports` (`:75`):
  it is written against the ports splitter, i.e. the station/CW route, and hands that splitter `beta` as an
  input (B1 §C3). A's separation machinery is the band-limited ratio `:566`; B's is the pair of closed forms
  at `:181`/`:221`. Neither is what that artefact exercises.
* So the frozen gate qualifies a splitter neither architecture uses. On A, C3's question survives but migrates
  to `Z` — an analytic `Z` injected into a `(V, I)` pair and recovered by `:615`. On B it migrates to two
  planes — an analytic `(alpha, beta)` laid on `v_near`/`v_far` and recovered by `:181`/`:221`. Neither
  migrated test exists.

### (d) The conditioning numbers and which route owns them

The numbers the assignment quotes about identifiability belong to one estimator, and the distinction decides
which route may be faulted for them.

* The drive is a Ricker (`run_pulse.py:80-81`), so `delta_3dB = 0.41228465368955386` (half-width convention)
  and `delta_rms = 0.3438480998797494` describe a pulse, not a two-station geometry.
* The single-tone null leakage of `2.2e-18` lifted to `s_min/s_max = 6.69e-3`, and the condition number
  `142`, belong to the six-parameter, two-station fit — C3's route as A2.3–A2.6 built it.
* They do not transfer to A. A estimates two quantities from a ratio summed over bins (`:615`, `:566`): no
  parameter matrix, no station pair, no null space, so "condition number" has no referent. Quoting 142 beside
  A is a category error; quoting `6.69e-3` would be the leakage floor of a fit A never performs.
* They do not transfer to B, for the opposite reason: `:181` and `:221` are closed forms over two numbers
  each, with `d` supplied. Nothing is solved, so nothing is conditioned; what B has instead is an error
  propagation through `-ln(r)/d` and `-angle(rho)/d`, which is C6's business.
* The rule at `docs/design/te_rulings_v7.md:86` — "Do not pick a convenient bandwidth merely to make the matrix
  full rank" — is respected here by being inapplicable: this section proposes no bandwidth, and no bandwidth
  can improve the conditioning of a matrix neither A nor B forms.

### (e) What this does to the pair the assignment assumes

The premise is that a pulse record yields a coherent `(V, I)` pair, and that the pair is the unit C1 qualifies
and C3 decomposes. For the route actually built, that premise needs a qualifier.

* The recorder writes `V` alone (`run_pulse.py:1634-1642`); no current channel and no `Z_0` is present at
  record time.
* The current consumed downstream is derived from that `V` and a declared `Z_0`, and the only place in the
  tree where that happens is a test harness (`tests/test_c1_pulse_probe_pairing.py:80`). No
  current-synthesis line was located inside `emfit/pulse_probe_pairing.py`: the module takes `I` as given,
  consistent with its imports (`:148`, `:150`) and with the constant's comment (`:208-210`).
* Consequence 1, algebraic: `sum V conj I / sum |I|^2` is homogeneous of degree zero in `I`, so a common real
  rescale of `I` leaves `Z` unchanged — and a differently declared real `Z_0` is exactly such a rescale under
  `I = V/Z_0`, as the harness forms it. A's inversion is therefore invariant to the `Z_0` value. All three
  declarations in play (48.0237405, 64.3839, 66.4084 ohm) are real; a complex one would rotate the result and
  the invariance would not hold as stated.
* Consequence 2: C1's bar is scaled by `Z0_SECTION_OHM` (`:331`) while the quantity it judges is invariant to
  it. C1 can be passed at any declared `Z_0`; it discriminates slip, noise and misalignment (B1 §C1) but
  cannot certify `48.0237405` ohm as measured. That does not make C1 vacuous — its bar is a zero-argument
  declaration and its verdicts move — but it bounds the claim to estimating `Z` from a declared pair.
* Consequence 3: the edge for A gets a second half R5 does not spell out. C2 asks which definition forms
  `Gamma`; on this route the same declaration also fixes the current channel, so one mis-declared `Z_0` would
  enter both the map and the `I` that produced `Z`. Consequence 1 keeps that from double-counting: the error
  cancels in the inversion and survives only in the map.
* What would remove the qualifier is recording the current channel, or deriving it from a quantity measured at
  the probe plane rather than from the same `V` and a declared constant. Neither exists in the tree.

### (f) What this section does not do

* `CODE:` The claims about the tree are the paths and line numbers above, each read at this commit: the
  inversion and its two docstring statements, `Z0_SECTION_OHM`'s three roles, the voltage-only recorder, the
  single `CURRENT =` assignment, the two closed forms and their `ROUTE_LIMITS`, the `modal.py` definitions,
  the `ports`-to-`studies` consumption edge, and the absent pulse-path import of `ports`. No file was edited,
  no prereg line restated, no solver or FDTD run executed.
* `ALGEBRA:` Bounded by three computations — the homogeneity argument, the two `|Gamma|` magnitudes and their
  difference, and the claim that a fit solving no system has no condition number. Each is closed form; none
  borrows a number from a record.
* `MEASURED:` Nothing here is a measurement, nothing was measured to produce it, and no measurement capability
  is claimed by it. The impedances quoted (48.0237405, 64.3839, 66.4084 ohm and the `Z` they are compared at)
  are strings read out of the tree, and the `|Gamma|` values are evaluated from them; no record was analysed
  and no campaign number is quoted.
* It does not choose an architecture and does not recommend one. No architecture is eliminated here. An
  elimination would name the equation and stop: A's is `sum V conj I / sum |I|^2`, B's are
  `-ln|v_far/v_near|/d` and `-angle(v_far/v_near)/d`.
* It does not amend the prereg, does not re-audit C1–C5 (B1) or C6–C10 (B2), and takes no position on whether
  the campaign proceeds. What it adds is one distinction: **NOT BUILT** (A's C2; both routes' migrated C3
  tests) is a different finding from **BUILT BUT CONDITIONAL** (B's C6 route — equations that exist and can
  fail, judged on a record that does not resolve the planes) — and the two are not interchangeable when a
  dependency is mapped.

---
## D. C1 / C4 compatibility

Two compatibility questions, both raised by the frozen text: whether the two-station route satisfies C1 or
needs a v7 revision (D1), and whether C4's picker test validates the selected measurand or another quantity
(D2). The labels of B1/B2 are used — **INDEPENDENT TRUTH**, **CONDITIONAL TRUTH**, **VACUOUS**, **NOT
BUILT** — and no others.

### D1. The two-station route against frozen C1

The ruling, `docs/design/te_rulings_v7.md:153-156`: "C1 is written around paired V/I measurements, while the
two-station proposal may rely on a different observation architecture. The two-station proposal must not be
quietly declared C1-compliant; any change in the required measurement architecture must be reflected
explicitly in v7."

C1 frozen (`prereg_pulse_reflection_v6.md:675-692`) requires that "every station plane presents V(t) and
I(t) — or E and H — from the same run, on the same step grid, with the same time origin", that "a plane
carrying one field or one probe is not a station" and "may not be used to form Gamma"; accepts by forming V/I
on a closed-form travelling wave and recovering "quasistatic 48.0237405 ohm" inside a pre-declared bar;
licenses "formation of Gamma = (V − Z0 I)/(V + Z0 I) at that plane, and therefore every Level 1 statement in
Part 1 §4"; and closes: "Gamma is a two-probe construct, so absent C1 there is no Gamma at all."

Clause by clause, for a voltage-only two-plane record:

(i) **Satisfied.** The synchronisation triad is architecture-free: one record array, one `DT_FROZEN`
(`run_pulse.py:46`), one origin, samples written in one loop (`:1634-1642`). C1's ban on "treating probes at
different planes as co-located" is also satisfied, and only here — B is the one estimator that carries the
separation as an explicit length, `PLANE_SEPARATION_M = 12.0e-3` (`independent_alpha.py:128`).
(ii) **Satisfied only vacuously.** "Treating probes built on different stencil widths as sampled at one
instant" is not exercised: B needs two planes and no artefact forms such a pair. The same holds for
"assuming a time origin the run never recorded" — the origin is recorded, so the clause neither passes nor
fails. Vacuous satisfaction is not evidence and must not be counted in a compliance claim.
(iii) **Unsatisfied.** The second channel, in the tree's own words (`analyze_offline_referral.py:801`): "no
V/I at the stations; only a summed Ez column, so every statement is a field-amplitude statement and no
impedance cross-check is possible." The acceptance test has no V/I ratio in B to score against 48.0237405
ohm; the licence is never exercised, since B never forms `(V − Z0 I)/(V + Z0 I)`; and the closing sentence
cannot be inherited, because its premise — two probes at one plane — is what B does not have.

So the answer to D1 is **no**, and the failures are of kind (iii), not (ii): the two-station route does not
satisfy frozen C1 as written. **That is not a verdict against the route** — the gate it is measured with was
written for a different observation architecture, which is what `:153-156` anticipates.

**Option 1 — an explicit v7 revision would have to say:** that a station may be a plane carrying one field
channel; that its pass condition is geometric (a declared `d`, plus a demonstration that the two planes are
distinct at the record's band) rather than an impedance ratio; that the licence granted is `alpha`/`beta` and
not `Gamma`; that `Z0` is not qualified by C1 for such a station, so any `Gamma` formed afterwards rests on
C2 alone; and that Level 1 statements needing `Gamma` stay unlicensed until a V/I station exists. Both the
condition and the licence change, and "compliant" acquires an argument.

**Option 2 — continued claim of compliance would quietly assume:** that a voltage-only record at two planes
discharges a requirement written about paired V/I at one plane; that the acceptance test's impedance ratio is
dispensable because the estimator differs; that a licence to form `Gamma` transfers to a route that never
forms one; and that "same run, same grid, same origin" is the whole of C1 rather than its least specific
clause. The consequences differ in kind, not in wording: Option 1 costs a revision and leaves the dependency
graph standing on a licence that names its own limits; Option 2 costs nothing now and leaves C2, C3 and C4
sequenced as though a Gamma-capable station existed, while the gate's closing sentence is still cited for the
stronger claim. That is the outcome `:155` forbids.

### D2. C4's picker against the selected measurand

C4 is **NOT BUILT**, unchanged from B1; `analyze_offline_referral.py:802`: "no sub-step arrival picker and no
stored sub-step arrivals; the frozen table is a prediction". Which quantity a picker would measure:

* **Envelope-centre picker** — the centre of a finite-bandwidth envelope, i.e. a group delay
  (`docs/analysis/se_mapping_v1.md:908`, §8.5). Its mechanism is indifference: it is invariant under
  `c -> c exp(j theta)`, since `|c|` and the envelope centre are untouched by a rotation of `c`, so the whole
  degeneracy direction lies outside its parameterisation.
* **Phase-referenced estimator** — `arg D_s = arg c_s - omega_0 tau_s`; §8.5 records (`:916`) that this "is
  already identified (§4.2), so the phase route is the ratio estimator, not a picker".
* **The measurand C1/C4 need** is the second. R1 (`te_rulings_v7.md:22-33`): at a single tone the fit
  identifies `D_s = c_s exp(-i omega_0 tau_s)` "and therefore its magnitude and phase". C4's frozen text
  (`:729-747`) tests a known sub-step delay against "the campaign picker" without naming which one — which is
  why the label decides the verdict: an envelope picker would pass C4 on a quantity the campaign does not
  report.

`ALGEBRA:` with `arg D_s(omega) = arg c_s(omega) - omega tau_s`, the phase delay is
`tau_ph = tau_s - arg c_s(omega_0)/omega_0`, the group delay is `tau_g = tau_s - d arg c_s/d omega` at
`omega_0`, and a recorded envelope centroid is the `|S H|^2`-weighted mean of `tau_g` over the band (`S` the
drive spectrum, `H` the segment response). The two coincide only if both hold:

1. `d arg c_s / d omega = arg c_s(omega_0)/omega_0` across the band — `arg c_s` linear in `omega` as a pure
   delay, i.e. no dispersion in `c_s`; and
2. `|S H|^2` symmetric about `omega_0` — no amplitude tilt across the band.

That is §8.5's sentence in symbols (`:916`): "The two are equal only for an envelope symmetric about its
centre and a non-dispersive segment; neither is established."

On the Ricker: the drive is symmetric in time (`run_pulse.py:80-81`, Gaussian envelope on a carrier), so
`|S|^2` is symmetric about `omega_0` to the extent the spectrum's two lobes do not overlap. That is a
statement about the source; it supplies condition 2 only in part — the recorded weight is `|S H|^2`, and `H`
is not the source — and nothing of condition 1. **Necessary, not sufficient:** symmetry is a property of
`s(t)`, whereas equality of a group delay with a phase delay is a property of `arg H(omega)`, and a symmetric
drive through a dispersive or amplitude-tilted segment yields an asymmetric recorded envelope and a group
delay differing from the carrier phase delay by a term no source symmetry removes. Frequency-domain amplitude
weighting and time-domain symmetry are different statements: one weights the centroid, the other fixes the
shape, and only the pair closes the gap.

Consequence, as a conditional and not a prediction: C4 stays **NOT BUILT**; built against an envelope picker
it could reach at most **CONDITIONAL TRUTH**, its truth being a group delay while its licence would be read
as covering `arg D_s`. Built against a phase-referenced estimator it would test the measurand — but that
route is the ratio estimator (§8.5 `:916`), which is C1's territory, not a picker's.

---

## E. The revised, D_s-only estimation statement

### E1. What is identified, and the statement

Model the reflected record at station `s` as `r_n = Re{ D_s s_n } + noise`, with `s_n` the incident template
on the recorded step grid and `D_s` one complex unknown. R1 (`docs/design/te_rulings_v7.md:22-33`) fixes the
identifiability: the fit "identifies the combined complex quantity `D_s = c_s exp(-i omega_0 tau_s)` ... and
therefore its magnitude and phase, `|D_s|` and `arg D_s = arg c_s - omega_0 tau_s`", while "it does not
independently identify `arg c_s` and `tau_s`: the null direction in the submitted Jacobian means changing both
quantities together can leave the predicted record unchanged." The estimation statement, correctly:

```text
D_s_hat = argmin_{D in C} sum_n w_n | r_n - Re{ D s_n } |^2      report |D_s_hat|, arg D_s_hat, one complex bar
Var(D_s_hat) ~ sigma^2 / sum_n w_n |s_n|^2 = sigma^2 / E_s       E_s = template energy in the record
```

Three clauses of that statement, not comments on it. `c_s` and `tau_s` are not reported, and no consistency
relation between a fitted phase and a fitted delay is reported as an independent check — R1: "the claimed
internal consistency check between fitted phase and fitted delay is not an independent check ... the fit can
satisfy that relationship for an entire family of parameter values without distinguishing between them". The
bar is one complex bar, not two bars on a phase and a delay, which would imply an identification the model
does not have. And the variance is written bandwidth-blind on purpose: one complex unknown is one Fisher
block, so bandwidth enters only when `c_s` and `tau_s` are asked for separately (E2).

### E2. What would be required to separate them

`ALGEBRA:` acting on `D_s = c_s exp(-i omega_0 tau_s)`, `partial/partial tau_s = -omega_0
partial/partial(arg c_s)`, so the two Jacobian columns are proportional at a single tone; R1 lifts that only
"at second order in fractional bandwidth". With `delta = B/omega_0`, `Var(tau_hat) ~ sigma^2/(E_s delta^2
omega_0^2)` — `ALGEBRA:`, a scaling, illustrative in form and not evaluated for this campaign. Everything
that breaks the degeneracy supplies a departure from proportionality:

1. **A second frequency or band with an independent phase reference.** Supplies `arg D(omega_2)` against
   `arg D(omega_1)`; the degeneracy becomes an intercept/slope separation, `tau = -(arg D_2 - arg D_1)/
   (omega_2 - omega_1)` under a flat-`c` assumption, which then becomes the model's own assumption.
2. **A longer record.** Raises `E_s`, hence lowers `Var(D_s_hat)`; it adds no frequency content unless the
   source emits it, so it buys variance and not identifiability.
3. **A reference plane of known delay.** Fixes `tau_ref`, so `arg c_s` is referenced rather than free: the
   degeneracy becomes one unknown plus a known.
4. **An independent length/velocity constraint.** Gives `tau_s` numerically from geometry and a separately
   measured velocity, after which `arg c_s = arg D_s + omega_0 tau_s` follows by substitution rather than by
   a second observation.
5. **A parametric dispersion model for `c_s(omega)`.** Fixes the frequency dependence, so a broadband record
   separates intercept from shape — provided the model has fewer parameters than the record resolves.

### E3. Finite bandwidth: what it buys and what it costs

Not a "no conditioning exists" argument. A2 supplies conditioning at the campaign bandwidth: Ricker drive,
half-power half-width `delta_3dB = 0.41228465368955386`, the single-tone null leakage of `2.2e-18` lifted to
`s_min/s_max = 6.69e-3`, and a six-parameter two-station condition number of `142`. `CODE:` those three are
A2's, computed for that fit; `ALGEBRA:` they are reused here only for it.

* **Where it helps.** Finite bandwidth is the only thing that makes `c_s` and `tau_s` separable at all —
  R1's qualification, and §8.5's mechanism in the tree's words (`se_mapping_v1.md:906`): "Rank is recovered
  only by a dependence the nuisance parameters cannot equally mimic — for the campaign, that is bandwidth."
  `142` and `6.69e-3` are the size of that recovery for the six-parameter two-station fit, and of nothing
  else.
* **Where it costs.** Once the band is finite the model must carry the drive spectrum and the segment's
  dispersion across it, so a monochromatic `D_s` is an approximation whose error is second order in `delta` —
  the same order at which the degeneracy lifts. The two honest responses: fit `c_s(omega)` parametrically
  (E2 item 5), or declare the reported quantity a band average, which is a different estimand from `D_s` at
  `omega_0` and must be named as one.
* **Illustration versus campaign.** `delta^2` above is illustrative algebra; `0.41228465368955386`,
  `6.69e-3` and `142` are the campaign's own and stay with the six-parameter two-station fit — C (d) rules
  against carrying them to either architecture.
* **No tuning.** `te_rulings_v7.md:86`: "Do not pick a convenient bandwidth merely to make the matrix full
  rank." Nothing here proposes a bandwidth; A2's sweep is a report, and `142` is not an input to be improved.
* `MEASURED:` Nothing in D or E is a measurement; nothing was measured to produce them, and no measurement
  capability is claimed by them. Every number above is either read out of the tree or computed in closed
  form. Neither section recommends an architecture, amends the prereg, or converts a code fact into a
  validation claim.

---
## 6. Provenance

Every code fact in sections A-C is a fact about one commit, not about a working tree.

* **HEAD and branch.** `git rev-parse HEAD` = `c2128058e80f917dc09c5fd444e25a8212d9a458`; `git rev-parse
  --abbrev-ref HEAD` = `sparams/one-port-contract`. The commit is dated 2026-12-03 03:52:15 +0000 and
  carries 58 insertions in one file.
* **History is linear.** `git log --oneline` from HEAD shows one chain of single-parent commits with no
  merge commit over the twelve most recent; the milestones M1 ... M5b and the two erratum commits are all
  on it, and `c212805` is the tip.
* **A remote exists and was not used.** `git remote -v` lists one `origin`,
  `git@github.com:use-less-vars/um3k.git`, fetch and push. Nothing in this audit fetched, pushed or
  compared against it; the container has no network, so whether these commits are published cannot be
  verified here and is not claimed.
* **No tracked file is modified.** `git status --short` lists untracked entries only (`??`): run artifacts
  under `logs/`, `probes/`, `solves/`, `artifacts/`, the documents this and earlier audits wrote
  (`docs/analysis/...`, `docs/design/te_rulings_v7.md`, `AUDIT_R7.md`) and two scratch blocks. No source
  file, no test file and no prereg appears, so the code facts cited in A-C describe commit `c212805` and
  not a dirty tree a later reader could not reproduce.
* **The provenance question, answered.** An earlier handover reported HEAD `a85004d` ("handover: formal
  review request for prereg v6", 2026-12-02 23:02:40); a later document reported `78a3723` ("se_mapping
  v1", 2026-12-03 00:09:52). `git merge-base --is-ancestor a85004d 78a3723` exits 0 and reports that
  `a85004d` is an ancestor of `78a3723`: 67 minutes apart on the same linear branch, both ancestors of
  `c212805`. The earlier handover was correct when written; nothing was lost, rebased or rewritten.
* **Prereg v6 is intact.** `sha256sum docs/prereg/prereg_pulse_reflection_v6.md` =
  `9852a6a4d3642fe10bc56ae9227d800e751070baa4e8572c0966c2695b15b1b2`; `wc -l -c` = 1082 lines, 74800
  bytes; re-run three times in this audit, same digest each time. The frozen prereg was not modified by
  this audit and no gate text in it was edited: where this report departs from a gate it says so and
  leaves the text standing (see Errata to earlier sections).
* **Scope of the deliverable.** The deliverable is this report and `docs/design/te_rulings_v7.md`. No
  campaign was run or authorised, and no number here comes from a new solve.

## 7. Closing synthesis

### 7.1 The ten gates

| Gate | Label | Decisive reason | Evidence |
| --- | --- | --- | --- |
| C1 | **INDEPENDENT TRUTH** | bar is a declaration; 1.3x current and a slip both FAIL | B1, C1 |
| C2 | **NOT BUILT** | nothing computes `\|Γ\|` twice from one record | B1, C2 |
| C3 | **CONDITIONAL TRUTH** | analytic truth, but cases ii/iii are handed their `β` | B1, C3 |
| C4 | **NOT BUILT** | no sub-step picker and no injection exist | B1, C4; D2 |
| C5 | **CONDITIONAL TRUTH** | window measured and fails; the tolerance branch is arranged | B1, C5 |
| C6 | **INDEPENDENT TRUTH** | two-plane progression and amplitude ratio, no fit, no referral | B2, C6 |
| C7 | **CONDITIONAL TRUTH** | the shift bar is real; the `R_src` it consumes is C8's | B2, C7 |
| C8 | **CONDITIONAL TRUTH** | independent in kind, but the `Γ` it consumes is self-generated | B2, C8 |
| C9 | **NOT BUILT** | nothing measures ideal reflection on the new path | B2, C9 |
| C10 | **NOT BUILT** | nothing measures it; band and tolerance stated nowhere | B2, C10 |

Two gates carry **INDEPENDENT TRUTH** (C1, C6), four carry **CONDITIONAL TRUTH** (C3, C5, C7, C8), four
carry **NOT BUILT** (C2, C4, C9, C10), and **VACUOUS** is carried by none: the definition in B1 is met by
nothing in this tree, which is a finding about the tree, not a clean score.

### 7.2 No gate passes

No gate above is marked passed, and no gate in this report passes. The labels are audit labels about
acceptance tests, not results: **INDEPENDENT TRUTH** and **CONDITIONAL TRUTH** say what a test could
establish on a record that earned it, and **NOT BUILT** says there is nothing to run. No measurement
capability is established anywhere in this report; nothing was measured against a physical standard and
every number is closed-form, synthetic, or read out of the tree. A VALIDATION claim -- that a physical
quantity was determined, with an uncertainty, by this instrument -- would require a record this project
does not have: one synchronised V/I pair at a known plane on a known load, with a bar declared before the
run and a settle length inside the tolerance. The log states where that question stands: `d12c6f43` is
titled "M1: settle is measured, not assumed (C5) -- and the record in hand is NOT ELIGIBLE".

### 7.3 Three findings no single gate owns

1. **Two code defects, both UNREPAIRED.** UNREPAIRED (a): the C8 test builds its load pair as
   `LOAD_PAIR = pair(ANA * zof(G_LOAD), ANA)` (`tests/test_c7_c8_source_reflection.py:125`, row
   `:124-126`), the exact inverse of the `gz` the reduction applies, so its `delta_magnitude == 0.0` PASS
   measures an inversion rather than an agreement. UNREPAIRED (b): `terminated_source.py:478-481` accepts
   any `magnitude_bar > 0`, so the 1e-6 algebra floor that `source_reflection.py:288-303` bans from being
   quoted as an instrument bar passes as "an uncertainty".
2. **An audit-document defect.** `c_gate_amendments.md:243` scored C4 "yes (ii)" by grading the
   requirement text -- which does demand injection -- instead of the built artifact. Nothing in the tree
   performs that injection, which is why B1 records C4 as **NOT BUILT** and why D2 can only state what a
   picker would test.
3. **`se_mapping_v1.md` section 8 is NOT REPRODUCIBLE FROM THE RECORD.** The tone row is out by 31x; the
   `σ = 40` row by 16 % and 37 %; the `σ = 400` row needs two undeclared column scales; and "rank 5 of 6
   at 1e-9" is really 3.478e-8. Not reproducible from the record is the claim; that the numbers are wrong
   is not, and is not made.

### 7.4 Errata to earlier sections

Append-only. No earlier line is edited.

* **(a) The synthesised current.** B1 attributes `CURRENT = WAVE/Z0_SECTION_OHM` to
  `emfit/pulse_probe_pairing.py:76-77`. The only `CURRENT =` assignment in the repository is
  `tests/test_c1_pulse_probe_pairing.py:80`: the current is synthesised in the test caller, one level
  outside the module under test. B1's conclusion is UNCHANGED -- the constant remains a declared input and
  the inversion stays invariant to the Z_0 VALUE -- and the relocation strengthens it, because the
  declaration now sits in the artefact that could have avoided it.
* **(b) "Four orders" at `:662`.** The phrase survives once, in section B2, subsection C7, of the C1 bar
  called "four orders larger" than the 1e-6 floor. The frozen C1 text carries no "1e4 times" wording
  (`grep -n '1e4' docs/prereg/prereg_pulse_reflection_v6.md` returns nothing), so the phrase is reconciled
  arithmetically: 8.485281e-03 / 1e-06 = 8.485281e+03 and 1.245449e-03 / 1e-06 = 1.245449e+03, i.e. three
  orders and a fraction -- between three and four depending on which of the two bars is read. Read it as
  "three orders and more", not as exactly four.

### 7.5 What this audit established, and the one next step

What this audit established is bounded and checkable: ten gate labels, each forced by a stated reason; two
unrepaired code defects that a passing test does not catch; and a reproducibility failure in
`se_mapping_v1.md` section 8 that no label records. What follows is one action and only one --
investigation, under the ruling in `docs/design/te_rulings_v7.md`, into which architecture the two-station
question is to be posed in and what record would be eligible to answer it. No campaign is authorised here,
and running one would not improve any number in this report.

* `MEASURED:` Nothing in sections 6 and 7 is a measurement. Nothing was measured to produce them, no
  measurement capability is claimed by them, and no value in them is an instrument reading.

---

## 8. Provenance note at 83ae20b (append-only)

* **Successive states.** Section 6 above records the audit as it stood at `c212805`, with both documents
  untracked. Both were committed at `83ae20b` ("audit: v7 assignment deliverable (TE rulings R1-R5 +
  implementer's report, gates C1-C10)", 2 files, 1471 insertions, parent `c212805`), which is this
  report's own commit. Section 6 is preserved as a historical snapshot and is not corrected.

* **Rulings.** The TE's rulings on this report are recorded at `docs/design/te_rulings_v7b.md`; R6-R13
  govern the next stage.

* **Erratum (a): A2's `142` and `6.69e-3` are SURROGATE-MODEL results.** They are computed on a
  Gaussian-envelope carrier template whose RMS bandwidth was matched to the Ricker, and must not be read
  as the conditioning of the campaign's actual discrete Ricker template, which remains uncomputed. The
  label for those two numbers is **MODEL/SYNTHETIC**.

* **Erratum (b): E1's variance expression `sigma^2 / sum_n w_n |s_n|^2` is superseded.** For the
  real-valued regression `r_n = Re(D_s s_n) + eps_n` with `X_n = [p_n, -q_n]`, the estimator has the
  covariance `sigma^2 (X^T W X)^-1`; the scalar energy form holds only when the two quadratures are
  balanced and orthogonal -- a condition to be tested on the actual finite record, not assumed. The
  revision belongs to the next deliverable, and nothing in sections D and E is withdrawn except that
  expression.

* **Labels.** From here on the four labels are **CODE**, **ALGEBRA**, **MODEL/SYNTHETIC**, **MEASURED**.

## 9. Erratum: C7 bar-acceptance anchor
(i) Wrong anchor: `terminated_source.py:478-481`, quoted from line 1192 of this report — "UNREPAIRED (b): `terminated_source.py:478-481` accepts" (also cited at line 755 — "algebra floor as a bar (`terminated_source.py:478-481`)").
(ii) Correct anchor: `emfit/terminated_source.py:464-467`, verified against line 465 — `    if not _finite(magnitude_bar) or float(magnitude_bar) <= 0.0:`.
(iii) The FINDING is unchanged: the C7 bar rule requires only that the magnitude bar be finite and greater than zero, so the `1e-6` algebra floor that `emfit/source_reflection.py:288-294` says must never be used as an instrument bar DOES satisfy the C7 acceptance rule, which is the defect §B2 records. Only the line number was wrong.
(iv) This is an append under the append-provenance rule; no earlier line of the report was altered.
(v) No gate is passed, moved, or partly passed by this erratum.
