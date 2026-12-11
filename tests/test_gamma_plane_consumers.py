"""DR-46: the two consumers of the ``gamma_plane`` block read it correctly.

``run_build_A.py`` writes ``gamma_plane`` with ``valid`` / ``invalid_reason``
and leaves the four numeric leaves ``null`` when the ratio cannot be formed.
A pre-v2 record wrote the bare ``NaN`` token there instead.  Both readers are
display-only, so they must render the absence legibly and say why -- never
print ``nan``/``None`` and never die on the ``null``.

The two reader scripts are not importable packages (they live under
evidence/termination and parse no arguments at import), so they are loaded by
path here.
"""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
TERMINATION = REPO / "evidence" / "termination"

# The recorded p51 ghost-wave values (the reference the sweep divides by).
FINITE_ABS = 0.04390825210124855
FINITE_ARG = -113.73732499408094
FINITE_IM = -0.04019363823632474
FINITE_RE = -0.01767501196362401

PLANE_ARTEFACT = "build_A_50ohm_p51_plane.json"


def _load(name):
    spec = importlib.util.spec_from_file_location(
        name, TERMINATION / ("%s.py" % name))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


sweep = _load("read_s21_plane_sweep")
split_tests = _load("analyze_split_tests")


def _finite_gamma():
    return {"abs": FINITE_ABS, "arg_deg": FINITE_ARG, "im": FINITE_IM,
            "re": FINITE_RE, "basis": "b_over_f"}


def _migrated_gamma():
    """What run_build_A.py writes now when the ratio cannot be formed."""
    return {"abs": None, "arg_deg": None, "im": None, "re": None,
            "basis": "b_over_f", "valid": False,
            "invalid_reason": "plane_beyond_load"}


def _legacy_gamma():
    """What a pre-v2 record wrote in the same place: the bare NaN token."""
    nan = float("nan")
    return {"abs": nan, "arg_deg": nan, "im": nan, "re": nan,
            "basis": "b_over_f"}


def _payload(gamma):
    return {
        "s11": {"magnitude": 0.32586326001662264},
        "s21": {"magnitude": 0.21, "s21_plane_index": 51},
        "gamma_plane": gamma,
    }


# --------------------------------------------------------------------------
# evidence/termination/read_s21_plane_sweep.py
# --------------------------------------------------------------------------

@pytest.mark.parametrize("make", [_migrated_gamma, _legacy_gamma],
                         ids=["migrated-null", "legacy-nan"])
def test_row_cells_renders_an_unpublished_plane_as_n_a(make):
    cells = sweep.row_cells(51, _payload(make()))
    assert cells[2] == sweep.NO_VALUE      # |gamma_plane|
    assert cells[3] == sweep.NO_VALUE      # arg_deg
    assert cells[7] == sweep.NO_VALUE      # |gp|/ref
    joined = " ".join(cells)
    assert "nan" not in joined.lower()
    assert "None" not in joined
    # the rest of the row is still a record, and still gets printed
    assert cells[0] == "51"
    assert cells[1] == "51"
    assert cells[4] == "%.6f" % 0.32586326001662264
    assert cells[5] == "%.6f" % 0.21
    assert cells[6].endswith("x")


@pytest.mark.parametrize("make,needle",
                         [(_migrated_gamma, "plane_beyond_load"),
                          (_legacy_gamma, "pre-v2")],
                         ids=["migrated-null", "legacy-nan"])
def test_row_note_names_the_file_and_the_reason(make, needle):
    path = Path("evidence/termination") / PLANE_ARTEFACT
    note = sweep.row_note(51, _payload(make()), path)
    assert note is not None
    assert str(path) in note
    assert "51" in note
    assert needle in note


def test_row_note_is_silent_when_the_plane_publishes_a_number():
    path = Path("evidence/termination") / PLANE_ARTEFACT
    assert sweep.row_note(51, _payload(_finite_gamma()), path) is None


def test_row_cells_still_prints_a_finite_plane():
    cells = sweep.row_cells(51, _payload(_finite_gamma()))
    assert cells[2] == "%.6f" % FINITE_ABS
    assert cells[3] == "%+.3f" % FINITE_ARG
    assert cells[7] == "%.2fx" % (FINITE_ABS / sweep.REF_GAMMA_PLANE)
    assert cells[7].endswith("x")


def test_an_absent_file_stays_missing_not_n_a():
    cells = sweep.row_cells(51, None)
    assert cells[0] == "51"
    assert all(cell == sweep.MISSING for cell in cells[1:])
    assert sweep.NO_VALUE not in cells


def test_sweep_main_prints_n_a_and_the_reason_without_nan(monkeypatch, capsys):
    path = Path("evidence/termination") / PLANE_ARTEFACT
    monkeypatch.setattr(
        sweep, "read_row", lambda col: (path, _payload(_migrated_gamma())))
    assert sweep.main(["51"]) == 0
    out = capsys.readouterr().out
    assert "n/a" in out
    assert "plane_beyond_load" in out
    rows = [line for line in out.splitlines() if "0.325863" in line]
    assert len(rows) == 1
    assert "n/a" in rows[0]
    assert "nan" not in rows[0].lower()
    assert "None" not in rows[0]


# --------------------------------------------------------------------------
# evidence/termination/analyze_split_tests.py
# --------------------------------------------------------------------------

@pytest.mark.parametrize("make,needle",
                         [(_migrated_gamma, "plane_beyond_load"),
                          (_legacy_gamma, "non-finite")],
                         ids=["migrated-null", "legacy-nan"])
def test_stored_gamma_plane_abs_refuses_to_invent_a_number(make, needle):
    value, why = split_tests.stored_gamma_plane_abs({"gamma_plane": make()})
    assert value is None
    assert why is not None
    assert needle in why


def test_stored_gamma_plane_abs_reads_a_finite_record():
    value, why = split_tests.stored_gamma_plane_abs(
        {"gamma_plane": _finite_gamma()})
    assert value == FINITE_ABS
    assert isinstance(value, float)
    assert why is None


def test_fmt_gamma_renders_the_absent_value_legibly():
    assert split_tests._fmt_gamma(None) == "n/a"
    assert split_tests._fmt_gamma(FINITE_ABS) == "%.6f" % FINITE_ABS


def _record(gamma):
    return {
        "s11": {"magnitude": 0.32586326001662264},
        "s21_plane": {
            "v": {"re": 1.0, "im": 0.0},
            "i": {"re": 0.01, "im": 0.0},
            "a": {"re": 0.5, "im": 0.0},
            "b": {"re": 0.1, "im": 0.0},
            "x_m": 0.0204,
            "s21_plane_index": 51,
        },
        "run": {"station_fit": {"z0_re": 50.0, "z0_im": 0.0},
                "reference": "build_A_50ohm"},
        "geometry": {"f_hz": 2.4e9, "dt_s": 1.0e-12, "cell_m": 0.0004},
        "gamma_plane": gamma,
    }


@pytest.mark.parametrize("make,needle",
                         [(_migrated_gamma, "plane_beyond_load"),
                          (_legacy_gamma, "non-finite")],
                         ids=["migrated-null", "legacy-nan"])
def test_load_column_survives_a_record_without_a_gamma_plane(
        make, needle, tmp_path, monkeypatch):
    (tmp_path / PLANE_ARTEFACT).write_text(json.dumps(_record(make())))
    monkeypatch.setattr(split_tests, "TERM", tmp_path)
    rec = split_tests.load_column(51)
    assert rec["gamma_plane_stored"] is None
    assert needle in rec["gamma_plane_stored_why"]
    # the analysis inputs are untouched by the missing gamma_plane
    assert rec["v"] == complex(1.0, 0.0)
    assert rec["zc"] == complex(50.0, 0.0)
    assert rec["x_m"] == 0.0204
    assert rec["path"].name == PLANE_ARTEFACT


def test_load_column_reads_a_finite_gamma_plane(tmp_path, monkeypatch):
    (tmp_path / PLANE_ARTEFACT).write_text(json.dumps(_record(_finite_gamma())))
    monkeypatch.setattr(split_tests, "TERM", tmp_path)
    rec = split_tests.load_column(51)
    assert rec["gamma_plane_stored"] == FINITE_ABS
    assert rec["gamma_plane_stored_why"] is None
