#!/usr/bin/env python3
"""probe_dispersion.py - post-processing measurement on the finished C9 V1 capture.

Reads tools/host/c9/out/pulse_pml_capture.npz READ-ONLY (no solver is imported,
no solve is run, nothing is written back) and prints:

  1. a header: npz array inventory, cap_names in order, station cells, dt, CELL;
  2. a transform self-check: the exact off-grid DTFT of the V_stn_18 column at the
     study's f0 against the complex number the study stored, with ratio and phase error;
  3. a frequency sweep (2.0 GHz to 11.5 GHz, 0.5 GHz steps) with three beta estimates
     per point - pair phase slopes, a least-squares phase fit, and the same fit after a
     Hann window - plus eps_eff = (c*beta/(2*pi*f))**2 - 1, and attenuation;
  4. two model fits to eps_eff(f): constant, and 1 + a*f**2;
  5. station amplitudes and the implied alpha at three frequencies;
  6. a cross-check of the 'rec' array against the four V_stn_ columns of 'cap'.

The script prints measurements and residuals only. It states no conclusion.
ASCII only. numpy only. python3 with numpy 2.5.4.
"""

# NOTE - SUPERSEDED PATH. The four-station global least-squares fit printed
# in section 5 (beta_glob, eps_glob, and the two model fits built on them)
# is NOT usable and must not be quoted. Its phase residuals form a pure
# linear ramp - 1.91, 1.95 and 1.96 degrees per cell at 6 GHz - which is
# one whole 2*pi redistributed over about 184 cells, i.e. a wrong unwrap
# branch. Use the pairwise columns (beta_42, beta_60, beta_80) from this
# script, or tools/host/c9/probe_spatial_profile.py, which reads the 406
# stored station phasors and settles the phase slope properly.

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
NPZ = os.path.join(HERE, "out", "pulse_pml_capture.npz")

CELL = 2.6666666666666667e-04      # m, frozen by the capture driver
C = 299792458.0                    # m/s
F0 = 6146493477.5326862            # Hz, study_f0 as stored in the artefact
STUDY_BETA = 129.80678390351662    # rad/m
STUDY_EPS_EFF = 1.0153636201915301
V_STN_18_STUDY = complex(-50886.19744092255, 127881.91296099631)

F_LO, F_HI, F_STEP = 2.0e9, 11.5e9, 0.5e9
AMBIG_DEG = 170.0                  # |wrapped pair phase| above this is flagged AMBIGUOUS
XFLAG_REL = 0.20                   # pair beta differing from the 42-cell anchor by this much


def dtft(x, f, dt):
    """X(f) = sum_n x[n] * exp(-2j*pi*f*n*dt). Off-grid by construction."""
    n = np.arange(x.size, dtype=np.float64)
    return complex(np.exp(-2j * np.pi * f * n * dt) @ x)


def wrap(a):
    """Wrap an angle in radians to (-pi, pi]."""
    return (a + np.pi) % (2.0 * np.pi) - np.pi


def unwrap_to(ph, x, beta_anchor):
    """Add 2*pi multiples to ph so each value sits nearest the anchor-wave prediction.

    The anchor wave is ph[0] - beta_anchor*(x - x[0]); the 42-cell baseline is the
    shortest one and is the only one that stays unambiguous across this band.
    """
    pred = ph[0] - beta_anchor * (x - x[0])
    k = np.round((pred - ph) / (2.0 * np.pi))
    return ph + 2.0 * np.pi * k


def main():
    if not os.path.exists(NPZ):
        print("MISSING ARTEFACT: %s" % NPZ)
        return 2

    z = np.load(NPZ, allow_pickle=False)
    names = [str(s) for s in z["cap_names"]]
    cap = np.asarray(z["cap"], dtype=np.float64)
    rec = np.asarray(z["rec"], dtype=np.float64)
    dt = float(z["dt"])
    cells = [int(v) for v in np.asarray(z["station_cells"]).ravel()]

    print("=" * 108)
    print("HEADER")
    print("=" * 108)
    print("npz                     : %s" % NPZ)
    print("arrays in npz           : %d" % len(z.files))
    print("cap                     : shape %s dtype %s" % (cap.shape, cap.dtype))
    print("rec                     : shape %s dtype %s" % (rec.shape, rec.dtype))
    print("dt                      : %.17g s" % dt)
    print("station_cells           : %s" % cells)
    print("CELL                    : %.17g m" % CELL)
    print("c                       : %.17g m/s" % C)
    print("f0 (stored study_f0)    : %.17g Hz" % F0)
    print("nsteps (cap rows)       : %d" % cap.shape[0])
    print("cap_names (%d):" % len(names))
    for i, nm in enumerate(names):
        print("   [%2d] %s" % (i, nm))

    # ---- identify columns by name ------------------------------------------------
    v_stn = [nm for nm in names if nm.startswith("V_stn_")]
    i_stn = [nm for nm in names if nm.startswith("I_stn_")]
    v_port = [nm for nm in names if nm == "V_port"]
    ground = [nm for nm in names if ("ground" in nm.lower()) or ("gnd" in nm.lower())]
    print("")
    print("name pattern check      : %d 'V_stn_*', %d 'I_stn_*', %d 'V_port', %d containing 'gnd' or 'ground'"
          % (len(v_stn), len(i_stn), len(v_port), len(ground)))
    if len(v_stn) != 4 or len(i_stn) != 4 or len(v_port) != 1 or len(ground) != 2:
        print("NAME PATTERN DIFFERS FROM THE EXPECTED 4/4/1/2 - stopping rather than guessing.")
        print("  V_stn_*  : %s" % v_stn)
        print("  I_stn_*  : %s" % i_stn)
        print("  V_port   : %s" % v_port)
        print("  gnd/grnd : %s" % ground)
        return 3

    # order the V_stn columns by the station cell index parsed from the name,
    # and cross-check that set against station_cells from the artefact.
    v_cols = sorted(v_stn, key=lambda nm: int(nm.split("_")[-1]))
    v_cells = [int(nm.split("_")[-1]) for nm in v_cols]
    print("V_stn columns by name   : %s" % v_cols)
    print("cells parsed from names : %s" % v_cells)
    print("station_cells cross-chk : %s (match %s)"
          % (cells, sorted(v_cells) == sorted(cells)))
    if sorted(v_cells) != sorted(cells):
        print("STATION CELL LIST AND COLUMN NAMES DISAGREE - stopping.")
        return 4
    x = np.array([c_ * CELL for c_ in v_cells], dtype=np.float64)
    icol = [names.index(nm) for nm in v_cols]
    print("station x (m)           : %s" % " ".join("%.10g" % v for v in x))

    # ---- 3. transform self-check -------------------------------------------------
    print("")
    print("=" * 108)
    print("TRANSFORM SELF-CHECK - exact off-grid DTFT at f0 against the stored study value")
    print("=" * 108)
    v_chk = dtft(cap[:, icol[0]], F0, dt)
    ratio = v_chk / V_STN_18_STUDY
    print("column                  : %s" % v_cols[0])
    print("DTFT at f0              : %.17g %+.17gj" % (v_chk.real, v_chk.imag))
    print("stored study value      : %.17g %+.17gj" % (V_STN_18_STUDY.real, V_STN_18_STUDY.imag))
    print("|DTFT|                  : %.17g" % abs(v_chk))
    print("|stored|                : %.17g" % abs(V_STN_18_STUDY))
    print("ratio                   : %.17g %+.17gj" % (ratio.real, ratio.imag))
    print("|ratio| - 1             : %+.3e" % (abs(ratio) - 1.0))
    print("phase error             : %+.6e deg" % np.degrees(np.angle(ratio)))
    if abs(abs(ratio) - 1.0) > 1e-6:
        print("|ratio| - 1 exceeds the 1e-6 tolerance - stopping; nothing below is reported.")
        return 5
    print("tolerance               : 1e-06 ; |ratio| - 1 = %.3e (< 1e-06 is %s)"
          % (abs(ratio) - 1.0, abs(abs(ratio) - 1.0) < 1e-6))

    # ---- 4/5/6. frequency sweep --------------------------------------------------
    nwin = cap.shape[0]
    hann = 0.5 - 0.5 * np.cos(2.0 * np.pi * np.arange(nwin) / (nwin - 1))

    npts = int(round((F_HI - F_LO) / F_STEP)) + 1
    freqs = F_LO + F_STEP * np.arange(npts, dtype=np.float64)

    rows = []
    for f in freqs:
        V = np.array([dtft(cap[:, j], f, dt) for j in icol])
        Vh = np.array([dtft(cap[:, j] * hann, f, dt) for j in icol])
        ph = np.angle(V)
        phh = np.angle(Vh)

        flags = []
        beta_pair = []
        for i in range(3):
            dx = x[i + 1] - x[i]
            dphi = wrap(ph[i + 1] - ph[i])
            beta_pair.append(-dphi / dx)
            if abs(np.degrees(dphi)) > AMBIG_DEG:
                flags.append("A%d" % v_cells[i + 1])

        anchor = beta_pair[0]
        for i in range(1, 3):
            if anchor != 0.0 and abs(beta_pair[i] - anchor) > XFLAG_REL * abs(anchor):
                flags.append("X%d" % v_cells[i + 1])

        unw = unwrap_to(ph, x, anchor)
        slope, _ = np.polyfit(x, unw, 1)
        beta_glob = -slope
        resid = unw - (slope * x + np.polyval(np.polyfit(x, unw, 1), x))

        unw_h = unwrap_to(phh, x, anchor)
        slope_h, _ = np.polyfit(x, unw_h, 1)
        beta_hann = -slope_h
        resid_h = unw_h - (slope_h * x + np.polyval(np.polyfit(x, unw_h, 1), x))

        eps = (C * beta_glob / (2.0 * np.pi * f)) ** 2
        lnmag = np.log(np.abs(V))
        al, _ = np.polyfit(x, lnmag, 1)
        alpha = -al

        rows.append(dict(f=f, beta_pair=beta_pair, beta_glob=beta_glob, beta_hann=beta_hann,
                         eps=eps, alpha=alpha, flags=flags, resid=resid, resid_h=resid_h,
                         mag=np.abs(V)))

    print("")
    print("=" * 108)
    print("FREQUENCY SWEEP - beta three ways, eps_eff = (c*beta/(2*pi*f))**2, attenuation")
    print("  beta_42/60/80 = pair phase slope over (60,18)/(120,60)/(200,120), sign convention")
    print("                  dtheta/dx = -beta (outgoing wave exp(-j*beta*x))")
    print("  beta_global   = least-squares straight line through all four station phases,")
    print("                  unwrapped against the 42-cell anchor")
    print("  beta_hann     = the same fit with a Hann window over the time axis before the DTFT")
    print("  alpha_per_m   = -slope of ln|V| against x, all four stations")
    print("  flags         : A### = |wrapped pair phase| > %.0f deg (AMBIGUOUS);" % AMBIG_DEG)
    print("                  X### = that pair's beta differs from the 42-cell anchor by > %.0f%%" % (100 * XFLAG_REL))
    print("=" * 108)
    print("%6s %10s %10s %10s %10s %10s %12s %12s %12s  %s"
          % ("f_GHz", "beta_42", "beta_60", "beta_80", "beta_glob", "beta_hann",
             "eps_glob", "eps_glob-1", "alpha_1/m", "flags"))
    print("-" * 108)
    for r in rows:
        print("%6.2f %10.4f %10.4f %10.4f %10.4f %10.4f %12.8f %+12.4e %+12.4e  %s"
              % (r["f"] / 1e9, r["beta_pair"][0], r["beta_pair"][1], r["beta_pair"][2],
                 r["beta_glob"], r["beta_hann"], r["eps"], r["eps"] - 1.0, r["alpha"],
                 ",".join(r["flags"]) if r["flags"] else "-"))
    print("-" * 108)
    print("beta units rad/m, alpha units 1/m.")

    print("")
    print("global-fit phase residuals at the four stations (deg), and their rms:")
    for r in rows:
        print("  f=%5.2f GHz  18:%+8.3f  60:%+8.3f  120:%+8.3f  200:%+8.3f   rms %7.3f   hann rms %7.3f"
              % (r["f"] / 1e9, np.degrees(r["resid"][0]), np.degrees(r["resid"][1]),
                 np.degrees(r["resid"][2]), np.degrees(r["resid"][3]),
                 np.degrees(np.sqrt(np.mean(r["resid"] ** 2))),
                 np.degrees(np.sqrt(np.mean(r["resid_h"] ** 2)))))

    print("")
    print("anchor-wave sign/magnitude at the low end (beta_42, rad/m) for reference:")
    print("  f=%.2f GHz beta_42=%.6f ; vacuum beta=%.6f ; ratio=%.6f"
          % (rows[0]["f"] / 1e9, rows[0]["beta_pair"][0],
             2.0 * np.pi * rows[0]["f"] / C, rows[0]["beta_pair"][0] / (2.0 * np.pi * rows[0]["f"] / C)))

    # ---- 7. model fits -----------------------------------------------------------
    usable = [r for r in rows if not r["flags"]]
    dropped = [r for r in rows if r["flags"]]
    fx = np.array([r["f"] for r in usable])
    ey = np.array([r["eps"] for r in usable])

    print("")
    print("=" * 108)
    print("MODEL FITS TO eps_eff(f)  (fit target: eps_eff from beta_global)")
    print("=" * 108)
    print("points in sweep         : %d  (%.2f .. %.2f GHz)" % (len(rows), rows[0]["f"] / 1e9, rows[-1]["f"] / 1e9))
    print("points used in fits     : %d" % len(usable))
    if dropped:
        print("points excluded         : %d, flagged AMBIGUOUS or pair-inconsistent:" % len(dropped))
        for r in dropped:
            print("   f=%.2f GHz  flags=%s" % (r["f"] / 1e9, ",".join(r["flags"])))
    else:
        print("points excluded         : none (no flag raised anywhere in the sweep)")

    if len(usable) < 3:
        print("TOO FEW USABLE POINTS FOR THE FITS - reporting the per-frequency numbers only.")
        return 6

    c0 = float(np.mean(ey))
    resA = ey - c0
    rmsA = float(np.sqrt(np.mean(resA ** 2)))

    f2 = fx ** 2
    a = float(np.sum(f2 * (ey - 1.0)) / np.sum(f2 ** 2))
    resB = ey - (1.0 + a * f2)
    rmsB = float(np.sqrt(np.mean(resB ** 2)))

    print("")
    print("model A: eps_eff = C0                       (one parameter, frequency-flat)")
    print("  C0                    = %.10f" % c0)
    print("  RMS residual          = %.6e  (in eps units)" % rmsA)
    print("  max |residual|        = %.6e  at f = %.2f GHz"
          % (np.max(np.abs(resA)), fx[int(np.argmax(np.abs(resA)))] / 1e9))
    print("")
    print("model B: eps_eff = 1 + a*f^2                (one parameter, f^2 rise)")
    print("  a                     = %+.6e  1/Hz^2" % a)
    print("  a in 1/GHz^2          = %+.6e" % (a * 1e18))
    print("  RMS residual          = %.6e  (in eps units)" % rmsB)
    print("  max |residual|        = %.6e  at f = %.2f GHz"
          % (np.max(np.abs(resB)), fx[int(np.argmax(np.abs(resB)))] / 1e9))
    print("")
    print("  rms_A / rms_B         = %.6f" % (rmsA / rmsB))
    if rmsB < rmsA:
        print("  smaller residual      : model B, by a factor %.6f" % (rmsA / rmsB))
    else:
        print("  smaller residual      : model A, by a factor %.6f" % (rmsB / rmsA))
    print("")
    print("  eps_eff at the lowest usable f (%.2f GHz) = %.10f  (deviation %+.6e)"
          % (fx[0] / 1e9, ey[0], ey[0] - 1.0))
    print("  eps_eff at the highest usable f (%.2f GHz) = %.10f  (deviation %+.6e)"
          % (fx[-1] / 1e9, ey[-1], ey[-1] - 1.0))
    print("  eps_eff spread over the usable band       = %+.6e (max - min)"
          % (float(np.max(ey)) - float(np.min(ey))))
    print("  for context: the stored study value is eps_eff = %.10f, i.e. %+.6e"
          % (STUDY_EPS_EFF, STUDY_EPS_EFF - 1.0))
    print("  and beta(f0) implied by that stored value = %.10f rad/m against stored %.10f"
          % (2.0 * np.pi * F0 / C * np.sqrt(STUDY_EPS_EFF), STUDY_BETA))
    print("  beta_glob at f0 (interpolated not attempted; nearest sweep point %.2f GHz) = %.10f"
          % (min(freqs, key=lambda v: abs(v - F0)) / 1e9,
             [r["beta_glob"] for r in rows if r["f"] == min(freqs, key=lambda v: abs(v - F0))][0]))

    # ---- 8. amplitude / attenuation table ----------------------------------------
    print("")
    print("=" * 108)
    print("STATION AMPLITUDES AND ATTENUATION at three frequencies")
    print("=" * 108)
    print("%10s %14s %14s %14s %14s %12s %10s"
          % ("f_GHz", "|V|_18", "|V|_60", "|V|_120", "|V|_200", "alpha_1/m", "lnrms"))
    print("-" * 108)
    for ff in (F0, 6.0e9, 10.0e9):
        V = np.array([dtft(cap[:, j], ff, dt) for j in icol])
        mag = np.abs(V)
        lnm = np.log(mag)
        al, ic = np.polyfit(x, lnm, 1)
        rl = lnm - (al * x + ic)
        print("%10.4f %14.7e %14.7e %14.7e %14.7e %12.5e %10.3e"
              % (ff / 1e9, mag[0], mag[1], mag[2], mag[3], -al,
                 np.sqrt(np.mean(rl ** 2))))
    print("-" * 108)
    print("alpha = -slope of ln|V| against x over all four stations; lnrms = rms residual of that line.")
    print("|V| is the unnormalised DTFT magnitude (arbitrary units, same for all rows).")

    # ---- 9. rec cross-check ------------------------------------------------------
    print("")
    print("=" * 108)
    print("'rec' CROSS-CHECK AGAINST THE V_stn COLUMNS OF 'cap'")
    print("=" * 108)
    print("rec dtype/shape         : %s %s" % (rec.dtype, rec.shape))
    if rec.shape[0] != cap.shape[0] or rec.shape[1] != len(v_cols):
        print("rec shape does not match (nsteps, 4) - reporting the max abs difference per available column")
    for i in range(min(rec.shape[1], len(v_cols))):
        d = np.max(np.abs(rec[:, i] - cap[:, icol[i]]))
        eq = bool(np.array_equal(rec[:, i], cap[:, icol[i]]))
        print("  rec[:,%d] vs cap[:,%2d] (%s): max|diff| = %.17g  exact = %s"
              % (i, icol[i], v_cols[i], d, eq))
    print("  column order assumed by name: %s" % v_cols)

    print("")
    print("END OF MEASUREMENTS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
