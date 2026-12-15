"""Tests for the threaded job wrapper, ``server/study_console.StudyJob``.

Fake runners only: every runner below is a function defined in this file, so no
study is solved, no figure is drawn and ``emfit`` is never imported. ``time`` is
used to WAIT on a real thread (a bounded retry loop), never to assume a thread
got somewhere while we were asleep. The singleton ``JOB`` is checked once and
otherwise left alone -- each test builds its own job. A history entry is the
dict ``record_rows`` reads, APPENDED in run order (oldest first), so the page's
table is ``record_rows(job.history)`` with nothing translated on the way --
newest first, because that function reverses for display.
"""
import pathlib
import sys
import threading
import time

_REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import study_console                                    # noqa: E402
from study_console import (                             # noqa: E402
    HISTORY_CAP, JOB, StudyJob, run_study,
)

RESULT_KEYS = {
    "ok", "study", "title", "values", "metrics", "figures", "log", "wall_s",
    "claim",
}
FAILURE_KEYS = RESULT_KEYS | {"status"}

#: The element shape ``record_rows`` reads -- what a history entry IS.
RECORD_KEYS = {"when", "study", "summary", "claim", "ok"}

#: Generous upper bound for the retry loop: a fake run takes milliseconds, and
#: a failure to finish inside this is a job that never finished, not a slow box.
DEADLINE = 5.0


def _minimal(name="fake_study"):
    """The smallest result dict the job and ``format_record`` both accept."""
    return {
        "ok": True,
        "study": name,
        "title": name,
        "values": {},
        "metrics": [],
        "figures": [],
        "log": "",
        "wall_s": 0.01,
        "claim": "RECORD_ONLY",
    }


def _wait_for(predicate, timeout=DEADLINE):
    """Retry ``predicate`` until it holds or the deadline passes -- never a bare sleep."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.005)
    return bool(predicate())


def test_a_fresh_job_is_idle_with_no_result_no_name_and_no_history():
    job = StudyJob()
    assert job.status == "idle"
    assert job.busy() is False
    assert job.poll() is None
    assert job.result is None
    assert job.name == ""
    assert job.submitted == {}
    assert job.history == []


def test_start_runs_the_runner_off_the_calling_thread_and_poll_returns_its_result():
    seen = {}

    def slow(name_or_study, submitted):
        seen["thread"] = threading.current_thread().name
        seen["args"] = (name_or_study, submitted)
        seen["daemon"] = threading.current_thread().daemon
        time.sleep(0.15)
        return _minimal("fake_study")

    job = StudyJob(runner=slow)
    assert job.start("fake_study", {"cells": "8"}) is True

    # start() came straight back: the run is in flight, nothing is finished yet.
    assert job.busy() is True
    assert job.status == "running"
    assert job.name == "fake_study"
    assert job.submitted == {"cells": "8"}
    assert job.result is None
    assert job.poll() is None

    assert _wait_for(lambda: job.status == "done")
    assert job.busy() is False
    assert job.poll() == _minimal("fake_study")

    assert seen["args"] == ("fake_study", {"cells": "8"})
    assert seen["thread"] == "study-run"
    assert seen["thread"] != threading.current_thread().name
    assert seen["daemon"] is True


def test_poll_is_one_shot_and_puts_the_job_back_to_idle():
    job = StudyJob(runner=lambda name_or_study, submitted: _minimal("fake_study"))
    assert job.start("fake_study") is True
    assert _wait_for(lambda: job.status == "done")

    first = job.poll()
    assert first["study"] == "fake_study"
    assert job.status == "idle"
    assert job.poll() is None                  # already handed over
    assert job.poll() is None
    assert len(job.history) == 1               # only the one record, once
    assert job.result == first                 # still the last finished dict


def test_a_second_start_is_allowed_once_the_result_has_been_polled():
    job = StudyJob(runner=lambda name_or_study, submitted: _minimal("fake_study"))
    assert job.start("fake_study") is True
    assert _wait_for(lambda: job.status == "done")
    assert job.poll() is not None

    assert job.status == "idle"
    assert job.start("fake_study") is True
    assert job.busy() is True
    assert _wait_for(lambda: job.status == "done")
    assert job.poll() is not None
    assert len(job.history) == 2


def test_start_refuses_while_a_run_is_in_flight_and_leaves_that_job_untouched():
    gate = threading.Event()
    started = threading.Event()
    calls = []

    def blocked(name_or_study, submitted):
        calls.append(name_or_study)
        started.set()
        gate.wait(DEADLINE)
        return _minimal("first_study")

    job = StudyJob(runner=blocked)
    try:
        assert job.start("first_study", {"cells": "8"}) is True
        assert started.wait(DEADLINE)          # the first run is really running
        assert job.busy() is True

        assert job.start("second_study", {"cells": "9"}) is False
        assert job.name == "first_study"
        assert job.submitted == {"cells": "8"}
        assert job.result is None
        assert job.status == "running"
        assert calls == ["first_study"]        # the refused start ran nothing
    finally:
        gate.set()

    assert _wait_for(lambda: job.status == "done")
    assert job.poll()["study"] == "first_study"
    assert job.name == "first_study"
    assert calls == ["first_study"]
    assert len(job.history) == 1
    (record,) = job.history
    assert set(record) == RECORD_KEYS
    assert record["study"] == "first_study"
    assert record["ok"] is True
    assert "study=first_study" in record["summary"]
    assert "second_study" not in record["summary"]


def test_a_raising_runner_is_a_failed_result_and_never_leaves_the_job_stuck():
    def boom(name_or_study, submitted):
        raise RuntimeError("fake runner exploded")

    job = StudyJob(runner=boom)
    before = len(job.history)
    assert job.start("fake_study", {"cells": "8"}) is True

    assert _wait_for(lambda: job.status == "done")
    assert job.status == "done"                # not left at "running"
    assert job.busy() is False

    result = job.poll()
    assert result is not None                  # a failure is still a result
    assert set(result) == FAILURE_KEYS
    assert result["ok"] is False
    assert result["study"] == "fake_study"
    assert result["claim"] == "RECORD_ONLY"
    assert result["metrics"] == [] and result["figures"] == []
    assert "RuntimeError" in result["status"]
    assert "fake runner exploded" in result["status"]
    assert result["values"] == {"cells": "8"}  # the raw submission, uncoerced

    assert len(job.history) == before + 1
    record = job.history[0]
    assert set(record) == RECORD_KEYS
    assert record["study"] == "fake_study"
    assert record["ok"] is False
    assert "study=fake_study failed" in record["summary"]
    assert job.status == "idle"
    assert job.poll() is None

    # and the job is usable again rather than wedged
    assert job.start("fake_study") is True


def test_a_base_exception_from_the_runner_still_ends_the_job_at_done():
    def interrupted(name_or_study, submitted):
        raise KeyboardInterrupt("pretend ctrl-c")

    job = StudyJob(runner=interrupted)
    assert job.start("fake_study") is True
    assert _wait_for(lambda: job.status == "done")
    assert job.status == "done"
    result = job.poll()
    assert result["ok"] is False
    assert "KeyboardInterrupt" in result["status"]
    assert job.history[0]["ok"] is False
    assert job.history[0]["study"] == "fake_study"
    assert "study=fake_study failed" in job.history[0]["summary"]


def test_history_is_appended_in_run_order_oldest_first():
    job = StudyJob(runner=lambda name_or_study, submitted: _minimal(str(name_or_study)))

    assert job.start("alpha") is True
    assert _wait_for(lambda: job.status == "done")
    assert job.poll() is not None
    assert job.start("beta") is True
    assert _wait_for(lambda: job.status == "done")
    assert job.poll() is not None

    assert len(job.history) == 2
    assert job.history[0]["study"] == "alpha"  # the FIRST run is at the front
    assert job.history[-1]["study"] == "beta"  # the SECOND run was appended
    assert "study=alpha" in job.history[0]["summary"]
    assert "study=beta" in job.history[-1]["summary"]
    assert "study=beta" not in job.history[0]["summary"]
    # and the page's table is newest first, because record_rows reverses
    rows = study_console.record_rows(job.history)
    assert [row["study"] for row in rows] == ["beta", "alpha"]


def test_history_drops_the_oldest_record_at_the_cap():
    job = StudyJob(runner=lambda name_or_study, submitted: _minimal(str(name_or_study)))
    total = HISTORY_CAP + 5
    for index in range(total):
        assert job.start(f"run_{index:03d}") is True
        assert _wait_for(lambda: job.status == "done")
        assert job.poll() is not None

    assert len(job.history) == HISTORY_CAP
    # the survivors are the LAST HISTORY_CAP runs, still in run order: the
    # oldest entries went off the front
    assert [record["study"] for record in job.history] == [
        f"run_{index:03d}" for index in range(total - HISTORY_CAP, total)]
    dropped = f"run_{total - HISTORY_CAP - 1:03d}"
    assert all(record["study"] != dropped for record in job.history)
    assert all(set(record) == RECORD_KEYS for record in job.history)
    # the table built from it is those same runs, newest first
    rows = study_console.record_rows(job.history)
    assert rows[0]["study"] == f"run_{total - 1:03d}"
    assert rows[-1]["study"] == f"run_{total - HISTORY_CAP:03d}"


def test_a_history_entry_is_the_record_row_record_rows_reads():
    job = StudyJob(runner=lambda name_or_study, submitted: _minimal("fake_study"))
    assert job.start("fake_study", {"cells": "8"}) is True
    assert _wait_for(lambda: job.status == "done")
    result = job.poll()

    (record,) = job.history
    assert set(record) == RECORD_KEYS
    assert record["study"] == "fake_study"
    assert record["claim"] == "RECORD_ONLY"
    assert record["ok"] is True
    assert isinstance(record["when"], str) and record["when"]
    assert record["summary"].startswith(record["when"] + " study=fake_study")
    assert "study=fake_study" not in record["study"]    # the raw name, untokenised
    # ONE builder: format_record is the summary of the very same dict
    assert record["summary"] == study_console.format_record(result, record["when"])

    # the intended call, straight through with nothing translated
    (row,) = study_console.record_rows(job.history)
    assert set(row) == RECORD_KEYS
    assert row == record


def test_the_default_runner_is_the_modules_own_run_study():
    assert StudyJob()._runner is run_study

    def mine(name_or_study, submitted):         # pragma: no cover - never called
        raise AssertionError("must not run")

    assert StudyJob(mine)._runner is mine


def test_the_module_ships_one_singleton_job_and_it_is_left_idle():
    assert isinstance(JOB, StudyJob)
    assert study_console.JOB is JOB
    assert JOB._runner is run_study
    assert JOB.status == "idle"
    assert JOB.busy() is False
    assert JOB.poll() is None
    assert JOB.history == []                   # no test in this file drove it
