"""The play-status line says what the loop is DOING, never what went WRONG.

WHAT THIS PINS.  The page used to have exactly ONE notice channel, and it is the
delivery-error strip: an always-emitted div in the error colour (``#b00020``)
reading "picture not updating: N deliveries in a row failed".  A PLAY LOOP HOLD
is not that.  A hold is the loop deliberately skipping a beat - the view is
still animating, the operator is dragging the playhead, or the paint cap is
throttling the repaint rate - so writing it in the error colour, or into the
element an operator has learned to read as "the picture is broken", would report
a healthy loop as a broken page and make a real freeze beside it
indistinguishable from one.

So there is a SECOND, always-emitted, NEUTRAL element (``#546E7A``) bound to
``state.play_status``, and it is driven from the GATE PATH: a gated beat never
reaches ``_show``, so the publisher ``_show`` drives cannot see a hold at all.
``_PlayStatus`` is the per-RUN decision of what that line says, and the
assertions here are of three kinds:

    * the two sentence builders - a rate is stated only when there IS one
      ('playing - 23 fps' from 23.4, and nothing at all from 0, NaN or a
      non-number), and an unknown hold reason is QUOTED rather than dropped;
    * the ANTI-FLICKER contract, which is the reason the class exists rather
      than two lines of inline string building: ONE gated beat is the paint
      cap's normal cadence and must publish nothing, the SECOND consecutive one
      publishes the hold, a paint resets the streak, and the paint-cap cadence
      (gate, paint, gate, paint) must never show a hold line at all.  The line
      is also change-only: the same text twice writes nothing, because trame
      ships a state patch per assignment;
    * the SOURCE, because the wiring is what the page's behaviour is.  The
      neutral element must exist and must not wear ``#b00020``, the fault strip
      must still be emitted beside it, ``state.play_status`` must exist before
      the layout is built (or the div renders the literal ``{{ play_status }}``),
      and the gate/paint call sites are COUNTED - exactly three ``status.on_gate``
      and exactly one ``status.on_paint`` - so an edit that quietly drops a gate
      fails here instead of going silent on the page.

Nothing here boots the server, builds a layout or touches the plotter: the
sentence builders and ``_PlayStatus`` are pure, so this file needs no pyvista,
no trame and no VTK.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (str(REPO_ROOT), str(REPO_ROOT / "server")):
    if _p not in sys.path:
        # the same two entries tests/test_playback_honesty.py adds, so
        # `import poc_app` resolves from server/poc_app.py
        sys.path.insert(0, _p)

import poc_app as app  # noqa: E402

APP_SOURCE = REPO_ROOT / "server" / "poc_app.py"


# ---------------------------------------------------------------------------
# the two sentences
# ---------------------------------------------------------------------------


def test_playing_line_states_the_achieved_rate():
    """A rate that IS one gets stated, rounded to whole fps: the page's claim
    about what the run achieved, so 23.4 reads as 23 and not as 23.4."""
    assert app._play_status_playing(23.4) == "playing - 23 fps"
    assert app._play_status_playing(10) == "playing - 10 fps"


def test_playing_line_refuses_a_rate_that_is_not_one():
    """0, NaN and a non-number all say NOTHING: 'playing - 0 fps' and
    'playing - nan fps' are both worse than an empty line, and this is the
    sentence that would print them."""
    assert app._play_status_playing(0) == ""
    assert app._play_status_playing(float("nan")) == ""
    assert app._play_status_playing("x") == ""
    assert app._play_status_playing(float("inf")) == ""
    assert app._play_status_playing(-5) == ""


def test_hold_line_names_each_gate_in_the_operators_words():
    """The two gates the play loop can hold at each get a phrase a reader can act
    on, and they are the documented ones - not the internal counter names.

    ``delivery_hold`` is deliberately NOT one any more. The pump still counts it,
    but it no longer holds the beat: trame drops that still for free (before any
    render, publish_image_delivery.py:33-50) and its own ``animate()`` loop paints
    the view meanwhile, so a line saying the loop was waiting on it would describe
    a wait that is not happening. It falls through to the raw-reason quoting, which
    is what pins the removal here.
    """
    assert (
        app._play_status_holding("scrub_hold")
        == "holding - you are dragging the playhead"
    )
    assert app._play_status_holding("paint_cap") == "holding - paint cap"
    assert app._play_status_holding("delivery_hold") == "holding - 'delivery_hold'"


def test_hold_line_quotes_an_unknown_reason_instead_of_dropping_it():
    """A gate nobody documented is STILL a hold: the line quotes the raw reason
    rather than vanishing, because a line that vanished would be the page saying
    nothing about something that happened."""
    assert app._play_status_holding("some_new_gate") == "holding - 'some_new_gate'"


# ---------------------------------------------------------------------------
# one gated beat is not a hold
# ---------------------------------------------------------------------------


def test_one_gated_beat_publishes_nothing():
    """THE ANTI-FLICKER CONTRACT. One gated beat is the paint cap's normal
    cadence at any cap below the loop rate, so it must publish nothing at all -
    a one-beat rule would flip the line at the loop rate."""
    status = app._PlayStatus()
    assert status.on_gate("paint_cap") is None


def test_second_consecutive_gated_beat_publishes_the_hold():
    """Two CONSECUTIVE gated beats ARE a hold (an animation in flight, a drag:
    many beats), and it appears about 80 ms in."""
    status = app._PlayStatus()
    assert status.on_gate("scrub_hold") is None
    assert status.on_gate("scrub_hold") == "holding - you are dragging the playhead"


def test_paint_cap_cadence_never_publishes_a_hold():
    """Gate, paint, gate, paint ... is what a throttled loop does by DESIGN. It
    must never say 'holding', because the achieved rate in the playing line
    already says everything there is to say."""
    status = app._PlayStatus()
    published = []
    for _ in range(10):
        published.append(status.on_gate("paint_cap"))
        published.append(status.on_paint(2, 1.0))
    holds = [text for text in published if text and text.startswith("holding")]
    assert holds == []
    assert published[1] == "playing - 2 fps"


# ---------------------------------------------------------------------------
# a paint is the achieved rate, and every write is change-only
# ---------------------------------------------------------------------------


def test_a_paint_after_a_hold_resets_the_streak_and_states_the_rate():
    """`on_paint` resets the streak, so a hold streak is exactly "gated beats in
    a row": the first delivered paint after a hold replaces the line with the
    rate this run has achieved."""
    status = app._PlayStatus()
    status.on_gate("paint_cap")
    assert status.on_gate("paint_cap") == "holding - paint cap"
    assert status.on_paint(20, 2.0) == "playing - 10 fps"
    # and the streak really was reset: one gate after it is not a hold again
    assert status.on_gate("paint_cap") is None


def test_the_same_line_twice_is_written_once():
    """CHANGE-ONLY. trame ships a state patch per assignment, so a page whose
    loop is behaving - or holding steadily - must cost nothing here."""
    status = app._PlayStatus()
    assert status.on_paint(20, 2.0) == "playing - 10 fps"
    assert status.on_paint(20, 2.0) is None
    status.on_gate("paint_cap")
    assert status.on_gate("paint_cap") == "holding - paint cap"
    assert status.on_gate("paint_cap") is None


def test_no_rate_before_the_run_has_a_span_or_two_paints():
    """A run younger than the minimum span, or one that has painted once, has no
    ACHIEVED rate to claim - so it claims none."""
    status = app._PlayStatus()
    assert status.on_paint(5, app._PLAY_STATUS_MIN_RATE_S / 2.0) is None
    status = app._PlayStatus()
    assert status.on_paint(1, 10.0) is None


def test_reset_clears_the_line_once():
    """Stopping playback must clear the line the stopped run wrote - once, as a
    change, and never again (there is nothing left to say)."""
    status = app._PlayStatus()
    status.on_gate("paint_cap")
    assert status.on_gate("paint_cap") == "holding - paint cap"
    assert status.reset() == ""
    assert status.reset() is None


# ---------------------------------------------------------------------------
# the wiring the page actually depends on
# ---------------------------------------------------------------------------


def _source() -> str:
    return APP_SOURCE.read_text(encoding="utf-8")


def test_neutral_element_exists_and_is_not_the_error_colour():
    """The play-status div is ALWAYS EMITTED and NEUTRAL: bound to
    ``{{ play_status }}`` in blue-grey, with no ``#b00020`` anywhere in its
    style - a hold is not a fault and must never wear the fault's colour."""
    source = _source()
    marker = '"{{ play_status }}"'
    assert marker in source
    index = source.index(marker)
    window = source[index: index + 400]
    assert "#546E7A" in window
    assert "#b00020" not in window


def test_fault_strip_is_still_emitted_beside_it():
    """The two elements are SEPARATE and both survive: the red delivery strip is
    the page's fault channel and this change must not have folded it away."""
    source = _source()
    assert '"{{ delivery_notice }}"' in source
    assert "_emit_delivery_notice()" in source
    assert "_emit_play_status()" in source
    # ...and the neutral one is built AFTER the fault strip, before the VRow
    assert source.index("_emit_delivery_notice()\n") < source.index(
        "                        _emit_play_status()\n"
    )


def test_play_status_state_exists_before_the_layout_is_built():
    """The state name has to exist BEFORE the layout, or the div renders the
    literal ``{{ play_status }}`` on the first paint."""
    source = _source()
    layout_at = source.index("with SinglePageLayout(server) as layout:")
    assert source.index('    state.play_status = ""\n') < layout_at
    assert source.index('state.play_status = state.play_status or ""\n') < layout_at


def test_every_gate_site_and_the_one_paint_site_publish():
    """THE COUNTED WIRING. Two gate sites and exactly one delivered-paint site
    call the publisher; an edit that drops one of them goes silent on the page,
    so it fails HERE.

    There were THREE until the delivery hold was withdrawn: a beat the view's own
    animation answers for now advances and paints instead of holding, so there is
    no hold to announce and the count of gate sites must shrink with it.
    """
    source = _source()
    assert source.count("status.on_gate(") == 2
    assert source.count("status.on_paint(") == 1
    for reason in ("scrub_hold", "paint_cap"):
        assert source.count('status.on_gate("' + reason + '")') == 1
    # a per-RUN instance, made beside the paint counter it reports on
    assert "status = _PlayStatus()" in source
    # and stopping playback clears the line the stopped run left behind
    assert '_publish_play_status("")' in source


def test_the_publisher_is_change_only_and_never_raises():
    """The publisher is the same shape as the delivery one: None means "nothing
    to say this beat", everything else is compared before it is assigned."""
    source = _source()
    start = source.index("def _publish_play_status(text)")
    body = source[start: start + 1400]
    assert "if text is None:" in body
    assert "if state.play_status != text:" in body


def test_rate_is_derived_from_this_run_not_from_the_session_counters():
    """WHY the class takes ``painted`` and ``elapsed_s`` as ARGUMENTS: the
    profile counters (``_PROFILE['counts']['*_hold']``) are session-cumulative -
    nothing calls ``_profile_reset`` - so a per-run rate or hold count taken from
    them would describe every run so far. The numbers come from locals of the
    loop instead."""
    source = _source()
    assert "status.on_paint(painted, loop.time() - t0)" in source
    code = app._PlayStatus.on_paint.__code__
    params = list(code.co_varnames[: code.co_argcount])
    assert params == ["self", "painted", "elapsed_s"]
    # the thresholds are real numbers, not placeholders
    assert math.isfinite(app._PLAY_STATUS_MIN_RATE_S)
    assert int(app._PLAY_STATUS_HOLD_BEATS) == 2
