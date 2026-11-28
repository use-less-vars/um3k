"""Per-station probe-ramp gain G(x) of the settling dump, and its removal.

WHY.  Every settling dump is taken with the source turned on through a linear
ramp of `warm` steps (emfit/studies.py:3806-3808) and the accumulation window
opens at n = warm (studies.py:3838).  A station lagged tau steps behind the port
sees the ramp tau steps late, so inside the window its phasor is short by a
tau-dependent gain G(x) < 1 that has nothing to do with attenuation.  The
reduction's own forward model (settle_reduce.py:_station_amp) is

    P(tau) = sum_j ramp(m_j) cos(w m_j) exp(-2j pi k j / acc)
    m_j = (warm + j) - tau,  w = 2 pi f dt,  k = f dt acc,

so with the two counter-rotating branches split out

    P = 0.5 A (Kp + Km),  Kp = sum ramp exp(+iw m) exp(-iw j)   (co-propagating)
                          Km = sum ramp exp(-iw m) exp(-iw j)   (ghost)
    Kp = exp(i w warm) S0  with S0 = sum ramp  (Kp real up to a fixed phase)

and the two gains used here are

    G1 = Kp / Kp_flat = S0 / acc              real: the classic window-mean gain
    G2 = (Kp + Km) / (Kp_flat + Km_flat)      complex: exact, ghost included

(_flat = the same expression with ramp == 1, which is the infinite/rectangular
window the phasor is supposed to represent.)  Both are exactly 1 on a flat ramp,
so neither can bias a flat-window run; G1 is 1 whenever the ghost is negligible,
i.e. the 2k = 8 integer-bin cancellation holds.  G1 is REAL, so dividing it out
is an amplitude-only correction; G2 is complex and also removes the ramp's own
+-omega leakage.

The per-station flux is quadratic in the fields (E conj(H)), so the gain enters
the flux phasor SQUARED: s1_corrected = s1 / G**2, while the projected field
amplitude is A_corrected = A / G.  Both are applied below.

VALIDATION.  --synthetic rebuilds P from that same forward model with A = 1 and
with a complex A, checks P/G2 against the flat-window phasor of the same tau
(gate: relative error < 1e-6) and checks that both gains are exactly 1 on a flat
ramp (gate: 1e-12), then prints one SYNTH ... PASS|FAIL line.

usage:
  python3 tools/host/box/ramp_gain.py DUMP.npz --warm 2400 --acc 1350 --synthetic
  python3 tools/host/box/ramp_gain.py DUMP.npz --warm 2400 --acc 1350 --tag base
"""
from __future__ import annotations

import argparse
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import tem_flux as tf          # noqa: E402
import tem_project as tp       # noqa: E402

C0 = 299792458.0
COMPS = ("Ey", "Ez", "Ex", "Hy", "Hz", "Hx")


# --------------------------------------------------------------------- kernels
def _ramp(m, warm, flat=False):
    if flat:
        return np.ones_like(m)
    return np.where(m < 0.0, 0.0, np.clip((m + 1.0) / float(warm), 0.0, 1.0))


def _lattice(x, x_port, warm, acc, f, dt, flat=False):
    j = np.arange(acc, dtype=float)[None, :]
    tau = ((np.asarray(x, dtype=float) - x_port) / (C0 * dt))[:, None]
    n = float(warm) + j
    m = n - tau
    r = _ramp(m, warm, flat)
    w = 2.0 * np.pi * f * dt
    kern = np.exp(-2j * np.pi * (f * dt * acc) * j / float(acc))   # = exp(-iw j)
    return r, m, w, kern, tau[:, 0]


def kernels(x, x_port, warm, acc, f, dt, flat=False):
    """Kp, Km, S0, tau of the reduction's forward model at every station."""
    r, m, w, kern, tau = _lattice(x, x_port, warm, acc, f, dt, flat)
    Kp = np.sum(r * np.exp(+1j * w * m) * kern, axis=1)
    Km = np.sum(r * np.exp(-1j * w * m) * kern, axis=1)
    return Kp, Km, np.sum(r, axis=1), tau


def gains(x, x_port, warm, acc, f, dt):
    """G1 (real, window mean) and G2 (complex, exact) per station."""
    Kp, Km, S0, tau = kernels(x, x_port, warm, acc, f, dt)
    Kpf, Kmf, S0f, _ = kernels(x, x_port, warm, acc, f, dt, flat=True)
    return dict(tau=tau, S0=S0, G1=Kp / Kpf, G2=(Kp + Km) / (Kpf + Kmf),
                Kp=Kp, Km=Km, Kpf=Kpf, Kmf=Kmf)


def synth(x, x_port, warm, acc, f, dt, A=1.0 + 0.0j):
    """P from the forward model, and the flat-window phasor of the same tau."""
    r, m, w, kern, tau = _lattice(x, x_port, warm, acc, f, dt, flat=False)
    rf = _ramp(m, warm, flat=True)
    P = np.sum(r * np.cos(w * m) * kern, axis=1)
    ref = np.sum(rf * np.cos(w * m) * kern, axis=1)
    return A * P, A * ref


# ------------------------------------------------------------------------ fits
def fits(x, mag):
    """ln|S| linear + quadratic in x, and the half-window linear split."""
    ok = np.isfinite(mag) & (mag > 0.0)
    xo, ln = np.asarray(x, float)[ok], np.log(mag[ok])
    p1 = np.polyfit(xo, ln, 1)
    p2 = np.polyfit(xo, ln, 2)
    h = xo.size // 2
    return dict(n=int(xo.size), alpha_lin=-0.5 * p1[0],
                alpha_lo=-0.5 * (p2[1] + 2.0 * p2[0] * xo[0]),
                alpha_hi=-0.5 * (p2[1] + 2.0 * p2[0] * xo[-1]),
                half_first=-0.5 * np.polyfit(xo[:h], ln[:h], 1)[0],
                half_second=-0.5 * np.polyfit(xo[h:], ln[h:], 1)[0],
                ratio=mag[ok][-1] / mag[ok][0])


def _flux(d):
    """tem_flux pairing (i) per station, complex (settle_reduce.py: SETTLE)."""
    Ey = np.asarray(d["plane_Ey"], dtype=complex)
    Ez = np.asarray(d["plane_Ez"], dtype=complex)
    Hy = np.asarray(d["plane_Hy"], dtype=complex)
    Hz = np.asarray(d["plane_Hz"], dtype=complex)
    f = float(np.asarray(d["plane_f"]).ravel()[0])
    dt = float(np.asarray(d["plane_dt"]).ravel()[0])
    corr = np.exp(+1j * np.pi * f * dt) if dt else 1.0
    return tf.s_x(Ey, Hz * corr, tf.z_to_nodes(tf.y_to_centres(Ez)),
                  tf.z_to_nodes(tf.y_to_centres(Hy * corr)))


def _synth_gate(x, x_port, warm, acc, f, dt, tag):
    P, ref = synth(x, x_port, warm, acc, f, dt)
    Pc, refc = synth(x, x_port, warm, acc, f, dt, A=0.66 * np.exp(0.37j))
    g = gains(x, x_port, warm, acc, f, dt)
    e1 = np.max(np.abs(P / g["G1"] - ref)) / np.max(np.abs(ref))
    e2 = np.max(np.abs(P / g["G2"] - ref)) / np.max(np.abs(ref))
    e3 = np.max(np.abs(Pc / g["G2"] - refc)) / np.max(np.abs(refc))
    # flat-ramp limb: tau <= 1 leaves ramp == 1 across the whole window, so the
    # 2k = 8 integer-bin cancellation must make both gains exactly unity
    xf = x_port + np.array([0.0, 0.5, 1.0]) * C0 * dt
    gf = gains(xf, x_port, warm, acc, f, dt)
    d1 = np.max(np.abs(gf["G1"] - 1.0))
    d2 = np.max(np.abs(gf["G2"] - 1.0))
    Pf, rf = synth(xf, x_port, warm, acc, f, dt)
    e4 = np.max(np.abs(Pf - rf)) / np.max(np.abs(rf))
    print("SYNTH tag=%s n=%d warm=%d acc=%d kbin=%.9f rel_gain1=%.3e rel_gain2=%.3e "
          "rel_gain2_complex_A=%.3e flat_G1_maxdev=%.3e flat_G2_maxdev=%.3e "
          "flat_phasor_dev=%.3e"
          % (tag, np.size(x), warm, acc, f * dt * acc, e1, e2, e3, d1, d2, e4))
    ok = (e2 < 1e-6) and (e3 < 1e-6) and (d1 < 1e-12) and (d2 < 1e-12) and (e4 < 1e-12)
    print("SYNTH tag=%s %s" % (tag, "PASS" if ok else "FAIL"))
    return 0 if ok else 1


# ------------------------------------------------------------------------ main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("dump")
    ap.add_argument("--warm", type=int, required=True)
    ap.add_argument("--acc", type=int, required=True)
    ap.add_argument("--tag", default=None)
    ap.add_argument("--synthetic", action="store_true",
                    help="known-answer test from the forward model, no data used")
    ap.add_argument("--x-window", type=float, nargs=2,
                    default=(0.068533333333333333, 0.1048),
                    help="tem_project operative window, metres (default: the 257:393 one)")
    ap.add_argument("--ny", type=int, default=None,
                    help="y CELLS (default: read off the dump, tf.mesh_of)")
    ap.add_argument("--nz", type=int, default=None,
                    help="z CELLS (default: read off the dump)")
    ap.add_argument("--k-strip", type=int, default=None,
                    help="strip height in z cells (default: n_sub, off the dump)")
    ap.add_argument("--strip", type=int, nargs=2, default=None,
                    metavar=("J0", "J1"),
                    help="strip node range in y, inclusive (default: off the dump)")
    ap.add_argument("--refine", type=int, default=2)
    ap.add_argument("--dump-out", default=None,
                    help="write the stage-gain corrected dump here (fields / G1) so "
                         "settle_reduce.py and tem_project.py can be re-run on it")
    a = ap.parse_args(argv)

    tag = a.tag or os.path.splitext(os.path.basename(a.dump))[0]
    d = np.load(a.dump, allow_pickle=True)
    f = float(np.asarray(d["plane_f"]).ravel()[0])
    dt = float(np.asarray(d["plane_dt"]).ravel()[0])
    x = np.asarray(d["plane_station_x"], dtype=float).ravel()
    x_port = float(np.asarray(d["x_port"]).ravel()[0])
    k0 = 2.0 * np.pi * f / C0
    g = gains(x, x_port, a.warm, a.acc, f, dt)
    me = tf.mesh_of(d)          # cell / n_sub / ny / nz / strip, read OFF the dump
    ny = a.ny if a.ny is not None else me["ny"]
    nz = a.nz if a.nz is not None else me["nz"]
    ks = a.k_strip if a.k_strip is not None else me["k_strip"]
    st = tuple(a.strip) if a.strip is not None else me["strip"]

    print("RAMPGAIN tag=%s warm=%d acc=%d nsteps=%d nstations=%d span_mm=%.6f "
          "kbin=%.9f two_kbins=%d"
          % (tag, a.warm, a.acc, a.warm + a.acc, x.size, 1e3 * (x[-1] - x[0]),
             f * dt * a.acc, int(round(2.0 * f * dt * a.acc))))
    print("RAMPGAIN tag=%s tau_steps=%.3f..%.3f ramp_done_n=%d window_end_n=%d "
          "settled_samples=%d"
          % (tag, g["tau"][0], g["tau"][-1],
             a.warm + int(np.ceil(g["tau"][-1])), a.warm + a.acc - 1,
             max(0, a.warm + a.acc - 1 - (a.warm + int(np.ceil(g["tau"][-1]))))))
    print("GAIN tag=%s G1_first=%.9f G1_last=%.9f G1_min=%.9f G1_max=%.9f "
          "G1_imag_max=%.3e G2_abs_min=%.9f G2_abs_max=%.9f G2_imag_max=%.3e "
          "G2_minus_G1_max=%.3e pred_amp_taper_pct=%.6f"
          % (tag, g["G1"].real[0], g["G1"].real[-1], g["G1"].real.min(),
             g["G1"].real.max(), np.max(np.abs(g["G1"].imag)),
             np.abs(g["G2"]).min(), np.abs(g["G2"]).max(),
             np.max(np.abs(g["G2"].imag)), np.max(np.abs(g["G2"] - g["G1"])),
             100.0 * (1.0 - g["G1"].real[-1] / g["G1"].real[0])))

    print("MESH tag=%s cell=%.10e n_sub=%d ny=%d nz=%d k_strip=%d strip=%d..%d"
          % (tag, me["cell"], me["n_sub"], ny, nz, ks, st[0], st[1]))

    if a.synthetic:
        return _synth_gate(x, x_port, a.warm, a.acc, f, dt, tag)

    # ---- the measured per-station phasor: the x-flux, quadratic in the fields
    s1 = _flux(d)
    data = tp.load_dump(a.dump, tuple(a.x_window))
    prof = tp.laplace_tem(ny, nz, ks, st[0], st[1], cell=me["cell"],
                          refine=a.refine)
    gw = gains(data["x"], x_port, a.warm, a.acc, f, dt)
    xs = data["x"]
    h = xs.size // 2
    mf0 = fits(x, np.abs(s1))
    print("FLUX tag=%s n=%d alpha_lin=%.6f alpha_lo=%.6f alpha_hi=%.6f "
          "amp_taper_pct=%.6f s_ratio=%.9f"
          % (tag, mf0["n"], mf0["alpha_lin"], mf0["alpha_lo"], mf0["alpha_hi"],
             100.0 * (1.0 - np.sqrt(mf0["ratio"])), mf0["ratio"]))

    stages = (("raw", None, None), ("gain", g["G1"], gw["G1"]),
              ("gain2", g["G2"], gw["G2"]))
    for name, Gf, Gw in stages:
        sc = s1 if Gf is None else s1 / (Gf ** 2)
        mf = fits(x, np.abs(sc))
        dd = dict(data)
        for comp in COMPS:
            if comp in data:
                dd[comp] = data[comp] if Gw is None else data[comp] / Gw[:, None, None]
        p = tp.project(dd, prof)
        ph = tp.phase_beta(xs, p["A"], k0)
        al = tp.alpha_of(xs, p["A"])
        b1 = tp.phase_beta(xs[:h], p["A"][:h], k0)
        b2 = tp.phase_beta(xs[h:], p["A"][h:], k0)
        print("FIT tag=%s stage=%s nflux=%d flux_alpha_lin=%.6f flux_alpha_lo=%.6f "
              "flux_alpha_hi=%.6f flux_half_first=%.6f flux_half_second=%.6f "
              "flux_amp_taper_pct=%.6f alpha_tem=%+.6e alpha_se=%.3e ppm=%+.3f "
              "ppm_half_first=%+.3f ppm_half_second=%+.3f ppm_split=%+.3f beta_k0=%.9f"
              % (tag, name, mf["n"], mf["alpha_lin"], mf["alpha_lo"], mf["alpha_hi"],
                 mf["half_first"], mf["half_second"],
                 100.0 * (1.0 - np.sqrt(mf["ratio"])), al["alpha"], al["se"],
                 ph["ppm"], b1["ppm"], b2["ppm"], b2["ppm"] - b1["ppm"],
                 ph["beta"] / k0))

    if a.dump_out:
        out = {k: d[k] for k in d.files}
        for comp in COMPS:
            key = "plane_" + comp
            if key in out:
                out[key] = out[key] / g["G1"].real[:, None, None]
        out["ramp_gain_G1"] = g["G1"].real
        out["ramp_gain_tau"] = g["tau"]
        np.savez(a.dump_out, **out)
        print("DUMPOUT tag=%s path=%s" % (tag, a.dump_out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
