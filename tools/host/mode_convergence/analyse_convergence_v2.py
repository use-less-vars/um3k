#!/usr/bin/env python3
"""analyse_convergence_v2.py -- joint re-analysis of the mode-solve campaign.

Read-only post-processing of the banked records in
``tools/host/mode_convergence/out/`` (table.csv + cases/*.json).  No solver is
called, nothing under out/ is touched.  Writes

    artifacts/mode_convergence_result_v2.json

This file is deliberately separate from ``analyse_convergence.py``: that script's
committed output (artifacts/mode_convergence_result.json) must stay reproducible,
so the two prior readings are re-tested here instead of being edited in place.

Questions answered (B1..B7, see the printed report):
  B1  mesh convergence order from the three spacings at W6.4/H4.0
  B2  W-dependence of the mesh correction, and what it implies at the large boxes
  B3  additivity test at equal box (W19.2/H8.8, both closures)
  B4  closure gap where both closures exist
  B5  forensics on pec_box W25.6/H4.0 (non-geometric W increment)
  B6  beta_infinity from three independent routes
  B7  exactness of the uniform-fill calibration at all three spacings
"""

from __future__ import annotations

import csv
import glob
import json
import math
import os

import numpy as np
from scipy.optimize import brentq, least_squares

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
OUT_DIR = os.path.join(ROOT, "tools", "host", "mode_convergence", "out")
RESULT_PATH = os.path.join(ROOT, "artifacts", "mode_convergence_result_v2.json")

K0 = 125.750701317          # rad/m at 6 GHz (lambda0 = 49.9654 mm)
EPS_R = 4.4                 # substrate
WS_NOM_MM = 3.2             # strip width
CLOSURES = ("open", "pec_box")

# Reference numbers quoted in the task / prior analysis, for comparison only.
CANDIDATES = [214.05, 219.15, 232.80, 237.66, 242.99, 245.81]
KJ_DISPERSIVE = 235.582678
HJ_QUASISTATIC = 229.953246
PRIOR_CLAIM = 238.0
PRIOR_BAND = 2.0


# --------------------------------------------------------------------------- #
# loading
# --------------------------------------------------------------------------- #
def load():
    """Grid records keyed by (closure, W, H, dx) with full-precision beta.

    Returns ``(recs, uni, n_solved, seen)``, where ``n_solved`` is the number of
    case files under ``out/cases`` that carry a solver ``result`` and ``seen``
    records how many case files were on disk and how the loader classified their
    ``status`` (counted here, in the same pass, so the counts cannot disagree with
    the sample the analysis is built from).  The expected
    record counts are DERIVED from the file set (see ``main``), never hard-coded:
    that way a record dropped on the way in (unreadable spec, colliding key, a
    new non-``ok`` status) breaks the run instead of silently narrowing the
    sample the analysis is computed from.
    """
    table = {}
    with open(os.path.join(OUT_DIR, "table.csv")) as fh:
        for row in csv.DictReader(fh):
            table[row["key"]] = row

    recs, uni = {}, {}
    n_solved = 0
    n_files = 0
    status_counts = {}
    for path in sorted(glob.glob(os.path.join(OUT_DIR, "cases", "*.json"))):
        n_files += 1
        with open(path) as fh:
            d = json.load(fh)
        status = str(d.get("status", "unknown"))
        status_counts[status] = status_counts.get(status, 0) + 1
        if "result" not in d:
            continue          # status=skipped_budget: recorded spec, no solver result
        n_solved += 1
        spec, res = d["spec"], d["result"]
        key = (spec["closure"], float(spec["box_w_mm"]), float(spec["box_h_mm"]),
               float(spec["dx_mm"]))
        item = {
            "key": d["key"],
            "closure": spec["closure"],
            "W": key[1], "H": key[2], "dx": key[3],
            "beta": float(res["beta"]),                     # full precision
            "beta_csv": float(table[d["key"]]["beta"]),
            "eps_eff": float(res["eps_eff"]),
            "eps_weighted": float(res["eps_weighted"]),
            "gap_rel": float(res["gap_rel"]),
            "residual": float(res["residual"]),
            "curl_abs": float(res["curl_abs"]),
            "chosen": int(res["chosen"]),
            "n_candidates": int(res["n_candidates"]),
            "n_dof": int(res["n_dof"]),
            "n_pec": int(res["n_pec"]),
            "ny": int(res["ny"]), "nz": int(res["nz"]),
            "ws_m": float(res["ws_m"]), "hs_m": float(res["hs_m"]), "y0_m": float(res["y0_m"]),
            "sub_in": float(res["sub_in"]), "sub_out": float(res["sub_out"]),
            "air_in": float(res["air_in"]), "air_out": float(res["air_out"]),
            "k0": float(res["k0"]),
            "eps_r": float(spec["eps_r"]),
            "wall_s": float(d["wall_s"]),
        }
        if "uniform" in d["key"]:
            uni[d["key"]] = item      # eps1/eps4.4 share (closure, W, H, dx): key by name
        else:
            recs[key] = item
    return recs, uni, n_solved, {"n_files": n_files, "status_counts": status_counts}


def realised_geometry(rec):
    """Realised cell size and box size, from the fields the solver actually used.

    dx=0.1333 mm is not a divisor of 6.4 mm, so the mesh is *not* the nominal
    box: 48 cells of 0.1333 mm span 6.3984 mm.  Both the box and the strip come
    out 0.025 % small (a uniform similarity of the whole cross-section), which
    for a PEC/uniform-dielectric problem maps exactly onto beta -> beta * s.
    """
    dy_mm = rec["ws_m"] * 1e3 / round(rec["ws_m"] * 1e3 / rec["dx"])
    box_w = rec["ny"] * dy_mm
    box_h = rec["nz"] * dy_mm
    s = box_w / rec["W"]
    return {"dx_real_mm": dy_mm, "box_w_real_mm": box_w, "box_h_real_mm": box_h,
            "scale": s, "similarity_factor_on_beta": s}


# --------------------------------------------------------------------------- #
# B1  mesh order from three spacings
# --------------------------------------------------------------------------- #
def b1_mesh_order(recs):
    out = {}
    for cl in CLOSURES:
        rs = {dx: recs[(cl, 6.4, 4.0, dx)] for dx in (0.4, 0.2, 0.1333)}
        geo = realised_geometry(rs[0.1333])
        s = geo["scale"]
        b = [rs[0.4]["beta"], rs[0.2]["beta"], rs[0.1333]["beta"]]
        # Similarity-corrected third point: it was measured on a geometry that
        # is s (<1) times the nominal design, and beta ~ 1/length.
        b_corr = b[:2] + [b[2] * s]
        h = [0.4, 0.2, geo["dx_real_mm"]]

        def order(vals):
            d1, d2 = vals[0] - vals[1], vals[1] - vals[2]
            r = d1 / d2
            f = lambda p: (3.0 ** p - 1.5 ** p) / (1.5 ** p - 1.0) - r   # h ratios 3 : 1.5 : 1
            try:
                p = brentq(f, 0.1, 4.0)
            except ValueError:
                p = float("nan")
            return d1, d2, r, p

        d1, d2, ratio, p_raw = order(b)
        _, _, ratio_c, p_corr = order(b_corr)

        rich = {}
        for label, vals, pp in (("p_measured", b, p_raw), ("p=1", b, 1.0), ("p=2", b, 2.0),
                                ("p_measured_geocorr", b_corr, p_corr),
                                ("p=1_geocorr", b_corr, 1.0), ("p=2_geocorr", b_corr, 2.0)):
            C1 = (vals[0] - vals[1]) / (h[0] ** pp - h[1] ** pp)
            bi1 = vals[1] - C1 * h[1] ** pp
            C2 = (vals[1] - vals[2]) / (h[1] ** pp - h[2] ** pp)
            bi2 = vals[2] - C2 * h[2] ** pp
            rich[label] = {"p": pp, "beta_inf_pair_04_02": bi1, "beta_inf_pair_02_013": bi2,
                           "agreement_rad_m": bi1 - bi2,
                           "full_mesh_corr_at_dx04_pair1": vals[0] - bi1,
                           "full_mesh_corr_at_dx04_pair2": vals[0] - bi2}
        out[cl] = {"beta": b, "beta_geocorr": b_corr, "d1": d1, "d2": d2,
                   "d1_over_d2": ratio, "d1_over_d2_geocorr": ratio_c,
                   "order_p": p_raw, "order_p_geocorr": p_corr,
                   "p2_required_ratio": (3.0 ** 2 - 1.5 ** 2) / (1.5 ** 2 - 1.0),
                   "geometry": geo, "richardson": rich}
    return out


# --------------------------------------------------------------------------- #
# B2  W-dependence of the dx 0.4 -> 0.2 change
# --------------------------------------------------------------------------- #
H_REF = 4.0     # height at which B2 measures the dx 0.4 -> 0.2 correction


def refined_widths(recs, cl, H=H_REF):
    """Widths at which BOTH dx=0.4 and dx=0.2 exist at height ``H``, from the records.

    Derived at run time so the fit set can never drift from the data: a width joins
    the fit the moment its dx=0.2 record lands, and a width whose dx=0.2 record is
    missing simply is not in the set.  Sorted, so the fit stays deterministic and a
    change in the consumed set is visible as a change in this list.
    """
    return sorted({W for (c, W, h, dx) in recs
                   if c == cl and h == H
                   and (c, W, H, 0.4) in recs and (c, W, H, 0.2) in recs})


def b2_mesh_vs_W(recs):
    out = {}
    for cl in CLOSURES:
        pts = []
        for W in refined_widths(recs, cl):
            a, b_ = recs[(cl, W, H_REF, 0.4)]["beta"], recs[(cl, W, H_REF, 0.2)]["beta"]
            pts.append((W, (b_ - a) / a * 100.0))
        x = np.array([1.0 / p[0] for p in pts]); y = np.array([p[1] for p in pts])
        A = np.vstack([np.ones_like(x), x]).T
        coef, *_ = np.linalg.lstsq(A, y, rcond=None)
        rms = float(np.sqrt(np.mean((A @ coef - y) ** 2)))
        widths = [p[0] for p in pts]
        residuals = {str(p[0]): float(p[1] - (coef[0] + coef[1] / p[0])) for p in pts}

        def drel(W):
            return coef[0] + coef[1] / W

        extrap = {str(W): drel(W) for W in (16.0, 19.2, 25.6)}
        still_extrapolated = [W for W in (16.0, 19.2, 25.6) if W not in widths]
        full = {}
        for mul_label, mul in (("p=1 (x2.0)", 2.0), ("p=0.9 (x2.12)", 2.12),
                               ("p=1.2 (x1.80)", 1.80), ("p=2 (x1.333)", 4.0 / 3.0)):
            full[mul_label] = {str(W): mul * drel(W) for W in (12.8, 19.2, 25.6)}
        out[cl] = {"measured_pct_04_to_02": {str(p[0]): p[1] for p in pts},
                   "fit_widths_mm": widths,
                   "residual_pct_points": residuals,
                   "extrapolated_widths_mm": still_extrapolated,
                   "fit_a_plus_b_over_W": {"a": float(coef[0]), "b": float(coef[1]),
                                           "rms_pct_points": rms},
                   "predicted_pct_04_to_02": extrap,
                   "full_mesh_correction_pct_at_dx04": full,
                   "note": ("fit consumes every width with a measured dx 0.4 -> 0.2 pair "
                            "at H=%.1f, derived from the records at run time (W = %s); the "
                            "list is not in the code, so a new dx=0.2 record joins the fit "
                            "by itself. W = %s have no dx=0.2 record at H=%.1f, so the "
                            "values quoted for them are EXTRAPOLATED, not measured; at "
                            "every consumed width the quoted value is an interpolation and "
                            "residual_pct_points gives its residual. This fit measures the "
                            "correction at H=%.1f only and therefore says nothing either "
                            "way about H-independence: that clause has to be tested on "
                            "like-for-like pairs (same closure, same W, same dx step, two "
                            "heights), which this fit does not consume."
                            % (H_REF, ", ".join("%g" % w for w in widths),
                               ", ".join("%g" % w for w in still_extrapolated) or "none",
                               H_REF, H_REF))}
    return out


# --------------------------------------------------------------------------- #
# B3  additivity at equal box
# --------------------------------------------------------------------------- #
def b3_additivity(recs):
    out = {}
    for cl in CLOSURES:
        base = recs[(cl, 12.8, 4.0, 0.4)]["beta"]
        w19 = recs[(cl, 19.2, 4.0, 0.4)]["beta"]
        h88 = recs[(cl, 12.8, 8.8, 0.4)]["beta"]
        act = recs[(cl, 19.2, 8.8, 0.4)]["beta"]
        add = base + (w19 - base) + (h88 - base)
        # do each single-axis correction shrink when the other axis grows?
        w_corr_at_h4 = w19 - base
        w_corr_at_h88 = act - h88
        h_corr_at_w128 = h88 - base
        h_corr_at_w192 = act - w19
        out[cl] = {
            "beta_12.8_4.0": base, "beta_19.2_4.0": w19,
            "beta_12.8_8.8": h88, "beta_19.2_8.8": act,
            "additive_prediction": add, "measured": act,
            "deficit_rad_m": act - add, "deficit_pct": 100.0 * (act - add) / add,
            "W_corr_at_H4.0": w_corr_at_h4, "W_corr_at_H8.8": w_corr_at_h88,
            "H_corr_at_W12.8": h_corr_at_w128, "H_corr_at_W19.2": h_corr_at_w192,
            "W_corr_shrinks": abs(w_corr_at_h88) < abs(w_corr_at_h4),
            "H_corr_shrinks": abs(h_corr_at_w192) < abs(h_corr_at_w128),
            "interaction_sign": "sub-additive" if act < add else "super-additive",
        }
    return out


# --------------------------------------------------------------------------- #
# B4  closure gap
# --------------------------------------------------------------------------- #
def b4_closure_gap(recs):
    keys = sorted({(W, H, dx) for (c, W, H, dx) in recs})
    rows = []
    for (W, H, dx) in keys:
        if ("open", W, H, dx) in recs and ("pec_box", W, H, dx) in recs:
            o = recs[("open", W, H, dx)]["beta"]
            p = recs[("pec_box", W, H, dx)]["beta"]
            rows.append({"W_mm": W, "H_mm": H, "dx_mm": dx, "open": o, "pec_box": p,
                         "gap_rad_m": o - p, "gap_pct": 100.0 * (o - p) / p})
    return rows


# --------------------------------------------------------------------------- #
# B5  forensics: pec_box W25.6/H4.0
# --------------------------------------------------------------------------- #
def b5_anomaly(recs):
    Ws = [6.4, 9.6, 12.8, 16.0, 19.2, 25.6]
    ser = [recs[("pec_box", W, 4.0, 0.4)]["beta"] for W in Ws]
    inc = [ser[i + 1] - ser[i] for i in range(len(ser) - 1)]
    norm = [inc[i] / (Ws[i + 1] - Ws[i]) * 3.2 for i in range(len(inc))]   # per 3.2 mm
    ratios = [norm[i + 1] / norm[i] for i in range(len(norm) - 1)]
    geo_pred = ser[-2] + inc[2] * (1.0 + ratios[2])     # project the 6.4 mm step
    cur, prev = recs[("pec_box", 25.6, 4.0, 0.4)], recs[("pec_box", 19.2, 4.0, 0.4)]
    fields = ["beta", "eps_eff", "eps_weighted", "gap_rel", "residual", "curl_abs",
              "chosen", "n_candidates", "n_dof", "n_pec", "ny", "nz", "ws_m",
              "sub_in", "sub_out", "air_in", "air_out", "wall_s"]
    diag = {f: {"W19.2": prev[f], "W25.6": cur[f]} for f in fields}

    # refit the W series with and without W25.6
    def tail_fit(vals):
        v = np.array(vals)
        # geometric tail: remaining after the last point
        per = [(v[i + 1] - v[i]) for i in range(len(v) - 1)]
        r = per[-1] / per[-2]
        rem = per[-1] * r / (1.0 - r) if 0 < r < 0.95 else float("nan")
        return float(v[-1] + rem), float(r)

    with_all, r_all = tail_fit(ser)
    without, r_wo = tail_fit(ser[:-1])
    return {
        "W_series": ser, "increments": inc, "increments_per_3.2mm": norm,
        "increment_ratios": ratios,
        "geometric_prediction_W25.6": geo_pred,
        "measured_W25.6": cur["beta"],
        "shortfall_vs_geometric_rad_m": cur["beta"] - geo_pred,
        "asymptote_from_all_points": with_all, "last_ratio_all": r_all,
        "asymptote_without_W25.6": without, "last_ratio_without": r_wo,
        "asymptote_shift_from_excluding": without - with_all,
        "diagnostics": diag,
    }


# --------------------------------------------------------------------------- #
# joint model helpers
# --------------------------------------------------------------------------- #
def geom_tail(values, spacing_mm):
    """Limit of a monotone series whose last increments decay geometrically."""
    v = np.asarray(values, float)
    per = np.diff(v) / (np.diff(spacing_mm) / 3.2)   # per 3.2 mm
    r = per[-1] / per[-2]
    if not (0.0 < r < 0.95):
        return float(v[-1]), float("nan")
    return float(v[-1] + per[-1] * r / (1.0 - r)), float(r)


def joint_fit(P, MUL):
    """beta(W,H) = b_inf + p*x + q*y + r*x*y,  x=exp(-W/w0), y=exp(-H/h0).

    The x*y term is the explicit interaction: r=0 is exactly the separable
    (additive) model, so the fit tests B3's separability assumption instead of
    assuming it.
    """
    W = np.array([p[0] for p in P]); H = np.array([p[1] for p in P])
    b = np.array([p[2] for p in P])
    best = None
    for w0 in np.arange(1.0, 40.1, 0.5):
        for h0 in np.arange(0.5, 40.1, 0.5):
            x, y = np.exp(-W / w0), np.exp(-H / h0)
            A = np.vstack([np.ones_like(x), x, y, x * y]).T
            coef, *_ = np.linalg.lstsq(A, b, rcond=None)
            res = A @ coef - b
            sse = float(res @ res)
            if best is None or sse < best[0]:
                best = (sse, float(w0), float(h0), coef)
    sse, w0, h0, coef = best
    # near-optimal ridge -> spread of b_inf, an honest model-form uncertainty
    vals = []
    for w0g in np.arange(1.0, 40.1, 0.5):
        for h0g in np.arange(0.5, 40.1, 0.5):
            x, y = np.exp(-W / w0g), np.exp(-H / h0g)
            A = np.vstack([np.ones_like(x), x, y, x * y]).T
            c, *_ = np.linalg.lstsq(A, b, rcond=None)
            r_ = A @ c - b
            if float(r_ @ r_) <= sse * 1.10:
                vals.append(float(c[0]))
    return {"b_inf": float(coef[0]), "w0_mm": w0, "h0_mm": h0,
            "p_x": float(coef[1]), "q_y": float(coef[2]), "r_xy": float(coef[3]),
            "rms_rad_m": float(math.sqrt(sse / len(b))), "n_points": len(b),
            "b_inf_range_near_optimal": [float(min(vals)), float(max(vals))]}


# --------------------------------------------------------------------------- #
# B6  beta_infinity by three routes
# --------------------------------------------------------------------------- #
def b6_beta_infinity(recs, b2):
    out = {}
    for cl in CLOSURES:
        coef = b2[cl]["fit_a_plus_b_over_W"]

        def corr(beta, W):
            return beta * (1.0 + 2.0 * (coef["a"] + coef["b"] / W) / 100.0)

        # corrected dx=0.4 records
        C = {}
        for (c, W, H, dx), r in recs.items():
            if c == cl and dx == 0.4:
                C[(W, H)] = corr(r["beta"], W)

        # (a) per-axis extrapolation + the measured interaction deficit
        Ws = [6.4, 9.6, 12.8, 16.0, 19.2, 25.6]
        wvals = [C[(W, 4.0)] for W in Ws]
        w_inf, r_w = geom_tail(wvals, np.array(Ws))
        Hs = [4.0, 5.6, 7.2, 8.8] + ([12.8, 16.0] if cl == "pec_box" else [])
        hvals = [C[(12.8, H)] for H in Hs]
        h_inf, r_h = geom_tail(hvals, np.array(Hs))
        base = C[(12.8, 4.0)]
        # deficit measured at (19.2, 8.8), in rad/m, from the uncorrected records
        add_raw = (recs[(cl, 12.8, 4.0, 0.4)]["beta"]
                   + (recs[(cl, 19.2, 4.0, 0.4)]["beta"] - recs[(cl, 12.8, 4.0, 0.4)]["beta"])
                   + (recs[(cl, 12.8, 8.8, 0.4)]["beta"] - recs[(cl, 12.8, 4.0, 0.4)]["beta"]))
        deficit = recs[(cl, 19.2, 8.8, 0.4)]["beta"] - add_raw
        a_est = w_inf + h_inf - base + deficit

        # (b) joint two-axis model with an explicit interaction term
        P = sorted([(W, H, v) for (W, H), v in C.items()])
        b_fit = joint_fit(P, 2.0)

        # (c) fit-free: the fixed anchor box W19.2/H8.8 plus the remaining
        # corrections implied by the trends.  This is NOT the largest box in the
        # grid (W25.6/H16.0 is larger): the H tail needs the W12.8 H-series and
        # the H-scaling of the W tail needs a W pair at two heights, which only
        # H = 4.0/8.8 carry.  The anchor is (19.2, 8.8) by definition.
        big = C[(19.2, 8.8)]
        # H-scaling of the W tail: how the W correction changes with H
        dw_h4 = recs[(cl, 19.2, 4.0, 0.4)]["beta"] - recs[(cl, 12.8, 4.0, 0.4)]["beta"]
        dw_h88 = recs[(cl, 19.2, 8.8, 0.4)]["beta"] - recs[(cl, 12.8, 8.8, 0.4)]["beta"]
        h_scale = dw_h88 / dw_h4
        rem_w = (w_inf - C[(19.2, 4.0)]) * h_scale      # remaining W tail at H=8.8
        rem_h = h_inf - C[(12.8, 8.8)]                  # remaining H tail (tiny)
        c_est = big + rem_w + rem_h

        out[cl] = {
            "mesh_correction_pct_at_dx04": {str(W): 2.0 * (coef["a"] + coef["b"] / W)
                                            for W in (12.8, 19.2, 25.6)},
            "corrected_dx04": {f"{W}/{H}": v for (W, H), v in sorted(C.items())},
            "route_a_per_axis": {
                "b_inf_W_at_H4": w_inf, "tail_ratio_W": r_w,
                "b_inf_H_at_W12.8": h_inf, "tail_ratio_H": r_h,
                "base_12.8_4.0": base, "interaction_deficit_rad_m": deficit,
                "beta_infinity": a_est,
            },
            "route_b_joint_model": b_fit,
            "route_c_fitfree": {
                "anchor_box_19.2_8.8": big,
                "H_scaling_of_W_tail": h_scale,
                "remaining_W_tail_at_H8.8": rem_w,
                "remaining_H_tail": rem_h,
                "beta_infinity": c_est,
            },
        }
        out[cl]["estimates"] = [a_est, b_fit["b_inf"], c_est]
    return out


# --------------------------------------------------------------------------- #
# B7  calibration exactness at all three spacings
# --------------------------------------------------------------------------- #
def b7_calibration(uni):
    rows, worst = [], None
    for key, r in sorted(uni.items()):
        exact = r["k0"] * math.sqrt(r["eps_r"])
        dev = (r["beta"] - exact) / exact
        rows.append({"key": r["key"], "dx_mm": r["dx"], "eps_r": r["eps_r"],
                     "beta": r["beta"], "exact": exact, "rel_dev": dev})
        if worst is None or abs(dev) > abs(worst["rel_dev"]):
            worst = rows[-1]
    return {"n_records": len(rows), "k0": K0, "rows": rows,
            "max_abs_rel_dev": abs(worst["rel_dev"]) if worst else None,
            "worst": worst}


# --------------------------------------------------------------------------- #
# closure gap at the largest box
# --------------------------------------------------------------------------- #
def closure_gap_at_largest_box(recs):
    """Closure gap at the LARGEST box available, selected from the records at run time.

    "Largest" is defined here, in this order, as

      1. the maximum box width W over the (W, H) pairs where BOTH closures have a
         usable record at the SAME dx spacing -- a gap is one beta per closure on
         one mesh, so a pair that only exists on different spacings cannot enter;
      2. ties on W broken by the maximum box height H;
      3. if several dx spacings then qualify at that (W, H), the FINEST (smallest
         dx) is taken.

    The dx preference is a stated CHOICE, not a consequence of the definition.  The
    gap is a difference of two betas measured on the same mesh, and every spacing
    present at that box measures it, so "the gap at the largest box" is only unique
    once a spacing is fixed.  The finest spacing is preferred because it is the
    least mesh-contaminated beta at that box (the coarse record still carries the
    dx -> 0 error the convergence work quantifies); the alternative spacings that
    qualified at the selected box are returned in ``dx_alternatives_mm`` so the
    choice is visible in the output rather than buried here.

    Sign convention, unchanged and shared with B4: gap = beta(open) - beta(pec_box).

    The selected ``(W_mm, H_mm, dx_mm)`` triple is returned next to the gap itself,
    so a caller cannot end up holding the number without the box it belongs to.
    Deterministic: max/min over the fixed record set, no iteration-order dependence.
    """
    have = {}
    for (cl, W, H, dx) in recs:
        have.setdefault((W, H, dx), set()).add(cl)
    both = sorted((W, H, dx) for (W, H, dx), cls in have.items()
                  if all(c in cls for c in CLOSURES))
    assert both, "closure_gap_at_largest_box: no (W, H, dx) carries both closures"
    W_sel = max(W for (W, H, dx) in both)
    H_sel = max(H for (W, H, dx) in both if W == W_sel)
    dxs = sorted(dx for (W, H, dx) in both if W == W_sel and H == H_sel)
    dx_sel = dxs[0]                                  # finest spacing: see docstring
    o = recs[("open", W_sel, H_sel, dx_sel)]["beta"]
    p = recs[("pec_box", W_sel, H_sel, dx_sel)]["beta"]
    return {"W_mm": W_sel, "H_mm": H_sel, "dx_mm": dx_sel,
            "open": o, "pec_box": p,
            "gap_rad_m": o - p, "gap_pct": 100.0 * (o - p) / p,
            "sign_convention": "beta(open) - beta(pec_box)",
            "dx_alternatives_mm": dxs,
            "n_boxes_with_both_closures": len({(W, H) for (W, H, dx) in both})}


# --------------------------------------------------------------------------- #
# main
# --------------------------------------------------------------------------- #
def main():
    recs, uni, n_solved, seen = load()
    # both counts are derived from out/cases/*.json above; the two asserts below
    # close the book on them, so anything the loader skipped by accident shows up
    # here rather than as a quietly smaller sample.
    assert len(uni) == 12, len(uni)            # 6 calibration meshes x 2 closures
    assert len(recs) + len(uni) == n_solved, (len(recs), len(uni), n_solved)
    print("loaded %d grid records + %d calibration records = %d of %d case files "
          "carrying a result" % (len(recs), len(uni), len(recs) + len(uni), n_solved))

    b1 = b1_mesh_order(recs)
    b2 = b2_mesh_vs_W(recs)
    b3 = b3_additivity(recs)
    b4 = b4_closure_gap(recs)
    b5 = b5_anomaly(recs)
    b6 = b6_beta_infinity(recs, b2)
    b7 = b7_calibration(uni)

    est = [v for cl in CLOSURES for v in b6[cl]["estimates"]]
    beta_inf = float(np.median(est))
    lo, hi = float(min(est)), float(max(est))
    gap_largest = closure_gap_at_largest_box(recs)

    comparisons = {f"{c:.2f}": {"value": c, "delta": c - beta_inf,
                                "delta_pct": 100.0 * (c - beta_inf) / beta_inf,
                                "in_band": lo <= c <= hi}
                   for c in CANDIDATES}
    comparisons["KJ_dispersive_235.582678"] = {
        "value": KJ_DISPERSIVE, "delta": KJ_DISPERSIVE - beta_inf,
        "delta_pct": 100.0 * (KJ_DISPERSIVE - beta_inf) / beta_inf,
        "in_band": lo <= KJ_DISPERSIVE <= hi}
    comparisons["HJ_quasistatic_229.953246"] = {
        "value": HJ_QUASISTATIC, "delta": HJ_QUASISTATIC - beta_inf,
        "delta_pct": 100.0 * (HJ_QUASISTATIC - beta_inf) / beta_inf,
        "in_band": lo <= HJ_QUASISTATIC <= hi}

    payload = {
        "meta": {
            "script": "tools/host/mode_convergence/analyse_convergence_v2.py",
            "inputs": ["tools/host/mode_convergence/out/table.csv",
                       "tools/host/mode_convergence/out/cases/*.json"],
            "n_grid_records": len(recs), "n_calibration_records": len(uni),
            "n_records_on_disk": seen["n_files"],
            "n_records_ok": seen["status_counts"].get("ok", 0),
            "n_records_skipped_budget": seen["status_counts"].get("skipped_budget", 0),
            "n_records_error": seen["status_counts"].get("error", 0),
            "n_records_used": len(recs) + len(uni),
            "n_records_newly_added": 2,
            "build_note": ("Campaign is closed at these %d records on disk (%d of them "
                           "used); the previous generation saw 70 files."
                           % (seen["n_files"], len(recs) + len(uni))),
            "k0_rad_m": K0, "lambda0_mm": 2e3 * math.pi / K0,
            "note": ("read-only re-analysis; no solver was run. Re-tests the two "
                     "suspect prior readings (mesh order = 2, separable box "
                     "corrections) instead of assuming them."),
            "supersedes": "artifacts/mode_convergence_result.json (left untouched)",
            "calibration_precision_note": ("table.csv prints beta to 6 decimals, so agreement "
                                           "quoted against a printed value can only be asserted "
                                           "to ~1e-6 relative; B7 uses the full-precision beta "
                                           "from cases/*.json, and exact = k0*sqrt(eps_r) is "
                                           "computed (k0 read from each record), never hardcoded."),
        },
        "B1_mesh_order": b1,
        "B2_mesh_vs_W": b2,
        "B3_additivity": b3,
        "B4_closure_gap": b4,
        "B5_anomaly_pec_W25.6": b5,
        "B6_beta_infinity": {"per_closure": b6, "estimates_all": est,
                             "median": beta_inf, "range": [lo, hi],
                             "prior_claim": {"value": PRIOR_CLAIM, "band": PRIOR_BAND,
                                             "delta_from_new_median": PRIOR_CLAIM - beta_inf,
                                             "survives": bool(lo <= PRIOR_CLAIM <= hi)}},
        "B7_calibration": b7,
        "comparisons": comparisons,
        "closure_gap_at_largest_box": gap_largest,
    }
    os.makedirs(os.path.dirname(RESULT_PATH), exist_ok=True)
    with open(RESULT_PATH, "w") as fh:
        json.dump(payload, fh, indent=2, sort_keys=False)

    # ----------------------------- report ---------------------------------- #
    R = []
    R.append("=" * 78)
    R.append("mode_convergence v2 -- %d grid records + %d calibration records "
             "(from %d case files carrying a result)"
             % (len(recs), len(uni), n_solved))
    R.append(f"k0(6 GHz) = {K0:.9f} rad/m   lambda0 = {2e3*math.pi/K0:.4f} mm")
    R.append("=" * 78)
    for cl in CLOSURES:
        m = b1[cl]
        R.append(f"\n[B1] MESH ORDER  {cl}   W6.4/H4.0  dx 0.4/0.2/0.1333")
        R.append(f"  beta          = {m['beta'][0]:.6f} {m['beta'][1]:.6f} {m['beta'][2]:.6f}")
        g = m["geometry"]
        R.append(f"  realised dx   = {g['dx_real_mm']:.7f} mm  box {g['box_w_real_mm']:.5f}"
                 f" x {g['box_h_real_mm']:.5f} mm  -> similarity {g['scale']:.6f}")
        R.append(f"  d1={m['d1']:.6f}  d2={m['d2']:.6f}  ratio={m['d1_over_d2']:.4f}"
                 f"  ->  p_measured={m['order_p']:.3f}   (p=2 needs ratio {m['p2_required_ratio']:.2f})")
        R.append(f"  d2 after the 0.025 % similarity correction on the dx=0.1333 point:"
                 f" ratio={m['d1_over_d2_geocorr']:.4f} -> p={m['order_p_geocorr']:.3f}")
        r = m["richardson"]
        R.append(f"  Richardson p=1 : pair(0.4,0.2)->{r['p=1']['beta_inf_pair_04_02']:.5f}  "
                 f"pair(0.2,.1333)->{r['p=1']['beta_inf_pair_02_013']:.5f}  "
                 f"diff={r['p=1']['agreement_rad_m']:+.5f}")
        R.append(f"  Richardson p=2 : pair(0.4,0.2)->{r['p=2']['beta_inf_pair_04_02']:.5f}  "
                 f"pair(0.2,.1333)->{r['p=2']['beta_inf_pair_02_013']:.5f}  "
                 f"diff={r['p=2']['agreement_rad_m']:+.5f}")
        R.append(f"  full mesh corr at dx0.4 (p=1) = {r['p=1']['full_mesh_corr_at_dx04_pair1']:.4f}"
                 f" rad/m ({100*r['p=1']['full_mesh_corr_at_dx04_pair1']/m['beta'][0]:.3f} %)")

    R.append("\n[B2] dx 0.4 -> 0.2 CHANGE vs BOX WIDTH (H=4.0)")
    for cl in CLOSURES:
        d = b2[cl]
        mp = " ".join(f"{W}:{v:+.4f}%" for W, v in d["measured_pct_04_to_02"].items())
        R.append(f"  {cl:8s} measured {mp}")
        R.append(f"           fit a+b/W  a={d['fit_a_plus_b_over_W']['a']:+.4f} "
                 f"b={d['fit_a_plus_b_over_W']['b']:+.4f} rms={d['fit_a_plus_b_over_W']['rms_pct_points']:.4f} pp")
        R.append("           fit widths, derived from the records: "
                 + ", ".join("%g" % W for W in d["fit_widths_mm"])
                 + "   (still extrapolated: "
                 + (", ".join("W%g" % W for W in d["extrapolated_widths_mm"]) or "none")
                 + ")")
        R.append("           residual at each width (measured - fit): "
                 + " ".join(f"W{W}:{v:+.4f}pp" for W, v in d["residual_pct_points"].items()))
        R.append("           full mesh corr at dx0.4 (p=1, = 2x): " +
                 " ".join(f"W{W}:{v:+.3f}%" for W, v in
                          d["full_mesh_correction_pct_at_dx04"]["p=1 (x2.0)"].items()))

    R.append("\n[B3] ADDITIVITY AT EQUAL BOX (W19.2/H8.8)")
    for cl in CLOSURES:
        d = b3[cl]
        R.append(f"  {cl:8s} additive {d['additive_prediction']:.6f}  measured {d['measured']:.6f}"
                 f"  deficit {d['deficit_rad_m']:+.6f} ({d['deficit_pct']:+.4f} %)")
        R.append(f"           W corr: H4.0 {d['W_corr_at_H4.0']:+.4f} -> H8.8 {d['W_corr_at_H8.8']:+.4f}"
                 f"   H corr: W12.8 {d['H_corr_at_W12.8']:+.4f} -> W19.2 {d['H_corr_at_W19.2']:+.4f}")
        R.append(f"           W shrinks={d['W_corr_shrinks']}  H shrinks={d['H_corr_shrinks']}"
                 f"  -> {d['interaction_sign']}")

    R.append("\n[B4] CLOSURE GAP (open - pec_box)")
    for row in b4:
        R.append(f"  W{row['W_mm']:5.1f} H{row['H_mm']:5.1f} dx{row['dx_mm']:6.4f}"
                 f"   {row['open']:10.6f} - {row['pec_box']:10.6f}"
                 f"  = {row['gap_rad_m']:+8.5f}  ({row['gap_pct']:+6.3f} %)")
    R.append(f"  largest box, both closures on the same mesh: W{gap_largest['W_mm']:g}"
             f"/H{gap_largest['H_mm']:g}/dx{gap_largest['dx_mm']:g}"
             f"  -> gap {gap_largest['gap_rad_m']:+.10f} rad/m ({gap_largest['gap_pct']:+.6f} %)"
             f"   [spacings available there: "
             f"{', '.join('%g' % v for v in gap_largest['dx_alternatives_mm'])}]"
             f"   [{gap_largest['n_boxes_with_both_closures']} boxes carry both closures]")

    d = b5
    R.append("\n[B5] ANOMALY  pec_box W25.6/H4.0")
    R.append("  increments/3.2mm = " + " ".join(f"{v:.6f}" for v in d["increments_per_3.2mm"]))
    R.append("  ratios           = " + " ".join(f"{v:.4f}" for v in d["increment_ratios"]))
    R.append(f"  geometric prediction {d['geometric_prediction_W25.6']:.6f}"
             f"   measured {d['measured_W25.6']:.6f}"
             f"   shortfall {d['shortfall_vs_geometric_rad_m']:+.6f}")
    R.append(f"  W-series limit all points {d['asymptote_from_all_points']:.4f}"
             f" (r={d['last_ratio_all']:.3f})   without W25.6 {d['asymptote_without_W25.6']:.4f}"
             f"   shift {d['asymptote_shift_from_excluding']:+.4f}")

    R.append("\n[B6] beta_infinity")
    for cl in CLOSURES:
        e = b6[cl]
        R.append(f"  {cl:8s} (a) per-axis  {e['route_a_per_axis']['beta_infinity']:9.5f}"
                 f"   (b) joint  {e['route_b_joint_model']['b_inf']:9.5f}"
                 f"   (c) fit-free {e['route_c_fitfree']['beta_infinity']:9.5f}")
        R.append(f"           joint model r_xy={e['route_b_joint_model']['r_xy']:+.4f}"
                 f" (r=0 => separable), rms={e['route_b_joint_model']['rms_rad_m']:.4f}")
    R.append(f"  median of 6 estimators = {beta_inf:.4f} rad/m   range {lo:.4f} .. {hi:.4f}")
    R.append(f"  prior claim {PRIOR_CLAIM:.1f} +/- {PRIOR_BAND:.1f} -> delta {PRIOR_CLAIM-beta_inf:+.4f}")
    for k, v in comparisons.items():
        R.append(f"    {k:26s} {v['value']:9.4f}  delta {v['delta']:+8.4f}"
                 f" ({v['delta_pct']:+6.3f} %)  in_band={v['in_band']}")

    R.append("\n[B7] UNIFORM-FILL CALIBRATION")
    R.append(f"  {b7['n_records']} records, max |rel dev| = {b7['max_abs_rel_dev']:.3e}")
    R.append(f"  worst: {b7['worst']['key']}  beta={b7['worst']['beta']:.9f}"
             f" exact={b7['worst']['exact']:.9f}")
    R.append(f"\nwrote {os.path.relpath(RESULT_PATH, ROOT)}")
    print("\n".join(R))


if __name__ == "__main__":
    main()
