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
from pathlib import Path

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
