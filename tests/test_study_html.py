"""Tests for the three HTML strings the Study Console's divs are bound to.

Pure string work: every result dict here is built by hand in the shape
``study_console.run_study`` documents (a success result carries ``ok, study,
title, values, metrics, figures, log, wall_s, claim``), and no study is run, so
the file costs no solver and no display. What is checked is the HTML: the order
of the rows, the shapes of the three answers, and -- most of all -- that every
character a study supplied comes out escaped.
"""
import pathlib
import sys

_REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import study_console                                    # noqa: E402

SCRIPT = "<script>alert(1)</script>"

METRIC_PAIRS = [
    ["cells", "8"],
    ["mode used", "slow"],
    ["gain", "1.5"],
]


def _result(**over):
    """A success result in run_study's shape, with the parts a test overrides."""
    result = {
        "ok": True,
        "study": "synthetic_demo",
        "title": "Synthetic study",
        "values": {"cells": 8},
        "metrics": [list(pair) for pair in METRIC_PAIRS],
        "figures": [],
        "log": "",
        "wall_s": 0.25,
        "claim": "RECORD_ONLY",
    }
    result.update(over)
    return result


def _figure(index):
    """One figure in _figures()' shape; the png bytes are ASCII on purpose.

    That makes the "the raw bytes are not in the HTML" assertion check something
    a substring search can actually see, rather than a byte soup that could
    never appear in a string anyway.
    """
    return {
        "slug": f"fig-{index}",
        "title": f"Figure {index}",
        "caption": f"caption {index}",
        "png": f"RAWPNGBYTES{index}".encode("ascii"),
        "data_uri": f"data:image/png;base64,AAAA{index}=",
    }


# ---------------------------------------------------------------------------
# the HTML renderers are public
# ---------------------------------------------------------------------------
def test_the_three_renderers_are_exported():
    for name in ("metrics_html", "figures_html", "record_html"):
        assert name in study_console.__all__
        assert callable(getattr(study_console, name))


# ---------------------------------------------------------------------------
# metrics_html
# ---------------------------------------------------------------------------
def test_metrics_html_renders_every_pair_in_the_studys_own_order():
    html = study_console.metrics_html(_result())
    assert "<table" in html and "</table>" in html
    assert "Synthetic study" in html               # the header row names it
    positions = [html.index(label) for label, _value in METRIC_PAIRS]
    assert positions == sorted(positions)
    for label, value in METRIC_PAIRS:
        assert label in html and value in html
    # one <tr> per pair plus the header row
    assert html.count("<tr>") == len(METRIC_PAIRS) + 1


def test_metrics_html_of_a_failed_run_is_empty():
    failed = _result(
        ok=False, metrics=[], figures=[],
        status="cells: 99 is above the maximum 10")
    assert study_console.metrics_html(failed) == ""
    # a failed result that (against the module's rule) still carried metrics is
    # not turned into a table either: only ok decides that
    assert study_console.metrics_html(_result(ok=False)) == ""


def test_metrics_html_says_so_when_the_study_reported_no_metrics():
    html = study_console.metrics_html(_result(metrics=[]))
    assert html
    assert "Synthetic study" in html
    assert "no metrics" in html
    assert "<table" not in html


def test_metrics_html_skips_entries_that_are_not_label_value_pairs():
    html = study_console.metrics_html(_result(metrics=[
        ["kept", "1"], None, ["only-a-label"], {"label": "mapped",
                                                 "value": "2"}]))
    assert "kept" in html
    assert "mapped" in html and "2" in html
    assert html.count("<tr>") == 3                 # header row + two real pairs


# ---------------------------------------------------------------------------
# figures_html
# ---------------------------------------------------------------------------
def test_figures_html_carries_the_data_uri_and_caption_never_the_raw_png():
    first, second = _figure(1), _figure(2)
    html = study_console.figures_html(_result(figures=[first, second]))
    for figure in (first, second):
        assert figure["data_uri"] in html
        assert figure["title"] in html
        assert figure["caption"] in html
        assert figure["png"].decode("ascii") not in html
    assert html.count("<figure") == 2
    assert html.count("<img") == 2
    assert html.count("<figcaption") == 2
    assert "max-width:100%" in html
    assert html.index(first["data_uri"]) < html.index(second["data_uri"])


def test_figures_html_of_a_failed_run_is_empty():
    assert study_console.figures_html(_result(ok=False)) == ""
    assert study_console.figures_html(_result(ok=False,
                                              figures=[_figure(1)])) == ""


def test_figures_html_says_so_when_the_study_produced_no_figures():
    html = study_console.figures_html(_result(figures=[]))
    assert html
    assert "Synthetic study" in html
    assert "no figures" in html
    assert "<img" not in html


# ---------------------------------------------------------------------------
# record_html
# ---------------------------------------------------------------------------
def test_record_html_of_an_empty_history_is_empty():
    assert study_console.record_html([]) == ""
    assert study_console.record_html() == ""
    assert study_console.record_html(None) == ""


def test_record_html_is_newest_first():
    history = [
        {"when": "t1", "study": "cavity", "summary": "OLDEST-RUN-LINE",
         "claim": "RECORD_ONLY", "ok": True},
        {"when": "t2", "study": "duct", "summary": "NEWEST-RUN-LINE",
         "claim": "RECORD_ONLY", "ok": False},
    ]
    html = study_console.record_html(history)
    assert html.index("NEWEST-RUN-LINE") < html.index("OLDEST-RUN-LINE")
    assert html.count("<tr>") == 2
    assert "failed: NEWEST-RUN-LINE" in html       # ok=False is marked
    assert "failed: OLDEST-RUN-LINE" not in html
    # the history handed in is the page's list and is not reordered here
    assert [entry["when"] for entry in history] == ["t1", "t2"]


def test_record_html_survives_entries_missing_their_fields():
    html = study_console.record_html([None, {}, {"study": "cavity"}])
    assert html.count("<tr>") == 3
    assert "cavity" in html


# ---------------------------------------------------------------------------
# escaping: every study-supplied character is escaped in all three
# ---------------------------------------------------------------------------
def test_every_study_supplied_string_is_escaped():
    evil = _result(
        title=f"Synthetic {SCRIPT} & 'quoted'",
        metrics=[[f"label {SCRIPT}", 'value <b>&"quoted"']],
        figures=[{"slug": "s", "title": f"title {SCRIPT}",
                  "caption": "caption & <i>more</i>",
                  "png": b"RAWPNG",
                  "data_uri": "data:image/png;base64,AAAA="}],
    )
    metrics = study_console.metrics_html(evil)
    figures = study_console.figures_html(evil)
    record = study_console.record_html([
        {"when": "t1", "study": "cavity",
         "summary": f"summary {SCRIPT} & more", "claim": "RECORD_ONLY",
         "ok": True}])
    for html in (metrics, figures, record):
        assert html
        assert "<script>" not in html
        assert "&lt;script&gt;" in html
        assert "alert(1)" in html                  # escaped, not dropped
        assert "&amp;" in html
    assert "<b>" not in metrics and "&lt;b&gt;" in metrics
    assert "&quot;quoted&quot;" in metrics
    assert "&#x27;" in metrics                     # the quote in the title
    assert "<i>" not in figures and "&lt;i&gt;" in figures
    assert "<figure" in figures                    # the markup itself is markup


# ---------------------------------------------------------------------------
# tolerance: nothing raises on a malformed or partial result
# ---------------------------------------------------------------------------
def test_none_of_the_three_raises_on_a_bare_or_partial_result():
    assert study_console.metrics_html({}) == ""
    assert study_console.figures_html({}) == ""
    assert study_console.record_html({}) == ""
    for partial in (
        {"ok": True},
        {"ok": True, "metrics": [["a", "1"]]},
        {"ok": True, "metrics": None, "figures": None, "title": None},
        {"ok": True, "figures": [None, {}, {"title": "no image"}]},
        {"ok": False, "status": "nope"},
        {"title": "only a title"},
    ):
        assert isinstance(study_console.metrics_html(partial), str)
        assert isinstance(study_console.figures_html(partial), str)
    assert isinstance(study_console.record_html([None, {}, {"summary": "x"}]),
                      str)
    # not a mapping at all: the answer is "nothing to show", not a traceback
    for junk in (None, [], "ok", 7):
        assert study_console.metrics_html(junk) == ""
        assert study_console.figures_html(junk) == ""
