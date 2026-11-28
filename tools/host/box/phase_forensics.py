"""Forensics on the PHASE of one settling dump: is the beta wobble the estimator?

Item 1 as briefed (the three settle_reduce.py pairings) is printed first, but the
flux phasor is E conj(H): for a single travelling wave its phase is the E-H
RELATIVE phase, x-independent, so it cannot carry beta.  Measured below: its
slope is 0.03 rad/m against k0 = 122.1, i.e. three pairings that agree on *zero*
tilt to 15 ppm -- a useful null, not a beta.  The beta forensics therefore run on
carriers that are linear in E (where the propagation phase lives): the modal TEM
projection (the operative one), the Ey-only projection, and the raw Ey phasor of
one strip cell.

Items: PAIR (3 flux pairings) / CARRIER (3 E-linear carriers) / PARITY (station
subsets) / TERM (cos2bx, sin2bx, (-1)**i sawtooth, quadratic) / CROSS
(amplitude-phase crosstalk, the standing-wave discriminant) / BETA (verdict).

usage: python3 tools/host/box/phase_forensics.py DUMP.npz --warm 2400 --acc 1350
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
import ramp_gain as rg         # noqa: E402
import tem_project as tp       # noqa: E402

C0 = 299792458.0


def _flux(Ey, Ez, Hy, Hz, mode):
    """The complex per-station x-flux; the three pairings are settle_reduce's."""
    if mode == 1:      # tem_flux.s_x with the y-centre / z-node H stagger
        ey, hz = Ey, Hz
        ez, hy = tf.z_to_nodes(tf.y_to_centres(Ez)), tf.z_to_nodes(tf.y_to_centres(Hy))
    elif mode == 2:    # the other stagger
        ey, hz = tf.z_to_centres(tf.y_to_nodes(Ey)), tf.z_to_centres(tf.y_to_nodes(Hz))
        ez, hy = Ez, Hy
    else:              # the index-aligned truncation to the common (ny, nz) block
        ny = min(a.shape[-2] for a in (Ey, Ez, Hy, Hz))
        nz = min(a.shape[-1] for a in (Ey, Ez, Hy, Hz))
        ey, hz = Ey[..., :ny, :nz], Hz[..., :ny, :nz]
        ez, hy = Ez[..., :ny, :nz], Hy[..., :ny, :nz]
    return 0.5 * np.sum(ey * np.conj(hz) - ez * np.conj(hy), axis=(-2, -1))


def _fit(x, s, k0):
    ph = np.unwrap(np.angle(s))
    p1 = np.polyfit(x, ph, 1)
    r = ph - np.polyval(p1, x)
    beta = -p1[0]                      # V ~ exp(-j beta x)
    return dict(beta=beta, ppm=1e6 * (beta / k0 - 1.0), slope=p1[0], ph=ph, res=r,
                rms=float(np.sqrt(np.mean(r * r))), ptp=float(np.ptp(r)),
                rmax=float(np.max(np.abs(r))))


def _terms(x, ph, beta, gi):
    """Least squares of cos(2bx), sin(2bx) and the (-1)**i sawtooth, + cond."""
    cols = {"cos2bx": np.cos(2 * beta * x), "sin2bx": np.sin(2 * beta * x),
            "alt": (-1.0) ** gi.astype(float)}
    A = np.vstack([np.ones_like(x), x] + list(cols.values())).T
    coef, *_ = np.linalg.lstsq(A, ph, rcond=None)
    amp = dict(zip(cols, coef[2:]))
    r = ph - A @ coef
    return amp, float(np.sqrt(np.mean(r * r))), float(np.ptp(r)), float(np.linalg.cond(A))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("dump")
    ap.add_argument("--warm", type=int, required=True)
    ap.add_argument("--acc", type=int, required=True)
    ap.add_argument("--tag", default=None)
    a = ap.parse_args(argv)
    tag = a.tag or os.path.splitext(os.path.basename(a.dump))[0]

    z = np.load(a.dump, allow_pickle=True)
    f = float(np.asarray(z["plane_f"]).ravel()[0])
    dt = float(np.asarray(z["plane_dt"]).ravel()[0])
    x = np.asarray(z["plane_station_x"], dtype=float).ravel()
    x_port = float(np.asarray(z["x_port"]).ravel()[0])
    k0 = 2.0 * np.pi * f / C0
    corr = np.exp(+1j * np.pi * f * dt)          # the half-step, as settle_reduce
    Ey = np.asarray(z["plane_Ey"], dtype=complex)
    Ez = np.asarray(z["plane_Ez"], dtype=complex)
    Hy = np.asarray(z["plane_Hy"], dtype=complex) * corr
    Hz = np.asarray(z["plane_Hz"], dtype=complex) * corr
    G1 = rg.gains(x, x_port, a.warm, a.acc, f, dt)["G1"]
    print("SETUP tag=%s n=%d warm=%d acc=%d f=%.6f dt=%.9e k0=%.6f k0dx=%.6f "
          "w_dt=%.6f dx_mm=%.6f span_mm=%.6f G1_imag_max=%.3e halfstep_rad=%.6e"
          % (tag, x.size, a.warm, a.acc, f, dt, k0, k0 * (x[1] - x[0]),
             2 * np.pi * f * dt, 1e3 * (x[1] - x[0]), 1e3 * (x[-1] - x[0]),
             np.max(np.abs(G1.imag)), np.pi * f * dt))

    # ---- item 1: the three flux pairings --------------------------------
    S, pp = {}, []
    for m in (1, 2, 3):
        S[m] = _flux(Ey, Ez, Hy, Hz, m) / G1 ** 2
        d = _fit(x, S[m], k0)
        pp.append(d["ppm"])
        print("PAIR tag=%s pairing=%d kind=flux beta_ppm=%+.3f slope_rad_per_m=%+.6f "
              "res_rms_rad=%.6e res_ptp_rad=%.6e res_max_rad=%.6e amp_taper_pct=%.6f"
              % (tag, m, d["ppm"], d["slope"], d["rms"], d["ptp"], d["rmax"],
                 100.0 * (1.0 - np.sqrt(np.abs(S[m][-1]) / np.abs(S[m][0])))))
    print("PAIRSPREAD tag=%s kind=flux ppm_min=%+.3f ppm_max=%+.3f ppm_spread=%.3f"
          % (tag, min(pp), max(pp), max(pp) - min(pp)))
    print("NOTE tag=%s flux_phase_is=E-H_relative_phase not_propagation_phase "
          "flux_slope_over_k0=%.6f -> flux_pairings_agree_on_zero_tilt_only"
          % (tag, _fit(x, S[1], k0)["slope"] / k0))

    # ---- carriers linear in E (the propagation phase) --------------------
    data = tp.load_dump(a.dump, None)
    me = tf.mesh_of(z)          # cell / n_sub / ny / nz / strip, read OFF the dump
    print("MESH tag=%s cell=%.10e n_sub=%d ny=%d nz=%d k_strip=%d strip=%d..%d"
          % (tag, me["cell"], me["n_sub"], me["ny"], me["nz"], me["k_strip"],
             me["strip"][0], me["strip"][1]))
    prof = tp.laplace_tem(me["ny"], me["nz"], me["k_strip"], me["strip"][0],
                          me["strip"][1], cell=me["cell"], refine=2)
    p = tp.project(data, prof)
    cars = {"A_modal": p["A"], "A_ey": p["A_y"],
            "ey_raw": Ey[:, Ey.shape[1] // 2, Ey.shape[2] // 2]}
    for name, c in cars.items():
        d = _fit(x, c, k0)
        print("CARRIER tag=%s carrier=%s beta_ppm=%+.3f slope_rad_per_m=%+.6f "
              "res_rms_rad=%.6e res_ptp_rad=%.6e res_max_rad=%.6e"
              % (tag, name, d["ppm"], d["slope"], d["rms"], d["ptp"], d["rmax"]))
    cp = [_fit(x, c, k0)["ppm"] for c in cars.values()]
    print("CARRIERSPREAD tag=%s ppm_min=%+.3f ppm_max=%+.3f ppm_spread=%.3f"
          % (tag, min(cp), max(cp), max(cp) - min(cp)))

    # ---- item 2: parity / staggering subsets ----------------------------
    i = np.arange(x.size)
    subs = [("even", i % 2 == 0), ("odd", i % 2 == 1), ("mod4_0", i % 4 == 0),
            ("mod4_1", i % 4 == 1), ("mod4_2", i % 4 == 2), ("mod4_3", i % 4 == 3),
            ("every3", i % 3 == 0)]
    for name in ("A_modal", "ey_raw"):
        c = cars[name]
        sp = []
        for sname, msk in subs:
            d = _fit(x[msk], c[msk], k0)
            sp.append(d["ppm"])
            print("PARITY tag=%s carrier=%s subset=%s n=%d beta_ppm=%+.3f "
                  "res_rms_rad=%.6e res_ptp_rad=%.6e"
                  % (tag, name, sname, int(msk.sum()), d["ppm"], d["rms"], d["ptp"]))
        print("PARITYSPREAD tag=%s carrier=%s ppm_min=%+.3f ppm_max=%+.3f "
              "ppm_spread=%.3f even_minus_odd=%+.3f"
              % (tag, name, min(sp), max(sp), max(sp) - min(sp), sp[0] - sp[1]))

    # ---- items 3-4: decomposition and amplitude/phase crosstalk ---------
    for name in ("A_modal", "ey_raw"):
        c = cars[name]
        d = _fit(x, c, k0)
        amp, rms2, ptp2, cond = _terms(x, d["ph"], d["beta"], i)
        ln = np.log(np.abs(c) / G1.real)
        lnr = ln - np.polyval(np.polyfit(x, ln, 1), x)
        q = np.polyfit(x, d["ph"], 2)
        aln, _, _, _ = _terms(x, lnr, d["beta"], i)
        print("TERM tag=%s carrier=%s amp_cos2bx_rad=%+.6e amp_sin2bx_rad=%+.6e "
              "amp_alt_rad=%+.6e alt_in_halfsteps=%+.4f amp_quad_rad=%+.6e "
              "cond=%.4e res_rms_after_rad=%.6e res_ptp_after_rad=%.6e"
              % (tag, name, amp["cos2bx"], amp["sin2bx"], amp["alt"],
                 amp["alt"] / (np.pi * f * dt), q[0] * (0.5 * (x[-1] - x[0])) ** 2,
                 cond, rms2, ptp2))
        print("CROSS tag=%s carrier=%s corr_ln_res_ph_res=%+.6f corr_ln_res_sin2bx=%+.6f "
              "corr_ln_res_alt=%+.6f ln_amp_cos2bx=%+.6e ln_amp_sin2bx=%+.6e "
              "sw_ratio_lncos_over_phsin=%.4f ln_res_ptp=%.6e ph_res_ptp=%.6e"
              % (tag, name, float(np.corrcoef(lnr, d["res"])[0, 1]),
                 float(np.corrcoef(lnr, amp["sin2bx"] * 0 + np.sin(2 * d["beta"] * x))[0, 1]),
                 float(np.corrcoef(lnr, (-1.0) ** i)[0, 1]),
                 aln["cos2bx"], aln["sin2bx"],
                 abs(aln["cos2bx"] / amp["sin2bx"]) if amp["sin2bx"] else np.nan,
                 float(np.ptp(lnr)), d["ptp"]))

    # ---- item 5: the defensible beta ------------------------------------
    dA = _fit(x, cars["A_modal"], k0)
    amp, _, _, _ = _terms(x, dA["ph"], dA["beta"], i)
    allppm = cp + pp
    spread = max(allppm) - min(allppm)
    sub_spread = max(abs(cp[0] - v) for v in cp[1:])
    lnA = np.log(np.abs(cars["A_modal"]) / G1.real)
    lnr = lnA - np.polyval(np.polyfit(x, lnA, 1), x)
    aln, _, _, _ = _terms(x, lnr, dA["beta"], i)
    sw = abs(aln["cos2bx"] / amp["sin2bx"]) if amp["sin2bx"] else np.nan
    est = spread > 100.0
    phys = abs(amp["sin2bx"]) > 1e-2 and 0.5 < sw < 2.0
    print("BETA tag=%s beta_over_k0_minus_1_ppm=%+.3f unc_ppm=%.3f "
          "carrier_spread_ppm=%.3f flux_pair_spread_ppm=%.3f alt_amp_rad=%.6e "
          "sin2bx_amp_rad=%.6e sw_ratio=%.4f verdict=%s"
          % (tag, dA["ppm"], 0.5 * max(spread, sub_spread), spread,
             max(pp) - min(pp), amp["alt"], amp["sin2bx"], sw,
             "ESTIMATOR" if est else ("PHYSICS" if phys else "UNDECIDED")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
