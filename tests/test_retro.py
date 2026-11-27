"""Tests for ``solvefs.retro``: manifests reconstructed from historical logs.

Every test writes a *synthetic* log tree under ``tmp_path`` and points retro at
it -- explicitly through the ``repo_root`` argument and through
``$SOLVEFS_ROOT`` -- so nothing here reads or writes the real ``temp/`` log tree
or the real ``solves/`` directory.

The fixtures are shaped like the five log formats retro understands, but they
are not copies of any real log: what is asserted is the reconstruction contract,
not the contents of the history in this repository.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from solvefs import load_manifest, recorder as recorder_mod, retro


# --------------------------------------------------------------------------- #
# fixtures: a throwaway repository root and the log tree under it
# --------------------------------------------------------------------------- #


@pytest.fixture()
def root(tmp_path, monkeypatch):
    """A throwaway repository root, selected both ways retro can be pointed."""
    monkeypatch.setenv(recorder_mod.ENV_ROOT, str(tmp_path))
    return tmp_path


def _sheet(root: Path) -> Path:
    """The historical log tree; retro refuses to run without it."""
    path = root / "temp" / "sheet-large"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _artifact(root: Path, relative: str, size: int) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x" * size)
    return path


def _legacy_dir(root: Path) -> Path:
    return recorder_mod.solves_dir(root) / retro.LEGACY_DIRNAME


def _legacy(root: Path) -> dict[str, dict]:
    """Every reconstructed manifest as written, keyed by ``solve_id``."""
    return {
        path.stem: load_manifest(path) for path in sorted(_legacy_dir(root).glob("*.json"))
    }


LONGLINE = """\
nohup: ignoring input and appending output to 'nohup.out'
longline tag=sheet-load50-fine-3600 eps_r= 4.4 n_sub= 8
nx = 1200
ny = 64
sheet-load50-fine-3600: OK, npz temp/sheet-large/fine/dump_fine.npz (2048 bytes) 128.5 s
"""


# --------------------------------------------------------------------------- #
# (a) one banner, one outcome line -> one finished record
# --------------------------------------------------------------------------- #


def test_bannered_log_yields_one_finished_record_with_wall_s(root):
    sheet = _sheet(root)
    _artifact(root, "temp/sheet-large/fine/dump_fine.npz", 2048)
    _write(sheet / "fine" / "sheet.log", LONGLINE)

    records = retro.retro_all(root)
    assert len(records) == 1

    manifest = _legacy(root)["sheet-fdtd__sheet-load50-fine-3600"]
    assert manifest["status"] == "finished"
    assert manifest["wall_s"] == 128.5
    assert manifest["provenance"]["wall_s"] == "log"
    assert manifest["intent"]["family"] == "sheet-fdtd"
    assert manifest["reconstruction"]["records_in_log"] == 1
    # The banner's numeric lines are the config; the tag is the run name.
    assert manifest["config"]["eps_r"] == 4.4
    assert manifest["config"]["nx"] == 1200.0
    assert manifest["outputs"] == [
        {"path": "temp/sheet-large/fine/dump_fine.npz", "bytes": 2048, "sha256": None}
    ]


# --------------------------------------------------------------------------- #
# (b) the same banner twice in one file -> two records, not one
# --------------------------------------------------------------------------- #


def test_one_file_holding_two_banners_yields_two_records(root):
    sheet = _sheet(root)
    _artifact(root, "temp/sheet-large/a.npz", 16)
    _artifact(root, "temp/sheet-large/b.npz", 16)
    _write(
        sheet / "host_runs" / "box_ms.log",
        "boxstudy variant=ms96 eps_r = 1.0\n"
        "nz = 96\n"
        "ms96: OK, npz temp/sheet-large/a.npz (16 bytes) 3292.6 s\n"
        "boxstudy variant=ms144 eps_r = 1.0\n"
        "nz = 144\n"
        "ms144: OK, npz temp/sheet-large/b.npz (16 bytes) 6056.3 s\n",
    )

    records = retro.retro_all(root)
    assert len(records) == 2

    manifests = _legacy(root)
    assert set(manifests) == {"box3d__ms96", "box3d__ms144"}
    assert manifests["box3d__ms96"]["wall_s"] == 3292.6
    assert manifests["box3d__ms144"]["wall_s"] == 6056.3
    assert manifests["box3d__ms144"]["config"]["nz"] == 144.0
    # Two records out of one log: each says so, and neither is a duplicate.
    assert all(m["reconstruction"]["records_in_log"] == 2 for m in manifests.values())
    assert all(m["duplicates"] == [] for m in manifests.values())


# --------------------------------------------------------------------------- #
# (c) a banner whose run never printed an outcome line
# --------------------------------------------------------------------------- #


def test_bannered_segment_without_an_outcome_line_is_failed_with_no_wall_s(root):
    sheet = _sheet(root)
    _write(
        sheet / "host_runs" / "epsr1_long.log",
        "longline tag=epsr1_long eps_r= 1.0\n"
        "nx = 100\n"
        "Traceback (most recent call last):\n"
        '  File "sheet.py", line 10, in <module>\n'
        "MemoryError: unable to allocate 4.00 GiB\n",
    )

    records = retro.retro_all(root)
    assert len(records) == 1

    manifest = _legacy(root)["sheet-fdtd__epsr1_long"]
    assert manifest["status"] == "failed"
    assert manifest["wall_s"] is None
    assert manifest["provenance"]["wall_s"] == "absent"
    assert manifest["outputs"] == []
    assert any("outcome line" in note for note in manifest["notes"])


# --------------------------------------------------------------------------- #
# (d) a byte-identical copy is not a second solve (R7)
# --------------------------------------------------------------------------- #


def test_byte_identical_duplicate_collapses_and_names_its_twin(root):
    sheet = _sheet(root)
    log = (
        "# eigen2d_solve.py --ny 60 --a 4 --s 16  2024-05-01 10:00:00\n"
        "sweeping...\n"
        "[stage done in 396.5 s]\n"
    )
    original = _write(sheet / "host_runs" / "eigen2d_dense2_ny60_a4_s16.txt", log)
    twin = _write(sheet / "host_runs" / "eigen2d_dense2_ny60_a4_s16_copy.txt", log)

    records = retro.retro_all(root)
    assert len(records) == 1

    manifests = _legacy(root)
    assert list(manifests) == ["eigen2d__eigen2d_dense2_ny60_a4_s16.txt"]
    manifest = manifests["eigen2d__eigen2d_dense2_ny60_a4_s16.txt"]
    assert manifest["wall_s"] == 396.5
    assert len(manifest["duplicates"]) == 1
    assert manifest["duplicates"][0]["path"].endswith(twin.name)
    assert manifest["duplicates"][0]["note"] == "byte-identical copy; not a separate solve"
    assert manifest["reconstruction"]["log"] == original.relative_to(root).as_posix()


# --------------------------------------------------------------------------- #
# (e) an openEMS log nested inside an earlier output tree is a self-copy
# --------------------------------------------------------------------------- #


OPENEMS = """\
[openEMS] -- version 5fecbb5
Building the operator on 4 threads
RunFDTD: end-criteria of -40dB reached after 1200 timesteps
Time for 1200 iterations with 4800000 cells : 41.2 sec
"""


def test_nested_openems_self_copy_is_excluded(root):
    sheet = _sheet(root)
    legit = _write(sheet / "host_runs" / "openems_out9" / "sim_c9mm" / "run_stdout.log", OPENEMS)
    # The same log copied into a temp/ directory of its own output tree: a copy
    # of an earlier run, not a second run.
    copy = _write(
        sheet
        / "host_runs"
        / "openems_out9"
        / "temp"
        / "openems_out9"
        / "sim_c9mm"
        / "run_stdout.log",
        OPENEMS,
    )
    assert copy.is_file()

    records = retro.retro_all(root)
    assert len(records) == 1

    manifests = _legacy(root)
    assert list(manifests) == ["openems__openems_out9-sim_c9mm"]
    assert manifests["openems__openems_out9-sim_c9mm"]["reconstruction"]["log"] == (
        legit.relative_to(root).as_posix()
    )


# --------------------------------------------------------------------------- #
# (f) R8: a reconstruction never invents what the log did not carry
# --------------------------------------------------------------------------- #


def test_no_reconstruction_invents_code_state(root):
    sheet = _sheet(root)
    _write(sheet / "host_runs" / "sheet.log", LONGLINE)
    _write(
        sheet / "host_runs" / "eigen2d_dense2_ny60_a4_s16.txt",
        "# eigen2d_solve.py --ny 60 --a 4 --s 16  2024-05-01 10:00:00\n"
        "[stage done in 396.5 s]\n",
    )
    _write(sheet / "host_runs" / "openems_out9" / "sim_c9mm" / "run_stdout.log", OPENEMS)

    retro.retro_all(root)
    manifests = _legacy(root)
    # Three log shapes, so the guarantee is not an accident of one extractor.
    assert len(manifests) == 3

    for solve_id, manifest in manifests.items():
        assert manifest["trust"] == "reconstructed", solve_id
        # R8: no log carries a commit, a branch or a dirty set, so the fields are
        # null -- and the provenance tag says the value is absent rather than
        # being a guess dressed up as a value.
        assert manifest["code"]["git_head"] is None, solve_id
        assert manifest["code"]["git_branch"] is None, solve_id
        assert manifest["code"]["dirty"] is None, solve_id
        assert manifest["code"]["argv"] is None, solve_id
        assert manifest["provenance"]["code.git_head"] == "absent", solve_id
        assert manifest["provenance"]["code.git_branch"] == "absent", solve_id
        assert manifest["provenance"]["code.dirty"] == "absent", solve_id
        assert manifest["provenance"]["code.argv"] == "absent", solve_id
        assert manifest["provenance"]["host"] == "absent", solve_id
        # Every tag is from the closed vocabulary (§5); none is invented.
        assert set(manifest["provenance"].values()) <= set(retro.SOURCES), solve_id


# --------------------------------------------------------------------------- #
# (g) an absolute host path in an outcome line is normalised, not rewritten
# --------------------------------------------------------------------------- #


def test_absolute_host_artifact_path_is_normalised_and_kept_verbatim(root):
    sheet = _sheet(root)
    written = "/home/jojo/PycharmProjects/EE/temp/sheet-large/host_runs/dump_box_base.npz"
    _artifact(root, "temp/sheet-large/host_runs/dump_box_base.npz", 4096)
    _write(
        sheet / "host_runs" / "box_base.log",
        "boxstudy variant=base eps_r = 1.0\n"
        f"base: OK, npz {written} (4096 bytes) 1488.1 s\n",
    )

    retro.retro_all(root)
    manifest = _legacy(root)["box3d__base"]

    output = manifest["outputs"][0]
    assert output["path"] == "temp/sheet-large/host_runs/dump_box_base.npz"
    assert output["path_as_written"] == written
    assert output["bytes"] == 4096
    # The remap is on the record too, so the rewrite is visible rather than silent.
    assert manifest["reconstruction"]["artifact_path_remap"] == {
        "path_as_written": written,
        "path": "temp/sheet-large/host_runs/dump_box_base.npz",
    }


# --------------------------------------------------------------------------- #
# (h) retro is idempotent: the same tree produces the same bytes
# --------------------------------------------------------------------------- #


def test_retro_all_twice_produces_byte_identical_files(root):
    sheet = _sheet(root)
    _artifact(root, "temp/sheet-large/fine/dump_fine.npz", 2048)
    _write(sheet / "fine" / "sheet.log", LONGLINE)
    _write(
        sheet / "host_runs" / "eigen2d_dense2_ny60_a4_s16.txt",
        "# eigen2d_solve.py --ny 60 --a 4 --s 16  2024-05-01 10:00:00\n"
        "[stage done in 396.5 s]\n",
    )
    _write(sheet / "host_runs" / "openems_out9" / "sim_c9mm" / "run_stdout.log", OPENEMS)

    retro.retro_all(root)
    first = {path.name: path.read_bytes() for path in sorted(_legacy_dir(root).iterdir())}
    assert len(first) == 4  # three manifests plus INDEX.md

    retro.retro_all(root)
    second = {path.name: path.read_bytes() for path in sorted(_legacy_dir(root).iterdir())}
    assert second == first


# --------------------------------------------------------------------------- #
# (i) two captures of one execution are one solve, not two (R7, EIGEN_HEADER)
# --------------------------------------------------------------------------- #

EIGEN_HEADER = "# eigen2d_solve.py --ny 60 --a 16 --s 16  2024-05-01 10:00:00\n"


def test_two_captures_of_one_execution_collapse_to_one_record(root):
    sheet = _sheet(root)
    # Same run, same params, same wall time -- different bytes in the file (one
    # capture is a driver's tee of the stream, the other its own log line).
    own = _write(
        sheet / "host_runs" / "eigen2d_dense2_ny60_a4_s16.txt",
        EIGEN_HEADER + "sweeping...\n[stage done in 396.5 s]\n",
    )
    tee = _write(
        sheet / "host_runs" / "d2_ny60_a4_s16_tee.txt",
        EIGEN_HEADER + "tee: streaming stage output\nsweeping...\n[stage done in 396.5 s]\n",
    )
    assert own.read_bytes() != tee.read_bytes()

    records = retro.retro_all(root)
    assert len(records) == 1

    manifests = _legacy(root)
    assert len(manifests) == 1
    manifest = next(iter(manifests.values()))
    assert manifest["wall_s"] == 396.5
    # One execution, two logs: the survivor names the other under duplicates.
    assert len(manifest["duplicates"]) == 1
    twin = manifest["duplicates"][0]
    assert twin["note"] == retro.CAPTURE_NOTE
    assert {Path(manifest["reconstruction"]["log"]).name, Path(twin["path"]).name} == {
        own.name,
        tee.name,
    }
    assert any("captures of this run" in note for note in manifest["notes"])


def test_same_params_with_different_wall_s_do_not_collapse(root):
    sheet = _sheet(root)
    _write(
        sheet / "host_runs" / "eigen2d_dense2_ny60_a4_s16.txt",
        EIGEN_HEADER + "sweeping...\n[stage done in 396.5 s]\n",
    )
    _write(
        sheet / "host_runs" / "d2_ny60_a4_s16_tee.txt",
        EIGEN_HEADER + "sweeping...\n[stage done in 398.0 s]\n",
    )

    records = retro.retro_all(root)
    assert len(records) == 2

    manifests = _legacy(root)
    assert set(manifests) == {
        "eigen2d__eigen2d_dense2_ny60_a4_s16.txt",
        "eigen2d__d2_ny60_a4_s16_tee.txt",
    }
    assert {m["wall_s"] for m in manifests.values()} == {396.5, 398.0}
    assert all(m["duplicates"] == [] for m in manifests.values())


# --------------------------------------------------------------------------- #
# (j) a banner that disagrees with the artefact is named from the artefact
# --------------------------------------------------------------------------- #


def test_banner_disagreeing_with_the_artefact_is_named_from_the_artefact(root):
    sheet = _sheet(root)
    _artifact(root, "temp/sheet-large/host_runs/dump_box_ms60.npz", 2048)
    banner = "boxstudy   variant=base   eps_r = 4.4 (source: cli)"
    _write(
        sheet / "host_runs" / "box_ms.log",
        banner + "\n"
        "nz = 60\n"
        "box_base: OK, npz temp/sheet-large/host_runs/dump_box_ms60.npz (2048 bytes) 2417.9 s\n",
    )

    retro.retro_all(root)
    manifests = _legacy(root)
    # The banner says "base", the artefact it wrote says "ms60": the artefact wins.
    assert list(manifests) == ["box3d__box_ms60"]
    manifest = manifests["box3d__box_ms60"]
    # The banner is kept verbatim, not quietly discarded...
    assert manifest["reconstruction"]["banner"] == banner
    # ...and the disagreement is recorded rather than being a silent rename.
    assert any("the banner names this run 'base'" in note for note in manifest["notes"])
    assert any("dump_box_ms60.npz" in note for note in manifest["notes"])


# --------------------------------------------------------------------------- #
# (k) retro owns solves/legacy: a manifest it no longer produces is pruned
# --------------------------------------------------------------------------- #


def test_stale_manifest_in_the_legacy_dir_is_removed_by_a_re_run(root):
    sheet = _sheet(root)
    _artifact(root, "temp/sheet-large/fine/dump_fine.npz", 2048)
    _write(sheet / "fine" / "sheet.log", LONGLINE)
    retro.retro_all(root)

    legacy = _legacy_dir(root)
    stale = legacy / "box3d__base-2.json"
    stale.write_text('{"solve_id": "box3d__base-2"}', encoding="utf-8")
    # The guard is not recursive: a *.json below the legacy dir is not retro's to
    # delete, and so is nothing outside it.
    nested = legacy / "nested" / "keep.json"
    _write(nested, "{}")

    retro.retro_all(root)
    assert not stale.exists()
    assert nested.is_file()
    assert set(_legacy(root)) == {"sheet-fdtd__sheet-load50-fine-3600"}
    assert (legacy / retro.INDEX_NAME).is_file()
