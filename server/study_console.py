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

No trame, no plotter, no global mutable state: every function here is pure in
the sense that it keeps nothing between calls, so the whole module is drivable
from a test with no server running and no display present.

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
what enforces that. This module keeps no lock of its own, and none placed here
could help: a lock in this module could not serialise another caller's prints.
"""

from __future__ import annotations

import base64
import contextlib
import io
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Mapping

__all__ = [
    "CLAIM_RECORD_ONLY",
    "LOG_CAP",
    "catalogue",
    "default_form",
    "form_spec",
    "format_record",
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


def format_record(result: Mapping[str, Any], when: str = None) -> str:
    """ONE line for the activity record: when, study, its params, wall, claim.

    Written for a person reading the page, never for a command line: the params
    are ``key=value`` pairs, a value with spaces in it has them turned into
    underscores so the line still splits on whitespace, and no shell flag
    appears anywhere in it. A failed run says ``failed`` after the study name.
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
    return " ".join(parts)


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
