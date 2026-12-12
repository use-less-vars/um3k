# mode2d box-mode convergence -- two-axis study

generated: 2026-12-12T16:15:31Z UTC by tools/host/mode_convergence/run_mode_convergence.py

planned cases: 22   on disk: 22   ok: 22   error: 0   skipped(budget): 0

fixed physics: eps_r = 4.4, substrate = 1.6 mm, strip = 3.2 mm, f = 6 GHz

case key: `<closure>__W<box width>mm_H<box height>mm_dx<cell>mm`

## all cases

| key | status | n_dof | n_pec | beta [rad/m] | eps_eff | resid | \|curl\| | qf sub_in/sub_out/air_in/air_out | eps_w | gap % | wall s | peak RSS MB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| open__W12.8mm_H4.0mm_dx0.2mm | ok | 5127 | 80 | 240.619590 | 3.661349 | 8.70e-19 | 589.41 | - / - / - / - | 4.1969 | -12.8 | 507.0 | 1006 |
| open__W12.8mm_H4.0mm_dx0.4mm | ok | 1283 | 40 | 241.276270 | 3.681361 | 2.04e-18 | 584.99 | - / - / - / - | 4.2173 | -12.7 | 14.2 | 136 |
| open__W12.8mm_H5.6mm_dx0.4mm | ok | 1803 | 40 | 240.116826 | 3.646065 | 2.10e-18 | 720.30 | - / - / - / - | 4.2043 | -13.3 | 23.6 | 202 |
| open__W12.8mm_H7.2mm_dx0.4mm | ok | 2323 | 40 | 239.931241 | 3.640431 | 1.86e-18 | 755.84 | - / - / - / - | 4.2017 | -13.4 | 50.8 | 270 |
| open__W12.8mm_H8.8mm_dx0.4mm | ok | 2843 | 40 | 239.911186 | 3.639822 | 1.44e-18 | 763.45 | - / - / - / - | 4.2009 | -13.4 | 91.0 | 357 |
| open__W16.0mm_H4.0mm_dx0.4mm | ok | 1603 | 48 | 240.430117 | 3.655585 | 1.92e-18 | 704.51 | - / - / - / - | 4.2155 | -13.3 | 16.7 | 156 |
| open__W19.2mm_H4.0mm_dx0.4mm | ok | 1923 | 56 | 240.203541 | 3.648699 | 1.90e-18 | 753.92 | - / - / - / - | 4.2156 | -13.4 | 35.0 | 202 |
| open__W6.4mm_H4.0mm_dx0.2mm | ok | 2567 | 48 | 252.270266 | 4.024494 | 1.09e-18 | 92.77 | - / - / - / - | 4.2857 | -6.1 | 63.3 | 357 |
| open__W6.4mm_H4.0mm_dx0.4mm | ok | 643 | 24 | 253.211135 | 4.054570 | 2.53e-18 | 83.43 | - / - / - / - | 4.3058 | -5.8 | 0.8 | 70 |
| open__W9.6mm_H4.0mm_dx0.2mm | ok | 3847 | 64 | 243.493734 | 3.749339 | 7.56e-19 | 366.43 | - / - / - / - | 4.2116 | -11.0 | 216.9 | 607 |
| open__W9.6mm_H4.0mm_dx0.4mm | ok | 963 | 32 | 244.256388 | 3.772863 | 1.42e-18 | 356.65 | - / - / - / - | 4.2325 | -10.9 | 2.9 | 91 |
| pec_box__W12.8mm_H4.0mm_dx0.2mm | ok | 4920 | 184 | 227.516453 | 3.273443 | 2.88e-18 | 4043.07 | - / - / - / - | 4.1621 | -21.4 | 430.5 | 1006 |
| pec_box__W12.8mm_H4.0mm_dx0.4mm | ok | 1180 | 92 | 227.921857 | 3.285119 | 5.46e-18 | 4124.78 | - / - / - / - | 4.1817 | -21.4 | 5.7 | 1006 |
| pec_box__W12.8mm_H5.6mm_dx0.4mm | ok | 1684 | 100 | 232.132941 | 3.407632 | 6.19e-18 | 3062.43 | - / - / - / - | 4.1973 | -18.8 | 19.0 | 1006 |
| pec_box__W12.8mm_H7.2mm_dx0.4mm | ok | 2188 | 108 | 233.432971 | 3.445907 | 4.03e-18 | 2613.64 | - / - / - / - | 4.1991 | -17.9 | 40.2 | 1006 |
| pec_box__W12.8mm_H8.8mm_dx0.4mm | ok | 2692 | 116 | 233.881712 | 3.459168 | 3.68e-18 | 2417.24 | - / - / - / - | 4.1989 | -17.6 | 73.8 | 1006 |
| pec_box__W16.0mm_H4.0mm_dx0.4mm | ok | 1484 | 108 | 230.169817 | 3.350240 | 3.86e-18 | 4089.02 | - / - / - / - | 4.1964 | -20.2 | 12.4 | 1006 |
| pec_box__W19.2mm_H4.0mm_dx0.4mm | ok | 1788 | 124 | 231.496859 | 3.388983 | 3.34e-18 | 3819.09 | - / - / - / - | 4.1979 | -19.3 | 23.4 | 1006 |
| pec_box__W6.4mm_H4.0mm_dx0.2mm | ok | 2424 | 120 | 218.039324 | 3.006414 | 2.29e-17 | 1931.10 | - / - / - / - | 4.0189 | -25.2 | 52.7 | 1006 |
| pec_box__W6.4mm_H4.0mm_dx0.4mm | ok | 572 | 60 | 218.105389 | 3.008236 | 4.95e-17 | 1940.41 | - / - / - / - | 4.0378 | -25.5 | 0.6 | 1006 |
| pec_box__W9.6mm_H4.0mm_dx0.2mm | ok | 3672 | 152 | 223.955710 | 3.171783 | 5.09e-18 | 3448.95 | - / - / - / - | 4.1183 | -23.0 | 179.8 | 1006 |
| pec_box__W9.6mm_H4.0mm_dx0.4mm | ok | 876 | 76 | 224.237549 | 3.179771 | 1.03e-17 | 3509.96 | - / - / - / - | 4.1368 | -23.1 | 2.0 | 1006 |

`beta` in rad/m.  `resid` is the relative residual of the chosen candidate.  `qf` are the four region energy fractions (substrate/air x under/outside the strip) and `eps_w` is the energy-weighted permittivity they imply; `gap %` = eps_eff/eps_w - 1, i.e. how far the modal eps_eff sits below eps_w because part of the energy sits in air.

`peak RSS MB` is ru_maxrss of the driving process: a HIGH-WATER MARK, monotonically non-decreasing, so it over-states every case after the largest one seen so far.  `n_dof` is the value the solver itself reports, never a count derived here.

## convergence

Points on each axis are equally spaced (W: 3.2 mm, H: 1.6 mm, dx: a factor 2), so the last three also give an Aitken extrapolation of the limit and a ratio of successive changes.

### closure = `open`

**box width W [mm]** (H = 4.0 mm, dx = 0.4 mm)

| box w mm | n_dof | beta [rad/m] | d beta / beta | eps_eff | d eps_eff / eps_eff |
|---|---|---|---|---|---|
| 6.4 | 643 | 253.211135 | - | 4.054570 | - |
| 9.6 | 963 | 244.256388 | -3.54e-02 | 3.772863 | -6.95e-02 |
| 12.8 | 1283 | 241.276270 | -1.22e-02 | 3.681361 | -2.43e-02 |
| 16.0 | 1603 | 240.430117 | -3.51e-03 | 3.655585 | -7.00e-03 |
| 19.2 | 1923 | 240.203541 | -9.42e-04 | 3.648699 | -1.88e-03 |

last box w mm |d beta/beta| = 9.42e-04; successive |d beta| ratio = 0.27 (monotone, shrinking); beta limit ~ 240.120364 (last point 240.203541, Aitken); eps_eff limit ~ 3.646168 (last point 3.648699, Aitken)

**box height H [mm]** (W = 12.8 mm, dx = 0.4 mm)

| box h mm | n_dof | beta [rad/m] | d beta / beta | eps_eff | d eps_eff / eps_eff |
|---|---|---|---|---|---|
| 4.0 | 1283 | 241.276270 | - | 3.681361 | - |
| 5.6 | 1803 | 240.116826 | -4.81e-03 | 3.646065 | -9.59e-03 |
| 7.2 | 2323 | 239.931241 | -7.73e-04 | 3.640431 | -1.55e-03 |
| 8.8 | 2843 | 239.911186 | -8.36e-05 | 3.639822 | -1.67e-04 |

last box h mm |d beta/beta| = 8.36e-05; successive |d beta| ratio = 0.11 (monotone, shrinking); beta limit ~ 239.908755 (last point 239.911186, Aitken); eps_eff limit ~ 3.639748 (last point 3.639822, Aitken)

**mesh refinement dx [mm]** (W = 12.8 mm, H = 4.0 mm)

| dx [mm] | n_dof | beta [rad/m] | d beta / beta | eps_eff | d eps_eff / eps_eff |
|---|---|---|---|---|---|
| 0.4 | 1283 | 241.276270 | - | 3.681361 | - |
| 0.2 | 5127 | 240.619590 | -2.72e-03 | 3.661349 | -5.44e-03 |

beta moves by -2.72e-03 going dx 0.4 -> 0.2 mm.
An observed order needs THREE cell sizes (p = log2(d1/d2)); with two, only this difference is meaningful, so no order is claimed.

### closure = `pec_box`

**box width W [mm]** (H = 4.0 mm, dx = 0.4 mm)

| box w mm | n_dof | beta [rad/m] | d beta / beta | eps_eff | d eps_eff / eps_eff |
|---|---|---|---|---|---|
| 6.4 | 572 | 218.105389 | - | 3.008236 | - |
| 9.6 | 876 | 224.237549 | +2.81e-02 | 3.179771 | +5.70e-02 |
| 12.8 | 1180 | 227.921857 | +1.64e-02 | 3.285119 | +3.31e-02 |
| 16.0 | 1484 | 230.169817 | +9.86e-03 | 3.350240 | +1.98e-02 |
| 19.2 | 1788 | 231.496859 | +5.77e-03 | 3.388983 | +1.16e-02 |

last box w mm |d beta/beta| = 5.77e-03; successive |d beta| ratio = 0.58 (monotone, shrinking); beta limit ~ 233.374938 (last point 231.496859, Aitken); eps_eff limit ~ 3.443860 (last point 3.388983, Aitken)

**box height H [mm]** (W = 12.8 mm, dx = 0.4 mm)

| box h mm | n_dof | beta [rad/m] | d beta / beta | eps_eff | d eps_eff / eps_eff |
|---|---|---|---|---|---|
| 4.0 | 1180 | 227.921857 | - | 3.285119 | - |
| 5.6 | 1684 | 232.132941 | +1.85e-02 | 3.407632 | +3.73e-02 |
| 7.2 | 2188 | 233.432971 | +5.60e-03 | 3.445907 | +1.12e-02 |
| 8.8 | 2692 | 233.881712 | +1.92e-03 | 3.459168 | +3.85e-03 |

last box h mm |d beta/beta| = 1.92e-03; successive |d beta| ratio = 0.34 (monotone, shrinking); beta limit ~ 234.116703 (last point 233.881712, Aitken); eps_eff limit ~ 3.466107 (last point 3.459168, Aitken)

**mesh refinement dx [mm]** (W = 12.8 mm, H = 4.0 mm)

| dx [mm] | n_dof | beta [rad/m] | d beta / beta | eps_eff | d eps_eff / eps_eff |
|---|---|---|---|---|---|
| 0.4 | 1180 | 227.921857 | - | 3.285119 | - |
| 0.2 | 4920 | 227.516453 | -1.78e-03 | 3.273443 | -3.55e-03 |

beta moves by -1.78e-03 going dx 0.4 -> 0.2 mm.
An observed order needs THREE cell sizes (p = log2(d1/d2)); with two, only this difference is meaningful, so no order is claimed.

