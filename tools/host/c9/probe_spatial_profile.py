#!/usr/bin/env python3
# Spatial profile of the stored f0 phasor at every one of the 406 consecutive
# station cells in tools/host/c9/out/pulse_pml_capture.npz.
# Single frequency (f0) only - no sweep.  No solver, no re-run of anything.
# The npz is opened read-only.  Prints measurements, residuals and booleans.
#
# Outgoing-wave convention: phase decreases with x, so beta = -d(phi)/dx.

import numpy as np

NPZ_PATH = "tools/host/c9/out/pulse_pml_capture.npz"
C_LIGHT = 299792458.0
CELL_M = 2.6666666666666667e-04
CELL_X_FIRST = 18
N_EXPECT = 406
DEG = 180.0 / np.pi
BLOCK = 25
N_FAR = 150      # cells used for the far-field straight-line fit
N_NEAR = 50      # cells used for the near-field straight-line fit


def hr(title):
    print("")
    print("=" * 108)
    print(title)
    print("=" * 108)


def lsq_line(x, y):
    """Least squares y = a + b*x.  Returns a, b, se_b, residuals, s2."""
    n = int(x.size)
    xm = float(np.mean(x))
    ym = float(np.mean(y))
    sxx = float(np.sum((x - xm) ** 2))
    sxy = float(np.sum((x - xm) * (y - ym)))
    b = sxy / sxx
    a = ym - b * xm
    res = y - (a + b * x)
    ss = float(np.sum(res ** 2))
    s2 = ss / float(n - 2)
    se_b = float(np.sqrt(s2 / sxx))
    return a, b, se_b, res, s2


def print_phase_table(cells, x_mm, amp, phi_deg, beta_local):
    n = int(cells.size)
    for s in range(0, n, BLOCK):
        e = min(s + BLOCK, n)
        print("  block cells %d..%d" % (int(cells[s]), int(cells[e - 1])))
        print("    cell      x_mm            |V|        phi_deg      beta_local")
        for i in range(s, e):
            b = float(beta_local[i])
            bs = "            -" if not np.isfinite(b) else "%13.5f" % b
            print("  %6d %9.4f %13.6e %12.4f %s"
                  % (int(cells[i]), float(x_mm[i]), float(amp[i]), float(phi_deg[i]), bs))
        print("")


def region_stats(v, label, c0, c1):
    v = np.asarray(v, dtype=np.float64)
    print("    %-20s n=%3d  mean %11.6f  min %11.6f  max %11.6f  sd %10.6f  cells %d..%d"
          % (label, int(v.size), float(np.mean(v)), float(np.min(v)), float(np.max(v)),
             float(np.std(v, ddof=1)), int(c0), int(c1)))


def main():
    z = np.load(NPZ_PATH, allow_pickle=False)

    # ------------------------------------------------------------------ STEP 0
    hr("STEP 0 DISCOVERY - every array present in the npz")
    print("npz path                : %s" % NPZ_PATH)
    print("n arrays in file        : %d" % len(z.files))
    print("")
    print("  %-26s %-14s %-12s %s" % ("key", "shape", "dtype", "value (listed when size <= 4)"))
    for k in sorted(z.files):
        a = np.asarray(z[k])
        val = repr(a.tolist()) if a.size <= 4 else ""
        print("  %-26s %-14s %-12s %s" % (k, str(a.shape), str(a.dtype), val))

    V = np.asarray(z["study_v_stations"])
    print("")
    print("study_v_stations        : shape %s dtype %s" % (str(V.shape), str(V.dtype)))
    print("is complex              : %s" % bool(np.iscomplexobj(V)))
    print("length == %d            : %s" % (N_EXPECT, bool(V.size == N_EXPECT)))
    if V.size != N_EXPECT or not np.iscomplexobj(V):
        print("station phasor is not %d complex samples - stopping, nothing computed." % N_EXPECT)
        return 2

    # station axis recovery ---------------------------------------------------
    idx_keys = [k for k in z.files
                if np.asarray(z[k]).size == V.size and np.asarray(z[k]).dtype.kind in "iu"]
    print("npz keys holding %d integer entries (candidate station-cell axis) : %s"
          % (V.size, idx_keys if idx_keys else "none"))
    if idx_keys:
        cells = np.asarray(z[idx_keys[0]], dtype=np.int64)
        axis_src = "stored array '%s'" % idx_keys[0]
    else:
        cells = np.arange(CELL_X_FIRST, CELL_X_FIRST + V.size, dtype=np.int64)
        axis_src = "reconstructed contiguous %d..%d (no stored axis array in the npz)" \
                   % (CELL_X_FIRST, int(CELL_X_FIRST + V.size - 1))
    print("station axis source     : %s" % axis_src)
    print("station cells first/last: %d / %d" % (int(cells[0]), int(cells[-1])))
    dcell = np.diff(cells)
    print("axis contiguous by 1    : %s (n_steps %d, min %d, max %d)"
          % (bool(np.all(dcell == 1)), int(dcell.size), int(dcell.min()), int(dcell.max())))
    if not np.all(dcell == 1):
        print("station axis is not contiguous - stopping, nothing computed.")
        return 2

    f0 = float(z["study_f0"])
    dt = float(z["dt"])
    nx = int(z["nx"])
    x = cells.astype(np.float64) * CELL_M
    x_mm = x * 1.0e3

    print("")
    print("f0                      : %.17g Hz" % f0)
    print("CELL                    : %.17g m  (literal: the npz does not store CELL)" % CELL_M)
    print("c                       : %.17g m/s" % C_LIGHT)
    print("dx (from the axis)      : %.17g m" % float(x[1] - x[0]))
    print("x first / last          : %.9g / %.9g m" % (float(x[0]), float(x[-1])))
    print("cells inside nx=%d     : %s" % (nx, bool(int(cells[-1]) < nx)))

    # axis cross-check: the four cap stations must land on the same phasors --
    names = [str(s) for s in np.asarray(z["cap_names"]).tolist()]
    cap = np.asarray(z["cap"], dtype=np.float64)
    ph = np.exp(-2j * np.pi * f0 * np.arange(cap.shape[0], dtype=np.float64) * dt)
    print("")
    print("axis cross-check - DTFT of each cap station column against study_v_stations")
    print("    station cell    cap column      |DTFT|         |V_stored|   |ratio - 1|")
    for c_ in np.asarray(z["cells"]).astype(np.int64).tolist():
        nm = "V_stn_%d" % int(c_)
        if nm not in names:
            print("    %6d        missing column %s" % (int(c_), nm))
            continue
        X = complex(np.dot(cap[:, names.index(nm)], ph))
        Vs = complex(V[int(c_) - int(cells[0])])
        print("    %6d %14s %13.6e %13.6e %12.3e"
              % (int(c_), nm, abs(X), abs(Vs), abs(X / Vs - 1.0)))

    # ------------------------------------------------------ 1. PHASE PROFILE
    hr("1. PHASE PROFILE  phi = unwrap(angle(V)),  beta_local(n) = -(phi[n+1]-phi[n])/dx")
    phi = np.unwrap(np.angle(V))
    phi_deg = phi * DEG
    amp = np.abs(V)
    beta_local = np.full(V.size, np.nan, dtype=np.float64)
    beta_local[:-1] = -(phi[1:] - phi[:-1]) / CELL_M
    print("beta_local defined for n = 0..%d (step from cell n to cell n+1); the last row has none." % (V.size - 2))
    print("")
    print_phase_table(cells, x_mm, amp, phi_deg, beta_local)

    print("beta_local summary (rad/m), regions by station cell:")
    region_stats(beta_local[0:N_NEAR], "first 50", int(cells[0]), int(cells[N_NEAR - 1]))
    region_stats(beta_local[50:150], "cells 50-150", int(cells[50]), int(cells[149]))
    region_stats(beta_local[150:300], "cells 150-300", int(cells[150]), int(cells[299]))
    region_stats(beta_local[-1 - 100:-1], "last 100", int(cells[-1 - 100]), int(cells[-2]))
    region_stats(beta_local[:-1], "all 405 steps", int(cells[0]), int(cells[-2]))

    # ----------------------------------------- 2. IS THE FAR FIELD A LINE?
    hr("2. STRAIGHT-LINE PHASE FITS  phi = phi0 - beta*x")
    i_far = V.size - N_FAR
    a_f, b_f, se_f, res_f, s2_f = lsq_line(x[i_far:], phi[i_far:])
    beta_far = -b_f
    res_f_deg = res_f * DEG
    rms_f_deg = float(np.sqrt(np.mean(res_f_deg ** 2)))
    max_f_deg = float(np.max(np.abs(res_f_deg)))
    print("FAR  fit window         : cells %d..%d (%d consecutive cells)"
          % (int(cells[i_far]), int(cells[-1]), N_FAR))
    print("  phi0                  : %+.9f rad" % float(a_f))
    print("  beta_far              : %.9f rad/m" % float(beta_far))
    print("  se(beta_far)          : %.6e rad/m" % float(se_f))
    print("  rms phase residual    : %.6f deg" % rms_f_deg)
    print("  max |phase residual|  : %.6f deg at cell %d"
          % (max_f_deg, int(cells[i_far + int(np.argmax(np.abs(res_f_deg)))])))
    print("")

    i_near = 0
    a_n, b_n, se_n, res_n, s2_n = lsq_line(x[i_near:N_NEAR], phi[i_near:N_NEAR])
    beta_near = -b_n
    res_n_deg = res_n * DEG
    rms_n_deg = float(np.sqrt(np.mean(res_n_deg ** 2)))
    max_n_deg = float(np.max(np.abs(res_n_deg)))
    print("NEAR fit window         : cells %d..%d (%d consecutive cells)"
          % (int(cells[i_near]), int(cells[N_NEAR - 1]), N_NEAR))
    print("  phi0                  : %+.9f rad" % float(a_n))
    print("  beta_near             : %.9f rad/m" % float(beta_near))
    print("  se(beta_near)         : %.6e rad/m" % float(se_n))
    print("  rms phase residual    : %.6f deg" % rms_n_deg)
    print("  max |phase residual|  : %.6f deg at cell %d"
          % (max_n_deg, int(cells[i_near + int(np.argmax(np.abs(res_n_deg)))])))
    print("")
    print("  beta_far / beta_near  : %.9f" % float(beta_far / beta_near))
    print("  beta_far - beta_near  : %+.9f rad/m" % float(beta_far - beta_near))

    # ------------------------------------------------ 3. CONVERT TO eps_eff
    hr("3. eps_eff = (c*beta/(2*pi*f0))**2")
    a_all, b_all, se_all, res_all, s2_all = lsq_line(x, phi)
    beta_all = -b_all
    eps_far = (C_LIGHT * beta_far / (2.0 * np.pi * f0)) ** 2
    eps_near = (C_LIGHT * beta_near / (2.0 * np.pi * f0)) ** 2
    eps_all = (C_LIGHT * beta_all / (2.0 * np.pi * f0)) ** 2
    stored_beta = float(z["study_beta"])
    stored_eps = float(z["study_eps_eff"])
    print("  %-22s %16s %16s" % ("", "beta (rad/m)", "eps_eff"))
    print("  %-22s %16.9f %16.9f" % ("far fit, last 150", float(beta_far), float(eps_far)))
    print("  %-22s %16.9f %16.9f" % ("near fit, first 50", float(beta_near), float(eps_near)))
    print("  %-22s %16.9f %16.9f" % ("overall fit, 406 pts", float(beta_all), float(eps_all)))
    print("  %-22s %16s %16.9f" % ("stored study value", "%.9f" % stored_beta, stored_eps))
    print("")
    print("  eps_far  - 1          : %+.9e" % float(eps_far - 1.0))
    print("  eps_near - 1          : %+.9e" % float(eps_near - 1.0))
    print("  eps_all  - 1          : %+.9e" % float(eps_all - 1.0))
    print("  stored   eps - 1      : %+.9e" % float(stored_eps - 1.0))
    print("  (beta_far - study_beta)/study_beta : %+.9e" % float(beta_far / stored_beta - 1.0))
    print("  beta_far - study_beta              : %+.9e rad/m" % float(beta_far - stored_beta))
    print("  (beta_near - study_beta)/study_beta: %+.9e" % float(beta_near / stored_beta - 1.0))
    print("  vacuum beta at f0                  : %.9f rad/m"
          % float(2.0 * np.pi * f0 / C_LIGHT))

    # ------------------------- 4. AMPLITUDE PROFILE AND STANDING-WAVE RIPPLE
    hr("4. AMPLITUDE PROFILE,  ln|V| = a - alpha*x  fits,  magnitude ripple")

    def alpha_fit(i0, i1, label):
        a_l, b_l, se_l, res_l, s2_l = lsq_line(x[i0:i1], np.log(amp[i0:i1]))
        rms_l = float(np.sqrt(np.mean(res_l ** 2)))
        print("  %-18s cells %d..%d  alpha = %10.6f 1/m  se %9.3e  ln-resid rms %10.3e  a = %+.9f"
              % (label, int(cells[i0]), int(cells[i1 - 1]), float(-b_l), float(se_l), rms_l, float(a_l)))
        return float(-b_l)

    alpha_far = alpha_fit(i_far, V.size, "FAR (last 150)")
    alpha_near = alpha_fit(i_near, N_NEAR, "NEAR (first 50)")
    alpha_all = alpha_fit(0, V.size, "ALL (406 pts)")
    print("  far/near alpha ratio   : %.9f" % float(alpha_far / alpha_near))

    detr_fit = np.exp(-alpha_far * x)
    detr = amp / detr_fit
    print("")
    d_all_norm = detr / float(np.mean(detr))
    print("  the |V| against x profile, in the same 25-cell blocks with cell index")
    print("  and x_mm, is the third column of every row of the section 1 table.")
    print("  detr_norm = amp/exp(-alpha_far*x) / mean(amp/exp(-alpha_far*x)) over 406 cells:")
    print("    min %.9f  max %.9f  mean %.9f  sd %.9e"
          % (float(np.min(d_all_norm)), float(np.max(d_all_norm)),
             float(np.mean(d_all_norm)), float(np.std(d_all_norm, ddof=1))))

    m_rip = cells >= 150
    dr = detr[m_rip]
    dr_cells = cells[m_rip]
    dr_x_mm = x_mm[m_rip]
    dr_mean = float(np.mean(dr))
    frac = dr / dr_mean
    p2p = float(np.max(frac) - float(np.min(frac)))
    print("  ripple window          : cells %d..%d (%d cells)"
          % (int(dr_cells[0]), int(dr_cells[-1]), int(dr_cells.size)))
    print("  detrended mean         : %.6e" % dr_mean)
    print("  peak-to-peak ripple    : %.6e (fraction of mean %+.6e)" % (float(np.max(dr) - np.min(dr)), p2p))
    print("  min / max of frac      : %.6f / %.6f" % (float(np.min(frac)), float(np.max(frac))))

    # local extrema with a small amplitude gate so print noise is not listed
    gate = 1.0e-4
    maxima = []
    minima = []
    for i in range(1, frac.size - 1):
        if frac[i] - frac[i - 1] > gate and frac[i] - frac[i + 1] > gate:
            maxima.append(i)
        if frac[i - 1] - frac[i] > gate and frac[i + 1] - frac[i] > gate:
            minima.append(i)
    print("  local-extrema gate     : %.1e of the mean (used to reject print noise)" % gate)
    print("  n local maxima         : %d" % len(maxima))
    for i in maxima:
        print("    max at cell %6d  x %9.4f mm  frac %.6f" % (int(dr_cells[i]), float(dr_x_mm[i]), float(frac[i])))
    print("  n local minima         : %d" % len(minima))
    for i in minima:
        print("    min at cell %6d  x %9.4f mm  frac %.6f" % (int(dr_cells[i]), float(dr_x_mm[i]), float(frac[i])))
    if len(maxima) >= 2:
        sp_cells = np.diff(np.asarray([dr_cells[i] for i in maxima], dtype=np.float64))
        sp_mm = sp_cells * CELL_M * 1.0e3
        print("  spacing between maxima : cells %s" % " ".join("%.1f" % v for v in sp_cells.tolist()))
        print("  ripple period (max to max, mean over %d gaps) : %.4f cells = %.6f mm"
              % (int(sp_cells.size), float(np.mean(sp_cells)), float(np.mean(sp_mm))))
    else:
        print("  ripple period          : not estimated (fewer than 2 local maxima)")
    print("  implied |Gamma| estimate from magnitude ripple alone (0.5 * p2p fraction): %.6e" % (0.5 * p2p))

    # --------------------------------------- 5. EVERY LOCAL BETA EXCURSION
    hr("5. LARGEST LOCAL BETA EXCURSIONS  |beta_local - beta_far| / beta_far")
    rel = np.abs(beta_local[:-1] - beta_far) / beta_far
    order = np.argsort(rel)[::-1][:20]
    print("  %-6s %9s %14s %14s %14s" % ("rank", "cell", "x_mm", "beta_local", "rel_dev"))
    for r, i in enumerate(order.tolist(), start=1):
        print("  %-6d %9d %14.6f %14.6f %14.6e"
              % (r, int(cells[i]), float(x_mm[i]), float(beta_local[i]), float(rel[i])))
    print("")
    print("  count rel_dev > 5%%     : %d" % int(np.sum(rel > 0.05)))
    print("  count rel_dev > 1%%     : %d" % int(np.sum(rel > 0.01)))
    print("  mean rel_dev           : %.6e" % float(np.mean(rel)))
    print("  cells of the 20 above span %d .. %d" % (int(cells[order.min()]), int(cells[order.max()])))

    # --------------------------------------- 6. UNWRAP / PHASE-STEP ACCOUNTING
    hr("6. PER-CELL PHASE STEP AND UNWRAP ACCOUNTING")
    step = np.angle(V[1:] * np.conj(V[:-1]))
    step_deg = step * DEG
    mean_step_far_deg = float(np.mean(step_deg[i_far:]))
    print("  mean per-cell step, last 150 cells : %.9f deg" % mean_step_far_deg)
    print("  mean per-cell step, first 50 cells : %.9f deg" % float(np.mean(step_deg[:N_NEAR])))
    print("  mean per-cell step, all 405 steps  : %.9f deg" % float(np.mean(step_deg)))
    print("  -beta_far*dx in deg                : %.9f deg" % float(-beta_far * CELL_M * DEG))
    print("  max |wrapped step|                 : %.9f deg at cell %d"
          % (float(np.max(np.abs(step_deg))), int(cells[int(np.argmax(np.abs(step_deg)))])))
    n_over = int(np.sum(np.abs(step_deg) > 90.0))
    print("  steps with |step| > 90 deg         : %d" % n_over)
    if n_over:
        print("  cells where that happened          : %s"
              % " ".join(str(int(cells[i])) for i in np.where(np.abs(step_deg) > 90.0)[0].tolist()))
    n_wrap = int(np.sum(np.abs(np.diff(np.angle(V))) > np.pi))
    print("  unwrap corrections applied         : %d" % n_wrap)
    print("  unwrap is single-valued here       : %s" % bool(n_over == 0))
    print("  phi span over 406 cells            : %.6f deg" % float(phi_deg[-1] - phi_deg[0]))

    print("")
    print("END OF MEASUREMENTS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
