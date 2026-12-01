# Numerical dispersion of beta in the PEC-walled box -- h^2 scaling test

## Question

A single-number measurement of the phase constant beta in a PEC-walled box had given an
excess over the analytic wavenumber k0 of about +28.7 ppm at h = 0.2666667 mm (n_sub 6,
n_guard 1350). Two mutually exclusive pre-registered hypotheses explained it:

- **R1** -- the excess is invariant under refinement (it belongs to the box), predicted
  +29.765 ppm (classical Yee).
- **R2** -- the excess is h^2 numerical dispersion, predicted +7.441 ppm at h/2.

Separation 22.324 ppm against a pre-declared 5 ppm band.

## Test

One solve at h/2: n_sub 12, h = 0.1333333 mm, 5,575,680 cells, 10,200 steps, PEC walls.
Wall time 19,724 s (nominal 20,315 s, 97 % of nominal, 3.4681e-07 s per cell-step), dump
499,644,339 bytes. No stall (STALL_eff 300 s, never tripped).

- reduce: `temp/box_width/dispersion/dispersion_nsub12_reduce.txt`
- solve log: `temp/box_width/dispersion/dispersion_nsub12_solve.log`

## Result

| quantity | this run (n_sub 12) | reference (n_sub 6) |
| --- | --- | --- |
| TEM beta vs k0 | +7.461 ppm | +28.672 ppm |
| alpha_lin | 0.000608 Np/m | 0.001430 Np/m |
| amp_taper | 0.031693 % | 0.090045 % |

## Verdict

distance |ppm - R1| = 22.304 ppm, |ppm - R2| = 0.020 ppm, band 5.000 ppm => **R2
QUARTERED**. The excess moves with h, therefore the +28.7 ppm reference is (mostly)
discretisation of the coarse cell, not a property of the box.

The settledness and budget gates of the solve passed (SETTLE verdict PASS, beta drift_rel
1.963e-06 against tol 0.01; budget PASS).

## Caveats

1. The 0.020 ppm distance is NOT a 0.020 ppm measurement. The run's own two half-windows
   disagree with each other by 5.714 ppm (+6.472 and +12.186), so the number is settled to
   a few ppm at best and carries a real drift. The defensible statement is: R2 is
   confirmed at the several-ppm level, and h^2 behaviour is separated from h-invariance by
   22 ppm, four times the band.
2. The h^2 ratio check: reference 28.672 / measured 7.461 = 3.843 against the ideal 4.0,
   i.e. 4.1 % off -- a third-order residue, consistent with the excess not being purely
   h^2.
3. ey_only_ppm = +7.072 versus full +7.461: the two estimators on this record differ by
   0.4 ppm.
4. Scope, as the run itself printed: PEC-walled box, one solve, one number. It separates
   'moves with h' from 'does not'; it cannot say which part of a fixed-box excess is
   physical, and it tests no absorber -- PML remains UNVALIDATED and UNFALSIFIED.
5. A settled number is not automatically a correct number: settledness, repeatability and
   estimator agreement are not accuracy.

## Raw solve lines

```
TEM tag=sub12 ppm=+7.461 half_first_ppm=+6.472 half_second_ppm=+12.186 drift_ppm=+5.714 ey_only_ppm=+7.072 alpha_tem=-1.824235e-06 alpha_se=1.600e-05 resid_mean=2.4791e-02
SETTLE alpha_lin=0.000608 alpha_lo=0.003802 alpha_hi=-0.002587 deficit_pct=0.063376 amp_taper_pct=0.031693 s_ratio=0.999366242 c1=-8.171954e-03 c2=5.915392e-02 db=-0.002753
MODEL tag=sub12 v=c0 kbin=4.000000 tau_steps=38.490..1455.622 ramp_done_n=6256 window_end_n=7499 settled_samples=1243
MODEL amp_taper_pct=7.821128 deficit_pct=15.030555 c2=-1.500699e+01 c1=1.785951e-01 amp_ratio=0.921788724 s_ratio=0.849694451 quad_resid_rms=2.529741e-03
```
