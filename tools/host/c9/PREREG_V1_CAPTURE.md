# PREREG — C9/V1: raw port-source capture (instrument data, no verdict)

Status: FROZEN BEFORE RESULTS. The sha256 of this file is recorded in the run
json and in the commit message that adds it. Any later edit must be declared
and dated here, and makes any run taken after it non-prospective.

This file governs WHAT IS CAPTURED. It deliberately freezes no analysis gate:
the estimator set is a theory question reserved to the TE engineer (section 9).
The raw capture is analysis-agnostic and is the expensive, non-repeatable part.

## 1. Purpose

Capture the raw terminal data from which the characteristic impedance Z0(f) of
the legacy (v1) port source can be established across the pulse band, at the
port plane and at the four stations, in the PML-arm geometry.

This is INSTRUMENT CALIBRATION. It is not a C9 verdict and it measures no
reflection coefficient.

## 2. Why capture is separated from analysis

`docs/design/port_termination_design_note.md` section 5 makes Z0 the
prerequisite of R_src, because terminating first would make the measurement
circular. But the estimator definitions in that section are not gate-ready as
written (section 9 below). Capturing the raw record first means the theory can
be settled without paying for a second solve.

## 3. Fixed configuration

Geometry and numerics are those of `tools/host/pulse-reflection/run_pulse.py`:

    NX, NY, NZ      = 440, 60, 33
    N_PML           = 6
    N_SUB           = 6
    N_STRIP         = 12
    IX_PORT         = 7
    CELL            = 2.6666666666666667e-04 m
    DT_FROZEN       = 5.084199652082656e-13 s
    NSTEPS          = 3200
    F_PULSE         = 5.83e9 Hz
    STATIONS (cell) = 18, 60, 120, 200
    arm             = pml  (both xmin and xmax absorbing)

The `pecref` arm is NOT part of V1. The source is the legacy lumped soft
current with the mode-weighted `launch_profile`, unchanged. No termination, no
loads, no `z_eff_requested`: this is the v1 source exactly as it stands today.

## 4. What is captured per step, and why each column exists

An 11-column float64 array `cap` of shape `(nsteps, 11)`. Row index is the
absolute step `n`, so time is `t = n * dt` with no offset. The expressions are
transcribed verbatim from the study's own per-step signal vector,
`emfit/studies.py:4068-4085`, so the capture measures exactly what the study's
own estimators measure:

    col 0..n_stations-1 (= 0..3)
        station voltages: edge_path_voltage(stepper.e, columns[i])
        columns[i] = column_path(cc, STATION_CELLS[i], j_centre, 0, k_strip)
    col 4
        port voltage:      edge_path_voltage(stepper.e, port_column)
    col 5
        i_ground_full:     plate_current(stepper.h, cc, ix_port, 0)
    col 6
        i_ground_trunc:    plate_current(stepper.h, cc, ix_port, 0, y_extent=y_half)
    col 7..10
        station currents:  0.5 * ( plate_current(stepper.h, cc, ix-1, 0, y_extent=y_half)
                                 + plate_current(stepper.h, cc, ix,   0, y_extent=y_half) )

The node average in cols 7..10 is not cosmetic: `emfit/studies.py:4074-4081`
records that without it the station current carries `beta*cell/2` of spurious
phase, about 2.7 degrees. Sign conventions belong to the analysis, not to the
capture; any negation needed to form an impedance must be stated there.

Rows for steps below `n_open` are not filled by the study (the `n < n_open`
skip precedes the write), so they remain zero. On this path `n_warm = 0` and
the default `n_guard = 0`, so `n_open = 0`; `n_open` is nevertheless recorded
with the data so an off-line reader never has to assume it.

## 5. What is captured alongside, from the study's own return value

The driver retains the `MicrostripWave` result and stores, with the capture:

    nsteps, dt, n_open, n_stations, STATION_CELLS, ix_port, j_centre, k_strip,
    y_half, band_lo, band_hi, n_bins, and the column-name list of `cap`;
    study_f0, study_beta, study_eps_eff;
    study_v_stations, study_i_stations, study_v_port, study_i_ground_truncated;
    study_z0, study_station_fit_z0, study_station_fit_sigma;
    study_station_fit_formed (bool — the fit degrades blankly on failure,
    emfit/studies.py:4422-4432, so its presence must not be inferred from NaN);
    capture_geometry_agree (bool, see section 7).

Rationale: these are what the mature single-bin estimators already produce
(`fit_station_impedance`, `emfit/ports.py:1429`; `power_current_check`,
`emfit/ports.py:1737`). They cost nothing to store and they make a hard
cross-check possible later: an offline DFT of `cap` at `study_f0` must
reproduce `study_v_stations`, `study_i_stations`, `study_v_port` and
`study_i_ground_truncated`. If it does not, the capture is not measuring what
the study measures, and any conclusion drawn from it is void.

## 6. Frequency grid recorded with the data

`band_lo`, `band_hi`, `n_bins` as the study's own defaults
(`MS_BAND_LO_GHZ`, `MS_BAND_HI_GHZ`, `MS_N_BINS = 25`,
`emfit/studies.py:1239`), read from the module at run time. They are stored
with the capture and never hardcoded in the tool.

## 7. Data-independent facts frozen now

Analytic parallel-plate upper bound, frozen:

    E3 = (d/w) * eta0 / sqrt(eps_eff)
       = (1.6e-3 / 3.2e-3) * 376.730313668 / sqrt(3.425216)
       = 0.5 * 376.730313668 / 1.8507337
       = 101.78 ohm

It omits fringing and therefore bounds Z0 from ABOVE only. A measured Z0 below
E3 is expected and is reported as fringing; it is never evidence against the
measurement.
The inputs are d = 1.6e-3 m (substrate thickness, n_sub*CELL), w = 3.2e-3 m
(strip width, n_strip*CELL), so d/w = 0.5 exactly, and eps_eff = 3.425216
with sqrt(eps_eff) = 1.8507337, as frozen in
docs/design/port_termination_design_note.md:557-562.

Convention self-test, frozen, data-independent: synthetic `I(f) = 1` and
`V(f) = Z0 * I(f)` at a known Z0, evaluated under two independent amplitude
scale factors (1 and 2), must return Z0 under both. A result of 2*Z0 or Z0/2
is a convention bug and aborts before any capture is read.

Geometry agreement: `y_half`, `ix_port`, `k_strip` and `j_centre` are derived
before the solve (the capture needs them per step) and are then checked against
the values the study returns in `result.geometry` (`emfit/studies.py:4819-4822`)
with `math.isclose(rel_tol=1e-12)`. The result is stored as
`capture_geometry_agree`. A `False` is a hard invalidator and the run must say
so loudly: it means the captured quantities are referred to a different plane
or extent than the study's own estimators use.

## 8. Outcome states for the capture

    CAPTURED   `cap` and the study return values are present and finite, all
               NSTEPS rows were taken, and capture_geometry_agree is True.
    PARTIAL    fewer than NSTEPS rows were taken (interrupted run).
    FAILED     the solve raised, or the capture is absent or short enough that
               no analysis can run, or capture_geometry_agree is False.

No impedance state is claimed here. Measured / Upper-bounded / Unresolved /
Failed are reserved for the analysis prereg.

## 9. Why no analysis gate is frozen here (declared, not hidden)

`E1 = V/I` and `E2 = 2P/|I|^2` (which `emfit/ports.py:1737-1789` implements as
`Re(V I*)/|I|^2`, i.e. WITHOUT the 1/2 its docstring quotes) agree with each
other only when the field at the measurement plane is a single travelling
wave. With the legacy source unterminated, `V = a + b` and `I = (a-b)/Z0`, so

    |E1| = Z0 * |1+G| / |1-G|
    E2/Z0 = (1 - |G|^2) / |1-G|^2

For real G these coincide. For complex G they do not. Writing `G = rho e^{i
theta}`,

    |E1| / E2 = sqrt( (1+rho^2)^2 - 4 rho^2 cos^2(theta) ) / (1 - rho^2)

At `rho = 0.766` (the measured lower bound of the echo ratio at cell 200) this
is 1.000 at `theta = 0`, 1.060 at `theta = 0.095` rad, and 3.84 at
`theta = 90 deg`. The measured echo train implies a reflector near cell 1.45,
i.e. a launch-end plane offset `d = 1.45 * CELL = 3.867e-4 m`, so
`theta = 2*beta*d = 0.0952` rad at `BETA_CW = 123.0633 rad/m`, and `theta` grows
in proportion to frequency across the band. A flat `within 5% across the band`
test is therefore not a pure convention test: it also fails whenever `theta`
grows, which is instrument physics and not a bug.

Two exits, both a theory decision:

  (i)  time-window the record at each station to the incident pulse, so that
       `b = 0` locally and E1 and E2 agree by construction; or
  (ii) use the two-wave estimator that separates `a` and `b`
       (`fit_station_impedance`) and quote its own uncertainty.

This file does not choose between them. The capture as specified supports both.

## 10. Limitations, declared in advance

- One geometry, one material, one pulse, one run. No frequency extrapolation.
- Mid-solve restart is NOT available on the pulse path: `emfit/studies.py:3897
  -3903` refuses a checkpoint resume when `history is not None`, precisely
  because `history` is indexed by absolute step. A crash costs one full
  3200-step solve. The shell therefore provides stage-level restart only: a
  completed capture is never re-solved.
- The capture is the study's quantities, not an independent instrument. E1 and
  E2 share the same current measurement, so their agreement is necessary and
  not sufficient. E3 is the only independent check and it is one-sided.
- No statement about `|Gamma_src|` follows from this capture alone.
