"""The play tick's image quality: CHEAP while playing, the still setting afterwards.

WHY THIS FILE EXISTS. At 24 fps it is the tick, not the operator's hand, that pays
for a full-size still: every repaint renders and encodes the whole window. During
playback the view is therefore pointed at the drag's own knobs
(``_INTERACTIVE_QUALITY``/``_INTERACTIVE_RATIO``), and the still settings are put
back on EVERY way out, because the picture the operator PAUSES on has to be the
picture they had before pressing play.

What is pinned here:

* ``_play_view_quality`` really sets the delivery and RETURNS what it replaced -
  read off the delivery rather than assumed. At rest the client sits on the STILL
  quality/ratio (its ``endInteraction`` sends them), so restoring a hard-coded 100
  would silently overrule ``--image-quality``.
* It NEVER raises and never claims: an unreachable helper, or a delivery that did
  not take the values, is ONE stderr line and a ``None``.
* The wrapper that runs the pump restores inside a ``finally`` - a pause, a
  generation bump, a delivery that ends playback and an exception alike - and then
  pushes ONE named still, because nothing else repaints a paused player.

Nothing here boots a server or touches OpenGL: the delivery is a double, and the
wrapper's shape is read off the shipped source.
"""

from __future__ import annotations

import ast
import inspect
from contextlib import contextmanager
from pathlib import Path

import pytest

import poc_app as app


class _Helper:
    """A trame ``Helper`` double: records the RPCs, keeps the quality it was given.

    ``events`` is the ORDER log, which is what proves the replaced setting is read
    BEFORE it is overwritten (the value has to be captured before the write, or the
    restore would put back the cheap values).
    """

    def __init__(self, current=None, explode=None, ignore=False):
        self.current = dict(current if current is not None
                            else {"quality": 98, "ratio": 1.0})
        self.explode = explode
        self.ignore = ignore
        self.events = []

    def get_current_image_quality(self, render_window):
        if self.explode == "read":
            raise RuntimeError("read boom")
        self.events.append(("read", dict(self.current)))
        return dict(self.current)

    def set_image_quality(self, render_window, quality, ratio):
        if self.explode == "set":
            raise RuntimeError("set boom")
        self.events.append(("write", int(quality), float(ratio)))
        if not self.ignore:
            self.current = {"quality": int(quality), "ratio": float(ratio)}


class _Plotter:
    render_window = object()


class _View:
    def __init__(self, helper):
        self._helper = helper
        self.plotter = _Plotter()
        self.updates = 0

    def update(self):
        self.updates += 1


# ---------------------------------------------------------------------------
# a) The delivery call itself.
# ---------------------------------------------------------------------------


def test_the_play_tick_sets_the_cheap_delivery_and_returns_what_it_replaced():
    helper = _Helper()
    replaced = app._play_view_quality(
        _View(helper), app._INTERACTIVE_QUALITY, app._INTERACTIVE_RATIO,
        site="play_start",
    )
    assert helper.current == {"quality": 30, "ratio": 0.5}, helper.current
    assert replaced == {"quality": 98, "ratio": 1.0}, (
        "the replaced setting was not reported, so the caller has nothing to "
        f"restore: {replaced!r}"
    )


def test_the_setting_that_is_replaced_is_read_before_it_is_overwritten():
    helper = _Helper(current={"quality": 85, "ratio": 1.0})
    app._play_view_quality(_View(helper), 30, 0.5, site="play_start")
    assert [event[0] for event in helper.events] == ["read", "write", "read"], (
        f"the delivery was written before it was read: {helper.events!r} - the "
        "restore would then put the CHEAP values back"
    )
    assert helper.events[0][1] == {"quality": 85, "ratio": 1.0}


def test_no_client_is_not_an_error_and_says_nothing(capsys):
    assert app._play_view_quality(None, 30, 0.5, site="play_start") is None
    assert capsys.readouterr().err == ""


def test_a_view_with_no_delivery_is_one_line_and_a_none(capsys):
    class _Bare:
        plotter = None

    assert app._play_view_quality(_Bare(), 30, 0.5, site="play_start") is None
    err = capsys.readouterr().err
    assert "play view quality 30/0.50 at play_start not applied" in err, err


def test_a_helper_that_raises_is_a_thinner_log_line_not_a_dead_run(capsys):
    helper = _Helper(explode="set")
    assert app._play_view_quality(_View(helper), 30, 0.5, site="play_start") is None
    err = capsys.readouterr().err
    assert "not applied" in err and "set boom" in err, err


def test_a_delivery_that_ignored_the_values_is_reported_not_assumed(capsys):
    """``set_view_quality`` answers ``{"error": ...}`` and the helper drops it."""
    helper = _Helper(ignore=True)
    assert app._play_view_quality(_View(helper), 30, 0.5, site="play_start") is None, (
        "a delivery that did not take the values was reported as applied"
    )
    err = capsys.readouterr().err
    assert "not applied" in err and "still reads" in err, err


def test_the_returned_setting_has_the_shape_set_image_quality_takes():
    """The dict is the restore call's arguments, as trame's own start/stop_animation."""
    helper = _Helper(current={})
    replaced = app._play_view_quality(_View(helper), 30, 0.5, site="play_start")
    assert replaced == {"quality": 100, "ratio": app._STILL_RATIO}, replaced
    helper.current = {"quality": 60, "ratio": 0.75}
    helper.events.clear()
    app._play_view_quality(_View(helper), replaced["quality"], replaced["ratio"],
                           site="play_end")
    writes = [event for event in helper.events if event[0] == "write"]
    assert writes == [("write", 100, app._STILL_RATIO)], writes


# ---------------------------------------------------------------------------
# b) The wrapper's shape, read off the shipped source.
# ---------------------------------------------------------------------------


def _wrapper_node():
    """The ``_play_loop`` task wrapper inside ``run_web_vis``.

    It is a CLOSURE, so there is no module attribute to inspect; the node is found
    inside the function that defines it. Nothing here runs the coroutine.
    """
    tree = ast.parse(Path(app.__file__).read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "run_web_vis":
            for child in ast.walk(node):
                if isinstance(child, ast.AsyncFunctionDef) and child.name == "_play_loop":
                    return child
    return None


def _calls_in(nodes, name):
    if not isinstance(nodes, list):
        nodes = [nodes]
    found = []
    for node in nodes:
        for sub in ast.walk(node):
            if (isinstance(sub, ast.Call) and isinstance(sub.func, ast.Name)
                    and sub.func.id == name):
                found.append(sub)
    return found


def _strings(call):
    """Every string this call spells, positional or keyword.

    The site is passed POSITIONALLY to ``_push_still`` and as ``site=`` to
    ``_play_view_quality``, so both shapes have to be read.
    """
    parts = [kw.value for kw in call.keywords] + list(call.args)
    return {
        node.value
        for node in parts
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
    }


def test_the_pump_is_run_under_a_restore_that_a_raise_cannot_skip():
    wrapper = _wrapper_node()
    assert wrapper is not None, "no async _play_loop inside run_web_vis"

    guarded = [
        node for node in ast.walk(wrapper)
        if isinstance(node, ast.Try) and node.finalbody
        and _calls_in(node.body, "_play_loop_body")
    ]
    assert len(guarded) == 1, (
        f"{len(guarded)} try/finally blocks around _play_loop_body, expected 1: an "
        "exception in the pump would leave the view on the CHEAP setting"
    )
    finally_body = guarded[0].finalbody

    restores = [
        call for call in _calls_in(finally_body, "_play_view_quality")
        if "play_end" in _strings(call)
    ]
    assert restores, "the finally does not put the still setting back"

    stills = [
        call for call in _calls_in(finally_body, "_push_still")
        if "play_restore" in _strings(call)
    ]
    assert stills, (
        "no still is pushed after the restore: nothing repaints a paused player, "
        "so the operator would pause ON the cheap frame"
    )


def test_the_cheap_set_is_made_before_the_guard_not_inside_it():
    """A raise while setting up must still leave a restore behind."""
    wrapper = _wrapper_node()
    guard = [
        node for node in ast.walk(wrapper)
        if isinstance(node, ast.Try) and node.finalbody
        and _calls_in(node.body, "_play_loop_body")
    ][0]
    cheap = [
        call for call in _calls_in(wrapper, "_play_view_quality")
        if "play_start" in _strings(call)
    ]
    assert len(cheap) == 1, f"{len(cheap)} play_start calls, expected 1"
    assert cheap[0].lineno < guard.lineno, (
        "the cheap set is not made before the guarded pump: the replace would be "
        "lost when the pump is entered"
    )


def test_the_wrapper_runs_the_pump_it_is_named_after():
    source = inspect.getsource(app)
    assert "async def _play_loop_body(" in source
    assert source.count("asyncio.create_task(_play_loop(generation))") == 1, (
        "the play trigger no longer schedules the wrapper"
    )


# ---------------------------------------------------------------------------
# c) The per-tick re-assert: the browser writes the SAME slot the tick writes.
# ---------------------------------------------------------------------------
#
# ``trame-vtk.js`` does not know a play tick from an operator drag: it writes
# the view's one quality/ratio pair at component setup, on startInteraction, on
# mount and on every interactor EndAnimation. A cheap pair set once at play
# start is therefore overwritten mid-playback and the window jumps back to full
# size - the operator's own report. So the play loop HOLDS the pair it wants and
# every render tick re-asserts it, writing only when it really drifted.


def _fresh_play_view(helper=None):
    """A view with the play pair HELD, on a clean slate for the drift log."""
    app._PLAY_QUALITY.clear()
    app._PLAY_QUALITY_DRIFT.clear()
    view = _View(helper if helper is not None else _Helper())
    app._hold_play_quality(view, app._INTERACTIVE_QUALITY, app._INTERACTIVE_RATIO)
    return view


def _writes(helper):
    return [event for event in helper.events if event[0] == "write"]


def _play_pair_view(helper=None, ratio=0.75):
    """A view held at the CONFIGURED play quality and a CHEAPER play ratio.

    ``_fresh_play_view`` holds ``_INTERACTIVE_*``, which is the "our pair IS the
    browser's pair" case (a deliberate no-op). The cooperation contract only shows
    itself when the two pairs DIFFER, and 100/1.00 against 30/0.50 is what a real
    run has - the constants are held explicitly so a test that moved the runtime
    pair cannot leak into this one.

    The RATIO is the variable half on purpose: the play quality default is now the
    full 100, i.e. the same quality as the browser's own still pair, so at ratio
    1.00 a foreign ``EndAnimation`` write and the play pair would be the SAME pair
    and there would be nothing to put back. ``ratio=0.75`` is the operator's A/B
    (``--play-ratio``) and keeps the two pairs distinct, so the pair under test is
    100/0.75.
    """
    app._PLAY_QUALITY.clear()
    app._PLAY_QUALITY_DRIFT.clear()
    view = _View(helper if helper is not None else _Helper())
    app._hold_play_quality(view, app.PLAY_VIEW_QUALITY_DEFAULT, ratio)
    return view


@contextmanager
def _clock_from(start=1000.0):
    """A monotonic clock the test moves BY HAND, so the grace is a real window.

    The grace is measured off ``time.monotonic`` (through ``_play_clock``), and a
    test that slept through it would be slow and flaky: the clock is replaced and
    advanced in seconds instead. Nothing here counts ticks - that is the point.
    """
    now = [float(start)]
    saved = app._play_clock
    app._play_clock = lambda: now[0]
    try:
        yield now
    finally:
        app._play_clock = saved


def test_no_view_is_held_silently_and_re_asserts_nothing(capsys):
    """There is no client to cheapen: nothing to hold, nothing to write, no line."""
    app._PLAY_QUALITY.clear()
    app._PLAY_QUALITY_DRIFT.clear()
    assert app._hold_play_quality(None, app._INTERACTIVE_QUALITY,
                                  app._INTERACTIVE_RATIO) is None
    assert app._reassert_play_quality(None) is None
    assert app._PLAY_QUALITY == {}, app._PLAY_QUALITY
    assert capsys.readouterr().err == ""


def test_the_steady_state_is_one_read_and_no_write(capsys):
    """THE WHOLE POINT OF THE DESIGN: at 24 fps a pointless write would be the bug.

    A delivery that already reads the play pair must be left alone - one read per
    tick and no RPC - and an int/float spelling of the same pair is NOT drift, or
    the re-assert would write 24 times a second for nothing.
    """
    helper = _Helper(current={"quality": 30.0, "ratio": 0.5})
    view = _fresh_play_view(helper)
    assert app._reassert_play_quality(view) == {"quality": 30, "ratio": 0.5}
    assert [event[0] for event in helper.events] == ["read"], helper.events
    assert capsys.readouterr().err == ""

    helper.current = {"quality": 30, "ratio": 0.5}
    helper.events.clear()
    app._reassert_play_quality(view)
    assert _writes(helper) == [], (
        "an unchanged pair was written again, which pays the cost the cheap pair "
        f"exists to avoid: {helper.events!r}"
    )


def test_one_tick_of_drift_is_one_write_and_one_report(capsys):
    """The operator's report: the browser resets the pair and the window grows.

    The tick puts the pair back exactly once and says so exactly once, naming the
    pair it found and the pair it re-asserted.
    """
    helper = _Helper(current={"quality": 100, "ratio": 1.0})
    view = _fresh_play_view(helper)
    app._reassert_play_quality(view, site="show")
    assert _writes(helper) == [("write", 30, 0.5)], helper.events
    err = capsys.readouterr().err
    assert err.count("\n") == 1, err
    assert "100/1.00" in err and "30/0.50" in err, err


def test_the_same_foreign_pair_is_reported_once_not_once_per_tick(capsys):
    """The client rewrites the slot on EVERY EndAnimation, so the same reset
    arrives again and again: the write repeats, the line does not."""
    helper = _Helper(current={"quality": 100, "ratio": 1.0})
    view = _fresh_play_view(helper)
    app._reassert_play_quality(view)
    helper.current = {"quality": 100, "ratio": 1.0}
    app._reassert_play_quality(view)
    assert _writes(helper) == [("write", 30, 0.5), ("write", 30, 0.5)], helper.events
    err = capsys.readouterr().err
    assert err.count("\n") == 1, (
        f"the same foreign pair was reported more than once: {err!r}"
    )


def test_a_different_foreign_pair_earns_its_own_line(capsys):
    """A second, DIFFERENT reset is a new fact, not a repeat of the first."""
    helper = _Helper(current={"quality": 100, "ratio": 1.0})
    view = _fresh_play_view(helper)
    app._reassert_play_quality(view)
    helper.current = {"quality": 80, "ratio": 0.75}
    app._reassert_play_quality(view)
    err = capsys.readouterr().err
    assert err.count("\n") == 2, err
    assert "80/0.75" in err, err


def test_a_released_view_is_never_re_cheapened(capsys):
    """THE ORDERING CONTRACT: playback's pair must be gone before the still is
    restored, or the ``play_restore`` still would be cheapened again. Release is
    also safe for a handle that was never held and for no handle at all."""
    helper = _Helper(current={"quality": 100, "ratio": 1.0})
    view = _fresh_play_view(helper)
    assert app._release_play_quality(view) == {"quality": 30, "ratio": 0.5}
    helper.events.clear()
    assert app._reassert_play_quality(view) is None
    assert helper.events == [], (
        f"a released view was still written to: {helper.events!r}"
    )
    assert capsys.readouterr().err == ""
    assert app._release_play_quality(_View(_Helper())) is None
    assert app._release_play_quality(None) is None


def test_a_broken_delivery_is_silent_on_the_hot_path(capsys):
    """24 ticks a second: the one line about a delivery that is not there belongs
    to ``_play_view_quality`` at play start, never to this path."""
    helper = _Helper(explode="read")
    view = _fresh_play_view(helper)
    assert app._reassert_play_quality(view) is None
    assert helper.events == [], helper.events

    class _NoPlotter:
        def __init__(self):
            self._helper = _Helper()
            self.plotter = None

    class _NoHelper:
        class plotter:
            render_window = object()

    for broken in (_NoPlotter(), _NoHelper()):
        app._hold_play_quality(broken, 30, 0.5)
        assert app._reassert_play_quality(broken) is None
        assert _writes(getattr(broken, "_helper", _Helper())) == [], (
            f"a view with no delivery was written to: {broken!r}"
        )
    assert capsys.readouterr().err == "", (
        "the hot path logged about a broken delivery, which would flood stderr"
    )


# ---------------------------------------------------------------------------
# d) Where the re-assert sits, read off the shipped source.
# ---------------------------------------------------------------------------


def _function_node(name):
    tree = ast.parse(Path(app.__file__).read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
            return node
    return None


def _in_source_order(nodes, name):
    found = _calls_in(nodes, name)
    found.sort(key=lambda node: (node.lineno, node.col_offset))
    return found


def test_the_tick_re_asserts_the_pair_before_it_pushes():
    """The re-assert has to be in the ONE path every play tick takes, and before
    the push, because the push is what reads the pair out of the slot."""
    node = _function_node("_tick_render_and_push")
    assert node is not None, "no _tick_render_and_push in the shipped source"
    reasserts = _in_source_order(node, "_reassert_play_quality")
    assert len(reasserts) == 1, f"{len(reasserts)} re-asserts in the tick, expected 1"
    pushes = _in_source_order(node, "_push_still")
    assert pushes, "the tick no longer pushes an image"
    assert reasserts[0].lineno < pushes[0].lineno, (
        "the pair is re-asserted after the push: the image that leaves would be "
        "the one the browser asked for"
    )
    assert reasserts[0].args, reasserts[0].lineno
    handle = reasserts[0].args[0]
    assert isinstance(handle, ast.Name) and handle.id == "view_handle", ast.dump(handle)


def test_the_play_pair_is_released_before_the_restore_and_the_still():
    """Ordering is the contract: released first, then the still values restored,
    then the one repaint - so the picture the operator pauses on is the still."""
    wrapper = _wrapper_node()
    assert wrapper is not None, "no async _play_loop inside run_web_vis"
    guard = [
        node for node in ast.walk(wrapper)
        if isinstance(node, ast.Try) and node.finalbody
        and _calls_in(node.body, "_play_loop_body")
    ][0]
    finalbody = guard.finalbody

    released = _in_source_order(finalbody, "_release_play_quality")
    assert len(released) == 1, f"{len(released)} releases in the finally, expected 1"
    restores = [
        call for call in _in_source_order(finalbody, "_play_view_quality")
        if "play_end" in _strings(call)
    ]
    stills = [
        call for call in _in_source_order(finalbody, "_push_still")
        if "play_restore" in _strings(call)
    ]
    assert restores and stills, "the finally no longer restores and repaints"
    assert released[0].lineno < restores[0].lineno, (
        "the play pair is released AFTER the still values are restored"
    )
    assert released[0].lineno < stills[0].lineno, (
        "the play pair is released after the repaint: the paused picture would be "
        "re-cheapened on its way out"
    )

# ---------------------------------------------------------------------------
# e) Never print a claim the code cannot support.
# ---------------------------------------------------------------------------
#
# The re-assert reads the slot in order to COMPARE, so a read with nothing usable
# in it leaves it with no opinion at all: printing ``None/nan`` there was a claim
# about a value nobody saw. The wanted pair is still put back, and the line is
# not printed. The count of browser resets is the other half of the same rule -
# it is recorded on the hot path (where a line per tick would flood stderr) and
# has to be said ONCE, where playback ends, or the record has told nobody.


class _MuteHelper(_Helper):
    """A delivery whose read answers exactly what it was told to, nothing included.

    ``_Helper`` hands back a dict for the slot; this one returns the RAW answer, so
    a read of ``None`` - or of a dict holding no numbers - really reaches the
    re-assert instead of being normalised by the double.
    """

    def __init__(self, answer):
        super().__init__()
        self.answer = answer

    def get_current_image_quality(self, render_window):
        self.events.append(("read", self.answer))
        return self.answer


def test_a_read_with_no_opinion_writes_silently(capsys):
    """``None`` is not a foreign pair: nothing was read, so nothing may be claimed.

    The wanted pair is still put back - cheapening the tick is the whole job - but
    the report is a statement about a value, and this tick never had one.
    """
    helper = _MuteHelper(None)
    view = _fresh_play_view(helper)
    assert app._reassert_play_quality(view) == {"quality": 30, "ratio": 0.5}
    assert _writes(helper) == [("write", 30, 0.5)], helper.events
    assert capsys.readouterr().err == "", (
        "a read that answered nothing was reported as a reset to None/nan"
    )


def test_a_pair_of_non_numbers_is_put_back_without_a_line(capsys):
    """A dict is not a pair: ``{'quality': 'x', 'ratio': None}`` reads no values.

    The old path compared it, wrote, and then formatted ``x`` and ``nan`` into a
    line - two numbers it never had. Unreadable is silent, and the write is the
    same best-effort write, so nothing is lost but the false claim.
    """
    helper = _MuteHelper({"quality": "x", "ratio": None})
    view = _fresh_play_view(helper)
    assert app._reassert_play_quality(view) == {"quality": 30, "ratio": 0.5}
    assert _writes(helper) == [("write", 30, 0.5)], helper.events
    assert capsys.readouterr().err == "", (
        f"a value that was never read was printed as one: {helper.events!r}"
    )


def test_the_end_of_play_says_what_the_browser_did_once_and_only_if_it_did(capsys):
    """The record is kept every tick and shown ONCE, or it is kept for nobody.

    The hot path cannot afford the line (24 ticks a second, all the same event);
    the release is the one place that can say it. Its two counts are separate
    facts, and this case is why: the only event here was a FOREIGN reset, so the
    browser took no interaction at all - one number for both would have said it
    did. A playback the browser never touched has no record and stays silent.
    """
    helper = _Helper(current={"quality": 100, "ratio": 1.0})
    view = _fresh_play_view(helper)
    app._reassert_play_quality(view)
    capsys.readouterr()  # the once-per-foreign-pair line belongs to the tick
    assert app._release_play_quality(view) == {"quality": 30, "ratio": 0.5}
    err = capsys.readouterr().err
    assert err.count("\n") == 1, f"{err!r} - expected ONE summary line"
    assert "the browser took the view quality for 0 interaction(s)" in err, err
    assert "put back 1 time(s)" in err, err

    clean = _fresh_play_view()
    app._release_play_quality(clean)
    assert capsys.readouterr().err == "", (
        "a playback the browser never touched ended in a line about a move it "
        "never saw"
    )


def test_a_steady_tick_after_a_reset_does_not_make_it_two_events(capsys):
    """The SAME foreign pair is one event, however many ticks it lives through.

    The browser rewrites the slot again and again, so the count has to say how
    often the pair was MOVED, not how often a tick happened to see it.
    """
    helper = _Helper(current={"quality": 100, "ratio": 1.0})
    view = _fresh_play_view(helper)
    app._reassert_play_quality(view)
    helper.events.clear()
    app._reassert_play_quality(view)  # the write above already put the play pair back
    assert _writes(helper) == [], helper.events
    capsys.readouterr()
    app._release_play_quality(view)
    err = capsys.readouterr().err
    assert "1 time(s)" in err, (
        f"{err!r} - a steady tick after a reset was counted as a second reset"
    )


# ---------------------------------------------------------------------------
# f) The play pair is a RUNTIME KNOB, and its default is pinned here.
# ---------------------------------------------------------------------------
#
# What a play tick costs used to be a literal copied into the play path; the
# operator A/Bs image quality on the SAME checkout, so the pair is now a module
# runtime value (``_PLAY_VIEW_QUALITY``/``_PLAY_VIEW_RATIO``) seeded from the
# defaults below and written from ``--play-quality``/``--play-ratio``. It stays
# SEPARATE from the drag pair, whose cheapness is the fix for "I can hardly move
# the view" and is not up for A/B.


def test_the_play_pair_defaults_are_the_configured_ones():
    """The defaults are a DECISION, so they are pinned as numbers, not as names."""
    assert app.PLAY_VIEW_QUALITY_DEFAULT == 100
    assert app.PLAY_VIEW_RATIO_DEFAULT == 1.0
    assert app.PLAY_DRAG_GRACE_MS_DEFAULT == 400, (
        "the grace has to outlast the GAP between two notches of one zoom, not "
        f"one tick: {app.PLAY_DRAG_GRACE_MS_DEFAULT} ms"
    )
    assert app._play_view_pair() == (100, 1.0), app._play_view_pair()
    assert app._play_view_pair(None) == (100, 1.0), (
        "a view that is not held has no pair to report, so the no-handle answer "
        "must be the CONFIGURED pair"
    )
    assert app._play_view_pair(_View(_Helper())) is None, (
        "an unheld view reported a pair: a still view would be re-cheapened"
    )
    assert (app._INTERACTIVE_QUALITY, app._INTERACTIVE_RATIO) == (30, 0.5), (
        "the play pair moved the DRAG pair: a drag has to stay cheap"
    )


def test_a_configured_play_pair_is_the_pair_the_tick_re_asserts(capsys):
    """Set the pair, then let the REAL tick run: what leaves is what was configured."""
    before = app._play_view_pair()
    try:
        app._PLAY_QUALITY.clear()
        app._PLAY_QUALITY_DRIFT.clear()
        app._set_play_view_pair(quality=55, ratio=0.75)
        assert app._play_view_pair() == (55, 0.75)
        helper = _Helper(current={"quality": 100, "ratio": 1.0})
        view = _View(helper)
        assert app._hold_play_quality(view) == {"quality": 55, "ratio": 0.75}, (
            "the held pair is not the configured one"
        )
        app._tick_render_and_push(_Plotter(), view, site="show")
        assert _writes(helper) == [("write", 55, 0.75)], helper.events
        err = capsys.readouterr().err
        assert "55/0.75" in err, err
        assert "30/0.50" not in err, (
            f"the tick re-asserted the DRAG pair, not the configured one: {err!r}"
        )
    finally:
        app._set_play_view_pair(*before)
        app._PLAY_QUALITY.clear()
        app._PLAY_QUALITY_DRIFT.clear()


def test_the_play_quality_flag_refuses_a_value_outside_1_to_100():
    """A value the encoder would clamp is a USAGE error, never a silent knob."""
    for bad in (0, 101, -5):
        with pytest.raises(ValueError) as caught:
            app._resolve_play_view_knobs(play_quality=bad)
        message = str(caught.value)
        assert "--play-quality" in message and "1..100" in message, message
    assert app._resolve_play_view_knobs(play_quality=1)["play_quality"] == 1
    assert app._resolve_play_view_knobs(play_quality=100)["play_quality"] == 100
    assert app._resolve_play_view_knobs() == {
        "play_quality": None, "play_ratio": None,
    }, "an unflagged run has no opinion, so the defaults stand"


def test_the_play_ratio_flag_refuses_a_value_outside_0_05_to_1():
    """The ratio is a multiplier on the window: >1 is not offered, 0 is refused."""
    for bad in (0.0, 0.04, 1.01, 2.0):
        with pytest.raises(ValueError) as caught:
            app._resolve_play_view_knobs(play_ratio=bad)
        message = str(caught.value)
        assert "--play-ratio" in message and "0.05..1.0" in message, message
    assert app._resolve_play_view_knobs(play_ratio=0.05)["play_ratio"] == 0.05
    assert app._resolve_play_view_knobs(play_ratio=1.0)["play_ratio"] == 1.0

    class _Parser:
        def __init__(self):
            self.errors = []

        def error(self, message):
            self.errors.append(message)
            raise SystemExit(2)

    class _Args:
        play_quality = None
        play_ratio = 2.0

    parser = _Parser()
    with pytest.raises(SystemExit):
        app._play_view_knobs_or_exit(parser, _Args())
    assert parser.errors and "--play-ratio" in parser.errors[0], parser.errors


def test_the_play_start_line_quotes_the_configured_pair():
    """The trace line must quote the pair IN FORCE - a literal would be a claim."""
    wrapper = _wrapper_node()
    assert wrapper is not None, "no async _play_loop inside run_web_vis"

    lines = []
    for call in _calls_in(wrapper, "_play_trace"):
        if len(call.args) != 1:
            continue
        arg = call.args[0]
        if not (isinstance(arg, ast.BinOp) and isinstance(arg.op, ast.Mod)):
            continue
        fmt = arg.left
        if isinstance(fmt, ast.Constant) and isinstance(fmt.value, str) \
                and "for play (was" in fmt.value:
            lines.append(arg)
    assert len(lines) == 1, f"{len(lines)} play-quality trace lines, expected 1"

    parts = lines[0].right
    assert isinstance(parts, ast.Tuple) and len(parts.elts) == 4, ast.dump(parts)
    names = [part.id for part in parts.elts[:2] if isinstance(part, ast.Name)]
    assert names == ["play_quality", "play_ratio"], (
        f"the line quotes {names} instead of the configured pair, so it could say "
        "'for play' about a quality the run was not using"
    )
    fmt_value = lines[0].left.value
    text = fmt_value % (
        app.PLAY_VIEW_QUALITY_DEFAULT, app.PLAY_VIEW_RATIO_DEFAULT, 100, 1.0,
    )
    assert text == "view quality -> 100/1.00 for play (was 100/1.00)", text


# ---------------------------------------------------------------------------
# g) COOPERATE, DO NOT FIGHT: the browser owns the slot mid-drag.
# ---------------------------------------------------------------------------
#
# ``trame-vtk.js`` writes the SAME quality/ratio pair the play tick writes, and
# what it writes says WHY: ``startInteraction`` sends the view's interactive pair
# (30/0.50 here) because there is a hand on the view and cheap frames are what the
# hand needs, while ``EndAnimation`` sends the full still pair. Re-asserting the
# play pair (100/0.75 here: the full quality at the A/B ratio) over the drag made
# every drag frame a full-size server render - the measured
# 31.2 ms push, and a drag that felt dead. So the interactive pair is HONOURED
# (nothing written, the browser's pair renders the frame) and every other foreign
# pair is still put back. When our pair IS the interactive pair there is nothing to
# yield to, and the old re-assert stands unchanged.

def test_the_browser_keeps_the_view_quality_while_it_is_dragging(capsys):
    """A drag is many ticks of ONE event: nothing written, one line, not 24 a second."""
    helper = _Helper(current={"quality": 30, "ratio": 0.5})
    view = _play_pair_view(helper)
    for _ in range(5):
        app._reassert_play_quality(view, site="show")

    assert _writes(helper) == [], (
        "the drag was overridden: every drag frame is then a full-size server "
        f"render, which is the 31.2 ms push the operator feels: {helper.events!r}"
    )
    assert helper.current == {"quality": 30, "ratio": 0.5}, (
        f"the browser's pair was moved mid-drag: {helper.current!r}"
    )
    err = capsys.readouterr().err
    assert err.count("\n") == 1, (
        f"{err!r} - five drag ticks are ONE interaction, so one line"
    )
    assert "the browser took the view quality for an interaction" in err, err
    assert "30/0.50" in err, err
    assert "100/0.75" not in err, (
        f"the line quotes a pair no write made: {err!r}"
    )


def test_the_play_pair_comes_back_when_the_drag_ends(capsys):
    """``EndAnimation`` sends the full still pair: that IS the slot being put back.

    Once the grace has run out, which is the point of it being a WINDOW: the same
    write that is held inside the window is answered after it.
    """
    helper = _Helper(current={"quality": 30, "ratio": 0.5})
    view = _play_pair_view(helper)
    with _clock_from() as clock:
        app._reassert_play_quality(view)  # the drag: honoured, nothing written
        capsys.readouterr()
        clock[0] += 0.45  # past the 400 ms grace: the hand has left the view

        helper.current = {"quality": 100, "ratio": 1.0}  # EndAnimation
        helper.events.clear()
        app._reassert_play_quality(view, site="show")

    assert _writes(helper) == [("write", 100, 0.75)], (
        f"the drag ended and the play pair was not put back: {helper.events!r}"
    )
    assert helper.current == {"quality": 100, "ratio": 0.75}, helper.current
    err = capsys.readouterr().err
    assert err.count("\n") == 1, err
    assert "100/1.00" in err and "100/0.75" in err, err


def test_the_two_counts_at_stop_are_two_different_facts(capsys):
    """2 drags among 5 drag TICKS: two interactions, and the put-backs are WRITES.

    The number of observations is not either count: the drag was seen five times
    and taken twice, and the play pair was written twice - once per EndAnimation.
    """
    helper = _Helper(current={"quality": 30, "ratio": 0.5})
    view = _play_pair_view(helper)
    with _clock_from() as clock:
        for _ in range(3):  # interaction 1, three drag ticks
            app._reassert_play_quality(view)
        clock[0] += 0.45  # the grace runs out: the hand has left the view
        helper.current = {"quality": 100, "ratio": 1.0}
        app._reassert_play_quality(view)  # EndAnimation 1 -> one write

        helper.current = {"quality": 30, "ratio": 0.5}
        for _ in range(2):  # interaction 2, two drag ticks
            app._reassert_play_quality(view)
        clock[0] += 0.45
        helper.current = {"quality": 100, "ratio": 1.0}
        app._reassert_play_quality(view)  # EndAnimation 2 -> one write

    writes = _writes(helper)
    assert writes == [("write", 100, 0.75), ("write", 100, 0.75)], helper.events
    capsys.readouterr()  # the per-event lines belong to the ticks

    app._release_play_quality(view)
    err = capsys.readouterr().err
    assert err.count("\n") == 1, f"{err!r} - expected ONE summary line"
    assert err.strip() == (
        "[poc_app] play: the browser took the view quality for 2 interaction(s) "
        "- honoured; the play pair was put back 2 time(s); the drag grace held "
        "0 reset(s) back"
    ), err


def test_a_play_pair_that_is_the_drag_pair_yields_to_nothing(capsys):
    """If our pair IS the browser's pair there is nothing to yield to: no-op.

    This is the same setting reached from both sides, so the re-assert behaves
    exactly as it did before the cooperation existed - no write, no line, and a
    foreign still pair still put back.
    """
    helper = _Helper(current={"quality": 30, "ratio": 0.5})
    view = _fresh_play_view(helper)  # holds 30/0.50: the play pair IS the drag pair
    app._reassert_play_quality(view)
    assert _writes(helper) == [], helper.events
    assert capsys.readouterr().err == "", (
        "an interaction was reported for a pair the code never yields to"
    )

    helper.current = {"quality": 100, "ratio": 1.0}
    app._reassert_play_quality(view)
    assert _writes(helper) == [("write", 30, 0.5)], (
        f"a foreign pair was not put back when the pairs coincide: {helper.events!r}"
    )


# ---------------------------------------------------------------------------
# g2) THE GRACE: the hand is honoured for a WINDOW, not for one tick.
# ---------------------------------------------------------------------------
#
# A zoom gesture is a rapid series of short interactions and EVERY notch of it
# ends with the browser writing its own still pair back. Answering that write
# renders a full-size frame between two notches of the same gesture - the
# multi-second lag the operator reports. So an honoured interaction opens a
# window (``--play-drag-grace-ms``, 400 ms by default) in which a foreign pair is
# left alone as well: nothing written, one line. The clock below is the test's
# own, so the window is a real stretch of TIME and not a number of ticks - the
# tick rate is exactly what varies.


def test_a_still_pair_inside_the_grace_is_held_and_written_over_never(capsys):
    """The gap between two notches is not a reset: nothing is written there."""
    helper = _Helper(current={"quality": 30, "ratio": 0.5})
    view = _play_pair_view(helper)
    with _clock_from() as clock:
        app._reassert_play_quality(view)  # the drag: honoured, nothing written
        capsys.readouterr()
        helper.current = {"quality": 100, "ratio": 1.0}  # the notch's still pair
        helper.events.clear()
        clock[0] += 0.10  # well inside the 400 ms window
        app._reassert_play_quality(view, site="show")

        assert _writes(helper) == [], (
            "a full-size frame was rendered between two notches of ONE gesture, "
            f"which is the lag the grace exists to remove: {helper.events!r}"
        )
        assert helper.current == {"quality": 100, "ratio": 1.0}, (
            f"the browser's own write was overruled inside the grace: {helper.current!r}"
        )
    err = capsys.readouterr().err
    assert err.count("\n") == 1, f"{err!r} - one hold is one line, not one per tick"
    assert "held the play pair back for the rest of the drag grace" in err, err
    assert "0.30 s left" in err, (
        f"the line does not quote what is LEFT of the window: {err!r}"
    )

    app._release_play_quality(view)
    summary = capsys.readouterr().err
    assert "the drag grace held 1 reset(s) back" in summary, summary


def test_the_grace_expires_and_then_the_put_back_is_answered(capsys):
    """The window is a WINDOW: the same write is answered once it has passed."""
    helper = _Helper(current={"quality": 30, "ratio": 0.5})
    view = _play_pair_view(helper)
    with _clock_from() as clock:
        app._reassert_play_quality(view)
        capsys.readouterr()
        helper.current = {"quality": 100, "ratio": 1.0}
        clock[0] += 0.41
        helper.events.clear()
        app._reassert_play_quality(view)
        assert _writes(helper) == [("write", 100, 0.75)], (
            f"the grace outlived the 400 ms it is defined as: {helper.events!r}"
        )
        app._release_play_quality(view)
    summary = capsys.readouterr().err
    assert "put back 1 time(s)" in summary, summary
    assert "held 0 reset(s) back" in summary, summary


def test_a_grace_hold_is_counted_as_held_and_never_as_put_back(capsys):
    """A hold is a write that did NOT happen: the two counts may not be merged."""
    helper = _Helper(current={"quality": 30, "ratio": 0.5})
    view = _play_pair_view(helper)
    with _clock_from():  # a clock that never moves: only the window can hold
        app._reassert_play_quality(view)
        helper.current = {"quality": 100, "ratio": 1.0}
        app._reassert_play_quality(view)
        assert _writes(helper) == [], helper.events
        app._release_play_quality(view)
    summary = capsys.readouterr().err
    assert "put back 0 time(s)" in summary, (
        f"a held write was counted as a write: {summary!r}"
    )
    assert "held 1 reset(s) back" in summary, summary


def test_a_drag_grace_of_zero_puts_the_pair_back_immediately(capsys):
    """``--play-drag-grace-ms 0`` is the old behaviour, and it really is off."""
    saved = app._PLAY_DRAG_GRACE_MS
    try:
        app._set_play_drag_grace_ms(0)
        assert app._play_drag_grace_seconds() == 0.0
        helper = _Helper(current={"quality": 30, "ratio": 0.5})
        view = _play_pair_view(helper)
        with _clock_from():  # a clock that never moves: only a disabled grace
            app._reassert_play_quality(view)
            helper.current = {"quality": 100, "ratio": 1.0}
            helper.events.clear()
            app._reassert_play_quality(view)
            assert _writes(helper) == [("write", 100, 0.75)], (
                f"a disabled grace still held the put-back back: {helper.events!r}"
            )
    finally:
        app._set_play_drag_grace_ms(saved)
    err = capsys.readouterr().err
    assert "held the play pair back" not in err, (
        f"the grace was disabled and still held a reset: {err!r}"
    )


# ---------------------------------------------------------------------------
# h) THE RECOGNIZED PAIR IS THE PAIR WE HANDED THE CLIENT.
# ---------------------------------------------------------------------------
#
# ``_interactive_view_kwargs`` CAPS the interactive quality at
# ``_INTERACTIVE_QUALITY``, so a run with ``--image-quality 20`` tells the page
# 20/0.50 - and 20/0.50 is what ``startInteraction`` then writes into the delivery
# slot. Recognizing a drag by equality with the CONSTANTS therefore went dead
# exactly where the run had asked for the cheapest frames: the yield stopped
# happening and playback fought the hand again, silently. The pair is now computed
# once (``_drag_pair``), handed over, and RECORDED, so what play recognizes is by
# construction what we sent - not a second guess at it.

@contextmanager
def _built_with(quality=None):
    """Build a view's drag kwargs and put the recorded pair back afterwards.

    ``_interactive_view_kwargs`` RECORDS the pair it hands over, so a test that
    builds one must not leave that record behind for the next test to trip over.
    """
    saved = app._BROWSER_INTERACTIVE_PAIR
    try:
        yield app._interactive_view_kwargs(quality)
    finally:
        app._BROWSER_INTERACTIVE_PAIR = saved


def test_a_default_run_recognizes_the_pair_it_handed_the_view(capsys):
    """No --image-quality: the drag pair is the constants, and it is honoured."""
    with _built_with(None) as kwargs:
        assert app._browser_interactive_pair() == (30.0, 0.5), (
            "a default run handed the view 30/0.50 and play recognizes "
            f"{app._browser_interactive_pair()}"
        )
        assert (kwargs["interactive_quality"], kwargs["interactive_ratio"]) == (
            30, 0.5,
        ), kwargs

        helper = _Helper(current={"quality": 30, "ratio": 0.5})
        view = _play_pair_view(helper)
        app._reassert_play_quality(view)
        assert _writes(helper) == [], (
            f"the default drag pair was fought: {helper.events!r}"
        )
    assert helper.current == {"quality": 30, "ratio": 0.5}, helper.current
    assert "for an interaction" in capsys.readouterr().err


def test_a_run_below_the_default_quality_still_recognizes_its_own_drag(capsys):
    """--image-quality 20 sends 20/0.50: THAT is the drag; 30/0.50 is a stranger."""
    with _built_with(20), _clock_from() as clock:
        assert app._browser_interactive_pair() == (20.0, 0.5), (
            "the recognized pair did not follow the capped quality "
            f"({app._browser_interactive_pair()}), so this run's own drag is "
            "fought tick by tick - and nothing says so"
        )
        helper = _Helper(current={"quality": 20, "ratio": 0.5})
        view = _play_pair_view(helper)
        for _ in range(3):
            app._reassert_play_quality(view)

        assert _writes(helper) == [], (
            f"the 20/0.50 drag was overridden with the play pair: {helper.events!r}"
        )
        assert helper.current == {"quality": 20, "ratio": 0.5}, helper.current
        err = capsys.readouterr().err
        assert "20/0.50" in err, (
            f"the honoured line quotes a pair this run never sent: {err!r}"
        )

        # The constants are NOT this run's drag pair: an old 30/0.50 write is just
        # another foreign pair, and the play pair goes back over it - once the grace
        # the three drag ticks opened has run out.
        clock[0] += 0.45
        helper.current = {"quality": 30, "ratio": 0.5}
        helper.events.clear()
        app._reassert_play_quality(view)
        assert _writes(helper) == [("write", 100, 0.75)], (
            "a pair this run never wrote was honoured as a drag, so the yield now "
            f"fires on the wrong number: {helper.events!r}"
        )


@pytest.mark.parametrize("quality", [None, 20, 30, 90])
def test_what_play_recognizes_is_exactly_what_the_view_was_built_with(quality):
    """Read off the kwargs themselves, so the two sides cannot drift apart again."""
    with _built_with(quality) as kwargs:
        handed = (
            float(kwargs["interactive_quality"]),
            float(kwargs["interactive_ratio"]),
        )
        assert app._browser_interactive_pair() == handed, (
            f"we handed the view {handed} and play recognizes "
            f"{app._browser_interactive_pair()}: the min() rule is spelled twice, "
            "and the copy that drifts is the one that stops yielding"
        )


def test_with_no_view_built_the_pair_falls_back_to_the_drag_constants():
    """A caller before any view exists gets a pair, not None and not a raise."""
    saved = app._BROWSER_INTERACTIVE_PAIR
    app._BROWSER_INTERACTIVE_PAIR = None
    try:
        assert app._browser_interactive_pair() == (
            float(app._INTERACTIVE_QUALITY),
            float(app._INTERACTIVE_RATIO),
        ), "the fallback is not the pair a view with nothing asked for would get"
    finally:
        app._BROWSER_INTERACTIVE_PAIR = saved


# ---------------------------------------------------------------------------
# h) THE PLAY-EVENT LOG: the negotiation outlives the run.
# ---------------------------------------------------------------------------
# These lines went to stderr only, so "why did the picture jump back to full size
# mid-playback" could not be answered afterwards: poc_timing.log holds the ticks
# and not one word the app said. The file is a SIBLING of that log and has to say
# exactly what stderr said - a log that reworded the line would be a second,
# quieter version of it.


def test_a_play_event_reaches_the_file_with_the_text_stderr_got(
    tmp_path, monkeypatch, capsys,
):
    log = tmp_path / "timing" / "poc_play_events.log"
    monkeypatch.setattr(app, "_PLAY_EVENTS_PATH", log)
    monkeypatch.setitem(app._TIMING, "started", True)

    line = "[poc_app] play: the browser took the view quality for an interaction"
    app._play_say(line)
    written = log.read_text(encoding="utf-8").splitlines()
    assert len(written) == 1, written
    assert written[0].endswith(" | " + line), (
        f"the log line does not end in the message stderr got: {written[0]!r}"
    )

    # A COMPANION of the timing log, not a probe of its own: with the probe not
    # recording, nothing is written at all. The file is NOT append-only across
    # runs though - the first event of a run opens it for writing (see
    # test_the_first_play_event_of_a_run_replaces_the_file), so a test run that
    # does record ticks REWRITES artifacts/timing/poc_play_events.log.
    monkeypatch.setitem(app._TIMING, "started", False)
    app._play_say(line)
    assert log.read_text(encoding="utf-8").splitlines() == written, (
        "a run that records no ticks wrote a play event"
    )

    # APPEND, never truncate: the second playback of the same run is the case
    # the file exists for.
    monkeypatch.setitem(app._TIMING, "started", True)
    app._play_say(line)
    assert log.read_text(encoding="utf-8").splitlines() == [written[0], written[0]]

    assert capsys.readouterr().err == (line + "\n") * 3, (
        "the file may be best-effort; stderr says the line every single time"
    )


def test_a_play_event_that_cannot_be_written_raises_nothing(
    tmp_path, monkeypatch, capsys,
):
    """A DIRECTORY where the log belongs: open() fails, playback must not."""
    monkeypatch.setattr(app, "_PLAY_EVENTS_PATH", tmp_path)
    monkeypatch.setitem(app._TIMING, "started", True)

    line = "[poc_app] play view quality 30/0.50 at play_start not applied"
    app._play_say(line)  # must not raise
    app._play_say(line + " again")  # and the caller carries on
    assert capsys.readouterr().err == (line + "\n") + (line + " again\n"), (
        "an unwritable log swallowed the LINE instead of only the write"
    )
    assert app._PLAY_EVENTS_PATH == tmp_path, "the failure moved the sink"


def test_the_first_play_event_of_a_run_replaces_the_file(tmp_path, monkeypatch):
    """ONE RUN OWNS THE FILE: what an earlier run (or a test run) left is gone.

    The junk was real: a suite that drove real ticks appended 36 lines to the
    operator's file, and a reader could not tell them from a live run's. The
    first event of a process now opens the file for writing, exactly as the
    timing log does, so the top of the file is always THIS run's.
    """
    log = tmp_path / "poc_play_events.log"
    log.write_text(
        "".join(f"tick={n} | left by an earlier run\n" for n in range(3)),
        encoding="utf-8",
    )
    saved = app._PLAY_EVENTS_OPENED
    try:
        monkeypatch.setattr(app, "_PLAY_EVENTS_PATH", log)
        monkeypatch.setitem(app._TIMING, "started", True)
        app._PLAY_EVENTS_OPENED = False

        app._play_say("a first event")

        written = log.read_text(encoding="utf-8").splitlines()
        assert len(written) == 1, (
            "the first event of the run appended to what an earlier run left, so "
            f"the top of the file belongs to nobody in this run: {written!r}"
        )
        assert written[0].endswith(" | a first event"), written

        # AND ONLY THE FIRST: the rest of the run appends, or the file would
        # hold nothing but the latest event.
        app._play_say("a second event")
        assert len(log.read_text(encoding="utf-8").splitlines()) == 2, (
            "every event truncated the file, so a playback's history is gone "
            "the moment the next one is said"
        )
    finally:
        app._PLAY_EVENTS_OPENED = saved
