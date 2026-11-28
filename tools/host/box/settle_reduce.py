"""Reduce ONE dump of the settling sweep (tools/host/box/settle_sweep.sh).

Three machine-readable blocks per dump, key=value tokens only, so the sweep's
awk table never re-derives a number (the RESULT/DIAG convention of
box_width_verdict.py):

  SETTLE  the x-flux taper exactly as tem_flux.py measures it -- pairing (i),
          0.5*Re(sum(Ey conj(Hz) - Ez conj(Hy))), with the three Yee pairings
          reduced to alpha_lo/alpha_hi, and ln|S| quadratic in x.
  MODEL   the settling prediction at this dump's OWN warm/acc: a station lagged
          tau steps samples the turn-on ramp (emfit/studies.py:3806-3808) tau
          steps late, so inside an accumulation window that opens at
          n = n_warm (studies.py:3838) its window-mean amplitude is short by a
          tau-dependent amount.  v = c0 (homogeneous eps_r = 1 -> TEM).
  TEM     tem_project's projected beta in ppm vs k0, with the operative
          x-window and its half-window split.

usage:
  python3 tools/host/box/settle_reduce.py --warm 2400 --acc 1350 DUMP.npz [--tag t]
"""
from __future__ import annotations

import argparse
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import tem_flux as tf        # noqa: E402
import tem_project as tp     # noqa: E402

CELL = tf.CELL               # 2.6666666666666664e-04 m, boxstudy base geometry
C0 = 299792458.0


def _fits(x, mag):
    ok = np.isfinite(mag) & (mag > 0.0)
    ln = np.log(mag[ok])
    p1 = np.polyfit(x[ok], ln, 1)
    p2 = np.polyfit(x[ok], ln, 2)
    return dict(alpha_lin=-0.5 * p1[0],
                alpha_lo=-0.5 * (p2[1] + 2.0 * p2[0] * x[ok][0]),
                alpha_hi=-0.5 * (p2[1] + 2.0 * p2[0] * x[ok][-1]),
                c1=p2[1], c2=p2[0], ratio=mag[-1] / mag[0])


def _station_amp(tau, f, dt, warm, acc):
    """|DFT bin| of ramp(n-tau) sin(2 pi f0 (n-tau) dt) over n = warm .. warm+acc-1."""
    j = np.arange(acc, dtype=float)[None, :]
    m = (warm + j) - np.asarray(tau, dtype=float)[:, None]
    ramp = np.clip((m + 1.0) / float(warm), 0.0, 1.0)
    ramp = np.where(m < 0.0, 0.0, ramp)
    e = ramp * np.sin(2.0 * np.pi * f * m * dt)
    k = f * dt * acc
    return np.abs(np.sum(e * np.exp(-2j * np.pi * k * j / acc), axis=1)), k


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("dump")
    ap.add_argument("--warm", type=int, required=True)
    ap.add_argument("--acc", type=int, required=True)
    ap.add_argument("--tag", default=None)
    ap.add_argument("--ny", type=int, default=48, help="y CELLS (48 = the PEC box)")
    ap.add_argument("--nz", type=int, default=33)
    ap.add_argument("--k-strip", type=int, default=6)
    ap.add_argument("--strip", type=int, nargs=2, default=(18, 30),
                    metavar=("J0", "J1"), help="strip node range in y (inclusive)")
    ap.add_argument("--x-window", type=float, nargs=2,
                    default=(0.068533333333333333, 0.1048),
                    help="tem_project operative window, metres (default: the 257:393 one)")
    ap.add_argument("--refine", type=int, default=2)
    a = ap.parse_args(argv)

    tag = a.tag or os.path.splitext(os.path.basename(a.dump))[0]
    d = np.load(a.dump, allow_pickle=True)
    f = float(np.asarray(d["plane_f"]).ravel()[0])
    dt = float(np.asarray(d["plane_dt"]).ravel()[0])
    x = np.asarray(d["plane_station_x"], dtype=float).ravel()
    x_port = float(np.asarray(d["x_port"]).ravel()[0])
    nsamp = int(np.asarray(d["plane_n_samples"]).ravel()[0])
    k0 = 2.0 * np.pi * f / C0

    # ---- SETTLE: the taper, tem_flux.py pairing (i) ------------------------
    Ey = np.asarray(d["plane_Ey"], dtype=complex)
    Ez = np.asarray(d["plane_Ez"], dtype=complex)
    Hy = np.asarray(d["plane_Hy"], dtype=complex)
    Hz = np.asarray(d["plane_Hz"], dtype=complex)
    corr = np.exp(+1j * np.pi * f * dt) if dt else 1.0
    Hy, Hz = Hy * corr, Hz * corr
    s1 = tf.s_x(Ey, Hz, tf.z_to_nodes(tf.y_to_centres(Ez)),
                tf.z_to_nodes(tf.y_to_centres(Hy)))
    s2 = tf.s_x(tf.z_to_centres(tf.y_to_nodes(Ey)), tf.z_to_centres(tf.y_to_nodes(Hz)), Ez, Hy)
    s3 = tf.s_x(Ey[..., :48, :33], Hz[..., :48, :33], Ez[..., :48, :33], Hy[..., :48, :33])
    mt = _fits(x, np.abs(s1))
    m2 = _fits(x, np.abs(s2))
    m3 = _fits(x, np.abs(s3))
    print("SETTLE tag=%s warm=%d acc=%d nsteps=%d nsamp=%d nstations=%d span_mm=%.6f"
          % (tag, a.warm, a.acc, a.warm + a.acc, nsamp, x.size, 1e3 * (x[-1] - x[0])))
    print("SETTLE alpha_lin=%.6f alpha_lo=%.6f alpha_hi=%.6f deficit_pct=%.6f "
          "amp_taper_pct=%.6f s_ratio=%.9f c1=%.6e c2=%.6e db=%.6f"
          % (mt["alpha_lin"], mt["alpha_lo"], mt["alpha_hi"],
             100.0 * (1.0 - mt["ratio"]), 100.0 * (1.0 - np.sqrt(mt["ratio"])),
             mt["ratio"], mt["c1"], mt["c2"],
             10.0 * np.log10(np.abs(s1)[-1] / np.abs(s1)[0])))
    print("SETTLE2 pair2_alpha_lin=%.6f pair3_alpha_lin=%.6f pair2_c2=%.6e pair3_c2=%.6e "
          "pair2_deficit_pct=%.6f pair3_deficit_pct=%.6f"
          % (m2["alpha_lin"], m3["alpha_lin"], m2["c2"], m3["c2"],
             100.0 * (1.0 - m2["ratio"]), 100.0 * (1.0 - m3["ratio"])))

    # ---- MODEL: the settling prediction at this run's own warm/acc ----------
    tau = (x - x_port) / (C0 * dt)
    A, kbin = _station_amp(tau, f, dt, a.warm, a.acc)
    S = A ** 2
    pS = np.polyfit(x, np.log(S), 2)
    done = a.warm + int(np.ceil(tau[-1]))
    ln_a = np.log(A / A[0])
    print("MODEL tag=%s v=c0 kbin=%.6f tau_steps=%.3f..%.3f ramp_done_n=%d window_end_n=%d "
          "settled_samples=%d"
          % (tag, kbin, tau[0], tau[-1], done, a.warm + a.acc - 1,
             max(0, a.warm + a.acc - 1 - done)))
    print("MODEL amp_taper_pct=%.6f deficit_pct=%.6f c2=%.6e c1=%.6e amp_ratio=%.9f "
          "s_ratio=%.9f quad_resid_rms=%.6e"
          % (100.0 * (1.0 - A[-1] / A[0]), 100.0 * (1.0 - S[-1] / S[0]),
             pS[0], pS[1], A[-1] / A[0], S[-1] / S[0],
             np.sqrt(np.mean((ln_a - np.polyval(np.polyfit(x, ln_a, 2), x)) ** 2))))

    # ---- TEM: projected beta in ppm (tem_project.py) ------------------------
    try:
        rep, _prof, _data = tp.analyse(a.dump, a.ny, a.nz, a.k_strip, tuple(a.strip),
                                       CELL, tuple(a.x_window), k0, refine=a.refine)
        print("TEM tag=%s ppm=%+.3f half_first_ppm=%+.3f half_second_ppm=%+.3f "
              "drift_ppm=%+.3f ey_only_ppm=%+.3f alpha_tem=%+.6e alpha_se=%.3e "
              "resid_mean=%.4e"
              % (tag, rep["ppm_TEM"], rep["ppm_half_first"], rep["ppm_half_second"],
                 rep["ppm_split_delta"], rep["ey_only_ppm"], rep["alpha_TEM"],
                 rep["alpha_se"], rep["residual_mean"]))
    except Exception as exc:                      # noqa: BLE001 - never fail the table
        print("TEM tag=%s FAILED=%s" % (tag, type(exc).__name__))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
