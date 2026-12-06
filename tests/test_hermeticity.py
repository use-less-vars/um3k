"""Tests for the hermeticity fixtures, and the knob list they rest on.

The second test is the ratchet: it re-derives the environment variables the
application reads from its own source, so a new knob cannot be introduced into
the application without the conftest tuple learning about it.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import pytest

from conftest import _WRITTEN_BY_IMPORT, APPLICATION_KNOBS

# The one allowlisted name whose only writer is an OPTIONAL dependency:
# `trame_server.core.Server.__init__` sets WSLINK_READY_MSG, so the import is
# excused rather than blamed as a leak.  Where that extra is not installed no
# import can write the name, so it is policed by its own test below -- which
# skips, naming the dependency -- instead of the allowlist being called rotten
# for a module that cannot be imported here.
_WRITTEN_BY_OPTIONAL_IMPORT = {"WSLINK_READY_MSG": "trame_server"}

REPO_ROOT = Path(__file__).resolve().parents[1]
SOURCE_FILES = [
    REPO_ROOT / "server" / "poc_app.py",
    *sorted((REPO_ROOT / "emfit").glob("*.py")),
]

# An environment-variable-shaped string literal, e.g. "EMFIT_BIN_DUMP".
_LITERAL = r"['\"]([A-Z][A-Z0-9_]{2,})['\"]"
# A literal handed straight to an accessor: os.environ.get("POC_TIMING").
_ACCESSOR = re.compile(r"(?:os\.environ\.get|os\.getenv|environ\.get)\s*\(\s*" + _LITERAL)
# A literal subscript: environ["POC_TIMING"].
_SUBSCRIPT = re.compile(r"environ\[\s*" + _LITERAL)
# A literal handed to a local wrapper: _env_int("POC_MSAA").
_HELPER = re.compile(r"\b\w*env\w+\(\s*" + _LITERAL)
# An accessor given a name it cannot spell out: os.environ.get(_ENV_KILL).
_INDIRECT = re.compile(r"(?:os\.environ\.get|os\.getenv)\(\s*([A-Za-z_]\w*)\s*[,)]")


def application_knobs_from_source() -> set[str]:
    """Every name the application reads out of the environment.

    Four shapes are recognised: a literal passed to an accessor, a literal
    subscript, a literal passed to a local ``*env*`` wrapper, and an accessor
    given an identifier -- the last resolved through the module-level constant
    (``_ENV_KILL = "POC_NO_VTK_PATCH"``) or tuple of names (``for key in
    _PROFILE_ENV_KEYS:``) that supplies it.
    """
    found: set[str] = set()
    for path in SOURCE_FILES:
        text = path.read_text(encoding="utf-8")
        found.update(_ACCESSOR.findall(text))
        found.update(_SUBSCRIPT.findall(text))
        found.update(_HELPER.findall(text))
        for ident in _INDIRECT.findall(text):
            # A constant holding the real name: NAME = "POC_SOMETHING".
            found.update(re.findall(r"^\s*" + ident + r"\s*=\s*" + _LITERAL, text, re.M))
            # A loop over a tuple of names: for key in _PROFILE_ENV_KEYS.
            for alias in re.findall(r"for\s+" + ident + r"\s+in\s+([A-Za-z_]\w*)\s*:", text):
                for group in re.findall(r"^\s*" + alias + r"\s*=\s*\(([^)]*)\)", text, re.M):
                    found.update(re.findall(_LITERAL, group))
    return found


def test_no_application_knob_is_visible_to_a_test():
    """The caller's shell must not be part of the experiment."""
    visible = sorted(name for name in APPLICATION_KNOBS if name in os.environ)
    assert visible == [], f"knobs from the caller's shell are visible: {visible}"


def test_the_knob_list_covers_every_name_the_application_reads():
    """The ratchet: a new knob in the app fails here until it is declared."""
    found = application_knobs_from_source()
    assert found, "the scan found no environment variables: fix the scan, not the tuple"
    missing = sorted(found - set(APPLICATION_KNOBS))
    assert missing == [], f"read by the application, absent from the tuple: {missing}"


def test_the_import_allowlist_has_not_rotted():
    """An excused name that nothing writes any more must be deleted, not kept."""
    from emfit._env import pin_threads  # importing emfit pins the four counts

    assert set(_WRITTEN_BY_OPTIONAL_IMPORT) <= set(_WRITTEN_BY_IMPORT), (
        "the optional-writer map names something that is not in the allowlist"
    )
    pin_threads()  # run it explicitly: a cached emfit import writes nothing
    required = [
        name for name in _WRITTEN_BY_IMPORT if name not in _WRITTEN_BY_OPTIONAL_IMPORT
    ]
    missing = sorted(name for name in required if name not in os.environ)
    assert missing == [], f"excused but never written; delete these from the allowlist: {missing}"


def test_the_wslink_allowlist_entry_has_not_rotted():
    """The optional half: that import must still write the name it is excused for.

    Skipping here is not a hole in the allowlist ratchet: the names above are
    still policed unconditionally, and this one is policed in full as soon as
    the dependency exists.
    """
    pytest.importorskip(
        "trame_server",
        reason=(
            "trame_server ships with the optional GUI extra `trame` (pip install "
            "'.[gui]'); its import is what writes WSLINK_READY_MSG, so where it "
            "is absent the allowlisted entry has no writer to verify"
        ),
    )
    from trame_server.core import Server  # its __init__ sets WSLINK_READY_MSG

    Server()
    missing = sorted(name for name in _WRITTEN_BY_OPTIONAL_IMPORT if name not in os.environ)
    assert missing == [], f"excused but never written; delete these from the allowlist: {missing}"
