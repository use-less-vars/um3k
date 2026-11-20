"""Pins the record-locator spellings, the retuned-tone banner and the first-live frame.

WHY THIS FILE EXISTS: ``tests/test_poc_playback.py`` mentions none of these
names - measured, zero hits for ``load_record``, ``_record_candidates``,
``loaded_dump``, ``retuned`` and ``first_live_frame`` - so four shipped
behaviours were pinned by nothing and a one-line regression in any of them would
have gone unnoticed.  This file asserts them directly, against the shipped
objects (no copies, no re-implementation).

The cases are written as LITERALS.  An expected string is never rebuilt from
the code's own f-string, because a test that formats its expectation with the
implementation's format string agrees with the implementation by construction
and would keep passing while both drifted.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (str(REPO_ROOT), str(REPO_ROOT / "server")):
    if _p not in sys.path:
        # the same two entries tests/test_poc_playback.py adds, so `import
        # poc_app` resolves from server/poc_app.py
        sys.path.insert(0, _p)

# In this image pyvista/trame/vtk live in the repo's own venv (its bin/python is
# broken, the site-packages tree is not).  On a host where they are installed
# normally this directory is either absent or already on sys.path, so the block
# is inert there.
_VENV_SITE = REPO_ROOT / ".venv" / "lib" / "python3.12" / "site-packages"
if _VENV_SITE.is_dir() and str(_VENV_SITE) not in sys.path:
    sys.path.append(str(_VENV_SITE))

app = pytest.importorskip(
    "poc_app", reason="poc_app is the module under test; it needs its deps"
)

#: The record the solver's own run writes for ``artifacts/probe/C_probe.npz``
#: (``vis_run_C_probe.json``), with the one block these tests are about.  The two
#: frequencies are the REAL recorded numbers, so the banner literal below is the
#: sentence the page actually shows for this study.
_RETUNED_RECORD = {
    "geometry": {
        "load_netlist_quarter_wave": [
            {
                "name": "stub",
                "declared_tone_retuned": True,
                "declared_hz": 5827786408.327286,
                "f_hz": 6009904733.587513,
            }
        ]
    }
}

#: Copied from a real call, not paraphrased: name, both frequencies at nine
#: decimals in GHz, and the sentence's two fixed halves.
_RETUNED_BANNER = (
    "pulse excitation retuned the analysis tone - stub: declared "
    "5.827786408 GHz, actual 6.009904734 GHz - so the S-parameters shown "
    "are for the retuned tone"
)


# --- 1. the locator's spellings ---------------------------------------------


def test_the_locator_tries_the_solvers_own_vis_run_spelling():
    """``C_probe.npz`` -> ``vis_run_C_probe.json``, the spelling a run writes.

    Membership, not equality: the candidate list may grow (it has grown before,
    this spelling included), and a test that pins the whole list would fail on an
    added spelling that costs nothing.  What may never disappear is this one -
    without it a dump that carries no other sidecar name resolves to NO record.
    """
    candidates = app._record_candidates(Path("/x/C_probe.npz"))
    assert Path("/x/vis_run_C_probe.json") in candidates


def test_an_exact_sibling_record_outranks_the_vis_run_spelling():
    """Order is CONTRACTUAL, because ``load_record`` takes the FIRST existing file.

    For ``build_A_50ohm.npz`` the exact-stem record ``build_A_50ohm.json`` is a
    record that describes this very dump; ``vis_run_build_A_50ohm.json`` is a
    convention that only says the same case was run.  If the vis_run spelling
    were ever moved ahead of the exact stem, a dump sitting beside its own record
    would silently start reading a different file - same page, different plane
    positions - with nothing failing.  Hence index comparison, not set equality.
    """
    candidates = app._record_candidates(Path("/x/build_A_50ohm.npz"))
    exact = candidates.index(Path("/x/build_A_50ohm.json"))
    vis_run = candidates.index(Path("/x/vis_run_build_A_50ohm.json"))
    assert exact < vis_run


# --- 2. end to end through the real locator ---------------------------------


def test_load_record_reads_the_vis_run_record_and_the_banner_quotes_it(tmp_path):
    """A dump with no sidecar but the solver's own spelling still finds its record.

    Before the ``vis_run_`` candidate existed this fixture resolved to ``None``:
    ``load_record`` printed "no study record beside the dump" and every reader of
    the record fell back to silence or to typed-in constants, while the file sat
    right beside the dump.  This test is that regression, end to end, on tmp_path
    only.
    """
    dump = tmp_path / "C_probe.npz"
    dump.write_bytes(b"")  # never opened: the locator only reads beside it
    (tmp_path / "vis_run_C_probe.json").write_text(
        json.dumps(_RETUNED_RECORD), encoding="utf-8"
    )

    record = app.load_record(dump)

    assert isinstance(record, dict), "the vis_run_ record must be found"
    assert app.retuned_tone_banner(record) == _RETUNED_BANNER


# --- 3. the banner stays silent when the record says nothing ----------------


@pytest.mark.parametrize(
    "record",
    [
        pytest.param(None, id="no-record"),
        pytest.param({}, id="empty-record"),
        pytest.param({"geometry": None}, id="null-geometry"),
        pytest.param({"geometry": {}}, id="geometry-without-the-key"),
        pytest.param(
            {"geometry": {"load_netlist_quarter_wave": []}}, id="empty-element-list"
        ),
        pytest.param(
            {"geometry": {"load_netlist_quarter_wave": [{}]}}, id="bare-element"
        ),
        pytest.param(
            {
                "geometry": {
                    "load_netlist_quarter_wave": [
                        {
                            "name": "stub",
                            "declared_tone_retuned": False,
                            "declared_hz": 5827786408.327286,
                            "f_hz": 6009904733.587513,
                        }
                    ]
                }
            },
            id="not-retuned",
        ),
        pytest.param(["not", "a", "dict"], id="record-is-a-list"),
        pytest.param("a string", id="record-is-a-string"),
        pytest.param(42, id="record-is-a-number"),
    ],
)
def test_the_banner_is_silent_when_the_record_says_nothing(record):
    """``""`` - the empty string, never None - is the ordinary answer.

    The widget is built once with the layout and hidden by ``display: none``; a
    None here would reach a Vuetify label as the text "None", so the type is
    asserted as well as the value.  A resistive load has no quarter-wave block at
    all, which is the common case, and it must cost no room on the page.
    """
    banner = app.retuned_tone_banner(record)

    assert isinstance(banner, str)
    assert banner == ""


def test_the_banner_degrades_instead_of_raising_when_a_frequency_is_missing():
    """A retuned element with no frequencies keeps the sentence, invents no number.

    Read off the shipped code rather than guessed: the element is still reported
    (the operator must know the tone moved) and the two numbers are replaced by
    "value not recorded".  What may never happen is a raise, or a 0.000000000 GHz
    made up from a null - which is why "GHz" is asserted absent.
    """
    record = {
        "geometry": {
            "load_netlist_quarter_wave": [
                {"name": "stub", "declared_tone_retuned": True}
            ]
        }
    }

    banner = app.retuned_tone_banner(record)

    assert banner == (
        "pulse excitation retuned the analysis tone - stub: frequency "
        "retuned (value not recorded) - so the S-parameters shown are for "
        "the retuned tone"
    )
    assert "GHz" not in banner


def test_the_banner_names_the_load_when_the_element_has_no_name():
    """The unnamed fallback label is "the load", not an empty slot in the sentence."""
    record = {
        "geometry": {
            "load_netlist_quarter_wave": [
                {"declared_tone_retuned": True, "declared_hz": 1e9, "f_hz": 1e9}
            ]
        }
    }

    assert app.retuned_tone_banner(record) == (
        "pulse excitation retuned the analysis tone - the load: declared "
        "1.000000000 GHz, actual 1.000000000 GHz - so the S-parameters shown "
        "are for the retuned tone"
    )


# --- 4. the first live frame -------------------------------------------------


def test_the_live_threshold_is_pinned():
    """1e-6 V/m: four decades above the float32 round-off of an empty plane."""
    assert app.FIRST_LIVE_EPS == 1e-6


def test_first_live_frame_finds_the_first_frame_above_the_threshold():
    frames = np.zeros((4, 3, 3))
    frames[2] = 1.0
    assert app.first_live_frame(frames) == 2


def test_first_live_frame_is_none_when_no_frame_is_live():
    """None, not 0: "no live frame exists" is a different fact from "frame 0 is it"."""
    assert app.first_live_frame(np.zeros((4, 3, 3))) is None


def test_a_nan_frame_is_never_live():
    """NaN must not count as live.

    ``np.max`` over an all-NaN frame is NaN; ``NaN > eps`` is False anyway, but
    the code states the finiteness check explicitly.  A NaN frame that was taken
    for live would open the page on a blank picture.
    """
    frames = np.zeros((4, 3, 3))
    frames[1] = np.nan
    frames[3] = 2.0
    assert app.first_live_frame(frames) == 3


def test_first_live_frame_zero_is_a_real_answer():
    """0 is a legitimate answer and must not be confused with None.

    Frame 0 live -> 0.  Nothing live -> None.  ``_first_live_position`` floors
    both at 0, but the two are distinct at this level and a "if not position"
    test written here would erase the difference.
    """
    frames = np.zeros((2, 3, 3))
    frames[0] = 1.0
    assert app.first_live_frame(frames) == 0
    assert app.first_live_frame(np.zeros((1, 3, 3))) is None


# --- 5. the one reader of the cached position -------------------------------


def test_the_cached_position_key_is_pinned():
    """The literal, once: a rename in poc_app.py must fail a test, not a page.

    Everything else in this file reaches the key through
    ``app.FIRST_LIVE_FRAME_KEY`` so a rename is a one-line change here; this
    assertion is what makes the rename VISIBLE, because the key is also written
    into ``info`` by ``load_vis`` and read off disk / out of trame by name.
    """
    assert app.FIRST_LIVE_FRAME_KEY == "first_live_frame"


def test_first_live_position_returns_the_cached_value():
    assert app._first_live_position({app.FIRST_LIVE_FRAME_KEY: 3}) == 3


@pytest.mark.parametrize(
    "info",
    [
        pytest.param({}, id="key-absent"),
        pytest.param({app.FIRST_LIVE_FRAME_KEY: None}, id="key-none"),
        pytest.param({app.FIRST_LIVE_FRAME_KEY: -5}, id="key-negative"),
        pytest.param({app.FIRST_LIVE_FRAME_KEY: "three"}, id="key-not-a-number"),
        pytest.param(None, id="info-none"),
        pytest.param(["not", "a", "dict"], id="info-not-a-dict"),
    ],
)
def test_first_live_position_falls_back_to_zero(info):
    """0 covers every "there is no such frame" case, and it is also the honest
    answer for a page whose timeline has nothing better to offer."""
    assert app._first_live_position(info) == 0


def test_first_live_position_coerces_a_numeric_string():
    """NOTE - behaviour differs from the description this file was specified from.

    The task said "non-int (e.g. a string) returns 0".  The shipped reader does
    ``int(info.get(FIRST_LIVE_FRAME_KEY))`` inside a try, so a NUMERIC string is
    accepted and coerced: ``"3"`` -> 3.  Only a string that ``int()`` rejects
    ("three", asserted above) lands on 0.  This asserts what the code does, not
    what was described; the source was deliberately NOT changed to match the
    description.  If the integer-only reading is the intended one, the code needs
    an ``isinstance(..., int)`` guard and this test becomes the failing case.
    """
    assert app._first_live_position({app.FIRST_LIVE_FRAME_KEY: "3"}) == 3
