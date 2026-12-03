#!/usr/bin/env python3
"""eps_r = 1.0 sanity theorem check for emfit's microstrip FDTD.

In a homogeneous vacuum domain (every material eps_r == 1.0) the TEM/quasi-TEM
mode of any line has eps_eff == 1 exactly, so beta must equal omega/c0.  This
script drives ``S.microstrip_wave`` with the substrate permittivity set to 1.0
and compares the extracted beta / eps_eff with that exact value.

Lengths are metres.  Interpreter: python3 with numpy (see "interpreter" below).
"""

import json
import math
import sys
import time

import numpy as np

from emfit import studies as S

C0 = 299792458.0

# --- the exact parameter set the task specifies -----------------------------
H = 1.6e-3
N_SUB = 6
CELL = H / N_SUB                      # 2.6666667e-4 m
N_PML = 6
N_REF = 3
N_LINE = 110                          # nx = 6 + 3 + 110 = 119 cells = 31.733 mm
NX = N_PML + N_REF + N_LINE
F_TARGET = 5.0e9
N_WARM = 2400

# Probe span: nodes 60..104 (16.000 .. 27.733 mm).
#  * near end: 60 - ix_port(=9) = 51 cells downstream of the source column, so
#    the standing wave left by the lumped element has 51 cells to decay in;
#  * far end: the far PML starts at node NX - N_PML = 113, so the last station
#    sits 9 clean cells in front of it (> the 6 asked for);
#  * 44 cells over 39 intervals = 1.128 cells per station, so the 40 wanted
#    stations snap onto 40 distinct node layers (no duplicate-station collapse).
X_FIRST = 60 * CELL
X_LAST = 104 * CELL
N_STATIONS = 40
NSTEPS = 4000          # 2400 warm-up + 1600 samples of the DFT record


def two_wave_beta(x, v, cell):
    """Independent two-wave LS fit: v = A exp(-j b (x-x0)) + B exp(+j b (x-x0)).

    Grid scan on (0, pi/cell] then golden-section refinement on the residual.
    """
    x = np.asarray(x, dtype=float)
    v = np.asarray(v, dtype=complex)
    x0 = x[0]

    def cost(b):
        u = np.exp(-1j * b * (x - x0))
        w = np.exp(+1j * b * (x - x0))
        M = np.column_stack([u, w])
        c, *_ = np.linalg.lstsq(M, v, rcond=None)
        r = v - M @ c
        return float(np.sum(np.abs(r) ** 2)), c

    hi = math.pi / cell
    grid = np.linspace(hi / 401.0, hi, 400)
    costs = [cost(b)[0] for b in grid]
    i = int(np.argmin(costs))
    lo = grid[max(i - 1, 0)]
    up = grid[min(i + 1, grid.size - 1)]
    gr = (math.sqrt(5.0) - 1.0) / 2.0
    a, b = lo, up
    c1 = b - gr * (b - a)
    c2 = a + gr * (b - a)
    f1, f2 = cost(c1)[0], cost(c2)[0]
    for _ in range(60):
        if f1 < f2:
            b, c2, f2 = c2, c1, f1
            c1 = b - gr * (b - a)
            f1 = cost(c1)[0]
        else:
            a, c1, f1 = c1, c2, f2
            c2 = a + gr * (b - a)
            f2 = cost(c2)[0]
    beta = 0.5 * (a + b)
    resid, coeffs = cost(beta)
    A, B = coeffs[0], coeffs[1]
    return beta, A, B, resid


def main():
    t0 = time.time()
    res = S.microstrip_wave(
        w=12 * 1.6e-3 / 6,
        h=H,
        n_sub=N_SUB,
        n_air=27,
        n_top=0,
        n_strip=12,
        n_clean=18,
        n_pml=N_PML,
        n_ref=N_REF,
        n_line=N_LINE,
        x_first=X_FIRST,
        x_last=X_LAST,
        n_stations=N_STATIONS,
        f_target=F_TARGET,
        nsteps=NSTEPS,
        n_warm=N_WARM,
        keep_slice=False,
        audit=False,
        source_kind="lumped",
        sink=None,
        frame_callback=None,
        plane_capture=None,
        eps_r=1.0,
    )
    runtime = time.time() - t0

    geo = dict(res.geometry)
    x = np.asarray(res.station_x, dtype=float)
    v = np.asarray(res.v_stations, dtype=complex)

    beta_own, A, B, resid = two_wave_beta(x, v, CELL)
    omega = 2.0 * math.pi * F_TARGET

    beta_mod = float(res.beta)
    eps_mod = float(res.eps_eff)
    eps_own = (beta_own * C0 / omega) ** 2
    beta_exact = omega / C0
    rel = (eps_own - 1.0)

    print("geometry:", json.dumps({k: (float(vv) if isinstance(vv, (int, float)) else str(vv))
                                   for k, vv in geo.items()}, default=str))
    print("stations: n=%d x=%.6f..%.6f mm (span %.6f mm)"
          % (x.size, 1e3 * x[0], 1e3 * x[-1], 1e3 * (x[-1] - x[0])))
    print("module: beta=%.9f beta_two_wave=%.9f beta_two_station=%.9f"
          % (res.beta, res.beta_two_wave, res.beta_two_station))
    print("module: gamma=%r  fit_residual=%.6e" % (res.gamma, res.fit_residual))
    print("own fit: beta=%.9f |A|=%.6e |B|=%.6e |B/A|=%.6e resid=%.6e"
          % (beta_own, abs(A), abs(B), abs(B) / abs(A) if abs(A) else float("nan"), resid))

    block = {
        "interpreter": "python3 %d.%d.%d numpy %s"
                       % (sys.version_info[0], sys.version_info[1],
                          sys.version_info[2], np.__version__),
        "eps_r_used": 1.0,
        "f_target": F_TARGET,
        "nsteps": NSTEPS,
        "n_warm": N_WARM,
        "n_line": N_LINE,
        "n_ref": N_REF,
        "x_first": X_FIRST,
        "x_last": X_LAST,
        "n_stations": int(x.size),
        "beta": beta_own,
        "eps_eff": eps_own,
        "fit_residual": resid,
        "runtime_seconds": round(runtime, 3),
    }
    print("JSON " + json.dumps(block, sort_keys=True))
    print("EXACT beta = omega/c0 = %.9f rad/m (eps_eff = 1)" % beta_exact)
    print("measured eps_eff (own two-wave beta) = %.9f  abs err %+.3e  rel err %+.3e"
          % (eps_own, eps_own - 1.0, rel))
    print("measured eps_eff (module .eps_eff)  = %.9f  abs err %+.3e  rel err %+.3e"
          % (eps_mod, eps_mod - 1.0, eps_mod - 1.0))
    print("module residual %.6e   own residual %.6e" % (res.fit_residual, resid))


if __name__ == "__main__":
    main()
