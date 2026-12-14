"""One colour window for the WHOLE animation, computed once and memoised.

WHAT THIS PINS.  The field on screen decays: a clim taken per frame would
renormalise on every step and paint the tail of the pulse as bright as its
leading edge, so the decay the dump records would be invisible.  ``global_clim``
is the one door the page asks for a window through, and it answers from a memo
after the first call.

THE RULE, now that the plane ramp is LOG: the window is ``(peak / 1000, peak)``
- 60 dB under the LARGEST |Ez| anywhere in the clip, over every array and every
frame - drawn through a log lookup table, the same convention the |E| volume
already used (``_volume_abs_global_clim``).  It replaced ``(0, the median of
each frame's p99.5 |Ez|)`` on a LINEAR ramp, whose ceiling was a TYPICAL frame's
percentile: a pulse that peaked above it clipped to the top of the map while its
structure was squeezed into the first few percent of the ramp.

The assertions are FALSIFYING, and each names the failure it catches:

    * call twice fifty times and count the computations - a viewer that
      rescales per frame grows the count on every draw;
    * the window returned is the clip's ``(peak / 1000, peak)``, and the peak is
      the largest cell over EVERY array - a per-array clim (or one that read
      only the first plane) returns the smaller ceiling and fails the equality;
    * the ceiling is the CLIP's peak, not the drawn frame's: the decaying stack
      peaks mid-clip and its last frame is a tail whose own peak is ~1e-17, so a
      frame-local clim answers from the tail (or with the empty placeholder);
    * the floor is POSITIVE, because a log ramp has nowhere to put 0.0 - an
      empty, all-zero or entirely non-finite dump gets the placeholder
      ``(1e-3, 1.0, True)`` rather than a window starting at zero;
    * ONE 150x-hot frame in forty DOES move the whole window, and that trade is
      asserted rather than hidden: a peak-driven scale is NOT spike-robust.

No dump is opened and no plotter is touched: the window is pure arithmetic over
arrays this file builds itself.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (str(REPO_ROOT), str(REPO_ROOT / "server")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import poc_app as app  # noqa: E402

FRAMES = 12


def _decaying_stack() -> np.ndarray:
    """A pulse that decays over the run, as every frame axis in the dumps does."""
    t = np.linspace(0.0, 1.0, FRAMES)
    field = np.ones((9, 6))
    return np.stack(
        [float(np.sin(np.pi * ti)) * np.exp(-2.0 * i / FRAMES) * field
         for i, ti in enumerate(t)]
    )


def _peak(arrays) -> float:
    """The oracle: the LARGEST finite |value| over every array handed in.

    Written here from the DEFINITION, never by calling ``poc_app``, so that it
    can disagree with the implementation it is pinning.  A sample that is not
    finite is ignored rather than allowed to set the window - an infinity is not
    a magnitude a colour scale can be drawn on - and an array with nothing
    finite in it contributes no peak at all.
    """
    peak = 0.0
    for array in arrays:
        block = np.abs(np.asarray(array, dtype=np.float64)).ravel()
        finite = block[np.isfinite(block)]
        if finite.size:
            peak = max(peak, float(finite.max()))
    return peak


def _window(arrays) -> tuple:
    """The oracle: the window the rule promises, from the peak alone.

    ``(peak / 1000, peak, False)`` for a dump that has a peak, and the POSITIVE
    placeholder ``(1e-3, 1.0, True)`` when it has none - a log ramp has nowhere
    to put a floor of 0.0, so the placeholder is a 60 dB decade of its own.
    """
    peak = _peak(arrays)
    if peak <= 0.0:
        return 1.0e-3, 1.0, True
    return peak / 1000.0, peak, False


def test_the_colour_window_is_computed_once_for_the_whole_animation():
    """FALSIFIED BY a per-frame clim, a per-array clim, or a lost memo.

    The 50 redraws below recompute if the answer is not memoised.  The ceiling
    asserted is the CLIP's peak over BOTH families handed in, which is strictly
    above the first family's own peak (a per-array clim returns that smaller
    number and fails), and strictly above the tail frame's own peak (a
    frame-local clim returns the tail or the placeholder and fails).
    """
    data = _decaying_stack()          # the y-cut family, decayed over the run
    louder = _decaying_stack() * 7.0  # a second family, seven times louder

    assert 10.0 ** app.PLANE_LOG_DECADES == pytest.approx(1000.0), (
        f"PLANE_LOG_DECADES is {app.PLANE_LOG_DECADES!r}, not the factor of "
        "1000 (60 dB) the literal below is written for"
    )

    app.GLOBAL_CLIM_CACHE.clear()
    calls_before = app.GLOBAL_CLIM_CALLS

    first = app.global_clim((data, louder))
    for _ in range(50):
        assert app.global_clim((data, louder)) is first, (
            "the same data set answered with a different window object: the "
            "colour scale moved while the animation played"
        )

    computed = app.GLOBAL_CLIM_CALLS - calls_before
    assert computed == 1, (
        f"{computed} window(s) computed for 51 reads of ONE data set: the clim "
        "is not memoised, so a redraw rescaled the picture"
    )

    expected = _window((data, louder))
    assert first[:2] == pytest.approx(expected[:2], rel=1e-12), (
        f"the window {first[:2]!r} is not the clip's (peak / 1000, peak) "
        f"{expected[:2]!r}"
    )
    assert first[0] > 0.0, (
        f"the floor is {first[0]!r}: |Ez| is drawn on a LOG ramp, which has "
        "nowhere to put 0.0"
    )
    assert first[2] is False, (
        "a dump with samples in it was reported as empty, so the page would "
        "draw it as a placeholder picture"
    )

    # ONE window for EVERY array - never per array.  The first family's own
    # window is strictly narrower than the clip's, so an implementation that
    # answered per plane (or from the first plane alone) fails here.
    own_peak = _peak((data,))
    assert 0.0 < own_peak < first[1], (
        f"the first family's own peak {own_peak!r} is not strictly below the "
        f"window's ceiling {first[1]!r}: this assertion could not tell a "
        "per-array clim from a global one"
    )
    assert first[1] == pytest.approx(7.0 * own_peak, rel=1e-12), (
        f"the ceiling {first[1]!r} is not the louder family's peak "
        f"{7.0 * own_peak!r}: the window did not follow the loudest array"
    )

    # ONE window for EVERY frame - never per frame.  The stack peaks in the
    # middle of the clip and its last frame is the decayed tail, whose own peak
    # is ~1e-17: a frame-local clim asked for that frame answers with the
    # placeholder (or with 1e-17), neither of which is the ceiling asserted.
    tail_peak = _peak((data[-1],))
    assert tail_peak < 1.0e-9, (
        f"the decaying stack's tail frame peaks at {tail_peak!r}: this test "
        "could not tell a whole-clip window from the last frame's own"
    )
    assert first[1] > 1.0e9 * tail_peak, (
        f"the ceiling {first[1]!r} is within nine decades of the tail frame's "
        f"own peak {tail_peak!r}: this is a frame-local clim wearing a global "
        "name"
    )


def test_the_memo_is_keyed_on_the_data_not_on_its_shape():
    """FALSIFIED BY a shape-keyed memo: two dumps of one shape would share a clim.

    That failure is silent and wrong on screen - a live solve of the same grid
    would be painted on the previous run's peak - so the memo is keyed on the
    identity of the planes and the arrays are held alive beside the entry.
    """
    quiet = _decaying_stack() * 1.0
    loud = _decaying_stack() * 100.0
    assert quiet.shape == loud.shape, (
        "the two dumps must share their shape, or this test cannot catch a "
        "shape-keyed memo"
    )

    quiet_window = app.global_clim((quiet,))
    loud_window = app.global_clim((loud,))

    assert quiet_window[1] != loud_window[1], (
        f"both data sets were given the window {quiet_window[1]!r}: the memo is "
        "keyed on the shape, not on the data"
    )
    assert quiet_window[:2] == pytest.approx(_window((quiet,))[:2], rel=1e-12)
    assert loud_window[:2] == pytest.approx(_window((loud,))[:2], rel=1e-12)
    assert quiet_window[2] is False and loud_window[2] is False


def test_a_single_huge_spike_now_moves_the_whole_window():
    """FALSIFIED BY any claim of spike-robustness: this window has none.

    THE HONEST TRADE.  Forty typical frames at 1.0 plus ONE frame 150x hotter.
    The window is ``(150 / 1000, 150) = (0.15, 150)``: the single spike sets the
    scale for EVERY frame, including the forty typical ones, whose cells at 1.0
    now sit in the bottom decade of the map.  The rule this one replaced was
    spike-robust on purpose - the median of the per-frame p99.5 |Ez| was 1.0, the
    TYPICAL frame's own number - and that robustness was given up to stop a
    peaked frame reading as flat red.  The robust figure is quoted here only as
    what is NO LONGER promised: a revert to it returns a ceiling of 1.0 and
    fails the ceiling asserted below.
    """
    typical = np.ones((40, 9, 6))
    hot = np.full((1, 9, 6), 150.0)
    stack = np.concatenate([typical, hot], axis=0)

    app.GLOBAL_CLIM_CACHE.clear()
    window = app.global_clim((stack,))

    assert window[:2] == pytest.approx(_window((stack,))[:2], rel=1e-12)
    assert window[1] == pytest.approx(150.0), (
        f"the ceiling {window[1]!r} ignored the 150x-hot frame: a peak-driven "
        "window is expected to follow it, and 1.0 here would be the "
        "median-of-per-frame-percentiles rule this one replaced"
    )
    assert window[0] == pytest.approx(0.15), (
        f"the floor {window[0]!r} is not peak / 1000 = 0.15: the 60 dB window "
        "did not follow the spike either"
    )
    # THE PRICE, asserted: the typical frames' own 1.0 lies inside the window
    # the spike set, in its BOTTOM decade - it is not lifted out of the clip.
    assert window[0] < 1.0 < window[1], (
        f"the typical frames' 1.0 does not lie inside the window "
        f"{window[:2]!r}: the spike did not move the whole scale"
    )
    assert window[1] / window[0] == pytest.approx(1000.0), (
        f"the window {window[:2]!r} is not a 60 dB decade: the floor did not "
        "follow the spike with the ceiling"
    )


def test_an_empty_or_all_zero_dump_gets_a_positive_placeholder_window():
    """FALSIFIED BY a placeholder whose floor is 0.0: a log ramp cannot draw it.

    An empty, all-zero or entirely non-finite dump has no peak of its own, so
    there is no measured window to return - but the page still has to build a
    LOG colour scale, and 0.0 is not a value that ramp can start from.  So the
    placeholder is a 60 dB decade below 1.0 and the flag says the dump is empty,
    rather than letting 1.0 read as a measured peak.
    """
    cases = {
        "all-zero cube": np.zeros((3, 4, 5)),
        "no samples at all": np.zeros((0,)),
        "nothing finite": np.full((2, 3), np.nan),
    }
    for name, array in cases.items():
        app.GLOBAL_CLIM_CACHE.clear()
        calls_before = app.GLOBAL_CLIM_CALLS
        window = app.global_clim((array,))

        assert window == (1.0e-3, 1.0, True), (
            f"{name} was given {window!r}, not the placeholder (0.001, 1.0, "
            "True): |Ez| is drawn on a LOG ramp whose floor must be POSITIVE"
        )
        assert window[0] > 0.0, (
            f"{name} was given the floor {window[0]!r}: a log ramp has nowhere "
            "to put 0.0"
        )
        assert window[1] / window[0] == pytest.approx(1000.0), (
            f"{name} was given {window[:2]!r}, which is not the 60 dB decade "
            "the placeholder is written as"
        )
        assert app.GLOBAL_CLIM_CALLS - calls_before == 1, (
            f"{name} recomputed its placeholder window on the first read"
        )
        assert app.global_clim((array,)) is window, (
            f"{name}'s placeholder window is not memoised"
        )

    # The placeholder is a MISSING peak, not a measured one: ONE cell at 2.5 is
    # enough to replace it with that cell's own 60 dB window.
    app.GLOBAL_CLIM_CACHE.clear()
    measured = app.global_clim((np.array([[2.5]]),))
    assert measured[:2] == pytest.approx((2.5e-3, 2.5), rel=1e-12), (
        f"a dump whose one cell is 2.5 was given {measured[:2]!r}, not its own "
        "(peak / 1000, peak) window"
    )
    assert measured[2] is False, (
        "a dump with a non-zero cell was still flagged empty"
    )
