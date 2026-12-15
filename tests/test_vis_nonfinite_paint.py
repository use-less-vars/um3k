"""A non-finite |Ez| sample is painted at the FLOOR of the window, never its top.

WHAT WAS WRONG.  ``_vis_colour_limit`` has always IGNORED a non-finite sample
when it builds the clip's one 60 dB window (``peak / 1000 .. peak``), but the
buffer actually handed to the mapper kept it: ``_vis_grid`` and the per-frame
repaint in ``_show`` took ``np.abs`` of the stored frame and uploaded it as it
stood.  ``inf`` therefore painted at the TOP of the scale bar - a cell of peak
field that the record does not contain - and a NaN painted as whatever the log
lookup table made of it.

THE RULE NOW.  ``_vis_finite_buffer(data, floor)`` returns ``(values, masked)``:
a non-finite sample is replaced by the FLOOR of the window and never by its top,
and an ALL-FINITE buffer is returned unchanged, so a dump that holds no
non-finite sample paints exactly what it painted before.  The count is stored on
the info dict at load (``color_range_nonfinite``) and named by the EXISTING
scale line - only when it is not zero, so a clean dump's sentence stays
byte-identical and no readout row is added.

No dump is opened and no plotter is touched: every helper here is pure
arithmetic over arrays this file builds itself.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (str(REPO_ROOT), str(REPO_ROOT / "server")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import poc_app as app  # noqa: E402


def _clean_stack() -> np.ndarray:
    """Six frames of a decaying pulse, every sample finite."""
    field = np.ones((5, 4))
    return np.stack([(1.0 / (i + 1)) * field for i in range(6)])


# The scale line as it has always read, for color_range = (0.5, 500.0). Spelled
# out rather than built from the module's own f-string: a test that recomputes
# the expected text from the code it is pinning cannot notice a reworded line.
SCALE_HEAD = (
    "scale: |Ez| 5.0000e-01 .. 5.0000e+02 V/m, a 60 dB LOG window: ONE window "
    "for EVERY frame, floor = the record's largest |Ez| over 1000, the same log "
    "convention the |E| volume uses, so one decade of the field gets an equal "
    "share of the colour map"
)
TAIL_SINGLE = (
    "; 1 stored sample is not finite and painted at the floor of the window, "
    "never at its top"
)
TAIL_MANY = (
    "; 7 stored samples are not finite and painted at the floor of the window, "
    "never at its top"
)


def test_a_finite_buffer_is_painted_exactly_as_it_was() -> None:
    """No non-finite sample: the buffer is the |data| it always was, untouched."""
    stack = _clean_stack()
    frame = np.abs(stack[0])
    buffer, masked = app._vis_finite_buffer(frame, 0.25)
    assert masked == 0, "a finite buffer reported a masked sample"
    assert buffer.shape == frame.shape, "the sheet's shape changed"
    assert buffer.dtype == np.float64
    np.testing.assert_array_equal(buffer, frame)


def test_a_nonfinite_sample_paints_at_the_floor_and_never_at_the_top() -> None:
    """NaN, +inf and -inf all land on the window's FLOOR; nothing tops it."""
    stack = _clean_stack()
    vmin, vmax, empty = app._vis_colour_limit(stack)
    assert empty is False

    dirty = np.abs(stack[0]).copy()
    dirty[1, 2] = np.nan
    dirty[3, 0] = np.inf
    dirty[4, 3] = -np.inf
    # THE DEFECT, stated: this buffer is what the mapper used to be handed, and
    # it carries values no window admits - an inf ABOVE the clip's own ceiling.
    assert not bool(np.all(np.isfinite(dirty)))
    assert float(np.nanmax(dirty)) == np.inf

    info = {"color_range": (vmin, vmax)}
    floor = app._vis_plane_floor(info)
    assert floor == vmin, "the floor a masked sample paints at is not the window's"

    buffer, masked = app._vis_finite_buffer(dirty, floor)
    assert masked == 3, f"expected 3 floored samples, got {masked}"
    assert buffer.shape == dirty.shape, "masking changed the sheet's shape"
    assert bool(np.all(np.isfinite(buffer))), (
        "a non-finite sample reached the mapper: it paints at the top of the bar"
    )
    assert float(np.max(buffer)) <= vmax, (
        f"the masked buffer tops the window: {float(np.max(buffer))!r} > {vmax!r}"
    )
    for cell in ((1, 2), (3, 0), (4, 3)):
        assert buffer[cell] == vmin, (
            f"{cell} painted {buffer[cell]!r}, not the floor {vmin!r}"
        )
    keep = np.isfinite(dirty)
    np.testing.assert_array_equal(buffer[keep], dirty[keep])


def test_the_floor_falls_back_to_the_bottom_of_the_ramp_with_no_window() -> None:
    """A page with no recorded range has no ceiling to paint at: 0.0, not 1."""
    assert app._vis_plane_floor({}) == 0.0
    assert app._vis_plane_floor({"color_range": None}) == 0.0
    assert app._vis_plane_floor({"color_range": (float("nan"), 1.0)}) == 0.0
    assert app._vis_plane_floor({"color_range": (0.25, 250.0)}) == 0.25


def test_the_count_is_the_number_of_samples_the_window_ignored() -> None:
    """The count and the flooring agree about how many samples are non-finite."""
    stack = _clean_stack()
    assert app._vis_nonfinite_count(stack) == 0

    dirty = stack.copy()
    dirty[0, 1, 1] = np.nan
    dirty[2, 0, 0] = np.inf
    dirty[5, 4, 3] = -np.inf
    assert app._vis_nonfinite_count((dirty,)) == 3

    painted = 0
    for frame in dirty:
        _, masked = app._vis_finite_buffer(np.abs(frame), 0.0)
        painted += masked
    assert painted == 3, (
        f"{painted} samples were floored, the window ignored "
        f"{app._vis_nonfinite_count((dirty,))}: the line and the picture disagree"
    )


def test_the_scale_line_is_byte_identical_when_no_sample_is_non_finite() -> None:
    """A clean dump keeps the sentence it always had - no reworded line."""
    info = {"color_range": (0.5, 500.0)}
    assert app._scale_label(info) == SCALE_HEAD
    info["color_range_nonfinite"] = 0
    assert app._scale_label(info) == SCALE_HEAD
    assert "not finite" not in app._scale_label(info)


def test_the_scale_line_names_the_samples_the_window_had_to_ignore() -> None:
    """A dump with non-finite samples says how many, on the SAME line."""
    info = {"color_range": (0.5, 500.0), "color_range_nonfinite": 1}
    assert app._scale_label(info) == SCALE_HEAD + TAIL_SINGLE
    info["color_range_nonfinite"] = 7
    assert app._scale_label(info) == SCALE_HEAD + TAIL_MANY
    assert "\n" not in app._scale_label(info), (
        "the phrase is appended to the one colour-limit line, not a second row"
    )
