"""Tests for the headless Study Console core, ``server/study_console.py``.

Fast by construction: the only contact with the real catalogue is decoration
(``catalogue``/``form_spec``/``default_form`` read ``Param`` declarations and
call no run function at all), and every actual RUN goes through a SYNTHETIC
``Study`` built here whose ``run`` returns two metrics and pushes a 1x1 PNG.
No solver is invoked, so the file costs a few seconds and runs anywhere.
"""
import base64
import pathlib
import struct
import sys
import zlib

import pytest

_REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import study_console                                    # noqa: E402
from emfit import studies as studies_mod                # noqa: E402

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"

SUCCESS_KEYS = {
    "ok", "study", "title", "values", "metrics", "figures", "log", "wall_s",
    "claim",
}
FAILURE_KEYS = SUCCESS_KEYS | {"status"}


def _png_1x1() -> bytes:
    """A genuinely valid 1x1 greyscale PNG, built here so no fixture is needed."""
    def chunk(tag: bytes, data: bytes) -> bytes:
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0)
    return (PNG_MAGIC
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(b"\x00\x00"))
            + chunk(b"IEND", b""))


PNG_1X1 = _png_1x1()


def _run_two_metrics(values, sink):
    """A stand-in run: prints, draws one 1x1 figure, returns two metrics."""
    print("synthetic: solving", values["mode"])
    sink.add("demo-figure", "A 1x1 PNG", PNG_1X1, caption="one pixel")
    return {"cells": str(values["cells"]), "mode used": values["mode"]}


def _synthetic(run=_run_two_metrics):
    """One study per test with one param of each kind -- nothing else."""
    return studies_mod.Study(
        name="synthetic_demo",
        title="Synthetic study",
        blurb="A study built in the test; it solves nothing.",
        params=(
            studies_mod.Param("cells", "Cells", "int", 6, lo=2, hi=10),
            studies_mod.Param("mode", "Mode", "choice", "fast",
                              choices=("fast", "slow")),
            studies_mod.Param("verbose", "Verbose", "bool", False),
            studies_mod.Param("label", "Label", "str", ""),
        ),
        run=run,
    )


# ---------------------------------------------------------------------------
# catalogue / form description (the REAL registry, nothing run)
# ---------------------------------------------------------------------------
def test_catalogue_lists_the_registered_studies_ordered_by_name():
    rows = study_console.catalogue()
    names = [entry["name"] for entry in rows]
    assert names == sorted(names)
    assert {"cavity", "modes", "duct", "scatter", "rcs", "microstrip",
            "microstrip_board"} <= set(names)
    for entry in rows:
        assert set(entry) == {"name", "title", "blurb", "n_params", "defaults"}
        assert entry["n_params"] == len(entry["defaults"])
        assert entry["title"]


def test_form_spec_of_the_real_cavity_study():
    spec = study_console.form_spec("cavity")
    assert [entry["key"] for entry in spec] == [
        "nx", "ny", "nz", "fmax", "nsteps"]
    assert [entry["widget"] for entry in spec] == ["number"] * 5
    assert [entry["default"] for entry in spec] == [10, 7, 5, 400.0, 1800]
    nx, _ny, _nz, fmax, _nsteps = spec
    assert (nx["lo"], nx["hi"], nx["unit"]) == (4, 14, "")
    assert nx["hint"] == "4..14"
    assert nx["help"]
    assert fmax["hint"] == "MHz, 100..1000"
    for entry in spec:
        assert set(entry) == {
            "key", "label", "kind", "default", "choices", "lo", "hi", "unit",
            "help", "widget", "hint",
        }


def test_form_spec_makes_a_choice_a_select_with_its_choices():
    spec = {entry["key"]: entry for entry in study_console.form_spec("duct")}
    termination = spec["termination"]
    assert termination["widget"] == "select"
    assert termination["choices"] == ["mur", "pml", "pec"]
    assert termination["default"] == "mur"
    assert termination["hint"] == ""


def test_form_spec_covers_every_kind_on_a_synthetic_study():
    spec = study_console.form_spec(_synthetic())
    assert [entry["widget"] for entry in spec] == [
        "number", "select", "checkbox", "text"]
    assert spec[0]["hint"] == "2..10"
    assert spec[2]["hint"] == ""          # bool: no unit, no bounds
    assert spec[3]["hint"] == ""


def test_default_form_seeds_strings_with_bools_spelled_the_coerce_way():
    assert study_console.default_form(_synthetic()) == {
        "cells": "6",
        "mode": "fast",
        "verbose": "false",
        "label": "",
    }
    assert study_console.default_form("cavity")["fmax"] == "400.0"


def test_resolve_takes_a_name_or_a_study_and_refuses_anything_else():
    assert study_console.resolve("cavity").name == "cavity"
    synthetic = _synthetic()
    assert study_console.resolve(synthetic) is synthetic
    with pytest.raises(TypeError):
        study_console.resolve(123)


# ---------------------------------------------------------------------------
# run_study: the success path
# ---------------------------------------------------------------------------
def test_run_study_returns_metrics_figures_and_a_record():
    result = study_console.run_study(_synthetic(), {
        "cells": "8", "mode": "slow", "verbose": "true", "label": "hello world",
    })
    assert set(result) == SUCCESS_KEYS
    assert result["ok"] is True
    assert result["study"] == "synthetic_demo"
    assert result["title"] == "Synthetic study"
    assert result["values"] == {
        "cells": 8, "mode": "slow", "verbose": True, "label": "hello world"}
    assert result["metrics"] == [["cells", "8"], ["mode used", "slow"]]
    assert result["claim"] == "RECORD_ONLY"
    assert isinstance(result["wall_s"], float) and result["wall_s"] >= 0.0
    assert "synthetic: solving slow" in result["log"]

    (figure,) = result["figures"]
    assert set(figure) == {"slug", "title", "caption", "png", "data_uri"}
    assert figure["slug"] == "demo-figure"
    assert figure["title"] == "A 1x1 PNG"
    assert figure["caption"] == "one pixel"
    assert figure["png"] == PNG_1X1
    assert figure["data_uri"].startswith("data:image/png;base64,")
    assert base64.b64decode(figure["data_uri"].split(",", 1)[1]) == PNG_1X1


def test_run_study_of_the_seeded_form_runs_the_declared_defaults():
    synthetic = _synthetic()
    result = study_console.run_study(
        synthetic, study_console.default_form(synthetic))
    assert result["ok"] is True
    assert result["values"] == synthetic.defaults()
    assert result["values"]["label"] == ""


def test_run_study_with_no_submission_runs_the_declared_defaults():
    synthetic = _synthetic()
    assert study_console.run_study(synthetic)["values"] == synthetic.defaults()


# ---------------------------------------------------------------------------
# run_study: a rejected submission (coerce's own sentence, verbatim)
# ---------------------------------------------------------------------------
def test_an_out_of_range_int_is_refused_with_coerce_message_quoted():
    synthetic = _synthetic()
    result = study_console.run_study(synthetic, {"cells": "99"})
    assert set(result) == FAILURE_KEYS
    assert result["ok"] is False
    assert result["metrics"] == [] and result["figures"] == []
    assert result["claim"] == "RECORD_ONLY"
    with pytest.raises(ValueError) as caught:
        studies_mod.coerce(synthetic, {"cells": "99"})
    assert result["status"] == str(caught.value)
    assert "above the maximum" in result["status"]


def test_an_unknown_key_is_refused_with_coerce_message_quoted():
    synthetic = _synthetic()
    result = study_console.run_study(synthetic, {"nope": "1"})
    assert result["ok"] is False
    with pytest.raises(ValueError) as caught:
        studies_mod.coerce(synthetic, {"nope": "1"})
    assert result["status"] == str(caught.value)
    assert "unknown parameter(s) nope" in result["status"]
    assert "valid:" in result["status"]


def test_a_refused_submission_never_calls_the_study():
    called = []

    def run(values, sink):                      # pragma: no cover - must not run
        called.append(values)
        return {}

    result = study_console.run_study(_synthetic(run), {"mode": "sideways"})
    assert result["ok"] is False
    assert called == []


# ---------------------------------------------------------------------------
# run_study: a study that raises
# ---------------------------------------------------------------------------
def test_a_raising_run_is_a_failed_result_that_keeps_its_log():
    def boom(values, sink):
        print("about to fail")
        raise RuntimeError("detector exploded")

    result = study_console.run_study(_synthetic(boom), {"cells": "8"})
    assert set(result) == FAILURE_KEYS
    assert result["ok"] is False
    assert result["status"] == "RuntimeError: detector exploded"
    assert "about to fail" in result["log"]
    assert result["values"]["cells"] == 8
    assert result["metrics"] == [] and result["figures"] == []


def test_a_very_chatty_run_cannot_exceed_the_log_cap():
    def chatty(values, sink):
        for i in range(study_console.LOG_CAP):
            print(f"line {i}")
        return {}

    result = study_console.run_study(_synthetic(chatty), {})
    assert result["ok"] is True
    assert len(result["log"]) <= study_console.LOG_CAP + 200
    assert "truncated" in result["log"]


# ---------------------------------------------------------------------------
# the record: one line, then the rows
# ---------------------------------------------------------------------------
def test_format_record_is_one_line_with_params_wall_and_the_claim():
    result = study_console.run_study(_synthetic(), {
        "cells": "8", "mode": "slow", "label": "hello world"})
    record = study_console.format_record(result, "2026-01-02T03:04:05")
    assert record.startswith("2026-01-02T03:04:05 study=synthetic_demo")
    assert "cells=8" in record
    assert "mode=slow" in record
    assert "label=hello_world" in record       # spaces never split the line
    assert "wall=" in record and record.endswith("claim=RECORD_ONLY")
    assert "--set" not in record
    assert "\n" not in record


def test_format_record_marks_a_failed_run_and_defaults_its_own_stamp():
    result = study_console.run_study(_synthetic(), {"cells": "99"})
    record = study_console.format_record(result)
    assert "study=synthetic_demo failed " in record
    assert record.endswith("claim=RECORD_ONLY")
    assert "\n" not in record
    assert record.split(" ", 1)[0]                 # it stamped a time itself


def test_record_rows_puts_the_newest_entry_first():
    history = [
        {"when": "t1", "study": "cavity", "summary": "one",
         "claim": "RECORD_ONLY", "ok": True},
        {"when": "t2", "study": "duct", "summary": "two",
         "claim": "RECORD_ONLY", "ok": False},
        {"when": "t3", "study": "modes", "summary": "three", "ok": True},
    ]
    rows = study_console.record_rows(history)
    assert [row["when"] for row in rows] == ["t3", "t2", "t1"]
    assert [row["study"] for row in rows] == ["modes", "duct", "cavity"]
    assert rows[0]["ok"] is True and rows[1]["ok"] is False
    for row in rows:
        assert set(row) == {"when", "study", "summary", "claim", "ok"}
        assert isinstance(row["ok"], bool)
    assert rows[0]["claim"] == ""      # a record that made no claim is not handed one
    assert [entry["when"] for entry in history] == ["t1", "t2", "t3"]


def test_record_rows_survives_an_empty_or_missing_history():
    assert study_console.record_rows() == []
    assert study_console.record_rows([]) == []
