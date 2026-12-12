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
`--max-gb GB`, `--retry-errors`. `--jobs` exists but only `1` is accepted: LAPACK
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
