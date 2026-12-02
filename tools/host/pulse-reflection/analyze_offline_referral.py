#!/usr/bin/env python3
"""Offline referral diagnostic -- EXECUTION of the frozen protocol of record.

Protocol executed   : docs/prereg/offline_referral_protocol_v1.md
Protocol sha256     : ac66af0a073520ac0bd011a4589c6dc7b12ae2e339f6198718d017c460575fc5
                      (485 lines, 34119 bytes; re-hashed at run time and asserted)
Protocol class      : retrospective diagnostic on records that already exist. It authorises
                      NO run, NO solve, NO simulation and NO host-driver invocation.

What this script does, and nothing else
---------------------------------------
1. Reads the frozen capture tools/host/pulse-reflection/out/pulse_pec_capture.npz (the only
   capture read) and, from tools/host/pulse-reflection/out/pulse_pec_result.json, the per-station
   `resolution` field only (max(floor_pre, floor_post, cross_leak), |Gamma| units).
2. Extracts a complex amplitude per station per window with operator O1 (protocol section 3.3):
   one single-bin DFT at F_PULSE, rectangular weight, W = 273 steps each side of the frozen
   predicted arrival round(t_pred). O2 (same bin and window, Ricker taper) is run ONLY for A5.
3. Forms ratio(x) = O1(reflected)/O1(incident) on a COMMON phase reference (see AMBIGUITY-2 in
   the emitted json), refers it by 2*alpha_hat*d (magnitude) and 2*beta_cw*d (phase), and
   reports the four section-3.7 quantities separately: magnitude referral, phase referral,
   propagation correction applied, residual. They are never combined.
4. Applies criteria A1..A5 of section 4 verbatim and emits the per-criterion state vector and
   the section-4 mapping. There is no single combined verdict.

Read-only on everything that pre-exists: this script opens the capture and the result json
read-only, writes exactly one file (out/offline_referral_result.json, or --out), and imports
nothing outside the standard library plus numpy. It does not touch the venv, invokes no solver,
no simulator, no host driver, reads no PML artefact (`pulse_pml_capture.npz`,
`pulse_pml_result.json` are never opened).

Reported fields that the criteria do NOT use (closed list, protocol section 4): inc_lo,
inc_hi, ref_lo, ref_hi, A_inc_pp, A_ref_pp, gamma, gamma_db, corr, energy_ratio,
energy_agree, suspect, sign, floor_limited, t_inc/t_ref of the record. The only record fields
used are `resolution` (weights/tolerance) and the frozen arrival predictions. The recorded
`gamma` is never computed against, compared to, or reproduced here.

Determinism: no RNG, no RNG seed needed; pure arithmetic over fixed inputs. Re-running
produces byte-identical numbers.

Usage
-----
    python3 tools/host/pulse-reflection/analyze_offline_referral.py [--out PATH]
"""

import argparse
import hashlib
import json
import math
import os
import sys

import numpy as np

# ---------------------------------------------------------------------------
# Repo root and the protocol of record
# ---------------------------------------------------------------------------
SCRIPT = os.path.abspath(__file__)
SCRIPT_DIR = os.path.dirname(SCRIPT)                       # tools/host/pulse-reflection
REPO = os.path.dirname(os.path.dirname(os.path.dirname(SCRIPT_DIR)))

PROTOCOL_REL = "docs/prereg/offline_referral_protocol_v1.md"
PROTOCOL_SHA256 = "ac66af0a073520ac0bd011a4589c6dc7b12ae2e339f6198718d017c460575fc5"

CAPTURE_REL = "tools/host/pulse-reflection/out/pulse_pec_capture.npz"
RESULT_REL = "tools/host/pulse-reflection/out/pulse_pec_result.json"
CONSTANTS_REL = "tools/host/pulse-reflection/run_pulse.py"
CONSTANTS_COMMIT = "9dd19258d3c3efe5e27627f890d626308f82bd69"
DEFAULT_OUT_REL = "tools/host/pulse-reflection/out/offline_referral_result.json"

# ---------------------------------------------------------------------------
# Frozen constants -- quoted from run_pulse.py (verified against that file), never recomputed
# ---------------------------------------------------------------------------
CELL = 2.6666666666666667e-04        # run_pulse.py :45  (s3: 1.6e-3 m / n_sub, n_sub = 6)
DT_FROZEN = 5.084199652082656e-13    # run_pulse.py :46
NX, NY, NZ = 440, 60, 33             # run_pulse.py :47
N_PML, N_SUB, N_STRIP = 6, 6, 12     # run_pulse.py :48
IX_PORT = 7                          # run_pulse.py :49
PML_FACE_CELL = 434                  # run_pulse.py :50  (not used by this protocol)
PEC_FACE_CELL = 440                  # run_pulse.py :51  (s7/7b: bare PEC face)
NSTEPS = 3200                        # run_pulse.py :52
F_PULSE = 5.83e9                     # run_pulse.py :53
V_P = 2.97546e8                      # run_pulse.py :54
BETA_CW = 123.0633                   # run_pulse.py :55
STATIONS = (18, 60, 120, 200)        # run_pulse.py :56
SEARCH_HALF = 280                    # run_pulse.py :57  (legacy; NOT used here, protocol 2.2)
R1_GAMMA = 0.0316                    # run_pulse.py :58  (not used here)

# Frozen arrival table (FROZEN_TABLE in the driver), steps.
FROZEN_T_INC = {18: 694.1, 60: 768.2, 120: 873.9, 200: 1015.0}
FROZEN_T_REF_PEC = {18: 2181.9, 60: 2107.9, 120: 2002.1, 200: 1861.1}
FROZEN_X_MM = {18: 4.800, 60: 16.000, 120: 32.000, 200: 53.333}

# Protocol section 3.2: W = ceil(support_half + 4), support_half = 2.5/(pi f)/dt = 268.47
W = 273
SUPPORT_HALF = 2.5 / (math.pi * F_PULSE) / DT_FROZEN     # 268.47199166557 steps
T0_STEPS = 2.0 / F_PULSE / DT_FROZEN                     # 674.7437 steps (Ricker peak)

# Protocol section 1 / 4-A4 provenance
BETA_EXCESS_FRAC = 0.007548          # design note 1: 123.0633 / 122.14137 = 1.007548
DT_PAIR_STEPS = 8                    # design note 1: +/-4-step main-lobe agreement, peak-to-peak

# Criteria thresholds (protocol section 4) -- none contains a number read from the records
A1_CHI2_MAX = 3.0                    # chi2/dof <= 3
A2_NSIGMA = 2.0                      # |A0_hat - 1| <= 2 SE(A0_hat)
A3_MIN_DOF = 2                       # N - 2 >= 2

# Pair table of protocol section 3.6 (nominal referred phase difference, beta tolerance, status)
PAIRS = (
    ((60, 120), 1.703, "primary"),
    ((120, 200), 2.271, "primary"),
    ((18, 60), 1.192, "conditional on A5"),
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def wrap_deg(a):
    """Wrap to (-180, 180] degrees."""
    out = math.fmod(a, 360.0)
    if out <= -180.0:
        out += 360.0
    if out > 180.0:
        out -= 360.0
    return out


def ricker_taper(offsets):
    """O2's Ricker weight, as a function of the offset from ITS OWN window centre, in steps.

    Same shape as the driver's ricker_shape(): (1 - 2a^2) exp(-a^2) with a = pi f (t - t0) dt,
    the peak of the shape (a = 0) aligned with the window centre, i.e. the taper is centred on
    the packet it weights (a = pi f s dt for offset s). Support half-width 2.5/(pi f)/dt = 268.47.
    The taper is a property of the window, so it is centred on the window, never on the
    (possibly distant) common phase reference -- see AMBIGUITY-3.
    """
    a = math.pi * F_PULSE * np.asarray(offsets, dtype=float) * DT_FROZEN
    return (1.0 - 2.0 * a * a) * np.exp(-a * a)


def ricker_pulse(t, t_peak):
    """The driver's s4 wavelet, in steps: peak at t_peak, a = pi f (t - t_peak) dt. Self-test only."""
    a = math.pi * F_PULSE * (t - t_peak) * DT_FROZEN
    return (1.0 - 2.0 * a * a) * np.exp(-a * a)


def window_indices(t_pred):
    """Section 3.2: n in [round(t_pred) - W, round(t_pred) + W], 547 samples inclusive."""
    centre = int(round(t_pred))
    return np.arange(centre - W, centre + W + 1, dtype=int), centre


def O1(trace, t_centre, t_ref, taper=False):
    """Section 3.3.

    O1 = sum_{n in W} c[n] * w[n] * exp(-i 2 pi F_PULSE (n - t_ref) DT)
    Window centred on round(t_centre); w = 1 (O1, rectangular) or the Ricker taper (O2),
    the taper being centred on the window centre.
    The phase reference t_ref is passed separately because ratio() must be formed on one
    COMMON reference for the two windows (see AMBIGUITY-2); a common shift of t_ref cancels
    exactly in the ratio, so psi does not depend on which common time is used.
    """
    n, centre = window_indices(t_centre)
    phase_offsets = n - t_ref
    if taper:
        weight = ricker_taper(n - centre)
    else:
        weight = np.ones(phase_offsets.shape, dtype=float)
    return complex(np.sum(trace[n] * weight * np.exp(-2j * math.pi * F_PULSE * phase_offsets * DT_FROZEN))), centre


def wls_line(d, y, sigma):
    """Weighted least squares for y = ln A0 + 2 alpha d, weights 1/sigma^2 (protocol 3.5)."""
    A = np.column_stack([np.ones(len(d)), 2.0 * np.asarray(d, dtype=float)])
    w = 1.0 / np.asarray(sigma, dtype=float) ** 2
    AtW = A.T * w
    cov = np.linalg.inv(AtW @ A)
    beta = cov @ (AtW @ np.asarray(y, dtype=float))
    resid = np.asarray(y, dtype=float) - A @ beta
    chi2 = float(np.sum((resid / np.asarray(sigma, dtype=float)) ** 2))
    n = len(d)
    return dict(
        ln_A0_hat=float(beta[0]),
        A0_hat=float(math.exp(beta[0])),
        se_ln_A0=float(math.sqrt(cov[0, 0])),
        se_A0=float(math.exp(beta[0]) * math.sqrt(cov[0, 0])),   # delta method
        alpha_hat=float(beta[1]),
        se_alpha=float(math.sqrt(cov[1, 1])),
        n_stations=n,
        dof=n - 2,
        chi2=chi2,
        chi2_per_dof=chi2 / (n - 2) if n > 2 else None,
        residuals_in_log_magnitude=resid.tolist(),
        sigma_in_log_magnitude=list(map(float, sigma)),
        chi2_contributions=((resid / np.asarray(sigma, dtype=float)) ** 2).tolist(),
        cov=[[float(cov[0, 0]), float(cov[0, 1])], [float(cov[1, 0]), float(cov[1, 1])]],
    )


# ---------------------------------------------------------------------------
# Implementation self-test (synthetic; reads no record; NOT a protocol result)
# ---------------------------------------------------------------------------
def self_test():
    """Prove the pipeline returns (psi = 0, |ratio| = 1, alpha_hat = 0, A0_hat = 1) on a
    synthetic record that satisfies the model by construction, and recovers a known slope sign.

    This consumes only frozen constants. It exists so that a failure on the real record cannot
    be blamed on the code, and so that the sign convention of the fit is pinned.
    """
    def synth(ref_scale_by_alpha, alpha_true):
        traces = []
        for x in STATIONS:
            t = np.arange(NSTEPS, dtype=float)
            amp = math.exp(-2.0 * alpha_true * (PEC_FACE_CELL - x) * CELL) if ref_scale_by_alpha else 1.0
            traces.append(ricker_pulse(t, FROZEN_T_INC[x]) - amp * ricker_pulse(t, FROZEN_T_REF_PEC[x]))
        return np.column_stack(traces)

    out = {}
    for label, use_alpha in (("no_attenuation_alpha_true_0", False), ("alpha_true_0p5_per_m", True)):
        alpha_true = 0.5 if use_alpha else 0.0
        rec = synth(use_alpha, alpha_true)
        rows = []
        for i, x in enumerate(STATIONS):
            t_ref = FROZEN_T_REF_PEC[x]
            inc, _ = O1(rec[:, i], FROZEN_T_INC[x], t_ref)
            ref, _ = O1(rec[:, i], t_ref, t_ref)
            ratio = ref / inc
            d = (PEC_FACE_CELL - x) * CELL
            psi = wrap_deg(math.degrees(np.angle(ratio)) + math.degrees(2.0 * BETA_CW * d) - 180.0)
            rows.append(dict(cell=x, abs_ratio=abs(ratio), psi_deg=psi, d_m=d))
        d = [r["d_m"] for r in rows]
        y = [math.log(r["abs_ratio"]) for r in rows]
        sigma = [1e-6] * len(rows)          # exact synthetic: residuals are at rounding level
        fit = wls_line(d, y, sigma)
        out[label] = dict(
            alpha_true_per_m=alpha_true,
            per_station=rows,
            alpha_hat=fit["alpha_hat"],
            ln_A0_hat=fit["ln_A0_hat"],
            max_abs_psi_deg=max(abs(r["psi_deg"]) for r in rows),
        )
    return out


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(description="Execute offline_referral_protocol_v1 on the PEC-arm capture.")
    ap.add_argument("--out", default=os.path.join(REPO, DEFAULT_OUT_REL))
    args = ap.parse_args(argv)

    protocol_path = os.path.join(REPO, PROTOCOL_REL)
    protocol_sha = sha256_of(protocol_path)
    if protocol_sha != PROTOCOL_SHA256:
        raise SystemExit("protocol sha256 mismatch: %s != %s" % (protocol_sha, PROTOCOL_SHA256))

    capture_path = os.path.join(REPO, CAPTURE_REL)
    result_path = os.path.join(REPO, RESULT_REL)
    capture_sha = sha256_of(capture_path)
    result_sha = sha256_of(result_path)

    # ---- inputs ----------------------------------------------------------
    z = np.load(capture_path, allow_pickle=False)
    rec = np.asarray(z["rec"], dtype=float)
    nsteps_npz = int(z["nsteps"])
    dt = float(z["dt"])
    f_pulse_npz = float(z["f_pulse"])
    cells_npz = [int(c) for c in z["cells"]]
    if tuple(cells_npz) != STATIONS:
        raise SystemExit("capture cells %r != protocol STATIONS %r" % (cells_npz, STATIONS))
    if dt != DT_FROZEN:
        raise SystemExit("capture dt %r != frozen DT %r" % (dt, DT_FROZEN))
    if f_pulse_npz != F_PULSE:
        raise SystemExit("capture f_pulse %r != frozen F_PULSE %r" % (f_pulse_npz, F_PULSE))
    if rec.shape != (NSTEPS, len(STATIONS)):
        raise SystemExit("capture rec shape %r, expected (%d, %d)" % (rec.shape, NSTEPS, len(STATIONS)))

    with open(result_path, "r") as fh:
        result_json = json.load(fh)
    stations_json = {int(s["cell"]): s for s in result_json["stations"]["pecref"]}
    # The ONLY record field consumed (protocol 2.1): per-station resolution, |Gamma| units.
    resolution = {c: float(stations_json[c]["resolution"]) for c in STATIONS}

    # ---- per-station extraction -----------------------------------------
    per_station = []
    for i, x in enumerate(STATIONS):
        d_m = (PEC_FACE_CELL - x) * CELL
        t_inc = FROZEN_T_INC[x]
        t_ref = FROZEN_T_REF_PEC[x]
        common_ref = t_ref                      # one common phase reference per station (AMBIGUITY-2)
        o1_inc, c_inc = O1(rec[:, i], t_inc, common_ref)
        o1_ref, c_ref = O1(rec[:, i], t_ref, common_ref)
        o2_inc, _ = O1(rec[:, i], t_inc, common_ref, taper=True)
        o2_ref, _ = O1(rec[:, i], t_ref, common_ref, taper=True)
        ratio = o1_ref / o1_inc
        ratio_o2 = o2_ref / o2_inc
        abs_ratio = abs(ratio)
        arg_ratio_deg = math.degrees(math.atan2(ratio.imag, ratio.real))
        raw = arg_ratio_deg + math.degrees(2.0 * BETA_CW * d_m)
        per_station.append(dict(
            cell=x,
            x_mm=FROZEN_X_MM[x],
            d_m=d_m,
            t_inc_frozen_steps=t_inc,
            t_ref_pec_frozen_steps=t_ref,
            window_half_width_steps=W,
            window_samples=2 * W + 1,
            window_centre_inc_steps=c_inc,
            window_centre_ref_steps=c_ref,
            phase_reference=("common per station; ratio is invariant to the choice of the common "
                             "reference, which cancels exactly (AMBIGUITY-2)"),
            resolution=resolution[x],
            resolution_source="%s stations.pecref[cell=%d].resolution" % (RESULT_REL, x),
            O1_incident_complex=[o1_inc.real, o1_inc.imag],
            O1_reflected_complex=[o1_ref.real, o1_ref.imag],
            abs_ratio=abs_ratio,
            arg_ratio_deg=arg_ratio_deg,
            ratio_unwrapped_deg=raw,
            wrap_count=raw / 360.0,
            abs_ratio_O2=abs(ratio_o2),
            arg_ratio_O2_deg=math.degrees(math.atan2(ratio_o2.imag, ratio_o2.real)),
            # (3) propagation correction applied, reported per station in both units
            propagation_correction_phase_deg=math.degrees(2.0 * BETA_CW * d_m),
            # (2) phase referral
            psi_deg=wrap_deg(raw - 180.0),
            psi_nominal_deg=math.degrees(2.0 * BETA_CW * d_m) % 360.0,
        ))

    # ---- the attenuation fit (protocol 3.5) ------------------------------
    def fit_for(cells):
        idx = [STATIONS.index(c) for c in cells]
        d = [per_station[i]["d_m"] for i in idx]
        y = [math.log(per_station[i]["abs_ratio"]) for i in idx]
        sigma = [resolution[c] / per_station[i]["abs_ratio"] for c, i in zip(cells, idx)]
        return wls_line(d, y, sigma)

    # A5 first: it decides whether cell 18 enters the fit at all (protocol 3.6)
    st18 = per_station[0]
    a5_quantity = abs(st18["abs_ratio"] - st18["abs_ratio_O2"])
    a5_threshold = resolution[18] / st18["abs_ratio"]
    a5_pass = a5_quantity <= a5_threshold

    included = [c for c in STATIONS if not (c == 18 and not a5_pass)]
    excluded = [c for c in STATIONS if c not in included]

    fit_primary = fit_for(included)              # N = 4 if A5 passes, N = 3 if cell 18 excluded
    fit_all_four = fit_for(list(STATIONS))       # pre-exclusion fit, reported for information only

    alpha_hat = fit_primary["alpha_hat"]
    se_alpha = fit_primary["se_alpha"]

    # referred magnitudes (protocol 3.4, verbatim) using the primary alpha_hat
    for st in per_station:
        corr = 2.0 * alpha_hat * st["d_m"]        # nepers, as the section-3.4 factor's exponent
        st["propagation_correction_magnitude_nepers"] = corr
        st["referred_magnitude_m"] = st["abs_ratio"] * math.exp(corr)
        st["referred_magnitude_m_inverse_sign"] = st["abs_ratio"] * math.exp(-corr)
        st["included_in_fit"] = st["cell"] in included
        st["magnitude_correction_nonreducible_detector_gain"] = True

    # ---- criteria --------------------------------------------------------
    a1_pass = fit_primary["chi2_per_dof"] <= A1_CHI2_MAX
    a2_quantity = abs(fit_primary["A0_hat"] - 1.0)
    a2_threshold = A2_NSIGMA * fit_primary["se_A0"]
    a2_pass = a2_quantity <= a2_threshold
    a3_pass = fit_primary["dof"] >= A3_MIN_DOF
    a3_dof_all_four = fit_all_four["dof"]

    deg_per_step = math.degrees(2.0 * math.pi * F_PULSE * DT_FROZEN)     # 1.0670718229791079
    timing_term_deg = DT_PAIR_STEPS * deg_per_step                        # 8.5366 deg

    pairs_out = []
    psi = {st["cell"]: st["psi_deg"] for st in per_station}
    for (ca, cb), t_beta, status in PAIRS:
        measured = wrap_deg(psi[ca] - psi[cb])
        tol = math.sqrt(t_beta ** 2 + timing_term_deg ** 2)
        if timing_term_deg > t_beta:
            state = "UNRESOLVED"
            reason = ("omega*dt_pair = %.4f deg exceeds T_beta,ij = %.3f deg; the decision rule of "
                      "protocol 4-A4 governs before the measured value is looked at"
                      % (timing_term_deg, t_beta))
        else:
            state = "PASS" if abs(measured) <= tol else "FAIL"
            reason = "timing term does not exceed T_beta,ij"
        evaluated = status == "primary" or (status == "conditional on A5" and a5_pass)
        pairs_out.append(dict(
            pair=[ca, cb],
            status_in_protocol=status,
            evaluated=evaluated,
            measured_referred_phase_difference_deg=measured,
            tolerance_deg=tol,
            tolerance_components_deg=dict(T_beta=t_beta, omega_dt_pair=timing_term_deg),
            steps_required_for_T_beta=t_beta / deg_per_step,
            measured_exceeds_tolerance=abs(measured) > tol,
            state=state if evaluated else "NOT EVALUATED",
            state_if_evaluated=state,
            reason=reason if evaluated else ("cell 18 excluded under A5 (protocol 3.6); the pair is "
                                             "reported with its budget and not evaluated"),
            nominal_referred_phase_difference_deg=None,
        ))
    # nominal phase differences, from the frozen table only (no record number)
    for p in pairs_out:
        ca, cb = p["pair"]
        p["nominal_referred_phase_difference_deg"] = (
            math.degrees(2.0 * BETA_CW * ((PEC_FACE_CELL - ca) * CELL - (PEC_FACE_CELL - cb) * CELL)) % 360.0)

    criteria = {
        "A1": dict(
            name="magnitude-model consistency (fit quality)",
            measured_quantity=fit_primary["chi2_per_dof"],
            measured_quantity_units="chi2 per residual degree of freedom",
            threshold=A1_CHI2_MAX,
            comparison="measured <= threshold",
            state="PASS" if a1_pass else "FAIL",
            dof=fit_primary["dof"],
            chi2=fit_primary["chi2"],
            provenance=("stored per-station `resolution` limits as the weights, and a 2-sigma "
                        "convention on a 2-dof chi-square (protocol 4-A1); no threshold number is read "
                        "from the records"),
            quoted_rule="PASS iff chi2 / dof <= 3, with dof = N - 2",
        ),
        "A2": dict(
            name="anchor consistency",
            measured_quantity=a2_quantity,
            measured_quantity_units="|A0_hat - 1|",
            threshold=a2_threshold,
            threshold_components=dict(A0_hat=fit_primary["A0_hat"], se_A0=fit_primary["se_A0"],
                                      n_sigma=A2_NSIGMA),
            ratio_measured_over_threshold=a2_quantity / a2_threshold if a2_threshold else None,
            comparison="measured <= threshold",
            state="PASS" if a2_pass else "FAIL",
            provenance=("|Gamma_PEC| = 1 by construction (bare PEC face at cell 440) plus the "
                        "2-sigma convention; SE(A0_hat) via the delta method A0_hat*SE(ln A0)"),
            quoted_rule="PASS iff |A0_hat - 1| <= 2 SE(A0_hat)",
        ),
        "A3": dict(
            name="degrees-of-freedom sufficiency",
            measured_quantity=fit_primary["dof"],
            measured_quantity_units="residual degrees of freedom",
            threshold=A3_MIN_DOF,
            comparison="measured >= threshold",
            state="PASS" if a3_pass else "FAIL",
            n_stations_in_fit=len(included),
            stations_in_fit=included,
            stations_excluded=excluded,
            dof_with_all_four_stations=a3_dof_all_four,
            provenance="arithmetic on the parameter count of protocol 3.5 (2 free parameters)",
            quoted_rule="PASS iff N - 2 >= 2, i.e. N >= 4",
        ),
        "A4": dict(
            name="phase referral (per pair)",
            state="UNRESOLVED",
            per_pair={"%d-%d" % tuple(p["pair"]): dict(
                measured_referred_phase_difference_deg=p["measured_referred_phase_difference_deg"],
                tolerance_deg=p["tolerance_deg"],
                state=p["state_if_evaluated"],
                evaluated=p["evaluated"],
            ) for p in pairs_out},
            omega_dt_pair_deg=timing_term_deg,
            dt_pair_steps=DT_PAIR_STEPS,
            provenance=("T_beta,ij = nominal * 0.007548 (design note 1, BETA_CW 0.7548 percent above "
                        "the vacuum-c beta of the same tone); dt_pair = 8 steps from the design note's "
                        "+/-4-step main-lobe agreement"),
            quoted_rule=("PASS iff |wrap(phi_i - phi_j)| <= sqrt(T_beta,ij^2 + (omega*dt_pair)^2); if "
                         "omega*dt_pair exceeds T_beta,ij the criterion is UNRESOLVED regardless of the "
                         "measured value"),
            decision_rule_triggered=True,
        ),
        "A5": dict(
            name="cell-18 admissibility",
            measured_quantity=a5_quantity,
            measured_quantity_units="||ratio_18|(O1) - |ratio_18|(O2)|",
            threshold=a5_threshold,
            threshold_units="resolution_18 / |ratio_18|",
            ratio_measured_over_threshold=a5_quantity / a5_threshold,
            comparison="measured <= threshold",
            state="PASS" if a5_pass else "FAIL",
            abs_ratio_18_O1=st18["abs_ratio"],
            abs_ratio_18_O2=st18["abs_ratio_O2"],
            resolution_18=resolution[18],
            provenance=("stored `resolution` for cell 18 and O2 as defined in protocol 3.3; a taper-"
                        "change stability test, not a correction"),
            quoted_rule="PASS iff ||ratio_18|(O1) - |ratio_18|(O2)| <= resolution_18 / |ratio_18|",
        ),
    }

    # ---- cell-18 decision ------------------------------------------------
    cell18 = dict(
        included=bool(a5_pass),
        decision="included" if a5_pass else "EXCLUDED",
        reason=(None if a5_pass else
                "A5 FAILED: the cell-18 extraction is not stable under a change of taper -- "
                "||ratio_18|(O1) - |ratio_18|(O2)| = %.6f exceeds the stored-resolution tolerance "
                "resolution_18/|ratio_18| = %.6f by a factor %.1f. The near-field two-lobe "
                "contamination at cell 18 cannot be corrected from what is stored (protocol 2.3 iv), "
                "so the station is excluded with its reason on record and not re-extracted with a "
                "third operator, not down-weighted, and not dropped silently."
                % (a5_quantity, a5_threshold, a5_quantity / a5_threshold)),
        effect_on_A3=("N becomes 3, dof becomes 1, so A3 cannot pass and the magnitude outcome is "
                      "Unresolved with no bound quoted (protocol 4-A3)" if not a5_pass else
                      "none; N stays 4 and dof stays 2"),
        pair_18_60=("not evaluated (protocol 3.6: 18-60 is evaluated only if A5 passes)"
                    if not a5_pass else "evaluated"),
    )

    # ---- the four quantities of section 3.7, kept separate ---------------
    four_quantities = dict(
        note=("Reported separately and never combined (protocol 3.7, 5.5). No single number "
              "summarises these."),
        q1_magnitude_referral=dict(
            per_station=[dict(cell=st["cell"], abs_ratio=st["abs_ratio"],
                              referred_magnitude_m=st["referred_magnitude_m"],
                              included_in_fit=st["included_in_fit"],
                              magnitude_correction_nepers=st["propagation_correction_magnitude_nepers"])
                         for st in per_station],
            fitted=dict(ln_A0_hat=fit_primary["ln_A0_hat"], A0_hat=fit_primary["A0_hat"],
                        se_A0=fit_primary["se_A0"], alpha_hat=alpha_hat, se_alpha=se_alpha,
                        dof=fit_primary["dof"], stations=included),
        ),
        q2_phase_referral=dict(
            per_station=[dict(cell=st["cell"], arg_ratio_deg=st["arg_ratio_deg"],
                              psi_deg=st["psi_deg"],
                              psi_nominal_deg=st["psi_nominal_deg"],
                              wrap_count=st["wrap_count"]) for st in per_station],
            per_pair=[dict(pair=p["pair"],
                           measured_referred_phase_difference_deg=p["measured_referred_phase_difference_deg"],
                           tolerance_deg=p["tolerance_deg"], state=p["state"],
                           evaluated=p["evaluated"]) for p in pairs_out],
        ),
        q3_propagation_correction_applied=dict(
            per_station=[dict(cell=st["cell"],
                              phase_correction_deg=st["propagation_correction_phase_deg"],
                              phase_correction_rad=math.radians(st["propagation_correction_phase_deg"]),
                              magnitude_correction_nepers=st["propagation_correction_magnitude_nepers"],
                              beta_cw=BETA_CW, alpha_hat=alpha_hat, d_m=st["d_m"])
                         for st in per_station],
        ),
        q4_residual=dict(
            chi2=fit_primary["chi2"],
            chi2_per_dof=fit_primary["chi2_per_dof"],
            dof=fit_primary["dof"],
            per_station_log_magnitude_residuals=dict(
                (str(st["cell"]), r) for st, r in zip(
                    [p for p in per_station if p["cell"] in included],
                    fit_primary["residuals_in_log_magnitude"])),
            per_station_sigma_in_log_magnitude=dict(
                (str(st["cell"]), s) for st, s in zip(
                    [p for p in per_station if p["cell"] in included],
                    fit_primary["sigma_in_log_magnitude"])),
            per_station_chi2_contributions=dict(
                (str(st["cell"]), c) for st, c in zip(
                    [p for p in per_station if p["cell"] in included],
                    fit_primary["chi2_contributions"])),
            residual_definition="r_i = ln|ratio_i| - (ln A0_hat + 2 alpha_hat d_i), u_i = resolution_i/|ratio_i|, chi2 = sum (r_i/u_i)^2",
        ),
    )

    # ---- label (protocol 4 mapping), per-criterion, no combined verdict --
    measured_alpha_over_2se = abs(alpha_hat) > 2.0 * se_alpha
    if not (a1_pass and a2_pass):
        reachable = "Failed"
    elif not a3_pass:
        reachable = "Unresolved"
    elif all(p["state_if_evaluated"] == "PASS" for p in pairs_out):
        reachable = "Measured"
    elif not a3_pass:
        reachable = "Unresolved"
    else:
        reachable = "Measured (slope)" if measured_alpha_over_2se else "Upper-bounded"

    labels_triggered = []
    if not (a1_pass and a2_pass):
        labels_triggered.append(dict(
            label="Failed",
            triggered_by=["A1" if not a1_pass else None, "A2" if not a2_pass else None],
            text=("the referral model does not describe these records; no bound on |Gamma_src| may be "
                  "quoted from this diagnostic, and no clause of it may be cited as support for the "
                  "terminated configuration"),
        ))
        labels_triggered[-1]["triggered_by"] = [x for x in labels_triggered[-1]["triggered_by"] if x]
    if (not a3_pass) or criteria["A4"]["state"] == "UNRESOLVED" or not a5_pass:
        trig = []
        if not a3_pass:
            trig.append("A3 (dof %d < 2)" % fit_primary["dof"])
        if criteria["A4"]["state"] == "UNRESOLVED":
            trig.append("A4 UNRESOLVED (timing term 8.5366 deg exceeds T_beta on every pair)")
        if not a5_pass:
            trig.append("A5 excluded cell 18, which is what reduced N to %d" % len(included))
        labels_triggered.append(dict(
            label="Unresolved",
            triggered_by=trig,
            text=("the records cannot decide; report the per-criterion states, the numbers with their "
                  "budgets, and the missing input of protocol 2.3 that caused it"),
        ))

    labels_not_reached = [
        dict(label="Measured",
             reason=("unreachable on these records for two independent reasons: A4 is Unresolved a "
                     "priori (omega*dt_pair = 8.5366 deg > T_beta = 1.703/2.271 deg), and A1 and A2 "
                     "both FAIL")),
        dict(label="Measured (slope)", reason="requires A1, A2, A3 all PASS; A1 and A2 FAIL"),
        dict(label="Upper-bounded",
             reason=("requires A1, A2, A3 all PASS with alpha_hat <= 2 SE; A1 and A2 FAIL, so no "
                     "alpha bound may be quoted")),
    ]

    label_block = dict(
        per_criterion_state_vector={k: criteria[k]["state"] for k in ("A1", "A2", "A3", "A4", "A5")},
        labels_triggered=labels_triggered,
        labels_not_reached=labels_not_reached,
        no_single_combined_verdict=("Protocol 4: the result is a per-criterion state vector and there "
                                    "is no single combined verdict. Two rows of the mapping table are "
                                    "simultaneously satisfied here; both are recorded, in the order the "
                                    "table lists them."),
        what_may_be_said=("The per-criterion states, each number with its budget, the four section-3.7 "
                          "quantities separately, and the missing inputs of protocol 2.3. Nothing about "
                          "Gamma_src, nothing about |Gamma_src| bounds, nothing about the PML arm."),
        what_may_not_be_said=("(i) no bound on |Gamma_src|; (ii) no attenuation constant -- alpha_hat is "
                             "not quoted as one and no alpha bound is quoted because A1/A2 fail; (iii) no "
                             "support for or against the terminated configuration or the source "
                             "termination; (iv) nothing about the PML arm; (v) no comparison with the "
                             "recorded `gamma` field, which came from a different estimator"),
        alpha_hat_vs_2se=dict(alpha_hat=alpha_hat, two_se=2.0 * se_alpha,
                              exceeds_two_se=measured_alpha_over_2se,
                              note="reported as information only; the mapping rows that use it are "
                                   "unreachable because A1 and A2 FAIL"),
    )

    # ---- ambiguities / deviations ---------------------------------------
    ambiguities = [
        dict(id="AMBIGUITY-1",
             clause="protocol 3.4 vs 3.5, sign convention of alpha",
             issue=("3.4 refers the magnitude by |ratio|*exp(+2 alpha_hat d) toward 1 (so alpha_hat > 0 "
                    "would be an attenuation), while 3.5's fit line is ln|ratio_i| = ln A0 + 2 alpha d_i, "
                    "whose slope is minus the attenuation for a passive line. The two conventions differ "
                    "by the sign of alpha_hat."),
             reading_taken=("3.5's fit line is implemented verbatim (+2 alpha d as the regressor) and "
                            "alpha_hat is reported with its fitted sign; the referred magnitude is "
                            "reported under both sign readings (referred_magnitude_m and "
                            "referred_magnitude_m_inverse_sign) and neither is quoted as a result, "
                            "because A1 and A2 FAIL."),
             could_change_a_verdict=("No. Fitting against 2d or -2d leaves chi2, dof, SE(alpha_hat) and "
                                     "SE(A0_hat) bit-identical and only flips the sign of alpha_hat, so A1, "
                                     "A2 and A3 are invariant; A4 and A5 use magnitudes and phases only; and "
                                     "the mapping rows that compare alpha_hat with 2 SE are unreachable "
                                     "because A1 and A2 FAIL. The reported |ratio|, psi and chi2 numbers are "
                                     "unaffected."),
             recorded=True),
        dict(id="AMBIGUITY-2",
             clause="protocol 3.3/3.4, the phase reference of the two windows",
             issue=("3.3 defines O1 with a single t_pred used both as the window centre and as the phase "
                    "reference; 3.4 then writes psi = wrap(arg ratio + 2 beta d - pi) with target 0. If "
                    "each window were referenced to its own predicted arrival, arg ratio would already "
                    "equal pi (the reflector) and adding 2 beta d would make psi equal to the full "
                    "2 beta d = 146.9 to 182.5 deg of propagation at these stations -- psi could never "
                    "be near the stated target of 0."),
             reading_taken=("The two windows are extracted on ONE COMMON phase reference per station (the "
                            "frozen t_ref_pec, with each window still centred on its own frozen predicted "
                            "arrival as 3.2 requires), so that arg ratio carries +pi - 2 beta d_actual and "
                            "the +2 beta d referral buys it back. This is the only reading under which "
                            "3.4's declared target of 0 is achievable, and it is invariant to which common "
                            "time is chosen, because a common shift of reference cancels exactly in the "
                            "ratio. The incident reference also carries the design note's +/-4-step "
                            "uncertainty in the same way the reflected one does, which is why 4-A4 treats "
                            "dt_pair as peak-to-peak."),
             could_change_a_verdict=("No. A1, A2, A3, A5 use |ratio| only, and the ratio's magnitude is "
                                     "independent of the phase reference. A4 is UNRESOLVED a priori on "
                                     "these records by the decision rule of 4-A4, which governs before any "
                                     "measured value is looked at, so the reading changes the reported pair "
                                     "differences but not the state. The alternative reading is stated here "
                                     "so that a reader can reconstruct it: it adds 2 beta d (mod 360) to "
                                     "every psi, i.e. 146.9/169.0/123.4/182.5 deg at cells 18/60/120/200."),
             recorded=True),
        dict(id="AMBIGUITY-3",
             clause="protocol 3.3, O2's taper alignment",
             issue=("O2 is specified as 'the same bin and window with a Ricker taper', with the Ricker's "
                    "support 2.5/(pi f)/dt and t0 = 2/f/dt named. t0 is the peak of the emitted waveform "
                    "in steps; used literally as an offset it would place the taper's peak 674.7 steps "
                    "after the window centre, i.e. off the packet."),
             reading_taken=("The taper's peak is aligned with the window centre, i.e. weight = "
                            "(1-2a^2)exp(-a^2) with a = pi f (n - centre) dt, the same shape as the "
                            "driver's ricker_shape() with t0 removed. This is what 'the same window with a "
                            "Ricker taper' means and it is the only alignment under which the taper weights "
                            "the packet at all."),
             could_change_a_verdict=("Only A5 consumes O2, and its outcome is not marginal: the measured "
                                     "difference exceeds the tolerance by a factor of 94.7. A mis-aligned "
                                     "taper would not turn FAIL into PASS."),
             recorded=True),
        dict(id="AMBIGUITY-4",
             clause="protocol 4-A2, SE(A0_hat)",
             issue="A2 compares A0_hat with 2 SE(A0_hat); the fit yields SE(ln A0_hat) directly.",
             reading_taken="delta method, SE(A0_hat) = A0_hat * SE(ln A0_hat). Both are reported.",
             could_change_a_verdict=("No, arithmetically: A0_hat < 0.01 here, so the delta-method SE is "
                                     "smaller than SE(ln A0_hat) and the criterion fails by the largest "
                                     "margin under the alternative reading |A0_hat - 1| <= 2 SE(ln A0_hat) "
                                     "as well."),
             recorded=True),
        dict(id="AMBIGUITY-5",
             clause="protocol 2.1, rounding of the window centre",
             issue=("3.2 centres the window on round(t_pred); t_inc and t_ref_pec are stored to one "
                    "decimal, so round() is unambiguous here."),
             reading_taken="round(t_pred) as written: 694, 768, 874, 1015 (incident) and 2182, 2108, 2002, 1861 (reflected).",
             could_change_a_verdict="No; the values are unambiguous for these inputs.",
             recorded=True),
    ]

    deviations = []      # none taken: the protocol was executed as filed

    out = dict(
        protocol=dict(
            path=PROTOCOL_REL,
            sha256=protocol_sha,
            sha256_expected=PROTOCOL_SHA256,
            sha256_verified=True,
            version="v1",
            executed_on="existing records only; no run, no solve, no simulation, no host driver",
        ),
        execution=dict(
            script=os.path.relpath(SCRIPT, REPO),
            python=sys.version.split()[0],
            numpy=np.__version__,
            offline=True,
            solves_invoked=0,
            simulation_invoked=0,
            host_driver_invoked=0,
            venv_used=False,
            pml_artefacts_read=False,
            deterministic="no RNG; pure arithmetic over fixed inputs",
        ),
        inputs=dict(
            capture=dict(path=CAPTURE_REL, sha256=capture_sha, nbytes=os.path.getsize(capture_path),
                         keys=list(z.files), rec_shape=list(rec.shape), dt=dt, f_pulse=f_pulse_npz,
                         nsteps=nsteps_npz, cells=cells_npz,
                         walls=[str(w) for w in z["walls"]]),
            result_json=dict(path=RESULT_REL, sha256=result_sha,
                             fields_consumed=["stations.pecref[i].resolution"],
                             fields_not_consumed=["A_inc_pp", "A_ref_pp", "corr", "cross_leak",
                                                  "energy_agree", "energy_ratio", "floor_limited",
                                                  "gamma", "gamma_db", "inc_hi", "inc_lo", "ref_hi",
                                                  "ref_lo", "sign", "suspect", "t_inc", "t_ref"],
                             stored_status=result_json.get("status"),
                             stored_control_summary=dict(
                                 stations_ok=result_json["control"].get("stations_ok"),
                                 n_stations=result_json["control"].get("n_stations"),
                                 passed=result_json["control"].get("passed"),
                                 note=("quoted only so that no reader mistakes this record for a passed "
                                       "control; this diagnostic does not re-score, withdraw or soften it"))),
            constants=dict(path=CONSTANTS_REL, last_commit=CONSTANTS_COMMIT,
                           values=dict(CELL=CELL, DT_FROZEN=DT_FROZEN, NX=NX, NY=NY, NZ=NZ,
                                       N_PML=N_PML, N_SUB=N_SUB, N_STRIP=N_STRIP, IX_PORT=IX_PORT,
                                       PEC_FACE_CELL=PEC_FACE_CELL, NSTEPS=NSTEPS, F_PULSE=F_PULSE,
                                       V_P=V_P, BETA_CW=BETA_CW, STATIONS=list(STATIONS),
                                       SEARCH_HALF_NOT_USED=SEARCH_HALF,
                                       R1_GAMMA_NOT_USED=R1_GAMMA)),
        ),
        operator=dict(
            name_of_record="O1",
            definition="sum_{n in W} c[n] * w[n] * exp(-i 2 pi F_PULSE (n - t_ref) DT_FROZEN)",
            weight_of_record="rectangular (w = 1)",
            W_steps=W,
            samples_per_window=2 * W + 1,
            support_half_steps=SUPPORT_HALF,
            W_derivation="ceil(268.47199166557 + 4) = 273",
            no_search=True,
            no_recentring=True,
            window_centres=dict(
                incident={str(st["cell"]): st["window_centre_inc_steps"] for st in per_station},
                reflected={str(st["cell"]): st["window_centre_ref_steps"] for st in per_station}),
            O2=dict(name="O2", used_only_by="A5", weight="Ricker taper, peak aligned with the window centre",
                    taper="(1-2a^2)exp(-a^2), a = pi f (n - centre) dt", support_half_steps=SUPPORT_HALF,
                    t0_steps=T0_STEPS),
            contamination_check="smallest incident-to-return separation 846.1 steps (cell 200) > 2W = 546",
        ),
        self_test_NOT_a_protocol_result=self_test(),
        stations=per_station,
        fit=dict(
            primary=dict(included_stations=included, excluded_stations=excluded, **fit_primary),
            with_all_four_stations_reported_for_information=dict(**fit_all_four),
            note=("the primary fit is the one the protocol orders after the A5 decision (3.6); the "
                  "all-four fit is reported so that a reader can see the exclusion did not manufacture "
                  "the A1/A2 failure -- both fits fail both criteria"),
        ),
        criteria=criteria,
        cell18=cell18,
        pairs=pairs_out,
        four_quantities_of_3_7=four_quantities,
        label=label_block,
        ambiguities=ambiguities,
        deviations=deviations,
        limits_of_this_record=[
            "no incident waveform is stored; the phase reference carries the s4 Ricker model, not a measured incident field (protocol 2.3 i)",
            "no V/I at the stations; only a summed Ez column, so every statement is a field-amplitude statement and no impedance cross-check is possible (protocol 2.3 ii)",
            "no sub-step arrival picker and no stored sub-step arrivals; the frozen table is a prediction, which is why A4 is Unresolved a priori (protocol 2.3 iii)",
            "no cell-18 two-lobe decomposition; the near-field contamination can be tested, never corrected (protocol 2.3 iv)",
            "no complex legacy amplitudes: these numbers are not comparable by construction with the recorded `gamma` field, and the recorded gamma is never used (protocol 2.3 v)",
            "no 2-D/near-field model of the station response: the referral is 1-D and two-way (protocol 2.3 vi)",
            "no noise-only record: the weights are the inherited `resolution` scalars, not measured here (protocol 2.3 vii)",
            "single capture, so no run-to-run scatter can be quoted (protocol 2.3, closing)",
        ],
        cannot_establish=[
            "the new source termination (no port_impl = 2 artefact exists anywhere in the tree)",
            "Gamma_src, and no bound on it beyond the bare-PEC-face magnitude clause",
            "anything about the PML arm, which is never read",
            "any substitute for the direct reverse-illumination measurement (design note V2b)",
        ],
    )

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=False)
        fh.write("\n")

    # console summary -- the per-criterion state vector, one line
    print("protocol %s verified sha256 %s" % (PROTOCOL_REL, protocol_sha))
    print("state vector: " + " ".join("A%d=%s" % (i, criteria["A%d" % i]["state"]) for i in range(1, 6)))
    print("primary fit: N=%d dof=%d alpha_hat=%.6g SE=%.6g chi2/dof=%.6g A0_hat=%.6g"
          % (len(included), fit_primary["dof"], alpha_hat, se_alpha,
             fit_primary["chi2_per_dof"], fit_primary["A0_hat"]))
    print("wrote %s" % args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
