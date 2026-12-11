"""The microstrip report may not offer a bare reflection magnitude.

DR-66 records that the report's reflection was a pre-formatted magnitude sitting
beside fitted phase constants, so a reader could quote one number as the graded
S11 and a second as the beta it was graded at, from two different fits.  The
graded record itself now exists (:mod:`emfit.graded`), but it can only be built
from a phase constant read off a frozen artefact, and ``_run_microstrip`` never
has one: every beta in scope there is fitted.  The report therefore may not
present a ``|gamma|`` row without saying, in the row itself, that it is
diagnostic and where the graded quantity lives instead.

Scope: ``emfit/studies.py``, its two report writers.  ``emfit/demos.py`` carries
a third producer on the same key; it is a demonstration script rather than an
artefact writer and is named in DR-68 instead of pinned here.
"""

from __future__ import annotations

import pathlib
import re

_STUDIES = pathlib.Path(__file__).resolve().parents[1] / "emfit" / "studies.py"

#: A dict key that opens with the bare reflection name: anchored at the start of
#: a line and closed by ``":``, so the prose that merely mentions ``|gamma|`` --
#: the module help text and the VSWR row both do -- is not mistaken for a row.
_KEY_ROW = re.compile(r'^\s*"\|gamma\|[^"]*":')


def _source() -> str:
    return _STUDIES.read_text(encoding="utf-8")


def _key_rows() -> list[str]:
    """Every report row keyed on a bare ``|gamma|``, marked or not."""
    return [line for line in _source().splitlines() if _KEY_ROW.match(line)]


def test_every_reflection_row_carries_its_provenance():
    rows = _key_rows()
    assert rows, (
        "no quoted `|gamma|` row found at all: this test pins the labelling of "
        "the report's reflection rows, so a rename to a different key has to "
        "move the pin with it")
    unmarked = [row.strip() for row in rows if "DIAGNOSTIC" not in row]
    assert not unmarked, (
        "reflection row(s) emitted without the DIAGNOSTIC marker, so a reader "
        "cannot tell them from the graded S11 (DR-68): " + repr(unmarked))


def test_the_reflection_row_says_where_the_graded_record_is():
    rows = _key_rows()
    assert rows, "no `|gamma|` row found to check"
    for row in rows:
        # The row must name either the input it is missing or the module that
        # owns the graded record; silence about both is the defect DR-68 pins.
        assert "frozen" in row or "emfit.graded" in row, row.strip()


def test_the_marker_is_part_of_the_key_and_not_of_the_value():
    rows = _key_rows()
    assert rows, "no `|gamma|` row found to check"
    for row in rows:
        key = _KEY_ROW.match(row).group(0)
        assert "DIAGNOSTIC" in key, (
            "the DIAGNOSTIC marker is inside the value, not in the key, so the "
            "report's left column still offers a bare `|gamma|`: " + row.strip())
