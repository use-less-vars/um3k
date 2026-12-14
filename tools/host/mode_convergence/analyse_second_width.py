#!/usr/bin/env python3
"""Second-width analysis: mesh refinement vs width, Delta-h residue vs width, closure gap.

Record loading, the six tail models, the primary-model set and the node-set
constants are IMPORTED from analyse_interaction.py (AI); nothing is copied here.
analyse_convergence_v2.py was READ for its convergence criterion and is NOT
imported: it needs numpy/scipy and it defines NO explicit convergence criterion
(only a 1e-12 anchor equality, a 1e-9 mesh-refit tolerance and record-count
asserts).  This script therefore REPORTS the WIDTH OF THE BRACKET of the admissible
primary models (Aitken excluded) as the quantity itself, rather than testing it
against a threshold the codebase does not define, and states that in its output.

Deterministic: no clock, no RNG, no environment reads.
Usage (from /workspace):
    python3 tools/host/mode_convergence/analyse_second_width.py
"""

from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import analyse_interaction as AI  # noqa: E402

CAMPAIGN_DATE = "2026-12-13"
CONTROL_RESIDUE = 0.2535720632277503
ROUTE_SEPARATION = 0.250827919  # rad/m, separation between the two admissible route families
DIRECT_HALF_WIDTH = 0.2983134464709418  # rad/m, half-width of the direct estimate
THREE_NODE = (AI.H1_MM, AI.H2_MM, AI.H_SERIES_NODES_MM[-1])
SIX_NODE = tuple(AI.H_SERIES_NODES_MM)
CONTROL_CLOSURE = AI.H_SERIES_CLOSURE
CONTROL_W = AI.H_SERIES_W_MM
REF_H = AI.H_SERIES_REF_H_MM
DX_REF = AI.DX_MM

CASES_DIR = Path(getattr(AI, "CASES_DIR", str(HERE.parents[2] / "out" / "cases")))
OUT_DIR = CASES_DIR.parent
SKIP_RE = re.compile(
    r"^(?P<closure>[A-Za-z_]+)__W(?P<w>[0-9.]+)mm_H(?P<h>[0-9.]+)mm_dx(?P<dx>[0-9.]+)mm\.json$"
)


def num(x):
    """Round-trip exact text for a float (repr never loses bits)."""
    return repr(float(x))


def sig(x, digits=4):
    return f"{float(x):.{digits}g}"


def load():
    grid, skipped, n_files = AI.load_cases()
    eps_counts = Counter(key[4] for key in grid)
    substrate = sorted(eps_counts.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
    betas = {}
    ladders = {}
    for (closure, w, h, dx, eps), rec in grid.items():
        if eps != substrate:
            continue
        betas[(closure, w, h, dx)] = float(rec["beta"])
        ladders.setdefault((closure, h), {}).setdefault(w, []).append(dx)
    for key in ladders:
        for w in ladders[key]:
            ladders[key][w] = sorted(ladders[key][w])
    skips = []
    for name, status in sorted(skipped.items()):
        m = SKIP_RE.match(name)
        skips.append(
            {
                "file": name,
                "status": status,
                "closure": m.group("closure") if m else None,
                "W": float(m.group("w")) if m else None,
                "H": float(m.group("h")) if m else None,
                "dx": float(m.group("dx")) if m else None,
            }
        )
    status_counts = Counter(skipped.values())
    return {
        "grid": grid,
        "betas": betas,
        "ladders": ladders,
        "skips": skips,
        "n_files": n_files,
        "n_ok": len(grid),
        "n_skipped_budget": status_counts.get("skipped_budget", 0),
        "n_error": status_counts.get("error", 0),
        "other_skipped": {k: v for k, v in status_counts.items() if k not in ("skipped_budget", "error")},
        "eps_counts": eps_counts,
        "substrate": substrate,
    }


def header(title, method, data, consumed):
    eps_list = ", ".join(num(e) for e in sorted(data["eps_counts"]))
    return "\n".join(
        [
            f"# {title}",
            "",
            f"* records consumed by this file: **{len(consumed)}** (of {data['n_files']} files on disk: "
            f"{data['n_ok']} `status=ok`, {data['n_skipped_budget']} `status=skipped_budget`, "
            f"{data['n_error']} `status=error`; consumed = what the tables use)",
            f"* campaign date: **{CAMPAIGN_DATE}**",
            f"* substrate eps_r: **{num(data['substrate'])}** (majority over the ok records; "
            f"eps_r values present: {eps_list})",
            f"* method: {method}",
            "",
        ]
    )


# --------------------------------------------------------------------------- A


def section_mesh(data):
    betas, ladders = data["betas"], data["ladders"]
    lines = []
    consumed = set()
    verdicts = []
    n_rows = 0
    lines.append("## Reference scales")
    lines.append("")
    lines.append(
        "The verdicts below compare the spread of Delta-beta across widths with two reference scales "
        "already established in the mode-convergence work, not with a physical convergence threshold:"
    )
    lines.append("")
    lines.append(
        f"* `ROUTE_SEPARATION` = {num(ROUTE_SEPARATION)} rad/m - the separation between the two "
        "admissible route families; a width spread comparable with it is as large as the ambiguity "
        "between the two routes."
    )
    lines.append(
        f"* `DIRECT_HALF_WIDTH` = {num(DIRECT_HALF_WIDTH)} rad/m - the half-width of the direct "
        "estimate; a width spread below it is smaller than the direct estimate's own slack."
    )
    lines.append("")
    lines.append("## Convention")
    lines.append("")
    lines.append(
        "Delta = beta(dx fine) - beta(dx coarse); a NEGATIVE Delta means the coarse mesh "
        "over-predicts and the value falls as the mesh is refined. "
        "`Delta-beta/beta [%]` divides Delta by beta(dx coarse)."
    )
    lines.append("")
    for closure in AI.CLOSURES:
        lines.append(f"## closure `{closure}`")
        lines.append("")
        hs = sorted({h for (c, h) in ladders if c == closure})
        for h in hs:
            widths = ladders[(closure, h)]
            avail = {
                w: [dx for dx in widths[w] if (closure, w, h, dx) in betas] for w in sorted(widths)
            }
            refinable = {w: dxs for w, dxs in avail.items() if len(dxs) >= 2}
            lines.append(f"### H = {num(h)} mm")
            lines.append("")
            if not refinable:
                spac = "; ".join(
                    f"W = {num(w)} mm: {', '.join(num(x) for x in sorted(avail[w], reverse=True))}"
                    for w in sorted(avail)
                )
                lines.append(
                    "No width at this H has more than one spacing, so no mesh-refinement row exists "
                    f"(widths present and spacings [mm], coarse to fine: {spac})."
                )
                lines.append("")
                continue
            widest = sorted(avail.values(), key=lambda dxs: (len(dxs), -min(dxs)), reverse=True)[0]
            rows = []
            for w in sorted(refinable):
                dxs = sorted(refinable[w])
                for i in range(len(dxs) - 1, 0, -1):
                    coarse, fine = dxs[i], dxs[i - 1]
                    b_c = betas[(closure, w, h, coarse)]
                    b_f = betas[(closure, w, h, fine)]
                    rows.append(
                        {
                            "w": w,
                            "coarse": coarse,
                            "fine": fine,
                            "b_c": b_c,
                            "b_f": b_f,
                            "d": b_f - b_c,
                            "pct": 100.0 * (b_f - b_c) / b_c,
                        }
                    )
                    consumed.add((closure, w, h, coarse))
                    consumed.add((closure, w, h, fine))
            rows.sort(key=lambda r: (r["w"], -r["coarse"]))
            lines.append(
                "| W [mm] | H [mm] | dx coarse [mm] | beta(coarse) [rad/m] | dx fine [mm] | "
                "beta(fine) [rad/m] | Delta-beta [rad/m] | Delta-beta/beta [%] |"
            )
            lines.append("|---:|---:|---:|---:|---:|---:|---:|---:|")
            for r in rows:
                lines.append(
                    f"| {num(r['w'])} | {num(h)} | {num(r['coarse'])} | {num(r['b_c'])} | "
                    f"{num(r['fine'])} | {num(r['b_f'])} | {num(r['d'])} | {num(r['pct'])} |"
                )
            n_rows += len(rows)
            lines.append("")
            missing = []
            single = []
            for w in sorted(avail):
                dxs = sorted(avail[w])
                if len(dxs) < 2:
                    single.append(w)
                miss = sorted(set(widest) - set(dxs), reverse=True)
                if miss:
                    missing.append(f"W = {num(w)} mm: {', '.join(num(x) for x in miss)} mm")
            if missing:
                lines.append(
                    "Missing spacings (relative to the widest ladder at this H: "
                    + ", ".join(num(x) for x in sorted(widest, reverse=True))
                    + " mm): "
                    + "; ".join(missing)
                    + "."
                )
            if single:
                lines.append(
                    "Widths with no refinement at this H (single spacing only): "
                    + ", ".join(f"W = {num(w)} mm" for w in single)
                    + "."
                )
            local_skips = [
                s
                for s in data["skips"]
                if s["closure"] == closure and s["H"] == h
            ]
            for s in local_skips:
                lines.append(
                    f"Budget-skipped record at this (closure, H): `{s['file']}` "
                    f"(`status={s['status']}`, W = {num(s['W'])} mm, dx = {num(s['dx'])} mm) - "
                    "no beta exists for it, so it cannot enter any row."
                )
            if missing or single or local_skips:
                lines.append("")
            pairs = sorted({(r["coarse"], r["fine"]) for r in rows}, reverse=True)
            for coarse, fine in pairs:
                sel = [r for r in rows if r["coarse"] == coarse and r["fine"] == fine]
                if len(sel) < 2:
                    lines.append(
                        f"**Step {num(coarse)} -> {num(fine)} mm:** only one width contributes "
                        f"(W = {num(sel[0]['w'])} mm, Delta = {num(sel[0]['d'])} rad/m); a width spread "
                        "is not defined."
                    )
                    lines.append("")
                    continue
                ds = [r["d"] for r in sel]
                ps = [r["pct"] for r in sel]
                spread_d = max(ds) - min(ds)
                spread_p = max(ps) - min(ps)
                mean_abs = sum(abs(x) for x in ds) / len(ds)
                beta_bar = sum(r["b_c"] for r in sel) / len(sel)
                r_route = spread_d / ROUTE_SEPARATION
                r_direct = spread_d / DIRECT_HALF_WIDTH
                over_route = spread_d > ROUTE_SEPARATION
                over_direct = spread_d > DIRECT_HALF_WIDTH
                if over_route and over_direct:
                    base = "width-independence NOT supported"
                    basis = "the spread exceeds BOTH reference scales"
                elif over_route or over_direct:
                    base = "width-independence MARGINAL"
                    basis = (
                        "the spread exceeds ONE reference scale ("
                        + ("ROUTE_SEPARATION" if over_route else "DIRECT_HALF_WIDTH")
                        + ") but not the other"
                    )
                else:
                    base = "width-independence supported at this step"
                    basis = "the spread is within BOTH reference scales"
                if len(sel) == 2:
                    decisive = (
                        f" (only {len(sel)} widths contribute - not decisive: a two-width spread "
                        "cannot establish width-independence either way)"
                    )
                else:
                    decisive = ""
                spread_rel = 100.0 * spread_d / beta_bar
                lines.append(
                    f"**Width-independence of the {num(coarse)} -> {num(fine)} mm step at H = {num(h)} mm: "
                    f"{base}.** Across {len(sel)} widths the Delta spread is {num(spread_d)} rad/m "
                    f"(max - min; {sig(spread_p)} percentage points on the percentage column, "
                    f"{sig(spread_rel)}% of the mean coarse beta {num(beta_bar)} rad/m) against a mean "
                    f"abs(Delta) of {num(mean_abs)} rad/m. spread / ROUTE_SEPARATION = {sig(r_route, 6)} "
                    f"(on {num(ROUTE_SEPARATION)} rad/m) and spread / DIRECT_HALF_WIDTH = {sig(r_direct, 6)} "
                    f"(on {num(DIRECT_HALF_WIDTH)} rad/m); {basis}{decisive}."
                )
                lines.append("")
                for r in sel:
                    lines.append(
                        f"* W = {num(r['w'])} mm: Delta = {num(r['d'])} rad/m, so the step spread of "
                        f"{num(spread_d)} rad/m is {sig(spread_rel)}% of the mean coarse beta "
                        f"{num(beta_bar)} rad/m."
                    )
                lines.append("")
                verdicts.append(
                    {
                        "closure": closure,
                        "H": h,
                        "coarse": coarse,
                        "fine": fine,
                        "n": len(sel),
                        "spread": spread_d,
                        "spread_pct": spread_p,
                        "mean_abs": mean_abs,
                        "spread_rel": spread_rel,
                        "r_route": r_route,
                        "r_direct": r_direct,
                        "verdict": base + decisive,
                    }
                )
    lines.append("## Summary of width-independence verdicts")
    lines.append("")
    lines.append(
        "| closure | H [mm] | step [mm] | n widths | spread(Delta) [rad/m] | mean abs(Delta) [rad/m] | "
        "spread/beta [%] | spread/ROUTE_SEPARATION | spread/DIRECT_HALF_WIDTH | verdict |"
    )
    lines.append("|---|---:|---|---:|---:|---:|---:|---:|---:|---|")
    for v in verdicts:
        lines.append(
            f"| `{v['closure']}` | {num(v['H'])} | {num(v['coarse'])} -> {num(v['fine'])} | {v['n']} | "
            f"{num(v['spread'])} | {num(v['mean_abs'])} | {sig(v['spread_rel'])} | {sig(v['r_route'], 6)} | "
            f"{sig(v['r_direct'], 6)} | {v['verdict']} |"
        )
    lines.append("")
    return "\n".join(lines) + "\n", consumed, verdicts, n_rows


# --------------------------------------------------------------------------- B


def residue(betas, closure, w, nodes, dx):
    missing = [h for h in nodes if (closure, w, h, dx) not in betas]
    if missing:
        return {
            "ok": False,
            "reason": "not computable: no dx="
            + num(dx)
            + " record for H = "
            + ", ".join(num(h) for h in missing),
        }
    vals = [betas[(closure, w, h, dx)] for h in nodes]
    models = AI.tail_models(list(nodes), vals)
    summ = AI.tail_summary(models)
    ref_beta = betas[(closure, w, REF_H, dx)]
    bracket = []
    refused = []
    for lbl in AI.PRIMARY_MODELS:
        if lbl == AI.AITKEN_MODEL:
            continue
        info = models.get(lbl) or {}
        lim = info.get("limit")
        if lim is None:
            why = info.get("reason") or info.get("note") or ""
            refused.append((lbl, str(why)))
        else:
            bracket.append(float(lim))
    central = summ.get("central")
    width = (max(bracket) - min(bracket)) if bracket else None
    return {
        "ok": True,
        "central": central,
        "ref": ref_beta,
        "residue": None if central is None else central - ref_beta,
        "bracket": (min(bracket), max(bracket)) if bracket else None,
        "bracket_width": width,
        "n_bracket": len(bracket),
        "refused": refused,
    }


def section_dh(data):
    betas = data["betas"]
    consumed = set()
    lines = []
    lines.append("## Convergence criterion actually available")
    lines.append("")
    lines.append(
        "analyse_convergence_v2.py declares NO convergence criterion for this residue. Its "
        f"{num(AI.ANCHOR_TOL)} tolerance is an ANCHOR-EQUALITY tolerance (anchor evaluations must "
        "agree digit for digit), and its 1e-9 tolerance is a MESH-REFIT tolerance (a refitted mesh must "
        "reproduce the previous one); neither of them is a test on the residue, and beyond them the "
        "script carries record-count asserts only. There is therefore no threshold in the codebase to "
        "test the residue against, and none is invented here: the BRACKET - max(limit) - min(limit) "
        "over the admissible primary models "
        f"({', '.join(l for l in AI.PRIMARY_MODELS if l != AI.AITKEN_MODEL)}; Aitken excluded) - is "
        "REPORTED AS THE QUANTITY, not tested against a threshold. The residue is "
        f"central - beta(H = {num(REF_H)} mm, same W and dx), with central = the mean of the admissible "
        "primary model limits; `bracket / |residue| [%]` divides the bracket width by the residue "
        "magnitude so that the numerical uncertainty and the quantity it qualifies can be compared "
        "directly."
    )
    lines.append("")

    ctrl = residue(betas, CONTROL_CLOSURE, CONTROL_W, SIX_NODE, DX_REF)
    if not ctrl["ok"]:
        failure = "control residue not computable: " + ctrl["reason"]
    elif ctrl["residue"] != CONTROL_RESIDUE:
        failure = (
            f"control residue {num(ctrl['residue'])} != CONTROL_RESIDUE {num(CONTROL_RESIDUE)}"
        )
    else:
        failure = None
    if failure:
        text = (
            header(
                "Delta-h residue vs width",
                "CONTROL ASSERTION FAILED - see below.",
                data,
                consumed,
            )
            + "\n## CONTROL ASSERTION FAILED\n\n"
            + failure
            + "\n\nEvery residue table in this file is withheld because the control did not reproduce.\n"
        )
        (OUT_DIR / "dh_vs_width.md").write_text(text, encoding="utf-8")
        print("CONTROL ASSERTION FAILED: " + failure, file=sys.stderr)
        raise SystemExit(2)

    lines.append("## Control assertion")
    lines.append("")
    lines.append(
        f"Residue on the {len(SIX_NODE)}-node basis {', '.join(num(h) for h in SIX_NODE)} mm at "
        f"`{CONTROL_CLOSURE}` / W = {num(CONTROL_W)} mm / dx = {num(DX_REF)} mm reproduces "
        f"CONTROL_RESIDUE exactly: {num(ctrl['residue'])} == {num(CONTROL_RESIDUE)} (bit-identical)."
    )
    lines.append("")

    table = []
    too_weak = []
    for closure in AI.CLOSURES:
        widths = sorted({w for (c, w, h, dx) in betas if c == closure})
        for w in widths:
            for label, nodes in (("3-node", THREE_NODE), ("6-node", SIX_NODE)):
                if label == "6-node" and not (closure == CONTROL_CLOSURE and w == CONTROL_W):
                    continue
                res = residue(betas, closure, w, nodes, DX_REF)
                if res["ok"] and res["residue"] is not None:
                    for h in nodes:
                        consumed.add((closure, w, h, DX_REF))
                    br = res["bracket"]
                    table.append(
                        {
                            "closure": closure,
                            "w": w,
                            "label": label,
                            "nodes": nodes,
                            "res": res,
                        }
                    )
                else:
                    too_weak.append((closure, w, label, res))
    lines.append("## Residue per width")
    lines.append("")
    lines.append(
        "| closure | W [mm] | node basis | nodes [mm] | central [rad/m] | beta(H = "
        + num(REF_H)
        + ") [rad/m] | residue [rad/m] | bracket [rad/m] | bracket width [rad/m] | "
        + "bracket / \\|residue\\| [%] | admissible primary models |"
    )
    lines.append("|---|---:|---|---|---:|---:|---:|---|---:|---:|---|")
    for row in table:
        res = row["res"]
        br = res["bracket"]
        br_txt = f"{num(br[0])} .. {num(br[1])}" if br else "-"
        bw = res["bracket_width"]
        br_pct = num(100.0 * bw / abs(res["residue"])) if (bw is not None and res["residue"]) else "-"
        lines.append(
            f"| `{row['closure']}` | {num(row['w'])} | {row['label']} | "
            f"{', '.join(num(h) for h in row['nodes'])} | {num(res['central'])} | {num(res['ref'])} | "
            f"{num(res['residue'])} | {br_txt} | {num(bw) if bw is not None else '-'} | "
            f"{br_pct} | {res['n_bracket']} |"
        )
    lines.append("")
    if too_weak:
        lines.append("Not listed above (no residue exists):")
        lines.append("")
        for closure, w, label, res in too_weak:
            if res["ok"]:
                why = (
                    "central is None - all "
                    f"{len(AI.PRIMARY_MODELS) - 1} admissible primary models refused"
                )
                reasons = "; ".join(f"{lbl}: {why_txt or 'refused'}" for lbl, why_txt in res["refused"])
                if reasons:
                    why = why + " (" + reasons + ")"
            else:
                why = res["reason"]
            lines.append(f"- `{closure}` / W = {num(w)} mm / {label}: {why}")
        lines.append("")

    lines.append("## Is the residue constant in width?")
    lines.append("")
    for closure in AI.CLOSURES:
        sel = [r for r in table if r["closure"] == closure and r["label"] == "3-node"]
        if not sel:
            lines.append(f"`{closure}`: no width yields a 3-node residue, so constancy cannot be tested.")
            lines.append("")
            continue
        res_vals = [r["res"]["residue"] for r in sel]
        spread = max(res_vals) - min(res_vals)
        signs = sorted({"positive" if v > 0 else ("negative" if v < 0 else "zero") for v in res_vals})
        lines.append(
            f"`{closure}`: 3-node residue over W = "
            + ", ".join(f"{num(r['w'])} mm -> {num(r['res']['residue'])}" for r in sel)
            + f" rad/m; spread = {num(spread)} rad/m; sign(s) = {', '.join(signs)}."
        )
        lines.append("")
    six = [r for r in table if r["label"] == "6-node"]
    three_ctrl = [
        r for r in table if r["label"] == "3-node" and r["closure"] == CONTROL_CLOSURE and r["w"] == CONTROL_W
    ]
    if six and three_ctrl:
        lines.append(
            f"Node-set sensitivity at `{CONTROL_CLOSURE}` / W = {num(CONTROL_W)} mm: 3-node residue "
            f"{num(three_ctrl[0]['res']['residue'])} rad/m vs 6-node residue {num(six[0]['res']['residue'])} "
            f"rad/m (difference {num(six[0]['res']['residue'] - three_ctrl[0]['res']['residue'])} rad/m) - "
            "widening the H basis is a second, independent width, not a substitute for one."
        )
        lines.append("")
    open_signs = {
        ("positive" if r["res"]["residue"] > 0 else ("negative" if r["res"]["residue"] < 0 else "zero"))
        for r in table
        if r["closure"] == "open"
    }
    pec_signs = {
        ("positive" if r["res"]["residue"] > 0 else ("negative" if r["res"]["residue"] < 0 else "zero"))
        for r in table
        if r["closure"] == "pec_box"
    }
    shared = bool(open_signs & pec_signs)
    lines.append("## Do the closures share the residue sign?")
    lines.append("")
    lines.append(
        f"`open`: {', '.join(sorted(open_signs)) or 'no value'}; `pec_box`: "
        f"{', '.join(sorted(pec_signs)) or 'no value'} -> the closures "
        + ("share at least one sign." if shared else "do NOT share a sign.")
    )
    lines.append("")
    lines.append("## Bracket width versus residue spread, per closure")
    lines.append("")
    for closure in AI.CLOSURES:
        sel = [r for r in table if r["closure"] == closure]
        if not sel:
            lines.append(
                f"`{closure}`: no residue exists at any width, so there is no bracket to compare a spread with."
            )
            lines.append("")
            continue
        widths = sorted({r["w"] for r in sel})
        bws = [r["res"]["bracket_width"] for r in sel if r["res"]["bracket_width"] is not None]
        largest_bw = max(bws) if bws else None
        big_row = max(
            sel,
            key=lambda r: r["res"]["bracket_width"] if r["res"]["bracket_width"] is not None else -1.0,
        )
        res_vals = [r["res"]["residue"] for r in sel]
        spread = max(res_vals) - min(res_vals)
        if largest_bw:
            ratio_val = spread / largest_bw
            ratio_txt = sig(ratio_val)
        else:
            ratio_val = None
            ratio_txt = "not defined (no bracket)"
        lines.append(
            f"`{closure}`: {len(sel)} contributing row(s) over W = "
            + ", ".join(f"{num(w)} mm" for w in widths)
            + f". Largest bracket among those rows: {num(largest_bw)} rad/m (`{big_row['label']}` at "
            f"W = {num(big_row['w'])} mm). The residue spans {num(min(res_vals))} .. {num(max(res_vals))} "
            f"rad/m across those widths, a spread of {num(spread)} rad/m; spread / largest bracket = "
            f"{ratio_txt}."
        )
        lines.append(
            f"The width-variation of the residue ({num(spread)} rad/m) is "
            + (
                "larger than that bracket, so it is real and not numerical noise of the extrapolation."
                if (ratio_val is not None and ratio_val > 1.0)
                else "not larger than that bracket, so on this evidence it cannot be separated from the "
                "numerical uncertainty of the extrapolation."
            )
        )
        lines.append("")
    return ("\n".join(lines) + "\n"), consumed, {"ctrl": ctrl, "table": table, "weak": too_weak}


# --------------------------------------------------------------------------- C

GAP_XCHECK = {
    (25.6, 16.0): 0.3059946309766701,
    (19.2, 16.0): 1.263707,
    (16.0, 16.0): 2.660310,
    (12.8, 16.0): 5.793385,
}


def section_gap(data):
    betas = data["betas"]
    consumed = set()
    rows = []
    for (closure, w, h, dx) in sorted(betas):
        if closure != "open":
            continue
        if ("pec_box", w, h, dx) not in betas:
            continue
        b_open = betas[("open", w, h, dx)]
        b_pec = betas[("pec_box", w, h, dx)]
        gap = b_open - b_pec
        rows.append(
            {
                "w": w,
                "h": h,
                "dx": dx,
                "open": b_open,
                "pec": b_pec,
                "gap": gap,
                "pct": 100.0 * gap / b_pec,
            }
        )
        consumed.add(("open", w, h, dx))
        consumed.add(("pec_box", w, h, dx))
    rows.sort(key=lambda r: (r["h"], r["w"], r["dx"]))
    lines = []
    lines.append("## Closure gap (open - pec_box) per shared record")
    lines.append("")
    lines.append(
        "Only (W, H, dx) triples present for BOTH closures at the substrate eps_r appear. "
        "gap = beta(open) - beta(pec_box); gap/pec [%] divides by beta(pec_box)."
    )
    lines.append("")
    lines.append(
        "| W [mm] | H [mm] | dx [mm] | beta(open) [rad/m] | beta(pec_box) [rad/m] | gap [rad/m] | "
        "gap/pec [%] |"
    )
    lines.append("|---:|---:|---:|---:|---:|---:|---:|")
    for r in rows:
        lines.append(
            f"| {num(r['w'])} | {num(r['h'])} | {num(r['dx'])} | {num(r['open'])} | {num(r['pec'])} | "
            f"{num(r['gap'])} | {num(r['pct'])} |"
        )
    lines.append("")
    if rows:
        big = max(rows, key=lambda r: r["gap"])
        small = min(rows, key=lambda r: r["gap"])
        lines.append(
            f"Largest gap (worst agreement, narrowest structure): W = {num(big['w'])} mm, "
            f"H = {num(big['h'])} mm, dx = {num(big['dx'])} mm -> "
            f"gap = {num(big['gap'])} rad/m ({num(big['pct'])}% of beta(pec_box))."
        )
        lines.append(
            f"Smallest gap (best agreement): W = {num(small['w'])} mm, H = {num(small['h'])} mm, "
            f"dx = {num(small['dx'])} mm -> "
            f"gap = {num(small['gap'])} rad/m ({num(small['pct'])}% of beta(pec_box))."
        )
        neg = [r for r in rows if r["gap"] < 0]
        lines.append(
            "Records with a negative gap (open below pec_box): "
            + (", ".join(f"W = {num(r['w'])}/H = {num(r['h'])}/dx = {num(r['dx'])}" for r in neg) if neg else "none")
            + "."
        )
        lines.append("")

    lines.append("## Does the gap shrink monotonically with width?")
    lines.append("")
    lines.append("Sequences are per (H, dx) over increasing W; 'monotone' means the gap decreases at every step.")
    lines.append("")
    groups = {}
    for r in rows:
        groups.setdefault((r["h"], r["dx"]), []).append(r)
    seq_lines = []
    for key in sorted(groups):
        sel = sorted(groups[key], key=lambda r: r["w"])
        if len(sel) < 2:
            seq_lines.append(
                f"- H = {num(key[0])} mm, dx = {num(key[1])} mm: single width (W = {num(sel[0]['w'])} mm, "
                f"gap = {num(sel[0]['gap'])} rad/m), no width ordering to test."
            )
            continue
        gaps = [r["gap"] for r in sel]
        mono = all(b < a for a, b in zip(gaps, gaps[1:]))
        seq = " -> ".join(f"{num(r['w'])} mm: {sig(r['gap'], 6)}" for r in sel)
        seq_lines.append(
            f"- H = {num(key[0])} mm, dx = {num(key[1])} mm: {seq}"
            + (" (monotone decreasing in W)" if mono else " (NOT monotone in W)")
        )
    lines.extend(seq_lines)
    lines.append("")

    lines.append("## Mesh sensitivity of the gap")
    lines.append("")
    lines.append(
        "One row per (W, H) that has BOTH closures at two or more distinct dx spacings, coarse to fine "
        "over adjacent spacings. shift = gap(fine) - gap(coarse); shift/gap(coarse) [%] divides the "
        "shift by the coarse-spacing gap."
    )
    lines.append("")
    lines.append(
        "| W [mm] | H [mm] | dx coarse [mm] | dx fine [mm] | gap(coarse) [rad/m] | gap(fine) [rad/m] | "
        "shift [rad/m] | shift/gap(coarse) [%] |"
    )
    lines.append("|---:|---:|---:|---:|---:|---:|---:|---:|")
    by_box = {}
    for r in rows:
        by_box.setdefault((r["w"], r["h"]), {})[r["dx"]] = r
    mesh_rows = []
    for (w, h) in sorted(by_box, key=lambda k: (k[1], k[0])):
        dxs = sorted(by_box[(w, h)])
        for i in range(len(dxs) - 1, 0, -1):
            coarse, fine = dxs[i], dxs[i - 1]
            rc = by_box[(w, h)][coarse]
            rf = by_box[(w, h)][fine]
            shift = rf["gap"] - rc["gap"]
            d_open = betas[("open", w, h, fine)] - betas[("open", w, h, coarse)]
            d_pec = betas[("pec_box", w, h, fine)] - betas[("pec_box", w, h, coarse)]
            expect = d_open - d_pec
            if abs(shift - expect) > 1e-9:
                msg = (
                    "MESH-SENSITIVITY IDENTITY FAILED at W = "
                    + num(w)
                    + " mm, H = "
                    + num(h)
                    + " mm, dx "
                    + num(coarse)
                    + " -> "
                    + num(fine)
                    + " mm: shift = "
                    + num(shift)
                    + " rad/m but Delta-beta(open) - Delta-beta(pec_box) = "
                    + num(expect)
                    + " rad/m (|diff| = "
                    + num(abs(shift - expect))
                    + " > 1e-9). The gap difference must equal the difference of the two mesh "
                    "corrections, so closure_gap.md is withheld."
                )
                print(msg, file=sys.stderr)
                raise SystemExit(3)
            mesh_rows.append(
                {
                    "w": w,
                    "h": h,
                    "coarse": coarse,
                    "fine": fine,
                    "gap_c": rc["gap"],
                    "gap_f": rf["gap"],
                    "shift": shift,
                    "rel_pct": (100.0 * shift / rc["gap"]) if rc["gap"] else None,
                }
            )
    for r in mesh_rows:
        rel = num(r["rel_pct"]) if r["rel_pct"] is not None else "-"
        lines.append(
            f"| {num(r['w'])} | {num(r['h'])} | {num(r['coarse'])} | {num(r['fine'])} | "
            f"{num(r['gap_c'])} | {num(r['gap_f'])} | {num(r['shift'])} | {rel} |"
        )
    lines.append("")
    if mesh_rows:
        lines.append("## What the mesh sensitivity of the gap means")
        lines.append("")
        boxes_with_two = len({(r["w"], r["h"]) for r in mesh_rows})
        lines.append(
            "The hard assertion built into the table above - shift == Delta-beta(open) - "
            "Delta-beta(pec_box) at the same (W, H) to within 1e-9 rad/m - passed at every box listed, "
            "as it must by construction: the gap difference IS the difference of the two mesh "
            f"corrections. Across the {boxes_with_two} box(es) with two or more spacings "
            f"({len(mesh_rows)} spacing step(s)) the shift is therefore "
            "the closure-dependence of the mesh correction, i.e. the gap only PARTIALLY cancels the "
            "mesh error: whatever the two closures share in their refinement correction cancels in "
            "open - pec_box, whatever they do not share survives as this shift."
        )
        lines.append("")
        lines.append(
            "Relative shifts, in table order: "
            + "; ".join(
                f"W = {num(r['w'])}/H = {num(r['h'])} mm ({num(r['coarse'])} -> {num(r['fine'])} mm): "
                + (sig(r["rel_pct"]) + "%" if r["rel_pct"] is not None else "not defined")
                for r in mesh_rows
            )
            + "."
        )
        lines.append("")
        for (h, coarse_g, fine_g) in sorted(
            {(r["h"], r["coarse"], r["fine"]) for r in mesh_rows}, reverse=True
        ):
            sel_g = sorted(
                [r for r in mesh_rows if (r["h"], r["coarse"], r["fine"]) == (h, coarse_g, fine_g)],
                key=lambda r: r["w"],
            )
            seq = " -> ".join(
                f"W = {num(r['w'])} mm: "
                + (sig(r["rel_pct"]) + "%" if r["rel_pct"] is not None else "not defined")
                for r in sel_g
            )
            label = f"- At H = {num(h)} mm, step {num(coarse_g)} -> {num(fine_g)} mm: {seq}"
            if len(sel_g) < 2:
                lines.append(label + " (single box, so there is no W ordering to test).")
                continue
            vals = [r["rel_pct"] for r in sel_g]
            if any(v is None for v in vals):
                trend = "NOT monotone in W (undefined value present)"
            elif all(b < a for a, b in zip(vals, vals[1:])):
                trend = "monotone decreasing in W"
            elif all(b > a for a, b in zip(vals, vals[1:])):
                trend = "monotone increasing in W"
            else:
                trend = "NOT monotone in W"
            lines.append(label + f" ({trend}).")
        lines.append("")
        tiny = [r for r in mesh_rows if abs(r["shift"]) < 1e-9]
        if tiny:
            lines.append(
                f"For {len(tiny)} row(s) the shift itself is at the level of the 1e-9 rad/m tolerance - "
                + ", ".join(
                    f"W = {num(r['w'])}/H = {num(r['h'])} mm ({num(r['coarse'])} -> "
                    f"{num(r['fine'])} mm)"
                    for r in tiny
                )
                + " - the coarse gap there is already ~1e-10 rad/m, so the relative shift is a "
                "divide-by-near-zero artefact carrying no information; only the absolute shift "
                "should be read."
            )
            lines.append("")
        single_boxes = sorted(
            [
                (w, h, sorted(dxs))
                for (w, h), dxs in by_box.items()
                if len(dxs) == 1
            ],
            key=lambda t: (t[0], t[1]),
        )
        if single_boxes:
            big_single = max(single_boxes, key=lambda t: (t[0], t[1]))
            modal_h = Counter(r["h"] for r in mesh_rows).most_common(1)[0][0]
            lines.append(
                f"Where only one spacing exists the gap's mesh sensitivity is UNMEASURED. That is the "
                f"case for {len(single_boxes)} box(es), including the largest one, W = "
                f"{num(big_single[0])} mm / H = {num(big_single[1])} mm (dx = "
                f"{num(big_single[2][0])} mm only): no second spacing exists there, so no shift can be "
                f"measured, and its mesh sensitivity must not be inferred from the H = {num(modal_h)} mm "
                "relative shifts above."
            )
            lines.append("")
    lines.append("## Cross-checks against the briefing")
    lines.append("")
    lines.append("Comparisons use abs tolerance 1e-6 rad/m because the briefing quotes some values to fewer digits.")
    lines.append("")
    for (w, h), target in sorted(GAP_XCHECK.items(), key=lambda kv: kv[0]):
        got = [
            r["gap"]
            for r in rows
            if r["w"] == w and r["h"] == h and abs(r["dx"] - DX_REF) < 1e-12
        ]
        if not got:
            lines.append(f"- W = {num(w)} mm, H = {num(h)} mm, dx = {num(DX_REF)} mm: no shared record.")
            continue
        ok = abs(got[0] - target) <= 1e-6
        lines.append(
            f"- W = {num(w)} mm, H = {num(h)} mm, dx = {num(DX_REF)} mm: computed {num(got[0])} rad/m vs "
            f"briefing {num(target)} rad/m -> {'match' if ok else 'DIFFERS'}."
        )
    lines.append("")
    return "\n".join(lines) + "\n", consumed, {"rows": rows}


# -------------------------------------------------------------------------- main


def main():
    data = load()
    body_a, consumed_a, verdicts, n_rows = section_mesh(data)
    body_b, consumed_b, dh = section_dh(data)
    body_c, consumed_c, gap = section_gap(data)

    method_a = (
        "one row per adjacent spacing pair of every width's dx ladder at a fixed (closure, H); "
        "Delta = beta(fine) - beta(coarse); per step the spread is max - min of Delta over the widths "
        "sharing that step at that H; the spread is compared with ROUTE_SEPARATION = "
        + num(ROUTE_SEPARATION) + " rad/m and DIRECT_HALF_WIDTH = " + num(DIRECT_HALF_WIDTH)
        + " rad/m: exceeding both reads NOT supported, exceeding one reads MARGINAL, within both reads "
        "supported at that step, and a two-width spread is never called decisive."
    )
    method_b = (
        "residue = tail_summary central - beta(H = " + num(REF_H) + " mm) on the imported node basis, "
        "dx = " + num(DX_REF) + " mm; bracket = min..max of the admissible primary model limits "
        "(Aitken excluded) is reported as the quantity itself, because the v2 script defines no "
        "criterion to test it against; bracket / |residue| [%] divides it by the residue magnitude; "
        "control = 6-node residue at `" + CONTROL_CLOSURE + "` / "
        "W = " + num(CONTROL_W) + " mm must equal " + num(CONTROL_RESIDUE) + " bit-identically."
    )
    method_c = (
        "every (W, H, dx) record present for both closures at the substrate eps_r; gap = beta(open) - "
        "beta(pec_box); rows sorted by H, then W, then dx; the width sequence of the gap is tested per "
        "(H, dx); a second table compares the gap across spacings per (W, H) and asserts to 1e-9 rad/m "
        "that shift == Delta-beta(open) - Delta-beta(pec_box)."
    )

    text_a = header("Mesh refinement vs width", method_a, data, consumed_a) + "\n" + body_a
    text_b = header("Delta-h residue vs width", method_b, data, consumed_b) + "\n" + body_b
    text_c = header("Closure gap (open vs pec_box)", method_c, data, consumed_c) + "\n" + body_c

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "mesh_vs_width.md").write_text(text_a, encoding="utf-8")
    (OUT_DIR / "dh_vs_width.md").write_text(text_b, encoding="utf-8")
    (OUT_DIR / "closure_gap.md").write_text(text_c, encoding="utf-8")

    print(f"files on disk            : {data['n_files']}")
    print(f"status=ok / skipped_budget / error : {data['n_ok']} / {data['n_skipped_budget']} / {data['n_error']}")
    print(f"substrate eps_r          : {num(data['substrate'])} (counts: " + ", ".join(f"{num(e)}:{c}" for e, c in sorted(data['eps_counts'].items())) + ")")
    print(f"records consumed A/B/C   : {len(consumed_a)} / {len(consumed_b)} / {len(consumed_c)}; mesh rows: {n_rows}")
    for v in verdicts:
        print(
            f"mesh {v['closure']:>7} H={num(v['H'])} {num(v['coarse'])}->{num(v['fine'])}: "
            f"spread={num(v['spread'])} mean_abs={num(v['mean_abs'])} "
            f"spread/beta={sig(v['spread_rel'])}% r_route={sig(v['r_route'], 6)} "
            f"r_direct={sig(v['r_direct'], 6)} n={v['n']} {v['verdict']}"
        )
    print(f"control residue (6-node) : {num(dh['ctrl']['residue'])} == {num(CONTROL_RESIDUE)} PASS")
    for row in dh["table"]:
        print(
            f"residue {row['closure']:>7} W={num(row['w']):>6} {row['label']}: "
            f"{num(row['res']['residue'])} bracket_width="
            f"{num(row['res']['bracket_width']) if row['res']['bracket_width'] is not None else 'None'}"
            f" bracket/residue_pct="
            f"{sig(100.0 * row['res']['bracket_width'] / abs(row['res']['residue'])) if (row['res']['bracket_width'] is not None and row['res']['residue']) else 'None'}"
        )
    if gap["rows"]:
        big = max(gap["rows"], key=lambda r: r["gap"])
        print(
            f"gap rows                 : {len(gap['rows'])}; largest W={num(big['w'])} H={num(big['h'])} "
            f"dx={num(big['dx'])} gap={num(big['gap'])}"
        )
    for name in ("mesh_vs_width.md", "dh_vs_width.md", "closure_gap.md"):
        p = OUT_DIR / name
        print(f"wrote {p} ({p.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
