"""Headless core of the Study Console: catalogue, form, run, record.

This is the trame-free half of the Study Console. It reads the study catalogue
declared in :mod:`emfit.studies` and turns it into the three things a page
needs, without the page knowing anything about physics:

* a *form description* -- one dict per :class:`emfit.studies.Param`, saying
  which control to draw and what bounds to show (:func:`form_spec`,
  :func:`default_form`);
* a *run* -- the study executed IN PROCESS, with its metrics, its figures as
  PNG bytes plus a data URI, and the text it printed while it ran
  (:func:`run_study`);
* a *record* -- one human line for the activity list, and the rows behind
  that list (:func:`format_record`, :func:`record_rows`).

No trame, no plotter: every function here is pure in the sense that it keeps
nothing between calls, so the whole module is drivable from a test with no
server running and no display present. The ONE piece of kept state is
:class:`StudyJob` (and the module's singleton :data:`JOB`), which holds a run in
flight and the records of the runs that finished, because a page that starts a
study from a button press has to poll rather than block.

CLI PARITY. The one validation path used here is ``emfit.studies.coerce`` --
the same function the CLI hands its raw strings to -- so this module cannot
accept a parameter the command line would refuse, and the refusal it gets back
is already a user-facing sentence. That sentence is quoted VERBATIM in the
failed result; it is never reworded here, because two spellings of the same
refusal is two refusals to keep in step.

CLAIM STATUS. Every result from :func:`run_study` carries
``claim = "RECORD_ONLY"``, and that token is the whole claim: these are a
study's OWN printed numbers, recorded from this run. No measurement layer has
asserted them as a validated result, and nothing in this module checks them
against anything. ``emfit.studies`` carries no claim field of its own (grepped:
no attribute, only prose in comments), so the token is minted here and nowhere
else -- if a study ever declares one, surface THAT instead of this constant.

THREADING AND DISPLAY. ``emfit.studies`` imports :mod:`emfit.viz` before it
imports pyplot, and that module selects matplotlib's ``Agg`` backend
(``emfit/viz.py:24``), so a run needs no display and draws fine from a worker
thread. Two caveats, stated rather than papered over: matplotlib's pyplot state
is process-global and is not thread-safe, and ``contextlib.redirect_stdout`` is
process-global too. So run ONE study at a time -- the page's one-job rule is
what enforces that, and :class:`StudyJob` is that rule: it refuses a second
start while a run is in flight. The lock it keeps guards its own state
transitions and nothing else; no lock placed here could serialise another
caller's prints.
"""

from __future__ import annotations

import base64
import contextlib
import html
import io
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Mapping

__all__ = [
    "CLAIM_RECORD_ONLY",
    "HISTORY_CAP",
    "JOB",
    "LOG_CAP",
    "StudyJob",
    "catalogue",
    "default_form",
    "figures_html",
    "form_spec",
    "format_record",
    "metrics_html",
    "record_html",
    "record_rows",
    "resolve",
    "run_study",
]

CLAIM_RECORD_ONLY = "RECORD_ONLY"
"""The claim every :func:`run_study` result carries: recorded, not validated."""

LOG_CAP = 4000
"""How much of a run's printed output is kept, in characters.

The TAIL is what is kept: a chatty study's last screen says what it is doing,
its first screen is the same header every time. The cap is here so a run that
prints a megabyte cannot put a megabyte into a page.
"""

HISTORY_CAP = 50
"""How many records a :class:`StudyJob` keeps, in entries.

:meth:`StudyJob.poll` APPENDS each finished run's record, so the job's history
is in run order (oldest first), and drops the oldest off the front once the
list is longer than this -- the surviving entries are always the last fifty
runs, and the list cannot grow without bound.
"""

#: Which control a UI should draw for each :attr:`Param.kind`. A kind this
#: module has never heard of degrades to a text field rather than raising: the
#: form is a description, and a description that cannot be drawn is worth less
#: than one with a plain box in it.
_WIDGETS = {
    "choice": "select",
    "bool": "checkbox",
    "int": "number",
    "float": "number",
    "str": "text",
}

_REPO_ROOT = Path(__file__).resolve().parents[1]


def _studies():
    """Import :mod:`emfit.studies`, adding the repo root if it is not on the path.

    LAZY on purpose: this module is stdlib-only until the moment a catalogue or
    a run is actually asked for, so importing it never pulls numpy, matplotlib
    or a backend into the interpreter. The path repair is the one thing that
    makes the import work in both places this module is loaded from -- the
    server (``server/`` on ``sys.path``) and a test run from the repo root.
    """
    try:
        from emfit import studies
        return studies
    except ImportError:
        root = str(_REPO_ROOT)
        if root not in sys.path:
            sys.path.insert(0, root)
        from emfit import studies
        return studies


def _token(value) -> str:
    """One whitespace-free token for a record line, as the CLI spells one."""
    return "_".join(str(value).split())


def _number(value) -> str:
    """A bound or a default written the shortest way that is still exact."""
    return f"{float(value):g}"


def _hint(param) -> str:
    """The unit and the bounds as one human string, or ``""`` when neither exists."""
    parts = []
    if param.unit:
        parts.append(str(param.unit))
    if param.lo is not None and param.hi is not None:
        parts.append(f"{_number(param.lo)}..{_number(param.hi)}")
    elif param.lo is not None:
        parts.append(f">= {_number(param.lo)}")
    elif param.hi is not None:
        parts.append(f"<= {_number(param.hi)}")
    return ", ".join(parts)


def _log_text(buffer) -> str:
    """What the run printed, trimmed to its last :data:`LOG_CAP` characters."""
    text = buffer.getvalue()
    if len(text) <= LOG_CAP:
        return text
    return (f"[study_console] output truncated to its last {LOG_CAP} "
            f"characters\n{text[-LOG_CAP:]}")


def _figures(sink) -> list[dict]:
    """The sink's PNG figures, each with the data URI a page can put in an <img>."""
    out = []
    for figure in sink.figures:
        png = bytes(figure.get("png") or b"")
        out.append({
            "slug": str(figure.get("slug") or ""),
            "title": str(figure.get("title") or ""),
            "caption": str(figure.get("caption") or ""),
            "png": png,
            "data_uri": ("data:image/png;base64,"
                         + base64.b64encode(png).decode("ascii")),
        })
    return out


def _failed(study, status: str, *, values=None, log: str = "",
            wall_s: float = 0.0) -> dict:
    """The ONE shape of a failed run.

    A failed run reports NO metrics and NO figures: whatever it drew before it
    fell over was never checked by anything, and a half-built result presented
    as a result is exactly the claim this module refuses to make. The coerced
    values ARE reported when they exist -- those were validated before the run.
    """
    return {
        "ok": False,
        "study": study.name,
        "title": study.title,
        "values": dict(values or {}),
        "metrics": [],
        "figures": [],
        "log": log,
        "wall_s": round(float(wall_s), 3),
        "claim": CLAIM_RECORD_ONLY,
        "status": status,
    }


def catalogue() -> list[dict]:
    """One entry per registered study, ordered by name.

    Each entry is ``{"name", "title", "blurb", "n_params", "defaults"}`` --
    everything a picker needs to show a study and to seed its form, and nothing
    that would have to be recomputed when the catalogue changes.
    """
    studies = _studies()
    rows = []
    for name in sorted(studies.STUDIES):
        study = studies.STUDIES[name]
        rows.append({
            "name": study.name,
            "title": study.title,
            "blurb": study.blurb,
            "n_params": len(study.params),
            "defaults": dict(study.defaults()),
        })
    return rows


def resolve(name_or_study):
    """A :class:`emfit.studies.Study` from a name or from the object itself.

    Accepting either is what lets a test drive the real entry points with a
    synthetic study while the page passes the name it read off the picker.
    """
    if isinstance(name_or_study, str):
        return _studies().get(name_or_study)
    if (hasattr(name_or_study, "params")
            and callable(getattr(name_or_study, "run", None))):
        return name_or_study
    raise TypeError(
        "study_console.resolve: expected a study name or a Study object, got "
        f"{type(name_or_study).__name__}"
    )


def form_spec(name_or_study) -> list[dict]:
    """One dict per :class:`emfit.studies.Param`, in declaration order.

    Keys: ``key, label, kind, default, choices, lo, hi, unit, help, widget,
    hint``. ``widget`` is the control to draw (``"select"``, ``"checkbox"``,
    ``"number"``, ``"text"``) and ``hint`` is the unit and bounds as one human
    string, ``""`` when the parameter has neither. The defaults and the bounds
    are the Param's own objects, not strings: they seed a widget, and
    :func:`default_form` is what turns them into the text the form sends back.
    """
    study = resolve(name_or_study)
    out = []
    for param in study.params:
        out.append({
            "key": param.key,
            "label": param.label,
            "kind": param.kind,
            "default": param.default,
            "choices": list(param.choices),
            "lo": param.lo,
            "hi": param.hi,
            "unit": param.unit,
            "help": param.help,
            "widget": _WIDGETS.get(param.kind, "text"),
            "hint": _hint(param),
        })
    return out


def default_form(name_or_study) -> dict:
    """Every key of ``study`` with its default as the STRING a form sends back.

    Strings are the form's own currency -- that is what an untouched input box
    holds -- and ``emfit.studies.coerce`` is what types them again, so a form
    seeded from here and submitted unchanged runs the study's declared defaults.
    A bool becomes ``"true"``/``"false"`` (the spelling ``coerce`` documents),
    never Python's ``"True"``.
    """
    study = resolve(name_or_study)
    out = {}
    for param in study.params:
        if param.kind == "bool":
            out[param.key] = "true" if param.default else "false"
        elif param.default is None:
            out[param.key] = ""
        else:
            out[param.key] = str(param.default)
    return out


def run_study(name_or_study, submitted: Mapping[str, str] = None) -> dict:
    """THE entry point: validate, run the study in process, report what came out.

    Args:
        name_or_study: A registered study name, or a Study object.
        submitted: Raw ``key -> value`` mapping from the form; ``None`` runs the
            declared defaults.

    Returns:
        A dict. On success: ``ok=True``, ``study``, ``title``, ``values`` (the
        coerced values actually used), ``metrics`` (``[[key, value]]`` pairs in
        the study's own order, values as strings), ``figures`` (``slug``,
        ``title``, ``caption``, ``png`` bytes, ``data_uri``), ``log`` (what the
        run printed, capped at :data:`LOG_CAP`), ``wall_s``, ``claim``.

        On failure the same dict with ``ok=False``, empty ``metrics`` and
        ``figures``, and a ``status`` naming the cause: for a rejected
        submission that is ``coerce``'s own sentence, verbatim.

        ``status`` is present ONLY when ``ok`` is False; a caller that wants it
        unconditionally writes ``result.get("status", "ok")``.

    Raises:
        Nothing from the study itself. A study's exception is a failed result,
        never an exception out of this function -- the caller is drawing a
        page, and a traceback on the page is not a result.

    The stdout/stderr capture is what keeps a chatty run from flooding whatever
    the server prints to; see the module docstring for why it also means ONE run
    at a time.
    """
    studies = _studies()
    study = resolve(name_or_study)

    try:
        values = studies.coerce(study, submitted)
    except ValueError as exc:
        # coerce's message is already the sentence a person reads: it names the
        # key, the value, the bound or the valid keys. Quoted, not reworded.
        return _failed(study, str(exc))

    sink = studies.FigureSink()
    buffer = io.StringIO()
    started = time.perf_counter()
    try:
        with contextlib.redirect_stdout(buffer), contextlib.redirect_stderr(buffer):
            metrics = study.run(values, sink)
    except Exception as exc:  # noqa: BLE001 - a failed run IS a result here
        return _failed(
            study,
            f"{type(exc).__name__}: {exc}",
            values=values,
            log=_log_text(buffer),
            wall_s=time.perf_counter() - started,
        )
    elapsed = time.perf_counter() - started

    return {
        "ok": True,
        "study": study.name,
        "title": study.title,
        "values": dict(values),
        "metrics": [[str(k), str(v)] for k, v in dict(metrics or {}).items()],
        "figures": _figures(sink),
        "log": _log_text(buffer),
        "wall_s": round(elapsed, 3),
        "claim": CLAIM_RECORD_ONLY,
    }


def _record_entry(result: Mapping[str, Any], when: str = None) -> dict:
    """The ONE place a record dict is built: ``when, study, summary, claim, ok``.

    That is the element shape :func:`record_rows` reads, and the shape
    :attr:`StudyJob.history` holds, so a job's history goes to the table without
    being translated on the way. ``summary`` is the one line
    :func:`format_record` returns -- that function reads this dict and does
    nothing else, so the line and the fields beside it are made together and
    cannot drift apart. ``study`` and ``claim`` are the RAW values: a result
    that carries no claim gets ``""`` here, never a backfilled
    :data:`CLAIM_RECORD_ONLY`, for the reason :func:`record_rows` gives -- the
    tokenising happens in ``summary`` only.
    """
    stamp = str(when) if when else datetime.now().isoformat(timespec="seconds")
    parts = [stamp, f"study={_token(result.get('study', ''))}"]
    if not result.get("ok", False):
        parts.append("failed")
    for key, value in dict(result.get("values") or {}).items():
        parts.append(f"{_token(key)}={_token(value)}")
    try:
        parts.append(f"wall={float(result.get('wall_s')):.2f}s")
    except (TypeError, ValueError):
        parts.append("wall=?")
    parts.append(f"claim={_token(result.get('claim', ''))}")
    return {
        "when": stamp,
        "study": str(result.get("study") or ""),
        "summary": " ".join(parts),
        "claim": str(result.get("claim") or ""),
        "ok": bool(result.get("ok", False)),
    }


def format_record(result: Mapping[str, Any], when: str = None) -> str:
    """ONE line for the activity record: when, study, its params, wall, claim.

    Written for a person reading the page, never for a command line: the params
    are ``key=value`` pairs, a value with spaces in it has them turned into
    underscores so the line still splits on whitespace, and no shell flag
    appears anywhere in it. A failed run says ``failed`` after the study name.

    The line is the ``summary`` of :func:`_record_entry` -- the ONE place a
    record is built -- so this function is the text of a record and nothing
    more.
    """
    return _record_entry(result, when)["summary"]


def record_rows(history: Iterable[Mapping[str, Any]] = None) -> list[dict]:
    """The activity table's rows, NEWEST FIRST.

    ``history`` is the plain list of records the page owns -- appended to in
    run order, never touched here -- and each entry carries ``when``, ``study``,
    ``summary`` (what :func:`format_record` returned), ``claim`` and ``ok``. A
    field the entry does not have comes back empty rather than defaulted: the
    claim in particular is NOT backfilled with :data:`CLAIM_RECORD_ONLY`, because
    printing a claim a record never made is the same error as making it.
    """
    rows = []
    for entry in reversed(list(history or ())):
        record = dict(entry or {})
        rows.append({
            "when": str(record.get("when") or ""),
            "study": str(record.get("study") or ""),
            "summary": str(record.get("summary") or ""),
            "claim": str(record.get("claim") or ""),
            "ok": bool(record.get("ok", False)),
        })
    return rows


# ---------------------------------------------------------------------------
# the result as HTML: the three strings the page's divs are bound to
# ---------------------------------------------------------------------------
def _esc(value) -> str:
    """One piece of text escaped for HTML, in text OR attribute position.

    EVERY string a study supplied goes through here before it reaches markup.
    A study's title, its metric labels, its values and its figure captions are
    the study's own text, and the page puts them into HTML the browser parses:
    a caption carrying ``<script>`` would be script, not a caption.
    """
    return html.escape("" if value is None else str(value), quote=True)


def _study_label(result: Mapping[str, Any]) -> str:
    """The ESCAPED name to head a result's HTML with: its title, else its id."""
    return _esc(result.get("title") or result.get("study") or "study")


def metrics_html(result: Mapping[str, Any]) -> str:
    """A study's metrics as one compact two-column table, or the reason it has none.

    Args:
        result: A result dict in the shape :func:`run_study` returns, read with
            ``.get`` throughout, so a partial or malformed dict costs a row and
            never an exception out of a page's paint.

    Returns:
        ``""`` for a run that FAILED: a failed result reports no metrics by
        design (:func:`_failed`), and a table of numbers from a run that fell
        over is exactly the claim this module refuses to make. ``""`` for
        anything that is not a mapping, for the same reason.

        One plain line for a run that worked but reported no metrics: that it
        reported none is a fact about the run, and worth more than an empty
        table.

        Otherwise the table: one ``<tr>`` per ``[label, value]`` pair in the
        study's OWN order, under a header row naming the study (its ``title``,
        else its ``study`` id). Every label, value and title is escaped
        (:func:`_esc`), and an entry that is not a label/value pair is skipped
        rather than rendered half-empty.
    """
    if not isinstance(result, Mapping) or not result.get("ok"):
        return ""
    pairs = []
    for pair in result.get("metrics") or ():
        if isinstance(pair, Mapping):
            pairs.append((pair.get("label", ""), pair.get("value", "")))
        elif isinstance(pair, (list, tuple)) and len(pair) >= 2:
            pairs.append((pair[0], pair[1]))
        # anything else is not a pair: there is no label to put a row under
    title = _study_label(result)
    if not pairs:
        return f'<div class="text-caption">{title} reported no metrics.</div>'
    out = [
        '<table style="width:100%;border-collapse:collapse;font-size:0.78rem;">',
        '<tr><th colspan="2" style="text-align:left;padding-bottom:2px;">'
        f"{title}</th></tr>",
    ]
    for label, value in pairs:
        out.append(
            "<tr>"
            '<th scope="row" style="text-align:left;font-weight:500;'
            f'padding:1px 6px 1px 0;vertical-align:top;">{_esc(label)}</th>'
            f'<td style="padding:1px 0;vertical-align:top;">{_esc(value)}</td>'
            "</tr>"
        )
    out.append("</table>")
    return "".join(out)


def figures_html(result: Mapping[str, Any]) -> str:
    """A study's figures as ``<figure>`` blocks, or the reason there are none.

    Each figure is its ``data_uri`` in an ``<img>`` plus a ``<figcaption>``
    carrying its escaped title and caption, and NOTHING else: the raw ``png``
    bytes are never inlined, because they are the same pixels the data URI
    already carries and a page holding both in one state string would push the
    picture twice.

    SIZE, STATED. A data URI is about a third larger than the PNG it wraps, so
    a study that draws several figures makes this ONE long state string and the
    page pushes all of it on the tick the run finishes. That is accepted: the
    markup stays minimal (one ``<img>`` capped at ``max-width:100%`` so it fits
    the 230 px side panel, one caption), and the div is blank until a run has
    actually drawn something.

    Args:
        result: A result dict in the shape :func:`run_study` returns, read with
            ``.get`` throughout.

    Returns:
        ``""`` for a run that FAILED (its figures are empty by design, and what
        it drew before it fell over was never checked by anything), and for
        anything that is not a mapping. One plain line for a run that worked
        but drew nothing. Otherwise one ``<figure>`` per figure that carries a
        data URI, in the study's own order.
    """
    if not isinstance(result, Mapping) or not result.get("ok"):
        return ""
    parts = []
    for figure in result.get("figures") or ():
        if not isinstance(figure, Mapping):
            continue
        data_uri = figure.get("data_uri")
        if not data_uri:
            # A caption with no image above it is a claim about a picture that
            # is not on the page: the figure is skipped, not half-drawn.
            continue
        title = _esc(figure.get("title") or "")
        caption = _esc(figure.get("caption") or "")
        parts.append(
            '<figure style="margin:0 0 6px 0;">'
            f'<img src="{_esc(data_uri)}" alt="{title}" '
            'style="max-width:100%;height:auto;">'
            f'<figcaption style="font-size:0.72rem;opacity:0.8;">{title}'
            + (f" &mdash; {caption}" if caption else "")
            + "</figcaption></figure>"
        )
    if not parts:
        return (f'<div class="text-caption">{_study_label(result)} '
                "produced no figures.</div>")
    return "".join(parts)


def record_html(history: Iterable[Mapping[str, Any]] = None) -> str:
    """The activity record as a small table, NEWEST FIRST, or ``""`` when empty.

    ``history`` is the OLDEST-first list :attr:`StudyJob.history` holds. The
    ORDER and the row FIELDS are :func:`record_rows`' own and are not derived
    again here: this renders the rows that function returns, so the table and
    ``record_rows`` cannot disagree about which run is on top or what a row
    carries.

    A row shows the record's ``when`` and its ``summary`` -- the one line
    :func:`format_record` builds, which already carries the study, its params,
    the wall time and the claim -- and a row whose ``ok`` is False is marked
    ``failed`` in front of it. Everything is escaped (:func:`_esc`).

    Returns:
        ``""`` for an empty (or missing) history: nothing has been run, so the
        page shows no record section at all rather than an empty table.
    """
    rows = record_rows(history)
    if not rows:
        return ""
    out = ['<table style="width:100%;border-collapse:collapse;'
           'font-size:0.72rem;">']
    for row in rows:
        text = row["summary"] or row["study"]
        if not row["ok"]:
            text = f"failed: {text}" if text else "failed"
        out.append(
            "<tr>"
            '<td style="padding:1px 4px 1px 0;vertical-align:top;'
            f'white-space:nowrap;">{_esc(row["when"])}</td>'
            f'<td style="padding:1px 0;vertical-align:top;">{_esc(text)}</td>'
            "</tr>"
        )
    out.append("</table>")
    return "".join(out)


# ---------------------------------------------------------------------------
# the job: ONE study at a time, on a thread, with a status a page can poll
# ---------------------------------------------------------------------------
def _job_failed(name_or_study, submitted, exc: BaseException,
                wall_s: float) -> dict:
    """The failed-run dict for a runner that RAISED, in :func:`_failed`'s shape.

    :func:`_failed` is not reused as it stands: it reads ``name`` and ``title``
    off a study object, and a runner can raise before any study was resolved --
    an unknown study name raises inside ``resolve``. So the name is taken from
    the argument itself, and the title, unknown at this point, is left empty
    rather than guessed. ``values`` are the RAW submitted strings: if the runner
    never got as far as ``coerce`` then nothing validated them, and printing
    them as coerced values would be a claim this dict cannot make.
    """
    if isinstance(name_or_study, str):
        name = name_or_study
    else:
        name = str(getattr(name_or_study, "name", "") or "")
    return {
        "ok": False,
        "study": name,
        "title": str(getattr(name_or_study, "title", "") or ""),
        "values": dict(submitted or {}),
        "metrics": [],
        "figures": [],
        "log": "",
        "wall_s": round(float(wall_s), 3),
        "claim": CLAIM_RECORD_ONLY,
        "status": f"{type(exc).__name__}: {exc}",
    }


class StudyJob:
    """ONE study at a time, on a daemon thread, with a status a page can poll.

    :func:`run_study` is BLOCKING: it returns a plain dict and does not come
    back until the study has finished. A page that starts a study from a button
    press cannot call it on its event loop -- it would freeze for the length of
    the run. This class is the thin wrapper that moves that call onto a daemon
    thread and lets the page ask, on each tick, whether anything came out
    (:meth:`poll`).

    ONE AT A TIME, BY CONSTRUCTION. :meth:`start` refuses while a run is in
    flight, and the only way back to ``"idle"`` is :meth:`poll` draining the
    finished result. That is not tidiness; it is the rule the module docstring
    states: the study plotters draw through matplotlib's process-global pyplot
    state, and ``run_study`` captures a run's prints with
    ``contextlib.redirect_stdout``, which is process-global too. Two studies at
    once would mix each other's figures and each other's log. One instance is
    one job, and the module's :data:`JOB` is the singleton a page uses.

    WHAT THE LOCK PROTECTS. ``self._lock`` guards the STATE TRANSITIONS and
    nothing else: taking the job from ``"idle"`` to ``"running"`` (which is what
    makes a second :meth:`start` see the first), storing the finished result and
    moving to ``"done"`` at the end of the thread, and reading that result back
    out while resetting to ``"idle"`` in :meth:`poll`. It is deliberately NOT
    held while the runner runs: a lock held for the length of a study would make
    :meth:`poll` block for the whole run, which is the freeze this class exists
    to remove. The attributes below are therefore plain public ones, safe for
    the page to READ at any moment; they are written only by these methods, so a
    page must not assign to them.

    HISTORY. ``history`` is the activity list: one RECORD DICT per finished run
    -- the element shape :func:`record_rows` reads (``when``, ``study``,
    ``summary``, ``claim``, ``ok``, built by the one helper behind
    :func:`format_record`, and holding that function's line as ``summary``) --
    OLDEST FIRST -- appended in run order, which is exactly the contract
    :func:`record_rows` documents for the list it is handed -- and capped at
    :data:`HISTORY_CAP`, the cap dropping the oldest entries off the front.
    ``record_rows(JOB.history)`` is the intended call: the elements need no
    translating on the way to the table, and ``record_rows`` does the reversing,
    so the ROWS come out newest first. :meth:`poll` is the ONLY thing that adds
    to a history -- a run nobody polled has not been recorded anywhere, because
    nothing has read its result.
    """

    def __init__(self, runner=None):
        """An idle job with an empty history.

        ``runner`` defaults to this module's :func:`run_study` -- the real
        thing, and the reason the one-at-a-time rule exists. A test passes its
        own; the calling convention is the same, ``runner(name_or_study,
        submitted)`` returning a result dict.
        """
        self._runner = run_study if runner is None else runner
        self._lock = threading.Lock()
        self.status = "idle"
        self.name = ""
        self.submitted = {}
        self.result = None
        self.history = []

    def busy(self) -> bool:
        """True while a run is in flight -- the one state :meth:`start` refuses on.

        A read of ``status`` with no lock taken: it is one attribute holding one
        of three strings, and the worst a reader can see is the value one
        transition old.
        """
        return self.status == "running"

    def start(self, name_or_study, submitted=None) -> bool:
        """Start ONE study on a daemon thread; ``False`` if one is already running.

        Args:
            name_or_study: A registered study name, or a Study object -- exactly
                what :func:`run_study` takes, passed on to it unchanged.
            submitted: Raw ``key -> value`` mapping from the form, or ``None``
                for the declared defaults.

        Returns:
            ``True`` when this call started the run. ``False`` when a run was
            already in flight (nothing is queued and nothing is replaced: the
            running job's ``name``, ``submitted`` and any finished ``result``
            are left alone), or when a thread could not be started at all -- in
            which case the job is back to ``"idle"`` so a later start can try
            again.

        Raises:
            Nothing. A study that fails is a failed RESULT delivered by
            :meth:`poll`, never an exception out of the button press. On success
            this returns while the run has only just begun -- poll for the
            answer.
        """
        with self._lock:
            if self.status == "running":
                return False
            self.status = "running"
            self.name = (name_or_study if isinstance(name_or_study, str)
                         else str(getattr(name_or_study, "name", "") or ""))
            self.submitted = dict(submitted or {})
            self.result = None
            try:
                thread = threading.Thread(
                    target=self._work,
                    args=(name_or_study, submitted),
                    name="study-run",
                    daemon=True,
                )
                thread.start()
            except BaseException:
                # A thread that could not be started has left no run behind: go
                # back to idle rather than leave a job that looks busy forever.
                self.status = "idle"
                return False
        return True

    def _work(self, name_or_study, submitted) -> None:
        """The thread body: run, store the outcome, end as ``"done"``.

        Whatever the runner does -- return, raise, or die on something no
        ``run_study`` would ever raise -- the outcome is stored and ``status``
        ends ``"done"``. Status must NEVER still be ``"running"`` once a thread
        has ended: such a job would refuse every later start for the life of the
        process, with nothing running that could ever finish it.
        """
        started = time.perf_counter()
        result = None
        try:
            result = self._runner(name_or_study, submitted)
        except BaseException as exc:  # noqa: BLE001 - a failed run IS a result
            result = _job_failed(name_or_study, submitted, exc,
                                 time.perf_counter() - started)
        finally:
            with self._lock:
                self.result = result
                self.status = "done"

    def poll(self) -> dict | None:
        """The finished result, ONCE -- and the only way a record enters history.

        Returns ``None`` while nothing has finished (``"idle"`` or
        ``"running"``), and ``None`` on every call after the first for a given
        run: the result is handed over and the job returns to ``"idle"`` in the
        same step, so a second poll has nothing left to report and a new
        :meth:`start` is allowed.

        A FAILED run is a result here: its dict (``ok=False`` with ``status``
        naming the cause) comes back rather than ``None``, and it goes into
        ``history`` exactly like a run that worked.

        What goes into ``history`` is :func:`_record_entry`'s dict -- the very
        shape :func:`record_rows` reads -- APPENDED in run order (oldest first,
        the order that function documents for its argument), so
        ``record_rows(JOB.history)`` is the intended call: it reverses for
        display and the table comes out newest first. The cap drops the oldest
        entries, so what survives is the last :data:`HISTORY_CAP` runs.
        """
        with self._lock:
            if self.status != "done":
                return None
            result = self.result
            self.status = "idle"
        self.history.append(_record_entry(result))
        if len(self.history) > HISTORY_CAP:
            del self.history[:len(self.history) - HISTORY_CAP]
        return result


JOB = StudyJob()
"""The module's one job -- the page's, since a page runs one study at a time.

Built with the real :func:`run_study` runner. Nothing in this module calls it,
and a test that is not checking this name leaves it alone: a job belongs to
whoever is holding the button.
"""
