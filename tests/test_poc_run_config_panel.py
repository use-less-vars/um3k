"""The "Run Config" card: the run form on a dump-backed page, and nothing else.

``server/poc_app.py`` grew one new left-panel card between "Circuit" and
"Action".  It carries one promise, and this module pins it:

* the **run form** (steps, volume stride, dump stride, volume frames, pulse
  frequency, both cut planes, line cells) is absent on a dump-backed page: the
  recording already fixed those numbers, so
  the fields are left off rather than offered-and-ignored.  Since the Clim Mode
  select was removed the form is the card's ONLY content, so on that page the
  section itself is not built: no card, no heading, nothing to open onto.  The
  other half of
  that gate - the form ARRIVING on a page with no field data - is
  ``tests/test_poc_run_config_form.py``: one boot per process is what emits the
  panel, so the two pages are observed in two processes.

The boot recipe, ``_render_doubled`` and ``_silence_view`` are taken from
``tests/test_animation_volume.py``, where they are documented, and the
``state.ready()`` step from ``tests/test_poc_mode_picker.py``.

The widget assertions read what the page EMITTED, by wrapping the real trame
widget classes in recorders that still build the real widget: the panel's
widgets module is a local of ``run_web_vis``, so the emitted calls are the only
honest place to look - and wrapping (rather than replacing) keeps the page's
structure exactly what a user would get.
"""

from __future__ import annotations

import contextlib
import importlib
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (str(REPO_ROOT), str(REPO_ROOT / "server"), str(REPO_ROOT / "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

_VENV_SITE = REPO_ROOT / ".venv" / "lib" / "python3.12" / "site-packages"
if _VENV_SITE.is_dir() and str(_VENV_SITE) not in sys.path:
    sys.path.append(str(_VENV_SITE))

pytest.importorskip("pyvista", reason="the volume is drawn with pyvista")
pytest.importorskip("trame.app", reason="trame serves the page")
pytest.importorskip("trame.ui.vuetify3", reason="run_web_vis builds this UI")

import poc_app as app  # noqa: E402  (after the importorskip guards)

#: The established recipe, reused rather than re-written.
import test_animation_volume as av  # noqa: E402

assert av.app is app, (
    "tests/test_animation_volume.py imported a different poc_app; the recipe "
    "above would boot the wrong module"
)

#: Card headings this panel must sit between.
CARD = "Run Config"
BEFORE_CARD = "Circuit"
AFTER_CARD = "Action"

#: Every widget the card is built from.
WIDGET_NAMES = ("VCard", "VCardTitle", "VCardText", "VSelect", "VTextField", "VAlert")


def _recorder(name, real, records):
    """A stand-in that remembers the call and then builds the real widget."""

    def _make(*args, **kwargs):
        records.append((name, args, kwargs))
        return real(*args, **kwargs)

    return _make


def _widget_holders():
    """Every module whose ``VCard`` etc. a page could be calling.

    ``poc_app`` itself is included because a module-level ``from ... import
    VCard`` would have bound the class there; the vuetify3 modules are included
    because the panel is built from whichever of them ``run_web_vis`` resolved.

    ``trame.widgets.vuetify3`` is materialised FIRST, before anything is
    wrapped.  It is a one-line shim (``from trame_vuetify.widgets.vuetify3
    import *``) that does not exist until ``run_web_vis`` probes for it, so
    importing it while the classes were already wrapped copied the recorders
    into it and left them there for the rest of the process: this module then
    passed alone but starved every later boot of records, which is the
    cross-file order dependence this helper now rules out.
    """
    importlib.import_module("trame.widgets.vuetify3")
    holders = [app]
    for module_name, module in list(sys.modules.items()):
        if module is None or not module_name.endswith("vuetify3"):
            continue
        if hasattr(module, "VCard"):
            holders.append(module)
    return holders


@contextlib.contextmanager
def _recording(records):
    """Record every widget the boot emits, then let the real widget through.

    Every holder is wrapped from, and restored to, the canonical class.
    Restoring to the canonical class rather than to whatever a holder carried
    before is deliberate: it also repairs a shim that an earlier boot left
    holding a recorder.
    """
    holders = _widget_holders()
    restore = []
    try:
        for name in WIDGET_NAMES:
            real = next(
                (
                    getattr(holder, name, None)
                    for holder in holders
                    if isinstance(getattr(holder, name, None), type)
                ),
                None,
            )
            if real is None:
                continue
            for holder in holders:
                if not hasattr(holder, name):
                    continue
                setattr(holder, name, _recorder(name, real, records))
                restore.append((holder, name, real))
        yield records
    finally:
        for holder, name, real in restore:
            setattr(holder, name, real)


def _text(record) -> str | None:
    """The text a widget was given, positional or as children."""
    _name, args, kwargs = record
    if args and isinstance(args[0], str):
        return args[0]
    for key in ("children", "__children"):
        value = kwargs.get(key)
        if isinstance(value, str):
            return value
        if isinstance(value, (list, tuple)) and value and isinstance(value[0], str):
            return value[0]
    return None


def _v_model(record):
    return record[2].get("v_model")



def _titles(records) -> list:
    return [text for text in (_text(r) for r in records if r[0] == "VCardTitle") if text]


@pytest.fixture(scope="module", autouse=True)
def _the_volume_layer_is_on():
    """Opt this module in to the |E| layer its boot asserts on.

    ``SHOW_VOLUME_LAYER_DEFAULT`` (server/poc_app.py:1031) keeps the 3-D |E|
    volume off the page by default, so ``handles["volume_layer"]`` does not exist
    at boot.  Monkeypatched for the whole module rather than inside a test
    because the boot is ``scope="module"`` and has already drawn by then.
    """
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(app, "SHOW_VOLUME_LAYER_DEFAULT", True)
        yield


@pytest.fixture(scope="module")
def volume_boot(tmp_path_factory):
    """One dump-backed boot: its live page AND everything the page emitted."""
    records: list = []
    with av._render_doubled():
        with _recording(records):
            live = av._boot(
                tmp_path_factory.mktemp("run_config_volume"), with_volume=True
            )
        av._silence_view(live)
        # The one framework step the boot double skips: no port was bound, so
        # ``State.flush()`` refuses (``_status.skip_flushing`` while the state is
        # not ready) and a refused flush runs no ``@state.change`` listener.
        # ``ready()`` is trame's own call (tests/test_poc_mode_picker.py:663).
        live.state.ready()
        live.state.flush()  # push the boot writes; no count depends on it
    assert live.state.is_ready, (
        "trame's state.ready() did not mark this page ready, so no flush can "
        "run a listener"
    )
    assert records, (
        "no widget call was recorded during the boot: the recorder did not "
        "reach the module the panel builds its widgets from, so these tests "
        "would pass vacuously"
    )
    return live, records



def test_a_dump_backed_page_builds_no_run_config_section(volume_boot):
    """The section is ABSENT here, not merely empty: the contract moved.

    This test used to assert the opposite - that ``Run Config`` was emitted as
    exactly one heading, sitting between ``Circuit`` and ``Action``.  That was
    true while the card carried MORE than the form: the Clim Mode select, its
    caption and its warning went out unconditionally, so a page with data still
    had something to read under the heading.  The select is gone (the ``|E|``
    layer draws on ONE global range, so there was nothing left to select),
    leaving a card that holds nothing but the form - which this page withholds -
    and a heading over an empty card is a panel that opens onto nothing.  So the
    section is not built at all and its heading leaves the page with it.

    The two NEIGHBOURS are asserted present: the absence below is the card's,
    not a panel that failed to build.
    """
    _live, records = volume_boot
    titles = _titles(records)
    for neighbour in (BEFORE_CARD, AFTER_CARD):
        assert neighbour in titles, (
            f"no {neighbour!r} heading was built, so there is no panel here for "
            f"this test to read the absence of {CARD!r} from. Headings seen: "
            f"{titles}"
        )
    assert titles.count(CARD) == 0, (
        f"the page emitted the {CARD!r} heading {titles.count(CARD)} times with "
        "no form to put under it: a page that already has field data carries "
        f"no Run Config section at all. Headings seen: {titles}"
    )
    assert titles.index(BEFORE_CARD) < titles.index(AFTER_CARD), (
        f"{AFTER_CARD!r} is emitted before {BEFORE_CARD!r}: the headings in "
        f"order are {titles}"
    )



def test_a_dump_backed_page_shows_no_run_form(volume_boot):
    """The recording already fixed those numbers: the fields stay off."""
    _live, records = volume_boot
    emitted = [
        _v_model(record)[0]
        for record in records
        if record[0] == "VTextField" and _v_model(record)
    ]
    for state_name, label, _field in app.RUN_CONFIG_FIELDS:
        assert state_name not in emitted, (
            f"the {label!r} field was drawn on a page that already has field "
            "data, where the value it edits is fixed by the recording"
        )
