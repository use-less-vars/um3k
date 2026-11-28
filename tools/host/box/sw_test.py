"""Standing-wave test on the MODAL carrier of one dump.

V = 1 + r exp(i(2bx + psi)) with r << 1  =>  the ln|V| ripple has amplitude r
and the phase ripple has amplitude r (each ptp 2r, NOT 4r).  The quadrature
amplitude of cos(2bx)/sin(2bx) therefore IS r; the briefing's "divide by 2" is a
factor-2 convention slip, so r_amp = q_ln / 2 is also printed, flagged.

usage: python3 tools/host/box/sw_test.py [DUMP.npz]
"""
from __future__ import annotations

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import tem_flux as tf          # noqa: E402
import ramp_gain as rg         # noqa: E402
import tem_project as tp       # noqa: E402

C0 = 299792458.0
DUMP = "temp/box_width/dump_box_base_pec.npz"


def _lin(x, y):
    return y - np.polyval(np.polyfit(x, y, 1), x)


def _quad(x, y, b):
    A = np.vstack([np.ones_like(x), x, np.cos(2 * b * x), np.sin(2 * b * x)]).T
    c, *_ = np.linalg.lstsq(A, y, rcond=None)
    return c[2], c[3], float(np.hypot(c[2], c[3])), float(np.linalg.cond(A))


def main(argv=None):
    dump = (list(argv) if argv is not None else sys.argv[1:]) or [DUMP]
    z = np.load(dump[0], allow_pickle=True)
    f = float(np.asarray(z["plane_f"]).ravel()[0])
    dt = float(np.asarray(z["plane_dt"]).ravel()[0])
    x = np.asarray(z["plane_station_x"], dtype=float).ravel()
    x_port = float(np.asarray(z["x_port"]).ravel()[0])
    k0 = 2.0 * np.pi * f / C0
    A = tp.project(tp.load_dump(dump[0], None),
                   tp.laplace_tem(48, 33, 6, 18, 30, cell=tf.CELL, refine=2))["A"]
    G1 = rg.gains(x, x_port, 2400, 1350, f, dt)["G1"].real
    ph = np.unwrap(np.angle(A))
    beta = -np.polyfit(x, ph, 1)[0]
    ph_r, ln_r = _lin(x, ph), _lin(x, np.log(np.abs(A) / G1))
    print("SWSETUP n=%d f=%.6f dt=%.9e k0=%.6f beta=%.9f beta_ppm=%+.3f "
          "ph_res_rms=%.6e ln_res_rms=%.6e"
          % (x.size, f, dt, k0, beta, 1e6 * (beta / k0 - 1.0),
             np.sqrt(np.mean(ph_r ** 2)), np.sqrt(np.mean(ln_r ** 2))))
    q = {}
    for lbl, b in (("beta", beta), ("1.02beta", 1.02 * beta), ("0.98beta", 0.98 * beta)):
        cp, sp, qp, cnd = _quad(x, ph_r, b)
        cl, sl, ql, cnd2 = _quad(x, ln_r, b)
        q[lbl] = (qp, ql)
        print("SWTERM b=%s b_ppm=%+.3f ph_cos=%+.6e ph_sin=%+.6e ph_quad=%+.6e "
              "ln_cos=%+.6e ln_sin=%+.6e ln_quad=%+.6e cond=%.4f/%.4f"
              % (lbl, 1e6 * (b / k0 - 1.0), cp, sp, qp, cl, sl, ql, cnd, cnd2))
    jt = {k: v[0] + v[1] for k, v in q.items()}   # joint ph+ln objective
    peak = jt["beta"] > max(jt["1.02beta"], jt["0.98beta"])
    qp, ql = q["beta"]
    r = ql
    ratio = ql / qp if qp else float("nan")
    ok = peak and 0.5 < ratio < 2.0 and 1e-4 < r < 1.0
    print("SWPHYS r=q_ln=%.6e q_ph=%.6e q_ln_over_q_ph=%.4f r_amp_briefing=q_ln/2=%.6e "
          "peak_at_beta=%s (ln|V| and phase ripple each have amplitude r; ptp=2r)"
          % (ql, qp, ratio, 0.5 * ql, peak))
    print("SW tag=base verdict=%s r=%.6e reflection_db=%+.3f beta_ppm_full_span=%+.3f "
          "ratio_qln_qph=%.4f"
          % ("CONFIRMED" if ok else "ARTEFACT", r, 20.0 * np.log10(r),
             1e6 * (beta / k0 - 1.0), ratio))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
