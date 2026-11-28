"""x power flux S_x through each station plane of ONE box3d dump.

S_x = 0.5*Re(sum_{y,z} (Ey*conj(Hz) - Ez*conj(Hy)))

The dump stores mesh line integrals (E.dl on primal edges, H.dl on dual edges),
so the product is already watts and no area weight is applied.  H carries the
Yee half-step exp(-j*pi*f*dt) and is de-staggered exactly as
tem_modal_analysis.prep_eh does it: corr = exp(+j*pi*f*dt).

Three Yee pairings are reported because the two curl components live on
different grids (Ey/Hz on y cell centres, z nodes; Ez/Hy on y nodes, z cell
centres).  Nothing is tuned, nothing is weighted, nothing is fitted to a model.

usage:  python3 tools/host/box/tem_flux.py [dump.npz]
"""
from __future__ import annotations

import sys

import numpy as np

DUMP = sys.argv[1] if len(sys.argv) > 1 else "temp/box_width/dump_box_base_pec.npz"
T_H = 1.6e-3                           # substrate thickness, metres (physical)
CELL = 2.6666666666666664e-04          # REFERENCE resolution T_H/6 -- NOT an assumption:
                                       # the cell a run used is read OFF the dump
                                       # (mesh_of), this is only the K=6 value


# --- Yee regridding: (..., ny, nz) axis -2 = y, axis -1 = z ------------------
def y_to_centres(a):
    """y nodes i -> y cell centres j+0.5 (n -> n-1)."""
    return 0.5 * (a[..., :-1, :] + a[..., 1:, :])


def y_to_nodes(a):
    """y cell centres j+0.5 -> y nodes i (n -> n+1), edge-replicated."""
    lo = np.concatenate([a[..., :1, :], a], axis=-2)
    hi = np.concatenate([a, a[..., -1:, :]], axis=-2)
    return 0.5 * (lo + hi)


def z_to_centres(a):
    """z nodes k -> z cell centres k+0.5 (n -> n-1)."""
    return 0.5 * (a[..., :-1] + a[..., 1:])


def z_to_nodes(a):
    """z cell centres k+0.5 -> z nodes k (n -> n+1), edge-replicated."""
    lo = np.concatenate([a[..., :1], a], axis=-1)
    hi = np.concatenate([a, a[..., -1:]], axis=-1)
    return 0.5 * (lo + hi)


def s_x(ey, hz, ez, hy):
    """0.5*Re(sum over the last two axes of Ey*conj(Hz) - Ez*conj(Hy))."""
    return 0.5 * np.real(np.sum(ey * np.conj(hz) - ez * np.conj(hy), axis=(-2, -1)))


def mesh_of(d):
    """cell / n_sub / ny / nz / k_strip / strip read OFF THE DUMP, never assumed.

    The dump carries the station axis twice -- as cell indices and in metres --
    so cell = d(x)/d(cells) = T_H/n_sub with n_sub whole, exactly the rule
    box_width_verdict.mesh_of uses.  ny and nz come from the field block shapes:
    plane_Ey is (ny, nz+1) on the y-centre / z-node lattice, plane_Ez is
    (ny+1, nz) on the y-node / z-centre one.  The strip sits one substrate
    thickness above the ground (k_strip = n_sub) and spans 2*T_H in y, centred
    on the box; at K=6 that is nodes 18..30 of ny=48, i.e. exactly the geometry
    these scripts used to hard-code, so the K=6 code path is unchanged.
    """
    cells = np.asarray(d["plane_station_cells"]).ravel()
    x = np.asarray(d["plane_station_x"], dtype=float).ravel()
    cell = float((x[-1] - x[0]) / (cells[-1] - cells[0]))
    nsub = T_H / cell
    n_sub = int(round(nsub))
    if n_sub < 1 or abs(nsub - n_sub) > 1e-6 * nsub:
        raise ValueError("station spacing %.10g m is T_H/%.6f, not T_H/K for a"
                         " whole K" % (cell, nsub))
    ny = int(np.asarray(d["plane_Ey"]).shape[-2])
    nz = int(np.asarray(d["plane_Ez"]).shape[-1])
    w = int(round(2.0 * T_H / cell))
    return dict(cell=cell, n_sub=n_sub, ny=ny, nz=nz, k_strip=n_sub,
                strip=(ny // 2 - w // 2, ny // 2 + w // 2))


def main() -> int:
    d = np.load(DUMP, allow_pickle=True)
    f = float(np.asarray(d["plane_f"]).ravel()[0])
    dt = float(np.asarray(d["plane_dt"]).ravel()[0])
    x = np.asarray(d["plane_station_x"], dtype=float).ravel()
    cells = np.asarray(d["plane_station_cells"]).ravel()

    Ey = np.asarray(d["plane_Ey"], dtype=complex)
    Ez = np.asarray(d["plane_Ez"], dtype=complex)
    Hy = np.asarray(d["plane_Hy"], dtype=complex)
    Hz = np.asarray(d["plane_Hz"], dtype=complex)

    corr = np.exp(+1j * np.pi * f * dt) if dt else 1.0
    Hy, Hz = Hy * corr, Hz * corr

    print("dump      %s" % DUMP)
    print("f         %.6f Hz   dt %.12e s   pi*f*dt %.9f rad (removed: H *= %s)"
          % (f, dt, np.pi * f * dt, np.exp(+1j * np.pi * f * dt)))
    print("shapes    Ey %s  Ez %s  Hy %s  Hz %s" % (Ey.shape, Ez.shape, Hy.shape, Hz.shape))
    print("stations  %d  cells %d..%d  x %.6f..%.6f mm" % (
        x.size, cells[0], cells[-1], 1e3 * x[0], 1e3 * x[-1]))
    mesh = mesh_of(d)
    print("cell      %.10e m   span %.6f mm"
          % (mesh["cell"], 1e3 * (x[-1] - x[0])))

    # (i) products on the Ey grid (ny_centres, nz_nodes)
    s1 = s_x(Ey, Hz, z_to_nodes(y_to_centres(Ez)), z_to_nodes(y_to_centres(Hy)))
    # (ii) products on the Ez/Hy grid (ny_nodes, nz_centres)
    s2 = s_x(z_to_centres(y_to_nodes(Ey)), z_to_centres(y_to_nodes(Hz)), Ez, Hy)
    # (iii) plain index-aligned nearest neighbour, (ny_centres, nz_centres)
    nyc = min(a.shape[-2] for a in (Ey, Ez, Hy, Hz))
    nzc = min(a.shape[-1] for a in (Ey, Ez, Hy, Hz))
    s3 = s_x(Ey[..., :nyc, :nzc], Hz[..., :nyc, :nzc],
             Ez[..., :nyc, :nzc], Hy[..., :nyc, :nzc])

    print("\n%-5s %10s %18s %18s %18s" % ("istat", "x_mm", "S_x(i) W", "S_x(ii) W", "S_x(iii) W"))
    for i in range(x.size):
        print("%5d %10.5f %18.9e %18.9e %18.9e" % (i, 1e3 * x[i], s1[i], s2[i], s3[i]))

    print("\n--- fits of ln|S_x| vs x (x in m) -------------------------------------")
    print("%-4s %14s %14s %14s %14s" % ("pair", "alpha_lin", "alpha_par_lo", "alpha_par_hi", "S_last/S_first"))
    xm = x * 1.0
    for tag, s in (("(i)", s1), ("(ii)", s2), ("(iii)", s3)):
        mag = np.abs(s)
        ok = np.isfinite(mag) & (mag > 0.0)
        ln = np.log(mag[ok])
        p1 = np.polyfit(xm[ok], ln, 1)
        p2 = np.polyfit(xm[ok], ln, 2)
        a_lin = -0.5 * p1[0]
        a_lo = -0.5 * (p2[1] + 2.0 * p2[0] * xm[ok][0])
        a_hi = -0.5 * (p2[1] + 2.0 * p2[0] * xm[ok][-1])
        ratio_db = 10.0 * np.log10(mag[-1] / mag[0])
        print("%-4s %14.6f %14.6f %14.6f %14.6f  dB   (c2 = %.6f 1/m^2)"
              % (tag, a_lin, a_lo, a_hi, ratio_db, p2[0]))
        print("     ln|S| linear: c0 %.6e c1 %.6e 1/m   quadratic: c0 %.6e c1 %.6e c2 %.6e"
              % (p1[1], p1[0], p2[2], p2[1], p2[0]))
        print("     |S| first %.9e last %.9e  last/first %.9f  (%d/%d points used)"
              % (mag[0], mag[-1], mag[-1] / mag[0], ok.sum(), mag.size))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
