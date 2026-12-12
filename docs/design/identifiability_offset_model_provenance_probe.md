# Provenance of the identifiability offset model, and what declaring the offsets known buys

| Field | Value |
| --- | --- |
| Status | ANALYSIS. Not a protocol, not frozen. Measures nothing physical. |
| Asks | where the per-length short-plane offsets come from, and what changes if they are declared known |
| New evidence | `tools/analysis/identifiability_offset_fixed_probe.py`; logs `.scratch/identifiability_offset_fixed_structure.log`, `..._fit.log`, `..._weak.log` (55/44/27 lines, all EXIT 0) |
| Touches | no solver path, no host data, no admitted record; the probe imports the note's script and edits only the Jacobian columns and the offset entries |

Shorthand: `note` = `docs/prereg/prereg_host_measurement_campaign_v1_identifiability.md` (1092 lines); `script` =
`tools/analysis/identifiability_check.py` (1294 lines, commit `80c1657`); `protocol` =
`docs/prereg/prereg_host_measurement_campaign_v1.md` (621 lines); `ruling` =
`docs/design/te_ruling_2026_12_12_identifiability_ablation_r1_r3.md` (155 lines); `probe` = the new script above.

## 1. Basis: nothing here is a measurement

The offset model is synthetic and says so: the note is "Analysis note. Not a protocol, not a preregistration, not frozen.
No run was executed to produce it and no number below is a measurement" (note L5-8), and its script "MEASURES NOTHING and
imports nothing from the solver" (script L4). So the question is not whether the tree measures an offset; it is what was
written into the generator, and what the fit looks like when part of it is declared rather than fitted. The probe imports
the note's model, observables and optimiser (probe L30-32) and changes one thing: the offset column(s) leave the Jacobian,
and the offset entries are frozen at the generator's own values (probe L35-55), on the note's own starts.

## 2. Q1 -- where the per-length offsets come from

They are hand-chosen constants in the data generator, and the note does not record them. The values exist only in the
script: the free mode sets `0.5 * math.sin(2.3 * k + 0.7)` cells per length `k` (script L179), the shared mode sets the
single constant `0.32` cells (script L181), and both reach the model as `T = L + u * CELL` (script L173, L197). So the
free pattern is a half-cell-amplitude sinusoid in length index and the shared pattern is a 0.128 mm shift identical in
every run. Neither number appears in the note, which says only that `delta_k` is "real and unknown" (note L232) and that
it "is not arbitrary, it is a mesh quantisation (0.4 mm) plus a fringe" (note L275-279).

The two things the note cites in support are assumptions, not measurements. One is the protocol's own bookkeeping -- "the
short contributes one unknown offset per length (where the short actually sits, in the modal phase reference)", in the same
paragraph as "This document has not done that algebra" (protocol L324-326). The other is the mesh quantisation plus the
unresolved fringe (note L232-233, L275-279), which the protocol requires to be "negligible at the measurement plane or
identical between runs" and warns that if it "differs between the two lengths, the cancellation fails silently" (protocol
L346-350).

The tree's one documented offset-like defect does not look like the free mode. It is the half-cell port-plane mismatch and
it is invariant in `k`: "0.030702 rad = 1.759 degrees apart at every k" on the 0.267 mm mesh and "0.046560 rad = 2.668
degrees" on the 0.4 mm study mesh, "the defect is mesh-dependent in phase, but it is never zero"
(`docs/design/port_gauge_offset_rejected_2026-11-23.md` L57-64); "Moving both by one cell relocates the misalignment; it
never removes it" (same file L60-62) and no integer-cell offset converges (same file L51-53). Same at every column is the
shared case, not the free case.

Conclusion: an independent per-length offset array is a simulation data-construction choice -- a stress pattern for the
worst case the protocol's assumption (a) admits -- not a measurement, and not a consequence of either cited source. The
tree's physical defect is `k`-invariant, i.e. shared.

## 3. Q2 -- one plane per short run, or two

One. `N` shorted lengths give one complex observation each, i.e. `2N` reals (note L202), so no second plane is observed
anywhere in this family. `P-CUT` is where the short estimator is defined -- "the short-circuit reflection is a P-CUT
quantity by construction" (protocol L389-390) -- and `P-PORT` is not a second observation but "P-CUT moved by a declared
de-embed distance" (protocol L377-378). That distance is inherited, not chosen: "P-CUT -> P-PORT is given by the tool
(`deembed_distance_m`), so this campaign does not choose it; it is inherited" (protocol L395-396). In code it is one
rotation by a supplied `beta`: `x_port = float(ix_port * cell)`, `deembed_distance = float(station_x[0] - x_port)`, then
`deembed_reflection(gamma_measured, beta, deembed_distance)` (`emfit/studies.py:4524-4530`), whose contract is to "Move a
reflection coefficient towards the source by `distance`" (`emfit/ports.py:1752-1758`). Two tags, one number, no added
information. A genuine two-plane pair exists only for `S21` (`s21.planes_m = [0.0032, 0.0204]`, protocol L380), and that
route is not admitted: `docs/design/c11_two_plane_acquisition_spec.md` L5 records "NOT PASSED ... Still no admitted
record", and the solver prints `SPAN_S21_UNMEASURED` where no cut plane was named (`emfit/studies.py:131-140`).

## 4. Q3 -- does anything introduce a length-varying per-run phase

Not in the extraction: the only plane motion is that single declared rotation by a `beta` the caller supplies
(`emfit/studies.py:4524-4530`, `emfit/ports.py:1752-1758`), and any plane change must be "a separate, declared, counted
step" (protocol L391-394). Not in the modelled physics: the tree's half-cell offset is `k`-invariant (port_gauge L57-64).
The only length-varying offset in the system is the generator's `0.5*sin(2.3k+0.7)` array (script L179), which has no
counterpart in the tree, in the protocol, or in the solver.

## 5. Q4 -- what "shared" and "recovered" mean

"Shared" means one common offset that is still free, so it is a gauge and not a counted unknown: `(P, e11) -> (P x, e11 x)`
with `x = exp(-2 gamma delta)` leaves every observation unchanged, and "`delta` is therefore a gauge: the calibration
determines `(e00, P x, e11 x)` and never `delta` itself" (note L298-304). It leaves one null direction, "associated with the
offset gauge rather than beta" (ruling L96). "Recovered to between 1.6e-14 and 3.6e-13" is beta recovery *given* that
declared plane, on noiseless synthetic data (note L290-294; ruling L96): "This establishes conditional identifiability
under the shared-plane parameterisation. It does not establish that the real physical setup satisfies that
parameterisation" (ruling L98). If the pieces do not share the convention, "the free-offset model applies again and beta is
unidentifiable", and beta must not be published (ruling L112).

## 6. Q5 -- the probe: what if the offsets are declared known

This is a stronger assumption than the ruling permits: it allows one genuinely shared offset as a declared prior and
forbids gaining rank by inventing a shared variable (ruling L96-98, L105). Declaring *all* per-length offsets known
assumes each `T_k` is known, which no artefact supplies. What follows is a statement about the synthetic model's
conditioning, not a new admissible route.

### 6.1 Structure: the exact null space goes, the stiffness does not

Real Jacobian, offset columns removed, rank tolerance `1e-9` relative to `s_max` (script L100); `p'` = unknowns after
removal, `m = 2N`, entries are `rank'/p'-rank'`:

| mode | map | p' | N=1 | N=2 | N=3 | N=4 | N=7 | N=9 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| free | full | 8 | 2/6 | 4/4 | 6/2 | 8/0 | 8/0 | 8/0 |
| free | e11 = 0 | 6 | 2/4 | 4/2 | 6/0 | 6/0 | 6/0 | 6/0 |
| shared | full | 8 | 2/6 | 4/4 | 6/2 | 8/0 | 8/0 | 8/0 |
| shared | e11 = 0 | 6 | 2/4 | 4/2 | 6/0 | 6/0 | 6/0 | 6/0 |

Full rank is reached from `N >= 4` (full map) and `N >= 3` (`e11 = 0`), in both modes. Below that the deficit is counting,
not degeneracy: `m < p'` at `N = 1, 2` (`m = 2, 4`) whatever the offsets, so those rows say nothing about the offset
question either way. What does not go is conditioning, `cond' = s_max'/s_min'`: 1.227e+06 / 6.066e+05 / 1.593e+05 /
7.634e+04 / 3.537e+04 at `N` = 4/5/6/7/9 (free, full); 1.171e+05 / 2.001e+04 / 5.618e+03 / 3.679e+03 at `N` = 3/4/7/9
(free, `e11 = 0`); 6.573e+05 / 7.529e+04 / 3.153e+04 at `N` = 4/7/9 (shared, full); 4.463e+04 / 5.969e+03 at `N` = 3/7
(shared, `e11 = 0`). Declaring the offsets known removes the null direction and leaves a stiff problem, worst exactly at
the smallest identifiable `N`.

### 6.2 Which unknown owns the weak direction

Largest components of the smallest right singular vector, offsets removed (`s_min'/s_max'` in brackets): free, full,
`N = 4` -- beta 0.996317, alpha -0.076551, `P_im` 0.038224, `e11_im` 0.005116 [8.148e-07]; free, full, `N = 7` -- beta
-0.991924, alpha -0.120320, `P_im` -0.038668 [1.310e-05]; free, `e11 = 0`, `N = 4` -- beta 0.847530, alpha 0.529331
[4.998e-05]; shared, full, `N = 4` -- alpha -0.997129, beta -0.065094 [1.521e-06]. In the free mode the stiff direction is
beta, the quantity of interest; in the shared mode with the offset declared it moves to alpha and beta is comparatively
well determined.

### 6.3 Fits: recovery on noiseless data, and a baseline that does not recover

Same synthetic data and starts as the note (`ic.make_starts(cfg, 3)`, seed 20260101), offsets pinned to the generator
truth and their columns masked out of the LM step, `REC_TOL = 1e-6` (script L101). Truth beta = 232.79891854 rad/m,
alpha = 0.32357301 Np/m.

| case | p | m | dbeta/beta, start 0/1/2 | iters | verdict |
| --- | --- | --- | --- | --- | --- |
| known, free, full, N=7 | 15 | 14 | 4.5e-14 / 6.1e-15 / 5.9e-14 | 471/231/234 | recovered |
| known, free, full, N=4 | 12 | 8 | 5.3e-03 / 3.5e-13 / 1.3e-12 | 2500/1414/1394 | start 0 stalled at maxit |
| known, free, e11=0, N=7 | 13 | 14 | 8.5e-16 / 1.2e-15 / 3.7e-16 | 110/63/51 | recovered |
| known, free, e11=0, N=4 | 10 | 8 | 3.7e-16 / 4.9e-15 / 1.3e-15 | 218/117/110 | recovered |
| known, shared, full, N=4 | 9 | 8 | 1.6e-13 / 1.9e-14 / 1.6e-13 | 1843/945/875 | recovered |
| UNKNOWN, free, full, N=7 | 15 | 14 | 1.6e-01 / 7.3e-02 / 7.3e-02 | 2500/2500/2500 | not recovered |

The shared-full-`N=4` row independently reproduces the note's 3.611e-13 (note L294). The baseline is the model the ruling
found unidentifiable (ruling L27, L96) and it is wrong by 7e-2 to 1.6e-1 on the same three starts, with a residual that is
not zero at termination (3.1e-07 / 1.5e-07 / 1.5e-07) because the optimiser walks the flat valley until the budget stops
it; that is why it differs from the note's eight-start spread (note L283-284). The one failure is the exactly determined
case, `p = 12` against `m = 8`: start 0 ends at alpha 0.50487653 and 5.3e-03 in beta after 2500 iterations. `rank' == p'`
is a statement about the Jacobian at the true point, not a promise that a local method converges from 20 % low, and a
near-null direction at `s_min/s_max = 8.1e-07` is what that failure looks like.

## 7. What this does not establish

1. Nothing about noise. The 1e-14 figures measure local convergence on an exact-solution, noiseless landscape; the
   script's noise path (`script` L924) was **not** re-run here.
2. Nothing about the physical question. Whether the real offset is per-length shared is not answered by, and cannot be
   inferred from, any fit above (ruling L98, L112).
3. Nothing that relaxes the ruling. `rank' == p'` rests on knowing every `T_k`, a stronger prior than ruling L105 permits;
   the deliverable remains magnitude-only with phase withheld (ruling L118).
4. Nothing about the note's log of record (479 lines, note L10-18), which was not re-executed; this probe re-uses the same
   script by import and writes its own logs.
