#!/usr/bin/env python3
"""campaign_b_refit.py -- Campaign B eps_eff, regenerated from the nine run logs.

WHY THIS FILE IS THIS SHORT
---------------------------
Its only reason to exist is that one table in a provenance document has to be
regenerable, and a reader must be able to see, in full, that every number in it
descends from a line in a committed run.log.  An earlier revision ran to ~490
lines and destroyed exactly that: its config column mixed values read from
MANIFEST.json with values INFERRED from ny (marked only with '*'), and it
carried a boxstudy y-grid identity validator (ny = 2*n_pml + n_strip + 2*n_clean)
that answered a geometry question this script was never asked.  Both are gone.
An inferred count in a column that means "as recorded" cannot be told apart from
a fabricated one, so an absent key now prints "-" and stays absent.

WHAT IT DOES
------------
Reads the nine committed run.log files, takes the beta each one printed and the
analysis frequency each one declares, squares once, prints two tables.  Every
Campaign B dump was staged in the git-ignored temp/box_width/ and then deleted,
so NO RAW ARRAY SURVIVES and beta is not re-derivable from committed data: this
table is a NORMALISATION of a logged number, not a measurement, hence the label
LOG_REPORTED_CONFIG_NORMALISED.  Nothing is fitted -- the name "refit" is the
dispatcher's, kept only for continuity.

    eps_eff = (beta * C0 / (2*pi*f0))**2              emfit/studies.py:4495

loss_fit (n_wave=1) and loss_fit_two (n_wave=2) are carried side by side because
their difference is part of what has to be reported, not something this script
resolves.  The control is printed alone and never gated: it re-derives
eps_eff = 4.4317 against a configured eps_r of 4.4, a ~+7200 ppm offset that is
an OBSERVATION, not a tolerance to be set wide enough to admit it.  Exit 0 when
all nine logs parse and their eps_eff still matches EXPECTED; exit 1 otherwise.
"""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

# emfit/materials.py:77
C0 = 299792458.0

# Exact directory names, on purpose: the FAILED first mesh attempt (T225631Z)
# carries the same variant name as the producing run, so nothing is a glob.
SWEEP = (
    ("stripw-8", "20261127T162959Z-box3d-stripw-8"),
    ("stripw-16", "20261127T165558Z-box3d-stripw-16"),
    ("stripw-24", "20261127T172728Z-box3d-stripw-24"),
    ("stripw-12-pml12", "20261127T180218Z-box3d-stripw-12-pml12"),
    ("stripw-12-nc24", "20261127T190246Z-box3d-stripw-12-nc24"),
    ("stripw-12-nc30", "20261127T193316Z-box3d-stripw-12-nc30"),
    ("pec-sidewall-nc18", "20261127T220932Z-box3d-pec-sidewall-nc18"),
    ("mesh-k12-nc18", "20261127T231239Z-box3d-mesh-k12-nc18"),
)
CONTROL = ("homog-fill-box60 (ctrl)", "20261127T105915Z-box3d-homog-fill-box60")

# What the nine logs must still yield: eps_eff to 9 decimals, (n_wave=1, n_wave=2).
EXPECTED = {
    "stripw-8": (1.016189178, 1.016129001),
    "stripw-16": (1.015460106, 1.015389420),
    "stripw-24": (1.015055584, 1.014979871),
    "stripw-12-pml12": (1.013240025, 1.013248777),
    "stripw-12-nc24": (1.007556131, 1.007500933),
    "stripw-12-nc30": (1.005229594, 1.005180509),
    "pec-sidewall-nc18": (1.001944719, 1.001967459),
    "mesh-k12-nc18": (1.015273382, 1.015203020),
    "homog-fill-box60 (ctrl)": (4.431726907, 4.431609111),
}

# f0 is label-padded on the banner: the exact value lives in the parentheses.
RE_BANNER = re.compile(r"^f0\s*=\s*([0-9.]+)\s*GHz\s*\(\s*([0-9.]+)\s*Hz", re.M)
# The tone line is indented by two spaces, so startswith("tone:") finds nothing.
RE_TONE = re.compile(r"\|df\|/f=\s*([0-9][0-9.eE+\-]*)")
RE_BETA = re.compile(r"(?:[,(]|\s)beta=([0-9eE.+\-]+)")
MARK_ONE, MARK_TWO = "loss_fit=LineFit(", "loss_fit_two=LineFit("

WIDTHS = (24, 5, 5, 7, 5, 4, 18, 11, 18, 11, 9)
HEAD = ("run", "strip", "pml", "n_clean", "ny", "nz", "beta (n_wave=1)",
        "eps_eff (n_wave=1)", "beta (n_wave=2)", "eps_eff (n_wave=2)",
        "d_eps_ppm")


def line(cells: tuple[str, ...]) -> str:
    """One table row; widths are shared with HEAD so the columns always agree."""
    return "| " + " | ".join(
        c.ljust(w) if i == 0 else c.rjust(w)
        for i, (c, w) in enumerate(zip(cells, WIDTHS))) + " |"


def banner_hz(text: str) -> float:
    """f0 in Hz, from the parenthesised exact value on the banner line."""
    hits = [(float(g), float(h)) for g, h in RE_BANNER.findall(text)]
    if not hits:
        raise ValueError("no 'f0 = ... GHz   (... Hz' banner line")
    for ghz, hz in hits:
        if abs(hz - ghz * 1e9) > 1e-6 * hz or abs(hz - hits[0][1]) > 1e-9 * hz:
            raise ValueError("banner is inconsistent: %g GHz / %g Hz" % (ghz, hz))
    return hits[0][1]


def tone_df(text: str) -> float:
    """|df|/f of the dumped plane against the analysis bin, as printed."""
    vals = [float(x) for x in RE_TONE.findall(text)]
    if not vals:
        raise ValueError("no '  tone: ... |df|/f=' line")
    return max(vals)


def betas(text: str) -> tuple[float, float]:
    """(beta of loss_fit, beta of loss_fit_two), each from its own record.

    Each record is ~450 chars of LineFit arguments.  Exactly one of each marker
    must be present; two, none, or a non-finite beta is refused, never guessed.
    """
    n1, n2 = text.count(MARK_ONE), text.count(MARK_TWO)
    if n1 != 1 or n2 != 1:
        raise ValueError("loss_fit=LineFit( x%d, loss_fit_two=LineFit( x%d, "
                         "expected exactly 1 of each" % (n1, n2))

    def grab(start: int, stop: int, which: str) -> float:
        m = RE_BETA.search(text, start, min(stop, len(text)))
        if m is None:
            raise ValueError("no beta= inside the %s record" % which)
        val = float(m.group(1))
        if not math.isfinite(val) or val <= 0.0:
            raise ValueError("%s beta is not finite and positive (%r)"
                             % (which, val))
        return val

    i1, i2 = text.index(MARK_ONE), text.index(MARK_TWO)
    if i1 < i2:
        return (grab(i1, i2, "loss_fit"),
                grab(i2, i2 + 1500, "loss_fit_two"))
    return (grab(i1, i1 + 1500, "loss_fit"), grab(i2, i1, "loss_fit_two"))


def read_run(solves: Path, label: str, dirname: str) -> dict[str, object]:
    """Everything the tables need, from that run's own two committed files."""
    cfg = json.loads((solves / dirname / "MANIFEST.json").read_text("utf-8"))
    text = (solves / dirname / "run.log").read_text("utf-8", errors="replace")
    cfg, f0, (b1, b2) = cfg["config"], banner_hz(text), betas(text)
    k = C0 / (2.0 * math.pi * f0)  # 1/lambda0; f0 enters eps_eff here only
    return {"run": label, "strip": cfg.get("strip_cells", cfg.get("n_strip")),
            "pml": cfg.get("n_pml"), "n_clean": cfg.get("n_clean"),
            "ny": cfg.get("ny"), "nz": cfg.get("nz"), "eps_r": cfg.get("eps_r"),
            "f0": f0, "df": tone_df(text), "b1": b1, "b2": b2,
            "eps1": (b1 * k) ** 2, "eps2": (b2 * k) ** 2}


def cells(r: dict[str, object]) -> tuple[str, ...]:
    """A table row. A count the manifest does not record prints '-', no guess."""
    e1, e2 = float(r["eps1"]), float(r["eps2"])
    return (str(r["run"]),) + tuple(
        "-" if r[k] is None else "%g" % r[k]
        for k in ("strip", "pml", "n_clean", "ny", "nz")) + (
        repr(r["b1"]), "%.9f" % e1, repr(r["b2"]), "%.9f" % e2,
        "%+.2f" % (1e6 * (e2 - e1) / e1))


def _self_check(recs: list[dict[str, object]]) -> int:
    """Prove the numbers came out of the files and not out of this script."""
    bad = []
    for r in recs:
        got = "%.9f %.9f" % (r["eps1"], r["eps2"])
        exp = "%.9f %.9f" % EXPECTED[str(r["run"])]
        if got != exp:
            bad.append("  %-24s got %s   expected %s" % (r["run"], got, exp))
    if not bad:
        return 0
    print("SELF-CHECK FAILED -- eps_eff no longer matches what these nine logs")
    print("are recorded as yielding. Either the logs changed or the parser broke:")
    print("\n".join(bad))
    print("Do NOT update EXPECTED to match this output: editing it retires the")
    print("only check that a printed eps_eff descends from a beta in the file.")
    return 1


def main(argv: list[str]) -> int:
    solves = Path(__file__).resolve().parents[3] / "solves"
    args = argv[1:]
    for i, a in enumerate(args):
        if a.startswith("--solves-root="):
            solves = Path(a.split("=", 1)[1])
        elif a == "--solves-root" and i + 1 < len(args):
            solves = Path(args[i + 1])

    recs, failed = [], []
    for label, dirname in SWEEP + (CONTROL,):
        try:
            recs.append(read_run(solves, label, dirname))
        except (OSError, ValueError, KeyError) as exc:
            failed.append("  %-24s %s: %s" % (label, dirname, exc))
    if failed:
        print("REFUSING TO PRINT A TABLE -- %d of 9 logs did not yield what they"
              " must:\n%s" % (len(failed), "\n".join(failed)))
        return 1

    sweep, ctrl, f0 = recs[:-1], recs[-1], float(recs[0]["f0"])
    eps_r, rc = float(ctrl["eps_r"]), _self_check(recs)
    same_f0 = len({r["f0"] for r in recs}) == 1
    dev = [1e6 * (float(ctrl[k]) - eps_r) / eps_r for k in ("eps1", "eps2")]

    print("""campaign_b_refit.py -- Campaign B eps_eff, from the nine run logs
c0 = 299792458.0 m/s  # emfit/materials.py:77
f0 = %.6f Hz  (%.6f GHz), parsed from every banner: %d/%d logs agree exactly
k0 = %.13f rad/m
LOG_REPORTED_CONFIG_NORMALISED
No raw array survives for any Campaign B run, so beta is not re-derivable from
committed data: this table is a normalisation of a logged number, not a
measurement of eps_eff.

TABLE A -- the eight sweep runs, in campaign order (eps_r = 1.0)
          eps_eff = (beta*c0/(2*pi*f0))**2 ; d_eps_ppm = 1e6*(eps2-eps1)/eps1"""
          % (f0, f0 / 1e9, len(recs) if same_f0 else 0, len(recs),
             2.0 * math.pi * f0 / C0))
    print(line(HEAD))
    for r in sweep:
        print(line(cells(r)))

    print("\nTABLE B -- homogeneous fill control, NOT PART OF THE CLEARANCE SWEEP")
    print(line(HEAD))
    print(line(cells(ctrl)))
    print("""OBSERVATION: its re-derived eps_eff sits %+.1f ppm (n_wave=1) and %+.1f ppm
             (n_wave=2) above the configured eps_r = %g.  Printed, not gated: a
             %d ppm offset is the control's finding, and no tolerance here is
             set wide to admit it.""" % (dev[0], dev[1], eps_r, round(dev[0])))

    print("\nEXCESS OVER UNITY -- eps_r = 1.0 for all eight: 1e6*(eps_eff - 1)")
    for r in sweep:
        print("  %-22s %+8.0f ppm (n_wave=1)   %+8.0f ppm (n_wave=2)"
              % (r["run"], 1e6 * (float(r["eps1"]) - 1.0),
                 1e6 * (float(r["eps2"]) - 1.0)))

    print("\nCHECKS")
    print("  f0 identical across all 9: %s" % ("yes" if same_f0 else "NO"))
    print("  |df|/f per run: " + ", ".join(
        "%s %.3e" % (r["run"], float(r["df"])) for r in recs))
    print("  parse: %d/%d logs yielded banner + tone + one loss_fit + one"
          " loss_fit_two" % (len(recs), len(EXPECTED)))
    print("  self-check: %s" % ("all nine eps_eff match their recorded values"
                                if rc == 0 else "FAILED, see above"))
    return 0 if (rc == 0 and same_f0) else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
