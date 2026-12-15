"""The Study Console card's Run button: one press, one watcher, one panel.

THE GAP THESE TESTS ARE ABOUT
-----------------------------
``tests/test_study_console.py`` covers the headless core, ``server/study_console.py``:
one study at a time on a thread, a result dict carrying metrics, figures, a log
and a record line. The CARD is ``server/poc_app.py``'s job - a button that starts
a run and returns immediately, a watcher that brings the result back, and the
four state keys the card's panels are bound to. That wiring is what is pinned
here:

* the PRESS (``_on_study_run``) starts the job, refuses an empty picker or a
  study already in flight in ONE sentence, disables the button and hands the
  polling to ``_start_study_watch`` - and it CLEARS NOTHING, because the panels
  on screen are the previous run's and blanking them takes a result away from a
  reader who is still reading it;
* the POLL (``_poll_study_once``) writes nothing while the job is busy, publishes
  a finished result exactly once, and says so in a sentence when the job went
  idle with no result to hand over (it re-enables the button rather than leaving
  "running ..." on screen for good);
* the PUBLISH (``_publish_study_result``) is the ONE place a result is written:
  the status sentence, the log and its style, and the three HTML strings the
  page's divs are bound to - all of them the module's own renderers, so the page
  decides WHEN a panel is redrawn and never what it says.

WHY THE CODE IS EXTRACTED INSTEAD OF IMPORTED
---------------------------------------------
``server/poc_app.py`` is a 23k-line trame app: importing it pulls in the whole
plotting and UI stack. None of these handlers needs any of that - they read
``state``, ``study_console`` and a couple of module constants - so their own
source is taken out with ``ast`` and exec'd against exactly those names. What
runs is the code in the repository, byte for byte, at the price of a parse
instead of an import. ``study_console`` itself IS imported: it is the headless
module these handlers are written against, and the renderers called here are the
real ones (pinned separately in ``tests/test_study_console.py``).

No solver is invoked anywhere in this file: the one real ``StudyJob`` runs a
runner written here, gated on an ``Event``.
"""

from __future__ import annotations

import ast
import asyncio
import sys
import threading
import time
import types
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import study_console                                    # noqa: E402

SOURCE = REPO_ROOT / "server" / "poc_app.py"
TEXT = SOURCE.read_text(encoding="utf-8")
TREE = ast.parse(TEXT)


# =============================================================================
# The extraction harness: the shipped source, parsed rather than imported
# =============================================================================


def _node(name: str) -> ast.AST:
    """The FIRST ``def name`` anywhere in the file, nested or not."""
    for node in ast.walk(TREE):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.name == name:
                return node
    raise AssertionError(f"{name} not found in server/poc_app.py")


def _segment(name: str) -> str:
    """The shipped source of ONE function (its decorators included)."""
    segment = ast.get_source_segment(TEXT, _node(name))
    if not segment:                                  # pragma: no cover - paranoia
        raise AssertionError(f"{name} has no source segment")
    return segment


def _exec_def(name: str, namespace: dict):
    """Exec ONE shipped function into ``namespace`` and hand it back.

    The exec'd function's globals ARE ``namespace``, which is how the module
    constants it reads (``_SOLVE_LOG_STYLE``) and the state and job it writes
    reach it without an import. The function's DECORATORS come with it (a
    FunctionDef's own segment starts at ``def``), so a handler registered with
    ``@ctrl.set(...)`` really is registered against ``namespace['ctrl']``.
    """
    node = _node(name)
    decorators = "".join(
        "@%s\n" % ast.get_source_segment(TEXT, entry).strip()
        for entry in getattr(node, "decorator_list", ()) or ()
    )
    segment = ast.get_source_segment(TEXT, node)
    exec(compile(decorators + segment, f"<{name}>", "exec"), namespace)
    return namespace[name]


def _constant(name: str):
    """A module-level constant whose value is a literal, evaluated from source."""
    for node in TREE.body:
        if isinstance(node, ast.Assign):
            targets = [t.id for t in node.targets if isinstance(t, ast.Name)]
            if name in targets:
                return ast.literal_eval(node.value)
    raise AssertionError(
        f"{name} is not a module-level literal in server/poc_app.py: the study "
        "log panel binds its style by name, and these tests must read the same "
        "value the widget was given"
    )


_SOLVE_LOG_STYLE = _constant("_SOLVE_LOG_STYLE")
_SOLVE_LOG_HIDDEN = _constant("_SOLVE_LOG_HIDDEN")


class _Holder:
    """A dict-with-attributes: the smallest thing ``state`` has to be."""

    def __init__(self, **values):
        self.__dict__.update(values)


class _Ctrl:
    """A stand-in for trame's controller: it RECORDS the trigger names bound."""

    def __init__(self):
        self.names = []

    def set(self, name):
        self.names.append(name)

        def _decorator(fn):
            return fn

        return _decorator


class _Job:
    """The two questions the poll asks, answered by the test."""

    def __init__(self):
        self.busy_ = True
        self.asked = 0
        self.history = []

    def poll(self):
        self.asked += 1
        return None

    def busy(self):
        return self.busy_


def _console(**overrides):
    """A stand-in for the ``study_console`` MODULE: the real renderers, a job of
    the test's own, and whatever else the test overrides."""
    values = {
        "form_spec": study_console.form_spec,
        "default_form": study_console.default_form,
        "metrics_html": study_console.metrics_html,
        "figures_html": study_console.figures_html,
        "record_html": study_console.record_html,
        "JOB": _Job(),
    }
    values.update(overrides)
    return types.SimpleNamespace(**values)


#: One record dict in the shape ``StudyJob.history`` holds (``study_console``'s
#: own element shape), so a history built here renders through the real
#: ``record_html`` exactly as the job's own would.
RECORD_ONE = {
    "when": "2026-01-02T03:04:05",
    "study": "cavity",
    "summary": ("2026-01-02T03:04:05 study=cavity nx=10 wall=1.23s "
                "claim=RECORD_ONLY"),
    "claim": study_console.CLAIM_RECORD_ONLY,
    "ok": True,
}

RECORD_TWO = {
    "when": "2026-01-02T03:05:00",
    "study": "duct",
    "summary": "2026-01-02T03:05:00 study=duct wall=0.40s claim=RECORD_ONLY",
    "claim": study_console.CLAIM_RECORD_ONLY,
    "ok": True,
}


def _ok_result(**overrides):
    """A finished-run result dict, in the shape ``run_study`` returns."""
    result = {
        "ok": True,
        "study": "cavity",
        "title": "Cavity modes",
        "values": {"nx": 10},
        "metrics": [["modes found", "7"], ["lowest mode", "412.5 MHz"]],
        "figures": [{
            "slug": "spectrum",
            "title": "Spectrum",
            "caption": "one pixel",
            "png": b"",
            "data_uri": "data:image/png;base64,AAAA",
        }],
        "log": "study cavity: nx=10\n7 modes\n",
        "wall_s": 1.23,
        "claim": study_console.CLAIM_RECORD_ONLY,
    }
    result.update(overrides)
    return result


def _failed_result(**overrides):
    result = {
        "ok": False,
        "study": "cavity",
        "title": "Cavity modes",
        "values": {},
        "metrics": [],
        "figures": [],
        "log": "",
        "wall_s": 0.01,
        "claim": study_console.CLAIM_RECORD_ONLY,
        "status": "nx: 99 is above the maximum 14",
    }
    result.update(overrides)
    return result


# =============================================================================
# The button's bindings, read out of the shipped source
# =============================================================================


def test_the_run_handler_is_registered_on_the_study_run_trigger():
    node = _node("_on_study_run")
    decorators = [ast.get_source_segment(TEXT, entry)
                  for entry in node.decorator_list]
    assert decorators == ['ctrl.set("study_run")'], (
        "the press handler is registered as "
        f"{decorators!r}: the card's button binds ``ctrl.study_run``, so a "
        "handler under any other name is a button wired to nothing"
    )


def test_the_run_button_clicks_that_trigger():
    segment = _segment("_emit_study_console")
    assert "click=ctrl.study_run" in segment, (
        "the Study Console card's VBtn does not bind ``click=ctrl.study_run``: "
        "the press reaches no handler at all"
    )


def test_the_run_button_is_disabled_by_the_state_key_the_handler_sets():
    segment = _segment("_emit_study_console")
    assert 'disabled=("study_run_disabled", False)' in segment, (
        "the run button's enabled state is not BOUND to ``study_run_disabled``: "
        "a literal would show an enabled button on a page whose state says a "
        "study is already in flight"
    )


def test_the_status_log_and_three_panels_are_bound_to_the_keys_the_publish_writes():
    segment = _segment("_emit_study_console")
    for key in ("study_status", "study_metrics_html", "study_figures_html",
                "study_record_html"):
        assert "{{ %s }}" % key in segment, (
            f"the card binds no widget to ``{key}``: what the handler publishes "
            "would reach no panel"
        )
    assert "{{ study_log }}" in segment
    assert 'style=("study_log_style", _SOLVE_LOG_HIDDEN)' in segment, (
        "the study log's <pre> is not bound to ``study_log_style``: a page that "
        "has never run a study would show an empty box"
    )


def test_the_press_does_not_blank_the_panels_it_is_leaving_on_screen():
    """A press replaces NOTHING: the panels are the previous run's."""
    segment = _segment("_on_study_run")
    for key in ("study_metrics_html", "study_figures_html", "study_record_html",
                "study_log"):
        assert key not in segment, (
            f"the press handler names ``{key}``: a run that is still going (or "
            "one that refuses) must not take the previous result off the page"
        )


def test_the_watcher_is_a_coroutine_that_sleeps_before_it_looks():
    node = _node("_watch_study")
    assert isinstance(node, ast.AsyncFunctionDef), (
        "_watch_study is not a coroutine: the server's loop would run it and be "
        "handed back a coroutine nobody awaits"
    )
    segment = ast.get_source_segment(TEXT, node)
    assert "await asyncio.sleep(" in segment, (
        "the watcher never awaits: polling without yielding would block the "
        "loop the page is served on"
    )
    assert "if _poll_study_once():" in segment


# =============================================================================
# _study_submission: the form as ONE key -> value dict, read at press time
# =============================================================================


def _submit(state, console=None):
    namespace = {
        "state": state,
        "study_console": console or study_console,
        "sys": sys,
    }
    return _exec_def("_study_submission", namespace)


def test_the_submission_keys_are_the_studys_own_params_in_form_order():
    state = _Holder(
        study_cavity_nx="12", study_cavity_ny="9", study_cavity_nz="6",
        study_cavity_fmax="512.5", study_cavity_nsteps="900",
    )
    submit = _submit(state)
    submitted = submit("cavity")
    assert list(submitted) == ["nx", "ny", "nz", "fmax", "nsteps"], (
        "the submission's keys are not the study's own parameter names, which "
        f"is what emfit.studies.coerce reads: {list(submitted)!r}"
    )
    assert submitted == {"nx": "12", "ny": "9", "nz": "6",
                         "fmax": "512.5", "nsteps": "900"}


def test_a_box_the_reader_never_touched_sends_the_default_it_was_seeded_with():
    defaults = study_console.default_form("cavity")
    state = _Holder(study_cavity_nx="12")
    submitted = _submit(state)("cavity")
    assert submitted["nx"] == "12"
    assert submitted == {"nx": "12",
                         **{k: v for k, v in defaults.items() if k != "nx"}}, (
        "a field whose state key is missing did not fall back to the STRING "
        f"default_form gives: {submitted!r}"
    )


def test_nothing_is_parsed_here_not_even_a_bool_or_a_whitespace_string():
    """The parsing is ``coerce``'s, one place, done at run time - not here."""
    def spec(name):
        return [{"key": "cells"}, {"key": "verbose"}, {"key": "label"}]

    def defaults(name):
        return {"cells": "6", "verbose": "false", "label": ""}

    console = _console(form_spec=spec, default_form=defaults)
    state = _Holder(study_demo_cells="  42 ", study_demo_verbose=True,
                    study_demo_label="hello world")
    submitted = _submit(state, console)("demo")
    assert submitted == {"cells": "  42 ", "verbose": True,
                         "label": "hello world"}, (
        "the submission was normalised in the page: strings and the real bool a "
        f"checkbox writes must reach coerce as they are, got {submitted!r}"
    )


def test_a_form_that_cannot_be_read_is_an_empty_submission_and_a_line_on_stderr(
        capsys):
    def spec(name):
        raise ValueError("no study named 'nope'")

    state = _Holder(study_nope_cells="1")
    submitted = _submit(state, _console(form_spec=spec))("nope")
    assert submitted == {}, (
        "a form that could not be read still produced a submission: the press "
        "would hand coerce keys it never showed the reader"
    )
    err = capsys.readouterr().err
    assert "study form unavailable" in err and "nope" in err
    assert "no study named 'nope'" in err


# =============================================================================
# _publish_study_result: the ONE place a finished result is written
# =============================================================================


def _publish(state, console):
    namespace = {
        "state": state,
        "study_console": console,
        "_SOLVE_LOG_STYLE": _SOLVE_LOG_STYLE,
        "_SOLVE_LOG_HIDDEN": _SOLVE_LOG_HIDDEN,
    }
    return _exec_def("_publish_study_result", namespace)


def _fresh_state(**overrides):
    values = {
        "study_status": "running Cavity modes...",
        "study_run_disabled": True,
        "study_metrics_html": "",
        "study_figures_html": "",
        "study_record_html": "",
        "study_log": "",
        "study_log_style": _SOLVE_LOG_HIDDEN,
    }
    values.update(overrides)
    return _Holder(**values)


def test_a_finished_run_publishes_the_sentence_the_log_and_the_three_panels():
    state = _fresh_state()
    console = _console(JOB=types.SimpleNamespace(history=[RECORD_ONE]))
    _publish(state, console)(_ok_result())

    assert state.study_status == "done in 1.23 s", (
        "the status line is not the wall time the run measured: "
        f"{state.study_status!r}"
    )
    assert state.study_run_disabled is False, (
        "the button stayed disabled after the result was drained: the job is "
        "idle again and the press is honest to make"
    )
    assert state.study_log == "study cavity: nx=10\n7 modes\n"
    assert state.study_log_style == _SOLVE_LOG_STYLE

    assert state.study_metrics_html == study_console.metrics_html(_ok_result())
    assert "modes found" in state.study_metrics_html
    assert "412.5 MHz" in state.study_metrics_html
    assert state.study_figures_html == study_console.figures_html(_ok_result())
    assert "data:image/png;base64,AAAA" in state.study_figures_html
    assert state.study_record_html == study_console.record_html([RECORD_ONE])
    assert "study=cavity" in state.study_record_html


def test_the_record_panel_is_the_jobs_whole_history_not_just_this_run():
    history = [RECORD_ONE, RECORD_TWO]
    state = _fresh_state()
    console = _console(JOB=types.SimpleNamespace(history=history))
    _publish(state, console)(_ok_result())

    assert state.study_record_html == study_console.record_html(history)
    older = state.study_record_html.index(RECORD_ONE["when"])
    newer = state.study_record_html.index(RECORD_TWO["when"])
    assert newer < older, (
        "the activity table is not newest first: the record panel renders "
        "record_rows' own order and must not be re-ordered here"
    )

    empty = _fresh_state()
    _publish(empty, _console(JOB=types.SimpleNamespace(history=[])))(_ok_result())
    assert empty.study_record_html == "", (
        "an empty history still produced record markup: the page shows no "
        "record section at all until something has run"
    )


def test_a_failed_run_says_the_runs_own_sentence_and_claims_no_panels():
    result = _failed_result()
    state = _fresh_state()
    console = _console(JOB=types.SimpleNamespace(history=[dict(
        RECORD_ONE, ok=False)]))
    _publish(state, console)(result)

    assert state.study_status == result["status"], (
        "a failed run's status is not the sentence run_study gave: the cause "
        f"(parameter, bound or exception) is in that sentence, got "
        f"{state.study_status!r}"
    )
    assert state.study_metrics_html == "", (
        "a run that fell over published a metrics panel: numbers from a failed "
        "run are exactly the claim the module refuses to make"
    )
    assert state.study_figures_html == ""
    assert state.study_log == ""
    assert state.study_log_style == _SOLVE_LOG_HIDDEN, (
        "the empty log's <pre> was left on screen: a box of height that says "
        "nothing"
    )
    assert state.study_run_disabled is False
    assert "<table" in state.study_record_html


def test_a_failed_run_that_printed_keeps_its_log_and_a_failure_with_no_sentence_says_so():
    printed = _failed_result(log="about to fail\n", status="RuntimeError: boom")
    state = _fresh_state()
    _publish(state, _console())(printed)
    assert state.study_status == "RuntimeError: boom"
    assert state.study_log == "about to fail\n"
    assert state.study_log_style == _SOLVE_LOG_STYLE

    silent = _failed_result(status="")
    quiet = _fresh_state()
    _publish(quiet, _console())(silent)
    assert quiet.study_status == "the study failed with no message", (
        "a failed result carrying no status left the previous run's status "
        f"line on screen: {quiet.study_status!r}"
    )
    assert quiet.study_log_style == _SOLVE_LOG_HIDDEN


# =============================================================================
# _poll_study_once: one look per tick, nothing written until there is a result
# =============================================================================


def _poll(state, console, published):
    """``_poll_study_once`` wired to the SHIPPED publish, recording each call."""
    publish = _publish(state, console)

    def record(result):
        published.append(result)
        publish(result)

    namespace = {
        "state": state,
        "study_console": console,
        "_publish_study_result": record,
    }
    return _exec_def("_poll_study_once", namespace)


def test_nothing_is_written_while_the_study_is_still_running():
    job = _Job()
    state = _fresh_state(study_log="previous log",
                         study_log_style=_SOLVE_LOG_STYLE,
                         study_metrics_html="<table>previous</table>",
                         study_figures_html="<figure>previous</figure>",
                         study_record_html="<table>previous record</table>")
    published = []
    poll = _poll(state, _console(JOB=job), published)
    before = dict(state.__dict__)

    assert poll() is False, "a poll of a running job claimed the press was done"
    assert poll() is False
    assert job.asked >= 2, "the job was not polled at all"
    assert published == []
    assert state.__dict__ == before, (
        "a poll of a run that is still going wrote to the page: the reader's "
        "previous result must stay exactly where it can still be read"
    )


def test_a_job_that_went_idle_with_no_result_says_so_and_frees_the_button():
    job = _Job()
    job.busy_ = False
    state = _fresh_state(study_metrics_html="<table>previous</table>")
    published = []
    poll = _poll(state, _console(JOB=job), published)

    assert poll() is True, (
        "a job that is idle with no result to hand over left the watcher "
        "polling for ever"
    )
    assert state.study_status == (
        "the study reported no result - reopen the page to try again"
    ), f"the dead end was not reported: {state.study_status!r}"
    assert state.study_run_disabled is False, (
        "the button stayed disabled on a job that is idle and will never "
        "produce a result: the page is stuck"
    )
    assert published == []
    assert state.study_metrics_html == "<table>previous</table>", (
        "the dead end blanked the previous run's panel"
    )


def test_the_real_job_is_left_alone_until_its_thread_ends_then_published_once():
    """The handler against a REAL ``StudyJob``, gated on an Event."""
    gate = threading.Event()

    def runner(name, submitted):
        gate.wait(10.0)
        return _ok_result(study=name, title="Gated study", wall_s=0.5,
                          log="gated log line\n", metrics=[["cells", "8"]],
                          figures=[])

    job = study_console.StudyJob(runner=runner)
    assert job.start("gated", {}) is True
    state = _fresh_state(study_status="running Gated study...")
    published = []
    poll = _poll(state, _console(JOB=job), published)

    assert poll() is False
    assert published == []
    assert state.study_status == "running Gated study..."
    assert job.history == [], (
        "a history entry appeared before the result was handed over: poll() "
        "is the only thing that records a run"
    )

    gate.set()
    deadline = time.monotonic() + 10.0
    while job.status != "done" and time.monotonic() < deadline:
        time.sleep(0.005)
    assert job.status == "done", "the gated run never ended"

    assert poll() is True
    assert len(published) == 1 and published[0]["study"] == "gated"
    assert state.study_status == "done in 0.50 s"
    assert state.study_run_disabled is False
    assert state.study_log == "gated log line\n"
    assert state.study_log_style == _SOLVE_LOG_STYLE
    assert state.study_metrics_html == study_console.metrics_html(published[0])
    assert "cells" in state.study_metrics_html
    assert len(job.history) == 1, (
        "the poll did not record the run: the activity table would stay empty"
    )
    assert state.study_record_html == study_console.record_html(job.history), (
        "the record panel is not the job's own history: "
        f"{state.study_record_html!r}"
    )


# =============================================================================
# _on_study_run: one press, one sentence, one watcher - and no cleared panels
# =============================================================================


def _on_run(state, console, *, catalogue=None, submission=None, watches=None,
            ctrl=None):
    ctrl = _Ctrl() if ctrl is None else ctrl
    namespace = {
        "state": state,
        "study_console": console,
        "ctrl": ctrl,
        "_study_catalogue": catalogue or (lambda: []),
        "_study_submission": submission or (lambda name: {}),
        "_start_study_watch": (
            (lambda: watches.append(True)) if watches is not None else (lambda: None)
        ),
    }
    return _exec_def("_on_study_run", namespace), ctrl


def test_the_press_handler_is_registered_under_the_study_run_trigger():
    state = _fresh_state(study_name="")
    _handler, ctrl = _on_run(state, _console())
    assert ctrl.names == ["study_run"], (
        "the exec'd handler did not register its trigger: "
        f"{ctrl.names!r}"
    )


def test_a_press_with_no_study_picked_says_so_and_starts_nothing():
    started, watches = [], []
    console = _console(JOB=types.SimpleNamespace(
        start=lambda name, submitted: started.append((name, submitted)) or True))
    state = _fresh_state(study_name="",
                         study_status="no study run in this session",
                         study_run_disabled=False)
    handler, _ctrl = _on_run(state, console, watches=watches)
    handler()

    assert state.study_status == "pick a study first", (
        "an empty picker (a catalogue that could not be read) did not refuse "
        f"in one sentence: {state.study_status!r}"
    )
    assert started == [] and watches == []
    assert state.study_run_disabled is False


def test_a_second_press_while_a_study_is_running_is_refused_in_one_sentence():
    started, watches = [], []
    console = _console(JOB=types.SimpleNamespace(
        start=lambda name, submitted: started.append(name) or False))
    state = _fresh_state(study_name="cavity",
                         study_status="running Cavity modes...",
                         study_run_disabled=True)
    before = dict(state.__dict__)
    handler, _ctrl = _on_run(state, console, watches=watches,
                             submission=lambda name: {"nx": "10"})
    handler()

    assert state.study_status == (
        "another study is already running - wait for it"
    ), f"the refusal sentence changed: {state.study_status!r}"
    assert watches == [], (
        "a refused press started a SECOND watcher on the same job"
    )
    assert state.study_run_disabled is True, (
        "the refusal re-enabled the button on a job that is still running"
    )
    assert {k: v for k, v in state.__dict__.items() if k != "study_status"} == \
        {k: v for k, v in before.items() if k != "study_status"}, (
        "a refused press wrote to the page: nothing but the sentence may change"
    )


def test_a_press_starts_the_job_disables_the_button_and_hands_over_the_watcher():
    rows = [{"name": "cavity", "title": "Cavity modes"},
            {"name": "duct", "title": "Duct study"}]
    submitted_sentinel = {"nx": "12", "ny": "7", "nz": "5", "fmax": "400.0",
                          "nsteps": "1800"}
    started, asked, watches = [], [], []

    def start(name, submitted):
        started.append((name, submitted))
        return True

    console = _console(JOB=types.SimpleNamespace(start=start, history=[]))
    state = _fresh_state(study_name="duct",
                         study_status="no study run in this session",
                         study_run_disabled=False,
                         study_metrics_html="<table>previous</table>",
                         study_figures_html="<figure>previous</figure>",
                         study_record_html="<table>previous record</table>",
                         study_log="previous log",
                         study_log_style=_SOLVE_LOG_STYLE)
    handler, _ctrl = _on_run(
        state, console, watches=watches,
        catalogue=lambda: rows,
        submission=lambda name: asked.append(name) or submitted_sentinel,
    )
    handler()

    assert asked == ["duct"], (
        "the press did not read the form it is about to run: "
        f"{asked!r}"
    )
    assert started == [("duct", submitted_sentinel)], (
        "the job was not started with the picked study and its own form: "
        f"{started!r}"
    )
    assert state.study_status == "running Duct study...", (
        "the status line does not name the study that is running: "
        f"{state.study_status!r}"
    )
    assert state.study_run_disabled is True, (
        "the button stayed enabled while a study was in flight"
    )
    assert watches == [True], "no watcher was started on the press"
    assert state.study_metrics_html == "<table>previous</table>"
    assert state.study_figures_html == "<figure>previous</figure>"
    assert state.study_record_html == "<table>previous record</table>"
    assert state.study_log == "previous log"
    assert state.study_log_style == _SOLVE_LOG_STYLE, (
        "the press hid the previous run's log"
    )


def test_a_picker_name_with_no_row_still_names_the_study_it_started():
    console = _console(JOB=types.SimpleNamespace(
        start=lambda name, submitted: True, history=[]))
    state = _fresh_state(study_name="cavity", study_run_disabled=False)
    handler, _ctrl = _on_run(state, console, catalogue=lambda: [])
    handler()
    assert state.study_status == "running cavity...", (
        "a study whose catalogue row is missing lost its status line: "
        f"{state.study_status!r}"
    )
    assert state.study_run_disabled is True


# =============================================================================
# The watcher: the loop that drives the poll, and what it does with no loop
# =============================================================================


def test_the_watcher_polls_again_and_again_until_the_press_is_finished():
    answers = [False, False, True]
    slept = []
    polled = []

    class _Clock:
        async def sleep(self, delay):
            slept.append(delay)

    def poll_once():
        polled.append(True)
        return answers.pop(0)

    namespace = {"asyncio": _Clock(), "_poll_study_once": poll_once}
    watch = _exec_def("_watch_study", namespace)
    assert asyncio.iscoroutinefunction(watch)

    asyncio.run(asyncio.wait_for(watch(), timeout=10.0))
    assert len(polled) == 3, (
        "the watcher stopped before its poll said the press was finished: "
        f"{len(polled)} polls"
    )
    assert slept == [0.4, 0.4, 0.4], (
        "the watcher does not sleep before each look, so the first poll lands "
        f"before the study has even entered run(): {slept!r}"
    )


def test_a_press_with_no_running_loop_is_told_the_result_will_not_be_picked_up(
        capsys):
    state = _fresh_state(study_status="running Cavity modes...")

    namespace = {
        "state": state,
        "sys": sys,
        "asyncio": asyncio,
        "_watch_study": (lambda: None),
    }
    start_watch = _exec_def("_start_study_watch", namespace)
    start_watch()                                   # no loop is running here

    assert state.study_status == (
        "the study finished - reopen the page to see the result"
    ), (
        "a press with no event loop left 'running ...' on screen for good: "
        f"{state.study_status!r}"
    )
    err = capsys.readouterr().err
    assert "study result not picked up" in err


def test_the_watcher_is_started_as_a_task_on_the_running_loop():
    started = []

    async def watch():
        started.append(True)

    state = _fresh_state(study_run_disabled=True)
    namespace = {
        "state": state,
        "sys": sys,
        "asyncio": asyncio,
        "_watch_study": watch,
    }
    start_watch = _exec_def("_start_study_watch", namespace)

    async def press():
        start_watch()

    asyncio.run(asyncio.wait_for(press(), timeout=10.0))
    assert started == [True], (
        "the watcher was not created on the running loop: the press started a "
        "study that nothing would ever collect"
    )
