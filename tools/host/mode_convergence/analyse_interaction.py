#!/usr/bin/env python3
"""Mixed-difference (interaction-term) analysis of the mode-convergence grid.

The campaign solves a 2-D box mode for a microstrip and records ``beta``
(rad/m) as the computational box ``W x H`` (mm) and the cell size ``dx`` (mm)
change, for two boundary closures (``open``, ``pec_box``).  ``beta`` is only
*asymptotically* separable in ``W`` and ``H``: the finite-box deficit does not
decompose into a W-part plus an H-part, and the residual non-separability is
exactly the mixed difference

    M(W1, W2; H1, H2) = b(W2,H2) - b(W1,H2) - b(W2,H1) + b(W1,H1)

(an "interaction" or corner term; it is the 2-D analogue of a double
difference).  ``M`` is zero iff the box deficit is additive in W and H.

This script reads the recorded case files only -- it never re-solves anything --
builds the ``dx = 0.4 mm`` grid, and reports:

  * ``M`` for the five consecutive W intervals of the six-point W-series,
    for both closures, at ``H1 = 4.0`` / ``H2 = 8.8`` mm;
  * the cumulative ``M`` from the smallest-box anchor ``W = 6.4`` mm;
  * a telescoping check (increments must sum to the cumulative);
  * the two sub-rectangles [6.4,12.8] and [12.8,19.2] that were computed
    before the H = 8.8 mm line existed, so their values must be unchanged;
  * a cross-check of every ``beta`` against ``out/table.csv``.

Two classes of check are kept apart on purpose.  *Integrity* failures (grid
values disagreeing with the quoted table, JSON/CSV disagreement, duplicate or
missing records) mean the inputs are not what they are claimed to be.  Anchor
*disagreements* mean the recorded numbers are fine but a figure quoted in the
brief does not reproduce; those are reported with the exact measured value and
never silently adjusted to match.  The exit status reflects integrity only.

Inputs (read-only):
    out/cases/*.json        one JSON per case, ``spec`` + ``result`` blocks
    out/table.csv           flat copy of the same numbers

Output:
    artifacts/interaction_term.json   (path overridable with ``--out``)

Usage:
    python3 analyse_interaction.py                  # write the JSON dump
    python3 analyse_interaction.py --no-write       # report only
    python3 analyse_interaction.py --out /tmp/x.json
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASES_DIR = HERE / "out" / "cases"
TABLE_CSV = HERE / "out" / "table.csv"
DEFAULT_OUT = HERE.parents[2] / "artifacts" / "interaction_term.json"

DX_MM = 0.4
H1_MM = 4.0
H2_MM = 8.8
W_NODES_MM = (6.4, 9.6, 12.8, 16.0, 19.2, 25.6)
CLOSURES = ("open", "pec_box")

# Quoted figures are given to 14 decimals; agreement to 1e-12 is "reproduced".
# A larger delta is a disagreement to be reported, not to be tuned away.
ANCHOR_TOL = 1e-12

# Figures quoted before this run; they must reproduce digit for digit.
EXPECTED_SUB_RECT = {
    ("open", 6.4, 12.8): -1.35315083286174,
    ("open", 12.8, 19.2): -1.17901823533025,
    ("pec_box", 6.4, 12.8): +1.77943132945893,
    ("pec_box", 12.8, 19.2): -1.36058260142093,
}
EXPECTED_CUMULATIVE = {
    "open": -2.87938174272283,
    "pec_box": -0.48864534210471,
}
# The dx = 0.4 mm grid as quoted in the brief; checked against the case files so
# that a stale or mis-keyed record cannot pass unnoticed.
EXPECTED_GRID = {
    ("open", 4.0): (253.21113527759368, 244.25638794400174, 241.27627003518214,
                    240.43011698777843, 240.20354139135597, 240.1296166244954),
    ("open", 8.8): (253.1992024821885, 243.7698952586891, 239.91118640691542,
                    238.3322429206857, 237.659439527759, 237.23830208599009),
    ("pec_box", 4.0): (218.10538941902993, 224.2375487000533, 227.92185706606355,
                       230.16981709079346, 231.49685945581805, 232.69746116309793),
    ("pec_box", 8.8): (222.28581295463565, 230.43712441420183, 233.8817119311282,
                       235.38781692972415, 236.09613174346177, 236.62896029100094),
}


# --------------------------------------------------------------------------- #
# TASK 2 / 2b / 4 / 5: tail models, mesh refit, route D, uncertainty ledger
# --------------------------------------------------------------------------- #
MESH_FIT_NODES_MM = (6.4, 9.6, 12.8)
MESH_FIT_H_MM = 4.0
MESH_FIT_DX_MM = (0.4, 0.2)
MESH_FIT_TOL = 1e-9
# (a, b) of the fitted mesh term 100 * (b(dx/2) - b(dx)) / b(dx) = a + b / W at
# H = 4.0 mm, quoted before this run; the refit in TASK 4 must reproduce them.
EXPECTED_MESH_FIT = {
    "open": (-0.17721907660992386, -1.253382764149339),
    "pec_box": (-0.32352744999519584, 1.8808160245333772),
}
REF_W_MM = 25.6
H_SERIES_CLOSURE = "pec_box"
H_SERIES_W_MM = 12.8
H_SERIES_NODES_MM = (4.0, 5.6, 7.2, 8.8, 12.8, 16.0)
H_SERIES_REF_H_MM = 8.8
H_SERIES_EXPECTED = (
    227.92185706606355, 232.13294102344543, 233.43297056253138,
    233.8817119311282, 234.11383692435697, 234.1313252915837,
)
# The three mutually admissible tail models.  ``aitken_last3`` is carried
# alongside as a reference but never admitted into a central value: it uses two
# increments only and is the least stable of the set.
PRIMARY_MODELS = ("geom_per_3.2mm", "exp_fit_all", "exp_fit_last2",
                  "aitken_last3")
AITKEN_MODEL = "aitken_last3"

# The three routes of the earlier analysis, and the same routes as printed in
# that report (route b changed in the meantime).
ROUTES_V2 = {
    ("open", "a"): 236.50194691212587,
    ("open", "b"): 236.44395869653204,
    ("open", "c"): 236.51206334151507,
    ("pec_box", "a"): 236.7858674309346,
    ("pec_box", "b"): 236.3547968489839,
    ("pec_box", "c"): 236.21354015682604,
}
MEDIAN_V2 = 236.47295280432894
ROUTES_QUOTED = {
    ("open", "a"): 236.50194691212587,
    ("open", "b"): 236.312383014893,
    ("open", "c"): 236.51206334151507,
    ("pec_box", "a"): 236.7858674309346,
    ("pec_box", "b"): 236.2246570939447,
    ("pec_box", "c"): 236.21354015682604,
}
MEDIAN_QUOTED = 236.40716496350944
# Observed convergence order of the two closures.  Carried as a constant: there
# is no third spacing at the reference box, so the script cannot recompute it.
ORDER_P = {"open": (0.6981, 1.0219), "pec_box": (0.9169, 1.2518)}
# Mesh-order bracket quoted in the earlier report, for comparison only.
QUOTED_MESH_BRACKET = {"open": 0.117062, "pec_box": 0.104919}


def _increments(values):
    return [values[i + 1] - values[i] for i in range(len(values) - 1)]


def _midpoints(nodes):
    return [0.5 * (nodes[i] + nodes[i + 1]) for i in range(len(nodes) - 1)]


def _same_sign(values):
    """True iff every entry is non-zero and they all share one sign."""
    return min(values) > 0.0 or max(values) < 0.0


def _fmt(value, spec="+.14f"):
    return "refused" if value is None else format(value, spec)


def _spread(values):
    lo, hi = min(values), max(values)
    return {"n": len(values), "min": lo, "max": hi,
            "mean": sum(values) / len(values),
            "spread": hi - lo, "half_width": 0.5 * (hi - lo)}


def lin_fit_inverse_x(nodes, values):
    """Closed-form least squares for y = a + b / x; returns (a, b, rms)."""
    xs = [1.0 / node for node in nodes]
    n = len(xs)
    sx, sy = sum(xs), sum(values)
    sxx = sum(x * x for x in xs)
    sxy = sum(x * y for x, y in zip(xs, values))
    den = n * sxx - sx * sx
    b = (n * sxy - sx * sy) / den
    a = (sy - b * sx) / n
    rms = math.sqrt(sum((y - a - b * x) ** 2
                        for x, y in zip(xs, values)) / n)
    return a, b, rms


def mesh_factor(fit, w_mm, order_p=1.0):
    """Multiplier removing the dx = 0.4 mm error at box width ``w_mm``.

    ``fit`` is the (a, b) of the fitted half correction in percent, so the full
    correction for dx -> 0 at order ``p`` is ``(1 - 2**-p)**-1`` of it.
    """
    a, b = fit[0], fit[1]
    return 1.0 + (1.0 / (1.0 - 0.5 ** order_p)) * (a + b / w_mm) / 100.0


def tail_geometric(nodes, values, normalise=True):
    """Geometric tail on the increments (per 3.2 mm when ``normalise``)."""
    d = _increments(values)
    if not _same_sign(d):
        return None, {"refused": "increments change sign", "increments": d}
    if normalise:
        d = [d[i] / ((nodes[i + 1] - nodes[i]) / 3.2) for i in range(len(d))]
    ratio = d[-1] / d[-2]
    if not 0.0 < ratio < 1.0:
        return None, {"refused": "ratio outside (0,1)", "ratio": ratio}
    remaining = d[-1] * ratio / (1.0 - ratio) * (3.2 if normalise else 1.0)
    return values[-1] + remaining, {"ratio": ratio, "remaining": remaining}


def tail_exp_fit(nodes, values, drop_first=False, last_two=False):
    """Log-linear fit of the per-mm rate against the interval midpoint."""
    d = _increments(values)
    if not _same_sign(d):
        return None, {"refused": "increments change sign", "increments": d}
    sign = 1.0 if d[-1] > 0.0 else -1.0
    rates = [abs(d[i]) / (nodes[i + 1] - nodes[i]) for i in range(len(d))]
    points = list(zip(_midpoints(nodes), rates))
    if drop_first:
        points = points[1:]
    if last_two:
        points = points[-2:]
    n = len(points)
    if n < 2:
        return None, {"refused": "fewer than two rate points"}
    sx = sum(p[0] for p in points)
    sy = sum(math.log(p[1]) for p in points)
    sxx = sum(p[0] ** 2 for p in points)
    sxy = sum(p[0] * math.log(p[1]) for p in points)
    k = -(n * sxy - sx * sy) / (n * sxx - sx * sx)
    if not k > 0.0:
        return None, {"refused": "decay rate not positive", "k_per_mm": k}
    amplitude = math.exp((sy + k * sx) / n)
    remaining = sign * (amplitude / k) * math.exp(-k * nodes[-1])
    return values[-1] + remaining, {"k_per_mm": k,
                                   "amplitude_per_mm": amplitude,
                                   "remaining": remaining}


def tail_aitken(values):
    """Aitken delta-squared on the last three nodes."""
    if len(values) < 3:
        return None, {"refused": "fewer than three nodes"}
    first = values[-2] - values[-3]
    second = values[-1] - values[-2]
    if not _same_sign([first, second]):
        return None, {"refused": "increments change sign",
                      "increments": [first, second]}
    den = second - first
    if den == 0.0:
        return None, {"refused": "equal increments"}
    return values[-1] - second * second / den, {"increments": [first, second]}


def tail_models(nodes, values):
    """All six tail models; ``limit`` is None when the model refuses."""
    specs = (
        ("geom_per_3.2mm", lambda: tail_geometric(nodes, values, True)),
        ("geom_raw", lambda: tail_geometric(nodes, values, False)),
        ("exp_fit_all", lambda: tail_exp_fit(nodes, values)),
        ("exp_fit_drop_first",
         lambda: tail_exp_fit(nodes, values, drop_first=True)),
        ("exp_fit_last2", lambda: tail_exp_fit(nodes, values, last_two=True)),
        (AITKEN_MODEL, lambda: tail_aitken(values)),
    )
    models = {}
    for label, run in specs:
        limit, detail = run()
        models[label] = {"limit": limit, **detail}
    return models


def tail_summary(models):
    """Central value and half width over the admissible primary models."""
    limits = [models[label]["limit"] for label in PRIMARY_MODELS
              if label != AITKEN_MODEL and models[label]["limit"] is not None]
    if not limits:
        return {"n": 0, "central": None, "half_width": None,
                "min": None, "max": None}
    got = _spread(limits)
    return {"n": got["n"], "central": got["mean"],
            "half_width": got["half_width"], "min": got["min"],
            "max": got["max"]}


def series_crosscheck(nodes, expected, observed):
    """Differenced per-series cross-check of recorded against quoted values."""
    rows = []
    for node, quoted, measured in zip(nodes, expected, observed):
        delta = measured - quoted
        rows.append({"node": node, "quoted": quoted, "measured": measured,
                     "delta": delta, "match": abs(delta) <= ANCHOR_TOL})
    return rows


def load_cases():
    """Return ({(closure, W, H, dx, eps_r): beta}, {key: status}, n_files).

    Calibration records share a box and a spacing but differ in ``eps_r``, so
    ``eps_r`` is part of the key; two records with the same full key would be a
    bookkeeping error and are refused.
    """
    grid, skipped, n_files = {}, {}, 0
    for path in sorted(CASES_DIR.glob("*.json")):
        n_files += 1
        doc = json.loads(path.read_text())
        spec = doc["spec"]
        key = (
            spec["closure"],
            float(spec["box_w_mm"]),
            float(spec["box_h_mm"]),
            float(spec["dx_mm"]),
            float(spec["eps_r"]),
        )
        result = doc.get("result") or {}
        if doc.get("status") != "ok" or "beta" not in result:
            skipped[path.name] = doc.get("status")
            continue
        if key in grid:
            raise SystemExit(
                f"duplicate case for {key}: {path.name} and {grid[key]['file']}"
            )
        grid[key] = {"beta": float(result["beta"]), "file": path.name}
    return grid, skipped, n_files


def beta(grid, closure, w_mm, h_mm, dx_mm=DX_MM):
    key = (closure, float(w_mm), float(h_mm), float(dx_mm), 4.4)
    try:
        return grid[key]["beta"]
    except KeyError:
        raise SystemExit(f"missing case record for {key}") from None


def mixed(grid, closure, w1, w2, h1=H1_MM, h2=H2_MM):
    """M = b(W2,H2) - b(W1,H2) - b(W2,H1) + b(W1,H1)."""
    return (beta(grid, closure, w2, h2) - beta(grid, closure, w1, h2)
            - beta(grid, closure, w2, h1) + beta(grid, closure, w1, h1))


def load_table_csv():
    """beta keyed by (closure, W, H, dx, eps_r) from the flat CSV, for cross-check."""
    out = {}
    with TABLE_CSV.open(newline="") as fh:
        for row in csv.DictReader(fh):
            if row["status"] != "ok" or not row["beta"]:
                continue
            key = (
                row["closure"],
                float(row["box_w_mm"]),
                float(row["box_h_mm"]),
                float(row["dx_mm"]),
                float(row.get("eps_r") or 4.4),
            )
            out[key] = float(row["beta"])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=str(DEFAULT_OUT), help="JSON dump path")
    ap.add_argument("--no-write", action="store_true", help="report only")
    args = ap.parse_args(argv)

    grid, skipped, n_files = load_cases()
    failures, disagreements = [], []

    # --- the dx = 0.4 mm grid, to full recorded precision --------------------
    table = {c: {h: {w: beta(grid, c, w, h) for w in W_NODES_MM}
                 for h in (H1_MM, H2_MM)} for c in CLOSURES}

    grid_checks = []
    for (closure, h_mm), expected in EXPECTED_GRID.items():
        for w_mm, exp in zip(W_NODES_MM, expected):
            got = table[closure][h_mm][w_mm]
            delta = got - exp
            ok = abs(delta) <= ANCHOR_TOL
            if not ok:
                failures.append(f"grid {closure} W{w_mm} H{h_mm}: {got!r} != {exp!r}")
            grid_checks.append(
                {"closure": closure, "w_mm": w_mm, "h_mm": h_mm,
                 "quoted": exp, "measured": got, "delta": delta, "match": ok}
            )

    # --- the interaction term -----------------------------------------------
    intervals = list(zip(W_NODES_MM[:-1], W_NODES_MM[1:]))
    interaction = {}
    for closure in CLOSURES:
        increments = [mixed(grid, closure, w1, w2) for w1, w2 in intervals]
        cumulative, running = [], 0.0
        for inc in increments:
            running += inc
            cumulative.append(running)
        total = mixed(grid, closure, W_NODES_MM[0], W_NODES_MM[-1])
        telescope_residual = running - total
        quoted_total = EXPECTED_CUMULATIVE[closure]
        delta_total = total - quoted_total
        if abs(telescope_residual) > ANCHOR_TOL:
            failures.append(f"telescope residual {closure}: {telescope_residual!r}")
        if abs(delta_total) > ANCHOR_TOL:
            disagreements.append(
                {"figure": f"cumulative interaction at W{W_NODES_MM[-1]} ({closure})",
                 "quoted": quoted_total, "measured": total, "delta": delta_total}
            )
        interaction[closure] = {
            "method": "M = b(W2,H2) - b(W1,H2) - b(W2,H1) + b(W1,H1)",
            "h1_mm": H1_MM,
            "h2_mm": H2_MM,
            "dx_mm": DX_MM,
            "intervals": [
                {"w1_mm": w1, "w2_mm": w2, "mixed": m, "increment": m,
                 "cumulative_from_w6_4": c}
                for (w1, w2), m, c in zip(intervals, increments, cumulative)
            ],
            "increments": increments,
            "cumulative_from_w6_4": cumulative,
            "cumulative_at_w25_6": total,
            "cumulative_at_w25_6_quoted": quoted_total,
            "cumulative_at_w25_6_delta": delta_total,
            "sum_of_increments": running,
            "telescope_residual": telescope_residual,
            "sum_of_increments_minus_quoted": running - quoted_total,
            "sign_pattern": [
                "negative" if m < 0 else "positive" for m in increments
            ],
        }

    # --- the two sub-rectangles quoted before this run -----------------------
    sub_rect = []
    for (closure, w1, w2), exp in EXPECTED_SUB_RECT.items():
        got = mixed(grid, closure, w1, w2)
        delta = got - exp
        ok = abs(delta) <= ANCHOR_TOL
        if not ok:
            disagreements.append(
                {"figure": f"sub-rectangle [{w1},{w2}] ({closure})",
                 "quoted": exp, "measured": got, "delta": delta}
            )
        sub_rect.append(
            {"closure": closure, "w1_mm": w1, "w2_mm": w2,
             "quoted": exp, "measured": got, "delta": delta, "match": ok}
        )

    # --- cross-check against the flat CSV ------------------------------------
    csv_beta = load_table_csv()
    csv_checks, csv_mismatch = [], []
    for closure in CLOSURES:
        for h_mm in (H1_MM, H2_MM):
            for w_mm in W_NODES_MM:
                key = (closure, w_mm, h_mm, DX_MM, 4.4)
                got, ref = table[closure][h_mm][w_mm], csv_beta.get(key)
                delta = None if ref is None else got - ref
                match = ref is not None and delta == 0.0
                if not match:
                    csv_mismatch.append(f"{key}: json {got!r} csv {ref!r}")
                csv_checks.append(
                    {"closure": closure, "w_mm": w_mm, "h_mm": h_mm,
                     "json": got, "csv": ref, "delta": delta, "match": match}
                )

    # --- TASK 2: the W-deficit at fixed H, and its un-sampled tail ----------
    deficit = {closure: [table[closure][H1_MM][w_mm]
                         - table[closure][H2_MM][w_mm] for w_mm in W_NODES_MM]
               for closure in CLOSURES}
    deficit_models = {closure: tail_models(W_NODES_MM, deficit[closure])
                      for closure in CLOSURES}
    deficit_summary = {closure: tail_summary(deficit_models[closure])
                       for closure in CLOSURES}
    h_line = {closure: {h_mm: [table[closure][h_mm][w_mm]
                               for w_mm in W_NODES_MM]
                        for h_mm in (H1_MM, H2_MM)}
              for closure in CLOSURES}
    h_line_models = {closure: {h_mm: tail_models(W_NODES_MM, h_line[closure][h_mm])
                               for h_mm in (H1_MM, H2_MM)}
                     for closure in CLOSURES}
    deficit_indirect = {closure: {} for closure in CLOSURES}
    for closure in CLOSURES:
        for label in h_line_models[closure][H1_MM]:
            first = h_line_models[closure][H1_MM][label]["limit"]
            second = h_line_models[closure][H2_MM][label]["limit"]
            deficit_indirect[closure][label] = {
                "h1_limit": first,
                "h2_limit": second,
                "limit": (None if first is None or second is None
                          else first - second),
            }

    anchor_w_mm = H_SERIES_W_MM
    deficit_at_anchor = {closure: deficit[closure][W_NODES_MM.index(anchor_w_mm)]
                         for closure in CLOSURES}
    indirect_summary, growth = {}, {}
    for closure in CLOSURES:
        direct = [deficit_models[closure][label]["limit"]
                  for label in PRIMARY_MODELS
                  if label != AITKEN_MODEL
                  and deficit_models[closure][label]["limit"] is not None]
        indirect = [deficit_indirect[closure][label]["limit"]
                    for label in PRIMARY_MODELS
                    if label != AITKEN_MODEL
                    and deficit_indirect[closure][label]["limit"] is not None]
        if indirect:
            got = _spread(indirect)
            indirect_summary[closure] = {
                "n": got["n"], "central": got["mean"],
                "half_width": got["half_width"], "min": got["min"],
                "max": got["max"]}
        else:
            indirect_summary[closure] = {"n": 0, "central": None,
                                         "half_width": None, "min": None,
                                         "max": None}
        six = direct + indirect
        geometric = deficit_models[closure]["geom_per_3.2mm"]["limit"]
        ceiling = deficit_models[closure]["exp_fit_all"]["limit"]
        admissible = bool(direct) and bool(indirect)
        growth[closure] = {
            "anchor_w_mm": anchor_w_mm,
            "measured_deficit_at_anchor": deficit_at_anchor[closure],
            "lower": (None if not indirect
                      else min(indirect) - deficit_at_anchor[closure]),
            "mean_of_six": (None if len(six) != 6
                            else sum(six) / len(six)
                            - deficit_at_anchor[closure]),
            "bracket_upper": (None if geometric is None
                              else geometric - deficit_at_anchor[closure]),
            "ceiling": (None if ceiling is None
                        else ceiling - deficit_at_anchor[closure]),
            "admissible": admissible,
            "direction": ("one-sided DOWN" if admissible
                          else "unquantified: no admissible tail limit"),
        }

    interaction_tail_task2 = {
        "definition": ("deficit(W; H1, H2) = b(W,H1) - b(W,H2), dx = 0.4 mm; "
                       "its limit as W -> inf is estimated twice: directly "
                       "from the deficit series, and indirectly as "
                       "limit(b(W,H1)) - limit(b(W,H2)) with the models "
                       "paired one to one"),
        "h1_mm": H1_MM,
        "h2_mm": H2_MM,
        "dx_mm": DX_MM,
        "w_nodes_mm": list(W_NODES_MM),
        "growth_note": ("growth_beyond_anchor is the deficit that is still "
                        "un-sampled at anchor_w_mm: a model limit minus the "
                        "measured deficit there.  Only the three primary "
                        "models enter; aitken_last3 is never admitted"),
        "per_closure": {
            closure: {
                "deficit_dx04": deficit[closure],
                "deficit_increments": _increments(deficit[closure]),
                "direct_models": deficit_models[closure],
                "direct_summary": deficit_summary[closure],
                "indirect_models": deficit_indirect[closure],
                "indirect_summary": indirect_summary[closure],
                "h_line_models": {f"{h_mm:.1f}": h_line_models[closure][h_mm]
                                  for h_mm in (H1_MM, H2_MM)},
                "growth_beyond_anchor": growth[closure],
            }
            for closure in CLOSURES},
    }

    # --- TASK 2b: the independent H-series at W = 12.8 mm -------------------
    h_series_observed = [beta(grid, H_SERIES_CLOSURE, H_SERIES_W_MM, h_mm)
                         for h_mm in H_SERIES_NODES_MM]
    h_series_rows = series_crosscheck(H_SERIES_NODES_MM, H_SERIES_EXPECTED,
                                      h_series_observed)
    for row in h_series_rows:
        if not row["match"]:
            failures.append(
                f"H-series {H_SERIES_CLOSURE} W{H_SERIES_W_MM} H{row['node']}: "
                f"{row['measured']!r} != {row['quoted']!r}")
    h_series_models = tail_models(H_SERIES_NODES_MM, h_series_observed)
    h_series_summary = tail_summary(h_series_models)
    h_ref_value = table[H_SERIES_CLOSURE][H_SERIES_REF_H_MM][H_SERIES_W_MM]
    h_residual_by_model = {
        label: (None if model["limit"] is None
                else model["limit"] - h_ref_value)
        for label, model in h_series_models.items()}
    admissible_residual = [h_residual_by_model[label] for label in PRIMARY_MODELS
                           if label != AITKEN_MODEL
                           and h_residual_by_model[label] is not None]
    h_residual = (None if h_series_summary["central"] is None
                  else h_series_summary["central"] - h_ref_value)
    h_residual_range = ([min(admissible_residual), max(admissible_residual)]
                        if admissible_residual else [None, None])

    h_series_crosscheck_task2 = {
        "closure": H_SERIES_CLOSURE,
        "w_mm": H_SERIES_W_MM,
        "nodes_mm": list(H_SERIES_NODES_MM),
        "rows": h_series_rows,
        "models": h_series_models,
        "summary": h_series_summary,
        "reference_h_mm": H_SERIES_REF_H_MM,
        "b_at_reference_h": h_ref_value,
        "h_residual_by_model": h_residual_by_model,
        "h_residual": h_residual,
        "h_residual_range": h_residual_range,
        "transfer_note": ("the residual is measured at W = 12.8 mm, the only "
                          "width carrying an H-series, and is reused at "
                          "W = 25.6 mm in route D: the H-curvature is "
                          "transferred unchanged in W, so it is a proxy and "
                          "not a measurement at the reference box"),
    }

    # --- TASK 4: refit of the mesh term, and route D ------------------------
    mesh_fit, mesh_fit_rows = {}, []
    for closure in CLOSURES:
        coarse = [beta(grid, closure, w_mm, MESH_FIT_H_MM, MESH_FIT_DX_MM[0])
                  for w_mm in MESH_FIT_NODES_MM]
        fine = [beta(grid, closure, w_mm, MESH_FIT_H_MM, MESH_FIT_DX_MM[1])
                for w_mm in MESH_FIT_NODES_MM]
        relative = [100.0 * (f - c) / c for c, f in zip(coarse, fine)]
        a, b, rms = lin_fit_inverse_x(MESH_FIT_NODES_MM, relative)
        quoted_a, quoted_b = EXPECTED_MESH_FIT[closure]
        match = (abs(a - quoted_a) <= MESH_FIT_TOL
                 and abs(b - quoted_b) <= MESH_FIT_TOL)
        if not match:
            failures.append(
                f"mesh refit {closure}: fitted ({a!r}, {b!r}) does not "
                f"reproduce quoted ({quoted_a!r}, {quoted_b!r})")
        half_pct = a + b / REF_W_MM
        full_pct = 2.0 * half_pct
        mesh_fit[closure] = {
            "a_pct": a,
            "b_pct_mm": b,
            "rms_pct": rms,
            "quoted": [quoted_a, quoted_b],
            "match": match,
            "h_mm": MESH_FIT_H_MM,
            "dx_mm": list(MESH_FIT_DX_MM),
            "nodes_mm": list(MESH_FIT_NODES_MM),
            "coarse_dx_0_4": coarse,
            "fine_dx_0_2": fine,
            "relative_pct": relative,
            "half_correction_pct_at_ref_w": half_pct,
            "full_correction_pct_at_ref_w": full_pct,
            "full_correction_rad_per_m_at_ref_w": MEDIAN_V2 * full_pct / 100.0,
        }
        for w_mm, c, f, r in zip(MESH_FIT_NODES_MM, coarse, fine, relative):
            mesh_fit_rows.append({"closure": closure, "w_mm": w_mm,
                                  "beta_dx_0_4": c, "beta_dx_0_2": f,
                                  "relative_pct": r})

    mesh_fit_task4 = {
        "tolerance": MESH_FIT_TOL,
        "model": ("100 * (b(dx=0.2) - b(dx=0.4)) / b(dx=0.4) = a + b / W, "
                  "fitted at H = 4.0 mm on the nodes "
                  f"{list(MESH_FIT_NODES_MM)}; the quoted pair is this fit, "
                  "hence negative"),
        "nodes_mm": list(MESH_FIT_NODES_MM),
        "per_closure": mesh_fit,
        "rows": mesh_fit_rows,
    }

    route_d_task4 = {"per_closure": {}, "note": {}}
    route_residual = {"raw": {}, "mesh_corrected": {}}
    for closure in CLOSURES:
        fit = (mesh_fit[closure]["a_pct"], mesh_fit[closure]["b_pct_mm"])
        corrected_h = [value * mesh_factor(fit, H_SERIES_W_MM)
                       for value in h_series_observed]
        corrected_h_summary = tail_summary(
            tail_models(H_SERIES_NODES_MM, corrected_h))
        corrected_ref = h_ref_value * mesh_factor(fit, H_SERIES_W_MM)
        corrected_residual = (None if corrected_h_summary["central"] is None
                              else corrected_h_summary["central"] - corrected_ref)
        corrected_line = [table[closure][H2_MM][w_mm] * mesh_factor(fit, w_mm)
                          for w_mm in W_NODES_MM]
        corrected_line_models = tail_models(W_NODES_MM, corrected_line)
        route_residual["raw"][closure] = h_residual
        route_residual["mesh_corrected"][closure] = corrected_residual
        blk = {}
        for variant, models, residual in (
                ("raw", h_line_models[closure][H2_MM], h_residual),
                ("mesh_corrected", corrected_line_models, corrected_residual)):
            block = {}
            for label in PRIMARY_MODELS:
                limit = models[label]["limit"]
                block[label] = {
                    "b_inf_h2": limit,
                    "h_residual": residual,
                    "route_d": (None if limit is None or residual is None
                                else limit - residual),
                }
            values = [block[label]["route_d"] for label in PRIMARY_MODELS
                      if label != AITKEN_MODEL
                      and block[label]["route_d"] is not None]
            blk[variant] = block
            blk[f"{variant}_summary"] = (
                _spread(values) if values else
                {"n": 0, "min": None, "max": None, "mean": None,
                 "spread": None, "half_width": None})
        route_v2 = [ROUTES_V2[(closure, key)] for key in ("a", "b", "c")]
        raw_mean = blk["raw_summary"]["mean"]
        corrected_mean = blk["mesh_corrected_summary"]["mean"]
        blk["route_spread_v2"] = _spread(route_v2)
        blk["comparison"] = {
            "median_v2": MEDIAN_V2,
            "raw_mean_minus_median": (None if raw_mean is None
                                      else raw_mean - MEDIAN_V2),
            "mesh_corrected_mean_minus_median": (
                None if corrected_mean is None
                else corrected_mean - MEDIAN_V2),
        }
        route_d_task4["per_closure"][closure] = blk
    route_d_task4["note"] = {
        "algebra": "route D = b_inf(W -> inf, H = 8.8 mm) - h_residual",
        "residual_zero_variant": ("b_inf_h2 in every block is route D with "
                                  "the H-tail residual set to zero"),
        "h_residual_source": ("TASK 2b: the W = 12.8 mm H-series tail beyond "
                              "H = 8.8 mm, transferred unchanged in W"),
        "h_residual": route_residual,
    }

    # --- TASK 5: the uncertainty ledger (terms only, no combined band) ------
    route_spread_by_closure = {
        closure: _spread([ROUTES_V2[(closure, key)] for key in ("a", "b", "c")])
        for closure in CLOSURES}
    all_routes = _spread(list(ROUTES_V2.values()))
    quoted_delta = {"median_v2": MEDIAN_V2,
                    "median_quoted": MEDIAN_QUOTED,
                    "v2_minus_quoted": MEDIAN_V2 - MEDIAN_QUOTED}
    remainder = {}
    for closure in CLOSURES:
        values = [0.0] + list(interaction[closure]["cumulative_from_w6_4"])
        limit, detail = tail_geometric(W_NODES_MM, values, True)
        remainder[closure] = {
            "model": ("geometric tail of the cumulative interaction beyond "
                      "W = 25.6 mm, with the anchor W = 6.4 mm taken as zero; "
                      "the limit is the interaction still un-sampled at the "
                      "largest recorded width"),
            "limit": limit,
            **detail,
        }
    mesh_bracket = {}
    for closure in CLOSURES:
        factors = [1.0 / (1.0 - 0.5 ** p) for p in ORDER_P[closure]]
        half_pct = mesh_fit[closure]["half_correction_pct_at_ref_w"]
        width_pct = (max(factors) - min(factors)) * abs(half_pct)
        width_rad = MEDIAN_V2 * width_pct / 100.0
        mesh_bracket[closure] = {
            "order_p": list(ORDER_P[closure]),
            "m_factors": factors,
            "half_correction_pct_at_ref_w": half_pct,
            "width_pct_at_ref_w": width_pct,
            "width_rad_per_m": width_rad,
            "half_width_rad_per_m": 0.5 * width_rad,
            "quoted_bracket_rad_per_m": QUOTED_MESH_BRACKET[closure],
            "half_minus_quoted": 0.5 * width_rad - QUOTED_MESH_BRACKET[closure],
        }
    closure_gap = {f"{w_mm:.1f}": table["open"][H2_MM][w_mm]
                   - table["pec_box"][H2_MM][w_mm]
                   for w_mm in W_NODES_MM}
    uncertainty_ledger_task5 = {
        "purpose": ("carry each source of uncertainty as a separate, named "
                    "term; the terms are not combined into a band"),
        "terms": {
            "a_route_spread": {
                "per_closure": route_spread_by_closure,
                "all_routes": all_routes,
                "note": ("half width of the three routes a/b/c of the earlier "
                         "analysis (ROUTES_V2); the pec_box routes are the "
                         "widest, so they also set the six-route half width"),
            },
            "b_quoted_delta": quoted_delta,
            "c_w_tail_remainder": remainder,
            "d_w_deficit_growth_beyond_anchor": growth,
            "e_mesh_order_bracket": mesh_bracket,
            "f_closure_gap_at_h8_8": closure_gap,
        },
        "combined": None,
        "no_band_note": ("no combined figure and no credibility band are "
                         "emitted: the terms are of different character "
                         "(model spread, un-sampled tail, mesh order, closure "
                         "choice) and adding them would invent a confidence "
                         "statement the data do not support"),
    }

    payload = {
        "generated_by": "tools/host/mode_convergence/analyse_interaction.py",
        "task": "mixed-difference (interaction) term of the finite-box deficit",
        "sources": {
            "cases_dir": str(CASES_DIR.relative_to(HERE.parents[2])),
            "n_case_files": n_files,
            "n_ok": len(grid),
            "skipped": skipped,
            "table_csv": str(TABLE_CSV.relative_to(HERE.parents[2])),
        },
        "grid_dx_0_4": {
            closure: {f"{h_mm:.1f}": {f"{w_mm:.1f}": table[closure][h_mm][w_mm]
                                      for w_mm in W_NODES_MM}
                      for h_mm in (H1_MM, H2_MM)}
            for closure in CLOSURES
        },
        "interaction": interaction,
        "interaction_tail_task2": interaction_tail_task2,
        "h_series_crosscheck_task2": h_series_crosscheck_task2,
        "mesh_fit_task4": mesh_fit_task4,
        "route_d_task4": route_d_task4,
        "uncertainty_ledger_task5": uncertainty_ledger_task5,
        "verification": {
            "anchor_tolerance": ANCHOR_TOL,
            "grid_vs_quoted_table": grid_checks,
            "sub_rectangles": sub_rect,
            "table_csv_crosscheck": csv_checks,
            "failures": failures + csv_mismatch,
            "anchor_disagreements": disagreements,
        },
    }

    if not args.no_write:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, indent=2) + "\n")

    # --- human-readable report ----------------------------------------------
    print(f"case files: {n_files}  ok: {len(grid)}  skipped: {len(skipped)}")
    print(f"\ngrid, dx = {DX_MM} mm, beta in rad/m")
    for closure in CLOSURES:
        for h_mm in (H1_MM, H2_MM):
            cells = "  ".join(f"{table[closure][h_mm][w]:.9f}" for w in W_NODES_MM)
            print(f"  {closure:8s} H={h_mm:<4} {cells}")
    for closure in CLOSURES:
        blk = interaction[closure]
        print(f"\ninteraction term, {closure}, H {H1_MM} -> {H2_MM}, dx {DX_MM}")
        for (w1, w2), m, c in zip(intervals, blk["increments"],
                                  blk["cumulative_from_w6_4"]):
            print(f"  [{w1:5.1f},{w2:5.1f}]  M = {m:+.14f}   cum = {c:+.14f}")
        print(f"  cumulative at W{W_NODES_MM[-1]}: {blk['cumulative_at_w25_6']:+.14f}"
              f"   quoted {blk['cumulative_at_w25_6_quoted']:+.14f}"
              f"   delta {blk['cumulative_at_w25_6_delta']:+.3e}"
              f"   (telescope residual {blk['telescope_residual']:+.3e})")
    print("\nsub-rectangles quoted before this run")
    for row in sub_rect:
        print(f"  {row['closure']:8s} [{row['w1_mm']:5.1f},{row['w2_mm']:5.1f}]"
              f"  measured {row['measured']:+.14f}  quoted {row['quoted']:+.14f}"
              f"  delta {row['delta']:+.3e}  {'OK' if row['match'] else 'DISAGREES'}")
    print(f"\nTASK 2: W-deficit D(W) = b(W,{H1_MM}) - b(W,{H2_MM}),"
          f" dx = {DX_MM} mm")
    for closure in CLOSURES:
        blk = interaction_tail_task2["per_closure"][closure]
        print(f"  {closure}")
        print("    D     " + "  ".join(format(v, "+.14f")
                                       for v in blk["deficit_dx04"]))
        print("    inc   " + "  ".join(format(v, "+.14f")
                                       for v in blk["deficit_increments"]))
        for family in ("direct", "indirect"):
            for label in PRIMARY_MODELS:
                model = blk[f"{family}_models"][label]
                if model["limit"] is None:
                    why = str(model.get("refused", "refused"))
                    tail = "  (" + why + ")"
                else:
                    tail = ""
                print(f"    {family:8s} {label:18s}"
                      f" {_fmt(model['limit'])}{tail}")
            summary = blk[f"{family}_summary"]
            print(f"    {family:8s} {'central':18s}"
                  f" {_fmt(summary['central'])}"
                  f"  half {_fmt(summary['half_width'])}"
                  f"  n {summary['n']}")
        gr = blk["growth_beyond_anchor"]
        print(f"    growth beyond W = {gr['anchor_w_mm']} mm:"
              f" deficit there {_fmt(gr['measured_deficit_at_anchor'])}"
              f"  lower {_fmt(gr['lower'])}"
              f"  mean {_fmt(gr['mean_of_six'])}"
              f"  bracket {_fmt(gr['bracket_upper'])}"
              f"  ceiling {_fmt(gr['ceiling'])}"
              f"  [{gr['direction']}]")

    print(f"\nTASK 2b: H-series at {H_SERIES_CLOSURE}, W = {H_SERIES_W_MM} mm")
    for row in h_series_rows:
        verdict = "OK" if row["match"] else "DISAGREES"
        print(f"  H={row['node']:<4}  measured {row['measured']:.14f}"
              f"  quoted {row['quoted']:.14f}  delta {row['delta']:+.3e}"
              f"  {verdict}")
    for label in PRIMARY_MODELS:
        model = h_series_models[label]
        print(f"  {label:18s} limit {_fmt(model['limit'])}"
              f"  residual vs H{H_SERIES_REF_H_MM} mm"
              f" {_fmt(h_residual_by_model[label])}")
    print(f"  central {_fmt(h_series_summary['central'])}"
          f"  h_residual {_fmt(h_residual)}"
          f"  admissible range [{_fmt(h_residual_range[0])},"
          f" {_fmt(h_residual_range[1])}]")

    print(f"\nTASK 4: mesh refit, H = {MESH_FIT_H_MM} mm, dx "
          f"{MESH_FIT_DX_MM[0]} -> {MESH_FIT_DX_MM[1]} mm")
    for closure in CLOSURES:
        fit = mesh_fit[closure]
        verdict = "reproduces quoted" if fit["match"] else "DOES NOT REPRODUCE"
        print(f"  {closure:8s} a {fit['a_pct']:+.14f}"
              f"  b {fit['b_pct_mm']:+.14f}"
              f"  rms {fit['rms_pct']:.3e}  {verdict}"
              f"  (quoted {fit['quoted'][0]:+.14f},"
              f" {fit['quoted'][1]:+.14f})")
        print(f"           full correction at W = {REF_W_MM} mm:"
              f" {fit['full_correction_pct_at_ref_w']:+.10f} %"
              f"  {fit['full_correction_rad_per_m_at_ref_w']:+.8f} rad/m")
    print("  route D = b_inf(W -> inf, H = 8.8 mm) - h_residual")
    for closure in CLOSURES:
        blk = route_d_task4["per_closure"][closure]
        for variant in ("raw", "mesh_corrected"):
            for label in PRIMARY_MODELS:
                row = blk[variant][label]
                print(f"    {closure:8s} {variant:14s} {label:18s}"
                      f" b_inf {_fmt(row['b_inf_h2'])}"
                      f"  resid {_fmt(row['h_residual'])}"
                      f"  routeD {_fmt(row['route_d'])}")
            summary = blk[variant + "_summary"]
            print(f"    {closure:8s} {variant:14s} {'summary':18s}"
                  f" mean {_fmt(summary['mean'])}"
                  f"  half {_fmt(summary['half_width'])}"
                  f"  n {summary['n']}")
        comp = blk["comparison"]
        print(f"    {closure:8s} median_v2 {_fmt(comp['median_v2'])}"
              f"  raw mean - median {_fmt(comp['raw_mean_minus_median'])}"
              f"  corrected mean - median"
              f" {_fmt(comp['mesh_corrected_mean_minus_median'])}")

    print("\nTASK 5: uncertainty ledger (terms kept apart; no combined band)")
    terms = uncertainty_ledger_task5["terms"]
    spread = terms["a_route_spread"]
    for closure in CLOSURES:
        got = spread["per_closure"][closure]
        print(f"  a route spread   {closure:8s}"
              f" half {_fmt(got['half_width'])}"
              f"  span {_fmt(got['spread'])}")
    print(f"  a route spread   {'all six':8s}"
          f" half {_fmt(spread['all_routes']['half_width'])}"
          f"  span {_fmt(spread['all_routes']['spread'])}")
    delta = terms["b_quoted_delta"]
    print(f"  b quoted delta   median_v2 - median_quoted"
          f" = {_fmt(delta['v2_minus_quoted'])}")
    for closure in CLOSURES:
        rem = terms["c_w_tail_remainder"][closure]
        if rem["limit"] is None:
            print(f"  c W-tail         {closure:8s}"
                  f" refused: {rem['refused']}")
        else:
            print(f"  c W-tail         {closure:8s}"
                  f" ratio {rem['ratio']:+.6f}"
                  f"  remaining {rem['remaining']:+.14f}"
                  f"  limit {rem['limit']:+.14f}")
    for closure in CLOSURES:
        gr = terms["d_w_deficit_growth_beyond_anchor"][closure]
        print(f"  d deficit growth {closure:8s}"
              f" lower {_fmt(gr['lower'])}"
              f"  mean {_fmt(gr['mean_of_six'])}"
              f"  bracket {_fmt(gr['bracket_upper'])}"
              f"  ceiling {_fmt(gr['ceiling'])}"
              f"  [{gr['direction']}]")
    for closure in CLOSURES:
        mb = terms["e_mesh_order_bracket"][closure]
        print(f"  e mesh bracket   {closure:8s}"
              f" width {mb['width_rad_per_m']:+.8f} rad/m"
              f"  half {mb['half_width_rad_per_m']:+.8f}"
              f"  quoted half {mb['quoted_bracket_rad_per_m']:+.6f}"
              f"  delta {mb['half_minus_quoted']:+.8f}")
    gap = terms["f_closure_gap_at_h8_8"]
    for w_mm in W_NODES_MM:
        key = f"{w_mm:.1f}"
        print(f"  f closure gap    H={H2_MM} mm  W{w_mm:5.1f}"
              f"  open - pec {gap[key]:+.14f}")
    print("  combined: none -- no band is emitted")

    print(f"\nintegrity checks: grid {sum(1 for r in grid_checks if r['match'])}"
          f"/{len(grid_checks)} match quoted table, csv "
          f"{sum(1 for r in csv_checks if r['match'])}/{len(csv_checks)} match json")
    if disagreements:
        print("\nDISAGREEMENTS WITH QUOTED ANCHORS (measured values stand)")
        for d in disagreements:
            print(f"  {d['figure']}: quoted {d['quoted']!r}  measured "
                  f"{d['measured']!r}  delta {d['delta']:+.6e}")
    if failures or csv_mismatch:
        print("\nINTEGRITY FAILURES")
        for line in failures + csv_mismatch:
            print(f"  {line}")
        return 1
    if not args.no_write:
        print(f"\nwrote {args.out}")
    print("\nintegrity OK" + ("" if not disagreements else
                              f"; {len(disagreements)} anchor disagreement(s)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
