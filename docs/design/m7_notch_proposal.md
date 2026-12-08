# M7 notch structure -- proposal for theory-engineer ruling

**Status: PROPOSAL. Awaiting ruling. Not a spec. Nothing in it is implemented.**

No code has been written for any of this and no solve has been run for it. The purpose of this
document is to put the questions we cannot answer ourselves in front of the reviewer with enough
measured detail that a ruling is cheap to give. Every number in it is either cited to a file or
marked as our own arithmetic.

| id | question |
|---|---|
| R1 | Is a transverse quarter-wave open stub the right M7 target? |
| R2 | **Which beta fixes the stub length?** The repo holds five candidate values at one frequency. |
| R2b | Is the acceptance test a single predicted frequency, or a pre-declared interval? |
| R3 | What error bar may be claimed on \|S21\|? An unexplained -4.90 % \|S11\| residual exists. |
| R4 | Is a lossless substrate acceptable for a notch measurement? |
| R5 | Must the notch be resolved (0.2 GHz grid, ~15x cost) or merely detected? |

---

## 1. The proposed structure

Everything in this table already exists in the repository except the stub itself.

| property | value | source |
|---|---|---|
| substrate height | 1.6e-3 m | `emfit/studies.py:1180` (`MS_H`) |
| substrate eps_r | 4.4 | `emfit/studies.py:1184` (`MS_EPS_R`) |
| substrate loss tangent | **not implemented** -- see 2.1 | `emfit/studies.py`, see 2.1 |
| strip width | 3.2e-3 m, 8 cells | `emfit/studies.py:1182`, `:1220` |
| nominal line impedance | 50.0 ohm | `emfit/studies.py:1228` (`MS_Z0_NOMINAL`) |
| cell | 0.4 mm | banked runs, `n_sub` 4 at 0.1 mm base |
| port plane | x = 3.2 mm, `ix_port = 8` | `emfit/studies.py:3158` |
| load | x = 20.0 mm, `ix_load = 50`, series R 50 ohm | `emfit/studies.py:3222`, `:3242` |
| strip transverse position | y = 40.8 .. 44.0 mm (8 cells); `j0 = 102`, `j1 = 110`, `j_centre = 106` | `emfit/studies.py:3160-3162`, `:3182-3190` |
| clear space each side of strip | 96 cells = 38.4 mm at the banked `n_clean = 96` | `emfit/studies.py:3149-3165` |
| **stub** | **17 cells = 6.8 mm, extending in +y from the strip edge, centred on `ix = 29` (x = 11.6 mm)** | proposed |
| stub termination | none needed; the PEC sheet stops and the end is open by construction | `emfit/studies.py:3182-3190` |
| design frequency | 5827786408.327286 Hz | `evidence/termination/run_build_A.py:673` |

The stub uses the same boolean edge mask that already builds the strip. `studies.py:3186-3189` lays
down a one-cell-thick PEC sheet on the E-field edges at the substrate top
(`strip[cc.idx_ex(x_cells, j_points, k_strip)]` and `strip[cc.idx_ey(x_points, j_cells, k_strip)]`);
a stub is additional True entries in that mask over a narrow x window, for 17 cells in y. An open
termination needs no boundary condition because there is no conductor to terminate.

**The design frequency is not a round number and must not be rounded.** It is bin k = 8 of a DFT
grid: f = k / (n_acc * dt) with n_acc = 1800 and dt = 7.626299478123987e-13 s, giving
5827786408.327286 Hz. An earlier draft of this proposal said "5.83 GHz, chosen because it matches the
C12 pipeline's reference frequency". The intent was right and the number is 0.04 % off; the number
itself does not exist in the repository and is not on the analysis grid (see 2.4).

---

## 2. Four corrections to the draft I was given

These are not quibbles. Each would have put a false statement in front of a fabricator or a
reviewer.

### 2.1 The substrate has no loss tangent, and currently cannot have one

The draft specified FR4 with tan_d = 0.02. There is no dielectric-loss term anywhere in the
time-domain path. `dielectric_loss`, `tan_delta` and `conductivity` do not appear in
`emfit/studies.py`, and the only place `sigma` is written is the lumped series-R load
(`emfit/studies.py:3222-3242`, `sigma[edges] += 1/(edges.size * load.value)`). `tan_delta` appears
only as the parameter name in the closed-form helper `emfit/microstrip.py:414`
(`Microstrip.dielectric_loss`). The KiCad stackup model carries a separate `loss_tangent` field
(`emfit/kicad.py:293`, parsed at `:731`). The FDTD engine reads neither of them.

Consequence: the draft's depth estimate of -15 to -25 dB has nothing behind it. With no dielectric
loss the depth of a quarter-wave stub notch is bounded by radiation and numerical leakage, and a
transverse open stub on a substrate-backed line radiates strongly. **We do not know how deep the
notch will be and we should not guess.** If the ruling is that a notch needs tan-delta to be
meaningful, that is solver work (a conductivity term in the substrate), not a documentation change.

### 2.2 "eps_eff = 3.5" is not a number this repository holds, and the candidates do not agree

The engine never emits a measured eps_eff: build artefacts carry `"eps_eff": null`
(`artifacts/build_C_stub.json:194`) and the summary line prints `eps_eff=n/a` (`:494`). What exists
is, at least, three different things:

- `3.3439383100189377` -- Hammerstad closed form, frequency-independent by construction, stored as
  `line.eps_eff_model` in every build artefact.
- `3.5998542434847574` -- 2-D full-wave cross-section solve at the 100 MHz control point
  (`artifacts/h1_freq_check.json:47`), in a 16 mm box; the same solver at 5827786408.327286 Hz in
  the same box reads `3.652649939747857` (`:39`) -- +1.46 % across the band.
- `3.857208` -- the same solver at 100 MHz in an 8 mm box (`artifacts/box_sweep_z0.txt`), i.e. the
  answer also moves with box size, 3.857208 (8 mm) -> 3.599854 (16 mm).

So eps_eff is ambiguous by more than the tolerance we are arguing about, along two independent axes
(frequency and box). This is why section 3 designs from beta rather than from eps_eff.

### 2.3 The quarter-wave length is 6.8 mm, not 6.9 mm

The draft said lambda_g = 27.7 mm and stub = 6.9 mm. The repository's own recorded value is
`lambda_g = 27.1366 mm` for this geometry (`evidence/termination/run_build_A.py:684`), giving
lambda_g/4 = 6.78373494702483 mm, which is 16.959337367562075 cells on a 0.4 mm grid, i.e. **17
cells = 6.8 mm**. The draft's 6.9 mm is 1.7 % long, which on a quarter-wave resonance is a 1.7 %
error in notch frequency -- the same order as the effects we are trying to resolve.

### 2.4 A 0.2 GHz sweep is not available at the banked settings, and 5.83 GHz is not analysable

The engine analyses only frequencies of the form f = k/(n_acc*dt) for integer k, because the tone is
snapped: `f0 = max(1, int(round(float(f_target) * span))) / span` (`emfit/studies.py:2622`). No code
path analyses an arbitrary frequency. At the banked `nsteps = 2400` (`n_warm = nsteps//4 = 600`,
`n_acc = 1800`, `studies.py:2616-2617`) the bin spacing is 728.4733010409108 MHz and the existing
multifrequency runs use k in {5, 7, 8, 10, 12}: 3.6423665052, 5.0993131073, 5.8277864083,
7.2847330104, 8.7416796125 GHz.

A 0.2 GHz grid needs `n_acc = 6556`, reachable at `nsteps = 8741` (spacing 200007922.79951787 Hz,
4 ppm off target) -- 3.6x the steps of the banked runs. Separately, **5.83 GHz is not on that grid at
all**: the reference is 5827786408.327286 Hz. (A 5.83 GHz *excitation* does appear in the tree,
`"f_pulse": 5830000000.0` at `build_A_50ohm_p51_phasors.json:112`; what does not exist is a 5.83 GHz
*analysis bin*. The distinction matters because the draft's "sweep including 5.83 GHz exactly" is a
request for a bin that cannot be formed.)

---

## 3. R2 -- the beta ambiguity

The repository records five candidate beta values at the same frequency. None is wrong; they are
different estimators. Lengths computed as `lambda_g = 2*pi/beta`, `L = lambda_g/4`:

| beta (rad/m) | what it is | where | lambda_g/4 (mm) |
|---|---|---|---|
| `231.55331672912826` | FDTD station fit, "of record" | `build_A_50ohm_p51_phasors.json:170`; `run_build_A.py:691` | `6.78373494702483` |
| `232.79891853803187` | the other A run, 62x212x22, n_line 54 | `gate_gate_build_A_p51.json:172` | `6.747438246961954` |
| `233.4354545022573` | 2-D full-wave mode, +0.79 % over quasi-TEM | `artifacts/h1_freq_check.json:37` | `6.729039211906464` |
| `232.30694631182445` | `beta_modal` (quoted in a ruling, not stored as a field) | `evidence/e11_h5_beta_discipline_2026-11-09.json:74`; `:76` says taken from the ruling, not from an artefact | `6.761727756028546` |
| `228.62882383816375` | Hammerstad-Kirschning dispersive | `evidence/e11_h5_beta_discipline_2026-11-09.json:53` | `6.870509431860276` |
| `223.35306683909533` | `k0*sqrt(eps_eff_model)`, closed form, **superseded, not graded** | `build_A_50ohm_p51_phasors.json:171` | `7.032794978035856` |

The five graded candidates span **2.102383646442304 %** in stub length
(`6.729039211906464` to `6.870509431860276` mm).

### 3.1 The grid is coarser than the disagreement, so it decides the length for us

Under round-to-nearest, every one of the five lands on **17 cells = 6.8 mm**; the candidate lengths
occupy 16.822598 to 17.176272 cells, inside [16.82, 17.18). The 0.4 mm grid is coarser than the
2.10 % spread, so the built length is not a free design choice -- it is forced, and what varies is
our *prediction* of where the notch lands.

The margin is thin but not as thin as it looks. Measured from the round-to-nearest boundaries at
16.5 and 17.5 cells, the five-body set sits 0.322598 cells (0.13 mm) from flipping to 16 and
0.323728 cells from flipping to 18. (An earlier version of this section quoted 0.1763 and 0.1774,
which are distances to the integer 17 -- they are the boundaries only under a floor rule, and under
floor four of the five would give 16 cells and a 5.1-6.0 % error. Round-to-nearest is the rule
proposed here.)

### 3.2 What that does to the notch frequency

With a 17-cell stub built, the notch lands where a 6.8 mm stub is quarter-wave. Assuming beta
proportional to frequency across the interval: `f_notch = f_ref * (lambda_g(beta)/4) / 6.8 mm`.

| assumed truth | f_notch (GHz) | error vs f_ref |
|---|---|---|
| beta of record | `5.813846812053842` | `-0.23919195551720937` % |
| the other A run | `5.782739545098906` | `-0.7729669564418667` % |
| 2-D full-wave | `5.7669710676838` | `-1.0435410013755375` % |
| `beta_modal` | `5.794986046087134` | `-0.5628271172272749` % |
| Hammerstad-Kirschning | `5.888214924305843` | `1.0369034097099317` % |

**The design therefore carries an irreducible +-1.04 % uncertainty in notch frequency arising purely
from which estimator we call the truth**, before any modelling error, cell quantisation below 0.4 mm,
or numerical effect. The draft's acceptance rule was "if the measured notch centre deviates from the
predicted frequency by more than 3 %, that is a finding, not a correction". As written that rule
cannot do its job: +-1.04 % of estimator ambiguity against a 3 % test leaves the test able to detect
only model errors roughly 3x larger than the ambiguity, and it cannot distinguish "the stub model is
wrong" from "we picked a different beta".

### 3.3 R2 as posed

**Which beta is authoritative for fixing a physical length?**

My read, offered as a recommendation and not as a decision: the of-record `231.55331672912826`,
because it is the only one measured by the same engine and on the same geometry family as the
numbers M7 would quote. I am not ruling on it, because choosing the estimator whose prediction we
then test is choosing how friendly the test is to us, and that choice should not be mine.

### 3.4 A related question we cannot settle from here

Two artefacts both named "p51" disagree about their own mesh. `build_A_50ohm_p51_phasors.json`
records grid [72, 212, 22], n_line 64, beta `231.55331672912826`.
`gate_gate_build_A_p51.json` records grid [62, 212, 22], n_line 54, beta `232.79891853803187`. If
those are two different runs, then "the of-record beta" and "the beta of the geometry we hold field
dumps for" are different numbers by 0.54 %.

**Inference, flagged as an inference:** `artifacts/reference_sim_volume.npz` holds `ez_ycut` with
shape (2400, 62, 22), so the geometry we have full field dumps for appears to be the 62-cell one,
while `VIS_BETA_BANKED_RAD_PER_M` (`run_build_A.py:691`, value `231.55331672912826`) is the 72-cell
value. That inference rests on matching grid dimensions by eye, not on a hash. It needs confirming
before M7 quotes either beta.

---

## 4. R3 -- what error bar may be claimed on \|S21\|

The extraction is implemented and working, and it is single-tone only: `s21_plane` refuses pulse
excitation outright with a `ValueError` (`emfit/studies.py:3294-3298`), so a "sweep" is N separate CW
solves, not one broadband run. From `evidence/termination/build_A_50ohm_multifreq_summary.json`
(a twin-run file of the same name exists under `twin_multifreq/`; all rows quoted here are the
non-twin file):

| k | f (GHz) | \|S21\| | \|S11\| | arg S11 (deg) | beta (rad/m) |
|---|---|---|---|---|---|
| 5 | 3.6424 | `0.66723013` | `0.33076900` | 71.989 | `145.19769452` |
| 7 | 5.0993 | `0.73533928` | `0.32066194` | -41.176 | `201.83506578` |
| 8 | 5.8278 | `0.76441849` | `0.32556487` | -100.499 | `231.55331673` |
| 10 | 7.2847 | `0.73190086` | `0.31693399` | 138.326 | `291.65825589` |
| 12 | 8.7417 | `0.80980519` | `0.31072637` | 22.147 | `349.04334925` |

The problem for M7: the measured \|S11\| at the S21 cut plane, k = 8, is `0.32556487`. The
analytic anchor for a 50 ohm load on the of-record line is `A = 50/(2*Z0+50)` with
`Z0 = 48.02374054929774` (`evidence/quasistatic_z0_ladder_w3.2mm.json:91`), i.e.
`0.3423544153167928`. That is a residual of -4.905 %, by our arithmetic.

The record contains two further \|S11\| estimates that do not reduce to that one: the one-wave
station fit `0.32588679434738205` (`evidence/termination/build_A_50ohm_multifreq_summary.json:104`),
and an openEMS referee extraction of `0.3271645531273824` (`evidence/referee/s11_extraction.json`),
which rests on a path that has never been exercised end to end and therefore carries no authority
here (see `completeness_claim.md`). The residual is also beta-dependent: the record's own
discipline note bounds it at -3.10 % (`beta_KJ`) to approximately -5.25 % (`beta_modal`,
extrapolated; exact `-5.2485`) (`evidence/e11_h5_beta_discipline_2026-11-09.json:71`-`:73`). Our
arithmetic on the retracted twin run's fitted `zc = 47.53662` (`build_A_50ohm_twin_p51.json:312`)
puts the other end near -5.5 %, and we cite it only to bound what the record contains, not as
evidence. **We are not adjudicating which of these is the number of record; we are stating that
none of them is zero and that the gap is not explained.**

There is a second, separate problem on \|S21\| itself: a station-span fallback reads
`s21_abs = 1.0217366952197364` where the cut plane gives 0.76 (`artifacts/reference_sim_run.json:21`
and `:40` for the value; the DR-43 narrative is at `:160` and `:434`). Neither is resolved. A notch
measurement is a shape measurement, so it may be more robust than an absolute passivity number --
but **we cannot currently state an error bar, and "none of the above is resolved" is the honest
position.**

---

## 5. R5 -- the sweep grid, with costs

| option | grid | points | nsteps | wall time | note |
|---|---|---|---|---|---|
| A | existing bins k = 5,7,8,10,12 | 5 | 2400 | measured 43.7-70.46 s each | 3.64-8.74 GHz; k = 6 (4.37 GHz) simply was not run |
| B | bins k = 6..11 | 6 | 2400 | ~6 min (est. from A) | 4.37-8.01 GHz, centred on f_ref; k = 6, 9, 11 untested |
| C | 0.2 GHz grid, 4.0-8.0 GHz | 21 | 8741 | 55-90 min (est.) | resolves a notch; 3.6x the steps per solve, ~15x the total effort; not measured |

Option B is cheap and centred on the reference bin, but the banked set skips k = 6, 9 and 11 -- a
choice someone made, not necessarily a constraint. **One run at k = 9 would settle whether the skip
is a limit or a habit.**

The reason this matters: a single quarter-wave stub notch is typically 5-10 % wide. At
728.4733010409108 MHz bin spacing the existing grid samples that with **one point, or none**. If the
ruling is that the notch must be resolved, option C is the only one that does it, and the ruling
should say so explicitly so that the 15x cost is a decision rather than a surprise.

---

## 6. Engine constraints any ruling must live with

1. **The stub needs room in y, and the module default does not have it.** The strip is 8 cells
   centred at `j_centre = 106`; the banked runs override `n_clean` to 96, giving 96 cells = 38.4 mm
   each side. The module default is `MS_N_CLEAN = 12` (`emfit/studies.py:1222`), giving 12 cells =
   4.8 mm each side -- **less than the 17-cell stub**, so a stub run must keep the banked
   `n_clean = 96`. This is a real trap in a harmless-looking default.
2. **x placement is constrained.** Clear of the port (`ix_port = 8`) and the load (`ix_load = 50`),
   valid one-cell positions are `ix` 9..49 (9..48 for a two-cell footprint). `ix = 29` gives
   x = 11.6 mm, midway.
3. **The load is a lumped series resistance, not a port boundary condition**
   (`emfit/studies.py:3222-3242`). Any comparison against a network analyser has to model that
   difference rather than assume it away.
4. **There is no external reference solver in the tree.** `import CSXCAD` raises
   `ModuleNotFoundError`. `docker/openems/Dockerfile` is an opt-in image whose header calls it an
   experimental reference solver, and `docker/openems/build_A_referee.py` is marked AUTHORED,
   UNEXERCISED (`:19`). M7's number can therefore be defended on internal evidence only; external
   validation is a separate milestone.

---

## 7. What this proposal does not claim

- It does not claim a transverse open stub is the best M7 target; R1 is open.
- It does not predict the notch depth, width, or \|S21\|.
- It does not claim an S-parameter error bar; R3 is open.
- It does not claim a one-cell-thick PEC sheet with an open end behaves like a fabricated stub. It is
  the same abstraction the existing line already uses, which is an argument for consistency, not for
  accuracy.
- It does not claim any comparison against openEMS, HFSS, CST or hardware. None is in the loop.
- Every wall time except the measured 43.7-70.46 s per point in section 5 is arithmetic.

---

## 8. Consolidated questions for the ruling

1. **R1** -- Accept a transverse quarter-wave open stub (17 cells = 6.8 mm, +y edge, `ix = 29`) as
   the M7 structure? The alternative worth weighing is a notch cut *into* the trace (a width
   modulation), which is the same mask edit but keeps the radiating aperture smaller and is closer
   to what already exists as the series-R cut.
2. **R2** -- Which beta fixes the length? And, given 3.1, do you accept that the 0.4 mm grid forces
   17 cells, so the real question is about *prediction* rather than about the built geometry?
3. **R2b** -- Is the acceptance test a single predicted frequency, or a pre-declared interval that
   admits the estimator spread (`5.7669710676838` to `5.888214924305843` GHz)? We recommend the
   interval, declared before the run, because a single number is honest only if R2 picks one
   estimator and we then never mention the other four.
4. **R3** -- What \|S21\| error bar may be claimed, given the unexplained -4.90 % \|S11\| residual and
   the DR-43 \|S21\| plane discrepancy?
5. **R4** -- Is a lossless substrate acceptable for a notch measurement, or is substrate loss a
   prerequisite? If the latter, M7 waits on solver work.
6. **R5** -- Must the notch be *resolved* (option C, 0.2 GHz, ~15x cost) or merely *detected*
   (option B, 6 points, ~6 min)?
