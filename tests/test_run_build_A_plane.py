"""Pins the reference-plane rule ``evidence/termination/run_build_A.py`` obeys.

Two pure functions carry it and neither starts a solver::

    default_reference_column(ix_load, element_columns, last_column) -> int
    plane_clearance_record(plane_index, load_column) -> dict

The first is the default plane policy (one clearance downstream of the load's
own column, asked of ``emfit.sparams.safe_reference_column``); the second is the
``ac.AC-6.achieved.plane_clearance`` record ``ac_block`` now writes (from
``emfit.sparams.reference_plane_verdict``).  The module is imported from its
path, so nothing here depends on it being installed or on the solver stack.

What is asserted: (a) the default column for the one load of a Run A line is
``ix_load + 1``, i.e. the arithmetic is unchanged by the move into the library;
(b) a plane on the element's own column reports PLANE_ON_ELEMENT / ``ok``
False and the downstream default reports PLANE_CLEAR / ``ok`` True; (c) the
numbers recorded for a plane on the element's column -- and nothing else about
the record -- are the ones the geometric condition gives.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

from emfit.sparams import (MIN_REFERENCE_CLEARANCE_CELLS, PLANE_CLEAR,
                           PLANE_ON_ELEMENT)

_MODULE_PATH = (Path(__file__).resolve().parents[1]
                / "evidence" / "termination" / "run_build_A.py")


def _load_run_build_a():
    """Import ``evidence/termination/run_build_A.py`` from its path."""
    spec = importlib.util.spec_from_file_location("run_build_A_under_test",
                                                 _MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


run_build_A = _load_run_build_a()

#: The Run A line: nx = n_pml 6 + n_ref 2 + n_line 54 = 62 node columns, so
#: the last one is 61 (h 1.6 mm / n_sub 4 = the 0.4 mm cell).
LAST_COLUMN = 6 + 2 + 54 - 1
#: The load's own column on that line (the banked plane sweep's column 50).
LOAD_COLUMN = 50


def test_default_column_for_one_load_is_one_past_the_load():
    """(a) One load: the default plane is the column downstream of it."""
    ix_load = LOAD_COLUMN
    assert (run_build_A.default_reference_column(
        ix_load, [LOAD_COLUMN], LAST_COLUMN) == ix_load + 1)


def test_plane_on_the_load_column_is_not_clear():
    """(b) A plane on the element is PLANE_ON_ELEMENT and not ok."""
    record = run_build_A.plane_clearance_record(LOAD_COLUMN, LOAD_COLUMN)
    assert record["status"] == PLANE_ON_ELEMENT
    assert record["ok"] is False


def test_default_plane_downstream_is_clear():
    """(b) The default, one column downstream, is PLANE_CLEAR and ok."""
    record = run_build_A.plane_clearance_record(LOAD_COLUMN + 1, LOAD_COLUMN)
    assert record["status"] == PLANE_CLEAR
    assert record["ok"] is True


def test_plane_on_the_load_column_reports_the_same_numbers():
    """(c) The numbers for a plane on the element, and nothing else."""
    record = run_build_A.plane_clearance_record(LOAD_COLUMN, LOAD_COLUMN)
    assert (record["column"], record["clearance_cells"],
            record["nearest_element"], record["required_cells"]) == (
        LOAD_COLUMN, 0, LOAD_COLUMN, MIN_REFERENCE_CLEARANCE_CELLS)
