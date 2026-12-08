"""Gate C12 software tests: a DEGENERATE S7-tolerance cell reports ``sd_coverage`` UNAVAILABLE.

Four arms, all closed-form over ``tolerance_record`` -- no artefact is read, no draw is taken,
nothing on disk is touched, so no arm can flake.

WHY THIS FILE EXISTS.  ``tolerance_record`` used to emit ``sd_coverage`` as ``sd_Y /
sqrt(n_trials)`` unconditionally.  On the AXIS-A / Sigma=cov_err near-null cell both ``sd_Y`` and
the coverage have collapsed to exactly ``0.0``, so the old expression reported a MEASURED ZERO --
``0.0`` -- for a quantity the cell cannot measure at all, and then derived a zero-width band
``[p_ref, p_ref]`` from it.  A defined zero is a claim ("zero variance was measured"); the honest
value is "unavailable".  ``sd_coverage`` is therefore ``None`` on a degenerate cell, and so is
every band derived from it.  ``coverage`` and ``sd_Y`` stay the measured zeros they are: they are
not nulled, and they are not the fields this fix touches.

WHAT A DEGENERATE CELL IS, restated here so the arms do not lean on the implementation for the
definition (see ``experiments/c12_governed_coverage.py``): ``sd_Y == 0.0`` or no coverage event
at all.  Both conditions are exercised below by construction -- a ``0.0`` spread and a coverage
small enough to round to zero events.

WHAT THE ARMS PIN
-----------------
    arm 1  a DEGENERATE cell reports ``sd_coverage`` / ``band_2sd_proposal_only`` / ``z`` /
           ``design_effect`` all ``None``, and keeps ``coverage`` / ``sd_Y`` as the measured
           ``0.0`` floats.  The point of the arm is the DIFFERENCE between those two groups.
    arm 2  an estimable cell still reports a FINITE ``sd_coverage``, exactly ``sd_Y /
           sqrt(n_trials)`` -- the fix must not turn a live measurement into a null.
    arm 3  the pooled cell (``ref=None``) is NOT degenerate by this rule: its factor is absent
           for a different reason (no reference exists) while its ``sd_coverage`` is a real
           measured number.  This is the arm that stops arm 1 generalising into "no factor means
           no sd_coverage".
    arm 4  the outcome vocabulary stays CLOSED: whatever the arguments, ``outcome`` is one of
           the five literals, and ``DEGENERATE`` is never paired with the ``NOT_APPLICABLE``
           status that belongs to the near-null branch.

EXACT COMPARISONS, NO ``pytest.approx`` WHERE EXACTNESS HOLDS.  ``sd_Y / sqrt(n)`` is a single
float operation with a fixed operand order on both sides of every comparison below, so equality is
bit-exact and an approximation would hide precisely the drift the arm is meant to catch.
"""

import math

from experiments import c12_governed_coverage as gov

#: The near-null reference the AXIS-A / Sigma=cov_err cell is measured against (S8 cubic median).
#: Restated, not imported, for the same reason as every constant in the C12 tests.
NEAR_NULL_REFERENCE = 0.8797735417416143
#: The strong-branch reference (``chi2_1_coverage``).  Only this branch may issue PASS / FAIL.
STRONG_REFERENCE = 0.6827
#: Draws in the record, and bins per draw (dependent within a draw).
N_DRAWS = 4000
N_BINS = 32
#: A spread small enough to survive the ``sd_coverage`` arithmetic, so arm 2 has a live number.
ESTIMABLE_SD_Y = 0.0001
#: A coverage that is neither 0 nor 1, so ``coverage_events`` is non-zero and the cell is NOT
#: degenerate by the zero-events route either.  Degeneracy needs to be avoided deliberately: the
#: recorded AXIS-A cell is degenerate on BOTH counts (``sd_Y == 0.0`` and no coverage event).
ESTIMABLE_COVERAGE = NEAR_NULL_REFERENCE

#: The band vocabulary, restated: the test does not lean on the implementation for its own
#: definitions.  Arm 4 also asserts the implementation's set is EXACTLY this one, so a widened or
#: narrowed vocabulary fails here rather than passing silently.
BAND_OUTCOME_VOCABULARY = frozenset(
    {"PASS", "FAIL", "DEGENERATE", "NOT_APPLICABLE", "NO_REFERENCE"}
)


def test_degenerate_cell_reports_unavailable_not_zero():
    """A cell whose spread has collapsed reports ``sd_coverage`` ``None``, not a measured 0.0.

    The input is the AXIS-A / Sigma=cov_err near-null cell as the driver computes it:
    ``coverage = 0.0``, ``sd_Y = 0.0``.  ``sd_coverage`` and everything derived from it are
    ``None`` -- unavailability is not representable as a float, and a ``0.0`` here would assert
    that zero variance was measured.  ``coverage`` and ``sd_Y`` are the measured zeros and stay
    exactly ``0.0``: the arm fails if the fix over-reaches and nulls them too.
    """
    rec = gov.tolerance_record(0.0, 0.0, N_DRAWS, N_BINS, NEAR_NULL_REFERENCE)

    assert rec["sd_coverage"] is None
    assert rec["band_2sd_proposal_only"] is None
    assert rec["z"] is None
    assert rec["design_effect"] is None
    assert rec["se_inflation_factor"] is None
    assert rec["variance_design_effect"] is None

    # the measured quantities are NOT nulled: they are real zeros and must read as zeros
    assert rec["coverage"] == 0.0
    assert isinstance(rec["coverage"], float)
    assert rec["sd_Y"] == 0.0
    assert isinstance(rec["sd_Y"], float)
    assert rec["coverage_events"] == 0

    # the vocabulary: a degenerate cell is NOT_ESTIMABLE whatever branch it names
    assert rec["outcome"] == "DEGENERATE"
    assert rec["deff_status"] == "NOT_ESTIMABLE"


def test_estimable_cell_keeps_a_finite_sd_coverage():
    """An estimable cell keeps the measured ``sd_coverage``, exactly ``sd_Y / sqrt(n_trials)``.

    This is the arm that stops the fix from being a blanket null: given a spread that has not
    collapsed, the field is a finite float equal to the clustered sd of the mean, and the band
    built from it is a real interval with ``lo < hi``.  Equality is exact -- both sides are
    ``sd_y / math.sqrt(float(n_trials))``, one float division -- so no approximation is used.

    The coverage is deliberately NON-ZERO: a zero coverage is a second, independent degeneracy
    trigger (no coverage event at all), so leaving it at 0.0 would silence the very quantity this
    arm measures instead of testing it.
    """
    rec = gov.tolerance_record(ESTIMABLE_COVERAGE, ESTIMABLE_SD_Y, N_DRAWS, N_BINS,
                               NEAR_NULL_REFERENCE)
    assert rec["coverage_events"] > 0

    assert rec["sd_coverage"] is not None
    assert isinstance(rec["sd_coverage"], float)
    assert math.isfinite(rec["sd_coverage"])
    assert rec["sd_coverage"] == ESTIMABLE_SD_Y / math.sqrt(float(N_DRAWS))
    assert rec["sd_coverage"] > 0.0

    band = rec["band_2sd_proposal_only"]
    assert band is not None and len(band) == 2
    assert math.isfinite(band[0]) and math.isfinite(band[1])
    assert band[0] < band[1]
    assert rec["z"] is not None and math.isfinite(rec["z"])


def test_pooled_cell_keeps_measured_sd_coverage_and_no_factor():
    """The pooled cell has no factor -- but for a different reason, so its ``sd_coverage`` stays.

    ``ref=None`` means no reference exists, so there is no binomial se, no design effect and no
    band: those are absent because the cell is out of SCOPE, not because it is degenerate.  Its
    ``sd_coverage`` is a real measured number and must survive, which is what distinguishes this
    arm from arm 1 and prevents "factor is None" from being read as "``sd_coverage`` is None".

    As in arm 2 the coverage is NON-ZERO, so the only thing missing from this cell is the
    reference: a zero coverage would make the cell degenerate as well and the arm could no longer
    attribute the surviving ``sd_coverage`` to the scope reason it is testing.
    """
    rec = gov.tolerance_record(ESTIMABLE_COVERAGE, ESTIMABLE_SD_Y, N_DRAWS, N_BINS, None)
    assert rec["coverage_events"] > 0

    assert rec["reference"] is None
    assert rec["naive_binomial"] is None
    assert rec["design_effect"] is None
    assert rec["se_inflation_factor"] is None
    assert rec["variance_design_effect"] is None
    assert rec["band_2sd_proposal_only"] is None
    assert rec["z"] is None

    # the measured spread of the mean survives the absence of a reference
    assert rec["sd_coverage"] is not None
    assert isinstance(rec["sd_coverage"], float)
    assert math.isfinite(rec["sd_coverage"])
    assert rec["sd_coverage"] == ESTIMABLE_SD_Y / math.sqrt(float(N_DRAWS))

    assert rec["outcome"] == "NO_REFERENCE"
    assert rec["deff_status"] == "NO_REFERENCE"


def test_outcome_vocabulary_is_closed():
    """Whatever the arguments, ``outcome`` is one of the five literals, and never a lie.

    The cases sweep the branches the record can take -- strong reference, near-null reference,
    no reference, an out-of-range reference (which the record treats as no reference), and both
    degeneracy triggers (a zero spread, and a coverage so small it rounds to zero events) crossed
    with each reference.  Membership is asserted against BOTH the restated vocabulary and the
    implementation's own set, so a widened provider set fails here; and ``DEGENERATE`` may never
    carry the ``NOT_APPLICABLE`` status, which belongs to the near-null branch.
    """
    assert gov.BAND_OUTCOMES == BAND_OUTCOME_VOCABULARY

    cases = [
        (ESTIMABLE_COVERAGE, ESTIMABLE_SD_Y, STRONG_REFERENCE),
        (0.0, ESTIMABLE_SD_Y, STRONG_REFERENCE),
        (ESTIMABLE_COVERAGE, ESTIMABLE_SD_Y, NEAR_NULL_REFERENCE),
        (ESTIMABLE_COVERAGE, ESTIMABLE_SD_Y, None),
        (ESTIMABLE_COVERAGE, ESTIMABLE_SD_Y, 0.0),
        (ESTIMABLE_COVERAGE, ESTIMABLE_SD_Y, 1.0),
        (0.0, 0.0, STRONG_REFERENCE),
        (0.0, 0.0, NEAR_NULL_REFERENCE),
        (0.0, 0.0, None),
        (1.0, ESTIMABLE_SD_Y, STRONG_REFERENCE),
        (ESTIMABLE_COVERAGE, 0.0, NEAR_NULL_REFERENCE),
    ]
    for coverage, sd_y, ref in cases:
        rec = gov.tolerance_record(coverage, sd_y, N_DRAWS, N_BINS, ref)
        assert rec["outcome"] in BAND_OUTCOME_VOCABULARY, rec
        assert rec["outcome"] in gov.BAND_OUTCOMES, rec
        if rec["outcome"] == "DEGENERATE":
            assert rec["deff_status"] != "NOT_APPLICABLE", rec
            assert rec["deff_status"] == "NOT_ESTIMABLE", rec
            assert rec["sd_coverage"] is None, rec
