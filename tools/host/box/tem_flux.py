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
CELL = 2.6666666666666664e-04          # boxstudy base geometry, metres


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
    print("cell      %.10e m   span %.6f mm" % (CELL, 1e3 * (x[-1] - x[0])))

    # (i) products on the Ey grid (ny_centres, nz_nodes)
    s1 = s_x(Ey, Hz, z_to_nodes(y_to_centres(Ez)), z_to_nodes(y_to_centres(Hy)))
    # (ii) products on the Ez/Hy grid (ny_nodes, nz_centres)
    s2 = s_x(z_to_centres(y_to_nodes(Ey)), z_to_centres(y_to_nodes(Hz)), Ez, Hy)
    # (iii) plain index-aligned nearest neighbour, (ny_centres, nz_centres)
    s3 = s_x(Ey[..., :48, :33], Hz[..., :48, :33], Ez[..., :48, :33], Hy[..., :48, :33])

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
