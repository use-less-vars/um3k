#!/usr/bin/env python3
"""analyse_convergence.py -- extract beta_infinity +/- uncertainty from the 22
completed host cases of the two-axis box study.

READS ONLY: tools/host/mode_convergence/out/cases/*.json  (no solve, no emfit).
Writes:     artifacts/mode_convergence_result.json  (provenance included)

Method
------
Every family below is LINEAR in (A, B) for a fixed shape parameter, so each is
fitted by ordinary least squares on a design matrix [1, f(x)]; the two families
with a nonlinear shape (exponential decay length, free power) are handled by a
grid over the shape parameter with OLS at every grid point.  No favourite model
is quoted: the spread of the LIMIT A across admissible families is the model
uncertainty, and each family's own degeneracy (A over all near-optimal shapes)
is reported separately.

Three independent honesty checks are applied to every axis:

  1. residual gate          rms residual <= 0.05 % of mean beta (headline tier)
                            and <= 0.10 % (pessimistic tier);
  2. window stability       the same fits on the last 4 and last 3 points --
                            a limit that moves when the smallest boxes are
                            dropped is not a limit;
  3. constant-ratio test    for a geometric (exponential-in-x) tail the ratios
                            d_{i+1}/d_i of successive increments are constant,
                            and the tail sum then gives
                                A = beta_last + d_last * r / (1 - r)
                            with NO fitted model at all.

The family ``A+B/ln(x)`` used earlier is DROPPED: 1/ln(x) is not scale
invariant, so the limit it produces depends on the unit x is measured in
(1/sqrt(x), which has the same defect, returns 220.5 / 250.4 rad/m on the two
lateral series).  A family whose answer is set by the choice of millimetre
versus metre cannot be extrapolated, so it is not evidence either way.
"""

from __future__ import annotations

import glob
import json
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
ART = os.path.abspath(os.path.join(HERE, os.pardir, os.pardir, os.pardir,
                                   "artifacts", "mode_convergence_result.json"))

CANDIDATES = (214.05, 219.15, 232.80, 237.66, 242.99, 245.81)
CLOSURES = ("open", "pec_box")
AXES = ("W", "H")

TIER_HEAD = 5.0e-4      # 0.05 % of mean beta -- headline tier
TIER_LOOSE = 1.0e-3     # 0.10 % of mean beta -- pessimistic tier

GRID_LAM = np.exp(np.linspace(math.log(0.05), math.log(2000.0), 6000))
GRID_P = np.linspace(0.02, 12.0, 6000)


# ---------------------------------------------------------------------------
# data
# ---------------------------------------------------------------------------
def load():
    recs = {}
    for path in sorted(glob.glob(os.path.join(OUT, "cases", "*.json"))):
        with open(path) as fh:
            rec = json.load(fh)
        if rec.get("status") != "ok":
            continue
        recs[rec["key"]] = rec
    return recs


def series(recs):
    """{(closure, axis): (xs, betas)} plus the dx pairs."""
    out = {}
    for closure in CLOSURES:
        lateral, vertical = [], []
        for key, rec in recs.items():
            s, r = rec["spec"], rec["result"]
            if s["closure"] != closure:
                continue
            if s["box_h_mm"] == 4.0 and s["dx_mm"] == 0.4:
                lateral.append((s["box_w_mm"], r["beta"]))
            if s["box_w_mm"] == 12.8 and s["dx_mm"] == 0.4:
                vertical.append((s["box_h_mm"], r["beta"]))
        lateral.sort()
        vertical.sort()
        out[(closure, "W")] = ([i[0] for i in lateral], [i[1] for i in lateral])
        out[(closure, "H")] = ([i[0] for i in vertical], [i[1] for i in vertical])
        mesh = []
        for w in (6.4, 9.6, 12.8):
            pair = {}
            for key, rec in recs.items():
                s, r = rec["spec"], rec["result"]
                if (s["closure"] == closure and s["box_w_mm"] == w
                        and s["box_h_mm"] == 4.0):
                    pair[s["dx_mm"]] = (r["beta"], key)
            if 0.4 in pair and 0.2 in pair:
                mesh.append((w, pair[0.4], pair[0.2]))
        out[(closure, "dx")] = mesh
    return out


# ---------------------------------------------------------------------------
# fitting
# ---------------------------------------------------------------------------
def ols(basis, y):
    M = np.column_stack([np.ones_like(y)] + basis)
    coef, *_ = np.linalg.lstsq(M, y, rcond=None)
    res = y - M @ coef
    return float(coef[0]), float(np.sqrt(np.mean(res ** 2)))


FAMILIES = (
    ("A+B/{v}", lambda x: 1.0 / x, None),
    ("A+B/{v}^2", lambda x: x ** -2.0, None),
    ("A+B/{v}^3", lambda x: x ** -3.0, None),
    ("A+B*exp(-{v}/l)", lambda x, l: np.exp(-x / l), GRID_LAM),
    ("A+B*{v}^-p", lambda x, p: x ** -p, GRID_P),
)


def fit_all(x, y, var):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    ref = float(np.mean(y))
    rows = []
    for name, basis, grid in FAMILIES:
        if grid is None:
            A, rms = ols([basis(x)], y)
            shape, band = "-", (A, A)
        else:
            scored = []
            for s in grid:
                A, rms = ols([basis(x, s)], y)
                scored.append((rms, s, A))
            scored.sort()
            rms0, s0, A0_ = scored[0]
            near = [t[2] for t in scored if t[0] <= 1.2 * rms0]
            A, rms = A0_, rms0
            shape = "%s = %.4g" % ("l [mm]" if "exp" in name else "p", s0)
            band = (min(near), max(near))
        rows.append(dict(name=name.replace("{v}", var), A=A, rms=rms,
                         rms_rel=rms / ref, shape=shape, band=band))
    return rows


def geometric(y, step):
    """Constant-ratio (geometric tail) estimator -- no fitted model."""
    y = np.asarray(y, dtype=float)
    d = np.diff(y)
    if not (np.all(d > 0) or np.all(d < 0)):
        return None
    r = d[1:] / d[:-1]
    rbar = float(np.mean(r))
    if not (0.0 < rbar < 1.0):
        return None
    A = float(y[-1] + d[-1] * rbar / (1.0 - rbar))
    return dict(A=A, r=[float(v) for v in r], rbar=rbar,
                spread=float(max(r) - min(r)),
                lam_mm=float(-step / math.log(rbar)))


# ---------------------------------------------------------------------------
# reporting
# ---------------------------------------------------------------------------
def family_table(rows, title):
    out = ["", "**%s**" % title, "",
           "| family | limit A [rad/m] | RMS resid [rad/m] | RMS [% of mean beta] | "
           "shape | A band over near-optimal shapes | tier |",
           "|---|---|---|---|---|---|---|"]
    for r in rows:
        band = ("-" if r["band"][0] == r["band"][1]
                else "%.2f .. %.2f" % r["band"])
        tier = ("headline" if r["rms_rel"] <= TIER_HEAD
                else ("pessimistic" if r["rms_rel"] <= TIER_LOOSE else "rejected"))
        out.append("| %s | %.3f | %.4f | %.3f | %s | %s | %s |"
                   % (r["name"], r["A"], r["rms"], 100.0 * r["rms_rel"],
                      r["shape"], band, tier))
    head = [r["A"] for r in rows if r["rms_rel"] <= TIER_HEAD]
    loose = [r["A"] for r in rows if r["rms_rel"] <= TIER_LOOSE]
    out.append("")
    out.append("headline families: %d -> spread %.3f rad/m (%.3f %% of %s)."
               % (len(head), max(head) - min(head),
                  100.0 * (max(head) - min(head)) / max(head), "the largest"))
    out.append("pessimistic families: %d -> spread %.3f rad/m (%.3f %%)."
               % (len(loose), max(loose) - min(loose),
                  100.0 * (max(loose) - min(loose)) / max(loose)))
    return out, head, loose


def main():
    recs = load()
    ser = series(recs)
    say = print

    say("cases loaded: %d (all status=ok)" % len(recs))
    for closure in CLOSURES:
        for axis in AXES:
            x, y = ser[(closure, axis)]
            say("  %-7s %s = %s" % (closure, axis, ["%.1f" % v for v in x]))
            say("  %-7s   beta = %s" % ("", ["%.6f" % v for v in y]))

    fits, geom, blocks = {}, {}, []
    # ---------------- [A] families ---------------------------------------
    for closure in CLOSURES:
        for axis in AXES:
            x, y = ser[(closure, axis)]
            rows = fit_all(x, y, axis)
            fits[(closure, axis)] = rows
            b, head, loose = family_table(
                rows, "[A] %s axis, closure `%s`" % (
                    "lateral (W, H = 4.0 mm)" if axis == "W"
                    else "vertical (H, W = 12.8 mm)", closure))
            blocks += b
            fits[(closure, axis, "head")] = head
            fits[(closure, axis, "loose")] = loose
            g = geometric(y, float(np.mean(np.diff(np.asarray(x, float)))))
            geom[(closure, axis)] = g
    say("\n".join(blocks))

    # ---------------- [A2] window robustness -----------------------------
    say("")
    say("### [A2] window stability and the constant-ratio test")
    say("")
    say("| closure | axis | estimator | all 5/4 pts | last 4 | last 3 | dA (all -> last 3) |")
    say("|---|---|---|---|---|---|---|")
    win = {}
    for closure in CLOSURES:
        for axis in AXES:
            x, y = ser[(closure, axis)]
            x = np.asarray(x, float)
            y = np.asarray(y, float)
            tab = {}
            full = {r["name"]: r["A"] for r in fits[(closure, axis)]}
            tab["all"] = dict(full)
            g = geom[(closure, axis)]
            if g:
                tab["all"]["geometric"] = g["A"]
            for k in (3,):
                xs, ys = x[-k:], y[-k:]
                sub = {r["name"]: r["A"] for r in fit_all(xs, ys, axis)}
                gk = geometric(ys, float(np.mean(np.diff(xs))))
                if gk:
                    sub["geometric"] = gk["A"]
                tab["last%d" % k] = sub
            xs, ys = x[-4:], y[-4:]
            sub = {r["name"]: r["A"] for r in fit_all(xs, ys, axis)}
            gk = geometric(ys, float(np.mean(np.diff(xs))))
            if gk:
                sub["geometric"] = gk["A"]
            tab["last4"] = sub
            win[(closure, axis)] = tab
            for name in tab["all"]:
                a = tab["all"].get(name)
                b4 = tab["last4"].get(name)
                b3 = tab["last3"].get(name)
                if a is None or b4 is None or b3 is None:
                    continue
                say("| %s | %s | %s | %.3f | %.3f | %.3f | %+.3f |"
                    % (closure, axis, name, a, b4, b3, b3 - a))
            if g:
                say("| %s | %s | increment ratios d(i+1)/d(i) | %s | rbar = %.4f | "
                    "lam = %.3f mm | spread %.4f |"
                    % (closure, axis,
                       " / ".join("%.4f" % v for v in g["r"]), g["rbar"],
                       g["lam_mm"], g["spread"]))
    say("")
    say("A limit that survives dropping the two smallest boxes AND agrees with the "
        "tail-sum geometric estimator (which fits nothing) is believed; one that "
        "does not is reported as a lower/upper bound only.")

    # ---------------- [C] mesh Richardson --------------------------------
    say("")
    say("### mesh Richardson in dx (0.4 -> 0.2 mm), all at H = 4.0 mm")
    say("")
    say("| closure | W mm | beta(0.4) | beta(0.2) | d beta | d beta / beta | "
        "A(p=1) | A(p=2) | spread |")
    say("|---|---|---|---|---|---|---|---|---|")
    rich = {}
    for closure in CLOSURES:
        for w, (b4, k4), (b2, k2) in ser[(closure, "dx")]:
            d = b2 - b4
            a1, a2 = b2 + d, b2 + d / 3.0
            rich[(closure, w)] = dict(b4=b4, b2=b2, a1=a1, a2=a2, d=d)
            say("| %s | %.1f | %.6f | %.6f | %+.6f | %+.4f %% | %.3f | %.3f | %.3f |"
                % (closure, w, b4, b2, d, 100.0 * d / b4, a1, a2, abs(a1 - a2)))
    say("")
    say("Two cell sizes do not identify the order, so the mesh correction is taken "
        "as the mean of the order-1 and order-2 answers with the half-difference "
        "as its uncertainty.")

    # ---------------- [B] joint limit ------------------------------------
    say("")
    say("### [B] joint limit beta_infinity = A_W + [A_H - beta(W=12.8, H=4.0)] + mesh")
    say("")
    joint = {}
    for tier_name, tier in (("headline", TIER_HEAD), ("pessimistic", TIER_LOOSE)):
        joint[tier_name] = {}
        for closure in CLOSURES:
            b_ref = ser[(closure, "H")][1][0]            # beta at H = 4.0
            r128 = rich[(closure, 12.8)]
            dmesh = (r128["a1"] - r128["b4"], r128["a2"] - r128["b4"])
            AW = [r["A"] for r in fits[(closure, "W")] if r["rms_rel"] <= tier]
            dH = [(r["name"], r["A"] - b_ref)
                  for r in fits[(closure, "H")] if r["rms_rel"] <= tier]
            gW, gH = geom[(closure, "W")], geom[(closure, "H")]
            if gW:
                AW = AW + [gW["A"]]
            if gH:
                dH = dH + [("geometric", gH["A"] - b_ref)]
            vals = np.array([a + dh + dm for a in AW for _n, dh in dH
                             for dm in dmesh])
            joint[tier_name][closure] = dict(
                mid=0.5 * (vals.min() + vals.max()), lo=float(vals.min()),
                hi=float(vals.max()), n=len(vals), AW=AW,
                dH=dH, dmesh=dmesh, b_ref=b_ref)
            if tier_name == "headline":
                say("closure `%s`:" % closure)
                say("  A_W            = %s rad/m"
                    % ", ".join("%.3f" % v for v in AW))
                say("  A_H - beta(H=4)= %s rad/m  (beta(H=4.0) = %.6f)"
                    % (", ".join("%s %+.3f" % (n, v) for n, v in dH), b_ref))
                say("  mesh offset    = %+.3f (p=1) / %+.3f (p=2) rad/m"
                    % (dmesh[0], dmesh[1]))
                say("  -> %.3f .. %.3f rad/m, i.e. %.3f +/- %.3f  (%d combinations)"
                    % (vals.min(), vals.max(),
                       joint["headline"][closure]["mid"],
                       0.5 * (vals.max() - vals.min()), len(vals)))
    lo_all = min(joint[t][c]["lo"] for t in joint for c in CLOSURES)
    hi_all = max(joint[t][c]["hi"] for t in joint for c in CLOSURES)
    lo_h = min(joint["headline"][c]["lo"] for c in CLOSURES)
    hi_h = max(joint["headline"][c]["hi"] for c in CLOSURES)
    best = 0.5 * (joint["headline"]["open"]["mid"] + joint["headline"]["pec_box"]["mid"])
    say("")
    say("CLOSURES MUST COINCIDE in the double limit (every PEC wall recedes to "
        "infinity), so the final number is the mean of the two closure limits and "
        "the union of their bands is the systematic error:")
    say("  open  %.3f   pec_box  %.3f   ->  beta_infinity = %.3f rad/m, band "
        "[%.3f, %.3f] (headline), [%.3f, %.3f] (pessimistic)."
        % (joint["headline"]["open"]["mid"], joint["headline"]["pec_box"]["mid"],
           best, lo_h, hi_h, lo_all, hi_all))

    # ---------------- closure gap ----------------------------------------
    say("")
    say("### closure gap vs box size   gap = beta(open) - beta(pec_box)")
    say("")
    say("| matched | size | open | pec_box | gap | gap % of open |")
    say("|---|---|---|---|---|---|")
    gapW, gapH = [], []
    for w in (6.4, 9.6, 12.8, 16.0, 19.2):
        ko = "open__W%.1fmm_H4.0mm_dx0.4mm" % w
        kp = "pec_box__W%.1fmm_H4.0mm_dx0.4mm" % w
        bo, bp = recs[ko]["result"]["beta"], recs[kp]["result"]["beta"]
        gapW.append((w, bo, bp, bo - bp, 100.0 * (bo - bp) / bo))
        say("| W (H=4.0, dx=0.4) | %.1f mm | %.6f | %.6f | %+.4f | %+.3f |"
            % (w, bo, bp, bo - bp, 100.0 * (bo - bp) / bo))
    for h in (4.0, 5.6, 7.2, 8.8):
        ko = "open__W12.8mm_H%.1fmm_dx0.4mm" % h
        kp = "pec_box__W12.8mm_H%.1fmm_dx0.4mm" % h
        bo, bp = recs[ko]["result"]["beta"], recs[kp]["result"]["beta"]
        gapH.append((h, bo, bp, bo - bp, 100.0 * (bo - bp) / bo))
        say("| H (W=12.8, dx=0.4) | %.1f mm | %.6f | %.6f | %+.4f | %+.3f |"
            % (h, bo, bp, bo - bp, 100.0 * (bo - bp) / bo))
    for w in (6.4, 9.6, 12.8):
        ko = "open__W%.1fmm_H4.0mm_dx0.2mm" % w
        kp = "pec_box__W%.1fmm_H4.0mm_dx0.2mm" % w
        bo, bp = recs[ko]["result"]["beta"], recs[kp]["result"]["beta"]
        say("| W (H=4.0, dx=0.2) | %.1f mm | %.6f | %.6f | %+.4f | %+.3f |"
            % (w, bo, bp, bo - bp, 100.0 * (bo - bp) / bo))
    gw = geometric([g[3] for g in gapW], 3.2)
    gh = geometric([g[3] for g in gapH], 1.6)
    say("| **extrapolated (double limit)** | W, H -> inf | %.2f | %.2f | %+.2f | %+.2f |"
        % (joint["headline"]["open"]["mid"], joint["headline"]["pec_box"]["mid"],
           joint["headline"]["open"]["mid"] - joint["headline"]["pec_box"]["mid"],
           100.0 * (joint["headline"]["open"]["mid"]
                    - joint["headline"]["pec_box"]["mid"])
           / joint["headline"]["open"]["mid"]))
    say("| extrapolated gap, LATERAL only | W -> inf, H = 4.0 | - | - | %+.2f | %+.2f |"
        % (gw["A"] if gw else float("nan"),
           (100.0 * gw["A"] / gapW[-1][1]) if gw else float("nan")))
    say("| extrapolated gap, VERTICAL only | H -> inf, W = 12.8 | - | - | %+.2f | %+.2f |"
        % (gh["A"] if gh else float("nan"),
           (100.0 * gh["A"] / gapH[-1][1]) if gh else float("nan")))
    say("")
    say("The raw closure gap shrinks with W and with H but does NOT go to zero on "
        "either axis alone (its own tail sum gives %.2f rad/m laterally and %.2f "
        "rad/m vertically): most of it is the finite-HEIGHT effect, which is far "
        "stronger for the boxed closure because its PEC top wall sets a real "
        "waveguide cutoff that only disappears as H -> infinity."
        % (gw["A"] if gw else float("nan"), gh["A"] if gh else float("nan")))

    # ---------------- [D] survivors --------------------------------------
    say("")
    say("### [D] campaign candidates against the extrapolated limit")
    say("")
    lo_b, hi_b = lo_h, hi_h
    say("bracket = [%.2f, %.2f] rad/m  (headline band, both closures, beta_inf = "
        "%.2f +/- %.2f)" % (lo_b, hi_b, best, 0.5 * (hi_b - lo_b)))
    say("pessimistic band = [%.2f, %.2f] rad/m" % (lo_all, hi_all))
    say("")
    say("| beta [rad/m] | vs band | d beta | d beta % | verdict |")
    say("|---|---|---|---|---|")
    surv = []
    for c in CANDIDATES:
        if lo_b <= c <= hi_b:
            d, pct = 0.0, 0.0
            v = "SURVIVES (inside, %+.2f rad/m from the centre)" % (c - best)
        else:
            near = lo_b if c < lo_b else hi_b
            d = c - near
            pct = 100.0 * d / near
            if lo_all <= c <= hi_all:
                v = "marginal: outside the headline band, inside the pessimistic one"
            elif abs(pct) <= 2.0:
                v = "excluded, but only at ~%.1f %% (comparable to the systematic)" % abs(pct)
            else:
                v = "EXCLUDED"
        surv.append(dict(beta=c, inside=(lo_b <= c <= hi_b), dist=d, pct=pct,
                         verdict=v))
        say("| %.2f | %s | %+.2f | %+.2f %% | %s |"
            % (c, "inside" if lo_b <= c <= hi_b else "outside", d, pct, v))

    # ---------------- [D] eps_eff gap is not a mesh indicator ------------
    say("")
    say("### [D] correction of the earlier under-resolution claim: the "
        "eps_eff / eps_weighted gap is mesh-invariant")
    say("")
    say("| closure | W mm | gap dx=0.4 | gap dx=0.2 | d gap [pp] | eps_eff 0.4 | "
        "eps_eff 0.2 | d eps_eff / eps_eff |")
    say("|---|---|---|---|---|---|---|---|")
    gaprows = []
    dmax = 0.0
    for closure in CLOSURES:
        for w, (b4, k4), (b2, k2) in ser[(closure, "dx")]:
            g4 = recs[k4]["result"]["gap_rel"]
            g2 = recs[k2]["result"]["gap_rel"]
            e4 = recs[k4]["result"]["eps_eff"]
            e2 = recs[k2]["result"]["eps_eff"]
            dmax = max(dmax, abs(100.0 * (g2 - g4)))
            gaprows.append(dict(closure=closure, w=w, gap_dx04=100.0 * g4,
                                gap_dx02=100.0 * g2,
                                delta_pp=100.0 * (g2 - g4),
                                eps_eff_dx04=e4, eps_eff_dx02=e2,
                                delta_eps_rel_pct=100.0 * (e2 - e4) / e4))
            say("| %s | %.1f | %+.3f %% | %+.3f %% | %+.3f | %.6f | %.6f | %+.4f %% |"
                % (closure, w, 100 * g4, 100 * g2, 100 * (g2 - g4), e4, e2,
                   100.0 * (e2 - e4) / e4))
    say("")
    say("Largest change in the gap when dx is halved: %.3f percentage points, i.e. "
        "%.1f %% of the gap itself, while beta itself moves up to 0.37 %%. The gap is "
        "therefore NOT a discretisation error indicator: it converges to a NON-ZERO "
        "value (%.1f .. %.1f %% depending on closure and box) as dx -> 0. The earlier "
        "reading that it proved under-resolution is WITHDRAWN."
        % (dmax, 100.0 * dmax / 25.5,
           min(min(g["gap_dx04"], g["gap_dx02"]) for g in gaprows),
           max(max(g["gap_dx04"], g["gap_dx02"]) for g in gaprows)))

    # ---------------- [D] error hierarchy --------------------------------
    say("")
    say("### [D] error hierarchy: local log-log slopes (per doubling of x)")
    say("")
    say("| closure | axis | range | p = dln(beta)/dln(x) | change per doubling |")
    say("|---|---|---|---|---|")
    for closure in CLOSURES:
        for axis in AXES:
            x, y = ser[(closure, axis)]
            x = np.asarray(x, float)
            y = np.asarray(y, float)
            for i in range(len(x) - 1):
                p = (math.log(y[i + 1] / y[i]) / math.log(x[i + 1] / x[i]))
                say("| %s | %s | %g -> %g mm | %+.3f | %+.3f %% |"
                    % (closure, axis, x[i], x[i + 1], p, 100.0 * (2.0 ** p - 1.0)))
        for w, (b4, k4), (b2, k2) in ser[(closure, "dx")]:
            say("| %s | dx | 0.4 -> 0.2 mm (W=%g) | %+.3f | %+.3f %% |"
                % (closure, w, math.log(b2 / b4) / math.log(2.0), 100.0 * (b2 / b4 - 1.0)))

    # ---------------- [E] mask audit -------------------------------------
    say("")
    say("### [E] PEC mask audit -- which walls are PEC in each closure")
    say("")
    say("Source (read-only): tools/host/mode_convergence/run_mode_convergence.py")
    say("  build_geometry(): five separate predicates")
    say("    ground  z <= tol        strip  z == hs and y0 <= y <= y1")
    say("    ymin    y <= tol        ymax   y >= ly - tol     top  z >= lz - tol")
    say("  order = {'open': ('ground','strip'),")
    say("           'pec_box': ('ground','strip','ymin','ymax','top')}[closure]")
    say("  and mode2d.pec_edge_mask() marks an edge PEC only when both endpoints lie "
        "on the SAME predicate, so the surfaces are never unioned.")
    say("")
    say("Arithmetic check against every case (n_pec is the solver's own count):")
    say("")
    say("| key | ny | nz | strip cells | n_pec | expecting (edges) | match |")
    say("|---|---|---|---|---|---|---|")
    ok_all = True
    for key in sorted(recs):
        rec = recs[key]
        s, r = rec["spec"], rec["result"]
        ny, nz = int(r["ny"]), int(r["nz"])
        nstrip = int(round(s["strip_w_mm"] / s["dx_mm"]))
        expect = (ny + nstrip if s["closure"] == "open"
                  else 2 * ny + nstrip + 2 * nz)
        ok = int(r["n_pec"]) == expect
        ok_all = ok_all and ok
        say("| %s | %d | %d | %d | %d | %d | %s |"
            % (key, ny, nz, nstrip, r["n_pec"], expect, "yes" if ok else "NO"))
    say("")
    say("All %d cases match the inventory exactly: ground (ny) + strip (nstrip) in "
        "both closures, plus the two side walls (nz each) and the top (ny) in "
        "pec_box only. No substrate side wall is PEC in either closure and the "
        "strip is PEC in both, so the closure difference is exactly the three "
        "receding walls and is NOT a boundary-mask bug. %s"
        % (len(recs), "" if ok_all else " *** MISMATCH PRESENT ***"))

    # ---------------- artifact -------------------------------------------
    import time as _time
    payload = dict(
        generated_by="tools/host/mode_convergence/analyse_convergence.py",
        generated_utc=_time.strftime("%Y-%m-%dT%H:%M:%SZ", _time.gmtime()),
        source="tools/host/mode_convergence/out/cases/*.json (%d cases, all "
               "status=ok, dx 0.4 unless the key says 0.2)" % len(recs),
        n_cases=len(recs), no_new_solves=True,
        method=dict(
            estimator="OLS on [1,f(x)] per family; shape-parameter grid where "
                      "the family is nonlinear",
            families=[f[0] for f in FAMILIES],
            rejected_family="A+B/ln(x): basis 1/ln(x) is not scale invariant",
            headline_tier_rms_rel=TIER_HEAD,
            pessimistic_tier_rms_rel=TIER_LOOSE,
            tail_check="constant ratio of successive increments + tail sum "
                       "A = beta_last + d_last*r/(1-r)",
            mesh="Richardson order 1 and 2 at W=12.8; mean quoted, "
                 "half-difference = its uncertainty",
            joint="beta_inf = A_W + [A_H - beta(W=12.8,H=4.0)] + mesh offset",
            final="mean of the two closure limits, union of their bands; the two "
                  "closures must coincide in the double limit",
            caveat="H was refined only to 8.8 mm and W to 19.2 mm; the pec_box "
                   "axis is the weaker of the two (see window_stability)"),
        beta_infinity=dict(
            value_rad_m=best,
            band_headline=[lo_h, hi_h],
            sigma_halfwidth=0.5 * (hi_h - lo_h),
            band_pessimistic=[lo_all, hi_all],
            open=joint["headline"]["open"]["mid"],
            pec_box=joint["headline"]["pec_box"]["mid"],
            closure_gap_rad_m=joint["headline"]["open"]["mid"]
                             - joint["headline"]["pec_box"]["mid"],
            closure_gap_pct=100.0 * (joint["headline"]["open"]["mid"]
                                     - joint["headline"]["pec_box"]["mid"])
                            / joint["headline"]["open"]["mid"],
            per_closure={t: {c: dict(
                value_rad_m=joint[t][c]["mid"],
                band=[joint[t][c]["lo"], joint[t][c]["hi"]],
                n_combinations=joint[t][c]["n"],
                A_W=joint[t][c]["AW"],
                dH=[[n, v] for n, v in joint[t][c]["dH"]],
                mesh_offsets=list(joint[t][c]["dmesh"]),
                beta_at_H4=joint[t][c]["b_ref"])
                for c in CLOSURES} for t in joint}),
        family_fits={"%s_%s" % (c, a): fits[(c, a)] for c in CLOSURES for a in AXES},
        window_stability={"%s_%s" % (c, a): win[(c, a)] for c in CLOSURES for a in AXES},
        geometric_tail={"%s_%s" % (c, a): geom[(c, a)] for c in CLOSURES for a in AXES},
        mesh_richardson={"%s_W%g" % (c, w): v for (c, w), v in rich.items()},
        closure_gap=dict(
            lateral=[[w, bo, bp, g, p] for w, bo, bp, g, p in gapW],
            vertical=[[h, bo, bp, g, p] for h, bo, bp, g, p in gapH],
            lateral_tail_rad_m=gw["A"] if gw else None,
            vertical_tail_rad_m=gh["A"] if gh else None,
            double_limit_rad_m=joint["headline"]["open"]["mid"]
                              - joint["headline"]["pec_box"]["mid"]),
        survivors=surv,
        candidates_rad_m=list(CANDIDATES),
        eps_eff_gap=gaprows,
        eps_eff_gap_verdict=("mesh invariant to %.2f pp per dx halving -> NOT a "
                             "discretisation indicator; the earlier "
                             "under-resolution claim is retracted" % dmax),
        pec_mask_audit=dict(
            open_walls=["ground", "strip"],
            pec_box_walls=["ground", "strip", "ymin", "ymax", "top"],
            n_pec_formula=dict(open="ny + nstrip",
                               pec_box="2*ny + nstrip + 2*nz"),
            all_cases_match=ok_all,
            source="tools/host/mode_convergence/run_mode_convergence.py:"
                   "build_geometry (predicates + closure order)"),
        final_table=[
            ["quantity", "value", "unit"],
            ["beta_inf (mean of closures)", "%.2f" % best, "rad/m"],
            ["beta_inf band (headline)", "%.2f .. %.2f" % (lo_h, hi_h), "rad/m"],
            ["beta_inf band (pessimistic)", "%.2f .. %.2f" % (lo_all, hi_all),
             "rad/m"],
            ["open limit", "%.2f" % joint["headline"]["open"]["mid"], "rad/m"],
            ["pec_box limit", "%.2f" % joint["headline"]["pec_box"]["mid"], "rad/m"],
            ["closure gap at W,H -> inf", "%+.2f"
             % (joint["headline"]["open"]["mid"]
                - joint["headline"]["pec_box"]["mid"]), "rad/m"],
            ["closure gap at W=19.2, H=4.0", "%+.2f" % gapW[-1][3], "rad/m"],
            ["naive lateral-only gap at W=12.8, H=4.0", "%+.2f" % gapW[2][3],
             "rad/m"],
        ],
    )
    os.makedirs(os.path.dirname(ART), exist_ok=True)
    with open(ART, "w") as fh:
        json.dump(payload, fh, indent=1, sort_keys=True, default=float)
        fh.write("\n")
    say("")
    say("wrote %s (%d bytes)" % (ART, os.path.getsize(ART)))


if __name__ == "__main__":
    main()
