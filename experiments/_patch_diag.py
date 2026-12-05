#!/usr/bin/env python3
"""Patch experiments/c12_nl_diag.py: split D0(c) into CONTENT vs PROVENANCE fields.

The eps=0 gate came back bit-identical on every numeric and array field, and differing on
exactly one STRING field, ``derivation_source`` (this truth-side supply really is built by
c12_nonlinear.py, not by the test generator).  A provenance string is not fixture content
and forging it would be the dishonest fix, so D0 now gates on the content fields and prints
the string instead of failing on it.  Also adds the chain's own roundoff anchor as a
cross-check.

Every replacement is asserted to occur exactly once; the file is rewritten only if all of
them match.
"""

import pathlib
import sys

TARGET = pathlib.Path(__file__).with_name("c12_nl_diag.py")

EDITS = [
    (
        "provenance declaration",
        'D0_SUPPLY_TOL = 0.0            # the supply objects must agree EXACTLY, field for field\n',
        'D0_SUPPLY_TOL = 0.0            # the supply objects must agree EXACTLY, field for field\n'
        '\n'
        '# Fields that are PROVENANCE, not fixture content: they must be allowed to differ,\n'
        '# ``derivation_source`` above all.  The truth-side supply really is built by\n'
        '# c12_nonlinear.py (not by the test generator) and saying so is the honest answer;\n'
        '# forcing the string to match would be forging provenance.  Every numeric and array\n'
        '# field is still required to be EXACT, and a difference anywhere else still fails D0.\n'
        'PROVENANCE_FIELDS = frozenset({"derivation_source"})\n',
    ),
    (
        "content/provenance tagging",
        "        all_equal = all_equal and equal\n"
        '        rows.append({"field": field.name, "equal": equal, "detail": detail})\n',
        "        all_equal = all_equal and equal\n"
        "        numeric = isinstance(a, np.ndarray) or isinstance(b, np.ndarray) or (\n"
        "            isinstance(a, (int, float)) and not isinstance(a, bool)\n"
        "        )\n"
        '        rows.append({"field": field.name, "equal": equal, "detail": detail,\n'
        '                     "content": bool(numeric)})\n',
    ),
    (
        "gate split",
        '    _say(f"    fields compared        {len(rows)}   all exact: {all_equal}")\n'
        '    differing = [r["field"] for r in rows if not r["equal"]]\n'
        "    if differing:\n"
        '        _say(f"    DIFFERING FIELDS       {\', \'.join(differing)}")\n'
        "\n"
        "    passed = (ratio <= D0_EPS_TOL) and (cov_rel <= D0_COV_TOL) and all_equal\n",
        '    content = [r for r in rows if r["content"]]\n'
        '    content_ok = all(r["equal"] for r in content)\n'
        '    provenance = [r for r in rows if not r["content"]]\n'
        '    differing = [r["field"] for r in rows if not r["equal"]]\n'
        '    unexplained = [f for f in differing if f not in PROVENANCE_FIELDS]\n'
        '    _say(f"    content fields         {len(content)}  (arrays and numbers)  "\n'
        '         f"all exact: {content_ok}")\n'
        '    _say(f"    provenance fields      {len(provenance)}  (strings -- allowed to differ)")\n'
        "    if differing:\n"
        '        _say(f"    DIFFERING FIELDS       {\', \'.join(differing)}")\n'
        "    if unexplained:\n"
        '        _say(f"    UNEXPLAINED DIFFS      {\', \'.join(unexplained)}  <-- these FAIL D0")\n'
        '    _say("    NOTE the only allowed difference is a provenance string, not content:")\n'
        '    _say("    this supply IS built by c12_nonlinear.py and says so, the chain\'s says")\n'
        '    _say("    \'tests/test_c12_inversion.py generator\'.  Forcing the string to match")\n'
        '    _say("    would forge provenance, so the gate is applied to content and the")\n'
        '    _say("    string is printed instead.")\n'
        "\n"
        '    anchor = float(getattr(chain, "ANCHOR_THIRD_REL_ERR", math.nan))\n'
        "    anchor_rel = (\n"
        "        abs(rms_ratio - anchor) / anchor\n"
        "        if anchor and math.isfinite(anchor) and anchor != 0.0\n"
        "        else math.nan\n"
        "    )\n"
        '    _say("(d) CROSS-CHECK against the chain\'s own roundoff anchor")\n'
        '    _say(f"    chain.ANCHOR_THIRD_REL_ERR             {anchor:.16e}")\n'
        '    _say(f"    this run\'s rms|e|/rms|predicted|       {rms_ratio:.16e}")\n'
        '    _say(f"    rel diff                               {anchor_rel:.3e}")\n'
        '         + ("   MATCH" if anchor_rel <= 1.0e-12 else "   MISMATCH"))\n'
        "\n"
        "    passed = (\n"
        "        (ratio <= D0_EPS_TOL)\n"
        "        and (cov_rel <= D0_COV_TOL)\n"
        "        and content_ok\n"
        "        and not unexplained\n"
        "    )\n",
    ),
    (
        "payload fields",
        '        "supply_fields": rows,\n'
        '        "supply_all_exact": bool(all_equal),\n',
        '        "supply_fields": rows,\n'
        '        "supply_content_exact": bool(content_ok),\n'
        '        "supply_all_exact": bool(all_equal),\n'
        '        "supply_differing_fields": differing,\n'
        '        "supply_unexplained_fields": unexplained,\n'
        '        "provenance_fields": sorted(PROVENANCE_FIELDS),\n'
        '        "anchor_third_rel_err": anchor,\n'
        '        "anchor_rel_diff": anchor_rel,\n',
    ),
]


def main():
    text = TARGET.read_text(encoding="utf-8")
    if "PROVENANCE_FIELDS" in text:
        print(f"REFUSED: {TARGET} already carries PROVENANCE_FIELDS")
        return 1
    for name, old, new in EDITS:
        count = text.count(old)
        assert count == 1, f"{name}: expected exactly 1 occurrence, found {count}"
        text = text.replace(old, new, 1)
        print(f"PATCHED {name}")
    TARGET.write_text(text, encoding="utf-8")
    print(f"WROTE   {TARGET}  {len(text)} chars")
    return 0


if __name__ == "__main__":
    sys.exit(main())
