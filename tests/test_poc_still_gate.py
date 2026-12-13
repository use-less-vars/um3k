"""The still gate must never wedge: an in-flight render cannot own the slot forever.

WHY this suite exists, on its own: the gate at ``poc_app.py:_push_still`` is
pure stdlib and needs no pyvista, no page and no GL - so it is the one place the
"a viewer that looks hung" failure can be pinned down in a millisecond, without
the ~4 s boot the playback suite pays per test.

Measured symptom it fixes: one ``view_handle.update()`` that never returned (a
wedged GL call, a client that stopped reading the socket, an exception raised
inside ``_stall_hook_protocol`` before the guarded block) left the slot owned
forever. Every later request was then recorded as "owed" and returned WITHOUT
rendering, and the tail render it was waiting for belonged to a call that was
never coming back - so the page painted nothing again for the rest of the
session. Two tests here, one per half of the contract:

* ``test_render_that_never_returns_...`` - the frame owed after a wedged render
  must be PAINTED once the abandonment timeout has passed. On the code before
  this change it is swallowed (``update()`` is called once, never twice).
* ``test_hundred_begin_end_owed_cycles...`` - 100 ordinary begin/end/owed cycles
  leave the gate open and empty, so no amount of normal traffic can leak a slot.
"""

import threading
import time

import poc_app


class _WedgedView:
    """A view handle whose FIRST ``update()`` never returns, like a hung GL call."""

    def __init__(self, block_first: bool = True):
        self.block_first = block_first
        self.entered = threading.Event()
        self.release = threading.Event()
        self.updates = 0
        self._lock = threading.Lock()

    def update(self) -> None:
        with self._lock:
            self.updates += 1
            first = self.updates == 1
        if first and self.block_first:
            self.entered.set()
            # 10 s is a test timeout, not a product number: it only has to be
            # longer than the assertions below take. The thread is released
            # explicitly at the end of the test.
            self.release.wait(10)


def _age_the_slot(view_handle, seconds: float) -> None:
    """Move the in-flight slot's clock backwards by ``seconds``.

    WHY rewind the slot and not the clock: patching ``time.monotonic`` would
    patch the process-wide ``time`` module for the duration of the test, and a
    gate that reads a fake clock proves nothing about the one in the app. This
    only makes the slot LOOK as old as a wedged render really is.
    """
    with poc_app._STILL_GATE_LOCK:
        slot = poc_app._STILL_GATE[id(view_handle)]
        slot["started"] -= seconds


def _clear_gate() -> None:
    with poc_app._STILL_GATE_LOCK:
        poc_app._STILL_GATE.clear()


def test_render_that_never_returns_does_not_swallow_the_next_frame(monkeypatch):
    """A wedged render must cost ONE frame, never the rest of the session.

    The failure this pins: the first push enters ``view_handle.update()`` and
    never comes out. The second push arrives, finds the slot taken, records
    itself as owed and returns False - and the tail render that was supposed to
    paint it belongs to a call that will never return. Nothing is ever painted
    again. With the abandonment timeout the second push renders for real.
    """
    monkeypatch.setattr(poc_app, "_delivery_record", lambda *a, **k: None)
    _clear_gate()
    view = _WedgedView()

    wedged = threading.Thread(
        target=poc_app._push_still, args=(view, "wedged"), daemon=True
    )
    wedged.start()
    try:
        assert view.entered.wait(10), (
            "the first push never entered view.update(), so this test is not "
            "measuring a render in flight at all"
        )
        assert id(view) in poc_app._STILL_GATE, (
            "the slot was not taken by the push that is in flight"
        )

        # While the render is young, a second request is coalesced (NOT painted
        # twice) - that is the gate doing its job.
        assert poc_app._push_still(view, "early") is False, (
            "a second push rendered while the first was still inside its grace "
            "period: the coalescing that makes a drag cheap is gone"
        )
        assert view.updates == 1, (
            f"the coalesced push still called view.update() "
            f"({view.updates} updates for 2 pushes)"
        )

        # ...and then the render is in flight past the abandonment timeout.
        _age_the_slot(view, poc_app._STILL_GATE_ABANDON_S + 1.0)
        started = time.monotonic()
        pushed = poc_app._push_still(view, "after-abandon")
        elapsed = time.monotonic() - started
        assert pushed is True, (
            "the frame asked for after a render had been in flight longer than "
            f"_STILL_GATE_ABANDON_S ({poc_app._STILL_GATE_ABANDON_S}s) was "
            "swallowed as 'owed': a wedged render still owns the gate, so this "
            "page never paints again"
        )
        assert view.updates == 2, (
            f"view.update() ran {view.updates} times for the 2nd push: the "
            "abandoned slot was not really released"
        )
        assert elapsed < poc_app._STILL_GATE_ABANDON_S, (
            f"the recovering push waited {elapsed:.2f}s: the abandonment is a "
            "timeout to break a wedge, never a debounce a live render eats"
        )
    finally:
        view.release.set()
        wedged.join(10)

    # The abandoned owner's tail must not have closed the slot out from under
    # the caller that owns the gate now: it ends with an empty gate, so the next
    # request renders immediately.
    assert poc_app._STILL_GATE == {}, (
        f"the gate was left holding {poc_app._STILL_GATE!r} after both renders "
        "returned: a stale owner ended the NEW owner's slot"
    )
    assert poc_app._push_still(view, "after") is True, (
        "the gate is closed for business after a recovery: the next still did "
        "not render"
    )
    assert poc_app._STILL_GATE == {}
    _clear_gate()


def test_hundred_begin_end_owed_cycles_cannot_wedge_the_gate(monkeypatch):
    """100 begin/owed/take/end cycles leave the slot free and the gate open.

    This is the ordinary drag: every cycle takes the slot, is handed ONE owed
    request while it holds it, drains it, and closes. Nothing may accumulate -
    not a slot, not an owed site, not a token - or the hundred-and-first request
    is the one the operator sees hang.
    """
    monkeypatch.setattr(poc_app, "_delivery_record", lambda *a, **k: None)
    _clear_gate()
    handle = object()
    abandoned_before = poc_app._STILL_GATE_ABANDONED

    for cycle in range(100):
        token = poc_app._still_gate_begin(handle, "cut")
        assert token is not None, (
            f"cycle {cycle}: the gate was still owned after a clean close"
        )
        # Mid-flight request: recorded, not rendered, and only the NEWEST counts.
        assert poc_app._still_gate_begin(handle, "frame") is None
        assert poc_app._still_gate_begin(handle, "station") is None
        assert poc_app._still_gate_take(handle, token) == "station", (
            f"cycle {cycle}: the owed render is not the newest site - the tail "
            "render would paint someone else's state"
        )
        assert poc_app._still_gate_take(handle, token) is None, (
            f"cycle {cycle}: the owed render was taken twice, so one state "
            "change would paint two frames"
        )
        poc_app._still_gate_end(handle, token)
        assert poc_app._STILL_GATE == {}, (
            f"cycle {cycle}: closing the gate left {poc_app._STILL_GATE!r}"
        )

    assert poc_app._STILL_GATE_ABANDONED == abandoned_before, (
        "100 clean cycles abandoned a slot: the abandonment path is firing on "
        "renders that DID return"
    )
    token = poc_app._still_gate_begin(handle, "after")
    assert token is not None, "the gate is wedged after 100 ordinary cycles"
    poc_app._still_gate_end(handle, token)
    _clear_gate()


def test_an_abandoned_owner_cannot_close_the_new_owners_slot(monkeypatch):
    """A stale token may neither take owed work nor pop the live slot.

    The wedge is broken by handing the slot to a NEW owner while the old one is
    still inside ``update()``. If the old owner's ``finally`` could pop the slot,
    the gate would report "free" while that render is still running, and two
    renders would overlap - the exact interleaving the gate exists to prevent.
    """
    monkeypatch.setattr(poc_app, "_delivery_record", lambda *a, **k: None)
    _clear_gate()
    handle = object()

    stale = poc_app._still_gate_begin(handle, "wedged")
    assert stale is not None
    _age_the_slot(handle, poc_app._STILL_GATE_ABANDON_S + 1.0)
    fresh = poc_app._still_gate_begin(handle, "second")
    assert fresh is not None, "the abandoned slot was not released"

    # The abandoned owner wakes up and runs its tail.
    assert poc_app._still_gate_take(handle, stale) is None, (
        "the abandoned owner drained owed work that belongs to the new owner"
    )
    poc_app._still_gate_end(handle, stale)
    assert poc_app._STILL_GATE != {}, (
        "the abandoned owner closed the slot the NEW owner is rendering into: "
        "two renders can now overlap"
    )
    assert poc_app._still_gate_begin(handle, "third") is None, (
        "the slot is free while the new owner is still in flight"
    )
    poc_app._still_gate_end(handle, fresh)
    assert poc_app._STILL_GATE == {}
    _clear_gate()
