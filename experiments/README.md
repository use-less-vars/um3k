# truth_ladder: analytic-truth convergence ladder for emfit.mode2d

## What this is

`experiments/truth_ladder.py` (609 lines) is a self-contained mesh-refinement
convergence ladder. It compares `emfit.mode2d` against the closed-form PEC
rectangular-waveguide eigenvalue problem, and prints what actually comes out,
including where the solver and the closed form disagree.

Problem definition:

| quantity | value |
| --- | --- |
| a (broad wall along x) | 0.020 m |
| b (narrow wall along y) | 0.0076 m |
| F | 10 GHz |

Single-mode band, printed first to confirm that only TE10 propagates:

| mode | cutoff |
| --- | --- |
| f_c10 | 7.4948114500e9 |
| f_c20 | 1.4989622900e10 |
| f_c01 | 1.9723188026e10 |

Analytic truth, computed from a, b and F only (the solver never sees it):

| quantity | value |
| --- | --- |
| k0 | 209.58450219516817 |
| eps_exact | 0.4382780132894889 |
| beta_exact | 138.75032453177562 |

Rung list: nx = 8, 12, 16, 24, 32, 48, 64 with ny = max(4, round(nx*b/a)).

Two independent formulations are solved on every rung:

| tag | call | linear algebra |
| --- | --- | --- |
| A | `solve_modes(mesh, k0, sigma=0.40*k0^2, k=8)` | sparse shift-invert ARPACK |
| B | `solve_modes_mixed(mesh, k0, eps_r=1.0)` | dense QZ, capped at about 3000 free edges |

Mode selection is ALWAYS the candidate nearest eps_exact among the candidates
with finite positive beta_sq, never by index.

The field profile is sampled at CELL CENTRES only, x = (j+0.5)*a/nx. Sampling
`e_at` on a node or on a mesh line is meaningless for the normal component,
because that component is multivalued on element edges.

## How to run it

Foreground (blocks for the whole ladder):

```sh
cd /workspace && PYTHONPATH=/workspace python3 -u experiments/truth_ladder.py
```

Wall time is about 290 s, dominated by the nx=48 mixed solve (148 s) and, when
it converges, the nx=64 primal solve (87 s). A single tool call cannot wait
290 s, so the ladder must be run detached, with all three streams redirected:

```sh
cd /workspace && PYTHONPATH=/workspace setsid nohup bash -c 'python3 -u experiments/truth_ladder.py; echo "EXIT=$?"' > experiments/truth_ladder.log 2>&1 < /dev/null &
```

The trailing `EXIT=$?` line is the completion marker. Do not poll with a wait
loop; read the log when the marker appears.

## The two logs

| file | run | report | exit | usable content |
| --- | --- | --- | --- | --- |
| `experiments/truth_ladder.log` | run 2 | complete, printed every section including the SUMMARY block and `LADDER_AGREES_WITH_ANALYTIC` | 1 | full B ladder; A ladder degraded (two A rungs failed) |
| `experiments/truth_ladder.prev.log` | run 1 | died at its very last summary print with `TypeError: must be real number, not NoneType`; no SUMMARY block | 1 | full A ladder; all ROW, PROFILE, order and Richardson numbers valid |

The printer bug that killed run 1 is fixed in the committed script. The numeric
ROW / PROFILE / order / Richardson content of run 1 predates the fix and is
valid; only its SUMMARY block is missing.

## What the ladder proves

Eigenvalue convergence is second order, and Richardson extrapolation lands on
the closed form.

Fitted orders (least squares over the finest four usable rungs), run 1, where
the whole A ladder is usable:

| fit | order | rms of log residuals | rungs |
| --- | --- | --- | --- |
| A / rel_err_beta | 2.000014 | 1.392576e-06 | [24, 32, 48, 64] |
| A / rel_err_eps | 2.000151 | 1.459225e-05 | [24, 32, 48, 64] |
| B / rel_err_beta | 2.000030 | 4.190568e-06 | [16, 24, 32, 48] |
| B / rel_err_eps | 2.000316 | - | - |
| A / profile L2 | 0.999738 | 1.376334e-03 | - |

Fitted orders, run 2:

| label | order | rms of log residuals |
| --- | --- | --- |
| ORDER_BETA_B | 2.000030 | 4.190568e-06 |
| ORDER_EPS_B | 2.000316 | 4.165677e-05 |
| ORDER_PROFILE_A | 9.996686e-01 | - |
| ORDER_BETA_A (degraded) | 1.809379 | - |
| ORDER_EPS_A (degraded) | 1.809638 | - |

Run 2's A order is degraded to 1.809379 / 1.809638 purely because two A rungs
failed, which corrupts the span 12->24; use run 1 for the converged A order.

Observed local orders march 2.000542, 2.000266, 2.000135, 2.000066 on
successive refinements, i.e. asymptotically exactly 2.

Richardson extrapolation, run 1, relative error against the closed form:

| form / quantity | coarse -> fine | r | p = fitted | p = 2 | p = 1 |
| --- | --- | --- | --- | --- | --- |
| A beta | nx=48 -> nx=64 | 0.750000 | 2.337113e-10 | 1.769864e-10 | 5.949308e-05 |
| A eps_eff | nx=48 -> nx=64 | 0.750000 | 3.071932e-09 | 3.893378e-09 | 1.189971e-04 |
| B beta | nx=32 -> nx=48 | 0.666667 | 1.046546e-09 | 7.166898e-10 | 1.189873e-04 |
| B eps_eff | nx=32 -> nx=48 | 0.666667 | 1.206427e-08 | 1.559119e-08 | - |

Forcing p = 1 instead of p = 2 degrades the extrapolation by many orders of
magnitude, which is the same statement as the fitted order: the eigenvalue is
second order.

## What it exposes as deficient

### The field profile is only first order

Run 1, TE10 transverse-E against sin(pi*x/a), sampled at cell centres:

| nx | L2_rel_err | max abs e_x / max abs e_y |
| --- | --- | --- |
| 8 | 9.472027e-02 | 7.188971e-02 |
| 16 | 4.919807e-02 | 5.061319e-02 |
| 24 | 3.262975e-02 | 3.336135e-02 |
| 32 | 2.454594e-02 | 2.498640e-02 |
| 48 | 1.630760e-02 | 1.663489e-02 |
| 64 | 1.225731e-02 | 1.246640e-02 |

The fitted order of L2_rel_err is 0.999738, i.e. first order, whereas the
eigenvalue is second order. The Whitney interpolant is not a second-order field
representation, so an eigenvalue can converge at order 2 while the eigenvector
does not.

### abs(e_x) is not zero on TE10

The analytic value of e_x on TE10 is exactly 0. The solver returns a non-zero
e_x that shrinks only at the same first order as the field error (the
max abs e_x / max abs e_y column above). This is a property of the
interpolation, not of the eigenvalue.

### Formulation A carries seven gradient modes at every rung

| form | n_positive_candidates | n_near_spurious |
| --- | --- | --- |
| A | 8 | 7 |
| B | 1 | 0 |

Seven non-physical gradient modes are clustered at eps_eff = 1 in formulation
A at every rung. The selection rule picks index 7, which equals the module's
own chosen index; index-based selection would have been wrong on every single
rung. Formulation B produces no spurious modes at all.

### Three known failure modes

1. `ArpackNoConvergence: ARPACK error -1: No convergence (2661 iterations, 6/8 eigenvectors converged)`, formulation A at nx=16 in run 2.
2. `ArpackNoConvergence: ARPACK error -1: No convergence (25261 iterations, 5/8 eigenvectors converged)`, formulation A at nx=48 in run 2. In run 1 the same rung converged in 29.494 s and nx=12 failed instead.
3. `NotImplementedError: iterative path pending: A - sigma*B is dense through C D C^T; dense QZ only`, formulation B at nx=64 (n_dof would be about 5870). The mixed formulation currently requires the dense path and is therefore capped at about 3000 free edges; it handled n_dof = 3325 at nx=48 in 148.018 s.

Formulation A fails intermittently and non-reproducibly: which rungs fail
differs between runs, while the values it does return agree between runs to
15 significant digits (A nx=8 eps_eff = 4.3917321427747175e-01 in run 1 and
4.3917321427747180e-01 in run 2). A randomised ARPACK start vector is the
suspected cause; it was NOT investigated.

## Reproduction status

Run 2 (`experiments/truth_ladder.log`) is the complete-report run: the printer
ran to the end, printed every section including the SUMMARY block, and ended
with `LADDER_AGREES_WITH_ANALYTIC: yes`. It exits 1 by design because 3 rungs
failed, and the script reports those failures honestly as nan rows plus an
explicit `FAILED RUNGS` block before exiting nonzero.

Run 1 (`experiments/truth_ladder.prev.log`) is the only run in which the full
A ladder is usable: it had only 1 failed rung (A at nx=12). But its final
summary print crashed with `TypeError: must be real number, not NoneType`, so
its SUMMARY block was never printed. That printer bug is fixed in the script
now committed, and a missing number is now printed as `n/a (reason)` instead of
crashing the report.

The A-rung failures are non-reproducible between the two runs: run 1 lost
A at nx=12, run 2 lost A at nx=16 and A at nx=48. This is an open defect in the
sparse shift-invert path of formulation A. It is NOT an error in the analytic
comparison: the analytic truth is a closed form computed from a, b and F alone,
and every A value that is returned agrees between runs to 15 significant
digits.

Artifact caveat: the `PROFILE` lines in the logs are the authoritative record
of the field error. The one sentence of the run report that quotes
`profile L2 rel_err` at a rung prints
`n/a (profile_not_in_rung_record)`, because that lookup reads a key that the
rung records do not carry; the PROFILE lines and the fitted order 0.999738 are
unaffected.
