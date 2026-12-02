#!/usr/bin/env python3
"""Derived timing/phase error budget for the phase-referral gate (prospective v2 input).

Offline arithmetic over stored numbers only. No solver, no simulation, no host driver.
Every input is read from a file in the repo and its provenance is recorded in PROVENANCE.

Run:  python3 evidence/phase_budget/phase_budget.py [--json PATH]
"""
import json, math, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
J = lambda *p: os.path.join(ROOT, *p)

CAPTURE = J("tools/host/pulse-reflection/out/pulse_pec_capture.npz")
DRIVER = J("tools/host/pulse-reflection/run_pulse.py")
RESULT = J("evidence/referral_diagnostic/offline_referral_result_v1.json")
PROTOCOL = J("docs/prereg/offline_referral_protocol_v1.md")

PROVENANCE = {
    "dt_s": "pulse_pec_capture.npz key 'dt' = 5.084199652082656e-13; identical to run_pulse.py:47 DT_FROZEN (asserted below)",
    "f_hz": "pulse_pec_capture.npz key 'f_pulse' = 5.83e9; identical to run_pulse.py:52 F_PULSE (asserted below). "
            "NOT the CW tone 5.827786408e9 (run_pulse.py:52 comment)",
    "cells": "pulse_pec_capture.npz key 'cells' = [18, 60, 120, 200]",
    "T_beta_deg": "docs/prereg/offline_referral_protocol_v1.md:289-292 (section 3.6 pair table), per pair, "
                  "defined there as nominal * 0.007548 (line 353-354)",
    "dt_pair_steps": "docs/prereg/offline_referral_protocol_v1.md:341-348: dt_pair is the PEAK-TO-PEAK timing "
                     "uncertainty, = 8 steps from the design note's +/-4-step main-lobe agreement",
    "omega_dt_deg": "derived: degrees(2*pi*f*dt); equals 1.06707 deg printed at protocol:176-177 and protocol:347",
    "spc_steps_per_cell": "protocol:166-168 (t_ref_pec - t_inc = 2*(440-x)*spc: 1487.8/844 = 1.76280, "
                          "846.1/480 = 1.76271)",
    "settle_decay": "measured here from pulse_pec_capture.npz 'rec' (second-arrival peak / first-arrival peak, "
                    "one source round trip apart)",
    "image_leak": "computed here in closed form + numerically verified (real-tone negative-frequency image "
                  "inside a single DFT bin)",
    "self_test_psi": "evidence/referral_diagnostic/offline_referral_result_v1.json "
                     "self_test_NOT_a_protocol_result.no_attenuation_alpha_true_0.max_abs_psi_deg",
}

def load_inputs():
    import numpy as np
    z = np.load(CAPTURE)
    dt = float(z["dt"]); f = float(z["f_pulse"])
    cells = [int(c) for c in z["cells"]]; rec = z["rec"]
    src = open(DRIVER).read()
    dt_frozen = float(re.search(r"^DT_FROZEN\s*=\s*([0-9.eE+-]+)", src, re.M).group(1))
    f_pulse = float(re.search(r"^F_PULSE\s*=\s*([0-9.eE+-]+)", src, re.M).group(1))
    assert dt == dt_frozen, "dt in npz != run_pulse.py DT_FROZEN"
    assert f == f_pulse, "f_pulse in npz != run_pulse.py F_PULSE"
    res = json.load(open(RESULT))
    return dt, f, cells, rec, res

def main():
    dt, f, cells, rec, res = load_inputs()

    # ---- the scale factors -------------------------------------------------
    omega = 2.0 * math.pi * f
    phase_per_step_deg = math.degrees(omega * dt)          # omega*dt
    ps_per_deg = 1e12 / (360.0 * f)                        # 1 deg of phase = ? ps
    steps_per_ps = 1.0 / (dt * 1e12)

    # ---- the pairs, as stored ---------------------------------------------
    # T_beta per pair: protocol 3.6 table (the only place the three numbers are mapped to pairs)
    pairs = [
        {"pair": (60, 120), "status": "primary",   "T_beta_deg": 1.703, "nominal_deg": 225.632},
        {"pair": (120, 200), "status": "primary",  "T_beta_deg": 2.271, "nominal_deg": 300.843},
        {"pair": (18, 60),  "status": "conditional on A5 (NOT evaluated: A5 FAILED)", "T_beta_deg": 1.192, "nominal_deg": 157.943},
    ]
    # cross-check the T_beta values against nominal*0.007548 (protocol:353)
    for p in pairs:
        p["T_beta_check"] = p["nominal_deg"] * 0.007548
        p["T_beta_rel_residual"] = (p["T_beta_deg"] - p["T_beta_check"]) / p["T_beta_deg"]

    rows = []
    for p in pairs:
        dT_ps = p["T_beta_deg"] * ps_per_deg                   # omega*dT = T_beta
        dT_steps = dT_ps / (dt * 1e12)
        rows.append({
            "pair": list(p["pair"]), "status": p["status"],
            "T_beta_deg": p["T_beta_deg"],
            "T_beta_check_0p007548_nominal": p["T_beta_check"],
            "T_beta_rel_residual": p["T_beta_rel_residual"],
            "phase_per_step_deg": phase_per_step_deg,
            "dT_max_ps": dT_ps,
            "dT_max_steps": dT_steps,
            "required_pk_pk_steps": dT_steps,          # dt_pair is peak-to-peak (protocol:341)
            # conventions, all of them, labelled
            "conv_max_permitted_uncertainty_steps": dT_steps,
            "conv_standard_uncertainty_steps_2sigma": dT_steps / 2.0,
            "conv_peak_to_peak_steps": 2.0 * dT_steps,
            "steps_at_8_step_pk_pk": 8.0,
            "over_budget_factor_at_8_steps": 8.0 / dT_steps,
        })

    # ---- settle / multi-bounce from the stored capture ---------------------
    import numpy as np
    spc = 1487.8 / 844.0                                  # protocol:166-168
    round_trip_steps = 2.0 * (440 - 7) * spc              # source <-> PEC face
    t_inc = {18: 694.1, 60: 768.2, 120: 874.0, 200: 1015.0}   # protocol:166-168
    settle = []
    for i, c in enumerate(cells):
        a = np.abs(rec[:, i])
        def peak(tc, half=40):
            lo, hi = int(round(tc)) - half, int(round(tc)) + half
            return float(a[lo:hi].max()) if hi < len(a) else float("nan")
        p0 = peak(t_inc[c]); p1 = peak(t_inc[c] + round_trip_steps)
        ratio = p1 / p0
        n_rt_1pct = (math.log(0.01) / math.log(ratio)) if 0 < ratio < 1 else float("nan")
        settle.append({"cell": c, "first_arrival_peak": p0, "second_arrival_peak": p1,
                       "round_trip_steps": round_trip_steps,
                       "gain_per_round_trip": ratio,
                       "round_trips_for_1pct": n_rt_1pct,
                       "steps_for_1pct": n_rt_1pct * round_trip_steps if n_rt_1pct == n_rt_1pct else float("nan"),
                       "record_length_steps": len(a)})

    # ---- real-tone image leak inside one rectangular DFT bin ---------------
    # Z = sum_{n=0}^{N-1} A cos(w n dt + phi) exp(-i w n dt)  ->  (A N/2) e^{i phi} + image
    N = 547
    wdt = omega * dt
    # closed form of the image factor: D = sum exp(-i 2 w n dt)
    D = complex(0.0, 0.0)
    for n in range(N):
        D += complex(math.cos(-2 * wdt * n), math.sin(-2 * wdt * n))
    image_ratio = abs(D) / N
    # numeric verification over all image phases
    worst = 0.0; mean = 0.0; nsamp = 0
    for phi in [k * math.pi / 180.0 for k in range(0, 360, 1)]:
        Z = 0j
        for n in range(N):
            x = math.cos(wdt * n + phi)
            Z += x * complex(math.cos(-wdt * n), math.sin(-wdt * n))
        ideal = (N / 2.0) * complex(math.cos(phi), math.sin(phi))
        err = math.degrees(abs(math.atan2((Z / ideal).imag, (Z / ideal).real)))
        worst = max(worst, err); mean += err; nsamp += 1
    leak = {"N_samples": N, "cycles_in_window": f * N * dt,
            "image_ratio_closed_form": image_ratio,
            "worst_case_phase_bias_deg": worst, "mean_phase_bias_deg": mean / nsamp,
            "cycles_separating_tone_and_image": 2 * f * N * dt,
            "note": "deterministic, computable from the window alone -> correctable, not a noise floor"}

    # ---- noise requirement -------------------------------------------------
    noise = []
    for r in rows:
        need = 1.0 / math.tan(math.radians(r["T_beta_deg"]))     # sigma_phi ~ 1/SNR
        noise.append({"pair": r["pair"], "T_beta_rad": math.radians(r["T_beta_deg"]),
                      "SNR_needed_linear": need, "SNR_needed_dB": 20 * math.log10(need)})

    # ---- truncation-to-phase mapping --------------------------------------
    trunc = []
    for r in rows:
        eps = math.tan(math.radians(r["T_beta_deg"]))
        trunc.append({"pair": r["pair"], "residual_amplitude_fraction_allowed": eps})

    # ---- worst case --------------------------------------------------------
    prim = [r for r in rows if r["status"] == "primary"]
    worst_row = min(prim, key=lambda r: r["required_pk_pk_steps"])
    verdict = {
        "worst_primary_pair": worst_row["pair"],
        "worst_primary_T_beta_deg": worst_row["T_beta_deg"],
        "worst_primary_required_pk_pk_steps": worst_row["required_pk_pk_steps"],
        "proposed_1p6_steps_pk_pk": 1.6,
        "ratio_proposed_over_required_worst_primary": 1.6 / worst_row["required_pk_pk_steps"],
        "ratio_proposed_over_required_conditional_18_60": 1.6 / rows[2]["required_pk_pk_steps"],
        "ratio_proposed_over_required_120_200": 1.6 / rows[1]["required_pk_pk_steps"],
    }

    out = {
        "provenance": PROVENANCE,
        "scale": {"f_hz": f, "dt_s": dt, "omega_rad_s": omega,
                  "phase_per_step_deg": phase_per_step_deg,
                  "ps_per_deg": ps_per_deg, "steps_per_ps": steps_per_ps,
                  "deg_per_ps": 1.0 / ps_per_deg,
                  "cell_m": 2.6666666666666667e-4,
                  "deg_per_cell_round_trip": math.degrees(2 * 123.0633 * 2.6666666666666667e-4)},
        "pairs": rows, "settle": settle, "leak": leak, "noise": noise,
        "truncation": trunc, "verdict": verdict,
        "self_test_psi_deg": res["self_test_NOT_a_protocol_result"]["no_attenuation_alpha_true_0"]["max_abs_psi_deg"],
    }

    out_path = J("evidence/phase_budget/phase_budget.json")
    if "--json" in sys.argv:
        out_path = sys.argv[sys.argv.index("--json") + 1]
    with open(out_path, "w") as fh:
        json.dump(out, fh, indent=1)

    print("scale: f=%.12g Hz  dt=%.12g s  omega=%.10g rad/s" % (f, dt, omega))
    print("       omega*dt = %.6f deg/step   (1 step = %.6f ps)   1 deg = %.6f ps   1 ps = %.6f deg"
          % (phase_per_step_deg, dt * 1e12, ps_per_deg, 1.0 / ps_per_deg))
    print("pairs (T_beta, dT_max ps, dT_max steps = required pk-pk steps):")
    for r in rows:
        print("  %-9s T_beta=%.3f deg (nominal*0.007548=%.4f, rel.resid %.2e) dT=%.4f ps = %.4f steps | "
              "max-unc %.4f | std(2sig) %.4f | pk-pk %.4f | 8-step over budget %.3fx"
              % (str(tuple(r["pair"])), r["T_beta_deg"], r["T_beta_check_0p007548_nominal"],
                 r["T_beta_rel_residual"], r["dT_max_ps"], r["dT_max_steps"],
                 r["conv_max_permitted_uncertainty_steps"], r["conv_standard_uncertainty_steps_2sigma"],
                 r["conv_peak_to_peak_steps"], r["over_budget_factor_at_8_steps"]))
    print("settle (from capture): round_trip_steps=%.2f" % round_trip_steps)
    for s in settle:
        print("  cell %3d: p1/p0 = %.4f -> %s round trips for 1%% (%s steps of %d)"
              % (s["cell"], s["gain_per_round_trip"],
                 ("%.2f" % s["round_trips_for_1pct"]) if s["round_trips_for_1pct"] == s["round_trips_for_1pct"] else "n/a",
                 ("%.0f" % s["steps_for_1pct"]) if s["steps_for_1pct"] == s["steps_for_1pct"] else "n/a",
                 s["record_length_steps"]))
    print("leak: N=%d, %.4f cycles in window, image ratio %.5f (%.2f dB), worst-case phase bias %.4f deg, mean %.4f deg"
          % (leak["N_samples"], leak["cycles_in_window"], leak["image_ratio_closed_form"],
             20 * math.log10(leak["image_ratio_closed_form"]), leak["worst_case_phase_bias_deg"], leak["mean_phase_bias_deg"]))
    print("noise: SNR needed for T_beta: " + ", ".join(
        "%s %.1f (%.1f dB)" % (str(tuple(n["pair"])), n["SNR_needed_linear"], n["SNR_needed_dB"]) for n in noise))
    print("truncation: allowed residual fraction: " + ", ".join(
        "%s %.4f" % (str(tuple(t["pair"])), t["residual_amplitude_fraction_allowed"]) for t in trunc))
    print("worst primary pair %s needs %.4f steps pk-pk; 1.6 steps = %.3fx that; vs 18-60: %.3fx"
          % (str(tuple(verdict["worst_primary_pair"])), verdict["worst_primary_required_pk_pk_steps"],
             verdict["ratio_proposed_over_required_worst_primary"],
             verdict["ratio_proposed_over_required_conditional_18_60"]))
    print("self-test |psi| floor (protocol-run artefact): %.6f deg" % out["self_test_psi_deg"])
    print("wrote", os.path.relpath(out_path, ROOT))

if __name__ == "__main__":
    main()
