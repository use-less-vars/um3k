"""Retro mode: reconstruct manifests from historical logs (spec §5).

Nothing here records a solve. Each manifest produced by this module is a
*reconstruction*: it is built by parsing a log that already existed, so every
field carries a ``provenance`` tag naming where its value came from
(``log`` / ``mtime`` / ``filename`` / ``absent``) and the manifest as a whole is
marked ``trust: "reconstructed"``. Reconstructed trust is never promoted to
``recorded``.

Outputs are written to ``solves/legacy/<family>__<run>.json`` -- never to
``solves/<solve_id>/``, which the recorder alone owns -- plus an
``INDEX.md`` describing what was reconstructed and, just as importantly, what
could not be (spec §5 R8, §7).
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from .recorder import _write_json, repo_root as _repo_root, solves_dir
from .schema import CODE_FIELDS, FAMILIES, HOST_FIELDS, SCHEMA

LEGACY_DIRNAME = "legacy"
INDEX_NAME = "INDEX.md"

#: The two ways one execution can leave more than one log. Kept apart because the
#: claim differs: a copy is the *same bytes*, a second capture is the same *run*
#: written to a different file (a streamed stage log, a redundant stdout tee).
COPY_NOTE = "byte-identical copy; not a separate solve"
CAPTURE_NOTE = "same execution, separate capture (bytes differ)"

#: Provenance vocabulary (spec §5). ``absent`` is a value, not a comment.
SOURCES = ("log", "mtime", "filename", "absent")

#: Human labels for the five log shapes this module understands.
EXTRACTORS = ("longline", "box", "sheet-result", "eigen2d", "openems")

_LONG_BANNER = re.compile(r"^longline\s+tag=(?P<tag>\S+)\s+eps_r=\s*(?P<eps>\S+)")
_BOX_BANNER = re.compile(r"^boxstudy\s+variant=(?P<variant>\S+)\s+eps_r\s*=\s*(?P<eps>\S+)")
_OUTCOME = re.compile(
    r"^(?P<tag>[A-Za-z0-9_.\-]+): (?P<state>OK|FAIL\w*), npz (?P<npz>\S+) "
    r"\((?P<bytes>\d+) bytes\) (?P<wall>[\d.]+) s"
)
_RESULT = re.compile(r"^(?:\[(?P<prefix>[^\]]+)\]\s*)?RESULT (?P<payload>\{.*\})\s*$")
_EIGEN_START = re.compile(
    r"^# (?P<entry>\S+\.py)\s+(?P<params>.*?)\s+(?P<stamp>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\s*$"
)
_EIGEN_DONE = re.compile(r"\[(?P<label>[^\]]+) done in (?P<wall>[\d.]+) s\]")
_OEMS_VERSION = re.compile(r"-- version (?P<sha>[0-9a-f]{7,40})")
_OEMS_THREADS = re.compile(r"Building the operator on (?P<n>\d+) threads")
_OEMS_END = re.compile(
    r"RunFDTD: end-criteria of (?P<crit>[-\d.]+)dB reached after (?P<steps>\d+) timesteps"
)
_OEMS_TIME = re.compile(r"Time for (?P<steps>\d+) iterations with (?P<cells>[\d.]+) cells : (?P<wall>[\d.]+) sec")

_NUMBER_LINE = re.compile(r"^(?P<key>[a-z_][a-z0-9_]*)\s*=\s*(?P<value>[-\d.]+)")

#: Some legacy logs spell an artefact path absolutely, e.g.
#: ``/home/jojo/PycharmProjects/EE/temp/sheet-large/host_runs/dump_box_base.npz``.
#: The sandbox has no ``/home/jojo``; the same file is ``<root>/temp/...``. The
#: host prefix is therefore stripped at the last occurrence of the repo directory
#: name and the remainder resolved against the repo root (or the log's own
#: directory when the bare basename is not found there).
_REPO_MARKER = "/EE/"


class RetroError(Exception):
    """Raised when the log tree cannot be read at all."""


# --------------------------------------------------------------------------
# small helpers
# --------------------------------------------------------------------------


def _rel(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def _normalise_artifact(written: str, log: Path, root: Path) -> str:
    """Repo-relative form of an artefact path exactly as a log wrote it.

    Never invents a path: an absolute host path is cut back to the repo-relative
    path that follows the repo directory name, and the result is only re-anchored
    on the log's own directory when that path exists there and not at the root.
    """
    text = written.strip().replace("\\", "/")
    if text.startswith("/"):
        index = text.rfind(_REPO_MARKER)
        text = text[index + len(_REPO_MARKER):] if index >= 0 else text.lstrip("/")
    while text.startswith("./"):
        text = text[2:]
    if (root / text).is_file():
        return text
    beside_log = log.parent / Path(text).name
    if beside_log.is_file():
        return _rel(beside_log, root)
    return text


def _md5(path: Path) -> str:
    digest = hashlib.md5()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _mtime_utc(path: Path) -> str:
    stamp = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
    return stamp.strftime("%Y-%m-%dT%H:%M:%SZ")


def _slug(text: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", text.strip()).strip("-")
    return cleaned or "record"


def _run_from_artifact(labels: tuple[str, ...], written: str) -> str:
    """The run label an artefact path implies, when it contradicts the banner.

    ``box_ms.log`` opens with ``boxstudy variant=base`` but the run it finished
    wrote ``dump_box_ms60.npz``: the banner was copied from an earlier variant and
    is wrong about which run this is, so the artefact -- the thing that actually
    exists -- names the record. The banner is then kept verbatim in
    ``reconstruction.banner`` rather than being quietly discarded.

    The rename only happens when one of the labels a log prints (the banner's tag
    and the outcome line's own label) is compound and shares its first segment
    with the artefact (``box_*``) while disagreeing with it: a label that is a
    single word (``ms96``) or an artefact named nothing like it (``a.npz``) is
    never renamed, because nothing there establishes which name the run has, and
    a label that already matches the artefact is left exactly as printed.
    """
    stem = Path(written.replace("\\", "/")).name
    if stem.startswith("dump_"):
        stem = stem[len("dump_"):]
    stem = stem.rsplit(".", 1)[0]
    stem_parts = stem.split("_")
    if len(stem_parts) < 2:
        return labels[0]
    candidate = _slug("_".join(stem_parts))
    for label in labels:
        parts = label.split("_")
        if len(parts) >= 2 and parts[0] == stem_parts[0] and candidate != label:
            return candidate
    return labels[0]


def _read_lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8", errors="replace").splitlines()


def _number_lines(lines: Iterable[str]) -> dict[str, float]:
    """Pull the ``key = value`` banner lines into a flat numeric config dict."""
    config: dict[str, float] = {}
    for line in lines:
        match = _NUMBER_LINE.match(line.strip())
        if match:
            config.setdefault(match["key"], float(match["value"]))
    return config


def _raw_record(
    *,
    extractor: str,
    family: str,
    run: str,
    log: Path,
    line: int,
    status: str,
    question: str,
    notes: list[str],
    wall_s: float | None = None,
    created_utc: str | None = None,
    created_source: str = "absent",
    config: dict[str, Any] | None = None,
    outputs: list[dict[str, Any]] | None = None,
    verdict_note: str = "",
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "extractor": extractor,
        "family": family,
        "run": run,
        "log": log,
        "line": line,
        "status": status,
        "question": question,
        "notes": list(notes),
        "wall_s": wall_s,
        "created_utc": created_utc,
        "created_source": created_source,
        "config": dict(config or {}),
        "outputs": list(outputs or []),
        "verdict_note": verdict_note,
        "extra": dict(extra or {}),
    }


# --------------------------------------------------------------------------
# extractor: longline / box (the same banner+outcome shape)
# --------------------------------------------------------------------------


def _segment_banners(lines: list[str], banner: re.Pattern[str]) -> list[tuple[int, re.Match[str]]]:
    return [(i, m) for i, line in enumerate(lines) if (m := banner.match(line.strip()))]


def _parse_banner_log(
    path: Path, family: str, extractor: str, root: Path
) -> list[dict[str, Any]]:
    lines = _read_lines(path)
    banner = _LONG_BANNER if extractor == "longline" else _BOX_BANNER
    starts = _segment_banners(lines, banner)
    if not starts:
        return []

    failed = any("Traceback (most recent call last)" in line for line in lines)
    records: list[dict[str, Any]] = []
    for index, (start, match) in enumerate(starts):
        stop = starts[index + 1][0] if index + 1 < len(starts) else len(lines)
        block = lines[start:stop]
        eps = match.group("eps").rstrip(",")
        config = _number_lines(block)
        config["eps_r"] = float(eps) if re.match(r"^-?[\d.]+$", eps) else eps

        outcome = None
        for offset, line in enumerate(block):
            found = _OUTCOME.match(line.strip())
            if found:
                outcome = (start + offset, found)
                break

        label = _slug(match["tag"] if "tag" in match.re.groupindex else match["variant"])
        banner_line = lines[start].strip()
        notes: list[str] = []
        if outcome is None:
            notes.append(
                "the process died before printing its outcome line; wall_s is absent (R8)"
            )
            records.append(
                _raw_record(
                    extractor=extractor,
                    family=family,
                    run=label,
                    log=path,
                    line=start + 1,
                    status="failed" if failed else "abandoned",
                    question=(
                        f"what does the {family} host run {label} produce"
                        if extractor == "longline"
                        else f"what does the box study variant {label} produce"
                    ),
                    notes=notes,
                    config=config,
                    verdict_note=f"no outcome line: {'traceback' if failed else 'log ends'}"
                    f" (recorded run, not a solve)",
                )
            )
            continue

        lineno, hit = outcome
        tag = _slug(hit["tag"])
        state = hit["state"]
        if state != "OK":
            notes.append(f"outcome line reported state {state!r}")

        written = hit["npz"]
        normalised = _normalise_artifact(written, path, root)
        run = _run_from_artifact((label, tag), written)
        if run != label:
            artifact_name = Path(written.replace("\\", "/")).name
            notes.append(
                f"the banner names this run {label!r}, but the outcome line wrote "
                f"{artifact_name!r}: the record is labelled after the artefact the run "
                f"actually produced, and the banner line is kept verbatim under "
                f"reconstruction.banner"
            )
        output: dict[str, Any] = {
            "path": normalised,
            "bytes": int(hit["bytes"]),
            "sha256": None,
        }
        if normalised != written:
            output["path_as_written"] = written
        record_extra: dict[str, Any] = {"outcome_label": tag}
        if run != label:
            record_extra["banner"] = banner_line
        if normalised != written:
            record_extra["artifact_path_remap"] = {
                "path_as_written": written,
                "path": normalised,
            }
        if not (root / normalised).is_file():
            output["existence"] = "not_present"
            notes.append(
                f"the artefact {normalised} is not present in this tree: the log's "
                f"bytes value is kept, sha256 stays absent and verify reports "
                f"ARTIFACT_ABSENT rather than an error (R8)"
            )
        records.append(
            _raw_record(
                extractor=extractor,
                family=family,
                run=run,
                log=path,
                line=lineno + 1,
                status="finished" if state == "OK" else "failed",
                question=(
                    f"what does the {family} host run {label} produce"
                    if extractor == "longline"
                    else f"what does the box study variant {label} produce"
                ),
                notes=notes,
                wall_s=float(hit["wall"]),
                config=config,
                outputs=[output],
                verdict_note=f"{tag}: {state}",
                extra=record_extra,
            )
        )
    return records


# --------------------------------------------------------------------------
# extractor: sheet RESULT era
# --------------------------------------------------------------------------


def _parse_sheet(path: Path) -> list[dict[str, Any]]:
    lines = _read_lines(path)
    records: list[dict[str, Any]] = []
    for lineno, line in enumerate(lines, start=1):
        hit = _RESULT.match(line.strip())
        if not hit:
            continue
        try:
            payload = json.loads(hit["payload"])
        except json.JSONDecodeError:
            continue
        if not isinstance(payload, dict):
            continue
        tag = payload.get("tag") or hit["prefix"]
        error = payload.get("error")
        config = {
            key: payload[key]
            for key in (
                "mesh",
                "nx",
                "ny",
                "nz",
                "n_sub",
                "n_air",
                "n_top",
                "n_strip",
                "n_pml",
                "n_ref",
                "n_stations",
                "nsteps",
                "n_warm",
                "n_acc",
                "cell_m",
                "f_hz",
                "cells",
                "eps_eff",
                "beta_rad_per_m",
                "s21_db",
                "z0_abs",
                "fit_residual",
                "passivity_status",
            )
            if key in payload
        }
        notes = ["no npz path is printed in the RESULT record, so outputs[] is empty (R8)"]
        if not tag:
            notes.insert(
                0,
                "the RESULT payload carries no tag and the line carries no [tag] "
                "prefix, so the run is identified by the log file it printed to",
            )
        if payload.get("warnings"):
            notes.append(f"log warnings: {len(payload['warnings'])}")
        records.append(
            _raw_record(
                extractor="sheet-result",
                family="sheet-fdtd",
                run=_slug(str(tag) if tag else path.stem),
                log=path,
                line=lineno,
                status="failed" if error else "finished",
                question=f"what does {path.name} record ({tag})",
                notes=notes,
                wall_s=payload.get("wall_s") if isinstance(payload.get("wall_s"), (int, float)) else None,
                config=config,
                verdict_note=(
                    f"error: {error}" if error else f"s21_db={payload.get('s21_db')}"
                ),
            )
        )
    return records


# --------------------------------------------------------------------------
# extractor: eigen2d
# --------------------------------------------------------------------------


def _parse_eigen2d(path: Path) -> list[dict[str, Any]]:
    """One record per ``# <entry>.py ... <timestamp>`` header in the log.

    A ladder driver log carries its own preamble and then the header of the
    single stage it streamed, so a log is segmented on the header line rather
    than assumed to hold exactly one run.
    """
    lines = _read_lines(path)
    starts = [(i, m) for i, line in enumerate(lines) if (m := _EIGEN_START.match(line.strip()))]
    if not starts:
        return []

    records: list[dict[str, Any]] = []
    for index, (start, header) in enumerate(starts):
        stop = starts[index + 1][0] if index + 1 < len(starts) else len(lines)
        block = lines[start:stop]
        entry = header["entry"]
        params = header["params"].strip()
        created = header["stamp"].replace(" ", "T") + "Z"
        wall = None
        label = None
        outcome_line = None
        for offset, line in enumerate(block):
            hit = _EIGEN_DONE.search(line)
            if hit:
                wall = float(hit["wall"])
                label = hit["label"]
                outcome_line = start + offset + 1
        failed = any("Traceback (most recent call last)" in line for line in block)
        negative = any(
            line.strip().startswith(("NEGATIVE RESULT", "RESULT: 0 of")) for line in block
        )
        notes = []
        if negative:
            notes.append("the run printed a negative screen result; the run itself completed")
        if wall is None and not failed:
            notes.append(
                "the log ends without a 'done in' line: wall_s absent, the run was "
                "not observed to finish (R8)"
            )
        elif wall is None:
            notes.append("the process died in a traceback before printing a wall time (R8)")
        records.append(
            _raw_record(
                extractor="eigen2d",
                family="eigen2d",
                run=_slug(path.name),
                log=path,
                line=start + 1,
                status=(
                    "failed"
                    if failed
                    else ("finished" if outcome_line is not None else "abandoned")
                ),
                question=f"does {entry} find a branch mode ({params})",
                notes=notes,
                wall_s=wall,
                created_utc=created,
                created_source="log",
                config={"entrypoint": entry, "params": params},
                verdict_note=label or ("traceback" if failed else "no result line"),
                extra={"outcome_line": outcome_line},
            )
        )
    return records


# --------------------------------------------------------------------------
# extractor: openEMS
# --------------------------------------------------------------------------


def _parse_openems(path: Path) -> list[dict[str, Any]]:
    lines = _read_lines(path)
    if not lines:
        return []
    versions = [m.group("sha") for line in lines if (m := _OEMS_VERSION.search(line))]
    threads = None
    end = None
    timing = None
    version_line = None
    end_line = None
    timing_line = None
    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        hit = _OEMS_VERSION.search(stripped)
        if hit and version_line is None:
            version_line = lineno
        hit = _OEMS_THREADS.search(stripped)
        if hit:
            threads = int(hit["n"])
        hit = _OEMS_END.search(stripped)
        if hit:
            end = hit
            end_line = lineno
        hit = _OEMS_TIME.search(stripped)
        if hit:
            timing = hit
            timing_line = lineno
    setup_only = any("setup_only" in line for line in lines)
    case = path.parent.name
    out = path.parent.parent.name
    notes = [
        "openEMS prints no dump path, so outputs[] is empty and no directory was "
        "listed to invent one (R8)",
        "wall time and host environment are not printed by the engine; "
        "host and wall_s stay absent (R8)",
    ]
    if setup_only:
        notes.append("setup-only port probe: Run() was never asked to step in time")
    records = [
        _raw_record(
            extractor="openems",
            family="openems",
            run=_slug(f"{out}-{case}"),
            log=path,
            line=version_line or 1,
            status="finished" if (end or setup_only) else "failed",
            question=f"what does the openEMS case {case} in {out} compute",
            notes=notes,
            config={"case": case, "output_dir": out, "operator_threads": threads},
            verdict_note=(
                f"end-criteria {end['crit']}dB at {end['steps']} timesteps"
                if end
                else ("setup-only probe" if setup_only else "no end-criteria line")
            ),
            extra={
                "engine_versions": versions,
                "operator_threads": threads,
                "cells": float(timing["cells"]) if timing else None,
                "step_seconds": float(timing["wall"]) if timing else None,
                "outcome_line": end_line,
                "timing_line": timing_line,
            },
        )
    ]
    return records


# --------------------------------------------------------------------------
# discovery
# --------------------------------------------------------------------------


def _under_openems_copy(path: Path, root: Path) -> bool:
    """True for openEMS logs that are nested copies of an earlier output tree."""
    parts = path.relative_to(root).parts
    for index, part in enumerate(parts):
        if re.match(r"^openems_out\d*$", part) and "temp" in parts[index + 1 : -1]:
            return True
    return False


def _first_lines(path: Path, count: int = 8) -> list[str]:
    try:
        with path.open("r", encoding="utf-8", errors="replace") as handle:
            return [next(handle, "") for _ in range(count)]
    except OSError:
        return []


def _collect(root: Path) -> list[dict[str, Any]]:
    """Walk the historical log tree and return every reconstructed record."""
    sheet_root = root / "temp" / "sheet-large"
    if not sheet_root.is_dir():
        raise RetroError(f"no historical log tree at {sheet_root}")

    records: list[dict[str, Any]] = []
    seen: set[Path] = set()

    # eigen2d: one log per run, in host_runs/. The ".truncated" files are copies
    # of a log that was cut short, not runs.
    for host_dir in sorted(sheet_root.glob("**/host_runs")):
        for path in sorted(host_dir.iterdir()):
            if not path.is_file() or path.suffix == ".truncated":
                continue
            if path.name.endswith(".truncated"):
                continue
            if not re.match(r"^(eigen2d_dense2_|ladder_|d2_|d2m2_)", path.name):
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            # A ladder driver log prints a preamble before the header of the
            # stage it streamed, so the header is looked for in the whole file.
            if not any(_EIGEN_START.match(line.strip()) for line in text.splitlines()):
                continue
            seen.add(path.resolve())
            records.extend(_parse_eigen2d(path))

    # longline / box / sheet RESULT: one pass over every log, banner families
    # first. A banner can sit below a nohup/matplotlib preamble, so the whole
    # file is searched; that also keeps a banner log from being read as a
    # sheet-RESULT log when its round-trip repr happens to quote one.
    for path in sorted(sheet_root.glob("**/*.log")):
        resolved = path.resolve()
        if resolved in seen or not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        stripped = [line.strip() for line in text.splitlines()]
        if any(_LONG_BANNER.match(line) for line in stripped):
            seen.add(resolved)
            records.extend(_parse_banner_log(path, "sheet-fdtd", "longline", root))
        elif any(_BOX_BANNER.match(line) for line in stripped):
            seen.add(resolved)
            records.extend(_parse_banner_log(path, "box3d", "box", root))
        elif "RESULT {" in text:
            found = _parse_sheet(path)
            if found:
                seen.add(resolved)
                records.extend(found)

    # openEMS: the engine logs of every case, plus the port probes.
    for path in sorted(sheet_root.glob("**/openems_out*/sim_*/run_stdout.log")):
        if _under_openems_copy(path, root):
            continue
        seen.add(path.resolve())
        records.extend(_parse_openems(path))
    for path in sorted(sheet_root.glob("**/openems_port_probe_out/*/engine_stdout.log")):
        if _under_openems_copy(path, root):
            continue
        seen.add(path.resolve())
        records.extend(_parse_openems(path))

    return records


# --------------------------------------------------------------------------
# manifest construction
# --------------------------------------------------------------------------


def _manifest(record: dict[str, Any], root: Path, solve_id: str, records_in_log: int) -> dict[str, Any]:
    log: Path = record["log"]
    rel = _rel(log, root)
    extra = record["extra"]
    outputs: list[dict[str, Any]] = []
    for entry in record["outputs"]:
        output = {
            "path": entry["path"],
            "bytes": entry.get("bytes"),
            "sha256": entry.get("sha256"),
        }
        # An artefact path remapped out of a legacy absolute host path carries the
        # string the log actually wrote, so the remap can never be mistaken for
        # the raw log; an artefact that is gone carries that fact, not an error.
        for optional in ("path_as_written", "existence"):
            if entry.get(optional) is not None:
                output[optional] = entry[optional]
        outputs.append(output)
    absent_artifact = any(
        output.get("existence") == "not_present" for output in outputs
    )
    created_source = record["created_source"]
    wall_s = record["wall_s"]
    config = record["config"]

    host = {name: None for name in HOST_FIELDS}
    reconstruction = {
        "log": rel,
        "line": record["line"],
        "record_index": 0,
        "records_in_log": records_in_log,
        "extractor": record["extractor"],
        "note": (
            "parsed from an existing log; nothing here was recorded by the recorder"
        ),
    }
    if extra.get("engine_versions"):
        host["python"] = None
        reconstruction["engine_versions"] = extra["engine_versions"]
        reconstruction["engine_versions_note"] = (
            "openEMS/CSXCAD build ids as printed by the engine, not interpreter versions"
        )
    if extra.get("artifact_path_remap") is not None:
        reconstruction["artifact_path_remap"] = extra["artifact_path_remap"]
    if extra.get("outcome_line") is not None:
        reconstruction["outcome_line"] = extra["outcome_line"]
    if extra.get("banner") is not None:
        reconstruction["banner"] = extra["banner"]
    if extra.get("timing_line") is not None:
        reconstruction["timing_line"] = extra["timing_line"]
    if extra.get("operator_threads") is not None:
        reconstruction["operator_threads"] = extra["operator_threads"]
    if extra.get("cells") is not None:
        reconstruction["cells"] = extra["cells"]
    if extra.get("step_seconds") is not None:
        reconstruction["step_seconds"] = extra["step_seconds"]
        reconstruction["step_seconds_note"] = (
            "engine-reported FDTD stepping time, not the process wall time"
        )

    manifest = {
        "schema": SCHEMA,
        "solve_id": solve_id,
        "trust": "reconstructed",
        "status": record["status"],
        "created_utc": record["created_utc"],
        "finished_utc": _mtime_utc(log),
        "wall_s": wall_s,
        "host": host,
        "intent": {
            "question": record["question"],
            "family": record["family"],
            "pre_declared_gate": None,
            "on_pass": None,
            "on_fail": None,
        },
        "code": {
            "git_head": None,
            "git_branch": None,
            "dirty": None,
            "dirty_fingerprint": None,
            "dirty_files": None,
            "entrypoint": config.get("entrypoint"),
            "argv": None,
            "imported_module_sha256": None,
        },
        "config": config,
        "outputs": outputs,
        "verdict": {
            "passed": None,
            "measured": None,
            "note": record["verdict_note"],
        },
        "supersedes": None,
        "superseded_by": None,
        "duplicates": [],
        "notes": record["notes"],
        "reconstruction": reconstruction,
        "provenance": {
            "solve_id": "filename",
            "status": "log",
            "created_utc": created_source,
            "finished_utc": "mtime",
            "wall_s": "log" if wall_s is not None else "absent",
            "host": "absent",
            "intent.question": "log",
            "intent.pre_declared_gate": "absent",
            "intent.on_pass": "absent",
            "intent.on_fail": "absent",
            "code.git_head": "absent",
            "code.git_branch": "absent",
            "code.dirty": "absent",
            "code.argv": "absent",
            "code.imported_module_sha256": "absent",
            "config": "log" if config else "absent",
            "outputs": "absent" if (not outputs or absent_artifact) else "log",
            "verdict": "log",
        },
    }
    for name in CODE_FIELDS:
        manifest["provenance"].setdefault(f"code.{name}", "absent")
    return manifest


def _unique(solve_id: str, taken: set[str]) -> str:
    candidate = solve_id
    index = 2
    while candidate in taken:
        candidate = f"{solve_id}-{index}"
        index += 1
    taken.add(candidate)
    return candidate


def _dedupe(records: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, list[dict[str, str]]]]:
    """Collapse byte-identical logs: a copy of a log is not a second solve (R7).

    Only whole files are compared. Several records can come out of one log --
    ``box_ms.log`` holds three bannered runs, ``run2.log`` four RESULT lines --
    and those are different runs, never copies of one another.
    """
    by_hash: dict[str, list[dict[str, Any]]] = {}
    order: list[str] = []
    for record in records:
        log: Path = record["log"]
        digest = _md5(log)
        record["md5"] = digest
        if digest not in by_hash:
            by_hash[digest] = []
            order.append(digest)
        by_hash[digest].append(record)

    kept: list[dict[str, Any]] = []
    collapsed: dict[str, list[dict[str, str]]] = {}
    for digest in order:
        group = sorted(by_hash[digest], key=lambda r: (str(r["log"]), r["line"]))
        canonical = str(group[0]["log"])
        kept.extend(entry for entry in group if str(entry["log"]) == canonical)
        copies = [entry for entry in group if str(entry["log"]) != canonical]
        if copies:
            collapsed[digest] = [
                {"path": str(entry["log"]), "md5": digest} for entry in copies
            ]
    return kept, collapsed


def _capture_key(record: dict[str, Any]) -> tuple[str, str, str]:
    """What two captures of one execution must agree on."""
    return (
        record["family"],
        record["status"],
        json.dumps(record["config"], sort_keys=True, default=str),
    )


def _capture_order(record: dict[str, Any]) -> tuple[int, str, int]:
    """Canonical capture first: the log named after the entrypoint, then path."""
    entry = str(record["config"].get("entrypoint") or "")
    stem = entry[: -len(".py")] if entry.endswith(".py") else entry
    preferred = 0 if stem and record["log"].stem.startswith(stem) else 1
    return (preferred, str(record["log"]), record["line"])


def _merge_captures(group: list[dict[str, Any]], collapsed: dict[str, list[dict[str, str]]]) -> None:
    ordered = sorted(group, key=_capture_order)
    survivor, others = ordered[0], ordered[1:]
    entries: list[dict[str, str]] = []
    for record in others:
        entries.append({"path": str(record["log"]), "md5": record["md5"], "note": CAPTURE_NOTE})
        entries.extend(
            {**entry, "note": COPY_NOTE} for entry in collapsed.get(record["md5"], [])
        )
    survivor["captures"] = entries
    survivor["notes"].append(
        f"{len(group)} captures of this run exist; this log is the canonical capture and "
        f"the other {len(group) - 1} are listed under duplicates"
    )


def _collapse_captures(
    records: list[dict[str, Any]], collapsed: dict[str, list[dict[str, str]]]
) -> list[dict[str, Any]]:
    """Collapse separate captures of one execution (R7).

    A run streamed into a driver log *and* kept in its own file leaves two logs
    that are not byte-identical, so ``_dedupe`` cannot see them -- yet they are
    one execution. Two records are merged only when the family, the status and
    the config are identical, the wall times agree to within 0.1 s (a real re-run
    never reproduces a wall time that closely, and a record whose wall time is
    absent is never merged at all) and they come from different logs.
    """
    buckets: dict[tuple[str, str, str], list[int]] = {}
    for index, record in enumerate(records):
        if record["wall_s"] is None:
            continue
        buckets.setdefault(_capture_key(record), []).append(index)

    dropped: set[int] = set()
    for key in sorted(buckets):
        members = sorted(
            buckets[key], key=lambda i: (records[i]["wall_s"], _capture_order(records[i]))
        )
        cluster: list[int] = []
        for index in members:
            wall = records[index]["wall_s"]
            same_log = any(records[i]["log"] == records[index]["log"] for i in cluster)
            if cluster and not same_log and wall - records[cluster[0]]["wall_s"] <= 0.1:
                cluster.append(index)
            else:
                if len(cluster) > 1:
                    _merge_captures([records[i] for i in cluster], collapsed)
                    dropped.update(cluster[1:])
                cluster = [index]
        if len(cluster) > 1:
            _merge_captures([records[i] for i in cluster], collapsed)
            dropped.update(cluster[1:])
    return [record for index, record in enumerate(records) if index not in dropped]


#: Coverage axes the operator asks about, in table order. Presence is computed from
#: the manifest field values, never asserted.
_COVERAGE_AXES = (
    "intent.question",
    "pre_declared_gate",
    "on_pass/on_fail",
    "config",
    "code.git_head",
    "code.dirty",
    "code.dirty_fingerprint",
    "host.* (python/numpy)",
    "argv",
    "outputs[].path",
    "outputs[].sha256",
    "verdict.passed",
    "verdict.measured",
    "wall_s",
)

#: Family columns, in the order the operator reads them.
_COVERAGE_FAMILIES = ("box3d", "eigen2d", "openems", "sheet-fdtd")

PROBE_MARKER = "probe"

#: The report's own headline count (``modal_extraction_full_report.md`` §15.2). Cited,
#: not derived: it is quoted only so the arithmetic against it can be stated.
REPORT_ACCEPTED = 60


def _present(manifest: dict[str, Any], axis: str) -> bool:
    """True when ``manifest`` carries a real value for one coverage axis.

    Presence is read off the manifest: the field must hold a value (not ``None``,
    not an empty config) *and* its provenance tag must not be ``absent``. A field
    the run never supplied is not coverage, whatever its position in the schema.
    """
    provenance = manifest.get("provenance") or {}
    intent = manifest.get("intent") or {}
    code = manifest.get("code") or {}
    host = manifest.get("host") or {}
    outputs = manifest.get("outputs") or []
    verdict = manifest.get("verdict") or {}

    if axis == "on_pass/on_fail":
        return (
            intent.get("on_pass") is not None
            and intent.get("on_fail") is not None
            and provenance.get("intent.on_pass", "absent") != "absent"
            and provenance.get("intent.on_fail", "absent") != "absent"
        )
    if axis == "host.* (python/numpy)":
        return (
            provenance.get("host", "absent") != "absent"
            and (host.get("python") is not None or host.get("numpy") is not None)
        )
    if axis == "outputs[].path":
        return any(entry.get("path") is not None for entry in outputs)
    if axis == "outputs[].sha256":
        return any(entry.get("sha256") is not None for entry in outputs)

    if axis == "intent.question":
        key, value = "intent.question", intent.get("question")
    elif axis == "pre_declared_gate":
        key, value = "intent.pre_declared_gate", intent.get("pre_declared_gate")
    elif axis == "config":
        key, value = "config", (manifest.get("config") or None)
    elif axis == "code.git_head":
        key, value = "code.git_head", code.get("git_head")
    elif axis == "code.dirty":
        key, value = "code.dirty", code.get("dirty")
    elif axis == "code.dirty_fingerprint":
        key, value = "code.dirty_fingerprint", code.get("dirty_fingerprint")
    elif axis == "argv":
        key, value = "code.argv", code.get("argv")
    elif axis == "verdict.passed":
        key, value = "verdict", verdict.get("passed")
    elif axis == "verdict.measured":
        key, value = "verdict", verdict.get("measured")
    elif axis == "wall_s":
        key, value = "wall_s", manifest.get("wall_s")
    else:
        return False
    return value is not None and provenance.get(key, "absent") != "absent"


def _family(manifest: dict[str, Any]) -> str:
    return str((manifest.get("intent") or {}).get("family") or "")


def _coverage_counts(manifests: list[dict[str, Any]], axis: str, family: str | None = None) -> tuple[int, int]:
    members = [m for m in manifests if family is None or _family(m) == family]
    return sum(1 for m in members if _present(m, axis)), len(members)


def _pct(hit: int, count: int) -> float:
    return (100.0 * hit / count) if count else 0.0


def _coverage_markdown(manifests: list[dict[str, Any]]) -> list[str]:
    """The coverage table: one row per axis, count present per family, overall %."""
    families = [family for family in _COVERAGE_FAMILIES if any(_family(m) == family for m in manifests)]
    families += sorted({_family(m) for m in manifests} - set(families))
    lines = [
        "| axis | " + " | ".join(families) + " | overall |",
        "| --- | " + " | ".join("---" for _ in families) + " | --- |",
    ]
    for axis in _COVERAGE_AXES:
        cells = []
        total = 0
        for family in families:
            hit, count = _coverage_counts(manifests, axis, family)
            total += hit
            cells.append(f"{hit}/{count}")
        lines.append(
            f"| `{axis}` | " + " | ".join(cells) + f" | {total}/{len(manifests)} ({_pct(total, len(manifests)):.1f} %) |"
        )
    headline = {axis: _coverage_counts(manifests, axis) for axis in _COVERAGE_AXES}

    def pct(axis: str) -> str:
        hit, count = headline[axis]
        return f"{_pct(hit, count):.1f} %"

    absent = [
        "`code.git_head`",
        "`code.dirty`",
        "`code.dirty_fingerprint`",
        "`host.* (python/numpy)`",
        "`argv`",
    ]
    lines.extend(
        [
            "",
            "The axes the operator asked about are the columns at 0.0 %: "
            + ", ".join(absent)
            + " in every one of the " + str(len(manifests)) + " records -- the commit, the dirty"
            " tree, the software environment, the host and the command line cannot be"
            " recovered after the fact. Substantially present are `intent.question` "
            + pct("intent.question")
            + " and `config` "
            + pct("config")
            + ", then `wall_s` "
            + pct("wall_s")
            + "; `outputs[].path` is only "
            + pct("outputs[].path")
            + " ("
            + str(headline["outputs[].path"][0])
            + " of "
            + str(headline["outputs[].path"][1])
            + " -- a log names its dump only where it printed one). `intent.pre_declared_gate`"
            " is "
            + pct("pre_declared_gate")
            + " because no legacy log pre-declared a gate.",
        ]
    )
    return lines


def _count_relation_markdown(manifests: list[dict[str, Any]]) -> list[str]:
    """The 74-versus-60 arithmetic, computed from the record statuses."""
    finished = [m for m in manifests if m.get("status") == "finished"]
    probes = [
        m for m in finished if PROBE_MARKER in str((m.get("verdict") or {}).get("note") or "").lower()
    ]
    failed = [m for m in manifests if m.get("status") == "failed"]
    abandoned = [m for m in manifests if m.get("status") == "abandoned"]
    results = len(finished) - len(probes)

    def split(entries: list[dict[str, Any]]) -> str:
        counts: dict[str, int] = {}
        for entry in entries:
            counts[_family(entry)] = counts.get(_family(entry), 0) + 1
        return ", ".join(f"{family} {counts[family]}" for family in sorted(counts))

    tried = [
        m
        for m in failed
        if "traceback" in str((m.get("verdict") or {}).get("note") or "").lower()
    ]

    def ids(entries: list[dict[str, Any]]) -> str:
        return ", ".join(f"`{m['solve_id']}`" for m in entries)

    gap = len(manifests) - REPORT_ACCEPTED
    failed_and_abandoned = len(failed) + len(abandoned)
    lines = [
        f"`docs/report/modal_extraction_full_report.md` §15.2 counts **{REPORT_ACCEPTED} executions that",
        "produced an accepted result**. This ledger counts one record per execution in the",
        "log tree, so the two are different populations and neither is computed from the",
        "other. What the records actually hold:",
        "",
        f"* {len(manifests)} records total.",
        f"* {results} `finished` records that printed a result line.",
        f"* {len(probes)} `finished` openEMS setup-only port probes with no result ({split(probes)}):"
        f" {ids(probes)}.",
        f"* {len(failed)} `failed` records ({split(failed)})"
        + (f", of which {len(tried)} died in a traceback: {ids(tried)}" if tried else "")
        + ".",
        f"* {len(abandoned)} `abandoned` captures with no result line ({split(abandoned)}):"
        f" {ids(abandoned)}.",
        "",
        f"The sum is exact: {results} + {len(probes)} + {len(failed)} + {len(abandoned)} = {len(manifests)}.",
        "",
        f"The report's {REPORT_ACCEPTED} is **not** the complement of those kinds, and {len(manifests)} - {REPORT_ACCEPTED} = {gap}",
        f"is not a count of anything here: failures plus abandoned captures total",
        f"{failed_and_abandoned}, and adding the {len(probes)} probes overshoots to {failed_and_abandoned + len(probes)}. Subtracting the",
        f"non-result kinds from {len(manifests)} leaves {results} result-bearing records, so the ledger's own",
        f"count is {results}, {REPORT_ACCEPTED - results} below the report's {REPORT_ACCEPTED}. The two figures are not",
        "interchangeable and are not reconciled by subtraction: the report's own note",
        f"describes an audit of 68 candidate files and variants, i.e. a different population",
        f"from these {len(manifests)} execution records. Quoting {len(manifests)} as \"{REPORT_ACCEPTED} plus failures\" would",
        "be wrong, and so would quoting either number as the other.",
    ]
    return lines


def _index_markdown(manifests: list[dict[str, Any]], duplicates: list[tuple[str, list[dict[str, str]]]], root: Path) -> str:
    rows = ["| solve_id | family | status | wall_s | trust | log |", "| --- | --- | --- | --- | --- | --- |"]
    for manifest in manifests:
        wall = manifest["wall_s"]
        rows.append(
            "| `{sid}` | {fam} | {status} | {wall} | {trust} | `{log}` |".format(
                sid=manifest["solve_id"],
                fam=manifest["intent"]["family"],
                status=manifest["status"],
                wall="absent" if wall is None else f"{wall:.1f}",
                trust=manifest["trust"],
                log=manifest["reconstruction"]["log"],
            )
        )
    counts: dict[str, int] = {}
    for manifest in manifests:
        family = manifest["intent"]["family"]
        counts[family] = counts.get(family, 0) + 1
    summary = ", ".join(f"{family}: {counts[family]}" for family in sorted(counts))

    lines = [
        "# Legacy solves (reconstructed)",
        "",
        "Every manifest listed here has `trust: \"reconstructed\"`. None of them was",
        "written by the recorder; each one was parsed out of a log that already",
        "existed. Reconstructed trust is never promoted to `recorded`.",
        "",
        f"{len(manifests)} reconstructed manifest(s) from the historical log tree, by family: {summary}.",
        "",
        "## Coverage",
        "",
        "Generated from the manifests, not written by hand: an axis counts as present only",
        "when the field holds a value and its provenance tag is not `absent`.",
        "",
        *_coverage_markdown(manifests),
        "",
        "## How this count relates to the report's 60",
        "",
        *_count_relation_markdown(manifests),
        "",
        "## What a reconstruction cannot supply (spec §5 R8, §7)",
        "",
        "* **code state** -- no log records the git head, branch or dirty set, so all",
        "  `code.*` fields are `null` with provenance `absent`. The code that produced",
        "  these numbers cannot be identified after the fact (`source` is not a guess).",
        "* **host environment** -- python/numpy/scipy versions are absent everywhere",
        "  except openEMS, whose manifest records the engine build ids the log prints.",
        "* **intent** -- no log pre-declares a gate, so `intent.pre_declared_gate`,",
        "  `on_pass` and `on_fail` are `null` and **no legacy manifest carries a gate**.",
        "  The driver logs that do print tolerance/expect/PASS/FAIL lines",
        "  (`host_runs/out8.log`, `out9.log`, `ps2_out8.log`, `ps2_out9.log`) are not",
        "  run records and are deliberately not reconstructed as such.",
        "* **wall_s** -- absent where the process died before reporting it, and absent",
        "  for openEMS, which prints FDTD stepping time but not process wall time.",
        "* **outputs** -- `sha256` is `null` everywhere: the dumps are hashed by the",
        "  recorder at the moment of the run, never retroactively. openEMS manifests",
        "  carry `outputs: []` with a note rather than a listing of the output",
        "  directory.",
        "",
        "## Copies and re-captures are not separate solves (R7)",
        "",
    ]
    if duplicates:
        lines.append(f"{len(duplicates)} duplicate group(s) collapsed:")
        lines.append("")
        for canonical, entries in duplicates:
            for entry in entries:
                lines.append(f"* `{entry['path']}` -- md5 `{entry['md5'][:8]}` -- {entry['note']}")
    else:
        lines.append("No duplicate groups were found.")
    lines.extend(["", "## Records", "", *rows, ""])
    return "\n".join(lines)


def _prune_stale(legacy: Path, keep: set[str]) -> list[Path]:
    """Delete the legacy manifests this run did not produce.

    ``solves/legacy/`` is owned by retro alone and everything in it is derived,
    never authored, so a ``*.json`` that the current run did not just write is
    output of an earlier run whose record was renamed or no longer produced.

    The guard is deliberately narrow: only files matching ``*.json`` *directly*
    inside ``legacy`` are considered (``glob`` does not recurse and ``INDEX.md``
    is not a ``*.json``), so ``solves/<solve_id>/``, ``solves/LEDGER.jsonl`` and
    ``solves/legacy/INDEX.md`` cannot be reached from here.
    """
    if not legacy.is_dir():
        return []
    removed: list[Path] = []
    for path in sorted(legacy.glob("*.json")):
        if not path.is_file() or path.name in keep:
            continue
        path.unlink()
        removed.append(path)
    return removed


def retro_all(repo_root: str | Path = ".") -> list[dict[str, Any]]:
    """Reconstruct every legacy manifest under ``<root>/solves/legacy``.

    Returns the manifests that were written, in ``solve_id`` order.
    """
    root = _repo_root(repo_root)
    if not isinstance(root, Path):
        root = Path(root)

    records = _collect(root)
    kept, collapsed = _dedupe(records)
    kept = _collapse_captures(kept, collapsed)
    collapsed_list: list[tuple[str, list[dict[str, str]]]] = []

    per_log: dict[Path, int] = {}
    for record in kept:
        per_log[record["log"]] = per_log.get(record["log"], 0) + 1

    taken: set[str] = set()
    manifests: list[dict[str, Any]] = []
    for record in sorted(kept, key=lambda r: (r["family"], str(r["log"]), r["line"])):
        solve_id = _unique(f"{record['family']}__{record['run']}", taken)
        manifest = _manifest(record, root, solve_id, per_log[record["log"]])
        entries = [
            {"path": entry["path"], "md5": entry["md5"], "note": COPY_NOTE}
            for entry in collapsed.get(record["md5"], [])
        ]
        entries.extend(record.get("captures", []))
        entries.sort(key=lambda entry: (entry["path"], entry["md5"], entry["note"]))
        manifest["duplicates"] = entries
        if entries:
            collapsed_list.append((record["md5"], entries))
        manifests.append(manifest)

    legacy = solves_dir(root) / LEGACY_DIRNAME
    legacy.mkdir(parents=True, exist_ok=True)
    for manifest in manifests:
        _write_json(legacy / f"{manifest['solve_id']}.json", manifest)
    (legacy / INDEX_NAME).write_text(
        _index_markdown(manifests, collapsed_list, root), encoding="utf-8"
    )
    # Retro owns this directory, so anything it did not just write is stale: a
    # record renamed by the run above, or one the log tree no longer produces.
    stale = _prune_stale(legacy, {f"{manifest['solve_id']}.json" for manifest in manifests})
    print(f"removed {len(stale)} stale legacy manifest(s) from {legacy}")
    return manifests
