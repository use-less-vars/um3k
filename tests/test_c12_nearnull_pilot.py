"""Gate C12 near-null pilot tests: a factor is PER CELL, and a null means UNAVAILABLE.

Five arms, all closed-form over the pilot's own API -- no artefact is read, no 20 000-draw pass is
run, no draw is taken and nothing on disk is touched, so no arm can flake and none of them needs
``artifacts/c12_nearnull_pilot/summary.json`` to exist.

WHY THIS FILE EXISTS.  ``experiments/c12_nearnull_pilot.py`` publishes one SE inflation factor per
``(axis, component)`` cell.  Three ways of getting that publication wrong are indistinguishable
from a correct table once the numbers are written to JSON, and every one of them has been seen in
this project before:

    * a factor COPIED to another cell -- a near-null factor applied to a strong cell, or one axis's
      factor reused on another axis;
    * a factor INVENTED for the pooled component, which has no reference and therefore no binomial
      SE at all;
    * a degenerate / null-space cell reported as a MEASURED ZERO -- ``0.0`` is a claim, the honest
      value is "unavailable".

Each arm pins one of those, plus the rulings that make them non-negotiable: AXIS-A's near-null cell
is a null space of ``Sigma = cov_err`` and can never be predeclared, AXIS-B is non-prospective, and
an eligible cell's factor must be finite.

WHAT THE ARMS PIN
-----------------
    arm 1  the POOLED component never carries a factor, on any axis, whatever the flags say; the
           cell guard rejects one, and the eligibility reason is ``NO_REFERENCE``.
    arm 2  a DEGENERATE cell reports ``se_inflation_factor`` / ``sd_coverage`` UNAVAILABLE and
           keeps ``sd_Y`` / ``coverage`` as the measured ``0.0``; its per-chunk values are ``None``,
           never ``0.0``; the printed spelling is the driver's ``UNAVAILABLE_TEXT``.
    arm 3  the lookup is keyed by BOTH halves: nine distinct cells give nine distinct factors, and
           an absent cell raises ``KeyError`` instead of resolving to something that looks close.
    arm 4  AXIS-A near-null stays ``NOT_ESTIMABLE`` and ineligible -- with events and without them,
           because it is the null space, not merely the degeneracy -- while the SAME component on
           A-SENS stays eligible and AXIS-B stays non-prospective.
    arm 5  the per-chunk factor spread is finite wherever a factor is estimable and ``None`` where
           it is not, and an eligible cell whose factor is null / nan / inf is rejected.

EXACT COMPARISONS.  Every quantity asserted below is either a Python object identity (``None``), a
boolean, an integer event count, or a float already computed by the implementation -- so equality is
bit-exact and ``pytest.approx`` would only hide the drift the arms exist to catch.
"""

import math

import numpy as np
import pytest

from experiments import c12_nearnull_pilot as pilot

#: The AXIS-A near-null reference (S8 cubic median) and the strong-branch reference (chi2_1
#: coverage).  Restated, not imported, so the arms do not lean on the pilot for their own constants.
NEAR_NULL_REFERENCE = 0.8797735417416143
STRONG_REFERENCE = 0.6827

#: Draws and bins of the degenerate --record arm.  The count is irrelevant: zero indicators give
#: ``sd_Y == 0.0`` for any n, which is exactly the point.
N_DRAWS = 50
N_BINS = 32
#: ``events_possible`` of a full-pass strong cell: 2000 draws x 32 bins per axis chunk.
EVENTS_POSSIBLE = 2000 * 32

#: A synthetic two-site axis.  ``u`` and ``S`` are per-node ``(2, 2)`` stacks in the driver's own
#: layout (columns = (near-null, strong)); ``S = sigma2 * I`` lets an arm choose the indicator rate
#: by scaling the declared sigma, with the centre at the origin (``_mu``).
_TWO_SITES = np.eye(2)


def _axis(key: str = "A-SENS", sites: int = 2, sigma2: float = 1.0,
          prospective: bool = True) -> dict:
    """A draw-free axis: the shape ``inside_from`` / ``measure_cells`` / ``chunk_spread`` read."""
    return {
        "key": key,
        "u": np.tile(_TWO_SITES, (sites, 1, 1)),
        "S": np.tile(_TWO_SITES * sigma2, (sites, 1, 1)),
        "prospective": prospective,
    }


def _mu(sites: int = 2) -> np.ndarray:
    """The model centre ``m = u . mu_bonly`` for the synthetic axis: the origin."""
    return np.zeros((sites, 2))


def _zero_err(draws: int = 10, sites: int = 2) -> np.ndarray:
    """Every draw at the centre: every indicator True, so ``sd_Y`` collapses to ``0.0``."""
    return np.zeros((draws, sites, 2))


def _live_err(draws: int = 10, sites: int = 2, seed: int = 7, scale: float = 0.5) -> np.ndarray:
    """A draw set with a real spread, so at least some cells carry a finite factor."""
    rng = np.random.default_rng(seed)
    return rng.normal(size=(draws, sites, 2)) * scale + 1e-3


def _cell(**over) -> dict:
    """One synthetic pilot cell -- the fields ``guard_cells`` / ``factor_for`` read, and no more."""
    cell = {
        "se_inflation_factor": None,
        "coverage": 0.5,
        "sd_y": 0.1,
        "sd_coverage": 0.01,
        "naive_binomial": 0.07,
        "coverage_events": 10,
        "n_trials": N_DRAWS,
        "k": N_BINS,
        "reference_used": STRONG_REFERENCE,
        "degenerate": False,
        "deff_status": "ESTIMABLE",
        "outcome": "PASS",
        "prospective": True,
        "eligible_for_predeclared_factor": False,
        "eligibility_reason": "synthetic",
    }
    cell.update(over)
    return cell


# ------------------------------------------------------------------------------------- arm 1
def test_pooled_component_can_never_carry_a_factor():
    """The pooled component has no ``p_ref``, so no factor for it can even be applied."""
    clean = {pilot.cell_key("A", "pooled"): _cell()}
    assert pilot.guard_cells(clean) == []

    dirty = {pilot.cell_key("A", "pooled"): _cell(se_inflation_factor=3.0)}
    problems = pilot.guard_cells(dirty)
    assert len(problems) == 1
    assert "A/pooled" in problems[0]
    assert "no reference" in problems[0]

    rec = {"coverage_events": 0, "events_possible": EVENTS_POSSIBLE, "sd_Y": 0.0,
           "reference": None}
    for axis_key in ("A", "A-SENS", "B"):
        for prospective in (True, False):
            eligible, reason = pilot.eligibility_of(axis_key, "pooled", prospective, rec, True)
            assert eligible is False
            assert reason.startswith("NO_REFERENCE"), (axis_key, reason)


# ------------------------------------------------------------------------------------- arm 2
def test_degenerate_cell_reports_unavailable_never_zero():
    """``0.0`` is a measured claim; a collapsed cell can make no claim at all."""
    rec = pilot.record_from_z(np.zeros((N_DRAWS, N_BINS), bool), "strong(j=1)")
    assert rec["se_inflation_factor"] is None
    assert rec["sd_coverage"] is None
    # the measured zeros are NOT nulled -- they are the honest record of the collapse
    assert rec["sd_Y"] == 0.0
    assert rec["coverage"] == 0.0
    assert rec["coverage_events"] == 0
    assert rec["deff_status"] == "NOT_ESTIMABLE"
    assert rec["outcome"] == "DEGENERATE"

    # the printed spelling is the driver's, and never a number
    degraded = pilot._value_text(rec["se_inflation_factor"], "degenerate cell")
    assert degraded == pilot.UNAVAILABLE_TEXT
    assert pilot._cell_text(rec["se_inflation_factor"]) == "UNAVAILABLE"
    assert pilot._value_text(None, "no reference") == "None (unavailable: no reference)"

    # a whole degenerate axis: no factor anywhere, and no per-chunk zero either
    axis = _axis("A", sigma2=1.0)
    spreads = pilot.chunk_spread(axis, _zero_err(), _mu(), 5)
    assert sorted(spreads) == ["A/near-null(j=0)", "A/pooled", "A/strong(j=1)"]
    for key, block in spreads.items():
        assert block["f_by_chunk"] == [None, None], key
        assert block["f_chunk_sd"] is None, key
        assert block["f_chunk_min"] is None, key
        assert block["f_chunk_max"] is None, key

    cells = pilot.measure_cells(axis, _zero_err(), _mu())
    for key, cell in cells.items():
        assert cell["se_inflation_factor"] is None, key
        assert cell["sd_coverage"] is None, key
        assert cell["degenerate"] is True, key
        # degenerate by the sd_Y route, NOT by the zero-events route: every indicator fired
        assert cell["coverage_events"] > 0, key
    assert pilot.guard_cells(cells) == []


# ------------------------------------------------------------------------------------- arm 3
def test_factor_lookup_is_per_cell_and_never_falls_back():
    """``<axis>/<component>`` is the key; a half-matching key must not resolve."""
    axes = ("A", "A-SENS", "B")
    components = ("near-null(j=0)", "strong(j=1)", "pooled")
    cells = {}
    expected = {}
    value = 1.0
    for axis_key in axes:
        for cname in components:
            cells[pilot.cell_key(axis_key, cname)] = _cell(se_inflation_factor=value)
            expected[(axis_key, cname)] = value
            value += 1.0

    assert len(cells) == 9
    assert len(set(cells)) == 9
    assert pilot.cell_key("A", "strong(j=1)") == "A/strong(j=1)"
    assert len({pilot.factor_for(cells, a, c) for a in axes for c in components}) == 9
    for (axis_key, cname), want in expected.items():
        assert pilot.factor_for(cells, axis_key, cname) == want

    # a near-null factor is NOT reachable through the strong cell of the same axis ...
    near_null_only = {pilot.cell_key("A", "near-null(j=0)"): _cell(se_inflation_factor=5.0)}
    with pytest.raises(KeyError):
        pilot.factor_for(near_null_only, "A", "strong(j=1)")
    # ... and one axis's cell is not reachable through another axis
    with pytest.raises(KeyError):
        pilot.factor_for(cells, "B-SENS", "strong(j=1)")


# ------------------------------------------------------------------------------------- arm 4
def test_axis_a_near_null_stays_not_estimable_and_ineligible():
    """The null-space cell is ineligible BECAUSE it is a null space, not because it is empty."""
    empty = {"coverage_events": 0, "events_possible": EVENTS_POSSIBLE, "sd_Y": 0.0,
             "reference": NEAR_NULL_REFERENCE}
    eligible, reason = pilot.eligibility_of("A", "near-null(j=0)", True, empty, True)
    assert eligible is False
    assert "NOT_ESTIMABLE" in reason
    assert "0 of 64000" in reason

    # it would STILL be ineligible if it recorded events and a real spread
    live = {"coverage_events": 12, "events_possible": EVENTS_POSSIBLE, "sd_Y": 0.1,
            "reference": NEAR_NULL_REFERENCE}
    assert pilot.eligibility_of("A", "near-null(j=0)", True, live, False)[0] is False

    # the SAME component on the curvature axis is a genuine direction: eligible
    assert pilot.eligibility_of("A-SENS", "near-null(j=0)", True, live, False)[0] is True
    # and AXIS-B, prospective or not, can never be a predeclared input
    for cname in ("near-null(j=0)", "strong(j=1)"):
        eligible_b, reason_b = pilot.eligibility_of("B", cname, False, live, False)
        assert eligible_b is False
        assert reason_b.startswith("NON-PROSPECTIVE"), (cname, reason_b)

    # the same synthetic measurement is CLEAN on A-SENS and REJECTED on A
    err = _live_err()
    axis_sens = _axis("A-SENS", sigma2=0.25)
    cells_sens = pilot.measure_cells(axis_sens, err, _mu())
    assert pilot.guard_cells(cells_sens) == []
    assert cells_sens["A-SENS/near-null(j=0)"]["eligible_for_predeclared_factor"] is True

    axis_a = _axis("A", sigma2=0.25)
    cells_a = pilot.measure_cells(axis_a, err, _mu())
    null_cell = cells_a["A/near-null(j=0)"]
    assert null_cell["eligible_for_predeclared_factor"] is False
    # the ruling is applied even though these draws DO record events and a real spread
    assert null_cell["coverage_events"] > 0
    assert null_cell["sd_y"] > 0.0
    assert null_cell["se_inflation_factor"] is None
    assert null_cell["sd_coverage"] is None
    assert null_cell["deff_status"] == "NOT_ESTIMABLE"
    assert pilot.guard_cells(cells_a) == []

    # a cell that publishes a factor or an ESTIMABLE status on that key is rejected
    dirty = {pilot.cell_key("A", "near-null(j=0)"): _cell(
        se_inflation_factor=0.003843479224118629, deff_status="ESTIMABLE")}
    problems = pilot.guard_cells(dirty)
    assert len(problems) == 1
    assert "A/near-null(j=0)" in problems[0]
    assert "NOT_ESTIMABLE" in problems[0]

    # an event count is mandatory on that cell: nulling it is the silent-zeroed-factor failure
    no_events = {pilot.cell_key("A", "near-null(j=0)"): _cell(
        deff_status="NOT_ESTIMABLE", coverage_events=None)}
    problems = pilot.guard_cells(no_events)
    assert problems == ["A/near-null(j=0): AXIS-A near-null must report its event count"]


# ------------------------------------------------------------------------------------- arm 5
def test_chunk_spread_is_finite_iff_estimable():
    """Every chunk value that exists is a real number; a missing one is ``None``, not ``0.0``."""
    axis = _axis("A-SENS", sigma2=0.25)
    err = _live_err()
    cells = pilot.measure_cells(axis, err, _mu())
    spreads = pilot.chunk_spread(axis, err, _mu(), 5)
    assert sorted(cells) == sorted(spreads)

    pooled = cells["A-SENS/pooled"]
    assert pooled["se_inflation_factor"] is None
    assert spreads["A-SENS/pooled"]["f_by_chunk"] == [None, None]

    estimable = [k for k, c in cells.items()
                 if not k.endswith("/pooled") and c["se_inflation_factor"] is not None]
    assert estimable, "the synthetic draw set must yield at least one estimable cell"
    for key in estimable:
        block = spreads[key]
        finite = [v for v in block["f_by_chunk"] if v is not None]
        assert finite, key
        assert all(math.isfinite(v) for v in finite), key
        assert block["f_chunk_min"] == min(finite), key
        assert block["f_chunk_max"] == max(finite), key
        if len(finite) >= 2:
            assert block["f_chunk_sd"] is not None, key
        else:
            assert block["f_chunk_sd"] is None, key

    # an ELIGIBLE cell may not publish a null / nan / inf factor
    key = pilot.cell_key("A", "strong(j=1)")
    for bad in (None, float("nan"), float("inf"), float("-inf")):
        problems = pilot.guard_cells(
            {key: _cell(se_inflation_factor=bad, eligible_for_predeclared_factor=True)})
        assert len(problems) == 1, bad
        assert "not finite" in problems[0], bad
    live_cells = {key: _cell(se_inflation_factor=1.5, eligible_for_predeclared_factor=True)}
    assert pilot.guard_cells(live_cells) == []
