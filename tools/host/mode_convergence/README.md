# mode_convergence — two-axis box-mode convergence for `emfit.mode2d.solve_modes_mixed`

One driver, one process, one case at a time. It answers a single question:

> how large must the computational box be before the fundamental mode's
> `beta` stops moving, and does the answer depend on how the box is closed?

Nothing under `emfit/` is edited. The only run-time change to the library is one
module-level constant assigned from the driver (see *The monkeypatch* below).

```
tools/host/mode_convergence/
├── run_mode_convergence.py   the driver
├── README.md                 this file
└── out/                      created by the driver
    ├── cases/<key>.json      one atomic record per case (resume source of truth)
    ├── table.csv             flat record of every case on disk
    └── table.md              the same + per-axis convergence blocks
```

## Quick start

```bash
export PYTHONPATH=/workspace:/workspace/build/cpp   # repo root + compiled emfit_core
cd /workspace

python3 -u tools/host/mode_convergence/run_mode_convergence.py --dry-run
python3 -u tools/host/mode_convergence/run_mode_convergence.py --only "open__W12.8mm_H4.0mm_dx0.4mm"
python3 -u tools/host/mode_convergence/run_mode_convergence.py                 # the whole grid
```

`-u` matters: the progress lines are written unbuffered and flushed per case, so
a redirected log (`… > run.log`) is live, not a 1-hour silence followed by a dump.

## The grid

The **physics is held fixed** while the box grows: substrate 1.6 mm, strip
3.2 mm centred in x, `eps_r = 4.4`, `f = 6 GHz` (`emfit/studies.py:1178-1184`:
`MS_H`, `MS_W`, `MS_EPS_R`, `MS_F_TARGET`). The box is `W × H` mm with the
substrate on the bottom wall, so the vertical air clearance is `H − 1.6 mm`.

| axis | varies | held | purpose |
|---|---|---|---|
| A | `W ∈ {6.4, 9.6, 12.8, 16.0, 19.2}` mm | `H = 4.0`, `dx = 0.4` | lateral clearance |
| B | `H ∈ {4.0, 5.6, 7.2, 8.8}` mm | `W = 12.8`, `dx = 0.4` | vertical clearance |
| C | `dx ∈ {0.4, 0.2}` mm | `H = 4.0`, `W ≤ 12.8` | mesh refinement |
| ×  | closure `{open, pec_box}` | — | every case, both closures |

`open` = ground + strip only (`(ground, strip)`); `pec_box` = ground + strip +
both side walls + top (`(ground, strip, ymin, ymax, top)`). Case keys:
`<closure>__W<w>mm_H<h>mm_dx<dx>mm`, always one decimal (`H4.0mm`, never `H4mm`).
22 cases in total, ~58 min of predicted wall time on the reference machine.

## Boundaries are PREDICATES, not masks

This is the one API detail that silently ruins a boundary study, so it is spelled
out here and in the source:

* `boundaries` is a **sequence of predicates** — each a callable
  `p -> bool mask` over the `(nn, 2)` node array, one per *conductor surface*.
* `emfit/mode2d.py:588` `pec_edge_mask` calls each predicate and marks an edge
  PEC only when **both endpoints lie on the same predicate**. A node is PEC if it
  lies on **any** predicate (`pec_node_mask`, `mode2d.py:620`) — deliberately the
  other combination rule, which is why the driver asks the library for both masks
  instead of deriving one from the other.
* `n_dof = n_free_edges + n_free_nodes`. The driver's prediction
  (`predict()`) uses `mode2d.pec_edge_mask` **and** `mode2d.pec_node_mask`, so the
  dry-run's `n_dof` is the solver's `n_dof`, not an estimate. It is exact: 1283
  (`open`) and 1180 (`pec_box`) for the 12.8 × 4.0 mm, dx = 0.4 mm box.

Passing a union-of-surfaces mask as one "boundary" instead would delete the `E_y`
DOFs the parallel-plate mode lives on and quietly report a different mode.

## What each record holds

`out/cases/<key>.json` (written `tmp` + `os.replace`, so never half a file):

| field | meaning |
|---|---|
| `status` | `ok` / `error` / `skipped_budget` |
| `beta`, `beta_sq` | propagation constant in rad/m (and its square) of the chosen mode |
| `eps_eff` | effective permittivity reported by the solver |
| `residual` | relative residual of the chosen candidate |
| `curl_abs` | `abs(curl_ratio[0])` — the mode-eligibility metric |
| `n_dof`, `n_pec` | **as reported by the solver itself** |
| `n_edges`, `n_nodes`, `ny`, `nz`, `hs_m`, `ws_m`, `y0_m` | the mesh that produced them |
| `sub_in`, `sub_out`, `air_in`, `air_out` | energy fraction per region (substrate/air × under/outside the strip) |
| `eps_weighted`, `gap_rel` | `eps_r·(sub_in+sub_out) + 1·(air_in+air_out)` and `eps_eff/eps_weighted − 1`, i.e. how far the modal `eps_eff` sits below the energy-weighted value because part of the energy is in air |
| `wall_s` | solve wall time |
| `predicted_*` | what the dry run predicted for this case (n_dof / GB / s) |
| `rss_mb_highwater` | `ru_maxrss` at that point — a **high-water mark**, monotone, so it over-states every case after the largest |
| `mode2d_dense_max` | the monkeypatched constant in force |
| `spec`, `spec_hash`, `timestamp` | resume identity |

`table.csv` and `table.md` are **rewritten after every case**, so the tables are
always a complete picture of what is on disk — kill the run at any moment and
read what it has.

## Resume rules

The run is resumable at case granularity, so an interruption costs at most the
case in flight:

* `status=ok` **and** matching `spec_hash` → skipped (no re-solve). Changing any
  spec field changes the hash and the case is redone.
* `status=error` → skipped, unless `--retry-errors` (a deterministic failure must
  not spin).
* `status=skipped_budget` → re-tested against the **current** `--max-gb`, so
  raising the budget resumes those cases rather than re-planning them.

Second invocation of an already-completed case therefore prints
`resume : 1 case(s) already settled, 0 to run / nothing to do`.

## Resources: why `--dry-run` exists

The dense path is forced for every case (see below), so cost is the dense
generalised eigenproblem:

```
wall ≈ 28.90 s · (n_dof / 1603)^3          (anchor: 28.90 s at n_dof = 1603)
RAM  ≈ n_dof^2 · 16 bytes · 6 matrices     (six dense complex128 work matrices)
```

`--dry-run` builds every mesh and both PEC masks — **no assembly, no eigensolve,
no writes** — and prints n_dof, predicted peak RAM and predicted wall time for the
whole grid, flagging anything over `--max-gb`. A real case whose *prediction*
exceeds the budget is recorded as `skipped_budget` and the run continues; nothing
is silently dropped. On the reference machine the grid peaks at 2.35 GB
(`pec_box__W12.8mm_H4.0mm_dx0.2mm`) against the default 12 GB.

Other flags: `--only SUBSTR` (repeatable), `--max-cases N`, `--out DIR`,
`--max-gb GB`, `--retry-errors`, `--stage2-second-width` (adds the 4 stage-2
records; default OFF). `--jobs` exists but only `1` is accepted: LAPACK
already threads the dense eigensolve, and the RAM model assumes one case at a
time. Exit status: `0` finished, `1` at least one case errored, `2` bad CLI.

## The monkeypatch

```python
from emfit import mode2d
mode2d._MIXED_DENSE_MAX = 10 ** 9
```

`mode2d` reads that constant **inside** the call path
(`emfit/mode2d.py:2162`: `use_dense = (n_e <= _MIXED_DENSE_MAX) if dense is None
else bool(dense)`), i.e. by module-global lookup at call time, so assigning it from
the driver takes effect without editing the library. Without it any case above
`n_e = 3000` would silently switch to the sparse path and stop being comparable
with the small ones — a convergence study that changes algorithm halfway through is
worthless. The value in force is stamped into every record as `mode2d_dense_max`.

## Truncated errors

Solver failures are stored with a **truncated** message. The residual-tolerance
`ValueError` in `mode2d` embeds the whole candidate `beta^2` and residual arrays in
its text (~970 floats); printed verbatim it buries the run log, so it is
whitespace-collapsed and cut at 300 chars with a `...[truncated]` marker.

## Reading the output

`table.md` ends with one block per closure per axis: successive relative changes in
`beta` and `eps_eff`, and — where the points are equally spaced (W: 3.2 mm,
H: 1.6 mm, dx: a factor 2) — an Aitken extrapolation of the limit. With fewer than
three points no limit and no order are claimed; a two-point refinement only reports
the difference. The verdict is about **`beta`**, the quantity the study exists for;
`eps_eff` is reported alongside but a box-mode `eps_eff` also carries the air
clearance, so it is expected to drift slowly with `H` even when `beta` has settled.

## Reference case (self-check)

`open`, W = 12.8 mm, H = 4.0 mm, dx = 0.4 mm → 32 × 10 cells, 1002 edges,
363 nodes, `n_dof = 1283`, `n_pec = 40`:

```
beta    = 241.27627003518214   rad/m
eps_eff = 3.6813608469104815
residual = 2.04e-18, wall ≈ 14.2 s, peak RSS 136 MB
```

Both numbers reproduce the banked reference for this box, which is what makes the
larger boxes in the grid trustworthy by construction.

## ERRATA 2026-12-13

**SUPERSEDED.** The claim made above, that the **mesh** is the dominant error
term, is retracted. The hierarchy measured directly is: **finite box first,
mesh third**. The measurements reported above stand; what is withdrawn is their
interpretation as a mesh-limited result. This section is append-only — no
earlier text has been edited or removed.

Evidence: `tools/host/mode_convergence/calibrate_exact.py` (12 solves, 116.2 s)
written to `artifacts/exact_calibration.json`.

### (a) The mesh is not the dominant error

- Uniform-fill exact TEM (`beta = k0*sqrt(eps)`, `eps_eff = eps`) is reproduced
to **1e-10 .. 1e-11** over 10 cases: eps in {1.0, 2.0, 4.4}, both closures,
dx 0.4 and 0.2. This needs `guard=False`; the library guard rejects the
configuration because `eps_eff == eps_max` (no dielectric interface), which is a
guard-eligibility artefact, not a numerical failure.
- TE10 curl case (eps = 25, `pec_box`, `beta^2 = k0^2*eps - (pi/W)^2`):

| dx | computed beta [rad/m] | exact beta [rad/m] | rel. error |
|---|---|---|---|
| 0.4 mm | 393.232765 | 392.904356 | +0.0836 % |
| 0.2 mm | 392.986454 | 392.904356 | +0.0209 % |

The error ratio is exactly **4.00** — clean second order — and the bias is
**positive** (a slightly stiff discrete model, not a lossy one).

Total discretisation bias: **+0.084 % / +0.021 %**, versus the real
microstrip's own dx correction of **-0.37 .. -0.55 %**, which is already inside
the reported figure. Order of magnitude smaller, and of the opposite sign.

### (b) Measured error hierarchy

1. **Finite box — dominant.** `open`, per window doubling toward W = 19.2 mm:
   **-5.97 / -2.91 / -1.09 / -0.36 %** (shrinking, still moving). `pec_box` is
   still **+2.21 %** at the largest box.
2. **Closure / boundary model — next.**
3. **Mesh — third** (see (a)).
4. **Not an indicator: the `eps_eff` vs energy-weighted-permittivity gap.**
   It is mesh-invariant — halving dx moves it by **<= 0.304 percentage points**,
   about **1.2 %** of the gap — so it cannot serve as a convergence diagnostic.
   It converges to a non-zero **-25.5 / -21.4 / -12.7 / -6.0 %**: a
   model/physics difference between the two closures, not a discretisation
   residual.

### (c) Converged value

`beta_infinity = 238 +/- 2 rad/m`, the closures agreeing to **0.67 %**
(237.48 `open` vs 239.15 `pec_box`), after demoting the window-unstable fit
families.

## ERRATA 2026-12-13 (second entry - the mesh order)

Append-only entry. It supersedes section **(a)** and the error hierarchy in
section **(b)** of the previous ERRATA entry, and restates the converged value of
section **(c)**. No earlier text has been edited or removed.

Basis: the 20-case extension of the 2026-12-13 host run (3796.2 s, 42 ok /
0 errors) — the large boxes, a **third mesh spacing at dx = 0.1333 mm** at
W6.4/H4.0, and 12 uniform-fill calibration records. The 12 calibration records
reproduce `beta = k0*sqrt(eps)` to a maximum relative deviation of **4.15e-11**
over all three spacings and both closures, so the solver's operator chain adds
no detectable error; everything below is physics of the strip, not of the code.

### (a) The first entry's "+0.084 %" is superseded here

The first entry concluded that total discretisation bias is **+0.084 %**
(dx 0.4 mm) and that mesh is *third* in importance. That stands for **smooth
modes** and is now **SUPERSEDED for this geometry**. Reason: the +0.084 % came
from a **curl-carrying TE10 anchor**, which converges at second order (error
ratio exactly 4.00, dx 0.4 -> 0.2). The microstrip itself does not.

With the third spacing measured at W6.4/H4.0 the consecutive differences are

- dx 0.4 -> 0.2: **0.940869 rad/m**
- dx 0.2 -> 0.1333: **0.309692 rad/m**
- ratio **3.0381** -> observed order **p = 1.02** (`open`)
- `pec_box`: ratio **2.8602** -> **p = 0.92**

Second order would require a ratio of **5.40**. So the strip's beta converges at
**FIRST order in dx**, consistent with the strip-edge field singularity — an
effect a smooth-mode anchor cannot see.

Honest caveat: dx = 0.1333 mm is not an exact divisor of 6.4 mm, the realised
geometry is **0.025 % small**, and correcting for that similarity moves the
fitted order to **~0.66**. So p is uncertain within **0.7 - 1.0**, but it is
unambiguously below 2.

### (b) The mesh correction had never been applied

Because the convergence is first order, the full correction at dx = 0.4 is about
**twice** the measured (0.4 -> 0.2) difference:

- **1.882 rad/m (0.743 %)** at W6.4/H4.0.
- From an `a + b/W` fit to the measured (0.4 -> 0.2) changes at W6.4/9.6/12.8:
  **0.485 %** (`open`) and **0.451 %** (`pec_box`) at W19.2, i.e. **1.15** and
  **1.06 rad/m**.

This is the **largest single systematic in the campaign**, and it had never been
applied. Caveat recorded: there is **no dx refinement at any H > 4.0 mm**, so
its independence of the vertical box size is **assumed, not measured**.

### (c) Separability of the two box axes is refuted

At W19.2/H8.8 the additive prediction built from single-axis corrections gives
**238.838457** (`open`) and **237.456714** (`pec_box`); measured **237.659440**
and **236.096132** — deficits of **-1.179** and **-1.361 rad/m**. The two axes
are **not** separable, and they fail in opposite directions per closure:

- `open`: both corrections **GROW** when the other axis grows — the W-correction
  goes from **-1.073** at H4.0 to **-2.252** at H8.8; the H-correction from
  **-1.365** at W12.8 to **-2.544** at W19.2.
- `pec_box`: both **SHRINK** — **+3.575 -> +2.214** and **+5.960 -> +4.599**.

All single-axis extrapolations are therefore **biased high**.

### (d) The closure gap is now a measurement

At **equal box**, not extrapolated: **16.10 %** (W6.4/H4.0), **8.93 %**,
**5.86 %**, **4.46 %**, **3.76 %**, **3.19 %** (W25.6/H4.0), and **0.662 %**
(**1.563 rad/m**) at W19.2/H8.8. It is still shrinking with box size.
*Errata 7 (a): those figures are still correct for that box; what is stale is
the framing that presents it as the campaign's best - W25.6/H8.8 gives
**0.6093417949891489** rad/m (**0.2575 %**) and W25.6/H16.0 gives
**0.3059946309766701** rad/m (**0.12920384262055526 %**).*

### (e) The pec_box W25.6/H4.0 record is sound

That record (**232.697461**) breaks the monotone exponential W series and was
investigated. The **record** is sound: residual **3.07e-18**, `chosen = 0` as in
every case, `eps_eff`, the energy gap and the air fraction all interpolate
smoothly, geometry exact. The **exponential prediction** was at fault — the
increments decay faster than geometric (successive ratios
**0.6008 / 0.6101 / 0.5903 / 0.453**). Excluding the record moves the W-limit by
**0.11 rad/m**, so it is **kept**.

### (f) Corrected converged value

`beta_infinity = 236.4072 rad/m` — median of six independent estimator
routes, which span **[236.2135, 236.7859]**. With the mesh-extrapolation
systematic (**0.3 rad/m**) the honest band is about **236.4 +/- 1.0 rad/m**.
This **SUPERSEDES 238 +/- 2** of the previous entry as the central value;
238 +/- 2 is retained in this history as what the pipeline gave *before* the
mesh correction was measured.

Against the reference values:

- dispersive **KJ = 235.582678** now sits **0.35 % BELOW** the centre and
  **INSIDE** the band;
- quasi-static **HJ = 229.953246** is **excluded** at **-2.7 %**;
- the previously best candidate **237.66** is now **0.53 % ABOVE** the centre,
  at or just above the upper edge of the band.

## ERRATA 2026-12-14 (third entry - the interaction term)

Append-only entry. It supersedes section **(f)** of the second ERRATA entry
(its **236.4072 rad/m** central value and its **+/- 1.0** band) and the
**0.11 rad/m** claim and the two B5 asymptote numbers of section **(e)**. It
records defects found while re-reading the analysis code. It **withdraws** the
**+/- 1.0** band outright instead of narrowing it. No earlier text has been
edited or removed.

Basis: `artifacts/mode_convergence_result_v2.json` (md5
**7e1230ab30be2bdc789ca63f4055cceb**), assembled from **30** grid records,
against `out/cases` which now holds **38** results.

### (a) The central value is 236.50700512682 rad/m

The reported central value is **236.50700512682 rad/m**. The **8** additional
records are the H = 8.8 mm set (**4**), the dx = 0.16 mm pair (**2**) and the
W12.8/H8.8 dx = 0.2 mm pair (**2**). Only route **B** moves, by **+0.171**
(open) and **+0.903 rad/m** (pec_box); routes A and C are bit-identical.

The median is the mean of the two middle routes, both of them open:
`mean(open A` **236.501946912**`, open C` **236.512063342**`)` =
**236.50700512682**. The old value **236.40716496350944** must not be quoted
again.

### (b) The band is withdrawn, not narrowed

`236.4 +/- 1.0` is **withdrawn**, together with every verdict derived from it:
dispersive **KJ = 235.582678** "inside the band", quasi-static
**HJ = 229.953246** "excluded", and **237.66** "above the centre". KJ and HJ
keep only their central-value and floor reference roles.

### (c) Section (e)'s 0.11 rad/m does not reproduce

The **0.11 rad/m** shift claimed in section **(e)** of the second entry does not
reproduce. Measured on route A it is **-0.050** (open) and **+0.229**
(pec_box); on the raw geometric tail it is **+0.215**. The conclusion of that
section survives - the record is kept because it is sound - but the reason
given was wrong: it was a geometric-decay mismatch, not a limit shift.

### (d) Two B5 asymptote numbers are artefacts

`B5.asymptote_from_all_points = 244.098` and
`B5.asymptote_shift_from_excluding = -10.688` are artefacts of `tail_fit`
mixing the 6.4 mm and 3.2 mm increments. They are not quotable.

### (e) The open W-limit is a floor, not an extrapolation

On the open W-series, route A (`b6_beta_infinity`, `route_a_per_axis`) gives
`tail_ratio_W = NaN`, and `geom_tail` returns the largest measured box
verbatim: **239.043369456**. There is no W extrapolation at all. The other
internals: open H-limit **238.586173** (ratio **0.108060**); pec_box W-limit
ratio **0.439207**; pec_box H-limit **233.306238** (ratio **0.094175**); route
C exponent k = **2.099083** open and **0.619418** pec_box, with residual W tail
**+0.010102** open and **+0.931981** pec_box.

### (f) The interaction term - the correction, not a refinement

The interaction term is the mixed difference
`b(W2,H2) - b(W1,H2) - b(W2,H1) + b(W1,H1)` at dx = 0.4 mm:

- open [6.4, 12.8]: **-1.353151**
- open [12.8, 19.2]: **-1.179017**
- open [6.4, 19.2]: **-2.532168** (the exact telescope of the two above)
- pec_box [6.4, 12.8]: **+1.779431**
- pec_box [12.8, 19.2]: **-1.360582**

For open the term is consistently negative, i.e. accreting, so the W-limit is a
floor and section **(c)** of the second entry survives **for open**; accretion
past W = 19.2 is unmeasured. For pec_box the term changes sign. The term is
dx-converged to **0.4 %** (open, dx 0.2) and **3.1 %** (pec_box). Single-box
deficits must never be compared across the anchor. An additive-only estimate
without the corner term gives **237.680965** (open) and **238.146450**
(pec_box): the corner term is worth **1.18** and **1.36 rad/m**, which is the
correction, not a refinement.

### (g) Leave-one-out: 1.2 - 1.8 rad/m without a measured corner

Route B leave-one-out. Open, n = **11**: RMS **4.284104**, max **13.809591** at
(6.4, 8.8); the (19.2, 8.8) record is the witness at **+1.067547**, and with
(6.4, 8.8) excluded every other error is <= **1.07**. pec_box, n = **13**: RMS
**1.758354**, max **5.250092** at (6.4, 8.8); witness **+1.806839**, and with
(6.4, 8.8) excluded every other error is <= **1.81**. Off-axis, route A: open
(6.4, 8.8) **-2.519919** and open (19.2, 8.8) **+1.174191**; pec_box
**+0.400579** and **+1.360283**. Route C has RMS <= **0.141906**, but it is
anchored *at* (19.2, 8.8), so it is not independent evidence. Conclusion: any
`beta_infinity` obtained without a measured two-axis corner is uncertain at the
**1.2 - 1.8 rad/m** level.

### (h) The cost model is wrong in both directions

`Resources` gives **28.90 s * (n_dof/1603)^3** for wall time and
**n_dof^2 * 16 * 6** for RAM. Over the **50** ok records the wall/predicted
ratio spans **0.35 - 1.13** and rises with n_dof: **0.426** at 643, **0.665**
at 5448/5687, **0.801/0.833** at 8570/8869, **1.130/1.123** at 11016/11319.
Log-log, wall scales as **n_dof^3.17** against the model's **3.00**, so the
ratio grows as **n_dof^0.17**. The empirical fit is
wall = **1.022388e-09 * n_dof^3.179032** with **R^2 = 0.902461** (median ratio
**0.556**, geometric mean **0.580**). RAM is over-predicted by **2.98x**: the
largest `rss_mb_highwater` is **3928.3 MB = 3.836 GB** against **11.45 GB**
predicted. Two `skipped_budget` cases were refused on model error - about
**4 GB** was needed, not **14.5 GB** and **13.7 GB**. `rss_mb_highwater` is a
monotone `RUSAGE_SELF` high-water mark and is never summed.

### (i) Mesh order at H = 8.8 mm is first order for both closures

The spacings **0.4/0.2/0.16** divide **6.4** and **8.8** exactly, so
s = **1.0000000** and the `*_geocorr` variants are numerically identical to
their uncorrected counterparts - they must not both be reported. The grid is
**2.5 : 1.25 : 1**, so second order would need an observed ratio of
**8.3333**; the **5.4** figure belongs to H = 4.0. The measured ratio is
**5.0540437835** (open), giving p = **1.0217582541**, and **5.6681280717**
(pec_box), giving p = **1.2517986007**. The pec_box order therefore moved from
**0.9169** at H = 4.0 to **1.2518** at H = 8.8 while open did not, and pec_box
dx 0.4 -> 0.2 at W12.8 is **0.493997**, five times its W6.4 value **0.099593**.

### (j) Stale lines in this README

- "**22 cases in total, ~58 min of predicted wall time**": the driver now
  selects **58** cases (**52** settled, **6** to run).
- The grid table's axis lists are incomplete: axis A reaches W = **25.6** at
  H = 4.0, and there is an extra W-series on H = 8.8 at dx = 0.4 mm with
  W = **6.4, 9.6, 12.8, 16.0, 19.2, 25.6**.
- "**peaks at 2.35 GB**" refers to the original grid.

### (k) What stands

- The **12** calibration records reproduce `beta = k0*sqrt(eps)` to
  <= **1e-3 %** at all three spacings and both closures, with
  k0(6 GHz) = **125.750701317 rad/m** and eps ceiling **263.776896**.
- The open strip is first order in dx.
- The closure gap is **0.662 %** (**1.563 rad/m**) at W19.2/H8.8, down from
  **16.10 %** at W6.4/H4.0.
  *Errata 7 (a): correct for that box, but no longer the campaign's best -
  W25.6/H8.8 gives **0.6093417949891489** rad/m (**0.2575 %**) and W25.6/H16.0
  gives **0.3059946309766701** rad/m (**0.12920384262055526 %**).*
- No `beta_infinity` is published until the corner term of (f)/(g) is measured
  at a larger box or admitted as the band.

## ERRATA 2026-12-14 (fourth entry - the central value, route D and the missing band)

Append-only entry. It supersedes section **(a)** of the third ERRATA entry (its
**236.50700512682 rad/m** central value) and corrects one quoted sub-rectangle
of section **(f)** of that entry. It records the route D diagnostic and states,
once, that **no credibility band is emitted**. No earlier text has been edited,
renumbered or removed.

### (a) The central value is 236.47295280432894 rad/m

Three generations of `artifacts/mode_convergence_result_v2.json` exist, and what
separates them is route **B** and the median, nothing else:

- committed / HEAD, **30** grid records: open A **236.50194691212587** / B
  **236.312383014893** / C **236.51206334151507**; pec A **236.7858674309346**
  / B **236.2246570939447** / C **236.21354015682604**; median
  **236.40716496350944**.
- pre-run working tree, **38** grid records (an uncommitted regeneration, and
  the source of **236.50700512682**): open B **236.483849**, pec B
  **237.127918**, median **236.50700512682**.
- current, **44** grid + **12** calibration records (`loaded 44 grid records +
  12 calibration records = 56 of 56`): open A **236.50194691212587** / B
  **236.44395869653204** / C **236.51206334151507**; pec A **236.7858674309346**
  / B **236.3547968489839** / C **236.21354015682604**; median
  **236.47295280432894**, range **[236.21354015682604, 236.7858674309346]**.

Routes A and C are **bit-identical** in all three generations (they are fixed
subsets); **only route B** reacts to newly banked cases (open n **10 -> 14**,
pec_box n **12 -> 16**). Any quoted A or C value therefore cannot have moved -
only B and the median can. The **236.50700512682** of section **(a)** of the
third entry must not be quoted again.

### (b) The open [12.8, 19.2] sub-rectangle is -1.17901823533026

Section **(f)** of the third entry quotes the open [12.8, 19.2] sub-rectangle as
**-1.179017**. That is a one-digit typo: the exact value is
**-1.17901823533026** (a six-decimal truncation of it reads `-1.179018`).

### (c) Route D as originally planned is an algebraic identity

Route D was planned as `b(inf, 4.0) - D(inf)`. That is identically
`b(inf, 8.8)`, the W-limit on the H = 8.8 mm line, so the planned route carries
no independent information. The corrected form is

`beta_inf = b(inf, 8.8) - dH_resid`,

with `dH_resid` transferred from the pec_box closure - **+0.25357206** raw,
**+0.25217671** mesh-corrected - which is an explicit assumption for open, where
no H record exists outside [4.0, 8.8]. Raw corrected route D per model
(geom_per_3.2mm / exp_fit_all / exp_fit_last2 / aitken_last3):

- open: **236.67777469364165** / **236.88411375665618** / **236.85939177730268**
  / **236.27999923163338**, mean **236.80709341** +/- **0.10316953**
- pec_box: **236.88936136950002** / **236.52464476304803** /
  **236.58833453435122** / **237.99321432449830**, mean **236.66744689** +/-
  **0.18235830**

Mesh-corrected (H = 4.0 mm, dx 0.4 -> 0.2 mm; open a **-0.17721907660992**, b
**-1.25338276414935**, full correction at W = 25.6 mm **-0.4523586817 %**
(**-1.06970593 rad/m**); pec_box a **-0.32352744999520**, b
**+1.88081602453338**, full correction **-0.5001161481 %**
(**-1.18263942 rad/m**)):

- open mean **235.78687781** +/- **0.06819930**
- pec_box mean **235.38815220** +/- **0.11555897**

Route D remains a **diagnostic**: it agrees with route B (open
**236.44395869653204**, pec_box **236.3547968489839**) to order **0.3**, but it
is not independent of it.

### (d) No credibility band is emitted anywhere

**No credibility band is emitted.** The uncertainty ledger's `combined` field is
**null** by design; its five terms - route spread, W-tail, deficit growth, mesh
bracket, closure gap - are kept apart and must be combined by whatever consumes
them. No band is published in this README and none is published in any
artifact.

### (e) Provenance of this entry

Run completed **2336.3 s**, records = **58**, ok = **56**, errors = **0**, plus
**2** pre-existing `skipped_budget` (RAM model error, not a real limit).
`artifacts/interaction_term.json` md5
**408d6314d17420bf6f67976f5ba741a0**;
`artifacts/mode_convergence_result_v2.json` md5
**8fc9dd380be7bfeead7fb355b45422d6**; analysis script
`tools/host/mode_convergence/analyse_interaction.py` (**stdlib only**). The
report ends with `integrity OK; 3 anchor disagreement(s)`. Those three quoted
anchors are interaction-tail values held inside the analysis script, **not** in
this README - open cumulative at W = 25.6 mm (delta **-3.773102e-10**), pec_box
cumulative at W = 25.6 mm (delta **+2.397209e-01**) and pec_box [12.8, 19.2]
(delta **+2.400000e-08**) - so the checker now flags the quoted values it
contradicts. They are recorded in full under `verification.anchor_disagreements`
in `artifacts/interaction_term.json`.


## ERRATA 2026-12-14 (fifth entry - which closure the dH_resid figures belong to)

Append-only entry. It corrects one attribution in section **(c)** of the fourth
ERRATA entry. It supersedes no measurement, withdraws no number and restates no
result. No earlier text has been edited, renumbered or removed.

Basis: `artifacts/interaction_term.json` - `route_d_task4.note.h_residual` for
the per-closure pair, `h_series_crosscheck_task2` for the raw residual.

### (a) The quoted mesh-corrected dH_resid is the open value

Section **(c)** reads "`dH_resid` transferred from the pec_box closure -
**+0.25357206** raw, **+0.25217671** mesh-corrected". The numbers are right; the
attribution of the second one is loose.

- The **raw** figure does belong to **pec_box**: the W = 12.8 mm H-sweep was
  measured in pec_box only (`h_series_crosscheck_task2.closure` = `pec_box`).
  Residual **0.2535720632277503** = H-limit central **234.13528399435594** less
  `b_at_reference_h` **233.8817119311282**; model spread
  **[0.2525273258808056, 0.2554316120104261]**.
- The **mesh-corrected** figure is stored **per closure**, and **+0.25217671**
  is the **open** one: open **0.2521767088811089**, pec_box
  **0.2526765040174439**. The pec_box mesh-corrected residual is
  **0.2526765040174439**, not **0.25217671**.

Read the line as: raw residual measured on pec_box, carried to open as the
explicit assumption already recorded there; mesh-corrected residual stored once
per closure and applied to its own closure.

### (b) No number and no result changes

**No number and no analysis result changes.** No route D value, no median and no
central value moves; the H-sweep measurement itself was pec_box only and stays
so. What changes is bookkeeping only: which closure each stored key lives under.

## ERRATA 2026-12-13 (sixth entry - the half-width claim, the deceleration and the B2 note)

Append-only entry. It records three defects in the round-5 query packet
`docs/design/te_query_round5_interaction_term_2026_12_14.md`, one false sentence
in an artifact note, and the single source string corrected for it. It
supersedes no measurement, withdraws no number and restates no result. No
earlier text has been edited, renumbered or removed.

Basis: the packet, quoted by line number; `artifacts/interaction_term.json` -
`interaction.<closure>.increments`; `artifacts/mode_convergence_result_v2.json` -
`B2_mesh_vs_W.<closure>.note` and `B4_closure_gap`.

### (a) The route separation clears one half-width, not both

Packet line 79 puts the two open central values **0.25** rad/m apart and adds
"i.e. more than either half-width". The first half of that is right; the addition
is false. The centrals are **3.306118509** and **3.055290590** rad/m, so the
separation is **0.250827919** rad/m. The **direct** half-width is
**0.2983134464709418** rad/m and the **indirect** half-width is
**0.09603875572764764** rad/m. The separation exceeds the **indirect** one by
**0.15478916327235237** rad/m and falls short of the **direct** one by
**0.04748552747094181** rad/m.

Read line 79 as: the separation exceeds the indirect half-width only, and the
direct half-width is the wider of the two. The same claim is restated as the
packet's "Expected objection" (line 156) and again in its ruling request (c)
(line 158); the correction applies to all three. No number moves - the two
half-widths and the separation stand as printed.

### (b) The five increments do not decelerate

Packet line 144 says the open term "is sign-definite, grows monotonically in
magnitude, and decelerates:" and then lists the five increments
**0.4745598899074537**, **0.8785909429540766**, **0.7327904388260151**,
**0.44622779650424604**, **0.3472126749083486**. The list refutes the words: the
first interval is **smaller** than the second, so the increments rise before they
fall. What is monotone is the **cumulative**, whose magnitude grows at every step
- **0.4745598899074537**, **1.3531508328615303**, **2.0859412716875454**,
**2.5321690681917914**, **2.87938174310014**. Line 46 carries the shorter form of
the same defect - "The open differences are sign-definite and decelerating" -
about those same five numbers.

Read line 144 as: the **cumulative** is sign-definite and grows monotonically in
magnitude; the **individual increments** are sign-definite but neither monotone
nor decelerating. Nothing is withdrawn: the tail ratio **0.3890531670465363** and
the un-sampled remainder **-0.35377007235477564** stand as printed; the geometric
tail that rests on the complete sequence is not re-derived here.

### (c) The packet's date labels are a day ahead

The packet is `te_query_round5_interaction_term_2026_12_14.md` and its header
field reads "**Date:** 2026-12-14". The campaign date is **2026-12-13**: the TE
ruling of that date answers Q14-Q18 of this packet and names the file as its
scope, so the query cannot postdate the answer it received. The labels are a day
ahead.

No file is renamed - the packet keeps the filename and the header it carries,
and the earlier ERRATA headings that read 2026-12-14 (third, fourth and fifth
entries) are left exactly as written. This entry is dated **2026-12-13**, the
date the campaign records carry. Nothing in the analysis consumes the label, so
no value and no file identity depends on it.

### (d) The B2 note denies dx refinement that B4 stores

`B2_mesh_vs_W.open.note` and `B2_mesh_vs_W.pec_box.note` end: "The correction is
assumed H-independent -- there is NO dx refinement at any H>4.0, so that is
unmeasured." The second sentence is false. `B4_closure_gap`, in the same
artifact, stores **11** rows above H = 4.0 mm, and one box carries a three-point
spacing family there - W = **6.4** mm, H = **8.8** mm, dx = **0.16 / 0.2 / 0.4**
mm - with a two-point pair at W = **12.8** mm, H = **8.8** mm, dx = **0.2 /
0.4** mm. dx refinement above H = 4.0 mm therefore exists; the B2 fit does not
use it, because that fit holds its own dx pair at H = 4.0 mm only.

The first sentence of the note stands: at H = 4.0 mm the boxes with a second
spacing are W = 6.4/9.6/12.8 mm, and 19.2 and 25.6 are extrapolations.

The emitting string is in `analyse_convergence_v2.py` (the `meta.script` of the
artifact) and only that string was changed - no grid, threshold, formula or
number was touched and nothing was re-run, so the stored artifact keeps the old
text until that script next runs. The sentence now reads: "The correction is
assumed H-independent -- this fit measures it at H = 4.0 only, though
`B4_closure_gap` does carry dx = 0.4/0.2 pairs at H = 8.8 (W = 6.4 and 12.8)."
The B2 numbers, the extrapolants at W = 19.2/25.6 mm and every value downstream
of them are unchanged.

### (e) The pec_box first interval is not larger than the other four in magnitude

Line 46 of the packet closes its `pec_box` sentence with the claim that the
single sign-changing interval is "larger than the sum of the other four".  The
raw increments are **+2.019152178542811**, **-0.2397208490838807**,
**-0.7418550261339476**, **-0.6187275512869803**, **-0.6677731597407046**; the
sum of the other four is **-2.2680765862455132**.  The clause is true only
vacuously, as a positive number compared against a negative one.  On its natural
reading - the first interval larger in **magnitude** than the four combined - it
is false, because **2.019152178542811 < 2.2680765862455132**.  The defensible
statement is: the `pec_box` series changes sign once, in the first interval, and
that interval is a clear majority of the **total variation** while being smaller
than the magnitude of the remainder.

No number in any artifact changes and the seven-point width series stands as
reported.  Nothing derives from the clause - it was narrative only - and section
**(b)** of this entry corrects the open-closure wording at the same place in the
packet.

## ERRATA 2026-12-14 (seventh entry - the box that was never selected, the B2 fit and two labels)

Append-only entry.  It records four defects in the analysis layer - a
largest-box selection that was hardcoded rather than made, a B2 note that is
factually wrong on top of a fit that consumed only part of the campaign, an
H-independence clause that is false for one closure, and a route C label that
claimed a box the route never uses - together with the new second-width script,
the artefacts it emits, and two rules that now bind later work.  It withdraws no
measurement: the stored headline (the six-estimator median, **236.35693278633033**
rad/m) is unchanged, and the only earlier text touched anywhere in this file is
the two parentheticals appended in (d) of the second entry and (k) of the third,
whose original wording is kept verbatim.  It does **not** report the second-width
campaign as a whole - that document is owed separately, once the campaign closes.

**Superseded by the eighth entry below:** the stored median is now **236.35105591932773** rad/m, not the value quoted in the paragraph above; the eighth entry records why. No wording above is altered.

Basis: `out/table.csv` and the records behind it;
`artifacts/mode_convergence_result_v2.json` - `B4_closure_gap`,
`closure_gap_at_largest_box`, `B2_mesh_vs_W.<closure>` (`fit_widths_mm`,
`fit_a_plus_b_over_W`, `residual_pct_points`, `extrapolated_widths_mm`, `note`),
`B6_beta_infinity.per_closure.<closure>.route_c_fitfree`; `analyse_convergence_v2.py`
(693 lines); `analyse_second_width.py` (945 lines) and the three artefacts it
writes under `out/`.  Every figure below is reproduced as stored, unrounded.

### (a) `closure_gap_at_largest_box` never selected the largest box

The function carrying that name returned the gap at a box hardcoded to
W = 19.2 mm, H = 8.8 mm, dx = 0.4 mm.  That is not the largest box in the
campaign: W = 25.6 mm, H = 16.0 mm exists at dx = 0.4 mm for **both** closures.
The old value was **1.5633077842972227** rad/m, i.e. **0.6621488343552734 %** of
the pec_box beta at that box - the figure quoted in (d) of the second entry and
in (k) of the third.

The selection is now made from the records at run time, in this order:

1. over the (W, H, dx) triples where **both** closures have a usable record at
   the **same** dx spacing, take the **maximum box width** W - a gap is one beta
   per closure on one mesh, so a pair that exists only on different spacings
   cannot enter;
2. ties on W are broken by the **maximum box height** H;
3. if several spacings then qualify at that (W, H), the **finest** (smallest dx)
   is taken.

Result: W = **25.6** mm, H = **16.0** mm, dx = **0.4** mm, gap
**0.3059946309766701** rad/m (**0.12920384262055526 %**).  The old headline was
therefore **5.1089386088490345x** too pessimistic.

Preferring the finest dx at the chosen box is a **choice**, not a consequence of
the definition: "the gap at the largest box" is unique only once a spacing is
fixed, and every spacing present at that box measures it.  The spacings that
qualified at the selected box are returned in `dx_alternatives_mm`, so the choice
is visible in the output rather than buried in the code.  At the box now selected
only dx = 0.4 mm exists, so there `dx_alternatives_mm` is `[0.4]` and the choice
is not exercised; it binds at any box carrying more than one spacing.

### (b) The B2 note was wrong, and the fit consumed half the campaign

`B2_mesh_vs_W.<closure>.note` said the refinement existed at W = 6.4/9.6/12.8 mm
and that "19.2 and 25.6 are extrapolations".  The second half of that is false
for W = 19.2 mm: **both** closures have a measured dx = 0.2 mm record there, at
H = 4.0.  It is true for W = 25.6 mm, which has dx = 0.4 mm only.  The fit itself
ran over W = 6.4/9.6/12.8 mm only, so three widths were fitted and a fourth,
measured, width was described as an extrapolation.

The fit now consumes every width at which the refinement actually exists, taken
from the records at run time rather than from a literal: currently
W = 6.4/9.6/12.8/**19.2** mm.  Still extrapolated, and named as such:
W = **16.0** mm - which has no dx = 0.2 mm record at H = 4.0 either - and
W = **25.6** mm, which has dx = 0.4 mm only.

Functional form unchanged: **drel = a + b/W**, drel in percentage points.

| closure | a, before -> after | b, before -> after | rms, before -> after (pp) |
|---|---|---|
| open | **-0.17721907660992386** -> **-0.18955638232076844** | **-1.253382764149339** -> **-1.1586322562900502** | **0.00320812005094655** -> **0.004789565420395547** |
| pec_box | **-0.32352744999519584** -> **-0.31687353575536387** | **+1.8808160245333772** -> **+1.8297139631714687** | **0.0013836095296971339** -> **0.002421412597866212** |

Per-width residuals (measured minus fit), after:

| closure | W6.4 | W9.6 | W12.8 | W19.2 |
|---|---|---|---|---|
| open | **-0.0009823901293444237** | **-0.0019877518963056784** | **+0.007905064309987442** | **-0.004934922284338117** |
| pec_box | **+0.0006902960915511763** | **+0.0005906774212793009** | **-0.003942539208763224** | **+0.0026615656959326495** |

**The fourth width made the fit worse in both closures.**  Adding W = 19.2 mm
raised the open rms from **0.00320812005094655** to **0.004789565420395547** pp
and the pec_box rms from **0.0013836095296971339** to **0.002421412597866212**
pp.  The **a + b/W** form is therefore **not exact over four points**, and that
is evidence bearing on how much weight any width-parametrised correction can
carry: it is a smooth interpolation over the widths it was fitted to, not a law,
and its residuals - not its extrapolations - are the error it has earned.

### (c) The H-independence clause is false for pec_box and has been removed

The same note carried an H-independence clause.  It is gone; what replaces it
says only what the fit measures - the correction is measured at **one reference
height**, H = 4.0 mm, and the B2 fit says **nothing either way** about H.

The test uses like-for-like pairs only: same closure, same width, same dx step,
two heights, so that height is the only thing that changes.  The dx 0.4 -> 0.2
step is the only one that exists at two heights (H = 4.0 and 8.8), which gives
exactly four pairs:

| closure | width | dx 0.4 -> 0.2 at H4.0 | dx 0.4 -> 0.2 at H8.8 | difference | in % |
|---|---|---|---|---|---|
| open | W6.4 | **-0.9408694341531145** | **-0.9395582662117477** | **0.0013111679413668** | **0.14 %** |
| open | W12.8 | **-0.6566803285818708** | **-0.6612664350950865** | **0.0045861065132157** | **0.70 %** |
| pec_box | W6.4 | **-0.06606506667310441** | **-0.09959309093645174** | **0.03352802426334733** | **50.75 %** |
| pec_box | W12.8 | **-0.4054038586483273** | **-0.4939965015135783** | **0.088592642865251** | **21.85 %** |

Verdict: H-independence **holds for open** at both widths, at **0.14 %** and
**0.70 %** - under 1 %.  It **fails for pec_box** at both widths, by **1.2x** and
**1.5x** the 1 % that was being claimed.  It is a **closure-dependent
assumption**, not a property of the discretisation, and it may not be carried
over to a closure that has not been tested in that direction.

The 0.4 -> 0.1333 versus 0.2 -> 0.1333 comparison used earlier in this campaign
is **not like-for-like**: it changes the dx step as well as the height, so the
two effects are confounded, and it must not be cited as evidence either way.

A second dependence points the same way.  At one and the same box (W = 6.4 mm,
H = 8.8 mm) the correction is not a single number in dx either: the 0.4 -> 0.2
step gives **-0.09959309093645174** (pec_box) and **-0.9395582662117477** (open),
while the 0.2 -> 0.16 step at that same box gives **-0.0175707199409203** and
**-0.1859022807201427** - **5.67x** and **5.05x** smaller on the fine pair.

### (d) Route C's key said `largest_box`; the box is an anchor and no number moved

The JSON key `largest_box_19.2_8.8` is now `anchor_box_19.2_8.8`, and the comment
above it in `analyse_convergence_v2.py` says why.  **No number moved**: the
anchor value is **236.4716090346247** rad/m (open) and **235.04986732769348**
rad/m (pec_box) before and after, route C's `beta_infinity` is
**236.46446076190435** and **236.2355672584618**, and the stored headline - the
six-estimator median - is unchanged at **236.35693278633033** rad/m.  The
artifact changed by **2 bytes**, one character per closure.

**Superseded by the eighth entry below:** the anchor value is now **236.43763685119953** rad/m (open) and **235.07933830272083** rad/m (pec_box), route C's `beta_infinity` is **236.41711092662902** and **236.27049558814457**, and the stored median is **236.35105591932773** rad/m. No wording above is altered.

Route C is anchored at (19.2, 8.8) **by definition**, and this file already said
so: (g) of the third entry records that route C "is anchored *at* (19.2, 8.8), so
it is not independent evidence".  The box is a definitional choice, the number
computed at it is correct, and the only thing false was the label, which claimed
a maximum the estimator never computes.

The anchor cannot simply be moved to W = 25.6/H = 16.0, because the estimator
needs two inputs that only the (12.8, 8.8) column and the H = 4.0/8.8 pair can
supply: a **measured reference-height value at W = 12.8 mm** - the only width
carrying an H-series - and the **W-tail increment measured at two heights**, which
only H = 4.0 and H = 8.8 carry as a W pair.  A largest-box variant would be a
**different estimator**, not this route re-anchored, and none is claimed here.

### (e) The second-width script and its three artefacts

`analyse_second_width.py` (**945** lines) is deterministic and derives all of its
geometry from the records: nothing about which box, width, height or spacing it
consumes is a literal.  It imports `analyse_interaction` (the record loader, the
tail models and the node sets) and deliberately does **not** import
`analyse_convergence_v2.py`, which is numpy/scipy heavy and would drag a second
dependency stack into a script whose point is to be independent of it.

Built on **2026-12-13** from **70** records: **68** ok, **2** `skipped_budget`,
**0** error.  Control assertion: the W = 12.8 mm, pec_box 6-node residue must
reproduce **0.2535720632277503** exactly.  It does, bit-identical - PASS.

What each artefact reports, one line each:

- `out/mesh_vs_width.md` - the per-closure, per-height spread of the mesh
  correction across widths, measured against two named reference scales,
  `ROUTE_SEPARATION` = **0.250827919** rad/m and `DIRECT_HALF_WIDTH` =
  **0.2983134464709418** rad/m; a spread computed on only two widths is
  explicitly marked **non-decisive**.
- `out/dh_vs_width.md` - the height residue with its bracket, plus the explicit
  statement that `analyse_convergence_v2.py` declares **no convergence
  criterion** for it (the 1e-12 in that script is an anchor-equality tolerance
  and the 1e-9 a mesh-refit tolerance; neither is a criterion on this residue).
  The bracket is the quantity reported and no pass/fail is invented for it.
- `out/closure_gap.md` - the gap per box, plus a "mesh sensitivity of the gap"
  table.

Verdicts as the artefacts produce them, not adjusted:

- The mesh correction's spread is **not supported as width-independent** at
  H = 4.0, for **either** closure: open **0.32874257282927033** rad/m
  (**1.31063x** the route separation, **1.102x** the direct half-width), pec_box
  **0.4407148197067272** rad/m (**1.75704x** / **1.47735x**).
- At H = 8.8 for open it is **marginal**, **0.2782918311166611** rad/m
  (**1.10949x** / **0.932884x**), on **two widths only**, hence **not decisive
  either way**.

Two-tone result, which is the point of the exercise: at H = 2.4 mm the records are
the uniform-fill calibration rows (`uniform_eps` **4.4**), and there beta equals
k0\*sqrt(4.4) = **263.7768964** at **every** width and for **both** closures to
about **1e-10** - the mesh correction there is identically zero.  The
discretisation is therefore not generically lossy: essentially all of the mesh
error comes from the air/substrate interface and the strip discontinuity, and a
correction calibrated anywhere else would be measuring nothing.

The gap only **partially** cancels the mesh error.  gap(dx 0.2) - gap(dx 0.4)
equals the difference of the two closures' mesh corrections (asserted to 1e-9 at
every box), and is **-0.8748043674800101** at W = 6.4/H = 4.0 (**-2.492 %**),
**-0.4808150048627624** at W = 9.6 (**-2.402 %**), **-0.25127646993354347** at
W = 12.8 (**-1.882 %**) and **-0.10534697494401257** at W = 19.2 (**-1.21 %**),
all at H = 4.0.  At the largest box (W = 25.6, H = 16.0) only dx = 0.4 mm exists,
so the gap's mesh sensitivity there is **unmeasured**; it must not be inferred by
scaling the H = 4.0 numbers, because that spread is neither width-independent
above nor H-independent for pec_box in (c).

### (f) Two standing rules

1. An artefact regenerated in the middle of a campaign must record the record
   count it was actually built from, in the artefact itself.  It may not be
   silently re-dated or re-labelled afterwards.  This campaign has already had to
   reconstruct provenance from file mtimes.
2. Any figure describing which box, which width, which height or which spacing an
   analysis consumes must be derived from the records at run time, never asserted
   as a literal.  (a) and (b) above are the same failure twice over - one
   selecting a box it did not compute, one refusing to consume rows that existed.

The audit of `tools/host/mode_convergence/` accompanying this entry classifies
every remaining hardcoded geometry literal in the analysis layer.  The count of
class-(ii) leftover selection bugs is now **zero**; what remains is either a fixed
physics constant (k0, the 3.2 mm strip width, the grid step, the calibration eps)
or a **named** definitional choice (the 4.0 mm reference height, the 19.2/8.8
anchor box, the 12.8 mm H-series width), each stated in the code and in this
entry.

### (g) A finding for the theory reviewer, carried forward

Not a correction, and nothing is decided.  For **open**, route A and route C share
the same anchor and three of their terms are identical, so the two differ by only
**-0.0038561918364905523** rad/m.  The docstring's "three independent routes" is
therefore, for open, effectively **two**.  For pec_box the same difference is
**+0.574220177564797** rad/m, because the H-scaling factor on the W tail there is
**0.619**.  Route C's own `beta_infinity` sits only **0.00715** rad/m below its
anchor value, i.e. it is very nearly "the mesh-corrected value at one box".

No stored number changes and nothing was re-run for this paragraph.  It is
recorded so the theory reviewer can adjudicate whether the route set may still be
described as independent; it is not adjudicated here.

### (h) The two pointer edits made by this entry

The gap **0.662 %** (**1.563 rad/m**) at W = 19.2/H = 8.8 is still numerically
correct for that box and those figures have not been altered.  What went stale is
the framing that presented that box as the campaign's best: W = 25.6/H = 8.8
gives **0.6093417949891489** rad/m (**0.2575 %**) and W = 25.6/H = 16.0 gives
**0.3059946309766701** rad/m (**0.12920384262055526 %**), which is the box (a)
now reports.  Both places in this file that quote the W = 19.2/H = 8.8 figure -
(d) of the second entry and (k) of the third - have therefore had a parenthetical
appended after the original sentence, which is left verbatim.

Three further lines in the sixth entry are superseded by this one and are left
**unedited on purpose**.  This file is append-only: the sixth entry is the record
of what was believed on 2026-12-13, and rewriting it now would destroy the audit
trail of the error it documents.  All three sit in **(d)** of that entry, `The B2
note denies dx refinement that B4 stores`, and each is named below by content as
well as by number - the numbers are those this entry leaves in the file.

- line **672**: `assumed H-independent -- there is NO dx refinement at any
  H>4.0` - the tail of the note quoted there.  Its `assumed H-independent`
  prefix is what **(c)** above supersedes: for pec_box that assumption fails by
  **21.85 %** and **50.75 %** at the two widths tested.  The dx sentence beside
  it was already corrected inside that same sub-section.
- line **681**: `spacing are W = 6.4/9.6/12.8 mm, and 19.2 and 25.6 are
  extrapolations.` is the sentence that entry then says still stands.  It does
  not stand for W = 19.2 mm, which carries a measured dx = 0.2 mm record at
  H = 4.0, and **(b)** above supersedes it.
- line **687**: `assumed H-independent -- this fit measures it at H = 4.0 only`
  is the sixth entry's own replacement sentence, and it keeps exactly the prefix
  **(c)** above removes: a fit that measures one height says nothing about H
  either way.

## ERRATA 2026-12-14 (eighth entry - the width form is not `a + b/W`, a tail that is not converged, and one quoted anchor that is wrong)

Append-only entry.  It records what the second-width record set - 72 files on
disk, 70 used - changed in the analysis layer: a five-width `a + b/W` fit whose
own out-of-sample test fails, two extrapolation weights that moved by a factor of
6.5 when one width joined the fit, a sign flip in one route difference, an anchor
value that is no longer fixed, and one quoted `pec_box` cumulative anchor that
disagrees with its own measurement.  It withdraws no measurement and explains no
physics.  It corrects exactly one statement made by the seventh entry - that the
stored headline is unchanged - which was true of the seventh entry's own
relabelling and is not true of the stored artefact now.  No wording above is
altered: two single-line forward pointers are inserted, each after the paragraph
carrying a superseded figure, and the original lines are left verbatim.

Basis: `artifacts/mode_convergence_result_v2.json` on disk (sha256
`77a08b28f0973fed56adef64889efe274ae08c854c12679c13d8d968254ad94f`);
`artifacts/interaction_term.json` (sha256
`11e6eb65234054ac2dfe7c001ea381a1b54f8b1c6b14211cd48322afafbd68be`);
`analyse_convergence_v2.py`; `oos_width_form.py` (new, post-hoc, added
2026-12-14, not part of the frozen pipeline); and the durable record
`docs/design/analysis_mode_convergence_second_width_2026_12_13.md`, whose
sections 11, 13 and 14 carry the working.  Every figure below is reproduced as
stored, unrounded.  No solver was run for this entry.

### (a) The median moved, and two places above still say it did not

`B6_beta_infinity.median` is **236.35105591932773** rad/m; the seventh entry's
headline was **236.35693278633033**.  The move is **-0.005876867002598374** rad/m
(**-0.0024864373273582527 %**), the smallest move in the whole artefact diff and
the reason no external comparison changes.  `range` is now
**235.95453083624963 .. 236.84795322068166**.  The six estimates are, `open`:
route A **236.42001930905695**, route B **235.95453083624963**, route C
**236.41711092662902**; `pec_box`: route A **236.84795322068166**, route B
**236.28500091202645**, route C **236.27049558814457**.  The prior claim
238.0 +- 2.0 is **1.6489440806722655** rad/m away, i.e. inside the band, and
`prior_claim.survives` is false: the flag is stricter than the band.

The two places above that quote the old value are lines 719 and 844, and both now
carry a forward pointer.  A grep of this file finds **236.35693278633033**
nowhere else, and no file under `docs/` and no `.py` or `.json` needs editing for
it: `docs/design/analysis_mode_convergence_second_width_2026_12_13.md` lines 259
and 369 pair the old value against the new one in a table, which is not a stale
quote.

### (b) The `a + b/W` width form fails its own out-of-sample test

The seventh entry quoted a fit over four widths.  W = 25.6 mm has now joined
`fit_widths_mm` by itself - the list is derived from the records at run time, not
written in the code - so `extrapolated_widths_mm` is **[16.0]** alone and the
previous generation's prediction at 25.6 mm became this generation's
measurement.  Scoring it goes as follows.

Measured ladder at H = 4.0 mm, dx 0.4 -> 0.2, in percent of beta:
`open` -0.37157506249543315 / -0.3122349942472877 / -0.27216946303344114 /
-0.25483673462021333 / -0.2534857973611496 at W = 6.4 / 9.6 / 12.8 / 19.2 / 25.6,
with successive increments +0.05934006824814545 / +0.04006553121384656 /
+0.01733272841322781 / **+0.00135093725906373**; `pec_box`
-0.03029043291827073 / -0.12568765383705657 / -0.1778696715913561 /
-0.21891436781091722 / -0.22909650825350758, with increments
-0.09539722091878584 / -0.05218201775429953 / -0.04104469621956112 /
**-0.01018214044259036**.  The `open` series has sat at essentially its final
value by the last step.

The form's own increment across that last step is
`predicted_pct_04_to_02["25.6"] - predicted_pct_04_to_02["19.2"]` in the stored
artefact: **+0.0137736** percentage points (`open`, i.e.
-0.24327545379057483 - -0.2570490528352776) and **-0.0226780** (`pec_box`, i.e.
-0.23801266299634316 - -0.21533462518686491).  The measurement is **+0.0013509**
and **-0.0101821**.  The signs agree; the magnitudes are overstated by **10.2x**
and **2.2x**.  This is NOT a sign flip and must never be described as one.

Then the ladder of fits.  In-sample rms rises monotonically as widths are added
while the held-out error at W = 25.6 mm falls:

* `open`: rms **0.00320812005094655** -> **0.004789565420395547** ->
  **0.007515189411677101** percentage points for k = 3, 4, 5; held-out
  |residual| **0.02730645652664221** -> **0.018670342529051115** for k = 3 -> 4.
  The step from k = 4 to k = 5 alone is x1.569 in rms;
* `pec_box`: rms **0.0013836095296971339** -> **0.002421412597866212** ->
  **0.005810686529961804**; held-out |residual| **0.02096156578335323** ->
  **0.016303825815470796**.  The k = 4 -> 5 step is x2.400;
* a form that gains nothing in sample while worsening on held-out data is the
  wrong form, and that is why it is not promoted here.  The evidentiary weight is
  limited and is said plainly: ONE held-out width per closure.  What lifts the
  observation above noise is that both closures do it, and that the increment
  test above uses no held-out point at all;
* the five-width coefficients are a = **-0.20195465665646647**, b =
  **-1.0578124066331738**, rms **0.007515189411677101** (`open`) and a =
  **-0.30604677642477784**, b = **1.741673303767928**, rms
  **0.005810686529961804** (`pec_box`).  The residual at the newest width
exceeds its own rms in both closures (**0.010210343570574792** vs
**0.007515189411677101**; **0.00891615474283558** vs **0.005810686529961804**),
but it is NOT the worst point under `open` - W = 12.8 mm is, at
**0.01242678789124202** - so "the newest point is the worst point" must not be
claimed.

Producer: `tools/host/mode_convergence/oos_width_form.py`, post-hoc, added
2026-12-14.  It consumes only the stored artefact, derives the width list from
`measured_pct_04_to_02` at run time, asserts that the derived list equals
`fit_widths_mm`, refits cumulative subsets, asserts that k = 5 reproduces the
stored `a`, `b` and `rms` to 0.0 absolute deviation, writes
`out/oos_width_form.md` (63 lines, 5080 bytes) and exits 0 printing
`OOS SUMMARY OK`.  It runs no solver.

### (c) Two extrapolation weights moved by a factor of 6.5, and route A - route C changed sign

`open`: route A `tail_ratio_W` **0.0032903598160066677 -> 0.02144620596169133**
(**x6.518**), route C `remaining_W_tail_at_H8.8`
**-0.002316300194736504 -> -0.01569439148329774** (**x6.776**).  `pec_box`: the
same two quantities moved by **+0.15 %** (**0.4395911401322638 ->
0.44024862144515975**) and **+0.58 %** (**0.9351429821205126 ->
0.9405804808088483**), i.e. under 1 %.  An extrapolation weight that changes by
6.5x when one more width joins the fit is not converged.  Neither quantity is
quoted anywhere above - this file contains no occurrence of `0.0032903` - so no
text goes stale because of them.

That is also the mechanism behind one sign flip.  `open` route A - route C moves
from **-0.0038561918364905523** to **+0.0029083824279325654** rad/m: a SIGN FLIP.
`pec_box` moves from **+0.574220177564797** to **+0.5774576325370901**
(**+0.0032374549722931**).  Both `open` values are about three orders of
magnitude below `ROUTE_SEPARATION` (**0.250827919** rad/m), so the route
agreement is unchanged in any practical sense - but the sign is not stable and
must not be quoted.
(Corrected 2026-12-14: the factors are about 65 and 86, i.e. about two orders of magnitude, and for `open` no sign is assigned - see the ninth entry below.)

The mesh-correction percentages moved at every consumed width, not only at
W = 25.6 mm: under the p = 1 scaling, `open` at W = 12.8 mm went
**-0.5601490546868572 -> -0.5691925018493663** and `pec_box` at the same width
**-0.34785426476518577 -> -0.33995709913581695**.  What changed is a re-fit of the
whole ladder, not a local addition.

### (d) The route C anchor is not fixed either

`anchor_box_19.2_8.8` moved: **236.4716090346247 -> 236.43763685119953**
(`open`, **-0.03397218342517** rad/m) and **235.04986732769348 ->
235.07933830272083** (`pec_box`, **+0.02947097502735**).  Route C's
`beta_infinity` moved from **236.46446076190435** to **236.41711092662902** and
from **236.2355672584618** to **236.27049558814457**.  Of route C's
**-0.04734983527533** rad/m move under `open`, **-0.03397218342517** is the anchor
itself, so the tail terms account for the remainder (**-0.01337765185016**);
under `pec_box` the split is **+0.02947097502735** anchor and **+0.00545735465542**
tail.

This supersedes the clause in (d) of the seventh entry only in so far as it might
be read as applying to a later record set: what the seventh entry said - that the
relabelling of the key moved no number - remains exactly true of that change.  The
anchor moves now because it is a mesh-corrected value at that box and the
mesh-correction ladder was refitted.  The key name and the definitional status of
the box are unchanged: route C is anchored at (19.2, 8.8) by definition, and a
largest-box variant would still be a DIFFERENT estimator.

### (e) One quoted `pec_box` cumulative anchor is wrong; recorded, not repaired

`analyse_interaction.py` prints on every run, and this generation reproduced
verbatim:

```
DISAGREEMENTS WITH QUOTED ANCHORS (measured values stand)
  cumulative interaction at W25.6 (open): quoted -2.87938174272283  measured -2.87938174310014  delta -3.773102e-10
  cumulative interaction at W25.6 (pec_box): quoted -0.48864534210471  measured -0.2489244077027024  delta +2.397209e-01
  sub-rectangle [12.8,19.2] (pec_box): quoted -1.36058260142093  measured -1.360582577420928  delta +2.400000e-08
```

Entries (i) and (iii) are at numerical-noise level (3.8e-10 and 2.4e-08 rad/m).
Entry (ii) is substantive: **+2.397209e-01** rad/m, and because the two
OVERLAPPING quoted sub-rectangles agree with the measurement to 2.4e-08 rad/m,
the quoted cumulative is the inconsistent quantity, not the measurement.  The
segment the quoted value omits is [19.2, 25.6] mm, whose measured increment is
**-0.66777315974070** rad/m.

The quantity is a dx = 0.4 mm quantity, so the records this generation adds do not
touch it.  It is NOT repaired here - repairing an anchor that other work depends
on is a theory decision, not an errata edit - and it is carried to the theory
review in round 6.  The run exits 0, reports `integrity OK; 3 anchor
disagreement(s)`, and leaves `interaction_term.json` byte-identical before and
after.

### (f) What did not change

`closure_gap_at_largest_box` is unchanged: W = 25.6 mm, H = 16.0 mm, dx = 0.4 mm,
gap **0.3059946309766701** rad/m (**0.12920384262055526 %** of beta(pec_box)),
`n_boxes_with_both_closures` **18**.  `B3_additivity` and the `B5_anomaly` block
are byte-identical in the diff.  The `pec_box` W = 25.6 anomaly
(**235.07186184557256** geometric vs **232.69746116309793** measured, shortfall
**-2.3744006824746293** rad/m) is reported and not explained.

The W = 19.2 / H = 8.8 gap **1.5633077842972227** rad/m quoted at line 740 above
is numerically correct for that box and is a BOX-SELECTION defect already handled
by the seventh entry; it is not a change of this generation and does not appear
in the artefact diff.  The H-independence finding in (c) of the seventh entry is
also unaffected: it consumes dx = 0.4 -> 0.2 pairs at H = 4.0 and H = 8.8, and
this generation added no record at either of those heights to those widths.

### (g) The two standing rules, restated

1. An artefact regenerated in the middle of a campaign must record the record
   count it was built from.  This generation does: `n_records_on_disk` 72,
   `n_records_ok` 70, `n_records_skipped_budget` 2, `n_records_error` 0,
   `n_records_used` 70, `n_records_newly_added` 2, `n_grid_records` 56 -> 58, plus
   a `build_note` naming the count.
2. Which box, width, height or spacing an analysis consumes must be derived from
   the records at run time, never asserted as a literal.  This generation relies
   on it twice: W = 25.6 mm joined both the B2 fit and the gap analysis by
   itself, and the new out-of-sample script re-derives the width list and asserts
   it against `fit_widths_mm`.

**No solver was run, no solver-physics decision is taken, and no measurement is
withdrawn by this entry.**  The durable record for everything above is
`docs/design/analysis_mode_convergence_second_width_2026_12_13.md`; the analysis
logs under `out/` are gitignored and are not the record.

## ERRATA 2026-12-14 (ninth entry - TE round-6 ruling: corrected route-comparison wording, superseded `pec_box` anchor value, record-count convention, and the open `T_id` item)

Issued under the TE ruling of 2026-12-14
(`docs/design/te_ruling_2026_12_14_mode_convergence_round6.md`, answering Q1-Q7 of
`docs/design/te_query_round6_second_width_mesh_form_2026_12_14.md`).  The ruling is
binding: where this README and the ruling differ, the ruling governs.  Nothing is
published; no solver-physics change is authorised; no further acquisition is
authorised or required by the ruling.

### (a) Route A minus route C: factors of about 65 and 86, not three orders of magnitude

The "about three orders of magnitude" statement is corrected.  The two `open`
route A - route C differences (0.0038561918364905523 and 0.0029083824279325654
rad/m in magnitude) lie below `ROUTE_SEPARATION` (0.250827919 rad/m) by factors of
about 65 and 86 - about two orders of magnitude, not three.  Required wording:
"Route A minus route C is unresolved within the route-separation scale for
`open`; no sign is assigned."  For `pec_box` both finite-record differences are
positive, at about 2.29-2.30 times that scale, and the positive sign may be
reported as a finite-record route-comparison result only.

### (b) One quoted `pec_box` cumulative interaction anchor value is superseded

The `pec_box` cumulative interaction anchor value at W = 25.6 mm is superseded.
The quoted −0.48864534210471 rad/m must not be quoted.  The corrected value is
−0.2489244077027024 rad/m (difference +0.2397209344020076 rad/m).  See
`docs/design/erratum_2026_12_14_pec_cumulative_interaction_anchor.md` (v1,
2026-12-14).  No consumer depends on the superseded value, so nothing is
recomputed and no verdict changes.

### (c) The width form and route C

`a + b/W` is rejected as a predictive or extrapolation
model and is kept only as a historical post-hoc diagnostic; do not refit it.  The
measured ladder is accepted without a functional form: `open` may be described as
"appearing close to a plateau" but not as having reached an asymptote, and
`pec_box` must not be described as saturated.  Route C keeps its slot:
"definitional finite-grid anchor (W = 19.2 mm, H = 8.8 mm) plus a width tail that
is not demonstrated to have converged"; the route-C infinite-width value is not
published, for either closure.

### (d) Record-count convention

72 records on disk, 70 used, 2 skipped_budget - never "a 72-record evaluated set".

### (e) The identity floor `T_id`

No floor is frozen and no number may be invented.  It is to be defined and frozen
from documented evidence of (i) numerical repeatability, (ii) numerical
convergence and (iii) calibration-control resolution; input (i) is not measured
(the recorded case set contains no repeat solve).  Rule: |delta-β_closure| <=
T_id means no closure difference is resolved above T_id.  Always report the raw
absolute gap with units; never call the closures identical.

## ERRATA 2026-12-15 (tenth entry - TE round-7 ruling: the inter-session repeatability observation, the thread arm as footnote, no `T_id` frozen, and the baseline records kept)

Issued under the TE ruling of 2026-12-15
(`docs/design/te_ruling_2026_12_15_repeatability_round7.md`, answering Q1-Q6
of `docs/design/te_query_round7_repeatability_measured_2026_12_14.md`).  The
ruling is BINDING: where this README and the ruling differ, the ruling
governs, and the ruling's eight numbered final restrictions apply as written
in the filed text.  Nothing is published - publication remains BLOCKED; no
solver-physics change is authorised; no further acquisition is authorised or
required; no solver run is authorised or required.  This entry is
APPEND-ONLY: it supersedes no measurement and withdraws no number, and the
single wording it corrects is the ninth entry's statement in (e) that input
(i) is not measured - that text is left unedited above, and the correction
is recorded in (a) below.

### (a) The repeatability observation is the inter-session offset, not the zero repeat-to-repeat spread

Two observations must be reported and they are not interchangeable.  The
repeat-to-repeat spread is zero: r1, r2 and r3 are bit-identical across the
30-case selection, and the ruling requires that to be reported "as a
determinism observation, not as zero numerical uncertainty".  Zero spread
licenses only the statement that the repeated executions were bit-identical
for the selected cases and the recorded environment; it is **not** a zero
contribution to a floor for distinct meshes or boxes.

The non-zero observation is the inter-session offset.  Five of the 30 selected
baseline records differ from the 14 December repeat-generation records, the
largest observed absolute beta difference is **4.717719548352761e-10** rad/m
(**1.935317e-12** relative to beta) at `open__W9.6mm_H8.8mm_dx0.4mm`, all
three repeat phases reproduce the same five-case difference from the baseline,
and the difference is correlated with the producing session.  The mechanism is
not attributed and no cause may be assigned.

The permitted term is "Largest observed same-spec, inter-session beta
difference in the selected 30-case repeatability study."  It is not a bound,
not a solver accuracy bound and not a standard deviation: "Do not call this a
guaranteed upper bound on all future runs, a solver accuracy bound, or a
statistical standard deviation. It is an empirical maximum over the sampled
records."  The observed maximum must not be generalised into a universal
repeatability guarantee.  The durable record of the study is
`docs/design/repeatability_result_2026_12_14.md`.

This SUPERSEDES one clause of (e) of the ninth entry: input (i) is no longer
unmeasured.  The words `input (i) is not measured (the recorded case set
contains no repeat solve)` there described the state before the 14 December
repeatability study; the measurement now exists and is the two-part statement
above.  The rest of (e) of the ninth entry is not disturbed - no floor is
frozen, no number may be invented, the raw absolute gap with units is always
reported, and the closures are never called identical.

### (b) The five differing baseline records stand, and no forced re-solve is required

The baseline records remain the historical finite-grid evidence.  The repeat
study used unchanged solver code and the 30 cases carry identical `spec_hash`
and `n_dof`, and the five differences are disclosed as a session-correlated,
unexplained reproducibility observation.  No forced re-solve is required: a
same-session re-solve would create another generation of results and would
neither attribute the historical offset nor invalidate the original records.
The historical baseline records and the repeat records are both preserved, and
a baseline value is never overwritten with a repeat value.

The ruling requires this accompanying wording, reproduced here exactly as
filed (line breaks only):

> Five of the 30 selected baseline records differ from the 14 December
> repeat-generation records. The largest observed absolute beta difference is
> \(4.717720\times10^{-10}\ \mathrm{rad/m}\). The three repeat phases are
> bit-identical to one another, and reproduce the same five-case difference
> from the baseline. The difference is correlated with the producing session;
> its cause has not been attributed. This is an observed inter-session
> reproducibility difference, not an accuracy bound.

Any derived conclusion whose margin is comparable to the affected records'
session differences needs a sensitivity check before it is treated as robust;
a result that is demonstrably insensitive to those small changes is not
reopened.

### (c) The thread-count arm is a three-case footnote, not a floor input

The 1-thread versus 4-thread comparison covers three cases on one host and
found no difference between the two settings in those cases; it is ACCEPTED as
a limited diagnostic footnote and REJECTED as a general floor input.  The
**3.821015e-10** rad/m value in it (**3.821014615823515e-10** rad/m as stored)
is the already-observed session offset appearing in the arm, not a measured
thread-induced error bound.  The three main repeat phases ran with the thread
variables unset and were bit-identical to one another, which does not settle
the effect of thread count across the full selection.  No further thread
experiment is authorised or required; a future claim that needs thread-count
invariance needs a broader, predeclared paired test.

### (d) No numerical `T_id` is frozen: the three summaries are not a floor

The disposition is NOT YET ASSESSABLE.  The three inputs measure different
things - an empirical inter-session difference in beta at selected fixed
specifications, measured beta changes between mesh spacings at the
uniform-fill control, and a relative calibration-control deviation whose
absolute equivalent depends on the beta of its own calibration row - and the
packet does not establish that they are independent random uncertainties, hard
error bounds, or even measurements of the same target quantity.  Quadrature is
rejected, because there is no supported variance or independence assumption.
The maximum of the summaries is not accepted as a bound, because a maximum of
sampled diagnostics does not bound an unsampled configuration or the
difference of two closure results.  A linear sum of the observed maxima is not
accepted as a frozen value yet, because it would combine unlike configurations
and could double-count.

What the ruling adds is the target.  "For a future defensible construction,
define the target first: the resolution of the paired difference" `Delta
beta_closure = beta_pec_box - beta_open`, and then obtain
configuration-matched contributions for that paired quantity: where the
contributions are established absolute upper bounds, the conservative worst
case is a linear sum of their absolute magnitudes; a contribution measured
directly on the paired difference is not counted twice by separately adding
its two constituent beta errors; and quadrature would require a separately
evidenced stochastic model together with covariance.  The comparison rule
`|Delta beta_closure| <= T_id` is not withdrawn, but it applies only once
`T_id` has been defined and evidenced as a resolution threshold for that
paired quantity, and `T_id` must not be populated with an arbitrary
combination of the three summary numbers.

### (e) No universal floor, and the six closure gaps must not raise one

One absolute `T_id` for all boxes and all beta does not follow from the
current evidence: the numerical convergence and calibration measurements are
from the uniform-fill control box, and the 30-case repeatability selection
contains no W = 25.6 mm and no dx = 0.1333 mm record.  The future object is a
configuration-specific or comparison-specific `T_id`, unless a campaign-wide
worst-case envelope is separately established.  A floor must cover the
measured numerical error at the box where it is applied if it is presented as
that comparison's resolution threshold, but the measured mesh steps are
**not** certified error bounds.

The floor must not be inflated with the six closure gaps.  Deriving the
threshold from the outcomes it is supposed to classify is refused: a control
discrepancy above an independently established threshold is a control result
to investigate, not a reason to raise the threshold retrospectively.  For the
same reason the control-box closure gap is REJECTED as input (iii) - the
calibration rows compare against a calibration reference, while a closure gap
compares two closure outputs - and the six closure gaps are retained as a
separate internal-consistency record.  The calibration-control relative
deviation **4.1484050521469134e-11** is not to be replaced by the largest
closure gap.

One number for the control box is NOT YET ASSESSABLE: the gap varies by a
factor of **518.7253363228699** across the six rows, so the observed closure
discrepancy is configuration-dependent, and a single control-box envelope
would need a predeclared aggregation rule over matched per-row evidence that
the packet does not supply.  The relative calibration measure is the primary
stored quantity; its absolute equivalent **5.216648446548788e-09** rad/m is a
conversion at the stated worst row
`open__W6.4mm_H2.4mm_dx0.1333mm__eps1_uniform` and not a universal absolute
calibration floor.  A relative calibration measure is translated to an
absolute quantity with the beta of the same calibration row, keeping the row
association.

### (f) No resolved/unresolved classification is authorised, and the largest closure gap stays visible

The ruling's disposition: **no resolved/unresolved classification against
`T_id` is presently authorised.**  Every raw absolute gap is retained with its
units and its sign convention, the closures are never labelled identical, and
no gap may be called unresolved above `T_id` until the floor has been
independently established.  In particular, the
\(6.575405109288113\times10^{-9}\ \mathrm{rad/m}\) gap must remain visible. It
is not to be absorbed into the floor by definition.  That gap is the largest
of the six control-box closure gaps, at eps_r 1.0, dx = 0.1333 mm, on the gap
= beta(pec_box) - beta(open) convention of
`docs/design/te_query_round7_repeatability_measured_2026_12_14.md`, which is
the negation of the sign the JSON's `closure_gap_at_largest_box` stores,
beta(open) - beta(pec_box).

### (g) The three repeat generations are not a 3x sample; a read-only sensitivity study is authorised

"Do not treat the three bit-identical repeat generations as a 3x statistical
sample."  r1, r2 and r3 are bit-identical across the selected cases, so any
deterministic derived quantity computed independently from them is identical
and its repeat-to-repeat spread is zero; three equal outputs are not three
independent observations, and a statistical uncertainty must not be
manufactured from them.  A read-only baseline-versus-repeat derived-quantity
sensitivity study is ACCEPTED: compute the derived quantity from the committed
baseline records, compute it once from a canonical repeat generation such as
r1, report the change as a baseline-to-repeat-generation sensitivity, and
record that r2 and r3 carry the same inputs.

The conditions are that the input hashes are preserved and the exact
calculation version is named, with the baseline, the prior verdicts and the
frozen acceptance criteria unmodified.  The scope limits are hard: the
selection has no W = 25.6 mm and no dx = 0.1333 mm record, so no complete W =
25.6 mm quantity and no dx = 0.1333 mm quantity may be recomputed from it; the
study must not claim to revalidate the 72-record width-independence verdicts
or the route C tail; and a partial width-ladder sensitivity result may be
reported only as partial, limited to the widths and meshes actually covered.

### (h) What is unchanged

Nothing is published and publication remains BLOCKED.  No solver-physics
change is authorised, and no further acquisition is authorised or required by
the ruling.  The record-count convention stands: 72 records on disk, 70 used,
2 skipped_budget - never "a 72-record evaluated set".  No route is selected
and the two routes are not averaged.  The open item is unchanged in status and
narrower in form: the target quantity is now defined as the paired closure
difference, and what is still missing is the configuration-matched evidence,
not the definition.  Until that evidence is supplied no floor exists, and no
gap in this README is classified against one.

**No solver was run, no solver-physics decision is taken, and no measurement
is withdrawn by this entry.**  The durable record for everything above is
`docs/design/analysis_mode_convergence_second_width_2026_12_13.md` section 17;
the repeatability study is `docs/design/repeatability_result_2026_12_14.md`,
and the control-box mesh record is
`docs/design/control_box_mesh_refinement_2026_12_14.md`.  The analysis logs
under `out/` are gitignored and are not the record.

## ERRATA 2026-12-15 (eleventh entry - TE round-8 ruling: the paired closure difference is the measurement object, common-mode cancellation is not assumed, paired mesh steps are finite-grid diagnostics only, no control-to-physical transfer, a two-session acquisition is accepted in principle and NOT authorised)

Ruling filed verbatim at `docs/design/te_ruling_2026_12_15_repeatability_round8.md`; it answers `docs/design/te_query_round8_paired_resolution_basis_2026_12_15.md` (committed as `c1f70a7`), which asked Q1-Q6 after the sensitivity study `docs/design/repeatability_sensitivity_2026_12_15.md` (`196567c`). The ruling is BINDING; where this entry and the ruling differ, the ruling governs.

### (a) The measurement object is the paired closure difference, taken within one session

`Delta beta_closure(c) = beta_pec_box(c) - beta_open(c)`, with `c` a configuration. A strict configuration match means every specification field is identical between the two members -- box width, box height, dx, eps_r, substrate height, strip width, solver options and mode-selection rules -- except `spec.closure`. Production within the SAME recorded execution session (same environment, same recorded session block) is an additional evidence-quality requirement for primary evidence: a cross-session pair is historical or sensitivity evidence only.

### (b) Common-mode cancellation is NOT assumed

The sensitivity study already disproved it: three of the eleven paired closure-gap rows move between generations -- `+7.807443580531981e-11` (H4.0/W12.8, dx 0.4 mm), `+1.0155076779483352e-10` (H8.8/W6.4, dx 0.4 mm) and `-1.9554136088117957e-10` (H8.8/W9.6, dx 0.4 mm) rad/m. The paired quantity must be measured, not inferred from separate beta errors.

### (c) Paired mesh steps are finite-grid diagnostics, not error bounds

`M_{s,1}(c) = Delta beta_{s,c}(0.2) - Delta beta_{s,c}(0.4)` and `M_{s,2}(c) = Delta beta_{s,c}(0.1333) - Delta beta_{s,c}(0.2)` are accepted as finite-grid sensitivity measurements, not as continuum error bounds. No dx -> 0 extrapolation model is authorised as a governing model; the three-level ladder is to be reported as measured finite-grid evidence; the paired box-boundary perturbation is deferred. Any aggregation rule for a threshold must be frozen before acquisition, labelled empirical, and must not select the largest or smallest observed value post hoc.

### (d) No control-to-physical transfer

The six uniform-fill control combinations (eps_r 1.0 and 4.4, each at dx 0.4, 0.2 and 0.1333 mm) are identity control for their own configurations only; a control threshold may not be transferred to physical boxes. The anomalous eps_r 1.0, dx 0.1333 mm control gap `6.575405109288113e-09` rad/m remains a control result requiring the Q6.2 investigation; if it persists it is retained as a resolved control discrepancy and is not erased by raising a threshold.

### (e) The two admissible scopes, and the control arm

Scope A: all eleven exact physical closure-gap configurations at dx 0.4, 0.2 and 0.1333 mm, one complete same-session closure pair per dx per configuration, in two independently launched, fully recorded session blocks. Scope B: the same design limited to the three configurations that exhibited non-cancelling session variation (H4.0/W12.8, H8.8/W6.4, H8.8/W9.6, all at dx 0.4 mm); its conclusion applies to those three only. The six uniform-fill control combinations are a required control arm in both session blocks and do not substitute for physical boxes. W = 25.6 mm is required only if a stated conclusion is intended to cover it.

### (f) Acquisition accepted in principle, NOT authorised; no solver run

No run is authorised until a scope-specific preregistration is committed, hashed and reviewed. Evidence is admissible only if every required pair is complete, every non-closure specification field matches, and both session blocks retain raw records and provenance. Per configuration the report carries the two session-specific `Delta beta_closure` values, both paired mesh increments and the session difference at each dx. The set supports a stable empirical resolution assessment only where both sessions show a consistent refinement trend; if the trend changes sign, grows, or differs materially between sessions the configuration receives NOT YET ASSESSABLE and NOT a widened threshold. The round-8 permitted wording is: `|Delta beta_closure(c)| <= T_id(c)` -> "No closure difference resolved above the stated identity-resolution threshold at this configuration"; above the threshold -> "A closure difference is resolved above the stated identity-resolution threshold at this configuration". Exceeding the threshold is a result, not a failure.

### (g) What is unchanged

No numerical `T_id` is frozen; no resolved/unresolved classification is authorised; no universal floor exists; no solver-physics change; publication blocked. The record-count convention stands: 72 records on disk, 70 used, 2 skipped_budget. The tenth entry and the round-7 ruling stand in full: the bit-for-bit equality of the three repeat generations, the inter-session offset of the five baseline records written outside the bulk window, and the three-case thread arm as a footnote are unaffected by round 8.

**No solver was run, no solver-physics decision is taken, and no measurement is withdrawn by this entry.**

## ERRATA 2026-12-15 (twelfth entry - Scope-B two-session preregistration submitted for TE review: 30 keys, 60 solves, DRAFT, NOT AUTHORISED)

Preregistration filed at `docs/design/preregistration_paired_two_session_scopeB_2026_12_15.md` (489 lines, commit `1f43e07`), with its normative configuration manifest `docs/design/preregistration_paired_two_session_scopeB_2026_12_15.configs.csv` (30 rows = 30 keys, full 16-hex-digit `spec_hash` per key). Status: **DRAFT, SUBMITTED FOR TE REVIEW, NOT AUTHORISED.** No run has been launched and none may be until the TE reviews and authorises it.

### (a) What it proposes

Scope B plus the six-combination uniform-fill control arm: 3 physical boxes (W12.8/H4.0, W6.4/H8.8, W9.6/H8.8 mm) x dx 0.4 / 0.2 / 0.1333 mm x closures open / pec_box = 18 physical keys, plus 12 control keys (W6.4/H2.4 mm, eps_r 1.0 and 4.4) = 30 keys, in two independently launched session blocks `s1` and `s2` with fresh output directories, so 60 solves. Predicted wall 43.60 h per block, 87.2 h for both blocks and roughly 50 h real against the 1.55-1.85x wall over-prediction; largest predicted 32.586 GB, so `--max-gb 48` is frozen. The alternative, Scope A, is tabulated for the TE: 66 keys per block, 755.8 h predicted for two blocks, largest predicted 129.8 GB. Section 13 of the document lists the six points put to the TE for decision.

### (b) What it freezes

The six round-8 item headings in document order: the configuration list and the seven per-record matching checks (including `mode2d_dense_max == 1e9` and `result.n_dof == predicted_n_dof`); the two session blocks with recorded environment, the four BLAS thread variables pinned to 1, and provenance (`repo_head`, prereg / ruling / runner / driver sha256, per-record sha256 list, failures); closure-pair execution and retention, with raw records kept gitignored and only the fingerprint list committed; the paired quantity `Delta beta_{s,c}(dx)` and the two paired mesh steps; separate reporting of mesh changes and session changes `S(c,dx)`; and missing / failed / mismatched handling (NOT admissible, reported NOT DETERMINED, never re-solved to hide a value). The round-8 acceptance criterion is quoted verbatim. No T_id, no aggregation rule, no dx extrapolation, no boundary correction, no control-to-physical transfer; the Q6.1 threshold statements are recorded as NOT usable because no `T_id(c)` is frozen.

### (c) What is unchanged

No solver was run; no solver code changed; no record added or withdrawn; the record-count convention stands (72 records on disk, 70 used, 2 skipped_budget); publication remains BLOCKED; the eleventh entry and the round-8 ruling stand in full.

**No solver was run, no solver-physics decision is taken, and no measurement is withdrawn by this entry.**


## ERRATA 2026-12-15 (thirteenth entry - TE ruling on the Scope-B preregistration, corrected rev2 preregistration, 17-column manifest, retention exception and the driver/analyser test suites: still NOT AUTHORISED)

TE ruling filed at `docs/design/te_ruling_2026_12_15_scopeB_preregistration.md` (commit `3581c13`), answering the twelfth entry's sixty-key Scope-B document. It requires corrections, which are carried in the successor `docs/design/preregistration_paired_two_session_scopeB_2026_12_15_rev2.md` (794 lines, sha256 `e15424317438ccf72be666de8d5e26c0dcb066b9d9f0f1a6c6193282114db5ec`). The ruling is BINDING; where this entry and the ruling differ, the ruling governs. Status remains **DRAFT, NOT AUTHORISED.** No run has been launched and none may be until the TE authorises it.

### (a) What the ruling required, and what rev2 now carries

Section 6 of rev2 is the normative `meta.json` + record schema -- the field-level contract for the block metadata, the per-case record, the per-attempt record and the INCARNATIONS / attempts / records / failures bookkeeping -- and is the document to check the driver against. The five conditions the ruling placed on any admissible acquisition, A to E, are carried in rev2 and are not restated as satisfied here. The paired quantities M_{s,1}, M_{s,2} and the session difference S(c,dx) keep their round-8 meaning: paired mesh increments are finite-grid diagnostics, the paired closure difference `Delta beta_closure(c)` is the measurement object, and common-mode cancellation is not assumed. **Resolution status is deferred to the TE and is recorded as NOT ASSESSED**: no configuration is classified resolved or unresolved, and no threshold is applied, by this entry or by anything in the rev2 document.

### (b) The manifest, and the retention exception

The configuration manifest `docs/design/preregistration_paired_two_session_scopeB_2026_12_15.configs.csv` is now 17 columns: `uniform_eps` and `guard` are added to the previous 15. The rebuilt specification reproduces the key, the `spec_hash` and the predictions for all 30 rows, so the sixteenth-column-era manifest is superseded, not withdrawn. `.gitignore` carries a retention exception for `tools/host/mode_convergence/out/paired/pairedB/s1` and `tools/host/mode_convergence/out/paired/pairedB/s2`, so that a launched block retains its raw records. Retention evidence is recorded in `docs/design/paired_scopeB_retention_evidence.md`; the real `git check-ignore -v` transcript is still pending a host with a git binary, and the exception is untested against a live repository by this entry.

### (c) The new driver, the analyser and their tests

The acquisition driver is `tools/host/mode_convergence/run_paired_scopeB.py` (751 lines, sha256 `36766cb19f494fedd34bb678b8390ff0790f65d2c48fff93f00e7c4421be06`); the analyser that reports the block and the paired quantities is `tools/host/mode_convergence/analyse_paired_scopeB.py` (1951 lines, sha256 `25b2055fecfa07ad5a05bafee7f38a2a3d418ff7ff9021ecc884421da3ad0859`). Test suites: `tools/host/mode_convergence/tests/test_paired_scopeB.py` (43 tests) and `tools/host/mode_convergence/tests/test_paired_scopeB_driver.py` (21 tests) -- 64 tests, all passing, with no real solver executed and no git binary in the container. The driver's git access goes through the monkeypatchable `git_provider` seam and fails closed at both the start-of-block and the end-of-block provenance stage when git is absent: a `FATAL:` line, a non-zero exit, nothing written that could be mistaken for a record. The suite exercises the driver against fakes only; it is not evidence that any record has been produced.

### (d) What is unchanged

**NO acquisition run has been authorised or executed.** No solver was run; no solver code changed; no record was added, written or withdrawn; the record-count convention stands (72 records on disk, 70 used, 2 skipped_budget); no `T_id` is frozen; no aggregation rule, dx extrapolation, boundary correction or control-to-physical transfer is authorised; nothing has been published and publication remains BLOCKED. The twelfth entry, the eleventh entry and the round-8 ruling stand in full, save where rev2 supersedes the sixty-key document in the manner described above.

**No solver was run, no solver-physics decision is taken, and no measurement is withdrawn by this entry.**
