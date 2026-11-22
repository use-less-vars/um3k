"""Environment hygiene for the suite: nothing here is itself tested.

A knob exported in the operator's shell must not change what a test observes, and
a test must not leak a knob into the next test sharing the process.
"""

from __future__ import annotations

import os

import pytest

# Every variable the application reads, derived by scanning server/ and emfit/;
# test_hermeticity.py re-derives the list and fails when a new knob is added.
APPLICATION_KNOBS: tuple[str, ...] = (
    "EMFIT_BIN_DUMP",
    "EMFIT_FORCE_PYTHON",
    "EMFIT_PLANE_CAPTURE",
    "EMFIT_STUDY_OUT",
    "OMP_NUM_THREADS",
    "POC_DUMP_ACTORS",
    "POC_IMAGE_ENCODING",
    "POC_IMAGE_QUALITY",
    "POC_LOCAL_VIEW",
    "POC_MSAA",
    "POC_NO_VTK_PATCH",
    "POC_PROFILE",
    "POC_SHOW_VOLUME",
    "POC_TICK_STALL",
    "POC_TIMING",
)

# Names something other than the test writes into os.environ by itself, so a
# test cannot be blamed for them: importing emfit pins the BLAS thread counts
# (emfit/_env.py:pin_threads, called from emfit/__init__.py) and
# trame_server.core.Server.__init__ sets WSLINK_READY_MSG.  Excused from the
# leak check below, and put back afterwards so they cannot outlive the test.
_WRITTEN_BY_IMPORT = (
    "MKL_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
    # THE ONE NAME IN BOTH LISTS, deliberately.  ``emfit._env`` READS it, so a
    # test must not inherit it (APPLICATION_KNOBS), and ``pin_threads()``
    # WRITES it to "1" on import, so a test cannot be blamed for it.  The
    # overlap costs exactly one check: a test that sets OMP_NUM_THREADS itself
    # is excused below and only put back, never blamed.  The read is also an
    # IMPORT-time one (emfit/_env.py:_REQUESTED_OMP_THREADS), which clearing
    # per test cannot undo - a test that wants a thread request sets it itself.
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "WSLINK_READY_MSG",
)

# "1" reproduces a report that depends on a knob set in the caller's shell.
HONOUR_ENV = "EMFIT_PYTEST_HONOUR_ENV"


@pytest.fixture(autouse=True)
def hermetic_environment():
    """Hand each test a cleared environment and fail on any leak out of it."""
    if os.environ.get(HONOUR_ENV) == "1":
        yield  # honour the ambient environment on purpose: no clear, no check
        return
    original = dict(os.environ)  # what the caller's shell actually looked like
    for name in APPLICATION_KNOBS:
        os.environ.pop(name, None)
    baseline = dict(os.environ)  # the state every test is entitled to start from
    try:
        yield
    finally:
        # Neither the allowlist nor pytest's own bookkeeping can be a test leak.
        skip = {*_WRITTEN_BY_IMPORT, "PYTEST_CURRENT_TEST"}
        now = {k: v for k, v in os.environ.items() if k not in skip}
        before = {k: v for k, v in baseline.items() if k not in skip}
        for name in _WRITTEN_BY_IMPORT:  # excused, but not allowed to persist
            if baseline.get(name) is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = baseline[name]
        if now != before:  # added, changed and removed all count
            leaked = [
                f"{k}({before.get(k, '<unset>')!r}->{now.get(k, '<unset>')!r})"
                for k in sorted(set(before) | set(now)) if before.get(k) != now.get(k)
            ]
            os.environ.clear()
            os.environ.update(original)  # leave the process as we found it
            pytest.fail("os.environ changed under test: " + "; ".join(leaked))
