"""The live dump is ONE FILE PER ARM, and the picker is the way back to it.

A single fixed ``artifacts/live_run.npz`` meant that solving arm B destroyed
arm A's field data: the picture, the panel payloads and the loaded-dump line
all moved to B and there was nothing left on disk to switch back to. These
tests pin the three pieces that replace it, read out of the SHIPPED source
(never re-implemented):

* ``_live_dump_path`` names one file per arm, under ``LIVE_DUMP.parent`` and
  sanitised, so a picker value can never name a path;
* the solve press hands THAT file to ``solve_argv`` and records the arm on the
  job - the shared ``live_run.npz`` is not written at all;
* the Structure picker adopts a page a previous solve left in ``live_pages``
  (and runs no second solve), or says plainly that nothing was solved for that
  arm yet.

The panel caches are dropped in exactly ONE place - ``_adopt_page``, the door
both callers walk through - which is what keeps a solved page and a re-selected
page from drifting apart.
"""

from __future__ import annotations

import ast
import sys
import textwrap
import types
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SOURCE = REPO_ROOT / "server" / "poc_app.py"
TEXT = SOURCE.read_text(encoding="utf-8")
TREE = ast.parse(TEXT)


class _Holder:
    """A stand-in for a trame state object: attributes, nothing else."""

    def __init__(self, **values):
        self.__dict__.update(values)


def _node(name: str) -> ast.AST:
    """The FIRST def anywhere in the shipped file with this name."""
    for node in ast.walk(TREE):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.name == name:
                return node
    raise AssertionError(f"server/poc_app.py has no def {name!r}")


def _exec_def(name: str, namespace: dict):
    """Exec ONE shipped function into ``namespace``.

    The source segment starts at ``def``, so a decorator (``@ctrl.set``,
    ``@state.change``) is NOT run: these handlers are called directly, which
    is what the trame controller does anyway.
    """
    segment = textwrap.dedent(ast.get_source_segment(TEXT, _node(name)))
    exec(compile(segment, f"<{name}>", "exec"), namespace)
    return namespace[name]


def _paths(live_dump: Path):
    """``_live_dump_path`` over the shipped ``_structure_key`` it reads."""
    namespace: dict = {"LIVE_DUMP": live_dump}
    _exec_def("_structure_key", namespace)
    _exec_def("_live_dump_path", namespace)
    return namespace


# =============================================================================
# ONE FILE PER ARM
# =============================================================================


def test_each_arm_names_its_own_file_under_the_live_dump_directory() -> None:
    """Two arms never share a path, and every path is a sibling of LIVE_DUMP.

    The directory is ``LIVE_DUMP.parent`` read at CALL time: that is what lets
    a test point ``LIVE_DUMP`` at a temporary directory and have every arm
    follow it.
    """
    live_dump = Path("/artifacts/live_run.npz")
    namespace = _paths(live_dump)
    path_for = namespace["_live_dump_path"]

    arm_a = path_for("A")
    arm_b = path_for("B")
    assert arm_a != arm_b, (
        f"arms A and B share the dump {arm_a}: solving one overwrites the "
        "other's field data, which is the whole bug"
    )
    assert arm_a.name == "live_A.npz", f"arm A's dump is named {arm_a.name!r}"
    assert arm_b.name == "live_B.npz", f"arm B's dump is named {arm_b.name!r}"
    for arm in ("A", "B", None, "", "A/B", "../../etc/passwd"):
        produced = path_for(arm)
        assert produced.parent == live_dump.parent, (
            f"arm {arm!r} writes {produced}, which is not a direct child of "
            f"{live_dump.parent}: a picker value must never name a directory"
        )
        assert produced != live_dump, (
            f"arm {arm!r} writes the shared {live_dump} the per-arm naming "
            "replaced"
        )

    # The arm key is upper-cased first, so the two spellings of one arm land on
    # the SAME file rather than on two.
    assert path_for("b") == path_for("B") == arm_b, (
        f"'b' writes {path_for('b')} while 'B' writes {path_for('B')}"
    )


def test_a_punctuation_only_arm_lands_on_the_fallback_and_a_path_cannot_escape() -> None:
    """Sanitised, not trusted: the arm comes out of a browser value."""
    live_dump = Path("/artifacts/live_run.npz")
    path_for = _paths(live_dump)["_live_dump_path"]

    for blank in (None, "", "   ", "///", "..."):
        produced = path_for(blank)
        assert produced.name == "live_arm.npz", (
            f"the arm {blank!r} named the dump {produced.name!r} instead of "
            f"the fallback live_arm.npz"
        )
        assert produced.parent == live_dump.parent

    assert path_for("A/B").name == "live_A_B.npz", (
        f"'A/B' named the dump {path_for('A/B').name!r}: a separator in the "
        "arm must not become a directory in the path"
    )
    escaped = path_for("../../etc/passwd")
    assert escaped.parent == live_dump.parent, (
        f"the arm '../../etc/passwd' wrote OUTSIDE the live directory: "
        f"{escaped}"
    )
    assert escaped.name == "live_ETC_PASSWD.npz", (
        f"the traversal arm named the dump {escaped.name!r}"
    )


def test_the_directory_is_read_at_call_time_not_at_import(tmp_path: Path) -> None:
    """Patching ``LIVE_DUMP`` redirects every arm - the tests rely on it."""
    live_dump = tmp_path / "first" / "live_run.npz"
    namespace = _paths(live_dump)
    path_for = namespace["_live_dump_path"]
    assert path_for("B").parent == tmp_path / "first", (
        f"arm B wrote {path_for('B')}, not beside {live_dump}"
    )

    moved = tmp_path / "second" / "live_run.npz"
    namespace["LIVE_DUMP"] = moved
    assert path_for("B") == tmp_path / "second" / "live_B.npz", (
        f"after LIVE_DUMP moved to {moved} the arm still wrote {path_for('B')}: "
        "the directory was captured instead of read"
    )


# =============================================================================
# THE SOLVE PRESS WRITES THE ARM'S OWN FILE
# =============================================================================


def _press_namespace(tmp_path: Path, live_dump: Path, arm: str):
    """``_on_solve_start`` over recorders for everything it spawns or writes."""
    argv_calls: list = []
    started_watch: list = []
    threads: list = []

    class _RecordingJob:
        def __init__(self, argv, *args, **kwargs):
            self.argv = list(argv)
            self.status = "running"
            self.returncode = None
            self.kwargs = kwargs

    class _RecordingThread:
        def __init__(self, target=None, args=(), daemon=None, name=None):
            self.target, self.args, self.name = target, args, name
            self.started = False

        def start(self):
            self.started = True
            threads.append(self.name)

    def solve_argv(structure, xcut_mm, live_out, **kwargs):
        argv_calls.append((structure, xcut_mm, live_out, kwargs))
        return [
            "python3.12",
            "solver.py",
            "--vis-structure",
            str(structure),
            "--vis-dump",
            str(live_out),
        ]

    state = _Holder(
        solve_structure=arm,
        solve_xcut_mm=20.4,
        run_xcut_near_mm="20.4",
        solve_netlist_json="",
        solve_status="",
    )
    namespace: dict = {
        "sys": sys,
        "Path": Path,
        "state": state,
        "solve": {},
        "nt": None,
        "ctx": types.SimpleNamespace(available=True),
        "default_arm": "A",
        "LIVE_DUMP": live_dump,
        "RUN_CONFIG_FIELDS": (("run_xcut_near_mm", "x cut (mm)", "xcut_near_mm"),),
        "run_config_from_form": lambda values: types.SimpleNamespace(
            xcut_near_mm=values["run_xcut_near_mm"]
        ),
        "solve_argv": solve_argv,
        "solve_netlist_file": lambda argv: tmp_path / "netlist_never_written.json",
        "SolveJob": _RecordingJob,
        "threading": types.SimpleNamespace(Thread=_RecordingThread),
        "_solve_child_env": lambda: {"POC": "1"},
        "_run_job": lambda job, netlist_path: None,
        "_drop_netlist": lambda path: None,
        "_solve_refused_page": lambda nt, available: False,
        "_start_watch": lambda: started_watch.append(1),
    }
    _exec_def("_structure_key", namespace)
    _exec_def("_live_dump_path", namespace)
    press = _exec_def("_on_solve_start", namespace)
    return press, namespace, argv_calls, started_watch, threads


def test_the_press_hands_the_solver_the_arms_own_dump(tmp_path: Path) -> None:
    """The press writes live_B.npz, NOT the shared live_run.npz."""
    live_dump = tmp_path / "artifacts" / "live_run.npz"
    press, namespace, argv_calls, started_watch, threads = _press_namespace(
        tmp_path, live_dump, "B"
    )

    press()

    assert argv_calls, (
        "the press never reached solve_argv: nothing was launched, status "
        f"{namespace['state'].solve_status!r}"
    )
    structure, xcut_mm, live_out, _kwargs = argv_calls[0]
    assert structure == "B", f"the press launched arm {structure!r}, not B"
    assert live_out == live_dump.parent / "live_B.npz", (
        f"arm B's solve was told to write {live_out}, not its own "
        f"{live_dump.parent / 'live_B.npz'}"
    )
    assert live_out != live_dump, (
        f"the press still writes the shared {live_dump}: a second arm's solve "
        "overwrites the field data the first arm is still showing"
    )
    assert live_out == namespace["_live_dump_path"]("B"), (
        f"the press writes {live_out} while _live_dump_path says "
        f"{namespace['_live_dump_path']('B')}: two answers to one question"
    )
    assert threads == ["poc-solve"], (
        f"the press did not start exactly one solver thread: {threads!r}"
    )
    assert started_watch, (
        "the press did not start the watcher, so the finished dump would sit "
        "on disk unread"
    )
    state = namespace["state"]
    assert state.solve_status == (
        "solving B at x_cut = 20.4 mm -> live_B.npz"
    ), f"the press says {state.solve_status!r}, which does not name the file"
    assert namespace["solve"]["arm"] == "B", (
        "the press left the arm off the job: the landing reads it from there "
        f"({namespace['solve'].get('arm')!r}) instead of from the picker"
    )


def test_a_press_on_a_static_page_writes_no_dump_at_all(tmp_path: Path) -> None:
    """The refusal comes before any file: not even the per-arm one appears."""
    live_dump = tmp_path / "artifacts" / "live_run.npz"
    press, namespace, argv_calls, started_watch, threads = _press_namespace(
        tmp_path, live_dump, "B"
    )
    namespace["_solve_refused_page"] = lambda nt, available: True

    press()

    assert not argv_calls, f"the refused press still launched {argv_calls!r}"
    assert not threads and not started_watch, (
        "the refused press still started a thread or a watcher"
    )
    assert namespace["state"].solve_status.startswith("solve refused"), (
        f"the refusal was silent: {namespace['state'].solve_status!r}"
    )
    assert not live_dump.parent.exists(), (
        f"the refused press created {live_dump.parent}: nothing should have been "
        "written at all"
    )


# =============================================================================
# THE PICKER: A SAVED PAGE, OR AN HONEST NOTHING
# =============================================================================


def _picker_namespace(state: _Holder, live_pages: dict):
    adopted: list = []

    def _adopt_page(loaded, *, arm, status_text):
        adopted.append(
            {"loaded": loaded, "arm": arm, "status_text": status_text}
        )
        return loaded

    namespace: dict = {
        "sys": sys,
        "Path": Path,
        "state": state,
        "live_pages": live_pages,
        "_adopt_page": _adopt_page,
        "structure_arm_blurb": lambda arm: f"blurb for {arm}",
    }
    _exec_def("_structure_key", namespace)
    pick = _exec_def("_on_solve_structure", namespace)
    return pick, state, adopted


def test_picking_an_arm_with_a_saved_page_adopts_it_and_solves_nothing() -> None:
    """The page a solve already produced is the page the picker shows again."""
    saved = {"path": "/artifacts/live_B.npz", "structure_id": "B"}
    live_pages = {"B": saved}
    state = _Holder(
        solve_structure="B",
        loaded_dump="/artifacts/live_A.npz",
        structure_readout="structure: A (50 \u03a9)",
        solve_status="",
    )
    pick, state, adopted = _picker_namespace(state, live_pages)

    pick("B")

    assert len(adopted) == 1, (
        f"picking arm B adopted {len(adopted)} pages: the saved page must be "
        "adopted exactly once"
    )
    call = adopted[0]
    assert call["loaded"] is saved, (
        "the picker adopted something other than the page stored for arm B: "
        f"{call['loaded']!r}"
    )
    assert call["arm"] == "B", f"the page was adopted as arm {call['arm']!r}"
    assert call["status_text"] == (
        "showing structure B - the dump solved for it in this session "
        "(live_B.npz); no new solve was run"
    ), f"the caption says {call['status_text']!r}"
    assert state.solve_structure_blurb == "blurb for B", (
        f"the arm caption was not re-described: {state.solve_structure_blurb!r}"
    )


def test_picking_an_arm_never_solved_for_says_so_and_changes_nothing() -> None:
    """No saved page: no adoption, no blanking, and a sentence that says why."""
    state = _Holder(
        solve_structure="B",
        loaded_dump="/artifacts/live_A.npz",
        structure_readout="structure: A (50 \u03a9)",
        solve_status="",
    )
    pick, state, adopted = _picker_namespace(state, {"A": {"path": "/x.npz"}})

    pick("B")

    assert not adopted, (
        f"the picker adopted {adopted!r} for an arm no solve has run for"
    )
    assert state.solve_status == (
        "no solve has been run for structure B in this session, so there is "
        "nothing to switch to: the picture on screen is still structure: A "
        "(50 \u03a9) from live_A.npz"
    ), f"the picker says {state.solve_status!r}"


def test_picking_an_arm_never_solved_for_falls_back_to_the_page_on_screen() -> None:
    """With no readout and no dump line the sentence still has to be true."""
    state = _Holder(
        solve_structure="c", loaded_dump="", structure_readout="", solve_status=""
    )
    pick, state, adopted = _picker_namespace(state, {})

    pick("c")

    assert not adopted
    assert state.solve_status == (
        "no solve has been run for structure C in this session, so there is "
        "nothing to switch to: the picture on screen is still the page this "
        "session opened from the page"
    ), f"the fallback sentence is {state.solve_status!r}"


# =============================================================================
# ONE DOOR: THE PANEL CACHES ARE DROPPED IN EXACTLY ONE PLACE
# =============================================================================


def test_the_page_scoped_panel_caches_are_dropped_in_exactly_one_place() -> None:
    """Both callers adopt through ``_adopt_page``, so there is one cache drop.

    A second ``handles.pop("s_params", ...)`` anywhere else would be a second
    door: a solved page and a re-selected page could then disagree about which
    sweep and which record the tabs describe.
    """
    dropped = TEXT.count('handles.pop("s_params"')
    assert dropped == 1, (
        f"handles.pop(\"s_params\") appears {dropped} times in "
        "server/poc_app.py: the page-scoped panel caches must be dropped in "
        "ONE place, inside _adopt_page"
    )
    for cache in ("confidence", "far_field"):
        assert TEXT.count(f'handles.pop("{cache}"') == 1, (
            f"the {cache} cache is dropped "
            f"{TEXT.count(f'handles.pop(' + chr(34) + cache + chr(34))} times"
        )

    adopt = _node("_adopt_page")
    first_line = adopt.lineno
    last_line = adopt.end_lineno
    assert first_line < last_line and "handles.pop(" in ast.get_source_segment(
        TEXT, adopt
    ), (
        "the ONE cache drop is not inside _adopt_page "
        f"(lines {first_line}-{last_line}): it must be, or the two callers "
        "would say different things about the same dump"
    )
