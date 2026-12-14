#!/usr/bin/env python3
"""Out-of-sample scoring of the B2 width fit  pct(dx 0.4 -> 0.2) = a + b/W  at H = 4.0.

POST-HOC re-derivation added 2026-12-14 to make an out-of-sample claim reproducible.
It consumes ONLY the committed artefact ``artifacts/mode_convergence_result_v2.json``;
it runs no solver, reads no case files and writes no JSON.  It is NOT part of the
frozen generation pipeline - that pipeline is ``analyse_convergence_v2.py`` -> the
JSON and ``analyse_second_width.py`` -> ``out/*.md``.  This script only writes
``out/oos_width_form.md`` plus a stdout summary.

What it does.  ``B2_mesh_vs_W.<closure>.measured_pct_04_to_02`` holds a measured
percent change per box width; the committed fit consumes every one of those widths.
Refitting on the FIRST k widths reproduces the situation in which the remaining
widths had not been measured yet, so predicting a later width from it is a genuine
out-of-sample prediction.  Two scorings are tabulated:

  T1  successive one-step-ahead: fit on the first k widths, predict width k+1
      (k = 3 predicts index 3, k = 4 predicts index 4).
  T2  same-target: fit on the first k widths, predict the LAST width (index 4),
      for k = 3 and k = 4.

The width list is DERIVED at run time from the measured keys (sorted numerically)
and asserted equal to ``fit_widths_mm``; it is never hard-coded here, so a newly
measured dx = 0.2 record joins the fit by itself.

Integrity check.  The fit on all of the consumed widths must reproduce the JSON's
own stored ``fit_a_plus_b_over_W`` triple (a, b, rms) to abs tolerance 1e-12.  The
expected numbers are READ from the JSON, never hard-coded, so this validates the
fitting code here against the committed artefact rather than against this file.

Deterministic: no clock, no RNG, no environment reads.
Usage (from the repo root):
    python3 tools/host/mode_convergence/oos_width_form.py
Exit status: 0 on success, 1 on any integrity failure.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
# this file is <repo>/tools/host/mode_convergence/oos_width_form.py
#   parents[0] = mode_convergence, [1] = host, [2] = tools, [3] = <repo>
REPO_ROOT = Path(__file__).resolve().parents[3]
INPUT_JSON = REPO_ROOT / "artifacts" / "mode_convergence_result_v2.json"
OUT_DIR = HERE / "out"
OUT_MD = OUT_DIR / "oos_width_form.md"

CLOSURES = ("open", "pec_box")
KS = (3, 4, 5)
TOL = 1e-12


class IntegrityError(RuntimeError):
    """A check against the committed artefact failed."""


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fnum(x) -> str:
    """Shortest round-trip text for a float (repr never loses bits)."""
    return repr(float(x))


def derive_widths(block: dict, closure: str):
    """Widths from the measured keys, sorted numerically; asserted equal to the stored list."""
    measured = block["measured_pct_04_to_02"]
    if not measured:
        raise IntegrityError(f"{closure}: measured_pct_04_to_02 is empty")
    pairs = sorted(((float(k), k, float(v)) for k, v in measured.items()), key=lambda t: t[0])
    widths = [p[0] for p in pairs]
    keys = [p[1] for p in pairs]
    values = [p[2] for p in pairs]
    if len(set(widths)) != len(widths):
        raise IntegrityError(f"{closure}: duplicate widths after numeric conversion: {widths}")
    stored = [float(w) for w in block["fit_widths_mm"]]
    if widths != stored:
        raise IntegrityError(
            f"{closure}: derived widths {widths} != fit_widths_mm {stored}"
        )
    return widths, keys, values


def fit_a_plus_b_over_W(widths, values):
    """Ordinary least squares for pct = a + b/W.  Returns (a, b, rms_pct_points)."""
    W = np.asarray(widths, dtype=float)
    y = np.asarray(values, dtype=float)
    X = np.column_stack([np.ones(W.size), 1.0 / W])
    coef, _residues, _rank, _sv = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ coef
    rms = float(np.sqrt(float(np.mean(resid * resid))))
    return float(coef[0]), float(coef[1]), rms


def predict(a: float, b: float, w: float) -> float:
    return a + b / w


def check_against_stored(closure: str, fit, stored: dict):
    """The full-width fit must reproduce the JSON's own stored triple."""
    a, b, rms = fit
    da = abs(a - float(stored["a"]))
    db = abs(b - float(stored["b"]))
    dr = abs(rms - float(stored["rms_pct_points"]))
    if max(da, db, dr) > TOL:
        raise IntegrityError(
            f"{closure}: full-width fit does not reproduce the stored fit_a_plus_b_over_W "
            f"within {TOL}: da={da!r} db={db!r} drms={dr!r} "
            f"(computed a={a!r} b={b!r} rms={rms!r}; stored a={stored['a']!r} "
            f"b={stored['b']!r} rms={stored['rms_pct_points']!r})"
        )
    return da, db, dr


def direction(seq) -> str:
    """Plain-language direction of a numeric sequence ('rises'/'falls'/'is flat, non-monotone')."""
    steps = [b - a for a, b in zip(seq, seq[1:])]
    if all(d > 0 for d in steps):
        return "rises at every added width"
    if all(d < 0 for d in steps):
        return "falls at every added width"
    if all(d == 0 for d in steps):
        return "is unchanged"
    return "is not monotone"


def build_report(doc: dict, digest: str) -> tuple[str, dict]:
    meta = doc["meta"]
    b2 = doc["B2_mesh_vs_W"]

    per = {}
    for closure in CLOSURES:
        block = b2[closure]
        widths, keys, values = derive_widths(block, closure)
        k_full = len(widths)
        if k_full not in KS:
            raise IntegrityError(
                f"{closure}: {k_full} widths consumed but this script tabulates k in {KS}"
            )
        fits = {k: fit_a_plus_b_over_W(widths[:k], values[:k]) for k in KS}
        tol_seen = check_against_stored(closure, fits[k_full], block["fit_a_plus_b_over_W"])

        t1 = []
        for k in (3, 4):
            a, b, _rms = fits[k]
            pred = predict(a, b, widths[k])
            t1.append(
                dict(
                    k=k,
                    fit_on=widths[:k],
                    target=widths[k],
                    measured=values[k],
                    pred=pred,
                    resid=values[k] - pred,
                )
            )
        t2 = []
        for k in (3, 4):
            a, b, _rms = fits[k]
            pred = predict(a, b, widths[-1])
            t2.append(
                dict(
                    k=k,
                    fit_on=widths[:k],
                    target=widths[-1],
                    measured=values[-1],
                    pred=pred,
                    resid=values[-1] - pred,
                )
            )

        residuals = block["residual_pct_points"]
        last_key = keys[-1]
        if last_key not in residuals:
            raise IntegrityError(f"{closure}: residual_pct_points has no entry for {last_key!r}")
        resid_last = float(residuals[last_key])
        absres = {float(w): abs(float(residuals[key])) for key, w in zip(keys, widths)}
        worst_w = max(absres, key=lambda w: absres[w])

        per[closure] = dict(
            widths=widths,
            keys=keys,
            values=values,
            fits=fits,
            t1=t1,
            t2=t2,
            resid_last=resid_last,
            rms_full=fits[k_full][2],
            worst_w=worst_w,
            worst_abs=absres[worst_w],
            tol_seen=tol_seen,
        )

    widths = per[CLOSURES[0]]["widths"]
    for closure in CLOSURES[1:]:
        if per[closure]["widths"] != widths:
            raise IntegrityError(
                f"closures disagree on the derived width list: "
                f"{per[CLOSURES[0]]['widths']} vs {per[closure]['widths']}"
            )

    lines = []
    lines.append("# Out-of-sample scoring of the B2 width fit: pct(dx 0.4 -> 0.2) = a + b/W, H = 4.0")
    lines.append("")
    lines.append("* input: `artifacts/mode_convergence_result_v2.json`")
    lines.append(f"* input sha256: `{digest}`")
    lines.append(f"* JSON `meta.n_records_on_disk`: **{meta['n_records_on_disk']}**")
    lines.append(f"* JSON `meta.n_records_ok`: **{meta['n_records_ok']}**")
    lines.append(f"* JSON `meta.n_grid_records`: **{meta['n_grid_records']}**")
    lines.append(f"* JSON `meta.n_records_skipped_budget`: **{meta['n_records_skipped_budget']}**")
    lines.append(f"* derived width list [mm]: **{', '.join(fnum(w) for w in widths)}**")
    lines.append(
        "* the width list is derived at run time from `measured_pct_04_to_02` "
        "(sorted by numeric value) and asserted equal to `fit_widths_mm`; no width "
        "appears as a constant in `oos_width_form.py`."
    )
    lines.append(
        "* `rms` and `resid` are percent points (pp) of the measured "
        "dx 0.4 -> 0.2 change; `resid = measured - pred` throughout."
    )
    lines.append("")
    lines.append("## Fit on the first k widths (in-sample)")
    lines.append("")
    lines.append("| closure | k | fit on [mm] | a | b | rms [pp] |")
    lines.append("|---|---:|---|---:|---:|---:|")
    for closure in CLOSURES:
        p = per[closure]
        for k in KS:
            a, b, rms = p["fits"][k]
            lines.append(
                f"| {closure} | {k} | {', '.join(fnum(w) for w in p['widths'][:k])} "
                f"| {fnum(a)} | {fnum(b)} | {fnum(rms)} |"
            )
    lines.append("")
    lines.append(
        "Integrity: the k = %d fit reproduces the JSON's stored `fit_a_plus_b_over_W` "
        "(a, b, rms) within %s abs; largest deviation seen: %s."
        % (
            len(widths),
            fnum(TOL),
            fnum(max(max(p["tol_seen"]) for p in per.values())),
        )
    )
    lines.append("")
    lines.append("## T1 - successive one-step-ahead")
    lines.append("")
    lines.append(
        "Fit on the first k widths, predict the (k+1)-th width, which the fit never saw."
    )
    lines.append("")
    lines.append("| closure | k | fit on [mm] | held-out W [mm] | measured [pp] | pred [pp] | resid [pp] |")
    lines.append("|---|---:|---|---:|---:|---:|---:|")
    for closure in CLOSURES:
        for row in per[closure]["t1"]:
            lines.append(
                f"| {closure} | {row['k']} | {', '.join(fnum(w) for w in row['fit_on'])} "
                f"| {fnum(row['target'])} | {fnum(row['measured'])} | {fnum(row['pred'])} "
                f"| {fnum(row['resid'])} |"
            )
    lines.append("")
    lines.append("## T2 - same target (the last consumed width)")
    lines.append("")
    lines.append(
        "Fit on the first k widths, predict the LAST width (index 4) from it, for k = 3 and k = 4."
    )
    lines.append("")
    lines.append("| closure | k | fit on [mm] | target W [mm] | measured [pp] | pred [pp] | resid [pp] |")
    lines.append("|---|---:|---|---:|---:|---:|---:|")
    for closure in CLOSURES:
        for row in per[closure]["t2"]:
            lines.append(
                f"| {closure} | {row['k']} | {', '.join(fnum(w) for w in row['fit_on'])} "
                f"| {fnum(row['target'])} | {fnum(row['measured'])} | {fnum(row['pred'])} "
                f"| {fnum(row['resid'])} |"
            )
    lines.append("")
    lines.append("## Residual at the widest consumed width vs the k = %d rms" % len(widths))
    lines.append("")
    lines.append(
        "`resid(W_last)` is read from the JSON's own `residual_pct_points` (%s); the rms is the "
        "k = %d in-sample rms above." % (fnum(widths[-1]), len(widths))
    )
    lines.append("")
    lines.append(
        "| closure | W_last [mm] | resid(W_last) [pp] | abs(resid(W_last)) [pp] "
        "| k=%d rms [pp] | abs(resid(W_last)) > rms | largest abs residual in the k=%d fit "
        "| that residual [pp] |" % (len(widths), len(widths))
    )
    lines.append("|---|---:|---:|---:|---:|---|---:|---:|")
    for closure in CLOSURES:
        p = per[closure]
        lines.append(
            f"| {closure} | {fnum(widths[-1])} | {fnum(p['resid_last'])} "
            f"| {fnum(abs(p['resid_last']))} | {fnum(p['rms_full'])} "
            f"| {'yes' if abs(p['resid_last']) > p['rms_full'] else 'no'} "
            f"| {fnum(p['worst_w'])} | {fnum(p['worst_abs'])} |"
        )
    lines.append("")

    # ---- 'What this shows': only what the numbers above say -------------------
    bullets = []
    rms_text = "; ".join(
        "%s rms %s -> %s -> %s pp for k = 3, 4, 5, i.e. it %s"
        % (
            closure,
            fnum(per[closure]["fits"][3][2]),
            fnum(per[closure]["fits"][4][2]),
            fnum(per[closure]["fits"][5][2]),
            direction([per[closure]["fits"][k][2] for k in KS]),
        )
        for closure in CLOSURES
    )
    bullets.append(
        "In-sample rms against k: " + rms_text + "."
    )

    bullets.append(
        "T2, the 4-width extrapolation against the 3-width one, at the same target "
        "W = %s mm: " % fnum(widths[-1])
        + "; ".join(
            "abs(resid) %s (k = 3) vs %s (k = 4) for %s, so the 4-width prediction "
            "%s" % (
                fnum(abs(per[c]["t2"][0]["resid"])),
                fnum(abs(per[c]["t2"][1]["resid"])),
                c,
                "is the closer of the two"
                if abs(per[c]["t2"][1]["resid"]) < abs(per[c]["t2"][0]["resid"])
                else ("is the farther of the two"
                      if abs(per[c]["t2"][1]["resid"]) > abs(per[c]["t2"][0]["resid"])
                      else "ties with the 3-width one"),
            )
            for c in CLOSURES
        )
        + "."
    )

    bullets.append(
        "resid at the widest consumed width W = %s mm vs the k = %d rms: " % (fnum(widths[-1]), len(widths))
        + "; ".join(
            "abs(%s) = %s vs rms %s for %s (%s the rms)"
            % (
                fnum(per[c]["resid_last"]),
                fnum(abs(per[c]["resid_last"])),
                fnum(per[c]["rms_full"]),
                c,
                "above" if abs(per[c]["resid_last"]) > per[c]["rms_full"] else "at or below",
            )
            for c in CLOSURES
        )
        + "."
    )

    bullets.append(
        "In the k = %d fit the largest abs residual sits at " % len(widths)
        + "; ".join(
            "W = %s mm for %s (abs %s, so the widest width %s the worst-described point for %s)"
            % (
                fnum(per[c]["worst_w"]),
                c,
                fnum(per[c]["worst_abs"]),
                "is" if per[c]["worst_w"] == widths[-1] else "is not",
                c,
            )
            for c in CLOSURES
        )
        + "."
    )

    bullets.append(
        "T1 at k = 4 and T2 at k = 4 are the same prediction of the same width "
        "(W = %s mm), so those two rows coincide; T1 at k = 3 predicts a different, nearer "
        "width (W = %s mm) than T2 at k = 3 (W = %s mm)."
        % (fnum(widths[-1]), fnum(widths[3]), fnum(widths[-1]))
    )

    lines.append("## What this shows")
    lines.append("")
    for b in bullets[:6]:
        lines.append("- " + b)
    lines.append("")

    return "\n".join(lines), per


def main() -> int:
    print(f"repo root (parents[3] of __file__): {REPO_ROOT}")
    print(f"input: {INPUT_JSON}")
    if not INPUT_JSON.is_file():
        print(f"OOS SUMMARY FAIL: missing input {INPUT_JSON}")
        return 1

    digest = sha256_of(INPUT_JSON)
    doc = json.loads(INPUT_JSON.read_text(encoding="utf-8"))
    print(f"input sha256: {digest}")

    try:
        report, per = build_report(doc, digest)
    except IntegrityError as exc:
        print(f"OOS SUMMARY FAIL: {exc}")
        return 1

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_text(report, encoding="utf-8")
    print(f"wrote: {OUT_MD}")

    for closure in CLOSURES:
        p = per[closure]
        print(
            f"[{closure}] widths={p['widths']} rms k=3/4/5="
            f"{p['fits'][3][2]!r}/{p['fits'][4][2]!r}/{p['fits'][5][2]!r}"
        )
        for row in p["t1"]:
            print(
                f"[{closure}] T1 k={row['k']} W={row['target']} measured={row['measured']!r} "
                f"pred={row['pred']!r} resid={row['resid']!r}"
            )
        for row in p["t2"]:
            print(
                f"[{closure}] T2 k={row['k']} W={row['target']} measured={row['measured']!r} "
                f"pred={row['pred']!r} resid={row['resid']!r}"
            )
        print(
            f"[{closure}] resid(W_last={p['widths'][-1]})={p['resid_last']!r} "
            f"k=5 rms={p['rms_full']!r}"
        )
    print("OOS SUMMARY OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
