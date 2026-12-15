"""The two planes that CROSS on screen must agree along the crossing line.

The vis page draws an ``|E|`` cut panel per cut, and those two panels cross along
one x line at the cut position; a page with the plane stack on it also draws an
``|Ez|`` sheet beside them. ``_intersection_verdict`` is the sentence about
whether the pair on screen agrees there, and it is a PURE function over two
descriptors, so every branch can be held still without a plotter:

* different quantities - nothing numeric is attempted;
* a grid that does not land on the same points (node vs cell centre);
* a different instant (a blend, or two stored captures);
* a real measurement, reported honestly whether it is zero or not;
* no line at all - no claim rather than a guessed one.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "server"))

import numpy as np  # noqa: E402

import poc_app  # noqa: E402

NOT_COMPARABLE = "not comparable"


def _desc(**kw):
    """One descriptor, standing on the crossing x line of a 1.2 mm lattice."""
    base = {
        "quantity": "|E|",
        "origin": (10.4, 12.0, 0.6),
        "spacing": (1.2, 1.2, 1.2),
        "step": 300,
        "blended": False,
        "line": np.array([0.0, 1.0, 2.0, 1.0]),
    }
    base.update(kw)
    return base


def test_different_quantities_are_not_comparable_and_nothing_is_measured():
    """|Ez| and |E| are not the same quantity, however alike the samples look."""
    text = poc_app._intersection_verdict(
        _desc(quantity="|Ez|"), _desc(quantity="|E|")
    )

    assert text == "different quantities (|Ez| vs |E|) - not comparable", text
    assert "|delta|" not in text


def test_orthogonal_panels_are_compared_on_the_CROSSING_axis_alone():
    """The two cuts of one lattice differ on y and z by construction.

    Their origins are ``(x_lo, y_mm, off)`` and ``(x_lo, off, z_mm)``: comparing
    all three would call every real crossing uncomparable, so only the axis the
    crossing line runs along is compared.
    """
    y_cut = _desc(origin=(10.4, 12.0, 0.6))
    z_cut = _desc(origin=(10.4, 0.6, 24.0))

    text = poc_app._intersection_verdict(y_cut, z_cut, axis="x")

    assert text == "planes agree at the crossing: max |delta| = 0 on 4 points", (
        text
    )


def test_a_grid_that_does_not_land_on_the_same_points_is_not_comparable():
    """Node vs cell centre: half a cell apart, so no sample is shared."""
    shifted = poc_app._intersection_verdict(
        _desc(), _desc(origin=(10.4 + 0.6, 12.0, 0.6))
    )
    finer = poc_app._intersection_verdict(_desc(), _desc(spacing=(0.6, 1.2, 1.2)))

    assert shifted == (
        "different grid anchoring (node vs cell centre) - not comparable"
    ), shifted
    assert finer == shifted, finer


def test_a_blend_is_a_different_instant_and_says_so():
    text = poc_app._intersection_verdict(_desc(), _desc(blended=True))

    assert text == "different instant (one is a blend) - not comparable", text


def test_two_stored_captures_are_different_instants_and_do_not_blame_a_blend():
    """A step mismatch is a different instant, and NOT a blend that never was."""
    text = poc_app._intersection_verdict(_desc(step=300), _desc(step=400))

    assert text == "different instants (step 300 vs 400) - not comparable", text
    assert "blend" not in text


def test_a_real_delta_is_reported_honestly_rather_than_called_agreement():
    a = _desc(line=np.array([0.0, 1.0, 2.0, 1.0]))
    b = _desc(line=np.array([0.0, 1.5, 2.0, 1.0]))

    text = poc_app._intersection_verdict(a, b)

    assert text.startswith("planes do not agree at the crossing:"), text
    assert "0.5" in text, text
    assert "on 4 points" in text, text
    assert "25% of peak" in text, text


def test_a_delta_inside_the_tolerance_still_prints_its_measured_value():
    a = _desc(line=np.array([0.0, 1.0, 2.0, 1.0]))
    b = _desc(line=np.array([0.0, 1.0, 2.0 + 1e-12, 1.0]))

    text = poc_app._intersection_verdict(a, b)

    assert text.startswith("planes agree at the crossing:"), text
    assert "on 4 points" in text, text


def test_no_line_makes_no_claim():
    """Without both lines there is no measurement, so there is no sentence."""
    assert poc_app._intersection_verdict(_desc(line=None), _desc()) == ""
    assert poc_app._intersection_verdict(_desc(), _desc(line=None)) == ""


def test_mismatched_or_unusable_lines_make_no_claim():
    assert poc_app._intersection_verdict(
        _desc(), _desc(line=np.array([0.0, 1.0]))
    ) == ""
    assert poc_app._intersection_verdict(
        _desc(), _desc(line=np.array([0.0, np.nan, 2.0, 1.0]))
    ) == ""
    assert poc_app._intersection_verdict(
        _desc(), _desc(line=np.array([]))
    ) == ""


class _FakeGrid:
    """Just enough of a pyvista ImageData for the two panel helpers."""

    def __init__(self, origin, spacing, dimensions, values, name=None):
        self.origin = tuple(origin)
        self.spacing = tuple(spacing)
        self.dimensions = tuple(dimensions)
        self.point_data = {
            (poc_app.CUT_PANEL_SCALARS if name is None else name):
                np.asarray(values, dtype=float)
        }


def _panel(axis, nx, nj, nk, j, k, line, spacing=1.2, x_lo=10.4):
    """One cut panel whose CROSSING line carries ``line``."""
    if axis == "y":
        dimensions = (nx, 1, nk)
        origin = (x_lo, 12.0, 0.6)
        cube = np.zeros((nk, 1, nx), dtype=float)
        cube[k, 0, :] = line
    else:
        dimensions = (nx, nj, 1)
        origin = (x_lo, 0.6, 24.0)
        cube = np.zeros((1, nj, nx), dtype=float)
        cube[0, j, :] = line
    grid = _FakeGrid(origin, (spacing, spacing, spacing), dimensions, cube.ravel())
    return {
        "axis": axis,
        "j": int(j),
        "k": int(k),
        "origin": origin,
        "spacing": (spacing, spacing, spacing),
        "grid": grid,
        "shown": (0, 0, 0.0),
    }


def _layer(panels):
    return {"volume_layer": {"panels": list(panels)}}


def test_the_two_cut_panels_agree_at_the_crossing_they_share():
    """The two panels read the same line off the same field, so they agree."""
    line = np.array([0.5, 1.5, 3.0, 2.0, 0.25])
    panels = [
        _panel("y", 5, 7, 9, j=3, k=4, line=line),
        _panel("z", 5, 7, 9, j=3, k=4, line=line),
    ]

    text = poc_app._crossing_verdict(
        {}, _layer(panels), "xcut", {}, families=("xcut",)
    )

    assert text == (
        "planes agree at the crossing: max |delta| = 0 on 5 points"
    ), text


def test_a_visible_sheet_against_a_cut_panel_is_compared_by_quantity():
    """The preferred pair is the sheet the reader is asked to read with it."""
    line = np.array([0.5, 1.5, 3.0, 2.0, 0.25])
    panels = [
        _panel("y", 5, 7, 9, j=3, k=4, line=line),
        _panel("z", 5, 7, 9, j=3, k=4, line=line),
    ]
    sheet_grid = _FakeGrid((10.4, 12.0, 0.0), (1.2, 1.2, 1.2), (5, 1, 9), np.zeros(45))
    sheets = {"ez": {"family": "ycut", "grid": sheet_grid}}

    text = poc_app._crossing_verdict(
        sheets, _layer(panels), "xcut", {}, families=("xcut", "ycut")
    )

    assert text == "different quantities (|Ez| vs |E|) - not comparable", text


def test_a_sheet_that_is_not_on_screen_is_not_the_pair():
    line = np.array([0.5, 1.5, 3.0, 2.0, 0.25])
    panels = [
        _panel("y", 5, 7, 9, j=3, k=4, line=line),
        _panel("z", 5, 7, 9, j=3, k=4, line=line),
    ]
    sheet_grid = _FakeGrid((10.4, 12.0, 0.0), (1.2, 1.2, 1.2), (5, 1, 9), np.zeros(45))
    sheets = {"ez": {"family": "ycut", "grid": sheet_grid}}

    text = poc_app._crossing_verdict(
        sheets, _layer(panels), "xcut", {}, families=("xcut",)
    )

    assert text.startswith("planes agree at the crossing:"), text


def test_both_sheets_on_screen_are_measured_against_each_other():
    """BOTH |Ez| families visible: the pair is the two SHEETS, not a badge.

    The |E| cut panels are on screen too, and pairing a sheet with one of them
    would only ever print "different quantities" - the sheets meet along a z
    line of ONE node-anchored lattice, so that is the pair that gets measured.
    """
    line = np.array([0.5, 1.5, 3.0, 2.0, 0.25])
    panels = [
        _panel("y", 5, 7, 9, j=3, k=4, line=line),
        _panel("z", 5, 7, 9, j=3, k=4, line=line),
    ]
    z_line = np.array([0.5, 1.5, 3.0, 2.0, 0.25, 1.0, 0.75, 0.5, 0.25])
    flat = np.zeros((9, 1, 5), dtype=float)
    flat[:, 0, 0] = z_line
    tall = np.zeros((9, 11, 1), dtype=float)
    tall[:, 3, 0] = z_line
    sheets = {
        "y": {
            "family": "ycut",
            "grid": _FakeGrid(
                (10.4, 12.0, 0.6), (1.2, 1.2, 1.2), (5, 1, 9), flat.ravel(),
                name="ez_abs",
            ),
        },
        "x": {
            "family": "xcut",
            "grid": _FakeGrid(
                (10.4, 8.4, 0.6), (1.2, 1.2, 1.2), (1, 11, 9), tall.ravel(),
                name="ez_abs",
            ),
        },
    }

    text = poc_app._crossing_verdict(
        sheets, _layer(panels), "xcut", {}, families=("xcut", "ycut")
    )

    assert text == (
        "planes agree at the crossing: max |delta| = 0 on 9 points"
    ), text
    assert NOT_COMPARABLE not in text


def test_one_panel_and_no_sheet_makes_no_claim():
    line = np.array([0.5, 1.5, 3.0, 2.0, 0.25])
    panels = [_panel("y", 5, 7, 9, j=3, k=4, line=line)]

    assert poc_app._crossing_verdict({}, _layer(panels), "xcut", {}) == ""
    assert poc_app._crossing_verdict({}, {}, "xcut", {}) == ""
    assert (
        poc_app._crossing_verdict(
            {}, _layer(panels), "xcut", {}, volume_enabled=False
        )
        == ""
    )


def test_the_label_is_seeded_and_rendered_beside_the_sample_caption():
    """A field the page never writes must still exist, and must be on the page."""
    root = Path(__file__).resolve().parents[1]
    app = (root / "server" / "poc_app.py").read_text()
    panels = (root / "server" / "um3k_panels.py").read_text()

    assert 'state.intersection_label = ""' in app
    assert 'html_div("{{ intersection_label }}")' in panels
