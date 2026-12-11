#!/usr/bin/env python3
"""Read the Build A s21-plane sweep: one row per extraction column.

Each rung is an artefact of its own (run_s21_plane_sweep.sh passes --out
explicitly, because run_build_A.py names its output only from that flag):

    evidence/termination/build_A_50ohm_p<col>_plane.json

Two reference numbers make the columns comparable to what was already
recorded, and both are quoted, never recomputed here:

  * 0.245108            -- the two-wave fit's |Gamma| at alpha = 11.255 Np/m
                          IMPOSED (docs/design/voltage_integration_and_
                          reflection_2026-11-08.md:82,:90).  |s11| is divided
                          by it.  It is NOT the port -- the record's port
                          value is s11.magnitude = 0.32586326001662264, which
                          is the SAME fit at alpha = 0 (docs/design/upstream-
                          extraction-2026-11-08.md:96-117) -- so a column near
                          1.33x is the port sitting above the attenuation-
                          imposed fit, not a disagreement about |s11|.
  * 0.04390825210124855 -- gamma_plane.abs of the p51 ghost-wave artefact,
                          the same file this sweep writes for col 51.  That
                          documented fit is 5.58x larger, so a rung whose
                          ratio is far from 5.58 is a rung where the recorded
                          plane does not reproduce the documented figure.

Nothing here raises on missing data: an absent file or key prints MISSING; a
plane the record itself refuses to quote prints n/a in the |gamma_plane|
columns, with the record's own reason printed above the table -- a record that
publishes no reflection is not the same thing as a record that is missing.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ARTEFACT = "evidence/termination/build_A_50ohm_p{col}_plane.json"
COLS = (50, 51, 52, 53, 54)

# The denominator of the |s11|/ref column.  It is the two-wave fit with alpha
# imposed, not the port reflection: the two differ by 1.33x on this record and
# the difference is the imposed attenuation, not a defect in either number
# (see the docstring).
REF_S11 = 0.245108                     # two-wave fit |Gamma| (see docstring)
REF_GAMMA_PLANE = 0.04390825210124855  # p51 ghost-wave gamma_plane.abs
MISSING = "MISSING"
NO_VALUE = "n/a"     # a leaf the record itself does not publish


def _dig(payload, *path):
    """Walk a key path; None if any hop is absent or the wrong type."""
    node = payload
    for key in path:
        if not isinstance(node, dict) or key not in node:
            return None
        node = node[key]
    return node


def _num(value):
    """The value as a float, or None -- bools and strings are not numbers."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def _finite(value):
    """The value as a float when it is a real finite number, else None.

    ``null`` is what a v2 record writes for a leaf it could not form, and
    ``float('nan')`` is what a pre-v2 record writes in the same place.
    Neither is a number to put in a numeric column, so neither comes back as
    one.
    """
    number = _num(value)
    if number is None or not math.isfinite(number):
        return None
    return number


def _gamma_status(gamma):
    """(publishes_a_number, why_not) for one ``gamma_plane`` block.

    A record that could not form the ratio publishes no reflection at its
    extraction plane: a v2 record says so with ``valid`` False plus an
    ``invalid_reason`` and null leaves, a pre-v2 record says so with the bare
    ``NaN`` token and no key at all.  Both are the same claim, so both leave
    the numeric columns empty and print the reason rather than render ``nan``.
    """
    if gamma is None:
        return False, "the record has no gamma_plane block"
    if not isinstance(gamma, dict):
        return False, "gamma_plane is %s, not a block" % type(gamma).__name__
    if gamma.get("valid") is False:
        return False, ("the record marks this plane invalid (invalid_reason = "
                       "%r)" % (gamma.get("invalid_reason"),))
    if (_finite(gamma.get("abs")) is None
            and _finite(gamma.get("arg_deg")) is None):
        if "valid" in gamma:
            return False, ("no finite leaf although valid = %r"
                           % (gamma.get("valid"),))
        return False, ("no finite leaf and no `valid` key -- a pre-v2 record, "
                       "where a leaf it could not form was the bare NaN token")
    return True, None


def _ratio(num, den):
    if num is None or not den:
        return None
    return num / den


def _cell(value, spec="%.6f"):
    return MISSING if value is None else spec % value


def _cell_or(value, blank, spec="%.6f"):
    """As ``_cell``, but an unpublished value prints ``blank``, not MISSING."""
    return blank if value is None else spec % value


def read_row(col):
    """(path, payload) for one rung, or (path, None) when it cannot be read."""
    path = REPO / ARTEFACT.format(col=col)
    try:
        with path.open("r", encoding="utf-8") as handle:
            return path, json.load(handle)
    except (OSError, ValueError):
        return path, None


def row_cells(col, payload):
    if payload is None:
        return [str(col)] + [MISSING] * 6
    gamma = _dig(payload, "gamma_plane")
    publishes, _why = _gamma_status(gamma)
    gp_abs = _finite(_dig(gamma, "abs"))
    gp_arg = _finite(_dig(gamma, "arg_deg"))
    s11 = _num(_dig(payload, "s11", "magnitude"))
    s21 = _num(_dig(payload, "s21", "magnitude"))
    plane = _num(_dig(payload, "s21", "s21_plane_index"))
    blank = MISSING if publishes else NO_VALUE
    return [
        str(col),
        _cell(plane, "%d") if plane is not None else MISSING,
        _cell_or(gp_abs, blank),
        _cell_or(gp_arg, blank, "%+.3f"),
        _cell(s11),
        _cell(s21),
        _cell(_ratio(s11, REF_S11), "%.2fx"),
        _cell_or(_ratio(gp_abs, REF_GAMMA_PLANE), blank, "%.2fx"),
    ]


def row_note(col, payload, path):
    """The line that says out loud when a rung publishes no |gamma_plane|."""
    if payload is None:
        return None
    publishes, why = _gamma_status(_dig(payload, "gamma_plane"))
    if publishes:
        return None
    return "note: %s publishes no |gamma_plane| for col %s -- %s" % (
        path, col, why)


HEADER = ("col", "plane", "|gamma_plane|", "arg_deg", "|s11|", "|s21|",
          "|s11|/ref", "|gp|/ref")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    cols = [int(a) for a in argv] if argv else list(COLS)
    rows = []
    for col in cols:
        path, payload = read_row(col)
        if payload is None:
            print("note: %s %s" % (MISSING, path))
        else:
            note = row_note(col, payload, path)
            if note is not None:
                print(note)
        rows.append(row_cells(col, payload))

    widths = [len(h) for h in HEADER]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(cell))
    print("  ".join(h.rjust(w) for h, w in zip(HEADER, widths)))
    for row in rows:
        print("  ".join(c.rjust(w) for c, w in zip(row, widths)))
    print("")
    print("plane          = s21.s21_plane_index the run actually extracted on")
    print("|s11|          = s11.magnitude (the TWO-WAVE modulus, not the "
          "one-wave station fit)")
    print("|s11|/ref      = |s11| / %g (two-wave fit, see docstring)" % REF_S11)
    print("|gp|/ref       = |gamma_plane| / %r (p51 recorded plane)"
          % REF_GAMMA_PLANE)
    print("|gamma_plane| columns = n/a when the record publishes no reflection "
          "at its plane (null leaf with valid False, or the pre-v2 NaN); "
          "MISSING means the file, or the key, is absent")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
