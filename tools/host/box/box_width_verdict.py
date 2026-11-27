#!/usr/bin/env python3
"""box_width_verdict.py -- beta/k0 of a box3d dump at ANY PEC strip width.

The width-aware successor to temp/sheet-large/host_runs/box_verdict.py, which
hard-codes (ny, nk, iy_node) per dump and a single N_STRIP = 12.  Here the strip
width comes off the command line and the y geometry is DERIVED from it by the
SAME rule boxstudy._resolve uses, so the numbers this prints are the numbers the
run's own banner declares:

    ny       = 2*n_pml + n_strip + 2*n_clean          (studies.py:3115-3117)
    j0       = n_pml + n_clean                        first strip cell layer
    strip    = cells j0 .. j0+n_strip-1
    iy_node  = j0 + (n_strip - 1) // 2                centre y NODE

The (n_strip - 1) // 2 centre node is what boxstudy prints as ``iy_node``, and it
is defined for an EVEN width too (width 8 -> j0+3, i.e. the 4th of the 8 cells,
the same lower-middle convention studies' j_centre = j0 + n_strip//2 follows).
Because a single column is a choice and not a measurement, every run is ALSO
reduced over the whole strip (mean of the n_strip columns) and both numbers are
printed; the column value is the one comparable to the recorded +6074.86 ppm
reference, the strip-averaged one is the check that the choice did not matter.

Reduction (verbatim from box_verdict.py / portsolve3.py):
    V(x)    = -sum_{k < n_sub} Ez[station, iy_node, k] * cell
    beta    = portsolve3.solve_global(x, V, x[0], pi/cell, grid=400)
    beta/k0 -> TEM in a uniform medium demands exactly 1.0; ppm = (beta/k0-1)*1e6

The fit module imported is the TRACKED copy at tools/host/fit/portsolve3.py
(two-wave global least squares + golden-section refinement), never logs/.

Two diagnostics of box_verdict.py are carried over verbatim and printed on the
DIAG line, next to (never instead of) the RESULT line: alpha = -d/dx ln|V| by
OLS in Np/m, and beta_ph_ls = -median of portsolve3.local_slopes(half=6).  The
dump's own plane_f is checked against F0 in the gate: a dump written at another
tone would silently mis-scale every beta/k0, so it is refused instead.  The
SPREAD block works on TWO AXES, not one.  n_pml is not on the command line: it
is INFERRED from the dump's own y size by inverting the same relation,
n_pml = (ny - n_strip - 2*n_clean) / 2, and a dump for which that is not a
positive integer is refused with the usual [STOP] (exit 1, no RESULT line) -- so
a thick-PML dump can never be read as a width point by accident.  The SPREAD
block is printed per (medium, n_pml) GROUP: widths are compared only inside a
group, at distinct widths, in one medium.  Anything else is omitted with a
notice, since index-paired widths across two media or two PML thicknesses
compare nothing.

Usage
    python3 tools/host/box/box_width_verdict.py \\
        --run w8:8:temp/box_width/dump_box_base_w8.npz \\
        --run w16:16:temp/box_width/dump_box_base_w16.npz \\
        --run w24:24:temp/box_width/dump_box_base_w24.npz \\
        --out temp/box_width/verdict.txt

    A run is TAG:NSTRIP:PATH (a colon in PATH is fine: only the first two colons
    split).  Exit 0 when every dump passed the shape gate and was reduced, 1 when
    at least one dump was refused -- a refused dump prints NO RESULT line, so a
    number can never be quoted for a dump whose geometry was not confirmed.
"""

from __future__ import annotations

import argparse
import math
import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(_HERE), "fit"))
import portsolve3 as P                                            # noqa: E402

CELL = 2.6666666666666667e-4          # T.H / n_sub = 1.6e-3 / 6
C0 = 299792458.0
F0 = 5.827786408327289e9              # trackA_energy.F0, the audit's own tone
K0 = 2.0 * math.pi * F0 / C0          # beta/k0 == 1.0 is the TEM closed form
N_SUB = 6                             # substrate cells -> gap k = 0..5
N_AIR = 27                            # air cells above the strip
N_PML = 6
N_CLEAN = 18                          # lateral clearance, HELD FIXED per width
WINDOW = (257, 393)                   # the operative window of box_verdict.py
MEDIUM_TOL = 5e-2                     # beta/k0 spread that still counts as ONE
                                      # medium: a width trend moves it by ppm,
                                      # eps_r 4.4 puts it at 2.10 vs 1.00
NEED = ("plane_Ez", "plane_station_cells", "plane_station_x", "plane_f")


def geometry(n_strip, n_clean=N_CLEAN, n_pml=N_PML, n_sub=N_SUB, n_air=N_AIR):
    """The y geometry of one strip width, by boxstudy._resolve's own rules."""
    ny = 2 * n_pml + n_strip + 2 * n_clean
    j0 = n_pml + n_clean
    return dict(n_strip=n_strip, n_clean=n_clean, n_sub=n_sub, n_pml=n_pml,
                ny=ny, nz=n_sub + n_air, j0=j0, j1=j0 + n_strip,
                j_strip=(j0, j0 + n_strip - 1),
                iy_node=j0 + (n_strip - 1) // 2)


def load(path):
    with np.load(path) as z:
        missing = [k for k in NEED if k not in z.files]
        if missing:
            raise KeyError("%s: missing key(s) %s" % (path, missing))
        return dict(name=os.path.basename(path),
                    Ez=np.asarray(z["plane_Ez"]),
                    cells=np.asarray(z["plane_station_cells"]).astype(int),
                    x=np.asarray(z["plane_station_x"]).astype(float),
                    f=float(z["plane_f"]))


def infer_n_pml(ny, n_strip, n_clean=N_CLEAN):
    """n_pml implied by a dump's own y size: ny = 2*n_pml + n_strip + 2*n_clean.

    Returns None unless the implied n_pml is a positive integer, i.e. unless the
    dump can be a box at SOME whole-cell PML thickness.  The inference is the
    inverse of the geometry() relation, so a dump built by boxstudy --n-pml N
    reads back as exactly N, and the default dumps read back as N_PML = 6.
    """
    rem = int(ny) - int(n_strip) - 2 * int(n_clean)
    if rem < 2 or rem % 2:
        return None
    return rem // 2


def medium_of(ratios):
    """Cluster beta/k0 into media; returns each row's medium key.

    Members within MEDIUM_TOL of the cluster's lowest ratio are ONE medium, and
    the key is that lowest ratio (so the SPREAD line names the medium it is
    talking about, e.g. beta/k0 = 1.006075 for vacuum, 2.100670 for the fill).
    """
    keys = [0.0] * len(ratios)
    base = None
    for i in sorted(range(len(ratios)), key=lambda j: ratios[j]):
        if base is None or ratios[i] / base - 1.0 >= MEDIUM_TOL:
            base = ratios[i]
        keys[i] = base
    return keys


def check(d, g, path):
    """Shape/key gate: empty list == the dump is the geometry it claims."""
    E, bad = d["Ez"], []
    if E.ndim != 3:
        return ["%s: plane_Ez is %dD, expected [station, iy, k]" % (path, E.ndim)]
    if E.shape[0] != d["cells"].size:
        bad.append("%s: plane_Ez station axis %d != station_cells %d"
                   % (path, E.shape[0], d["cells"].size))
    if E.shape[1] != g["ny"] + 1:
        bad.append("%s: plane_Ez y axis %d != ny+1 = %d (n_strip=%d, n_pml=%d,"
                   " n_clean=%d)"
                   % (path, E.shape[1], g["ny"] + 1, g["n_strip"], g["n_pml"],
                      g["n_clean"]))
    if E.shape[2] != g["nz"]:
        bad.append("%s: plane_Ez k axis %d != nz = %d"
                   % (path, E.shape[2], g["nz"]))
    if d["cells"].size and (d["cells"][0] != 18 or d["cells"][-1] != 423):
        bad.append("%s: station cells %d..%d != 18..423"
                   % (path, d["cells"][0], d["cells"][-1]))
    if d["x"].size != d["cells"].size:
        bad.append("%s: station_x %d != station_cells %d"
                   % (path, d["x"].size, d["cells"].size))
    k0_dump = 2.0 * math.pi * d["f"] / C0
    if not abs(k0_dump / K0 - 1.0) < 1e-9:
        bad.append("%s: plane_f %.12g Hz -> k0(dump) %.10f rad/m != the"
                   " hard-coded K0 %.10f rad/m (f0 = %.12g Hz), rel %+.3e --"
                   " beta/k0 would be mis-scaled"
                   % (path, d["f"], k0_dump, K0, F0, k0_dump / K0 - 1.0))
    return bad


def alpha_of(x, v):
    """Old box_verdict.alpha_of verbatim: -d/dx ln|V| by OLS, same window."""
    lv = np.log(np.abs(v))
    M = np.column_stack([x - x.mean(), np.ones_like(x)])
    sol, *_ = np.linalg.lstsq(M, lv, rcond=None)
    return -float(sol[0])


def beta_ph_ls(x, ph, half=6):
    """Old box_verdict.beta_phase_pair's second element verbatim."""
    return -float(np.nanmedian(P.local_slopes(x, ph, half)))


def fit_row(d, g, window):
    """beta at the centre column and over the whole strip, same window."""
    lo, hi = window
    idx = np.where((d["cells"] >= lo) & (d["cells"] <= hi))[0]
    if idx.size < 16:
        raise SystemExit("window %d..%d holds only %d stations" % (lo, hi, idx.size))
    x = d["x"][idx]
    E = d["Ez"][idx]
    v_col = -np.sum(E[:, g["iy_node"], :g["n_sub"]], axis=1) * CELL
    v_avg = -np.mean(np.sum(E[:, g["j0"]:g["j0"] + g["n_strip"], :g["n_sub"]],
                            axis=2), axis=1) * CELL
    out = {}
    for tag, v in (("col", v_col), ("avg", v_avg)):
        r = P.solve_global(x, v, float(x[0]), math.pi / CELL, grid=400)
        ph = np.unwrap(np.angle(v))
        out[tag] = dict(beta=float(r["beta"]), n=int(r["n"]),
                        ratio=float(r["beta"]) / K0,
                        rms=math.sqrt(r["resid"] / r["n"]) / abs(r["A"]) * 100.0,
                        ba=abs(r["B"]) / abs(r["A"]),
                        phase=-float(np.median(np.diff(ph) / np.diff(x))),
                        alpha=alpha_of(x, v),
                        bphls=beta_ph_ls(x, ph),
                        amp=float(abs(r["A"])))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run", action="append", default=[], metavar="TAG:N:PATH",
                    help="one dump: TAG, strip width in cells, npz path")
    ap.add_argument("--n-clean", type=int, default=N_CLEAN,
                    help="lateral clearance held fixed for every width (18)")
    ap.add_argument("--window", type=str, default="%d:%d" % WINDOW,
                    help="station-cell window lo:hi (default 257:393)")
    ap.add_argument("--out", type=str, default=None,
                    help="also write the report here (e.g. temp/box_width/verdict.txt)")
    args = ap.parse_args(argv)
    window = tuple(int(s) for s in args.window.split(":"))

    # Write to <out>.tmp and rename only on success, so a corrupt dump or a
    # crash mid-report can never destroy a previously good verdict file.
    fh = None
    tmp_out = None
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        tmp_out = args.out + ".tmp"
        fh = open(tmp_out, "w", encoding="utf-8")

    def out(s=""):
        print(s, flush=True)
        if fh is not None:
            fh.write(s + "\n")
            fh.flush()

    out("BOX3D STRIP-WIDTH SWEEP -- beta/k0 at fixed lateral clearance")
    out("cell = %.17g m, n_sub = %d, n_pml = INFERRED per dump"
        " (ny = 2*n_pml + n_strip + 2*n_clean), n_clean = %d (held fixed)"
        % (CELL, N_SUB, args.n_clean))
    out("k0 = %.10f rad/m  (f0 = %.12g Hz; beta/k0 = 1 is the TEM closed form"
        " for two ideal conductors in a uniform medium)" % (K0, F0))
    out("window = %d..%d stations; ratio column = centre column V, avg = mean of"
        " all n_strip columns" % window)
    out("")

    rc, rows = 0, []
    for spec in args.run:
        tag, n_str, path = spec.split(":", 2)
        n_strip = int(n_str)
        try:
            d = load(path)
        except (OSError, KeyError) as exc:
            out("[STOP] %s %s" % (tag, exc))
            rc = 1
            continue
        if d["Ez"].ndim != 3:
            out("[STOP] %s %s: plane_Ez is %dD, expected [station, iy, k] --"
                " no y size, so n_pml cannot be inferred and no beta is"
                " computed for this dump" % (tag, d["name"], d["Ez"].ndim))
            rc = 1
            continue
        ny_dump = int(d["Ez"].shape[1]) - 1
        n_pml = infer_n_pml(ny_dump, n_strip, args.n_clean)
        if n_pml is None:
            out("[STOP] %s %s: y axis %d -> ny = %d; ny - n_strip(%d) -"
                " 2*n_clean(%d) = %d is not 2 * a positive integer, so n_pml"
                " cannot be inferred -- geometry not confirmed, no beta"
                " computed for this dump"
                % (tag, d["name"], d["Ez"].shape[1], ny_dump, n_strip,
                   args.n_clean, ny_dump - n_strip - 2 * args.n_clean))
            rc = 1
            continue
        g = geometry(n_strip, n_clean=args.n_clean, n_pml=n_pml)
        bad = check(d, g, d["name"])
        out("[SHAPE] %-5s %-26s n_strip=%2d n_pml=%2d ny=%3d ny1=%3d nz=%2d"
            " iy_node=%3d strip j %d..%d nst=%d cells %d..%d"
            % (tag, d["name"], g["n_strip"], g["n_pml"], g["ny"],
               d["Ez"].shape[1], d["Ez"].shape[2], g["iy_node"],
               g["j_strip"][0], g["j_strip"][1], d["cells"].size,
               d["cells"][0], d["cells"][-1]))
        if bad:
            for b in bad:
                out("[STOP] %s" % b)
            out("[STOP] %s: shape gate FAILED -- no beta computed for this dump"
                % tag)
            rc = 1
            continue
        r = fit_row(d, g, window)
        c, a = r["col"], r["avg"]
        rows.append((tag, g, c, a))
        out("RESULT tag=%s n_strip=%d n_pml=%d ny=%d iy_node=%d beta_k0=%.8f"
            " ppm=%+.1f beta=%.6f rms_pct=%.4f ba=%.5f beta_phase=%.6f"
            " beta_k0_avg=%.8f ppm_avg=%+.1f rms_avg_pct=%.4f"
            % (tag, g["n_strip"], g["n_pml"], g["ny"], g["iy_node"],
               c["ratio"], (c["ratio"] - 1.0) * 1e6, c["beta"], c["rms"],
               c["ba"], c["phase"], a["ratio"], (a["ratio"] - 1.0) * 1e6,
               a["rms"]))
        out("DIAG   tag=%s iy_node=%d alpha=%.5f Np/m beta_ph_ls=%.6f"
            " alpha_avg=%.5f Np/m beta_ph_ls_avg=%.6f"
            % (tag, g["iy_node"], c["alpha"], c["bphls"], a["alpha"],
               a["bphls"]))
    out("")

    ppm_all = [(c["ratio"] - 1.0) * 1e6 for _t, _g, c, _a in rows]
    ratios_all = [c["ratio"] for _t, _g, c, _a in rows]
    widths_all = [g["n_strip"] for _t, g, _c, _a in rows]
    pmls_all = [g["n_pml"] for _t, g, _c, _a in rows]
    one_medium = (bool(ratios_all)
                  and max(ratios_all) / min(ratios_all) - 1.0 < MEDIUM_TOL)
    distinct = len(set(widths_all)) == len(widths_all)
    # TWO AXES.  A width comparison is only meaningful inside ONE medium at ONE
    # n_pml, so group by (medium, n_pml) FIRST and compare widths only inside a
    # group: a thick-PML run is a point on the PML axis and is never a width.
    groups = {}
    for (tag, g, c, _a), med in zip(rows, medium_of(ratios_all)):
        groups.setdefault((med, g["n_pml"]), []).append(
            (tag, g["n_strip"], (c["ratio"] - 1.0) * 1e6))
    spread = [(med, pml, pts) for (med, pml), pts in groups.items()
              if len(pts) >= 2
              and len(set(w for _t, w, _p in pts)) == len(pts)]
    in_spread = set((med, pml) for med, pml, _p in spread)
    if spread:
        for med, pml, pts in spread:
            ws = [w for _t, w, _p in pts]
            ppm = [p for _t, _w, p in pts]
            out("SPREAD over %d widths [medium beta/k0=%.6f n_pml=%d]: %.1f ppm"
                " (min %+.1f at %d cells, max %+.1f at %d cells); mean %+.1f"
                " ppm"
                % (len(pts), med, pml, max(ppm) - min(ppm), min(ppm),
                   ws[ppm.index(min(ppm))], max(ppm),
                   ws[ppm.index(max(ppm))], sum(ppm) / len(ppm)))
            w12 = [p for w, p in zip(ws, ppm) if w == 12]
            if w12:
                out("versus the 12-cell reference [n_pml=%d] (%+.1f ppm): %s"
                    % (pml, w12[0],
                       ", ".join("w%d %+.1f ppm" % (w, p - w12[0])
                                 for w, p in zip(ws, ppm))))
        for (med, pml), pts in groups.items():
            if (med, pml) in in_spread:
                continue
            out("   group medium beta/k0=%.6f n_pml=%d is NOT a width point"
                " (%s) -- PML-axis only, no cross-width spread claimed"
                % (med, pml, ", ".join("w%d %+.1f ppm" % (w, p)
                                       for _t, w, p in pts)))
        out("reading: a width-independent excess is solver-side (the strip edge"
            " is not where the TEM error comes from); a monotone trend with width"
            " puts it at the PEC edges.  Widths are only compared inside one"
            " (medium, n_pml) group; the thick-PML row answers the other axis.")
    elif len(rows) >= 2:
        why = []
        if not one_medium:
            why.append("beta/k0 spans %.6f..%.6f, so these runs are not one "
                       "medium" % (min(ratios_all), max(ratios_all)))
        if not distinct:
            why.append("width(s) repeated (%s)"
                       % ", ".join(str(w) for w in widths_all))
        if len(set(pmls_all)) > 1:
            why.append("n_pml differs (%s), so these runs are PML-axis points,"
                       " not widths"
                       % ", ".join(str(p) for p in pmls_all))
        out("[SPREAD] omitted: %s. A cross-width spread is only meaningful for"
            " ONE medium at ONE n_pml at DISTINCT widths; a SPREAD line here"
            " would be index-paired nonsense. Per-run numbers are in the RESULT"
            " lines." % "; ".join(why))
        for t in dict.fromkeys(r[0] for r in rows):
            grp = [(g["n_strip"], g["n_pml"], (c["ratio"] - 1.0) * 1e6)
                   for tag, g, c, _a in rows if tag == t]
            out("   tag=%s %s"
                % (t, ", ".join("w%d/pml%d %+.1f ppm" % w for w in grp)))
    elif rows:
        out("one width only: nothing to compare, no spread claimed")
    if fh is not None:
        fh.close()
        if rc == 0:
            os.replace(tmp_out, args.out)
        else:
            try:
                os.remove(tmp_out)
            except OSError:
                pass
    return rc


if __name__ == "__main__":
    sys.exit(main())
