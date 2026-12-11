# Pre-registration v1 — discriminating a lumped load from a wrong model on a microstrip station window

**Status: PROPOSED. NOT FROZEN. NOT EXECUTED. NO DATA COLLECTED UNDER THIS TEXT.**

This file fixes, before any data exists, one question and the whole of the rule that will settle it:

> Given nine voltage phasors on a fixed-beta two-wave fit over a 10.4 mm – 20.0 mm station window on a
> 3.2 mm microstrip, referred to the load plane, **can a lumped series load be told apart from the wrong
> models it is most likely to be confused with — and can it be told apart at the error floor of the numbers
> the comparison is built on?**

It answers *how the answer will be graded*, not *what the answer is*. No solve has been run under this text.
No station trace, no fitted phasor and no measured reflection exists. Every number below is either produced by
the generator named in §1.2 (§4–§9) or cited with file and line (§2), and the two categories are marked
separately on every line that carries a number.

| Field | Value |
|---|---|
| Document version | Pre-registration **v1** for the lumped-load discrimination experiment |
| Class | Prospective pre-registration. Rules fixed **before** the data they govern exist. |
| Status | **PROPOSED — not frozen.** Filing and freeze are separate acts; this text is the proposal. |
| Freeze | On freeze, this text as filed. Any later change is a **v2-style file**, never an edit to this one. |
| Execution | **None.** No field solve, no station fit, no graded record has been produced under this text. |
| Authority | Constrains what may be **claimed**. Authorises no run of anything. |
| Numbers | Two sources only: the generator of §1.2, or a citation with file and line. There is no third. |
| Unvalidated input | `Z0` is carried as a **bracket**, not a value: Hammerstad-Jensen **48.685768133 Ω** vs quasistatic (`n = 200`) **48.209081 Ω**, i.e. the quasistatic end sits **−0.98 %** from Hammerstad-Jensen. Every truth interval in §5–§9 carries both ends; §2.3 does not arbitrate between them. |
| Branch of record | `sparams/one-port-contract` |
| Filing | `docs/prereg/prereg_microstrip_lumped_load_v1.md` |
| Companion code | `emfit/graded.py` (158 lines, sha256 `9e0b3950ac83d12a500c637e4427ed05762734e903a3e58d4688556d4dd786d0`), `emfit/ports.py` (2030 lines) |

## 1. Status and scope

### 1.1 What "prospective" is doing here

The value of a pre-registration lies entirely in its ordering in time. Written **before** the data, a
threshold is a constraint; written **after**, the same sentence is a rationalisation of a number already
known. Therefore, at the moment this file is proposed:

1. no phasor, no fit and no graded reflection exists for any load described in §3 — not one station trace;
2. every quantitative statement in §4–§9 is a **model** prediction, computed from the analytic truth of §3
   and the arithmetic of `emfit/ports.py`, and is labelled as such in the table it appears in;
3. the only quantities that will ever be *measured* are named in §10, and they are named as
   **[AWAITING]**, because by construction they cannot exist until the control runs are executed.

A reader who finds this file quoting a measured number has found a version that is not this one.

### 1.2 Two number sources, and only two

| Tag | Meaning |
|---|---|
| **[GEN]** | Printed verbatim by `tools/host/microstrip_load_prereg_numbers.py` (1739 lines, 87807 bytes, sha256 `b0aad039aecff4bd15164ada2cdf18623b7e3aa5abf26e8f4a5d32a5e5e1c9b8`), text output. |
| **[GEN-JSON]** | The same run with `--json` (86477 bytes, sha256 `38948709d735491eaf030db6630d7d967a2d704b7e00968a60be6c397925a34c`), i.e. `EMFIT_FORCE_PYTHON=1 python3 tools/host/microstrip_load_prereg_numbers.py --json`. Determinism checked: a re-run reproduces the JSON byte-for-byte. |
| **[CITED]** | Published elsewhere. File and line given. **Not recomputed here**, and never folded into a [GEN] arithmetic. |
| **[AWAITING: …]** | Does not exist yet. The control runs of §10 produce it. No verdict may be issued while one of these stands uncomputed in a line that the verdict uses. |

The generator is a *predictions* tool. It knows the truth model, the geometry and the estimator's algebra. It
does not know, and must never be read as knowing, what the solver will produce.

### 1.3 The verdict vocabulary, fixed here

Exactly three labels exist, and they are §7.6's; none of them may be reworded in a report. There is no fourth,
and no "leaning".

| Verdict | Condition |
|---|---|
| **`RESOLVED_AGAINST_W`** | the measured separation exceeds **2T** in that channel, so that wrong model is excluded **on that channel** — channel-specific by construction |
| **`UNRESOLVED_AT_FLOOR`** | the separation does not exceed 2T because the **instrument floor is too high to decide**; it must derive from the **measured P-control floor** (§7.1, §10.1). A statement about the **instrument**, not about the load |
| **`FAILED`** | the **run itself is invalid**: residual gate breached (§7.4), frozen beta missing, or the acquisition self-test of §10.2 failing. A statement about the run, never about the physics |

The rule is **NON-OVERLAP**: `RESOLVED if separation > 2T, else UNRESOLVED_AT_FLOOR; T is the per-hypothesis
uncertainty RADIUS and the rule is NON-OVERLAP` [GEN]. The generator's `RESOLVED` is §7.6's
`RESOLVED_AGAINST_W` applied to a wrong model. No verdict in this file is expressed against the retired 1 percent
/ 3 degree claim (§7.2(b)), and none is issued before the P control has run: until then the radii are candidates
(§7.5) and the vocabulary above is all that may be printed.

### 1.4 What this document does not do

- It does not fix the value of any measured quantity. Nothing measured is quoted anywhere in §1–§9.
- It does not close, re-grade or amend any defect entry. §11 cites them; it does not settle them.
- It does not authorise a solver run, a mesh change or a beta re-fit. §10 says what would have to be run and
  by whom; it does not run it.
- It does not claim the truth model of §3 is the physics. It claims it is the **model under test**, stated
  exactly, so that a disagreement can be attributed rather than narrated.
- It does not claim **1 percent / 3 degrees** — or any other percentage or degree figure — as analytic
  confirmation. That claim is **retired** (§7.2(b), §7.7), not met: the bracket of the *prediction* already
  defeats it before any instrument is considered.
- Its claim ceiling is **discrimination between the predeclared wrong models W1, W1b, W2 and W3, on
  channel-specific grounds** (§7.7, §9), and nothing wider. It does not claim that any pair **is** resolved or
  unresolved: `T` is frozen from the controls before any loaded data exist (§7.4), the counts of §7.5 and §9.4
  are counts at candidate radii, and no verdict exists until the controls of §10.1 have run and §7.6's rule is
  applied.


## 2. Configuration and constants — the frozen inputs

Every number in this section is a property of the frozen numerical configuration or of the published
cross-section. None of it is measured under this text.

### 2.1 Geometry, mesh and port

| Quantity | Value | Provenance |
|---|---|---|
| Substrate height `h` | 1.6000 mm | [GEN] |
| Strip width `w` | 3.2000 mm | [GEN] |
| Relative permittivity `eps_r` | 4.4000 | [GEN] |
| Cell size | `h/4` = 0.4000 mm | [GEN] (`cell = MS_H/MS_N_SUB`) |
| Port cell index `ix_port` | 8 | [GEN] |
| Port plane `x_port` | 3.2000 mm | [GEN] |
| Station window | 10.4000 mm … 20.0000 mm | [GEN] |
| Stations `n_stations` | 9 | [GEN] |
| Station positions (m) | 0.0104, 0.0116, 0.0128, 0.0140, 0.0152, 0.0164, 0.0176, 0.0188, 0.0200 | [GEN] (printed as `0.0104`, `0.0116`, `0.012799999999999999`, `0.014`, `0.0152`, `0.016399999999999998`, `0.0176`, `0.0188`, `0.02`) |
| Station spacing | 1.2000 mm | [GEN] (consecutive positions) |
| Station centroid `x_c` | 15.2000 mm | [GEN] |
| De-embed distance | 7.2000 mm (18 cells) | [GEN] |
| Far strip end | 54 cells → 21.6000 mm | [GEN] |

The station window is deliberately the one the one-port contract already uses: 9 stations, 1.2 mm apart,
5 cells per interval. `emfit/graded.py` refuses fewer than 5 stations (`_MIN_STATIONS = 5`) and raises
`ValueError` for non-finite planes, so a 9-station window is **5 stations of margin**, not a minimal case.

### 2.2 Tone and derived constants

| Quantity | Value | Provenance |
|---|---|---|
| Target frequency `f_target` | 6.000000 GHz | [GEN] |
| **Tone in use `f0`** | **6009904733.587513 Hz = 6.009904734 GHz** | [GEN] (`snapped_tone`, from `MS_NSTEPS`, `n_warm = 0`) |
| Time step `dt` | 7.626299478123987e-13 s | [GEN] (`cfl_dt`, cell = `MS_H/MS_N_SUB`) |
| Angular frequency `omega` | 37761345119.626106 rad/s | [GEN] |
| Effective permittivity `eps_eff` | 3.343938310 | [GEN] |
| Phase constant `beta(f0)` | 230.332850 rad/m | [GEN] |
| `beta` at the **un-snapped** 6.000000 GHz | 229.953246 rad/m | [GEN] — **printed, and NOT used by any table in this file** |

**Rule.** Every table in §5–§9 uses `beta(f0)` = 230.332850 rad/m at the snapped tone. The un-snapped 6.000000
GHz value 229.953246 rad/m is recorded only so that a reader cannot mistake it for the value in use. A table
that silently used the un-snapped beta would be off by the difference of the two, and that difference is
**not** the uncertainty discussed in §7 — it is a bookkeeping error, and there is no budget line for it.

### 2.3 Characteristic impedance — a bracket, not a value

| Quantity | Value | Provenance |
|---|---|---|
| `Z0` Hammerstad-Jensen (primary) | **48.685768133 Ω** | [GEN] |
| `Z0` quasistatic, `n = 200` | **48.209081 Ω** | [GEN]; ladder at `docs/design/z0_quasistatic_ladder_2026-11-05.md:326-340`, `:350`, `:355-358`, `:487-493` [CITED] |
| **`Z0` bracket in use** | **[48.209081, 48.685768] Ω** | [GEN] |

Two independent closed-form/quasistatic routes to the same cross-section disagree, and this file does not
arbitrate between them. It carries **both**, as a bracket, through every prediction in §5–§9. The bracket is
the reason the truth in §5 is an **interval** rather than a point, and §9's rule is written so that a verdict
cannot be obtained by choosing the more convenient end of it.



## 3. The hypotheses — three loads and one floor

The experiment asks whether a reflection measurement on the window of §2.1 can discriminate between named
models. The models are stated here in full, in the form the generator uses, so that a disagreement can be
attributed to a model rather than to prose.

### 3.1 The estimator under test

The quantity graded is the **graded reflection** `emfit/graded.py` emits, whose `estimator` field is the frozen
string `two_wave_fixed_beta`:

| Step | Operation | Site |
|---|---|---|
| Fit | `fit_at_fixed_beta(z - x_from, v, beta, n_wave=2)` — two amplitudes, `beta` **supplied**, linear least squares, no search | `emfit/ports.py:979` |
| Referral | `reflection_at_plane(fit.gamma, beta, x_from, x_to)` = `gamma * exp(2j*beta*(to_x - from_x))` | `emfit/ports.py:1786` |
| Reporting | `magnitude = gamma_graded["abs"]`, `phase_deg = gamma_graded["arg_deg"]` — **aliases**, not recomputed | `emfit/graded.py` |

Two conventions are frozen by that code and are used unchanged here: the forward wave is `exp(-1j*beta*x)`,
`V(x) = A*exp(-1j*beta*x) + B*exp(+1j*beta*x)`, and a **positive** `to_x - from_x` moves **downstream toward
the load**. A referral in the opposite direction is the inverse `deembed_reflection`, which moves upstream by
`exp(-2j*beta*distance)`. `_reflection_fields` folds the argument onto (−180, 180].

**Rule.** No phase in this document is quoted as a raw angle without its fold. Where a phase is reported, it
is either inside (−180, 180] or it is explicitly named as a **mod 360** value or a **de-embed phase**, and
the name says which.

### 3.2 The three loads

All three are **lumped**, placed at the load column, and described by an impedance or admittance with the
line's own `2*Z0` in the denominator. `R` and `C` are properties of the load; `Z0` is the bracket of §2.3.

| Load | Kind | Definition | Ideal core | Provenance |
|---|---|---|---|---|
| **M** | `series_r` | `R` in **parallel** with a cut capacitance: `Z_e = 1/(1/R + j/X_cut)`, `Gamma_load = Z_e/(Z_e + 2*Z0)` | `X_cut = inf`, `R = Z0` ⇒ `Gamma_load = +1/3` | [GEN] |
| **Q** | `series_r` | as M with `R = Z0/2` | `Gamma_load = +0.2` | [GEN] |
| **S** | `shunt_c` | `Gamma_load = -(Y*Z0)/(2 + Y*Z0)`, `Y = j*omega*C`, **no cut** | `omega*C*Z0 = 100` exactly ⇒ `C = 54.393940 pF` | [GEN] |
| **P** | — | **floor case only.** No load placed; `\|Gamma\| → 0`; **no bracket, no truth set** | — | [GEN] |

Load values used by every prediction: **M** `R = 48.685768 Ω`; **Q** `R = 24.342884 Ω`; **S**
`C = 54.393940 pF` [GEN]. The port-plane reflection used in §5 is
`Gamma_port = Gamma_load * exp(-2j*beta*d)` with `d = 18.8000 mm` at `N = 55` [GEN].

Two consequences of the definition are stated here because they drive §9 and are easy to get wrong:

1. **M's cut capacitance is finite in the truth bracket.** The cut is carried at `X_cut = 300 Ω`
   (nominal `C_cut = 0.088274 pF` at `f0`) and at `X_cut = 200 Ω` in the bracket, **and** at `X_cut = inf` as
   the ideal member. A bracket containing `inf` is why M's truth phase can reach `+0.0000 deg` (§5.2) and why
   a perfect-open wrong model can be phase-indistinguishable from it (§9.3).
2. **S is a shunt, so its reflection sits near −180 deg, not near 0.** `|Gamma|` for S is ≈ 1 and its
   phase is ≈ −178.85 deg (§5.4). A reader expecting "near-total reflection ⇒ phase near 0" will misread
   every S row of §9.

### 3.3 What is *not* a hypothesis

`P` is not a fourth model to be discriminated. It is the **floor case**: with no load, any correct estimator
must report a reflection indistinguishable from zero, and P exists to measure the **floor** the other three
are graded against — the noise, the residual and the phase repeatability that no load can be resolved below.
P therefore contributes to T in §7 and to nothing in §9.

### 3.4 The wrong-model set of §9

Discrimination is only meaningful against named alternatives. §9 grades M, Q and S against five wrong models,
each a *specific* plausible mis-specification, not a generic "something else":

| Label | Wrong model | Why it is in the set |
|---|---|---|
| **W1** | the lumped element **absent** — the strip runs on past the load plane and the reflection is whatever that far end presents, referred to the load plane | tests "the load did nothing" |
| **W1b** | a *perfect* open at the load plane (`Gamma = 1`, phase `+0.0000 deg`) | tests "the cut was a cut and nothing else" |
| **W2** | the element **transposed** to the other topology — the series formula used where the shunt one applies, or the reverse, at the same element value (printed as "W2 transposed") | tests the single most common wiring error in a series/shunt pair |
| **W3** | the **value** wrong by a factor 2 up and a factor 2 down (`R×2`, `R/2` for M and Q; `C×2`, `C/2` for S) | tests "right topology, wrong number" |

W2 is included **because it is the alternative that magnitude cannot always exclude**: for load M, W2 lands
inside M's own magnitude bracket and `M_W2_mag_brackets_overlap = True` (§9.4) [GEN]. That is not a weakness
of the set; it is the reason §9's rule is stated as non-overlap on the **minimum** between sets and not on the
maximum within one.

**Rule.** A wrong-model separation is quoted **per hypothesis** and never across hypotheses. The set is built
from each load's own nominal, so Q's `R×2` variant *is* M's nominal by arithmetic (`24.342884 × 2` =
48.685768 Ω [GEN]) and its bracket reproduces M's truth bracket exactly (§9.2). A number taken from one
hypothesis's block and compared with another hypothesis's truth is therefore guaranteed to look like a
collision, and it is not one: it is the same load stated twice.



## 4. Reference planes and the two levers

### 4.1 The five planes

| Plane | Position | What it is | Provenance |
|---|---|---|---|
| **Port** | `x_port` = 3.2000 mm | where the excitation is defined; `V/I` lives here | [GEN] |
| **Fit plane** | `x_from` = 10.4000 mm | first station; the fixed-beta fit refers amplitudes to its origin (`fit_at_fixed_beta(z - x_from, …)`) | [GEN], `emfit/ports.py:979` |
| **Centroid** | `x_c` = 15.2000 mm | mean of the nine station positions | [GEN] |
| **Load plane** | `x_load` = 22.0000 mm | where the lumped element sits, at `N = 55` | [GEN] |
| **Strip end** | 21.6000 mm | 54 cells; the open end of a load-free strip | [GEN] |

Two of those planes are **not** where the physics is: the fit plane is where the arithmetic starts and the
centroid is where the leverage starts. Neither is the load. Every statement in this file about "the load
plane" means 22.0000 mm, and every statement about "the port plane" means 3.2000 mm, and the difference
between the two is **18.8000 mm** [GEN].

### 4.2 The lever, stated once

A phase error in `beta` does not add; it **tilts**. Referring a reflection by a distance `L` multiplies its
phase by `exp(±2j*beta*L)`, so an error `delta_beta` rotates it by

> `phase error = 2 * L * delta_beta`  — i.e. `2L` is the lever, and the factor **2** is not optional.

`emfit/ports.py:1786` is exactly this exponent (`2j*beta*(to_x - from_x)`), and `deembed_reflection` is its
inverse with the sign reversed. Therefore the same `delta_beta` is worth **different** phase errors depending
on which lever it is carried over. Two levers exist in this experiment, and they differ by a factor:

| Lever | Length `L` | `2L` | Used by | Provenance |
|---|---|---|---|---|
| **Graded lever** (centroid → load) | 6.8000 mm | **13.6000 mm** | the graded record's own referral; the error any consumer of the graded number inherits | [GEN] |
| **De-embed lever** (port → load) | 18.8000 mm | **37.6000 mm** | the port-plane reflection of §5.1, `Gamma_port = Gamma_load * exp(-2j*beta*d)`, `d` = 18.8000 mm | [GEN] |

Ratio of the two levers: `18.8000 / 6.8000` = **2.7647** [GEN]. This ratio is the whole of §8.2: a
`delta_beta` quoted at the port is **2.7647×** the error it is at the load. Nothing about the instrument
changes between those two sentences; only the plane does.

### 4.3 A common `beta` error cancels between the planes — measured, not assumed

A natural objection: if the load-plane number and the port-plane number are computed with the *same* wrong
`beta`, the error must be the same in both, and the whole lever distinction is bookkeeping. The generator
tests that directly, over a random load ensemble:

| Quantity | Value | Provenance |
|---|---|---|
| `common_beta_cancels_port_vs_load` | **True** | [GEN] |
| `common_beta_max_abs_deviation` | **1.373270e-15** | [GEN] |
| Ensemble | 64 random loads × 2 betas (230.332850, 225.726193 rad/m), seed 20240501 | [GEN] |
| Statistic | `max` over samples and betas of \|`meas/pred` at the port plane − `meas/pred` at the load plane\| | [GEN] |

**Rule.** A *common* `beta` error is invisible in the **ratio** of `meas/pred` between the two planes
(1.4e-15 is round-off, not a measurement of anything). It is **not** invisible in the absolute phase of
either. So:

- quoting a shared `beta` error as "cancelling" is correct **only** for a two-plane ratio test, and is wrong
  for any absolute-phase claim;
- quoting the **port** lever for an absolute-phase error overstates a load-plane error by **2.7647×** (§8.2).

Both halves of that rule are load-bearing in §8, and neither is a convention: the first is measured above, the
second is arithmetic on the two lengths.



## 5. Analytic predictions at the two planes

Everything in this section is arithmetic on the §3 model at the §2 constants. It is **not** a measurement and
it is **not** a simulation. It is the set of numbers a correct estimator *must* return, in the sense that a
returned value outside the bracket stated here is inconsistent with the model — with the bracket of §2.3
carried, not chosen.

### 5.1 Table 1 — the de-embed rotation, port plane → load column

Lossless, no dispersion. `2*beta*d` with `d = 18.8000 mm` at `N = 55`.

| N | `x_load` [mm] | `d` [mm] | `2*beta*d` [rad] | [deg] | mod 360 | de-embed phase | (a) `R = Z0_HJ`: \|Γ_port\| | phase [deg] | (b) SHORT: \|Γ_port\| | phase [deg] | `Zin/Z0` |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **55** | 22.0000 | 18.8000 | **8.660515** | **496.2110** | **136.2110** | **223.7890** | 0.333333 | **−136.2110** | 1.000000 | 43.7890 | −0.000+2.488j |
| 54 | 21.6000 | 18.4000 | 8.476249 | 485.6533 | 125.6533 | 234.3467 | 0.333333 | −125.6533 | 1.000000 | 54.3467 | −0.000+1.948j |
| 53 | 21.2000 | 18.0000 | 8.291983 | 475.0956 | 115.0956 | 244.9044 | 0.333333 | −115.0956 | 1.000000 | 64.9044 | −0.000+1.573j |

All rows [GEN]. `N = 55` is the configuration of record; 54 and 53 are printed so that the **sign and the
size** of the rotation can be checked without re-deriving it.

Three things this table settles, and they are settled as **rules**:

1. **The fold is not a coincidence.** `496.2110 deg < 720 deg` and `> 360 deg`; the load-plane phase is
   reported **mod 360** = 136.2110 deg, so the port phase of the ideal series load is **−136.2110 deg**. A
   record that prints `+223.7890 deg` for this reflection is printing the **de-embed** phase of the reverse
   operation, which is a different quantity by exactly one sign.
2. **The `+j`/`−j` witness.** For the SHORTED load, `Zin/Z0 = (1 + Gamma_port)/(1 - Gamma_port)` and the sign
   of the imaginary part witnesses `tan(beta*d)`: positive ⇒ inductive. At `N = 55` the printed value is
   `−0.000+2.488j` ⇒ **+j**, with `beta*d mod 180 = 68.1055 deg` [GEN]. `N = 54` gives `+1.948017j`
   (`62.8266 deg`) and `N = 53` gives `+1.572579j` (`57.5478 deg`) [GEN]. So a load placed **closer** produces
   a **smaller** `+j` reading — the direction of that trend is a free check on any run's own rotation.
3. **A short is the cheapest self-test.** `|Gamma_port| = 1.000000` for the short in every row. No Z0 bracket
   enters it, because the quantity is a ratio of a reflection to itself. §10 uses this.

### 5.2 Table 2 — M, carried across the Z0 and cut brackets

`R = 48.685768 Ω`, `d = 18.8000 mm` (`N = 55`), ideal `Gamma_load = +1/3`. All 6 rows printed; the bracket is
taken over all of them.

| `Z0` [Ω] | which end | `X_cut` [Ω] | `r = R/Z0` | \|Γ_load\| | ph_load [deg] | \|Γ_port\| | ph_port [deg] |
|---|---|---|---|---|---|---|---|
| 48.209081 | quasistatic ladder n=200 | inf | 1.00989 | 0.335523 | 0.0000 | **0.335523** | −136.2110 |
| 48.209081 | quasistatic ladder n=200 | 300 | 1.00989 | 0.333589 | −6.1547 | 0.333589 | −142.3657 |
| 48.209081 | quasistatic ladder n=200 | 200 | 1.00989 | 0.331218 | −9.1882 | 0.331218 | −145.3991 |
| 48.685768 | Hammerstad-Jensen | inf | 1.00000 | 0.333333 | 0.0000 | 0.333333 | −136.2110 |
| 48.685768 | Hammerstad-Jensen | 300 | 1.00000 | 0.331399 | −6.1748 | 0.331399 | −142.3858 |
| 48.685768 | Hammerstad-Jensen | 200 | 1.00000 | 0.329029 | −9.2179 | **0.329029** | −145.4289 |

All rows [GEN]. **Bracket over all six rows:**

| Quantity | Value | Provenance |
|---|---|---|
| \|Γ_port\| min | **0.329029** (`Z0 = 48.685768`, `X_cut = 200`) | [GEN] |
| \|Γ_port\| max | **0.335523** (`Z0 = 48.209081`, `X_cut = inf`) | [GEN] |
| magnitude width | 0.006495 = **1.948411 % of ideal** | [GEN] |
| ph_port min | **−145.4289 deg** (`Z0 = 48.685768`, `X_cut = 200`) | [GEN] |
| ph_port max | **−136.2110 deg** (`Z0 = 48.685768`, `X_cut = inf`) | [GEN] |
| phase width | **9.2179 deg** | [GEN] |
| deviation of min end from ideal 1/3 | −0.004305 = **−1.2914 %** | [GEN] |
| deviation of max end from ideal 1/3 | +0.002190 = **+0.6570 %** | [GEN] |

**Rule.** M's **magnitude truth is an interval 1.948411 % wide**, which is **wider than the 1 % engineering floor**
of §7.1. That is a property of the input bracket, not of the instrument, and it is not removable by better
measurement: no measurement can say which end of §2.3 is right. It is also why the **1 percent analytic-
confirmation claim is retired rather than met** (§7.2(b), §7.7), and nothing here reinstates it. No verdict is
issued here, or anywhere, before the P control has run (§7.5, §7.6).

**Rule.** The phase width 9.2179 deg is likewise a bracket width, but note where it comes from: the six rows
run from `0.0000` to `−9.2179 deg` of **load-plane** phase, i.e. the whole phase width is the **cut
capacitance**, not `Z0`. Removing `X_cut` from the bracket would collapse the phase truth to a point
(`0.0000 deg` at load, `−136.2110 deg` at port) and **would be a misrepresentation**: the cut is in the model.

### 5.3 Table 3 — Q, carried the same way

`R = 24.342884 Ω`, `d = 18.8000 mm`, ideal `Gamma_load = +0.2`.

| `Z0` [Ω] | which end | `X_cut` [Ω] | `r = R/Z0` | \|Γ_load\| | ph_load [deg] | \|Γ_port\| | ph_port [deg] |
|---|---|---|---|---|---|---|---|
| 48.209081 | quasistatic ladder n=200 | inf | 0.50494 | 0.201579 | 0.0000 | **0.201579** | −136.2110 |
| 48.209081 | quasistatic ladder n=200 | 300 | 0.50494 | 0.201157 | −3.7068 | 0.201157 | −139.9178 |
| 48.209081 | quasistatic ladder n=200 | 200 | 0.50494 | 0.200634 | −5.5505 | 0.200634 | −141.7615 |
| 48.685768 | Hammerstad-Jensen | inf | 0.50000 | 0.200000 | 0.0000 | 0.200000 | −136.2110 |
| 48.685768 | Hammerstad-Jensen | 300 | 0.50000 | 0.199580 | −3.7141 | 0.199580 | −139.9251 |
| 48.685768 | Hammerstad-Jensen | 200 | 0.50000 | 0.199059 | −5.5614 | **0.199059** | −141.7724 |

All rows [GEN]. **Bracket:**

| Quantity | Value | Provenance |
|---|---|---|
| \|Γ_port\| min | **0.199059** (`Z0 = 48.685768`, `X_cut = 200`) | [GEN] |
| \|Γ_port\| max | **0.201579** (`Z0 = 48.209081`, `X_cut = inf`) | [GEN] |
| magnitude width | 0.002520 = **1.260188 % of ideal** | [GEN] |
| ph_port min / max | **−141.7724** / **−136.2110 deg** | [GEN] |
| phase width | **5.5614 deg** | [GEN] |
| deviation of min end from ideal 0.2 | **−0.4707 %** | [GEN] |
| deviation of max end from ideal 0.2 | **+0.7895 %** | [GEN] |

**Rule.** Halving the load (`R = Z0/2`) **does not halve the bracket**, and it barely narrows it: 1.948411 % →
1.260188 % of the respective ideal [GEN]. Any argument of the form "the smaller reflection is easier" is
false here, and §6.1 says why (`d|Γ|/|Γ|` per 1 % of `Z0` is **larger** for Q at −0.793651 % than for M at
−0.662252 %).

### 5.4 Table 4 — S, and the fact that it is a gross-error check *only*

`Gamma_load = −(Y Z0)/(2 + Y Z0)`, `Y = j*omega*C`, `C` chosen so that `omega*C*Z0_HJ = 100` exactly ⇒
`C = 54.393940 pF`; no cut applies.

| `Z0` [Ω] | which end | `omega*C*Z0` | \|Γ_load\| | ph_load [deg] | \|Γ_port\| | ph_port [deg] |
|---|---|---|---|---|---|---|
| 48.209081 | quasistatic ladder n=200 | 99.0209 | 0.999796 | −178.8429 | 0.999796 | 44.9461 |
| 48.685768 | Hammerstad-Jensen | 100.0000 | 0.999800 | −178.8542 | 0.999800 | 44.9348 |

| Quantity | Value | Provenance |
|---|---|---|
| \|Γ_port\| bracket | **[0.999796, 0.999800]**, width 0.000004 | [GEN] |
| ph_port bracket | **[44.9348, 44.9461] deg**, width **0.0113 deg** | [GEN] |
| spread across the Z0 bracket | \|Γ\| **0.000397 %**, phase **0.0113 deg** | [GEN] |

**Rule.** S is a **gross-error check, not a Z0-sensitive one** [GEN]. Its whole bracket is 0.0113 deg of phase
and 0.000397 % of magnitude. It can catch a **wrong sign** or a **missing element**; it cannot catch a
few-per-cent error in `Z0`. Reading S's tight bracket as "S is the well-determined load" and therefore as
"the instrument is precise" is a category error: S's bracket is tight **because a near-total shunt reflection
is nearly independent of the line impedance**, not because it was measured better.



## 6. Sensitivity of the predictions to the input parameters

§5 carried the bracket by evaluating its ends. This section states **which input moves which output**, because
that is what tells a reader how to interpret a disagreement. All values are one-sided differences about
`Z0_HJ`, at `N = 55` (`d = 18.8000 mm`).

### 6.1 Table 5 — sensitivities

| Check | element | per **+1 % of `Z0`**: `d\|Γ\|/\|Γ\|` [%] | `d(phase)/dZ0` [deg/Ω] | per **+10 fF of `C_cut`**: `d\|Γ\|/\|Γ\|` [%] | `d(phase)` [deg] |
|---|---|---|---|---|---|
| **M** | series `R = Z0_HJ`, ideal resistor (`X_cut = inf`) | **−0.662252** | **−0.000000** | **−1.382040e-01** | **−6.931653e-01** |
| **Q** | series `R = Z0_HJ/2`, ideal resistor (`X_cut = inf`) | **−0.793651** | **+0.000000** | **−5.019088e-02** | **−4.193646e-01** |
| **S** | shunt `C` with `omega*C*Z0_HJ = 100` exactly | **+0.000394** | **−0.023295** | n/a (C is the lever) | n/a |

All rows [GEN]. `C_cut` nominal = **0.088274 pF** (`X_cut = 300.0 Ω` at `f0`, the "few hundred ohms" of the
load semantics) [GEN]. M and Q are differentiated with `X_cut = inf` for the `Z0` column, so their `Z0` lever
is the **pure series-junction** one.

### 6.2 Four rules this table fixes

1. **Magnitude is Z0's business; phase is the cut's business.** For M and Q, `d(phase)/dZ0` is
   **−0.000000 / +0.000000 deg/Ω** — the phase of an ideal series junction is blind to `Z0` by construction:
   `Z_e/(Z_e + 2Z0)` is real and positive for any `Z0` when `X_cut = inf`. So **the whole 9.2179 deg phase
   truth width of §5.2 is the cut column, and none of it is `Z0`.** A phase disagreement in M is therefore
   *not* addressed by arguing about `Z0`.
2. **The magnitude lever is negative in both series loads.** A larger `Z0` gives a **smaller** `|Γ|` for M and
   for Q (−0.662252 %, −0.793651 % per +1 %). The sign is a free consistency check on a bracket: a run whose
   `Z0` is at the **low** end of §2.3 must show the **larger** `|Γ|`, which is exactly what §5.2/§5.3 print
   (`max` at 48.209081, `min` at 48.685768). A table in which these are inverted is a table with a sign error.
3. **Q is more `Z0`-sensitive than M, in magnitude, and less in phase.** −0.793651 % vs −0.662252 % per +1 %
   of `Z0` [GEN]. The half-load is *not* the safer load for magnitude.
4. **S's `Z0` lever is the local slope of its whole bracket.** `−0.023295 deg/Ω × 0.476687 Ω` = 0.0111 deg
   (arithmetic on [GEN] values; the bracket of §5.4 is 0.0113 deg). So for S the sensitivity *is* the bracket,
   and there is nothing else in it. `|Γ|` moves by `+0.000394 %` per 1 % of `Z0`, i.e. **1681× smaller** than
   M's — that factor is why §5.4 calls S a gross-error check.

**Rule — no extrapolation.** The `C_cut` column is a **local** one-sided difference, not a slope that may be
run across the bracket. `10 fF` is worth `0.6931653 deg` for M [GEN]; the cut column of §5.2 spans `X_cut` from
`300 Ω` to `200 Ω`, i.e. `0.088274 pF` → `0.132410 pF` (arithmetic on [GEN]; `X_cut = 1/(omega*C)`), a **44.1 fF**
step, and the printed phase width there is **9.2179 deg**, not the `3.06 deg` a linear extrapolation predicts.
The relationship is not linear over that span and must not be treated as if it were.



## 7. Uncertainty radius and the decision rule

§7 fixes `T_M` and `T_phi` before any loaded number exists. The construction below replaces the scenario grading
of the earlier draft: `T` is an **uncertainty radius on the graded quantity**, not a tolerance against an analytic
claim, and the rule it feeds is a **discrimination rule between predeclared wrong models** (§9), not a
confirmation test. Nothing in this section is measured. The quantities that will fill the budget are
`[AWAITING: …]` tags of §10, and they are tagged wherever they appear.

**Numbering.** The generator's table 10 is quoted below as **Table 10**. The generator's legacy scenario table is
retired with the construction it graded and is not reprinted here; Tables 7–9 keep their existing numbers and are
not renumbered.

### 7.1 What `T` is

`T` is a **per-hypothesis uncertainty radius on the graded quantity**, carried separately per channel: `T_M` in
**percent on `|Gamma|`**, `T_phi` in **degrees on `arg(Gamma)`**. It is not a target accuracy, not a validation
tolerance against analytic theory, and not a claim. It states how far the graded number can move for reasons that
have nothing to do with which model is true.

Each channel is the **maximum of three declared contributions**, combined by `max()` and **not in quadrature**.
The `max()` is a declared conservatism, fixed in advance: the budget may not be reduced by assuming that two
unfavourable contributions cannot occur in the same run.

1. **Engineering floor** — `1.0 %` on magnitude, `3.0 deg` on phase. Declared **arbitrary**. It exists for one
   reason only: so that `T` can never collapse to zero on a quiet run.
2. **Port-plane floor** — `3 * F_P`, where `F_P` is the **load-free port-plane `|Gamma|`** produced by the P
   control run. It enters on magnitude as `3 * F_P * 100` percent.
3. **Beta-transfer term** — the change in the graded magnitude and in the graded phase caused by an error
   `U_beta` in the **frozen** propagation constant, read from **Table 10** below [GEN].

The two channels are then

> `T_M   [%]   = max(1 percent, 3*F_P*100, |d|Gamma||_beta(U_beta,P))`
>
> `T_phi [deg] = max(3 deg, degrees(2*(x_load - x_c)*U_beta,P), |d phase|_beta(U_beta,P), U_phase,repeat)`

The phase lever prints as one constant [GEN]:

> `degrees(2*(x_load - x_c)*U_beta) = 0.7792226013779199 * U_beta`   [deg per (rad/m)]

because `2*(x_load - x_c) = 13.6000 mm` — the one-way `x_load - x_c` is `6.8000 mm`, and the rotation sits on the
`13.6000 mm` lever (§8.1) [GEN]. The final `T_phi` term, `U_phase,repeat`, is the **P1-versus-P2 port-plane phase
repeatability** and is `[AWAITING: P2]`; Table 10 prints the first three terms of the phase maximum and leaves
that term to the measurement.

**`T_M` is not a function of `F_P` alone.** This is the structural change from the earlier draft. A run with an
effectively zero port-plane floor can still carry a large `T_M` if the frozen beta is imprecise: at the
`delta_fraction` = 0.010000 rung of Table 10 the beta-transfer magnitude term alone is **1.480850 %** for load M
and **2.659301 %** for load Q, both above the 1 % engineering floor [GEN]. The third term is what makes the
tolerance an **instrument** property — a statement about a frozen constant and its provenance — rather than a
measurement-arithmetic property of the floor.

**Table 10 — the two uncertainty radii as functions of `U_beta`** [GEN]. First, what a measured `U_beta,P` must
beat: the beta error at which the beta-transfer term reaches the engineering floor, inverted from Table 8's own
transfer curve.

| Channel | Load | Crossing | `delta_fraction` | of `beta` [%] | `U_beta` [rad/m] |
|---|---|---|---|---|---|
| magnitude | **M** | beta-transfer term = 1 % | 0.006744700 | 0.674470 | **1.553526** |
| magnitude | **Q** | beta-transfer term = 1 % | 0.003747568 | 0.374757 | **0.863188** |
| phase | **M** | beta-transfer term = 3 deg | 0.017774323 | 1.777432 | **4.094011** |
| phase | **Q** | beta-transfer term = 3 deg | 0.017661910 | 1.766191 | **4.068118** |

Past those crossings the radius is set by the run's own beta-transfer error and by nothing else. Second, the two
rungs `delta_fraction` = **0.010000** and **0.045562**, with the resulting radii at both `F_P` candidates.
`F_P = 0.0038` is the candidate kept for comparability (`3*F_P*100` = **1.1400 %**). **`F_P = 0.0075` is UNPROVEN
/ ILLUSTRATIVE ONLY**: it has no committed provenance, and no frozen number may be quoted at it [GEN].

| Load | `F_P` | `delta_fraction` | `U_beta` [rad/m] | `\|dGamma\|` [%] | `d phase` [deg] | `3*F_P` [%] | `T_M` [%] | `T_phi` [deg] |
|---|---|---|---|---|---|---|---|---|
| **M** | 0.0038 | 0.010000 | 2.303329 | 1.480850 | 1.688624 | 1.1400 | **1.4808** | **3.0000** |
| **M** | 0.0038 | 0.045562 | 10.494425 | 6.622287 | 7.678885 | 1.1400 | **6.6223** | **8.1775** |
| **M** | 0.0075 *unproven* | 0.010000 | 2.303329 | 1.480850 | 1.688624 | 2.2500 | **2.2500** | **3.0000** |
| **M** | 0.0075 *unproven* | 0.045562 | 10.494425 | 6.622287 | 7.678885 | 2.2500 | **6.6223** | **8.1775** |
| **Q** | 0.0038 | 0.010000 | 2.303329 | 2.659301 | 1.700281 | 1.1400 | **2.6593** | **3.0000** |
| **Q** | 0.0038 | 0.045562 | 10.494425 | 11.864404 | 7.713286 | 1.1400 | **11.8644** | **8.1775** |
| **Q** | 0.0075 *unproven* | 0.010000 | 2.303329 | 2.659301 | 1.700281 | 2.2500 | **2.6593** | **3.0000** |
| **Q** | 0.0075 *unproven* | 0.045562 | 10.494425 | 11.864404 | 7.713286 | 2.2500 | **11.8644** | **8.1775** |

Read the `0.045562` rows against each other: the magnitude radius is **11.8644 %** for Q against **6.6223 %** for
M, so the half-load is the harsher case and no choice of floor rescues it — the ordering §8.5(c) states of the
*error* appears here in the *radius* [GEN]. Read the two `F_P` blocks against each other: `F_P` moves `T_M` and
leaves `T_phi` untouched, which is the whole reason the two channels are budgeted separately.

### 7.2 What `T` is not

Three constructions are excluded, and each is excluded for a reason that is not a matter of taste.

**(a) The analytic-versus-engine dispersion difference is not an uncertainty.** `2*d*Delta_beta` is **22.6087 deg**
at the de-embed port lever `2d` = **37.6000 mm** (§4.2, Table 7) and **8.1776 deg** at the graded lever
`2*(x_load - x_c)` = **13.6000 mm** (§8.1, Table 7) [GEN], where `Delta_beta` is the difference between the
engine's `beta` and the analytic `beta` — a **phase consequence of numerical dispersion**, not an instrument
uncertainty. It may not set a tolerance, may not widen one, and may not justify one; no term of `T` is derived
from it. `Delta_beta` appears in this file only in this paragraph, as the named rejected construction, and in §8's
reference, where the same number is reported as a **reference** and nothing more.

**(b) The 1 percent / 3 degree analytic-confirmation claim is retired.** No verdict in this file may be expressed
against it. The `1.0` and `3.0` that survive inside `T` are an engineering floor and not a claim: they exist so
that the radius never collapses to zero (§7.1), they are entered through `max()` and can be exceeded, and they
are not a target the instrument is asked to meet.

**(c) No separation may be divided by three.** The factor `3` in `3*F_P` is a convention that sets a floor; it is
not a licence to soften a separation. Separations are compared against `2*T` in full (§7.5): the factor `2`
belongs to the non-overlap rule, the factor `3` belongs to the floor, and dividing one by the other is a change
of rule rather than a scaling.

### 7.3 The budget, channel by channel

| Contribution | What measures it | Channel | How it enters | Status |
|---|---|---|---|---|
| **Engineering floor** | nothing — declared, not measured | both | `max()` operand: `1.0 %` / `3.0 deg` | fixed by §7.1 |
| **Port-plane floor `3*F_P`** | P1 control: load-free port-plane `\|Gamma\|` | magnitude | `3*F_P*100` operand of `max()` | `[AWAITING: P1]` |
| **Beta-transfer term** | `U_beta,P` from the P1 fit and the P3 step-count twin (§7.4) | both | `\|dGamma_percent\|` / `\|dPhase_deg\|` operand of `max()` | `[AWAITING: P1/P3]` |
| **Port-plane phase repeatability `U_phase,repeat`** | P1 versus P2, identical repeat | phase | fourth operand of `max()` | `[AWAITING: P2]` |
| **Harmonic-number / `Z0` reference spread — DELIBERATELY OUTSIDE `T`** | the analytic bracket of §5 crossed with `X_cut` | both | **does not enter `T`**; reported separately, below | [GEN], reported not measured |

**The fifth row is reference spread, not instrument uncertainty, and it is in the table only in order to be
excluded.** It is the movement of the *predicted* reflection produced by the harmonic-number choice for `Z0` —
`Z0` in **[48.209081, 48.685768] ohm** crossed with `X_cut` in `{inf, 300, 200}` ohm — namely **M** 1.948411 %
and 9.2179 deg, **Q** 1.260188 % and 5.5614 deg, **S** 0.000397 % and 0.0113 deg [GEN]. It **never enters `T`**,
it **never enters a verdict**, and it is **never quoted as a point prediction**: it is the width of a prediction
whose inputs are bracketed, and a bracket is not a measurement. Per **+1 % of `Z0`** the graded magnitude moves
by **−0.662252 %** for M, **−0.793651 %** for Q and **+0.000394 %** for S [GEN], so a report that quotes one `Z0`
with no bracket has dropped a spread of this size from its prediction — not from its radius.

### 7.4 How `U_beta,P` is obtained — the freeze rule

The beta-transfer term is the only operand of `T` that depends on the frozen propagation constant, so it is the
only one whose provenance has to be predeclared. Three runs, in this order:

1. **P1** — the production **load-free** run, at the frozen geometry and **2400 steps**. Its two-wave fit gives
   `beta_engine` and the curvature standard error `sigma_beta` of that fit; its port plane gives `F_P`.
2. **P2** — an **identical repeat** of P1, used for the **port-plane phase repeatability** `U_phase,repeat` only.
   It is not used to narrow `U_beta`.
3. **P3** — the **same physics at a higher step count**, used **only** to form the **empirical sensitivity
   estimate** `0.5 * |beta(P1) - beta(P3)|` of step-count sensitivity (record length and settling). It is **not**
   a discretisation-convergence study and **not** a rigorous bound on total numerical error: the timestep is
   unchanged between P1 and P3, so no temporal-convergence claim is available from this pair, and any such claim
   would need a separate study that varies the timestep with the other numerical parameters held fixed. The rungs
   and the stopping rule are fixed in advance in §10.1 and are never re-chosen after a result is seen. A
   loaded run at a different step count is **invalid by construction**: it changes the dispersion against which the
   load is graded, so it cannot be its own control.

`beta_engine` is the free two-wave fit of P1 and is **frozen before any loaded result exists**. It is then used
in exactly two places — the de-embedding and the predicted port-plane phase — and it is **never refit per loaded
check**. `beta_model` enters no graded comparison (§7.2(a), §8).

> `U_beta,P = MAX(sigma_beta from the P1 fit, 0.5 * |beta(P1) - beta(P3)|)`

a **deliberately conservative maximum, not a quadrature sum**: the two terms answer different questions — fit
conditioning and step count — and the smaller one is not evidence that the larger one is absent.

The second term is an **empirical sensitivity estimate** in the sense of item 3 above — a measured difference
between two step counts, not a convergence order and not an error bound — and it carries that name wherever it is
quoted in this file.

Reported beside it, never substituted for it, is the **residual-implied** beta error. The normalised fit residual
is a near-linear detector of a beta error, `residual ≈ 0.3410 * delta_fraction`, i.e. approximately **0.34 times
the fractional beta error** — **0.003410163** at a beta error of 1 % (Table 8) [GEN] — so a residual of `1e-4`
implies a fractional beta error near `3e-4` (`0.0293 %` of beta, §8.5(b)) [GEN].

**The loaded-run residual is a consistency check on the frozen beta, not a contribution to `T`.** A loaded run
whose normalised fit residual exceeds **0.003410163** — Table 8's value at a beta error of 1 %, where the
beta-transfer magnitude term for load M has already reached **1.480850 %**, i.e. past the engineering floor — is
reported as **`FAILED`** (§7.6), and not as a physics verdict. The residual does not widen `T`; it decides whether
the run that would have used `T` is admissible at all.

### 7.5 Separation, and the rule it feeds

A **separation** is the **minimum, over the response sets, of the channel distance** between the hypothesis
bracket and a wrong model — never the difference of nominal centres. Five statements fix it:

1. **The hypothesis is never a point.** Its response set is `Z0` in **[48.209081, 48.685768] ohm** crossed with
   `X_cut` in `{inf, 300, 200}` ohm and with the load-variant bracket of §5 — six points for M and for Q, two for
   S [GEN].
2. **Each wrong model is a set too.** `W1`, `W1b`, `W2` and `W3` are built from the **full model, including the
   series cut capacitance `C_cut`**, never from ideal components; a wrong model evaluated at one point is not a
   wrong model.
3. **Separation is a minimum over pairs.** A **maximum** over pairs — the friendliest bracket ends — may never be
   quoted as a verdict, and neither may a nominal-centre gap (§9.1).
4. **Phase distances are circular** on (−180, 180] deg. No phase distance is quoted outside that interval.
5. **The channels are reported separately.** Magnitude and phase are separate verdicts, and **no single overall
   "resolved" label is ever formed** for a case.

**Rule.** `RESOLVED_AGAINST_W` iff **separation > 2 * `T`** in that channel, applied **per channel**. The
pairwise-contrast rule — "effect > `T`" — is named here and **rejected in advance**: it sets the radius directly
against a raw separation, so it charges a single comparison twice and cannot fail for the reason a non-overlap
rule fails. The two rules are never mixed in one report.

Table 9's counts over its 15 (case, variant) pairs, at the candidate radii it prints [GEN]:

| Channel | `T` | `2T` | pairs `RESOLVED` |
|---|---|---|---|
| magnitude | 1.00 % | 2.00 % | **10 / 15** |
| magnitude | 1.14 % | 2.28 % | **10 / 15** |
| magnitude | 2.25 % | 4.50 % | **10 / 15** |
| phase | 3.000 deg | 6.000 deg | **7 / 15** |
| phase | 5.000 deg | 10.000 deg | **6 / 15** |
| phase | 10.000 deg | 20.000 deg | **5 / 15** |
| phase | 16.375 deg | 32.750 deg | **5 / 15** |

These are **counts, not verdicts**. The radii at which they are computed are candidate values, the measured `T`
does not exist yet, and **no pair's verdict is issued in this section**: the counts fix what will be counted, and
they pre-announce no answer.

### 7.6 Verdict vocabulary

Exactly three labels exist. There is no fourth, and none of the three may be reworded in a report.

| Label | Meaning |
|---|---|
| **`RESOLVED_AGAINST_W`** | separation exceeds **twice the measured radius** in that channel, so that wrong model is excluded **on that channel**. Channel-specific by construction: a case may be resolved on phase and unresolved on magnitude, and that combination is the expected outcome for M versus W2 and for S versus W1 (§7.7). |
| **`UNRESOLVED_AT_FLOOR`** | separation does not exceed twice the measured radius because the **instrument floor is too high to decide**. It must derive from the **measured P-control floor**. It may **never** be issued from the unproven `F_P = 0.0075` candidate, which has no committed provenance (§7.1, Table 10). |
| **`FAILED`** | the **run itself is invalid**: residual gate breached (§7.4), frozen beta missing, or the acquisition self-test of §10.2 failing. `FAILED` is a statement about the run, never about the physics. |

### 7.7 What this geometry can and cannot settle

The loads' own **reference brackets** already exceed a 1 percent floor for **M** and for **Q**, and sit far inside
it for **S**: **M** 1.948411 %, **Q** 1.260188 %, **S** 0.000397 % [GEN, Tables 9 and 10]. S's bracket is more than
twenty times inside the 1 percent floor; M's and Q's are outside it before any measurement is taken. An
analytic-confirmation claim at **1 percent / 3 degrees** is therefore **unreachable by construction** for this
geometry, and no amount of measurement care changes that: the width that defeats it is the bracket of the
*prediction*, and that bracket is already in §5.

The scenario table of the earlier draft — which graded each load either *passable against the claim* or
`UNRESOLVED_AT_FLOOR` (the retired label itself is deliberately not reprinted: no verdict in this file may be
expressed against the claim) — was **not** diagnosing an instrument failure. It was answering a question the geometry had
already closed. The correct response is to **retire the claim**, not to widen it and not to re-tune it until a
load passes: a tolerance adjusted to make a closed question look open is precisely what §11.1(8) prohibits.

What remains is **discrimination between predeclared wrong circuit models, on channel-specific grounds**
[GEN, Tables 9 and 10]:

| Pair | Phase separation | Magnitude separation | What may be said |
|---|---|---|---|
| **M vs W2** | **170.782066 deg** | **0.000000 %**, brackets **OVERLAP** | decidable in **phase**; not decidable in **magnitude** at any radius |
| **S vs W1** | **178.842911 deg** | **0.019998 %** | decidable in **phase**; not decidable in **magnitude** at any radius near the floor |

Both rows are Table 9's [GEN]. The magnitude entry of the first row is identically zero because the admissible
brackets intersect (§9.3(ii)); the magnitude entry of the second is 0.019998 %, two orders of magnitude below the
floor, because S's bracket is nearly `Z0`-independent (§5.4). Neither row is a defect of the instrument and
neither is repairable by tolerance: they are the questions this geometry answers and the ones it closes.



## 8. What a wrong `beta` does to the graded number

This section is the reason the two levers of §4 exist **and the reason `beta` is frozen from a load-free control
instead of being refitted per loaded check** (§7.4). It has two halves: **which distance multiplies a beta error**
(§8.1–§8.2, Table 7), and **what a beta error does inside the estimator itself** (§8.4, Table 8). The first is
bookkeeping on planes; the second is a property of the fit and cannot be undone by choosing a plane. §8.3 sits
between them as a **cited and quarantined** measured discrepancy.

**Rule — everything in this section is a numerical-dispersion reference, reported outside pass/fail.** The
dispersion gap of §8.3 and the transfer ladder of §8.4 say what a beta error *would* cost. They set no term of
`T` (§7.2(a) forbids the first outright), they derive no tolerance, radius or verdict, and they are not criteria
for any run. Their one operative consequence is the ordering of §7.4: because §8.4's transfer function is this
steep on the **13.6000 mm** graded lever, `beta` must come from the load-free P1 fit and must never be refitted
against a loaded check — a refit would move the graded number by exactly the amounts tabulated below.

### 8.1 Table 7 — the lever arm

| Lever | `L` [mm] | `2L` [mm] | description |
|---|---|---|---|
| `fit_to_load` | 6.8000 | **13.6000** | station centroid → load column (**the graded lever**) |
| `port_to_load` | 18.8000 | **37.6000** | port plane → load column (**the table-1 de-embed lever**) |

Planes: `x_port` = 3.2000 mm, `x_c` = 15.2000 mm, `x_load` = 22.0000 mm (`N = 55`) [GEN]. **The graded lever
is `2 * (x_load − x_c)` = 13.6000 mm, NOT `2d` = 37.6000 mm** [GEN]. The same beta-error fraction `delta`
rotates the two levers as follows:

| `delta` [%] | `delta_fraction` | graded [deg] `2*beta*L*delta` | de-embed [deg] `2*beta*d*delta` | ratio de-embed/graded |
|---|---|---|---|---|
| 0.1000 | 0.001000 | **0.1795** | **0.4962** | 2.7647 |
| 0.3000 | 0.003000 | **0.5384** | **1.4886** | 2.7647 |
| 1.0000 | 0.010000 | **1.7948** | **4.9621** | 2.7647 |
| 3.0000 | 0.030000 | **5.3844** | **14.8863** | 2.7647 |
| 4.5562 | 0.045562 | **8.1775** | **22.6084** | 2.7647 |

All values [GEN].

**Rule.** The ratio is **constant at 2.7647** — it is a ratio of lengths (`d / (x_load − x_c)` = 18.8000 /
6.8000), so it carries no physics and no uncertainty. Consequence: **quoting the port lever for a beta error
overstates it by 2.7647×.** A claim such as "a 1 % beta error costs 4.96 deg" is a statement about the
**port-plane** reflection, not about the graded number, whose cost is **1.7948 deg**. Both are true; only one
of them is about the quantity `emfit/graded.py` emits.

### 8.2 The common-beta escape, closed

§4.3 already measured it (`common_beta_cancels_port_vs_load = True`, max deviation **1.373270e-15** [GEN]). In
the generator's own reading: the de-embed factor `exp(-2j*beta*d)` multiplies the measurement and the
prediction **alike** and cancels in their ratio, so **grading at the port plane is the same comparison as
grading at the load column** [GEN]. Therefore:

- the **verdict** of §9 is unchanged by the choice of plane — the de-embed rotation is a common factor and
  leaves both separations unchanged [GEN];
- the **quoted sensitivity to `Delta_beta` in degrees** is *not* unchanged, and the correct one for the graded
  number is the **13.6000 mm** lever.

That pair of statements is the whole content of this subsection, and the two must be quoted together. The
first without the second invites "the plane doesn't matter"; the second without the first invites "the plane
changes the verdict".

### 8.3 A measured beta discrepancy, cited and quarantined

| Quantity | Value | Provenance |
|---|---|---|
| `beta_engine` | **240.827412 rad/m** | [CITED] `evidence/termination/build_A_p51_n9600.json` — **not recomputed here** |
| `beta_model` | **230.332850 rad/m** | [CITED], same file (§2.2) |
| ratio | **1.045562593** | [CITED] |
| implied `delta` | **4.5563 %** | [CITED] — the `delta = 0.045562` rung of §8.1, i.e. the observed discrepancy, not a round number |
| `2*beta*d` | **518.8196 deg** (engine) vs **496.2110 deg** (analytic); mod 360: **158.8196 / 136.2110** | [CITED] |
| `2*d*Delta_beta` | **22.6087 deg** at the de-embed port lever `2d` = **37.6000 mm** (`d` = 18.8000 mm, §4.2, Table 7); **8.1776 deg** at the graded lever `2*(x_load - x_c)` = **13.6000 mm** | [CITED] |

**Rule.** The 4.5563 % beta gap is a **numerical-dispersion phase consequence** — the FDTD mesh disperses the
tone, so the engine's `beta` exceeds the analytic `beta` — and it is **NOT an instrument uncertainty**. It
**does not belong in `T_phi`** [GEN]. It is quoted here for exactly one reason: a reader who computes
`2*beta*d` with the engine's beta will get **518.8196 deg instead of 496.2110 deg** and will find a **22.6087
deg** phase discrepancy that is already explained. Putting that number into §7's budget would inflate `T_phi`
by a quantity that is model-vs-mesh disagreement on a *known* cross-section, not measurement noise on an
*unknown* load.

### 8.4 Table 8 — the estimator's beta-error transfer function

Exact data, 2-amplitude fit on 9 stations. `beta` in use = 230.332850 rad/m; station `u = x − x_c` [mm] =
−4.8000, −3.6000, −2.4000, −1.2000, +0.0000, +1.2000, +2.4000, +3.6000, +4.8000 [GEN]. Truth data are built
with the true `beta`; the fit **and** the load-plane rotation are then re-run at `beta * (1 + delta)`, so a
wrong beta is applied **twice** — once in the fit, once in the rotation — exactly as on a real run [GEN].

**Case M** (`R = 48.685768 Ω`, `Z0 = 48.685768 Ω`, `X_cut = 300.0 Ω`): truth `|Gamma_load| = 0.331399427`,
phase = −6.1748 deg [GEN].

| `delta` [%] | `delta_fraction` | \|Γ\| recovered | abs err [%] | phase err [deg] | norm. residual |
|---|---|---|---|---|---|
| 0.0500 | 0.000500 | 0.331153 | −0.074395 | +0.084474 | 0.000169379 |
| 0.1000 | 0.001000 | 0.330906 | −0.148753 | +0.168944 | 0.000338876 |
| 0.2000 | 0.002000 | 0.330414 | −0.297358 | +0.337870 | 0.000678227 |
| 0.3000 | 0.003000 | 0.329922 | −0.445815 | +0.506777 | 0.001018053 |
| 0.5000 | 0.005000 | 0.328939 | −0.742285 | +0.844538 | 0.001699132 |
| 1.0000 | 0.010000 | 0.326492 | −1.480850 | +1.688624 | 0.003410163 |
| 2.0000 | 0.020000 | 0.321634 | −2.946628 | +3.375428 | 0.006868009 |
| 3.0000 | 0.030000 | 0.316828 | −4.396954 | +5.060400 | 0.010373714 |
| 4.5562 | 0.045562 | 0.309453 | −6.622287 | +7.678885 | 0.015924845 |
| 10.0000 | 0.100000 | 0.284731 | −14.082298 | +16.803566 | 0.036264400 |

Thresholds for M: `|abs err| ≤ 0.1 %` needs **`delta` = 0.067218 % of beta** (`delta_fraction` =
0.000672176, bracketed by [0.0005, 0.001]); `|phase err| ≤ 0.1 deg` needs **0.059190 %** (0.000591902, same
bracket) [GEN].

**Case Q** (`R = 24.342884 Ω`, `Z0 = 48.685768 Ω`, `X_cut = 300.0 Ω`): truth `|Gamma_load| = 0.199579940`,
phase = −3.7141 deg [GEN].

| `delta` [%] | `delta_fraction` | \|Γ\| recovered | abs err [%] | phase err [deg] | norm. residual |
|---|---|---|---|---|---|
| 0.0500 | 0.000500 | 0.199313 | −0.133683 | +0.085104 | 0.000197140 |
| 0.1000 | 0.001000 | 0.199046 | −0.267292 | +0.170200 | 0.000394418 |
| 0.2000 | 0.002000 | 0.198514 | −0.534282 | +0.340361 | 0.000789392 |
| 0.3000 | 0.003000 | 0.197981 | −0.800971 | +0.510486 | 0.001184921 |
| 0.5000 | 0.005000 | 0.196919 | −1.333442 | +0.850620 | 0.001977648 |
| 1.0000 | 0.010000 | 0.194273 | −2.659301 | +1.700281 | 0.003969204 |
| 2.0000 | 0.020000 | 0.189026 | −5.287997 | +3.396619 | 0.007994142 |
| 3.0000 | 0.030000 | 0.183842 | −7.885520 | +5.088789 | 0.012075008 |
| 4.5562 | 0.045562 | 0.175901 | −11.864404 | +7.713286 | 0.018537283 |
| 10.0000 | 0.100000 | 0.149397 | −25.144084 | +16.795208 | 0.042218286 |

Thresholds for Q: `|abs err| ≤ 0.1 %` is **UNREACHABLE** — the limit is already exceeded at the first rung
(`delta` = 0.0005), where the error is −0.133683 % [GEN]. `|phase err| ≤ 0.1 deg` needs **0.058752 %**
(0.000587523) [GEN].

### 8.5 Two consequences, and the one that matters most

**(a) What the beta control must achieve.** `U_beta,P` must beat the **tightest** delta quoted above for a
0.1 % / 0.1 deg grade: **0.0588 % of beta = 0.1353 rad/m** [GEN]. The reachable entries span **0.0588 …
0.0672 %** of beta = **0.1353 … 0.1548 rad/m** [GEN], i.e. about **0.06 % of beta, 0.14 rad/m**. This is
**[AWAITING: `U_beta,P` from §10.1]** — the number does not exist at filing, and §8.5 states the **bar** it
must clear, not its value.

**Where the bar comes from, in one sentence, and it is a declared engineering tolerance.** The bar **0.1353 rad/m =
0.0588 % of `beta`** is **(c) a declared engineering tolerance**, read off Table 8's beta-error transfer function as
the tightest of the four reachable 0.1 % / 0.1 deg thresholds of §8.4 — graded magnitude within **0.1 %** and
graded phase within **0.1 deg**, with Q's 0.1 % magnitude limit simply **UNREACHABLE** at any `delta` (§8.4) — so
the binding entry is Q's phase at `delta` = **0.058752 %** (`delta_fraction` = 0.000587523), and
`0.000587523 * 230.33285017781705` = **0.1353258 rad/m**, printed throughout this file as **0.1353 rad/m**. It is
**not** (a) a `sigma_beta` established by a repeat control: `sigma_beta` comes from the **P1** fit (§7.4 item 1),
where it is already an operand of `U_beta,P` in its own right, and §7.4 item 2 states that P2 is not used to
narrow `U_beta` at all. It is
**not** (b) the C12 tolerance chain either: C12 is the forward/backward separation gate
(`docs/analysis/capability_census.md:298`, gate state 'DESIGN ONLY'), it carries no beta band, and no document in
this repository states a rule of the form `U_beta <= 1/3` of a C12 band. The bar is therefore **declared**, fixed at
filing, and its only justification is the transfer function it is read from.

**The bar is deliberately stricter than §7.1's floors require, which is exactly why it can never be relaxed later.**
For the claim §7 actually grades, M's magnitude reaches the 1 % floor only at a beta error of `delta` = 0.006744700,
i.e. `U_beta,P` = **1.553526 rad/m** (Table 10, §7.1) — **11.5x** the bar. A bar that tight is chosen so that a
freeze failing against it cannot afterwards be redescribed as a tolerance problem and so that no verdict is ever
traded against it; §10.1's Option A closes the campaign instead, and the bar is not re-examined.

**(b) The residual is an in-run detector — use it.** The normalized residual is a **near-linear** detector of a
beta error computable from the run's own data with **no knowledge of the truth**:
`residual ≈ 0.3410 * delta_fraction` (M: 0.003410163 at `delta` = 1 %) [GEN], so a measured residual of
`1e-4` implies `delta ≈ 0.0293 %` of beta [GEN]. **Rule:** every graded record must carry its
`fit.residual`, and a residual inconsistent with the `delta` claimed for the run **invalidates the beta
provenance, not the load**. This is the cheapest guard in the whole design and it needs nothing that §10's
control runs do not already produce.

**(c) Q is not the easy case.** Q's magnitude tolerance to a beta error is roughly **1.8× tighter** than M's
(−0.267292 % vs −0.148753 % at `delta` = 0.1 %) [GEN], and at 0.05 % it is already past 0.1 %. A design that
justifies itself on M's numbers has not justified itself on Q's.

### 8.6 One inconsistency in the printed output — retracted upstream

An earlier revision of this section recorded an inconsistency in the generator's printed output: Table 8's
header labelled the graded lever **"2L = 6.8000 mm"**, while Table 7 in the same run printed `L = 6.8000` and
`2L = **13.6000**` [GEN], and the §8.1 rule states `2 * (x_load − x_c) = 13.6000 mm`.

**The inconsistency no longer exists.** It was a defect in the generator's print statements, not in any
computed number, and it has been **fixed in the generator** (`4362176`), which now prints the graded lever as
**13.6000 mm = 2·(x_load − x_c)**. This section is retained in retracted form for two reasons: a reader holding
an earlier revision should be able to see that the claim was withdrawn and on what ground; and a withdrawal
belongs on the record, not in a silent edit.

**Consequence for this file: none — which is the point of recording it.** No value in §4–§9 was ever quoted
from a header label. Wherever the graded lever is used as a length this file quotes **13.6000 mm**: the value
Table 7 printed, the value §8.1 derives from the station geometry, and the value the generator now prints.

**Rule.** A retraction names the commit that retires it. A reader must never have to guess whether a recorded
inconsistency is still live.

## 9. Discrimination against the wrong models

### 9.1 How a separation is computed — and the one way it must not be computed

`Z0` bracket = **[48.209081, 48.685768] Ω**, `X_cut` (series) in **[inf, 300, 200] Ω**, shunt variants n/a (no
series cut in the model) [GEN]. Plane: **load plane** (`Gamma_load`) — the de-embed rotation is a common
factor and leaves both separations unchanged [GEN].

The separation of a case from a wrong model is the **MINIMUM over every (truth point, wrong point) pair** —
the gap between the two **sets**, not between their centres [GEN].

**Rule — three numbers that must never be used as the verdict:**

| Forbidden number | What it is | Why it is not the verdict |
|---|---|---|
| **maximum over pairs** | the *best* single pair, e.g. M vs W2 magnitude **1.3083 %** | a separation is only as good as its **worst** admissible pair; the maximum can be made large by choosing the friendliest bracket ends |
| **nominal-centre gap** | centre-to-centre distance, e.g. **0.5836 %** for M vs W2 | carries no coverage; two sets can have a large centre gap and still overlap |
| **any single-endpoint gap** | a gap computed at one `Z0` or one `X_cut` | the bracket of §2.3 is not a choice, and §9 is written so that no choice of end can produce a verdict |

All three forbidden numbers are [GEN]. The permitted number is the **minimum**.

### 9.2 Table 9 — M, Q and S against their wrong models

Truth brackets (load plane): **M** `|Γ|` ∈ [0.329029, 0.335523], phase ∈ [−9.2179, +0.0000] deg (**6** points);
**Q** `|Γ|` ∈ [0.199059, 0.201579], phase ∈ [−5.5614, +0.0000] deg (**6** points); **S** `|Γ|` ∈
[0.999796, 0.999800], phase ∈ [−178.8542, −178.8429] deg (**2** points) [GEN]. S has 2 points because
`X_cut` does not apply to it.

**Load M** — truth `|Γ|` [0.329029, 0.335523], phase [−9.2179, +0.0000]:

| Variant | wrong \|Γ\| bracket | wrong phase [deg] | mag sep [%] | phase sep [deg] | mag brackets |
|---|---|---|---|---|---|
| W1 element absent | [0.899104, 0.952038] | [−25.9595, −17.8171] | **167.970485** | **8.599153** | clear |
| W1b perfect open | [1.000000, 1.000000] | [+0.0000, +0.0000] | **198.041780** | **0.000000** | clear |
| **W2 transposed** | [0.331150, 0.333333] | [−180.0000, −180.0000] | **0.000000** | **170.782066** | **OVERLAP** |
| W3 R ×2 | [0.485813, 0.502460] | [−13.6813, +0.0000] | **44.792597** | **0.000000** | clear |
| W3 R /2 | [0.199059, 0.201579] | [−5.5614, +0.0000] | **38.735153** | **0.000000** | clear |

**Load Q** — truth `|Γ|` [0.199059, 0.201579], phase [−5.5614, +0.0000]:

| Variant | wrong \|Γ\| bracket | wrong phase [deg] | mag sep [%] | phase sep [deg] | mag brackets |
|---|---|---|---|---|---|
| W1 element absent | [0.899104, 0.952038] | [−25.9595, −17.8171] | **346.030594** | **12.255641** | clear |
| W1b perfect open | [1.000000, 1.000000] | [+0.0000, +0.0000] | **396.083561** | **0.000000** | clear |
| W2 transposed | [0.497540, 0.500000] | [−180.0000, −180.0000] | **146.821506** | **174.438554** | clear |
| W3 R ×2 | [0.329029, 0.335523] | [−9.2179, +0.0000] | **63.225741** | **0.000000** | clear |
| W3 R /2 | [0.110949, 0.112087] | [−3.0964, +0.0000] | **43.691636** | **0.000000** | clear |

Note the `W3 R ×2` bracket: **[0.329029, 0.335523] with phase [−9.2179, +0.0000]** — byte-for-byte M's truth
bracket, because `24.342884 × 2 = 48.685768` Ω (§3.4). This is the structural note of §3.4 in numbers: it is
**not** a failure of discrimination, because Q is never graded against M here.

**Load S** — truth `|Γ|` [0.999796, 0.999800], phase [−178.8542, −178.8429]:

| Variant | wrong \|Γ\| bracket | wrong phase [deg] | mag sep [%] | phase sep [deg] | mag brackets |
|---|---|---|---|---|---|
| W1 element absent | [1.000000, 1.000000] | [+0.0000, +0.0000] | **0.019998** | **178.842911** | clear |
| W1b perfect open | [1.000000, 1.000000] | [+0.0000, +0.0000] | **0.019998** | **178.842911** | clear |
| W2 transposed | [0.005000, 0.005049] | [−89.7135, −89.7107] | **99.494959** | **89.129388** | clear |
| W3 C ×2 | [0.999949, 0.999950] | [−179.4271, −179.4214] | **0.014898** | **0.567159** | clear |
| W3 C /2 | [0.999185, 0.999201] | [−177.7094, −177.6868] | **0.059525** | **1.133521** | clear |

All three tables [GEN]. For S, W1 and W1b print **identical** rows: with the element absent the line is
unterminated and presents a perfect open at the load plane, so "element absent" and "perfect open" **are the
same wrong model for a shunt element** [GEN]. That is a property of the model, not a duplicated row.

### 9.3 The two facts about M vs W2 that a reader will otherwise get wrong

**(ii) `M_W2_mag_brackets_overlap = True`** [GEN]. M's magnitude truth and W2's magnitude bracket overlap, so
**M's magnitude can never vote against W2** — no admissible pair separates them on `|Γ|`. Only the **phase**
can, at **170.782066 deg** [GEN]. **Rule:** a magnitude-only report on M has **no** power against W2, and
saying so is required, not optional.

**(iii) W1b's 0.00 deg phase separation for M is CORRECT, not a bug** [GEN] — and likewise for Q. Reason: M's
truth bracket **contains** the member `X_cut = inf` at `Z0 = Z0_HJ`, whose `Gamma` is exactly `1/3`
(0.335523 at the other `Z0`), phase **+0.0000 deg** — **phase-indistinguishable from a perfect open**. What
rules W1b out is **magnitude**: **198.0418 %** for M, **396.0836 %** for Q [GEN]. **Rule:** a zero phase
separation in this table means "the phase is not the discriminator here", never "the estimator failed to
separate them".

### 9.4 The verdict rule, applied to Table 9's separations

Counts over the **15** (case, variant) pairs, at the thresholds of §7 [GEN]:

| Threshold | `2T` | pairs `RESOLVED` |
|---|---|---|
| `T_M` = 1.00 % | 2.00 % | **10 / 15** |
| `T_M` = 1.14 % | 2.28 % | **10 / 15** |
| `T_M` = 2.25 % | 4.50 % | **10 / 15** |
| `T_phi` = 3.000 deg | 6.000 deg | **7 / 15** |
| `T_phi` = 5.000 deg | 10.000 deg | **6 / 15** |
| `T_phi` = 10.000 deg | 20.000 deg | **5 / 15** |
| `T_phi` = 16.375 deg (a §7.5 candidate radius, not a measured `T`) | 32.750 deg | **5 / 15** |

**Rule (verbatim).** `RESOLVED if separation > 2T, else UNRESOLVED_AT_FLOOR; T is the per-hypothesis
uncertainty RADIUS and the rule is NON-OVERLAP` [GEN].

**What those counts mean, stated flatly.** The magnitude separation is **stable at 10 / 15** across every
magnitude tolerance in the table — stable because the **same five pairs** fail at all three of them, and they
fail for **two different reasons** [GEN]:

| Unresolved magnitude pair | sep [%] | Why it fails |
|---|---|---|
| M vs W2 | **0.000000** | brackets **overlap** (§9.3(ii)); separation is identically zero — no tolerance fixes this |
| S vs W1 | **0.019998** | brackets clear, separation **two orders of magnitude** below the floor |
| S vs W1b | **0.019998** | same row, same model (§9.2); counted twice because it is two variants |
| S vs W3 `C × 2` | **0.014898** | brackets clear, separation below the floor |
| S vs W3 `C / 2` | **0.059525** | brackets clear, separation below the floor |

Four of the five are the **gross-error rows of §5.4**, and they are unresolved for a reason that is the
opposite of a wide tolerance: **S's magnitude bracket is 0.000004 wide while its wrong models sit 0.0149–0.0595 %
away**, so at a 1 % floor the comparison is hopeless by a factor of 20 or more. Reading those four as
"tolerances too loose" inverts the cause. **Only M vs W2 is a bracket failure**; the other four are a
**dynamic-range failure of the check itself**, which is exactly what §5.4 already said S is for.

The phase count behaves in the opposite direction. It **degrades from 7 to 5** as `T_phi` grows, by losing
exactly two rows [GEN]: **7 → 6 at `2T` = 10 deg**, losing **M vs W1 (8.599153 deg)**; **6 → 5 at
`2T` = 20 deg**, losing **Q vs W1 (12.255641 deg)**. Nothing else moves. So **the phase verdict is the one a
wide beta budget destroys** — §8's lever, showing up here as a count.

**Rule — the two counts fail for unrelated causes and may not be traded against each other.** Magnitude fails
where a wrong model lands **inside** the truth bracket (W2) or where the truth bracket is too **tight** to see
the wrong model (S); phase fails where a wrong model is **phase-degenerate** by construction (W1b, W3) or where
the beta budget is **wide**. A report that quotes one count and not the other has quoted a number, not a
result.

**Rule — the counts are not a score.** 10/15 and 7/15 are **not** "the instrument works", and they are not
"the instrument fails". They are **counts at candidate radii**, not verdicts: the radii are the candidate values
of §7.5, no measured `T` exists yet, and the only vocabulary in which a verdict may ever be issued is §7.6's
(`RESOLVED_AGAINST_W`, `UNRESOLVED_AT_FLOOR`, `FAILED`). No verdict exists before the P control has run. §9's
job is to say **which discriminations survive** at a stated radius, i.e. that a wrong model of the W1/W1b/W3 kind
is separated by magnitude at 2T = 2 % with room to spare, while W2 is separated on **phase only** for M.



## 10. Acquisition and the control runs that have to happen first

This file contains **no measured number**. Every `[AWAITING: ...]` tag in §7 and §8 names a quantity that
does not exist in the repository yet, and none of them may be guessed, inherited from a sibling document, or
back-filled from the run it is supposed to constrain.

### 10.1 The three runs, in the order they must be done

| Run | What is measured | What it produces | Status |
|---|---|---|---|
| **P1 — the load-free control** | the production load-free run at the frozen geometry, **2400 steps** | `beta_engine` and the curvature standard error `sigma_beta` of the two-wave fit, plus the port-plane floor `F_P` [fraction] | **[AWAITING: P1 has not been run]** |
| **P2 — an identical repeat of P1** | P1 again, nothing changed between the two | the port-plane phase repeatability `U_phase,repeat` [deg] — and nothing else; it is not used to narrow `U_beta` | **[AWAITING: P2 has not been run]** |
| **P3 — the same physics at a higher step count: 4800 steps, extended to 9600 only if the ladder below requires it** | the load-free configuration again at the step count the ladder reaches, every other physical and numerical setting identical to P1 | only the **empirical sensitivity estimate** `0.5 * \|beta(P1) - beta(P3)\|` that enters `U_beta,P` (§7.4), quoted with that name | **[AWAITING: P3 has not been run]** |

**The graded runs are not P3.** M, Q and S at the load plane, on the graded lever `2L` = **13.6000 mm** (§4.2, §8.1), are **the graded runs** — the only numbers §7's rule is ever applied to. They are not a control: a loaded run at a different step count is invalid by construction (§7.4), so the graded runs can supply neither the empirical sensitivity estimate nor the repeatability term. Their status: **[AWAITING: the graded runs have not been run]**.

**Rule — P1 and P2 precede P3 and the graded runs, and the order is not administrative.** `T_M` and `T_phi` are
**defined from** P1 and P2 (§7.1). Running the graded runs first and then choosing a tolerance that makes their
verdicts look defensible is the one failure mode this document exists to prevent, and it cannot be detected
afterwards from the artefact.

**Rule — the P3 step-count ladder is a fixed sequence; the step count is not a parameter chosen after a result is seen.**
P1 runs at **2400 steps**. P3 begins at **4800 steps** (2x the published count) with every other physical and
numerical setting identical to P1 — same mesh, same timestep, same tone, same station window, load-free. Then:

1. `D1 = |beta(P1) - beta(P3 at 4800 steps)|`, in **absolute rad/m** — never a fractional or relative comparison.
2. If `D1 <= 0.1353 rad/m`, **stop**: the bar is satisfied and P3 is the 4800-step run. Equality with the bar
   **satisfies** it.
3. If `D1 > 0.1353 rad/m`, run **9600 steps** with the same settings and form
   `D2 = |beta(P1) - beta(P3 at 9600 steps)|`.
4. If `D2 <= 0.1353 rad/m`, **report both comparisons** and use the **9600-step** result as the final P3 value.
5. If `D2 > 0.1353 rad/m`, the freeze **fails** (Option A). **9600 is the maximum permitted extension**: there is
   no third rung, no re-tuned bar, and no selection of the better-looking of two results. [RULING: docs/design/ruling_p3_step_count_20261210.md]

**Rule — Option A: a failed bar closes the campaign as a documented negative finding.** If `D2 > 0.1353 rad/m` at
9600 steps this campaign closes with the finding *"beta not converged in step count at 9600 steps; freeze fails"*,
the failing numbers attached, and **the bar is not re-examined** — not widened, not replaced, not reinterpreted as
a tolerance. Any re-examination of the bar is a **v7 prereg** with its own filing date, never an edit to this one. [RULING: docs/design/ruling_p3_step_count_20261210.md]

**Rule — the doubled run is additional, never a replacement.** Every P3 rung that was run is reported with its own
`beta`, its own `D` and the bar beside it. `U_beta,P` is computed from the P1 fit against the **final rung reached**
(§7.4), and if that rung fails the bar then **both numbers are preserved on the record** and neither is withdrawn. [RULING: docs/design/ruling_p3_step_count_20261210.md]

**What the half-difference is, and is not.** `0.5 * |beta(P1) - beta(P3)|` is an **empirical sensitivity estimate**
of step-count sensitivity (record length and settling): the timestep is unchanged between the rungs, so it is
**not** evidence of temporal-discretisation convergence and **not** a rigorous bound on total numerical error
(§7.4 item 3). It is quoted under that name wherever it appears, including inside the `U_beta,P` maximum of §7.4. [RULING: docs/design/ruling_p3_step_count_20261210.md]

**Provenance of the four rules above.** The P3 ladder, Option A, the additional-not-replacement clause and the
empirical-sensitivity terminology are **not this file's own choices**: they are the reviewer's ruling on this
plan, fixed before any separation was seen, and transcribed here. That ruling is now filed in-tree as
`docs/design/ruling_p3_step_count_20261210.md` — its date (2026-12-10), its author (ChatGPT, acting as the
independent theory engineer for this campaign), the question that was put to the reviewer and the reviewer's own
words reproduced without editorial change — so every sentence above is checkable against that artefact, and each
of the four blocks carries the `[RULING: …]` tag that names it. Any later proposal to revisit the ladder or the
`0.1353` rad/m bar is answered from that artefact — never from this paragraph, and never from anything above it.

**Rule — `F_P` enters `T_M` as `100 * max(0.01, 3 * F_P)`** [GEN]. The `0.01` floor means that until
`F_P` exceeds **0.003333**, `T_M` is pinned at **1.00 %** and the P1 magnitude measurement is not decision-
relevant. `F_P` is not therefore optional: it is required to **show** that the floor is not doing the work.

**Rule — `U_beta,P` has a printed bar and the P control must be compared against it, not merely reported** [GEN]. The
bar is **0.0588 %** of `beta`, i.e. **0.1353 rad/m** at this tone (§8.5(a)). A `U_beta,P` looser than that
bar converts §9's phase column from a discriminator into decoration, and §8.5(b)'s
**residual ≈ 0.3410 × delta_fraction** detector is what says so in the artefact rather than in prose.

### 10.2 Two self-tests that must be reported with the graded runs, not instead of them

| Self-test | Expected under the model | What a failure means |
|---|---|---|
| **open** at the load plane | `\|Gamma\| = 1.000000`, phase **+0.0000 deg** at the load column | the de-embed rotation of §5.1 is wrong, or the reference plane moved |
| **short** at the load plane | `\|Gamma\| = 1.000000`, phase **±180.0000 deg** at the load column | sign convention of `Gamma` or of the rotation angle; see DR-19 and DR-25 |

Both self-tests are **structural**, not statistical: they either land on the predicted point or the de-embed is
wrong, and no tolerance is involved. They are the only checks in this document that can fail loudly without a
control run. **Rule:** a graded run without both self-tests is not a graded result, it is a plot.

### 10.3 What every graded-run artefact must carry

| Field | Why it is mandatory |
|---|---|
| `fit.residual` | the only in-artefact evidence that the estimator actually converged; a converged-looking number with a large residual is a non-result |
| the `2L` value used | the graded lever is a fixed consequence of the station geometry (§4.1, §8.1), but an artefact must state the one it used rather than inherit one; the generator header that once mislabelled it was fixed in `4362176` (§8.6) |
| the plane each number is quoted at | five planes exist (§4.1); an unattributed `\|Gamma\|` is not a datum |
| which `beta` branch was used | `beta_one` and `beta_two` are not interchangeable; see DR-24 and DR-25 |
| the `Z0` assumed | §2.3 fixes a **bracket**, not a value; a single `Z0` with no bracket is an undeclared assumption |
| **the eleven-key geometry fingerprint the freeze was taken over** | a free-standing `beta` is not a frozen `beta`. The frozen geometry is exactly these eleven keys and no others — `h_m`, `w_m`, `eps_r`, `cell_m`, `n_steps`, `station_window_m`, `n_stations`, `x_centroid_m`, `x_load_m`, `load_column`, `f0_hz` (`emfit/frozen_beta.py`, `REQUIRED_GEOMETRY_KEYS`). A record missing any of them, or carrying an unknown key, is **refused by name**; a load-state key (load present, load value, termination) must **not** appear, because the P1 twin and the graded run have to share one fingerprint |
| **the step count the graded run actually ran, which must equal the frozen `n_steps`** | `n_steps` is one of the eleven keys, so a graded run at a different step count is refused by name rather than silently graded against a different dispersion (§7.4). The frozen `n_steps` is the **final P3 rung** of §10.1's ladder, because that rung's `beta` is the one transferred |
| `f0_hz` = the tone the run **asks for**, **6.0e9** Hz, not the DFT-snapped bin | the snap depends on the record length (`emfit/studies.py:2622`), so a snapped tone would differ between the 2400-step and the 4800-step rungs and **one freeze could not cover both**. The snapped bin is a property of a particular run, not of the geometry |
| the **load plane** as a column and a length, `load_column = 55`, **22.0 mm**, stated explicitly | the driver's default load plane is **20 mm** (column 50), which is **not** the preregistered plane, so an unstated plane silently grades a different geometry. The freeze side and the graded side must state the plane through the **same** code path, because the fingerprint carries no tolerance |
| **which P3 rung produced the frozen `beta`** | `U_beta,P` contains a step-count term, so the record must name the rung it came from (4800 or 9600) and carry `beta(P1)` and `beta(P3)` beside `beta_engine`, exactly as §7.4 carries `sigma_beta` |

**Rule — `fit.residual` is carried, not summarised.** A report that says "the fit converged" without the
residual has replaced a number with an assertion, and this file's whole posture is that numbers keep their
provenance.

## 11. Prohibitions, provenance and the defects this plan is built around

### 11.1 Prohibitions

| # | Prohibited | Reason |
|---|---|---|
| 1 | Any number in this file being treated as frozen | the status line says **PROPOSED**; the inputs are cited, not re-derived here |
| 2 | Recomputing a `[GEN]` number by hand and quoting the hand value | the generator is the single source (§1.2); divergence is a defect, not an improvement |
| 3 | Quoting a `[CITED]` number as if it had been recomputed | §8.3's `beta` pair is the standing example: cited and **quarantined**, never resolved by preference |
| 4 | Filling an `[AWAITING: ...]` from a sibling document, a prior run, or physical intuition | the tag marks a quantity that does not exist; filling it silently fabricates the tolerance |
| 5 | Reading S's tight bracket as evidence of instrument precision | §5.4: S is a **gross-error** check, tight because a near-total shunt reflection is nearly `Z0`-independent |
| 6 | Reading a zero phase separation in §9.2 as a failure to discriminate | §9.3(iii): it means the phase is not the discriminator, and magnitude is |
| 7 | Reporting a magnitude-only verdict on M against W2 | §9.3(ii): the brackets **overlap**; magnitude has no power there, and saying so is required |
| 8 | Choosing `T_M` or `T_phi` after seeing the separation — including widening either one so that a closed question looks open | §10.1; the tolerances are inputs to the verdict, not outputs of it, and §7.7 names the widening move explicitly |
| 9 | Extrapolating outside the `Z0` / cut bracket of §2.3 | §6; no extrapolation rule |
| 10 | Aggregating §9's per-pair counts into a pass/fail score | §9.4: 10/15 and 7/15 are counts, not a verdict |
| 11 | Running a loaded (graded) case before the load-free P1 fit has produced `beta_engine` | §7.4: `beta_engine` is frozen before any loaded result exists and is read from `docs/prereg/frozen_beta_engine.json` (value, `U_beta,P`, provenance, geometry fingerprint); if that artefact is missing the loaded run is **REFUSED**, not refitted |
| 12 | Letting a loaded result revise `beta_engine`, a tolerance, the estimator, or a wrong-model definition | §7.4: the loaded M/Q/S runs are the **graded runs**, not an input to the instrument model; that separation is the whole point of the P control |
| 13 | Using `Delta_beta` as an uncertainty | §7.2(a): it is a numerical-dispersion **reference**, reported outside pass/fail in §8; it may not set, widen or justify a tolerance |
| 14 | Reading a verdict as more than discrimination | §7.2(b), §7.6: the 1 percent / 3 degree analytic-confirmation claim is retired; the claim ceiling is **discrimination between the predeclared wrong models W1, W1b, W2, W3, per channel**, and nothing wider |

### 11.2 Provenance tags

| Tag | Source | How it may be used |
|---|---|---|
| `[GEN]` | generator text, `tools/host/microstrip_load_prereg_numbers.py` (sha256 `b0aad039…c9b8`) | quoted verbatim or rounded as stated; never re-derived |
| `[GEN-JSON]` | the same generator under `--json` (sha256 `38948709…a34c`) | machine-readable cross-check of a `[GEN]` number |
| `[CITED]` | a named file and line, **not** recomputed | attributed in place; a citation is not a measurement |
| `[AWAITING: ...]` | nothing yet — the quantity does not exist | never filled except by the run it names (§10) |
| `[RULING: <path>]` | a binding decision of the independent theory engineer, filed in-tree at `<path>` with its date, its author, the question that was put to it, its own words and the `content_sha256` of the ruling text as stored there | the tagged block transcribes that filing; it may not be edited away from the ruling's content, and a disagreement is answered by a new dated ruling, never by rewriting the tagged text |

The four tags above were written for **quantities** — generator output, a cited value, a number that does not exist
yet — and this table presented them as the whole vocabulary. **They are neither closed nor exhaustive.** `[RULING:
…]` is the fifth, added on 2026-12-11 because a fifth kind of content was already in §10.1 with no way to say what
it was: a decision that has no artefact of its own until it is filed. This table lists the kinds of provenance this
plan has actually had to express; it is not a proof that no other kind can arise, and a sixth tag is an ordinary
extension of the table when a sixth kind appears, not a defect in this one. Nor is the addition a replacement: the
`[AWAITING: …]` placeholder that stood in §10.1's provenance paragraph is retired by the act of filing, while
§11.2's `[AWAITING: …]` row keeps its own narrower meaning — it is filled by the run it names, and by nothing else. The tag **points to** the in-tree artefact and is **not a
substitute for preserving the ruling itself**: the ruling has to exist as a file, and the tag is only the index to it.
The extension is deliberate, and it is **not a reinterpretation of `[CITED]`** — a ruling is a decision, and `[CITED]`
stays exactly what it was: a named file and line, attributed in place, never recomputed (§11.1).

Conversely the original four keep their meanings exactly as written: `[GEN]` and `[GEN-JSON]` are generator text
and are never re-derived by hand (§11.1), `[CITED]` is an attribution and not a measurement (§11.1), and
`[AWAITING: …]` is filled only by the run it names (§10).

### 11.3 Defect register entries this plan is written against

These are existing, catalogued defects in the artefacts this plan grades. They are listed here because a
preregistration that does not name them will be read as endorsing them.

| ID | Statement | Reference |
|---|---|---|
| **DR-19** | the graded `s11` and the load-plane `s11_at_plane` describe **incompatible reflections** in the same artefact | `docs/design/defect_register.md:302` |
| **DR-20** | `line.gamma_re` / `line.gamma_im` are a **reflection coefficient stored under a propagation-constant name** | `docs/design/defect_register.md:348` |
| **DR-21** | `\|line.gamma\| == s11.magnitude` is a **tautology, not a cross-check** | `docs/design/defect_register.md:362` |
| **DR-24** | `s11.magnitude` (**two-wave**) and `s11.phase_deg` (**one-wave**) are **mis-paired under one key** | `docs/design/defect_register.md:406` |
| **DR-25** | the de-embed uses `beta_one` while the magnitude uses `beta_two` | `docs/design/defect_register.md:422` |

**Rule — DR-21 is why this document does not "cross-check" `|Gamma|` against itself.** The comparison is an
identity under the current code, so agreement there is **no evidence at all**; disagreement would be a bug.
Any earlier report that cited that agreement as validation has cited a tautology.

**Rule — DR-24 and DR-25 are why §10.3 requires the `beta` branch to be named.** `s11.magnitude` and
`s11.phase_deg` are computed from **different wave counts and different `beta` branches** under one key. A
`|Gamma|`/phase pair read from that key is **not** a single reflection coefficient, and §5's analytic
predictions are compared against them only with that caveat carried.

**Rule — DR-19 is why §4.1 enumerates five planes explicitly.** Two keys in the same artefact refer to
two different reference planes; a number quoted without its plane cannot be checked against §5 at all.

### 11.4 What would change this from PROPOSED to frozen

| Condition | Not met today because |
|---|---|
| P1, P2, P3 executed and their artefacts attached | none has been run (§10.1) |
| `F_P` and `U_beta,P` replaced by measured values | both are `[AWAITING]` |
| `F_phi` measured and reported beside `U_phase,repeat` | `[AWAITING]`; it is a **reported diagnostic of the P control, not a tolerance term** and not a fourth operand — port-plane contamination is complex, so the control measures its magnitude as `F_P`, its phase contribution to the graded phase is bounded by the 3 deg engineering floor at any candidate `F_P`, and its variability is what `U_phase,repeat` measures |
| the §8.6 header inconsistency resolved in the generator, not in this text | **MET** — the generator's Table 8 header was fixed by `4362176` and now prints the graded lever as 13.6000 mm = 2·(x_load − x_c); §8.6 is retained in retracted form so the withdrawal stays on the record |
| a reviewer sign-off that the tolerances were fixed **before** the separations were seen | cannot be established by the document itself, only by ordering §10.1 |

**Rule — this document is not frozen and must not be cited as if it were.** Its numbers are correct as
*consequences of the stated inputs*; its verdicts are **undefined** until the controls of §10 exist.
