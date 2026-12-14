"""The client-side frame-timing probe and the one line that arms it.

WHAT THIS PINS.  The server-side timing log says when the server PUSHED a
frame; it cannot say when the picture changed.  ``server/web_assets/frame_probe.js``
is the other half: a MutationObserver on ``src`` attributes that counts a
frame each time a ``blob:`` URL lands on an ``<img>`` (trame-vtk delivers every
frame that way, via ``vtkCanvasView.setBackgroundImage``), and keeps the
arrival-to-arrival gaps under ``window.__emfitFrames``.

Three things have to hold for the operator's next run to produce numbers, and
none of them can be seen by a Python test that boots nothing:

    * the asset is there and is not an empty file;
    * the registration line in ``server/poc_app.py`` names BOTH scripts, with
      the probe AFTER ``keyboard.js`` - the serve directory is already mounted,
      so a second script needs only its entry in the ``scripts`` list, and a
      silently truncated list loses the probe with no error anywhere;
    * the probe is inert outside the page: it registers itself under
      ``window.__emfitFrames`` with a ``summary`` function and it makes NO
      network call - a timing probe that phoned home would be a second, silent
      client of the server it is measuring.

The application source is read by SUBSTRING and REGEX only - never executed,
never imported, never dumped.
"""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
ASSET = REPO_ROOT / "server" / "web_assets" / "frame_probe.js"
APP_SOURCE = REPO_ROOT / "server" / "poc_app.py"

KEYBOARD_SCRIPT = "__trame_kbd/keyboard.js"
PROBE_SCRIPT = "__trame_kbd/frame_probe.js"

_SCRIPTS_LIST = re.compile(r'"scripts"\s*:\s*\[([^\]]*)\]')
_NETWORK_CALLS = ("fetch(", "XMLHttpRequest", "sendBeacon")


def _probe_source() -> str:
    return ASSET.read_text(encoding="utf-8")


def _app_source() -> str:
    return APP_SOURCE.read_text(encoding="utf-8")


def test_probe_asset_exists_and_is_not_empty():
    assert ASSET.is_file()
    assert len(_probe_source().strip()) > 0


def test_probe_observes_blob_frame_arrivals():
    source = _probe_source()
    assert "MutationObserver" in source
    assert "blob:" in source
    assert "__emfitFrames" in source


def test_enable_module_scripts_lists_probe_after_keyboard():
    source = _app_source()
    assert "enable_module" in source
    lists = _SCRIPTS_LIST.findall(source)
    assert len(lists) == 1
    listed = lists[0]
    assert f'"{KEYBOARD_SCRIPT}"' in listed
    assert f'"{PROBE_SCRIPT}"' in listed
    assert listed.index(f'"{PROBE_SCRIPT}"') > listed.index(f'"{KEYBOARD_SCRIPT}"')


def test_probe_registers_itself_with_a_summary_function():
    source = _probe_source()
    assert source.count("window.__emfitFrames =") == 1
    assert "function summary(" in source


def test_probe_makes_no_network_call():
    source = _probe_source()
    for needle in _NETWORK_CALLS:
        assert needle not in source
