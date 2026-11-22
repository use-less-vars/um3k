"""Tests for :mod:`emfit.sparams` -- the one-port S-parameter contract.

Nothing here runs the solver.  Every number is either arithmetic this file
makes up or a value read out of a repository document, so a failure means a
contract that does not say what it claims, never a badly conditioned run.  The
groups are: the passivity contract on ``|S11|`` (accept, reject, slack,
unreadable, and the sum of squares that is deliberately *not* the contract),
the forward-ratio diagnostic with its ``exp(-alpha * dx)`` bound (lossless,
lossy, the load-adjacent artefact from ``docs/design/
passivity-resolution-2026-11-09.md`` section 5, and the separation between the
diagnostic and the contract), the two report lines, the clearance a
travelling-wave reference plane must keep from a lumped-element node (together
with the search for a column that keeps it), and the ``.s1p`` export
round-tripped through :func:`emfit.ports.read_touchstone`.
"""

from __future__ import annotations

import io

import numpy as np
import pytest

from emfit.ports import read_touchstone, write_touchstone
from emfit.sparams import (
    ABOVE_BOUND,
    FORWARD_RATIO_SLACK,
    MIN_REFERENCE_CLEARANCE_CELLS,
    NON_PASSIVE,
    NOT_ASSESSABLE,
    PASSIVE,
    PASSIVITY_SLACK,
    PLANE_CLEAR,
    PLANE_ON_ELEMENT,
    WITHIN_BOUND,
    ReferencePlaneVerdict,
    assess,
    check_forward_ratio,
    check_passivity,
    forward_ratio_bound,
    read_s1p,
    reference_plane_verdict,
    safe_reference_column,
    write_s1p,
)


# ---------------------------------------------------------------------------
# the contract: |S11| <= 1
# ---------------------------------------------------------------------------
def test_a_small_reflection_is_passive():
    verdict = check_passivity(complex(0.5, 0.0))
    assert verdict.status == PASSIVE
    assert verdict.ok
    assert verdict.magnitude == pytest.approx(0.5)
    assert verdict.margin == pytest.approx(0.5)


def test_a_reflection_above_one_is_not_passive():
    verdict = check_passivity(complex(1.05, 0.0))
    assert verdict.status == NON_PASSIVE
    assert not verdict.ok
    assert verdict.margin == pytest.approx(-0.05)


def test_the_magnitude_is_what_is_bounded_not_the_signed_value():
    # -1.0 is a perfect short: magnitude one, passive, phase irrelevant
    verdict = check_passivity(complex(-1.0, 0.0))
    assert verdict.status == PASSIVE
    assert verdict.magnitude == pytest.approx(1.0)


def test_a_magnitude_at_one_passes_only_through_the_slack():
    just_over = 1.0 + 0.5 * PASSIVITY_SLACK
    assert check_passivity(complex(just_over, 0.0)).status == PASSIVE
    # and the slack is roundoff-sized: ten times it is a real reflection
    assert check_passivity(
        complex(1.0 + 10.0 * PASSIVITY_SLACK, 0.0)).status == NON_PASSIVE
    # a slack that would swallow a physical excess is not the default
    assert PASSIVITY_SLACK < 1e-6
    assert check_passivity(complex(1.0 + 1e-6, 0.0)).status == NON_PASSIVE


def test_a_nan_or_infinite_reflection_is_not_assessable():
    for bad in (complex(np.nan, 0.0), complex(0.0, np.nan),
                complex(np.inf, 0.0)):
        verdict = check_passivity(bad)
        assert verdict.status == NOT_ASSESSABLE
        assert not verdict.ok          # unread is not passive
        assert np.isnan(verdict.magnitude)
        assert np.isnan(verdict.margin)
        assert verdict.reason


def test_a_negative_slack_is_refused():
    with pytest.raises(ValueError):
        check_passivity(complex(0.5, 0.0), slack=-1e-9)
    with pytest.raises(ValueError):
        check_passivity(complex(0.5, 0.0), slack=float("nan"))


def test_the_contract_is_not_the_sum_of_squares():
    """The build_B_100ohm_v3c record is not non-passive on the contract.

    0.473884^2 + 1.177980^2 = 1.612203 (``docs/design/
    passivity-resolution-2026-11-09.md`` section 6), a sum above one on a
    reflection that is comfortably passive.  The sum reads the transmission
    that was measured between a different pair of planes; the contract does
    not, and the diagnostic says why.
    """
    s11 = complex(0.473884, 0.0)
    s21 = complex(1.177980, 0.0)
    assert abs(s11) ** 2 + abs(s21) ** 2 > 1.0            # the old sum
    verdict = check_passivity(s11)
    assert verdict.status == PASSIVE                      # the contract
    assert verdict.ok


# ---------------------------------------------------------------------------
# the diagnostic: |forward ratio| <= exp(-alpha * dx)
# ---------------------------------------------------------------------------
def test_a_lossless_line_bounds_the_forward_ratio_at_one():
    # alpha = 0 is the line with no loss model in it: LineReference records
    # exactly that, and the bound is then exactly 1, not 1 + epsilon.
    assert forward_ratio_bound(0.4e-3, alpha=0.0) == 1.0
    assert forward_ratio_bound(0.2, alpha=0.0) == 1.0


def test_a_lossy_line_bounds_the_ratio_below_one():
    assert forward_ratio_bound(0.1, alpha=1.0) == pytest.approx(np.exp(-0.1))
    assert forward_ratio_bound(0.1, alpha=1.0) < 1.0
    # longer stretch, lower bound, monotonically
    bounds = [forward_ratio_bound(d, alpha=2.0) for d in (0.0, 1e-3, 1e-2)]
    assert bounds[0] > bounds[1] > bounds[2]


def test_a_ratio_exactly_at_the_bound_is_within_it():
    distance, alpha = 0.4e-3, 2.0
    bound = forward_ratio_bound(distance, alpha=alpha)
    verdict = check_forward_ratio(bound, distance=distance, alpha=alpha)
    assert verdict.status == WITHIN_BOUND
    assert verdict.bound == pytest.approx(bound)
    assert verdict.excess == pytest.approx(0.0)


def test_a_ratio_above_the_loss_bound_is_flagged():
    # the section 5 artefact: |S21| = 1.106043 on the load's own column
    # against 0.761705 one column downstream, on a line whose loss is real
    # but small.
    verdict = check_forward_ratio(complex(1.106043, 0.0), distance=0.4e-3,
                                  alpha=2.0)
    assert verdict.status == ABOVE_BOUND
    assert not verdict.ok
    assert verdict.excess > 0.1
    assert verdict.magnitude == pytest.approx(1.106043)


def test_the_same_measurement_one_column_downstream_is_within_bound():
    verdict = check_forward_ratio(complex(0.761705, 0.0), distance=0.4e-3,
                                  alpha=2.0)
    assert verdict.status == WITHIN_BOUND
    assert verdict.ok


def test_a_nan_ratio_is_not_assessable():
    verdict = check_forward_ratio(complex(np.nan, 0.0), distance=1e-3)
    assert verdict.status == NOT_ASSESSABLE
    assert not verdict.ok
    assert np.isnan(verdict.excess)
    assert verdict.reason


def test_a_negative_distance_or_attenuation_is_refused():
    with pytest.raises(ValueError):
        # a negative distance is a sign error between the planes, not a
        # ratio that can be over one
        forward_ratio_bound(-1e-3)
    with pytest.raises(ValueError):
        # alpha is a magnitude of loss
        forward_ratio_bound(1e-3, alpha=-1.0)
    with pytest.raises(ValueError):
        check_forward_ratio(complex(0.5, 0.0), distance=float("inf"))


def test_the_diagnostic_slack_is_roundoff_sized():
    distance = 1e-3
    bound = forward_ratio_bound(distance, alpha=1.0)
    assert check_forward_ratio(
        bound + 0.5 * FORWARD_RATIO_SLACK, distance=distance,
        alpha=1.0).status == WITHIN_BOUND
    assert check_forward_ratio(
        bound + 10.0 * FORWARD_RATIO_SLACK, distance=distance,
        alpha=1.0).status == ABOVE_BOUND


# ---------------------------------------------------------------------------
# the two verdicts together: the diagnostic never vetoes the contract
# ---------------------------------------------------------------------------
def test_an_inflated_forward_ratio_does_not_fail_the_contract():
    verdict = assess(complex(0.32586326001662264, 0.0),
                     forward_ratio=complex(1.106043, 0.0),
                     distance=0.4e-3, alpha=2.0)
    assert verdict.passivity.status == PASSIVE
    assert verdict.forward.status == ABOVE_BOUND
    assert verdict.ok                       # the contract's verdict only


def test_a_non_passive_reflection_fails_the_contract_whatever_the_ratio():
    verdict = assess(complex(1.05, 0.0), forward_ratio=complex(0.5, 0.0),
                     distance=0.4e-3)
    assert verdict.forward.status == WITHIN_BOUND
    assert not verdict.ok


def test_an_absent_ratio_is_absent_not_failed():
    verdict = assess(complex(0.5, 0.0))
    assert verdict.forward is None
    assert verdict.ok
    lines = verdict.lines()
    assert len(lines) == 2
    assert "not measured" in lines[1]


def test_an_unreadable_reflection_is_not_ok_even_with_a_clean_ratio():
    verdict = assess(complex(np.nan, 0.0), forward_ratio=complex(0.9, 0.0),
                     distance=1e-3)
    assert verdict.passivity.status == NOT_ASSESSABLE
    assert verdict.forward.status == WITHIN_BOUND
    assert not verdict.ok


# ---------------------------------------------------------------------------
# the two report lines
# ---------------------------------------------------------------------------
def test_the_two_report_lines_name_both_quantities():
    passivity_line, ratio_line = assess(
        complex(0.473884, 0.0), forward_ratio=complex(1.177980, 0.0),
        distance=0.4e-3, alpha=2.0).lines()
    assert "passivity" in passivity_line
    assert "|S11|" in passivity_line
    assert PASSIVE in passivity_line
    assert "1.17798" not in passivity_line        # the ratio is not summed in
    assert "forward ratio" in ratio_line
    assert "exp(-alpha*dx)" in ratio_line
    assert ABOVE_BOUND in ratio_line


def test_an_unassessable_report_line_says_why():
    line = check_passivity(complex(np.nan, 0.0)).line()
    assert NOT_ASSESSABLE in line
    assert "finite" in line


# ---------------------------------------------------------------------------
# where a reference plane may sit
# ---------------------------------------------------------------------------
# the pair the clearance is reckoned from: the load's own column and the first
# cell off it, as measured in evidence/termination/build_A_50ohm_p50_plane.json
LOAD_COLUMN = 50
NEXT_CELL = 51


def test_the_clearance_the_evidence_supports_is_one_cell():
    assert MIN_REFERENCE_CLEARANCE_CELLS == 1


def test_a_plane_on_the_element_column_is_refused():
    verdict = reference_plane_verdict(LOAD_COLUMN, [LOAD_COLUMN])
    assert isinstance(verdict, ReferencePlaneVerdict)
    assert verdict.status == PLANE_ON_ELEMENT
    assert not verdict.ok
    assert verdict.clearance_cells == 0
    assert verdict.nearest_element == LOAD_COLUMN
    assert verdict.required_cells == MIN_REFERENCE_CLEARANCE_CELLS


def test_one_cell_off_the_element_is_clear():
    verdict = reference_plane_verdict(NEXT_CELL, [LOAD_COLUMN])
    assert verdict.status == PLANE_CLEAR
    assert verdict.ok
    assert verdict.clearance_cells == 1
    assert verdict.nearest_element == LOAD_COLUMN


def test_the_geometry_and_the_measured_pair_say_the_same_thing():
    # on the load's own column the ratio is out of bounds on the line's own
    # loss; one cell downstream it is inside, which is why one cell is enough
    assert check_forward_ratio(
        complex(1.106043, 0.0), distance=0.4e-3, alpha=2.0,
    ).status == ABOVE_BOUND
    assert check_forward_ratio(
        complex(0.761705, 0.0), distance=0.4e-3, alpha=2.0,
    ).status == WITHIN_BOUND
    # and the artefact the clearance is sized against is seven-fold
    assert 0.318356 / 0.043908 == pytest.approx(7.25, rel=0.01)


def test_the_search_takes_the_nearer_column_and_the_lower_on_a_tie():
    # 49 and 51 are one cell clear of 50 alike; the lower column wins
    assert safe_reference_column(LOAD_COLUMN, [LOAD_COLUMN], n_line=54) == 49
    assert safe_reference_column(NEXT_CELL, [LOAD_COLUMN],
                                 n_line=54) == NEXT_CELL


def test_the_search_stays_inside_the_line():
    # the last column has one way out and column zero the other
    assert safe_reference_column(54, [54], n_line=54) == 53
    assert safe_reference_column(0, [0], n_line=54) == 1
    # a one-column line has no room at all
    assert safe_reference_column(0, [0], n_line=0) is None


def test_a_wider_clearance_moves_the_plane_further():
    assert safe_reference_column(LOAD_COLUMN, [LOAD_COLUMN],
                                 clearance_cells=2, n_line=54) == 48
    verdict = reference_plane_verdict(NEXT_CELL, [LOAD_COLUMN],
                                      clearance_cells=2)
    assert verdict.status == PLANE_ON_ELEMENT
    assert verdict.required_cells == 2


def test_the_clearance_is_measured_to_the_nearest_of_several_elements():
    verdict = reference_plane_verdict(21, [20, 22, 30])
    assert verdict.element_columns == (20, 22, 30)
    assert verdict.clearance_cells == 1
    assert verdict.nearest_element == 20
    assert verdict.status == PLANE_CLEAR


def test_the_elements_may_be_repeated_and_unordered():
    assert (reference_plane_verdict(LOAD_COLUMN, [50, 30, 50])
            == reference_plane_verdict(LOAD_COLUMN, (30, 50)))
    assert reference_plane_verdict(
        LOAD_COLUMN, [50, 30, 50]).element_columns == (30, 50)


def test_a_line_with_no_element_on_it_is_clear_everywhere():
    verdict = reference_plane_verdict(7, [])
    assert verdict.status == PLANE_CLEAR
    assert verdict.ok
    assert verdict.clearance_cells is None
    assert verdict.nearest_element is None
    assert verdict.element_columns == ()
    assert safe_reference_column(7, []) == 7


def test_a_clearance_of_zero_cells_is_refused():
    # zero would license the plane on the element, which is what this refuses
    with pytest.raises(ValueError):
        reference_plane_verdict(NEXT_CELL, [LOAD_COLUMN], clearance_cells=0)
    with pytest.raises(ValueError):
        reference_plane_verdict(NEXT_CELL, [LOAD_COLUMN], clearance_cells=-1)
    with pytest.raises(ValueError):
        safe_reference_column(NEXT_CELL, [LOAD_COLUMN], clearance_cells=0)
    with pytest.raises(ValueError):
        safe_reference_column(NEXT_CELL, [LOAD_COLUMN], clearance_cells=-1)


def test_a_malformed_column_is_refused_rather_than_assessed():
    with pytest.raises(ValueError):
        reference_plane_verdict(-1, [LOAD_COLUMN])
    with pytest.raises(ValueError):
        reference_plane_verdict(50.5, [LOAD_COLUMN])
    with pytest.raises(ValueError):
        reference_plane_verdict(NEXT_CELL, [50.5])


def test_the_plane_report_line_names_the_plane_the_element_and_the_verdict():
    on_element = reference_plane_verdict(LOAD_COLUMN, [LOAD_COLUMN]).line()
    assert PLANE_ON_ELEMENT in on_element
    assert str(LOAD_COLUMN) in on_element
    assert f"required {MIN_REFERENCE_CLEARANCE_CELLS}" in on_element
    clear = reference_plane_verdict(NEXT_CELL, [LOAD_COLUMN]).line()
    assert PLANE_CLEAR in clear
    assert f"required {MIN_REFERENCE_CLEARANCE_CELLS}" in clear
    assert "no lumped-element" in reference_plane_verdict(NEXT_CELL, []).line()


# ---------------------------------------------------------------------------
# .s1p export: the writer's own convention, one port wide
# ---------------------------------------------------------------------------
def test_an_s1p_round_trip_keeps_every_value():
    freqs = np.array([1e9, 2e9, 5e9], dtype=float)
    s11 = np.array([0.1 + 0.2j, -0.3 + 0.4j, 0.5 - 0.6j])
    handle = io.StringIO()
    write_s1p(handle, freqs, s11)
    handle.seek(0)
    back_f, back_s = read_touchstone(handle)
    assert back_s.shape == (3, 1, 1)              # one port, the writer's shape
    assert np.array_equal(back_f, freqs)
    assert np.array_equal(back_s[:, 0, 0], s11)


def test_an_s1p_file_carries_the_writer_option_line_and_three_columns():
    handle = io.StringIO()
    write_s1p(handle, [1e9], [0.5 + 0.5j])
    lines = handle.getvalue().splitlines()
    assert lines[0] == "# HZ S RI R 50"
    assert len(lines) == 2
    assert len(lines[1].split()) == 3             # frequency, S11 real and imag


def test_an_s1p_round_trip_through_a_path_keeps_the_magnitude(tmp_path):
    path = tmp_path / "one_port.s1p"
    s11 = np.array([0.7617054231929281 + 0.0j])
    write_s1p(path, [5.8e9], s11)
    back_f, back_s11 = read_s1p(path)
    assert back_f.shape == (1,)
    assert back_s11.shape == (1,)
    assert abs(back_s11[0]) == pytest.approx(0.7617054231929281)


def test_the_s1p_writer_refuses_mismatched_lengths():
    with pytest.raises(ValueError):
        write_s1p(io.StringIO(), [1e9, 2e9], [0.1 + 0.0j])


def test_read_s1p_refuses_a_two_port_file():
    s = np.zeros((2, 2, 2), dtype=complex)
    handle = io.StringIO()
    write_touchstone(handle, [1e9, 2e9], s)
    handle.seek(0)
    with pytest.raises(ValueError):
        read_s1p(handle)
