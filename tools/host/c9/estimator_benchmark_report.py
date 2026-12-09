#!/usr/bin/env python3
"""Pivot-table report over tools/host/c9/out/estimator_benchmark_{bias,beta2,noise}.csv.

Per stage (bias = beta_true 129.15, beta2 = beta_true 122.45) it prints, per
alpha_true: beta_ppm_err pivots for N2_full / FAR150 / N1_full / LINE2_full,
abs_alpha_err pivots for FAR150 / LINE2_full, and conditioning (LINE2_full
beta_sigma + rho, N2_full residual).  Then a FAR150-minus-N2_full DELTA table,
seed statistics for the noise stage, and a fixed CAMPAIGN COMPARISON block.
Prints to stdout only; writes no files.
"""

from __future__ import annotations

import csv
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
THETAS = (0.0, 90.0, 180.0, 270.0)
EST_PPM = ("N2_full", "FAR150", "N1_full", "LINE2_full")
EST_ALPHA = ("FAR150", "LINE2_full")

CAMPAIGN = [
    ("frozen", 18, 129.625592238, 0.746013241, 129.80678390351662),
    ("xpad40", 18, 129.619952902, 0.756948741, 129.80591843292746),
    ("pml12", 18, 129.419217912, 0.677666397, 129.6371366772572),
    ("nc30", 30, 128.935256120, 0.074216421, 129.15061200940264),
    ("nc45", 45, 128.915713316, -0.002069299, 129.116574445979),
    ("nc60", 60, 128.971639572, 0.029098766, 129.101593671328),
]


def parse_extra(text):
    out = {}
    for part in (text or "").split(";"):
        if "=" in part:
            k, v = part.split("=", 1)
            try:
                out[k.strip()] = float(v)
            except ValueError:
                out[k.strip()] = v
    return out


def read_rows(path):
    """Rows of one stage CSV; a half-written trailing row is skipped."""
    if not os.path.exists(path):
        return []
    rows = []
    with open(path, newline="") as fh:
        for rec in csv.DictReader(fh):
            try:
                row = {"beta_true": float(rec["beta_true"]),
                       "alpha_true": float(rec["alpha_true"]),
                       "gam_abs": float(rec["gam_abs"]),
                       "theta": float(rec["gam_theta_deg"]),
                       "noise_rel": float(rec["noise_rel"]),
                       "seed": int(float(rec["seed"])),
                       "estimator": rec["estimator"].strip(),
                       "ppm": float(rec["beta_ppm_err"]),
                       "alpha_err": float(rec["abs_alpha_err"])}
            except (KeyError, TypeError, ValueError):
                continue
            row["extra"] = parse_extra(rec.get("extra"))
            rows.append(row)
    return rows


def near(a, b, tol=1e-9):
    return abs(float(a) - float(b)) <= tol


def cell(rows, est, alpha, gam, theta):
    for r in rows:
        if (r["estimator"] == est and near(r["alpha_true"], alpha)
                and near(r["gam_abs"], gam, 1e-12) and near(r["theta"], theta)):
            return r
    return None


def pivot(title, rows, est, alpha, getter, fmt, width):
    print("=== %s ===" % title)
    if not [r for r in rows if r["estimator"] == est]:
        print("  (no rows)\n")
        return
    print("  %-9s" % "gam_abs"
          + "".join(" %*s" % (width, "th=%g" % t) for t in THETAS))
    for gam in sorted({r["gam_abs"] for r in rows if r["estimator"] == est}):
        cells = []
        for theta in THETAS:
            r = cell(rows, est, alpha, gam, theta)
            cells.append(" %*s" % (width,
                                   "--" if r is None else fmt(getter(r))))
        print("  %-9.4g" % gam + "".join(cells))
    print()


def report_stage(name, rows):
    print("#" * 78)
    print("## STAGE %s   (%d rows)" % (name, len(rows)))
    if not rows:
        print("## no rows present yet\n")
        return
    print("## beta_true present: %s"
          % sorted({round(r["beta_true"], 6) for r in rows}))
    print("#" * 78 + "\n")
    for alpha in sorted({r["alpha_true"] for r in rows}):
        sub = [r for r in rows if near(r["alpha_true"], alpha)]
        print("---- alpha_true = %g ----" % alpha)
        for est in EST_PPM:
            pivot("%s alpha=%g %s (ppm)" % (name, alpha, est), sub, est, alpha,
                  lambda r: r["ppm"], lambda v: "%.1f" % v, 12)
        for est in EST_ALPHA:
            pivot("%s alpha=%g %s abs_alpha_err (1/m)" % (name, alpha, est), sub,
                  est, alpha, lambda r: r["alpha_err"], lambda v: "%.4e" % v, 13)
        pivot("%s alpha=%g LINE2_full CONDITIONING sigma/rho" % (name, alpha),
              sub, "LINE2_full", alpha, lambda r: r["extra"],
              lambda e: "sigma=%.2e rho=%.3f"
              % (e.get("beta_sigma", float("nan")), e.get("rho", float("nan"))),
              22)
        pivot("%s alpha=%g N2_full CONDITIONING residual" % (name, alpha),
              sub, "N2_full", alpha,
              lambda r: r["extra"].get("residual", float("nan")),
              lambda v: "resid=%.3e" % v, 14)


def report_delta(name, rows):
    print("=== %s DELTA: beta_ppm_err(FAR150) - beta_ppm_err(N2_full) ===" % name)
    if not rows:
        print("  (no rows)\n")
        return
    for alpha in sorted({r["alpha_true"] for r in rows}):
        sub = [r for r in rows if near(r["alpha_true"], alpha)]
        print("  -- alpha_true = %g" % alpha)
        print("  %-9s" % "gam_abs"
              + "".join(" %12s" % ("th=%g" % t) for t in THETAS))
        for gam in sorted({r["gam_abs"] for r in sub
                           if r["estimator"] in ("FAR150", "N2_full")}):
            cells = []
            for theta in THETAS:
                a = cell(sub, "FAR150", alpha, gam, theta)
                b = cell(sub, "N2_full", alpha, gam, theta)
                cells.append(" %12s" % ("--" if a is None or b is None
                                        else "%.1f" % (a["ppm"] - b["ppm"])))
            print("  %-9.4g" % gam + "".join(cells))
    print()


def report_noise(rows):
    print("#" * 78)
    print("## STAGE noise   (%d rows)" % len(rows))
    if not rows:
        print("## noise CSV absent or empty -> skipped\n")
        return
    print("## beta_true: %s   seeds: %s"
          % (sorted({round(r["beta_true"], 6) for r in rows}),
             sorted({r["seed"] for r in rows})))
    print("#" * 78 + "\n")
    for alpha in sorted({r["alpha_true"] for r in rows}):
        for nr in sorted({r["noise_rel"] for r in rows}):
            sub = [r for r in rows if near(r["alpha_true"], alpha)
                   and near(r["noise_rel"], nr)]
            for est in ("N2_full", "FAR150"):
                nseed = max((len({r["seed"] for r in sub
                                if r["estimator"] == est
                                and near(r["gam_abs"], g, 1e-12)
                                and near(r["theta"], th)})
                             for g in {r["gam_abs"] for r in sub
                                       if r["estimator"] == est}
                             for th in THETAS), default=0)
                print("=== noise alpha=%g noise_rel=%g %s beta_ppm_err "
                      "mean/sd over %d seeds ===" % (alpha, nr, est, nseed))
                print("  %-9s" % "gam_abs"
                      + "".join(" %16s" % ("th=%g" % t) for t in THETAS))
                for gam in sorted({r["gam_abs"] for r in sub
                                   if r["estimator"] == est}):
                    cells = []
                    for theta in THETAS:
                        vals = [r["ppm"] for r in sub
                                if r["estimator"] == est
                                and near(r["gam_abs"], gam, 1e-12)
                                and near(r["theta"], theta)]
                        cells.append(" %16s" % ("--" if not vals else "%.2f/%.2f"
                                                % (float(np.mean(vals)),
                                                   float(np.std(vals)))))
                    print("  %-9.4g" % gam + "".join(cells))
                print()


def report_campaign():
    print("=" * 78)
    print("CAMPAIGN COMPARISON (verbatim measured data; rel_ppm vs study_beta)")
    print("=" * 78)
    print("  %-8s %7s %16s %13s %18s %12s"
          % ("box", "n_clean", "beta_far", "alpha_far", "study_beta", "rel_ppm"))
    for box, n_clean, beta_far, alpha_far, study_beta in CAMPAIGN:
        print("  %-8s %7d %16.9f %13.9f %18.14f %12.1f"
              % (box, n_clean, beta_far, alpha_far, study_beta,
                 (beta_far - study_beta) / study_beta * 1e6))
    print()


def main():
    data = {}
    print("rows per stage CSV:")
    for name in ("bias", "beta2", "noise"):
        path = os.path.join(OUT, "estimator_benchmark_%s.csv" % name)
        data[name] = read_rows(path)
        print("  %-6s %-46s %5d rows%s"
              % (name, path, len(data[name]),
                 "" if os.path.exists(path) else "  (ABSENT)"))
    print()
    for name in ("bias", "beta2"):
        report_stage(name, data[name])
        report_delta(name, data[name])
    report_noise(data["noise"])
    report_campaign()


if __name__ == "__main__":
    main()
