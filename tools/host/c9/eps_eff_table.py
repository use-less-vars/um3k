#!/usr/bin/env python3
"""Reproducible eps_eff ladder for the six Campaign A boxes.

out/refit_windows.csv stores beta per (box, n_win, estimator) but no eps_eff column, and no
document quotes a per-box eps_eff value; this driver makes it checkable:
eps_eff = (beta * C_LIGHT / omega)**2, omega = 2*pi*f0.

f0 is the ONE modelling choice, and it is NOT the 5.83 GHz carrier: Campaign A was driven at
5.83 GHz (F_PULSE) but ANALYSED at 6146493477.532686 Hz, 5.4 % high, because run_pulse.py
never sets f_target and the DFT snap fell back to MS_F_TARGET = 6.0e9 (n_acc 3200, dt
5.084199652082656e-13 -> 10/(3200*dt); docs/analysis/c12_frequency_provenance.md 4-5).
Not re-derived here: --f0-hz > the capture's own study_f0 > F0_CAMPAIGN_A_HZ.  No repo module
is imported (a CSV and npz headers only), so no sys.path bootstrap is needed.

    python3 tools/host/c9/eps_eff_table.py --selftest
    python3 tools/host/c9/eps_eff_table.py         # writes out/eps_eff_table.csv
"""

import argparse
import csv
import json
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "out")
C_LIGHT = 299792458.0                  # m/s, exact (SI)
F0_CAMPAIGN_A_HZ = 6146493477.532686   # Campaign A analysis tone, c12 sections 4-5
IN_CSV = os.path.join(OUT_DIR, "refit_windows.csv")
OUT_CSV = os.path.join(OUT_DIR, "eps_eff_table.csv")

COLUMNS = ("box", "n_clean", "n_pml", "n_win", "estimator", "f0_hz", "f0_source",
           "beta", "eps_eff", "eps_eff_over_1_minus_1", "rel_ppm")
BOXES = ("xbase", "xpad40", "pml12", "nc30", "nc45", "nc60")
FREQ_KEYS = ("study_f0", "f", "f0", "f_target")
# Quoted in the C12 theory review brief.  Five decimals -> half a unit in the last
# place is 5 ppm, which is the MATCH tolerance.
QUOTED_GLOBAL = {"nc30": 1.00512, "nc45": 1.00459, "nc60": 1.00436}
QUOTED_FAR = {"nc30": 1.00178, "nc45": 1.00147, "nc60": 1.00234}
MATCH_TOL_PPM = 5.0
LADDER_BOXES = ("nc30", "nc45", "nc60")
# Ground truth for the clearance column: xbase/xpad40/pml12 are the three n_clean=18
# boxes.  A blank n_clean there is not cosmetic - a downstream "n_clean >= 30" filter
# would drop xbase, the box that supplies the 10190 ppm collapse.
N_CLEAN_EXPECT = {"xbase": 18, "xpad40": 18, "pml12": 18, "nc30": 30, "nc45": 45, "nc60": 60}
GLOBAL_PAIR = ("line2", 406)           # whole record
FAR_PAIR = ("far", 150)                # far_window's own window


def eps_eff_from_beta(beta, f0_hz):
    return (beta * C_LIGHT / (2.0 * math.pi * f0_hz)) ** 2


def beta_from_eps_eff(eps, f0_hz):
    return math.sqrt(eps) * 2.0 * math.pi * f0_hz / C_LIGHT


def capture_path(box):
    if box == "xbase":
        return os.path.join(OUT_DIR, "pulse_pml_capture.npz")
    return os.path.join(OUT_DIR, "variants", box, "full", "pulse_pml_capture.npz")


def f0_from_npz(path):
    """(hz, source) from the capture, else (None, why).  Accepted: study_f0 (what
    emfit/studies.py stores), f, f0, f_target, top level or via the variant_box JSON.
    dt is looked for too, but dt is not a frequency and f0 is not re-derived here."""
    try:
        z = np.load(path, allow_pickle=False)
    except Exception as exc:                                       # noqa: BLE001
        return None, "npz unreadable (%s: %s)" % (type(exc).__name__, exc)
    cands = [(k, z[k]) for k in z.files if k in FREQ_KEYS]
    if "variant_box" in z.files:
        try:
            vb = json.loads(str(z["variant_box"][()]))
        except Exception:                                          # noqa: BLE001
            vb = {}
        cands += [("variant_box.%s" % k, vb[k]) for k in vb if k in FREQ_KEYS]
    for key, arr in cands:
        a = np.asarray(arr)
        if a.size == 1 and math.isfinite(float(a.reshape(-1)[0])) and float(a.reshape(-1)[0]) > 0:
            return float(a.reshape(-1)[0]), "npz:%s" % key
    return None, "no frequency key (%s); dt present=%s, not a frequency" % ("/".join(FREQ_KEYS), "dt" in z.files)

def n_clean_from_npz(path):
    """(n_clean, source) from the capture; NEVER blank.  The input CSV leaves this column
    EMPTY for the three n_clean=18 boxes, which is exactly where a blank turns into a silent
    drop, so a blank is derived here instead.  Accepted, in this order:
      variant_box["n_clean"]   what the variant driver stored (5 of the 6 captures; xbase
                               carries no variant_box key at all);
      ny, n_strip, n_pml       the transverse extent ny = n_strip + 2*(n_clean + n_pml),
                               i.e. n_clean = (ny - n_strip - 2*n_pml) / 2 (xbase only).
    Both rules were checked against all six captures: 18/18/18/30/45/60."""
    try:
        z = np.load(path, allow_pickle=False)
    except Exception as exc:                                       # noqa: BLE001
        return None, "npz unreadable (%s: %s)" % (type(exc).__name__, exc)
    json_clean = None
    if "variant_box" in z.files:
        try:
            vb = json.loads(str(z["variant_box"][()]))
        except Exception:                                          # noqa: BLE001
            vb = {}
        if "n_clean" in vb:
            json_clean = int(vb["n_clean"])
    geom_clean = None
    if all(k in z.files for k in ("ny", "n_strip", "n_pml")):
        ny = int(np.asarray(z["ny"]).reshape(-1)[0])
        n_strip = int(np.asarray(z["n_strip"]).reshape(-1)[0])
        n_pml = int(np.asarray(z["n_pml"]).reshape(-1)[0])
        num = ny - n_strip - 2 * n_pml
        if num > 0 and num % 2 == 0:
            geom_clean = num // 2
    if json_clean is not None and geom_clean is not None and json_clean != geom_clean:
        print("!! n_clean DISAGREEMENT %s: variant_box=%d geometry=%d -> using variant_box"
              % (path, json_clean, geom_clean), flush=True)
    if json_clean is not None:
        return json_clean, "npz:variant_box.n_clean"
    if geom_clean is not None:
        return geom_clean, "npz:ny"
    return None, "no variant_box.n_clean and no ny/n_strip/n_pml geometry"


def build_rows(csv_path, cli_f0=None):
    """Rows with eps_eff, each tagged with the f0 that produced it and where it came from."""
    if not os.path.exists(csv_path):
        raise SystemExit("missing %s" % csv_path)
    print("f0 provenance per capture:", flush=True)
    f0_by_box = {}
    for box in BOXES:
        path = capture_path(box)
        if not os.path.exists(path):
            print("  %-7s NO CAPTURE (%s) -> shared fallback" % (box, path), flush=True)
            f0_by_box[box] = (None, "missing-capture")
            continue
        f0_by_box[box] = f0_from_npz(path)
        hz, src = f0_by_box[box]
        print("  %-7s %-22s %s" % (box, ("%.16g Hz" % hz) if hz else "NO FREQUENCY", src), flush=True)
    n_npz = sum(1 for hz, _ in f0_by_box.values() if hz)
    if cli_f0 is not None:
        print("F0 SOURCE: --f0-hz %.16g Hz OVERRIDES every capture (%d npz tones ignored)." % (cli_f0, n_npz), flush=True)
    elif n_npz == len(f0_by_box):
        vals = [f0_by_box[b][0] for b in BOXES]
        print("F0 SOURCE: per-capture npz frequency for %d/%d boxes (spread %.2e relative - one DFT snap, six captures)." % (n_npz, len(f0_by_box), (max(vals) - min(vals)) / min(vals)), flush=True)
    else:
        print("!" * 100, flush=True)
        print("!! ASSUMPTION: ONE SHARED f0 = %.16g Hz is ASSUMED for all %d boxes; %d capture(s) carry no "
              "frequency.  Supported only because all six share the 5.83 GHz carrier, the cell size (hence dt) and "
              "therefore the DFT snap that sets the analysis tone (c12_frequency_provenance.md section 5)."
              % (F0_CAMPAIGN_A_HZ, len(f0_by_box), len(f0_by_box) - n_npz), flush=True)
        print("!" * 100, flush=True)

    rows = []
    n_clean_by_box = {}
    n_clean_src = {}
    with open(csv_path, newline="") as fh:
        for raw in csv.DictReader(fh):
            if not raw["beta"].strip():
                continue
            if cli_f0 is not None:
                f0, src = float(cli_f0), "cli:--f0-hz"
            else:
                hz, why = f0_by_box.get(raw["box"], (None, "box-not-in-BOXES"))
                f0, src = (float(hz), why) if hz else (F0_CAMPAIGN_A_HZ, "assumed:shared")
            clean = raw["n_clean"].strip()
            if clean:
                n_clean = clean
            else:
                if raw["box"] not in n_clean_by_box:
                    n_clean_by_box[raw["box"]] = n_clean_from_npz(capture_path(raw["box"]))
                val, n_src = n_clean_by_box[raw["box"]]
                if val is None:
                    raise SystemExit("blank n_clean for box %s in %s and the capture supplies none (%s)"
                                     % (raw["box"], csv_path, n_src))
                n_clean = str(val)
                n_clean_src[n_src] = n_clean_src.get(n_src, 0) + 1
            beta = float(raw["beta"])
            eps = eps_eff_from_beta(beta, f0)
            rows.append(dict(box=raw["box"], n_clean=n_clean, n_pml=raw["n_pml"], n_win=int(raw["n_win"]),
                             estimator=raw["estimator"], f0_hz=f0, f0_source=src, beta=beta, eps_eff=eps,
                             eps_eff_over_1_minus_1=eps - 1.0, rel_ppm=1e6 * (eps - 1.0)))
    if n_clean_src:
        print("N_CLEAN: %d/%d rows had a BLANK csv n_clean and took it from the capture (%s)."
              % (sum(n_clean_src.values()), len(rows),
                 ", ".join("%s x%d" % kv for kv in sorted(n_clean_src.items()))), flush=True)
    else:
        print("N_CLEAN: all %d rows carried a csv n_clean; nothing derived." % len(rows), flush=True)

    return rows


def write_csv(rows, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(COLUMNS), extrasaction="ignore")
        writer.writeheader()
        for r in rows:                    # flush per row: a partial table stays usable
            writer.writerow({k: ("%.17g" % r[k]) if isinstance(r[k], float) else r[k] for k in COLUMNS})
            fh.flush()
    print("wrote %d rows -> %s" % (len(rows), path), flush=True)


def cell(rows, box, est, n_win):
    for r in rows:
        if r["box"] == box and r["estimator"] == est and r["n_win"] == n_win:
            return r
    raise SystemExit("no CSV row for box=%s estimator=%s n_win=%d" % (box, est, n_win))


def report(rows):
    for tag, (est, n_win) in (("LADDER-GLOBAL", GLOBAL_PAIR), ("LADDER-FAR", FAR_PAIR)):
        print("\n[%s] estimator=%s n_win=%d %s" % (tag, est, n_win, "(whole record)" if n_win == 406 else "(far window)"), flush=True)
        for box in LADDER_BOXES:
            r = cell(rows, box, est, n_win)
            print("  %-7s eps_eff=%.6f  (eps_eff-1=%+.6f, %+.1f ppm, beta=%.12g)"
                  % (box, r["eps_eff"], r["eps_eff_over_1_minus_1"], r["rel_ppm"], r["beta"]), flush=True)
    print("\n[CHECK] quoted (C12 theory review brief) vs computed; MATCH if |diff| <= %.1f ppm (half a unit in the last quoted decimal)." % MATCH_TOL_PPM, flush=True)
    for tag, quoted, est, n_win in (("global", QUOTED_GLOBAL) + GLOBAL_PAIR, ("far", QUOTED_FAR) + FAR_PAIR):
        ds = []
        for box in LADDER_BOXES:
            r, q = cell(rows, box, est, n_win), quoted[box]
            d = r["rel_ppm"] - 1e6 * (q - 1.0)
            ds.append(d)
            print("  %-6s %-7s quoted %.5f  computed %.9f  diff %+8.2f ppm -> %s"
                  % (tag, box, q, r["eps_eff"], d, "MATCH" if abs(d) <= MATCH_TOL_PPM else "DIFFERS"), flush=True)
        m = max(map(abs, ds))
        print("  %-6s LADDER %s/%d: max|diff| = %.2f ppm -> %s" % (tag, est, n_win, m, "MATCH" if m <= MATCH_TOL_PPM else "DIFFERS"), flush=True)
    print("\n[CHECK] best (estimator, n_win) per quoted value, over ALL pairs present:", flush=True)
    for tag, quoted in (("global", QUOTED_GLOBAL), ("far", QUOTED_FAR)):
        for box, q in quoted.items():
            b = min((r for r in rows if r["box"] == box), key=lambda r: abs(r["rel_ppm"] - 1e6 * (q - 1.0)))
            d = b["rel_ppm"] - 1e6 * (q - 1.0)
            print("  %-6s %-7s quoted %.5f -> best %s/%d  eps_eff=%.9f  diff %+.2f ppm  %s"
                  % (tag, box, q, b["estimator"], b["n_win"], b["eps_eff"], d, "MATCH" if abs(d) <= MATCH_TOL_PPM else "NO PAIR MATCHES"), flush=True)
    print("\n[LADDER] all six boxes at both pairs, eps_eff to 9 decimals:", flush=True)
    print("  %-8s %-8s %-20s %-20s %s" % ("box", "n_clean", "line2/406 global", "far/150 far window", "far-global ppm"), flush=True)
    for box in BOXES:
        g, f = cell(rows, box, *GLOBAL_PAIR), cell(rows, box, *FAR_PAIR)
        print("  %-8s %-8s %-20.9f %-20.9f %+.0f"
              % (box, g["n_clean"] or "-", g["eps_eff"], f["eps_eff"], 1e6 * (f["eps_eff"] - g["eps_eff"])), flush=True)


def selftest(rows):
    bad = [r for r in rows if not (math.isfinite(r["eps_eff"]) and r["eps_eff"] > 0.0)]
    print("\nCHECK every eps_eff finite and > 0: %d rows, %d bad -> %s"
          % (len(rows), len(bad), "PASS" if (rows and not bad) else "FAIL"), flush=True)
    for r in bad[:5]:
        print("  BAD %s/%d/%s eps_eff=%r" % (r["box"], r["n_win"], r["estimator"], r["eps_eff"]), flush=True)
    r = rows[0]
    eps = eps_eff_from_beta(r["beta"], r["f0_hz"])
    back = beta_from_eps_eff(eps, r["f0_hz"])
    rt = abs(back - r["beta"]) / abs(r["beta"])
    print("CHECK round trip on %s/%d/%s: beta=%.17g -> eps_eff=%.17g (table %.17g) -> beta=%.17g, rel=%.3e"
          % (r["box"], r["n_win"], r["estimator"], r["beta"], eps, r["eps_eff"], back, rt), flush=True)
    ok_rt = bool(math.isfinite(rt) and rt < 1e-12 and eps == r["eps_eff"])
    print("CHECK round trip rel error %.3e < 1e-12 -> %s" % (rt, "PASS" if ok_rt else "FAIL"), flush=True)
    print("\nCHECK every box has a non-empty positive integer n_clean (the clearance column):", flush=True)
    ok_nc = True
    got = {}
    for box in BOXES:
        vals = sorted({str(r["n_clean"]).strip() for r in rows if r["box"] == box})
        v = None
        if len(vals) == 1:
            try:
                v = int(vals[0])
            except ValueError:
                v = None
        good = bool(v is not None and v > 0 and v == N_CLEAN_EXPECT[box])
        ok_nc = ok_nc and good
        got[box] = v
        print("  %-7s n_clean=%-12s expected %-3d -> %s"
              % (box, (vals[0] if len(vals) == 1 else (",".join(vals) or "<no rows>")),
                 N_CLEAN_EXPECT[box], "ok" if good else "BAD"), flush=True)
    print("CHECK six-box n_clean (%s) == (%s) -> %s"
          % (",".join(str(got[b]) for b in BOXES), ",".join(str(N_CLEAN_EXPECT[b]) for b in BOXES),
             "PASS" if ok_nc else "FAIL"), flush=True)
    ok = bool(rows) and not bad and ok_rt and ok_nc
    print("SELFTEST: %s" % ("PASS" if ok else "FAIL"), flush=True)
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="eps_eff ladder from the stored beta in refit_windows.csv.")
    ap.add_argument("--csv", default=IN_CSV, help="input CSV (default %s)" % IN_CSV)
    ap.add_argument("--out", default=OUT_CSV, help="output CSV (default %s)" % OUT_CSV)
    ap.add_argument("--f0-hz", type=float, default=None,
                    help="override the analysis tone for every box (default: the capture's study_f0, else %.6f Hz)"
                         % F0_CAMPAIGN_A_HZ)
    ap.add_argument("--selftest", action="store_true", help="round-trip and finiteness gates")
    args = ap.parse_args(argv)
    if args.f0_hz is not None and not (math.isfinite(args.f0_hz) and args.f0_hz > 0.0):
        raise SystemExit("--f0-hz must be finite and positive, got %r" % (args.f0_hz,))
    rows = build_rows(args.csv, args.f0_hz)
    if args.selftest:
        return selftest(rows)
    write_csv(rows, args.out)
    report(rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
